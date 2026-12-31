"""Read only the two development splits. All row-level material stays private."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import numpy as np

from support import sha, support

ARCHIVE = Path(os.environ.get('ARCHIVE', '.'))
DATA = ARCHIVE/'CFM4EEG-rebuild-20261021/data/processed'
COHORT = ARCHIVE/'CFM4EEG-structure-cohorts-20261219'
K = dict(tusz=2, isruc=5, iiic=6, tuev=6)
TRAIN = dict(tusz=326668, isruc=69420, iiic=73637, tuev=68445)
VAL = dict(tusz=156395, isruc=9360, iiic=15778, tuev=15487)
MANIFEST = dict(tusz='e751cc2012f4a47aa55ea77e24cab32e8d09c32e8609dcd817556338330947bf',
                isruc='bb08a6596a766d4ced275edeb9a6ce362703092198f2ad1967ee1ea2f53063d8',
                iiic='3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715',
                tuev='5fd1f6a4162aecc165a53a9de38832f5e9c81e02c2e201704ee41032c184f661')
PLAN = '04f32eec73d0096255d8790ba5a158a7189e5f9e385af0baf53797a9510e0a5d'


def require(ok, note):
    if not ok:
        raise ValueError(note)


def plain(v):
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, np.generic):
        return v.item()
    raise TypeError(type(v))


def save(path, data):
    with Path(path).open('x') as f:
        json.dump(data, f, default=plain, allow_nan=False, indent=2)
        f.write('\n')


def compact(x):
    return np.unique(x, return_inverse=True)[1].ravel()


def inputs(d, s):
    require(d in K and s in ('train','val'), 'split')
    path = DATA/d
    require(sha(path/'manifest.json') == MANIFEST[d], 'manifest mismatch')
    m = json.loads((path/'manifest.json').read_text())
    spec = m['splits'][s]
    require(set(m['splits']['train']['subjects']).isdisjoint(m['splits']['val']['subjects']), 'overlap')
    y = np.load(path/f'{s}_labels.npy', allow_pickle=False)
    require(np.array_equal(np.unique(y), np.arange(K[d])), 'incomplete labels')
    require(y.size == (TRAIN if s == 'train' else VAL)[d], 'label count')
    if d == 'isruc':
        require(y.shape == (y.size//20,20) and y.size == spec['n_epochs'], 'sequence shape')
    return y.ravel().astype(np.int64), m


def bind_tusz(m, y):
    """Same order as cfc_cohort_tuh. Limit all raw reads to training records."""
    spec = m['splits']['train']
    subjects = sorted(spec['subjects'])
    paths = {}
    for i, sid in enumerate(subjects):
        p = ARCHIVE/'data/raw/tuh/tusz/edf/train'/sid
        for edf in p.rglob('*.edf'):
            if edf.name in m['raw_sha256']:
                require(edf.name not in paths, 'nonunique recording name')
                paths[edf.name] = (i, edf)
    require(len({v[0] for v in paths.values()}) == len(subjects), 'training membership')
    print('accepted', len(paths), 'people', len(subjects), flush=True)

    def replay(name):
        i, edf = paths[name]
        with edf.open('rb') as f:
            f.seek(236)
            samples = round(int(f.read(8)) * float(f.read(8)) * 200)
        require(samples >= 2000, 'short accepted record')
        labels = np.zeros(samples//2000, int)
        starts = np.arange(len(labels))*2000
        raw = edf.with_suffix('.csv_bi').read_bytes()
        for line in raw.decode().splitlines():
            r = line.strip().split(',')
            if len(r) >= 4 and r[3].strip().lower() in ('seiz','seizure'):
                a, b = float(r[1])*200, float(r[2])*200
                labels[np.minimum(b, starts+2000) > np.maximum(a, starts)] = 1
        require(sha(edf) == m['raw_sha256'][name], 'accepted EDF digest')
        return i, labels, samples%2000, hashlib.sha256(raw).digest()

    annotations = hashlib.sha256()
    g = np.full(len(y), -1)
    a = tail = 0
    order = [name for name in m['raw_sha256'] if name in paths]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for j, (i, labels, rem, digest) in enumerate(ex.map(replay, order), start=1):
            b = a + len(labels)
            require(np.array_equal(y[a:b], labels), f'label mismatch at accepted file {j}')
            g[a:b] = i
            a = b
            tail += rem
            annotations.update(digest)
            if j % 500 == 0:
                print(j, 'records', a, 'rows', flush=True)
    require(a == len(y) == spec['n_windows'] and tail == spec['discarded_tail_samples'], 'tail')
    require(len(np.unique(g)) == len(subjects) and g.min() == 0, 'incomplete patients')
    return g, dict(files=len(paths), tail=tail, annotations=annotations.hexdigest())


def bind_sleep(m, y):
    spec = m['splits']['train']
    log = COHORT/'prep-isruc-363516.out'
    digest = sha(log)
    require(digest == '1a123c6c431b536b5ae753432f9343cd184c6940bee7dfaf7d321871d97e3d3e', 'source log')
    pattern = r'sub\s+(\d+) \[train\] \((\d+), 20, 6, 6000\) dropped_tail=(\d+)'
    rows = sorted(tuple(map(int, v)) for v in re.findall(pattern, log.read_text()))
    require([r[0] for r in rows] == sorted(map(int, spec['subjects'])), 'subject order')
    require(sum(r[2] for r in rows) == spec['discarded_tail_samples'], 'discarded samples')
    size = [r[1]*20 for r in rows]
    g = np.repeat(np.arange(len(size)), size)
    path = COHORT/'isruc_train_patient.npy'
    require(sha(path) == '1f91d8c93300a450c40cafed1a99dfb62477fb5770b52bdd98966e602837b9ba', 'sleep map')
    require(np.array_equal(g, np.load(path,allow_pickle=False)) and len(g) == len(y), 'sequence order')
    require('labels=' + str(np.bincount(y).tolist()) in log.read_text(), 'sleep class counts')
    return g, dict(log=digest, subjects=len(rows), sequences=sum(size)//20)


def waveform_groups(d, s, n):
    """Hash contiguous windows in small chunks rather than mapping 42 GB at once."""
    require(d in K and s in ('train','val'), 'split')
    path = DATA/d/f'{s}_signals.npy'
    raw = np.load(path, mmap_mode='r', allow_pickle=False)
    require(raw.flags.c_contiguous and raw.dtype == np.float32, 'signal format')
    arr = raw.reshape(-1, *raw.shape[-2:])
    require(len(arr) == n, 'waveform count')
    keys, zero = np.empty(n, 'V32'), np.empty(n, bool)
    w = arr.strides[0]
    with path.open('rb') as f:
        f.seek(raw.offset)
        for start in range(0, n, 128):
            b = min(128, n-start)
            rows = np.fromfile(f, dtype=arr.dtype, count=b*w//4).reshape(b,-1)
            require(np.isfinite(rows).all(), 'nonfinite signal')
            zero[start:start+b] = ~np.any(rows,axis=1)
            keys[start:start+b] = [hashlib.sha256(row).digest() for row in rows]
        require(not f.read(1), 'unexpected trailing bytes')
    return keys, zero


# As in the approved heldout split, allowing two and five classes.
def link(group, keys, skip=None):
    """Connected components of the group--waveform graph, including transitive links."""
    g = compact(group)
    p = np.arange(g.max() + 1)

    def root(i):
        while p[i] != i:
            p[i] = p[p[i]]
            i = p[i]
        return i

    seen = {}
    for j, (i, key) in enumerate(zip(g, keys, strict=True)):
        if skip is not None and skip[j]:
            continue
        a, b = root(i), root(seen.setdefault(key.tobytes(), i))
        if a != b:
            p[max(a, b)] = min(a, b)
    return compact([root(i) for i in g])


def balance(y, group, component, k):
    """Pack large/rare components first. Minimize deviations of counts and class coverage."""
    g, u = compact(component), compact(group)
    c = np.zeros((g.max() + 1, k), int)
    np.add.at(c, (g, y), 1)
    require(len(c) >= 4, "too few independent groups")
    presence = np.zeros_like(c)
    cu = np.unique(np.stack([g, u, y], axis=1), axis=0)
    np.add.at(presence, (cu[:, 0], cu[:, 2]), 1)
    sizes = np.bincount(g[np.unique(u, return_index=True)[1]], minlength=len(c))
    a = np.column_stack((c, presence, c.sum(1), sizes))
    a = a / np.maximum(a.sum(0), 1)
    rng = np.random.default_rng(20261231)
    best = None
    for _ in range(32):
        order = np.argsort(-np.linalg.norm(a, axis=1) * rng.uniform(.85, 1.15, len(a)))
        bins = np.zeros((4, a.shape[1]))
        f = np.zeros(len(a), np.int8)
        for i in order:
            j = int(np.argmin(bins @ a[i]))
            f[i] = j
            bins[j] += a[i]
        loss = ((bins - .25) ** 2).sum() + (bins[:, :k] == 0).sum()
        if best is None or loss < best[0]:
            best = (loss, f)
    return best[1][g]


def purge(wave, candidates, held):
    """Never drop a query. Remove its copies only from the rows used for fitting."""
    require(not np.intersect1d(candidates, held).size, "fit and held rows overlap")
    drop = np.isin(wave[candidates], wave[held])
    keep = candidates[~drop]
    require(len(keep) and len(held), "empty partition after purge")
    require(not np.intersect1d(wave[keep], wave[held]).size, "duplicate leak")
    return keep, candidates[drop]


def prep(d):
    require(d in ('isruc','tusz') and sha('plan-3.md') == PLAN, 'training plan')
    y, m = inputs(d, 'train')
    g, details = (bind_sleep if d == 'isruc' else bind_tusz)(m, y)
    print('membership and labels verified', len(y), len(np.unique(g)), flush=True)
    keys, zero = waveform_groups(d, 'train', len(y))
    c = link(g, keys, skip=zero)
    wave = compact(keys)
    outer = balance(y, g, c, K[d])
    checks = []
    for q in range(4):
        held = np.flatnonzero(outer == q)
        fit, cut = purge(wave, np.flatnonzero(outer != q), held)
        require(not np.intersect1d(g[fit], g[held]).size, 'patient leakage')
        require(not np.intersect1d(c[outer != q], c[held]).size, 'component split')
        require(len(np.unique(y[fit])) == K[d], 'class absent in fit')
        checks.append(dict(held=len(held), fit=len(fit), cut=len(cut),
                           patients=len(np.unique(g[held])), counts=np.bincount(y[held], minlength=K[d])))
    path = Path(f'{d}-folds.npz')
    with path.open('xb') as f:
        np.savez(f, y=y, unit=g, component=c, wave=wave, zero=zero, outer=outer)
    receipt = dict(dataset=d, source=details, support=support(y,g), folds=checks,
                   components=len(np.unique(c)), zero=int(zero.sum()), job=os.getenv('SLURM_JOB_ID'),
                   hashes=dict(manifest=MANIFEST[d], labels=sha(DATA/d/'train_labels.npy'),
                               waves=hashlib.sha256(keys).hexdigest(), mapping=hashlib.sha256(g).hexdigest(),
                               plan=PLAN, code=sha(__file__), folds=sha(path)))
    save(f'{d}-folds.json', receipt)
    print('folds ready', d, checks)


if __name__ == '__main__':
    prep(sys.argv[1])
