"""Theo Mercer's own clothes for dress.py: a caving oversuit of coated nylon, twenty years old, once oxblood, patched with duct tape; wellingtons. Lengths in millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, Boots
MUD=np.float32([0.205,0.160,0.112]); DUST=np.float32([0.42,0.40,0.365])
RED=np.float32([0.150,0.0270,0.0210]); DARK=np.float32([0.060,0.0150,0.0130]); BLACK=np.float32([0.0135,0.0135,0.0140]); DUCT=np.float32([0.300,0.300,0.295]); BARE=np.float32([0.260,0.130,0.105])
def duct(c,d,seed,k=1.0):
    """A strip of duct tape: grey, a little shiny, creased across, its edges black with glue and dirt."""
    m=sstep(0.7,-0.7,d)*k; r=np.random.default_rng(seed); cr=np.exp(-(np.abs(np.sin((c.mmx*r.uniform(0.02,0.05)+c.mmy*r.uniform(0.05,0.11))+3*c.big))/0.05)**2)
    c.mix(m,DUCT*(0.86+0.16*c.mid[...,None]-0.22*cr[...,None]),0.40); c.H+=m*(0.35+0.25*cr+0.15*c.mid); c.mix(sstep(3.4,0.4,np.abs(d+0.6))*k*0.75,BLACK*2.2,0.85)
def crumple(mm):
    """Coated cloth does not drape, it creases: sharp folds that meet."""
    a=np.abs(noise(mm/118.0+3)); b=np.abs(noise(mm/63.0+11)); return 3.4*np.exp(-(a/0.10)**2)+1.7*np.exp(-(b/0.09)**2)
def clay(c,f,m,k=1.0):
    """Cave mud: wiped on in smears, dried pale and cracked off again where the cloth moves; it stays in the creases."""
    g=np.clip(sstep(0.10,0.75,0.62*c.big+0.55*c.mid+0.25*c.fine+m)*k,0,1); c.mix(g*0.86,MUD*(0.82+0.30*c.mid[...,None]+0.16*c.fine[...,None]),0.95); c.H+=0.5*g*(0.7+0.3*c.fine)
    thin=np.clip(sstep(-0.35,0.55,0.62*c.big+0.55*c.mid+m)*k,0,1); c.mix(thin*0.30,MUD,0.93)
class Suit:
    kind="top"; name="Theo_Suit"; trim=DARK; pocket_on_collar=False
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000; s.b=b
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def parts(s,f):
        q=P(); a=f.reg>0.5; far=99.0; q.arm=a
        q.flap=np.where(f.fr,np.abs(f.x-8)-34,far); q.edge=np.where(f.fr,f.x+26,far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far)
        q.elbow=np.where(a,box(arc(f.ro,f.ra,-90),f.al-(s.L1+6),58,112,18),far); q.cuff=np.where(a,(s.L-44)-f.al,far); q.should=np.where(a,far,np.where(f.z>s.zs-64,-(f.z-(s.zs-64)),far))
        q.pock=np.where(f.fr,box(f.x+92,f.z-(s.zs-168),46,58,6),far); q.pflap=np.where(f.fr,box(f.x+92,f.z-(s.zs-116),50,17,5),far)
        q.t1=np.where(f.reg==1,box(arc(f.ro,f.ra,-60),f.al-(s.L1-30),38,25,3),far); q.t2=np.where(f.reg==1,box(arc(f.ro,f.ra,-72),f.al-(s.L1-2),42,24,3),far); q.t3=np.where(f.fr,box((f.x-96)*0.97+(f.z-(s.zs-210))*0.24,(f.z-(s.zs-210))*0.97-(f.x-96)*0.24,52,24,3),far); q.t4=np.where(f.bk,box((f.x+70)*0.92-(f.z-(s.zs-250))*0.39,(f.z-(s.zs-250))*0.92+(f.x+70)*0.39,60,24,3),far)
        return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.75*noise(mm/42)+0.35*noise(mm/14+5)+crumple(mm); h=h+lay(f,q.flap,2.0,1.0)+lay(f,q.elbow,1.4)+lay(f,q.cuff,2.2)+lay(f,q.should,1.2)+lay(f,q.pock,1.6)+lay(f,q.pflap,1.8)
        return h+1.2*np.exp(-(q.side/2.8)**2)+np.where(q.arm,1.4*np.exp(-((f.al-66)/3.0)**2),0)
    def paint(s,f,c):
        q=s.parts(f); c.base(RED,0.66); a=arc(f.ro,f.ra); c.mix(np.clip(0.55+0.7*c.big,0,1)*0.35,RED*np.float32([1.35,1.6,1.7]),0.72)
        thick=np.maximum.reduce([sstep(0.6,-0.6,q.elbow),sstep(0.6,-0.6,q.should),sstep(0.6,-0.6,q.cuff)]); c.mix(thick*0.85,DARK*(0.9+0.25*c.cord),0.70)
        for l,k in((q.flap+5,f.z),(q.flap+9,f.z),(q.elbow+4,f.al+a),(q.elbow+9,f.al+a),(q.cuff+5,a),(q.should+5,f.x+f.y),(q.pock+3,f.z+f.x),(q.pflap+3,f.z+f.x),(q.side-5,f.z),(np.where(q.arm,f.al-74,99.0),a),(np.where(f.t,f.z-s.hem-16,99.0),a)): c.row(l,k,1.0,pitch=3.4,length=2.5,w=0.46)
        c.seams([q.flap,q.elbow,q.cuff,q.should,q.pock-2,q.pflap-2])
        # the coating has gone where it rubs: elbows, the front, the pocket
        rub=np.clip(sstep(0.9,2.3,c.fine*0.35+c.mid*0.8+1.0*sstep(20,-30,q.elbow)+0.35*sstep(60,0,q.pock)),0,1); c.mix(rub*0.42,BARE,0.88)
        c.stamp(["GRAYBRIDGE","CAVING CLUB"],[30,24],-f.x,f.z-(s.zs-120),f.bk,(212,76),fg=(206,196,168)); c.stamp(["T. MERCER"],[8.6],f.x+92,f.z-(s.zs-116),f.fr,(62,15),bg=(188,182,164),fg=(26,26,30))
        clay(c,f,np.where(q.arm,0.55*sstep(s.L1-40,s.L1+120,f.al)+0.35*sstep(30,-20,q.elbow),0.15+0.45*sstep(s.zs-250,s.hem,f.z)-0.25*(f.z>s.zs-140))-0.35)
        for i,d in enumerate((q.t1,q.t2,q.t3,q.t4)): duct(c,d,11+i)
        clay(c,f,np.full(c.shape,-0.95,np.float32),0.8)
        c.wear(low=np.where(f.t,f.z-s.hem+30,np.where(q.arm,s.L-f.al+10,400.0)),mud=0.95)
class Legs:
    kind="legs"; name="Theo_Legs"; trim=DARK
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f):
        q=P(); q.knee=box(arc(f.ro,f.ra,0),f.z-(s.zk+4),82,150,22); q.seat=np.where(np.abs(f.ro)>90,box(arc((f.ro+360)%360,f.ra,180),f.z-(s.zc+30),98,130,40),99.0); q.cuff=f.z-(s.lz+30); q.shin=box(arc(f.ro,f.ra,0),f.z-(s.lz+90),54,84,12)
        L=f.reg<1.5; q.t1=np.where(L,box(arc(f.ro,f.ra,6),f.z-(s.zk+34),72,24,3),99.0); q.t2=np.where(L,box(arc(f.ro,f.ra,-4),f.z-(s.zk-2),70,24,3),99.0); q.t3=np.where(L,box(arc(f.ro,f.ra,8),f.z-(s.zk-40),64,24,3),99.0); q.t4=np.where(~L,box(arc(f.ro,f.ra,30)*0.9+(f.z-(s.zk+190))*0.43,(f.z-(s.zk+190))*0.9-arc(f.ro,f.ra,30)*0.43,54,24,3),99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; return 0.8*noise(mm/44)+0.4*noise(mm/15+5)+crumple(mm)+lay(f,q.knee,1.8,1.2)+lay(f,q.seat,1.4)+lay(f,q.shin,1.2)+lay(f,q.cuff,1.6)+1.4*np.exp(-(se/3.0)**2)
    def paint(s,f,c):
        q=s.parts(f); c.base(RED*0.94,0.68); c.mix(np.clip(0.55+0.7*c.big,0,1)*0.30,RED*np.float32([1.35,1.6,1.7]),0.74); thick=np.maximum.reduce([sstep(0.6,-0.6,q.knee),sstep(0.6,-0.6,q.seat),sstep(0.6,-0.6,q.shin)]); c.mix(thick*0.85,DARK*(0.9+0.25*c.cord),0.72); a=arc(f.ro,f.ra); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra
        for l,k in((q.knee+4,f.z+a),(q.knee+9,f.z+a),(q.seat+4,f.z+a),(q.shin+4,f.z+a),(q.cuff+4,a),(se-5,f.z),(se-10,f.z)): c.row(l,k,1.0,pitch=3.4,length=2.5,w=0.46)
        c.seams([q.knee,q.seat,q.shin,q.cuff]); rub=np.clip(sstep(0.9,2.3,c.fine*0.35+c.mid*0.8+1.1*sstep(20,-40,q.knee)+0.6*sstep(20,-40,q.seat)),0,1); c.mix(rub*0.42,BARE*0.9,0.9)
        clay(c,f,0.75*sstep(s.zk+260,s.lz,f.z)+0.35*sstep(30,-30,q.knee)-0.30)
        for i,d in enumerate((q.t1,q.t2,q.t3,q.t4)): duct(c,d,31+i)
        clay(c,f,np.full(c.shape,-0.85,np.float32),0.8)
        c.wear(low=f.z-s.lz+10,mud=1.0)
class Wellies(Boots):
    name="Theo_Boots"; trim=np.float32([0.020,0.022,0.021])
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0190,0.0215,0.0195]),0.58); a=arc(f.ro,f.ra); sole=sstep(0.6,-0.6,q.sole); c.mix(sole,np.float32([0.085,0.070,0.046]),0.82); c.mix(sstep(0.6,-0.6,np.abs(s.top-26-f.z)-7)*0.9,np.float32([0.120,0.024,0.018]),0.55)
        c.seams([q.cap,q.heel,q.sole]); sc=sstep(0.9,2.0,c.fine*0.6+c.mid*0.5)*np.clip(sstep(170,30,f.z),0,1); c.mix(sc*0.5,np.float32([0.085,0.080,0.070]),0.85); c.wear(low=f.z+110,mud=0.85)
SPEC=dict(jacket=Suit,workpants=Legs,boots=Wellies)
