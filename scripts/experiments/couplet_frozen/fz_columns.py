"""Thin caller of the single-band control's column code for any lead count and row list.

    python fz_columns.py COHORT [--workers N]     writes columns-COHORT.npz
    python fz_columns.py COHORT --check           compares with the atlas cache and the original entry point

Every number comes from sb_columns.single_band, Couplet.measure and Couplet.permutation_indices.
"""
import argparse
import multiprocessing as mp
import sys
import time

import numpy as np
import torch

from fz_common import ATLAS, COHORTS, HERE, PROCESSED, ROOT, SHARED, SPEC, SPLITS, require

sys.path.insert(0, str(SHARED))
import sb_columns as sb  # noqa: E402

CHUNK = sb.CHUNK
STATE = {}


def sources(name):
    """[(signals memmap, rows, labels, patients, part)] in the row order of the cached embeddings."""
    leads, length = SPEC[name][:2]
    if name in ("hmc", "sleepedf"):
        folder = COHORTS / name
        rows = np.flatnonzero(np.load(folder / "split.npy") == 0)      # development patients only
        x = np.load(folder / "signals.npy", mmap_mode="r")
        require(x.shape[1:] == (leads, length), "unexpected window shape")
        return [(x, rows, np.load(folder / "labels.npy")[rows], np.load(folder / "patient.npy")[rows], 0)]
    out = []
    for part, s in enumerate(SPLITS):
        x = np.load(PROCESSED / name / f"{s}_signals.npy", mmap_mode="r")
        x = x.reshape(-1, leads, length)
        y = np.load(PROCESSED / name / f"{s}_labels.npy").reshape(-1)
        if name == "iiic":
            g = np.load(ROOT / "CFM4EEG-iiic-patients-20261231" / f"{s}_patient.npy").reshape(-1)
        elif s == "train":
            g = np.load(ROOT / "CFM4EEG-eval2-20261231/tuev/folds.npz")["unit"]
        else:
            g = np.load(ROOT / "CFM4EEG-structure-20261219/data/tuev/val_patient.npy").reshape(-1)
        require(len(x) == len(y) == len(g), "row counts differ")
        out.append((x, np.arange(len(y)), y, g, part))
    return out


def start(name):
    torch.set_num_threads(1)
    c = sb.load_couplet(SHARED / "couplet.py")
    leads, length, key, classes, _ = SPEC[name]
    STATE.update(c=c, parts=sources(name), mark=name == "iiic",
                 real=c.Couplet(key, length, classes, "real"), perm=c.Couplet(key, length, classes, "perm"))


def piece(job):
    part, rows = job
    c = STATE["c"]
    raw = torch.from_numpy(np.asarray(STATE["parts"][part][0][rows], dtype="f4"))
    out = dict(band=sb.single_band(raw, STATE["real"], c).numpy(), real=STATE["real"].measure(raw).numpy(),
               perm=STATE["perm"].measure(raw, c.permutation_indices(raw)).numpy(), wave=c.window_keys(raw))
    if STATE["mark"]:
        out["mark"] = sb.markers(raw.numpy()).any(1)
    return out


def extract(name, workers):
    parts = sources(name)
    jobs = [(p, rows[i:i + CHUNK]) for p, (_, rows, *_) in enumerate(parts) for i in range(0, len(rows), CHUNK)]
    began, got = time.time(), []
    with mp.get_context("fork").Pool(workers, start, (name,)) as pool:
        for i, values in enumerate(pool.imap(piece, jobs)):
            got.append(values)
            if i % 100 == 0:
                print(i, len(jobs), round(time.time() - began), flush=True)
    out = {k: np.concatenate([v[k] for v in got]) for k in got[0]}
    y = np.concatenate([p[2] for p in parts]).astype(int)
    part = np.concatenate([np.full(len(p[1]), p[4]) for p in parts])
    # Patient codes of the two TUEV files come from different tables; keep them apart.
    raw = np.concatenate([p[3] for p in parts]).astype(np.int64)
    label = raw if name != "tuev" else raw + part * (raw.max() + 1)
    g = np.unique(label, return_inverse=True)[1].reshape(-1)
    classes = SPEC[name][3]
    codes = np.unique(y)
    require(len(codes) == classes, "unexpected classes")
    y = np.searchsorted(codes, y)
    if name != "tuev" and len(parts) == 2:
        require(not np.intersect1d(g[part == 0], g[part == 1]).size, "patients cross the official split")
    require(out["band"].shape == (len(y), 120) and out["real"].shape == out["perm"].shape == (len(y), 72), "wrong columns")
    with (HERE / f"columns-{name}.npz").open("xb") as f:
        np.savez(f, y=y, g=g, part=part, codes=codes, **out)
    print("saved", name, len(y), "patients", g.max() + 1, "per class",
          {int(c): (int(len(np.unique(g[y == i]))), int((y == i).sum())) for i, c in enumerate(codes)}, flush=True)


def check(name):
    """Label-free. Coupling columns against the atlas cache; M against the control's own entry point."""
    mine = np.load(HERE / f"columns-{name}.npz")
    if name in ("tuev", "iiic"):
        sys.path.insert(0, str(ROOT / "CFM4EEG-eval2-20261231"))
        import atlas_fold
        cached = np.concatenate([atlas_fold.columns(ROOT, name, s, False)[0]["real"] for s in SPLITS])
        both = np.isfinite(cached) & np.isfinite(mine["real"])
        gap = float(np.abs(cached - mine["real"])[both].max())
        print(name, "coupling columns: largest gap to the atlas cache", gap, "finite in one only",
              int((np.isfinite(cached) != np.isfinite(mine["real"])).sum()), flush=True)
        require(gap < 1e-4, "coupling columns differ from the atlas cache")
        rows = np.arange(1000)
        sb.start(SHARED / "couplet.py", PROCESSED / name / "train_signals.npy", SPEC[name][1], SPEC[name][2])
        original = np.concatenate([sb.part(rows[i:i + CHUNK])["band"] for i in range(0, 1000, CHUNK)])
        same = np.array_equal(original, mine["band"][:1000], equal_nan=True)
        print(name, "M equals the original entry point on 1,000 rows:", same, flush=True)
        require(same, "M differs from the single-band control")
    print(name, "rows", len(mine["y"]), "patients", int(mine["g"].max()) + 1, "nonfinite rows",
          int((~np.isfinite(mine["real"]).all(1)).sum()), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", choices=tuple(SPEC))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    check(a.name) if a.check else extract(a.name, a.workers)
