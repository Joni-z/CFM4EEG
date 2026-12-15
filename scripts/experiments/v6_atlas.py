"""Fit the S1 whole-window PAC atlas and compute paired uncertainty on Torch.

Run v6_atlas_features.py first. See experiments/audits/v6-atlas-plan.md.
The exploratory ISRUC subject sensitivity is separate from frozen endpoints.
"""
import argparse
import json
import os
import warnings
from pathlib import Path

import numpy as np
import scipy
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import auc, cohen_kappa_score, precision_recall_curve, roc_auc_score
from sklearn.preprocessing import StandardScaler

if __package__:
    from . import v6_atlas_features as vf
else:
    import v6_atlas_features as vf

CLASSES = {
    "tuev": ["SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"],
    "iiic": ["Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"],
    "tusz": ["Non-seizure", "Seizure"],
    "isruc": ["W", "N1", "N2", "N3", "REM"],
    "tuab": ["Normal", "Abnormal"],
    "chbmit": ["Non-seizure", "Seizure"],
}
POOLS = {
    "tuev": {"pathological": [0, 1, 2], "non-brain": [3, 4], "periodic": [1, 2]},
    "iiic": {"periodic": [2, 3]},
}
METRICS = {"tuab": "auroc", "tusz": "pr_auc", "chbmit": "pr_auc"}
BANDS = ("delta-beta", "theta-gamma", "alpha-gamma")
SCORES = ("F", "P", "F+P")
SEEDS = tuple(range(4311, 4316))
ARMS = SCORES + tuple(f"shuffle_{s}" for s in SEEDS)
C_GRID = (1e-4, 1e-3, 1e-2, 1e-1)
NBOOT, BOOT_SEED = 2000, 20261215
# Logged sequence counts in numerical subject order. See the supplementary audit.
ISRUC_COUNTS = np.array([49, 43, 43, 42, 43, 42, 45, 44, 41, 43]) * 20


def score(y, pred, metric, weight=None):
    if metric == "cohen_kappa":
        return float(cohen_kappa_score(y, pred, sample_weight=weight))
    if metric == "auroc":
        return float(roc_auc_score(y, pred, sample_weight=weight))
    if metric != "pr_auc":
        raise ValueError(metric)
    precision, recall, _ = precision_recall_curve(y, pred, sample_weight=weight)
    return float(auc(recall, precision))


def fit(x, y, c):
    for max_iter in (1200, 5000):
        # L2 is the default for lbfgs in the archived and current sklearn.
        model = LogisticRegression(C=c, class_weight="balanced", solver="lbfgs",
                                   max_iter=max_iter, tol=1e-5)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model.fit(x, y)
        if not any(issubclass(w.category, ConvergenceWarning) for w in caught):
            return model
    raise RuntimeError(f"Probe failed to converge at C={c}")


def design(matrices, arm):
    """Make new copies to prevent fitted scaling leaking between arms."""
    rng = np.random.default_rng(int(arm.split("_")[1])) if arm.startswith("shuffle_") else None
    result = []
    for m in matrices:
        f, p = m[:, :96], m[:, 96:]
        if rng is not None:
            value = np.concatenate([f, p[rng.permutation(len(p))]], 1)
        elif arm == "F+P":
            value = m.copy()
        elif arm == "P":
            value = p.copy()
        elif arm == "F":
            value = f.copy()
        else:
            raise ValueError(arm)
        result.append(value)
    scaler = StandardScaler(copy=False)
    scaler.fit_transform(result[0])
    for matrix in result[1:]:
        scaler.transform(matrix)
    return result


def predict(model, x, metric):
    return model.predict(x) if metric == "cohen_kappa" else model.predict_proba(x)[:, 1]


def evaluate(root, d, matrices, labels, metric):
    y, yv, _ = labels
    validation, predictions, checks = {}, {}, {}
    for arm in ARMS:
        x, v, t = design(matrices, arm)
        records, candidates = [], []
        for c in C_GRID if arm == "F" else [validation["F"]["C"]]:
            model = fit(x, y, c)
            yp = predict(model, v, metric)
            records.append(dict(C=c, score=score(yv, yp, metric), iterations=int(model.n_iter_.max()),
                                max_iter=model.max_iter))
            candidates.append(model)
        idx = int(np.argmax([r["score"] for r in records]))
        chosen = records[idx]
        validation[arm] = dict(C=chosen["C"], score=chosen["score"], grid=records)
        if d in vf.CACHE and arm == "F":
            old = root / "CFM4EEG-priors-20261209" / "analysis" / d / "frequency.json"
            frozen = json.loads(old.read_text())
            checks = dict(reference_sha256=vf.sha(old), C=frozen["C"], score=frozen["score"],
                          difference=chosen["score"] - frozen["score"])
            vf.require(chosen["C"] == frozen["C"], f"Investigate validation C for {d}: {checks}")
            vf.require(abs(checks["difference"]) < 1e-10, f"Investigate validation score: {checks}")
        predictions[arm] = predict(candidates[idx], t, metric)
        print("fit", d, arm, chosen, flush=True)
        del x, v, t
    return validation, predictions, checks


def interval(value, estimates):
    estimates = np.asarray(estimates)
    valid = estimates[np.isfinite(estimates)]
    ci = None
    if len(valid) >= 0.9 * len(estimates):
        ci = np.quantile(valid, [.025, .975]).tolist()
    return dict(value=float(value), ci=ci, discarded=int(len(estimates) - len(valid)))


def draw_counts(groups):
    n = int(groups.max()) + 1
    return np.random.default_rng(BOOT_SEED).multinomial(n, np.full(n, 1 / n), size=NBOOT)


def kappa_bootstrap(y, pred, groups, draws):
    """Aggregate marginals per block. Last block may be shorter than the rest."""
    k = int(y.max()) + 1
    shape = (draws.shape[1], k)
    a = np.zeros(shape)
    b = np.zeros(shape)
    np.add.at(a, (groups, y), 1)
    np.add.at(b, (groups, pred), 1)
    total = draws @ a.sum(1)
    correct = draws @ np.bincount(groups, weights=(y == pred), minlength=shape[0])
    chance = ((draws @ a) * (draws @ b)).sum(1) / total
    return np.divide(correct - chance, total - chance, out=np.full(len(draws), np.nan),
                     where=total > chance)


def binary_bootstrap(y, pred, metric, groups, draws):
    """Weight tied thresholds jointly. The initial PR point is (0, 1)."""
    order = np.argsort(-pred, kind="stable")
    sorted_pred = pred[order]
    start = np.flatnonzero(np.r_[True, sorted_pred[1:] != sorted_pred[:-1]])
    g = groups[order]
    pos = y[order].astype(bool)
    out = np.full(len(draws), np.nan)
    for i, row in enumerate(draws):
        weight = row[g]
        wp = np.add.reduceat(weight * pos, start)
        wn = np.add.reduceat(weight * ~pos, start)
        tp = wp.cumsum()
        fp = wn.cumsum()
        if tp[-1] == 0 or fp[-1] == 0:
            continue
        if metric == "auroc":
            out[i] = (wn @ (tp - .5 * wp)) / (tp[-1] * fp[-1])
        elif metric == "pr_auc":
            total = tp + fp
            precision = np.divide(tp, total, out=np.ones_like(tp, float), where=total > 0)
            before = np.r_[1., precision[:-1]]
            out[i] = .5 * (wp @ (before + precision)) / tp[-1]
        else:
            raise ValueError(metric)
    return out


def boot_scores(y, predictions, metric, groups, draws):
    results = {}
    for arm, pred in predictions.items():
        if metric == "cohen_kappa":
            results[arm] = kappa_bootstrap(y, pred, groups, draws)
        else:
            results[arm] = binary_bootstrap(y, pred, metric, groups, draws)
    return results


def contrasts(point, boot):
    names = list(ARMS[3:])
    ctrl = float(np.mean([point[a] for a in names]))
    ctrl_boot = np.mean([boot[a] for a in names], axis=0)
    primary = interval(point["F+P"] - point["F"], boot["F+P"] - boot["F"])
    adjusted = interval(point["F+P"] - ctrl, boot["F+P"] - ctrl_boot)
    return dict(scores={a: interval(point[a], boot[a]) for a in SCORES}, increment=primary,
                over_permuted=adjusted, mean_permuted=ctrl,
                permuted={a: point[a] for a in names})


def medians(values, subset, groups, draws=None):
    """Lower median with optional paired block weights in presorted order."""
    order = subset[np.argsort(values[subset], kind="stable")]
    v = values[order]
    m = float(v[(len(v) - 1) // 2])
    if draws is None:
        return m, None
    g = groups[order]
    med = np.full(len(draws), np.nan)
    for i, w in enumerate(draws):
        cumul = np.cumsum(w[g])
        if cumul[-1] > 0:
            med[i] = v[np.searchsorted(cumul, cumul[-1] / 2)]
    return m, med


def label_map(d, y, mi, groups, draws):
    names = CLASSES[d]
    ref = 5 if d == "tuev" else 0
    ref_idx = np.flatnonzero(y == ref)
    strata = {name: [i] for i, name in enumerate(names) if i != ref}
    strata.update(POOLS.get(d, {}))
    result = {}
    for col, pair in enumerate(BANDS):
        samples = draws if col == 0 else None
        base, b0 = medians(mi[:, col], ref_idx, groups, samples)
        vf.require(base > 0, "Zero reference MI")
        rows = {}
        for name, members in strata.items():
            idx = np.flatnonzero(np.isin(y, members))
            m, b = medians(mi[:, col], idx, groups, samples)
            ratio = dict(value=m / base)
            if col == 0:
                vals = np.divide(b, b0, out=np.full(len(b), np.nan), where=b0 > 0)
                ratio = interval(m / base, vals)
            rows[name] = dict(n=len(idx), median=m, ratio=ratio)
        result[pair] = dict(reference=names[ref], reference_n=len(ref_idx),
                            reference_median=base, classes=rows)
    return result


def analyze(root, out, d):
    folder = out / d
    inputs = json.loads((folder / "inputs.json").read_text())
    vf.require(inputs["code"] == vf.sha(vf.__file__) and inputs["plan"] == vf.PLAN, d)
    data, _ = vf.paths(root, d)
    vf.check_manifest(data, d)
    metric = METRICS.get(d, "cohen_kappa")
    matrices, labels = [], []
    for s in vf.SPLITS:
        file = folder / f"{s}_summaries.npy"
        label = data / f"{s}_labels.npy"
        receipt = inputs["splits"][s]
        vf.require(vf.sha(file) == receipt["summary_sha256"], s)
        vf.require(vf.sha(label) == receipt["source_sha256"][label.name], s)
        m = np.load(file, mmap_mode="r")
        y = np.load(label).reshape(-1)
        vf.require(m.shape == (len(y), 114) and np.isfinite(m).all(), s)
        matrices.append(m)
        labels.append(y)
    validation, predictions, replay = evaluate(root, d, matrices, labels, metric)
    y = labels[-1]
    np.savez(folder / "predictions.npz", **predictions)
    point = {a: score(y, p, metric) for a, p in predictions.items()}
    report = dict(inputs=inputs, analysis_sha256=vf.sha(__file__), dataset=d, metric=metric,
                  n=len(y), plan=vf.PLAN, classes=CLASSES[d], validation=validation,
                  validation_replay=replay, prediction_sha256=vf.sha(folder / "predictions.npz"),
                  bootstrap=dict(seed=BOOT_SEED, n=NBOOT, block=368),
                  environment=dict(numpy=np.__version__, scipy=scipy.__version__,
                                   sklearn=sklearn.__version__, job=os.getenv("SLURM_JOB_ID")))
    split_sha = inputs["splits"]["test"]["source_sha256"]
    vf.require(vf.sha(folder / "mi.npy") == split_sha["mi.npy"], d)
    groups = np.arange(len(y)) // 368
    draws = draw_counts(groups)
    boot = boot_scores(y, predictions, metric, groups, draws)
    report["test"] = contrasts(point, boot)
    report["mi"] = label_map(d, y, np.load(folder / "mi.npy"), groups, draws)
    np.savez(folder / "bootstrap.npz", **boot, draws=draws)
    report["bootstrap"]["sha256"] = vf.sha(folder / "bootstrap.npz")
    report["bootstrap"]["groups"] = draws.shape[1]
    sensitivity = {"block_736": np.arange(len(y)) // 736}
    if d == "isruc":
        vf.require(ISRUC_COUNTS.sum() == len(y), "ISRUC subject boundaries")
        sensitivity["exploratory_subject"] = np.repeat(np.arange(len(ISRUC_COUNTS)), ISRUC_COUNTS)
    report["sensitivity"] = {}
    for key, groups in sensitivity.items():
        draws = draw_counts(groups)
        b = boot_scores(y, {a: predictions[a] for a in ("F", "F+P")}, metric, groups, draws)
        report["sensitivity"][key] = interval(point["F+P"] - point["F"], b["F+P"] - b["F"])
    if d == "tuev":
        vf.require(vf.sha(folder / "weights.npy") == split_sha["weights.npy"], d)
        w = np.load(folder / "weights.npy")
        np.testing.assert_allclose(w.sum(), inputs["unique_waveforms"])
        s = {a: score(y, predictions[a], metric, w) for a in SCORES}
        report["sensitivity"]["equal_waveform"] = dict(scores=s, increment=s["F+P"] - s["F"],
                                                       n_unique=inputs["unique_waveforms"])
    vf.write_json(folder / "report.json", report)
    print(d, report["test"], report["sensitivity"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dataset", choices=vf.COHORTS, required=True)
    args = parser.parse_args()
    analyze(args.root, args.out, args.dataset)
