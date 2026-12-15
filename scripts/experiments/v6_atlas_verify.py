"""Check S1 aggregate results from private outputs on the compute host.

Use materialized resamples and sklearn metrics. This file does not import the
atlas fitting code or its accelerated bootstrap implementation.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import numpy as np
from sklearn.metrics import auc, cohen_kappa_score, precision_recall_curve, roc_auc_score

PRIOR_EXTRACTOR = "8fb7e5cddc4e8a49288e0d58310d3ca6aee6bdce67f67bfd3595f5c9386fbe49"
PLAN = "ca5485b96794a852ce8435733900414c14c34d37e121d8ec9c0ec4eb4bec54d4"
NAMES = ["F", "P", "F+P"] + [f"shuffle_{seed}" for seed in range(4311, 4316)]


def digest(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def metric_value(y, pred, d, weights=None):
    if d == "tuab":
        return roc_auc_score(y, pred, sample_weight=weights)
    if d in {"tusz", "chbmit"}:
        precision, recall, _ = precision_recall_curve(y, pred, sample_weight=weights)
        return auc(recall, precision)
    return cohen_kappa_score(y, pred, sample_weight=weights)


def check_ci(vals, info):
    good = vals[np.isfinite(vals)]
    assert info["discarded"] == len(vals) - len(good)
    if len(good) < .9 * len(vals):
        assert info["ci"] is None
    else:
        np.testing.assert_allclose(np.percentile(good, [2.5, 97.5]), info["ci"], atol=1e-12, rtol=0)


def verify_extractor(root, data, folder, d):
    """Apply the archived 63-descriptor implementation, independently selecting the 19 features."""
    code = root / "CFM4EEG-priors-20261209" / "scripts" / "features.py"
    assert digest(code) == PRIOR_EXTRACTOR
    spec = importlib.util.spec_from_file_location("legacy_features", code)
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    ref.GAMMA_END.setdefault(d, 45)
    reports = {}
    for split in ("train", "val", "test"):
        raw = np.load(data / f"{split}_signals.npy", mmap_mode="r")
        flat = raw.reshape(-1, *raw.shape[-2:])
        idx = np.random.default_rng(7129).choice(len(flat), size=19, replace=False)
        archived = ref.extract(flat[idx], d)
        f, p = archived["frequency"], archived["cross_frequency"][..., :3]
        good = np.isfinite(f).all(axis=(1, 2)) & np.isfinite(p).all(axis=(1, 2))
        assert good.sum() >= 1
        features = np.concatenate([f[good], p[good]], -1).astype(np.float64)
        summary = np.stack((np.mean(features, 1), np.std(features, 1), np.min(features, 1),
                            np.max(features, 1), np.median(features, 1),
                            np.percentile(features, 75, axis=1) - np.percentile(features, 25, axis=1)), -1)
        cached = np.load(folder / f"{split}_summaries.npy", mmap_mode="r")[idx[good]]
        err = float(np.max(np.abs(cached - summary.reshape(cached.shape))))
        # Reference quantiles use f64 interpolation. Cache quantiles use f32
        # intermediates before promotion, so allow a few f32 ULPs.
        np.testing.assert_allclose(cached, summary.reshape(cached.shape), rtol=1e-6, atol=1e-6)
        reports[split] = dict(proposed=len(idx), finite=int(good.sum()), max_absolute_error=err)
    return reports


def verify(root, out, d):
    folder = out / d
    base = "data" if d in ("tuab", "chbmit") else "CFM4EEG-rebuild-20261021/data"
    data = root / base / "processed" / d
    report = json.loads((folder / "report.json").read_text())
    test = report["test"]
    assert report["dataset"] == d and report["plan"] == PLAN
    assert report["inputs"]["manifest"] == digest(data / "manifest.json")
    assert report["inputs"]["splits"]["test"]["source_sha256"]["test_labels.npy"] == digest(data / "test_labels.npy")
    assert report["prediction_sha256"] == digest(folder / "predictions.npz")
    assert report["bootstrap"]["sha256"] == digest(folder / "bootstrap.npz")
    assert report["analysis_sha256"] == digest(Path(__file__).with_name("v6_atlas.py"))
    assert report["inputs"]["code"] == digest(Path(__file__).with_name("v6_atlas_features.py"))
    features = verify_extractor(root, data, folder, d)
    y = np.load(data / "test_labels.npy").ravel()
    predictions = dict(np.load(folder / "predictions.npz"))
    bootstrap = dict(np.load(folder / "bootstrap.npz"))
    assert set(predictions) == set(NAMES)
    groups = np.arange(len(y)) // 368
    ngroups = int(groups.max()) + 1
    draws = np.random.default_rng(20261215).multinomial(ngroups, np.ones(ngroups) / ngroups, 2000)
    np.testing.assert_array_equal(draws, bootstrap["draws"])
    errors = []
    for key in NAMES:
        actual = metric_value(y, predictions[key], d)
        expected = test["scores"][key]["value"] if key in test["scores"] else test["permuted"][key]
        errors.append(abs(actual - expected))
        if key in test["scores"]:
            check_ci(bootstrap[key], test["scores"][key])
    check_ci(bootstrap["F+P"] - bootstrap["F"], test["increment"])
    check_ci(bootstrap["F+P"] - np.mean([bootstrap[k] for k in NAMES[3:]], 0), test["over_permuted"])
    delta = metric_value(y, predictions["F+P"], d) - metric_value(y, predictions["F"], d)
    errors.append(abs(delta - test["increment"]["value"]))
    vals = [metric_value(y, predictions[k], d) for k in NAMES[3:]]
    errors.append(abs(metric_value(y, predictions["F+P"], d) - np.mean(vals) - test["over_permuted"]["value"]))
    n_scores = 0
    sampled = np.linspace(0, len(draws) - 1, 10, dtype=int)
    for i in sampled:
        rows = np.repeat(np.arange(len(y)), draws[i][groups])
        for arm in NAMES:
            if len(np.unique(y[rows])) < 2 and d in ("tusz", "tuab", "chbmit"):
                assert np.isnan(bootstrap[arm][i])
                continue
            actual = metric_value(y[rows], predictions[arm][rows], d)
            errors.append(abs(actual - bootstrap[arm][i]))
            n_scores += 1
    # Recover source strength from file without using the weighted-median code.
    mi = np.load(folder / "mi.npy")
    names = report["classes"]
    pooled = {"tuev": {"pathological": [0, 1, 2], "non-brain": [3, 4], "periodic": [1, 2]},
              "iiic": {"periodic": [2, 3]}}.get(d, {})
    groups_by_label = {k: [j] for j, k in enumerate(names)} | pooled
    for j, key in enumerate(("delta-beta", "theta-gamma", "alpha-gamma")):
        row = report["mi"][key]
        reference = names.index(row["reference"])
        ref = float(np.quantile(mi[y == reference, j], .5, method="lower"))
        for label, stats in row["classes"].items():
            keep = np.isin(y, groups_by_label[label])
            assert keep.sum() == stats["n"]
            val = float(np.quantile(mi[keep, j], .5, method="lower"))
            errors.append(abs(val / ref - stats["ratio"]["value"]))
    if d == "tuev":
        raw = np.load(data / "test_signals.npy", mmap_mode="r")
        unique = [hashlib.blake2b(w, digest_size=20).hexdigest() for w in raw]
        _, group, count = np.unique(unique, return_inverse=True, return_counts=True)
        group = group.reshape(-1)
        assert len(count) == 3243
        weight = np.reciprocal(count[group].astype(float))
        np.testing.assert_allclose(np.bincount(group, weights=weight), 1)
        for arm in NAMES[:3]:
            actual = metric_value(y, predictions[arm], d, weight)
            errors.append(abs(actual - report["sensitivity"]["equal_waveform"]["scores"][arm]))
    assert np.isfinite(errors).all() and max(errors) < 1e-12, max(errors)
    result = dict(status="passed", dataset=d, verification_job=os.getenv("SLURM_JOB_ID"),
                  report_sha256=digest(folder / "report.json"), verifier_sha256=digest(__file__),
                  prior_extractor_sha256=PRIOR_EXTRACTOR, reference_feature_checks=features,
                  resampled_scores=n_scores, point_scores=len(NAMES), max_score_or_ratio_error=max(errors))
    (folder / "validation.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(result)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Python assertions must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dataset", required=True)
    args = parser.parse_args()
    verify(args.root, args.out, args.dataset)
