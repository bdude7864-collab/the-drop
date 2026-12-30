"""Dr Lena Ward in the water (4.2), for dress.py: a diver's dry suit of black neoprene, cut in one piece, fifteen years old and looked after. It is matt, gone grey along its seams and folds;
knees, seat and elbows have been patched in grey, a zip runs from her left shoulder down across the chest. The upper half ends under the weight belt, where the lower one begins
(shell.py drytop, drylegs). Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, cloud, buckles, Boots
BLACK=np.float32([0.0118,0.0124,0.0134]); WORN=np.float32([0.052,0.053,0.054]); PATCH=np.float32([0.074,0.077,0.080]); TAPE=np.float32([0.0175,0.0180,0.0190]); SILT=np.float32([0.150,0.128,0.098]); BRASS=np.float32([0.120,0.086,0.036])
def foam(f,mm,joint,k=0.60):
    """Thick soft cloth over other clothes: broad swells, crests round the joint, no sharp line anywhere."""
    return 0.7*noise(mm/70)+0.28*noise(mm/22+5)+buckles(f,mm,joint,k)
def nylon(c,col):
    """The knit that is glued to it: too fine to see but for its grain."""
    g=0.5+0.5*np.sin(c.mmx*2*np.pi/1.05)*np.sin(c.mmy*2*np.pi/1.05); c.base(col,0.90); c.col=c.col*(0.86+0.20*g)[...,None]; c.H+=0.05*g
def aged(c,hot,cover=None):
    """Where it rubs the knit goes grey and thin; everywhere else sun and salt have left a cloudy bloom."""
    rid=np.clip(-c.cav[0],0,None); val=np.clip(c.cav[0],0,None); bloom=np.clip(0.30+0.22*c.big+0.14*c.mid,0,0.9); c.mix(bloom*0.22,WORN*0.70,0.92); k=np.clip(sstep(0.10,0.80,rid+0.12*c.mid+0.10*c.fine)*0.55+hot*(0.75+0.25*c.mid+0.15*c.fine),0,1); c.mix(k*0.62,WORN*(1.0+0.15*c.fine)[...,None],0.93)
    pil=sstep(1.7,2.9,c.pin+0.5*c.fine)*0.5; c.mix(pil*0.16,WORN*1.1,0.95); s=np.clip(sstep(0.10,0.9,val)*0.6+0.35*c.gro,0,1); c.mix(s*0.30,SILT*0.45,0.95)
def seam(c,d,run,tape=9.0):
    """A glued and blind-stitched seam with a strip of rubber over it."""
    d=np.asarray(d,np.float32); m=sstep(tape+0.5,tape-0.5,np.abs(d)); c.mix(m*0.75,TAPE*(0.92+0.10*c.mid)[...,None],0.74); c.H+=m*0.50; e=np.exp(-((np.abs(d)-tape)/1.1)**2); c.mix(e*0.55*np.clip(0.7+0.4*c.mid,0,1),WORN*1.15,0.92); z=np.abs(d)-(tape+3.0)-1.1*np.sign(np.sin(np.asarray(run)*2*np.pi/5.2)); c.mix(sstep(0.55,0.15,np.abs(z))*0.75,WORN*0.95,0.9)
class Top:
    kind="top"; name="Lena_DryTop"; trim=BLACK; tab=False; stand=dict(up=0.040,room=0.0065)
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000; s.b=b
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def parts(s,f):
        q=P(); a=f.reg>0.5; far=99.0; q.arm=a; q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); q.elbow=np.where(a,box(arc(f.ro,f.ra,-90),f.al-(s.L1+8),52,86,30),far); q.in_=np.where(a,arc((f.ro+360)%360,f.ra,180),far); q.arma=np.where(a,f.al-70,far); q.yoke=np.where(f.t,f.z-(s.zs-70),far)
        p0=np.array([104.0,s.zs-28]); p1=np.array([-118.0,s.hem+62]); d=p1-p0; L=np.hypot(*d); d=d/L; u=(f.x-p0[0])*d[0]+(f.z-p0[1])*d[1]; v=(f.x-p0[0])*d[1]-(f.z-p0[1])*d[0]; q.zu,q.zv,q.zL=u,v,L; q.zip=np.where(f.fr,box(u-L/2,v,L/2+16,21,8),far); q.teeth=np.where(f.fr,box(u-L/2,v,L/2,4.2,2),far); q.flap=np.where(f.fr,box(u-L/2,v,L/2+34,33,12),far); q.cuff=np.where(a,(s.L-30)-f.al,far); return q
    def relief(s,f,mm):
        q=s.parts(f); h=foam(f,mm,s.L1)+lay(f,q.elbow,1.7,1.2)+lay(f,q.flap,1.4,1.4)+lay(f,q.zip,1.6,1.0)+lay(f,q.teeth,1.9,0.8)+lay(f,q.cuff,1.2); t=0.7*np.exp(-(q.side/9.0)**4); return h+t+np.where(q.arm,0.7*np.exp(-(q.arma/9.0)**4),0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); nylon(c,BLACK); el=np.where(q.arm,np.exp(-(((f.al-s.L1-8)/80)**2+(arc(f.ro,f.ra,-90)/54)**2)),0); cap=np.where(q.arm,sstep(120,20,f.al),0)*0.25; fore=np.where(q.arm,0.25*sstep(s.L1+40,s.L-40,f.al)*np.clip(-np.sin(np.radians(f.ro)),0,1),0)
        c.mix(sstep(0.7,-0.7,q.elbow)*0.95,PATCH*(1+0.10*c.mid+0.10*c.fine)[...,None],0.88); aged(c,np.clip(0.55*el+fore+cap+0.40*np.exp(-(np.abs(q.flap)/5.0)**2),0,1))
        for d,k in((q.side,f.z),(q.arma,a),(np.where(q.arm,q.in_,99.0),f.al),(np.where(f.bk,f.z-(s.zs-104),99.0),f.x)): seam(c,d,k)
        for l,k in((q.elbow+4,f.al+a),(q.elbow+8,f.al+a),(q.flap+4,q.zu+q.zv),(q.zip+3,q.zu+q.zv),(q.cuff+5,a)): c.row(l,k,1.0,pitch=3.0,length=2.2,w=0.42)
        z=sstep(0.8,-0.8,q.zip); c.mix(z,TAPE*1.1,0.66); t=sstep(0.5,-0.5,q.teeth); lk=(np.sin(q.zu*2*np.pi/3.4+np.sign(q.zv)*np.pi/2)>-0.25); c.mix(t*0.95,np.where(lk[...,None],BRASS*(1+0.18*c.fine)[...,None],BLACK*0.7),0.52); c.H+=t*np.where(lk,0.7,-0.2); pu=np.where(f.fr,box(q.zu-q.zL+7,q.zv,11,7,3),99.0); c.mix(sstep(0.5,-0.5,pu),BRASS*(0.9+0.15*c.mid)[...,None],0.50); c.H+=sstep(1.0,-1.0,pu)*2.4
        c.seams([q.elbow,q.flap,q.zip,q.teeth,q.cuff,pu]); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0)
class Bottom:
    kind="legs"; name="Lena_DryLegs"; trim=BLACK; reach=0.030
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f):
        q=P(); q.knee=box(arc(f.ro,f.ra,0),f.z-(s.zk-22),58,112,30); b_=arc((f.ro+360)%360,f.ra,180); q.seat=np.where((np.abs(f.ro)>90)&(f.y>0),box(f.x,f.z-(s.zc+46),118,66,40),99.0); q.side=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; q.out=np.where((f.ro>0)==(f.reg<1.5),q.side,99.0); q.out=np.where(f.ro>0,q.side,99.0); q.inn=np.where(f.ro<=0,q.side,99.0); q.shin=np.abs(f.z-(s.zk-172)); return q
    def relief(s,f,mm): q=s.parts(f); return foam(f,mm,s.zk)+lay(f,q.knee,2.0,1.2)+lay(f,q.seat,1.8,1.2)+0.7*np.exp(-(q.side/9.0)**4)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); nylon(c,BLACK); b_=arc((f.ro+360)%360,f.ra,180); knee=np.exp(-(((f.z-(s.zk-10))/80)**2+(a/52)**2)**1.2); seat=np.where(np.abs(f.ro)>90,np.exp(-(((f.z-(s.zc+40))/62)**2+((np.abs(f.x)-52)/50)**2)**1.2),0); shin=0.35*np.exp(-((a/30)**2))*sstep(s.zk-90,s.zk-170,f.z)
        for m in(q.knee,q.seat): c.mix(sstep(0.7,-0.7,m)*0.95,PATCH*(1+0.10*c.mid+0.10*c.fine)[...,None],0.88)
        aged(c,np.clip(0.75*knee+0.6*seat+shin,0,1)); seam(c,q.out,f.z); seam(c,q.inn,f.z)
        for l,k in((q.knee+4,f.z+a),(q.knee+8,f.z+a),(q.seat+4,f.z+a),(q.seat+8,f.z+a)): c.row(l,k,1.0,pitch=3.0,length=2.2,w=0.42)
        mud=np.clip(sstep(s.zk+40,s.lz-30,f.z)*0.55+0.45*sstep(40,-20,q.knee)-0.30+0.30*c.big+0.28*c.mid+0.12*c.fine,0,1); c.mix(mud*0.20,SILT*(0.70+0.10*c.fine)[...,None],0.95); c.seams([q.knee,q.seat]); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0)
class Rockboots(Boots):
    """Neoprene boots with a rubber sole and a rubber toe, glued to the suit's leg."""
    name="Lena_DryBoots"; trim=BLACK; tris=9000
    def relief(s,f,mm):
        q=s.parts(f); h=0.6*noise(mm/40)+0.25*noise(mm/14+3); g=np.where(f.z<6,-1.4*(np.sin((f.y+f.x*0.2)*2*np.pi/11)>0.45),0); return h+lay(f,q.cap,1.5,1.2)+lay(f,q.heel,1.3,1.2)+0.9*np.exp(-((s.top-16-f.z)/9.0)**4)+g
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); nylon(c,BLACK); rub=np.maximum.reduce([sstep(0.6,-0.6,q.sole),sstep(0.6,-0.6,q.cap),sstep(0.6,-0.6,q.heel)]); aged(c,np.zeros(c.shape,np.float32)); c.mix(rub*0.95,np.float32([0.0190,0.0190,0.0192]),0.70); band=sstep(9.5,8.5,np.abs(s.top-16-f.z)); c.mix(band*0.9,TAPE,0.62); sc=sstep(0.8,1.9,c.fine*0.6+c.mid*0.5)*np.clip(sstep(130,20,f.z),0,1); c.mix(sc*0.5,WORN*1.5,0.85)
        c.seams([q.cap,q.heel,q.sole]); mud=np.clip(sstep(90,-10,f.z)*0.7-0.25+0.30*c.big+0.30*c.mid+0.15*c.fine,0,1); c.mix(mud*0.35,SILT*(0.70+0.10*c.fine)[...,None],0.96); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0)
class Hood:
    """Her hood: the same neoprene, a strip over the crown, seams glued and stitched, the edge round the face smooth rubber."""
    kind="top"; name="Lena_DryHood"; trim=np.float32([0.0150,0.0152,0.0158]); collar=False; tab=False; thin=1.0; tris=11000; smooth=0.010
    def __init__(s,b,i): s.e=np.asarray(i["eye"])*1000; s.cz=i["cn"][2]*1000; s.yc=(b.h("spine_03")[1]-0.01)*1000
    def panel(s,reg,al,ro): return np.where(ro>0,0,1)
    def parts(s,f): q=P(); q.mid=np.abs(f.x); q.crown=np.where(f.z>s.e[2]+10,np.abs(np.abs(f.x)-34),99.0); q.ear=np.where((f.y>s.e[1]+60),np.abs(f.z-(s.e[2]-62)-(f.y-s.e[1]-100)*0.35),99.0); q.foot=np.abs(f.z-(s.cz+2)); q.hole=np.hypot((np.abs(f.x)-48)/1.0,(f.y-(s.e[1]+52))/1.0); return q
    def relief(s,f,mm): q=s.parts(f); return 0.45*noise(mm/26)+0.25*noise(mm/10+5)+0.8*np.exp(-(q.crown/7.0)**4)*(f.z>s.e[2])+0.6*np.exp(-(q.ear/7.0)**4)
    def paint(s,f,c):
        q=s.parts(f); nylon(c,BLACK); cap=np.clip((f.z-(s.e[2]+62))/40,0,1)*0.35; aged(c,cap); seam(c,q.crown,f.y,7.0); seam(c,q.ear,f.y,7.0); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0)
SPEC=dict(jacket=Top,workpants=Bottom,boots=Rockboots,hood=Hood)
class TopEli(Top): name="Eli_DryTop"; tris=30000
class BottomEli(Bottom): name="Eli_DryLegs"; tris=26000
import os
if os.environ.get("TD_FRONT")=="1":                                                         # only what he can see of it, so that it gets the whole picture
    def _back(s,P):
        from shell import arm_coord
        a=np.where(P[:,0]>0,arm_coord(s.b,P,"l")[0],arm_coord(s.b,P,"r")[0]); return (P[:,1]>np.where(P[:,2]>1.38,0.080,0.045))|((a>122)&(np.abs(P[:,0])>0.20))
    TopEli.tris,BottomEli.tris=17000,11000
    TopEli.hide=_back; BottomEli.hide=lambda s,P: (P[:,1]>0.045)|(P[:,2]<0.680)
SPEC_ELI=dict(jacket=TopEli,workpants=BottomEli)                                            # what Eli sees when he looks down at himself (blender/sump42/td_sump42_chest.py)
