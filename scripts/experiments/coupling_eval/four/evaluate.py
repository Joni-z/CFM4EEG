"""Fixed recipe for the four-cohort atlas and validation readouts."""
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logsumexp

from patients import ARCHIVE, K, PLAN, inputs, purge, require, save, sha

SEED = 20261231


def first_indices(x):
    return np.unique(x, return_index=True)[1]


def read(path):
    return Path(path).read_text()


def columns(root, d, split, full):
    require(d in K and split in ('train', 'val'), 'closed data')
    atlas = root / 'CFM4EEG-cfc-atlas-20261221'
    folder = atlas / 'data' / d
    sys.path.insert(0, str(atlas / 'src-9'))
    import cfc_atlas_probe as ap
    recipe = json.loads(read(folder / 'probe/recipe.json'))
    for filename, checksum in recipe['source'].items():
        require(sha(atlas / 'src-9' / filename) == checksum, 'feature code')
    processed = root / 'CFM4EEG-rebuild-20261021/data/processed' / d
    manifest = sha(processed / 'manifest.json')
    require(manifest == ap.vf.COHORTS[d][1], 'manifest')
    spec = folder / (split + '.json')
    require(sha(spec) == recipe['records'][split], 'feature record')
    spec = json.loads(read(spec))
    label_file = processed / f'{split}_labels.npy'
    y = np.load(label_file, allow_pickle=False).reshape(-1).astype(int)
    require(spec['safe'] and spec['n'] == len(y), 'feature count')
    hashes = {'manifest': manifest, 'labels': sha(label_file)}
    names = {k: [c.split('|') for c in v] for k, v in ap.af.names().items()}

    def load(key):
        p = folder / f'{split}_{key}.npy'
        hashes[key] = sha(p)
        require(hashes[key] == spec['files'][key]['sha256'], 'feature checksum')
        raw = np.load(p, mmap_mode='r', allow_pickle=False)
        require(len(raw) == len(y), 'row count')
        return raw

    x = {}
    if full:
        path = root / 'CFM4EEG-v6-atlas-20261215/results' / d / f'{split}_summaries.npy'
        hashes['spectrum'] = sha(path)
        spectrum = np.load(path, mmap_mode='r', allow_pickle=False)[:, :96]
        x['M'] = np.column_stack([spectrum, load('marginal')]).astype('f4')
        require(x['M'].shape == (len(y), 516), 'wrong baseline')
    for a in ['real', 'perm']:
        key = 'local_' + a
        idx = []
        for kind in ('PAC', 'AAC'):
            family, rule = ap.strength(kind, a)
            keep = [i for i, c in enumerate(names[key]) if rule(c)]
            require(family == key and len(keep) == 36, 'wrong coupling columns')
            idx.extend(keep)
        x[a] = load(key)[:, idx].astype('f4')
    return x, y, hashes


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


def gain(real, perm, y):
    idx = np.arange(len(y)), y
    return (real[idx] - logsumexp(real, axis=1) - perm[idx] + logsumexp(perm, axis=1)) * (1000 / np.log(2))


def resample(outer, component, repetitions):
    rng = np.random.default_rng(SEED)
    by = outer[first_indices(component)]
    require(np.array_equal(by[component], outer), 'component spans folds')
    w = np.ones((repetitions + 1, len(by)))
    for q in range(4):
        pick = np.flatnonzero(by == q)
        w[1:, pick] = rng.multinomial(len(pick), np.full(len(pick), 1 / len(pick)), size=repetitions)
    return w


def interval(v):
    ok = v[1:][np.isfinite(v[1:])]
    return dict(value=v[0], valid=len(ok), ci=np.percentile(ok, [2.5, 97.5]) if len(ok) else None)


def solve(x, y, classes, reg):
    """Balanced loss with a single binary logit or a full softmax, unpenalized intercept."""
    n, width = x.shape
    binary = classes == 2
    outputs = 1 if binary else classes
    counts = np.bincount(y, minlength=classes)
    require(len(counts) == classes and np.all(counts > 0) and n == len(y), 'missing class')
    weight = 1 / (classes * counts[y])
    ridge = 1 / (reg * n)
    idx = np.arange(n), y

    def objective(v):
        theta = v.reshape(width+1, outputs)
        w = theta[:-1]
        z = x @ w + theta[-1]
        if binary:
            z = z.ravel()
            loss = np.logaddexp(0, z) - y*z
            r = ((expit(z) - y) * weight)[:, None]
        else:
            norm = logsumexp(z, axis=1)
            loss = norm - z[idx]
            r = np.exp(z - norm[:, None])
            r[idx] -= 1
            r *= weight[:, None]
        value = weight @ loss + ridge / 2 * np.square(w).sum()
        g = np.vstack((x.T @ r + ridge*w, r.sum(axis=0)))
        return value, g.ravel()

    opt = minimize(objective, np.zeros((width+1)*outputs), method='L-BFGS-B', jac=True,
                   options={'gtol': 1e-5, 'ftol': 64*np.finfo(float).eps, 'maxiter': 8000,
                            'maxls': 50, 'maxfun': 20000})
    require(opt.success and np.isfinite(opt.x).all(), str(opt.message))
    return opt.x.reshape(width+1, outputs), int(opt.nit)


def predict(x, y, fit, held, k, reg):
    require(not np.intersect1d(fit, held).size and len(held), 'invalid split')
    w, steps = solve(x[fit], y[fit], k, reg)
    z = x[held] @ w[:-1] + w[-1]
    if k == 2:
        z = np.column_stack([np.zeros(len(z)), z])
    require(z.shape == (len(held), k) and np.isfinite(z).all(), 'invalid logits')
    return z, steps


def grouped_loss(y, group, delta, weights):
    k = y.max()+1
    counts = np.bincount(group*k+y, minlength=k*weights.shape[1]).reshape(-1,k)
    values = np.bincount(group*k+y, weights=delta, minlength=counts.size).reshape(-1,k)
    with np.errstate(divide='ignore', invalid='ignore'):
        by_class = (weights @ values) / (weights @ counts)
    return by_class.mean(1), by_class


def one_fold(d, q):
    require(d in ('tusz','isruc') and q in range(4) and sha('plan-3.md') == PLAN, 'recipe')
    source = json.loads(read(f'{d}-folds.json'))
    f = Path(f'{d}-folds.npz')
    require(sha(f) == source['hashes']['folds'], 'source folds')
    with np.load(f, allow_pickle=False) as bundle:
        y, g, wave, fold = (bundle[a] for a in ('y','unit','wave','outer'))
    base, labels, hashes = columns(ARCHIVE, d, 'train', True)
    require(np.array_equal(labels, y), 'wrong labels')
    require(hashes['labels'] == source['hashes']['labels'], 'wrong labels digest')
    held = np.flatnonzero(fold == q)
    fit, cut = purge(wave, np.flatnonzero(fold != q), held)
    require(len(cut) == source['folds'][q]['cut'] and not np.intersect1d(g[fit], g[held]).size, 'fold')
    m = standardize(base.pop('M'), fit)
    out = {}
    steps = {}
    for arm in ('real','perm'):
        x = np.column_stack((m, standardize(base[arm], fit)))
        out[arm], steps[arm] = predict(x, y, fit, held, K[d], .001)
        del x
        print(d, q, arm, steps[arm], flush=True)
    dest = Path(f'{d}-eval-{q}.npz')
    with dest.open('xb') as stream:
        np.savez(stream, index=held, **out)
    save(dest.with_suffix('.json'), dict(source=source['hashes'], sha256=sha(dest), inputs=hashes,
         code=sha(__file__), iterations=steps, job=os.getenv('SLURM_JOB_ID')))


def combine(d):
    meta = json.loads(read(f'{d}-folds.json'))
    require(meta['hashes']['plan'] == sha('plan-3.md') == PLAN, 'plan')
    require(meta['hashes']['folds'] == sha(f'{d}-folds.npz'), 'wrong fold digest')
    with np.load(f'{d}-folds.npz', allow_pickle=False) as bundle:
        y, g, outer = (bundle[a] for a in ('y','component','outer'))
    require(np.array_equal(y, inputs(d, 'train')[0]), 'labels and order')
    jobs, iterations, ids = [], [], []
    delta = np.full(len(y), np.nan)
    for q in range(4):
        p = Path(f'{d}-eval-{q}.npz')
        receipt = json.loads(read(p.with_suffix('.json')))
        require(receipt['sha256'] == sha(p) and receipt['source'] == meta['hashes'], 'shard mismatch')
        require(receipt['code'] == sha(__file__), 'code mismatch')
        if q == 0:
            hashes = receipt['inputs']
        require(receipt['inputs'] == hashes, 'inconsistent features')
        ids.append(receipt['sha256'])
        jobs.append(receipt['job'])
        iterations.append(receipt['iterations'])
        with np.load(p, allow_pickle=False) as a:
            idx = np.flatnonzero(outer == q)
            require(np.array_equal(idx, a['index']) and np.isnan(delta[idx]).all(), 'incomplete')
            delta[idx] = gain(a['real'], a['perm'], y[idx])
    require(np.isfinite(delta).all(), 'missing data')
    w = resample(outer, g, 10000)
    pooled, per = grouped_loss(y, g, delta, w)
    require(abs(pooled[0] - np.mean(np.bincount(y,weights=delta)/np.bincount(y))) < 1e-9, 'score')
    save(f'{d}-evaluation.json', dict(dataset=d, rows=len(y), units=meta['support']['units'],
        components=meta['components'], balanced_mbit=interval(pooled), by_class=[interval(t) for t in per.T],
        hashes=dict(**hashes, folds=meta['hashes']['folds'], code=sha(__file__), scores=ids),
        jobs=jobs, iterations=iterations, folds=meta['folds']))
    print(d, interval(pooled))


if __name__ == '__main__':
    if sys.argv[1] == 'fold':
        one_fold(sys.argv[2], int(sys.argv[3]))
    elif sys.argv[1] == 'combine':
        combine(sys.argv[2])
    else:
        raise ValueError('mode')
