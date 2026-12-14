import numpy as np
f0=2.0; K=12; t=np.linspace(0,1.5,3001)
k=np.arange(1,K+1)
def tort(env,ph,nb=18):
    b=np.floor((ph+np.pi)/(2*np.pi)*nb).astype(int)%nb
    m=np.array([env[b==i].mean() for i in range(nb)]); p=m/m.sum()
    return (np.log(nb)+(p*np.log(p+1e-12)).sum())/np.log(nb)
for name,a in [("flat",np.ones(K)),("1/sqrt",1/np.sqrt(k)),("exp",np.exp(-(k-1)/8))]:
  for pname,th in [("aligned",np.zeros(K)),("quad5",-np.pi*k**2/5),("quadK",-np.pi*k*(k-1)/K),("fixedrand",np.array([0.0,2.1,4.4,1.0,5.6,3.0,0.4,3.9,1.7,5.1,2.6,0.9]))]:
    x=(a[:,None]*np.cos(2*np.pi*f0*k[:,None]*t+th[:,None])).sum(0)
    fb=slice(7,12)
    z=(a[fb,None]*np.exp(1j*(2*np.pi*f0*k[fb,None]*t+th[fb,None]))).sum(0)
    env=np.abs(z); ph=np.angle(np.exp(1j*(2*np.pi*f0*t+th[0])))
    print(name,pname,"crest %.2f"%(np.abs(x).max()/np.sqrt((x**2).mean())),"env min/max %.2f"%(env.min()/env.max()),"MI %.4f"%tort(env,ph))
# nesting
fs,ff=2.0,20.0
env=(1+np.cos(2*np.pi*fs*t))/2; print("nest MI %.4f"%tort(env+1e-9,np.angle(np.exp(1j*2*np.pi*fs*t))))
