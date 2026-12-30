"""THE DROP - the rope gear held in front of the eyes: hand ascender, descender with its karabiner, chest ascender.
python3 gear.py HandAscender|Descender|Croll [size]  -> out/<name>.pkl, tex/T_Gear_<name>_{BC,N,ORM}.png
Shapes are signed distances in millimetres (sdf.py). The game mesh, its normals, the wear on the edges and the dirt in the corners all come from them.
Frame: the rope runs along +z through the origin, +x looks at the climber, +y is the climber's right. No maker's shapes or marks: function only."""
import sys, os, time, pickle, gc, numpy as np, cv2
sys.path.insert(0,"/home/claude/work/hands")
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
from PIL import Image, ImageDraw, ImageFont
from sdf import *
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
class Flat:
    """A flat outline's distance on a fine grid, so that every later question costs one look-up."""
    def __init__(s,f,y0,y1,z0,z1,h=0.2): s.o=np.array([y0,z0]); s.h=h; ys=np.arange(y0,y1+h,h,dtype=f32); zs=np.arange(z0,z1+h,h,dtype=f32); Y,Z=np.meshgrid(ys,zs,indexing="ij"); s.g=np.asarray(f(Y,Z),f32); s.lo=(y0,z0); s.hi=(ys[-1],zs[-1])
    def __call__(s,y,z):
        yy=np.clip(y,s.lo[0],s.hi[0]); zz=np.clip(z,s.lo[1],s.hi[1]); return map_coordinates(s.g,[(yy-s.o[0])/s.h,(zz-s.o[1])/s.h],order=1)+L(y-yy,z-zz)
def pts(*a): return np.array(a,float)
def X(p): return p[:,0],p[:,1],p[:,2]
# ------------------------------------------------------------------------------------------------ pieces shared by the two ascenders
def channel(xz):
    """The sheet folded round the rope: up from the plate behind it, round its right side, back in front."""
    prof=pts((-10,-8),(-10,4.2),(-8.6,8.2),(-5.2,10.4),(-1,10.9),(3.4,10.4),(7.0,8.4),(8.9,5.0),(9.2,1.6)); F=Flat(lambda a,b: line(a,b,spline(prof,6,False),2.0),-20,20,-20,20,0.15); K=Flat(lambda a,b: poly(a,b,xz,4.0),-20,20,min(q[1] for q in xz)-8,max(q[1] for q in xz)+8,0.25)
    return lambda p: both(F(p[:,0],p[:,1]),K(p[:,0],p[:,2]),0.8)
CAM=pts((-31,6),(-19,3.5),(-9.5,15),(-6.4,29),(-6.8,43),(-12,50.5),(-21,46),(-30,28))
def cam(dz):
    F=Flat(lambda a,b: poly(a,b,CAM,4.0),-45,12,-10,64)
    def f(p):
        x,y,z=p[:,0],p[:,1],p[:,2]-dz; d=ext(F(y,z),x,-6.0,7.0,0.9); d=cut(d,ext(box2(y,z,(-6,31),(9.5,13.5),3),x,-1.6,1.6),0.3)
        for i,zz in enumerate(np.arange(18,46,4.6)):
            yy=np.interp(zz,[15,29,43,50],[-9.5,-6.4,-6.8,-11])
            for xx in((-4.0,4.6) if i%2==0 else (-2.6,3.4)):
                q=(y-yy)*0.90-(z-zz)*0.43; r=L(x-xx,(y-yy)*0.43+(z-zz)*0.90); d=np.minimum(d,np.maximum(r-1.45*np.clip(1-q/3.0,0.12,1.4),np.abs(q-0.8)-1.9))
        return cut(d,rod(p-[0,0,dz],"x",(-24,14),4.4,-20,20),0.0)
    return f
def axle(dz): return lambda p: cut(join(join(rod(p,"x",(-24,14+dz),4.2,-14,10),rod(p,"x",(-24,14+dz),7.4,7.4,10.4,1.1)),rod(p,"x",(-24,14+dz),7.0,-15.6,-12,1.2)),L(p[:,0]-14.6,p[:,1]+24,p[:,2]-14-dz)-5.2,0.4)
def catch(dz):
    F=Flat(lambda a,b: poly(a,b,pts((-28,31),(-19,43),(-31,57),(-49,61),(-55,53),(-41,44)),3.2),-70,0,15,80)
    def f(p): x,y,z=p[:,0],p[:,1],p[:,2]-dz; s=(y+z*0.25)*-1; rib=0.55*np.sin((s-26)*2*np.pi/3.4)*sstep_(25,30,s)*sstep_(45,41,s); return ext(F(y,z),x,-1.5,9.0+rib,1.6)
    return f
def spring(dz):
    def f(p):
        x,y,z=p[:,0],p[:,1]+24,p[:,2]-14-dz; r=L(y,z); a=np.arctan2(z,y); return np.minimum(L(r-6.0,(x-7.6+0*a))-0.55,L(r-6.0,x+6.6)-0.55)
    return f
def maillon(c,w=9.5,h=22.0,t=2.9):
    """A steel quick link hanging in a hole, seen edge on."""
    def f(p):
        x,y,z=p[:,0]-c[0],p[:,1]-c[1],p[:,2]-c[2]; ring=L(box2(x,z,(0,-h+4),(w,h),w),y)-t; nut=np.maximum(hexa(x-w,y,(0,0),4.4),np.abs(z+h-4)-6.5); return np.minimum(ring,both(nut,L(x-w,y)-4.9,0.3))
    return f
# ------------------------------------------------------------------------------------------------ hand ascender
def hand_ascender():
    O=spline([(13,60),(9,74),(-10,81),(-35,75),(-52,56),(-66,24),(-83,-6),(-91,-40),(-93,-90),(-89,-132),(-74,-150),(-48,-153),(-22,-151),(-10,-140),(-9,-116),(-13,-70),(-12,-24),(2,-9),(13,4)],7)
    H=spline([(-29,-26),(-25,-60),(-25,-100),(-31,-121),(-46,-126),(-60,-119),(-66,-90),(-65,-50),(-59,-27),(-44,-18)],8)
    F=Flat(lambda a,b: cut(cut(np.maximum.reduce([poly(a,b,O),-poly(a,b,H)]),np.minimum.reduce([circle(a,b,(-21,63),8.2),circle(a,b,(-67,-138.5),6.4),circle(a,b,(-27,-138),8.4),circle(a,b,(-57,14),6.0)]),0.0),np.full_like(a,1e3)),-105,25,-165,95); ch=channel(pts((-14,-11),(-4,-11),(6,1),(13,10),(13,58),(6,69),(-4,79),(-14,79)))
    def frame(p): x,y,z=X(p); return join(ext(F(y,z),x,-12,-8,0.8),ch(p),1.2)
    def grip(p):
        x,y,z=X(p); u=np.clip((z+71)/57,-1.1,1.1); yc=-77.5+2.5*u*u; end=np.exp(-((np.abs(u)-1)/0.10)**2); inn=y>yc; hy=np.where(inn,15.0-2.3*np.cos((z+47)*2*np.pi/22.5)*(np.abs(u)<0.92),15.5+2.2*(1-u*u))+3.0*end; hx=12.6+1.0*(1-u*u)+2.2*end; q=((np.abs(x+10)/hx)**2.5+(np.abs(y-yc)/hy)**2.5+1e-9)**(1/2.5); d=(q-1)*12; d=both(d,np.abs(z+71)-58,5.0); return np.minimum(d,1e3)+0.35*np.exp(-((x+10)/0.7)**2)
    def tape(p): x,y,z=X(p); return both(frame(p)-0.45-0.15*np.sin(z*1.9+y*0.4),np.maximum(np.abs(z+88)-9.5,y+5),0.15)
    P=[("frame",frame,(-14.5,13.5,-95,15.5,-155.5,83.5),0.5,"blue",30000),("grip",grip,(-27,8,-98.5,-54,-131,-11),0.7,"rubber",5200),("cam",cam(0),(-8,9,-33,-1,1,53),0.4,"steel",5600),("axle",axle(0),(-17,12,-33,-15,5,23),0.4,"steel",1500),("catch",catch(0),(-3,11.5,-57,-17,29,63),0.4,"plastic",2200),("spring",spring(0),(-8,9,-32,-16,6,22),0.3,"steel",900),("tape",tape,(-13.5,-6,-30,-4,-99,-77),0.35,"tape",1400),("link",maillon((-10,-27,-138)),(-24,4,-33,-21,-181,-128),0.4,"steel",3000)]
    text=[("\u00d8 8\u201313",-43.5,25.6,3.3),("EN 567",-42.5,20.6,2.8),("\u25b2",-39.5,13.4,6.0),("UP",-39.5,7.6,3.4),("LEFT",-66,2.5,3.6),("0148",-47,-145.0,3.0)]
    return dict(parts=P,text=text,textx=-8.0,rope=(-11,79),hold="grip")
# ------------------------------------------------------------------------------------------------ chest ascender
def croll():
    dz=-22; O=spline([(13,40),(8,52),(-9,60),(-26,54),(-34,34),(-36,4),(-33,-30),(-24,-52),(-9,-58),(4,-50),(10,-34),(13,-20)],8); F=Flat(lambda a,b: cut(poly(a,b,O),np.minimum(circle(a,b,(-13,46),7.6),circle(a,b,(-10,-43),8.8))),-60,30,-80,80); ch=channel(pts((-14,-35),(-4,-35),(6,-24),(13,-15),(13,30),(6,40),(-4,48),(-14,48)))
    def frame(p): x,y,z=X(p); return join(ext(F(y,z),x,-12,-8,0.8),ch(p),1.2)
    P=[("frame",frame,(-14.5,13.5,-38,15.5,-60,62),0.45,"hard",9000),("cam",cam(dz),(-8,9,-33,-1,1+dz,53+dz),0.4,"steel",5600),("axle",axle(dz),(-17,12,-33,-15,5+dz,23+dz),0.4,"steel",1500),("catch",catch(dz),(-3,11.5,-57,-17,29+dz,63+dz),0.4,"plastic",2200),("spring",spring(dz),(-8,9,-32,-16,6+dz,22+dz),0.3,"steel",900)]
    return dict(parts=P,text=[("EN 567",-21.5,-22.5,2.4),("\u00d8 8\u201311",-21.5,-26.6,2.4)],textx=-8.0,rope=(-35,48),hold=None)
# ------------------------------------------------------------------------------------------------ descender
def descender():
    B=spline([(-30,60),(-16,84),(10,88),(31,73),(40,40),(38,-10),(34,-50),(20,-82),(0,-92),(-20,-84),(-31,-56),(-34,0)],8); T=spline([(-27,54),(-14,77),(9,81),(27,67),(35,38),(33,-8),(30,-46),(18,-75),(0,-85),(-18,-77),(-28,-52),(-30,0)],8); hole=(0,-62); up,lo=(12.5,28.0),(-12.5,-22.0)
    Fb=Flat(lambda a,b: cut(poly(a,b,B),circle(a,b,hole,10.5)),-60,70,-110,105); Ft=Flat(lambda a,b: cut(poly(a,b,T),np.minimum.reduce([circle(a,b,hole,10.5),seg(a,b,(-15,34),(-9,52),4.2),seg(a,b,(19,-18),(16,-36),4.2)])),-60,70,-110,105)
    lever=spline([(-4,40),(12,49),(31,49),(46,33),(54,4),(57,-30),(54,-62),(49,-74)],8,False); wid=np.interp(np.linspace(0,1,len(lever)),[0,0.2,0.5,0.8,1],[6.5,7.5,8.4,9.2,7.2])
    def lev(a,b):
        d=np.full(a.shape,1e9,f32)
        for i in range(len(lever)-1): q=seg(a,b,lever[i],lever[i+1]); d=np.minimum(d,q-(wid[i]+wid[i+1])/2)
        return d
    Fl=Flat(lev,-20,75,-95,75,0.25)
    def bob(c): return lambda p: both(L(p[:,1]-c[0],p[:,2]-c[1])-(12.3+5.2*np.clip(np.abs(p[:,0])/16.4,0,1)**2.4),np.abs(p[:,0])-16.4,0.8)
    def bolt(c): return lambda p: cut(join(rod(p,"x",c,10.0,20.8,22.4,0.5),rod(p,"x",c,7.2,20.8,27.0,1.0)),np.maximum(hexa(p[:,1],p[:,2],c,3.05),23.6-p[:,0]),0.25)
    def nut(c): return lambda p: both(np.maximum(hexa(p[:,1],p[:,2],c,6.6),np.abs(p[:,0]+23.5)-3.2),L(p[:,1]-c[0],p[:,2]-c[1])-7.4,0.4)
    def front(p): return ext(Ft(p[:,1],p[:,2]),p[:,0],17,21,1.0)
    def back(p): return ext(Fb(p[:,1],p[:,2]),p[:,0],-21,-17,1.0)
    def bush(p): r=L(p[:,1]-hole[0],p[:,2]-hole[1]); a=np.minimum(np.maximum(np.abs(r-9.7)-1.3,np.abs(p[:,0]-19)-3.0),np.maximum(np.abs(r-9.7)-1.3,np.abs(p[:,0]+19)-3.0)); return a
    def lever3(p):
        x,y,z=X(p); w=13.0-3.0*sstep_(30,60,z); groove=1.0*np.exp(-((np.abs(x)-0)/2.2)**2)*(z<30)*(z>-66); return ext(Fl(y,z)+groove*0+0.55*np.maximum(np.sin((z+5)*2*np.pi/7.0),0)*(y>50)*(z<0)*(z>-60),x,-w,w,5.0)
    def latch(p): return np.minimum(ext(poly(p[:,1],p[:,2],pts((-11,-46),(-24,-55),(-26,-70),(-15,-76),(-12,-62)),3.0),p[:,0],21.0,25.2,1.4),rod(p,"x",(-15.5,-53),2.6,24,26.2,0.6))
    cz=-62-10.5+5.4-50
    def krab(p):
        x,y,z=X(p); d=L(box2(x,z,(0,cz),(29,50),27),y)-5.3; d=np.where((x>0)&(np.abs(z-cz)<34),np.maximum(d,-np.maximum(np.abs(np.abs(z-cz)-30)-0.35,0.0+4.7-L(x-29,y))),d); return d
    def sleeve(p): x,y,z=X(p); r=L(x-29,y); a=np.arctan2(y,x-29); k=np.abs(z-cz+1)<11; return both(r-(8.3+0.38*np.cos(20*a)*k),np.abs(z-cz+1)-15.5,1.0)
    P=[("back",back,(-23,-15,-37,43,-95,91),0.5,"hard",3600),("front",front,(15,23,-33,38,-88,84),0.45,"hard2",5200),("up",bob(up),(-17.5,17.5,-7,32,8,48),0.6,"steel",3000),("lo",bob(lo),(-17.5,17.5,-32,7,-42,-2),0.6,"alu",3000),("bolt1",bolt(up),(20,28,1,24,16.5,39.5),0.3,"steel",1500),("bolt2",bolt(lo),(20,28,-24,-1,-33.5,-10.5),0.3,"steel",1500),("nut1",nut(up),(-28,-20,3,22,18,38),0.5,"steel",300),("nut2",nut(lo),(-28,-20,-22,-3,-32,-12),0.5,"steel",300),("bush",bush,(-23,23,-12,12,-74,-50),0.4,"steel",1600),("lever",lever3,(-14.5,14.5,-12,68,-83,60),0.7,"rubber",5200),("latch",latch,(19.5,27.5,-29,-8,-79,-43),0.35,"plastic",1500),("krab",krab,(-36,36,-7,7,cz-57,cz+57),0.5,"steel",4200),("sleeve",sleeve,(19,39,-10,10,cz-18,cz+16),0.35,"alu",3600)]
    text=[("EN 341 / 2A",4,67.6,2.7),("EN 12841 / C",4,63.4,2.7),("\u00d8 10\u201311.5",4,59.2,2.7),("MAX 150 kg",18,-3,2.3)]
    return dict(parts=P,text=text,textx=21.0,rope=(-92,88),hold=None,path=True)
def sstep_(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
# ------------------------------------------------------------------------------------------------ helmet
def helmet():
    """A rope worker's helmet with its lamp. Millimetres from the middle of the skull: +x is where the face looks, +y to its left, +z up."""
    R=np.float32([134,110,121]); st_=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
    def dome(p,ribs=True):
        q=p/R; k0=np.sqrt((q*q).sum(1))+1e-6; k1=np.sqrt(((p/(R*R))**2).sum(1))+1e-9; d=k0*(k0-1)/k1
        if ribs: y=np.abs(p[:,1]); d=d-st_(18,62,p[:,2])*st_(118,84,np.abs(p[:,0]))*(3.0*np.exp(-(y/10.5)**4)+2.2*np.exp(-((y-41)/8.0)**4))
        return d
    low=lambda x: np.interp(x,[-150,-105,-55,0,48,95,150],[-46,-44,-26,-9,-4,4,8])
    slots=[(c,sg) for c in(-46,0,44) for sg in(0,)]
    def vents(p): x,y,z=X(p); return np.maximum(np.minimum.reduce([box2(x-0.35*(z-66),z,(c,66-0.0016*c*c*2),(13.5,4.6),4.4) for c,_ in slots]),42-np.abs(y))
    def shell(p):
        x,y,z=X(p); d=dome(p); h=z-low(x); body=np.maximum(np.abs(d+1.7)-1.7,-h); lip=L(np.maximum(np.abs(d-0.4)-1.6,0),h+0.4)-2.3
        e=(L(x/134.0,y/110.0)-1)*121-2.0-15.0*st_(28,128,x); zp=low(x)+0.5-0.0016*y*y*st_(40,110,x)+0.10*(134-x)*st_(40,110,x); peak=np.maximum.reduce([np.abs(z-zp)-1.6,e,24-x,-d-1.5]); peak=join(peak,np.maximum(L(e,z-zp)-2.1,24-x),1.2)
        return cut(join(join(body,lip,2.5),peak,5.0),vents(p),1.0)
    def shut(p): x,y,z=X(p); return np.maximum(np.abs(dome(p,False)+4.8)-0.8,np.maximum(box2(x,z,(0,64),(72,11),6),40-np.abs(y)))
    def foam(p): x,y,z=X(p); d=dome(p,False); return both(np.maximum(d+4.6,-(d+17.0)),-(z-low(x)-7.0),3.0)
    def band(p): x,y,z=X(p); e=(L(x/104.0,y/83.0)-1)*92; c=low(x)*0.55-12; return both(np.abs(e)-1.3,np.abs(z-c)-13.0,0.8)
    def pad(p): x,y,z=X(p); e=(L(x/104.0,y/83.0)-1)*92; c=low(x)*0.55-12; return both(np.abs(e+3.6)-2.4,np.abs(z-c)-14.5+0.02*np.maximum(-x,0),2.0)+1e3*0
    def knob(p): t=np.arctan2(p[:,2]+37,p[:,1]); return join(rod(p,"x",(0,-37),17.0+0.6*np.cos(18*t),-121,-105,2.5),both(box2(p[:,1],p[:,2],(0,-37),(38,14),8),np.abs(p[:,0]+103)-3.0,1.0))
    tz=lambda x: 33.0-0.085*x
    def strap(p): x,y,z=X(p); d=dome(p); return both(np.abs(d-1.1)-0.95,np.abs(z-tz(x))-12.0,0.5)
    def lamp(p):
        x,y,z=X(p); c=np.float32([146,0,24]); q=np.stack([(x-c[0])*0.985+(z-c[2])*0.17,y,(z-c[2])*0.985-(x-c[0])*0.17],1); b=lambda h,r: L(*(np.maximum(np.abs(q[:,i])-h[i]+r,0) for i in range(3)))+np.minimum(np.max([np.abs(q[:,i])-h[i]+r for i in range(3)],0),0)-r
        box=b((14,32,19),7.5); ring=np.maximum(L(q[:,1]-11.5,q[:,2])-13.8,np.abs(q[:,0]-14)-2.6); r2=np.maximum(L(q[:,1]+15.5,q[:,2])-9.6,np.abs(q[:,0]-14)-2.0); d=join(box,np.minimum(ring,r2),1.0); d=cut(d,np.maximum(L(q[:,1]-11.5,q[:,2])-11.8,13.2-q[:,0]),0.4); d=cut(d,np.maximum(L(q[:,1]+15.5,q[:,2])-7.8,13.2-q[:,0]),0.4); fins=np.where((q[:,0]<4)&(np.abs(q[:,1])<26),0.7*np.maximum(np.sin(q[:,1]*2*np.pi/5.2),0)*st_(17.5,19,np.abs(q[:,2])),0); return np.minimum(d-fins,np.maximum(L(q[:,1]+1.5,q[:,0]-2)-6.0,np.abs(q[:,2]-19.5)-3.2))
    def lens(p):
        x,y,z=X(p); c=np.float32([146,0,24]); q=np.stack([(x-c[0])*0.985+(z-c[2])*0.17,y,(z-c[2])*0.985-(x-c[0])*0.17],1); a=np.maximum(L(q[:,1]-11.5,q[:,2])-11.7,np.abs(q[:,0]-13.0-0.012*(136-L(q[:,1]-11.5,q[:,2])**2))-0.8); b=np.maximum(L(q[:,1]+15.5,q[:,2])-7.7,np.abs(q[:,0]-13.4)-0.8); return np.minimum(a,b)
    def pack(p): x,y,z=X(p); q=np.stack([x+140,y,z-44.5],1); h=(12.5,37,22); r=8; return L(*(np.maximum(np.abs(q[:,i])-h[i]+r,0) for i in range(3)))+np.minimum(np.max([np.abs(q[:,i])-h[i]+r for i in range(3)],0),0)-r
    def clips(p):
        o=[]
        for a in(38,-38,142,-142):
            u=np.float32([np.cos(np.radians(a)),np.sin(np.radians(a))]); s_=p[:,0]*u[0]+p[:,1]*u[1]; t=-p[:,0]*u[1]+p[:,1]*u[0]; d=dome(p); zc=tz(p[:,0]); o.append(np.maximum.reduce([np.abs(t)-7.0,np.maximum(np.abs(p[:,2]-zc)-17.0,-np.maximum(12.8-np.abs(p[:,2]-zc),2.4-d)),np.abs(d-2.2)-2.6,-s_])+0.0)
        return np.minimum.reduce(o)
    P=[("shell",shell,(-142,166,-126,126,-54,130),1.1,"shell",26000),("shut",shut,(-84,84,-108,108,44,84),0.9,"dark",2600),("foam",foam,(-132,132,-108,108,-44,118),1.6,"foam",3600),("band",band,(-110,110,-90,90,-56,14),0.9,"dark",3000),("pad",pad,(-110,110,-90,90,-58,16),1.1,"foam",2600),("knob",knob,(-124,-98,-42,42,-58,-16),0.6,"dark",2600),("strap",strap,(-142,142,-118,118,4,62),0.9,"elastic",6500),("lamp",lamp,(126,166,-36,36,-2,54),0.5,"dark",7000),("lens",lens,(152,164,-26,26,2,46),0.35,"lens",1400),("pack",pack,(-155,-125,-39,39,20,69),0.7,"dark",2600),("clips",clips,(-140,140,-116,116,0,66),0.6,"dark",3600)]
    return dict(parts=P,text=[],textx=0,rope=(9e3,9e4),hold=None,helmet=True)
MAKE=dict(HandAscender=hand_ascender,Croll=croll,Descender=descender,Helmet=helmet)
# ------------------------------------------------------------------------------------------------ mesh
def grad(f,P,h=0.12):
    P=P.astype(f32); g=np.zeros(P.shape,f32)
    for i in range(3): e=np.zeros(3,f32); e[i]=h; g[:,i]=f(P+e)-f(P-e)
    return g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9)
def surface(f,b,h):
    x,y,z=[np.arange(b[2*i],b[2*i+1]+h,h,dtype=f32) for i in range(3)]; G=np.empty((len(x),len(y),len(z)),f32); Y,Z=np.meshgrid(y,z,indexing="ij"); n=Y.size
    for i,xx in enumerate(x): G[i]=f(np.column_stack([np.full(n,xx,f32),Y.ravel(),Z.ravel()])).reshape(Y.shape)
    V,T,_,_=marching_cubes(G,0.0,spacing=(h,h,h)); return V.astype(f32)+np.array([b[0],b[2],b[4]],f32),T[:,::-1]
def settle_on(f,V,k=3):
    for _ in range(k): d=f(V.astype(f32)); V=V-grad(f,V)*np.clip(d,-0.6,0.6)[:,None]
    return V
def thin(V,T,n):
    """Quadric collapse on the exact surface: flat faces cost nothing, so the triangles go to the curves."""
    import pyfqmr
    m=pyfqmr.Simplify(); m.setMesh(V.astype(np.float64),T.astype(np.int32)); m.simplify_mesh(target_count=int(n),aggressiveness=6,preserve_border=False,max_iterations=400,verbose=False); v,t,_=m.getMesh(); return v.astype(f32),t.astype(np.int64)
def build(name):
    t0=time.time(); K=MAKE[name](); out=[]
    for i,(n,f,b,h,mat,bud) in enumerate(K["parts"]):
        V,T=surface(f,b,h); full=len(T); V=settle_on(f,V,2); V,T=thin(V,T,bud); V=settle_on(f,V,2); N=grad(f,V,0.25); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
        if (fn*N[T].mean(1)).sum()<0: T=T[:,::-1]
        out.append(dict(name=n,V=V,T=T,N=N,mat=mat,f=f,id=i)); print(name,n,full,"->",len(T),"box",V.min(0).round(1),V.max(0).round(1),round(time.time()-t0,1),"s",flush=True)
    return K,out
if __name__=="__main__":
    name=sys.argv[1]; K,P=build(name); import bake; bake.run(name,K,P,int(sys.argv[2]) if len(sys.argv)>2 else 2048)
