"""Mechanism indicators for measured PAC: harmonicity, persistence, broadband alignment.

Plan: experiments/audits/mechanism-grid-plan-20261214.md. One unit is a
(signal, band pair). Bands and the Tort modulation index follow the Tang
descriptors X001-X003 (experiments/audits/feature-priors-features-20261209.md):
rectangular FFT masks, analytic signal by doubling positive bins, 18 phase bins.

- harmonicity: carrier-envelope phase locking. Once per slow cycle, the phase
  of the fast-band analytic signal is read at the moment of its largest
  amplitude in that cycle; the indicator is the resultant length of these
  phases over cycles, with the Rayleigh statistic cycles * length**2. When the
  fast band holds harmonics of the slow waveform every cycle repeats the same
  fast waveform and the length is near 1; when the fast band is a separate
  oscillation the phases are uniform. It asks the question of the time-locked
  index (Dellavale et al. 2020) and of the phase-phase criterion of Giehl et
  al. 2021, anchored on the fast envelope so that jitter of the slow phase
  estimate does not enter.
- persistence: effective number of 0.25 s patches that carry the coupling. The
  patch contribution is the projection of sum_t (A_fast - mean A_fast) exp(i
  phase_slow) on the direction of the window total (the mean-vector form of
  PAC, Canolty et al. 2006); the effective number is the participation ratio of
  the positive contributions.
- broadband alignment: number of narrow sub-bands that are elevated and
  phase-aligned at the moments that carry the coupling. A sub-band is elevated
  at t when its amplitude is at least twice its window median; B(t) is the
  length of the sum of unit phasors of the elevated sub-bands (0 to 7). The
  indicator is the mean of B(t) weighted by the positive instantaneous coupling
  contribution. Brief transients and sharp edges align many bands at one moment
  (Kovach et al. 2018; Aru et al. 2015).
"""
import numpy as np

FS = 200
BANDS = {"delta": (0.5, 4.0), "theta": (4.0, 8.0), "alpha": (8.0, 13.0), "beta": (13.0, 30.0), "gamma": (30.0, 45.0)}
PAIRS = (("delta", "beta"), ("theta", "gamma"), ("alpha", "gamma"))
PAIR_NAMES = tuple(f"{a}-{b}" for a, b in PAIRS)
NARROW = ((2.0, 4.0), (4.0, 6.0), (6.0, 9.0), (9.0, 13.0), (13.0, 19.0), (19.0, 28.0), (28.0, 45.0))
PATCH = 50          # 0.25 s
N_BINS = 18
MIN_CYCLES = 4
ELEVATED = 2.0
ROWS = ("N", "W", "T", "unassigned")


def analytic(spectrum: np.ndarray, freqs: np.ndarray, band, n: int) -> np.ndarray:
    """Analytic band signal from a full FFT [..., n]; band is [low, high)."""
    mask = (freqs >= band[0]) & (freqs < band[1])
    return np.fft.ifft(np.where(mask, 2 * spectrum, 0), n=n, axis=-1)


def tort_mi(phase: np.ndarray, amplitude: np.ndarray):
    """Tort MI and preferred phase-bin centre, [..., T] -> [...]."""
    index = np.minimum(((phase + np.pi) / (2 * np.pi) * N_BINS).astype(int), N_BINS - 1)
    flat_i, flat_a = index.reshape(-1, index.shape[-1]), amplitude.reshape(-1, amplitude.shape[-1])
    offset = np.arange(len(flat_i))[:, None] * N_BINS
    total = np.bincount((flat_i + offset).ravel(), flat_a.ravel(), len(flat_i) * N_BINS).reshape(-1, N_BINS)
    count = np.bincount((flat_i + offset).ravel(), minlength=len(flat_i) * N_BINS).reshape(-1, N_BINS)
    mean = np.divide(total, count, out=np.zeros_like(total), where=count > 0)
    p = mean / np.maximum(mean.sum(1, keepdims=True), 1e-300)
    entropy = -(p * np.log(np.where(p > 0, p, 1))).sum(1)
    mi = (np.log(N_BINS) - entropy) / np.log(N_BINS)
    centre = -np.pi + (mean.argmax(1) + 0.5) * 2 * np.pi / N_BINS
    return mi.reshape(phase.shape[:-1]), centre.reshape(phase.shape[:-1])


def _cep(slow_phase, fast):
    """Carrier-envelope phase locking for one signal; returns (length, cycles)."""
    wraps = np.flatnonzero(np.diff(slow_phase) < -np.pi) + 1
    if len(wraps) < MIN_CYCLES + 1:
        return np.nan, max(len(wraps) - 1, 0)
    amplitude = np.abs(fast)
    peaks = np.array([a + amplitude[a:b].argmax() for a, b in zip(wraps[:-1], wraps[1:])])
    unit = fast[peaks] / np.maximum(amplitude[peaks], 1e-300)
    return float(np.abs(unit.mean())), len(peaks)


def indicators(signals: np.ndarray) -> dict:
    """[N, T] float signals at 200 Hz -> per-pair arrays [N, 3] (and patches [N, 3, P])."""
    x = np.asarray(signals, np.float64)
    n = x.shape[-1]
    freqs = np.fft.fftfreq(n, 1 / FS)
    spectrum = np.fft.fft(x, axis=-1)
    band = {name: analytic(spectrum, freqs, edges, n) for name, edges in BANDS.items()}
    narrow = np.stack([analytic(spectrum, freqs, edges, n) for edges in NARROW])
    narrow_amp = np.abs(narrow)
    elevated = narrow_amp >= ELEVATED * np.median(narrow_amp, axis=-1, keepdims=True)
    congruency = np.abs(np.sum(np.where(elevated, narrow / np.maximum(narrow_amp, 1e-300), 0), 0))   # [N, T]
    del narrow, narrow_amp, elevated
    patches = n // PATCH
    out = {k: np.full((len(x), len(PAIRS)), np.nan) for k in ("mi", "harmonicity", "persistence", "broadband", "cycles")}
    out["patch"] = np.zeros((len(x), len(PAIRS), patches))
    for p, (slow, fast) in enumerate(PAIRS):
        phase, amplitude = np.angle(band[slow]), np.abs(band[fast])
        mi, preferred = tort_mi(phase, amplitude)
        out["mi"][:, p] = mi
        z = (amplitude - amplitude.mean(1, keepdims=True)) * np.exp(1j * phase)
        direction = z.sum(1, keepdims=True)
        direction = direction / np.maximum(np.abs(direction), 1e-300)
        contribution = np.maximum((z * np.conj(direction)).real, 0)                    # [N, T]
        per_patch = np.maximum((z * np.conj(direction)).real[:, :patches * PATCH]
                               .reshape(len(x), patches, PATCH).sum(2), 0)
        out["patch"][:, p] = per_patch
        out["persistence"][:, p] = per_patch.sum(1) ** 2 / np.maximum((per_patch ** 2).sum(1), 1e-300)
        out["broadband"][:, p] = (contribution * congruency).sum(1) / np.maximum(contribution.sum(1), 1e-300)
        for i in range(len(x)):
            out["harmonicity"][i, p], out["cycles"][i, p] = _cep(phase[i], band[fast][i])
    out["rayleigh"] = out["cycles"] * out["harmonicity"] ** 2
    return out


THRESHOLDS = dict(persistence_brief=6.0, persistence_sustained=10.0, broadband_low=0.6, broadband_high=1.2,
                  rayleigh_low=3.0, rayleigh_high=4.6)


def assign(ind: dict, thresholds: dict = THRESHOLDS) -> np.ndarray:
    """Row index per unit (0 N, 1 W, 2 T, 3 unassigned); the gate on MI is applied by the caller.

    T: coupling concentrated in few patches and broadband-aligned.
    W: sustained and carrier-envelope locked (Rayleigh p < 0.01).
    N: sustained, not locked (Rayleigh p > 0.05) and not broadband-aligned.
    Everything else, including units with too few slow cycles, is unassigned.
    """
    z, s, b = ind["rayleigh"], ind["persistence"], ind["broadband"]
    sustained = s >= thresholds["persistence_sustained"]
    brief = s <= thresholds["persistence_brief"]
    row = np.full(z.shape, 3)
    row[sustained & (z <= thresholds["rayleigh_low"]) & (b <= thresholds["broadband_low"])] = 0
    row[sustained & (z >= thresholds["rayleigh_high"])] = 1
    row[brief & (b >= thresholds["broadband_high"])] = 2
    return row
