"""python3 bracetex.py : tileable texture for a hospital's knee brace: left half grey-black foam under knitted nylon, right half its touch-fastening straps, both five weeks in use."""
import numpy as np, cv2
src=open("/home/claude/work/cloth/webtex.py").read(); exec(src[:src.index("n=2048;")])
n=1024; big,mid,fin=field(n,150,31),field(n,42,32),field(n,7,33); v,u=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); A=u<0.5
x=u*2*150; y=v*300; kn=0.5+0.5*np.sin(x*2*np.pi/1.6)*np.sin(y*2*np.pi/1.6); lint=np.clip(st(1.6,2.9,fin*0.8+mid*0.3),0,1)
col=np.float32([0.030,0.031,0.034])*(0.75+0.45*kn)[...,None]; col=col*(1-0.55*lint[...,None])+np.float32([0.150,0.140,0.125])*0.55*lint[...,None]; H=0.22*kn+0.16*lint
seam=np.exp(-((np.minimum(u*2,1-u*2)*150-6.0)/0.9)**2); H-=0.5*seam*A; stitch=(np.sin(v*300*2*np.pi/4.0)>-0.2)*np.exp(-((np.minimum(u*2,1-u*2)*150-4.0)/0.5)**2); col=np.where((A&(stitch>0.4))[...,None],np.float32([0.110,0.110,0.115]),col)
b=(u-0.5)*2; loops=0.5+0.5*np.sin(b*38*2*np.pi/1.1+1.3*np.sin(v*76*2*np.pi/2.2)); c2=np.float32([0.0135,0.0137,0.0145])*(0.7+0.5*loops)[...,None]; ed=np.minimum(b,1-b)*38; line=np.exp(-((ed-2.6)/0.35)**2)*(np.sin(v*76*2*np.pi/3.2)>-0.1); c2=np.where((line>0.4)[...,None],np.float32([0.260,0.255,0.245]),c2); fz=np.clip(st(1.5,2.8,fin*0.8+mid*0.3)+0.5*st(1.6,0.2,ed),0,1)*0.40; c2=c2*(1-fz[...,None])+np.float32([0.165,0.155,0.140])*fz[...,None]
col=np.where(A[...,None],col,c2); H=np.where(A,H,0.20*loops+0.10*fz); ro=np.where(A,0.93,0.90)+0.02*fin; ao=np.where(A,0.72+0.28*kn,0.70+0.30*loops); d=np.clip(0.18+0.12*big+0.06*mid,0,0.6)[...,None]*0.40; col=col*(1-d)+np.float32([0.120,0.098,0.075])*d
save("Theo_Brace",col,np.clip(ro,0.75,0.98),np.zeros_like(ro),H,ao,150/512)
