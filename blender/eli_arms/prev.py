"""Looks at the textured gloves: posed on the rope, daylight from above, Cycles."""
import sys, pickle, numpy as np, bpy, time
import glove3 as g3
from glove3 import *
from mathutils import Vector, Matrix
def material(name,tex,skin=None):
    m=bpy.data.materials.new(name); nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    if skin: b.inputs["Base Color"].default_value=(*skin,1); b.inputs["Roughness"].default_value=0.45; b.inputs["Subsurface Weight"].default_value=0.15; b.inputs["Subsurface Radius"].default_value=(0.004,0.0015,0.0008); return m
    def img(k,data):
        n=nt.nodes.new("ShaderNodeTexImage"); n.image=bpy.data.images.load("/home/claude/work/hands/tex/%s_%s.png"%(tex,k)); n.image.colorspace_settings.name="Non-Color" if data else "sRGB"; return n
    c=img("BC",0); nt.links.new(c.outputs[0],b.inputs["Base Color"]); o=img("ORM",1); s=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],b.inputs["Roughness"])
    n=img("N",1); s2=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(n.outputs[0],s2.inputs[0]); inv=nt.nodes.new("ShaderNodeMath"); inv.operation="SUBTRACT"; inv.inputs[0].default_value=1; nt.links.new(s2.outputs[1],inv.inputs[1]); cb=nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(s2.outputs[0],cb.inputs[0]); nt.links.new(inv.outputs[0],cb.inputs[1]); nt.links.new(s2.outputs[2],cb.inputs[2]); nm=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(cb.outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs["Normal"]); return m
def add(V,T,UV,mat,name="o"):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in t) for t in T])
    if UV is not None: l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",np.asarray(UV).reshape(-1,2).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth",np.ones(len(T),bool)); me.materials.append(mat); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); return ob
def scene(sun=3.0,sky=0.9,exposure=0.0):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    c=bpy.context.scene; w=bpy.data.worlds.get("w") or bpy.data.worlds.new("w"); c.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.62,0.70,0.80,1); w.node_tree.nodes["Background"].inputs[1].default_value=sky
    l=bpy.data.lights.new("s","SUN"); l.energy=sun; l.angle=0.03; o=bpy.data.objects.new("s",l); c.collection.objects.link(o); c.view_settings.exposure=exposure; return o
def shoot(path,eye,look,up,lens=50,res=(900,800),samples=24,sun_dir=None,sun=None):
    c=bpy.context.scene; cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); c.collection.objects.link(co); c.camera=co; cam.lens=lens; cam.clip_start=0.005; E,L=Vector(eye),Vector(look); z=(E-L).normalized(); x=Vector(up).cross(z).normalized(); y=z.cross(x)
    co.matrix_world=Matrix((x,y,z)).transposed().to_4x4(); co.location=E
    if sun is not None: sun.rotation_euler=Vector(sun_dir).to_track_quat("Z","Y").to_euler()
    c.render.engine="CYCLES"; c.cycles.samples=samples; c.cycles.use_denoising=True; c.render.resolution_x,c.render.resolution_y=res; c.render.filepath=path; bpy.ops.render.render(write_still=True)
if __name__=="__main__":
    G=pickle.load(open("game_gloves.pkl","rb")); from PIL import Image; ims=[]; FI=fingers()
    for var in ("whole","cut"):
        s=scene(); m=material("g","T_Eli_Gloves"); rp=material("r","",(0.30,0.28,0.25))
        for g in G[var]: add(pose_part(dict(V=g["V"],W=g["W"])),g["T"],g["UV"],m)
        if var=="cut":
            V,F,UV,W=FI; add(pose_part(dict(V=V,W=W)),[f[::-1] for f in F],None,material("s","",(0.50,0.27,0.19)))
        V,F=tube(ROPE_P-ROPE_A*0.25,ROPE_P+ROPE_A*0.25,0.00525); add(V,F,None,rp)
        c=H.wrist+F_*0.045+P_*0.01
        for i,(e,l) in enumerate(((-F_*0.24+T_*0.17-P_*0.17,-F_*0.25+T_*0.6-P_*0.45),(F_*0.10+P_*0.34+T_*0.10,F_*0.45+T_*0.6+P_*0.25),(F_*0.02-T_*0.10-P_*0.36,F_*0.5-T_*0.2-P_*0.4))):
            shoot("p%d.png"%i,c+e,c,T_ if i<2 else F_,lens=78,res=(800,760),samples=20,sun_dir=tuple(l),sun=s); ims.append(Image.open("p%d.png"%i).convert("RGB"))
    o=Image.new("RGB",(2400,1520)); [o.paste(x,((i%3)*800,(i//3)*760)) for i,x in enumerate(ims)]; o.save("prev.jpg",quality=88)
