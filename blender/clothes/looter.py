"""The looter for dress.py: a waxed field jacket with patch pockets, slate canvas trousers with a mended knee, old boots, an army rucksack. All of it has been
through years of damp cellars: grease where his hands go, the wax gone from the creases, clay up to the knee. Millimetres."""
import numpy as np
import eli, moss
from dress import P, box, lay, arc, noise, sstep, ridge
WAX=np.float32([0.0470,0.0415,0.0255]); GREASE=np.float32([0.0105,0.0092,0.0068]); CORD=np.float32([0.0330,0.0200,0.0110]); SLATE=np.float32([0.0275,0.0280,0.0310]); CANVAS=np.float32([0.0560,0.0560,0.0340]); WEB=np.float32([0.0330,0.0300,0.0190]); BRASS=np.float32([0.115,0.078,0.032])
class Jacket:
    kind="top"; name="Looter_Jacket"; trim=CORD; tab=False; smooth=0.024
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000; s.b=b
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)+10*(np.abs(ro)>90)).astype(int)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; mid=(s.hem+s.zs)/2; q.flap=np.where(f.fr,box(f.x-11,f.z-mid-6,31,(s.zs-s.hem)/2+26,4),far); ax=np.abs(f.x)-100; q.chest=np.where(f.fr,box(ax,f.z-(s.zs-176),50,60,8),far); q.cflap=np.where(f.fr,box(ax,f.z-(s.zs-126),54,21,6),far)
        q.pock=np.minimum(*[np.where(f.t,box(arc(f.ro,f.ra,c),f.z-(s.hem+122),84,86,10),far) for c in(47,-47)]); q.pflap=np.minimum(*[np.where(f.t,box(arc(f.ro,f.ra,c),f.z-(s.hem+198),89,27,7),far) for c in(47,-47)])
        q.belt=np.where(f.t,np.abs(f.z-(s.zs-330))-16,far); q.yoke=np.where(f.t,(s.zs-52+14*np.cos(f.x/60.0))-f.z,far); q.elbow=np.where(a,box(arc(f.ro,f.ra,-90),f.al-(s.L1+6),52,86,26),far); q.cuff=np.where(a,(s.L-48)-f.al,far)
        q.patch=np.where(f.bk,box((f.x+58)+0.12*(f.z-s.zs+250),(f.z-(s.zs-250))-0.12*(f.x+58),44,34,5),far); q.tear=np.where(f.t&(f.x>0),np.abs((f.z-(s.hem+66))+0.8*(arc(f.ro,f.ra,64)))-1.2,far); q.tear=np.where((np.abs(arc(f.ro,f.ra,64))<26)&(f.z<s.hem+110),q.tear,far)
        yy=((f.z-s.hem-34)%104)-52; q.snap=np.where(f.fr&(f.z<s.zs-20),np.hypot(f.x-26,yy),far); q.snap=np.minimum(q.snap,np.where(f.fr,np.hypot(ax,f.z-(s.zs-138)),far)); q.snap=np.minimum(q.snap,np.minimum(*[np.where(f.t,np.minimum(np.hypot(arc(f.ro,f.ra,c)-56,f.z-(s.hem+184)),np.hypot(arc(f.ro,f.ra,c)+56,f.z-(s.hem+184))),far) for c in(47,-47)])); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.9*noise(mm/62)+0.45*noise(mm/21+5)+0.22*noise(mm/9+2); h=h+lay(f,q.pock,11.0,7.0)+lay(f,q.pflap,3.0,1.4)+lay(f,q.chest,6.0,4.0)+lay(f,q.cflap,2.8,1.3)+lay(f,q.flap,3.2,1.5)+lay(f,q.yoke,1.6,1.2)+lay(f,q.elbow,1.5)+lay(f,q.cuff,1.6)+lay(f,q.patch,1.6)
        h=h+np.where(f.t,np.exp(-(q.belt.clip(0)/16.0)**2)*(1.2+1.9*noise(mm/np.array([8.0,8.0,60.0]))),0)-1.4*np.exp(-(q.tear.clip(0)/2.6)**2)*(q.tear<50)+2.4*sstep(7.4,5.6,q.snap); side=f.t&(f.z<s.zs-120); return h+np.where(side,1.3*np.exp(-((np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra)/3.0)**2),0)+np.where(q.arm,1.7*np.exp(-((f.al-68)/3.4)**2),0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(WAX,0.84); dry=sstep(-0.1,1.7,c.mid*0.8+0.6*c.big); c.mix(dry*0.42,WAX*1.75+np.float32([0.012,0.011,0.008]),0.92); wet=sstep(0.5,1.9,-c.big*0.8+0.5*c.mid); c.mix(wet*0.45,WAX*0.52,0.74)
        c.mix(sstep(0.6,-0.6,q.elbow),CORD*(0.75+0.35*c.cord),0.88); c.mix(sstep(0.6,-0.6,q.cuff),CORD*(0.62+0.55*(0.5+0.5*np.sin(a*2*np.pi/3.4)))[...,None],0.90); c.mix(sstep(0.6,-0.6,q.patch),np.float32([0.060,0.030,0.018])*(0.85+0.3*c.cord),0.90)
        near=lambda d,w: np.exp(-(np.abs(d).clip(0,200)/w)**2); g=np.clip(0.75*near(q.pflap+14,17)+0.6*near(q.cflap+8,14)+0.55*near(q.flap+8,15)*(f.z<s.zs-60)+0.9*near(q.cuff-8,22)*q.arm,0,1)*(0.55+0.35*c.mid+0.2*c.fine).clip(0,1); c.mix(np.clip(g,0,1)*0.75,GREASE,0.72)
        c.mix(sstep(3.4,1.2,q.tear),np.float32([0.006,0.005,0.004]),0.9); fr=sstep(9,3,q.tear)*(0.5+0.5*c.pin.clip(-1,1)); c.mix(fr*0.6,WAX*2.6+0.02,0.92)
        for l,k in((q.pock+4,f.z+a),(q.pflap+4,f.z+a),(q.pflap+9,f.z+a),(q.chest+4,f.z+f.x),(q.cflap+4,f.z+f.x),(q.flap+4,f.z),(q.flap+10,f.z),(q.yoke+4,f.x+f.y),(q.yoke+9,f.x+f.y),(q.belt-1,f.x+f.y),(q.elbow+4,f.al+a),(q.cuff+4,a),(np.where(f.t,f.z-s.hem-16,99.0),a),(np.where(q.arm,f.al-76,99.0),a)): c.row(l,k,1.0,pitch=3.2,length=2.3,w=0.40)
        c.row(q.patch+5,(f.z+f.x)*1.0,1.0,pitch=7.5,length=5.5,w=0.75); c.seams([q.pock,q.pflap,q.chest,q.cflap,q.flap,q.elbow,q.yoke,q.cuff,q.patch]); sn=sstep(6.4,5.8,q.snap); c.mix(sn,BRASS*(0.8+0.25*c.fine[...,None]),0.55); c.wear(low=np.where(f.t,f.z-s.hem+20,np.where(q.arm,s.L-f.al+20,400.0)),mud=0.75)
class Pants(moss.Cargo):
    name="Looter_Trousers"; trim=SLATE; tris=24000
    def paint(s,f,c):
        was=moss.OLIVE; moss.OLIVE=SLATE
        try: super().paint(f,c)
        finally: moss.OLIVE=was
        k=np.where(f.reg<1.5,box(arc(f.ro,f.ra,4),(f.z-(s.zk-6))-0.10*arc(f.ro,f.ra,4),62,74,7),99.0); m=sstep(0.6,-0.6,k)*(1-0.55*sstep(0.5,1.8,c.fine+0.5*c.mid)); c.mix(m*0.85,np.float32([0.050,0.044,0.030])*(0.85+0.3*c.cord),0.90); c.row(k+5,f.z+f.x,1.0,pitch=7.0,length=5.0,w=0.75); c.seams([k])
class Boots(eli.Workboots):
    name="Looter_Boots"; trim=np.float32([0.030,0.026,0.022]); tris=13000
    def paint(s,f,c): super().paint(f,c); c.col*=np.float32([0.66,0.62,0.60]); c.rough=np.maximum(c.rough,0.80)
class Pack:
    """An old army rucksack. Its own box is given by info: middle, half sizes (m)."""
    kind="top"; name="Looter_Pack"; trim=CANVAS; tab=False; collar=False; rigid="spine_04"; tris=15000
    def __init__(s,b,i): s.c=np.array(i["c"])*1000; s.r=np.array(i["r"])*1000; s.back=i["back"]*1000; s.mid=np.array([0,b.h("spine_04")[1],b.h("upperarm_l")[2]-0.17])*1000
    def cut(s,X,F,N):
        n=np.array([N[list(f)].mean(0) for f in F]); m=np.array([X[list(f)].mean(0) for f in F])*1000; onpack=m[:,1]>s.back-6; k=np.argmax(np.stack([n[:,1],-n[:,1],n[:,0],-n[:,0],n[:,2]*1.1,-n[:,2]],1),1); side=np.where(m[:,0]>0,0,1); out=((m-s.mid)*n).sum(1)>0; return np.where(onpack,k,10+side+2*out)             # each strap: its outside and its inside
    def parts(s,f):
        q=P(); x,y,z=f.x-s.c[0],f.y-s.c[1],f.z-s.c[2]; q.on=f.y>s.back-6; far=99.0; w=lambda d: np.where(q.on,d,far); q.lid=w((s.r[2]*0.30)-z+0.0*x); q.pocket=w(np.where(y>s.r[1]*0.35,box(x,z+s.r[2]*0.42,s.r[0]*0.66,s.r[2]*0.44,12),far)); q.pf=w(np.where(y>s.r[1]*0.35,box(x,z+s.r[2]*0.06,s.r[0]*0.70,s.r[2]*0.13,8),far))
        q.st=w(np.where(y>-s.r[1]*0.4,np.abs(np.abs(x)-s.r[0]*0.46)-12.5,far)); q.bk=np.where((np.abs(np.abs(x)-s.r[0]*0.46)<20)&q.on&(y>0),np.maximum(np.abs(np.abs(x)-s.r[0]*0.46)-17,np.abs(z+s.r[2]*0.10)-13),far); q.x,q.z=x,z; return q
    def relief(s,f,mm):
        q=s.parts(f); return 0.9*noise(mm/48)+0.5*noise(mm/17+5)+lay(f,q.lid,3.0,1.6)+lay(f,q.pocket,5.0,4.0)+lay(f,q.pf,2.6,1.4)+lay(f,q.st,1.8,0.8)+lay(f,q.bk,2.4,0.8)
    def paint(s,f,c):
        q=s.parts(f); c.base(CANVAS,0.92); tw=0.5+0.5*np.sin(c.mmx*2*np.pi/1.9)*np.sin(c.mmy*2*np.pi/1.9); c.col*=(0.84+0.28*tw)[...,None]; c.mix(sstep(0.0,1.8,c.big+0.5*c.mid)*0.40,CANVAS*1.5+0.012); c.mix(sstep(0.4,1.9,-c.big+0.4*c.mid)*0.45,CANVAS*0.45); w=sstep(0.5,-0.5,q.st); w=np.maximum(w,np.where(q.on,0,1)); c.mix(w,WEB*(0.75+0.5*(0.5+0.5*np.sin(c.mmx*2*np.pi/2.2)))[...,None],0.90)
        b=sstep(0.6,-0.6,q.bk); hole=np.maximum(np.abs(np.abs(q.x)-s.r[0]*0.46)-10,np.abs(q.z+s.r[2]*0.10)-6.5); c.mix(b*sstep(-0.6,0.6,hole),np.float32([0.080,0.076,0.070])*(0.7+0.3*c.fine[...,None]),0.55)
        for l,k in((q.lid+5,f.x+f.y),(q.lid+10,f.x+f.y),(q.pocket+4,f.x+f.z),(q.pf+4,f.x+f.z),(q.st+2.4,f.z+f.y)): c.row(l,k,1.0,pitch=3.6,length=2.6,w=0.5)
        c.seams([q.lid,q.pocket,q.pf,q.st,q.bk]); c.wear(low=np.where(q.on,(f.z-(s.c[2]-s.r[2]))*1.2+60,400.0),mud=0.55)
