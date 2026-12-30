"""Verify reported estimates against run curves, controls and independent formulas."""
import json,hashlib,os
from pathlib import Path
from itertools import permutations
import numpy as np
from scipy.stats import spearmanr
from stats import NAMES, paired_family, kappa, recalls

here=Path(__file__).resolve().parent
root=Path(os.environ['REPO'])
source=root/'experiments/audits/coupling-method-20261222'
def same(a,b):
    np.testing.assert_allclose(a,b,rtol=1e-7,atol=1e-9)
def read(p):
    return json.loads(p.read_text())

def verify(r):
    rec=read(here/'records.json')
    assert len(rec)==91 and sum(len(v['curve']) for v in rec.values())==800
    assert r['nboot']==10000 and r['seeds']==list(range(8,13))
    assert set(r['datasets'])==set(NAMES)
    for f,h in r['hashes'].items():
        assert hashlib.sha256((here/f).read_bytes()).hexdigest()==h,f
    ref=read(source/'separate-check.json')['datasets']
    for d,ds in r['datasets'].items():
        assert ds['labels']==NAMES[d]
        n=np.array(ds['counts'])
        assert sum(n)==ds['n']
        assert len(ds['calibration'])==10
        for a in ('perm','perm2','M'):
            q=ds['atlas'][a]
            x=np.array(q['by_class'])
            same(x.mean(),q['balanced']['value'])
            same(x.mean(),q['bootstrap']['value'])
            same(np.average(x,weights=n),q['natural'])
        x=np.array(ds['atlas']['perm']['by_class'])
        same(ds['calibration'][0]['classes'],x)
        same(ds['perm2_order'],spearmanr(x,ds['atlas']['perm2']['by_class']).statistic)
        if d not in ('iiic','tuev'): continue
        assert len(ds['probe']['checkpoints'])==len(r['seeds'])
        assert len(ds['pairs']['pairs'])==15
        same(n,ref[d]['class_windows'])
        same(ds['groups_by_class'],ref[d]['groups_with_class'])
        for arm in ('off','real','perm'):
            for s in r['seeds']:
                q=rec[f'L10-{d}-{arm}-{s}']
                same(q['kappa'],ref[d]['runs'][f'{arm}-seed{s}']['kappa'])
                same(np.sum(q['confusion'],axis=1),n)
        for stage,comp in ds['models'].items():
            derived=paired_family(rec,d,stage,x)
            for b,z in comp.items():
                for key,val in z.items():
                    same(val,derived[b][key])
        official=read(source/f'separate-{d}.json')
        for b,m in ds['main'].items():
            c=ds['models']['L10'][b]
            same(c['dk'],official['rule']['real-'+b]['per_seed'])
            same(m['kappa']['value'],np.mean(c['dk']))
            same(m['recall']['value'],c['mean_dr'])
            same(m['balanced_accuracy']['value'],np.mean(c['mean_dr']))
            same(np.array(m['fixed'])-m['hurt'],c['mean_dr'])
            same(m['fixed'],m['oracle_recall_gain'])
            same(m['fixed_share'],np.average(m['fixed'],weights=n))
            same(m['changed'],np.average(m['changed_by_class'],weights=n))
            assert m['changed']>=m['fixed_share']+m['hurt_share']-1e-8
            assert np.all(np.array(m['oracle_per_seed'])>=np.maximum(0,c['dk'])-1e-8)
            same(m['oracle_kappa_gain'],np.mean(m['oracle_per_seed']))
            same(m['class_order']['rho']['value'],spearmanr(x,c['mean_dr']).statistic)
            xy=[[z['mbit']['value'],z[b]['value']] for z in ds['pairs']['pairs'].values()]
            same(ds['pairs']['rho'][b]['value'],spearmanr(*zip(*xy)).statistic)
            assert m['kappa']['valid']==10000
            assert m['class_order']['rho']['valid']<=10000
        for key in ('held','seen'):
            a=ds['probe'][key]
            for b in ('perm','off'):
                same(a[b]['kappa']['value'],a['kappa']['real']-a['kappa'][b])
                same(a[b]['mbit']['value'],1000*(a['balanced_bits'][b]-a['balanced_bits']['real']))
        if d=='tuev':
            dropped=ds['posthoc_drop_shared']
            same(dropped['excluded'],sum(dropped['by_class']))
            same(n,np.array(dropped['remaining'])+dropped['by_class'])
    for b in ('off','perm'):
        t,i=[r['datasets'][d] for d in ('tuev','iiic')]
        same(t['main'][b]['kappa']['value']-i['main'][b]['kappa']['value'],r['tuev_minus_iiic'][b]['value'])
    print('PASS: frozen records, hash bindings, class and pair ranks, counts, means, bounds, paired probes')
if __name__=='__main__':
    aggregate=read(here/'results.json')
    verify(aggregate)
    from combine import check_cross
    for mode in ['best','terminal']:
        check_cross(aggregate['cross'][mode],aggregate)
    for filename,digest in aggregate['aggregate_sha256'].items():
        assert hashlib.sha256((here/filename).read_bytes()).hexdigest()==digest
