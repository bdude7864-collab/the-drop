"""Signed distances for the rope gear, all in millimetres, vectorised over points p (n,3) = x to the viewer, y to the viewer's right, z up the rope."""
import numpy as np
f32=np.float32
def L(*a): return np.sqrt(sum(x*x for x in a))
def circle(y,z,c,r): return L(y-c[0],z-c[1])-r
def seg(y,z,a,b,r=0.0):
    a=np.asarray(a,f32); b=np.asarray(b,f32); d=b-a; h=np.clip(((y-a[0])*d[0]+(z-a[1])*d[1])/max(float(d@d),1e-9),0,1); return L(y-a[0]-d[0]*h,z-a[1]-d[1]*h)-r
def box2(y,z,c,h,r=0.0): u=np.abs(y-c[0])-h[0]+r; v=np.abs(z-c[1])-h[1]+r; return L(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)-r
def poly(y,z,P,r=0.0):
    """Polygon with its corners rounded by r (the outline stays where it is drawn)."""
    P=np.asarray(P,float)
    if r: P=inset(P,r)
    d=np.full(y.shape,1e9,f32); s=np.ones(y.shape,f32); n=len(P)
    for i in range(n):
        a,b=P[i],P[i-1]; e=b-a; wy,wz=y-a[0],z-a[1]; h=np.clip((wy*e[0]+wz*e[1])/(e@e),0,1); by,bz=wy-e[0]*h,wz-e[1]*h; d=np.minimum(d,by*by+bz*bz); c1=z>=a[1]; c2=z<b[1]; c3=e[0]*wz>e[1]*wy; f=(c1&c2&c3)|(~c1&~c2&~c3); s=np.where(f,-s,s)
    return s*np.sqrt(d)-r
def inset(P,r):
    n=len(P); A=0.5*sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in range(n)); o=[]
    for i in range(n):
        p0,p1,p2=P[i-1],P[i],P[(i+1)%n]; u=(p1-p0)/np.linalg.norm(p1-p0); v=(p2-p1)/np.linalg.norm(p2-p1); s=np.sign(A); n1=np.array([-u[1],u[0]])*s; n2=np.array([-v[1],v[0]])*s; k=n1+n2; k/=max(k@n1,0.25); o.append(p1+k*r)
    return np.array(o)
def spline(P,n=12,closed=True):
    """Catmull-Rom through the points, for outlines without corners."""
    P=np.asarray(P,float); m=len(P); o=[]; t=np.linspace(0,1,n,endpoint=False)[:,None]
    for i in range(m if closed else m-1):
        a,b,c,d=(P[(i-1)%m],P[i],P[(i+1)%m],P[(i+2)%m]) if closed else (P[max(i-1,0)],P[i],P[i+1],P[min(i+2,m-1)]); o.append(0.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o=np.concatenate(o); return o if closed else np.vstack([o,P[-1]])
def line(y,z,P,r=0.0):
    d=np.full(y.shape,1e9,f32)
    for a,b in zip(P[:-1],P[1:]): d=np.minimum(d,seg(y,z,a,b))
    return d-r
def ext(d2,x,x0,x1,r=0.0):
    """A flat shape d2 pulled out from x0 to x1, its edges rounded by r."""
    u=d2+r; v=np.abs(x-(x0+x1)/2)-(x1-x0)/2+r; return L(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)-r
def both(a,b,r=0.0): return np.maximum(a,b) if not r else np.minimum(np.maximum(a,b),-r)+L(np.maximum(a+r,0),np.maximum(b+r,0))
def cut(a,b,r=0.0): return both(a,-b,r)
def join(a,b,k=0.0):
    if not k: return np.minimum(a,b)
    h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k/4
def rod(p,axis,c,r,x0,x1,e=0.0):
    i={"x":0,"y":1,"z":2}[axis]; j,k=[m for m in(0,1,2) if m!=i]; return ext(circle(p[:,j],p[:,k],c,r),p[:,i],x0,x1,e)
def hexa(y,z,c,r): u,v=np.abs(y-c[0]),np.abs(z-c[1]); return np.maximum(u*0.8660254+v*0.5,v)-r
def noise(p,cell,seed=0,oct=3):
    from scipy.ndimage import map_coordinates
    r=np.random.default_rng(seed); G=r.random((48,48,48)).astype(f32); o=np.zeros(len(p),f32); a=1.0; t=0
    for i in range(oct): o+=a*map_coordinates(G,(p/cell*2**i+7.3*i).T,order=1,mode="grid-wrap"); t+=a; a*=0.5
    return (o/t-0.5)*3.4
