"""Small things modelled as bent grids, each painted on a flat chart of its own in millimetres; all charts of a thing share one atlas. Used by okafor_linen.py,
okafor_glasses.py and blender/props/okafor_torch.py.

    at=Atlas(2048); c=at.chart(width, height, pixels per mm, paint)      paint(a, c) -> linear colour, height in mm, roughness, occlusion
    at.grid(rows, a, c, chart, outside=point)                            rows (m,n,3) in metres, a and c: where each point lies on its chart
    at.bake("T_Name")                                                    writes tex/T_Name_{BC,N,ORM}.png; at.out(names) gives the parts for a pickle"""
import numpy as np, cv2, sys
sys.path.insert(0,"/home/claude/work/hands")
from glove_tex import srgb, sstep, thread
from body import noise
def cross(V,T): return np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
def gridn(R): q=np.gradient(R,axis=1); p=np.gradient(R,axis=0); n=np.cross(q,p); return n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)
def specks(a,c,seed):
    """Three sizes of noise on a chart: 9 mm, 31 mm and 1.3 mm."""
    f=lambda k,o: noise(np.stack([a/k+seed+o,c/k,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); return f(9.0,0),f(31.0,0),f(1.3,0)
class Chart:
    def __init__(s,at,w,h,dens,paint): s.at,s.w,s.h,s.d,s.paint=at,w,h,dens,paint
    def uv(s,a,c): S=s.at.S; return np.stack([(s.x+np.asarray(a)*s.d)/S,1-(s.y+np.asarray(c)*s.d)/S],-1)
class Atlas:
    def __init__(s,S=2048,ground=(0.5,0.5,0.5)): s.S=S; s.charts=[]; s.parts=[]; s.ground=np.float32(ground)
    def chart(s,w,h,dens,paint): c=Chart(s,w,h,dens,paint); s.charts.append(c); return c
    def grid(s,R,a,c,ch,wt=None,outside=None,turn=False):
        """The faces look away from the point (or the points, one for each face's corner row) given as outside; without it the way the rows were wound."""
        m,n=R.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); q=(i*n+j).ravel(); T=np.concatenate([np.stack([q,q+1,q+n+1],1),np.stack([q,q+n+1,q+n],1)]); V=R.reshape(-1,3); k=np.linalg.norm(cross(V,T),axis=1)>1e-12; T=T[k]
        if outside is not None and (cross(V,T)*(V[T].mean(1)-(outside if np.ndim(outside)==1 else np.asarray(outside).reshape(-1,3)[T[:,0]]))).sum()<0: T=T[:,::-1]
        if turn: T=T[:,::-1]
        s.parts.append(dict(V=V,T=T,at=(ch,np.broadcast_to(a,(m,n)).ravel(),np.broadcast_to(c,(m,n)).ravel()),W=wt)); return s.parts[-1]
    def place(s):
        x=y=6; shelf=0; S=s.S
        for c in sorted(s.charts,key=lambda c:-c.h*c.d):
            w,h=int(c.w*c.d)+1,int(c.h*c.d)+1
            if x+w+8>S: x=6; y+=shelf+10; shelf=0
            c.x,c.y=x,y; x+=w+10; shelf=max(shelf,h); assert x<=S+10 and y+h<S,"the atlas is full"
        return round(max(c.y+c.h*c.d for c in s.charts))
    def bake(s,name,folder="tex"):
        S=s.S; used=s.place(); B,N,O=np.zeros((S,S,3),np.float32),np.zeros((S,S,3),np.float32),np.zeros((S,S,3),np.float32); N[...,2]=1; O[...]=(1,0.8,0); B[...]=s.ground
        for c in s.charts:
            x0,y0=max(c.x-5,0),max(c.y-5,0); x1,y1=min(int(c.x+c.w*c.d)+6,S),min(int(c.y+c.h*c.d)+6,S); yy,xx=np.meshgrid(np.arange(y0,y1),np.arange(x0,x1),indexing="ij"); col,H,ro,ao,*metal=c.paint((xx+0.5-c.x)/c.d,(yy+0.5-c.y)/c.d); H=cv2.GaussianBlur(np.asarray(H,np.float32),(0,0),0.6)
            n=np.dstack([-cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8*c.d,-cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8*c.d,np.ones_like(H)]); n/=np.linalg.norm(n,axis=2,keepdims=True); B[y0:y1,x0:x1]=col; N[y0:y1,x0:x1]=n; O[y0:y1,x0:x1]=np.dstack([ao,ro,metal[0] if metal else np.zeros_like(ro)])
        w=lambda k,im: cv2.imwrite("%s/T_%s_%s.png"%(folder,name,k),im.round().clip(0,255).astype(np.uint8)[...,::-1]); w("BC",srgb(np.clip(B,0.003,0.9))*255); w("N",N*127.5+127.5); w("ORM",np.clip(O,0,1)*255); return used
    def out(s):
        o=[]
        for p in s.parts: ch,a,c=p["at"]; w=p["W"]; o.append(dict(V=p["V"],T=np.asarray(p["T"]),UV=ch.uv(a,c)[np.asarray(p["T"])],W=None if w is None else w/w.sum(1,keepdims=True)))
        return o
def lathe(at,prof,ch,seg=40,axis=0,b0=0.0,centre=(0,0,0),shape=None,arc=None):
    """A turned part about +X: prof [(x mm, radius mm), ...]; shape(x, angle) multiplies the radius. The chart's a runs round it, c along the profile from b0."""
    p=np.array(prof,float); g=np.linspace(0,2*np.pi,seg+1); L=b0+np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]); wide=arc or p[:,1].max(); R=np.array([[(x,r*(1 if shape is None else shape(x,t))*np.sin(t),r*(1 if shape is None else shape(x,t))*np.cos(t)) for t in g] for x,r in p])/1000+np.array(centre); C=np.stack([np.repeat(p[:,:1]/1000,seg+1,1),np.zeros((len(p),seg+1)),np.zeros((len(p),seg+1))],-1)+np.array(centre)
    s=at.grid(R,(g/(2*np.pi)*2*np.pi*wide)[None],L[:,None],ch); n=cross(s["V"],s["T"]); d=np.gradient(p[:,0]); q=np.array([[(-np.gradient(p[:,1])[i] if d.max()>0 else 0,np.sin(t),np.cos(t)) for t in g] for i in range(len(p))]).reshape(-1,3); s["T"]=s["T"][:,::-1] if (n*q[s["T"][:,0]]).sum()<0 else s["T"]; return s,L
