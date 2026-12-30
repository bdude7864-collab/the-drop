"""python3 seepistol.py out.jpg [shape]  : the pistol from four sides; with "shape" the bare form, else with its textures."""
import sys, pickle, numpy as np, bpy, math
from mathutils import Vector
out=sys.argv[1]; bare="shape" in sys.argv; D=pickle.load(open("out_Pistol_shape.pkl","rb")) if bare else pickle.load(open("out_Pistol.pkl","rb"))["parts"]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; C=sc.collection
def mat(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    if bare: b.inputs["Base Color"].default_value=dict(walnut=(0.10,0.045,0.02,1),dot=(0.6,0.6,0.5,1),dark=(0.02,0.02,0.02,1)).get(n,(0.10,0.10,0.11,1)); b.inputs["Metallic"].default_value=0.0 if n in("walnut","dot","dark") else 0.7; b.inputs["Roughness"].default_value=0.42; return m
    img=lambda k,data: (lambda i: (setattr(i,"image",bpy.data.images.load("/home/claude/work/gear/tex/T_Gear_Pistol_%s.png"%k)),setattr(i.image.colorspace_settings,"name","Non-Color") if data else None,i)[2])(nt.nodes.new("ShaderNodeTexImage"))
    nt.links.new(img("BC",False).outputs[0],b.inputs["Base Color"]); s=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(img("ORM",True).outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],b.inputs["Roughness"]); nt.links.new(s.outputs[2],b.inputs["Metallic"])
    n1=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(img("N",True).outputs[0],n1.inputs[0]); inv=nt.nodes.new("ShaderNodeMath"); inv.operation="SUBTRACT"; inv.inputs[0].default_value=1; nt.links.new(n1.outputs[1],inv.inputs[1]); c=nt.nodes.new("ShaderNodeCombineColor"); nt.links.new(n1.outputs[0],c.inputs[0]); nt.links.new(inv.outputs[0],c.inputs[1]); nt.links.new(n1.outputs[2],c.inputs[2]); nm=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(c.outputs[0],nm.inputs["Color"]); nt.links.new(nm.outputs[0],b.inputs["Normal"]); return m
M={}
for p in D:
    me=bpy.data.meshes.new(p["name"]); V=p["V"]/100; me.from_pydata(V.tolist(),[],p["T"].tolist()); me.polygons.foreach_set("use_smooth",[True]*len(p["T"])); k=p.get("mat","x") if bare else "x"
    if not bare: u=me.uv_layers.new(name="U"); u.data.foreach_set("uv",p["UV"][p["T"]].reshape(-1).astype(np.float32))
    me.normals_split_custom_set_from_vertices(p["N"].tolist()); me.materials.append(M.setdefault(k,None) or M.update({k:mat(k)}) or M[k]); C.objects.link(bpy.data.objects.new(p["name"],me))
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.55,0.60,0.66,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.55
for loc,e,s in(((3,4,5),420,2.0),((-4,3,2),160,3.0),((1,-5,3),260,2.5)):
    l=bpy.data.lights.new("a","AREA"); l.energy=e; l.size=s; o=bpy.data.objects.new("a",l); C.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0.5,0,0.2))-o.location).to_track_quat("-Z","Y").to_euler()
sc.render.engine="CYCLES"; sc.cycles.samples=20; sc.cycles.use_denoising=True; sc.view_settings.view_transform="AgX"; sc.render.resolution_x,sc.render.resolution_y=1080,760; cam=bpy.data.cameras.new("c"); cam.lens=85; co=bpy.data.objects.new("c",cam); C.objects.link(co); sc.camera=co; ims=[]
from PIL import Image
for d,t,r in(((0.05,1,0.12),(0.46,0,0.06),5.2),((0.05,-1,0.12),(0.46,0,0.06),5.2),((-0.95,0.42,0.42),(0.30,0,0.20),4.3),((0.80,0.60,0.30),(0.45,0,0.15),4.8)):
    d=Vector(d).normalized(); t=Vector(t); co.location=t+d*r; co.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler(); sc.render.filepath="/tmp/i.png"; bpy.ops.render.render(write_still=True); ims.append(Image.open("/tmp/i.png").convert("RGB"))
o=Image.new("RGB",(2160,1520)); [o.paste(x,((i%2)*1080,(i//2)*760)) for i,x in enumerate(ims)]; o.save(out,quality=90)
