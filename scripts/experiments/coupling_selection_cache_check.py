"""Can TUEV windows be added to TUSZ windows? Compare the two caches.

Plan: experiments/audits/coupling-selection-plan-20261214.md. Required before
the artifact-augmentation arm (S1) and the artifact-injection test: both
caches must store the same channels in the same order, at the same sampling
rate, with the same filter and the same amplitude normalization. Reads the
manifests and a fixed random sample of TRAIN windows only; exits 1 on any
mismatch.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

SEED, SAMPLE = 20261214, 2000
MUST_MATCH = ("channels", "sample_rate", "band", "notch", "normalization", "channel_ref_suffix")
ARTIFACT_LABELS = (3, 4)   # TUEV EYEM, ARTF


def protocol(root: Path) -> dict:
    return json.loads((root / "manifest.json").read_text())["protocol"]


def amplitude(signals, rows) -> dict:
    """Per-channel standard deviation over a fixed sample of windows."""
    x = np.stack([signals[i] for i in np.sort(rows)]).astype(np.float64)
    per_channel = x.std(axis=(0, 2))
    return dict(windows=len(rows), std_per_channel=per_channel.tolist(), std=float(x.std()),
                median_window_std=float(np.median(x.std(axis=(1, 2)))),
                abs_p99=float(np.percentile(np.abs(x), 99)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("processed", type=Path, help="directory holding tuev/ and tusz/")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tuev, tusz = args.processed / "tuev", args.processed / "tusz"
    a, b = protocol(tuev), protocol(tusz)
    fields = {k: dict(tuev=a.get(k), tusz=b.get(k), same=a.get(k) == b.get(k)) for k in MUST_MATCH}
    x_tuev = np.load(tuev / "train_signals.npy", mmap_mode="r")
    x_tusz = np.load(tusz / "train_signals.npy", mmap_mode="r")
    y_tuev = np.load(tuev / "train_labels.npy")
    shapes = dict(tuev=list(x_tuev.shape), tusz=list(x_tusz.shape), dtype=[str(x_tuev.dtype), str(x_tusz.dtype)],
                  fits=bool(x_tuev.shape[1] == x_tusz.shape[1] and x_tuev.shape[2] <= x_tusz.shape[2]
                            and x_tuev.dtype == x_tusz.dtype))
    rng = np.random.default_rng(SEED)
    bank = np.flatnonzero(np.isin(y_tuev, ARTIFACT_LABELS))
    stats = dict(
        tusz_train=amplitude(x_tusz, rng.choice(len(x_tusz), min(SAMPLE, len(x_tusz)), replace=False)),
        tuev_train=amplitude(x_tuev, rng.choice(len(x_tuev), min(SAMPLE, len(x_tuev)), replace=False)),
        tuev_train_artifact_bank=amplitude(x_tuev, rng.choice(bank, min(SAMPLE, len(bank)), replace=False)),
    )
    stats["bank_over_tusz_median_window_std"] = (
        stats["tuev_train_artifact_bank"]["median_window_std"] / stats["tusz_train"]["median_window_std"])
    passed = all(v["same"] for v in fields.values()) and shapes["fits"]
    report = dict(
        passed=passed, fields=fields, shapes=shapes, amplitude=stats,
        bank=dict(labels=list(ARTIFACT_LABELS), split="train", windows=int(len(bank))),
        manifest_sha256={r.name: hashlib.sha256((r / "manifest.json").read_bytes()).hexdigest() for r in (tuev, tusz)},
        sample=dict(seed=SEED, windows=SAMPLE, split="train"),
        note="Amplitude statistics are descriptive; pass/fail uses the manifest fields and shapes only.",
    )
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: report[k] for k in ("passed", "fields", "shapes")}, indent=2))
    print("bank/TUSZ median window std:", round(stats["bank_over_tusz_median_window_std"], 3))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
