"""The MetaHuman's body as numpy: closed mesh, normals, regions; and the axes of arms and legs."""
import sys, numpy as np
sys.path.insert(0,"/home/claude/work/hands")
from rigdata import load
from glove2 import vnormals, noise, ridge, sstep
Q="/mnt/user-data/uploads/THE_DROP/review/q/"
nrm=lambda v: v/np.linalg.norm(v)
class Body:
    def __init__(s,fbx,cache):
        s.cache=cache
        d=load(fbx if fbx.startswith("/") else Q+fbx,"../cloth/"+cache); s.bones=d["bones"]; V=d["V"]; k=np.round(V*1e5).astype(np.int64); _,i,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); s.V=V[i]; F=[tuple(dict.fromkeys(int(inv[j]) for j in f)) for f in d["F"]]
        T=[]
        for f in F:
            for q in range(1,len(f)-1): T.append((f[0],f[q],f[q+1]))
        s.T=np.array(T); s.names=sorted(s.bones); ix={n:q for q,n in enumerate(s.names)}; s.W=np.zeros((len(s.V),len(s.names)),np.float32)
        for a,b in enumerate(i):
            for n,w in d["W"][b]:
                if n in ix: s.W[a,ix[n]]+=w
        s.W/=np.maximum(s.W.sum(1,keepdims=True),1e-9); s.N=vnormals(s.V,s.T); c=s.V.mean(0)
        if (s.N*(s.V-c)).sum()<0: s.T=s.T[:,::-1]; s.N=-s.N
        dom=np.array([s.names[j] for j in s.W.argmax(1)]); s.dom=dom; has=lambda *k: np.array([any(x.startswith(q) for q in k) for x in dom])
        s.hand=has("hand","thumb","index","middle","ring","pinky","wrist"); s.fore=has("lowerarm"); s.upper=has("upperarm"); s.arm=s.hand|s.fore|s.upper; s.thigh=has("thigh"); s.calf=has("calf"); s.foot=has("foot","ball","bigtoe","indextoe","middletoe","ringtoe","littletoe","ankle"); s.head=has("neck","head"); s.leg=s.thigh|s.calf|s.foot
        s.FV=None; import os
        face=(fbx if fbx.startswith("/") else Q+fbx).replace("_Body","_Face")
        if os.path.exists(face): s.face(face,cache)
    def face(s,fbx,cache):
        """The skin of the head's mesh: it holds the neck the collar has to go round."""
        import os
        npz="/home/claude/work/cloth/%s_face.npz"%cache
        if not os.path.exists(npz):
            import bpy
            old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=fbx); new=[o for o in bpy.data.objects if o not in old]; o=[o for o in new if o.type=="MESH"][0]; me=o.data; V=np.array([o.matrix_world@v.co for v in me.vertices]); T=np.array([p.vertices[:3] for p in me.polygons if p.material_index==0]); k=np.round(V*1e5).astype(np.int64); _,i,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); T=inv[T]; V=V[i]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; u=np.unique(T); r=-np.ones(len(V),int); r[u]=np.arange(len(u)); np.savez(npz,V=V[u],T=r[T])
            for q in new: bpy.data.objects.remove(q)
        d=np.load(npz); s.FV,s.FT=d["V"],d["T"]; s.FN=vnormals(s.FV,s.FT)
        if (s.FN*(s.FV-s.FV.mean(0))).sum()<0: s.FT=s.FT[:,::-1]; s.FN=-s.FN
    def ring(s,c,n,g,band=0.007):
        """The neck's outline in the plane through c: radius for the angles g (degrees, 0 to the front, + to her left)."""
        P=np.vstack([s.FV,s.V]); q=P-c; up=q@n; q=q-np.outer(up,n); fr=np.array([0,-1.0,0]); fr=nrm(fr-(fr@n)*n); le=np.cross(n,fr); r=np.linalg.norm(q,axis=1); m=(np.abs(up)<band)&(r<0.115); a=np.degrees(np.arctan2(q[m]@le,q[m]@fr)); r=r[m]; o=[]
        for t in np.atleast_1d(g): d=np.abs((a-t+180)%360-180); w=np.exp(-(d/9.0)**2); o.append(np.percentile(r[d<14],80) if (d<14).sum()>2 else (w*r).sum()/w.sum())
        return np.array(o),fr,le
    def h(s,n): return s.bones[n]["head"]
    def neck(s):
        """The opening the head sits in: middle, normal (up), radius."""
        if s.FV is not None:
            a=nrm(s.h("head")-s.h("neck_01")); n=nrm(a+0.34*np.array([0,-1.0,0])); c=s.h("neck_01")+a*0.020; g=np.arange(-180,180,10.0)
            for _ in range(4): r,fr,le=s.ring(c,n,g); t=np.radians(g); c=c+((np.cos(t)*r)[:,None]*fr+(np.sin(t)*r)[:,None]*le).mean(0)
            return c,n,s.ring(c,n,g)[0].mean()
        from collections import Counter
        e=Counter((min(a,b),max(a,b)) for t in s.T for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); i=np.unique([k for k,c in e.items() if c==1]); p=s.V[i]; p=p[p[:,2]>s.h("spine_05")[2]]; c=p.mean(0); n=np.linalg.svd(p-c)[2][2]; n=n*np.sign(n[2]); return c,n,np.linalg.norm(p-c,axis=1).mean()
    def closed(s,V,T=None):
        """The mesh with its openings filled by fans, for the voxels."""
        T0=s.T if T is None else T
        from collections import Counter
        e=Counter(); d={}
        for t in T0:
            for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): e[(min(a,b),max(a,b))]+=1; d[(min(a,b),max(a,b))]=(a,b)
        nx={}
        for k,c in e.items():
            if c==1: a,b=d[k]; nx[a]=b
        V=list(V); T=list(map(tuple,T0))
        while nx:
            a=next(iter(nx)); l=[a]; b=nx.pop(a)
            while b!=a and b in nx: l.append(b); b=nx.pop(b)
            c=len(V); V.append(np.mean([V[i] for i in l],0))
            for i,j in zip(l,l[1:]+l[:1]): T.append((j,i,c))
        return np.array(V),np.array(T)
if __name__=="__main__":
    b=Body("MH_EliHigh_Body.fbx","high"); print(len(b.V),len(b.T),b.V.min(0).round(3),b.V.max(0).round(3)); print({k:int(getattr(b,k).sum()) for k in("hand","fore","upper","thigh","calf","foot","head")}); print([n for n in b.names if n in("pelvis","spine_01","spine_02","spine_03","spine_04","spine_05","neck_01","thigh_l","calf_l","foot_l","ball_l")]); V,T=b.closed(b.V); print("closed adds",len(V)-len(b.V),len(T)-len(b.T))
    for n in ("pelvis","spine_03","spine_05","neck_01","clavicle_l","upperarm_l","lowerarm_l","hand_l","thigh_l","calf_l","foot_l","ball_l"): print(n,b.h(n).round(3))
