"""Paired class, label-pair and unit ranks for the fixed OOF rule."""
from collections import defaultdict
from itertools import combinations, permutations

import numpy as np

from common import N, SEED, NAMES, compact, first_indices, gain, require
from scipy.stats import rankdata

PAIRS = list(combinations(range(6), 2))
LABEL_PERMS = np.array(list(permutations(range(6))))
PAIR_PERMS = np.array([[PAIRS.index(tuple(sorted((p[i], p[j])))) for i, j in PAIRS]
                       for p in LABEL_PERMS])
CONTROLS = ('perm', 'off')


def corr(x, y):
    a = rankdata(x, axis=-1)
    b = rankdata(y, axis=-1)
    a -= a.mean(-1, keepdims=True)
    b -= b.mean(-1, keepdims=True)
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.sum(a*b, -1) / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1))


def resample(outer, component, repetitions):
    rng = np.random.default_rng(SEED)
    by = outer[first_indices(component)]
    require(np.array_equal(by[component], outer), 'component spans folds')
    w = np.ones((repetitions + 1, len(by)))
    for q in range(4):
        pick = np.flatnonzero(by == q)
        w[1:, pick] = rng.multinomial(len(pick), np.full(len(pick), 1 / len(pick)), size=repetitions)
    return w


def unit_permutations(f, repetitions):
    u, y = f['unit'], f['y']
    first = first_indices(u)
    main = np.bincount(u * 6 + y, minlength=len(first) * 6).reshape(-1, 6).argmax(1)
    buckets = defaultdict(list)
    for c in np.unique(f['component']):
        ix = np.flatnonzero(f['component'][first] == c)
        ix = ix[np.lexsort((first[ix], main[ix]))]
        buckets[(int(f['outer'][first[ix[0]]]), tuple(main[ix]))].append(ix)
    rng = np.random.default_rng(SEED)
    out = np.tile(np.arange(len(first)), (repetitions, 1))
    for group in buckets.values():
        block = np.stack(group)
        if len(block) < 2:
            continue
        p = rng.random((repetitions, len(block))).argsort(1)
        out[:, block.ravel()] = block[p].reshape(repetitions, -1)
    return out


def weighted_rho(x, y, w):
    """Midranks of the replicated sample, including ties and variable unit counts."""
    def centered(v):
        code = compact(v)
        levels = code.max() + 1
        offset = np.arange(len(w))[:, None] * levels
        totals = np.bincount((code + offset).ravel(), weights=w.ravel(),
                             minlength=len(w) * levels).reshape(len(w), levels)
        ranks = totals.cumsum(1) - 0.5 * totals - 0.5 * totals.sum(1, keepdims=True)
        return ranks[:, code]
    a, b = centered(x), centered(y)
    with np.errstate(divide='ignore', invalid='ignore'):
        return (w*a*b).sum(1) / np.sqrt((w*a*a).sum(1) * (w*b*b).sum(1))


def interval(v):
    ok = v[1:][np.isfinite(v[1:])]
    return dict(value=v[0], valid=len(ok), ci=np.percentile(ok, [2.5, 97.5]) if len(ok) else None)


def chance(x, y, idx, exact):
    v = corr(x, y[idx])
    observed = corr(x, y)
    if not np.isfinite(observed):
        return dict(mean=None, q95=None, tail=None, n=0)
    add = 0 if exact else 1
    return dict(mean=v.mean(), q95=np.quantile(v, .95, method='higher'),
                tail=(add + (v >= observed - 1e-12).sum()) / (len(v) + add), n=len(v))


def decide(a, b, rare, descriptive, repetitions):
    x = a['rho']
    if descriptive or rare or x['valid'] < .95 * repetitions or b['rho']['valid'] < .95 * repetitions:
        return 'descriptive'
    if not np.isfinite(x['value']) or not np.isfinite(b['rho']['value']):
        return 'insufficient'
    if x['value'] <= 0 or b['rho']['value'] <= 0:
        return 'nonpositive'
    if x['ci'][0] > 0 and x['value'] > a['chance']['q95'] + 1e-12:
        return 'supported'
    return 'insufficient'


def net_hits(scores, y):
    return (scores.argmax(-1) == y).astype(int)


def kappa(y, scores):
    def one(z):
        m = np.bincount(y * 6 + z.argmax(1), minlength=36).reshape(6, 6) / len(y)
        chance = m.sum(0) @ m.sum(1)
        return (m.trace() - chance) / (1 - chance)
    return np.array([one(z) for z in scores])


def evaluate(d, f, atlas, net, repetitions=N):
    y, c = f['y'], f['component']
    u = f['unit']
    for arm in ('real', *CONTROLS):
        require(net[arm].shape == (3, len(y), 6) and np.isfinite(net[arm]).all(), 'invalid model scores')
    for arm in ('real', 'perm'):
        require(atlas[arm].shape == (len(y), 6) and np.isfinite(atlas[arm]).all(), 'invalid atlas')
    W = resample(f['outer'], c, repetitions)
    table = lambda v: np.bincount(c * 6 + y, weights=v, minlength=W.shape[1] * 6).reshape(-1, 6)
    counts = table(np.ones(len(y)))
    total = W @ counts
    n_group = (counts > 0).sum(0)
    ucount = np.bincount(u)
    unit_weights = W[:, c[first_indices(u)]]

    def by_class(v):
        with np.errstate(divide='ignore', invalid='ignore'):
            return (W @ table(v)) / total

    def by_unit(v):
        return np.bincount(u, weights=v) / ucount

    x = gain(atlas['real'], atlas['perm'], y)
    X = {'class': by_class(x), 'unit': by_unit(x)}
    Y = {a: {} for a in CONTROLS}
    k = {a: kappa(y, net[a]) for a in net}
    for a in CONTROLS:
        v = net_hits(net['real'], y) - net_hits(net[a], y)
        Y[a]['class'] = [by_class(v.sum(0)) / 3, np.array([by_class(row)[0] for row in v])]
        Y[a]['unit'] = [by_unit(v.sum(0)) / 3, np.array([by_unit(row) for row in v])]
    pair_x, pair_y = [], {a: [] for a in CONTROLS}
    for i, j in PAIRS:
        ix = [i, j]
        binary = (y == j).astype(int)
        pair = lambda v: by_class(v)[:, ix].mean(1)
        pair_x.append(pair(gain(atlas['real'][:, ix], atlas['perm'][:, ix], binary)))
        hits = {a: net_hits(z[:, :, ix], binary) for a, z in net.items()}
        for a in CONTROLS:
            v = hits['real'] - hits[a]
            pair_y[a].append((pair(v.sum(0)) / 3, [pair(row)[0] for row in v]))
    X['pair'] = np.column_stack(pair_x)
    for a in CONTROLS:
        Y[a]['pair'] = [np.column_stack([v[i] for v in pair_y[a]]) for i in [0, 1]]
    result = dict(dataset=d, n=len(y), units=len(ucount), components=W.shape[1], n_draws=repetitions,
                  labels=NAMES[d], class_rows=counts.sum(0), class_groups=n_group,
                  pairs=[NAMES[d][i] + '-' + NAMES[d][j] for i, j in PAIRS], kappa=k)
    result['delta_kappa'] = {a: dict(per_seed=k['real'] - k[a], mean=(k['real'] - k[a]).mean())
                             for a in CONTROLS}
    result['both_at_least_005'] = all(r['mean'] >= .05 for r in result['delta_kappa'].values())
    refs = {'class': LABEL_PERMS, 'pair': PAIR_PERMS, 'unit': unit_permutations(f, repetitions)}
    for level in ('class', 'pair', 'unit'):
        xx = X[level]
        unit = level == 'unit'
        start = xx if unit else xx[0]
        row = result[level] = {}
        if not unit:
            row['x_mbit'] = start
        for a in CONTROLS:
            yy, single = Y[a][level]
            point = yy if unit else yy[0]
            r = weighted_rho(start, yy, unit_weights) if unit else corr(xx, yy)
            row[a] = dict(rho=interval(r), chance=chance(start, point, refs[level], not unit),
                          per_seed=corr(start, single))
            if not unit:
                row[a]['y'] = point
            else:
                row[a]['n_unchanged_units'] = int((point == 0).sum())
        row['decision'] = decide(row['perm'], row['off'], not unit and min(n_group) < 5,
                                 False, repetitions)
    result['all_supported'] = all(result[k]['decision'] == 'supported' for k in refs)
    return result
