"""L1 validation screen. Extract both filter pairs, no test loader or model updates."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from scipy import fft, signal

if __package__:
    from .centering_inputs import PLAN, REFS, SPLITS, digest, folders, require, spec
else:
    from centering_inputs import PLAN, REFS, SPLITS, digest, folders, require, spec

COLUMNS = ("mean_L", "r_L", "level", "spread", "peak", "n_peaks", "mean_B",
           "max_share", "phase", "shuffled", "aac")
PATCH = 50
LEFT = np.array([0, 1, 2, 3, 8, 9, 10, 11])
PARTS = (6, 2)  # train, validation


def bounds(meta, shard):
    require(0 <= shard < sum(PARTS), "Invalid shard")
    part = int(shard >= PARTS[0])
    s = SPLITS[part]
    n = meta["splits"][s]["n"]
    i = shard - part * PARTS[0]
    return s, n * i // PARTS[part], n * (i + 1) // PARTS[part]


def ratio(x, y):
    return np.divide(x, y, out=np.full_like(x, np.nan), where=y > 0)


def peaks(x):
    """Count local maxima including endpoints. scipy counts a plateau just once."""
    x = np.asarray(x, dtype=np.float64)
    padded = np.pad(x.reshape(-1, x.shape[-1]), ((0, 0), (1, 1)), constant_values=-np.inf)
    active = padded >= padded.max(1, keepdims=True) * .5
    top = np.where(active & (padded > 0), padded, -np.inf)
    at = signal.find_peaks(top.ravel())[0]
    return np.bincount(at // top.shape[1], minlength=len(top)).reshape(x.shape[:-1])


def decompose(amplitude, phase):
    a = amplitude.reshape(*amplitude.shape[:-1], -1, PATCH)
    p = phase.reshape(a.shape)
    levels = a.mean(-1)
    mean = amplitude.mean(-1)
    local = ((a - levels[..., None]) * p).mean(-1)
    offset = levels - mean[..., None]
    direction = p.mean(-1)
    between = offset * direction
    global_part = ((a - mean[..., None, None]) * p).mean(-1)
    error = np.abs(local + between - global_part).max(-1)
    worst = (error / np.maximum(1., amplitude.max(-1))).max()
    require(worst < 1e-9, "Patch decomposition failed")
    return local, levels, direction, offset, between, float(worst)


def shuffle_direction(offset, direction, perm):
    # Rotate directions only. Sample uniformly from the nonzero directions if
    # a lead has exact zeros. Preserve the original signed magnitude at each k.
    mag = np.abs(direction)
    unit = np.divide(direction, mag, out=np.zeros_like(direction), where=mag > 0)
    other = np.take_along_axis(unit, perm[:, None, :], axis=-1)
    for row, lead in zip(*np.where((mag == 0).any(-1))):
        keep = mag[row, lead] > 0
        ix = perm[row]
        other[row, lead, keep] = unit[row, lead, ix[keep[ix]]]
    return offset * mag * other


def features(slow, fast, flat, perm, eps):
    amp = np.abs(fast)
    slow_amp = np.abs(slow)
    norm = np.maximum(eps, slow_amp)
    phase = np.divide(slow, norm, out=np.zeros_like(slow), where=norm > 0)
    local, levels, direction, offset, b, err = decompose(amp, phase)
    scrambled = shuffle_direction(offset, direction, perm)
    mass = np.abs(b)
    b_total = mass.sum(-1)
    share = ratio(mass.max(-1), b_total)
    # Match the timescale of the envelope offset for AAC.
    slow_level = slow_amp.reshape(*levels.shape, PATCH).mean(-1)
    slow_offset = slow_level - slow_level.mean(-1, keepdims=True)
    aac = ratio(np.abs((slow_offset * offset).sum(-1)),
                np.sqrt((slow_offset**2).sum(-1) * (offset**2).sum(-1)))
    power = (amp**2).reshape(*levels.shape, PATCH).mean(-1)
    stats = np.stack((np.abs(local).mean(-1), ratio(np.abs(local.sum(-1)), np.abs(local).sum(-1)),
                      levels.mean(-1), levels.std(-1), levels.max(-1), peaks(power),
                      mass.mean(-1), share, ratio(np.abs(b.sum(-1)), b_total),
                      ratio(np.abs(scrambled.sum(-1)), b_total), aac), -1)
    stats[flat] = np.nan
    require(not np.isinf(stats).any() and np.nanmax(stats[..., 7:], initial=0.) <= 1.000001,
            "Invalid phase or correlation statistic")
    power[flat] = 0.
    energy = power.mean(1)
    profile = np.column_stack([energy.sum(-1), energy.max(-1), peaks(energy)])
    return stats, profile, err


def fixed(x, flat):
    freq = fft.rfftfreq(x.shape[-1], 1 / 200)
    coef = fft.rfft(x)
    mask = np.zeros(x.shape, dtype=np.complex128)
    waves, lateral = [], []
    for limits in ((.5, 4.), (13., 30.)):
        band = slice(*np.searchsorted(freq, limits))
        mask[..., band] = 2 * coef[..., band]
        waves.append(fft.ifft(mask))
        mask[..., band] = 0
        power = (coef[..., band].real**2 + coef[..., band].imag**2).sum(-1)
        with np.errstate(divide="ignore", invalid="ignore"):
            logp = np.log(power).astype("f4").astype("f8")
            logp[flat | ~np.isfinite(logp)] = np.nan
            lateral.append(np.abs(logp[:, LEFT] - logp[:, LEFT + 4]))
    return waves, np.concatenate(lateral, axis=1)


def learned(x, taps):
    # Exact same padding and symmetric finite kernels as SincBandpass.
    return [signal.hilbert(signal.fftconvolve(x, t[None, None, :].astype("f8"),
                                              mode="same", axes=-1)) for t in taps]


def extract(x, taps, rng):
    flat = np.ptp(x, axis=-1) == 0
    x = np.asarray(x, dtype="f8")
    require(np.isfinite(x).all(), "Nonfinite cache input")
    perm = rng.random((len(x), x.shape[-1] // PATCH)).argsort(-1)
    waves, lr = fixed(x, flat)
    vals, profile, err = features(*waves, flat, perm, 0.)
    del waves
    sinc, _, serr = features(*learned(x, taps), flat, perm, 1e-6)
    return dict(fixed=vals, sinc=sinc, profile=profile, lateral=lr, flat=flat), max(err, serr)


def process(root, dataset, work, out, shard):
    inp = work / "inputs-0"
    meta = json.loads((inp / "inputs.json").read_text())
    require(meta["plan"] == PLAN and meta["dataset"] == dataset, "Wrong inputs")
    digest(inp / "kernels.npy", meta["frozen"]["filters_sha256"])
    taps = np.load(inp / "kernels.npy")
    split, start, end = bounds(spec(dataset), shard)
    data, _ = folders(root, dataset)
    raw = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    rng = np.random.default_rng([20261216, int(dataset == "iiic"), shard])
    chunks = []
    worst = 0.
    for pos in range(start, end, 32):
        batch = raw[pos:min(pos + 32, end)]
        feat, err = extract(batch, taps, rng)
        worst = max(worst, err)
        feat["wave"] = np.array([hashlib.sha256(x).digest() for x in batch], dtype="V32")
        chunks.append(feat)
        if (pos - start) % 2048 == 0:
            print(dataset, split, pos + len(batch), "of", end, "max_error", worst)
    file = out / "features.npz"
    np.savez(file, **{k: np.concatenate([c[k] for c in chunks]) for k in chunks[0]})
    record = dict(dataset=dataset, shard=shard, split=split, start=start, end=end, error=worst,
                  job=os.getenv("SLURM_JOB_ID"), inputs=digest(inp / "inputs.json"),
                  sha256=digest(file), columns=COLUMNS)
    (out / "receipt.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("dataset", choices=REFS)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("shard", type=int)
    args = parser.parse_args()
    process(args.root, args.dataset, args.work, args.out, args.shard)
