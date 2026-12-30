"""python3 looter_tools.py : what the looter works with, and where it sits. A copper pipe in his left hand and a hacksaw in his right one, both modelled in the
space of his standing body (hung on hand_l and hand_r), their texture T_Looter_Tools_*.png, and the places of pistol and lamp for TDLooter.cpp."""
import sys, os, numpy as np
HERE="/home/claude/work/cast/"; sys.argv=["idle.py",HERE+"MH_Looter_Body.fbx","looter_work","/tmp/none.fbx"]; sys.path.insert(0,HERE); sys.path.insert(0,"/home/claude/work/hands"); import idle
from idle import nz, H; import bpy, cv2; os.chdir("/home/claude/work/cloth")
R,G,T,mv=idle.solve(3.0*16/18); w=idle.work(); print("stroke at that moment %.3f"%idle.stroke(3.0*16/18)); parts={"Pipe":[],"Saw":[]}
back=lambda n,p: (np.asarray(p)-T[n])@G[n]                                                  # from the kneeling man to the standing one
def tube(P,r,k,to,bone,seg=14,cap=True,rough=0.0,seed=1):
    P=np.asarray(P,float); r=np.broadcast_to(np.asarray(r,float),(len(P),)); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); a=np.cross(t[0],[0.31,0.77,0.55]); a/=np.linalg.norm(a); A=[a]
    for i in range(1,len(P)): a=A[-1]-(A[-1]@t[i])*t[i]; A.append(a/np.linalg.norm(a))
    A=np.array(A); D=np.cross(t,A); g=np.linspace(0,2*np.pi,seg+1); V=P[:,None]+r[:,None,None]*(np.cos(g)[None,:,None]*A[:,None]+np.sin(g)[None,:,None]*D[:,None]); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); m,n=V.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); q=(i*n+j).ravel(); F=np.concatenate([np.stack([q,q+1,q+n+1],1),np.stack([q,q+n+1,q+n],1)]); uv=np.stack(np.broadcast_arrays(k+(g/(2*np.pi)-0.5)[None]*0.2,(L/0.12)[:,None]),-1).reshape(-1,2); V=V.reshape(-1,3); f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); mid=np.repeat(P,n,0)
    if (f*(V[F].mean(1)-mid[F].mean(1))).sum()<0: F=F[:,::-1]
    U=uv[F]
    if cap:
        for e in(0,m-1):
            c=len(V); V=np.vstack([V,P[e]]); ring=e*n+np.arange(n-1); f_=np.stack([np.full(n-1,c),ring,ring+1],1); no=np.cross(V[f_[0,1]]-V[c],V[f_[0,2]]-V[c]); f_=f_ if no@(P[e]-P[1 if e==0 else m-2])>0 else f_[:,::-1]; F=np.vstack([F,f_]); U=np.concatenate([U,np.stack([np.full((n-1,3),k),np.tile([0.0,0.05,0.05],(n-1,1))],-1)])
    parts[to].append((back(bone,V),F,U))
def slab(c,M,r,k,to,bone):
    s=np.array([(x,y,z) for x in(-1,1) for y in(-1,1) for z in(-1,1)],float); V=c+(s*r)@np.asarray(M).T; Q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; F=[];U=[]; VV=[]
    for q in Q:
        i=len(VV); VV+= [V[a] for a in q]; no=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]); o=(0,1,2,3) if no@(V[list(q)].mean(0)-c)>0 else (3,2,1,0); a=[i+x for x in o]; F+= [(a[0],a[1],a[2]),(a[0],a[2],a[3])]; e=np.array([[k-0.09,0],[k+0.09,0],[k+0.09,0.5],[k-0.09,0.5]]); U+= [e[[0,1,2]],e[[0,2,3]]]
    parts[to].append((back(bone,np.array(VV)),np.array(F),np.array(U)))
# u strips: 0.125 copper, 0.375 steel, 0.625 red paint, 0.875 grip
p0,p1=w["held"]-w["pipe"]*0.46,w["cut"]+w["pipe"]*0.17; n=26; s=np.linspace(0,1,n)[:,None]; bend=np.array([0,0,1.0])*0.010*np.sin(np.pi*s); old=p0*(1-s)+p1*s+bend-np.array([0,0,1.0])*0.010*np.sin(np.pi*np.clip((np.linalg.norm(w["cut"]-p0)/np.linalg.norm(p1-p0)),0,1)); tube(old,0.0111+0.0002*np.sin(np.arange(n)*1.7),0.125,"Pipe","hand_l",18); tube([p0-w["pipe"]*0.004,p0+w["pipe"]*0.030],0.0132,0.125,"Pipe","hand_l",18)      # a soldered sleeve at its end
X,Z=w["along"],w["up"]; Y=np.cross(Z,X); g=w["grip"]; at=lambda x,z,y=0.0: g+X*x+Z*z+Y*y; bz=-0.030+0.0105                                                    # the blade's teeth stand on the pipe
arc=lambda c,r,a0,a1,k=7: [(c[0]+r*np.cos(a),c[1]+r*np.sin(a)) for a in np.radians(np.linspace(a0,a1,k))]
fr=[(0.030,0.012),(0.034,0.050)]+arc((0.052,0.066),0.018,180,90)+[(0.12,0.084),(0.24,0.084)]+arc((0.340,0.066),0.018,90,0)+[(0.358,0.030),(0.358,bz-0.004)]; tube([at(a,b) for a,b in fr],0.0062,0.625,"Saw","hand_r",12)
M=np.column_stack([X,Y,Z]); slab(at(0.195,bz),M,(0.158,0.0004,0.0062),0.375,"Saw","hand_r"); [tube([at(x,bz,-0.010),at(x,bz,0.010)],0.0045,0.375,"Saw","hand_r",10) for x in(0.041,0.349)]; tube([at(0.349,bz),at(0.372,bz)],0.0036,0.375,"Saw","hand_r",10); tube([at(0.372,bz,-0.014),at(0.372,bz,0.014)],0.0048,0.375,"Saw","hand_r",10)
gr=np.linspace(0,1,12); tube([at(0.012-0.030*(1-q)**1.0+0.006*np.sin(q*np.pi),-0.062+0.104*q) for q in gr],0.0150+0.0022*np.sin(gr*np.pi)-0.0015*np.cos(gr*4*np.pi),0.875,"Saw","hand_r",16); tube([at(0.012,0.040),at(0.034,0.030)],0.0105,0.875,"Saw","hand_r",14); tube([at(-0.012,-0.052),at(0.028,-0.040),at(0.040,-0.016),at(0.040,0.010)],0.0050,0.875,"Saw","hand_r",10)
# ------------------------------------------------ texture
exec(open(HERE+"looter_head.py").read().split("# ------------------------------------------------ textures\n")[1].split("n=1024; vv,uu")[0]); from glove_tex import srgb
n=1024; vv,uu=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); big,mid,fin=field(n,170,1),field(n,44,2),field(n,6,3); z=np.floor(uu*4).astype(int); base=np.float32([[0.235,0.098,0.052],[0.200,0.195,0.185],[0.175,0.017,0.012],[0.026,0.024,0.022]])[z]; ro=np.float32([0.58,0.55,0.62,0.80])[z]+0.07*mid+0.02*fin
ox=np.clip(0.35+0.40*mid+0.25*big,0,1)[...,None]*(z==0)[...,None]; base=base*(1-0.62*ox)+np.float32([0.055,0.030,0.020])*0.62*ox; ver=np.clip(big*0.8+mid*0.6-1.15,0,0.7)[...,None]*(z==0)[...,None]; base=base*(1-ver)+np.float32([0.075,0.150,0.110])*ver; rust=np.clip(mid*0.8+fin*0.35-0.6,0,0.8)[...,None]*((z==1)|(z==2))[...,None]; base=base*(1-rust)+np.float32([0.105,0.040,0.017])*rust; chip=((field(n,5,15,2)>1.75)&(z==2))[...,None]; base=np.where(chip,np.float32([0.20,0.19,0.18])*(1+0.1*fin[...,None]),base); dst=np.clip(0.14+0.16*big+0.14*fin,0,0.45)[...,None]; base=base*(1-dst)+np.float32([0.22,0.19,0.155])*dst
save("Looter_Tools",base,np.clip(ro+0.12*dst[...,0]+0.15*rust[...,0]+0.15*ox[...,0],0.42,0.96),0.05*fin+0.06*mid*(z==0)-0.10*chip[...,0],np.ones((n,n),np.float32),0.2)
# ------------------------------------------------ out
for k,P in parts.items():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    V=np.vstack([p[0] for p in P]); c=np.cumsum([0]+[len(p[0]) for p in P]); F=np.vstack([p[1]+a for p,a in zip(P,c)]); U=np.concatenate([p[2] for p in P]); me=bpy.data.meshes.new("SM_Looter_"+k); me.from_pydata(V.tolist(),[],F.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth",[True]*len(F)); me.materials.append(bpy.data.materials.new("M_Looter_Tools")); me.validate(); ob=bpy.data.objects.new("SM_Looter_"+k,me); bpy.context.scene.collection.objects.link(ob); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=HERE+"out/SM_Looter_%s.fbx"%k,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,path_mode="STRIP"); print("SM_Looter_"+k,"tris",len(F),"from",V.min(0).round(3),"to",V.max(0).round(3))
import pickle; pickle.dump(parts,open(HERE+"looter_tools.pkl","wb"))
h=H("hand_r"); F0=nz(H("middle_01_r")-h); T0=H("index_01_r")-H("pinky_01_r"); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(H("index_03_r")-H("index_01_r"))>0 else -P0; o=h+F0*0.078+P0*0.028-T0*0.004; rake=np.radians(8); fw=nz(F0*np.cos(rake)-T0*np.sin(rake)); up=nz(T0*np.cos(rake)+F0*np.sin(rake))
ue=lambda v,k=1.0: "(%.3ff, %.3ff, %.3ff)"%(v[0]*k,-v[1]*k,v[2]*k); print("LooterGunAt",ue(o,100),"LooterGunForward",ue(fw),"LooterGunUp",ue(up))
