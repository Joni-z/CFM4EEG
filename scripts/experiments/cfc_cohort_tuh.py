"""Recover TUEV and TUSZ validation/test patient order from frozen raw inputs.

The previous preprocessing code appends a file's row block and inserts its
hash in the same loop. JSON preserves insertion order. Require the original
EDF checksums, every label, block sizes, unique basenames and patient sets.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import v6_atlas_features as vf
from cfc_cohort_patients import save


def events(path):
    rows = (line.strip().split(",") for line in path.read_text().splitlines())
    labels = [int(float(row[3])) - 1 for row in rows if len(row) >= 4]
    return np.array([i for i in labels if 0 <= i <= 5], dtype=int), 0


def seizures(path, edf):
    with edf.open("rb") as f:
        f.seek(236)
        n, width = int(f.read(8)), float(f.read(8))
    samples = round(n * width * 200)
    y = np.zeros(samples // 2000, dtype=int)
    a = np.arange(len(y)) * 2000
    for line in path.read_text().splitlines():
        row = line.strip().split(",")
        if len(row) >= 4 and row[3].strip().lower() in ("seiz", "seizure"):
            start, end = float(row[1]) * 200, float(row[2]) * 200
            y[np.minimum(a + 2000, end) > np.maximum(a, start)] = 1
    return y, samples % 2000


def recover(root, d, s):
    data = vf.paths(root, d)[0]
    m = vf.check_manifest(data, d)
    raw = root / "data/raw/tuh" / d / "edf"
    base = raw / ("eval" if s == "test" else {"tusz": "dev", "tuev": "train"}[d])
    spec = m["splits"][s]
    patients = sorted(spec["subjects"])
    expected = np.load(data / f"{s}_labels.npy")
    paths, subs = {}, {}
    for sid in patients:
        for edf in (base / sid).rglob("*.edf"):
            if edf.name not in m["raw_sha256"]:
                continue
            vf.require(edf.name not in paths, "duplicate accepted filename")
            paths[edf.name] = edf
            subs[edf.name] = sid
    print(d, s, len(paths), len(patients))
    vf.require(set(subs.values()) == set(patients), "subject mismatch")
    ids = np.full(len(expected), -1, dtype=int)
    sha = hashlib.sha256()
    start = tail = 0
    for name in m["raw_sha256"]:
        if name not in paths:
            continue
        edf = paths[name]
        annot = edf.with_suffix(".rec" if d == "tuev" else ".csv_bi")
        labels, rem = events(annot) if d == "tuev" else seizures(annot, edf)
        sha.update(bytes.fromhex(vf.sha(annot)))
        end = start + len(labels)
        vf.require(len(labels) and np.array_equal(labels, expected[start:end]),
                   (d, s, "label mismatch", start, end))
        ids[start:end] = patients.index(subs[name])
        start = end
        tail += rem
    vf.require(start == len(expected) and np.all(ids >= 0) and tail == spec["discarded_tail_samples"],
               (d, s, "count or tail mismatch", start, tail))
    print("All labels and tails verified", start, tail)
    for i, (name, edf) in enumerate(paths.items()):
        vf.require(vf.sha(edf) == m["raw_sha256"][name], (d, s, "EDF mismatch", i))
        if i % 200 == 0:
            print(i, "verified")
    save(d, s, ids, dict(source="Original accepted EDF SHA-256 insertion order and full annotation replay",
                         manifest_sha256=vf.COHORTS[d][1], annotation_list_sha256=sha.hexdigest(),
                         records_verified=len(paths), tail=tail))


if __name__ == "__main__":
    recover(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
