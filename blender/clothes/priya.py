"""Dr Priya Shah's own clothes, for dress.py: a teal rain shell with its hood down, a geologist's vest over it, sand-coloured field trousers, walking boots and a rucksack.
She bought nearly all of it for this. It has had one evening's rain: dark where it looks up, beaded where the cloth still throws the water off. Lengths in millimetres."""
import numpy as np
from scipy.spatial import cKDTree
from dress import P, box, lay, arc, noise, sstep, ridge, buckles
from bus import Torso, Legs, Shoes, stitch
from carrick import covered, shade
TEAL=np.float32([0.0130,0.1060,0.1130]); DEEP=np.float32([0.0080,0.0560,0.0620]); GRAPH=np.float32([0.0225,0.0235,0.0260]); ORANGE=np.float32([0.5600,0.1080,0.0120]); SAND=np.float32([0.2950,0.2080,0.1220]); MOSS=np.float32([0.0700,0.0660,0.0400])
NUBUCK=np.float32([0.1020,0.0800,0.0600]); RUBBER=np.float32([0.0190,0.0190,0.0200]); RUST=np.float32([0.3700,0.0800,0.0170]); MUD=np.float32([0.1700,0.1360,0.0960]); METAL=np.float32([0.1500,0.1500,0.1550])
def field(shape,*k): return noise(np.stack([np.broadcast_to(np.asarray(q,np.float32),shape) for q in k],-1).reshape(-1,3)).reshape(shape)
def rain(c,f,up,run,dark=0.34,rough=0.50,beads=1.0,soak=0.0):
    """up: how much the cloth looks into the rain, 0 to 1; run: how much of it runs down there. Soaked cloth is dark and smoother than dry cloth, but it stays cloth."""
    sh=f.z.shape; far=np.where(f.reg>0.5,f.al,-f.z) if hasattr(f,"reg") and np.ndim(f.reg) else -f.z; a=arc(f.ro,f.ra); m=np.clip((np.clip(up,0,1)*1.35-0.38+0.24*c.big+0.13*c.mid+0.05*c.fine)*1.6+soak,0,1)
    st=sstep(0.50,1.25,field(sh,a/6.5,far/150.0,f.reg*7.0+3)+0.45*c.big)*np.clip(run,0,1)*0.75; m=np.maximum(m,st); c.col*=(1-dark*m)[...,None]; c.rough=c.rough*(1-m)+(rough+0.03*c.mid)*m
    d=sstep(1.75,2.35,c.fine*0.80+c.pin*0.55)*np.clip(np.maximum(up,0.55*run)*1.5,0,1)*beads; c.col*=(1-0.22*d)[...,None]; c.rough=c.rough*(1-d)+0.34*d; c.H+=0.22*d; return m
def coil(c,d,k,half,pull=None):
    """A zip: its tape, and the coil of nylon down the middle."""
    t=sstep(half+0.5,half-0.1,d); c.mix(t,GRAPH*(0.80+0.12*np.sin(k*2*np.pi/1.1))[...,None],0.80); g=sstep(2.9,2.3,d); c.mix(g*(0.55+0.45*np.sign(np.sin(k*2*np.pi/1.7))),np.float32([0.055,0.056,0.060]),0.44); c.H+=0.35*g*np.sin(k*2*np.pi/1.7)-0.25*np.exp(-(d/0.5)**2)
class RainShell(Torso):
    name="Priya_Shell"; trim=TEAL*0.92; tris=36000; thin=0.50; lipuv=0.6; stand=dict(up=0.050,room=0.0165)
    def hide(s,C): return covered(C,"out/priya_fieldvest.npz",0.030)|covered(C,"out/priya_fieldvest.npz",0.018)&(C[:,2]*1000<s.zs-210)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; ax=np.abs(f.x); q.yoke=((s.zs-40+0.12*np.minimum(ax,165)-0.60*np.clip(ax-165,0,None))-f.z)*np.where(ax>165,0.85,1.0); q.yoke=np.where(a,np.maximum(q.yoke,f.al-(s.L1-92)),q.yoke); w=arc(f.ro,f.ra); q.w=w
        q.zip=np.where(f.fr,np.abs(f.x-2),far); q.cuff=np.where(a,(s.L-47)-f.al,far); q.tab=np.where(a,box(arc(f.ro,f.ra,28),f.al-(s.L-28),37,12.5,5),far); q.hem=np.where(f.t,f.z-s.hem-25,far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); q.under=np.where(a,np.abs(arc(f.ro,f.ra,-100)),far); q.head=np.where(a,np.abs(f.al-64),far); return q
    def relief(s,f,mm):
        q=s.parts(f); a=arc(f.ro,f.ra); near=np.exp(-(np.clip(np.minimum(np.where(q.arm,q.cuff,99.0),np.where(f.t,q.hem,99.0)),0,None)/30.0)); u=np.where(q.arm,a,np.radians(f.ro)*170); h=0.45*noise(mm/74)+0.22*noise(mm/25+5)+0.60*np.clip(ridge(mm/52+9),0,1)**4+0.20*np.clip(ridge(mm/15+3),0,1)**4+0.55*near*np.sin(u*2*np.pi/15.0+2.0*noise(mm/40))
        h=h+np.where(q.arm,buckles(f,mm,s.L1,0.46),buckles(f,mm,s.L1,0.26)); h=h+lay(f,q.yoke,0.50,0.6)+lay(f,q.cuff,0.8,0.8)+lay(f,q.tab,2.0,0.9)+lay(f,q.hem,0.7,0.8)+0.55*np.exp(-(q.side/3.4)**2)+0.55*np.exp(-(q.under/3.4)**2)+0.7*np.exp(-(q.head/3.2)**2)
        return h+np.where(q.zip<40,1.5*sstep(12,9.5,q.zip)-0.8*sstep(3.4,2.4,q.zip),0)
    def lip(s,f,c): c.col[...]=TEAL*0.92*(1+0.05*c.fine)[...,None]; c.rough[...]=0.60; h=f.al; on=f.reg==5; d=np.where(on&(h<62),np.abs(np.radians(f.ro)*66-2),99.0); y=sstep(28,32,h)*on*sstep(62,58,h); c.mix(y*0.0,DEEP); c.mix(sstep(11.0,10.4,d),DEEP*0.80,0.56); c.mix(sstep(2.6,2.0,d),np.float32([0.0100,0.0105,0.0115]),0.42); c.H+=np.where(d<40,1.3*sstep(12,9.5,d)-0.8*sstep(3.4,2.4,d),0); c.row(np.where(d<60,np.abs(d-15),99.0),h,1.0,pitch=2.6,length=2.0,w=0.28); c.mix(sstep(58,61,h)*on,GRAPH*1.5*(1+0.06*c.fine)[...,None],0.88)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(TEAL,0.68); rip=np.maximum(sstep(0.36,0.12,np.abs((c.mmx%4.4)-2.2)),sstep(0.36,0.12,np.abs((c.mmy%4.4)-2.2))); c.col*=(0.965+0.055*rip)[...,None]; c.H+=0.03*rip; y=sstep(0.4,-0.4,q.yoke); c.mix(y,DEEP*(1+0.07*c.fine+0.05*rip)[...,None],0.70)
        g=np.maximum(sstep(0.5,-0.5,q.tab),0); c.mix(g,GRAPH*1.15*(1+0.10*c.fine)[...,None],0.76); d=q.zip; c.mix(sstep(11.0,10.4,d),DEEP*0.80,0.52); c.mix(sstep(2.6,2.0,d),np.float32([0.0100,0.0105,0.0115]),0.42); c.H-=0.4*np.exp(-(d/0.6)**2)
        for l,k in((np.where(q.arm,q.cuff,99.0)-3,a),(np.where(f.t,q.hem,99.0)-3,a),(q.tab+3,f.al+a),(np.where(f.fr,np.abs(d-15),99.0),f.z)): c.row(np.abs(l) if l is not None else l,k,1.0,pitch=2.6,length=2.0,w=0.28)
        for l in(q.yoke,q.side,q.under,q.head): e=np.exp(-(np.where(np.abs(l)<30,l,99.0)/0.7)**2); c.col*=(1-0.40*e)[...,None]; c.ao*=1-0.25*np.exp(-(np.where(np.abs(l)<30,l,99.0)/2.6)**2)
        w=arc(f.ro,f.ra,0); on=f.reg==1                                                      # her shell's maker: three layers of rock, printed small in silver on the left sleeve
        for i,h in enumerate((0.0,7.0,13.0)): z=f.al-170-h; k=np.abs(z-1.8*np.sin(w*2*np.pi/26.0+i*0.9))-(1.9-0.35*i); c.tape(np.where(on&(np.abs(w)<17),sstep(0.25,-0.25,k),0))
        up=np.where(f.t,sstep(205,24,s.zs+34-f.z),sstep(245,40,f.al)*np.clip(0.30+0.95*np.cos(np.radians(f.ro)),0,1)); run=np.where(q.arm,sstep(420,120,f.al)*np.clip(0.4+0.8*np.cos(np.radians(f.ro)),0,1),0.7); rain(c,f,up,run,0.34,0.57,0.75); c.seams([q.cuff,q.tab,q.hem]); shade(c,0.22,0.05)
class FieldVest:
    """Light ripstop canvas, bound at every edge: two deep pockets at the hip, one for the pencils, a row of loops on the chest that things clip into."""
    kind="top"; name="Priya_Vest"; trim=GRAPH; tab=False; collar=False; smooth=0.013; tris=28000; thin=0.42; lipuv=0.55
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.zv=i["zv"]*1000; s.b=b; s.yc=b.h("spine_03")[1]*1000-10; s.rim=None
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,2).astype(int)
    def ready(s,X,v0,F):
        from collections import Counter
        e=Counter((min(a,b),max(a,b)) for f in F for a,b in zip(f,f[1:]+f[:1])); k=np.array([q for q,n in e.items() if n==1]); s.rim=cKDTree(np.vstack([v0[k[:,0]]*(1-t)+v0[k[:,1]]*t for t in(0,0.25,0.5,0.75)])*1000)
    def cut(s,X,F,N): c=np.array([X[list(f)].mean(0) for f in F]); n=np.array([N[list(f)].mean(0) for f in F]); return np.where(n[:,1]+0.6*(c[:,1]*1000-s.yc)/130<0,0,2)
    def parts(s,f):
        q=P(); far=99.0; q.edge=s.rim.query(np.stack([f.x,f.y,f.z],-1).reshape(-1,3))[0].reshape(f.z.shape); q.fr=f.y<s.yc; ax=np.abs(f.x); z=f.z; q.zip=np.where(q.fr&(z<s.zv+6),np.abs(f.x),far); F_=lambda d: np.where(q.fr,d,far)
        q.low=F_(box(ax-90,z-(s.hem+100),51,62,8)); q.flap=F_(box(ax-90,z-(s.hem+158),55,19,5)); q.pen=F_(box(f.x-48,z-(s.zs-180),22,50,5)); q.slot=F_(np.where((np.abs(f.x-48)<22)&(np.abs(z-(s.zs-180))<50),np.minimum(np.abs(f.x-41),np.abs(f.x-55)),far)); q.map=F_(box(f.x+48,z-(s.zs-182),25,50,6)); q.mflap=F_(box(f.x+48,z-(s.zs-137),28,14,5))      # both between the zip and the straps of the rucksack
        q.web=F_(np.where((ax>17)&(ax<132),np.abs(z-(s.zs-98))-10.0,far)); q.tack=far; q.yoke=np.abs(z-(s.zs-34)); q.snap=np.minimum(F_(np.hypot(ax-90,z-(s.hem+148))),F_(np.hypot(f.x+48,z-(s.zs-143)))); q.ax=ax; return q
    def relief(s,f,mm):
        q=s.parts(f); far=sstep(3,40,q.edge); h=0.9*noise(mm/64)+0.42*noise(mm/23+5)+0.7*np.clip(ridge(mm/46+11),0,1)**3; h=1.3*np.log1p(np.exp(np.clip((h+1.6)/1.3,-20,20)))*far
        pocket=lay(f,q.low,12.0,7.0)*(1+0.22*np.clip((s.hem+150-f.z)/110,0,1))+1.1*np.clip(ridge(mm/26+4),0,1)**3*sstep(2,-9,q.low); h=h+pocket+lay(f,q.flap,3.0,1.3)+lay(f,q.pen,4.2,2.6)-1.0*np.exp(-(q.slot/1.3)**2)+lay(f,q.map,6.0,3.6)+lay(f,q.mflap,2.6,1.2)
        web=lay(f,q.web,2.0,0.8); return h+web+0.7*sstep(10.5,9.0,q.edge)+np.where(q.zip<30,1.2*sstep(14,11.5,q.zip)-0.9*sstep(5.0,3.6,q.zip),0)
    def lip(s,f,c): c.col[...]=GRAPH*1.15; c.rough[...]=0.86
    def paint(s,f,c):
        q=s.parts(f); c.base(MOSS,0.90); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/0.95)*np.sin(c.mmy*2*np.pi/0.95); rip=np.maximum(sstep(0.45,0.15,np.abs((c.mmx%6.4)-3.2)),sstep(0.45,0.15,np.abs((c.mmy%6.4)-3.2))); c.col*=(0.90+0.16*wv+0.07*rip+0.03*c.mid)[...,None]; c.H+=0.05*wv+0.05*rip
        bind=sstep(9.6,9.0,q.edge); ribs=0.5+0.5*np.sin(q.edge*2*np.pi/1.6); c.mix(bind,GRAPH*(1.0+0.35*ribs)[...,None],0.88); coil(c,q.zip,f.z,11.0)
        w=sstep(0.4,-0.4,q.web); c.mix(w,GRAPH*(1.05+0.40*np.sin(q.ax*2*np.pi/1.9))[...,None],0.84); tk=w*sstep(1.7,1.1,np.abs(((q.ax-19)%22))); c.mix(tk,ORANGE*(0.80+0.20*np.sin(f.z*2*np.pi/1.2))[...,None],0.78); c.H+=0.5*tk
        sn=sstep(6.4,5.8,q.snap); c.mix(sn,GRAPH*2.2,0.40); c.H+=0.9*sn*np.sqrt(np.clip(1-(q.snap/6.6)**2,0,1)); pipe=sstep(1.6,1.0,q.yoke)*(1-bind); c.tape(pipe); c.H+=0.6*pipe
        for l,k in((q.low+3,f.z+f.x),(q.flap+3,f.z+f.x),(q.flap+8,f.z+f.x),(q.pen+3,f.z+f.x),(q.slot-0.0,f.z),(q.map+3,f.z+f.x),(q.mflap+3,f.z+f.x),(q.web+2.6,f.x),(np.abs(q.zip-14.5),f.z),(np.abs(q.edge-7.6),f.x+f.z),(np.abs(q.yoke-6),f.x)): c.row(l,k,1.0,pitch=2.9,length=2.1,w=0.36)
        c.seams([q.low,q.flap,q.pen,q.map,q.mflap,q.web]); top=np.clip(sstep(150,18,s.zs+30-f.z)+0.55*sstep(6,-2,q.flap)+0.35*sstep(6,-2,q.mflap),0,1); f2=P(); f2.reg=np.zeros_like(f.z); f2.al=f.al; f2.z=f.z; f2.ro=f.x; f2.ra=np.full_like(f.z,57.3); rain(c,f2,top,np.full_like(f.z,0.55),0.42,0.66,0.35); shade(c,0.26,0.07)
class FieldPants(Legs):
    """Quick-drying cloth the colour of sand, with a shaped knee and a zipped pocket on each thigh. The rain has darkened the thighs, and the grass the hems."""
    name="Priya_Trousers"; trim=SAND*0.9; tris=26000; reach=0.120; thin=0.6
    def parts(s,f):
        q=P(); a,q.se=arc(f.ro,f.ra),np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; q.hem=f.z-(s.lz+24); q.waist=(s.zw-40)-f.z; q.knee=box(a,f.z-(s.zk+2),57,86,30); q.dart=np.where((np.abs(np.abs(a)-57)<30),np.minimum(np.abs(f.z-(s.zk+18)-0.25*(np.abs(a)-57)),np.abs(f.z-(s.zk-22)+0.25*(np.abs(a)-57))),99.0); t=arc(f.ro,f.ra,74); q.zip=np.where(np.abs(f.z-(s.zk+206))<70,np.abs(t+0.10*(f.z-s.zk-206)),99.0); q.patch=box(t+26,f.z-(s.zk+196),44,92,10); q.front=np.where(np.abs(f.ro)<90,np.abs(a),99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); a=arc(f.ro,f.ra); back=np.clip(-np.cos(np.radians(f.ro)),0,1); h=0.7*noise(mm/58)+0.35*noise(mm/21+5)+0.55*np.clip(ridge(mm/50+7),0,1)**3
        for z0,k_,w_ in((-64,1.2,11),(-30,2.3,9),(0,2.9,8),(30,2.2,9),(66,1.2,12)): h=h+k_*back*np.exp(-((f.z-s.zk-z0-0.18*np.abs(arc(f.ro,f.ra,180)))/w_)**2)
        for z0,k_ in((-26,1.0),(10,1.3),(44,0.9)): h=h+k_*(1-back)*np.exp(-((f.z-s.lz-90-z0-0.12*a-6*noise(mm/70))/8.5)**2)
        return h+lay(f,q.knee,0.8,1.0)+1.1*np.exp(-(q.se/2.6)**2)-0.8*np.exp(-(q.dart/2.2)**2)+lay(f,q.hem,0.9,0.9)+lay(f,q.waist,1.8)+lay(f,q.patch,1.4,1.4)+np.where(q.zip<30,1.0*sstep(8,6,q.zip)-0.7*sstep(3.4,2.2,q.zip),0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(SAND,0.88); tw=0.5+0.5*np.sin((c.mmx+0.6*c.mmy)*2*np.pi/0.95); c.col*=(0.93+0.11*tw+0.03*c.mid+0.03*c.big)[...,None]; c.H+=0.035*tw; k=sstep(0.6,-0.6,q.knee); c.mix(k*0.75,SAND*np.float32([0.80,0.79,0.80])*(1+0.05*c.fine)[...,None],0.90); coil(c,q.zip,f.z,5.6)
        for l,k_ in((q.knee+3,f.z+a),(q.knee+8,f.z+a),(q.se-4,f.z),(q.hem-1,a),(q.waist+3,a),(q.patch+3,f.z+a),(np.abs(q.zip-8.5),f.z)): c.row(l,k_,1.0,pitch=2.7,length=2.0,w=0.34)
        c.seams([q.knee,q.patch,q.hem]); front=np.clip(np.cos(np.radians(f.ro)),0,1); up=front**0.8*sstep(s.zk-70,s.zk+130,f.z)*0.78; f2=P(); f2.reg=np.zeros_like(f.z); f2.al=f.al; f2.z=f.z; f2.ro=f.ro; f2.ra=f.ra; rain(c,f2,up,front*0.55,0.42,0.70,0.25)
        w0=s.lz+70+14*np.sin(np.radians(f.ro)*2+f.reg*2.1)+18*c.big+8*c.mid; wet=sstep(15,-20,f.z-w0+4*c.fine); c.col*=(1-0.46*wet)[...,None]; c.rough=c.rough*(1-wet)+0.66*wet; sp=sstep(1.55,2.5,c.fine*0.85+c.mid*0.55+1.0*sstep(110,8,f.z-s.lz))*sstep(250,30,f.z-s.lz); c.mix(sp*0.55,MUD*0.72,0.92); shade(c,0.30,0.08)
class Hikers(Shoes):
    """Walking boots with one day's miles on them: grey-brown nubuck, a rubber rand all round, a padded collar, laces with an orange fleck."""
    name="Priya_Boots"; trim=GRAPH*1.3; tris=15000
    def parts(s,f): q=super().parts(f); q.rand=f.z-(27+5*np.sin(f.y/41.0)); q.pad=(s.top-42)-f.z; q.toe=f.y-(s.toe+25)-(f.z-20)*0.42; q.eye=np.where((f.z>44)&(f.y<s.y-2),np.abs(np.abs(s.tongue(f)[0])-23),99.0); return q
    def relief(s,f,mm): q=s.parts(f); h=super().relief(f,mm); x,t=s.tongue(f); return h+lay(f,q.rand,1.4,0.9)+lay(f,np.where(f.z<70,q.toe,99.0),1.6,1.0)+2.4*sstep(4,-4,q.pad)*np.sin(np.clip((f.z-(s.top-42))/42,0,1)*np.pi)**0.6+np.where(t,1.4*sstep(27,24,np.abs(x))-1.6*sstep(17,14,np.abs(x)),0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(NUBUCK,0.92); nap=0.10*c.mid+0.07*c.fine+0.05*c.big; c.col=NUBUCK*(1+nap)[...,None]; sole=sstep(0.6,-0.6,q.sole-6); rand=np.maximum(sstep(0.6,-0.6,q.rand),sstep(0.6,-0.6,np.where(f.z<70,q.toe,99.0))); pad=sstep(0.6,-0.6,q.pad); mesh=0.5+0.5*np.sin(c.mmx*2*np.pi/1.8)*np.sin(c.mmy*2*np.pi/1.8); c.mix(pad,GRAPH*(0.95+0.45*mesh)[...,None],0.90); c.H+=0.10*pad*mesh; c.mix(rand,RUBBER*1.35*(1+0.10*c.fine)[...,None],0.72); c.mix(sole,RUBBER,0.80); c.mix(sstep(1.2,0.5,np.abs(q.sole-6)),ORANGE*0.70,0.75)
        x,t=s.tongue(f); t=t&(f.z<s.top-20); gap=sstep(16,14.5,np.abs(x))*t; c.mix(gap,GRAPH*(0.80+0.30*mesh)[...,None],0.88); lace=sstep(0.6,-0.4,np.abs(((f.y+f.z*0.35+0.30*np.abs(x))%12.5)-6.2)-1.9)*sstep(20,18.5,np.abs(x))*t; fleck=0.5+0.5*np.sign(np.sin((x+f.y)*2*np.pi/7.0)); c.mix(lace,GRAPH*1.7*(1-fleck*0.55)[...,None]+ORANGE*(0.45*fleck)[...,None],0.84); c.H+=1.1*lace
        hook=np.where(t,np.hypot(np.abs(x)-22.5,((f.y+f.z*0.35)%12.5)-6.2),99.0); h_=sstep(2.9,2.4,hook); c.mix(h_,METAL,0.40); c.H+=0.9*h_
        for l,k in((q.heel-4,f.z+f.x),(q.back-4,f.z),(np.where(t,np.abs(x)-28,99.0),f.y),(q.pad-3,a)): c.row(l,k,(1.0-sole)*(1-rand),pitch=2.6,length=1.9,w=0.34)
        c.seams([q.rand,q.heel,q.pad,q.sole-6]); wet=sstep(74,40,f.z+9*c.big+4*c.mid); c.col*=(1-0.32*wet*(1-rand))[...,None]; c.rough=c.rough*(1-0.22*wet); sp=sstep(1.25,2.6,c.fine*0.55+c.mid*0.65+0.9*sstep(34,2,f.z))*sstep(80,6,f.z); film=0.30*sstep(30,2,f.z)*(0.7+0.3*c.mid); c.mix(np.clip(sp*0.55+film,0,0.8),MUD*(0.50+0.08*c.fine)[...,None],0.93); c.H+=0.35*sp; shade(c,0.30,0.06)
class Rucksack:
    """Thirty litres, bought last week: the cloth still stands by itself, the webbing is still flat. Its own box is given by info: middle, half sizes (m)."""
    kind="top"; name="Priya_Pack"; trim=RUST; tab=False; collar=False; rigid="spine_04"; tris=20000
    def __init__(s,b,i): s.c=np.array(i["c"])*1000; s.r=np.array(i["r"])*1000; s.back=i["back"]*1000; s.mid=np.array([0,b.h("spine_04")[1],b.h("upperarm_l")[2]-0.17])*1000
    def cut(s,X,F,N):
        n=np.array([N[list(f)].mean(0) for f in F]); m=np.array([X[list(f)].mean(0) for f in F])*1000; onpack=m[:,1]>s.back-6; k=np.argmax(np.stack([n[:,1],-n[:,1],n[:,0],-n[:,0],n[:,2]*1.1,-n[:,2]],1),1); side=np.where(m[:,0]>0,0,1); out=((m-s.mid)*n).sum(1)>0; return np.where(onpack,k,10+side+2*out)
    def parts(s,f):
        q=P(); x,y,z=f.x-s.c[0],f.y-s.c[1],f.z-s.c[2]; far=99.0; rx,ry,rz=s.r; q.on=(f.y>s.back-6)&~((z>rz*0.74)&(y<-ry*0.62)&(np.abs(x)>34)); w=lambda d: np.where(q.on,d,far); q.x,q.y,q.z=x,y,z; back=y>ry*0.35; q.lid=w((rz*0.44+0.10*np.abs(y))-z); q.base=w(z+rz*0.80); q.front=w(np.where(back,box(x,z+rz*0.20,rx*0.60,rz*0.56,26),far)); q.zip=w(np.where(back&(np.abs(x)<rx*0.72),np.abs(z-rz*0.66),far))
        q.daisy=w(np.where(back,np.abs(x)-10.0,far)); q.side=w(np.where(~back&(np.abs(x)>rx*0.70),(-rz*0.18+0.30*y)-z,far))*1.0; q.comp=w(np.where((np.abs(x)>rx*0.60),np.minimum(np.abs(z-rz*0.22),np.abs(z+rz*0.50))-6.5,far)); q.strap=~q.on; return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.8*noise(mm/56)+0.35*noise(mm/20+5)+0.7*np.clip(ridge(mm/48+3),0,1)**3; pad=np.where(q.on,0,1.0); return h*np.where(q.on,1.0,0.35)+lay(f,q.lid,3.4,2.0)+lay(f,q.front,4.5,3.0)+lay(f,q.daisy,1.6,0.7)*(0.75+0.25*np.sign(np.sin(q.z*2*np.pi/38.0)))+lay(f,q.comp,1.8,0.8)+lay(f,q.base,0.8,0.8)+np.where(q.zip<30,1.6*sstep(12,9,q.zip),0)
    def paint(s,f,c):
        q=s.parts(f); c.base(RUST,0.80); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/1.0)*np.sin(c.mmy*2*np.pi/1.0); rip=np.maximum(sstep(0.5,0.15,np.abs((c.mmx%7.0)-3.5)),sstep(0.5,0.15,np.abs((c.mmy%7.0)-3.5))); c.col*=(0.90+0.13*wv+0.06*rip+0.03*c.mid)[...,None]; c.H+=0.05*wv+0.05*rip
        lid=sstep(0.6,-0.6,q.lid); c.mix(lid,RUST*0.80*(0.92+0.12*wv+0.04*c.mid)[...,None],0.80); g=np.maximum.reduce([sstep(0.6,-0.6,q.base),sstep(0.6,-0.6,q.front)*0.94]); knit=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/2.3)*np.sin((c.mmx-c.mmy)*2*np.pi/2.3); c.mix(g,GRAPH*(0.95+0.45*knit)[...,None],0.88); c.H+=0.12*g*knit
        w=np.maximum(sstep(0.5,-0.5,q.daisy),sstep(0.5,-0.5,q.comp)); web=0.5+0.5*np.sin((q.x+q.z)*2*np.pi/2.0); c.mix(w,GRAPH*(0.90+0.40*web)[...,None],0.82); tk=sstep(0.5,-0.5,q.daisy)*sstep(2.0,1.2,np.abs(((q.z+400)%38)-19)); c.mix(tk,ORANGE*0.95,0.75); c.H+=0.5*tk; coil(c,np.where(np.abs(q.x)<s.r[0]*0.70,q.zip,99.0),q.x,6.0)
        st=np.where(q.strap,1.0,0.0); air=0.5+0.5*np.sin(c.mmx*2*np.pi/2.6)*np.sin(c.mmy*2*np.pi/2.6); c.mix(st,GRAPH*(0.95+0.40*air)[...,None],0.90); c.H+=0.10*st*air
        for l,k in((q.lid+4,f.x+f.y),(q.front+4,f.x+f.z),(q.daisy+2.2,f.z),(q.comp+2.0,f.y+f.x),(q.base+4,f.x+f.y),(np.abs(q.zip-11),f.x)): c.row(l,k,1.0,pitch=3.2,length=2.4,w=0.42)
        c.seams([q.lid,q.front,q.base,q.daisy,q.comp]); f2=P(); f2.reg=np.zeros_like(f.z); f2.al=f.al; f2.z=f.z; f2.ro=f.x+f.y; f2.ra=np.full_like(f.z,57.3); up=np.where(q.on,np.clip(sstep(s.r[2]*0.52,s.r[2]*0.98,q.z)+0.25*lid,0,1),0.45*sstep(s.mid[2]+60,s.mid[2]+190,f.z)); rain(c,f2,up,np.where(q.on,0.75,0.2),0.38,0.60,np.where(q.on,0.7,0.0)); shade(c,0.26,0.06)
SPEC=dict(rainshell=RainShell,fieldvest=FieldVest,fieldpants=FieldPants,ankle=Hikers,pack=Rucksack)
