"""Paired cluster statistics and fixed-prediction bounds. NumPy/SciPy only."""
from itertools import permutations, combinations
import numpy as np
from scipy.special import logsumexp
from scipy.stats import rankdata,t

N = 10000
COUNTER = ('perm','off')
NAMES = dict(tuev=['SPSW','GPED','PLED','EYEM','ARTF','BCKG'],
             iiic=['Other','SZ','LPD','GPD','LRDA','GRDA'],
             isruc=['W','N1','N2','N3','REM'],tusz=['background','seizure'])

def plain(x):
    if isinstance(x,dict): return {k:plain(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)): return [plain(v) for v in x]
    if isinstance(x,(np.floating,float)): return float(x) if np.isfinite(x) else None
    if isinstance(x,np.integer): return int(x)
    if isinstance(x,np.bool_): return bool(x)
    return x

def div(x,y):
    with np.errstate(divide='ignore',invalid='ignore'):
        return np.asarray(x,dtype=float)/y

def rho(a,b):
    x,y=[rankdata(v,axis=-1) for v in (a,b)]
    x=x-x.mean(-1,keepdims=True)
    y=y-y.mean(-1,keepdims=True)
    return div((x*y).sum(-1),np.sqrt((x*x).sum(-1)*(y*y).sum(-1)))

def high_low(x,y):
    # Split only the observed order. A tie across the boundary shares weight.
    lo=rankdata(x,method='min',axis=-1)
    hi=rankdata(x,method='max',axis=-1)
    fraction=np.clip((4-lo)/(hi-lo+1),0,1)
    return ((1-2*fraction)*y).sum(-1)/3

def summary(v):
    point=v[0]
    rest=v[1:]
    ok=np.isfinite(rest)
    return dict(value=point,ci=np.nanpercentile(rest,[2.5,97.5],axis=0),valid=ok.sum(0))

def loss(z,y):
    return (logsumexp(z,axis=1)-z[np.arange(len(y)),y])*(1000/np.log(2))

def conf(y,p,k,weights=None):
    return np.bincount(y*k+p,weights=weights,minlength=k*k).reshape(k,k)

def kappa(c):
    n=c.sum((-1,-2))
    expected=(c.sum(-1)*c.sum(-2)).sum(-1)
    return div(n*np.trace(c,axis1=-2,axis2=-1)-expected,n*n-expected)

def recalls(c):
    return div(np.diagonal(c,axis1=-2,axis2=-1),c.sum(-1))

def best_choice(y,p,q,k):
    """Maximize kappa over the two predictions per row by fractional programming."""
    prior=np.bincount(y,minlength=k)/len(y)
    r=float(kappa(conf(y,q,k)))
    for _ in range(50):
        def value(z):
            return (y==z).astype(float)-(1-r)*prior[z]
        pick=np.where(value(p)>value(q),p,q)
        new=float(kappa(conf(y,pick,k)))
        if abs(new-r)<1e-12:
            return new
        assert new>=r-1e-12
        r=new
    raise ArithmeticError('fractional program did not converge')

def ranks(x,y,drop):
    r=rho(x,y)
    p=rho(x[0],np.array(list(permutations(y[0]))))
    keep=[i for i in range(x.shape[1]) if i!=drop]
    diff=high_low(x,y)
    diff[~np.isfinite(r)]=np.nan
    return dict(rho=summary(r),high_low=summary(diff),without_known_top=summary(rho(x[:,keep],y[:,keep])),
                exact_descriptive_p=np.mean(abs(p)>=abs(r[0])-1e-12) if np.isfinite(r[0]) else None)

class Cluster:
    def __init__(self,y,g,seed):
        self.y,self.g=y,g
        self.k,self.n=int(y.max()+1),int(g.max()+1)
        self.count=self.table(np.ones(len(y)))
        self.W=np.vstack([np.ones(self.n),np.random.default_rng(seed).multinomial(self.n,[1/self.n]*self.n,size=N)])
        self.tot=self.W@self.count
        self.share=self.count/self.count.sum(0)
        self.per_class=(self.count>0).sum(0)

    def table(self,v):
        return np.bincount(self.g*self.k+self.y,weights=v,minlength=self.n*self.k).reshape(self.n,self.k)

    def classes(self,v):
        return div(self.W@self.table(v),self.tot)

    def simple(self,v,w=None):
        if w is None: w=np.ones(len(v))
        return div(self.table(v*w).sum(0),self.table(w).sum(0))

    def score(self,p,w=None):
        c=np.bincount((self.g*self.k+self.y)*self.k+p,weights=w,minlength=self.n*self.k*self.k)
        return kappa((self.W@c.reshape(self.n,-1)).reshape(-1,self.k,self.k))

    def atlas(self,v,split):
        vals=self.classes(v)
        a=split.gain(v)
        assert abs(a['value']-vals[0].mean())<1e-8
        factor,df=split.small_sample()
        se=np.sqrt(factor*(((self.table(v)-vals[0]*self.count)/self.tot[0])**2).sum(0))
        width=t.ppf(.975,df)*se
        width[self.per_class<3]=np.nan
        jack=div(self.table(v).sum(0)-self.table(v),self.tot[0]-self.count)
        return dict(balanced=a,by_class=vals[0],ci_t=np.stack([vals[0]-width,vals[0]+width]),
                    natural=v.mean(),jackknife_range=[jack.min(0),jack.max(0)],
                    balanced_jackknife=[jack.mean(1).min(),jack.mean(1).max()],
                    bootstrap=summary(vals.mean(1)))

def pair_stats(U,za,zb,net,labels):
    y=U.y
    x,yy,rows=[],{c:[] for c in COUNTER},{}
    for i,j in combinations(range(U.k),2):
        sel=(y==i)|(y==j)
        y2=(y==j).astype(int)
        two=lambda z:z[:,[i,j]]
        score=loss(two(zb),y2)-loss(two(za),y2)
        x.append(U.classes(score)[:,[i,j]].mean(1))
        key=labels[i]+'-'+labels[j]
        row=rows[key]=dict(mbit=summary(x[-1]),n=int(sel.sum()))
        for c in COUNTER:
            def hits(arm):
                return np.mean([two(z).argmax(1)==y2 for z in net[arm]],0)
            diff=U.classes(hits('real')-hits(c))[:,[i,j]].mean(1)
            row[c]=summary(diff)
            yy[c].append(diff)
    return dict(pairs=rows,rho={c:summary(rho(np.array(x).T,np.array(yy[c]).T)) for c in COUNTER})

def paired_family(data,d,stage,x):
    a={v['arm'] for v in data.values() if v['dataset']==d and v['stage']==stage}
    result={}
    for b in sorted(a-{'real'}):
        seeds=sorted(v['seed'] for v in data.values() if v['dataset']==d and v['stage']==stage and v['arm']==b)
        def arr(arm):
            return [data[f'{stage}-{d}-{arm}-{s}'] for s in seeds]
        r,c=arr('real'),arr(b)
        D=np.array([q['kappa']-p['kappa'] for q,p in zip(r,c)])
        R=recalls(np.array([q['confusion'] for q in r]))-recalls(np.array([p['confusion'] for p in c]))
        result[b]=dict(seeds=seeds,dk=D,mean_dk=D.mean(),sd_dk=D.std(ddof=1),range_dk=[D.min(),D.max()],
                       dr=R,mean_dr=R.mean(0),sd_dr=R.std(0,ddof=1),rho=rho(x,R.mean(0)),seed_rho=rho(x,R),
                       real_mean=np.mean([q['kappa'] for q in r]),reference_mean=np.mean([p['kappa'] for p in c]))
    return result
