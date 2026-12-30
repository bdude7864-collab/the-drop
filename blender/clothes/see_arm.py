"""python3 see_arm.py out.jpg <cache> <kind> <time> <garment=pkl ...> : the dressed body in one moment of an animation, close to the raised arm, from three sides."""
import sys, os, pickle, numpy as np
A=sys.argv; out,cache,kind,at=A[1:5]; gs=[a.split("=") for a in A[5:]]; body="/home/claude/work/cast/MH_%s_Body.fbx"%cache.capitalize()
sys.path.insert(0,"/home/claude/work/cloth"); sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cast")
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
Ds=[pickle.load(open(p,"rb")) for g,p in gs]; ims=[]
R,G,T,mv=idle.solve(float(at)); s=scene(sun=3.0,sky=0.9); exec(src[a_:b_])
for D in Ds:
    m=material(D["name"],D["name"])
    for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
sk=prev.material("skin","",(0.45,0.26,0.19)); FW=pickle.load(open("/tmp/lw/%s_fw.pkl"%cache,"rb")) if os.path.exists("/tmp/lw/%s_fw.pkl"%cache) else None
if FW: add(skin(FW[0],FW[2],FW[3],G,T),FW[1],None,sk)
g,q=G["head"],T["head"]; gn,qn=G["neck_01"],T["neck_01"]; k=np.clip((b.FV[:,2]-1.50)/0.10,0,1)[:,None]; (None if FW else add((b.FV@g.T+q)*k+(b.FV@gn.T+qn)*(1-k),b.FT,None,sk))
S=T["upperarm_r"]+G["upperarm_r"]@b.h("upperarm_r"); print("shoulder",S.round(3))
views=((S+[0.05,0,0.10],(0.15,-1,0.05),1.55),(S+[0,0,0.10],(-1,-0.55,0.0),1.55),(S+[0,0,0.05],(-0.4,1,0.1),1.7)) if not os.environ.get("NECK") else ((b.neck()[0]+mv+[0,0,0.02],(0.05,-1,0.05),0.9),(b.neck()[0]+mv+[0,0,0.02],(0.8,-1,0.25),0.9),(b.neck()[0]+mv+[0,0,0.02],(-0.8,-1,0.25),0.9))
for c,e,d in views: e=np.array(e,float); c=np.array(c); shoot("/tmp/lw/i.png",c+e/np.linalg.norm(e)*d,c,(0,0,1),lens=50,res=(620,800),samples=10,sun_dir=(0.3,-0.9,0.5),sun=s); ims.append(Image.open("/tmp/lw/i.png").convert("RGB"))
o=Image.new("RGB",(620*len(ims),800)); [o.paste(x,(i*620,0)) for i,x in enumerate(ims)]; o.save(out,quality=90)
