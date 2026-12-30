"""Samuel Okafor for dress.py: a bottle-green cardigan that he has darned himself, buttoned over a white shirt (one garment; collar, tie, cuffs, buttons and biro
come from okafor_linen.py), grey flannel trousers that have stood in water up to the knee, and his slippers in two carrier bags of his own shop. Millimetres."""
import numpy as np
from dress import P, box, lay, arc, noise, sstep, ridge
import ana
from bus import Legs, legs, dust
WOOL=np.float32([0.0108,0.0335,0.0218]); DARN=np.float32([0.0400,0.0820,0.0480]); DARN2=np.float32([0.0560,0.0600,0.0330]); COTTON=np.float32([0.440,0.424,0.382]); FLANNEL=np.float32([0.080,0.080,0.084]); SILT=np.float32([0.120,0.098,0.072])
def knit(f,q,s,c,wale=4.1,row=3.2):
    """Knitted columns: how much of a stitch's leg is at each point (0 to 1). Each piece is knitted flat, as real ones are: its columns run along the piece's own cut,
    whichever way that lies in the atlas, so that they do not crowd together on the shoulders."""
    far=np.where(q.arm,f.al,f.z); gy,gx=np.gradient(far); k=np.hypot(gx,gy)*c.d; good=(k>0.75)&(k<1.25); piece=np.where(q.arm,2+2*(f.reg>1.5)+(np.abs(f.ro)>90),np.abs(f.ro)>90).astype(int); u,v=np.zeros_like(far),np.zeros_like(far)
    for p in range(6):
        m=piece==p; n=m&good
        if not m.any(): continue
        if p not in s.lies: s.lies[p]=float(np.arctan2(np.median(gy[n]),np.median(gx[n]))) if n.sum()>4000 else None
        a=s.lies[p]
        if a is None: a=0.0; s.lies.pop(p)
        u=np.where(m,c.mmy*np.cos(a)-c.mmx*np.sin(a),u); v=np.where(m,c.mmx*np.cos(a)+c.mmy*np.sin(a),v)
    w=u/wale; fx=w-np.floor(w)-0.5; y=v/row; fy=(y+np.abs(fx)*0.9)%1.0-0.5; return np.clip(1-((np.abs(fx)-0.24)/0.23)**2,0,1)*np.sqrt(np.clip(1-(fy/0.52)**2,0,1))
def weave(a,b,p):
    """A darn: threads over and under each other -> height 0 to 1, and which way the thread on top runs."""
    i,j=np.floor(a/p),np.floor(b/p); over=((i+j)%2)>0.5; ra=1-np.abs((a/p)%1-0.5)*2; rb=1-np.abs((b/p)%1-0.5)*2; return np.where(over,np.sqrt(np.clip(ra,0,1)),np.sqrt(np.clip(rb,0,1))),over
class Top(ana.Top):
    name="Okafor_Top"; trim=WOOL; smooth=0.030; tris=44000; V0=162.0; OVER=6.0
    def __init__(s,b,i):
        super().__init__(b,i); s.lies={}; s.zv=s.zs-s.V0; s.top=s.zs+46; n=5; a,e=s.zv-20,s.hem+30; s.btn=[a+(e-a)*k/(n-1) for k in range(n)]; s.pk=(92.0,s.zs-150.0,38.0,43.0); c,n,_=b.neck(); s.neck=np.asarray(c)*1000,np.asarray(n)
    def throat(s,f):
        """1 round the neck: there one looks down into the open collar, and the turned edge has to be the shirt's on every side of it."""
        c,n=s.neck; q=[f.x-c[0],f.y-c[1],f.z-c[2]]; h=q[0]*n[0]+q[1]*n[1]+q[2]*n[2]; r=np.sqrt(np.maximum(q[0]**2+q[1]**2+q[2]**2-h*h,0)); return sstep(115,110,r)*sstep(-50,-45,h)*sstep(70,60,h)
    def half(s,z): h=(z-s.zv)/(s.top-s.zv); return np.where(h>0,70.0*np.clip(h,0,1.5)**1.02,(z-s.zv)*0.35)
    def lip(s,f,c): m=((f.y<-4)&(f.z>s.zv+60)&(np.abs(f.x)<s.half(f.z)+3)).astype(np.float32); c.mix(np.maximum(m,s.throat(f)),COTTON*0.95,0.84)                                    # the turned edges are wool, but at the throat they are the shirt's
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; q.open=np.where(f.t&(f.y<-8),s.half(f.z)-np.abs(f.x),-far); q.card=q.open; e=-q.open*0.95
        q.vee=np.where(f.t&(f.y<-8)&(f.z>s.zv-16),np.abs(e-13.5)-13.5,far); q.mid=np.where(f.fr&(f.z<s.zv+4),np.abs(f.x)-14.0,far); q.band=np.minimum(q.vee,q.mid); q.along=np.where(q.vee<q.mid,e,f.x)       # the ribbed band round the neck and down the front
        q.hem=np.where(f.t,f.z-s.hem-50,far); q.cuff=np.where(a,(s.L-66)-f.al,far); q.pock=np.minimum(*[np.where(f.fr,box(f.x-c,f.z-(s.hem+118),55,60,9),far) for c in(98,-98)]); q.ptop=np.where(q.pock<0,(s.hem+118+60-20)-f.z,far); cx,cz,hx,hy=s.pk; q.breast=np.where(f.fr,box(f.x-cx,f.z-cz,hx,hy,6),far); q.btop=np.where(q.breast<0,(cz+hy-13)-f.z,far)
        w=arc(f.ro,f.ra,-90); q.darn=np.where(a&(f.reg<1.5),box(w-4,f.al-(s.L1+14),31,37,24),far); q.darn2=np.where(a&(f.reg>1.5),box(w+3,f.al-(s.L1+4),19,23,14),far); q.ea,q.eb=w,f.al; q.lap=np.where(f.fr&(f.z<s.zv+2),f.x+14.0,-far); return q
    def relief(s,f,mm):
        q=s.parts(f); k=sstep(1.2,-1.6,q.card); a=arc(f.ro,f.ra); h=0.6*noise(mm/48)+0.35*noise(mm/17+5); band=sstep(0.8,-0.8,q.band); rib=np.maximum(sstep(1,-1,q.hem),sstep(1,-1,q.cuff))*(1-band)
        h=h+k*(s.OVER+1.6*band+0.55*band*np.cos(q.along*2*np.pi/5.4)+lay(f,q.pock,2.4,1.6)+lay(f,q.breast,2.0,1.4)+lay(f,q.ptop*-1.0,0.8)*(q.pock<0)); h=h+k*2.2*sstep(-1.0,0.8,q.lap)*np.exp(-np.clip(q.lap,0,None)/42.0)*(q.lap>-50)
        bag=lambda x,z,w,d: np.where(f.fr,d*np.exp(-((f.x-x)/w)**2-((f.z-z)/w)**2),0); h=h+bag(98,s.hem+98,36,7.0)+bag(-98,s.hem+92,38,4.0)                                     # what is in the pockets
        return h+k*rib*0.75*np.sin(np.where(q.arm,a,f.x+f.y*0.6)*2*np.pi/7.0)+np.where(q.arm,1.2*np.exp(-((f.al-66)/3.5)**2),0)+lay(f,q.darn,0.7,3.0)+lay(f,q.darn2,0.7,3.0)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(COTTON,0.84); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/0.8)*np.sin(c.mmy*2*np.pi/0.8); c.col=COTTON*(0.93+0.08*wv+0.02*c.fine+0.02*c.mid)[...,None]; stripe=sstep(0.3,0.9,np.cos(f.x*2*np.pi/6.5)); c.col*=(1-0.035*stripe)[...,None]; c.mix(sstep(0.0,1.8,c.big+0.5*c.mid)*0.10,np.float32([0.44,0.41,0.34]))
        for d in(14.0,): c.row(np.where(f.fr,np.abs(f.x)-d,99.0),f.z,sstep(0,2,q.card),pitch=2.4,length=1.8,w=0.30)
        k=sstep(2.3,1.3,q.card); leg=knit(f,q,s,c); marl=1+0.20*c.pin+0.11*c.fine+0.08*c.mid; wool=WOOL*((0.46+0.62*leg)*marl)[...,None]; fleck=sstep(1.3,2.1,c.pin)[...,None]*0.30; wool=wool*(1-0.7*fleck)+np.float32([0.036,0.066,0.046])*0.7*fleck
        c.col=c.col*(1-k[...,None])+wool*k[...,None]; c.rough=c.rough*(1-k)+0.93*k; c.H+=k*0.60*leg; c.ao*=1-k*0.35*(1-leg)
        band=sstep(0.6,-0.6,q.band)*k; rib=np.maximum(sstep(0.6,-0.6,q.hem),sstep(0.6,-0.6,q.cuff))*k*(1-band); c.mix(rib*(0.26-0.26*np.sin(np.where(q.arm,a,f.x+f.y*0.6)*2*np.pi/7.0)),WOOL*0.42); c.mix(band*(0.30-0.30*np.cos(q.along*2*np.pi/5.4)),WOOL*0.42)
        up=sstep(0.6,-0.6,np.minimum(np.where(q.ptop<0,q.ptop,99.0),np.where(q.btop<0,q.btop,99.0))); c.mix(up*(0.24-0.24*np.sin(f.x*2*np.pi/5.2)),WOOL*0.45)
        thin=np.where(q.arm,np.exp(-(q.ea/42.0)**2-((q.eb-s.L1-6)/62.0)**2),0)+0.55*np.where(f.fr,np.exp(-((f.z-s.hem-196)/46)**2),0)*0.6; c.mix(np.clip(thin*(0.42+0.22*c.mid),0,0.6)*k,WOOL*1.75+0.016)          # worn at the elbow and where the counter's edge rubs his belly
        fz=sstep(1.35,2.3,c.fine*0.8+c.mid*0.45)*k; c.mix(fz*0.38,WOOL*1.8+0.022); c.H+=0.35*fz                                                                          # bobbles
        for d,col,p in((q.darn,DARN,2.5),(q.darn2,DARN2,2.3)):
            m=sstep(1.5,-1.5,d+1.6*c.mid); t,over=weave(q.ea+0.5*c.mid,q.eb+0.5*c.fine,p); edge=np.exp(-((d+2)/2.4)**2)*(d<50); c.mix(m,col*((0.40+0.72*t)*np.where(over,1.0,0.84)*(1+0.14*c.pin))[...,None],0.93); c.H+=m*0.75*t; c.mix(edge*(0.5+0.5*np.sin((q.ea+q.eb)*2*np.pi/3.4))*0.65,col*0.9)
        for z in s.btn: r=np.where(f.fr,np.hypot(f.x-0.8,f.z-z+1.6),99.0); c.mix(sstep(14.5,9.0,r)*0.55,WOOL*0.35); c.ao*=1-0.45*sstep(14.0,9.0,r)
        c.seams([q.card,-q.card,q.pock,q.breast,q.cuff,q.hem,np.where(np.abs(q.lap)<40,-q.lap-1.0,99.0)]); c.mix(np.exp(-(np.clip(q.card,0,None)/7.0)**2)*(1-k)*(q.card>0)*0.55,np.float32([0.16,0.16,0.14]))         # the wool's shadow on the shirt
        clean=c.col.copy(); c.wear(low=np.full(c.shape,900,np.float32),mud=0.0); c.col=c.col*(0.35+0.65*k)[...,None]+clean*(0.65-0.65*k)[...,None]; dust(c,np.where(f.t,0.10+0.75*sstep(200,30,s.zs+30-f.z),0.15+0.6*sstep(220,40,f.al))*(0.4+0.6*k),0.30)
class Flannels(Legs):
    """Grey wool, pressed on Sunday. They have stood in the cellar's water: dark to over the knee, with the line the water left."""
    name="Okafor_Trousers"; trim=FLANNEL; reach=0.250; tris=26000
    def parts(s,f): q=P(); a,q.se=legs(f,s); q.front=np.where(np.abs(f.ro)<90,np.abs(arc(f.ro,f.ra,0)),99.0); q.backc=np.where(np.abs(f.ro)>90,np.abs(180-np.abs(f.ro))*np.pi/180*f.ra,99.0); q.waist=(s.zw-40)-f.z; return q
    def relief(s,f,mm): q=s.parts(f); low=sstep(s.zc-30,s.zc-130,f.z)*sstep(s.zk-150,s.zk+40,f.z); return 0.6*noise(mm/55)+0.35*noise(mm/19+5)+0.9*np.exp(-(q.se/2.4)**2)+low*(1.6*np.exp(-(q.front/4.0)**2)+1.0*np.exp(-(q.backc/4.0)**2))+lay(f,q.waist,1.5)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(FLANNEL,0.90); tw=0.5+0.5*np.sin((c.mmx+0.8*c.mmy)*2*np.pi/0.95); c.col*=(0.88+0.18*tw+0.06*c.pin)[...,None]; c.mix(sstep(0.7,2.0,c.pin*0.9+c.fine*0.3)*0.34,np.float32([0.165,0.162,0.156])); c.mix(sstep(0.8,2.1,-c.pin*0.8+c.fine*0.4)*0.38,np.float32([0.040,0.040,0.044]))
        front=np.clip(np.cos(np.radians(f.ro)),0,1); c.mix(np.exp(-((f.z-(s.zk+10))/70)**2)*front**2*0.30,FLANNEL*1.35+0.01,0.86)
        for l,k in((q.se-3.5,f.z),(q.waist+3,a)): c.row(l,k,1.0,pitch=2.8,length=2.0,w=0.32)
        c.seams([q.waist]); w0=s.zk+34+15*np.sin(np.radians(f.ro)*2+f.reg*2.1)+17*c.big+9*c.mid; wick=20*np.clip(ridge(np.stack([a/34,f.z/160,f.reg*5],-1).reshape(-1,3)).reshape(f.z.shape),0,1)**2; d=f.z-(w0+wick); wet=sstep(9,-9,d+3*c.fine); damp=sstep(70,0,d)*(1-wet)
        c.col*=(1-0.57*wet-0.18*damp)[...,None]; c.rough=c.rough*(1-wet)+(0.64+0.05*c.mid)*wet; c.mix(np.exp(-((d-3)/3.2)**2)*(0.42+0.18*c.fine),SILT*1.25,0.93); c.mix(wet*np.clip(0.16+0.12*c.big+0.30*np.exp(-((d+110)/26)**2)*(0.6+0.4*c.mid),0,0.5),SILT*0.42)       # an older, lower line, from when he still thought that it would stop
        c.wear(low=f.z-s.lz+70,mud=0.34); dust(c,s.up(f)*(1-wet),0.30)
FILM=np.float32([0.500,0.512,0.515]); PRINT=np.float32([0.0120,0.0850,0.0420])
class Bags:
    """A thin white carrier bag of his own shop over each slipper. Where the film lies on the felt its brown tartan shows through."""
    kind="legs"; name="Okafor_Bags"; trim=FILM; tris=17000; smooth=0.008
    def __init__(s,b,i):
        from scipy.spatial import cKDTree
        s.top=i["top"]*1000; h=b.h("foot_l")*1000; k=b.h("ball_l")*1000; s.way=([k[1]-90,k[1],h[1],h[1]+70],[k[0]+6,k[0]+2,h[0]+2,h[0]-2]); s.mid=(k[1]-50+h[1]+40)/2; d=np.load("out/okafor_bags.npz",allow_pickle=True); s.kd=cKDTree(d["start"]*1000); s.off=cKDTree(np.load("out/okafor_slippers.npz")["V"]).query(d["X"])[0]*1000
    def line(s,y): return np.interp(y,*s.way)
    def cut(s,X,F,N):
        c=np.array([X[list(f)].mean(0) for f in F])*1000; n=np.array([N[list(f)].mean(0) for f in F]); return np.where((n[:,2]<-0.72)&(c[:,2]<2),8,np.where(np.abs(c[:,0])>s.line(c[:,1]),0,1))+10*(c[:,0]<0)
    def relief(s,f,mm):
        r=lambda p,o: np.clip(ridge(mm/p+o),0,1); flat=sstep(-9,-4,f.z); return (1.2*noise(mm/30+4)+2.3*r(31.0,2)**5+1.35*r(14.0,8)**4+0.55*r(6.0,15)**3)*(0.25+0.75*flat)
    def paint(s,f,c):
        sh=f.z.shape; d,j=s.kd.query(np.stack([f.x,f.y,f.z],-1).reshape(-1,3),k=3); w=1/(d+0.4)**2; near=((s.off[j]*w).sum(1)/w.sum(1)).reshape(sh); lie=np.exp(-(np.clip(near-3.0,0,None)/5.0)**2)
        c.base(FILM,0.30); c.col=FILM*np.ones(sh+(1,),np.float32); cr=np.clip(ridge(np.stack([f.x/24+2,f.y/24+2,f.z/24+2],-1).reshape(-1,3)).reshape(sh),0,1)**3; c.col*=(0.90+0.16*cr+0.03*c.mid)[...,None]; c.rough+=0.05*c.mid-0.05*cr
        x=np.abs(f.x)-s.line(f.y); a=x+np.sign(x)*np.clip(52-f.z,0,60)*0.9; b_=f.y+3*c.mid; bar=lambda u,p,o,h: sstep(0.8,-0.8,np.abs(((u+o)%p)-p/2)-h); felt=np.float32([0.190,0.098,0.046])*np.ones(sh+(1,),np.float32)          # brown, with dark bars, thin cream and red lines
        for u in(a,b_):
            k=(bar(u,38,0,8.0)*0.72)[...,None]; felt=felt*(1-k)+np.float32([0.030,0.016,0.011])*k; k=(bar(u,38,19,1.3)*0.85)[...,None]; felt=felt*(1-k)+np.float32([0.400,0.310,0.170])*k; k=(bar(u,38,9.5,1.1)*0.80)[...,None]; felt=felt*(1-k)+np.float32([0.260,0.030,0.018])*k
        welt=sstep(9,3,f.z); felt=felt*(1-welt[...,None])+np.float32([0.050,0.040,0.034])*welt[...,None]; shoe=sstep(96,74,f.z+0.16*(f.y-s.mid)*(f.y>s.mid)); c.mix(np.clip((0.50+0.37*lie)*shoe*(1-0.38*cr),0,0.86),felt,0.32); c.mix(sstep(92,120,f.z)*0.30,np.float32([0.060,0.060,0.062]))       # and higher up the dark wool of the trousers
        out=(x>0)&(f.z>8); tx=np.where(f.x>0,f.y-s.mid,s.mid-f.y); c.stamp(["OKAFOR'S","CORNER SHOP","Dalton Street, Graybridge"],[25,10.5,6.2],tx,f.z-46,out,(150,60),fg=(38,112,74))
        flat=sstep(-9,-12,f.z); c.wear(low=f.z+105,mud=0.30); film=np.clip(sstep(46,2,f.z+9*c.big+5*c.mid)*(0.30+0.16*c.mid)+0.55*flat,0,0.70); c.mix(film,SILT*np.float32([1.05,1.0,0.95]),0.56); c.mix(np.exp(-((f.z-88-6*c.big)/3.0)**2)*0.30*(0.7+0.5*c.fine),SILT*0.9,0.6); c.rough=np.clip(c.rough-0.04*lie,0.24,0.9)
SPEC=dict(buttoned=Top,flannels=Flannels,bags=Bags)
