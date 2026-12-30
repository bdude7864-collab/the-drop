"""python3 harness.py <cache> : a rope worker's full-body harness over the finished jacket and trousers. Straps are laid on the cloth, pull it in where they
bear, and carry their buckles, rings and gear. theo2: the same harness forty years old, over his oversuit, and over its left leg a knee brace. Reads out/<cache>_{jacket,workpants}.pkl, writes them back drawn in, and out/<cache>_{webbing,metal}.pkl."""
import sys, pickle, numpy as np, bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals
cache=sys.argv[1]; FBX={"eli2":"/home/claude/work/cast/MH_Eli_Body.fbx","theo2":"/home/claude/work/cast/MH_Theo_Body.fbx","rigger":"/home/claude/work/cast/MH_Carrick_Body.fbx"}[cache]; OWNER="Theo" if cache=="theo2" else "Eli"; b=Body(FBX,cache)
import os
BARE=os.environ.get("TD_BARE")=="1"; OUT_="theo3" if BARE else cache                        # TD_BARE=1: Theo without the harness, writes out/theo3_*: suit with its waist drawn in, brace, glasses
def load(g):
    f="out/%s_%s.pkl"%(cache,g); k=f.replace(".pkl",".free.pkl")
    if not os.path.exists(k): open(k,"wb").write(open(f,"rb").read())                       # as they fell, before the straps
    return pickle.load(open(k,"rb"))
J,Q=load("jacket"),load("workpants"); names=J["names"]; assert names==Q["names"]
zb=b.h("pelvis")[2]+0.075; hip=b.h("thigh_l"); knee=b.h("calf_l")
def tree(parts): V=np.vstack([p["V"] for p in parts]); n=np.cumsum([0]+[len(p["V"]) for p in parts]); T=np.vstack([np.asarray(p["T"])+k for p,k in zip(parts,n)]); return BVHTree.FromPolygons([tuple(map(float,v)) for v in V],[tuple(map(int,t)) for t in T]),V,T
def ray(B,o,d,far=1.0): h=B.ray_cast(Vector(tuple(map(float,o))),Vector(tuple(map(float,d))),far); return (np.array(h[0]),h[3]) if h[0] is not None else (None,None)
# ------------------------------------------------ rings the belt and the leg loops follow
def around(B,c,ax,fr,n=96,inside=False,r0=0.42):
    """A closed ring of hits about the axis through c."""
    le=np.cross(ax,fr); o=[]
    for t in np.linspace(0,2*np.pi,n,endpoint=False):
        d=np.cos(t)*fr+np.sin(t)*le; h=ray(B,c,d,r0)[1] if inside else ray(B,c+d*r0,-d,r0)[1]; o.append((r0-h) if (h is not None and not inside) else (h if h is not None else np.nan))
    r=np.array(o); i=np.arange(n); k=np.isfinite(r); r=np.interp(i,np.concatenate([i[k]-n,i[k],i[k]+n]),np.tile(r[k],3)); return r
def smooth(r,s): n=len(r); d=np.abs((np.arange(n)[:,None]-np.arange(n)[None]+n/2)%n-n/2); w=np.exp(-(d/s)**2); return w@r/w.sum(1)
belt=dict(c=np.array([0,-0.012,zb]),ax=nrm(np.array([0,0.10,1.0])),fr=np.array([0,-1.0,0.10])); belt["fr"]=nrm(belt["fr"]-(belt["fr"]@belt["ax"])*belt["ax"])
legs=[]
for sg,k,h in((1,knee,hip),(-1,b.h("calf_r"),b.h("thigh_r"))): ax=nrm(h-k); ax=nrm(ax+np.array([0.36*sg*-1,0.05,0])); c=h+(k-h)*(0.245 if OWNER=="Eli" else 0.330 if sg<0 else 0.300); fr=np.array([0,-1.0,0]); fr=nrm(fr-(fr@ax)*ax); legs.append(dict(c=c,ax=ax,fr=fr,sg=sg))
ARM=[i for i,n_ in enumerate(names) if any(n_.startswith(k) for k in('lowerarm','hand','upperarm'))]
def keepout(parts,room=0.009):
    """Nothing goes into the body."""
    k=cKDTree(b.V); r0_=room
    for p in parts:
        room=r0_ if OWNER=="Eli" and cache!="rigger" or p is parts[0] else r0_*0.45          # the turned hem of a cuff stays inside the cloth it belongs to
        d,j=k.query(p['V'],k=4); q=((p['V'][:,None]-b.V[j])*b.N[j]).sum(2).mean(1); n_=b.N[j].mean(1); n_/=np.maximum(np.linalg.norm(n_,axis=1,keepdims=True),1e-6); m=(d[:,0]<0.05)&(p['V'][:,2]>0.5); p['V']=p['V']+n_*(np.clip(room-q,0,0.05)*m)[:,None]
def cinch(parts,c,ax,fr,r,half,fall,only=None):
    """Cloth that stands further out than the strap's own ring is drawn in under it."""
    n=len(r); le=np.cross(ax,fr)
    for p in parts:
        q=p["V"]-c; h=q@ax; u=q-np.outer(h,ax); a=np.arctan2(u@le,u@fr); rad=np.linalg.norm(u,axis=1); R=np.interp((a%(2*np.pi))/(2*np.pi)*n,np.arange(n+1),np.append(r,r[0])); w=np.clip(1-(np.abs(h)-half)/fall,0,1); w=w*w*(3-2*w); 
        if only is not None: w=w*only(p["V"])
        w=w*(1-np.clip(p["W"][:,ARM].sum(1)*2.5,0,1))                                         # not the sleeves that hang beside it
        m=(rad<0.45); new=np.where(rad>R,R+(rad-R)*0.12,rad); f=(rad*(1-w)+new*w)/np.maximum(rad,1e-6); p["V"]=np.where(m[:,None],c+np.outer(h,ax)+u*f[:,None],p["V"])
allp=J["parts"]+Q["parts"]; B,_,_=tree(allp); Bb=BVHTree.FromPolygons([tuple(map(float,v)) for v in b.V],[tuple(map(int,t)) for t in b.T])
rb=around(Bb,belt["c"],belt["ax"],belt["fr"]); rb=np.minimum(smooth(rb,3)+0.0115,smooth(around(B,belt["c"],belt["ax"],belt["fr"]),4)); cinch(allp,belt["c"],belt["ax"],belt["fr"],rb,0.024,0.075)
for l in legs:
    r=around(Bb,l["c"],l["ax"],l["fr"],inside=True,r0=0.16); r=smooth(np.nan_to_num(r,nan=0.09),3)+0.0095; l["r"]=r; sg=l["sg"]; BARE or cinch(Q["parts"],l["c"],l["ax"],l["fr"],r,0.022,0.060,only=lambda V,sg=sg: np.clip(V[:,0]*sg/0.006,0,1))
keepout(Q['parts'],0.006); keepout(J['parts'],0.012)
if OWNER=="Theo":                                                                           # the collar lies on the shoulders, not in them; and the boots end where nobody can see them, in the legs of the suit
    m0=J["parts"][0]; km=cKDTree(m0["V"]); nm_=vnormals(m0["V"],np.asarray(m0["T"])); top_=max(range(1,len(J["parts"])),key=lambda i: J["parts"][i]["V"][:,2].max()); p_=J["parts"][top_]; dd,jj=km.query(p_["V"],k=4); nn_=nm_[jj].mean(1); nn_/=np.linalg.norm(nn_,axis=1,keepdims=True); ss=((p_["V"][:,None]-m0["V"][jj])*nm_[jj]).sum(2).mean(1); lift_=np.where((dd[:,0]<0.022)&(ss<0.0038)&(p_["V"][:,2]<p_["V"][:,2].max()-0.030),0.0038-ss,0); p_["V"]=p_["V"]+nn_*np.clip(lift_,0,0.016)[:,None]
    if not os.path.exists("out/theo2_boots.free.pkl"): open("out/theo2_boots.free.pkl","wb").write(open("out/theo2_boots.pkl","rb").read())
    G_=pickle.load(open("out/theo2_boots.free.pkl","rb")); bo_=max(G_["parts"],key=lambda p: len(p["V"])); bn_=vnormals(bo_["V"],np.asarray(bo_["T"])); kb_=cKDTree(bo_["V"])
    for p_ in Q["parts"]:                                                                   # the legs of the suit go over the boots all round
        for _ in range(2): dd,jj=kb_.query(p_["V"],k=6); nn_=bn_[jj].mean(1); nn_[:,2]*=0.2; nn_/=np.maximum(np.linalg.norm(nn_,axis=1,keepdims=True),1e-6); ss=((p_["V"][:,None]-bo_["V"][jj])*bn_[jj]).sum(2).mean(1); m_=(p_["V"][:,2]<0.30)&(p_["V"][:,2]>0.072)&(dd[:,0]<0.05); p_["V"]=p_["V"]+nn_*(np.clip((0.0115 if p_ is Q["parts"][0] else 0.0060)-ss,0,0.03)*m_)[:,None]            # the cloth outside, its turned hem 5 mm further in
    for p_ in G_["parts"]: k_=p_["V"][p_["T"]][:,:,2].min(1)<0.150; p_["T"],p_["UV"]=p_["T"][k_],p_["UV"][k_]
    G_["parts"]=[p_ for p_ in G_["parts"] if len(p_["T"])]; pickle.dump(G_,open("out/%s_boots.pkl"%OUT_,"wb"),protocol=4)
if OWNER=="Theo" or cache=="rigger":                                                          # belt and leg loops are stiff rings: the cloth under each goes with the same bone as the ring, or it swallows the ring when he sits
    def tie_(parts,bone,w_of):
        e_=np.eye(len(names))[names.index(bone)][None]
        for p_ in parts: w_=w_of(p_["V"]); w_=w_*(1-np.clip(p_["W"][:,ARM].sum(1)*2.5,0,1)); p_["W"]=p_["W"]*(1-w_[:,None])+e_*w_[:,None]
    ease_=lambda x: (lambda y: y*y*(3-2*y))(np.clip(x,0,1))
    for l in legs:
        def of_(V,l=l): v_=V-l["c"]; h_=v_@l["ax"]; rd=np.linalg.norm(v_-np.outer(h_,l["ax"]),axis=1); return ease_(1-(np.abs(h_)-0.030)/np.where(h_>0,0.030,0.060))*np.clip(V[:,0]*l["sg"]/0.020,0,1)*np.clip((0.190-rd)/0.02,0,1)
        tie_(Q["parts"],"thigh_l" if l["sg"]>0 else "thigh_r",of_)
    tie_(J["parts"]+Q["parts"],"pelvis",lambda V: ease_(1-(np.abs((V-belt["c"])@belt["ax"])-0.034)/0.050))
B,AV,AT=tree(allp); An=vnormals(AV,AT); kd=cKDTree(AV); AW=np.vstack([p["W"] for p in allp])
def seat(P,lift=0.0): return P
def resample(P,step=0.007,closed=False):
    P=np.asarray(P,float); n=len(P); o=[]
    for i in range(n if closed else n-1):
        q=[P[(i+k)%n] if closed else P[min(max(i+k,0),n-1)] for k in(-1,0,1,2)]; m=max(int(np.linalg.norm(q[2]-q[1])/step),2)
        for t in np.linspace(0,1,m,endpoint=False): o.append(0.5*((2*q[1])+(-q[0]+q[2])*t+(2*q[0]-5*q[1]+4*q[2]-q[3])*t*t+(-q[0]+3*q[1]-3*q[2]+q[3])*t**3))
    if not closed: o.append(P[-1])
    return np.array(o)
def gs(a,s,closed):
    n=len(a); d=np.arange(n)[:,None]-np.arange(n)[None]; d=np.abs((d+n/2)%n-n/2) if closed else np.abs(d); w=np.exp(-(d/s)**2); return (w@a)/(w.sum(1,keepdims=True) if a.ndim>1 else w.sum(1))
WEB,MET=[],[]
def weigh(V,rigid=False):
    if not np.isfinite(V).all(): import traceback; print('NOT FINITE',len(V),(~np.isfinite(V)).sum(),[l.strip() for l in traceback.format_stack()[-3:-1]]); V[:]=np.nan_to_num(V)
    d,j=kd.query(V,k=8); w=1/(d+0.004)**2; w/=w.sum(1,keepdims=True); W=np.einsum("nk,nkb->nb",w,AW[j]); return np.repeat(W.mean(0,keepdims=True),len(V),0) if rigid else W
def strap(P,width,thick=0.0028,lift=0.0012,closed=False,u=(0,0.5),stiff=4.0,reach=0.07,pad=False,free=None,axis=None):
    """Webbing along a rough path: every cross-section looks for the cloth under it, then the band is smoothed as one stiff piece. axis: (point, direction) of the body it goes round, where
    hems and linings under it would mislead it about which way is out."""
    C=resample(P,closed=closed); n=len(C); t=np.gradient(C,axis=0) if not closed else np.roll(C,-1,0)-np.roll(C,1,0); t/=np.linalg.norm(t,axis=1,keepdims=True); N=np.zeros_like(C)
    for i,q in enumerate(C): h=B.find_nearest(Vector(q),0.2); N[i]=An[kd.query(np.array(h[0]))[1]] if h[0] is not None else [0,-1,0]
    N=N if axis is None else np.array([nrm((q-axis[0])-((q-axis[0])@axis[1])*axis[1]) for q in C]); N=gs(N,7,closed); N-=(N*t).sum(1,keepdims=True)*t; N/=np.linalg.norm(N,axis=1,keepdims=True); S=np.cross(t,N); off=np.linspace(-0.5,0.5,7)*width; H=np.zeros((n,7))
    for i in range(n):
        for k,o in enumerate(off): q=C[i]+S[i]*o+N[i]*reach; h=ray(B,q,-N[i],reach*2)[1]; H[i,k]=reach-h if h is not None else np.nan
    row=np.nanmax(np.where(np.isfinite(H),H,-1),1); bad=row<-0.5; row[bad]=np.interp(np.flatnonzero(bad),np.flatnonzero(~bad),row[~bad]) if bad.any() and (~bad).any() else row[bad]; H=np.where(np.isfinite(H),H,row[:,None]); base=gs(H.mean(1),stiff,closed); tilt=gs(((H-H.mean(1,keepdims=True))*off).sum(1)/(off**2).sum(),stiff*1.6,closed); flat=base[:,None]+tilt[:,None]*off; need=np.maximum(H-flat,0).max(1); up=gs(need,2.0,closed)+need*0.35; F=flat+up[:,None]+lift; cr=(1-(2*off/width)**2)*0.0010
    if free is not None: F=F+free(np.linspace(0,1,n))[:,None]
    top=C[:,None]+S[:,None]*off[None,:,None]+N[:,None]*(F+thick+cr)[...,None]; low=C[:,None]+S[:,None]*off[None,:,None]+N[:,None]*F[...,None]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); rows=[]; uu=[]
    prof=[(low,0,0.0,0.0),(top,0,0.03,0.25)]+[(top,k,None,None) for k in range(1,6)]+[(top,6,0.97,0.25),(low,6,1.0,0.0)]
    for a,k,_,_ in prof: rows.append(a[:,k]); 
    acr=np.array([0.0,0.045]+[0.045+0.91*k/6 for k in range(1,6)]+[0.955,1.0]); G=np.stack(rows,1); m=G.shape[1]; nn=n+1 if closed else n
    if closed: G=np.concatenate([G,G[:1]],0); L=np.append(L,L[-1]+np.linalg.norm(C[0]-C[-1]))
    UV=np.stack([np.broadcast_to(u[0]+(u[1]-u[0])*acr[None],(nn,m)),np.broadcast_to((L/width*(u[1]-u[0]))[:,None],(nn,m))],2); V=G.reshape(-1,3); T=[]
    for i in range(nn-1):
        for k in range(m-1): a=i*m+k; T+= [(a,a+1,a+m+1),(a,a+m+1,a+m)]
    if not closed:
        for i,fl in((0,1),(nn-1,0)):
            for k in range(1,m-1): q=(i*m,i*m+k,i*m+k+1); T.append(q if fl else q[::-1])
    T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); ref=np.repeat(N if not closed else np.concatenate([N,N[:1]]),m,0)
    if (fn*ref[T[:,0]]).sum()<0: T=T[:,::-1]
    W=weigh(V); W=np.repeat(W.reshape(nn,m,-1).mean(1),m,0); WEB.append(dict(V=V,T=T,UV=UV.reshape(-1,2)[T],W=W)); return C+N*(F.mean(1)+thick)[:,None],t,N,S
def tube(P,r,seg=10,closed=False,mat=None,u=(0.78,0.98),W=None):
    C=resample(P,step=max(r*0.9,0.003),closed=closed); n=len(C); t=np.gradient(C,axis=0) if not closed else np.roll(C,-1,0)-np.roll(C,1,0); t/=np.linalg.norm(t,axis=1,keepdims=True); a=np.cross(t[0],[0.31,0.77,0.55]); a/=np.linalg.norm(a); A=[a]
    for i in range(1,n): a=A[-1]-(A[-1]@t[i])*t[i]; A.append(a/np.linalg.norm(a))
    A=np.array(A); D=np.cross(t,A); g=np.linspace(0,2*np.pi,seg+1); V=(C[:,None]+r*(np.cos(g)[None,:,None]*A[:,None]+np.sin(g)[None,:,None]*D[:,None])); nn=n
    if closed: V=np.concatenate([V,V[:1]],0); nn+=1
    L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(V[:,0],axis=0),axis=1))]); UV=np.stack(np.meshgrid(np.linspace(u[0],u[1],seg+1),L/(2*np.pi*r)*(u[1]-u[0])),-1).reshape(-1,2); V=V.reshape(-1,3); m=seg+1; T=[]
    for i in range(nn-1):
        for k in range(seg): a=i*m+k; T+= [(a,a+1,a+m+1),(a,a+m+1,a+m)]                       # outwards: the engine draws a face from its front only
    T=np.array(T); (MET if mat is None else mat).append(dict(V=V,T=T,UV=UV[T],W=weigh(V,True) if W is None else W(V))); return V
def dring(c,t,n,w=0.026,h=0.030,r=0.0032,hang=0.0):
    """A D ring: its straight side in the strap, its bow away from it."""
    s=np.cross(t,n); P=[c-s*w,c+s*w]+[c+s*w*np.cos(a)*1.02+(-t*(1-hang)+n*hang)*h*np.sin(a)*1.25 for a in np.linspace(0.25,np.pi-0.25,9)]; tube([p+n*0.004 for p in P],r,closed=True)
def buckle(c,t,n,w=0.030,l=0.021,r=0.0024):
    s=np.cross(t,n); k=0.80; tube([c+n*0.0035+s*x+t*y for x,y in((-w,-l*k),(-w*k,-l),(w*k,-l),(w,-l*k),(w,l*k),(w*k,l),(-w*k,l),(-w,l*k))],r,closed=True); tube([c+n*0.0045-s*w*0.95,c+n*0.0055,c+n*0.0045+s*w*0.95],r*0.9)
# ------------------------------------------------ the harness
n=96; th=np.linspace(0,2*np.pi,n,endpoint=False); le=np.cross(belt["ax"],belt["fr"]); ring=lambda r,o=0.0: belt["c"]+(np.cos(th)*(r+o))[:,None]*belt["fr"]+(np.sin(th)*(r+o))[:,None]*le
R=ring(rb); back=np.concatenate([R[18:79]]); ax_=(belt["c"],belt["ax"]) if OWNER=="Theo" else None; strap(back[::3],0.086,thick=0.0075,u=(0.505,0.745),stiff=7,lift=0.0006,axis=ax_); bc,bt,bn,_=strap(R[::4],0.045,closed=True,stiff=5,lift=0.0085 if OWNER=="Eli" else 0.0030,axis=ax_)
def at(P,q): return np.linalg.norm(P-np.asarray(q),axis=1).argmin()
def stiff(w,bone): w["W"]=np.repeat(np.eye(len(names))[names.index(bone)][None],len(w["V"]),0)
if OWNER=="Theo" or cache=="rigger": [stiff(w,"pelvis") for w in WEB[:2]]
f=at(bc,bc.mean(0)+[0,-0.3,0]); front=bc[f]; rear=bc[at(bc,bc.mean(0)+[0,0.3,0])]; lc=[]
for l in legs:
    lx=np.cross(l["ax"],l["fr"]); P=l["c"]+(np.cos(th)*l["r"])[:,None]*l["fr"]+(np.sin(th)*l["r"])[:,None]*lx; C,t,N,S=strap(P[::4],0.045,closed=True,stiff=5,reach=0.045); lc.append((C,t,N)); sg=l["sg"]; (stiff(WEB[-1],"thigh_l" if sg>0 else "thigh_r") if OWNER=="Theo" or cache=="rigger" else None); o=at(C,C.mean(0)+[0.3*sg,-0.12,0]); buckle(C[o],t[o],N[o])
    a=C[at(C,C.mean(0)+[-0.03*sg,-0.4,0.0])]; q=C[at(C,C.mean(0)+[0.02*sg,0.4,0])]; p=bc[at(bc,front+[0.052*sg,0,0])]; strap([p+[0,-0.01,0.012],(p*0.62+a*0.38)+[0.004*sg,-0.02,0],(p*0.25+a*0.75)+[0.002*sg,-0.018,0],a+[0,-0.01,-0.012]],0.030,u=(0.505,0.745),stiff=6)
    r=bc[at(bc,rear+[0.085*sg,0,0])]; strap([r+[0,0.01,0.012],(r*0.6+q*0.4)+[0.004*sg,0.03,0],(r*0.25+q*0.75)+[0.003*sg,0.02,0],q+[0,0.01,-0.012]],0.030,u=(0.505,0.745),stiff=6)
zs=b.h("upperarm_l")[2]; zc=b.h("neck_01")[2]; ster=np.array([0,-0.30,zb+0.235]); dors=np.array([0,0.30,zb+0.345]); topy=b.h("clavicle_l")[1] if "clavicle_l" in b.bones else 0.0
def onto(q,d=None): h=B.find_nearest(Vector(tuple(map(float,q))),0.6); return np.array(h[0])
front_mid=[front+[0,-0.01,0.0],front*0.6+[0,-0.11,ster[2]*0.4],front*0.25+[0,-0.18,ster[2]*0.75],ster]; front_mid=[(onto(q)+np.array([0,-0.008,0]))*[0,1,1] for q in front_mid]; mc,mt,mn,_=strap(front_mid,0.045,stiff=9,lift=0.004); S0=mc[-1]; D0=(onto(dors)+[0,0.008,0])*[0,1,1]
for sg in(1,-1):
    P=[S0+[0.012*sg,0,-0.01]]+[onto(q)+np.asarray(e)*0.012 for q,e in(((0.060*sg,-0.30,ster[2]+0.07),(0,-1,0)),((0.102*sg,-0.26,zs-0.060),(0,-1,0.2)),((0.128*sg,-0.12,zs+0.05),(0,-0.7,0.7)),((0.134*sg,0.02,zs+0.13),(0,0,1)),((0.124*sg,0.15,zs+0.04),(0,0.7,0.7)),((0.080*sg,0.28,zs-0.06),(0,1,0.2)))]+[D0+[0.010*sg,0,0.012]]
    C,t,N,S=strap(P,0.045,stiff=6); o=at(C,onto((0.07*sg,-0.30,ster[2]+0.10))); buckle(C[o],t[o],N[o]); q=[D0+[0.012*sg,0,-0.01],onto((0.045*sg,0.3,(D0[2]+zb)/2))+[0,0.010,0],bc[at(bc,rear+[0.060*sg,0,0])]+[0,0.006,0.004]]; strap(q,0.045,stiff=7)
    o=at(bc,bc.mean(0)+[0.4*sg,-0.03,0]); dring(bc[o],np.array([0,0,1.0]),bn[o],0.024,0.028); o=at(bc,front+[0.085*sg,0.02,0]); buckle(bc[o],bt[o],bn[o])
    # gear loops: cord that sags from the belt
    for a0,a1 in((62,104),(108,150)): g=[belt["c"]+(np.cos(np.radians(a))*belt["fr"]+np.sin(np.radians(a))*sg*le)*(np.interp((a*sg)%360/360*n,np.arange(n+1),np.append(rb,rb[0]))+0.016) for a in np.linspace(a0,a1,6)]; sag=np.array([0,1,1.45,1.45,1,0])*0.034; tube([p+nrm((p-belt["c"])*[1,1,0])*0.35*s-[0,0,s+0.016] for p,s in zip(g,sag)],0.0042,mat=WEB,u=(0.76,0.99),W=lambda V: weigh(V,False))
dring(S0+[0,-0.006,0],np.array([0,0,1.0]),np.array([0,-1.0,0]),0.026,0.034,0.0036); (dring(front+[0,-0.010,0.004],np.array([0,0,1.0]),np.array([0,-1.0,0.1]),0.030,0.036,0.0040) if OWNER=="Eli" else None); dring(D0+[0,0.008,0],np.array([0,0,1.0]),np.array([0,1.0,0]),0.026,0.036,0.0036)
# ------------------------------------------------ a short lanyard with its karabiner, from the front ring to the right gear loop
def hang(name,M,at_,tris_,bone=None):
    """A piece of rope gear in body space. M turns its own axes (rope along z, x at the climber); at_ is where its origin goes."""
    from gear_light import lighten
    D=pickle.load(open("/home/claude/work/gear/out_%s.pkl"%name,"rb")); full=sum(len(p["T"]) for p in D["parts"]); out=[]; J_=[p["UV"].min(0) for p in D["parts"]]
    for p in D["parts"]:
        r=min(1.0,tris_/full); v,t,c=lighten(p["V"].astype(float)/1000,np.asarray(p["T"]),p["UV"][p["T"]].astype(float),np.asarray(p["N"],float),r) if r<0.9 else (p["V"]/1000,p["T"],p["UV"][p["T"]]); v=v@M.T+at_
        if np.linalg.det(M)<0: t=t[:,::-1]; c=c[:,::-1]
        W=np.zeros((len(v),len(names)))
        if bone: W[:,names.index(bone)]=1
        else: W=weigh(np.repeat(np.asarray(at_)[None],len(v),0),True)
        out.append(dict(V=v,T=np.asarray(t),UV=np.asarray(c),W=W))
    write("g_"+name.lower(),out,"Gear_"+name)
def write(k,P,nm): pickle.dump(dict(parts=P,names=names,name=nm,density=1),open("out/%s_%s.pkl"%(OUT_,k),"wb"),protocol=4); print(k,"tris",sum(len(p["T"]) for p in P),"parts",len(P))
BRC=[]
def disc(c,n,r,h,bev=0.0015,seg=28):
    """A round plate: the hinge of the brace, a rivet."""
    n=nrm(np.asarray(n,float)); a=nrm(np.cross(n,[0.31,0.2,0.92])); d=np.cross(n,a); g=np.linspace(0,2*np.pi,seg+1); pr=[(0.0,h),(r-bev,h),(r,h-bev),(r,0.0),(0.0,0.0)]; V=np.array([[c+(np.cos(q)*a+np.sin(q)*d)*x+n*y for q in g] for x,y in pr]); L=np.cumsum([0]+[np.hypot(pr[i+1][0]-pr[i][0],pr[i+1][1]-pr[i][1]) for i in range(4)]); T=[]; m=seg+1
    for i in range(4):
        for k in range(seg): q=i*m+k; T+= [(q,q+m,q+1),(q+1,q+m,q+m+1)]
    T=np.array(T); V=V.reshape(-1,3); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); k=(fn*(V[T].mean(1)-(c+n*h*0.4))).sum(1).sum(); T=T if k>0 else T[:,::-1]; UV=np.stack([np.tile(g/(2*np.pi)*0.5,5),np.repeat(L/0.05,m)],1); MET.append(dict(V=V,T=T,UV=UV[T],W=weigh(V,True)))
def brace():
    """What the hospital gave him, over the left leg of the suit: foam round thigh and calf, two straps on each, an aluminium bar on either side with a hinge that is locked straight."""
    K,A=b.h("calf_l"),b.h("foot_l"); H_=b.h("thigh_l"); fr0=np.array([0,-1.0,0]); own=lambda V: np.clip(V[:,0]/0.004,0,1); place={}
    for nm,h,k,s_ in(("a",H_,K,0.46),("b",H_,K,0.755),("c",K,A,0.25),("d",K,A,0.60),("foam1",H_,K,0.61),("foam2",K,A,0.43)):
        ax=nrm(h-k); c=h+(k-h)*s_; fr=nrm(fr0-(fr0@ax)*ax); le=np.cross(ax,fr); r=smooth(np.nan_to_num(around(Bb,c,ax,fr,inside=True,r0=0.17),nan=0.09),3); place[nm]=dict(c=c,ax=ax,fr=fr,le=le,r=r)
    global B,AV,AT,An,kd,AW
    for nm,half in(("foam1",0.075),("foam2",0.075)): q=place[nm]; cinch(Q["parts"],q["c"],q["ax"],q["fr"],q["r"]+0.013,half,0.050,only=own)
    keepout(Q["parts"],0.006); B,AV,AT=tree(allp); An=vnormals(AV,AT); kd=cKDTree(AV); AW=np.vstack([p["W"] for p in allp]); th_=np.linspace(0,2*np.pi,96,endpoint=False)
    loop=lambda q,o: q["c"]+(np.cos(th_)*(q["r"]+o))[:,None]*q["fr"]+(np.sin(th_)*(q["r"]+o))[:,None]*q["le"]
    def to(lst,n0): lst.extend(WEB[n0:]); del WEB[n0:]
    n0=len(WEB)
    for nm in("foam1","foam2"): strap(loop(place[nm],0.014)[::4],0.150,thick=0.0060,closed=True,u=(0.02,0.48),stiff=6,reach=0.05,lift=0.0010,axis=(place[nm]["c"],place[nm]["ax"]))
    to(BRC,n0)
    m0_=len(MET)
    B2=[dict(V=p["V"],T=p["T"]) for p in BRC]; B,AV,AT=tree([dict(V=p["V"],T=p["T"]) for p in allp]+B2); An=vnormals(AV,AT); kd=cKDTree(AV); AW=np.vstack([AW]+[p["W"] for p in BRC]); n0=len(WEB); bars={}
    for nm in "abcd":
        C,t,N,S=strap(loop(place[nm],0.022)[::4],0.038,thick=0.0024,closed=True,u=(0.52,0.98),stiff=5,reach=0.05,lift=0.0046,axis=(place[nm]["c"],place[nm]["ax"])); q=place[nm]
        for sg in(1,-1): i=((C-q["c"])@(np.array([1.0,0,0])*sg)).argmax(); bars[nm,sg]=(C[i]*1.0,N[i]*1.0)
        i=((C-q["c"])@np.array([0.55,-0.85,0.0])).argmax(); n1=len(MET); buckle(C[i],t[i],N[i],0.023,0.013,0.0017)
    to(BRC,n0); n0=len(WEB)
    for sg in(1,-1):                                                                                        # the bars run under the straps: from above the upper one to below the lowest
        a,b_,c_,d_=(bars[k,sg][0] for k in "abcd"); out=np.array([1.0*sg,0,0]); up=nrm(a-b_); dn=nrm(d_-c_); kn=0.5*(b_+c_)+out*0.004; path=np.array([a+up*0.040,a,b_,kn,c_,d_,d_+dn*0.036])-out*0.0035; cur=resample(path,0.006); n=len(cur); t=np.gradient(cur,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); N=np.broadcast_to(out,(n,3)); N=N-(N*t).sum(1,keepdims=True)*t; N/=np.linalg.norm(N,axis=1,keepdims=True); S=np.cross(t,N); w,h=0.0105,0.0017; pr=[(-w,-h),(-w,h),(w,h),(w,-h),(-w,-h)]; V=np.stack([cur+S*x+N*y for x,y in pr],1); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(cur,axis=0),axis=1))]); UV=np.stack(np.broadcast_arrays(np.array([0,0.07,0.49,0.56,0.98])[None]*0.4,(L/0.05)[:,None]),2).reshape(-1,2); T=[]
        for i in range(n-1):
            for k in range(4): q=i*5+k; T+= [(q,q+1,q+6),(q,q+6,q+5)]
        T+= [(0,2,1),(0,3,2),(5*(n-1),5*(n-1)+1,5*(n-1)+2),(5*(n-1),5*(n-1)+2,5*(n-1)+3)]; V=V.reshape(-1,3); T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); cc=np.repeat(cur,5,0)[T].mean(1); T=T if (fn*(V[T].mean(1)-cc)).sum()>0 else T[:,::-1]; MET.append(dict(V=V,T=T,UV=UV[T],W=weigh(V,False)))
        disc(kn-out*0.004,out,0.031,0.0085); disc(kn+out*0.0043,out,0.0085,0.0030)
    pickle.dump(bars,open("out/theo2_brace_places.pkl","wb"))
    leg_=Q["parts"][0]; bone_=lambda n: np.eye(len(names))[names.index(n)]                                   # the cloth under the foam goes with it, or it comes through on the inside of the thigh
    for nm,bn_ in(("foam1","thigh_l"),("foam2","calf_l")):
        q=place[nm]; v_=leg_["V"]-q["c"]; h_=v_@q["ax"]; rd=np.linalg.norm(v_-np.outer(h_,q["ax"]),axis=1); w_=np.clip(1-(np.abs(h_)-0.080)/0.055,0,1); w_=w_*w_*(3-2*w_)*(leg_["V"][:,0]>0.001)*np.clip((0.185-rd)/0.02,0,1); leg_["W"]=leg_["W"]*(1-w_[:,None])+bone_(bn_)[None]*w_[:,None]
    mine=np.array([n_.startswith(("thigh","calf")) and n_.endswith("_l") for n_ in names]); th_i=names.index("thigh_l")                     # it belongs to the left leg alone, whatever the cloth between the thighs does
    for p in BRC+MET[m0_:]: w_=p["W"]*mine; t_=w_.sum(1,keepdims=True); p["W"]=np.where(t_>1e-3,w_/np.maximum(t_,1e-9),np.eye(len(names))[th_i][None])
def glasses():
    """His reading glasses (the pair of okafor_glasses.py), open, hanging by a cord round his neck on the straps of the chest: the arms point up along him, the frame stands off the belly."""
    global B
    D=pickle.load(open("out/okafor_glasses.pkl","rb")); Bw,_,_=tree([dict(V=p["V"],T=p["T"]) for p in allp+WEB]); B0_=Bw; mid=np.array([0,-0.1130,1.5920]); turn=lambda a: np.array([[1.0,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
    allv=np.vstack([p["V"] for p in D["parts"]])-mid; z0=1.252; best=None
    for a in np.radians(np.arange(56,87,3.0)):
        V=allv@turn(a).T+[0.004,0,z0]; gap=[]
        for v in V[::7]: h=ray(Bw,[v[0],-0.6,v[2]],[0,1.0,0],1.0)[0]; gap.append(v[1]-h[1] if h is not None else -1)
        dy=-(max(gap)+0.0025); e=np.mean(np.abs(np.array(gap)[np.array(gap)>-0.9]+dy))
        if best is None or e<best[0]: best=(e,a,dy)
    e,a,dy=best; M=turn(a); at_=np.array([0.004,dy,z0]); print("glasses hang at %.0f degrees, y %.3f"%(np.degrees(a),dy)); c=np.array([0.0,at_[1],z0+0.05]); w1=weigh(np.repeat(c[None],4,0),True)[:1]
    move=lambda P: [dict(V=(p["V"]-mid)@M.T+at_,T=np.asarray(p["T"]),UV=p["UV"],W=np.repeat(w1,len(p["V"]),0)) for p in P]; ln=D["lens"]; ln=ln if isinstance(ln,list) else [ln]; write("glasses",move(D["parts"]),"Theo_Glasses"); write("lens",move(ln),"Theo_Lens")
    q=(allv@M.T+at_); tip=[q[(q[:,0]*sg>0.05)&(q[:,2]>q[:,2].max()-0.004)].mean(0) for sg in(1,-1)]; half=[]
    for x,y,z in((0.074,-0.175,1.412),(0.092,-0.125,1.446),(0.108,-0.062,1.474),(0.108,0.004,1.494),(0.086,0.060,1.506),(0.046,0.092,1.513),(0.0,0.102,1.516)):              # up between strap and collar, and round the collar's foot
        e_=nrm(np.array([x,y-0.012,0.0])); h=B0_.find_nearest(Vector((x+e_[0]*0.03,y+e_[1]*0.03,z)),0.2); half.append(np.array(h[0])+(e_*0.8+[0,0,0.35])*0.0036)
    half=np.array(half); path=np.vstack([tip[0]+[0,0,-0.004],tip[0]+[0,0,0.004],half,half[:-1][::-1]*[-1,1,1],tip[1]+[0,0,0.004],tip[1]+[0,0,-0.004]]); tube(path,0.0017,seg=8,mat=WEB,u=(0.76,0.99),W=lambda V: weigh(V,False))
    for t_ in tip: tube([t_+[0,0,-0.010],t_+[0,0,0.004]],0.0032,seg=8,mat=WEB,u=(0.76,0.99),W=lambda V: np.repeat(w1,len(V),0))
def ring_(open_):
    """The steel ring at the belt that everything hangs on: 9 mm steel, oval, a sleeve on its right side that is screwed over the gap. Open: the sleeve stands under the gap, the thread shows."""
    out=[]; r,a,st_=0.0045,0.0240,0.0165; c=front+np.array([0,-0.0165,-0.0100]); ex=np.array([1.0,0,0]); ez=nrm(np.array([0,0.10,1.0])); bone=np.zeros(len(names)); bone[names.index("pelvis")]=1; W_=lambda V: np.repeat(bone[None],len(V),0); p2=lambda x,z: c+ex*x+ez*z
    arc_=[(-a,0.0165)]+[(-a*np.cos(q),st_+a*np.sin(q)) for q in np.linspace(0,np.pi,15)]+[(a,0.0),(a,-0.010)]+[(a*np.cos(q),-st_-a*np.sin(q)) for q in np.linspace(0,np.pi,15)]+[(-a,-0.0165)]
    P=[p2(-a,0.0150 if open_ else 0.006)]+[p2(x,z) for x,z in arc_[1:-1]]+[p2(-a,0.0030)]; tube(P,r,seg=14,mat=out,u=(0.0,0.6),W=W_)
    def lathe(z0,z1,f,step,seg=18):
        zz=np.arange(z0,z1+1e-9,step); g=np.linspace(0,2*np.pi,seg+1); ey=np.cross(ez,ex); V=np.array([[p2(-a,z)+(np.cos(q)*ex+np.sin(q)*ey)*f(z,q) for q in g] for z in zz]); m=seg+1; T=[]
        for i in range(len(zz)-1):
            for k in range(seg): q=i*m+k; T+= [(q,q+1,q+m),(q+1,q+m+1,q+m)]
        V=V.reshape(-1,3); T=np.array(T); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); o=V[T].mean(1)-p2(-a,0.0); o=o-np.outer(o@ez,ez); T=T if (fn*o).sum()>0 else T[:,::-1]; UV=np.stack([np.tile(g/(2*np.pi)*0.6,len(zz)),np.repeat(zz/0.05,m)],1); out.append(dict(V=V,T=T,UV=UV[T],W=W_(V)))
    thread=lambda z,q: 0.0046+0.00042*np.sin(2*np.pi*(z/0.00125)+q); lathe(-0.0215 if open_ else -0.0205,0.0032,thread,0.0003); lathe(0.0148,0.0185,thread,0.0003)
    hexa=lambda q: 0.0076/np.maximum(np.cos((q+np.pi/6)%(np.pi/3)-np.pi/6),0.80); z0=-0.0245 if open_ else -0.0080; L_=0.0245
    def nut(z,q): k=min(z-z0,z0+L_-z); return min(hexa(q),0.0060+max(k,0)*0.9) if k>0.0002 else 0.0049
    lathe(z0,z0+L_,nut,0.00035*2,24); return out
if __name__=="__main__" and BARE:
    del WEB[:]; del MET[:]; brace(); write("brace",BRC,"Theo_Brace"); [pickle.dump(D_,open("out/theo3_%s.pkl"%g_,"wb"),protocol=4) for D_,g_ in((J,"jacket"),(Q,"workpants"))]; glasses(); write("webbing",WEB,"Theo_Webbing"); write("metal",MET,"Theo_Metal")
elif __name__=="__main__":
    chest=onto((0,-0.3,zb+(0.135 if OWNER=="Eli" else 0.158))); hang("Croll",np.array([[0,-1.0,0],[1,0,0],[0,0,1]]),chest+[0,-0.036,0],7000)
    side=lambda sg,a: belt["c"]+(np.cos(np.radians(a))*belt["fr"]+np.sin(np.radians(a))*sg*le)*(np.interp((a*sg)%360/360*n,np.arange(n+1),np.append(rb,rb[0]))+0.040)
    for nm,sg,a,top,off in(("HandAscender",-1,84,0.150,0.012),("Descender",1,84,0.158,0.004)):
        o=nrm((side(sg,a)-belt["c"])*[1,1,0]); f_=np.cross(o,[0,0,1.0]); M=np.column_stack([o,f_*(1 if np.dot(np.cross(o,f_),[0,0,-1.0])>0 else -1),[0,0,-1.0]]); tilt=0.10; hang(nm,M,side(sg,a)+o*off-[0,0,top+0.052],9000,"pelvis")
    (brace(),write("brace",BRC,"Theo_Brace")) if OWNER=="Theo" else None                      # it draws the leg of the suit in
    pickle.dump(J,open("out/%s_jacket.pkl"%cache,"wb"),protocol=4); pickle.dump(Q,open("out/%s_workpants.pkl"%cache,"wb"),protocol=4); (glasses(),write("ringopen",ring_(True),"Theo_RingOpen"),write("ringshut",ring_(False),"Theo_RingShut")) if OWNER=="Theo" else None; write("webbing",WEB,OWNER+"_Webbing"); write("metal",MET,OWNER+"_Metal"); pickle.dump(dict(front=front,S0=S0,D0=D0,belt=bc,beltn=bn),open("out/%s_harness_places.pkl"%cache,"wb"))
