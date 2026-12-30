"""python3 hana_things.py : what Hana Lee carries, laid on the finished jacket and jumper: the lanyard with her press card, the slider of the zip, the sign of her station on chest and back,
a paper cup and a microphone, both where her right hand holds them (blender/cast/idle.py hana, hana_sit, hana_mic). Run it after dress.py for "newsjacket" and "jumper".
Writes out/hana_{things,sign,cup,mic,micsign}.pkl, tex/T_Hana_Things_{BC,N,ORM}.png and, by itself so that it can be exchanged when the station gets another name, tex/T_Hana_Sign_{BC,N,ORM}.png,
1024 x 512: the whole of it is the sign on the jacket, its left square alone the sign on the microphone. "python3 hana_things.py sign" paints only that one.
Lengths in millimetres where a chart is painted, in metres where something is placed."""
import sys, os, pickle, numpy as np, cv2
ONLY=sys.argv[1] if len(sys.argv)>1 else ""
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth"); sys.argv=["dress.py","x"]
import dress
from dress import *
from charts import Atlas, cross, specks
from hana import RED, BLACK, PALE
from mathutils import Vector
from mathutils.bvhtree import BVHTree
STATION=("GRAYBRIDGE","9","NEWS")                                                              # her station: the owner has not decided on its name yet
FONT_="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"; FONT_=FONT_ if os.path.exists(FONT_) else "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"; SEMI="/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
def sign():
    """An embroidered patch: a red nine in its own square, the name beside it, a border of close stitches; washed, rubbed and rained on."""
    W,H,k=1024,512,4; im=Image.new("RGB",(W*k,H*k),(232,230,222)); d=ImageDraw.Draw(im); F=lambda s: ImageFont.truetype(FONT_,int(s*k)); d.rectangle((0,0,512*k,512*k),fill=(178,22,24)); d.ellipse((58*k,58*k,454*k,454*k),fill=(232,230,222)); f=F(372); b_=d.textbbox((0,0),STATION[1],font=f); d.text((256*k-(b_[0]+b_[2])/2,256*k-(b_[1]+b_[3])/2),STATION[1],font=f,fill=(178,22,24))
    s=88; w_=lambda t,z: d.textlength(t,font=F(z)); z1=s*(404*k)/w_(STATION[0],s); z2=min(s*(404*k)/w_(STATION[2],s),190); b1=d.textbbox((0,0),STATION[0],font=F(z1)); b2=d.textbbox((0,0),STATION[2],font=F(z2)); d.text((560*k-b1[0],128*k-b1[1]),STATION[0],font=F(z1),fill=(34,34,40)); d.text((560*k-b2[0],(128+30)*k+(b1[3]-b1[1])-b2[1]),STATION[2],font=F(z2),fill=(178,22,24)); y_=(128+30+30)*k+(b1[3]-b1[1])+(b2[3]-b2[1]); d.rectangle((560*k,y_,964*k,y_+14*k),fill=(34,34,40))
    q=lin(cv2.resize(np.asarray(im,np.float32)/255,(W,H),interpolation=cv2.INTER_AREA)); yy,xx=np.meshgrid(np.arange(H)+0.5,np.arange(W)+0.5,indexing="ij"); a,c=xx*0.1,yy*0.1; f_,m,p=specks(a*1.4,c*1.4,41.0); e=np.minimum.reduce([xx,W-xx,yy,H-yy]); dark=q.mean(2)
    sat=0.5+0.5*np.sin((xx+0.35*yy)*2*np.pi/5.2); edge=sstep(22,19,e); ov=0.5+0.5*np.sin(np.where(np.minimum(xx,W-xx)<np.minimum(yy,H-yy),yy,xx)*2*np.pi/5.0); q=q*(1-edge[...,None])+np.float32([0.030,0.030,0.034])*edge[...,None]; q=q*(0.84+0.20*np.where(edge>0.5,ov,sat)+0.05*p)[...,None]
    grime=np.clip(0.16+0.16*m+0.14*f_+0.35*sstep(60,18,e)*(0.6+0.4*m),0,0.55); q=q*(1-grime[...,None])+np.float32([0.080,0.062,0.046])*grime[...,None]*0.9; fray=sstep(1.5,2.3,f_+0.7*p)*0.35; q=q*(1-fray[...,None])+q.mean(2,keepdims=True)*1.15*fray[...,None]
    hgt=0.35*edge*ov+0.18*(1-edge)*sat+0.35*edge+0.10*(dark<0.3); n=np.dstack([-cv2.Sobel(hgt.astype(np.float32),cv2.CV_32F,1,0,ksize=3)/8*6,-cv2.Sobel(hgt.astype(np.float32),cv2.CV_32F,0,1,ksize=3)/8*6,np.ones((H,W),np.float32)]); n/=np.linalg.norm(n,axis=2,keepdims=True); w=lambda t,v: cv2.imwrite("tex/T_Hana_Sign_%s.png"%t,v.round().clip(0,255).astype(np.uint8)[...,::-1])
    w("BC",srgb(np.clip(q,0.003,0.9))*255); w("N",n*127.5+127.5); w("ORM",np.dstack([0.80+0.20*np.where(edge>0.5,ov,sat),np.clip(0.80-0.06*m,0.4,0.95),np.zeros((H,W))])*255); print("sign painted")
sign()
if ONLY=="sign": sys.exit()
b=Body("/home/claude/work/cast/MH_Priya_Body.fbx","hana"); J=pickle.load(open("out/hana_newsjacket.pkl","rb")); K=pickle.load(open("out/hana_jumper.pkl","rb")); names=list(J["names"]); assert names==list(K["names"])
def mesh(parts): n=np.cumsum([0]+[len(p["V"]) for p in parts]); return np.vstack([p["V"] for p in parts]),np.vstack([np.asarray(p["T"])+k for p,k in zip(parts,n)]),np.vstack([p["W"] for p in parts])
vec=lambda p: Vector(tuple(map(float,p))); tree_=lambda V,T: BVHTree.FromPolygons([tuple(map(float,v)) for v in V],[tuple(map(int,t)) for t in T]); X_,Y_,Z_=np.eye(3); cn,nn,_=b.neck(); zs=b.h("upperarm_l")[2]; zb=cn[2]-0.168
JV,JT,JW=mesh(J["parts"][:1]); AV,AT,AW_=mesh(J["parts"]+K["parts"]); UV_,UT,_u=mesh(J["parts"][:1]+K["parts"]); KV,KT,_u=mesh(K["parts"]); SV,ST=np.vstack([UV_,b.FV]),np.vstack([UT,b.FT+len(UV_)]); OUTER,SKIN,JACK,NECK=tree_(AV,AT),tree_(SV,ST),tree_(JV,JT),tree_(np.vstack([KV,b.FV]),np.vstack([KT,b.FT+len(KV)])); kd=cKDTree(AV); kj=cKDTree(JV)      # what lies under the collar does not see it
def w_(P,k=None,W=None): k=kd if k is None else k; W=AW_ if W is None else W; d,j=k.query(P,k=6); q=1/(d+0.004)**2; q/=q.sum(1,keepdims=True); return np.einsum("nk,nkb->nb",q,W[j])
def rigid(name,n_): w=np.zeros((n_,len(names))); w[:,names.index(name)]=1; return w
def ray(p,d,B=OUTER): h=B.ray_cast(vec(p),vec(d)); return (None,None) if h[0] is None else (np.array(h[0]),np.array(h[1])*(1 if np.dot(h[1],d)<0 else -1))
at=Atlas(2048,(0.10,0.10,0.10)); CREAM=np.float32([0.480,0.475,0.455])
def sheet(w,h,k,draw): im=Image.new("RGB",(int(w*k),int(h*k)),(244,243,238)); draw(ImageDraw.Draw(im),lambda s,f=SEMI: ImageFont.truetype(f,int(s*k)),k); return np.asarray(im,np.float32)/255
def look(im,k,a,c): return lin(cv2.remap(im,(a*k).astype(np.float32),(c*k).astype(np.float32),cv2.INTER_AREA if k>8 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
# --- the lanyard: out of the collar, down both sides of the open neck, over the zip to the card
side=[]; low=np.array([0.0,0.0,zs-0.182])
for sg in(1,-1):
    P=[]
    for a_ in np.linspace(172,48,16):                                                         # round her neck, between the skin and the collar
        d=np.array([np.sin(np.radians(a_))*sg,-np.cos(np.radians(a_)),0]); z=np.interp(a_,[48,100,172],[cn[2]-0.014,cn[2]+0.010,cn[2]+0.018]); p,n_=ray(np.array([0,cn[1],z])+d*0.30,-d,NECK)
        if p is not None: P.append((p,n_))
    x0,z0=abs(P[-1][0][0]),P[-1][0][2]
    for z in np.linspace(z0-0.006,low[2],38):
        x=np.interp(z,[low[2],zb-0.02,zb+0.025,z0],[0.0060,0.0085,0.0120,x0]); p,n_=ray((sg*x,-0.6,z),Y_,SKIN)
        if p is not None: P.append((p,n_))
    Q=np.array([p for p,_ in P]); N=np.array([n_ for _,n_ in P]); N/=np.linalg.norm(N,axis=1,keepdims=True); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]); e=np.linspace(0,s[-1],74); Q=np.column_stack([np.interp(e,s,Q[:,i]) for i in range(3)]); N=np.column_stack([np.interp(e,s,N[:,i]) for i in range(3)]); k=np.exp(-(np.arange(-5,6)/2.6)**2); k/=k.sum(); f=lambda q: np.column_stack([np.convolve(np.r_[q[:5,i][::-1],q[:,i],q[-5:,i][::-1]],k,"valid") for i in range(3)])
    for _ in range(3):
        Q=f(Q); N=f(N); N/=np.linalg.norm(N,axis=1,keepdims=True)
        for i in range(len(Q)):                                                               # tight between the places where it lies, never inside anything
            if Q[i][2]>z0-0.002: continue
            p,_n=ray(Q[i]+[0,-0.08,0],Y_,SKIN)
            if p is not None and Q[i][1]>p[1]-0.0016: Q[i][1]=p[1]-0.0016
    Q=f(Q); T_=np.gradient(Q,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); N-=(N*T_).sum(1,keepdims=True)*T_; N/=np.linalg.norm(N,axis=1,keepdims=True); S_=np.cross(N,T_); side.append((Q+N*0.0014,N,S_,e*1000))
L=max(s_[3][-1] for s_ in side)
im=Image.new("RGB",(104*6,13*6),(0,0,0)); d=ImageDraw.Draw(im); d.text((3*6,6.5*6)," ".join(STATION),font=ImageFont.truetype(FONT_,int(6.6*6)),fill=(255,255,255),anchor="lm"); RIB=np.asarray(im,np.float32)/255
def ribbon(a,c):
    f,m,p=specks(a,c,3.0); wv=np.sin(a*2*np.pi/1.4)*np.sin(c*2*np.pi/1.1); q=look(RIB,6,(a-8)%104,13-c); w=np.clip((q.mean(2)-0.02)*1.2,0,1); col=CREAM*(0.90+0.16*wv+0.05*p)[...,None]; col=col*(1-w[...,None]*0.9)+RED*w[...,None]*0.9; e=np.minimum(c,13-c); g=np.clip(0.22+0.20*m+0.14*f+0.25*sstep(2.4,0.6,e),0,0.7); col=col*(1-g[...,None])+np.float32([0.085,0.066,0.050])*g[...,None]; return col,0.06*wv+0.25*sstep(0,1.4,e),np.full(a.shape,0.80),np.ones(a.shape)
RB=at.chart(L+2,13,3.4,ribbon); rib_=[]
for Q,N,S_,s in side:
    u=np.array([-6.5,-5.9,0,5.9,6.5])/1000; h=np.array([-0.6,0.0,0.4,0.0,-0.6])/1000; R=Q[:,None]+S_[:,None]*u[None,:,None]+N[:,None]*h[None,:,None]; p=at.grid(R,(s+1)[:,None],np.array([0.3,0.9,6.5,12.1,12.7])[None],RB); p["T"]=p["T"][:,::-1] if (cross(p["V"],p["T"])*N[p["T"][:,0]//5]).sum()<0 else p["T"]; rib_.append(p)
# --- her press card
CW,CH_=57.0,88.0
def card(dr,F,k):
    dr.rectangle((0,0,57*k,20*k),fill=(178,22,24)); dr.text((28.5*k,10.5*k),"PRESS",font=F(13.5,FONT_),fill=(244,243,238),anchor="mm"); dr.rectangle((5*k,25*k,27*k,53*k),fill=(172,182,190)); dr.ellipse((10.4*k,30*k,21.6*k,44.5*k),fill=(214,170,142)); dr.pieslice((9.6*k,28*k,22.4*k,42*k),180,360,fill=(20,18,20)); dr.pieslice((7*k,45*k,25*k,64*k),180,360,fill=(160,24,26)); dr.rectangle((5*k,53*k,27*k,66*k),fill=(244,243,238))
    dr.text((31*k,30*k),"Hana",font=F(7.2,FONT_),fill=(24,26,32),anchor="lm"); dr.text((31*k,38.5*k),"Lee",font=F(7.2,FONT_),fill=(24,26,32),anchor="lm"); dr.text((31*k,46.5*k),"Reporter",font=F(4.6),fill=(70,72,80),anchor="lm"); dr.text((5*k,60*k),STATION[0]+" "+STATION[1],font=F(5.6,FONT_),fill=(24,26,32),anchor="lm"); dr.text((5*k,67*k),STATION[2],font=F(5.0,FONT_),fill=(178,22,24),anchor="lm"); [dr.rectangle(((5+i*1.15)*k,74*k,(5+i*1.15+0.35+0.45*((i*7)%3)/2)*k,83*k),fill=(20,20,24)) for i in range(40)]
CI=sheet(CW,CH_,14,card)
def card_paint(a,c): f,m,p=specks(a,c,8.0); x,y=a-2,c-2; q=look(CI,14,np.clip(x,0,CW-0.2),np.clip(y,0,CH_-0.2)); e=np.minimum.reduce([x,CW-x,y,CH_-y]); clear=sstep(1.4,0.4,e); scr=sstep(1.8,2.5,p+0.4*f)*0.28; drop=sstep(1.25,1.6,f+0.25*p)*0.12; return q*(1-0.30*clear[...,None])*(1-scr[...,None])*(1-drop[...,None])+0.30*scr[...,None],0.4*sstep(0,1.0,e)+0.02*p+0.5*drop,np.full(a.shape,0.34)+0.14*scr+0.05*m,np.ones(a.shape)
CC=at.chart(CW+4,CH_+4,7.0,card_paint); p0,n0=ray((0.0,-0.6,low[2]-0.066),Y_); p1,n1=ray((0,-0.6,low[2]-0.016),Y_); up=nrm(p1-p0); up=nrm(up+np.array([-0.07,0,0])); nf=nrm(np.cross(X_,up)); nf=nf if nf[1]<0 else -nf; sx=nrm(np.cross(up,nf)); sx=sx if sx[0]>0 else -sx; C0=(p0+p1)/2-up*0.016+nf*0.0066
u,v=np.array([-CW/2,-CW/2+0.6,0,CW/2-0.6,CW/2])/1000,np.array([CH_/2,CH_/2-0.6,0,-CH_/2+0.6,-CH_/2])/1000; hh=np.array([[-1.1,-1.1,-1.1,-1.1,-1.1],[-1.1,0,0.3,0,-1.1],[-1.1,0.3,0.6,0.3,-1.1],[-1.1,0,0.3,0,-1.1],[-1.1,-1.1,-1.1,-1.1,-1.1]])/1000
for _ in range(6):                                                                            # no corner of it in the cloth
    R=C0+u[None,:,None]*sx+v[:,None,None]*up+hh[...,None]*nf; g_=[ray(q+[0,-0.1,0],Y_)[0] for q in R[[0,0,2,4,4,2],[0,4,0,0,4,4]]]; bad=max([float(q[1]-g[1]) for q,g in zip(R[[0,0,2,4,4,2],[0,4,0,0,4,4]],g_) if g is not None]+[-1]); 
    if bad>-0.0012: C0=C0+nf*(bad+0.0014)
RIGID=w_(C0[None]); near=lambda V: (lambda k: k*k*(3-2*k))(np.clip(1-(np.linalg.norm((V-C0)*np.array([1.0,0.4,0.72]),axis=1)-0.036)/0.050,0,1))[:,None]      # the cloth behind the card moves as stiffly as the card does, or it swallows it when she sits
for D_,file in((J,"out/hana_newsjacket.pkl"),(K,"out/hana_jumper.pkl")):
    for q_ in D_["parts"]: k_=near(q_["V"])*(q_["V"][:,1]<0.03)[:,None]; q_["W"]=q_["W"]*(1-k_)+RIGID*k_
    pickle.dump(D_,open(file,"wb"),protocol=4)
_1,_2,AW_=mesh(J["parts"]+K["parts"]); _1,_2,JW=mesh(J["parts"][:1])
p=at.grid(R,(u*1000+CW/2+2)[None],(CH_/2-v*1000+2)[:,None],CC,None,C0-nf*0.05); p["W"]=np.repeat(RIGID,25,0)
for p in rib_: p["W"]=w_(p["V"])
def metal(a,c): f,m,p=specks(a,c,12.0); return np.float32([0.115,0.115,0.118])*(1+0.15*m+0.1*p)[...,None],0.04*p,np.full(a.shape,0.40)+0.05*f,np.ones(a.shape)
MT=at.chart(40,40,4.0,metal); g=np.linspace(0,2*np.pi,13); top_=C0+up*(CH_/2000-0.004)+nf*0.0012; join=(side[0][0][-1]+side[1][0][-1])/2+nf*0.001
def link(a_,b_,r,ref,rows=((0,0.3),(0.05,1),(0.55,1),(0.62,0.6),(0.95,0.6),(1,0.2))): ln=b_-a_; R=np.array([a_+ln*t+(np.cos(g)[:,None]*sx*r*k+np.sin(g)[:,None]*nf*r*0.6*k) for t,k in rows]); p=at.grid(R,(g*5+2)[None],np.linspace(2,38,len(rows))[:,None],MT,None,(a_+b_)/2); p["W"]=np.repeat(w_(np.asarray(ref)[None]),len(p["V"]),0)
link(join+up*0.004,top_,0.0034,C0); zp,zn=ray((0.002,-0.6,zb-0.010),Y_); link(zp+zn*0.0022+Z_*0.006,zp+zn*0.0030-Z_*0.007,0.0042,zp); link(zp+zn*0.0040-Z_*0.005,zp+zn*0.0042-Z_*0.031,0.0030,zp,((0,0.4),(0.06,0.8),(0.30,0.55),(0.45,1.0),(0.95,1.0),(1,0.4)))
n_things=len(at.parts)
# --- cup and microphone in the space of her right hand
import importlib.util
CUP_AT,MIC_AT=(0.084,0.064),(0.078,0.031); hd=b.h("hand_r"); F0=nrm(b.h("middle_01_r")-hd); T0=b.h("index_01_r")-b.h("pinky_01_r"); T0=nrm(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(b.h("index_03_r")-b.h("index_01_r"))>0 else -P0
def turned(c,rows,ch,seg=40,b0=1.0,wide=None):
    """rows: (up mm, radius mm) along T0, the chart's a runs round it."""
    p=np.array(rows,float); g=np.linspace(0,2*np.pi,seg+1); L=b0+np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]); wd=wide or p[:,1].max(); R=np.array([[c+T0*z/1000+r/1000*(np.cos(t)*F0+np.sin(t)*P0) for t in g] for z,r in p]); q=at.grid(R,(g*wd+1)[None],L[:,None],ch); nr=np.gradient(p,axis=0); out_=np.array([[nr[i,0]*(np.cos(t)*F0+np.sin(t)*P0)-nr[i,1]*T0 for t in g] for i in range(len(p))]).reshape(-1,3); q["T"]=q["T"][:,::-1] if (cross(q["V"],q["T"])*out_[q["T"][:,0]]).sum()<0 else q["T"]; q["W"]=rigid("hand_r",len(q["V"])); return L
CPS=[(-54,0.5),(-54,26.5),(-55,27.6),(-53.5,28.4),(-51,28.6),(-20,32.7),(18,37.6),(40,40.4)]; LID=[(38.5,40.6),(39.0,42.2),(41.5,42.6),(43.0,41.6),(44.0,40.2),(51.0,38.6),(52.2,37.6),(51.6,36.0),(47.5,34.6),(47.2,20.0),(47.2,0.5)]; SLV=[(-22,33.4),(-21.5,33.9),(-20,34.1),(16,38.8),(17.4,38.9),(18,38.3)]
def paper(a,c):
    f,m,p=specks(a,c,51.0); col=np.float32([0.560,0.545,0.500])*(1+0.03*f+0.02*p)[...,None]; z=c-28; st=sstep(1.6,1.0,np.abs(z-60.0))+sstep(1.0,0.5,np.abs(z-63.6)); col=col*(1-0.92*np.clip(st,0,1)[...,None])+np.float32([0.030,0.085,0.075])*0.92*np.clip(st,0,1)[...,None]; run=sstep(0.9,1.4,noise(np.stack([a/3.0,c/60.0,np.zeros_like(a)+3],-1).reshape(-1,3)).reshape(a.shape))*sstep(66,30,np.abs(a-70))*0.55; soak=sstep(8,0,z)*0.4*(0.7+0.3*m); q=np.clip(run+soak,0,0.7); return col*(1-q[...,None])+np.float32([0.170,0.095,0.045])*q[...,None],0.05*m+0.03*p,np.full(a.shape,0.62)-0.10*q,np.ones(a.shape)*(0.85+0.15*sstep(0,6,z))
def lid(a,c): f,m,p=specks(a,c,61.0); r=np.hypot((a-128)/3.1,c-31); hole=sstep(3.4,2.6,np.abs(a-66)/1.9)*sstep(2.0,1.2,np.abs(c-23.0)); col=np.float32([0.030,0.030,0.032])*(1+0.08*m)[...,None]; ring=sstep(1.35,1.75,f+0.4*p)*0.3; col=col*(1-hole[...,None])+0.006*hole[...,None]; return col+np.float32([0.05,0.032,0.018])*ring[...,None],-0.6*hole+0.02*p,np.full(a.shape,0.42)+0.06*f,np.ones(a.shape)
def sleeve(a,c):
    f,m,p=specks(a,c,71.0); rib=0.5+0.5*np.sin(a*2*np.pi/3.4); fib=noise(np.stack([a/1.2,c/0.5,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); col=np.float32([0.230,0.140,0.075])*(0.84+0.18*rib+0.07*fib+0.05*m)[...,None]; q=look(SLI,8,np.clip(a-30,0,71.8),np.clip(c-8,0,25.8)); w=np.clip(1-q.mean(2)*1.05,0,1)*((a>30)&(a<102)&(c>8)&(c<34)); wet=sstep(0.6,1.6,m+0.5*f)*0.35; col=col*(1-0.85*w[...,None])+np.float32([0.028,0.022,0.018])*0.85*w[...,None]; return col*(1-wet[...,None]),0.22*rib+0.03*fib,np.full(a.shape,0.88)-0.2*wet,np.ones(a.shape)
SLI=sheet(72,26,8,lambda dr,F,k: (dr.text((36*k,9*k),"CRUMB & KETTLE",font=F(8.0,FONT_),fill=(20,20,20),anchor="mm"),dr.text((36*k,19*k),"corner of Lantern Street",font=F(5.0),fill=(20,20,20),anchor="mm")))
CUPC=hd+F0*CUP_AT[0]+P0*CUP_AT[1]; c_pa=at.chart(2*np.pi*40.4+2,2+27+4+96,3.0,paper); c_li=at.chart(2*np.pi*42.6+2,52,2.6,lid); c_sl=at.chart(2*np.pi*38.9+2,46,3.4,sleeve); turned(CUPC,CPS,c_pa); turned(CUPC,LID,c_li); turned(CUPC,SLV,c_sl); n_cup=len(at.parts)
def black(a,c): f,m,p=specks(a,c,81.0); col=np.float32([0.018,0.018,0.019])*(1+0.12*m)[...,None]; wear_=sstep(1.5,2.3,p+0.5*f)*0.30; rg=sstep(0.6,-0.2,np.abs((c%118)-100)-3)*0; return col*(1-wear_[...,None])+np.float32([0.16,0.16,0.165])*wear_[...,None],0.05*p,np.full(a.shape,0.46)+0.06*f,np.ones(a.shape)
def foam(a,c): f,m,p=specks(a,c,91.0); n1=noise(np.stack([a/0.9,c/0.9,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); n2=noise(np.stack([a/2.3+9,c/2.3,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); por=sstep(0.2,1.0,-n1-0.4*n2); return np.float32([0.030,0.030,0.032])*(1+0.35*n1+0.20*m)[...,None]*(1-0.65*por)[...,None],0.35*n1+0.25*n2-0.4*por,np.full(a.shape,0.95),1-0.45*por
MICC=hd+F0*MIC_AT[0]+P0*MIC_AT[1]; bl=at.chart(2*np.pi*15+2,190,2.6,black); fo=at.chart(2*np.pi*27+2,112,3.6,foam); turned(MICC,[(-84,0.5),(-84,10.4),(-83,11.4),(-80,11.8),(40,13.6),(84,14.0),(87,14.6),(90,14.6)],bl,28); a_=np.linspace(-0.42*np.pi,0.5*np.pi,15); turned(MICC,[(138,14.6),(140,19.0)]+[(166+27*np.sin(t),max(27*np.cos(t),0.4)) for t in a_],fo,36); n_mic=len(at.parts)
hw=27.0; box_=[]                                                                              # the cube with the sign: four faces, bevelled, top and bottom closed
SG=Atlas(1024)
def face(o,sx_,sy_,nz_,part,uv):
    s=np.array([-1,-0.955,0.955,1.0])*hw/1000; h=np.array([[-1.2,-1.2,-1.2,-1.2],[-1.2,0,0,-1.2],[-1.2,0,0,-1.2],[-1.2,-1.2,-1.2,-1.2]])/1000; R=o+s[None,:,None]*sx_+(-s)[:,None,None]*sy_+h[...,None]*nz_; i,j=np.meshgrid(np.arange(3),np.arange(3),indexing="ij"); q=(i*4+j).ravel(); T=np.concatenate([np.stack([q,q+1,q+5],1),np.stack([q,q+5,q+4],1)]); V=R.reshape(-1,3); T=T[:,::-1] if (cross(V,T)*nz_).sum()<0 else T; k=(s*1000/hw+1)/2; U=np.stack(np.meshgrid(uv[0]+(uv[2]-uv[0])*k,1-(uv[1]+(uv[3]-uv[1])*k)),-1).reshape(-1,2); part.append(dict(V=V,T=T,UV=U[T],W=rigid("hand_r",16)))
cc=MICC+T0*0.114; e1,e2=nrm(F0+P0),nrm(F0-P0); [face(cc+n_*hw/1000,nrm(np.cross(T0,n_)),T0,n_,box_,(0.012,0.02,0.488,0.98)) for n_ in(e1,-e1,e2,-e2)]; [face(cc+n_*hw/1000,e1,e2,n_,box_,(0.03,0.04,0.07,0.09)) for n_ in(T0,-T0)]
# --- the sign on chest and back: a patch that lies on the cloth
def patch(centre,w,h,direction,tilt=0.0,off=0.0011,m=9,n=17,thick=0.0011):
    d=np.asarray(direction,float); sx_=nrm(np.cross(Z_,-d))*1.0; ct,st=np.cos(tilt),np.sin(tilt); a_,b_=np.linspace(-0.5,0.5,n)*w,np.linspace(0.5,-0.5,m)*h; R=np.zeros((m,n,3)); N=np.zeros((m,n,3)); 
    for i,y in enumerate(b_):
        for j,x in enumerate(a_): p,q=ray(np.asarray(centre)-d*0.5+sx_*(x*ct-y*st)+Z_*(x*st+y*ct),d,JACK); R[i,j],N[i,j]=(p,q) if p is not None else (np.nan,np.nan)
    assert np.isfinite(R).all(); N/=np.linalg.norm(N,axis=2,keepdims=True)
    for _ in range(3): Q=np.pad(R,((1,1),(1,1),(0,0)),mode="reflect",reflect_type="odd"); S=(Q[:-2,1:-1]+Q[2:,1:-1]+Q[1:-1,:-2]+Q[1:-1,2:])/4; up_=((S-R)*N).sum(2); R=R+N*np.maximum(up_,0)[...,None]*0.8
    mN=np.stack([cv2.blur(N[...,k].astype(np.float32),(3,3)) for k in range(3)],2); mN/=np.linalg.norm(mN,axis=2,keepdims=True); G=R+mN*(off+thick); lowr=np.pad(R+mN*(-0.0006),((1,1),(1,1),(0,0)),mode="edge"); full=lowr.copy(); full[1:-1,1:-1]=G; ua=np.concatenate([[0],(a_/w+0.5),[1]]); va=np.concatenate([[0],(0.5-b_/h),[1]]); M,N_=full.shape[:2]; i,j=np.meshgrid(np.arange(M-1),np.arange(N_-1),indexing="ij"); q=(i*N_+j).ravel(); T=np.concatenate([np.stack([q,q+1,q+N_+1],1),np.stack([q,q+N_+1,q+N_],1)]); V=full.reshape(-1,3); k=np.linalg.norm(cross(V,T),axis=1)>1e-13; T=T[k]
    T=T[:,::-1] if (cross(V,T)@(-d)).sum()<0 else T; U=np.stack(np.meshgrid(ua,1-va),-1).reshape(-1,2); return dict(V=V,T=T,UV=U[T],W=w_(V,kj,JW))
signs=[patch((0.083,0,zs-0.142),0.090,0.045,(0,1,0),0.03),patch((0.0,0,zs-0.205),0.250,0.125,(0,-1,0),0.0)]
used=at.bake("Hana_Things"); P=at.out(); dump=lambda k,parts,nm: (pickle.dump(dict(parts=parts,names=names,name=nm,density=1),open("out/hana_%s.pkl"%k,"wb"),protocol=4),print(k,sum(len(p["T"]) for p in parts),"tris"))
dump("things",P[:n_things],"Hana_Things"); dump("cup",P[n_things:n_cup],"Hana_Cup"); dump("mic",P[n_cup:n_mic],"Hana_Mic"); dump("micsign",box_,"Hana_MicSign"); dump("sign",signs,"Hana_Sign"); print("charts to",used,"of 2048; V of the zip at %.3f, card at"%zb,C0.round(3))
