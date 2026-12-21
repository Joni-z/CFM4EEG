"""Build patient-disjoint event cohorts and verify legacy cache provenance on Torch."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
from pathlib import Path
import re
import shutil
import stat
import sys
from zipfile import ZipFile

import numpy as np
from scipy.io import loadmat

from cfc_atlas_cohorts import (
    ALIASES, FS, SEED, TUH, bipolar_indices, dataset_counts, digest, native_flags,
    preprocess, qa, safe_path, save_json, select_windows, split_patients,
)

PARTS = ("train", "val", "test")
TUH_NAMES = ("tusz_type", "tuar", "tuep")
VEPISET_MD5 = "3b46ecbce87f07c438ea27be7c44b99d"
VEPISET_SIZE = 16_917_002_806
VEPISET_ELECTRODES = ("FP1", "FP2", "F3", "F4", "C3", "C4", "P3", "P4",
                      "O1", "O2", "F7", "F8", "T3", "T4", "T5", "T6", "FZ", "CZ", "PZ")
VEPISET_LABELS = ("non-ied", "generalized-ied", "frontal-ied",
                  "temporal-ied", "centro-parietal-ied", "occipital-ied")


@dataclass(frozen=True)
class CacheRecord:
    path: Path
    part: str
    labels: np.ndarray
    offset: int

    @property
    def patient(self):
        return self.path.stem.split("_")[0]

    @property
    def session(self):
        return self.path.stem.split("_")[1]


def complete_windows(samples, rate, width, stride):
    """Count full windows after the original integer-ratio polyphase resampling."""
    native = round(rate)
    size = samples if abs(rate - FS) < 1e-9 else (samples * FS + native - 1) // native
    return max(0, (size - width) // stride + 1)


def indexed_paths(roots, names):
    files = defaultdict(list)
    for root in roots:
        for path in root.rglob("*.edf"):
            if path.name in names:
                files[path.name].append(path)
    return files


def find_sources(manifest, roots, name):
    names = manifest["raw_sha256"]
    files = indexed_paths(roots, names)
    if len(files) != len(names):
        raise ValueError(f"patient mapping unavailable: {len(files)}/{len(names)} EDF basenames found")
    by_patient = {}
    for part in PARTS:
        for patient in manifest["splits"][part]["subjects"]:
            if by_patient.setdefault(patient, part) != part:
                raise ValueError("manifest patient overlap")
    result = []
    for filename, recorded_sha in names.items():
        patient = filename.split("_")[0]
        part = by_patient[patient]
        candidates = files[filename]
        if name == "tusz_type":
            official = manifest["protocol"]["split"][part]
            candidates = [p for p in candidates if official in p.parts and p.with_suffix(".csv").is_file()]
        elif name == "tuar":
            candidates = [p for p in candidates if p.with_suffix(".csv").is_file()]
        else:
            candidates = [p for p in candidates if p.parent.name == manifest["protocol"]["channel_std"]
                          and {"00_epilepsy", "01_no_epilepsy"}.intersection(p.parts)]
        # Probe hashes only to resolve ambiguous paths; development replays check content too.
        if len(candidates) != 1:
            candidates = [p for p in candidates if digest(p) == recorded_sha]
        if len(candidates) != 1:
            raise ValueError("an EDF lacks a unique eligible source path")
        result.append((candidates[0], part))
    return result


def tucache_labels(path, cfg, name, source):
    import mne

    raw = mne.io.read_raw_edf(path, preload=False, verbose="ERROR")
    width = round(cfg["window_sec"] * FS)
    stride = round(cfg.get("stride_sec", cfg["window_sec"]) * FS)
    count = complete_windows(raw.n_times, raw.info["sfreq"], width, stride)
    if name == "tusz_type":
        lookup = {label: i for i, label in enumerate(cfg["classes"])}
        intervals = source.read_csv_types(path.with_suffix(".csv"))
        types = source.window_types(count, width, stride, intervals, FS)
        values = [lookup[label] for label in types if label in lookup]
    elif name == "tuar":
        ann = source.find_csv(str(path))
        values = [label for start, stop, label in source.read_events(ann, cfg["label_map"])
                  if stop - start >= cfg["min_event_sec"]] if count else []
    else:
        values = [int("00_epilepsy" in path.parts)] * count
    return np.asarray(values, dtype=np.int64)


def bind_records(paths, expected, labels, splits, class_names, names_in_counts):
    """Bind manifest order to exact cached row labels and split/class counts."""
    by_part = defaultdict(list)
    offsets = Counter()
    for (path, part), values in zip(paths, expected, strict=True):
        start = offsets[part]
        end = start + len(values)
        if end == start or not np.array_equal(values, labels[part][start:end]):
            raise ValueError(f"{part}: label sequence mismatch at row {start}")
        by_part[part].append(CacheRecord(path, part, values, start))
        offsets[part] = end
    for part in PARTS:
        manifest = splits[part]
        if offsets[part] != len(labels[part]) or offsets[part] != manifest["n_windows"]:
            raise ValueError(f"{part}: row counts do not reproduce")
        patients = {rec.patient for rec in by_part[part]}
        if patients != set(manifest["subjects"]):
            raise ValueError(f"{part}: patient roster differs from manifest")
        actual = {class_names[i] if names_in_counts else str(i): int(n)
                  for i, n in Counter(labels[part].tolist()).items()}
        if actual != manifest["class_counts"]:
            raise ValueError(f"{part}: class counts do not reproduce")
    return [rec for part in PARTS for rec in by_part[part]]


def selected_rows(records, capped):
    keep = {i: np.arange(len(rec.labels)) for i, rec in enumerate(records)}
    if not capped:
        return keep
    by_patient = defaultdict(list)
    for i, rec in enumerate(records):
        keep[i] = evenly_spaced(keep[i], 60)
        by_patient[rec.patient].append(i)
    for ids in by_patient.values():
        ids.sort(key=lambda i: records[i].path.stem)
        edges = np.r_[0, np.cumsum([len(keep[i]) for i in ids])]
        positions = evenly_spaced(np.arange(edges[-1]), 300)
        for i, start, end in zip(ids, edges[:-1], edges[1:]):
            keep[i] = keep[i][positions[(positions >= start) & (positions < end)] - start]
    return keep


def evenly_spaced(indices, cap):
    return indices[select_windows(len(indices), cap)]


def replay_one(rec, cfg, name, source, cached, recorded_sha):
    if name == "tusz_type":
        _, values, types, sha, error = source.process_one(str(rec.path), cfg)
        valid = [i for i, label in enumerate(types) if label in cfg["classes"]]
        values = values[valid]
    elif name == "tuar":
        _, values, _, sha, _, error = source.process_one(str(rec.path), cfg)
    else:
        _, values, _, _, sha, error = source.process_one((str(rec.path), int(rec.labels[0])), cfg)
    if error or sha != recorded_sha:
        raise ValueError("native replay or manifest EDF digest failed")
    saved = cached[rec.offset:rec.offset + len(rec.labels)]
    if saved.shape != values.shape:
        raise ValueError("native replay has different window count or shape")
    delta = float(np.max(np.abs(saved - values)))
    if not np.allclose(saved, values, rtol=2e-6, atol=2e-6):
        raise ValueError(f"{rec.part}: waveform replay differs at row {rec.offset} (max {delta:g} normalized)")
    return len(saved), delta


def prepare_cache(name, folder, roots, source, slots):
    manifest = json.loads((folder / "manifest.json").read_text())
    cfg = manifest["protocol"]
    if cfg["sample_rate"] != FS or cfg["normalization"] != "div100" or tuple(cfg.get("channels", TUH)) != TUH:
        raise ValueError("incompatible legacy cache protocol")
    class_names = cfg.get("classes")
    if name == "tuar":
        class_names = sorted(cfg["label_map"], key=cfg["label_map"].get)
    if name == "tuep":
        class_names = ["no epilepsy", "epilepsy"]
    paths = find_sources(manifest, roots, name)
    current = {part: np.load(folder / f"{part}_labels.npy", allow_pickle=False) for part in PARTS}
    arrays = {part: np.load(folder / f"{part}_signals.npy", mmap_mode="r", allow_pickle=False)
              for part in PARTS}
    for part, rows in arrays.items():
        shape = (len(current[part]), len(TUH), round(FS * cfg["window_sec"]))
        if rows.shape != shape or rows.dtype != np.float32 or current[part].dtype != np.int64:
            raise ValueError(f"{part}: cache dtype or shape differs from expected protocol")
    with ThreadPoolExecutor(max_workers=slots) as pool:
        values = pool.map(lambda row: tucache_labels(row[0], cfg, name, source), paths)
        records = bind_records(paths, values, current, manifest["splits"], class_names, name == "tusz_type")
        print(f"{name}: labels and counts matched for {len(records)} recordings", flush=True)
        rng = np.random.default_rng(SEED)
        sample = [rec for part in PARTS[:2] for rec in rng.choice(
            [rec for rec in records if rec.part == part], size=12, replace=False)]
        result = list(pool.map(lambda rec: replay_one(rec, cfg, name, source, arrays[rec.part],
                                                     manifest["raw_sha256"][rec.path.name]), sample))
    proof = {"replayed_recordings_development": len(result),
             "replayed_windows_development": sum(count for count, _ in result),
             "replay_max_abs_difference_in_cache_units": max(err for _, err in result),
             "legacy_split_counts": {part: manifest["splits"][part]["class_counts"] for part in PARTS},
             "recordings_mapped": len(records)}
    print(f"{name}: waveform replay passed: {proof}", flush=True)
    keep = selected_rows(records, name == "tuep")
    entries = [(rec.patient, rec.session, rec.part == "test", rec.labels[keep[i]],
                (rec, keep[i])) for i, rec in enumerate(records) if len(keep[i])]

    def load(item, test):
        rec, rows = item
        return arrays[rec.part][rec.offset + rows] * np.float32(100), None

    info = metadata(name, class_names, round(cfg["window_sec"]), 60, cfg["band"][1])
    source_paths = [folder / name for name in ["manifest.json", *(
        f"{part}_{key}.npy" for part in PARTS for key in ("signals", "labels"))]]
    info.update({
        "source_url": "https://isip.piconepress.com/projects/nedc/html/tuh_eeg/",
        "version": cfg["version"], "licence": "TUH data use agreement (existing private cache)",
        "release_ica": "not documented",
        "release_processing": "Existing 0.3–75 Hz band-pass and 60 Hz notch on continuous recordings.",
        "units_conversion": "Float32 legacy values are microvolts divided by 100. Multiply by 100 once.",
        "split_rule": "Manifest train and val are development. Manifest test is held out.",
        "mapping_proof": proof,
        "drop_counts": {"even_spacing_caps": int(sum(len(rec.labels) for rec in records)
                                                - sum(len(entry[3]) for entry in entries))},
        "excluded_recording_reasons": dict(Counter(row["reason"] for row in manifest["excluded"])),
        "source_files": [{"file": path.name, "sha256": digest(path), "bytes": path.stat().st_size}
                         for path in source_paths],
    })
    info["filters"].update({"applied_by": "legacy preprocessing", "release_bandpass_hz": cfg["band"],
                            "resample": "legacy SciPy polyphase", "atlas_additional_filtering": False})
    return entries, load, info


def metadata(name, labels, seconds, line, upper):
    return {
        "dataset": name, "class_names": labels, "kind": "event", "line_hz": line,
        "format": "float32 [window, channel, sample], microvolts", "sample_rate_hz": FS,
        "window_seconds": seconds, "montage": "TUH bipolar", "channel_names": TUH,
        "legacy_electrode_map": ALIASES, "random_seed": SEED,
        "channel_flags": "0 normal, bit 0 flat, bit 1 possible clipping, 255 test (no QA)",
        "test_waveform_qa": False, "usable_upper_frequency_hz": upper,
        "frequency_ceiling_basis": "Documented release or acquisition low-pass, bounded by 90 Hz.",
        "original_acquisition_development": [], "drop_counts": {}, "excluded_recording_reasons": {},
        "filters": {"highpass_hz": 0.3, "notch_hz": line, "phase": "zero",
                    "resample": "Kaiser polyphase anti-alias", "applied_before_windowing": True,
                    "atlas_ica": False},
    }


def pack(root, name, entries, load, info):
    stage = root / "_work" / "events" / f"pack_{name}"
    output = root / name
    if output.exists():
        raise FileExistsError(output)
    stage.mkdir(mode=0o700)
    total = sum(len(values) for _, _, _, values, _ in entries)
    if total < 1:
        raise ValueError("zero eligible windows")
    signals = np.lib.format.open_memmap(
        stage / "signals.npy", mode="w+", dtype=np.float32,
        shape=(total, len(TUH), FS * info["window_seconds"]))
    flags = np.full(signals.shape[:2], 255, dtype=np.uint8)
    labels = np.empty(total, dtype=np.int64)
    patients = np.empty_like(labels)
    sessions = np.empty_like(labels)
    split = np.empty(total, dtype=np.uint8)
    by_patient, by_session = {}, {}
    offset = 0
    for patient, session, test, values, item in entries:
        end = offset + len(values)
        out = slice(offset, end)
        data, marks = load(item, test)
        if data.shape != signals[out].shape:
            raise ValueError("unexpected waveform dimensions")
        signals[out] = data
        labels[out], split[out] = values, test
        patients[out] = by_patient.setdefault(patient, len(by_patient))
        sessions[out] = by_session.setdefault((patient, session), len(by_session))
        if not test:
            if not np.isfinite(data).all():
                raise ValueError("non-finite development waveform")
            if marks is None:
                marks = np.array([flag_window(window) for window in data])
            flags[out] = marks
        offset = end
    signals.flush()
    for key, value in (("labels", labels), ("patient", patients), ("session", sessions),
                       ("split", split), ("channel_flags", flags)):
        np.save(stage / f"{key}.npy", value, allow_pickle=False)
    info.update({
        "counts": dataset_counts(labels, patients, split, info["class_names"]),
        "n_patients": len(by_patient), "n_sessions": len(by_session),
        "output_arrays": {path.name: {"sha256": digest(path), "bytes": path.stat().st_size}
                          for path in sorted(stage.glob("*.npy"))},
        "qa": qa(stage, signals, labels, flags, split, info),
    })
    save_json(stage / "meta.json", info)
    stage.rename(output)
    print(f"{name}: {total} windows from {len(by_patient)} patients", flush=True)


def flag_window(data):
    flat, clip = native_flags(data, [0], data.shape[-1])
    return flat[0].astype(np.uint8) | (clip[0].astype(np.uint8) << 1)


def unpack_vepiset(archive, extract):
    if archive.stat().st_size != VEPISET_SIZE or digest(archive, "md5") != VEPISET_MD5:
        raise ValueError("Figshare v2 archive differs from the release receipt")
    with ZipFile(archive) as bundle:
        members = []
        targets = set()
        for member in bundle.infolist():
            target = safe_path(extract, member.filename)
            mode = stat.S_IFMT(member.external_attr >> 16)
            if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError("unexpected special file in Figshare archive")
            if member.is_dir() or target.suffix.lower() not in {".mat", ".npy"}:
                continue
            if target in targets:
                raise ValueError("duplicate archive member")
            targets.add(target)
            members.append((member, target))
        if sum(member.file_size for member, _ in members) > 60_000_000_000:
            raise ValueError("unpacked Figshare files exceed the storage budget")
        extract.mkdir(mode=0o700, exist_ok=False)
        for member, target in members:
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member) as source, target.open("xb") as sink:
                shutil.copyfileobj(source, sink, 1 << 20)


def vepiset_epoch(path):
    match = re.fullmatch(r"([A-Za-z0-9]+)_(\d+)_(\d+)_500_{1,2}([0-5])\.npy", path.name)
    if match is None:
        raise ValueError("unrecognized vEpiSet epoch filename")
    patient, start, stop, raw_label = match.groups()
    label = int(raw_label)
    if path.parent.name.lower().replace("_", "-") != VEPISET_LABELS[label]:
        raise ValueError("vEpiSet folder and epoch label disagree")
    return patient, int(start), int(stop), int(label > 0)


def vepiset_bipolar_uv(data, pairs):
    first, second = pairs
    return (data[first].astype(np.float64) - data[second]) * 1e6


def prepare_vepiset(archive, extract, reuse_extract=False):
    if reuse_extract:
        if not extract.is_dir() or archive.stat().st_size != VEPISET_SIZE or digest(archive, "md5") != VEPISET_MD5:
            raise ValueError("verified vEpiSet archive and completed extraction are required for reuse")
    else:
        unpack_vepiset(archive, extract)
    mats = {path.stem: path for path in extract.rglob("*.mat")}
    if len(mats) != 84:
        raise ValueError(f"expected 84 vEpiSet patient files, found {len(mats)}")
    groups = dict.fromkeys(mats, 0)
    intervals = defaultdict(list)
    seen = set()
    final_stop = {}
    partial = []
    dropped = Counter()
    for path in sorted(extract.rglob("*.npy")):
        patient, start, stop, label = vepiset_epoch(path)
        if patient not in mats or (patient, start, stop) in seen:
            raise ValueError("epoch lacks a unique link to a continuous vEpiSet recording")
        seen.add((patient, start, stop))
        groups[patient] = max(groups[patient], label)
        final_stop[patient] = max(final_stop.get(patient, 0), stop)
        if start % 2000:
            raise ValueError("unexpected vEpiSet window grid")
        if 0 < stop - start < 2000:
            partial.append((patient, stop))
            continue
        if stop - start != 2000:
            raise ValueError("unexpected vEpiSet window bounds")
        intervals[patient].append((start, label, path))
    if any(stop != final_stop[patient] for patient, stop in partial):
        raise ValueError("vEpiSet contains short epochs outside the final recording fragments")
    dropped["released_partial_epoch_under_4_seconds"] = len(partial)
    if set(intervals) != set(mats):
        raise ValueError("vEpiSet patient lacks full released epochs")
    test_patients = split_patients("vepiset", groups)
    entries = []
    for patient, patient_epochs in sorted(intervals.items()):
        patient_epochs.sort()
        labels = np.asarray([label for _, label, _ in patient_epochs], dtype=np.int64)
        entries.append((patient, "1", patient in test_patients, labels,
                        (mats[patient], patient_epochs)))
    pairs = bipolar_indices(list(VEPISET_ELECTRODES))
    verify = {"development_epoch_comparisons": 0, "max_absolute_difference_uv": 0.0}

    def load(item, test):
        mat, epochs = item
        data = loadmat(mat, variable_names=["eeg_data"], verify_compressed_data_integrity=True)["eeg_data"]
        if data.ndim != 2 or data.shape[0] != 29 or data.dtype.kind not in "iuf":
            raise ValueError("unexpected vEpiSet MAT channel layout or data type")
        starts = [start for start, _, _ in epochs]
        if starts[-1] + 2000 > data.shape[-1]:
            raise ValueError("vEpiSet epoch extends beyond its continuous recording")
        if not test:
            for i in evenly_spaced(np.arange(len(epochs)), 4):
                start, _, path = epochs[i]
                released = np.load(path, allow_pickle=False)
                original = data[:, start:start + 2000]
                if released.shape != original.shape or not np.array_equal(
                        released, original.astype(released.dtype)):
                    raise ValueError("vEpiSet continuous and released development epoch values differ")
                verify["development_epoch_comparisons"] += 1
                difference = float(np.max(np.abs(released - original))) * 1e6
                verify["max_absolute_difference_uv"] = max(verify["max_absolute_difference_uv"], difference)
        bipolar = vepiset_bipolar_uv(data, pairs)
        filtered = preprocess(bipolar, rate=500, line=50)
        width = FS * 4
        starts_out = [start * FS // 500 for start in starts]
        values = np.stack([filtered[:, start:start + width] for start in starts_out])
        if test:
            return values, None
        flat, clip = native_flags(bipolar, starts, 2000)
        return values, flat.astype(np.uint8) | (clip.astype(np.uint8) << 1)

    info = metadata("vepiset", ["non-IED", "IED"], 4, 50, 70)
    info.update({
        "source_url": "https://doi.org/10.6084/m9.figshare.28069568.v2",
        "version": "2", "licence": "CC BY 4.0", "release_ica": "not documented",
        "release_processing": "The paper reports 0.1–70 Hz band-pass and a 50 Hz notch. "
                              "Release v2 revised atypical annotations and assigns IED by spatial type.",
        "units_conversion": "Form bipolar differences and multiply source values by 1e6 before filtering. "
                            "The source MAT payload lacks a unit field. The volt convention is inferred "
                            "from development sample magnitudes and the publication's microvolt scale.",
        "original_acquisition_development": [{"rate_hz": 500, "highpass_hz": 0.1, "lowpass_hz": 70,
                                               "notch_hz": 50, "reference": "not documented"}],
        "split_rule": "Strict linear 30th percentile of SHA-256 name:source patient ID, "
                      "stratified by whether the source patient had any released IED epoch.",
        "source_files": [{"file": archive.name, "sha256": digest(archive), "bytes": archive.stat().st_size}],
        "mapping_proof": verify,
        "drop_counts": dict(dropped),
    })
    return entries, load, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=(*TUH_NAMES, "vepiset"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--processed", type=Path, default=Path("/scratch/zz5070/data/processed"))
    parser.add_argument("--raw", type=Path, action="append")
    parser.add_argument("--legacy-code", type=Path)
    parser.add_argument("--slots", type=int, default=8)
    parser.add_argument("--reuse-extract", action="store_true")
    args = parser.parse_args()
    if args.name == "vepiset":
        sources = args.root / "_sources" / "events"
        values = prepare_vepiset(sources / "vepiset.zip", sources / "vepiset_release_v2", args.reuse_extract)
    else:
        if not args.raw or not args.legacy_code:
            parser.error("TUH conversion requires --raw and --legacy-code")
        sys.path.insert(0, str(args.legacy_code))
        from preprocessing import tuh_events, tuep, tusz_type

        module = {"tusz_type": tusz_type, "tuar": tuh_events, "tuep": tuep}[args.name]
        values = prepare_cache(args.name, args.processed / args.name, args.raw, module, args.slots)
    pack(args.root, args.name, *values)


if __name__ == "__main__":
    main()
