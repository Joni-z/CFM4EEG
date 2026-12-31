"""Independent checks for tie handling, weighted metrics, and split-local readouts."""
import unittest

import numpy as np
from scipy.special import log_softmax

from crossfit import compare, fit_arms
from metrics import pr_auc, kappa
from halves import halves


def direct(y, score):
    p, r = [1.], [0.]
    for cut in np.unique(score)[::-1]:
        hit = y[score>=cut]
        p.append(hit.mean())
        r.append(hit.sum()/y.sum())
    return np.dot(np.diff(r), .5*(np.array(p[:-1])+np.array(p[1:])))


class Probe(unittest.TestCase):
    def test_pr_ties(self):
        rng = np.random.default_rng(87)
        for _ in range(6):
            g = rng.integers(0,8,size=93)
            y = rng.integers(0,2,size=len(g))
            score = np.round(rng.uniform(size=len(y)),1)
            w = np.vstack([np.ones(8),np.eye(8),rng.multinomial(8,np.ones(8)/8,size=34)])
            res = pr_auc(y,g,score,w)
            for n, example in enumerate(w.astype(int)):
                idx = np.repeat(np.arange(len(y)),example[g])
                if len(set(y[idx]))<2:
                    self.assertTrue(np.isnan(res[n]))
                else:
                    self.assertAlmostEqual(res[n],direct(y[idx],score[idx]),places=12)

    def test_kappa(self):
        rng = np.random.default_rng(45)
        y = np.arange(120)%6
        g = np.arange(120)%10
        scores = rng.normal(size=(len(y),6))
        w = rng.multinomial(10,np.ones(10)/10,size=20)
        result = kappa(y,g,scores,w)
        for n, example in enumerate(w):
            idx = np.repeat(np.arange(len(y)),example[g])
            a,b = y[idx],scores[idx].argmax(1)
            if len(set(a))<6:
                self.assertTrue(np.isnan(result[n]))
            else:
                expected = np.dot(np.bincount(a),np.bincount(b,minlength=6))/len(a)**2
                self.assertAlmostEqual(result[n],((a==b).mean()-expected)/(1-expected))

    def test_split_independence(self):
        rng = np.random.default_rng(37)
        y = np.arange(200)%5
        left = np.arange(len(y))<100
        z = rng.normal(size=(3,len(y),5))
        x = {a:rng.normal(size=(len(y),72)) for a in ('real','perm')}
        first = fit_arms(x,y,z,left,5)
        y[left] = (y[left]+1)%5
        second = fit_arms(x,y,z,left,5)
        for a in first:
            np.testing.assert_array_equal(first[a][:,left],second[a][:,left])
            self.assertFalse(np.allclose(first[a][:,~left],second[a][:,~left]))

    def test_metric_order_and_units(self):
        rng = np.random.default_rng(12)
        for k in [2,5,6]:
            y = np.tile(np.arange(k),20)
            g = np.repeat(np.arange(20),k)
            fair = np.zeros((3,len(y),k))
            arms = dict(real=fair+np.eye(k)[y],perm=fair,off=fair)
            summary = compare(y,g,arms,True)
            expected = 1000*np.log2(k*np.e/(np.e+k-1))
            for c in ['vs_perm','vs_off']:
                self.assertAlmostEqual(summary[c]['mbit']['value'],expected)
                self.assertEqual(summary[c]['mbit']['valid'],10000)
                self.assertEqual(summary[c]['native']['valid'],2000 if k==2 else 10000)
                if k==2:
                    self.assertEqual(summary[c]['native']['leave_one_out']['valid'],20)
            self.assertTrue(summary['clears_both'])

    def test_unavailable_half(self):
        g=np.arange(23)
        y=(g==0).astype(int)
        sides, table, n = halves(g,y,g,g<0)
        self.assertEqual(n,0)
        self.assertTrue((sides==-1).all())
        self.assertTrue(all(not a['valid'] for a in table))


if __name__=='__main__':
    unittest.main()
