"""Floating point cross-check against the untouched L2 extractor. Not the proof."""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from certify import modes
from scripts.experiments import cfc_structure_features as l2
from scripts.experiments import v6_atlas_features as s1

KEYS = ("active", "P", "B", "H", "R", *(f"lag{k}" for k in range(2, 9)))


def row(sec, shift):
    fixed, fast = modes(sec)
    n = 200*sec
    m = 4*sec
    size = 18+m-1+1+4+7
    delta = np.zeros(len(fast))
    delta[np.arange(size)*len(fast)//size] = shift
    spectrum = np.zeros(n, complex)
    for (k, amp, phase), angle in zip(fixed+fast, np.r_[np.zeros(len(fixed)), delta]):
        spectrum[k] = n*amp/20*np.exp(1j*(2*np.pi*phase/10007+angle))
    def analytic(lo, hi):
        a = np.zeros_like(spectrum)
        a[lo:hi] = spectrum[lo:hi]
        return np.fft.ifft(a)
    slow = analytic(0, 4*sec)
    amp = np.abs(analytic(13*sec, 30*sec))
    bins = np.floor((np.angle(slow)+np.pi)*9/np.pi).astype(int)
    means = np.bincount(bins, weights=amp)/np.bincount(bins)
    patches = amp.reshape(m, 50).mean(1)
    raw = np.fft.ifft(spectrum).real[None, None, :]
    feat = l2.extract(raw, "tuev" if sec == 5 else "tusz")
    val = [float(feat[key][0, 0]) for key in KEYS]
    output = np.r_[means, patches[:-1], val]
    if not np.all(np.isfinite(output)):
        raise ArithmeticError("nonfinite coordinate")
    return output, raw, feat


def raw_curve(signal):
    # Recover the uncentered seven lags directly from the real waveform.
    spectrum = np.fft.fft(signal[0, 0])
    freq = np.fft.fftfreq(len(spectrum), 1 / 200)

    def band(lo, hi):
        return np.fft.ifft(2 * spectrum * ((lo <= freq) & (freq < hi)))

    amp = np.abs(band(13, 30))
    unit = np.exp(1j * np.angle(band(.5, 4)))
    z = ((amp - amp.mean()) * unit).reshape(-1, 50).sum(1)
    return l2._curve(z)


def check_pairs(w):
    sec, size = w["seconds"], w["dimension"]
    zero = np.zeros(size)
    y, raw, feat = row(sec, zero)
    expected = np.array([float(w["values"][k].split()[0].strip("[")) for k in KEYS])
    np.testing.assert_allclose(y[-12:], expected, atol=2e-11, rtol=2e-11)
    print(sec, "seconds, maximum PBHR/lag/activity mismatch", abs(y[-12:]-expected).max())
    for h in (2e-6, 1e-6):
        jac = np.column_stack([(row(sec,d)[0]-row(sec,-d)[0])/(2*h) for d in h*np.eye(size)])
        ref = float(w['det'].split()[0].strip('['))
        ratio = np.linalg.det(jac)/ref
        print("step", h, "numerical / interval-midpoint determinant", ratio)
        np.testing.assert_allclose(ratio, 1, rtol=.003)
    inv = np.linalg.inv(jac)
    # Use small displacements along the local inverse, with deterministic
    # backtracking across nonsmooth branch changes. No task labels enter.
    def controls(signal, features):
        base = s1.extract(signal, "tuev" if sec == 5 else "tusz")[0, 0]
        return np.r_[np.abs(np.fft.rfft(signal[0, 0]))/signal.shape[-1], base,
                     [features[key][0, 0] for key in
                      ("env1", "env2", "env3", "env4", "Renv", "cycles", "active")]]
    reference = controls(raw, feat)
    raw_lags = raw_curve(raw)
    if np.argmax(raw_lags) + 2 != w["peak_lag"] or w["peak_lag"] != 6:
        raise ArithmeticError("expected winning lag of six patches")
    np.testing.assert_equal(feat["cycles"][0, 0], w["cycles"])
    for i, key in enumerate(KEYS[1:], size - len(KEYS) + 1):
        for depth in range(18):
            goal = y.copy()
            goal[i] += .005 * 2**(-depth)/np.max(np.abs(inv[:, i]))
            delta = goal[i]-y[i]
            shift = inv[:, i]*delta
            for _ in range(15):
                now, signal, f = row(sec, shift)
                err = now-goal
                if np.max(abs(err)) < min(2e-11, delta*.0005):
                    break
                shift -= inv@err
                if np.max(abs(shift)) > .02:
                    break
            else:
                continue
            if np.max(abs(err)) >= min(2e-11, delta*.0005):
                continue
            np.testing.assert_allclose(controls(signal, f), reference, rtol=1e-6, atol=1e-7, equal_nan=False)
            if key == "lag4":
                expected_lags = raw_lags.copy()
                expected_lags[2] += delta
                np.testing.assert_allclose(raw_curve(signal), expected_lags, rtol=0, atol=1e-10)
            print(f"{key:>5s}  displacement={delta:.4g}  max equation residual={np.max(abs(err)):.2g}")
            break
        else:
            raise ArithmeticError(f"no verified local perturbation for {key}")


if __name__ == "__main__":
    cases = json.loads((HERE/"certificate.json").read_text())
    if [w["seconds"] for w in cases] != [5, 10]:
        raise ValueError("expected both signal durations")
    for w in cases:
        check_pairs(w)
