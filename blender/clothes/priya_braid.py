"""python3 priya_braid.py : Priya's plait. It begins at the band of the wardrobe's low ponytail, whose loose tail falls into the bowl of the hood (priya_hood.py), goes over her left shoulder
and lies on hood, strap and vest; there it goes with the cloth, at the band with her head. Three strands, single hairs that have come loose, a second band and the tuft below it.
Writes out/priya_braid.pkl and tex/T_Priya_Braid_{BC,N,ORM}.png. After dress.py, priya_hood.py and priya_fine.py."""
import sys, os, pickle, numpy as np, cv2
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth")
from body import Body, nrm, noise
from charts import Atlas, cross, specks
from glove_tex import sstep
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
b=Body("/home/claude/work/cast/MH_Priya_Body.fbx","priya"); L=[]
for g in("rainshell","fieldvest","pack","hood","things"): D=pickle.load(open("out/priya_%s.pkl"%g,"rb")); names=list(D["names"]); L+=D["parts"]
soft=len(pickle.load(open("out/priya_things.pkl","rb"))["parts"]); n=np.cumsum([0]+[len(p["V"]) for p in L]); JV=np.vstack([p["V"] for p in L]); JT=np.vstack([np.asarray(p["T"])+k for p,k in zip(L,n)]); JW=np.vstack([p["W"] for p in L]); vec=lambda p: Vector(tuple(map(float,p)))
SV=np.vstack([JV,b.FV]); ST=np.vstack([JT,b.FT+len(JV)]); ALL=BVHTree.FromPolygons([tuple(map(float,v)) for v in SV],[tuple(map(int,t)) for t in ST]); kd=cKDTree(JV); zs=b.h("upperarm_l")[2]; TIE=np.array([0.0,0.1085,1.5370])
LEN=0.412; TUFT=0.042; NODES=64; seg=LEN/(NODES-1); W=lambda s: np.interp(s,[0,0.010,0.028,0.055,0.11,0.25,LEN],[0.0100,0.0165,0.0232,0.0226,0.0185,0.0150,0.0100])      # half its width
way=np.array([TIE,[0.002,0.128,1.523],[0.008,0.139,1.500],[0.030,0.132,1.480],[0.064,0.104,1.468],[0.090,0.055,1.462],[0.102,0.005,1.445],[0.098,-0.050,1.405],[0.085,-0.110,1.340],[0.074,-0.150,1.270],[0.068,-0.170,1.200],[0.066,-0.175,1.100]]); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(way,axis=0),axis=1))]); s=np.arange(NODES)*seg; P=np.column_stack([np.interp(s,l,way[:,i]) for i in range(3)]); rad=0.62*W(s)+0.0012
def outside(p,r):
    """Pushes a ball of radius r out of cloth and skin."""
    h=ALL.find_nearest(vec(p),0.06)
    if h[0] is None: return p,None
    q=np.array(h[0]); n_=np.array(h[1]); d=p-q; l_=np.linalg.norm(d); side=d@n_
    c=(b.FV.mean(0)*[0,1,0]+[0,0,p[2]]); 
    if side<0 and n_@(p-c)<0: n_=-n_; side=d@n_                                      # a sheet seen from behind
    if side<0: return q+n_*r,n_
    return (q+d/max(l_,1e-9)*r if l_<r else p),n_
Q=P.copy(); v_=np.zeros_like(P); fix=4
for it in range(900):                                                                 # a chain that falls and lies where the shoulder holds it
    a=P.copy(); P[fix:]+=(P[fix:]-Q[fix:])*0.90+np.array([-1.0,0,-9.81])*(1/90)**2*0.35; Q=a
    for _ in range(5):
        d=np.diff(P,axis=0); l_=np.linalg.norm(d,axis=1,keepdims=True); c=d*(1-seg/np.maximum(l_,1e-9))*0.5; w0=np.where(np.arange(NODES-1)<fix,0.0,1.0)[:,None]; w1=np.where(np.arange(1,NODES)<fix,0.0,1.0)[:,None]; P[:-1]+=c*w0; P[1:]-=c*w1
        m=(P[:-2]+P[2:])/2-P[1:-1]; P[1:-1]+=m*0.16*np.where(np.arange(1,NODES-1)<fix,0,1)[:,None]
    if it%2==0:
        for i in range(fix,NODES):
            q,n_=outside(P[i],rad[i]); 
            if n_ is not None and np.linalg.norm(q-P[i])>1e-7: Q[i]=Q[i]*0.3+q*0.7; P[i]=q
k=np.exp(-(np.arange(-3,4)/1.4)**2); k/=k.sum(); P=np.column_stack([np.convolve(np.r_[[P[0,i]]*3,P[:,i],[P[-1,i]]*3],k,"valid") for i in range(3)]); print("the plait ends at",P[-1].round(3),"over the shoulder at",P[np.argmax(P[:,0])].round(3))
NV=[]
for p in P: h=ALL.find_nearest(vec(p),0.2); d=p-np.array(h[0]); NV.append(d/np.linalg.norm(d))
NV=np.array(NV); NV[:5]=nrm(np.array([0,1.0,0.25])); k=np.exp(-(np.arange(-8,9)/4.0)**2); k/=k.sum(); NV=np.column_stack([np.convolve(np.r_[[NV[0,i]]*8,NV[:,i],[NV[-1,i]]*8],k,"valid") for i in range(3)])
M=246; f=np.linspace(0,LEN,M); C=np.column_stack([np.interp(f,s,P[:,i]) for i in range(3)]); N=np.column_stack([np.interp(f,s,NV[:,i]) for i in range(3)]); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N-=(N*T).sum(1,keepdims=True)*T; N/=np.linalg.norm(N,axis=1,keepdims=True); S=np.cross(T,N); w=W(f); ph=np.concatenate([[0],np.cumsum(np.diff(f)/(3.75*(w[1:]+w[:-1])/2))])*2*np.pi+0.6
body_w=lambda V: (lambda d,j: np.einsum("nk,nkb->nb",(1/(d+0.006)**2)/(1/(d+0.006)**2).sum(1,keepdims=True),JW[j]))(*kd.query(V,k=10)); HEAD=np.eye(len(names))[names.index("head")]; N2=np.eye(len(names))[names.index("neck_02")]; BW=body_w(C-N*w[:,None]*0.5); K=np.exp(-(np.arange(-14,15)/7.0)**2); K/=K.sum(); BW=np.stack([np.convolve(np.r_[[BW[0,i]]*14,BW[:,i],[BW[-1,i]]*14],K,"valid") for i in range(BW.shape[1])],1); u=np.clip((f-0.050)/0.135,0,1); u=(u*u*(3-2*u))[:,None]; PW=HEAD*(1-u)+BW*u; mid=(4*u*(1-u))*0.35; PW=PW*(1-mid)+N2*mid; PW/=PW.sum(1,keepdims=True)
ax=[]; G=13; g=np.linspace(0,2*np.pi,G)
for i in range(3):
    t=ph+i*2*np.pi/3; e=0.22+0.78*np.clip(f/0.030,0,1)**0.8; ax.append(C+S*(0.47*w*np.sin(t)*e)[:,None]+N*(0.235*w*np.sin(2*t)*e)[:,None])
at=Atlas(2048,(0.012,0.008,0.006)); D_=4.7; half=M//2+1
def hair(seed,shade):
    def paint(a,c):
        n1=noise(np.stack([c/0.30+seed,a/55.0,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); n2=noise(np.stack([c/0.95+seed*3,a/80.0,np.zeros_like(a)+5],-1).reshape(-1,3)).reshape(a.shape); n3=noise(np.stack([c/6.0,a/60.0,np.zeros_like(a)+seed],-1).reshape(-1,3)).reshape(a.shape); v=0.55*n1+0.65*n2; col=np.float32([0.0125,0.0072,0.0046])*(1+0.60*np.clip(v,-1.2,2.0)+0.18*n3)[...,None]+np.float32([0.028,0.0150,0.0085])*sstep(1.0,2.1,n1)[...,None]
        ao=cv2.remap(shade.astype(np.float32),((a-1)/(paint.w)*(shade.shape[1]-1)).astype(np.float32),((c-1)/(paint.h)*(shade.shape[0]-1)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return col*(0.45+0.55*ao)[...,None],0.10*n1+0.17*n2,np.clip(0.52-0.05*n2+0.05*n1,0.36,0.75),ao
    return paint
R3=[]
for i in range(3):
    t=np.gradient(ax[i],axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); e1=S-(S*t).sum(1,keepdims=True)*t; e1/=np.linalg.norm(e1,axis=1,keepdims=True); e2=np.cross(t,e1); e=0.55+0.45*np.clip(f/0.030,0,1); rx,ry=0.56*w*e,0.40*w*e; R3.append(ax[i][:,None]+np.cos(g)[None,:,None]*e1[:,None]*rx[:,None,None]+np.sin(g)[None,:,None]*e2[:,None]*ry[:,None,None])
trees=[cKDTree(a) for a in ax]
for i in range(3):
    V=R3[i]; L_=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(ax[i],axis=0),axis=1))])*1000; d=np.min([trees[j].query(V.reshape(-1,3))[0].reshape(M,G) for j in range(3) if j!=i],axis=0); occ=np.clip((d-0.34*w[:,None])/(0.52*w[:,None]),0,1)**0.8; under=np.clip(1+1.1*np.einsum("mgk,mk->mg",(V-C[:,None])/w[:,None,None],N),0.25,1); ao=np.clip(0.18+0.82*occ,0,1)*under; wide=2*np.pi*0.0095*1000
    for a0,a1 in((0,half),(half-1,M)):
        long=L_[a1-1]-L_[a0]; p_=hair(i*7.0+a0*0.01,ao[a0:a1].T); p_.w,p_.h=long,wide; ch=at.chart(long+2,wide+2,min(D_,2020/(long+3)),p_); q=at.grid(V[a0:a1],(L_[a0:a1]-L_[a0]+1)[:,None],(np.linspace(0,wide,G)+1)[None],ch,None,np.repeat(ax[i][a0:a1,None],G,1)); q["W"]=np.repeat(PW[a0:a1],G,0)
# --- the band at its end, the tuft, and the band at the back of her head
one=np.ones((4,4)); rub=at.chart(60,16,6.0,lambda a,c: (lambda f_,m,p: (np.float32([0.020,0.055,0.060])*(1+0.12*m+0.25*np.sin(c*2*np.pi/1.6))[...,None],0.25*np.sin(c*2*np.pi/1.6)+0.05*p,np.full(a.shape,0.80),np.ones(a.shape)))(*specks(a,c,3.0)))
def ring(c,t_,n_,rx,ry,h,wt): s_=np.cross(t_,n_); pr=[(-h,0.86),(-h*0.7,1.0),(0,1.05),(h*0.7,1.0),(h,0.86)]; R=np.array([[c+t_*z+s_*np.cos(q)*rx*k_+n_*np.sin(q)*ry*k_ for q in np.linspace(0,2*np.pi,21)] for z,k_ in pr]); p=at.grid(R,np.linspace(1,59,21)[None],np.linspace(1,15,5)[:,None],rub,None,c); p["W"]=np.repeat(wt[None],len(p["V"]),0)
ring(C[-1],T[-1],N[-1],w[-1]*0.92,w[-1]*0.74,0.0055,PW[-1]); ring(TIE+np.array([0,0.0035,-0.0015]),nrm(np.array([0,0.85,-0.45])),nrm(np.array([0,0.45,0.85])),0.0128,0.0118,0.0058,HEAD)
e=C[-1]; dn=nrm(T[-1]*0.7+np.array([0,0,-0.45])); m=9; k_=np.linspace(0,1,m); base=np.array([e+T[-1]*0.004+dn*TUFT*q for q in k_]); sh=np.ones((8,8)); p_=hair(31.0,sh); p_.w,p_.h=TUFT*1000+2,58.0; TC=at.chart(TUFT*1000+4,60,D_,p_); rr=w[-1]*np.array([0.80,0.95,1.05,1.05,0.98,0.84,0.62,0.36,0.10]); wb=1+0.10*np.sin(3*g+1)+0.07*np.sin(5*g); wb[-1]=wb[0]; R=np.array([[c+S[-1]*np.cos(q)*r*k2+N[-1]*np.sin(q)*r*0.72*k2 for q,k2 in zip(g,wb)] for c,r in zip(base,rr)]); q=at.grid(R,(k_*TUFT*1000+1)[:,None],(np.linspace(0,58,G)+1)[None],TC,None,np.repeat(base[:,None],G,1)); q["W"]=np.repeat(PW[-1][None],len(q["V"]),0)
# --- single hairs
rng=np.random.default_rng(5); HR=at.chart(40,4,6.0,lambda a,c: (np.broadcast_to(np.float32([0.0150,0.0098,0.0070]),a.shape+(3,)).copy(),0*a,np.full(a.shape,0.45),np.ones(a.shape)))
def strand(p0,d0,out_,length,wt,width=0.00030,curl=0.5,m=4):
    pts=[p0]; d=d0; 
    for i in range(m): d=nrm(d+out_*0.10*curl+np.array([0,0,-0.10])+rng.normal(size=3)*0.10); pts.append(pts[-1]+d*length/m)
    pts=np.array(pts); t=np.gradient(pts,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); s_=np.cross(t,out_); s_/=np.linalg.norm(s_,axis=1,keepdims=True); wd=width*np.linspace(1,0.35,m+1)[:,None]/2; o=np.cross(s_,t); R=np.stack([pts-s_*wd,pts+o*wd*0.8,pts+s_*wd,pts-s_*wd],1); q=at.grid(R,np.linspace(1,39,m+1)[:,None],np.array([0.5,1.5,2.5,3.5])[None],HR,None,np.repeat(pts[:,None],4,1)-0.0); q["W"]=np.repeat(wt[None],len(q["V"]),0)
for _ in range(300):
    i=rng.integers(3); m_=int(rng.integers(6,M-4)); j=rng.integers(G-1); p=R3[i][m_,j]; o=nrm(p-ax[i][m_]); 
    if o@N[m_]<-0.25: continue
    t=nrm(np.gradient(ax[i],axis=0)[m_]); strand(p-o*0.0004,nrm(t+o*rng.uniform(0.10,0.55)),o,rng.uniform(0.010,0.034)*(1.3 if rng.random()<0.15 else 1),PW[m_])
for _ in range(80): a=rng.uniform(0,2*np.pi); r=np.sqrt(rng.random())*0.9; p=base[4]+S[-1]*np.cos(a)*r*rr[4]+N[-1]*np.sin(a)*r*rr[4]*0.72; strand(p,nrm(dn+(S[-1]*np.cos(a)+N[-1]*np.sin(a))*0.22*r),nrm(S[-1]*np.cos(a)+N[-1]*np.sin(a)),rng.uniform(0.020,0.036),PW[-1],0.00034,0.3)
used=at.bake("Priya_Braid"); parts=at.out(); pickle.dump(dict(parts=parts,names=names,name="Priya_Braid"),open("out/priya_braid.pkl","wb"),protocol=4); print("plait",sum(len(p["T"]) for p in parts),"tris; charts to",used,"of 2048")
