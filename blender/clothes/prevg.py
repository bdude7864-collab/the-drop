"""python3 prevg.py out.jpg <cache> garment... : the finished garments with their textures on the body."""
import sys, pickle, numpy as np, bpy
sys.path.insert(0,"/home/claude/work/hands")
import prev
from prev import scene, shoot, add, norm
from body import *
from PIL import Image
out,cache=sys.argv[1],sys.argv[2]; names=sys.argv[3:]; s=scene(sun=3.0,sky=0.9)
def material(name,tex):
    m=bpy.data.materials.new(name); nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    def img(k,data): n=nt.nodes.new("ShaderNodeTexImage"); n.image=bpy.data.images.load("/home/claude/work/cloth/tex/T_%s_%s.png"%(tex,k),check_existing=False); n.image.colorspace_settings.name="Non-Color" if data else "sRGB"; return n
    c=img("BC",0); nt.links.new(c.outputs[0],b.inputs["Base Color"]); o=img("ORM",1); q=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs[0],q.inputs[0]); nt.links.new(q.outputs[1],b.inputs["Roughness"]); n=img("N",1); q2=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(n.outputs[0],q2.inputs[0]); inv=nt.nodes.new("ShaderNodeMath"); inv.operation="SUBTRACT"; inv.inputs[0].default_value=1; nt.links.new(q2.outputs[1],inv.inputs[1]); cb=nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(q2.outputs[0],cb.inputs[0]); nt.links.new(inv.outputs[0],cb.inputs[1]); nt.links.new(q2.outputs[2],cb.inputs[2]); nm=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(cb.outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs["Normal"]); return m
z0,z1=9,-9
for g in names:
    D=pickle.load(open("out/%s_%s.pkl"%(cache,g),"rb")); m=material(g,D["name"])
    for p in D["parts"]: add(p["V"],p["T"],p["UV"],m); z0,z1=min(z0,p["V"][:,2].min()),max(z1,p["V"][:,2].max())
d=np.load("out/%s_%s.npz"%(cache,names[0]),allow_pickle=True); add(d["bv"],[tuple(dict.fromkeys(f)) for f in d["bf"]],None,prev.material("skin","",(0.45,0.26,0.19))); c=np.array([0,-0.03,(z0+z1)/2]); h=max(z1-z0,0.9); ims=[]
for i,(e,l) in enumerate((((0.32,-1,0.08),(0.5,-0.7,0.9)),((-0.45,1,0.12),(-0.5,0.7,0.9)))): e=np.array(e); e=e/np.linalg.norm(e)*h*2.5; shoot("out/p%d.png"%i,c+e,c,(0,0,1),lens=62,res=(860,1080),samples=24,sun_dir=l,sun=s); ims.append(Image.open("out/p%d.png"%i).convert("RGB"))
c2=np.array([0.0,-0.10,z1-0.26]); e=np.array([0.25,-1,0.10]); shoot("out/p2.png",c2+e/np.linalg.norm(e)*1.05,c2,(0,0,1),lens=60,res=(860,1080),samples=24,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("out/p2.png").convert("RGB"))
o=Image.new("RGB",(2580,1080)); [o.paste(x,(i*860,0)) for i,x in enumerate(ims)]; o.save(out,quality=88)
