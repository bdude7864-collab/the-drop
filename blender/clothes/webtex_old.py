"""python3 webtex_old.py : webtex.py for a harness that is forty years old: navy webbing gone grey, its edges furred, clay in the weave, steel with a little rust in its scratches."""
import numpy as np, cv2, sys
sys.path.insert(0,"/home/claude/work/hands")
from glove_tex import srgb
def field(n,cell,seed,oct=3):
    r=np.random.default_rng(seed); o=np.zeros((n,n),np.float32); f=np.fft.fftfreq(n); k2=f[:,None]**2+f[None]**2
    for i in range(oct): w=np.fft.fft2(r.normal(size=(n,n))); s=cell/2.2**i; g=np.real(np.fft.ifft2(w*np.exp(-2*(np.pi*s*0.45)**2*k2))); o+=(g/g.std()).astype(np.float32)*0.6**i
    return o/o.std()
st=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
def save(name,col,ro,me,H,ao,mm):
    dx=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*mm); dy=(np.roll(H,-1,0)-np.roll(H,1,0))/(2*mm); N=np.dstack([-dx,-dy,np.ones_like(H)]); N/=np.linalg.norm(N,axis=2,keepdims=True)
    cv2.imwrite("tex/T_%s_BC.png"%name,(srgb(np.clip(col,0.003,0.9))*255).round().astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_%s_N.png"%name,(N*127.5+127.5).round().astype(np.uint8)[...,::-1]); cv2.imwrite("tex/T_%s_ORM.png"%name,(np.dstack([ao,ro,me]).clip(0,1)*255).round().astype(np.uint8)[...,::-1])
n=2048; big,mid,fin=field(n,220,1),field(n,60,2),field(n,12,3); v,u=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); mm=90/n
def web(x,y,w,tracer):
    """x across in mm from the middle, y along"""
    rib=x/1.5; k=np.floor(rib); q=rib-k-0.5; ph=(y/2.4+0.5*(k%2)+0.18*k)%1.0; h=np.sqrt(np.clip(1-(2*q)**2,0,1))*(0.62+0.38*np.sin(np.pi*ph)); gap=1-np.sqrt(np.clip(1-(2*q)**2,0,1)); return h,gap,np.minimum(ph,1-ph)
col=np.zeros((n,n,3),np.float32); H=np.zeros((n,n),np.float32); ao=np.ones((n,n),np.float32); ro=np.full((n,n),0.88,np.float32)
A=u<0.5; x=(u/0.5-0.5)*45; y=v*90; h,g,p=web(x,y,45,True); tr=st(2.0,1.6,np.abs(np.abs(x)-15.0)); c=np.float32([0.050,0.056,0.078])*(1-tr[...,None])+np.float32([0.300,0.265,0.190])*tr[...,None]; c=c*(0.55+0.55*h)[...,None]; col[A]=c[A]; H[A]=(0.42*h)[A]; ao[A]=(1-0.45*g)[A]
B=(u>=0.5)&(u<0.75); x=((u-0.5)/0.25-0.5)*30; y=v*120; h,g,p=web(x,y,30,False); c=np.float32([0.056,0.061,0.080])*(0.55+0.55*h)[...,None]; col[B]=np.broadcast_to(c,col.shape)[B]; H[B]=(0.40*h)[B]; ao[B]=(1-0.45*g)[B]
C=u>=0.75; a=(u-0.75)/0.25; s1=np.sin((a*8+v*26)*2*np.pi); s2=np.sin((a*8-v*26)*2*np.pi); br=np.maximum(s1,s2)*0.5+0.5; c=np.float32([0.060,0.062,0.070])*(0.5+0.6*br)[...,None]; flick=(np.sin((a*8+v*26)*np.pi)>0.86); c=np.where(flick[...,None],np.float32([0.260,0.225,0.160])*(0.6+0.5*br)[...,None],c); col[C]=c[C]; H[C]=(0.30*br)[C]; ao[C]=(0.6+0.4*br)[C]
edge=np.maximum(st(0.030,0.008,np.abs(u-0.0)),np.maximum(st(0.030,0.008,np.abs(u-0.5)),st(0.020,0.006,np.abs(u-0.75)))); fz=np.clip(edge*(0.5+0.35*fin)+0.8*st(0.5,1.7,mid*0.6+fin*0.6),0,1)*0.80; col=col*(1-fz[...,None])+np.float32([0.190,0.182,0.172])*fz[...,None]; H+=0.10*fin*fz
d=np.clip(0.42+0.32*big+0.28*mid,0,1)*0.62*(1.25-ao*0.6); col=col*(1-d[...,None])+np.float32([0.150,0.112,0.078])*d[...,None]; ro=np.clip(ro+0.03*fin,0.75,0.97); save("Theo_Webbing",col,ro,np.zeros_like(ro),H,ao,mm)
n=1024; big,mid,fin=field(n,160,5),field(n,40,6),field(n,8,7); sc=np.zeros((n,n),np.float32); r=np.random.default_rng(4)
for _ in range(1500): x,y=r.integers(0,n,2); a=r.normal(0,0.5); l=r.uniform(8,60); cv2.line(sc,(int(x),int(y)),(int(x+np.cos(a)*l),int(y+np.sin(a)*l)),float(r.uniform(0.2,0.9)),1,cv2.LINE_AA)
base=np.float32([0.335,0.335,0.330])*(1+0.08*mid+0.05*fin)[...,None]; g=np.clip(0.35*st(0.2,1.6,mid+0.4*fin)+0.25*st(0.0,1.6,big),0,0.8); col=base*(1-g[...,None])+np.float32([0.085,0.042,0.022])*g[...,None]; col=col*(1-0.5*sc[...,None])+0.60*0.5*sc[...,None]; save("Theo_Metal",col,np.clip(0.44+0.06*fin+0.30*g-0.08*sc,0.3,0.95),np.clip(1-1.0*g,0,1),-0.02*sc+0.01*fin,np.ones((n,n),np.float32),0.05)
