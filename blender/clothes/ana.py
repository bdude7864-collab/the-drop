"""Ana Kowalczyk for dress.py: a knitted cardigan open over a T-shirt (one garment), flannel pyjama trousers, thick socks, all under plaster dust. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge, lin
KNIT=np.float32([0.300,0.232,0.150]); TEE=np.float32([0.330,0.335,0.345]); PLASTER=np.float32([0.46,0.43,0.385])
def dust(s,c,f,amount,lowback=True):
    """What came down with the ceiling: a pale film where the cloth looks up as she lies (the front), thicker in the hollows, rubbed off the ridges, and crumbs the size of sand."""
    up=(0.40+0.60*np.clip(0.62-0.0050*f.y,0,1)*(np.abs(f.ro)<115)) if lowback else 1.0; ridge_=np.clip(-c.cav[0],0,None); hollow=np.clip(c.cav[1],0,None)
    k=(0.20+0.34*sstep(-1.2,1.8,c.big*0.8+c.mid*0.5)+0.10*sstep(0.2,1.8,c.mid+0.5*c.fine)+0.16*sstep(0.4,4.0,hollow))*(1-0.55*sstep(0.15,0.9,ridge_)); grit=sstep(2.25,2.75,c.pin*0.80+c.fine*0.55)*0.60; m=np.clip((k+grit)*amount*up,0,0.80)
    c.col=c.col*(1-m[...,None])+PLASTER*(0.90+0.07*c.fine+0.05*c.mid)[...,None]*m[...,None]; c.rough=c.rough*(1-m)+0.96*m; c.H+=0.10*grit*amount
def girth(f,a=182.0,b=128.0):
    """Millimetres round the trunk, measured on one ellipse for all heights: the number of stitches stays the same."""
    t=np.linspace(-np.pi,np.pi,721); L=np.concatenate([[0],np.cumsum(np.hypot(a*np.cos((t[1:]+t[:-1])/2),b*np.sin((t[1:]+t[:-1])/2))*np.diff(t))]); L-=L[360]; w=np.arctan2(np.sin(np.radians(f.ro))/a,np.cos(np.radians(f.ro))/b); return np.interp(w,t,L).astype(np.float32)
class Top:
    kind="top"; name="Ana_Top"; trim=KNIT; tab=False; collar=False
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.b=b; s.yc=b.h('spine_03')[1]*1000-10; s.L1=np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))*1000
    smooth=0.045
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)+10*(np.abs(ro)>90)).astype(int)
    def lip(s,f,c):
        """The turned edges: the shirt's own neckband in front, knit everywhere else."""
        band=(f.z>s.zs-150)&(f.y<-20)&(np.abs(f.x)<150); c.mix(band.astype(np.float32),TEE*0.92,0.90)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; h=np.clip((s.zs+20-f.z)/420,0,1.4); wid=np.where(f.x>0,34+44*h,30+52*h)+5*np.sin(f.z/38.0)+20*np.exp(-((f.z-(s.zs+30))/60)**2)
        q.open=np.where(f.fr,wid-np.abs(f.x),-far); q.card=np.where(f.fr,q.open,-far); q.band=np.where(f.fr&(q.open<0),-q.open,far); q.hem=np.where(f.t,f.z-s.hem-46,far); q.cuff=np.where(a,(s.L-62)-f.al,far); q.pock=np.minimum(*[np.where(f.fr,box(f.x-c,f.z-(s.hem+128),52,58,8),far) for c in(98,-98)]); q.btn=np.where(f.fr&(f.x>0),np.hypot(np.abs(f.x)-wid-14,((f.z-s.hem-40)%92)-46),far); return q
    def relief(s,f,mm):
        q=s.parts(f); k=sstep(1.5,-2.5,q.card); a=arc(f.ro,f.ra); rib=np.maximum(sstep(1,-1,q.hem),sstep(1,-1,q.cuff)); h=0.5*noise(mm/45)+0.3*noise(mm/16+5); h=h+k*(5.0+0.9*np.exp(-((q.band-14)/13.0)**6)+lay(f,q.pock,2.4,1.6)); h=h+k*rib*0.8*np.sin(np.where(q.arm,a,f.x+f.y*0.6)*2*np.pi/7.5); return h+np.where(q.arm,1.0*np.exp(-((f.al-66)/3.5)**2),0)+k*2.6*sstep(7.5,5.5,q.btn)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(TEE,0.90); jer=0.5+0.5*np.sin(girth(f)*2*np.pi/1.4); c.col*=(0.93+0.10*jer)[...,None]; st=np.abs(((f.z-s.zs+30)%46)-23); c.mix(sstep(6.5,6.0,st)*f.fr,np.float32([0.052,0.070,0.115]),0.90); k=sstep(0.5,-0.5,q.card)
        u=np.where(q.arm,np.radians(f.ro)*58.0,girth(f)); v=np.where(q.arm,f.al,f.z+0.7*np.clip(128-np.abs(f.y-s.yc),0,128)*(f.z>s.zs-120)); wales=u/4.6; fx=wales-np.floor(wales)-0.5; y=v/3.6; fy=(y+np.abs(fx)*0.9)%1.0-0.5; leg=np.clip(1-((np.abs(fx)-0.24)/0.23)**2,0,1)*np.sqrt(np.clip(1-(fy/0.52)**2,0,1)); marl=1+0.16*c.pin+0.10*c.fine+0.07*c.mid; knit=KNIT*((0.50+0.60*leg)*marl)[...,None]; c.col=c.col*(1-k[...,None])+knit*k[...,None]; c.rough=c.rough*(1-k)+0.94*k; c.H+=k*0.62*leg; c.ao*=1-k*0.35*(1-leg)
        rib=np.maximum(sstep(0.6,-0.6,q.hem),sstep(0.6,-0.6,q.cuff))*k; c.mix(rib*(0.25-0.25*np.sin(np.where(q.arm,a,f.x+f.y*0.6)*2*np.pi/7.5)),KNIT*0.45); c.row(np.where(f.fr,q.pock+3,99.0),f.x+f.z,k,pitch=4.2,length=3.0,w=0.55); b_=sstep(6.4,5.8,q.btn); c.mix(b_,np.float32([0.060,0.034,0.020]),0.42); c.mix(sstep(1.4,1.0,np.abs(np.hypot(q.btn-2.2,0))-0.2)*b_,np.float32([0.020,0.012,0.008]),0.5); c.seams([q.card,q.pock,q.cuff,q.hem]); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0); dust(s,c,f,0.85)
class Pyjama:
    kind="legs"; name="Ana_Trousers"; reach=0.115; tris=22000; trim=np.float32([0.05,0.06,0.10])
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f): q=P(); q.hem=f.z-(s.lz+24); q.se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; return q
    def relief(s,f,mm): q=s.parts(f); return 0.8*noise(mm/45)+0.45*noise(mm/17+5)+1.2*np.exp(-(q.se/2.6)**2)+lay(f,q.hem,1.2)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(np.float32([0.245,0.040,0.042]),0.93); tw=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/1.6)
        def bars(u,w): return sstep(0.5,-0.5,np.abs(((u+w*5)%84)-42)-15),sstep(0.4,-0.4,np.abs(((u)%84)-42)-1.6),sstep(0.4,-0.4,np.abs(((u+21)%84)-42)-2.6)
        n1,w1,y1=bars(a,0); n2,w2,y2=bars(f.z,0); navy=np.float32([0.026,0.036,0.092]); white=np.float32([0.52,0.50,0.46]); och=np.float32([0.36,0.20,0.045]); c.mix(n1*(0.42+0.30*tw),navy); c.mix(n2*(0.72-0.30*tw),navy); c.mix(w1*(0.35+0.35*tw),white); c.mix(w2*(0.70-0.35*tw),white); c.mix(y1*(0.30+0.30*tw),och); c.mix(y2*(0.60-0.30*tw),och); c.col*=(0.90+0.12*tw+0.05*c.fine)[...,None]; fade=sstep(0.0,1.8,c.big+0.5*c.mid); c.col=c.col*(1-0.16*fade[...,None])+0.028*fade[...,None]
        for l,k in((q.hem-2,a),(q.se-5,f.z)): c.row(l,k,1.0,pitch=3.0,length=2.2,w=0.36)
        c.seams([q.hem]); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0); dust(s,c,f,0.95)
class Socks:
    kind="legs"; name="Ana_Socks"; tris=6500; trim=np.float32([0.20,0.20,0.20])
    def __init__(s,b,i): s.top=i["top"]*1000; s.y=b.h("foot_l")[1]*1000
    def panel(s,reg,al,ro): return np.where(al<30,8,np.where(np.abs(ro)<90,0,1))+10*np.where(reg<1.5,0,1)
    def relief(s,f,mm): return 0.6*noise(mm/22)+0.3*noise(mm/9+3)
    def paint(s,f,c): c.base(np.float32([0.215,0.210,0.205]),0.95); x=c.mmx/3.2; fx=x-np.floor(x)-0.5; leg=np.clip(1-(np.abs(fx)/0.5)**2,0,1); c.col*=((0.62+0.45*leg)*(1+0.14*c.pin))[...,None]; c.H+=0.5*leg; r=np.float32([0.20,0.028,0.022]); [c.mix(sstep(0.5,-0.5,np.abs(f.z-z)-4.0),r,0.95) for z in(s.top-22,s.top-38)]; c.mix(sstep(6,-6,f.y-(s.y-112))*0.9,r*0.9,0.95); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0); dust(s,c,f,0.8,False)
