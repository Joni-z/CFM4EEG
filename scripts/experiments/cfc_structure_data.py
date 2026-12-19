"""Six-cohort input binding and feature extraction. Raw arrays stay private."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import scipy
import sklearn

if __package__:
    from . import cfc_structure_features as feature, v6_atlas_features as vf
else:
    import cfc_structure_features as feature
    import v6_atlas_features as vf

NAMES = feature.NAMES + ("Hmissing",)
ORDER = tuple(vf.COHORTS)
STEP = 4000
SRC = Path(__file__).parent
SEED = 20261219


def digest():
    return {p.name: vf.sha(p) for p in
            (Path(__file__), Path(feature.__file__), Path(vf.__file__), SRC / "plan.md", SRC / "v6-atlas.json")}


def stamp():
    return dict(code=digest(), job=os.environ.get("SLURM_JOB_ID", "local"),
                array=os.environ.get("SLURM_ARRAY_JOB_ID"), index=os.environ.get("SLURM_ARRAY_TASK_ID"),
                numpy=np.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__)


def chunks():
    for d in ORDER:
        for s, n in zip(vf.SPLITS, vf.COHORTS[d][0]):
            for a in range(0, n, STEP):
                yield d, s, a, min(n, a + STEP)


def signals(data, split):
    x = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    return x.reshape(-1, *x.shape[-2:])


def reference(d):
    return json.loads((SRC / "v6-atlas.json").read_text())["datasets"][d]


def baseline(root, d, split):
    return root / "CFM4EEG-v6-atlas-20261215" / "results" / d / f"{split}_summaries.npy"


def inputs(root, out, d):
    data, _ = vf.paths(root, d)
    vf.check_manifest(data, d)
    result = dict(**stamp(), dataset=d, counts={}, overlap={}, files={})
    forms = {}
    folder = out / d
    folder.mkdir(parents=True, exist_ok=True)
    for s, spec in reference(d)["inputs"]["splits"].items():
        for name in (s+"_labels.npy", s+"_signals.npy"):
            sha = vf.sha(data / name)
            vf.require(sha == spec["source_sha256"][name], (name, sha))
            result["files"][name] = sha
        path = baseline(root, d, s)
        vf.require(vf.sha(path) == spec["summary_sha256"], str(path))
        result["files"][path.name] = spec["summary_sha256"]
        x = signals(data, s)
        y = np.load(data / f"{s}_labels.npy").reshape(-1)
        vf.require(len(x) == len(y) == spec["n"], s)
        vf.require(np.load(path, mmap_mode="r").shape == (len(x), 114), s)
        counts = {str(i): int(a) for i, a in enumerate(np.bincount(y))}
        vf.require(counts == spec["counts"], counts)
        hashes = np.array([hashlib.sha256(np.ascontiguousarray(row)).digest() for row in x], dtype="V32")
        forms[s], first, idx, size = np.unique(hashes, return_index=True, return_inverse=True, return_counts=True)
        idx = idx.ravel()
        np.savez(folder / f"{s}_groups.npz", first=first[idx], weights=1.0 / size[idx])
        result["counts"][s] = dict(n=len(y), distinct=len(first), counts=counts)
        print(d, s, result["counts"][s], flush=True)
    for s in ("val", "test"):
        seen = forms["train"] if s == "val" else np.union1d(forms["train"], forms["val"])
        keep = ~np.isin(forms[s], seen)
        first = np.load(folder / f"{s}_groups.npz")["first"]
        ids = np.unique(first, return_inverse=True)[1].ravel()
        # first occurrence order and sorted hash order differ. Use exact hashes.
        mask = np.load(data / f"{s}_signals.npy", mmap_mode="r")
        if keep.all():
            held = np.ones(len(ids), dtype=bool)
        else:
            hs = np.array([hashlib.sha256(np.ascontiguousarray(row)).digest()
                           for row in mask.reshape(-1, *mask.shape[-2:])], dtype="V32")
            held = ~np.isin(hs, seen)
        np.save(folder / f"{s}_held.npy", held)
        result["overlap"][s] = dict(distinct=int((~keep).sum()), rows=int((~held).sum()))
    vf.write_json(folder / 'input.json', result)


def shard(root, out, i):
    d, s, a, b = list(chunks())[i]
    data, _ = vf.paths(root, d)
    vf.check_manifest(data, d)
    x = signals(data, s)
    path = out / d / f"{s}_{a:07d}.npy"
    path.parent.mkdir(exist_ok=True, parents=True)
    vf.require(not path.exists(), path)
    vf.require(len(x) == vf.COHORTS[d][0][vf.SPLITS.index(s)], (s, x.shape))
    arr = np.empty((b-a, x.shape[1], len(NAMES)), dtype="f4")
    seed = SEED + ORDER.index(d)*10 + vf.SPLITS.index(s)
    for j in range(a, b, 16):
        block = x[j:min(j+16, b)]
        z = feature.extract(block, d, start=j, seed=seed)
        z["Hmissing"] = (~np.isfinite(z["H"])).astype(float)
        arr[j-a:j-a+16] = np.stack([z[key] for key in NAMES], axis=-1)
    with open(path, "xb") as fh:
        np.save(fh, arr)
    rec = dict(**stamp(), d=d, split=s, start=a, stop=b, seed=seed, sha=vf.sha(path))
    vf.write_json(path.with_suffix(".json"), rec)
    print(i, d, s, a, b, rec["sha"])


def prepare(out, d):
    folder = out / d
    meta = json.loads((folder / "input.json").read_text())
    vf.require(meta["code"] == digest(), "input release")
    result = dict(**stamp(), names=NAMES, dataset=d, medians=[], missing={}, shards={})
    for s, n in zip(vf.SPLITS, vf.COHORTS[d][0]):
        c = 6 if d == "isruc" else 16
        x = np.empty((n, c, len(NAMES)), dtype="f4")
        result["shards"][s] = []
        for a in range(0, n, STEP):
            p = folder / f"{s}_{a:07d}.npy"
            info = json.loads(p.with_suffix(".json").read_text())
            vf.require((info["d"], info["split"], info["start"], info["stop"], info["code"], info["sha"]) ==
                       (d, s, a, min(n, a+STEP), result["code"], vf.sha(p)), str(p))
            result["shards"][s].append([info["job"], info["sha"]])
            x[a:a+STEP] = np.load(p)
        missing = {}
        for k, key in enumerate(NAMES):
            v = x[:, :, k]
            finite = np.isfinite(v)
            if s == "train":
                vf.require(finite.any(), (d, key))
                result["medians"].append(float(np.median(v[finite])))
            missing[key] = int((~finite).sum())
            v[~finite] = result["medians"][k]
        result["missing"][s] = missing
        path = folder / f"{s}_X.npy"
        a = np.lib.format.open_memmap(path, mode="w+", dtype="f8", shape=(n, len(NAMES)*6))
        for j in range(0, n, 2048):
            a[j:j+2048] = vf.summarize(x[j:j+2048])
        vf.require(np.isfinite(a).all(), s)
        del a, x
        result[s] = vf.sha(path)
        print(d, s, n, missing)
    vf.write_json(folder / "summary.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("stage", choices=("inputs", "shard", "prepare"))
    p.add_argument("index", type=int)
    a = p.parse_args()
    if a.stage == "inputs":
        inputs(a.root, a.out, ORDER[a.index])
    elif a.stage == "shard":
        shard(a.root, a.out, a.index)
    else:
        prepare(a.out, ORDER[a.index])
