"""Measured cross-frequency coupling as an input of its own.

For every lead, every fast band j and every slower band i, over a window of
seconds rather than one 0.25 s token:

    PAC  rho_ij = corr(exp(i phi_i), A_j)      complex, modulus <= 1
    AAC  r_ij   = corr(A_i, A_j)               real, signed

Both are correlations, so band power cannot enter, and their size is kept. The
rotation of the tokenizer divides each row by its sum and so passes on only the
shares. PAC enters as its modulus and twice its phase, because the polarity of a
bipolar lead is arbitrary and moves the phase by half a cycle. direction=False keeps
the modulus alone.

placement "add"   zero-initialized linear map onto the tokens of band j
placement "rows"  one extra token row per relation, holding all pairs of a lead
"""
import numpy as np
import torch
from torch import nn

KINDS = ("pac", "aac")
PARTS = {"pac": 3, "aac": 1}


def cuts(rng, m, rate, floor=.4):
    """Cut m samples into pieces of about one second and put them back in another order."""
    k, least = max(4, round(m / rate)), int(floor * rate)
    if k * least > m:
        raise ValueError("window too short for a permuted control")
    edges = np.r_[0, np.rint(np.cumsum(least + rng.dirichlet(np.ones(k)) * (m - k * least))).astype(int)]
    edges[-1] = m
    order = rng.permutation(k)
    # No piece stays in place or keeps the neighbour that followed it.
    while (order == np.arange(k)).any() or (np.diff(order) == 1).any():
        order = rng.permutation(k)
    return np.concatenate([np.arange(edges[i], edges[i + 1]) for i in order])


class WindowCoupling(nn.Module):
    def __init__(self, n_bands, hidden_dim, sample_rate, patch_len, kinds=KINDS, placement="add", scale="strength",
                 window=None, leads="own", surrogate="none", direction=True):
        super().__init__()
        kinds = tuple(kinds)
        if not kinds or len(set(kinds)) != len(kinds) or not set(kinds) <= set(KINDS):
            raise ValueError("relation_kinds must be a non-empty subset of pac, aac")
        for value, allowed in ((placement, ("add", "rows")), (scale, ("strength", "share")),
                               (leads, ("own", "pooled")), (surrogate, ("none", "perm"))):
            if value not in allowed:
                raise ValueError(f"relation option {value!r} is not one of {allowed}")
        if window is not None and window % patch_len:
            raise ValueError("relation_window must be a multiple of patch_len")
        self.nb, self.rate, self.patch_len, self.kinds = n_bands, sample_rate, patch_len, kinds
        self.placement, self.scale, self.window, self.leads, self.surrogate = placement, scale, window, leads, surrogate
        self.trim = sample_rate // 4  # filter and Hilbert edges ring in all bands at once
        self.register_buffer("slower", torch.ones(n_bands, n_bands, dtype=torch.bool).tril(-1), persistent=False)
        self.parts = {k: PARTS[k] if direction else 1 for k in kinds}
        width = {k: v + (leads == "pooled") for k, v in self.parts.items()}
        self.tables = {}
        if placement == "add":
            self.weight = nn.Parameter(torch.zeros(hidden_dim, n_bands * sum(width.values())))
        else:
            with torch.random.fork_rng(devices=[]):
                self.rows = nn.ModuleDict({k: nn.Linear(n_bands * (n_bands - 1) // 2 * w, hidden_dim) for k, w in width.items()})

    @property
    def extra_rows(self):
        return len(self.kinds) if self.placement == "rows" else 0

    def _moved(self, batch, spans, device):
        """Gather indices of the permuted control. Fixed in evaluation, redrawn in training."""
        if spans not in self.tables:
            rng = np.random.default_rng(20261222)
            self.tables[spans] = torch.as_tensor(np.stack([np.concatenate(
                [a + cuts(rng, b - a, self.rate) for a, b in spans]) for _ in range(256)]))
        table = self.tables[spans]
        pick = torch.randint(len(table), (batch,)) if self.training else torch.arange(batch) % len(table)
        return table[pick].to(device)

    def measure(self, phase, amplitude):
        """{kind: [B, C, segment, fast band, slow band, part]}, zero where the pair is not slow to fast."""
        b, c, nb, t = amplitude.shape
        size = self.window or t
        if t % size:
            raise ValueError("relation_window must divide the input length")
        spans = tuple((max(a, self.trim), min(a + size, t - self.trim)) for a in range(0, t, size))
        index = None
        if self.surrogate == "perm":
            index = self._moved(b, spans, amplitude.device)
        out, start = {k: [] for k in self.kinds}, 0
        for a, z in spans:
            u, env = phase[..., a:z], amplitude[..., a:z]
            env = env - env.mean(-1, keepdim=True)
            env = env / env.square().mean(-1, keepdim=True).clamp_min(1e-14).sqrt()
            fast = env
            if index is not None:
                at = index[:, start:start + z - a] - a
                fast = env.gather(-1, at[:, None, None].expand_as(env))
            start += z - a
            for kind in self.kinds:
                slow = u if kind == "pac" else env
                spread = (1 - u.mean(-1).abs().square()).clamp_min(.1).sqrt() if kind == "pac" else None
                out[kind].append(self._views(kind, slow, fast, spread))
        return {k: torch.stack(v, 2) for k, v in out.items()}

    def _views(self, kind, slow, fast, spread):
        b, c, nb, t = fast.shape
        value = fast.to(slow.dtype) @ slow.transpose(-1, -2) / t                      # [B, C, fast, slow]
        if spread is not None:
            value = value / spread[:, :, None]
        value = value * self.slower
        if self.scale == "share":
            value = value / value.abs().sum(-1, keepdim=True).clamp_min(1e-6)
        if kind == "pac":
            size = value.abs()
            axis = value.square() / size.clamp_min(1e-6)
            parts = [size, axis.real, axis.imag][:self.parts[kind]]
        else:
            parts = [value]
        if self.leads == "pooled":
            # The same fast band against the slow band of every other lead.
            far = fast.flatten(1, 2).to(slow.dtype) @ slow.flatten(1, 2).transpose(-1, -2) / t
            far = far.view(b, c, nb, c, nb)
            if spread is not None:
                far = far / spread[:, None, None]
            far = far.abs() if kind == "pac" else far
            own = torch.diagonal(far, dim1=1, dim2=3).movedim(-1, 1)
            parts.append((far.sum(3) - own) / max(c - 1, 1) * self.slower)
        return torch.stack(parts, -1)

    def forward(self, tokens, phase, amplitude):
        """tokens [B, C, band, patch, D] -> the same grid, or with extra rows on the band axis."""
        with torch.autocast(device_type=tokens.device.type, enabled=False):
            found = self.measure(phase, amplitude.float())
            patches, segments = tokens.shape[3], next(iter(found.values())).shape[2]
            if patches % segments:
                raise ValueError("coupling windows must cover whole tokens")
            repeat = patches // segments
            if self.placement == "add":
                x = torch.cat([v.flatten(-2) for v in found.values()], -1)            # [B, C, S, band, F]
                added = nn.functional.linear(x, self.weight).transpose(2, 3)
                return tokens + added.repeat_interleave(repeat, 3)
            rows = [self.rows[k](v[..., self.slower, :].flatten(-2)) for k, v in found.items()]
            rows = torch.stack(rows, 2).repeat_interleave(repeat, 3)
            return torch.cat([tokens, rows], 2)
