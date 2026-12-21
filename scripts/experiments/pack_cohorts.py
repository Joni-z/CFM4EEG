#!/usr/bin/env python3
"""Pack prepared cohorts as split row indexes over the original EEG arrays."""

import argparse
from functools import cache
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


COHORTS = ("hmc", "sleepedf", "cap", "vepiset")
SOURCE_FILES = ("signals.npy", "labels.npy", "patient.npy", "split.npy", "meta.json")


def validation_patients(cohort, patients, labels, n_classes):
    """Find the first hash-ranked 20% combination that covers both dev splits."""
    masks = {}
    for patient, label in zip(patients.tolist(), labels.tolist()):
        masks[patient] = masks.get(patient, 0) | (1 << label)
    ranked = sorted(masks, key=lambda patient: (
        hashlib.sha256(f"{cohort}:val:{patient}".encode()).digest(), patient))
    count = min(len(ranked) - 1, max(1, round(len(ranked) / 5)))
    all_classes = (1 << n_classes) - 1
    suffix = [0] * (len(ranked) + 1)
    for i in range(len(ranked) - 1, -1, -1):
        suffix[i] = suffix[i + 1] | masks[ranked[i]]

    @cache
    def choose(i, remaining, val_mask, train_mask):
        if (remaining < 0 or remaining > len(ranked) - i
                or (val_mask | suffix[i]) != all_classes
                or (train_mask | suffix[i]) != all_classes):
            return None
        if remaining == 0:
            return () if val_mask == all_classes else None
        patient = ranked[i]
        selected = choose(i + 1, remaining - 1, val_mask | masks[patient], train_mask)
        if selected is not None:
            return (patient, *selected)
        return choose(i + 1, remaining, val_mask, train_mask | masks[patient])

    selected = choose(0, count, 0, 0)
    choose.cache_clear()
    if selected is None:
        raise ValueError(f"{cohort}: no patient-disjoint 20% validation split covers all classes")
    return selected


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pack_cohort(source: Path, dest: Path):
    cohort = source.name
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"packed output already exists: {dest}")
    meta = json.loads((source / "meta.json").read_text())
    signals, labels, patients, source_split = (
        np.load(source / name, mmap_mode="r") for name in SOURCE_FILES[:4]
    )
    leads = meta["channel_names"]
    class_names = meta["class_names"]
    sfreq = meta["sample_rate_hz"]
    seconds = meta["window_seconds"]
    samples = int(sfreq * seconds)
    n_classes = len(class_names)
    n = len(signals)
    if (meta["dataset"] != cohort or sfreq != 200 or seconds <= 0 or not leads
            or len(set(leads)) != len(leads) or n_classes < 2
            or signals.shape != (n, len(leads), samples) or signals.dtype != np.float32):
        raise ValueError(f"{cohort}: unexpected signal layout or metadata")
    for name, array in zip(SOURCE_FILES, (signals, labels, patients, source_split)):
        if (source / name).stat().st_size != array.offset + array.nbytes:
            raise ValueError(f"{cohort}: incorrect payload length for {name}")
    if (any(a.shape != (n,) for a in (labels, patients, source_split))
            or labels.dtype.kind not in "iu" or patients.dtype.kind not in "iUSu"
            or not np.isin(source_split, (0, 1)).all()):
        raise ValueError(f"{cohort}: unexpected patient, label or split layout")

    dev = source_split == 0
    test = ~dev
    if np.intersect1d(patients[dev], patients[test]).size:
        raise ValueError(f"{cohort}: patient overlap between development and test")
    dev_labels = labels[dev]
    if not np.array_equal(np.unique(dev_labels), np.arange(n_classes)):
        raise ValueError(f"{cohort}: development class IDs disagree with metadata")
    val_patients = validation_patients(cohort, patients[dev], dev_labels, n_classes)
    val = np.isin(patients, val_patients)
    manifest = {
        "dataset": cohort,
        "protocol": {
            "sample_rate": sfreq, "window_sec": seconds, "window_samples": samples,
            "channels": leads, "class_names": class_names,
            "usable_upper_frequency_hz": meta["usable_upper_frequency_hz"],
            "normalization": "none", "units": "microvolts",
            "layout": "shared_signals_with_split_rows", "loader_signal_mode": "uv_div100",
        },
        "split_rule": (
            "Keep source split 1 as test. Rank split 0 patients by the hexadecimal SHA-256 "
            "of UTF-8 '<cohort>:val:<patient code>', with patient code breaking ties. "
            "Select the lexicographically earliest rank combination of "
            "max(1, min(n-1, round(n/5))) patients for validation subject to every class "
            "occurring in both development subsets. Preserve source row order."
        ),
        "source_sha256": {name: sha256(source / name) for name in SOURCE_FILES},
        "splits": {},
        "packed_sha256": {},
    }

    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{cohort}-", dir=dest.parent) as staging:
        stage = Path(staging) / cohort
        stage.mkdir(mode=0o700)
        for split, mask in (("train", dev & ~val), ("val", val), ("test", test)):
            rows = np.flatnonzero(mask).astype(np.int64)
            split_labels = labels[rows].astype(np.int64, copy=False)
            split_patients = patients[rows]
            counts = {str(c): int(np.count_nonzero(split_labels == c)) for c in range(n_classes)}
            if 0 in counts.values() or sum(counts.values()) != len(rows):
                raise ValueError(f"{cohort}: class coverage or label IDs invalid for {split}")
            manifest["splits"][split] = {
                "n_subjects": len(np.unique(split_patients)),
                "n_windows": len(rows),
                "class_counts": counts,
                "class_patient_counts": {
                    str(c): len(np.unique(split_patients[split_labels == c]))
                    for c in range(n_classes)
                },
            }
            signal_name = f"{split}_signals.npy"
            (stage / signal_name).symlink_to(os.path.relpath(source / "signals.npy", dest))
            manifest["packed_sha256"][signal_name] = manifest["source_sha256"]["signals.npy"]
            for name, array in ((f"{split}_rows.npy", rows), (f"{split}_labels.npy", split_labels)):
                np.save(stage / name, array)
                manifest["packed_sha256"][name] = sha256(stage / name)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        stage.rename(dest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("output_root", type=Path)
    parser.add_argument("--cohort", action="append", choices=COHORTS)
    args = parser.parse_args()
    for cohort in args.cohort or COHORTS:
        dest = args.output_root / cohort
        pack_cohort(args.source_root / cohort, dest)
        print(f"{cohort} packed: {sha256(dest / 'manifest.json')}", flush=True)


if __name__ == "__main__":
    main()
