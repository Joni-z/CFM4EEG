"""Analyze one split after all three validation replays for that cohort finish."""
import json
import os
from pathlib import Path
import sys

import numpy as np

from patients import K, PLAN, inputs, require, save, sha
from halves import balanced_half, mapping
from evaluate import predict, standardize
from metrics import compare


def fit_arms(x, y, base, side, k):
    require(set(np.unique(side)) == {False,True} and side.dtype==bool, 'unusable halves')
    require(base.shape == (3,len(y),1 if k==2 else k) and np.isfinite(base).all(), 'seed logits')
    require(all(x[a].shape == (len(y),72) for a in ('perm','real')), 'feature width')
    output = {a: np.full((3,len(y),k),np.nan) for a in ('off','real','perm')}
    for pred in (side, ~side):
        fit, held = np.flatnonzero(~pred), np.flatnonzero(pred)
        require(len(np.unique(y[held]))==k, 'held class coverage')
        features = {a: standardize(x[a],fit) for a in ('real','perm')}
        for seed,z in enumerate(base):
            norm = standardize(z,fit)
            for arm, logits in output.items():
                v = norm if arm=='off' else np.column_stack((norm,features[arm]))
                logits[seed,held], _ = predict(v, y, fit, held, k, .01)
    return output


def read_inputs(d,j):
    require(d in K and j in range(10), 'task')
    hashes = {}
    for suffix in ('splits','base'):
        path = Path(f'{d}-{suffix}.json')
        meta = json.loads(path.read_text())
        hashes[suffix]=sha(path)
        require(sha(path.with_suffix('.npz')) == meta['sha256'] and meta['dataset']==d
                and meta['plan']==sha('plan-3.md')==PLAN, 'receipt')
        if suffix=='splits':
            info=meta
        else:
            require(meta['prediction']==sha('prediction-3.json')==
                    '0e2bbcf391302007a294e64124238bb33c32320a8ce1166c67ee9bf301fbf7bc', 'prediction')
            require([v['seed'] for v in meta['seeds']]==[0,1,2] and meta['splits']==info['sha256']
                    and meta['labels']==info['hashes']['labels'], 'wrong input')
    with np.load(f'{d}-splits.npz',allow_pickle=False) as f:
        g, y = f['unit'],f['y']
        side = f['sides'][j]
        x = {a:f[a] for a in ('real','perm')}
    require(np.array_equal(g,mapping(d)) and np.array_equal(y,inputs(d,'val')[0]), 'row alignment')
    with np.load(f'{d}-base.npz',allow_pickle=False) as f:
        require(np.array_equal(y,f['y']), 'validation labels')
        base = f['logits']
    counts = np.bincount(g*K[d]+y,minlength=(g.max()+1)*K[d]).reshape(-1,K[d])
    require(np.array_equal(side,balanced_half(counts,j)), 'assignment changed')
    return g,y,x,base,side.astype(bool)[g],hashes


def main(d,j):
    g,y,x,base,side,hashes = read_inputs(d,j)
    require(not np.intersect1d(g[side],g[~side]).size,'overlap')
    arms = fit_arms(x,y,base,side,K[d])
    result = compare(y,g,arms,j==0)
    if j==0:
        path = Path(f'{d}-reference.npz')
        with path.open('xb') as stream:
            np.savez(stream, **arms)
        hashes['reference'] = sha(path)
    save(f'{d}-report-{j}.json', dict(dataset=d,draw=j,scores=result,hashes=hashes,code=sha(__file__),
         metrics=sha(Path(__file__).with_name('metrics.py')), job=os.getenv('SLURM_JOB_ID')))
    print(d,j,'completed',len(y),'validation rows')


if __name__=='__main__':
    main(sys.argv[1],int(sys.argv[2]))
