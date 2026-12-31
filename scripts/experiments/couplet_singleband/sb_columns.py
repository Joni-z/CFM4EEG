"""Label-free whole-window columns for the single-band control.

band  120 columns: per lead and band, log envelope mean, log envelope SD, coefficient of
      variation and standardized third moment, each summarized over leads as in Couplet.
real  72 Couplet columns; perm the same after Couplet's own fast-envelope reordering.
mark  substituted-lead markers (coupling-leftright-20261231/plan.md).

Labels are read only to select the shared classes of a transfer target, as L14 does.
"""
import argparse
import hashlib
import importlib.util
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np
import torch

COUPLET_SHA = "06e858bc9b01023226cbd0cb70ed9a2057e6d1dcd76bd81c8e8a90209af8c883"
CHUNK = 128
# Columns of `band` that do not change when the signal is rescaled: CV and third moment.
INVARIANT = np.array([g * 6 + s for g in range(20) if g % 4 in (2, 3) for s in range(6)])
STATE = {}


def load_couplet(path):
    path = Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != COUPLET_SHA:
        raise ValueError("couplet.py differs from the heldout release")
    spec = importlib.util.spec_from_file_location("couplet_reference", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@torch.no_grad()
def single_band(x, layer, c):
    """Same reflection, 100 Hz analytic signal and 250 ms trim as Couplet.measure."""
    length = layer.bands.shape[-1]
    if x.ndim != 3 or x.shape[-1] != length:
        raise ValueError("wrong window shape")
    x = x.float()
    bad = (x.amax(-1) == x.amin(-1)) | ~x.isfinite().all(-1)
    x = x.masked_fill(bad[..., None], torch.nan)
    side = length // 2
    left = 2 * x[..., :1] - x[..., 1:side + 1].flip(-1)
    right = 2 * x[..., -1:] - x[..., -side - 1:-1].flip(-1)
    spectrum = torch.fft.rfft(torch.cat((left, x, right), -1))[..., :-1]
    trim = length // 4 + 25
    z = torch.fft.ifft(spectrum[:, None] * layer.bands[:, None])[..., trim:-trim]
    amp = z.abs()
    mu = amp.mean(-1, keepdim=True)
    dev = amp - mu
    sd = dev.square().mean(-1, keepdim=True).sqrt()
    a = dev / sd
    band = torch.stack((mu[..., 0].log(), sd[..., 0].log(), (sd / mu)[..., 0], (a ** 3).mean(-1)), 2)
    return c._summarize(band.flatten(1, 2))


def markers(x):
    """Any-lead-equals-chain-mean, any flat chain, any flat lead in a live chain, all flat."""
    a = np.asarray(x, dtype="f4").reshape(len(x), 4, 4, -1)

    def energy(v):
        return np.einsum("...t,...t->...", v, v, dtype="f8", optimize=False)

    e = energy(a)
    power = e.mean(2)
    flat = power == 0
    dev = a - a.sum(2, keepdims=True) * .25
    ratio = np.sqrt(energy(dev) / np.maximum(power, 1.e-20)[..., None])
    mean = (ratio < .002) & ~flat[..., None]
    zero = (e == 0) & ~flat[..., None]
    return np.stack([mean.any((1, 2)), flat.any(1), zero.any((1, 2)), flat.all(1)], 1)


def start(couplet_path, signals, length, cohort):
    torch.set_num_threads(1)
    c = load_couplet(couplet_path)
    STATE.update(c=c, x=np.load(signals, mmap_mode="r").reshape(-1, 16, length),
                 real=c.Couplet(cohort, length, 6, "real"), perm=c.Couplet(cohort, length, 6, "perm"))


def part(rows):
    c = STATE["c"]
    raw = torch.from_numpy(np.asarray(STATE["x"][rows], dtype="f4"))
    return dict(band=single_band(raw, STATE["real"], c).numpy(),
                real=STATE["real"].measure(raw).numpy(),
                perm=STATE["perm"].measure(raw, c.permutation_indices(raw)).numpy(),
                mark=markers(raw.numpy()))


def extract(couplet_path, signals, length, cohort, rows, workers):
    jobs = [rows[i:i + CHUNK] for i in range(0, len(rows), CHUNK)]
    began = time.time()
    with mp.get_context("fork").Pool(workers, start, (couplet_path, signals, length, cohort)) as pool:
        parts = []
        for i, values in enumerate(pool.imap(part, jobs)):
            parts.append(values)
            if i % 50 == 0:
                print(i, len(jobs), round(time.time() - began), flush=True)
    out = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    assert out["band"].shape == (len(rows), 120) and out["real"].shape == out["perm"].shape == (len(rows), 72)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("couplet", type=Path)
    ap.add_argument("folder", type=Path, help="holds {split}_signals.npy and {split}_labels.npy")
    ap.add_argument("split", choices=("train", "val"))
    ap.add_argument("length", type=int)
    ap.add_argument("cohort", help="cohort whose band limit is used")
    ap.add_argument("out", type=Path)
    ap.add_argument("--codes", help="comma-separated label codes to keep, in three-class order")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    labels = np.load(args.folder / f"{args.split}_labels.npy").reshape(-1).astype(int)
    rows = np.arange(len(labels))
    extra = {}
    if args.codes:
        code = {int(v): i for i, v in enumerate(args.codes.split(","))}
        y = np.array([code.get(v, -1) for v in labels])
        rows = np.flatnonzero(y >= 0)
        extra["y3"] = y[rows]
    signals = args.folder / f"{args.split}_signals.npy"
    values = extract(args.couplet, signals, args.length, args.cohort, rows, args.workers)
    with args.out.open("xb") as file:
        np.savez(file, rows=rows, cohort=args.cohort, length=args.length, **extra, **values)
    print("saved", args.out, len(rows), flush=True)
