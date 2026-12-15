"""Private train/validation signal controls for the IIIC waveform contrasts.

Replay the v6 per-channel extractor on every permitted window. Keep the pinned
v6 summary columns, but compute homologous differences before imputation.
"""
import argparse
import json
import os
import platform
import time
from pathlib import Path

import numpy as np
import scipy

if __package__:
    from . import v6_atlas_features as vf
else:
    import v6_atlas_features as vf


PLAN_SHA = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
ATLAS_SHA = "6e5d4f9d2ac53e03d94a8eb99df3a21eb9f70200c1d7e6c2906bcd0add3baad3"
# preprocessing/iiic.py and paclock_bench/models/paclock/montage.py _BIPOLAR_16.
LEADS = ("FP1-F7", "F7-T3", "T3-T5", "T5-O1", "FP2-F8", "F8-T4", "T4-T6", "T6-O2",
         "FP1-F3", "F3-C3", "C3-P3", "P3-O1", "FP2-F4", "F4-C4", "C4-P4", "P4-O2")
PAIRS = tuple((i, i + 4) for i in (0, 1, 2, 3, 8, 9, 10, 11))


def pinned(path, expected):
    digest = vf.sha(path)
    vf.require(digest == expected, f"SHA-256 mismatch for {path.name}")
    return digest


def extract(raw):
    """Use the original 10 s, 200 Hz, 16-lead float32 cache without reordering."""
    vf.require(raw.shape[1:] == (16, 2000) and raw.dtype == np.float32, "Signal contract")
    x = np.empty((len(raw), 16, 19), np.float32)
    flat = np.empty((len(raw), 16), bool)
    for start in range(0, len(raw), 32):
        batch = raw[start:start + 32]
        vf.require(np.isfinite(batch).all(), "Nonfinite signal")
        flat[start:start + 32] = np.ptp(batch, axis=-1) == 0
        x[start:start + 32] = vf.extract(batch, "iiic")
        if (start + 32) % 4096 == 0:
            print(f"Extracted {start + 32}/{len(raw)}", flush=True)
    return x, flat


def lateral(x, flat):
    """Band-major: 8 delta pairs, then 8 beta. Unavailable pairs stay NaN."""
    left, right = zip(*PAIRS)
    bad = flat[:, left] | flat[:, right]
    columns = []
    for index in (0, 3):
        logp = x[:, :, index].astype(np.float64)
        with np.errstate(invalid="ignore"):
            diff = np.abs(logp[:, left] - logp[:, right])
        diff[bad | ~np.isfinite(diff)] = np.nan
        columns.append(diff)
    return np.concatenate(columns, axis=1)


def train_median(x):
    """Original v6 rule: one median per descriptor across training rows and leads."""
    medians = []
    for col in x.transpose(2, 0, 1):
        valid = col[np.isfinite(col)]
        vf.require(valid.size, "No valid training data for descriptor")
        medians.append(np.median(valid))
    return np.array(medians, np.float32)


def summaries(x, medians):
    missing = (~np.isfinite(x)).sum(axis=(0, 1)).tolist()
    pooled = np.empty((len(x), 114), np.float64)
    for i in range(0, len(x), 2048):
        part = x[i:i + 2048]
        filled = np.where(np.isfinite(part), part, medians)
        pooled[i:i + 2048, :96] = vf.summarize(filled[..., :16].copy())
        pooled[i:i + 2048, 96:] = vf.summarize(filled[..., 16:].copy())
    return pooled, missing


def check_summary(actual, original):
    vf.require(original.shape == actual.shape and original.dtype == np.float64, "Summary contract")
    vf.require(np.isfinite(original).all(), "Nonfinite cached summary")
    vf.require(np.allclose(actual, original, atol=1e-7, rtol=1e-6), "v6 summary replay failed")
    return float(np.max(np.abs(actual - original)))


def process(split, data, atlas_dir, expected, out, medians):
    vf.require(split in ("train", "val"), "Only train/val are permitted")
    vf.require((split == "train") == (medians is None), "Imputation must be fitted on train")
    paths = {k: data / f"{split}_{k}.npy" for k in ("signals", "labels")}
    hashes = {p.name: pinned(p, expected["source_sha256"][p.name]) for p in paths.values()}
    summary_file = atlas_dir / f"{split}_summaries.npy"
    hashes[summary_file.name] = pinned(summary_file, expected["summary_sha256"])
    raw = np.load(paths["signals"], mmap_mode="r")
    labels = np.load(paths["labels"])
    vf.require(len(raw) == expected["n"] and labels.shape == (len(raw),)
               and labels.dtype == np.int64, "Window count, label shape or dtype mismatch")
    counts = {str(i): int(c) for i, c in enumerate(np.bincount(labels))}
    vf.require(counts == expected["counts"], "Unexpected label histogram")
    original = np.load(summary_file, mmap_mode="r")
    x, flat = extract(raw)
    lr = lateral(x, flat)
    if medians is None:
        medians = train_median(x)
    pooled, missing = summaries(x, medians)
    vf.require(missing == expected["missing_by_feature"], "Descriptor missingness changed")
    error = check_summary(pooled, original)
    arrays = dict(spectrum=original[:, :96], lateral=lr, mi=original[:, 96:102],
                  flat=flat.any(1), labels=labels)
    outputs = {}
    for name, array in arrays.items():
        path = out / f"{split}_{name}.npy"
        with path.open("xb") as f:
            np.save(f, array, allow_pickle=False)
        outputs[path.name] = vf.sha(path)
    report = dict(n=len(raw), counts=counts, flat_channels=int(flat.sum()),
                  flat_windows=int(flat.any(1).sum()), missing_by_feature=missing,
                  lateral_missing=np.isnan(lr).sum(axis=0).tolist(),
                  summary_columns_checked=pooled.shape[1], summary_max_abs_error=error,
                  summary_exact=bool(np.array_equal(pooled, original)),
                  shapes={name: list(array.shape) for name, array in arrays.items()})
    print(split, report, flush=True)
    return medians, hashes, outputs, report


def run(data, atlas_dir, atlas_report, plan, out):
    start = time.monotonic()
    hashes = {plan.name: pinned(plan, PLAN_SHA), atlas_report.name: pinned(atlas_report, ATLAS_SHA)}
    source = json.loads(atlas_report.read_text())["datasets"]["iiic"]["inputs"]
    extractor = Path(vf.__file__)
    hashes[extractor.name] = pinned(extractor, source["code"])
    manifest = data / "manifest.json"
    hashes[manifest.name] = pinned(manifest, source["manifest"])
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    labels, outputs, reports = {}, {}, {}
    medians = None
    for split in ("train", "val"):
        medians, inputs, files, reports[split] = process(
            split, data, atlas_dir, source["splits"][split], out, medians)
        hashes.update(inputs)
        labels[split] = inputs[f"{split}_labels.npy"]
        outputs.update(files)
    receipt = dict(
        status="passed", dataset="iiic", splits=reports, input_sha256=hashes,
        output_sha256=outputs, label_sha256=labels, manifest_sha256=hashes[manifest.name],
        plan_sha256=PLAN_SHA, script_sha256=vf.sha(__file__), extractor_sha256=source["code"],
        source_bundle_sha256=os.environ.get("IIIC_SOURCE_SHA256"),
        job_id=os.environ.get("SLURM_JOB_ID"), wall_seconds=time.monotonic() - start,
        python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
        spectrum="v6 columns 0:96", mi="v6 columns 96:102 (delta-beta Tort MI, 18 bins)",
        imputation="v6 per-descriptor training window x lead median before pooling",
        train_medians=medians.tolist(),
        lateral="abs(log P_left - log P_right), natural log of summed squared raw rFFT "
                "magnitudes, [0.5,4) then [13,30) Hz, 200 Hz, uV/100. NaN for missing pairs.",
        flat="at least one lead has peak-to-peak range zero over the full 10 s",
        montage="LL/RL/LP/RP per preprocessing/iiic.py and montage.py _BIPOLAR_16",
        pairs=[dict(indices=[i, j], leads=[LEADS[i], LEADS[j]]) for i, j in PAIRS],
        subject_mapping="Unavailable. Retained split membership lists do not map rows.")
    vf.write_json(out / "receipt.json", receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "atlas-dir", "atlas-report", "plan", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    run(**vars(parser.parse_args()))
