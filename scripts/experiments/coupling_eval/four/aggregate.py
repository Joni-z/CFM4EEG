"""Release only pooled metrics, paired gains and provenance. Never rank a partial set."""
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from patients import K, PLAN, VAL, save, sha, require


PRED = '0e2bbcf391302007a294e64124238bb33c32320a8ce1166c67ee9bf301fbf7bc'
CTRLS = ('perm','off')
CODE = Path(__file__).parent


def check_pairs(order, values):
    pairs = {}
    for i,j in combinations(order,2):
        gap = float(values[i]-values[j])
        require(np.isfinite(gap),'nonfinite rank input')
        pairs[i+'-'+j]=gap
    return dict(differences=pairs, correct=sum(v>0 for v in pairs.values()),
                inversions=sum(v<0 for v in pairs.values()), ties=sum(v==0 for v in pairs.values()),
                status='miss' if min(pairs.values())<0 else ('match' if min(pairs.values())>0 else 'tie'))


def release_data(root, d):
    def read(path):
        return json.loads(path.read_text())
    splitfile = root/'confirmed'/f'{d}-splits.json'
    directory = root/'final'/d
    base = directory/f'{d}-base.json'
    s = read(splitfile)
    b = read(base)
    audit = read(directory/f'{d}-audit.json')
    require(b['plan']==s['plan']==PLAN and b['prediction']==PRED and b['splits']==s['sha256']
            and b['dataset']==s['dataset']==audit['dataset']==d, 'input provenance')
    require(b['code']==sha(CODE/'replay.py') and audit['code']==sha(CODE/'audit.py')
            and audit['unique']==s['unique'] and audit['first_points']==18 and
            audit['resamples_checked']==24 and audit['draws']==10, 'audit')
    require([t['seed'] for t in b['seeds']]==[0,1,2] and s['support']['n']==VAL[d], 'model grouping')
    require(all(t['n_select']==(20000 if d=='tusz' else VAL[d])
                and abs(t['original']-t['replay']) < .003 for t in b['seeds']), 'validation replay')
    scores, jobs = [], []
    for j in range(10):
        path = directory/f'{d}-report-{j}.json'
        raw = read(path)
        require(sha(path)==audit['receipts'][j] and raw['hashes']['base']==sha(base)
                and raw['hashes']['splits']==sha(splitfile) and raw['code']==sha(CODE/'crossfit.py')
                and raw['metrics']==sha(CODE/'metrics.py') and raw['draw']==j and raw['dataset']==d, 'report provenance')
        values = raw['scores']
        require(values['metric']==('pr_auc' if d=='tusz' else 'cohen_kappa'), 'native metric')
        for arm in ('off','real','perm'):
            row = values[arm]
            for key, seeds in [('loss_mbit','loss_by_seed'),('native','native_by_seed')]:
                require(len(row[seeds])==3 and abs(row[key]-np.mean(row[seeds]))<1e-10,'three seed mean')
        for a in CTRLS:
            v = values['vs_'+a]
            for metric, key, signed in [('mbit','loss_by_seed',-1),('native','native_by_seed',1)]:
                values3 = signed*(np.array(values['real'][key])-values[a][key])
                np.testing.assert_allclose(values3,v[metric]['by_seed'],atol=1e-9,rtol=0)
                require(abs(values3.mean()-v[metric]['value'])<1e-9,'paired mean')
                expected = 0 if j else (2000 if metric=='native' and d=='tusz' else 10000)
                require(v[metric]['draws']==expected and v[metric]['valid']<=expected,'bootstrap')
                if d=='tusz' and not j:
                    require(v[metric]['leave_one_out']['total']==53,'delete-one sensitivity')
        require(values['clears_both']==all(values['vs_'+a]['native']['value']>=.05 for a in CTRLS), 'gate')
        scores.append(values)
        jobs.append(raw['job'])
    components=read(root/'confirmed'/f'{d}-components.json')
    require(components['report']==audit['receipts'][0] and components['code']==sha(CODE/'decompose.py')
            and components['counts']==s['support']['windows'], 'class contributions')
    for a in CTRLS:
        diag=components['controls'][a]
        np.testing.assert_allclose(np.asarray(diag['class_delta']) / K[d], diag['contribution'])
        require(abs(sum(diag['contribution'])-scores[0]['vs_'+a]['mbit']['value'])<1e-9, 'class sum')
    n=s['support']
    return dict(posthoc_components=components, rows=n['n'], units=n['units'], patients_per_class=n['patients'], windows_per_class=n['windows'],
                zero_rows=s['zero'], unique=s['unique'], assignments=[{k:v for k,v in t.items()
                  if k in ('draw','duplicate_of','shared_waveforms','shared_rows','shared_zero','patients','patients_by_class')}
                  for t in s['assignments']], selection=b['seeds'], hardware=b['hardware'],
                jobs=dict(frozen=b['job'],fit=jobs,audit=audit['job']), draws=scores)


def rank(data, order, ctrl):
    def points(j,i=None):
        a = {d: obj['draws'][j]['vs_'+ctrl]['mbit'] for d,obj in data.items()}
        return {d: r['value'] if i is None else r['by_seed'][i] for d,r in a.items()}
    ref = points(0)
    direction_count={i+'-'+j:sum(points(t)[i]>points(t)[j] for t in range(10))
                     for i,j in combinations(order,2)}
    return dict(first=check_pairs(order,ref), same_in_ten=direction_count,
                no_tuev=check_pairs([d for d in order if d!='tuev'],ref),
                by_seed=[check_pairs(order,points(0,i)) for i in range(3)],
                sensitivity=[check_pairs(order,points(j)) for j in range(1,10)],
                provisional=check_pairs(['tuev','iiic','tusz','isruc'],ref),
                prior=check_pairs(['iiic','tusz','isruc','tuev'],ref))


def strict_summary(root,prediction):
    out={}
    for d in ('tuev','iiic'):
        record=json.loads((root/'final'/f'{d}-strict.json').read_text())
        ref=prediction['data'][d]
        require(record['dataset']==d and record['units']==ref['patients'] and record['rows']==ref['rows']
                and record['folds']==ref['hashes']['folds'],'strict cohort')
        for a in CTRLS:
            values = np.subtract(record['losses'][a], record['losses']['real'])
            np.testing.assert_allclose(record['vs_'+a]['by_seed'],values)
            require(abs(record['vs_'+a]['value'] - values.mean()) < 1e-9, 'strict mean')
        out[d]=record
    out['comparison']={a:check_pairs(['tuev','iiic'],{d:out[d]['vs_'+a]['value'] for d in out})
                       for a in CTRLS}
    return out


def build(root, strict=True):
    require(sha(root/'plan-3.md') == PLAN and sha(root/'prediction-3.json') == PRED, 'frozen forecast')
    prediction=json.loads((root/'prediction-3.json').read_text())
    order=prediction['order']
    require(set(order)==set(K) and order==sorted(order,key=lambda d:-prediction['data'][d]['x_mbit']['value']),
            'wrong forecast')
    data = {d:release_data(root,d) for d in order}
    ranked = {a:rank(data,order,a) for a in CTRLS}
    low = {d:dict(clears=data[d]['draws'][0]['clears_both'],
           upper_below=[a for a in CTRLS if data[d]['draws'][0]['vs_'+a]['native']['ci'][1]<.05])
           for d in ('tusz','isruc')}
    return dict(plan=PLAN,prediction=PRED, order=order, data=data, ranked=ranked, low=low,
                strict=strict_summary(root,prediction) if strict else None)


if __name__ == '__main__':
    save('four-cohort.json',build(Path.cwd()))
