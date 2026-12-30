"""python3 see_idle.py out.jpg <body.fbx> officer|crew <cache> garment... : the dressed body in the idle at three moments, two sides."""
import sys, pickle, numpy as np
A=sys.argv; out,body,kind,cache=A[1:5]; gs=A[5:]; sys.path.insert(0,"/home/claude/work/cloth"); sys.path.insert(0,"/home/claude/work/hands"); import os
sys.argv=["idle.py",body,kind,"/tmp/none.fbx"]; import idle
import bpy; os.chdir("/home/claude/work/cloth")
from body import Body
b=Body("/home/claude/work/cast/"+body if not body.startswith("/") else body,cache); sys.argv=["prevg.py","x",cache]; src=open("prevg.py").read(); a_=src.index("def material"); b_=src.index("z0,z1=9,-9")
import prev; from prev import scene, shoot, add
from PIL import Image
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
Ds=[pickle.load(open("out/%s_%s.pkl"%(cache,g),"rb")) for g in gs]; ims=[]
for t in [float(q) for q in os.environ.get("AT","0.4,5.2,10.8").split(",")]:
    R,G,T,mv=idle.solve(t); s=scene(sun=3.0,sky=0.9); exec(src[a_:b_])
    for D in Ds:
        m=prev.material("skin","",(0.45,0.26,0.19)) if D["name"]=="Skin" else material(D["name"],D["name"])
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
    keep=b.hand|(b.fore if cache in("ruiz2","lena") else b.hand); bv=skin(b.V,b.W,b.names,G,T); f=b.T[keep[b.T].all(1)]; sk=prev.material("skin","",(0.45,0.26,0.19)); (None if "gloves" in gs else add(bv,f,None,sk)); g,q=G["head"],T["head"]; gn,qn=G["neck_01"],T["neck_01"]; k=np.clip((b.FV[:,2]-1.50)/0.10,0,1)[:,None]; add((b.FV@g.T+q)*k+(b.FV@gn.T+qn)*(1-k),b.FT,None,sk)
    if os.environ.get("HELMET"):
        hm=[material(n,n) for n in(("Looter_Knit","Looter_Gear","Looter_Gear") if cache=="looter" else ("Moss_Rib","Moss_Hair","Moss_Headset") if cache=="moss" else ("Gear_Helmet","Eli_Webbing","Eli_Metal"))]
        for p in pickle.load(open(os.environ["HELMET"],"rb")): add(p[0]@G["head"].T+T["head"],p[1],p[2],hm[p[3]])
    if os.environ.get("TOOLS"):
        tm=material("Looter_Tools","Looter_Tools")
        for k,P in pickle.load(open(os.environ["TOOLS"],"rb")).items():
            n="hand_l" if k=="Pipe" else "hand_r"
            for p in P: add(p[0]@G[n].T+T[n],p[1],p[2],tm)
    if os.environ.get("BIG"):
        for c,e,d in(((0,-0.05,0.93),(0.28,-1,0.06),4.3),((0,-0.08,1.22),(0.30,-1,0.05),2.0),((0,-0.08,1.22),(-0.9,-0.8,0.10),2.2)): e=np.array(e); c=np.array(c); shoot("/tmp/i.png",c+e/np.linalg.norm(e)*d,c,(0,0,1),lens=62,res=(760,1000),samples=14,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/i.png").convert("RGB"))
        o=Image.new("RGB",(2280,1000)); [o.paste(x,(i*760,0)) for i,x in enumerate(ims)]; o.save(out,quality=88); sys.exit()
    for i,e in enumerate(((0.25,-1,0.10),(1,-0.35,0.12))): e=np.array(e); c=np.array([0,-0.05,0.90]); shoot("/tmp/i.png",c+e/np.linalg.norm(e)*4.4,c,(0,0,1),lens=60,res=(430,800),samples=12,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/i.png").convert("RGB"))
o=Image.new("RGB",(430*len(ims),800)); [o.paste(x,(i*430,0)) for i,x in enumerate(ims)]; o.save(out,quality=88)
