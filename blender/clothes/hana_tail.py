"""python3 hana_tail.py : Hana Lee's ponytail, long, black and combed smooth this morning. It begins at the band of the wardrobe's low ponytail, whose own short tail vanishes in it, goes over the
collar of her jacket and over her right shoulder to the front; there it goes with the cloth, at the band with her head. Some forty locks side by side, a few hairs that the rain has loosened.
Writes out/hana_tail.pkl and tex/T_Hana_Tail_{BC,N,ORM}.png. After dress.py. The way it falls is that of priya_braid.py."""
import sys, os, pickle, numpy as np, cv2
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth")
from body import Body, nrm, noise
from charts import Atlas, cross, specks
from glove_tex import sstep
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
b=Body("/home/claude/work/cast/MH_Priya_Body.fbx","hana"); L=[]
for g in("newsjacket","jumper"): D=pickle.load(open("out/hana_%s.pkl"%g,"rb")); names=list(D["names"]); L+=D["parts"]
n=np.cumsum([0]+[len(p["V"]) for p in L]); JV=np.vstack([p["V"] for p in L]); JT=np.vstack([np.asarray(p["T"])+k for p,k in zip(L,n)]); JW=np.vstack([p["W"] for p in L]); vec=lambda p: Vector(tuple(map(float,p)))
SV=np.vstack([JV,b.FV]); ST=np.vstack([JT,b.FT+len(JV)]); ALL=BVHTree.FromPolygons([tuple(map(float,v)) for v in SV],[tuple(map(int,t)) for t in ST]); kd=cKDTree(JV); TIE=np.array([0.0,0.1045,1.5360])
LEN=0.385; NODES=60; seg=LEN/(NODES-1); W=lambda s: np.interp(s,[0,0.010,0.032,0.080,0.18,0.30,LEN],[0.0098,0.0135,0.0200,0.0225,0.0205,0.0150,0.0070])      # half its width
way=np.array([TIE,[-0.003,0.128,1.524],[-0.010,0.137,1.500],[-0.030,0.128,1.474],[-0.060,0.100,1.456],[-0.084,0.055,1.446],[-0.094,0.005,1.428],[-0.092,-0.045,1.390],[-0.084,-0.090,1.335],[-0.078,-0.120,1.270],[-0.074,-0.135,1.200],[-0.072,-0.140,1.100]]); l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(way,axis=0),axis=1))]); s=np.arange(NODES)*seg; P=np.column_stack([np.interp(s,l,way[:,i]) for i in range(3)]); rad=0.60*W(s)+0.0014
def outside(p,r):
    """Pushes a ball of radius r out of cloth and skin."""
    h=ALL.find_nearest(vec(p),0.06)
    if h[0] is None: return p,None
    q=np.array(h[0]); n_=np.array(h[1]); d=p-q; l_=np.linalg.norm(d); side=d@n_; c=(b.FV.mean(0)*[0,1,0]+[0,0,p[2]])
    if side<0 and n_@(p-c)<0: n_=-n_; side=d@n_                                      # a sheet seen from behind
    if side<0: return q+n_*r,n_
    return (q+d/max(l_,1e-9)*r if l_<r else p),n_
Q=P.copy(); fix=4
for it in range(700):                                                                 # a chain that falls and lies where the shoulder holds it
    a=P.copy(); P[fix:]+=(P[fix:]-Q[fix:])*0.90+np.array([0.6,0,-9.81])*(1/90)**2*0.35; Q=a
    aim=np.interp(s,[0.10,0.17,0.24,LEN],[-0.088,-0.098,-0.092,-0.082]); P[fix:,0]+=((aim-P[:,0])*np.clip((s-0.12)/0.08,0,1)*0.05)[fix:]      # she put it there herself: before the shoulder, not at the arm
    for _ in range(5):
        d=np.diff(P,axis=0); l_=np.linalg.norm(d,axis=1,keepdims=True); c=d*(1-seg/np.maximum(l_,1e-9))*0.5; w0=np.where(np.arange(NODES-1)<fix,0.0,1.0)[:,None]; w1=np.where(np.arange(1,NODES)<fix,0.0,1.0)[:,None]; P[:-1]+=c*w0; P[1:]-=c*w1
        m=(P[:-2]+P[2:])/2-P[1:-1]; P[1:-1]+=m*0.18*np.where(np.arange(1,NODES-1)<fix,0,1)[:,None]
    if it%2==0:
        for i in range(fix,NODES):
            q,n_=outside(P[i],rad[i])
            if n_ is not None and np.linalg.norm(q-P[i])>1e-7: Q[i]=Q[i]*0.3+q*0.7; P[i]=q
k=np.exp(-(np.arange(-4,5)/1.8)**2); k/=k.sum(); P=np.column_stack([np.convolve(np.r_[[P[0,i]]*4,P[:,i],[P[-1,i]]*4],k,"valid") for i in range(3)]); print("the tail ends at",P[-1].round(3),"over the shoulder at",P[np.argmin(P[:,0])].round(3))
NV=[]
for p in P: h=ALL.find_nearest(vec(p),0.2); d=p-np.array(h[0]); NV.append(d/np.linalg.norm(d))
NV=np.array(NV); NV[:5]=nrm(np.array([0,1.0,0.25])); k=np.exp(-(np.arange(-8,9)/4.0)**2); k/=k.sum(); NV=np.column_stack([np.convolve(np.r_[[NV[0,i]]*8,NV[:,i],[NV[-1,i]]*8],k,"valid") for i in range(3)])
M=46; f=np.linspace(0,LEN,M); C=np.column_stack([np.interp(f,s,P[:,i]) for i in range(3)]); N=np.column_stack([np.interp(f,s,NV[:,i]) for i in range(3)]); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N-=(N*T).sum(1,keepdims=True)*T; N/=np.linalg.norm(N,axis=1,keepdims=True); S=np.cross(T,N); w=W(f)
body_w=lambda V: (lambda d,j: np.einsum("nk,nkb->nb",(1/(d+0.006)**2)/(1/(d+0.006)**2).sum(1,keepdims=True),JW[j]))(*kd.query(V,k=10)); HEAD=np.eye(len(names))[names.index("head")]; N2=np.eye(len(names))[names.index("neck_02")]; BW=body_w(C-N*w[:,None]*0.5); K=np.exp(-(np.arange(-6,7)/2.6)**2); K/=K.sum(); BW=np.stack([np.convolve(np.r_[[BW[0,i]]*6,BW[:,i],[BW[-1,i]]*6],K,"valid") for i in range(BW.shape[1])],1); u=np.clip((f-0.045)/0.130,0,1); u=(u*u*(3-2*u))[:,None]; PW=HEAD*(1-u)+BW*u; mid=(4*u*(1-u))*0.35; PW=PW*(1-mid)+N2*mid; PW/=PW.sum(1,keepdims=True)
rng=np.random.default_rng(11); at=Atlas(2048,(0.008,0.007,0.007)); D_=4.6; G=8; g=np.linspace(0,2*np.pi,G); WIDE=25.0
def hair(seed):
    """Black hair combed along the lock: single hairs a tenth of a millimetre apart, strands of them half a millimetre wide, a broad soft sheen across."""
    def paint(a,c):
        n1=noise(np.stack([c/0.26+seed,a/95.0,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); n2=noise(np.stack([c/0.85+seed*3,a/130.0,np.zeros_like(a)+5],-1).reshape(-1,3)).reshape(a.shape); n3=noise(np.stack([c/5.0,a/70.0,np.zeros_like(a)+seed],-1).reshape(-1,3)).reshape(a.shape); v=0.55*n1+0.65*n2; col=np.float32([0.0066,0.0058,0.0060])*(1+0.55*np.clip(v,-1.2,2.0)+0.20*n3)[...,None]+np.float32([0.0150,0.0128,0.0130])*sstep(1.0,2.1,n1)[...,None]
        ao=np.clip(0.80+0.20*np.sin(np.clip((c-1)/WIDE,0,1)*np.pi*2-np.pi/2)*0.5+0.10,0.5,1)*(0.60+0.40*sstep(0,26,a)); return col*(0.70+0.30*ao)[...,None],0.10*n1+0.20*n2,np.clip(0.53-0.05*n2+0.05*n1+0.03*n3,0.42,0.72),ao
    return paint
LK=[at.chart(LEN*1000+4,WIDE+2,D_,hair(3.0+7*i)) for i in range(7)]
def lock(r_,th,end,wide,flat,seed):
    e=np.clip(f/end,0,1); fe=np.linspace(0,end,M); I=lambda A: np.column_stack([np.interp(fe,f,A[:,i]) for i in range(3)]); c,s_,n_,ww=I(C),I(S),I(N),np.interp(fe,f,w); wav=lambda k_: 0.0013*np.sin(fe*2*np.pi/rng.uniform(0.09,0.16)+rng.uniform(0,6.28))*np.clip(fe/0.05,0,1); th_=th+0.55*np.sin(fe*2*np.pi/0.34+0.35*seed)+0.9*fe/LEN*np.sin(seed*1.7); X=c+s_*(ww*r_*np.cos(th_)+wav(0))[:,None]+n_*(0.62*ww*r_*np.sin(th_)+0.6*wav(1))[:,None]
    t=np.gradient(X,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); o=s_*(np.cos(th_)*0.62)[:,None]+n_*np.sin(th_)[:,None]; o=o+n_*0.05; o-=(o*t).sum(1,keepdims=True)*t; o/=np.linalg.norm(o,axis=1,keepdims=True); q=np.cross(t,o); k_=np.interp(fe/end,[0,0.05,0.62,0.86,1.0],[0.62,0.92,1.0,0.66,0.06])*np.clip(ww/0.0205,0.45,1.1); R=X[:,None]+q[:,None]*np.cos(g)[None,:,None]*(wide*k_)[:,None,None]+o[:,None]*np.sin(g)[None,:,None]*(flat*k_)[:,None,None]; ch=LK[int(rng.integers(len(LK)))]
    p=at.grid(R,(fe*1000+2)[:,None],(np.linspace(0,WIDE,G)+1)[None],ch,None,np.repeat(X[:,None],G,1)); wt=np.stack([np.interp(fe,f,PW[:,i]) for i in range(PW.shape[1])],1); p["W"]=np.repeat(wt,G,0); return X,o,t,wt
lock(0.0,0.0,LEN*0.93,0.0165,0.0098,0.0); keep=[]                                      # the dark heart of it, so that nobody looks through
NL=104                                                                                # many thin ones: forty thick locks looked like a bundle of cables
for i in range(NL):
    r_=0.42+0.58*np.sqrt((i+0.6)/NL); keep.append(lock(r_*0.93,i*2.39996+0.4,LEN*(0.80+0.20*rng.random()),rng.uniform(0.0036,0.0056),rng.uniform(0.0013,0.0021),float(i)*0.7))
one=at.chart(60,16,6.0,lambda a,c: (lambda f_,m,p: (np.float32([0.016,0.015,0.016])*(1+0.12*m+0.25*np.sin(c*2*np.pi/1.6))[...,None],0.25*np.sin(c*2*np.pi/1.6)+0.05*p,np.full(a.shape,0.84),np.ones(a.shape)))(*specks(a,c,3.0)))
def ring(c,t_,n_,rx,ry,h,wt): s_=np.cross(t_,n_); pr=[(-h,0.86),(-h*0.7,1.0),(0,1.05),(h*0.7,1.0),(h,0.86)]; R=np.array([[c+t_*z+s_*np.cos(q)*rx*k_+n_*np.sin(q)*ry*k_ for q in np.linspace(0,2*np.pi,21)] for z,k_ in pr]); p=at.grid(R,np.linspace(1,59,21)[None],np.linspace(1,15,5)[:,None],one,None,c); p["W"]=np.repeat(wt[None],len(p["V"]),0)
ring(TIE+np.array([0,0.0035,-0.0015]),nrm(np.array([0,0.85,-0.45])),nrm(np.array([0,0.45,0.85])),0.0128,0.0118,0.0062,HEAD)
HR=at.chart(40,4,6.0,lambda a,c: (np.broadcast_to(np.float32([0.0095,0.0082,0.0084]),a.shape+(3,)).copy(),0*a,np.full(a.shape,0.42),np.ones(a.shape)))
def strand(p0,d0,out_,length,wt,width=0.00030,m=5):
    pts=[p0]; d=d0
    for i in range(m): d=nrm(d+out_*0.05+np.array([0,0,-0.10])+rng.normal(size=3)*0.08); pts.append(pts[-1]+d*length/m)
    pts=np.array(pts); t=np.gradient(pts,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); s_=np.cross(t,out_); s_/=np.linalg.norm(s_,axis=1,keepdims=True); wd=width*np.linspace(1,0.35,m+1)[:,None]/2; o=np.cross(s_,t); R=np.stack([pts-s_*wd,pts+o*wd*0.8,pts+s_*wd,pts-s_*wd],1); q=at.grid(R,np.linspace(1,39,m+1)[:,None],np.array([0.5,1.5,2.5,3.5])[None],HR,None,np.repeat(pts[:,None],4,1)); q["W"]=np.repeat(wt[None],len(q["V"]),0)
for _ in range(190):
    X,o,t,wt=keep[int(rng.integers(40,NL))]; m_=int(rng.integers(5,M-3)); strand(X[m_]+o[m_]*0.0014,nrm(t[m_]+o[m_]*rng.uniform(0.05,0.30)),o[m_],rng.uniform(0.018,0.055),wt[m_])
used=at.bake("Hana_Tail"); parts=at.out(); pickle.dump(dict(parts=parts,names=names,name="Hana_Tail"),open("out/hana_tail.pkl","wb"),protocol=4); print("tail",sum(len(p["T"]) for p in parts),"tris; charts to",used,"of 2048")
