"""python3 see_fear.py out.jpg <Name> <kind> <t,t,...> <garment=pkl ...> : one row per side (front, three quarters), one column per moment."""
import sys, os, pickle, numpy as np
A=sys.argv; out,name,kind,ts=A[1:5]; gs=[a.split("=") for a in A[5:]]; cache={"Eli":"eli2"}.get(name,name.lower()); body="/home/claude/work/cast/MH_%s_Body.fbx"%name
for p in("cloth","hands","cast"): sys.path.insert(0,"/home/claude/work/"+p)
sys.argv=["idle.py",body,kind,"/tmp/none.fbx"]; import idle
import bpy; os.chdir("/home/claude/work/cloth")
from body import Body
b=Body(body,cache); sys.argv=["prevg.py","x",cache]; src=open("prevg.py").read(); a_=src.index("def material"); b_=src.index("z0,z1=9,-9")
import prev; from prev import scene, shoot, add
from PIL import Image
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
Ds=[pickle.load(open(p,"rb")) for g,p in gs]; cols=[]
for t in [float(x) for x in ts.split(",")]:
    R,G,T,mv=idle.solve(t); s=scene(sun=3.0,sky=0.9); exec(src[a_:b_]); sk=prev.material("skin","",(0.45,0.26,0.19))
    for D in Ds:
        m=sk if D["name"]=="Skin" else material(D["name"],D["name"])
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
    if "gloves" not in dict(gs): add(skin(b.V,b.W,b.names,G,T),b.T[b.hand[b.T].all(1)],None,sk)
    g,q=G["head"],T["head"]; gn,qn=G["neck_01"],T["neck_01"]; hz=b.h("neck_01")[2]; k=np.clip((b.FV[:,2]-hz-0.01)/0.10,0,1)[:,None]; add((b.FV@g.T+q)*k+(b.FV@gn.T+qn)*(1-k),b.FT,None,sk); ims=[]
    for e in((0.10,-1,0.06),(0.95,-0.75,0.08)): e=np.array(e); c=np.array([0,-0.05,0.92]); shoot("/tmp/lw/i.png",c+e/np.linalg.norm(e)*4.3,c,(0,0,1),lens=60,res=(430,800),samples=8,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(np.array(Image.open("/tmp/lw/i.png").convert("RGB")))
    cols.append(np.vstack(ims))
Image.fromarray(np.hstack(cols)).save(out,quality=88)
