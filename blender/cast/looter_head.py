"""python3 looter_head.py : what the looter has on his head: a black watch cap, a head torch on its elastic, and a dust mask with two filters over nose and mouth.
Writes SM_Looter_Head.fbx in the space of his body (hung on the head bone), looter_head.pkl for the previews, the textures T_Looter_{Knit,Gear}_*.png, and
prints where the lamp sits (LooterLampAt in TDLooter.cpp: x, -y, z in centimetres)."""
import sys, os, pickle, numpy as np, bpy, cv2
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals, noise
from glove_tex import srgb
b=Body("/home/claude/work/cast/MH_Looter_Body.fbx","looter"); F,T=b.FV,b.FT; top=F[:,2].max(); hz=b.h("head")[2]; rng=np.random.default_rng(7)
B=BVHTree.FromPolygons([tuple(map(float,q)) for q in F],[tuple(map(int,q)) for q in T]); side=F[(np.abs(F[:,2]-(hz+0.035))<0.045)]; ear=side[np.argsort(-side[:,0])[:40]].mean(0); sk=F[(F[:,2]>top-0.075)&(np.abs(F[:,0])<0.10)]; cy=(sk[:,1].min()+sk[:,1].max())/2; C=np.array([0,cy,top-0.105]); face=F[(np.abs(F[:,0])<0.012)]; mouth=face[(face[:,2]>hz-0.012)&(face[:,2]<hz+0.022)][:,1].min(); print("top %.3f head %.3f ear"%(top,hz),ear.round(3),"skull centre",C.round(3),"front of the mouth y %.3f"%mouth)
def out(d,far=0.4):
    h=B.ray_cast(Vector(tuple(map(float,C+d*far))),Vector(tuple(map(float,-d))),far); return far-h[3] if h[0] is not None else np.nan
def grid(rows,uv,closed=True):
    """rows (m,n,3) -> v, t, uv per corner; closed round the second axis (its last column repeats the first)."""
    m,n=rows.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); a=(i*n+j).ravel(); t=np.concatenate([np.stack([a,a+1,a+n+1],1),np.stack([a,a+n+1,a+n],1)]); return rows.reshape(-1,3),t,uv.reshape(-1,2)[t]
def facing(v,t,u,c):
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); return (v,t[:,::-1],u[:,::-1]) if (n*(v[t].mean(1)-c)).sum()<0 else (v,t,u)
# ------------------------------------------------ the beanie: polar rows from the edge to the crown
az=np.linspace(-np.pi,np.pi,145); el0=np.radians(np.interp(np.abs(np.degrees(az)),[0,40,80,120,180],[17,13,4,-9,-15])); K=40; R=np.zeros((K,145)); D=np.zeros((K,145,3)); q=np.linspace(0,1,K)
for i in range(K): e=el0+(np.pi/2-el0)*q[i]*0.985; D[i]=np.stack([np.sin(az)*np.cos(e),-np.cos(az)*np.cos(e),np.sin(e)],1); R[i]=[out(d) for d in D[i]]
R=np.where(np.isfinite(R),R,np.nanmedian(R)); R[:,-1]=R[:,0]; 
for _ in range(10): R[:,:-1]=(R[:,:-1]*2+np.roll(R[:,:-1],1,1)+np.roll(R[:,:-1],-1,1))/4; R[1:-1]=(R[1:-1]*2+R[:-2]+R[2:])/4; R[:,-1]=R[:,0]
arcl=np.concatenate([np.zeros((1,145)),np.cumsum(np.linalg.norm(np.diff(D*R[...,None],axis=0),axis=2),0)]); al=arcl.mean(1); band=np.clip((0.056-arcl)/0.004,0,1); slouch=np.clip((q-0.45)/0.5,0,1)[:,None]; P0=D*R[...,None]*1000
fold=noise((P0/np.array([26.0,26.0,34.0])).reshape(-1,3)).reshape(K,145); fold2=noise((P0/np.array([11.0,11.0,16.0])+7).reshape(-1,3)).reshape(K,145); fold[:,-1]=fold[:,0]; fold2[:,-1]=fold2[:,0]
off=0.0075+0.0050*band+slouch*(0.012+0.007*fold*slouch)+0.0016*fold2*(1-band)+0.0010*fold; back=np.clip(-D[...,1]*-1,0,1); off=off+slouch*back*0.014*np.sin(np.clip((q-0.45)/0.55,0,1)*np.pi)[:,None]
X=C+D*(R+off)[...,None]; X[:,-1]=X[:,0]; lip=C+D[0]*(R[0]+0.0115)[:,None]-np.array([0,0,0.0022]); lin=C+D[0]*(R[0]+0.0035)[:,None]; up1=C+D[3]*(R[3]+0.0030)[:,None]; rows=np.concatenate([up1[None],lin[None],lip[None],X]); per=0.60; vv=np.concatenate([[-0.022,-0.010,-0.004],al]); uv=np.stack(np.broadcast_arrays((az/(2*np.pi))[None]*per/0.10,(vv/0.10)[:,None]),-1); bv,bt,bu=facing(*grid(rows,uv),C); parts=[(bv,bt,bu,0)]
# ------------------------------------------------ things of rubber, plastic and webbing; u in the strip of their texture: 0.1 rubber, 0.3 elastic, 0.5 metal, 0.7 filter, 0.9 housing
def paint(uv,k,v=1.0): uv=uv.copy(); uv[...,0]=k+((uv[...,0]*3)%1-0.5)*0.15; uv[...,1]=uv[...,1]*v; return uv
def lathe(c,ax,up,prof,k,sx=1.0,n=40):
    ax=nrm(ax); s=nrm(np.cross(up,ax)); u_=np.cross(ax,s); g=np.linspace(0,2*np.pi,n+1); rows=np.array([c+ax*h+(np.cos(g)[:,None]*s*r*sx+np.sin(g)[:,None]*u_*r) for r,h in prof]); uv=np.stack(np.meshgrid(g/(2*np.pi),np.linspace(0,1,len(prof))),-1); parts.append((*facing(*grid(rows,paint(uv,k)),rows.mean((0,1))),2))
def sweep(path,wx,wy,side_,k,n=14,sq=0.55):
    P=np.asarray(path); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); x=np.asarray(side_)-(t*np.asarray(side_)).sum(1,keepdims=True)*t; x/=np.linalg.norm(x,axis=1,keepdims=True); y=np.cross(t,x); g=np.linspace(0,2*np.pi,n+1); co,si=np.cos(g),np.sin(g); co,si=np.sign(co)*np.abs(co)**sq,np.sign(si)*np.abs(si)**sq; V=P[:,None]+co[None,:,None]*x[:,None]*(np.ones(len(P))*wx)[:,None,None]+si[None,:,None]*y[:,None]*(np.ones(len(P))*wy)[:,None,None]; uv=np.stack(np.meshgrid(g/(2*np.pi),np.linspace(0,1,len(P))),-1); v_,t_,c_=grid(V,paint(uv,k,4)); fl=(np.cross(v_[t_[:,1]]-v_[t_[:,0]],v_[t_[:,2]]-v_[t_[:,0]])*(v_[t_].mean(1)-P[cKDTree(P).query(v_[t_].mean(1))[1]])).sum()<0; parts.append((v_,t_[:,::-1] if fl else t_,c_[:,::-1] if fl else c_,2))
def soft(c,M,r,k,e=0.45,n=40,m=20,mat=2):
    """A box with rounded edges; M: its axes as columns."""
    sg=lambda a: np.sign(a)*np.abs(a)**e; g=np.linspace(0,2*np.pi,n+1); v=np.linspace(-np.pi/2,np.pi/2,m+1); P=np.stack([sg(np.cos(v))[:,None]*sg(np.cos(g))[None]*r[0],sg(np.cos(v))[:,None]*sg(np.sin(g))[None]*r[1],np.repeat(sg(np.sin(v))[:,None]*r[2],n+1,1)],-1)@np.asarray(M).T+c; uv=np.stack(np.meshgrid(g/(2*np.pi),np.linspace(0,1,m+1)),-1); parts.append((*facing(*grid(P,paint(uv,k)),c),mat))
# where the cap's surface is, for what sits on it
CV=np.vstack([p[0] for p in parts]); CT=np.vstack([p[1]+k for p,k in zip(parts,np.cumsum([0]+[len(p[0]) for p in parts]))]); CB=BVHTree.FromPolygons([tuple(map(float,q)) for q in CV],[tuple(map(int,q)) for q in CT])
def cap(d,far=0.4):
    h=CB.ray_cast(Vector(tuple(map(float,C+d*far))),Vector(tuple(map(float,-d))),far); return far-h[3] if h[0] is not None else np.nan
def band(el,width,thick,k,lift=0.0004,n=144,az_=None,on=cap,vrep=26.0):
    """Elastic round the head: el gives its height as an angle at each side."""
    a=np.linspace(-np.pi,np.pi,n+1) if az_ is None else az_; e=el(a); rows=[]
    for w in(-0.5,-0.17,0.17,0.5):
        q=[]
        for x,y in zip(a,e): t=y+w*width/0.105; d=np.array([np.sin(x)*np.cos(t),-np.cos(x)*np.cos(t),np.sin(t)]); q.append(on(d))
        q=np.array(q); q=np.where(np.isfinite(q),q,np.nanmedian(q)); q=np.convolve(np.concatenate([q[-7:-1],q,q[1:7]]),np.ones(13)/13,"valid") if az_ is None else q; rows.append(q)
    r=np.max(rows,0)*0.6+np.mean(rows,0)*0.4+lift; L=[]
    for w,o in((-0.5,0.0),(-0.47,thick),(-0.16,thick*1.15),(0.16,thick*1.15),(0.47,thick),(0.5,0.0)): t=e+w*width/0.105; L.append(C+np.stack([np.sin(a)*np.cos(t),-np.cos(a)*np.cos(t),np.sin(t)],1)*(r+o)[:,None])
    P=np.array(L); P[:,-1]=P[:,0] if az_ is None else P[:,-1]; uv=np.stack(np.broadcast_arrays(np.linspace(0,0.33,6)[:,None],(a/(2*np.pi)*vrep)[None]),-1); parts.append((*facing(*grid(P,paint(uv,k)),C),2)); return lambda x: np.interp(x,a,r+thick)
EL=lambda a: np.radians(np.interp(np.abs(np.degrees(a)),[0,60,120,180],[29,23,8,2])); rb=band(EL,0.026,0.0016,0.3)
dl=np.array([0,-np.cos(EL(0.0)),np.sin(EL(0.0))]); lp=C+dl*(rb(0.0)+0.0165); tilt=np.radians(9); fw=np.array([0,-np.cos(tilt),-np.sin(tilt)]); up=np.array([0,-np.sin(tilt),np.cos(tilt)]); M=np.column_stack([[1.0,0,0],-fw,up])
soft(lp-fw*0.004-up*0.002,np.column_stack([[1.0,0,0],-dl,np.cross([1.0,0,0],-dl)]),(0.029,0.0075,0.024),0.1); soft(lp+fw*0.010,M,(0.0305,0.0165,0.0215),0.9)                      # back plate, housing
sv=lambda c,ax,prof,k,n=40: lathe(c,ax,np.array([0,0,1.0]),prof,k,1.0,n)
sv(lp+fw*0.026,fw,[(0.0205,-0.004),(0.0212,0.000),(0.0212,0.0052),(0.0196,0.0066),(0.0180,0.0060),(0.0172,0.0020)],0.1); g=np.linspace(0,2*np.pi,33); gl=np.array([[lp+fw*(0.0286+0.0012*(1-q))+(np.cos(x)*np.array([1.0,0,0])+np.sin(x)*up)*0.0176*q for x in g] for q in(0.0,0.35,0.7,1.0)]); uv=np.stack(np.broadcast_arrays((0.5+0.5*np.array([0.0,0.35,0.7,1.0])[:,None]*np.cos(g)[None]),(0.5+0.5*np.array([0.0,0.35,0.7,1.0])[:,None]*np.sin(g)[None])),-1); parts.append((*facing(*grid(gl,uv),lp),3))
soft(lp+np.array([0.0318,0,0])+fw*0.008,M,(0.0045,0.0070,0.0070),0.1,0.8,20,10)                            # the switch
db=np.array([0,np.cos(EL(np.pi)),np.sin(EL(np.pi))]); bp=C+db*(rb(np.pi)+0.0125); Mb=np.column_stack([[1.0,0,0],db,np.cross([1.0,0,0],db)]); soft(bp,Mb,(0.036,0.0135,0.0215),0.9); soft(bp+db*0.0125,Mb,(0.0255,0.0030,0.0140),0.1,0.35,28,10)
a=np.linspace(0.30,np.pi-0.32,60); e=EL(a)+0.016/0.105; cab=C+np.stack([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)],1)*(rb(a)+0.0008+0.0015*np.sin(a*9))[:,None]; cab=np.concatenate([[lp+fw*0.006+np.array([0.029,0,0])+up*0.006],cab,[bp+np.array([0.033,0,0])+Mb[:,2]*0.006]])
for _ in range(6): cab[1:-1]=(cab[1:-1]*2+cab[:-2]+cab[2:])/4
sweep(cab,0.0019,0.0019,np.array([[0,0,1.0]]),0.1,8,1.0)
# ------------------------------------------------ the mask: a rubber cup from the bridge of the nose to under the chin
face_=F[(np.abs(F[:,0])<0.010)&(F[:,1]<C[1]-0.03)]; lips=face_[(face_[:,2]>hz-0.012)&(face_[:,2]<hz+0.022)]; tip=face_[face_[:,1].argmin()] if face_[:,1].min()<lips[:,1].min() else lips[lips[:,1].argmin()]; nose=face_[(face_[:,2]>lips[lips[:,1].argmin()][2]+0.012)]; tip=nose[nose[:,1].argmin()]; mz=tip[2]-0.031; print("tip of the nose",tip.round(3),"mouth about z %.3f"%mz)
def skin_y(x,z,far=-0.5):
    h=B.ray_cast(Vector((float(x),far,float(z))),Vector((0,1.0,0)),1.0); return h[0][1] if h[0] is not None else np.nan
ph=np.linspace(0,2*np.pi,73); top_,side_w,low=(tip[2]+0.024)-mz,0.0475,0.049
def outline(p):
    s_,c_=np.sin(p),np.cos(p); z=np.where(c_>0,c_*top_,c_*low); w=side_w*np.where(c_>0,np.interp(c_,[0,0.35,0.75,1],[1.0,0.86,0.50,0.40]),np.interp(-c_,[0,0.5,1],[1.0,0.93,0.62])); return s_*w/np.maximum(np.abs(s_),0.5)**0.35,mz+z
ox,oz=outline(ph); ox[-1],oz[-1]=ox[0],oz[0]; oy=np.array([skin_y(x,z) for x,z in zip(ox,oz)]); k_=np.isfinite(oy); oy=np.interp(np.arange(73),np.flatnonzero(k_),oy[k_]); oy=np.convolve(np.concatenate([oy[-5:-1],oy,oy[1:5]]),np.ones(9)/9,"valid"); ap=np.array([0,tip[1]-0.013,mz+0.004]); rows=[]; S=np.linspace(0.02,1,22)
for q_ in S:
    f=q_**2.6; x=ap[0]+(ox-ap[0])*q_; z=ap[2]+(oz-ap[2])*q_; y=ap[1]*(1-f)+(oy-0.0035)*f; sy=np.array([skin_y(a_,b_) for a_,b_ in zip(x,z)]); y=np.minimum(y,np.where(np.isfinite(sy),sy,9)-0.0040-0.0030*(1-q_)); rows.append(np.stack([x,y,z],1))
P=np.array(rows)
for _ in range(5): P[1:-1,:,1]=np.minimum((P[1:-1,:,1]*2+P[:-2,:,1]+P[2:,:,1])/4,P[1:-1,:,1]+0.0004); P[:,-1]=P[:,0]
ed=P[-1]; ce=ed.mean(0); o_=ed-ce; o_[:,1]=0; o_/=np.linalg.norm(o_,axis=1,keepdims=True); fl=[ed+o_*0.0035+[0,0.0006,0],ed+o_*0.0072+[0,0.0036,0],ed+o_*0.0078+[0,0.0062,0],ed+o_*0.0050+[0,0.0068,0]]; P=np.concatenate([P,np.array(fl)]); P[:,-1]=P[:,0]; uv=np.stack(np.broadcast_arrays((ph/(2*np.pi))[None],np.linspace(0,1,len(P))[:,None]),-1); parts.append((*facing(*grid(P,paint(uv,0.1)),np.array([0,ce[1]+0.05,ce[2]])),2))
MB=BVHTree.FromPolygons([tuple(map(float,q)) for q in parts[-1][0]],[tuple(map(int,q)) for q in parts[-1][1]])
def on_mask(x,z): h=MB.ray_cast(Vector((float(x),-0.5,float(z))),Vector((0,1.0,0)),1.0); return np.array(h[0]) if h[0] is not None else np.array([x,ap[1],z])
v0=on_mask(0,mz-0.006); ax=nrm(np.array([0,-1.0,-0.22])); sv(v0-ax*0.003,ax,[(0.0190,0.0),(0.0205,0.0035),(0.0205,0.0085),(0.0185,0.0110),(0.0150,0.0112),(0.0140,0.0098),(0.0060,0.0098),(0.0045,0.0118),(0.0002,0.0118)],0.1)
for sg in(1,-1):
    s0=on_mask(sg*0.031,mz-0.006); ax=nrm(np.array([sg*0.88,-0.52,-0.20])); sv(s0-ax*0.006,ax,[(0.0165,0.0),(0.0165,0.0105)],0.1); fc=s0+ax*0.0035
    sv(fc,ax,[(0.0170,0.000),(0.0330,0.0018),(0.0385,0.0042),(0.0400,0.0080),(0.0400,0.0150),(0.0388,0.0178),(0.0360,0.0188),(0.0340,0.0176),(0.0325,0.0188),(0.0290,0.0178),(0.0270,0.0190),(0.0220,0.0180),(0.0200,0.0192),(0.0120,0.0184),(0.0100,0.0194),(0.0002,0.0194)],0.7,48)
# straps: from the cup's sides under the ears to the neck, and over the cap
for sg in(1,-1):
    e_=np.array([sg*0.0500,oy[np.abs(ph-(np.pi/2 if sg>0 else 3*np.pi/2)).argmin()]-0.004,mz+0.004])
    for hgt,end in((0.010,np.radians(6)),(-0.016,np.radians(-34))):
        p0=e_+[0,0,hgt*0.6]; d0=nrm(p0-C); a0=np.arctan2(d0[0],-d0[1]); e0=np.arcsin(d0[2]); az2=np.linspace(a0,sg*np.pi,46); el2=e0+(end-e0)*np.linspace(0,1,46)**0.75; Lr=[]
        for w in(-0.5,-0.4,0.4,0.5):
            q_=[]
            for x,y in zip(az2,el2+w*0.0145/0.10): d=np.array([np.sin(x)*np.cos(y),-np.cos(x)*np.cos(y),np.sin(y)]); u1,u2=out(d),cap(d); q_.append(np.nanmax([u1 if np.isfinite(u1) else 0.09,u2 if np.isfinite(u2) else 0.0]))
            Lr.append(np.array(q_))
        r_=np.max(Lr,0); r_[0]=max(r_[0],np.linalg.norm(p0-C)); r_=np.convolve(np.pad(r_,4,mode="edge"),np.ones(9)/9,"valid"); r_=np.maximum(r_,np.max(Lr,0)); G=[]
        for w,o in((-0.5,0.0),(-0.4,0.0016),(0.4,0.0016),(0.5,0.0)): y=el2+w*0.0145/0.10; G.append(C+np.stack([np.sin(az2)*np.cos(y),-np.cos(az2)*np.cos(y),np.sin(y)],1)*(r_+0.0006+o)[:,None])
        G=np.array(G); uv=np.stack(np.broadcast_arrays(np.linspace(0,0.33,4)[:,None],np.linspace(0,9,46)[None]),-1); parts.append((*facing(*grid(G,paint(uv,0.3)),C),2))
# ------------------------------------------------ textures
def field(n,cell,seed,oct=3):
    r=np.random.default_rng(seed); o=np.zeros((n,n),np.float32); fr=np.fft.fftfreq(n); k2=fr[:,None]**2+fr[None]**2
    for i in range(oct): w_=np.fft.fft2(r.normal(size=(n,n))); s=cell/2.2**i; g_=np.real(np.fft.ifft2(w_*np.exp(-2*(np.pi*s*0.45)**2*k2))); o+=(g_/g_.std()).astype(np.float32)*0.6**i
    return o/o.std()
def save(name,col,ro,H_,ao,mm):
    dx=(np.roll(H_,-1,1)-np.roll(H_,1,1))/(2*mm); dy=(np.roll(H_,-1,0)-np.roll(H_,1,0))/(2*mm); N=np.dstack([-dx,-dy,np.ones_like(H_)]); N/=np.linalg.norm(N,axis=2,keepdims=True); cv2.imwrite("tex/T_%s_BC.png"%name,(srgb(np.clip(col,0.003,0.9))*255).round().astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_%s_N.png"%name,(N*127.5+127.5).round().clip(0,255).astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_%s_ORM.png"%name,(np.dstack([ao,ro,np.zeros_like(ao)])*255).round().clip(0,255).astype(np.uint8)[...,::-1])
n=1024; vv,uu=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); mm=100/n; big,mid,fin=field(n,200,1),field(n,50,2),field(n,7,3)
def stitch(cols,rows_,rib):
    """Knitted rows of V stitches on a 100 mm tile; rib: every other pair of columns lies deeper."""
    x=uu*cols; k=np.floor(x); fx=x-k-0.5; y=vv*rows_; lean=np.abs(fx)*0.9; fy=(y+lean)%1.0-0.5; leg=np.clip(1-((np.abs(fx)-0.24)/0.23)**2,0,1)*np.sqrt(np.clip(1-(fy/0.52)**2,0,1)); deep=(np.floor(k/2)%2)*rib; return leg,deep
leg,deep=stitch(36,28,1.0); H_=(0.85*leg*(1-0.45*deep)-1.10*deep)+0.12*fin; col=np.float32([0.0190,0.0195,0.0225])*((0.50+0.62*leg)*(1-0.30*deep)*(1+0.12*fin+0.08*mid+0.06*big))[...,None]; lint=(field(n,2.0,9,1)>1.9)[...,None]; col=np.where(lint,col*2.0+0.05,col); du=np.clip(0.11+0.030*mid+0.045*big,0,0.3)[...,None]*np.clip(0.3+0.9*leg,0,1)[...,None]; col=col*(1-du)+np.float32([0.20,0.175,0.145])*du; save("Looter_Knit",col,np.clip(0.93+0.02*fin,0.8,0.98),H_,np.clip(0.55+0.45*leg-0.25*deep,0.2,1),mm)
n=1024; vv,uu=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); big,mid,fin=field(n,180,11),field(n,46,12),field(n,6,13); z=np.floor(uu*5).astype(int); base=np.float32([[0.0165,0.0165,0.0170],[0.0400,0.0420,0.0380],[0.26,0.255,0.245],[0.230,0.105,0.110],[0.260,0.170,0.022]])[z]; ro=np.float32([0.78,0.94,0.55,0.80,0.66])[z]+0.06*mid+0.02*fin
wv=0.5+0.5*np.sin(uu*n*2*np.pi/9)*np.sin(vv*n*2*np.pi/7); base=np.where((z==1)[...,None],base*(0.62+0.72*wv)[...,None],base); gro=np.clip(0.35+0.42*mid+0.25*big,0,1)[...,None]; base=base*(1-0.45*gro)+np.float32([0.030,0.025,0.020])*0.45*gro; dst=np.clip(0.18+0.22*big+0.18*fin,0,0.6)[...,None]; base=base*(1-dst)+np.float32([0.23,0.20,0.165])*dst; scr=(field(n,2.6,15,1)>2.2)[...,None]&((z==0)|(z==4))[...,None]; base=np.where(scr,base*1.9+0.03,base); save("Looter_Gear",base,np.clip(ro+0.10*dst[...,0],0.45,0.97),0.05*fin+0.10*(wv-0.5)*(z==1),np.clip(1-0.25*gro[...,0],0,1),0.2)
# ------------------------------------------------ out
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
V=np.vstack([p[0] for p in parts]); nn=np.cumsum([0]+[len(p[0]) for p in parts]); Tt=np.vstack([p[1]+k for p,k in zip(parts,nn)]); U=np.vstack([p[2] for p in parts]); ren={0:0,2:1,3:2}; mi=np.concatenate([np.full(len(p[1]),ren[p[3]]) for p in parts]); me=bpy.data.meshes.new("SM_Looter_Head"); me.from_pydata(V.tolist(),[],Tt.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",mi.astype(np.int32)); me.polygons.foreach_set("use_smooth",[True]*len(Tt))
for m in("M_Looter_Knit","M_Looter_Gear","M_Looter_Lamp"): me.materials.append(bpy.data.materials.new(m))
ob=bpy.data.objects.new("SM_Looter_Head",me); bpy.context.scene.collection.objects.link(ob); ob.select_set(True); bpy.context.view_layer.objects.active=ob; me.validate()
bpy.ops.export_scene.fbx(filepath="/home/claude/work/cast/out/SM_Looter_Head.fbx",use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,path_mode="STRIP"); pickle.dump([(p[0],p[1],p[2],ren[p[3]]) for p in parts],open("/home/claude/work/cast/looter_head.pkl","wb")); L_=lp+fw*0.031; print("SM_Looter_Head tris",len(Tt),"lamp glass at",L_.round(4),"in the game's body space (cm): %.1f %.1f %.1f"%(L_[0]*100,-L_[1]*100,L_[2]*100))
