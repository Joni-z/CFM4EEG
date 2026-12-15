"""Check weighted prediction replay independently of the private EEG arrays."""
import numpy as np
from scripts.experiments.v6_readout_sensitivity import traces, verify, summary


def test_weighted_recomputation_and_clipping():
    rng = np.random.default_rng(9001)
    y = rng.integers(6, size=70)
    yhat = np.where(np.arange(70) % 3 == 1, y, rng.integers(6, size=70))
    t = rng.normal(size=(70, 18))
    pred = t.copy()
    pred[:, :9] *= -1
    w = np.linspace(.05, 1., 70)
    blocks = np.arange(70) // 10
    counts = rng.multinomial(7, [1/7] * 7, size=11)
    args = y, yhat, t, pred, w, blocks, counts
    s = traces(*args)
    assert verify(s, *args) < 1.e-12
    np.testing.assert_allclose(s[:, 0], .5)


def test_invalid_draw_retained_in_count_only():
    r = np.array([[.1, .3], [.4, .3], [np.nan, .5], [.4, .5]])
    i = np.array([[.2, .1], [.2, .1], [.4, .1], [.3, .4]])
    out = summary(r, i)
    assert out["kappa"]["invalid_draws"] == 0
    assert out["clipped_pac_r2"]["invalid_draws"] == 1
    assert out["clipped_pac_r2"]["difference"]["value"] == -.1
    np.testing.assert_allclose(out["clipped_pac_r2"]["difference"]["ci95"], [.1025, .1975])
