"""Verify Siena start times and reconstruct unambiguous event intervals.

In private scratch use ann/SHA256SUMS.txt, ann/PNxx.txt from each
PNxx/Seizures-list-PNxx.txt, and ann/edf/{basename}.dat containing only
bytes 168-255 of the corresponding EDF. All paths relative to
https://physionet.org/files/siena-scalp-eeg/1.0.0/.
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import v6_atlas_features as vf
from cfc_cohort_data import read_json

DIGEST = "855450dd7c7b1ea40c042a195eff8385994e6718b1c4c17951498ada78d5e568"


def times(text):
    clocks = re.findall(r"(\d{1,2})[.:](\d\d)[.:](\d\d)", text.replace(" ", ""))
    return [(int(h)*60 + int(m))*60 + int(s) for h, m, s in clocks]


def annotations(root):
    checksum = root / "SHA256SUMS.txt"
    vf.require(vf.sha(checksum) == DIGEST, "PhysioNet checksums")
    checks = {name: digest for digest, name in
              (line.split() for line in checksum.read_text().splitlines())}
    files = {Path(p).name for p in checks if p.endswith(".edf")}
    subjects = sorted({p.split("-")[0] for p in files})
    events, registrations, ambiguous = defaultdict(list), defaultdict(set), set()
    for subject in subjects:
        text = root / (subject + ".txt")
        vf.require(vf.sha(text) == checks[f"{subject}/Seizures-list-{subject}.txt"], "Annotation checksum")
        records = [f for f in files if f.startswith(subject + "-")]
        name = None
        for line in text.read_text(errors="replace").splitlines():
            s = line.strip().lower()
            if s.startswith("file name:"):
                name = s.split(":")[1].strip().split(".edf")[0].upper().replace("O", "0") + ".edf"
                if name in [subject + ".edf", subject + "-.edf"] and len(records) == 1:
                    name = records[0]
                vf.require(name in records, "Unresolved annotation filename")
            elif s.startswith("registration start time"):
                registrations[name].update(times(s))
            elif s.startswith(("seizure start time", "start time")):
                numbers = times(s)
                if len(numbers) != 1:
                    ambiguous.add(name)
                events[name].append([numbers[0]])
            elif s.startswith(("seizure end time", "end time")):
                numbers = times(s)
                if len(numbers) != 1:
                    ambiguous.add(name)
                events[name][-1].append(numbers[0])
    vf.require(len(files) == 41 and len(subjects) == 14 and sum(map(len, events.values())) == 47,
               "Siena inventory")
    return files, events, registrations, ambiguous


def adjudicate(root, cache):
    files, events, registrations, ambiguous = annotations(root)
    vf.require(set(cache) == files, "recording coverage")
    all_y, good_y, keep, summary = [], [], [], Counter()
    kept, bad = [], []
    for name, spec in cache.items():
        head = (root / "edf" / (name + ".dat")).read_bytes()
        vf.require(len(head) == 88, "partial header")
        start, = times(head[8:16].decode())
        duration = int(head[68:76]) * float(head[76:84])
        n = spec["n"]
        vf.require(n == int(duration // 10), "cached duration mismatch")
        old = np.zeros(n, dtype=int)
        old[spec["positives"]] = 1
        all_y.append(old)
        y = np.zeros(n, dtype=int)
        reason = None
        if name in ambiguous:
            reason = "alternative_times"
        elif not events[name]:
            reason = "unannotated"
        elif registrations[name] != {start}:
            reason = "registration_conflict"
        else:
            for t1, t2 in events[name]:
                lo, hi = (t1 - start) % 86400, (t2 - start) % 86400
                if not (0 <= lo < hi <= duration):
                    reason = "outside_recording"
                    break
                j = np.arange(n) * 10
                y[(j < hi) & (j + 10 > lo)] = 1
        if reason:
            summary[reason] += 1
            summary["excluded_positive_cached"] += int(old.sum())
            bad.append(name)
        else:
            summary["kept_intervals"] += len(events[name])
            summary["added_positive"] += int((y > old).sum())
            summary["removed_positive"] += int((y < old).sum())
            summary["records_with_changed_labels"] += int(np.any(y != old))
            kept.append(name)
        keep.append(np.full(n, reason is None))
        good_y.append(y)
    y, mask, original = map(np.concatenate, (good_y, keep, all_y))
    vf.require(np.array_equal(original, np.load("siena_y.npy")), "Recording order")
    np.savez("audited.npz", y=y, keep=mask)
    summary.update(dict(verified_texts=14, checked_headers=len(files), listed_intervals=47,
                        included=len(kept), excluded=len(bad), n=int(mask.sum()),
                        positive=int(y[mask].sum())))
    vf.write_json(Path("annotations.json"), dict(counts=summary, source_sha256=DIGEST,
                                                 output_sha256=vf.sha("audited.npz")))


if __name__ == "__main__":
    adjudicate(Path("ann"), read_json(Path("private_recordings.json")))
