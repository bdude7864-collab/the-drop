"""python3 fig.py out.jpg <cache> <helmet.pkl|-> view,view... garment... : the whole dressed figure with its helmet, gloves and gear."""
import sys, pickle, numpy as np, bpy
sys.path.insert(0,"/home/claude/work/hands")
import prev
from prev import scene, shoot, add
from body import *
from PIL import Image
out,cache,helm,views=sys.argv[1:5]; names=sys.argv[5:]; s=scene(sun=3.0,sky=0.9); src=open("prevg.py").read(); exec(src[src.index("def material"):src.index("z0,z1=9,-9")]); skin=prev.material("skin","",(0.45,0.26,0.19)); M={}
def mat(n):
    if n not in M: M[n]=skin if n=="Skin" else material(n,n)
    return M[n]
for g in names:
    D=pickle.load(open("out/%s_%s.pkl"%(cache,g),"rb"))
    for p in D["parts"]: add(p["V"],p["T"],p["UV"],mat(D["name"]))
if helm!="-":
    for p in pickle.load(open(helm,"rb")): add(p[0],p[1],p[2],mat({"moss":("Moss_Rib","Moss_Hair","Moss_Headset"),"looter":("Looter_Knit","Looter_Gear","Looter_Gear"),"theo":("Theo_Helmet","Eli_Webbing","Eli_Metal"),"theo2":("Theo_Helmet","Eli_Webbing","Eli_Metal","Theo_Cap")}.get(cache,("Gear_Helmet","Eli_Webbing","Eli_Metal"))[p[3]]))
FB={"eli2":"Eli","ruiz":"Ruiz","hale":"Hale","osei":"Osei","moss":"Moss","ana":"Ana","looter":"Looter","callum":"Callum","joyce":"Joyce","gareth":"Gareth","theo":"Theo","theo2":"Theo","theo3":"Theo","rigger":"Carrick","okafor":"Okafor","carrick":"Carrick","ruiz2":"Ruiz","lena":"Lena","lenad":"Lena","hana":"Priya"}[cache]; b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%FB,cache); add(b.FV,b.FT,None,skin); BODY=(b.V[b.T].mean(1)[:,2]>1.18)&(np.abs(b.V[b.T].mean(1)[:,0])<0.15); (add(b.V,b.T[BODY],None,skin) if cache in("ana","joyce") else None); FORE=(b.fore|b.hand)[b.T].all(1); (add(b.V,b.T[FORE],None,skin) if cache in("ruiz2","lena") else None)
import os
if os.environ.get("CULL")=="1":                                          # as the game draws it: only the front of a face
    for m_ in bpy.data.materials:
        nt=m_.node_tree
        if nt is None: continue
        o_=next((n for n in nt.nodes if n.type=="OUTPUT_MATERIAL"),None)
        if o_ is None or not o_.inputs[0].links: continue
        sh=o_.inputs[0].links[0].from_socket; g_=nt.nodes.new("ShaderNodeNewGeometry"); t_=nt.nodes.new("ShaderNodeBsdfTransparent"); x_=nt.nodes.new("ShaderNodeMixShader"); nt.links.new(g_.outputs["Backfacing"],x_.inputs[0]); nt.links.new(sh,x_.inputs[1]); nt.links.new(t_.outputs[0],x_.inputs[2]); nt.links.new(x_.outputs[0],o_.inputs[0])
V={"thchest":((0.0,-0.16,1.27),(0.18,-1,0.22),0.95,60),"thring":((0.0,-0.24,0.95),(-0.30,-1,0.10),0.42,60),"okside":((0.02,-0.02,1.43),(0.75,-1,0.35),0.62,62),"okside2":((-0.02,-0.02,1.43),(-0.75,-1,0.45),0.62,62),"okback":((0,0.0,1.44),(-0.5,1,0.55),0.80,62),"oktop":((0,-0.02,1.44),(0.5,-0.55,1.1),0.80,62),"okneck":((0,-0.05,1.40),(0.22,-1,0.10),0.80,62),"okneck2":((0,-0.03,1.42),(0.9,-0.75,0.25),0.80,62),"okface":((0,-0.05,1.50),(0.12,-1,0.02),0.80,62),"okfeet":((0.06,-0.06,0.09),(0.55,-1,0.50),1.05,62),"okcuff":((-0.46,-0.13,0.98),(-0.35,-1,0.35),0.60,62),"front":((0.0,-0.03,0.93),(0.30,-1,0.06),4.4,62),"back":((0,-0.03,0.93),(-0.45,1,0.12),4.4,62),"waist":((0,-0.05,1.15),(0.35,-1,0.10),1.75,62),"side":((0,-0.05,1.10),(1,-0.25,0.05),2.2,62),"right":((0,-0.05,1.10),(-1,-0.35,0.05),2.2,62),"feet":((0,-0.05,0.12),(0.55,-1,0.45),1.35,62),"feet2":((0,-0.02,0.12),(1,0.35,0.25),1.35,62),"head":((0,-0.03,1.60),(0.35,-1,0.05),0.95,62),"head2":((0,-0.02,1.56),(1,0.45,0.10),1.15,62),"mback":((0,0.0,1.38),(-0.5,1,0.25),1.75,62),"mfront":((0,-0.05,1.36),(0.30,-1,0.06),1.75,62),"bust":((0,-0.03,1.50),(0.3,-1,0.05),1.55,62)}; ims=[]
for k in views.split(","): c,e,d,l=V[k]; c,e=np.array(c),np.array(e); shoot("out/f.png",c+e/np.linalg.norm(e)*d,c,(0,0,1),lens=l,res=(720,1000),samples=16,sun_dir=(0.5,-0.7,0.9) if e[1]<0 else (-0.5,0.7,0.9),sun=s); ims.append(Image.open("out/f.png").convert("RGB"))
o=Image.new("RGB",(720*len(ims),1000)); [o.paste(x,(i*720,0)) for i,x in enumerate(ims)]; o.save(out,quality=88)
