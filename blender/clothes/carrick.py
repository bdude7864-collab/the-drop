"""Owen Carrick for dress.py: a tailored suit of navy wool in a fine herringbone, a white shirt without a tie, and over it a high-visibility vest that still has the folds
of its packet in it. He is the only spotless person in the game: nothing here is worn, stained or faded, and all the life has to come from cloth, cut and folds.
The collars, lapels, cuffs, buttons, watch and shoes are in carrick_fine.py. Millimetres."""
import numpy as np, cv2
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont
from dress import P, box, lay, arc, noise, sstep, ridge, lin
import ana
NAVY=np.float32([0.0122,0.0158,0.0298]); COTTON=np.float32([0.630,0.632,0.625]); FLUO=np.float32([0.430,0.560,0.028]); SILVER=np.float32([0.430,0.438,0.446]); INK=np.float32([0.0110,0.0165,0.0430])
FACE="/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-Bold.ttf"; TEAL,LIME=(10,66,78),(168,201,52)                                                              # the colours of the firm's hoarding
def mark(d,x,y,r,fill):
    """The firm's sign as it stands on its hoarding (blender/cordon/td_cordon_hoarding.py logo): a C that holds three layers of ground, one on the other."""
    d.pieslice((x-r,y-r,x+r,y+r),33,327,fill=fill); q=r*0.70; d.ellipse((x-q,y-q,x+q,y+q),fill=(*fill[:3],0))
    for w,v in((0.30,-0.30),(0.47,-0.02),(0.50,0.26)): d.rounded_rectangle((x-r*w,y+r*(v-0.085),x+r*w,y+r*(v+0.085)),r*0.08,fill=fill)
def sign(w,h,k,cap,bar=True,stacked=True):
    """The whole logo on a clear sheet of w x h mm at k pixels a millimetre; cap: height of the letters. stacked: the C over the name and a green bar under it, else beside it."""
    im=Image.new("RGBA",(int(w*k),int(h*k)),(*TEAL,0)); d=ImageDraw.Draw(im); c=cap*k; f=ImageFont.truetype(FACE,int(round(c/0.689))); l=f.getlength("CARRICK"); T=(*TEAL,255)
    if stacked: r=c*0.91; y=(h*k-(r+c*(1.82+0.80)))/2; mark(d,w*k/2,y+r,r,T); m=y+r+c*1.82; d.text((w*k/2,m+c/2),"CARRICK",font=f,fill=T,anchor="ms"); (d.rectangle((w*k/2-l*0.5,m+c*0.70,w*k/2+l*0.5,m+c*0.80),fill=(*LIME,255)) if bar else None)
    else: r=c*0.95; t_=2*r+c*0.45+l; x=(w*k-t_)/2; m=h*k/2; mark(d,x+r,m,r,T); d.text((x+t_,m+c/2),"CARRICK",font=f,fill=T,anchor="rs")
    return im
def printed(c,im,tx,tz,m,size,rough=0.55,lift=0.05,much=1.0):
    """Screen print on the cloth: tx to the right as one reads it, tz up, both in mm from the middle."""
    w,h=size; a=np.asarray(im,np.float32)/255; a=np.dstack([a[...,:3]*a[...,3:],a[...,3]]); k=a.shape[1]/w; px=((tx+w/2)*k).astype(np.float32); py=((h/2-tz)*k).astype(np.float32); r=cv2.remap(a,px,py,cv2.INTER_AREA if k>2*c.d else cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); on=(m&(px>0)&(px<a.shape[1]-1)&(py>0)&(py<a.shape[0]-1)).astype(np.float32); al=r[...,3]*on*much
    c.mix(al,lin(r[...,:3]/np.maximum(r[...,3:4],1e-3)),rough); c.H+=lift*al
def grain(far,piece,s,c):
    """Along and across the grain of the flat piece each point was cut from: a weave laid in the atlas' own axes would run askew over the panels."""
    gy,gx=np.gradient(far); k=np.hypot(gx,gy)*c.d; good=(k>0.75)&(k<1.25); u,v=np.zeros_like(far),np.zeros_like(far)
    for p in np.unique(piece):
        m=piece==p; n=m&good
        if p not in s.lies:
            if n.sum()>3000: s.lies[p]=float(np.arctan2(np.median(gy[n]),np.median(gx[n])))
        a=s.lies.get(p,0.0); u=np.where(m,c.mmy*np.cos(a)-c.mmx*np.sin(a),u); v=np.where(m,c.mmx*np.cos(a)+c.mmy*np.sin(a),v)
    return u,v
def wool(c,u,v,colour=NAVY):
    """Fine worsted in a narrow herringbone: one sees it from an arm's length, and from further off only that the blue is not flat. -> colour, height, roughness"""
    w=11.0; i=np.floor(u/w); turn=np.where(i%2>0.5,1.0,-1.0); e=np.abs(u/w-i-0.5)*2; tw=0.5+0.5*np.sin((v+turn*u)*2*np.pi/2.0); tw=tw*(1-0.55*sstep(0.90,1.0,e)); yarn=0.5+0.5*np.sin(v*2*np.pi/0.9+3*c.pin); col=colour*((0.76+0.46*tw+0.05*yarn)*(1+0.10*c.pin+0.05*c.fine+0.035*c.mid))[...,None]; hair=(sstep(1.2,2.4,c.pin)*0.26)[...,None]
    return col*(1-hair)+(colour*2.3+0.012)*hair,0.050*tw+0.012*c.pin,0.86-0.05*tw+0.02*c.fine
def shade(c,deep=0.30,val=0.16):
    """What the folds keep dark. Nothing else happens to these clothes: no wear, no dirt."""
    c1,c2=c.cav; c.ao*=1-deep*sstep(0.6,5.0,np.clip(c2,0,None))-val*sstep(0.1,0.9,np.clip(c1,0,None))
def covered(C,over,rim=0.026,reach=0.055):
    """Which of these points lie under another fallen garment, further than rim from its edge."""
    from collections import Counter
    q=np.load(over,allow_pickle=True); X=q["X"]; F=[tuple(int(i) for i in dict.fromkeys(f)) for f in q["F"]]; e=Counter((min(a,b),max(a,b)) for f in F for a,b in zip(f,f[1:]+f[:1])); r=np.unique([i for k,n in e.items() if n==1 for i in k]); d,j=cKDTree(X).query(C); far=cKDTree(X[r]).query(X)[0]; return (d<reach)&(far[j]>rim)
class Suit(ana.Top):
    """The jacket and, in its opening, the shirt: one garment, the jacket stands a little off the shirt."""
    name="Carrick_Suit"; trim=NAVY; smooth=0.016; tris=40000; collar=False; tab=False; thin=0.62; lipuv=0.55; OVER=4.2
    def __init__(s,b,i): super().__init__(b,i); s.lies={}; s.cn=np.asarray(i["cn"])*1000; s.zv=s.cn[2]-318; s.top=s.cn[2]+20
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,4)).astype(int)
    def half(s,z): h=(z-s.zv)/(s.top-s.zv); return np.where(h>0,66.0*np.clip(h,0,1.4)**0.92,(z-s.zv)*0.4)
    def hide(s,C): x,y,z=C.T*1000; return covered(C,"out/carrick_vest.npz")|((y<-10)&(z>s.zv+14)&(np.abs(x)<s.half(z)-5))                   # under the vest, and where the real shirt lies over it
    def lip(s,f,c): m=((f.y<-4)&(f.z>s.zv+60)&(np.abs(f.x)<s.half(f.z)+3)).astype(np.float32); c.mix(m,COTTON*0.95,0.82)
    def parts(s,f):
        q=P(); a=f.reg>0.5; q.arm=a; far=99.0; q.card=np.where(f.t&(f.y<-8),s.half(f.z)-np.abs(f.x),-far); q.lap=np.where(f.fr&(f.z<s.zv+2),f.x+12.0,-far); w=arc(f.ro,f.ra,-90); q.w=w; q.crook=np.where(a,arc(f.ro,f.ra,90),far); q.back=np.where(np.abs(f.ro)>90,np.abs(180-np.abs(f.ro))*np.pi/180*f.ra,far); q.vent=np.where(f.bk&(f.z<s.hem+215),f.x-3.0,-far); q.side=np.where(f.t,np.abs(np.abs(f.ro)-104)*np.pi/180*f.ra,far)
        q.slit=np.where(a&(f.al>s.L-17-112),w+4.0,-far); q.seam2=np.where(a,np.minimum(np.abs(w+4.0),np.abs(arc(f.ro,f.ra,112))),far); q.head=np.where(a,np.abs(f.al-65),far); q.hemz=np.where(f.t,f.z-s.hem,far); q.end=np.where(a,s.L-17-f.al,far); return q
    def relief(s,f,mm):
        q=s.parts(f); k=sstep(1.2,-1.6,q.card); near=np.where(q.arm,1.0,0.55); h=near*(0.55*noise(mm/64)+0.28*noise(mm/23+5)); h=h+k*s.OVER+k*1.8*sstep(-0.9,0.9,q.lap)*np.exp(-np.clip(q.lap,0,None)/50.0)*(q.lap>-50)
        fold=np.zeros_like(h)                                                          # he stands with his arms bent: the cloth has buckled in the crook of the elbow and drags from there up the outside
        for a0,s_,k_,w_ in((-52,0.30,1.3,8.5),(-27,0.16,2.5,7.0),(-4,-0.05,3.2,6.5),(20,-0.22,2.7,7.0),(47,-0.34,1.5,9.0)): fold=fold+k_*np.exp(-((f.al-s.L1-a0-s_*q.crook)/w_)**2)*np.exp(-(q.crook/(40+4*abs(k_)))**2)
        for a0,s_,k_ in((-84,0.55,1.1),(-118,0.62,0.9),(82,-0.40,0.9)): fold=fold+k_*np.exp(-((f.al-s.L1-a0-s_*q.crook)/10.0)**2)*np.exp(-((q.crook+26)/52.0)**2)
        h=h+np.where(q.arm,fold*(0.85+0.25*noise(mm/33+2)),0)
        h=h+1.2*sstep(-0.7,0.7,q.vent)*np.exp(-np.clip(q.vent,0,None)/46.0)*(q.vent>-50)+1.0*sstep(-0.7,0.7,q.slit)*np.exp(-np.clip(q.slit,0,None)/30.0)*(q.slit>-50); return h-0.35*np.exp(-(q.seam2/1.6)**2)-0.30*np.exp(-(q.side/1.6)**2)-0.30*np.exp(-(np.where(f.bk,np.abs(f.x),99.0)/1.6)**2)*(f.z>s.hem+215)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(COTTON,0.80); wv=0.5+0.5*np.sin(c.mmx*2*np.pi/1.1)*np.sin(c.mmy*2*np.pi/1.1); c.col=COTTON*(0.965+0.04*wv+0.010*c.fine)[...,None]
        k=sstep(2.3,1.3,q.card); far=np.where(q.arm,f.al,f.z); piece=np.where(q.arm,2+2*(f.reg>1.5)+(np.abs(f.ro)>90),np.abs(f.ro)>90).astype(int); u,v=grain(far,piece,s,c); col,H,ro=wool(c,u,v); c.col=c.col*(1-k[...,None])+col*k[...,None]; c.rough=c.rough*(1-k)+ro*k; c.H+=H*k
        for d in(q.seam2,q.side,np.where(f.bk&(f.z>s.hem+215),np.abs(f.x),99.0),np.where(np.abs(q.vent)<40,np.abs(q.vent),99.0),np.where(np.abs(q.lap)<40,np.abs(q.lap),99.0),np.where(np.abs(q.slit)<40,np.abs(q.slit),99.0)): m=np.exp(-(d/0.9)**2); c.col*=(1-0.55*m)[...,None]; c.ao*=1-0.30*np.exp(-(d/2.4)**2); c.H-=0.14*m
        for d in(np.where(q.lap<40,np.abs(q.lap-6.5),99.0),np.where((q.hemz>0),np.abs(q.hemz-26),99.0)*0+99): c.row(d,f.z,k,pitch=5.0,length=1.2,w=0.30)
        c.mix(np.exp(-(np.clip(q.card,0,None)/7.0)**2)*(1-k)*(q.card>0)*0.5,np.float32([0.20,0.20,0.215])); shade(c)
class Vest:
    """Fluorescent yellow warp knit, bound at every edge, two bands and two braces of silver tape, closed in front with a strip of hook and loop. It came out of its packet this
    morning: it was folded once down the middle of each half and four times across, and it still stands in those facets."""
    kind="top"; name="Carrick_Vest"; trim=FLUO; tab=False; collar=False; smooth=0.013; tris=30000; thin=0.26; lipuv=0.50; FOLD=148.0
    def __init__(s,b,i): s.hem,s.zs,s.L=i["hem"]*1000,i["zs"]*1000,i["L"]; s.zv=i["zv"]*1000; s.b=b; s.lies={}; s.yc=b.h("spine_03")[1]*1000-10; s.rim=None; s.z0=s.hem+36
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,2).astype(int)
    def ready(s,X,v0,F):
        from collections import Counter
        e=Counter((min(a,b),max(a,b)) for f in F for a,b in zip(f,f[1:]+f[:1])); k=np.array([q for q,n in e.items() if n==1]); s.rim=cKDTree(np.vstack([v0[k[:,0]]*(1-t)+v0[k[:,1]]*t for t in(0,0.25,0.5,0.75)])*1000)
    def cut(s,X,F,N): c=np.array([X[list(f)].mean(0) for f in F]); n=np.array([N[list(f)].mean(0) for f in F]); return np.where(n[:,1]+0.6*(c[:,1]*1000-s.yc)/130<0,0,2)
    def parts(s,f):
        q=P(); sh=f.z.shape; q.edge=s.rim.query(np.stack([f.x,f.y,f.z],-1).reshape(-1,3))[0].reshape(sh); q.fr=f.y<s.yc; ax=np.abs(f.x); q.bands=[f.z-(s.zv-22),f.z-(s.hem+92)]; q.brace=np.where(f.z>s.zv-2,ax-(152-10*np.clip((f.z-s.zs)/60,0,1)),99.0); q.band=np.min([np.abs(d) for d in q.bands]+[np.abs(q.brace)],0); q.lap=np.where(q.fr&(f.z<s.zv+3),f.x+15.0,-99.0)
        q.dz=(f.z-s.z0+s.FOLD/2)%s.FOLD-s.FOLD/2; q.kz=np.floor((f.z-s.z0+s.FOLD/2)/s.FOLD); w=np.where(q.fr,ax,ax); q.dx=np.where(ax>40,ax-112,99.0); q.dc=np.where(~q.fr,f.x,99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); far=sstep(4,46,q.edge); up=np.where(q.kz%2>0.5,1.0,-1.0); lead=np.clip(f.z-s.zs,0,80)/80; calm=1-0.75*lead; tri=1-np.abs(q.dz)/(s.FOLD/2); h=1.0*noise(mm/75)+0.45*noise(mm/26+5)+3.2
        face=(5.4*up*tri+4.4*np.exp(-np.abs(q.dx)/40.0)-3.0*np.exp(-np.abs(q.dc)/40.0))*calm; crisp=(1.5*up*np.exp(-np.abs(q.dz)/2.6)+1.6*np.exp(-np.abs(q.dx)/2.6)-1.3*np.exp(-np.abs(q.dc)/2.6))*calm
        for x in(q.dx,q.dc): r2=(np.minimum(np.abs(x),60)**2+q.dz**2); face=face-2.1*up*np.exp(-r2/14.0**2)+1.0*up*np.exp(-r2/34.0**2)                                                 # where two folds cross the cloth has puckered
        crumple=0.55*ridge(mm/38+11)*sstep(0.1,0.8,noise(mm/120+3)); h=h+face+crisp+crumple-0.3; h=1.9*np.log1p(np.exp(np.clip(h/1.9,-20,20)))*far+0.8*(1-far);                                                     # never deeper than the turned edge behind it
        h=h+lay(f,q.band-25.0,0.75,0.6)+0.55*sstep(11.5,10.0,q.edge); return h+1.5*sstep(-0.8,0.8,q.lap)*np.exp(-np.clip(q.lap,0,None)/40.0)*(q.lap>-40)
    def lip(s,f,c): c.col[...]=FLUO*0.90; c.rough[...]=0.86
    def paint(s,f,c):
        q=s.parts(f); c.base(FLUO,0.84); u,v=grain(f.z,np.where(q.fr,0,1),s,c); wale=0.5+0.5*np.sin(u*2*np.pi/1.7); row=0.5+0.5*np.sin(v*2*np.pi/1.7+np.pi*(np.floor(u/1.7)%2)); hole=np.clip(wale*row,0,1)**3; c.col=FLUO*((0.96+0.09*wale)*(1-0.24*hole)*(1+0.022*c.fine+0.02*c.mid+0.03*c.pin))[...,None]; c.H+=0.045*wale-0.05*hole; c.rough=0.84+0.03*c.fine
        edge=sstep(11.6,11.0,q.edge); band=q.edge; rib=0.5+0.5*np.sin(band*2*np.pi/1.5); c.mix(edge*(0.80+0.20*rib),FLUO*np.float32([0.90,0.90,0.95]),0.80); c.row(np.abs(q.edge-9.4),f.x+f.z,1.0,pitch=2.6,length=2.0,w=0.30); g=np.exp(-((q.edge-11.8)/1.0)**2); c.col*=(1-0.30*g)[...,None]; c.ao*=1-0.25*g
        for d,sg in((q.dz,np.where(q.kz%2>0.5,1.0,-1.0)),(q.dx,1.0),(q.dc,-1.0)): line_=np.exp(-(d/0.75)**2)*(1-edge); c.H+=0.22*sg*line_; c.col*=(1+0.10*sg*line_-0.07*np.exp(-((np.abs(d)-1.9)/0.8)**2)*(1-edge))[...,None]
        t=sstep(25.4,24.8,q.band)*(1-edge); hx=0.5+0.5*np.cos(u*2*np.pi/2.2)*np.cos(v*2*np.pi/2.2); crease=np.clip(np.exp(-(q.dz/0.9)**2)+np.exp(-(q.dx/0.9)**2)+np.exp(-(q.dc/0.9)**2),0,1); tape=SILVER*(0.93+0.07*hx+0.02*c.fine)[...,None]; tape=tape*(1-0.35*crease[...,None]); c.mix(t,tape,0.46+0.03*c.fine); c.H+=0.02*hx*t
        for d in(q.band-22.0,): c.row(np.abs(d),np.where(np.abs(q.brace)<26,f.z,f.x+f.y),t,pitch=2.9,length=2.3,w=0.30)
        e=np.exp(-((q.band-25.8)/0.9)**2)*(1-edge); c.col*=(1-0.32*e)[...,None]; c.ao*=1-0.22*e; m=np.exp(-(np.where(np.abs(q.lap)<40,q.lap,99.0)/0.9)**2); c.col*=(1-0.5*m)[...,None]; c.ao*=1-0.3*np.exp(-(np.where(np.abs(q.lap)<40,q.lap,99.0)/3.0)**2)
        for d in(q.lap-4.0,q.lap-30.0): c.row(np.where(np.abs(q.lap)<60,np.abs(d),99.0),f.z,1-t,pitch=2.6,length=2.0,w=0.30)
        printed(c,sign(216,112,7,30,bar=False),-f.x,f.z-(s.zs-74),(~q.fr)&(np.abs(f.x)<116),(216,112),0.60,0.05); printed(c,sign(96,24,14,10.0,stacked=False),f.x-82,f.z-(s.zv-88),q.fr,(96,24),0.60,0.04); shade(c,0.34,0.10)
class Trousers:
    """The same wool, pressed: one crease before and one behind, a hem without a mark."""
    kind="legs"; name="Carrick_Trousers"; trim=NAVY; reach=0.260; tris=26000; smooth=0.012; thin=0.62
    def __init__(s,b,i): s.zw,s.zc,s.lz=i["zw"]*1000,i["zc"]*1000,i["leg_z"]*1000; s.zk=b.h("calf_l")[2]*1000; s.lies={}
    def panel(s,reg,al,ro): return np.where(np.abs(ro)<90,0,1)+2*np.where(reg<1.5,0,1)
    def parts(s,f): q=P(); q.se=np.abs(np.abs(f.ro)-90)*np.pi/180*f.ra; q.front=np.where(np.abs(f.ro)<90,np.abs(arc(f.ro,f.ra,4)),99.0); q.backc=np.where(np.abs(f.ro)>90,np.abs(180-np.abs(f.ro))*np.pi/180*f.ra,99.0); return q
    def relief(s,f,mm):
        q=s.parts(f); low=sstep(s.zc-10,s.zc-150,f.z); soft=1-0.35*np.exp(-((f.z-s.zk)/60)**2); h=0.55*noise(mm/70)+0.28*noise(mm/24+5)-0.35*np.exp(-(q.se/1.6)**2); return h+low*soft*(5.2*np.exp(-q.front/11.0)+4.2*np.exp(-q.backc/11.0))+0.4
    def paint(s,f,c):
        q=s.parts(f); c.base(NAVY,0.86); piece=(np.where(np.abs(f.ro)<90,0,1)+2*(f.reg>1.5)).astype(int); u,v=grain(f.z,piece,s,c); c.col,H,c.rough=wool(c,u,v); c.H+=H; m=np.exp(-(q.se/0.9)**2); c.col*=(1-0.55*m)[...,None]; c.ao*=1-0.30*np.exp(-(q.se/2.4)**2); c.H-=0.14*m; low=sstep(s.zc-10,s.zc-150,f.z); c.mix(low*0.20*np.exp(-(np.minimum(q.front,q.backc)/1.6)**2),NAVY*1.6+0.004,0.78); shade(c)
SPEC=dict(suit=Suit,vest=Vest,slim=Trousers)
