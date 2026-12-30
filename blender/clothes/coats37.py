"""Two winter coats of heavy wool for the people at Mr Okafor's stall (blender/crowd), for dress.py: caches story_a (on Joyce's body) and story_g (on Lyle's). Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge
from bus import Torso
from carrick import shade
HORN=np.float32([0.030,0.020,0.014])
class Overcoat(Torso):
    """Buttoned in one row, patch pockets with flaps, a collar that lies down; wool one could lay a hand on, pilled where the arm rubs against the side."""
    name="Story_CoatA"; trim=np.float32([0.105,0.030,0.046]); tris=26000; smooth=0.012; thin=1.4; fold=dict(up=0.036,room=0.013,wide=0.064,points=0.020,open_=30.0,steep=0.5); WOOL=np.float32([0.105,0.030,0.046]); rows=1; nap=1.0
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; ax=np.abs(f.x); q.flap=np.where(f.fr,np.abs(f.x+6)-36,far); q.edge=np.where(f.fr,f.x-30,far); q.cuff=np.where(a,(s.L-72)-f.al,far); q.hem=np.where(f.t,f.z-s.hem-34,far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); q.head=np.where(a,np.abs(f.al-60),far); q.vent=np.where(f.t&~f.fr&(f.z<s.hem+330),np.abs(f.x),far)
        z0=s.hem+330; q.pock=np.where(f.fr,box(ax-118,f.z-(z0-85),68,86,10),far); q.pflap=np.where(f.fr,box(ax-118,f.z-(z0+8),74,28,8),far); yy=((f.z-s.hem-250)%118)-59; q.but=np.where(f.fr&(f.z>s.hem+250)&(f.z<s.zs-30),np.hypot(f.x-10,yy),far); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.9*noise(mm/80)+0.5*noise(mm/26+5)+0.6*np.clip(ridge(mm/70+7),0,1)**3; return h+lay(f,q.pock,2.2,1.6)+lay(f,q.pflap,2.4,1.4)+lay(f,q.flap,1.6,1.4)+lay(f,q.cuff,1.6,1.2)+1.0*np.exp(-(q.side/3.5)**2)+1.4*np.exp(-(q.head/4.0)**2)-1.6*np.exp(-(q.vent/1.6)**2)+1.6*sstep(11.5,9.5,q.but)-1.4*np.exp(-(np.where(np.abs(q.edge)<40,q.edge,99.0)/1.4)**2)
    def wool(s,c):
        c.base(s.WOOL,0.94); tw=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/2.4); c.col*=(0.84+0.14*tw+0.12*c.fine+0.08*c.pin)[...,None]; fuzz=sstep(1.2,2.3,c.pin+0.5*c.fine); c.mix(fuzz*0.20,s.WOOL*1.9+0.012,0.96); c.H+=0.14*c.pin+0.10*c.fine+0.06*tw
    def lip(s,f,c): s.wool(c); on=f.reg==5; c.mix(np.where(on,np.exp(-((f.al-57)/3.0)**2),0)*0.35,s.WOOL*1.7+0.01,0.94)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); s.wool(c); rub=np.where(f.t,np.exp(-((np.abs(np.abs(f.ro)-84))/14.0)**2)*sstep(s.hem+60,s.hem+260,f.z),0)+np.where(q.arm,np.clip(np.cos(np.radians(f.ro+150)),0,1)*0.6,0); pill=sstep(1.7,2.4,c.fine*0.8+c.pin*0.5)*np.clip(rub,0,1); c.mix(pill*0.5,s.WOOL*1.8+0.015,0.96); c.H+=0.35*pill
        for l,k in((q.pock+4,f.z+a),(q.pflap+4,f.z+a),(np.where(np.abs(q.edge)<40,q.edge+6,99.0),f.z),(q.cuff+5,a)): c.row(np.abs(l),k,1.0,pitch=4.2,length=2.8,w=0.45)
        c.seams([q.pock,q.pflap,np.where(np.abs(q.edge)<40,q.edge,99.0),q.cuff]); b=sstep(10.5,9.8,q.but); c.mix(b,HORN*(1+0.3*c.mid)[...,None],0.40); c.H+=0.9*b*np.sqrt(np.clip(1-(q.but/10.6)**2,0,1)); ho=sstep(1.6,1.1,np.abs(np.hypot(np.where(q.but<20,f.x-10,99.0),0*f.x)-2.6))*b; c.mix(ho*0.0,HORN)
        low=f.z-s.hem; c.mix(np.where(f.t,sstep(26,2,low)*0.30,0)*(0.6+0.4*c.mid),np.float32([0.05,0.042,0.034]),0.95); shade(c,0.28,0.05)
class OverG(Overcoat):
    name="Story_CoatG"; WOOL=np.float32([0.062,0.054,0.044]); trim=WOOL; fold=dict(up=0.036,room=0.014,wide=0.066,points=0.022,open_=30.0,steep=0.2)
SPEC_A=dict(overcoat=Overcoat); SPEC_G=dict(overcoat=OverG)
