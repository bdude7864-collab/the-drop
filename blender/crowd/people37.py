"""The eight at Mr Okafor's stall, for crowd.py: who they are, how they stand, what they carry. A woman of about sixty and a man of about thirty-five stand nearest and say a sentence each.
python3 people37.py AB | CD | EF | GH [preview]"""
import sys, numpy as np
sys.path.insert(0,"/home/claude/work/crowd")
from crowd import *
d3=lambda v: nrm(np.array(v,float)); C3=lambda *c: np.float32(c)
FIST=[(58,72,42),(60,74,42),(62,76,42),(64,76,42),(0.46,0.78,0.36,22,24)]; SOFT=[(20,28,16),(24,32,18),(28,36,20),(32,38,20),(6,12,12)]; SPREAD=[(8,14,10),(9,14,10),(11,16,11),(14,20,12),(0.55,0.35,0.60,6,8)]; PHONE=[(20,34,20),(24,40,22),(26,42,22),(30,44,22),(0.62,0.62,0.45,8,10)]
# ---- where the arms go: -> wrist, elbow, fingers, palm, their bends
def pocket(s,sd,S,G,T,reach,z=0.0,x=0.0,y=0.0): sg=1 if sd=="l" else -1; C,at=G["spine_01"],T["spine_01"]; return C@np.array([sg*(0.170+x)*s.k,-0.085*s.k+y,(0.952+z)*s.k])+at,d3([sg*0.62,0.84,-0.05]),C@d3([-sg*0.42,-0.20,-0.88]),C@d3([-sg*0.88,0.44,0.0]),s.I.POCKET
def hanging(s,sd,S,G,T,reach,out=0.15,fwd=-0.02,fingers=FIST): sg=1 if sd=="l" else -1; return S+d3([sg*out,fwd,-0.985])*reach*0.985,d3([sg*0.55,0.80,-0.10]),d3([-sg*0.02,-0.12,-0.99]),d3([-sg*0.93,0.12,0.0]),fingers
def at_throat(s,sd,S,G,T,reach): sg=1 if sd=="l" else -1; C,at=G["spine_05"],T["spine_05"]; z=s.H("neck_01")[2]; return C@np.array([sg*0.070,-0.178,z-0.098])+at,d3([sg*0.62,0.10,-0.78]),C@d3([-sg*0.72,0.10,0.68]),C@d3([-sg*0.05,0.97,-0.10]),SOFT
def upright(s,sd,S,G,T,reach,x=0.150,y=-0.235,z=1.210,lean=(0.0,0.05,0.99)):
    sg=1 if sd=="l" else -1; C,at=G["spine_04"],T["spine_04"]; m=d3([sg*lean[0],lean[1],lean[2]]); F=d3([-sg*0.80,-0.56,0.0]); F=d3(F-(F@m)*m); P=np.cross(m,F); P=P if P[1]>0 else -P; c=C@np.array([sg*x,y,z*s.k])+at; return c-F*0.078-P*0.031,d3([sg*0.55,0.42,-0.74]),F,P,FIST
def filming(s,sd,S,G,T,reach): sg=1 if sd=="l" else -1; C,at=G["spine_05"],T["spine_05"]; z=eye_level(s)[2]; return C@np.array([sg*0.050,-0.330,z-0.135])+at,d3([sg*0.66,0.05,-0.75]),d3([-sg*0.10,-0.22,0.96]),d3([-sg*0.10,0.96,0.24]),PHONE
def on_cane(s,sd,S,G,T,reach): sg=1 if sd=="l" else -1; C,at=G["spine_01"],T["spine_01"]; return C@np.array([sg*0.050,-0.262,(0.965 if sd=="r" else 0.992)*s.k])+at,d3([sg*0.72,0.52,-0.46]),d3([-sg*0.52,-0.78,-0.34]),d3([-sg*0.06,-0.30,-0.95]),SOFT
def both(l,r): return lambda s,sd,S,G,T,reach: (l if sd=="l" else r)(s,sd,S,G,T,reach)
# ---- what things are made of: a -> colour, height in mm, roughness
def wool(c,ribs=74,band=0.044,dark=1.0,stripe=None):
    def f(a):
        p,az=a["p"],a["az"]; h=a.get("h",p[:,2]); inb=h<band; k=np.sin(az*(ribs if ribs else 60)); st=np.sin(p[:,2]*2*np.pi/0.0052+np.sign(k)*0.9); n=noise(p*1000/9); n2=noise(p*1000/1.6+3); col=np.float32(c)[None]*(0.80+0.20*k+0.10*st*(~inb)+0.10*n+0.12*n2)[:,None]
        if stripe is not None: w=(ss(0.062,0.064,h)*ss(0.080,0.078,h)+ss(0.088,0.090,h)*ss(0.094,0.092,h))[:,None]; col=col*(1-w)+np.float32(stripe)[None]*(0.85+0.2*n2)[:,None]*w
        return np.maximum(col,0.002)*dark,0.9*k*np.where(inb,1.0,0.7)+0.35*st*(~inb)+0.25*n2,np.full(len(p),0.95)
    return f
def nylon(c,seam=True):
    def f(a):
        p=a["p"]; n=noise(p*1000/60); n2=noise(p*1000/12+5); r=np.clip(ridge(p*1000/26+9),0,1)**5; col=np.float32(c)[None]*(1+0.06*n+0.05*n2-0.10*r)[:,None]; e=np.exp(-(np.abs(p[:,0])*1000/1.3)**2) if seam else 0*n; return np.maximum(col*(1-0.35*e)[:,None],0.002),0.5*n+0.35*n2+0.5*r+0.8*np.exp(-(np.abs(p[:,0])*1000/3.0)**2)*seam,np.full(len(p),0.58)+0.04*n2
    return f
def strands(c,grey=0.0,rough=0.50):
    def f(a):
        x,y,r=a["x"]*1000,a["y"]*1000,a["r"]; n1=noise(np.column_stack([x/0.45+r*97,y/60,r*31])); n2=noise(np.column_stack([x/1.7+r*53,y/90,r*11+4])); g=ss(0.35,1.3,n2+0.8*n1)*grey; col=np.float32(c)[None]*(1+0.40*n1+0.45*n2+0.5*(r-0.5))[:,None]; col=col*(1-g)[:,None]+np.float32([0.34,0.33,0.31])[None]*g[:,None]; dk=0.45+0.55*ss(0,22,y); return np.maximum(col*dk[:,None],0.002),0.25*n1+0.35*n2,np.full(len(x),rough)
    return f
def shorn(c,grey=0.0):
    """Short hair on a head: it grows from the crown down and forwards."""
    def f(a):
        p,az,h=a["p"]*1000,a["az"],a["h"]; r=np.hypot(p[:,0],p[:,1]); u=az*75; n1=noise(np.column_stack([u/0.9,p[:,2]/14,r/20])); n2=noise(np.column_stack([u/2.6+7,p[:,2]/30,r/40])); g=ss(0.2,1.2,n1+0.4*n2)*grey; col=np.float32(c)[None]*(1+0.42*n1+0.30*n2)[:,None]; col=col*(1-g[:,None])+np.float32([0.42,0.41,0.39])[None]*g[:,None]; return np.maximum(col,0.002),0.6*n1+0.5*n2,np.full(len(p),0.66)
    return f
def mane(c,grey=0.0,wet=0.0):
    """Hair combed downwards, seen as a surface: strands, clumps, a sheen that breaks."""
    def f(a):
        u,y=a["az"]*95,a["y"]*1000; n1=noise(np.column_stack([u/0.55,y/70,0*u])); n2=noise(np.column_stack([u/2.1+7,y/110,0*u+3])); n3=noise(np.column_stack([u/8.0+3,y/160,0*u+9])); g=ss(0.0,1.3,n1+0.6*n2)*grey; col=np.float32(c)[None]*(1+0.42*n1+0.36*n2+0.18*n3)[:,None]; col=col*(1-g[:,None])+np.float32([0.44,0.43,0.41])[None]*g[:,None]; dk=1-0.55*ss(0.35,1.1,-n2-0.5*n1); return np.maximum(col*dk[:,None],0.002),0.55*n1+0.9*n2+0.8*n3,np.full(len(u),0.55-0.12*wet)+0.05*n1
    return f
def tweed(c,d_):
    def f(a): p=a["p"]*1000; z=np.sign(np.sin(p[:,0]*2*np.pi/11.0)); w=0.5+0.5*np.sin((p[:,1]+p[:,2]+z*p[:,0]*1.0)*2*np.pi/3.4); n=noise(p/1.8); m=noise(p/30); col=np.float32(c)[None]*w[:,None]+np.float32(d_)[None]*(1-w)[:,None]; return np.maximum(col*(1+0.22*n+0.08*m)[:,None],0.002),0.25*w+0.25*n+0.5*m,np.full(len(p),0.95)
    return f
def quilt(c): return lambda a: (np.maximum(np.float32(c)[None]*(1-0.45*np.exp(-((np.abs(((a["q"]/0.062)%1)-0.5)-0.5)/0.03)**2)*(a["q"]!=0.031)+0.06*noise(a["p"]*1000/18))[:,None],0.002),-0.9*np.exp(-((np.abs(((a["q"]/0.062)%1)-0.5)-0.5)/0.035)**2)+0.5*noise(a["p"]*1000/9),np.full(len(a["q"]),0.52))
def furry(c): return lambda a: (np.maximum(np.float32(c)[None]*(0.75+0.35*noise(a["p"]*np.array([700,700,220]))+0.2*noise(a["p"]*1000/6))[:,None],0.002),1.2*noise(a["p"]*np.array([700,700,220])),np.full(len(a["p"]),0.95))
rubber=lambda c: (lambda a: (np.maximum(np.float32(c)[None]*(1+0.08*noise(a["p"]*1000/20))[:,None],0.002),0.3*noise(a["p"]*1000/12),np.full(len(a["p"]),0.42)))
def plastic(c,stripe=None,lo=0.40,hi=0.62):
    def f(a):
        p,h=a["p"],a["h"]; n=noise(p*1000/34); r=np.clip(ridge(p*1000/30+3),0,1)**4; n2=noise(p*1000/7+2); col=np.float32(c)[None]*(1+0.06*n)[:,None]
        if stripe is not None: w=(ss(lo-0.01,lo,h)*ss(hi+0.01,hi,h))[:,None]; col=col*(1-w)+np.float32(stripe)[None]*w
        return np.maximum(col*(1-0.12*r)[:,None],0.002),1.2*n+1.6*r+0.4*n2,np.full(len(p),0.34)+0.05*n2
    return f
def gloves(c): return lambda a: (np.maximum(np.float32(c)[None]*(1+0.20*noise(a["p"]*1000/2.0)+0.12*noise(a["p"]*1000/11))[:,None],0.002),0.4*noise(a["p"]*1000/2.0),np.full(len(a["p"]),0.92))
def bare(c): return lambda a: (np.maximum(np.float32(c)[None]*(1+0.07*noise(a["p"]*1000/9)+0.05*noise(a["p"]*1000/2.5))[:,None]*(np.float32([1.0,0.86,0.82])[None]**(0.5+0.5*noise(a["p"]*1000/16))[:,None]),0.002),0.15*noise(a["p"]*1000/3.0),np.full(len(a["p"]),0.50))
metal=lambda a: (np.full((len(a["p"]),3),0.09,np.float32),0*a["p"][:,0],np.full(len(a["p"]),0.38))
def canopy(c,edge=None):
    def f(a):
        g,r=a["g"],a["r"]; se=np.abs(np.sin(g*4)); e=np.exp(-(se/0.035)**2)*ss(0.02,0.10,r); n=noise(a["p"]*1000/40); col=np.float32(c)[None]*(1+0.06*n)[:,None]*(1-0.35*e)[:,None]; dr=ss(1.5,2.1,noise(a["p"]*1000/4.0))*0.3
        if edge is not None: w=ss(0.86,0.88,r)[:,None]; col=col*(1-w)+np.float32(edge)[None]*w
        return np.maximum(col*(1-0.3*dr)[:,None],0.002),0.6*e+0.5*dr+0.2*n,np.full(len(g),0.40)-0.08*dr
    return f
def face(s,brow=(0.020,0.013,0.009),thick=1.0,beard=None,much=0.0,tone=(1.0,1.0,1.0),lash=1.0,lips=None,hair=None,hairline=(0.050,-0.060),age=0.0):
    """What the wardrobe's hair does on the cast is painted here: brows, lids, a beard."""
    def f(a,c,o):
        xe,ye,ze=s.eyem; zm=ze-0.066
        p=a["p"]; x,y,z=np.abs(p[:,0]),p[:,1],p[:,2]; fr=ss(ye+0.045,ye+0.015,y); c=c*np.float32(tone)[None]; m1=noise(p*1000/1.1); m2=noise(p*np.array([1000/2.2,1000/2.2,1000/0.7]))
        u=(x-0.010)/0.048; zb=ze+0.0185+0.0075*np.sin(np.clip(u,0,1)*np.pi*0.75)-0.004*np.clip(u-0.7,0,1); w=(0.0046*(1-0.62*np.clip(u,0,1)))*thick; b_=np.exp(-((z-zb)/w)**2)*ss(-0.05,0.10,u)*ss(1.04,0.86,u)*fr*np.clip(0.80+0.35*m2,0,1); c=c*(1-0.88*b_[:,None])+np.float32(brow)[None]*0.88*b_[:,None]
        dd=np.linalg.norm((p*np.array([1,1,1])-np.stack([np.sign(p[:,0])*xe,np.full(len(p),ye),np.full(len(p),ze)],1)),axis=1)*1000; li=ss(15.2,13.4,dd)*fr*0.75*lash; c=c*(1-li[:,None])+np.float32([0.030,0.018,0.014])[None]*li[:,None]; c=c*(1-0.16*np.exp(-(((z-(ze-0.017))/0.009)**2+((x-xe)/0.017)**2))*fr)[:,None]
        for (x0,z0,x1,z1,wd,am) in ((0.017,-0.040,0.030,-0.068,0.0017,0.42),(0.030,-0.070,0.033,-0.088,0.0020,0.25),(0.008,-0.014,0.024,-0.027,0.0018,0.35),(xe+0.021,0.004,xe+0.033,0.010,0.0010,0.30),(xe+0.021,-0.002,xe+0.034,-0.004,0.0010,0.30)):          # the lines of the years
            t=np.clip(((x-x0)*(x1-x0)+(z-ze-z0)*(z1-z0))/((x1-x0)**2+(z1-z0)**2),0,1); c=c*(1-age*am*np.exp(-(((x-x0-t*(x1-x0))**2+(z-ze-z0-t*(z1-z0))**2)/wd**2))*fr)[:,None]
        if lips is not None: li=np.exp(-(((z-zm)/0.0075)**4+(x/0.024)**4))*fr*0.55; c=c*(1-li[:,None])+np.float32(lips)[None]*li[:,None]
        ear=ye+0.088; nz_=np.clip(0.86+0.10*m1+0.08*m2,0,1.1)
        if hair is not None:                                                             # what a hat leaves of short hair: the temples, behind the ears, the nape
            q=ss(ear-0.030,ear-0.018,y)*ss(ze-0.030,ze-0.004,z)*ss(ear+0.004,ear-0.004,y); q=np.maximum(q,ss(ear+0.006,ear+0.020,y)*ss(ze+hairline[1]-0.010+0.10*np.clip(ear+0.055-y,0,1),ze+hairline[1]+0.012+0.10*np.clip(ear+0.055-y,0,1),z)); q=np.maximum(q,ss(ze+hairline[0]-0.004,ze+hairline[0]+0.006,z)); k=np.clip(q*nz_,0,0.96); c=c*(1-k[:,None])+np.float32(hair)[None]*(1+0.30*m1+0.25*m2)[:,None]*k[:,None]; o=o.copy(); o[:,1]=o[:,1]*(1-k)+0.70*k
        if beard is not None:                                                            # from before the ear down the jaw, over chin and lip
            t=np.clip((y-ye-0.012)/0.060,0,1); line=ze-0.060+0.004*np.sin(t*3)-0.004*np.exp(-((t-0.35)/0.25)**2)+0.054*ss(0.72,1.0,t); lip=ss(zm+0.021,zm+0.015,z)*ss(zm+0.003,zm+0.008,z)*ss(0.036,0.027,x)*fr; q=np.maximum(ss(line+0.009,line-0.009,z),lip)*ss(ze-0.150,ze-0.122,z+0.35*np.clip(y-ye-0.01,0,0.1))*ss(ear-0.006,ear-0.018,y); lp=np.exp(-(((z-zm)/0.0085)**4+(x/0.025)**4))*fr; q=q*(1-lp)*(1-0.45*np.exp(-(((z-(zm+0.012))/0.006)**2+(x/0.006)**2))*fr); k=np.clip(q*nz_*much,0,0.93); c=c*(1-k[:,None])+np.float32(beard)[None]*(1+0.30*m1+0.20*m2)[:,None]*k[:,None]; o=o.copy(); o[:,1]=o[:,1]*(1-k)+0.72*k
        return np.maximum(c,0.002),o
    return f
def scarf(s,c,mask=0.0,thick=1.0,tris=520,seed=6,end=True):
    """Wound once round the neck, one end down in front."""
    n1=s.H("neck_01"); cN=n1+np.array([0,-0.010,0.042]); nn=nrm(np.array([0,-0.30,1.0])); g=np.linspace(0,2*np.pi,41); t=np.linspace(0,2*np.pi,15); a_=np.cross(nn,Y_); a_=nrm(a_); b_=np.cross(nn,a_); R=[]
    for q in t:
        rr=0.084+0.024*thick*np.cos(q); zz=0.040*thick*np.sin(q); w=noise(np.column_stack([np.cos(g)*60,np.sin(g)*60,np.full(41,q*22)])/16+seed)*0.0065+0.0045*np.sin(4*q+3*np.sin(g*2)+g); R.append(cN+(rr+w*np.cos(q)+0.012*np.clip(-np.sin(g),0,1))[:,None]*(np.cos(g)[:,None]*a_+np.sin(g)[:,None]*b_)+(zz+w*np.sin(q))[:,None]*nn)
    R=np.array(R); V,T,U=grid(R,np.stack(np.meshgrid(g*0.085,t*0.03),-1)); cc=cN+np.stack([(np.cos(g)[:,None]*a_+np.sin(g)[:,None]*b_)*0.084]*15).reshape(-1,3); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); fl=(n*(V[T].mean(1)-cc[T].mean(1))).sum()<0; T,U=(T[:,::-1],U[:,::-1]) if fl else (T,U); P=s.bone("neck_01",V); P=tuck(s,P) if not end else P; az=np.tile(g,15); s.add(P,T,U,wool(c,ribs=46,band=-9),tris=tris,mask=mask,A=dict(p=V,az=az),name="scarf")
    if end:
        B=tree(np.vstack([p["V"] for p in s.parts]),np.vstack([p["T"]+k for p,k in zip(s.parts,np.cumsum([0]+[len(p["V"]) for p in s.parts]))])); top=s.bone("neck_01",(cN+np.array([0.030,-0.088,-0.022]))[None])[0]; R=[]; ws=np.linspace(-1,1,5)
        for k,z in enumerate(np.linspace(0,0.24,9)):
            row=[]
            for u in ws: q=top+np.array([0.050*u+0.010*np.sin(z*20),0,-z]); h=B.ray_cast(vec([q[0],-0.8,q[2]]),vec([0,1,0]),1.2); y=h[0][1] if h[0] is not None else top[1]; row.append([q[0],min(y,top[1]+0.05)-0.010-0.004*np.cos(u*7+z*30),q[2]])
            R.append(row)
        R=np.array(R); R[:,:,1]=cv2.GaussianBlur(R[:,:,1].astype(np.float32),(0,0),1.2); V,T,U=grid(R,np.stack(np.meshgrid(ws*0.05,np.linspace(0,0.24,9)),-1)); n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); fl=n[:,1].sum()>0; T,U=(T[:,::-1],U[:,::-1]) if fl else (T,U); s.add(V,T,U,wool(c,ribs=0,band=-9),mask=mask,A=dict(p=V,az=V[:,0]*14),name="scarf")
def phone(s,sd):
    H=s.H; h=H("hand_"+sd); c,t,pl,fw=fist(s,sd,0.105,0.030); u=fw; n=pl; r=np.cross(u,n); a,b_,e=0.0375,0.0775,0.0042; P=np.array([[x*a,y*b_,z*e] for z in(-1,1) for y in(-1,1) for x in(-1,1)]); V=c+P[:,:1]*r+P[:,1:2]*u+P[:,2:]*n; F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; T=outward(V,triq(F),c); VV=V[T].reshape(-1,3); T2=np.arange(len(VV)).reshape(-1,3); L=np.stack([(VV-c)@r,(VV-c)@u,(VV-c)@n],1); f=np.abs(L.reshape(-1,3,3)).min(1).argmax(1); U=np.zeros((len(T2),3,2)); 
    for i in range(len(T2)): k=[q for q in range(3) if q!=f[i]]; U[i]=L[3*i:3*i+3][:,k]+[f[i]*0.2,0]
    def pt(a_): x=a_["lx"]; sc=(a_["lz"]>0.003); col=np.where(sc[:,None],np.float32([0.42,0.50,0.58])[None],np.float32([0.012,0.012,0.014])[None]); return col.astype(np.float32),0*x,np.full(len(x),0.25)
    s.add(VV,T2,U,pt,A=dict(lx=L[:,0],ly=L[:,1],lz=L[:,2],p=VV),name="phone",boost=0.8)
# ------------------------------------------------ the people
def A():
    """About sixty, on her way home from the shops: a plum-coloured winter coat, a knitted hat, grey hair under it; one hand holds the coat closed at her throat."""
    s=Person("A","Joyce",turn={"spine_04":(2.5,0,0),"spine_02":(1.0,1.2,0)},arms=both(at_throat,lambda s,sd,S,G,T,r: hanging(s,sd,S,G,T,r,0.13)),look=(6.0,-9.0)); s.wear("story_a_overcoat",4000,mask=1.0); s.wear("joyce_slacks",700,tint=C3(0.020,0.019,0.021)); s.wear("joyce_ankle",800,dark=0.8)
    s.head({"Joyce":0.52,"Ana":0.28,"Ruiz":0.20},"Joyce",2300,face(s,(0.10,0.088,0.076),0.9,age=1.0,lips=(0.26,0.075,0.070),hair=(0.24,0.232,0.22))); s.hands("lr",gloves((0.030,0.030,0.036)),380); scarf(s,(0.23,0.20,0.15),thick=1.0,end=False); cap(s,wool((0.30,0.27,0.21),band=0.040),pom=0.0,rim=0.036,slope=0.26,tris=760,mask=0.0); bob(s,mane((0.150,0.143,0.134),0.42),length=0.062,off=0.0070,az=(52,308),top=0.056,tris=820,curl=0.012,part=0.0030); bag(s,"r",plastic((0.52,0.50,0.46),(0.030,0.10,0.055),0.38,0.60)); return s
def B():
    """About thirty-five, from work: a dark field jacket, a watch cap, a short beard, both hands deep in his pockets."""
    s=Person("B","Looter",turn={"spine_03":(2.0,0,0),"clavicle_l":(0,-4,0),"clavicle_r":(0,4,0)},arms=both(pocket,pocket),look=(-5.0,-8.0),t=3.0); level_hem(s.wear("looter_fieldjacket",5100,tint=C3(0.034,0.040,0.052),mask=1.0)); s.wear("looter_cargo",1300,tint=C3(0.026,0.025,0.026)); s.wear("looter_boots",800,dark=0.8)
    s.head({"Looter":0.30,"Callum":0.42,"Eli":0.28},"Callum",2300,face(s,(0.016,0.010,0.007),1.55,beard=(0.026,0.016,0.011),much=0.95,hair=(0.022,0.014,0.010))); s.hands("lr",bare((0.40,0.235,0.170)),300); scarf(s,(0.055,0.060,0.070),thick=0.85,end=False); cap(s,wool((0.040,0.046,0.060),band=0.046),rim=0.034,slope=0.20,slouch=0.012,tris=760,mask=1.0); return s
def C():
    """About thirty, in a mustard rain jacket with its hood up, films the telly with her phone."""
    s=Person("C","Hana",turn={"spine_04":(-1.0,0,2.0)},arms=both(lambda *a: pocket(*a),filming),look=(-3.0,-6.0),t=5.0,feet=dict(l=(0.085,-0.055,6,0.06),r=(-0.100,0.050,20,0.16))); s.wear("hana_newsjacket",5300,tint=C3(0.330,0.170,0.018),mask=1.0,parts=[0,1,2,3,4]); s.wear("priya_fieldpants",1600,tint=C3(0.017,0.023,0.040)); s.wear("priya_ankle",800,dark=0.7); s.wear("hana_jumper",240,tint=C3(0.050,0.048,0.052))
    s.head({"Lena":0.30,"Ana":0.45,"Hana":0.25},"Ana",1500,face(s,(0.060,0.034,0.018),0.9,lips=(0.30,0.080,0.075),hair=(0.055,0.030,0.016),hairline=(0.048,-0.060))); s.hands("lr",bare((0.44,0.265,0.195)),420); hood(s,nylon((0.330,0.170,0.018)),tris=1100,mask=1.0); phone(s,"r"); return s
def D():
    """About fifty, a brown jacket, grey hair cut short, holds an umbrella; whose turn it is to cook has to wait."""
    s=Person("D","Gareth",turn={"spine_03":(1.0,0,-3.0)},arms=both(pocket,lambda s,sd,S,G,T,r: upright(s,sd,S,G,T,r,x=0.135,y=-0.225,z=1.225,lean=(0.10,0.12,0.98))),look=(8.0,-9.0),t=8.0,feet=dict(l=(0.120,0.030,16,0.12),r=(-0.110,-0.040,9,0.08))); s.wear("gareth_driverjacket",5000,tint=C3(0.072,0.045,0.028),mask=1.0,plain=True); s.wear("gareth_slacks",1700,tint=C3(0.040,0.041,0.045)); s.wear("gareth_ankle",700)
    s.head({"Gareth":0.30,"Hale":0.35,"Okafor":0.10,"Theo":0.25},"Hale",1500,face(s,(0.10,0.085,0.070),1.1,age=0.8,beard=(0.17,0.150,0.130),much=0.30,hair=(0.17,0.160,0.148))); s.hands("lr",bare((0.42,0.245,0.180)),360); crop(s,shorn((0.165,0.155,0.145),0.55),line=((0,0.073),(25,0.070),(40,0.060),(56,0.040),(72,0.006),(92,0.020),(112,0.012),(132,-0.022),(158,-0.056),(180,-0.062))); scarf(s,(0.10,0.030,0.028),thick=0.85,end=False); umbrella(s,"r",canopy((0.014,0.016,0.024)),metal,R=0.52,shaft=0.70); return s
def E_():
    """Eighteen or so, a hooded sweater, the hood up against the rain, a rucksack, hands in his pockets, his weight on one leg."""
    s=Person("E","Callum",turn={"spine_04":(4.0,0,0),"spine_05":(3.0,0,0),"spine_02":(0,-1.5,0),"clavicle_l":(0,-5,3),"clavicle_r":(0,5,-3)},arms=both(lambda *a: pocket(*a,z=-0.030,x=0.006),lambda *a: pocket(*a,z=-0.030,x=0.006)),look=(4.0,-11.0),t=2.0,feet=dict(l=(0.120,-0.075,22,0.20),r=(-0.085,0.040,8,0.05))); s.wear("callum_hoodie",3000,tint=C3(0.060,0.072,0.052),mask=1.0); s.wear("callum_jeans",1300,dark=0.75); s.wear("callum_ankle",700); s.wear("looter_pack",1300,tint=C3(0.030,0.034,0.060))
    s.head({"Callum":0.25,"Moss":0.45,"Eli":0.30},"Moss",1300,face(s,(0.030,0.018,0.011),1.0,hair=(0.040,0.024,0.014))); s.hands("lr",bare((0.42,0.25,0.185)),280); hood(s,wool((0.060,0.072,0.052),ribs=0,band=-9),tris=1100,mask=1.0,room=0.022,brim=0.022,wide=0.084,up=0.096); return s
def F():
    """About forty, on the way from work: a dark waxed jacket, a big scarf, long hair, a red umbrella and what there is for supper."""
    s=Person("F","Lena",turn={"spine_03":(0,0,3.0)},arms=both(lambda s,sd,S,G,T,r: hanging(s,sd,S,G,T,r,0.14),lambda s,sd,S,G,T,r: upright(s,sd,S,G,T,r,x=0.130,y=-0.220,z=1.215,lean=(0.14,0.10,0.98))),look=(-7.0,-8.0),t=4.0,feet=dict(l=(0.090,0.045,18,0.12),r=(-0.095,-0.045,7,0.06))); s.wear("lena_waxed",3000,tint=C3(0.022,0.026,0.030),mask=1.0); s.wear("lena_jumper",260); s.wear("lena_tucked",900,tint=C3(0.022,0.028,0.045)); s.wear("lena_boots",700,tint=C3(0.085,0.012,0.012))
    s.head({"Ruiz":0.35,"Ana":0.40,"Lena":0.25},"Ruiz",1400,face(s,(0.075,0.045,0.025),0.95,lips=(0.30,0.070,0.065),hair=(0.115,0.066,0.032),hairline=(0.050,-0.060))); s.hands("lr",gloves((0.040,0.026,0.020)),340); crop(s,shorn((0.115,0.066,0.032)),tris=420,off=0.008); scarf(s,(0.16,0.15,0.17),thick=1.15,end=True,tris=440); bob(s,mane((0.120,0.069,0.034)),length=0.235,off=0.013,az=(66,294),top=0.050,tris=1050,curl=0.004,part=0.007); umbrella(s,"r",canopy((0.170,0.012,0.014),(0.06,0.006,0.008)),metal,R=0.50,shaft=0.66); bag(s,"l",plastic((0.045,0.10,0.19)),size=(0.150,0.058,0.33),seed=12); return s
def G():
    """Past seventy, an overcoat from better times, a flat cap, both hands on his stick. He has stood at this corner before."""
    s=Person("G","Lyle",turn={"spine_02":(3.0,0,0),"spine_03":(5.0,0,0),"spine_04":(6.0,0,0),"spine_05":(5.0,0,0)},arms=both(on_cane,on_cane),look=(-2.0,-7.0),t=6.0,feet=dict(l=(0.115,-0.020,20,0.16),r=(-0.120,0.010,22,0.16))); s.wear("story_g_overcoat",3800,mask=1.0); s.wear("lyle_slacks",800,tint=C3(0.045,0.043,0.040)); s.wear("lyle_ankle",700,dark=0.7)
    s.head({"Theo":0.35,"Okafor":0.15,"Gareth":0.25,"Hale":0.25},"Lyle",1500,face(s,(0.30,0.29,0.27),1.5,beard=(0.34,0.33,0.31),much=0.35,hair=(0.33,0.325,0.31),tone=(1.0,0.93,0.90))); s.hands("lr",bare((0.43,0.255,0.200)),420); crop(s,shorn((0.31,0.305,0.29),0.6),tris=360); flatcap(s,tweed((0.075,0.062,0.042),(0.036,0.030,0.022))); scarf(s,(0.050,0.075,0.060),thick=0.95,end=False); k=[fist(s,sd,0.070,0.026)[0] for sd in "lr"]; c=(k[0]+k[1])/2; c[2]=min(k[0][2],k[1][2])-0.004; foot=np.array([c[0]+0.01,c[1]-0.050,0.0]); wood=lambda a: (np.float32([0.060,0.030,0.014])[None]*(1+0.3*noise(a["p"]*np.array([400,400,30])))[:,None],0.1*noise(a["p"]*np.array([400,400,30])),np.full(len(a["p"]),0.42)); V,T,U=tube([foot,foot+(c-foot)*0.5,c],[0.0095,0.0100,0.0110],8); s.add(V,T,U,wood,A=dict(p=V),name="stick",boost=0.7); V,T,U=tube([c+[-0.062,0.004,-0.004],c+[-0.030,0,0.010],c+[0.03,0,0.012],c+[0.060,-0.002,0.002]],[0.010,0.013,0.013,0.010],8); s.add(V,T,U,wood,A=dict(p=V),name="stick",boost=0.7); return s
def cradle(s,sd,S,G,T,reach): sg=1; C,at=G["spine_03"],T["spine_03"]; return C@np.array([0.085*s.k,-0.300,1.050*s.k])+at,d3([0.80,0.30,-0.52]),C@d3([-0.72,-0.62,0.18]),C@d3([-0.28,0.20,0.94]),SPREAD
def on_back(s,sd,S,G,T,reach): C,at=G["spine_04"],T["spine_04"]; return C@np.array([0.060,-0.335,1.215*s.k])+at,d3([-0.70,0.10,-0.70]),C@d3([0.93,-0.05,0.36]),C@d3([0.10,0.97,-0.16]),SPREAD
def H():
    """A father of about thirty, his daughter asleep on his arm in her yellow overall."""
    s=Person("H","Eli",turn={"spine_02":(-2.5,0,0),"spine_03":(-2.0,-1.5,0)},arms=both(cradle,on_back),look=(-6.0,-8.0),t=1.5,feet=dict(l=(0.115,-0.010,14,0.10),r=(-0.105,0.040,18,0.14))); s.wear("eli2_jacket.free",2900,tint=C3(0.020,0.050,0.056),mask=1.0,tex="Eli_Jacket"); s.wear("eli2_workpants.free",1200,tint=C3(0.030,0.030,0.034),tex="Eli_Trousers"); s.wear("eli2_boots",700,dark=0.8)
    s.head({"Osei":0.50,"Okafor":0.18,"Moss":0.32},"Osei",1400,face(s,(0.012,0.008,0.006),1.2,beard=(0.012,0.009,0.008),much=0.55,hair=(0.012,0.009,0.008))); s.hands("lr",bare((0.105,0.052,0.034)),380); crop(s,shorn((0.012,0.0095,0.0085)),tris=420,off=0.0042,wave=0.0006); C,at=s.G["spine_04"],s.T["spine_04"]; seat=C@np.array([0.165,-0.205,1.085*s.k])+at; lean=C@np.array([0.125,-0.115,1.445*s.k])+at; child(s,quilt((0.420,0.215,0.018)),furry((0.34,0.30,0.24)),rubber((0.080,0.012,0.040)),seat,lean); return s
WHO=dict(A=A,B=B,C=C,D=D,E=E_,F=F,G=G,H=H)
def preview(pair,people,out,views=((0.35,-1,0.08),(-0.6,1,0.12)),near=None):
    os.chdir(CLOTH); import prev; from prev import scene, shoot, add; from PIL import Image; src=open(CLOTH+"prevg.py").read(); ns={}; g_=dict(prev.__dict__); 
    s=scene(sun=3.0,sky=0.9); m=bpy.data.materials.new("p"); m.use_nodes=True; nt=m.node_tree; b_=nt.nodes["Principled BSDF"]; ims=[]
    def img(k,cs): t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(OUT+"T_Story37_People_%s_%s.png"%(pair,k)); t.image.colorspace_settings.name=cs; return t
    bc=img("BC","sRGB"); nt.links.new(bc.outputs[0],b_.inputs["Base Color"]); o=img("ORM","Non-Color"); sp=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs[0],sp.inputs[0]); nt.links.new(sp.outputs[1],b_.inputs["Roughness"]); n=img("N","Non-Color"); sn=nt.nodes.new("ShaderNodeSeparateColor"); cb=nt.nodes.new("ShaderNodeCombineColor"); iv=nt.nodes.new("ShaderNodeMath"); iv.operation="SUBTRACT"; iv.inputs[0].default_value=1.0; nt.links.new(n.outputs[0],sn.inputs[0]); nt.links.new(sn.outputs[0],cb.inputs[0]); nt.links.new(sn.outputs[1],iv.inputs[1]); nt.links.new(iv.outputs[0],cb.inputs[1]); nt.links.new(sn.outputs[2],cb.inputs[2]); nm=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(cb.outputs[0],nm.inputs["Color"]); nt.links.new(nm.outputs[0],b_.inputs["Normal"])
    for i,p in enumerate(people): M=p.mesh; uv=M["UV"].copy(); uv[...,0]=(uv[...,0]+i)/2; add(M["V"]+[(i-0.5*(len(people)-1))*-1.05,0,0],M["T"],uv,m)
    grey=prev.material("floor","",(0.25,0.25,0.25)); add(np.array([[-3,-3,0],[3,-3,0],[3,3,0],[-3,3,0]],float),np.array([[0,1,2],[0,2,3]]),None,grey)
    if near is None:
        for e in views: e=np.array(e,float); c=np.array([0,0,0.92]); shoot("/tmp/cr.png",c+e/np.linalg.norm(e)*6.2,c,(0,0,1),lens=70,res=(820,900),samples=6,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/cr.png").convert("RGB"))
    else:
        for i,p in enumerate(people): 
            c=p.bone("head",p.H("head")[None]+[0,-0.02,0.03])[0]+[(i-0.5*(len(people)-1))*-1.05,0,0]
            for e in((0.45,-1,0.05),(0.9,0.55,0.15)): e=np.array(e,float); shoot("/tmp/cr.png",c+e/np.linalg.norm(e)*1.0,c,(0,0,1),lens=62,res=(600,640),samples=6,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/cr.png").convert("RGB"))
    o=Image.new("RGB",(sum(i.size[0] for i in ims),ims[0].size[1])); x=0
    for i in ims: o.paste(i,(x,0)); x+=i.size[0]
    o.save(out,quality=88)
if __name__=="__main__":
    pair=sys.argv[1]; more=sys.argv[2:]; people=[finish(WHO[c](),wet={"A":0.8,"B":1.0,"C":1.0,"E":1.0,"G":0.9,"H":0.8}.get(c,0.35),shelter=c in"DF") for c in pair]; write(pair,people)
    if "preview" in more: preview(pair,people,"/tmp/crowd_%s.jpg"%pair)
    if "near" in more: preview(pair,people,"/tmp/crowd_%s_near.jpg"%pair,near=True)
