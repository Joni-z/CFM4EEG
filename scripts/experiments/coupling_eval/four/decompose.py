"""Post hoc arithmetic decomposition of the first draw; never refit any model."""
import json
import os
from pathlib import Path
import numpy as np
from scipy.special import log_softmax

from patients import inputs, K, save, sha, require


def decompose(d):
    p = Path(f'{d}-reference.npz')
    first = json.loads(Path(f'{d}-report-0.json').read_text())
    require(sha(p)==first['hashes']['reference'], 'score digest')
    y, _ = inputs(d,'val')
    with np.load(p, allow_pickle=False) as r:
        logits={a:r[a] for a in ('real','perm','off')}
    ix=np.arange(len(y))
    losses={a:-log_softmax(z,axis=-1)[:,ix,y].mean(0)*1000/np.log(2) for a,z in logits.items()}
    correct={a:(z.argmax(-1)==y).mean(0) for a,z in logits.items()}
    count=np.bincount(y)
    out={}
    for a in ('perm','off'):
        by_class=np.bincount(y,weights=losses[a]-losses['real'])/count
        recall=np.bincount(y,weights=correct['real']-correct[a])/count
        expected=first['scores']['vs_'+a]['mbit']['value']
        require(abs(by_class.mean()-expected)<1e-9,'reconciliation')
        out[a]=dict(class_delta=by_class,contribution=by_class/K[d],recall=recall)
    save(d+'-components.json',dict(dataset=d,counts=count,controls=out,code=sha(__file__),
        job=os.getenv('SLURM_JOB_ID'),report=sha(f'{d}-report-0.json')))


if __name__=='__main__':
    for dataset in K:
        decompose(dataset)
    print('All eight contrasts reconciled.')
