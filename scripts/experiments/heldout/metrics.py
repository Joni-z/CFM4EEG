"""Paired patient inference, mirroring L14 for both three and six classes."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import logsumexp, softmax
from sklearn.metrics import cohen_kappa_score, roc_auc_score

from ..cross_dataset import ARMS, DRAWS, LEAST, LENGTH
from .folds import SEEDS, inverse, load_folds, require
from .score import save_json


def kappa(c):
    c = np.asarray(c, dtype=float)
    total = c.sum((-1, -2))
    observed = np.trace(c, axis1=-2, axis2=-1) / total
    expected = (c.sum(-1) * c.sum(-2)).sum(-1) / total**2
    require((expected < 1).all(), "undefined kappa")
    return (observed - expected) / (1 - expected)


def passed(pairs):
    return (all(pairs[k]["mean"] >= LEAST and min(pairs[k]["by_seed"]) > 0
                for k in ("real-off", "real-perm")) and pairs["real-perm"]["ci"][0] > 0)


def evaluate(y, group, scores, name, *, primary=True, zero=None):
    arms = tuple(scores)
    require(set(ARMS).issubset(arms) and set(arms) <= set(ARMS) | {"joint"}, "unexpected arms")
    group = inverse(group)
    n = int(group.max()) + 1
    classes = int(y.max()) + 1
    require(len(group) == len(y) and np.array_equal(np.unique(y), np.arange(classes)), "labels")
    weights = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=DRAWS).astype(float)
    runs, means, bootstrap = {}, {}, {}
    zero = np.zeros(len(y), bool) if zero is None else zero
    require(zero.shape == y.shape and zero.dtype == bool, "zero mask")
    for arm in arms:
        members = scores[arm]
        require(len(members) == 3, "missing paired seed")
        boot, arm_runs = [], []
        for seed in SEEDS:
            z = members[seed]
            require(z.shape == (len(y), classes) and np.isfinite(z).all(), "bad logits")
            pred = z.argmax(1)
            cm = np.zeros((n, classes, classes), float)
            np.add.at(cm, (group, y, pred), 1.)
            ordinary = cm.sum(0)
            point = float(kappa(ordinary))
            require(abs(point - cohen_kappa_score(y, pred)) < 1.e-11, "independent kappa")
            boot.append(kappa((weights @ cm.reshape(n, -1)).reshape(-1, classes, classes)))
            total = ordinary.sum(1)
            held = cm.sum(2)
            share = (held > 0).sum(0)
            within = (cm / held.clip(min=1)[:, :, None]).sum(0) * (total / share)[:, None]
            equal = (cm / cm.sum((1, 2), keepdims=True)).sum(0)
            recall = ordinary.diagonal() / total
            prob = softmax(z.astype(float), axis=1)
            summary = dict(kappa=point, equal_clusters=float(kappa(within)), equal_overall=float(kappa(equal)),
                           balanced_acc=float(recall.mean()), recall=recall.tolist(),
                           auroc=float(roc_auc_score(y, prob, multi_class="ovo", average="macro")))
            if name == "iiic":
                summary["nonzero_kappa"] = float(cohen_kappa_score(y[~zero], pred[~zero]))
            if arm == "off":
                summary.update(cross_entropy=float((logsumexp(z.astype(float), axis=1)
                                                    - z[np.arange(len(y)), y]).mean()),
                               mean_max_prob=float(prob.max(1).mean()))
            arm_runs.append(summary)
        means[arm] = {k: np.mean([r[k] for r in arm_runs], axis=0).tolist() for k in arm_runs[0]}
        runs[arm] = arm_runs
        bootstrap[arm] = np.array(boot)
    pairs = {}
    for b in arms:
        if b == "real":
            continue
        by_seed = [x["kappa"] - z["kappa"] for x, z in zip(runs["real"], runs[b])]
        ci = np.quantile((bootstrap["real"] - bootstrap[b]).mean(0), [.025, .975])
        pairs[f"real-{b}"] = dict(mean=float(np.mean(by_seed)), by_seed=by_seed, ci=ci.tolist(),
                                   equal_clusters=means["real"]["equal_clusters"] - means[b]["equal_clusters"],
                                   equal_overall=means["real"]["equal_overall"] - means[b]["equal_overall"])
    return dict(windows=len(y), clusters=n, unit="patient",
                counts=np.bincount(y).tolist(), zero=int(zero.sum()), runs=runs, mean=means, pairs=pairs,
                passed=passed(pairs) if primary else None)


def own(name, out):
    f, summary = load_folds(name, out)
    scores = [dict(np.load(out / f"oof-seed{s}.npz")) for s in SEEDS]
    pred = [dict(np.load(out / f"pred-seed{s}.npz")) for s in SEEDS]
    columns = {}
    for split in ("train", "val"):
        with np.load(out / f"columns-{split}.npz") as data:
            columns[split] = {k: data[k] for k in ("y", "unit", "zero")}
    results = {}
    for mode in ("oof", "seen", "strict", "reference"):
        within = mode in ("oof", "seen")
        rows = columns["val" if within else "train"]
        z = dict(off=[s["val" if within else "logits"] for s in scores])
        for arm in ("real", "perm"):
            z[arm] = [v[f"{mode}_{arm}"] for v in pred]
        require(all(np.array_equal(rows["y"], s["val_y" if within else "y"]) for s in scores),
                "scoring labels differ")
        results[mode] = evaluate(rows["y"], rows["unit"], z, name, primary=mode in ("oof", "strict"),
                                 zero=rows["zero"])
    require(len(np.unique(f["unit"])) == results["strict"]["clusters"], "lost groups")
    for k in ("score", "replay", "fit"):
        results[k] = [json.loads((out / f"{k}-seed{s}.json").read_text()) for s in SEEDS]
    results["split"] = summary
    save_json(out / "source.json", results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", choices=LENGTH)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    own(args.name, args.out)
