"""Fit a positive base scale and an additive bias-free map on grouped training scores."""
import numpy as np
import torch
from scipy.optimize import minimize
from scipy.special import logsumexp

from paclock_bench.models.couplet import Couplet
from ..cross_dataset import LENGTH
from .folds import FOLDS, purge, require

# Descending order implements the tie rule. The scale has no ridge penalty.
RIDGE = (10., 1., .1, .01, .001, .0001)
MIN_SCALE = 1.e-8


def loss_grad(theta, x, z, y, ridge):
    weight = theta[1:].reshape(z.shape[1], x.shape[1])
    scores = x @ weight.T + theta[0] * z
    rows = np.arange(len(y))
    top = scores.max(1)
    scores -= top[:, None]
    correct = scores[rows, y]
    np.exp(scores, out=scores)
    den = scores.sum(1)
    value = (np.log(den) - correct).mean() + ridge * .5 * np.square(weight).sum()
    scores /= den[:, None]
    scores[rows, y] -= 1.
    scores /= len(y)
    grad = np.empty_like(theta)
    grad[0] = np.einsum("ij,ij->", scores, z)
    grad[1:] = (scores.T @ x + ridge * weight).ravel()
    return value, grad


def solve(x, z, y, ridge, initial=None):
    if initial is None:
        initial = np.zeros(1 + x.shape[1] * z.shape[1])
        initial[0] = 1.
    result = minimize(loss_grad, initial, jac=True, args=(x, z, y, ridge), method="L-BFGS-B",
                      bounds=[(MIN_SCALE, None)] + [(None, None)] * (len(initial) - 1),
                      options=dict(maxiter=1000, maxls=50, gtol=1.e-7, ftol=1.e-11, maxcor=16))
    require(result.success and np.isfinite(result.x).all() and result.x[0] > 0,
            f"ridge optimization failed: {result.message}")
    return result.x


def prepare_layer(name, arm, x, rows):
    layer = Couplet(name, LENGTH[name], 6, arm)
    raw = torch.as_tensor(x[rows], dtype=torch.float32)
    layer.set_statistics(raw)
    return layer, layer.standardize(raw).numpy().astype(np.float64)


def apply_layer(layer, x, z):
    with torch.no_grad():
        values = layer.standardize(torch.as_tensor(x, dtype=torch.float32))
        return (torch.as_tensor(z, dtype=torch.float32) + values @ layer.weight.T).numpy()


def fit_layer(name, arm, x, z, y, wave, rows, cv):
    """The validation loss uses a*z+W*x. Only W/a enters the serialized model."""
    scores = np.zeros(len(RIDGE))
    counts, boundaries = [], []
    z = z.astype(np.float64, copy=False)
    for j in np.unique(cv[rows]):
        query = rows[cv[rows] == j]
        take, dropped = purge(wave, rows[cv[rows] != j], query)
        counts.append(dict(fold=int(j), fit=len(take), held=len(query), removed=len(dropped)))
        layer, xx = prepare_layer(name, arm, x, take)
        future = layer.standardize(torch.as_tensor(x[query], dtype=torch.float32)).numpy().astype(np.float64)
        zz, yy = z[take], y[take]
        theta = None
        for k, ridge in enumerate(RIDGE):
            theta = solve(xx, zz, yy, ridge, theta)
            if theta[0] <= MIN_SCALE:
                boundaries.append((int(j), ridge))
            v = theta[0] * z[query] + future @ theta[1:].reshape(6, 72).T
            scores[k] += (logsumexp(v, axis=1) - v[np.arange(len(query)), y[query]]).sum()
    require(sum(c["held"] for c in counts) == len(rows) and len(counts) in (3, 4), "incomplete CV")
    scores /= len(rows)
    require(np.isfinite(scores).all(), "nonfinite validation objective")
    ridge = RIDGE[int(scores.argmin())]
    layer, xx = prepare_layer(name, arm, x, rows)
    theta = solve(xx, z[rows], y[rows], ridge)
    a = float(theta[0])
    with torch.no_grad():
        layer.weight.copy_(torch.from_numpy(theta[1:].reshape(6, 72) / a))
    return layer, dict(scale=a, ridge=ridge, fit=len(rows), cv_loss=scores.tolist(), cv=counts,
                       boundary=a <= MIN_SCALE, cv_boundary=boundaries)


def partitions(f, reference):
    """Strict estimates keep the fit and query inside one unseen encoder fold."""
    outer, inner = f["outer"], f["inner"]
    wave = f.get("wave", f["component"])
    for fold in FOLDS:
        whole = np.flatnonzero(outer == fold)
        if reference:
            fit, cut = purge(wave, np.flatnonzero(outer != fold), whole)
            yield fold, None, fit, whole, outer, cut
        else:
            for part in FOLDS:
                query = whole[inner[whole] == part]
                take, cut = purge(wave, whole[inner[whole] != part], query)
                yield fold, part, take, query, inner, cut


def cross_fit(name, arm, x, z, f, reference):
    delta = np.full_like(z, np.nan, dtype="f4")
    detail = []
    for i, j, fit, query, cv, cut in partitions(f, reference):
        require(np.isnan(delta[query]).all(), "scored twice")
        head, audit = fit_layer(name, arm, x, z, f["y"], f.get("wave", f["component"]), fit, cv)
        delta[query] = apply_layer(head, x[query], z[query])
        detail.append(dict(outer=i, inner=j, removed=len(cut), held=len(query), **audit))
    require(np.isfinite(delta).all(), "incomplete cross-fit")
    return delta, detail
