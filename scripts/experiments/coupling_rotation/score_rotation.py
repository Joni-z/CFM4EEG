"""Evaluate the eight rotation files together. Same patient draws and kappa implementation as L23."""
import argparse
import json
from pathlib import Path

import numpy as np

import score
import train
import readout
import run_rotation as run


def passes(d, cutoff):
    return bool(len(d["by_seed"]) == 3 and min(d["by_seed"]) > 0 and d["mean"] >= cutoff and d["ci"][0] > 0)


def summarize(prob, errors, y, g, draws):
    if not np.isfinite(prob).all() or not np.isfinite(errors).all():
        raise ValueError("Non-finite probabilities or conditional errors")
    scores = score.measure(prob, y, g, draws)
    scores.update(arms=run.LABELS, seeds=run.SEEDS)
    real = score.pick(scores, "rotation:real")
    controls = {"single": "single:real", "scrambled": "rotation:perm"}
    diffs = {key: score.pair(real, score.pick(scores, arm)) for key, arm in controls.items()}
    kappa = dict(by_arm_seed=scores["kappa"].reshape(3, 3).tolist(), differences=diffs,
                 passed=all(passes(d, .05) for d in diffs.values()))
    r2, boot, each = readout.measure(errors, g, draws)

    def delta(i):
        diff = r2[1] if i is None else r2[1] - r2[i]
        bs = boot[1] if i is None else boot[1] - boot[i]
        return dict(by_seed=diff.tolist(), mean=float(diff.mean()), ci=np.quantile(bs.mean(0), [.025, .975]).tolist())

    comparisons = dict(single=delta(0), scrambled=delta(2), singles_alone=delta(None))
    probe = dict(by_arm_seed=r2.tolist(), by_arm_seed_pair=each.tolist(), differences=comparisons,
                 passed=all(passes(d, 0) for d in comparisons.values()))
    outcome = {(True, True): "both", (True, False): "score_only", (False, True): "readout_only", (False, False): "neither"}
    return dict(windows=len(y), patients=len(np.unique(g)), kappa=kappa, readout=probe,
                outcome=outcome[kappa["passed"], probe["passed"]])


def check(condition, name):
    if not condition:
        raise ValueError(f"Invalid or inconsistent {name}")


def direction(root, out, name, t, u):
    folds, gone = run.tables(root, name)
    other = score.OTHER[name]
    cross_rows = np.flatnonzero(np.isin(np.concatenate([
        np.load(root / train.FOLDER[other] / f"{s}_labels.npy").reshape(-1)
        for s in ("train", "val")]), train.SHARED[other]))
    n, m = len(t["y"]), len(u["y3"])
    own = np.empty((9, n, 6), np.float32)
    errors = np.empty((10, n, 6), np.float64)
    cross = np.zeros((9, m, 3), np.float32)
    seen = np.zeros(n, bool)
    for k in range(4):
        with np.load(out / f"{name}-f{k}.npz", allow_pickle=False) as z:
            rows = z["rows"]
            check(np.array_equal(z["arms"], run.LABELS) and np.array_equal(z["seeds"], run.SEEDS), "arm order")
            check(int(z["params"]) == 227398, "parameter count")
            check(np.array_equal(rows, run.split(folds, gone, k)[1]) and not seen[rows].any(), "fold rows")
            check(np.array_equal(cross_rows, z["cross_rows"]), "transfer order")
            check(z["oof"].shape == (9, len(rows), 6) and z["cross"].shape == (9, m, 3), "logit shapes")
            check(z["errors"].shape == (10, len(rows), 6), "readout errors")
            seen[rows] = True
            own[:, rows] = score.softmax(z["oof"])
            errors[:, rows] = z["errors"]
            cross += score.softmax(z["cross"]) / 4
            pred = z["pac_pred"]
            check(pred.shape == (10, m, 16, 6) and z["pac_target"].shape == pred.shape[1:], "readout shapes")
            if k == 0:
                mean_pred = np.zeros_like(pred, dtype=np.float64)
                target = z["pac_target"]
            else:
                check(np.array_equal(target, z["pac_target"]), "cross PAC target")
            mean_pred += pred / 4
    check(seen.all(), "OOF coverage")
    same = summarize(own, errors, t["y"], t["g"], t["wg"])
    transfer = summarize(cross, readout.errors(mean_pred, target), u["y3"], u["g3"], u["wg3"])
    return same, transfer


def report(root, out):
    manifest = json.loads((out / "manifest.json").read_text())
    check(manifest["sources"] == run.sources(), "source hashes")
    table = {d: score.tables(root, d) for d in train.FOLDER}
    cells = {}
    for d, other in score.OTHER.items():
        cells[d], cells[f"{d}->{other}"] = direction(root, out, d, table[d], table[other])
    summary = dict(arms=run.LABELS[::3].tolist(), seeds=[0, 1, 2], draws=score.DRAWS, cells=cells)
    serialized = json.dumps(summary, allow_nan=False, indent=2)
    with (out / "summary.json").open("x") as f:
        f.write(serialized + "\n")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    report(args.root, args.out)
