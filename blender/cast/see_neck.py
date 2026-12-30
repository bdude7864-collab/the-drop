"""python3 see_neck.py out.jpg <Name> <kind:t,kind:t,...> <garment=pkl> [garment=pkl ...] : neck and collar close up, with the head's own mesh and its real weights (/tmp/lw/<cache>_fw.pkl from
clear_neck.py). One row per side (front, three quarters, side), one column per moment."""
import sys, os, pickle, subprocess, numpy as np
A=sys.argv; out,name,at=A[1:4]; gs=[a.split("=") for a in A[4:]]; cache={"Eli":"eli2"}.get(name,name.lower()); body="/home/claude/work/cast/MH_%s_Body.fbx"%name; P=[]
for i,a in enumerate(at.split(",")):
    p="/tmp/lw/sn%d.pkl"%i; subprocess.run([sys.executable,"/home/claude/work/cloth/clear_neck.py",body,cache,"-","-",a],env=dict(os.environ,ONE=p),check=True,stdout=subprocess.DEVNULL); P.append(pickle.load(open(p,"rb")))
for p in("cloth","hands","cast"): sys.path.insert(0,"/home/claude/work/"+p)
import bpy; os.chdir("/home/claude/work/cloth"); sys.argv=["prevg.py","x",cache]; src=open("prevg.py").read(); a_=src.index("def material"); b_=src.index("z0,z1=9,-9")
import prev; from prev import scene, shoot, add
from PIL import Image
FV,FT,FW,fn=pickle.load(open("/tmp/lw/%s_fw.pkl"%cache,"rb")); Ds=[pickle.load(open(p if p.startswith("/") else "/home/claude/work/cloth/"+p,"rb")) for g,p in gs]
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
cols=[]
for G,T in P:
    s=scene(sun=3.0,sky=0.9); exec(src[a_:b_]); sk=prev.material("skin","",(0.55,0.20,0.12))
    for D in Ds:
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],material(D["name"],D["name"]))
    F=skin(FV,FW,fn,G,T); add(F,FT,None,sk); c=F[np.argsort(FV[:,2])[:len(FV)//3]].mean(0); c=np.array([c[0],c[1],c[2]+0.02]); ims=[]
    for e in((0.05,-1,0.25),(0.85,-0.75,0.20),(-0.85,-0.75,0.20)): e=np.array(e); shoot("/tmp/lw/i.png",c+e/np.linalg.norm(e)*1.6,c,(0,0,1),lens=110,res=(420,420),samples=8,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(np.array(Image.open("/tmp/lw/i.png").convert("RGB")))
    cols.append(np.vstack(ims))
Image.fromarray(np.hstack(cols)).save(out,quality=88)
