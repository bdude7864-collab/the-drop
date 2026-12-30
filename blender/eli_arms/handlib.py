"""Eli's hand: the MetaHuman hand in numpy, posed by finger angles that mean the same for both hands and in any engine.

Frame of a hand at rest: F from the wrist to the middle knuckle, T towards the thumb's side, P out of the palm. A joint's angles: flex turns F towards P
(curling), spread turns F towards T, twist turns P towards T. Joints carry their children; each angle is measured in the rest frame.
"""
import numpy as np
from rigdata import load, U

FINGERS=("index","middle","ring","pinky","thumb")

def norm(v): return v/np.linalg.norm(v)

def rot(B,flex,spread,twist):
    """Rotation (3x3, world) from angles in degrees, B the basis with columns F,T,P. Twist first, then flex, then spread."""
    f,s,t=np.radians([flex,spread,twist])
    F,T,P=np.eye(3)
    def turn(a,b,ang):                       # turns axis a towards axis b
        R=np.eye(3); c,si=np.cos(ang),np.sin(ang)
        R[a,a]=c; R[b,b]=c; R[b,a]=si; R[a,b]=-si
        return R
    R=turn(0,1,s)@turn(0,2,f)@turn(2,1,t)
    return B@R@B.T if np.linalg.det(B)>0 else B@R@np.linalg.inv(B)

def slerp_half(Ra,Rb,k=0.5):
    R=Ra.T@Rb
    ang=np.arccos(np.clip((np.trace(R)-1)/2,-1,1))
    if ang<1e-6: return Ra
    ax=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/(2*np.sin(ang))
    a=ang*k; K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return Ra@(np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K)

class Hand:
    def __init__(s,side="l",path=U+"review/q/MH_EliLow_Body.fbx",cache="low",keep=("clavicle","upperarm","lowerarm","hand","wrist","thumb","index","middle","ring","pinky")):
        d=load(path,cache); s.side=side; e="_"+side
        s.bones={k:v for k,v in d["bones"].items()}
        arm={n for n in s.bones if n.endswith(e) and any(n.startswith(k) for k in keep) and "toe" not in n}
        dom=[max(w,key=lambda x:x[1])[0] if w else "" for w in d["W"]]
        use=np.array([x in arm for x in dom])
        idx=np.flatnonzero(use); new=-np.ones(len(use),int); new[idx]=np.arange(len(idx))
        s.src=idx; s.V=d["V"][idx]
        s.F=[tuple(new[list(f)]) for f in d["F"] if all(use[i] for i in f)]
        s.UV=[u for f,u in zip(d["F"],d["UV"]) if all(use[i] for i in f)]
        names=sorted({n for i in idx for n,_ in d["W"][i]}); s.names=names; ni={n:i for i,n in enumerate(names)}
        s.W=np.zeros((len(idx),len(names)))
        for r,i in enumerate(idx):
            for n,w in d["W"][i]: s.W[r,ni[n]]+=w
        s.W/=s.W.sum(1,keepdims=True)
        h=lambda n: s.bones[n+e]["head"]
        F=norm(h("middle_01")-h("hand")); T=h("index_01")-h("pinky_01"); T=norm(T-F*(T@F)); P=np.cross(F,T)
        if P@(h("index_03")-h("index_01"))<0: P=-P
        s.B=np.stack([F,T,P],1); s.wrist=h("hand")
        s.dom=[dom[i] for i in idx]
    def h(s,n): return s.bones[n+"_"+s.side]["head"]
    def deltas(s,pose,wrist=(0,0,0)):
        """pose: finger -> [(flex,spread,twist)]*3 (and optional 'metacarpal'). Returns bone -> (R, t): posed = R x + t. The hand itself stays at rest."""
        e="_"+s.side; D={}
        I=(np.eye(3),np.zeros(3))
        D["hand"+e]=I
        for f in FINGERS:
            R=np.eye(3); piv=None; t=np.zeros(3)
            ch=["%s_%02d%s"%(f,j,e) for j in (1,2,3)]
            mc="%s_metacarpal%s"%(f,e); a=pose.get(f+"_metacarpal")
            if f!="thumb":
                if a is not None:
                    p=s.bones[mc]["head"]; R=rot(s.B,*a); t=p-R@p
                D[mc]=(R,t)
            for j,b in enumerate(ch):
                p0=s.bones[b]["head"]; p=R@p0+t
                R=R@rot(s.B,*pose[f][j]); t=p-R@p0
                D[b]=(R,t)
        par=lambda n: s.bones[n]["parent"]
        def get(n):
            if n in D: return D[n]
            if n is None or not n.endswith(e): return I
            q=par(n)
            if "_half" in n and any(n.startswith(f) for f in FINGERS):
                joint=q; up=par(joint)                              # half of the way between the bone before the joint and the one after it
                Ra,_=get(up); Rb,tb=get(joint)
                p0=s.bones[n]["head"]; p=Rb@p0+tb
                R=slerp_half(Ra,Rb); D[n]=(R,p-R@p0); return D[n]
            if n.startswith("wrist_"): D[n]=I; return I
            D[n]=get(q) if q else I
            return D[n]
        for n in s.names: get(n)
        return D
    def skin(s,D,V=None,N=None):
        V=s.V if V is None else V
        out=np.zeros_like(V)
        for i,n in enumerate(s.names):
            w=s.W[:,i]; k=w>0
            if not k.any(): continue
            R,t=D.get(n,(np.eye(3),np.zeros(3)))
            out[k]+=w[k,None]*(V[k]@R.T+t)
        return out

def render(items,path,eye,look,lens=60,res=(700,600),samples=14,light=(0.3,-0.5,0.6),up=(0,0,1),energy=9):
    """items: (V,F,colour,roughness). A quick Cycles picture."""
    import bpy
    from mathutils import Vector, Matrix
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    c=bpy.context.scene
    for i,it in enumerate(items):
        V,F,col,ro=it[:4]
        me=bpy.data.meshes.new("i%d"%i); me.from_pydata([tuple(v) for v in V],[],[tuple(int(x) for x in f) for f in F])
        m=bpy.data.materials.new("m%d"%i); q=m.node_tree.nodes["Principled BSDF"]; q.inputs["Base Color"].default_value=(*col,1); q.inputs["Roughness"].default_value=ro
        me.materials.append(m)
        for p in me.polygons: p.use_smooth=len(it)<5 or it[4]
        c.collection.objects.link(bpy.data.objects.new("i%d"%i,me))
    cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); c.collection.objects.link(co); c.camera=co; cam.lens=lens; cam.clip_start=0.005
    E,L=Vector(eye),Vector(look); z=(E-L).normalized(); x=Vector(up).cross(z).normalized(); y=z.cross(x)
    co.matrix_world=Matrix((x,y,z)).transposed().to_4x4(); co.location=E
    w=bpy.data.worlds.get("w") or bpy.data.worlds.new("w"); c.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.32,0.34,0.38,1)
    l=bpy.data.lights.new("k","AREA"); l.energy=energy; l.size=0.25; lo=bpy.data.objects.new("k",l); c.collection.objects.link(lo); lo.location=Vector(look)+Vector(light); lo.rotation_euler=(Vector(look)-lo.location).to_track_quat('-Z','Y').to_euler()
    c.render.engine="CYCLES"; c.cycles.samples=samples; c.cycles.use_denoising=True; c.render.resolution_x,c.render.resolution_y=res
    c.render.filepath=path; bpy.ops.render.render(write_still=True)

def tube(a,b,r,n=24):
    a,b=np.array(a),np.array(b); z=norm(b-a); x=norm(np.cross(z,[0.3,0.9,0.1])); y=np.cross(z,x)
    V=[];F=[]
    for p in (a,b):
        for k in range(n): V.append(p+r*(np.cos(2*np.pi*k/n)*x+np.sin(2*np.pi*k/n)*y))
    for k in range(n): F.append((k,(k+1)%n,n+(k+1)%n,n+k))
    return np.array(V),F
