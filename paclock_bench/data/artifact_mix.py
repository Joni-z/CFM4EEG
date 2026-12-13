"""Add labelled artifact windows from another corpus to training windows.

Used by the coupling-selection study (experiments/audits/
coupling-selection-plan-20261214.md): TUSZ windows receive a scaled TUEV
eye-movement or artifact window with a fixed probability; the label is
unchanged. Both caches must share montage, channel order, sampling rate and
units; the caller is responsible for that check.
"""
from __future__ import annotations

import os

import numpy as np
import torch
from torch.utils.data import Dataset


def load_bank(root: str, split: str, labels) -> np.ndarray:
    """Windows of ``split`` whose label is in ``labels``, as float32 in RAM."""
    y = np.load(os.path.join(root, f"{split}_labels.npy"))
    rows = np.flatnonzero(np.isin(y, list(labels)))
    if not len(rows):
        raise ValueError(f"No {labels} windows in {root}/{split}")
    signals = np.load(os.path.join(root, f"{split}_signals.npy"), mmap_mode="r")
    bank = np.ascontiguousarray(signals[rows], dtype=np.float32)
    print(f"  [artifact bank] {len(bank)} {split} windows with labels {list(labels)} from {root}", flush=True)
    return bank


def add_artifact(x: torch.Tensor, artifact: torch.Tensor, scale: float, offset: int) -> torch.Tensor:
    """``x`` (C, T) plus ``scale * artifact`` (C, Ta <= T) starting at ``offset``."""
    if artifact.shape[0] != x.shape[0] or artifact.shape[1] > x.shape[1]:
        raise ValueError(f"artifact {tuple(artifact.shape)} does not fit window {tuple(x.shape)}")
    if not 0 <= offset <= x.shape[1] - artifact.shape[1]:
        raise ValueError("artifact offset outside the window")
    out = x.clone()
    out[:, offset:offset + artifact.shape[1]] += scale * artifact
    return out


class ArtifactMix(Dataset):
    """With probability ``probability`` add one bank window, scaled by U(scale)."""

    def __init__(self, base: Dataset, bank: np.ndarray, probability: float, scale):
        self.base, self.bank = base, bank
        self.probability = float(probability)
        self.low, self.high = map(float, scale)
        if not 0 <= self.probability <= 1 or not 0 < self.low <= self.high:
            raise ValueError("artifact_mix needs 0 <= probability <= 1 and 0 < low <= high scale")

    def __len__(self) -> int:
        return len(self.base)

    def __getitem__(self, i: int):
        x, *rest = self.base[i]
        if torch.rand(()).item() < self.probability:
            artifact = torch.from_numpy(self.bank[torch.randint(len(self.bank), ()).item()])
            scale = self.low + (self.high - self.low) * torch.rand(()).item()
            offset = torch.randint(x.shape[1] - artifact.shape[1] + 1, ()).item()
            x = add_artifact(x, artifact, scale, offset)
        return (x, *rest)
