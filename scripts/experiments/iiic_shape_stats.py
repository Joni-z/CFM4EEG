"""Frozen IIIC validation contrasts. Only report.json contains public aggregates.

Run after the signal and model workers finish. See iiic-shape-plan-20261215.md.
The private input/output schema is fixed here for independent replay.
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
from sklearn.metrics import cohen_kappa_score
from sklearn.preprocessing import StandardScaler

PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
MANIFEST = "3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715"
LABELS = {
    "train": "f4f8015283d08161eeb68768945a921053e7e5afa18a6bc17e2af77d3665cac8",
    "val": "8d99fa4c8b22d5f9de3de4079b7c7f0273ca88bab05cf7bcc5d5fe50b7adf16e",
}
SIGNALS = {
    "train": "25e5483f8da38157046e47becc0e4a8e51a7afa9061f7b41c4238b77ffd49f6e",
    "val": "83c566a523ac994972fa3fb3a12f89a6f4764d5e4000c72828dea56e589aa167",
}
COUNTS = {"train": [13536, 14426, 10460, 11212, 11236, 12767],
          "val": [2901, 3092, 2240, 2402, 2407, 2736]}
CLASSES = ("Other", "SZ", "LPD", "GPD", "LRDA", "GRDA")
REFERENCE = {"measured": "0.5388", "identity": "0.5629"}
CHECKPOINTS = {
    "measured": "0cf6c9e5bd4241a49a3f2da6337570be607bf91eae86eb4494565cf9c901a269",
    "identity": "cd7a1d9717be7e99173a8fa494c8d033b3b348f7c21d9dfb8b674fc2fb8b42e8",
}
PAIRS = ((2, 4), (3, 5), (2, 3), (4, 5))
PAIR_NAMES = tuple(f"{a}v{b}" for a, b in PAIRS)
PROBES = ("F", "B", "MI", "measured", "identity", "content")
ARMS = PROBES + ("logit_measured", "logit_identity")
CONTRASTS = ((1, 0), (2, 1), (3, 1), (4, 1), (5, 1), (3, 4), (3, 5), (6, 7))
DEST = ("correct", "morphology", "spatial", "both", "other_sz")
SEED, N_BOOT = 20261215, 2000


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load_inputs(folder, kind):
    """Bind each output file to its worker receipt and original split identity."""
    receipt = json.loads((folder / "receipt.json").read_text())
    require(receipt["manifest_sha256"] == MANIFEST, f"{kind} manifest")
    require(receipt["label_sha256"] == LABELS, f"{kind} label sources")
    require(receipt["plan_sha256"] == PLAN, f"{kind} plan")
    if kind == "models":
        require(receipt["test_evaluated"] is False, "unexpected evaluation")
        require(receipt["signal_sha256"] == SIGNALS, "model signal sources")
        for arm, digest in CHECKPOINTS.items():
            model = receipt["models"][arm]
            require(model["checkpoint_sha256"] == digest and model["seed"] == 0, arm)
    else:
        require(receipt["status"] == "passed", "signal validation incomplete")
        for split, digest in SIGNALS.items():
            require(receipt["input_sha256"][split + "_signals.npy"] == digest,
                    f"{split} signal sources")
    arrays = {}

    def read(name, shape, dtype):
        file = folder / (name + ".npy")
        digest = receipt["output_sha256"][file.name]
        require(sha(file) == digest, f"digest mismatch for {kind}/{name}")
        a = np.load(file, mmap_mode="r", allow_pickle=False)
        require(a.shape == shape and a.dtype.kind in dtype, f"shape/dtype {kind}/{name}")
        if a.dtype.kind == "f":
            require(not np.isinf(a).any(), f"infinite {name}")
            if not name.endswith("_lateral"):
                require(np.isfinite(a).all(), f"nonfinite {name}")
        arrays[name] = a
        return a

    for split, counts in COUNTS.items():
        n = sum(counts)
        y = read(f"{split}_labels", (n,), "iu")
        require(np.bincount(y).tolist() == counts, f"{split} frequencies")
        if kind == "models":
            require(receipt["output_sha256"][f"{split}_labels.npy"] == LABELS[split],
                    f"original labels {split}")
            for key in ("measured", "identity", "content"):
                read(f"{split}_{key}", (n, 2048), "f")
        else:
            for key, width in (("spectrum", 96), ("lateral", 16), ("mi", 6)):
                read(f"{split}_{key}", (n, width), "f")
            read(f"{split}_flat", (n,), "b")
    n = sum(COUNTS["val"])
    if kind == "models":
        for model, expected in REFERENCE.items():
            logits = read(f"val_logits_{model}", (n, 6), "f")
            k = cohen_kappa_score(arrays["val_labels"], logits.argmax(1))
            require(f"{k:.4f}" == expected, f"{model} validation kappa mismatch: {k}")
    elif "val_subject.npy" in receipt["output_sha256"]:
        require(receipt.get("subject_verified") is True, "unverified validation patient keys")
        subject = read("val_subject", (n,), "iu")
        require(len(np.unique(subject)) == 545, "validation patient count")
    return arrays


def design(models, signal, split, arm, indices):
    """Return a fresh float64 array, pooled features last."""
    cols = [signal[f"{split}_spectrum"]]
    if arm != "F":
        cols.append(signal[f"{split}_lateral"])
    if arm == "MI":
        cols.append(signal[f"{split}_mi"])
    elif arm not in ("F", "B"):
        cols.append(models[f"{split}_{arm}"])
    return np.concatenate([c[indices] for c in cols], axis=1, dtype=np.float64)


def fit(x, y):
    for max_iter in (5000, 20000):
        clf = LogisticRegression(C=.1, class_weight="balanced", solver="lbfgs",
                                 fit_intercept=True, tol=1e-6, max_iter=max_iter)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ConvergenceWarning)
            clf.fit(x, y)
        if not any(issubclass(w.category, ConvergenceWarning) for w in caught):
            return clf
        print(f"convergence warning on max_iter={max_iter}", flush=True)
    raise RuntimeError("linear probe failed to converge after retry")


def probe(models, signal, arm, tr, va, positive):
    """Impute only remaining missing cells. Scale and fit on this training pair."""
    x = design(models, signal, "train", arm, tr)
    v = design(models, signal, "val", arm, va)
    y = (signal["train_labels"][tr] == positive).astype(np.int64)
    require(np.isfinite(x).any(axis=0).all(), "training column has no finite value")
    median = np.nanmedian(x, axis=0)
    for matrix in (x, v):
        i, j = np.where(np.isnan(matrix))
        matrix[i, j] = median[j]
    scaler = StandardScaler(copy=False)
    x = scaler.fit_transform(x)
    v = scaler.transform(v)
    clf = fit(x, y)
    scores = clf.decision_function(v)
    require(np.isfinite(scores).all(), "nonfinite prediction")
    params = dict(median=median, mean=scaler.mean_, scale=scaler.scale_,
                  coef=clf.coef_[0], intercept=clf.intercept_[0])
    details = dict(n_features=x.shape[1], iterations=int(clf.n_iter_[0]), max_iter=clf.max_iter)
    return scores, params, details


def predictions(models, signal, out):
    """Keep labels, margins, weights and row indices private for independent replay."""
    train_y, y = signal["train_labels"], signal["val_labels"]
    fits, log = dict(train_y=train_y), {}
    scores = np.full((len(PAIRS), len(ARMS), len(y)), np.nan)
    logits = np.stack([models["val_logits_" + key] for key in REFERENCE])
    for j, ((positive, negative), pair) in enumerate(zip(PAIRS, PAIR_NAMES)):
        tr = np.flatnonzero(np.isin(train_y, (positive, negative)))
        va = np.flatnonzero(np.isin(y, (positive, negative)))
        fits[pair + "_train_idx"], fits[pair + "_val_idx"] = tr, va
        log[pair] = dict(n_train=len(tr), n_val=len(va), probes={})
        for i, arm in enumerate(PROBES):
            print("fit", pair, arm, flush=True)
            start = time.monotonic()
            scores[j, i, va], params, info = probe(models, signal, arm, tr, va, positive)
            log[pair]["probes"][arm] = info
            fits.update({f"{pair}_{arm}_{field}": value for field, value in params.items()})
            print("fit completed", info, "seconds", round(time.monotonic() - start, 1), flush=True)
        for i, z in enumerate(logits.astype(np.float64), start=len(PROBES)):
            scores[j, i, va] = z[va, positive] - z[va, negative]
    raw = dict(y=y, flat=signal["val_flat"], scores=scores, logits=logits)
    np.savez(out / "fits.npz", **fits)
    np.savez(out / "predictions.npz", **raw)
    (out / "probes.json").write_text(json.dumps(log, indent=2, allow_nan=False) + "\n")
    return raw


def resampling(codes, n_boot):
    """Construct group indices before applying any pair or quality mask."""
    unique, groups = np.unique(codes, return_inverse=True)
    n = len(unique)
    draws = np.random.default_rng(SEED).integers(0, n, size=(n_boot, n))
    counts = np.zeros((n_boot, n), dtype=np.int64)
    np.add.at(counts, (np.arange(n_boot)[:, None], draws), 1)
    return groups, draws, counts


def ratio(numerator, denominator):
    return np.divide(numerator, denominator, out=np.full_like(numerator, np.nan, dtype=float),
                     where=denominator > 0)


def weighted_aucs(y, scores, groups, counts):
    """Tabulate positive-vs-negative wins by group, counting ties as half.

    The weighted numerator of draw d with group multiplicities w_d is
    w_d.T @ wins @ w_d. Group sizes can be unequal, including the final block.
    """
    require(np.isfinite(scores).all(), "nonfinite pair scores")
    pos = y.astype(bool)
    n = counts.shape[1]
    neg = np.flatnonzero(~pos)
    neg = neg[np.argsort(scores[neg], kind="stable")]
    mass = np.zeros((len(neg) + 1, n), dtype=np.int64)
    mass[np.arange(1, len(neg) + 1), groups[neg]] = 1
    np.cumsum(mass, axis=0, out=mass)
    left = np.searchsorted(scores[neg], scores[pos], side="left")
    right = np.searchsorted(scores[neg], scores[pos], side="right")
    wins = np.zeros((n, n))
    np.add.at(wins, groups[pos], .5 * (mass[left] + mass[right]))
    positives = counts @ np.bincount(groups[pos], minlength=n)
    negatives = counts @ mass[-1]
    return ratio(((counts @ wins) * counts).sum(axis=1), positives * negatives)


def classification(cm):
    """Six-class kappa plus equally weighted probabilities on true classes 2–5."""
    rows, cols = cm.sum(axis=2), cm.sum(axis=1)
    n = rows.sum(axis=1)
    chance = (rows * cols).sum(axis=1)
    kappa = ratio(n * np.trace(cm, axis1=1, axis2=2) - chance, n * n - chance)
    # For focal classes the high bit encodes PD vs RDA and the low bit L vs G.
    f = np.arange(4)
    counts = [cm[:, f + 2, (f ^ mask) + 2] for mask in (0, 2, 1, 3)]
    counts.append(cm[:, 2:, :2].sum(axis=2))
    row_probs = ratio(np.stack(counts, axis=2), rows[:, 2:, None])
    return kappa, row_probs.mean(axis=1)


def interval(x):
    """x[0] uses the original sample. Drop undefined resamples per quantity."""
    require(np.isfinite(x[0]), "original statistic is undefined")
    valid = x[1:][np.isfinite(x[1:])]
    return dict(value=float(x[0]), ci=np.quantile(valid, [.025, .975]).tolist() if len(valid) else None,
                n_valid=len(valid), n_invalid=len(x) - 1 - len(valid))


def auc_summary(auc):
    """All means and differences are computed within the same draws."""
    shape, space = auc[:, :2].mean(1), auc[:, 2:].mean(1)
    sets = {name: auc[:, i] for i, name in enumerate(PAIR_NAMES)}
    sets.update(morphology=shape, spatial=space, morphology_minus_spatial=shape - space)
    result = {}
    for label, values in sets.items():
        scores = {arm: interval(values[:, j]) for j, arm in enumerate(ARMS)}
        contrasts = {f"{ARMS[i]}-{ARMS[j]}": interval(values[:, i] - values[:, j])
                     for i, j in CONTRASTS}
        result[label] = dict(scores=scores, contrasts=contrasts)
    return result


def statistics(raw, keep, groups, counts):
    """The point estimate and paired draws pass through exactly the same code."""
    weights = np.vstack([np.ones(counts.shape[1], dtype=counts.dtype), counts])
    n = len(weights)
    y = raw["y"]
    auc = np.empty((n, len(PAIRS), len(ARMS)))
    for j, (p, q) in enumerate(PAIRS):
        pair = keep & np.isin(y, [p, q])
        positive = y[pair] == p
        subset = groups[pair]
        for i, score in enumerate(raw["scores"][j]):
            auc[:, j, i] = weighted_aucs(positive, score[pair], subset, weights)
    report = dict(n=int(keep.sum()), class_counts=np.bincount(y[keep], minlength=6).tolist(),
                  n_groups=len(weights[0]), n_occupied_groups=len(np.unique(groups[keep])),
                  auc=auc_summary(auc), confusions={}, row_percent={}, kappa={}, destinations={})
    kappa = np.empty((n, 2))
    dest = np.empty((n, 2, len(DEST)))
    for i, model in enumerate(REFERENCE):
        pred = raw["logits"][i].argmax(1)
        by_group = np.zeros((counts.shape[1], 6, 6), dtype=np.int64)
        np.add.at(by_group, (groups[keep], y[keep], pred[keep]), 1)
        cm = (weights @ by_group.reshape(-1, 36)).reshape(n, 6, 6)
        kappa[:, i], dest[:, i] = classification(cm)
        report["confusions"][model] = cm[0].tolist()
        report["row_percent"][model] = (100 * ratio(cm[0], cm[0].sum(1, keepdims=True))).tolist()

    for label, k, rates in (("measured", kappa[:, 0], dest[:, 0]),
                            ("identity", kappa[:, 1], dest[:, 1]),
                            ("difference", kappa[:, 0] - kappa[:, 1], dest[:, 0] - dest[:, 1])):
        report["kappa"][label] = interval(k)
        report["destinations"][label] = {key: interval(rates[:, i]) for i, key in enumerate(DEST)}
    return report, dict(auc=auc[1:], kappa=kappa[1:], destinations=dest[1:])


def analyze(models_path, signal_path, out, plan):
    start = time.monotonic()
    require(sha(plan) == PLAN, "analysis plan mismatch")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    models = load_inputs(models_path, "models")
    signal = load_inputs(signal_path, "signal")
    for split in COUNTS:
        key = split + "_labels"
        require(np.array_equal(models[key], signal[key]), f"label order mismatch {split}")
    raw = predictions(models, signal, out)
    order = np.arange(len(raw["y"]))
    schemes = {}
    if "val_subject" in signal:
        schemes["patient"] = signal["val_subject"]
    schemes.update(block368=order // 368, block736=order // 736)
    primary = next(iter(schemes))
    analyses = {}
    for scheme, codes in schemes.items():
        groups, draws, counts = resampling(codes, N_BOOT)
        np.savez(out / f"resampling_{scheme}.npz", groups=groups, draws=draws)
        cohorts = {scheme: np.ones(len(order), dtype=bool)}
        if scheme == primary:
            cohorts["primary_no_flat"] = ~raw["flat"]
        for label, keep in cohorts.items():
            analyses[label], arrays = statistics(raw, keep, groups, counts)
            np.savez(out / f"bootstrap_{label}.npz", **arrays)
            print("paired bootstrap completed", label, flush=True)

    report = dict(
        plan_sha256=PLAN, source_sha256=sha(__file__), manifest_sha256=MANIFEST,
        model_receipt_sha256=sha(models_path / "receipt.json"),
        signal_receipt_sha256=sha(signal_path / "receipt.json"),
        classes=CLASSES, pairs=PAIR_NAMES, scores=ARMS, destination_order=DEST,
        primary_scheme=primary, n_bootstrap=N_BOOT, rng_seed=SEED,
        probe_fits=json.loads((out / "probes.json").read_text()),
        environment=dict(job=os.getenv("SLURM_JOB_ID"), numpy=np.__version__,
                         scipy=scipy.__version__, sklearn=sklearn.__version__),
        source_bundle_sha256=os.getenv("IIIC_SOURCE_SHA256"),
        arrays_sha256={p.name: sha(p) for p in sorted(out.glob("*.npz"))},
        wall_seconds=time.monotonic() - start,
        analyses=analyses,
    )
    # Write the aggregate last. Its presence means all requested schemes completed.
    payload = json.dumps(report, allow_nan=False, indent=2) + "\n"
    (out / "report.json").write_text(payload)
    print("complete", sha(out / "report.json"), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("models", "signal", "out", "plan"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    analyze(args.models, args.signal, args.out, args.plan)
