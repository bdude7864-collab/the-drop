"""A cheap black digital watch over the knit cuff of the left wrist. Its display is a separate small sheet with UVs from 2 to 3 that the material turns
into running digits; everything else shares a 1024 texture."""
import pickle, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import merino as me
from merino import at, A1, A2, f0, W0
from armlib import fore, BN
from glove2 import vnormals, noise
from glove_tex import noise2, sstep, srgb, lin
S0=62.0                                                                                      # mm behind the wrist
ss=np.linspace(S0-22,S0+22,23); th=np.linspace(-180,180,181); R=me.grid(ss,th); r=np.maximum.reduce([np.roll(R[:,:-1],k,1) for k in range(-4,5)]).max(0)*0.5+R[:,:-1].mean(0)*0.5; r=np.convolve(np.concatenate([r[-6:],r,r[:6]]),np.ones(13)/13,"valid"); rad=lambda a: np.interp(np.mod(np.asarray(a,float)+180,360)-180,th[:-1],r,period=360)+3.1
X_=f0; Y_=-A1; Z_=A2; C=W0-f0*S0/1000; z0=float(rad(0.0))                                     # x towards the hand, y towards the little finger, z off the back of the wrist
P=lambda x,y,z: C+(np.multiply.outer(np.asarray(x,float),X_)+np.multiply.outer(np.asarray(y,float),Y_)+np.multiply.outer(np.asarray(z,float)+z0,Z_))/1000
hx,hy=17.4,18.6; parts=[]; K=512/44.0                                                          # face: 44 mm on 512 px, upper left quarter
def outline(ix,ch,n=8):
    """Octagon with rounded corners, mm inside the case's edge."""
    a,b=hx-ix,hy-ix; c=ch; q=[(a,-(b-c)),(a,b-c),(a-c,b),(-(a-c),b),(-a,b-c),(-a,-(b-c)),(-(a-c),-b),(a-c,-b)]; o=[]
    for i in range(8):
        p0,p1,p2=np.array(q[i-1]),np.array(q[i]),np.array(q[(i+1)%8]); u,v=p0-p1,p2-p1; u/=np.linalg.norm(u); v/=np.linalg.norm(v); d=1.1
        for t in np.linspace(0,1,n): o.append((1-t)**2*(p1+u*d)+2*t*(1-t)*p1+t*t*(p1+v*d))
    return np.array(o)
def face_uv(x,y): return np.stack([(np.asarray(x)+22)*K/1024,1-(22-np.asarray(y))*K/1024],-1)
def lathe(layers):
    """layers: (inset, corner, z, uvscale)."""
    O=[outline(i,c) for i,c,_ in layers]; m=len(O[0]); V=np.concatenate([P(o[:,0],o[:,1],np.full(m,z)) for o,(_,_,z) in zip(O,layers)]); T=[];UV=[]
    side=[face_uv(o[:,0]*(1+0.10*max(0,(6.4-z)/6.4)),o[:,1]*(1+0.10*max(0,(6.4-z)/6.4))) for o,(_,_,z) in zip(O,layers)]; uv=np.concatenate(side)
    for l in range(len(layers)-1):
        for i in range(m): j=(i+1)%m; a,b,c,d=l*m+i,l*m+j,(l+1)*m+j,(l+1)*m+i; T+=[(a,b,c),(a,c,d)]
    top=(len(layers)-1)*m; V=np.vstack([V,P(0,0,layers[-1][2])[None]]); uv=np.vstack([uv,face_uv(0,0)[None]]); T+=[(top+i,top+(i+1)%m,len(V)-1) for i in range(m)]; T=np.array(T); return V,T,uv[T]
def out(V,T,c):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); return T if (n*(V[T].mean(1)-c)).sum()>0 else T[:,::-1]
W1=fore(np.array([S0]))[0]
def part(V,T,uv,c,flat=False):
    T2=out(V,T,c); uv=uv if T2 is T else uv[:,::-1]
    if flat: V,T2=V[T2].reshape(-1,3),np.arange(len(T2)*3).reshape(-1,3)
    parts.append(dict(name="watch",mat="Watch",V=V,T3=T2,UV=uv,W=np.tile(W1,(len(V),1))))
V,T,uv=lathe([(0.6,4.6,-2.6),(0.0,4.6,-1.4),(0.0,4.6,3.6),(0.5,4.6,5.2),(1.9,4.4,6.6),(2.5,4.2,6.9),(2.7,4.2,6.9),(2.9,4.1,6.35)]); part(V,T,uv,C+Z_*(z0+1)/1000,True)
g=np.array([(-12.2,-6.6),(12.2,-6.6),(12.2,3.6),(-12.2,3.6)]); q=P(g[:,0],g[:,1],np.full(4,6.42)); parts.append(dict(name="display",mat="Watch",V=q,T3=np.array([(0,1,2),(0,2,3)]),UV=np.array([[(2,0),(3,0),(3,1)],[(2,0),(3,1),(2,1)]],float),W=np.tile(W1,(4,1))))
n_=np.cross(q[1]-q[0],q[2]-q[0]); 
if n_@Z_<0: parts[-1]["T3"]=parts[-1]["T3"][:,::-1]; parts[-1]["UV"]=parts[-1]["UV"][:,::-1]
def box(c,s,uvc):
    v=np.array([(a,b,d) for a in(-1,1) for b in(-1,1) for d in(-1,1)],float)*np.array(s)/2+np.array(c); V=P(v[:,0],v[:,1],v[:,2]); F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; T=np.array([t for f in F for t in((f[0],f[1],f[2]),(f[0],f[2],f[3]))]); uv=np.array([[(uvc[0]+0.004*k,uvc[1]+0.003*(k%2)) for k in range(3)] for _ in T]); part(V,T,uv,P(*c),True)
for y,x in ((7.5,-1),(-7.5,-1),(7.5,1),(0,1)): box((x*(hx+0.45),y,2.4),(1.5,3.4,1.9),(0.60,0.93))
# straps: from the lugs round the arm; the lower ends overlap under a steel buckle
def strap(a0,a1,w0,w1,extra,n=54):
    a=np.linspace(a0,a1,n); rr=rad(a)+0.9; k=np.linspace(0,1,n); lug=np.exp(-(k/0.10)**2); rr=rr+lug*(z0+1.2-rad(a0)*np.cos(np.radians(a0)))*0.55+extra*sstep(0.72,0.9,k); w=w0+(w1-w0)*k; rows=[]
    rib=0.35*(np.cos(k*n*2*np.pi/6)>0.2)*sstep(0.08,0.16,k)*sstep(0.62,0.55,k)
    for x,z in ((-0.5,-0.3),(-0.5,1.3),(-0.44,1.9),(-0.2,2.05),(0.2,2.05),(0.44,1.9),(0.5,1.3),(0.5,-0.3)): t=np.radians(a); q=rr+z+(rib if z>1.9 else 0); rows.append(W0-np.multiply.outer(S0-x*w,f0)/1000+(np.sin(t)*q)[:,None]*A1/1000+(np.cos(t)*q)[:,None]*A2/1000)
    G=np.stack(rows,1); m=G.shape[1]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(G[:,3],axis=0),axis=1))])*1000; vv=np.array([0,1.6,2.6,7,15,19.4,20.4,22])
    uv=np.stack(np.meshgrid((8+L*K)/1024,1-(540+(0 if a1>a0 else 240)+vv*K*0.9)/1024,indexing="ij"),-1); i,j=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing="ij"); a_=(i*m+j).ravel(); T=np.concatenate([np.stack([a_,a_+m,a_+m+1],1),np.stack([a_,a_+m+1,a_+1],1)]); V=G.reshape(-1,3); u=uv.reshape(-1,2)[T]
    cen=W0-f0*S0/1000; nrm=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); 
    if (nrm*(V[T].mean(1)-cen)).sum()<0: T=T[:,::-1]; u=u[:,::-1]
    parts.append(dict(name="strap",mat="Watch",V=V,T3=T,UV=u,W=np.tile(W1,(len(V),1))))
strap(33,196,18.5,16.5,0.0); strap(-33,-172,18.5,17.0,2.3)
# texture
A_=1024; rng=np.random.default_rng(6); big,mid,fine=noise2(A_,A_,160,rng,2),noise2(A_,A_,40,rng,3),noise2(A_,A_,6,rng,3); col=np.float32([0.016,0.016,0.0175])*(1+0.10*fine[...,None]+0.08*mid[...,None]); rough=0.46+0.04*mid+0.05*fine; H=0.010*fine
im=Image.new("L",(512*4,512*4),0); dr=ImageDraw.Draw(im); F=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",int(s)); k=K*4; XY=lambda x,y: ((x+22)*k,(22-y)*k)
dr.rounded_rectangle((*XY(-13.9,5.2),*XY(13.9,-8.2)),radius=1.6*k,outline=150,width=int(0.28*k)); dr.rounded_rectangle((*XY(-14.4,14.2),*XY(14.4,-12.8)),radius=2*k,outline=70,width=int(0.18*k))
def text(t,x,y,s,g): f=F(s*k*1.38); w=dr.textlength(t,font=f); px_,py_=XY(x,y); dr.text((px_-w/2,py_-s*k*0.95),t,font=f,fill=g)
text("ALARM  CHRONOGRAPH",0,7.6,1.35,190); text("LIGHT",-10.6,11.0,1.05,150); text("MODE",10.8,11.0,1.05,150); text("WATER RESIST 50 M",0,-11.4,1.25,170); text("QUARTZ",0,10.6,1.5,205)
pr=np.asarray(im.resize((512,512),Image.LANCZOS),np.float32)/255; face=np.zeros((A_,A_),np.float32); face[:512,:512]=pr; wear=sstep(1.5,0.6,mid[:]*0.8+0.3*fine); ink=(face*(0.55+0.45*wear))[...,None]; col=col*(1-ink)+np.float32([0.33,0.335,0.33])*ink
yy,xx=np.mgrid[0:A_,0:A_].astype(np.float32); fx,fy=xx/K-22,22-yy/K; gl=((np.abs(fx)<13.6)&(fy<4.9)&(fy>-7.9)).astype(np.float32); inface=((xx<512)&(yy<512)); e=np.maximum(np.maximum(np.abs(fx)-hx,np.abs(fy)-hy),(np.abs(fx)+np.abs(fy)-(hx+hy-4.6))/1.414); edge=np.exp(-((e+0.9)/0.9)**2)*inface; rub=np.clip(edge*sstep(-0.4,0.9,fine+0.4*mid)*0.8+0.35*sstep(1.1,1.9,mid+0.5*fine),0,1)[...,None]; col=col*(1-0.6*rub)+np.float32([0.10,0.098,0.093])*0.6*rub; rough=rough+0.18*rub[...,0]
sc=np.zeros((A_,A_),np.uint8)
for _ in range(240): p=rng.uniform(0,A_,2); a=rng.uniform(0,np.pi); l=rng.gamma(2,9); q=p+np.array([np.cos(a),np.sin(a)])*l; cv2.line(sc,(int(p[0]*16),int(p[1]*16)),(int(q[0]*16),int(q[1]*16)),int(rng.uniform(40,170)),1,cv2.LINE_AA,4)
s=(sc.astype(np.float32)/255)[...,None]; col=col*(1-0.5*s)+np.float32([0.13,0.128,0.122])*0.5*s; rough=rough+0.2*s[...,0]; du=(sstep(0.3,1.9,big+0.4*mid)*0.22+0.35*np.exp(-((e+2.7)/0.5)**2)*inface*sstep(-0.2,1,mid))[...,None]; col=col*(1-du)+np.float32([0.27,0.23,0.19])*du; rough+=0.2*du[...,0]
rough=np.where(gl>0,0.10+0.25*s[...,0]+0.35*du[...,0],rough); col=np.where((gl>0)[...,None],col*0.55,col); Hs=cv2.GaussianBlur(H-0.02*s[...,0],(0,0),0.7); n=np.dstack([-cv2.Sobel(Hs,cv2.CV_32F,1,0)/8*K,-cv2.Sobel(Hs,cv2.CV_32F,0,1)/8*K,np.ones((A_,A_),np.float32)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
cv2.imwrite("tex/T_Eli_Watch_BC.png",(srgb(col)*255).round().astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_Eli_Watch_N.png",(n*127.5+127.5).round().clip(0,255).astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_Eli_Watch_ORM.png",(np.dstack([np.ones_like(rough),np.clip(rough,0.05,0.95),np.zeros_like(rough)])*255).round().astype(np.uint8)[...,::-1])
pickle.dump(parts,open("game_watch.pkl","wb"),protocol=4); print([(p["name"],len(p["T3"])) for p in parts],z0)
