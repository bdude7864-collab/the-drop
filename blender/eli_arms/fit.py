"""Closes the hand round a cylinder: finds joint angles with no part inside another and the pads where they belong."""
import sys, json, numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from handlib import *

H=Hand("l"); F,T,P=H.B.T
dom=np.array(H.dom)
def part(*keys): return np.array([any(d.startswith(k) for k in keys) for d in dom])
Fc=[tuple(f) for f in H.F]
tri=np.array([t for f in Fc for t in ((f[0],f[1],f[2]),)+(((f[0],f[2],f[3]),) if len(f)==4 else ())])
def normals(V):
    n=np.cross(V[tri[:,1]]-V[tri[:,0]],V[tri[:,2]]-V[tri[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,tri[:,k],n)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
Nrest=normals(H.V)
# orientation check: normals point outwards
c=H.V[part("hand")].mean(0)
if ((H.V[part("hand")]-c)*Nrest[part("hand")]).sum(1).mean()<0: Nrest=-Nrest; tri=tri[:,::-1]
palm=part("hand","wrist") | part("index_metacarpal","middle_metacarpal","ring_metacarpal","pinky_metacarpal","thumb_01")
fing={f:part(f+"_01",f+"_02",f+"_03") for f in FINGERS}
# the thumb bends in its own frame: along the bone, towards its pad
t1,t2,t3=(H.h("thumb_0%d"%i) for i in (1,2,3))
d1,d2=norm(t2-t1),norm(t3-t2); bend=norm(d2-d1*(d2@d1)); TB=np.stack([d2,np.cross(bend,d2)*1.0,norm(bend-d2*(bend@d2))],1)
if np.linalg.det(TB)<0: TB[:,1]*=-1

import handlib
def deltas(pose):
    """Like Hand.deltas, but the thumb's last two joints turn in the thumb's own frame."""
    e="_l"; D=H.deltas(dict(pose,thumb=[(0,0,0)]*3))
    R=rot(H.B,*pose["thumb"][0]); p0=H.bones["thumb_01"+e]["head"]; t=p0-R@p0
    out={"thumb_01"+e:(R,t)}
    for j in (1,2):
        b="thumb_0%d%s"%(j+1,e); p0=H.bones[b]["head"]; p=R@p0+t
        R=R@rot(TB,*pose["thumb"][j]); t=p-R@p0; out[b]=(R,t)
    for n in list(D):
        if n.startswith("thumb"): del D[n]
    D.update(out)
    def get(n):
        if n in D: return D[n]
        q=H.bones[n]["parent"]
        if "_half" in n:
            up=H.bones[q]["parent"]; Ra,_=get(up); Rb,tb=get(q); p0=H.bones[n]["head"]; p=Rb@p0+tb
            Rh=slerp_half(Ra,Rb); D[n]=(Rh,p-Rh@p0); return D[n]
        D[n]=get(q); return D[n]
    for n in H.names:
        if n.startswith("thumb"): get(n)
    return D

def posed(pose): return H.skin(deltas(pose))

def fit(radius,glove,along,tilt=0.0,sink=0.0,thumb_target=None,ranges=None,verbose=True):
    """radius of the held thing (m), glove thickness (m), along: where its axis crosses the hand (m from the wrist along F), tilt: degrees the axis
    leans from T towards F, sink: how far it presses into the palm (m). Everything inside works in millimetres. Returns pose, a point of the axis, the axis."""
    rg=dict(mcp=(62,92),pip=(84,108),dip=(38,68),spread=(-9,12),cmcf=(-15,55),cmcs=(-60,25),cmct=(-45,60),tm=(5,45),ti=(8,60)); rg.update(ranges or {})
    ax=norm(T*np.cos(np.radians(tilt))+F*np.sin(np.radians(tilt))); reff=(radius+glove)
    V0=H.V; pV,pN=V0[palm],Nrest[palm]; pt=cKDTree(pV)
    def axis_gap(V,g):
        r=V-g; r=r-np.outer(r@ax,ax); return (np.linalg.norm(r,axis=1)-reff)*1000
    d=0.02
    for _ in range(12):                                                   # lay it on the palm
        g=H.wrist+F*along+P*d; d-=axis_gap(pV,g).min()/1000*0.9
    d-=sink; g=H.wrist+F*along+P*d
    if verbose: print("axis lies %.1f mm above the bones' plane"%(d*1000))
    def palm_gap(V):
        dd,i=pt.query(V); return ((V-pV[i])*pN[i]).sum(1)*1000-2000*glove, dd*1000
    pose={f:[(78,s,0),(98,0,0),(52,0,0)] for f,s in zip(FINGERS[:4],(-2,0,2,5))}; pose["thumb"]=[(0,0,0)]*3
    done=[]
    for k,f in enumerate(FINGERS[:4]):
        m=fing[f]; dm=dom[m]; tip=np.array([x.startswith(f+"_03") for x in dm]); far=np.array([x.startswith((f+"_02",f+"_03")) for x in dm])
        bnd=[rg["mcp"],rg["pip"],rg["dip"],rg["spread"]]; nat=np.array([80,99,54,(-3,0,3,7)[k]],float)
        ot=None
        if done:
            Vp=H.skin(deltas(pose)); Np=normals(Vp); q=fing[done[-1]]; ot=(cKDTree(Vp[q]),Vp[q],Np[q])
        def cost(x,full=False):
            x=np.clip(x,[b[0] for b in bnd],[b[1] for b in bnd]); p=dict(pose); p[f]=[(x[0],x[3],0),(x[1],0,0),(x[2],0,0)]
            V=H.skin(deltas(p))[m]; ga=axis_gap(V,g); gp,dd=palm_gap(V); near=(dd<18)&far
            c=(np.minimum(ga,0)**2).sum()/40+(np.minimum(np.where(near,gp,0),0)**2).sum()/60
            t=gp[near&tip].min() if (near&tip).any() else dd[tip].min()
            c+=0.35*max(t,0)**2+0.15*max(ga.min(),0)**2+0.012*(((x-nat)/np.array([1.2,1.0,1.0,0.6]))**2).sum()
            if ot is not None:
                e,i=ot[0].query(V); go=((V-ot[1][i])*ot[2][i]).sum(1)*1000-2000*glove
                go=np.where(e<0.012,go,0); c+=(np.minimum(go,0)**2).sum()/60
            return (c,ga.min(),t,x) if full else c
        best=min((minimize(cost,s,method="Nelder-Mead",options=dict(maxiter=220,xatol=0.15,fatol=1e-4,initial_simplex=np.vstack([s]+[s+np.eye(4)[j]*(-9,8,8,4)[j] for j in range(4)]))) for s in (nat,nat+np.array([-12,2,4,0]))),key=lambda r:r.fun)
        c_=cost(best.x,True); x=c_[3]; pose[f]=[(float(x[0]),float(x[3]),0.0),(float(x[1]),0.0,0.0),(float(x[2]),0.0,0.0)]; done.append(f)
        if verbose: print(f,x.round(1),"cost %.1f, gap to it %.1f mm, tip to the palm %.1f mm"%(c_[0],c_[1],c_[2]))
    V=H.skin(deltas(pose)); N=normals(V); others=(fing["index"]|fing["middle"]|fing["ring"]|palm)&~part("thumb"); ot=cKDTree(V[others]); oV,oN=V[others],N[others]
    m=fing["thumb"]&~part("thumb_01"); dm=dom[m]; tip=np.array([x.startswith("thumb_03") for x in dm])
    Di=deltas(pose); at=lambda b: Di[b+"_l"][0]@H.bones[b+"_l"]["head"]+Di[b+"_l"][1]
    # the pad lies on the outside of the index finger's middle bone and reaches for the middle finger's
    target=thumb_target(at) if thumb_target else 0.5*(0.5*(at("index_02")+at("index_03"))+0.5*(at("middle_02")+at("middle_03")))+P*0.006
    pad0=(H.V[m]-H.h("thumb_03"))@TB[:,2]; pad=tip&(pad0>np.percentile(pad0[tip],70))      # the ball of the thumb
    bnd=[rg["cmcf"],rg["cmcs"],rg["cmct"],rg["tm"],rg["ti"]]
    def cost(x,full=False):
        x=np.clip(x,[b[0] for b in bnd],[b[1] for b in bnd]); p=dict(pose); p["thumb"]=[(x[0],x[1],x[2]),(x[3],0,0),(x[4],0,0)]
        Vt=H.skin(deltas(p))[m]; dd,i=ot.query(Vt); gp=((Vt-oV[i])*oN[i]).sum(1)*1000-2000*glove; near=dd<0.02
        c=(np.minimum(np.where(near,gp,0),0)**2).sum()/60+0.10*(((Vt[pad].mean(0)-target)*1000)**2).sum()
        c+=0.01*((x[2]/2)**2+((x[3]-24)/1.2)**2+((x[4]-34)/1.2)**2+(x[0]/3)**2+(x[1]/3)**2)
        return (c,gp[near].min() if near.any() else 99,np.linalg.norm(Vt[pad].mean(0)-target)*1000,x) if full else c
    starts=[np.array(s,float) for s in ((25,-20,10,25,35),(35,-35,30,25,35),(10,-40,-10,20,40),(45,-10,0,30,30))]
    best=min((minimize(cost,s,method="Nelder-Mead",options=dict(maxiter=420,xatol=0.15,fatol=1e-4,initial_simplex=np.vstack([s]+[s+np.eye(5)[j]*(10,-10,12,8,8)[j] for j in range(5)]))) for s in starts),key=lambda r:r.fun)
    c_=cost(best.x,True); x=c_[3]; pose["thumb"]=[(float(x[0]),float(x[1]),float(x[2])),(float(x[3]),0.0,0.0),(float(x[4]),0.0,0.0)]
    if verbose: print("thumb",x.round(1),"cost %.1f, nearest %.1f mm, ball off its place by %.1f mm"%c_[:3])
    return pose,g,ax

if __name__=="__main__":
    pose,g,ax=fit(0.00525,0.0018,0.084,tilt=8.0,sink=0.002)
    json.dump(dict(pose=pose),open("grip_rope.json","w"))
    V=posed(pose); items=[(V,H.F,(0.5,0.33,0.26),0.5),(*tube(g-ax*0.25,g+ax*0.25,0.00525),(0.8,0.75,0.6),0.6)]
    render(items,"g_back.png",H.wrist-F*0.28+T*0.22-P*0.12,H.wrist+F*0.06+P*0.01,lens=80,up=T,light=tuple(-F*0.2+T*0.5-P*0.3))
    render(items,"g_palm.png",H.wrist+F*0.12+P*0.38+T*0.10,H.wrist+F*0.06+P*0.02,lens=80,up=T,light=tuple(F*0.2+T*0.4+P*0.4))
    from PIL import Image
    im=[Image.open(n).convert("RGB") for n in("g_back.png","g_palm.png")]
    s=Image.new("RGB",(1400,600)); [s.paste(x,(i*700,0)) for i,x in enumerate(im)]; s.save("g1.jpg",quality=86)
