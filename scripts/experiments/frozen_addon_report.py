"""Metrics, paired block-bootstrap intervals and predictions for the frozen add-on arms.

Plan: experiments/audits/frozen-addon-plan-20261215.md. Reads the trainer's
test_scores.npz of the reference and of each arm; trains and evaluates nothing.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import logsumexp
from scipy.stats import rankdata

SEED, RESAMPLES, BLOCK = 20261215, 2000, 368
CLASSES = ["SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"]
PERIODIC, REST = [1, 2], [0, 3, 4, 5]
ARMS = {"A": "long", "A-ctrl": "long-shift", "B": "align", "B-ctrl": "align-power", "A+B": "both"}
PAIRS = [("A", "T0"), ("A-ctrl", "T0"), ("B", "T0"), ("B-ctrl", "T0"), ("A+B", "T0"),
         ("A", "A-ctrl"), ("B", "B-ctrl"), ("A+B", "A"), ("A+B", "B")]


def true_class_log_odds(logits, y):
    """log p(y) - log(1 - p(y)) = z_y - logsumexp of the other logits."""
    z = logits.astype(np.float64)
    own = z[np.arange(len(y)), y]
    others = z.copy()
    others[np.arange(len(y)), y] = -np.inf
    return own - logsumexp(others, axis=1)


def probabilities(logits):
    z = logits.astype(np.float64)
    return np.exp(z - logsumexp(z, axis=1, keepdims=True))


def kappa_and_recall(y, pred):
    k = len(CLASSES)
    cm = np.bincount(y * k + pred, minlength=k * k).reshape(k, k).astype(np.float64)
    n = cm.sum()
    observed = np.trace(cm) / n
    expected = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    recall = np.diag(cm) / cm.sum(1)
    return (observed - expected) / (1 - expected), recall


def auc(positive, score):
    """One-vs-rest AUC by ranks (ties averaged); equals sklearn's roc_auc_score."""
    ranks = rankdata(score)
    n_pos = positive.sum()
    return (ranks[positive].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * (len(score) - n_pos))


def stats(y, model):
    """model: {arm: dict(pred, prob, odds)} on the same rows -> flat dict of every planned quantity."""
    out, per_class = {}, {}
    masks = [y == k for k in range(len(CLASSES))]
    for arm, m in model.items():
        kappa, recall = kappa_and_recall(y, m["pred"])
        out[f"{arm}.kappa"], out[f"{arm}.balanced_acc"] = kappa, recall.mean()
        aucs = [auc(masks[k], m["prob"][:, k]) for k in range(len(CLASSES))]
        out[f"{arm}.auc.mean"] = float(np.mean(aucs))
        for k, name in enumerate(CLASSES):
            out[f"{arm}.auc.{name}"], out[f"{arm}.recall.{name}"] = aucs[k], recall[k]
        per_class[arm] = np.array([m["odds"][mask].mean() for mask in masks])
    for a, b in PAIRS:
        if a not in model or b not in model:
            continue
        key = f"{a}-{b}"
        d = per_class[a] - per_class[b]
        for k, name in enumerate(CLASSES):
            out[f"{key}.logodds.{name}"] = d[k]
            out[f"{key}.auc.{name}"] = out[f"{a}.auc.{name}"] - out[f"{b}.auc.{name}"]
        out[f"{key}.logodds.balanced"] = d.mean()
        out[f"{key}.logodds.windows"] = (model[a]["odds"] - model[b]["odds"]).mean()
        out[f"{key}.logodds.periodic_minus_rest"] = d[PERIODIC].mean() - d[REST].mean()
        for metric in ("kappa", "balanced_acc", "auc.mean"):
            out[f"{key}.{metric}"] = out[f"{a}.{metric}"] - out[f"{b}.{metric}"]
    return out


def block_draws(n):
    """Resampled rows: contiguous blocks of 368 windows, the same draws for every quantity."""
    starts = np.arange(0, n, BLOCK)
    rng = np.random.default_rng(SEED)
    for _ in range(RESAMPLES):
        picked = rng.integers(len(starts), size=len(starts))
        yield np.concatenate([np.arange(s, min(s + BLOCK, n)) for s in starts[picked]])


def verdict(entry, sign=1.0):
    """Predicted side is sign * value > 0; resolved when the interval excludes zero on that side."""
    value, (low, high) = sign * entry["value"], sorted(sign * v for v in entry["ci95"])
    held = value > 0
    resolved = low > 0 if held else high < 0
    label = ("held" if resolved else "held, not resolved") if held else ("not held" if resolved else "not held, not resolved")
    return dict(value=value, ci95=[low, high], held=bool(held), resolved=bool(resolved), label=label)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True, help="reference run directory (test_scores.npz)")
    parser.add_argument("--runs", type=Path, required=True, help="directory holding tuev-addon_<tag>_torch_20261215/seed2")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    reference = np.load(args.reference / "test_scores.npz")
    y = reference["y"].astype(np.int64)
    logits, provenance = {"T0": reference["logits"]}, {}
    for arm, tag in ARMS.items():
        run = args.runs / f"tuev-addon_{tag}_torch_20261215" / "seed2"
        if not (run / "result.json").exists():
            continue
        scores = np.load(run / "test_scores.npz")
        if not np.array_equal(scores["y"], y):
            raise ValueError(f"{arm}: test labels differ from the reference's")
        logits[arm] = scores["logits"]
        result = json.loads((run / "result.json").read_text())
        provenance[arm] = dict(
            name=result["name"], test=result["test"], best_val=result["best_val"],
            selected_validation=result["selected_validation"], val_curve=result["val_curve"],
            epochs_run=result["epochs_run"], stopped_by=result["stopped_by"],
            wall_time_sec=result["wall_time_sec"], lr=result["config"]["lr"], epochs=result["config"]["epochs"],
            trainable_parameters=result["config"]["trainable_parameters"],
            max_abs_logit_change_vs_T0=float(np.abs(scores["logits"] - reference["logits"]).max()))
    model = {arm: dict(pred=z.argmax(-1), prob=probabilities(z), odds=true_class_log_odds(z, y))
             for arm, z in logits.items()}

    point = stats(y, model)
    draws, discarded = [], 0
    for rows in block_draws(len(y)):
        if len(np.unique(y[rows])) < len(CLASSES):
            discarded += 1
            continue
        draws.append(stats(y[rows], {a: {k: v[rows] for k, v in m.items()} for a, m in model.items()}))
    table = {}
    for key, value in point.items():
        low, high = np.percentile([d[key] for d in draws], [2.5, 97.5])
        table[key] = dict(value=float(value), ci95=[float(low), float(high)])

    predictions = {}
    planned = [("1. A beats its control", "A-A-ctrl.logodds.balanced", 1.0),
               ("2. B beats its control", "B-B-ctrl.logodds.balanced", 1.0),
               ("3. A's gain over its control is larger in GPED and PLED", "A-A-ctrl.logodds.periodic_minus_rest", 1.0),
               ("4. B's gain over its control is larger in SPSW, EYEM, ARTF and BCKG", "B-B-ctrl.logodds.periodic_minus_rest", -1.0),
               ("5. A+B exceeds T0", "A+B-T0.logodds.balanced", 1.0)]
    for label, key, sign in planned:
        if key in table:
            predictions[label] = dict(quantity=key, sign=sign, **verdict(table[key], sign))
    report = dict(
        plan="experiments/audits/frozen-addon-plan-20261215.md", seed=2,
        n=dict(zip(CLASSES, np.bincount(y, minlength=len(CLASSES)).tolist())),
        bootstrap=dict(resamples=len(draws), discarded=discarded, block=BLOCK,
                       blocks=int(np.ceil(len(y) / BLOCK)), seed=SEED),
        arms=provenance, predictions=predictions, quantities=table)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for label, p in predictions.items():
        print(f"{label}: {p['value']:+.4f} [{p['ci95'][0]:+.4f}, {p['ci95'][1]:+.4f}] {p['label']}")
    for arm in logits:
        print(f"{arm}: kappa {point[f'{arm}.kappa']:.4f} balanced_acc {point[f'{arm}.balanced_acc']:.4f} "
              f"auc {point[f'{arm}.auc.mean']:.4f}")


if __name__ == "__main__":
    main()
