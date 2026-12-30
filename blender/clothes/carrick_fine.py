"""python3 carrick_fine.py linen|watch|shoes ... : what Owen Carrick wears that is too small or too sharp for a fallen shell. Run it after shell.py for "suit" (shoes: before
dress.py for "slim", whose legs lie on them).
linen: the open collar of the shirt, its two fronts with the placket, both cuffs, the jacket's collar and lapels in one strip, the buttons -> out/carrick_linen.pkl
watch: a slim steel watch on a link bracelet -> out/carrick_watch.pkl (its own metal material)
shoes: black toe cap shoes with leather soles, dark socks; one splash of grey mud on the left cap, the only dirt on him -> out/carrick_shoes.pkl, out/carrick_ankle.npz
Lengths in millimetres where a chart is painted, in metres where something is placed."""
import sys, os, pickle, numpy as np
for p_ in("/home/claude/work/hands","/home/claude/work/cloth"): sys.path.insert(0,p_)
os.chdir("/home/claude/work/cloth"); DO=sys.argv[1:] or ["linen","watch","shoes"]; sys.argv=["dress.py","x"]
import dress
from dress import *
import carrick
from charts import Atlas, gridn, cross, specks
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC="/home/claude/work/cast/MH_Carrick_Body.fbx"; b=Body(SRC,"carrick"); X_,Y_,Z_=np.eye(3); cn,nn,_=b.neck()
vec=lambda p: Vector(tuple(map(float,p)))
def bvh(V,T): return BVHTree.FromPolygons([tuple(map(float,q)) for q in V],[tuple(map(int,q)) for q in T])
def bones(): return keepbones(b)[0]
def rigid(name,n): N=bones(); w=np.zeros((n,len(N))); w[:,N.index(name)]=1; return w
def blend(x,sig):
    k=np.arange(-int(3*sig)-1,int(3*sig)+2); g=np.exp(-(k/sig)**2/2); g/=g.sum(); p=np.concatenate([x[:1].repeat(len(k)//2,0),x,x[-1:].repeat(len(k)//2,0)]); return np.stack([np.convolve(p[:,i],g,"valid") for i in range(x.shape[1])],1) if x.ndim==2 else np.convolve(p,g,"valid")
def specked(a,c,seed): q=P(); q.fine,q.mid,q.pin=specks(a,c,seed); return q
def line(col,H,ao,d,w=0.9,dark=0.5,dent=0.12): m=np.exp(-(d/w)**2); return col*(1-dark*m)[...,None],H-dent*m,ao*(1-0.28*np.exp(-(d/(2.6*w))**2))
def cotton(a,c,seed=0.0):
    f,m,p=specks(a,c,seed); wv=np.sin(a*2*np.pi/0.75)*np.sin(c*2*np.pi/0.75); return carrick.COTTON*(0.985+0.022*wv+0.010*p+0.010*m)[...,None],0.018*wv+0.07*f+0.16*m,np.full(a.shape,0.80)+0.02*p,np.ones(a.shape)
def stitched(col,H,d,k,pitch=2.1,length=1.6,w=0.24): t,hh,_,g=thread(d,k,pitch=pitch,length=length,w=w); return col*(1-0.12*g[...,None])*(1-0.05*t[...,None]),H+hh*0.35-0.05*g
class Suit:
    """The fallen jacket as dress.py sees it, with the weights it gets there."""
    def __init__(s):
        d=np.load("out/carrick_suit.npz",allow_pickle=True); X,v0=d["X"],d["start"]; s.F=[tuple(int(i) for i in dict.fromkeys(f)) for f in d["F"]]; sm=Smooth(len(X),s.F); X=sm(X,1,0.4); X,v0=even(X,v0,s.F,sm,carrick.Suit.smooth); s.K=carrick.Suit(b,d["info"][0]); s.info=d["info"][0]; s.reg,s.al,s.ro,s.ra=place(b,v0,"top"); T=tris(s.F); N=vnormals(X,T); c=X.mean(0)
        if (N*(X-np.column_stack([X[:,0]*0.6,np.full(len(X),c[1]),X[:,2]]))).sum()<0: N=-N
        s.X,s.V0,s.T,s.N=X,v0,T,N; s.names,s.W=weights(b,X,s.F,s.reg,"top"); s.tree=bvh(X,T); s.kd=cKDTree(X)
        # round the throat all layers go with the skin there, which the head's own mesh carries and which bends otherwise than a jacket's shoulders do; every layer asks here for
        # its weights, so that none comes through another
        import neckline
        SV,SW=neckline.face_skin("Carrick",s.names); d,j=cKDTree(SV).query(X,k=14); q=1/(d+0.004)**2; q/=q.sum(1,keepdims=True); own=np.einsum("nk,nkb->nb",q,SW[j]); k=np.clip((X[:,2]-(cn[2]-0.170))/0.100,0,1)*np.clip((0.050-d[:,0])/0.025,0,1)*np.clip((0.150-np.abs(X[:,0]))/0.050,0,1); k=Smooth(len(X),s.F)((k*k*(3-2*k))[:,None],12,0.5); s.W=s.W*(1-k)+own*k; s.W/=s.W.sum(1,keepdims=True)
    def w(s,P): d,j=s.kd.query(P,k=6); q=1/(d+0.003)**2; q/=q.sum(1,keepdims=True); return np.einsum("nk,nkb->nb",q,s.W[j])
    def ray(s,p,dirn=(0,1.0,0)):
        h=s.tree.ray_cast(vec(p),Vector(dirn)); return (None,None) if h[0] is None else (np.array(h[0]),nrm(s.N[s.T[h[2]]].mean(0)))
    def near(s,p,r=0.12):
        h=s.tree.find_nearest(vec(p),r); return (None,None) if h[0] is None else (np.array(h[0]),nrm(s.N[s.T[h[2]]].mean(0)))
def vest_():
    """The fallen vest: its points, normals and faces, and how far each point is from the edge."""
    from collections import Counter
    q=np.load("out/carrick_vest.npz",allow_pickle=True); X=q["X"]; F=[tuple(int(i) for i in dict.fromkeys(f)) for f in q["F"]]; T=tris(F); N=vnormals(X,T); N=-N if (N*(X-np.column_stack([X[:,0]*0.6,np.full(len(X),X[:,1].mean()),X[:,2]]))).sum()<0 else N; e=Counter((min(a,b_),max(a,b_)) for f in F for a,b_ in zip(f,f[1:]+f[:1])); r=np.unique([i for k,n in e.items() if n==1 for i in k]); return X,N,T,cKDTree(X[r]).query(X)[0]
def disc(at,ch,p,n,up,prof,seg=24,turn=0.0,weight=None):
    """A turned button on the cloth: prof [(radius mm, height mm)...] from its middle outwards; its chart is seen from above."""
    x=nrm(np.cross(up,n)); y=np.cross(n,x); g=np.linspace(0,2*np.pi,seg+1)+turn; R=np.array([p+(np.cos(g)[:,None]*x+np.sin(g)[:,None]*y)*r/1000+n*h/1000 for r,h in prof]); rr=np.array([r for r,_ in prof]); m=ch.w/2; k=min(1.0,(m-0.3)/rr.max()); return at.grid(R,m+np.cos(g)[None]*rr[:,None]*k,m+np.sin(g)[None]*rr[:,None]*k,ch,np.repeat(weight,R.shape[0]*R.shape[1],0),p-n*0.02)
def linen():
    J=Suit(); K=J.K; at=Atlas(2048,carrick.COTTON); SKIN=bvh(b.FV,b.FT); half=lambda z: K.half(z*1000)/1000                                                # everything here in metres
    # --- the shirt's collar, undone: its two ends have fallen away from the throat
    STAND,FOLD,NC,G0=32.0,5.0,85,27.0; side=np.linspace(-1,1,NC); g=np.sign(side)*(G0+(180-G0)*(1-np.abs(side))); g[NC//2]=180.0; ga=np.abs(g); R0,fr,le=b.ring(cn-nn*0.003,nn,g); R1,_,_=b.ring(cn+nn*0.026,nn,g); R0,R1=blend(R0,2.5),blend(R1,2.5); r_at=lambda h: R0+(R1-R0)*np.clip(h/0.026,-0.3,1.2)
    dirn=np.cos(np.radians(g))[:,None]*fr+np.sin(np.radians(g))[:,None]*le; away=-np.sin(np.radians(ga))[:,None]*fr+(np.sign(g)*np.cos(np.radians(g)))[:,None]*le; end=np.exp(-((ga-G0)/30.0)**2); ease=0.0080+0.0030*np.clip(np.cos(np.radians(g)),0,1)+0.0050*end; ht=np.where(ga>90,0.0325,0.0325-0.0075*np.cos(np.radians(g)))
    rows=[cn+dirn*(r_at(h)+ease+o+0.0060*end*np.clip(h/0.026,0,1.2))[:,None]+np.outer(h,nn) for h,o in((np.full(NC,-0.016),0.0070),(np.full(NC,-0.006),0.0012),(ht*0.35,0.0),(ht*0.75,0.0002),(ht*0.95,0.0008),(ht+0.0012,0.0022))]; top=rows[-1]; F0=cn+dirn*(r_at(ht)+ease+0.0060*end*np.clip(ht/0.026,0,1.2)+0.0042)[:,None]+np.outer(ht,nn)
    q=np.clip((98-ga)/70,0,1); q2=q*q*(3-2*q); LEN=0.0425+0.0235*q2; NV=12; vv=np.linspace(0,1,NV); dn=-nn*(1-q2)[:,None]+dirn*0.10*(1-q2)[:,None]+np.array([0,-0.20,-0.98])*q2[:,None]; dn/=np.linalg.norm(dn,axis=1,keepdims=True); SWAY=0.017*q**2.0
    leaf=np.array([F0+dirn*(0.0030*np.sin(min(v*5,1)*np.pi/2))+dn*(LEN*v)[:,None]+away*(SWAY*v**1.1)[:,None] for v in vv])
    def settle_on(L,off,reach=0.06,first=1,rounds=9,pull=None,also=None):
        """Lays a strip on the jacket: nowhere nearer to it than off, and calm between the places where it touches."""
        for it in range(rounds):
            for i in range(first,L.shape[0]):
                for j in range(L.shape[1]):
                    o=off if np.ndim(off)==0 else off[i,j]; p,n=J.near(L[i,j],reach)
                    if p is not None:
                        s=(L[i,j]-p)@n; L[i,j]+=n*min(max(o-s,0),0.006); s=max(s,o)
                        if pull is not None and s>o+0.001: L[i,j]-=n*min((s-o)*pull[i,j],0.005)
                    if also is not None:
                        h=also[0].find_nearest(vec(L[i,j]),0.03)
                        if h[0] is not None: n=also[1][h[2]]; s=(L[i,j]-np.array(h[0]))@n; L[i,j]+=n*min(max(also[2]-s,0),0.005)
            if it<rounds-1:
                a=L.copy(); a[1:-1,1:-1]=L[1:-1,1:-1]*0.5+0.125*(L[:-2,1:-1]+L[2:,1:-1]+L[1:-1,:-2]+L[1:-1,2:]); a[-1,1:-1]=L[-1,1:-1]*0.5+0.25*(L[-1,:-2]+L[-1,2:]); a[:first]=L[:first]; L=a
        return L
    leaf=settle_on(leaf,0.0046); al=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(F0,axis=0),axis=1))])*1000; LC=al[-1]; ll=np.concatenate([np.zeros((1,NC)),np.cumsum(np.linalg.norm(np.diff(leaf,axis=0),axis=2),axis=0)])*1000
    def collar_paint(a,c):
        col,H,ro,ao=cotton(a,c,3.0); edge=np.interp(a.ravel(),al,ll[-1]).reshape(a.shape)+STAND+FOLD-c; front=np.minimum(a,LC-a); out=c>STAND+FOLD*0.5
        for dd,k in((np.where(out,edge-5.0,99.0),a),(np.where(out,front-5.0,99.0),c),(np.where(~out,c-STAND+6,99.0),a),(np.where(~out,front-4.0,99.0),c)): col,H=stitched(col,H,dd,k)
        H=H+0.30*sstep(0.0,2.6,np.minimum(edge,front+1.5))*out; hole=np.where(~out,np.hypot(front*0.32-4.2,(c-STAND*0.45)),99.0); col,H,ao=line(col,H,ao,hole-1.0,0.7,0.25,0.10); ao=ao*(1-0.45*sstep(STAND*0.8,0.0,c)); return col,H,ro,ao
    COL=at.chart(LC,STAND+FOLD+ll[-1].max()+3,3.9,collar_paint); PLAIN=at.chart(60,40,5.0,lambda a,c: cotton(a,c,21.0)); mid=cn+nn*0.015; nr=len(rows); cc=np.array([0.5,3.0,STAND*0.35,STAND*0.75,STAND*0.95,STAND+1.5,STAND+FOLD]); al_=al[None]; stand=np.array(rows+[F0])
    p=at.grid(stand,al_,cc[:,None],COL,None,None); n_=cross(p["V"],p["T"]); inward=(n_*(p["V"][p["T"]].mean(1)-mid))[p["T"].min(1)>=2*NC].sum()<0; p["T"]=p["T"] if inward else p["T"][:,::-1]; p["W"]=J.w(p["V"])
    o=at.grid(stand+dirn[None]*0.0009,al_,cc[:,None],COL,None,None); o["T"]=p["T"][(p["T"]<(nr)*NC).all(1)][:,::-1].copy(); o["W"]=p["W"]                                       # the band from outside, where the open ends show it
    N=gridn(leaf); N=N if (N[2:]*dirn[None]).sum()>0 else -N; th=0.0010; o_=leaf+N*th*np.minimum(1,vv*8)[:,None,None]; i_=leaf-N*th; p=at.grid(o_,al_,STAND+FOLD+ll,COL,None,mid-nn*0.03); p["W"]=J.w(p["V"]); leafN=N
    u=at.grid(np.array([o_[-1],leaf[-1]+(leaf[-1]-leaf[-2])*0.07,i_[-1],i_[-2],i_[-3],i_[-5]]),np.linspace(1,59,NC)[None],np.array([2.0,3.0,4.5,11.0,17.0,30.0])[:,None],PLAIN); lo=u["V"][u["T"]].mean(1); u["T"]=u["T"][:,::-1] if (cross(u["V"],u["T"])*(-N.reshape(-1,3)[cKDTree(leaf.reshape(-1,3)).query(lo)[1]])).sum()<0 else u["T"]; u["W"]=J.w(u["V"])
    for j in(0,NC-1): e=at.grid(np.array([o_[:,j],i_[:,j]]).transpose(1,0,2),np.array([[1.0,3.0]]),(vv*36+2)[:,None],PLAIN,None,leaf[NV//2,NC//2]*[1,0,0]+[0,0.05,cn[2]]); e["W"]=J.w(e["V"])
    # --- the two fronts of the shirt: the left one lies over the right one, above the second button they part
    zt=cn[2]; zb=zt-0.114; ze=K.zv/1000-0.030; NU,NW=13,34; base=lambda ang: np.array([np.interp(ang,g[NC//2+1:][::-1],stand[1][NC//2+1:,i][::-1]) for i in range(3)]) if ang>0 else np.array([np.interp(ang,g[:NC//2],stand[1][:NC//2,i]) for i in range(3)])
    PANEL={}; BTN=[zb-0.008,zb-0.093,zb-0.178]
    for sg in(1,-1):
        G=np.zeros((NW,NU,3)); tops=np.array([base(sg*(G0+0.5+(84-G0)*u)) for u in np.linspace(0,1,NU)]); z_top=tops[0,2]
        for i,v in enumerate(np.linspace(0,1,NW)):
            v=v**0.9
            for j,u in enumerate(np.linspace(0,1,NU)):
                z=tops[j,2]+(ze-tops[j,2])*v; t=np.clip((z-zb)/(z_top-zb),0,1.2); lap=sg*(-0.0150); xi=lap+(tops[0,0]-lap)*t**1.12; xo=sg*(max(half(z),0.004)+0.016); s=sstep(0.0,0.30,v); x=tops[j,0]*(1-s)+(xi+(xo-xi)*u)*s
                if u==0: x=xi if v>0 else tops[0,0]
                P0,n0=J.ray((x,-0.5,z)); h=SKIN.ray_cast(vec((x,-0.5,z)),Vector((0,1,0))); yb=P0[1]-0.0022 if P0 is not None and P0[1]<0.0 else 9.0; ys=h[0][1]-(0.0085+0.0025*np.clip(t,0,1)) if h[0] is not None else 9.0; y=min(yb,ys); y=np.nan if y>1 else y; k=1-sstep(0.0,0.16,v); G[i,j]=(x,tops[j,1] if k==1 else tops[j,1]*k+y*(1-k),z)
        for j in range(NU): y=G[:,j,1]; ok=~np.isnan(y); G[:,j,1]=np.interp(np.arange(NW),np.flatnonzero(ok),y[ok])                                   # where neither cloth nor skin is
        for _ in range(5):
            a=G.copy(); a[1:-1,1:-1,1]=G[1:-1,1:-1,1]*0.4+0.15*(G[:-2,1:-1,1]+G[2:,1:-1,1]+G[1:-1,:-2,1]+G[1:-1,2:,1]); a[1:-1,0,1]=G[1:-1,0,1]*0.4+0.3*(G[:-2,0,1]+G[2:,0,1]); a[1:-1,-1,1]=G[1:-1,-1,1]*0.4+0.3*(G[:-2,-1,1]+G[2:,-1,1]); G=a
        near=np.exp(-np.clip(np.abs(G[...,0])-0.012,0,1)/0.010); G[...,1]+=(-0.0011 if sg>0 else 0.0011)*near; G[...,1]-=0.0022*np.exp(-((np.linspace(0,1,NU)[None]*1.0)/0.12)**2)*np.clip((G[...,2]-zb)/0.05,0,1)                                        # the free edges stand a little proud
        PANEL[sg]=G; w=np.concatenate([np.zeros((NW,1)),np.cumsum(np.linalg.norm(np.diff(G,axis=1),axis=2),axis=1)],1)*1000; l=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(G[:,0],axis=0),axis=1))])*1000; L=l[-1]; wide=w.max()+2
        def front_paint(a,c,sg=sg,l=l,G=G):
            col,H,ro,ao=cotton(a,c,51.0+sg); z=np.interp(a.ravel(),l,G[:,0,2]).reshape(a.shape); e=c
            for dd in(np.abs(e-4.6),np.abs(e-26.5)): col,H=stitched(col,H,dd,a)
            H=H+0.45*sstep(0,2.0,e)-0.35*sstep(29.4,31.0,e); col,H,ao=line(col,H,ao,e-30.4,0.8,0.20,0.06)
            for zz in BTN:
                r=np.hypot((z-zz)*1000,e-15.0); 
                for ang in(0.6,2.2,3.9): d_=np.abs(np.sin(np.arctan2((z-zz)*1000,e-15.0+1e-6)-ang))*r; H=H-0.55*np.exp(-(d_/2.4)**2)*np.exp(-((r-15)/11.0)**2)*(np.cos(np.arctan2((z-zz)*1000,e-15.0+1e-6)-ang)>0)
                ao=ao*(1-0.35*sstep(7.6,4.8,r))
            return col,H,ro,ao*(1-0.18*sstep(40,75,c))
        FR=at.chart(L+2,wide,min(3.4,1008/(L+2)),front_paint); turned=G[:,:1]+np.array([sg*0.004,0.0016,0]); R=np.concatenate([turned,G],1); wc=np.concatenate([np.full((NW,1),0.2),w+0.8],1); p=at.grid(R,(l+1)[:,None],wc,FR,None,np.array([0,0.2,G[:,:,2].mean()])); p["W"]=J.w(p["V"])
    def pearl(a,c):
        x,y=a-6,c-6; r=np.hypot(x,y); f,m,p=specks(a*2,c*2,71.0); col=np.float32([0.60,0.60,0.575])*(0.95+0.05*m+0.03*f)[...,None]; hole=np.minimum.reduce([np.hypot(x-sx*1.15,y-sy*1.15) for sx in(1,-1) for sy in(1,-1)]); m_=sstep(0.75,0.50,hole); col=col*(1-0.8*m_)[...,None]; th=sstep(0.45,0.2,np.abs(np.abs(x)-1.15))*(np.abs(y)<1.15); col=col*(1-th[...,None])+carrick.COTTON*0.9*th[...,None]; return col,0.35*np.exp(-((r-4.3)/0.8)**2)-0.4*m_+0.25*th,np.full(a.shape,0.42)+0.03*f,1-0.5*m_
    PB=at.chart(12,12,12.0,pearl); prof=[(0.3,2.0),(2.4,2.0),(3.7,2.3),(4.8,2.3),(5.4,1.7),(5.5,0.8),(5.0,-0.6)]
    for i,zz in enumerate(BTN): G=PANEL[1]; k=np.abs(G[:,0,2]-zz).argmin(); j=np.abs(G[k,:,0]-0.0005).argmin(); n=nrm(np.cross(G[k,min(j+1,NU-1)]-G[k,max(j-1,0)],G[max(k-1,0),j]-G[min(k+1,NW-1),j])); n=n if n[1]<0 else -n; p0=np.array([0.0,np.interp(0.0,G[k,:,0],G[k,:,1]),zz]); disc(at,PB,p0,n,Z_,prof,turn=0.3*i,weight=J.w(p0[None]))
    j=2; p0=stand[3,j]*0.55+stand[2,j]*0.45; n=nrm(dirn[j]); disc(at,PB,p0+n*0.0010,n,nn,prof,weight=J.w(p0[None]))                                    # the one that is undone, on the end of the band
    shirt=len(at.parts)
    # --- cuffs
    def cuff_paint(a,c):
        col,H,ro,ao=cotton(a,c,41.0); e=np.where(c<28,28-c,c-28); col,H=stitched(col,H,np.where(c>28,np.abs(e-4.5),99.0),a); lap=np.where(c>26,a-176,99.0); col,H,ao=line(col,H,ao,np.where(np.abs(lap)<20,lap,99.0),0.8,0.30,0.10); H=H+0.6*sstep(-0.6,0.6,lap)*np.exp(-np.clip(lap,0,None)/25)*(np.abs(lap)<60); return col,H,ro,ao*(1-0.6*sstep(16,0,c))*(1-0.5*sstep(44,60,c))
    CU=at.chart(214,62,3.7,cuff_paint); gc=np.radians(np.linspace(0,360,49)); N_=bones()
    for sd,sg,back in(("l",1,0.0205),("r",-1,-0.0015)):
        W0,E0=b.h("hand_"+sd),b.h("lowerarm_"+sd); f_=nrm(W0-E0); W0=W0-f_*(back+0.0055); up=nrm(Z_-(Z_@f_)*f_); si=np.cross(f_,up)*sg; q_=b.V-W0; t_=q_@f_; r_=q_-np.outer(t_,f_); m_=(np.abs(t_+0.004)<0.010)&(np.linalg.norm(r_,axis=1)<0.06); an=np.arctan2(r_[m_]@si,r_[m_]@up); rd=np.linalg.norm(r_[m_],axis=1); rad=np.array([np.percentile(rd[np.abs((an-t+np.pi)%(2*np.pi)-np.pi)<0.35],85) for t in gc]); rad=np.convolve(np.concatenate([rad[-4:-1],rad,rad[1:4]]),np.ones(7)/7,"valid"); d_=np.cos(gc)[:,None]*up+np.sin(gc)[:,None]*si
        prof2=[(-0.030,0.0040),(-0.010,0.0046),(-0.0012,0.0052),(0.0,0.0060),(-0.0010,0.0070),(-0.010,0.0072),(-0.034,0.0060)]; cv_=[2.0,20.0,26.0,28.0,30.0,42.0,61.0]; wob=0.0005*np.sin(gc*3+1); R=np.array([W0+f_*(t+wob)[:,None]+d_*(rad+o)[:,None] for t,o in prof2]); lo,hi=R[:4],R[3:]; ga_=gc/(2*np.pi)*212+1
        p=at.grid(lo,ga_[None],np.array(cv_[:4])[:,None],CU); p["T"]=p["T"][:,::-1] if (cross(p["V"],p["T"])*(p["V"][p["T"]].mean(1)-W0)).sum()>0 else p["T"]; h_=at.grid(hi,ga_[None],np.array(cv_[3:])[:,None],CU,None,W0-f_*0.01); tw="lowerarm_twist_01_"+sd; tw=tw if tw in N_ else "lowerarm_"+sd
        for p_ in(p,h_): t=np.clip(((p_["V"]-W0)@f_+0.010)/0.022,0,1)[:,None]*(0.25 if sd=="l" else 0.45); ww=J.w(W0[None]-f_*0.026); hd=np.zeros((1,len(N_))); hd[0,N_.index("hand_"+sd)]=1; p_["W"]=ww*(1-t)+hd*t
    # --- horn buttons at the slit of each sleeve
    def horn(a,c):
        x,y=a-9,c-9; r=np.hypot(x,y); f,m,p=specks(a*1.6,c*1.6,81.0); col=np.float32([0.0150,0.0145,0.0170])*(1+0.35*m+0.25*np.sin((x*0.8+y*0.5)*1.1+2*f))[...,None]; hole=np.minimum.reduce([np.hypot(x-sx*1.5,y-sy*1.5) for sx in(1,-1) for sy in(1,-1)]); m_=sstep(0.95,0.65,hole); th=sstep(0.55,0.25,np.abs(np.abs(x)-1.5))*(np.abs(y)<1.5); col=col*(1-0.6*m_)[...,None]; col=col*(1-th[...,None])+carrick.NAVY*0.9*th[...,None]; return np.clip(col,0.004,1),0.5*np.exp(-((r-6.0)/1.1)**2)-0.5*m_+0.3*th,np.full(a.shape,0.44)+0.05*f,1-0.5*m_
    HB=at.chart(18,18,9.0,horn); prof=[(0.3,2.2),(3.4,2.2),(5.0,2.7),(6.3,2.9),(7.2,2.4),(7.5,1.4),(6.9,-0.8)]
    for i,sg in((1,1),(2,-1)):
        m=np.flatnonzero(J.reg==i); w_=np.radians((J.ro[m]+90+540)%360-180)*J.ra[m]; end=J.info["L"]-(45 if sg>0 else 25); kd=cKDTree(np.column_stack([J.al[m],w_]))
        for k in range(4): d,j=kd.query([end-13-15.5*k,7.5],k=6); q=1/(d+0.4)**2; q/=q.sum(); p0=(J.X[m[j]]*q[:,None]).sum(0); n=nrm((J.N[m[j]]*q[:,None]).sum(0)); a=nrm(b.h("lowerarm_"+("l" if sg>0 else "r"))-b.h("hand_"+("l" if sg>0 else "r"))); disc(at,HB,p0+n*0.0048,n,a,prof,turn=0.5*k,weight=J.w(p0[None]))
    # --- the jacket's collar and lapels: one strip along the line where they fold, from the button up round the neck and down again
    zv=K.zv/1000; LEAF=bvh(o_.reshape(-1,3),[t for t in tris([(i*NC+j,i*NC+j+1,(i+1)*NC+j+1,(i+1)*NC+j) for i in range(NV-1) for j in range(NC-1)])]); LT=np.array([t for t in tris([(i*NC+j,i*NC+j+1,(i+1)*NC+j+1,(i+1)*NC+j) for i in range(NV-1) for j in range(NC-1)])]); LN=leafN.reshape(-1,3)[LT].mean(1); LN/=np.linalg.norm(LN,axis=1,keepdims=True)
    def front(x,z):
        """The jacket's front, or where it is cut open what it would be: a finger's breadth off the skin."""
        p,n=J.ray((x,-0.5,z))
        if p is None or p[1]>0: h=SKIN.ray_cast(vec((x,-0.5,z)),Vector((0,1,0))); p,n=np.array(h[0])-np.array([0,0.0125,0]),nrm(np.array(h[1])*(1 if h[1][1]<0 else -1))
        return p,n
    def lower(sg):
        o=[]
        for z in np.linspace(zv+0.004,cn[2]-0.058,24): p,n=front(sg*(half(z)+0.0010),z); o.append((p+n*(0.0078+0.0040*sstep(zv+0.02,cn[2]-0.09,z)),0.0,z))
        return o
    gr=np.linspace(50,180,30); RB,_,_=b.ring(cn+nn*0.010,nn,np.concatenate([gr,-gr])); up_=[]
    for sg,rb in((1,RB[:30]),(-1,RB[30:])):
        rb=blend(rb,2.0); o=[]
        for a,r in zip(gr,rb): t=np.radians(sg*a); d=np.cos(t)*fr+np.sin(t)*le; h=np.interp(a,[50,70,95,140,180],[-0.0120,-0.0045,0.0050,0.0145,0.0180]); o.append((cn+d*(r+0.0255+0.0015*np.cos(t))+nn*h,sstep(48,92,a),9.0))
        up_.append(o)
    way=lower(1)+up_[0]+up_[1][::-1][1:]+lower(-1)[::-1]; Q=np.array([p for p,_,_ in way]); kn=np.array([k for _,k,_ in way]); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]); NS=133; e=np.linspace(0,s[-1],NS); Q=np.column_stack([np.interp(e,s,Q[:,i]) for i in range(3)]); kn=np.interp(e,s,kn); keep=Q.copy(); Q=blend(Q,1.9); Q[:2],Q[-2:]=keep[:2],keep[-2:]
    T_=np.gradient(Q,axis=0); T_/=np.linalg.norm(T_,axis=1,keepdims=True); D=np.zeros_like(Q); NQ=np.zeros_like(Q); sgn=np.sign(Q[:,0])
    for j in range(NS):
        p,n=J.near(Q[j],0.2); a=np.cross(n,T_[j]); a=a if a[0]*sgn[j]>0 else -a; d=nrm((Q[j]-cn)-((Q[j]-cn)@nn)*nn); D[j]=nrm(nrm(a)*(1-kn[j])+(-nn*0.86+d*0.50)*kn[j]); NQ[j]=nrm(n*(1-kn[j])+(d*0.8+nn*0.5)*kn[j])
    D=blend(D,3.0); D/=np.linalg.norm(D,axis=1,keepdims=True); NQ=blend(NQ,3.0); NQ/=np.linalg.norm(NQ,axis=1,keepdims=True); up=np.clip((Q[:,2]-zv)/0.050,0,1); WD=(0.064*(1-np.exp(-np.clip(Q[:,2]-zv,0,1)/0.045)))*(1-kn)+0.0425*kn; WD=blend(WD,2.0); NV2=12; v2=np.linspace(0,1,NV2)**1.15; strip_=np.array([Q+D*(WD*v)[:,None]+NQ*(0.0032*np.sin(min(v*7,1)*np.pi/2)-0.0032)*(1 if v>0 else 0) for v in v2])
    pull=np.outer(v2>0.2,1-kn)*0.5+np.outer(np.clip((v2-0.35)/0.4,0,1),kn)*0.45; strip_=settle_on(strip_,np.outer(np.ones(NV2),0.0076+0.0*kn),0.07,1,10,pull,(LEAF,LN,0.0058)); VX,VN,VT,vr=vest_(); vt=cKDTree(VX)
    for _ in range(3):                                                                    # and nowhere through the vest that lies on it
        d,j=vt.query(strip_.reshape(-1,3)); s_=((strip_.reshape(-1,3)-VX[j])*VN[j]).sum(1); m=np.clip((vr[j]+0.001)/0.005,0,1)*(d<0.03); dd=(-VN[j]*(np.clip(s_+0.0052,0,0.012)*m)[:,None]).reshape(strip_.shape)*(1-kn)[None,:,None]; strip_[1:]+=dd[1:]
    N=gridn(strip_); f_=np.sign((N*NQ[None]).sum()); N=N*f_; th=0.0013; o_=strip_+N*th*np.minimum(1,v2*9)[:,None,None]; i_=strip_-N*th*1.1; la=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))])*1000; lc=np.concatenate([np.zeros((1,NS)),np.cumsum(np.linalg.norm(np.diff(strip_,axis=0),axis=2),axis=0)])*1000; H_=la[-1]/2; IN=16.0
    face=[Q-NQ*0.0112*(1-kn)[:,None]-D*0.0022*(1-kn)[:,None]-(nn*0.024+NQ*0.0030)*kn[:,None],Q-NQ*0.0050*(1-kn)[:,None]-D*0.0022*(1-kn)[:,None]-(nn*0.010+NQ*0.0042)*kn[:,None],Q-NQ*0.0014-D*0.0016]; gz=cn[2]-0.052; ig=[np.abs(la-np.interp(gz,Q[:NS//2,2][:40],la[:40])).argmin(),0]; ga2=la[ig[0]]
    def lapel(a,c,tail):
        """a: from the middle of the back, or for the other side towards it"""
        x=(H_+a if tail else a); q=specked(x,c,91.0); fromend=np.minimum(x,2*H_-x); u,v=c+0.0*x,x; col,H,ro=carrick.wool(q,u,v); ao=np.ones(a.shape); H=H+0.05*q.fine+0.18*q.mid; W_=np.interp(x.ravel(),la,lc[-1]).reshape(x.shape)+IN; edge=W_-c; col,H,ao=line(col,H,ao,np.where(c>IN+2,fromend-ga2-0.16*(c-IN),99.0),0.9,0.55,0.14)
        d=np.where(c>IN+3,np.abs(edge-4.0),99.0); t,hh,_,gg=thread(d,x,pitch=6.0,length=1.3,w=0.28); H=H+0.12*hh-0.05*gg; ao=ao*(1-0.55*sstep(IN*0.75,0.0,c)); return col,H,ro,ao
    LA=[at.chart(H_+3,IN+lc[-1].max()+4,min(4.1,2030/(H_+3)),lambda a,c,k=k: lapel(a-1.5,c,k)) for k in(False,True)]; full=np.array(face+[o_[i] for i in range(NV2)]+[strip_[-1]+(strip_[-1]-strip_[-2])*0.10,i_[-1],i_[-2],i_[-4]]); c_all=np.concatenate([np.array([[1.0],[6.0],[IN-2.5]])*np.ones((1,NS)),IN+lc,np.array([IN+lc[-1]+0.8,IN+lc[-1]+0.4,IN+lc[-2],IN+lc[-4]])]); m_=NS//2
    for k,sl in((0,slice(0,m_+1)),(1,slice(m_,NS))):
        p=at.grid(full[:,sl],(la[sl]-(H_ if k else 0)+1.5)[None],np.clip(c_all[:,sl],0.3,LA[k].h-0.3),LA[k]); G=full[:,sl]; n=cross(p["V"],p["T"]); r=p["T"].min(1)//G.shape[1]; ok=(r>=4)&(r<NV2); f=(n*np.repeat(N[:,sl].reshape(-1,3)[None],1,0)[0][np.clip(p["T"][:,0]-3*G.shape[1],0,NV2*G.shape[1]-1)])[ok].sum(); p["T"]=p["T"][:,::-1] if f<0 else p["T"]; p["W"]=J.w(p["V"])
    print(la[-1],[(round(c.w),round(c.h),round(c.d,2),round(c.w*c.d),round(c.h*c.d)) for c in at.charts]); used=at.bake("Carrick_Linen"); pickle.dump(dict(parts=at.out(),names=J.names,name="Carrick_Linen"),open("out/carrick_linen.pkl","wb"),protocol=4); print("linen",len(at.parts),"parts",sum(len(p["T"]) for p in at.parts),"tris; charts to",used,"of 2048; neck",cn.round(4),"strip",round(la[-1]),"mm")
# --- the shoes -----------------------------------------------------------------------------------------------------------------------------------------------------------
AN=b.h("foot_l"); AX=(b.h("ball_l")-AN)[:2]; AX=AX/np.linalg.norm(AX); CX=np.array([-AX[1],AX[0]]); CX=CX if CX[0]>0 else -CX; HEEL,TIP=-70.0,240.0                                # the left foot's own axes: along it from the ankle, across it to the outside
def rim_(al):
    """The outline on which the upper meets the sole: its outer and its inner edge at a place along the foot (mm)."""
    al=np.clip(np.asarray(al,float),HEEL,TIP); t=[-36,-10,20,50,80,105,130,150,165]; L=np.interp(al,t,[37.6,39.5,41.5,46.5,53.0,56.6,56.8,54.2,50.5]); M=np.interp(al,t,[-27.6,-29.0,-29.5,-31.0,-36.0,-41.0,-44.4,-45.6,-45.5]); u=np.clip((al-165)/75,0,1); c=-8.5; L=np.where(al>165,c+(50.5-c)*np.clip(1-u**2.15,0,1)**0.56,L); M=np.where(al>165,c+(-45.5-c)*np.clip(1-u**2.7,0,1)**0.52,M); h=np.sqrt(np.clip(1-((-36-al)/34)**2,0,1)); L=np.where(al<-36,5+32.6*h,L); M=np.where(al<-36,5-32.6*h,M); return L,M
feather=lambda al: np.interp(al,[-70,25,62,105,175,240],[4.0,3.0,-5.0,-12.0,-12.0,-5.5])
def upper(al,th):
    """A point of the upper: th 0 at its outer foot, pi at its inner one, over the instep. -> across, height (mm)"""
    al=np.asarray(al,float); L,M=rim_(al); zb=feather(al); zt=np.interp(al,[-70,-66,-58,-45,-20,20,45,65,80,95,110,125,140,155,170,185,200,214,226,234,238,240],[56,66,84,112,128,128,121,108,96,84.5,74,64.5,56.5,50,45.5,41.5,38,33.5,26,16.5,8,-4]); n=np.interp(al,[-70,-20,30,80,130,190,240],[2.5,2.4,2.2,2.0,2.2,2.5,2.3]); m=np.interp(al,[-70,-20,30,80,130,190,240],[2.8,2.4,2.0,1.75,1.95,2.35,2.2])
    co,si=np.cos(th),np.clip(np.sin(th),0,1); f=np.sign(co)*np.abs(co)**(2/n); h=si**(2/m); c,w=(L+M)/2,(L-M)/2; lean=np.interp(al,[30,70,110,150,200],[0,-5,-6.5,-4,0]); z=zb+(zt-zb)*h; tuck=1-0.055*np.exp(-(z-zb)/4.5)+0.018*np.exp(-((z-zb-14)/9.0)**2); return c+w*f*tuck+lean*h*h,z
def placed(al,cr,z,sg):
    q=np.stack([AN[0]+(AX[0]*al+CX[0]*cr)/1000,AN[1]+(AX[1]*al+CX[1]*cr)/1000,np.asarray(z)/1000],-1); q[...,0]*=sg; return q
def shoes():
    at=Atlas(2048,(0.014,0.014,0.015)); N_=bones(); CAP=lambda cr: 187.0-0.0042*(cr+2.0)**2; BLACK=np.float32([0.0125,0.0122,0.0128]); SOCK=np.float32([0.0110,0.0120,0.0190]); r=np.random.default_rng(12)
    def weigh(P,al,sd):
        w=np.zeros((len(P),len(N_))); k=np.clip((al-118)/50,0,1); k=k*k*(3-2*k); z=P[:,2]*1000; u=np.clip((z-88)/45,0,1)*0.7*(al<60); i=lambda n: N_.index(n+"_"+sd); w[:,i("ball")]=k*(1-u); w[:,i("foot")]=(1-k)*(1-u); w[:,i("calf")]=u; return w
    drops=[(206.0,6.0,8.6)]+[(206+rr*np.cos(a),6+rr*np.sin(a)*1.1,s) for a,rr,s in zip(r.uniform(0,2*np.pi,26),7.5+24*r.random(26)**1.4,0.7+2.1*r.random(26)**2.4)]
    def leather(a,c,left):
        al,th=a+HEEL,np.pi*np.clip(c/230,0,1); cr,z=upper(al,th); Ps=np.stack([al,cr,z],-1).reshape(-1,3); nz=lambda k,o: noise(Ps/k+o).reshape(a.shape); f,m,p=nz(6.0,3),nz(30.0,7),nz(1.1,11); col=BLACK*(1+0.06*f+0.08*m+0.05*p)[...,None]; H=0.030*p+0.05*f+0.16*m; ro=0.465+0.03*m+0.025*f+0.02*p; ao=np.ones(a.shape); cap=al-CAP(cr); mid=np.interp(al,[30,70,110,150],[1,3,2,2]); x=cr-mid                 # x: from the middle of the instep
        H=H+1.0*sstep(-0.6,0.6,cap)*np.exp(-np.clip(cap,0,None)/40); col,H,ao=line(col,H,ao,cap+0.5,0.8,0.5,0.15)
        for d in(cap-2.4,cap-4.6): col,H=stitched(col,H,np.where((z>feather(al)+3),d,99.0),cr,pitch=1.9,length=1.4,w=0.26)
        for d in(np.hypot(((cr+30)%12.5)-6.25,(cap-9.0))-1.05,): k=sstep(0.35,-0.25,d)*(z>feather(al)+8); col=col*(1-0.65*k)[...,None]; H=H-0.55*k; ao=ao*(1-0.5*k)                              # the punched row along the cap
        wr=np.exp(-((al-137)/15.0)**2)*sstep(22,40,z-feather(al)); q=np.stack([al/7.5+0.02*x,x/34,z/60],-1).reshape(-1,3); w=ridge(q).reshape(a.shape); H=H-0.42*wr*np.clip(w,0,1)**3; ro=ro+0.05*wr; col=col*(1+0.22*wr*np.clip(w,0,1)**2)[...,None]            # it bends there when he walks
        face=np.interp(al,[40,60,112,121],[7.5,5.5,2.2,0.0]); slit=np.abs(x)-face; ton=sstep(0.4,-0.4,slit)*(al<121)*(al>20); H=H-1.1*ton; col=col*(1-0.35*ton)[...,None]; ao=ao*(1-0.55*ton); wing=np.abs(np.hypot(np.clip(al-118,0,None)*1.0,0)+0)*0
        for d,k in((slit-2.6,al),(slit-19.0,al)): col,H=stitched(col,H,np.where((al<119)&(al>30),d,99.0),k,pitch=1.9,length=1.4,w=0.26)
        va=np.where(al>118,99.0,99.0); quarter=np.abs(al-(72-0.55*(z-feather(al))+18*sstep(26,60,z-feather(al)))); far=np.abs(x)>26; col,H,ao=line(col,H,ao,np.where(far&(al<110),quarter,99.0),0.8,0.45,0.14); col,H=stitched(col,H,np.where(far&(al<110),quarter-2.4,99.0),z,pitch=1.9,length=1.4,w=0.26)
        for e_ in(112.0,100.0,88.0,76.0): d=np.hypot(al-e_,np.abs(x)-(np.interp(e_,[40,60,112],[7.5,5.5,2.2])+6.5)); k=sstep(1.9,1.4,d); col=col*(1-0.5*k)[...,None]; H=H-0.6*k; ao=ao*(1-0.5*k)
        line_=np.interp(al,[-70,-40,0,35,60],[62,58,50,56,84]); s=sstep(-0.8,0.8,z-line_)*(al<62); rib=0.5+0.5*np.sin(cr*2*np.pi/2.3+0.0*al) if False else 0.5+0.5*np.sin(np.arctan2(cr,al+4)*62); col=col*(1-s[...,None])+SOCK*(0.75+0.5*rib)[...,None]*s[...,None]; ro=ro*(1-s)+0.93*s; H=H+0.35*rib*s; col,H=stitched(col,H,np.where(al<60,z-line_+3.0,99.0),al,pitch=1.9,length=1.4,w=0.26)
        ao=ao*(1-0.55*np.exp(-(z-feather(al))/2.6)); bright=np.clip(0.5*np.exp(-((al-212)/26)**2)*sstep(12,30,z-feather(al)),0,1); ro=ro-0.045*bright                                                                    # brushed a little more over the toes
        if left:
            g=1.6*nz(4.0,21)+0.7*nz(1.6,27); d=np.min([np.hypot((al-x0)*(0.92 if i==0 else 1),cr-y0)-s0-g*min(1.0,s0/4.0) for i,(x0,y0,s0) in enumerate(drops)],0); run=np.hypot(np.clip(np.abs(al-214)-9,0,None),(cr-(8+0.35*(al-206)))*1.7)-2.6-0.7*g; d=np.minimum(d,run); k=sstep(0.45,-0.35,d)*(1-s); mud=np.float32([0.205,0.196,0.178])*(0.92+0.10*f+0.10*p+0.22*sstep(-1.6,0.0,d))[...,None]; col=col*(1-k[...,None])+mud*k[...,None]; ro=ro*(1-k)+0.92*k; H=H+k*(0.55*(1-np.exp(np.clip(d,-6,0)/1.3))+0.10*p); ao=ao*(1-0.15*np.exp(-(np.clip(d,0,None)/1.2)**2))
            film=0.10*np.exp(-(np.clip(d,0,None)/7.0)); col=col*(1-film[...,None])+mud*film[...,None]
        return np.clip(col,0.004,1),H,np.clip(ro,0.40,0.95),ao
    st=np.concatenate([HEEL+34*(1-np.cos(np.linspace(0,np.pi/2,10)))[:-1],np.linspace(-36,165,30)[:-1],165+75*np.sin(np.linspace(0,np.pi/2,15))]); tt=np.linspace(0,np.pi,45); A2,T2=np.meshgrid(st,tt,indexing="ij"); cr,z=upper(A2,T2); UP={}
    for sg,left in((1,True),(-1,False)):
        ch=at.chart(310,230,3.8,lambda a,c,left=left: leather(a,c,left)); R=placed(A2,cr,z,sg); cen=placed(np.array(60.0),np.array(6.0),np.array(20.0),sg); p=at.grid(R,(A2-HEEL),(T2/np.pi*230),ch,None,cen); p["W"]=weigh(p["V"],A2.ravel(),"l" if sg>0 else "r"); UP[sg]=R
    # sole and heel: closed loops round the foot
    e=np.concatenate([HEEL+34*(1-np.cos(np.linspace(0,np.pi/2,13)))[:-1],np.linspace(-36,165,34)[:-1],165+75*np.sin(np.linspace(0,np.pi/2,19))]); L,M=rim_(e); lo=np.concatenate([np.column_stack([e,L]),np.column_stack([e,M])[::-1][1:-1]]); lo=np.vstack([lo,lo[:1]]); d=np.gradient(lo,axis=0); d[0]=d[-1]=(lo[1]-lo[-2])/2; nl=np.column_stack([-d[:,1],d[:,0]]); nl/=np.maximum(np.linalg.norm(nl,axis=1,keepdims=True),1e-9); c0=lo.mean(0); nl=nl if (nl*(lo-c0)).sum()>0 else -nl; run=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(lo,axis=0),axis=1))]); LP=run[-1]
    def edge_paint(a,c):
        f,m,p=specks(a,c,61.0); col=np.float32([0.0135,0.0130,0.0132])*(1+0.10*m+0.10*p)[...,None]; H=0.03*p+0.05*f; ro=np.full(a.shape,0.52)+0.03*m; ao=1-0.45*sstep(6.0,1.0,c); col,H=stitched(col,H,c-6.8,a,pitch=3.0,length=2.4,w=0.42); col=col+(np.float32([0.030,0.026,0.020])*np.exp(-((c-6.8)/0.5)**2)[...,None]*0.5); col,H,ao=line(col,H,ao,c-13.8,0.45,0.45,0.10); under=sstep(20.5,22.0,c); col=col*(1-under[...,None])+np.float32([0.060,0.043,0.028])*(0.8+0.25*m+0.2*f)[...,None]*under[...,None]; return np.clip(col,0.004,1),H,ro*(1-under)+0.78*under,ao
    ED=at.chart(LP+2,34,2030/(LP+2),edge_paint)
    def stack_paint(a,c):
        f,m,p=specks(a,c,65.0); lay_=np.abs(((c-2.0)%4.6)-2.3); col=np.float32([0.0140,0.0132,0.0130])*(1+0.12*m+0.12*p)[...,None]; H=0.03*p-0.10*np.exp(-((2.3-lay_)/0.35)**2); rub=sstep(15.4,16.2,c); col=col*(1-0.25*rub)[...,None]; return col,H,np.full(a.shape,0.52)+0.18*rub+0.03*m,1-0.30*sstep(5,0,c)-0.25*sstep(17,23,c)
    HL=at.chart(260,28,3.2,stack_paint)
    for sg in(1,-1):
        sd="l" if sg>0 else "r"; al,cr_=lo.T; ex=np.interp(al,[-70,-40,30,62,95,240],[1.6,1.4,1.0,1.6,4.2,4.4]); zs=feather(al); th=np.interp(al,[-70,30,80,240],[5.0,5.0,6.4,6.6]); rows=[]; cs=[]
        for off,dz,c in((-7.0,0.6,0.5),(ex-0.9,0.5,8.5),(ex+0.1,-0.4,10.2),(ex+0.4,-0.5*th,13.2),(ex+0.1,-th+0.8,16.6),(ex-1.0,-th,18.2),(-9.0,-th,26.0),(-26.0,-th,33.0)): q=lo+nl*np.broadcast_to(off,(len(lo),))[:,None]; q=q if np.ndim(off) or off>-20 else np.column_stack([q[:,0],q[:,1]*0.35+3]); rows.append(placed(q[:,0],q[:,1],zs+dz,sg)); cs.append(c)
        cen=placed(np.array(80.0),np.array(5.0),np.array(-8.0),sg); R=np.array(rows); p=at.grid(R,(run+1)[None],np.array(cs)[:,None],ED); n=cross(p["V"],p["T"]); k=p["T"].min(1)//R.shape[1]; g=(n*(p["V"][p["T"]].mean(1)-cen))[(k>=2)&(k<4)].sum(); p["T"]=p["T"][:,::-1] if g<0 else p["T"]; p["W"]=weigh(p["V"],np.tile(al,R.shape[0]),sd)
        h=np.concatenate([HEEL+34*(1-np.cos(np.linspace(0,np.pi/2,11)))[:-1],np.linspace(-36,16,8)]); L2,M2=rim_(h); hl=np.concatenate([np.column_stack([h,L2])[::-1],np.column_stack([h,M2])[1:]]); br=np.column_stack([16-3.5*np.sin(np.linspace(0,np.pi,9)),np.linspace(M2[-1],L2[-1],9)]); hl=np.vstack([hl,br[1:]]); d=np.gradient(hl,axis=0); d[0]=d[-1]=(hl[1]-hl[-2])/2; nh=np.column_stack([-d[:,1],d[:,0]]); nh/=np.maximum(np.linalg.norm(nh,axis=1,keepdims=True),1e-9); c0=hl.mean(0); nh=nh if (nh*(hl-c0)).sum()>0 else -nh; rh=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(hl,axis=0),axis=1))]); zt=feather(hl[:,0])-4.8
        rows=[placed(*(hl+nh*o).T,np.full(len(hl),zz) if not np.ndim(zz) else zz,sg) for o,zz in((-0.4,zt),(-0.9,zt*0.5-8.0),(-0.6,-20.6),(-1.4,-22.0))]+[placed(c0[0]+(hl[:,0]-c0[0])*0.05,c0[1]+(hl[:,1]-c0[1])*0.05,np.full(len(hl),-22.0),sg)]; p=at.grid(np.array(rows),(rh/rh[-1]*256+1)[None],np.array([1.0,9.0,17.5,19.5,27.0])[:,None],HL,None,placed(np.array(c0[0]),np.array(c0[1]),np.array(-8.0),sg)); p["W"]=weigh(p["V"],np.full(len(p["V"]),0.0),sd)
    # laces: waxed cotton, straight across
    def lace(a,c): f,m,p=specks(a,c,69.0); w=0.5+0.5*np.sin(a*2*np.pi/1.5)*np.sin(c*2*np.pi/1.7); return np.float32([0.0150,0.0148,0.0155])*(0.75+0.5*w+0.1*p)[...,None],0.10*w,np.full(a.shape,0.80),np.ones(a.shape)
    LC=at.chart(40,12,8.0,lace); g=np.linspace(0,2*np.pi,11)
    for sg in(1,-1):
        for e_ in(112.0,100.0,88.0,76.0):
            face=np.interp(e_,[40,60,112],[7.5,5.5,2.2])+6.5; P_=[]
            for u in np.linspace(-1,1,15):
                x=np.interp(e_,[30,70,110,150],[1,3,2,2])+u*face; th=np.linspace(0.6,2.5,60); c_,z_=upper(np.full(60,e_),th); o=np.argsort(c_); z0=np.interp(x,c_[o],z_[o]); lift=2.0*(1-np.abs(u)**6)-1.2*np.abs(u)**8; P_.append((e_+0.9*u*(1 if e_%24 else -1),x,z0+lift))
            P_=np.array(P_); rows=np.array([placed(q[0]+np.cos(g)*1.75,np.full(11,q[1]),q[2]+np.sin(g)*1.0,sg) for q in P_]); w=np.linspace(1,39,15); p=at.grid(rows,w[:,None],(g/(2*np.pi)*11+0.5)[None],LC); cen=np.array([placed(np.array(q[0]),np.array(q[1]),np.array(q[2]),sg) for q in P_]).repeat(11,0); p["T"]=p["T"][:,::-1] if (cross(p["V"],p["T"])*(p["V"][p["T"]].mean(1)-cen[p["T"][:,0]])).sum()<0 else p["T"]; p["W"]=weigh(p["V"],np.full(len(p["V"]),e_),"l" if sg>0 else "r")
    used=at.bake("Carrick_Shoes"); pickle.dump(dict(parts=at.out(),names=N_,name="Carrick_Shoes"),open("out/carrick_shoes.pkl","wb"),protocol=4)
    V=np.vstack([UP[1].reshape(-1,3),UP[-1].reshape(-1,3)]); m,n=UP[1].shape[:2]; F=np.array([(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(1,m-2) for j in range(n-1)]); F=np.vstack([F,F[:,::-1]+m*n]); np.savez("out/carrick_ankle.npz",X=V,start=V,F=F); print("shoes",len(at.parts),"parts",sum(len(p["T"]) for p in at.parts),"tris; charts to",used,"of 2048; from",V.min(0).round(3),"to",V.max(0).round(3))
# --- the watch -----------------------------------------------------------------------------------------------------------------------------------------------------------
def watch():
    at=Atlas(1024,(0.30,0.30,0.31)); W=b.h("hand_l"); E=b.h("lowerarm_l"); f_=nrm(W-E); F=nrm(b.h("middle_01_l")-W); T1=b.h("index_01_l")-b.h("pinky_01_l"); T1=nrm(T1-(T1@F)*F); PA=np.cross(F,T1); PA=PA if PA@(b.h("index_03_l")-b.h("index_01_l"))>0 else -PA; up=nrm(-PA-(-PA@f_)*f_); si=nrm(np.cross(f_,up)); C=W-f_*0.0135                                                    # up: off the back of the wrist
    q=b.V-C; t=q@f_; r_=q-np.outer(t,f_); m=(np.abs(t)<0.011)&(np.linalg.norm(r_,axis=1)<0.06); an=np.arctan2(r_[m]@si,r_[m]@up); rd=np.linalg.norm(r_[m],axis=1); NG=97; g=np.linspace(0,2*np.pi,NG); rad=np.array([np.percentile(rd[np.abs((an-x+np.pi)%(2*np.pi)-np.pi)<0.22],90) for x in g]); k=np.exp(-(np.arange(-5,6)/2.4)**2); k/=k.sum(); rad=np.convolve(np.concatenate([rad[-6:-1],rad,rad[1:6]]),k,"valid"); d_=np.cos(g)[:,None]*up+np.sin(g)[:,None]*si; sag=0.0016*(1-np.cos(g))/2; r0=rad+0.0008+sag
    STEEL=np.float32([0.500,0.500,0.495]); per=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(d_*(r0+0.0025)[:,None],axis=0),axis=1))])*1000; LB=per[-1]; NL=round(LB/7.6); pitch=LB/NL
    def band(a,c):
        f,m_,p=specks(a,c,31.0); x=c-14.0; row=np.where(np.abs(x)<3.2,0.0,0.5); u=(a/pitch+row)%1.0; gap=np.minimum(u,1-u)*pitch; side=np.minimum.reduce([np.abs(np.abs(x)-3.2),]); cut=np.maximum(np.exp(-(gap/0.30)**2)*(np.abs(x)<9.9),np.exp(-(side/0.24)**2)); brush=noise(np.stack([a*0.12,c*9.0,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); mid_=np.abs(x)<3.2; col=STEEL*(1-0.72*cut)[...,None]*(1+0.05*m_)[...,None]; ro=np.where(mid_,0.27,0.40)+0.05*brush+0.03*f+0.2*cut; crown=-0.030*np.where(mid_,x*x*0.35,(np.abs(x)-6.3)**2*0.25); return col,crown-0.42*cut+0.012*brush*(~mid_),np.clip(ro,0.2,0.9),1-0.6*cut,np.full(a.shape,1.0)
    BD=at.chart(LB+2,28,1012/(LB+2),band); hw=np.interp(np.minimum(g,2*np.pi-g),[0.0,0.62,1.4,np.pi],[10.0,10.0,9.0,8.0])/1000; ro_=[(-1.0,0.0000,2.0),(-1.0,0.0016,4.0),(-0.93,0.0024,5.0),(-0.45,0.0027,9.5),(0.45,0.0027,18.5),(0.93,0.0024,23.0),(1.0,0.0016,24.0),(1.0,0.0,26.0)]; R=np.array([C+f_*(s*hw)[:,None]+d_*(r0+h)[:,None] for s,h,_ in ro_]); p=at.grid(R,(per+1)[None],np.array([c for *_,c in ro_])[:,None],BD); n=cross(p["V"],p["T"]); kk=p["T"].min(1)//NG; p["T"]=p["T"][:,::-1] if (n*(p["V"][p["T"]].mean(1)-C))[(kk>=2)&(kk<5)].sum()<0 else p["T"]
    TOP=r0[0]; P0=C+up*(TOP-0.0006); CS=40.0
    def face(a,c):
        """Seen from above, twelve o'clock towards his elbow's outer side as he reads it: a grey white dial, steel bars, two blue hands at twenty past eleven."""
        x,y=a-21.5,c-21.5; r=np.hypot(x,y); an=np.degrees(np.arctan2(x,y))%360; f,m_,p=specks(a,c,37.0); sun=noise(np.stack([np.cos(np.radians(an))*14,np.sin(np.radians(an))*14,np.zeros_like(a)],-1).reshape(-1,3)).reshape(a.shape); dial=sstep(15.9,15.6,r); col=STEEL*np.ones(a.shape+(1,),np.float32); metal=np.ones(a.shape); ro=np.where(r<17.3,0.22,0.33)+0.03*f; H=np.zeros(a.shape); ao=np.ones(a.shape)
        col=col*(1-dial[...,None])+np.float32([0.560,0.565,0.560])*(1+0.05*sun)[...,None]*dial[...,None]; metal=metal*(1-dial); ro=ro*(1-dial)+0.36*dial; dk=np.float32([0.020,0.022,0.028])
        for h_ in range(12): t_=np.radians(h_*30); u=x*np.sin(t_)+y*np.cos(t_); v=x*np.cos(t_)-y*np.sin(t_); wide=0.95 if h_%3==0 else 0.55; k=sstep(0.12,-0.12,np.maximum(np.abs(v)-wide,np.abs(u-12.6)-1.9)); col=col*(1-k[...,None])+STEEL*0.62*k[...,None]; metal=np.maximum(metal,k); H=H+0.15*k; ro=ro*(1-k)+0.25*k
        mi=sstep(0.16,0.02,np.abs(((an+3)%6)-3)*np.pi/180*r)*(np.abs(r-15.0)<0.55)*(r<15.7); col=col*(1-0.8*mi)[...,None]
        for deg,ln,wd in((340,8.6,0.85),(120,12.6,0.60),(214,13.4,0.16)): t_=np.radians(deg); u=x*np.sin(t_)+y*np.cos(t_); v=x*np.cos(t_)-y*np.sin(t_); k=sstep(0.10,-0.10,np.maximum(np.abs(v)-wd*(1-0.35*np.clip(u/ln,0,1)),np.maximum(-u-2.4,u-ln))); sh=sstep(0.6,-0.4,np.maximum(np.abs(v-0.5)-wd,np.maximum(-u-2.4,u-ln))); ao=ao*(1-0.35*sh*(1-k)); blue=np.float32([0.016,0.030,0.095]); col=col*(1-k[...,None])+blue*k[...,None]; metal=np.maximum(metal*(1-k),0.6*k); H=H+0.12*k
        pin=sstep(1.1,0.9,r); col=col*(1-pin[...,None])+STEEL*0.7*pin[...,None]; ring=np.exp(-((r-16.2)/0.35)**2); col=col*(1-0.65*ring)[...,None]; ao=ao*(1-0.4*ring); return np.clip(col,0.004,1),H,np.clip(ro,0.18,0.9),ao,np.clip(metal,0,1)
    FC=at.chart(43,43,11.5,face); prof=[(0.2,7.35),(8.0,7.35),(15.7,7.25),(16.4,7.45),(17.4,7.30),(19.1,6.0),(19.6,4.6),(19.4,2.8),(18.2,1.2),(15.5,0.4)]; x=f_; y=np.cross(up,x)*-1; gg=np.linspace(0,2*np.pi,65); rr=np.array([r for r,_ in prof]); tw=up*0; twelve=nrm(-si if (-si)@Z_>0 else si); three=np.cross(up,twelve)*-1; R=np.array([P0+(np.sin(gg)[:,None]*three+np.cos(gg)[:,None]*twelve)*r/1000+up*h/1000 for r,h in prof]); at.grid(R,21.5+np.sin(gg)[None]*rr[:,None]*1.07,21.5+np.cos(gg)[None]*rr[:,None]*1.07 if False else 21.5+np.cos(gg)[None]*rr[:,None]*1.07,FC,None,P0-up*0.03)
    g3=np.linspace(0,2*np.pi,17); ax=three; u2,v2_=up,twelve; R=np.array([P0+up*0.0044+ax*h/1000+(np.cos(g3)[:,None]*u2+np.sin(g3)[:,None]*v2_)*r/1000 for h,r in((19.0,1.5),(19.4,2.6),(22.0,2.7),(22.6,2.2),(22.7,0.2))]); at.grid(R,(21.5+18.3*np.cos(g3*0.5))[None],np.array([21.5+18.0,21.5+18.2,21.5+18.4,21.5+18.2,21.5+18.0])[:,None]*0+21.5+np.sin(g3*0.5)[None]*18.3,FC,None,P0+ax*0.0195+up*0.0044)
    N_=bones(); w=np.zeros((1,len(N_))); w[0,N_.index("lowerarm_twist_01_l")]=0.72; w[0,N_.index("hand_l")]=0.28
    for p in at.parts: p["W"]=np.repeat(w,len(p["V"]),0)
    used=at.bake("Carrick_Watch"); pickle.dump(dict(parts=at.out(),names=N_,name="Carrick_Watch"),open("out/carrick_watch.pkl","wb"),protocol=4); print("watch",sum(len(p["T"]) for p in at.parts),"tris; charts to",used,"of 1024; round the wrist",round(LB),"mm")
def fit():
    """After dress.py: the vest goes along with the jacket under it (the same weights, or its edges would sink in when he folds his hands), and nowhere nearer to it than a coin's breadth."""
    from collections import Counter
    J=Suit(); D=pickle.load(open("out/carrick_vest.pkl","rb")); K=J.K; n=0; e=Counter((min(a,b_),max(a,b_)) for f in J.F for a,b_ in zip(f,f[1:]+f[:1])); edge_=cKDTree(J.X[np.unique([i for k,m in e.items() if m==1 for i in k])]).query(J.X)[0]
    for i,p in enumerate(D["parts"]):
        d,j=J.kd.query(p["V"],k=4); w=1/(d+0.002)**2; w/=w.sum(1,keepdims=True); P_=np.einsum("nk,nkj->nj",w,J.X[j]); N=np.einsum("nk,nkj->nj",w,J.N[j]); N/=np.linalg.norm(N,axis=1,keepdims=True); s=((p["V"]-P_)*N).sum(1); lack=np.clip((0.0086 if i==0 else 0.0045)-s,0,0.008 if i==0 else 0.003)*(d[:,0]<0.03)*np.clip((edge_[j[:,0]]-0.004)/0.02,0,1); n+=int((lack>0.0005).sum()); p["V"]=p["V"]+N*lack[:,None]; p["W"]=J.w(p["V"])
    D["names"]=J.names; pickle.dump(D,open("out/carrick_vest.pkl","wb"),protocol=4); print("vest: %d points eased off the jacket"%n); D=pickle.load(open("out/carrick_suit.pkl","rb"))
    for p in D["parts"]: p["W"]=J.w(p["V"])
    D["names"]=J.names; pickle.dump(D,open("out/carrick_suit.pkl","wb"),protocol=4)
if __name__=="__main__":
    if "fit" in DO: fit()
    if "linen" in DO: linen()
    if "shoes" in DO: shoes()
    if "watch" in DO: watch()
