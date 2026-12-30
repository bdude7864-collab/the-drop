"""python3 lena_hood.py shell | weigh : Lena's neoprene hood (4.2). shell: round her head, 6 mm thick, over the ears and under the chin, its foot over the collar of the suit; the face is free from
the brows to the chin -> out/lenad_hood.npz for dress.py. weigh: after dress.py, the weights of her own head's mesh, so that it turns with head and neck."""
import sys, os, pickle, numpy as np
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth"); what=sys.argv[1]; sys.argv=["dress.py","x"]
from scipy.spatial import cKDTree
from body import *
from shell import voxels, trim
b=Body("/home/claude/work/cast/MH_Lena_Body.fbx","lena"); e=np.load("/home/claude/work/crowd/heads/Lena.npz")["FACIAL_L_Eye"]; FV,FT,FN=b.FV,b.FT,b.FN; front=FV[np.abs(FV[:,0])<0.006]; lo=front[(front[:,2]<e[2]-0.075)&(front[:,2]>e[2]-0.135)&(front[:,1]<e[1]+0.03)]; chin=lo[lo[:,2].argmin()]
def edge(p):
    """Metres inside the hood's cut: the hole for the face, and its foot."""
    x=np.abs(p[:,0]); z=p[:,2]; zt=e[2]+0.036; zb=e[2]-0.105; mid=(zt+zb)/2; hz=(zt-zb)/2; w=0.0625; n=2.5; q=((x/w)**n+(np.abs(z-mid)/hz)**n)**(1/n); hole=np.where(p[:,1]<e[1]+0.075,(q-1)*0.062,9.0); cn,nn,_=b.neck(); foot=(p-cn)@nn+0.030-0.012*np.clip(-(p[:,1]-cn[1])/0.07,-1,1); return np.minimum(hole,foot)
if what=="shell":
    print("eye",e.round(4),"chin",chin.round(4)); J=pickle.load(open("out/lenad_jacket.pkl","rb")); col=[p for p in J["parts"][1:] if p["V"][:,2].mean()>1.40]; print("collar parts",[(len(p["V"]),p["V"].min(0).round(3).tolist(),p["V"].max(0).round(3).tolist()) for p in col]); vols=[]
    ez=np.full(len(FV),0.0062); ez=np.where(np.abs(FV[:,0])>0.066,0.0050,ez); vols.append(b.closed(FV+FN*ez[:,None],FT))
    from scipy.spatial import ConvexHull
    cn,nn,_=b.neck()
    for p in col[:1]:                                                                    # round the collar: slices of it, pushed out
        q=p["V"]-cn; h=q@nn; a=np.arctan2(q[:,0],-q[:,1]); r=np.linalg.norm(q-np.outer(h,nn),axis=1); g=np.linspace(-np.pi,np.pi,64,endpoint=False); V=[];F=[]; zz=np.linspace(max(h.min(),-0.045),h.max()-0.001,9); fr=nrm(np.array([0,-1.0,0])-(np.array([0,-1.0,0])@nn)*nn); le=np.cross(nn,fr); le=le if le[0]>0 else -le
        for z in zz:
            S_=[(np.abs(h-z)<0.007)&(np.abs((a-t+np.pi)%(2*np.pi)-np.pi)<0.16) for t in g]; R=np.array([r[m].max() if m.any() else np.nan for m in S_]); k=np.isfinite(R); 
            if k.sum()<20: continue
            R=np.interp(np.arange(64),np.flatnonzero(k),R[k],period=64); R=np.convolve(np.r_[R[-3:],R,R[:3]],np.ones(7)/7,"valid")+0.0065; V.append(cn+z*nn+(np.cos(g)*R)[:,None]*fr+(np.sin(g)*R)[:,None]*le)
        n=64; m_=len(V); V=np.vstack(V); F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m_-1) for j in range(n)]+[tuple(range(n))[::-1],tuple(range((m_-1)*n,m_*n))]; vols.append((V,F))
    from shell import ball
    ear=FV[(FV[:,2]>e[2]-0.06)&(FV[:,2]<e[2]+0.03)&(FV[:,1]>e[1]+0.05)]; em=ear[np.abs(ear[:,0])>np.abs(ear[:,0]).max()-0.010]; ex,ey,ez_=np.abs(em[:,0]).mean(),em[:,1].mean(),em[:,2].mean(); print("ear",ex.round(3),ey.round(3),ez_.round(3)); vols+=[ball((sg*(ex-0.024),ey+0.004,ez_-0.010),(0.0265,0.066,0.078)) for sg in(1,-1)]          # no hollow round the ear
    v,F=voxels(vols,0.0048,26); v0=v.copy(); kt=cKDTree(FV)
    for _ in range(6): d,j=kt.query(v,k=6); n=FN[j].mean(1); n/=np.linalg.norm(n,axis=1,keepdims=True); s=((v-FV[j].mean(1))*n).sum(1); near=d[:,0]<0.03; v=v+n*(np.clip(0.0050-s,0,0.01)*near)[:,None]                        # nowhere nearer to her skin than 5 mm
    S=np.vstack([p["V"] for p in J["parts"][:1]+col[:1]]); nS=[]; q0=0
    for p in J["parts"][:1]+col[:1]: m_=vnormals(p["V"],np.asarray(p["T"])); c_=p["V"]-(p["V"].mean(0)*[0,1,1]+[0,0,-0.1]); nS.append(m_ if (m_*c_).sum()>0 else -m_)
    nS=np.vstack(nS); ks=cKDTree(S)
    for _ in range(5): d,j=ks.query(v,k=8); n=nS[j].mean(1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6); s_=((v[:,None]-S[j])*nS[j]).sum(2).mean(1); near=(d[:,0]<0.03)&(v[:,2]<e[2]-0.10); v=v+n*(np.clip(0.0058-s_,0,0.012)*near)[:,None]            # its foot lies on the suit
    v,F=trim(v,F,edge,np.ones(len(v),bool)); u=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[u]=np.arange(len(u)); v=v[u]; F=[tuple(int(r[i]) for i in f) for f in F]; fa=np.array([f if len(f)==4 else tuple(f)+(f[-1],) for f in F]); mm=v*1000
    from dress import vnormals as vn, tris
    N=vn(v,tris(F)); N=N if (N*(v-v.mean(0))).sum()>0 else -N; foot=np.clip((e[2]-0.10-v[:,2])/0.04,0,1); X=v+N*((0.0011*noise(mm/34)+0.0020*foot*np.sin(v[:,2]*2*np.pi/0.021+1.6*noise(mm/40)))[:,None])      # it creases round the neck
    np.savez("out/lenad_hood.npz",X=X,start=v,rest=v,F=fa,arm=np.zeros(len(v),bool),s=np.zeros(len(v)),bv=b.V,bf=b.T,info=np.array([dict(eye=e,chin=chin,cn=cn,nn=nn)],dtype=object)); print("hood",len(v),"points",v.min(0).round(3),v.max(0).round(3))
else:
    import bpy
    from dress import MAIN, Smooth, tris
    f="/home/claude/work/dive/lena_head_w.npz"
    if not os.path.exists(f):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath="/home/claude/work/cast/MH_Lena_Face.fbx"); o=[o for o in bpy.data.objects if o.type=="MESH"][0]; a=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; me=o.data; M=np.array(o.matrix_world); V=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",V); V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3]; sk=np.unique([i for p in me.polygons if p.material_index==0 for i in p.vertices]); pa={x.name:(x.parent.name if x.parent else None) for x in a.data.bones}; gn={g.index:g.name for g in o.vertex_groups}; names=sorted(MAIN); ix={n:i for i,n in enumerate(names)}; W=np.zeros((len(V),len(names)))
        for i in sk:
            for g in me.vertices[i].groups:
                n=gn[g.group]
                while n is not None and n not in ix: n=pa.get(n)
                W[i,ix[n or "head"]]+=g.weight
        np.savez(f,V=V[sk],W=W[sk]/np.maximum(W[sk].sum(1,keepdims=True),1e-9),names=np.array(names))
    h=np.load(f,allow_pickle=True); names=list(h["names"]); D=pickle.load(open("out/lenad_hood.pkl","rb")); k=cKDTree(h["V"]); print("bones in the head's mesh",[(n,round(float(w),2)) for n,w in zip(names,h["W"].mean(0)) if w>0.002])
    for p in D["parts"]: d,j=k.query(p["V"],k=16); w=1/(d+0.008)**2; w/=w.sum(1,keepdims=True); p["W"]=np.einsum("nk,nkb->nb",w,h["W"][j])
    p=D["parts"][0]; g=np.round(p["V"]*1e5).astype(np.int64); D["names"]=names; pickle.dump(D,open("out/lenad_hood.pkl","wb"),protocol=4); print("hood weighed",len(D["parts"]),"parts",sum(len(p["T"]) for p in D["parts"]),"triangles")
