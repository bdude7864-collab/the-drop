"""python3 see_okafor.py out.jpg okafor|okafor_sit|okafor_walk|okafor_scared|okafor_startle t,t,... view,view [garment...] : Mr Okafor dressed, at those moments, with crates and book or the torch
(blender/props/okafor_torch.py) where they are. Views: whole, side, right, bust, hand, feet, back, lap."""
import sys, pickle, os, numpy as np
A=sys.argv; out,kind,ts,vs=A[1:5]; gs=A[5:]; sys.path[:0]=["/home/claude/work/cloth","/home/claude/work/hands"]; sys.argv=["idle.py","/home/claude/work/cast/MH_Okafor_Body.fbx",kind,"/tmp/none.fbx"]; import idle; os.chdir("/home/claude/work/cloth")
from body import Body
b=Body("/home/claude/work/cast/MH_Okafor_Body.fbx","okafor"); sys.argv=["prevg.py","x","okafor"]; src=open("prevg.py").read(); import bpy, prev; from prev import scene, shoot, add; from PIL import Image
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
Ds=[pickle.load(open("out/okafor_%s.pkl"%g,"rb")) for g in gs]; ims=[]; N=len(vs.split(",")); RES=(int(os.environ.get("RX","560")),int(os.environ.get("RY","760")))
V={"whole":((0,-0.05,0.88),(0.35,-1,0.08),4.3),"side":((0,-0.05,0.88),(1,-0.12,0.05),4.3),"right":((0,-0.10,0.90),(-1,-0.25,0.08),4.3),"back":((0,-0.05,0.88),(-0.5,1,0.12),4.3),"bust":((0,-0.08,1.28),(0.25,-1,0.08),1.75),"hand":((-0.20,-0.25,0.86),(-0.9,-0.55,0.45),0.95),"hand2":((-0.20,-0.25,0.86),(0.8,-0.7,0.35),0.95),"feet":((0,-0.05,0.10),(0.7,-1,0.45),1.5),"feetside":((0,-0.05,0.10),(1,-0.05,0.12),1.9),"sit":((0,-0.22,0.72),(0.55,-1,0.22),3.6),"sits":((0,-0.22,0.72),(1,-0.08,0.06),3.6),"lap":((0,-0.20,0.80),(0.35,-1,0.75),1.5)}
for t in [float(q) for q in ts.split(",")]:
    R,G,T,mv=idle.solve(t); s=scene(sun=3.0,sky=0.9); exec(src[src.index("def material"):src.index("z0,z1=9,-9")]); sk=prev.material("skin","",(0.115,0.052,0.030)); sk.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value=0.0
    for D in Ds:
        m=material(D["name"],D["name"])
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
    bv=skin(b.V,b.W,b.names,G,T); f=b.T[(b.hand if Ds else np.ones(len(b.V),bool))[b.T].all(1)]; add(bv,f,None,sk); g,q=G["head"],T["head"]; gn,qn=G["neck_01"],T["neck_01"]; k=np.clip((b.FV[:,2]-b.h("neck_01")[2]-0.02)/0.10,0,1)[:,None]; fv=(b.FV@g.T+q)*k+(b.FV@gn.T+qn)*(1-k); ft=b.FT[(b.FV[b.FT][:,:,2].min(1)>b.h("neck_01")[2]-(0.03 if Ds else 9))]; add(fv,ft,None,sk)
    def bx(M,c,h,m): P=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float)*h; add(P@np.array(M)+c,np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]),None,m)
    I=np.eye(3); bx(I,np.array([0,-0.2,-0.01]),np.array([1.2,1.2,0.01]),prev.material("floor","",(0.22,0.22,0.22)))
    if kind=="okafor_sit":
        for z in(0.165,0.495): bx(I,np.array([0,0.03,z]),np.array([0.17,0.17,0.163]),prev.material("crate","",(0.05,0.10,0.30)))
        c,dn,up=idle.LAP; w,l,h=idle.BOOK["size"]; bx([idle.X,dn,up],c+up*h/2,np.array([w/2,l/2,h/2]),prev.material("book","",(0.09,0.02,0.02)))
    else:
        W0,F0,P0,T0=[np.array(q) for q in idle.HANDR]; C0=W0+F0*0.080+P0*0.037; a=np.radians(20); ax=T0*np.cos(a)+F0*np.sin(a); g,q=G["hand_r"],T["hand_r"]; 
        if os.path.exists("out/okafor_torch.pkl"):
            D=pickle.load(open("out/okafor_torch.pkl","rb")); m=material("Okafor_Torch","Okafor_Torch"); M=np.array(D["hold"]); [add((p["V"]@M[:3,:3].T+M[:3,3])@g.T+q,p["T"],p["UV"],m) for p in D["parts"]]
        else:
            u=np.linspace(0,2*np.pi,25); e1=idle.nz(np.cross(ax,idle.Z)); e2=np.cross(ax,e1); P=np.vstack([C0+ax*z+np.outer(np.cos(u[:-1]),e1)*r_+np.outer(np.sin(u[:-1]),e2)*r_ for z,r_ in((-0.09,0.001),(-0.09,0.020),(0.055,0.020),(0.075,0.031),(0.115,0.031),(0.115,0.001))]); add(P@g.T+q,np.array([t_ for i in range(5) for j in range(24) for t_ in((i*24+j,i*24+(j+1)%24,(i+1)*24+(j+1)%24),(i*24+j,(i+1)*24+(j+1)%24,(i+1)*24+j))]),None,prev.material("t","",(0.02,0.02,0.02)))
    for v in vs.split(","): c,e,d=V[v]; e=np.array(e,float); c=np.array(c); shoot("/tmp/i.png",c+e/np.linalg.norm(e)*d,c,(0,0,1),lens=62,res=RES,samples=int(os.environ.get("SPP","8")),sun_dir=(0.5,-0.7,0.9) if e[1]<0 else (-0.5,0.7,0.9),sun=s); ims.append(Image.open("/tmp/i.png").convert("RGB"))
o=Image.new("RGB",(RES[0]*N,RES[1]*(len(ims)//N))); [o.paste(x,(RES[0]*(i%N),RES[1]*(i//N))) for i,x in enumerate(ims)]; o.save(out,quality=86)
