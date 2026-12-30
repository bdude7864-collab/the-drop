"""python3 see_grip.py out.jpg <body.fbx> <kind> <cache> t[,t] garment... : close views of the right hand with the pistol in it."""
import sys, pickle, numpy as np, os
A=sys.argv; out,body,kind,cache,ts=A[1:6]; gs=A[6:]; sys.path.insert(0,"/home/claude/work/cloth"); sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cast"); sys.argv=["idle.py","/home/claude/work/cast/"+body,kind,"/tmp/none.fbx"]; import idle
from idle import nz, H
import bpy; sys.path.insert(0,"/home/claude/thedrop/blender"); import td_pistol as tp
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
P=[]
for ob in tp.build()[:3]:
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); m.calc_loop_triangles(); v=np.array([ob.matrix_world@q.co for q in m.vertices]); t=np.array([q.vertices[:] for q in m.loop_triangles]); P.append((v,t)); e.to_mesh_clear()
os.chdir("/home/claude/work/cloth"); sys.argv=["prevg.py","x",cache]; src=open("prevg.py").read(); a_=src.index("def material"); b_=src.index("z0,z1=9,-9")
import prev; from prev import scene, shoot, add
from PIL import Image
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
h=H("hand_r"); F0=nz(H("middle_01_r")-h); T0=H("index_01_r")-H("pinky_01_r"); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(H("index_03_r")-H("index_01_r"))>0 else -P0; o=h+F0*0.078+P0*0.028-T0*0.004; rake=np.radians(8); fw=nz(F0*np.cos(rake)-T0*np.sin(rake)); up=nz(T0*np.cos(rake)+F0*np.sin(rake)); left=np.cross(up,fw)
ims=[]; Ds=[pickle.load(open("out/%s_%s.pkl"%(cache,g),"rb")) for g in gs]
for t in [float(q) for q in ts.split(",")]:
    R,G,T,mv=idle.solve(t); s=scene(sun=3.0,sky=0.9); exec(src[a_:b_])
    for D in Ds:
        m=prev.material("skin","",(0.45,0.26,0.19)) if D["name"]=="Skin" else material(D["name"],D["name"])
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
    st=prev.material("steel","",(0.10,0.10,0.11)); c0=None
    for v,tt in P: q=o+v[:,:1]*fw+v[:,1:2]*left+v[:,2:3]*up; add(q@G["hand_r"].T+T["hand_r"],tt,None,st)
    c=G["hand_r"]@(o+fw*0.03)+T["hand_r"]; f,l,u=G["hand_r"]@fw,G["hand_r"]@left,G["hand_r"]@up
    for e in (l*1.0+u*0.45+f*0.2,-l*1.0+u*0.35+f*0.2,u*1.0-f*0.25+l*0.25,np.array([0.2,-1,0.1])): e=nz(e); upv=u if abs(e@u)<0.8 else f; shoot("/tmp/i.png",c+e*0.62,c,tuple(upv) if e[1]!=nz(np.array([0.2,-1,0.1]))[1] else (0,0,1),lens=62,res=(560,560),samples=16,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/i.png").convert("RGB"))
W=Image.new("RGB",(560*4,560*(len(ims)//4))); [W.paste(x,((i%4)*560,(i//4)*560)) for i,x in enumerate(ims)]; W.save(out,quality=90)
