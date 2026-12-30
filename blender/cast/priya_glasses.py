"""python3 priya_glasses.py : Dr Priya Shah's glasses, a thin rectangular frame of nearly black acetate, and the stud in her left nostril, in the space of her body: the game
hangs them on the head bone (ATDPerson's Helmet). Writes out/priya_glasses.pkl, SM_Priya_Glasses.fbx (slots M_Priya_Glasses and M_Priya_Lens) and tex/T_Priya_Glasses_{BC,N,ORM}.png."""
import sys, os, pickle, numpy as np, bpy
sys.path[:0]=["/home/claude/work/cloth","/home/claude/work/hands","/home/claude/work/props"]; os.chdir("/home/claude/work/cloth")
from charts import *
from body import Body, nrm
from mathutils import Vector
from mathutils.bvhtree import BVHTree
b=Body("/home/claude/work/cast/MH_Priya_Body.fbx","priya"); FACE=BVHTree.FromPolygons([tuple(map(float,v)) for v in b.FV],[tuple(map(int,t)) for t in b.FT])
def eyes():
    old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath="/home/claude/work/cast/MH_Priya_Face.fbx"); new=[o for o in bpy.data.objects if o not in old]; arm=next(o for o in new if o.type=="ARMATURE"); e=[np.array(arm.matrix_world@arm.data.bones[n].head_local) for n in("FACIAL_L_Eye","FACIAL_R_Eye","FACIAL_L_Nostril")]; [bpy.data.objects.remove(o) for o in new]; return e
EL,ER,WING=eyes(); EYE=(EL+ER)/2; PD=abs(EL[0]-ER[0]); at=Atlas(1024,(0.05,0.03,0.02)); print("eyes",EL.round(4),ER.round(4))
ray=lambda x,z: np.array(FACE.ray_cast(Vector((x,-0.4,z)),Vector((0,1,0)))[0])
CX,CZ,DROP=PD/2+0.0036,EYE[2]-0.0040,0.0040; HW,HH=0.0246,0.0158; nose=ray(0.0,CZ+0.004)[1]; brow=min(ray(sx*x,CZ+HH+0.002)[1] for sx in(1,-1) for x in(0.020,0.035,0.050)); PL=min(nose-0.0016,brow-0.0044); TILT=np.radians(6.0); WRAP=np.radians(4.0); print("front of nose",round(nose,4),"of brow",round(brow,4),"-> plane",round(PL,4))
def front(x,z):
    """A point of the frame's plane: x to his left, z up from the lenses' middle; it leans in at the bottom and wraps a little round the face."""
    y=PL+0.0+np.tan(WRAP)*np.maximum(np.abs(x)-0.012,0)*1.0+0.9*np.maximum(np.abs(x)-0.05,0)**2/0.02-np.tan(TILT)*(-z)*-1.0; return np.stack([x,y,CZ+z],-1)
def outline(t,grow=0.0):
    """The lens: a rounded rectangle, a little wider at the brow."""
    e=0.40; c,s=np.cos(t),np.sin(t); x=np.sign(c)*np.abs(c)**e; z=np.sign(s)*np.abs(s)**e; return (HW+grow)*x*(1+0.035*z),(HH+grow)*z
def acetate(P):
    """Tortoiseshell by where a point lies, so that the pattern runs on from piece to piece."""
    def f(P): n1=noise(P/9.0+4); n2=noise(P/3.6+11); k=sstep(-0.25,0.55,n1+0.45*n2); return k
    return f
def skin(seed):
    def paint(a,c):
        f,m,p=specks(a*1.0,c,seed); n=noise(np.stack([a/8.0+seed,c/6.0,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape)+0.5*noise(np.stack([a/3.1+seed,c/3.0,np.zeros_like(a)+3],-1).reshape(-1,3)).reshape(a.shape); k=sstep(-0.35,0.65,n)[...,None]; col=np.float32([0.0088,0.0074,0.0070])*(1-k)+np.float32([0.0240,0.0135,0.0090])*k; cloudy=(np.clip(0.10+0.14*m+0.10*f,0,0.4))[...,None]; col=col*(1-0.25*cloudy)+np.float32([0.040,0.036,0.034])*0.25*cloudy; s=sstep(2.1,2.7,p+0.5*f)*0.25; col=col*(1-s[...,None])+np.float32([0.120,0.092,0.068])*s[...,None]; return col,0.015*p-0.03*s,np.clip(0.42+0.05*m+0.07*f+0.25*s,0.30,0.75),np.ones(a.shape)
    return paint
def sweep(P,N,wide,deep,ch,closed,seg=10,sq=0.55,a0=0.0):
    """A bar along P: N looks out of the frame's front; wide lies across it, deep along N."""
    P=np.asarray(P,float); n=len(P); t=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); N=np.broadcast_to(N,(n,3)); N=N-(N*t).sum(1,keepdims=True)*t; N=N/np.linalg.norm(N,axis=1,keepdims=True); S=np.cross(t,N); g=np.linspace(0,2*np.pi,seg+1); co,si=np.cos(g),np.sin(g); co,si=np.sign(co)*np.abs(co)**sq,np.sign(si)*np.abs(si)**sq
    if closed: P,N,S,t=[np.vstack([q,q[:1]]) for q in(P,N,S,t)]; wide=np.append(np.broadcast_to(wide,n),np.broadcast_to(wide,n)[0]); deep=np.append(np.broadcast_to(deep,n),np.broadcast_to(deep,n)[0])
    R=P[None]+co[:,None,None]*S[None]*(np.ones(len(P))*wide/2)[None,:,None]+si[:,None,None]*N[None]*(np.ones(len(P))*deep/2)[None,:,None]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))])*1000; at.grid(R,(a0+L)[None],(np.linspace(0,14,seg+1))[:,None],ch,outside=np.broadcast_to(P[None],R.shape)); return L[-1]
fr=np.array([0,-1.0,0]); RIM=at.chart(150,14.5,6.2,skin(3.0)); ARM=at.chart(165,14.5,5.8,skin(9.0)); BIT=at.chart(40,14.5,6.2,skin(15.0)); METAL=at.chart(12,12,6.0,lambda a,c: (np.float32([0.32,0.27,0.19])*(1+0.1*specks(a,c,5.0)[0])[...,None],0*a,np.full(a.shape,0.35),np.ones(a.shape)))
T=np.linspace(0,2*np.pi,57)[:-1]; ends=[]
for sg in(1,-1):
    x,z=outline(T,0.0012); P=front(sg*CX+sg*x,z); wide=0.0026+0.0009*np.clip(np.sin(T),0,1); sweep(P,fr,wide,0.0033,RIM,True)
    x0,z0=outline(np.radians(24),0.0026); a=front(np.array([sg*(CX+x0-0.004),sg*(CX+x0+0.0035),sg*(CX+x0+0.0072)]),np.array([z0-0.001,z0+0.0004,z0+0.0002])); a[2]+=[0,0.0035,0]; sweep(np.vstack([a[0],a[0]*0.5+a[1]*0.5,a[1],a[1]*0.4+a[2]*0.6,a[2]]),fr,0.0060,0.0034,BIT,False,sq=0.5); ends.append(a[2])
    for dz in(0.0012,-0.0012): c=a[1]+fr*0.0021+np.array([-sg*0.001,0,dz]); g=np.linspace(0,2*np.pi,9); R=np.array([[c+r*(np.cos(q)*np.array([1.0,0,0])+np.sin(q)*np.array([0,0,1.0]))+fr*h for q in g] for r,h in((0.00085,-0.0004),(0.0008,0.0002),(0.0001,0.0003))]); at.grid(R,6+np.cos(g)[None]*4,6+np.sin(g)[None]*4,METAL,outside=c-fr*0.002)
w=np.linspace(-1,1,13); xb=w*(CX-HW-0.0006); zb=0.0052+0.0036*(1-w*w); P=front(xb,zb); P[:,1]-=0.0006*(1-w*w); sweep(P,fr,0.0031,0.0033,BIT,False)
for sg in(1,-1):
    c=front(np.array([sg*(CX-HW-0.0012)]),np.array([-0.0050]))[0]+np.array([0,0.0030,0]); u=np.linspace(-0.5,0.5,9)*np.pi; g=np.linspace(0,2*np.pi,13); ax=nrm(np.array([sg*0.26,0.0,-1.0])); la=nrm(np.array([sg*0.55,0.83,0.0])); th=np.cross(ax,la); R=np.array([[c+ax*0.0056*np.sin(v)+np.cos(v)*(np.cos(q)*la*0.0040+np.sin(q)*th*0.0016) for q in g] for v in u]); at.grid(R,(g/(2*np.pi)*14+20)[None],np.linspace(1,13,9)[:,None],BIT,outside=c)
half=lambda y: max(np.abs(p[0]) for p in b.FV[(np.abs(b.FV[:,1]-y)<0.007)&(np.abs(b.FV[:,2]-EAR[2])<0.010)&(np.abs(b.FV[:,0])<0.0752)]); EAR=np.array([0.0736,0.0080,EYE[2]+0.0098])
for sg,e in zip((1,-1),ends):
    ys=np.linspace(e[1],EAR[1],9); k=(ys-ys[0])/(ys[-1]-ys[0]); xs=[abs(e[0])]
    for y in ys[1:]: xs.append(max(half(y)+0.0026,abs(e[0])-0.002) if y>-0.085 else abs(e[0])+0.0006)
    xs=np.array(xs); xs=np.convolve(np.concatenate([xs[:1],xs,xs[-1:]]),[0.25,0.5,0.25],"valid"); zs=e[2]+(EAR[2]-e[2])*k**1.1; P=[np.array([sg*x,y,z]) for x,y,z in zip(xs,ys,zs)]; x1=xs[-1]; P+=[np.array([sg*(x1+0.0008),EAR[1]+0.009,EAR[2]-0.0016]),np.array([sg*(x1+0.0010),EAR[1]+0.0165,EAR[2]-0.0075]),np.array([sg*(x1+0.0004),EAR[1]+0.0215,EAR[2]-0.0165]),np.array([sg*(x1-0.0010),EAR[1]+0.0245,EAR[2]-0.0270])]; P=np.array(P); m=len(P); q=np.linspace(0,1,m); from_=np.linspace(0,1,34); P=np.stack([np.interp(from_,q,P[:,i]) for i in range(3)],1)
    for _ in range(2): P[1:-1]=0.5*P[1:-1]+0.25*(P[:-2]+P[2:])
    sweep(P,np.array([sg*1.0,0,0]),np.interp(from_,[0,0.10,0.45,0.75,0.95,1],[0.0062,0.0050,0.0040,0.0040,0.0052,0.0026]),np.interp(from_,[0,0.1,1],[0.0031,0.0026,0.0024]),ARM,False,sq=0.6)
STUD=at.chart(14,14,12.0,lambda a,c: (np.float32([0.62,0.45,0.20])*(1+0.05*specks(a,c,7.0)[0])[...,None],0*a,np.full(a.shape,0.24)+0.03*specks(a,c,7.0)[2],np.ones(a.shape),np.ones(a.shape)))
o=np.array(FACE.ray_cast(Vector((0.055,-0.150,WING[2]+0.0030)),Vector(tuple(nrm(np.array([WING[0]+0.0012,WING[1]+0.004,WING[2]+0.0030])-np.array([0.055,-0.150,WING[2]+0.0030])))))[0]); n_=np.array(FACE.find_nearest(Vector(tuple(map(float,o))))[1]); n_=n_ if n_[1]<0 else -n_; e1=nrm(np.cross(n_,np.array([0,0,1.0]))); e2=np.cross(n_,e1); g=np.linspace(0,2*np.pi,17); prof=[(0.00125,-0.0004),(0.00125,0.0002),(0.00112,0.0006),(0.00080,0.0010),(0.00040,0.00120),(0.00001,0.00126)]; R=np.array([[o+(e1*np.cos(q)+e2*np.sin(q))*r+n_*h for q in g] for r,h in prof]); at.grid(R,7+np.cos(g)[None]*np.linspace(6,0.1,6)[:,None],7+np.sin(g)[None]*np.linspace(6,0.1,6)[:,None],STUD,outside=o-n_*0.002); print("stud at",o.round(4),"looks",n_.round(2))
used=at.bake("Priya_Glasses"); P=[dict(p,mat=0) for p in at.out()]; LENS=[]
for sg in(1,-1):
    rows=[]
    for r in(1.0,0.8,0.55,0.28,0.001): x,z=outline(np.append(T,T[0]),0.0006); q=front(sg*CX+sg*x*r,z*r); q[:,1]-=0.0014*(1-r*r)+0.0002; rows.append(q)
    R=np.array(rows); m,n=R.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); q=(i*n+j).ravel(); t=np.concatenate([np.stack([q,q+1,q+n+1],1),np.stack([q,q+n+1,q+n],1)]); V=R.reshape(-1,3); t=t[np.linalg.norm(cross(V,t),axis=1)>1e-13]; t=t[:,::-1] if cross(V,t)[:,1].sum()>0 else t; uv=np.stack([(V[:,0]-sg*CX)/0.06+0.5,(V[:,2]-CZ)/0.06+0.5],-1); LENS.append(dict(V=V,T=t,UV=uv[t],W=None,mat=1))
P+=LENS; Vm=np.vstack([p["V"] for p in P if p["mat"]==0]); deep=[]
for v in Vm:
    h=FACE.find_nearest(Vector(tuple(map(float,v)))); s=(np.array(v)-np.array(h[0]))@np.array(h[1]); deep.append(s)
deep=np.array(deep); print("frame points",len(Vm),"under the skin by more than 0.5 mm:",int((deep<-0.0005).sum()),"deepest %.1f mm"%(deep.min()*1000),"at",Vm[deep.argmin()].round(3))
pickle.dump(dict(parts=[p for p in P if p["mat"]==0],lens=LENS,name="Priya_Glasses"),open("out/priya_glasses.pkl","wb"),protocol=4)
def export(name,P,mats,path):
    import bmesh
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    n=np.cumsum([0]+[len(p["V"]) for p in P]); V=np.vstack([p["V"] for p in P]); T=np.vstack([p["T"]+k for p,k in zip(P,n)]); U=np.concatenate([p["UV"] for p in P]); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],T.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",np.concatenate([np.full(len(p["T"]),p["mat"]) for p in P]).astype(np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(T),bool)); [me.materials.append(bpy.data.materials.new(m)) for m in mats]
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-7); bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,use_mesh_modifiers=True); print(name,"tris",len(T),"atlas used to",used,"box",V.min(0).round(4),V.max(0).round(4))
export("SM_Priya_Glasses",P,["M_Priya_Glasses","M_Priya_Lens"],"out/SM_Priya_Glasses.fbx")
