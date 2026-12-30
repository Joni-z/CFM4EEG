"""Offline tests for the published, rounded aggregates. Python 3 + NumPy + SciPy."""
import json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr

folder = Path(__file__).resolve().parents[3] / 'experiments/audits/coupling-evaluation-20261231'
r = json.loads((folder / 'results.json').read_text())
assert r['seeds'] == [8, 9, 10, 11, 12] and r['nboot'] == 10000
assert not r['ranking_pass'] and not any(r['practical_pass'].values())
assert all(r['dataset_order_match'].values())
for k, d in r['datasets'].items():
    assert sum(d['counts']) == d['n'] and len(d['calibration']) == 10
    x = d['atlas']['perm']['by_class']
    assert abs(np.mean(x) - d['atlas']['perm']['balanced']['value']) < .011
    if k not in ('iiic', 'tuev'):
        continue
    assert len(d['pairs']['pairs']) == 15
    for arm, m in d['main'].items():
        ref = d['models']['L10'][arm]
        assert ref['seeds'] == r['seeds'] and m['kappa']['value'] == ref['mean_dk']
        assert abs(np.mean(ref['dk']) - ref['mean_dk']) < .000101
        assert abs(spearmanr(x, m['recall']['value']).statistic - m['class_order']['rho']['value']) < .000051
        np.testing.assert_allclose(np.subtract(m['fixed'], m['hurt']), m['recall']['value'], atol=.000101)
        assert m['oracle_kappa_gain'] >= m['kappa']['value']
    for mode in ['best', 'terminal']:
        t = r['cross'][mode][k]
        assert sum(t['counts']) == t['val_n']
        for batch, m in t['batches'].items():
            for arm in ['perm', 'off']:
                z = m[arm]
                delta = z['cross']['delta_k']['value'] - z['within']['delta_k']['value']
                assert abs(delta - z['cross_minus_within']['extra_k']['value']) < .000101
print('PASS: four cohorts, class ranks, paired deltas, gains and losses, transfer')
