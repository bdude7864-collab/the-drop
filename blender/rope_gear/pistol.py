"""python3 pistol.py [size]  -> out_Pistol.pkl, tex/T_Gear_Pistol_{BC,N,ORM}.png, out/SM_TD_Pistol.fbx, SM_TD_Pistol_Slide.fbx, SM_TD_Pistol_Mag.fbx, SM_TD_Pistol_Round.fbx, SM_TD_Pistol_Case.fbx
An old steel service pistol with walnut grips, nobody's make: drawn from what such a gun has to have. Shapes are signed distances in millimetres (sdf.py), painted
by bake.py. Frame as in blender/td_pistol.py: the barrel along +x, the sights up +z, +y is the side Eli sees (the gun's left); the origin is the middle of the
grip, the grip leans back 14 degrees, the slide travels 38 mm. The first-person hands and the game's code count on these measures."""
import sys, os, time, pickle, numpy as np
sys.path.insert(0,"/home/claude/work/gear"); sys.path.insert(0,"/home/claude/work/hands")
from sdf import *
from gear import Flat as Flat_, pts, surface, settle_on, thin
from scipy.ndimage import map_coordinates
import gear, bake
from bake import st, look, pick
class Flat(Flat_):
    def __call__(s,y,z):                                                                        # past the grid's edge the nearest value counts, not nothing
        yy=np.clip(y,s.lo[0],s.hi[0]); zz=np.clip(z,s.lo[1],s.hi[1]); return map_coordinates(s.g,[(yy-s.o[0])/s.h,(zz-s.o[1])/s.h],order=1,mode="nearest")+L(y-yy,z-zz)
R=np.tan(np.radians(14)); sh=lambda x,z: x+R*(43-z); XYZ=lambda p:(p[:,0],p[:,1],p[:,2])
curve=lambda *a: spline(pts(*a),5,False)
# ------------------------------------------------------------------------------------------------ the slide
SIDE=Flat(lambda a,b: poly(a,b,pts((-25,45.2),(-25,73.2),(-22.4,77),(140.0,77),(145,72.0),(145,47.8),(142.4,45.2)),0.8),-45,165,30,95)
PROF=Flat(lambda a,b: poly(a,b,pts((-13.2,45.2),(-13.2,66.8),(-8.9,75.7),(-6.2,77),(6.2,77),(8.9,75.7),(13.2,66.8),(13.2,45.2)),1.3),-25,25,30,95,0.12)
def slide(p):
    x,y,z=XYZ(p); pr=PROF(y,z); d=both(SIDE(x,z),pr,1.1); s=x+0.20*(z-58); g=np.maximum(L((s+20.5+1.65)%3.3-1.65,pr-0.45)-1.12,np.maximum(np.maximum(-22.2-s,s-6.2),np.abs(z-57.6)-8.3)); d=cut(d,g,0.12)
    d=cut(d,ext(box2(x,z,(68,73),(20.5,11),2.2),y,-22,4.6,0.8),0.5); d=cut(d,ext(box2(x,z,(38.6,64.8),(9.6,2.35),0.7),y,-18,-12.5),0.1); d=cut(d,rod(p,"x",(0,61.5),8.0,96,170),0.6); d=cut(d,rod(p,"x",(0,50.9),4.9,120,170),0.4)
    d=cut(d,ext(box2(x,z,(64.5,45.0),(4.6,3.3),1.0),y,9.5,22),0.3); d=cut(d,ext(box2(x,z,(90,45.0),(2.6,3.0),1.0),y,9.5,22),0.3); d=cut(d,ext(box2(y,z,(0,55),(4.8,13.5),1.5),x,-30,-20.5),0.4); d=cut(d,ext(np.abs(z-47.6)-0.35,np.abs(y),12.75,20),0.05)
    return cut(d,rod(p,"x",(0,72.4),1.9,-30,-23.6),0.2)
def extractor(p): x,y,z=XYZ(p); d=ext(box2(x,z,(38.6,64.8),(9.1,1.9),0.6),y,-13.75,-11.8,0.35); return cut(d,L(x-31.5,z-64.8)-0.9,0.1)
FRONT=Flat(lambda a,b: poly(a,b,pts((131.6,75.8),(131.95,81.5),(134.8,81.5),(141.8,76.9),(141.8,75.8)),0.3),110,160,60,95,0.1)
def front(p): x,y,z=XYZ(p); return ext(FRONT(x,z),y,-1.75,1.75,0.35)
REAR=Flat(lambda a,b: poly(a,b,pts((-21.3,75.6),(-21.0,82.4),(-15.6,82.4),(-9.2,78.3),(-9.2,75.6)),0.5),-40,10,60,95,0.1)
def rear(p): x,y,z=XYZ(p); d=both(ext(REAR(x,z),y,-10.6,10.6,0.7),z-82.4,0.2); d=cut(d,ext(box2(y,z,(0,83.2),(1.75,4.2),0.4),x,-40,10),0.12); return cut(d,rod(p,"z",(-14.2,6.4),1.35,79.5,90),0.1)
def dots(p): return np.minimum(rod(p,"x",(0,79.9),1.15,131.2,132.25,0.12),np.minimum(rod(p,"x",(6.6,79.9),1.15,-21.55,-20.4,0.12),rod(p,"x",(-6.6,79.9),1.15,-21.55,-20.4,0.12)))
# ------------------------------------------------------------------------------------------------ the frame
UP=Flat(lambda a,b: poly(a,b,np.vstack([pts((-27,44.7),(120.5,44.7),(120.5,36),(116,30.2),(70,28.9),(20,28.4),(-20,27.0)),curve((-28.0,28.2),(-31.6,32.2),(-37.6,35.6),(-44.4,37.4),(-47.4,39.4),(-46.8,42.0),(-40,43.7),(-32,44.5))]),0.9),-75,140,10,60)
GRIP=Flat(lambda a,b: poly(a,b,np.vstack([curve((19.3,32),(19.6,14),(18.8,-6),(19.4,-28),(20.2,-48),(21.0,-65.6)),curve((-28.6,-65.6),(-30.8,-48),(-31.9,-30),(-31.0,-12),(-28.2,6),(-25.2,20),(-24.6,32))]),0.6),-60,50,-90,50)
GUARD=Flat(lambda a,b: poly(a,b,np.vstack([pts((2,27.8),(56.5,27.8)),spline(pts((59.6,24.5),(60.4,15),(59.4,6),(56.0,-1.4),(49.5,-6.4),(41,-8.4),(30,-8.8)),6,False),pts((2,-8.9))]),0.0),-30,90,-40,60)
def frame(p):
    x,y,z=XYZ(p); w=np.interp(x,[-48,-26],[7.6,12.7]).astype(f32); u=UP(x,z)+1.5; v=np.abs(y)-w+1.5; up=L(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)-1.5; g=ext(GRIP(sh(x,z),z),y,-12.3,12.3,6.2)*0.97; d=join(up,g,4.0)
    q=GUARD(x,z); d=join(d,ext(np.maximum(-q,q-4.5),y,-5.1,5.1,1.8),3.0); d=cut(d,ext(box2(x,z,(36,24),(9,7),2),y,-4.6,4.6),0.4); d=cut(d,L(np.maximum(np.abs(x-95)-19,0),np.abs(y)-12.9,(z-36.2))-0.75,0.1); return cut(d,ext(box2(y,z,(0,46.7),(4.9,8),2),x,-40.5,-24.6),0.4)
def barrel(p): x,y,z=XYZ(p); q=p-np.float32([0,0,61.5]); d=rod(p,"x",(0,61.5),7.3,60,149.4,0.7); r=L(q[:,1],q[:,2]); d=cut(d,np.maximum(r-4.55,110-x),0.25); d=cut(d,r-4.55-0.9*np.clip((x-147.9)/1.5,0,2)+90*(x<147),0.1); return np.minimum(d,ext(box2(y,z,(0,65.8),(9.6,9.5),2.2),x,48.2,88.0,0.8))
def guide(p): d=rod(p,"x",(0,50.9),4.4,60,143.6,0.6); return cut(d,rod(p,"x",(0,50.9),1.7,140,150),0.2)
TRIG=spline(pts((34.5,31),(33.2,22),(29.8,13),(28.8,5),(31.6,-2.4)),8,False)
def trigger(p): x,y,z=XYZ(p); r=np.interp(z,[-3,8,28],[1.5,1.9,3.0]).astype(f32); F=line(x,z,TRIG)-r; return ext(F,y,-4.1,4.1,1.3)
HAM=Flat(lambda a,b: poly(a,b,np.vstack([pts((-27.0,45),(-26.0,58),(-26.0,68.5)),curve((-27.2,70.8),(-32.5,73.2),(-38.5,75.0),(-42.4,74.2),(-42.0,72.0),(-37.0,68.6),(-34.4,63),(-34.0,54),(-35.2,45))]),0.7),-60,0,30,90,0.12)
def hammer(p): x,y,z=XYZ(p); d=ext(HAM(x,z),y,-3.9,3.9,0.9); d=cut(d,rod(p,"y",(-30.6,61.5),2.2,-9,9),0.3); s=x*0.93-z*0.36; return cut(d,np.maximum(L((s+0.8)%1.6-0.8,(z+0.43*(x+32.5)-73.6)*0.92-0.25)-0.55,x+32.0),0.05)
def lever(shape,y0,y1,ribs=None,e=0.45):
    F=Flat(shape,-60,120,20,70,0.12)
    def f(p):
        x,y,z=XYZ(p); d=ext(F(x,z),y,y0,y1,e)
        if ribs: a,b,q=ribs; d=cut(d,np.maximum(L((x-a+q/2)%q-q/2,np.abs(y)-max(abs(y0),abs(y1))-0.15)-0.52,np.maximum(a-x-0.2,x-b)),0.05)
        return d
    return f
stop=lever(lambda a,b: join(join(circle(a,b,(57,40.4),4.1),seg(a,b,(57,40.4),(31,41.6),2.3),2.0),box2(a,b,(25.5,42.2),(5.4,2.9),1.1),1.5),11.5,15.4,(21.6,30.2,1.7))
take=lever(lambda a,b: join(circle(a,b,(76,37.4),4.4),seg(a,b,(76,37.4),(90.5,38.6),2.1),2.0),11.5,14.7)
safe=lever(lambda a,b: join(circle(a,b,(-15,38.6),4.5),seg(a,b,(-15,38.6),(-3.2,41.4),2.6),2.0),11.5,15.3,(-6.8,-1.4,1.7))
def pins(p):
    o=None
    for c,r,y0,y1 in(((57,40.4),3.3,-13.5,-11),((76,37.4),3.5,-13.4,-11),((-15,38.6),3.4,-13.5,-11),((37,33.0),2.1,-13.25,13.25),((3,34.2),2.0,-13.2,13.2),((-22.5,32.4),1.8,-12.9,12.9)): d=rod(p,"y",c,r,y0,y1,0.35); o=d if o is None else np.minimum(o,d)
    return o
def release(p): x,y,z=XYZ(p); d=rod(p,"y",(6.2,19.4),4.1,10,15.3,0.5); r=L(x-6.2,z-19.4); return cut(d,np.maximum(np.abs((r%1.5)-0.75)*-1+0.45,15.0-y),0.03)
PANEL=Flat(lambda a,b: poly(a,b,np.vstack([curve((13.6,18.5),(14.6,6),(14.2,-12),(14.6,-32),(15.4,-50),(16.0,-60.8)),curve((-24.2,-60.8),(-26.0,-47),(-27.0,-30),(-26.0,-12),(-23.4,4),(-20.6,14.5)),pts((-15.5,20.8),(8.0,21.6))]),1.6),-60,50,-90,50)
def panel(sd):
    def f(p):
        x,y,z=XYZ(p); q=PANEL(sh(x,z),z); y=y*sd; k=np.clip(-q/9.0,0,1); top=12.5+3.7*np.sqrt(np.clip(1-(1-k)**2,0,1)); d=np.maximum(np.maximum(q,y-top),11.0-y)*0.86
        d=cut(d,rod(np.column_stack([x,y,z]),"y",(-20.7,-20),3.9,14.7,22),0.3); return cut(cut(d,L(x-6.2,z-19.4)-5.6,0.5),L(sh(x,z)+25.5,(y-15.5)*0.8,z+62.0)-5.2-0.5*np.sin(x*2.1+y*1.3),0.0) if sd>0 else d      # a corner has split off the left one
    return f
def screw(sd):
    def f(p): x,y,z=XYZ(p); q=np.column_stack([x,y*sd,z]); d=rod(q,"y",(-20.7,-20),3.45,12,15.75,0.5); a=(x+20.7)*0.82+(z+20)*0.57; return cut(d,ext(np.abs(a)-0.48,q[:,1],14.7,20),0.06)
    return f
# ------------------------------------------------------------------------------------------------ the magazine
def mag(p):
    x,y,z=XYZ(p); s=sh(x,z); d=ext(box2(s,z,(-5,-22.5),(17.2,43.5),1.4),y,-9.0,9.0,2.6); d=cut(d,both(both(np.abs(y)-5.9,np.abs(s+5)-13.2),12.0-z),0.2)
    for i in range(5): d=cut(d,both(L(s+13.5,z+48-12.4*i)-1.75,8.0-np.abs(y)),0.15)
    return cut(d,ext(np.abs(s+5)-1.1,np.abs(y),8.55,12),0.1)
def follower(p): x,y,z=XYZ(p); s=sh(x,z); return ext(box2(s,z,(-5,14.0),(12.6,4.6),1.6),y,-5.6,5.6,2.0)
FOOT=Flat(lambda a,b: poly(a,b,pts((21.6,-65.7),(23.4,-67.2),(22.4,-71.6),(-31.0,-71.6),(-32.6,-69.6),(-31.4,-65.7)),1.2),-60,50,-90,-40,0.12)
def foot(p): x,y,z=XYZ(p); return ext(FOOT(sh(x,z),z),y,-13.7,13.7,1.7)
CASE=np.array([(0,0),(0,4.7),(0.3,4.98),(1.2,4.98),(1.35,4.4),(2.0,4.35),(2.9,4.92),(19.1,4.83),(19.2,4.52),(22.0,4.5),(24.5,4.12),(26.5,3.42),(28.2,2.42),(29.3,1.25),(29.7,0)],float); CASE=np.vstack([CASE,CASE[-2:0:-1]*(1,-1)])
def round_(p):
    """The top cartridge under the magazine's lips, 9 x 19 mm: brass, a copper jacket, nose a little up."""
    x,y,z=XYZ(p); c,s_=np.cos(np.radians(3)),np.sin(np.radians(3)); u,w=x+23.6,z-17.4; return poly(u*c+w*s_,L(y,w*c-u*s_),CASE,0.12)
SHELL=np.array([(0.0,2.95),(0.16,2.95),(0.16,2.70),(0.0,2.62),(0.0,0),(3.0,0),(3.4,3.6),(5.0,4.42),(19.05,4.55),(19.15,4.72),(19.05,4.86),(2.9,4.94),(2.0,4.35),(1.35,4.4),(1.2,4.98),(0.3,4.98),(0,4.7)],float); SHELL=np.vstack([SHELL,SHELL[::-1]*(1,-1)])
CASE_AT=np.float32([0,70,0])                                                  # away from the gun while it is baked; export() brings it to the origin
def case(p):
    """A fired 9 x 19 mm case, lying along +x: open mouth, the groove for the extractor, the primer with the pin's mark."""
    q=p-CASE_AT; x,y,z=XYZ(q); r=L(y,z); d=poly(x+9.6,r,SHELL,0.05); return cut(d,L(x+9.35,y-0.25,z)-0.62,0.08)
PARTS=[("slide",slide,(-27,147,-15,15,43,79),0.40,"blued",8200),("extractor",extractor,(27,50,-15,-11,61,69),0.22,"steel",260),("front",front,(130,143,-3,3,74,83),0.2,"blued",300),("rear",rear,(-23,-7,-12,12,74,84),0.24,"blued",700),("dots",dots,(-23,134,-9,9,78,82),0.2,"dot",420),
 ("frame",frame,(-60,123,-15,15,-68,47),0.45,"blued",7600),("barrel",barrel,(46,151,-11,11,52,77),0.30,"barrel",7000),("guide",guide,(100,145,-6,6,45,57),0.26,"steel",1100),("trigger",trigger,(24,40,-6,6,-6,34),0.3,"steel",620),("hammer",hammer,(-45,-23,-6,6,43,77),0.26,"blued",1200),("stop",stop,(18,63,10,17,34,47),0.26,"blued",700),("take",take,(70,95,10,16,31,43),0.26,"blued",420),("safe",safe,(-21,2,10,17,32,46),0.26,"blued",520),("pins",pins,(-27,82,-15,15,27,46),0.26,"steel",2200),("release",release,(0,12,9,17,14,25),0.24,"steel",360),
 ("panelL",panel(1),(-52,20,9,18,-63,24),0.36,"walnut",2000),("panelR",panel(-1),(-52,20,-18,-9,-63,24),0.36,"walnut",2000),("screwL",screw(1),(-26,-16,11,17,-25,-15),0.22,"steel",240),("screwR",screw(-1),(-26,-16,-17,-11,-25,-15),0.22,"steel",240),
 ("mag",mag,(-52,18,-11,11,-68,24),0.4,"blued",1700),("follower",follower,(-28,12,-7,7,7,21),0.4,"dark",300),("round",round_,(-26,9,-7,7,9,26),0.20,"brass",1500),("case",case,(-12,12,62,78,-8,8),0.17,"brass",2400),("foot",foot,(-66,2,-16,16,-75,-63),0.36,"dark",700)]
GROUP=dict(SM_TD_Pistol=("frame","barrel","guide","trigger","hammer","stop","take","safe","pins","release","panelL","panelR","screwL","screwR"),SM_TD_Pistol_Slide=("slide","extractor","front","rear","dots"),SM_TD_Pistol_Mag=("mag","follower","foot"),SM_TD_Pistol_Round=("round",),SM_TD_Pistol_Case=("case",))
# ------------------------------------------------------------------------------------------------ the finish
old=bake.paint; CLAY,GRIME=bake.CLAY,bake.GRIME
def paint(mat,name,K,P,N,e1,e2,c1,c2,ao,T):
    if mat=="barrel": mat="steel"
    if mat=="dot":
        n=len(P); return np.tile(np.float32([0.60,0.63,0.54]),(n,1)),np.full(n,0.45,f32),np.zeros(n,f32),np.zeros(n,f32)
    if mat=="brass":
        a=noise(P,3.2,41,3); b=noise(P,0.8,42,2); u=P[:,0]+23.6; tip=st(19.0,19.3,u)*(name=="round"); soot=st(3.0,16.0,P[:,0]+0.8*b)*(name=="case")*0.75; col=np.float32([0.46,0.315,0.125])*(1-tip[:,None])+np.float32([0.42,0.215,0.125])*tip[:,None]; tar=np.clip(st(0.0,1.3,a+0.3*b)*0.55+0.8*st(0.10,0.6,c1)+soot,0,0.93)
        col=col*(1-tar[:,None])+np.float32([0.115,0.078,0.040])*tar[:,None]; return col.astype(f32),np.clip(0.34+0.30*tar+0.05*b,0.2,0.9).astype(f32),np.clip(1-0.35*tar,0,1).astype(f32),(0.004*b).astype(f32)
    if mat not in("blued","walnut"):
        col,ro,me,H=old(mat,name,K,P,N,e1,e2,c1,c2,ao,T)
        if mat=="steel": dull=0.34 if name in("trigger","pins","screwL","screwR","release") else 0.50; col=col*np.float32([1.0,0.99,0.975])*dull; ro=np.clip(ro+0.14,0.36,0.97); inside=(name=="barrel")*(L(P[:,1],P[:,2]-61.5)<4.9)*(P[:,0]<148.2); col=np.where(np.asarray(inside,bool)[:,None],np.float32([0.004,0.004,0.004]),col)
        return col,ro,me,H
    n_=lambda cell,seed,o=3,s=(1,1,1): noise(P*np.float32(s),cell,seed,o); x,y,z=P.T; big,mid,fin,pin=n_(34,1),n_(9,2),n_(2.4,3),n_(0.7,4,2); mix=lambda c,m,b: c*(1-m[:,None])+np.float32(b)*m[:,None]; s1=look(T[0],P,N); s2=look(T[1],P,N,off=61)
    dirt=np.clip(0.95*st(0.10,0.75,c1+0.12*fin)+0.70*st(0.15,0.85,c2+0.25*mid)*(0.75+0.35*mid)+0.5*st(0.75,0.25,ao),0,1); clay=np.clip(0.55*st(0.95,1.75,big*0.9+0.55*mid+0.45*fin+0.5*c2)+0.65*st(0.2,0.8,c2)*st(-0.3,0.9,mid+0.4*fin),0,1)
    if mat=="blued":
        col=np.float32([0.030,0.032,0.0365])*(1+0.07*mid+0.05*pin)[:,None]; ro=0.42+0.05*fin+0.05*mid; me=np.ones(len(P),f32); H=0.004*pin
        hol=(st(60,140,x)*st(9.0,12.8,np.abs(y))*0.55+st(74,77,z)*0.35)*(name=="slide")+(st(60,115,x)*st(10,12.5,np.abs(y))*0.35+st(0.55,0.95,np.abs(N[:,0]))*(z<20)*0.45)*(name=="frame")            # where holster and hands rub: the muzzle's sides, the straps
        rag=0.45*n_(5,21,3,(0.22,1,1))+0.55*n_(1.6,22,2,(0.10,1,1))+0.30*pin; w=np.clip(st(0.10,0.44,e1+0.13*mid+0.10*fin)+0.55*st(0.28,0.9,e2+0.25*mid+0.1*fin)+0.85*st(0.10,0.42,hol*1.55-0.75+0.30*rag+0.16*big)*(0.70+0.30*st(-0.6,0.8,rag)),0,1); w=np.clip(np.maximum(w,np.clip(s1*1.5-0.30,0,1)*0.9+np.clip(s2-0.45,0,1)*0.6),0,1); col=mix(col,w*0.88,[0.235,0.230,0.222]); ro=ro*(1-w)+(0.40+0.08*fin)*w; H-=0.012*np.clip(s1*1.5-0.35,0,1)
        pat=st(0.1,1.2,big*0.7+mid*0.6)*0.55; col=mix(col,pat,[0.048,0.031,0.022]); ro=ro*(1-pat)+0.62*pat; me=me*(1-0.40*pat)
        ru=np.clip(st(0.72,1.30,mid*0.62+fin*0.62+0.9*c1+0.22*w),0,1)*0.88; col=mix(col,ru,np.float32([0.112,0.043,0.0165])); col=col*(1+0.22*ru*pin)[:,None]; ro=ro*(1-ru)+0.88*ru; me=me*(1-0.92*ru); H+=0.030*ru*(1+0.5*fin)-0.035*st(1.25,1.65,fin+0.45*mid)
        if name=="frame":                                                                   # the number has been filed off
            on=st(0.90,0.97,N[:,1])*st(0.8,-0.8,box2(x,z,(100,33.4),(13.5,2.6),1.0)); st_=look(T[0],np.column_stack([x*0.35+17,y,z*2.6]),N,mm=60.0,off=9); col=mix(col,on*0.9,np.float32([0.190,0.182,0.172])); col=mix(col,on*st(0.2,1.1,fin+0.6*mid)*0.7,[0.105,0.050,0.024]); ro=ro*(1-on)+(0.50+0.25*st(0.2,1.1,fin+0.6*mid))*on; H-=on*(0.09+0.05*st_)
        if name=="frame": fs=st(0.45,0.8,N[:,0])*(z<16)*(z>-60); H+=0.13*np.cos(y*2*np.pi/1.5)*fs; dirt=np.maximum(dirt,0.6*fs*st(0.1,-0.7,np.cos(y*2*np.pi/1.5)))
        k1,k2=0.88,0.46
    else:
        s=sh(x,z); gr=n_(3.2,11,3,(1,1,0.055)); g2=n_(1.0,12,2,(1,1,0.045)); ring=0.5+0.5*np.sin(s*0.62+2.6*n_(26,13,2,(1,1,0.16))+0.7*gr); col=np.float32([0.082,0.0365,0.0160])*np.clip(0.62+0.42*ring+0.20*gr+0.10*g2,0.25,1.5)[:,None]; pore=st(0.55,1.0,g2+0.3*gr); col=mix(col,pore*0.55,[0.022,0.010,0.006]); ro=0.53+0.05*fin+0.10*pore; me=np.zeros(len(P),f32); H=-0.02*pore+0.004*pin
        q=-PANEL(s,z); on=st(4.6,5.6,q)*st(6.6,7.6,L(x+20.7,z+20))*st(0.55,0.8,np.abs(N[:,1])); a,b=(s*0.80+z*0.42),(s*0.80-z*0.42); tr=lambda t: np.abs(((t/1.55)%1.0)-0.5)*2; py=np.minimum(tr(a),tr(b)); flat=1-0.60*st(-0.3,1.3,mid*0.8+0.7*big+0.3); H+=on*0.30*(np.minimum(py,0.42+0.58*flat)-0.35); dirt=np.maximum(dirt,on*0.92*st(0.34,0.06,py)); edge=np.exp(-((q-5.0)/0.45)**2); H-=0.16*edge; dirt=np.maximum(dirt,0.8*edge)
        w=np.clip(st(0.10,0.55,e1+0.18*mid+0.1*fin)+0.5*np.clip(s1*1.5-0.4,0,1)+0.35*st(0.2,1.2,mid+0.5*big)*on*st(0.35,0.8,py),0,1); col=mix(col,w*0.50,[0.215,0.118,0.060]); ro=ro*(1-w)+0.70*w; H-=0.03*np.clip(s1*1.5-0.4,0,1); sweat=st(-0.2,1.2,big+0.5*mid)*0.55; col=mix(col,sweat,[0.026,0.013,0.008]); ro=ro*(1-sweat)+0.44*sweat; k1,k2=0.86,0.42
    clay=clay*(1-0.55*st(0.12,0.5,e1)); g=np.clip(dirt*k1,0,0.93); col=mix(col,g,GRIME*0.8); ro=ro*(1-g)+0.84*g; me=me*(1-g); q=np.clip(clay*k2,0,0.8); cc=CLAY*(0.80+0.16*pin+0.12*fin)[:,None]; col=col*(1-q[:,None])+cc*q[:,None]; ro=ro*(1-q)+0.93*q; me=me*(1-q); H+=0.05*q*(1+0.5*fin)
    return np.clip(col,0.002,0.9),np.clip(ro,0.20,0.97),np.clip(me,0,1),H
bake.paint=paint
def build():
    t0=time.time(); out=[]
    for i,(n,f,b,h,mat,bud) in enumerate(PARTS):
        V,T=surface(f,b,h); full=len(T); V=settle_on(f,V,3); V,T=thin(V,T,bud); V=settle_on(f,V,2); N=gear.grad(f,V,0.22); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
        if (fn*N[T].mean(1)).sum()<0: T=T[:,::-1]; fn=-fn
        M=np.zeros_like(V,dtype=float); [np.add.at(M,T[:,k],fn) for k in range(3)]; M/=np.maximum(np.linalg.norm(M,axis=1,keepdims=True),1e-9); ok=(M*N).sum(1)>0.3; N=np.where(ok[:,None],M,N).astype(f32)      # large flats keep their own direction, the small faces of an edge take the turn
        out.append(dict(name=n,V=V,T=T,N=N,mat=mat,f=f,id=i)); print(n,full,"->",len(T),"box",V.min(0).round(1),V.max(0).round(1),round(time.time()-t0,1),"s",flush=True)
    return out
def export():
    import bpy
    os.makedirs("out",exist_ok=True); D=pickle.load(open("out_Pistol.pkl","rb"))
    for name,which in GROUP.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); V=[];T=[];U=[];N=[];M=[];k=0
        for p in D["parts"]:
            if p["name"] in which: V.append((p["V"]-(CASE_AT if p["name"]=="case" else 0))/1000); T.append(p["T"]+k); U.append(p["UV"][p["T"]]); N.append(p["N"]); M.append(np.full(len(p["T"]),int(p["name"]=="dots"))); k+=len(p["V"])
        V,T,U,N,M=map(np.concatenate,(V,T,U,N,M)); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],T.tolist()); u=me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv",U.reshape(-1).astype(np.float32)); me.materials.append(bpy.data.materials.new("M_TD_Pistol"))
        if M.any(): me.materials.append(bpy.data.materials.new("M_TD_Pistol_Dot"))
        me.polygons.foreach_set("material_index",M.astype(np.int32)); me.polygons.foreach_set("use_smooth",[True]*len(T)); me.normals_split_custom_set_from_vertices(N.tolist()); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active=o
        bpy.ops.export_scene.fbx(filepath="out/%s.fbx"%name,use_selection=True,object_types={"MESH"},axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",use_tspace=False,bake_anim=False,add_leaf_bones=False,path_mode="STRIP"); print(name,len(V),"points",len(T),"tris",V.min(0).round(4),V.max(0).round(4))
if __name__=="__main__":
    os.chdir("/home/claude/work/gear")
    if "shape" in sys.argv: pickle.dump([dict((k,v) for k,v in p.items() if k!="f") for p in build()],open("out_Pistol_shape.pkl","wb")); sys.exit()
    P=build(); bake.run("Pistol",dict(rope=(1.0,-1.0),textx=1e9,text=[]),P,int(sys.argv[1]) if len(sys.argv)>1 else 2048); export()
