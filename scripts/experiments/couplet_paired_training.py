"""Compare matched off / real / perm trainings on validation, by the rule fixed before training.

Usage: couplet_paired_training.py <runs directory> <prefix, e.g. couplet-wave-tuev> [--out file.json]
Rule: experiments/audits/coupling-method-20261222/basic-trunk-plan.md
"""
import argparse
import json
from pathlib import Path

import numpy as np

ARMS, SEEDS = ("off", "real", "perm"), (0, 1, 2)


def verdict(best):
    """best[arm] lists the selected validation score of each matched seed."""
    out = {}
    for other in ("off", "perm"):
        d = np.subtract(best["real"], best[other])
        out[f"real-{other}"] = {"per_seed": d.tolist(), "mean": float(d.mean()), "seeds_higher": int((d > 0).sum())}
    out["pass"] = all(v["mean"] > 0 and v["seeds_higher"] >= 2 for v in out.values())
    return out


def load(root, prefix):
    runs = {}
    for arm in ARMS:
        for seed in SEEDS:
            folder = Path(root) / f"{prefix}-{arm}" / f"seed{seed}"
            r = json.loads((folder / "validation_result.json").read_text())
            cfg = json.loads(json.dumps(r["config"]))
            if (r["test_evaluated"] or r["seed"] != seed or cfg["model_kwargs"].pop("couplet", "off") != arm
                    or r["epochs_run"] != cfg["epochs"] or len(r["val_curve"]) != cfg["epochs"]):
                raise ValueError(f"Incomplete or mismatched run: {folder}")
            history = json.loads((folder / "progress.json").read_text())["history"]
            row = history[r["best_val_index"]]
            runs[arm, seed] = {
                "config": {k: v for k, v in cfg.items() if k not in ("name", "seed")},
                "best": r["best_val"], "epoch": r["best_val_index"] + 1, "curve": r["val_curve"],
                "last5": float(np.mean(r["val_curve"][-5:])), "seconds": r["wall_time_sec"],
                "balanced_acc": r["best_val_metrics"]["balanced_acc"],
                "recall": (np.diag(row["confusion"]) / np.maximum(row["target_counts"], 1)).tolist()}
    first = runs["off", 0]["config"]
    if any(r["config"] != first for r in runs.values()):
        raise ValueError("Arms differ in more than the coupling input")
    return runs


def summarize(runs):
    table = {k: {a: [runs[a, s][k] for s in SEEDS] for a in ARMS} for k in ("best", "last5", "balanced_acc")}
    return {"rule": verdict(table["best"]), "secondary": {k: verdict(table[k]) for k in ("last5", "balanced_acc")},
            "scores": table, "mean": {k: {a: float(np.mean(v)) for a, v in t.items()} for k, t in table.items()},
            "selected_epoch": {a: [runs[a, s]["epoch"] for s in SEEDS] for a in ARMS},
            "recall_mean": {a: np.mean([runs[a, s]["recall"] for s in SEEDS], 0).tolist() for a in ARMS},
            "curves": {a: [runs[a, s]["curve"] for s in SEEDS] for a in ARMS},
            "seconds": {a: [runs[a, s]["seconds"] for s in SEEDS] for a in ARMS}, "test_evaluated": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("prefix")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = summarize(load(args.root, args.prefix))
    if args.out:
        args.out.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({k: result[k] for k in ("rule", "secondary", "scores", "mean", "selected_epoch", "recall_mean")}, indent=1))
