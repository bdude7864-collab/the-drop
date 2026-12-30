"""python3 helmet.py <Name> <cache> white|yellow z0 y0 tilt : a fire helmet from the rescue props, fitted on that head: visor off, neck curtain hanging, chin strap.
Writes SM_Fire_Helmet_<Name>.fbx in the body's own space (feet at zero), so it only has to be hung on the head bone."""
import sys, os, numpy as np, bpy, bmesh
from mathutils import Matrix
from scipy.spatial import ConvexHull
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); A=sys.argv; NAME,CACHE,KIND=A[1:4]; z0,y0,tilt=map(float,A[4:7])
os.chdir("/home/claude/work/cloth"); from body import Body; b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%NAME,CACHE); os.chdir("/home/claude/work/cast")
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath="helmets/SM_Rescue_Helmets.fbx"); o=[x for x in bpy.data.objects if x.type=="MESH"][0]; me=o.data; me.transform(o.matrix_world); o.parent=None; o.matrix_world=Matrix.Identity(4)
at={"white":((0.02,-0.235),100),"yellow":((-0.19,0.07),-35)}[KIND]; bm=bmesh.new(); bm.from_mesh(me); uv=bm.loops.layers.uv.active; bm.verts.ensure_lookup_table(); parts=[]; seen=set(); C=np.array([[-0.19,0.07],[0.18,0.10],[0.02,-0.235]])
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; seen.add(v.index); q=[]
    while st:
        a=st.pop(); q.append(a)
        for e in a.link_edges:
            c=e.other_vert(a)
            if c.index not in seen: seen.add(c.index); st.append(c)
    parts.append(q)
me_=C[np.linalg.norm(C-np.array(at[0]),axis=1).argmin()]; X=np.array(Matrix.Rotation(np.radians(at[1]),4,"Z")@Matrix.Translation((-me_[0],-me_[1],-0.044))); drop=[]; curtain=None; black=None
for q in parts:
    p=np.array([v.co for v in q]); own=np.linalg.norm(C-p.mean(0)[:2],axis=1).argmin()==np.linalg.norm(C-me_,axis=1).argmin()
    if not own: drop+=q; continue
    w=p@X[:3,:3].T+X[:3,3]
    for v,x in zip(q,w): v.co=x
    lo,hi=w.min(0),w.max(0)
    if lo[0]>0.03 and hi[2]<0.035 and hi[1]-lo[1]>0.18: drop+=q                                       # the visor and its lip
    elif hi[0]<-0.05 and hi[2]<-0.02 and lo[1]<-0.12: curtain=q
    elif len(q)==55: black=np.mean([l[uv].uv for v in q for l in v.link_loops],0)
rim=lambda a: np.array([0.143*np.cos(a),0.116*np.sin(a)])
cp=np.array([v.co for v in curtain]); ca=np.arctan2(cp[:,1]/0.116,cp[:,0]/0.143); cd=np.array([max(np.linalg.norm(p[:2])-np.linalg.norm(rim(a)),0.0) for p,a in zip(cp,ca)]); near=np.abs((ca[:,None]-ca[None]+np.pi)%(2*np.pi)-np.pi)<0.14; cd=np.clip(cd/np.maximum((near*cd[None]).max(1),1e-4)/0.9,0,1)*0.045
cd=np.array([0.045 if d>0.045*0.55 and any(e.is_boundary for e in v.link_edges) else min(d,0.0445) for v,d in zip(curtain,cd)])            # a sewn hem is one straight line
for v,p,a,d in zip(curtain,cp,ca,cd):                                                                # it lay spread on the table; on a head it hangs
    r=rim(a); n=r/np.linalg.norm(r); wave=0.004*np.sin(a*13); q=r+n*(-0.004+0.10*d+wave*d/0.05); v.co=(q[0],q[1],-0.034-2.15*d)
bmesh.ops.delete(bm,geom=drop,context="VERTS"); bm.to_mesh(me); bm.free(); M=Matrix.Translation((0,y0,z0))@Matrix.Rotation(np.radians(tilt),4,"X")@Matrix.Rotation(np.radians(-90),4,"Z"); me.transform(M); M=np.array(M)
# chin strap: from behind the brow on one side, close to the cheek, under the jaw, up the other side
s=np.array([[0.012,sg*0.1125,-0.022] for sg in(1,-1)])@M[:3,:3].T+M[:3,3]; F=b.FV; ch=F[(np.abs(F[:,0])<0.012)&(F[:,2]>b.h("head")[2]-0.09)&(F[:,2]<b.h("head")[2]+0.01)&(F[:,1]<b.h("head")[1]-0.03)]; ch=ch[ch[:,1]<ch[:,1].min()+0.050]; low=ch[ch[:,2].argmin()]; mid=s.mean(0); u=np.array([1.0,0,0]); d=low+np.array([0,0.018,0])-mid; d[0]=0; L=np.linalg.norm(d); d/=L; n=np.cross(u,d); q=F-mid; m=(np.abs(q@n)<0.006)&(q@d>-0.02)&(np.abs(q@u)<0.12)&(q@d<L+0.03); P=np.column_stack([q[m]@u,q[m]@d]); P=np.vstack([P,[(s[0]-mid)@u,0],[(s[1]-mid)@u,0]]); h=ConvexHull(P); H=P[h.vertices]; H=H[H[:,1]>-0.001]; H=H[np.argsort(-np.arctan2(H[:,1],H[:,0]))]; H=H[::-1] if H[0][0]<0 else H; k=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(H,axis=0),axis=1))]); t=np.linspace(0,k[-1],64); H=np.column_stack([np.interp(t,k,H[:,i]) for i in(0,1)]); g=np.exp(-(np.arange(-4,5)/2.0)**2); g/=g.sum(); S=np.vstack([H[:1].repeat(4,0),H,H[-1:].repeat(4,0)]); H=np.column_stack([np.convolve(S[:,i],g,"valid") for i in(0,1)]); T=np.gradient(H,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.column_stack([T[:,1],-T[:,0]]); N*=np.sign((N*(H-[0,L*0.45])).sum(1))[:,None]
V=[];Fc=[]
SL=0.0095*np.exp(-((np.arange(64)-31.5)/13.0)**2)                                                # it hangs a little loose under the chin: the jaw goes down when he shouts
for w_,o_ in((-0.0095,0.0010),(-0.0095,0.0036),(0.0095,0.0036),(0.0095,0.0010)): c=H+N*(o_+SL)[:,None] if np.ndim(o_+SL) else H+N*o_; V.append(mid+np.outer(c[:,0],u)+np.outer(c[:,1],d)+n*w_)
V=np.stack(V,1).reshape(-1,3)
for i in range(63):
    for j in range(4): a,c=i*4+j,i*4+(j+1)%4; Fc.append((a,c,c+4,a+4))
m2=bpy.data.meshes.new("strap"); m2.from_pydata(V.tolist(),[],Fc); l=m2.uv_layers.new(name=me.uv_layers[0].name); l.data.foreach_set("uv",np.tile(np.asarray(black,np.float32),len(m2.loops))); m2.materials.append(me.materials[0]); bm=bmesh.new(); bm.from_mesh(m2); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(m2); bm.free(); m2.polygons.foreach_set("use_smooth",[True]*len(m2.polygons)); o2=bpy.data.objects.new("strap",m2); bpy.context.scene.collection.objects.link(o2)
for x in bpy.data.objects: x.select_set(x in(o,o2))
bpy.context.view_layer.objects.active=o; bpy.ops.object.join(); o.name="SM_Fire_Helmet_"+NAME; o.data.name=o.name; bpy.ops.export_scene.fbx(filepath="SM_Fire_Helmet_%s.fbx"%NAME,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False); P=np.array([v.co for v in o.data.vertices]); print("HELMET",NAME,len(P),P.min(0).round(3),P.max(0).round(3)); np.savez("/tmp/helm.npz",V=P,T=np.array([(p.vertices[0],p.vertices[i],p.vertices[i+1]) for p in o.data.polygons for i in range(1,len(p.vertices)-1)]))
