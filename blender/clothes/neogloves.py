"""python3 neogloves.py <cache> <body.fbx> <Name> : five-finger neoprene gloves on the body's own hands (after workgloves.py): thick, soft forms, the seams on the outside between the fingers, smooth rubber
on palm and fingertips, a cuff that goes over the sleeve and is held by a strip of hook tape. Writes out/<cache>_gloves.pkl and tex/T_<Name>_*.png."""
import sys, os, pickle, numpy as np, cv2
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth"); cache,src,name=sys.argv[1:4]
from rigdata import load
from uvraster2 import raster
import glove_tex as gt
from glove_tex import srgb, sstep, bleed
from dress import MAIN
from body import vnormals
from scipy.sparse import coo_matrix
H=load(src,"../cloth/%s_hands"%cache); B=H["bones"]; h=lambda n: np.asarray(B[n]["head"],float); nz=lambda v: v/np.linalg.norm(v); S=2048; PX=6.4; parts=[]; attrs=[]; uvs=[]
fing=sorted(n for n in B if any(n.startswith(k) for k in("thumb","index","middle","ring","pinky","hand_","wrist","lowerarm")))
names=[n for n in MAIN if n in B]+[n for n in fing if n not in MAIN]; ix={n:i for i,n in enumerate(names)}
for sd in("l","r"):
    W0,E0=h("hand_"+sd),h("lowerarm_"+sd); fo=nz(W0-E0); V=H["V"]; q=V-W0; keep=(np.linalg.norm(q,axis=1)<0.24)&(q@fo>-0.088); fs=[f for f in H["F"] if all(keep[v] for v in f)]; use=np.unique([v for f in fs for v in f])
    k=np.round(V[use]*1e5).astype(np.int64); _,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); at=dict(zip(use,inv)); X=V[use][first].copy(); T=[]
    for f in fs:
        g=[at[v] for v in f]
        for a in range(1,len(g)-1):
            if len({g[0],g[a],g[a+1]})==3: T.append((g[0],g[a],g[a+1]))
    T=np.array(T); n=len(X); w=np.zeros((n,len(names)))
    for a,v in enumerate(use[first]):
        for b,x in H["W"][v]:
            while b is not None and b not in ix: b=B[b]["parent"]
            w[a,ix[b or "hand_"+sd]]+=x
    e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); L=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); deg=np.asarray(L.sum(1)).ravel()[:,None]
    N=vnormals(X,T); N=N if (N*(X-X.mean(0))).sum()>0 else -N; Y=X+N*0.0040                 # stands off first, then the small forms go without the fingers getting thinner
    for i in range(26): Y=Y+(0.52 if i%2==0 else -0.54)*(L@Y/deg-Y)
    for i in range(5): Y=Y+0.35*(L@Y/deg-Y)
    N=vnormals(Y,T); N=N if (N*(Y-Y.mean(0))).sum()>0 else -N; low=((X+N*0.0028-Y)*N).sum(1).clip(0,0.006); Y=Y+N*low[:,None]                                                             # nowhere closer to the skin than 1.4 mm
    F0=nz(h("middle_01_"+sd)-W0); T0=h("index_01_"+sd)-h("pinky_01_"+sd); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(h("index_03_"+sd)-h("index_01_"+sd))>0 else -P0
    al=(Y-W0)@fo*1000; cu=np.clip((-al-8)/34,0,1); cu=cu*cu*(3-2*cu); Y=Y+N*(cu*0.0085)[:,None]                  # the ribbed cuff is thicker
    u=(Y-W0)@F0*1000; v=(Y-W0)@T0*1000; pn=N@P0; fn=pn[T].mean(1); palm=fn>0; c=np.stack([u,v],-1)[T]; c[...,0]=(c[...,0]+72)*PX; c[...,1]=np.where(palm[:,None],S*0.25,S*0.75)+c[...,1]*PX*0.94
    lo=(c[...,1].min(),c[...,1].max(),c[...,0].min(),c[...,0].max()); print(sd,"points",n,"triangles",len(T),"chart u %.0f..%.0f v %.0f..%.0f"%(lo[2],lo[3],lo[0],lo[1]))
    if sd=="l": keepuv=[]
    parts.append(dict(V=Y,T=T,UV=c/np.array([S,S])*np.array([1,1]),W=w,px=c)); attrs.append(np.column_stack([u,v,pn,al,Y*1000,N])[T]); uvs.append(c)
one=0; im,mask=raster(uvs[one]/S,attrs[one],S,S); on=mask>0; u,v,pn,al=[im[...,i] for i in range(4)]; yy,xx=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32),indexing="ij"); mmx,mmy=xx/PX,yy/(PX*0.94); rng=np.random.default_rng(14); G=[gt.noise2(S,S,c_*PX,rng,o) for c_,o in((34,2),(9,3),(2.4,3),(0.6,2))]; big,mid,fin,pin=G
back=yy>S/2; tan=np.sqrt(np.clip(1-pn**2,0,1)); side=np.exp(-(pn/0.24)**2)
g=0.5+0.5*np.sin(mmx*2*np.pi/1.05)*np.sin(mmy*2*np.pi/1.05); col=np.float32([0.0118,0.0124,0.0134])*(0.86+0.20*g)[...,None]*(1+0.10*fin+0.10*big)[...,None]; ro=0.90+0.02*fin; Hh=0.05*g+0.10*mid
worn=np.float32([0.052,0.053,0.054]); mixin=lambda m,c,r=None: (col*(1-m[...,None])+np.asarray(c,np.float32)*m[...,None],ro if r is None else ro*(1-m)+r*m)
palm=np.where(back,0.0,sstep(0.30,0.55,pn)); palm=np.maximum(palm,np.where(back,sstep(154,162,u+3*mid),sstep(120,130,u))); palm*=sstep(-6,2,al); wf=np.maximum(np.sin((mmx+mmy)*2*np.pi/4.4),np.sin((mmx-mmy)*2*np.pi/4.4)); wf=np.clip(wf*1.6-0.6,0,1)
col,ro=mixin(palm*0.95,np.float32([0.0175,0.0177,0.0182]),0.66); Hh=Hh+palm*(0.55-0.50*wf)
seam=side*sstep(8,16,al)*0.9; col,ro=mixin(seam*0.35,worn*0.8,0.92); Hh=Hh+0.35*seam
for x0 in(-34.0,-52.0): d=np.abs(al-x0); st=np.exp(-(d/0.5)**2)*(np.sin(mmy*2*np.pi/3.0)>-0.2); col,ro=mixin(st*0.6,worn*1.1)
tape=sstep(9.5,8.7,np.abs(al+43)); col,ro=mixin(tape*0.85,np.float32([0.020,0.020,0.021])*(1+0.25*pin)[...,None],0.96); Hh=Hh+tape*(0.9+0.12*pin)
rub=np.clip(sstep(0.2,1.5,0.6*mid+0.5*fin+0.9*np.exp(-((u-88)/12)**2)*back+1.0*np.exp(-((u-150)/14)**2)),0,1); col,ro=mixin(rub*0.20,worn*0.9,0.92); bloom=np.clip(0.30+0.22*big+0.14*mid,0,0.9); col,ro=mixin(bloom*0.20,worn*0.7)
silt=np.clip(sstep(0.3,1.8,mid*0.7+0.6*big+0.3*fin)+0.4*wf*palm,0,1); col,ro=mixin(silt*0.085,np.float32([0.150,0.128,0.098])*0.55,0.95); ao=np.clip(0.80+0.16*np.clip(Hh,-1,1)-0.35*side*sstep(70,95,u)*sstep(130,110,u),0.35,1)
dx=(np.roll(Hh,-1,1)-np.roll(Hh,1,1))/(2/PX); dy=(np.roll(Hh,-1,0)-np.roll(Hh,1,0))/(2/PX); Nm=np.dstack([-dx,-dy,np.ones_like(Hh)]); Nm/=np.linalg.norm(Nm,axis=2,keepdims=True); im3=np.dstack([col,np.dstack([ao,np.clip(ro,0.4,0.97),np.zeros_like(ao)]),Nm]).astype(np.float32); im3=bleed(im3,on)
save=lambda n_,a: cv2.imwrite("tex/T_%s_%s.png"%(name,n_),a.round().clip(0,255).astype(np.uint8)[...,::-1]); save("BC",srgb(np.clip(im3[...,:3],0.003,0.9))*255); save("ORM",im3[...,3:6]*255); save("N",im3[...,6:9]*127.5+127.5)
D=dict(parts=[dict(V=p["V"],T=p["T"],UV=p["UV"],W=p["W"]) for p in parts],names=names,name=name); pickle.dump(D,open("out/%s_gloves.pkl"%cache,"wb"),protocol=4); print("gloves",sum(len(p["T"]) for p in parts),"triangles, colour",(srgb(im3[...,:3][on]).mean(0)*255).round())
