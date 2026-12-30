"""The grey merino cuffs (between glove and jacket) and the watch: hands at rest, left side, mm frame F,T,P at the wrist."""
import numpy as np
from glove2 import H,F_,T_,P_,noise,ridge,sstep,vnormals,norm
from scipy.interpolate import griddata
from armlib import fore, BN
S,E,W0=(H.h(n) for n in ("upperarm","lowerarm","hand")); f0=norm(W0-E)
A1=norm(T_-f0*(T_@f0)); A2=np.cross(f0,A1); A2*=np.sign(A2@(-P_)) or 1                         # A1 thumb side, A2 back of the forearm
def arm_radius():
    """Skin radius round the forearm's axis by (distance behind the wrist mm, angle from the back towards the thumb)."""
    v=H.V-W0; s=-(v@f0)*1000; m=(s>-22)&(s<215); v=v[m]; s=s[m]; a,b=v@A1,v@A2; return s,np.degrees(np.arctan2(a,b)),np.hypot(a,b)*1000
def grid(ss,th):
    s,a,r=arm_radius(); P=np.concatenate([np.column_stack([s,(a+k)*0.6]) for k in (-360,0,360)]); R=np.concatenate([r]*3); g=griddata(P,R,tuple(np.meshgrid(ss,th*0.6,indexing="ij")),method="linear"); return np.where(np.isnan(g),np.nanmedian(g),g)
def at(s,th,r): t=np.radians(th); return W0-np.multiply.outer(s,f0)/1000+(np.sin(t)*r)[...,None]*A1/1000+(np.cos(t)*r)[...,None]*A2/1000
def merino(seed=1,hide=79,s0=34.0,s1=190.0,nl=100,nr=84):
    """A thin knit tube: small ring folds where it is pushed together above the wrist, a seam on the little finger's side."""
    ss=np.linspace(s0,s1,nl); th=np.linspace(-180,180,nr+1); r=grid(ss,th); k=np.ones(5)/5
    r=np.stack([np.convolve(np.pad(r[:,j],2,mode="edge"),k,"valid") for j in range(nr+1)],1); r=0.25*np.roll(r,1,1)+0.5*r+0.25*np.roll(r,-1,1); r[:,-1]=r[:,0]
    SS,TH=np.meshgrid(ss,th,indexing="ij"); t=np.radians(TH); q=np.stack([np.cos(t)*30,np.sin(t)*30,SS],-1).reshape(-1,3)
    f=ridge(np.stack([SS.ravel()/11+0.9*noise(q/26+seed),q[:,0]/38,q[:,1]/38+seed],1)).reshape(SS.shape); f2=ridge(np.stack([SS.ravel()/5.5+0.8*noise(q/13+seed),q[:,0]/22,q[:,1]/22-seed],1)).reshape(SS.shape)
    env=np.exp(-((SS-58)/34)**2)*0.9+0.35; h=1.5+env*(1.9*np.clip(f+0.15,-0.3,1.2)+0.75*np.clip(f2,-0.4,1.1)); g=sstep(40,54,SS); h=h*g+0.15*(1-g); g=sstep(hide+1,hide-9,SS); h=h*g+0.25*(1-g); h[:,-1]=h[:,0]
    V=at(SS.ravel(),TH.ravel(),(r+h).ravel()); I=lambda a,b: a*(nr+1)+b; F=[];C=[]
    for a in range(nl-1):
        for b in range(nr): F+=[(I(a,b),I(a+1,b),I(a+1,b+1)),(I(a,b),I(a+1,b+1),I(a,b+1))]
    uv=np.stack([(TH+180)/360*0.200,1*(SS-s0)/1000],-1).reshape(-1,2); F=np.array(F); N=vnormals(V,F); o=V-(W0+np.outer((V-W0)@f0,f0))
    if (N*o).sum()<0: F=F[:,::-1]
    return dict(V=V,T3=F,C=uv[F],W=fore(SS.ravel()),s=SS.ravel(),th=TH.ravel(),h=h.ravel(),nl=nl)
if __name__=="__main__":
    m=merino(); print(len(m["V"]),len(m["T3"]),m["h"].min(),m["h"].max(),m["W"].sum(1).min(),BN)
