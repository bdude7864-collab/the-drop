"""python3 priya_hood.py : the hood of Priya's rain shell, rolled down behind her neck and pressed up by the rucksack. Behind her it stands open like a bowl: the loose tail of
the wardrobe's hair, which no setting takes away from the strands, falls into it, and what one sees is the plait. After dress.py for rainshell, fieldvest and pack.
Writes out/priya_hood.pkl and the tiling nylon T_Priya_Hood_{BC,N,ORM}.png, 150 mm a tile. The way of building it is that of hood.py."""
import sys, os, pickle, numpy as np, bpy, cv2
CACHE,FBX,TOP,KNIT="priya","/home/claude/work/cast/MH_Priya_Body.fbx","rainshell","Priya_Hood"
sys.path.insert(0,"/home/claude/work/hands"); os.chdir("/home/claude/work/cloth")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals, noise, ridge
from glove_tex import srgb
b=Body(FBX,CACHE); rng=np.random.default_rng(7); parts=[]
def grid(rows,uv,closed=True):
    """rows (m,n,3) -> v, t, uv per corner; closed round the second axis (its last column repeats the first)."""
    m,n=rows.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); a=(i*n+j).ravel(); t=np.concatenate([np.stack([a,a+1,a+n+1],1),np.stack([a,a+n+1,a+n],1)]); return rows.reshape(-1,3),t,uv.reshape(-1,2)[t]
def facing(v,t,u,c):
    n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); return (v,t[:,::-1],u[:,::-1]) if (n*(v[t].mean(1)-c)).sum()<0 else (v,t,u)
def paint(uv,k,v=1.0): uv=uv.copy(); uv[...,0]=k+((uv[...,0]*3)%1-0.5)*0.15; uv[...,1]=uv[...,1]*v; return uv
def sweep(path,wx,wy,side_,k,n=14,sq=0.55):
    P=np.asarray(path); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); x=np.asarray(side_)-(t*np.asarray(side_)).sum(1,keepdims=True)*t; x/=np.linalg.norm(x,axis=1,keepdims=True); y=np.cross(t,x); g=np.linspace(0,2*np.pi,n+1); co,si=np.cos(g),np.sin(g); co,si=np.sign(co)*np.abs(co)**sq,np.sign(si)*np.abs(si)**sq; V=P[:,None]+co[None,:,None]*x[:,None]*(np.ones(len(P))*wx)[:,None,None]+si[None,:,None]*y[:,None]*(np.ones(len(P))*wy)[:,None,None]; uv=np.stack(np.meshgrid(g/(2*np.pi),np.linspace(0,1,len(P))),-1); v_,t_,c_=grid(V,paint(uv,k,4)); fl=(np.cross(v_[t_[:,1]]-v_[t_[:,0]],v_[t_[:,2]]-v_[t_[:,0]])*(v_[t_].mean(1)-P[cKDTree(P).query(v_[t_].mean(1))[1]])).sum()<0; parts.append((v_,t_[:,::-1] if fl else t_,c_[:,::-1] if fl else c_,2))
J=pickle.load(open("out/%s_%s.pkl"%(CACHE,TOP),"rb")); NECK=J["parts"][0]["V"]; COLLAR=J["parts"][1]["V"]
for g_ in("fieldvest","pack"): Q_=pickle.load(open("out/priya_%s.pkl"%g_,"rb")); assert Q_["names"]==J["names"]; J["parts"]=J["parts"]+Q_["parts"]
JV=np.vstack([p["V"] for p in J["parts"]]); n=np.cumsum([0]+[len(p["V"]) for p in J["parts"]]); JT=np.vstack([np.asarray(p["T"])+k for p,k in zip(J["parts"],n)]); JB=BVHTree.FromPolygons([tuple(map(float,q)) for q in JV],[tuple(map(int,q)) for q in JT]); JN=vnormals(JV,JT); jk=cKDTree(JV); JW=np.vstack([p["W"] for p in J["parts"]]); n1=b.h("neck_01"); nc=n1+np.array([0,-0.004,0]); rim=NECK[(np.linalg.norm(NECK[:,:2]-nc[:2],axis=1)<0.105)&(NECK[:,2]>n1[2]-0.030)]; EDGE=0.185; gz=np.linspace(EDGE*np.pi,(2-EDGE)*np.pi,121); gz=np.where(gz>np.pi,gz-2*np.pi,gz); UZ=np.linspace(0,1,121)      # open in front: it ends on both sides of the collar
 
def at_(a,arr,w): d=np.abs((np.arctan2(rim[:,0]-nc[0],-(rim[:,1]-nc[1]))-a+np.pi)%(2*np.pi)-np.pi)<w; return arr[d]
rr=np.array([np.percentile(np.linalg.norm(at_(a,rim,0.2)[:,:2]-nc[:2],axis=1),85) for a in gz]); zt=np.array([at_(a,rim,0.2)[:,2].max() for a in gz]); k=np.ones(9)/9; sm=lambda q: np.convolve(np.concatenate([np.full(8,q[0]),q,np.full(8,q[-1])]),np.ones(17)/17,"valid"); rr,zt=sm(rr),sm(zt); w=np.abs(gz)/np.pi; full=np.clip((w-EDGE)/0.52,0,1); full=full*full*(3-2*full); H=[]
for i,a in enumerate(gz):
    d=np.array([np.sin(a),-np.cos(a),0]); f=full[i]; hang=0.006+0.088*f**1.25; thick=0.0012+0.0150*f; topz=zt[i]-0.006+0.026*f**1.1; base=nc*[1,1,0]+d*(rr[i]-0.010)+np.array([0,0,topz-0.018]); ou=lambda r,z: base+d*r+np.array([0,0,z])
    prof=[ou(0.000,-0.016),ou(0.001,0.004),ou(0.004,0.016),ou(0.010+0.2*thick,0.0205),ou(0.013+0.7*thick,0.016+0.002*f),ou(0.014+1.0*thick,0.004+0.004*f),ou(0.016+1.35*thick,0.002+0.006*f),ou(0.019+1.8*thick,0.002),ou(0.021+2.3*thick,-0.010-0.10*hang),ou(0.022+2.5*thick,-0.012-0.40*hang),ou(0.020+2.3*thick,-0.012-0.72*hang),ou(0.014+1.5*thick,-0.014-0.95*hang),ou(0.004+0.6*thick,-0.012-0.98*hang)]; s=np.linspace(0,1,len(prof)); g=np.linspace(0,1,44); prof=np.array(prof)
    t_=np.clip((w[i]-0.42)/0.30,0,1); t_=t_*t_*(3-2*t_); zr=0.016+0.060*np.clip((w[i]-0.42)/0.46,0,1)**0.85      # behind her neck it stands open like a bowl, pressed up by the rucksack, and the loose hair below her band falls into it
    k_=np.clip((rr[60]+0.0985-(rr[i]-0.010))/0.1085,0.42,1.0); ou=lambda r,z: base+d*r*k_+np.array([0,0,z]); bowl=np.array([ou(0.000,-0.016),ou(0.004,-0.008),ou(0.032,-0.013),ou(0.072,-0.010),ou(0.095,0.004),ou(0.1045,0.35*zr),ou(0.1100,0.80*zr),ou(0.1165,1.04*zr+0.003),ou(0.1265,0.88*zr),ou(0.1390,0.50*zr),ou(0.1410,0.06*zr),ou(0.1230,-0.026),ou(0.0600,-0.044)]); prof=prof*(1-t_)+bowl*t_; e_=np.clip((w[i]-EDGE)/0.17,0,1); e_=e_*e_*(3-2*e_); root=base+np.array([0,0,-0.004])-d*0.004; prof=root+(prof-root)*(0.02+0.98*e_);      # it grows out of the seam under the collar
    q_=np.stack([np.interp(g,s,prof[:,j]) for j in range(3)],1); [q_.__setitem__(slice(1,-1),(q_[1:-1]*2+q_[:-2]+q_[2:])/4) for _ in range(5)]; H.append(q_)
H=np.array(H).transpose(1,0,2); m,nn=H.shape[:2]; P=(H*1000).reshape(-1,3); az_=np.broadcast_to(gz[None],(m,nn)).ravel(); f_=np.broadcast_to(full[None],(m,nn)).ravel(); nv=lambda V: vnormals(V.reshape(-1,3),grid(V,np.zeros((m,nn,2)))[1]); N_=nv(H); N_=N_ if (N_*(H.reshape(-1,3)-(nc*[1,1,0]+[0,0,zt.mean()]))).sum()>0 else -N_
wr=noise(np.column_stack([az_*5.0,P[:,2]/60,P[:,1]/90])+3)*0.0062*f_+0.0052*f_*(np.clip(ridge(np.column_stack([az_*2.6,P[:,2]/34,P[:,1]/40])+5),0,1)**3)+noise(np.column_stack([az_*11.0,P[:,2]/42,P[:,1]/60])+9)*0.0024*(0.35+f_); Y=H.reshape(-1,3)+N_*wr[:,None]; Y=Y.reshape(m,nn,3); pass
row=np.broadcast_to(np.arange(m)[:,None],(m,nn)).ravel(); Y=Y.reshape(-1,3)
for it_ in range(14):                                                                                     # it rests on the vest, on the straps and on the lid of the rucksack
    d_,j=jk.query(Y,k=6); nj=JN[j].mean(1); nj/=np.maximum(np.linalg.norm(nj,axis=1,keepdims=True),1e-6); q_=((Y[:,None]-JV[j])*nj[:,None]).sum(2).min(1); push=np.clip(0.0045-q_,0,0.045)*(d_[:,0]<0.06)*(row>7)*np.clip((0.84*m-row)/(0.10*m),0,1)*np.clip((np.abs(az_)/np.pi-EDGE-0.015)/0.05,0,1); Y=Y+nj*push[:,None]
    if it_<11: G_=Y.reshape(m,nn,3).copy(); a_=(G_[:-2,1:-1]+G_[2:,1:-1]+G_[1:-1,:-2]+G_[1:-1,2:])/4; G_[1:-1,1:-1]=G_[1:-1,1:-1]*0.72+a_*0.28; Y=G_.reshape(-1,3)
Y=Y.reshape(m,nn,3); vl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Y[:,60],axis=0),axis=1))]); hu=np.stack(np.broadcast_arrays((UZ*2*np.pi*(1-EDGE)*0.105/0.15)[None],(vl/0.15)[:,None]),-1); hv,ht,hc=facing(*grid(Y,hu),nc*[1,1,0]+np.array([0,0,zt.mean()-0.03])); d_,j=jk.query(hv,k=12); w_=1/(d_+0.006)**2; w_/=w_.sum(1,keepdims=True); HW=np.einsum("nk,nkb->nb",w_,JW[j]); hood=[dict(V=hv,T=ht,UV=hc,W=HW)]
pickle.dump(dict(parts=hood,names=J["names"],name=KNIT),open("out/%s_hood.pkl"%CACHE,"wb"),protocol=4); print("hood tris",sum(len(p["T"]) for p in hood))
def field(n,cell,seed,oct=3):
    r=np.random.default_rng(seed); o=np.zeros((n,n),np.float32); fr=np.fft.fftfreq(n); k2=fr[:,None]**2+fr[None]**2
    for i in range(oct): w_=np.fft.fft2(r.normal(size=(n,n))); s=cell/2.2**i; g_=np.real(np.fft.ifft2(w_*np.exp(-2*(np.pi*s*0.45)**2*k2))); o+=(g_/g_.std()).astype(np.float32)*0.6**i
    return o/o.std()
def save(name,col,ro,H_,ao,mm):
    dx=(np.roll(H_,-1,1)-np.roll(H_,1,1))/(2*mm); dy=(np.roll(H_,-1,0)-np.roll(H_,1,0))/(2*mm); N=np.dstack([-dx,-dy,np.ones_like(H_)]); N/=np.linalg.norm(N,axis=2,keepdims=True); cv2.imwrite("tex/T_%s_BC.png"%name,(srgb(np.clip(col,0.003,0.9))*255).round().astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_%s_N.png"%name,(N*127.5+127.5).round().clip(0,255).astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_%s_ORM.png"%name,(np.dstack([ao,ro,np.zeros_like(ao)])*255).round().clip(0,255).astype(np.uint8)[...,::-1])
from priya import TEAL, DEEP
n=1024; vv,uu=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); mm=150/n; big,mid,fin,pin=field(n,300,1),field(n,90,2),field(n,22,3),field(n,8,4,2); ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
rip=np.maximum(ss(0.36,0.12,np.abs(((uu*150)%4.4118)-2.2059)),ss(0.36,0.12,np.abs(((vv*150)%4.4118)-2.2059))); wet=np.clip(0.62+0.30*big+0.16*mid,0,1); d=ss(1.55,2.15,fin*0.80+pin*0.55); col=TEAL*(0.965+0.055*rip+0.05*fin+0.04*mid)[...,None]; col=col*(1-0.34*wet)[...,None]*(1-0.20*d)[...,None]; crease=np.clip(np.abs(field(n,120,8,2)),0,3); line=np.exp(-(crease/0.045)**2); col=col*(1+0.10*line)[...,None]
save(KNIT,col,np.clip((0.68*(1-wet)+0.57*wet)*(1-d)+0.34*d,0.3,0.95),0.03*rip+0.22*d+0.10*line+0.10*mid,np.full((n,n),0.92,np.float32),mm)
