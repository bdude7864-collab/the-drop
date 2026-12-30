"""Eli's glove on the closed hand: folds, seams, palm patch, cuff. Works on a fine copy of the MetaHuman hand; everything is measured at rest, in mm."""
import json, sys, time, pickle, numpy as np, bpy, bmesh
import fit
from fit import *
from glove1 import tris_of, vnormals, Smooth
import meshkit as mk
F_,T_,P_=B0=H.B.T

def sstep(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
_rng=np.random.default_rng(7); _perm=_rng.permutation(256); _perm=np.concatenate([_perm,_perm,_perm]); _g=_rng.normal(size=(256,3)); _g/=np.linalg.norm(_g,axis=1,keepdims=True)
def noise(p):
    """Gradient noise, about -1..1, one feature a unit."""
    i=np.floor(p).astype(int); f=p-i; u=f*f*f*(f*(f*6-15)+10); i&=255; r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):
                h=_perm[_perm[_perm[i[:,0]+a]+i[:,1]+b]+i[:,2]+c]; g=_g[h]; d=((f-np.array([a,b,c]))*g).sum(1)
                r=r+d*(u[:,0] if a else 1-u[:,0])*(u[:,1] if b else 1-u[:,1])*(u[:,2] if c else 1-u[:,2])
    return r*1.6
def ridge(p): return 1-np.abs(noise(p))*2.2                  # sharp crests: leather folds have them, sine waves do not

def measure(V,W,N):
    """Where every vertex sits: finger (-1 = hand), s along the finger from its knuckle (mm), phi round it (0 = palm side, +-90 the sides, 180 the back),
    r from the finger's axis (mm), and x = (F,T,P) in the hand (mm)."""
    names=H.names; n=len(V); fi=-np.ones(n,int); edge=np.ones(n); s=np.zeros(n); phi=np.zeros(n); r=np.zeros(n); joints={}
    for k,f in enumerate(FINGERS):
        cols=[i for i,b in enumerate(names) if b.startswith((f+"_01",f+"_02",f+"_03"))]; w=W[:,cols].sum(1); m=w>0.5; fi[m]=k; edge[m]=np.minimum(1,(w[m]-0.5)/0.35)
        j=[H.h("%s_0%d"%(f,i)) for i in (1,2,3)]
        d=norm(j[2]-j[1]); far=((V[m]-j[2])@d).max(); tip=j[2]+d*far; pts=j+[tip]
        L=[np.linalg.norm(b-a) for a,b in zip(pts,pts[1:])]; joints[f]=(np.cumsum([0]+L)*1000)
        X=V[m]; best=None
        pd=P_ if f!="thumb" else TB[:,2]
        for q in range(3):
            a=norm(pts[q+1]-pts[q]); t=(X-pts[q])@a; tc=np.clip(t,None if q==0 else 0,None if q==2 else L[q]); c=pts[q]+tc[:,None]*a; v=X-c; dist=np.linalg.norm(v,axis=1)
            p=norm(pd-a*(pd@a)); tt=np.cross(a,p); tt*=np.sign(tt@T_) or 1
            ph=np.degrees(np.arctan2(v@tt,v@p)); val=(dist,(sum(L[:q])+t)*1000,ph,dist*1000)
            if best is None: best=[x.copy() for x in val]
            else:
                b=dist<best[0]
                for o,x in zip(best,val): o[b]=x[b]
        s[m],phi[m],r[m]=best[1],best[2],best[3]
    x=(V-H.wrist)@H.B*1000
    hw=W[:,[i for i,b in enumerate(names) if not b.startswith(tuple(f+q for f in FINGERS for q in ('_01','_02','_03')))]].sum(1); m=fi<0; edge[m]=np.minimum(1,np.maximum(hw[m]-0.5,0)/0.35)
    return dict(f=fi,s=s,phi=phi,r=r,x=x,j=joints,n=N@H.B,edge=edge)

def poly_sdf(p,q):
    """Signed distance of 2D points to a polygon, inside negative."""
    q=np.array(q,float); d=np.full(len(p),1e9); ins=np.zeros(len(p),bool)
    for a,b in zip(q,np.roll(q,-1,0)):
        e=b-a; w=p-a; t=np.clip((w@e)/(e@e),0,1); d=np.minimum(d,np.linalg.norm(w-t[:,None]*e,axis=1))
        c=((a[1]>p[:,1])!=(b[1]>p[:,1]))&(p[:,0]<(b[0]-a[0])*(p[:,1]-a[1])/(b[1]-a[1]+1e-12)+a[0]); ins^=c
    return np.where(ins,-d,d)
PATCH=[(12,-26),(20,-36),(48,-41),(76,-40),(83,-30),(86,-8),(86,10),(80,19),(66,20),(52,14),(40,5),(26,0),(12,-3)]     # F,T mm: the second layer of leather
CUFF=-40.0                                                                   # the glove's end, mm behind the wrist

def seam(d,s,pitch=2.9):
    """A sewn edge: a rolled ridge between two tight valleys, puckered by the stitches. d = distance from it, s = along it (mm)."""
    puck=0.75+0.25*np.cos(2*np.pi*s/pitch)
    return 0.62*np.exp(-(d/0.75)**2)*puck-0.42*np.exp(-((np.abs(d)-1.7)/0.65)**2)*(1.15-0.3*puck)

def relief(M,V):
    """Height over the smooth leather, mm."""
    mm=V*1000; h=np.zeros(len(V)); f,s,phi,r,x,n=M["f"],M["s"],M["phi"],M["r"],M["x"],M["n"]; ap=np.abs(phi)
    lump=0.45*noise(mm/17)+0.22*noise(mm/8+3)
    E=M["edge"]
    for k,name in enumerate(FINGERS):
        m=f==k; J=M["j"][name]; S,A,Rr=s[m],ap[m],r[m]; wob=noise(mm[m]/6+k*7.3); wob2=noise(mm[m]/13+k*3.1); hh=np.zeros(m.sum())
        for q,jp in enumerate(J[:3]):
            u=S-jp; open_=1+1.5*sstep(45,150,A); lam=(4.6,4.0,3.4)[q]; w=(13,10,8)[q]
            inner=1-sstep(70,135,A); fold=ridge(np.stack([u/(lam*open_)+0.35*wob,np.full(len(u),k*5.7+q*2.3),wob2*0.5],1))
            env=np.exp(-(u/(w*open_*0.8))**2)
            hh+=env*(0.95*inner+0.30*(1-inner))*(fold-0.45)*(0.9 if name!="thumb" else 0.8)
            back=sstep(125,165,A); hh-=0.25*np.exp(-(u/5)**2)*back                                   # pulled flat over the knuckle
        slack=ridge(np.stack([(S+5*np.sin(np.radians(phi[m])))/9.5,np.full(len(S),k*2.7),wob2],1)); hh+=0.38*(slack-0.4)*(1-sstep(0,1,np.exp(-((S-J[1])/8)**2)))
        d=Rr*np.radians(A-90); on=sstep(-6,4,S); hh+=on*seam(d,S)
        if name=="thumb": hh+=seam(S+15+2*np.cos(np.radians(phi[m])),Rr*np.radians(phi[m]))*sstep(150,120,A)
        h[m]+=hh*E[m]
    m=f<0; X,Nn=x[m],n[m]; back=sstep(0.15,-0.25,Nn[:,2]); q=mm[m]
    wr=np.exp(-((X[:,0]-4)/20)**2)                                                                  # creases across the back of the wrist
    a=ridge(np.stack([X[:,0]/9+0.5*noise(q/22),X[:,1]/34,np.zeros(len(X))],1)); hb=0.95*wr*(a-0.45)
    kn=np.exp(-((X[:,0]-72)/20)**2); b=ridge(np.stack([X[:,0]/30,X[:,1]/10.5+0.6*noise(q/25),np.ones(len(X))*4],1)); hb+=0.65*kn*(b-0.45)   # valleys between the knuckles
    dg=(X[:,0]*0.55+X[:,1]*0.83); c=ridge(np.stack([dg/12+0.4*noise(q/18+9),(X[:,0]*0.83-X[:,1]*0.55)/45,np.ones(len(X))*8],1)); hb+=0.55*np.exp(-((X[:,0]-38)/26)**2)*(c-0.45)
    hh=hb*back
    sd=poly_sdf(X[:,:2],PATCH); pal=sstep(0.30,0.62,Nn[:,2]); hh+=pal*(1.05*sstep(0.9,-0.4,sd)-0.30*np.exp(-((sd+2.4)/0.45)**2)-0.22*np.exp(-((sd-1.2)/0.7)**2))
    pc=ridge(np.stack([X[:,0]/13+0.4*noise(q/20+4),X[:,1]/40,np.ones(len(X))*2],1)); hh+=pal*0.45*(pc-0.45)*sstep(-0.5,-3,sd)
    uln=np.arctan2(Nn[:,2],-Nn[:,1]); side=(Nn[:,1]<0.2)&(X[:,1]<5); hh+=np.where(side,seam(13*uln,X[:,0]),0)*sstep(-36,-30,X[:,0])     # the little finger's side
    gat=np.exp(-((X[:,0]+9)/6.5)**2)*sstep(0.35,-0.1,Nn[:,2]); hh+=gat*(1.0*np.cos(2*np.pi*(X[:,1]/5.0+0.25*noise(q/7)))-0.9)                     # shirred elastic on the back of the wrist
    e=X[:,0]-CUFF; hh+=0.95*sstep(11.5,10.5,e)-0.30*np.exp(-((e-9.0)/0.45)**2)-0.30*np.exp(-((e-2.5)/0.45)**2)                                 # the hem
    h[m]+=hh*E[m]
    return h+lump

def lbs(D,V,W):
    out=np.zeros_like(V)
    for i,n in enumerate(H.names):
        w=W[:,i]; k=w>0
        if k.any():
            R,t=D.get(n,(np.eye(3),np.zeros(3))); out[k]+=w[k,None]*(V[k]@R.T+t)
    return out

def build(pose,levels=3,thick=0.0021):
    keep=np.array([any(n.startswith(k) for k in FINGERS+("hand","wrist")) for n in H.dom]) | (((H.V-H.wrist)@H.B[:,0])>-0.062)
    idx=np.flatnonzero(keep); new=-np.ones(len(keep),int); new[idx]=np.arange(len(idx)); fi=[i for i,f in enumerate(H.F) if all(keep[j] for j in f)]
    V,F,UV,W=mk.subdivide(H.V[idx],[tuple(new[list(H.F[i])]) for i in fi],[H.UV[i] for i in fi],H.W[idx],H.names,levels); T3=tris_of(F); N=vnormals(V,T3)
    k=W[:,H.names.index("hand_l")]>0.8
    flip=((V[k]-V[k].mean(0))*N[k]).sum(1).mean()<0
    if flip: N=-N
    M=measure(V,W,N); G=lbs(deltas(pose),V,W); NG=vnormals(G,T3)*(-1 if flip else 1); sm=Smooth(len(V),F)
    it={2:14,3:46}[levels]
    S1=sm(G+NG*thick,it,0.5); gap=((S1-G)*NG).sum(1); S1=S1+NG*np.maximum(0.0014-gap,0)[:,None]; S1=sm(S1,{2:3,3:9}[levels],0.4)
    N1=vnormals(S1,T3)*(-1 if flip else 1); N1=sm(N1,8); N1/=np.linalg.norm(N1,axis=1,keepdims=True)
    h=relief(M,V); O=S1+N1*(h/1000)[:,None]
    return dict(V=V,F=F,UV=UV,W=W,T3=T3,M=M,G=G,S1=S1,O=O,h=h,flip=flip)

if __name__=="__main__":
    t0=time.time(); pose=json.load(open("grip_rope.json"))["pose"]
    X=build(pose,3); print(len(X["V"]),"verts",round(time.time()-t0,1),"s, relief",X["h"].min().round(2),X["h"].max().round(2))
    pickle.dump({k:X[k] for k in ("V","F","W","O","S1","G","flip")},open("glove_hi.pkl","wb"))
    c=X["M"]["x"][:,0]>CUFF; Fk=[f for f in X["F"] if all(c[i] for i in f)]
    g=H.wrist+F_*0.084+P_*0.0285; ax=norm(T_*np.cos(np.radians(8))+F_*np.sin(np.radians(8)))
    items=[(X["O"],Fk,(0.36,0.20,0.09),0.55),(*tube(g-ax*0.25,g+ax*0.25,0.00525),(0.75,0.7,0.55),0.6)]
    render(items,"gm_back.png",H.wrist-F_*0.22+T_*0.18-P_*0.16,H.wrist+F_*0.05+P_*0.01,lens=95,up=T_,light=tuple(-F_*0.25+T_*0.35-P_*0.45),res=(900,800),samples=20)
    render(items,"gm_palm.png",H.wrist+F_*0.12+P_*0.36+T_*0.10,H.wrist+F_*0.055+P_*0.02,lens=95,up=T_,light=tuple(F_*0.45+T_*0.25+P_*0.25),res=(900,800),samples=20)
    from PIL import Image
    im=[Image.open(n).convert("RGB") for n in("gm_back.png","gm_palm.png")]
    s=Image.new("RGB",(1800,800)); [s.paste(x,(i*900,0)) for i,x in enumerate(im)]; s.save("gm1.jpg",quality=88); print(round(time.time()-t0,1))
