"""MOSAIC, Eqs. 1, 4-15, 19-20. The PAC branch alone, with three paired inputs."""
import math

import torch
from torch import nn
from torch.nn import functional as F

from fixed import FS
from protocol import ARMS

K, D = 18, 128
LIMIT = 40.
CENTRES = (2., 6., 10.5, 21.5, 32.5, 37.5)
WIDTHS = (1.5, 2., 2.5, 8.5, 2.5, 2.5)


def inverse_softplus(v):
    return v + torch.log(-torch.expm1(-v))


class Gaussian(nn.Module):
    def __init__(self):
        super().__init__()
        gaps = torch.tensor((0., *CENTRES, LIMIT)).diff()
        self.gaps = nn.Parameter(inverse_softplus(gaps))
        self.widths = nn.Parameter(inverse_softplus(torch.tensor(WIDTHS)))

    def physical(self):
        q = F.softplus(self.gaps)
        return LIMIT * q.cumsum(0)[:-1] / q.sum(), F.softplus(self.widths)

    def response(self, length):
        centre, sigma = self.physical()
        hz = torch.fft.fftfreq(length, 1 / FS, device=centre.device, dtype=centre.dtype)
        f = hz[:, None]
        g = (-.5 * ((f - centre) / sigma).square()).exp() + (-.5 * ((f + centre) / sigma).square()).exp()
        return g * (f.abs() <= LIMIT)

    def forward(self, x):
        # [batch, channels, time] -> [batch, channels, six bands, time]
        t = x.size(-1)
        if t not in (1000, 2000):
            raise ValueError("Expected a 5 or 10 second window at 200 Hz")
        g = self.response(t)
        gn = F.normalize(g, dim=0)
        orth = (gn.T @ gn - torch.eye(6, device=g.device, dtype=g.dtype)).square().sum()
        hilbert = g.new_zeros(t)
        hilbert[0] = hilbert[t // 2] = 1
        hilbert[1:t // 2] = 2
        z = torch.fft.ifft(torch.fft.fft(x).unsqueeze(-2) * (g.T * hilbert))
        return z, orth


def histogram(phase, fast):
    """[channel rows, 4 or 3 bands, time]. Return [rows, 4, 3, K] and [rows, 4, 3, 1]."""
    # cos(phi - c) by a rank-two product. Reuse each phase weight for all three fast bands.
    centres = (torch.arange(K, device=phase.device, dtype=phase.dtype) + .5) * (2 * math.pi / K) - math.pi
    unit = torch.stack((phase.cos(), phase.sin()), -1).transpose(1, 2).contiguous()
    axes = torch.stack((centres.cos(), centres.sin()))
    weights = ((unit @ axes) / (math.pi / K) ** 2).softmax(-1)  # the -1 term cancels in softmax
    den = weights.sum(1)
    mass = torch.bmm(fast, weights.flatten(2)).unflatten(-1, (4, K)).transpose(1, 2)
    pba = mass / den.unsqueeze(2).clamp_min(torch.finfo(den.dtype).tiny)
    vectors = torch.bmm(fast, unit.flatten(2)).unflatten(-1, (4, 2)).transpose(1, 2)
    mvl = torch.linalg.vector_norm(vectors, dim=-1, keepdim=True) / phase.shape[-1]
    return pba, mvl


def envelope_stats(fast):
    return torch.stack((fast.mean(-1), fast.std(-1, unbiased=False), fast.amax(-1) - fast.amin(-1)), -1)


def amplitude_features(envelopes):
    """No phase argument and no temporal pairing. Empirical inverse CDF at 0.1 through 0.9."""
    t = envelopes.size(-1)
    ix = torch.arange(1, 10, device=envelopes.device) * (t // 10) - 1
    q = envelopes.sort(dim=-1).values.index_select(-1, ix)
    slow = q[:, :4, None].expand(-1, -1, 3, -1)
    fast = q[:, None, 3:].expand(-1, 4, -1, -1)
    mean = envelopes[:, :4].mean(-1)[:, :, None, None].expand(-1, -1, 3, -1)
    return torch.cat((slow, fast, mean), -1)


def features(z, mode, index=None):
    """Return 12 x 22 per channel and a scalar Eq. 20. Only paired columns see the permutation."""
    b, c, _, t = z.shape
    flat = z.flatten(0, 1)
    env = flat.abs()
    fast = env[:, 3:]
    stats = envelope_stats(fast)[:, None].expand(-1, 4, -1, -1)
    if mode == "amp":
        main, smooth = amplitude_features(env), env.new_zeros(())
    else:
        if mode == "perm":
            if index is None or index.shape != (b, t):
                raise ValueError("One piece permutation is required per window")
            fast = fast.reshape(b, c, 3, t).gather(-1, index[:, None, None].expand(b, c, 3, t)).flatten(0, 1)
        elif mode != "real":
            raise ValueError(mode)
        pba, mvl = histogram(flat[:, :4].angle(), fast)
        main = torch.cat((pba, mvl), -1)
        smooth = (pba.roll(-1, -1) - pba).square().sum((1, 2, 3)).mean()
    return torch.cat((main, stats), -1).reshape(b, c, 12, K + 4), smooth


class Mosaic(nn.Module):
    def __init__(self, arm):
        super().__init__()
        if arm not in ARMS:
            raise ValueError(arm)
        self.mode = arm.removesuffix("25")
        self.with_single = arm.endswith("25")
        self.bank = Gaussian()
        self.project = nn.Linear(K + 4, D)
        self.single = nn.Linear(25, D, bias=False)
        self.phase_id = nn.Parameter(.02 * torch.randn(4, D))
        self.amp_id = nn.Parameter(.02 * torch.randn(3, D))
        self.cls = nn.Parameter(.02 * torch.randn(1, 1, D))
        self.layers = nn.Sequential(*(nn.TransformerEncoderLayer(D, 4, 512, dropout=.1, activation="relu",
                                                                batch_first=True, norm_first=False)
                                      for _ in range(4)))
        self.head = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, 6))

    def tokens(self, z, single=None, index=None):
        b, c = z.shape[:2]
        raw, smooth = features(z, self.mode, index)
        if not self.with_single:
            single = raw.new_zeros((b, c, 25))
        if single is None or single.shape != (b, c, 25):
            raise ValueError("Expected 25 fixed statistics per channel")
        identity = (self.phase_id[:, None] + self.amp_id[None]).flatten(0, 1)
        h = self.project(raw) + identity + self.single(single).unsqueeze(2)
        return h.flatten(0, 1), smooth

    def forward(self, x, single=None, index=None):
        z, orth = self.bank(x)
        h, smooth = self.tokens(z, single, index)
        h = self.layers(torch.cat((self.cls.expand(len(h), -1, -1), h), 1))
        logits = self.head(h[:, 0]).reshape(*x.shape[:2], 6).mean(1)
        return logits, .1 * orth + .05 * smooth
