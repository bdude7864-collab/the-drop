"""Theo Mercer underground, for dress.py: a caver's oversuit of coated nylon, cut in one piece, twenty years old. Its oxblood has gone the colour of brick, on elbows, knees and seat the coating is
rubbed through to the pale weave, along the creases it is broken; what tore has been closed with grey tape. For five weeks it has hung in a hospital's cupboard, so the mud on it is old and thin.
The upper half ends under the belt of the harness, where the lower one begins (shell.py suittop, workpants). Millimetres."""
import numpy as np
import theo
from dress import P, box, lay, arc, noise, sstep, cloud
from theo import duct, crumple, clay, MUD, DUCT
OX=np.float32([0.1180,0.0275,0.0205]); PALE=np.float32([0.2650,0.1640,0.1270]); OLD=np.float32([0.0560,0.0185,0.0155]); GREY=np.float32([0.240,0.225,0.205])
def crushed(mm):
    """Coated cloth that has been rolled up wet for years: flat facets between sharp folds, some up, some down."""
    n=lambda s_,o: np.abs(noise(mm/s_+o)); return 2.3*n(92.0,3)-2.1*n(71.0,11)+1.0*n(36.0,5)-0.8*n(29.0,2)
def aged(c,hot):
    """Light, washing, rubbing: hot is where it rubs, 0 to 1."""
    fade=np.clip(0.48+0.20*c.big+0.10*c.mid,0,1); c.mix(fade*0.50,OX*np.float32([1.40,1.75,1.80]),0.82); wv=0.5+0.5*np.sign(np.sin(c.mmx*2*np.pi/1.3)*np.sin(c.mmy*2*np.pi/1.3)); rid=np.clip(-c.cav[0],0,None)
    k=np.clip(hot*(0.80+0.16*c.mid+0.10*c.fine),0,1); c.mix(k*0.80,PALE*(0.90+0.14*wv+0.05*c.fine)[...,None],0.92); c.mix(np.clip(sstep(0.16,0.95,rid)*(0.45+0.30*c.mid),0,1)*0.42,PALE*0.95,0.90)
    c.mix(np.clip(0.24+0.14*c.big+0.12*c.mid,0,0.6)*0.40,GREY*0.72,0.90)                                             # the haze of dried water
class Top(theo.Suit):
    name="Theo_CaveTop"; trim=OLD
    def parts(s,f):
        q=super().parts(f); far=99.0; q.t5=np.where(f.reg==2,box(arc(f.ro,f.ra,10)*0.96+(f.al-150)*0.28,(f.al-150)*0.96-arc(f.ro,f.ra,10)*0.28,46,24,3),far); q.t6=np.where(f.fr,box((f.x+30)*0.99-(f.z-(s.hem+96))*0.12,(f.z-(s.hem+96))*0.99+(f.x+30)*0.12,40,24,3),far); return q
    def relief(s,f,mm): return super().relief(f,mm)-crumple(mm)+crushed(mm)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(OX,0.74); thick=np.maximum.reduce([sstep(0.6,-0.6,q.elbow),sstep(0.6,-0.6,q.should),sstep(0.6,-0.6,q.cuff)]); c.mix(thick*0.70,OLD*(0.95+0.25*c.cord),0.76)
        edge=lambda d,w: np.exp(-(np.clip(np.abs(d),0,200)/w)**2); el=np.where(q.arm,np.exp(-(((f.al-s.L1-8)/78)**2+(arc(f.ro,f.ra,-90)/56)**2)),0); fore=np.where(q.arm,0.45*sstep(s.L1+30,s.L-60,f.al)*np.clip(-np.sin(np.radians(f.ro)),0,1),0); cap=np.where(q.arm,sstep(130,20,f.al),np.where(f.t,sstep(110,10,s.zs+30-f.z),0))*0.42
        aged(c,np.clip(1.05*el+fore+cap+0.55*edge(q.pflap,5)+0.40*edge(q.flap,5)+0.65*edge(q.cuff,8)*q.arm+np.where(f.t&~f.fr,0.35*np.exp(-((f.z-(s.zs-150))/90)**2),0),0,1))
        for l,k in((q.flap+5,f.z),(q.flap+9,f.z),(q.elbow+4,f.al+a),(q.elbow+9,f.al+a),(q.cuff+5,a),(q.should+5,f.x+f.y),(q.pock+3,f.z+f.x),(q.pflap+3,f.z+f.x),(q.side-5,f.z),(np.where(q.arm,f.al-74,99.0),a)): c.row(l,k,1.0,pitch=3.4,length=2.5,w=0.46)
        c.seams([q.flap,q.elbow,q.cuff,q.should,q.pock-2,q.pflap-2]); c.stamp(["GRAYBRIDGE","CAVING CLUB"],[30,24],-f.x,f.z-(s.zs-120),f.bk,(212,76),fg=(186,170,146)); c.stamp(["T. MERCER"],[8.6],f.x+92,f.z-(s.zs-116),f.fr,(62,15),bg=(176,170,152),fg=(40,38,38))
        clay(c,f,np.where(q.arm,0.42*sstep(s.L1-10,s.L1+150,f.al)+0.20*sstep(30,-20,q.elbow),0.0)-0.62,0.9)
        for i,d in enumerate((q.t1,q.t2,q.t3,q.t4,q.t5,q.t6)): duct(c,d,51+i)
        clay(c,f,np.full(c.shape,-1.05,np.float32),0.7); c.wear(low=np.where(f.t,430.0,np.where(q.arm,s.L-f.al+40,430.0)),mud=0.45)
class Bottom(theo.Legs):
    name="Theo_CaveLegs"; trim=OLD
    def parts(s,f):
        q=super().parts(f); back=arc((f.ro+360)%360,f.ra,180); q.t5=np.where((np.abs(f.ro)>90)&(f.reg>1.5),box((back+6)*0.97+(f.z-(s.zc+46))*0.24,(f.z-(s.zc+46))*0.97-(back+6)*0.24,58,24,3),99.0); q.t6=np.where(f.reg>1.5,box(arc(f.ro,f.ra,-20),f.z-(s.zk-150),44,24,3),99.0); return q
    def relief(s,f,mm): return super().relief(f,mm)-crumple(mm)+crushed(mm)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; c.base(OX*0.97,0.75); thick=np.maximum.reduce([sstep(0.6,-0.6,q.knee),sstep(0.6,-0.6,q.seat),sstep(0.6,-0.6,q.shin)]); c.mix(thick*0.70,OLD*(0.95+0.25*c.cord),0.78)
        back=np.abs(f.ro)>90; b_=arc((f.ro+360)%360,f.ra,180); knee=np.exp(-(((f.z-(s.zk-4))/92)**2+(a/64)**2)**1.2); seat=np.where(back,np.exp(-(((f.z-(s.zc+34))/88)**2+(b_/84)**2)**1.2),0); shin=0.5*np.exp(-((a/34)**2))*sstep(s.zk-60,s.zk-150,f.z)*sstep(s.lz,s.lz+60,f.z); inner=0.35*np.exp(-((np.abs(f.ro)-90)/30)**2)*sstep(s.zk+60,s.zk-60,f.z)
        aged(c,np.clip(1.08*knee+1.0*seat+shin+inner+0.55*np.exp(-(q.cuff/7.0)**2),0,1))
        for l,k in((q.knee+4,f.z+a),(q.knee+9,f.z+a),(q.seat+4,f.z+a),(q.shin+4,f.z+a),(q.cuff+4,a),(se-5,f.z),(se-10,f.z)): c.row(l,k,1.0,pitch=3.4,length=2.5,w=0.46)
        c.seams([q.knee,q.seat,q.shin,q.cuff]); clay(c,f,0.95*sstep(s.zk-40,s.lz-10,f.z)+0.16*sstep(30,-30,q.knee)-0.60,0.95)
        for i,d in enumerate((q.t1,q.t2,q.t3,q.t4,q.t5,q.t6)): duct(c,d,71+i)
        clay(c,f,np.full(c.shape,-1.0,np.float32),0.7); c.wear(low=f.z-s.lz+40,mud=0.70)
class Wellies(theo.Wellies):
    """Black rubber, scuffed, the mud of other caves in the corners."""
    name="Theo_CaveBoots"
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0135,0.0140,0.0142]),0.54); at=np.stack([f.x,f.y,f.z],-1).astype(np.float32); big,mid=cloud(at,58,21),cloud(at,17,22); bloom=np.clip(0.30+0.14*big+0.10*mid,0,0.8); c.mix(bloom*0.55,np.float32([0.050,0.050,0.048]),0.74); sole=sstep(0.6,-0.6,q.sole); c.mix(sole*0.8,np.float32([0.030,0.028,0.025]),0.84); c.mix(sstep(0.6,-0.6,np.abs(s.top-26-f.z)-7)*0.9,np.float32([0.095,0.024,0.019]),0.60)
        c.seams([q.cap,q.heel,q.sole]); sc=sstep(1.0,2.1,c.fine*0.6+0.4*mid)*np.clip(sstep(170,30,f.z),0,1); c.mix(sc*0.45,np.float32([0.085,0.080,0.072]),0.85); film=np.clip(0.30+0.10*mid+0.12*big+0.10*c.fine,0,0.7)*sstep(150,40,f.z); c.mix(film*0.75,MUD*0.62,0.92); m=np.clip(sstep(-0.3,2.0,0.45*mid+0.35*big+0.45*c.fine+1.9*sstep(62,2,f.z)-0.55),0,1); c.mix(m*0.72,MUD*(0.80+0.06*mid+0.08*c.fine)[...,None],0.96); c.H+=0.5*m; c.wear(low=f.z+160,mud=0.45)
SPEC=dict(jacket=Top,suittop=Top,workpants=Bottom,boots=Wellies)
