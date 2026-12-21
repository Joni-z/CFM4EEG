"""Independent float64/complex128 reference for the CFC atlas extractor."""
from itertools import combinations

import numpy as np
import pytest
import torch

from scripts.experiments import cfc_atlas_features as atlas

BANDS = (("delta", .5, 4), ("theta", 4, 8), ("alpha", 8, 13),
         ("beta", 13, 30), ("gamma", 30, 45))
TYPES = ("PAC", "AAC", "PPC", "PFC", "AFC", "FFC")
COMPLEX = ("PAC", "PPC", "PFC")
PAIRS = tuple(combinations(range(5), 2))
RATIOS = ((0, 1, 2), (0, 2, 3), (0, 2, 4), (1, 2, 2), (1, 3, 3),
          (1, 3, 4), (2, 3, 2), (2, 4, 3), (2, 4, 4), (3, 4, 2))
TIME_PAIRS = ((0, 3), (0, 4), (1, 3), (1, 4))
TIME_RATIOS = ((0, 2, 3), (1, 3, 3), (1, 3, 4), (2, 4, 3))
ARRANGEMENTS = ("real", "shift", "perm", "perm2")
MONTAGES = {
    "tusz": ("FP1-F7", "F7-T3", "T3-T5", "T5-O1", "FP2-F8", "F8-T4", "T4-T6", "T6-O2",
             "FP1-F3", "F3-C3", "C3-P3", "P3-O1", "FP2-F4", "F4-C4", "C4-P4", "P4-O2"),
    "isruc": ("F3-A2", "C3-A2", "O1-A2", "F4-A1", "C4-A1", "O2-A1"),
}
MIRROR = (
    ("FP1-F7", "FP2-F8"), ("F7-T3", "F8-T4"), ("T3-T5", "T4-T6"), ("T5-O1", "T6-O2"),
    ("FP1-F3", "FP2-F4"), ("F3-C3", "F4-C4"), ("C3-P3", "C4-P4"), ("P3-O1", "P4-O2"),
    ("F3-A2", "F4-A1"), ("C3-A2", "C4-A1"), ("O1-A2", "O2-A1"),
)


@pytest.fixture(scope="module", autouse=True)
def one_cpu_thread():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(previous)


def reference_indices(length, start, seed):
    """Rebuild the documented gather from the seeded sequence of draws."""
    rng = np.random.default_rng([seed, start])
    lag = rng.integers(100, length - 99)
    result = [np.arange(length), (np.arange(length) + lag) % length]
    for _ in range(2):
        count = max(4, length // 100)
        fractions = rng.dirichlet(np.ones(count))
        cuts = [0]
        position = 0.
        for fraction in fractions:
            position += 40 + fraction * (length - 40 * count)
            cuts.append(round(position))
        cuts[-1] = length
        best = length + 1
        for _ in range(40):
            order = rng.permutation(count)
            candidate = []
            for block in order:
                candidate.extend(range(cuts[block], cuts[block + 1]))
            same = sum(abs(i - j) < 25 for i, j in enumerate(candidate))
            if same < best:
                keep, best = candidate, same
            if same == 0:
                break
        result.append(np.array(keep))
    return result


def analytic_window(x, dataset, safe=True):
    """Band-limit the positive half of a full FFT, then sample every other time."""
    length = x.shape[-1] // 2
    if safe:
        extended = np.empty((len(x), 4 * length))
        for i, row in enumerate(x):
            extended[i, :length] = 2 * row[0] - row[length:0:-1]
            extended[i, length:3*length] = row
            extended[i, 3*length:] = 2 * row[-1] - row[-2:-length-2:-1]
        x = extended
    keep = slice(length // 2 + 25, 3 * length // 2 - 25) if safe else slice(None)
    retained = length - 50 if safe else length
    f = np.fft.fftfreq(x.shape[-1], d=1 / 200)
    bands = []
    for _, lower, upper in BANDS:
        upper = min(upper, 35) if dataset == "isruc" else upper
        mask = (f >= lower) & (f < upper)
        z = np.full((len(x), 2, retained), complex(np.nan, np.nan))
        for n, channel in enumerate(x):
            if np.ptp(channel) == 0 or not np.isfinite(channel).all():
                continue
            spectrum = np.where(mask, 2 * np.fft.fft(channel), 0)
            z[n, 0] = np.fft.ifft(spectrum)[::2][keep]
            z[n, 1] = np.fft.ifft(f * spectrum)[::2][keep]
        bands.append((z, lower, upper))
    return bands


def attributes(z, lower, upper):
    analytic, weighted = z
    if not np.isfinite(analytic).all():
        return np.full((4, len(analytic)), complex(np.nan, np.nan))
    a = np.abs(analytic)
    power = a ** 2
    f = np.clip(np.real(analytic.conj() * weighted) / np.maximum(power, 1e-20), lower, upper)
    u = analytic / np.maximum(a, 1e-20)
    return np.array((a, u, f, power))


def normalized_weights(low, high, kind):
    if kind == "FFC":
        w = low[3].real * high[3].real
    elif kind in ("AFC", "PFC"):
        w = high[3].real
    else:
        w = np.ones_like(low[3].real)
    return w / np.sum(w)


def relation_inputs(kind, low, high, k):
    x = {"PAC": low[1], "AAC": low[0].real, "PPC": low[1] ** k,
         "PFC": low[1], "AFC": low[0].real, "FFC": low[2].real}[kind]
    y = {"PAC": high[0].real, "AAC": high[0].real, "PPC": high[1],
         "PFC": high[2].real, "AFC": high[2].real, "FFC": high[2].real}[kind]
    return x, y


def coefficient(kind, low, high, k=1):
    if not (np.isfinite(low).all() and np.isfinite(high).all()):
        return complex(np.nan, np.nan) if kind in COMPLEX else np.nan
    x, y = relation_inputs(kind, low, high, k)
    w = normalized_weights(low, high, kind)
    dx, dy = x - np.dot(w, x), y - np.dot(w, y)
    spread = np.dot(w, abs(dx) ** 2)
    if kind == "PAC":
        spread = max(.1, spread)
    variance = spread * np.dot(w, abs(dy) ** 2)
    return np.dot(w * dx, dy.conj()) / np.sqrt(variance)


def patch_values(kind, low, high, k):
    if not (np.isfinite(low).all() and np.isfinite(high).all()):
        return np.full(len(low[0]) // 25, np.nan)
    x, y = relation_inputs(kind, low, high, k)
    w = normalized_weights(low, high, kind)
    dy = y - np.dot(w, y)
    # PAC and PFC use the uncentered slow phase for patch contributions.
    # AAC and PPC use centered inputs on both sides.
    dx = x - np.dot(w, x) if kind in ("AAC", "PPC") else x
    return np.array([np.sum((w * dx * dy.conj())[j:j + 25]) for j in range(0, len(x), 25)])


def temporal(sequence):
    if not np.isfinite(sequence).all():
        return [np.nan] * 9
    m = len(sequence)
    total = sum(sequence)
    angle = total / abs(total) if total else 0
    projection = [max(0., (a * angle.conjugate()).real) for a in sequence]
    energy = sum(abs(a) ** 2 for a in sequence)
    p = sum(projection) ** 2 / sum(a*a for a in projection) / m if any(projection) else np.nan
    k = abs(sum(a / abs(a) if a else 0 for a in sequence)) / m
    # Direct expectation over all m(m-1) ordered pairs of unequal patch indices.
    shuffled = sum(
        (a * b.conjugate()).real for i, a in enumerate(sequence)
        for j, b in enumerate(sequence) if i != j
    ) / (m * (m - 1))
    lag = []
    for d in range(2, 9):
        delayed = sum((sequence[j + d] * sequence[j].conjugate()).real for j in range(m - d))
        lag.append((delayed - (m - d) * shuffled) / energy if energy else np.nan)
    return [p, k, *lag]


def residual(target, other):
    denominator = np.vdot(other[0], other[0]).real
    beta = np.vdot(other[0], target[0]).real / denominator
    return target - beta * other


def electrode_classes(channels):
    groups = [[] for _ in range(4)]
    for i, x in enumerate(channels):
        for j, y in enumerate(channels):
            if i == j:
                continue
            left = int(x.split("-")[0][-1]) % 2
            right = int(y.split("-")[0][-1]) % 2
            if left == right:
                shared = bool(set(x.split("-")).intersection(y.split("-")))
                groups[0 if shared else 1].append((i, j))
            else:
                mirror = any({x, y} == set(pair) for pair in MIRROR)
                groups[2 if mirror else 3].append((i, j))
    return groups


def summary(values):
    x = np.asarray(values, dtype=np.float64)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return [np.nan] * 6
    q25, middle, q75 = np.quantile(x, [.25, .50, .75])
    return [x.mean(), x.std(), x.min(), x.max(), middle, q75 - q25]


def marginal(att):
    if not np.isfinite(att).all():
        return [np.nan] * 14
    a, u, f, w = att
    a, f, w = a.real, f.real, w.real
    standardized = (a - a.mean()) / a.std()
    envelope = np.array([np.mean(standardized[i:i+25]) for i in range(0, len(a), 25)])
    envelope -= envelope.mean()
    lags = [np.dot(envelope[d:], envelope[:-d]) / np.dot(envelope, envelope)
            for d in range(1, 9)]
    center = np.average(f, weights=w)
    fsd = np.sqrt(np.average((f - center) ** 2, weights=w))
    within = coefficient("AFC", att, att)
    return [a.std() / a.mean(), np.mean(standardized ** 3), *lags, fsd,
            abs(u.mean()), abs(np.mean(u ** 2)), within]


def broadband(channel):
    if np.ptp(channel) == 0 or not np.isfinite(channel).all():
        return [np.nan] * 19
    c = channel - channel.mean()
    diff = c[1:] - c[:-1]
    dd = diff[1:] - diff[:-1]
    sd = np.sqrt(np.mean(c*c))
    sd_diff = np.sqrt(np.mean(diff*diff))
    mobility = sd_diff / sd
    values = [np.log(np.mean(abs(diff))), np.mean(c**4) / sd**4,
              np.mean(c**3) / sd**3, mobility, np.sqrt(np.mean(dd*dd))/sd_diff/mobility,
              np.max(abs(c))/sd, np.max(abs(diff))/sd, np.mean(c[1:]*c[:-1] < 0)]

    def patch_mean(x):
        x = np.pad(x, (0, len(c)-len(x)))
        return np.array([np.mean(x[t:t+50]) for t in range(0, len(c), 50)])

    for series in (np.sqrt(patch_mean(c*c)), patch_mean(abs(diff))):
        centered = series - series.mean()
        values.extend((series.std()/series.mean(), series.max()/series.mean()))
        for lag in (1, 2, 4):
            values.append(np.dot(centered[lag:], centered[:-lag]) / np.dot(centered, centered))
    teager = patch_mean(abs(c[1:-1]**2 - c[:-2]*c[2:]))
    return [*values, teager.max()/teager.mean()]


def reference_extract(window, dataset, start, seed):
    bands = analytic_window(window, dataset)
    plain = [[attributes(raw, lo, hi) for raw in data] for data, lo, hi in bands]
    grouped = electrode_classes(MONTAGES[dataset])
    n = len(window)
    pair_attributes = {}
    with np.errstate(invalid="ignore", divide="ignore"):
        for pairs in grouped:
            for i, j in pairs:
                pair_attributes[i, j] = [attributes(residual(data[i], data[j]), lo, hi)
                                          for data, lo, hi in bands]
    result = {"marginal": [], "same": [], "shape": []}
    for statistic in zip(*(broadband(channel) for channel in window)):
        result["shape"].extend(summary(statistic))
    for band in plain:
        for statistic in zip(*(marginal(a) for a in band)):
            result["marginal"].extend(summary(statistic))
        for measure in ("envelope", "phase"):
            for pairs in grouped:
                if measure == "envelope":
                    values = [coefficient("AAC", band[i], band[j]) for i, j in pairs]
                else:
                    values = [abs(np.mean(band[i][1] * band[j][1].conj())) for i, j in pairs]
                result["same"].extend(summary(values))

    for name, index in zip(ARRANGEMENTS, reference_indices(window.shape[-1] // 2 - 50, start, seed)):
        local, cross, orth, timing = [], [], [], []
        whole = name in ("real", "perm")
        moved = [[att[:, index] for att in band] for band in plain]
        for kind in TYPES:
            for spec in RATIOS if kind == "PPC" else PAIRS:
                lo, hi = spec[:2]
                k = spec[2] if len(spec) == 3 else 1
                coefs = np.array([coefficient(kind, plain[lo][i], moved[hi][i], k)
                                  for i in range(n)])
                local.extend(summary(abs(coefs)))
                if kind in COMPLEX:
                    with np.errstate(invalid="ignore"):
                        axis = coefs ** 2 / np.maximum(abs(coefs), 1e-20)
                    local.extend(summary(axis.real))
                    local.extend(summary(axis.imag))
                else:
                    local.extend(summary(coefs))
                if whole and kind in TYPES[:4]:
                    for pairs in grouped:
                        raw, pure = [], []
                        for i, j in pairs:
                            raw.append(coefficient(kind, plain[lo][i], moved[hi][j], k))
                            pure.append(coefficient(kind, pair_attributes[i, j][lo],
                                                    pair_attributes[j, i][hi][:, index], k))
                        cross.extend(summary(abs(np.array(raw)) if kind in COMPLEX else raw))
                        orth.extend(summary(abs(np.array(pure)) if kind in COMPLEX else pure))
            if whole and kind in TYPES[:4]:
                for spec in TIME_RATIOS if kind == "PPC" else TIME_PAIRS:
                    lo, hi = spec[:2]
                    k = spec[2] if len(spec) == 3 else 1
                    desc = [temporal(patch_values(kind, plain[lo][i], moved[hi][i], k))
                            for i in range(n)]
                    for statistic in zip(*desc):
                        timing.extend(summary(statistic))
        result[f"local_{name}"] = local
        if whole:
            result[f"cross_{name}"] = cross
            result[f"orth_{name}"] = orth
            result[f"temporal_{name}"] = timing
    return result


def windows(dataset, seconds):
    rng = np.random.default_rng([321, seconds])
    n = len(MONTAGES[dataset])
    t = np.arange(-seconds * 200, 2 * seconds * 200) / 200
    data = rng.normal(size=(2, n, len(t)))
    for j in range(n):
        slow = 2 * np.pi * (2.6 + .1 * (j % 4)) * t + .2 * j
        fast = 2 * np.pi * (19.0 + .2 * j) * t
        drift = .6 * np.sin(2 * np.pi * .8 * t + j)
        data[1, j] *= .26
        data[1, j] += (1 + drift) * np.cos(slow)
        data[1, j] += (1 + .7 * np.cos(slow)) * np.cos(fast + drift)
        data[1, j] += .5 * np.cos(2 * slow + drift)
        if j:
            data[1, j] += .44 * data[1, 0]
    size = seconds * 200
    return data[..., size:2*size].copy()


@pytest.mark.parametrize(("dataset", "seconds"), [("tusz", 10), ("tusz", 5), ("isruc", 30)])
def test_numpy_reference_for_every_coefficient_and_descriptor(dataset, seconds):
    data = windows(dataset, seconds)
    if seconds == 5:
        data[1, 0] = 3.25
    seed, start = 463, 997
    got = atlas.extract(data, dataset, seed=seed, start=start, dtype=torch.float64)
    axes = atlas.names()
    assert got.keys() == axes.keys()
    for family, result in got.items():
        assert result.shape == (2, len(axes[family]))
    for row, window in enumerate(data):
        wanted = reference_extract(window, dataset, start + row, seed)
        for family, values in wanted.items():
            np.testing.assert_allclose(got[family][row], values, rtol=2e-6, atol=2e-7,
                                       equal_nan=True, err_msg=f"{dataset} {seconds}s {row} {family}")
    for family in got:
        if family.startswith(("local_", "cross_", "orth_")):
            mins_and_maxes = [i for i, name in enumerate(axes[family])
                              if name.rsplit("|", 1)[-1] in ("min", "max")]
            assert np.nanmax(abs(got[family][:, mins_and_maxes])) <= 1 + 1e-7


def test_batching_absolute_index_and_all_flat():
    x = windows("isruc", 5)
    x = np.concatenate([x, np.full_like(x[:1], 17.)])
    kwargs = {"seed": 18, "dtype": torch.float64}
    together = atlas.extract(x, "isruc", start=731, **kwargs)
    for i, row in enumerate(x):
        separate = atlas.extract(row[None], "isruc", start=731+i, **kwargs)
        for family, values in separate.items():
            np.testing.assert_allclose(values[0], together[family][i], atol=1e-7,
                                       rtol=1e-6, equal_nan=True)
            if i == 2:
                assert np.isnan(values).all(), family


@pytest.mark.parametrize("dataset", MONTAGES)
def test_class_masks(dataset):
    montage = MONTAGES[dataset]
    masks = atlas.classes(montage)
    assert atlas.channels(dataset) == montage
    actual = [set(zip(*np.nonzero(m))) for m in masks]
    assert actual == [set(pairs) for pairs in electrode_classes(montage)]
    np.testing.assert_array_equal(masks.sum(axis=0), ~np.eye(len(montage), dtype=bool))


@pytest.mark.parametrize("seconds", [5, 10, 30])
def test_surrogates_preserve_joint_samples_and_uncut_delays(seconds):
    n = seconds * 100 - 50
    x = windows("isruc", seconds)[:1]
    got = atlas.arrangements(1, n, 77, 11)[:, 0]
    np.testing.assert_array_equal(got, reference_indices(n, 77, 11))
    bands = atlas.analytic(torch.from_numpy(x), "isruc")
    for z, zf, lo, hi in bands:
        attrs = atlas.Attributes(z, zf, lo, hi)
        for index in got:
            inverse = np.argsort(index)
            np.testing.assert_array_equal(index[inverse], np.arange(n))
            moved = attrs.moved(torch.from_numpy(index[None]))
            # Restoring complete multichannel, multiattribute tuples proves that
            # every pointwise marginal and simultaneous same-band statistic is kept.
            for name in ("a", "u", "w", "f", "q"):
                original = getattr(attrs, name).numpy()
                value = getattr(moved, name).numpy()
                np.testing.assert_array_equal(value[..., inverse], original)
                for delay in (1, 25, 50, 200):
                    kept = np.where(index[delay:] - index[:-delay] == delay)[0]
                    np.testing.assert_array_equal(value[..., kept + delay], original[..., index[kept] + delay])
                    np.testing.assert_array_equal(value[..., kept], original[..., index[kept]])
            for name in ("scale", "sd", "fvar", "umean"):
                np.testing.assert_array_equal(getattr(attrs, name), getattr(moved, name))
    # Actual exported baseline fields are computed from the original timeline.
    a = atlas.extract(x, "isruc", seed=11, orth=False)
    b = atlas.extract(x, "isruc", seed=12, orth=False)
    for family in ("marginal", "shape", "same"):
        np.testing.assert_array_equal(a[family], b[family])


def test_finite_only_summaries_and_exact_patch_boundaries():
    np.testing.assert_allclose(atlas.summarize(torch.tensor([1., 2., float("nan")])),
                               [1.5, .5, 1., 2., 1.5, .5])
    rng = np.random.default_rng(81)
    z = np.zeros((4, 40), dtype=complex)
    z[0, 4] = 1j
    z[1, 2:12] = 1j
    z[2, 2::4] = 1j
    z[3, 2 + 4 * np.arange(10) + rng.integers(-1, 2, 10)] = 1j
    expected = [temporal(row) for row in z]
    np.testing.assert_allclose(atlas.descriptors(torch.from_numpy(z)), expected, atol=1e-12)


@pytest.mark.parametrize(("dataset", "seconds"), [("tusz", 5), ("tusz", 10), ("isruc", 30)])
def test_odd_reflection_and_edge_trim(dataset, seconds):
    x = windows(dataset, seconds)[1:2]
    x[..., 0] += 9.0
    for safe in (False, True):
        reference = analytic_window(x[0], dataset, safe=safe)
        got = atlas.analytic(torch.from_numpy(x), dataset, safe=safe)
        for (z, zf, lo, hi), (ref, l, h) in zip(got, reference):
            assert (lo, hi) == (l, h)
            assert z.shape[-1] == seconds * 100 - 50 * safe
            np.testing.assert_allclose(z.numpy()[0], ref[:, 0], atol=2e-13)
            np.testing.assert_allclose(zf.numpy()[0], ref[:, 1], atol=2e-12)


def test_distant_specs_and_polarity_axes():
    for kind in TYPES:
        specs = RATIOS if kind == "PPC" else PAIRS
        assert atlas.specs(kind) == specs
        assert sum(atlas.distant(s) for s in specs) == 6
        assert all(atlas.distant(s) for s in atlas.specs(kind, temporal=True))
    value = torch.tensor([.3 + .4j, 0j, -.7j], dtype=torch.complex128)
    with np.errstate(invalid="ignore"):
        ref = value.numpy() ** 2 / np.maximum(abs(value.numpy()), 1e-20)
    np.testing.assert_allclose(atlas._views(value)[1:], [ref.real, ref.imag])
    np.testing.assert_array_equal(atlas._views(-value), atlas._views(value))


def test_pac_slow_phase_spread_floor():
    phase = np.linspace(-.2, .2, 450)
    slow = np.array([np.ones_like(phase), np.exp(1j * phase), np.ones_like(phase),
                     np.ones_like(phase)])
    envelope = 1 + .4*np.sin(phase)
    rapid = np.exp(1j * np.linspace(0, 80*np.pi, len(phase)))
    high = np.array([envelope, rapid, np.full_like(phase, 20), envelope**2])
    a = atlas.Attributes(torch.from_numpy(slow[1]), torch.from_numpy(slow[1]), .5, 4)
    b = atlas.Attributes(torch.from_numpy(envelope*rapid), torch.from_numpy(20*envelope*rapid), 13, 30)
    wanted = coefficient("PAC", slow, high)
    assert abs(wanted) < .5
    np.testing.assert_allclose(atlas.couple("PAC", a, b, dot=atlas._dot), wanted, atol=1e-12)
