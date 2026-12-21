"""Prepare private EEG cohorts for the CFC atlas. Run as a CPU Slurm job."""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
import zipfile

import numpy as np
from scipy import signal

FS = 200
SEED = 20261221
# Must agree with cfc_atlas_features.TUH (tested without importing torch at runtime).
TUH = ("FP1-F7", "F7-T3", "T3-T5", "T5-O1", "FP2-F8", "F8-T4", "T4-T6", "T6-O2",
       "FP1-F3", "F3-C3", "C3-P3", "P3-O1", "FP2-F4", "F4-C4", "C4-P4", "P4-O2")
ALIASES = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8"}
OPENNEURO = {"unm_pd": ("ds004584", "1.0.0"), "ucsd_pd": ("ds002778", "1.0.5"),
             "adfd": ("ds004504", "1.0.7")}
SLEEPEDF = "https://physionet.org/files/sleep-edfx/1.0.0/"
HMC = "https://physionet.org/files/hmc-sleep-staging/1.1/"
HELSINKI = "https://zenodo.org/api/records/4940267"
MUMTAZ = "https://api.figshare.com/v2/articles/4244171/versions/2"
REPOD = "https://repod.icm.edu.pl/api/datasets/:persistentId/?persistentId=doi%3A10.18150%2Frepod.0107441"
CAMBRIDGE = ("https://api.repository.cam.ac.uk/server/api/core/bitstreams/"
             "e94a6722-da5b-4e53-8673-5e8ec106e0f7/content")
BUDGET = 300_000_000_000


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def safe_path(root, name):
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in name:
        raise ValueError(f"unsafe file path: {name!r}")
    return root.joinpath(*path.parts)


def request(url):
    return urlopen(Request(url, headers={"User-Agent": "Python-urllib"}), timeout=90)


def get_json(url):
    with request(url) as response:
        return json.load(response)


def save_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    temporary.replace(path)


def fetch_item(folder, item):
    name, url, size, checksum = item
    path = safe_path(folder, name)
    if path.is_file() and (size is None or path.stat().st_size == size):
        actual = digest(path)
        if not checksum or digest(path, checksum[0]) == checksum[1]:
            return name, actual
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    for attempt in range(3):
        try:
            with request(url) as response, partial.open("wb") as stream:
                shutil.copyfileobj(response, stream, 1 << 20)
            if size is not None and partial.stat().st_size != size:
                raise ValueError(f"wrong file size: {name}")
            if checksum and digest(partial, checksum[0]) != checksum[1]:
                raise ValueError(f"release checksum mismatch: {name}")
            actual = digest(partial)
            partial.replace(path)
            return name, actual
        except (OSError, ValueError) as error:
            if isinstance(error, HTTPError) and error.code in (401, 403, 404):
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise AssertionError("retry loop")


def fetch_openneuro(name, folder):
    accession, version = OPENNEURO[name]
    repo = f"OpenNeuroDatasets/{accession}"
    tree = get_json(f"https://api.github.com/repos/{repo}/git/trees/{version}?recursive=1")
    if tree.get("truncated"):
        raise ValueError("incomplete release tree")
    raw = f"https://raw.githubusercontent.com/{repo}/{version}/"
    binary = f"https://s3.amazonaws.com/openneuro.org/{accession}/"
    items = []
    task = "eyesclosed" if name == "adfd" else "rest"
    permitted = {".set", ".fdt", ".bdf", ".edf", ".tsv", ".json"}
    for entry in tree["tree"]:
        path = PurePosixPath(entry["path"])
        if entry["type"] != "blob":
            continue
        if len(path.parts) == 1 and path.name in ("participants.tsv", "README", "dataset_description.json"):
            items.append((str(path), raw + quote(str(path)), entry["size"], None))
        if not path.parts[0].startswith("sub-") or path.suffix not in permitted:
            continue
        if not re.search(fr"_task-{task}_", path.name, re.IGNORECASE):
            continue
        if path.suffix in (".tsv", ".json"):
            # Only acquisition, channels, and timing metadata are required.
            if not path.name.endswith(("_eeg.json", "_channels.tsv", "_events.tsv")):
                continue
            items.append((str(path), raw + quote(str(path)), entry["size"], None))
            continue
        with request(raw + quote(str(path))) as response:
            pointer = response.read(4096).decode("ascii")
        key = re.search(r"(MD5|SHA256)(?:E)?-s(\d+)--([0-9a-f]+)", pointer)
        if key is None:
            raise ValueError(f"unsupported annex pointer: {path.suffix}")
        algo, size, checksum = key.groups()
        items.append((str(path), binary + quote(str(path)), int(size), (algo.lower(), checksum)))
    if not items:
        raise ValueError(f"no files found for {accession}")
    return items


def fetch_release(name, folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    release_file = folder / "_release.json"
    if release_file.exists():
        return json.loads(release_file.read_text())
    dropped = {}
    if name in OPENNEURO:
        items = fetch_openneuro(name, folder)
    elif name == "helsinki":
        release = get_json(HELSINKI)
        items = [(v["key"], v["links"]["self"], v["size"], v["checksum"].split(":", 1))
                 for v in release["files"] if re.fullmatch(r"eeg\d+\.edf|annotations_2017_(?:A_fixed|B|C)\.csv", v["key"])]
        if len(items) != 82:
            raise ValueError("expected 79 Helsinki EDF files and three annotation tables")
    elif name == "propofol":
        items = [("sedation-restingstate.zip", CAMBRIDGE, 3694326663,
                  ("md5", "c38293499cdfe090fe2c1aafa687785c"))]
    elif name == "mumtaz":
        release = get_json(MUMTAZ)
        by_checksum = defaultdict(list)
        items = []
        for f in release["files"]:
            if not re.fullmatch(r"(H|MDD)\s+S\s*\d+\s+(EC|EO)\.edf", f["name"], re.IGNORECASE):
                dropped["outside_rest"] = dropped.get("outside_rest", 0) + 1
                continue
            by_checksum[f["computed_md5"]].append(f)
        for md5, files in sorted(by_checksum.items()):
            if len(files) > 1:
                dropped["duplicate_content_all_copies_removed"] = (
                    dropped.get("duplicate_content_all_copies_removed", 0) + len(files))
                continue
            f = files[0]
            items.append((f["name"], f["download_url"], f["size"], ("md5", md5)))
    elif name in ("hmc", "sleepedf"):
        base = HMC if name == "hmc" else SLEEPEDF
        with request(base + "SHA256SUMS.txt") as response:
            sums = dict((p.lstrip("*./"), h) for h, p in
                        (line.split(maxsplit=1) for line in response.read().decode().splitlines() if line))
        items = []
        pattern = (r"recordings/SN\d+(?:_sleepscoring)?\.edf" if name == "hmc"
                   else r"sleep-cassette/SC[0-9A-Z]+-(?:PSG|Hypnogram)\.edf")
        items = [(key, base + key, None, ("sha256", value)) for key, value in sums.items()
                 if re.fullmatch(pattern, key)]
        expected = 302 if name == "hmc" else 306
        if len(items) != expected:
            raise ValueError(f"{name}: expected {expected} PSG and scoring files, got {len(items)}")
    elif name == "repod":
        release = get_json(REPOD)["data"]["latestVersion"]
        items = []
        for entry in release["files"]:
            f = entry["dataFile"]
            if entry.get("restricted") or not re.fullmatch(r"[hs]\d+\.edf", f["filename"]):
                continue
            items.append((f["filename"], f"https://repod.icm.edu.pl/api/access/datafile/{f['id']}",
                          f["filesize"], (f["checksum"]["type"].lower(), f["checksum"]["value"])))
    else:
        raise ValueError(f"download not configured for {name}")
    if not items or sum(size or 0 for _, _, size, _ in items) > BUDGET:
        raise ValueError("invalid release inventory or storage budget")
    with ThreadPoolExecutor(max_workers=4) as workers:
        files = dict(workers.map(lambda item: fetch_item(folder, item), items))
    receipt = {"sha256": files, "excluded": dropped}
    save_json(release_file, receipt)
    print(f"{name}: verified {len(files)} downloaded files", flush=True)
    return receipt


@dataclass(frozen=True)
class Recording:
    path: Path
    patient: str
    session: str
    group: str
    label: int = 0
    annotation: Path | None = None
    start: float = 0.0
    stop: float | None = None
    concentration: float | None = None


class ExcludeRecording(ValueError):
    """Expected incompatibility with the prespecified cohort protocol."""


def canonical_electrode(name):
    cleaned = re.sub(r"^EEG\s+", "", name.strip().upper())
    cleaned = re.sub(r"(?:[-_]?(?:REF|AVG|LE))$", "", cleaned).strip()
    return ALIASES.get(cleaned, cleaned)


def bipolar_indices(channels):
    used = defaultdict(list)
    for i, name in enumerate(channels):
        used[canonical_electrode(name)].append(i)
    pairs = [tuple(canonical_electrode(c) for c in lead.split("-")) for lead in TUH]
    for name in set(sum(pairs, ())):
        if len(used[name]) != 1:
            raise ExcludeRecording(f"required unique electrode {name} is missing or ambiguous")
    return np.array([[used[c][0] for c in pair] for pair in pairs]).T


def select_windows(count, limit=None):
    if limit is None or count <= limit:
        return np.arange(count, dtype=np.int64)
    return np.rint(np.linspace(0, count - 1, limit)).astype(np.int64)


def split_patients(name, groups):
    """Apply a strict cutoff at the linear 30th percentile of the SHA-256 ranks.

    Hash integers are sorted with full precision. For distinct hashes, the
    interpolated cutoff lies between adjacent ranks unless the rank is integral.
    """
    by_group = defaultdict(list)
    for patient, group in groups.items():
        value = hashlib.sha256(f"{name}:{patient}".encode("utf-8")).digest()
        by_group[group].append((value, patient))
    test = set()
    for patients in by_group.values():
        patients.sort()
        if len({value for value, _ in patients}) != len(patients):
            raise ValueError("duplicate patient hashes within a group")
        count = (3 * (len(patients) - 1) + 9) // 10
        test.update(patient for _, patient in patients[:count])
    return test


def resample(data, rate):
    ratio = (Fraction(FS) / Fraction(str(rate))).limit_denominator(10000)
    if abs(float(ratio) * rate - FS) > 1e-6:
        raise ValueError(f"sampling rate not representable at 200 Hz: {rate}")
    if ratio == 1:
        return data
    return signal.resample_poly(data, ratio.numerator, ratio.denominator,
                                axis=-1, window=("kaiser", 8.6), padtype="line")


def preprocess(data, rate, line):
    """Filter continuous microvolts before anti-alias resampling and windowing."""
    sos = signal.butter(4, 0.3, btype="highpass", fs=rate, output="sos")
    if line is not None and 0 < line < min(90, rate / 2):
        b, a = signal.iirnotch(line, Q=30, fs=rate)
        sos = np.vstack((sos, signal.tf2sos(b, a)))
    return resample(signal.sosfiltfilt(sos, data, axis=-1), rate)


def native_flags(data, starts, width, rails=None):
    """Flag flat channels and repeated extrema before filtering masks clipping."""
    flat = np.zeros((len(starts), len(data)), dtype=bool)
    clip = flat.copy()
    for i, start in enumerate(starts):
        w = data[:, start:start + width]
        if w.shape[1] < width:
            continue
        low = w.min(axis=-1)
        high = w.max(axis=-1)
        flat[i] = high - low <= 0.1
        level = w[:, 1:-1]
        repeated = (level == w[:, :-2]) & (level == w[:, 2:])
        extreme = (level == low[:, None]) | (level == high[:, None])
        clip[i] = (repeated & extreme).any(axis=-1) & ~flat[i]
        if rails is not None:
            clip[i] |= (low <= rails[:, 0] + 1e-6) | (high >= rails[:, 1] - 1e-6)
    return flat, clip


def read_tsv(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def read_raw(path):
    import mne

    functions = {".edf": mne.io.read_raw_edf, ".bdf": mne.io.read_raw_bdf,
                 ".set": mne.io.read_raw_eeglab}
    return functions[path.suffix.lower()](path, preload=False, verbose="ERROR")


def edf_calibration(path):
    if path.suffix.lower() not in (".edf", ".bdf"):
        return {}
    with path.open("rb") as stream:
        header = stream.read(256)
        n = int(header[252:256])
        fields = []
        for width in (16, 80, 8, 8, 8, 8, 8, 80):
            values = stream.read(n * width)
            fields.append([values[i:i + width].decode("latin-1").strip()
                           for i in range(0, len(values), width)])
    result = {}
    for name, _, unit, physical_min, physical_max, _, _, prefilter in zip(*fields):
        multiplier = {"uv": 1, "µv": 1, "mv": 1000, "v": 1e6}.get(unit.lower())
        limits = (float(physical_min) * multiplier, float(physical_max) * multiplier) if multiplier else None
        result[name] = (limits, prefilter)
    return result


def acquisition(raw, path, channels, calibration):
    side = path.with_suffix(".json")
    sidecar = json.loads(side.read_text()) if side.is_file() else {}
    rate = float(raw.info["sfreq"])
    hp, lp = raw.info["highpass"], raw.info["lowpass"]
    extra_filters = sorted({calibration[c][1] for c in channels if c in calibration and calibration[c][1]})
    cutoff_lower, cutoff_upper = [], []
    for text in extra_filters:
        for pattern, out in ((r"(?:HP|high.pass)\s*[:=]?\s*([0-9.]+)", cutoff_lower),
                             (r"(?:LP|low.pass)\s*[:=]?\s*([0-9.]+)", cutoff_upper)):
            out.extend(float(v) for v in re.findall(pattern, text, re.IGNORECASE))
    channel_sidecar = path.with_name(path.stem.removesuffix("_eeg") + "_channels.tsv")
    if channel_sidecar.is_file():
        for row in read_tsv(channel_sidecar):
            if row.get("name") in channels:
                for field, out in (("low_cutoff", cutoff_lower), ("high_cutoff", cutoff_upper)):
                    try:
                        out.append(float(row.get(field, "")))
                    except ValueError:
                        pass
    # MNE may supply Nyquist as a default for undocumented acquisition bandwidth.
    if lp is not None and 0 < lp < rate / 2:
        cutoff_upper.append(float(lp))
    return {"rate_hz": rate, "highpass_hz": max([hp or 0, *cutoff_lower]),
            "lowpass_hz": min([v for v in cutoff_upper if 0 < v < rate / 2], default=None),
            "hardware_filters": sidecar.get("HardwareFilters"),
            "software_filters": sidecar.get("SoftwareFilters"),
            "reference": sidecar.get("EEGReference"),
            "edf_prefilter": extra_filters}


def openneuro_records(name, folder):
    accession, version = OPENNEURO[name]
    description = json.loads((folder / "dataset_description.json").read_text())
    patients = read_tsv(folder / "participants.tsv")
    if name == "adfd":
        group = {r["participant_id"]: r["Group"].strip().upper() for r in patients}
        paths = sorted(folder.glob("sub-*/eeg/*_task-eyesclosed_eeg.set"))
        label_map = {"A": 0, "F": 1, "C": 2}
        class_names = ["Alzheimer disease", "frontotemporal dementia", "control"]
        note = ("Raw eyes-closed release. Cz common reference in the recording notes; BIDS sidecars "
                "list A1/A2. BIDS software filter description 0.4–50 Hz differs from the "
                "70 Hz acquisition high-frequency filter in the release README.")
        line = 50
    elif name == "unm_pd":
        group = {r["participant_id"]: r["GROUP"].strip().upper() for r in patients}
        if set(group.values()) != {"PD", "CONTROL"} and set(group.values()) != {"PD", "HC"}:
            # The published label field is interpreted explicitly below.
            if not set(group.values()) <= {"PD", "HC", "CONTROL", "CN", "C", "CTL", "CON"}:
                raise ValueError(f"unrecognized diagnostic groups: {set(group.values())}")
        paths = sorted(folder.rglob("*_task-Rest_eeg.set"))
        note = ("Eyes-open rest, BrainVision common Pz reference and AFz ground. "
                "BIDS reports no software filters. Recording duration can exceed the approximately "
                "two-minute rest described by the release.")
    else:
        group = {r["participant_id"]: ("PD" if r["participant_id"].startswith("sub-pd") else "HC")
                 for r in patients}
        paths = sorted(folder.rglob("*_task-rest_eeg.bdf"))
        note = ("Eyes-open rest; both released Parkinson medication sessions are retained. "
                "BioSemi CMS/DRL reference. The release identifies some PD ON exports as EEGLAB "
                "preprocessed. Medication and processing can differ by session and group.")
    if name != "adfd":
        label_map = dict.fromkeys(set(group.values()) - {"PD"}, 0)
        label_map["PD"] = 1
        class_names = ["control", "Parkinson disease"]
        line = 60
    records = []
    for path in paths:
        relative = path.relative_to(folder)
        patient = relative.parts[0]
        session = next((p for p in relative.parts if p.startswith("ses-")), path.stem)
        label = label_map[group[patient]]
        start = 0.0
        if name == "ucsd_pd":
            events = path.with_name(path.name.replace("_eeg.bdf", "_events.tsv"))
            if events.is_file():
                markers = [float(r["onset"]) for r in read_tsv(events) if r.get("value") == "1"]
                if len(markers) == 1:
                    start = markers[0]
        records.append(Recording(path, patient, session, str(label), label, start=start))
    if set(group) != {r.patient for r in records}:
        raise ValueError("release participants and supported recordings disagree")
    info = {"source_url": f"https://openneuro.org/datasets/{accession}/versions/{version}",
            "version": version, "licence": description["License"], "line_hz": line,
            "class_names": class_names, "kind": "rest",
            "release_processing": note, "release_ica": "not documented across all recordings"}
    if name == "adfd":
        info["release_ica"] = "ICA is described for the excluded derivatives, not the raw loader."
        info["cohort_ceiling_hz"] = 50
    return records, info


def rest_edf_records(name, folder):
    if name == "repod":
        records = [Recording(p, p.stem, p.stem, str(int(p.stem.startswith("s"))),
                             int(p.stem.startswith("s"))) for p in sorted(folder.glob("*.edf"))]
        return records, {
            "source_url": "https://doi.org/10.18150/repod.0107441", "version": "1.0",
            "licence": "CC0 1.0", "class_names": ["control", "schizophrenia"], "kind": "rest",
            "line_hz": 50, "release_ica": "not documented",
            "release_processing": "Eyes-closed rest, common reference between Fz and Cz. "
                                  "The EDF headers do not specify a low-pass filter.",
            "cohort_ceiling_hz": 40,
            "frequency_ceiling_basis": "Conservative 40 Hz ceiling from the development PSD, which "
                                       "shows steep attenuation above 40 Hz and a higher-frequency rise "
                                       "beyond the 50 Hz notch.",
        }
    records = []
    for path in sorted(folder.glob("*.edf")):
        match = re.match(r"(H|MDD)\s+S\s*(\d+)\s+(EC|EO)", path.stem, re.IGNORECASE)
        group, patient, state = match.groups()
        label = int(group.upper() == "MDD")
        records.append(Recording(path, f"{group.upper()} S{int(patient)}", state, str(label), label))
    return records, {
        "source_url": "https://doi.org/10.6084/m9.figshare.4244171.v2", "version": "2",
        "licence": "not specified in the Figshare release metadata", "class_names": ["control", "major depressive disorder"],
        "kind": "rest", "line_hz": 50, "release_ica": "not documented for the released EDF exports",
        "release_processing": "Eyes-open and eyes-closed rest; P300 omitted. All copies of shared EDF "
                              "contents were removed. EDF declares HP 0.5 Hz and LP 80 Hz.",
        "cohort_ceiling_hz": 35,
        "frequency_ceiling_basis": "Conservative 35 Hz ceiling based on the development PSD roll-off "
                                   "beginning around 34–35 Hz despite an 80 Hz EDF header low-pass.",
    }


SLEEP_CLASSES = ["W", "N1", "N2", "N3", "REM"]
SLEEP_LABELS = {"Sleep stage W": 0, "Sleep stage 1": 1, "Sleep stage N1": 1,
                "Sleep stage 2": 2, "Sleep stage N2": 2, "Sleep stage 3": 3,
                "Sleep stage N3": 3, "Sleep stage 4": 3, "Sleep stage R": 4}


def sleepedf_identity(filename):
    match = re.fullmatch(r"SC4(\d{2})([12])[0-9A-Z]{2}-PSG\.edf", filename)
    if match is None:
        raise ValueError("unexpected Sleep Cassette PSG filename")
    return match.groups()


def sleep_records(name, folder):
    if name == "sleepedf":
        bouts = folder / "sleep-cassette"
        annotations = {p.name[:7]: p for p in sorted(bouts.glob("*-Hypnogram.edf"))}
        records = []
        for path in sorted(bouts.glob("*-PSG.edf")):
            patient, night = sleepedf_identity(path.name)
            records.append(Recording(path, patient, night, "all", annotation=annotations[path.name[:7]]))
        if len(records) != 153 or len({record.patient for record in records}) != 78:
            raise ValueError("Sleep Cassette must map 153 PSGs to 78 source patients")
        return records, {
            "source_url": "https://physionet.org/content/sleep-edfx/1.0.0/", "version": "1.0.0",
            "licence": "Open Data Commons Attribution License v1.0", "kind": "sleep",
            "class_names": SLEEP_CLASSES, "line_hz": 50, "release_ica": "not documented",
            "channels": ["EEG Fpz-Cz", "EEG Pz-Oz"], "crop_wake_minutes": 30,
            "release_processing": "Sleep Cassette only. Released 100 Hz EEG, with stages 3 and 4 combined. "
                                  "Keep wake within 30 min before first sleep to 30 min after last sleep.",
        }
    records = [Recording(path, path.stem, path.stem, "all", annotation=path.with_name(
                         path.stem + "_sleepscoring.edf"))
               for path in sorted(folder.glob("recordings/SN[0-9][0-9][0-9].edf"))]
    return records, {
        "source_url": "https://physionet.org/content/hmc-sleep-staging/1.1/", "version": "1.1",
        "licence": "Open Data Commons Attribution License v1.0", "kind": "sleep",
        "class_names": SLEEP_CLASSES, "line_hz": 50, "release_ica": "not documented",
        "channels": ["EEG F4-M1", "EEG C4-M1", "EEG O2-M1", "EEG C3-M2"],
        "release_processing": "Mastoid-referenced PSG EEG with released scoring. Three erroneous records removed in v1.1.",
    }


def sleep_starts(record, raw, dropped, crop_wake_minutes=None):
    import mne

    annotations = mne.read_annotations(record.annotation)
    offset = 0.0
    if annotations.orig_time is not None and raw.info["meas_date"] is not None:
        offset = (annotations.orig_time - raw.info["meas_date"]).total_seconds()
    epochs = {}
    for onset, duration, description in zip(annotations.onset, annotations.duration, annotations.description):
        if description not in SLEEP_LABELS:
            dropped["unscored_or_nonstage_annotations"] += 1
            continue
        n = int(round(duration / 30.0))
        if not np.isclose(duration, n * 30.0, atol=0.01):
            raise ValueError("nonintegral sleep stage epoch duration")
        for epoch in range(n):
            start = float(onset + offset + epoch * 30.0)
            if start in epochs:
                raise ValueError("duplicate sleep epoch onset")
            if start < 0 or round((start + 30) * raw.info["sfreq"]) > raw.n_times:
                dropped["scored_epochs_outside_recording"] += 1
                continue
            epochs[start] = SLEEP_LABELS[description]
    if crop_wake_minutes is not None:
        asleep = [time for time, label in epochs.items() if label != 0]
        if asleep:
            padding = crop_wake_minutes * 60
            lo, hi = min(asleep) - padding, max(asleep) + 30 + padding
            outside = [time for time, label in epochs.items() if label == 0 and not lo <= time < hi]
            dropped["scored_wake_epochs_outside_crop"] += len(outside)
            for time in outside:
                del epochs[time]
    starts = np.array(sorted(epochs))
    if len(starts) and np.any(np.diff(starts) < 29.99):
        raise ValueError("overlapping sleep epochs")
    return starts, np.array([epochs[t] for t in starts], dtype=np.int64), None


def helsinki_annotations(folder):
    tables = []
    for expert in "ABC":
        suffix = "A_fixed" if expert == "A" else expert
        path = folder / f"annotations_2017_{suffix}.csv"
        with path.open(newline="", encoding="utf-8-sig") as stream:
            rows = csv.reader(stream)
            headers = next(rows)
            if headers != [str(i) for i in range(1, 80)]:
                raise ValueError("unexpected neonatal annotation columns")
            values = np.array([[int(float(v)) if v.strip() not in ("", "NaN", "nan", "NA") else -1
                                for v in row] for row in rows], dtype=np.int8)
        if not set(np.unique(values)) <= {-1, 0, 1}:
            raise ValueError("nonbinary expert annotation")
        tables.append(values)
    return np.stack(tables)


def neonatal_starts(votes, count, rng, dropped):
    count = min(count, votes.shape[1] // 10)
    votes = votes[:, :count * 10].reshape(3, count, 10)
    complete = (votes >= 0).all(axis=(0, 2))
    # Majority at each second, then any positive consensus second marks the window.
    labels = ((votes == 1).sum(axis=0) >= 2).any(axis=-1).astype(np.int64)
    positive = np.flatnonzero(complete & (labels == 1))
    negative = np.flatnonzero(complete & (labels == 0))
    keep_negative = min(len(negative), 3 * len(positive))
    keep = np.sort(np.r_[positive, rng.choice(negative, size=keep_negative, replace=False)])
    dropped["windows_without_three_annotations"] += int((~complete).sum())
    dropped["nonseizure_windows_above_per_patient_cap"] += len(negative) - keep_negative
    return (keep * 10).astype(float), labels[keep], votes[:, keep].transpose(1, 0, 2).copy()


def helsinki_records(folder, annotations):
    records = []
    for path in sorted(folder.glob("eeg*.edf")):
        patient = path.stem.removeprefix("eeg")
        votes = annotations[:, :, int(patient) - 1]
        group = "consensus_seizure" if np.any((votes == 1).sum(axis=0) >= 2) else "no_consensus_seizure"
        records.append(Recording(path, patient, path.stem, group))
    return records, {
        "source_url": "https://zenodo.org/records/4940267", "version": "4940267", "licence": "CC BY 4.0",
        "kind": "seizure", "class_names": ["non-seizure", "seizure"], "line_hz": 50,
        "release_ica": "not documented", "release_processing": "19-channel NicOne EEG, midline reference.",
        "consensus": "Two of three experts per second; at least one consensus seizure second per 10-second window. "
                     "All three experts must cover all ten seconds. Negatives are capped at three per positive per "
                     "patient, so patients with no retained positive windows contribute zero windows.",
    }


def unpack_propofol(archive, folder):
    with zipfile.ZipFile(archive) as source:
        eligible = []
        for info in source.infolist():
            path = PurePosixPath(info.filename)
            if (len(path.parts) == 2 and path.parts[0] == "Sedation-RestingState"
                    and (path.suffix in (".set", ".fdt") or path.name == "datainfo.mat")):
                safe_path(folder, info.filename)
                if stat.S_ISLNK(info.external_attr >> 16):
                    raise ValueError("archive contains a symbolic link")
                eligible.append(info)
        if len(eligible) != 161 or sum(info.file_size for info in eligible) > 8_000_000_000:
            raise ValueError("unexpected Cambridge archive inventory")
        folder.mkdir(mode=0o700, exist_ok=False)
        paths = set()
        for info in eligible:
            target = safe_path(folder, info.filename)
            if target in paths:
                raise ValueError("duplicate archive member")
            paths.add(target)
            target.parent.mkdir(exist_ok=True)
            with source.open(info) as stream, target.open("xb") as output:
                shutil.copyfileobj(stream, output, 1 << 20)
    return folder / "Sedation-RestingState"


def propofol_records(folder):
    from scipy.io import loadmat

    extracted = unpack_propofol(folder / "sedation-restingstate.zip", folder / "extracted")
    table = loadmat(extracted / "datainfo.mat", simplify_cells=True)["datainfo"]
    paths = {path.stem: path for path in extracted.glob("*.set")}
    records = []
    for dataset, state, concentration, _, _ in table:
        candidate = dataset.removesuffix(".set").strip()
        path = paths.pop(candidate)
        match = re.match(r"^(\d+)-", candidate)
        if match is None or int(state) not in (1, 2, 3, 4):
            raise ValueError("invalid Cambridge patient or state")
        records.append(Recording(path, match[1], str(int(state)), "all", int(state) - 1,
                                 concentration=float(concentration)))
    by_patient = defaultdict(list)
    for record in records:
        by_patient[record.patient].append(record.label)
    if paths or len(by_patient) != 20 or any(sorted(states) != [0, 1, 2, 3] for states in by_patient.values()):
        raise ValueError("expected 20 Cambridge participants with one recording for each state")
    return records, {
        "source_url": "https://doi.org/10.17863/CAM.68959", "version": "Cambridge archive c3829349",
        "licence": "CC BY 2.0 UK", "line_hz": None, "kind": "sedation",
        "class_names": ["baseline", "mild sedation", "moderate sedation", "recovery"],
        "cohort_ceiling_hz": 40,
        "release_ica": "ICA is not reported by the authors.",
        "release_processing": "Released as cleaned, preselected 10 s epochs, 250 Hz, 0.5–45 Hz, "
                              "91 EEG channels, and average reference. The authors baseline-corrected each epoch, "
                              "flagged high-variance channels and epochs for visual rejection, and used "
                              "spherical-spline channel interpolation. Bipolar subtraction cancels the "
                              "common reference. Rejected epochs are absent from the archive.",
        "concentration": {"file": "concentration.npy", "units": "microgram/litre",
                          "source": "measured blood plasma concentration from datainfo.mat"},
    }


def propofol_resample(epochs):
    half = epochs.shape[-1] // 2
    padded = np.pad(epochs, ((0, 0), (0, 0), (half, half)), mode="reflect", reflect_type="odd")
    return resample(padded, 250.0)[:, :, 1000:3000]


def propofol_windows(record, test, verify):
    import h5py

    def hdf_text(value):
        return "".join(chr(int(c)) for c in np.asarray(value).ravel())

    external = record.path.with_suffix(".fdt")
    with h5py.File(record.path, "r") as store:
        eeg = store["EEG"]
        rate, points, nchan, n = (int(np.asarray(eeg[k]).item()) for k in ("srate", "pnts", "nbchan", "trials"))
        if rate != 250 or points != 2500 or nchan != 91 or n <= 0:
            raise ValueError("unexpected Cambridge epoch or channel dimensions")
        if hdf_text(eeg["data"]) != external.name or hdf_text(eeg["datfile"]) != external.name:
            raise ValueError("EEGLAB data pointer does not match adjacent archive member")
        labels = [hdf_text(store[ref]) for ref in eeg["chanlocs"]["labels"][:].ravel()]
    left, right = bipolar_indices(labels)
    if external.stat().st_size != 4 * n * points * nchan:
        raise ValueError("Cambridge binary EEG length differs from its SET header")
    native = np.fromfile(external, dtype="<f4").reshape(n, points, nchan).transpose(0, 2, 1)
    pairs = native[:, left] - native[:, right]
    if not np.isfinite(pairs).all():
        raise ExcludeRecording("nonfinite Cambridge epochs")
    rows = propofol_resample(pairs)
    flags = np.full(rows.shape[:2], 255 if test else 0, dtype=np.uint8)
    acquisition_info = None
    if not test:
        for i, epoch in enumerate(native):
            flat, clip = native_flags(epoch, [0], points)
            bipolar_flat, _ = native_flags(pairs[i], [0], points)
            flags[i] = ((flat[:, left] | flat[:, right] | bipolar_flat)[0].astype(np.uint8)
                        + 2 * (clip[:, left] | clip[:, right])[0].astype(np.uint8))
        acquisition_info = {"rate_hz": 250, "highpass_hz": .5, "lowpass_hz": 45, "reference": "average"}
        if verify is not None and not verify:
            old = abs(np.fft.rfft(pairs[0], axis=-1)) / 2500
            new = abs(np.fft.rfft(rows[0], axis=-1)) / 2000
            before = old[:, 5:451]
            after = new[:, 5:451]
            change = float(np.linalg.norm(after - before) / np.linalg.norm(before))
            if change > 0.02:
                raise ValueError("Cambridge passband resampling verification exceeded 2%")
            verify.update({"range_hz": [0.5, 45.0], "relative_fft_magnitude_change": change,
                           "part": "development", "n_epochs": 1})
    return rows, np.full(n, record.label, dtype=np.int64), flags, None, acquisition_info, list(TUH)


def recording_windows(name, record, info, test, annotations, rng, dropped):
    raw = read_raw(record.path)
    rate = float(raw.info["sfreq"])
    width = 30 if info["kind"] == "sleep" else 10
    if info["kind"] == "sleep":
        names = info["channels"]
        try:
            picks = [raw.ch_names.index(c) for c in names]
        except ValueError as error:
            raise ExcludeRecording("missing released EEG derivation") from error
        pairs = None
        starts, labels, votes = sleep_starts(record, raw, dropped, info.get("crop_wake_minutes"))
    else:
        pairs = bipolar_indices(raw.ch_names)
        picks = np.unique(pairs).tolist()
        positions = {c: i for i, c in enumerate(picks)}
        pairs = np.array([[positions[c] for c in row] for row in pairs])
        names = list(TUH)
        duration = min(record.stop or raw.n_times / rate, raw.n_times / rate) - record.start
        n = max(0, int(np.floor(duration / width + 1e-9)))
        dropped["recordings_with_partial_tail"] += int(duration % width > 1 / rate)
        if name == "helsinki":
            starts, labels, votes = neonatal_starts(annotations[:, :, int(record.patient) - 1],
                                                    n, rng, dropped)
        else:
            chosen = select_windows(n, 60 if info["kind"] == "rest" else None)
            dropped["windows_above_rest_cap"] += n - len(chosen)
            starts = record.start + chosen * width
            labels = np.full(len(chosen), record.label, dtype=np.int64)
            votes = None
    if not len(starts):
        raise ExcludeRecording("zero windows after window and label rules")
    native = raw.get_data(picks=picks, units="uV")
    raw.close()
    if not np.isfinite(native).all():
        raise ExcludeRecording("nonfinite samples in required channels")
    recording_info = None
    if test:
        flags = np.full((len(starts), len(names)), 255, dtype=np.uint8)
    else:
        channels = [raw.ch_names[k] for k in picks]
        calibration = edf_calibration(record.path)
        recording_info = acquisition(raw, record.path, channels, calibration)
        rails = np.array([calibration.get(c, (None, ""))[0] or (-np.inf, np.inf) for c in channels])
        flat, clip = native_flags(native, np.rint(starts * rate).astype(int), round(width * rate), rails)
        if pairs is not None:
            a, b = pairs
            bipolar_flat, _ = native_flags(native[a] - native[b], np.rint(starts * rate).astype(int),
                                           round(width * rate))
            flat = flat[:, a] | flat[:, b] | bipolar_flat
            clip = clip[:, a] | clip[:, b]
        flags = flat.astype(np.uint8) + 2 * clip.astype(np.uint8)
    data = preprocess(native, rate, info["line_hz"])
    if pairs is not None:
        a, b = pairs
        data = data[a] - data[b]
    start_samples = np.rint(starts * FS).astype(int)
    rows = np.empty((len(start_samples), len(names), width * FS), dtype=np.float32)
    for i, start in enumerate(start_samples):
        rows[i] = data[:, start:start + width * FS]
    return rows, labels, flags, votes, recording_info, names


def source_inventory(folder, receipt):
    # Indexed paths are deliberate so published cohort metadata need not carry original patient IDs.
    return [{"sha256": sha, "bytes": safe_path(folder, filename).stat().st_size}
            for filename, sha in sorted(receipt["sha256"].items())]


def dataset_counts(labels, patients, split, class_names):
    counts = {}
    for part, key in enumerate(("development", "test")):
        counts[key] = {}
        for label, description in enumerate(class_names):
            mask = (labels == label) & (split == part)
            counts[key][description] = {"windows": int(mask.sum()),
                                        "patients": int(len(np.unique(patients[mask])))}
    if np.intersect1d(patients[split == 0], patients[split == 1]).size:
        raise ValueError("patient appears in both splits")
    return counts


def qa(folder, rows, labels, flags, split, info):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rng = np.random.default_rng(SEED)
    dev = np.flatnonzero(split == 0)
    if not len(dev):
        raise ValueError("no development data for QA")
    sample = np.sort(rng.choice(dev, size=min(len(dev), 384), replace=False))
    selected = rows[sample]
    amplitude = np.percentile(np.abs(selected), (50, 99))
    freq, psd = signal.welch(selected, fs=FS, nperseg=FS * 2, axis=-1)
    avg = np.median(psd, axis=(0, 1))
    view = (freq > 0) & (freq <= 90)
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.semilogy(freq[view], np.maximum(avg[view], np.finfo(float).tiny), color="tab:blue")
    upper = info["usable_upper_frequency_hz"]
    ax.axvline(upper, color="tab:orange", linestyle="--", label=f"Usable ceiling {upper:g} Hz")
    ax.set(xlabel="Frequency (Hz)", ylabel="Median PSD (µV²/Hz)", xlim=(0, 90))
    ax.legend()
    fig.tight_layout()
    fig.savefig(folder / "spectrum.png", dpi=150)
    plt.close(fig)
    np.savez(folder / "development_spectrum.npz", frequency_hz=freq[view], median_psd_uv2_per_hz=avg[view])
    for i, cls in enumerate(info["class_names"]):
        candidates = dev[labels[dev] == i]
        if not len(candidates):
            continue
        example = rows[rng.choice(candidates)]
        fig, axes = plt.subplots(len(example), 1, figsize=(10, max(3, len(example) * .4)), sharex=True,
                                 squeeze=False)
        t = np.arange(example.shape[-1]) / FS
        for ax, channel, values in zip(axes[:, 0], info["channel_names"], example):
            ax.plot(t, values, lw=.45)
            ax.set_ylabel(channel, rotation=0, labelpad=36, fontsize=7)
        axes[-1, 0].set_xlabel("Seconds")
        fig.suptitle(f"{cls} · development example (µV)")
        fig.tight_layout()
        fig.savefig(folder / f"example_{i}.png", dpi=150)
        plt.close(fig)
    f = flags[dev]
    flat = (f & 1) != 0
    clipped = (f & 2) != 0
    return {"part": "development", "windows_sampled_for_amplitude_and_psd": len(sample),
            "absolute_amplitude_median_uv": float(amplitude[0]),
            "absolute_amplitude_p99_uv": float(amplitude[1]),
            "channel_windows_flat_share": float(flat.mean()),
            "channel_windows_possible_clip_share": float(clipped.mean()),
            "windows_with_flat_share": float(flat.any(axis=-1).mean()),
            "windows_with_possible_clip_share": float(clipped.any(axis=-1).mean()),
            "flat_threshold_uv_pkpk": 0.1,
            "clip_flag": "EDF/BDF physical rail hit when header calibration is available, or at "
                         "least three repeated native samples at a nonflat electrode's window extremum. "
                         "Quantization can produce false positives."}


def save_expert_agreement(folder, votes):
    """Store whether the three valid expert labels agree in each retained second."""
    unanimity = np.all(votes == votes[:, :1, :], axis=1).astype(np.uint8)
    path = folder / "expert_agreement.npy"
    np.save(path, unanimity, allow_pickle=False)
    return {"votes_file": "expert_votes.npy", "votes_axes": ["window", "expert A/B/C", "second"],
            "votes_values": "1 seizure, 0 non-seizure", "agreement_file": path.name,
            "agreement_axes": ["window", "second"], "agreement_values": "1 unanimous, 0 split"}


def pack(stage, output, entries, info, test_patients, dropped, excluded):
    stage.mkdir(exist_ok=True)
    total = sum(e["windows"] for e in entries)
    if total == 0:
        raise ValueError(f"zero exportable windows; counts: {dict(dropped)}; excluded: {dict(excluded)}")
    shape = (total, len(info["channel_names"]), FS * info["window_seconds"])
    if shape[0] * shape[1] * shape[2] * 8 > BUDGET:
        raise ValueError("staged and final signals would exceed storage budget")
    patient_codes = {p: i for i, p in enumerate(sorted({e["record"].patient for e in entries}))}
    arrays = {
        "signals": np.lib.format.open_memmap(stage / "signals.npy", mode="w+", dtype=np.float32, shape=shape),
        "channel_flags": np.lib.format.open_memmap(stage / "channel_flags.npy", mode="w+",
                                                   dtype=np.uint8, shape=shape[:2]),
    }
    labels = np.empty(total, dtype=np.int64)
    pat = np.empty_like(labels)
    session = np.empty_like(labels)
    split = np.empty(total, dtype=np.uint8)
    offset = 0
    session_codes = {}
    concentration = np.empty(total, dtype=np.float32) if info["kind"] == "sedation" else None
    if info["kind"] == "seizure":
        arrays["expert_votes"] = np.lib.format.open_memmap(stage / "expert_votes.npy", mode="w+",
                                                           dtype=np.int8, shape=(total, 3, 10))
    for entry in entries:
        record = entry["record"]
        end = offset + entry["windows"]
        rows = slice(offset, end)
        with np.load(entry["file"], allow_pickle=False) as piece:
            for key, array in arrays.items():
                array[rows] = piece[key]
            labels[rows] = piece["labels"]
        pat[rows] = patient_codes[record.patient]
        sid = (record.patient, record.session)
        session[rows] = session_codes.setdefault(sid, len(session_codes))
        split[rows] = record.patient in test_patients
        if concentration is not None:
            concentration[rows] = record.concentration
        offset = end
    for key, array in (("labels", labels), ("patient", pat), ("session", session), ("split", split)):
        np.save(stage / f"{key}.npy", array, allow_pickle=False)
    if concentration is not None:
        np.save(stage / "concentration.npy", concentration, allow_pickle=False)
        info["concentration"]["missing_windows"] = int((~np.isfinite(concentration)).sum())
    for array in arrays.values():
        array.flush()
    if info["kind"] == "seizure":
        info["expert_agreement"] = save_expert_agreement(stage, arrays["expert_votes"])
    info["counts"] = dataset_counts(labels, pat, split, info["class_names"])
    info["n_sessions"] = len(session_codes)
    info["n_patients"] = len(patient_codes)
    info["drop_counts"] = dict(dropped)
    info["excluded_recording_reasons"] = dict(excluded)
    info["output_arrays"] = {p.name: {"sha256": digest(p), "bytes": p.stat().st_size}
                             for p in sorted(stage.glob("*.npy"))}
    info["qa"] = qa(stage, arrays["signals"], labels, arrays["channel_flags"], split, info)
    save_json(stage / "meta.json", info)
    if output.exists():
        raise FileExistsError(output)
    stage.rename(output)
    print(f"{output.name}: verified {total} windows from {len(patient_codes)} patients", flush=True)


def convert(root, name):
    folder = root / "_sources" / name
    output = root / name
    if output.exists():
        raise FileExistsError(output)
    receipt = json.loads((folder / "_release.json").read_text())
    annotations = None
    if name in OPENNEURO:
        records, info = openneuro_records(name, folder)
    elif name in ("hmc", "sleepedf"):
        records, info = sleep_records(name, folder)
    elif name == "propofol":
        records, info = propofol_records(folder)
    elif name == "helsinki":
        annotations = helsinki_annotations(folder)
        records, info = helsinki_records(folder, annotations)
    else:
        records, info = rest_edf_records(name, folder)
    if not records:
        raise ValueError("no eligible source records in release")
    groups = {}
    for record in records:
        if groups.setdefault(record.patient, record.group) != record.group:
            raise ValueError("patient assigned to more than one diagnostic stratum")
    test_patients = split_patients(name, groups)
    # Conversion uses test waveforms only to create required output arrays. QA excludes them.
    info.update({"dataset": name, "format": "float32 [window, channel, sample], microvolts",
                 "sample_rate_hz": FS, "window_seconds": 30 if info["kind"] == "sleep" else 10,
                 "montage": "released EEG derivations" if info["kind"] == "sleep" else "TUH bipolar",
                 "legacy_electrode_map": ALIASES, "source_files": source_inventory(folder, receipt),
                 "filters": {"highpass_hz": 0.3, "notch_hz": info["line_hz"],
                             "phase": "zero", "resample": "Kaiser polyphase anti-alias",
                             "applied_before_windowing": True, "atlas_ica": False},
                 "units_conversion": "MNE physical EEG data converted to µV using source headers",
                 "split_rule": "hash name:source_patient_id; strictly below linear 30th percentile "
                               "within diagnosis, or one cohort stratum for sleep and sedation",
                 "random_seed": SEED,
                 "channel_flags": "0 normal, bit 0 flat, bit 1 possible clipping, 255 test (no QA)",
                 "test_waveform_qa": False})
    if name == "sleepedf":
        info["filters"]["notch_hz"] = None
        info["filters"]["notch_omission_reason"] = "50 Hz line frequency is the native Nyquist."
    if name == "propofol":
        info["filters"] = {"additional_highpass_hz": None, "additional_notch_hz": None,
                           "resample": "250 to 200 Hz polyphase 4/5, odd reflection by half an epoch "
                                       "on each side and crop to 10 s", "atlas_ica": False}
        info["units_conversion"] = "Released EEGLAB float32 FDT samples in microvolts."
        info["resample_verification"] = {}
    stage_root = root / "_work" / name
    stage_root.mkdir(parents=True, exist_ok=False)
    dropped = Counter(receipt["excluded"])
    excluded = Counter()
    acq = {}
    entries = []
    rng = np.random.default_rng(SEED)
    for i, record in enumerate(records):
        held_out = record.patient in test_patients
        try:
            if name == "propofol":
                rows, labels, flags, votes, acquisition_info, names = propofol_windows(
                    record, held_out, info["resample_verification"])
            else:
                rows, labels, flags, votes, acquisition_info, names = recording_windows(
                    name, record, info, held_out, annotations, rng, dropped)
        except ExcludeRecording as error:
            excluded[str(error)] += 1
            continue
        if info.get("channel_names", names) != names:
            raise ValueError("output channel ordering changed")
        info["channel_names"] = names
        encoded = json.dumps(acquisition_info, sort_keys=True)
        if not held_out:
            acq[encoded] = acq.get(encoded, 0) + 1
        piece = stage_root / f"{i:05d}.npz"
        dataset = {"signals": rows, "labels": labels, "channel_flags": flags}
        if votes is not None:
            dataset["expert_votes"] = votes
        np.savez(piece, **dataset)
        entries.append({"file": piece, "record": record, "windows": len(labels)})
        if i % 20 == 0:
            print(f"{name}: {i + 1}/{len(records)} records visited", flush=True)
    info["original_acquisition_development"] = [dict(json.loads(k), recordings=v) for k, v in sorted(acq.items())]
    upper = [min(v["rate_hz"] * 0.45, v["lowpass_hz"] or 90)
             for v in info["original_acquisition_development"]]
    info["usable_upper_frequency_hz"] = min([90, info.get("cohort_ceiling_hz", 90), *upper])
    info.setdefault("frequency_ceiling_basis", "Lowest documented development acquisition low-pass, "
                    "90% of the lowest native Nyquist, and 90 Hz output ceiling.")
    pack(stage_root / "packed", output, entries, info, test_patients, dropped, excluded)
    shutil.rmtree(stage_root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dataset")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fetch-only", action="store_true")
    mode.add_argument("--convert-only", action="store_true")
    args = parser.parse_args()
    if not args.convert_only:
        fetch_release(args.dataset, args.root / "_sources" / args.dataset)
    if not args.fetch_only:
        convert(args.root, args.dataset)


if __name__ == "__main__":
    main()
