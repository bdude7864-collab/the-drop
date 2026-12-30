"""python3 okafor_linen.py <body.fbx> : what Mr Okafor wears that is too small or too stiff for a fallen shell, laid on the finished garments: the shirt's collar, a
size too wide by now, the narrow tie in its knot, the shirt's cuffs, five leather buttons, the biro in the breast pocket, and on each ankle the gathered end of the
carrier bag with its handles knotted in front. Writes out/okafor_linen.pkl for export_kit.py and fig.py, and tex/T_Okafor_Linen_{BC,N,ORM}.png (one atlas, 2048).
Run it after dress.py for "buttoned", "flannels" and "bags". Lengths in millimetres where a chart is painted, in metres where something is placed."""
import sys, os, pickle, numpy as np, cv2, bpy
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals, noise
from glove_tex import srgb, sstep, noise2, thread
import okafor
b=Body(sys.argv[1],"okafor"); S=2048; rng=np.random.default_rng(31); parts=[]; charts=[]; X_,Y_,Z_=np.eye(3)
load=lambda g: pickle.load(open("out/okafor_%s.pkl"%g,"rb"))
top,bags,legs=load("buttoned"),load("bags"),load("flannels")
def joined(D): n=np.cumsum([0]+[len(p["V"]) for p in D["parts"]]); return np.vstack([p["V"] for p in D["parts"]]),np.vstack([np.asarray(p["T"])+k for p,k in zip(D["parts"],n)]),np.vstack([p["W"] for p in D["parts"]])
names=list(top["names"]); [names.append(n) for D in (bags,legs) for n in D["names"] if n not in names]
def weigher(D):
    V,T,W=joined(D); w=np.zeros((len(V),len(names))); w[:,[names.index(n) for n in D["names"]]]=W; k=cKDTree(V)
    def f(P): d,j=k.query(P,k=6); q=1/(d+0.003)**2; q/=q.sum(1,keepdims=True); return np.einsum("nk,nkb->nb",q,w[j])
    return f
onTop,onBag=weigher(top),weigher(bags)
def bvh(V,T): return BVHTree.FromPolygons([tuple(map(float,q)) for q in V],[tuple(map(int,q)) for q in T])
TV,TT=np.asarray(top["parts"][0]["V"]),np.asarray(top["parts"][0]["T"]); OUT=bvh(TV,TT)                          # the garment as it is seen
d=np.load("out/okafor_buttoned.npz",allow_pickle=True); X0,V0=d["X"],d["start"]; info=d["info"][0]; FT=np.array([t for f in d["F"] for t in ((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(set(t))==3]); SHIRT=bvh(X0,FT)      # and without what stands up from it: the shirt
K=okafor.Top(b,info); L_=info["L"]/1000
def ray(tree,p,dirn=(0,1.0,0)):
    h=tree.ray_cast(Vector(tuple(map(float,p))),Vector(dirn)); return (None,None) if h[0] is None else (np.array(h[0]),np.array(h[1])*(1 if np.dot(h[1],dirn)<0 else -1))
def fallen(x,z):
    """Where a point of the front, given in the cut's own millimetres, came to lie."""
    m=np.flatnonzero((V0[:,1]<b.h("spine_03")[1])&(np.abs(V0[:,0])<0.17)); q,j=cKDTree(V0[m][:,[0,2]]).query([x/1000,z/1000],k=5); w=1/(q+1e-4)**2; p=(X0[m][j]*w[:,None]).sum(0)/w.sum(); return ray(OUT,p-Y_*0.10)
# --- the atlas: every chart is a rectangle with its own millimetres
class Chart:
    def __init__(s,w,h,dens,paint): s.w,s.h,s.d,s.paint=w,h,dens,paint; charts.append(s)
    def uv(s,a,c): return np.stack([(s.x+np.asarray(a)*s.d)/S,1-(s.y+np.asarray(c)*s.d)/S],-1)
def place():
    x=y=6; shelf=0
    for c in sorted(charts,key=lambda c:-c.h*c.d):
        w,h=int(c.w*c.d)+1,int(c.h*c.d)+1
        if x+w+8>S: x=6; y+=shelf+10; shelf=0
        c.x,c.y=x,y; x+=w+10; shelf=max(shelf,h)
        assert x<=S+10 and y+h<S,"the atlas is full"
def grid(R,a,c,ch,wt,out=None,turn=False):
    """rows (m,n,3) with their place (a,c) in the chart -> a part; out: a point inside, which the faces look away from (or a function of them)."""
    m,n=R.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); q=(i*n+j).ravel(); T=np.concatenate([np.stack([q,q+1,q+n+1],1),np.stack([q,q+n+1,q+n],1)]); V=R.reshape(-1,3); nn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); keep=np.linalg.norm(nn,axis=1)>1e-12; T,nn=T[keep],nn[keep]
    if out is not None and (nn*(V[T].mean(1)-out)).sum()<0: T=T[:,::-1]
    if turn: T=T[:,::-1]
    parts.append(dict(V=V,T=T,at=(ch,np.broadcast_to(a,(m,n)).ravel(),np.broadcast_to(c,(m,n)).ravel()),W=wt)); return parts[-1]
def gridn(R): q=np.gradient(R,axis=1); p=np.gradient(R,axis=0); n=np.cross(q,p); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)
def cloth_noise(a,c,seed): return noise(np.stack([a/9.0+seed,c/9.0,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape),noise(np.stack([a/31.0+seed,c/31.0,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape),noise(np.stack([a/1.3+seed,c/1.3,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape)
def cotton(a,c,seed=0.0):
    f,m,p=cloth_noise(a,c,seed); wv=np.sin(a*2*np.pi/0.62)*np.sin(c*2*np.pi/0.62); col=okafor.COTTON*(0.95+0.05*wv+0.025*p+0.03*m)[...,None]; return col,0.05*wv+0.10*f+0.22*m,np.full(a.shape,0.82)+0.02*p,np.ones(a.shape)
def row(col,H,dd,k,pitch=2.2,length=1.6,w=0.26): t,hh,_,g=thread(dd,k,pitch=pitch,length=length,w=w); return col*(1-0.13*g[...,None])*(1-0.06*t[...,None]),H+hh*0.40-0.05*g
# --- the collar
cn,nn,_=b.neck(); STAND=34.0; FOLD=5.0; NC=73; G0=4.0; side=np.linspace(-1,1,NC); g=np.sign(side)*(G0+(180-G0)*(1-np.abs(side))); g[NC//2]=180.0                                     # from her... his right point round the back to his left one
hb=lambda a: np.where(np.abs(a)>90,0.0335,0.0335-0.0065*np.cos(np.radians(a)))                                                                                                      # the stand is lower in front
R0,fr,le=b.ring(cn-nn*0.003,nn,g); R1,_,_=b.ring(cn+nn*0.026,nn,g); smooth=lambda r: np.convolve(np.concatenate([r[:4][::-1],r,r[-4:][::-1]]),np.ones(9)/9,"valid"); R0,R1=smooth(R0),smooth(R1); ease=0.0085+0.0035*np.clip(np.cos(np.radians(g)),0,1)
dirn=np.cos(np.radians(g))[:,None]*fr+np.sin(np.radians(g))[:,None]*le; away=(-np.sin(np.radians(np.abs(g)))[:,None]*fr+(np.sign(g)*np.cos(np.radians(g)))[:,None]*le); ht=hb(g); q=np.clip((78-np.abs(g))/72,0,1); q2=q*q*(3-2*q)
r_at=lambda h: R0+(R1-R0)*np.clip(h/0.026,0,1.2)+ease
stand=[cn+dirn*(r_at(h)+o)[:,None]+np.outer(h,nn) for h,o in((np.full(NC,-0.030),0.052),(np.full(NC,-0.022),0.036),(np.full(NC,-0.013),0.019),(np.full(NC,-0.004),0.002),(ht*0.35,0.0),(ht*0.75,0.0002),(ht*0.95,0.0008),(ht+0.0012,0.0022))]
F0=cn+dirn*(r_at(ht)+0.0042)[:,None]+np.outer(ht+0.0002,nn); LEN=0.044+0.026*q2+0.013*np.exp(-((np.abs(g)-88)/38.0)**2);                               # longer over the shoulders, down over the edge of the wool
SWAY=0.033*q**2.2; NV=11; vv=np.linspace(0,1,NV); dn=-nn*(1-q2)[:,None]+np.array([0,-0.10,-0.99])*q2[:,None]; dn/=np.linalg.norm(dn,axis=1,keepdims=True)
S3=np.array([0,X0[:,1].mean(),0])
for r_,o in zip(stand[:3],(0.050,0.034,0.018)):                                                  # the shirt goes on under the wool, over the skin
    for j in range(NC):
        w_=nrm(dirn[j]*[1,1,0]); p_=stand[3][j]+w_*o-np.array([0,0,0.45*o]); h=SHIRT.find_nearest(Vector(tuple(map(float,p_))),0.2); f_=FT[h[2]]; n_=nrm(np.cross(X0[f_[1]]-X0[f_[0]],X0[f_[2]]-X0[f_[0]])); n_=n_ if n_@((np.array(h[0])-S3)*[1,1,0])+0.6*n_[2]>0 else -n_; r_[j]=np.array(h[0])-n_*0.0040
YR=np.array(stand[:5]); q_=np.arange(4*NC).reshape(4,NC)[:,:-1].ravel(); YV=YR.reshape(-1,3); YT=np.vstack([np.column_stack([q_,q_+1,q_+NC+1]),np.column_stack([q_,q_+NC+1,q_+NC])]); YN=np.cross(YV[YT[:,1]]-YV[YT[:,0]],YV[YT[:,2]]-YV[YT[:,0]]); YN/=np.maximum(np.linalg.norm(YN,axis=1,keepdims=True),1e-12); YN=np.where(((YN*((YV[YT].mean(1)-cn)*[1,1,0])).sum(1)+0.05*YN[:,2]<0)[:,None],-YN,YN); YOKE=bvh(YV,YT)      # the leaf falls over this too
leaf=np.array([F0+dirn*(0.0032*np.sin(min(v*5,1)*np.pi/2))+dn*(LEN*v)[:,None]+away*(SWAY*v**1.15)[:,None] for v in vv]); TN=vnormals(TV,TT); TN=TN if (TN*(TV-np.column_stack([TV[:,0]*0.6,np.full(len(TV),TV[:,1].mean()),TV[:,2]]))).sum()>0 else -TN
for it in range(10):
    for i in range(1,NV):
        for j in range(NC):
            h=OUT.find_nearest(Vector(tuple(map(float,leaf[i,j]))),0.09)
            if h[0] is None: continue
            t=TT[h[2]]; n_=nrm(TN[t].mean(0)); s=(leaf[i,j]-np.array(h[0]))@n_
            if s<0.0032: leaf[i,j]+=n_*min(0.0032-s,0.006)
            h=YOKE.find_nearest(Vector(tuple(map(float,leaf[i,j]))),0.03)
            if h[0] is not None and i>1: s=(leaf[i,j]-np.array(h[0]))@YN[h[2]]; leaf[i,j]+=YN[h[2]]*min(max(0.0030-s,0),0.006)
    if it<9: a=leaf.copy(); a[1:-1,1:-1]=leaf[1:-1,1:-1]*0.5+0.125*(leaf[:-2,1:-1]+leaf[2:,1:-1]+leaf[1:-1,:-2]+leaf[1:-1,2:]); a[-1,1:-1]=leaf[-1,1:-1]*0.5+0.25*(leaf[-1,:-2]+leaf[-1,2:]); leaf=a
for _ in range(6):                                                                                # no tooth in the edge where it leaves the shoulder
    a=leaf.copy()
    for i in range(NV//2,NV): a[i,2:-2]=(leaf[i,:-4]+2*leaf[i,1:-3]+3*leaf[i,2:-2]+2*leaf[i,3:-1]+leaf[i,4:])/9
    leaf=a
al=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(F0,axis=0),axis=1))])*1000; LC=al[-1]; ll=np.concatenate([np.zeros((1,NC)),np.cumsum(np.linalg.norm(np.diff(leaf,axis=0),axis=2),axis=0)])*1000
def collar_paint(a,c):
    col,H,ro,ao=cotton(a,c,3.0); edge=np.interp(a.ravel(),al,ll[-1]).reshape(a.shape)+STAND+FOLD-c; front=np.minimum(a,LC-a); sway=np.interp(np.minimum(a,LC-a).ravel(),al[:NC//2],(SWAY*1000)[:NC//2]).reshape(a.shape); out=c>STAND+FOLD*0.5
    for dd,k in((np.where(out,edge-5.0,99.0),a),(np.where(out,front-5.0,99.0),c),(np.where(~out,c-STAND+6,99.0),a)): col,H=row(col,H,dd,k)
    H=H+0.35*sstep(0.0,3.0,np.minimum(edge,front+1.5))*out; fold=np.exp(-((c-STAND-2.0)/5.5)**2); f,m,p=cloth_noise(a,c,9.0); grime=np.clip(fold*(0.34+0.16*m)+0.16*np.exp(-(np.clip(edge,0,None)/2.2)**2)*out,0,0.6); col=col*(1-grime[...,None])+np.float32([0.33,0.275,0.19])*grime[...,None]; col=col*(1-0.30*sstep(STAND*0.7,2.0,c))[...,None]; ao=ao*(1-0.45*sstep(STAND*0.8,0.0,c)); return col,H,ro,ao
COL=Chart(LC,STAND+FOLD+ll[-1].max()+3,3.95,collar_paint); PLAIN=Chart(60,40,5.0,lambda a,c: cotton(a,c,21.0))
rows=np.array(stand+[F0]); cc=np.array([np.zeros(NC),np.full(NC,1.0),np.full(NC,2.0),np.full(NC,3.0),np.full(NC,STAND*0.35),np.full(NC,STAND*0.75),np.full(NC,STAND*0.95),np.full(NC,STAND+1.5),np.full(NC,STAND+FOLD)]); inner=grid(rows,al,cc,COL,None,None); mid=cn+nn*0.015; nq=np.cross(inner["V"][inner["T"][:,1]]-inner["V"][inner["T"][:,0]],inner["V"][inner["T"][:,2]]-inner["V"][inner["T"][:,0]]); up_=inner["T"].min(1)>=4*NC; inner["T"]=inner["T"][:,::-1] if (nq*(inner["V"][inner["T"]].mean(1)-mid))[up_].sum()>0 else inner["T"]     # it is seen from inside, round the neck
outer=grid(rows+dirn[None]*np.array([0.0004]*3+[0.0008]*4+[0.0004,0.0])[:,None,None]+nn*np.array([0.0]*7+[0.0004,0.0003])[:,None,None],al,cc,COL,None,None); outer["T"]=inner["T"][(inner["T"]<8*NC).all(1)][:,::-1].copy()                    # the same from outside: the game draws only the front of a face, and beside the knot one sees the band and the shirt under it
N=gridn(leaf); N=N if (N[2:]*dirn[None]).sum()>0 else -N; th=0.0011; o_=leaf+N*th*np.minimum(1,vv*8)[:,None,None]; i_=leaf-N*th; grid(o_,al,STAND+FOLD+ll,COL,None,mid-nn*0.03)
und=np.array([o_[-1],leaf[-1]+(leaf[-1]-leaf[-2])*0.09,i_[-1],i_[-2]-N[-2]*0.0006,i_[-3]-N[-3]*0.0014]); grid(und,(al*0.35)%60*0+np.linspace(1,59,NC),np.array([[2.0],[3.0],[4.5],[11.0],[17.0]]),PLAIN,None,None); u=parts[-1]; nq=np.cross(u["V"][u["T"][:,1]]-u["V"][u["T"][:,0]],u["V"][u["T"][:,2]]-u["V"][u["T"][:,0]]); lo=u["V"][u["T"]].mean(1); u["T"]=u["T"][:,::-1] if (nq*(-N.reshape(-1,3)[cKDTree(leaf.reshape(-1,3)).query(lo)[1]])).sum()<0 else u["T"]
for j in(0,NC-1): e=np.array([o_[:,j],i_[:,j]]).transpose(1,0,2); grid(e,np.array([[1.0,3.0]]),(vv*36+2)[:,None],PLAIN,None,leaf[NV//2,NC//2]*[1,0,0]+[0,0.05,cn[2]])
shut=np.stack([rows[0:9,0],rows[0:9,0]*0.5+rows[0:9,-1]*0.5,rows[0:9,-1]],1)+fr*0.0008; [grid(shut,np.array([[2.0,8.0,14.0]]),np.array([1.0,5.0,9.0,13.0,18.0,25.0,31.0,35.0,38.0])[:,None],PLAIN,None,None,turn=k) for k in(False,True)]      # the band is buttoned behind the knot
for p in parts: p["W"]=onTop(p["V"])
# --- the tie: its knot sits in the gap of the collar, its blade lies on the shirt and goes under the wool
kt=cn+fr*(r_at(ht)[0]+0.0072)+nn*(ht[0]+0.0040); s_,n_=ray(SHIRT,np.array([0.0,-0.4,kt[2]-0.040])); kb=s_+n_*0.0075; ax=nrm(kb-kt); KH=np.linalg.norm(kb-kt); sx=nrm(np.array([1.0,0,0.10])-(np.array([1.0,0,0.10])@ax)*ax); fwd=nrm(np.cross(ax,sx)); fwd=fwd if fwd[1]<0 else -fwd; ph=np.linspace(0,2*np.pi,25); KR=[]
for k in np.linspace(0,1,10): w_=np.interp(k,[0,0.12,0.5,0.9,1],[0.0138,0.0182,0.0162,0.0112,0.0090]); dp=np.interp(k,[0,0.12,0.5,0.9,1],[0.0052,0.0082,0.0084,0.0066,0.0046]); e=0.72; co,si=np.cos(ph),np.sin(ph); KR.append(kt+ax*KH*k+sx*0.0010*np.sin(k*4)+np.outer(np.sign(si)*np.abs(si)**e*w_,sx)+np.outer(np.sign(co)*np.abs(co)**e*dp,fwd))
RED=np.float32([0.0620,0.0068,0.0088])
def silk(a,c,seed):
    f,m,p=cloth_noise(a,c,seed); tw=0.5+0.5*np.sin((a+c)*2*np.pi/1.15); i,j=np.floor(a/5.0),np.floor(c/5.0); x,y=a-(i+0.5)*5.0,c-(j+0.5)*5.0; dot=sstep(0.80,0.45,np.abs(x)+np.abs(y))*(((i+j)%2)>0.5); col=RED*(0.80+0.34*tw+0.05*p+0.08*m)[...,None]; col=col*(1-dot[...,None]*0.5)+np.float32([0.150,0.040,0.034])*dot[...,None]*0.5; return col,0.05*tw+0.10*dot+0.10*f+0.18*m,np.full(a.shape,0.62)+0.05*(1-tw)+0.02*m,np.ones(a.shape)
def knot_paint(a,c):
    col,H,ro,ao=silk(a*0.8+c*0.6,c*0.8-a*0.6,5.0); d_=(c-9.0-0.30*(a-33)); lap=sstep(-0.6,0.6,d_); H=H+0.30*lap; cre=np.exp(-(d_/1.2)**2); f,m,p=cloth_noise(a,c,13.0); pull=np.sin((a-33)*0.55+c*0.12)*0.20*sstep(10,30,c); col=col*(1-0.45*cre)[...,None]; rub=np.clip(0.30*sstep(0.1,1.0,m),0,1)[...,None]; return col*(1-rub)+(col*1.3+0.012)*rub,H+pull,ro,ao*(1-0.4*cre)
KR=[kt-ax*0.0006+(KR[0]-kt)*0.05,kt-ax*0.0004+(KR[0]-kt)*0.72]+KR; KN=Chart(66,44,6.0,knot_paint); grid(np.array(KR),(ph/(2*np.pi)*66)[None],np.concatenate([[0.5,2.0],np.linspace(0.06,1,10)*42])[:,None],KN,None,(kt+kb)/2); parts[-1]["W"]=onTop(np.repeat((kt+kb)[None]/2,len(parts[-1]["V"]),0))
zv=fallen(0.0,K.zv)[0][2]; z1=zv-0.050; z0=kb[2]+0.005; NB=26; ws=np.linspace(-1,1,11); BL=[]; bl=(z0-z1)*1000
for k in np.linspace(0,1,NB):
    z=z0+(z1-z0)*k; hw=np.interp((z0-z)*1000,[0,18,150,260],[0.0085,0.0135,0.0245,0.0285]); under=np.clip((zv+0.030-z)/0.045,0,1); r_=[]
    for u in ws:
        s_,n_=ray(SHIRT,np.array([u*hw+0.0015,-0.45,z])); dimple=0.0030*np.exp(-(u/0.30)**2)*np.exp(-((z0-z)/0.026)**2); r_.append(s_+n_*(0.0034+0.0016*(1-u*u)-dimple+0.0042*np.exp(-((z0-z)/0.030)**2)-0.0083*under))
    BL.append(r_)
BL=np.array(BL); ok=np.flatnonzero((BL[:,:,1]<-0.045).all(1))[0]+1                                              # above the shirt's own neck there is nothing to lie on: from there straight up into the knot
for i in range(ok): t_=i/ok; BL[i]=(kb+sx*0.0+np.outer(ws*0.0080,X_)+np.array([0,-0.0015,0.004]))*(1-t_)+BL[ok]*t_
for _ in range(3): BL[1:-1]=0.5*BL[1:-1]+0.25*(BL[:-2]+BL[2:])
def blade_paint(a,c): col,H,ro,ao=silk(a,c,17.0); e=np.minimum(a,60-a); H=H+0.5*sstep(0,2.2,e); fold=np.exp(-((a-30-1.5*np.sin(c/22))/2.4)**2)*sstep(70,8,c); col=col*(1-0.35*fold)[...,None]; H=H-0.5*fold; return col,H,ro,ao*(1-0.35*fold)*(1-0.4*sstep(9,0,c))
BC_=Chart(60,bl+2,4.6,blade_paint); hw_=np.array([np.interp((z0-(z0+(z1-z0)*k))*1000,[0,18,150,260],[8.5,13.5,24.5,28.5]) for k in np.linspace(0,1,NB)]); N=gridn(BL); N=N if N[...,1].sum()<0 else -N; back=np.array([0,1.0,0]); grid(BL,30+ws[None]*hw_[:,None],(np.linspace(0,1,NB)*bl)[:,None],BC_,None,BL.mean((0,1))+back*0.3)
for j in(0,-1): grid(np.stack([BL[:,j],BL[:,j]-N[:,j]*0.0030],1),np.array([[1.0,3.0]])+(0 if j==0 else 55),(np.linspace(0,1,NB)*bl)[:,None],BC_,None,BL[:,5].mean(0))
for p in parts[-3:]: p["W"]=onTop(p["V"])
# --- cuffs
def cuff_paint(a,c):
    col,H,ro,ao=cotton(a,c,41.0); e=np.where(c<28,28-c,c-28)
    for dd in(e-4.5,): col,H=row(col,H,np.where(c>28,dd,99.0),a)
    f,m,p=cloth_noise(a,c,44.0); g_=np.clip(np.exp(-(e/3.2)**2)*(0.42+0.2*m),0,0.7); col=col*(1-g_[...,None])+np.float32([0.27,0.225,0.155])*g_[...,None]; but=np.hypot(a-200,c-46); m_=sstep(5.2,4.7,but); col=col*(1-m_[...,None])+np.float32([0.62,0.60,0.55])*m_[...,None]; return col,H+1.0*m_,ro*(1-m_)+0.42*m_,ao*(1-0.6*sstep(16,0,c))*(1-0.5*sstep(40,60,c))
CU=Chart(214,62,4.0,cuff_paint); gc=np.radians(np.linspace(0,360,41))
for sd,sg in(("l",1),("r",-1)):
    W0,E0=b.h("hand_"+sd),b.h("lowerarm_"+sd); f_=nrm(W0-E0); up=nrm(Z_-(Z_@f_)*f_); si=np.cross(f_,up)*sg; q_=b.V-W0; t_=q_@f_; r_=q_-np.outer(t_,f_); m_=(np.abs(t_+0.006)<0.009)&(np.linalg.norm(r_,axis=1)<0.06); an=np.arctan2(r_[m_]@si,r_[m_]@up); rd=np.linalg.norm(r_[m_],axis=1); rad=np.array([np.percentile(rd[np.abs((an-t+np.pi)%(2*np.pi)-np.pi)<0.35],85) for t in gc]); rad=np.convolve(np.concatenate([rad[-4:-1],rad,rad[1:4]]),np.ones(7)/7,"valid"); d_=np.cos(gc)[:,None]*up+np.sin(gc)[:,None]*si
    prof=[(-0.022,0.0012),(-0.004,0.0026),(0.0052,0.0046),(0.0066,0.0058),(0.0052,0.0070),(-0.0035,0.0062),(-0.024,0.0016)]; cv_=[2.0,20.0,26.0,28.0,30.0,45.0,61.0]; R=np.array([W0+f_*(t+0.0007*np.sin(gc*3+1)[:,None])+d_*(rad+o)[:,None] for t,o in prof]); lo=R[:4]; hi=R[3:]; ga=gc/(2*np.pi)*212+1
    p=grid(lo,ga[None],np.array(cv_[:4])[:,None],CU,None); nq=np.cross(p["V"][p["T"][:,1]]-p["V"][p["T"][:,0]],p["V"][p["T"][:,2]]-p["V"][p["T"][:,0]]); p["T"]=p["T"][:,::-1] if (nq*(p["V"][p["T"]].mean(1)-W0)).sum()>0 else p["T"]; w=np.zeros((len(p["V"]),len(names))); w[:,names.index("lowerarm_twist_01_"+sd) if "lowerarm_twist_01_"+sd in names else names.index("lowerarm_"+sd)]=1; p["W"]=w
    h_=grid(hi,ga[None],np.array(cv_[3:])[:,None],CU,None,W0-f_*0.01); h_["W"]=w[:1].repeat(len(h_["V"]),0)
    for p_ in(p,h_): ww=onTop(W0[None]-f_*0.020); t=np.clip(((p_["V"]-W0)@f_+0.010)/0.022,0,1)[:,None]*0.55; hd=np.zeros((1,len(names))); hd[0,names.index("hand_"+sd)]=1; p_["W"]=ww*(1-t)+hd*t
# --- leather buttons: four strips plaited over a dome
def leather(a,c):
    x,y=a-12.5,c-12.5; r=np.hypot(x,y); u,v=(x+y)/np.sqrt(2),(x-y)/np.sqrt(2); i,j=np.floor(u/5.2+0.5),np.floor(v/5.2+0.5); over=((i+j)%2)>0.5; pu,pv=(u/5.2+0.5)%1-0.5,(v/5.2+0.5)%1-0.5; t=np.where(over,1-(np.abs(pu)*2)**3,1-(np.abs(pv)*2)**3); f,m,p=cloth_noise(a*3,c*3,55.0); col=np.float32([0.0620,0.0300,0.0140])*(0.42+0.75*np.clip(t,0,1))[...,None]*(1+0.16*f+0.10*m)[...,None]; rub=np.clip(sstep(0.55,1.0,t)*(0.35+0.3*m)*sstep(11,3,r),0,0.7)[...,None]; col=col*(1-rub)+np.float32([0.155,0.088,0.045])*rub; return col,1.15*np.clip(t,0,1)+0.05*p,np.full(a.shape,0.60)+0.10*(1-np.clip(t,0,1)),0.55+0.45*np.clip(t,0,1)
BT=Chart(25,25,9.0,leather); gb=np.linspace(0,2*np.pi,19)
for z in K.btn:
    s_,n_=fallen(0.8,z); x_=nrm(np.array([1.0,0,0])-n_*n_[0]); y_=np.cross(n_,x_); ro_=np.array([0.2,3.6,7.0,9.4,10.6,10.4,8.6]); hh=np.array([8.6,8.1,6.6,4.4,2.2,0.9,-1.5]); a0=rng.uniform(-0.3,0.3); R=np.array([s_+(np.cos(gb+a0)[:,None]*x_+np.sin(gb+a0)[:,None]*y_)*r/1000+n_*h/1000 for r,h in zip(ro_,hh)]); p=grid(R,12.5+np.cos(gb)[None]*np.minimum(ro_*1.1,12.0)[:,None],12.5+np.sin(gb)[None]*np.minimum(ro_*1.1,12.0)[:,None],BT,None,s_-n_*0.01); p["W"]=onTop(np.repeat(s_[None],len(p["V"]),0))
# --- the biro
def pen(a,c): f,m,p=cloth_noise(a*2,c*2,66.0); blue=np.float32([0.012,0.030,0.135])*(1+0.08*m)[...,None]; tip=sstep(0.8,-0.8,c-2.2)[...,None]; scr=(sstep(1.5,2.3,p*0.8+f*0.4)*0.4)[...,None]; return (blue*(1-0.3*tip))*(1-scr)+np.float32([0.10,0.12,0.20])*scr,0.03*p,np.full(a.shape,0.46)+0.06*f,np.ones(a.shape)
PN=Chart(30,62,6.0,pen); cx,cz,hx,hy=K.pk; s_,n_=fallen(cx+20,cz+hy-3); s2,_=fallen(cx+16,cz-14); up=nrm(s_-s2); bs=s_-n_*0.0016-up*0.012; x_=np.cross(up,n_); gp=np.linspace(0,2*np.pi,13); R=np.array([bs+up*h/1000+(np.cos(gp)[:,None]*x_+np.sin(gp)[:,None]*n_)*r/1000 for h,r in((-2,4.2),(28,4.1),(31.5,3.9),(33.2,3.0),(33.8,0.3))]); w=onTop(s_[None]); p=grid(R,(gp/(2*np.pi)*26)[None],np.array([40.0,10,5,2,0])[:,None],PN,None,bs+up*0.01); p["W"]=w.repeat(len(p["V"]),0)
cl=np.array([[[x*0.0014,y,h] for x,y in((-1,0.0),(-0.8,0.0007),(0.8,0.0007),(1,0.0))] for h,_ in((31.0,0),(30.2,0),(24,0),(8,0),(-3.0,0),(-4.2,0))]); of=np.array([4.0,6.1,6.6,6.4,6.2,5.4])/1000; R=np.array([[bs+up*q_[2]/1000+x_*q_[0]*1.25+n_*(o+q_[1]) for q_ in r_] for r_,o in zip(cl,of)]); p=grid(R,np.array([[8.0,9.5,12.5,14.0]]),np.linspace(4,44,6)[:,None],PN,None,bs-n_*0.02); p["W"]=w.repeat(len(p["V"]),0)
# --- the film: twisted handles round the ankle, the gathered end that stands up from them, a knot with two ears
def film(a,c):
    P=np.stack([a,c,np.zeros_like(a)],-1).reshape(-1,3); r1=(1-np.abs(noise(P/15.0+2))*2.2).reshape(a.shape); r2=(1-np.abs(noise(P/6.0+7))*2.2).reshape(a.shape); f,m,p=cloth_noise(a,c,77.0); H=1.0*np.clip(r1,0,1)**2+0.42*np.clip(r2,0,1)**2; cr=np.clip(r1,0,1)**3; col=okafor.FILM*(0.90+0.16*cr+0.04*m)[...,None]; dirt=np.clip(0.04+0.06*m+0.12*sstep(0.9,2.0,f),0,0.4)[...,None]; return col*(1-dirt)+np.float32([0.25,0.215,0.165])*dirt,H,np.full(a.shape,0.30)+0.05*m-0.05*cr,0.86+0.14*np.clip(r1,0,1)
FL=Chart(330,60,3.0,film); BGI=np.load("out/okafor_bags.npz",allow_pickle=True)["info"][0]; TIE=BGI["top"]; LV=joined(legs)[0]; BV=joined(bags)[0]; gr=np.linspace(0,2*np.pi,73)
def radius(P,c,z,band=0.007): q_=P[np.abs(P[:,2]-z)<band]-np.append(c,0); an=np.arctan2(q_[:,0],-q_[:,1]); rd=np.hypot(q_[:,0],q_[:,1]); r_=np.array([np.percentile(rd[np.abs((an-t+np.pi)%(2*np.pi)-np.pi)<0.22],85) if (np.abs((an-t+np.pi)%(2*np.pi)-np.pi)<0.22).any() else np.nan for t in gr]); r_=np.where(np.isnan(r_),np.nanmean(r_),r_); return np.convolve(np.concatenate([r_[-4:-1],r_,r_[1:4]]),np.ones(7)/7,"valid")
def two(R,a,c,ch,inside,t=0.0005):
    """A thin film: seen from both sides."""
    n=gridn(R); k=len(parts); grid(R+n*t,a,c,ch,None); grid(R-n*t,a,c,ch,None); P1=parts[k]; m1=np.cross(P1["V"][P1["T"][:,1]]-P1["V"][P1["T"][:,0]],P1["V"][P1["T"][:,2]]-P1["V"][P1["T"][:,0]]); s=(m1*n.reshape(-1,3)[P1["T"][:,0]]).sum()
    if s<0: parts[k]["T"]=parts[k]["T"][:,::-1]
    else: parts[k+1]["T"]=parts[k+1]["T"][:,::-1]
    for p_ in parts[k:]: p_["W"]=onBag(p_["V"])
for sd,sg in(("l",1),("r",-1)):
    c1,r1=BGI["tie"][sd]; mL=LV[LV[:,0]*sg>0]; mB=BV[BV[:,0]*sg>0]; rb=radius(mB,c1,TIE-0.006); d_=np.column_stack([np.sin(gr),-np.cos(gr),np.zeros(73)]); C1=np.append(c1,0); wob=lambda s,k: np.interp(gr,np.linspace(0,2*np.pi,k+1),(lambda v: np.append(v,v[0]))(np.random.default_rng(s).normal(size=k)))
    P_=np.sin(11*gr+wob(3+sg,7)*0.9)*0.55+np.sin(19*gr+wob(8+sg,5)*1.2)*0.45; rl=[radius(mL,c1,TIE+h) for h in(0.010,0.022,0.034,0.046)]; hi=0.036+0.010*wob(12+sg,9); R=[C1+d_*(rb-0.012)[:,None]+Z_*(TIE-0.004),C1+d_*(rb-0.001)[:,None]+Z_*(TIE-0.002)]
    for k,(h,fl) in enumerate(((0.10,0.0015),(0.30,0.0050),(0.55,0.0095),(0.80,0.0130),(1.0,0.0150))): z=TIE+hi*h; base=np.maximum(np.array([np.interp(q_,[0.0,0.010,0.022,0.034,0.046],[rb[i]-0.001]+[x[i]+0.0015 for x in rl]) for i,q_ in enumerate(hi*h)]),rb-0.001); R.append(C1+d_*(base+fl*(0.62+0.62*P_*min(1,h*1.6)))[:,None]+np.outer(z,Z_))
    two(np.array(R),(gr/(2*np.pi)*326+2)[None],np.linspace(4,56,7)[:,None],FL,C1)
    tw=np.linspace(0,2*np.pi,9); rope=np.array([[C1+d_[i]*(rb[i]+0.0012+0.0042*np.cos(t+gr[i]*9)*(1+0.25*np.cos(2*(t+gr[i]*9))))+Z_*(TIE-0.001+0.0046*np.sin(t+gr[i]*9)*(1+0.25*np.cos(2*(t+gr[i]*9)))+0.0012*np.sin(gr[i]*3)) for i in range(73)] for t in tw]); p=grid(rope,(gr/(2*np.pi)*326+2)[None],np.linspace(6,50,9)[:,None],FL,None); nq=np.cross(p["V"][p["T"][:,1]]-p["V"][p["T"][:,0]],p["V"][p["T"][:,2]]-p["V"][p["T"][:,0]]); ctr=(C1+d_*(rb+0.0012)[:,None]+Z_*(TIE-0.001))[cKDTree(d_).query(((p["V"]-C1)*[1,1,0])/np.maximum(np.linalg.norm((p["V"]-C1)*[1,1,0],axis=1,keepdims=True),1e-6))[1]]; p["T"]=p["T"][:,::-1] if (nq*(p["V"][p["T"]].mean(1)-ctr[p["T"][:,0]])).sum()<0 else p["T"]; p["W"]=onBag(p["V"])
    a0=np.radians(24*sg); k0=C1+np.array([np.sin(a0),-np.cos(a0),0])*(np.interp(a0%(2*np.pi),gr,rb)+0.0075)+Z_*(TIE+0.0005); f1=nrm(np.array([np.sin(a0),-np.cos(a0),0.15])); s1=nrm(np.cross(Z_,f1)); u1=np.cross(f1,s1); th_=np.linspace(0,2*np.pi,17); KQ=[]
    for v in np.linspace(-0.5,0.5,9)*np.pi: rr=1+0.13*np.sin(th_*3+v*2.2)+0.08*np.sin(th_*5-v*3); KQ.append(k0+(np.cos(v)*np.cos(th_)*rr)[:,None]*s1*0.0112+(np.cos(v)*np.sin(th_)*rr)[:,None]*u1*0.0098+np.sin(v)*f1*0.0082)
    p=grid(np.array(KQ),(th_/(2*np.pi)*40+30)[None],np.linspace(5,45,9)[:,None],FL,None,k0); p["W"]=onBag(np.repeat((k0-f1*0.012)[None],len(p["V"]),0))
    for e,(s2_,ln,lift) in enumerate(((1,0.112,0.030),(-1,0.096,0.020))):                         # each handle a loop: out from the knot, over, and back into it, hanging a little
        P=[]; w5=np.linspace(-1,1,9); r3=np.random.default_rng(90+e*7+sg); curl=r3.normal(size=9)*0.0020; lean=0.22*s2_*(1 if e else -1)
        for k in np.linspace(0,1,25):
            q_=np.sin(np.pi*k); out_=ln*(1-(2*k-1)**2)**0.75; sep=(0.5-k)*2*0.017*q_**0.5; c_=k0+s1*s2_*(0.006+0.80*out_)+f1*(0.004+0.016*q_+sep*0.55)+u1*(lift*np.sin(np.pi*min(k,1-k)*1.5)-0.040*(out_/ln)**2.4+sep); wd=np.interp(q_,[0,0.25,0.7,1],[0.0036,0.0085,0.0145,0.0165]); lie=nrm(u1*0.62+f1*0.78*(1 if k<0.5 else 0.7)-s1*s2_*0.15); nl=nrm(np.cross(s1*s2_,lie)); P.append(c_+np.outer(w5*wd,lie)+np.outer(0.0042*np.cos(w5*4.2+k*5+e)*q_**0.5+0.0026*np.sin(w5*9-k*13)*q_+curl*q_,nl))
        two(np.array(P),(np.linspace(-1,1,9)*17+(60 if e else 110))[None],(np.abs(np.linspace(-1,1,25))*54+3)[:,None],FL,k0)
# --- paint
place(); BCm,Nm,OR=np.zeros((S,S,3),np.float32),np.zeros((S,S,3),np.float32),np.zeros((S,S,3),np.float32); Nm[...,2]=1; OR[...]=(1,0.8,0); BCm[...]=okafor.COTTON
for c in charts:
    x0,y0=max(c.x-5,0),max(c.y-5,0); x1,y1=min(int(c.x+c.w*c.d)+6,S),min(int(c.y+c.h*c.d)+6,S); yy,xx=np.meshgrid(np.arange(y0,y1),np.arange(x0,x1),indexing="ij"); a=(xx+0.5-c.x)/c.d; e=(yy+0.5-c.y)/c.d; col,H,ro,ao=c.paint(a,e); H=cv2.GaussianBlur(H.astype(np.float32),(0,0),0.6); n=np.dstack([-cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8*c.d,-cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8*c.d,np.ones_like(H)]); n/=np.linalg.norm(n,axis=2,keepdims=True); BCm[y0:y1,x0:x1]=col; Nm[y0:y1,x0:x1]=n; OR[y0:y1,x0:x1]=np.dstack([ao,ro,np.zeros_like(ro)])
save=lambda k,im: cv2.imwrite("tex/T_Okafor_Linen_%s.png"%k,im.round().clip(0,255).astype(np.uint8)[...,::-1]); save("BC",srgb(np.clip(BCm,0.003,0.9))*255); save("N",Nm*127.5+127.5); save("ORM",OR*255); out=[]
for p in parts: ch,a,c=p["at"]; w=p["W"]; out.append(dict(V=p["V"],T=np.asarray(p["T"]),UV=ch.uv(a,c)[np.asarray(p["T"])],W=w/w.sum(1,keepdims=True)))
pickle.dump(dict(parts=out,names=names,name="Okafor_Linen"),open("out/okafor_linen.pkl","wb"),protocol=4); print("linen",len(out),"parts",sum(len(p["T"]) for p in out),"tris; charts to",round(max(c.y+c.h*c.d for c in charts)),"of",S,"; neck",np.round(cn,4),"knot",np.round(kt,3))
