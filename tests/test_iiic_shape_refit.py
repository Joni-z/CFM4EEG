"""Synthetic checks for paired probe resampling and coefficient replay."""

import json
import sys

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from scripts.experiments import iiic_shape_refit as rf


def test_cli_prepare_binds_paths(tmp_path, monkeypatch):
    """Exercise argument dispatch before any fitting or reading of private inputs."""
    argv = ["iiic_shape_refit.py", "prepare"]
    for key in ("models", "signal", "stats", "out"):
        argv.extend(["--" + key, str(tmp_path / key)])
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(FileNotFoundError) as e:
        rf.main()
    assert e.value.filename == str(tmp_path / "stats" / "report.json")


def test_bootstrap_uses_full_splits_before_pair_filter():
    n = 1002
    counts = rf.block_draws(n, 20261215, 20)
    draws = np.random.default_rng(20261215).integers(0, 3, (20, 3))
    mask = np.arange(n) % 5 < 2
    for actual, draw in zip(counts, draws):
        ids = np.arange(n) // 368
        literal = np.concatenate([np.where((ids == k) & mask)[0] for k in draw])
        np.testing.assert_array_equal(actual[ids[mask]], np.bincount(literal, minlength=n)[mask])
    assert not np.array_equal(counts, rf.block_draws(n, 20261216, 20))


def test_weighted_fit_matches_literal_repetition():
    g = np.random.default_rng(31)
    a, b = g.normal(size=(315, 17)), g.normal(size=(106, 17))
    y, target = (a[:, 0] > 1).astype(int), (b[:, 0] > 1).astype(int)
    wt, wv = g.integers(0, 4, len(y)), g.integers(0, 4, len(target))
    pos_mass = rf.balanced_weights(y, wt)
    np.testing.assert_allclose(np.bincount(y, weights=pos_mass), [wt.sum() / 2] * 2)
    auc, iters, retried = rf.refit(a, b, y, target, wt, wv)
    ti = np.repeat(np.arange(len(y)), wt)
    vi = np.repeat(np.arange(len(target)), wv)
    model = LogisticRegression(C=0.1, tol=1e-6, class_weight="balanced").fit(a[ti], y[ti])
    assert auc == pytest.approx(roc_auc_score(target[vi], model.decision_function(b[vi])))
    assert iters > 0 and not retried
    with pytest.raises(ValueError):
        rf.balanced_weights(y, (y == 1).astype(int))


def test_probe_replay_detects_swaps_and_inconsistent_gradients():
    g = np.random.default_rng(22)
    a, b = g.normal(size=(70, 8)), g.normal(size=(25, 8))
    y = np.arange(70) % 2
    a[4, 1] = b[6, 3] = np.nan
    m = np.nanmedian(a, axis=0)
    scaler = StandardScaler().fit(np.where(np.isnan(a), m, a))
    tx = scaler.transform(np.where(np.isnan(a), m, a))
    vx = scaler.transform(np.where(np.isnan(b), m, b))
    model = LogisticRegression(C=0.1, tol=1e-6, class_weight="balanced").fit(tx, y)
    s = model.decision_function(vx)
    params = {
        "mean": scaler.mean_,
        "scale": scaler.scale_,
        "median": m,
        "coef": model.coef_[0],
        "intercept": model.intercept_[0],
    }
    out = rf.replay_probe(a.copy(), b.copy(), y, params, s)
    assert out["gradient_inf"] < 2e-5
    with pytest.raises(AssertionError):
        rf.replay_probe(a.copy(), b.copy(), y, params, s[::-1])
    with pytest.raises(ValueError, match="gradient"):
        rf.replay_probe(a.copy(), b.copy(), 1 - y, params, s)


def test_merge_paired_differences_no_cherry_picking(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    rf.dump(cache / "ready.json", {"plan": rf.PLAN})
    batch = tmp_path / "chunk"
    batch.mkdir()
    rf.dump(
        batch / "meta.json",
        {
            "code": rf.sha(rf.__file__),
            "cache": rf.sha(cache / "ready.json"),
            "start": 0,
            "stop": 4,
            "step": 1,
        },
    )
    for i in (0, 1, 3):
        both = {}
        for p in rf.PAIRS[:2]:
            both[p] = {
                arm: {"auc": 0.4 + 0.1 * j + 0.01 * i, "retry": False} for j, arm in enumerate(rf.ARMS)
            }
        rf.dump(batch / f"draw-{i:04d}.json", {"index": i, "results": both, "seconds": 2.0})
    rf.merge(cache, [batch], tmp_path / "out")
    report = json.loads((tmp_path / "out" / "refit.json").read_text())
    assert report["accepted_prefix"] == 2
    assert report["completed"] == 3
    assert report["prefix_fit_seconds"] == 4 and report["fit_seconds"] == 6
    assert report["excluded_after_gap"] == 1 and report["excluded_pairs_with_errors"] == 0
    x = report["contrasts"]["measured-identity"]["morphology"]
    assert x["ci"] == pytest.approx([-0.1, -0.1])
    with pytest.raises(ValueError, match="duplicate"):
        rf.merge(cache, [batch, batch], tmp_path / "never")
