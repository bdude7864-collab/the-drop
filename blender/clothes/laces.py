"""python3 laces.py eli2 : laces and their eyelets on the finished boots. They go with the webbing and the buckles of the harness (after harness.py)."""
import sys, pickle, numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals
cache=sys.argv[1]; b=Body({"eli2":"/home/claude/work/cast/MH_Eli_Body.fbx"}[cache],cache); D=pickle.load(open("out/%s_boots.pkl"%cache,"rb")); names=D["names"]
V=np.vstack([p["V"] for p in D["parts"]]); n=np.cumsum([0]+[len(p["V"]) for p in D["parts"]]); T=np.vstack([np.asarray(p["T"])+k for p,k in zip(D["parts"],n)]); W=np.vstack([p["W"] for p in D["parts"]]); N=vnormals(V,T); B=BVHTree.FromPolygons([tuple(map(float,q)) for q in V],[tuple(map(int,q)) for q in T]); kd=cKDTree(V)
def onto(p,l):
    h=B.ray_cast(Vector((float(p[0]),float(p[1]-0.06),float(p[2]+0.10))),Vector((0,0.42,-0.91)),0.4)
    if h[0] is None: h=B.find_nearest(Vector(tuple(map(float,p))),0.3)
    q=np.array(h[0]); n_=N[kd.query(q)[1]]; return q+n_*l,n_
def tube(P,r,u,closed=False,seg=7):
    P=np.asarray(P); t=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); t/=np.linalg.norm(t,axis=1,keepdims=True); a=np.cross(t,[0.31,0.77,0.55]); a/=np.linalg.norm(a,axis=1,keepdims=True); c=np.cross(t,a); g=np.linspace(0,2*np.pi,seg+1); G=P[:,None]+r*(np.cos(g)[None,:,None]*a[:,None]+np.sin(g)[None,:,None]*c[:,None])
    if closed: G=np.concatenate([G,G[:1]])
    m,k=G.shape[:2]; L=np.arange(m)*np.linalg.norm(P[1]-P[0])/(2*np.pi*r)*(u[1]-u[0]); uv=np.stack(np.broadcast_arrays(np.linspace(u[0],u[1],k)[None],L[:,None]),-1).reshape(-1,2); i,j=np.meshgrid(np.arange(m-1),np.arange(k-1),indexing="ij"); q=(i*k+j).ravel(); F=np.concatenate([np.stack([q,q+k+1,q+1],1),np.stack([q,q+k,q+k+1],1)]); v=G.reshape(-1,3); f=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); cen=np.repeat(np.concatenate([P,P[:1]]) if closed else P,k,0)
    if (f*(v[F].mean(1)-cen[F].mean(1))).sum()<0: F=F[:,::-1]
    d,x=kd.query(v,k=4); return dict(V=v,T=F,UV=uv[F],W=W[x].mean(1),lace=True)
web,met=[],[]
for sg,sd in((1,"l"),(-1,"r")):
    A,ball=b.h("foot_"+sd),b.h("ball_"+sd); a=nrm((A-ball)*[1,1,0]); c=np.array([a[1],-a[0],0]); mid=lambda s: ball+a*s+np.array([0,0,0.08]); rows=np.linspace(0.024,0.118,6); half=np.linspace(0.019,0.026,6); E={}
    for i,(s,h) in enumerate(zip(rows,half)):
        for e in(-1,1):
            p,n_=onto(mid(s)+c*h*e,0.0012); E[i,e]=(p,n_); x=nrm(np.cross(n_,a)); y=np.cross(n_,x); g=np.linspace(0,2*np.pi,14,endpoint=False); met.append(tube([p+(x*np.cos(q)+y*np.sin(q))*0.0042 for q in g],0.0012,(0,1),True,6))
    for i in range(5):
        for e in(-1,1):
            p,q=E[i,e][0],E[i+1,-e][0]; path=[]
            for t in np.linspace(0,1,15): k=p*(1-t)+q*t; k,_=onto(k,0.0030+0.0030*np.sin(np.pi*t)*(1 if e>0 else 0.45)); path.append(k)
            path=np.array(path); path[1:-1]=(path[1:-1]*2+path[:-2]+path[2:])/4; web.append(tube(path,0.0021,(0.78,0.98)))
    p,q=E[0,-1][0],E[0,1][0]; web.append(tube([onto(p*(1-t)+q*t,0.0030)[0] for t in np.linspace(0,1,12)],0.0021,(0.78,0.98)))
for k,new in(("webbing",web),("metal",met)):
    f="out/%s_%s.pkl"%(cache,k); Q=pickle.load(open(f,"rb")); assert Q["names"]==names; Q["parts"]=[p for p in Q["parts"] if not p.get("lace")]+new; pickle.dump(Q,open(f,"wb"),protocol=4); print(k,"laces",sum(len(p["T"]) for p in new),"tris")
