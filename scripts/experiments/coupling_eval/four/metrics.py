"""Patient-weighted evaluation. PR-AUC uses the trapezoidal integral, with tied scores."""
import numpy as np
from scipy.special import softmax, log_softmax

from patients import require
from evaluate import grouped_loss, interval


def pr_auc(y, g, score, w):
    """Only recall-changing thresholds contribute. Preserve intervening negative rows."""
    require(set(y) == {0,1} and np.isfinite(score).all(), 'binary task')
    # Bin negatives between positive thresholds separately from equal-score rows.
    levels = np.unique(-score[y == 1])
    v = np.searchsorted(levels, -score, side='left')
    tied = levels[v.clip(max=len(levels)-1)] == -score
    width = 2*len(levels)+1
    key = g*width + 2*v + tied
    n = w.shape[1]
    targets = np.bincount(key[y==1], minlength=width*n).reshape(n,width)[:,1::2]
    cumulative = np.bincount(key, minlength=width*n).reshape(n,width).cumsum(axis=1)
    result = np.empty(len(w))
    for start in range(0,len(w),128):
        b = w[start:start+128]
        total = b @ cumulative
        hits = b @ targets
        after = hits.cumsum(axis=1)
        before = after-hits
        left = total[:,:-1:2]
        right = total[:,1::2]
        p0 = np.divide(before,left,out=np.ones_like(before),where=left>0)
        p1 = np.divide(after,right,out=np.ones_like(after),where=right>0)
        pos = after[:,-1]
        area = ((p0+p1)*hits).sum(1) * .5
        valid = (pos>0)&(pos<total[:,-1])
        result[start:start+len(b)] = np.divide(area,pos,out=np.full_like(pos,np.nan),where=valid)
    return result


def kappa(y, g, z, w):
    k = z.shape[1]
    code = (g*k + y)*k + z.argmax(1)
    cm = (w @ np.bincount(code, minlength=w.shape[1]*k*k).reshape(-1,k*k)).reshape(-1,k,k)
    total = cm.sum((1,2))
    truth = cm.sum(2)
    chance = (cm.sum(1)*truth).sum(1)
    with np.errstate(invalid='ignore',divide='ignore'):
        out = (total*cm.trace(axis1=1,axis2=2)-chance)/(total**2-chance)
    out[truth.min(1)==0] = np.nan
    return out


def summarize(values, nboot, sparse=False):
    """Columns are paired patient draws followed by optional delete-one draws."""
    means = values.mean(axis=0)
    item = interval(means[:1+nboot])
    item.update(by_seed=values[:,0].tolist(), draws=nboot,
                descriptive=bool(sparse or item['valid'] < .95*nboot))
    if item['ci'] is not None:
        item['distances'] = [item['value']-item['ci'][0], item['ci'][1]-item['value']]
    remaining = means[1+nboot:]
    if len(remaining):
        finite = remaining[np.isfinite(remaining)]
        item['leave_one_out'] = dict(valid=len(finite), total=len(remaining),
            limits=[finite.min(),finite.max()] if len(finite) else None)
    return item


def compare(y, g, arms, reference):
    """Fixed fits, paired draws across seeds, no doubling of repeated patient rows."""
    n = int(g.max())+1
    k = int(y.max())+1
    binary = k == 2
    require(set(arms)=={'real','perm','off'}, 'arms')
    require(all(v.shape==(3,len(y),k) and np.isfinite(v).all() for v in arms.values()), 'three seeds')
    counts = np.bincount(g*k+y,minlength=k*n).reshape(n,k)
    sparse = ((counts>0).sum(0)<5).any()
    nb = 10000 if reference else 0
    nm = 2000 if binary and reference else nb
    boot = np.random.default_rng(20261232).multinomial(n, np.full(n,1/n),size=nb)
    jack = (1.-np.eye(n)) if binary and reference else np.empty((0,n))
    w = np.vstack([np.ones(n),boot,jack])
    wn = np.vstack([np.ones(n),boot[:nm],jack]) if binary else w
    losses, metric = {}, {}
    for a, seeds in arms.items():
        v, h = [], []
        for z in seeds:
            loss = -log_softmax(z.astype('f8'),axis=1)[np.arange(len(y)),y]*(1000/np.log(2))
            val, _ = grouped_loss(y,g,loss,w)
            v.append(val)
            h.append(pr_auc(y,g,softmax(z,axis=1)[:,1],wn) if binary else kappa(y,g,z,wn))
        losses[a] = np.stack(v)
        metric[a] = np.stack(h)
    report = dict(metric='pr_auc' if binary else 'cohen_kappa')
    for a in arms:
        report[a] = dict(loss_mbit=losses[a][:,0].mean(),native=metric[a][:,0].mean(),
                         loss_by_seed=losses[a][:,0],native_by_seed=metric[a][:,0])
    for control in ('perm','off'):
        score = losses[control]-losses['real']
        original = metric['real']-metric[control]
        report['vs_'+control] = dict(mbit=summarize(score,nb,sparse),native=summarize(original,nm,sparse))
    report['clears_both'] = all(report['vs_'+c]['native']['value'] >= .05 for c in ('perm','off'))
    return report
