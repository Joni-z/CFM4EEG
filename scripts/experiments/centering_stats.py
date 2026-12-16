"""Paired validation readouts for L1. Only the aggregate report is publishable."""
import argparse
import json
import os
from pathlib import Path

import numpy as np
import scipy
from scipy.spatial import cKDTree
import sklearn
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

if __package__:
    from . import centering_features as cf, iiic_shape_stats as k1
    from .centering_inputs import PLAN, REFS, SPLITS, digest, folders, require, spec
else:
    import centering_features as cf
    import iiic_shape_stats as k1
    from centering_inputs import PLAN, REFS, SPLITS, digest, folders, require, spec


PAIRS = {
    "iiic": [("LPD-LRDA", (2,), 4), ("GPD-GRDA", (3,), 5),
             ("LPD-GPD", (2,), 3), ("LRDA-GRDA", (4,), 5)],
    "tuev": [("PD-SPSW", (1, 2), 0), ("PD-BCKG", (1, 2), 5), ("PD-ARTF", (1, 2), 4)],
}
ARMS = ("F", "F_mi", "local", "phase", "shuffle", "aac", "both", "local_mi", "phase_mi")
DELTAS = {"phase_local": (3, 2), "phase_shuffle": (3, 4), "phase_aac": (3, 5),
          "both_aac": (6, 5), "added_to_mi": (8, 7), "aac_local": (5, 2)}
K1_BASE = np.array([[.7567, .8357], [.9048, .9403], [.9457, .9606], [.8308, .8308]])
NBOOT = 2000


def gather(root, dataset, work):
    src, atlas = folders(root, dataset)
    meta = spec(dataset)
    bind = digest(work / "inputs-0/inputs.json")
    records, data, splits = [], {}, {}
    arrays = {s: [] for s in SPLITS}
    for i in range(sum(cf.PARTS)):
        folder = work / f"features-{i}"
        r = json.loads((folder / "receipt.json").read_text())
        name, a, b = cf.bounds(meta, i)
        require((r["split"], r["start"], r["end"]) == (name, a, b) and r["shard"] == i
                and r["dataset"] == dataset and r["inputs"] == bind and r["error"] < 1e-9
                and r["columns"] == list(cf.COLUMNS), "Inconsistent shard")
        f = folder / "features.npz"
        digest(f, r["sha256"])
        with np.load(f) as file:
            part = dict(file)
        require(all(len(x) == b - a for x in part.values()), "Shard size")
        arrays[name].append(part)
        records.append(r)
    for name in SPLITS:
        d = meta["splits"][name]
        values = arrays.pop(name)
        x = {k: np.concatenate([group[k] for group in values]) for k in values[0]}
        ypath = src / f"{name}_labels.npy"
        summary = atlas / f"{name}_summaries.npy"
        digest(ypath, d["source_sha256"][ypath.name])
        digest(summary, d["summary_sha256"])
        y = np.load(ypath)
        n = len(y)
        base = np.load(summary)
        require(base.shape == (n, 114) and np.isfinite(base).all(), "Atlas summary")
        require(x["lateral"].shape == (n, 16) and x["flat"].shape == (n, 16), "Lead counts")
        x.update(y=y, F=np.column_stack([base[:, :96], x["lateral"]]), mi=base[:, 96:102])
        details = dict(n=n, distinct=len(np.unique(x["wave"])), flat_leads=int(x["flat"].sum()),
                       flat_windows=int(x["flat"].any(1).sum()))
        for bank in ("fixed", "sinc"):
            u = x[bank]
            require(u.shape == (n, 16, len(cf.COLUMNS)) and not np.isinf(u).any(), "Features")
            details[bank] = dict(phase_undefined=int(np.isnan(u[..., 8]).sum()),
                                 dominated=int((u[..., 7] > .5).sum()),
                                 missing=np.isnan(u).sum((0, 1)).tolist())
        data[name] = x
        splits[name] = details
    common = np.intersect1d(data["train"]["wave"], data["val"]["wave"])
    data["val"]["seen"] = np.isin(data["val"]["wave"], common)
    return data, dict(shards=records, splits=splits, shared_waveforms=len(common),
                      seen_val_rows=int(data["val"]["seen"].sum()))


def pooled(train, val):
    """Use a single training median per lead-level descriptor before pooling."""
    median = np.nanmedian(train, axis=(0, 1))
    require(np.isfinite(median).all(), "Unobserved descriptor")
    result = []
    for x in (train, val):
        z = np.where(np.isfinite(x), x, median)
        q1, q2, q3 = np.quantile(z, [.25, .5, .75], axis=1)
        result.append(np.stack((z.mean(1), z.std(1), q2, q1, q3, z.max(1)), -1))
    return result


def designs(x, z):
    base = x["F"]
    mi = x["mi"]
    local = np.column_stack([base, z[:, :8].reshape(len(base), -1)])
    phase, shuffled, aac = (z[:, i] for i in (8, 9, 10))
    return [(base,), (base, mi), (local,), (local, phase), (local, shuffled),
            (local, aac), (local, aac, phase), (local, mi), (local, mi, phase)]


def train_pair(train, val, pos, neg, tr_design, va_design):
    it, iv = [np.flatnonzero(np.isin(x["y"], (*pos, neg))) for x in (train, val)]
    x = np.column_stack([v[it] for v in tr_design])
    v = np.column_stack([z[iv] for z in va_design])
    med = np.nanmedian(x, axis=0)
    require(np.isfinite(med).all(), "Missing training columns")
    for m in (x, v):
        r, c = np.where(np.isnan(m))
        m[r, c] = med[c]
    scaler = StandardScaler(copy=False)
    x = scaler.fit_transform(x)
    v = scaler.transform(v)
    clf = k1.fit(x, (train["y"][it] != neg).astype(int))
    scores = clf.decision_function(v)
    require(np.isfinite(scores).all(), "Invalid scores")
    return scores, dict(iterations=int(clf.n_iter_[0]), columns=x.shape[1], n=len(it))


def auc_draws(y, score, group, draws, wt):
    """One positive-negative win table per block pair. Handle ties and row weights."""
    n = draws.shape[1]
    order = np.argsort(score, kind="stable")
    neg = order[~y[order]]
    pos = order[y[order]]
    mass = np.zeros((len(neg) + 1, n))
    mass[np.arange(1, len(mass)), group[neg]] = wt[neg]
    mass = np.cumsum(mass, axis=0)
    lo, hi = [np.searchsorted(score[neg], score[pos], side=s) for s in ("left", "right")]
    wins = np.zeros((n, n))
    np.add.at(wins, group[pos], .5 * wt[pos, None] * (mass[lo] + mass[hi]))
    p = draws @ np.bincount(group[pos], weights=wt[pos], minlength=n)
    q = draws @ mass[-1]
    return cf.ratio(((draws @ wins) * draws).sum(1), p * q)


def summarize(scores):
    def interval(a):
        valid = a[1:][np.isfinite(a[1:])]
        return dict(point=float(a[0]), low=float(np.quantile(valid, .025)),
                    high=float(np.quantile(valid, .975)), valid=len(valid))
    return dict(auroc={key: interval(t) for key, t in zip(ARMS, scores)},
                delta={key: interval(scores[i] - scores[j]) for key, (i, j) in DELTAS.items()})


def weights(wave, equal):
    if not equal:
        return np.ones(len(wave))
    _, rev, counts = np.unique(wave, return_inverse=True, return_counts=True)
    return 1. / counts[rev.ravel()]


def assess(dataset, val, models, block, subset, equal, bootstrap):
    codes = np.arange(len(val["y"]))
    if dataset == "tuev":
        _, first, inv = np.unique(val["wave"], return_index=True, return_inverse=True)
        codes = first[inv.ravel()]
    groups, _, counts = k1.resampling(codes // block, NBOOT if bootstrap else 0)
    draws = np.vstack([np.ones(counts.shape[1]), counts])
    report = dict(blocks=counts.shape[1], pairs={})
    all_scores = []
    for name, _, neg in PAIRS[dataset]:
        ix, predictions = models[name]
        ok = subset[ix]
        idx = ix[ok]
        y = val["y"][idx] != neg
        w = weights(val["wave"][idx], equal)
        row = dict(positive=int(y.sum()), negative=int((~y).sum()), distinct=len(np.unique(val["wave"][idx])))
        report["pairs"][name] = row
        if not y.any() or y.all():
            continue
        point = np.array([roc_auc_score(y, a[ok], sample_weight=w) for a in predictions])
        if bootstrap:
            scores = np.stack([auc_draws(y, a[ok], groups[idx], draws, w) for a in predictions])
            require(np.allclose(scores[:, 0], point, atol=1e-9, rtol=0), "AUROC mismatch")
            row.update(summarize(scores))
        else:
            scores = point[:, None]
            row.update(auroc=dict(zip(ARMS, point.tolist())),
                       delta={k: float(point[i]-point[j]) for k, (i, j) in DELTAS.items()})
        all_scores.append(scores)
    if dataset == "iiic" and len(all_scores) == 4:
        for key, part in [("waveform", all_scores[:2]), ("spatial", all_scores[2:])]:
            scores = np.mean(part, axis=0)
            report[key] = summarize(scores) if bootstrap else dict(
                auroc=dict(zip(ARMS, scores[:, 0].tolist())),
                delta={k: float(scores[i, 0]-scores[j, 0]) for k, (i, j) in DELTAS.items()})
    return report


def matched_peaks(train, val):
    """Greedy in stored single-peak order, Euclidean nearest inside a rectangular caliper."""
    def logs(x):
        return np.log(np.maximum(x["profile"][:, :2], 1e-30))

    scale = logs(train).std(0)
    z = logs(val) / scale
    peaks = val["profile"][:, 2]
    phase = val["fixed"][:, :, 8]
    avg = cf.ratio(np.nansum(phase, axis=1), np.isfinite(phase).sum(1))
    result = {}
    for label in range(6):
        ok = (val["y"] == label) & np.isfinite(avg)
        single = np.flatnonzero(ok & (peaks == 1))
        multi = np.flatnonzero(ok & (peaks >= 2))
        tree = cKDTree(z[multi])
        used = set()
        pairs = []
        for s in single:
            choices = [multi[k] for k in tree.query_ball_point(z[s], .25, p=np.inf)
                       if multi[k] not in used]
            if choices:
                m = min(choices, key=lambda i: (((z[i] - z[s])**2).sum(), i))
                used.add(m)
                pairs.append((s, m))
        info = dict(single=len(single), multiple=len(multi), matched=len(pairs), sufficient=len(pairs) >= 30)
        if pairs:
            a, b = np.array(pairs).T
            info.update(mean_multi_minus_single=float((avg[b]-avg[a]).mean()),
                        maximum_distance=np.abs(z[b]-z[a]).max(0).tolist())
        result[str(label)] = info
    return result


def analyze(root, dataset, work, out):
    trainval, qc = gather(root, dataset, work)
    train, val = trainval["train"], trainval["val"]
    saved = dict(val_y=val["y"], wave=val["wave"], profile=val["profile"],
                 flat=val["flat"].any(1), seen=val["seen"])
    outdata = dict(inputs=json.loads((work / "inputs-0/inputs.json").read_text()), qc=qc,
                   job=os.getenv("SLURM_JOB_ID"), plan=PLAN, numpy=np.__version__, scipy=scipy.__version__,
                   sklearn=sklearn.__version__, matches=matched_peaks(train, val), banks={})
    checks = [("main", 368, np.ones(len(val["y"]), bool), True),
              ("block736", 736, np.ones(len(val["y"]), bool), True),
              ("no_flat", 368, ~saved["flat"], True),
              ("single", 368, saved["profile"][:, 2] == 1, False),
              ("multiple", 368, saved["profile"][:, 2] >= 2, False)]
    if saved["seen"].any():
        checks.append(("unseen", 368, ~saved["seen"], True))
    for bank in ("fixed", "sinc"):
        zt, zv = pooled(train[bank], val[bank])
        dtr, dva = designs(train, zt), designs(val, zv)
        models, details = {}, {}
        for j, (name, pos, neg) in enumerate(PAIRS[dataset]):
            iv = np.flatnonzero(np.isin(val["y"], (*pos, neg)))
            results = [train_pair(train, val, pos, neg, a, b) for a, b in zip(dtr, dva)]
            scores = np.stack([r[0] for r in results])
            models[name] = iv, scores
            details[name] = {key: r[1] for key, r in zip(ARMS, results)}
            saved[bank + "_" + name] = scores
            if dataset == "iiic":
                base = np.array([roc_auc_score(val["y"][iv] != neg, x) for x in scores[:2]])
                require(np.allclose(base, K1_BASE[j], atol=.000051, rtol=0),
                        f"K1 replay mismatch {name} {base}")
            print("fitted", dataset, bank, name, len(results), "arms")
        report = dict(fits=details)
        for key, block, mask, boot in checks:
            report[key] = assess(dataset, val, models, block, mask, dataset == "tuev", boot)
        if dataset == "tuev":
            report["annotation"] = assess(dataset, val, models, 368, checks[0][2], False, True)
        outdata["banks"][bank] = report
    np.savez(out / "private.npz", **saved)
    outdata["private_sha256"] = digest(out / "private.npz")
    (out / "report.json").write_text(json.dumps(outdata, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("dataset", choices=REFS)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    analyze(args.root, args.dataset, args.work, args.out)
