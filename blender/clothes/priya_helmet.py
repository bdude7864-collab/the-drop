"""python3 priya_helmet.py : Priya's white helmet, the same climbing helmet as Eli's (blender/rope_gear) without his wear, with the sticker of her university. It hangs on the
back of her rucksack, the crown outwards, by its chin strap. Writes out/priya_helmet.pkl and tex/T_Priya_Helmet_{BC,N,ORM}.png. After dress.py for the pack and priya_fine.py."""
import sys, os, pickle, numpy as np, cv2
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth"); sys.argv=["dress.py","x"]
from dress import *
import glove_tex as gt
D=pickle.load(open("/home/claude/work/gear/out_Helmet.pkl","rb")); tx={k:cv2.imread("/home/claude/work/gear/tex/T_Gear_Helmet_%s.png"%k)[...,::-1].astype(np.float32)/255 for k in("BC","N","ORM")}; S=2048; tx={k:cv2.resize(v,(S,S),interpolation=cv2.INTER_AREA) for k,v in tx.items()}
mask=np.zeros((S,S),np.uint8); px=lambda u: np.stack([u[...,0]*S,(1-u[...,1])*S],-1)
for p in D["parts"]:
    if p["name"] in("shell","shut"): cv2.fillPoly(mask,list(np.round(px(p["UV"][p["T"]])*8).astype(np.int32)),255,shift=3)
other=np.zeros((S,S),np.uint8); [cv2.fillPoly(other,list(np.round(px(p["UV"][p["T"]])*8).astype(np.int32)),255,shift=3) for p in D["parts"] if p["name"] not in("shell","shut")]; m=np.where((other>0)&(mask==0),0,cv2.dilate(mask,np.ones((29,29),np.uint8))).astype(np.float32)[...,None]/255; bc=tx["BC"]; lum=bc.mean(2,keepdims=True); med=np.median(lum[mask>0]); v=np.clip(lum/med,0.4,1.7); ins=m[...,0]>0.5; soft=lambda q: cv2.GaussianBlur(np.where(ins,q,0).astype(np.float32),(0,0),14)/np.maximum(cv2.GaussianBlur(ins.astype(np.float32),(0,0),14),1e-3); v=(0.88*soft(v[...,0])+0.12*v[...,0])[...,None]; orange=np.maximum(np.clip((bc[...,:1]-bc[...,2:]-0.10)/0.15,0,1),np.clip((cv2.morphologyEx(lum[...,0],cv2.MORPH_CLOSE,np.ones((21,21),np.uint8))[...,None]-0.065)/0.05,0,1));      # his firm's name goes as well, and so do the scratches
white=np.float32([0.835,0.838,0.825])*(1+0.16*(np.clip(v,0.75,1.08)-1)); bc=bc*(1-m*orange)+white*m*orange; rest=m*(1-orange); bc=bc*(1-0.45*rest)+np.float32([0.80,0.80,0.79])*0.45*rest
# the sticker lies on the back of the crown, left of the middle
sh=next(p for p in D["parts"] if p["name"]=="shell"); V=np.asarray(sh["V"],float); T=np.asarray(sh["T"]); N=np.asarray(sh["N"],float); dirn=nrm(np.array([-0.34,-0.36,0.86])); at0=V[np.argmax(((V*[1,1,1])@dirn)-0.9*np.linalg.norm(np.cross(V-[0,0,0],dirn),axis=1)*0.4)]; near=np.linalg.norm(V-at0,axis=1)<22; n0=nrm(N[near].mean(0)); (n0,N)=(n0,N) if n0@at0>0 else (-n0,-N); up=nrm(np.array([1.0,0,0])-(np.array([1.0,0,0])@n0)*n0); right=np.cross(up,n0); print("sticker at",at0.round(0),"looks",n0.round(2))
P=V[T]; ok=(N[T].mean(1)@n0>0.55)&(np.linalg.norm(P.mean(1)-at0,axis=1)<60); q=(P-at0)[ok]; im=np.full((S,S,2),-999,np.float32); ab=np.stack([q@right,q@up],-1); uv=px(np.asarray(sh["UV"],float)[T][ok])
for t,a in zip(uv,ab):                                                                     # where each point of the sheet lies on the sticker, in millimetres
    x0,y0=np.floor(t.min(0)).astype(int)-1; x1,y1=np.ceil(t.max(0)).astype(int)+2; x0,y0=max(x0,0),max(y0,0); gx,gy=np.meshgrid(np.arange(x0,min(x1,S))+0.5,np.arange(y0,min(y1,S))+0.5); M=np.array([[t[0,0]-t[2,0],t[1,0]-t[2,0]],[t[0,1]-t[2,1],t[1,1]-t[2,1]]]); det=np.linalg.det(M)
    if abs(det)<1e-9: continue
    I=np.linalg.inv(M); l=np.einsum("ij,j...->i...",I,np.stack([gx-t[2,0],gy-t[2,1]])); l3=1-l.sum(0); on=(l[0]>-0.02)&(l[1]>-0.02)&(l3>-0.02); c=l[0][...,None]*a[0]+l[1][...,None]*a[1]+l3[...,None]*a[2]; w=im[y0:min(y1,S),x0:min(x1,S)]; w[on]=c[on]
k=12; SW,SH=74.0,36.0; pic=Image.new("RGB",(int(SW*k),int(SH*k)),(246,246,242)); d=ImageDraw.Draw(pic); F=lambda s: ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",int(s*k)); d.ellipse((4*k,6*k,28*k,30*k),fill=(20,62,74)); 
for i in range(4): d.line([((4.5+x)*k,(12.5+i*4.2+1.5*np.sin(x*0.42+i*0.7))*k) for x in np.linspace(1.2,22,30)],fill=(238,238,230),width=int(1.1*k))
[d.text((32*k,y*k),t,font=F(s),fill=(20,62,74) if s>4 else (70,74,76),anchor="lm") for y,t,s in((9,"UNIVERSITY",5.4),(15.6,"OF LOW BANK",5.4),(23.4,"Earth Sciences",4.6),(29.0,"Keel Street campus",3.0))]
pic=np.asarray(pic,np.float32)/255; a,c=im[...,0]+SW/2,SH/2-im[...,1]; e=np.minimum.reduce([a,SW-a,c,SH-c]); r_=np.clip(e/0.35+0.5,0,1)*(im[...,0]>-900); col=cv2.remap(pic,(a*k).astype(np.float32),(c*k).astype(np.float32),cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE); bc=bc*(1-r_[...,None])+col*r_[...,None]; o=tx["ORM"]; o[...,1]=np.where(ins&(o[...,1]<0.75),0.85*soft(o[...,1])+0.15*o[...,1],o[...,1]); o[...,1]=o[...,1]*(1-0.45*m[...,0])+0.33*0.45*m[...,0]; o[...,1]=o[...,1]*(1-r_)+0.30*r_
for name,x in(("BC",bc),("N",tx["N"]),("ORM",o)): cv2.imwrite("tex/T_Priya_Helmet_%s.png"%name,(np.clip(x,0,1)*255).round().astype(np.uint8)[...,::-1])
# where it hangs
b=Body("/home/claude/work/cast/MH_Priya_Body.fbx","priya"); K=np.load("out/priya_pack.npz",allow_pickle=True)["info"][0]; c_,r_k=K["c"],K["r"]; Dp=pickle.load(open("out/priya_pack.pkl","rb")); PV=np.vstack([p["V"] for p in Dp["parts"]]); names=list(Dp["names"]); lay_=np.radians(-9.0); roll=np.radians(11.0)
crown=np.array([0,np.cos(lay_),np.sin(lay_)]); fr=np.array([0,-np.sin(lay_)*-1*0,1.0]); fr=nrm(np.array([np.sin(roll),0,np.cos(roll)])-(np.array([np.sin(roll),0,np.cos(roll)])@crown)*crown); left=np.cross(crown,fr); R=np.column_stack([fr,left,crown])      # the helmet's own front, left and crown
z0=c_[2]-r_k[2]*0.24; rim=np.array([[x,y,-34.0] for x in np.linspace(-110,120,9) for y in np.linspace(-90,90,7)])/1000@R.T; face=PV[(np.abs(PV[:,0])<0.13)&(np.abs(PV[:,2]-z0)<0.16)]; back=face[:,1].max(); C=np.array([0.0,back+0.0350,z0]); print("hangs at",C.round(3),"the pack's back at",round(float(back),3))
full=sum(len(p["T"]) for p in D["parts"]); out=[]; w=np.zeros(len(names)); w[names.index("spine_04")]=1
for p in D["parts"]: v,t,u=gt.decimate(np.asarray(p["V"],float)/1000,np.asarray(p["T"]),np.asarray(p["UV"])[p["T"]].astype(float),min(1.0,11000/full)); out.append(dict(V=v@R.T+C,T=np.asarray(t),UV=np.asarray(u),W=np.repeat(w[None],len(v),0)))
pickle.dump(dict(parts=out,names=names,name="Priya_Helmet",C=C,R=R),open("out/priya_helmet.pkl","wb"),protocol=4); print("helmet",sum(len(p["T"]) for p in out),"tris")
