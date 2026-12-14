"""The two morphology operators of docs/2-method-data.md A9, as pure functions of the local moment.

Plan: experiments/audits/morphology-operators-plan-20261215.md. Nothing here has
parameters. ``normalized_moment`` gives the shared quantity Z~; ``concordance``
is A9.1 (shape code s_j and concordance kappa_j); ``repetition`` is A9.2 (complex
lag similarity r(tau) of the 120-pair pattern v); ``scramble_phase`` is the
control of both (each Z~_ij keeps its modulus, its argument becomes an
independent uniform phase).
"""
from __future__ import annotations

import math

import torch

EPS = 1e-6
MAX_LAG = 8          # patches: +-2 s at 0.25 s; periodic discharges repeat at 0.5-3 Hz (periods 0.33-2 s)


def normalized_moment(phase_unit: torch.Tensor, amplitude: torch.Tensor, P: int) -> torch.Tensor:
    """Z~_ij = Z_ij / max(std_p(A_j), eps) per channel and patch.

    phase_unit (complex), amplitude: (B, C, n_bands, T). Returns complex
    (B, C, P, n_bands, n_bands) indexed [source i, target j], zero unless
    i < j. Its modulus is the c_ij of ``TriAxialFrontend._broadband_alignment``
    (same floor on the envelope spread) and lies in [0, 1].
    """
    B, C, nb, T = phase_unit.shape
    L = T // P
    ph = phase_unit[..., : P * L].reshape(B, C, nb, P, L)
    am = amplitude[..., : P * L].reshape(B, C, nb, P, L)
    spread = am.var(dim=-1, unbiased=False).clamp_min(1e-12).sqrt()          # (B,C,nb,P)
    am = am - am.mean(dim=-1, keepdim=True)
    Z = torch.einsum("bcipl,bcjpl->bcpij", ph, am.to(ph.dtype)) / L
    Z = Z / spread.permute(0, 1, 3, 2).unsqueeze(-2)
    keep = torch.ones(nb, nb, dtype=torch.bool, device=Z.device).triu(diagonal=1)
    return Z * keep


def scramble_phase(moment: torch.Tensor, generator: torch.Generator | None = None) -> torch.Tensor:
    """Keep every modulus, replace every argument by an independent uniform phase."""
    angle = torch.rand(moment.shape, generator=generator, device=moment.device) * (2 * math.pi)
    return torch.polar(moment.abs(), angle.to(moment.abs().dtype))


def concordance(moment: torch.Tensor, eps: float = EPS):
    """A9.1. Returns (shape, kappa).

    shape: (B, C, P, n_bands, n_bands) indexed [target j, source i]: row j is
    s_j padded with zeros to n_bands entries. kappa: (B, C, P, n_bands)
    complex, sum_i Z~_ij / max(sum_i |Z~_ij|, eps); band 0 has no slower band
    and is 0.
    """
    kappa = moment.sum(dim=-2) / moment.abs().sum(dim=-2).clamp_min(eps)
    return moment.transpose(-1, -2), kappa


def pair_pattern(moment: torch.Tensor) -> torch.Tensor:
    """v: the i < j entries of Z~ as one vector, (B, C, P, n_bands*(n_bands-1)/2)."""
    nb = moment.shape[-1]
    i, j = torch.triu_indices(nb, nb, offset=1, device=moment.device)
    return moment[..., i, j]


def repetition(moment: torch.Tensor, max_lag: int = MAX_LAG, eps: float = EPS) -> torch.Tensor:
    """A9.2. r^(p)(tau) = <v^(p), v^(p+tau)> / (|v^(p)| |v^(p+tau)| + eps).

    Hermitian inner product, conjugate on the first argument. Returns complex
    (B, C, P, 2*max_lag) with lags ordered -max_lag..-1, 1..max_lag; a lag that
    leaves the window is 0.
    """
    v = pair_pattern(moment)
    P = v.shape[-2]
    norm = v.abs().square().sum(dim=-1).sqrt()
    out = torch.zeros(*v.shape[:-1], 2 * max_lag, dtype=v.dtype, device=v.device)
    for tau in range(1, min(max_lag, P - 1) + 1):
        inner = (v[..., : P - tau, :].conj() * v[..., tau:, :]).sum(dim=-1)
        r = inner / (norm[..., : P - tau] * norm[..., tau:] + eps)
        out[..., : P - tau, max_lag + tau - 1] = r                 # lag +tau at patch p
        out[..., tau:, max_lag - tau] = r.conj()                   # lag -tau at patch p + tau
    return out


def lags(max_lag: int = MAX_LAG) -> list[int]:
    return list(range(-max_lag, 0)) + list(range(1, max_lag + 1))
