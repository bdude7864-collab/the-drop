"""Reads Manny's and the MetaHuman's rest skeletons and the arm meshes into numpy (world metres), once, and caches them."""
import os, sys, pickle, re
import numpy as np
U="/mnt/user-data/uploads/THE_DROP/"
def load(path, cache):
    c="/home/claude/work/hands/"+cache+".pkl"
    if os.path.exists(c) and os.path.getmtime(c)>os.path.getmtime(path): return pickle.load(open(c,"rb"))
    import bpy
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False, ignore_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X")
    arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); me=max((o for o in bpy.data.objects if o.type=="MESH"),key=lambda o:len(o.data.vertices))
    mw=arm.matrix_world
    bones={}
    for b in arm.data.bones:
        m=np.array(mw@b.matrix_local); r=m[:3,:3]/np.linalg.norm(m[:3,:3],axis=0,keepdims=True)
        bones[b.name]=dict(parent=b.parent.name if b.parent else None, head=m[:3,3].copy(), rot=r)
    M=np.array(me.matrix_world)
    V=np.array([v.co for v in me.data.vertices])@M[:3,:3].T+M[:3,3]
    names=[g.name for g in me.vertex_groups]
    W=[[(names[g.group],g.weight) for g in v.groups if g.weight>1e-5] for v in me.data.vertices]
    F=[tuple(p.vertices) for p in me.data.polygons]
    uvl=me.data.uv_layers.active
    UV=[[tuple(uvl.data[i].uv) for i in p.loop_indices] for p in me.data.polygons] if uvl else None
    mat=[p.material_index for p in me.data.polygons]
    d=dict(bones=bones,V=V,W=W,F=F,UV=UV,mat=mat)
    pickle.dump(d,open(c,"wb")); return d
if __name__=="__main__":
    a=load(U+"export/Gear/SKM_Arms_Source.fbx","manny"); b=load(U+"review/q/MH_Template_Body.fbx","mh")
    for n in ("upperarm_l","lowerarm_l","hand_l","index_01_l","thumb_01_l"):
        print(n,a["bones"][n]["head"].round(4),b["bones"][n]["head"].round(4)); print(a["bones"][n]["rot"].round(3).tolist()); print(b["bones"][n]["rot"].round(3).tolist())
