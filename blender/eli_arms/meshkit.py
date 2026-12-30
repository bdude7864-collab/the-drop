"""Mesh helpers shared by the parts of Eli's arms: subdivision that keeps weights and UVs, chart packing, decimation, texture-space pictures."""
import numpy as np, bpy, bmesh, cv2
from scipy.spatial import cKDTree
from uvraster import raster

def clear():
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)

def to_object(V,F,UV=None,W=None,names=None,name="m"):
    """UV: per face a list of corner uvs. W: verts x groups."""
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in f) for f in F]); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    if UV is not None:
        l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",np.array([c for q in UV for c in q],np.float32).ravel())
    if W is not None:
        for i,n in enumerate(names):
            g=ob.vertex_groups.new(name=n); w=W[:,i]; nz=np.flatnonzero(w>1e-4)
            for k in nz: g.add([int(k)],float(w[k]),"REPLACE")
    return ob

def from_object(ob,names=None,evaluated=True):
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else ob; me=e.to_mesh() if evaluated else ob.data
    V=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",V); V=V.reshape(-1,3); F=[tuple(p.vertices) for p in me.polygons]
    UV=None
    if me.uv_layers:
        u=np.zeros(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get("uv",u); u=u.reshape(-1,2); UV=[u[p.loop_start:p.loop_start+p.loop_total] for p in me.polygons]
    W=None
    if names is not None:
        order=[ob.vertex_groups.find(n) for n in names]; pos={g:i for i,g in enumerate(order) if g>=0}; W=np.zeros((len(V),len(names)))
        for v in me.vertices:
            for g in v.groups:
                if g.group in pos: W[v.index,pos[g.group]]=g.weight
        W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    if evaluated: e.to_mesh_clear()
    return V,F,UV,W

def subdivide(V,F,UV,W,names,levels):
    clear(); ob=to_object(V,F,UV,W,names); bm=bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)                 # the engine's export splits the skin along its UV seams
    bmesh.ops.join_triangles(bm,faces=bm.faces,angle_face_threshold=0.9,angle_shape_threshold=1.2,cmp_uvs=True)
    bm.to_mesh(ob.data); bm.free()
    m=ob.modifiers.new("s","SUBSURF"); m.levels=m.render_levels=levels; m.use_limit_surface=False; m.uv_smooth="PRESERVE_BOUNDARIES"
    return from_object(ob,names)

def decimate(V,F,UV,W,names,ratio):
    clear(); ob=to_object(V,F,UV,W,names); m=ob.modifiers.new("d","DECIMATE"); m.ratio=ratio; m.use_collapse_triangulate=True
    return from_object(ob,names)

def charts(F,UV):
    """Connected pieces of the UV layout: chart number of every face."""
    key={}; par=list(range(len(F)))
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for i,q in enumerate(UV):
        for c in q:
            k=(round(float(c[0]),5),round(float(c[1]),5)); j=key.setdefault(k,i)
            if j!=i: a,b=find(i),find(j); par[a]=b
    r=np.array([find(i) for i in range(len(F))]); u,inv=np.unique(r,return_inverse=True); return inv

def pack(V,F,UV,S=4096,gap=10,start=14.0,rects=None):
    """Turns every chart upright, gives them all the same pixels per mm, puts them on shelves. Returns new UVs and the density."""
    ch=charts(F,UV); out=[None]*len(F); parts=[]
    for c in range(ch.max()+1):
        fs=np.flatnonzero(ch==c); P=np.concatenate([np.asarray(UV[i],float) for i in fs]); a3=a2=0
        for i in fs:
            v=V[list(F[i])]; u=np.asarray(UV[i],float)
            for k in range(1,len(v)-1):
                a3+=np.linalg.norm(np.cross(v[k]-v[0],v[k+1]-v[0]))/2; e,g=u[k]-u[0],u[k+1]-u[0]; a2+=abs(e[0]*g[1]-e[1]*g[0])/2
        k=np.sqrt(a3/a2)*1000                                             # mm per uv unit
        (cx,cy),(w,h),ang=cv2.minAreaRect((P*k).astype(np.float32)); t=np.radians(-ang if h>=w else 90-ang); R=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
        Q=(P*k)@R.T; lo=Q.min(0); parts.append((fs,k,R,lo,Q.max(0)-lo))
    order=sorted(range(len(parts)),key=lambda i:-parts[i][4][1]); d=start
    while True:
        x=y=gap; shelf=0; pos={}; ok=True
        for i in order:
            w,h=parts[i][4]*d
            if x+w+gap>S: x=gap; y+=shelf+gap; shelf=0
            if x+w+gap>S or y+h+gap>S: ok=False; break
            pos[i]=(x,y); x+=w+gap; shelf=max(shelf,h)
        if ok: break
        d*=0.985
    for i,(fs,k,R,lo,sz) in enumerate(parts):
        for f in fs: out[f]=(((np.asarray(UV[f],float)*k)@R.T-lo)*d+np.array(pos[i]))/S
    return out,d,ch

def corner_arrays(F,UV,A):
    """Triangles: uv (n,3,2) and the vertex attributes A (verts,K) at their corners."""
    t=[];u=[]
    for f,q in zip(F,UV):
        for k in range(1,len(f)-1): t.append((f[0],f[k],f[k+1])); u.append((q[0],q[k],q[k+1]))
    t=np.array(t); return np.array(u,np.float32),A[t].astype(np.float32),t

def picture(F,UV,A,S):
    u,a,_=corner_arrays(F,UV,A); return raster(u,a,S)

def bleed(im,mask,px=8):
    """Runs the colours over the charts' edges, so that mipmaps don't mix in the background."""
    m=(mask>0).astype(np.uint8)
    if (m==0).all(): return im
    d,lab=cv2.distanceTransformWithLabels(1-m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.nonzero(m); L=np.zeros(lab.max()+1,np.int64); L[lab[ys,xs]]=ys*im.shape[1]+xs; fill=(m==0)
    flat=im.reshape(-1,im.shape[2]) if im.ndim==3 else im.reshape(-1,1); src=L[lab[fill]]; out=flat.copy(); out[np.flatnonzero(fill.ravel())]=flat[src]; return out.reshape(im.shape)
