"""Numerical and I/O tests. No training or validation data required."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.stats import spearmanr
from scipy.special import log_softmax

from common import gain, linear, linked, save, sha, split_rows, standardize, FOLD_SHA, CUT_SHA
from endpoint import check_fit, load_scores, practical, render, verify_independent
from ranking import (LABEL_PERMS, PAIR_PERMS, PAIRS, chance, evaluate, unit_permutations,
                     weighted_rho, decide)


def generate(f):
    rng = np.random.default_rng(82)
    return {k: rng.normal(size=(3, len(f['y']), 6)).astype('f4') for k in ('real', 'perm', 'off')}


def fixture(folder, d, f, net):
    """Mirror only fields persisted by the heldout worker, independently of the reader."""
    pos = np.arange(len(f['y']))
    details, rows = [], []
    wave = f.get('wave', f['component'])
    for i in range(4):
        for j in [None, 0, 1, 2, 3]:
            same = f['outer'] == i
            query = same if j is None else same & (f['inner'] == j)
            train = ~same if j is None else same & ~query
            drop = np.isin(wave[train], wave[query]).sum()
            node = dict(outer=i, inner=j, removed=drop, held=query.sum(), fit=train.sum()-drop)
            if j is None:
                node['fold'] = i
                rows.append(node)
            else:
                details.append(node)
    report = {'score': [], 'fit': [], 'split': dict(sha256=FOLD_SHA[d])}
    if d == 'iiic':
        report['split']['removed_sha256'] = CUT_SHA[d]
    for seed in range(3):
        p = folder / f'oof-seed{seed}.npz'
        np.savez(p, y=f['y'], outer=f['outer'], inner=f['inner'], logits=net['off'][seed],
                 fold_sha256=FOLD_SHA[d], seed=seed, seen=np.full((1, 6), np.nan))
        np.savez(folder / f'pred-seed{seed}.npz', strict_real=net['real'][seed],
                 strict_perm=net['perm'][seed], oof_real=np.full((1, 6), np.nan))
        report['score'].append(dict(dataset=d, seed=seed, folds=rows,
                                    fold_sha256=FOLD_SHA[d], oof_sha256=sha(p)))
        report['fit'].append(dict(name=d, seed=seed, fits=dict(strict_real=details, strict_perm=details)))
    save(folder / 'source.json', report)


def tiny():
    rng = np.random.default_rng(30)
    u = np.repeat(np.arange(48), 12)
    y = np.tile(np.arange(6), len(u) // 6)
    f = dict(y=y, unit=u, outer=u//12, component=u, inner=u%4)
    a = {k: rng.normal(size=(len(y), 6)) for k in ['real','perm']}
    return f, a, generate(f)


class Tests(unittest.TestCase):
    def test_no_leakage(self):
        x = np.array([[0., 0, np.nan], [1, np.nan, np.nan], [3, 6, np.nan], [100, 50, 1]])
        base = standardize(x, np.arange(3))
        x[3] = 1e6
        np.testing.assert_array_equal(base[:3], standardize(x,np.arange(3))[:3])
        np.testing.assert_allclose(base[:3].mean(0), 0, atol=1e-14)
        np.testing.assert_allclose(base[:3,1], np.array([-1,-1,2])/np.sqrt(2))
        self.assertEqual(base[0,2], 0)
        g=linked([0,1,1,2,3],[2,2,3,3,4])
        self.assertEqual(len(np.unique(g)),2)
        train, hold, cut=split_rows(dict(outer=np.array([0,0,1,1]), component=np.arange(4),
                                          wave=np.array([0,1,0,3])), 0)
        np.testing.assert_array_equal([len(train),len(hold),len(cut)],[1,2,1])

    def test_gradients(self):
        rng = np.random.default_rng(2)
        x = rng.normal(size=(87, 7))
        y = np.r_[np.arange(6), rng.integers(6, size=81)]
        for z in [None, rng.normal(size=(len(y), 6))]:
            w, _ = linear(x, y, z)
            v = x @ w[:7] + (z if z is not None else w[-1])
            diff = np.exp(log_softmax(v, axis=1))-np.eye(6)[y]
            if z is None:
                weights = 1/(np.bincount(y)[y]*6)
                self.assertLess(abs(diff.T@weights).max(), 1.01e-5)
                ridge = 1/(.001*len(y))
            else:
                weights, ridge = np.full(len(y), 1/len(y)), .002
            residual = (x.T*weights)@diff + ridge*w[:7]
            self.assertLess(abs(residual).max(), 1.01e-5)

    def test_duplicated_midrank(self):
        rng = np.random.default_rng(5)
        x, y = rng.integers(4, size=(2, 45))
        w = rng.multinomial(45, np.full(45,1/45), size=80)
        direct = [spearmanr(np.repeat(x,row),np.repeat(y,row)).statistic for row in w]
        np.testing.assert_allclose(weighted_rho(x,y,w),direct,atol=1e-12)

    def test_permutation(self):
        x = np.arange(6)
        ref = chance(x, x, LABEL_PERMS, True)
        self.assertAlmostEqual(ref['mean'], 0)
        self.assertAlmostEqual(ref['q95'], 27/35)
        self.assertAlmostEqual(ref['tail'], 1/720)
        self.assertEqual(PAIR_PERMS.shape,(720,15))
        for a,b in zip(LABEL_PERMS,PAIR_PERMS):
            self.assertEqual([PAIRS[k] for k in b],[tuple(sorted((a[i],a[j]))) for i,j in PAIRS])
        f, _, _ = tiny()
        f['component'] = f['unit']//2
        m=unit_permutations(f,91)
        self.assertTrue((m[:,::2]//2 == m[:,1::2]//2).all())
        self.assertTrue((m//12==np.arange(48)//12).all())
        self.assertEqual(np.unique(m,axis=0).shape[0],91)

    def test_decisions(self):
        a=dict(rho=dict(value=.9,valid=10000,ci=[.1,1]),chance=dict(q95=.8))
        self.assertEqual(decide(a,a,False,False,10000),'supported')
        self.assertEqual(decide(a,a,True,False,10000),'descriptive')
        a['chance']['q95']=.9
        self.assertEqual(decide(a,a,False,False,10000),'insufficient')
        a['rho']['value']=0
        self.assertEqual(decide(a,a,False,False,10000),'nonpositive')
        a['rho']['valid']=9499
        self.assertEqual(decide(a,a,False,False,10000),'descriptive')

    def test_point_scores(self):
        f, x, z = tiny()
        r=evaluate('iiic',f,x,z,100)
        y=f['y']
        real,perm=[log_softmax(x[k],axis=1) for k in ['real','perm']]
        score=(real-perm)[np.arange(len(y)),y]*1000/np.log(2)
        np.testing.assert_allclose(r['class']['x_mbit'],[score[y==c].mean() for c in range(6)])
        for i,(a,b) in enumerate(PAIRS):
            js=[a,b]
            def prob(v):
                m=np.exp(v[:,js])
                return m/m.sum(1,keepdims=True)
            delta=np.log2(prob(real)/prob(perm))*1000
            val=np.mean([delta[y==k,j].mean() for j,k in enumerate(js)])
            self.assertAlmostEqual(r['pair']['x_mbit'][i],val)
            hits = lambda k: np.mean([np.mean(zz[y==a,a]>=zz[y==a,b])*.5 +
                                    np.mean(zz[y==b,b]>zz[y==b,a])*.5 for zz in z[k]])
            self.assertAlmostEqual(r['pair']['off']['y'][i],hits('real')-hits('off'))
        self.assertNotIn('x_mbit', r['unit'])
        self.assertNotIn('y', r['unit']['perm'])
        self.assertEqual(len(r['pairs']),15)
        for arm,v in practical(y,f['unit'],z).items():
            self.assertAlmostEqual(v['value'], r['delta_kappa'][arm]['mean'])
            r['delta_kappa'][arm]['ci']=v['ci']
        r['practical_gate']=False
        self.assertIn('患者', render(r))

    def test_heldout_io(self):
        f, _, z = tiny()
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            fixture(root,'tuev',f,z)
            result=load_scores(root,'tuev',f)
            for a in z: np.testing.assert_array_equal(z[a], result[a])
            report=json.loads((root/'source.json').read_text())
            report['fit'][0]['fits']['strict_real'][0]['fit'] += 1
            (root/'source.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError,'inner fit'):
                load_scores(root,'tuev',f)


if __name__ == '__main__':
    unittest.main()
