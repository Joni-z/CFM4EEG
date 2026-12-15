"""Secondary implementation of the prespecified S2 30 s contrast for verification."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

if __package__:
    from . import mechanism_indicators as grid
else:
    import mechanism_indicators as grid


def check30(x):
    """Use real FFTs, direct phase-bin means and time-domain flank energies."""
    f = np.fft.rfftfreq(6000, 1 / 200)
    spec = np.fft.rfft(x.astype(float))

    def band(low, high):
        keep = (f >= low) & (f < high)
        return np.fft.ifft(spec * keep, n=6000) * 2

    def energy(z):
        return (z.real**2 + z.imag**2).mean(1)

    slow = np.angle(band(.5, 1.25))
    sigma = band(11, 16)
    amp = np.abs(sigma)
    s = np.sqrt(2*energy(sigma) / (energy(band(6, 11)) + energy(band(16, 21))))
    idx = np.searchsorted(np.linspace(-np.pi, np.pi, 19)[1:-1], slow, side="right")
    means = np.array([np.bincount(i, weights=a, minlength=18) / np.bincount(i, minlength=18)
                      for i, a in zip(idx, amp)])
    dist = means / means.sum(axis=1, keepdims=True)
    mi = (dist * np.log(18 * dist)).sum(1) / np.log(18)
    cycles = (np.diff(slow, axis=-1) < -np.pi).sum(1) - 1
    r = []
    for a, phi in zip(amp, slow):
        maxima = find_peaks(a[49:-49], distance=150)[0] + 49
        if len(maxima) < 6:
            raise ValueError("Fewer than six separated peaks")
        indices = maxima[np.argpartition(a[maxima], -6)[-6:]]
        r.append(np.hypot(np.cos(phi[indices]).mean(), np.sin(phi[indices]).mean()))
    return np.column_stack((mi, cycles, s, r))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    args = ap.parse_args()
    data, work = args.data, args.work
    bundle = json.loads((work / "v6-sleep.json").read_text())
    test = bundle["test"]["protocols"]
    p = "slow_sigma_30s"
    x = np.load(data / "test_signals.npy", mmap_mode="r").reshape(-1, 6000)
    y = np.load(data / "test_labels.npy").reshape(-1)
    batch = 48
    check = np.vstack([check30(x[i:i+batch]) for i in range(0, len(x), batch)])
    with np.load(work / f"private-{p}.npz") as d:
        original = np.column_stack([d[k] for k in ("mi", "cycles", "s", "r")])
    np.testing.assert_allclose(check, original, atol=1e-11, rtol=0)
    mi, cycles, s, r = check.T
    param = bundle["calibration"]["params"]
    for q in ("q75", "q90"):
        hits = ((mi >= test[p][q]["gate"]) & (cycles >= 8)
                & (s >= param["s"]) & (r >= param["r"]))
        for i, label in enumerate(["W", "N1", "N2", "N3", "REM"]):
            observed = hits.reshape(-1, 6)[y == i].sum()
            np.testing.assert_equal(observed, test[p][q]["stages"][label]["counts"]["hits"])
    data = np.column_stack([hits.reshape(-1, 6).mean(1), mi.reshape(-1, 6).mean(1)])
    offsets = 20 * np.cumsum([0, 49, 43, 43, 42, 43, 42, 45, 44, 41, 43])
    diffs = []
    for a, b in zip(offsets[:-1], offsets[1:]):
        rows = data[a:b]
        stages = y[a:b]
        diffs.append(rows[np.isin(stages, [2, 3])].mean(0) - rows[stages == 0].mean(0))
    diffs = np.asarray(diffs)
    draws = np.random.default_rng(20261217).choice(10, size=(10000, 10))
    ci = np.percentile(diffs[draws].mean(1), [2.5, 97.5], axis=0)
    signs = 1 - 2*((np.arange(1024)[:, None] >> np.arange(10)) & 1)
    permuted = np.abs(signs @ diffs / 10)
    raw = (permuted >= np.abs(diffs.mean(0)) - 1e-13).mean(0)
    adjusted = np.minimum(1., np.maximum(raw, 2 * min(raw)))
    for j, key in enumerate(["hit_rate", "mean_mi"]):
        v = test[p]["q90"]["n23_minus_w"][key]
        np.testing.assert_allclose([diffs[:,j].mean(), raw[j], adjusted[j], *ci[:,j]],
                                   [v["mean"], v["p_sign"], v["p_holm"], *v["ci95"]],
                                   atol=1e-12, rtol=0)
    # Evenly spaced subset against the unmodified historical 5 s grid.
    idx = np.linspace(0, len(x)*6-1, 600, dtype=int)
    db = grid.indicators(x.reshape(-1, 1000)[idx])
    with np.load(work / "private-delta_beta_5s.npz") as out:
        np.testing.assert_array_equal(grid.assign(db)[:, 0], out["row"][idx])
        np.testing.assert_allclose(db["mi"][:, 0], out["mi"][idx], atol=1e-12, rtol=0)
    output = dict(status="pass", slurm=os.getenv("SLURM_JOB_ID"), replay_30s=len(x),
                  max_abs_error=abs(check-original).max(0).tolist(),
                  order=["mi", "cycles", "s", "r"], replay_5s=len(idx),
                  sha256=hashlib.sha256((work / "v6-sleep.json").read_bytes()).hexdigest())
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
