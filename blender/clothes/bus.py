"""The three people on bus 41, for dress.py. Callum: his school's leavers' hoodie, jeans, canvas shoes. Joyce: a cardigan over her cleaner's tabard, plain trousers,
lined ankle boots. Gareth: the jacket of Graybridge Buses, grey trousers whose left shin is dark where the dash came in, black work shoes.
Clothes at the end of a long day, with the dust of a fall in a bus on what looks up. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge, Boots
import ana
GREEN=np.float32([0.0135,0.0410,0.0305]); DENIM=np.float32([0.0210,0.0330,0.0640]); OCHRE=np.float32([0.300,0.135,0.030]); WHITE=np.float32([0.52,0.50,0.46]); RUBBER=np.float32([0.40,0.375,0.325])
WOOL=np.float32([0.170,0.128,0.182]); TABARD=np.float32([0.0200,0.0520,0.1500]); BLACK=np.float32([0.0125,0.0125,0.0135]); NAVY=np.float32([0.0110,0.0150,0.0300]); GREY=np.float32([0.0440,0.0450,0.0480]); LEATHER=np.float32([0.0170,0.0160,0.0155]); DUST=np.float32([0.300,0.275,0.240])
def dust(c,up,amount):
    """Pale dust of old plaster and rock: a film where the cloth looks up, thicker in the hollows, rubbed off the ridges, with crumbs the size of sand."""
    ridge_=np.clip(-c.cav[0],0,None); hollow=np.clip(c.cav[1],0,None); k=(0.10+0.30*sstep(-1.0,1.8,c.big*0.8+c.mid*0.5)+0.10*sstep(0.2,1.8,c.mid+0.5*c.fine)+0.16*sstep(0.4,4.0,hollow))*(1-0.60*sstep(0.15,0.9,ridge_)); grit=sstep(2.35,2.95,c.pin)*0.30
    m=np.clip((k+grit)*amount*np.clip(up,0,1),0,0.75); c.col=c.col*(1-m[...,None])+DUST*(0.92+0.07*c.fine+0.05*c.mid)[...,None]*m[...,None]; c.rough=c.rough*(1-m)+0.96*m; c.H+=0.08*grit*amount
def stitch(c,d,k,m,col,pitch=3.4,w=0.55):
    """A line of thread in a colour of its own: d from the line, k along it."""
    t=sstep(w,w*0.45,np.abs(d))*(((k/pitch)%1)<0.74)*m*(1-0.35*sstep(0.6,1.7,c.fine)); c.mix(t*0.85,col,0.75); c.H+=0.20*t
def legs(f,s): return arc(f.ro,f.ra),np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra
class Torso:
    kind="top"; tab=False
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.b=b; s.yc=b.h('spine_03')[1]*1000-10; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def up(s,f): return np.where(f.t,0.12+0.88*sstep(230,30,s.zs+30-f.z)+0.25*sstep(170,20,f.z-s.hem)*f.fr,0.20+0.80*sstep(260,40,f.al))      # shoulders, upper arms, a little on the belly
class Hoodie(Torso):
    name="Callum_Top"; trim=GREEN
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; z=f.z-(s.hem+58); ax=np.abs(f.x); q.cuff=np.where(a,(s.L-64)-f.al,far); q.rib=np.where(f.t,z,far)
        w=132-0.46*np.clip(z-58,0,None); q.pock=np.where(f.fr&(z>-4),np.maximum(ax-w,z-176),far); q.slit=np.where(f.fr&(z>58)&(z<172),np.abs(ax-w),far); q.arms=np.where(a,np.abs(f.al-64),far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); return q
    def wales(s,f,q): return np.sin(np.where(q.arm,arc(f.ro,f.ra),np.radians(f.ro)*170)*2*np.pi/4.8)
    def relief(s,f,mm):
        q=s.parts(f); r=np.maximum(sstep(1,-1,q.cuff),sstep(1,-1,q.rib)); return 0.7*noise(mm/55)+0.35*noise(mm/19+5)+lay(f,q.pock,2.6,1.4)-1.0*np.exp(-(q.slit/2.0)**2)+r*0.55*s.wales(f,q)+1.2*np.exp(-(q.arms/2.6)**2)+0.8*np.exp(-(q.side/2.4)**2)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(GREEN,0.93); u=np.where(q.arm,np.radians(f.ro)*62.0,ana.girth(f)); ply=0.5+0.5*np.sin(u*2*np.pi/1.5); c.col*=(0.86+0.24*ply)[...,None]; c.mix(sstep(1.1,2.3,c.pin*0.8+c.fine*0.4)*0.28,GREEN*2.6+0.020); c.mix(sstep(1.5,2.5,c.fine*0.8+c.mid*0.4)*0.30,GREEN*1.9+0.018); c.mix(sstep(0.1,1.8,c.big+0.4*c.mid)*0.32,GREEN*1.5+0.014)
        r=np.maximum(sstep(0.6,-0.6,q.cuff),sstep(0.6,-0.6,q.rib)); c.mix(r*(0.30+0.30*s.wales(f,q)),GREEN*0.45)
        for l,k in((q.pock+3,f.x+f.z),(q.pock+9,f.x+f.z),(q.slit-6,f.z),(q.cuff-2,a),(q.rib-2,a),(q.arms-4,a),(q.side-4,f.z)): c.row(l,k,1.0-r,pitch=3.0,length=2.2,w=0.40)
        c.mix(sstep(1.0,0.5,q.slit),GREEN*0.25,0.95); c.stamp(["GRAYBRIDGE","SIXTH FORM"],[10.5,10.5],f.x-82,f.z-(s.zs-128),f.fr,(84,32),fg=(224,222,212)); c.stamp(["LEAVERS","GRAYBRIDGE SIXTH FORM"],[62,17],-f.x,f.z-(s.zs-205),f.bk,(262,112),fg=(224,222,212))
        c.seams([q.pock,q.cuff,q.rib,q.arms]); c.wear(low=np.where(q.arm,s.L-f.al+150,420.0),mud=0.25); dust(c,s.up(f),0.55)
class Legs:
    kind="legs"
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def up(s,f): return np.where(np.abs(f.ro)<120,0.30+0.70*sstep(s.zk-60,s.zk+60,f.z),0.15)      # what looks up when one sits: the thighs
class Jeans(Legs):
    name="Callum_Trousers"; trim=DENIM
    def parts(s,f):
        q=P(); a,q.se=legs(f,s); q.hem=f.z-(s.lz+17); q.waist=(s.zw-38)-f.z; back=np.abs(f.ro)>90; r=arc((f.ro+360)%360,f.ra,180); q.bag=np.where(back,np.minimum(box(r-76,f.z-(s.zc+70),58,70,9),box(r+76,f.z-(s.zc+70),58,70,9)),99.0)
        q.slash=np.where((f.z<s.zw-36)&(np.abs(f.ro)<89),np.abs(np.hypot(arc(np.abs(f.ro),f.ra,89),(f.z-(s.zw-38))/1.30)-76)-0.8,99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); hem=sstep(1,-1,q.hem); rope=0.7*np.sin((arc(f.ro,f.ra)+0.8*q.hem)*2*np.pi/11.0)*hem; return 0.7*noise(mm/50)+0.4*noise(mm/18+5)+1.5*np.exp(-(q.se/2.4)**2)+lay(f,q.bag,1.6)+lay(f,q.waist,1.8)+lay(f,q.hem,1.3)+rope-1.1*np.exp(-(np.clip(q.slash,0,None)/1.8)**2)*(q.slash<50)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(DENIM,0.92); tw=0.5+0.5*np.sin((c.mmx+0.62*c.mmy)*2*np.pi/1.15); c.mix(sstep(0.62,0.95,tw)*0.30,np.float32([0.115,0.125,0.145])); c.col*=(0.84+0.24*tw+0.06*c.pin)[...,None]; slub=sstep(1.0,2.4,c.pin*0.5+c.fine*0.7); c.mix(slub*0.22,DENIM*2.4+0.02)
        front=np.clip(np.cos(np.radians(f.ro)),0,1); thigh=np.exp(-((f.z-(s.zk+190))/150)**2)*front**2; knee=np.exp(-((f.z-(s.zk+6))/70)**2)*front**2; seat=np.exp(-((f.z-(s.zc+20))/95)**2)*np.clip(-np.cos(np.radians(f.ro)),0,1)**2; rid=sstep(0.02,0.7,np.clip(-c.cav[0],0,None)+0.08*c.fine)
        c.mix(np.clip((0.40*thigh+0.55*knee+0.34*seat)*(0.75+0.25*c.mid)+0.26*rid,0,0.80),np.float32([0.105,0.140,0.205]),0.92); wh=sstep(0.55,0.95,ridge(np.stack([(f.z-0.35*np.abs(a))/26,a/150,f.reg*7],-1).reshape(-1,3)).reshape(f.z.shape))*np.exp(-((f.z-(s.zc+10))/60)**2)*front; c.mix(np.clip(wh*0.35,0,1),np.float32([0.120,0.155,0.215]))
        e=sstep(0.8,-0.2,np.abs(q.hem+15)); c.mix(e*0.75,np.float32([0.20,0.22,0.26]))
        for d,k in((q.hem-1.2,a),(q.bag+3,f.z+a),(q.bag+8.5,f.z+a),(q.se-3.5,f.z),(q.se-9,f.z),(q.waist+3,a),(q.slash-5,f.z+a),(q.slash-10,f.z+a)): stitch(c,d,k,1.0,OCHRE)
        c.seams([q.bag,q.hem,q.waist,q.slash]); c.wear(low=f.z-s.lz+70,mud=0.55); dust(c,s.up(f),0.60)
class Shoes(Boots):
    """Low shoes under long trousers: only the front of them is ever seen."""
    def __init__(s,b,i): super().__init__(b,i); s.bx,s.by=b.h("ball_l")[0]*1000,b.h("ball_l")[1]*1000
    def tongue(s,f):
        """How far to the side of the foot's own line, and where on it the laces are."""
        return np.abs(f.x)-np.interp(f.y,[s.by,s.y],[s.bx,s.x+4]),(f.z>46)&(f.y>s.toe+84)&(f.y<s.y-6)
class CanvasShoes(Shoes):
    name="Callum_Boots"; trim=np.float32([0.020,0.020,0.021])
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0165,0.0165,0.0175]),0.90); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/1.1)*np.sin(c.mmy*2*np.pi/1.1); c.col*=(0.80+0.34*wv)[...,None]; a=arc(f.ro,f.ra); sole=sstep(0.6,-0.6,q.sole-15); cap=sstep(0.6,-0.6,q.cap-8)*(f.z<62); c.mix(cap,RUBBER*0.96,0.70); c.mix(sole,RUBBER,0.72); c.mix(sstep(1.3,0.5,np.abs(q.sole-7)),np.float32([0.018,0.018,0.020]),0.7)
        x,t=s.tongue(f); lace=sstep(0.6,-0.4,np.abs(((f.y+0.18*np.abs(x))%14)-7)-3.0)*sstep(20,18.5,np.abs(x))*t; c.mix(sstep(23,22,np.abs(x))*t*0.6,np.float32([0.012,0.012,0.013])); c.mix(lace*0.95,WHITE*0.74,0.90); c.H+=1.2*lace
        for l,k in((q.cap-10,f.x+f.z),(q.back-4,f.z),(np.where(t,np.abs(x)-27,99.0),f.y)): c.row(l,k,(1.0-sole)*(1-cap),pitch=3.0,length=2.2,w=0.40)
        c.seams([q.cap-8,q.back,q.sole-15]); sc=sstep(0.7,2.0,c.fine*0.6+c.mid*0.5)*np.maximum(sole,cap); c.mix(sc*0.55,np.float32([0.105,0.092,0.075]),0.88); c.wear(low=f.z+110,mud=0.42)
class Cardigan(ana.Top):
    name="Joyce_Top"; trim=WOOL
    def lip(s,f,c): band=(f.z>s.zs-150)&(f.y<-20)&(np.abs(f.x)<150); c.mix(band.astype(np.float32),WHITE*0.78,0.86)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(TABARD,0.80); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/0.9)*np.sin(c.mmy*2*np.pi/0.9); c.col*=(0.88+0.18*wv+0.05*c.fine)[...,None]; c.mix(sstep(0.3,1.7,c.big+0.4*c.mid)*0.25,TABARD*1.5+0.02); c.mix(sstep(1.6,1.1,np.abs(np.abs(f.x)-3.0)-1.0)*f.fr*0.0,WHITE); k=sstep(0.5,-0.5,q.card)
        for d in(9.0,): c.row(np.where(f.fr,np.abs(f.x)-d,99.0),f.z,1.0-k,pitch=2.8,length=2.0,w=0.36)
        stud=np.where(f.fr,np.hypot(f.x,((f.z-s.hem)%88)-44),99.0); c.mix(sstep(5.6,5.0,stud)*(1-k),WHITE*0.85,0.40); c.H+=1.2*sstep(6.2,4.6,stud)*(1-k)
        u=np.where(q.arm,np.radians(f.ro)*58.0,ana.girth(f)); v=np.where(q.arm,f.al,f.z+0.7*np.clip(128-np.abs(f.y-s.yc),0,128)*(f.z>s.zs-120)); wales=u/4.6; fx=wales-np.floor(wales)-0.5; y=v/3.6; fy=(y+np.abs(fx)*0.9)%1.0-0.5; leg=np.clip(1-((np.abs(fx)-0.24)/0.23)**2,0,1)*np.sqrt(np.clip(1-(fy/0.52)**2,0,1)); marl=1+0.18*c.pin+0.10*c.fine+0.07*c.mid; knit=WOOL*((0.50+0.60*leg)*marl)[...,None]; fleck=sstep(1.2,2.0,c.pin)[...,None]*0.35; knit=knit*(1-fleck)+np.float32([0.30,0.27,0.31])*fleck
        c.col=c.col*(1-k[...,None])+knit*k[...,None]; c.rough=c.rough*(1-k)+0.94*k; c.H+=k*0.62*leg; c.ao*=1-k*0.35*(1-leg); c.mix(k*sstep(1.4,2.4,c.fine*0.8+c.mid*0.4)*0.35,WOOL*1.7+0.02); rib=np.maximum(sstep(0.6,-0.6,q.hem),sstep(0.6,-0.6,q.cuff))*k; c.mix(rib*(0.25-0.25*np.sin(np.where(q.arm,a,f.x+f.y*0.6)*2*np.pi/7.5)),WOOL*0.45)
        c.row(np.where(f.fr,q.pock+3,99.0),f.x+f.z,k,pitch=4.2,length=3.0,w=0.55); b_=sstep(6.4,5.8,q.btn); c.mix(b_,np.float32([0.120,0.100,0.120]),0.40); c.stamp(["Joyce"],[12.5],f.x-104,f.z-(s.zs-136),f.fr,(56,21),bg=(232,230,224),fg=(30,42,92))
        c.seams([q.card,q.pock,q.cuff,q.hem]); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0); up=np.where(f.t,0.15+0.85*sstep(230,30,s.zs+30-f.z)+0.30*sstep(170,20,f.z-s.hem)*f.fr,0.2+0.8*sstep(260,40,f.al)); dust(c,up,0.55)
class Slacks(Legs):
    """Joyce's: black, soft, with a seam sewn down the front instead of a crease."""
    name="Joyce_Trousers"; trim=BLACK; colour=BLACK; press=1.0
    def parts(s,f): q=P(); a,q.se=legs(f,s); q.hem=f.z-(s.lz+30); q.front=np.where(np.abs(f.ro)<90,np.abs(arc(f.ro,f.ra,0)),99.0); q.backc=np.where(np.abs(f.ro)>90,np.abs(180-np.abs(f.ro))*np.pi/180*f.ra,99.0); q.waist=(s.zw-40)-f.z; return q
    def relief(s,f,mm): q=s.parts(f); low=sstep(s.zc-40,s.zc-140,f.z); return 0.55*noise(mm/60)+0.3*noise(mm/20+5)+1.0*np.exp(-(q.se/2.4)**2)+low*(1.5*np.exp(-(q.front/4.5)**2)+0.9*np.exp(-(q.backc/4.5)**2))+0.5*lay(f,q.hem,1.0)+lay(f,q.waist,1.5)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); K=s.colour; c.base(K,0.86); tw=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/1.0); c.col*=(0.90+0.16*tw+0.05*c.pin)[...,None]; heath=sstep(1.2,2.2,c.pin*0.8+c.fine*0.3); c.mix(heath*0.22,K*2.2+0.010); front=np.clip(np.cos(np.radians(f.ro)),0,1); shine=np.exp(-((f.z-(s.zk+8))/75)**2)*front**2+np.exp(-((f.z-(s.zc+25))/90)**2)*np.clip(-np.cos(np.radians(f.ro)),0,1)**2; c.mix(np.clip(0.30*shine,0,1),K*1.35+0.006,0.72)
        for l,k in((q.se-3.5,f.z),(q.hem-1,a),(q.waist+3,a)): c.row(l,k,1.0,pitch=2.8,length=2.0,w=0.32)
        s.more(f,c,q); c.seams([q.hem,q.waist]); c.wear(low=f.z-s.lz+110,mud=0.40); dust(c,s.up(f),0.62)
    def more(s,f,c,q): pass
class Uniform(Slacks):
    """Gareth's: grey, pressed once a week. The left shin is dark and stiff."""
    name="Gareth_Trousers"; trim=GREY; colour=GREY
    def more(s,f,c,q):
        z=f.z-(s.zk-150); r=np.hypot(z/(165+30*c.mid),arc(f.ro,f.ra,8)/(74+16*c.fine))+0.16*c.big; run=np.exp(-((arc(f.ro,f.ra,14)+6*c.mid)/15)**2)*(z<0); wet=np.clip(np.maximum(sstep(1.12,0.72,r),0.85*run*sstep(0.2,0.7,0.5+0.3*c.big)),0,1)*(f.reg<1.5); c.mix(wet*0.90,np.float32([0.0120,0.0040,0.0036]),0.62); c.mix(wet*sstep(0.85,0.98,1-np.abs(r-0.92)*3)*0.5,np.float32([0.020,0.008,0.007]),0.80)
class LinedBoots(Shoes):
    name="Joyce_Boots"; trim=np.float32([0.085,0.075,0.066])
    def paint(s,f,c):
        q=s.parts(f); c.base(np.float32([0.0180,0.0172,0.0172]),0.86); nap=sstep(-0.6,1.6,c.mid+0.5*c.fine); c.col*=(0.86+0.28*nap)[...,None]; sole=sstep(0.6,-0.6,q.sole-6); c.mix(sole,np.float32([0.020,0.020,0.021]),0.82); a=arc(f.ro,f.ra); zip_=np.where((f.x*np.sign(f.x)<s.x-18)&(f.z>30),np.abs(f.y-s.y+10),99.0); c.mix(sstep(4.4,3.8,zip_),np.float32([0.012,0.012,0.013]),0.7); c.mix(sstep(2.0,1.5,zip_)*(0.5+0.5*np.sign(np.sin(f.z*2*np.pi/2.4))),np.float32([0.115,0.112,0.105]),0.45)
        for l,k in((q.cap-4,f.x+f.z),(q.back-4,f.z),(zip_-8,f.z),(s.top-10-f.z,a)): c.row(l,k,1.0-sole,pitch=2.8,length=2.0,w=0.36)
        c.seams([q.cap,q.back,q.sole-6]); sc=sstep(0.9,2.0,c.fine*0.6+c.mid*0.5)*np.clip(sstep(140,30,f.z),0,1); c.mix(sc*0.45,np.float32([0.080,0.074,0.066]),0.9); c.wear(low=f.z+130,mud=0.36)
class WorkShoes(Shoes):
    name="Gareth_Boots"; trim=LEATHER
    def paint(s,f,c):
        q=s.parts(f); c.base(LEATHER,0.74); sole=sstep(0.6,-0.6,q.sole-8); a=arc(f.ro,f.ra); c.mix(sole,np.float32([0.0150,0.0150,0.0158]),0.84); x,t=s.tongue(f); lace=sstep(0.6,-0.4,np.abs(((f.y+0.12*np.abs(x))%12)-6)-1.7)*sstep(16,15,np.abs(x))*t; c.mix(lace,np.float32([0.010,0.010,0.011]),0.9); c.H+=0.9*lace; crease=np.exp(-((f.y-(s.toe+98))/17)**2)*(f.z>38)*(f.z<100); c.mix(np.clip(crease*(0.30+0.25*c.mid),0,0.6),np.float32([0.052,0.047,0.042]),0.86)
        for l,k in((q.cap-4,f.x+f.z),(q.cap-7,f.x+f.z),(q.heel-4,f.z+f.x),(q.back-4,f.z),(s.top-10-f.z,a)): c.row(l,k,1.0-sole,pitch=2.6,length=1.9,w=0.36)
        c.seams([q.cap,q.heel,q.back,q.sole-8]); sc=sstep(0.8,1.9,c.fine*0.6+c.mid*0.5)*np.clip(sstep(130,30,f.z),0,1); c.mix(sc*0.55,np.float32([0.085,0.079,0.071]),0.88); c.wear(low=f.z+130,mud=0.38)
class DriverJacket(Torso):
    name="Gareth_Top"; trim=NAVY
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; ax=np.abs(f.x); w=arc(f.ro,f.ra); q.zip=np.where(f.fr,ax,far); q.rib=np.where(f.t,f.z-(s.hem+50),far); q.cuff=np.where(a,(s.L-46)-f.al,far); q.yoke=np.where(f.t,(s.zs-112)-f.z,far); q.pipe=np.where(f.t,np.abs(f.z-(s.zs-112))-2.6,far); q.arms=np.where(a,np.abs(f.al-66),far)
        q.pock=np.where(f.fr&(np.abs(f.z-(s.hem+142))<74),np.abs((np.abs(w)-124)*0.93-(f.z-(s.hem+142))*0.36)-1.0,far); q.pen=np.where(a&(f.reg<1.5),box(arc(f.ro,f.ra,0),f.al-178,38,62,5),far); q.pzip=np.where(q.pen<0,np.abs(arc(f.ro,f.ra,0)+(f.al-178)*0.0+22)-1.0,far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra,far); return q
    def wales(s,f,q): return np.sin(np.where(q.arm,arc(f.ro,f.ra),np.radians(f.ro)*165)*2*np.pi/7.0)
    def relief(s,f,mm):
        q=s.parts(f); r=sstep(1,-1,q.rib); h=0.65*noise(mm/58)+0.3*noise(mm/20+5)+lay(f,q.yoke*-1.0,1.6,0.8)+lay(f,q.cuff,1.5)+lay(f,q.pen,2.0,1.0)+r*(0.9*s.wales(f,q)-0.8); h=h+np.where(q.zip<34,2.0*sstep(17,14,q.zip)-1.2*sstep(4.6,3.4,q.zip),0)-1.3*np.exp(-(np.clip(q.pock,0,None)/2.0)**2)*(q.pock<50)-0.9*np.exp(-(np.clip(q.pzip,0,None)/1.8)**2)*(q.pzip<50); return h+1.4*np.exp(-(q.arms/2.8)**2)+1.0*np.exp(-(q.side/2.4)**2)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(NAVY,0.84); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/1.2)*np.sin(c.mmy*2*np.pi/1.2); c.col*=(0.88+0.20*wv)[...,None]; c.mix(sstep(0.2,1.8,c.big+0.4*c.mid)*0.30,NAVY*1.6+0.010); r=sstep(0.6,-0.6,q.rib); c.mix(r*(0.35+0.25*s.wales(f,q)),NAVY*0.45,0.92); c.mix(sstep(0.6,-0.6,q.cuff),NAVY*0.70,0.88)
        c.tape(sstep(0.5,-0.2,q.pipe)); z=q.zip; c.mix(sstep(15.0,14.4,z)*0.4,NAVY*0.7,0.86); tooth=sstep(3.6,3.0,z)*(0.5+0.5*np.sign(np.sin(f.z*2*np.pi/2.6+np.where(f.x>0,np.pi,0)))); c.mix(np.where(f.fr,tooth,0),np.float32([0.060,0.060,0.063]),0.45)
        for d in(q.pock,q.pzip): c.mix(sstep(3.2,2.6,d),NAVY*0.6,0.7); c.mix(sstep(1.0,0.6,d)*(0.5+0.5*np.sign(np.sin((f.z+f.al)*2*np.pi/2.2))),np.float32([0.060,0.060,0.063]),0.45)
        for l,k in((np.where(f.fr,z-18,99.0),f.z),(np.where(f.fr,z-23,99.0),f.z),(q.pock-7,f.z+f.x),(q.yoke-4,f.x+f.y),(q.yoke-9,f.x+f.y),(q.cuff-3,a),(q.pen+3,f.al+a),(q.arms-4,a),(q.side-4,f.z),(q.rib-3,a)): c.row(l,k,1.0,pitch=2.8,length=2.0,w=0.36)
        c.seams([q.yoke,q.cuff,q.pen,q.rib,z-15,q.pock-3,q.pzip-3]); c.stamp(["GRAYBRIDGE","BUSES"],[12.5,12.5],f.x+92,f.z-(s.zs-146),f.fr,(88,36),fg=(232,196,60)); c.stamp(["GARETH","Driver"],[10.5,7.0],f.x-92,f.z-(s.zs-146),f.fr,(70,27),bg=(226,226,220),fg=(24,34,70)); c.stamp(["GRAYBRIDGE BUSES"],[30],-f.x,f.z-(s.zs-190),f.bk,(300,46),silver=True)
        c.wear(low=np.where(q.arm,s.L-f.al+130,420.0),mud=0.28); dust(c,s.up(f),0.62)
SPEC=dict(callum=dict(hoodie=Hoodie,jeans=Jeans,ankle=CanvasShoes),joyce=dict(cardigan=Cardigan,slacks=Slacks,ankle=LinedBoots),gareth=dict(driverjacket=DriverJacket,slacks=Uniform,ankle=WorkShoes))
