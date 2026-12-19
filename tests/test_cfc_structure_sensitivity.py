"""Reference and end-to-end checks using only generated inputs."""
import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.metrics import auc, cohen_kappa_score, precision_recall_curve, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/experiments"))
import cfc_structure_sensitivity as audit
import cfc_structure_probe as probe


@pytest.mark.parametrize("metric", ["cohen_kappa", "pr_auc", "auroc"])
@pytest.mark.parametrize("equal", [True, False])
def test_weighted_replay_with_ties(metric, equal):
    rng = np.random.default_rng(193)
    y = rng.integers(0, 5 if metric == "cohen_kappa" else 2, 3121)
    pred = rng.integers(0, 5, len(y))
    w = 1/rng.integers(1, 55, len(y)) if equal else None
    if metric == "cohen_kappa":
        expected = cohen_kappa_score(y, pred, sample_weight=w)
    elif metric == "pr_auc":
        p, r, _ = precision_recall_curve(y, pred, sample_weight=w)
        expected = auc(r, p)
    else:
        expected = roc_auc_score(y, pred, sample_weight=w)
    assert audit.score(y, pred, metric, w) == pytest.approx(expected, abs=1e-12)


def test_validation_uses_training_cuts_and_mixed_strata_only():
    train = np.zeros((4, 4))
    train[:, 0] = np.arange(4)
    val = np.zeros((9, 4))
    val[:, 0] = [0, 0, 0, 0, 0, 1, 1, 2, 999]
    g, cuts = audit.strata(train, val)
    np.testing.assert_allclose(cuts[:, 0], [1, 2])
    assert g[5] == g[0]+1 and g[-1] == g[0]+2
    y = np.array([0, 0, 1, 1, 1, 0, 1, 1, 1])
    pred = np.array([0, 1, 1, 2, 3, 1, 0, 1, 0])
    row = audit.stratified(train, val, y, {"a": pred, "b": -pred}, [("a", "b")])
    assert row["mixed"] == 2 and row["populated"] == 3
    assert row["windows"]["kept"] == 7 and row["positive"]["kept"] == 4
    assert row["pairs"] == dict(kept=7, total=18, fraction=7/18)
    assert row["scores"]["a"] == pytest.approx(5.5/7)
    assert row["contrasts"]["a-b"] == pytest.approx(4/7)
    val[:, 0] = y*5
    empty = audit.stratified(train, val, y, {"a": pred, "b": -pred}, [("a", "b")])
    assert empty["scores"]["a"] is None and empty["contrasts"]["a-b"] is None


def test_anonymous_patient_single_class():
    rows = audit.patients(np.array([1, 1, 1, 0]), {"a": np.arange(4), "b": -np.arange(4)},
                          np.array([12, 12, 567, 567]), "auroc", [("a", "b")])
    assert [r["index"] for r in rows] == [1, 2]
    assert rows[0]["contrasts"]["a-b"] is None and rows[1]["contrasts"]["a-b"] == -1


@pytest.mark.parametrize("d", ["tuev", "chbmit"])
def test_bound_prediction_replay(tmp_path, monkeypatch, d):
    # Build a miniature report with the actual probe inventory and sklearn scorer.
    atlas = audit.atlas
    root = tmp_path / "root"
    folder = tmp_path / "data" / d
    folder.mkdir(parents=True)
    path, _ = atlas.paths(root, d)
    path.mkdir(parents=True)
    base = root / "CFM4EEG-v6-atlas-20261215" / "results" / d
    base.mkdir(parents=True)
    plan = Path(__file__).parents[1] / "experiments/audits/cfc-structure-20261219/sensitivity-plan.md"
    (tmp_path / plan.name).write_bytes(plan.read_bytes())
    monkeypatch.setattr(audit, "__file__", str(tmp_path / plan.name))
    rng = np.random.default_rng(101)
    n = 192
    y_full = np.arange(n) % (2 if d == "chbmit" else 6)
    first = np.arange(n) // 3 * 3
    held = first > 9
    checked = {}
    inputs = dict(dataset=d, files={})
    summary = dict(dataset=d, names=["cycles"])
    manifest = {"splits": {}}
    for s, aug in zip(atlas.SPLITS, [1781, 90, 162]):
        manifest["splits"][s] = dict(n_windows=n, n_augmented_positive=aug)
        for p, a in [(path / f"{s}_labels.npy", y_full),
                     (base / f"{s}_summaries.npy", rng.normal(size=(n, 114)))]:
            np.save(p, a)
            inputs["files"][p.name] = atlas.sha(p)
        np.save(folder / f"{s}_X.npy", rng.normal(size=(n, 6)))
        summary[s] = atlas.sha(folder / f"{s}_X.npy")
        if s != "train":
            np.savez(folder / f"{s}_groups.npz", first=first)
            np.save(folder / f"{s}_held.npy", held)
            np.save(folder / f"{s}_patient.npy", first//60+550)
            for key in ("groups.npz", "held.npy", "patient.npy"):
                checked[f"{s}_{key}"] = atlas.sha(folder / f"{s}_{key}")
    atlas.write_json(path / "manifest.json", manifest)
    monkeypatch.setitem(atlas.COHORTS, d, ((n, n, n), atlas.sha(path / "manifest.json")))
    for label, item in [("input", inputs), ("summary", summary)]:
        dst = folder / f"{label}.json"
        atlas.write_json(dst, item)
        checked["inputs" if label == "input" else label] = atlas.sha(dst)
    atlas.write_json(folder / "checked.json", checked)
    result = dict(dataset=d, checked=checked, tasks={})
    for task, pair in {"full": None, **probe.PAIRS.get(d, probe.DEFAULT_PAIR)}.items():
        take, y = audit.subset(y_full, pair)
        metric = probe.va.METRICS.get(d, "cohen_kappa") if pair is None else "auroc"
        record = dict(arms={}, contrasts={}, labels=pair, metric=metric,
                      counts={s: np.bincount(y).tolist() for s in atlas.SPLITS})
        (folder / task).mkdir()
        groups = first[take]
        w = 1 / np.bincount(groups)[groups]
        for name, t, arm in probe.jobs():
            if (name, t) != (d, task):
                continue
            pred = rng.integers(0, 6, len(y))
            dst = folder / task / f"{arm}.npz"
            np.savez(dst, val=pred, test=pred)
            keep = held[take]
            entry = dict(n=len(y), excluded=int((~keep).sum()),
                         score=probe.va.score(y, pred, metric), equal=probe.va.score(y, pred, metric, w),
                         held=probe.va.score(y[keep], pred[keep], metric))
            record["arms"][arm] = dict(val=entry, test=entry, predictions=atlas.sha(dst))
        pairs = list(probe.COMPARE if pair is None else probe.BCOMPARE)
        if pair and d in ("tuev", "iiic"):
            pairs.extend((a, b) for a, b in probe.COMPARE if a in ("AACsync", "envsync")
                         and (a, b) not in pairs)
        for a, b in pairs:
            delta = {("value" if k == "score" else k):
                     record["arms"][a]["val"][k] - record["arms"][b]["val"][k]
                     for k in ("score", "equal", "held")}
            record["contrasts"][a+"-"+b] = dict(val=delta, test=delta)
        result["tasks"][task] = record
    atlas.write_json(folder / "results.json", result)
    index = tuple(atlas.COHORTS).index(d)
    audit.verify(root, folder.parent, index)
    report = audit.read(folder / "sensitivity.json")
    assert report["passed"] and report["max_abs"] < 1e-10
    assert report["stratified"]["target"]["pairs"]["kept"] > 0
    if d == "chbmit":
        assert report["patients"]["full"]["val"][0]["index"] == 1
    else:
        assert "envsync-envmirror" in report["stratified"]["target"]["contrasts"]
    with pytest.raises(ValueError, match="already exists"):
        audit.verify(root, folder.parent, index)
    (folder / "full/F.npz").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="prediction hash"):
        audit.verify(root, folder.parent, index)
