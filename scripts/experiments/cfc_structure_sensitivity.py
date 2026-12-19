"""Read-only prediction replay and validation-only within-stratum AUROC.

After cfc_structure_probe.py report, run this file with ROOT OUT COHORT_INDEX.
Only new output: OUT/<cohort>/sensitivity.json. The original probe, scorer,
training code and bootstraps are not imported. No per-window values exported.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np

if __package__:
    from . import v6_atlas_features as atlas
else:
    import v6_atlas_features as atlas

require = atlas.require
PLAN = "6adb9094101204b0e0d1f9a1a5adbbd7945b89dc82da1dc4db23104bf56647a7"
MATCH = [("all", b) for b in ("MI", "fine", "env", "noR", "Rshuffle", "Renv")] + [("AACsync", "MI")]
TIMING = [("AACsync", b) for b in ("AACshift", "AACmirror")] + [
    ("envsync", b) for b in ("env", "envshift", "envmirror")]
METRIC = {"chbmit": "pr_auc", "tusz": "pr_auc", "tuab": "auroc"}
TASKS = {
    "tuev": {"target": ([1, 2], 5), "gped_bckg": ([1], 5), "pled_bckg": ([2], 5),
             "gped_artf": ([1], 4), "pled_artf": ([2], 4)},
    "iiic": {"target": ([2, 3], 0), "lpd_lrda": ([2], 4), "gpd_grda": ([3], 5)},
    "isruc": {"target": ([3], 0)},
}


def read(p):
    return json.loads(p.read_text())


def score(y, pred, metric, weights=None):
    """Weighted kappa or area over tied score groups. PR uses trapezoids."""
    if np.unique(y).size < 2:
        return None
    w = np.ones(len(y)) if weights is None else weights
    if metric == "cohen_kappa":
        p = pred.astype(int)
        require(np.array_equal(p, pred), "kappa needs class IDs")
        k = int(max(y.max(), p.max())) + 1
        a = np.bincount(y, weights=w, minlength=k)
        b = np.bincount(p, weights=w, minlength=k)
        chance = np.dot(a, b) / w.sum()**2
        return float((w[y == p].sum() / w.sum() - chance) / (1 - chance))
    require(metric in ("auroc", "pr_auc") and set(np.unique(y)) == {0, 1}, "binary metric")
    order = np.argsort(-pred, kind="stable")
    start = np.r_[0, 1 + np.flatnonzero(np.diff(pred[order]))]
    positive = np.add.reduceat((w*y)[order], start)
    negative = np.add.reduceat((w*(1-y))[order], start)
    tp, fp = positive.cumsum(), negative.cumsum()
    if metric == "auroc":
        # Negatives below each positive, with half credit for ties.
        return float(np.sum(positive*(fp[-1]-fp+negative/2)) / (tp[-1]*fp[-1]))
    precision = np.r_[1., tp/(tp+fp)]
    return float(np.sum((precision[1:]+precision[:-1])*positive) / (2*tp[-1]))


def strata(train, val):
    require(train.shape[1] == val.shape[1] == 4 and
            np.isfinite(train).all() and np.isfinite(val).all(), "stratification inputs")
    cuts = np.quantile(train, [1/3, 2/3], axis=0)
    groups = ((val[:, None, :] >= cuts).sum(axis=1) @ np.array([1, 3, 9, 27]))
    return groups, cuts


def difference(a, b):
    return None if a is None or b is None else a - b


def contrasts(scores, pairs):
    return {a+"-"+b: difference(scores[a], scores[b]) for a, b in pairs}


def support(kept, total):
    return dict(kept=int(kept), total=int(total), fraction=float(kept/total) if total else None)


def stratified(train, val, y, predictions, pairs):
    groups, cuts = strata(train, val)
    names = sorted({arm for pair in pairs for arm in pair})
    sums = dict.fromkeys(names, 0.)
    pn = pos = neg = used = 0
    for group in np.unique(groups):
        i = np.flatnonzero(groups == group)
        p = int(y[i].sum())
        q = len(i) - p
        if not p*q:
            continue
        for key in names:
            sums[key] += p*q*score(y[i], predictions[key][i], "auroc")
        used += 1
        pos += p
        neg += q
        pn += p*q
    total = int(y.sum())
    auc = {key: value/pn if pn else None for key, value in sums.items()}
    return dict(cut_columns=["delta_log", "beta_log", "delta_beta_mi", "cycles"],
                cutpoints=cuts.tolist(), populated=int(np.unique(groups).size), mixed=used,
                positive=support(pos, total), negative=support(neg, len(y)-total),
                windows=support(pos+neg, len(y)), pairs=support(pn, total*(len(y)-total)),
                scores=auc, contrasts=contrasts(auc, pairs))


def patients(y, pred, ids, metric, pairs):
    rows = []
    for j, patient in enumerate(np.unique(ids), 1):
        take = ids == patient
        a = {key: score(y[take], v[take], metric) for key, v in pred.items()}
        rows.append(dict(index=j, n=int(take.sum()), positive=int(y[take].sum()),
                         scores=a, contrasts=contrasts(a, pairs)))
    return rows


def subset(labels, pair):
    if pair is None:
        return np.ones(len(labels), bool), labels
    positive, negative = pair
    take = np.isin(labels, positive + [negative])
    return take, (labels[take] != negative).astype(int)


def load_inputs(root, folder, d, checked):
    data, _ = atlas.paths(root, d)
    atlas.check_manifest(data, d)
    for key in ("inputs", "summary"):
        name = "input" if key == "inputs" else key
        require(checked[key] == atlas.sha(folder / f"{name}.json"), key)
    spec = read(folder / "input.json")
    summary = read(folder / "summary.json")
    require(spec["dataset"] == summary["dataset"] == d, "dataset")
    column = summary["names"].index("cycles")*6
    rows = {}
    for s, n in zip(atlas.SPLITS, atlas.COHORTS[d][0]):
        name = f"{s}_labels.npy"
        require(atlas.sha(data / name) == spec["files"][name], name)
        labels = np.load(data / name).reshape(-1).astype(int)
        require(labels.shape == (n,), "label shape")
        parts = dict(labels=labels)
        if s != "test":
            path = root / "CFM4EEG-v6-atlas-20261215" / "results" / d / f"{s}_summaries.npy"
            x = folder / f"{s}_X.npy"
            require(atlas.sha(path) == spec["files"][path.name] and atlas.sha(x) == summary[s], s)
            base = np.load(path, mmap_mode="r")
            aux = np.load(x, mmap_mode="r")
            require(base.shape == (n, 114) and aux.shape == (n, 6*len(summary["names"])), "covariates")
            parts["cov"] = np.column_stack((base[:, [0, 18, 96]], aux[:, column]))
        if s != "train":
            for key in ("groups.npz", "held.npy", "patient.npy"):
                path = folder / f"{s}_{key}"
                if key == "patient.npy" and path.name not in checked:
                    continue
                require(atlas.sha(path) == checked[path.name], key)
                if key == "groups.npz":
                    with np.load(path) as z:
                        parts["first"] = z["first"]
                else:
                    parts[path.stem[len(s)+1:]] = np.load(path)
        rows[s] = parts
    return rows


def replay(y, first, held, pred, metric, record, split, pairs):
    _, inverse, counts = np.unique(first, return_inverse=True, return_counts=True)
    w = 1. / counts[inverse.ravel()]
    table = {}
    for key, values in pred.items():
        require(y.shape == values.shape and np.isfinite(values).all(), key)
        original = record["arms"][key][split]
        require((len(y), int((~held).sum())) == (original["n"], original["excluded"]), "support")
        raw = score(y, values, metric)
        table[key] = dict(score=raw, equal=score(y, values, metric, w),
                          held=raw if held.all() else score(y[held], values[held], metric))
    errors = []
    for key, row in table.items():
        for kind, value in row.items():
            errors.append(error(value, record["arms"][key][split][kind]))
    for a, b in pairs:
        for kind, name in [("score", "value"), ("equal", "equal"), ("held", "held")]:
            delta = difference(table[a][kind], table[b][kind])
            errors.append(error(delta, record["contrasts"][a+"-"+b][split][name]))
    return dict(arms=len(table), contrasts=len(pairs), checked=len(errors), max_abs=max(errors))


def error(value, reported):
    if value is None or reported is None:
        require(value is reported, "undefined score mismatch")
        return 0.
    require(np.isfinite(value) and np.isfinite(reported), "nonfinite score")
    return float(abs(value-reported))


def verify(root, out, index):
    require(0 <= index < len(atlas.COHORTS), "cohort index")
    d = tuple(atlas.COHORTS)[index]
    folder = out / d
    src = Path(__file__).resolve()
    plan = src.with_name("sensitivity-plan.md")
    if not plan.exists():
        plan = src.parents[2] / "experiments/audits/cfc-structure-20261219/sensitivity-plan.md"
    require(atlas.sha(plan) == PLAN, "plan")
    report = read(folder / "results.json")
    require(report["dataset"] == d and report["checked"] == read(folder / "checked.json"), "receipt")
    tasks = {"full": None, **TASKS.get(d, {"target": ([1], 0)})}
    require(set(tasks) == set(report["tasks"]), "task inventory")
    rows = load_inputs(root, folder, d, report["checked"])
    result = dict(dataset=d, plan=PLAN, code=atlas.sha(src), atlas=atlas.sha(atlas.__file__),
                  results=atlas.sha(folder / "results.json"), job=os.getenv("SLURM_JOB_ID", "local"),
                  replay={}, stratified={}, patients={})
    for task, pair in tasks.items():
        record = report["tasks"][task]
        metric = METRIC.get(d, "cohen_kappa") if pair is None else "auroc"
        require(metric == record["metric"], "metric")
        # Frozen full report has 28 arms and 27 contrasts. The binary report
        # adds five timing controls only for TUEV and IIIC.
        size = (28, 27) if pair is None else ((16, 15) if d in ("tuev", "iiic") else (11, 10))
        require((len(record["arms"]), len(record["contrasts"])) == size, "incomplete report")
        if pair is not None:
            require(list(pair) == record["labels"], "binary labels")
        train, y = subset(rows["train"]["labels"], pair)
        require(np.bincount(y).tolist() == record["counts"]["train"], "train counts")
        predictions = {"val": {}, "test": {}}
        for key, spec in record["arms"].items():
            path = folder / task / f"{key}.npz"
            require(atlas.sha(path) == spec["predictions"], "prediction hash")
            with np.load(path) as z:
                for s in predictions:
                    predictions[s][key] = z[s]
        pairs = [key.split("-") for key in record["contrasts"]]
        result["replay"][task] = {}
        for split, pred in predictions.items():
            data = rows[split]
            take, y = subset(data["labels"], pair)
            require(np.bincount(y).tolist() == record["counts"][split], "split counts")
            result["replay"][task][split] = replay(
                y, data["first"][take], data["held"][take], pred, metric, record, split, pairs)
            if split == "val" and pair is not None:
                checks = MATCH + (TIMING if d in ("tuev", "iiic") else [])
                result["stratified"][task] = stratified(
                    rows["train"]["cov"][train], data["cov"][take], y, pred, checks)
            if d == "chbmit" and "patient" in data:
                result["patients"].setdefault(task, {})[split] = patients(
                    y, pred, data["patient"][take], metric, pairs)
    checks = [row for task in result["replay"].values() for row in task.values()]
    result["checked"] = sum(row["checked"] for row in checks)
    result["max_abs"] = max(row["max_abs"] for row in checks)
    result["passed"] = result["max_abs"] <= 1e-9
    dest = folder / "sensitivity.json"
    require(not dest.exists(), "sensitivity output already exists")
    atlas.write_json(dest, result)
    print(d, result["checked"], result["max_abs"], result["passed"])
    require(result["passed"], "replay error exceeds 1e-9")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("index", type=int)
    args = parser.parse_args()
    verify(args.root, args.out, args.index)
