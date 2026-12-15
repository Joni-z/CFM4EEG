"""Edge cases for the independent reconstruction of IIIC contrasts."""

import numpy as np
import pytest
from sklearn.metrics import cohen_kappa_score, roc_auc_score

from scripts.experiments import iiic_shape_stats as stats
from scripts.experiments import iiic_shape_verify as verify


def test_rank_tie_and_missing_class():
    y = np.array([False, True, True, False, False, True])
    s = np.array([1.0, 1.0, 3.0, 2.0, 2.0, 2.0])
    groups = np.array([0, 1, 2, 0, 0, 1])
    counts = np.array([[1, 1, 1], [2, 3, 0], [0, 1, 1], [1, 0, 0]])
    vals = verify.auc_ranks(y, s, groups, counts, chunk=1)
    for i in (0, 1):
        ids = np.repeat(np.arange(len(s)), counts[i, groups])
        assert vals[i] == pytest.approx(roc_auc_score(y[ids], s[ids]))
    assert np.isnan(vals[2:]).all()


def test_error_directions_with_unequal_classes():
    y = np.array([0, 1, 2, 2, 3, 4, 5, 5, 5])
    guess = np.array([4, 5, 4, 4, 2, 3, 5, 0, 1])
    k, d = verify.decisions(y, guess, np.zeros(len(y), int), np.ones((1, 1)))
    assert k[0] == pytest.approx(cohen_kappa_score(y, guess))
    np.testing.assert_allclose(d[0], np.array([1 / 3, 1.0, 1.0, 1.0, 2 / 3]) / 4)


def test_replay_detects_swapped_scores_and_changed_quantiles():
    rng = np.random.default_rng(835)
    y = np.tile(np.arange(6), 20)
    z = rng.normal(size=(2, len(y), 6)).astype("f")
    scores = np.full((4, 8, len(y)), np.nan)
    for j, (a, b) in enumerate(verify.PAIR.values()):
        mask = (y == a) | (y == b)
        scores[j][:6, mask] = rng.integers(-1, 2, (6, mask.sum()))
        scores[j][6:, mask] = z[:, mask, a].astype(float) - z[:, mask, b].astype(float)
    raw = {"y": y, "scores": scores, "logits": z}
    groups, _, c = stats.resampling(np.arange(len(y)) // 9, 20)
    keep = rng.random(len(y)) > 0.1
    report, stored = stats.statistics(raw, keep, groups, c)
    args = (raw, keep, groups, np.vstack([np.ones(c.shape[1], int), c]), report, stored)
    result = verify.replay(*args)
    assert result["summary_count"] == 130
    scores[0, 6, y == 2] *= -1
    with pytest.raises(AssertionError):
        verify.replay(*args)
    scores[0, 6, y == 2] *= -1
    report["kappa"]["measured"]["ci"][0] += 0.01
    with pytest.raises(AssertionError):
        verify.replay(*args)
