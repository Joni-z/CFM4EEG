"""Check every approved ranking and threshold independently from exported means."""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

def verify(a, include_strict=True):
    order = ['tuev','iiic','isruc','tusz']
    assert a['order']==order and set(a['data'])==set(order)
    for ctrl in ('perm','off'):
        values=np.empty((10,4,3))
        c=a['ranked'][ctrl]
        for i,d in enumerate(order):
            raw=a['data'][d]
            delta=raw['posthoc_components']['controls'][ctrl]
            assert raw['units']==[58,545,10,53][i] and raw['unique']==[10,10,2,10][i]
            assert len(raw['selection'])==3 and all(s['original']==s['replay'] for s in raw['selection'])
            assert all(s['n_select']==(20000 if d=='tusz' else raw['rows']) for s in raw['selection'])
            assert len(raw['draws'])==10 and all(t['valid']==(8490 if d=='tuev' else 10000)
                  for t in [raw['draws'][0]['vs_'+ctrl]['mbit']])
            for j,t in enumerate(raw['draws']):
                values[j,i]=np.subtract(t[ctrl]['loss_by_seed'],t['real']['loss_by_seed'])
                native=np.mean(np.subtract(t['real']['native_by_seed'],t[ctrl]['native_by_seed']))
                assert abs(t['vs_'+ctrl]['native']['value']-native)<1e-10
                assert abs(t['vs_'+ctrl]['mbit']['value']-values[j,i].mean())<1e-8
                assert t['clears_both']==all(t['real']['native']-t[k]['native']>=.05 for k in ('perm','off'))
            assert abs(np.mean(delta['class_delta'])-values[0,i].mean())<1e-8
            assert not raw['draws'][0]['clears_both']
        def count(y):
            return sum(np.sum(y[i]>y[i+1:]) for i in range(len(y)-1))
        v=values.mean(2)
        assert count(v[0])==5==c['first']['correct'] and c['first']['status']=='miss'
        assert count(v[0,1:])==2==c['no_tuev']['correct']
        assert count(v[0,[0,1,3,2]])==6==c['provisional']['correct']
        assert count(v[0,[1,3,2,0]])==3==c['prior']['correct']
        assert [count(vv) for vv in v[1:]]==[t['correct'] for t in c['sensitivity']]
        assert [count(vv) for vv in values[0].T]==[t['correct'] for t in c['by_seed']]
        assert np.all(v[:,2]<v[:,3]) and c['same_in_ten']['isruc-tusz']==0
        if ctrl=='perm':
            assert (v[:,0]>0).sum()==2
            assert min(t['correct'] for t in c['sensitivity'])==1 and max(t['correct'] for t in c['sensitivity'])==3
            np.testing.assert_allclose(v[0],[228.2,10.8,-35.9,-9.0],atol=.05)
            np.testing.assert_allclose(values[0,0],[-277.3,56.7,905.2],atol=.05)
            def contributions(d):
                return a['data'][d]['posthoc_components']['controls']['perm']['contribution']
            t=contributions('tuev')
            np.testing.assert_allclose([t[1],sum(t)-t[1],*contributions('isruc')[::4],*contributions('tusz'),
                                       contributions('iiic')[1],contributions('iiic')[4]],
                                      [486.5,-258.3,-13.0,-28.9,3.9,-12.9,11.3,-12.1],atol=.05)
        if include_strict:
            s=a['strict']
            for d in order[:2]:
                assert abs(np.subtract(s[d]['losses'][ctrl],s[d]['losses']['real']).mean()-s[d]['vs_'+ctrl]['value'])<1e-8
            assert s['comparison'][ctrl]['correct']==int(s['tuev']['vs_'+ctrl]['value']>s['iiic']['vs_'+ctrl]['value'])
    for arm,expected in [('perm',.0492),('off',.0471)]:
        t=a['data']['tusz']['draws'][0]['vs_'+arm]['native']
        assert t['valid']==2000 and abs(t['ci'][1]-expected)<.00005 and t['leave_one_out']['valid']==53
    print('PASS validation replays, 40 readouts, both primary and alternate rankings, original metrics, class sums, PR sensitivity, strict='+str(include_strict))

if __name__=='__main__':
    verify(json.loads(Path(sys.argv[1]).read_text()))
