"""Supplementary y on three strict out-of-fold pairs. Reuse the phase-two verifier."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import log_softmax


def weighted(y,g,net,w):
    """Use row means within classes and equal weight across the six classes."""
    n = w.shape[1]
    idx = g*6+y
    counts = np.bincount(idx,minlength=6*n).reshape(n,6)
    totals = w @ counts
    scores = {}
    for arm in ('real','perm','off'):
        out = []
        for z in net[arm]:
            if z.shape != (len(y),6) or not np.isfinite(z).all():
                raise ValueError('strict scores')
            loss = -log_softmax(z.astype('f8'),axis=1)[np.arange(len(y)),y]*1000/np.log(2)
            sums = np.bincount(idx,weights=loss,minlength=6*n).reshape(n,6)
            with np.errstate(invalid='ignore'):
                out.append(((w@sums)/totals).mean(1))
        scores[arm] = np.array(out)
    return scores


def main(d,folder,accept):
    sys.path.insert(0,str(accept.resolve()))
    from common import pinned, save, sha, require
    from endpoint import run, load_scores
    from ranking import resample, interval
    require(d in ('tuev','iiic') and (folder/'source.json').is_file(), 'awaiting strict scores')
    require(sha('prediction-3.json')=='0e2bbcf391302007a294e64124238bb33c32320a8ce1166c67ee9bf301fbf7bc',
            'wrong prediction')
    result = run(d,folder,accept)
    require(result['matches_source_report'], 'strict source check')
    f,_ = pinned(folder,d)
    net = load_scores(folder,d,f)
    w = resample(f['outer'],f['component'],10000)
    scores = weighted(f['y'],f['component'],net,w)
    out = dict(dataset=d, rows=len(f['y']), units=len(np.unique(f['unit'])),
               folds=sha(folder/'folds.npz'), source=sha(folder/'source.json'),
               strict=[sha(folder/f'pred-seed{i}.npz') for i in range(3)],
               losses={a:v[:,0] for a,v in scores.items()})
    for c in ('perm','off'):
        diff = scores[c]-scores['real']
        out['vs_'+c] = dict(**interval(diff.mean(0)),by_seed=diff[:,0])
    save(d+'-strict.json',out)
    print(d, 'verified three strict readouts, source agreement, and 10000 draws')


if __name__ == '__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('d',choices=['tuev','iiic'])
    arg.add_argument('folder', type=Path)
    arg.add_argument('accept', type=Path)
    a=arg.parse_args()
    main(a.d,a.folder,a.accept)
