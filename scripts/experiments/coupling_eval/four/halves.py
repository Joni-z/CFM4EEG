"""Patient-disjoint split receipts. This stage never opens a checkpoint."""
import hashlib
import os
from pathlib import Path
import sys

import numpy as np

from evaluate import columns
from patients import (ARCHIVE, K, PLAN, compact, inputs, require, save,
                      sha, support, waveform_groups)

MAPPING = dict(tuev='5608ea0fe0ede8753df67fa0302d9e86e8b5e2a5ff270f1215c9d817938ab95b',
               iiic='a1374b2cbe04615ecc96386a99810e178069e93f5b47f86e97f512e317d12ef6',
               isruc='67adea5dbecefee9b3f52e012ac871fdb087247d88ee9beaa53b03f005a18a31',
               tusz='f5761afe294f02d6ad6da1bd83f7ba268d160d0572dac1ef66c6205892a5e051')
UNITS = dict(tuev=58, iiic=545, isruc=10, tusz=53)


def mapping(d):
    path = ((ARCHIVE/'CFM4EEG-iiic-patients-20261231') if d == 'iiic' else
            (ARCHIVE/'CFM4EEG-structure-20261219/data'/d))/'val_patient.npy'
    require(sha(path) == MAPPING[d], 'patient mapping fingerprint')
    a = compact(np.load(path, allow_pickle=False))
    require(a.max()+1 == UNITS[d], 'patient count')
    return a


def balanced_half(counts, draw):
    """Fix near-equal patient counts and minimize imbalance without model scores."""
    rng = np.random.default_rng([20261221, draw])
    n = len(counts)
    table = np.column_stack([counts, counts.sum(1)])
    total = table.sum(0)
    best, keep = np.inf, None
    for _ in range(256):
        mask = rng.permutation(n) < n / 2
        left = table[mask].sum(0)
        if np.any(left == 0) or np.any(left == total):
            continue
        err = np.sum((2 * left / total - 1)**2)
        if err < best:
            best, keep = err, mask
    return keep


def halves(g, y, wave, zero):
    k = y.max()+1
    counts = np.bincount(g*k+y, minlength=(g.max()+1)*k).reshape(-1,k)
    sides = np.full((10,len(counts)), -1, 'i1')
    seen, table = {}, []
    for j in range(10):
        pick = balanced_half(counts,j)
        if pick is None:
            table.append(dict(draw=j, valid=False))
            continue
        sides[j] = pick
        mask = pick[g]
        require(not np.intersect1d(g[mask], g[~mask]).size, 'overlap')
        key = (pick ^ pick[0]).tobytes()
        duplicate = seen.get(key)
        seen.setdefault(key,j)
        shared = np.intersect1d(wave[mask],wave[~mask])
        repeats = np.isin(wave,shared)
        rec = dict(draw=j, valid=True, duplicate_of=duplicate, patients=[pick.sum(),(~pick).sum()],
                   shared_waveforms=len(shared), shared_rows=repeats.sum(), shared_zero=(repeats&zero).sum(),
                   counts=[counts[x].sum(0) for x in (pick,~pick)],
                   patients_by_class=[(counts[x]>0).sum(0) for x in (pick,~pick)])
        table.append(rec)
    return sides, table, len(seen)


def main(d):
    require(d in K and sha('plan-3.md') == PLAN, 'plan confirmation')
    y,_ = inputs(d, 'val')
    g = mapping(d)
    require(g.shape == y.shape, 'patient label correspondence')
    keys, zero = waveform_groups(d,'val',len(y))
    wave = compact(keys)
    sides, table, unique = halves(g, y, wave, zero)
    x, labels, hashes = columns(ARCHIVE,d,'val',False)
    require(np.array_equal(labels,y), 'atlas data order')
    require(all(arr.shape == (len(y),72) for arr in x.values()), 'coupling columns')
    dest = Path(f'{d}-splits.npz')
    with dest.open('xb') as stream:
        np.savez(stream,y=y,unit=g,sides=sides,**x)
    save(dest.with_suffix('.json'), dict(dataset=d, hashes=hashes, raw_sha=hashlib.sha256(keys).hexdigest(),
         subjects_sha=MAPPING[d], support=support(y,g), unique=unique, assignments=table,
         zero=zero.sum(), sha256=sha(dest), plan=PLAN, code=sha(__file__), job=os.getenv('SLURM_JOB_ID')))
    print(d,'valid',sum(a['valid'] for a in table),'unique',unique,'units',len(np.unique(g)))


if __name__ == '__main__':
    main(sys.argv[1])
