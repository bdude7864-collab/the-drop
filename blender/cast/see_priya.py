"""WHO=Priya python3 see_priya.py out.jpg <kind of loop> <t,t> <view,view> garment... : somebody dressed, at those moments of a loop of idle.py, from those sides. Kinds: priya, priya_talk,
priya_walk; views: whole, side, back, bust, chest, hipl, hipr, pack, backn, nape, face, f34, fside, feet, legs. RX, RY, SPP: size and samples. NEAR=1 LOW=1: views for a tall man."""
import sys, pickle, os, numpy as np
A=sys.argv; out,kind,ts,vs=A[1:5]; gs=A[5:]; sys.path[:0]=["/home/claude/work/cast","/home/claude/work/cloth","/home/claude/work/hands"]; WHO=os.environ.get("WHO","Carrick"); c_=WHO.lower(); SRC="/home/claude/work/cast/MH_%s_Body.fbx"%WHO; sys.argv=["idle.py",SRC,kind,"/tmp/none.fbx"]; import idle; os.chdir("/home/claude/work/cloth")
from body import Body
b=Body(SRC,c_); src=open("prevg.py").read(); import bpy, prev; from prev import scene, shoot, add; from PIL import Image
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
import neckline; from scipy.spatial import cKDTree as KD
CUT={'Priya':(1.398,-0.557),'Carrick':(1.542,0.557*-1),'Lyle':(1.517,-0.62)}.get(WHO,(0.0,0.0)); V_,W_=neckline.face_skin(WHO,b.names); q_,j_=KD(V_).query(b.FV); FW=W_[j_]
Ds=[pickle.load(open("out/%s_%s.pkl"%(c_,g),"rb")) for g in gs]; ims=[]; N=len(vs.split(",")); RES=(int(os.environ.get("RX","640")),int(os.environ.get("RY","900"))); hat="/home/claude/work/cast/carrick_hat.pkl"
V={"whole":((0,-0.05,0.95),(0.30,-1,0.06),4.7),"side":((0,-0.05,0.95),(1,-0.12,0.05),4.7),"back":((0,-0.05,0.95),(-0.45,1,0.10),4.7),"bust":((0,-0.08,1.42),(0.25,-1,0.05),1.75),"hands":((0,-0.25,0.96),(0.25,-1,0.35),1.05),"handl":((0.05,-0.25,0.98),(1,-0.5,0.5),0.75),"mid":((0,-0.10,1.18),(0.35,-1,0.10),2.0),"arm":((0.22,-0.05,1.25),(1,-0.45,0.1),1.6),"face":((0,-0.06,1.765),(0.12,-1,-0.02),0.62),"fside":((0,-0.05,1.765),(1,-0.05,0.02),0.66),"f34":((0,-0.05,1.765),(0.75,-0.85,0.10),0.62),"strapl":((0.09,-0.16,1.33),(0.35,-1,0.25),0.75),"chest":((0,-0.15,1.36),(0.10,-1,0.10),0.95),"hipl":((0.13,-0.08,1.10),(0.7,-1,0.15),0.72),"hipr":((-0.17,-0.03,1.02),(-1,-0.55,0.10),0.80),"pack":((0,0.17,1.24),(-0.45,1,0.20),1.45),"backn":((0,0.05,1.60),(-0.35,1,0.45),0.95),"nape":((0.03,0.0,1.66),(0.9,0.55,0.25),0.85),"head34":((0,-0.03,1.76),(0.8,-0.9,0.12),1.05),"headb":((0,0.0,1.74),(-0.45,1,0.15),1.1),"headside":((0,-0.02,1.74),(1,-0.02,0.02),1.1),"feet":((0,-0.08,0.08),(0.5,-1,0.45),1.35),"foot":((0.15,-0.10,0.06),(0.6,-1,0.40),0.62),"legs":((0,-0.05,0.45),(0.45,-1,0.10),2.6)}
for t in [float(q) for q in ts.split(",")]:
    R,G,T,mv=idle.solve(t); s=scene(sun=3.0,sky=0.9); exec(src[src.index("def material"):src.index("z0,z1=9,-9")]); sk=prev.material("skin","",(0.45,0.26,0.19)); sk.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value=0.0
    if os.environ.get("CULL","1")=="1": pass
    for D in Ds:
        m=material(D["name"],D["name"])
        if D["name"].endswith("Watch"): nt=m.node_tree; q=next(n for n in nt.nodes if n.type=="SEPARATE_COLOR"); nt.links.new(q.outputs[2],nt.nodes["Principled BSDF"].inputs["Metallic"])
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
    g,q=G["head"],T["head"]
    if os.path.exists(hat) and c_=="carrick" and os.environ.get("HAT","1")=="1":
        m=material("Carrick_Hat","Carrick_Hat"); [add(p["V"]@g.T+q,p["T"],p["UV"],m) for p in pickle.load(open(hat,"rb"))]
    gl="/home/claude/work/cloth/out/priya_glasses.pkl"
    if os.path.exists(gl) and os.environ.get("GLASS","1")=="1":
        Q_=pickle.load(open(gl,"rb")); m=material("Priya_Glasses","Priya_Glasses"); [add(p["V"]@g.T+q,p["T"],p["UV"],m) for p in Q_["parts"]]; lm=bpy.data.materials.new("lens"); bs=lm.node_tree.nodes["Principled BSDF"]; bs.inputs["Alpha"].default_value=0.10; bs.inputs["Roughness"].default_value=0.04; bs.inputs["Base Color"].default_value=(0.02,0.05,0.04,1); [add(p["V"]@g.T+q,p["T"],p["UV"],lm) for p in Q_["lens"]]
    bv=skin(b.V,b.W,b.names,G,T); jo=[b.h("hand_l"),b.h("hand_r")]; near=np.zeros(len(b.V),bool)
    for sd in "lr": j,e=b.h("hand_"+sd),b.h("lowerarm_"+sd); f_=(j-e)/np.linalg.norm(j-e); w=b.V-j; near|=(np.linalg.norm(w,axis=1)<0.24)&(w@f_>-0.085)
    add(bv,b.T[near[b.T].all(1)],None,sk); fv=skin(b.FV,FW,b.names,G,T); add(fv,b.FT[(b.FV[b.FT][:,:,2]-CUT[0]+CUT[1]*b.FV[b.FT][:,:,1]).min(1)>0],None,sk) if FW is not None else None; gn,qn=G["neck_01"],T["neck_01"]; k=np.clip((b.FV[:,2]-b.h("neck_01")[2]-0.02)/0.10,0,1)[:,None]; gs_,qs=G["spine_05"],T["spine_05"]; k2=np.clip((b.FV[:,2]-b.h("neck_01")[2]+0.09)/0.08,0,1)[:,None]; fv=fv if FW is not None else ((b.FV@g.T+q)*k+(b.FV@gn.T+qn)*(1-k))*k2+(b.FV@gs_.T+qs)*(1-k2)
    def bx(M,c,h,m): P=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float)*h; add(P@np.array(M)+c,np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]),None,m)
    bx(np.eye(3),np.array([0,-0.2,-0.01]),np.array([1.2,1.2,0.01]),prev.material("floor","",(0.22,0.22,0.22)))
    for v in vs.split(","): c,e,d=V[v]; e=np.array(e,float); c=np.array(c,float); c[2]*=float(os.environ.get('LOW','0.885')); d*=float(os.environ.get('NEAR','0.93')); shoot("/tmp/i.png",c+e/np.linalg.norm(e)*d,c,(0,0,1),lens=62,res=RES,samples=int(os.environ.get("SPP","10")),sun_dir=(0.5,-0.7,0.9) if e[1]<0 else (-0.5,0.7,0.9),sun=s); ims.append(Image.open("/tmp/i.png").convert("RGB"))
o=Image.new("RGB",(RES[0]*N,RES[1]*(len(ims)//N))); [o.paste(x,(RES[0]*(i%N),RES[1]*(i//N))) for i,x in enumerate(ims)]; o.save(out,quality=86)
