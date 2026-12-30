"""Pair both private aggregates by metric and publish rounded estimates only."""
import json
from pathlib import Path
import sys

import numpy as np


def join(block, patient):
    assert set(block) == set(patient)
    if 'ci' in block:
        np.testing.assert_allclose(block['value'], patient['value'], atol=1e-10, rtol=1e-10)
        row = dict(value=block['value'], blocks=block['ci'], patients=patient['ci'])
        if 'valid' in block:
            row['valid'] = [block['valid'], patient['valid']]
        return row
    return {k: join(v, patient[k]) if isinstance(v, dict) else [v, patient[k]]
            for k, v in block.items()}


def rounded(t):
    if isinstance(t, dict):
        return {k: rounded(v) for k, v in t.items()}
    if isinstance(t, list):
        return [rounded(v) for v in t]
    if isinstance(t, float):
        return round(t, 4)
    return t


def generate(root):
    def read(filename):
        return json.loads((root / filename).read_text())
    joined = join(read('intervals-block.json'), read('intervals-patient.json'))
    assert joined['groups'] == [43, 545]
    old = read('probe--1.json')
    assert old['overlap'] == 267
    for a in ['perm', 'off']:
        ref = joined['probe']['held'][a]['kappa']
        for k, metric in [('original', 'blocks'), ('patient', 'patients')]:
            np.testing.assert_allclose(old[k][a]['ci'], ref[metric], atol=1e-10)
            np.testing.assert_allclose(old[k][a]['value'], ref['value'], atol=1e-10)
    trials = [read(f'probe-{i}.json') for i in range(10)]
    for i, v in enumerate(trials):
        assert v['draw'] == i and v['overlap'] == 0 and v['patients'] == [273, 272]
        assert np.array_equal(np.sum(v['counts'], axis=0), [2901, 3092, 2240, 2402, 2407, 2736])
        for arm in ['perm', 'off']:
            p = v['patient']
            assert p[arm]['valid'] == 10000
            assert abs(p['kappa']['real'] - p['kappa'][arm] - p[arm]['value']) < 1e-10
    return rounded(dict(labels=['Other', 'SZ', 'LPD', 'GPD', 'LRDA', 'GRDA'],
                        fixed=joined, old_half=old, patient_halves=trials))


if __name__ == '__main__':
    print(json.dumps(generate(Path(sys.argv[1])), ensure_ascii=False, allow_nan=False, indent=1))
