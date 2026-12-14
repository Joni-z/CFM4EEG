"""The two morphology operators of docs/2-method-data.md A9, as pure functions of the local moment.

Plan: experiments/audits/morphology-operators-plan-20261215.md. Nothing here has
parameters. ``normalized_moment`` gives the shared quantity Z~; ``concordance``
is A9.1 (shape code s_j and concordance kappa_j); ``repetition`` is A9.2 (complex
lag similarity r(tau) of the 120-pair pattern v); ``scramble_phase`` is the
control of both (each Z~_ij keeps its modulus, its argument becomes an
independent uniform phase). The functions of the repetition operator live in
``paclock_bench.models.paclock.frontend.morphology`` since gate G2 (the model
uses them); concordance failed gate G0 and stays here.
"""
from __future__ import annotations

import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from paclock_bench.models.paclock.frontend.morphology import (  # noqa: E402,F401
    EPS, MAX_LAG, lags, normalized_moment, pair_pattern, repetition, scramble_phase)


def concordance(moment: torch.Tensor, eps: float = EPS):
    """A9.1. Returns (shape, kappa).

    shape: (B, C, P, n_bands, n_bands) indexed [target j, source i]: row j is
    s_j padded with zeros to n_bands entries. kappa: (B, C, P, n_bands)
    complex, sum_i Z~_ij / max(sum_i |Z~_ij|, eps); band 0 has no slower band
    and is 0.
    """
    kappa = moment.sum(dim=-2) / moment.abs().sum(dim=-2).clamp_min(eps)
    return moment.transpose(-1, -2), kappa
