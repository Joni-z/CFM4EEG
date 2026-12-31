"""Checks for paired folds and fold-local preprocessing. All row data stay private."""
from pathlib import Path
import hashlib
import json

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

SEED = 20261231
N = 10000
NAMES = {'tuev': 'SPSW GPED PLED EYEM ARTF BCKG'.split(),
         'iiic': 'Other SZ LPD GPD LRDA GRDA'.split()}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return Path(path).read_text(encoding='utf-8')


def plain(t):
    if isinstance(t, dict):
        return {k: plain(v) for k, v in t.items()}
    if isinstance(t, (list, tuple, np.ndarray)):
        return [plain(v) for v in t]
    if isinstance(t, (float, np.floating)):
        return float(t) if np.isfinite(t) else None
    if isinstance(t, (np.bool_, np.integer)):
        return t.item()
    return t


def save(path, obj):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(plain(obj), stream, indent=1, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def compact(x):
    return np.unique(x, return_inverse=True)[1].reshape(-1)


def first_indices(x):
    return np.unique(x, return_index=True)[1]


def linked(unit, wave):
    """Join unit labels only through exact duplicate waveforms."""
    u = compact(unit)
    groups = np.arange(u.max() + 1)
    seen = {}
    for person, key in zip(u, wave, strict=True):
        other = seen.setdefault(key, person)
        if groups[person] != groups[other]:
            groups[groups == groups[person]] = groups[other]
    return compact(groups[u])


def equivalent(a, b):
    """Check both directions; group ids themselves need not be identical."""
    _, idx, inv = np.unique(a, return_inverse=True, return_index=True)
    return len(idx) == len(np.unique(b)) and np.array_equal(b[idx][inv.reshape(-1)], b)


def check_folds(f, d):
    keys = {'outer', 'inner', 'unit', 'component', 'y'} | ({'wave', 'zero'} if d == 'iiic' else set())
    require(set(f) == keys, 'unexpected fold fields')
    n = len(f['y'])
    require(all(v.shape == (n,) and v.dtype.kind in ('b' if k == 'zero' else 'iu') for k, v in f.items()), 'fold vector shape')
    for k, size in [('y', 6), ('outer', 4), ('inner', 4)]:
        require(np.array_equal(np.unique(f[k]), np.arange(size)), 'invalid ' + k)
    tag = 4 * f['outer'] + f['inner']
    require(len(np.unique(tag)) == 16, 'empty inner split')
    for k in ['unit', 'component']:
        g = f[k]
        require(np.array_equal(compact(g), g), 'noncompact ' + k)
        ix = first_indices(g)
        require(np.array_equal(tag[ix][g], tag), 'group leakage')
    ix = first_indices(f['unit'])
    require(np.array_equal(f['component'][ix][f['unit']], f['component']), 'unit split')
    if d == 'iiic':
        require(n == 73637 and len(ix) == 862, 'wrong IIIC patient groups')
        keys = f['wave'].astype(int).copy()
        keys[f['zero']] = -np.flatnonzero(f['zero']) - 1
        require(equivalent(linked(f['unit'], keys), f['component']), 'wrong IIIC components')
    else:
        require(d == 'tuev' and n == 68445 and len(ix) == 232, 'wrong training cohort')


def load_folds(folder, d):
    meta = json.loads(read(folder / 'summary.json'))
    path = folder / 'folds.npz'
    require(meta['dataset'] == d and sha(path) == meta['sha256'], 'fold provenance')
    with np.load(path, allow_pickle=False) as data:
        f = dict(data)
    check_folds(f, d)
    require(meta['rows'] == len(f['y']) and meta['groups'] == len(np.unique(f['unit'])), 'fold metadata')
    return f, meta


def split_rows(f, q):
    query = np.flatnonzero(f['outer'] == q)
    fit = np.flatnonzero(f['outer'] != q)
    code = f.get('wave', f['component'])
    same = np.isin(code[fit], code[query])
    return fit[~same], query, fit[same]


def standardize(raw, fit):
    """Lower training median, population standard deviation, constant-column guard."""
    x = raw.astype('f8', copy=True)
    bad = ~np.isfinite(x)
    for j in np.flatnonzero(bad.any(0)):
        ok = x[fit[~bad[fit, j]], j]
        m = (len(ok) - 1) // 2
        x[bad[:, j], j] = np.partition(ok, m)[m] if len(ok) else 0.
    center, scale = x[fit].mean(0), x[fit].std(0)
    scale[scale <= 1e-9 * (1 + np.abs(center))] = 1.
    x -= center
    x /= scale
    require(np.isfinite(x).all(), 'bad standardized columns')
    return x


def linear(x, y, offset=None):
    """Balanced atlas regression or the fixed-logit L6 diagnostic with no bias."""
    n, width = x.shape
    atlas = offset is None
    freq = np.bincount(y, minlength=6)
    require(n == len(y) and len(freq) == 6, 'bad labels')
    if atlas:
        require(np.all(freq > 0), 'missing class in fit')
    weights = 1 / (6 * freq[y]) if atlas else np.full(n, 1 / n)
    ridge = 1 / (.001 * n) if atlas else .002
    k = (np.arange(n), y)

    def objective(w):
        w = w.reshape(-1, 6)
        z = x @ w[:width] + (w[-1] if atlas else offset)
        norm = logsumexp(z, axis=1)
        value = weights @ (norm - z[k]) + ridge / 2 * np.square(w[:width]).sum()
        r = np.exp(z - norm[:, None])
        r[k] -= 1
        r *= weights[:, None]
        g = x.T @ r + ridge * w[:width]
        if atlas:
            g = np.vstack((g, r.sum(0)))
        return value, g.ravel()

    opt = minimize(objective, np.zeros((width + int(atlas)) * 6), method='L-BFGS-B', jac=True,
                   options={'gtol': 1e-5 if atlas else 1e-7, 'ftol': 64 * np.finfo(float).eps,
                            'maxiter': 8000, 'maxls': 50, 'maxfun': 20000})
    require(opt.success and np.isfinite(opt.x).all(), str(opt.message))
    return opt.x.reshape(-1, 6), opt.nit


def gain(real, perm, y):
    idx = np.arange(len(y)), y
    return (real[idx] - logsumexp(real, axis=1) - perm[idx] + logsumexp(perm, axis=1)) * (1000 / np.log(2))


FOLD_SHA = {
    'tuev': 'e8e08f7ab19dab4ddc268684cfdbdd50df6f58e66f92cb64ebfc8200e6460f31',
    'iiic': '940d121415842436bfb67a1a5cd169c0f1316ab6e9926aa4ed67bc18ff3b9a36',
}
CUT_SHA = {
    'tuev': '7820c56346cdc449b4d951db1a5ff793c5615ac8505690b0e2a36412eb2f2700',
    'iiic': 'df39830a99fe815892219c211c017103afdde05b7ae7d28521b84d3f0a948f7b',
}


def pinned(folder, d):
    require(sha(folder / 'folds.npz') == FOLD_SHA[d], 'wrong approved fold table')
    require(sha(folder / 'removed.npz') == CUT_SHA[d], 'wrong approved exclusion table')
    f, m = load_folds(folder, d)
    with np.load(folder / 'removed.npz', allow_pickle=False) as removed:
        for q in range(4):
            require(np.array_equal(split_rows(f, q)[2], removed['fold' + str(q)]), 'purge mismatch')
    return f, m
