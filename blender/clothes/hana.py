"""Hana Lee, reporter, for dress.py: three weeks of standing in the rain for a living. The red rain jacket of her station, zip open to the breastbone, its shoulders dark with
water, its elbows broken white, its cuffs grubby; a fine dark jumper under it; dark jeans, wet at the ends; light trainers that were never meant for this mud. The station's sign is no part of
any of this: it is a patch with a small texture of its own (hana_things.py). Her body has Priya Shah's measures. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge, buckles
from bus import Torso, Jeans, CanvasShoes, stitch, legs
from priya import rain
from carrick import shade
from shell import round_neck
RED=np.float32([0.3750,0.0125,0.0130]); DEEP=np.float32([0.1900,0.0075,0.0085]); PALE=np.float32([0.5600,0.1150,0.1000]); BLACK=np.float32([0.0170,0.0175,0.0195]); LINING=np.float32([0.0300,0.0310,0.0345]); GRIME=np.float32([0.0560,0.0420,0.0310]); SILVER=np.float32([0.360,0.365,0.375])
INK=np.float32([0.0190,0.0215,0.0290]); INDIGO=np.float32([0.0170,0.0255,0.0480]); WORN=np.float32([0.0720,0.0980,0.1500]); THREAD=np.float32([0.1500,0.0800,0.0280])
MESH=np.float32([0.330,0.335,0.345]); HIDE=np.float32([0.520,0.515,0.500]); SOLE=np.float32([0.560,0.550,0.520]); CORAL=np.float32([0.480,0.085,0.055]); MUD=np.float32([0.1500,0.1130,0.0760]); DRY=np.float32([0.2650,0.2100,0.1500])
def field(shape,*k): return noise(np.stack([np.broadcast_to(np.asarray(q,np.float32),shape) for q in k],-1).reshape(-1,3)).reshape(shape)
def folds(f,q,k): return sstep(0.80,0.985,ridge(np.stack([f.x/48.0,f.y/48.0,np.where(q.arm,f.al/19.0,f.z/24.0)],-1).reshape(-1,3)+k)).reshape(f.z.shape)
class NewsJacket(Torso):
    name="Hana_Jacket"; trim=LINING; tris=44000; smooth=0.011; thin=0.55; lipuv=0.6; fold=dict(up=0.040,room=0.012,wide=0.047,points=0.014,open_=33.0,steep=0.9)
    def __init__(s,b,i): super().__init__(b,i); s.zb=(b.neck()[0][2]-0.168)*1000
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; ax=np.abs(f.x); q.yoke=((s.zs-58+0.10*np.minimum(ax,165)-0.60*np.clip(ax-165,0,None))-f.z)*np.where(ax>165,0.85,1.0); q.yoke=np.where(a,np.maximum(q.yoke,f.al-(s.L1-104)),q.yoke)
        q.vee=np.where(f.fr&(f.z>s.zb-6),(np.abs(f.x-2)-0.40*(f.z-s.zb))*0.93,far); q.zip=np.where(f.fr&(f.z<=s.zb+4),np.abs(f.x-2),far); q.cuff=np.where(a,(s.L-40)-f.al,far); q.tab=np.where(a,box(arc(f.ro,f.ra,28),f.al-(s.L-22),38,12.5,5),far); q.hem=np.where(f.t,f.z-s.hem-25,far)
        q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); q.under=np.where(a,np.abs(arc(f.ro,f.ra,-100)),far); q.head=np.where(a,np.abs(f.al-64),far)
        u=(ax-108)+0.24*(f.z-(s.hem+128)); q.pock=np.where(f.fr&(np.abs(f.z-(s.hem+128))<82),np.abs(u),far); q.welt=np.where(f.fr,box(u,f.z-(s.hem+128),13.0,88,6),far)
        q.chest=np.where(f.fr&(np.abs(f.z-(s.zs-172))<56),np.abs(f.x+74),far); q.cwelt=np.where(f.fr,box(f.x+74,f.z-(s.zs-172),9.5,62,5),far); return q
    def relief(s,f,mm):
        q=s.parts(f); a=arc(f.ro,f.ra); near=np.exp(-(np.clip(np.minimum(np.where(q.arm,q.cuff,99.0),np.where(f.t,q.hem,99.0)),0,None)/30.0)); u=np.where(q.arm,a,np.radians(f.ro)*170); h=0.55*noise(mm/70)+0.28*noise(mm/24+5)+0.75*np.clip(ridge(mm/50+9),0,1)**4+0.26*np.clip(ridge(mm/15+3),0,1)**4+0.60*near*np.sin(u*2*np.pi/14.0+2.0*noise(mm/40))
        h=h+np.where(q.arm,buckles(f,mm,s.L1,0.62),buckles(f,mm,s.L1,0.30)); h=h+lay(f,q.yoke,0.55,0.6)+lay(f,q.cuff,0.9,0.8)+lay(f,q.tab,2.0,0.9)+lay(f,q.hem,0.8,0.8)+lay(f,q.welt,0.8,0.8)+lay(f,q.cwelt,0.7,0.8)+0.55*np.exp(-(q.side/3.4)**2)+0.55*np.exp(-(q.under/3.4)**2)+0.7*np.exp(-(q.head/3.2)**2)
        return h+np.where(q.zip<40,1.6*sstep(12,9.5,q.zip)-0.8*sstep(3.4,2.4,q.zip),0)+np.where(np.abs(q.vee)<40,1.1*sstep(9.5,7.5,q.vee),0)-0.9*sstep(2.6,1.4,q.pock)-0.8*sstep(2.2,1.2,q.chest)
    def lip(s,f,c):
        """The collar lies open and shows its lining, brushed tricot, matted where her chin and her make-up rub; the outer cloth comes round its edge."""
        on=f.reg==5; h=f.al; nap=0.5+0.5*np.sin(np.radians(f.ro)*78*2*np.pi/2.3)*np.sin(h*2*np.pi/2.1); c.col[...]=LINING*(0.86+0.24*nap+0.10*c.fine)[...,None]; c.rough[...]=0.95; c.H+=np.where(on,0.18*nap,0); make=np.where(on,np.exp(-((h-26)/10.0)**2)*np.clip(0.55+0.5*np.cos(np.radians(f.ro)),0,1),0)*(0.5+0.3*c.mid)
        c.mix(np.clip(make,0,1)*0.34,np.float32([0.300,0.180,0.120]),0.92); r=np.where(on,sstep(45.5,46.5,h),0.0); c.mix(r,RED*(0.86+0.06*c.fine)[...,None],0.64); c.row(np.where(on,np.abs(h-44),99.0),np.radians(f.ro)*75,1.0,pitch=2.6,length=2.0,w=0.28); e=np.where(on,np.exp(-((h-57)/3.0)**2),0); c.mix(e*(0.35+0.25*c.mid),PALE*0.80,0.80)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(RED,0.62); rip=np.maximum(sstep(0.36,0.12,np.abs((c.mmx%4.4)-2.2)),sstep(0.36,0.12,np.abs((c.mmy%4.4)-2.2))); c.col*=(0.965+0.055*rip)[...,None]; c.H+=0.03*rip; y=sstep(0.4,-0.4,q.yoke); c.mix(y,DEEP*(1+0.07*c.fine+0.05*rip)[...,None],0.66)
        k=np.abs(q.yoke+0.0+9.0); pipe=np.where(q.arm|f.t,sstep(2.3,1.7,k),0)*(1-0.55*sstep(0.6,1.7,c.fine*0.7+c.mid*0.6)); c.mix(pipe,SILVER,0.42)                              # a line of reflecting tape under the yoke, half of it rubbed off
        sun=np.where(f.t,sstep(190,20,s.zs+30-f.z),sstep(230,50,f.al)*np.clip(np.cos(np.radians(f.ro)),0,1)); c.mix(np.clip(sun*(0.10+0.06*c.mid),0,0.3),PALE*0.8,0.70)
        g=sstep(0.5,-0.5,q.tab); c.mix(g,BLACK*(1+0.10*c.fine)[...,None],0.78); d=q.zip
        for d_ in(d,q.pock,q.chest): w_=6.5 if d_ is not d else 11.0; c.mix(sstep(w_,w_-0.6,d_),BLACK*1.2,0.60); c.mix(sstep(2.6,2.0,d_),np.float32([0.0100,0.0105,0.0115]),0.42); c.H-=0.4*np.exp(-(d_/0.6)**2)
        v=q.vee; c.mix(np.where(np.abs(v)<40,sstep(9.0,8.3,v),0),BLACK*1.2,0.62); te=np.where(np.abs(v)<40,sstep(4.6,4.0,v),0); c.mix(te*(0.55+0.45*np.sign(np.sin(f.z*2*np.pi/2.4))),np.float32([0.075,0.076,0.080]),0.42); c.H+=0.35*te*np.sin(f.z*2*np.pi/2.4)
        for l,kk in((np.where(q.arm,q.cuff,99.0)-3,a),(np.where(f.t,q.hem,99.0)-3,a),(q.tab+3,f.al+a),(np.where(f.fr,np.abs(d-15),99.0),f.z),(q.welt+2.5,f.z+a),(q.cwelt+2.5,f.z+a),(np.where(np.abs(v)<40,np.abs(v-12.5),99.0),f.z)): c.row(np.abs(l),kk,1.0,pitch=2.6,length=2.0,w=0.28)
        for l in(q.yoke,q.side,q.under,q.head): e=np.exp(-(np.where(np.abs(l)<30,l,99.0)/0.7)**2); c.col*=(1-0.40*e)[...,None]; c.ao*=1-0.25*np.exp(-(np.where(np.abs(l)<30,l,99.0)/2.6)**2)
        # where the cloth bends every day its coating is broken: fine pale lines, thick at the elbow
        rid=np.clip(-c.cav[0],0,None); el=np.where(q.arm,np.exp(-(((f.al-s.L1-4)/74)**2+(arc(f.ro,f.ra,-70)/62)**2)),0); lap=np.where(f.t,np.exp(-((f.z-(s.hem+215))/70)**2)*np.clip(np.cos(np.radians(f.ro)),0,1),0); cr=folds(f,q,0.0)*(0.035+1.0*el+0.42*lap); c2=folds(f,q,7.3)*(0.0+0.75*el)
        br=np.clip(0.55+0.45*c.mid+0.25*c.fine,0,1); c.mix(np.clip(cr,0,1)*0.40*br,PALE*0.92,0.78); c.mix(np.clip(c2,0,1)*0.22*br,PALE*0.85,0.80); c.mix(np.clip(0.55*sstep(0.10,0.80,rid)*(0.35+0.8*el),0,0.7),PALE*0.72,0.78); c.H-=0.10*np.clip(cr,0,1)
        # grubby cuffs, pocket mouths, belly of the sleeves, hem
        cu=np.where(q.arm,np.clip(sstep(64,2,s.L+8-f.al)*(0.62+0.34*c.mid+0.20*c.fine)+0.34*sstep(190,40,s.L-f.al)*np.clip(np.cos(np.radians(f.ro+100)),0,1)*(0.5+0.4*c.mid),0,1),0); po=np.exp(-(np.where(q.welt<40,np.clip(q.welt,0,None),99.0)/9.0)**2)*(0.40+0.30*c.mid); he=np.where(f.t,sstep(46,4,f.z-s.hem)*(0.30+0.26*c.mid),0)
        dirt=np.clip(np.maximum.reduce([cu,po,he])+0.10*sstep(0.8,2.2,c.big+0.5*c.mid),0,0.85); c.mix(dirt*0.66,GRIME*(0.9+0.2*c.fine)[...,None],0.86); sp=sstep(2.15,2.7,c.pin*0.8+c.fine*0.5)*np.where(f.t,sstep(260,40,f.z-s.hem),0.25); c.mix(sp*0.55,MUD,0.92); c.H+=0.10*sp
        up=np.where(f.t,sstep(235,24,s.zs+40-f.z),sstep(275,40,f.al)*np.clip(0.34+0.95*np.cos(np.radians(f.ro)),0,1)); run=np.where(q.arm,sstep(430,120,f.al)*np.clip(0.4+0.8*np.cos(np.radians(f.ro)),0,1),0.7); rain(c,f,up,run,0.46,0.50,0.85,0.10); c.seams([q.cuff,q.tab,q.hem,q.welt,q.cwelt]); shade(c,0.24,0.05)
class Merino(Torso):
    """Fine merino, one by one, with a narrow band round the neck: one wears it under everything because the camera likes it."""
    name="Hana_Jumper"; trim=INK; tris=20000; thin=0.8; band=dict(high=0.015,off=0.0055,thick=0.0026)
    def hide(s,C):
        from carrick import covered
        return covered(C,"out/hana_newsjacket.npz",0.045)|(C[:,1]>0.012)&covered(C,"out/hana_newsjacket.npz",0.004)      # behind her neck the collar lies on it, and nobody looks in there
    def parts(s,f): q=P(); a=f.reg>0.5; q.arm=a; q.hem=np.where(f.t,f.z-s.hem-34,99.0); return q
    def relief(s,f,mm): u=np.where(f.reg>0.5,arc(f.ro,f.ra),np.radians(f.ro)*150); return 0.5*noise(mm/60)+0.22*noise(mm/20+5)+0.10*np.sin(u*2*np.pi/1.9)
    def lip(s,f,c): g=0.5+0.5*np.sin(np.radians(f.ro)*66*2*np.pi/1.9); c.col[...]=INK*(0.72+0.50*g+0.08*c.fine)[...,None]; c.rough[...]=0.90; c.H+=0.16*g
    def paint(s,f,c):
        q=s.parts(f); u=np.where(f.reg>0.5,arc(f.ro,f.ra),np.radians(f.ro)*150); along=np.where(f.reg>0.5,f.al,f.z); g=0.5+0.5*np.sin(u*2*np.pi/1.9); v=0.5+0.5*np.sin(along*2*np.pi/1.5+np.sign(np.sin(u*2*np.pi/1.9))*0.9); c.base(INK,0.90); c.col*=(0.74+0.36*g+0.14*g*v)[...,None]; fuzz=sstep(1.5,2.5,c.fine+0.4*c.pin); c.mix(fuzz*0.18,INK*2.6+0.012,0.95); c.H+=0.10*g+0.05*g*v; shade(c,0.30,0.05)
class Denim(Jeans):
    """Dark, narrow, two years old; the rain has climbed up from the ends as far as the shin, and the road has thrown mud at the calves."""
    name="Hana_Jeans"; trim=INDIGO; tris=26000; reach=0.150; thin=0.8
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(INDIGO,0.92); tw=0.5+0.5*np.sin((c.mmx+0.62*c.mmy)*2*np.pi/1.05); c.mix(sstep(0.58,0.95,tw)*0.24,WORN*0.9); c.col*=(0.84+0.24*tw+0.06*c.pin)[...,None]; slub=sstep(1.0,2.4,c.pin*0.5+c.fine*0.7); c.mix(slub*0.18,INDIGO*2.2+0.012)
        front=np.clip(np.cos(np.radians(f.ro)),0,1); thigh=np.exp(-((f.z-(s.zk+190))/150)**2)*front**1.8; knee=np.exp(-((f.z-(s.zk+4))/70)**2)*front**2; seat=np.exp(-((f.z-(s.zc+20))/95)**2)*np.clip(-np.cos(np.radians(f.ro)),0,1)**2; rid=sstep(0.02,0.7,np.clip(-c.cav[0],0,None)+0.08*c.fine)
        c.mix(np.clip((0.34*thigh+0.52*knee+0.30*seat)*(0.75+0.25*c.mid)+0.28*rid,0,0.8),WORN,0.93); hon=sstep(0.55,0.95,ridge(np.stack([(f.z-0.35*np.abs(a))/24,a/140,f.reg*7],-1).reshape(-1,3))).reshape(f.z.shape); c.mix(np.clip(hon*np.exp(-((f.z-(s.zc+10))/60)**2)*front*0.34,0,1),WORN*1.05); c.mix(np.clip(hon*np.exp(-((f.z-(s.zk-8))/60)**2)*(1-front)*0.40,0,1),WORN*0.9)
        c.mix(sstep(0.9,-0.2,np.abs(q.hem+15))*0.6,WORN*1.3)
        for d,k in((q.hem-1.2,a),(q.bag+3,f.z+a),(q.bag+8.5,f.z+a),(q.se-3.5,f.z),(q.se-9,f.z),(q.waist+3,a),(q.slash-5,f.z+a),(q.slash-10,f.z+a)): stitch(c,d,k,1.0,THREAD)
        c.seams([q.bag,q.hem,q.waist,q.slash]); top=s.lz+165+26*np.sin(np.radians(f.ro)*2+f.reg*2.1)+26*c.big+11*c.mid; d=f.z-top; wet=sstep(16,-24,d+5*c.fine); c.col*=(1-0.46*wet)[...,None]; c.rough=c.rough*(1-wet)+(0.62+0.04*c.mid)*wet
        back=np.clip(-np.cos(np.radians(f.ro)),0,1); th=sstep(1.35,2.2,c.fine*0.8+c.mid*0.6+0.9*sstep(150,10,f.z-s.lz)+0.35*back)*sstep(330,60,f.z-s.lz)*(0.45+0.55*back); c.mix(np.clip(th,0,1)*0.80,MUD*(0.9+0.2*c.fine)[...,None],0.94); c.H+=0.22*th; cake=sstep(26,2,f.z-s.lz+9*c.mid+4*c.fine); c.mix(cake*0.72,MUD*(0.85+0.18*c.mid)[...,None],0.95); c.wear(low=f.z-s.lz+220,mud=0.0)
class Trainers(CanvasShoes):
    """Light running shoes: grey mesh, white overlays, a thick pale sole, coral loops. Brown up to the first eyelet by now, dry above, wet below."""
    name="Hana_Trainers"; trim=MESH*0.6; tris=16000
    def parts(s,f):
        q=super().parts(f); q.sole=f.z-(24+7*np.clip((f.y-s.toe-150)/110,0,1)); x=np.abs(np.abs(f.x)-np.interp(f.y,[s.by,s.y],[s.bx,s.x+4])); q.band=np.where(f.z>24,np.abs(((f.y-s.toe)*0.80-(f.z-26)*0.90)%46-23)-5.5,99.0); q.band=np.where((f.y>s.toe+92)&(f.y<s.y+12)&(x>20),q.band,99.0); q.toe=(f.y-(s.toe+40))-(f.z-26)*0.55; q.count=box(f.y-(s.y+30),f.z-62,34,38,10); return q
    def relief(s,f,mm): q=s.parts(f); return 0.30*noise(mm/30)+lay(f,q.sole*-1.0+0.0,-0.0,1.0)+2.2*sstep(1.0,-1.0,q.sole)+0.9*sstep(0.8,-0.8,q.band)+0.9*sstep(0.8,-0.8,q.toe)+1.1*sstep(0.8,-0.8,q.count)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(MESH,0.88); hx=np.sin(c.mmx*2*np.pi/2.6)*np.sin(c.mmy*2*np.pi/2.6+np.sign(np.sin(c.mmx*2*np.pi/2.6))*0.6); hole=sstep(0.25,0.75,hx); c.mix(hole*0.72,MESH*0.22,0.95); c.H-=0.22*hole
        ov=np.maximum.reduce([sstep(0.5,-0.5,q.band),sstep(0.5,-0.5,q.toe),sstep(0.5,-0.5,q.count)]); c.mix(ov,HIDE*(1+0.05*c.fine)[...,None],0.62); c.H*=(1-0.8*ov); sole=sstep(0.6,-0.6,q.sole); c.mix(sole,SOLE*(1+0.04*c.fine)[...,None],0.70); c.mix(sole*sstep(1.4,0.6,np.abs(f.z-13)),SOLE*0.45,0.80); c.mix(sole*sstep(7.5,6.5,f.z),np.float32([0.030,0.030,0.032]),0.85); tr=sole*sstep(0.3,0.8,np.sin(f.y*2*np.pi/9.0))*(f.z<20)*(f.z>8); c.H-=0.7*tr; c.col*=(1-0.25*tr)[...,None]
        x,t=s.tongue(f); c.mix(sstep(23,22,np.abs(x))*t*0.85,MESH*0.55,0.92); lace=sstep(0.6,-0.4,np.abs(((f.y+0.24*np.abs(x))%12.5)-6.2)-2.3)*sstep(21,19.5,np.abs(x))*t; c.mix(lace*0.95,HIDE*0.92,0.88); c.H+=1.2*lace; eye=np.where(t,np.hypot(np.abs(x)-24.5,((f.y)%12.5)-6.2),99.0); c.mix(sstep(2.4,1.9,eye),CORAL,0.7); c.mix(np.where((np.abs(np.abs(f.ro)-180)<16)&(f.z>70),0.95,0.0),CORAL*(0.9+0.1*c.fine)[...,None],0.8)
        for l,k in((q.band+3,f.y+f.z),(q.toe+3,f.x+f.z),(q.count+3,f.y+f.z),(np.where(t,np.abs(x)-28.5,99.0),f.y)): c.row(l,k,1.0-sole,pitch=2.6,length=1.9,w=0.34)
        c.seams([q.band,q.toe,q.count,q.sole]); line=13+9*c.big+6*c.mid+9*np.exp(-((f.y-(s.toe+8))/26.0)**2); cake=sstep(5,-7,f.z-line+4*c.fine); crk=sstep(0.86,0.985,ridge(np.stack([f.x/5.5,f.y/5.5,f.z/5.5],-1).reshape(-1,3))).reshape(f.z.shape); film=np.clip(0.24+0.22*c.mid+0.18*c.big,0,0.55)*sstep(140,55,f.z); sp=sstep(1.45,2.1,c.fine*0.7+c.mid*0.7+0.75*sstep(95,30,f.z))*sstep(150,50,f.z)
        c.mix(film,DRY*0.85,0.94); wetm=sstep(16,5,f.z+4*c.mid); tone=(DRY*0.72*(1-wetm[...,None])+MUD*0.62*wetm[...,None])*(0.86+0.12*c.mid+0.10*c.fine)[...,None]; m=np.clip(cake*(0.94-0.22*crk)+0.66*sp,0,0.95); c.mix(m,tone,0.94); c.rough=c.rough*(1-m*wetm)+0.55*m*wetm; c.H+=0.45*cake*(1+0.35*c.fine)-0.25*crk*cake+0.28*sp; c.wear(low=np.full(f.z.shape,700,np.float32),mud=0.0)
SPEC=dict(newsjacket=NewsJacket,jumper=Merino,ownjeans=Denim,ankle=Trainers)
