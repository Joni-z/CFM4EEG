"""Tokens that separate the slow-locked part of every fast envelope from the rest.

For each lead and fast band j, over the whole window, the envelope A_j is regressed on
the phase (cos, sin) and amplitude of the slower bands that do not touch it:

    A_j(t) = m_j + s_j (locked_j(t) + rest_j(t))

The phase terms are phase-amplitude coupling, the amplitude term amplitude-amplitude
coupling, and the size of locked_j is how strong they are together. Nothing divides it out.
A token holds one lead, one band and 0.25 s:

    token = L_wave(waveform) + L_locked((1 + ridge) locked_j) + L_rest(rest_j, log m_j, log s_j)

The constant 1 + ridge undoes the shrinkage of a standardized regressor, so that both
parts reach the network at a similar size. It is the same for every window and arm.

arm "real"     slow waves of the same moment
arm "wrong"    slow waves of the same window, cut into pieces and reordered. Same
               parameters, same inputs, same sum locked + rest
arm "unsplit"  locked = 0, the whole envelope stays in rest

Bands, trimming, sources and ridge are those of scripts/experiments/cfc_split_check.py.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from .relation import cuts

EDGES = (.5, 4., 8., 13., 30., 45.)
SOURCES = {2: (0,), 3: (0, 1), 4: (0, 1, 2)}
ARMS = ("real", "wrong", "unsplit")
RATE = 100  # envelopes


class SplitFrontend(nn.Module):
    needs_clean = True   # couplings are measured before augmentation, which would erase them
    tokenizer_mode = "split"
    n_bands = n_token_bands = 5

    def __init__(self, hidden_dim, sample_rate, seq_len, patch_len=50, arm="real", ridge=3., upper=45., tables=1024):
        super().__init__()
        if arm not in ARMS:
            raise ValueError(f"split arm must be one of {ARMS}")
        if sample_rate != 200 or patch_len != 50 or seq_len % patch_len or seq_len < 800:
            raise ValueError("split tokens need 200 Hz, 0.25 s patches and at least 4 s")
        self.arm, self.ridge, self.patch_len, self.seq_len = arm, float(ridge), patch_len, seq_len
        edges = np.array([*EDGES[:-1], upper])
        # The odd extension doubles the window, so both grids below have a 1 / (2 T) spacing.
        hz = np.arange(seq_len) * RATE / seq_len
        self.register_buffer("bands", torch.from_numpy((hz >= edges[:-1, None]) & (hz < edges[1:, None])), persistent=False)
        full = np.arange(seq_len + 1) * sample_rate / (2 * seq_len)
        inner = np.r_[0., EDGES[1:-1], np.inf]   # the five waveforms add up to the input
        self.register_buffer("wave_bands", torch.from_numpy((full >= inner[:-1, None]) & (full < inner[1:, None])), persistent=False)
        self.register_buffer("hz", torch.tensor([[(a * b) ** .5, b - a] for a, b in zip(edges[:-1], edges[1:])],
                                                dtype=torch.float32), persistent=False)
        rng = np.random.default_rng(20261230)
        self.register_buffer("order", torch.as_tensor(np.stack([cuts(rng, seq_len // 2, RATE) for _ in range(tables)]))
                             if arm == "wrong" else None, persistent=False)
        size = patch_len // 2
        self.wave = nn.Parameter(torch.empty(self.n_bands, patch_len, hidden_dim))
        self.locked = nn.Parameter(torch.empty(self.n_bands, size, hidden_dim))
        self.rest = nn.Parameter(torch.empty(self.n_bands, size + 2, hidden_dim))
        self.bias = nn.Parameter(torch.zeros(self.n_bands, hidden_dim))
        for w in (self.wave, self.locked, self.rest):
            nn.init.normal_(w, std=w.shape[1] ** -.5)

    def token_band_hz(self):
        return self.hz

    @staticmethod
    def _extend(x):
        side = x.shape[-1] // 2
        left = 2 * x[..., :1] - x[..., 1:side + 1].flip(-1)
        right = 2 * x[..., -1:] - x[..., -side - 1:-1].flip(-1)
        return torch.fft.rfft(torch.cat((left, x, right), -1))

    def waveforms(self, x):
        t = x.shape[-1]
        return torch.fft.irfft(self._extend(x)[:, :, None] * self.wave_bands, n=2 * t)[..., t // 2:t // 2 + t]

    def analytic(self, x):
        """Band signals at 100 Hz, [B, C, band, T / 2]."""
        n = self.seq_len // 4
        return torch.fft.ifft(self._extend(x)[:, :, None, :-1] * self.bands)[..., n:-n]

    @torch.no_grad()
    def split(self, x, raw=None):
        """locked, rest: [B, C, band, T / 2] in SD of the envelope, and its log mean and log SD."""
        z = self.analytic(x)
        amp = z.abs()
        inside = slice(RATE // 4, -(RATE // 4))   # filters ring at the edges
        mean = amp[..., inside].mean(-1, keepdim=True)
        sd = (amp[..., inside] - mean).square().mean(-1, keepdim=True).sqrt()
        live = sd > 1e-6                          # a flat or masked lead
        a = torch.where(live, (amp - mean) / sd.clamp_min(1e-6), 0.)
        level = torch.where(live, torch.cat((mean, sd), -1).clamp_min(1e-6).log(), 0.)
        locked = torch.zeros_like(a)
        if self.arm != "unsplit":
            u = z[:, :, :3] / amp[:, :, :3].clamp_min(1e-12)
            u = 2 ** .5 * (u - u[..., inside].mean(-1, keepdim=True)) * live[:, :, :3]
            slow = torch.stack((u.real, u.imag, a[:, :, :3]), 3)            # [B, C, slow band, 3, time]
            if self.arm == "wrong":
                # One reordering per window, tied to its unaugmented samples, so it is the same in every epoch.
                key = (x if raw is None else raw).float().contiguous().view(torch.int32).long().sum((1, 2)) % len(self.order)
                slow = slow.gather(-1, self.order[key][:, None, None, None].expand_as(slow))
            for j, sources in SOURCES.items():
                design = slow[:, :, list(sources)].flatten(2, 3)
                inner, target = design[..., inside], a[:, :, j, inside]
                n = inner.shape[-1]
                gram = inner @ inner.transpose(-1, -2) / n
                gram = gram + self.ridge * torch.eye(gram.shape[-1], device=x.device, dtype=gram.dtype)
                beta = torch.linalg.solve(gram, inner @ target[..., None] / n)
                locked[:, :, j] = (design * beta).sum(-2)
        return locked, a - locked, level

    def forward(self, x, clean=None, raw=None):
        """x may be augmented. clean: what the coupling is measured on. raw: the stored window."""
        with torch.autocast(device_type=x.device.type, enabled=False):
            x = x.float()
            b, c, t = x.shape
            if t != self.seq_len:
                raise ValueError("window length differs from the configured one")
            p = t // self.patch_len
            locked, rest, level = self.split(x if clean is None else clean.float(), raw)
            wave = self.waveforms(x).view(b, c, self.n_bands, p, -1)
            locked, rest = (v.reshape(b, c, self.n_bands, p, -1) for v in (locked, rest))
            rest = torch.cat((rest, level[:, :, :, None].expand(-1, -1, -1, p, -1)), -1)
            tokens = self.bias[:, None] + sum(
                torch.einsum("bcjpt,jtd->bcjpd", v, w) for v, w in
                ((wave, self.wave), (locked * (1 + self.ridge), self.locked), (rest, self.rest)))
        return tokens, None, self.hz
