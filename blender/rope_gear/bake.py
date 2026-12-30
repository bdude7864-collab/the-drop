"""Charts, exact normals, wear and dirt for the pieces of gear.py. Every texel is put back on the shape's own surface, and asks it how sharp the edge
and how deep the corner is; the paint follows from the answers."""
import sys, os, time, pickle, numpy as np, cv2, xatlas
sys.path.insert(0,"/home/claude/work/hands")
from glove_tex import srgb, bleed, tangents
from uvraster2 import raster
from PIL import Image, ImageDraw, ImageFont
from sdf import *
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC="/home/claude/work/hands"
from glove_tex import lin
def st(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def grad(f,P,h):
    g=np.zeros(P.shape,f32)
    for i in range(3): e=np.zeros(3,f32); e[i]=h; g[:,i]=f(P+e)-f(P-e)
    return g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9)
def scratch(seed,n,S=2048,mm=200.0,long=26,fine=1):
    r=np.random.default_rng(seed); im=np.zeros((S,S),np.uint8); k=S/mm; a0=r.normal(1.2,0.75,n)
    for i in range(n):
        l=r.exponential(long/3.2)+1.0; x,y=r.random(2)*S; a=a0[i]; c=r.normal(0,0.12); q=np.linspace(0,1,7); px=x+np.cos(a+c*q)*l*k*q; py=y+np.sin(a+c*q)*l*k*q; g=int(50+205*r.random()**3.2)
        for ox in(-S,0,S):
            for oy in(-S,0,S):
                if (px+ox).max()>0 and (px+ox).min()<S and (py+oy).max()>0 and (py+oy).min()<S: cv2.polylines(im,[(np.stack([px+ox,py+oy],1)*16).astype(np.int32)],False,g,fine,cv2.LINE_AA,4)
    return im.astype(f32)/255
def pick(im,u,v,wrap=False):
    """The picture's value at pixel (u,v) for a long list of points."""
    n=len(u); w=4096; m=(-n)%w; q=lambda a: np.concatenate([a.astype(f32),np.zeros(m,f32)]).reshape(-1,w); return cv2.remap(im,q(u),q(v),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP if wrap else cv2.BORDER_CONSTANT,borderValue=0).ravel()[:n]
def look(im,P,N,mm=200.0,off=0.0):
    """The scratch sheet laid on from the side the surface faces."""
    S=im.shape[0]; k=S/mm; a=np.abs(N); i=a.argmax(1); u=np.where(i==0,P[:,1],np.where(i==1,P[:,0]+37,P[:,0]+80))+off; v=np.where(i==2,P[:,1]+20,P[:,2])+off*0.7; return pick(im,(u*k)%S,(v*k)%S,True)
def words(K,Y,Z,k=14.0):
    """Everything lasered on the plate's face, as one picture over (y,z)."""
    y0,y1,z0,z1=-100,100,-160,95; im=Image.new("L",(int((y1-y0)*k),int((z1-z0)*k)),0); d=ImageDraw.Draw(im); XY=lambda y,z:((y-y0)*k,(z1-z)*k)
    for t,y,z,s in K["text"]: f=ImageFont.truetype(FB,int(s*k*1.36)); d.text(XY(y,z),t,font=f,fill=255,anchor="mm")
    if K.get("path"):
        q=spline([(-4.5,56),(-4.5,44),(-6.5,28),(-1.5,10),(1.5,-4),(6.5,-20),(5,-34),(1.5,-44)],10,False); d.line([XY(*p) for p in q],fill=255,width=int(1.0*k)); d.polygon([XY(*p) for p in ((-1.6,-43),(4.4,-42.4),(0.8,-48))],fill=255)
        for c in((12.5,28),(-12.5,-22)): d.ellipse((*XY(c[0]-12.6,c[1]+12.6),*XY(c[0]+12.6,c[1]-12.6)),outline=255,width=int(0.45*k))
    a=np.asarray(im,f32)/255; return pick(a,(Y-y0)*k,(z1-Z)*k)
def marker(t,Y,Z,c,s,k=16.0,seed=1):
    """Letters by hand with a felt pen."""
    r=np.random.default_rng(seed); im=Image.new("L",(int(60*k),int(20*k)),0); d=ImageDraw.Draw(im); f=ImageFont.truetype(FB.replace("Bold","Bold"),int(s*k*1.3)); x=4*k
    for ch in t: g=Image.new("L",(int(s*k*2.2),int(s*k*2.2)),0); ImageDraw.Draw(g).text((s*k*1.1,s*k*1.1),ch,font=f,fill=255,anchor="mm"); g=g.rotate(r.normal(0,6),resample=Image.BICUBIC); im.paste(255,(int(x),int(10*k-s*k*1.1+r.normal(0,0.05*s*k))),g); x+=d.textlength(ch,font=f)*1.04
    a=np.asarray(im,f32)/255; w=x/k; return pick(cv2.GaussianBlur(a,(0,0),1.2),(Y-c[0]+w/2+2)*k,(c[1]+10-Z)*k)
CLAY=np.float32([0.215,0.140,0.086]); GRIME=np.float32([0.030,0.024,0.019])
ANO=dict(blue=([0.050,0.098,0.215],0.43),hard=([0.155,0.158,0.168],0.50),hard2=([0.275,0.280,0.290],0.46),alu=([0.560,0.560,0.565],0.36))
def paint(mat,name,K,P,N,e1,e2,c1,c2,ao,T):
    """-> colour, roughness, metal, height (mm)"""
    n_=lambda cell,seed,o=3,s=(1,1,1): noise(P*np.float32(s),cell,seed,o); x,y,z=P.T; big,mid,fin,pin=n_(34,1),n_(9,2),n_(2.4,3),n_(0.7,4,2); H=np.zeros(len(P),f32); one=np.ones(len(P),f32); mix=lambda c,m,b: c*(1-m[:,None])+np.float32(b)*m[:,None]
    r_=L(x,y); rp=st(8.6,6.2,r_)*(z>K["rope"][0])*(z<K["rope"][1]); s1=look(T[0],P,N); s2=look(T[1],P,N,off=61); dirt=np.clip(0.95*st(0.10,0.75,c1+0.12*fin)+0.75*st(0.15,0.85,c2+0.25*mid)*(0.75+0.35*mid)+0.5*st(0.75,0.25,ao),0,1); clay=np.clip(0.80*st(0.70,1.55,big*0.9+0.55*mid+0.45*fin+0.5*c2)+0.60*st(0.2,0.8,c2)*st(-0.4,0.9,mid+0.4*fin),0,1); speck=st(1.05,1.55,fin*0.8+mid*0.5)
    if mat in ANO:
        c0,r0=ANO[mat]; col=np.float32(c0)*(1+0.05*mid+0.05*pin)[:,None]; ro=r0+0.05*fin+0.04*pin; me=one.copy(); H=0.006*pin
        w=np.clip(st(0.16,0.52,e1+0.13*mid+0.10*fin)+0.55*st(0.30,0.9,e2+0.25*mid+0.1*fin),0,1); w=np.maximum(w,rp*(0.72+0.3*n_(3,8,2,(1,1,0.05)))); w=np.clip(np.maximum(w,np.clip(s1*1.5-0.35,0,1)*0.85+np.clip(s2-0.55,0,1)*0.5),0,1); bare=np.float32([0.62,0.62,0.63])*(1+0.05*pin)[:,None]; col=col*(1-w[:,None])+bare*w[:,None]; ro=ro*(1-w)+(0.33+0.07*fin-0.13*rp)*w; H-=0.012*np.clip(s1*1.5-0.35,0,1)
        if name in("frame","front"):
            on=(N[:,0]>0.9)&(np.abs(x-K["textx"])<0.4); t=words(K,y,z)*on*np.clip(1-0.9*st(0.5,1.5,mid+0.5*fin)-0.8*w,0,1); col=mix(col,t*0.85,[0.60,0.61,0.62]); ro=ro*(1-t)+0.62*t; me=me*(1-0.45*t); H-=0.008*t
            if K.get("hold"): m=marker("KRA 07",y,z,(-49,-7.5),4.4,seed=5)*on; col=mix(col,m*0.82*np.clip(1-0.8*st(0.4,1.4,fin+mid*0.5),0,1),[0.55,0.55,0.55]); H-=0.03*m; ro=ro*(1-m)+0.5*m
        k1,k2=0.80,0.50
    elif mat=="steel":
        col=np.float32([0.450,0.440,0.420])*(1+0.07*mid+0.05*pin)[:,None]; ro=0.33+0.06*fin+0.05*mid; me=one.copy(); w=np.clip(st(0.15,0.6,e1+0.1*fin)+0.8*np.clip(s1*1.4-0.3,0,1)+0.8*rp,0,1); col=mix(col,w*0.8,[0.66,0.65,0.63]); ro=ro*(1-w)+0.24*w; H=0.004*pin-0.010*np.clip(s1*1.5-0.4,0,1)
        ru=np.clip(st(0.62,1.25,mid*0.7+fin*0.65+0.8*c1)*(1-w),0,1)*0.75; col=mix(col,ru,[0.115,0.047,0.018]); ro=ro*(1-ru)+0.85*ru; me=me*(1-0.8*ru); H+=0.02*ru; k1,k2=0.72,0.35
    elif mat=="rubber":
        col=np.float32([0.0165,0.0165,0.0175])*(1+0.12*mid+0.10*pin)[:,None]; ro=0.79+0.05*fin; me=np.zeros(len(P),f32); H=0.03*fin+0.014*pin
        if name=="grip":
            th=np.arctan2(y+76,x+10); a=th*13.5; pal=st(-60.0,-66.0,y)*st(-126,-120,z)*st(-17,-23,z); d=np.maximum(np.cos((a+z)*2*np.pi/3.4),0)*np.maximum(np.cos((a-z)*2*np.pi/3.4),0); H+=0.42*np.sqrt(np.maximum(d,0))*pal; e1=np.maximum(e1,0.35*pal*st(0.5,0.9,d)); dirt=np.maximum(dirt,0.55*pal*st(0.25,0.02,d))
        w=np.clip(st(0.10,0.55,e1+0.22*mid+0.1*fin)+0.5*np.clip(s1*1.3-0.4,0,1),0,1); col=mix(col,w*0.75,[0.052,0.050,0.048]); ro=ro*(1-w)+0.60*w; k1,k2=0.62,0.62
    elif mat=="shell":           # a year of rock and rain: orange ABS, dull, scratched white on the crown and the edges, two stickers and a name
        col=np.float32([0.470,0.074,0.0105])*(1+0.05*big+0.04*mid+0.03*pin)[:,None]; ro=0.50+0.05*fin+0.04*mid; me=np.zeros(len(P),f32); H=0.010*fin; top=st(20,110,z); s3=look(T[1],P,N,mm=330.0,off=120); s4=look(T[0],P,N,mm=420.0,off=33)
        w=np.clip(st(0.14,0.55,e1+0.15*mid+0.1*fin)*0.9+0.75*np.clip(s1*1.5-0.4,0,1)*(0.35+0.65*top)+0.6*np.clip(s3*1.5-0.5,0,1)+0.5*np.clip(s4*1.5-0.5,0,1),0,1); col=mix(col,w*0.62,[0.62,0.33,0.20]); ro=ro*(1-w)+0.66*w; H-=0.02*np.clip(s1*1.4-0.4,0,1)
        def sticker(lines,cx,cz,w_,h_,bg,fg,side,sizes):
            k=6.0; im=Image.new("RGB",(int(w_*k),int(h_*k)),tuple(int(255*q) for q in bg)); dr=ImageDraw.Draw(im); yy=(h_-sum(sizes)*1.12)/2
            for l,q in zip(lines,sizes): f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",int(q*k)); dr.text(((w_*k-dr.textlength(l,font=f))/2,yy*k),l,font=f,fill=tuple(int(255*q2) for q2 in fg)); yy+=q*1.12
            a=np.asarray(im,f32)/255; u=((x-cx)*(-side)+w_/2)*k; v=(cz+h_/2-z)*k; on=((u>2)&(u<w_*k-3)&(v>2)&(v<h_*k-3)&(y*side>30)&(N[:,1]*side>0.25)).astype(f32); q=np.stack([pick(cv2.GaussianBlur(a[...,i],(0,0),0.7),u,v) for i in range(3)],1); on=on*(1-st(0.75,1.5,mid*0.7+fin*0.6)*0.9); return on,lin(q)
        for a_ in((["KESTREL ROPE ACCESS"],-20,10.5,70,13,(0.10,0.105,0.115),(0.93,0.90,0.84),1,(5.6,)),(["KESTREL ROPE ACCESS"],-20,10.5,70,13,(0.10,0.105,0.115),(0.93,0.90,0.84),-1,(5.6,)),(["L3"],40,13.0,17,13,(0.86,0.85,0.80),(0.12,0.12,0.13),1,(9.5,)),(["KESTREL"],0,92,58,17,(0.10,0.105,0.115),(0.95,0.60,0.20),1,(12.0,))):
            on,q=sticker(*a_); on=on*0+0*on if False else on; col=col*(1-on[:,None])+q*on[:,None]*(1-0.10*mid[:,None]); ro=ro*(1-on)+0.58*on; H+=0.05*on
        m=marker("E. VARGA",-y,z,(0,58),9.0,seed=9)*(x<-20)*(N[:,0]<-0.2); col=mix(col,m*0.85,[0.014,0.014,0.016]); dust=st(0.35,1.0,N[:,2])*np.clip(0.30+0.25*mid+0.2*big,0,0.6); col=mix(col,dust*0.45,CLAY*1.1); ro=ro+0.18*dust; k1,k2=0.62,0.50
    elif mat=="dark":
        col=np.float32([0.020,0.0205,0.022])*(1+0.10*mid+0.08*pin)[:,None]; ro=0.62+0.05*fin; me=np.zeros(len(P),f32); H=0.012*fin+0.006*pin; w=np.clip(st(0.14,0.55,e1+0.15*mid+0.1*fin)+0.5*np.clip(s1*1.5-0.4,0,1),0,1); col=mix(col,w*0.6,[0.085,0.083,0.080]); ro=ro*(1-w)+0.68*w; k1,k2=0.60,0.55
    elif mat=="foam":
        col=np.float32([0.030,0.030,0.032])*(1+0.15*mid+0.12*fin)[:,None]; ro=0.93+0.0*fin; me=np.zeros(len(P),f32); H=0.10*fin+0.05*pin; k1,k2=0.45,0.30
    elif mat=="lens":            # behind clear plastic: a bright cup with the LED in its middle
        r1=L(y-11.5,z-24.0); r2=L(y+15.5,z-24.0); big1=y>-3; rr=np.where(big1,r1/11.5,r2/7.5); cup=0.5+0.5*np.cos(np.clip(rr,0,1)*9.0); col=np.float32([0.42,0.42,0.42])*(0.55+0.45*cup)[:,None]; led=st(0.24,0.17,rr); col=mix(col,led,[0.62,0.46,0.07]); edge=st(0.90,0.98,rr); col=mix(col,edge,[0.02,0.02,0.02])
        ro=0.16+0.12*np.clip(mid,0,1)+0.25*np.clip(s1*1.5-0.5,0,1)+0.35*led; me=0.92*(1-led)*(1-edge); H=0*one; k1,k2=0.20,0.25
    elif mat=="elastic":
        t=z-(33.0-0.085*x); ang=np.arctan2(y,x)*122; col=np.float32([0.022,0.022,0.024])*(1+0.10*mid)[:,None]; col=mix(col,st(5.2,4.6,np.abs(t)),[0.42,0.068,0.011]); ro=0.88*one; me=np.zeros(len(P),f32); rib=0.5+0.5*np.cos(t*2*np.pi/1.15); H=0.07*rib+0.03*np.cos(ang*2*np.pi/1.3)*rib; col=col*(0.72+0.28*rib)[:,None]; w=np.clip(st(0.3,1.2,mid*0.7+fin*0.5),0,1); col=mix(col,w*0.3,[0.12,0.10,0.09]); k1,k2=0.70,0.60
    elif mat=="plastic":
        col=np.float32([0.400,0.098,0.018])*(1+0.07*mid+0.05*pin)[:,None]; ro=0.47+0.05*fin; me=np.zeros(len(P),f32); H=0.010*fin; w=np.clip(st(0.14,0.55,e1+0.15*mid+0.1*fin)+0.6*np.clip(s1*1.5-0.4,0,1),0,1); col=mix(col,w*0.55,[0.55,0.22,0.10]); ro=ro*(1-w)+0.62*w; k1,k2=0.75,0.40
    else:
        col=np.float32([0.470,0.118,0.016])*(1+0.08*mid+0.04*pin)[:,None]; ro=0.36+0.07*mid; me=np.zeros(len(P),f32); H=0.05*n_(5,9,2,(1,1,2.4))+0.02*fin; ed=st(8.1,9.3,np.abs(z+88)); col=mix(col,ed*0.7,GRIME*1.5); ro=ro+0.3*ed; m=marker("E.V.",y,z,(-18,-88),3.5,seed=3)*(N[:,0]>0.6); col=mix(col,m*0.92,[0.012,0.012,0.014]); k1,k2=0.6,0.45
    dirt=dirt*(1-0.85*rp); clay=np.clip(clay,0,1)*(1-0.9*rp)*(1-0.55*st(0.12,0.5,e1)); g=np.clip(dirt*k1,0,0.93); col=mix(col,g,GRIME*(1.0)); ro=ro*(1-g)+0.84*g; me=me*(1-g); q=np.clip(clay*k2+0.35*speck*k2*st(-0.6,0.7,big),0,0.85); cc=CLAY*(0.86+0.16*pin+0.12*fin)[:,None]; col=col*(1-q[:,None])+cc*q[:,None]; ro=ro*(1-q)+0.93*q; me=me*(1-q); H+=0.055*q*(1+0.5*fin); return np.clip(col,0.002,0.9),np.clip(ro,0.12,0.97),np.clip(me,0,1),H
def mend(p,longest=8):
    """Closes a small hole that the unwrapping left (the flat of a nut, 13 by 2 mm, on the link of the hand ascender): through it one sees the inside of the far wall. The new faces wear the sheet beside the hole's longest side."""
    V,T,U,N=(np.asarray(p[k]) for k in ("V","T","UV","N")); w=np.unique(np.round(V.astype(float)*1e3).astype(np.int64),axis=0,return_inverse=True)[1].ravel(); E={}; W=w[T]
    for j,f in enumerate(T):
        if len(set(W[j]))==3:
            for a in range(3): x,y=int(f[a]),int(f[(a+1)%3]); E.setdefault((min(w[x],w[y]),max(w[x],w[y])),[]).append((x,y,int(f[(a+2)%3])))
    nx={int(w[g[0][1]]):g[0] for g in E.values() if len(g)==1}; n=0                               # round the hole the other way than the faces beside it
    while nx:
        k=next(iter(nx)); loop=[]
        while k in nx: e=nx.pop(k); loop.append(e); k=int(w[e[0]])
        if not 3<=len(loop)<=longest or k!=int(w[loop[0][1]]): continue
        x,y,z=max(loop,key=lambda e: np.linalg.norm(V[e[0]].astype(float)-V[e[1]])); A,B,Z=(V[i].astype(float) for i in (x,y,z)); s=(B-A)/np.linalg.norm(B-A); h=(Z-A)-((Z-A)@s)*s; l=np.linalg.norm(h); ua=U[x].astype(float); us=(U[y]-ua)/np.linalg.norm(B-A); uh=(U[z]-ua-us*((Z-A)@s))/l
        R=np.array([V[e[1]] for e in loop],float); d=R-A; o=d-np.outer(d@s,s); m=np.cross(R-R.mean(0),np.roll(R,-1,0)-R.mean(0)).sum(0); m/=np.linalg.norm(m); i=len(V); V=np.vstack([V,R.astype(V.dtype)]); N=np.vstack([N,np.repeat(m[None],len(R),0).astype(N.dtype)]); U=np.vstack([U,(ua+np.outer(d@s,us)+np.outer(np.linalg.norm(o,axis=1),uh)).astype(U.dtype)]); T=np.vstack([T,[(i,i+q,i+q+1) for q in range(1,len(R)-1)]]).astype(T.dtype); n+=1
    return dict(p,V=V,T=T,UV=U,N=N),n
def run(name,K,P,size):
    t0=time.time(); at=xatlas.Atlas()
    for p in P: at.add_mesh(p["V"].astype(f32)/10,p["T"].astype(np.uint32),p["N"].astype(f32))
    co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=2.0; co.max_cost=3.0; po=xatlas.PackOptions(); po.resolution=size; po.padding=max(3,size//512); po.bilinear=True; po.rotate_charts=True; at.generate(co,po); print(name,"charts",at.chart_count,"use %.2f"%np.mean(at.utilization),at.width,at.height,round(time.time()-t0,1),"s"); assert at.atlas_count==1,at.atlas_count
    parts=[]
    for i,p in enumerate(P): vm,t,uv=at[i]; parts.append(dict(p,V=p["V"][vm],N=p["N"][vm],T=t.astype(np.int64),UV=uv.astype(f32),id=i))
    A=np.concatenate([np.concatenate([p["V"][p["T"]],p["N"][p["T"]],np.full((len(p["T"]),3,1),p["id"],f32)],2) for p in parts]).astype(f32); U=np.concatenate([p["UV"][p["T"]] for p in parts]); 
    V0=A[:,:,:3]; u1,u2=U[:,1]-U[:,0],U[:,2]-U[:,0]; d=np.sqrt(np.abs(u1[:,0]*u2[:,1]-u1[:,1]*u2[:,0]).sum()*size*size/np.linalg.norm(np.cross(V0[:,1]-V0[:,0],V0[:,2]-V0[:,0]),axis=1).sum()); im,mask=raster(U,A,size,size); on=mask>0; ids=np.full(on.shape,-1); ids[on]=np.round(im[on][:,6]).astype(int); print("density %.2f px/mm"%d,"cover %.2f"%on.mean()); T=[scratch(3,1500,long=14),scratch(4,420,long=60)]
    out=[np.zeros((size,size,3),f32),np.zeros((size,size),f32),np.zeros((size,size),f32),np.zeros((size,size),f32),np.ones((size,size),f32),np.zeros((size,size,3),f32)]; fs=[p["f"] for p in parts]; lo=[p["V"].min(0)-22 for p in parts]; hi=[p["V"].max(0)+22 for p in parts]
    for p in parts:
        m=ids==p["id"]; Q=im[m][:,:3].astype(f32); f=p["f"]
        for _ in range(3): dd=f(Q); Q=Q-grad(f,Q,0.12)*np.clip(dd,-0.7,0.7)[:,None]
        N=grad(f,Q,0.09); g0=im[m][:,3:6]; bad=(N*g0).sum(1)<0.1; N[bad]=g0[bad]/np.maximum(np.linalg.norm(g0[bad],axis=1,keepdims=True),1e-6); e=lambda k: np.clip((f(Q-N*k)+k)/k,0,1.4); c=lambda k,F: np.clip((k-F(Q+N*k))/k,0,1.4)
        def every(R,skip=None):
            v=np.full(len(R),1e3,f32)
            for j,q in enumerate(fs):
                i=((R>lo[j])&(R<hi[j])).all(1)
                if i.any(): v[i]=np.minimum(v[i],q(R[i]))
            return v
        ao=np.ones(len(Q),f32)
        for k,w in((1.5,0.18),(4,0.26),(9,0.30),(18,0.32)): ao-=w*np.clip((k-every(Q+N*k))/k,0,1)
        r=paint(p["mat"],p["name"],K,Q,N,e(0.8),e(2.5),c(1.2,every),c(4.0,every),ao,T); out[0][m]=r[0]; out[1][m]=r[1]; out[2][m]=r[2]; out[3][m]=r[3]; out[4][m]=ao; out[5][m]=N; print(" ",p["name"],int(m.sum()),"texels",round(time.time()-t0,1),"s",flush=True)
    col,ro,me,H,ao,geo=out; a=[]
    for p in parts: T_,N_,s_=tangents(p["V"],p["T"],p["UV"][p["T"]]); a.append(np.concatenate([T_,N_,s_[...,None]],2))
    tb,_=raster(U,np.concatenate(a),size,size); T_=tb[...,:3]; N_=tb[...,3:6]; N_=N_/np.maximum(np.linalg.norm(N_,axis=2,keepdims=True),1e-6); T_=T_-N_*(T_*N_).sum(2,keepdims=True); T_/=np.maximum(np.linalg.norm(T_,axis=2,keepdims=True),1e-6); B_=np.cross(N_,T_)*np.sign(tb[...,6:7]); ts=np.stack([(geo*T_).sum(2),-(geo*B_).sum(2),np.maximum((geo*N_).sum(2),0.2)],2)
    Hb=bleed((np.clip(H*0.5+0.5,0,1)*65535).astype(np.uint16)[...,None].repeat(3,2),on)[...,0].astype(f32)/65535*2-1 if False else H; ts[...,0]-=cv2.Sobel(Hb,cv2.CV_32F,1,0,ksize=3)/8*d; ts[...,1]-=cv2.Sobel(Hb,cv2.CV_32F,0,1,ksize=3)/8*d; ts/=np.linalg.norm(ts,axis=2,keepdims=True); os.makedirs("tex",exist_ok=True); nm="Gear_"+name
    cv2.imwrite("tex/T_%s_BC.png"%nm,bleed((srgb(col)*255).round().astype(np.uint8),on)[...,::-1],[16,3]); cv2.imwrite("tex/T_%s_N.png"%nm,bleed((ts*127.5+127.5).round().clip(0,255).astype(np.uint8),on)[...,::-1],[16,3]); cv2.imwrite("tex/T_%s_ORM.png"%nm,bleed((np.dstack([ao.clip(0.15,1),ro,me])*255).round().astype(np.uint8),on)[...,::-1],[16,3])
    pickle.dump(dict(name=name,parts=[mend(dict(V=p["V"],T=p["T"],UV=p["UV"],N=p["N"],name=p["name"]))[0] for p in parts]),open("out_%s.pkl"%name,"wb"),protocol=4); print(name,"tris",sum(len(p["T"]) for p in parts),round(time.time()-t0,1),"s")
