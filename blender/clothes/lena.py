"""Dr Lena Ward for dress.py: eighteen months in a cabin at the end of a pipe. A waxed jacket down to the hip, the wax gone pale where it bends and rubs, its corduroy collar worn bare, one
press stud missing, the cuffs frayed, a tide mark at the hem; under it a thick oatmeal jumper with a stretched neck, darned in one place and holed in two; brown canvas trousers with
clay on one knee, their ends in black wellington boots with dry mud up to the ankle. Millimetres."""
import numpy as np
import looter, moss
from dress import P, box, lay, arc, noise, sstep, ridge, Boots, cloud
from bus import Torso
from shell import round_neck
WAX=np.float32([0.0440,0.0420,0.0235]); BARE=np.float32([0.1180,0.1080,0.0740]); CORD=np.float32([0.0400,0.0240,0.0125]); SHINE=np.float32([0.0190,0.0205,0.0120]); BRASS=np.float32([0.150,0.105,0.045])
OAT=np.float32([0.400,0.335,0.235]); DARN=np.float32([0.135,0.085,0.050]); BROWN=np.float32([0.0800,0.0480,0.0260]); CLAY=np.float32([0.330,0.315,0.275]); RUBBER=np.float32([0.0125,0.0128,0.0130]); MUD=np.float32([0.250,0.200,0.145])
class Waxed(looter.Jacket):
    name="Lena_Jacket"; trim=CORD; tris=42000; smooth=0.010; fold=dict(up=0.032,room=0.012,wide=0.058,steep=1.0)
    def parts(s,f):
        q=super().parts(f); far=99.0; q.patch=np.full_like(f.z,far); q.tear=np.full_like(f.z,far); q.belt=np.full_like(f.z,far); q.elbow=np.where(q.arm,box(arc(f.ro,f.ra,-90),f.al-(s.L1+6),50,80,40),far); q.chest=np.full_like(f.z,far); q.cflap=np.full_like(f.z,far)
        q.pocks=np.where(f.fr,box(np.abs(f.x)-96,f.z-(s.zs-196),46,62,8),far); q.welt=np.where(f.fr,box(np.abs(f.x)-96,f.z-(s.zs-140),48,8,3),far)      # hand-warmer pockets with a welt on the chest
        yy=((f.z-s.hem-34)%104)-52; k=np.floor((f.z-s.hem-34)/104); q.snap=np.where(f.fr&(f.z<s.zs-150),np.hypot(f.x-26,yy),far); q.lost=np.where(k==2,q.snap,far); q.snap=np.where(k==2,far,q.snap); q.snap=np.minimum(q.snap,np.minimum(*[np.where(f.t,np.minimum(np.hypot(arc(f.ro,f.ra,c)-56,f.z-(s.hem+184)),np.hypot(arc(f.ro,f.ra,c)+56,f.z-(s.hem+184))),far) for c in(47,-47)])); return q
    def relief(s,f,mm):
        q=s.parts(f); h=1.0*noise(mm/62)+0.55*noise(mm/21+5)+0.25*noise(mm/9+2)+0.7*np.clip(ridge(mm/46+7),0,1)**3; h=h+lay(f,q.pock,10.0,7.0)+lay(f,q.pflap,3.0,1.4)+lay(f,q.flap,3.2,1.5)+lay(f,q.yoke,1.6,1.2)+lay(f,q.cuff,1.4)+lay(f,q.pocks,1.6,2.0)+lay(f,q.welt,2.6,1.2)
        side=f.t&(f.z<s.zs-120); return h+2.4*sstep(7.4,5.6,q.snap)-0.7*sstep(3.0,1.5,q.lost)+np.where(side,1.3*np.exp(-((np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra)/3.0)**2),0)+np.where(q.arm,1.7*np.exp(-((f.al-68)/3.4)**2),0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(WAX,0.62); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/1.1)*np.sin(c.mmy*2*np.pi/1.1); c.col*=(0.92+0.14*wv)[...,None]; dark=sstep(0.2,1.8,-c.big*0.9+0.4*c.mid); c.mix(dark*0.55,SHINE,0.50)      # where wax still is it is dark and shines a little
        rid=np.clip(-c.cav[0],0,None); val=np.clip(c.cav[0],0,None); crease=sstep(0.84,0.985,ridge(np.stack([f.x/52.0,f.y/52.0,np.where(q.arm,f.al/21.0,f.z/24.0)],-1).reshape(-1,3))).reshape(f.z.shape)*sstep(-0.2,1.3,c.big+0.5*c.mid)
        up=np.where(f.t,sstep(120,10,s.zs+40-f.z),0); el=np.where(q.arm,np.exp(-(((f.al-s.L1-6)/70)**2+(arc(f.ro,f.ra,-90)/48)**2)),0); cap=np.where(q.arm,sstep(120,30,f.al)*np.clip(np.cos(np.radians(f.ro)),0,1),0); edge=lambda d,w: np.exp(-(np.clip(np.abs(d),0,200)/w)**2)
        rub=np.clip(0.62*up+0.95*el+0.60*cap+0.75*edge(q.pflap,6)+0.75*edge(q.pock,7)+0.55*edge(q.flap,5)+0.8*edge(q.cuff,9)*q.arm+0.70*sstep(0.12,0.75,rid),0,1.2)*(0.58+0.30*c.mid+0.20*c.fine); c.mix(np.clip(rub,0,1)*0.80,BARE*(0.92+0.10*c.fine)[...,None],0.93); c.mix(np.clip(crease*0.34,0,1),BARE*0.85,0.92)
        c.mix(sstep(0.6,-0.6,q.cuff)*0.5,WAX*0.7,0.85); low=f.z-s.hem; tide=low-(38+13*np.sin(np.radians(f.ro)*3+1.1)+10*c.big+5*c.mid); under=sstep(3,-5,tide)*f.t; c.col*=(1-0.24*under)[...,None]; c.rough=c.rough*(1-under)+0.88*under; c.mix(np.exp(-(tide/2.6)**2)*f.t*(0.55+0.25*c.fine),np.float32([0.190,0.170,0.125]),0.95)      # so high the river has stood in it
        l_=sstep(3.6,2.6,q.lost); c.mix(l_,np.float32([0.010,0.010,0.008]),0.95); ring=np.exp(-((q.lost-6.4)/1.0)**2); c.mix(ring*0.7,SHINE*0.8,0.6); fr=np.where(f.t,sstep(7,1,low),sstep(9,1,s.L-s.short(f)-f.al))*sstep(-0.8,0.9,c.fine+0.4*c.mid); c.mix(fr*0.75,BARE*1.5,0.97)
        for l,k in((q.pock+4,f.z+a),(q.pflap+4,f.z+a),(q.pflap+9,f.z+a),(q.flap+4,f.z),(q.flap+10,f.z),(q.yoke+4,f.x+f.y),(q.yoke+9,f.x+f.y),(q.welt+2,f.x),(q.cuff+4,a),(np.where(f.t,low-16,99.0),a),(np.where(q.arm,f.al-76,99.0),a)): c.row(l,k,1.0,pitch=3.2,length=2.3,w=0.40)
        c.seams([q.pock,q.pflap,q.flap,q.yoke,q.cuff,q.welt]); sn=sstep(6.4,5.8,q.snap); c.mix(sn,BRASS*(0.85+0.25*c.fine[...,None]),0.42); c.H+=0.8*sn*np.sqrt(np.clip(1-(q.snap/6.6)**2,0,1)); c.wear(low=np.where(f.t,low+90,np.where(q.arm,s.L-f.al+60,400.0)),mud=0.38)
    def short(s,f): return np.where(f.x>0,34.0,20.0)
    def lip(s,f,c):
        """Corduroy, its ribs rubbed off along the fold and at the points."""
        g=0.5+0.5*np.sin(f.al*0+np.radians(f.ro)*78*2*np.pi/2.9); worn=np.clip(0.85*np.exp(-((f.al-26)/6.0)**2)+0.90*sstep(51,57.5,f.al)+0.22+0.30*c.mid+0.25*c.big,0,1); c.col*=(0.55+0.62*g*(1-0.8*worn))[...,None]; c.H+=0.5*g*(1-worn); c.mix(worn*0.62,np.float32([0.125,0.092,0.062])*(1+0.1*c.fine)[...,None],0.92)
class Jumper(Torso):
    """Thick wool, two by two, knitted by somebody else a long time ago. Only what the jacket lets one see is made: neck and chest, and a hand's breadth at the hem."""
    name="Lena_Jumper"; trim=OAT; tris=26000; thin=1.5; band=dict(high=0.030,off=0.0085,thick=0.0060)
    def __init__(s,b,i): super().__init__(b,i); round_neck(b,0.024,0.07); s.nk=b.neck()[0]; s.S=b.h("upperarm_l"); s.front=b.h("spine_03")[1]-0.01
    def hide(s,p): v=(p[:,1]<s.front)&(np.abs(p[:,0])<0.135)&(p[:,2]>s.zs/1000-0.33); low=p[:,2]<s.hem/1000+0.13; neck=(np.hypot(p[:,0],p[:,1]-s.nk[1])<0.17)&(p[:,2]>s.nk[2]-0.125); return ~(v|low|neck)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; q.rib=np.where(f.t,f.z-(s.hem+62),far); u=np.where(a,arc(f.ro,f.ra),np.radians(f.ro)*168); q.u=u; q.darn=np.where(f.fr,box(f.x+34,f.z-(s.zs-128),17,15,6),far); q.hole=np.minimum(np.where(f.fr,np.hypot((f.x-31)/1.35,f.z-(s.zs-62))-6.5,far),np.where(f.fr,np.hypot((f.x-66),(f.z-(s.hem+34))/1.5)-6.0,far)); return q
    def knit(s,f,q): c_=2*np.pi/6.4; r=np.maximum(sstep(1,-1,q.rib),0); w=np.sin(q.u*c_); v=np.sin((f.z+2.1*np.abs(((q.u/3.2)%2)-1))*2*np.pi/4.4); return np.sign(w)*np.abs(w)**0.7,v,r
    def relief(s,f,mm):
        q=s.parts(f); w,v,r=s.knit(f,q); h=1.0*noise(mm/52)+0.6*noise(mm/19+5)+1.15*w+0.40*v*(w>-0.2)+0.35*r*w; return h-1.9*sstep(2,-2,q.hole)+1.3*np.exp(-(np.abs(q.hole-1.5)/2.2)**2)+0.7*sstep(1,-1,q.darn)
    def paint(s,f,c):
        q=s.parts(f); w,v,r=s.knit(f,q); c.base(OAT,0.97); c.col*=(0.70+0.24*(0.5+0.5*w)+0.10*(0.5+0.5*v)+0.05*c.big+0.04*c.mid)[...,None]; fl=sstep(0.6,2.0,c.pin*0.7+c.fine*0.5); c.mix(fl*0.28,OAT*1.25); fleck=sstep(1.9,2.5,c.pin+0.4*c.fine); c.mix(fleck*0.45,np.float32([0.16,0.115,0.075])); c.H+=0.25*fl
        grime=np.clip(0.30*sstep(0.2,1.6,c.big)+0.55*sstep(70,0,f.z-s.hem)*sstep(-0.6,1.0,c.mid),0,0.7); c.mix(grime*0.5,OAT*np.float32([0.55,0.52,0.48]),0.97); d=sstep(0.8,-0.8,q.darn); wv=np.sign(np.sin(f.x*2*np.pi/3.6)*np.sin(f.z*2*np.pi/3.6)); c.mix(d*0.92,DARN*(0.85+0.22*wv+0.1*c.fine)[...,None],0.95); c.H+=0.45*d*wv
        hl=sstep(0.8,-0.8,q.hole); c.mix(hl,np.float32([0.020,0.018,0.016]),0.95); lo=np.exp(-((q.hole-2.2)/1.6)**2); c.mix(lo*0.35,OAT*1.2); run=np.where(f.fr,sstep(1.6,0.8,np.abs(f.x-31+3*np.sin(f.z/9)))*(f.z<s.zs-68)*(f.z>s.zs-104),0); c.mix(run*0.6,OAT*0.35); c.wear(low=np.full(f.z.shape,420,np.float32),mud=0.1)
    def lip(s,f,c):
        w=np.sin(np.radians(f.ro)*82*2*np.pi/6.4); w=np.sign(w)*np.abs(w)**0.7; c.col=OAT*(0.72+0.24*(0.5+0.5*w)+0.05*c.mid)[...,None]; c.H+=1.0*w; c.mix(0.35*sstep(0.0,1.4,c.mid+0.4*c.big),OAT*np.float32([0.62,0.58,0.52]))
class Work(moss.Cargo):
    """Brown canvas, double at the knee; the left one is grey with clay, for it is the one she kneels on at the ditch."""
    name="Lena_Trousers"; trim=BROWN; tris=24000; reach=0.060
    def parts(s,f):
        q=super().parts(f); far=np.full_like(f.z,99.0); q.bag=far; q.flap=far; q.pleat=far; q.dart=far; a=arc(f.ro,f.ra); q.knee=box(a,f.z-(s.zk+4),66,120,10); return q
    def relief(s,f,mm): q=s.parts(f); return super().relief(f,mm)+lay(f,q.knee,1.6,1.0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(BROWN,0.93); tw=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/1.5); c.col*=(0.86+0.24*tw)[...,None]; rid=np.clip(-c.cav[0],0,None); front=np.clip(np.cos(np.radians(f.ro)),0,1); thigh=np.exp(-((f.z-(s.zk+190))/150)**2)*front**1.5; c.mix(np.clip(0.42*thigh+0.34*sstep(0.05,0.7,rid)+0.16*c.mid+0.18,0,0.75),BROWN*1.75+np.float32([0.020,0.018,0.015]),0.95)
        k=np.exp(-(((f.z-(s.zk-6+10*c.mid))/62)**2+((a-4)/52)**2)**1.3)*(f.reg<1.5); k2=0.35*np.exp(-(((f.z-(s.zk-10))/50)**2+(a/44)**2)**1.3)*(f.reg>1.5); m=np.clip((k+k2)*(0.92+0.34*c.mid+0.10*c.fine),0,0.94); c.mix(m*0.86,CLAY*(0.80+0.05*c.fine+0.10*c.mid)[...,None],0.97); c.H+=0.4*m
        for l,w in((q.knee+4,f.z+a),(q.knee+9,f.z+a),(np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra-5,f.z),(q.slash-5,f.z)): c.row(l,w,1.0,pitch=3.2,length=2.3,w=0.44)
        c.seams([q.knee,q.waist]); c.wear(low=f.z-s.lz+60,mud=0.55)
class Wellies(Boots):
    """Black rubber up to under the knee, matt with age, a rim round the top; the mud of the ditch dry on them up to the ankle."""
    name="Lena_Boots"; trim=RUBBER; tris=15000; thin=1.4
    def parts(s,f): q=super().parts(f); far=np.full_like(f.z,99.0); q.vamp=far; q.foxing=f.z-(30+4*np.sin(f.y/40)); q.toe=np.where(f.z<78,f.y-(s.toe+46)-(f.z-20)*0.35,99.0); q.heel=np.where(f.z<62,(s.y+30)-f.y,99.0); q.back=far; q.cap=far; q.rim=(s.top-17)-f.z; return q
    def relief(s,f,mm):
        q=s.parts(f); g=np.where(f.z<8,-1.6*(np.sin((f.y+f.x*0.2)*2*np.pi/14)>0.55),0); wr=np.exp(-((f.z-108)/34)**2)*np.clip(ridge(np.stack([f.x/70,f.y/70,f.z/19],-1).reshape(-1,3)).reshape(f.z.shape),0,1)**2*4.2; return 0.35*noise(mm/45)+lay(f,q.foxing,1.5,1.0)+lay(f,q.toe,1.2,1.0)+lay(f,q.heel,1.0,1.0)+lay(f,q.rim,1.9,1.0)+wr+g
    def paint(s,f,c):
        q=s.parts(f); c.base(RUBBER,0.46); c.col=RUBBER*(1+0.08*c.mid+0.05*c.fine)[...,None]; bloom=np.clip(0.30+0.25*c.big+0.20*c.mid+0.5*sstep(0.05,0.6,np.clip(-c.cav[0],0,None)),0,0.85); c.mix(bloom*0.55,np.float32([0.052,0.052,0.050]),0.74); sc=sstep(1.4,2.2,c.fine*0.6+c.mid*0.6+0.4*sstep(150,60,f.z)); c.mix(sc*0.35,np.float32([0.085,0.083,0.078]),0.8); c.seams([q.foxing,q.toe,q.heel,q.rim])
        at=np.stack([f.x,f.y,f.z],-1).astype(np.float32); big,mid=cloud(at,58,11),cloud(at,17,12)               # the canvas' own large noise hardly changes over a boot
        line=96+9*big+6*mid; cake=sstep(8,-14,f.z-line+6*c.fine); crk=0.6*sstep(0.74,0.96,ridge(np.stack([f.x/23,f.y/23,f.z/23],-1).reshape(-1,3)).reshape(f.z.shape)); bare=np.clip(sstep(0.0,1.1,0.55*mid+0.40*big+0.25*c.fine-0.35)*sstep(16,58,f.z)+0.9*sstep(0.9,1.7,0.8*mid+0.5*c.fine)*sstep(6,20,f.z),0,1); cake=cake*(1-0.90*bare); sp=sstep(1.5,2.3,c.fine*0.7+c.mid*0.6+0.8*sstep(230,90,f.z))*sstep(300,120,f.z); m=np.clip(cake*(0.92-0.50*crk)*(0.88+0.10*mid)+0.70*sp,0,0.93); c.mix(m,MUD*((0.70+0.20*sstep(12,80,f.z))*(1+0.09*mid+0.08*c.fine+0.07*big))[...,None],0.97); c.mix(0.30*bare*sstep(120,60,f.z),MUD*0.62,0.93); c.H+=1.0*cake*(1-0.8*crk)+0.4*sp; c.wear(low=np.full(f.z.shape,700,np.float32),mud=0.0)
SPEC=dict(waxed=Waxed,jumper=Jumper,tucked=Work,boots=Wellies)
