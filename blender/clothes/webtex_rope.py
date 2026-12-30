"""python3 webtex_rope.py : webtex_old.py for Dr Ward's caving harness of 4.5: red webbing that has gone brown in the river, the same with the mud of weeks on it for the leg loops and the foot loop,
rope for the cow's tails, alloy and steel full of scratches, all of it dull. -> tex/T_Lena_Webbing, T_Lena_MudWebbing, T_Lena_RopeMetal, T_Lena_Maillon"""
import numpy as np, cv2
src=open("webtex_old.py").read(); exec(src[:src.index("n=2048;")])
n=2048; v,u=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); mm=90/n
src2=src[src.index("def web("):src.index("col=np.zeros((n,n,3)")]; exec(src2)
def sheet(name,mud,seed):
    big,mid,fin=field(n,220,seed),field(n,60,seed+1),field(n,12,seed+2); huge=field(n,500,seed+3)
    col=np.zeros((n,n,3),np.float32); H=np.zeros((n,n),np.float32); ao=np.ones((n,n),np.float32); ro=np.full((n,n),0.90,np.float32); red=np.float32([0.150,0.030,0.024])
    A=u<0.5; x=(u/0.5-0.5)*45; y=v*90; h,g,p=web(x,y,45,True); tr=st(2.0,1.6,np.abs(np.abs(x)-15.0)); c=red*(1-tr[...,None])+np.float32([0.045,0.043,0.042])*tr[...,None]; c=c*(0.55+0.55*h)[...,None]; col[A]=c[A]; H[A]=(0.42*h)[A]; ao[A]=(1-0.45*g)[A]
    B=(u>=0.5)&(u<0.75); x=((u-0.5)/0.25-0.5)*30; y=v*120; h,g,p=web(x,y,30,False); c=np.float32([0.044,0.043,0.044])*(0.55+0.55*h)[...,None]; col[B]=np.broadcast_to(c,col.shape)[B]; H[B]=(0.40*h)[B]; ao[B]=(1-0.45*g)[B]
    C=u>=0.75; a=(u-0.75)/0.25; s1=np.sin((a*8+v*26)*2*np.pi); s2=np.sin((a*8-v*26)*2*np.pi); br=np.maximum(s1,s2)*0.5+0.5; c=np.float32([0.270,0.255,0.215])*(0.5+0.6*br)[...,None]; flick=(np.sin((a*8+v*26)*np.pi)>0.80); c=np.where(flick[...,None],np.float32([0.030,0.060,0.150])*(0.6+0.5*br)[...,None],c); col[C]=c[C]; H[C]=(0.30*br)[C]
    edge=np.maximum(st(0.030,0.008,np.abs(u-0.0)),np.maximum(st(0.030,0.008,np.abs(u-0.5)),st(0.020,0.006,np.abs(u-0.75)))); fz=np.clip(edge*(0.5+0.35*fin)+0.7*st(0.6,1.8,mid*0.6+fin*0.6),0,1)*0.70; pale=np.where((u<0.5)[...,None],np.float32([0.230,0.115,0.095]),np.float32([0.180,0.172,0.158])); col=col*(1-fz[...,None])+pale*fz[...,None]; H+=0.10*fin*fz
    d=np.clip(0.40+0.32*big+0.28*mid,0,1)*0.60*(1.25-ao*0.6); col=col*(1-d[...,None])+np.float32([0.120,0.090,0.062])*d[...,None]                                    # the river's brown in all of it
    if mud:                                                                                              # clay that dried on it and cracked off where it bends
        m=np.clip(0.56+0.26*big+0.20*mid+0.24*fin+0.14*huge,0,1.2); m=st(0.12,1.02,m); k=st(0.045,0.0,np.abs(field(n,22,seed+5))); m=m*(1-0.45*k); clay=np.float32([0.172,0.132,0.092])*(1+0.10*mid+0.10*fin)[...,None]; col=col*(1-0.92*m[...,None])+clay*0.92*m[...,None]; H=H*(1-0.75*m)+m*(0.55+0.10*fin+0.12*mid); ro=np.clip(ro+0.06*m,0,0.98); ao=ao*(1-m)+m*0.97
    save(name,col,np.clip(ro+0.02*fin,0.78,0.98),np.zeros_like(ro),H,ao,mm)
sheet("Lena_Webbing",False,1); sheet("Lena_MudWebbing",True,31)
n=1024; r=np.random.default_rng(14)
for name,seed,base,rust,lines,rough in(("Lena_RopeMetal",5,(0.300,0.302,0.305),0.0,2600,0.50),("Lena_Maillon",45,(0.330,0.325,0.315),0.55,1700,0.46)):
    big,mid,fin=field(n,160,seed),field(n,40,seed+1),field(n,8,seed+2); sc=np.zeros((n,n),np.float32)
    for _ in range(lines): x,y=r.integers(0,n,2); a=r.normal(0,0.7); l=r.uniform(6,70); cv2.line(sc,(int(x),int(y)),(int(x+np.cos(a)*l),int(y+np.sin(a)*l)),float(r.uniform(0.2,1.0)),1,cv2.LINE_AA)
    b_=np.float32(base)*(1+0.08*mid+0.05*fin)[...,None]
    if rust==0: old=np.clip(0.55+0.30*big+0.22*mid,0,1); b_=b_*(1-0.62*old[...,None])+np.float32([0.050,0.052,0.060])*0.62*old[...,None]                                    # what is left of the anodizing
    g=np.clip((0.25+rust)*st(0.3,1.6,mid+0.4*fin)+0.25*st(0.0,1.6,big),0,0.85); stain=np.float32([0.085,0.042,0.022]) if rust else np.float32([0.110,0.086,0.060]); col=b_*(1-g[...,None])+stain*g[...,None]; col=col*(1-0.6*sc[...,None])+np.float32([0.42,0.42,0.41])*0.6*sc[...,None]
    save(name,col,np.clip(rough+0.06*fin+0.30*g+0.04*sc,0.36,0.95),np.clip(0.88-1.0*g,0,1),-0.05*sc-0.02*g*fin,np.ones((n,n),np.float32),60/n)
print("done")
