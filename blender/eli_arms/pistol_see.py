"""python3 see.py out.jpg name [name...]: the fitted hands on the gun from four sides (clay)."""
import sys, pickle, numpy as np
from pistol_fit import *
import bpy
from mathutils import Vector, Matrix
def picture(items,out,views,res=(560,470),samples=7):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    c=bpy.context.scene
    for k,(V,T,col,ro,me_) in enumerate(items):
        me=bpy.data.meshes.new("i%d"%k); me.from_pydata((np.asarray(V)*0.01).tolist(),[],np.asarray(T).tolist()); m=bpy.data.materials.new("m%d"%k); q=m.node_tree.nodes["Principled BSDF"]; q.inputs["Base Color"].default_value=(*col,1); q.inputs["Roughness"].default_value=ro; q.inputs["Metallic"].default_value=me_
        me.materials.append(m); me.polygons.foreach_set("use_smooth",[True]*len(T)); c.collection.objects.link(bpy.data.objects.new("i%d"%k,me))
    w=bpy.data.worlds.get("w") or bpy.data.worlds.new("w"); c.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.55,0.60,0.68,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.8
    l=bpy.data.lights.new("s","SUN"); l.energy=2.5; l.angle=0.1; lo=bpy.data.objects.new("s",l); c.collection.objects.link(lo); cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); c.collection.objects.link(co); c.camera=co
    c.render.engine="CYCLES"; c.cycles.samples=samples; c.cycles.use_denoising=True; c.render.resolution_x,c.render.resolution_y=res; ims=[]
    from PIL import Image
    for k,(eye,look,lens) in enumerate(views):
        E,L=Vector(eye)*0.01,Vector(look)*0.01; z=(E-L).normalized(); x=Vector((0,0,1)).cross(z).normalized(); y=z.cross(x); co.matrix_world=Matrix((x,y,z)).transposed().to_4x4(); co.location=E; cam.lens=lens
        lo.rotation_euler=(z*0.6+x*0.5+Vector((0,0,0.9))).to_track_quat("Z","Y").to_euler(); c.render.filepath="/tmp/see%d.png"%k; bpy.ops.render.render(write_still=True); ims.append(Image.open("/tmp/see%d.png"%k).convert("RGB"))
    n=len(ims); w_=min(n,4); o=Image.new("RGB",(res[0]*w_,res[1]*((n+w_-1)//w_))); [o.paste(i,((k%w_)*res[0],(k//w_)*res[1])) for k,i in enumerate(ims)]; o.save(out,quality=88)
def gunparts(names=("SM_TD_Pistol","SM_TD_Pistol_Slide","SM_TD_Pistol_Mag"),shift=None):
    import pistol as ps
    D=pickle.load(open("/home/claude/work/gear/out_Pistol.pkl","rb")); out=[]
    for g in names:
        for p in D["parts"]:
            if p["name"] in ps.GROUP[g]: wood=p["name"].startswith("panel"); out.append((p["V"]+(0 if shift is None or g!=names[-1] else shift),p["T"],(0.20,0.10,0.05) if wood else (0.05,0.055,0.065),0.6 if wood else 0.45,0.0 if wood else 0.7))
    return out
VIEWS=[((-160,480,90),(5,0,-10),62),((-160,-480,90),(5,0,-10),62),((-420,20,250),(10,0,0),62),((420,330,-20),(0,0,-10),62)]
if __name__=="__main__":
    S=pickle.load(open(HERE+"skins.pkl","rb")); it=gunparts(); L=Glove("whole",10); Rr=Glove("cut",10)
    if sys.argv[2]=="mag": it=gunparts(("SM_TD_Pistol_Mag",)); del sys.argv[2]
    for n in sys.argv[2:]:
        r=n.startswith("right"); g=Rr if r else L; T=g.T[:,::-1] if r else g.T; it.append((S[n],T,(0.30,0.22,0.15) if r else (0.42,0.33,0.22),0.7,0.0))
    picture(it,sys.argv[1],VIEWS)
