"""IIIC probe-fit sensitivity on the two waveform pairs, validation only.

Inputs, feature matrices, bootstrap rows and per-draw records stay private.
The aggregate from 'merge' contains no row-level results. See the frozen
iiic-shape-plan-20261215.md for the distinction from the main bootstrap.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
import sklearn
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
PAIRS = ("2v4", "3v5", "2v3", "4v5")
ARMS = ("B", "MI", "measured", "identity", "content")
N_DRAW = 2000
BLOCK = 368
SPLITS = ("train", "val")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def dump(path, obj):
    data = json.dumps(obj, allow_nan=False, indent=2) + "\n"
    tmp = path.with_suffix(".tmp")
    with tmp.open("x") as out:
        out.write(data)
    tmp.rename(path)


def design(signal, models, split, idx, arm):
    cols = [signal[split + "_spectrum"]]
    if arm != "F":
        cols.append(signal[split + "_lateral"])
    if arm == "MI":
        cols.append(signal[split + "_mi"])
    elif arm in ("measured", "identity", "content"):
        cols.append(models[split + "_" + arm])
    return np.concatenate([c[idx] for c in cols], axis=1, dtype=np.float64)


def balanced_weights(y, multiplicity):
    """Equivalent to integer expansion followed by balanced class weights."""
    mass = np.bincount(y, weights=multiplicity, minlength=2)
    check(len(mass) == 2 and mass.min() > 0, "one-class training resample")
    return multiplicity * (mass.sum() / (2 * mass[y]))


def gradient_inf(x, y, coef, intercept):
    """Gradient of the mean weighted logistic objective, C=0.1, free intercept."""
    weights = balanced_weights(y, np.ones(len(y)))
    residual = (expit(x @ coef + intercept) - y) * weights
    g = np.max(np.abs(x.T @ residual + 10.0 * coef))
    return float(max(g, abs(residual.sum())) / weights.sum())


def replay_probe(train, val, y, params, expected):
    median = np.nanmedian(train, axis=0)
    np.testing.assert_allclose(median, params["median"], atol=1e-12, rtol=1e-12)
    for x in (train, val):
        rows, cols = np.where(np.isnan(x))
        x[rows, cols] = median[cols]
    mean, scale = train.mean(0), train.std(0)
    # Same upper bound on floating point error used by StandardScaler.
    eps = len(train) * np.finfo(np.float64).eps
    scale[scale**2 <= eps * scale**2 + (eps * mean) ** 2] = 1
    np.testing.assert_allclose(mean, params["mean"], rtol=1e-9, atol=1e-11)
    np.testing.assert_allclose(scale, params["scale"], rtol=1e-9, atol=1e-11)
    for x in (train, val):
        x -= params["mean"]
        x /= params["scale"]
    coef, intercept = params["coef"], params["intercept"]
    scores = val @ coef + intercept
    np.testing.assert_allclose(scores, expected, atol=1e-8, rtol=1e-9)
    gradient = gradient_inf(train, y, coef, intercept)
    check(gradient < 2e-5, "probe objective gradient")
    return {"max_score_error": float(np.max(np.abs(scores - expected))), "gradient_inf": gradient}


def prepare(models_dir, signal_dir, stats, out):
    # Share input/receipt validation only. Reconstruct every design independently.
    if __package__:
        from .iiic_shape_stats import load_inputs
    else:
        from iiic_shape_stats import load_inputs
    report = json.loads((stats / "report.json").read_text())
    check(
        report["plan_sha256"] == PLAN and report["primary_scheme"] == "block368",
        "requires the frozen 368-row analysis",
    )
    for kind, folder in (("model", models_dir), ("signal", signal_dir)):
        check(report[kind + "_receipt_sha256"] == sha(folder / "receipt.json"), kind + " receipt")
    for name in ("fits.npz", "predictions.npz", "resampling_block368.npz"):
        check(report["arrays_sha256"][name] == sha(stats / name), "changed private input " + name)
    out.mkdir(parents=True, exist_ok=False)
    models = load_inputs(models_dir, "models")
    signal = load_inputs(signal_dir, "signal")
    rec = {
        "plan": PLAN,
        "code": sha(__file__),
        "fits": sha(stats / "fits.npz"),
        "predictions": sha(stats / "predictions.npz"),
        "checks": {},
    }
    with np.load(stats / "fits.npz") as fits, np.load(stats / "predictions.npz") as pred:
        labels = [fits["train_y"], pred["y"]]
        scores = pred["scores"]
        for split, y in zip(SPLITS, labels):
            for source in (models, signal):
                np.testing.assert_array_equal(y, source[split + "_labels"])
            np.save(out / (split + ".npy"), y)
        with np.load(stats / "resampling_block368.npz") as original:
            np.testing.assert_array_equal(original["groups"], np.arange(len(labels[1])) // BLOCK)
            counts = block_draws(len(labels[1]), 20261215)
            direct = [np.bincount(d, minlength=counts.shape[1]) for d in original["draws"]]
            np.testing.assert_array_equal(counts, direct)
        for j, pair in enumerate(PAIRS):
            positive, negative = map(int, pair.split("v"))
            indices = [np.flatnonzero((y == positive) | (y == negative)) for y in labels]
            for split, ids in zip(SPLITS, indices):
                np.testing.assert_array_equal(ids, fits[f"{pair}_{split}_idx"])
            y = (labels[0][indices[0]] == positive).astype(int)
            for a, arm in enumerate(("F", *ARMS)):
                name = pair + "_" + arm
                tx, vx = [design(signal, models, s, i, arm) for s, i in zip(SPLITS, indices)]
                params = {k: fits[name + "_" + k] for k in ("median", "mean", "scale", "coef", "intercept")}
                rec["checks"][name] = replay_probe(tx, vx, y, params, scores[j, a, indices[1]])
                print(name, rec["checks"][name], flush=True)
                if j < 2 and arm in ARMS:
                    for split, x in zip(SPLITS, (tx, vx)):
                        np.save(out / f"{name}_{split}.npy", x)
                del tx, vx
    rec["files"] = {p.name: sha(p) for p in sorted(out.glob("*.npy"))}
    dump(out / "ready.json", rec)


def block_draws(n, seed, n_draw=N_DRAW):
    """Generate the exact counts on the original sequence before subsetting."""
    n_group = (n + BLOCK - 1) // BLOCK
    raw = np.random.default_rng(seed).integers(0, n_group, size=(n_draw, n_group))
    return np.asarray([np.bincount(idx, minlength=n_group) for idx in raw])


def refit(train, val, y, target, tr_count, va_count):
    """Reweight and compress repeated rows. The original scaling stays frozen."""
    sw = balanced_weights(y, tr_count)
    keep = np.flatnonzero(sw)
    x, z = train[keep], y[keep]
    for budget in (5000, 20000):
        model = LogisticRegression(C=0.1, solver="lbfgs", tol=1e-6, max_iter=budget)
        with warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            try:
                model.fit(x, z, sample_weight=sw[keep])
            except ConvergenceWarning:
                if budget == 5000:
                    continue
                raise
        pred = model.decision_function(val)
        auc = roc_auc_score(target, pred, sample_weight=va_count)
        check(np.isfinite(auc), "nonfinite validation AUROC")
        return float(auc), int(model.n_iter_[0]), budget == 20000


def read_cache(cache):
    ready = json.loads((cache / "ready.json").read_text())
    check(ready["plan"] == PLAN and ready["code"] == sha(__file__), "plan or code mismatch")
    for name, expected in ready["files"].items():
        check(sha(cache / name) == expected, "cache digest " + name)
    y = [np.load(cache / (split + ".npy")) for split in SPLITS]
    check(tuple(map(len, y)) == (73637, 15778), "split lengths")
    draws = [block_draws(len(y[i]), 20261216 - i) for i in (0, 1)]
    return y, draws


def run(cache, out, start, stop, step, seconds):
    check(0 <= start < stop <= N_DRAW and step > 0, "draw range")
    t0 = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    labels, draws = read_cache(cache)
    data = {}
    for pair in PAIRS[:2]:
        data[pair] = {}
        for arm in ARMS:
            data[pair][arm] = [
                np.load(cache / f"{pair}_{arm}_{split}.npy", mmap_mode="r") for split in SPLITS
            ]
    meta = {
        "cache": sha(cache / "ready.json"),
        "code": sha(__file__),
        "plan": PLAN,
        "job": os.getenv("SLURM_JOB_ID"),
        "task": os.getenv("SLURM_ARRAY_TASK_ID"),
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "start": start,
        "stop": stop,
        "step": step,
    }
    dump(out / "meta.json", meta)
    elapsed = []
    for i in range(start, stop, step):
        if elapsed and time.monotonic() - t0 + 1.3 * max(elapsed) > seconds:
            break
        t = time.monotonic()
        results = {}
        for pair in PAIRS[:2]:
            a, b = map(int, pair.split("v"))
            idx = [np.flatnonzero((y == a) | (y == b)) for y in labels]
            binary = [(y[k] == a).astype(int) for y, k in zip(labels, idx)]
            weights = [draws[s][i, k // BLOCK] for s, k in enumerate(idx)]
            results[pair] = {}
            if any(len(np.unique(y[w > 0])) != 2 for y, w in zip(binary, weights)):
                results[pair] = {"error": "missing class"}
                continue
            for arm in ARMS:
                try:
                    auc, iters, retry = refit(*data[pair][arm], *binary, *weights)
                    results[pair][arm] = {"auc": auc, "iterations": iters, "retry": retry}
                except ConvergenceWarning:
                    results[pair][arm] = {"error": "nonconvergence"}
                if not elapsed:
                    print(i, pair, arm, round(time.monotonic() - t, 2), flush=True)
        elapsed.append(time.monotonic() - t)
        dump(out / f"draw-{i:04d}.json", {"index": i, "results": results, "seconds": elapsed[-1]})
        print("completed", i, "elapsed", round(elapsed[-1], 2), flush=True)
    dump(out / "finished.json", {"completed": len(elapsed), "seconds": time.monotonic() - t0})


def summarize(auc):
    """Contrast estimates are descriptive percentiles, not new test-set results."""

    def describe(values):
        v = values[np.isfinite(values)]
        if not len(v):
            return {"valid": 0}
        return {
            "valid": len(v),
            "median": float(np.median(v)),
            "mean": float(np.mean(v)),
            "ci": np.quantile(v, [0.025, 0.975]).tolist(),
        }

    report = {}
    for a, b in [(1, 0), (2, 0), (3, 0), (4, 0), (2, 3), (2, 4)]:
        paired = auc[:, :, a] - auc[:, :, b]
        report[ARMS[a] + "-" + ARMS[b]] = {
            "2v4": describe(paired[:, 0]),
            "3v5": describe(paired[:, 1]),
            "morphology": describe(paired.mean(1)),
        }
    return report


def merge(cache, runs, out):
    records = {}
    jobs = []
    for folder in runs:
        meta = json.loads((folder / "meta.json").read_text())
        check(
            meta["code"] == sha(__file__) and meta["cache"] == sha(cache / "ready.json"),
            "inconsistent code/cache",
        )
        check(0 <= meta["start"] < meta["stop"] <= N_DRAW and meta["step"] > 0, "invalid stride")
        meta["finished"] = (folder / "finished.json").is_file()
        if meta["finished"]:
            summary = json.loads((folder / "finished.json").read_text())
            check(summary["completed"] == len(list(folder.glob("draw-*.json"))), "missing draw file")
        jobs.append(meta)
        for file in folder.glob("draw-*.json"):
            rec = json.loads(file.read_text())
            i = rec["index"]
            check(
                i in range(meta["start"], meta["stop"], meta["step"])
                and i not in records
                and file.name == f"draw-{i:04d}.json",
                f"duplicate or misassigned draw {i}",
            )
            records[i] = rec
    prefix = next((i for i in range(N_DRAW) if i not in records), N_DRAW)
    check(prefix > 0, "no common prefix")
    auc = np.full((prefix, 2, len(ARMS)), np.nan)
    retries = 0
    errors = []
    for i in range(prefix):
        for j, pair in enumerate(PAIRS[:2]):
            cells = records[i]["results"][pair]
            if "error" in cells:
                errors.append([i, pair, cells["error"]])
                continue
            for k, arm in enumerate(ARMS):
                if "error" in cells[arm]:
                    errors.append([i, pair, arm, cells[arm]["error"]])
                else:
                    auc[i, j, k] = cells[arm]["auc"]
                    retries += int(cells[arm]["retry"])
    check(
        np.sum(~np.isfinite(auc)) == sum(len(ARMS) if len(e) == 3 else 1 for e in errors),
        "unexpected nonfinite AUROC",
    )
    check(np.all((auc[np.isfinite(auc)] >= 0) & (auc[np.isfinite(auc)] <= 1)), "invalid AUC")
    report = {
        "plan": PLAN,
        "code": sha(__file__),
        "accepted_prefix": prefix,
        "completed": len(records),
        "requested": N_DRAW,
        "block": BLOCK,
        "jobs": jobs,
        "probe_retries": retries,
        "failures": errors,
        "excluded_after_gap": len(records) - prefix,
        "excluded_pairs_with_errors": sum(
            "error" in pair or any("error" in cell for cell in pair.values())
            for i, record in records.items()
            if i >= prefix
            for pair in record["results"].values()
        ),
        "prefix_fit_seconds": sum(records[i]["seconds"] for i in range(prefix)),
        "fit_seconds": sum(d["seconds"] for d in records.values()),
        "contrasts": summarize(auc),
    }
    out.mkdir(parents=True, exist_ok=False)
    np.save(out / "private_auc.npy", auc)
    dump(out / "refit.json", report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    for name in ("models", "signal", "stats", "out"):
        dest = name + "_dir" if name in ("models", "signal") else name
        p.add_argument("--" + name, dest=dest, type=Path, required=True)
    p = sub.add_parser("run")
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start", type=int, required=True)
    p.add_argument("--stop", type=int, required=True)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--seconds", type=int, required=True)
    p = sub.add_parser("merge")
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--runs", type=Path, nargs="+", required=True)
    args = vars(parser.parse_args())
    mode = args.pop("command")
    {"prepare": prepare, "run": run, "merge": merge}[mode](**args)


if __name__ == "__main__":
    main()
