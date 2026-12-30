"""Garments as cloth. A shell stands off the body, is cut open where the garment ends, is a little too large everywhere, and falls into place.
python3 shell.py <body fbx> <cache> <garment> [frames]  -> out/<cache>_<garment>.npz"""
import sys, time, os, numpy as np, bpy
from scipy.spatial import cKDTree, ConvexHull
from body import *
SC=10.0
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def obj(n,V,F):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V],[],[tuple(int(i) for i in f) for f in F]); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); return o
def grab(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); v=np.zeros(len(m.vertices)*3); m.vertices.foreach_get("co",v); F=[tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return v.reshape(-1,3),F
def voxels(vols,size,smooth):
    """Union of closed meshes as an even skin of quads."""
    clear(); V=[];F=[];n=0
    for v,f in vols: V.append(v); F+= [tuple(int(i)+n for i in q) for q in f]; n+=len(v)
    o=obj("v",np.vstack(V),F); m=o.modifiers.new("r","REMESH"); m.mode="VOXEL"; m.voxel_size=size; m.adaptivity=0; m.use_smooth_shade=True; s=o.modifiers.new("s","SMOOTH"); s.factor=0.5; s.iterations=smooth; return grab(o)
def barrel(b,rows,ease,mask,flat=0.0):
    """Closed volume from convex slices of the body: rows of (z, ease)."""
    n=72; ph=np.linspace(0,2*np.pi,n,endpoint=False); d=np.stack([np.cos(ph),np.sin(ph)],1); V=[];F=[]; P=b.V[mask]
    for z,e in rows:
        q=P[abs(P[:,2]-z)<0.012][:,:2]; h=ConvexHull(q); q=q[h.vertices]; r=(d@q.T).max(1)+e; r=np.convolve(np.concatenate([r[-4:],r,r[:4]]),np.ones(9)/9,"valid"); c=q.mean(0)*0
        # support function back to points: intersect the neighbouring half planes
        pts=[]
        for i in range(n):
            j=(i+1)%n; A=np.stack([d[i],d[j]]); pts.append(np.linalg.solve(A,[r[i],r[j]]))
        V+= [(x,y,z) for x,y in pts]
    m=len(rows)
    for a in range(m-1):
        for i in range(n): j=(i+1)%n; F.append((a*n+i,a*n+j,(a+1)*n+j,(a+1)*n+i))
    V=np.array(V); F+= [tuple(range(n))[::-1],tuple((m-1)*n+i for i in range(n))]; v=V; 
    if len(rows)>1 and rows[0][0]>rows[1][0]: F=[f[::-1] for f in F]
    return V,F
def around(b,side):
    e="_"+side; S,E,W=(b.h(n+e) for n in("upperarm","lowerarm","hand")); return S,E,W
def arm_coord(b,V,side):
    """mm along the arm from the shoulder joint, and distance from its axis."""
    S,E,W=around(b,side); u,f=nrm(E-S),nrm(W-E); L1=np.linalg.norm(E-S); a=(V-S)@u; c=(V-E)@f; d1=np.linalg.norm(V-S-np.outer(np.clip(a,None,L1),u),axis=1); d2=np.linalg.norm(V-E-np.outer(np.clip(c,0,None),f),axis=1); k=d2<d1; return np.where(k,L1+np.maximum(c,0),np.minimum(a,L1))*1000,np.minimum(d1,d2)*1000
def leg_axis(b,side): e="_"+side; return b.h("thigh"+e),b.h("calf"+e),b.h("foot"+e)

def coat(b,body=0.040,upper=0.034,fore=0.033,drop=0.30,trunk=(0.030,0.020),long=1.032,low=0.0,wrist=8,more=(),size=0.0100,yoke=0.70,throat=0.0085):
    """A fire officer's coat: down to the middle of the thigh, straight, wide sleeves."""
    zs=b.h("upperarm_l")[2]; zc=b.h("thigh_l")[2]-0.02; hem=zc-drop; z=b.V[:,2]; up=b.N[:,2]; e=np.full(len(b.V),body)
    e=np.where(b.upper,upper,e); e=np.where(b.fore,fore,e); e=np.where(b.hand,0.010,e); top=np.clip((up-0.35)/0.4,0,1)*(z>zs-0.10)*(~b.arm); e=e*(1-yoke*top); e=np.where(b.leg,0.02,e)
    ks=cKDTree(b.V).query(b.V,k=24)[1]
    for _ in range(3): e=e[ks].mean(1)
    V,T=b.closed(b.V+b.N*e[:,None]); torso=~b.arm&~b.leg&~b.head; rows=[(hem-0.03,trunk[0]+trunk[1])]+[(q,trunk[0]+trunk[1]*np.clip((zc+0.10-q)/0.30,0,1)) for q in np.linspace(hem,zs-0.075,22)]
    m=(~b.arm)&(abs(b.V[:,0])<0.26); vols=[(V,T),barrel(b,rows,0,m)]
    if b.FV is not None: vols.append(b.closed(b.FV+b.FN*throat,b.FT))
    vols+=list(more); v,F=voxels(vols,size,14)
    sl,dl=arm_coord(b,v,"l"); sr,dr=arm_coord(b,v,"r"); L=1000*(np.linalg.norm(b.h("lowerarm_l")-b.h("upperarm_l"))+np.linalg.norm(b.h("hand_l")-b.h("lowerarm_l")))
    s=np.where(v[:,0]>0,sl,sr); d=np.where(v[:,0]>0,dl,dr); arm=(s>60)&(d<130)&(v[:,2]<zs+0.05); cut_w=L-wrist; neck=b.h("neck_01")
    cn,nn,rn=b.neck(); q=v-cn; up=q@nn; rad=np.linalg.norm(q-np.outer(up,nn),axis=1); hole=(up>-0.004-low*np.clip(-q[:,1]/0.085,0,1))&(rad<0.125+low*0.4) if b.FV is not None else (up>-0.035)&(rad<rn+0.012); keep=(v[:,2]>hem)&~hole&~(arm&(s>cut_w))
    keep&=~((np.abs(v[:,0])>0.30)&(s>cut_w)); pins=dict(neck=(up>-0.028)&(rad<rn+0.040) if b.FV is not None else (up>-0.045)&(rad<rn+0.032)); stretch=(1.0,long); return v,F,keep,arm,s,pins,stretch,dict(hem=hem,zs=zs,L=L,cn=cn,nn=nn)
def jacket(b):
    """A softshell for work on the rope: it ends below the hips, sits close under the harness, with sleeves that bend."""
    return coat(b,0.020,0.023,0.021,0.055,(0.014,0.010),1.014)
def fieldjacket(b):
    """A waxed field jacket down to the seat, stiff, with room for what is in its pockets."""
    return coat(b,0.026,0.026,0.024,0.150,(0.022,0.012),1.030)
def suittop(b,ease=(0.0250,0.0270,0.0240),trunk=(0.0170,0.0070),long=1.042,wrist=14):
    """The upper half of a caver's oversuit, cut in one with its legs: it ends under the belt of the harness, where they begin, and falls a little over it."""
    zb=b.h("pelvis")[2]+0.075; hem=zb-0.014; v,F,keep,arm,s,pins,stretch,info=coat(b,*ease,b.h("thigh_l")[2]-0.02-hem,trunk,long,0.0,wrist); d,j=cKDTree(b.V).query(v,k=6); n=b.N[j].mean(1); n/=np.linalg.norm(n,axis=1,keepdims=True); p=b.V[j].mean(1)
    far=((v-p)*n).sum(1); k=np.clip((hem+0.085-v[:,2])/0.055,0,1)*(~arm); k=(k*k*(3-2*k))[:,None]; q=v+n*(0.0125-far)[:,None]; q[:,2]=v[:,2]; v=v*(1-k)+q*k; pins["belt"]=(~arm)&(v[:,2]<hem+0.034); return v,F,keep,arm,s,pins,stretch,info
def undersuit(b,off=0.0100,chest=0.0150):
    """What the dry suit falls on: her in thick fleece, a rounder and simpler shape than her own. -> points, triangles"""
    zs=b.h("upperarm_l")[2]; zc=b.h("thigh_l")[2]-0.02; m=(~b.arm)&(np.abs(b.V[:,0])<0.26); e=np.where(b.hand|b.foot|(b.V[:,2]<0.13),0.0025,off); V,T=b.closed(b.V+b.N*e[:,None]); v,F=voxels([(V,T),barrel(b,[(q,chest-0.004*np.clip((1.12-q)/0.10,0,1)) for q in np.linspace(zc+0.02,zs-0.045,24)],0,m)],0.0125,24); return v,np.array([t for f in F for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))])
def drytop(b):
    """The upper half of a diver's dry suit: thick, a size too large, so that it folds at the elbow and over the weight belt, under which its legs begin."""
    v,F,keep,arm,s,pins,stretch,info=suittop(b,(0.0285,0.0285,0.0225),(0.0300,0.0020),1.066,18); info["over"]=undersuit(b); L=info["L"]; d,j=cKDTree(b.V).query(v,k=6); n=b.N[j].mean(1); n/=np.linalg.norm(n,axis=1,keepdims=True); far=((v-b.V[j].mean(1))*n).sum(1); k=np.clip((s-(L-105))/75,0,1)*arm; k=(k*k*(3-2*k))[:,None]; return v+n*(0.0085-far)[:,None]*k,F,keep,arm,s,pins,stretch,info                    # close at the wrist: the glove goes over it
def ball(c,r,n=28,k=14):
    """A closed ellipsoid."""
    V=[];F=[]
    for i in range(k+1):
        a=np.pi*(i/k-0.5)
        for j in range(n): u=2*np.pi*j/n; V.append((c[0]+r[0]*np.cos(a)*np.cos(u),c[1]+r[1]*np.cos(a)*np.sin(u),c[2]+r[2]*np.sin(a)))
    for i in range(k):
        for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    return np.array(V),F
def suit(b):
    """A tailored jacket of fine wool: close at the waist, padded at the shoulder, cut away in front, with a narrow sleeve that lets the shirt's cuff look out."""
    S=b.h("upperarm_l"); pads=[]
    for sg in(1,-1):
        m=(np.abs(b.V[:,0]-sg*(S[0]-0.020))<0.022)&(b.V[:,2]>S[2]); top=np.percentile(b.V[m][:,2],98); pads.append(ball((sg*(S[0]-0.022),S[1]+0.004,top+0.0065),(0.070,0.070,0.0175)))
    v,F,keep,arm,s,pins,stretch,info=coat(b,0.0130,0.0155,0.0135,0.095,(0.0120,0.0150),1.006,0.018,-40,pads); hem,zs,L,cn,nn=(info[k] for k in("hem","zs","L","cn","nn")); cy=b.h("spine_03")[1]
    for sd,sg in(("l",1),("r",-1)):                                                    # the sleeve's girth by the tailor's table: full at its head, narrow at the wrist, whatever the arm in it is like
        S,E,W=around(b,sd); u,f=nrm(E-S),nrm(W-E); L1=np.linalg.norm(E-S)*1000; m=(v[:,0]*sg>0)&(s>70)&(arm_coord(b,v,sd)[1]<140); a=s[m]; ax=np.where((a<L1)[:,None],S+np.outer(a,u)/1000,E+np.outer(a-L1,f)/1000); w=np.clip((a-L1+70)/140,0,1); w=(w*w*(3-2*w))[:,None]; d=u*(1-w)+f*w; d/=np.linalg.norm(d,axis=1,keepdims=True); q=v[m]-ax; along=np.einsum("ij,ij->i",q,d)[:,None]*d; q=q-along; r=np.linalg.norm(q,axis=1)
        g=np.arange(70,L+60,8.0); rm=np.array([np.median(r[np.abs(a-x)<14]) if (np.abs(a-x)<14).sum()>8 else np.nan for x in g]); rm=np.interp(g,g[~np.isnan(rm)],rm[~np.isnan(rm)]); rm=np.convolve(np.concatenate([rm[:3][::-1],rm,rm[-3:][::-1]]),np.ones(7)/7,"valid"); tab=np.interp(g,[70,130,L1-40,L1+30,L-40,L+40],[0.0770,0.0665,0.0570,0.0540,0.0445,0.0430]); k=np.interp(a,g,tab/rm); k=1+(k-1)*np.clip((a-70)/60,0,1); v[m]=ax+along+q*np.clip(k,0.72,1.25)[:,None]
    def edge(p):
        """Metres inside the cut: hem with its corners rounded away in front, sleeves, neck."""
        sl,dl=arm_coord(b,p,"l"); sr,dr=arm_coord(b,p,"r"); s_=np.where(p[:,0]>0,sl,sr); d_=np.where(p[:,0]>0,dl,dr); q=p-cn; up=q@nn; rad=np.linalg.norm(q-np.outer(up,nn),axis=1); low=0.018; x=np.abs(p[:,0]); h=np.clip((hem+0.150-p[:,2])/0.150,0,1); gap=0.006+0.052*h**2.2; front=p[:,1]<cy-0.03
        g=p[:,2]-hem; g=np.where(front,np.minimum(g,np.where(h>0,x-gap,9.0)),g); g=np.where((s_>L-120)&(d_<130)&(x>0.24),(L-np.where(p[:,0]>0,45,25)-s_)/1000,g)      # the left one has slipped back from his watch
        hole=np.where(rad<0.125+low*0.4,-(up+0.004+low*np.clip(-q[:,1]/0.085,0,1)),9.0); zb=cn[2]-0.120                     # and the shirt's top button is undone: carrick_fine.py lays the two edges of the opening over this cut
        return np.minimum(np.minimum(g,hole),np.where(front&(p[:,2]>zb-0.02)&(x<0.07),(x-0.50*(p[:,2]-zb))*0.9,9.0))
    q=v-cn; up=q@nn; pins["neck"]=(up>-0.062)&(np.linalg.norm(q-np.outer(up,nn),axis=1)<0.142)&(v[:,2]>zs-0.05)          # canvas and collar hold the cloth there
    sl,dl=arm_coord(b,b.V,"l"); sr,dr=arm_coord(b,b.V,"r"); s_=np.where(b.V[:,0]>0,sl,sr); off=0.0025+0.0078*sstep(L-125,L-80,s_)*b.arm*(~b.hand|(s_<L+5)); info["over"]=(b.V+b.N*off[:,None],b.T)                 # room for the shirt's cuff
    info["sleeve"]=(1.012,1.030); info["edge"]=edge; return v,F,np.ones(len(v),bool),arm,s,pins,stretch,info
def vest(b,under="suit",depth=0.285,wide=0.108,long=0.040,ease=(0.039,0.010),off=0.0145):
    """A high-visibility vest a size too large, straight out of its packet, over the finished jacket: V neck, deep armholes, straight down to the hip."""
    q=np.load("out/%s_%s.npz"%(b.cache,under),allow_pickle=True); X=q["X"]; G=[tuple(int(i) for i in dict.fromkeys(f)) for f in q["F"]]; T=np.array([t for f in G for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))]); N=vnormals(X,T)
    if (N*(X-np.column_stack([X[:,0]*0.6,np.full(len(X),X[:,1].mean()),X[:,2]]))).sum()<0: N=-N; T=T[:,::-1]
    # the jacket without its sleeves, whose stumps are closed
    zs=b.h("upperarm_l")[2]; xs=b.h("upperarm_l")[0]; zc=b.h("thigh_l")[2]-0.02; hem=zc-long; m=(~b.arm)&(np.abs(b.V[:,0])<0.26); arms=q["arm"]&(q["s"]>66); body=T[~arms[T].any(1)]; use=np.unique(body); at=-np.ones(len(X),int); at[use]=np.arange(len(use)); vols=[b.closed((X+N*off)[use],at[body]),barrel(b,[(q_,ease[0]-ease[1]*np.clip((q_-zs+0.26)/0.10,0,1)) for q_ in np.linspace(hem-0.03,zs-0.105,20)],0,m)]; v,F=voxels(vols,0.0100,16); cn,nn,rn=b.neck(); zv=cn[2]-depth; ax=b.h("spine_04")[1]+0.004
    def edge(p):
        x=np.abs(p[:,0]); z=p[:,2]; cut=np.interp(z,[zs-0.222,zs-0.204,zs-0.180,zs-0.140,zs-0.085,zs-0.030,zs+0.03,zs+0.10],[xs+0.060,xs+0.014,xs-0.016,xs-0.034,xs-0.030,xs-0.010,xs+0.012,xs+0.020]); g=np.minimum(z-hem,(cut-x)*0.9)
        q_=p-cn; up=q_@nn; rad=np.linalg.norm(q_-np.outer(up,nn),axis=1); half=(z-zv)/(cn[2]+0.012-zv)*wide; k_=0.010; g=np.minimum(g,k_*np.logaddexp((rad-0.119)/k_,-(up+0.027)/k_)); return np.minimum(g,np.where((p[:,1]<cn[1]-0.010)&(z>zv-0.05),(x-half)*0.95,9.0))
    x,z=np.abs(v[:,0]),v[:,2]; pins=dict(top=(z>zs+0.040)&(x<0.135)); return v,F,x<xs+0.045,np.zeros(len(v),bool),np.zeros(len(v)),pins,(1.012,1.004),dict(hem=hem,zs=zs,L=q["info"][0]["L"],zv=zv,cn=cn,nn=nn,over=(X+N*0.0065,body),edge=edge)
def rainshell(b):
    """A walker's rain shell: three thin layers that keep their shape, easy over a sweater, down to the hip. Its cuffs are closed round the wrists with a tab."""
    v,F,keep,arm,s,pins,stretch,info=coat(b,0.0185,0.0215,0.0190,0.085,(0.0160,0.0110),1.018,wrist=-6); L=info["L"]
    for sd,sg in(("l",1),("r",-1)):
        S,E,W=around(b,sd); f=nrm(W-E); m=arm&(v[:,0]*sg>0)&(s>L-105); q=v[m]-E; al=q@f; ax=E+np.outer(al,f); r=v[m]-ax; k=np.clip((s[m]-(L-100))/62,0,1); k=k*k*(3-2*k); n_=np.linalg.norm(r,axis=1); v[m]=ax+r*(1-k+k*np.clip(0.0375/np.maximum(n_,1e-4),0.55,1.0))[:,None]
    pins["cuff"]=arm&(s>L-30); return v,F,keep,arm,s,pins,stretch,info
def fieldvest(b):
    """A geologist's vest of light canvas over the rain shell: a zip in front, the neck open to the breastbone, a hand shorter than the shell."""
    return vest(b,"rainshell",0.165,0.090,0.028,(0.034,0.004),0.0110)
def fieldpants(b):
    """Field trousers for a woman who climbs: close at the hip, room at the knee, a straight leg over the boot."""
    return slim(b,[0.006,0.013,0.0200,0.0185,0.0165,0.0150],[0.0670,0.0670,0.0700,0.0745,0.0770],[0.0900,0.0880,0.0820,0.0810,0.0830],(0.024,0.052),(1.005,1.016))
def hikers(b):
    """Walking boots: up over the ankle, a hand lower than a fire boot."""
    return boots(b,0.182)
def outer(cache,names):
    """Several finished layers as one mesh, for what lies on all of them."""
    X,F,n=[],[],0
    for g in names: q=np.load("out/%s_%s.npz"%(cache,g),allow_pickle=True); X.append(q["X"]); F.append(q["F"]+n); n+=len(q["X"])
    np.savez("out/%s_outer.npz"%cache,X=np.vstack(X),F=np.vstack(F))
def slim(b,ease=(0.004,0.010,0.015,0.0135,0.0125,0.0125),wide=(0.0615,0.0620,0.0660,0.0705,0.0760),deep=(0.0835,0.0815,0.0785,0.0790,0.0820),cut=(0.014,0.044),fall=(1.004,1.010),rise=0.055):
    """The trousers that go with the jacket: a straight leg, a hand narrower at the hem than at the knee, that breaks once over the shoe and hangs a little lower at the heel."""
    z=b.V[:,2]; zw=b.h("spine_01")[2]+rise; zc=b.h("thigh_l")[2]-0.055; K,A=b.h("calf_l"),b.h("foot_l"); e=np.where(b.arm,-0.004,np.interp(z,[0.16,0.30,K[2],zc-0.10,zc,zw],list(ease))); f=b.T[(z[b.T]>0.17).all(1)]; use=np.unique(f); at=-np.ones(len(z),int); at[use]=np.arange(len(use)); vols=[b.closed((b.V+b.N*e[:,None])[use],at[f])]; ph=np.linspace(0,2*np.pi,48,endpoint=False)
    for sg in(1,-1):
        rows=[]
        for q in np.linspace(0.62,-0.07,24): k=np.clip((K[2]-q)/(K[2]-A[2]),-0.3,1.1); c=K*(1-k)+(A+[0.005,-0.012,0])*k; rx=np.interp(q,[-0.07,0.10,0.30,K[2],0.62],list(wide)); ry=np.interp(q,[-0.07,0.10,0.30,K[2],0.62],list(deep)); rows.append(np.column_stack([sg*(c[0]+rx*np.cos(ph)),c[1]+ry*np.sin(ph),np.full(48,q)]))
        n=48; m=len(rows); F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m-1) for j in range(n)]+[tuple(range(n))[::-1],tuple((m-1)*n+j for j in range(n))]; vols.append((np.vstack(rows),F if sg<0 else [g[::-1] for g in F]))
    v,F=voxels(vols,0.0095,12); d=np.minimum(arm_coord(b,v,"l")[1],arm_coord(b,v,"r")[1]); keep=(np.abs(v[:,0])<0.30)&~((d<60)&(np.abs(v[:,0])>0.24)); pins=dict(waist=v[:,2]>zw-0.030); V,T=b.V+b.N*0.0025,b.T
    if os.path.exists("out/%s_ankle.npz"%b.cache):                                          # they fall on his shoes, not on bare feet
        q=np.load("out/%s_ankle.npz"%b.cache,allow_pickle=True); Y=q["X"]; G=np.array([t_ for g in q["F"] for t_ in((g[0],g[1],g[2]),(g[0],g[2],g[3])) if len(set(t_))==3]); M=vnormals(Y,G); left=Y[:,0]>0; c=np.where(left[:,None],Y[left].mean(0),Y[~left].mean(0)); r=((M*(Y-c)).sum(1)<0); s=np.array([r[left].mean()>0.5,r[~left].mean()>0.5]); G=np.where((left[G[:,0]]&s[0]|~left[G[:,0]]&s[1])[:,None],G[:,::-1],G); f=b.T[(z[b.T]>0.10).all(1)]; V,T=np.vstack([V,Y]),np.vstack([f,G+len(V)])
    return v,F,keep,np.zeros(len(v),bool),np.zeros(len(v)),pins,fall,dict(zw=zw,zc=zc,leg_z=0.020,over=(V,T),edge=lambda p: np.minimum(zw-p[:,2],p[:,2]-cut[0]-cut[1]*np.clip((A[1]+0.050-p[:,1])/0.14,0,1)))
def round_neck(b,by=0.030,lean=0.12):
    """From now on the opening for the neck lies lower: where the band of a pullover sits, at the foot of the neck, not where a coat's collar begins."""
    c,n,_=b.neck(); n=nrm(n+lean*np.array([0,-1.0,0])); c=c-n*by; g=np.arange(-180,180,10.0); r=b.ring(c,n,g)[0].mean(); b.neck=lambda: (c,n,r); return b
def sweat(b):
    """A sweatshirt that has been washed too often: short in the body, its ribbed hem on the belt, the sleeves pushed up over the elbows, where the cloth of the forearm lies in rings."""
    round_neck(b); S,E,W=around(b,"l"); L1=1000*np.linalg.norm(E-S); L=L1+1000*np.linalg.norm(W-E); cut=L1+44; hem=b.h("spine_01")[2]+0.026
    v,F,keep,arm,s,pins,stretch,info=coat(b,0.0190,0.0180,0.0140,b.h("thigh_l")[2]-0.02-hem,(0.0155,0.0085),1.040,0.0,L-cut,size=0.0074); d,j=cKDTree(b.V).query(v,k=6); n=b.N[j].mean(1); n/=np.linalg.norm(n,axis=1,keepdims=True); p=b.V[j].mean(1); soft=lambda k: (k*k*(3-2*k))[:,None]
    k=soft(np.clip((hem+0.080-v[:,2])/0.045,0,1)*(~arm)); far_=((v-p)*n).sum(1); q=v+n*(0.0100-far_)[:,None]; q[:,2]=v[:,2]; v=v*(1-k)+q*k; k=soft(np.clip((s-(cut-66))/34,0,1)*arm); v=v*(1-k)+(v+n*(0.0042-far_)[:,None])*k            # ribs at hem and cuffs hold on to her: they come nearer, they do not run together
    w=arm*np.clip((s-130)/60,0,1)*np.clip((cut-40-s)/25,0,1); ph=0.9*noise(v/0.055); v=v+n*(0.0040*w*np.sin(2*np.pi*s/36.0+ph*2.0))[:,None]      # where the rings begin
    pins["hem"]=(~arm)&(v[:,2]<hem+0.028); pins["cuff"]=arm&(s>cut-28)&(s<cut+30); info["push"]=lambda a: np.interp(a,[0,70,150,L1-60,L1+10,cut-28,cut+60],[0,71,163,L1+14,L1+126,L1+152,L1+240]); return v,F,keep,arm,s,pins,stretch,info
def ownjeans(b):
    """A woman's straight jeans, ten years old: they lie close at the hip and have her knees in them; the leg falls over the boot."""
    if b.cache=="hana": return slim(b,[0.003,0.007,0.0105,0.0095,0.0090,0.0090],[0.0535,0.0530,0.0590,0.0665,0.0730],[0.0745,0.0725,0.0715,0.0740,0.0790],(0.030,0.040),(1.004,1.016),0.070)      # narrow, and a hand's breadth of shoe under them
    return slim(b,[0.005,0.010,0.0165,0.0135,0.0105,0.0095],[0.0620,0.0620,0.0660,0.0710,0.0755],[0.0840,0.0830,0.0785,0.0790,0.0815],(0.022,0.050),(1.006,1.022),0.070)
def jumper(b):
    """A thick jumper, a size too large, its neck stretched, a hand longer than the jacket that goes over it."""
    thin=b.cache=="hana"                                                                        # hers is fine merino, close to her, and ends above the jacket's hem
    round_neck(b,0.010 if thin else 0.024,0.10 if thin else 0.07); v,F,keep,arm,s,pins,stretch,info=coat(b,0.0072,0.0080,0.0072,0.070,(0.0065,0.0060),1.010,0.0) if thin else coat(b,0.0120,0.0125,0.0110,0.158,(0.0110,0.0085),1.018,0.0); hem=info["hem"]; pins["hem"]=(~arm)&(v[:,2]<hem+0.020); return v,F,keep,arm,s,pins,stretch,info
def straight(b,v,arm,z0,z1,much):
    """Stiff cloth does not go in at the waist: between hip and chest a coat hangs down as if there were none. much: how far the hollow is filled."""
    c=np.array([0,0.5*(v[(~arm)&(np.abs(v[:,2]-z0)<0.02)][:,1].max()+v[(~arm)&(np.abs(v[:,2]-z0)<0.02)][:,1].min())]); d=v[:,:2]-c; a=np.degrees(np.arctan2(d[:,0],-d[:,1])); r=np.linalg.norm(d,axis=1); g=np.arange(-180,180,4.0)
    def ring(z):
        m=(~arm)&(np.abs(v[:,2]-z)<0.014)&(np.abs(v[:,0])<0.26); q=np.array([np.percentile(r[m][np.abs((a[m]-x+180)%360-180)<7],70) if (np.abs((a[m]-x+180)%360-180)<7).any() else np.nan for x in g]); k=~np.isnan(q); q=np.interp(g,np.concatenate([g[k]-360,g[k],g[k]+360]),np.tile(q[k],3)); w=np.ones(7)/7; return np.convolve(np.concatenate([q[-3:],q,q[:3]]),w,"valid")
    R0,R1=ring(z0),ring(z1); at=lambda R: np.interp(a,np.concatenate([g,[180.0]]),np.concatenate([R,R[:1]])); u=np.clip((v[:,2]-z0)/(z1-z0),0,1); want=at(R0)*(1-u)+at(R1)*u; in_=(~arm)&(v[:,2]>z0)&(v[:,2]<z1)&(np.abs(v[:,0])<0.24); add=np.where(in_,np.maximum(want-r,0)*much*np.clip(np.minimum(u,1-u)/0.10,0,1),0); print("filled at the waist: %.0f mm at most"%(1000*add.max())); o=v.copy(); o[:,:2]+=d/np.maximum(r,1e-6)[:,None]*add[:,None]; return o
def waxed(b):
    """A waxed jacket worn over it, open at the neck down to the breastbone, hip length, its sleeves a little short: the left one ends above the inside of her wrist."""
    v,F,keep,arm,s,pins,stretch,info=coat(b,0.0230,0.0230,0.0210,0.122,(0.0195,0.0115),1.034,0.012,-30,yoke=0.22,throat=0.0225); hem,zs,L,cn,nn=(info[k] for k in("hem","zs","L","cn","nn")); cy=b.h("spine_03")[1]; low=0.012
    v=straight(b,v,arm,b.h("thigh_l")[2]+0.035,zs-0.135,0.88)
    def edge(p):
        sl,dl=arm_coord(b,p,"l"); sr,dr=arm_coord(b,p,"r"); s_=np.where(p[:,0]>0,sl,sr); d_=np.where(p[:,0]>0,dl,dr); q=p-cn; up=q@nn; rad=np.linalg.norm(q-np.outer(up,nn),axis=1); x=np.abs(p[:,0]-0.004); g=p[:,2]-hem
        g=np.where((s_>L-130)&(d_<130)&(x>0.24),(L-np.where(p[:,0]>0,34,20)-s_)/1000,g); hole=np.where(rad<0.125+low*0.4,-(up+0.004+low*np.clip(-q[:,1]/0.085,0,1)),9.0); zb=cn[2]-0.215; return np.minimum(np.minimum(g,hole),np.where((p[:,1]<cy-0.03)&(p[:,2]>zb-0.02)&(x<0.11),(x-0.37*(p[:,2]-zb))*0.93,9.0))
    q=v-cn; up=q@nn; pins["neck"]=(up>-0.060)&(np.linalg.norm(q-np.outer(up,nn),axis=1)<0.140)&(v[:,2]>zs-0.05); d=np.load("out/%s_jumper.npz"%b.cache,allow_pickle=True); X=d["X"]; G=[tuple(int(i) for i in dict.fromkeys(f)) for f in d["F"]]; T=np.array([t for f in G for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))]); N=vnormals(X,T)
    if (N*(X-np.column_stack([X[:,0]*0.6,np.full(len(X),X[:,1].mean()),X[:,2]]))).sum()<0: N=-N; T=T[:,::-1]
    info["over"]=(np.vstack([b.V+b.N*0.0025,X+N*0.0055]),np.vstack([b.T,T+len(b.V)])); info["sleeve"]=(1.050,1.095); info["edge"]=edge; return v,F,np.ones(len(v),bool),arm,s,pins,stretch,info
def newsjacket(b):
    """The red rain jacket of a television station: three thin layers that keep their shape, down over the hip, its cuffs closed with a tab, its zip open to the breastbone over a fine jumper."""
    v,F,keep,arm,s,pins,stretch,info=coat(b,0.0195,0.0215,0.0190,0.108,(0.0170,0.0110),1.022,0.012,-10,yoke=0.34,throat=0.0215); hem,zs,L,cn,nn=(info[k] for k in("hem","zs","L","cn","nn")); cy=b.h("spine_03")[1]; low=0.012
    v=straight(b,v,arm,b.h("thigh_l")[2]+0.035,zs-0.135,0.62)
    for sd,sg in(("l",1),("r",-1)):
        S,E,W=around(b,sd); f=nrm(W-E); m=arm&(v[:,0]*sg>0)&(s>L-105); q=v[m]-E; al=q@f; ax=E+np.outer(al,f); r=v[m]-ax; k=np.clip((s[m]-(L-100))/62,0,1); k=k*k*(3-2*k); n_=np.linalg.norm(r,axis=1); v[m]=ax+r*(1-k+k*np.clip(0.0370/np.maximum(n_,1e-4),0.55,1.0))[:,None]
    pins["cuff"]=arm&(s>L-30)
    def edge(p):
        sl,dl=arm_coord(b,p,"l"); sr,dr=arm_coord(b,p,"r"); s_=np.where(p[:,0]>0,sl,sr); d_=np.where(p[:,0]>0,dl,dr); q=p-cn; up=q@nn; rad=np.linalg.norm(q-np.outer(up,nn),axis=1); x=np.abs(p[:,0]-0.002); g=p[:,2]-hem
        g=np.where((s_>L-130)&(d_<130)&(x>0.24),(L+8-s_)/1000,g); hole=np.where(rad<0.125+low*0.4,-(up+0.004+low*np.clip(-q[:,1]/0.085,0,1)),9.0); zb=cn[2]-0.168; return np.minimum(np.minimum(g,hole),np.where((p[:,1]<cy-0.03)&(p[:,2]>zb-0.02)&(x<0.11),(x-0.40*(p[:,2]-zb))*0.93,9.0))
    q=v-cn; up=q@nn; pins["neck"]=(up>-0.060)&(np.linalg.norm(q-np.outer(up,nn),axis=1)<0.140)&(v[:,2]>zs-0.05); d=np.load("out/%s_jumper.npz"%b.cache,allow_pickle=True); X=d["X"]; G=[tuple(int(i) for i in dict.fromkeys(f)) for f in d["F"]]; T=np.array([t for f in G for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))]); N=vnormals(X,T)
    if (N*(X-np.column_stack([X[:,0]*0.6,np.full(len(X),X[:,1].mean()),X[:,2]]))).sum()<0: N=-N; T=T[:,::-1]
    info["over"]=(np.vstack([b.V+b.N*0.0025,X+N*0.0040]),np.vstack([b.T,T+len(b.V)])); info["sleeve"]=(1.035,1.060); info["edge"]=edge; return v,F,np.ones(len(v),bool),arm,s,pins,stretch,info
def overcoat(b):
    """A winter coat of heavy wool down to the knee, for the people at Mr Okafor's stall: straight, buttoned, room for a pullover."""
    return coat(b,0.0250,0.0260,0.0240,0.385,(0.0230,0.0260),1.012,0.0,2,yoke=0.45,throat=0.0190)
def tucked(b):
    """Canvas trousers whose ends are in her boots: they bag over the rim."""
    v,F,keep,arm,s,pins,stretch,info=trousers(b,(0.0,0.004,0.0075,0.0240,0.0270,0.0250),0.285,(1.012,1.050)); pins["ankle"]=v[:,2]<0.335; return v,F,keep,arm,s,pins,stretch,info
def anorak(b):
    """A thin nylon anorak, cut for anybody: too wide for him, down over the hips."""
    return coat(b,0.026,0.027,0.025,0.105,(0.022,0.012),1.030)
def trim(v,F,edge,keep):
    """Cuts the shell open along the line where edge is zero: the faces inside stay, and the points at their rim move onto the line, so that no voxel shows in it."""
    from collections import Counter
    c=np.array([v[list(f)].mean(0) for f in F]); g=edge(c); ok=(g>0)&np.array([all(keep[i] for i in f) for f in F]); F=[f for f,k in zip(F,ok) if k]; F=biggest(F,len(v)); v=v.copy(); e=Counter((min(a,b),max(a,b)) for f in F for a,b in zip(f,f[1:]+f[:1])); rim=np.unique([i for k,n in e.items() if n==1 for i in k]); T=np.array([t for f in F for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))]); N=vnormals(v,T)[rim]
    for _ in range(5):
        p=v[rim]; g=edge(p); D=np.stack([(edge(p+d)-edge(p-d))/0.004 for d in np.eye(3)*0.002],1); D-=(D*N).sum(1,keepdims=True)*N; n2=np.maximum((D**2).sum(1,keepdims=True),0.15); st=-g[:,None]*D/n2; l=np.linalg.norm(st,axis=1,keepdims=True); st*=np.minimum(1,0.008/np.maximum(l,1e-9)); v[rim]=p+st*0.8*(np.abs(g)<0.05)[:,None]
    return v,F
def pack(b,cache="looter",over="fieldjacket",r=(0.150,0.088,0.205),low=0.150,way=None):
    """A rucksack on the finished jacket: a soft box on his back, a lid, side pockets, and two straps that lie on the cloth."""
    q=np.load("out/%s_%s.npz"%(cache,over),allow_pickle=True); X=q["X"]; Fq=[tuple(int(i) for i in dict.fromkeys(f)) for f in q["F"]]; T=np.array([t for f in Fq for t in (((f[0],f[1],f[2]),(f[0],f[2],f[3])) if len(f)==4 else ((f[0],f[1],f[2]),))]); N=vnormals(X,T); ax=np.array([0,b.h("spine_03")[1],0])
    if (N*(X-ax)*[1,1,0]).sum()<0: N=-N
    kt=cKDTree(X); zs=b.h("upperarm_l")[2]; zc=zs-low; m=(np.abs(X[:,0])<0.12)&(np.abs(X[:,2]-zc)<r[2]*0.8)&(N[:,1]>0.5); back=np.percentile(X[m][:,1],82); c=np.array([0,back+r[1]*0.93,zc]); vols=[]
    def soft(c,r,e=0.42,n=36,k=18,lean=0.0):
        sg=lambda a: np.sign(a)*np.abs(a)**e; V=[];F=[]
        for i in range(k+1):
            v=np.pi*(i/k-0.5)
            for j in range(n): u=2*np.pi*j/n; x=sg(np.cos(v))*sg(np.cos(u)); y=sg(np.cos(v))*sg(np.sin(u)); z=sg(np.sin(v)); V.append((c[0]+r[0]*x*(1-0.07*z),c[1]+r[1]*y*(1-0.16*z),c[2]+r[2]*z))
        for i in range(k):
            for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
        return np.array(V),F
    vols.append(soft(c,r)); vols.append(soft(c+[0,r[1]*0.10,r[2]*0.80],(r[0]*1.03,r[1]*0.98,r[2]*0.27),0.55))                       # the lid
    vols.append(soft(c+[0,r[1]*0.86,-r[2]*0.40],(r[0]*0.70,r[1]*0.42,r[2]*0.46),0.5))
    for sg in(1,-1): vols.append(soft(c+[sg*r[0]*0.98,0.0,-r[2]*0.34],(0.040,r[1]*0.62,r[2]*0.44),0.55))
    S=b.h("upperarm_l"); ycl=b.h("clavicle_l")[1]
    for sg in(1,-1):
        way=np.array([[0.070*sg,back+0.020,zs+0.010],[0.088*sg,ycl+0.050,zs+0.070],[0.104*sg,ycl-0.030,zs+0.050],[0.112*sg,-0.12,zs-0.030],[0.118*sg,-0.14,zs-0.130],[0.150*sg,-0.09,zs-0.235],[0.172*sg,0.02,zs-0.290],[0.135*sg,back+0.018,zs-0.325]]); P_=[]
        for i in range(len(way)-1):
            a=[way[min(max(i+k,0),len(way)-1)] for k in(-1,0,1,2)]
            for t in np.linspace(0,1,9,endpoint=False): P_.append(0.5*((2*a[1])+(-a[0]+a[2])*t+(2*a[0]-5*a[1]+4*a[2]-a[3])*t*t+(-a[0]+3*a[1]-3*a[2]+a[3])*t**3))
        P_.append(way[-1]); P_=np.array(P_); d,j=kt.query(P_,k=6); nn=N[j].mean(1); nn/=np.linalg.norm(nn,axis=1,keepdims=True); lift=np.array([((X[kt.query_ball_point(X[j[i]].mean(0),0.026)]-X[j[i]].mean(0))@nn[i]).max() for i in range(len(P_))]); on=X[j].mean(1)+nn*(lift[:,None]+0.0055); w=np.exp(-((np.arange(len(P_))[:,None]-np.arange(len(P_))[None])/2.2)**2); w/=w.sum(1,keepdims=True); on=w@on; nn=w@nn; nn/=np.linalg.norm(nn,axis=1,keepdims=True); on[0]=P_[0]; on[-1]=P_[-1]; tt=np.gradient(on,axis=0); tt/=np.linalg.norm(tt,axis=1,keepdims=True); nn-=(nn*tt).sum(1,keepdims=True)*tt; nn/=np.linalg.norm(nn,axis=1,keepdims=True)
        w2=np.exp(-((np.arange(len(on))[:,None]-np.arange(len(on))[None])/4.0)**2); w2/=w2.sum(1,keepdims=True); nn=w2@nn; nn/=np.linalg.norm(nn,axis=1,keepdims=True); tt=w2@tt; tt/=np.linalg.norm(tt,axis=1,keepdims=True); nn-=(nn*tt).sum(1,keepdims=True)*tt; nn/=np.linalg.norm(nn,axis=1,keepdims=True); m_=len(on); sd_=np.cross(tt,nn); wd=np.interp(np.arange(m_),[0,5,9,32,38,m_],[0.036,0.040,0.054,0.054,0.034,0.030])/2; co=[(-1,-0.55),(-0.86,-1),(0.86,-1),(1,-0.55),(1,0.55),(0.86,1),(-0.86,1),(-1,0.55)]      # one band, padded over the shoulder
        V_=np.array([on[i]+sd_[i]*x*wd[i]+nn[i]*y*0.0058 for i in range(m_) for x,y in co]); F_=[(i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j) for i in range(m_-1) for j in range(8)]+[tuple(range(8))[::-1],tuple((m_-1)*8+j for j in range(8))]; vols.append((V_,F_))
    v,F=voxels(vols,0.0058,5); return v,F,np.ones(len(v),bool),np.zeros(len(v),bool),np.zeros(len(v)),{},(1,1),dict(c=c,r=np.array(r),back=back)
def hoodie(b):
    """A loose hooded sweater with a vest over it."""
    return coat(b,0.027,0.029,0.026,0.085,(0.020,0.010),1.035)
def cargo(b):
    """Loose trousers with bags at the thighs, pooling over the shoe."""
    return trousers(b,(0.040,0.042,0.036,0.032,0.027,0.013),0.052,(1.02,1.075))
def cardigan(b):
    """A knitted cardigan, open over a T-shirt, soft and a little too long; its neckline lies low."""
    return coat(b,0.014,0.017,0.016,0.090,(0.012,0.010),1.02,0.050)
def pyjama(b):
    """Loose flannel trousers."""
    return trousers(b,(0.026,0.030,0.032,0.029,0.019,0.009),0.088,(1.012,1.035))
def driverjacket(b):
    """A lined uniform jacket: to the hip, easy, with a waistband of its own."""
    return coat(b,0.024,0.025,0.023,0.070,(0.018,0.010),1.022)
def buttoned(b):
    """An old man's cardigan, buttoned over shirt and tie, a size too wide for him by now. The ribbed cuffs close round the wrists."""
    v,F,keep,arm,s,pins,stretch,info=coat(b,0.016,0.019,0.017,0.110,(0.014,0.012),1.024); L=info["L"]
    for sd,sg in(("l",1),("r",-1)):
        S,E,W=around(b,sd); f=nrm(W-E); m=arm&(v[:,0]*sg>0)&(s>L-90); q=v[m]-E; al=q@f; ax=E+np.outer(al,f); r=v[m]-ax; k=np.clip((s[m]-(L-84))/34,0,1); k=k*k*(3-2*k); v[m]=ax+r*(1-0.30*k)[:,None]
    return v,F,keep,arm,s,pins,stretch,info
def flannels(b):
    """Wool trousers with room, whose ends are tucked into something tied round the ankles: they bag over it."""
    v,F,keep,arm,s,pins,stretch,info=trousers(b,(0.006,0.007,0.027,0.022,0.015,0.009),0.112,(1.010,1.045)); pins["ankle"]=v[:,2]<0.128; return v,F,keep,arm,s,pins,stretch,info
def jeans(b):
    """Straight jeans, worn soft."""
    return trousers(b,(0.024,0.025,0.020,0.018,0.016,0.009),0.052,(1.012,1.050))
def slacks(b):
    """Plain cloth trousers with a straight leg."""
    return trousers(b,(0.030,0.031,0.028,0.025,0.018,0.009),0.050,(1.012,1.030))
def ankle(b):
    """Shoes that go up over the ankle, so that nothing shows between them and the trousers."""
    return boots(b,0.165)
def socks(b,top=0.185):
    """Thick socks: the foot with its toes together."""
    vols=[]
    for sd,sg in(("l",1),("r",-1)):
        m=(b.V[:,0]*sg>0)&~b.arm&(b.V[:,2]<top+0.05); An=b.h("foot_"+sd); P=b.V[m&(b.V[:,2]<0.13)]; toe=P[P[:,1]<An[1]-0.070]; h=ConvexHull(toe); u=np.unique(h.simplices); r=-np.ones(len(toe),int); r[u]=np.arange(len(u)); v=toe[u]; c=v.mean(0); T=r[h.simplices]; n=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]); T=np.where((((v[T].mean(1)-c)*n).sum(1)<0)[:,None],T[:,::-1],T); d=v-c; d/=np.linalg.norm(d,axis=1,keepdims=True); vols.append((v+d*0.0030,[tuple(t) for t in T]))
    e=np.where((b.V[:,2]<top+0.06)&~b.arm,0.0040,-0.012); V,T=b.closed(b.V+b.N*e[:,None]); vols.append((V,T)); v,F=voxels(vols,0.0045,8); keep=(v[:,2]<top)&(np.abs(v[:,0])<0.34); return v,F,keep,np.zeros(len(v),bool),np.zeros(len(v)),{},(1,1),dict(top=top)
def workpants(b):
    """Canvas trousers for the same work: room at the knee, narrow at the boot."""
    return trousers(b,(0.030,0.030,0.024,0.021,0.018,0.010),0.075,(1.012,1.045))
def drylegs(b):
    """Its legs: room at the seat and the knee, narrow at the ankle, where they go into the boot."""
    o=trousers(b,(0.004,0.0155,0.0300,0.0290,0.0215,0.0130),0.105,(1.018,1.070)); o[7]["over"]=undersuit(b,0.0075,0.0090); return o
def trousers(b,ease=(0.050,0.050,0.036,0.030,0.026,0.012),leg_z=0.045,stretch=(1.03,1.065)):
    """Wide work trousers from the waist to the boots."""
    z=b.V[:,2]; zw=b.h("spine_01")[2]+0.055; zc=b.h("thigh_l")[2]-0.055; e=np.interp(z,[0,0.12,0.30,b.h("calf_l")[2],zc,zw],list(ease)); e=np.where(b.foot,np.where(b.V[:,1]<b.h('foot_l')[1]-0.03,-0.004,0.050),e)
    e=np.where(b.arm,-0.004,e); V,T=b.closed(b.V+b.N*e[:,None]); v,F=voxels([(V,T)],0.0095,12); far=np.abs(v[:,0])>0.30; sg=np.where(v[:,0]>0,1,-1); A=b.h("foot_l"); fr=np.hypot(v[:,0]*sg-A[0],v[:,1]-A[1]-0.012); keep=(v[:,2]<zw)&(v[:,2]>leg_z)&~far&~((v[:,2]<0.16)&(fr>0.098+0.05*np.clip((v[:,2]-0.05)/0.11,0,1)))
    d=np.minimum(arm_coord(b,v,"l")[1],arm_coord(b,v,"r")[1]); keep&=~((d<60)&(np.abs(v[:,0])>0.24)); pins=dict(waist=v[:,2]>zw-0.030); return v,F,keep,np.zeros(len(v),bool),np.zeros(len(v)),pins,stretch,dict(zw=zw,zc=zc,leg_z=leg_z)

def toecap(P,An,ball,sg,n=40,m=16):
    """The front of a boot: a broad round cap over the toes instead of their own outline. -> (volume, outline on the ground)"""
    a=(ball-An)[:2]; a=a/np.linalg.norm(a); a=nrm(a+np.array([0.10*sg,0])); c=np.array([-a[1],a[0]]); q=P[:,:2]-An[:2]; al,cr=q@a,q@c; L=al.max()+0.013; r=al>al.max()-0.075; lo,hi=cr[r].min(),cr[r].max(); mid=(lo+hi)/2; hw=(hi-lo)/2+0.007; ln=0.098; cz=0.024; V=[]; F=[]
    p=lambda x,e: np.sign(x)*np.abs(x)**e
    for i in range(m+1):
        v=np.pi*(i/m-0.5)
        for j in range(n):
            u=2*np.pi*j/n; x=p(np.cos(v),0.86)*p(np.cos(u),0.90); y=p(np.cos(v),0.86)*p(np.sin(u),0.80); z=p(np.sin(v),0.86); g=An[:2]+a*(L-ln+ln*x)+c*(mid+hw*y); V.append((g[0],g[1],cz+(0.047 if z>0 else 0.030)*z+0.010*np.clip(-x,0,1)))
    for i in range(m):
        for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    V=np.array(V); k=m//2*n; return (V,F),V[k:k+n][V[k:k+n][:,1]<An[1]][:,:2]
def boots(b,top=0.265):
    """Work boots: a shaft round the calf, a broad toe over all toes, a lugged sole under the foot. Nothing falls here."""
    from body import noise
    vols=[]; A={}
    for sd,sg in(("l",1),("r",-1)):
        m=(b.V[:,0]*sg>0)&~b.arm&(b.V[:,2]<top+0.05); f=m&(b.V[:,2]<0.13); P=b.V[f]; H,K,An=leg_axis(b,sd); toe=P[(P[:,1]<An[1]-0.075)]; 
        def hull(p,e): h=ConvexHull(p); u=np.unique(h.simplices); r=-np.ones(len(p),int); r[u]=np.arange(len(u)); v=p[u]; c=v.mean(0); T=r[h.simplices]; n=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]); T=np.where((((v[T].mean(1)-c)*n).sum(1)<0)[:,None],T[:,::-1],T); d=v-c; d/=np.linalg.norm(d,axis=1,keepdims=True); return v+d*e,T
        cap,edge=toecap(P,An,b.h("ball_"+sd),sg); vols.append(cap); mid=P[(P[:,1]<An[1]+0.02)&(P[:,1]>An[1]-0.13)&(P[:,2]<0.09)]; vols.append(hull(mid,0.009)); heel=P[(P[:,1]>An[1]-0.05)&(P[:,2]<0.10)]; vols.append(hull(heel,0.010))
        q=np.vstack([P[(P[:,2]<0.045)&(P[:,1]>An[1]-0.10)][:,:2],edge]); h=ConvexHull(q); o=q[h.vertices]; c=o.mean(0); 
        def slab(e,z0,z1,pts,cc): d=pts-cc; d/=np.linalg.norm(d,axis=1,keepdims=True); r=pts+d*e; n=len(r); v=np.vstack([np.column_stack([r,np.full(n,z0)]),np.column_stack([r,np.full(n,z1)])]); F=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]; return v,F
        vols.append(slab(0.013,-0.022,0.012,o,c)); g=np.linspace(0,2*np.pi,40,endpoint=False)
        for z,rr in ((0.0,0),):
            rows=[]
            for zz in np.linspace(0.07,top+0.03,9):
                p=b.V[m&(abs(b.V[:,2]-zz)<0.012)][:,:2]; cc=p.mean(0); a=np.arctan2(p[:,1]-cc[1],p[:,0]-cc[0]); rad=np.hypot(*(p-cc).T); R=np.array([rad[np.abs((a-t+np.pi)%(2*np.pi)-np.pi)<0.35].max() if (np.abs((a-t+np.pi)%(2*np.pi)-np.pi)<0.35).any() else rad.mean() for t in g]); R=np.minimum(R,0.075)+np.interp(zz,[0.07,0.14,top],[0.010,0.014,0.013]); rows.append(np.column_stack([cc[0]+np.cos(g)*R,cc[1]+np.sin(g)*R,np.full(40,zz)]))
            n=40; v=np.vstack(rows); F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rows)-1) for j in range(n)]+[tuple(range(n))[::-1],tuple(range((len(rows)-1)*n,len(rows)*n))]; vols.append((v,F))
    v,F=voxels(vols,0.0052,10); keep=v[:,2]<top; return v,F,keep,np.zeros(len(v),bool),np.zeros(len(v)),{},(1,1),dict(top=top)
def still(b,name,make,out,both=True):
    v,F,keep,arm,s,pins,_,info=make(b); F=[f for f in F if all(keep[i] for i in f)]; use=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[use]=np.arange(len(use)); fa=np.array([tuple(r[i] for i in (f if len(f)==4 else tuple(f)+(f[-1],))) for f in F]); v=v[use]; np.savez(out,X=v,start=v,rest=v,F=fa,arm=arm[use],s=s[use],bv=b.V,bf=b.T,info=np.array([info],dtype=object)); print(name,len(v),"points",v.min(0).round(3),v.max(0).round(3))
def biggest(F,n):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    a=np.array([(f[i],f[(i+1)%len(f)]) for f in F for i in range(len(f))]); c=connected_components(coo_matrix((np.ones(len(a)),(a[:,0],a[:,1])),shape=(n,n)),directed=False)[1]; m=np.bincount(c[np.unique(a)]).argmax(); return [f for f in F if c[f[0]]==m]

def simulate(b,name,make,frames=80,bend=30.0,mass=0.5,out=None,gravity=2.2,body_off=0.0025,quality=6):
    t0=time.time(); v,F,keep,arm,s,pins,(kr,kl),info=make(b); cut=info.pop('edge',None); push=info.pop('push',None); v,F=trim(v,F,cut,keep) if cut else (v,biggest([f for f in F if all(keep[i] for i in f)],len(v))); use=np.unique([i for f in F for i in f]); r=-np.ones(len(v),int); r[use]=np.arange(len(use)); F=[tuple(r[i] for i in f) for f in F]; v=v[use]; arm=arm[use]; s=s[use]; pins={k:p[use] for k,p in pins.items()}
    print(name,"shell",len(v),"points",round(time.time()-t0,1),"s"); rest=v.copy(); c=v[~arm].mean(0) if (~arm).any() else v.mean(0)
    zt=v[:,2].max(); base=np.column_stack([(v[:,0])*kr,(v[:,1]-c[1])*kr+c[1],zt-(zt-v[:,2])*kl])
    if arm.any():
        for sd,sg in(("l",1),("r",-1)):
            S,E,W=around(b,sd); m=v[:,0]*sg>0; u,f=nrm(E-S),nrm(W-E); L1=np.linalg.norm(E-S)*1000; k=np.clip((s-40)/90,0,1)*m; k=k*k*(3-2*k); ax=np.where((s<L1)[:,None],S+np.outer(s,u)/1000,E+np.outer(s-L1,f)/1000); dirn=np.where((s<L1)[:,None],u,f); shoulder=S+np.array([0,0,0]); bs=np.column_stack([shoulder[0]*kr,(shoulder[1]-c[1])*kr+c[1],zt-(zt-shoulder[2])*kl])[0]; pr=v-ax; pr=pr-np.einsum("ij,ij->i",pr,dirn)[:,None]*dirn; e1,e2=info.get("sleeve",(1.07,1.10)); al=(np.where((s<L1)[:,None],np.outer(s*e1,u),np.outer(np.full(len(s),L1*e1),u)+np.outer((s-L1)*e2,f)) if push is None else np.where((s<L1)[:,None],np.outer(np.where(arm,push(s),s),u),np.outer(np.where(arm,push(L1),L1),u)+np.outer(np.where(arm,push(s)-push(L1),s-L1),f)))/1000; sl=bs+al+pr*1.02; base=base*(1-k[:,None])+sl*k[:,None]
    clear(); sc=bpy.context.scene; sc.frame_start,sc.frame_end=1,frames; sc.gravity=(0,0,-9.81*gravity)
    bV,bT=info.pop("over",None) or (b.V+b.N*body_off,b.T); d=obj("body",bV*SC,bT); dm=d.modifiers.new("d","DECIMATE"); dm.ratio=0.35; bv,bf=grab(d); clear(); body=obj("body",bv,bf); body.modifiers.new("c","COLLISION"); body.collision.thickness_outer=0.02; body.collision.cloth_friction=12.0; body.collision.damping=0.7
    o=obj("cloth",v*SC,F); o.shape_key_add(name="Basis"); k2=o.shape_key_add(name="rest"); k2.data.foreach_set("co",(base*SC).astype(np.float32).ravel()); k2.value=0; vg=o.vertex_groups.new(name="pin")
    for p in pins.values():
        for i in np.flatnonzero(p): vg.add([int(i)],1.0,"REPLACE")
    m=o.modifiers.new("cloth","CLOTH"); t=m.settings; t.quality=quality; t.mass=mass; t.air_damping=1.5; t.tension_stiffness=40; t.compression_stiffness=25; t.shear_stiffness=8; t.bending_stiffness=bend; t.tension_damping=10; t.compression_damping=10; t.shear_damping=6; t.bending_damping=1.5; t.bending_model="ANGULAR"; t.vertex_group_mass="pin"; t.pin_stiffness=1.0; t.rest_shape_key=k2
    cc=m.collision_settings; cc.collision_quality=2; cc.distance_min=0.02; cc.use_self_collision=True; cc.self_distance_min=0.020; cc.self_friction=5.0; m.point_cache.frame_start,m.point_cache.frame_end=1,frames
    for f in range(1,frames+1): sc.frame_set(f)
    X,_=grab(o); X/=SC; os.makedirs("out",exist_ok=True); fa=np.array([f if len(f)==4 else tuple(f)+(f[-1],) for f in F]); np.savez(out,X=X,start=v,rest=base,F=fa,arm=arm,s=s,bv=bv/SC,bf=np.array([f if len(f)==4 else tuple(f)+(f[-1],) for f in bf]),info=np.array([info],dtype=object),**{"pin_"+k:p for k,p in pins.items()})
    print(name,"fell in %.0f s, moved %.3f at most, %.3f on average"%(time.time()-t0,np.linalg.norm(X-v,axis=1).max(),np.linalg.norm(X-v,axis=1).mean()))
MAKE=dict(drytop=(drytop,dict(bend=40.0,mass=0.7)),drylegs=(drylegs,dict(bend=36.0,mass=0.7)),overcoat=(overcoat,dict(bend=75.0,mass=0.7)),newsjacket=(newsjacket,dict(bend=52.0,mass=0.5)),suittop=(suittop,dict(bend=48.0,mass=0.5)),coat=(coat,dict(bend=140.0,mass=0.8)),trousers=(trousers,dict(bend=40.0,mass=0.6)),jacket=(jacket,dict(bend=45.0,mass=0.5)),workpants=(workpants,dict(bend=30.0,mass=0.5)),cardigan=(cardigan,dict(bend=8.0,mass=0.45)),fieldjacket=(fieldjacket,dict(bend=60.0,mass=0.6)),pyjama=(pyjama,dict(bend=7.0,mass=0.35)),hoodie=(hoodie,dict(bend=18.0,mass=0.55)),cargo=(cargo,dict(bend=22.0,mass=0.5)),driverjacket=(driverjacket,dict(bend=48.0,mass=0.55)),jeans=(jeans,dict(bend=26.0,mass=0.5)),slacks=(slacks,dict(bend=10.0,mass=0.4)),anorak=(anorak,dict(bend=9.0,mass=0.35)),rainshell=(rainshell,dict(bend=15.0,mass=0.38)),fieldvest=(fieldvest,dict(bend=24.0,mass=0.45)),fieldpants=(fieldpants,dict(bend=15.0,mass=0.45)),suit=(suit,dict(bend=34.0,mass=0.55)),sweat=(sweat,dict(bend=3.5,mass=0.45,quality=8)),jumper=(jumper,dict(bend=12.0,mass=0.6)),waxed=(waxed,dict(bend=26.0,mass=0.6)),tucked=(tucked,dict(bend=26.0,mass=0.5)),ownjeans=(ownjeans,dict(bend=20.0,mass=0.5)),vest=(vest,dict(bend=9.0,mass=0.30)),slim=(slim,dict(bend=13.0,mass=0.45)),buttoned=(buttoned,dict(bend=11.0,mass=0.5)),flannels=(flannels,dict(bend=9.0,mass=0.5)))
if __name__=="__main__":
    b=Body(sys.argv[1],sys.argv[2])
    if sys.argv[3]=="socks": still(b,"socks",socks,"out/%s_socks.npz"%sys.argv[2]); sys.exit()
    if sys.argv[3]=="pack": still(b,"pack",lambda b: pack(b,sys.argv[2]),"out/%s_pack.npz"%sys.argv[2]); sys.exit()
    if sys.argv[3]=="hikers": still(b,"ankle",hikers,"out/%s_ankle.npz"%sys.argv[2]); sys.exit()
    if sys.argv[3]=="ankle": still(b,"ankle",ankle,"out/%s_ankle.npz"%sys.argv[2]); sys.exit()
    if sys.argv[3]=="rockboots": still(b,"boots",lambda b: boots(b,0.158),"out/%s_boots.npz"%sys.argv[2]); sys.exit()
    if sys.argv[3]=="wellies": still(b,"boots",lambda b: boots(b,0.345),"out/%s_boots.npz"%sys.argv[2]); sys.exit()
    if sys.argv[3]=="boots": still(b,"boots",boots,"out/%s_boots.npz"%sys.argv[2]); sys.exit()
    f,k=MAKE[sys.argv[3]]; simulate(b,sys.argv[3],f,frames=int(sys.argv[4]) if len(sys.argv)>4 else 70,out="out/%s_%s.npz"%(sys.argv[2],sys.argv[3]),**k)
