"""The two A9 operators as pure functions (scripts/experiments/morphology_operators.py)."""
import math
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "experiments"))
from morphology_operators import (MAX_LAG, concordance, lags, normalized_moment, pair_pattern,  # noqa: E402
                                  repetition, scramble_phase)
from paclock_bench.models.paclock.frontend.triaxial import patch_pac_vector  # noqa: E402


def signals(seed=0, B=2, C=3, nb=6, T=400):
    g = torch.Generator().manual_seed(seed)
    phase = torch.polar(torch.ones(B, C, nb, T), torch.rand(B, C, nb, T, generator=g) * 2 * math.pi)
    amplitude = torch.rand(B, C, nb, T, generator=g) + 0.1
    return phase, amplitude


def random_moment(seed=0, B=2, C=3, P=12, nb=6):
    g = torch.Generator().manual_seed(seed)
    z = torch.polar(torch.rand(B, C, P, nb, nb, generator=g), torch.rand(B, C, P, nb, nb, generator=g) * 2 * math.pi)
    return z * torch.ones(nb, nb).triu(diagonal=1)


def test_normalized_moment_is_the_model_moment_over_the_target_spread():
    phase, amplitude = signals()
    P = 8
    z = normalized_moment(phase, amplitude, P)
    raw = patch_pac_vector(phase, amplitude, P, normalize=False)
    spread = amplitude.reshape(2, 3, 6, P, 50).var(dim=-1, unbiased=False).sqrt()      # (B,C,nb,P)
    expected = raw / spread.permute(0, 1, 3, 2).unsqueeze(-2)
    upper = torch.ones(6, 6, dtype=torch.bool).triu(diagonal=1)
    assert torch.allclose(z[..., upper], expected[..., upper], atol=1e-5)
    assert torch.all(z[..., ~upper] == 0)
    assert float(z.abs().max()) <= 1 + 1e-5                                           # Cauchy-Schwarz


def test_concordance_values_and_shape_code():
    z = random_moment()
    shape, kappa = concordance(z)
    assert shape.shape == z.shape and torch.equal(shape[..., 4, 1], z[..., 1, 4])     # row j, source i
    assert torch.all(shape[..., 2, 3:] == 0)                                          # padded with zeros
    assert torch.all(kappa[..., 0] == 0)                                              # no slower band
    assert torch.allclose(kappa[..., 1].abs(), torch.ones(2, 3, 12), atol=1e-4)       # one term
    assert float(kappa.abs().max()) <= 1 + 1e-5
    aligned = z.abs() * torch.exp(torch.tensor(0.7j))                                 # one common phase
    _, k = concordance(aligned)
    assert torch.allclose(k[..., 1:], torch.exp(torch.tensor(0.7j)).expand_as(k[..., 1:]), atol=1e-4)


def test_repetition_of_a_repeated_pattern():
    z = random_moment(P=12)
    z[:, :, 5] = z[:, :, 2] * 1.7                              # the pattern of patch 2 returns at patch 5, larger
    z[:, :, 9] = -z[:, :, 2]                                   # and at patch 9 with opposite polarity
    r = repetition(z, max_lag=8)
    assert r.shape == (2, 3, 12, 16) and lags(8)[8 + 3 - 1] == 3
    assert torch.allclose(r[:, :, 2, 8 + 3 - 1], torch.ones(2, 3, dtype=r.dtype), atol=1e-4)      # lag +3 at patch 2
    assert torch.allclose(r[:, :, 5, 8 - 3], torch.ones(2, 3, dtype=r.dtype), atol=1e-4)          # lag -3 at patch 5
    assert torch.allclose(r[:, :, 2, 8 + 7 - 1], -torch.ones(2, 3, dtype=r.dtype), atol=1e-4)     # lag +7: polarity
    assert float(r[:, :, 2, 8 + 1 - 1].abs().max()) < 0.6                                         # another pattern
    assert float(r.abs().max()) <= 1 + 1e-5


def test_repetition_lags_outside_the_window_are_zero_and_negative_lags_are_conjugates():
    z = random_moment(P=6)
    r = repetition(z, max_lag=8)
    assert torch.all(r[:, :, :, 8 + 6 - 1:] == 0) and torch.all(r[:, :, :, : 8 - 5] == 0)        # |lag| >= 6
    assert torch.all(r[:, :, 4, 8 + 2 - 1] == 0) and torch.all(r[:, :, 1, 8 - 2] == 0)           # leaves the window
    assert torch.allclose(r[:, :, 3, 8 - 2], r[:, :, 1, 8 + 2 - 1].conj())
    v = pair_pattern(z)
    manual = (v[0, 0, 1].conj() * v[0, 0, 3]).sum() / (v[0, 0, 1].norm() * v[0, 0, 3].norm() + 1e-6)
    assert torch.allclose(r[0, 0, 1, 8 + 2 - 1], manual, atol=1e-6)


def test_scramble_keeps_moduli_and_removes_the_repetition():
    z = random_moment(P=12, nb=16)
    z[:, :, 6] = z[:, :, 2]
    g = torch.Generator().manual_seed(1)
    s = scramble_phase(z, g)
    assert torch.allclose(s.abs(), z.abs(), atol=1e-6)
    assert torch.allclose(repetition(z)[:, :, 2, MAX_LAG + 4 - 1].real, torch.ones(2, 3), atol=1e-4)
    assert float(repetition(s)[:, :, 2, MAX_LAG + 4 - 1].abs().max()) < 0.5
    assert float(concordance(s)[1][..., 8:].abs().mean()) < float(concordance(z.abs().to(z.dtype))[1][..., 8:].abs().mean())
