"""Fixed whole-window PAC/AAC measurements for an additive class-score head.

Matches scripts/experiments/cfc_atlas_features.py (local, distant, strength).
Only the within-lead terms are needed here. Keep the training package independent
of the atlas scripts, which are not part of model releases.
"""
import hashlib

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

UPPER = {"tuev": 45, "iiic": 40, "isruc": 35, "tusz": 45, "chbmit": 45, "tuab": 45, "hmc": 35}
PAIRS = ((0, 2), (0, 3), (0, 4), (1, 3), (1, 4), (2, 4))
WIDTH = 2 * len(PAIRS) * 6


def _cut(key, m):
    """Atlas arrangements(...)[2] at 100 Hz, keyed by identity instead of row."""
    rng = np.random.default_rng([20261221, key])
    rng.integers(100, m - 100 + 1)  # consume the atlas's preceding shift draw
    k = max(4, m // 100)
    lengths = 40 + rng.dirichlet(np.ones(k)) * (m - k * 40)
    edges = np.r_[0, np.rint(np.cumsum(lengths)).astype(int)]
    edges[-1] = m
    size = np.diff(edges)
    # Retain the smallest number of samples displaced by less than 250 ms.
    best = m + 1
    for _ in range(40):
        order = rng.permutation(k)
        start = np.r_[0, np.cumsum(size[order])[:-1]]
        delta = edges[order] - start
        still = size[order][np.abs(delta) < 25].sum()
        if still < best:
            best, move, counts = still, delta, size[order]
        if not still:
            break
    return np.arange(m) + np.repeat(move, counts)


def window_keys(raw):
    """Identity of each unaugmented waveform. Duplicate windows share a key."""
    windows = raw.detach().float().cpu().contiguous().numpy()
    return np.array([int.from_bytes(hashlib.blake2b(x, digest_size=8).digest(), "little") for x in windows],
                    dtype=np.uint64)


def permutation_indices(raw):
    """One private, label-free cut per original waveform, including duplicates."""
    m = raw.shape[-1] // 2 - 50
    return torch.from_numpy(np.stack([_cut(int(key), m) for key in window_keys(raw)]))


def _summarize(x):
    """Lead mean, population SD, min, max, interpolated median and IQR."""
    good = x.isfinite()
    n = good.sum(-1, keepdim=True)
    count = n.clamp_min(1)
    mean = torch.where(good, x, 0.).sum(-1, keepdim=True) / count
    sd = (torch.where(good, x - mean, 0.).square().sum(-1, keepdim=True) / count).sqrt()
    s = x.masked_fill(~good, torch.inf).sort(-1).values

    def quantile(p):
        at = (count - 1) * p
        lo = at.long()
        low = s.gather(-1, lo)
        return low + (at - lo) * (s.gather(-1, at.ceil().long()) - low)

    stats = torch.cat((mean, sd, s[..., :1], s.gather(-1, count - 1),
                       quantile(.5), quantile(.75) - quantile(.25)), -1)
    return torch.where(n > 0, stats, torch.nan).flatten(1)


class Couplet(nn.Module):
    """The only learned parameter is a bias-free map from 72 columns to logits."""

    def __init__(self, dataset, seq_len, num_classes, arm, sample_rate=200):
        super().__init__()
        if sample_rate != 200 or seq_len < 800 or seq_len % 100:
            raise ValueError("Couplet requires 200 Hz and whole half-seconds, at least 4 s")
        if arm not in ("real", "perm"):
            raise ValueError("couplet must be real or perm")
        self.signature = (dataset, seq_len, arm)
        self.permuted = arm == "perm"
        # Set by training.train from `couplet_separate`: the host keeps its own loss
        # and gradient, and this branch learns only what the host's scores leave out.
        self.separate, self.host_logits = False, None
        # The odd extension doubles the length. The inverse FFT at 100 Hz
        # therefore uses seq_len bins, with the same frequency spacing.
        edges = np.array([.5, 4, 8, 13, 30, UPPER[dataset]])
        hz = np.arange(seq_len) * 100 / seq_len
        mask = (hz >= edges[:-1, None]) & (hz < edges[1:, None])
        self.register_buffer("bands", torch.from_numpy(mask), persistent=False)
        self.weight = nn.Parameter(torch.zeros(num_classes, WIDTH))
        self.register_buffer("fill", torch.zeros(WIDTH))
        self.register_buffer("center", torch.zeros(WIDTH, dtype=torch.float64))
        self.register_buffer("scale", torch.ones(WIDTH, dtype=torch.float64))
        self.register_buffer("train_windows", torch.zeros((), dtype=torch.long))

    def get_extra_state(self):
        return self.signature

    def set_extra_state(self, state):
        if state != self.signature:
            raise ValueError("Couplet statistics belong to a different dataset, window length or arm")

    @torch.no_grad()
    def measure(self, x, index=None):
        """Unstandardized columns, in probe.strength(PAC), strength(AAC) order."""
        length = self.bands.shape[-1]
        if x.ndim != 3 or x.shape[-1] != length or self.permuted != (index is not None):
            raise ValueError("Wrong window shape or missing/unexpected Couplet permutation")
        with torch.autocast(device_type=x.device.type, enabled=False):
            x = x.float()
            bad = (x.amax(-1) == x.amin(-1)) | ~x.isfinite().all(-1)
            x = x.masked_fill(bad[..., None], torch.nan)
            side = length // 2
            left = 2 * x[..., :1] - x[..., 1:side + 1].flip(-1)
            right = 2 * x[..., -1:] - x[..., -side - 1:-1].flip(-1)
            spectrum = torch.fft.rfft(torch.cat((left, x, right), -1))[..., :-1]
            trim = length // 4 + 25
            z = torch.fft.ifft(spectrum[:, None] * self.bands[:, None])[..., trim:-trim]
            amp = z.abs()
            centered = amp - amp.mean(-1, keepdim=True)
            a = centered / centered.square().mean(-1, keepdim=True).sqrt()
            u = z[:, :3] / amp[:, :3].clamp_min(1e-20)
            spread = (1 - u.mean(-1).abs().square()).clamp_min(.1).sqrt()
            fast = a[:, 2:]
            if index is not None:
                if index.shape != (len(x), fast.shape[-1]):
                    raise ValueError("Wrong Couplet permutation shape")
                fast = fast.gather(-1, index[:, None, None].expand_as(fast))
            pac, aac = [], []
            for i, j in PAIRS:
                high = fast[:, j - 2]
                pac.append(((u[:, i] * high).mean(-1) / spread[:, i]).abs())
                aac.append((a[:, i] * high).mean(-1))
            return _summarize(torch.stack(pac + aac, dim=1))

    @torch.no_grad()
    def fit(self, train_set, batch_size):
        """One sequential, unaugmented pass independent of the shuffle/augmentation RNG."""
        from torch.utils.data import DataLoader, Subset

        base = train_set.dataset if isinstance(train_set, Subset) else train_set
        if getattr(base, "split", None) != "train" or self.train_windows.item():
            raise ValueError("Fit Couplet exactly once on training windows")
        loader = DataLoader(train_set, batch_size=batch_size, generator=torch.Generator().manual_seed(0))
        device = self.weight.device
        parts = []
        for raw, _ in loader:
            index = permutation_indices(raw).to(device) if self.permuted else None
            parts.append(self.measure(raw.to(device), index).cpu())
        self.set_statistics(torch.cat(parts))

    @torch.no_grad()
    def set_statistics(self, x):
        """Fix the column statistics from unstandardized training columns."""
        fill = torch.nanmedian(x, dim=0).values.nan_to_num()
        values = torch.where(x.isfinite(), x, fill).double()
        center, scale = values.mean(0), values.std(0, unbiased=False)
        self.fill.copy_(fill)
        self.center.copy_(center)
        self.scale.copy_(torch.where(scale > 1e-9 * (1 + center.abs()), scale, 1.))
        self.train_windows.fill_(len(x))

    def standardize(self, features):
        filled = torch.where(features.isfinite(), features, self.fill)
        return ((filled.double() - self.center) / self.scale).float()

    def forward(self, logits, x, index=None):
        if self.permuted and index is None:
            # Direct callers may not have prepared the cut on CPU before H2D.
            index = permutation_indices(x).to(x.device)
        columns = self.standardize(self.measure(x, index))
        if self.separate and torch.is_grad_enabled():
            self.host_logits, logits = logits, logits.detach()
        return logits + F.linear(columns, self.weight).to(logits.dtype)
