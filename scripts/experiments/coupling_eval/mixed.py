"""Post hoc sensitivity to waveforms shared across validation group codes."""
import numpy as np
from stats import conf,kappa,recalls,rho,loss
def audit(raw,U,net,sp,calibrate):
    first=raw['first']
    g,y=U.g,U.y
    mixed=np.isin(first,np.unique(first[g!=g[first]]))
    assert np.array_equal(raw['mixed'],mixed)
    crossing=np.isin(first,np.unique(first[sp.half!=sp.half[first]]))
    sel=~mixed
    result=dict(excluded=int(mixed.sum()),groups=int(len(np.unique(g[mixed]))),
                shared=int(len(np.unique(first[mixed]))),across_folds=int(crossing.sum()),
                by_class=np.bincount(y[mixed],minlength=U.k),remaining=np.bincount(y[sel],minlength=U.k))
    h=sp.half[sel]
    yy=y[sel]
    if any(len(np.unique(yy[q]))<U.k for q in (h,~h)):
        result['full_classes']=False
        return result
    result['full_classes']=True
    ll={a:loss(calibrate(raw[a][sel],yy,h),yy) for a in ('real','perm')}
    diff=ll['perm']-ll['real']
    x=np.bincount(yy,weights=diff)/np.bincount(yy)
    result.update(mbit=x.mean(),by_class_mbit=x)
    c={a:np.array([conf(yy,z[sel].argmax(1),U.k) for z in zz]) for a,zz in net.items()}
    for a in ('off','perm'):
        dr=(recalls(c['real'])-recalls(c[a])).mean(0)
        result[a]=dict(delta_kappa=(kappa(c['real'])-kappa(c[a])).mean(),delta_recall=dr,rho=rho(x,dr))
    return result
