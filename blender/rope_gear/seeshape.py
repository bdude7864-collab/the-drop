import sys, pickle, numpy as np, bpy
sys.path.insert(0,"/home/claude/work/hands")
from prev import scene, shoot
from PIL import Image
COL=dict(blue=((0.10,0.20,0.42),1,0.42),hard=((0.30,0.30,0.31),1,0.5),hard2=((0.42,0.42,0.43),1,0.45),alu=((0.6,0.6,0.61),1,0.35),steel=((0.5,0.49,0.47),1,0.32),rubber=((0.02,0.02,0.02),0,0.75),plastic=((0.42,0.10,0.02),0,0.5),tape=((0.55,0.14,0.02),0,0.35))
s=scene(sun=3.0,sky=0.9); ims=[]; M={}
for k,(c,m,r) in COL.items(): q=bpy.data.materials.new(k); b=q.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*c,1); b.inputs["Metallic"].default_value=m; b.inputs["Roughness"].default_value=r; M[k]=q
P=pickle.load(open("out_%s_shape.pkl"%sys.argv[1],"rb")); A=np.concatenate([p["V"] for p in P])/1000
for p in P:
    me=bpy.data.meshes.new("m"); me.from_pydata([tuple(v/1000) for v in p["V"]],[],[tuple(map(int,t)) for t in p["T"]]); me.polygons.foreach_set("use_smooth",[True]*len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(map(float,n)) for n in p["N"]]); me.materials.append(M[p["mat"]]); o=bpy.data.objects.new("o",me); bpy.context.scene.collection.objects.link(o)
c=(A.min(0)+A.max(0))/2; r=np.linalg.norm(A.max(0)-A.min(0))
for i,e in enumerate(((1,0.0,0.15),(1,-0.9,0.4),(1,0.9,0.4))): e=np.array(e,float); e=e/np.linalg.norm(e)*r*2.35; shoot("s%d.png"%i,c+e,c,(0,0,1),lens=60,res=(860,1000),samples=24,sun_dir=(0.8,0.5*(1 if i!=1 else -1),0.9),sun=s); ims.append(Image.open("s%d.png"%i).convert("RGB"))
o=Image.new("RGB",(2580,1000)); [o.paste(x,(i*860,0)) for i,x in enumerate(ims)]; o.save("shape_%s.jpg"%sys.argv[1],quality=88)
