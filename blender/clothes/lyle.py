"""Peter Lyle from the council, for dress.py: a thin nylon anorak out of a sale, faded on the shoulders, trousers that have stood in wet grass since six, shoes that let the
water in. He has had the lanyard round his neck for eleven years. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge
from bus import Torso, Slacks, Shoes, dust
NYLON=np.float32([0.0330,0.0800,0.0860]); LINING=np.float32([0.0700,0.0720,0.0760]); DULL=np.float32([0.0560,0.0545,0.0520]); LEATHER=np.float32([0.0250,0.0180,0.0130]); MUD=np.float32([0.150,0.128,0.098])
class Anorak(Torso):
    name="Lyle_Anorak"; trim=NYLON; tris=38000; thin=0.5
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; w=arc(f.ro,f.ra); q.flap=np.where(f.fr,np.abs(f.x-4)-26,far); q.edge=np.where(f.fr,f.x-30,far); q.cuff=np.where(a,(s.L-44)-f.al,far); q.hem=np.where(f.t,f.z-s.hem-28,far); q.yoke=np.where(f.t,(s.zs-96)-f.z,far); q.arms=np.where(a,np.abs(f.al-66),far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far)
        q.pock=np.where(f.fr&(np.abs(f.z-(s.hem+150))<78),np.abs((np.abs(w)-112)*0.95-(f.z-(s.hem+150))*0.30)-9.0,far); q.stud=np.minimum(*[np.where(f.fr,np.hypot(f.x-16,((f.z-s.hem-60)%118)-59),far)]*2); return q
    def relief(s,f,mm):
        q=s.parts(f); a=arc(f.ro,f.ra); gat=np.maximum(sstep(1,-1,q.cuff),0.7*sstep(1,-1,q.hem)); pull=np.exp(-(np.clip(np.minimum(np.where(q.arm,q.cuff,99.0),np.where(f.t,q.hem,99.0)),0,None)/34.0)); u=np.where(q.arm,a,np.radians(f.ro)*170); puck=np.sin(u*2*np.pi/13.0+2.2*noise(mm/40))*0.9*pull
        h=0.9*noise(mm/70)+0.35*noise(mm/24+5)+0.45*np.clip(ridge(mm/60+9),0,1)**4+0.16*np.clip(ridge(mm/14+3),0,1)**4+puck+gat*(0.8*np.sin(u*2*np.pi/6.5)-0.4); return h+lay(f,q.flap,2.2,1.0)+lay(f,q.yoke*-1.0,1.0,0.8)+lay(f,q.pock,1.2,0.8)+1.2*np.exp(-(q.arms/2.6)**2)+0.8*np.exp(-(q.side/2.4)**2)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(NYLON,0.74); rip=np.maximum(sstep(0.35,0.1,np.abs((c.mmx%5.2)-2.6)),sstep(0.35,0.1,np.abs((c.mmy%5.2)-2.6))); c.col*=(0.94+0.10*rip)[...,None]; up=np.where(f.t,sstep(190,20,s.zs+30-f.z),sstep(210,60,f.al)*np.clip(np.cos(np.radians(f.ro)),0,1)); c.mix(np.clip(up*(0.36+0.16*c.mid),0,0.6),np.float32([0.088,0.135,0.136]),0.78)      # the sun of several summers
        damp=np.clip(up*sstep(0.1,1.4,c.big+0.6*c.mid)*0.8,0,0.8); c.col*=(1-0.26*damp)[...,None]; c.rough=c.rough*(1-damp)+0.58*damp; drops=sstep(2.1,2.7,c.pin+0.3*c.fine)*np.clip(up+0.25,0,1); c.col*=(1-0.25*drops)[...,None]; c.rough=c.rough*(1-drops)+0.36*drops; c.H+=0.10*drops
        st=sstep(6.2,5.6,q.stud); c.mix(st,np.float32([0.060,0.060,0.064]),0.42); c.H+=0.9*st*np.sqrt(np.clip(1-(q.stud/6.4)**2,0,1))
        for d,k in((np.where(f.fr,np.abs(np.abs(f.x-4)-22.5),99.0),f.z),(np.abs(q.yoke+4),f.x+f.y),(np.abs(q.cuff-3),a),(np.abs(q.hem-3),a),(np.abs(q.pock+3),f.z+f.x),(np.abs(q.arms-4),a),(np.abs(q.side-4),f.z)): c.row(d,k,1.0,pitch=3.0,length=2.3,w=0.34)
        c.seams([q.flap,q.yoke,q.cuff,q.hem,q.pock]); c.wear(low=np.where(q.arm,s.L-f.al+200,480.0),mud=0.20)
class Wet(Slacks):
    """Grey polyester with a crease that gave up; wet to the shin."""
    name="Lyle_Trousers"; trim=DULL; colour=DULL; tris=24000; reach=0.240
    def up(s,f): return np.zeros_like(f.z)                                                      # no plaster dust on him
    def more(s,f,c,q):
        w0=s.lz+175+22*np.sin(np.radians(f.ro)*2+f.reg*2.1)+24*c.big+10*c.mid; d=f.z-w0; wet=sstep(16,-22,d+4*c.fine); c.col*=(1-0.50*wet)[...,None]; c.rough=c.rough*(1-wet)+(0.60+0.04*c.mid)*wet; sp=sstep(1.5,2.4,c.fine*0.8+c.mid*0.6+1.2*sstep(120,10,f.z-s.lz))*sstep(260,40,f.z-s.lz); c.mix(sp*0.6,MUD*0.7,0.90)
class WetShoes(Shoes):
    """Brown shoes for the office, soaked: dark, with a paler line where the water stopped last week, and wet grass on them."""
    name="Lyle_Boots"; trim=LEATHER
    def paint(s,f,c):
        q=s.parts(f); c.base(LEATHER,0.46); sole=sstep(0.6,-0.6,q.sole-8); a=arc(f.ro,f.ra); c.mix(sole,np.float32([0.0190,0.0170,0.0155]),0.66); x,t=s.tongue(f); lace=sstep(0.6,-0.4,np.abs(((f.y+0.12*np.abs(x))%12)-6)-1.7)*sstep(16,15,np.abs(x))*t; c.mix(lace,np.float32([0.012,0.010,0.009]),0.85); c.H+=0.9*lace; crease=np.exp(-((f.y-(s.toe+98))/17)**2)*(f.z>38)*(f.z<100); c.mix(np.clip(crease*(0.35+0.25*c.mid),0,0.6),np.float32([0.050,0.038,0.028]),0.60)
        line=np.exp(-((f.z-(58+7*c.big+4*c.mid))/2.6)**2)*(1-sole); c.mix(line*0.45,np.float32([0.115,0.100,0.082]),0.80); wet=sstep(62,38,f.z+7*c.big)*(1-sole); c.col*=(1-0.35*wet)[...,None]; c.rough=c.rough*(1-0.30*wet)
        for l,k in((q.cap-4,f.x+f.z),(q.heel-4,f.z+f.x),(q.back-4,f.z),(s.top-10-f.z,a)): c.row(l,k,1.0-sole,pitch=2.6,length=1.9,w=0.36)
        c.seams([q.cap,q.heel,q.back,q.sole-8]); c.wear(low=f.z+118,mud=0.52)
SPEC=dict(anorak=Anorak,slacks=Wet,ankle=WetShoes)
