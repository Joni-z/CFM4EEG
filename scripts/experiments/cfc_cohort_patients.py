"""Private, per-row patient assignments for evaluation only."""
import re
import sys
from pathlib import Path

import numpy as np
import v6_atlas_features as vf
from cfc_cohort_data import read_json, read_groups


def save(dataset, split, ids, metadata):
    p = Path(f"{dataset}_{split}_patient.npy")
    np.save(p, ids)
    vf.write_json(p.with_suffix(".json"), dict(dataset=dataset, split=split, n=len(ids),
                  patients=len(np.unique(ids)), sha=vf.sha(p), sha256=vf.sha(p), **metadata))


def masks(root):
    legacy = read_groups(vf.check_manifest(vf.paths(root, "tuab")[0], "tuab"))
    fixed = root / "CFM4EEG-rebuild-20261021/data/processed/tuab/manifest.json"
    report = read_json(Path("tuab-groups.json"))
    vf.require(vf.sha(fixed) == report["verified"], "TUAB reference")
    ordered = sorted(set.union(*read_groups(read_json(fixed)).values()))
    shared = legacy["train"] & legacy["val"]
    vf.require(len(shared) == 3, "TUAB overlap")
    for s in ("val", "test"):
        p = Path(f"tuab_{s}_subjects.npy")
        vf.require(vf.sha(p) == report["legacy"][s]["sha"], "TUAB digest")
        ids = np.load(p)
        vf.require({ordered[k] for k in set(ids)} == legacy[s], "TUAB recovery")
        save("tuab", s, ids, dict(source="Exact row SHA-256 match to rebuild, all labels aligned",
                                  manifest_sha256=vf.COHORTS["tuab"][1], reference=vf.sha(fixed)))
        if s == "val":
            keep = ~np.isin(ids, [ordered.index(k) for k in shared])
            np.save("val_noleak.npy", keep)
            vf.write_json(Path("val_noleak.json"), dict(kept=int(keep.sum()),
                          excluded=int((~keep).sum()), patients_excluded=3,
                          sha256=vf.sha("val_noleak.npy")))


def isruc(root):
    log = Path("prep-isruc-363516.out")
    vf.require(vf.sha(log) == "1a123c6c431b536b5ae753432f9343cd184c6940bee7dfaf7d321871d97e3d3e",
               "original log digest")
    folder = vf.paths(root, "isruc")[0]
    m = vf.check_manifest(folder, "isruc")
    for split in vf.SPLITS:
        pattern = rf"sub\s+(\d+) \[{split}\] \((\d+), 20, 6, 6000\) dropped_tail=(\d+)"
        rows = sorted(tuple(map(int, a)) for a in re.findall(pattern, log.read_text()))
        spec = m["splits"][split]
        vf.require([i for i, _, _ in rows] == sorted(map(int, spec["subjects"])), "subject order")
        vf.require(sum(t for _, _, t in rows) == spec["discarded_tail_samples"], "discarded tail")
        n = np.array([n*20 for _, n, _ in rows])
        y = np.load(folder / f"{split}_labels.npy")
        vf.require(y.size == n.sum() == spec["n_epochs"] and y.shape == (n.sum()//20, 20),
                   "window count")
        vf.require(f"[{split}] ({len(y)}, 20, 6, 6000)" in log.read_text() and
                   "labels=" + str(np.bincount(y.ravel()).tolist()) in log.read_text(), "label counts")
        if split == "test":
            vf.require(n.tolist() == [980, 860, 860, 840, 860, 840, 900, 880, 820, 860], "v6 fixture")
        save("isruc", split, np.repeat(np.arange(len(n)), n), dict(
            source="Numeric subject order of archive preprocessing/isruc.py and original sequence log",
            source_sha256=vf.sha(log), manifest_sha256=vf.COHORTS["isruc"][1]))


if __name__ == "__main__":
    masks(Path(sys.argv[1]))
    isruc(Path(sys.argv[1]))
