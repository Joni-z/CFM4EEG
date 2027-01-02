"""Train-window feature blocks. Import the pinned atlas modules read-only on CPU."""
import os
import sys
from pathlib import Path

import numpy as np
import torch
from scipy import fft, special

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get("ATLAS_SOURCE", HERE))
sys.path.insert(0, str(SOURCE))
import cfc_atlas_features as af

DIMS = {"F": 96, "single": 420, "wide": 114, "S": 162,
        "PAC": 36, "AAC": 36, "PAC_perm": 36, "AAC_perm": 36}
SLICES = {}
for _name, _n in DIMS.items():
    _i = sum(s.stop - s.start for s in SLICES.values())
    SLICES[_name] = slice(_i, _i + _n)
SEED = {"tuev": 20261221, "iiic": 20261231}
PAIRS = tuple(p for p in af.PAIRS if af.distant(p))
SHAPE_NAMES = ("rise", "sharp", "duration", "h2", "h2_cos", "h2_sin", "h3", "h3_cos", "h3_sin")
GRID = np.arange(64, dtype="f8") / 64


def average_cycles(slow, wide, lo, hi):
    """Linearly sample each complete rising-crossing cycle, then average by trace."""
    slow = np.asarray(slow).reshape(-1, slow.shape[-1])
    wide = np.asarray(wide).reshape(slow.shape)
    trace, left = np.nonzero((slow[:, :-1] <= 0) & (slow[:, 1:] > 0))
    result = np.full((len(slow), 64), np.nan)
    if not len(trace):
        return result
    a = slow[trace, left].astype("f8")
    crossing = left - a / (slow[trace, left + 1] - a)
    length = np.diff(crossing)
    keep = ((trace[1:] == trace[:-1]) & (length >= af.RATE / hi - 1e-8)
            & (length <= af.RATE / lo + 1e-8))
    traces = trace[:-1][keep]
    if not traces.size:
        return result
    start, size = crossing[:-1][keep], length[keep]
    ids, at, n = np.unique(traces, return_index=True, return_counts=True)
    # One interpolation per bin. Batches keep temporary arrays bounded.
    t = start[:, None] + size[:, None] * GRID
    j = t.astype(np.intp)
    t -= j
    base = j + (traces * wide.shape[1])[:, None]
    y = np.ascontiguousarray(wide).ravel()
    low = y[base]
    samples = low + t * (y[base + 1] - low)
    result[ids] = np.add.reduceat(samples, at, axis=0) / n[:, None]
    result[ids[n < 2]] = np.nan
    return result


def describe(wave):
    """Nine features of the mean cycle. The phase reference is the fundamental."""
    h = fft.rfft(wave, axis=-1, workers=1)
    h[:, 0] = 0
    h[:, 7:] = 0
    level = np.linalg.norm(h[:, 1:7], axis=-1)
    curve = fft.irfft(h, n=64, axis=-1, workers=1)
    r = np.arange(len(curve))
    peak, trough = curve.argmax(1), curve.argmin(1)
    high, low = curve[r, peak], curve[r, trough]
    good = (level > 0) & np.isfinite(level) & (np.abs(h[:, 1]) > 1e-10 * level) & (high > low)
    def side(p):
        return (curve[r, (p - 4) % 64] + curve[r, (p + 4) % 64]) / 2
    up = ((peak - trough) % 64) / 32 - 1
    above = (curve > ((high + low) / 2)[:, None]).sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        sharp = ((high - side(peak)) - (side(trough) - low)) / (high - low)
        duration = np.log(above / (64 - above))
        cols = [up, sharp, duration]
        for k in (2, 3):
            z = h[:, k] * np.exp(-1j * k * np.angle(h[:, 1])) / level
            cols.extend((np.abs(z), z.real, z.imag))
    result = np.column_stack(cols)
    result[~good] = np.nan
    return result


def slow_shape(bands):
    """[window, lead, 3, 9] from the cropped atlas signals at 100 Hz."""
    signals = [v[0].real.numpy() for v in bands]
    wide = sum(signals)
    out = []
    for slow, (_, _, lo, hi) in zip(signals[:3], bands[:3]):
        shape = describe(average_cycles(slow, wide, lo, hi))
        out.append(shape.reshape(*wide.shape[:2], 9))
    return np.stack(out, axis=2).astype("f4")


@np.errstate(divide="ignore", invalid="ignore", over="ignore")
def spectrum(x, dataset):
    """First 16 columns of v6_atlas_features.extract, before the Tort columns."""
    y = np.asarray(x, dtype="f8")
    hz = fft.rfftfreq(y.shape[-1], 1 / af.FS)
    f = fft.rfft(y, workers=1)
    edges = np.searchsorted(hz, [.5, 4, 8, 13, 30, af.UPPER.get(dataset, 45)])
    p = f.real**2 + f.imag**2
    power = np.stack([p[..., a:b].sum(-1) for a, b in zip(edges, edges[1:])], -1)
    lp = np.log(power)
    total = power.sum(-1, keepdims=True)
    sl = slice(edges[0], edges[-1])
    psd = np.abs(f[..., sl])**2 / total
    freq = hz[sl]
    edge = freq[(np.cumsum(psd, axis=-1) >= .95).argmax(-1)]
    edge = np.where(total[..., 0] > 0, edge, np.nan)
    extra = np.stack((lp[..., 1] - lp[..., 3], lp[..., 0] - lp[..., 2], lp[..., 1] - lp[..., 2],
                      special.entr(psd).sum(-1) / np.log(len(freq)), psd @ freq, edge), -1)
    return np.concatenate((lp, power / total, extra), -1).astype("f4")


def summary(a):
    return af.summarize(a.movedim(1, -1)).flatten(1).numpy()


@torch.no_grad()
def extract(x, dataset, start=0, details=False):
    """Identical M/W and distant-pair definitions without cross-lead matrices."""
    if dataset not in SEED or x.shape[1:] != (16, {"tuev": 1000, "iiic": 2000}[dataset]):
        raise ValueError("Expected the original train montage and window length")
    v = torch.as_tensor(np.array(x, dtype="f4", copy=True))
    bad = (v.amax(-1) == v.amin(-1)) | ~torch.isfinite(v).all(-1)
    v[bad] = torch.nan
    signals = af.analytic(v, dataset, safe=True)
    attrs = [af.Attributes(*s) for s in signals]
    local = slow_shape(signals)
    features = {"F": summary(torch.from_numpy(spectrum(v.numpy(), dataset))),
                "single": summary(torch.stack([af._marginal(a) for a in attrs], 2)),
                "wide": summary(af._shape(v)),
                "S": summary(torch.from_numpy(local))}
    perm = af.arrangements(len(x), signals[0][0].shape[-1], start, SEED[dataset])[af.ARRANGEMENTS.index("perm")]
    pick = torch.from_numpy(perm)[:, None, :].expand(-1, x.shape[1], -1)
    for suffix in ("", "_perm"):
        fast = [None] * 2 + [torch.gather(a.a, -1, pick) if suffix else a.a for a in attrs[2:]]
        pac, aac = [], []
        for low, high in PAIRS:
            a, b = attrs[low], fast[high]
            pac.append((a.u * b).mean(-1).abs() / (1 - a.umean.abs().square()).clamp_min(.1).sqrt())
            aac.append((a.a * b).mean(-1))
        features["PAC" + suffix] = summary(torch.stack(pac, -1))
        features["AAC" + suffix] = summary(torch.stack(aac, -1))
    for name, size in DIMS.items():
        if features[name].shape != (len(x), size):
            raise ValueError(name)
    all_features = np.concatenate([features[k] for k in DIMS], axis=1)
    all_features[bad.all(1).numpy()] = np.nan
    all_features[~np.isfinite(all_features)] = np.nan
    if details:
        return all_features, local, perm
    return all_features
