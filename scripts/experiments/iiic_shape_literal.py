"""Numerical audit of the frozen IIIC pilot, draw zero, by literal row repetition.

Keep the prepared design fixed. Compare only against the archived compressed
fits. No new sampling choices, neural fits or row-level exports.
"""
import argparse
import hashlib
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
import scipy
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_info, threadpool_limits

if __package__:
    from . import iiic_shape_refit as pilot
else:
    import iiic_shape_refit as pilot


PINS = {
    "plan": "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74",
    "refit": "c559412098afb525b0332295d77e1d7d0aeeb4cc4a9faf9c5d4216543f473d2d",
    "cache": "318926725545fc7b4a1d2844f9f38e5587d2b031b4ccbc9060c277f0b672c341",
    "resampling": "6395f16e9426c901f75ba1346f556433fc0e7002d05aa8608d9eea9b07d430a0",
    "meta": "80599003902e9f460b6a247db5d74132781ec55feddac5223e54432b09cff155",
    "finished": "deb0b11b030a8d32fb3e1119cd22605af34d0111fde7c4509f8110197b4e7736",
    "draw": "17827d801ec5c47c750ba70aa01f84fa3f87e5a9a7c246a0de18fd5a658cb7ca",
}
WIDTH = {"B": 112, "MI": 118, "measured": 2160, "identity": 2160, "content": 2160}
BLOCK = 368


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def counts(n, seed, saved=None):
    """Draw zero on the unfiltered original sequence, including the short tail."""
    groups = np.arange(n) // BLOCK
    size = int(groups[-1]) + 1
    draw = np.random.default_rng(seed).integers(size, size=size)
    if saved is not None:
        np.testing.assert_array_equal(groups, saved["groups"])
        np.testing.assert_array_equal(draw, saved["draws"][0])
    return np.bincount(draw, minlength=size)[groups]


def expand(labels, pair, repeats):
    selected = (labels == pair[0]) | (labels == pair[1])
    binary = (labels[selected] == pair[0]).astype(int)
    weight = repeats[selected]
    rows = np.repeat(np.arange(len(binary)), weight)
    require(len(np.unique(binary[rows])) == 2, "missing class")
    return binary, weight, rows


def compare_fit(train, val, tr, va, reference):
    y, _, ti = tr
    target, w, vi = va
    x, z = train[ti], y[ti]
    attempts = []
    for budget in (5000, 20000):
        clf = LogisticRegression(class_weight="balanced", C=0.1, solver="lbfgs",
                                 fit_intercept=True, tol=1e-6, max_iter=budget)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            clf.fit(x, z)
        converged = not any(issubclass(m.category, ConvergenceWarning) for m in caught)
        attempts.append({"iterations": int(clf.n_iter_[0]), "converged": converged})
        if converged:
            break
    result = dict(compressed={**reference, "converged": "error" not in reference},
                  literal=dict(attempts=attempts, converged=converged))
    if converged:
        scores = clf.decision_function(val[vi])
        area = float(roc_auc_score(target[vi], scores))
        # Reweight one copy of each validation row at the same fitted coefficients.
        unique, first = np.unique(vi, return_index=True)
        weighted = roc_auc_score(target[unique], scores[first], sample_weight=w[unique])
        result["literal"]["auc"] = area
        result["literal_minus_compressed"] = area - reference["auc"]
        result["validation_expansion_delta"] = area - float(weighted)
    return result


def audit(base):
    start = time.monotonic()
    cache, part = base / "qa/cache-v2", base / "qa/pilot-v2/part-0"
    src = Path(__file__).resolve().parents[2]
    paths = dict(plan=src / "experiments/audits/iiic-shape-plan-20261215.md",
                 refit=Path(pilot.__file__), cache=cache / "ready.json",
                 resampling=base / "stats/output/resampling_block368.npz",
                 meta=part / "meta.json", finished=part / "finished.json",
                 draw=part / "draw-0000.json")
    require({k: sha(p) for k, p in paths.items()} == PINS, "pilot input pin mismatch")
    meta, ready, draw = [json.loads(paths[k].read_text()) for k in ("meta", "cache", "draw")]
    require(meta["cache"] == PINS["cache"] and draw["index"] == 0, "wrong pilot")
    require(meta["sklearn"] == sklearn.__version__ and meta["numpy"] == np.__version__,
            "pilot software mismatch")
    for name, digest in ready["files"].items():
        require(sha(cache / name) == digest, name)
    labels = [np.load(cache / f"{s}.npy", allow_pickle=False) for s in ("train", "val")]
    require([len(y) for y in labels] == [73637, 15778], "split counts")
    with np.load(paths["resampling"], allow_pickle=False) as saved:
        weights = [counts(73637, 20261216), counts(15778, 20261215, saved)]
    report = dict(draw=0, block=BLOCK, train_seed=20261216, val_seed=20261215,
                  pilot_job=meta["job"], job=os.getenv("SLURM_JOB_ID"),
                  source_sha256=sha(Path(__file__)), input_sha256=PINS,
                  numpy=np.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__,
                  threads={p["prefix"]: p["num_threads"] for p in threadpool_info()}, pairs={})
    discrepancies, validation = [], []
    for pair in ((2, 4), (3, 5)):
        key = "%dv%d" % pair
        tr, va = [expand(y, pair, w) for y, w in zip(labels, weights)]
        y, mult, ti = tr
        literal = np.bincount(ti, weights=compute_sample_weight("balanced", y[ti]), minlength=len(y))
        delta = np.abs(literal - pilot.balanced_weights(y, mult))
        record = dict(max_abs_weight_delta=float(delta.max()), fits={})
        report["pairs"][key] = record
        for split, (binary, _, rows) in zip(("train", "val"), (tr, va)):
            record[split] = dict(n_original=len(binary), n_expanded=len(rows),
                                 n_positive=int(binary[rows].sum()))
        for arm, width in WIDTH.items():
            data = []
            for split, (binary, _, _) in zip(("train", "val"), (tr, va)):
                path = cache / f"{key}_{arm}_{split}.npy"
                x = np.load(path, mmap_mode="r", allow_pickle=False)
                require(x.shape == (len(binary), width) and x.dtype == np.float64, path.name)
                data.append(x)
            result = compare_fit(*data, tr, va, draw["results"][key][arm])
            record["fits"][arm] = result
            if result["literal"]["converged"]:
                discrepancies.append(abs(result["literal_minus_compressed"]))
                validation.append(abs(result["validation_expansion_delta"]))
            print(key, arm, "done", round(time.monotonic() - start, 1), flush=True)
    report.update(n_converged=len(discrepancies), max_abs_auc_delta=max(discrepancies, default=None),
                  max_abs_validation_expansion_delta=max(validation, default=None),
                  elapsed_seconds=time.monotonic() - start)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        receipt = audit(args.base)
    with args.out.open("x") as f:
        json.dump(receipt, f, allow_nan=False, indent=2)
        f.write("\n")
