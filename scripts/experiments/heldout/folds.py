"""Deterministic grouped splits and a process-local entry point to the unchanged trainer."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import yaml

CONFIG = {"iiic": "base/iiic.yaml", "tuev": "split/tuev-unsplit.yaml"}
BASE = Path(__file__).resolve().parents[3] / "configs/couplet"
SEEDS = (0, 1, 2)
FOLDS = range(4)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def config(dataset):
    return yaml.safe_load((BASE / CONFIG[dataset]).read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inverse(x):
    return np.unique(x, return_inverse=True)[1].reshape(-1)


def units(name, split, n, mapping=None):
    """Each cohort requires an independently verified window-to-patient table."""
    require(split in ("train", "val"), "closed split")
    require(mapping is not None, "missing verified patient table")
    counts = {"tuev": dict(train=232, val=58), "iiic": dict(train=862, val=545)}
    u = np.load(mapping / f"{split}_patient.npy", allow_pickle=False).reshape(-1)
    require(len(u) == n and len(np.unique(u)) == counts[name][split], "patient map")
    return inverse(u)


def link(group, keys, skip=None):
    """Connected components of the group--waveform graph, including transitive links."""
    g = inverse(group)
    p = np.arange(g.max() + 1)

    def root(i):
        while p[i] != i:
            p[i] = p[p[i]]
            i = p[i]
        return i

    seen = {}
    for j, (i, key) in enumerate(zip(g, keys, strict=True)):
        if skip is not None and skip[j]:
            continue
        a, b = root(i), root(seen.setdefault(key.tobytes(), i))
        if a != b:
            p[max(a, b)] = min(a, b)
    return inverse([root(i) for i in g])


def balance(y, group, component):
    """Pack large/rare components first. Minimize deviations of counts and class coverage."""
    g, u = inverse(component), inverse(group)
    c = np.zeros((g.max() + 1, 6), int)
    np.add.at(c, (g, y), 1)
    require(len(c) >= 4, "too few independent groups")
    presence = np.zeros_like(c)
    cu = np.unique(np.stack([g, u, y], axis=1), axis=0)
    np.add.at(presence, (cu[:, 0], cu[:, 2]), 1)
    sizes = np.bincount(g[np.unique(u, return_index=True)[1]], minlength=len(c))
    a = np.column_stack((c, presence, c.sum(1), sizes))
    a = a / np.maximum(a.sum(0), 1)
    rng = np.random.default_rng(20261231)
    best = None
    for _ in range(32):
        order = np.argsort(-np.linalg.norm(a, axis=1) * rng.uniform(.85, 1.15, len(a)))
        bins = np.zeros((4, a.shape[1]))
        f = np.zeros(len(a), np.int8)
        for i in order:
            j = int(np.argmin(bins @ a[i]))
            f[i] = j
            bins[j] += a[i]
        loss = ((bins - .25) ** 2).sum() + (bins[:, :6] == 0).sum()
        if best is None or loss < best[0]:
            best = (loss, f)
    return best[1][g]


def purge(wave, candidates, held):
    """Never drop a query. Remove its copies only from the rows used for fitting."""
    require(not np.intersect1d(candidates, held).size, "fit and held rows overlap")
    drop = np.isin(wave[candidates], wave[held])
    keep = candidates[~drop]
    require(len(keep) and len(held), "empty partition after purge")
    require(not np.intersect1d(wave[keep], wave[held]).size, "duplicate leak")
    return keep, candidates[drop]


def encoder_rows(f, fold):
    train = np.flatnonzero(f["outer"] != fold)
    query = np.flatnonzero(f["outer"] == fold)
    return purge(f.get("wave", f["component"]), train, query)


def split(y, u, key, *, zero=None):
    require(y.shape == u.shape == key.shape and y.ndim == 1, "window alignment")
    require(np.array_equal(np.unique(y), np.arange(6)), "expected six classes")
    cc = link(u, key, skip=zero)
    outer = balance(y, u, cc)
    inner = np.full(len(y), -1, np.int8)
    counts = []
    for i in FOLDS:
        rows = outer == i
        inner[rows] = balance(y[rows], u[rows], cc[rows])
        counts.append(dict(rows=int(rows.sum()), groups=len(np.unique(u[rows])),
                           components=len(np.unique(cc[rows])),
                           counts=np.bincount(y[rows], minlength=6).tolist(),
                           class_groups=[len(np.unique(u[rows & (y == k)])) for k in range(6)]))
    require(np.array_equal(np.unique(4 * outer + inner), np.arange(16)), "empty fold")
    for g in (u, cc):
        _, ids, inv = np.unique(g, return_index=True, return_inverse=True)
        tag = outer * 4 + inner
        require(np.array_equal(tag[ids][inv.reshape(-1)], tag), "overlapping fold")
    summary = dict(folds=counts, groups=len(np.unique(u)), components=len(np.unique(cc)),
                   unique_waves=len(np.unique(key)), rows=len(y), overlap=0)
    arrays = dict(outer=outer, inner=inner, y=y, unit=u, component=cc)
    if zero is not None:
        arrays["wave"] = inverse(key)
        arrays["zero"] = zero
        summary["zero"] = int(zero.sum())
    active = np.ones(len(y), bool) if zero is None else ~zero
    _, indices, inv = np.unique(key[active], return_index=True, return_inverse=True)
    require(np.array_equal(tag[active][indices][inv.reshape(-1)], tag[active]), "waveform split")
    summary.update(linked_groups=len(np.unique(cc)),
                   largest_linked_rows=int(np.bincount(cc).max()),
                   largest_linked_units=max(len(np.unique(u[cc == j])) for j in np.unique(cc)))
    for i, stats in enumerate(counts):
        train, cut = encoder_rows(arrays, i)
        stats.update(removed=len(cut), removed_counts=np.bincount(y[cut], minlength=6).tolist(),
                     kept_counts=np.bincount(y[train], minlength=6).tolist())
    return arrays, summary


def prepare(dataset, out, mapping):
    from paclock_bench.data.datasets import WindowDataset
    from paclock_bench.paths import expand

    root = Path(expand(config(dataset)["data_root"]))
    data = WindowDataset(root, "train", preload=False)
    y = data.labels.reshape(-1).astype(np.int64)
    group = units(dataset, "train", len(y), mapping)
    raw = data.signals
    keys = np.empty(len(y), dtype="V32")
    zero = np.zeros(len(y), dtype=bool) if dataset == "iiic" else None
    for i in range(0, len(y), 256):
        idx = slice(i, i + 256)
        rows = raw[idx] if data.rows is None else raw[data.rows[idx]]
        if zero is not None:
            zero[idx] = ~np.any(rows, axis=(1, 2))
        keys[idx] = [hashlib.sha256(np.ascontiguousarray(row)).digest() for row in rows]
    arrays, summary = split(y, group, keys, zero=zero)
    summary["mapping_sha256"] = digest(mapping / "train_patient.npy")
    out.mkdir(parents=True, exist_ok=True)
    path = out / "folds.npz"
    with path.open("xb") as file:
        np.savez(file, **arrays)
    with (out / "removed.npz").open("xb") as file:
        np.savez(file, **{f"fold{i}": encoder_rows(arrays, i)[1] for i in FOLDS})
    summary.update(dataset=dataset, sha256=digest(path), manifest=digest(root / "manifest.json"),
                   removed_sha256=digest(out / "removed.npz"),
                   labels=digest(root / "train_labels.npy"), waves=hashlib.sha256(keys).hexdigest())
    for fold in FOLDS:
        cfg = fold_config(dataset, fold, summary["sha256"])
        with (out / f"fold{fold}.yaml").open("x") as file:
            yaml.safe_dump(cfg, file)
    with (out / "summary.json").open("x") as file:
        json.dump(summary, file, indent=2)
    print(json.dumps(summary), flush=True)


def fold_config(dataset, fold, fingerprint):
    cfg = config(dataset)
    cfg.update(name=f"heldout-{dataset}-fold{fold}", patience=7,
               heldout=dict(fold=fold, sha256=fingerprint))
    return cfg


def load_folds(dataset, out):
    audit = json.loads((out / "summary.json").read_text())
    require(audit["dataset"] == dataset and audit["sha256"] == digest(out / "folds.npz"), "fold binding")
    with np.load(out / "folds.npz", allow_pickle=False) as f:
        return dict(f), audit


def restricted_loader(cfg, train, val, closed, info, tables):
    from torch.utils.data import DataLoader, Subset

    f, audit = tables
    spec = cfg["heldout"]
    require(closed is None and cfg["evaluate_test"] is False, "closed evaluation required")
    require(audit["manifest"] == info["input_contract"]["manifest_sha256"], "wrong manifest")
    require(audit["sha256"] == spec["sha256"] and spec["fold"] in FOLDS, "wrong fold")
    require(np.array_equal(train.dataset.labels.reshape(-1), f["y"]), "labels out of order")
    take, dropped = encoder_rows(f, spec["fold"])
    require(len(dropped) == audit["folds"][spec["fold"]].get("removed", 0), "purge mismatch")
    require(0 < len(take) < len(f["y"]), "invalid partition")
    sub = Subset(train.dataset, take.tolist())
    loader = DataLoader(sub, batch_size=train.batch_size, shuffle=True, drop_last=train.drop_last,
                        pin_memory=train.pin_memory, num_workers=train.num_workers,
                        persistent_workers=train.persistent_workers)
    info["class_counts"]["train"] = np.bincount(f["y"][take], minlength=6).tolist()
    info["n_samples"]["train"] = len(sub)
    return loader, val, None, info


def train_fold(name, out, fold, seed, smoke):
    from paclock_bench.training import train
    tables = load_folds(name, out)
    path = out / f"fold{fold}.yaml"
    default = fold_config(name, fold, tables[1]["sha256"])
    require(yaml.safe_load(path.read_text()) == default and not default["evaluate_test"], "recipe mismatch")
    original, argv = train.build_dataloaders, sys.argv

    def loader(cfg, *, include_test):
        require(not include_test and cfg == dict(default, seed=seed), "unexpected trainer configuration")
        return restricted_loader(cfg, *original(cfg, include_test=False), tables)

    try:
        train.build_dataloaders = loader
        sys.argv = [argv[0], "--config", str(path), "--out", str(out / ("smoke" if smoke else "runs")),
                    "--seed", str(seed), "--smoke-steps", str(smoke)]
        train.main()
    finally:
        train.build_dataloaders, sys.argv = original, argv


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("prepare", "train"))
    ap.add_argument("name", choices=CONFIG)
    ap.add_argument("out", type=Path)
    ap.add_argument("--mapping", type=Path)
    ap.add_argument("--fold", type=int, choices=FOLDS)
    ap.add_argument("--seed", type=int, choices=SEEDS)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()
    if args.stage == "prepare":
        prepare(args.name, args.out, args.mapping)
    else:
        require(args.fold is not None and args.seed is not None, "need fold and seed")
        train_fold(args.name, args.out, args.fold, args.seed, args.smoke)
