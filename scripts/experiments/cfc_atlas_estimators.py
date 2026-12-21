"""Within-lead estimator and passband sensitivity checks for CFC atlas v2."""
import math

import torch

if __package__:
    from .cfc_atlas_features import (
        ARRANGEMENTS, BANDS, EDGE, FS, PATCH, RATE, STATS, UPPER,
        _name, analytic, arrangements, channels, distant, specs, summarize,
    )
else:
    from cfc_atlas_features import (
        ARRANGEMENTS, BANDS, EDGE, FS, PATCH, RATE, STATS, UPPER,
        _name, analytic, arrangements, channels, distant, specs, summarize,
    )

METHODS = {
    "PAC": ("tort_mi", "canolty_mvl", "envelope_plv", "glm"),
    "AAC": ("spearman", "log_power", "patch_pearson"),
    # Distant ratios are 1:3 and 1:4. A two-band quadratic triplet needs 1:2.
    "PPC": ("plv", "pli"),
    "PFC": ("circular_linear",),
}
PAIRS = tuple(p for p in specs("PAC") if distant(p))
RATIOS = tuple(p for p in specs("PPC") if distant(p))
PHASE_BINS = 18
MEDIAN_SAMPLES = 5


def fine_cells(dataset=""):
    """(slow center, fast center, slow edges, fast edges), in Hz."""
    upper = UPPER.get(dataset, 45)
    cells = []
    for slow in range(1, 13):
        half_slow = .5 if slow <= 3 else 1
        slow_band = slow - half_slow, slow + half_slow
        half_fast = max(4, 1.25 * slow)
        for fast in range(14, 43, 4):
            fast_band = fast - half_fast, min(fast + half_fast, upper)
            if fast_band[0] > slow_band[1] and (
                fast_band[0] <= fast - slow_band[1]
                and fast_band[1] >= fast + slow_band[1]
            ):
                cells.append((slow, fast, slow_band, fast_band))
    return tuple(cells)


def names(dataset=""):
    """Column names for the cohort. The default upper frequency is 45 Hz."""
    alt = [f"{kind}|{_name(pair)}|{method}|{stat}"
           for kind, methods in METHODS.items()
           for pair in (RATIOS if kind == "PPC" else PAIRS)
           for method in methods for stat in STATS]
    fine = [f"{kind}|{slow}-{fast}Hz|{view}|mean"
            for kind, view in (("PAC", "abs"), ("AAC", "signed"))
            for slow, fast, _, _ in fine_cells(dataset)]
    return {"alt_real": alt, "alt_perm": alt, "fine_real": fine, "fine_perm": fine}


def _gather(series, index):
    # [B,...,T] with the same [B,T] index broadcast over bands and leads.
    index = index.reshape(index.shape[0], *([1] * (series.ndim - 2)), index.shape[-1])
    return series.gather(-1, index.expand_as(series))


def _unit(z):
    return z / z.abs()


def _tort_mi(phase, amp):
    # Replace unknown phases only for scatter indices. Such leads remain missing.
    angle = torch.where(torch.isfinite(phase), phase, 0)
    bins = ((angle + math.pi) * (PHASE_BINS / (2 * math.pi))).long().clamp(0, PHASE_BINS - 1)
    empty = amp.new_zeros((*amp.shape[:-1], PHASE_BINS))
    count = empty.scatter_add(-1, bins, torch.ones_like(amp))
    means = empty.scatter_add(-1, bins, amp) / count
    p = means / means.sum(-1, keepdim=True)
    mi = (torch.special.xlogy(p, p).sum(-1) / math.log(PHASE_BINS) + 1).clamp(0, 1)
    return torch.where(torch.isfinite(phase).all(-1), mi, torch.nan)


def _canolty_mvl(unit, amp):
    return (unit * amp).mean(-1).abs() / amp.mean(-1)


def _center(x):
    return x - x.mean(-1, keepdim=True)


def _pearson(x, y):
    x, y = _center(x), _center(y)
    return (x * y).mean(-1) / (x.square().mean(-1) * y.square().mean(-1)).sqrt()


def _circular_linear(unit, y, keep=None):
    """Multiple correlation of y with cos(phi), sin(phi) and an intercept."""
    x, z = unit.real, unit.imag
    if keep is None:
        x, z, y = _center(x), _center(z), _center(y)
    else:
        keep = keep & torch.isfinite(x) & torch.isfinite(z) & torch.isfinite(y)
        count = keep.sum(-1, keepdim=True)
        x, z, y = (torch.where(keep, v - torch.where(keep, v, 0).sum(-1, keepdim=True) / count, 0)
                   for v in (x, z, y))
    xx, zz, yy = (v.square().sum(-1) for v in (x, z, y))
    xz, xy, zy = ((a * b).sum(-1) for a, b in ((x, z), (x, y), (z, y)))
    det = xx * zz - xz.square()
    r2 = (zz * xy.square() + xx * zy.square() - 2 * xz * xy * zy) / (det * yy)
    valid = (det > torch.finfo(x.dtype).eps * xx * zz) & (yy > 0)
    return torch.where(valid, r2.clamp(0, 1).sqrt(), torch.nan)


def _phase_metrics(delta):
    plv = delta.mean(-1).abs()
    pli = delta.imag.sign().mean(-1).abs()
    return plv, torch.where(torch.isfinite(plv), pli, torch.nan)


def _ranks(amp):
    """Average ranks for ties, plus the stable indices used to trim amplitude."""
    sorted_amp, order = amp.sort(dim=-1, stable=True)
    t = amp.shape[-1]
    pos = torch.arange(t, device=amp.device).expand_as(order)
    changed = sorted_amp[..., 1:] != sorted_amp[..., :-1]
    boundary = torch.ones_like(changed[..., :1])
    first = torch.where(torch.cat((boundary, changed), -1), pos, 0).cummax(-1).values
    last = torch.where(torch.cat((changed, boundary), -1), pos, t - 1).flip(-1).cummin(-1).values.flip(-1)
    sorted_rank = (first + last).to(amp.dtype) * .5
    rank = torch.empty_like(amp).scatter(-1, order, sorted_rank)
    keep = torch.empty_like(order, dtype=torch.bool).scatter(-1, order, pos >= t // 5)
    return rank, keep


def _patch_means(amp):
    return amp.unflatten(-1, (-1, PATCH)).mean(-1)


def _median_frequency(z, zf):
    # zf is the analytic derivative divided by 2 pi i (Hz). Smooth in the
    # original order, so neither the median nor the amplitude trim sees seams.
    f = (z.conj() * zf).real / z.abs().square()
    half = MEDIAN_SAMPLES // 2
    f = torch.cat((f[..., :1].expand(*f.shape[:-1], half), f,
                   f[..., -1:].expand(*f.shape[:-1], half)), -1)
    return f.unfold(-1, MEDIAN_SAMPLES, 1).median(-1).values


def _safe_spectrum(x, rate):
    side = x.shape[-1] // 2
    x = torch.cat((2 * x[..., :1] - x[..., 1:side + 1].flip(-1), x,
                   2 * x[..., -1:] - x[..., -side - 1:-1].flip(-1)), -1)
    freq_dtype = torch.float32 if x.device.type == "mps" else torch.float64
    freq = torch.arange(x.shape[-1] // 2 + 1, device=x.device, dtype=freq_dtype) * rate / x.shape[-1]
    return torch.fft.rfft(x), freq, x.shape[-1]


def _filtered(spectrum, freq, length, output_length, bands):
    # Batched one-sided analytic bands. Shrinking Fs only changes the FFT
    # normalization because every selected bin lies strictly below 50 Hz.
    edges = torch.as_tensor(bands, dtype=freq.dtype, device=freq.device)
    take = (freq >= edges[:, :1]) & (freq < edges[:, 1:])
    masked = torch.where(take[:, None, None, :], spectrum[None], 0)
    return torch.fft.ifft(masked, n=output_length) * (2 * output_length / length)


def _envelope_units(amp):
    phases = {}
    for high in {q for _, q in PAIRS}:
        lows = [lo for lo, hi in PAIRS if hi == high]
        spectrum, freq, length = _safe_spectrum(amp[high], RATE)
        inner = amp.shape[-1] // 2
        z = _filtered(spectrum, freq, length, length, [BANDS[lo][1:] for lo in lows])
        phases.update(zip(((lo, high) for lo in lows), _unit(z[..., inner:inner + amp.shape[-1]])))
    return phases


def _alternative(signals, perm, bad):
    z = torch.stack([v[0] for v in signals])
    amp, unit = z.abs(), _unit(z)
    phase = z.angle()
    ranks, keep = _ranks(amp)
    log_power = 2 * amp.clamp_min(torch.finfo(amp.dtype).tiny).log()
    frequencies = torch.stack([_median_frequency(v, v_f) for v, v_f, _, _ in signals])
    env_unit = _envelope_units(amp)
    out = {}
    for label, move in (("real", lambda v: v), ("perm", lambda v: _gather(v.movedim(0, 1), perm).movedim(0, 1))):
        amp_fast, unit_fast, ranks_fast, log_fast, freq_fast, keep_fast = map(
            move, (amp, unit, ranks, log_power, frequencies, keep))
        patch_slow, patch_fast = _patch_means(amp), _patch_means(amp_fast)
        values = []
        for lo, hi in PAIRS:
            env = env_unit[lo, hi]
            if label == "perm":
                env = _gather(env, perm)
            values.extend((_tort_mi(phase[lo], amp_fast[hi]), _canolty_mvl(unit[lo], amp_fast[hi]),
                           (unit[lo] * env.conj()).mean(-1).abs(),
                           _circular_linear(unit[lo], amp_fast[hi])))
        for lo, hi in PAIRS:
            values.extend((_pearson(ranks[lo], ranks_fast[hi]), _pearson(log_power[lo], log_fast[hi]),
                           _pearson(patch_slow[lo], patch_fast[hi])))
        for lo, hi, k in RATIOS:
            values.extend(_phase_metrics(unit[lo] ** k * unit_fast[hi].conj()))
        values.extend(_circular_linear(unit[lo], freq_fast[hi], keep_fast[hi]) for lo, hi in PAIRS)
        stack = torch.stack(values, 1).masked_fill(bad[:, None, :], torch.nan)
        out[f"alt_{label}"] = summarize(stack).flatten(1)
    return out


def _fine(x, dataset, perm):
    cells = fine_cells(dataset)
    spectrum, freq, length = _safe_spectrum(x, FS)
    output_length = length * RATE // FS
    left = output_length // 4 + EDGE
    inner = slice(left, left + perm.shape[-1])
    out = {"real": ([], []), "perm": ([], [])}
    for slow in sorted({cell[0] for cell in cells}):
        group = [cell for cell in cells if cell[0] == slow]
        bands = [group[0][2], *(cell[3] for cell in group)]
        z = _filtered(spectrum, freq, length, output_length, bands)[..., inner]
        slow_unit = _unit(z[0])
        spread = (1 - slow_unit.mean(-1).abs().square()).clamp_min(.1).sqrt()
        slow_amp, fast_amp = z[0].abs(), z[1:].abs()
        for label, high in (("real", fast_amp), ("perm", _gather(fast_amp.movedim(0, 1), perm).movedim(0, 1))):
            high = _center(high)
            norm = high.square().mean(-1).sqrt()
            pac = (slow_unit * high).mean(-1).abs() / (norm * spread)
            low = _center(slow_amp)
            aac = (low * high).mean(-1) / (low.square().mean(-1).sqrt() * norm)
            out[label][0].append(pac.nanmean(-1))
            out[label][1].append(aac.nanmean(-1))
    return {f"fine_{label}": torch.cat((*pac, *aac), 0).T for label, (pac, aac) in out.items()}


@torch.no_grad()
def extract(x, dataset, start=0, seed=20261221, device="cpu", dtype=torch.float32):
    """Extract cohort-specific families as NumPy float32 [window, columns]."""
    x = torch.as_tensor(x, device=device, dtype=dtype)
    if x.ndim != 3 or x.shape[-1] % (2 * PATCH) or x.shape[-1] < 4 * FS:
        raise ValueError("expected [windows, channels, time] of whole patches, at least 4 s")
    if x.shape[1] != len(channels(dataset)):
        raise ValueError(f"unexpected montage for {dataset}: {x.shape[1]}")
    length = x.shape[-1] * RATE // FS - 2 * EDGE
    bad = (x.amax(-1) == x.amin(-1)) | ~torch.isfinite(x).all(-1)
    x = x.masked_fill(bad[..., None], torch.nan)
    perm = arrangements(x.shape[0], length, start, seed)[ARRANGEMENTS.index("perm")]
    perm = torch.as_tensor(perm.copy(), device=device)
    signals = [(z[..., :length], zf[..., :length], lo, hi) for z, zf, lo, hi in analytic(x, dataset)]
    out = _alternative(signals, perm, bad)
    out.update(_fine(x, dataset, perm))
    return {k: v.masked_fill(~torch.isfinite(v), torch.nan).to(torch.float32).cpu().numpy()
            for k, v in out.items()}
