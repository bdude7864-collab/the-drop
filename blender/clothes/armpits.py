"""python3 armpits.py <body.fbx> <cache> <garment> <in.pkl> <out.pkl> [flat share] : a finished top whose arm goes up over the head in the game, or trousers
whose crotch tears when he takes a step (the same thing between the legs).
Under the arm the weights of the sleeve and of the trunk run into each other over a hand's breadth instead of within two fingers, every point takes them from
the cloth around it instead of from one point, and the creases that belong to a hanging arm are taken out there by the given share. Textures stay as they are."""
import sys, os, pickle, numpy as np
A=sys.argv[:]; src,cache,garment,pin,pout=A[1:6]; share=float(A[6]) if len(A)>6 else 0.75; sys.argv=["dress.py","x"]
import dress
from dress import *
LEGS=garment in("cargo","trousers","workpants","pyjama")
import scipy.sparse as sp, scipy.sparse.linalg as sl
b=Body(src,cache); D=np.load("out/%s_%s.npz"%(cache,garment),allow_pickle=True); fl="out/%s_%s.flat.npz"%(cache,garment); E=np.load(fl,allow_pickle=True) if os.path.exists(fl) else D
F=[tuple(int(i) for i in dict.fromkeys(f)) for f in D["F"]]; v0=D["start"]; smooth=0.024
def ready(X):
    sm=Smooth(len(X),F); return even(sm(X,1,0.4),v0.copy(),F,sm,smooth)[0]
X=ready(D["X"]); Z=ready(E["X"]); KIND_="legs" if LEGS else "top"; reg,al,ro,ra=place(b,v0,KIND_); names,W0=weights(b,X,F,reg,KIND_)
e=np.unique(np.sort(np.array([(f[i],f[(i+1)%len(f)]) for f in F for i in range(len(f))]),1),axis=0); n=len(X); M=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); M=sp.diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M
st=lambda a,b_,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b_-a),0,1)); m=np.zeros(n)
if LEGS:
    zc=b.h("thigh_l")[2]-0.055; yc=b.h("pelvis")[1]; m=st(0.105,0.045,np.abs(v0[:,0]))*st(0.16,0.06,np.abs(v0[:,2]-(zc-0.035)))*st(0.20,0.10,np.abs(v0[:,1]-yc))
for i,sd in(() if LEGS else ((1,"l"),(2,"r"))):
    S=b.h("upperarm_"+sd); sg=1 if sd=="l" else -1; pit=S+np.array([-0.02*sg,0.01,-0.085]); d=np.linalg.norm(v0-pit,axis=1)
    sleeve=(reg==i)*st(55,115,np.abs(ro))*st(260,120,al); side=(reg==0)*(v0[:,0]*sg>0)*st(35,75,np.abs(ro))*st(145,110,np.abs(ro))*st(0.30,0.10,pit[2]-v0[:,2])*(v0[:,2]<S[2]-0.01); m=np.maximum(m,np.maximum(sleeve,side))
for _ in range(6): m=np.maximum(m*0.0,0.5*m+0.5*(M@m))
m=np.clip(m,0,1); k=1-(1-m)**2; k=np.minimum(k,0.99985); W=sl.splu((sp.eye(n)-sp.diags(k)@M).tocsc()).solve((1-k)[:,None]*W0); W=np.clip(W,0,None); W/=W.sum(1,keepdims=True); dX=(Z-X)*(m*share)[:,None]
P=pickle.load(open(pin,"rb")); assert list(P["names"])==list(names),"other bones"; t=cKDTree(X); print("between the legs" if LEGS else "under the arms",int((m>0.5).sum()),"of",n,"points, creases taken out by up to %.0f mm"%(1000*np.linalg.norm(dX,axis=1).max()))
for p in P["parts"]:
    d,j=t.query(p["V"],k=6); w=1/(d+0.0015)**2; w[d>d[:,:1]+0.012]=0; w/=w.sum(1,keepdims=True); mm=np.einsum("nk,nk->n",w,m[j]); near=np.einsum("nk,nkb->nb",w,W[j]); go=np.einsum("nk,nkj->nj",w,dX[j]); T=[tuple(int(i) for i in q) for q in np.asarray(p["T"])]
    if mm.max()>0.05:                                                                         # where a crease was, neighbours took their share from both of its sides: let them agree
        s_=Smooth(len(near),T); g=np.clip(mm*3,0,1)[:,None]
        for _ in range(12): near=near+g*(s_(near,1,0.5)-near); go=go+g*(s_(go,1,0.5)-go)
        v=p["V"]+go
        for _ in range(8): v=v+g*0.8*(s_(v,1,0.5)-v)
        go=v-p["V"]
    p["V"]=p["V"]+go; p["W"]=near/near.sum(1,keepdims=True)
pickle.dump(P,open(pout,"wb"))
