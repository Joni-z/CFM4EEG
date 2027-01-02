"""Load the original development tables. No fallback to row blocks, no held-out test files."""
import hashlib
from pathlib import Path

import numpy as np
import torch

import fixed
import protocol as p


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_id():
    return hashlib.sha256("".join(digest(Path(__file__).with_name(f + ".py"))
                                  for f in ("protocol", "fixed", "mosaic", "data", "train", "stacked", "fused", "score")).encode()).hexdigest()


def inverse(u):
    return np.unique(u, return_inverse=True)[1].reshape(-1)


class Tables:
    def __init__(self, root, name):
        self.name = name
        self.folder = root / p.DATA[name]
        self.n = p.SIZES[name][0]
        folder = root / p.FOLDS[name]
        require(digest(folder / "folds.npz") == p.DIGEST[name], "Unexpected fold table")
        with np.load(folder / "folds.npz") as table, np.load(folder / "removed.npz") as removed:
            folds = dict(table)
            self.gone = [removed[f"fold{f}"] for f in range(4)]
        self.outer = folds["outer"].reshape(-1)
        self.unit = inverse(folds["unit"])
        ys, us = [], []
        for i, split in enumerate(("train", "val")):
            y = np.load(self.folder / f"{split}_labels.npy").reshape(-1)
            u = np.load(root / p.PATIENT[name] / f"{split}_patient.npy").reshape(-1)
            require(len(y) == len(u) == p.SIZES[name][i], f"{name} {split}: length mismatch")
            require(np.array_equal(np.unique(y), np.arange(6)), "Expected labels 0 through 5")
            require(len(np.unique(u)) == p.PEOPLE[name][i], "Unexpected patient count")
            ys.append(y.astype(np.int64))
            us.append(u)
        require(not np.intersect1d(*us).size, "Patient overlap in development partitions")
        require(np.array_equal(ys[0], folds["y"]), "Fold label order mismatch")
        codes = inverse(us[0])
        require(len(np.unique(np.stack([codes, self.unit], 1), axis=0)) == len(np.unique(codes))
                == len(np.unique(self.unit)), "Fold patient mismatch")
        require(np.array_equal(np.bincount(self.outer), p.HELD[name]), "Unexpected held sizes")
        for f in range(4):
            take, held = self.split(f)
            require(not np.intersect1d(self.unit[take], self.unit[held]).size, "Patient overlap across folds")
            wave = folds.get("wave", folds["component"])
            copies = np.flatnonzero((self.outer != f) & np.isin(wave, wave[held]))
            require(np.array_equal(self.gone[f], copies) and len(copies) == p.REMOVED[name][f],
                    "Wrong duplicate removal")
        self.y = np.concatenate(ys)
        self.val = np.arange(self.n, len(self.y))
        self.shared = np.flatnonzero(np.isin(self.y, p.SHARED[name]))
        self.target_unit = inverse(np.concatenate(us)[self.shared])
        self.target_y = (self.y[self.shared, None] == p.SHARED[name]).argmax(1)
        require((len(self.shared), len(np.unique(self.target_unit))) == p.TARGET[name], "Wrong transfer cohort")
        self.fingerprint = hashlib.sha256(self.y.tobytes() + self.target_unit.tobytes() +
                                          self.unit.tobytes() + self.outer.tobytes()).hexdigest()

    def split(self, fold):
        keep = self.outer != fold
        keep[self.gone[fold]] = False
        return np.flatnonzero(keep), np.flatnonzero(self.outer == fold)


class Cohort:
    """Cache only fixed input spectra, fixed descriptors and permutation indices. Never cache learnable features."""
    def __init__(self, meta, device, extra=True):
        self.meta, self.device = meta, device
        n, t = len(meta.y), p.LENGTH[meta.name]
        self.y = torch.as_tensor(meta.y, device=device)
        self.x = torch.empty(n, 16, t//5 + 1, dtype=torch.complex64, device=device)
        self.index = torch.empty(n, t, dtype=torch.int16, device=device)
        self.single = torch.empty(n, 16, 25, dtype=torch.float16, device=device) if extra else None
        for split, start, end in (("train", 0, meta.n), ("val", meta.n, n)):
            x = np.load(meta.folder / f"{split}_signals.npy", mmap_mode="r")
            require(len(x) == end - start and x.shape[-1] == t and np.prod(x.shape[1:-1]) == 16,
                    "Wrong waveform layout")
            for i in range(start, end, 128):
                j = min(end, i + 128)
                a = np.array(x[i - start:j - start], dtype="f4", copy=True).reshape(-1, 16, t)
                raw = torch.from_numpy(a).to(device)
                self.x[i:j] = torch.fft.fft(raw)[..., :t//5 + 1]
                if extra:
                    self.single[i:j] = fixed.single(fixed.bands(raw)).half()
                self.index[i:j].copy_(torch.from_numpy(fixed.cut(range(i, j), t, p.KEY[meta.name]).astype("i2")))
        require(not extra or torch.isfinite(self.single).all().item(), "Non-finite fixed statistics")

    def fit(self, rows):
        parts = torch.as_tensor(rows, device=self.device).split(1024)
        n = len(rows) * 16
        m = sum(self.single[r].double().sum((0, 1)) for r in parts) / n
        v = sum((self.single[r].double() - m).square().sum((0, 1)) for r in parts) / n
        return m.float(), v.sqrt().clamp_min(1e-6).float()

    def transfer_scale(self):
        rows = np.sort(np.random.default_rng(0).choice(self.meta.n, 8192, replace=False))
        return self.fit(rows)

    def batch(self, rows, scale):
        if scale is None:
            return self.x[rows], None, self.index[rows].long()
        m, sd = scale
        v = ((self.single[rows].float() - m) / sd).clamp(-12, 12).half().float()
        return self.x[rows], v, self.index[rows].long()
