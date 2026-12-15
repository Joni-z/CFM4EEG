"""Numerical audit fixtures without any private inputs."""
import numpy as np
import pytest
from sklearn.exceptions import ConvergenceWarning

from scripts.experiments import iiic_shape_literal as literal


def test_draw_zero_full_order_before_filter_and_short_tail():
    n = 3 * 368 + 7
    labels = np.arange(n) % 6
    saved = dict(groups=np.arange(n) // 368,
                 draws=np.random.default_rng(20261215).integers(0, 4, (2000, 4)))
    m = literal.counts(n, 20261215, saved)
    y, weight, rows = literal.expand(labels, (2, 4), m)
    idx = np.flatnonzero(np.isin(labels, (2, 4)))
    expected = np.sort(np.concatenate([idx[idx // 368 == block] for block in saved["draws"][0]]))
    np.testing.assert_array_equal(idx[rows], expected)
    np.testing.assert_array_equal(y[rows], labels[expected] == 2)
    np.testing.assert_array_equal(weight, np.bincount(rows, minlength=len(idx)))
    saved["draws"][0, 0] += 1
    with pytest.raises(AssertionError):
        literal.counts(n, 20261215, saved)


def test_compressed_and_expanded_auc():
    rng = np.random.default_rng(6)
    y = (rng.random(130) > .75).astype(int)
    target = rng.integers(0, 2, size=70)
    train, val = rng.normal(size=(130, 11)), rng.normal(size=(70, 11))
    tr, va = [literal.expand(z, (1, 0), rng.integers(0, 5, len(z))) for z in (y, target)]
    auc, iters, retry = literal.pilot.refit(train, val, y, target, tr[1], va[1])
    ref = dict(auc=auc, iterations=iters, retry=retry)
    result = literal.compare_fit(train, val, tr, va, ref)
    assert result["literal_minus_compressed"] == pytest.approx(0)
    assert result["validation_expansion_delta"] == pytest.approx(0)
    assert result["literal"]["converged"]


def test_repeat_nonconvergence_reported(monkeypatch):
    import warnings

    def fail(self, x, y):
        self.n_iter_ = [self.max_iter]
        warnings.warn("did not converge", ConvergenceWarning)

    monkeypatch.setattr(literal.LogisticRegression, "fit", fail)
    x = np.zeros((2, 4))
    part = literal.expand(np.arange(2), (0, 1), np.ones(2, int))
    result = literal.compare_fit(x, x, part, part, dict(auc=.5, iterations=2, retry=False))
    assert [a["iterations"] for a in result["literal"]["attempts"]] == [5000, 20000]
    assert not result["literal"]["converged"]
    assert "literal_minus_compressed" not in result
