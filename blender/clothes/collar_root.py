"""python3 collar_root.py <cache> <garment> <body.fbx> : after dress.py, for a jacket whose collar is folded down. The rows of the collar that lie under the jacket's neckline are kept inside the cloth:
at the nape, where the neck leans forward, they came out through it as a dark strip."""
import sys, pickle, numpy as np
from body import Body, vnormals
from scipy.spatial import cKDTree
c,g,fb=sys.argv[1:4]; f="out/%s_%s.pkl"%(c,g); D=pickle.load(open(f,"rb")); b=Body(fb,c); cn,n,_=b.neck(); J=D["parts"][0]; N=vnormals(J["V"],np.asarray(J["T"])); kt=cKDTree(J["V"])
if (N*(J["V"]-np.column_stack([J["V"][:,0]*0.6,np.full(len(J["V"]),J["V"][:,1].mean()),J["V"][:,2]]))).sum()<0: N=-N
def over(P): d,j=kt.query(P,k=8); w=1/(d+0.003)**2; w/=w.sum(1,keepdims=True); m=np.einsum("nk,nkj->nj",w,N[j]); m/=np.linalg.norm(m,axis=1,keepdims=True); return ((P-np.einsum("nk,nkj->nj",w,J["V"][j]))*m).sum(1),m,d[:,0]
for k,p in enumerate(D["parts"][1:],1):
    if len(p["V"])%12 or np.linalg.norm(p["V"].mean(0)-cn)>0.12: continue
    m=len(p["V"])//12; V=p["V"].copy().reshape(12,m,3)
    for r in range(12): s,_,d=over(V[r]); print("row",r,"over the cloth, mm: behind %.1f, sides %.1f, front %.1f"%tuple(1000*np.median(s[a]) for a in(slice(m//2-9,m//2+9),slice(m//4-6,m//4+6),slice(4,14))),"near %.1f"%(1000*np.median(d)))
    for r,want in((0,-0.0050),(1,-0.0025)):
        s,nn,d=over(V[r]); V[r]+=nn*np.minimum(want-s,0)[:,None]*(d<0.03)[:,None]
    for r in(2,):                                                                             # between the neckline and the fold it may only stand inside or above the edge
        s,nn,d=over(V[r]); V[r]+=nn*np.minimum(-0.0005-s,0)[:,None]*(d<0.008)[:,None]
    p["V"]=V.reshape(-1,3); print("part",k,"mended")
pickle.dump(D,open(f,"wb"),protocol=4)
