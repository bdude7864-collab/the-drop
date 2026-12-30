"""python3 moss_head.py [preview.jpg] : what Jonah Moss has on his head: a grey knitted beanie with a turned-up edge, curls coming out from under it, a gaming headset over it.
Writes SM_Moss_Head.fbx in the space of his body (hung on the head bone), the hood of his sweater as ../cloth/out/moss_hood.pkl, and the textures T_Moss_{Rib,Knit,Headset,Hair}_*.png."""
import sys, os, pickle, numpy as np, bpy, cv2
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals, noise
from glove_tex import srgb
b=Body("/home/claude/work/cast/MH_Moss_Body.fbx","moss"); F,T=b.FV,b.FT; top=F[:,2].max(); hz=b.h("head")[2]; rng=np.random.default_rng(7)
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
# ------------------------------------------------ curls under the edge
def lock(p,d,n,L,curl,wave,count=11,seg=10):
    """One curl: a dozen fine ribbons that follow the same screw line and come together at the tip."""
    s=np.linspace(0,1,seg); d=nrm(d); s1=nrm(np.cross(d,n)); a=rng.uniform(0,6.28)+s*wave*2*np.pi; c=curl*np.clip(s*3,0,1)*(1-0.35*s); mid=p+np.outer(s*L,d)+np.outer(c*np.sin(a),s1)+np.outer(c*np.cos(a)+0.003*s,n); mid[:,2]-=0.005*s**2; o=[]
    for _ in range(count):
        q=rng.normal(size=2)*0.0017; e=rng.uniform(0.72,1.08); path=mid[0]+(mid-mid[0])*e+np.outer((1-0.75*s)*q[0]+0.0005*np.sin(s*9+q[0]*4000),s1)+np.outer((1-0.75*s)*q[1],n); t=np.gradient(path,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); x=np.cross(t,n+0.6*rng.normal(size=3)); x/=np.linalg.norm(x,axis=1,keepdims=True); w=rng.uniform(0.00035,0.00062)*(1-0.85*s**2); V=np.stack([path-x*w[:,None],path+x*w[:,None]],1); k=rng.uniform(0,0.95); o.append(grid(V,np.stack(np.broadcast_arrays(k+np.array([[0,0.012]]),s[:,None]),-1)))
    return o
for i in range(330):
    a=rng.uniform(-np.pi,np.pi); deg=np.abs(np.degrees(a)); dens=np.interp(deg,[0,25,50,75,100,140,180],[0.70,0.9,1.0,0.55,0.5,1.0,1.0])
    if rng.random()>dens: continue
    e=np.interp(a,az,el0)+rng.uniform(-0.01,0.09); d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]); r_=out(d)
    if not np.isfinite(r_): continue
    p=C+d*(r_+rng.uniform(0.0015,0.0065)); L=np.interp(deg,[0,35,60,90,120,180],[0.017,0.020,0.030,0.030,0.034,0.038])*rng.uniform(0.7,1.25); dn=np.array([0.45*rng.normal(),0.30*rng.normal(),-1.0])+d*rng.uniform(0.15,0.55); [parts.append((*g_,1)) for g_ in lock(p,dn,d,L,rng.uniform(0.0025,0.0050),rng.uniform(0.8,1.7))]
# ------------------------------------------------ the headset; u in the strip of its texture: 0.1 shell, 0.3 cushion, 0.5 metal, 0.7 foam, 0.9 accent
def paint(uv,k,v=1.0): uv=uv.copy(); uv[...,0]=k+((uv[...,0]*3)%1-0.5)*0.15; uv[...,1]=uv[...,1]*v; return uv
def lathe(c,ax,up,prof,k,sx=1.0,n=40):
    ax=nrm(ax); s=nrm(np.cross(up,ax)); u_=np.cross(ax,s); g=np.linspace(0,2*np.pi,n+1); rows=np.array([c+ax*h+(np.cos(g)[:,None]*s*r*sx+np.sin(g)[:,None]*u_*r) for r,h in prof]); uv=np.stack(np.meshgrid(g/(2*np.pi),np.linspace(0,1,len(prof))),-1); parts.append((*facing(*grid(rows,paint(uv,k)),rows.mean((0,1))),2))
def sweep(path,wx,wy,side_,k,n=14,sq=0.55):
    P=np.asarray(path); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); x=np.asarray(side_)-(t*np.asarray(side_)).sum(1,keepdims=True)*t; x/=np.linalg.norm(x,axis=1,keepdims=True); y=np.cross(t,x); g=np.linspace(0,2*np.pi,n+1); co,si=np.cos(g),np.sin(g); co,si=np.sign(co)*np.abs(co)**sq,np.sign(si)*np.abs(si)**sq; V=P[:,None]+co[None,:,None]*x[:,None]*(np.ones(len(P))*wx)[:,None,None]+si[None,:,None]*y[:,None]*(np.ones(len(P))*wy)[:,None,None]; uv=np.stack(np.meshgrid(g/(2*np.pi),np.linspace(0,1,len(P))),-1); v_,t_,c_=grid(V,paint(uv,k,4)); fl=(np.cross(v_[t_[:,1]]-v_[t_[:,0]],v_[t_[:,2]]-v_[t_[:,0]])*(v_[t_].mean(1)-P[cKDTree(P).query(v_[t_].mean(1))[1]])).sum()<0; parts.append((v_,t_[:,::-1] if fl else t_,c_[:,::-1] if fl else c_,2))
cups=[]
for sg in(1,-1):
    e=np.array([ear[0]*sg,ear[1]-0.004,ear[2]+0.004]); ax=nrm(np.array([sg,-0.05,0.10])); c=e-ax*0.007; up=np.array([0,0,1.0]); lathe(c,ax,up,[(0.026,0.004),(0.031,-0.001),(0.038,0.000),(0.0425,0.005),(0.0435,0.011),(0.0420,0.017),(0.036,0.019)],0.3,0.90); lathe(c,ax,up,[(0.0395,0.0165),(0.0425,0.0180),(0.0432,0.0230),(0.0425,0.0330),(0.0390,0.0385),(0.0340,0.0400),(0.0320,0.0392),(0.0300,0.0400),(0.0150,0.0408),(0.0002,0.0408)],0.1,0.90); lathe(c+ax*0.0400,ax,up,[(0.0195,0.0004),(0.0215,0.0014),(0.0225,0.0014),(0.0240,0.0002)],0.9,0.90); cups.append((c,ax))
bd=[]; 
for a in np.linspace(-np.pi/2,np.pi/2,61): d=np.array([np.sin(a),0.02,np.cos(a)]); d=nrm(d); r_=out(d); r_=r_ if np.isfinite(r_) else 0.1; bd.append(r_+0.021+0.004*np.cos(a)**2)
bd=np.convolve(np.concatenate([[bd[0]]*8,bd,[bd[-1]]*8]),np.ones(17)/17,"valid"); ang=np.linspace(-np.pi/2,np.pi/2,61); arcp=np.array([C+np.array([np.sin(a),0.02,np.cos(a)])*r for a,r in zip(ang,bd)]); c0,ax0=cups[1]; c1,ax1=cups[0]; use=arcp[(arcp[:,2]>ear[2]+0.055)]; endl,endr=c0+ax0*0.026+np.array([0,0,0.034]),c1+ax1*0.026+np.array([0,0,0.034]); path=np.concatenate([[endl,endl+[0,0,0.012]],use,[endr+[0,0,0.012],endr]]); s_=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]); g=np.linspace(0,s_[-1],90); path=np.stack([np.interp(g,s_,path[:,i]) for i in range(3)],1); 
for _ in range(14): path[1:-1]=(path[1:-1]*2+path[:-2]+path[2:])/4
u_=np.linspace(-1,1,90); sweep(path,0.0135-0.0045*np.abs(u_)**3,0.0028+0.0006*np.cos(u_*1.5),np.array([[0,1.0,0]]),0.1); m=np.abs(u_)<0.52; inner=path[m]-np.array([nrm(p-C) for p in path[m]])*0.0060; sweep(inner,0.0125*np.sqrt(np.clip(1-(u_[m]/0.53)**6,0.05,1)),0.0050*np.sqrt(np.clip(1-(u_[m]/0.53)**6,0.05,1)),np.array([[0,1.0,0]]),0.3)
for sg,(c,ax) in zip((1,-1),cups):
    for dy in(-0.030,0.030): p=c+ax*0.029; y=np.array([0,dy,0]); e_=c+ax*0.026+np.array([0,0,0.040]); q_=np.array([p+y+[0,0,0.004],p+y*1.02+[0,0,0.020],e_+y*0.80+[0,0,0.002],e_+y*0.45+[0,0,0.009],e_+y*0.10+[0,0,0.010]]); s=np.linspace(0,1,5); g=np.linspace(0,1,18); q_=np.stack([np.interp(g,s,q_[:,i]) for i in range(3)],1); [q_.__setitem__(slice(1,-1),(q_[1:-1]*2+q_[:-2]+q_[2:])/4) for _ in range(4)]; sweep(q_,0.0036,0.0026,np.array([[float(sg),0,0]]),0.5,10,0.9)
c,ax=cups[0]; a0=c+ax*0.030+np.array([0,-0.030,-0.020]); mic=np.array([ear[0]*0.42,mouth-0.012,hz+0.002]); mid1=np.array([ear[0]*1.12,ear[1]*0.45+mouth*0.55,hz+0.000]); g=np.linspace(0,1,40)[:,None]; boom=(1-g)**2*a0+2*g*(1-g)*mid1+g**2*mic; sweep(boom,0.0024,0.0024,np.array([[0,0,1.0]]),0.1,10,1.0); dm=nrm(boom[-1]-boom[-4]); lathe(boom[-1]-dm*0.004,dm,np.array([0,0,1.0]),[(0.0030,-0.006),(0.0068,-0.003),(0.0086,0.004),(0.0088,0.011),(0.0074,0.018),(0.0040,0.0215),(0.0002,0.0222)],0.7,1.0,20)
# ------------------------------------------------ the hood of the sweater, lying on the back over the vest
J=pickle.load(open("out/moss_hoodie.pkl","rb")); JV=np.vstack([p["V"] for p in J["parts"]]); n=np.cumsum([0]+[len(p["V"]) for p in J["parts"]]); JT=np.vstack([np.asarray(p["T"])+k for p,k in zip(J["parts"],n)]); JB=BVHTree.FromPolygons([tuple(map(float,q)) for q in JV],[tuple(map(int,q)) for q in JT]); JN=vnormals(JV,JT); jk=cKDTree(JV); JW=np.vstack([p["W"] for p in J["parts"]]); n1=b.h("neck_01"); nc=n1+np.array([0,-0.004,0]); rim=JV[(np.linalg.norm(JV[:,:2]-nc[:2],axis=1)<0.12)&(JV[:,2]>n1[2]-0.01)]; gz=np.linspace(-np.pi,np.pi,121); 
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
pickle.dump(dict(parts=hood,names=J["names"],name="Moss_Knit"),open("out/moss_hood.pkl","wb"),protocol=4); print("hood tris",sum(len(p["T"]) for p in hood))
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
leg,deep=stitch(40,30,1.0); H_=(0.85*leg*(1-0.45*deep)-1.10*deep)+0.10*fin; col=np.float32([0.150,0.152,0.158])*((0.45+0.62*leg)*(1-0.38*deep)*(1+0.10*fin+0.07*mid+0.05*big))[...,None]; heath=(field(n,2.2,9,1)>1.2)[...,None]; col=np.where(heath,col*1.5+0.02,col); save("Moss_Rib",col,np.clip(0.93+0.02*fin,0.8,0.98),H_,np.clip(0.55+0.45*leg-0.25*deep,0.2,1),mm)
leg,deep=stitch(68,54,0.0); H_=0.30*leg+0.08*fin; M_=np.float32([0.0900,0.0105,0.0120]); col=M_*((0.62+0.46*leg)*(1+0.09*fin+0.08*mid+0.07*big))[...,None]; pill=np.clip((field(n,3.0,5,1)-1.6)*1.2,0,1)[...,None]*0.4; col=col*(1-pill)+(M_*2+0.02)*pill; save("Moss_Knit",col,np.clip(0.92+0.02*fin,0.8,0.98),H_,np.clip(0.70+0.30*leg,0.3,1),mm)
n=512; vv,uu=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); mid,fin=field(n,40,12),field(n,5,13); z=np.floor(uu*5).astype(int); base=np.float32([[0.014,0.014,0.015],[0.016,0.0155,0.0155],[0.30,0.30,0.30],[0.011,0.011,0.012],[0.20,0.012,0.010]])[z]; ro=np.float32([0.52,0.62,0.42,0.95,0.45])[z]+0.07*mid*(z!=3)+0.02*fin; d=np.clip(0.30+0.35*mid+0.2*fin,0,1)[...,None]*0.30; col=base*(1-d)+np.float32([0.060,0.052,0.044])*d; scr=(field(n,3,15,1)>2.1)[...,None]; col=np.where(scr&(z==0)[...,None],col*2.6+0.01,col); H_=np.float32([0.03,0.10,0.02,0.45,0.02])[z]*fin; save("Moss_Headset",col,np.clip(ro,0.3,0.97),H_,np.ones((n,n),np.float32),0.25)
n=256; vv,uu=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); s=field(n,2.0,21,1)*(1+0*vv); s=np.repeat(s[:1],n,0); col=np.float32([0.115,0.041,0.017])*((0.50+0.70*vv)*(1+0.35*s))[...,None]; save("Moss_Hair",col,np.full((n,n),0.52,np.float32),0.02*s,np.clip(0.55+0.5*vv,0,1),0.2)
# ------------------------------------------------ out
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
V=np.vstack([p[0] for p in parts]); nn=np.cumsum([0]+[len(p[0]) for p in parts]); Tt=np.vstack([p[1]+k for p,k in zip(parts,nn)]); U=np.vstack([p[2] for p in parts]); mi=np.concatenate([np.full(len(p[1]),p[3]) for p in parts]); me=bpy.data.meshes.new("SM_Moss_Head"); me.from_pydata(V.tolist(),[],Tt.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",mi.astype(np.int32)); me.polygons.foreach_set("use_smooth",[True]*len(Tt)); [me.materials.append(bpy.data.materials.new(k)) for k in("M_Moss_Rib","M_Moss_Hair","M_Moss_Headset")]; me.validate(); o=bpy.data.objects.new("SM_Moss_Head",me); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath="/home/claude/work/cast/SM_Moss_Head.fbx",use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,path_mode="STRIP"); pickle.dump(parts,open("/home/claude/work/cast/moss_head.pkl","wb")); print("SM_Moss_Head tris",len(Tt),{k:int((mi==i).sum()) for i,k in enumerate(("beanie","hair","headset"))},V.min(0).round(3),V.max(0).round(3))
