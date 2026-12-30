"""Finishes a fallen garment: seams and UVs, pockets and flaps in relief, edges, game mesh, textures, weights.
python3 dress.py <cache> <garment> [size]  reads out/<cache>_<garment>.npz, writes out/<cache>_<garment>.pkl and tex/T_<Name>_{BC,N,ORM}.png"""
import gc, os, sys, time, pickle, numpy as np, cv2, bpy, bmesh
from scipy.spatial import cKDTree
from body import *
import meshkit as mk
import glove_tex as gt
from glove_tex import noise2, thread, srgb, lin, hexl, Photo, sstep, bleed, decimate, tangents, poly
from uvraster2 import raster
from shell import arm_coord, around, leg_axis
from glove1 import Smooth
from PIL import Image, ImageDraw, ImageFont
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def tris(F): return np.array([t for f in F for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))])
def place(b,v,kind):
    """Where each point of the garment lies, measured on the shell before it fell (mm and degrees): region 0 trunk, 1 left arm/leg, 2 right; along, round, radius."""
    n=len(v); reg=np.zeros(n); al=np.zeros(n); ro=np.zeros(n); ra=np.zeros(n); yc=b.h("spine_03")[1]-0.01 if kind=="top" else b.h("pelvis")[1]
    th=np.degrees(np.arctan2(v[:,0],-(v[:,1]-yc))); al[:]=v[:,2]*1000; ro[:]=th; ra[:]=np.hypot(v[:,0],v[:,1]-yc)*1000
    for i,sd in((1,"l"),(2,"r")):
        sg=1 if sd=="l" else -1
        if kind=="top":
            S,E,W=around(b,sd); s,d=arm_coord(b,v,sd); u,f=nrm(E-S),nrm(W-E); L1=np.linalg.norm(E-S)*1000; m=(v[:,0]*sg>0)&(s>62)&(d<135)&(v[:,2]<S[2]+0.07); a=np.where((s<L1)[:,None],S+np.outer(s,u)/1000,E+np.outer(s-L1,f)/1000); w=np.clip((s-L1+70)/140,0,1); w=(w*w*(3-2*w))[:,None]; dirn=u*(1-w)+f*w; dirn/=np.linalg.norm(dirn,axis=1,keepdims=True); q=v-a; q-=np.einsum("ij,ij->i",q,dirn)[:,None]*dirn; up=np.array([0,0,1.0])-dirn*dirn[:,2:3]; up/=np.linalg.norm(up,axis=1,keepdims=True); si=np.cross(dirn,up)*sg
            ang=np.degrees(np.arctan2((q*si).sum(1),(q*up).sum(1))); reg[m]=i; al[m]=s[m]; ro[m]=ang[m]; ra[m]=np.linalg.norm(q,axis=1)[m]*1000
        else:
            H,K,A=leg_axis(b,sd); m=(v[:,0]*sg>0); z=v[:,2]; cx=np.interp(-z,[-H[2],-K[2],-A[2]],[H[0],K[0],A[0]]); cy=np.interp(-z,[-H[2],-K[2],-A[2]],[H[1],K[1],A[1]]); q=np.column_stack([v[:,0]-cx,v[:,1]-cy]); reg[m]=i; ro[m]=np.degrees(np.arctan2(q[:,0]*sg,-q[:,1]))[m]; ra[m]=np.hypot(q[:,0],q[:,1])[m]*1000
    return reg,al,ro,ra
def unwrap(X,F,cut):
    """UVs by Blender's own unwrapper; cut(face) gives the panel a face belongs to."""
    mk.clear(); me=bpy.data.meshes.new("u"); me.from_pydata([tuple(v) for v in X],[],F); o=bpy.data.objects.new("u",me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True); bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    for e in bm.edges:
        p=[cut[f.index] for f in e.link_faces]; e.seam=bool(len(p)!=2 or p[0]!=p[1])
    bm.to_mesh(me); bm.free(); me.uv_layers.new(name="UVMap"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    try: bpy.ops.uv.unwrap(method="MINIMUM_STRETCH",margin=0.0)
    except Exception: bpy.ops.uv.unwrap(method="ANGLE_BASED",margin=0.0)
    bpy.ops.object.mode_set(mode="OBJECT"); u=np.zeros(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get("uv",u); u=u.reshape(-1,2); return [u[p.loop_start:p.loop_start+p.loop_total].copy() for p in me.polygons]
def settle(cut,F,n):
    """Panel by majority of neighbours, so that the seams run without crumbs."""
    from collections import defaultdict
    ed=defaultdict(list)
    for i,f in enumerate(F):
        for a,b in zip(f,f[1:]+f[:1]): ed[(min(a,b),max(a,b))].append(i)
    nb=[[] for _ in F]
    for q in ed.values():
        if len(q)==2: nb[q[0]].append(q[1]); nb[q[1]].append(q[0])
    c=cut.copy()
    for _ in range(4):
        d=c.copy()
        for i,q in enumerate(nb):
            if len(q)>=3:
                v=[c[j] for j in q]; m=max(set(v),key=v.count)
                if v.count(m)>=3: d[i]=m
        c=d
    return c
def lipped(X,N,F,inner=0.045,thick=0.0045):
    """The open edges turned over and led back inside."""
    from collections import Counter
    e=Counter(); d={}
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): e[(min(a,b),max(a,b))]+=1; d[(min(a,b),max(a,b))]=(a,b)
    nx={}
    for k,c in e.items():
        if c==1: a,b=d[k]; nx[a]=b
    out=[]
    while nx:
        a=next(iter(nx)); l=[a]; b=nx.pop(a)
        while b!=a and b in nx: l.append(b); b=nx.pop(b)
        if len(l)>20: out.append(np.array(l))
    return out

def even(X,v0,F,sm,width=0.014):
    """The open edges follow the voxels they were cut from: smooth them along their length, and take the cloth next to them along."""
    for l in lipped(X,None,F):
        for A in(X,v0): p=A[l]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.roll(p,-1,0)-p,axis=1))]); T_=L[-1]; q=np.abs((L[:-1,None]-L[None,:-1]+T_/2)%T_-T_/2); w=np.exp(-(q/width)**2); w/=w.sum(1,keepdims=True); D=np.zeros_like(A); D[l]=w@p-p; E=sm(D,3,0.6); E[l]=D[l]; A+=E
    return X,v0
MAIN={"root","pelvis","spine_01","spine_02","spine_03","spine_04","spine_05","neck_01","neck_02","head"}|{n+e for e in("_l","_r") for n in("clavicle","upperarm","upperarm_twist_01","upperarm_twist_02","lowerarm","lowerarm_twist_01","lowerarm_twist_02","hand","thigh","thigh_twist_01","thigh_twist_02","calf","calf_twist_01","calf_twist_02","foot","ball")}
def keepbones(b):
    names=[n for n in b.names if n in MAIN]; ix={n:i for i,n in enumerate(names)}; W=np.zeros((len(b.V),len(names)))
    for i,n in enumerate(b.names):
        w=b.W[:,i]
        if not w.any(): continue
        q=n
        while q is not None and q not in ix: q=b.bones[q]["parent"]
        W[:,ix[q or "pelvis"]]+=w
    return names,W
def weights(b,X,F,reg,kind,rounds=45):
    names,W=keepbones(b); out=np.zeros((len(X),len(names))); near=np.minimum(np.linalg.norm(b.V-b.h("upperarm_l"),axis=1),np.linalg.norm(b.V-b.h("upperarm_r"),axis=1))<0.075
    trunk=(~b.arm|near)&~b.foot&~b.calf if kind=="top" else ~b.arm; sets={0:trunk}
    for i,sg in((1,1),(2,-1)): sets[i]=((b.arm|near)&~b.hand if kind=="top" else b.leg)&(b.V[:,0]*sg>0) if kind=="top" else (b.V[:,0]*sg>-0.01)&~b.arm
    for i,m in sets.items():
        p=np.flatnonzero(reg==i)
        if len(p)==0: continue
        k=np.flatnonzero(m); d,j=cKDTree(b.V[k]).query(X[p],k=10); w=1/(d+0.004)**2; w/=w.sum(1,keepdims=True); out[p]=np.einsum("nk,nkb->nb",w,W[k[j]])
    sm=Smooth(len(X),F); out=sm(out,rounds,0.5); return names,out/out.sum(1,keepdims=True)
def arc(ro,ra,c=0.0): return np.radians(np.asarray(ro)-c)*ra
def box(x,y,hx,hy,r=6.0):
    """Signed distance to a rounded rectangle, inside negative."""
    qx,qy=np.abs(x)-(hx-r),np.abs(y)-(hy-r); return np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
class P: pass
def fields(v0,reg,al,ro,ra):
    f=P(); f.x,f.y,f.z=(v0[...,i]*1000 for i in range(3)); f.reg,f.al,f.ro,f.ra=reg,al,ro,ra; f.t=reg<0.5; f.fr=f.t&(np.abs(ro)<90); f.bk=f.t&~f.fr; return f
def lay(f,sd,h,soft=1.2,m=None):
    k=sstep(soft,-soft,sd)*h; return k if m is None else np.where(m,k,0)

def buckles(f,mm,elbow,k=1.0):
    """How a thick lined coat lies after hours of work in it (mm): broad soft swells, and between them, in patches, crests where the layers have buckled.
    They run round the body and the arm, closer together and deeper about the elbow."""
    arm=f.reg>0.5; near=np.where(arm,np.exp(-((f.al-elbow)/95.0)**2),0.0); patch=sstep(-0.22,0.38,noise(mm/165+5)); p=np.column_stack([np.where(arm,f.al/46.0,mm[:,0]/105.0),np.where(arm,np.radians(f.ro)*f.ra/92.0,mm[:,1]/105.0),np.where(arm,f.reg*9.0,mm[:,2]/60.0)])
    crest=np.clip(ridge(p+21),0,1)**4; small=np.clip(ridge(p*2.1+40),0,1)**4
    return k*(2.7*noise(p*0.62+3)+1.4*noise(p*1.35+9)+(3.4+3.0*near)*crest*np.maximum(patch,near)+(1.1+1.4*near)*small*patch)
class Coat:
    kind="top"; name="Fire_Coat"; who="RUIZ"; rank="WATCH MANAGER"
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000; s.b=b
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def parts(s,f):
        q=P(); q.flap=np.where(f.fr,box(f.x-15,f.z-(s.hem+s.zs)/2-10,33,(s.zs-s.hem)/2+30,4),99.0); q.pock=np.minimum(*[np.where(f.t,box(arc(f.ro,f.ra,c),f.z-(s.hem+190),88,98,9),99.0) for c in(47,-47)]); q.pflap=np.minimum(*[np.where(f.t,box(arc(f.ro,f.ra,c),f.z-(s.hem+262),93,33,7),99.0) for c in(47,-47)])
        q.radio=np.where(f.fr,box(f.x-103,f.z-(s.zs-152),40,72,7),99.0); q.rflap=np.where(f.fr,box(f.x-103,f.z-(s.zs-104),44,27,6),99.0); q.yoke=np.where(f.t,(s.zs-34)-f.z,99.0); a=f.reg>0.5; q.arm=a; q.elbow=np.where(a,box(arc(f.ro,f.ra,-90),f.al-(s.L1+5),56,82,24),99.0); q.cuff=np.where(a,(s.L-66)-f.al,99.0)
        q.bands=[]; 
        for zc in(s.zs-262,s.hem+58): q.bands.append(np.where(f.t,f.z-zc,99.0))
        for sc in(s.L1-88,s.L-118): q.bands.append(np.where(a,f.al-sc,99.0))
        q.band=np.min([np.abs(x) for x in q.bands],0); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.8*noise(mm/70)+0.35*noise(mm/24+5); h=h+lay(f,q.pock,11.0,6.0)+lay(f,q.pflap,3.2,1.3)+lay(f,q.radio,15.0,5.0)+lay(f,q.rflap,3.0,1.3)+lay(f,q.flap,3.4,1.5)+lay(f,q.yoke,1.5)+lay(f,q.elbow,1.6)+lay(f,q.cuff,1.6)
        soft=1-0.55*sstep(4,-4,q.band-37.5)-0.45*sstep(6,-6,np.minimum(q.radio,q.pflap)); h=h+buckles(f,mm,s.L1)*soft
        h=h+lay(f,q.band-37.5,1.3,0.8); h=h+np.where(q.arm,1.8*np.exp(-((f.al-68)/3.5)**2),0); side=f.t&(f.z<s.zs-120); h=h+np.where(side,1.3*np.exp(-((np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra)/3.0)**2),0); return h
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0225,0.0285,0.0500]),0.88)
        blk=np.maximum.reduce([sstep(0.6,-0.6,q.yoke),sstep(0.6,-0.6,q.elbow),sstep(0.6,-0.6,q.cuff)]); c.mix(blk,np.float32([0.0135,0.0140,0.0155])*(0.8+0.4*c.cord),0.80)
        for d in q.bands:
            y=sstep(37.5,36.8,np.abs(d)); r=sstep(25.2,24.6,np.abs(d)); c.mix(y,np.float32([0.50,0.57,0.035])*(1+0.08*c.fine[...,None]),0.72); c.tape(r); c.row(np.abs(d)-35.0,f.x+f.y+f.al*0,y,pitch=3.2)
        lines=[(q.pock+3,f.z+f.x),(q.pflap+4,f.z+f.x),(q.pflap+9,f.z+f.x),(q.radio+3,f.z+f.x),(q.rflap+4,f.z+f.x),(q.flap+4,f.z),(q.flap+10,f.z),(q.yoke+4,f.x+f.y),(q.elbow+4,f.al+arc(f.ro,f.ra)),(q.elbow+9,f.al+arc(f.ro,f.ra)),(q.cuff+4,arc(f.ro,f.ra)),(np.where(q.arm,f.al-76,99.0),arc(f.ro,f.ra)),(np.where(f.t,f.z-s.hem-14,99.0),f.x+f.y),(np.where(q.arm,s.L-14-f.al,99.0),arc(f.ro,f.ra)),(np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra-6,99.0),f.z)]
        for d,k in lines: c.row(d,k,1.0,pitch=3.2,length=2.4,w=0.42)
        c.seams([q.pock,q.pflap,q.radio,q.rflap,q.flap,q.elbow,q.yoke,q.cuff]+[np.abs(d)-37.5 for d in q.bands])
        c.stamp(["GRAYBRIDGE","FIRE & RESCUE","SERVICE"],[36,30,24],-f.x,f.z-(s.zs-150),f.bk,(260,122),silver=True); c.stamp([s.rank],[9.4],f.x+64,f.z-(s.zs-112),f.fr,(84,19),bg=(236,236,230),fg=(18,22,40)); c.stamp([s.who],[12.5],f.x+64,f.z-(s.zs-138),f.fr,(70,22),bg=(18,20,30),fg=(228,228,220)); c.stamp(["RESCUE 1"],[14],-arc(f.ro,f.ra,0),f.al*-1+s.L1-160,f.reg==1,(92,26),bg=(150,18,20),fg=(238,236,226))
        c.wear(low=np.where(f.t,f.z-s.hem,np.where(q.arm,s.L-f.al,400.0)),mud=0.55)
class Trousers:
    kind="legs"; name="Fire_Trousers"
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f):
        q=P(); q.knee=box(arc(f.ro,f.ra,0),f.z-(s.zk-8),66,105,22); q.cuff=f.z-(s.lz+88); q.bandz=f.z-(s.zk-205); q.thigh=box(arc(f.ro,f.ra,78),f.z-(s.zk+225),70,92,9); q.tflap=box(arc(f.ro,f.ra,78),f.z-(s.zk+290),75,32,7); q.waist=(s.zw-42)-f.z; return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.8*noise(mm/60)+0.35*noise(mm/22+5); h=h+lay(f,q.knee,2.4,1.5)+lay(f,q.cuff,1.7)+lay(f,np.abs(q.bandz)-37.5,1.3,0.8)+lay(f,q.waist,2.0); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; return h+1.4*np.exp(-(se/3.0)**2)
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0225,0.0285,0.0500]),0.88); blk=np.maximum.reduce([sstep(0.6,-0.6,q.knee),sstep(0.6,-0.6,q.cuff)]); c.mix(blk,np.float32([0.0135,0.0140,0.0155])*(0.8+0.4*c.cord),0.80)
        d=q.bandz; y=sstep(37.5,36.8,np.abs(d)); c.mix(y,np.float32([0.50,0.57,0.035])*(1+0.08*c.fine[...,None]),0.72); c.tape(sstep(25.2,24.6,np.abs(d))); a=arc(f.ro,f.ra)
        for l,k in((np.abs(d)-35,a),(q.knee+4,f.z+a),(q.knee+9,f.z+a),(q.cuff+4,a),(f.z-s.lz-13,a),(np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra-6,f.z)): c.row(l,k,1.0,pitch=3.2,length=2.4,w=0.42)
        c.seams([q.knee,q.cuff,np.abs(d)-37.5]); c.wear(low=f.z-s.lz,mud=1.0)

class Boots:
    kind="legs"; name="Fire_Boots"; trim=np.float32([0.020,0.020,0.021])
    def __init__(s,b,i): s.top=i["top"]*1000; s.y=b.h("foot_l")[1]*1000; s.x=b.h("foot_l")[0]*1000; s.toe=b.V[b.foot][:,1].min()*1000
    def panel(s,reg,al,ro): return np.where(al<-14,8,np.where(np.abs(ro)<90,0,1))+10*np.where(reg<1.5,0,1)
    def parts(s,f): q=P(); q.sole=f.z-9; q.cap=f.y-(s.toe+66)-(f.z-20)*0.25; q.vamp=box(np.abs(f.x)-s.x-6,f.z-175,30,96,8); q.heel=np.where(f.z<95,(s.y+26)-f.y,99.0); q.back=np.where(np.abs(f.ro)>90,np.abs(180-np.abs(f.ro))*np.pi/180*f.ra-9,99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.5*noise(mm/40)+0.25*noise(mm/14+3); h=h-lay(f,-q.sole,0.0)+lay(f,q.cap,1.6,1.2)+lay(f,q.heel,1.4,1.2)+lay(f,q.back,1.2); g=np.where(f.z<8,-1.6*(np.sin((f.y+f.x*0.2)*2*np.pi/14)>0.55),0); cr=np.exp(-((f.y-(s.toe+98))/16)**2)*(f.z>40)*(f.z<100)*1.6*(ridge(np.stack([f.y/9,f.x/60,f.z/50],1))-0.5); return h+g+cr
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0150,0.0148,0.0150]),0.50); rub=np.maximum(sstep(0.6,-0.6,q.sole),sstep(0.6,-0.6,q.cap)); c.mix(rub,np.float32([0.020,0.020,0.021]),0.72); a=arc(f.ro,f.ra)
        for l,k in((q.cap-4,f.x+f.z),(q.cap-8,f.x+f.z),(q.heel-4,f.z+f.x),(q.back-4,f.z),(s.top-10-f.z,a),(s.top-30-f.z,a)): c.row(l,k,1.0-rub if l is not None else 1,pitch=3.0,length=2.2,w=0.40)
        c.seams([q.cap,q.heel,q.back,q.sole]); y=sstep(5.5,4.8,np.abs(s.top-20-f.z)); c.mix(y,np.float32([0.50,0.57,0.035]),0.7); sc=sstep(0.9,2.0,c.fine*0.6+c.mid*0.5)*np.clip(sstep(150,30,f.z),0,1); c.mix(sc*0.55,np.float32([0.085,0.080,0.074]),0.8); c.wear(low=f.z+70,mud=0.80)

def cloud(P,cell,seed):
    """Noise in the cloth's own space: no jump where two pieces meet."""
    from scipy.ndimage import map_coordinates
    r=np.random.default_rng(seed); G=r.random((40,40,40)).astype(np.float32); s=P.shape[:2]; q=P.reshape(-1,3).T; o=np.zeros(q.shape[1],np.float32)
    for i,a in enumerate((1.0,0.5,0.25)): o+=a*map_coordinates(G,q/cell*2**i+11.7*(i+1),order=1,mode="grid-wrap")
    return ((o-0.875)/0.122).reshape(s)
class Canvas:
    """Colours a band of the atlas. Lengths in mm; d = pixels per mm."""
    def __init__(s,n,d,cav,mmx,mmy,G,seed): s.shape=mmx.shape; s.d=d; s.cav=cav; s.big,s.mid,s.fine,s.pin=G; s.mmx,s.mmy=mmx,mmy; s.H=np.zeros(s.shape,np.float32); s.thr=np.zeros(s.shape,np.float32); s.gro=np.zeros(s.shape,np.float32); s.ao=np.ones(s.shape,np.float32); s.cord=(0.5+0.5*np.sin(mmx*2*np.pi/2.4)*np.sin(mmy*2*np.pi/2.4))[...,None].astype(np.float32); s.held=np.zeros(s.shape,np.float32)
    def base(s,c,r): wv=(0.90+0.10*np.sin((s.mmx+s.mmy)*2*np.pi/1.3))[...,None].astype(np.float32); s.col=c*wv*(1+0.10*s.pin+0.07*s.fine+0.08*s.big)[...,None]; s.rough=np.full(s.shape,r,np.float32)+0.03*s.fine
    def mix(s,m,c,r=None): m=np.asarray(m,np.float32); s.col=s.col*(1-m[...,None])+c*m[...,None]; s.rough=s.rough if r is None else s.rough*(1-m)+r*m
    def tape(s,m):
        hx=(0.5+0.5*np.cos(s.mmx*2*np.pi/3.0)*np.cos(s.mmy*2*np.pi/3.0)); cr=sstep(1.0,1.9,s.mid*0.6+s.fine*0.7)*0.8; g=np.float32([0.33,0.335,0.34])*(0.92+0.08*hx)[...,None]*(1-0.22*sstep(-0.4,1.6,s.big+0.4*s.mid))[...,None]; g=g*(1-cr[...,None])+np.float32([0.085,0.083,0.08])*cr[...,None]; s.mix(m,g,0.42)
    def row(s,dd,k,m=1.0,**o): t,hh,ho,gr=thread(dd,k,**o); s.H+=hh*m; s.thr=np.maximum(s.thr,t*m); s.gro=np.maximum(s.gro,gr*m)
    def seams(s,ds):
        for d in ds: e=np.exp(-((d-1.2)/2.0)**2); s.ao*=1-0.45*e; s.gro=np.maximum(s.gro,0.8*np.exp(-((d-0.8)/1.6)**2))
    def stamp(s,lines,sizes,tx,tz,m,size,bg=None,fg=(200,202,205),silver=False):
        k=6; w,h=size; im=Image.new("RGBA",(int(w*k),int(h*k)),(0,0,0,0) if bg is None else (*bg,255)); dr=ImageDraw.Draw(im); tot=sum(z*1.28 for z in sizes); y=(h-tot)/2
        for l,z in zip(lines,sizes):
            f=ImageFont.truetype(FONT,int(z*k*1.18)); q=dr.textlength(l,font=f); z2=z*min(1.0,(w-6)*k/max(q,1)); f=ImageFont.truetype(FONT,int(z2*k*1.18)); q=dr.textlength(l,font=f); dr.text(((w*k-q)/2,(y+z*0.14)*k),l,font=f,fill=(*fg,255),anchor="la"); y+=z*1.28
        a=np.asarray(im,np.float32)/255; px=((tx+w/2)*k).astype(np.float32); py=((h/2-tz)*k).astype(np.float32); r=cv2.remap(a,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); on=(m&(px>0)&(px<w*k-1)&(py>0)&(py<h*k-1)).astype(np.float32); al=r[...,3]*on
        wear=1-0.65*sstep(0.7,1.8,s.fine*0.7+s.mid*0.6)
        if silver: q=s.col.copy(); s.tape(al*wear)
        else: s.mix(al*(1-0.25*sstep(0.8,1.7,s.fine)),lin(r[...,:3]/np.maximum(r[...,3:4],1e-3)),0.78)
        if bg is not None: e=box(tx,tz,w/2,h/2,2); s.H+=np.where(m,0.8*sstep(0.5,-0.5,e),0); s.row(np.where(m,e+2.2,99.0),tx+tz,1.0,pitch=2.6,length=1.9,w=0.35)
    def wear(s,low,mud):
        c1,c2=s.cav; rid=np.clip(-c1,0,None); val=np.clip(c1,0,None); deep=np.clip(c2,0,None); fade=np.clip(0.55*sstep(0.10,0.8,rid+0.10*s.fine)+0.22*sstep(1.5,5.0,np.clip(-c2,0,None)),0,1); k=(fade*0.22)[...,None]; g=s.col.mean(2,keepdims=True); s.col=s.col*(1-k)+(s.col*1.4+0.055)*k; s.rough+=0.05*fade
        s.ao*=1-0.45*sstep(0.6,5.0,deep)-0.20*sstep(0.1,0.9,val); dirt=np.clip(0.45*sstep(0.12,0.9,val)+0.45*s.gro+0.35*sstep(0.4,1.8,s.big+0.5*s.mid),0,1); k=(dirt*0.42)[...,None]; s.col=s.col*(1-k)+np.float32([0.020,0.017,0.014])*k
        t=(s.thr*(1-0.3*sstep(0.9,1.7,s.fine)))[...,None]; s.col=s.col*(1-t)+(s.col*0.6+np.float32([0.05,0.052,0.058]))*(1+0.2*s.pin[...,None])*t
        clay=np.float32([0.235,0.150,0.090]); up=np.clip(sstep(330,10,low)+0.0,0,1); sp=sstep(1.9-1.75*up*mud,2.9-1.7*up*mud,s.fine*0.75+s.mid*0.55); film=np.clip(up**1.6*mud*(0.55+0.35*s.mid),0,0.8); m=np.clip(sp*0.75*np.clip(up*1.6+0.15,0,1)+film*0.6,0,0.9); m*=1-0.5*sstep(0.3,1.6,rid); s.col=s.col*(1-m[...,None])+clay*(0.75+0.18*s.pin+0.12*s.mid)[...,None]*m[...,None]; s.rough=s.rough*(1-m)+0.95*m; s.H+=0.25*sp*np.clip(up,0,1)
        du=(0.07*sstep(-0.2,1.8,s.big+0.25*s.mid))[...,None]; s.col=s.col*(1-du)+np.float32([0.26,0.225,0.19])*du
    def result(s): return np.clip(s.col,0.003,0.9).astype(np.float32),np.clip(s.rough,0.3,0.97).astype(np.float32),np.clip(s.ao,0.2,1).astype(np.float32),s.H.astype(np.float32)

def collar(X,N,loop,b,up=0.058,n=120,room=0.013):
    """A standing collar: from the neck's edge of the coat to a ring that follows the neck at some distance. Returns a grid part with (height, round) as fields."""
    c,nn,_=b.neck(); g=np.linspace(-180,180,n+1); R1,fr,le=b.ring(c+nn*up*0.95,nn,g); R1=np.convolve(np.concatenate([R1[-9:-1],R1,R1[1:9]]),np.ones(17)/17,"valid"); t=np.radians(g); dirn=np.cos(t)[:,None]*fr+np.sin(t)[:,None]*le
    p=X[loop]-c; a=np.degrees(np.arctan2(p@le,p@fr)); o=np.argsort(a); r0=np.interp(g,np.concatenate([a[o]-360,a[o],a[o]+360]),np.tile(np.linalg.norm(p-np.outer(p@nn,nn),axis=1)[o],3)); z0=np.interp(g,np.concatenate([a[o]-360,a[o],a[o]+360]),np.tile((p@nn)[o],3)); k=np.ones(9)/9; sm=lambda q: np.convolve(np.concatenate([q[-5:-1],q,q[1:5]]),k,"valid"); r0,z0=sm(r0),sm(z0); r1=R1+room+0.004*np.clip(np.cos(t),0,1); top=up+0.004*np.cos(t)*-1
    prof=[(-0.012,0.0035,-12),(0.0,0.0042,0),(0.016,0.0047,16),(0.036,0.0046,36),(0.90,0.0040,None),(1.0,0.0012,None),(1.0,-0.0030,None),(0.90,-0.0050,None),(0.030,-0.0055,None),(-0.006,-0.0060,None)]; rows=[]; hh=[up*1000*q for q in(0,)]; H=[-12,0,16,36,up*900,up*1000,up*1000+4,up*1000+10,up*1000+34,up*1000+66]
    for (h,o_,_),mm in zip(prof,H): q=h if abs(h)>0.5 else h/up; f=np.clip(q,0,1); f2=f**1.35; rr=r0+(r1-r0)*f2; zz=z0+(top-z0)*q if q>0 else z0+q*up; rows.append(c+dirn*(rr+o_)[:,None]+np.outer(zz,nn))
    return np.array(rows),g,np.array(H,float)
def band(X,N,loop,b,high=0.019,off=0.0040,thick=0.0040,n=132):
    """The ribbed band round the neck of a pullover: it goes on from the cloth's edge and lies on the skin like it. Returns a grid part with (way along the cloth, round)."""
    c,nn,_=b.neck(); g=np.linspace(-180,180,n+1); t=np.radians(g); fr=np.array([0,-1.0,0]); fr=nrm(fr-(fr@nn)*nn); le=np.cross(nn,fr); dirn=np.cos(t)[:,None]*fr+np.sin(t)[:,None]*le; k=np.ones(9)/9; sm=lambda q: np.convolve(np.concatenate([q[-5:-1],q,q[1:5]]),k,"valid")
    p=X[loop]-c; a=np.degrees(np.arctan2(p@le,p@fr)); o=np.argsort(a); at=lambda v: sm(np.interp(g,np.concatenate([a[o]-360,a[o],a[o]+360]),np.tile(v[o],3))); r0,z0=at(np.linalg.norm(p-np.outer(p@nn,nn),axis=1)),at(p@nn); S_,M_=np.vstack([b.V,b.FV]),np.vstack([b.N,b.FN]); keep=np.linalg.norm(S_-c,axis=1)<0.20; S_,M_=S_[keep],M_[keep]; kt=cKDTree(S_)
    def lay_(P,f):
        """Moved along the skin's normal to f metres over it (f None: how far it is)."""
        d,j=kt.query(P,k=10); w=1/(d+0.003)**2; w/=w.sum(1,keepdims=True); m=np.einsum("nk,nkj->nj",w,M_[j]); m/=np.linalg.norm(m,axis=1,keepdims=True); s=((P-np.einsum("nk,nkj->nj",w,S_[j]))*m).sum(1); return s if f is None else P+m*(f-s)[:,None]
    e=c+dirn*r0[:,None]+np.outer(z0,nn); s0=sm(lay_(e,None)); q_=lay_(e,0.0); up=lay_(e+0.012*nn-0.012*0.35*dirn,0.0)-q_; up/=np.linalg.norm(up,axis=1,keepdims=True); rows=[]; H=[]
    for f,o_ in((-0.32,1.0),(-0.30,1.0),(0.0,0.75),(0.25,0.45),(0.50,0.20),(0.75,0.05),(0.93,0.0)): rows.append(lay_(q_+up*high*f,o_*np.maximum(s0,off)+(1-o_)*off+thick*(0.35 if f<-0.31 else 1.0 if f>-0.31 else 0))); H.append(10+f*high*1000)
    for f,o_ in((1.0,off+thick*0.62),(1.0,off+thick*0.25),(0.90,off*0.55),(0.45,off*0.40)): rows.append(lay_(q_+up*high*f,np.full(n+1,o_))); H.append(H[-1]+(3 if f>0.95 else 9))
    R=np.array(rows)
    for i in range(len(R)): R[i]=np.stack([sm(R[i][:,k_]) for k_ in range(3)],1); R[i][-1]=R[i][0]
    H=np.array(H); H[-2:]=(78,90); return R,g,H
def turned_collar(X,N,loop,b,up=0.034,room=0.014,wide=0.056,points=0.018,open_=40.0,n=150,steep=0.0):
    """A collar that is folded down and lies open: from the jacket's neckline up behind the neck, over, and down onto the shoulders. Its ends point forward. steep: 1 for a long thin neck, behind
    which a flat fall would stand out into the air. Returns a grid part with (way along the cloth, round)."""
    c,nn,_=b.neck(); a=np.linspace(open_,360-open_,n); g=(a+180)%360-180; t=np.radians(g); k=np.ones(11)/11; sm=lambda q: np.convolve(np.concatenate([np.full(5,q[0]),q,np.full(5,q[-1])]),k,"valid"); R1,fr,le=b.ring(c+nn*up*0.95,nn,g); R1=sm(R1)+room; dirn=np.cos(t)[:,None]*fr+np.sin(t)[:,None]*le
    p=X[loop]-c; h=p@nn; m=h>-0.045; q=p[m]; ang=np.degrees(np.arctan2(q@le,q@fr)); rad=np.linalg.norm(q-np.outer(q@nn,nn),axis=1); o=np.argsort(ang); at=lambda v: sm(np.interp(g,np.concatenate([ang[o]-360,ang[o],ang[o]+360]),np.tile(v[o],3))); r0,z0=at(rad),at(h[m]); kt=cKDTree(X)
    front=np.clip((open_+38-np.minimum(a,360-a))/38,0,1)**1.5; w=wide+points*front; top=up*(1-0.30*front)
    def rest(P,off):
        """Onto the jacket, off metres over it."""
        d,j=kt.query(P,k=8); q_=1/(d+0.004)**2; q_/=q_.sum(1,keepdims=True); m_=np.einsum("nk,nkj->nj",q_,N[j]); m_/=np.linalg.norm(m_,axis=1,keepdims=True); s_=((P-np.einsum("nk,nkj->nj",q_,X[j]))*m_).sum(1); return P+m_*np.maximum(off-s_,0)[:,None]
    pt=lambda r,z: c+dirn*np.asarray(r)[:,None]+np.outer(z,nn); rows=[pt(r0-0.001,z0-0.014),pt(r0-0.001,z0),pt(0.5*(r0+R1),0.5*(z0+top)),pt(R1,top-0.004),pt(R1+0.0035,top+0.0015),pt(R1+0.0090,top-0.0015)]; last=rows[-1]
    for f in(0.30,0.55,0.80,1.0):
        bw=steep*((1-np.cos(t))/2)**1.5; q=pt(R1+0.009+w*f*(0.80-1.05*bw),top-0.0015-w*f*(0.62+0.35*bw)); q=q+fr*(front*points*0.9*f)[:,None]; rows.append(rest(q,0.0085-0.0030*f))
    e=rows[-1]; rows+= [rest(e-nn*0.0010,0.0030),0.55*e+0.45*rows[-3]-nn*0.0032]; R=np.array(rows)
    for i in range(2,len(R)): R[i]=np.stack([sm(R[i][:,k_]) for k_ in range(3)],1)
    L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(R[:,n//2],axis=0),axis=1))]); H=L/L[9]*58.5; H[10:]=(84.0,96.0); return R,g,H      # the row at 52 mm lies near its edge
def strip(rows,inner):
    """Grid (r,c,3) -> triangles facing away from its middle line, uv in metres."""
    m,n=rows.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); a=(i*n+j).ravel(); T=np.concatenate([np.stack([a,a+1,a+n+1],1),np.stack([a,a+n+1,a+n],1)]); v=rows.reshape(-1,3); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(rows[min(2,m-1)],axis=0),axis=1))]); y=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(rows[:,n//2],axis=0),axis=1))]); uv=np.stack(np.meshgrid(L,y),-1).reshape(-1,2); k=n*1; t=T[:n-1]; nn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
    if (nn*(v[t].mean(1)-inner)).sum()<0: T=T[:,::-1]
    return v,T,uv[T]

def finish(cache,garment,b,size=4096,tris_=38000,level=2,seed=5,spec=None):
    t0=time.time(); D=np.load("out/%s_%s.npz"%(cache,garment),allow_pickle=True); X,v0=D["X"],D["start"]; F=[tuple(int(i) for i in dict.fromkeys(f)) for f in D["F"]]; info=D["info"][0]; K=spec(b,info); tris_=getattr(K,'tris',tris_); sm=Smooth(len(X),F); X=sm(X,1,0.4); X,v0=even(X,v0,F,sm,getattr(K,'smooth',0.014)); (K.ready(X,v0,F) if hasattr(K,'ready') else None); reg,al,ro,ra=place(b,v0,K.kind)
    if garment=="coat": h0=X[:,2].min(); k=np.clip((h0+0.16-X[:,2])/0.16,0,1)**2*0.055; yc=X[X[:,2]<h0+0.1][:,1].mean(); X[:,0]*=1+k; X[:,1]=yc+(X[:,1]-yc)*(1+k)      # the skirt stands off a little
    over=[p for p in("out/%s_%s.npz"%(cache,k) for k in("coat","jacket","hoodie","cardigan","fieldjacket","driverjacket","buttoned","suit","anorak","rainshell","sweat","waxed","newsjacket","overcoat")) if os.path.exists(p)]
    if garment in("trousers","workpants","cargo","pyjama","jeans","slacks","flannels","slim","fieldpants","ownjeans","tucked") and over:                # what the coat's skirt covers is drawn in under it
        q=np.load(over[0],allow_pickle=True); Y=q["X"]; G=[tuple(int(i) for i in dict.fromkeys(f)) for f in q["F"]]; M=vnormals(Y,tris(G)); h0=Y[:,2].min(); axis=np.column_stack([np.zeros(len(Y)),np.full(len(Y),Y[Y[:,2]<h0+0.1][:,1].mean()),Y[:,2]])
        if (M*(Y-axis))[Y[:,2]<h0+0.25].sum()<0: M=-M
        kt=cKDTree(Y); rc=getattr(K,'reach',0.035); amt=np.clip((X[:,2]-(h0-rc))/(rc+0.010),0,1); amt=amt*amt*(3-2*amt)
        for _ in range(8): d_,j=kt.query(X,k=4); gap=((X[:,None]-Y[j])*M[j]).sum(2).max(1); D_=-M[j].mean(1)*(np.clip(gap+0.024,0,0.05)*amt*np.clip((rc+0.06-d_[:,0])/(rc*0.9+0.005),0,1))[:,None]; X=X+sm(D_,2,0.5)
    if garment in("jeans","slacks","slim","fieldpants","ownjeans") and os.path.exists("out/%s_ankle.npz"%cache):       # the leg falls over the shoe, not into it
        q=np.load("out/%s_ankle.npz"%cache,allow_pickle=True); Y=q["X"]; G=[tuple(int(i) for i in dict.fromkeys(f)) for f in q["F"]]; M=vnormals(Y,tris(G)); left=Y[:,0]>0; ax=np.where(left[:,None],np.append(Y[left&(Y[:,2]>0.10)].mean(0)[:2],0),np.append(Y[~left&(Y[:,2]>0.10)].mean(0)[:2],0)); high=Y[:,2]>0.09
        if ((M*(Y-ax))[high][:,:2]).sum()<0: M=-M
        kt=cKDTree(Y)
        for _ in range(8): d_,j=kt.query(X,k=4); gap=((X[:,None]-Y[j])*M[j]).sum(2).min(1); D_=M[j].mean(1)*(np.clip(0.0075-gap,0,0.03)*(d_[:,0]<0.04)*(np.clip((0.262-X[:,2])/0.075,0,1) if garment in('fieldpants','ownjeans') else X[:,2]<0.21)*np.clip((X[:,2]-0.02)/0.02,0,1))[:,None]*np.array([1,1,0.3]); X=X+sm(D_,2,0.5)
    T=tris(F); N=vnormals(X,T); c=X.mean(0)
    if (N*(X-np.column_stack([X[:,0]*0.6,np.full(len(X),c[1]),X[:,2]]))).sum()<0: F=[f[::-1] for f in F]; T=tris(F); N=-N
    mid=lambda a: np.array([np.median(a[list(f)]) for f in F]); fro=np.array([ro[f[0]] if max(ro[i] for i in f)-min(ro[i] for i in f)>180 else np.mean([ro[i] for i in f]) for f in F]); cut=settle(K.cut(X,F,N) if hasattr(K,'cut') else K.panel(mid(reg),mid(al),fro),F,len(X)); UV=unwrap(X,F,cut); names,W=weights(b,X,F,reg,K.kind)
    if hasattr(K,'rigid'): k=np.clip((X[:,1]*1000-K.back+4)/30,0,1)[:,None]; R=np.zeros_like(W); R[:,names.index(K.rigid)]=1; W=W*(1-k)+R*k      # the pack does not bend with his back
    Xh,Fh,UVh,_=mk.subdivide(X,F,UV,None,None,level); Vh,F2,_,_=mk.subdivide(v0,F,UV,None,None,level)
    if len(Fh)!=len(F2):                                                             # triangles were joined differently in the two shapes: take the way back to the first one from the points nearby
        q_,j=cKDTree(X).query(Xh,k=4); w_=1/(q_+1e-5)**2; w_/=w_.sum(1,keepdims=True); Vh=Xh+np.einsum("nk,nkj->nj",w_,(v0-X)[j])
    regh,alh,roh,rah=place(b,Vh,K.kind); Th=tris(Fh); Nh=vnormals(Xh,Th); 
    if (Nh*(Xh-X[cKDTree(X).query(Xh)[1]]+1e-9)).sum()==0 or (Nh*N[cKDTree(X).query(Xh)[1]]).sum()<0: Fh=[f[::-1] for f in Fh]; UVh=[u[::-1] for u in UVh]; Th=tris(Fh); Nh=vnormals(Xh,Th)
    Ch=np.array([[q[i] for i in t] for f,q in zip(Fh,UVh) for t in (((0,1,2),(0,2,3)) if len(f)==4 else ((0,1,2),))],float); f=fields(Vh,regh,alh,roh,rah); h=K.relief(f,Vh*1000); O=Xh+Nh*(h/1000)[:,None]; smh=Smooth(len(O),Fh); N1=vnormals(O,Th); cav=np.stack([((smh(O,k,0.5)-O)*N1).sum(1)*1000 for k in(12,110)],1)
    print(garment,"panels",len(set(cut)),"fine",len(O),"relief %.1f..%.1f mm"%(h.min(),h.max()),round(time.time()-t0,1),"s"); base=cKDTree(X); Wv=lambda p: W[base.query(p)[1]]
    parts=[dict(V=O,T3=Th,C=Ch,A=np.column_stack([Vh,regh,alh,roh,rah,cav,np.zeros(len(O))]))]
    loops=lipped(X,N,F); 
    for l in loops:
        p=X[l]; n=N[l]; top=K.kind=="top" and getattr(K,"collar",True) and np.linalg.norm(p.mean(0)-b.neck()[0])<0.07; nx=np.roll(p,-1,0); mid_=p.mean(0); L=np.concatenate([[0],np.cumsum(np.linalg.norm(nx-p,axis=1))])
        if K.kind=="top" and hasattr(K,'fold') and p[:,2].max()>b.neck()[0][2]-0.045:
            R,g,hh=turned_collar(X,N,l,b,**K.fold); v,T_,u=strip(R,R.mean((0,1))); q_=T_[len(T_)//2-1-(len(T_)//2-1)%(R.shape[1]-1)+(R.shape[1]-1)//2]; f_=np.cross(v[T_[:,1]]-v[T_[:,0]],v[T_[:,2]]-v[T_[:,0]]); m_=v[T_].mean(1); fall=(np.arange(len(T_))%(len(T_)//2)//(R.shape[1]-1)==7)
            if (f_[fall]*(m_[fall]-b.neck()[0]+np.array([0,0,0.20]))).sum()<0: T_,u=T_[:,::-1],u[:,::-1]
            A=np.zeros((len(v),10)); A[:,3]=5; A[:,4]=np.repeat(hh,R.shape[1]); A[:,5]=np.tile(g,R.shape[0]); A[:,6]=75; A[:,:3]=v; parts.append(dict(V=v,T3=T_,C=u,A=A,mm=True)); top=False
        if top: R,g,hh=band(X,N,l,b,**K.band) if hasattr(K,'band') else collar(X,N,l,b,**getattr(K,'stand',{})); v,T_,u=strip(R,R.mean((0,1))); A=np.zeros((len(v),10)); A[:,3]=5; A[:,4]=np.repeat(hh,R.shape[1]); A[:,5]=np.tile(g,R.shape[0]); A[:,6]=75; A[:,:3]=v; parts.append(dict(V=v,T3=T_,C=u,A=A,mm=True)); continue
        ins=(X[cKDTree(X).query(mid_+0)[1]]-mid_); w=np.exp(-(((L[:-1,None]-L[None,:-1]+L[-1]/2)%L[-1]-L[-1]/2)/0.02)**2); n=w@n; n/=np.linalg.norm(n,axis=1,keepdims=True); p=(w@p)/w.sum(1,keepdims=True)*0+p; al_=np.roll(p,-1,0)-np.roll(p,1,0); al_/=np.linalg.norm(al_,axis=1,keepdims=True); out=np.cross(al_,n); body=X[np.argsort(np.linalg.norm(X-mid_,axis=1))[:400]].mean(0)-mid_
        if (out@body).mean()>0: out=-out
        out=w@out; out/=np.linalg.norm(out,axis=1,keepdims=True); th=getattr(K,'thin',1.0); rows=[p+out*a*(1 if a<-0.003 else th)+n*c_*th for a,c_ in((0,0.0004),(0.0015,-0.0006),(0.0018,-0.0022),(0.0010,-0.0042),(-0.004,-0.0052),(-0.018,-0.0064),(-0.034,-0.0080))]; R=np.array(rows)
        for i_,c_ in((5,-0.0064*th),(6,-0.0080*th)):                                      # the inside of the hem goes along with the cloth: on a shoulder it would come out through it
            dd,jj=cKDTree(X).query(R[i_],k=6); ww=1/(dd+0.002)**2; ww/=ww.sum(1,keepdims=True); nn=np.einsum("nk,nkj->nj",ww,N[jj]); nn/=np.linalg.norm(nn,axis=1,keepdims=True); R[i_]=R[i_]-nn*(((R[i_]-np.einsum("nk,nkj->nj",ww,X[jj]))*nn).sum(1)-c_)[:,None]
        R=R; R=np.concatenate([R,R[:,:1]],1); v,T_,u=strip(R,mid_); k_=np.arange(len(n)); t_=T_[:len(n)]; g_=np.cross(v[t_[:,1]]-v[t_[:,0]],v[t_[:,2]]-v[t_[:,0]])
        if (g_*(n+out)[k_]).sum()<0: T_,u=T_[:,::-1],u[:,::-1]                 # the first row looks where the cloth looks
        A=np.zeros((len(v),10)); A[:,3]=6; A[:,4]=np.repeat(np.arange(len(rows)),R.shape[1])*4; A[:,6]=100; A[:,:3]=v; parts.append(dict(V=v,T3=T_,C=u*getattr(K,'lipuv',1.0),A=A,mm=True))              # lipuv below 1: a hem a metre long must not decide how fine the whole atlas is
    ab=float(os.environ.get("TD_ABOVE","9"))
    if ab<9:
        for p in parts: k=p["V"][p["T3"]][:,:,2].min(1)<ab; p["T3"]=p["T3"][k]; p["C"]=p["C"][k]
        parts=[p for p in parts if len(p["T3"])>20]
    if hasattr(K,'hide'):                                                            # what another garment covers is neither drawn nor painted
        k=~K.hide(parts[0]["V"][parts[0]["T3"]].mean(1)); parts[0]["T3"],parts[0]["C"]=parts[0]["T3"][k],parts[0]["C"][k]; print(garment,"covered",round(1-k.mean(),2))
    d,ch=gt.pack(parts,size,size,max(4,size//500)); p0=parts[0]; v,t,cc=decimate(p0["V"],p0["T3"],p0["px"]/1000,min(1,tris_/len(p0["T3"]))); game=[dict(V=v,T=t,C=cc*1000,W=Wv(v))]+[dict(V=p["V"],T=p["T3"],C=p["px"],W=Wv(p["V"])) for p in parts[1:]]
    att=[];uv=[]
    for p in parts: n=vnormals(p["V"],p["T3"]); a=np.column_stack([n,p["A"]]).astype(np.float32)[p["T3"]]; r_=a[:,:,6]; md=np.median(r_,axis=1); mix=(r_!=md[:,None]).any(1); j_=np.argmin(np.abs(r_[mix]-md[mix][:,None]),1); src=a[mix][np.arange(mix.sum()),j_][:,6:10]; aa=a[mix]; aa[:,:,6:10]=src[:,None,:]; a[mix]=aa; q=a[:,:,8]; big=(q.max(1)-q.min(1))>180; a[big,:,8]=q[big].mean(1)[:,None]*0+np.where(q[big]<0,q[big]+360,q[big]); a[:,:,6]=np.median(a[:,:,6],axis=1)[:,None]; att.append(a); uv.append(p["px"])
    im,mask=raster(np.concatenate(uv)/size,np.concatenate(att),size,size); del att; gc.collect(); rng=np.random.default_rng(seed); G=[noise2(size,size,c*d,rng,o) for c,o in((60,2),(16,3),(4.0,3),(1.2,2))]; col=[]
    for y in range(0,size,512):
        z=slice(y,y+512); I=im[z]; ro_=(I[...,8]+180)%360-180; ff=fields(I[...,3:6],I[...,6],I[...,7],ro_,I[...,9]); yy,xx=np.meshgrid(np.arange(y,y+I.shape[0],dtype=np.float32),np.arange(size,dtype=np.float32),indexing="ij"); c=Canvas(None,d,(I[...,10],I[...,11]),xx/np.float32(d),yy/np.float32(d),[g[z] for g in G],seed); c.big,c.mid=cloud(I[...,3:6],60,seed),cloud(I[...,3:6],16,seed+1); K.paint(ff,c); a=c.result(); r5,r6=(np.round(I[...,6])==5),(np.round(I[...,6])==6)
        if r5.any() or r6.any():
            c2=Canvas(None,d,(I[...,10]*0,I[...,11]*0),xx/np.float32(d),yy/np.float32(d),[g[z] for g in G],seed); c2.base(getattr(K,"trim",np.float32([0.0225,0.0285,0.0500])),0.86); hh=I[...,7]; (K.lip(ff,c2) if hasattr(K,'lip') else None); c2.row(np.where(r5,hh-8,99.0),np.radians(ro_)*75,1.0,pitch=3.2,length=2.4,w=0.42); c2.row(np.where(r5,hh-52,99.0),np.radians(ro_)*75,1.0,pitch=3.2,length=2.4,w=0.42)
            if K.kind=="top" and getattr(K,"tab",True): u=np.radians(ro_)*66-15; fl=np.where(r5&(hh<66),box(u,hh-24,33,38,5),99.0); c2.H+=1.6*sstep(1.4,-1.4,fl); c2.row(np.where(r5,fl+4,99.0),hh+u,1.0,pitch=3.2,length=2.4,w=0.42); c2.seams([fl])
            c2.wear(low=np.full(c2.shape,900,np.float32),mud=0.0); e=c2.result(); inside=np.where(r6,sstep(6,18,hh),np.where(r5,sstep(72,80,hh),0)); a=[np.where((r5|r6)[...,None] if q.ndim==3 else (r5|r6),w_*(1-0.55*inside[...,None] if q.ndim==3 else 1-0.5*inside*(i==2)),q) for i,(q,w_) in enumerate(zip(a,e))]
        col.append(a)
    col,rough,ao,H=[np.concatenate(a).astype(np.float32) for a in zip(*col)]; geo=im[...,:3].copy(); del im; gc.collect(); a=[];u=[]
    for g in game: T_,N_,s_=tangents(g["V"],g["T"],g["C"]/size); a.append(np.concatenate([T_,N_,s_[...,None]],2)); u.append(g["C"])
    tb,_=raster(np.concatenate(u)/size,np.concatenate(a),size,size); T_=tb[...,:3]; N_=tb[...,3:6]; N_/=np.maximum(np.linalg.norm(N_,axis=2,keepdims=True),1e-6); T_=T_-N_*(T_*N_).sum(2,keepdims=True); T_/=np.maximum(np.linalg.norm(T_,axis=2,keepdims=True),1e-6); B_=np.cross(N_,T_)*np.sign(tb[...,6:7]); n=geo/np.maximum(np.linalg.norm(geo,axis=2,keepdims=True),1e-6)
    ts=np.stack([(n*T_).sum(2),-(n*B_).sum(2),np.maximum((n*N_).sum(2),0.25)],2); del tb,T_,N_,B_,geo,n; Hs=cv2.GaussianBlur(H,(0,0),0.6); ts[...,0]-=cv2.Sobel(Hs,cv2.CV_32F,1,0,ksize=3)/8*d; ts[...,1]-=cv2.Sobel(Hs,cv2.CV_32F,0,1,ksize=3)/8*d; ts/=np.linalg.norm(ts,axis=2,keepdims=True); on=mask>0
    os.makedirs("tex",exist_ok=True); nm=K.name
    cv2.imwrite("tex/T_%s_BC.png"%nm,bleed((srgb(col)*255).round().astype(np.uint8),on)[...,::-1],[16,3]); cv2.imwrite("tex/T_%s_N.png"%nm,bleed((ts*127.5+127.5).round().clip(0,255).astype(np.uint8),on)[...,::-1],[16,3]); cv2.imwrite("tex/T_%s_ORM.png"%nm,bleed((np.dstack([ao,rough,np.zeros_like(ao)])*255).round().astype(np.uint8),on)[...,::-1],[16,3])
    for g in game: g["UV"]=g["C"]/size
    pickle.dump(dict(parts=game,names=names,name=nm,density=d),open("out/%s_%s.pkl"%(cache,garment),"wb"),protocol=4); print(garment,"game tris",sum(len(g["T"]) for g in game),"density %.2f px/mm"%d,"cover %.2f"%on.mean(),"colour",(srgb(col[on].mean(0))*255).round(),round(time.time()-t0,1),"s")
SPEC=dict(coat=Coat,trousers=Trousers,boots=Boots)
if __name__=="__main__":
    fb={"eli2":"/home/claude/work/cast/MH_Eli_Body.fbx","hale":"/home/claude/work/cast/MH_Hale_Body.fbx","osei":"/home/claude/work/cast/MH_Osei_Body.fbx","high":"MH_EliHigh_Body.fbx","eli":"MH_EliLow_Body.fbx","ruiz":"/home/claude/work/cast/MH_Ruiz_Body.fbx","ruiz2":"/home/claude/work/cast/MH_Ruiz_Body.fbx","lena":"/home/claude/work/cast/MH_Lena_Body.fbx","lenad":"/home/claude/work/cast/MH_Lena_Body.fbx","elid":"/home/claude/work/cast/MH_Eli_Body.fbx","theo2":"/home/claude/work/cast/MH_Theo_Body.fbx","rigger":"/home/claude/work/cast/MH_Carrick_Body.fbx","hana":"/home/claude/work/cast/MH_Priya_Body.fbx","story_a":"/home/claude/work/cast/MH_Joyce_Body.fbx","story_g":"/home/claude/work/cast/MH_Lyle_Body.fbx","moss":"/home/claude/work/cast/MH_Moss_Body.fbx","looter":"/home/claude/work/cast/MH_Looter_Body.fbx","ana":"/home/claude/work/cast/MH_Ana_Body.fbx","callum":"/home/claude/work/cast/MH_Callum_Body.fbx","joyce":"/home/claude/work/cast/MH_Joyce_Body.fbx","gareth":"/home/claude/work/cast/MH_Gareth_Body.fbx","theo":"/home/claude/work/cast/MH_Theo_Body.fbx","okafor":"/home/claude/work/cast/MH_Okafor_Body.fbx","carrick":"/home/claude/work/cast/MH_Carrick_Body.fbx","lyle":"/home/claude/work/cast/MH_Lyle_Body.fbx","priya":"/home/claude/work/cast/MH_Priya_Body.fbx"}[sys.argv[1]]; g=sys.argv[2]; sz=int(sys.argv[3]) if len(sys.argv)>3 else 2048; b=Body(fb,sys.argv[1]); sys.argv=sys.argv[:1]; sys.modules["dress"]=sys.modules["__main__"]
    if b.cache in("hale","osei"): Coat.who=b.cache.upper(); Coat.rank="FIREFIGHTER"
    if fb.endswith("Eli_Body.fbx") and b.cache!="elid": import eli; SPEC=dict(jacket=eli.Jacket,workpants=eli.Workpants,boots=eli.Workboots)
    if b.cache=="ana": import ana; SPEC=dict(cardigan=ana.Top,pyjama=ana.Pyjama,socks=ana.Socks)
    if b.cache=="looter": import looter; SPEC=dict(fieldjacket=looter.Jacket,cargo=looter.Pants,boots=looter.Boots,pack=looter.Pack)
    if b.cache in("callum","joyce","gareth"): import bus; SPEC=bus.SPEC[b.cache]
    if b.cache=="theo": import theo; SPEC=theo.SPEC
    if b.cache=="theo2": import theo_cave; SPEC=theo_cave.SPEC
    if b.cache=="rigger": import rigger; SPEC=rigger.SPEC                       # his body has Owen Carrick's measures
    if b.cache=="okafor": import okafor; SPEC=okafor.SPEC
    if b.cache=="carrick": import carrick; SPEC=carrick.SPEC
    if b.cache=="lyle": import lyle; SPEC=lyle.SPEC
    if b.cache=="ruiz2": import ruiz_own; SPEC=ruiz_own.SPEC
    if b.cache=="lena": import lena; SPEC=lena.SPEC
    if b.cache in("lenad","elid"): import lena_dive; SPEC=lena_dive.SPEC if b.cache=="lenad" else lena_dive.SPEC_ELI                   # Lena in her dry suit, 4.2
    if b.cache in("story_a","story_g"): import coats37; SPEC=coats37.SPEC_A if b.cache=="story_a" else coats37.SPEC_G
    if b.cache=="hana": import hana; SPEC=hana.SPEC                             # her body has Priya Shah's measures
    if b.cache=="priya": import priya; SPEC=priya.SPEC
    if b.cache=="moss": import moss; SPEC=dict(hoodie=moss.Top,cargo=moss.Cargo,boots=moss.HighTops)
    finish(sys.argv[0] and b.cache,g,b,size=sz,spec=SPEC[g])
