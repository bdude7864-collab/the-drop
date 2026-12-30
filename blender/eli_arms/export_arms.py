"""Writes out/SKM_EliArms.fbx: the MetaHuman's own bones (those the arms need) and one mesh with four materials."""
import bpy, numpy as np, os
from mathutils import Matrix
import arms as AR
from arms import *
from glove2 import noise, measure, vnormals
from glove1 import tris_of
SRC="/mnt/user-data/uploads/THE_DROP/review/q/MH_EliLow_Body.fbx"; OUT="/home/claude/work/hands/out/SKM_EliArms.fbx"; os.makedirs("out",exist_ok=True)
parts=load(); M=measure(H.V,H.W,vnormals(H.V,tris_of(H.F)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=SRC,automatic_bone_orientation=False,ignore_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); body=max((o for o in bpy.data.objects if o.type=="MESH"),key=lambda o:len(o.data.vertices))
want={"root","pelvis","neck_01","neck_02","head","thigh_l","thigh_r"}|{"spine_0%d"%i for i in range(1,6)}|{n[:-2]+e for n in BN for e in("_l","_r")}
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode="EDIT"); eb=arm.data.edit_bones; print("bones",len(eb),"missing",sorted(want-{b.name for b in eb}))
for b in eb: b.use_connect=False
for b in list(eb):
    if b.name in want:
        p=b.parent
        while p is not None and p.name not in want: p=p.parent
        b.parent=p
for n in [b.name for b in eb if b.name not in want]: eb.remove(eb[n])
bpy.ops.object.mode_set(mode="OBJECT"); mw=body.matrix_world.copy(); par=body.parent; pinv=body.matrix_parent_inverse.copy(); mb=body.matrix_basis.copy()
for o in [o for o in bpy.data.objects if o.type=="MESH"]: bpy.data.objects.remove(o)
inv=np.array(mw.inverted()); mats=["Gloves","Skin","Sleeves","Watch"]; V=[];T=[];UV=[];MI=[];WW=[];COL=[];n=0
for p in parts:
    v,t,u,w=p["V"].copy(),p["T3"].copy(),np.asarray(p["UV"],float).copy(),p["W"]; mat=p["mat"]+("s" if p["mat"]=="Sleeve" else ""); c=np.ones((len(v),4)); c[:,:3]=0
    if p["name"]=="fingertips":
        i=__import__("scipy.spatial",fromlist=["cKDTree"]).cKDTree(H.V).query(v)[1]; f,s,phi=M["f"][i],M["s"][i],np.abs(M["phi"][i]); end=np.array([M["j"][k][3] for k in FINGERS])[np.maximum(f,0)]; nz=noise(v*1000/5); under=np.exp(-((end-s-0.8)/1.6)**2)*(phi>70)
        c[:,0]=np.clip(0.30+0.28*nz+0.75*under+0.25*(phi<60),0,1); c[:,1]=np.clip(0.4+0.5*noise(v*1000/9+5),0,1)*(phi>110)
    names=BN
    if p["side"]=="R": v[:,0]*=-1; t=t[:,::-1]; u=u[:,::-1]
    ww=np.zeros((len(v),2*len(BN))); ww[:,(len(BN) if p["side"]=="R" else 0):][:,:len(BN)]=w
    V.append(v); T.append(t+n); UV.append(u); MI.append(np.full(len(t),mats.index(mat))); WW.append(ww); COL.append(c); n+=len(v)
V=np.vstack(V); T=np.vstack(T); UV=np.concatenate(UV); MI=np.concatenate(MI); WW=np.vstack(WW); COL=np.vstack(COL)
o=np.argsort(-WW,1)[:,:4]; k=np.zeros_like(WW); np.put_along_axis(k,o,np.take_along_axis(WW,o,1),1); k/=k.sum(1,keepdims=True)                      # four bones at most
L=V@inv[:3,:3].T+inv[:3,3]; me=bpy.data.meshes.new("SKM_EliArms"); me.from_pydata([tuple(x) for x in L],[],[tuple(int(i) for i in t) for t in T])
l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",UV.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",MI.astype(np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(T),bool))
a=me.color_attributes.new("Col","FLOAT_COLOR","POINT"); a.data.foreach_set("color",COL.astype(np.float32).ravel())
for m in mats: me.materials.append(bpy.data.materials.new("M_Eli_"+m))
ob=bpy.data.objects.new("SKM_EliArms",me); bpy.context.scene.collection.objects.link(ob); ob.parent=par; ob.matrix_parent_inverse=pinv; ob.matrix_basis=mb; bpy.context.view_layer.update(); print("off by",np.abs(np.array(ob.matrix_world)-np.array(mw)).max())
allb=BN+[x[:-2]+"_r" for x in BN]
for i,nm in enumerate(allb):
    w=k[:,i]; j=np.flatnonzero(w>1e-3)
    if len(j)==0: continue
    g=ob.vertex_groups.new(name=nm)
    for q in j: g.add([int(q)],float(w[q]),"REPLACE")
md=ob.modifiers.new("Armature","ARMATURE"); md.object=arm; me.validate()
bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.fbx(filepath=OUT,use_selection=True,object_types={"ARMATURE","MESH"},add_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X",armature_nodetype="NULL",bake_anim=False,use_armature_deform_only=False,mesh_smooth_type="OFF",apply_unit_scale=True,colors_type="LINEAR")
print("tris",len(T),{m:int((MI==i).sum()) for i,m in enumerate(mats)},"verts",len(V),"groups",len(ob.vertex_groups),"arm scale",tuple(arm.scale),"MB",round(os.path.getsize(OUT)/1e6,1),"z",V[:,2].min().round(3),V[:,2].max().round(3))
