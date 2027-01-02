"""Probe, data isolation and column controls on generated arrays only."""
import numpy as np
from scipy.special import log_softmax
from sklearn.linear_model import LogisticRegression
from probe import (ARMS, C, balance, calibrated, calibrate, columns, fit, hessian0,
                   matrices, S, S_PERM)
from prepare import split_folds


def main():
    rng = np.random.default_rng(1)
    n = 1800
    y = rng.choice(6, size=n, p=[.2, .15, .2, .2, .2, .05])
    raw = rng.normal(size=(n, 936))
    raw[:, 6] = np.nan
    raw[:1200, 7] = 0
    raw[:550, 8] = np.nan
    raw[:, 9] = y + rng.normal(size=n)
    raw[:, 10] = raw[:, 9]
    rows = np.arange(1200), np.arange(1200, 1500), np.arange(1500, 1800)
    blocks = matrices(raw, rows, "iiic", 3)
    changed = raw.copy()
    changed[1200:] *= -10
    np.testing.assert_array_equal(blocks[0], matrices(changed, rows, "iiic", 3)[0])
    np.testing.assert_array_equal(blocks[0][:, 6:8], 0.)
    for m in blocks:
        np.testing.assert_array_equal(np.sort(m[:, S], 0), np.sort(m[:, S_PERM], 0))
    assert len(set(ARMS)) == 28
    for name in ARMS:
        base, arm = name.split("/")
        size = {"M":516, "W":630, "WS":792, "WSp":792}[base] + (0 if arm=="off" else 72 if arm.startswith("both") else 36)
        z = columns(base, arm)
        assert len(np.unique(z)) == len(z) == size + 1 and z[-1] == 1098
    idx = np.r_[0:24, 1098]
    x, a, b = [v[:, idx] for v in blocks]
    t, c, _ = [y[r] for r in rows]
    w = balance(t)
    theta, steps, gap = fit(x, t, w, hessian0(x, w))
    sk = LogisticRegression(C=C, class_weight="balanced", solver="lbfgs", tol=1e-10, max_iter=2000)
    sk.fit(x[:, :-1], t)
    diff = np.max(np.abs(sk.decision_function(b[:, :-1]) - b @ theta))
    assert diff < 1e-5, diff
    z = a @ theta
    coef = calibrate(z, c)
    def cost(scores):
        return -balance(c) @ log_softmax(scores, axis=1)[np.arange(len(c)), c]
    assert cost(calibrated(z, coef)) + .001 * (coef[1:]**2).sum() <= cost(z) + 1e-10
    print("sklearn logit max error", diff, "gradient", gap, "iterations", steps)
    # Duplicate injection both across and inside outer splits.
    patient = np.repeat(np.arange(48), 6)
    f, inner = patient // 12, (patient % 12) // 3
    y = np.arange(len(f)) % 6
    wave = np.arange(len(y))
    wave[[0, 18, 100]] = 0
    wave[19] = 1
    purge = [np.flatnonzero((f != k) & np.isin(wave, wave[f == k])) for k in range(4)]
    folds, stat = split_folds((y, patient, f, inner, purge), wave)
    assert stat[0]["removed_outer"] == 1 and stat[1]["removed_outer"] == 2 and stat[2]["removed_inner"] == 3
    assert sum(len(held) for _, _, held in folds) == len(y)
    print("All arm widths, shuffle, leakage, calibration, duplicate and coverage checks passed.")


if __name__ == "__main__":
    main()
