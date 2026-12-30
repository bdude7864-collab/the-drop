"""The jacket sleeve as cloth: a tube, looser and longer than the arm, over the MetaHuman arm; the elbow bends, the cuff slides up and turns, then all settles.
python3 sleeve_sim.py <name> <seed> <cuff mm behind the wrist> <slide mm> <twist deg> -> slv/<name>.npz (vertices at the bent elbow, metres)"""
import sys, time, numpy as np, bpy
from mathutils import Matrix, Vector
from handlib import Hand, norm
name,seed,cuff,slide,twist=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]); t0=time.time()
FLEX=95.0; SC=10.0; NR,NL=int(sys.argv[7]) if len(sys.argv)>7 else 60,int(sys.argv[8]) if len(sys.argv)>8 else 96; BEND=float(sys.argv[6]) if len(sys.argv)>6 else 80.0                                                         # simulated ten times as large: the solver likes it
H=Hand("l"); S,E,W0=(H.h(n) for n in ("upperarm","lowerarm","hand")); u=norm(E-S); f0=norm(W0-E); rest=np.degrees(np.arccos(u@f0)); ax=norm(np.cross(u,f0)); L1,L2=np.linalg.norm(E-S),np.linalg.norm(W0-E)
def R(a,deg):
    t=np.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
f1=R(ax,FLEX-rest)@f0; p=norm(f1-u*(f1@u)); g=norm(np.cos(np.radians(35))*u-np.sin(np.radians(35))*p)
print("rest flex %.1f, upper %.3f, lower %.3f"%(rest,L1,L2))
# the arm's own radius along its two axes, to give the sleeve its ease
def radius(o,d,l,s,q=90):
    v=H.V-o; t=v@d; m=(abs(t-s)<0.012); r=np.linalg.norm(v[m]-np.outer(t[m],d),axis=1); r=r[r<0.09]; return np.percentile(r,q) if len(r)>5 else 0.045
total=(L1-0.055)+(L2-cuff/1000); ss=np.linspace(0,total,NL)                                # s along the arm from a hand's breadth under the shoulder to the cuff
rng=np.random.default_rng(seed); V=[]; base1=norm(np.cross(u,ax)); base2=ax
extra=1.115                                                                                # longer than the arm: that is what folds
def point(s):
    e=L1-0.055
    if s<e: return S+u*(0.055+s),u,radius(S,u,L1,0.055+s)
    return E+f0*(s-e),f0,radius(E,f0,L2,s-e)
wa=rng.uniform(0,6.28,4)
for i,s in enumerate(ss):
    c,d,r=point(s); k=np.clip((s-(L1-0.055)+0.05)/0.10,0,1); d=norm(u*(1-k)+f0*k); a=norm(ax-d*(ax@d)); b=np.cross(d,a); tc=(total-s)*1000
    ease=0.021 if s<L1-0.055 else 0.019-0.008*np.clip((s-(L1-0.055))/(L2*0.8),0,1)
    r=max(r,0.034)+ease
    if tc<42: r=(max(radius(E,f0,L2,L2-cuff/1000-0.0),0.028)+0.0085)*(1+0.12*(tc/42)**2)
    ph=np.linspace(0,2*np.pi,NR,endpoint=False); wob=0.0025*(np.sin(2*ph+wa[0]+s*9)+np.sin(3*ph+wa[1]-s*14)*0.7)
    V.append(c+np.outer(np.cos(ph)*(r+wob),a)+np.outer(np.sin(ph)*(r+wob),b))
V=np.array(V).reshape(-1,3)*SC
F=[(i*NR+j,i*NR+(j+1)%NR,(i+1)*NR+(j+1)%NR,(i+1)*NR+j) for i in range(NL-1) for j in range(NR)]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene; sc.frame_start,sc.frame_end=1,96; sc.gravity=tuple(Vector(g*9.81*2.2))
arm=bpy.data.armatures.new("a"); ao=bpy.data.objects.new("a",arm); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; ao.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
def bone(n,h,t,par=None):
    b=arm.edit_bones.new(n); b.head,b.tail=Vector(h*SC),Vector(t*SC); b.parent=par; return b
b1=bone("up",S,E); b2=bone("low",E,W0,b1); b3=bone("cuff",W0-f0*(cuff/1000+0.03),W0,b2); bpy.ops.object.mode_set(mode="POSE")
def key(pb,fr,M):                                                                          # M: world delta of the bone relative to its rest place, in arm space, applied on top of the parent
    pb.matrix_basis=M; pb.keyframe_insert("rotation_quaternion",frame=fr); pb.keyframe_insert("location",frame=fr)
def basis(pb,Rw,tw=np.zeros(3)):
    r=np.array(pb.bone.matrix_local.to_3x3()); M=Matrix((r.T@Rw@r).tolist()).to_4x4(); M.translation=Vector(r.T@(tw*SC)); return M
for pb in ao.pose.bones: pb.rotation_mode="QUATERNION"
low,cf=ao.pose.bones["low"],ao.pose.bones["cuff"]
for fr,a in ((1,0),(6,0),(34,FLEX+22-rest),(46,FLEX-rest-6),(56,FLEX-rest),(96,FLEX-rest)): key(low,fr,basis(low,R(ax,a)))
for fr,k,tw in ((1,0,0),(20,0,0),(44,1.25,1.3),(58,1.0,1.0),(96,1,1)): key(cf,fr,basis(cf,R(f0,twist*tw),-f0*slide/1000*k))
bpy.ops.object.mode_set(mode="OBJECT")
def mesh(n,V,F,groups):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V],[],F); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o)
    for gn,w in groups.items():
        vg=o.vertex_groups.new(name=gn)
        for i in np.flatnonzero(w>1e-4): vg.add([int(i)],float(w[i]),"REPLACE")
    m=o.modifiers.new("arm","ARMATURE"); m.object=ao; return o
# the arm: smooth, two bones
isl=np.array([n.startswith(("lowerarm","hand","wrist","thumb","index","middle","ring","pinky")) for n in H.names]); wl=H.W[:,isl].sum(1); keep=((H.V-S)@u>-0.03); new=np.cumsum(keep)-1
fa=[tuple(int(new[j]) for j in f) for f in H.F if all(keep[j] for j in f)]
body=mesh("arm",H.V[keep]*SC,fa,{"up":1-wl[keep],"low":wl[keep]}); c=body.modifiers.new("c","COLLISION"); body.collision.thickness_outer=0.02; body.collision.cloth_friction=9.0; body.collision.damping=0.6
i=np.repeat(np.arange(NL),NR); s=ss[i]; q=np.clip((s-(L1-0.055)+0.035)/0.07,0,1); q=q*q*(3-2*q); cu=(total-s<0.034).astype(float)
pin=np.where(i<3,1.0,0)+cu; sl=mesh("sleeve",V,F,{"up":(1-q)*(1-cu),"low":q*(1-cu),"cuff":cu,"pin":np.clip(pin,0,1)})
# rest shape longer than the tube, so that it has to fold
me2=sl.data; k=sl.shape_key_add(name="Basis"); k2=sl.shape_key_add(name="long"); cen=[]
for r_ in range(NL): cen.append(V[r_*NR:(r_+1)*NR].mean(0))
cen=np.array(cen); st=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(cen,axis=0),axis=1))]); wide=1.0
P=np.zeros_like(V); loc=np.linspace(0,1,NL)
stretch=np.where((loc>0.05)&(total-ss>0.034),extra,1.0); ln=np.concatenate([[0],np.cumsum(np.diff(st)*0.5*(stretch[1:]+stretch[:-1]))])
for r_ in range(NL):                                                                       # laid out straight: only lengths matter to the solver
    ring=V[r_*NR:(r_+1)*NR]; rad=np.linalg.norm(ring-cen[r_],axis=1); ph=np.linspace(0,2*np.pi,NR,endpoint=False); P[r_*NR:(r_+1)*NR]=np.column_stack([np.cos(ph)*rad,np.sin(ph)*rad,np.full(NR,-ln[r_])])
k2.data.foreach_set("co",P.astype(np.float32).ravel()); k2.value=0
m=sl.modifiers.new("cloth","CLOTH"); t=m.settings; t.quality=7; t.mass=0.55; t.air_damping=1.5; t.tension_stiffness=40; t.compression_stiffness=30; t.shear_stiffness=9; t.bending_stiffness=BEND; t.tension_damping=12; t.compression_damping=12; t.shear_damping=8; t.bending_damping=2.0; t.bending_model='ANGULAR'
t.vertex_group_mass="pin"; t.pin_stiffness=1.0; t.rest_shape_key=k2
cc=m.collision_settings; cc.collision_quality=3; cc.distance_min=0.022; cc.use_self_collision=True; cc.self_distance_min=0.020; cc.self_friction=6.0
m.point_cache.frame_start,m.point_cache.frame_end=1,96
for fr in range(1,97): sc.frame_set(fr)
e=sl.evaluated_get(bpy.context.evaluated_depsgraph_get()); q=e.to_mesh(); X=np.zeros(len(q.vertices)*3); q.vertices.foreach_get("co",X); X=X.reshape(-1,3)/SC; e.to_mesh_clear()
e=body.evaluated_get(bpy.context.evaluated_depsgraph_get()); q=e.to_mesh(); A=np.zeros(len(q.vertices)*3); q.vertices.foreach_get("co",A); A=A.reshape(-1,3)/SC; e.to_mesh_clear()
np.savez("slv/%s.npz"%name,X=X,start=V/SC,F=np.array(F),NR=NR,NL=NL,ss=ss,total=total,arm=A,armF=np.array([f if len(f)==4 else f+(f[-1],) for f in fa]),flex=FLEX,rest=rest,ax=ax,u=u,f0=f0,S=S,E=E,W0=W0,cuff=cuff,slide=slide,twist=twist,long=P/SC)
print(name,"simulated in %.0f s, moved up to %.3f m"%(time.time()-t0,np.linalg.norm(X-V/SC,axis=1).max()),np.isfinite(X).all())
