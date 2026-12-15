"""Synthetic-only checks for the IIIC validation comparisons."""
import json

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from scripts.experiments import iiic_shape_stats as st


def _arrays(seed=16):
    rng = np.random.default_rng(seed)
    models, signal = {}, {}
    for split, reps in (("train", 38), ("val", 18)):
        y = np.tile(np.arange(6), reps)
        rng.shuffle(y)
        signal[split + "_labels"] = models[split + "_labels"] = y
        for name, k in (("spectrum", 4), ("lateral", 2), ("mi", 1)):
            signal[f"{split}_{name}"] = rng.normal(size=(len(y), k))
        signal[split + "_flat"] = rng.random(len(y)) < 0.12
        signal[split + "_lateral"][signal[split + "_flat"], 0] = np.nan
        for name in ("identity", "content", "measured"):
            models[f"{split}_{name}"] = rng.normal(size=(len(y), 5)).astype("f4")
    for model in ("measured", "identity"):
        models["val_logits_" + model] = rng.normal(size=(len(y), 6)).astype("f4")
    return models, signal


def test_midranks_ties_repeated_groups_and_empty_draws():
    y = np.array([0, 1, 1, 0, 0, 1, 0, 1])
    scores = np.array([.7, .7, .8, .1, .2, .2, .9, .1])
    groups = np.array([0, 1, 1, 2, 3, 2, 3, 1])
    counts = np.array([[1, 1, 1, 1], [1, 2, 1, 0], [0, 4, 0, 0], [1, 0, 0, 3]])
    result = st.weighted_aucs(y, scores, groups, counts)
    for j in (0, 1):
        rows = np.repeat(np.arange(len(y)), counts[j, groups])
        assert result[j] == pytest.approx(roc_auc_score(y[rows], scores[rows]))
    assert np.isnan(result[2:]).all()
    assert st.weighted_aucs(y, np.ones(len(y)), groups, counts)[0] == 0.5


def test_confusion_is_normalized_by_all_true_rows():
    # Unequal supports. Only 2->4 and 3->5 are morphology errors.
    y = np.array([0, 1, 2, 2, 2, 2, 3, 3, 4, 4, 5])
    pred = np.array([1, 1, 2, 4, 3, 5, 1, 5, 0, 4, 5])
    cm = np.bincount(6 * y + pred, minlength=36).reshape(1, 6, 6)
    k, rates = st.classification(cm)
    assert k[0] == pytest.approx(cohen_kappa_score(y, pred))
    expected = np.array([.25 + 0 + .5 + 1, .25 + .5, .25, .25, .5 + .5]) / 4
    np.testing.assert_allclose(rates[0], expected)
    cm[0, 4] = 0
    assert np.isnan(st.classification(cm)[1]).all()


def test_probe_training_pair_only_and_replay():
    models, signal = _arrays()
    tr = np.where(np.isin(signal["train_labels"], [2, 4]))[0]
    va = np.where(np.isin(signal["val_labels"], [2, 4]))[0]
    scores, params, details = st.probe(models, signal, "identity", tr, va, 2)
    y = (signal["train_labels"][tr] == 2).astype(int)

    def design(split, idx):
        return np.hstack([signal[split + "_spectrum"][idx], signal[split + "_lateral"][idx],
                          models[split + "_identity"][idx]]).astype("f8")

    train, val = design("train", tr), design("val", va)
    md = np.nanmedian(train, axis=0)
    scaler = StandardScaler()
    tx = scaler.fit_transform(np.where(np.isnan(train), md, train))
    vx = scaler.transform(np.where(np.isnan(val), md, val))
    check = LogisticRegression(solver="lbfgs", C=.1, tol=1e-6, class_weight="balanced",
                               max_iter=5000).fit(tx, y)
    np.testing.assert_allclose(scores, check.decision_function(vx), atol=1e-9)
    np.testing.assert_allclose(params["median"], md, atol=1e-15)
    np.testing.assert_allclose(params["mean"], scaler.mean_, atol=1e-14)
    np.testing.assert_allclose(params["scale"], scaler.scale_, atol=1e-14)
    np.testing.assert_allclose(scores, vx @ params["coef"] + params["intercept"])
    assert details["n_features"] == 11
    signal["train_lateral"][tr, 0] = np.nan
    with pytest.raises(ValueError, match="no finite"):
        st.probe(models, signal, "identity", tr, va, 2)


def test_resampling_on_full_window_order_and_patient_codes():
    subject = np.array([15, 3, 4, 15, 3, 3, 4])
    groups, draws, counts = st.resampling(subject, 13)
    np.testing.assert_array_equal(groups, [2, 0, 1, 2, 0, 0, 1])
    ref = np.random.default_rng(20261215).integers(0, 3, size=(13, 3))
    np.testing.assert_array_equal(draws, ref)
    assert draws.dtype == np.int64
    for d, c in zip(draws, counts):
        np.testing.assert_array_equal(c, np.bincount(d, minlength=3))


def test_all_draws_preserve_pairs_orientation_and_flat_selection(tmp_path):
    models, signal = _arrays()
    y = signal["val_labels"]
    raw = st.predictions(models, signal, tmp_path)
    assert raw["logits"].dtype == models["val_logits_identity"].dtype
    assert raw["scores"].shape == (4, 8, len(y))
    assert (tmp_path / "fits.npz").is_file()
    keep = ~signal["val_flat"]
    groups, draws, counts = st.resampling(np.arange(len(y)) // 14, 20)
    report, boot = st.statistics(raw, keep, groups, counts)
    by_key = report["auc"]
    assert by_key["2v4"]["scores"]["MI"]["n_valid"] == 20
    all_rows = np.arange(len(y))
    logits = raw["logits"].astype(float)
    for j, (p, n) in enumerate(((2, 4), (3, 5), (2, 3), (4, 5))):
        outside = ~np.isin(y, [p, n])
        assert np.isnan(raw["scores"][j][:, outside]).all()
        for i, model in enumerate(("measured", "identity")):
            diff = logits[i, :, p] - logits[i, :, n]
            np.testing.assert_array_equal(raw["scores"][j, 6 + i, ~outside], diff[~outside])
    for d, idx in enumerate(draws):
        rows = np.concatenate([all_rows[groups == g] for g in idx])
        rows = rows[keep[rows]]
        for m in range(2):
            expected = cohen_kappa_score(y[rows], logits[m, rows].argmax(1))
            assert boot["kappa"][d, m] == pytest.approx(expected)
        for j, (p, n) in enumerate(((2, 4), (3, 5), (2, 3), (4, 5))):
            rr = rows[np.isin(y[rows], [p, n])]
            for a in range(8):
                expected = roc_auc_score(y[rr] == p, raw["scores"][j, a, rr])
                assert boot["auc"][d, j, a] == pytest.approx(expected)
    delta = boot["auc"][:, :, 6] - boot["auc"][:, :, 7]
    for name, dist in (("morphology", delta[:, :2].mean(1)),
                       ("spatial", delta[:, 2:].mean(1)),
                       ("morphology_minus_spatial", delta[:, :2].mean(1) - delta[:, 2:].mean(1))):
        result = by_key[name]["contrasts"]["logit_measured-logit_identity"]
        np.testing.assert_allclose(result["ci"], np.quantile(dist, [.025, .975]), atol=1e-14)
    json.dumps(report, allow_nan=False)


def test_full_private_outputs_and_refuse_changed_inputs(tmp_path, monkeypatch):
    """Exercise the exact .npy contracts with small, fabricated cohorts."""
    rng = np.random.default_rng(51)
    models, signal = tmp_path / "models", tmp_path / "signal"
    models.mkdir()
    signal.mkdir()
    labels, references, counts = {}, {}, {}
    plan = tmp_path / "plan.md"
    plan.write_text("synthetic")
    monkeypatch.setattr(st, "PLAN", st.sha(plan))
    monkeypatch.setattr(st, "N_BOOT", 8)
    for split, reps in (("train", 8), ("val", 5)):
        y = np.tile(np.arange(6), reps)
        rng.shuffle(y)
        counts[split] = [reps] * 6
        for folder in (models, signal):
            np.save(folder / f"{split}_labels.npy", y)
        labels[split] = st.sha(signal / f"{split}_labels.npy")
        n = len(y)
        for arm in ("measured", "identity", "content"):
            np.save(models / f"{split}_{arm}", rng.normal(size=(n, 2048)).astype("f4"))
        for key, width in (("spectrum", 96), ("mi", 6), ("lateral", 16)):
            np.save(signal / f"{split}_{key}", rng.normal(size=(n, width)))
        np.save(signal / f"{split}_flat", np.arange(n) == 0)
        if split == "val":
            for key in ("measured", "identity"):
                logits = rng.normal(size=(n, 6)).astype("f4")
                np.save(models / f"val_logits_{key}", logits)
                references[key] = f"{cohen_kappa_score(y, logits.argmax(1)):.4f}"
    monkeypatch.setattr(st, "REFERENCE", references)
    monkeypatch.setattr(st, "LABELS", labels)
    monkeypatch.setattr(st, "COUNTS", counts)

    for folder in (models, signal):
        receipt = dict(
            plan_sha256=st.PLAN, label_sha256=labels, manifest_sha256=st.MANIFEST,
            input_sha256={f"{s}_signals.npy": h for s, h in st.SIGNALS.items()},
            output_sha256={f.name: st.sha(f) for f in folder.glob("*.npy")},
            models={a: {"checkpoint_sha256": h, "seed": 0} for a, h in st.CHECKPOINTS.items()},
            status="passed", signal_sha256=st.SIGNALS, test_evaluated=False)
        (folder / "receipt.json").write_text(json.dumps(receipt))

    out = tmp_path / "new"
    st.analyze(models, signal, out, plan)
    report = json.loads((out / "report.json").read_text())
    assert report["primary_scheme"] == "block368"
    assert set(report["analyses"]) == {"block368", "block736", "primary_no_flat"}
    assert report["analyses"]["primary_no_flat"]["n"] == sum(counts["val"]) - 1
    assert set(report["probe_fits"]) == set(st.PAIR_NAMES)
    assert len(report["arrays_sha256"]) == 7
    for file, digest in report["arrays_sha256"].items():
        assert st.sha(out / file) == digest
    with np.load(out / "fits.npz") as fits, np.load(out / "predictions.npz") as scores:
        assert fits["2v4_measured_coef"].shape == (2160,)
        assert scores["scores"].shape == (4, 8, sum(counts["val"]))
    with pytest.raises(FileExistsError):
        st.analyze(models, signal, out, plan)
    with (signal / "train_spectrum.npy").open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="digest mismatch"):
        st.load_inputs(signal, "signal")
