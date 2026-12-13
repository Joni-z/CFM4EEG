"""Metrics, paired block-bootstrap intervals and predictions for the coupling-selection arms.

Plan: experiments/audits/coupling-selection-plan-20261214.md. Reads the
outputs of coupling_selection_eval.py; trains and evaluates nothing.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.training.metrics import pr_auc  # noqa: E402

SEED, RESAMPLES, BLOCKS = 20261214, 2000, 80
CLASSES = ["SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"]
SOURCES = {"pathological": [0, 1, 2], "normal": [5], "non_brain": [3, 4]}
TUEV = {"T0": "reference", "T1": "pairgate", "T2": "mechanism", "T3": "sourcegate"}
TUSZ = {"S0": "reference", "S1": "artifactmix", "S2": "sourcegate"}
MARGIN = 0.01


def block_draws(n):
    """Resampled row indices: contiguous blocks, the same draws for every quantity."""
    length = -(-n // BLOCKS)
    starts = np.arange(0, n, length)
    rng = np.random.default_rng(SEED)
    for _ in range(RESAMPLES):
        picked = rng.integers(len(starts), size=len(starts))
        yield np.concatenate([np.arange(s, min(s + length, n)) for s in starts[picked]])


def summarize(point, draws, discarded):
    out = {}
    for key, value in point.items():
        column = np.array([d[key] for d in draws])
        low, high = np.percentile(column, [2.5, 97.5])
        out[key] = dict(value=float(value), ci95=[float(low), float(high)])
    out["_bootstrap"] = dict(resamples=len(draws), discarded=discarded, blocks=BLOCKS, seed=SEED)
    return out


def tuev_stats(y, pred):
    """pred: {arm: {"real": argmax, "shuffled": argmax}} -> flat dict of every planned quantity."""
    out = {}
    for arm, p in pred.items():
        out[f"{arm}.kappa"] = cohen_kappa_score(y, p["real"])
        out[f"{arm}.balanced_acc"] = balanced_accuracy_score(y, p["real"])
        out[f"{arm}.shuffled.kappa"] = cohen_kappa_score(y, p["shuffled"])
        out[f"{arm}.shuffle_change.kappa"] = out[f"{arm}.kappa"] - out[f"{arm}.shuffled.kappa"]
        for k, name in enumerate(CLASSES):
            rows = y == k
            real, shuffled = (p["real"][rows] == k).mean(), (p["shuffled"][rows] == k).mean()
            out[f"{arm}.recall.{name}"] = real
            out[f"{arm}.shuffle_change.recall.{name}"] = real - shuffled
        for source, members in SOURCES.items():
            out[f"{arm}.shuffle_change.recall.{source}"] = np.mean(
                [out[f"{arm}.shuffle_change.recall.{CLASSES[k]}"] for k in members])
    for arm in pred:
        if arm == "T0":
            continue
        for key in [k.split(".", 1)[1] for k in out if k.startswith("T0.")]:
            out[f"{arm}-T0.{key}"] = out[f"{arm}.{key}"] - out[f"T0.{key}"]
    return out


def tusz_stats(y, score, injected):
    """score: {arm: {"clean": p, "artifact": p}}; drop = clean - artifact on the full test set."""
    out = {}
    for arm, s in score.items():
        for metric, fn in (("pr_auc", pr_auc), ("auroc", roc_auc_score)):
            clean, artifact = fn(y, s["clean"]), fn(y, s["artifact"])
            out[f"{arm}.clean.{metric}"] = clean
            out[f"{arm}.artifact.{metric}"] = artifact
            out[f"{arm}.drop.{metric}"] = clean - artifact
            sub_clean, sub_artifact = fn(y[injected], s["clean"][injected]), fn(y[injected], s["artifact"][injected])
            out[f"{arm}.injected_only.drop.{metric}"] = sub_clean - sub_artifact
    for arm in score:
        if arm == "S0":
            continue
        for key in [k.split(".", 1)[1] for k in out if k.startswith("S0.")]:
            out[f"{arm}-S0.{key}"] = out[f"{arm}.{key}"] - out[f"S0.{key}"]
    return out


def verdict(entry, threshold, lower_is_held=False):
    """Prediction on the point estimate; resolved when the interval lies on the same side."""
    value, (low, high) = entry["value"], entry["ci95"]
    held = value < threshold if lower_is_held else value >= threshold
    same_side = (high < threshold if lower_is_held else low >= threshold) if held else (
        low >= threshold if lower_is_held else high < threshold)
    return dict(held=bool(held), resolved=bool(same_side), value=value, ci95=[low, high], threshold=threshold,
                label=("held" if held else "not held") + ("" if same_side else ", not resolved"))


def positive_score(logits):
    if logits.ndim == 2 and logits.shape[1] == 2:
        logits = logits[:, 1] - logits[:, 0]
    return 1.0 / (1.0 + np.exp(-np.clip(logits.reshape(-1), -80, 80)))


def load(runs, prefix, arms):
    found = {}
    for arm, tag in arms.items():
        run = runs / f"{prefix}-select_{tag}_torch_20261214" / "seed2"
        if (run / "eval" / "result.json").exists():
            found[arm] = run
    return found


def provenance(run):
    result, evaluation = json.loads((run / "result.json").read_text()), json.loads((run / "eval/result.json").read_text())
    return dict(name=result["name"], test=result["test"], best_val=result["best_val"],
                epochs_run=result["epochs_run"], stopped_by=result["stopped_by"],
                wall_time_sec=result["wall_time_sec"], n_params_M=result["n_params_M"],
                checkpoint_sha256=evaluation["checkpoint_sha256"], checkpoint_tag=evaluation["checkpoint_tag"],
                max_abs_diff_vs_trainer=evaluation["max_abs_diff_vs_trainer"],
                max_abs_diff_order_check=evaluation.get("max_abs_diff_order_check"),
                eval_elapsed_sec=evaluation["elapsed_sec"], eval_files=evaluation["files"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--data", type=Path, required=True, help="directory holding tuev/ and tusz/ test_labels.npy")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = dict(plan="experiments/audits/coupling-selection-plan-20261214.md", seed=2, margin=MARGIN, arms={})

    runs = load(args.runs, "tuev", TUEV)
    if "T0" in runs:
        y = np.load(args.data / "tuev/test_labels.npy")
        pred = {arm: {kind: np.load(run / f"eval/test_logits_{kind}.npy").argmax(-1) for kind in ("real", "shuffled")}
                for arm, run in runs.items()}
        draws, discarded = [], 0
        for rows in block_draws(len(y)):
            if len(np.unique(y[rows])) < len(CLASSES):
                discarded += 1
                continue
            draws.append(tuev_stats(y[rows], {a: {k: v[rows] for k, v in p.items()} for a, p in pred.items()}))
        report["tuev"] = summarize(tuev_stats(y, pred), draws, discarded)
        report["tuev"]["_n"] = dict(zip(CLASSES, np.bincount(y, minlength=6).tolist()))
        report["arms"].update({arm: provenance(run) for arm, run in runs.items()})
        report["predictions"] = {f"{arm} kappa not lower than T0 by more than {MARGIN}":
                                 verdict(report["tuev"][f"{arm}-T0.kappa"], -MARGIN)
                                 for arm in runs if arm != "T0"}
        for arm, run in runs.items():
            if (run / "eval/gates.npz").exists():
                gates = np.load(run / "eval/gates.npz")
                report["arms"][arm]["gates"] = {k: gates[k].tolist() for k in gates.files
                                                if k not in ("alignment_weight", "scale_proj_weight")}
                if "scale_proj_weight" in gates.files:
                    weight = gates["scale_proj_weight"]
                    half = weight.shape[1] // 2
                    report["arms"][arm]["scale_proj_norm"] = dict(
                        first_window=float(np.linalg.norm(weight[:, :half])),
                        long_window=float(np.linalg.norm(weight[:, half:])))
                if "alignment_weight" in gates.files:
                    report["arms"][arm]["alignment_weight_row_norm"] = np.linalg.norm(gates["alignment_weight"], axis=1).tolist()
            if (run / "eval/test_source_posterior.npy").exists():
                posterior = np.load(run / "eval/test_source_posterior.npy")
                report["arms"][arm]["mean_source_posterior_by_class"] = {
                    name: posterior[y == k].mean(0).tolist() for k, name in enumerate(CLASSES)}

    runs = load(args.runs, "tusz", TUSZ)
    if "S0" in runs:
        y = np.load(args.data / "tusz/test_labels.npy")
        score = {arm: dict(clean=positive_score(np.load(run / "eval/test_logits_real.npy")),
                           artifact=positive_score(np.load(run / "eval/test_logits_artifact.npy")))
                 for arm, run in runs.items()}
        plans = [np.load(run / "eval/injection_plan.npz") for run in runs.values()]
        if any(not np.array_equal(plans[0][k], p[k]) for p in plans for k in plans[0].files):
            raise ValueError("Arms were evaluated with different injections")
        injected = plans[0]["injected"]
        draws, discarded = [], 0
        for rows in block_draws(len(y)):
            if y[rows].min() == y[rows].max() or y[rows][injected[rows]].min() == y[rows][injected[rows]].max():
                discarded += 1
                continue
            draws.append(tusz_stats(y[rows], {a: {k: v[rows] for k, v in s.items()} for a, s in score.items()},
                                    injected[rows]))
        report["tusz"] = summarize(tusz_stats(y, score, injected), draws, discarded)
        report["tusz"]["_n"] = dict(windows=len(y), positive=int(y.sum()), injected=int(injected.sum()))
        report["arms"].update({arm: provenance(run) for arm, run in runs.items()})
        for arm in runs:
            if arm == "S0":
                continue
            report.setdefault("predictions", {})[f"{arm} reduces the artifact-injection PR-AUC drop of S0"] = verdict(
                report["tusz"][f"{arm}-S0.drop.pr_auc"], 0.0, lower_is_held=True)
            report["predictions"][f"{arm} clean PR-AUC not lower than S0 by more than {MARGIN}"] = verdict(
                report["tusz"][f"{arm}-S0.clean.pr_auc"], -MARGIN)
            if (runs[arm] / "eval/test_source_posterior.npy").exists():
                posterior = np.load(runs[arm] / "eval/test_source_posterior.npy")
                report["arms"][arm]["mean_source_posterior_by_class"] = {
                    name: posterior[y == k].mean(0).tolist() for k, name in enumerate(["non_seizure", "seizure"])}
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report.get("predictions"), indent=2))


if __name__ == "__main__":
    main()
