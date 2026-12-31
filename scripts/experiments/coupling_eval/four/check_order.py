"""Pinned interpretation of a four-cohort ranking."""
import unittest
import numpy as np
from aggregate import check_pairs, rank
from strict import weighted


class Order(unittest.TestCase):
    def test_six(self):
        order=['tuev','iiic','isruc','tusz']
        y=dict(zip(order,[3.,.2,0.,-.1]))
        self.assertEqual(check_pairs(order,y)['correct'],6)
        y['tuev']=.2
        self.assertEqual(check_pairs(order,y)['status'],'tie')
        y['tuev']=-.15
        data={d:dict(draws=[dict(vs_perm=dict(mbit=dict(value=y[d],by_seed=[y[d]]*3)))]*10) for d in order}
        z=rank(data,order,'perm')
        self.assertEqual(z['no_tuev']['status'],'match')
        self.assertEqual(z['first']['status'],'miss')
        self.assertEqual(z['first']['correct'],3)
        self.assertEqual(z['first']['inversions'],3)
        self.assertEqual(len(z['sensitivity']),9)

    def test_strict(self):
        rng=np.random.default_rng(3)
        g=np.arange(600)//6
        y=np.arange(600)%6
        net={a:rng.normal(size=(3,len(g),6)) for a in ['off','real','perm']}
        w=np.vstack([np.ones(100),rng.multinomial(100,np.ones(100)/100,size=4)])
        s=weighted(y,g,net,w)
        for a,z in net.items():
            values=np.log2(np.exp(z).sum(-1))-z[:,np.arange(len(g)),y]/np.log(2)
            np.testing.assert_allclose(s[a],values.reshape(3,100,6).mean(2)@w.T*10,atol=1e-9)


if __name__=='__main__':
    unittest.main()
