"""python3 folds.py <body.fbx> <cache> <garment> <kind for idle.py> <time> [bend] [mass] : a garment that has fallen on the standing body (shell.py) goes along
while he moves into a pose he is often in, creases there, and is taken back to the rest pose with those creases in it. So the elbows and armpits have their
folds when he stands like that in the game, where the cloth only follows the bones. Writes out/<cache>_<garment>.npz; the smooth one stays beside it (.flat.npz)."""
import sys, os, time, numpy as np
A=sys.argv[:]; src,cache,garment,kind,at=A[1:6]; bend=float(A[6]) if len(A)>6 else 16.0; mass=float(A[7]) if len(A)>7 else 0.5
sys.path.insert(0,"/home/claude/work/cast"); sys.path.insert(0,"/home/claude/work/hands"); sys.argv=["idle.py",src,kind,"/tmp/none.fbx"]; import idle
import bpy; os.chdir("/home/claude/work/cloth"); sys.argv=["dress.py","x"]
from shell import *
import dress
from scipy.spatial.transform import Rotation as Rot
MOVE,FRAMES,KEYS=40,88,10
b=Body(src,cache); npz="out/%s_%s.npz"%(cache,garment); flat=npz.replace(".npz",".flat.npz")
if not os.path.exists(flat): os.rename(npz,flat)
D=dict(np.load(flat,allow_pickle=True)); X,v0=D["X"],D["start"]; F=[tuple(int(i) for i in dict.fromkeys(f)) for f in D["F"]]; top=garment not in("cargo","trousers","workpants","pyjama","flannels")
reg=dress.place(b,v0,"top" if top else "legs")[0]; names,W=dress.weights(b,X,F,reg,"top" if top else "legs")
R,G,T,mv=idle.solve(float(at)); H=idle.H; PA=idle.PA; order=idle.order
local={n:(G[PA[n]].T if PA[n] else np.eye(3))@G[n] for n in order}; go={n:Rot.from_matrix(m).as_rotvec() for n,m in local.items()}; root=[n for n in order if not PA[n]][0]
def pose(k):
    g,t={},{}
    for n in order:
        p=PA[n]; r=Rot.from_rotvec(go[n]*k).as_matrix(); g[n]=(g[p]@r) if p else r
        h=(g[p]@H(n)+t[p]) if p else H(n); h=h+(G[n]@H(n)+T[n]-H(n))*k*(n=="pelvis") if n=="pelvis" else h; t[n]=h-g[n]@H(n)
    return g,t
def carry(V,W,names,g,t):
    M=np.einsum("vn,nij->vij",W,np.array([g[n] for n in names])); q=W@np.array([t[n] for n in names]); return np.einsum("vij,vj->vi",M,V)+q,M,q
clear(); sc=bpy.context.scene; sc.frame_start,sc.frame_end=1,FRAMES; sc.gravity=(0,0,-9.81*2.2)
bv,bf=D["bv"],[tuple(int(i) for i in dict.fromkeys(f)) for f in D["bf"]]; j=cKDTree(b.V).query(bv,k=3); w=1/(j[0]+1e-4); w/=w.sum(1,keepdims=True); BW=np.einsum("vk,vkn->vn",w,b.W[j[1]])
ks=[idle_ for idle_ in np.linspace(0,1,KEYS+1)]; steps=[pose(k*k*(3-2*k)) for k in ks]
def keyed(o,shapes):
    o.shape_key_add(name="k0")
    for i,s in enumerate(shapes[1:]): q=o.shape_key_add(name="k%d"%(i+1)); q.data.foreach_set("co",(s*SC).astype(np.float32).ravel()); q.interpolation="KEY_LINEAR"
    K=o.data.shape_keys; K.key_blocks[0].interpolation="KEY_LINEAR"; K.use_relative=False; fr=[q.frame for q in K.key_blocks][:len(shapes)]
    K.eval_time=fr[0]; K.keyframe_insert("eval_time",frame=4); K.eval_time=fr[-1]; K.keyframe_insert("eval_time",frame=4+MOVE)
    ac=K.animation_data.action; cv=ac.fcurves if hasattr(ac,"fcurves") else ac.layers[0].strips[0].channelbags[0].fcurves
    for c in cv:
        for p in c.keyframe_points: p.interpolation="LINEAR"
    return K
B=[carry(bv,BW,b.names,g,t)[0] for g,t in steps]; body=obj("body",B[0]*SC,bf); keyed(body,B); body.modifiers.new("c","COLLISION"); body.collision.thickness_outer=0.02; body.collision.cloth_friction=9.0; body.collision.damping=0.6
C=[carry(X,W,names,g,t)[0] for g,t in steps]; o=obj("cloth",C[0]*SC,F); keyed(o,C); k2=o.shape_key_add(name="rest"); k2.data.foreach_set("co",(D["rest"]*SC).astype(np.float32).ravel())
vg=o.vertex_groups.new(name="pin")
for n in D:
    if n.startswith("pin_"):
        for i in np.flatnonzero(D[n]): vg.add([int(i)],1.0,"REPLACE")
m=o.modifiers.new("cloth","CLOTH"); t=m.settings; t.quality=8; t.mass=mass; t.air_damping=1.5; t.tension_stiffness=45; t.compression_stiffness=30; t.shear_stiffness=8; t.bending_stiffness=bend; t.tension_damping=10; t.compression_damping=10; t.shear_damping=6; t.bending_damping=1.0; t.bending_model="ANGULAR"; t.vertex_group_mass="pin"; t.pin_stiffness=1.0; t.rest_shape_key=k2
cc=m.collision_settings; cc.collision_quality=3; cc.distance_min=0.02; cc.use_self_collision=True; cc.self_distance_min=0.022; cc.self_friction=4.0; m.point_cache.frame_start,m.point_cache.frame_end=1,FRAMES; t0=time.time()
for f in range(1,FRAMES+1): sc.frame_set(f)
Y,_=grab(o); Y/=SC; _,M,q=carry(X,W,names,*steps[-1]); back=np.linalg.solve(M,(Y-q)[...,None])[...,0]; d=np.linalg.norm(back-X,axis=1); far=d>0.10
if far.any(): print("points that went too far:",int(far.sum())); back[far]=X[far]
print(garment,"creased in %.0f s, moved %.3f at most, %.3f on average"%(time.time()-t0,d.max(),d.mean())); D["X"]=back; np.savez(npz,**D); np.savez("/tmp/%s_%s_posed.npz"%(cache,garment),Y=Y,B=B[-1],F=D["F"],bf=D["bf"])
