"""python3 hood.py <cache> <body fbx> <top garment> <Knit texture name> r g b : the hood of a sweater, lying on the back, with its two cords (cut out of cast/moss_head.py).
Writes out/<cache>_hood.pkl and the tiling knit T_<name>_{BC,N,ORM}.png, 100 mm a tile, in the linear colour given."""
import sys, os, pickle, numpy as np, bpy, cv2
A=sys.argv; CACHE,FBX,TOP,KNIT=A[1:5]
sys.path.insert(0,"/home/claude/work/hands"); os.chdir("/home/claude/work/cloth")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals, noise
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
J=pickle.load(open("out/%s_%s.pkl"%(CACHE,TOP),"rb")); JV=np.vstack([p["V"] for p in J["parts"]]); n=np.cumsum([0]+[len(p["V"]) for p in J["parts"]]); JT=np.vstack([np.asarray(p["T"])+k for p,k in zip(J["parts"],n)]); JB=BVHTree.FromPolygons([tuple(map(float,q)) for q in JV],[tuple(map(int,q)) for q in JT]); JN=vnormals(JV,JT); jk=cKDTree(JV); JW=np.vstack([p["W"] for p in J["parts"]]); n1=b.h("neck_01"); nc=n1+np.array([0,-0.004,0]); rim=JV[(np.linalg.norm(JV[:,:2]-nc[:2],axis=1)<0.12)&(JV[:,2]>n1[2]-0.01)]; gz=np.linspace(-np.pi,np.pi,121); 
def at_(a,arr,w): d=np.abs((np.arctan2(rim[:,0]-nc[0],-(rim[:,1]-nc[1]))-a+np.pi)%(2*np.pi)-np.pi)<w; return arr[d]
rr=np.array([np.percentile(np.linalg.norm(at_(a,rim,0.2)[:,:2]-nc[:2],axis=1),85) for a in gz]); zt=np.array([at_(a,rim,0.2)[:,2].max() for a in gz]); k=np.ones(9)/9; sm=lambda q: np.convolve(np.concatenate([q[-9:-1],q,q[1:9]]),np.ones(17)/17,"valid"); rr,zt=sm(rr),sm(zt); w=np.abs(gz)/np.pi; full=np.clip((w-0.16)/0.62,0,1); full=full*full*(3-2*full); H=[]
for i,a in enumerate(gz):
    d=np.array([np.sin(a),-np.cos(a),0]); f=full[i]; hang=0.018+0.105*f**1.6; thick=0.007+0.017*f; topz=zt[i]+0.004+0.010*f; base=nc*[1,1,0]+d*(rr[i]-0.010)+np.array([0,0,topz-0.018]); ou=lambda r,z: base+d*r+np.array([0,0,z])
    prof=[ou(0.000,-0.016),ou(0.001,0.004),ou(0.004,0.016),ou(0.010+0.2*thick,0.0205),ou(0.013+0.7*thick,0.016+0.002*f),ou(0.014+1.0*thick,0.004+0.004*f),ou(0.016+1.35*thick,0.002+0.006*f),ou(0.019+1.8*thick,0.002),ou(0.021+2.3*thick,-0.010-0.10*hang),ou(0.022+2.5*thick,-0.012-0.40*hang),ou(0.020+2.3*thick,-0.012-0.72*hang),ou(0.014+1.5*thick,-0.014-0.95*hang),ou(0.004+0.6*thick,-0.012-0.98*hang)]; s=np.linspace(0,1,len(prof)); g=np.linspace(0,1,44); prof=np.array(prof); q_=np.stack([np.interp(g,s,prof[:,j]) for j in range(3)],1); [q_.__setitem__(slice(1,-1),(q_[1:-1]*2+q_[:-2]+q_[2:])/4) for _ in range(5)]; H.append(q_)
H=np.array(H).transpose(1,0,2); H[:,-1]=H[:,0]; m,nn=H.shape[:2]; P=(H*1000).reshape(-1,3); az_=np.broadcast_to(gz[None],(m,nn)).ravel(); f_=np.broadcast_to(full[None],(m,nn)).ravel(); nv=lambda V: vnormals(V.reshape(-1,3),grid(V,np.zeros((m,nn,2)))[1]); N_=nv(H); N_=N_ if (N_*(H.reshape(-1,3)-(nc*[1,1,0]+[0,0,zt.mean()]))).sum()>0 else -N_
wr=noise(np.column_stack([az_*5.0,P[:,2]/60,P[:,1]/90])+3)*0.0050*f_+noise(np.column_stack([az_*11.0,P[:,2]/42,P[:,1]/60])+9)*0.0024*(0.35+f_); Y=H.reshape(-1,3)+N_*wr[:,None]; Y=Y.reshape(m,nn,3); Y[:,-1]=Y[:,0]
row=np.broadcast_to(np.arange(m)[:,None],(m,nn)).ravel(); Y=Y.reshape(-1,3)
for _ in range(3):                                                                                       # it rests on the vest
    d_,j=jk.query(Y,k=5); nj=JN[j].mean(1); nj/=np.maximum(np.linalg.norm(nj,axis=1,keepdims=True),1e-6); q_=((Y-JV[j].mean(1))*nj).sum(1); push=np.clip(0.004-q_,0,0.03)*(d_[:,0]<0.05)*(row>12); Y=Y+nj*push[:,None]
Y=Y.reshape(m,nn,3); Y[:,-1]=Y[:,0]; vl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Y[:,60],axis=0),axis=1))]); hu=np.stack(np.broadcast_arrays((gz*0.105/0.10)[None],(vl/0.10)[:,None]),-1); hv,ht,hc=facing(*grid(Y,hu),nc*[1,1,0]+np.array([0,0,zt.mean()-0.03])); d_,j=jk.query(hv,k=12); w_=1/(d_+0.006)**2; w_/=w_.sum(1,keepdims=True); HW=np.einsum("nk,nkb->nb",w_,JW[j]); hood=[dict(V=hv,T=ht,UV=hc,W=HW)]
def cord(a0,L):
    i=np.abs(gz-a0).argmin(); p=Y[14,i].copy(); P=[p]; 
    for k_ in range(1,16):
        q_=P[-1]+np.array([0,0,-L/15]); h=JB.find_nearest(Vector(tuple(map(float,q_))),0.1); nn_=JN[jk.query(np.array(h[0]))[1]]; P.append(np.array(h[0])+nn_*0.0042+np.array([0.0006*np.sin(k_*1.3),0,0]))
    return np.array(P)
sv=len(parts); [sweep(cord(a,L),0.0024,0.0024,np.array([[1.0,0,0]]),0.0,8,1.0) for a,L in((0.33,0.165),(-0.36,0.140))]; cords=parts[sv:]; del parts[sv:]
for v,t,u,_ in cords: d_,j=jk.query(v,k=6); hood.append(dict(V=v,T=t,UV=np.stack([0.02*((u[...,0]*50)%1),u[...,1]*0.4],-1),W=JW[j].mean(1)))
pickle.dump(dict(parts=hood,names=J["names"],name=KNIT),open("out/%s_hood.pkl"%CACHE,"wb"),protocol=4); print("hood tris",sum(len(p["T"]) for p in hood))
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
leg,deep=stitch(68,54,0.0); H_=0.30*leg+0.08*fin; M_=np.float32([float(q) for q in A[5:8]]); col=M_*((0.62+0.46*leg)*(1+0.09*fin+0.08*mid+0.07*big))[...,None]; pill=np.clip((field(n,3.0,5,1)-1.6)*1.2,0,1)[...,None]*0.4; col=col*(1-pill)+(M_*2+0.02)*pill; save(KNIT,col,np.clip(0.92+0.02*fin,0.8,0.98),H_,np.clip(0.70+0.30*leg,0.3,1),mm)
