"""python3 workgloves.py <cache> <body.fbx> <Name> : knitted work gloves with a rubber palm, worn thin, on the body's own hands: smoothed so that nails and
knuckle lines go, stood off by the thickness of the knit, with a ribbed cuff. Writes out/<cache>_gloves.pkl for export_kit.py and fig.py, and tex/T_<Name>_*.png."""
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
    W0,E0=h("hand_"+sd),h("lowerarm_"+sd); fo=nz(W0-E0); V=H["V"]; q=V-W0; keep=(np.linalg.norm(q,axis=1)<0.24)&(q@fo>-0.062); fs=[f for f in H["F"] if all(keep[v] for v in f)]; use=np.unique([v for f in fs for v in f])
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
    N=vnormals(X,T); N=N if (N*(X-X.mean(0))).sum()>0 else -N; Y=X+N*0.0024                 # stands off first, then the small forms go without the fingers getting thinner
    for i in range(14): Y=Y+(0.52 if i%2==0 else -0.54)*(L@Y/deg-Y)
    for i in range(5): Y=Y+0.35*(L@Y/deg-Y)
    N=vnormals(Y,T); N=N if (N*(Y-Y.mean(0))).sum()>0 else -N; low=((X+N*0.0014-Y)*N).sum(1).clip(0,0.004); Y=Y+N*low[:,None]                                                             # nowhere closer to the skin than 1.4 mm
    F0=nz(h("middle_01_"+sd)-W0); T0=h("index_01_"+sd)-h("pinky_01_"+sd); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(h("index_03_"+sd)-h("index_01_"+sd))>0 else -P0
    al=(Y-W0)@fo*1000; cu=np.clip((-al-18)/14,0,1); Y=Y+N*(cu*0.0016)[:,None]                  # the ribbed cuff is thicker
    u=(Y-W0)@F0*1000; v=(Y-W0)@T0*1000; pn=N@P0; fn=pn[T].mean(1); palm=fn>0; c=np.stack([u,v],-1)[T]; c[...,0]=(c[...,0]+72)*PX; c[...,1]=np.where(palm[:,None],S*0.25,S*0.75)+c[...,1]*PX*0.94
    lo=(c[...,1].min(),c[...,1].max(),c[...,0].min(),c[...,0].max()); print(sd,"points",n,"triangles",len(T),"chart u %.0f..%.0f v %.0f..%.0f"%(lo[2],lo[3],lo[0],lo[1]))
    if sd=="l": keepuv=[]
    parts.append(dict(V=Y,T=T,UV=c/np.array([S,S])*np.array([1,1]),W=w,px=c)); attrs.append(np.column_stack([u,v,pn,al,Y*1000,N])[T]); uvs.append(c)
one=0; im,mask=raster(uvs[one]/S,attrs[one],S,S); on=mask>0; u,v,pn,al=[im[...,i] for i in range(4)]; P=im[...,4:7]; yy,xx=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32),indexing="ij"); mmx,mmy=xx/PX,yy/(PX*0.94); rng=np.random.default_rng(4); G=[gt.noise2(S,S,c_*PX,rng,o) for c_,o in((34,2),(9,3),(2.4,3),(0.6,2))]; big,mid,fin,pin=G
back=yy>S/2; cuff=sstep(-20,-26,al); tip=np.clip((u-118)/40,0,1)
# the knit: columns of loops along the hand, 1.5 mm apart; the cuff is ribbed
cx=mmy/1.55; k=np.floor(cx); fx=cx-k-0.5; r_=mmx/1.25+np.abs(fx)*0.9; fy=r_%1.0-0.5; leg=np.clip(1-((np.abs(fx)-0.24)/0.23)**2,0,1)*np.sqrt(np.clip(1-(fy/0.52)**2,0,1)); rib=0.5+0.5*np.cos(mmy*2*np.pi/6.2)
Hh=0.55*leg+0.10*fin; Hh=np.where(cuff>0,Hh*(1-cuff)+cuff*(0.45*leg+1.5*rib),Hh); knit=np.float32([0.115,0.112,0.100])*(0.55+0.55*leg)[...,None]*(1+0.10*fin+0.07*mid)[...,None]; band=sstep(4,3,np.abs(al+52)); knit=knit*(1-band[...,None])+np.float32([0.16,0.022,0.016])*(0.6+0.5*leg)[...,None]*band[...,None]
# the rubber: palm, fingertips, a little way round the sides; crinkled, rubbed through where he grips
coat=np.where(back,sstep(0.46+0.10*mid*0.5,0.34+0.10*mid*0.5,-pn)*1.0,1.0); coat=np.where(back,np.maximum(coat,sstep(150,158,u+5*mid)),coat); coat*=sstep(-14,-8,al+3*mid)
cr=1-np.abs(gt.noise2(S,S,1.9*PX,rng,3))*1.6; cr=np.clip(cr,-0.4,1); wear=np.clip(0.16*mid+0.14*fin+0.62*np.exp(-((u-152)/16)**2)+0.46*np.exp(-((u-84)/14)**2),0,1)*coat; wear=sstep(0.38,0.95,wear)
rub=np.float32([0.0125,0.0130,0.0135])*(1+0.25*cr+0.12*fin)[...,None]; col=knit*(1-coat[...,None])+rub*coat[...,None]; col=col*(1-0.75*wear[...,None])+knit*0.60*0.75*wear[...,None]; Hh=Hh*(1-coat)+(0.55+0.34*cr+0.12*leg)*coat-0.25*wear; ro=0.94*(1-coat)+(0.66+0.06*fin)*coat; ro=ro*(1-wear)+0.88*wear
# black from years of copper and wet clay: the knit is filthy, dust sits in the crinkles
gr=np.clip(0.60+0.15*mid+0.16*big+0.5*sstep(0.75,0.35,-pn)*back,0,1)*(1-coat); col=col*(1-0.72*gr[...,None])+np.float32([0.022,0.019,0.015])*0.72*gr[...,None]; du=np.clip(0.13+0.07*big+0.05*fin-0.16*cr*coat,0,0.4); col=col*(1-du[...,None])+np.float32([0.175,0.148,0.115])*du[...,None]; ro=np.clip(ro+0.10*du,0.55,0.97)
clay=sstep(0.6,2.8,fin*0.25+mid*0.6+0.9*big); col=col*(1-0.34*clay[...,None])+np.float32([0.085,0.066,0.047])*0.34*clay[...,None]; Hh=Hh+0.20*clay; ao=np.clip(0.62+0.38*np.clip(Hh/0.6,0,1),0.3,1)
dx=(np.roll(Hh,-1,1)-np.roll(Hh,1,1))/(2/PX); dy=(np.roll(Hh,-1,0)-np.roll(Hh,1,0))/(2/PX); Nm=np.dstack([-dx,-dy,np.ones_like(Hh)]); Nm/=np.linalg.norm(Nm,axis=2,keepdims=True); im3=np.dstack([col,np.dstack([ao,ro,np.zeros_like(ao)]),Nm]).astype(np.float32); im3=bleed(im3,on)
save=lambda n_,a: cv2.imwrite("tex/T_%s_%s.png"%(name,n_),a.round().clip(0,255).astype(np.uint8)[...,::-1]); save("BC",srgb(np.clip(im3[...,:3],0.003,0.9))*255); save("ORM",im3[...,3:6]*255); save("N",im3[...,6:9]*127.5+127.5)
D=dict(parts=[dict(V=p["V"],T=p["T"],UV=p["UV"],W=p["W"]) for p in parts],names=names,name=name); pickle.dump(D,open("out/%s_gloves.pkl"%cache,"wb"),protocol=4); print("gloves",sum(len(p["T"]) for p in parts),"triangles, colour",(srgb(im3[...,:3][on]).mean(0)*255).round())
