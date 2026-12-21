"""Local CPU calibration of the CFC atlas on frozen multichannel generators."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from itertools import combinations
from pathlib import Path

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                 "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
import sklearn
import torch
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedShuffleSplit

if __package__:
    from . import cfc_atlas_features as atlas
else:
    import cfc_atlas_features as atlas

PLAN = Path(__file__).resolve().parents[2] / "experiments/audits/cfc-atlas-20261221/plan.md"
DURATIONS = (5, 10, 30)
DOSES = (0, 10)
N, BOOT, BATCH = 256, 1000, 32
PRIMARY = {kind: (0, 2, 4) if kind == "PPC" else (0, 3) for kind in atlas.TYPES}
CONFOUNDS = ("noise", "independent_envelopes", "single_transient", "periodic_spikes",
             "nonsinusoidal", "common_drift", "steep_noise", "drift_8hz",
             "drift_13hz", "drift_30hz", "independent_beta_bursts")
BORDERS = ("drift_8hz", "drift_13hz", "drift_30hz", "independent_beta_bursts")
NULLS = ("fast_envelope_persistence", "delta_frequency", "beta_burst_rate", "alpha_drift", "noise_slope")
CLASS_ROWS = (*NULLS, "broadband_event_rate", *atlas.MAIN)
CLASS_N, CLASS_SECONDS = 1200, 10
C_GRID = (1e-4, 1e-3, 1e-2, 1e-1)
EVENTS = ("single", "clustered", "jittered", "regular")
SPATIAL = ("mixed_local_PAC", "true_cross_PAC", "mixed_true_cross_PAC",
           "true_cross_AAC", "mixed_true_cross_AAC")
ARR = ("real", "shift", "perm", "perm2")
DESCRIPTORS = ("P", "K", *(f"lag_{j}" for j in range(2, 9)))



def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open("x") as f:
        json.dump(value, f, sort_keys=True, ensure_ascii=False, allow_nan=False,
                  separators=(",", ":"))
        f.write("\n")


def stream(seed, *keys):
    return np.random.default_rng([seed, *keys])


def key(spec):
    low, high = (atlas.BANDS[i][0] for i in spec[:2])
    return f"{low}-{high}" + (f"-1:{spec[2]}" if len(spec) == 3 else "")


def rms(x):
    return np.sqrt(np.mean(np.square(x), axis=-1, keepdims=True))


def context_time(seconds):
    return np.arange(-seconds * atlas.FS, 2 * seconds * atlas.FS) / atlas.FS


def center(x, seconds):
    width = seconds * atlas.FS
    return x[..., width:2*width]


def colored(rng, n, leads, seconds, slope=None):
    """Generate a three-window 1/f^slope process and draw its center window."""
    width = 3 * seconds * atlas.FS
    f = np.fft.rfftfreq(width, 1 / atlas.FS)
    slope = rng.uniform(.75, 1.25, (n, leads, 1)) if slope is None else slope
    spectrum = np.fft.rfft(rng.normal(size=(n, leads, width)).astype(np.float32))
    spectrum[..., 0] = 0
    spectrum[..., 1:] *= f[1:] ** (-np.asarray(slope) / 2)
    selected = center(np.fft.irfft(spectrum, n=width), seconds).copy()
    selected -= selected.mean(-1, keepdims=True)
    return selected / rms(selected)


def background(seed, seconds, dose, reference=False, slope=None):
    """Independent colored leads plus a weak shared colored background."""
    rng = stream(seed, seconds, dose, int(reference), 24 if slope is None else 25)
    rows = []
    for begin in range(0, N, BATCH):
        traces = colored(rng, min(BATCH, N - begin), 17, seconds, slope)
        mix = traces[:, 1:] + .15 * traces[:, :1]
        rows.append((mix / rms(mix)).astype(np.float32))
    return np.concatenate(rows)


def geometry(spec, rng):
    """Fix a continuous carrier distribution inside each intended passband."""
    (lo, hi), (fast_lo, fast_hi) = (atlas.BANDS[i][1:] for i in spec[:2])
    if len(spec) == 3:
        ratio = spec[2]
        lo, hi = max(lo, (fast_lo + .25) / ratio), min(hi, (fast_hi - .25) / ratio)
    midpoint = (lo + hi) / 2
    half = min(.23, (hi - lo) / 4)
    slow = rng.uniform(midpoint - half, midpoint + half, (N, 1))
    if len(spec) == 3:
        return slow, ratio * slow
    fast = rng.uniform((fast_lo + fast_hi) / 2 - .15, (fast_lo + fast_hi) / 2 + .15, (N, 1))
    return slow, fast


def pulse_train(t, centers, width):
    value = np.zeros((*centers.shape[:-1], len(t)))
    for i in range(centers.shape[-1]):
        value += np.exp(-.5 * ((t - centers[..., i, None]) / width) ** 2)
    return value


def border_source(kind, seconds, rng):
    t = context_time(seconds)
    shape = (N, 1)
    theta = rng.uniform(-np.pi, np.pi, shape)
    if kind == "independent_beta_bursts":
        f = rng.uniform(27.8, 29.5, shape)
        points = rng.uniform(-seconds, 2*seconds, (N, 4*seconds))
        widths = rng.uniform(.15, .24, shape)
        envelope = .10 + .90 * pulse_train(t, points, widths)
        slow = np.cos(2*np.pi*rng.uniform(1.8, 3.0, shape)*t + rng.uniform(-np.pi, np.pi, shape))
        fast = envelope * np.cos(2*np.pi*f*t + theta)
        return center(slow, seconds), center(fast, seconds)
    border = int(kind.split("_")[1][:-2])
    hz = rng.uniform(.31, .56, shape)
    phase = 2*np.pi*border*t + theta + 1.4/hz * np.sin(2*np.pi*hz*t + rng.uniform(-np.pi, np.pi, shape))
    x = center(np.cos(phase), seconds)
    return x, np.zeros_like(x)


def synth(kind, spec, seconds, rng, event=None):
    """Return the separated slow and fast mechanisms, plus the carrier geometry."""
    t = context_time(seconds)
    slow, fast = geometry(spec, rng)
    phase = lambda: rng.uniform(-np.pi, np.pi, (N, 1))
    p = 2 * np.pi * slow * t + phase()
    q = 2 * np.pi * fast * t + phase()
    gate = np.ones_like(t)
    if event is not None:
        regular = np.arange(-seconds + .5, 2*seconds, 1.)
        if event == "single":
            times = rng.uniform(.6, seconds - .6, (N, 1))
        elif event == "clustered":
            spacing = .31 * np.arange(seconds)
            center_cluster = rng.uniform(.4, seconds - spacing[-1] - .4, (N, 1)) + spacing
            left = rng.uniform(-seconds, -spacing[-1] - .4, (N, 1)) + spacing
            right = rng.uniform(seconds + .4, 2*seconds - spacing[-1], (N, 1)) + spacing
            times = np.concatenate([left, center_cluster, right], axis=1)
        else:
            times = regular + rng.uniform(-.06, .06, (N, 1))
            if event == "jittered":
                times = times + rng.uniform(-.30, .30, times.shape)
        gate = np.zeros((N, t.size))
        for event_center in times.T:
            gate = np.maximum(gate, np.exp(-.5 * ((t - event_center[:, None]) / .105) ** 2))

    mod_hz = rng.uniform(.71, .88, (N, 1))
    carrier = 2 * np.pi * mod_hz * t + phase()
    other = 2 * np.pi * rng.uniform(.71, .88, (N, 1)) * t + phase()
    a, b = 1., 1.
    if kind == "PAC":
        b = 1 + .90 * gate * np.cos(p + phase())
    elif kind == "AAC":
        a = 1 + .80 * gate * np.cos(carrier)
        b = 1 + .80 * gate * np.cos(carrier)
    elif kind == "PPC":
        # Shared phase trajectory and separate smooth phase noises for the two oscillators.
        shared = p + .12 * np.sin(carrier)
        p = shared + .04 * np.sin(other)
        locked = spec[2] * shared + phase() + .08 * np.sin(carrier + phase())
        if event is None:
            q = locked
        else:
            q = locked + (1 - gate) * 2.6 * np.sin(other)
    elif kind == "PFC":
        q = q + .65 * gate * np.sin(p + phase())
    elif kind == "AFC":
        a = 1 + .80 * gate * np.cos(carrier)
        q = q + .90 * gate * np.sin(carrier)
    elif kind == "FFC":
        p = p + .70 * gate * np.sin(carrier)
        q = q + .95 * gate * np.sin(carrier)
    elif kind == "independent_envelopes":
        a = 1 + .80 * np.cos(carrier)
        b = 1 + .80 * np.cos(other)
    elif kind == "common_drift":
        drift = np.sin(2 * np.pi * rng.uniform(.16, .28, (N, 1)) * t + phase())
        a = b = 1 + .85 * drift
    elif kind in ("single_transient", "periodic_spikes"):
        onset = rng.uniform(.25, seconds - .25, (N, 1)) if kind == "single_transient" else (
            rng.uniform(-.35, .35, (N, 1)) + rng.uniform(.91, 1.07, (N, 1)) * np.arange(-seconds, 2*seconds))
        pulse = np.zeros((N, t.size))
        for start in onset.T:
            pulse += np.exp(-.5 * ((t - start[:, None]) / .010) ** 2)
        selected = center(pulse, seconds)
        return selected, np.zeros_like(selected), slow
    elif kind == "nonsinusoidal":
        wave = np.exp(2.5 * (np.cos(p) - 1))
        selected = center(wave, seconds)
        return selected, np.zeros_like(selected), slow
    else:
        raise ValueError(kind)
    return center(a * np.cos(p), seconds), center(b * np.cos(q), seconds), slow


def inject(noise, slow, fast, dose, spatial=None):
    """Calibrate signal power relative to noise before any instantaneous mixing."""
    x = noise.copy()
    total = slow + fast
    signal = total - total.mean(-1, keepdims=True)
    gain = 10 ** (dose / 20) / rms(signal)
    if spatial is None or spatial == "mixed_local_PAC":
        x[:, 0] += gain * signal
    else:
        x[:, 0] += gain * (slow - slow.mean(-1, keepdims=True))
        x[:, 1] += gain * (fast - fast.mean(-1, keepdims=True))
    if spatial is not None and spatial.startswith("mixed_"):
        left, right = x[:, 0].copy(), x[:, 1].copy()
        x[:, 0] += .45 * right
        x[:, 1] += .45 * left
        x[:, 2] += .35 * left + .20 * right
    return x


def temporal_patches(kind, low, high, k):
    if kind in atlas.MAIN:
        return atlas._patches(kind, low, high, k)
    # Supplementary time descriptors, absent from extract(): split the weighted numerator.
    if kind == "AFC":
        x = low.a - (low.a * high.w).mean(-1, keepdim=True)
        z = x * high.q
    else:
        w = low.w * high.w
        w = w / w.sum(-1, keepdim=True)
        x = low.f - (w * low.f).sum(-1, keepdim=True)
        y = high.f - (w * high.f).sum(-1, keepdim=True)
        z = w * x * y
    return z.reshape(*z.shape[:-1], -1, atlas.PATCH).sum(-1)


@torch.no_grad()
def readout(x, requests, seed, *, temporal=False, spatial=False, safe=True, pooled=False, signed=False):
    """Use atlas coefficients on the planted lead or ordered pair, before pooling."""
    rows = {entry: [] for entry in requests}
    for begin in range(0, len(x), BATCH):
        channels = x.shape[1] if pooled else 3 if spatial else 1
        samples = x[begin:begin+BATCH, :channels]
        signals = atlas.analytic(torch.as_tensor(samples), "tusz", safe=safe)
        real = [atlas.Attributes(*band) for band in signals]
        index = torch.as_tensor(atlas.arrangements(len(samples), signals[0][0].shape[-1], begin, seed))
        order = (2,) if pooled else (1, 2, 3)
        moved = [real] + [[a.moved(index[j]) for a in real] for j in order]
        if spatial:
            # Residualize the two channels within each band before moving either attribute.
            pure = [atlas.Attributes(*atlas._orthogonal(*s[:2]), *s[2:]) for s in signals]
            flipped = [a.swapped() for a in pure]
            perm_pure = [a.moved(index[2]) for a in flipped]
        for (kind, spec), chunks in rows.items():
            lo, hi = spec[:2]
            k = spec[2] if len(spec) == 3 else 1
            if spatial:
                values = [atlas.couple(kind, real[lo], moved[j][hi], k).abs()
                          for j in (0, 2)]
                values += [atlas.couple(kind, pure[lo], v[hi], k, dot=atlas._dot).abs()
                           for v in (flipped, perm_pure)]
                chunks.append(torch.stack(values, dim=1).numpy())
            elif temporal:
                z = temporal_patches(kind, real[lo], real[hi], k)
                chunks.append(atlas.descriptors(z)[:, 0].numpy())
            else:
                coeff = [atlas.couple(kind, real[lo], a[hi], k, dot=atlas._dot) for a in moved]
                view = [v if signed and not v.is_complex() else v.abs() for v in coeff]
                strength = [v.mean(-1) if pooled else v[:, 0] for v in view]
                chunks.append(torch.stack(strength, dim=1).numpy())
    return {entry: np.concatenate(chunks).astype(np.float64) for entry, chunks in rows.items()}


def debias(x):
    return x[:, 0] - .5 * (x[:, 2] + x[:, 3])


def interval(x):
    return np.quantile(x, [.025, .975]).tolist()


def auc(pos, neg, weights, paired=False):
    """Exact Mann–Whitney AUROC and independent or paired window bootstrap."""
    wp, wn = weights
    if paired:
        wn = wp
    if not (np.isfinite(pos).all() and np.isfinite(neg).all()):
        raise ValueError("nonfinite AUROC input")
    order = np.argsort(neg, kind="stable")
    sorted_neg = neg[order]
    lo, hi = [np.searchsorted(sorted_neg, pos, side=side) for side in ("left", "right")]
    counts = np.pad(np.cumsum(wn[:, order], axis=1), ((0, 0), (1, 0)))
    replicates = (wp * (counts[:, lo] + counts[:, hi])).sum(axis=1) / (2 * len(pos) * len(neg))
    return {"positive": len(pos), "negative": len(neg), "value": float((lo + hi).mean() / (2 * len(neg))),
            "ci": interval(replicates)}


def weights(seed, *keys):
    rng = stream(seed, *keys, 39)
    return tuple(rng.multinomial(N, np.full(N, 1 / N), size=BOOT) for _ in range(2))


def rate(flag):
    hits, n = int(flag.sum()), len(flag)
    p = hits / n
    z = 1.95996398454
    center = (p + z*z / (2*n)) / (1 + z*z / n)
    half = z * np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return {"hits": hits, "n": n, "value": p, "ci": [max(0., center-half), min(1., center+half)]}


def describe(values, reference):
    return {"real_gt_perm": rate(values[:, 0] > values[:, 2]),
            "perm2_gt_perm": rate(values[:, 3] > values[:, 2]),
            "above_debiased_q95": rate(debias(values) > np.quantile(debias(reference), .95)),
            "above_real_q95": rate(values[:, 0] > np.quantile(reference[:, 0], .95))}


def summarize(x):
    return {"mean": float(np.mean(x)), "median": float(np.median(x))}


def survival(x):
    means = dict(zip(ARR, x.mean(axis=0).tolist()))
    return {"mean": means, "surrogate_over_real": {
        k: means[k] / means["real"] for k in ARR[1:]}}


def outcomes(seconds, dose, seed):
    noise = background(seed, seconds, dose)
    reference = background(seed, seconds, dose, reference=True)
    all_keys = [(kind, spec) for kind in atlas.TYPES for spec in atlas.specs(kind)]
    main_keys = [(kind, PRIMARY[kind]) for kind in atlas.TYPES]
    common_keys = [(kind, (0, 2, 4) if kind == "PPC" else (0, 2)) for kind in atlas.TYPES]
    boot = weights(seed, seconds, dose)
    control = readout(noise, all_keys, seed)
    cuts = readout(reference, all_keys, seed)
    matrix, common_matrix, coverage, generators = {}, {}, {}, {}
    fp, rhythmic, edge, border = {}, {}, {}, {}
    for j, (kind, spec) in enumerate(all_keys):
        if kind not in coverage:
            coverage[kind], generators[kind] = {}, {}
        x, y, slow = synth(kind, spec, seconds, stream(seed, seconds, dose, 1, j))
        request = {(kind, spec)}
        if spec == PRIMARY[kind]:
            request.update(main_keys)
        if (kind, spec) in common_keys:
            request.update(common_keys)
        response = readout(inject(noise, x, y, dose), sorted(request), seed)
        own = response[kind, spec]
        coverage[kind][key(spec)] = auc(debias(own), debias(control[kind, spec]), boot)
        high_width = atlas.BANDS[spec[1]][2] - atlas.BANDS[spec[1]][1]
        generators[kind][key(spec)] = {"median_slow_hz": float(np.median(slow)),
                                      "fraction_width_lt_two_slow": float(np.mean(2 * slow > high_width))}
        if spec == PRIMARY[kind]:
            matrix[kind] = {k: auc(debias(response[k, s]), debias(control[k, s]), boot)
                            for k, s in main_keys}
            rhythmic[kind] = survival(own)
        if (kind, spec) in common_keys:
            common_matrix[kind] = {k: auc(debias(response[k, s]), debias(control[k, s]), boot)
                                   for k, s in common_keys}

    for j, scenario in enumerate(CONFOUNDS):
        if scenario == "noise":
            response = control
        elif scenario == "steep_noise":
            steep = background(seed, seconds, dose, slope=3.)
            response = readout(steep, all_keys, seed)
        else:
            rng = stream(seed, seconds, dose, 2, j)
            if scenario in BORDERS:
                x, y = border_source(scenario, seconds, rng)
            else:
                x, y, _ = synth(scenario, (0, 3), seconds, rng)
            response = readout(inject(noise, x, y, dose), all_keys, seed)
        if scenario in ("noise", "steep_noise"):
            # Same raw windows in both arms; compare signed AAC as in the review.
            edge[scenario] = edge_comparison(noise if scenario == "noise" else steep,
                                             all_keys, seed, boot)
        if scenario in BORDERS:
            border[scenario] = {kind: {key(s): {
                "real_minus_perm": summarize(response[kind, s][:, 0] - response[kind, s][:, 2]),
                "auc": auc(debias(response[kind, s]), debias(control[kind, s]), boot),
                "distant": atlas.distant(s)} for s in atlas.specs(kind)} for kind in atlas.TYPES}
        fp[scenario] = {kind: {key(spec): describe(response[kind, spec], cuts[kind, spec])
                              for spec in atlas.specs(kind)} for kind in atlas.TYPES}
        if scenario in ("periodic_spikes", "nonsinusoidal", "common_drift"):
            rhythmic[scenario] = {k: survival(response[k, s]) for k, s in main_keys}
    threshold = {kind: {key(s): {"debiased_q95": float(np.quantile(debias(cuts[kind, s]), .95)),
                                "real_q95": float(np.quantile(cuts[kind, s][:, 0], .95))}
                        for s in atlas.specs(kind)} for kind in atlas.TYPES}

    spatial = {}
    # Matched oscillator draws across the clean and mixed versions.
    for scenario in SPATIAL:
        kind = scenario.rsplit("_", 1)[-1]
        x, y, _ = synth(kind, (0, 3), seconds, stream(seed, seconds, dose, 3, atlas.TYPES.index(kind)))
        request = [("PAC", (0, 3)), ("AAC", (0, 3))]
        response = readout(inject(noise, x, y, dose, scenario), request, seed, spatial=True)
        spatial[scenario] = {}
        for (measure, _), data in response.items():
            spatial[scenario][measure] = {}
            for label, (i, j) in {"planted_0_to_1": (0, 1), "reverse_1_to_0": (1, 0),
                                  "bystander_0_to_2": (0, 2)}.items():
                v = data[:, :, i, j]
                spatial[scenario][measure][label] = {
                    **{name: summarize(v[:, n]) for n, name in enumerate(
                        ("raw_real", "raw_perm", "orth_real", "orth_perm"))},
                    "raw_real_minus_perm": summarize(v[:, 0] - v[:, 1]),
                    "orth_real_minus_perm": summarize(v[:, 2] - v[:, 3])}

    temporal = {}
    for j, kind in enumerate(atlas.TYPES):
        spec = PRIMARY[kind]
        values = {}
        for event in EVENTS:
            x, y, _ = synth(kind, spec, seconds, stream(seed, seconds, dose, 4, j), event=event)
            values[event] = readout(inject(noise, x, y, dose), [(kind, spec)], seed,
                                    temporal=True)[kind, spec]
        temporal[kind] = {
            "means": {e: dict(zip(DESCRIPTORS, v.mean(axis=0).tolist())) for e, v in values.items()},
            "contrasts": {f"{b}_over_{a}": {metric: auc(values[b][:, i], values[a][:, i], boot)
                                           for i, metric in enumerate(DESCRIPTORS)}
                          for a, b in combinations(EVENTS, 2)}}
    return {"matrix": matrix, "same_band_pair_matrix": common_matrix, "coverage": coverage,
            "generator_geometry": generators, "false_positives": fp, "thresholds": threshold,
            "surrogate_survival": rhythmic, "spatial": spatial, "temporal": temporal,
            "edge": edge, "border": border}


def edge_comparison(x, requests, seed, boot):
    """Compare means on identical cut windows, with a paired window bootstrap."""
    edges = [readout(x, requests, seed, safe=safe, pooled=True, signed=True)
             for safe in (False, True)]
    wp = boot[0]
    report = {k: {} for k in atlas.TYPES}
    for kind, spec in requests:
        circular, reflected = (a[kind, spec][:, 0] - a[kind, spec][:, 1] for a in edges)
        report[kind][key(spec)] = {
            "distant": atlas.distant(spec),
            **{name: {"mean": float(y.mean()), "ci": interval(wp @ y / N)}
               for name, y in (("circular", circular), ("reflected_trimmed", reflected),
                               ("paired_reduction", circular-reflected))},
        }
    return report


def class_batch(row, label, rng, n):
    """Make independently drawn source trajectories before taking the middle 10 s."""
    seconds = CLASS_SECONDS
    t = context_time(seconds)
    shape = (n, len(atlas.TUH), 1)

    def phase():
        return rng.uniform(-np.pi, np.pi, shape)

    def oscillation(lo, hi):
        hz = rng.uniform(lo, hi, shape)
        return 2*np.pi*hz*t + phase()

    slope = rng.uniform(.75, 1.25, shape)
    if row == "noise_slope":
        slope += .30 * label
    x = colored(rng, n, len(atlas.TUH), seconds, slope)
    slow_f = (1.75 + .40*label, 2.50 + .40*label) if row == "delta_frequency" else (1.75, 2.50)
    p = oscillation(*slow_f)
    q = oscillation(19.5, 22.5)
    slow = np.cos(p)
    fast = np.cos(q)
    extra = 0.
    if row == "fast_envelope_persistence":
        scale = 1. if label == 0 else .60
        env = .43*np.cos(oscillation(.42*scale, .70*scale))
        env += .28*np.cos(oscillation(.79*scale, 1.23*scale))
        fast = (1+env)*fast
    elif row == "beta_burst_rate":
        q = oscillation(26.0, 29.0)
        centers = rng.uniform(-seconds, 2*seconds, (*shape[:-1], 42))
        count = rng.poisson((.52 + .28*label) * 3*seconds, shape)
        centers = np.where(np.arange(42) < count, centers, 1e3)
        envelope = .20 + .95*pulse_train(t, centers, rng.uniform(.16, .25, shape))
        fast = envelope*np.cos(q)
    elif row == "alpha_drift":
        drift_hz = rng.uniform(.26, .52, shape)
        alpha = oscillation(7.75, 8.25) + (.55 + .36*label)/drift_hz*np.sin(2*np.pi*drift_hz*t + phase())
        extra = .50 * center(np.cos(alpha), seconds)
    elif row == "broadband_event_rate":
        centers = rng.uniform(-seconds, 2*seconds, (*shape[:-1], 36))
        count = rng.poisson((.18+.37*label)*3*seconds, shape)
        centers = np.where(np.arange(36) < count, centers, 1e3)
        extra = 2.1*center(pulse_train(t, centers, rng.uniform(.014, .031, shape)), seconds)
    elif row == "PAC":
        driver = p if label else oscillation(*slow_f)
        fast = (1 + .83*np.cos(driver + phase()))*fast
    elif row == "AAC":
        a = oscillation(.66, .94)
        b = a if label else oscillation(.66, .94)
        slow = (1 + .78*np.cos(a))*slow
        fast = (1 + .78*np.cos(b))*fast
    elif row == "PPC":
        # The two phase trajectories have the same marginal laws for either label.
        def phase_trajectory():
            drift = oscillation(.29, .58)
            return oscillation(2.43, 2.70) + .19*np.sin(drift)
        p = phase_trajectory()
        driver = p if label else phase_trajectory()
        slow = np.cos(p + .025*np.sin(oscillation(.58, .75)))
        fast = np.cos(4*driver + phase() + .060*np.sin(oscillation(.61, .80)))
    elif row == "PFC":
        # This phase modulation has fast frequency tied to the slow phase only in class 1.
        driver = p if label else oscillation(*slow_f)
        fast = np.cos(q + .83*np.sin(driver + phase()))
    return (x + .84*center(slow, seconds) + .65*center(fast, seconds) + extra).astype(np.float32)


@torch.no_grad()
def class_features(x, seed, start):
    """Use the same 36 distant strength columns per relation as extract()."""
    signals = atlas.analytic(torch.from_numpy(x), "tusz")
    bands = [atlas.Attributes(*s) for s in signals]
    index = torch.as_tensor(atlas.arrangements(len(x), signals[0][0].shape[-1], start, seed)[2])
    permuted = [a.moved(index) for a in bands]
    spectrum = [atlas.summarize(torch.log(z.abs().square().mean(-1))) for z, *_ in signals]
    marginal = [atlas.summarize(atlas._marginal(a).movedim(-1, 1)).flatten(1) for a in bands]
    m = torch.cat([*spectrum, *marginal], dim=1).numpy()
    w = np.concatenate([m, atlas.summarize(atlas._shape(torch.from_numpy(x)).movedim(-1, 1))
                        .flatten(1).numpy()], axis=1)
    result = {"M": m, "W": w}
    for name, high in (("real", bands), ("perm", permuted)):
        for kind in atlas.MAIN:
            columns = []
            for spec in atlas.specs(kind):
                if atlas.distant(spec):
                    lo, hi = spec[:2]
                    k = spec[2] if len(spec) == 3 else 1
                    value = atlas.couple(kind, bands[lo], high[hi], k, dot=atlas._dot)
                    columns.append(atlas.summarize(atlas._strength(value)))
            result[name, kind] = torch.cat(columns, dim=1).numpy()
            assert result[name, kind].shape[1] == 36
        result[name, "all_four"] = np.concatenate([result[name, k] for k in atlas.MAIN], axis=1)
    return result


def verify_class_columns(x, keys, seed, start):
    """Validate the efficient subset against the normal entry point."""
    names = atlas.names()
    reference = atlas.extract(x, "tusz", start=start, seed=seed, orth=False)
    fast = class_features(x, seed, start)
    np.testing.assert_allclose(fast["M"][:, 30:], reference["marginal"], atol=3e-6)
    np.testing.assert_allclose(fast["W"][:, -114:], reference["shape"], atol=3e-6)
    for arrangement in ("real", "perm"):
        for kind in atlas.MAIN:
            part = "abs" if kind in atlas.COMPLEX else "signed"
            prefix = {f"{kind}|{key(spec)}|{part}" for spec in atlas.specs(kind) if atlas.distant(spec)}
            family = f"local_{arrangement}"
            pick = [i for i, label in enumerate(names[family]) if label.rsplit("|",1)[0] in prefix]
            assert len(pick) == 36 and (arrangement, kind) in keys
            np.testing.assert_allclose(fast[arrangement, kind], reference[family][:,pick], atol=3e-6)


def log_losses(z, y):
    return (np.logaddexp(0., z) - y*z) / np.log(2.)


def fitted_logits(x, y, training, held, c):
    """Impute and standardize on training windows, then fit balanced L2 logistic."""
    x = x.astype(np.float64, copy=True)
    fill = np.nanmedian(np.where(np.isfinite(x[training]), x[training], np.nan), axis=0)
    fill = np.where(np.isfinite(fill), fill, 0.)
    x = np.where(np.isfinite(x), x, fill)
    mean = x[training].mean(0)
    sd = x[training].std(0)
    x = (x - mean) / np.where(sd > 1e-9 * (1 + abs(mean)), sd, 1.)
    model = LogisticRegression(C=c, class_weight="balanced", solver="lbfgs", tol=1e-8,
                               max_iter=1000).fit(x[training], y[training])
    if model.n_iter_[0] == 1000:
        raise RuntimeError("Logistic regression failed to converge")
    return model.decision_function(x[held])


def calibrate_logits(z, y, target):
    """Fit affine logit calibration without access to either outer held half."""
    def objective(v):
        scale = np.exp(v[0])
        return log_losses(scale*z + v[1], y).mean()
    result = minimize(objective, np.zeros(2), method="L-BFGS-B", bounds=[(-4.6, 2.3), (-8, 8)])
    if not result.success:
        raise RuntimeError(result.message)
    return np.exp(result.x[0])*target + result.x[1]


def classification_row(row, seed, position):
    columns = {}
    offset = 0
    for label in (0, 1):
        rng = stream(seed, 120, position, label)
        for begin in range(0, CLASS_N, BATCH):
            x = class_batch(row, label, rng, min(BATCH, CLASS_N - begin))
            features = class_features(x, seed, offset)
            if offset == 0:
                verify_class_columns(x[:2], features, seed, 0)
            for k, value in features.items():
                columns.setdefault(k, []).append(value)
            offset += len(x)
    columns = {k: np.concatenate(v, axis=0) for k, v in columns.items()}
    y = np.repeat([0, 1], CLASS_N)
    split = stream(seed, 120, position, 2)
    order = [split.permutation(CLASS_N) + label*CLASS_N for label in (0,1)]
    halves = [np.concatenate([v[half*CLASS_N//2:(half+1)*CLASS_N//2] for v in order]) for half in (0,1)]
    keys = (*atlas.MAIN, "all_four")
    folded = {k: [] for k in keys}
    baseline = []
    for side in (0, 1):
        outer = halves[side]
        test = halves[1-side]
        indices = StratifiedShuffleSplit(n_splits=1, test_size=.2, random_state=seed+side)
        train, calib = (outer[v] for v in next(indices.split(outer, y[outer])))
        best = min(C_GRID, key=lambda c: log_losses(
            fitted_logits(columns["M"], y, train, calib, c), y[calib]).mean())

        def score(x):
            logits = fitted_logits(x, y, train, np.r_[calib,test], best)
            z = calibrate_logits(logits[:len(calib)], y[calib], logits[len(calib):])
            return log_losses(z, y[test])

        base = score(columns["W"])
        baseline.append(float(base.mean()))
        for kind in keys:
            losses = {name: score(np.column_stack([columns["W"], columns[name,kind]]))
                      for name in ("real","perm")}
            folded[kind].append({"c": best, "fit_n": len(train), "calibration_n": len(calib),
                                 "test_n": len(test), "baseline_bits": float(base.mean()),
                                 "real_bits": float(losses["real"].mean()),
                                 "perm_bits": float(losses["perm"].mean()),
                                 "specific_gain_bits": float((losses["perm"]-losses["real"]).mean())})
    return {"n_per_class": CLASS_N, "baseline_bits_by_half": baseline,
            "generative_role": "null" if row in NULLS else "broadband_control" if row == "broadband_event_rate"
            else "positive", "arms": {k: {"folds": v, "mean_specific_gain_bits":
            float(np.mean([f["specific_gain_bits"] for f in v])), "spread_bits":
            [float(f([r["specific_gain_bits"] for r in v])) for f in (min,max)]}
            for k,v in folded.items()}}


def classification(seed):
    result = {}
    for position, row in enumerate(CLASS_ROWS):
        print(f"held-out classifier {row} started", flush=True)
        result[row] = classification_row(row, seed, position)
        print(f"held-out classifier {row} complete", flush=True)
    return result


def provenance(seed):
    return {"version": 2, "simulation_context_window_multiple": 3, "sha256": {p.name: digest(p) for p in (Path(__file__), Path(atlas.__file__), PLAN)},
            "seed": seed, "windows_per_condition_per_snr": N, "windows_per_noise_reference_per_stratum": N,
            "bootstrap_replicates": BOOT, "environment": {"python": platform.python_version(),
            "numpy": np.__version__, "torch": str(torch.__version__), "sklearn": sklearn.__version__, "device": "cpu"},
            "montage": list(atlas.TUH), "sample_hz": atlas.FS, "gamma_upper_hz": 45,
            "matrix_specs": {k: key(s) for k, s in PRIMARY.items()},
            "temporal_patches": {"AFC": "supplemental fast-power weighted covariance",
                                 "FFC": "supplemental joint-power weighted covariance"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seconds", choices=DURATIONS, type=int)
    mode.add_argument("--classifier", action="store_true")
    mode.add_argument("--merge", nargs=4, type=Path, metavar="SHARD")
    parser.add_argument("--seed", type=int, default=20261221)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    metadata = provenance(args.seed)
    if args.seconds:
        result = {"metadata": metadata, "seconds": args.seconds, "snr": {}}
        for dose in DOSES:
            print(f"{args.seconds}s {dose}dB started", flush=True)
            result["snr"][str(dose)] = outcomes(args.seconds, dose, args.seed)
            print(f"{args.seconds}s {dose}dB complete", flush=True)
    elif args.classifier:
        result = {"metadata": metadata, "classification": classification(args.seed)}
    else:
        shards = [json.loads(p.read_text()) for p in args.merge]
        duration = [s for s in shards if "seconds" in s]
        clf = [s for s in shards if "classification" in s]
        if (sorted(s["seconds"] for s in duration) != list(DURATIONS) or len(clf) != 1 or
                any(s["metadata"] != metadata for s in shards)):
            raise ValueError("Expected three version-matched duration shards and one classifier shard")
        result = {"metadata": metadata, "durations": {str(s["seconds"]): s["snr"] for s in duration},
                  "classification": clf[0]["classification"]}
    if metadata != provenance(args.seed):
        raise RuntimeError("Input source changed during calibration")
    write(args.out, result)


if __name__ == "__main__":
    main()
