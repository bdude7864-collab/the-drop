"""Eli's own clothes for dress.py: a softshell jacket, canvas work trousers and boots, all a year old. Lengths in millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge, Boots
from body import nrm
CHAR=np.float32([0.0300,0.0310,0.0345]); ORANGE=np.float32([0.480,0.074,0.0100]); BLACK=np.float32([0.0125,0.0128,0.0138]); CANVAS=np.float32([0.0560,0.0530,0.0480])
class Jacket:
    kind="top"; name="Eli_Jacket"; trim=CHAR; pocket_on_collar=False
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000; s.b=b
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; q.zip=np.where(f.fr,np.abs(f.x),far); ax=np.abs(f.x); q.yoke=((s.zs-46+0.10*np.minimum(ax,170)-0.62*np.clip(ax-170,0,None))-f.z)*np.where(ax>170,0.85,1.0)      # one line across trunk and sleeve: a cap over the shoulder
        q.yoke=np.where(a,np.maximum(q.yoke,f.al-(s.L1-80)),q.yoke)                                  # it ends under the reflective band
        q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); w=arc(f.ro,f.ra); q.pock=np.where(f.fr,np.abs((np.abs(w)-128)*0.94-(f.z-(s.hem+150))*0.34)-1.0,far); q.pock=np.where(f.fr&(np.abs(f.z-(s.hem+150))<82),q.pock,far)
        q.chest=np.where(f.fr&(f.x>0)&(np.abs(f.z-(s.zs-150))<62),np.abs(f.x-66-(f.z-(s.zs-150))*0.05)-1.0,far); q.elbow=np.where(a,box(arc(f.ro,f.ra,-90),f.al-(s.L1+8),50,92,26),far); q.cuff=np.where(a,(s.L-52)-f.al,far); q.tab=np.where(a,box(arc(f.ro,f.ra,20),f.al-(s.L-34),34,13,5),far)
        q.band=np.where(a,np.abs(f.al-(s.L1-78)),np.where(f.bk,np.abs(f.z-(s.zs-232)),far)); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.55*noise(mm/60)+0.25*noise(mm/20+5); h=h+lay(f,q.elbow,1.2)+lay(f,q.cuff,1.2)+lay(f,q.tab,2.4,1.0)+lay(f,q.band-25,0.9,0.7)+lay(f,q.yoke,0.7,0.9)
        h=h+np.where(q.zip<30,1.4*sstep(13,10,q.zip)-1.0*sstep(4.4,3.2,q.zip),0)-1.4*np.exp(-(np.clip(q.pock,0,None)/2.0)**2)*(q.pock<50)-1.2*np.exp(-(np.clip(q.chest,0,None)/1.8)**2)*(q.chest<50)
        h=h+1.1*np.exp(-(q.side/2.6)**2)+np.where(q.arm,1.5*np.exp(-((f.al-68)/3.0)**2),0); return h
    def paint(s,f,c):
        q=s.parts(f); c.base(CHAR,0.86); a=arc(f.ro,f.ra); rows=[]
        c.mix(sstep(0.5,-0.5,q.yoke),ORANGE*(1+0.10*c.fine[...,None]),0.84); blk=np.maximum.reduce([sstep(0.6,-0.6,q.elbow),sstep(0.6,-0.6,q.cuff),sstep(0.6,-0.6,q.tab)]); c.mix(blk,BLACK*(0.8+0.4*c.cord),0.82)
        c.tape(sstep(25,24.4,q.band)); z=q.zip; c.mix(sstep(12.6,12.0,z),BLACK*1.2,0.70); tooth=sstep(3.6,3.0,z)*(0.5+0.5*np.sign(np.sin(f.z*2*np.pi/2.6+np.where(f.x>0,np.pi,0)))); c.mix(np.where(f.fr,tooth,0),np.float32([0.050,0.050,0.053]),0.45)
        for d in(q.pock,q.chest): c.mix(sstep(3.4,2.8,d),BLACK*1.2,0.62); c.mix(sstep(1.0,0.6,d)*(0.5+0.5*np.sign(np.sin(f.z*2*np.pi/2.2))),np.float32([0.06,0.06,0.063]),0.45)
        for l,k in((np.where(f.fr,z-16,99.0),f.z),(np.where(f.fr,z-20,99.0),f.z),(q.pock-7,f.z+f.x),(q.chest-6,f.z),(q.yoke+3,f.x+f.y+f.al),(q.yoke-3,f.x+f.y+f.al),(q.elbow+4,f.al+a),(q.elbow+8,f.al+a),(q.cuff+4,a),(q.tab+3,f.al+a),(q.band-22,f.x+f.y+a),(q.side-5,f.z),(np.where(f.t,f.z-s.hem-18,99.0),a),(np.where(q.arm,f.al-76,99.0),a)): c.row(l,k,1.0,pitch=2.8,length=2.0,w=0.36)
        c.seams([q.yoke,q.elbow,q.cuff,q.tab,q.band-25,z-12.5,q.pock-3,q.chest-3])
        c.stamp(["KESTREL","ROPE ACCESS"],[40,22],-f.x,f.z-(s.zs-150),f.bk,(236,86),fg=(226,224,216)); c.stamp(["KESTREL","ROPE ACCESS"],[11.5,6.6],f.x+112,f.z-(s.zs-118),f.fr,(72,27),bg=(24,25,28),fg=(232,150,60)); c.stamp(["E. VARGA"],[8.6],f.x+112,f.z-(s.zs-142),f.fr,(58,15),bg=(24,25,28),fg=(222,220,212)); c.stamp(["L3"],[17],-arc(f.ro,f.ra,0),-f.al+158,f.reg==1,(38,27),bg=(24,25,28),fg=(232,150,60))
        c.wear(low=np.where(f.t,f.z-s.hem+90,np.where(q.arm,s.L-f.al+50,400.0)),mud=0.55)
class Workpants:
    kind="legs"; name="Eli_Trousers"; trim=CANVAS
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f):
        q=P(); q.knee=box(arc(f.ro,f.ra,0),f.z-(s.zk+8),68,128,30); q.pad=box(arc(f.ro,f.ra,0),f.z-(s.zk+8),50,74,22); q.thigh=box(arc(f.ro,f.ra,84),f.z-(s.zk+218),66,88,8); q.tflap=box(arc(f.ro,f.ra,84),f.z-(s.zk+282),71,30,7); q.waist=(s.zw-40)-f.z; q.cuff=f.z-(s.lz+26); q.scuff=box(arc(f.ro,f.ra,-88),f.z-(s.lz+110),60,86,18)
        q.seat=np.where(np.abs(f.ro)>90,box(arc((f.ro+360)%360,f.ra,180),f.z-(s.zc+30),92,120,40),99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.6*noise(mm/50)+0.3*noise(mm/18+5); h=h+lay(f,q.knee,1.6,1.2)+lay(f,q.pad,1.0,2.0)+lay(f,q.thigh,8.0,3.0)+lay(f,q.tflap,2.8,1.3)+lay(f,q.waist,2.0)+lay(f,q.scuff,1.2)+lay(f,q.seat,1.2); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; return h+1.4*np.exp(-(se/3.0)**2)+lay(f,q.cuff,1.2)
    def paint(s,f,c):
        q=s.parts(f); c.base(CANVAS,0.90); blk=np.maximum.reduce([sstep(0.6,-0.6,q.knee),sstep(0.6,-0.6,q.scuff),sstep(0.6,-0.6,q.seat)]); c.mix(blk,BLACK*(0.85+0.4*c.cord)*1.5,0.84); a=arc(f.ro,f.ra); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra
        for l,k in((q.knee+4,f.z+a),(q.knee+9,f.z+a),(q.pad+3,f.z+a),(q.thigh+4,f.z+a),(q.tflap+4,f.z+a),(q.tflap+9,f.z+a),(q.cuff+4,a),(q.scuff+4,f.z+a),(q.seat+4,f.z+a),(se-5,f.z),(se-10,f.z),(q.waist+4,a)): c.row(l,k,1.0,pitch=2.9,length=2.1,w=0.40)
        c.seams([q.knee,q.thigh,q.tflap,q.scuff,q.seat,q.cuff]); c.wear(low=f.z-s.lz+20,mud=0.95)
class Workboots(Boots):
    name="Eli_Boots"; trim=np.float32([0.045,0.038,0.030])
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.070,0.054,0.038]),0.86); rub=np.maximum(sstep(0.6,-0.6,q.sole),sstep(0.6,-0.6,q.cap)); c.mix(rub,np.float32([0.018,0.018,0.019]),0.80); a=arc(f.ro,f.ra); ton=sstep(0.6,-0.6,box(np.abs(f.x)-s.x-6,f.z-178,26,90,8))*(f.y<s.y); c.mix(ton*0.8,np.float32([0.030,0.026,0.022]),0.9)
        for l,k in((q.cap-4,f.x+f.z),(q.cap-8,f.x+f.z),(q.heel-4,f.z+f.x),(q.back-4,f.z),(s.top-10-f.z,a),(s.top-30-f.z,a)): c.row(l,k,1.0-rub,pitch=3.0,length=2.2,w=0.40)
        c.seams([q.cap,q.heel,q.back,q.sole])
        sc=sstep(0.9,2.0,c.fine*0.6+c.mid*0.5)*np.clip(sstep(150,30,f.z),0,1); c.mix(sc*0.5,np.float32([0.120,0.105,0.085]),0.9); c.wear(low=f.z+130,mud=0.62)
