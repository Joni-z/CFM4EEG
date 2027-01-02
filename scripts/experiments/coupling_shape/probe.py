"""Fixed balanced multinomial probes with disjoint fitting, calibration and held patients."""
import os
from pathlib import Path
from time import monotonic
import warnings

import numpy as np
from scipy.linalg import cholesky, solve_triangular
from scipy.optimize import minimize

from prepare import HERE, guard, reopen, require, sha, write_json

BASES = ("M", "W", "WS", "WSp")
COUPLING = ("PAC", "AAC", "both")
VERSIONS = ("off", "PAC", "PAC_perm", "AAC", "AAC_perm", "both", "both_perm")
ARMS = tuple(f"{b}/{v}" for b in BASES for v in VERSIONS)
C = .001
K = 6
S = slice(630, 792)
S_PERM = slice(936, 1098)


def columns(base, version):
    idx = np.arange(1099)
    start = idx[:516] if base == "M" else idx[:630]
    if base == "WS":
        start = np.r_[start, idx[S]]
    if base == "WSp":
        start = np.r_[start, idx[S_PERM]]
    p = 864 if version.endswith("_perm") else 792
    rel = version.split("_")[0]
    if rel == "PAC":
        features = idx[p:p+36]
    elif rel == "AAC":
        features = idx[p+36:p+72]
    elif rel == "both":
        features = idx[p:p+72]
    else:
        require(version == "off", "unknown version")
        features = idx[:0]
    return np.r_[start, features, idx[-1]]


def matrices(raw, rows, dataset, fold):
    """Each split has its own S permutation and the fitting split's imputation and scale."""
    blocks = []
    for part, ids in enumerate(rows):
        z = np.asarray(raw[ids], dtype="f8", order="C")
        if part == 0:
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", "All-NaN slice encountered")
                med = np.nanmedian(z, axis=0)
            med[~np.isfinite(med)] = 0.
        r, c = np.where(~np.isfinite(z))
        z[r, c] = med[c]
        if part == 0:
            mean, sd = z.mean(0), z.std(0)
            sd[sd <= 1e-9 * (1 + np.abs(mean))] = 1.
        z -= mean
        z /= sd
        perm = np.random.default_rng([20270101, int(dataset == "iiic"), fold, part]).permutation(len(ids))
        require(np.array_equal(np.sort(perm), np.arange(len(ids))), "shape index")
        blocks.append(np.column_stack((z, z[perm, S], np.ones(len(z)))))
        require(np.isfinite(blocks[-1]).all() and blocks[-1].shape[1] == 1099, "matrix")
    return blocks


def balance(y):
    counts = np.bincount(y, minlength=K)
    require(len(counts) == K and counts.min() > 0, "class count")
    return 1. / (K * counts[y])


def residual(z, y, weights):
    """Stable weighted mean CE and derivative. z is a scratch buffer."""
    rows = np.arange(len(y))
    z -= z.max(axis=1, keepdims=True)
    right = z[rows, y]
    np.exp(z, out=z)
    total = z.sum(1)
    loss = weights @ (np.log(total) - right)
    z /= total[:, None]
    z[rows, y] -= 1.
    z *= weights[:, None]
    return loss, z


def hessian0(x, weights):
    # All arms are submatrices of a common quadratic preconditioner.
    gram = x.T @ (x * (weights / K)[:, None])
    gram.flat[::len(gram)+1] += 1 / (C * len(x))
    gram[-1, -1] -= 1 / (C * len(x))
    return gram


def fit(x, y, weights, gram):
    """Cholesky reparameterization only. The L2 penalty remains in original coordinates."""
    d = x.shape[1]
    ridge = 1 / (C * len(y))
    transform = solve_triangular(cholesky(gram, lower=False), np.eye(d), lower=False, check_finite=False)
    def objective(v):
        theta = transform @ v.reshape(d, K)
        value, residuals = residual(x @ theta, y, weights)
        grad = x.T @ residuals
        grad[:-1] += ridge * theta[:-1]
        loss = value + .5 * ridge * np.sum(theta[:-1]**2)
        return loss, (transform.T @ grad).ravel()
    ans = minimize(objective, np.zeros(d*K), method="L-BFGS-B", jac=True,
                   options={"gtol": 1.e-7, "ftol": 1.e-13, "maxiter": 2000, "maxls": 50})
    require(ans.success, f"fit {ans.message}")
    theta = transform @ ans.x.reshape(d, K)
    _, errors = residual(x @ theta, y, weights)
    gradient = x.T @ errors
    gradient[:-1] += ridge * theta[:-1]
    gap = float(np.max(np.abs(gradient)))
    require(gap < 1.e-5 and np.isfinite(theta).all(), "unconverged probe")
    return theta, int(ans.nit), gap


def calibrate(z, y):
    centered = z - z.mean(1, keepdims=True)
    w = balance(y)
    def objective(v):
        scaled = np.exp(v[0]) * centered
        loss, grad = residual(scaled + v[None, 1:], y, w)
        return loss + .001 * np.sum(v[1:]**2), np.r_[np.sum(grad * scaled), grad.sum(0) + .002*v[1:]]
    ans = minimize(objective, np.zeros(K+1), method="L-BFGS-B", jac=True,
                   options={"gtol": 1.e-8, "ftol": 1.e-14, "maxiter": 500, "maxls": 50})
    require(ans.success and np.isfinite(ans.x).all() and np.max(np.abs(ans.jac)) < 1.e-5,
            f"calibration {ans.message}")
    return ans.x


def calibrated(z, c):
    return np.exp(c[0]) * (z - z.mean(1, keepdims=True)) + c[1:]


def target(d, fold):
    return Path(f"{d}_fold{fold}.npz")


def run_fold(d, h, raw, y, rows):
    began = monotonic()
    train, cal, held = rows
    x, a, b = matrices(raw, rows, d, h)
    w = balance(y[train])
    gram = hessian0(x, w)
    cols, logits, calib, iterations, grad = [], [], [], [], []
    for name in ARMS:
        ids = columns(*name.split("/"))
        design = np.asfortranarray(x[:, ids])
        theta, steps, error = fit(design, y[train], w, gram[np.ix_(ids, ids)])
        del design
        full = np.zeros((x.shape[1], K))
        full[ids] = theta
        c = calibrate(a @ full, y[cal])
        logits.append(b @ full)
        calib.append(c)
        iterations.append(steps)
        grad.append(error)
        cols.append(len(ids) - 1)
        if len(logits) in (1, 7, 14, 21, 28):
            print(d, "fold", h, len(logits), "/", len(ARMS), "seconds", round(monotonic()-began, 1), flush=True)
    require(np.isfinite(logits).all() and np.isfinite(calib).all(), "nonfinite logits")
    with target(d, h).open("xb") as file:
        np.savez(file, arms=ARMS, logits=logits, calibrators=calib, columns=cols,
                 iterations=iterations, max_gradient=grad, source=sha(__file__))


def run_cohort(d):
    raw, y, g, folds, metadata = reopen(d)
    require(not any(target(d, i).exists() for i in range(4)), "existing fold predictions")
    print(d, len(g), "checked, starting four CPU folds", flush=True)
    jobs = []
    for h, rows in enumerate(folds):
        pid = os.fork()
        if not pid:
            try:
                run_fold(d, h, raw, y, rows)
                os._exit(0)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
        jobs.append(pid)
    status = [os.waitpid(pid, 0)[1] for pid in jobs]
    require(not any(status), f"failed folds {status}")
    guard()
    print(d, "finished", 4 * len(ARMS), "fits", flush=True)


if __name__ == "__main__":
    guard()
    for dataset in ("tuev", "iiic"):
        run_cohort(dataset)
