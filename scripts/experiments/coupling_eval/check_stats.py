"""Small exact numerical tests independent of the large feature files."""
import itertools
import numpy as np
from scipy.stats import spearmanr
from stats import best_choice, kappa, conf, high_low, rho, Cluster, summary

def direct(y,p):
    r,c=[np.bincount(q,minlength=3)/len(y) for q in (y,p)]
    return (np.mean(y==p)-r@c)/(1-r@c)

rng=np.random.default_rng(31)
for i in range(50):
    y=np.r_[0,1,2,rng.integers(3,size=4)]
    p,q=rng.integers(3,size=(2,7))
    result=max(direct(y,np.where(u,p,q)) for u in itertools.product([0,1],repeat=len(y)))
    assert abs(result-best_choice(y,p,q,3))<1e-10
    assert abs(direct(y,p)-kappa(conf(y,p,3)))<1e-10
x,y=[rng.integers(0,15,(100,6)) for _ in range(2)]
assert np.allclose(rho(x,y),[spearmanr(a,b).statistic for a,b in zip(x,y)],equal_nan=True)
assert np.isclose(high_low(np.arange(6),np.arange(6)),3)
u=Cluster(np.array([0,0,1,2,1]),np.array([0,0,1,2,1]),1001)
v=np.arange(5)
assert summary(u.classes(v).mean(1))['valid']<10000
for i in range(30):
    rows=np.repeat(np.arange(5),u.W[i,u.g].astype(int))
    assert np.allclose(u.classes(v)[i],[v[rows][u.y[rows]==j].mean() if j in u.y[rows] else np.nan
                                        for j in range(3)],equal_nan=True)
print('PASS: 50 brute force bounds, 100 ranks and 30 cluster draws')
