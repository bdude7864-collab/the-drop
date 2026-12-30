"""python3 export_kit.py <cache> <body.fbx> <SKM_Name> garment... : finished garments -> out/<SKM_Name>.fbx, one mesh on the MetaHuman's own main bones,
one material slot M_<Garment name> each. It follows the body through a leader pose."""
import sys, os, pickle, numpy as np, bpy
from dress import MAIN
sys.path.insert(0,"/home/claude/work/hands")
from rigdata import load
A=sys.argv; cache,src,name=A[1:4]; H=load(src,"../cloth/%s_hands"%cache)                       # the body's own hands go with the clothes, the body itself is not drawn
def hands():
    V=H["V"]; jo=[H["bones"]["hand_l"]["head"],H["bones"]["hand_r"]["head"]]; el=[H["bones"]["lowerarm_l"]["head"],H["bones"]["lowerarm_r"]["head"]]; keep=np.zeros(len(V),bool)
    if "glove_l" in A[4:]: jo,el=jo[1:],el[1:]                                                # a glove on the left hand only: the bare right one comes along
    for j,e in zip(jo,el): f=(j-e)/np.linalg.norm(j-e); q=V-j; keep|=(np.linalg.norm(q,axis=1)<0.24)&(q@f>-0.085)
    if "sweat" in A[4:]:                                                                      # her sleeves are pushed up: the forearms are bare to the elbow
        for j,e in zip(jo,el): L=np.linalg.norm(j-e); f=(j-e)/L; q=V-j; a=q@f; keep|=(a>-(L-0.020))&(a<0.02)&(np.linalg.norm(q-np.outer(a,f),axis=1)<0.075)
    if "cardigan" in A[4:]:                                                                  # her neckline lies lower than the skin of the head's mesh reaches
        D=pickle.load(open("out/%s_cardigan.pkl"%cache,"rb")); r_=min((p["V"] for p in D["parts"][1:]),key=lambda v: abs(v[:,0].mean())-v[:,2].mean()); keep|=(V[:,2]>r_[:,2].min()-0.05)&(np.abs(V[:,0])<0.13)&(V[:,1]<0.0); chest=keep&(np.abs(V[:,0])<0.16)
    chest=chest if "cardigan" in A[4:] else np.zeros(len(V),bool)
    def main(w):                                                                             # the chest follows the big bones only
        o={}
        for n,x in w:
            while n is not None and n not in MAIN: n=H["bones"][n]["parent"]
            o[n or "pelvis"]=o.get(n or "pelvis",0)+x
        return list(o.items())
    k=[i for i,f in enumerate(H["F"]) if all(keep[v] for v in f)]; u=np.unique([v for i in k for v in H["F"][i]]); r=-np.ones(len(V),int); r[u]=np.arange(len(u)); T=[];UV=[]
    for i in k:
        f=H["F"][i]; c=H["UV"][i]
        for q in range(1,len(f)-1): T.append([r[f[0]],r[f[q]],r[f[q+1]]]); UV.append([c[0],c[q],c[q+1]])
    return V[u],np.array(T),np.array(UV,float),[main(H["W"][i]) if chest[i] else H["W"][i] for i in u]
GLOVED="gloves" in A[4:] or os.environ.get("TD_NOHANDS")=="1"; HV,HT,HU,HW=(np.zeros((0,3)),np.zeros((0,3),int),np.zeros((0,3,2)),[]) if GLOVED else hands(); HB=sorted({n for w in HW for n,x in w if x>1e-3}); print("hands",len(HT),"tris",len(HB),"bones"); Ds=[pickle.load(open("out/%s_%s.pkl"%(cache,g),"rb")) for g in A[4:]]
def unturn(p):
    """Making a mesh coarser now and then turns a small face over: seen from outside it is a dark spot. Such a face is turned back."""
    V=np.asarray(p["V"]); T=np.asarray(p["T"]).copy(); U=np.asarray(p["UV"]).copy(); r=np.unique(np.round(V*1e5).astype(np.int64),axis=0,return_inverse=True)[1].ravel(); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N=np.zeros((r.max()+1,3)); [np.add.at(N,r[T[:,k]],n) for k in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); u=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); bad=(u*N[r[T]].mean(1)).sum(1)<-0.25; T[bad]=T[bad][:,::-1]
    if U.ndim==3: U[bad]=U[bad][:,::-1]
    p["T"],p["UV"]=T,U; return int(bad.sum())
sys.path[:0]=[q for q in ("/home/claude/work/tools",os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","tools")) if os.path.exists(os.path.join(q,"insideout.py"))]
from insideout import outwards
def face_out(p):
    """The engine draws a face from its front only, Blender from both sides: a closed part that was made inside out looks right until it stands in the game. Such parts are turned round, their pictures with them."""
    T,U=np.asarray(p["T"]),np.asarray(p["UV"]).copy(); t,n=outwards(np.asarray(p["V"],float),T) if len(T) else (T,0)
    if n: f=(t!=T).any(1); U[f]=U[f][:,::-1]; p["T"],p["UV"]=t,U
    return n
turned={g:sum(face_out(p) for p in D["parts"]) for g,D in zip(A[4:],Ds) if D["name"]!="Skin"}; print("parts that looked inwards, turned round (put it right where they are made):",{g:n for g,n in turned.items() if n} or "none")
print("faces turned back",[(g,sum(unturn(p) for p in D["parts"][:1])) for g,D in zip(A[4:],Ds) if cache=="priya" and g in("rainshell","fieldvest","fieldpants","ankle","pack")])
HB=sorted(set(HB)|{n for D in Ds for n in D["names"] if n not in MAIN})                       # finger bones that come with the gloves
for g,D in zip(A[4:],Ds):                                                                      # what a long coat hides of the trousers would only come through it
    if g=="trousers" and "coat" in A[4:]:
        top=min(p["V"][:,2].min() for p in Ds[A[4:].index("coat")]["parts"])+0.085
        for p in D["parts"]: k=p["V"][np.asarray(p["T"])][:,:,2].min(1)<top; p["T"],p["UV"]=np.asarray(p["T"])[k],np.asarray(p["UV"])[k]
        print("trousers end at %.3f"%top)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=src,automatic_bone_orientation=False,ignore_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); body=max((o for o in bpy.data.objects if o.type=="MESH"),key=lambda o:len(o.data.vertices)); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode="EDIT"); eb=arm.data.edit_bones
WANT=set(MAIN)|set(HB)
for n in HB:
    b=eb[n].parent
    while b is not None: WANT.add(b.name); b=b.parent
for b in eb: b.use_connect=False
for b in list(eb):
    if b.name in WANT:
        p=b.parent
        while p is not None and p.name not in WANT: p=p.parent
        b.parent=p
for n in [b.name for b in eb if b.name not in WANT]: eb.remove(eb[n])
bpy.ops.object.mode_set(mode="OBJECT"); mw=body.matrix_world.copy(); par=body.parent; pinv=body.matrix_parent_inverse.copy(); mb=body.matrix_basis.copy()
for o in [o for o in bpy.data.objects if o.type=="MESH"]: bpy.data.objects.remove(o)
inv=np.array(mw.inverted()); names=list(Ds[0]["names"]); V=[];T=[];U=[];M=[];W=[];n=0
for i,D in enumerate(Ds):
    at=[names.index(x) if x in names else (names.append(x) or len(names)-1) for x in D["names"]]
    for p in D["parts"]: V.append(p["V"]); T.append(np.asarray(p["T"])+n); U.append(np.asarray(p["UV"])); M.append(np.full(len(p["T"]),i)); q=np.zeros((len(p["V"]),len(names))); q[:,at]=p["W"]; W.append(q); n+=len(p["V"])
n0=n
names=names+[n for n in HB if n not in names]; W=[np.hstack([w,np.zeros((len(w),len(names)-w.shape[1]))]) for w in W]; ix={n:i for i,n in enumerate(names)}; w=np.zeros((len(HV),len(names)))
for i,q in enumerate(HW):
    for n,x in q: w[i,ix[n]]+=x
V.append(HV); T.append((HT+n0).reshape(-1,3)); U.append(HU.reshape(-1,3,2)); M.append(np.full(len(HT),len(Ds))); W.append(w)
V,T,U,M,W=np.vstack(V),np.vstack(T),np.concatenate(U),np.concatenate(M),np.vstack(W); o=np.argsort(-W,1)[:,:4]; k=np.zeros_like(W); np.put_along_axis(k,o,np.take_along_axis(W,o,1),1); k/=np.maximum(k.sum(1,keepdims=True),1e-9)
L=V@inv[:3,:3].T+inv[:3,3]; me=bpy.data.meshes.new(name); me.from_pydata(L.tolist(),[],T.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",M.astype(np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(T),bool))
for D in Ds: me.materials.append(bpy.data.materials.new("M_"+D["name"]))
(None if GLOVED else me.materials.append(bpy.data.materials.new("M_Skin")))
ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); ob.parent=par; ob.matrix_parent_inverse=pinv; ob.matrix_basis=mb; bpy.context.view_layer.update()
for i,nm in enumerate(names):
    j=np.flatnonzero(k[:,i]>1e-3)
    if len(j): g=ob.vertex_groups.new(name=nm); [g.add([int(q)],float(k[q,i]),"REPLACE") for q in j]
md=ob.modifiers.new("Armature","ARMATURE"); md.object=arm; me.validate(); bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active=arm; f="/home/claude/work/cloth/out/%s.fbx"%name
bpy.ops.export_scene.fbx(filepath=f,use_selection=True,object_types={"ARMATURE","MESH"},add_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X",armature_nodetype="LIMBNODE",bake_anim=False,use_armature_deform_only=False,mesh_smooth_type="OFF",apply_unit_scale=True)
print(name,"tris",len(T),"points",len(V),"bones",len(arm.data.bones),[m.name for m in me.materials],"MB",round(os.path.getsize(f)/1e6,1),"z",V[:,2].min().round(3),V[:,2].max().round(3))
