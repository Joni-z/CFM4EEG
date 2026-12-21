"""E9: what the couplings look like without a fitted classifier.

    python cfc_atlas_geometry.py ROOT OUT COHORT

shares     class and patient shares of each column's rank variance on validation
halves     agreement of first-half and second-half means within patient and class
neighbors  class-weighted 50-nearest-neighbor readout across patients, by cosine
clusters   k-means fitted on training rows, compared with labels and patients

neighbors and clusters see only what a ridge fit on baseline M cannot explain.
Every number is computed for the measured pairing and for its permutation.
"""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import rankdata, spearmanr
from sklearn.metrics import adjusted_mutual_info_score

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

af, vf, MAIN = probe.af, probe.vf, probe.MAIN
NEIGHBORS, CLUSTERS, RESTARTS, RIDGE = 50, 16, 10, 1e-2


def shares(x, patient, y):
    """Additive class + patient model of ranked columns; classes weigh the same."""
    _, g = np.unique(patient, return_inverse=True)
    _, y = np.unique(y, return_inverse=True)
    g, y = g.ravel(), y.ravel()
    w = 1 / np.bincount(y)[y]
    w = w / w.sum()
    r = np.apply_along_axis(rankdata, 0, x)
    r = r - w @ r
    total = w @ r ** 2
    r = r / np.sqrt(np.where(total > 0, total, 1))

    def within(v):
        mass = np.bincount(g, weights=w)
        mean = np.stack([np.bincount(g, weights=w * c) for c in v.T], 1) / mass[:, None]
        return v - mean[g]

    onehot = np.eye(y.max() + 1)[y]
    by_class = sum((w[y == j] @ r[y == j]) ** 2 / w[y == j].sum() for j in range(y.max() + 1))
    inner = within(r)
    by_patient = 1 - w @ inner ** 2
    basis, size, _ = np.linalg.svd(np.sqrt(w)[:, None] * within(onehot), full_matrices=False)
    basis = basis[:, size > 1e-8 * max(size.max(), 1e-300)] if size.max() > 1e-10 else basis[:, :0]
    unique_class = ((basis.T @ (np.sqrt(w)[:, None] * inner)) ** 2).sum(0)
    return dict(cls=by_class, patient=by_patient, cls_unique=unique_class,
                patient_unique=by_patient + unique_class - by_class)


def halves(x, patient, y, least=20):
    """Spearman agreement of half means over patient-class cells, class means removed."""
    first, second, label = [], [], []
    for p in np.unique(patient):
        for j in np.unique(y):
            rows = np.flatnonzero((patient == p) & (y == j))
            if len(rows) >= least:
                a, b = np.array_split(rows, 2)
                first.append(x[a].mean(0)), second.append(x[b].mean(0)), label.append(j)
    if len(label) < 8:
        return None, len(label)
    first, second, label = np.array(first), np.array(second), np.array(label)
    for j in np.unique(label):
        first[label == j] -= first[label == j].mean(0)
        second[label == j] -= second[label == j].mean(0)
    return np.array([spearmanr(a, b)[0] for a, b in zip(first.T, second.T)]), len(label)


def residual(base, target):
    """Remove a ridge prediction from M, then scale by the training residual."""
    x = {s: torch.cat([v, v.new_ones(len(v), 1)], 1) for s, v in base.items()}
    gram = x["train"].T @ x["train"]
    gram.diagonal()[:-1] += RIDGE * len(x["train"])
    beta = torch.linalg.solve(gram, x["train"].T @ target["train"])
    out = {s: target[s] - x[s] @ beta for s in x}
    explained = 1 - out["train"].square().sum(0) / target["train"].square().sum(0).clamp_min(1e-12)
    scale = out["train"].std(0).clamp_min(1e-9)
    return {s: (v / scale).float() for s, v in out.items()}, explained


def unit(x):
    """Rows by direction. Windows with missing leads are imputed to one point near the
    origin, which would be the nearest neighbor of almost everything by distance."""
    return x / x.norm(dim=1, keepdim=True).clamp_min(1e-9)


def neighbors(train, y, x, k, m=NEIGHBORS):
    """Log class shares among the nearest training rows, each class weighted equally."""
    weight = (1 / torch.bincount(y, minlength=k).float())[y] * len(y) / k
    norm, out = train.square().sum(1), []
    for part in x.split(2048):
        near = (norm - 2 * part @ train.T).topk(m, 1, largest=False).indices
        votes = part.new_zeros(len(part), k).scatter_add_(1, y[near], weight[near])
        out.append(torch.log((votes + 1) / (votes.sum(1, keepdim=True) + k)))
    return torch.cat(out).cpu().numpy()


def kmeans(train, x, seed, k=CLUSTERS, steps=50):
    pick = torch.Generator().manual_seed(seed)
    center = train[torch.randperm(len(train), generator=pick)[:k].to(train.device)]
    for _ in range(steps):
        own = torch.cat([torch.cdist(p, center).argmin(1) for p in train.split(65536)])
        size = torch.bincount(own, minlength=k)
        total = torch.zeros_like(center).index_add_(0, own, train)
        center = torch.where(size[:, None] > 0, total / size.clamp_min(1)[:, None], center)
    return torch.cat([torch.cdist(p, center).argmin(1) for p in x.split(65536)]).cpu().numpy()


def main(root, out, dataset, device="cuda"):
    begin = time.time()
    cohort = probe.Cohort(root, out, dataset, device=device)
    splits = rep.load(root, out, dataset)
    val, k = splits["val"], cohort.k
    result = dict(dataset=dataset, job=os.getenv("SLURM_JOB_ID"),
                  recipe=dict(metric="cosine", neighbors=NEIGHBORS, clusters=CLUSTERS, restarts=RESTARTS, ridge=RIDGE),
                  source={**probe.source(), Path(rep.__file__).name: vf.sha(rep.__file__),
                          Path(__file__).name: vf.sha(__file__)})

    table = {}
    names = [c.split("|") for c in af.names()["local_real"]]
    for a in ("real", "perm"):
        raw = np.load(out / dataset / f"val_local_{a}.npy", mmap_mode="r")
        for t in af.TYPES:
            part = "abs" if t in af.COMPLEX else "signed"
            table[t, a] = [i for i, c in enumerate(names)
                           if c[0] == t and c[2] == part and c[3] == "mean" and c[1] in probe.named(t)], raw
    spectrum = np.load(cohort.path("val", "spectrum"), mmap_mode="r")
    table["spectrum", "real"] = list(range(16)), spectrum
    result["columns"] = {}
    for (t, a), (cols, raw) in table.items():
        x = np.array(raw[:, cols], dtype=float)[val.keep]
        x = np.where(np.isfinite(x), x, np.nanmedian(x, 0))
        agree, cells = halves(x, val.g, val.y)
        result["columns"][f"{t}|{a}"] = dict(
            names=[names[i][1] for i in cols] if t != "spectrum" else cols, cells=cells,
            halves=None if agree is None else agree.tolist(),
            **{key: v.tolist() for key, v in shares(x, val.g, val.y).items()})
    print(dataset, "columns", round(time.time() - begin), flush=True)

    y = torch.as_tensor(cohort.labels("train"), device=device)
    base = {s: cohort.matrix(probe.M, s) for s in cohort.y}
    losses, scores, explained, groups = {}, {}, {}, {}
    arms = {"M": None, **{f"{t}|{a}": [probe.strength(v, a) for v in (MAIN if t == "four" else (t,))]
                          for t in (*MAIN, "four") for a in ("real", "perm")}}
    for name, blocks in arms.items():
        if blocks is None:
            x = {s: v.float() for s, v in base.items()}
        else:
            x, share = residual(base, {s: cohort.matrix(blocks, s) for s in cohort.y})
            explained[name] = float(share.median())
        x = {s: unit(v) for s, v in x.items()}
        z = {s: neighbors(x["train"], y, x[s][torch.as_tensor(v.keep, device=device)], k).astype(float)
             for s, v in splits.items()}
        losses[name] = rep.calibrated_losses(z, splits)
        scores[name] = {s: dict(metric=rep.metric(dataset, v.y, z[s])[0],
                                bits=float((v.table(losses[name][s]).sum(0) / v.point).mean()))
                        for s, v in splits.items()}
        if name.startswith("four"):
            own = [kmeans(x["train"], x["val"][torch.as_tensor(val.keep, device=device)], r) for r in range(RESTARTS)]
            groups[name.split("|")[1]] = dict(label=[float(adjusted_mutual_info_score(val.y, c)) for c in own],
                                              patient=[float(adjusted_mutual_info_score(val.g, c)) for c in own])
        print(dataset, name, round(time.time() - begin), scores[name], flush=True)
    chance = {s: np.full(len(v.y), np.log2(k)) for s, v in splits.items()}
    result["explained_by_M"], result["clusters"] = explained, groups
    result["neighbors"] = dict(scores=scores, relations={
        t: dict(total={s: v.gain(chance[s] - losses[f"{t}|real"][s]) for s, v in splits.items()},
                specific={s: v.gain(losses[f"{t}|perm"][s] - losses[f"{t}|real"][s]) for s, v in splits.items()})
        for t in (*MAIN, "four")})
    vf.write_json(out / dataset / "geometry.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("dataset", choices=tuple(vf.COHORTS))
    a = p.parse_args()
    main(a.root, a.out, a.dataset)
