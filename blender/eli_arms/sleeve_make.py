"""The jacket's sleeves for the game: the simulated cloth carried back to the straight arm, its cuff with a closing tab, and one 4096 texture for both
sleeves and the two grey merino cuffs. Everything is built on the left arm; the right one is mirrored when the arms are put together."""
import sys, time, pickle, gc, numpy as np, cv2
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image, ImageDraw, ImageFont
import glove_tex as gt
from glove_tex import noise2, thread, srgb, lin, hexl, Photo, sstep, bleed
from glove2 import noise, ridge, vnormals
from armlib import *
import merino as me
A=4096; SW,SH=2048,2752; MG=(1024,852)                                                      # atlas; a sleeve's field; a merino cuff's field
def rot(a,deg):
    t=np.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def up(G,nl,nr,order=3):
    """Grid (rows, columns round the arm, k) -> finer grid with the first column repeated at the end."""
    G=G if G.ndim==3 else G[...,None]; n,m=G.shape[:2]; P=np.concatenate([G[:,-4:],G,G[:,:5]],1); i,j=np.meshgrid(np.linspace(0,n-1,nl),np.linspace(0,m,nr)+4,indexing="ij")
    return np.stack([map_coordinates(P[...,k],[i,j],order=order,mode="nearest") for k in range(G.shape[2])],-1)
def gnormal(X):
    """Normals of a closed grid whose last column repeats the first."""
    Q=np.concatenate([X[:,-2:-1],X,X[:,1:2]],1); dj=Q[:,2:]-Q[:,:-2]; di=np.gradient(X,axis=0); n=np.cross(dj,di); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-12)
def soft(X,k,wrap=True):
    for _ in range(k):
        Y=np.concatenate([X[:1],X,X[-1:]],0); X=0.25*Y[:-2]+0.5*X+0.25*Y[2:]; Y=np.concatenate([X[:,-1:],X,X[:,:1]],1); X=0.25*Y[:,:-2]+0.5*X+0.25*Y[:,2:]
    return X
def px(G,w,h,order=1): return cv2.resize(np.concatenate([G,G[:,:1]],1).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC if order>1 else cv2.INTER_LINEAR)

seedof=lambda n: 1 if n=='L' else 2
def sleeve_mesh(name,nl=176,nr=96):
    D=np.load("slv/%s.npz"%name); NR,NL=int(D["NR"]),int(D["NL"]); X=D["X"].reshape(NL,NR,3); L=D["long"].reshape(NL,NR,3); flex=float(D["flex"]); X=soft(X,1)
    ln=-L[:,0,2]*1000; ln=ln-ln[0]; rad=np.linalg.norm(L[:,:,:2],axis=2).mean(1)*1000
    f=rot(AX,flex-REST)@f0; c=X.mean(1); au=(c-E)@u0*1000; al=(c-E)@f*1000; du=np.linalg.norm((c-E)-np.outer(np.minimum(au,0)/1000,u0),axis=1); dl=np.linalg.norm((c-E)-np.outer(np.maximum(al,0)/1000,f),axis=1)
    k=1/(1+np.exp((dl-du)*1000/6)); a=au*(1-k)+al*k; a=np.maximum.accumulate(a); a=np.convolve(np.pad(a,3,mode="edge"),np.ones(7)/7,"valid"); a[0]=au[0]; a[-3:]=al[-3:]
    Xu=up(X,nl,nr+1); au_=np.interp(np.linspace(0,NL-1,nl),np.arange(NL),a); W=sleeve(np.repeat(au_,nr+1))
    R1,Rh=rot(AX,flex-REST),rot(AX,(flex-REST)/2); M=np.zeros((len(W),3,3))
    for n in BN: M+=W[:,IX[n],None,None]*(np.eye(3) if n.startswith(("upper","clav")) else Rh if "corrective" in n else R1)
    V=np.linalg.solve(M,(Xu.reshape(-1,3)-E)[:,:,None])[:,:,0]+E; V=V.reshape(nl,nr+1,3); V[:,-1]=V[:,0]; ye=ln[-1]-np.interp(np.linspace(0,NL-1,nl),np.arange(NL),ln); k=sstep(76,32,ye)[:,None]; q=V-W0; sb=-(q@f0)*1000; x,y=q@me.A1,q@me.A2; th=np.degrees(np.arctan2(x,y)); r=np.hypot(x,y)*1000     # the closed cuff lies near the wrist
    ga=np.linspace(-180,180,121); gs=np.linspace(-18,205,60); ar=me.grid(gs,ga); ar=np.minimum(cv2.GaussianBlur(np.concatenate([ar[:,-13:-1],ar,ar[:,1:13]],1).astype(np.float32),(0,0),3)[:,12:-12],80); want=map_coordinates(ar,[(np.clip(sb,-18,205)+18)/223*59,(th+180)/360*120],order=1)+5.2+0.8*np.sin(np.radians(th*3+40*seedof(name))); r2=np.maximum(r*(1-k)+np.clip(r,want-2.2,want)*k,np.where(sb<205,want-2.6,0)); V=W0-sb[...,None]/1000*f0+(np.sin(np.radians(th))*r2)[...,None]*me.A1/1000+(np.cos(np.radians(th))*r2)[...,None]*me.A2/1000
    # what the cloth does, for the texture: valleys and ridges, and where it is pushed together
    N=gnormal(np.concatenate([X,X[:,:1]],1))[:,:-1]; cav=[((soft(X,k)-X)*N).sum(2)*1000 for k in (3,14)]
    e1=np.linalg.norm(np.diff(X,axis=0),axis=2)/np.linalg.norm(np.diff(L,axis=0),axis=2); e1=np.concatenate([e1,e1[-1:]],0); e2=np.linalg.norm(np.roll(X,-1,1)-X,axis=2)/np.linalg.norm(np.roll(L,-1,1)-L,axis=2)
    o=X-c[:,None]; sg=np.sign((N*o).sum()); return dict(V=V,W=W.reshape(nl,nr+1,-1),a=au_,ln=ln,rad=rad,cav=[x*sg for x in cav],pl=np.clip(1-e1,0,0.3),pc=np.clip(1-e2,0,0.3),sg=sg,nl=nl,nr=nr,arow=a)

def quads(nl,nc,flip):
    i,j=np.meshgrid(np.arange(nl-1),np.arange(nc-1),indexing="ij"); a=(i*nc+j).ravel(); b=a+1; c=a+nc; d=c+1
    T=np.concatenate([np.stack([a,c,d],1),np.stack([a,d,b],1)]); return T[:,::-1] if flip else T
def finish(V,W,uv,centre,name,mat):
    """Grid (rows, cols) -> part; faces outwards from the line `centre`."""
    nl,nc=V.shape[:2]; T=quads(nl,nc,False); v=V.reshape(-1,3); n=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]); m=v[T].mean(1)-np.repeat(centre,nc,0)[T].mean(1)
    if (n*m).sum()<0: T=T[:,::-1]
    return dict(name=name,mat=mat,V=v,T3=T,UV=uv.reshape(-1,2)[T],W=W.reshape(-1,W.shape[-1]))

def sleeve_parts(name,x0):
    S=sleeve_mesh(name); V,W,nl,nr=S["V"],S["W"],S["nl"],S["nr"]; ln=np.interp(np.linspace(0,len(S["ln"])-1,nl),np.arange(len(S["ln"])),S["ln"]); S["H"]=ln[-1]
    u=(x0+4+np.linspace(0,1,nr+1)*(SW-8))/A; v=1-(4+ln/ln[-1]*(SH-8))/A; uv=np.stack(np.meshgrid(u,v),-1); cen=V.mean(1); N=gnormal(V)*S["sg"]; o=(N*(V-cen[:,None])).sum(); N*=np.sign(o); S["N"]=N
    parts=[finish(V,W,uv,cen,"sleeve","Sleeve")]
    # the cuff's edge: rounded over and back inside; the shoulder's end: drawn together, nobody sees it from the front
    end=V[-1]; n=N[-1]; d=cen[-1]-cen[-6]; d/=np.linalg.norm(d); rows=[];vs=[]
    for a,b,q in ((0,0,0),(0.7,-0.3,0.5),(0.9,-1.0,1.0),(0.5,-1.8,1.8),(-3,-2.2,4),(-16,-2.6,14),(-34,-3.0,30)): rows.append(end+d*(a/1000)+n*(b/1000)); vs.append(v[-1]+q*(SH-8)/ln[-1]/A)
    G=np.array(rows); uvr=np.stack([np.tile(u,(len(rows),1)),np.tile(np.array(vs)[:,None],(1,nr+1))],-1); T=quads(len(rows),nr+1,False); g=G.reshape(-1,3); nn=np.cross(g[T[:,1]]-g[T[:,0]],g[T[:,2]]-g[T[:,0]]); m1=len(T)//2; k=np.r_[0:nr,m1:m1+nr]
    if (nn[k]*np.repeat(n[None,:-1],2,0).reshape(-1,3)).sum()<0: T=T[:,::-1]
    parts.append(dict(name="cuffedge",mat="Sleeve",V=g,T3=T,UV=uvr.reshape(-1,2)[T],W=np.tile(W[-1],(len(rows),1))))
    top=V[0]; ct=cen[0]; du=cen[0]-cen[5]; du/=np.linalg.norm(du); G=np.array([ct+(top-ct)*np.cos(t)+du*0.055*np.sin(t) for t in np.linspace(0,np.pi/2*0.98,7)]); uvr=np.stack([np.tile(u,(7,1)),np.tile((v[0]-np.linspace(0,60,7)*(SH-8)/ln[-1]/A)[:,None],(1,nr+1))],-1)
    parts.append(finish(G,np.tile(W[:1],(7,1,1)),uvr,np.array([ct]*7),"shoulder","Sleeve"))
    # closing tab on the cuff
    ph0,ph1=np.radians(52),np.radians(168); nc_=34; rowsY=np.array([-30.5,-30.5,-29.5,-24,-18,-12,-6.5,-5.5,-5.5]); off=np.array([-0.4,1.2,2.0,2.3,2.4,2.3,2.0,1.2,-0.4]); r=S["rad"][-1]; G=np.zeros((nc_,len(rowsY),3)); GW=np.zeros((nc_,len(rowsY),W.shape[-1]))
    ii=np.arange(nl)
    for q,ph in enumerate(np.linspace(ph0,ph1,nc_)):
        arc=(ph-ph0)*r; sq=1.0 if arc>9 else np.sqrt(max(0.0,1-((9-arc)/9)**2))*0.45+0.55; lift=1.6*np.exp(-(arc/9)**2); cj=ph/(2*np.pi)*nr; j0=int(cj); fr=cj-j0
        for b,(y,of) in enumerate(zip(rowsY,off)):
            yy=ln[-1]-18+(y+18)*sq; ci=np.interp(yy,ln,ii); i0=min(int(ci),nl-2); fi=ci-i0; w4=((1-fi)*(1-fr),(1-fi)*fr,fi*(1-fr),fi*fr); id4=((i0,j0),(i0,j0+1),(i0+1,j0),(i0+1,j0+1)); p=sum(w*V[i,j] for w,(i,j) in zip(w4,id4)); m=sum(w*N[i,j] for w,(i,j) in zip(w4,id4)); G[q,b]=p+m*((of+(lift if of>0 else 0))/1000); GW[q,b]=W[i0,j0]
    tx=x0//2; uvt=np.stack(np.meshgrid((2080+tx+np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(G[:,4],axis=0),axis=1))])*1000*5.1)/A,1-(2772+(rowsY+31+np.array([-1,0,0,0,0,0,0,0,1]))*5.1)/A,indexing="ij"),-1)
    parts.append(finish(G,GW,uvt,np.repeat(cen[-8][None],nc_,0),"tab","Sleeve")); return parts,S

def field(fn,h,w,q=4):
    """A slow function of pixels at a quarter of the size."""
    yy,xx=np.meshgrid(np.arange(0,h,q,dtype=np.float32),np.arange(0,w,q,dtype=np.float32),indexing="ij"); return cv2.resize(fn(yy,xx).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)

def paint_sleeve(S,side,seed):
    rng=np.random.default_rng(seed); w,h=SW,SH; d=(SH-8)/S["H"]; NLs=len(S["ln"]); rows=np.interp((np.arange(h)-4)/d,S["ln"],np.arange(NLs)).astype(np.float32)
    def g(G): m=np.concatenate([G,G[:,:1]],1).astype(np.float32); return cv2.remap(m,np.tile(((np.arange(w)-4)/(w-8)*G.shape[1]).astype(np.float32),(h,1)),np.tile(rows[:,None],(1,w)),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    a=np.interp(rows,np.arange(NLs),S["arow"]).astype(np.float32)[:,None]; rad=np.interp(rows,np.arange(NLs),S["rad"]).astype(np.float32)[:,None]; Y=((np.arange(h)-4)/d).astype(np.float32)[:,None]; yend=S["H"]-Y
    ang=((np.arange(w)-4)/(w-8)*360).astype(np.float32)[None,:]; X=np.radians(ang)*rad                                        # mm round the arm
    big,mid,fine,pin=noise2(h,w,34*d,rng,2),noise2(h,w,9*d,rng,3),noise2(h,w,1.8*d,rng,3),noise2(h,w,0.4*d,rng,2)
    c1,c2,pl,pc=g(S["cav"][0]),g(S["cav"][1]),np.clip(g(gaussian_filter(S["pl"],1.2)),0,None),np.clip(g(gaussian_filter(S["pc"],1.2)),0,None)
    # small creases across the push
    def rings(y,x): Yq=(y-4)/d; r=np.interp(Yq[:,0],Y[:,0],rad[:,0])[:,None]; t=np.radians((x-4)/(w-8)*360); q=np.stack([np.cos(t)*45,np.sin(t)*45,Yq],-1).reshape(-1,3); n1=noise(q/24+seed).reshape(y.shape); return ridge(np.stack([(Yq/8.5+0.8*n1).ravel(),(q[:,0]/36),(q[:,1]/36+seed)],1)).reshape(y.shape)
    def lanes(y,x): Yq=(y-4)/d; t=np.radians((x-4)/(w-8)*360); q=np.stack([np.cos(t)*45,np.sin(t)*45,Yq],-1).reshape(-1,3); n1=noise(q/20-seed).reshape(y.shape); return ridge(np.stack([(q[:,0]/9),(q[:,1]/9),(Yq/42+0.5*n1).ravel()],1)).reshape(y.shape)
    rl,la=field(rings,h,w),field(lanes,h,w); H=1.05*sstep(0.02,0.16,pl)*(rl-0.35)+0.55*sstep(0.02,0.14,pc)*(la-0.35)+0.12*mid
    base=np.float32([0.043,0.047,0.052]); tone=1+0.10*pin+0.07*fine+0.06*big; col=base*tone[...,None]; rough=0.86+0.03*fine; ao=1-0.45*sstep(0.3,2.6,c2)-0.25*sstep(0.1,0.9,c1); ao=np.clip(ao,0.25,1)
    thr=np.zeros((h,w),np.float32); gro=np.zeros((h,w),np.float32); hole=np.zeros((h,w),np.float32)
    def row(dd,s,m=1.0,**k):
        nonlocal H,thr,gro,hole
        t,hh,ho,gr=thread(dd,s,**k); H=H+hh*m; thr=np.maximum(thr,t*m); gro=np.maximum(gro,gr*m); hole=np.maximum(hole,ho*m)
    cuff=sstep(36.6,35.4,yend); xs=np.where(ang>105,1,1)*(X-np.radians(286)*rad)                                                 # the sleeve's own seam
    H+=(1-cuff)*(0.55*sstep(4.6,3.8,np.abs(xs))-0.25*np.exp(-((np.abs(xs)-5.1)/0.6)**2)); row(np.abs(xs)-2.7,Y,(1-cuff),pitch=2.6,length=1.9,w=0.24)
    H+=0.85*cuff-0.35*np.exp(-((yend-37.0)/0.8)**2); row(yend-34.0,X,1.0,pitch=2.6,length=1.9,w=0.24); row(yend-3.2,X,1.0,pitch=2.6,length=1.9,w=0.24)
    # the patch on the elbow: a second layer, coarse and shiny from use
    px_,py_=np.abs(X-np.radians(90)*rad),np.abs(a-6); hx,hy,rr=47.0,74.0,26.0; qx,qy=np.maximum(px_-(hx-rr),0),np.maximum(py_-(hy-rr),0); sd=np.hypot(qx,qy)-rr+np.minimum(np.maximum(px_-(hx-rr),py_-(hy-rr)),0)
    pat=sstep(0.4,-0.4,sd); H+=0.75*pat-0.25*np.exp(-((sd-0.9)/0.6)**2); sm=np.degrees(np.arctan2(a-6,X-np.radians(90)*rad))*0.95; row(sd+2.6,sm,1.0,pitch=2.6,length=1.9,w=0.24)
    yy,xx=np.meshgrid(np.arange(h,dtype=np.float32),np.arange(w,dtype=np.float32),indexing="ij"); cord=0.5+0.5*np.sin(xx*rad*2*np.pi/(w-8)*2*np.pi/1.5)*np.sin(yy/d*2*np.pi/1.5); H+=0.10*pat*cord; col=col*(1-pat[...,None])+np.float32([0.020,0.021,0.023])*(0.75+0.5*cord[...,None])*tone[...,None]*pat[...,None]
    # hi-vis shoulder with black piping
    ob=a+150+0.0*X; org=sstep(0.5,-0.5,ob); oc=hexl("D9561C")*np.float32([1.0,0.95,0.9]); col=col*(1-org[...,None])+oc*(0.86+0.10*fine[...,None]+0.05*big[...,None])*org[...,None]; pipe=np.exp(-((ob-1.2)/1.5)**4); col=col*(1-pipe[...,None])+np.float32([0.012,0.012,0.013])*pipe[...,None]; H+=0.8*pipe; row(ob-6,X,1.0,pitch=2.6,length=1.9,w=0.24)
    # wear: folds and edges fade, the elbow shines, cuffs are black with dirt
    rid=np.clip(-c1,0,None); fade=np.clip(0.55*sstep(0.12,0.9,rid+0.12*fine)+0.35*sstep(0.5,2.2,np.clip(-c2,0,None))+0.5*np.exp(-((yend-1.0)/2.2)**2)+0.25*pat*sstep(-0.3,1.2,mid),0,1)*(1-org); fc=np.float32([0.125,0.124,0.122]); k=(fade*0.42)[...,None]; col=col*(1-k)+fc*tone[...,None]*k
    dirt=np.clip(0.55*sstep(60,4,yend)*sstep(-1.0,0.9,mid+0.4*big)+0.40*sstep(0.15,1.0,np.clip(c1,0,None))+0.5*gro,0,1); k=(dirt*0.55)[...,None]; col=col*(1-k)+np.float32([0.020,0.017,0.014])*k
    # retro-reflective tape, sewn on, cracked where it folds
    bd=np.abs(a-(122 if side=="L" else 132)); band=sstep(19.5,18.7,bd); hexa=0.5+0.5*np.cos(xx*rad*2*np.pi/(w-8)*2*np.pi/2.2)*np.cos(yy/d*2*np.pi/2.2); crack=sstep(0.9,1.7,mid*0.5+fine*0.7+2.2*pl)+sstep(0.55,0.95,rl*sstep(0.03,0.15,pl)); crack=np.clip(crack,0,1); tc=np.float32([0.30,0.305,0.31])*(0.90+0.10*hexa[...,None])*(1-0.25*sstep(-0.4,1.6,big+0.4*mid)[...,None]); tc=tc*(1-0.75*crack[...,None])+np.float32([0.075,0.073,0.070])*0.75*crack[...,None]
    col=col*(1-band[...,None])+tc*band[...,None]; rough=rough*(1-band)+band*(0.40+0.35*crack+0.05*fine); H=H*(1-0.35*band)+0.45*band; row(bd-17.3,X,1.0,pitch=2.8,length=2.0,w=0.24)
    # dust: brick red and concrete grey, streaked along the arm, most on the outside of the forearm; some old paint, white flecks
    st=noise2(h//6,w,1.0*d,rng,2); st=cv2.resize(st,(w,h),interpolation=cv2.INTER_CUBIC); outside=0.35+0.65*np.exp(-((ang-90)/75)**2); du=np.clip(sstep(0.2,2.0,big+0.55*st+0.35*mid)*outside*0.55+0.35*sstep(0.35,1.2,rid)*sstep(0,1.2,mid),0,0.6); red=sstep(-0.5,0.9,big)[...,None]; dc=np.float32([0.36,0.215,0.150])*red+np.float32([0.36,0.335,0.30])*(1-red); k=(du*0.62)[...,None]; col=col*(1-k)+dc*(0.8+0.12*pin[...,None])*k; rough=rough+0.06*du
    fl=np.zeros((h,w),np.uint8)
    for _ in range(120):
        r=min(rng.gamma(1.1,0.22),0.9)*d; cv2.circle(fl,(int(rng.uniform(0,w)*16),int(rng.uniform(0,h)*16)),int(r*16),int(rng.uniform(90,235)),-1,cv2.LINE_AA,4)
    k=(fl.astype(np.float32)/255*0.75)[...,None]; col=col*(1-k)+np.float32([0.52,0.50,0.46])*k
    t=(thr*(1-0.4*sstep(0.9,1.7,fine)))[...,None]; col=col*(1-t)+np.float32([0.075,0.077,0.080])*(1+0.2*pin[...,None])*t; col*=(1-0.6*hole)[...,None]; rough=rough*(1-thr)+0.8*thr
    if side=="L":                                                                                                               # the firm's label on the upper arm
        im=Image.new("RGB",(46*8,22*8),(16,16,17)); dr=ImageDraw.Draw(im); F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; dr.rectangle((7,7,46*8-8,22*8-8),outline=(214,92,34),width=6)
        for t_,sz,y_ in (("KESTREL",62,24),("ROPE ACCESS",36,104)): f_=ImageFont.truetype(F,sz); q=dr.textlength(t_,font=f_); dr.text(((46*8-q)/2,y_),t_,font=f_,fill=(222,220,212))
        lb=lin(np.asarray(im,np.float32)/255); lx,ly=X-np.radians(62)*rad+23,a+98+11; m=(lx>0)&(lx<46)&(ly>0)&(ly<22); mx=(lx*8).astype(np.float32)*np.ones((h,1),np.float32); my=(ly*8).astype(np.float32)*np.ones((1,w),np.float32); s=cv2.remap(lb,mx,my,cv2.INTER_LINEAR); wv=0.85+0.15*np.sin(yy/d*2*np.pi/0.6); k=(m*(1-0.35*sstep(0.6,1.5,fine)))[...,None]; col=col*(1-k)+s*wv[...,None]*0.85*k; H=H+0.7*m
    n=np.zeros((h,w,3),np.float32); Hs=cv2.GaussianBlur(H.astype(np.float32),(0,0),0.6); mmx=2*np.pi*rad/(w-8); n[...,0]=-cv2.Sobel(Hs,cv2.CV_32F,1,0,ksize=3)/8/mmx; n[...,1]=-cv2.Sobel(Hs,cv2.CV_32F,0,1,ksize=3)/8*d; n[...,2]=1; n/=np.linalg.norm(n,axis=2,keepdims=True)
    return np.clip(col,0.003,0.9),np.clip(rough,0.3,0.97),ao,n

def paint_knit(m,seed,J):
    w,h=MG; rng=np.random.default_rng(seed); nl=m["nl"]; H=m["h"].reshape(nl,-1); hp=cv2.resize(H.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); hs=cv2.GaussianBlur(hp,(0,0),22); val=np.clip(hs-hp,0,None); rid=np.clip(hp-hs,0,None)
    yy,xx=np.meshgrid(np.arange(h,dtype=np.float32),np.arange(w,dtype=np.float32),indexing="ij"); c,n,ao,ro=J.at(yy/5.12*0.9,xx/5.12*0.9); g=(c@np.float32([0.30,0.45,0.25])); g=g/g.mean(); big,mid,fine=noise2(h,w,150,rng,2),noise2(h,w,42,rng,3),noise2(h,w,7,rng,3)
    col=np.float32([0.205,0.205,0.210])*(0.35+0.65*g**0.8)[...,None]*(1+0.06*big[...,None]); k=(np.clip(0.55*sstep(0.1,1.2,val)+0.35*sstep(120,0,yy)*sstep(-0.9,1.0,mid),0,1)*0.55)[...,None]; col=col*(1-k)+np.float32([0.045,0.038,0.031])*k; k=(np.clip(0.4*sstep(0.4,1.6,rid)+0.35*sstep(0.6,2.0,big+0.4*mid),0,1)*0.30)[...,None]; col=col*(1-k)+np.float32([0.36,0.29,0.235])*k
    nn=np.dstack([n[...,1],n[...,0],np.ones((h,w),np.float32)]); nn/=np.linalg.norm(nn,axis=2,keepdims=True); return np.clip(col,0.003,0.9),np.clip(0.90+0.03*fine,0.5,0.98),np.clip(1-0.6*sstep(0.1,1.6,val),0.3,1),nn

if __name__=="__main__":
    t0=time.time(); BC=np.full((A,A,3),40,np.uint8); NM=np.zeros((A,A,3),np.uint8); NM[:]=(128,128,255); OR=np.zeros((A,A,3),np.uint8); OR[:]=(255,215,0); game={}
    def put(x,y,r):
        c,ro,ao,n=r; h,w=ro.shape; BC[y:y+h,x:x+w]=(srgb(c)*255).round().astype(np.uint8); NM[y:y+h,x:x+w]=(n*127.5+127.5).round().clip(0,255).astype(np.uint8); OR[y:y+h,x:x+w]=(np.dstack([ao,ro,np.zeros_like(ro)])*255).round().astype(np.uint8)
    J=Photo("jersey_melange",0.3); B=None
    for i,(side,seed) in enumerate((("L",5),("R",9))):
        parts,S=sleeve_parts(side,i*SW); put(i*SW,0,paint_sleeve(S,side,seed)); gc.collect(); print(side,"sleeve painted",round(time.time()-t0,1),"rest length %.0f mm, folds %.2f..%.2f"%(S["H"],S["cav"][1].min(),S["cav"][1].max()))
        m=me.merino(seed=3+4*i,hide=79 if side=='L' else 59); x=8+i*1032; put(x,2768,paint_knit(m,seed+20,J)); u=m["C"].reshape(-1,3,2); uv=np.stack([(x+3+u[...,0]/0.200*(MG[0]-6))/A,1-(2768+3+u[...,1]/0.156*(MG[1]-6))/A],-1); parts.append(dict(name="knit",mat="Sleeve",V=m["V"],T3=m["T3"],UV=uv,W=m["W"])); game[side]=parts
        # the tab: black webbing with a grey worn edge
        rng=np.random.default_rng(40+i); hh,ww=150,640; L3=Photo("bi_stretch",0.3) if B is None else B; B=L3; yy,xx=np.meshgrid(np.arange(hh,dtype=np.float32),np.arange(ww,dtype=np.float32),indexing="ij"); wv,wn,_,_=L3.at(xx/5.1*0.7,yy/5.1*0.7); e=np.minimum(yy-6,hh-10-yy)/5.1; mid=noise2(hh,ww,40,rng,3); f=np.clip(0.8*sstep(2.6,0.4,e)+0.35*sstep(0.2,1.6,mid),0,1)[...,None]
        c=np.float32([0.018,0.018,0.020])*(0.4+0.6*wv[...,:1]**2)*(1-0.5*f)+np.float32([0.10,0.095,0.088])*0.5*f; n=np.dstack([wn[...,0],wn[...,1],np.ones((hh,ww),np.float32)]); n/=np.linalg.norm(n,axis=2,keepdims=True); put(2080-6+i*SW//2,2772-8,(c,np.full((hh,ww),0.85,np.float32),np.ones((hh,ww),np.float32),n))
    for k,a in (("BC",BC),("N",NM),("ORM",OR)): cv2.imwrite("tex/T_Eli_Sleeves_%s.png"%k,a[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,3])
    pickle.dump(game,open("game_sleeves.pkl","wb"),protocol=4); print({k:{p["name"]:len(p["T3"]) for p in v} for k,v in game.items()},round(time.time()-t0,1))
