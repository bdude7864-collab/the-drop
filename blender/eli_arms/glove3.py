"""Eli's gloves as they are in the game. Modelled on the closed hand (relief from glove2), cut, given rims and a wrist strap, then carried back to the
hand at rest. Both are built as left hands; the right one (variant "cut", fingertips off) is mirrored when the arms are put together."""
import json, sys, time, pickle, numpy as np
import glove2 as g2
from glove2 import *
from scipy.interpolate import griddata

POSE=json.load(open("grip_rope.json"))["pose"]
ROPE_P=H.wrist+F_*0.084+P_*0.0285; ROPE_A=norm(T_*np.cos(np.radians(8))+F_*np.sin(np.radians(8)))

def seed(n):
    r=np.random.default_rng(n); p=r.permutation(256); g2._perm=np.concatenate([p,p,p]); g=r.normal(size=(256,3)); g2._g=g/np.linalg.norm(g,axis=1,keepdims=True)

def seam2(d,s,pitch=2.3):
    puck=0.93+0.07*np.cos(2*np.pi*s/pitch)
    return 0.55*np.exp(-(d/0.8)**2)*puck-0.40*np.exp(-((np.abs(d)-1.8)/0.7)**2)
g2.seam=seam2

def matrices(D,W):
    A=np.zeros((len(W),3,3)); t=np.zeros((len(W),3))
    for i,n in enumerate(H.names):
        R,q=D.get(n,(np.eye(3),np.zeros(3))); A+=W[:,i,None,None]*R; t+=W[:,i,None]*q
    return A,t

def blunt(S,G,NG,T3,sm,tip,levels):
    """The fingertips of a glove: smoothed until the nail is gone, then blown up again to the leather's distance."""
    i=np.flatnonzero(tip>0); L=sm.L[i][:,i]; edge=np.asarray(1-L.sum(1)).ravel(); X=S[i].copy(); fixed=sm.L[i]@S-L@S[i]; w=tip[i][:,None]
    for _ in range(420 if levels==3 else 110): X=X+0.5*w*((L@X+fixed)-X)
    Y=S.copy(); Y[i]=X; N=vnormals(Y,T3); gap=((Y-G)*NG).sum(1); want=np.maximum(0.0021-gap,0)*tip
    for _ in range(60 if levels==3 else 16): want=np.maximum(sm.L@want,0.55*want)
    return Y+N*want[:,None]
POINTS=[(24,66,15.5,13.0),(22,68,1.5,2.0),(25,64,-12.5,-9.5)]                      # the three stitched lines on the back: F from, F to, T at each end
def bones_under(M):
    """What the hand's bones do to thick leather: knuckles push it out, it dips between them; the three lines on the back."""
    f,s,x,n=M["f"],M["s"],M["x"],M["n"]; ap=np.abs(M["phi"]); h=np.zeros(len(f)); E=M["edge"]
    for k,name in enumerate(FINGERS):
        m=f==k; J=M["j"][name]; back=sstep(100,155,ap[m]); S=s[m]
        for q,(a,w) in {1:(1.25,6.5),2:(0.7,5.0)}.items(): h[m]+=a*np.exp(-((S-J[q]-0.5)/w)**2)*back
        for a,b in ((J[0]+4,J[1]),(J[1],J[2])): h[m]-=0.55*np.exp(-((S-0.5*(a+b))/((b-a)*0.28))**2)*sstep(60,120,ap[m])
        h[m]*=E[m]
    m=f<0; X=x[m]; bk=sstep(0.1,-0.35,n[m][:,2]); hh=np.zeros(m.sum())
    for nm in FINGERS[:4]:
        j=(H.h(nm+"_01")-H.wrist)@H.B*1000; hh+=1.6*np.exp(-((X[:,0]-j[0]+1)/8.5)**2-((X[:,1]-j[1])/7.0)**2)
    for a,b in zip(FINGERS[:3],FINGERS[1:4]):
        j=0.5*((H.h(a+"_01")-H.wrist)+(H.h(b+"_01")-H.wrist))@H.B*1000; hh-=1.1*np.exp(-((X[:,0]-j[0])/11)**2-((X[:,1]-j[1])/3.4)**2)
    for a,b,ta,tb in POINTS:
        u=np.clip((X[:,0]-a)/(b-a),0,1); d=X[:,1]-(ta+(tb-ta)*u); on=sstep(a-2,a+7,X[:,0])*sstep(b+2,b-7,X[:,0]); d=d+0.5*noise(np.stack([X[:,0]/14,X[:,0]*0+ta,X[:,0]*0],1))
        hh+=on*(0.62*np.exp(-(d/0.72)**2)-0.30*np.exp(-((np.abs(d)-1.7)/0.7)**2))
    h[m]+=hh*bk*E[m]; return h

def clip(T3,g,V,C):
    """Keeps what has g>=0. V: vertex attributes (n,K), first column block is interpolated; C: corner attributes (t,3,K). New vertices lie on the line."""
    k=g>=0; c=k[T3].sum(1); full=c==3; nt=[];nc=[];nv=[];ed={}; n=len(g)
    def mid(a,b):
        q=(a,b) if a<b else (b,a)
        if q not in ed: u=g[q[0]]/(g[q[0]]-g[q[1]]); ed[q]=n+len(nv); nv.append(V[q[0]]*(1-u)+V[q[1]]*u)
        return ed[q]
    for t in np.flatnonzero((c==1)|(c==2)):
        v=T3[t]; q=C[t]; poly=[]
        for i in range(3):
            a,b=int(v[i]),int(v[(i+1)%3])
            if k[a]: poly.append((a,q[i]))
            if k[a]!=k[b]: u=g[a]/(g[a]-g[b]); poly.append((mid(a,b),q[i]*(1-u)+q[(i+1)%3]*u))
        for i in range(1,len(poly)-1): nt.append((poly[0][0],poly[i][0],poly[i+1][0])); nc.append((poly[0][1],poly[i][1],poly[i+1][1]))
    T=np.vstack([T3[full],np.array(nt,int).reshape(-1,3)]); Cn=np.concatenate([C[full],np.array(nc).reshape(-1,3,C.shape[2])]); A=np.vstack([V,np.array(nv).reshape(-1,V.shape[1])])
    new=np.zeros(len(A),bool); new[n:]=True; use=np.unique(T); r=-np.ones(len(A),int); r[use]=np.arange(len(use)); return r[T],A[use],Cn,new[use]

def loops(T3,on):
    """Boundary loops through the marked vertices, in the triangles' order."""
    from collections import Counter
    e=Counter(); d={}
    for t in T3[on[T3].sum(1)>=2]:
        for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): e[(min(a,b),max(a,b))]+=1; d[(min(a,b),max(a,b))]=(int(a),int(b))
    nx={}
    for k,c in e.items():
        if c==1 and on[k[0]] and on[k[1]]: a,b=d[k]; nx[a]=b
    out=[]
    while nx:
        a=next(iter(nx)); l=[a]; b=nx.pop(a)
        while b!=a and b in nx: l.append(b); b=nx.pop(b)
        if len(l)>12: out.append(l)
    return out

COLS=dict(f=0,s=1,c=2,sn=3,r=4,x=slice(5,8),n=slice(8,11),edge=11,h=12,dr=13,ra=14,rl=15,part=16)     # what every vertex knows about its place
CUT={"index":0.50,"middle":0.52,"ring":0.50,"pinky":0.52}

def make(variant="whole",levels=3,sd=7):
    seed(sd); g2.CUFF=-44.0
    keep=np.array([any(n.startswith(k) for k in FINGERS+("hand","wrist")) for n in H.dom]) | (((H.V-H.wrist)@H.B[:,0])>-0.066)
    idx=np.flatnonzero(keep); new=-np.ones(len(keep),int); new[idx]=np.arange(len(idx)); fi=[i for i,f in enumerate(H.F) if all(keep[j] for j in f)]
    V,F,UV,W=mk.subdivide(H.V[idx],[tuple(new[list(H.F[i])]) for i in fi],[H.UV[i] for i in fi],H.W[idx],H.names,levels)
    T3=tris_of(F); N=vnormals(V,T3); k=W[:,H.names.index("hand_l")]>0.8
    if ((V[k]-V[k].mean(0))*N[k]).sum(1).mean()<0: F=[f[::-1] for f in F]; UV=[u[::-1] for u in UV]; T3=tris_of(F); N=-N
    D=deltas(POSE); A,t=matrices(D,W); G=np.einsum("nij,nj->ni",A,V)+t; NG=vnormals(G,T3); M=measure(V,W,N); sm=Smooth(len(V),F)
    x=M["x"]; loose=sstep(-14,-44,x[:,0]); rad=loose*(3.0+1.5*noise(np.stack([x[:,1]/19,x[:,2]/19,x[:,0]/40],1)))                          # the gauntlet stands off the wrist
    S1=sm(G+NG*(0.0021+rad/1000)[:,None],26 if levels==3 else 8,0.5)
    tip=np.zeros(len(V))
    for q,nm in enumerate(FINGERS):
        m=M["f"]==q; tip[m]=sstep(M["j"][nm][2]+2,M["j"][nm][2]+9,M["s"][m])
    S1=blunt(S1,G,NG,T3,sm,tip,levels)                                                                                                      # no fingernail shows through leather
    gap=((S1-G)*NG).sum(1); S1=S1+NG*np.maximum(0.0014-gap,0)[:,None]*(1-0.6*tip)[:,None]; S1=sm(S1,9 if levels==3 else 3,0.4)
    N1=sm(vnormals(S1,T3),8); N1/=np.linalg.norm(N1,axis=1,keepdims=True)
    h=relief(M,V)+bones_under(M); O=S1+N1*(h/1000)[:,None]
    v=O-ROPE_P; al=v@ROPE_A; pr=v-al[:,None]*ROPE_A; e1=norm(np.cross(ROPE_A,F_)); e2=np.cross(ROPE_A,e1)
    dr=np.linalg.norm(pr,axis=1)*1000-5.25; ra=np.arctan2(pr@e2,pr@e1)*5.25; push=np.maximum(0.15-dr,0); O=O+(pr/np.linalg.norm(pr,axis=1,keepdims=True))*(push/1000)[:,None]*(push<4)[:,None]
    ph=np.radians(M["phi"]); Q=np.column_stack([M["f"],M["s"],np.cos(ph),np.sin(ph),M["r"],x,M["n"],M["edge"],h,dr,ra,al*1000,np.zeros(len(V))])
    cav=[((sm(O,k,0.5)-O)*N1).sum(1)*1000 for k in ((3,14,60) if levels==3 else (2,6,24))]                                                  # over the surroundings: negative, below: positive (mm)
    a=np.column_stack([O,V,W,Q,np.array(cav).T]); C=np.array([ [q[i] for i in t] for f,q in zip(F,UV) for t in (((0,1,2),(0,2,3)) if len(f)==4 else ((0,1,2),))],float)
    lab=np.zeros(len(a)); jag=0.45*noise(V*1000/1.6)+0.5*noise(V*1000/6)
    T3,a,C,on=clip(T3,x[:,0]-g2.CUFF,a,C); marks=[("cuff",on)]
    nW=W.shape[1]; q0=6+nW
    if variant=="cut":
        for q,nm in enumerate(FINGERS):
            J=M["j"][nm]; c=J[1]+CUT[nm]*(J[2]-J[1]) if nm!="thumb" else J[2]+1.0
            g=np.where(np.round(a[:,q0])==q,c-a[:,q0+1]+0.45*noise(a[:,3:6]*1000/1.7)+0.6*noise(a[:,3:6]*1000/7+q),5.0)
            old=np.zeros(len(a)); n0=len(a)
            keepmarks=[(nn,mm) for nn,mm in marks]
            T2,a2,C2,on2=clip(T3,g,np.column_stack([a]+[mm.astype(float) for _,mm in keepmarks]),C); w=a2.shape[1]-len(keepmarks)
            marks=[(nn,(a2[:,w+i]>0.999)&~on2) for i,(nn,_) in enumerate(keepmarks)]+[(nm,on2)]; a=a2[:,:w]; T3,C=T2,C2
    O,V,W,Q,cav=a[:,:3],a[:,3:6],a[:,6:q0],a[:,q0:q0+17],a[:,q0+17:]; W=np.maximum(W,0); W/=W.sum(1,keepdims=True)
    A,t=matrices(D,W); R=np.linalg.solve(A,(O-t)[:,:,None])[:,:,0]                                                                          # back to the hand at rest
    parts=[dict(V=R,T3=T3,C=C,W=W,Q=Q,cav=cav,O=O)]
    NR=vnormals(R,T3)
    for nm,on in marks: 
        for l in loops(T3,on): parts.append(rim(nm,np.array(l),R,NR,W,Q,cav,M))
    parts.append(strap(R,W,Q)); parts.append(tab(parts[-1]))
    return parts,M

def rim(nm,l,R,NR,W,Q,cav,M):
    """The cut edge: a round lip as thick as the leather, then the inside, out of sight after a few millimetres."""
    p=R[l]; n=NR[l]; nxt=np.roll(p,-1,0); s=np.concatenate([[0],np.cumsum(np.linalg.norm(nxt-p,axis=1))])*1000; P1=s[-1]; s=s[:-1]
    ax=F_ if nm=="cuff" else norm(H.h(nm+"_02")-H.h(nm+"_03")) if nm!="thumb" else norm(H.h("thumb_02")-H.h("thumb_03"))                      # points into the glove
    dd=(s[:,None]-s[None,:]+P1/2)%P1-P1/2; w=np.exp(-(dd/3.0)**2); n=w@n; n-=np.outer(n@ax,ax); n/=np.linalg.norm(n,axis=1,keepdims=True); out=np.tile(-ax,(len(l),1))
    th=1.9 if nm!="cuff" else 2.6; prof=[(0,0),(0.35,-0.25),(0.5,-0.5*th),(0.35,-th+0.25),(0,-th),(-3,-th-0.1),(-9,-th-0.2)]                     # outwards, along the normal (mm)
    rows=[p+out*(a/1000)+n*(b/1000) for a,b in prof]; m=len(l); V=np.vstack(rows); T=[];C=[]
    L=np.concatenate([[0],np.cumsum(np.linalg.norm(nxt-p,axis=1))])*1000; y=np.concatenate([[0],np.cumsum([np.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(prof,prof[1:])])])
    for r in range(len(prof)-1):
        for i in range(m):
            j=(i+1)%m; a,b,c_,d=r*m+i,r*m+j,(r+1)*m+j,(r+1)*m+i; ua,ub,uc,ud=(L[i],-y[r]),(L[i+1],-y[r]),(L[i+1],-y[r+1]),(L[i],-y[r+1])
            T+=[(a,c_,b),(a,d,c_)]; C+=[(ua,uc,ub),(ua,ud,uc)]
    T=np.array(T); q=np.tile(Q[l],(len(prof),1)); q[:,16]=1 if nm=="cuff" else 2; q[:,1]=np.tile(L[:-1],len(prof)); q[:,4]=np.repeat(y,m)
    N=vnormals(V,T); 
    if (N[m:2*m]*out).sum(1).mean()<0: T=T[:,::-1]; C=[c[::-1] for c in C]
    return dict(V=V,T3=T,C=np.array(C,float)*1e-3,W=np.tile(W[l],(len(prof),1)),Q=q,cav=np.zeros((len(V),cav.shape[1])),mm=True)

def surface(R):
    """Radius of the glove round the wrist's axis by (F mm, angle): angle 0 = back of the hand, + towards the thumb."""
    x=(R-H.wrist)@H.B*1000; m=(x[:,0]>-46)&(x[:,0]<8); x=x[m]; c=np.array([0,0]); th=np.arctan2(x[:,1]-c[0],-(x[:,2]-c[1])); r=np.hypot(x[:,1]-c[0],x[:,2]-c[1])
    return np.column_stack([x[:,0],np.degrees(th)*0.55]),r

def strap(R,W,Q,f0=-18.0,width=21.0,a0=-84,a1=88):
    """The closing strap over the back of the wrist, black webbing, worn."""
    P,r=surface(R); na,nf=74,9; th=np.linspace(a0,a1,na); ff=np.linspace(-0.5,0.5,nf)*width+f0
    gr=np.stack([griddata(P,r,(np.full(na,f),th*0.55),method="linear") for f in ff],1); gr=np.where(np.isnan(gr),np.nanmean(gr),gr)
    w=9; pad=np.pad(gr,((w,w),(0,0)),mode="edge"); top=np.max([pad[i:i+na] for i in range(2*w+1)],0)*0.55+gr*0.45; k=np.ones(11)/11
    top=np.stack([np.convolve(np.pad(top[:,i],5,mode="edge"),k,"valid") for i in range(nf)],1); top=np.maximum(top,gr+0.25); top=0.5*top+0.5*top.mean(1,keepdims=True); top=np.maximum(top,gr+0.2)
    t=2.1; lift=0.35*np.cos(np.linspace(-1,1,nf)*np.pi/2)
    def pt(f,a,rr): a=np.radians(a); return H.wrist+(F_*f+T_*(np.sin(a)*rr)-P_*(np.cos(a)*rr))/1000
    prof=[(ff[0],0,-0.6),(ff[0]-0.25,0,0.6)]+[(f,i,t+lift[i]-(0.35 if i in(0,nf-1) else 0)) for i,f in enumerate(ff)]+[(ff[-1]+0.25,nf-1,0.6),(ff[-1],nf-1,-0.6)]
    V=np.array([[pt(f,a,top[j,i]+z) for f,i,z in prof] for j,a in enumerate(th)]); np_=len(prof); m=len(th)
    L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(V[:,np_//2],axis=0),axis=1))])*1000; y=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(V[m//2],axis=0),axis=1))])*1000
    T=[];C=[]
    for j in range(m-1):
        for i in range(np_-1):
            a,b,c,d=j*np_+i,j*np_+i+1,(j+1)*np_+i+1,(j+1)*np_+i; u=[(L[j],y[i]),(L[j],y[i+1]),(L[j+1],y[i+1]),(L[j+1],y[i])]
            T+=[(a,b,c),(a,c,d)]; C+=[(u[0],u[1],u[2]),(u[0],u[2],u[3])]
    V=V.reshape(-1,3); T=np.array(T); N=vnormals(V,T); o=V-(H.wrist+np.outer((V-H.wrist)@F_,F_))
    if (N*o).sum()<0: T=T[:,::-1]; C=[c[::-1] for c in C]
    i=cKDTree(R).query(V)[1]; q=np.zeros((len(V),17)); q[:,16]=3; q[:,1]=np.repeat(L,np_); q[:,4]=np.tile(y,m); q[:,5:8]=(V-H.wrist)@H.B*1000
    return dict(V=V,T3=T,C=np.array(C,float)*1e-3,W=W[i],Q=q,cav=np.zeros((len(V),3)),mm=True,top=top,ff=ff,th=th)

def tab(S,at=-52,size=(24,17)):
    """The rubber pull at the strap's free end."""
    V=S["V"]; W=S["W"]; j=int(np.argmin(abs(S["th"]-at))); npr=len(S["ff"])+4; row=V.reshape(-1,npr,3); mid=npr//2; rows=[];n=13; L,wd=size
    base=row[:,mid]; d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(base,axis=0),axis=1))])*1000; s0=d[j]
    out=lambda p: norm((p-H.wrist)-F_*((p-H.wrist)@F_))
    st=np.linspace(0,1,n)
    for k in st:
        s=s0-L*k; p=np.array([np.interp(s,d,base[:,c]) for c in range(3)]); o=out(p); lift=1.0+2.2*k**2.2; w=wd*(1-0.0*k)*(1 if k<0.75 else np.sqrt(max(0,1-((k-0.75)/0.25)**2*0.93)))
        rib=0.35*(np.cos(2*np.pi*k*L/3.6)>0.1)*(k>0.35)
        z=[(-w/2,-0.4),(-w/2,1.0),(-w/2+0.7,1.5+rib*0.3),(-w/4,1.75+rib),(0,1.8+rib),(w/4,1.75+rib),(w/2-0.7,1.5+rib*0.3),(w/2,1.0),(w/2,-0.4)]
        rows.append([p+(F_*a+o*(b+lift+1.2))/1000 for a,b in z])
    A=np.array(rows); m,q=A.shape[:2]; T=[];C=[]
    y=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(A[2],axis=0),axis=1))])*1000
    for a in range(m-1):
        for b in range(q-1):
            v=[a*q+b,a*q+b+1,(a+1)*q+b+1,(a+1)*q+b]; u=[(st[a]*L,y[b]),(st[a]*L,y[b+1]),(st[a+1]*L,y[b+1]),(st[a+1]*L,y[b])]; T+=[(v[0],v[1],v[2]),(v[0],v[2],v[3])]; C+=[(u[0],u[1],u[2]),(u[0],u[2],u[3])]
    Vt=A.reshape(-1,3); T=np.array(T); N=vnormals(Vt,T); o=Vt-(H.wrist+np.outer((Vt-H.wrist)@F_,F_))
    if (N*o).sum()<0: T=T[:,::-1]; C=[c[::-1] for c in C]
    qq=np.zeros((len(Vt),17)); qq[:,16]=4; qq[:,1]=np.repeat(st*L,q); qq[:,4]=np.tile(y,m); i=cKDTree(V).query(Vt)[1]
    return dict(V=Vt,T3=T,C=np.array(C,float)*1e-3,W=W[i],Q=qq,cav=np.zeros((len(Vt),3)),mm=True)

def pose_part(p):
    A,t=matrices(deltas(POSE),p["W"]); return np.einsum("nij,nj->ni",A,p["V"])+t
def fingers(level=1):
    """The bare fingertips under the cut glove: the MetaHuman's own skin and UVs."""
    M=measure(H.V,H.W,vnormals(H.V,tris_of(H.F))); g=np.full(len(H.V),-9.0)
    for q,nm in enumerate(FINGERS):
        J=M["j"][nm]; c=J[1]+CUT[nm]*(J[2]-J[1]) if nm!="thumb" else J[2]+1.0; m=M["f"]==q; g[m]=M["s"][m]-c+24                                       # far enough in that a bent finger does not show where it ends
    ok=g>0; fi=[i for i,f in enumerate(H.F) if all(ok[j] for j in f)]; use=np.unique([j for i in fi for j in H.F[i]]); r=-np.ones(len(ok),int); r[use]=np.arange(len(use))
    return mk.subdivide(H.V[use],[tuple(r[list(H.F[i])]) for i in fi],[H.UV[i] for i in fi],H.W[use],H.names,level)

if __name__=="__main__":
    t0=time.time(); var=sys.argv[1] if len(sys.argv)>1 else "whole"; lv=int(sys.argv[2]) if len(sys.argv)>2 else 3
    parts,M=make(var,lv,{"whole":7,"cut":23}[var]); print(var,[len(p["T3"]) for p in parts],round(time.time()-t0,1))
    pickle.dump(dict(parts=parts,j=M["j"]),open("gl_%s.pkl"%var,"wb"),protocol=4)
    col={0:(0.36,0.20,0.09),1:(0.40,0.25,0.13),2:(0.40,0.25,0.13),3:(0.02,0.02,0.022),4:(0.03,0.03,0.03)}
    items=[(pose_part(p),[tuple(f) for f in p["T3"]],col[int(p["Q"][0,16])],0.55) for p in parts]
    if var=="cut":
        V,F,UV,W=fingers(); items.append((pose_part(dict(V=V,W=W)),F,(0.45,0.25,0.18),0.45))
    items.append((*tube(ROPE_P-ROPE_A*0.25,ROPE_P+ROPE_A*0.25,0.00525),(0.75,0.7,0.55),0.6))
    c=H.wrist+F_*0.045+P_*0.01
    for i,(e,l) in enumerate(((-F_*0.24+T_*0.17-P_*0.17,-F_*0.25+T_*0.35-P_*0.45),(F_*0.10+P_*0.34+T_*0.10,F_*0.45+T_*0.25+P_*0.25),(F_*0.02-T_*0.10-P_*0.36,F_*0.2-T_*0.3-P_*0.4))):
        render(items,"g3_%d.png"%i,c+e,c,lens=72,up=T_ if i<2 else F_,light=tuple(l),res=(800,760),samples=16)
    from PIL import Image
    im=[Image.open("g3_%d.png"%i).convert("RGB") for i in range(3)]; s=Image.new("RGB",(2400,760)); [s.paste(x,(i*800,0)) for i,x in enumerate(im)]; s.save("g3_%s.jpg"%var,quality=88); print(round(time.time()-t0,1))
