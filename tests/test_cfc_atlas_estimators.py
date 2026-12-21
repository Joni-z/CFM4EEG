"""Independent NumPy formula checks and reproducible CPU estimator audit."""
import json
import math
import platform
import time

import numpy as np
import pytest
import torch

from scripts.experiments import cfc_atlas_estimators as est
from scripts.experiments import cfc_atlas_features as atlas

SEED = 20261221
REFERENCE_METHODS = {
    "PAC": ("tort_mi", "canolty_mvl", "envelope_plv", "glm"),
    "AAC": ("spearman", "log_power", "patch_pearson"),
    "PPC": ("plv", "pli"),
    "PFC": ("circular_linear",),
}
COARSE = ((0, 2), (0, 3), (0, 4), (1, 3), (1, 4), (2, 4))
PHASE_RATIOS = ((0, 2, 3), (0, 2, 4), (1, 3, 3), (1, 3, 4), (2, 4, 3), (2, 4, 4))
FAST_BAND = {"PAC": "delta-beta", "AAC": "delta-beta", "PPC": "delta-alpha-1:4", "PFC": "delta-beta"}


@pytest.fixture(scope="module", autouse=True)
def one_cpu_thread():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(previous)


def rank(values):
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    return (np.cumsum(counts) - (counts + 1) / 2)[inverse]


def correlation(x, y):
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return np.nan
    return np.corrcoef(x, y)[0, 1]


def circular_regression(phi, y):
    model = np.column_stack((np.ones(len(phi)), np.cos(phi), np.sin(phi)))
    beta, _, model_rank, _ = np.linalg.lstsq(model, y, rcond=None)
    ss = np.sum((y - np.mean(y)) ** 2)
    if ss == 0 or model_rank < 3:
        return np.nan
    return np.sqrt(max(0, 1 - np.sum((y - model @ beta) ** 2) / ss))


def tort(phi, amplitude):
    limits = np.linspace(-np.pi, np.pi, 19)
    idx = np.clip(np.searchsorted(limits, phi, side="right") - 1, 0, 17)
    binned = np.bincount(idx, minlength=18)
    if np.any(binned == 0):
        return np.nan
    p = np.bincount(idx, amplitude, minlength=18) / binned
    p = p / np.sum(p)
    nonzero = p > 0
    return np.sum(p[nonzero] * np.log(18 * p[nonzero])) / np.log(18)


def fft_band(x, bounds, rate=200, downsample=2, drop=25):
    """Odd-reflect, perform a full complex inverse FFT, then sample and crop."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    pad = n // 2
    extended = np.pad(x, (pad, pad), mode="reflect", reflect_type="odd")
    freq = np.arange(len(extended)) * rate / len(extended)
    valid = (freq >= bounds[0]) & (freq < bounds[1])
    spectrum = np.where(valid, np.fft.fft(extended) * 2, 0)
    start = pad // downsample + drop
    keep = slice(start, start + n // downsample - 2 * drop)
    return tuple(np.fft.ifft(v)[::downsample][keep] for v in (spectrum, freq * spectrum))


def patch_summary(values):
    values = np.asarray(values)
    values = values[np.isfinite(values)]
    if not values.size:
        return np.repeat(np.nan, 6)
    return (values.mean(), values.std(), values.min(), values.max(), np.median(values),
            np.percentile(values, 75) - np.percentile(values, 25))


def reference_lead(x, dataset, idx):
    cap = {"tusz": 45, "iiic": 40, "isruc": 35}[dataset]
    bands = [(.5, 4), (4, 8), (8, 13), (13, 30), (30, cap)]
    z, zf = map(np.array, zip(*(fft_band(x, bounds) for bounds in bands)))
    phi, amp = np.angle(z), np.abs(z)
    alt = []
    for lo, hi in COARSE:
        env = amp[hi]
        env_phase = np.angle(fft_band(env, bands[lo], rate=100, downsample=1, drop=0)[0])
        alt.extend((tort(phi[lo], env[idx]), abs(np.sum(env[idx] * np.exp(1j * phi[lo]))) / np.sum(env),
                    abs(np.mean(np.exp(1j * (phi[lo] - env_phase[idx])))),
                    circular_regression(phi[lo], env[idx])))
    for lo, hi in COARSE:
        a, b = amp[lo], amp[hi][idx]
        alt.extend((correlation(rank(a), rank(b)), correlation(np.log(a ** 2), np.log(b ** 2)),
                    correlation(a.reshape(-1, 25).mean(1), b.reshape(-1, 25).mean(1))))
    for lo, hi, k in PHASE_RATIOS:
        delta = k * phi[lo] - phi[hi][idx]
        alt.extend((abs(np.mean(np.exp(1j * delta))), abs(np.mean(np.sign(np.sin(delta))))))
    for lo, hi in COARSE:
        fast_freq = np.real(zf[hi] / z[hi])
        padded = np.pad(fast_freq, 2, mode="edge")
        smooth = np.median(np.lib.stride_tricks.sliding_window_view(padded, 5), axis=-1)
        keep = np.ones(len(idx), dtype=bool)
        keep[np.argsort(amp[hi], kind="stable")[:len(idx) // 5]] = False
        alt.append(circular_regression(phi[lo][keep[idx]], smooth[idx][keep[idx]]))

    fine = {"PAC": [], "AAC": []}
    for slow in range(1, 13):
        half = .5 if slow <= 3 else 1.
        low_edges = (slow - half, slow + half)
        low = fft_band(x, low_edges)[0]
        u = np.exp(1j * np.angle(low))
        for fast in range(14, 43, 4):
            half = max(4, slow * 1.25)
            if fast - half <= low_edges[1] or fast + low_edges[1] > cap:
                continue
            high = np.abs(fft_band(x, (fast - half, min(fast + half, cap)))[0])[idx]
            r = np.mean(u * (high - np.mean(high))) / np.std(high)
            fine["PAC"].append(abs(r) / np.sqrt(max(.1, 1 - abs(np.mean(u)) ** 2)))
            fine["AAC"].append(correlation(np.abs(low), high))
    return np.array(alt), np.array(fine["PAC"] + fine["AAC"])


@pytest.mark.parametrize("dataset,length", [("tusz", 1000), ("iiic", 850), ("isruc", 2000)])
def test_extract_matches_numpy(dataset, length):
    rng = np.random.default_rng(603)
    x = rng.normal(size=(2, len(atlas.channels(dataset)), length))
    # Three valid leads in the first window, no valid leads in the second.
    x[0, 3:] = 7
    x[0, -1, 88] = np.nan
    x[1] = np.nan
    out = est.extract(x, dataset, start=17, seed=101, dtype=torch.float64)
    length = length // 2 - 50
    plan = atlas.arrangements(1, length, 17, 101)
    for label, j in (("real", 0), ("perm", 2)):
        expected = [reference_lead(v, dataset, plan[j, 0]) for v in x[0, :3]]
        alt, fine = map(np.asarray, zip(*expected))
        np.testing.assert_allclose(out[f"alt_{label}"][0], np.array([patch_summary(v) for v in alt.T]).ravel(),
                                   atol=2e-7, rtol=2e-6)
        np.testing.assert_allclose(out[f"fine_{label}"][0], fine.mean(0), atol=2e-7, rtol=2e-6)
    for key, values in out.items():
        assert values.shape == (2, len(est.names(dataset)[key]))
        assert values.dtype == np.float32
        assert np.isnan(values[1]).all()
        assert len(set(est.names(dataset)[key])) == values.shape[1]


def test_rank_ties_and_robust_trim():
    amplitudes = np.array([2., 1., 2., 5., 1., 3., 4., 3., 3., 6.])
    ranks, keep = est._ranks(torch.tensor(amplitudes))
    np.testing.assert_array_equal(ranks.numpy(), rank(amplitudes))
    np.testing.assert_array_equal(np.flatnonzero(~keep.numpy()), [1, 4])
    phi = np.linspace(-np.pi, np.pi, 10, endpoint=False)
    y = 3 + np.cos(phi) - 2 * np.sin(phi)
    y[[1, 4]] = 1000
    result = est._circular_linear(torch.tensor(np.exp(1j * phi)), torch.tensor(y), keep)
    np.testing.assert_allclose(result, circular_regression(phi[keep], y[keep]), atol=1e-12)
    assert float(result) > .999999


def test_pac_normalizations_and_biphase_and_ppc_lag():
    phi = torch.linspace(-math.pi, math.pi, 181, dtype=torch.float64)[:-1]
    unit = torch.exp(1j * phi)
    amplitude = 2 + torch.cos(phi)
    for metric in (lambda a: est._tort_mi(phi, a), lambda a: est._canolty_mvl(unit, a),
                   lambda a: est._circular_linear(unit, a)):
        torch.testing.assert_close(metric(amplitude), metric(15 * amplitude))
    biphasic = 2 + torch.cos(2 * phi)
    assert est._tort_mi(phi, biphasic) > .01
    assert est._canolty_mvl(unit, biphasic) < 1e-12
    assert est._circular_linear(unit, biphasic) < 1e-12
    assert torch.isnan(est._tort_mi(torch.zeros_like(phi), amplitude))
    zero_lag = est._phase_metrics(torch.ones_like(unit))
    assert tuple(map(float, zero_lag)) == (1., 0.)
    lagged = est._phase_metrics(torch.ones_like(unit) * 1j)
    assert tuple(map(float, lagged)) == (1., 1.)


def test_cohort_cells_and_batch_surrogates():
    assert [len(est.fine_cells(k)) for k in ("tusz", "iiic", "isruc")] == [62, 47, 33]
    x = np.random.default_rng(11).normal(size=(3, 6, 1000)).astype(np.float32)
    out = est.extract(x, "isruc", start=5, seed=47)
    tail = est.extract(x[1:], "isruc", start=6, seed=47)
    other = est.extract(x, "isruc", start=5, seed=48)
    for key, a in out.items():
        np.testing.assert_allclose(a[1:], tail[key], atol=2e-6)
        if key.endswith("_perm"):
            assert np.nanmax(np.abs(a - other[key])) > .001
        else:
            np.testing.assert_array_equal(a, other[key])
    assert sum(name.startswith("PPC|") for name in est.names()["alt_real"]) == 72


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA unavailable")
def test_cuda_batch_agrees_with_cpu():
    x = np.random.default_rng(17).normal(size=(3, 16, 2000)).astype(np.float32)
    expected = est.extract(x, "tusz", start=117)
    result = est.extract(torch.tensor(x, device="cuda"), "tusz", start=117, device="cuda")
    for key in result:
        # CPU/GPU roundoff can move individual samples over a PLI sign, rank or MI bin edge.
        np.testing.assert_allclose(result[key], expected[key], atol=.003, rtol=.003)


def synthetic(kind, index, size):
    """Independent 30 s records, retaining their central 10 s at 0 dB."""
    arms = ("noise", "PAC", "AAC", "PPC", "PFC", "uncoupled", "amplitude_only", "transient", "PAC_biphasic")
    assert kind in arms
    rng = np.random.default_rng([SEED, arms.index(kind), index])
    t = np.arange(6000) / 200
    shape = (size, 16, 1)
    noise = rng.standard_normal((*shape[:2], len(t)))
    spec = np.fft.rfft(noise)
    spec[..., 0] = 0
    spec[..., 1:] /= np.sqrt(np.arange(1, spec.shape[-1]))
    noise = np.fft.irfft(spec)[..., 2000:4000]
    noise /= np.sqrt(np.mean(noise ** 2, axis=-1, keepdims=True))
    if kind == "noise":
        return noise.astype(np.float32)
    strength = rng.uniform(.15, .90, size=(size, 1, 1))
    phase = lambda: rng.uniform(-np.pi, np.pi, size=shape)
    low_freq = rng.uniform(2.72, 2.96, size=(size, 1, 1)) if kind == "PPC" else rng.uniform(
        2.80, 3.20, size=(size, 1, 1))
    slow_phase = 2 * np.pi * low_freq * t + phase()
    if kind == "PPC":
        slow_phase += .23 * np.sin(2 * np.pi * rng.uniform(.30, .60, shape) * t + phase())
    fast_freq = rng.uniform(21.5, 22.5, size=(size, 1, 1))
    fast_phase = 2 * np.pi * fast_freq * t + phase()
    slow, fast = np.cos(slow_phase), np.cos(fast_phase)
    if kind in ("PAC", "PAC_biphasic"):
        harmonic = 2 if kind == "PAC_biphasic" else 1
        fast *= 1 + strength * np.cos(harmonic * slow_phase + phase())
    if kind == "AAC":
        envelope = np.cos(2 * np.pi * rng.uniform(.24, .42, shape) * t + phase())
        # Keep the shared modulation signed and vary the envelope correlation.
        other = np.cos(2 * np.pi * rng.uniform(.54, .71, shape) * t + phase())
        fast *= 1 + .7 * (strength * envelope + (1 - strength) * other)
        slow *= 1 + .7 * envelope
    if kind == "PPC":
        error = 3 * (1 - strength) * np.sin(2 * np.pi * rng.uniform(.32, .65, shape) * t + phase())
        fast = np.cos(4 * slow_phase + phase() + error)
    if kind == "PFC":
        fast = np.cos(fast_phase + 1.35 * strength * np.sin(slow_phase + phase()))
    if kind == "amplitude_only":
        # Independent fast envelope change, with unchanged slow generator and carriers.
        fast *= 1 + .9 * np.cos(2 * np.pi * rng.uniform(.28, .55, shape) * t + phase())
    source = slow + fast
    if kind == "transient":
        # One 12-ms-FWHM broadband spike per lead. The time is shared across leads.
        center = rng.uniform(12, 18, size=(size, 1, 1))
        source = rng.choice([-1., 1.], size=shape) * np.exp(-.5 * ((t - center) / .005) ** 2)
        source = np.broadcast_to(source, noise.shape[:2] + (len(t),))
    source = source[..., 2000:4000]
    source = source / np.sqrt(np.mean(source ** 2, axis=-1, keepdims=True))
    return (source + noise).astype(np.float32)


def auc(pos, neg):
    ranks = rank(np.concatenate((pos, neg))) + 1
    return (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def run_audit():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    data = {}
    arms = ("noise", "PAC", "AAC", "PPC", "PFC", "uncoupled", "amplitude_only", "transient", "PAC_biphasic")
    batch, count = 8, 200
    alt_names, main_names = est.names("tusz"), atlas.names()
    for offset, arm in enumerate(arms):
        chunks = {}
        for i in range(0, count, batch):
            x = synthetic(arm, i, batch)
            start = offset * count + i
            result = est.extract(x, "tusz", start=start)
            atlas_out = atlas.extract(x, "tusz", start=start, orth=False)
            for key, v in {**result, **atlas_out}.items():
                if key in (*alt_names, "local_real", "local_perm"):
                    chunks.setdefault(key, []).append(v)
        data[arm] = {key: np.concatenate(v) for key, v in chunks.items()}
        print(f"completed {arm}: {count} windows", flush=True)

    def score(arm, family, column):
        name_map = main_names if family == "local" else alt_names
        real = data[arm][f"{family}_real"][:, name_map[f"{family}_real"].index(column)]
        perm = data[arm][f"{family}_perm"][:, name_map[f"{family}_perm"].index(column)]
        assert np.isfinite(real).all() and np.isfinite(perm).all()
        return real, real - perm

    rows = {}
    for kind, methods in REFERENCE_METHODS.items():
        band = FAST_BAND[kind]
        view = "signed" if kind == "AAC" else "abs"
        oracle = f"{kind}|{band}|{view}|mean"
        columns = [("atlas", "local", oracle)]
        columns += [(m, "alt", f"{kind}|{band}|{m}|mean") for m in methods]
        if kind in ("PAC", "AAC"):
            columns.append(("fine", "fine", f"{kind}|3-22Hz|{view}|mean"))
        for method, family, column in columns:
            r, d = score(kind, family, column)
            rr, dd = score(kind, "local", oracle)
            n, nd = score("noise", family, column)
            _, amp = score("amplitude_only", family, column)
            _, loose = score("uncoupled", family, column)
            _, spike = score("transient", family, column)
            values = [correlation(rank(r), rank(rr)), correlation(rank(d), rank(dd)),
                      auc(r, n), auc(d, nd), auc(amp, loose), auc(spike, nd)]
            if kind == "PAC":
                _, bi = score("PAC_biphasic", family, column)
                values.append(auc(bi, nd))
            rows[f"{kind}/{method}"] = values

    # Descriptive maxima on the same windows, alongside the fixed 3 x 22-Hz cell.
    fine = {}
    for kind in ("PAC", "AAC"):
        values = (data[kind]["fine_real"] - data[kind]["fine_perm"]).mean(0)
        positions = [j for j, name in enumerate(alt_names["fine_real"]) if name.startswith(kind)]
        fine[kind] = [(alt_names["fine_real"][j], float(values[j]))
                      for j in sorted(positions, key=lambda j: values[j], reverse=True)[:5]]

    x = synthetic("noise", 0, batch)
    est.extract(x, "tusz")
    speeds = []
    for repeat in range(3):
        begin = time.perf_counter()
        for step in range(8):
            est.extract(x, "tusz", start=step * batch + repeat * 64)
        speeds.append(64 / (time.perf_counter() - begin))
    print(json.dumps({"rows": rows, "fine_top": fine, "windows_per_second": speeds,
                      "platform": platform.platform(), "processor": platform.processor(),
                      "torch": str(torch.__version__), "threads": torch.get_num_threads(),
                      "cuda": torch.cuda.is_available()}, indent=2, allow_nan=False))


if __name__ == "__main__":
    run_audit()
