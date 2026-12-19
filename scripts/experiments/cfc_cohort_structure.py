"""Create private shards of Siena descriptors, without any target imputation."""
import sys
from pathlib import Path

import numpy as np

import cfc_structure_features as sf
import v6_atlas_features as vf
from cfc_cohort_data import montage, batches

STEP = 5000


def extract(root, k):
    folder = root / "data/processed/siena"
    manifest, left, right = montage(root, folder)
    total = sum(s["n_windows"] for s in manifest["splits"].values())
    a, b = k * STEP, min((k + 1) * STEP, total)
    vf.require(0 <= a < b, (k, total))
    output = np.empty((b - a, 16, len(sf.NAMES)), dtype="f4")
    i = offset = 0
    for split in vf.SPLITS:
        raw = np.load(folder / f"{split}_signals.npy", mmap_mode="r")
        rows = raw[max(0, a - offset):max(0, b - offset)]
        for x in batches(rows, left, right, size=16):
            block = sf.extract(x, "tusz", start=a + i, seed=1219)
            output[i:i + len(x)] = np.stack([block[name] for name in sf.NAMES], -1)
            i += len(x)
        offset += len(raw)
    vf.require(i == b - a, "partial split")
    p = Path(f"structure-{k}.npy")
    np.save(p, output)
    vf.write_json(p.with_suffix(".json"), dict(a=a, b=b, sha=vf.sha(p), names=sf.NAMES,
                                                code=vf.sha(sf.__file__)))


if __name__ == "__main__":
    extract(Path(sys.argv[1]), int(sys.argv[2]))
