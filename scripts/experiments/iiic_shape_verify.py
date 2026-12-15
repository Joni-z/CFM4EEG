"""Independent check of the frozen IIIC block analysis, using private files.

No imports from the original statistics implementation. Recompute ranks using
tied score groups, and decisions using explicit true-label destination lists.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score, confusion_matrix, roc_auc_score

PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
MANIFEST = "3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715"
WEIGHTS = {
    "measured": "0cf6c9e5bd4241a49a3f2da6337570be607bf91eae86eb4494565cf9c901a269",
    "identity": "cd7a1d9717be7e99173a8fa494c8d033b3b348f7c21d9dfb8b674fc2fb8b42e8",
}
PAIR = {"2v4": (2, 4), "3v5": (3, 5), "2v3": (2, 3), "4v5": (4, 5)}
ARMS = ("F", "B", "MI", "measured", "identity", "content", "logit_measured", "logit_identity")
COMPARE = (
    "B-F",
    "MI-B",
    "measured-B",
    "identity-B",
    "content-B",
    "measured-identity",
    "measured-content",
    "logit_measured-logit_identity",
)
DEST = ("correct", "morphology", "spatial", "both", "other_sz")
# True label -> predicted labels for correct, waveform, space and both errors.
OUTCOMES = {2: [2, 4, 3, 5], 3: [3, 5, 2, 4], 4: [4, 2, 5, 3], 5: [5, 3, 4, 2]}
MODELS = ("measured", "identity")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def auc_ranks(pos, scores, groups, counts, chunk=64):
    """Weighted area under ROC from ascending thresholds and half credit for ties."""
    order = scores.argsort()
    ids, y = groups[order], pos[order]
    limits = np.r_[0, np.flatnonzero(np.diff(scores[order])) + 1]
    areas = []
    with np.errstate(invalid="ignore"):
        for first in range(0, len(counts), chunk):
            row = counts[first : first + chunk, ids]
            p = np.add.reduceat(row * y, limits, axis=1)
            n = np.add.reduceat(row * ~y, limits, axis=1)
            below = n.cumsum(axis=1) - n * 0.5
            areas.append((below * p).sum(1) / (p.sum(1) * n.sum(1)))
    return np.concatenate(areas)


def decisions(truth, guess, groups, counts):
    kappa = []
    dest = []
    with np.errstate(invalid="ignore"):
        for draw in counts:
            w = draw[groups]
            cm = np.bincount(truth * 6 + guess, weights=w, minlength=36).reshape(6, 6)
            total = cm.sum()
            expected = cm.sum(0) @ cm.sum(1) / total**2
            observed = np.trace(cm) / total
            kappa.append((observed - expected) / (1 - expected))
            rows = []
            for label, labels in OUTCOMES.items():
                row = cm[label]
                rows.append(np.r_[row[labels], row[:2].sum()] / row.sum())
            dest.append(np.mean(rows, axis=0))
    return np.array(kappa), np.array(dest)


def compare(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-12, equal_nan=True)
    return float(np.nanmax(np.abs(np.asarray(actual) - expected), initial=0))


def check_leaf(leaf, values):
    valid = values[1:][np.isfinite(values[1:])]
    require(
        len(valid) == leaf["n_valid"] and len(valid) + leaf["n_invalid"] == len(values) - 1,
        "valid draws differ",
    )
    diff = compare(values[0], leaf["value"])
    if len(valid):
        diff = max(diff, compare(np.percentile(valid, [2.5, 97.5]), leaf["ci"]))
    else:
        require(leaf["ci"] is None, "unexpected interval")
    return diff


def verify_summary(report, auc, kappa, dest):
    errors = []
    summaries = {key: auc[:, i] for i, key in enumerate(PAIR)}
    summaries["morphology"] = (auc[:, 0] + auc[:, 1]) / 2
    summaries["spatial"] = (auc[:, 2] + auc[:, 3]) / 2
    summaries["morphology_minus_spatial"] = summaries["morphology"] - summaries["spatial"]
    for key, data in summaries.items():
        table = report["auc"][key]
        col = dict(zip(ARMS, data.T))
        for name in ARMS:
            errors.append(check_leaf(table["scores"][name], col[name]))
        for name in COMPARE:
            a, b = name.split("-")
            errors.append(check_leaf(table["contrasts"][name], col[a] - col[b]))
    for i, name in enumerate((*MODELS, "difference")):
        k = kappa[:, i] if i < 2 else kappa[:, 0] - kappa[:, 1]
        d = dest[:, i] if i < 2 else dest[:, 0] - dest[:, 1]
        errors.append(check_leaf(report["kappa"][name], k))
        for outcome, values in zip(DEST, d.T):
            errors.append(check_leaf(report["destinations"][name][outcome], values))
    return len(errors), max(errors)


def replay(raw, keep, groups, counts, report, stored):
    """Recheck the private draws, the unweighted sample and every summary."""
    y = raw["y"]
    np.testing.assert_array_equal(np.bincount(y[keep], minlength=6), report["class_counts"])
    require(
        keep.sum() == report["n"]
        and report["n_groups"] == counts.shape[1]
        and report["n_occupied_groups"] == len(np.unique(groups[keep])),
        "cohort mismatch",
    )
    auc = np.empty((len(counts), 4, 8))
    scores = raw["scores"]
    for j, (a, b) in enumerate(PAIR.values()):
        pair = (y == a) | (y == b)
        require(np.isnan(scores[j][:, ~pair]).all() and np.isfinite(scores[j][:, pair]).all(), "mask")
        for i, z in enumerate(raw["logits"].astype(float)):
            np.testing.assert_array_equal(scores[j, 6 + i, pair], z[pair, a] - z[pair, b])
        use = pair & keep
        pos = y[use] == a
        for i, values in enumerate(scores[j]):
            auc[:, j, i] = auc_ranks(pos, values[use], groups[use], counts)
            compare(auc[0, j, i], roc_auc_score(pos, values[use]))
    kappa = np.empty((len(counts), 2))
    dest = np.empty((len(counts), 2, 5))
    for i, model in enumerate(MODELS):
        pred = raw["logits"][i].argmax(1)[keep]
        actual = y[keep].astype(int)
        cm = confusion_matrix(actual, pred, labels=np.arange(6))
        np.testing.assert_array_equal(cm, report["confusions"][model])
        compare(100.0 * cm / cm.sum(1, keepdims=True), report["row_percent"][model])
        kappa[:, i], dest[:, i] = decisions(actual, pred, groups[keep], counts)
        compare(kappa[0, i], cohen_kappa_score(actual, pred))
    errors = {
        k: compare(v[1:], stored[k]) for k, v in (("auc", auc), ("kappa", kappa), ("destinations", dest))
    }
    count, maxdiff = verify_summary(report, auc, kappa, dest)
    return {
        "max_absolute_draw_errors": errors,
        "summary_count": count,
        "max_summary_error": maxdiff,
        "bootstrap_values": sum(stored[k].size for k in errors),
    }


def verify(models, signal, stats, out):
    report = json.loads((stats / "report.json").read_text())
    require(
        report["plan_sha256"] == PLAN
        and report["primary_scheme"] == "block368"
        and report["n_bootstrap"] == 2000
        and report["rng_seed"] == 20261215,
        "wrong plan",
    )
    require(
        report["scores"] == list(ARMS)
        and report["pairs"] == list(PAIR)
        and report["destination_order"] == list(DEST)
        and report["classes"] == ["Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"],
        "wrong order",
    )
    expected = {
        "predictions.npz",
        "fits.npz",
        "resampling_block368.npz",
        "resampling_block736.npz",
        "bootstrap_block368.npz",
        "bootstrap_block736.npz",
        "bootstrap_primary_no_flat.npz",
    }
    require(set(report["arrays_sha256"]) == expected, "incomplete private file list")
    require(
        report["manifest_sha256"] == MANIFEST
        and report["source_sha256"] == sha(Path(__file__).with_name("iiic_shape_stats.py")),
        "unexpected source",
    )
    for name, digest in report["arrays_sha256"].items():
        require(sha(stats / name) == digest, "private data changed " + name)
    with np.load(stats / "predictions.npz") as pred:
        raw = dict(pred)
    for name, folder in (("model", models), ("signal", signal)):
        path = folder / "receipt.json"
        require(sha(path) == report[name + "_receipt_sha256"], "receipt changed")
        rec = json.loads(path.read_text())
        require(rec["plan_sha256"] == PLAN and rec["manifest_sha256"] == MANIFEST, "input provenance")
        if name == "model":
            require(rec["test_evaluated"] is False, "unexpected test evaluation")
            for i, (model, ref_score) in enumerate(zip(MODELS, ("0.5388", "0.5629"))):
                cfg = rec["models"][model]
                require(cfg["seed"] == 0 and cfg["checkpoint_sha256"] == WEIGHTS[model], "weights")
                score = cohen_kappa_score(raw["y"], raw["logits"][i].argmax(1))
                require(f"{score:.4f}" == ref_score, "original score mismatch")
                compare(score, cfg["val_kappa"])
        else:
            require(rec["status"] == "passed", "signal replay failed")
        keys = ["labels", "flat"] if name == "signal" else ["labels", "logits_measured", "logits_identity"]
        for key in keys:
            f = folder / f"val_{key}.npy"
            require(sha(f) == rec["output_sha256"][f.name], "source changed")
            ref = (
                raw[{"labels": "y", "flat": "flat"}[key]]
                if key in ("labels", "flat")
                else (raw["logits"][MODELS.index(key.removeprefix("logits_"))])
            )
            np.testing.assert_array_equal(np.load(f), ref)
    np.testing.assert_array_equal(np.bincount(raw["y"]), [2901, 3092, 2240, 2402, 2407, 2736])
    checks = {}
    for scheme, block in (("block368", 368), ("block736", 736), ("primary_no_flat", 368)):
        groups = np.arange(15778) // block
        size = groups.max() + 1
        draws = np.random.default_rng(20261215).integers(0, size, (2000, size))
        with np.load(stats / f"resampling_block{block}.npz") as sample:
            np.testing.assert_array_equal(sample["groups"], groups)
            np.testing.assert_array_equal(sample["draws"], draws)
        counts = np.vstack([np.ones(size, int), [np.bincount(row, minlength=size) for row in draws]])
        keep = ~raw["flat"] if scheme == "primary_no_flat" else np.ones(len(groups), bool)
        with np.load(stats / ("bootstrap_" + scheme + ".npz")) as arrays:
            checks[scheme] = replay(raw, keep, groups, counts, report["analyses"][scheme], arrays)
        print(scheme, checks[scheme], flush=True)
    result = {
        "checks": checks,
        "plan": PLAN,
        "source": sha(__file__),
        "job": os.getenv("SLURM_JOB_ID"),
        "report": sha(stats / "report.json"),
        "status": "passed",
    }
    with out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("models", "signal", "stats", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    verify(**vars(parser.parse_args()))
