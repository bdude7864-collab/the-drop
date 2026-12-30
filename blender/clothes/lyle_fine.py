"""python3 lyle_fine.py : what Peter Lyle from the council carries on him, laid on the finished anorak: the zip with its slider, the lanyard with his card, and the clipboard that his
left arm holds to his chest (blender/cast/idle.py lyle). Writes out/lyle_things.pkl and tex/T_Lyle_Things_{BC,N,ORM}.png. Run it after dress.py for "anorak".
Lengths in millimetres where a chart is painted, in metres where something is placed."""
import sys, os, pickle, numpy as np, cv2
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth"); sys.argv=["dress.py","x"]
import dress
from dress import *
from charts import Atlas, cross, specks, gridn
from mathutils import Vector
from mathutils.bvhtree import BVHTree
b=Body("/home/claude/work/cast/MH_Lyle_Body.fbx","lyle"); D=pickle.load(open("out/lyle_anorak.pkl","rb")); n=np.cumsum([0]+[len(p["V"]) for p in D["parts"]]); JV=np.vstack([p["V"] for p in D["parts"]]); JT=np.vstack([np.asarray(p["T"])+k for p,k in zip(D["parts"],n)]); JW=np.vstack([p["W"] for p in D["parts"]]); names=list(D["names"]); kd=cKDTree(JV); OUT=BVHTree.FromPolygons([tuple(map(float,v)) for v in JV],[tuple(map(int,t)) for t in JT])
vec=lambda p: Vector(tuple(map(float,p))); X_,Y_,Z_=np.eye(3); cn,nn,_=b.neck(); zs=b.h("upperarm_l")[2]
def w_(P): d,j=kd.query(P,k=6); q=1/(d+0.004)**2; q/=q.sum(1,keepdims=True); return np.einsum("nk,nkb->nb",q,JW[j])
def rigid(name,n_): w=np.zeros((n_,len(names))); w[:,names.index(name)]=1; return w
def ray(p,d): h=OUT.ray_cast(vec(p),vec(d)); return (None,None) if h[0] is None else (np.array(h[0]),np.array(h[1])*(1 if np.dot(h[1],d)<0 else -1))
at=Atlas(2048,(0.10,0.10,0.10)); BLUE=np.float32([0.0120,0.0420,0.1150]); FONT_="/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
def sheet(w,h,k,draw): im=Image.new("RGB",(int(w*k),int(h*k)),(244,243,238)); draw(ImageDraw.Draw(im),lambda s: ImageFont.truetype(FONT_,int(s*k)),k); return np.asarray(im,np.float32)/255
def look(im,k,a,c): return lin(cv2.remap(im,(a*k).astype(np.float32),(c*k).astype(np.float32),cv2.INTER_AREA if k>8 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
# --- the lanyard: from the nape down both sides of his chest to the clip
side=[]; low=np.array([0.0,0.0,zs-0.262])
for sg in(1,-1):
    P=[]
    for a in np.linspace(183,62,12): d=np.array([np.sin(np.radians(a))*sg,-np.cos(np.radians(a)),0]); z=np.interp(a,[62,110,180],[cn[2]-0.022,cn[2]+0.004,cn[2]+0.010]); p,n_=ray(np.array([0,cn[1],z])+d*0.30,-d); P.append((p,n_))
    for t in np.linspace(0,1,24)[1:]: x=sg*(0.074*(1-t)**0.92+0.0065); z=(cn[2]-0.034)*(1-t)+low[2]*t; p,n_=ray((x,-0.6,z),Y_); P.append((p,n_))
    Q=np.array([p for p,_ in P]); N=np.array([n_ for _,n_ in P]); N/=np.linalg.norm(N,axis=1,keepdims=True); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]); e=np.linspace(0,s[-1],58); Q=np.column_stack([np.interp(e,s,Q[:,i]) for i in range(3)]); N=np.column_stack([np.interp(e,s,N[:,i]) for i in range(3)]); k=np.exp(-(np.arange(-4,5)/1.8)**2); k/=k.sum(); f=lambda q: np.column_stack([np.convolve(np.r_[q[:4,i][::-1],q[:,i],q[-4:,i][::-1]],k,"valid") for i in range(3)]); Q,N=f(Q),f(N); N/=np.linalg.norm(N,axis=1,keepdims=True); T_=np.gradient(Q,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); S_=np.cross(N,T_); side.append((Q+N*0.0030,N,S_,e*1000))
L=max(s_[3][-1] for s_ in side)
def ribbon(a,c):
    f,m,p=specks(a,c,3.0); wv=np.sin(a*2*np.pi/1.4)*np.sin(c*2*np.pi/1.1); im=RIB[int(0)]; q=look(im,6,(a-20)%118,c); on=((a-20)%118<92)&(a>150); col=BLUE*(0.90+0.16*wv+0.06*p)[...,None]; w=np.clip((q.mean(2)-0.02)*1.2,0,1)*on; col=col*(1-w[...,None]*0.85)+np.float32([0.42,0.43,0.44])*w[...,None]*0.85; e=np.minimum(c,15-c); fade=0.18*sstep(0,1.5,m)[...,None]; return col*(1-fade)+0.05*fade,0.06*wv+0.25*sstep(0,1.4,e),np.full(a.shape,0.72),np.ones(a.shape)
im=Image.new("RGB",(118*6,15*6),(0,0,0)); d=ImageDraw.Draw(im); d.text((2*6,7.5*6),"GRAYBRIDGE CITY COUNCIL",font=ImageFont.truetype(FONT_,int(6.4*6)),fill=(255,255,255),anchor="lm"); RIB=[np.asarray(im,np.float32)/255]
RB=at.chart(L+2,15,2.6,ribbon)
for Q,N,S_,s in side:
    u=np.array([-7.5,-6.9,0,6.9,7.5])/1000; h=np.array([-0.6,0.0,0.5,0.0,-0.6])/1000; R=Q[:,None]+S_[:,None]*u[None,:,None]+N[:,None]*h[None,:,None]; p=at.grid(R,(s+1)[:,None],np.array([0.3,0.9,7.5,14.1,14.7])[None],RB); p["T"]=p["T"][:,::-1] if (cross(p["V"],p["T"])*N[p["T"][:,0]//5]).sum()<0 else p["T"]; p["W"]=w_(p["V"])
# --- the card in its holder
CW,CH_=57.0,91.0
def card(dr,F,k):
    dr.rectangle((0,0,57*k,17*k),fill=(18,58,104)); dr.text((28.5*k,6*k),"GRAYBRIDGE",font=F(5.4),fill=(255,255,255),anchor="mm"); dr.text((28.5*k,12.2*k),"CITY COUNCIL",font=F(3.8),fill=(214,226,240),anchor="mm"); dr.rectangle((17*k,21*k,40*k,49*k),fill=(176,190,200)); dr.ellipse((22.5*k,25*k,34.5*k,40*k),fill=(196,150,126)); dr.pieslice((18.5*k,40*k,38.5*k,60*k),180,360,fill=(62,64,78)); dr.rectangle((17*k,49*k,40*k,51*k),fill=(244,243,238)); dr.rectangle((22*k,24.5*k,35*k,27.4*k),fill=(176,190,200))
    dr.text((28.5*k,57*k),"Peter Lyle",font=F(6.2),fill=(24,26,32),anchor="mm"); dr.text((28.5*k,64.5*k),"Emergency Planning",font=F(3.7),fill=(60,62,70),anchor="mm"); dr.text((28.5*k,70*k),"& Land Charges",font=F(3.7),fill=(60,62,70),anchor="mm"); [dr.rectangle(((10+i*1.15)*k,76*k,(10+i*1.15+0.35+0.45*((i*7)%3)/2)*k,84*k),fill=(20,20,24)) for i in range(32)]
CI=sheet(CW,CH_,14,card)
def card_paint(a,c): f,m,p=specks(a,c,8.0); x,y=a-2,c-2; q=look(CI,14,np.clip(x,0,CW-0.2),np.clip(y,0,CH_-0.2)); e=np.minimum.reduce([x,CW-x,y,CH_-y]); clear=sstep(1.4,0.4,e); scr=sstep(1.9,2.6,p+0.4*f)*0.25; return q*(1-0.30*clear[...,None])*(1-scr[...,None])+0.30*scr[...,None],0.4*sstep(0,1.0,e)+0.02*p,np.full(a.shape,0.34)+0.12*scr+0.05*m,np.ones(a.shape)
CC=at.chart(CW+4,CH_+4,7.0,card_paint); p0,n0=ray((0.0,-0.6,low[2]-0.062),Y_); p1,n1=ray((0,-0.6,low[2]-0.018),Y_); up=nrm(p1-p0); up=nrm(up+np.array([0.05,0,0])); nf=nrm(np.cross(X_,up)); nf=nf if nf[1]<0 else -nf; sx=nrm(np.cross(up,nf)); sx=sx if sx[0]>0 else -sx; C0=(p0+p1)/2-up*0.018+nf*0.0062; u,v=np.array([-CW/2,-CW/2+0.6,0,CW/2-0.6,CW/2])/1000,np.array([CH_/2,CH_/2-0.6,0,-CH_/2+0.6,-CH_/2])/1000; hh=np.array([[-1.1,-1.1,-1.1,-1.1,-1.1],[-1.1,0,0.3,0,-1.1],[-1.1,0.3,0.6,0.3,-1.1],[-1.1,0,0.3,0,-1.1],[-1.1,-1.1,-1.1,-1.1,-1.1]])/1000
R=C0+u[None,:,None]*sx+v[:,None,None]*up+hh[...,None]*nf; p=at.grid(R,(u*1000+CW/2+2)[None],(CH_/2-v*1000+2)[:,None],CC,None,C0-nf*0.05); p["W"]=np.repeat(w_(C0[None]),25,0)
def metal(a,c): f,m,p=specks(a,c,12.0); return np.float32([0.115,0.115,0.118])*(1+0.15*m+0.1*p)[...,None],0.04*p,np.full(a.shape,0.40)+0.05*f,np.ones(a.shape)
MT=at.chart(40,40,4.0,metal); g=np.linspace(0,2*np.pi,13); top_=C0+up*(CH_/2000-0.004)+nf*0.0012; join=(side[0][0][-1]+side[1][0][-1])/2+nf*0.001
for a_,b_,r in((join+up*0.004,top_,0.0034),): ln=b_-a_; R=np.array([a_+ln*t+(np.cos(g)[:,None]*sx*r*k+np.sin(g)[:,None]*nf*r*0.6*k) for t,k in((0,0.3),(0.05,1),(0.55,1),(0.62,0.6),(0.95,0.6),(1,0.2))]); p=at.grid(R,(g*5+2)[None],np.linspace(2,38,6)[:,None],MT,None,(a_+b_)/2); p["W"]=np.repeat(w_(C0[None]),len(p["V"]),0)
# --- the zip's slider under his chin
z0=zs+0.050; p_,n_=ray((0.030,-0.6,z0),Y_)
# --- the clipboard, in the space of his chest: its back outwards, the papers against him
BW,BH=228.0,318.0; cx=0.004; cols=[]; 
for z in np.linspace(1.045,1.36,12):
    for x in(-0.08,-0.04,0,0.04,0.08): q,_=ray((x+cx,-0.6,z),Y_); cols.append((z,q[1]))
cols=np.array(cols); zt,zl=1.372,1.372-BH/1000; best=None
for s_ in np.linspace(-0.42,0.45,88): c_=(cols[:,1]+s_*(cols[:,0]-1.21)).min(); m_=(cols[:,1]-(c_-s_*(cols[:,0]-1.21))).mean(); best=(m_,s_,c_) if best is None or m_<best[0] else best
_,sl,c0=best; upb=nrm(np.array([0.035,-sl,1.0])); nb=nrm(np.cross(X_,upb)); nb=nb if nb[1]<0 else -nb; xb=nrm(np.cross(upb,nb)); xb=xb if xb[0]>0 else -xb; M_=np.array([cx,c0,1.21])+nb*0.0065; print("board leans",round(sl,3),"middle",M_.round(4),"its face",nb.round(3))
def back(dr,F,k): dr.rectangle((0,0,228*k,318*k),fill=(0,0,0)); 
def board(a,c):
    f,m,p=specks(a,c,21.0); x,y=a-3,c-3; e=np.minimum.reduce([x,BW-x,y,BH-y]); fib=noise(np.stack([a/1.6,c/1.4,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); col=np.float32([0.118,0.066,0.034])*(1+0.16*fib+0.10*m+0.05*f)[...,None]; worn=sstep(7+3*m,1.0,e); col=col*(1-0.6*worn[...,None])+np.float32([0.205,0.145,0.092])*0.6*worn[...,None]; ring=np.exp(-((np.hypot(x-150,y-215)-39)/1.7)**2)*(0.5+0.4*m); col=col*(1-0.35*np.clip(ring,0,1))[...,None]; st=np.maximum(np.abs(x-62)-41,np.abs(y-262)-16); s_=sstep(0.4,-0.4,st); q=look(STK,8,np.clip(x-21,0,81.8),np.clip(y-246,0,31.8)); col=col*(1-s_[...,None])+q*s_[...,None]*(0.93+0.05*m)[...,None]; wet=sstep(0.9,1.9,m+0.5*f)*0.25; return col*(1-wet[...,None]*(1-s_)[...,None]),0.05*fib+0.08*s_,np.full(a.shape,0.58)-0.10*wet+0.05*f,np.ones(a.shape)
def stk(dr,F,k): dr.rectangle((0,0,82*k,32*k),fill=(236,235,228)); dr.rectangle((0,0,82*k,9*k),fill=(18,58,104)); dr.text((4*k,4.6*k),"GRAYBRIDGE CITY COUNCIL",font=F(4.6),fill=(255,255,255),anchor="lm"); dr.text((4*k,16*k),"Property of Land Charges",font=F(4.6),fill=(30,32,38),anchor="lm"); dr.text((4*k,25*k),"P. LYLE  ext. 4417",font=F(5.6),fill=(28,40,96),anchor="lm")
STK=sheet(82,32,8,stk); BD=at.chart(BW+6,BH+6,3.4,board); r_=9.0
def outline(w,h,r,n=6): a=np.linspace(0,np.pi/2,n); q=[]; [q.extend([(cx_+r*np.cos(t+o),cy_+r*np.sin(t+o)) for t in a]) for cx_,cy_,o in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,np.pi/2),(-w/2+r,-h/2+r,np.pi),(w/2-r,-h/2+r,1.5*np.pi))]; q.append(q[0]); return np.array(q)
ol=outline(BW,BH,r_); put=lambda q,h: M_+(q[:,:1]*xb+q[:,1:]*upb)/1000+nb*h; rows=[put(ol*0.02,0.0015),put(ol*0.5,0.0015),put(ol*np.array([1-1.2/BW*2,1-1.2/BH*2]),0.0015),put(ol,0.0006),put(ol,-0.0008),put(ol*0.97,-0.0015)]; sc=[0.02,0.5,0.99,1.0,1.004,0.97]; p=at.grid(np.array(rows),np.array([ol[:,0]*k for k in sc])+BW/2+3,np.array([BH/2-ol[:,1]*k for k in sc])+3,BD,None,M_-nb*0.02); p["W"]=rigid("spine_04",len(p["V"]))
def paper(a,c): f,m,p=specks(a,c,33.0); lines=0.5+0.5*np.sin(c*2*np.pi/0.8); return np.float32([0.56,0.555,0.53])*(0.86+0.12*lines+0.04*m)[...,None],0.10*lines,np.full(a.shape,0.86),np.full(a.shape,0.9)
PP=at.chart(60,20,4.0,paper)
for k,(dx,dy,rot_,t0,t1) in enumerate(((3.0,-7.0,0.012,0.0017,0.0040),(-4.0,-4.0,-0.020,0.0040,0.0062))):      # the sheets look out a little beyond the board's edge
    o2=outline(212,300,1.5,2); c_,s_=np.cos(rot_),np.sin(rot_); o2=o2@np.array([[c_,s_],[-s_,c_]])+[dx*2.2,dy]; e=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(o2,axis=0),axis=1))]); R=np.array([put(o2*0.9,-t0),put(o2,-t0),put(o2,-t1),put(o2*0.9,-t1)]); p=at.grid(R,((e/9)%58+1)[None]*0+np.linspace(1,59,len(o2))[None],np.array([1.0,5.0,15.0,19.0])[:,None],PP,None,M_-nb*(t0+t1)/2); p["W"]=rigid("spine_04",len(p["V"]))
cl=[(-58,0.0),(-58,0.004),(-50,0.0085),(0,0.0095),(50,0.0085),(58,0.004),(58,0.0)]; yy=np.array([146.0,150,166,171]); R=np.array([[M_+(xb*x*(1.0 if y<160 else 0.55)+upb*y)/1000-nb*(0.0055+h*(1 if y<168 else 0.4)) for x,h in cl] for y in yy]); p=at.grid(R,np.linspace(2,38,7)[None],np.array([2.0,8,30,38])[:,None],MT,None,M_+upb*0.158+nb*0.03); p["W"]=rigid("spine_04",len(p["V"])); p2=at.grid(R+nb*0.0012,np.linspace(2,38,7)[None],np.array([2.0,8,30,38])[:,None],MT,None,M_+upb*0.158-nb*0.05); p2["W"]=p["W"]
pickle.dump(dict(M=M_,n=nb,up=upb,x=xb,w=BW,h=BH),open("out/lyle_board.pkl","wb"),protocol=4); used=at.bake("Lyle_Things"); pickle.dump(dict(parts=at.out(),names=names,name="Lyle_Things"),open("out/lyle_things.pkl","wb"),protocol=4); print("things",sum(len(p["T"]) for p in at.parts),"tris; charts to",used,"of 2048")
