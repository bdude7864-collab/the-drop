"""python3 crowd.py <pair> : people who stop at Mr Okafor's stall and look at a small telly (mission 3.7), eight strangers made from the bodies and the wardrobe of the cast. No skeleton: each is posed once,
what nobody can see is cut away, the rest is thinned to under 12,000 triangles and painted anew into one half of a 2048 texture that two of them share. pair: AB, CD, EF, GH.
Writes export/story37/SM_Story37_Person_<letter>.fbx (origin between the feet, looking along +x in Unreal) and T_Story37_People_<pair>_{BC,N,ORM}.png. In ORM the blue channel is no metal but the mask of
coat and hat, which the material may give another colour. Vertex colours: red the head, green how far a point sways, blue the breath. The people themselves stand in people37.py.
Metres and the frame of the MetaHuman's body: x to their left, -y forward, z up."""
import sys, os, pickle, numpy as np, cv2, importlib
for p_ in("/home/claude/work/cast","/home/claude/work/cloth","/home/claude/work/hands","/home/claude/work/crowd"): sys.path.insert(0,p_)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
CLOTH="/home/claude/work/cloth/"; CAST="/home/claude/work/cast/"; HERE="/home/claude/work/crowd/"; OUT=HERE+"out/"; os.makedirs(OUT,exist_ok=True)
nrm=lambda v: np.asarray(v,float)/np.linalg.norm(v); vec=lambda p: Vector(tuple(map(float,p)))
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def rot(ax,deg): a=nrm(ax); t=np.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
X_,Y_,Z_=np.eye(3)
def tree(V,T): return BVHTree.FromPolygons([tuple(map(float,v)) for v in V],[tuple(map(int,t)) for t in T])
def srgb(x): x=np.clip(x,0,1); return np.where(x<=0.0031308,12.92*x,1.055*np.power(np.maximum(x,1e-9),1/2.4)-0.055)
def lin(x): x=np.asarray(x,np.float32); return np.where(x<=0.04045,x/12.92,((x+0.055)/1.055)**2.4).astype(np.float32)
def vnormals(V,T): n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros_like(V); [np.add.at(N,T[:,k],n) for k in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def weld(V): k=np.round(V*2e5).astype(np.int64); _,i,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); return i,inv.ravel()
import glove_tex as gt
from body import Body, noise, ridge

class Person:
    """One of them: a body of the cast, how it stands, what it wears."""
    def __init__(s,letter,body,stance="hana",turn=None,arms=None,look=(0.0,-7.0),t=1.0,seed=1,feet=None):
        os.chdir(CLOTH); s.letter,s.seed=letter,seed; s.fbx=CAST+"MH_%s_Body.fbx"%body; s.body=body; sys.argv=["idle.py",s.fbx,stance,"/tmp/none.fbx"]; sys.modules.pop("idle",None); import idle
        s.I=idle; s.b=Body(s.fbx,"crowd_"+body.lower()); s.zs=s.b.h("upperarm_l")[2]; s.k=s.zs/1.3585; s.H=s.b.h; own=idle.suited
        def suited(t_):
            R,mv=own(t_)
            for n,(x,y,z) in (turn or {}).items(): R[n]=rot(Z_,z)@rot(Y_,y)@rot(X_,x)@R.get(n,np.eye(3))
            idle.hold_head(R,rot(Z_,look[0])@rot(X_,-look[1])) if look else None
            return R,mv
        idle.suited=suited
        if arms: idle.suited_arm=lambda sd,t_,S,G,T,reach: arms(s,sd,S,G,T,reach)
        s.R,s.G,s.T,_=idle.solve(t); s.parts=[]; s.floor=0.0; s.stand(feet or dict(l=(0.105,-0.030,11,0.10),r=(-0.095,0.045,17,0.14)))
    def stand(s,feet):
        """Each foot: to the side, back, toes out in degrees, knee out. The hips stay where the loop has them."""
        I=s.I; H=s.H; I.FEET[I.KIND]=feet; new={}
        for sd,sg in(("l",1),("r",-1)):
            g=dict(zip(("thigh_"+sd,"calf_"+sd,"foot_"+sd),I.leg(sd,sg,s.G["pelvis"]@H("thigh_"+sd)+s.T["pelvis"]))); under=[n for n in I.order if n=="thigh_"+sd or I.PA[n] in new and new[I.PA[n]][2]==sd]
            for n in I.order:
                p=I.PA[n]
                if n=="thigh_"+sd or p in new and new[p][2]==sd:
                    G0=s.G[n] if n not in g else g[n]; Gp,Tp=(s.G[p],s.T[p]) if n=="thigh_"+sd else new[p][:2]; Gn=G0 if n in g else Gp@(s.G[p].T@s.G[n]); h=Gp@H(n)+Tp; new[n]=(Gn,h-Gn@H(n),sd)
        for n,(a,b_,_) in new.items(): s.G[n],s.T[n]=a,b_
    def skin(s,V,W,names):
        o=np.zeros_like(V,dtype=float)
        for i,n in enumerate(names):
            w=W[:,i]; j=w>1e-4
            if j.any(): g,t=(s.G[n],s.T[n]) if n in s.G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
        return o/np.maximum(W.sum(1,keepdims=True),1e-6)
    def bone(s,n,P): return np.asarray(P,float)@s.G[n].T+s.T[n]
    # ---- things that come with a texture
    def wear(s,pkl,tris,tint=None,mask=0.0,tex=None,parts=None,boost=1.0,dark=1.0,plain=False):
        """A garment of the wardrobe. tint: linear colour its cloth gets instead of its own (its light and dark stay); mask 1: the material may recolour it; plain: whatever is printed or sewn on it in a lighter colour goes."""
        D=pickle.load(open(CLOTH+"out/%s.pkl"%pkl,"rb")); nm=tex or D["name"]; P=D["parts"] if parts is None else [D["parts"][i] for i in parts]; n=np.cumsum([0]+[len(p["V"]) for p in P]); V=np.vstack([p["V"] for p in P]); T=np.vstack([np.asarray(p["T"])+k for p,k in zip(P,n)]); U=np.vstack([np.asarray(p["UV"]) for p in P]); W=np.vstack([p["W"] for p in P]); s.parts.append(dict(kind="tex",name=nm,V=s.skin(V,W,D["names"]),T=T,U=U,tris=tris,tint=tint,mask=mask,boost=boost,dark=dark,plain=plain)); return s.parts[-1]
    # ---- things that are painted here
    def add(s,V,T,U,paint,tris=None,mask=0.0,A=None,boost=1.0,name="thing",smooth=True):
        """paint(a) -> linear colour, height in mm, roughness; a: dict of the points' own numbers: p (rest place, metres), u (UV in metres), and what A holds."""
        s.parts.append(dict(kind="paint",name=name,V=np.asarray(V,float),T=np.asarray(T),U=np.asarray(U,float),paint=paint,tris=tris,mask=mask,A=A if A is not None else np.asarray(V,float),boost=boost)); return s.parts[-1]
    def head(s,mix,skin,tris,paint=None,eyes=(0.055,0.030,0.016),boost=1.5,low=None):
        """A face mixed from the cast: {name: share}; the neck stays the body's own. skin: whose picture of the skin it wears."""
        base=np.load(HERE+"heads/%s.npz"%s.body); V=base["V"].copy(); T=base["T"]; J=base["head"]; tot=float(sum(mix.values())); s.eyem=J+sum(w/tot*(np.load(HERE+"heads/%s.npz"%n)["FACIAL_L_Eye"]-np.load(HERE+"heads/%s.npz"%n)["head"]) for n,w in mix.items()); C=np.zeros((len(T),3,3))
        for n,w in mix.items(): q=np.load(HERE+"heads/%s.npz"%n); C+=w/tot*(q["V"][q["T"]]-q["head"])
        acc=np.zeros_like(V); cnt=np.zeros(len(V)); np.add.at(acc,T.ravel(),C.reshape(-1,3)); np.add.at(cnt,T.ravel(),1); M=acc/np.maximum(cnt,1)[:,None]+J; k=ss(J[2]-0.055,J[2]+0.005,V[:,2])[:,None]; V=V*(1-k)+M*k; s.face_rest=V; mi=base["mi"]; n1=s.H("neck_01"); z0=n1[2]-0.020 if low is None else low; near=np.linalg.norm(V[:,:2]-n1[:2]-[0,-0.010],axis=1)<0.076
        g1,t1=s.G["head"],s.T["head"]; g0,t0=s.G["neck_01"],s.T["neck_01"]; w=ss(s.H("neck_01")[2]+0.01,J[2]+0.01,V[:,2])[:,None]; P=(V@g1.T+t1)*w+(V@g0.T+t0)*(1-w); s.face=P
        sk=(mi==0)&(V[T][:,:,2].min(1)>z0)&((V[T][:,:,2].min(1)>J[2]-0.068)|near[T].all(1)); s.parts.append(dict(kind="tex",name="Skin_"+skin,V=P,T=T[sk],U=base["U"][sk],tris=tris,tint=None,mask=0.0,boost=boost,dark=1.0,paint=paint,rest=V,flat_n=True)); s.eye=[]
        for m,nm in((3,"L"),(4,"R")):
            q=mi==m; Tq=T[q]; c=V[np.unique(Tq)].mean(0); f=nrm(np.array([0,-1.0,0])); Tq=Tq[((V[Tq].mean(1)-c)@f)>0.0035]; u,i=np.unique(Tq,return_inverse=True); E=V[u]; ang=np.degrees(np.arccos(np.clip(((E-c)/np.linalg.norm(E-c,axis=1,keepdims=True))@f,-1,1))); s.eye.append(P[u].mean(0)); iris=np.float32(eyes)
            def look(a,iris=iris): r=a["ang"]; col=np.float32([0.46,0.40,0.36])[None]*np.ones((len(r),1)); w_=ss(33,29,r)[:,None]; col=col*(1-w_)+iris*(0.75+0.6*ss(12,28,r))[:,None]*w_; ring=(np.exp(-((r-29.5)/3.0)**2))[:,None]; col=col*(1-0.75*ring); pu=ss(13.5,11,r)[:,None]; col=col*(1-pu)+0.004*pu; return col,0*r,np.full(len(r),0.18)
            s.add(P[u],i.reshape(-1,3),(E[i.reshape(-1,3)][:,:,[0,2]]-c[[0,2]]),look,tris=110,A=dict(ang=ang),boost=2.2,name="eye")
        return s
    def hands(s,which="lr",paint=None,tris=420,cut=0.020):
        """The body's own hands as they hold what they hold; paint: gloves or skin."""
        b=s.b; V=s.skin(b.V,b.W,b.names)
        for sd in which:
            sg=1 if sd=="l" else -1; hd=b.h("hand_"+sd); el=b.h("lowerarm_"+sd); f=nrm(hd-el); m=(b.V[:,0]*sg>0)&(b.hand|b.fore)&(((b.V-hd)@f)>-cut-0.05); T=b.T[m[b.T].all(1)]; u,i=np.unique(T,return_inverse=True); T=i.reshape(-1,3); R=b.V[u]; q=R-hd; e1=nrm(np.cross(f,Y_)); U=np.stack([q@f,q@e1],1); lab=(b.N[u]@e1>0); s.add(V[u],T,U[T]+np.where(lab[T].mean(1)>0.5,0.0,0.4)[:,None,None],paint,tris=tris,A=dict(p=R,along=q@f),name="hand_"+sd,boost=1.1)
        return s

# ------------------------------------------------ surfaces made here
def shell(vols,size=0.0085,smooth=10):
    """A closed skin round volumes (V,F), as shell.py makes the cloth: quads."""
    import shell as sh; return sh.voxels(vols,size,smooth)
def cutopen(v,F,edge): import shell as sh; return sh.trim(v,F,edge,np.ones(len(v),bool))
def triq(F): return np.array([t for f in F for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))])
def flat(v,F,label):
    """UV in metres for quads F, cut between faces of different label."""
    import dress; F=[tuple(int(i) for i in dict.fromkeys(f)) for f in F]; UV=dress.unwrap(v,F,np.asarray(label)); return np.array([[u[i] for i in t] for f,u in zip(F,UV) for t in (((0,1,2),(0,2,3)) if len(f)==4 else ((0,1,2),))],float)
def outward(V,T,c): n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); return T[:,::-1] if (n*(V[T].mean(1)-c)).sum()<0 else T
def grid(R,U,closed=False):
    m,n=R.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); q=(i*n+j).ravel(); T=np.concatenate([np.stack([q,q+1,q+n+1],1),np.stack([q,q+n+1,q+n],1)]); V=R.reshape(-1,3); k=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)>1e-13; T=T[k]; return V,T,np.asarray(U,float).reshape(-1,2)[T]
def skull(s,off):
    """The head's skin moved outwards by off(V), closed below, for hats and hoods."""
    b=s.b; import shell as sh; base=np.load(HERE+"heads/%s.npz"%s.body); V=s.face_rest; T=base["T"][base["mi"]==0]; i,inv=weld(V); V=V[i]; T=inv[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,2]!=T[:,0])]; u,j=np.unique(T,return_inverse=True); V=V[u]; T=j.reshape(-1,3); N=vnormals(V,T); 
    if (N*(V-V.mean(0))).sum()<0: T=T[:,::-1]; N=-N
    return b.closed(V+N*off(V,N)[:,None],T)
def tuck(s,P,gap=0.004,top=0.075):
    """Points round the neck go inside whatever collar stands there."""
    c=[p for p in s.parts if p["kind"]=="tex" and not p["name"].startswith("Skin") and p["mask"]>0]; n=np.cumsum([0]+[len(p["V"]) for p in c]); B=tree(np.vstack([p["V"] for p in c]),np.vstack([p["T"]+k for p,k in zip(c,n)])); a=s.bone("neck_01",s.H("neck_01")[None])[0]; b_=s.bone("head",s.H("head")[None])[0]; P=P.copy()
    for i,q in enumerate(P):
        if q[2]>b_[2]+top or q[2]<a[2]-0.16: continue
        t=np.clip((q[2]-a[2])/(b_[2]-a[2]),-0.6,1.0); o=a+(b_-a)*t; o[2]=q[2]; d=q-o; r=np.linalg.norm(d)
        if r<1e-4: continue
        h=B.ray_cast(vec(o),vec(d/r),r+gap)
        if h[0] is not None: P[i]=o+d/r*max(h[3]-gap,0.045)
    return P
# ------------------------------------------------ heads: hats, hoods, hair
def on_head(s,v,z0=None,z1=None):
    """Rest place to where the head holds it; below the jaw it goes over to the neck."""
    J=s.H("head")[2]; w=ss((s.H("neck_01")[2]+0.01) if z0 is None else z0,(J+0.01) if z1 is None else z1,v[:,2])[:,None]; return s.bone("head",v)*w+s.bone("neck_01",v)*(1-w)
def eye_level(s): return (s.eyem if hasattr(s,"eyem") else np.load(HERE+"heads/%s.npz"%s.body)["FACIAL_L_Eye"])*[0,1,1]
def ell(c,r,n=20,m=12):
    V=[];F=[]
    for i in range(m+1):
        a=np.pi*(i/m-0.5)
        for j in range(n): b_=2*np.pi*j/n; V.append((c[0]+r[0]*np.cos(a)*np.cos(b_),c[1]+r[1]*np.cos(a)*np.sin(b_),c[2]+r[2]*np.sin(a)))
    for i in range(m):
        for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    return np.array(V),F
def hood(s,paint,tris=1000,room=0.026,mask=1.0,wide=0.080,up=0.092,down=0.108,brim=0.030,seed=3):
    """A hood that is up: round the head with room in it, its brim before the forehead, closed under the chin, its foot on the shoulders of the jacket."""
    e=eye_level(s); n0=s.H("neck_01"); base=skull(s,lambda V,N: room+0.012*np.clip(N[:,2],0,1)+0.010*np.clip(N[:,1],0,1)); V,T=base; low=n0[2]-0.030; k=V[T][:,:,2].min(1)>low-0.055; c=e+[0,-0.012,0.052]
    v,F=shell([(V,[tuple(t) for t in T]),ell(c,(wide+0.006,0.034+brim,0.050))],0.0088,14); yh=s.H("head")[1]
    def edge(p):
        o=np.where(p[:,1]<yh-0.020,(np.hypot(p[:,0]/wide,(p[:,2]-(e[2]-0.006))/np.where(p[:,2]>e[2]-0.006,up,down))-1)*0.080,9.0); return np.minimum(o,p[:,2]-(low+0.030*np.clip((p[:,1]-n0[1])/0.08,-0.6,1)))
    v,F=cutopen(v,F,edge); u=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[u]=np.arange(len(u)); v=v[u]; F=[tuple(int(r[i]) for i in f) for f in F]; T=triq(F); T,F=toothless(T,F); v=even(v,T,30); N=vnormals(v,T); N=N if (N*(v-v.mean(0))).sum()>0 else -N; mm=v*1000+seed*131; back=ss(yh-0.03,yh+0.07,v[:,1]); lowk=ss(e[2]+0.02,n0[2]+0.03,v[:,2])
    v=v+N*((0.0050*noise(mm/64)+0.0026*noise(mm/26+4)+0.0045*back*np.sin(v[:,2]*2*np.pi/0.058+2.2*noise(mm/70))*lowk)[:,None]); v[:,2]-=0.006*back*lowk; az=np.arctan2(v[:,0],-(v[:,1]-yh)); T=triq(F); U=flat(v,F,[int(v[list(f)][:,0].mean()>0) for f in F]); T=outward(v,T,v.mean(0)); 
    U=flat_match(v,F,T,U); p=s.add(tuck(s,on_head(s,v)),T,U,paint,tris=tris,mask=mask,A=dict(p=v,az=az),name="hood"); p["rim"]=True; return p
def flat_match(v,F,T,U):
    """The corners of U in the order the triangles have after they were turned round."""
    T0=triq(F); return U if (T0==T).all() else U[:,::-1]
def cap(s,paint,rim=0.040,slope=0.30,off=0.0085,fold=0.0045,band=0.044,slouch=0.010,tris=700,mask=1.0,pom=0.0,name="cap",seed=5):
    """A knitted hat: over the ears, a turned-up band, the top a little too long."""
    e=eye_level(s); yf=e[1]-0.012; zr=lambda y: e[2]+rim-(y-yf)*slope
    base=skull(s,lambda V,N: off+0.004*np.clip(N[:,2],0,1)+slouch*ss(0.02,0.11,V[:,2]-zr(V[:,1]))*np.clip(0.35+0.65*N[:,1]+0.4*N[:,2],0,1)); vols=[(base[0],[tuple(t) for t in base[1]])]
    if pom>0: vols.append(ell(np.array([0,s.H("head")[1]+0.022,base[0][:,2].max()+pom*0.72]),(pom,pom,pom*0.92)))
    v,F=shell(vols,0.0075,9); v,F=cutopen(v,F,lambda p: p[:,2]-zr(p[:,1])); u=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[u]=np.arange(len(u)); v=v[u]; F=[tuple(int(r[i]) for i in f) for f in F]; T=triq(F); N=vnormals(v,T); N=N if (N*(v-v.mean(0))).sum()>0 else -N; h=v[:,2]-zr(v[:,1]); mm=v*1000+seed*77
    v=v+N*(fold*ss(band+0.004,band-0.004,h)+0.0022*noise(mm/38)*ss(band,band+0.03,h))[:,None]; yh=s.H("head")[1]; az=np.arctan2(v[:,0],-(v[:,1]-yh)); U=flat(v,F,[int(v[list(f)][:,0].mean()>0) for f in F]); T1=outward(v,T,v.mean(0)-[0,0,0.05]); U=flat_match(v,F,T1,U); return s.add(on_head(s,v),T1,U,paint,tris=tris,mask=mask,A=dict(p=v,az=az,h=h),name=name)
def bob(s,paint,length=0.085,off=0.013,az=(58,302),top=0.055,tris=900,seed=9,curl=0.010,part=0.0045,mask=0.0,cols=72,rows=16,name="locks"):
    """Hair of some length as one mass: it hangs straight down from where the head is widest, clump beside clump, and lies on whatever is in its way."""
    e=eye_level(s); yh=s.H("head")[1]+0.004; b0,b1=skull(s,lambda V,N: 0*V[:,0]); S=tree(b0,b1); A_=np.radians(np.linspace(az[0],az[1],cols)); Z=np.linspace(e[2]+top,e[2]-length,rows); r=np.zeros((rows,cols))
    for i,z in enumerate(Z):
        for j,a in enumerate(A_): d=np.array([np.sin(a),-np.cos(a),0]); h=S.ray_cast(vec(np.array([0,yh,z])+d*0.30),vec(-d),0.30); r[i,j]=0.30-h[3] if h[0] is not None else 0.0
    r=np.maximum.accumulate(r,0); r=cv2.GaussianBlur(r.astype(np.float32),(0,0),1.0).astype(float); t=np.linspace(0,1,rows)[:,None]; cl=noise(np.stack([np.broadcast_to(A_[None]*9.0,r.shape),np.broadcast_to(t*1.3,r.shape),np.full(r.shape,seed*1.0)],-1).reshape(-1,3)).reshape(r.shape); fine=noise(np.stack([np.broadcast_to(A_[None]*26.0,r.shape),np.broadcast_to(t*1.8,r.shape),np.full(r.shape,seed+5.0)],-1).reshape(-1,3)).reshape(r.shape); e_=np.minimum(np.linspace(0,1,cols),np.linspace(1,0,cols))[None]; r=r+off*ss(0,0.06,e_)*(0.75+0.25*t)+part*cl*ss(0.1,0.6,t)+0.0018*fine-curl*ss(0.70,1.0,t)**2+0.001; zz=Z[:,None]-0.010*np.abs(cl)*t
    P=np.stack([r*np.sin(A_)[None],yh-r*np.cos(A_)[None],np.broadcast_to(zz,r.shape)],-1); W=on_head(s,P.reshape(-1,3),z0=e[2]-0.16,z1=e[2]-0.05).reshape(P.shape); body=[(p["V"],p["T"]) for p in s.parts if p["name"] not in("eye","cap")]; nb=np.cumsum([0]+[len(v) for v,_ in body]); BT=tree(np.vstack([v for v,_ in body]),np.vstack([q+k for (_,q),k in zip(body,nb)])); ax=s.bone("head",np.array([[0,yh,e[2]-0.05]]))[0]
    for i in range(rows):
        for j in range(cols):
            q=W[i,j]; d=q-ax; d[2]=0; l=np.linalg.norm(d); d/=max(l,1e-6); h=BT.ray_cast(vec(q+d*0.16),vec(-d),0.16+0.02)                                       # out of collar, scarf and shoulder
            if h[0] is not None and h[3]<0.16+0.004: W[i,j]=q+d*min(0.16+0.006-h[3],0.05 if i<rows*0.5 else 0.12)
    W[:,:,0]=cv2.GaussianBlur(W[:,:,0].astype(np.float32),(0,0),0.7); W[:,:,1]=cv2.GaussianBlur(W[:,:,1].astype(np.float32),(0,0),0.7); d=W[-1]-ax; d[:,2]=0; d/=np.linalg.norm(d,axis=1,keepdims=True); W=np.concatenate([W,(W[-1]-d*0.014-[0,0,0.004])[None],(W[-2]-d*0.022)[None]]); y=np.concatenate([Z[0]-Z,[Z[0]-Z[-1]+0.012,Z[0]-Z[-1]+0.030]]); V,T,U=grid(W,np.stack(np.meshgrid(A_*0.095,-y),-1)); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); o=V[T].mean(1)-ax; o[:,2]=0; fl=(n*o).sum()<0; T,U=(T[:,::-1],U[:,::-1]) if fl else (T,U)
    return s.add(V,T,U,paint,tris=tris,mask=mask,A=dict(az=np.tile(A_,rows+2),y=np.repeat(y,cols),p=V),name=name,boost=0.9)
def flatcap(s,paint,tris=760,mask=0.0):
    """The cap of an old man: flat, pulled down in front onto its peak."""
    e=eye_level(s); yh=s.H("head")[1]; yf=e[1]-0.012; zr=lambda y: e[2]+0.047-(y-yf)*0.17; b=skull(s,lambda V,N: 0.0085); M=rot(X_,13); q0,F0=ell((0,0,0),(0.080,0.056,0.0085),28,8); pk=(q0@M.T+[0,yf-0.016,e[2]+0.054],F0); q1,F1=ell((0,0,0),(0.106,0.136,0.030),28,10); M=rot(X_,9); top=(q1@M.T+[0,yh-0.030,e[2]+0.098],F1); v,F=shell([(b[0],[tuple(t) for t in b[1]]),top,pk],0.0066,7); v,F=cutopen(v,F,lambda p: np.where(p[:,1]<yf+0.004,9.0,p[:,2]-zr(p[:,1]))); u=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[u]=np.arange(len(u)); v=v[u]; F=[tuple(int(r[i]) for i in f) for f in F]; T=triq(F); az=np.arctan2(v[:,0],-(v[:,1]-yh)); U=flat(v,F,[int(v[list(f)][:,2].mean()>e[2]+0.092) for f in F]); T1=outward(v,T,v.mean(0)-[0,-0.01,0.03]); U=flat_match(v,F,T1,U); return s.add(on_head(s,v),T1,U,paint,tris=tris,mask=mask,A=dict(p=v,az=az),name="cap")
def capsule(a,b_,ra,rb,n=14,m=5):
    """A sausage from a to b, for the voxels."""
    a,b_=np.array(a,float),np.array(b_,float); t=nrm(b_-a); u=nrm(np.cross(t,[0.31,0.77,0.55])); w=np.cross(t,u); R=[]; g=np.linspace(0,2*np.pi,n,endpoint=False)
    for q in np.linspace(-np.pi/2,0,m): R.append(a+t*ra*np.sin(q)+ra*np.cos(q)*(np.cos(g)[:,None]*u+np.sin(g)[:,None]*w)*1.0)
    for q in np.linspace(0,np.pi/2,m): R.append(b_+t*rb*np.sin(q)+rb*np.cos(q)*(np.cos(g)[:,None]*u+np.sin(g)[:,None]*w))
    V=np.vstack(R); k=len(R); return V,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]
def child(s,suit,fur,boots,seat,lean,tris=2300):
    """Three years old, asleep on his arm: a quilted overall with the hood up, the face in his neck, an arm round it, the boots hang down before his hip. seat: where it sits; lean: where its head rests."""
    a=np.array(seat,float); h=np.array(lean,float); up=nrm(h-a); sh=a+up*0.255; out=nrm(np.array([1.0,-0.25,0.0])); fw=np.array([0,-1.0,0]); L=[capsule(a+up*0.045,sh-up*0.025,0.112,0.098),capsule(sh,h-up*0.03,0.060,0.062)]
    kn=[a+fw*0.175+out*0.045-Z_*0.035,a+fw*0.185-out*0.050-Z_*0.030]; ft=[kn[0]-Z_*0.185+out*0.012+fw*0.010,kn[1]-Z_*0.180-out*0.004+fw*0.016]
    for k,f,sg in zip(kn,ft,(1,-1)): L+= [capsule(a+out*0.045*sg+up*0.010,k,0.070,0.062),capsule(k,f,0.060,0.050)]
    nk=s.bone("neck_01",s.H("neck_01")[None])[0]; e1=sh+out*0.115+np.array([0,0.055,-0.03]); L+= [capsule(sh+out*0.070,e1,0.050,0.044),capsule(e1,nk+np.array([0.045,0.098,0.030]),0.044,0.036),capsule(sh-out*0.060+fw*0.03,sh-out*0.105+fw*0.085-Z_*0.06,0.048,0.040)]
    v,F=shell(L,0.0105,6); T=triq(F); N=vnormals(v,T); N=N if (N*(v-v.mean(0))).sum()>0 else -N; q=(v-a)@up; seam=np.abs(((q/0.062)%1)-0.5)*2; v=v+N*(0.0062*np.sqrt(np.clip(1-seam**2,0,1))+0.0030*noise(v*1000/22))[:,None]; U=flat(v,F,[int((v[list(f)].mean(0)-a)@out>0)+2*int((v[list(f)].mean(0)-a)@up<0.0) for f in F]); T1=outward(v,T,v.mean(0)); U=flat_match(v,F,T1,U); s.add(v,T1,U,suit,tris=int(tris*0.60),A=dict(q=q,p=v),name="child")
    face=nrm(np.array([-0.80,0.55,-0.10])); c=h+up*0.012; H_=[ell((0,0,0),(0.092,0.102,0.112),24,14)]; e2=nrm(np.cross(Z_,face)); M=np.column_stack([e2,-face,np.cross(e2,-face)]); V0=H_[0][0]@M.T+c; v,F=shell([(V0,H_[0][1]),capsule(sh+up*0.01,h-up*0.02,0.075,0.080)],0.0100,6); T=triq(F); N=vnormals(v,T); N=N if (N*(v-v.mean(0))).sum()>0 else -N; v=v+N*(0.0035*noise(v*1000/40)+0.0020*noise(v*1000/16))[:,None]; U=flat(v,F,[int((v[list(f)].mean(0)-c)@e2>0) for f in F]); T1=outward(v,T,v.mean(0)); U=flat_match(v,F,T1,U); s.add(v,T1,U,suit,tris=int(tris*0.18),A=dict(q=np.full(len(v),0.031),p=v),name="child")
    g=np.linspace(0,2*np.pi,25); t=np.linspace(0,2*np.pi,9); cr=c+face*0.052; R=np.array([[cr+(np.cos(x)*e2*0.082+np.sin(x)*np.cross(face,e2)*0.092)*(1+0.24*np.cos(y))+face*0.024*np.sin(y) for x in g] for y in t]); V,T,U=grid(R,np.stack(np.meshgrid(g*0.085,t*0.022),-1)); s.add(V,outward(V,T,cr),U,fur,A=dict(p=V),tris=300,name="child")
    for f,k in zip(ft,kn): d=nrm(fw+out*0.12); v,F=shell([capsule(f+Z_*0.035,f-Z_*0.030,0.048,0.044),capsule(f-Z_*0.040-d*0.012,f-Z_*0.045+d*0.062,0.040,0.036)],0.0085,4); T=triq(F); U=flat(v,F,[int((v[list(q)].mean(0)-f)@out>0) for q in F]); T1=outward(v,T,v.mean(0)); s.add(v,T1,flat_match(v,F,T1,U),boots,tris=int(tris*0.075),A=dict(p=v),name="child")
def crop(s,paint,tris=620,off=0.0055,line=((0,0.062),(40,0.056),(62,0.034),(78,0.004),(92,0.020),(112,0.012),(132,-0.022),(158,-0.058),(180,-0.064)),seed=8,mask=0.0,wave=0.0012):
    """Short hair: a cap of it that ends in the hairline. line: azimuth in degrees, height over the eyes."""
    e=eye_level(s); yh=s.H("head")[1]; az_=lambda p: np.degrees(np.abs(np.arctan2(p[:,0],-(p[:,1]-yh-0.004)))); ln=np.array(line,float); hl=lambda p: p[:,2]-(e[2]+np.interp(az_(p),ln[:,0],ln[:,1])); base=skull(s,lambda V,N: 0.0012+off*ss(-0.004,0.030,hl(V))); v,F=shell([(base[0],[tuple(t) for t in base[1]])],0.0070,5); v,F=cutopen(v,F,hl); u=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[u]=np.arange(len(u)); v=v[u]; F=[tuple(int(r[i]) for i in f) for f in F]; T=triq(F); N=vnormals(v,T); N=N if (N*(v-v.mean(0))).sum()>0 else -N; az=np.arctan2(v[:,0],-(v[:,1]-yh)); h=hl(v); v=v+N*(wave*noise(np.column_stack([az*14,v[:,2]*40,v[:,1]*30])+seed)*ss(0,0.02,h))[:,None]
    U=flat(v,F,[int(v[list(f)][:,0].mean()>0) for f in F]); T1=outward(v,T,v.mean(0)-[0,0,0.05]); U=flat_match(v,F,T1,U); return s.add(on_head(s,v),T1,U,paint,tris=tris,mask=mask,A=dict(p=v,az=az,h=h),name="cap")
def locks(s,paint,n=90,length=(0.06,0.09),z=(0.0,0.05),az=(35,325),lift=0.006,width=0.011,segs=5,curl=0.25,fall=1.0,seed=2,part=None,top=False):
    """Hair as flat locks that begin on the head and fall. az: from where to where round the head, 0 the face, 180 the nape; z: between which heights over the eyes they begin."""
    rng=np.random.default_rng(seed); e=eye_level(s); base=skull(s,lambda V,N: 0*V[:,0]); S=tree(base[0],base[1]); c=np.array([0,s.H("head")[1]+0.004,e[2]+0.012]); Vs,Ts,Us,Ps,Ks=[],[],[],[],[]; q0=0
    body=[(p["V"],p["T"]) for p in s.parts if p["name"] not in("eye",)]; nb=np.cumsum([0]+[len(v) for v,_ in body]); BT=tree(np.vstack([v for v,_ in body]),np.vstack([t+k for (_,t),k in zip(body,nb)])); 
    for i in range(n):
        a=np.radians(rng.uniform(*az)); h=e[2]+rng.uniform(*z); d=np.array([np.sin(a),-np.cos(a),0.0]); o=np.array([0,c[1],h]); hit=S.ray_cast(vec(o+d*0.25),vec(-d),0.3)
        if hit[0] is None: continue
        p=np.array(hit[0])+d*lift*0.6; nl=d; L=rng.uniform(*length); wd=width*rng.uniform(0.7,1.25); p=s.bone("head",p[None])[0]; nl=nrm(s.G["head"]@nl); vel=nrm(np.array([0,0,-1.0])*fall+nl*0.35); P_=[p]; N_=[nl]
        for k in range(segs):
            vel=nrm(vel+np.array([0,0,-0.55])*fall-nl*curl*(k/segs)**2+rng.normal(size=3)*0.05); q=P_[-1]+vel*L/segs; f=BT.find_nearest(vec(q),0.05)
            if f[0] is not None:
                g=np.array(f[0]); m_=np.array(f[1]); sd=(q-g)@m_
                if sd<lift: q=q+m_*(lift*rng.uniform(0.8,1.5)-sd); nl=nrm(nl*0.4+m_*0.6)
            P_.append(q); N_.append(nl)
        P_=np.array(P_); N_=np.array(N_); t=np.gradient(P_,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); sd_=np.cross(t,N_); sd_/=np.maximum(np.linalg.norm(sd_,axis=1,keepdims=True),1e-9); w_=wd*np.interp(np.linspace(0,1,segs+1),[0,0.2,0.7,1.0],[0.7,1.0,0.85,0.22])[:,None]; bul=np.cross(sd_,t); bul*=np.sign((bul*N_).sum(1,keepdims=True)); R=np.stack([P_-sd_*w_,P_+bul*wd*0.30,P_+sd_*w_],1); y=np.linspace(0,L,segs+1); U=np.stack([np.broadcast_to(np.array([-1.0,0,1.0])[None]*wd,(segs+1,3)),np.broadcast_to(y[:,None],(segs+1,3))],2)
        V,T,Uc=grid(R,U); nn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); 
        if (nn*np.repeat(N_,3,0)[T[:,0]]).sum()<0: T,Uc=T[:,::-1],Uc[:,::-1]
        Vs.append(V); Ts.append(T+q0); Us.append(Uc); Ps.append(np.column_stack([np.tile([-1.0,0,1.0],segs+1)*wd,np.repeat(y,3),np.full(len(V),rng.random())])); q0+=len(V)
    A=np.vstack(Ps); return s.add(np.vstack(Vs),np.vstack(Ts),np.vstack(Us),paint,tris=None,A=dict(x=A[:,0],y=A[:,1],r=A[:,2],p=np.vstack(Vs)),name="locks",boost=0.55)
def level_hem(p,n=60,slack=0.006):
    """No corner of a coat hangs lower than the hem beside it."""
    V=p["V"]; c=V[:,:2].mean(0); az=np.arctan2(V[:,0]-c[0],V[:,1]-c[1]); i=((az+np.pi)/(2*np.pi)*n).astype(int)%n; lo=np.array([V[i==k,2].min() if (i==k).any() else np.nan for k in range(n)]); body=np.nanmedian(lo); lo=np.where(np.abs(lo-body)<0.16,lo,body); w=np.array([np.median(np.take(lo,range(k-11,k+12),mode="wrap")) for k in range(n)]); h=w[i]-slack; m=(V[:,2]<h)&(V[:,2]>body-0.16); p["V"]=V.copy(); p["V"][m,2]=h[m]+(V[m,2]-h[m])*0.08; print("   hem",round(float(body),3),"raised",int(m.sum())); return p
# ------------------------------------------------ what they carry
def tube(P,r,seg=8,cap_=True):
    P=np.asarray(P,float); n=len(P); r=np.ones(n)*r; t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); a=nrm(np.cross(t[0],[0.31,0.77,0.55])); g=np.linspace(0,2*np.pi,seg+1); R=[]
    for i in range(n): a=nrm(a-(a@t[i])*t[i]); b_=np.cross(t[i],a); R.append(P[i]+r[i]*(np.cos(g)[:,None]*a+np.sin(g)[:,None]*b_))
    if cap_: R=[np.repeat(P[:1],seg+1,0)]+R+[np.repeat(P[-1:],seg+1,0)]; P2=np.concatenate([P[:1],P,P[-1:]])
    else: P2=P
    y=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P2,axis=0),axis=1))]); y[1]+=0.004*cap_; V,T,U=grid(np.array(R),np.stack(np.meshgrid(g*max(r),y),-1)); T2=T; nn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); c=np.repeat(P2,seg+1,0)[T].mean(1); fl=(nn*(V[T].mean(1)-c)).sum()<0; return V,(T[:,::-1] if fl else T),(U[:,::-1] if fl else U)
def fist(s,sd,along=0.078,into=0.031):
    """Where the middle of a stick lies in the closed hand, and the way it points (towards the forefinger)."""
    H=s.H; h=H("hand_"+sd); F0=nrm(H("middle_01_"+sd)-h); T0=H("index_01_"+sd)-H("pinky_01_"+sd); T0=nrm(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(H("index_03_"+sd)-H("index_01_"+sd))>0 else -P0; g=s.G["hand_"+sd]; return s.bone("hand_"+sd,(h+F0*along+P0*into)[None])[0],g@T0,g@P0,g@F0
def umbrella(s,sd,paint,metal,R=0.50,deep=0.15,shaft=0.60,below=0.10,lean=None,mask=0.0):
    c,m,_,_=fist(s,sd); m=nrm(m if lean is None else lean); top=c+m*shaft; a=nrm(np.cross(m,Y_)); b_=np.cross(m,a); ng=8; nt=32; nr=6; g=np.linspace(0,2*np.pi,nt+1); rh=np.linspace(0,1,nr+1)**0.9; W=[]
    for r_ in rh:
        sag=np.sin(g*ng/2)**2; rr=R*r_*(1-0.055*sag*r_**2); z=-deep*(r_**1.9)-0.020*r_*(1-r_)*2+0.014*sag*r_*(1-0.5*r_); W.append(top+rr[:,None]*(np.cos(g)[:,None]*a+np.sin(g)[:,None]*b_)+z[:,None]*m)
    W=np.array(W); U=np.stack([rh[:,None]*R*np.cos(g)[None],rh[:,None]*R*np.sin(g)[None]],-1); V,T,U=grid(W,U); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); fl=(n@m).sum()<0; T,U=(T[:,::-1],U[:,::-1]) if fl else (T,U)
    s.add(V,T,U,paint,tris=None,mask=mask,A=dict(r=np.repeat(rh,nt+1),g=np.tile(g,nr+1),p=V),name="canopy",boost=0.7); V,T,U=tube([c-m*below,c+m*0.1,top-m*0.004,top+m*0.045],[0.0050,0.0050,0.0045,0.0025],7); s.add(V,T,U,metal,A=dict(p=V),name="shaft",boost=0.6); V,T,U=tube([c-m*(below-0.012),c-m*(below+0.045)],[0.0125,0.0135],9); s.add(V,T,U,lambda q: (np.float32([0.030,0.017,0.010])[None]*np.ones((len(q["p"]),1)),0*q["p"][:,0],np.full(len(q["p"]),0.45)),A=dict(p=V),name="grip",boost=0.7)
    hub=top-m*0.17
    for i in range(ng): t=2*np.pi*i/ng; d=np.cos(t)*a+np.sin(t)*b_; V,T,U=tube([hub,top+d*R*0.52-m*(deep*0.52**1.9+0.012)],0.0022,3,False); s.add(V,T,U,metal,A=dict(p=V),name="rib",boost=0.4)
def bag(s,sd,paint,size=(0.155,0.060,0.36),mask=0.0,drop=0.115,seed=4,yaw=0.0,name="bag"):
    """A carrier bag that hangs from the hand: two loops, gathered at the top, whatever is in it pushes at its sides."""
    c,m,pl,fw=fist(s,sd,0.080,0.022); rng=np.random.default_rng(seed); a=nrm(np.array([fw[0],fw[1],0.0])+1e-6); a=rot(Z_,yaw)@a; a=nrm(np.array([0,-1.0,0])*0.9+a*0.3); b_=np.cross(Z_,a); top=c-Z_*drop; n=28; g=np.linspace(0,2*np.pi,n+1); prof=[(0.0,0.44,0.14),(0.05,0.68,0.34),(0.13,0.86,0.66),(0.27,0.95,0.92),(0.46,1.0,1.04),(0.66,1.01,1.08),(0.83,0.98,1.02),(0.94,0.93,0.88),(1.0,0.82,0.70),(1.004,0.0,0.0)]; R=[]
    for h,x,y in prof:
        co,si=np.cos(g),np.sin(g); q=0.48; px=np.sign(co)*np.abs(co)**q*size[0]*x; py=np.sign(si)*np.abs(si)**q*size[1]*y; P=top-Z_*size[2]*h+px[:,None]*a+py[:,None]*b_; mm=np.column_stack([px*1000,py*1000,np.full(n+1,h*size[2]*1000)])+seed*91; k=np.sin(np.pi*min(h+0.05,1.0)); P=P+(px[:,None]*a+py[:,None]*b_)*(0.045*noise(mm/75)+0.040*noise(mm/26+3))[:,None]*k; P[-1]=P[0]; R.append(P)
    R=np.array(R); y=np.array([p[0]*size[2] for p in prof]); y[-1]=size[2]+size[0]*0.6; U=np.stack(np.meshgrid(g/(2*np.pi)*2.6*(size[0]+size[1]),y),-1); V,T,U=grid(R,U); T1=outward(V,T,V.mean(0)); U=U if (T1==T).all() else U[:,::-1]; s.add(V,T1,U,paint,A=dict(h=np.repeat([p[0] for p in prof],n+1),g=np.tile(g,len(prof)),p=V),mask=mask,name=name,boost=0.8)
    for e_ in(1,-1):
        L=[top+a*size[0]*0.24-Z_*0.006+b_*0.004*e_,top+a*size[0]*0.12+Z_*drop*0.62+b_*0.006*e_,c+b_*0.004*e_+a*0.012-Z_*0.010,c+b_*0.004*e_-a*0.012-Z_*0.010,top-a*size[0]*0.12+Z_*drop*0.62+b_*0.006*e_,top-a*size[0]*0.24-Z_*0.006+b_*0.004*e_]; V,T,U=tube(L,0.0042,4,False); s.add(V,T,U,paint,A=dict(h=np.zeros(len(V)),g=np.zeros(len(V)),p=V),mask=mask,name="loop",boost=0.5)
# ------------------------------------------------ thinning, painting, writing
def rim_of(T): e=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); u,n=np.unique(e,axis=0,return_counts=True); return u[n==1]
def toothless(T,F,rounds=3):
    """Faces that hang on the rim by one edge only go. T: triangles of the faces F."""
    for _ in range(rounds):
        r=np.unique(rim_of(T)); on=np.zeros(max(int(max(max(f) for f in F))+1,1),bool); on[r]=True; F=[f for f in F if sum(on[i] for i in f)<len(f)]; T=triq(F)
    return T,F
def even(v,T,rounds=8,w=0.5):
    """The open rims of a surface as calm lines."""
    r=rim_of(T); n=len(v); 
    for _ in range(rounds): a=np.zeros((n,3)); c=np.zeros(n); np.add.at(a,r[:,0],v[r[:,1]]); np.add.at(a,r[:,1],v[r[:,0]]); np.add.at(c,r.ravel(),1); k=c==2; v=v.copy(); v[k]=v[k]*(1-w)+w*a[k]/2
    return v
def decimate(V,T,C,ratio,hold):
    """gt.decimate, but the points in hold go last."""
    import bpy; from mathutils import Vector as _; gt.mk.clear(); me=bpy.data.meshes.new("d"); me.vertices.add(len(V)); me.vertices.foreach_set("co",(V*100).ravel().astype(np.float32)); n=len(T); me.loops.add(3*n); me.loops.foreach_set("vertex_index",T.ravel().astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start",np.arange(0,3*n,3,dtype=np.int32)); me.update(calc_edges=True)
    l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",C.reshape(-1,2).astype(np.float32).ravel()); ob=bpy.data.objects.new("d",me); bpy.context.scene.collection.objects.link(ob); g=ob.vertex_groups.new(name="g"); g.add(list(range(len(V))),1.0,"REPLACE"); g.add([int(i) for i in hold],0.05,"REPLACE"); m=ob.modifiers.new("d","DECIMATE"); m.ratio=ratio; m.use_collapse_triangulate=True; m.vertex_group="g"; m.vertex_group_factor=60.0
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); q=e.to_mesh(); v=np.zeros(len(q.vertices)*3,np.float32); q.vertices.foreach_get("co",v); t=np.zeros(len(q.loops),np.int32); q.loops.foreach_get("vertex_index",t); u=np.zeros(len(q.loops)*2,np.float32); q.uv_layers[0].data.foreach_get("uv",u); e.to_mesh_clear(); return v.reshape(-1,3).astype(float)/100,t.reshape(-1,3),u.reshape(-1,3,2).astype(float)
def thin(p,ratio):
    V,T,U=p["V"],p["T"],p["U"]
    if ratio>=0.97: return
    v,t,c=gt.decimate(V,T,U,float(ratio)) if not p.get("rim") else decimate(V,T,U,float(ratio),np.unique(rim_of(T))); d,j=cKDTree(V).query(v,k=1 if len(V)<4 else 3); w=1/(d+1e-6) if np.ndim(d)>1 else None; w=w/w.sum(1,keepdims=True) if w is not None else None
    f=lambda A: (np.einsum("nk,nk...->n...",w,A[j]) if w is not None else A[j]) if isinstance(A,np.ndarray) else {k:f(x) for k,x in A.items()}
    for k in("A","rest"):
        if k in p: p[k]=f(p[k])
    p["V"],p["T"],p["U"]=v,np.asarray(t),np.asarray(c)
def fib(n): i=np.arange(n)+0.5; z=1-2*i/n; r=np.sqrt(1-z*z); a=np.pi*(1+5**0.5)*i; return np.column_stack([r*np.cos(a),r*np.sin(a),z])
DIRS=fib(64)
def light(P,N,B,far=0.55,off=0.004):
    """Share of the sky each point sees over its own surface."""
    o=np.zeros(len(P)); dn=N@DIRS.T
    for i in range(len(P)):
        m=np.flatnonzero(dn[i]>0.08); s_=dn[i][m]; q=P[i]+N[i]*off; h=0.0
        for j,w in zip(m,s_):
            if B.ray_cast(vec(q),vec(DIRS[j]),far)[0] is None: h+=w
        o[i]=h/max(s_.sum(),1e-9)
    return o
def finish(s,W=1024,H=2048,budget=11900,wet=0.0,shelter=False):
    """-> picture halves and the mesh"""
    import dress; P=s.parts
    for p in P:
        if p["kind"]=="tex" and p.get("rest") is not None: i,inv=weld(p["rest"]); p["V"],p["rest"]=p["V"][i],p["rest"][i]; p["T"]=inv[p["T"]]; k=(p["T"][:,0]!=p["T"][:,1])&(p["T"][:,1]!=p["T"][:,2])&(p["T"][:,2]!=p["T"][:,0]); p["T"],p["U"]=p["T"][k],p["U"][k]
        if p.get("tris") and len(p["T"])>p["tris"]*2.6: thin(p,p["tris"]*2.6/len(p["T"]))
    n=np.cumsum([0]+[len(p["V"]) for p in P]); AV=np.vstack([p["V"] for p in P]); AT=np.vstack([p["T"]+k for p,k in zip(P,n)]); B=tree(AV,AT)
    for p in P:                                                                              # what nobody sees
        if p["name"] in("canopy","eye"): continue
        a,b_,c=(p["V"][p["T"][:,k]] for k in range(3)); m=(a+b_+c)/3; nn=np.cross(b_-a,c-a); nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12); l=np.maximum(light(m,nn,B,0.40),light(m,-nn,B,0.40)); k=l>0.012; e=np.zeros(len(p["V"]),bool); e[p["T"][k].ravel()]=True; k|=e[p["T"]].all(1); p["T"],p["U"]=p["T"][k],p["U"][k]
    P=s.parts=[p for p in P if len(p["T"])>2]; have=sum(min(len(p["T"]),p["tris"] or 10**9) for p in P); fixed=sum(len(p["T"]) for p in P if not p["tris"]); k=min(1.0,(budget-fixed)/max(have-fixed,1))
    for p in P:
        if p["tris"] and len(p["T"])>p["tris"]*k: thin(p,p["tris"]*k/len(p["T"]))
        u,i=np.unique(p["T"],return_inverse=True); p["T"]=i.reshape(-1,3); p["V"]=p["V"][u]
        if "rest" in p: p["rest"]=p["rest"][u]
        if "A" in p: p["A"]={q:x[u] for q,x in p["A"].items()} if isinstance(p["A"],dict) else p["A"][u]
    n=np.cumsum([0]+[len(p["V"]) for p in P]); AV=np.vstack([p["V"] for p in P]); AT=np.vstack([p["T"]+q for p,q in zip(P,n)]); B=tree(AV,AT); names=[]
    for i_,p in enumerate(P):
        p["N"]=vnormals(p["V"],p["T"]) if p["name"]!="locks" else nrm_all(p["V"]-(s.bone("head",s.H("head")[None]+[0,0.01,0.05])[0]))*0.7+vnormals(p["V"],p["T"])*0.5; p["N"]/=np.maximum(np.linalg.norm(p["N"],axis=1,keepdims=True),1e-9); p["ao"]=np.maximum(light(p["V"],p["N"],B),light(p["V"],-p["N"],B)*0.8 if p["name"] in("canopy","locks") else 0)
        a3=np.linalg.norm(np.cross(p["V"][p["T"][:,1]]-p["V"][p["T"][:,0]],p["V"][p["T"][:,2]]-p["V"][p["T"][:,0]]),axis=1).sum(); e=p["U"][:,1]-p["U"][:,0]; g=p["U"][:,2]-p["U"][:,0]; a2=np.abs(e[:,0]*g[:,1]-e[:,1]*g[:,0]).sum(); p["T3"]=p["T"]; p["C"]=p["U"]*np.sqrt(a3/max(a2,1e-12))*p["boost"]; p["mm"]=True
    d,_=gt.pack(P,W,H,4); print(s.letter,"triangles",sum(len(p["T"]) for p in P),{p["name"]:len(p["T"]) for p in P},"%.2f px/mm"%d)
    att=[];uv=[]
    for i_,p in enumerate(P):
        eo=p["U"][:,1]-p["U"][:,0]; en=p["px"][:,1]-p["px"][:,0]; th=np.arctan2(en[:,1],en[:,0])-np.arctan2(eo[:,1],eo[:,0]); a=np.zeros((len(p["T"]),3,18),np.float32); a[:,:,0]=i_; a[:,:,1:3]=p["U"]; a[:,:,3]=np.cos(th)[:,None]; a[:,:,4]=np.sin(th)[:,None]; a[:,:,5]=p["ao"][p["T"]]; a[:,:,6:9]=p["N"][p["T"]]; a[:,:,9:12]=(p["rest"] if "rest" in p else p["A"].get("p",p["V"]) if isinstance(p.get("A"),dict) else p["V"])[p["T"]]; a[:,:,12:15]=p["V"][p["T"]]; p["keys"]=[q for q in p["A"] if q!="p"][:3] if isinstance(p.get("A"),dict) else []
        for j,q in enumerate(p["keys"]):
            x=p["A"][q][p["T"]].copy()
            if q in("az","g"): big=(x.max(1)-x.min(1))>np.pi; x[big]=np.where(x[big]<(0 if q=="az" else np.pi),x[big]+2*np.pi,x[big])
            a[:,:,15+j]=x
        att.append(a); uv.append(p["px"])
    im,mask=gt.raster(np.concatenate(uv)/np.array([W,H]),np.concatenate(att),W,H); on=mask>0; col=np.zeros((H,W,3),np.float32); col[:]=0.05; Nn=np.zeros((H,W,3),np.float32); Nn[...,2]=1; ro=np.full((H,W),0.85,np.float32); ao=np.ones((H,W),np.float32); ms=np.zeros((H,W),np.float32); idx=np.round(im[...,0]).astype(int)
    for i_,p in enumerate(P):
        m=on&(idx==i_); I=im[m]
        if not len(I): continue
        if p["kind"]=="tex":
            BC,N_,O=source(p["name"],p,d); BC,N_=unprinted(BC,N_) if p.get("plain") else (BC,N_); px=lambda t: sample(t,I[:,1],I[:,2]); c=px(BC); n_=px(N_) if N_ is not None else np.tile(np.float32([0,0,1]),(len(I),1)); o=px(O) if O is not None else np.tile(np.float32([1,0.55,0]),(len(I),1))
            if p["tint"] is not None: l=c@np.float32([0.2126,0.7152,0.0722]); q=np.median(l); c=np.float32(p["tint"])[None]*(np.clip(l/q,0.25,3.2)**0.85)[:,None]
            c=c*p["dark"]
            if p.get("paint"): c,o=p["paint"](dict(p=I[:,9:12],u=I[:,1:3],n=I[:,6:9]),c,o)
            y=-n_[:,1]; cs,sn=I[:,3],I[:,4]; l=np.maximum(np.hypot(cs,sn),1e-6); cs,sn=cs/l,sn/l; nx,ny=n_[:,0]*cs-y*sn,n_[:,0]*sn+y*cs; col[m]=c; Nn[m]=np.column_stack([nx,-ny,np.maximum(n_[:,2],0.2)]); ro[m]=o[:,1]; ao[m]=o[:,0]
        else:
            A=dict(p=I[:,9:12],u=I[:,1:3],n=I[:,6:9],v=I[:,12:15]); [A.__setitem__(q,I[:,15+j]) for j,q in enumerate(p["keys"])]; c,h,r=p["paint"](A); hh=np.zeros((H,W),np.float32); hh[m]=h; k=cv2.blur(m.astype(np.float32),(3,3)); hs=np.where(m,hh,cv2.blur(hh,(3,3))/np.maximum(k,1e-3)*(k>0)); gx=cv2.Sobel(hs,cv2.CV_32F,1,0,ksize=3)/8*d; gy=cv2.Sobel(hs,cv2.CV_32F,0,1,ksize=3)/8*d; col[m]=c; Nn[m]=np.column_stack([-gx[m],-gy[m],np.ones(len(I))]); ro[m]=r
        ms[m]=p["mask"]
    sky=im[...,5]; wn=im[...,6:9]; wp=im[...,12:15]; mm=wp.reshape(-1,3)*1000; n1=noise(mm/55).reshape(H,W); n2=noise(mm/14+7).reshape(H,W)
    w=(ss(0.05,0.75,wn[...,2]+0.25*n1)*ss(0.35,0.8,sky) if not shelter else 0.0)*wet; legs=ss(0.46,0.10,wp[...,2]+0.07*n1+0.02*n2)*0.75*wet; w=np.clip(np.maximum(w,legs)+0.10*wet*n2,0,1); face=np.isin(idx,[i for i,p in enumerate(P) if p["name"].startswith("Skin") or p["name"] in("eye","canopy")]); w=np.where(face,w*0.25,w); col*=(1-0.44*w)[...,None]; ro=ro*(1-w)+np.minimum(ro,0.46)*w; col*=(0.50+0.50*np.clip(sky*1.25,0,1))[...,None]; ao=ao*(0.30+0.70*np.clip(sky*1.2,0,1)); Nn/=np.maximum(np.linalg.norm(Nn,axis=2,keepdims=True),1e-6)
    f=lambda x: dress.bleed(x.round().clip(0,255).astype(np.uint8),on); s.pic=dict(BC=f(srgb(np.clip(col,0.003,0.85))*255),N=f(Nn*127.5+127.5),ORM=f(np.dstack([ao,np.clip(ro,0.2,0.97),ms])*255)); V=np.vstack([p["V"] for p in P]); T=np.vstack([p["T"]+q for p,q in zip(P,n)]); N=np.vstack([p["N"] for p in P]); s.mesh=dict(V=V,T=T,UV=np.concatenate(uv)/np.array([W,H]),N=N); hz=s.bone("head",s.H("head")[None])[0][2]; s.headz=hz; hm=np.concatenate([np.full(len(p["V"]),1.0 if p["name"].startswith("Skin") or p["name"] in("eye","cap","hood","locks","brim","scarf") else 0.0) for p in P])*ss(hz-0.055,hz+0.03,V[:,2]); s.mesh["col"]=np.column_stack([hm,np.clip(V[:,2]/1.8,0,1.2)**1.6/1.34,np.exp(-((V[:,2]-(s.zs-0.10))/0.13)**2)*ss(0.02,-0.08,V[:,1]),np.ones(len(V))]); print("   box",V.min(0).round(3),V.max(0).round(3),"head at %.2f"%hz); return s
def nrm_all(v): return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
def sample(t,u,v):
    n=len(u); w=2048; m=-(-n//w); x=np.zeros(m*w,np.float32); y=np.zeros(m*w,np.float32); x[:n]=(u%1.0)*t.shape[1]-0.5; y[:n]=((1-v)%1.0)*t.shape[0]-0.5; o=cv2.remap(t,x.reshape(m,w),y.reshape(m,w),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return o.reshape(m*w,-1)[:n]
def unprinted(BC,N,ks=(9,21,35),over=1.10):
    """Letters, badges and piping lighter than the cloth round them are painted over from its edges, in colour and in relief."""
    l=BC@np.float32([0.2126,0.7152,0.0722]); q=(np.sqrt(np.clip(l,0,1))*255).astype(np.uint8); m=np.zeros(l.shape,np.uint8)
    for k in ks: b_=(cv2.medianBlur(q,k).astype(np.float32)/255)**2; m|=(l>b_*over+0.004).astype(np.uint8)
    m=cv2.dilate(cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((2,2),np.uint8)),np.ones((5,5),np.uint8)); o=cv2.inpaint((np.sqrt(np.clip(BC,0,1))*255).astype(np.uint8),m,4,cv2.INPAINT_TELEA).astype(np.float32)/255; N=N.copy(); N[m>0]=[0,0,1]; return np.where(m[...,None]>0,o*o,BC).astype(np.float32),N
def source(name,p,d):
    """The garment's own pictures, made as coarse as the new one is."""
    if name.startswith("Skin_"):
        f=HERE+"skins/%s.jpg"%name[5:]; t=cv2.imread(f)[...,::-1] if os.path.exists(f) else np.full((1024,1024,3),(196,150,128),np.uint8); return lin(t/255.0),None,None
    a3=1.0; e=p["U"][:,1]-p["U"][:,0]; g=p["U"][:,2]-p["U"][:,0]; a2=np.abs(e[:,0]*g[:,1]-e[:,1]*g[:,0]).sum()/2; px=p["px"]; e=px[:,1]-px[:,0]; g=px[:,2]-px[:,0]; b2=np.abs(e[:,0]*g[:,1]-e[:,1]*g[:,0]).sum()/2; size=int(np.clip(np.sqrt(b2/max(a2,1e-9)),128,4096))
    o=[]
    for k in("BC","N","ORM"):
        t=cv2.imread(CLOTH+"tex/T_%s_%s.png"%(name,k))[...,::-1].astype(np.float32)/255; t=lin(t) if k=="BC" else (t*2-1 if k=="N" else t); t=cv2.resize(t,(min(size,t.shape[1]),)*2,interpolation=cv2.INTER_AREA) if size<t.shape[1] else t; o.append(t.astype(np.float32))
    return o
def write(pair,people):
    for k in("BC","N","ORM"): cv2.imwrite(OUT+"T_Story37_People_%s_%s.png"%(pair,k),np.concatenate([s.pic[k] for s in people],1)[...,::-1])
    for i,s in enumerate(people):
        bpy.ops.wm.read_factory_settings(use_empty=True); M=s.mesh; V=M["V"]; V=np.column_stack([-V[:,1],V[:,0],V[:,2]-s.floor]); me=bpy.data.meshes.new("SM_Story37_Person_"+s.letter); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,t)) for t in M["T"]]); u=me.uv_layers.new(name="UVMap"); uv=M["UV"].reshape(-1,2).copy(); uv[:,0]=(uv[:,0]+i)/2; u.data.foreach_set("uv",uv.astype(np.float32).ravel()); c=me.color_attributes.new(name="Col",type="FLOAT_COLOR",domain="POINT"); c.data.foreach_set("color",M["col"].astype(np.float32).ravel()); N=np.column_stack([-M["N"][:,1],M["N"][:,0],M["N"][:,2]]); me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(map(float,n)) for n in N]); me.materials.append(bpy.data.materials.new("M_Story37_Person_"+pair)); o=bpy.data.objects.new(me.name,me); bpy.context.scene.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.export_scene.fbx(filepath=OUT+me.name+".fbx",use_selection=True,object_types={"MESH"},apply_unit_scale=True,mesh_smooth_type="OFF",colors_type="LINEAR",use_tspace=False,axis_forward="-Z",axis_up="Y",bake_anim=False); print(me.name,len(me.polygons),"triangles",os.path.getsize(OUT+me.name+".fbx")//1024,"KB")
    pickle.dump([dict(letter=s.letter,mesh=s.mesh,headz=s.headz) for s in people],open(OUT+"people_%s.pkl"%pair,"wb"))
