"""Build private sleep and wearable seizure cohorts on a Torch CPU node."""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
from tempfile import TemporaryDirectory
from typing import Iterator
from urllib.parse import quote
from zipfile import ZipFile

import numpy as np

if not __package__:
    # Isolated Python does not add the trusted script directory to sys.path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import cfc_atlas_cohorts as common
else:
    from . import cfc_atlas_cohorts as common


DOD_URL = "https://zenodo.org/records/15900394"
DOD_SCORERS = "1e4c142d84634b60898845243b01b81d7eb4acec"
DOD_SCORER_URL = "https://github.com/Dreem-Organization/dreem-learning-evaluation"
DOD_ARCHIVES = {"dodh": "healthy", "dodo": "apnoea"}
DOD_CHANNELS = ("C3-M2", "F3-F4", "F3-M2", "F4-O2", "F3-O1")
DOD_COUNTS = {"dodh": 25, "dodo": 55}
DOD_EXTRA = "5d8e93a5-d26a-436d-bc2c-e9527dc92cbf"
DOD_SCAN_LIMIT = 2_500_000_000
DOD_CEILING_HZ = 35
DOD_CEILING_BASIS = "The development DOD-O spectrum rolls off sharply around 35 Hz. The healthy subset " \
                    "retains higher frequencies; 35 Hz is the shared ceiling."

CAP_URL = "https://physionet.org/content/capslpdb/1.0.0/"
CAP_CHANNELS = ("F4-C4", "C4-P4", "P4-O2")
CAP_CLASSES = ("A1", "A2", "A3")
CAP_LIMIT = 200
SEIZE_URL = "https://openneuro.org/datasets/ds005873/versions/1.1.0"
SEIZE_REVISION = "a2a11bc55475783adeeb5bd2950782ac062a75aa"
SEIZE_BINARY = "https://s3.amazonaws.com/openneuro.org/ds005873/"
SEIZE_CHANNELS = ("BTE-same-side", "BTE-cross-head")
SEIZE_WIDTH = 10
SEIZE_GUARD = 600
BUDGET = 250_000_000_000
SPLIT_RULE = ("SHA-256 of name:source_patient_id, strictly below the linear 30th percentile "
              "within each DOD subset or across the CAP/SeizeIT2 release")
RELEASES = {
    "dod": {
        "source_url": DOD_URL, "version": "Zenodo 15900394", "licence": "MIT",
        "release_ica": "not documented",
        "release_processing": "Bipolar EEG from two recorder types. Shared electrodes and mastoid references "
                              "can induce dependence. Development apnoea recordings show a sharp low-pass edge "
                              "near 35 Hz. The authors' 0.4–18 Hz model preprocessing is bypassed.",
    },
    "cap": {
        "source_url": CAP_URL, "version": "1.0.0", "licence": "Open Data Commons Attribution License v1.0",
        "release_ica": "not documented",
        "release_processing": "Released right parasagittal bipolar chain with shared electrodes. Most retained "
                              "development records declare a 30 Hz low-pass, limiting gamma coupling analysis.",
    },
    "seizeit2": {
        "source_url": SEIZE_URL, "version": "1.1.0", "licence": "CC0",
        "release_ica": "not documented",
        "release_processing": "Released bipolar wearable EEG. Same-side and cross-head derivations can share "
                              "an electrode. Placement depends on the suspected seizure hemisphere. "
                              "The model baseline filters are bypassed.",
    },
}


def dod_consensus(votes, lights_off=0, lights_on=None):
    """Use the authors' per-night ranking and tie rule with all five scorers."""
    votes = np.asarray(votes)
    if votes.ndim != 2 or len(votes) != 5 or not np.isin(votes, np.arange(-1, 5)).all():
        raise ValueError("expected five aligned hypnograms with stages -1 through 4")
    spans = [np.flatnonzero(row >= 0) for row in votes]
    if not all(span.size for span in spans):
        raise ValueError("one of the five scorers has no scored epoch")
    begin = max(lights_off, *(span[0] for span in spans))
    end = min(votes.shape[1] if lights_on is None else lights_on, *(span[-1] + 1 for span in spans))
    if begin >= end:
        raise ValueError("no common scored interval")

    encoded = votes[:, begin:end].astype(np.int64) + 1
    tallies = (encoded[:, None] == np.arange(6)[None, :, None]).sum(axis=0)
    agreement = []
    epochs = np.arange(encoded.shape[1])
    for scorer in encoded:
        other = tallies.copy()
        other[scorer, epochs] -= 1
        agreement.append(np.mean(other[scorer, epochs] / other.max(axis=0)))
    modes = tallies.argmax(axis=0)
    ties = ((tallies == tallies.max(axis=0)).sum(axis=0) > 1)
    modes[ties] = encoded[np.argmax(agreement), ties]
    return np.arange(begin, end), modes - 1


def dod_embedded_origin(votes, embedded, signal_epochs):
    """Identify a release crop by exact support for its embedded scored epochs."""
    votes = np.asarray(votes)
    embedded = np.asarray(embedded)
    if embedded.shape != (signal_epochs,) or not np.isin(embedded, np.arange(-1, 5)).all():
        raise ValueError("DOD embedded hypnogram does not match the released epoch grid")
    valid = np.flatnonzero(embedded >= 0)
    if not len(valid):
        raise ValueError("DOD embedded hypnogram has no scored alignment landmarks")
    origins = [offset for offset in range(votes.shape[1] - signal_epochs + 1)
               if np.all(np.any(votes[:, offset + valid] == embedded[valid], axis=0))]
    if len(origins) != 1:
        raise ValueError(f"DOD embedded hypnogram has {len(origins)} fully supported alignment offsets")
    return origins[0]


def dod_record_epochs(votes, signal_epochs, lights_off=0, lights_on=None, embedded=None):
    shared, _ = dod_consensus(votes)
    adjusted, _ = dod_consensus(votes, lights_off, lights_on) if lights_off or lights_on is not None else (shared, None)
    if signal_epochs == len(votes[0]):
        origin = 0
    elif signal_epochs == len(shared):
        origin = shared[0]
    elif signal_epochs == len(adjusted):
        origin = adjusted[0]
    elif embedded is not None:
        origin = dod_embedded_origin(votes, embedded, signal_epochs)
    else:
        raise ValueError(f"cannot align {signal_epochs} DOD signal epochs to scorer lengths "
                         f"{len(votes[0])} (full), {len(shared)} (common), {len(adjusted)} (lights adjusted)")
    end = min(origin + signal_epochs, len(votes[0]) if lights_on is None else lights_on)
    epochs, labels = dod_consensus(votes, max(lights_off, origin), end)
    return epochs[labels >= 0] - origin, labels[labels >= 0]


def checked_zip_member(archive, item, folder, size_limit):
    common.safe_path(folder, item.filename)
    mode = item.external_attr >> 16
    if (item.is_dir() or stat.S_IFMT(mode) not in (0, stat.S_IFREG)
            or not 0 < item.file_size <= size_limit):
        raise ValueError("unexpected ZIP member type or size")
    return archive.open(item)


def dod_scorers(path):
    """Read only the released score JSON members. Archive code is never imported."""
    result = {}
    with ZipFile(path) as archive:
        for item in archive.infolist():
            match = re.fullmatch(r"[^/]+/scorers/(dodh|dodo)/scorer_([1-5])/([a-f0-9-]{36})\.json",
                                 item.filename)
            if match:
                subset, scorer, patient = match.groups()
                slots = result.setdefault((subset, patient), {})
                if scorer in slots:
                    raise ValueError("duplicate scorer file")
                with checked_zip_member(archive, item, path.parent, 100_000) as stream:
                    slots[scorer] = json.load(stream)
    if Counter(subset for subset, _ in result) != DOD_COUNTS or any(len(v) != 5 for v in result.values()):
        raise ValueError("incomplete set of DOD individual hypnograms")
    return result


def dod_recording(path):
    import h5py

    with h5py.File(path, "r") as source:
        descriptions = {v["path"]: v for v in json.loads(source.attrs["description"])}
        if any(not isinstance(source.get(key, getlink=True), h5py.HardLink) for key in ("signals", "signals/eeg")):
            raise ValueError("unsupported HDF5 signal group link")
        paths = [f"signals/eeg/{lead.replace('-', '_')}" for lead in DOD_CHANNELS]
        data = []
        rates = []
        for key in paths:
            dataset = source.get(key, getlink=True)
            if not isinstance(dataset, h5py.HardLink):
                raise ValueError("missing DOD lead or external HDF5 link")
            ds = source[key]
            if ds.is_virtual or ds.external or ds.ndim != 1 or ds.size > 20_000_000:
                raise ValueError("unsupported DOD EEG array")
            rates.append(float(descriptions[key]["fs"]))
            data.append(ds[:])
        if len(set(rates)) != 1 or len({len(x) for x in data}) != 1 or rates[0] != 250:
            raise ValueError("unexpected DOD rate or lead-length mismatch")
        if not isinstance(source.get("hypnogram", getlink=True), h5py.HardLink):
            raise ValueError("unsupported DOD embedded hypnogram link")
        hypnogram = source["hypnogram"]
        if hypnogram.is_virtual or hypnogram.external or hypnogram.ndim != 1 or hypnogram.size > 10_000:
            raise ValueError("unsupported DOD embedded hypnogram")
        return np.asarray(data), rates[0], hypnogram[:]


def clock_seconds(value):
    match = re.fullmatch(r"(\d{1,2})[:.](\d{2})[:.](\d{2}(?:[.,]\d+)?)", value.strip())
    if not match:
        raise ValueError("unrecognized clock time")
    hour, minute, second = match.groups()
    return int(hour) * 3600 + int(minute) * 60 + float(second.replace(",", "."))


def cap_events(lines, edf_clock, duration):
    """Read CAP subtype intervals as seconds from EDF start, including midnight."""
    phases = []
    columns = None
    for line in lines:
        fields = [field.strip() for field in line.rstrip("\r\n").split("\t")]
        if fields[0].casefold() == "sleep stage" and "Event" in fields:
            columns = (next(i for i, f in enumerate(fields) if f.casefold().startswith("time")),
                       fields.index("Event"),
                       next(i for i, f in enumerate(fields) if f.casefold().startswith("duration")))
            continue
        if columns is None or len(fields) <= max(columns):
            continue
        time_col, event_col, duration_col = columns
        event = re.fullmatch(r"(?:M?CAP[-_ ]?)?A([123])", fields[event_col], re.IGNORECASE)
        if event is None:
            continue
        onset = clock_seconds(fields[time_col]) - edf_clock
        length = float(fields[duration_col].replace(",", "."))
        # A phase shortly before EDF start may overlap the recorded interval.
        if onset + length <= 0 and onset + 86400 < duration:
            onset += 86400
        if length > 0 and onset < duration and onset + length > 0:
            phases.append((onset, onset + length, int(event[1]) - 1))
    if columns is None:
        raise ValueError("CAP annotation lacks the release event table header")
    return sorted(set(phases))


def evenly_spaced_starts(starts, limit):
    starts = np.asarray(starts)
    if len(starts) <= limit:
        return starts
    chosen = np.empty(limit, dtype=np.int64)
    previous = -1
    for i, target in enumerate(np.linspace(starts[0], starts[-1], limit)):
        right = int(np.searchsorted(starts, target))
        left_bound, right_bound = previous + 1, len(starts) - limit + i
        options = np.clip([right - 1, right], left_bound, right_bound)
        previous = options[np.argmin(np.abs(starts[options] - target))]
        chosen[i] = previous
    return starts[chosen]


def cap_windows(phases, duration, limit=CAP_LIMIT):
    """Center on each phase, then reject cross-subtype overlaps and cap each class."""
    starts = []
    labels = []
    phases = np.asarray(phases, dtype=float).reshape(-1, 3)
    for cls in range(len(CAP_CLASSES)):
        own = phases[phases[:, 2] == cls]
        other = phases[phases[:, 2] != cls]
        possible = np.sort((own[:, 0] + own[:, 1]) / 2 - 4)
        valid = []
        for start in possible:
            if start < 0 or start + 8 > duration:
                continue
            if np.any((other[:, 0] < start + 8) & (other[:, 1] > start)):
                continue
            valid.append(start)
        retained = evenly_spaced_starts(valid, limit)
        starts.extend(retained)
        labels.extend([cls] * len(retained))
    order = np.argsort(starts, kind="stable")
    return np.asarray(starts)[order], np.asarray(labels, dtype=np.int64)[order]


def cap_header(path):
    """Read only signal metadata and relative timing from the fixed EDF header."""
    with path.open("rb") as stream:
        data = stream.read(256)
        n = int(data[252:256])
        if not 0 < n < 1000 or int(data[184:192]) != 256 + n * 256:
            raise ValueError("invalid EDF header size")
        labels = [stream.read(16).decode("latin-1").strip() for _ in range(n)]
    count = int(data[236:244])
    return labels, clock_seconds(data[176:184].decode("ascii")), count * float(data[244:252])


def cap_inventory(folder):
    filepaths = sorted((folder / "headers").glob("*.edf"))
    if len(filepaths) != 108:
        raise ValueError("CAP inventory must cover all 108 EDF headers")
    leads = Counter()
    patterns = Counter()
    eligible = []
    for path in filepaths:
        labels, _, _ = cap_header(path)
        labels = [label.upper() for label in labels]
        bipolar = {lead for lead in labels if re.fullmatch(r"(?:FP?|[COPT])[0-9]+-[FCOPT][0-9]+", lead)}
        leads.update(bipolar)
        patterns[tuple(sorted(bipolar))] += 1
        if all(labels.count(lead) == 1 for lead in CAP_CHANNELS):
            eligible.append(path.stem)
    return filepaths, eligible, dict(sorted(leads.items())), [
        {"leads": names, "recordings": count} for names, count in sorted(patterns.items())
    ]


def edf_recording(path, test, channels, sidecar=None):
    import mne

    labels, _, _ = cap_header(path)
    actual = {label.upper(): label for label in labels}
    raw = mne.io.read_raw_edf(path, include=[actual[lead.upper()] for lead in channels],
                              preload=False, verbose="ERROR")
    try:
        names = {name.upper(): i for i, name in enumerate(raw.ch_names)}
        indices = [names[lead.upper()] for lead in channels]
        calibration = common.edf_calibration(path)
        if any(calibration.get(raw.ch_names[i], (None,))[0] is None for i in indices):
            raise common.ExcludeRecording("EDF lead has an unsupported physical unit")
        data = raw.get_data(picks=indices) * 1e6
        rate = float(raw.info["sfreq"])
        acq = {} if test else common.acquisition(raw, path, [raw.ch_names[i] for i in indices], calibration)
        if sidecar and not test:
            acq.update(reference=sidecar.get("EEGReference"), hardware_filters=sidecar.get("HardwareFilters"),
                       software_filters=sidecar.get("SoftwareFilters"), montage=sidecar.get("EEGMontage"))
        rails = None if test else np.asarray([calibration[raw.ch_names[i]][0] for i in indices])
        return data, rate, acq, rails
    finally:
        raw.close()


@dataclass
class WindowPlan:
    record: common.Recording
    data: np.ndarray
    rate: float
    starts_sec: np.ndarray
    labels: np.ndarray
    acquisition: dict
    rails: np.ndarray | None = None


def dod_archive_members(archive, subset):
    members = {}
    for item in archive.infolist():
        path = PurePosixPath(item.filename)
        if len(path.parts) != 2 or path.parts[0] != subset or not re.fullmatch(r"[a-f0-9-]{36}\.h5", path.name):
            continue
        if path.stem in members:
            raise ValueError("duplicate DOD recording identifier")
        members[path.stem] = item
    return members


def dod_windows(folder, scratch, test_patients, votes, drops) -> Iterator[WindowPlan]:
    # The authors' DOD-H exceptions used when building benchmark consensus.
    lights_off = {"63b799f6-8a4f-4224-8797-ea971f78fb53": 60, "de3af7b1-ab6f-43fd-96f0-6fc64e8d2ed4": 60}
    lights_on = {"a14f8058-f636-4be7-a67a-8f7f91a419e7": 620}
    for subset, group in DOD_ARCHIVES.items():
        with ZipFile(folder / f"{subset}.zip") as archive:
            members = dod_archive_members(archive, subset)
            scored = {patient for part, patient in votes if part == subset}
            expected_extra = {DOD_EXTRA} if subset == "dodo" else set()
            if members.keys() != scored | expected_extra:
                raise ValueError("DOD ZIP record IDs do not match the scoring release")
            drops["unscored_recordings"] += len(expected_extra)
            for patient in sorted(scored):
                item = members[patient]
                with TemporaryDirectory(prefix="dod-hdf5-", dir=scratch) as temporary:
                    path = Path(temporary) / "record.h5"
                    with checked_zip_member(archive, item, path.parent, DOD_SCAN_LIMIT) as src, path.open("xb") as dst:
                        shutil.copyfileobj(src, dst, 1 << 20)
                    data, rate, embedded = dod_recording(path)
                scored_by = votes[subset, patient]
                signal_epochs, tail = divmod(data.shape[1], int(30 * rate))
                if tail:
                    raise ValueError("released DOD signal does not end on the 30-second epoch grid")
                starts, labels = dod_record_epochs([scored_by[str(s)] for s in range(1, 6)], signal_epochs,
                                                   lights_off.get(patient, 0), lights_on.get(patient), embedded)
                drops["unscored_recording_epochs"] += signal_epochs - len(labels)
                drops["scorer_epochs_outside_recording"] += len(scored_by["1"]) - signal_epochs
                test = patient in test_patients
                acq = {} if test else {"rate_hz": rate, "highpass_hz": None, "lowpass_hz": None,
                                       "hardware_filters": None, "software_filters": None,
                                       "reference": "Released scalp and mastoid bipolar derivations", "edf_prefilter": []}
                record = common.Recording(folder / f"{subset}.zip", patient, group, group)
                yield WindowPlan(record, data, rate, starts * 30., labels, acq)


def cap_plans(folder, eligible, test_patients, excluded) -> Iterator[WindowPlan]:
    for patient in eligible:
        path = folder / f"{patient}.edf"
        annotation = path.with_suffix(".txt")
        _, start_clock, duration = cap_header(path)
        try:
            data, rate, acq, rails = edf_recording(path, patient in test_patients, CAP_CHANNELS)
        except common.ExcludeRecording as error:
            excluded[str(error)] += 1
            continue
        with annotation.open(encoding="latin-1") as stream:
            phases = cap_events(stream, start_clock, duration)
        starts, labels = cap_windows(phases, min(duration, data.shape[-1] / rate))
        if not len(starts):
            excluded["no_eligible_cap_windows"] += 1
            continue
        record = common.Recording(path, patient, patient, "cohort", annotation=annotation)
        yield WindowPlan(record, data, rate, starts, labels, acq, rails)


@dataclass(frozen=True)
class SeizeRecording:
    relpath: str
    patient: str
    session: str
    size: int
    sha256: str
    sidecar: dict
    events: tuple

    @property
    def duration(self):
        return float(self.sidecar["RecordingDuration"])


def interval_windows(start, stop):
    """Nonoverlapping windows anchored at or after the annotated start."""
    start = int(np.ceil(float(start) * common.FS - 1e-8))
    stop = int(np.floor(float(stop) * common.FS + 1e-8))
    width = SEIZE_WIDTH * common.FS
    return np.arange(start, stop - width + 1, width, dtype=np.int64) / common.FS


def seizure_and_background(events, duration):
    positive = []
    forbidden = [(0., SEIZE_GUARD), (max(0., duration - SEIZE_GUARD), duration)]
    has_seizure = False
    for row in events:
        kind = row["eventType"].strip().lower()
        if not kind.startswith("sz") and kind != "impd":
            continue
        is_seizure = kind.startswith("sz")
        if is_seizure:
            has_seizure = True
        try:
            start, length = float(row["onset"]), float(row["duration"])
        except (ValueError, TypeError):
            start = length = np.nan
        if not np.isfinite([start, length]).all() or length < 0:
            # An unbounded annotation cannot establish a clean background interval.
            forbidden.append((0., duration))
            continue
        stop = start + length
        if is_seizure:
            forbidden.append((start - SEIZE_GUARD, stop + SEIZE_GUARD))
        else:
            forbidden.append((start, stop))
        if length > 0 and (kind == "sz_foc" or kind.startswith("sz_foc_")):
            positive.extend(interval_windows(max(0., start), min(stop, duration)))
    background = interval_windows(0., duration)
    for start, stop in sorted(forbidden):
        background = background[(background >= stop) | (background + SEIZE_WIDTH <= start)]
    return np.unique(positive), background, has_seizure


def seize_release(archive_path):
    records = []
    groups = {}
    coverage = Counter()
    with ZipFile(archive_path) as archive:
        for item in sorted(archive.namelist()):
            parts = PurePosixPath(item).parts
            if len(parts) != 5 or parts[3] != "eeg" or not parts[-1].endswith("_events.tsv"):
                continue
            relative = str(PurePosixPath(*parts[1:]))
            common.safe_path(archive_path.parent, relative)
            stem = item.removesuffix("_events.tsv")
            patient, session = parts[1:3]
            groups[patient] = "cohort"
            with checked_zip_member(archive, archive.getinfo(stem + "_eeg.json"), archive_path.parent,
                                    50_000) as stream:
                sidecar = json.load(stream)
            montage = str(sidecar.get("EEGMontage", "")).strip().lower()
            coverage[montage] += 1
            if montage not in {"left", "right", "generalized"} or sidecar.get("EEGChannelCount") != 2:
                continue
            with checked_zip_member(archive, archive.getinfo(item), archive_path.parent, 500_000) as stream:
                events = tuple(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"), delimiter="\t"))
            pointer = archive.getinfo(stem + "_eeg.edf")
            # A Git annex symlink is interpreted solely as a textual checksum and size.
            if not 0 < pointer.file_size <= 512:
                raise ValueError("invalid SeizeIT2 annex pointer length")
            match = re.search(rb"/SHA256E-s(\d+)--([0-9a-f]{64})\.edf$", archive.read(pointer).strip())
            if not match:
                raise ValueError("invalid SeizeIT2 annex pointer")
            size, sha256 = match.groups()
            records.append(SeizeRecording(relative.removesuffix("_events.tsv") + "_eeg.edf", patient,
                                          session, int(size), sha256.decode(), sidecar, events))
    if len(groups) != 125 or sum(coverage.values()) != 2850:
        raise ValueError("incomplete SeizeIT2 1.1.0 archive")
    return records, groups, coverage


def plan_seize(records, rng):
    by_patient = {}
    for rec in records:
        by_patient.setdefault(rec.patient, []).append(rec)
    plans = []
    for recs in by_patient.values():
        positives = {}
        negatives = {}
        fallback = []
        for rec in recs:
            focal, background, has_seizure = seizure_and_background(rec.events, rec.duration)
            if len(focal):
                positives[rec.relpath] = focal
                negatives[rec.relpath] = background
            elif not has_seizure and len(background):
                fallback.append((rec.relpath, background))
        cap = 3 * sum(map(len, positives.values()))
        if cap and sum(map(len, negatives.values())) < cap and fallback:
            key, candidates = max(fallback, key=lambda entry: len(entry[1]))
            negatives[key] = candidates
        eligible_background = [(key, start) for key, starts in negatives.items() for start in starts]
        chosen = rng.choice(len(eligible_background), size=min(cap, len(eligible_background)), replace=False)
        selected = {}
        for index in chosen:
            key, start = eligible_background[index]
            selected.setdefault(key, []).append(start)
        for rec in recs:
            focal = positives.get(rec.relpath, [])
            bg = selected.get(rec.relpath, [])
            if len(focal) or len(bg):
                starts = np.concatenate((bg, focal))
                labels = np.repeat([0, 1], [len(bg), len(focal)])
                order = np.argsort(starts, kind="stable")
                plans.append((rec, starts[order], labels[order]))
    return plans


def plan_seize_fixed_montage(records):
    pair_records = [rec for rec in records if str(rec.sidecar["EEGMontage"]).strip().lower() in {"left", "right"}]
    fixed = plan_seize(pair_records, np.random.default_rng(common.SEED))
    all_montages = plan_seize(records, np.random.default_rng(common.SEED))
    fixed_patients = {rec.patient for rec, _, labels in fixed if np.any(labels == 1)}
    all_patients = {rec.patient for rec, _, labels in all_montages if np.any(labels == 1)}
    added_focal = sum(int(np.count_nonzero(labels == 1)) for _, _, labels in all_montages)
    added_focal -= sum(int(np.count_nonzero(labels == 1)) for _, _, labels in fixed)
    return fixed, {"additional_patients": len(all_patients - fixed_patients),
                   "additional_focal_windows": added_focal,
                   "basis": "Metadata-only count using the same focal window rule with the bilateral montage added."}


def seize_leads(path):
    labels, _, _ = cap_header(path)
    leads = [lead for lead in labels if re.match(r"^BTE(?:LEFT|RIGHT)(?:\s|$)", lead, re.IGNORECASE)]
    cross = [lead for lead in labels if re.match(r"^CROSS(?:TOP|BOTTOM)(?:\s|$)", lead, re.IGNORECASE)]
    if len(leads) != 1 or len(cross) != 1:
        raise ValueError("SeizeIT2 EDF channels do not match the expected same-side/cross-head roles")
    with path.open("rb") as stream:
        stream.seek(192)
        if stream.read(5) == b"EDF+D":
            raise ValueError("SeizeIT2 discontinuous EDF time axis needs a source gap map")
    return leads + cross


def seize_plans(folder, planned, test_patients) -> Iterator[WindowPlan]:
    def fetch(plan):
        rec = plan[0]
        return common.fetch_item(folder, (rec.relpath, SEIZE_BINARY + quote(rec.relpath),
                                          rec.size, ("sha256", rec.sha256)))

    # Process batches in sorted order, with at most four simultaneous transfers.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for begin in range(0, len(planned), 4):
            batch = planned[begin:begin + 4]
            for (rec, starts, labels), _ in zip(batch, pool.map(fetch, batch)):
                path = common.safe_path(folder, rec.relpath)
                channels = seize_leads(path)
                test = rec.patient in test_patients
                data, rate, acq, rails = edf_recording(path, test, channels, rec.sidecar)
                if abs(data.shape[-1] / rate - rec.duration) > 1 / rate:
                    raise ValueError("SeizeIT2 EDF and BIDS duration disagree")
                record = common.Recording(path, rec.patient, rec.session, "cohort")
                yield WindowPlan(record, data, rate, starts, labels, acq, rails)


def collect(plan, width, test, line, drops):
    native_starts = np.rint(plan.starts_sec * plan.rate).astype(np.int64)
    native_width = round(width * plan.rate)
    starts = np.rint(plan.starts_sec * common.FS).astype(np.int64)
    samples = width * common.FS
    filtered = common.preprocess(plan.data, plan.rate, line)
    use = ((native_starts >= 0) & (native_starts + native_width <= plan.data.shape[-1])
           & (starts >= 0) & (starts + samples <= filtered.shape[-1]))
    drops["outside_signal"] += int((~use).sum())
    if test:
        flags = np.full((use.sum(), len(plan.data)), 255, dtype=np.uint8)
    else:
        flat, clip = common.native_flags(plan.data, native_starts[use], native_width, plan.rails)
        flags = flat.astype(np.uint8) + 2 * clip.astype(np.uint8)
    rows = np.empty((use.sum(), len(plan.data), samples), np.float32)
    for i, start in enumerate(starts[use]):
        rows[i] = filtered[:, start:start + samples]
    return rows, plan.labels[use], flags


def source_inventory(paths, released=None):
    return [{"sha256": common.digest(path) if released is None else released[path.name],
             "bytes": path.stat().st_size} for path in sorted(paths)]


def private_bytes(root):
    folders = [root / name for name in ("dod", "cap", "icare", "seizeit2")]
    folders.extend(root / area / "state" for area in ("_sources", "_work", "_jobs"))
    total = 0
    for folder in folders:
        for path in folder.rglob("*"):
            try:
                details = path.stat()
            except FileNotFoundError:
                continue
            if stat.S_ISREG(details.st_mode):
                total += details.st_size
    return total


def compose(root, name):
    folder = root / "_sources" / "state" / name
    work = root / "_work" / "state"
    output = root / name
    if output.exists():
        raise FileExistsError(output)
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    groups = {}
    excluded = Counter()
    drops = Counter()
    info = {}
    if name == "dod":
        scorer_archive = folder / f"scorers-{DOD_SCORERS}.zip"
        votes = dod_scorers(scorer_archive)
        for subset, patient in votes:
            if patient in groups:
                raise ValueError("patient repeated across DOD subsets")
            groups[patient] = DOD_ARCHIVES[subset]
        channels, classes, width = DOD_CHANNELS, common.SLEEP_CLASSES, 30
        info.update(kind="sleep", line_hz={"healthy": 50, "apnoea": 60},
                    source_files=source_inventory([scorer_archive, *(folder / f"{s}.zip" for s in DOD_ARCHIVES)]),
                    units_conversion="Raw HDF5 values interpreted as microvolts without rescaling, following the "
                                     "authors' EDF converter. Sampled HDF5 descriptions say mV, inconsistent "
                                     "with the converter and development amplitude checks.",
                    scorer_source=f"{DOD_SCORER_URL}/tree/{DOD_SCORERS}",
                    label_alignment="Full scorer grid or authors' common scored interval. For additional release "
                                    "crops, the embedded hypnogram locates a unique offset where every scored "
                                    "epoch has support from at least one of the five source scorers.",
                    session_codes={"0": "healthy", "1": "apnoea"},
                    session_semantics="DOD subset; one recording per patient")
    elif name == "cap":
        headers, eligible, coverage, patterns = cap_inventory(folder)
        groups = {path.stem: "cohort" for path in headers}
        excluded["recordings_missing_fixed_montage"] = len(headers) - len(eligible)
        channels, classes, width = CAP_CHANNELS, CAP_CLASSES, 8
        sums = dict((filename, checksum) for checksum, filename in
                    (line.split() for line in (folder / "SHA256SUMS.txt").read_text().splitlines() if line))
        paths = [folder / f"{patient}.{ext}" for patient in eligible for ext in ("edf", "txt")]
        info.update(kind="cap", line_hz=50, channel_coverage=coverage,
                    montage_coverage=patterns, n_release_recordings=len(headers),
                    n_recordings_with_fixed_montage=len(eligible),
                    source_files=source_inventory(paths, sums),
                    units_conversion="MNE physical EDF EEG converted to microvolts from EDF calibration")
    else:
        archive_path = folder / f"ds005873-{SEIZE_REVISION}.zip"
        records, groups, coverage = seize_release(archive_path)
        planned, other_montage = plan_seize_fixed_montage(records)
        sources = [rec for rec, _, _ in planned]
        planned_bytes = sum(rec.size for rec in sources)
        new_bytes = sum(rec.size for rec in sources if not (folder / rec.relpath).is_file())
        staged_and_final = sum(len(labels) for _, _, labels in planned) * SEIZE_WIDTH * common.FS * 2 * 8
        if not sources or private_bytes(root) + new_bytes + staged_and_final > BUDGET:
            raise ValueError("SeizeIT2 selection is empty or exceeds the state task storage budget")
        print(f"seizeit2: {len(sources)} EEG files selected, {planned_bytes / 1e9:.2f} GB", flush=True)
        channels, classes, width = SEIZE_CHANNELS, ("background", "focal seizure"), SEIZE_WIDTH
        info.update(kind="focal_seizure", line_hz=50,
                    montage_coverage=dict(coverage), n_selected_recordings=len(sources),
                    alternate_montage_coverage=other_montage,
                    source_files=source_inventory([archive_path]) + [
                        {"sha256": rec.sha256, "bytes": rec.size} for rec in sources
                    ], units_conversion="MNE physical EDF EEG converted to microvolts from EDF calibration",
                    seizure_background_guard_seconds=SEIZE_GUARD,
                    channel_semantics="One same-side mastoid derivation and one cross-head derivation. "
                                      "The release assigns left/right placement according to clinical suspicion.")
    test = common.split_patients(name, groups)
    info.update(RELEASES[name])
    info.update(dataset=name, class_names=classes, channel_names=channels, channels=channels, window_seconds=width,
                format="float32 [window, channel, sample], microvolts", sample_rate_hz=common.FS,
                montage="Released scalp bipolar derivations", legacy_electrode_map=common.ALIASES,
                filters={"highpass_hz": 0.3, "notch_hz": info["line_hz"], "phase": "zero",
                         "resample": "Kaiser polyphase anti-alias", "applied_before_windowing": True,
                         "atlas_ica": False}, split_rule=SPLIT_RULE, random_seed=common.SEED,
                channel_flags="0 normal, bit 0 flat, bit 1 possible clipping, 255 test (no QA)",
                test_waveform_qa=False)
    entries = []
    acquisitions = Counter()
    with TemporaryDirectory(prefix=f"{name}-", dir=work) as tmp:
        stage = Path(tmp)
        if name == "dod":
            plans = dod_windows(folder, stage, test, votes, drops)
        elif name == "cap":
            plans = cap_plans(folder, eligible, test, excluded)
        else:
            plans = seize_plans(folder, planned, test)
        for i, plan in enumerate(plans):
            held_out = plan.record.patient in test
            line = info["line_hz"][plan.record.group] if name == "dod" else info["line_hz"]
            rows, labels, flags = collect(plan, width, held_out, line, drops)
            if not len(rows):
                excluded["no_exportable_windows"] += 1
                continue
            if not held_out:
                acquisitions[json.dumps(plan.acquisition, sort_keys=True)] += 1
            path = stage / f"{i:05d}.npz"
            np.savez(path, signals=rows, labels=labels, channel_flags=flags)
            entries.append({"file": path, "record": plan.record, "windows": len(labels)})
            if len(entries) % 10 == 0:
                print(f"{name}: {len(entries)} recordings staged", flush=True)
        info["original_acquisition_development"] = [
            dict(json.loads(key), recordings=count) for key, count in sorted(acquisitions.items())
        ]
        info["usable_upper_frequency_hz"] = min([90, *(
            min(acq["rate_hz"] * .45, acq["lowpass_hz"] or 90)
            for acq in info["original_acquisition_development"]
        )])
        info["frequency_ceiling_basis"] = (
            "Lowest documented development low-pass, 90% of lowest native Nyquist, "
            "and 90 Hz output ceiling. Development spectrum saved for empirical review."
        )
        if name == "dod":
            info["usable_upper_frequency_hz"] = DOD_CEILING_HZ
            info["frequency_ceiling_basis"] = DOD_CEILING_BASIS
        packed = stage / "packed"
        common.pack(packed, stage / "ready", entries, info, test, drops, excluded)
        ready = stage / "ready"
        if name == "dod":
            subsets = np.concatenate([np.full(e["windows"], e["record"].group == "apnoea", dtype=np.int64)
                                      for e in entries])
            path = ready / "session.npy"
            np.save(path, subsets, allow_pickle=False)
            info["output_arrays"][path.name] = {"sha256": common.digest(path), "bytes": path.stat().st_size}
            info["n_sessions"] = len(np.unique(subsets))
            common.save_json(ready / "meta.json", info)
        if output.exists():
            raise FileExistsError(output)
        ready.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dataset", choices=("dod", "cap", "seizeit2"))
    args = parser.parse_args()
    compose(args.root, args.dataset)


if __name__ == "__main__":
    main()
