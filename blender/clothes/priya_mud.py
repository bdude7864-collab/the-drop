"""python3 priya_mud.py : Dr Shah's white helmet after she has smeared clay over it with both hands so that it does not shine (3.2). Works on the finished pictures of priya_helmet.py, in the space of
the helmet's own model: every stroke is a hand drawn over the shell, four fingers side by side, clay pushed up between them and at the end of the stroke. Writes tex/T_Priya_HelmetMud_{BC,N,ORM}.png."""
import sys, os, pickle, numpy as np, cv2
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth")
from dress import cloud, sstep
S=2048; D=pickle.load(open("/home/claude/work/gear/out_Helmet.pkl","rb")); tx={k:cv2.imread("tex/T_Priya_Helmet_%s.png"%k)[...,::-1].astype(np.float32)/255 for k in("BC","N","ORM")}
lin=lambda c: np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4).astype(np.float32); srgb=lambda c: np.where(c<=0.0031308,c*12.92,1.055*np.maximum(c,1e-6)**(1/2.4)-0.055)
AMOUNT=dict(shell=1.0,shut=1.0,strap=0.62,clips=0.70,lamp=0.40,pack=0.62)                                       # the foam inside and the lens stay as they are
P=np.zeros((S,S,3),np.float32); W=np.zeros((S,S),np.float32); on=np.zeros((S,S),bool)
for p in D["parts"]:
    if p["name"] not in AMOUNT: continue
    V=np.asarray(p["V"],np.float32); T=np.asarray(p["T"]); U=np.asarray(p["UV"],np.float32)[T]; X=np.stack([U[...,0]*S,(1-U[...,1])*S],-1); N=np.asarray(p["N"],np.float32) if "N" in p else None
    for t,q in zip(X,V[T]):
        x0,y0=np.floor(t.min(0)).astype(int)-2; x1,y1=np.ceil(t.max(0)).astype(int)+3; x0,y0,x1,y1=max(x0,0),max(y0,0),min(x1,S),min(y1,S)
        if x1<=x0 or y1<=y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1)+0.5,np.arange(y0,y1)+0.5); a,b,c=t; det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(det)<1e-6: continue
        l1=((gx-a[0])*(c[1]-a[1])-(c[0]-a[0])*(gy-a[1]))/det; l2=((b[0]-a[0])*(gy-a[1])-(gx-a[0])*(b[1]-a[1]))/det; l0=1-l1-l2; e=1.6/np.sqrt(abs(det)+1); k=(l0>-e)&(l1>-e)&(l2>-e); w=on[y0:y1,x0:x1]; inside=(l0>=0)&(l1>=0)&(l2>=0); k=k&(inside|~w)
        P[y0:y1,x0:x1][k]=(l0[...,None]*q[0]+l1[...,None]*q[1]+l2[...,None]*q[2])[k]; W[y0:y1,x0:x1][k]=AMOUNT[p["name"]]; w[k]=True
print("painted %.2f of the sheet"%on.mean())
# the shell laid flat: millimetres from the crown along the ground, x to the front, y to her left
C=np.array([4.0,0.0,-12.0]); q=P-C; r3=np.linalg.norm(q,axis=2)+1e-6; an=np.arccos(np.clip(q[...,2]/r3,-1,1)); az=np.arctan2(q[...,1],q[...,0]); F=np.stack([an*132*np.cos(az),an*132*np.sin(az)],-1).astype(np.float32)
big,mid,fine=cloud(P,64,3),cloud(P,17,4),cloud(P,4.2,5); th=np.clip(0.34+0.14*big+0.10*mid,0,0.8)*sstep(282,226,an*132+9*mid)                      # what the palms left first
rng=np.random.default_rng(11); hands=[]
for sg in(1,-1):                                                                                       # both hands from the crown down the sides, then over the brow and the back of the head
    for a0,a1,start,length,bend in((52,60,34,158,0.10),(88,92,26,170,-0.12),(124,120,30,186,0.16),(160,154,40,196,-0.10),(24,30,48,130,0.18),(70,84,96,106,-0.22),(108,102,104,122,0.20),(148,164,112,124,0.14)):
        a=np.radians((a0+rng.uniform(-7,7))*sg); d=np.radians((a1+rng.uniform(-14,14))*sg); hands.append((np.array([np.cos(a),np.sin(a)])*(start+rng.uniform(-8,8)),d,length*rng.uniform(0.88,1.1),bend*sg+rng.uniform(-0.08,0.08),rng.uniform(0,10)))
order=rng.permutation(len(hands))
for i in order:
    c,d,L,bend,ph=hands[i]; v=F-c; ca,sa=np.cos(d),np.sin(d); s=v[...,0]*ca+v[...,1]*sa; t=-v[...,0]*sa+v[...,1]*ca; t=t-bend*(s/L)**2*L*0.5+2.2*np.sin(s/23.0+ph); half=37.0+3.0*np.sin(s/31.0+ph)
    m=sstep(half+3.5,half-3.0,np.abs(t)+1.6*mid)*sstep(-6,8,s+2.5*mid)*sstep(L+6,L-4,s+(0.5+0.5*np.cos(t*2*np.pi/18.5))*-9.0+2.0*mid)                                        # fingertips end at different places
    f=0.5-0.5*np.cos((t/18.5)*2*np.pi+0.5*np.sin(s/40.0+ph)); drag=np.clip(1-s/L*0.35,0.5,1); track=0.125+0.13*sstep(-0.6,1.6,mid+0.5*fine)+0.05*np.sin(t*2*np.pi/2.1+ph)*sstep(0.2,0.9,1-f)                 # what a finger leaves behind it: a film with lines of grit
    new=track*(1-f**3)+(0.62+0.10*mid)*f**3*drag+0.75*np.exp(-((s-L+4)/7.0)**2)*(0.5+0.5*np.cos(t*2*np.pi/18.5))+0.42*np.exp(-((np.abs(t)-half+2)/3.4)**2); th=th*(1-m)+np.maximum(new,0.05)*m
gap=sstep(1.75,2.5,big*0.75+mid*0.55+0.25*fine)*0.9; th=np.clip(th*(1-gap),0,1.6); th*=np.where(W>0,np.clip(0.35+0.65*W,0,1),0)*sstep(292,248,an*132+8*mid)
cover=sstep(0.055,0.155,th+0.022*fine)*on; film=sstep(0.0,0.10,th+0.03*mid)*on*(1-cover); thick=np.clip((th-0.12)/0.75,0,1); print("covered %.2f, film %.2f of the shell"%(cover[W>0.99].mean(),film[W>0.99].mean()))
clay=np.float32([0.142,0.120,0.092])*(1+0.06*fine+0.07*mid+0.05*big)[...,None]*(1-0.48*thick)[...,None]; grit=sstep(1.7,2.4,fine)*0.35; clay=clay*(1-grit[...,None])+np.float32([0.215,0.197,0.166])*grit[...,None]
bc=lin(tx["BC"]); bc=bc*(1-0.80*film[...,None])+clay*0.80*film[...,None]; bc=bc*(1-0.965*cover[...,None])+clay*0.965*cover[...,None]
H=(1.7*np.sqrt(np.clip(th,0,2))*sstep(0.0,0.10,th)+0.10*fine*sstep(0.05,0.3,th)+0.10*mid*thick)*on; H=cv2.GaussianBlur(H.astype(np.float32),(0,0),0.8)
gx=np.linalg.norm(np.gradient(P,axis=1),axis=2); ok=on&(gx>1e-4)&(gx<1.0); d=1/np.median(gx[ok]); print("%.2f px/mm"%d); n=tx["N"]*2-1; keep=(1-0.75*cover)[...,None]; n[...,:2]*=keep; edge=cv2.erode(on.astype(np.uint8),np.ones((5,5),np.uint8))>0; n[...,0]-=np.clip(cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8*d,-1.6,1.6)*edge; n[...,1]-=np.clip(cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8*d,-1.6,1.6)*edge; n[...,2]=np.maximum(n[...,2],0.2); n/=np.linalg.norm(n,axis=2,keepdims=True)
o=tx["ORM"].copy(); wet=thick*sstep(-0.4,1.4,big+0.4*mid); ro=0.94-0.20*thick-0.26*wet+0.02*fine; o[...,1]=o[...,1]*(1-0.8*film)+0.88*0.8*film; o[...,1]=np.clip(o[...,1]*(1-cover)+ro*cover,0.3,0.97); lap=cv2.GaussianBlur(H,(0,0),6)-H; o[...,0]=np.clip(o[...,0]*(1-0.42*np.clip(lap/0.5,0,1)*on),0,1); o[...,2]*=1-cover
os.makedirs("tex",exist_ok=True)
for name,x in(("BC",srgb(np.clip(bc,0,1))),("N",n*0.5+0.5),("ORM",o)): cv2.imwrite("tex/T_Priya_HelmetMud_%s.png"%name,(np.clip(x,0,1)*255).round().astype(np.uint8)[...,::-1])
if len(sys.argv)>1:                                                                                    # a look at it, on the model
    import bpy, prev; from prev import scene, shoot, add; from PIL import Image
    s=scene(sun=3.0,sky=0.9); src=open("prevg.py").read(); exec(src[src.index("def material"):src.index("z0,z1=9,-9")]); m=material("Priya_HelmetMud","Priya_HelmetMud"); lens=prev.material("lens","",(0.7,0.7,0.7))
    for p in D["parts"]: add(np.asarray(p["V"],float)/1000,np.asarray(p["T"]),np.asarray(p["UV"],float)[p["T"]],m)
    ims=[]
    for e in((1,0.35,0.25),(0.35,1,0.45),(-1,0.5,0.5),(0.2,0.1,1)): e=np.array(e,float); shoot("/tmp/hm.png",e/np.linalg.norm(e)*0.78+np.array([0.01,0,0.03]),np.array([0.01,0,0.03]),(0,0,1) if e[2]<0.9 else (1,0,0),lens=62,res=(560,520),samples=14,sun_dir=(0.6,0.5,0.9),sun=s); ims.append(Image.open("/tmp/hm.png").convert("RGB"))
    o_=Image.new("RGB",(560*len(ims),520)); [o_.paste(x,(i*560,0)) for i,x in enumerate(ims)]; o_.save(sys.argv[1],quality=90)
