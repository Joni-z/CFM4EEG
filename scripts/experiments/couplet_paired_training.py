"""Compare matched off / real / perm trainings on validation, by the rule fixed before training.

Usage: couplet_paired_training.py <runs directory> <prefix, e.g. couplet-wave-tuev> [--out file.json]
Rules, in experiments/audits/coupling-method-20261222/:
  basic-trunk-plan.md    best epoch, seeds 0-2, at least 2 seeds higher (the defaults)
  stable-recipe-plan.md  --score last --seeds 3 4 5 6 7 --need 4
  the same file, step 1  --schedules: coupling-free runs only, both datasets, seeds 0-2
"""
import argparse
import json
from pathlib import Path

import numpy as np

ARMS, SEEDS = ("off", "real", "perm"), (0, 1, 2)
SCHEDULES, SCHEDULE_SETS = (3, 5, 10), ("tuev", "iiic")


def verdict(best, need=2):
    """best[arm] lists the validation score of each matched seed; `need` seeds must favour real."""
    out = {}
    for other in ("off", "perm"):
        d = np.subtract(best["real"], best[other])
        out[f"real-{other}"] = {"per_seed": d.tolist(), "mean": float(d.mean()), "seeds_higher": int((d > 0).sum())}
    out["pass"] = all(v["mean"] > 0 and v["seeds_higher"] >= need for v in out.values())
    return out


def load(root, prefix, seeds=SEEDS, arms=ARMS):
    runs = {}
    for arm in arms:
        for seed in seeds:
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
                "last": r["val_curve"][-1], "last_balanced_acc": history[-1]["metrics"]["balanced_acc"],
                "last5": float(np.mean(r["val_curve"][-5:])), "seconds": r["wall_time_sec"],
                "balanced_acc": r["best_val_metrics"]["balanced_acc"],
                "recall": (np.diag(row["confusion"]) / np.maximum(row["target_counts"], 1)).tolist()}
    first = runs[arms[0], seeds[0]]["config"]
    if any(r["config"] != first for r in runs.values()):
        raise ValueError("Arms differ in more than the coupling input")
    return runs


def summarize(runs, seeds=SEEDS, score="best", need=2):
    keys = ("best", "last", "last5", "balanced_acc", "last_balanced_acc")
    table = {k: {a: [runs[a, s][k] for s in seeds] for a in ARMS} for k in keys}
    return {"score": score, "seeds": list(seeds), "need": need, "rule": verdict(table[score], need),
            "secondary": {k: verdict(table[k], need) for k in keys if k != score},
            "scores": table, "mean": {k: {a: float(np.mean(v)) for a, v in t.items()} for k, t in table.items()},
            "selected_epoch": {a: [runs[a, s]["epoch"] for s in seeds] for a in ARMS},
            "recall_mean": {a: np.mean([runs[a, s]["recall"] for s in seeds], 0).tolist() for a in ARMS},
            "curves": {a: [runs[a, s]["curve"] for s in seeds] for a in ARMS},
            "seconds": {a: [runs[a, s]["seconds"] for s in seeds] for a in ARMS}, "test_evaluated": False}


def pick_schedule(last):
    """last[dataset][epochs] lists last-epoch scores; the shortest within .005 of the top wins."""
    mean = {e: float(np.mean([np.mean(last[d][e]) for d in last])) for e in SCHEDULES}
    top = max(mean.values())
    return {"mean": mean, "chosen_epochs": min(e for e in SCHEDULES if mean[e] >= top - .005)}


def schedules(roots):
    """One directory of couplet-recipe-<dataset>-e<epochs>-off runs per dataset."""
    last = {}
    for d, root in zip(SCHEDULE_SETS, roots, strict=True):
        last[d] = {}
        for e in SCHEDULES:
            runs = load(root, f"couplet-recipe-{d}-e{e}", arms=("off",))
            if any(r["config"]["epochs"] != e for r in runs.values()):
                raise ValueError("Schedule does not match its name")
            last[d][e] = [runs["off", s]["last"] for s in SEEDS]
    return {"last_epoch": last, **pick_schedule(last)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path)
    parser.add_argument("prefix", help="run prefix, or the IIIC directory with --schedules")
    parser.add_argument("--schedules", action="store_true")
    parser.add_argument("--score", choices=("best", "last"), default="best")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--need", type=int, default=2)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.schedules:
        result = shown = schedules((args.root, args.prefix))
    else:
        result = summarize(load(args.root, args.prefix, args.seeds), args.seeds, args.score, args.need)
        shown = {k: v for k, v in result.items() if k not in ("curves", "seconds")}
    if args.out:
        args.out.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(shown, indent=1))
