"""python3 heads.py : the head meshes of the cast (all of one build, so point k is the same place on every face) as numpy, for mixing new faces: out/heads.npz per person."""
import bpy, numpy as np, os, sys
C="/home/claude/work/cast/"; O="/home/claude/work/crowd/heads/"; os.makedirs(O,exist_ok=True)
for n in ("Joyce","Callum","Looter","Gareth","Lena","Eli","Moss","Okafor","Osei","Ruiz","Theo","Ana","Hale","Hana"):
    if os.path.exists(O+n+".npz"): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=C+"MH_%s_Face.fbx"%n)
    o=[o for o in bpy.data.objects if o.type=="MESH"][0]; a=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; m=o.data; M=np.array(o.matrix_world); V=np.zeros(len(m.vertices)*3); m.vertices.foreach_get("co",V); V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    T=np.array([p.vertices[:3] for p in m.polygons]); mi=np.array([p.material_index for p in m.polygons]); uv=np.zeros(len(m.loops)*2); m.uv_layers[0].data.foreach_get("uv",uv); L=np.array([p.loop_start for p in m.polygons]); uv=uv.reshape(-1,2); U=np.stack([uv[L],uv[L+1],uv[L+2]],1)
    b={k:np.array(a.matrix_world@a.data.bones[k].head_local) for k in ("head","neck_01","FACIAL_L_Eye","FACIAL_R_Eye") if k in a.data.bones}
    np.savez(O+n+".npz",V=V,T=T,mi=mi,U=U,**b); print(n,len(V),len(T),[(k,(mi==k).sum(),V[T[mi==k]].reshape(-1,3).min(0).round(3).tolist(),V[T[mi==k]].reshape(-1,3).max(0).round(3).tolist()) for k in range(9) if (mi==k).any()] if n=="Joyce" else "",{k:v.round(4).tolist() for k,v in b.items()})

def same_order():
    """Three of the heads (Gareth, Callum, Okafor) came out of the engine with their triangles in another order: put them into Joyce's, by their UVs, so that corner k is the same place on every face."""
    from scipy.spatial import cKDTree
    ref=dict(np.load(O+"Joyce.npz")); ru,rm=ref["U"],ref["mi"]; key=lambda u: np.concatenate([u.mean(1)*4,np.sort(u[:,:,0],1),np.sort(u[:,:,1],1)],1)
    for f in sorted(os.listdir(O)):
        h=dict(np.load(O+f)); u=h["U"]; T,U,M=h["T"].copy(),u.copy(),h["mi"].copy()
        if np.abs(u-ru).max()<1e-3: continue
        for m in np.unique(rm):
            a,b=np.flatnonzero(rm==m),np.flatnonzero(h["mi"]==m); q=b[cKDTree(key(u[b])).query(key(ru[a]))[1]]; best=np.full(len(a),1e9)
            for r in range(3): c=np.roll(u[q],-r,1); e=np.abs(c-ru[a]).sum((1,2)); k=e<best; best[k]=e[k]; T[a[k]]=np.roll(h["T"][q[k]],-r,1); U[a[k]]=c[k]
            M[a]=m
        h["T"],h["U"],h["mi"]=T,U,M; np.savez(O+f,**h); print(f,"put in order")
same_order()
