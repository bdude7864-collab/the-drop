"""python3 neckline.py joyce cardigan [free]: lets a top's neckline go with the skin that lies under it. dress.py takes the weights of the cloth from the body's mesh, which ends where the
head's mesh begins, so that round a wide neckline the shoulder's weights reached up to the neck, and a raised arm pulled the cloth off it. Here the two meshes count as one skin.
Reads out/<who>_<top>.pkl and writes it again; the bones of the face count as the neck's. joyce_glove.py calls it for Joyce."""
import sys, pickle, numpy as np
from scipy.spatial import cKDTree
CAST="/home/claude/work/cast/MH_%s_Face.fbx"
def face_skin(who,names):
    """The skin of the head's mesh and its weights on the body's bones."""
    import bpy
    old=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=CAST%who); new=[o for o in bpy.data.objects if o not in old]; arm=[o for o in new if o.type=="ARMATURE"][0]; o=[o for o in new if o.type=="MESH"][0]; me=o.data
    par={b.name:(b.parent.name if b.parent else None) for b in arm.data.bones}; ix={n:i for i,n in enumerate(names)}; gn={g.index:g.name for g in o.vertex_groups}
    def up(n):
        while n is not None and n not in ix: n=par.get(n)
        return n
    to={i:up(n) for i,n in gn.items()}; keep=sorted({i for p in me.polygons if p.material_index==0 for i in p.vertices}); V=np.array([o.matrix_world@me.vertices[i].co for i in keep]); W=np.zeros((len(keep),len(names)))
    for a,i in enumerate(keep):
        for g in me.vertices[i].groups:
            if to[g.group] is not None: W[a,ix[to[g.group]]]+=g.weight
    for q in new: bpy.data.objects.remove(q)
    s=W.sum(1); j=s>0.5; return V[j],W[j]/s[j,None]
def follow(b,who,D,rounds=14):
    """D: a finished top. Changes the weights of its parts where the nearest skin is the head's."""
    names=list(D["names"]); FV,FW=face_skin(who,names); ix={n:i for i,n in enumerate(names)}; BW=np.zeros((len(b.V),len(names)))
    from dress import keepbones
    kn,kw=keepbones(b); BW[:,[ix[n] for n in kn if n in ix]]=kw[:,[i for i,n in enumerate(kn) if n in ix]]
    trunk=~b.hand&~b.fore&~b.leg; SV=np.vstack([b.V[trunk],FV]); SW=np.vstack([BW[trunk],FW]); face=np.r_[np.zeros(trunk.sum(),bool),np.ones(len(FV),bool)]; tree=cKDTree(SV); ftree=cKDTree(FV); n_=0
    for p in D["parts"]:
        V=np.asarray(p["V"],float); d,_=ftree.query(V); m=d<0.075
        if not m.any(): continue
        i=np.flatnonzero(m); dd,j=tree.query(V[i],k=10); w=1/(dd+0.004)**2; w/=w.sum(1,keepdims=True); new=np.einsum("nk,nkb->nb",w,SW[j]); sh=(w*face[j]).sum(1)
        W=np.asarray(p["W"],float).copy(); full=np.zeros(len(V)); full[i]=sh
        # the share of the head's skin, spread over the cloth, says how far the new weights count
        T=p["T"]; E=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); E=np.vstack([E,E[:,::-1]]); _,f0,inv=np.unique(np.round(V*1e5).astype(np.int64),axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1); N=len(f0); e=np.unique(inv[E],axis=0); e=e[e[:,0]!=e[:,1]]; deg=np.bincount(e[:,0],minlength=N).clip(1)
        def smooth(a,k):
            a=a[f0].copy()
            for _ in range(k): s=np.zeros_like(a); np.add.at(s,e[:,0],a[e[:,1]]); a=0.5*a+0.5*(s.T/deg).T
            return a[inv]
        k=np.clip(smooth(np.minimum(full*1.6,1.0),rounds),0,1); k=np.maximum(k,np.minimum(full*1.6,1.0)*0.999)[:,None]; Nw=W.copy(); Nw[i]=new; mix=W*(1-k)+Nw*k; mix=smooth(mix,6)*np.minimum(1,k*3)+W*(1-np.minimum(1,k*3)); mix/=mix.sum(1,keepdims=True); p["W"]=mix.astype(np.asarray(p["W"]).dtype); n_+=int((k[:,0]>0.05).sum())
    print("neckline: %d points of the cloth go with the skin of the neck"%n_); return D
def lift(who,D,plane,neck,clear=0.010,rim=0.013):
    """Holds a top this far (m) off the skin of the head's mesh which td_ue_face_cut.py leaves standing under it (plane and neck as there, cm): in the game the shoulder's helper bones raise that
    skin with the arm, and the clothes do not have those bones. At the neckline itself the cloth keeps lying on the skin."""
    names=list(D["names"]); FV,_=face_skin(who,names); P=np.stack([FV[:,0]*100,-FV[:,1]*100,FV[:,2]*100],1); d=P[:,2]-(plane[0]+plane[1]*P[:,1]); r=np.hypot(P[:,0],P[:,1]-(neck[1]+0.21*(P[:,2]-neck[0]))); FV=FV[(np.maximum(d,np.minimum(7.4-r,d+8))>-0.3)&(P[:,2]<neck[0]+6)]; tree=cKDTree(FV)
    for p in D["parts"][:1]:
        V=np.asarray(p["V"],float); T=p["T"]; _,f0,inv=np.unique(np.round(V*1e5).astype(np.int64),axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1); X=V[f0]; F=inv[T]; F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
        n=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]); N=np.zeros_like(X); [np.add.at(N,F[:,k],n) for k in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
        e=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1); u,c=np.unique(e,axis=0,return_counts=True); edge=np.unique(u[c==1]); e2=np.vstack([u,u[:,::-1]]); deg=np.bincount(e2[:,0],minlength=len(X)).clip(1)
        def smooth(a,k):
            for _ in range(k): s=np.zeros_like(a); np.add.at(s,e2[:,0],a[e2[:,1]]); a=0.5*a+0.5*(s.T/deg).T
            return a
        dd,j=tree.query(X); q=X-FV[j]; up=smooth(N.copy(),6); up/=np.maximum(np.linalg.norm(up,axis=1,keepdims=True),1e-12); h=np.einsum("ij,ij->i",q,up); side=np.linalg.norm(q-h[:,None]*up,axis=1); need=np.where((side<0.012)&(dd<0.03),np.clip(clear-h,0,clear*1.3),0.0)
        far=cKDTree(X[edge]).query(X)[0]; fade=np.clip(far/rim,0,1); fade=fade*fade*(3-2*fade); a=smooth(need*fade,10); a=np.maximum(a,smooth(np.minimum(need*fade,a*1.6),4)); a=np.minimum(a*1.15,clear); mv=(a[:,None]*up)[inv]; p["V"]=(V+mv).astype(np.asarray(p["V"]).dtype); i=a.argmax(); print("neckline: cloth held off the skin, %d points, at most %.1f mm at %s"%((a>0.001).sum(),1000*a.max(),X[i].round(3)))
    return D
if __name__=="__main__":
    c,g=sys.argv[1:3]; who={"ruiz2":"Ruiz"}.get(c,c.capitalize()); import bpy
    from body import Body
    f="out/%s_%s.pkl"%(c,g); D=pickle.load(open(f,"rb")); b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%who,c); follow(b,who,D); out=sys.argv[3] if len(sys.argv)>3 else f; pickle.dump(D,open(out,"wb"),protocol=4)
