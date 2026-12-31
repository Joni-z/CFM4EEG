"""Recompute first-split statistics, selected resamples and labels from private arrays."""
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np
from scipy.special import softmax
from sklearn.metrics import auc, precision_recall_curve, cohen_kappa_score

from patients import K, VAL, inputs, require, sha, save


def point(y,p,w,pr):
    prob=softmax(p,axis=1)
    loss=-np.log2(prob[np.arange(len(y)),y])*1000
    k=p.shape[1]
    if len(set(y[w>0])) < k:
        return np.nan, np.nan
    loss=np.mean([np.average(loss[y==i], weights=w[y==i]) for i in range(k)])
    if pr:
        precision, recall, _ = precision_recall_curve(y,prob[:,1],sample_weight=w)
        return loss,auc(recall,precision)
    return loss,cohen_kappa_score(y,p.argmax(1),sample_weight=w)


def review(d):
    splits=json.loads(Path(d+'-splits.json').read_text())
    first=json.loads(Path(d+'-report-0.json').read_text())
    y,_ = inputs(d,'val')
    with np.load(d+'-splits.npz',allow_pickle=False) as labels:
        require(np.array_equal(y,labels['y']), 'validation labels')
        g=labels['unit']
        sides=labels['sides']
    path=Path(d+'-reference.npz')
    require(sha(path)==first['hashes']['reference'],'reference digest')
    with np.load(path,allow_pickle=False) as raw:
        pred=dict(raw)
    n = int(g.max())+1
    seed=np.random.default_rng(20261232)
    w=seed.multinomial(n,np.full(n,1/n),size=10000)
    require(len(y)==VAL[d] and len(pred)==3, 'input')
    for a,z in pred.items():
        measured=np.array([point(y,v,np.ones(len(y)),d=='tusz') for v in z])
        out=first['scores'][a]
        np.testing.assert_allclose(measured.T,[out['loss_by_seed'],out['native_by_seed']],rtol=1e-10,atol=1e-10)
    # Independently compare explicit sample weights against the optimized bootstrap.
    from metrics import pr_auc,kappa
    check=w[[0,1,17,107,499,600,1200,1999]].astype(float)
    for a,z in pred.items():
        calc=pr_auc(y,g,softmax(z[0],axis=1)[:,1],check) if d=='tusz' else kappa(y,g,z[0],check)
        raw=[point(y,z[0],weight[g],d=='tusz')[1] for weight in check]
        np.testing.assert_allclose(calc,raw,equal_nan=True,atol=1e-10,rtol=0)
    for j in range(10):
        result=json.loads(Path(f'{d}-report-{j}.json').read_text())
        require(result['draw']==j and result['dataset']==d and result['hashes']['splits']==sha(d+'-splits.json')
                and result['hashes']['base']==sha(d+'-base.json'), 'wrong report')
        t=splits['assignments'][j]['duplicate_of']
        if t is not None:
            earlier=json.loads(Path(f'{d}-report-{t}.json').read_text())
            for key in ('vs_perm','vs_off'):
                for metric in ('mbit','native'):
                    np.testing.assert_allclose(result['scores'][key][metric]['by_seed'],
                                               earlier['scores'][key][metric]['by_seed'],atol=1e-8,rtol=0)
        require(np.isin(sides[j],[0,1]).all() and sides[j].sum()==(n+1)//2,'assignment')
    save(f'{d}-audit.json',dict(dataset=d,job=os.getenv('SLURM_JOB_ID'),code=sha(__file__),
          first_points=18,resamples_checked=24,draws=10,unique=splits['unique'],
          receipts=[sha(f'{d}-report-{j}.json') for j in range(10)]))
    print(d,'independent checks passed')


if __name__=='__main__':
    review(sys.argv[1])
