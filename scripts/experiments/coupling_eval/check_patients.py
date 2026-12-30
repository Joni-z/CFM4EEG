"""Offline checks: archived bounds, new intervals, decisions and disjoint-readout totals."""
from pathlib import Path
import json
import numpy as np


def count(t):
    if not isinstance(t, dict):
        return 0
    if 'value' in t:
        for k in ['blocks', 'patients']:
            a, b = np.asarray(t[k])
            assert np.all(np.isfinite([a, b])) and np.all(a <= b)
        return 1
    return sum(count(v) for v in t.values())


def check(audit):
    result = json.loads((audit / 'patients.json').read_text())
    old = json.loads((audit / 'results.json').read_text())['datasets']['iiic']
    branch = json.loads((audit.parent / 'coupling-method-20261222/separate-check.json').read_text())
    paired = result['fixed']
    assert paired['groups'] == [43, 545] and count(paired) == 365
    assert len(paired['pairs']['pairs']) == 15
    for k, v in branch['datasets']['iiic']['group_bootstrap_95'].items():
        np.testing.assert_allclose(paired['branch'][k]['blocks'], v, atol=.000051)
    for a in ('perm', 'off'):
        for k in ('recall', 'kappa'):
            ref = old['main'][a][k]
            item = paired['main'][a][k]
            assert item['blocks'] == ref['ci'] and item['value'] == ref['value']
        rho = paired['main'][a]['class_order']['rho']
        assert rho['blocks'] == old['main'][a]['class_order']['rho']['ci']
    assert paired['main']['perm']['class_order']['rho']['patients'][0] < 0
    assert paired['pairs']['rho']['perm']['patients'][0] > 0
    assert result['old_half']['overlap'] == 267
    trials = result['patient_halves']
    assert len(trials) == 10
    for j, t in enumerate(trials):
        assert t['draw'] == j and t['patients'] == [273, 272] and t['overlap'] == 0
        assert np.array_equal(np.sum(t['counts'], axis=0), old['counts'])
        p = t['patient']
        for a in ['off', 'perm']:
            assert abs(p['kappa']['real'] - p['kappa'][a] - p[a]['value']) < .000101
            assert p[a]['valid'] == 10000
        assert 0 < p['perm']['ci'][0] < p['perm']['ci'][1] < .05
    assert trials[0]['patient']['perm']['value'] == .0273
    print('PASS: 365 interval entries, archived L10/L15 bounds, 10 disjoint patient splits')


if __name__ == '__main__':
    check(Path(__file__).resolve().parents[3] / 'experiments/audits/coupling-evaluation-20261231')
