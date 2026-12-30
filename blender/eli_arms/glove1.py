"""First study of the left glove: thick leather over the closed hand."""
import json, sys, time, numpy as np, bpy, bmesh
import fit
from fit import *
from scipy.spatial import cKDTree

def subdivide(V,F,W,names,levels):
    """Catmull-Clark on the quads that the triangles came from; weights follow."""
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    me=bpy.data.meshes.new("s"); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in f) for f in F]); ob=bpy.data.objects.new("s",me); bpy.context.scene.collection.objects.link(ob)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bmesh.ops.join_triangles(bm,faces=bm.faces,angle_face_threshold=0.9,angle_shape_threshold=1.2)
    bm.to_mesh(me); bm.free()
    P=np.array([v.co for v in me.vertices]); idx=cKDTree(V).query(P)[1]
    for i,n in enumerate(names):
        g=ob.vertex_groups.new(name=n); w=W[idx,i]
        for k in np.flatnonzero(w>1e-4): g.add([int(k)],float(w[k]),"REPLACE")
    m=ob.modifiers.new("s","SUBSURF"); m.levels=m.render_levels=levels; m.use_limit_surface=False
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); e=ev.to_mesh()
    V2=np.array([v.co for v in e.vertices]); F2=[tuple(p.vertices) for p in e.polygons]
    W2=np.zeros((len(V2),len(names)))
    for v in e.vertices:
        for g in v.groups: W2[v.index,g.group]=g.weight
    W2/=np.maximum(W2.sum(1,keepdims=True),1e-9); ev.to_mesh_clear()
    return V2,F2,W2

def tris_of(F): return np.array([t for f in F for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))])
def vnormals(V,T3):
    n=np.cross(V[T3[:,1]]-V[T3[:,0]],V[T3[:,2]]-V[T3[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,T3[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
class Smooth:
    def __init__(s,n,F):
        from scipy.sparse import coo_matrix
        a=[];b=[]
        for f in F:
            for i,j in zip(f,f[1:]+f[:1]): a+= [i,j]; b+= [j,i]
        A=coo_matrix((np.ones(len(a)),(a,b)),shape=(n,n)).tocsr(); A.data[:]=1; d=np.asarray(A.sum(1)).ravel()
        from scipy.sparse import diags
        s.L=diags(1/np.maximum(d,1))@A
    def __call__(s,X,k,lam=0.5,mask=None):
        for _ in range(k):
            Y=X+lam*(s.L@X-X); X=Y if mask is None else X+(Y-X)*(mask[:,None] if X.ndim==2 else mask)
        return X

if __name__=="__main__":
    t0=time.time()
    pose=json.load(open("grip_rope.json"))["pose"]
    B=H.B
    keep=np.array([any(n.startswith(k) for k in FINGERS+("hand","wrist")) for n in H.dom]) | (((H.V-H.wrist)@B[:,0])>-0.055)
    idx=np.flatnonzero(keep); new=-np.ones(len(keep),int); new[idx]=np.arange(len(idx))
    Fh=[tuple(new[list(f)]) for f in H.F if all(keep[i] for i in f)]
    V2,F2,W2=subdivide(H.V[idx],Fh,H.W[idx],H.names,2)
    print("level 2:",len(V2),len(F2),round(time.time()-t0,1))
    D=deltas(pose)
    class S: pass
    def skin2(D,V,W):
        out=np.zeros_like(V)
        for i,n in enumerate(H.names):
            w=W[:,i]; k=w>0
            if k.any():
                R,t=D.get(n,(np.eye(3),np.zeros(3))); out[k]+=w[k,None]*(V[k]@R.T+t)
        return out
    G=skin2(D,V2,W2); T3=tris_of(F2); N=vnormals(G,T3); NR=vnormals(V2,T3)
    c=V2[W2[:,[H.names.index("hand_l")]].ravel()>0.8].mean(0)
    k=W2[:,H.names.index("hand_l")]>0.8
    if ((V2[k]-c)*NR[k]).sum(1).mean()<0: N,NR=-N,-NR
    sm=Smooth(len(V2),F2)
    np.savez("glove_l2.npz",V2=V2,W2=W2,G=G,N=N,NR=NR,T3=T3)
    import pickle; pickle.dump(F2,open("glove_l2_F.pkl","wb"))
    # leather lies over the skin: thickness, then the hollows bridge
    Q=G+N*0.0021
    S1=sm(Q,14,0.5); gap=((S1-G)*N).sum(1); S1=S1+N*np.maximum(0.0015-gap,0)[:,None]; S1=sm(S1,3,0.4)
    F_,T_,P_=B.T
    g=H.wrist+F_*0.084+P_*0.0285; ax=norm(T_*np.cos(np.radians(8))+F_*np.sin(np.radians(8)))
    rope=(*tube(g-ax*0.25,g+ax*0.25,0.00525),(0.75,0.7,0.55),0.6)
    items=[(S1,F2,(0.42,0.26,0.13),0.6),rope]
    render(items,"gl_back.png",H.wrist-F_*0.26+T_*0.20-P_*0.14,H.wrist+F_*0.06+P_*0.01,lens=85,up=T_,light=tuple(-F_*0.2+T_*0.5-P_*0.3))
    render(items,"gl_palm.png",H.wrist+F_*0.12+P_*0.38+T_*0.10,H.wrist+F_*0.06+P_*0.02,lens=85,up=T_,light=tuple(F_*0.2+T_*0.4+P_*0.4))
    from PIL import Image
    im=[Image.open(n).convert("RGB") for n in("gl_back.png","gl_palm.png")]
    s=Image.new("RGB",(1400,600)); [s.paste(x,(i*700,0)) for i,x in enumerate(im)]; s.save("gl1.jpg",quality=86); print(round(time.time()-t0,1))
