"""Gate G2 of the morphology operators: metrics, paired block-bootstrap intervals, predictions.

Plan: experiments/audits/morphology-operators-plan-20261215.md. Reads the
test_scores.npz of the reference and of each arm; trains and evaluates nothing.
The measures and the bootstrap are those of frozen_addon_report.py.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frozen_addon_report import BLOCK, RESAMPLES, SEED, auc, block_draws, probabilities, true_class_log_odds, verdict  # noqa: E402

DATASETS = {
    "tuev": dict(classes=["SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"], target=[1, 2]),
    "iiic": dict(classes=["Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"], target=[2, 3]),
}
PAIRS = [("R", "R-ctrl"), ("R", "reference"), ("R-ctrl", "reference")]


def kappa_and_recall(y, pred, k):
    cm = np.bincount(y * k + pred, minlength=k * k).reshape(k, k).astype(np.float64)
    n = cm.sum()
    expected = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    return (np.trace(cm) / n - expected) / (1 - expected), np.diag(cm) / cm.sum(1)


def stats(y, model, classes, target):
    out, per_class = {}, {}
    masks = [y == k for k in range(len(classes))]
    for arm, m in model.items():
        kappa, recall = kappa_and_recall(y, m["pred"], len(classes))
        out[f"{arm}.kappa"], out[f"{arm}.balanced_acc"] = kappa, recall.mean()
        aucs = [auc(masks[k], m["prob"][:, k]) for k in range(len(classes))]
        out[f"{arm}.auc.mean"] = float(np.mean(aucs))
        for k, name in enumerate(classes):
            out[f"{arm}.auc.{name}"], out[f"{arm}.recall.{name}"] = aucs[k], recall[k]
        per_class[arm] = np.array([m["odds"][mask].mean() for mask in masks])
    for a, b in PAIRS:
        if a not in model or b not in model:
            continue
        key, d = f"{a}-{b}", per_class[a] - per_class[b]
        for k, name in enumerate(classes):
            out[f"{key}.logodds.{name}"] = d[k]
            out[f"{key}.auc.{name}"] = out[f"{a}.auc.{name}"] - out[f"{b}.auc.{name}"]
        out[f"{key}.logodds.balanced"] = d.mean()
        out[f"{key}.logodds.target"] = d[target].mean()
        out[f"{key}.logodds.windows"] = (model[a]["odds"] - model[b]["odds"]).mean()
        out[f"{key}.auc.target"] = np.mean([out[f"{key}.auc.{classes[k]}"] for k in target])
        for metric in ("kappa", "balanced_acc", "auc.mean"):
            out[f"{key}.{metric}"] = out[f"{a}.{metric}"] - out[f"{b}.{metric}"]
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=sorted(DATASETS), required=True)
    parser.add_argument("--reference", type=Path, required=True, help="directory with the reference's test_scores.npz")
    parser.add_argument("--arm", action="append", default=[], metavar="NAME=RUN_DIR", help="R=<run> and R-ctrl=<run>")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = DATASETS[args.dataset]
    classes, target = spec["classes"], spec["target"]
    reference = np.load(args.reference / "test_scores.npz")
    y = reference["y"].astype(np.int64)
    logits, provenance = {"reference": reference["logits"]}, {}
    for item in args.arm:
        arm, run = item.split("=", 1)
        run = Path(run)
        scores = np.load(run / "test_scores.npz")
        if not np.array_equal(scores["y"], y):
            raise ValueError(f"{arm}: test labels differ from the reference's")
        logits[arm] = scores["logits"]
        result = json.loads((run / "result.json").read_text())
        provenance[arm] = dict(
            name=result["name"], run=str(run), test=result["test"], best_val=result["best_val"],
            val_curve=result["val_curve"], epochs_run=result["epochs_run"], stopped_by=result["stopped_by"],
            wall_time_sec=result["wall_time_sec"], lr=result["config"]["lr"], epochs=result["config"]["epochs"],
            best_val_tag=result.get("best_val_tag") or (result.get("selected_validation") or {}).get("tag"),
            test_evaluated_by=result.get("test_evaluated_by", "trainer"),
            max_abs_logit_change_vs_reference=float(np.abs(scores["logits"] - reference["logits"]).max()))
    model = {arm: dict(pred=z.argmax(-1), prob=probabilities(z), odds=true_class_log_odds(z, y))
             for arm, z in logits.items()}
    point = stats(y, model, classes, target)
    draws, discarded = [], 0
    for rows in block_draws(len(y)):
        if len(np.unique(y[rows])) < len(classes):
            discarded += 1
            continue
        draws.append(stats(y[rows], {a: {k: v[rows] for k, v in m.items()} for a, m in model.items()}, classes, target))
    table = {}
    for key, value in point.items():
        low, high = np.percentile([d[key] for d in draws], [2.5, 97.5])
        table[key] = dict(value=float(value), ci95=[float(low), float(high)])
    predictions = {}
    names = " and ".join(classes[k] for k in target)
    for label, key in [("1. R beats its twin", "R-R-ctrl.logodds.balanced"),
                       (f"2. R beats its twin on {names}", "R-R-ctrl.logodds.target"),
                       ("3. R against the reference (description)", "R-reference.logodds.balanced")]:
        if key in table:
            predictions[label] = dict(quantity=key, **verdict(table[key]))
    report = dict(plan="experiments/audits/morphology-operators-plan-20261215.md", dataset=args.dataset,
                  classes=classes, target_classes=[classes[k] for k in target],
                  n=dict(zip(classes, np.bincount(y, minlength=len(classes)).tolist())),
                  bootstrap=dict(resamples=len(draws), discarded=discarded, block=BLOCK,
                                 blocks=int(np.ceil(len(y) / BLOCK)), seed=SEED, planned=RESAMPLES),
                  arms=provenance, predictions=predictions, quantities=table)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for label, p in predictions.items():
        print(f"{label}: {p['value']:+.4f} [{p['ci95'][0]:+.4f}, {p['ci95'][1]:+.4f}] {p['label']}")
    for arm in logits:
        print(f"{arm}: kappa {point[f'{arm}.kappa']:.4f} balanced_acc {point[f'{arm}.balanced_acc']:.4f} "
              f"auc {point[f'{arm}.auc.mean']:.4f}")


if __name__ == "__main__":
    main()
