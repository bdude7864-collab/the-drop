"""Jonah Moss for dress.py: a maroon hoodie under a black puffer vest (one garment, the vest lies on it), olive cargo trousers, worn high boots. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge, Boots
from body import nrm
MAROON=np.float32([0.0900,0.0105,0.0120]); NYLON=np.float32([0.0100,0.0102,0.0112]); OLIVE=np.float32([0.0660,0.0640,0.0330])
def web(mm,s): return noise(mm/np.array([s,s,s*5]))
class Top:
    kind="top"; name="Moss_Top"; trim=MAROON; tab=False
    def __init__(s,b,i):
        s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000; s.b=b; s.S=b.h("upperarm_l")*1000; s.u=nrm(b.h("lowerarm_l")-b.h("upperarm_l"))
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; rx,rz=78.0,108.0                            # the vest's armhole: an oval round the shoulder joint
        q.near=f.t|(a&(f.al<118)); q.hole=np.where(q.near,(1-np.hypot((np.abs(f.x)-s.S[0]-72)/rx,(f.z-s.S[2]+46)/rz))*rx,far); q.vhem=np.where(f.t,(s.hem+44)-f.z,far); q.zip=np.where(f.fr,np.abs(f.x),far)
        q.vest=np.where(q.near,np.maximum(q.hole,np.where(f.t,q.vhem,-far)),far); pitch=76.0; t=(f.z-(s.hem+44)-20)/pitch; q.t=t; q.line=np.abs(t-np.round(t))*pitch; q.row=np.round(t); q.puff=np.clip(1-np.abs(2*(t-np.floor(t))-1)**2.4,0,1)
        q.cuff=np.where(a,(s.L-58)-f.al,far); q.rib=np.where(f.t,np.where(q.vhem>0,-q.vhem,far),far); q.pock=np.where(f.fr,np.abs(np.abs(f.x)-96-(f.z-(s.hem+150))*0.25)-1.2,far); q.pock=np.where(f.fr&(np.abs(f.z-(s.hem+150))<74),q.pock,far); return q
    def relief(s,f,mm):
        q=s.parts(f); knit=0.5*noise(mm/50)+0.25*noise(mm/18+5); k=sstep(3,-9,q.vest); cr=np.exp(-(q.line/13.0)**2); puck=cr*(0.8+1.8*np.clip(noise(mm/np.array([9.0,9.0,40.0])),-1.2,1.6)); soft=1.5*noise(mm/34+9)*(1-cr)
        edge=np.exp(-(np.clip(-q.vest,0,None)/9.0)**2); h=knit*(1-k)+k*(4.0+10.0*q.puff*(1-0.7*edge)+puck+soft-1.0*np.exp(-(q.line/1.4)**2)); h=h+np.where(q.zip<40,k*(-6.0*sstep(20,9,q.zip)+1.2*sstep(8.5,7.0,q.zip)-0.8*sstep(3.4,2.4,q.zip)),0)
        h=h-1.6*np.exp(-(np.clip(q.pock,0,None)/2.2)**2)*(q.pock<50)*k; rib=np.maximum(sstep(1,-1,q.cuff),0); a=arc(f.ro,f.ra); return h+rib*(0.7+0.55*np.sin(a*2*np.pi/4.6))+np.where(q.arm,-2.0*np.exp(-(q.cuff/3.0)**2)+1.2*np.exp(-((f.al-66)/3.0)**2),0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(MAROON,0.92); ply=0.5+0.5*np.sin(c.mmx*2*np.pi/1.7)*np.sin(c.mmy*2*np.pi/1.3+np.sin(c.mmx*2*np.pi/1.7)); c.col*=(0.86+0.26*ply)[...,None]; pill=sstep(1.5,2.5,c.fine*0.8+c.mid*0.4); c.mix(pill*0.35,MAROON*2.0+0.02); fade=sstep(0.2,1.8,c.big+0.4*c.mid); c.mix(fade*0.30,MAROON*1.45+0.012)
        c.mix(sstep(0.6,-0.6,q.cuff)*(0.35+0.30*np.sin(a*2*np.pi/4.6)),MAROON*0.45); v=sstep(0.5,-0.5,q.vest); c.mix(v,NYLON*(1+0.16*c.fine[...,None]),0.56); rub=v*np.clip(0.5*q.puff**3*sstep(0.1,1.4,c.mid+0.5*c.big),0,1); c.mix(rub*0.25,NYLON*2.4+0.004,0.66)
        for l,k,m in((q.line-1.2,f.x+f.y+f.z*0,v),(q.zip-14,f.z,v*f.fr),(q.zip-18,f.z,v*f.fr),(q.vest+4,f.z+f.x+f.y,v),(q.vest+9,f.z+f.x+f.y,v),(q.pock-6,f.z,v)): c.row(l,k,m,pitch=2.7,length=2.0,w=0.34)
        z=np.where(v>0.5,q.zip,99.0); c.mix(sstep(12,11.4,z),NYLON*0.8,0.72); tooth=sstep(3.4,2.8,z)*(0.5+0.5*np.sign(np.sin(f.z*2*np.pi/2.8+np.where(f.x>0,np.pi,0)))); c.mix(np.where(f.fr,tooth,0),np.float32([0.060,0.060,0.062]),0.42); c.mix(sstep(1.0,0.6,q.pock)*v,np.float32([0.004,0.004,0.004]),0.8)
        c.row(np.where(q.arm,f.al-74,99.0),a,1.0,pitch=2.6,length=2.0,w=0.36); c.seams([q.vest,q.cuff,q.pock-1,z-12]); c.wear(low=np.where(f.t,f.z-s.hem+160,np.where(q.arm,s.L-f.al+90,400.0)),mud=0.35)
class Cargo:
    kind="legs"; name="Moss_Trousers"; trim=OLIVE
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f):
        q=P(); a=arc(f.ro,f.ra,80); q.bag=box(a,f.z-(s.zk+128),78,92,10); q.flap=box(a,f.z-(s.zk+206),82,30,6); q.pleat=np.where(q.bag<0,np.abs(a)-14,99.0); q.dart=box(arc(f.ro,f.ra,0),f.z-(s.zk-4),70,3,1); q.hem=f.z-(s.lz+22); q.waist=(s.zw-40)-f.z; q.slash=np.where((f.z>s.zw-190)&(f.z<s.zw-45),np.abs(arc(f.ro,f.ra,62)+(f.z-(s.zw-120))*0.35)-1.0,99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); h=0.8*noise(mm/55)+0.4*noise(mm/20+5); h=h+lay(f,q.bag,8.0,5.0)+lay(f,q.flap,3.0,1.3)-1.8*np.exp(-(q.pleat/2.2)**2)*(q.bag<0)+lay(f,q.waist,1.8)-1.3*np.exp(-(np.clip(q.slash,0,None)/2.0)**2)*(q.slash<50); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; return h+1.4*np.exp(-(se/2.8)**2)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(OLIVE,0.90); tw=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/1.5); c.col*=(0.88+0.22*tw)[...,None]; knee=np.exp(-((f.z-(s.zk+10))/85)**2-(arc(f.ro,f.ra,0)/75)**2); seat=sstep(140,40,s.zw-160-f.z)*(np.abs(f.ro)>100); c.mix(np.clip(0.34*knee+0.20*seat,0,1)*(0.7+0.3*c.mid),OLIVE*1.55+0.012,0.88); se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra
        for l,k in((q.bag+4,f.z+a),(q.flap+4,f.z+a),(q.flap+9,f.z+a),(q.hem-2,a),(q.hem-7,a),(se-5,f.z),(se-10,f.z),(q.waist+4,a),(q.slash-5,f.z)): c.row(l,k,1.0,pitch=3.0,length=2.2,w=0.42)
        b_=np.minimum(*[np.hypot(arc(f.ro,f.ra,80)-x,f.z-(s.zk+190)) for x in(-58,58)]); c.mix(sstep(7.6,7.0,b_),OLIVE*0.42,0.55); c.H+=1.6*sstep(7.8,6.6,b_)-1.0*sstep(5.0,4.2,b_); c.seams([q.bag,q.flap,q.waist]); c.wear(low=f.z-s.lz+30,mud=0.85)
class HighTops(Boots):
    name="Moss_Boots"; trim=np.float32([0.030,0.029,0.028])
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.030,0.029,0.028]),0.84); sole=sstep(0.6,-0.6,q.sole-12); c.mix(sstep(0.6,-0.6,q.cap),np.float32([0.050,0.047,0.043]),0.80); c.mix(sole,np.float32([0.26,0.245,0.215]),0.78); c.mix(sstep(1.2,0.4,np.abs(q.sole-4)),np.float32([0.05,0.012,0.010]),0.8); a=arc(f.ro,f.ra)
        for l,k in((q.cap-4,f.x+f.z),(q.cap-8,f.x+f.z),(q.heel-4,f.z+f.x),(q.back-4,f.z),(s.top-10-f.z,a)): c.row(l,k,1.0-sole,pitch=3.0,length=2.2,w=0.40)
        c.seams([q.cap,q.heel,q.back,q.sole-12]); sc=sstep(0.9,2.0,c.fine*0.6+c.mid*0.5)*np.clip(sstep(150,30,f.z),0,1); c.mix(sc*0.5,np.float32([0.085,0.080,0.074]),0.85); c.wear(low=f.z+90,mud=0.80)
