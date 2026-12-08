"""Train-normalized channel features in preprocessed window (or flattened epoch) order."""
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from ..paths import expand


FAMILIES = ("frequency", "time_domain", "time_frequency", "complexity",
            "cross_frequency", "cross_channel")


def split_derangement(n, split):
    """A fixed permutation within a split, shared by all families and run seeds."""
    if n < 2:
        raise ValueError("Shuffled priors require at least two windows per split")
    digest = hashlib.sha256(f"CFM4EEG-priors-20261209/{split}".encode()).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    indices = np.arange(n)
    while True:
        perm = rng.permutation(n)
        if (perm != indices).all():
            return perm


class PriorRows:
    def __init__(self, cfg, dataset, split, signals_shape):
        family = cfg["family"]
        if family not in FAMILIES:
            raise ValueError(f"Unknown prior family: {family!r}")
        shuffle = cfg.get("shuffle", False)
        if not isinstance(shuffle, bool):
            raise ValueError("prior_features.shuffle must be a boolean")
        root = Path(expand(cfg["root"])) / dataset
        self.path = root / f"{split}_{family}.npy"
        self.array = np.load(self.path, mmap_mode="r")
        if (len(signals_shape) != 3 or self.array.ndim != 3
                or self.array.shape[:2] != signals_shape[:2]
                or self.array.dtype != np.float32):
            raise ValueError(f"Prior layout mismatch: {self.path} {self.array.shape} "
                             f"{self.array.dtype} for flattened signals {signals_shape}")
        self.width = self.array.shape[2]
        stats = json.loads((root / "norm.json").read_text())["families"][family]
        self.mean = np.asarray(stats["mean"], dtype=np.float32)
        std = np.asarray(stats["std"], dtype=np.float32)
        if (not self.width or self.mean.shape != (self.width,) or std.shape != (self.width,)
                or not np.isfinite(self.mean).all() or not np.isfinite(std).all()
                or (std < 0).any()):
            raise ValueError(f"Invalid normalization statistics for {family}")
        self.std = np.where(std < 1e-8, np.float32(1), std)
        self.pairing = split_derangement(len(self.array), split) if shuffle else None

    def __getstate__(self):
        # Spawned DataLoader workers must reopen the file rather than pickle its payload.
        return {**self.__dict__, "array": None}

    def __getitem__(self, i):
        if self.array is None:
            self.array = np.load(self.path, mmap_mode="r")
        row = self.array[i if self.pairing is None else self.pairing[i]]
        return torch.from_numpy((row - self.mean) / self.std)
