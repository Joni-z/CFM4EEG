"""Verify the v6 inputs and transform Siena in a private scratch directory.

Usage: in the output directory, python cfc_cohort_data.py /scratch/$USER.
Keep all .npy and recording-level files private.
"""
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

import v6_atlas_features as vf

SIENA = "a5eee83d0bfc2591d8233d89d62a5eb28adc1667e303109643ab86cca784c921"


def read_json(path):
    return json.loads(path.read_text())


def count_overlap(groups):
    return {f"{a}/{b}": len(groups[a] & groups[b]) for a, b in combinations(groups, 2)}


def read_groups(manifest):
    return {s: set(map(str, manifest["splits"][s]["subjects"])) for s in vf.SPLITS}


def inventory(root):
    groups, report = {}, {}
    for d in vf.COHORTS:
        folder = vf.paths(root, d)[0]
        m = vf.check_manifest(folder, d)
        s = read_groups(m)
        groups[d] = s
        report[d] = dict(subject_counts=[len(v) for v in s.values()], overlap=count_overlap(s),
                         row_keys=sorted(f.name for f in folder.iterdir()
                                         if any(k in f.name for k in ["subject", "provenance", "patient"])))
        if d == "chbmit":
            s1 = {k: {v.replace("chb21", "chb01") for v in vs} for k, vs in s.items()}
            report[d].update(merged_overlap=count_overlap(s1),
                             merged_counts=[len(v) for v in s1.values()])
    report["tu_family"] = {
        f"{a}-{b}": {f"{i}/{j}": len(x & y)
                     for i, x in groups[a].items() for j, y in groups[b].items()}
        for a, b in combinations(("tuab", "tusz", "tuev"), 2)}
    vf.write_json(Path("inventory.json"), report)


def montage(root, folder):
    vf.require(vf.sha(folder / "manifest.json") == SIENA, "Siena manifest changed")
    manifest = read_json(folder / "manifest.json")
    a = manifest["protocol"]
    b = vf.check_manifest(vf.paths(root, "tusz")[0], "tusz")["protocol"]
    for key in ("sample_rate", "band", "window_sec", "stride_sec", "normalization"):
        vf.require(a[key] == b[key], "mismatched " + key)
    left, right = zip(*(ch.split("-") for ch in b["channels"]))
    vf.require(len(a["channels"]) == len(set(a["channels"])) == 19 and len(left) == 16,
               "Unexpected montage")
    return manifest, [a["channels"].index(x) for x in left], [a["channels"].index(x) for x in right]


def batches(raw, left, right, size=32):
    for j in range(0, len(raw), size):
        x = raw[j:j + size]
        yield x[:, left] - x[:, right]


def extract_siena(root):
    folder = root / "data/processed/siena"
    manifest, left, right = montage(root, folder)
    qc = read_json(vf.paths(root, "tusz")[1] / "qc.json")
    medians = np.array(qc["frequency"]["train_median"][:16]
                       + qc["cross_frequency"]["train_median"][:3], dtype="f4")
    report = dict(manifest_sha256=SIENA, left=left, right=right, splits={})
    groups = read_groups(manifest)
    vf.require(not any(count_overlap(groups).values()), "patient overlap")
    ys, ps, xs, recording_log = [], [], [], {}
    for s, ids in groups.items():
        paths = {k: folder / f"{s}_{k}.npy" for k in ("signals", "labels", "subject_ids", "recording_ids")}
        raw, y, p, r = [np.load(path, mmap_mode="r") for path in paths.values()]
        spec = manifest["splits"][s]
        n = spec["n_windows"]
        vf.require(raw.shape == (n, 19, 2000) and y.shape == p.shape == r.shape == (n,),
                   "Siena array shape")
        vf.require(set(p) == ids and np.bincount(y).tolist() ==
                   [spec["class_counts"][str(i)] for i in range(2)], "Siena manifest counts")
        for rec in np.unique(r):
            rows = np.where(r == rec)[0]
            vf.require(len(set(p[rows])) == 1 and np.all(np.diff(rows) == 1)
                       and rec not in recording_log, "Siena recording order")
            recording_log[str(rec)] = dict(n=len(rows), subject=str(p[rows[0]]),
                                            positives=np.flatnonzero(y[rows]).tolist())
        vf.write_json(Path("private_recordings.json"), recording_log)
        print(s, n, len(set(r)), "files", flush=True)
        meta = dict(n=n, positive=int(y.sum()), patients=len(ids), recordings=len(set(r)),
                    sha256={k: vf.sha(v) for k, v in paths.items()})
        x = np.empty((n, 16, 19), dtype="f4")
        i = 0
        for b in batches(raw, left, right):
            vf.require(np.isfinite(b).all(), "Non-finite raw signal")
            x[i:i + len(b)] = vf.extract(b, "tusz")
            i += len(b)
        vf.require(i == n, "Incomplete Siena split")
        meta["missing_by_feature"] = (~np.isfinite(x)).sum((0, 1)).tolist()
        x = np.where(np.isfinite(x), x, medians)
        xs.append(vf.summarize(x))
        ys.append(y)
        ps.append(p)
        report["splits"][s] = meta
        print(s, "extraction complete", flush=True)
    for key, a in [("X", np.concatenate(xs)), ("y", np.concatenate(ys)),
                   ("groups", np.unique(np.concatenate(ps), return_inverse=True)[1])]:
        path = Path("siena_" + key + ".npy")
        np.save(path, a)
        report["sha256_" + key] = vf.sha(path)
    vf.write_json(Path("siena.json"), report)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    inventory(root)
    extract_siena(root)
