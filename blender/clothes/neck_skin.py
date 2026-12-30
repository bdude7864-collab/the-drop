"""python3 neck_skin.py ruiz2 Ruiz 155.45 -0.6274 : the skin round the neck that td_ue_face_cut.py takes away under a high collar (the plane z = Z + Y * y, centimetres, the face looks along +y),
for clothes that are open there. It is the head's own mesh with its own picture coordinates, so that in the game it wears the material of the face, uncut. -> out/<cache>_neck.pkl, for export_kit.py."""
import sys, os, pickle, numpy as np
A=sys.argv[:]; cache,who,Z,Y=A[1],A[2],float(A[3]),float(A[4]); sys.argv=["dress.py","x"]
import bpy
from body import *
from dress import keepbones
from shell import round_neck
b=round_neck(Body("/home/claude/work/cast/MH_%s_Body.fbx"%who,cache)); names,_=keepbones(b); c,nn,_=b.neck()
old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath="/home/claude/work/cast/MH_%s_Face.fbx"%who); new=[o for o in bpy.data.objects if o not in old]; arm=[o for o in new if o.type=="ARMATURE"][0]; o=[o for o in new if o.type=="MESH"][0]; me=o.data
par={q.name:(q.parent.name if q.parent else None) for q in arm.data.bones}; ix={n:i for i,n in enumerate(names)}
def up(n):
    while n is not None and n not in ix: n=par.get(n)
    return n
to={g.index:up(g.name) for g in o.vertex_groups}; V=np.array([o.matrix_world@v.co for v in me.vertices]); uv=np.zeros(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get("uv",uv); uv=uv.reshape(-1,2)
P=[p for p in me.polygons if p.material_index==0]; T=np.array([p.vertices[:3] for p in P]); U=np.array([uv[p.loop_start:p.loop_start+3] for p in P]); m=V[T].mean(1); d=m[:,2]*100-(Z+Y*(-m[:,1]*100)); q=m-c; up_=q@nn; k=(d<3.2)&(up_>-0.002)&(np.linalg.norm(q-np.outer(up_,nn),axis=1)<0.125)
T,U=T[k],U[k]; use,inv=np.unique(T,return_inverse=True); T=inv.reshape(-1,3); W=np.zeros((len(use),len(names)))
for a,i in enumerate(use):
    for g in me.vertices[i].groups:
        if to[g.group] is not None: W[a,ix[to[g.group]]]+=g.weight
W/=np.maximum(W.sum(1,keepdims=True),1e-6); v=V[use]; pickle.dump(dict(parts=[dict(V=v,T=T,UV=U.astype(float),W=W)],names=names,name=who+"_Neck",density=1.0),open("out/%s_neck.pkl"%cache,"wb"),protocol=4)
print(who,"neck",len(T),"triangles, z",v[:,2].min().round(3),v[:,2].max().round(3),"x",np.abs(v[:,0]).max().round(3),"uv",U.reshape(-1,2).min(0).round(3),U.reshape(-1,2).max(0).round(3),"slots",[s.name for s in o.material_slots][:4])
