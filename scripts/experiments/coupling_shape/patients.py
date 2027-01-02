import sys,os
D='/data2/zz5070/CFM4EEG-rebuild-20261021/shape-20270101'
os.chdir(D); sys.path.insert(0,D); sys.dont_write_bytecode=True
import numpy as np, score
from prepare import reopen
ARMS=list(score.ARMS); rng=np.random.default_rng(0)
def boot(v,w):
    n=len(v); idx=rng.integers(0,n,(4000,n))
    return np.percentile((v[idx]*w[idx]).sum(1)/w[idx].sum(1),[2.5,97.5])
for d in ('iiic','tuev'):
    _,y,g,folds,_=reopen(d)
    pred,loss,diag=score.load_scores(d,y,folds)
    print('=====',d,len(y),'labels',score.TARGETS[d],score.CLASSES[d])
    for q in diag: print('  scale',q['calibration_scale_range'])
    names=score.CLASSES[d]
    for c in range(6):
        m=y==c; pats=np.unique(g[m]); w=np.array([(g[m]==p).sum() for p in pats],float)
        for base in ('M','W'):
            for j,lab in ((0,'cal'),(1,'raw')):
                diff=loss[ARMS.index(base+'/both_perm'),j]-loss[ARMS.index(base+'/both'),j]
                v=np.array([diff[m&(g==p)].mean() for p in pats])
                tot=(v*w).sum()/w.sum(); lo,hi=boot(v,w); elo,ehi=boot(v,np.ones_like(w))
                contrib=v*w/w.sum(); o=np.argsort(contrib)
                keep=np.ones(len(v),bool); keep[np.argsort(-w)[:3]]=False
                print(f"{names[c]!s:6} {base} {lab} n={m.sum()} pat={len(pats)} win {tot:+.1f} [{lo:+.1f},{hi:+.1f}] | pat-eq {v.mean():+.1f} [{elo:+.1f},{ehi:+.1f}] med {np.median(v):+.1f} pos {np.mean(v>0):.2f} | worst3 {np.round(contrib[o[:3]],1)} best3 {np.round(contrib[o[-3:]],1)} | drop3big {(v*w)[keep].sum()/w[keep].sum():+.1f} topw {np.sort(w)[::-1][:3]/w.sum()}")
