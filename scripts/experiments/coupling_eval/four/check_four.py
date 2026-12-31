"""Synthetic numerical and leakage checks, no cohort or model data needed."""
import unittest
import numpy as np
from scipy.special import softmax
from patients import link, balance, purge, inputs
from evaluate import gain, grouped_loss, resample, solve, standardize


class Four(unittest.TestCase):
    def test_closed(self):
        with self.assertRaises(ValueError):
            inputs('tusz','test')

    def test_assignment(self):
        for k in (2,5,6):
            g = np.repeat(np.arange(22), k)
            y = np.arange(len(g)) % k
            a = np.arange(len(y))
            zero = np.isin(a,[k,3*k])
            a[zero] = 0
            zero[0] = True
            a[k+1] = a[k*2]
            a[k*2+1] = a[k*4]
            c = link(g, a, zero)
            self.assertEqual(len(np.unique(c)),20)
            self.assertEqual(c[k], c[k*4])
            self.assertNotEqual(c[k], c[0])
            f = balance(y,g,c,k)
            np.testing.assert_array_equal(f,balance(y,g,c,k))
            for i in range(4):
                target = np.flatnonzero(f==i)
                keep, rem = purge(a, np.flatnonzero(f!=i), target)
                self.assertFalse(set(g[keep]) & set(g[target]))
                self.assertTrue(zero[rem].all())
                self.assertFalse(set(a[keep]) & set(a[target]))

    def test_halves_incomplete_last_patient(self):
        from halves import halves
        u = np.repeat(np.arange(10),5)[:-3]
        y = np.arange(len(u))%5
        side, table, n = halves(u,y,np.arange(len(u)),np.zeros(len(u), bool))
        self.assertEqual(len(table),10)
        self.assertTrue((side.sum(1)==5).all())
        for s in side:
            for j in range(2):
                self.assertEqual(len(set(y[s[u]==j])),5)

    def test_fill(self):
        x = np.array([[1.,2.],[3.,2.],[np.nan,2.],[9.,5.]])
        z = standardize(x, np.arange(3))
        self.assertEqual(z[3,1],3.)
        self.assertEqual(z[2,0],z[0,0])
        x[3] += 10
        np.testing.assert_array_equal(z[:3],standardize(x,np.arange(3))[:3])

    def test_stationarity(self):
        rng = np.random.default_rng(41)
        for k in (2,5,6):
            y = np.r_[np.arange(k),rng.integers(0,k,size=347),np.zeros(470,int)]
            x = rng.normal(size=(len(y),19))
            x[:,0] += y
            for reg in (.001,.01):
                w,_ = solve(x,y,k,reg)
                z = x @ w[:-1] + w[-1]
                if k==2:
                    z = np.column_stack([np.zeros(len(z)),z])
                r = softmax(z,axis=1) - np.eye(k)[y]
                if k==2:
                    r = r[:,1:]
                r = r / np.bincount(y)[y,None] / k
                grad = np.vstack((x.T@r + w[:-1]/(len(y)*reg), r.sum(0)))
                self.assertLess(abs(grad).max(),1.01e-5)

    def test_grouped_loss(self):
        rng = np.random.default_rng(8)
        y = np.tile(np.arange(5),32)
        g = np.repeat(np.arange(16),10)
        fold = g%4
        w = resample(fold,g,12)
        z,b = rng.normal(size=(2,len(g),5))
        diff = gain(z,b,y)
        expect = np.log2(softmax(z,axis=1)/softmax(b,axis=1))[np.arange(len(g)),y]*1000
        np.testing.assert_allclose(diff,expect,atol=1e-9)
        val,_ = grouped_loss(y,g,diff,w)
        for i,weight in enumerate(w):
            self.assertTrue((np.bincount(np.arange(16)%4,weights=weight)==4).all())
            self.assertAlmostEqual(val[i],np.repeat(expect,weight[g].astype(int)).mean())


if __name__ == '__main__':
    unittest.main()
