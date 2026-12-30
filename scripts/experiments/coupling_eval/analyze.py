"""Torch CPU. Only aggregate outputs leave the cluster."""
from prepare import ROOT, HERE, B, A, DS, MAIN, read, ap, torch, os, np, json, hashlib
import cfc_atlas_report as rep
from stats import (N, COUNTER, NAMES, plain, div, rho, summary, loss, conf, kappa, recalls,
                   best_choice, ranks, Cluster, pair_stats, paired_family)
import sys
from scipy.special import log_softmax

RECORDS = read(HERE/'records.json')
SEEDS = list(range(8,13))
def sha(p): return ap.vf.sha(HERE/p)

def calibrate(z,y,side):
    result=np.empty(z.shape,dtype='f8')
    for use in (side,~side):
        coef=ap.calibrate(torch.tensor(z[~use],dtype=torch.float64),torch.tensor(y[~use]),z.shape[1])
        result[use]=ap.calibrated(torch.tensor(z[use],dtype=torch.float64),coef).numpy()
    assert np.isfinite(result).all()
    return result

def halves(U):
    seen=set()
    for j in range(1000):
        a=np.random.default_rng([20261221,j]).permutation(U.n)<U.n/2
        if not a[0]: a=~a
        if a.tobytes() in seen: continue
        if all((U.count[b].sum(0)>0).all() for b in [a,~a]):
            seen.add(a.tobytes())
            yield j,a[U.g]
            if len(seen)==10: return

def load_net(d,U):
    path=B/'branch-check-l10'/d/f'{d}.npz'
    raw=np.load(path)
    assert np.array_equal(raw['y'],U.y) and np.array_equal(raw['g'],U.g)
    result={}
    for a in ('off','real','perm'):
        result[a]=[]
        for s in SEEDS:
            z=raw[f'{a}{s}'].astype(float)
            assert np.isfinite(z).all()
            row=RECORDS[f'L10-{d}-{a}-{s}']
            assert np.array_equal(conf(U.y,z.argmax(1),6),row['confusion'])
            if a!='off':
                assert np.max(abs(z-raw[f'add_{a}{s}']-raw[f'off{s}']))<1e-4
            result[a].append(z)
    return result,ap.vf.sha(path)

def fixed_models(U,zs,side,weights,x):
    y=U.y
    pred={a:np.array([z.argmax(1) for z in zz]) for a,zz in zs.items()}
    ce={a:np.mean([loss(calibrate(z,y,side),y) for z in zz],0) for a,zz in zs.items()}
    ks={a:np.mean([U.score(p) for p in ps],0) for a,ps in pred.items()}
    equiv={a:np.mean([kappa(conf(y,p,U.k,weights)) for p in ps]) for a,ps in pred.items()}
    main,dk,dy={},{},{}
    for b in COUNTER:
        p,q=pred['real'],pred[b]
        fixed=((p==y)&(q!=y)).mean(0)
        hurt=((p!=y)&(q==y)).mean(0)
        dy[b]=U.classes(fixed-hurt)
        dk[b]=ks['real']-ks[b]
        dz=ce[b]-ce['real']
        gain=U.classes(dz)
        ub=[best_choice(y,u,v,6)-kappa(conf(y,v,6)) for u,v in zip(p,q)]
        assert min(ub)>-1e-10 and np.mean(ub)>=dk[b][0]-1e-10
        main[b]=dict(kappa=summary(dk[b]),recall=summary(dy[b]),balanced_accuracy=summary(dy[b].mean(1)),
                     class_order=ranks(x,dy[b],2),kappa_equal_waveform=equiv['real']-equiv[b],
                     recall_equal_waveform=U.simple(fixed-hurt,weights),changed=(p!=q).mean(),
                     changed_by_class=U.simple((p!=q).mean(0)),fixed=U.simple(fixed),hurt=U.simple(hurt),
                     fixed_share=fixed.mean(),hurt_share=hurt.mean(),oracle_kappa_gain=np.mean(ub),
                     oracle_per_seed=ub,oracle_recall_gain=U.simple(fixed),
                     balanced_model_mbit=summary(gain.mean(1)),natural_model_mbit=dz.mean(),
                     class_model_mbit=gain[0])
    return main,dk,dy

def small_probe(train_x,y,val_x,k):
    # Fit imputation and scale within the corresponding probe fit sample.
    mean=train_x.mean(0)
    sd=train_x.std(0)
    sd[sd<=1e-9*(1+abs(mean))]=1
    norm=lambda x:torch.tensor((x-mean)/sd,dtype=torch.float64)
    w,_=ap.fit(norm(train_x),torch.tensor(y),k,0.01)
    return ap.logits(w,norm(val_x)).numpy()

def diagnostic(d,U,raw,zs,side):
    y=U.y
    result={}
    losses={}
    train_y=raw['train_y']
    checkpoint=[]
    fits={m:{a:[] for a in ('off','real','perm')} for m in ('seen','held')}
    for s,z in zip(SEEDS,zs['off']):
        file=HERE/f'{d}-train-{s}.npz'
        saved=np.load(file)
        q=saved['z'].astype(float)
        assert q.shape==(len(train_y),U.k)
        checkpoint.append(dict(seed=s,sha=str(saved['checkpoint']),max_val_error=float(saved['max_val_error']),
                               job=str(saved['job'])))
        for name,zz,yy in [('train',q,train_y),('val',z,y)]:
            logp=log_softmax(zz,axis=1)
            true=logp[np.arange(len(yy)),yy]
            err=zz.argmax(1)!=yy
            losses.setdefault(name,[]).append(dict(error=err.mean(),nll=-true.mean(),
                   smooth_nll=-(.9*true+.1*logp.mean(1)).mean(),
                   by_class_error=[err[yy==j].mean() for j in range(U.k)]))
        for arm in ('off','real','perm'):
            def design(x,split):
                return x if arm=='off' else np.column_stack((x,raw[f'{split}_{arm}']))
            v=design(z,'val')
            fits['seen'][arm].append(small_probe(design(q,'train'),train_y,v,U.k))
            out=np.empty_like(z)
            for selected in (side,~side):
                out[selected]=small_probe(v[~selected],y[~selected],v[selected],U.k)
            fits['held'][arm].append(out)
    for mode,probes in fits.items():
        score={a:np.mean([U.score(v.argmax(1)) for v in zz],0) for a,zz in probes.items()}
        l={a:np.mean([loss(v,y) for v in zz],0) for a,zz in probes.items()}
        result[mode]=dict(kappa={a:s[0] for a,s in score.items()},
                          balanced_bits={a:U.simple(v).mean()/1000 for a,v in l.items()})
        for b in COUNTER:
            delta=l[b]-l['real']
            result[mode][b]=dict(mbit=summary(U.classes(delta).mean(1)),
                                 by_class=U.simple(delta),kappa=summary(score['real']-score[b]))
    p=np.full(U.k,.1/U.k)
    p[0]+=.9
    result.update(checkpoints=checkpoint,smoothed_lower=-(p*np.log(p)).sum(),
                  frozen_loss=losses,mean_loss={n:{key:np.mean([v[key] for v in rows],axis=0)
                              for key in rows[0]} for n,rows in losses.items()})
    return result

def analyze(d):
    print('begin',d,flush=True)
    raw=dict(np.load(HERE/f'{d}-atlas.npz'))
    y,g=raw['y'],raw['g']
    U=Cluster(y,g,20261231+DS.index(d))
    unit='block' if d=='iiic' else 'patient'
    sp=rep.Split(y,g,unit)
    sides=list(halves(U))
    side=sides[0][1]
    assert len(sides)==10 and (np.array_equal(sp.half,side) or np.array_equal(sp.half,~side))
    out=dict(labels=NAMES[d],n=len(y),unit=unit,groups=U.n,groups_by_class=U.per_class,
             counts=U.tot[0],max_share=U.share.max(0),effective_groups=1/(U.share**2).sum(0),
             metadata=json.loads(str(raw['meta'])))
    za={a:calibrate(raw[a],y,side) for a in ('M','real','perm','perm2')}
    diff={a:loss(za[a],y)-loss(za['real'],y) for a in ('perm','perm2','M')}
    x=U.classes(diff['perm'])
    out['atlas']={a:U.atlas(delta,sp) for a,delta in diff.items()}
    out['raw_atlas_kappa']={a:kappa(conf(y,raw[a].argmax(1),U.k)) for a in za}
    out['raw_atlas_recall']={a:recalls(conf(y,raw[a].argmax(1),U.k)) for a in za}
    out['perm2_order']=rho(x[0],U.simple(diff['perm2']))
    dk,dy={},{}
    if d in MAIN:
        first=raw['first']
        weights=1/np.bincount(first)[first]
        eq=U.simple(diff['perm'],weights)
        out['waveforms']=dict(unique=len(np.unique(first)),by_class=[len(np.unique(first[y==j])) for j in range(U.k)],
                        equal_mbit=eq.mean(),equal_by_class=eq,equal_natural=np.average(diff['perm'],weights=weights))
        net,out['net_sha']=load_net(d,U)
        if d=='tuev':
            from mixed import audit
            folder=ROOT/'CFM4EEG-structure-20261219/data/tuev'
            check=read(folder/'val_patient.json')
            assert check['manifest_sha256']==ap.vf.COHORTS[d][1]
            assert check['sha256']==ap.vf.sha(folder/'val_patient.npy')
            out['group_hash']=check['sha256']
            out['posthoc_drop_shared']=audit(raw,U,net,sp,calibrate)
        out['main'],dk,dy=fixed_models(U,net,side,weights,x)
        out['pairs']=pair_stats(U,za['real'],za['perm'],net,NAMES[d])
        out['models']={stage:paired_family(RECORDS,d,stage,x[0])
                       for stage in (('L7','L9','L10','L12') if d=='tuev' else ('L8','L9','L10'))}
        for b in COUNTER:
            assert np.allclose(out['models']['L10'][b]['mean_dr'],dy[b][0])
            assert np.isclose(out['models']['L10'][b]['mean_dk'],dk[b][0])
        rows=[RECORDS[f'L10-{d}-off-{s}'] for s in SEEDS]
        assert all(q['smoothing']==.1 for q in rows)
        out['training_log']={k:np.mean([v[k] for v in rows]) for k in ('train_loss','val_loss')}
        out['perm2_vs_model']={a:rho(U.simple(diff['perm2']),dy[a][0]) for a in COUNTER}
        print('models verified',d,flush=True)
        if all((HERE/f'{d}-train-{s}.npz').exists() for s in SEEDS):
            out['probe']=diagnostic(d,U,raw,net,side)
    calibrations=[]
    for j,h in sides:
        v=U.simple(loss(calibrate(raw['perm'],y,h),y)-loss(calibrate(raw['real'],y,h),y))
        calibrations.append(dict(draw=j,mbit=v.mean(),classes=v,rho={a:rho(v,dy[a][0]) for a in dy}))
    out['calibration']=calibrations
    out['calibration_range']=np.ptp([q['mbit'] for q in calibrations])
    print('done',d,'probe', 'probe' in out,flush=True)
    return out,x.mean(1),dk

def main():
    result=dict(seeds=SEEDS,nboot=N,job=os.getenv('SLURM_JOB_ID'),hashes={p:sha(p) for p in
                ('prepare.py','analyze.py','mixed.py','stats.py','plan.md','records.json')},datasets={})
    x,dk={},{}
    for d in DS:
        result['datasets'][d],x[d],dk[d]=analyze(d)
    assert all("probe" in result["datasets"][d] for d in MAIN)
    a,b=MAIN
    result['tuev_minus_iiic']=dict(mbit=summary(x[a]-x[b]),**{c:summary(dk[a][c]-dk[b][c]) for c in COUNTER})
    ranks_by_d={d:result['datasets'][d]['main']['perm']['class_order'] for d in MAIN}
    raw_p=[ranks_by_d[d]['exact_descriptive_p'] for d in MAIN]
    if None not in raw_p:
        for i,d in enumerate(MAIN):
            ranks_by_d[d]['holm_descriptive_p']=min(1.,max(2*min(raw_p),raw_p[i]))
    result['ranking_pass']=all(ranks_by_d[d]['rho']['ci'][0]>0 and all(
          result['datasets'][d]['main'][c]['class_order']['high_low']['value']>0 for c in COUNTER) for d in MAIN)
    result['practical_pass']={d:all(dk[d][c][0]>=.05 for c in COUNTER) for d in MAIN}
    result['dataset_order_match']={c:(x[a][0]-x[b][0])*(dk[a][c][0]-dk[b][c][0])>0 for c in COUNTER}
    target=HERE/('aggregate-'+str(os.environ['SLURM_JOB_ID'])+'.json')
    txt=json.dumps(plain(result),ensure_ascii=False,allow_nan=False,indent=1)
    with target.open('x') as f:
        f.write(txt+'\n')
    print(target,sha(target))

if __name__=='__main__':
    main()
