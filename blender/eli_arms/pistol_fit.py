"""How Eli's hands lie on the pistol: fits the real gloves to the real gun.

Gun space in millimetres: +x along the barrel, +y to the gun's left, +z up. A hand's own space: F wrist to knuckles, T to the thumb's side, P out of the palm; the
right hand is the left one mirrored, so both have the same angles. Fits by least squares: nothing inside the gun or the other hand, the pads on what they hold.
"""
import sys, os, pickle, json, time, numpy as np
sys.path[:0]=["/home/claude/work/hands","/home/claude/work/gear"]
os.chdir("/home/claude/work/hands")
from scipy.optimize import least_squares
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
import glove3 as g3
from handlib import FINGERS, norm
H=g3.H; B=H.B; GL=pickle.load(open("game_gloves.pkl","rb"))
HERE="/home/claude/work/gun/"
# ---- the gloves, in the hand's own space
def vnormals(V,T):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,T[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
class Glove:
    def __init__(s,var,n=2600,seed=1):
        g=GL[var][0]; V,W,T=np.asarray(g["V"],float),np.asarray(g["W"],float),np.asarray(g["T"])
        if var=="cut":
            Vf,Ff,_,Wf=g3.fingers(1); tr=[(f[0],f[k],f[k+1]) for f in Ff for k in range(1,len(f)-1)]; tr=np.array(tr)[:,::-1]; T=np.vstack([T,tr+len(V)]); V=np.vstack([V,Vf]); W=np.vstack([W,Wf])
        N=vnormals(V,T); W=W/W.sum(1,keepdims=True); used=np.flatnonzero(W.sum(0)>0); s.names=[H.names[i] for i in used]; W=W[:,used]
        s.V,s.W,s.T,s.N=V,W,T,N; dom=np.array([s.names[i] for i in W.argmax(1)]); s.dom=dom
        s.seg=np.array([next((f+x for f in FINGERS for x in ("_03","_02","_01") if d.startswith(f+x)),"palm") for d in dom])
        L=(V-H.wrist)@B*1000; s.L=L; hand=L[:,0]>-12
        r=np.random.default_rng(seed); i=np.flatnonzero(hand); s.i=np.sort(r.choice(i,min(n,len(i)),replace=False))
        NL=N@B; s.pad=NL[:,2]>0.35; TB=g3.TB if hasattr(g3,"TB") else None
        if TB is not None: th=np.char.startswith(s.seg,"thumb") & (s.seg!="thumb_01"); s.pad[th]=(N[th]@TB[:,2])>0.35
        s.sidT=NL[:,1]>0.5
    def skin(s,D,idx=None):
        V,W=(s.V,s.W) if idx is None else (s.V[idx],s.W[idx]); M=np.zeros((len(s.names),12))
        for k,n in enumerate(s.names):
            R,t=D.get(n,(np.eye(3),np.zeros(3))); M[k,:9]=R.ravel(); M[k,9:]=t
        A=W@M; X=np.einsum("nij,nj->ni",A[:,:9].reshape(-1,3,3),V)+A[:,9:]; return (X-H.wrist)@B*1000
def first(f,a,t=0.0):
    """A knuckle: the finger first swings sideways by a (towards the thumb), then bends by f. In the hand model's order: flex, spread, twist."""
    f,a=np.radians(f),np.radians(a); cf,sf,ca,sa=np.cos(f),np.sin(f),np.cos(a),np.sin(a); R=np.array([[cf*ca,-cf*sa,-sf],[sa,ca,0],[sf*ca,-sf*sa,cf]])
    F=np.arcsin(np.clip(R[2,0],-1,1)); S=np.arctan2(R[1,0],R[0,0]); T=np.arctan2(-R[2,1],R[2,2]); return tuple(np.degrees([F,S,T]))
def pose_of(x):
    """16 + 5 numbers (degrees) -> the pose the hand model takes."""
    p={f:[first(x[4*k],x[4*k+1]),(x[4*k+2],0.0,0.0),(x[4*k+3],0.0,0.0)] for k,f in enumerate(FINGERS[:4])}
    p["thumb"]=[(x[16],x[17],x[18]),(x[19],0.0,0.0),(x[20],0.0,0.0)]; return p
def table(x):
    """The same as the game's Angles row: [finger][joint][flex, spread, twist]."""
    p=pose_of(x); return [[[round(float(a),1) for a in j] for j in p[f]] for f in FINGERS]
LO=np.array([-8,-8,0,0]+[-4,-16,0,0]+[0,-10,0,0]*2+[-25,-45,-60,-8,-12],float); HI=np.array([85,14,112,66]+[85,16,112,66]+[85,24,112,66]+[85,32,112,66]+[60,35,60,60,70],float)
SIG=np.array([20,5,22,14]*4+[14,14,18,16,18],float)
# ---- the gun as a grid of signed distances
def fields():
    fn=HERE+"field.pkl"
    if os.path.exists(fn): return pickle.load(open(fn,"rb"))
    import pistol as ps
    lo=np.array([-70,-32,-95],float); hi=np.array([165,32,92],float); h=1.0; ax=[np.arange(a,b+h/2,h) for a,b in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing="ij"),-1).reshape(-1,3).astype(np.float32); out={}
    for grp,names in ps.GROUP.items():
        d=np.full(len(G),1e3,np.float32)
        for n,f,*_ in ps.PARTS:
            if n in names and n!="dots":
                for a in range(0,len(G),200000): d[a:a+200000]=np.minimum(d[a:a+200000],f(G[a:a+200000]))
        out[grp]=d.reshape([len(a) for a in ax])
    out["lo"],out["h"]=lo,h; pickle.dump(out,open(fn,"wb")); return out
FI=fields()
class Field:
    """Signed distance by trilinear look-up; outside the grid the distance to the grid's box is added."""
    def __init__(s,D,lo,h): s.D,s.lo,s.h=D.astype(np.float32),np.asarray(lo,float),h; s.hi=s.lo+h*(np.array(D.shape)-1)
    def __call__(s,X):
        C=np.clip(X,s.lo,s.hi); return map_coordinates(s.D,((C-s.lo)/s.h).T,order=1,mode="nearest")+np.linalg.norm(X-C,axis=1)
GUN=np.minimum(np.minimum(FI["SM_TD_Pistol"],FI["SM_TD_Pistol_Slide"]),FI["SM_TD_Pistol_Mag"]); gun=Field(GUN,FI["lo"],FI["h"]); mag=Field(FI["SM_TD_Pistol_Mag"],FI["lo"],FI["h"])
def bones_dist(P,lines):
    d=np.full(len(P),1e9)
    for a,b in lines:
        e=b-a; t=np.clip(((P-a)@e)/(e@e),0,1); d=np.minimum(d,np.linalg.norm(a+t[:,None]*e-P,axis=1))
    return d
def solid(X,N,lines,lo,hi,h=1.5,near=22.0):
    """The signed distance of a hand's skin (dense points, normals out) on a grid. Inside is what lies behind the skin and nearer to the bones than the skin does."""
    ax=[np.arange(a,b+h/2,h) for a,b in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing="ij"),-1).reshape(-1,3); d,i=cKDTree(X).query(G,k=6,distance_upper_bound=near); ok=np.isfinite(d); i=np.where(ok,i,0)
    w=np.where(ok,1/(d+0.3)**2,0); s=(np.einsum("nkj,nkj->nk",G[:,None]-X[i],N[i])*w).sum(1); k=ok[:,0]&(s<0)&(bones_dist(G,lines)<bones_dist(X,lines)[i[:,0]]+0.3); D=np.where(ok[:,0],np.where(k,-1,1)*np.where(ok[:,0],d[:,0],near),near)
    return Field(D.reshape([len(a) for a in ax]),lo,h)
# ---- the fit
def near(p,L):
    a,b=L[:-1],L[1:]; d=b-a; t=np.clip(((p-a)*d).sum(1)/(d*d).sum(1),0,1); return np.linalg.norm(a+d*t[:,None]-p,axis=1).min()
class Fit:
    def __init__(s,right,field,nat,F,T,at,n=2600):
        """F,T: where the hand points and where its thumb's side is, in gun space; at: the wrist (mm)."""
        s.right=right; s.G=Glove("cut" if right else "whole",n); s.field=field; s.nat=np.array(nat,float); s.hand=-1.0 if right else 1.0
        F=norm(np.array(F,float)); T=np.array(T,float); T=norm(T-F*(T@F)); s.R0=np.stack([F,T,s.hand*np.cross(F,T)],1); s.at=np.array(at,float); s.zones=[]; s.marks=[]; s.stiff=0.18; s.stay=0.02; s.open=(5,8,4); s.settle=False; s.hard=1.15
    def frame(s,x): return Ro.from_rotvec(np.radians(x[:3])).as_matrix()@s.R0, s.at+x[3:6]
    def zone(s,seg,w=1.0,soft=2.0,sel=None,field=None,gap=0.0):
        """Those vertices of a segment that face the palm have to touch."""
        g=s.G; m=np.isin(g.seg,seg if isinstance(seg,(list,tuple)) else [seg]); m=m&(g.pad if sel is None else sel(g)); i=np.flatnonzero(m); i=i[::max(1,len(i)//70)]; s.zones.append((i,w,soft,field,gap))
    def mark(s,what,to,w):
        """A joint (or a patch of skin) and the place it goes to; w per axis, 0 leaves an axis free."""
        s.marks.append((what,np.array(to,float),np.array(w,float)*np.ones(3)))
    def joint(s,D,n):
        b=n+"_l"; p=H.bones[b]["head"]; R,t=D.get(b,(np.eye(3),np.zeros(3))); return (R@p+t-H.wrist)@B*1000
    def tip(s,D,f,k=21.0):
        a,b=s.joint(D,f+"_02"),s.joint(D,f+"_03"); d=b-a; R,t=D[f+"_03_l"]; p=H.bones[f+"_03_l"]["head"]; q=H.bones[f+"_02_l"]["head"]; e=norm(p-q); return (R@(p+e*k/1000)+t-H.wrist)@B*1000
    def res(s,x,full=False):
        y=np.clip(x[6:],LO,HI); D=g3.deltas(pose_of(y)); R,o=s.frame(x); idx=s.idx; X=s.G.skin(D,idx)@R.T+o; d=s.field(X); n0=len(s.G.i); r=[]
        pen=np.minimum(d[:n0]+s.give,0)*s.hard; r.append(pen); k=n0
        for (i,w,soft,field,gap) in s.zones:
            e=d[k:k+len(i)] if field is None else field(X[k:k+len(i)]); k+=len(i); m=e.min(); r.append([w*(m-soft*np.log(np.exp(-(e-m)/soft).mean())-gap-soft*0.8)])
        for what,to,w in s.marks:
            p=what if not isinstance(what,str) else s.tip(D,what[4:]) if what.startswith("tip:") else np.zeros(3) if what=="wrist" else s.joint(D,what); r.append(w*((R@p+o)-to))
        J=[np.array([s.joint(D,f+"_01"),s.joint(D,f+"_02"),s.joint(D,f+"_03"),s.tip(D,f)]) for f in FINGERS[:4]]
        for a,b in zip(J[:3],J[1:]):                                          # neighbours lie side by side, not in each other
            for p in a[1:]: r.append(0.55*min(near(p,b)-18.5,0))
            for p in b[1:]: r.append(0.55*min(near(p,a)-18.5,0))
        r.append(0.9*(y-s.nat)/SIG); r.append((x[6:]-y)*0.6); r.append(np.array([s.stiff]*3+[s.stay]*3)*x[:6]); r.append(0.07*(y[[3,7,11,15]]-0.60*y[[2,6,10,14]])); r.append(0.10*np.diff(y[[4,8,12]])); r.append(0.08*np.diff(y[[6,10,14]]))
        if full: return X,d,D,R,o
        return np.concatenate([np.atleast_1d(np.asarray(a,float)).ravel() for a in r])
    def run(s,x0=None,verbose=True,nfev=60,free=None):
        g=s.G; s.idx=np.concatenate([g.i]+[z[0] for z in s.zones]).astype(int); s.give=np.where(g.pad[g.i],1.3,0.35); x=np.concatenate([np.zeros(6),s.nat]) if x0 is None else np.array(x0,float); t=time.time()
        fr=np.ones(27,bool) if free is None else np.asarray(free,bool)
        nat=s.nat.copy(); sc=np.concatenate([[6]*3,[6]*3,SIG*0.6]); st=np.concatenate([[0.05]*3,[0.05]*3,[0.08]*21])
        def f(q): z=x.copy(); z[fr]=q*sc[fr]; return s.res(z)
        def J(q):
            r0=f(q); M=np.empty((len(r0),len(q)))
            for a in range(len(q)): h=st[fr][a]/1.0; e=q.copy(); e[a]+=h; M[:,a]=(f(e)-r0)/h
            return M
        fr0=fr
        def solve(x,fr,n):
            def f(q): z=x.copy(); z[fr]=q*sc[fr]; return s.res(z)
            def J(q):
                r0=f(q); M=np.empty((len(r0),len(q)))
                for a in range(len(q)): h=st[fr][a]; e=q.copy(); e[a]+=h; M[:,a]=(f(e)-r0)/h
                return M
            o=least_squares(f,x[fr]/sc[fr],jac=J,max_nfev=n,method="trf",ftol=3e-4,xtol=1e-4); x=x.copy(); x[fr]=o.x*sc[fr]; return x,o
        only=lambda *k: np.isin(np.arange(27),np.array(k))
        if x0 is None:                                                        # the hand lies still and closes one finger after the other, from more than one way of being open
            s.hard=0.8; x[6:]=nat
            for k in range(4): x[6+4*k]=s.open[0]; x[8+4*k]=s.open[1]; x[9+4*k]=s.open[2]                 # all of them nearly straight first
            if s.settle: x,o=solve(x,only(0,1,2,3,4,5)&fr0,30); print("  settled: cost %.0f, wrist %s"%(o.cost,s.frame(x)[1].round(1)))
            for k in (3,2,1,0,4):
                g_=[6+4*k+j for j in range(4 if k<4 else 5)]; best=None
                for shut in (0.3,0.6,0.9):
                    y=x.copy(); y[g_]=nat[4*k:4*k+len(g_)]*(shut if k<4 else 1.0); y,o=solve(y,only(*g_)&fr0,18)
                    if best is None or o.cost<best[1].cost: best=(y,o)
                x=best[0]
        for hard,held in ((1.0,True),(1.0,False)): s.hard=hard; fr=fr0.copy(); fr[:6]&=not held; x,o=solve(x,fr,nfev)
        s.x=x
        X,d,D,R,oo=s.res(x,True); a=d[:len(g.i)]
        if verbose:
            print("cost %.1f in %.1f s, %d calls; deepest %.1f mm, %d points deeper than 2 mm"%(o.cost,time.time()-t,o.nfev,a.min(),(a<-2).sum())); print("  wrist",oo.round(1),"F",R[:,0].round(2),"T",R[:,1].round(2),"P",R[:,2].round(2)); print("  angles",table(np.clip(x[6:],LO,HI)))
        return x
    def skin(s,x=None,all_=True):
        x=s.x if x is None else x; D=g3.deltas(pose_of(np.clip(x[6:],LO,HI))); R,o=s.frame(x); return s.G.skin(D)@R.T+o
    def lines(s,x=None):
        x=s.x if x is None else x; D=g3.deltas(pose_of(np.clip(x[6:],LO,HI))); R,o=s.frame(x); w=lambda p: R@p+o; L=[]
        for f in FINGERS: q=[s.joint(D,f+"_0%d"%j) for j in (1,2,3)]+[s.tip(D,f)]; q=[np.zeros(3)]+q; L+=[(w(a),w(b)) for a,b in zip(q[:-1],q[1:])]
        return L
    def result(s,x=None):
        x=s.x if x is None else x; R,o=s.frame(x); return dict(wrist=o.tolist(),F=R[:,0].tolist(),T=R[:,1].tolist(),P=R[:,2].tolist(),angles=np.clip(x[6:],LO,HI).tolist(),right=s.right)
if __name__=="__main__":
    D=pickle.load(open("/home/claude/work/gear/out_Pistol.pkl","rb"))
    for p in D["parts"]: print(p["name"],p["V"].min(0).round(1),p["V"].max(0).round(1))
    g=Glove("cut"); print(len(g.V),{k:int((g.seg==k).sum()) for k in np.unique(g.seg)}); X=g.skin(g3.deltas(pose_of(np.array([0.0]*21)))); print(np.abs(X-g.L).max())
