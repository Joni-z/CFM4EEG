"""Recover patient group codes only where archived rows are traceable.

Never export subject IDs, row digests, or the private row maps.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

import v6_atlas_features as vf
from cfc_cohort_data import read_groups, read_json, count_overlap


def chbmit(root):
    folder = vf.paths(root, "chbmit")[0]
    groups = read_groups(vf.check_manifest(folder, "chbmit"))
    archive = Path("data-content-audit.json")
    vf.require(vf.sha(archive) == "87dd0ecece3ef0d984b47791f3ace43aa54ae9b9858a72e1a976d49c7f19686d",
               "CHB-MIT archive")
    followup = Path("data-causal-recomputed.json")
    vf.require(vf.sha(followup) == "28932aa374de7e82c55b64d7322a558b743cd7440ed893e01ec24ccaaa789412",
               "CHB-MIT numeric sample check")
    report = {}
    for s, rec in read_json(archive).items():
        vf.require(rec["records"] == rec["label_records_equal"] == len(rec["mapping"])
                   and all("signal" in err for err in rec["errors"])
                   and read_json(followup)["signal_sample_summary"][s]["allclose"], "CHB-MIT record mapping")
        y = np.load(folder / f"{s}_labels.npy")
        code = np.full(len(y), -1, dtype=int)
        mask = np.zeros(len(y), dtype=bool)
        for row in rec["mapping"]:
            sub = row["recording"].split("/")[0]
            vf.require(sub in groups[s], "CHB-MIT subjects")
            a = row["old_start"]
            b = a + row["old_count"]
            vf.require(np.all(code[a:b] == -1), "Duplicate CHB-MIT mapping")
            code[a:b] = int(sub.replace("chb21", "chb01")[3:])
            mask[a:a + row["natural_count"]] = True
        vf.require(np.all(code >= 0) and np.all(y[~mask] == 1), "CHB-MIT coverage")
        if s != "train":
            vf.require(np.array_equal(mask, np.load(f"old-{s}-natural-grid-mask.npy")), "CHB-MIT mask")
        code = np.unique(code, return_inverse=True)[1].ravel()
        np.save(f"chbmit_{s}_subjects.npy", code)
        report[s] = dict(rows=len(y), patients=len(np.unique(code)), sha=vf.sha(f"chbmit_{s}_subjects.npy"))
    vf.write_json(Path("chbmit-groups.json"), report)


def rowkeys(x):
    return [hashlib.sha256(np.ascontiguousarray(v)).digest() for v in x]


def tuab(root):
    folder = root / "CFM4EEG-rebuild-20261021/data/processed/tuab"
    approved = read_json(folder / "ACCEPTED.json")
    vf.require(vf.sha(folder / "manifest.json") == approved["manifest_sha256"] ==
               "64883d51935fb8c8f7614189507b494f350729209d9483e25c783588043bf1c9", "TUAB")
    ids = read_groups(read_json(folder / "manifest.json"))
    legacy = vf.paths(root, "tuab")[0]
    old = read_groups(vf.check_manifest(legacy, "tuab"))
    report = dict(verified=approved["manifest_sha256"], overlap=count_overlap(ids), rebuilt={},
                  legacy={})
    lookup = {}
    ordered = sorted(set.union(*ids.values()))
    for s in vf.SPLITS:
        x, y, z = [folder / f"{s}_{name}" for name in ("signals.npy", "labels.npy", "provenance.jsonl")]
        for p in (x, y, z):
            vf.require(vf.sha(p) == approved["files"][p.name]["sha256"], p.name)
        labels = np.load(y)
        names = []
        with z.open() as file:
            for i, line in enumerate(file):
                row = json.loads(line)
                vf.require(i == row["row"] and labels[i] == row["label"], "provenance alignment")
                names.append(row["patient"])
        vf.require(set(names) == ids[s] and len(labels) == len(names), "patient alignment")
        values = np.load(x, mmap_mode="r")
        for key, name in zip(rowkeys(values), names, strict=True):
            if key in lookup and lookup[key] != name:
                lookup[key] = None
            else:
                lookup[key] = name
        report["rebuilt"][s] = dict(n=len(names), patients=len(set(names)))
        print("rebuilt", s, len(names), len(lookup))
        del values
    for s in ("val", "test", "train"):
        x = np.load(legacy / f"{s}_signals.npy", mmap_mode="r")
        keys = rowkeys(x)
        names = [lookup.get(k) for k in keys]
        report["legacy"][s] = dict(n=len(x), unmatched=sum(k not in lookup for k in keys),
                                    ambiguous=sum(k in lookup and lookup[k] is None for k in keys),
                                    patients=len(set(names) - {None}), recovered=False)
        if None not in names and set(names) == old[s]:
            values = np.array([ordered.index(name) for name in names], dtype=int)
            np.save(f"tuab_{s}_subjects.npy", values)
            report["legacy"][s].update(recovered=True, sha=vf.sha(f"tuab_{s}_subjects.npy"))
        print(s, report["legacy"][s])
        del x
    vf.write_json(Path("tuab-groups.json"), report)


if __name__ == "__main__":
    chbmit(Path(sys.argv[1]))
    tuab(Path(sys.argv[1]))
