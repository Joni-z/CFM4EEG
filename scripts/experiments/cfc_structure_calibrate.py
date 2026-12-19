"""Reproduce the 2026-12-19 feature checks with synthetic, single-lead EEG.

Run from the repository root with the same numpy/scipy versions as the receipt.
Only aggregate results are written. All generators and cutoffs are fixed before
evaluation. See experiments/audits/cfc-structure-20261219/calibration-plan.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import scipy

if __package__:
    from . import mechanism_indicators as mi
    from . import cfc_structure_features as features
else:
    import mechanism_indicators as mi
    import cfc_structure_features as features

HERE = Path(__file__).resolve().parent
PLAN = HERE.parents[1] / "experiments/audits/cfc-structure-20261219/calibration-plan.md"
PIN = "6ccb7bbf274cded607e6363ca122a27b2dab5328e8411625d041a6428cc785d9"
CAL, EVA, CTRL = 121901, 121902, 121903
DURATIONS = (5, 10, 30)
N, BOOT = 256, 1000
FAMILIES = ("noise", "independent", "single", "double", "slow", "harmonic",
            "transient", "regular", "jitter", "block", "shared", "locked")
LEGACY = 0.023871256


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stream(*keys):
    return np.random.default_rng(np.random.SeedSequence(keys))


def rate(count, total):
    """Wilson 95% interval for an event rate. Keep an empty denominator explicit."""
    result = dict(hits=int(count), n=int(total))
    if total:
        z = 1.95996398454
        p = count / total
        half = z * np.sqrt(count * (1 - p) + z**2 / 4)
        centre = count + z**2 / 2
        result.update(value=float(p), ci=[float(max(0, (centre-half)/(total+z*z))),
                                          float(min(1, (centre+half)/(total+z*z)))])
    return result


def auc(pos, neg, rng, paired=False):
    """Probability a positive ranks higher, with half credit for ties."""
    if paired:
        mask = np.isfinite(pos) & np.isfinite(neg)
        pos, neg = pos[mask], neg[mask]
    else:
        pos, neg = pos[np.isfinite(pos)], neg[np.isfinite(neg)]
    m, n = len(pos), len(neg)
    out = dict(positive=m, negative=n, paired=paired)
    if min(m, n) == 0:
        return out
    win = (pos[:, None] > neg).astype(float) + 0.5 * (pos[:, None] == neg)
    wp = rng.multinomial(m, np.full(m, 1/m), size=BOOT).astype(float)
    wn = wp if paired else rng.multinomial(n, np.full(n, 1/n), size=BOOT).astype(float)
    boot = np.einsum("ij,ij->i", wp @ win, wn) / (m*n)
    out.update(value=float(win.mean()), ci=np.quantile(boot, [.025, .975]).tolist())
    return out


def peak(z):
    num = [np.real(z[:, lag:] * z[:, :-lag].conj()).sum(1) for lag in range(2, 9)]
    return np.max(num, axis=0) / np.square(np.abs(z)).sum(1)


def toy(seconds):
    """Regular, jittered and block controls have exactly the same patch multiset."""
    rng = stream(CTRL, seconds)
    size = seconds * 4
    m = size // 4
    row = np.arange(N)[:, None]
    first = 1 + (np.arange(m) * 4)
    z = np.zeros((N, size))
    z[:, first] = 1
    jitter = np.zeros_like(z)
    jitter[row, first + rng.integers(-1, 2, size=(N, m))] = 1
    block = np.zeros_like(z)
    block[row, rng.integers(size-m+1, size=(N, 1)) + np.arange(m)] = 1
    groups = dict(regular=z, jitter=jitter, block=block, shuffle=rng.permuted(z, axis=1),
                  constant=np.ones_like(z), isolated=np.eye(1, size).repeat(N, axis=0))
    results, scores = {}, {}
    for name, a in groups.items():
        p = a.sum(1)**2 / (a*a).sum(1)
        raw = peak(a)
        scores[name] = dict(R=raw, Rorder=raw-np.mean(
            [peak(rng.permuted(a, axis=1)) for _ in range(8)], axis=0),
            Rphase=peak(a*np.exp(1j * rng.uniform(0, 2*np.pi, a.shape))))
        results[name] = dict(P=float(p.mean()), energy=float((a*a).sum(1).mean()),
                             **{key: float(x.mean()) for key, x in scores[name].items()})
    test = {name: {key: auc(value, scores[name][key], rng, paired=True)
                   for key, value in scores["regular"].items()}
            for name in ("jitter", "block", "shuffle", "constant")}
    return dict(means=results, regular_vs=test)


def direct_checks():
    """Geometry checks isolated from errors caused by filtering, gating and peak picking."""
    rng = stream(CTRL)
    b, h = {}, {}
    for n in (1, 2, 4, 7):
        a = np.abs(np.exp(1j * rng.uniform(0, 2*np.pi, (4096, n))).sum(1))
        b[n] = dict(aligned=n, aligned_norm=1, random_mean=float(a.mean()),
                    random_norm=float((a/n).mean()))
    for n in (4, 8, 16, 32, 64):
        uniform = rng.uniform(0, 2*np.pi, (8192, n))
        # The correlated null repeats adjacent phase values, without a preferred phase.
        duplicate = np.repeat(uniform[:, :n//2], 2, axis=1)
        h[n] = {}
        for label, ph in (("iid", uniform), ("paired", duplicate)):
            length = np.abs(np.exp(1j*ph).mean(1))
            h[n][label] = dict(H=float(length.mean()), H2=float((length**2).mean()),
                               Hppc=float(((n*length**2-1)/(n-1)).mean()),
                               rayleigh46=rate(np.sum(n*length**2 >= 4.6), len(length)))
    phi = -np.pi + (np.arange(1800)+.5)*np.pi/900
    modes = {}
    for order in [1, 2]:
        amp = 1 + .9*np.cos(order*phi)
        modes[order] = dict(mi=float(mi.tort_mi(phi[None], amp[None])[0][0]),
                            resultant=float(abs(np.mean((amp-amp.mean())*np.exp(1j*phi)))))
    return dict(active_bands=b, cycle_effect=h, phase_bins=modes,
                vectors={s: toy(s) for s in DURATIONS})


def synth(family, seconds, count=N):
    """Generate a family of independent windows; record index parity sets noise dose."""
    calibration = family == "calibration"
    seed = (CAL, seconds) if calibration else (EVA, seconds, FAMILIES.index(family))
    rng = stream(*seed)
    size = seconds * mi.FS
    f = np.fft.rfftfreq(size, 1/mi.FS)
    t = np.arange(size)[None, :]/mi.FS

    def draw(lo, hi):
        return rng.uniform(lo, hi, (count, 1))

    def wave(lo, hi):
        return 2*np.pi * draw(lo, hi) * t + draw(-np.pi, np.pi)

    slope = 1 if calibration else draw(.55, 1.55)
    noise = np.fft.irfft(np.fft.rfft(rng.normal(size=(count, size))) /
                         (1+f)**(slope/2), n=size)
    noise = (noise-noise.mean(1, keepdims=True))/noise.std(1, keepdims=True)
    if calibration or family == "noise":
        return noise
    phi = wave(.66, .86) if family == "slow" else wave(2.2, 2.9)
    phi += .2*np.sin(wave(.22, .48))
    carrier = np.cos(wave(20, 23))
    if family in ("single", "double", "slow"):
        amp = 1 + draw(.65, .95)*np.cos((2 if family == "double" else 1)*phi+draw(-np.pi,np.pi))
        signal = np.cos(phi) + .8*amp*carrier
    elif family in ("shared", "independent"):
        # Identical marginal distribution for the two independent envelope processes.
        def envelope():
            return 1 + .45*np.sin(wave(.22, .44)) + .40*np.sin(wave(.48, .65))
        a = envelope()
        b = a if family == "shared" else envelope()
        signal = a*np.cos(phi) + .8*b*carrier
    elif family == "locked":
        signal = np.cos(phi) + .55*np.cos(2*phi+draw(-np.pi,np.pi))
    elif family == "harmonic":
        # One non-sinusoidal oscillator. No independent theta or beta generator.
        signal = np.exp(draw(12, 28)*(np.cos(phi)-1))
    elif family == "block":
        # A single contiguous high-amplitude epoch, with smooth edges.
        centre = seconds * draw(.35, .65)
        plateau = .5 * (1 + np.tanh((.2*seconds - abs(t-centre))/.05))
        signal = np.cos(phi) + plateau * carrier * (1 + .8*np.cos(phi))
    else:
        signal = np.zeros_like(noise)
        width = draw(.010, .018)
        start = draw(.28, .66)
        if family == "transient":
            start = draw(.25, seconds-.25)
        for k in range(1 if family == "transient" else seconds):
            position = start + k
            if family == "jitter":
                position += draw(-.25, .25)
            signal += np.exp(-.5*((t-position)/width)**2)
    signal -= signal.mean(1, keepdims=True)
    signal /= signal.std(1, keepdims=True)
    return signal + noise*10**(-.5*(np.arange(count)[:, None] % 2))


def measure(x, seed):
    n, size = x.shape
    batches = []
    for first in range(0, n, 32):
        a = x[first:first+32]
        batch = features.extract(a[:, None, :], "tuev", start=first, seed=seed)
        batches.append({k: v[:, 0] for k, v in batch.items()})
    out = {k: np.concatenate([q[k] for q in batches]) for k in batches[0]}
    spectrum = np.fft.fft(x)
    freq = np.fft.fftfreq(size, 1/mi.FS)
    slow = np.angle(mi.analytic(spectrum, freq, mi.BANDS["delta"], size))
    amp = np.abs(mi.analytic(spectrum, freq, mi.BANDS["beta"], size))
    out["MI"] = mi.tort_mi(slow, amp)[0]
    u = (amp - amp.mean(1, keepdims=True))*np.exp(1j*slow)
    out["first"] = np.abs(u.sum(1)) / np.abs(u).sum(1)
    out["Pfrac"] = out["P"] / (size / 50)
    out["PLVdiff"] = out["PLV"] - out["PLVnull"]
    out["AACdiff"] = out["AACsync"] - out["AACshift"]
    out["assignment"] = mi.assign(dict(persistence=out["P"], broadband=out["B"],
                                       rayleigh=out["cycles"]*out["H"]**2))
    ref = mi.indicators(x[:4])
    for name, key in zip(["P", "B", "H", "cycles", "MI"],
                         ["persistence", "broadband", "harmonicity", "cycles", "mi"]):
        np.testing.assert_allclose(out[name][:4], ref[key][:, 0], atol=1e-10, rtol=1e-10)
    np.testing.assert_allclose(peak(u.reshape(n, -1, 50).sum(2)), out["R"], atol=1e-10)
    return out


CHECK = ("MI", "first", "P", "Pfrac", "B", "active", "Bnorm", "cycles", "H", "Hppc",
         "R", "Rorder", "Rphase", "Renv", "Rshuffle", "AACsync", "AACshift", "PLV", "PLVnull")


def counts(group, selected, gate):
    take = selected & (group["MI"] >= gate)
    a = group["assignment"]
    n = int(np.sum(selected))
    k = int(np.sum(take))
    hist = np.bincount(a[take], minlength=4)
    assert hist.sum() == k
    return dict(pass_gate=rate(k, n), missing_H_pass=rate(np.sum(~np.isfinite(group["H"][take])), k),
                all_rows={nm: rate(h, n) for h, nm in zip(hist, mi.ROWS)},
                given_gate={nm: rate(h, k) for h, nm in zip(hist, mi.ROWS)})


def describe(group, selected, cut, legacy):
    def summary(x):
        v = x[selected & np.isfinite(x)]
        if not len(v):
            return dict(n=0)
        return dict(n=len(v), mean=float(v.mean()), sd=float(v.std(ddof=1)) if len(v)>1 else None,
                    quartiles=np.quantile(v, [.25, .5, .75]).tolist())

    n = int(selected.sum())
    flags = {name: rate(np.sum(group[name][selected] >= cut[name]), n)
             for name in ("AACsync", "PLV")}
    info = dict(n=n, stats={name: summary(group[name]) for name in CHECK},
                missing_H=rate(np.sum(~np.isfinite(group["H"][selected])), n),
                above_q95=flags, null_gate=counts(group, selected, cut["MI"]))
    if legacy:
        info["tuev_gate"] = counts(group, selected, LEGACY)
    return info


# Compare each statistic to the challenge that could invalidate its interpretation.
CONTRASTS = [
    ("single", "independent", ("MI", "first")),
    ("double", "independent", ("MI", "first")),
    ("regular", "transient", ("Pfrac", "R", "Rorder")),
    ("transient", "single", ("B", "active", "Bnorm")),
    ("harmonic", "single", ("H", "Hppc")),
    ("regular", "jitter", ("R", "Rorder", "Rshuffle", "Rphase", "Renv")),
    ("regular", "block", ("R", "Rorder", "Rshuffle", "Rphase", "Renv")),
    ("shared", "independent", ("AACsync", "AACshift", "AACdiff")),
    ("locked", "noise", ("PLV", "PLVnull", "PLVdiff")),
    ("locked", "harmonic", ("PLV", "PLVnull", "PLVdiff")),
]


def evaluate(seconds):
    reference = measure(synth("calibration", seconds, 512), CAL+seconds)
    cut = {k: float(np.quantile(reference[k], .90 if k == "MI" else .95))
           for k in ["MI", "AACsync", "PLV"]}
    groups = {name: measure(synth(name, seconds), EVA+100*seconds+i)
              for i, name in enumerate(FAMILIES)}
    result = {"q90_or_q95": cut, "strata": {}}
    for i, tag in enumerate(["all", "0dB", "10dB"]):
        keep = np.ones(N, dtype=bool) if not i else np.arange(N) % 2 == i-1
        rng = stream(CTRL, seconds, i, 1)
        summary = {f: describe(g, keep, cut, seconds == 5) for f, g in groups.items()}
        effect = {}
        for pos, neg, keys in CONTRASTS:
            for key in keys:
                effect[f"{pos}/{neg}/{key}"] = auc(groups[pos][key][keep], groups[neg][key][keep], rng)
        result["strata"][tag] = dict(families=summary, contrasts=effect)
    print("evaluated", seconds, "s", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if digest(PLAN) != PIN:
        raise ValueError("Calibration plan has changed")
    if args.out.exists():
        raise FileExistsError(args.out)
    scripts = [Path(__file__), Path(mi.__file__), Path(features.__file__)]
    hashes = {p.name: digest(p) for p in scripts}
    result = dict(plan_sha256=PIN, sha256=hashes,
                  environment=[platform.python_version(), np.__version__, scipy.__version__],
                  seeds=[CAL, EVA, CTRL], n_calibration_per_duration=512, n_per_family=N,
                  bootstrap=BOOT, historical_mi_gate=LEGACY, controls=direct_checks(),
                  evaluation={s: evaluate(s) for s in DURATIONS})
    assert all(digest(p) == hashes[p.name] for p in scripts)
    # Round only at serialization, after all contrasts are computed.
    serial = json.loads(json.dumps(result, allow_nan=False), parse_float=lambda v: round(float(v), 8))
    with args.out.open("x") as f:
        json.dump(serial, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
