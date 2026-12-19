"""CFC descriptor checks on synthetic arrays. No private EEG inputs."""
import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/experiments"))
import cfc_structure_features as features
import mechanism_indicators as grid
import v6_cluster


@pytest.mark.parametrize("samples", [1000, 2000, 6000])
def test_grid_and_cluster_parity(samples):
    x = np.random.default_rng(20261219).normal(size=(3, 2, samples))
    result = features.extract(x, "tuev")
    assert tuple(result) == features.NAMES
    assert all(v.shape == (3, 2) for v in result.values())
    flat = x.reshape(-1, samples)
    prior = grid.indicators(flat)
    for k, name in {"P": "persistence", "H": "harmonicity", "B": "broadband",
                    "cycles": "cycles"}.items():
        np.testing.assert_allclose(result[k].ravel(), prior[name][:, 0], atol=1e-10)
    p, r = v6_cluster.patch_statistics(flat)
    np.testing.assert_allclose(result["P"].ravel(), p, atol=1e-10)
    np.testing.assert_allclose(result["R"].ravel(), r, atol=1e-10)
    assert np.all(result["B"] <= result["active"] + 1e-12)
    assert np.all(result["Bnorm"] <= 1 + 1e-12)


@pytest.mark.parametrize("dataset,channels", [("iiic", 16), ("isruc", 6), ("chbmit", 16)])
def test_batch_independence_and_lead_pair_controls(dataset, channels):
    x = np.random.default_rng(123).normal(size=(5, channels, 1000))
    x[0, 0] = 0
    out = features.extract(x, dataset, start=111)
    many = [features.extract(x[i:i+2], dataset, start=111+i) for i in (0, 2, 4)]
    for k, col in out.items():
        np.testing.assert_array_equal(col, np.concatenate([o[k] for o in many]))
        assert np.isnan(col[0, 0])
    pair = 4 if channels == 16 else 3
    for k in ("AACsync", "AACshift", "AACmirror"):
        np.testing.assert_array_equal(np.flatnonzero(np.isnan(out[k][0])), [0, pair])
    y = x[2]
    f = np.fft.fftfreq(y.shape[-1], 1 / 200)

    def analytic(lo, hi):
        return grid.analytic(np.fft.fft(y), f, (lo, hi), y.shape[-1])

    delta = analytic(.5, 4)
    theta = analytic(4, 8)
    d = abs(delta).reshape(channels, -1, 50).mean(-1)
    b = abs(analytic(13, 30)).reshape(channels, -1, 50).mean(-1)
    g = abs(analytic(30, {"iiic": 40, "isruc": 35}.get(dataset, 45)))
    for lead in range(channels):
        mirror = (lead + 3) % 6 if channels == 6 else lead ^ 4
        np.testing.assert_allclose(
            [out[k][2, lead] for k in ("AACsync", "AACshift", "AACmirror")],
            [abs(np.corrcoef(d[lead], ref)[0, 1])
             for ref in (b[lead], np.roll(b[lead], 10), b[mirror])], atol=1e-10)
        np.testing.assert_allclose(
            [out[k][2, lead] for k in ("AACdg", "AACtg")],
            [np.corrcoef(abs(a[lead]), g[lead])[0, 1] for a in (delta, theta)], atol=1e-10)


def test_constant_and_sparse_recurrence():
    z = np.zeros((1, 3, 20), np.complex128)
    z[0, 0] = 1 + 1j
    z[0, 1, [3, 7, 11, 15]] = 1
    z[0, 2, [1, 4, 10, 18]] = 1
    order, phase = features._randomness(1, 3, 20, 11, 0)
    out = {}
    features._recurrence(out, z, order, phase)
    np.testing.assert_allclose(out["R"], [[.9, .75, .25]])
    np.testing.assert_allclose(out["Rorder"][0, 0], 0, atol=1e-14)
    for lag in features.LAGS:
        np.testing.assert_allclose(out[f"lag{lag}"][0, 0], 0, atol=1e-14)
    for i in range(3):
        v = z[0, i]
        e = np.vdot(v, v).real
        means = []
        for perm in order[0]:
            p = v[perm]
            means.append(max(np.vdot(p[:-lag], p[lag:]).real / e for lag in features.LAGS))
        np.testing.assert_allclose(out["Rorder"][0, i], out["R"][0, i] - np.mean(means), atol=1e-14)
        np.testing.assert_allclose(out["Rshuffle"][0, i], means[0])
        # Direct mean over all ordered pairs for the expected dot under permutation.
        null = np.mean([(a*b.conjugate()).real for a, b in itertools.permutations(v, 2)])
        for lag in features.LAGS:
            expected = (np.vdot(v[:-lag], v[lag:]).real - (20 - lag)*null)/e
            np.testing.assert_allclose(out[f"lag{lag}"][0, i], expected, atol=1e-14)


def test_carrier_ties_and_short_cycles():
    phases = np.tile(np.linspace(-3, 3, 50), 8)
    x = np.stack([phases, phases / 4, phases])
    beta = np.tile([1j, -1, -1j, 1], (3, 100))
    h, n = features._carrier(x, beta, abs(beta))
    for idx in range(3):
        expected = grid._cep(x[idx], beta[idx])
        np.testing.assert_allclose([h[idx], n[idx]], expected)


def test_missing_and_single_lead():
    t = np.arange(1000) / 200
    x = np.stack([np.cos(2*np.pi*.6*t) + .1*np.sin(2*np.pi*18*t), np.zeros_like(t)])
    data = features.extract(x[:, None], "tuev")
    assert np.isnan(data["AACmirror"]).all()
    assert np.isnan(data["H"]).all() and np.isnan(data["Hppc"]).all()
    assert np.isfinite(data["AACsync"][0, 0])
    assert all(np.isnan(v[1, 0]) for v in data.values())
    with pytest.raises(ValueError):
        features.extract(np.zeros((3, 16, 505)), "tuev")


def test_mixed_missing_and_valid_rows():
    x = np.random.default_rng(888).normal(size=(3, 16, 1000))
    x[0, 2, 3] = np.nan
    x[-1, 15] = np.nan
    x[1, 12] = np.nan
    out = features.extract(x, "tuev")
    for i in range(len(x)):
        actual = features.extract(x[i:i+1], "tuev", start=i)
        for k, col in out.items():
            np.testing.assert_array_equal(col[i], actual[k][0])
            assert np.isnan(col[i, [2, 12, 15][i]])
