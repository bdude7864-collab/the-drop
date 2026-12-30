"""Rope gear (blender/rope_gear) made lighter for what hangs on a whole figure. harness.py and rope_up.py use it."""
import sys, bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,"/home/claude/work/hands")
import glove_tex as gt
unit=lambda n: n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-15)
def plates(v,t,off=0.00012,least=6e-5):
    """Which flat field every triangle belongs to (-1: none); its points are laid into one plane (they lie a tenth of a millimetre off it at most), so that light runs evenly over it."""
    q=v[t]; n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); a=np.linalg.norm(n,axis=1)/2; n=unit(n); near=[[] for _ in t]; E={}; out=np.full(len(t),-1); k=0
    for j,f in enumerate(t):
        for b in range(3): E.setdefault((min(f[b],f[(b+1)%3]),max(f[b],f[(b+1)%3])),[]).append(j)
    for g in E.values():
        if len(g)==2: near[g[0]].append(g[1]); near[g[1]].append(g[0])
    for s in np.argsort(-a):
        if out[s]>=0: continue
        got={int(s)}; go=[int(s)]
        while go:
            for j in near[go.pop()]:
                if j not in got and out[j]<0 and n[j]@n[s]>0.978 and np.abs((q[j]-q[s,0])@n[s]).max()<off: got.add(j); go.append(j)
        got=np.array(sorted(got))
        if len(got)>2 and a[got].sum()>least: out[got]=k; k+=1; i=np.unique(t[got]); m=unit((n[got]*a[got][:,None]).sum(0)); c=(q[got].mean(1)*a[got][:,None]).sum(0)/a[got].sum(); v[i]-=np.outer((v[i]-c)@m,m)
        elif a[s]<least/20: break
    return out
def lighten(V,T,C,N,ratio):
    """V, T, UVs per corner, exact normals per point -> the same with fewer triangles. Points are doubled where the picture is cut, and Decimate takes a cut for a rim: from there it ate the flat plates (the frame of
    the hand ascender, the back of the descender). So the points are joined first; every face takes its picture from the piece of the sheet under its middle; and what is an edge on the exact shape stays one here."""
    n0=len(V); first,i=np.unique(np.round(V*2e5).astype(np.int64),axis=0,return_index=True,return_inverse=True)[1:]; t=i.ravel()[T]; k=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0]); v,t,_=gt.decimate(V[first],t[k],C[k],ratio); v,t=np.asarray(v,float),np.asarray(t); flat=plates(v,t); q=v[t]; n=unit(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]))
    ch=connected_components(coo_matrix((np.ones(2*len(T)),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),(n0,n0)),directed=False)[1][T[:,0]]; L=V.tolist(); whole=BVHTree.FromPolygons(L,T.tolist()); P=V[T]; Nf=unit(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])); own={}; c=np.zeros((len(t),3,2)); e=np.zeros((len(t),3,3))
    def there(B,ix,p):
        h=B.find_nearest(Vector(p)); f=ix[h[2]]; a_,e1,e2=V[T[f,0]],V[T[f,1]]-V[T[f,0]],V[T[f,2]]-V[T[f,0]]; r=np.array(h[0])-a_; a,b,d=e1@e1,e1@e2,e2@e2; D=max(a*d-b*b,1e-24); x=(d*(r@e1)-b*(r@e2))/D; y=(a*(r@e2)-b*(r@e1))/D; return f,np.array([1-x-y,x,y])
    for j in range(len(t)):
        m=q[j].mean(0); near=whole.find_nearest_range(Vector(m),0.0015) or [whole.find_nearest(Vector(m))]; s=min(near,key=lambda h: h[3]+0.002*(float(Nf[h[2]]@n[j])<0.5)); o=int(ch[s[2]])
        if o not in own: ix=np.flatnonzero(ch==o); own[o]=(BVHTree.FromPolygons(L,T[ix].tolist()),ix)
        for a in range(3): f,w=there(*own[o],q[j,a]); c[j,a]=w@C[f]; f,w=there(*own[o],q[j,a]*0.88+m*0.12); e[j,a]=unit(w@N[T[f]])
    E={}                                                                                      # a point is split where the exact normals on both sides of an edge part
    for j,f in enumerate(t):
        for a in range(3): x,y=int(f[a]),int(f[(a+1)%3]); E.setdefault((min(x,y),max(x,y)),[]).append((3*j+a,3*j+(a+1)%3) if x<y else (3*j+(a+1)%3,3*j+a))
    pair=[g for g in E.values() if len(g)==2]; e=e.reshape(-1,3)                              # and a plate stays flat: it shares no point with the rounding of its rim
    two=[(g[0][s],g[1][s]) for g in pair for s in (0,1) if (flat[g[0][0]//3]==flat[g[1][0]//3] if max(flat[g[0][0]//3],flat[g[1][0]//3])>=0 else min(e[g[0][0]]@e[g[1][0]],e[g[0][1]]@e[g[1][1]])>0.90)]; two=np.array(two).reshape(-1,2); m=3*len(t); lab=connected_components(coo_matrix((np.ones(len(two)),(two[:,0],two[:,1])),(m,m)),directed=False)[1]; at=np.unique(lab,return_index=True)[1]
    return v[t.ravel()[at]],lab.reshape(-1,3),c
