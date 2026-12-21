"""Extract the CFC atlas for six cohorts and Siena. Raw arrays stay private.

    python cfc_atlas_data.py ROOT OUT COHORT [--limit N]

Signals, labels, manifests and patient maps are the ones bound by the v6 atlas
and the L2 structure study. One GPU handles one cohort at a time.
"""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_features as feature, v6_atlas_features as vf
else:
    import cfc_atlas_features as feature
    import v6_atlas_features as vf

SEED = 20261221
COHORTS = (*vf.COHORTS, "siena")
MONTAGE = "a5eee83d0bfc2591d8233d89d62a5eb28adc1667e303109643ab86cca784c921"
BATCH = {"tuev": 96, "isruc": 96}


def source():
    return {p.name: vf.sha(p) for p in (Path(__file__), Path(feature.__file__), Path(vf.__file__))}


def splits(dataset):
    return ("all",) if dataset == "siena" else vf.SPLITS


def signals(root, dataset, split):
    """Return a row reader and the row count, in the order of the accepted cache."""
    if dataset != "siena":
        data, _ = vf.paths(root, dataset)
        vf.check_manifest(data, dataset)
        x = np.load(data / f"{split}_signals.npy", mmap_mode="r")
        x = x.reshape(-1, *x.shape[-2:])
        vf.require(len(x) == vf.COHORTS[dataset][0][vf.SPLITS.index(split)], (dataset, split, x.shape))
        return (lambda a, b: np.asarray(x[a:b])), len(x)
    # Same referential-to-bipolar step and split order as cfc_cohort_data.py.
    folder = root / "data/processed/siena"
    vf.require(vf.sha(folder / "manifest.json") == MONTAGE, "Siena manifest changed")
    names = json.loads((folder / "manifest.json").read_text())["protocol"]["channels"]
    left, right = ([names.index(v) for v in side] for side in zip(*(c.split("-") for c in feature.TUH)))
    parts = [np.load(folder / f"{s}_signals.npy", mmap_mode="r") for s in vf.SPLITS]
    edges = np.cumsum([0, *map(len, parts)])

    def read(a, b):
        rows = [p[max(a - e, 0):b - e] for p, e in zip(parts, edges) if a < e + len(p) and b > e]
        raw = np.concatenate(rows)
        return raw[:, left] - raw[:, right]
    return read, int(edges[-1])


def extract(root, out, dataset, limit=None, safe=True):
    folder = out / dataset
    folder.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    columns = feature.names()
    for split in splits(dataset):
        done = folder / f"{split}.json"
        if done.exists():
            continue
        read, n = signals(root, dataset, split)
        total = n if limit is None else min(n, limit)
        arrays = {k: np.lib.format.open_memmap(folder / f"{split}_{k}.npy", mode="w+", dtype="f4",
                                                shape=(total, len(v))) for k, v in columns.items()}
        seed = SEED + 10 * COHORTS.index(dataset) + splits(dataset).index(split)
        size, begin = BATCH.get(dataset, 64), time.time()
        for a in range(0, total, size):
            b = min(a + size, total)
            for key, value in feature.extract(read(a, b), dataset, start=a, seed=seed, device=device,
                                              safe=safe).items():
                arrays[key][a:b] = value
            if a // size % 200 == 0:
                print(dataset, split, b, total, round(time.time() - begin), flush=True)
        record = dict(source=source(), safe=safe, dataset=dataset, split=split, n=total, seed=seed, device=device,
                      torch=torch.__version__, job=os.getenv("SLURM_JOB_ID"), seconds=time.time() - begin, files={})
        for key, value in arrays.items():
            value.flush()
            path = folder / f"{split}_{key}.npy"
            record["files"][key] = dict(sha256=vf.sha(path), missing=int((~np.isfinite(value)).sum()))
        vf.write_json(done, record)
        print(dataset, split, "done", round(record["seconds"]), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("dataset", choices=COHORTS)
    p.add_argument("--limit", type=int)
    p.add_argument("--circular", action="store_true", help="unsafe filtering of earlier work, for comparison")
    args = p.parse_args()
    extract(args.root, args.out, args.dataset, args.limit, not args.circular)
