"""Watch Manager Ruiz off duty, for dress.py: she is suspended and wears what lay on the chair. A navy sweatshirt of the fire service that has been washed too often, its sleeves pushed
up over the elbows, pilled, a paler patch where the badge was; ten-year-old jeans with a leather belt; work boots with last week's mud dry on them. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge
from bus import Torso, Jeans, stitch, legs
from priya import Hikers
from shell import round_neck
NAVY=np.float32([0.0330,0.0410,0.0650]); PALE=np.float32([0.0720,0.0820,0.1080]); PRINT=np.float32([0.300,0.300,0.285])
WASHED=np.float32([0.0400,0.0610,0.1030]); WORN=np.float32([0.205,0.255,0.330]); OCHRE=np.float32([0.225,0.112,0.032]); BELT=np.float32([0.0480,0.0225,0.0105]); BRASS=np.float32([0.300,0.235,0.120])
HIDE=np.float32([0.0800,0.0430,0.0215]); GUM=np.float32([0.0260,0.0215,0.0180]); CLAY=np.float32([0.265,0.205,0.140])
class Sweat(Torso):
    """Heavy cotton fleece, thin by now: set-in sleeves, ribs at hem, cuffs and neck, the small triangle under the collar."""
    name="Ruiz_Sweat"; trim=NAVY; tris=42000; thin=0.75; band=dict(high=0.021,off=0.0034)
    def __init__(s,b,i): super().__init__(b,i); s.end=s.L1+44; round_neck(b)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; q.cuff=np.where(a,(s.end-52)-f.al,far); q.rib=np.where(f.t,f.z-(s.hem+54),far); q.arms=np.where(a,np.abs(f.al-60),far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far)
        top=s.zs+28; h=top-f.z; q.vee=np.where(f.fr&(h>-60)&(h<70),np.maximum(np.abs(f.x)-0.62*(46-h),-h-60),far); q.badge=np.where(f.fr,np.maximum(box(f.x+78,f.z-(s.zs-92),34,40,12),(np.abs(f.x+78)*0.75-(f.z-(s.zs-135)))),far); return q
    def wales(s,f,q): return np.sin(np.where(q.arm,arc(f.ro,f.ra)*1.25,np.radians(f.ro)*158)*2*np.pi/4.2)
    def relief(s,f,mm):
        q=s.parts(f); r=np.maximum(sstep(1,-1,q.cuff),sstep(1,-1,q.rib)); return 0.8*noise(mm/48)+0.45*noise(mm/17+5)+0.25*noise(mm/7+9)+r*0.60*s.wales(f,q)+1.3*np.exp(-(q.arms/2.8)**2)+0.9*np.exp(-(q.side/2.6)**2)+lay(f,q.vee,0.9,1.0)-0.9*np.exp(-(q.cuff/3.0)**2)-0.9*np.exp(-(q.rib/3.0)**2)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(NAVY,0.95); u=np.where(q.arm,a,np.radians(f.ro)*158); ply=0.5+0.5*np.sin(u*2*np.pi/1.5); c.col*=(0.88+0.20*ply)[...,None]
        ridge_=np.clip(-c.cav[0],0,None); fade=np.clip(0.30+0.30*c.big*0.5+0.22*c.mid+0.55*sstep(0.10,0.85,ridge_),0,1)*0.62; up=np.where(f.t,sstep(180,20,s.zs+30-f.z),sstep(200,60,f.al)*np.clip(np.cos(np.radians(f.ro)),0,1)); c.mix(np.clip(fade+0.18*up,0,0.85),PALE,0.96)      # the colour went with the washing, first from the edges
        pill=sstep(1.45,2.1,c.pin*0.72+c.fine*0.42)*np.where(q.arm,0.9,0.30+0.70*sstep(60,20,np.abs(np.abs(f.ro)-90)))*sstep(-0.9,0.8,c.mid+0.4*c.big); c.mix(pill*0.34,PALE*1.5+0.012); c.H+=0.34*pill; lint=sstep(2.6,3.1,c.pin); c.mix(lint*0.20,np.float32([0.18,0.18,0.18]))      # it pills where the arms rub
        r=np.maximum(sstep(0.6,-0.6,q.cuff),sstep(0.6,-0.6,q.rib)); c.mix(r*(0.26+0.26*s.wales(f,q)),NAVY*0.55); fray=np.maximum(sstep(9,2,s.end-f.al)*q.arm,sstep(9,2,f.z-s.hem)*f.t)*sstep(-0.2,1.2,c.fine+0.5*c.mid); c.mix(fray*0.55,PALE*1.9+0.03,0.97)
        v=sstep(0.6,-0.6,q.vee); c.mix(v*(0.25+0.25*np.sin(f.x*2*np.pi/3.6)),NAVY*0.6)
        on=np.where(f.fr,1.0,0.0); before=c.col.copy(); c.stamp(["LOW BANK","FIRE & RESCUE"],[15.5,9.2],f.x-80,f.z-(s.zs-104),f.fr,(86,34),fg=(196,196,190)); gone=np.clip(sstep(-0.5,0.9,c.fine*0.75+c.mid*0.55)*0.85+0.18,0,0.94)[...,None]; near=(on*sstep(2,-2,box(f.x-80,f.z-(s.zs-104),46,20,3)))[...,None]; c.col=c.col*(1-near*gone)+before*near*gone      # the print has gone from the crests of the cloth
        b_=sstep(0.8,-0.8,q.badge); c.mix(b_*(0.40+0.08*c.mid),PALE*1.55,0.94); hole=np.where(np.abs(q.badge+2.2)<0.8,(((f.z+0.9*f.x)/3.4)%1)<0.34,0)*1.0; c.mix(hole*0.75,NAVY*0.30); c.H-=0.35*hole; thr=sstep(0.7,0.3,np.abs(q.badge+2.6))*(np.abs(((f.z+1.7*f.x)/41.0)%1-0.5)<0.10); c.mix(thr*0.8,np.float32([0.30,0.30,0.28]))      # and a last bit of the thread
        for l,k in((q.cuff-2.5,a),(q.rib-2.5,u),(q.arms-4,a),(q.side-4,f.z),(q.vee+3,f.z+f.x)): c.row(l,k,1.0-r,pitch=3.0,length=2.3,w=0.42)
        c.seams([q.cuff,q.rib,q.arms,q.vee]); c.wear(low=np.where(q.arm,420.0,430.0),mud=0.12)
    def lip(s,f,c):
        """The ribs of the collar; the stitching of a coat's collar is not wanted: dress.py lays its rows over them all the same."""
        w=0.5+0.5*np.sin(np.radians(f.ro)*75*2*np.pi/3.4); c.col*=(0.70+0.42*w)[...,None]; c.H+=0.55*w; c.mix(0.30*sstep(0.0,1.6,c.mid+0.5*c.big),PALE,0.96)
class Own(Jeans):
    """Straight, washed pale on the thighs, white where the hem has walked on the ground; the belt goes through its loops under the hem of the sweatshirt."""
    name="Ruiz_Jeans"; trim=WASHED; tris=26000; reach=0.045
    def __init__(s,b,i): super().__init__(b,i); s.zb=b.h("spine_01")[2]*1000+3.0      # the belt's middle
    def parts(s,f):
        q=super().parts(f); a=arc(f.ro,f.ra); q.belt=np.abs(f.z-s.zb)-17.5; g=np.where(f.x>0,1,-1)*np.radians(f.ro)*165; q.loop=np.where(np.abs(f.z-s.zb)<29,np.minimum(np.minimum(np.abs(np.abs(g)-88),np.abs(np.abs(g)-228)),np.abs(np.abs(g)-505))-5.5,99.0); fr=np.abs(f.ro)<90; q.buck=np.where(fr,box(f.x+4,f.z-s.zb,25,22,6),99.0); q.eye=np.where(fr,box(f.x+4,f.z-s.zb,18,15,4),99.0); q.fly=np.where(fr&(f.x>0),np.abs(f.x-38+np.clip((s.zb-120-f.z)*0.9,0,60))-0.6,99.0); q.fly=np.where((f.z<s.zb-20)&(f.z>s.zb-165),q.fly,99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); return super().relief(f,mm)+3.4*sstep(1.2,-1.2,q.belt)+2.2*sstep(1.0,-1.0,q.loop)+2.6*sstep(1.2,-1.2,q.buck)-1.8*sstep(1.0,-1.0,q.eye)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(WASHED,0.93); tw=0.5+0.5*np.sin((c.mmx+0.62*c.mmy)*2*np.pi/1.15); c.mix(sstep(0.55,0.95,tw)*0.36,np.float32([0.150,0.172,0.205])); c.col*=(0.86+0.22*tw+0.06*c.pin)[...,None]; slub=sstep(1.0,2.4,c.pin*0.5+c.fine*0.7); c.mix(slub*0.24,WASHED*2.2+0.02)
        front=np.clip(np.cos(np.radians(f.ro)),0,1); thigh=np.exp(-((f.z-(s.zk+200))/165)**2)*front**1.6; knee=np.exp(-((f.z-(s.zk+4))/78)**2)*front**2; seat=np.exp(-((f.z-(s.zc+20))/95)**2)*np.clip(-np.cos(np.radians(f.ro)),0,1)**2; rid=sstep(0.02,0.7,np.clip(-c.cav[0],0,None)+0.08*c.fine)
        c.mix(np.clip((0.58*thigh+0.66*knee+0.44*seat)*(0.78+0.22*c.mid)+0.34*rid,0,0.88),WORN,0.94); wh=sstep(0.55,0.95,ridge(np.stack([(f.z-0.35*np.abs(a))/26,a/150,f.reg*7],-1).reshape(-1,3)).reshape(f.z.shape))*np.exp(-((f.z-(s.zc+10))/60)**2)*front; c.mix(np.clip(wh*0.13,0,1),WORN*1.05)
        thin=np.exp(-(((f.z-(s.zk+22))/26)**2+((a-6)/34)**2)**1.4)*(f.reg<1.5); weft=0.5+0.5*np.sign(np.sin(f.z*2*np.pi/1.7)); c.mix(thin*(0.18+0.42*weft)*(0.8+0.2*c.fine),np.float32([0.30,0.32,0.35]),0.95)      # one knee is nearly through
        e=sstep(1.0,-0.4,np.abs(q.hem+15)); c.mix(np.clip(e+0.6*sstep(9,0,f.z-s.lz)*sstep(-0.4,0.9,c.fine),0,0.9),np.float32([0.30,0.31,0.33]))
        for d,k in((q.hem-1.2,a),(q.bag+3,f.z+a),(q.bag+8.5,f.z+a),(q.se-3.5,f.z),(q.se-9,f.z),(q.slash-5,f.z+a),(q.slash-10,f.z+a),(q.fly,f.z),(q.fly-6,f.z)): stitch(c,d,k,1.0,OCHRE)
        c.seams([q.bag,q.hem,q.slash]); c.wear(low=f.z-s.lz+40,mud=0.62); lp=sstep(0.5,-0.5,q.loop); b_=sstep(0.6,-0.6,q.belt); g=c.big*0.5+c.mid*0.35
        c.mix(b_,BELT*(1+0.24*c.fine+0.30*g)[...,None],0.52); rub=b_*sstep(-7,-1,q.belt)*(0.35+0.3*c.mid); c.mix(np.clip(rub,0,1)*0.6,BELT*2.6+0.01,0.66); crack=b_*sstep(0.80,0.98,ridge(np.stack([a/5,f.z/26,f.reg],-1).reshape(-1,3)).reshape(f.z.shape)); c.mix(crack*0.5,BELT*0.35,0.85); c.H-=0.25*crack
        c.row(np.where(q.belt<0,q.belt+4.0,99.0),a,b_,pitch=3.6,length=2.6,w=0.40); c.mix(lp,WASHED*1.25*(0.85+0.3*tw)[...,None],0.93); m=sstep(0.6,-0.6,q.buck)*(1-sstep(0.6,-0.6,q.eye)); pin=np.where(q.eye<0,sstep(2.2,1.7,np.abs(f.z-s.zb)),0); c.mix(np.maximum(m,pin),BRASS*(0.75+0.18*c.mid+0.12*c.fine)[...,None],0.36); c.H+=0.8*pin
class Workboots(Hikers):
    """Brown leather, never polished: a scuffed toe, a thick sole, and the mud of last week dry and pale on them."""
    name="Ruiz_Boots"; trim=HIDE
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(HIDE,0.78); c.col=HIDE*(1+0.16*c.mid+0.10*c.fine+0.14*c.big)[...,None]; sole=sstep(0.6,-0.6,q.sole-10); pad=sstep(0.6,-0.6,q.pad); c.mix(pad,HIDE*0.62,0.80); c.mix(sole,GUM,0.84); c.mix(sstep(1.4,0.6,np.abs(q.sole-10)),GUM*2.2,0.80)
        x,t=s.tongue(f); t=t&(f.z<s.top-20); gap=sstep(16,14.5,np.abs(x))*t; c.mix(gap,HIDE*0.48,0.85); lace=sstep(0.6,-0.4,np.abs(((f.y+f.z*0.35+0.30*np.abs(x))%12.5)-6.2)-1.9)*sstep(20,18.5,np.abs(x))*t; c.mix(lace,np.float32([0.105,0.082,0.052])*(1+0.2*c.fine)[...,None],0.92); c.H+=1.1*lace
        hook=np.where(t,np.hypot(np.abs(x)-22.5,((f.y+f.z*0.35)%12.5)-6.2),99.0); h_=sstep(2.9,2.4,hook); c.mix(h_,BRASS*0.55,0.45); c.H+=0.9*h_
        crease=np.exp(-((f.y-(s.toe+98))/20)**2)*(f.z>38)*(f.z<105)*sstep(0.55,0.95,ridge(np.stack([f.y/8,f.x/70,f.z/60],-1).reshape(-1,3)).reshape(f.z.shape)); c.mix(crease*0.55,HIDE*0.40,0.85); scuff=sstep(0.3,1.6,c.fine*0.6+c.mid*0.7)*sstep(s.toe+80,s.toe+20,f.y)*(1-sole); c.mix(scuff*0.65,HIDE*2.4+0.02,0.90)
        for l,k in((q.heel-4,f.z+f.x),(q.heel-8,f.z+f.x),(q.back-4,f.z),(np.where(t,np.abs(x)-28,99.0),f.y),(np.where(t,np.abs(x)-32,99.0),f.y),(q.pad-3,a)): c.row(l,k,1.0-sole,pitch=3.0,length=2.2,w=0.42)
        c.seams([q.heel,q.pad,q.sole-10]); line=25+11*c.big+9*c.mid; cake=sstep(6,-10,f.z-line+5*c.fine); crk=sstep(0.72,0.95,ridge(np.stack([f.x/11,f.y/11,f.z/11],-1).reshape(-1,3)).reshape(f.z.shape)); sp=sstep(1.6,2.4,c.fine*0.7+c.mid*0.7+0.7*sstep(110,30,f.z))*sstep(140,50,f.z)
        m=np.clip(cake*(0.88-0.45*crk)+0.65*sp,0,0.92); c.mix(m,CLAY*(0.82+0.14*c.mid+0.10*c.fine)[...,None],0.97); c.H+=0.9*cake*(1-0.8*crk)+0.35*sp; c.wear(low=np.full(f.z.shape,700,np.float32),mud=0.0)
SPEC=dict(sweat=Sweat,ownjeans=Own,ankle=Workboots)
