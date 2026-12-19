"""Additional paired patient replay for recovered IDs and TUAB's held-out patients.

Use after fitting. No fitting or score-based exclusion. Only aggregate output.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

if __package__:
    from . import v6_atlas as va
else:
    import v6_atlas as va

vf = va.vf
TASKS = {"tuev": ([1, 2], 5), "iiic": ([2, 3], 0), "isruc": ([3], 0)}
SEED = 20261219
ARMS = ("F", "MI", "all", "fine", "env", "noR", "Rshuffle", "Renv", "lags", "randomlags")
FOCUS = (("MI", "F"), ("all", "MI"), ("all", "env"), ("all", "fine"), ("all", "noR"),
         ("all", "Renv"), ("all", "Rshuffle"), ("lags", "randomlags"))


def load(path):
    return json.loads(path.read_text())


def score_group(y, patient, pred, metric, pairs):
    ids, g = np.unique(patient, return_inverse=True)
    g = g.ravel()
    n = len(ids)
    draws = np.random.default_rng(SEED).multinomial(n, np.ones(n)/n, size=1000)
    point = {a: va.score(y, z, metric) for a, z in pred.items()}
    boot = va.boot_scores(y, pred, metric, g, draws)
    differences = {}
    for a, b in pairs:
        value = va.interval(point[a]-point[b], boot[a]-boot[b])
        if n <= 2:
            value["ci"] = None
        differences[a+"-"+b] = value
    return dict(patients=n, n=len(y), scores=point, contrasts=differences)


def replay(root, out, d):
    folder = out / d
    src = vf.paths(root, d)[0]
    report = dict(dataset=d, code=vf.sha(__file__), metric=va.METRICS.get(d, "cohen_kappa"),
                  seed=SEED, job=os.environ.get("SLURM_JOB_ID"), masks={}, tasks={})
    dest = folder / "patient_replay.json"
    vf.require(not dest.exists(), "existing replay")
    for s in ("val", "test"):
        mask = folder / f"{s}_patient.npy"
        if not mask.exists():
            continue
        receipt = load(mask.with_suffix(".json"))
        vf.require(vf.sha(mask) == receipt["sha256"], "unbound patient file")
        labels = src / f"{s}_labels.npy"
        vf.require(vf.sha(labels) == load(folder / "input.json")["files"][labels.name], "labels")
        y = np.load(labels).reshape(-1).astype(int)
        ids = np.load(mask)
        vf.require(ids.shape == y.shape and ids.min() >= 0, "groups")
        keep = np.ones(len(y), dtype=bool)
        if d == "tuab":
            if s == "test":
                continue
            path = folder / "val_noleak.npy"
            keep = np.load(path)
            vf.require(keep.dtype == bool and keep.sum() == 74712 and len(np.unique(ids[keep])) == 421
                       and not np.intersect1d(ids[~keep], ids[keep]).size, "TUAB validation exclusion")
            report["mask"] = vf.sha(path)
        report["masks"][s] = vf.sha(mask)
        for task in ("full", "target"):
            active = keep.copy()
            truth = y
            metric = report["metric"]
            arms, pairs = ARMS, FOCUS
            if task == "target":
                pos, ref = TASKS.get(d, ([1], 0))
                active &= np.isin(y, pos+[ref])
                truth = (y != ref).astype(int)
                metric = "auroc"
                arms, pairs = ("F", "pair", "subband"), (("pair", "F"), ("pair", "subband"))
            pred = {}
            for a in arms:
                path = folder / task / f"{a}.npz"
                info = load(path.with_suffix(".json"))
                vf.require(vf.sha(path) == info["predictions"], "prediction mismatch")
                with np.load(path) as f:
                    z = f[s]
                task_keep = keep if task == "full" else keep[np.isin(y, pos+[ref])]
                pred[a] = z[task_keep]
            result = score_group(truth[active], ids[active], pred, metric, pairs)
            report["tasks"].setdefault(task, {})[s] = result
            print(d, task, s, result["patients"], result["contrasts"].get("all-MI"), flush=True)
    vf.require(report["tasks"], "no usable maps")
    vf.write_json(dest, report)


if __name__ == "__main__":
    replay(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
