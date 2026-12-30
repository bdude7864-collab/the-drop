"""python3 export_gear.py : out_<name>.pkl -> out/SM_Gear_<name>.fbx (metres, one material slot M_Gear_<name>, normals from the exact shape)."""
import bpy, pickle, os, numpy as np
os.makedirs("out",exist_ok=True)
for n in ("HandAscender","Descender","Croll"):
    bpy.ops.wm.read_factory_settings(use_empty=True); D=pickle.load(open("out_%s.pkl"%n,"rb")); V=[];T=[];U=[];N=[];k=0
    for p in D["parts"]: V.append(p["V"]/1000); T.append(p["T"]+k); U.append(p["UV"][p["T"]]); N.append(p["N"]); k+=len(p["V"])
    V,T,U,N=map(np.concatenate,(V,T,U,N)); me=bpy.data.meshes.new("SM_Gear_"+n); me.from_pydata(V.tolist(),[],T.tolist()); u=me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv",U.reshape(-1).astype(np.float32)); me.polygons.foreach_set("use_smooth",[True]*len(T)); me.normals_split_custom_set_from_vertices(N.tolist()); m=bpy.data.materials.new("M_Gear_"+n); me.materials.append(m); o=bpy.data.objects.new("SM_Gear_"+n,me); bpy.context.scene.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath="out/SM_Gear_%s.fbx"%n,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,path_mode="STRIP"); print(n,len(V),"points",len(T),"tris",os.path.getsize("out/SM_Gear_%s.fbx"%n)//1024,"KB",V.min(0).round(3),V.max(0).round(3))
