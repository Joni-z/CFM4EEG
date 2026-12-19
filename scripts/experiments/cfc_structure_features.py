"""Whole-window CFC descriptors and matched controls, sampled at 200 Hz.

All transforms are local to one row. Call extract on small batches (e.g. 16
windows) with start=the absolute window index, and a split-specific seed.
Output columns are per channel, unscaled, with NaN for unavailable estimates.
No thresholds, target information, fitting or imputation are applied here.
"""
import numpy as np

PATCH = 50
LAGS = tuple(range(2, 9))
N_SHUFFLE = 8
NARROW = ((2, 4), (4, 6), (6, 9), (9, 13), (13, 19), (19, 28), (28, 45))
FINE = ((13, 17), (17, 21), (21, 25), (25, 30))
NAMES = (
    "P", "B", "H", "R", "Rshuffle", "Rorder", "Renv", "Rphase",
    "Hppc", "cycles", "active", "Bnorm", "fine1", "fine2", "fine3", "fine4",
    "env1", "env2", "env3", "env4", "AACdg", "AACtg", "AACsync", "AACshift",
    "AACmirror", "PLV", "PLVnull", *(f"lag{i}" for i in LAGS),
)


def _unit(z):
    return z / np.maximum(np.abs(z), 1e-300)


def _carrier(phase, beta, envelope):
    """Match mechanism_indicators._cep including earliest peak ties."""
    n, samples = phase.shape
    row, off = np.nonzero(np.diff(phase, axis=-1) < -np.pi)
    cycles = np.maximum(np.bincount(row, minlength=n) - 1, 0)
    h = np.full(n, np.nan)
    if not len(row):
        return h, cycles
    # Inter-wrap runs ending in a different row (and the last run) are
    # discarded. Include them in reduceat only to close each full cycle.
    edges = row * samples + off + 1
    valid = np.flatnonzero(row[:-1] == row[1:])
    amp = envelope.ravel()
    maxima = np.maximum.reduceat(amp, edges)
    lengths = np.diff(edges, append=amp.size)
    hits = np.flatnonzero(amp[edges[0]:] == np.repeat(maxima, lengths)) + edges[0]
    peaks = hits[np.searchsorted(hits, edges[valid])]
    z = _unit(beta.ravel()[peaks])
    idx = row[valid]
    re = np.bincount(idx, weights=z.real, minlength=n)
    im = np.bincount(idx, weights=z.imag, minlength=n)
    np.divide(np.hypot(re, im), cycles, out=h, where=cycles >= 4)
    return h, cycles


def _energy(z):
    return np.square(np.abs(z)).sum(-1)


def _dot_lag(z, lag):
    return (z[..., lag:] * z[..., :-lag].conj()).real.sum(-1)


def _curve(z):
    power = _energy(z)
    scale = np.where(power > 0, power, np.nan)
    return np.stack([_dot_lag(z, lag) / scale for lag in LAGS], axis=-1)


def _shuffle(z, permutations):
    # [window, channel, patch] -> [window, shuffle, channel, patch]
    return np.take_along_axis(z[:, None], permutations[:, :, None], axis=-1)


def _randomness(n, channels, m, start, seed):
    """One random stream per window. Patch permutations shared across leads."""
    order = np.empty((n, N_SHUFFLE, m), dtype=np.intp)
    phase = np.empty((n, channels, m))
    for i in range(n):
        rng = np.random.default_rng([seed, start + i])
        order[i] = rng.random((N_SHUFFLE, m)).argsort(axis=-1)
        phase[i] = rng.uniform(-np.pi, np.pi, size=(channels, m))
    return order, phase


def _recurrence(out, z, order, phase):
    """v6_cluster.peak, surrogate peaks and permutation-centered lag dots."""
    m = z.shape[-1]
    raw = _curve(z)
    out["R"] = raw.max(-1)
    peaks = _curve(_shuffle(z, order)).max(-1)
    out["Rshuffle"] = peaks[:, 0]
    out["Rorder"] = out["R"] - peaks.mean(1)
    out["Rphase"] = _curve(np.abs(z) * np.exp(1j * phase)).max(-1)
    # A lag contributes M-lag uniform ordered distinct pairs under a shuffle.
    # Center each lag separately. Rorder above includes re-selection of max.
    ratio = np.abs(z.sum(-1))**2 / _energy(z) - 1
    for i, lag in enumerate(LAGS):
        out[f"lag{lag}"] = raw[..., i] - ratio * ((m-lag) / (m * (m-1)))


def _center(x):
    return x - x.mean(-1, keepdims=True)


def _correlation(a, b):
    """Signed Pearson coefficient on already centered samples."""
    return (a * b).sum(-1) / np.sqrt(_energy(a) * _energy(b))


def _mirror(dataset, channels):
    if channels == 16 and dataset in ("tuev", "iiic", "chbmit", "tuab", "tusz"):
        return np.arange(16) ^ 4
    if channels == 6 and dataset == "isruc":
        return (np.arange(6) + 3) % 6
    return None


def _envelope(out, delta, beta, theta, gamma, dataset):
    # Envelope CV, then lag-1 dot normalized by full centered patch energy.
    m = delta.shape[-1] // PATCH
    slow, fast = [_center(a.reshape(*a.shape[:-1], m, PATCH).mean(-1))
                  for a in (delta, beta)]
    out["env1"] = delta.std(-1) / delta.mean(-1)
    out["env2"] = beta.std(-1) / beta.mean(-1)
    out["env3"] = _dot_lag(slow, 1) / _energy(slow)
    out["env4"] = _dot_lag(fast, 1) / _energy(fast)
    out["Renv"] = _curve(fast).max(-1)
    g = _center(gamma)
    out["AACdg"] = _correlation(_center(delta), g)
    out["AACtg"] = _correlation(_center(theta), g)
    # Fixed-band timing comparison. Common valid-lead mask for all 3 arms.
    # The L1 study used learned filters and variable shifts instead.
    sync = np.abs(_correlation(slow, fast))
    shift = np.abs(_correlation(slow, np.roll(fast, m // 2, axis=-1)))
    mirror = _mirror(dataset, delta.shape[1])
    if mirror is None:
        cross = np.full_like(sync, np.nan)
    else:
        cross = np.abs(_correlation(slow, fast[:, mirror]))
        good = np.isfinite(sync) & np.isfinite(sync[:, mirror])
        sync[~good] = shift[~good] = cross[~good] = np.nan
    out.update(AACsync=sync, AACshift=shift, AACmirror=cross)


@np.errstate(divide="ignore", invalid="ignore")
def extract(x, dataset, start=0, seed=1219):
    """Return name -> float64 [window,channel] for [window,channel,time] EEG.

    Half-open FFT bands, whole-window means and 250 ms nonoverlapping patches.
    P/B/H use the mechanism grid and R uses v6_cluster. Hppc is the pairwise
    version of H on the same >=4-cycle support. Bnorm normalizes each time point
    by its active count (empty set contributes zero). Fine controls are raw
    log sums of squared FFT moduli. PLV measures theta phase minus twice delta
    phase. PLVnull permutes whole theta patches by the Rshuffle permutation.
    """
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 3 or x.shape[2] % PATCH or x.shape[2] <= PATCH * max(LAGS):
        raise ValueError("expected [windows, channels, time] with >=9 full patches")
    n, c, t = x.shape
    m = t // PATCH
    upper = {"isruc": 35, "iiic": 40}.get(dataset, 45)
    freq = np.fft.rfftfreq(t, 1 / 200)
    ft = np.fft.fft(x)
    work = np.zeros_like(ft)

    def bins(lo, hi):
        return slice(*np.searchsorted(freq, (lo, min(hi, upper))))

    def analytic(lo, hi):
        s = bins(lo, hi)
        work[..., s] = 2 * ft[..., s]
        a = np.fft.ifft(work)
        work[..., s] = 0
        return a

    out = {}
    delta = analytic(.5, 4)
    theta = analytic(4, 8)
    beta = analytic(13, 30)
    amp = np.abs(beta)
    phase = np.angle(delta)
    h, cycles = _carrier(phase.reshape(-1, t), beta.reshape(-1, t), amp.reshape(-1, t))
    out["H"] = h.reshape(n, c)
    out["cycles"] = cycles.reshape(n, c).astype(float)
    out["Hppc"] = ((out["cycles"] * out["H"]**2 - 1) / (out["cycles"] - 1))
    order, random_phase = _randomness(n, c, m, start, seed)
    unit = np.exp(1j * phase)
    u = _center(amp) * unit
    ref = _unit(u.sum(-1, keepdims=True))
    projection = (u * ref.conj()).real
    w = np.maximum(projection.reshape(n, c, m, PATCH).sum(-1), 0)
    out["P"] = w.sum(-1)**2 / _energy(w)
    _recurrence(out, u.reshape(n, c, m, PATCH).sum(-1), order, random_phase)
    del u, ref, beta, phase
    ptheta = _unit(theta)
    low = (unit**2).conj()
    out["PLV"] = np.abs((low * ptheta).mean(-1))
    perm = order[:, 0, None, :, None]
    shuffled = np.take_along_axis(ptheta.reshape(n, c, m, PATCH), perm, axis=2)
    out["PLVnull"] = np.abs((low * shuffled.reshape(n, c, t)).mean(-1))
    del low, ptheta, shuffled, unit
    _envelope(out, np.abs(delta), amp, np.abs(theta), np.abs(analytic(30, 45)), dataset)
    del delta, theta, amp
    for i, band in enumerate(FINE, 1):
        out[f"fine{i}"] = np.log(_energy(ft[..., bins(*band)]))
    weight = np.maximum(projection, 0)
    del projection
    active = np.zeros(x.shape, dtype=np.uint8)
    aligned = np.zeros_like(ft)
    for band in NARROW:
        v = analytic(*band)
        a = np.abs(v)
        elevated = a >= 2 * np.median(a, axis=-1, keepdims=True)
        active += elevated
        aligned += np.where(elevated, v / np.maximum(a, 1e-300), 0)
    mass = weight.sum(-1)
    acc = weight * np.abs(aligned)
    out["B"] = acc.sum(-1) / mass
    out["active"] = (weight * active).sum(-1) / mass
    out["Bnorm"] = (acc / np.maximum(active, 1)).sum(-1) / mass
    bad = (np.ptp(x, axis=-1) == 0) | ~np.isfinite(x).all(-1)
    return {key: np.where(bad | ~np.isfinite(out[key]), np.nan, out[key]) for key in NAMES}
