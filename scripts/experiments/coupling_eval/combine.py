"""Combine three immutable private-job aggregates locally after independent checks."""
from pathlib import Path
import json,sys
from verify import read,root,here,same,verify
import hashlib,numpy as np
from scipy.stats import spearmanr

X=root/'experiments/audits/cross-dataset-20261231'
def metric(c):
    c=np.array(c,float)
    expected=(c.sum(0)/c.sum())@(c.sum(1)/c.sum())
    return (c.trace()/c.sum()-expected)/(1-expected),c.diagonal()/c.sum(1)

def check_cross(c,r=None):
    docs=[read(X/k) for k in ('results.json','repeat-seeds-6-7.json')]
    for k,v in c['hashes'].items():
        assert hashlib.sha256((here/k).read_bytes()).hexdigest()==v,k
    terminal_doc=read(X/'last-epoch-five-seeds.json')
    by_target=[]
    for d,q in c['targets'].items():
        source='iiic' if d=='tuev' else 'tuev'
        code=source+'->'+d
        j=[5,2,1] if d=='tuev' else [0,2,3]
        if r is not None:
            ds=r['datasets'][d]
            same(np.array(ds['atlas']['perm']['by_class'])[j],q['atlas']['value'])
            same(np.array(ds['counts'])[j],q['counts'])
        for key,cm in q['transfer']['matrix'].items():
            k,rec=metric(cm)
            published=docs[int(int(key[-1])>=6)] if c['selection']=='best' else terminal_doc
            ref=published[code]['runs'][key]
            assert abs(k-ref['kappa'])<0.0000501,key
            assert max(abs(rec-ref['recall']))<0.0005001,key
        for batch,m in q['batches'].items():
            for w in ('within','cross','all_target'):
                val=w!='all_target'
                matrices=q['validation_matrices'][w] if val else q['transfer']['matrix']
                source_metrics=m[w] if val else q['all_target'][batch]
                def stats(arm):
                    ks,rs=zip(*(metric(matrices[arm+str(seed)]) for seed in m['seeds']))
                    return np.mean(ks),np.mean(rs,axis=0)
                k0,r0=stats('real')
                for b in ('off','perm'):
                    k1,r1=stats(b)
                    z=source_metrics[b]
                    if val:
                        same(z['delta_r']['value'],r0-r1)
                        same(z['delta_k']['value'],k0-k1)
                        same(z['rho']['value'],spearmanr(q['atlas']['value'],r0-r1).statistic)
                        same(z['rho_conditional']['value'],spearmanr(q['conditional']['value'],r0-r1).statistic)
                        same(z['lateral_minus_general']['value'],(r0-r1)[1]-(r0-r1)[2])
                    else:
                        same(z['delta_r'],r0-r1)
                        same(z['delta_k'],k0-k1)
            for b in ('off','perm'):
                assert 0<m['cross'][b]['delta_k']['valid']<=10000
                for a,k in [('rho','rho'),('delta_k','extra_k'),('delta_r','extra_recall')]:
                    same(np.subtract(m['cross'][b][a]['value'],m['within'][b][a]['value']),
                         m['cross_minus_within'][b][k]['value'])
        if c['selection']=='best':
            by_target.append(sum(ck['epoch']<3 for ck in q['checkpoint'].values()))
    if by_target:
        assert sum(by_target)==17
    print('verified',c['selection'],'within/cross, both targets and seed batches')

def main(paths):
    r,peak,last=[read(Path(p)) for p in paths]
    verify(r)
    assert peak['selection']=='best' and last['selection']=='terminal'
    r['cross']={}
    for c in (peak,last):
        check_cross(c,r)
        r['cross'][c['selection']]=c
    for d in ('iiic','tuev'):
        for key in ('label_hash','index_hash'):
            assert peak['targets'][d]['transfer'][key]==last['targets'][d]['transfer'][key]
    r['aggregate_sha256']={Path(p).name:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
    with (here/'results.json').open('x') as f:
        json.dump(r,f,allow_nan=False,ensure_ascii=False,indent=1)
        f.write('\n')
if __name__=='__main__':
    main(sys.argv[1:])
