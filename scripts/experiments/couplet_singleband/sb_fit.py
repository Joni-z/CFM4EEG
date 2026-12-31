"""The heldout fit (scripts/experiments/heldout/fit.py) for any number of columns.

Scores are a*z + W x with a > 0 unpenalized and a ridge penalty on the bias-free W. Column
statistics follow Couplet.set_statistics and Couplet.standardize operation by operation,
so 72 coupling columns give the heldout numbers bit for bit on the same machine.
"""
import numpy as np
import torch
from scipy.optimize import minimize
from scipy.special import logsumexp

# Descending order implements the tie rule. The scale has no ridge penalty.
RIDGE = (10., 1., .1, .01, .001, .0001)
MIN_SCALE = 1.e-8
FOLDS = range(4)
# Which stored columns make up each arm. Single-band columns come first.
ARMS = {"real": ("real",), "perm": ("perm",), "M": ("band",), "Minv": ("inv",),
        "M+real": ("band", "real"), "M+perm": ("band", "perm"),
        "Minv+real": ("inv", "real"), "Minv+perm": ("inv", "perm")}
PARITY = ("real", "perm")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def columns(store, arm):
    return np.concatenate([np.asarray(store[k], dtype="f4") for k in ARMS[arm]], axis=1)


def purge(wave, candidates, held):
    """Never drop a query. Remove its copies only from the rows used for fitting."""
    require(not np.intersect1d(candidates, held).size, "fit and held rows overlap")
    drop = np.isin(wave[candidates], wave[held])
    keep = candidates[~drop]
    require(len(keep) and len(held), "empty partition after purge")
    require(not np.intersect1d(wave[keep], wave[held]).size, "duplicate leak")
    return keep, candidates[drop]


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


class Head:
    """Fill, center and scale from the fitting rows, then a float32 map to class scores."""

    def __init__(self, raw):
        x = torch.as_tensor(raw, dtype=torch.float32)
        fill = torch.nanmedian(x, dim=0).values.nan_to_num()
        values = torch.where(x.isfinite(), x, fill).double()
        center, scale = values.mean(0), values.std(0, unbiased=False)
        self.fill, self.center = fill, center
        self.scale = torch.where(scale > 1e-9 * (1 + center.abs()), scale, 1.)
        self.weight = None

    def standardize(self, features):
        features = torch.as_tensor(features, dtype=torch.float32)
        filled = torch.where(features.isfinite(), features, self.fill)
        return ((filled.double() - self.center) / self.scale).float()

    def apply(self, x, z):
        with torch.no_grad():
            return (torch.as_tensor(z, dtype=torch.float32) + self.standardize(x) @ self.weight.T).numpy()

    def state(self):
        return dict(fill=self.fill.numpy(), center=self.center.numpy(), scale=self.scale.numpy(),
                    weight=self.weight.numpy())

    @classmethod
    def restore(cls, state):
        head = cls.__new__(cls)
        head.fill, head.center, head.scale, head.weight = (torch.from_numpy(np.asarray(state[k]))
                                                           for k in ("fill", "center", "scale", "weight"))
        return head


def prepare(x, rows):
    head = Head(x[rows])
    return head, head.standardize(x[rows]).numpy().astype(np.float64)


def fit_head(x, z, y, wave, rows, cv):
    """The validation loss uses a*z+W*x. Only W/a is kept."""
    classes, width = z.shape[1], x.shape[1]
    scores = np.zeros(len(RIDGE))
    counts, boundaries = [], []
    z = z.astype(np.float64, copy=False)
    for j in np.unique(cv[rows]):
        query = rows[cv[rows] == j]
        take, dropped = purge(wave, rows[cv[rows] != j], query)
        counts.append(dict(fold=int(j), fit=len(take), held=len(query), removed=len(dropped)))
        head, xx = prepare(x, take)
        future = head.standardize(x[query]).numpy().astype(np.float64)
        zz, yy = z[take], y[take]
        theta = None
        for k, ridge in enumerate(RIDGE):
            theta = solve(xx, zz, yy, ridge, theta)
            if theta[0] <= MIN_SCALE:
                boundaries.append((int(j), ridge))
            v = theta[0] * z[query] + future @ theta[1:].reshape(classes, width).T
            scores[k] += (logsumexp(v, axis=1) - v[np.arange(len(query)), y[query]]).sum()
    require(sum(c["held"] for c in counts) == len(rows) and len(counts) in (3, 4), "incomplete CV")
    scores /= len(rows)
    require(np.isfinite(scores).all(), "nonfinite validation objective")
    ridge = RIDGE[int(scores.argmin())]
    head, xx = prepare(x, rows)
    theta = solve(xx, z[rows], y[rows], ridge)
    a = float(theta[0])
    head.weight = torch.from_numpy(theta[1:].reshape(classes, width) / a).float()
    return head, dict(scale=a, ridge=ridge, fit=len(rows), cv_loss=scores.tolist(), cv=counts,
                      boundary=a <= MIN_SCALE, cv_boundary=boundaries)


def partitions(f):
    """Strict estimates keep the fit and query inside one unseen encoder fold."""
    outer, inner = f["outer"], f["inner"]
    wave = f["wave"] if "wave" in f else f["component"]
    for fold in FOLDS:
        whole = np.flatnonzero(outer == fold)
        for piece in FOLDS:
            query = whole[inner[whole] == piece]
            take, cut = purge(wave, whole[inner[whole] != piece], query)
            yield fold, piece, take, query, inner, cut


def cross_fit(x, z, f):
    delta = np.full_like(z, np.nan, dtype="f4")
    detail = []
    wave = f["wave"] if "wave" in f else f["component"]
    for i, j, fit, query, cv, cut in partitions(f):
        require(np.isnan(delta[query]).all(), "scored twice")
        head, audit = fit_head(x, z, f["y"], wave, fit, cv)
        delta[query] = head.apply(x[query], z[query])
        detail.append(dict(outer=i, inner=j, removed=len(cut), held=len(query), **audit))
    require(np.isfinite(delta).all(), "incomplete cross-fit")
    return delta, detail
