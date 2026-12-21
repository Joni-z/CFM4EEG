"""One correlation for every cross-frequency relation, with matched surrogates.

A band and channel give an analytic signal z = a exp(i phi) with instantaneous
frequency f. Each relation is a normalized (weighted) correlation between one
attribute of a slow band and one attribute of a fast band:

    PAC  exp(i phi_l)  x a_h        AAC  a_l   x a_h
    PPC  exp(ik phi_l) x exp(i phi_h)
    PFC  exp(i phi_l)  x f_h        AFC  a_l   x f_h       FFC  f_l x f_h

Frequencies are weighted by power, because f is undefined where a vanishes: by
fast-band power for PFC and AFC, by the product of both powers for FFC. All
coefficients have modulus <= 1. The slow attribute is c (rows), the fast one is
c' (columns), so the diagonal is the within-channel coupling.

Surrogates move the fast attributes of all channels in time together. Every
single-band value distribution and every simultaneous same-band relation between
channels stays exactly as it was. perm changes the delays inside one band only
across cut points, shift only across the window edge. No labels, thresholds or
fitting are used here.

Input is microvolt/100 EEG at 200 Hz, [window, channel, time]. Analytic signals
are evaluated at 100 Hz, which is exact for one-sided spectra below 50 Hz. An
FFT treats a window as periodic, so the step between its two ends would ring in
every band at once and look like coupling. Windows are therefore extended by
odd reflection before filtering, and 0.25 s is dropped at each end afterwards.

Bands that touch share a border, and one rhythm crossing it moves energy from
one band to the other. ADJACENT pairs are kept as a supplement; conclusions use
the DISTANT ones.
"""
from itertools import combinations

import numpy as np
import torch

FS, RATE = 200, 100
BANDS = (("delta", .5, 4), ("theta", 4, 8), ("alpha", 8, 13), ("beta", 13, 30), ("gamma", 30, 45))
UPPER = {"isruc": 35, "iiic": 40}
PAIRS = tuple(combinations(range(5), 2))
# n:m phase locking needs k * slow range to meet the fast range.
RATIOS = ((0, 1, 2), (0, 2, 3), (0, 2, 4), (1, 2, 2), (1, 3, 3), (1, 3, 4),
          (2, 3, 2), (2, 4, 3), (2, 4, 4), (3, 4, 2))
TYPES = ("PAC", "AAC", "PPC", "PFC", "AFC", "FFC")
MAIN = TYPES[:4]
COMPLEX = ("PAC", "PPC", "PFC")
CLASSES = ("near", "ipsi", "homo", "contra")
ARRANGEMENTS = ("real", "shift", "perm", "perm2")
STATS = ("mean", "sd", "min", "max", "median", "iqr")
# Patch-level structure is only defined where a 0.25 s patch can follow the slow band.
TEMPORAL_PAIRS = ((0, 3), (0, 4), (1, 3), (1, 4))
TEMPORAL_RATIOS = ((0, 2, 3), (1, 3, 3), (1, 3, 4), (2, 4, 3))
PATCH = 25
EDGE = 25
LAGS = tuple(range(2, 9))
DESCRIPTORS = ("P", "K", *(f"lag{i}" for i in LAGS))
MARGINALS = ("cv", "skew", *(f"env{i}" for i in range(1, 9)), "fsd", "phase1", "phase2", "within")
SHAPES = ("line", "kurtosis", "skew", "mobility", "complexity", "crest", "slope", "crossings",
          *(f"{k}{v}" for k in ("rms", "length") for v in ("cv", "max", "lag1", "lag2", "lag4")), "teager")
TUH = ("FP1-F7", "F7-T3", "T3-T5", "T5-O1", "FP2-F8", "F8-T4", "T4-T6", "T6-O2",
       "FP1-F3", "F3-C3", "C3-P3", "P3-O1", "FP2-F4", "F4-C4", "C4-P4", "P4-O2")
SLEEP = ("F3-A2", "C3-A2", "O1-A2", "F4-A1", "C4-A1", "O2-A1")


def _name(spec):
    label = f"{BANDS[spec[0]][0]}-{BANDS[spec[1]][0]}"
    return label if len(spec) == 2 else f"{label}-1:{spec[2]}"


def specs(kind, temporal=False):
    if kind == "PPC":
        return TEMPORAL_RATIOS if temporal else RATIOS
    return TEMPORAL_PAIRS if temporal else PAIRS


def distant(spec):
    return spec[1] - spec[0] > 1


def parts(kind):
    """axis1 and axis2 give twice the preferred phase, because the polarity of a
    bipolar lead is arbitrary and flips the phase by half a cycle."""
    return ("abs", "axis1", "axis2") if kind in COMPLEX else ("abs", "signed")


def _expand(keys):
    return [f"{k}|{s}" for k in keys for s in STATS]


def names():
    """Column names per family. The last axis is always the six channel summaries."""
    local = _expand(f"{t}|{_name(p)}|{v}" for t in TYPES for p in specs(t) for v in parts(t))
    cross = _expand(f"{t}|{_name(p)}|{c}" for t in MAIN for p in specs(t) for c in CLASSES)
    temp = _expand(f"{t}|{_name(p)}|{v}" for t in MAIN for p in specs(t, True) for v in DESCRIPTORS)
    result = {"marginal": _expand(f"{b[0]}|{m}" for b in BANDS for m in MARGINALS),
              "shape": _expand(SHAPES),
              "same": _expand(f"{b[0]}|{m}|{c}" for b in BANDS for m in ("envelope", "phase") for c in CLASSES)}
    result.update({f"local_{a}": local for a in ARRANGEMENTS})
    for a in ("real", "perm"):
        result[f"cross_{a}"] = result[f"orth_{a}"] = cross
        result[f"temporal_{a}"] = temp
    return result


def classes(channels):
    """Boolean [class, slow channel, fast channel] masks from electrode names."""
    ref = [frozenset(c.split("-")) for c in channels]
    lead = [c.split("-") for c in channels]
    side = [next(int(s[-1]) % 2 for s in e if s[-1].isdigit() and not s.startswith("A")) for e in lead]

    def mirrored(name):
        return name[:-1] + str(int(name[-1]) + (1 if int(name[-1]) % 2 else -1))

    n = len(channels)
    out = np.zeros((len(CLASSES), n, n), dtype=bool)
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            if side[i] == side[j]:
                kind = 0 if ref[i] & ref[j] else 1
            else:
                kind = 2 if [mirrored(s) for s in lead[i]] == lead[j] else 3
            out[kind, i, j] = True
    return out


def channels(dataset):
    return SLEEP if dataset == "isruc" else TUH


# ---------------------------------------------------------------- surrogates

def _segments(rng, m):
    """Cut into ~1 s pieces of random length >= 0.4 s, then move every piece."""
    k = max(4, m // RATE)
    floor = int(.4 * RATE)
    extra = rng.dirichlet(np.ones(k)) * (m - k * floor)
    edges = np.r_[0, np.rint(np.cumsum(floor + extra)).astype(int)]
    edges[-1] = m
    size = np.diff(edges)
    best = None
    for _ in range(40):
        order = rng.permutation(k)
        begin = np.r_[0, np.cumsum(size[order])[:-1]]
        moved = np.abs(begin - edges[order])
        still = size[order][moved < RATE // 4].sum()
        if best is None or still < best[0]:
            best = still, order, begin
        if still == 0:
            break
    _, order, begin = best
    return np.arange(m) + np.repeat(edges[order] - begin, size[order])


def arrangements(n, m, start, seed):
    """[arrangement, window, time] gather indices for the fast attributes."""
    out = np.empty((len(ARRANGEMENTS), n, m), dtype=np.int64)
    home = np.arange(m)
    out[0] = home
    for i in range(n):
        rng = np.random.default_rng([seed, start + i])
        out[1, i] = (home + rng.integers(RATE, m - RATE + 1)) % m
        out[2, i] = _segments(rng, m)
        out[3, i] = _segments(rng, m)
    return out


# ---------------------------------------------------------------- summaries

def summarize(x):
    """Six population summaries over the finite entries of the last axis."""
    good = torch.isfinite(x)
    n = good.sum(-1, keepdim=True)
    count = n.clamp_min(1)
    kept = torch.where(good, x, 0)
    mean = kept.sum(-1, keepdim=True) / count
    sd = (torch.where(good, x - mean, 0).square().sum(-1, keepdim=True) / count).sqrt()
    s = torch.where(good, x, torch.inf).sort(-1).values

    def q(p):
        at = p * (count - 1)
        lo = at.floor().long()
        low = s.gather(-1, lo)
        return low + (at - lo) * (s.gather(-1, torch.minimum(lo + 1, count - 1)) - low)

    out = torch.cat([mean, sd, s[..., :1], q(1.), q(.5), q(.75) - q(.25)], -1)
    return torch.where(n > 0, out, torch.nan)


def _by_class(matrix, masks):
    """[..., C, C] -> [..., class, stat]. A montage without a class gives NaN."""
    flat = matrix.flatten(-2)
    out = [summarize(flat[..., m]) if len(m) else torch.full((*flat.shape[:-1], 6), torch.nan,
                                                             device=flat.device, dtype=flat.dtype)
           for m in masks]
    return torch.stack(out, -2)


# ---------------------------------------------------------------- attributes

class Attributes:
    """Amplitude, phase and power-weighted frequency of one stack of signals."""

    def __init__(self, z, zf, lo, hi):
        amp = z.abs()
        self.scale = amp.mean(-1, keepdim=True)
        centered = amp - self.scale
        self.sd = centered.square().mean(-1, keepdim=True).sqrt()
        self.a = centered / self.sd
        self.u = z / amp.clamp_min(1e-20)
        power = amp.square()
        level = power.mean(-1, keepdim=True)
        self.w = power / level
        f = ((z.conj() * zf).real / power.clamp_min(1e-20)).clamp(lo, hi)
        # Centered first, so that no later variance is a difference of large numbers.
        self.f = f - (self.w * f).mean(-1, keepdim=True)
        self.q = self.w * self.f
        self.fvar = (self.q * self.f).mean(-1)
        self.umean = self.u.mean(-1)

    def _copy(self, change, keys=None):
        new = object.__new__(Attributes)
        new.__dict__.update({k: change(v) if keys is None or k in keys else v
                             for k, v in self.__dict__.items()})
        return new

    def moved(self, index):
        """Fast attributes read at other times. Norms and means are unchanged."""
        def gather(v):
            view = index.view(index.shape[0], *([1] * (v.ndim - 2)), index.shape[1])
            return torch.gather(v, -1, view.expand(v.shape))
        return self._copy(gather, ("a", "u", "w", "f", "q"))

    def swapped(self):
        """[B, c, c', ...] -> [B, c', c, ...] for channel-pair stacks."""
        return self._copy(lambda v: v.transpose(1, 2))


def _sum(x, y):
    """Mean over time of x * conj(y): all channel pairs."""
    y = y.conj() if y.is_complex() else y
    if x.is_complex() and not y.is_complex():
        y = y.to(x.dtype)
    elif y.is_complex() and not x.is_complex():
        x = x.to(y.dtype)
    return x @ y.transpose(-1, -2) / x.shape[-1]


def _dot(x, y):
    """The same mean for already aligned pairs."""
    return (x * (y.conj() if y.is_complex() else y)).mean(-1)


def couple(kind, low, high, k=1, dot=_sum):
    """Normalized coefficient. dot=_sum gives [B, C, C'], dot=_dot is elementwise."""
    def own(v):
        return v[..., :, None] if dot is _sum else v

    def other(v):
        return v[..., None, :] if dot is _sum else v

    if kind == "AAC":
        return dot(low.a, high.a)
    if kind == "PAC":
        # The floor only matters when the slow phase hardly moves in the window.
        spread = (1 - low.umean.abs().square()).clamp_min(.1)
        return dot(low.u, high.a) / own(spread.sqrt())
    if kind == "PPC":
        x = low.u ** k
        mean = x.mean(-1)
        cross = dot(x, high.u) - own(mean) * other(high.umean.conj())
        size = own(1 - mean.abs().square()) * other(1 - high.umean.abs().square())
        return cross / size.clamp_min(1e-12).sqrt()
    if kind in ("PFC", "AFC"):
        x = low.u if kind == "PFC" else low.a
        center = dot(x, high.w)
        second = 1. if kind == "PFC" else dot(low.a.square(), high.w)
        spread = second - center.abs().square()
        return dot(x, high.q) / (spread * other(high.fvar)).clamp_min(1e-20).sqrt()
    if kind == "FFC":
        mass = dot(low.w, high.w)
        ml = dot(low.q, high.w) / mass
        mh = dot(low.w, high.q) / mass
        cov = dot(low.q, high.q) / mass - ml * mh
        vl = dot(low.q * low.f, high.w) / mass - ml.square()
        vh = dot(low.w, high.q * high.f) / mass - mh.square()
        return cov / (vl * vh).clamp_min(1e-20).sqrt()
    raise ValueError(kind)


def _strength(value):
    """Modulus for complex relations, signed coefficient for AAC."""
    return value.abs() if value.is_complex() else value


def _views(value):
    if value.is_complex():
        axis = value.square() / value.abs().clamp_min(1e-20)
        return [value.abs(), axis.real, axis.imag]
    return [value.abs(), value]


def _patches(kind, low, high, k):
    """Within-channel coupling contributed by each 0.25 s patch."""
    if kind == "PAC":
        z = low.u * high.a
    elif kind == "AAC":
        z = low.a * high.a
    elif kind == "PFC":
        z = low.u * high.q
    else:
        x = low.u ** k
        z = (x - x.mean(-1, keepdim=True)) * (high.u - high.umean[..., None]).conj()
    return z.reshape(*z.shape[:-1], -1, PATCH).sum(-1)


def descriptors(z):
    """P, K and lag similarity of a patch sequence, the same for every relation.

    P  effective share of patches carrying the overall coupling direction.
    K  resultant length of the patch directions, ignoring their size.
    lag  similarity after a delay minus its expectation under patch shuffling.
    """
    m = z.shape[-1]
    if not z.is_complex():
        z = torch.complex(z, torch.zeros_like(z))
    total = z.sum(-1, keepdim=True)
    size = z.abs()
    power = size.square().sum(-1)
    w = (z * (total / total.abs().clamp_min(1e-20)).conj()).real.clamp_min(0)
    out = [w.sum(-1).square() / w.square().sum(-1) / m,
           (z / size.clamp_min(1e-20)).sum(-1).abs() / m]
    ratio = total[..., 0].abs().square() / power - 1
    for lag in LAGS:
        raw = (z[..., lag:] * z[..., :-lag].conj()).real.sum(-1) / power
        out.append(raw - ratio * ((m - lag) / (m * (m - 1))))
    return torch.stack(out, -1)


def _marginal(att):
    """Everything one band does alone, including its own delays."""
    a = att.a
    env = a.reshape(*a.shape[:-1], -1, PATCH).mean(-1)
    env = env - env.mean(-1, keepdim=True)
    power = env.square().sum(-1)
    lags = [(env[..., i:] * env[..., :-i]).sum(-1) / power for i in range(1, 9)]
    return torch.stack([(att.sd / att.scale)[..., 0], a.pow(3).mean(-1), *lags, att.fvar.sqrt(),
                        att.umean.abs(), att.u.square().mean(-1).abs(),
                        couple("AFC", att, att, dot=_dot)], -1)


def _shape(x):
    """Waveform shape of the unfiltered signal, scale free where possible.

    The patch series say how concentrated the signal is in single events, for
    its size (rms) and for its fast changes (line length), without pairing them.
    """
    c = x - x.mean(-1, keepdim=True)
    d = c.diff(dim=-1)
    dd = d.diff(dim=-1)
    v, vd, vdd = (y.square().mean(-1) for y in (c, d, dd))
    sd = v.sqrt()
    mobility = (vd / v).sqrt()
    crossings = torch.where(torch.isfinite(v), (c[..., 1:] * c[..., :-1] < 0).to(x.dtype).mean(-1), torch.nan)
    out = [torch.log(d.abs().mean(-1)), c.pow(4).mean(-1) / v.square(),
           c.pow(3).mean(-1) / (v * sd), mobility, (vdd / vd).sqrt() / mobility,
           c.abs().amax(-1) / sd, d.abs().amax(-1) / sd, crossings]

    def pieces(y):
        y = torch.nn.functional.pad(y, (0, x.shape[-1] - y.shape[-1]))
        return y.reshape(*y.shape[:-1], -1, 2 * PATCH).mean(-1)

    for series in (pieces(c.square()).sqrt(), pieces(d.abs())):
        level = series.mean(-1, keepdim=True)
        e = series - level
        power = e.square().sum(-1)
        out += [e.square().mean(-1).sqrt() / level[..., 0], series.amax(-1) / level[..., 0],
                *((e[..., i:] * e[..., :-i]).sum(-1) / power for i in (1, 2, 4))]
    teager = pieces((c[..., 1:-1].square() - c[..., 2:] * c[..., :-2]).abs())
    out.append(teager.amax(-1) / teager.mean(-1))
    return torch.stack(out, -1)


def analytic(x, dataset, safe=True):
    """Analytic signals and frequency-weighted partners at 100 Hz, per band.

    safe=False filters the bare window, as earlier analyses did. It exists only
    to measure how much those were affected by the window edges.
    """
    side = x.shape[-1] // 2 if safe else 0
    left = 2 * x[..., :1] - x[..., 1:side + 1].flip(-1)
    right = 2 * x[..., -1:] - x[..., -side - 1:-1].flip(-1)
    x = torch.cat([left, x, right], -1) if safe else x
    t = x.shape[-1]
    m = t * RATE // FS
    keep = slice(m // 4 + EDGE, m - m // 4 - EDGE) if safe else slice(None)
    spectrum = torch.fft.rfft(x)
    freq = np.arange(t // 2 + 1) * FS / t
    upper = UPPER.get(dataset, 45)
    out = []
    for _, lo, hi in BANDS:
        a, b = np.searchsorted(freq, (lo, min(hi, upper)))
        pad = torch.zeros((*x.shape[:-1], m), dtype=spectrum.dtype, device=x.device)
        pad[..., a:b] = spectrum[..., a:b] * (2 * m / t)
        weight = torch.as_tensor(freq[a:b], dtype=x.dtype, device=x.device)
        weighted = torch.zeros_like(pad)
        weighted[..., a:b] = pad[..., a:b] * weight
        out.append((torch.fft.ifft(pad)[..., keep], torch.fft.ifft(weighted)[..., keep], lo, min(hi, upper)))
    return out


def _orthogonal(z, zf):
    """z[c] without its zero-lag linear part in c'. Returns [B, c, c', T] stacks."""
    gram = (z @ z.conj().transpose(-1, -2)).real
    beta = gram / torch.diagonal(gram, dim1=-2, dim2=-1)[..., None, :]
    n = z.shape[-2]
    beta = beta * (1 - torch.eye(n, dtype=beta.dtype, device=beta.device))
    return (z[..., :, None, :] - beta[..., None] * z[..., None, :, :],
            zf[..., :, None, :] - beta[..., None] * zf[..., None, :, :])


@torch.no_grad()
def extract(x, dataset, start=0, seed=20261221, device="cpu", dtype=torch.float32, orth=True,
            safe=True):
    """Return {family: float32 [window, columns]} matching names().

    start is the absolute index of the first window, so surrogates are the same
    for any batching. Unavailable values stay NaN for training-set imputation.
    """
    x = torch.as_tensor(np.asarray(x, dtype=np.float64)).to(dtype).to(device)
    if x.ndim != 3 or x.shape[2] % (2 * PATCH) or x.shape[2] < 4 * FS:
        raise ValueError("expected [windows, channels, time] of whole patches, at least 4 s")
    if x.shape[1] != len(channels(dataset)):
        raise ValueError(f"unexpected montage for {dataset}: {x.shape[1]}")
    b, c, t = x.shape
    m = t * RATE // FS - 2 * EDGE * safe
    bad = (x.amax(-1) == x.amin(-1)) | ~torch.isfinite(x).all(-1)
    x = torch.where(bad[..., None], torch.nan, x)
    masks = [torch.as_tensor(np.flatnonzero(v), device=device) for v in classes(channels(dataset))]
    index = torch.as_tensor(arrangements(b, m, start, seed), device=device)
    signals = analytic(x, dataset, safe)
    bands = [Attributes(*s) for s in signals]
    out = {"marginal": torch.stack([_marginal(a) for a in bands], 2),
           "shape": _shape(x)}
    out = {k: summarize(v.movedim(1, -1)).flatten(1) for k, v in out.items()}
    same = []
    for a in bands:
        for v in (_sum(a.a, a.a), _sum(a.u, a.u).abs()):
            same.append(_by_class(v, masks))
    out["same"] = torch.stack(same, 1).flatten(1)

    for j, name in enumerate(ARRANGEMENTS):
        fast = [None, *(a.moved(index[j]) if j else a for a in bands[1:])]
        local, cross, temp = [], [], []
        whole = name in ("real", "perm")
        for kind in TYPES:
            for spec in specs(kind):
                low, high, k = bands[spec[0]], fast[spec[1]], (*spec, 1)[2]
                if whole and kind in MAIN:
                    value = couple(kind, low, high, k)
                    cross.append(_by_class(_strength(value), masks))
                    value = torch.diagonal(value, dim1=-2, dim2=-1)
                else:
                    value = couple(kind, low, high, k, dot=_dot)
                local.extend(summarize(v) for v in _views(value))
            if whole and kind in MAIN:
                for spec in specs(kind, True):
                    z = _patches(kind, bands[spec[0]], fast[spec[1]], (*spec, 1)[2])
                    temp.append(summarize(descriptors(z).movedim(1, -1)))
        out[f"local_{name}"] = torch.stack(local, 1).flatten(1)
        if whole:
            out[f"cross_{name}"] = torch.stack(cross, 1).flatten(1)
            out[f"temporal_{name}"] = torch.stack(temp, 1).flatten(1)

    if orth:
        # Slow c without c', fast c' without c. Both remove instantaneous mixing.
        pure = [Attributes(*_orthogonal(*s[:2]), *s[2:]) for s in signals]
        flipped = [None, *(a.swapped() for a in pure[1:])]
        for j in (0, ARRANGEMENTS.index("perm")):
            cross = []
            fast = [None, *(a.moved(index[j]) if j else a for a in flipped[1:])]
            for kind in MAIN:
                for spec in specs(kind):
                    value = couple(kind, pure[spec[0]], fast[spec[1]], (*spec, 1)[2], dot=_dot)
                    cross.append(_by_class(_strength(value), masks))
            out[f"orth_{ARRANGEMENTS[j]}"] = torch.stack(cross, 1).flatten(1)
    dead = bad.all(-1)
    result = {}
    for key, value in out.items():
        value = torch.where(dead[:, None] | ~torch.isfinite(value), torch.nan, value)
        result[key] = value.to(torch.float32).cpu().numpy()
    return result
