"""python3 okafor_bags.py <body.fbx> : the two carrier bags over Mr Okafor's slippers, as cloth: film that is a tenth too large, gathered by its handles round the
ankle, let fall on a slipper and a cellar floor. Writes out/okafor_bags.npz for dress.py (garment "bags") and out/okafor_slippers.npz, the shoe inside, for the
tartan that shows through where the film lies on it."""
import sys, numpy as np, bpy
from shell import *
from body import noise
SRC=sys.argv[1]; b=Body(SRC,"okafor"); TIE=0.138; FLOOR=-0.0135
v,F,keep,*_=boots(b,0.075); z=v[:,2]; v[:,2]=np.where(z<0,np.maximum(z*0.6,-0.0115),np.where(z>0.03,0.03+(z-0.03)*0.86,z))                 # a slipper: the boot's last with a thin sole and a lower toe
SV,SF=v,F; np.savez("out/okafor_slippers.npz",V=SV,T=np.array([t for f in SF for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else (f,))]))
q=np.load("out/okafor_flannels.npz",allow_pickle=True)["X"]; vols=[]; ST=np.array([t for f in SF for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else (f,))]); SN=vnormals(SV,ST); SN=SN if (SN*(SV-SV.mean(0))).sum()>0 else -SN
vols.append((SV+SN*(0.0200+0.0080*noise(SV*1000/60.0+3))[:,None],SF)); info={}; n=56; g=np.linspace(0,2*np.pi,n,endpoint=False)
for sd,sg in(("l",1),("r",-1)):
    p=q[(q[:,0]*sg>0)&(np.abs(q[:,2]-TIE)<0.008)][:,:2]; c1=p.mean(0); r1=np.percentile(np.linalg.norm(p-c1,axis=1),70)+0.0010; s=SV[(SV[:,0]*sg>0)&(np.abs(SV[:,2]-0.062)<0.006)][:,:2]; a=np.arctan2(s[:,1]-s.mean(0)[1],s[:,0]-s.mean(0)[0]); c0=s.mean(0); rad=np.linalg.norm(s-c0,axis=1); r0=np.array([rad[np.abs((a-t+np.pi)%(2*np.pi)-np.pi)<0.25].max(initial=0.05) for t in g])+0.012; rows=[]
    for k in np.linspace(0,1,9): e=k*k*(3-2*k); zz=0.050+(TIE+0.020-0.050)*k; e2=np.clip((zz-0.062)/(TIE-0.066),0,1); e2=e2*e2*(3-2*e2); c=c0*(1-e2)+c1*e2; r=r0*(1-e2)+r1*e2; rows.append(np.column_stack([c[0]+np.cos(g)*r,c[1]+np.sin(g)*r,np.full(n,zz)]))
    vols.append((np.vstack(rows),[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(8) for j in range(n)]+[tuple(range(n))[::-1],tuple(range(8*n,9*n))])); info[sd]=(c1,r1)
v,F=voxels(vols,0.0072,6); v[:,2]=np.maximum(v[:,2],FLOOR+0.0008); keep=v[:,2]<TIE+0.002; F=[f for f in F if all(keep[i] for i in f)]; use=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[use]=np.arange(len(use)); F=[tuple(r[i] for i in f) for f in F]; v=v[use]; pin=v[:,2]>TIE-0.0055
rest=v.copy()
for sg in(1,-1): m=v[:,0]*sg>0; c=np.append(v[m].mean(0)[:2],FLOOR); rest[m]=c+(v[m]-c)*[1.26,1.15,1.40]
clear(); sc=bpy.context.scene; FR=int(sys.argv[2]) if len(sys.argv)>2 else 70; sc.frame_start,sc.frame_end=1,FR; sc.gravity=(0,0,-9.81*1.6)
leg=b.V[(b.V[:,2]<0.40)&~b.arm]; o=obj("slipper",SV*SC,SF); o.modifiers.new("c","COLLISION"); o.collision.thickness_outer=0.012; o.collision.cloth_friction=16.0; o.collision.damping=0.8
f=obj("floor",[(-5,-5,FLOOR*SC-0.01),(5,-5,FLOOR*SC-0.01),(5,5,FLOOR*SC-0.01),(-5,5,FLOOR*SC-0.01)],[(0,1,2,3)]); f.modifiers.new("c","COLLISION"); f.collision.thickness_outer=0.010; f.collision.cloth_friction=20.0
o=obj("film",v*SC,F); o.shape_key_add(name="Basis"); k2=o.shape_key_add(name="rest"); k2.data.foreach_set("co",(rest*SC).astype(np.float32).ravel()); k2.value=0; vg=o.vertex_groups.new(name="pin"); [vg.add([int(i)],1.0,"REPLACE") for i in np.flatnonzero(pin)]
m=o.modifiers.new("cloth","CLOTH"); t=m.settings; t.quality=5; t.mass=0.12; t.air_damping=1.5; t.tension_stiffness=60; t.compression_stiffness=30; t.shear_stiffness=30; t.bending_stiffness=6.0; t.tension_damping=8; t.compression_damping=8; t.shear_damping=8; t.bending_damping=0.5; t.bending_model="ANGULAR"; t.vertex_group_mass="pin"; t.pin_stiffness=1.0; t.rest_shape_key=k2
cc=m.collision_settings; cc.collision_quality=2; cc.distance_min=0.010; cc.use_self_collision=True; cc.self_distance_min=0.012; cc.self_friction=6.0; m.point_cache.frame_start,m.point_cache.frame_end=1,FR
for i in range(1,FR+1): sc.frame_set(i)
X,_=grab(o); X/=SC; fa=np.array([f if len(f)==4 else tuple(f)+(f[-1],) for f in F]); print("film",len(v),"points, moved",np.linalg.norm(X-v,axis=1).mean().round(4),np.linalg.norm(X-v,axis=1).max().round(4),"z",X[:,2].min().round(4),X[:,2].max().round(4)); np.savez("out/okafor_bags.npz",X=X,start=v,rest=rest,F=fa,arm=np.zeros(len(v),bool),s=np.zeros(len(v)),bv=b.V,bf=b.T,info=np.array([dict(top=TIE,floor=FLOOR,tie=info)],dtype=object))
