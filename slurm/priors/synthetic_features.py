"""Create a deterministic smoke-only TUEV feature fixture next to the study."""
import json
import os
import sys
from pathlib import Path

import numpy as np


def main(root):
    if root.resolve() != Path("/scratch/zz5070/CFM4EEG-priors-20261209/synthetic-features"):
        raise ValueError("Expected the separate synthetic-features directory")
    folder = root / "tuev"
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261209)
    for split in ("train", "val"):
        source = Path(os.environ["PACLOCK_PROC"]) / "processed/tuev" / f"{split}_signals.npy"
        n, c, _ = np.load(source, mmap_mode="r").shape
        array = rng.standard_normal((n, c, 16), dtype=np.float32)
        path = folder / f"{split}_frequency.npy"
        tmp = folder / f".{split}-{os.getpid()}.npy"
        np.save(tmp, array)
        tmp.replace(path)
        if split == "train":
            stats = {k: getattr(array, k)(axis=(0, 1), dtype=np.float64).tolist()
                     for k in ("mean", "std")}
    tmp = folder / f".norm-{os.getpid()}.json"
    tmp.write_text(json.dumps({"families": {"frequency": stats}}))
    tmp.replace(folder / "norm.json")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
