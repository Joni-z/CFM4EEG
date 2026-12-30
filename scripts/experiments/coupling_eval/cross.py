"""Post hoc, matched validation-only transfer analysis for L14. Own and external tasks restricted to 3 classes."""
import sys
from analyze import (np, json, os, hashlib, HERE, B, MAIN, RECORDS, rep, Cluster, calibrate, sha, summary,
                     plain, div, kappa, recalls, conf, rho, loss)
from stats import COUNTER, NAMES
MAP={'iiic':[0,2,3], 'tuev':[5,2,1]}
ARMS=['off','real','perm']
ORDER=list(range(3,8))
BATCH={'first':[3,4,5],'repeat':[6,7],'all':ORDER}

def full(c):
    K={k:kappa(np.array(v)) for k,v in c.items()}
    R={k:recalls(np.array(v)) for k,v in c.items()}
    def batch(seeds):
        mean=lambda arr,a:np.mean([arr[f'{a}{s}'] for s in seeds],axis=0)
        return {a:dict(kappa=mean(K,a),recall=mean(R,a),delta_k=mean(K,'real')-mean(K,a),
                       delta_r=mean(R,'real')-mean(R,a)) for a in ARMS}
    return {b:batch(ss) for b,ss in BATCH.items()}

def compare(d,mode,*,interval_groups=None):
    data=dict(np.load(HERE/f'{d}-atlas.npz'))
    y,g=data['y'],data['g']
    # Keep the original calibration when changing only the resampling unit.
    side=rep.Split(y,g,'block' if d=='iiic' else 'patient').half
    if interval_groups is not None:
        assert d=='iiic' and interval_groups.shape==g.shape
        g=interval_groups
    U=Cluster(y,g,20261231+MAIN.index(d))
    z=[calibrate(data[a],y,side) for a in ['perm','real']]
    keep=MAP[d]
    code=np.full(6,-1)
    code[keep]=np.arange(3)
    idx=np.flatnonzero(code[y]>=0)
    Y,G=code[y[idx]],g[idx]
    digest=lambda v:hashlib.sha256(np.asarray(v,dtype='<i8').tobytes()).hexdigest()
    A=U.classes(loss(z[0],y)-loss(z[1],y))[:,keep]
    v=np.zeros(len(y))
    v[idx]=loss(z[0][idx][:,keep],Y)-loss(z[1][idx][:,keep],Y)
    A3=U.classes(v)[:,keep]
    transfer=dict(np.load(HERE/f'cross-{mode}.npz'))
    meta=json.loads(str(transfer['meta']))[d]
    assert digest(idx)==meta['index_hash'] and digest(Y)==meta['label_hash']
    assert np.allclose(A[0],U.simple(loss(z[0],y)-loss(z[1],y))[keep])
    local=dict(np.load(HERE/f'{d}-best.npz' if mode=='best' else B/'branch-check-l9'/f'{d}.npz'))
    if mode=='terminal':
        assert np.array_equal(local['y'],y) and np.array_equal(local['g'],data['g'])
    out=dict(labels=[NAMES[d][j] for j in keep],val_n=len(Y),counts=np.bincount(Y),
             groups=[int(len(np.unique(G[Y==j]))) for j in range(3)],atlas=summary(A),conditional=summary(A3),
             transfer=meta,all_target=full(meta['matrix']),batches={},validation_matrices={})
    if mode=='best':
        out['checkpoint']=json.loads(str(local['meta']))
    K,R={},{}
    for trained in ('within','cross'):
        K[trained],R[trained]={},{}
        mat=out['validation_matrices'][trained]={}
        for arm in ARMS:
            klist,rlist=[],[]
            for s in ORDER:
                key=f'{arm}{s}'
                vk=RECORDS[f'L9-{d}-{arm}-{s}']['curve']
                ref=max(vk) if mode=='best' else vk[-1]
                assert abs(kappa(conf(y,local[key].argmax(1),6))-ref)<1e-8
                p=local[key][idx][:,keep].argmax(1) if trained=='within' else transfer[f'{d}_{key}'].astype(int)
                assert p.shape==Y.shape
                cm=np.bincount(G*9+Y*3+p,minlength=U.n*9).reshape(U.n,9)
                sample=(U.W@cm).reshape(-1,3,3)
                mat[key]=sample[0].astype(int)
                klist.append(kappa(sample))
                rlist.append(recalls(sample))
            K[trained][arm]=np.stack(klist)
            R[trained][arm]=np.stack(rlist)
    for name,seeds in BATCH.items():
        sel=[ORDER.index(s) for s in seeds]
        def avg(T,where,arm):
            return T[where][arm][sel].mean(0)
        stage=out['batches'][name]=dict(seeds=seeds)
        for route in ('within','cross'):
            entries=stage[route]={}
            for arm in ARMS:
                k,r=avg(K,route,arm),avg(R,route,arm)
                entry=entries[arm]=dict(kappa=summary(k),recall=summary(r))
                if arm=='real': continue
                gain=avg(R,route,'real')-r
                entry.update(delta_k=summary(avg(K,route,'real')-k),delta_r=summary(gain),
                             lateral_minus_general=summary(gain[:,1]-gain[:,2]),
                             rho=summary(rho(A,gain)),rho_conditional=summary(rho(A3,gain)))
        change=stage['cross_minus_within']={}
        for arm in ARMS:
            def delta(T,a):
                return avg(T,'cross',a)-avg(T,'within',a)
            row=change[arm]=dict(kappa=summary(delta(K,arm)),recall=summary(delta(R,arm)))
            if arm=='real': continue
            def rank(route,score):
                return rho(score,avg(R,route,'real')-avg(R,route,arm))
            row.update(extra_k=summary(delta(K,'real')-delta(K,arm)),
                       extra_recall=summary(delta(R,'real')-delta(R,arm)),
                       rho=summary(rank('cross',A)-rank('within',A)),
                       rho_conditional=summary(rank('cross',A3)-rank('within',A3)))
    return out

if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('best','terminal')
    obj=dict(selection=mode,posthoc=True,job=os.environ['SLURM_JOB_ID'],
             hashes={p:sha(p) for p in ('cross.py','cross-plan.md','best.py','transfer.py','stats.py')},
             targets={d:compare(d,mode) for d in MAIN})
    obj['both_better']=all(t['batches']['all']['cross_minus_within'][b]['rho']['value']>0
                           for t in obj['targets'].values() for b in COUNTER)
    target=HERE/f"paired-{mode}-{obj['job']}.json"
    with target.open('x') as f:
        json.dump(plain(obj),f,allow_nan=False,indent=1)
    print(target,sha(target))
