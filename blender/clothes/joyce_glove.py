"""python3 joyce_glove.py : Joyce's gloves: thin claret wool, a cream line round the cuff, the tip of the index finger darned in a red that does not quite match.
The left one goes on her own hand, with the cuff drawn over the cardigan's sleeve (out/joyce_glove_l.pkl for export_kit.py, which then leaves her left hand out; the sleeve in
out/joyce_cardigan.pkl is drawn in under the cuff, the first one is kept as .free.pkl). The right one is the same glove with nothing in it, fallen flat on a table: SM_Joyce_Glove.fbx.
Both have tex/T_Joyce_Glove_{BC,N,ORM}.png. Lengths on the glove in millimetres."""
import sys, os, pickle, numpy as np, cv2, bpy
sys.path[:0]=["/home/claude/work/hands","/home/claude/work/cloth"]; os.chdir("/home/claude/work/cloth"); src="/home/claude/work/cast/MH_Joyce_Body.fbx"
from rigdata import load
from uvraster2 import raster
import glove_tex as gt
from glove_tex import srgb, sstep, bleed
from dress import MAIN, unwrap, settle
from body import vnormals, noise
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
H=load(src,"../cloth/joyce_hands"); B=H["bones"]; h=lambda n: np.asarray(B[n]["head"],float); nz=lambda v: v/np.linalg.norm(v); S=2048; sd="l"
fing=sorted(n for n in B if any(n.startswith(k) for k in("thumb","index","middle","ring","pinky","hand_","wrist","lowerarm")) and n.endswith("_l")); names=[n for n in MAIN if n in B]+[n for n in fing if n not in MAIN]; ix={n:i for i,n in enumerate(names)}
W0,E0=h("hand_l"),h("lowerarm_l"); fo=nz(W0-E0); V=H["V"]; q=V-W0; keep=(np.linalg.norm(q,axis=1)<0.24)&(q@fo>-0.078); fs=[f for f in H["F"] if all(keep[v] for v in f)]; use=np.unique([v for f in fs for v in f]); k=np.round(V[use]*1e5).astype(np.int64); _,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); at=dict(zip(use,inv)); X=V[use][first].copy(); T=[]
for f in fs:
    g=[at[v] for v in f]
    for a in range(1,len(g)-1):
        if len({g[0],g[a],g[a+1]})==3: T.append((g[0],g[a],g[a+1]))
T=np.array(T); n=len(X); w=np.zeros((n,len(names)))
for a,v in enumerate(use[first]):
    for b,x in H["W"][v]:
        while b is not None and b not in ix: b=B[b]["parent"]
        w[a,ix[b or "hand_l"]]+=x
e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); L=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); deg=np.maximum(np.asarray(L.sum(1)).ravel()[:,None],1)
def out_(Y): N=vnormals(Y,T); return N if (N*(Y-Y.mean(0))).sum()>0 else -N
Y=X+out_(X)*0.0019
for i in range(14): Y=Y+(0.52 if i%2==0 else -0.54)*(L@Y/deg-Y)
for i in range(5): Y=Y+0.35*(L@Y/deg-Y)
N=out_(Y); Y=Y+N*(((X+out_(X)*0.0012-Y)*N).sum(1).clip(0,0.004))[:,None]; F0=nz(h("middle_01_l")-W0); T0=h("index_01_l")-h("pinky_01_l"); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(h("index_03_l")-h("index_01_l"))>0 else -P0
al=(Y-W0)@fo*1000; cu=np.clip((-al-4)/16,0,1); cu=cu*cu*(3-2*cu); N=out_(Y); Y=Y+N*(cu*0.0034+0.0012*np.exp(-((al+62)/9.0)**2)*cu)[:,None]                      # the cuff lies over the sleeve
al=(Y-W0)@fo*1000; u=(Y-W0)@F0*1000; v=(Y-W0)@T0*1000; N=out_(Y); pn=N@P0; side=np.cross(fo,P0); side/=np.linalg.norm(side); ra=np.arctan2((Y-W0)@side,(Y-W0)@nz(P0-(P0@fo)*fo)); tip=h("index_03_l")+nz(h("index_03_l")-h("index_02_l"))*0.021; dt=np.linalg.norm(Y-tip,axis=1)*1000*(1-0.6*(w[:,[i for i,m in enumerate(names) if m.startswith("index")]].sum(1)<0.5)*-1.0)
F=[tuple(int(i) for i in t) for t in T]; cut=settle((pn[T].mean(1)>0).astype(int),F,n); UV=unwrap(Y,F,cut); C=np.array([[u_[0],u_[1],u_[2]] for u_ in UV],float); px=np.zeros_like(C); hw=[]
for c in(0,1):
    m=cut==c; a=C[m].reshape(-1,2); b=np.stack([u,v],-1)[T[m]].reshape(-1,2); a0,b0=a.mean(0),b.mean(0); area=np.linalg.norm(np.cross(Y[T[m]][:,1]-Y[T[m]][:,0],Y[T[m]][:,2]-Y[T[m]][:,0]),axis=1).sum()/2*1e6; e1,e2=C[m][:,1]-C[m][:,0],C[m][:,2]-C[m][:,0]; k=np.sqrt(area/(np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2)); M=np.linalg.lstsq((a-a0)*k,b-b0,rcond=None)[0]; f0=nz(M[:,0]); R=np.array([[f0[0],f0[1]],[-f0[1],f0[0]]]); Q=((C[m]-a0)*k)@R.T; hw.append((Q.reshape(-1,2).min(0),Q.reshape(-1,2).max(0))); px[m]=Q
D=min((S-24)/max(x[1][0]-x[0][0] for x in hw),(S-36)/sum(x[1][1]-x[0][1] for x in hw)); y0=12.0
for c in(0,1): m=cut==c; px[m]=(px[m]-hw[c][0])*D+np.array([12.0,y0]); y0+=(hw[c][1][1]-hw[c][0][1])*D+12
A=np.column_stack([u,v,pn,al,np.cos(ra),np.sin(ra),dt,Y*1000,N])[T]; im,mask=raster(px/S,A,S,S); on=mask>0; print("glove",n,"points",len(T),"triangles, %.1f px/mm, charts"%D,[(np.round(x[1]-x[0]).tolist()) for x in hw])
u_,v_,pn_,al_=[im[...,i] for i in range(4)]; an=np.arctan2(im[...,5],im[...,4]); dt_=im[...,6]; yy,xx=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32),indexing="ij"); a,c=xx/D,yy/D; rng=np.random.default_rng(4); big,mid,fin,pin=[gt.noise2(S,S,s*D,rng,o) for s,o in((34,2),(9,3),(2.4,3),(0.6,2))]
def stitch(across,along,wale,row): x=across/wale; fx=x-np.floor(x)-0.5; r=along/row+np.abs(fx)*0.9; fy=r%1.0-0.5; return np.clip(1-((np.abs(fx)-0.24)/0.23)**2,0,1)*np.sqrt(np.clip(1-(fy/0.52)**2,0,1))
CL=np.float32([0.1020,0.0078,0.0190]); CREAM=np.float32([0.560,0.480,0.340]); DARN=np.float32([0.225,0.0175,0.0195]); leg=stitch(c,a,2.5,1.95); cuff=sstep(-6,-12,al_); rib=0.5+0.5*np.cos(an*27)
wool=CL*((0.42+0.66*leg)*(1+0.13*pin+0.10*fin+0.07*mid))[...,None]; fl=(sstep(1.2,2.2,pin)*0.35)[...,None]; wool=wool*(1-fl)+np.float32([0.190,0.040,0.055])*fl; band=sstep(4.4,3.6,np.abs(al_+42)); cr=CREAM*((0.52+0.56*leg)*(1+0.08*pin+0.06*mid))[...,None]; col=wool*(1-band[...,None])+cr*band[...,None]; Hh=0.42*leg+0.05*fin; Hh=Hh*(1-cuff)+cuff*(0.34*leg+1.25*rib); col=col*(1-cuff*0.42*(1-rib))[...,None]
i,j=np.floor(a/2.1),np.floor(c/2.1); over=((i+j)%2)>0.5; t=np.sqrt(np.clip(np.where(over,1-np.abs((a/2.1)%1-0.5)*2,1-np.abs((c/2.1)%1-0.5)*2),0,1)); m=sstep(17.5,15.5,dt_+1.3*mid); col=col*(1-m[...,None])+DARN*((0.42+0.70*t)*np.where(over,1.0,0.84)*(1+0.12*pin))[...,None]*m[...,None]; Hh=Hh*(1-m)+(0.62*t+0.25)*m; run=np.exp(-((dt_-18.5)/1.4)**2)*(0.5+0.5*np.sin((a+c)*2*np.pi/3.0)); col=col*(1-0.7*run[...,None])+DARN*0.9*0.7*run[...,None]                       # the darn, and its long stitches into the good wool
worn=np.clip(0.35*sstep(0.55,0.95,pn_)*(u_>30)+0.30*np.exp(-((u_-84)/16)**2)*(pn_>0),0,0.6)*(0.7+0.3*mid); col=col*(1-0.35*worn[...,None])+np.float32([0.120,0.045,0.045])*0.35*worn[...,None]; bob=sstep(1.4,2.2,fin*0.8+mid*0.5); col=col*(1-0.30*bob[...,None])+np.float32([0.175,0.040,0.050])*0.30*bob[...,None]; Hh=Hh+0.30*bob
gr=np.clip(0.10+0.10*mid+0.12*big,0,0.4)[...,None]; col=col*(1-gr*0.6)+np.float32([0.045,0.030,0.026])*gr*0.6; ao=np.clip(0.60+0.40*np.clip(Hh/0.5,0,1),0.3,1); ro=np.clip(0.92+0.02*fin,0.8,0.98); dx=(np.roll(Hh,-1,1)-np.roll(Hh,1,1))/(2/D); dy=(np.roll(Hh,-1,0)-np.roll(Hh,1,0))/(2/D)
# the raster's rows run downwards, the chart's c does too
Nm=np.dstack([-dx,-dy,np.ones_like(Hh)]); Nm/=np.linalg.norm(Nm,axis=2,keepdims=True); I=bleed(np.dstack([col,np.dstack([ao,ro,np.zeros_like(ao)]),Nm]).astype(np.float32),on); save=lambda k,x: cv2.imwrite("tex/T_Joyce_Glove_%s.png"%k,x.round().clip(0,255).astype(np.uint8)[...,::-1]); save("BC",srgb(np.clip(I[...,:3],0.003,0.9))*255); save("ORM",I[...,3:6]*255); save("N",I[...,6:9]*127.5+127.5)
# --- on her hand: the sleeve goes in under the cuff
P=px/S; pickle.dump(dict(parts=[dict(V=Y,T=T,UV=P,W=w)],names=names,name="Joyce_Glove"),open("out/joyce_glove_l.pkl","wb"),protocol=4)
free="out/joyce_cardigan.free.pkl"; J=pickle.load(open(free if os.path.exists(free) else "out/joyce_cardigan.pkl","rb"))
if not os.path.exists(free): pickle.dump(J,open(free,"wb"),protocol=4)
kt=cKDTree(Y); moved=0
for p in J["parts"]:
    q=p["V"]-W0; t_=q@fo; axis=W0+np.outer(t_,fo); r=p["V"]-axis; rl=np.linalg.norm(r,axis=1); m=(p["V"][:,0]>0)&(t_>-0.150)&(t_<0.03)&(rl<0.10)
    if not m.any(): continue
    near=np.abs(((Y-W0)@fo)[None]-t_[m][:,None]); an_=np.arctan2(r[m]@side,r[m]@nz(P0-(P0@fo)*fo)); lim=np.zeros(m.sum())
    for i_,(tt,aa) in enumerate(zip(t_[m],an_)):
        tt=np.clip(tt,-0.074,0.0); g=(np.abs((Y-W0)@fo-tt)<0.010)&(np.abs((ra-aa+np.pi)%(2*np.pi)-np.pi)<0.35); lim[i_]=(np.linalg.norm((Y-W0)-np.outer((Y-W0)@fo,fo),axis=1)[g].min() if g.any() else 0.030)-0.0024
    k=np.clip((t_[m]+0.135)/0.055,0,1); k=k*k*(3-2*k); new=np.minimum(rl[m],lim); f=(1-k)+k*new/np.maximum(rl[m],1e-6); moved=max(moved,(rl[m]*(1-f)).max()); p["V"][m]=axis[m]+r[m]*f[:,None]
import neckline; from body import Body; neckline.follow(Body("/home/claude/work/cast/MH_Joyce_Body.fbx","joyce"),"Joyce",J); neckline.lift("Joyce",J,(131.99,-1.05),(134.6,-2.2))      # the raised arm must neither pull the neckline off her neck nor push her shoulder through the wool
pickle.dump(J,open("out/joyce_cardigan.pkl","wb"),protocol=4); print("sleeve drawn in by up to %.1f mm"%(moved*1000))
# --- the other one, empty: turned over to a right hand, laid down, let fall
M=np.array([[1.0,0,0],[0,-1,0],[0,0,1]]); Z=np.column_stack([(Y-W0)@F0,(Y-W0)@T0*-1,(Y-W0)@-P0]); over=np.linalg.det(np.array([F0,-T0,-P0]))<0; TR=(T[:,::-1] if over else T).copy(); Z[:,2]-=np.interp(Z[:,0],np.linspace(Z[:,0].min(),Z[:,0].max(),12),[np.median(Z[:,2][np.abs(Z[:,0]-x)<0.012]) if (np.abs(Z[:,0]-x)<0.012).any() else 0 for x in np.linspace(Z[:,0].min(),Z[:,0].max(),12)]); rest=Z.copy()
def fall(Q,TQ,frames=60):
    """A coarse glove falls; the fine one goes along with it."""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    SC=10.0; flat=Q*[1,1,0.50]; flat[:,2]+=0.014; me=bpy.data.meshes.new("g"); me.from_pydata((flat*SC).tolist(),[],TQ.tolist()); o=bpy.data.objects.new("g",me); sc=bpy.context.scene; sc.collection.objects.link(o); fl=bpy.data.meshes.new("f"); fl.from_pydata([(-6,-6,0),(6,-6,0),(6,6,0),(-6,6,0)],[],[(0,1,2,3)]); fo_=bpy.data.objects.new("f",fl); sc.collection.objects.link(fo_); fo_.modifiers.new("c","COLLISION"); fo_.collision.thickness_outer=0.010; fo_.collision.cloth_friction=40
    o.shape_key_add(name="Basis"); k2=o.shape_key_add(name="rest"); k2.data.foreach_set("co",(Q*SC).astype(np.float32).ravel()); k2.value=0; m=o.modifiers.new("c","CLOTH"); t=m.settings; t.quality=6; t.mass=0.35; t.air_damping=2.0; t.tension_stiffness=25; t.compression_stiffness=10; t.shear_stiffness=6; t.bending_stiffness=0.6; t.bending_model="ANGULAR"; t.tension_damping=8; t.compression_damping=8; t.bending_damping=1.0; t.rest_shape_key=k2; cc=m.collision_settings; cc.collision_quality=2; cc.distance_min=0.010; cc.use_self_collision=True; cc.self_distance_min=0.012; cc.self_friction=8.0; sc.frame_start,sc.frame_end=1,frames; m.point_cache.frame_start,m.point_cache.frame_end=1,frames; sc.gravity=(0,0,-9.81*2.5)
    for f in range(1,frames+1): sc.frame_set(f)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); G=np.zeros(len(ev.vertices)*3); ev.vertices.foreach_get("co",G); return G.reshape(-1,3)/SC
QV,QT,_=gt.decimate(Z,TR,np.zeros((len(TR),3,2)),min(1.0,3600/len(TR))); QV=np.asarray(QV,float); QT=np.asarray(QT); GQ=fall(QV,QT); print("coarse",len(QV),"points fell to",GQ.min(0).round(4),GQ.max(0).round(4)); d_,j_=cKDTree(QV).query(Z,k=6); w_=1/(d_+0.0015)**2; w_/=w_.sum(1,keepdims=True); G=Z+np.einsum("nk,nkj->nj",w_,(GQ-QV)[j_])
from glove1 import Smooth; G=G*0.92                                                              # wool that nobody stretches is smaller
G=Smooth(len(G),F)(G,2,0.4); G[:,2]-=G[:,2].min(); G[:,:2]-=(G[:,:2].min(0)+G[:,:2].max(0))/2; print("flat glove",G.min(0).round(4),G.max(0).round(4))
# the edge of the cuff turned in, so that one sees wool and not nothing
from collections import Counter
cn=Counter(); dr={}
for a_ in TR:
    for x,y in((a_[0],a_[1]),(a_[1],a_[2]),(a_[2],a_[0])): cn[(min(x,y),max(x,y))]+=1; dr[(min(x,y),max(x,y))]=(int(x),int(y))
nx={x:y for k_,(x,y) in dr.items() if cn[k_]==1}; lp=[]
while nx:
    x=next(iter(nx)); l=[x]; y=nx.pop(x)
    while y!=x and y in nx: l.append(y); y=nx.pop(y)
    lp.append(l)
lp=max(lp,key=len)
def lip(P,T_,U,l,inward,depth):
    NN=vnormals(P,T_); f_=P[T_]; NN=NN if (np.cross(f_[:,1]-f_[:,0],f_[:,2]-f_[:,0])*(f_.mean(1)-P.mean(0))).sum()>0 else -NN; V2=[P[l],P[l]-NN[l]*0.0011-inward*0.0004,P[l]-NN[l]*0.0013+inward*depth]; n_=len(l); V2=np.vstack(V2); t2=[]
    for r in range(2):
        for i_ in range(n_): j_=(i_+1)%n_; t2+=[(r*n_+j_,r*n_+i_,(r+1)*n_+i_),(r*n_+j_,(r+1)*n_+i_,(r+1)*n_+j_)]
    uv=dict(); 
    for f_,q_ in zip(T_,U):
        for x,y in zip(f_,q_): uv.setdefault(int(x),y)
    b_=np.array([uv[x] for x in l]); U2=np.vstack([b_,b_+[0.002,0],b_+[0.022,0]]); t2=np.array(t2); r0=t2[len(t2)//2:]; c3=np.cross(V2[r0[:,1]]-V2[r0[:,0]],V2[r0[:,2]]-V2[r0[:,0]]); t2=t2[:,::-1] if (c3*np.vstack([NN[l]]*3)[r0[:,0]]).sum()>0 else t2; return V2,t2,U2[t2]
UR=(P[:,::-1] if over else P).copy(); LV,LT,LU=lip(G,TR,UR,lp,np.array([1.0,0,0]),0.014); GV=np.vstack([G,LV]); GT=np.vstack([TR,LT+len(G)]); GU=np.concatenate([UR,LU]); nn_=np.cross(GV[GT[:,1]]-GV[GT[:,0]],GV[GT[:,2]]-GV[GT[:,0]])
pickle.dump(dict(parts=[dict(V=GV,T=GT,UV=GU,W=None)],name="Joyce_Glove"),open("out/joyce_glove_flat.pkl","wb"),protocol=4)
LV,LT,LU=lip(Y,T,P,[x for x in lp],fo,0.014); LV2=LV; pickle.dump(dict(parts=[dict(V=Y,T=T,UV=P,W=w),dict(V=LV,T=LT,UV=LU,W=np.vstack([w[lp]]*3))],names=names,name="Joyce_Glove"),open("out/joyce_glove_l.pkl","wb"),protocol=4)
import bmesh
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
me=bpy.data.meshes.new("SM_Joyce_Glove"); me.from_pydata(GV.tolist(),[],GT.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",GU.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth",np.ones(len(GT),bool)); me.materials.append(bpy.data.materials.new("M_Joyce_Glove")); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new("SM_Joyce_Glove",me); bpy.context.scene.collection.objects.link(ob); ob.select_set(True); bpy.context.view_layer.objects.active=ob
bpy.ops.export_scene.fbx(filepath="out/SM_Joyce_Glove.fbx",use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,use_mesh_modifiers=True); print("SM_Joyce_Glove tris",len(GT))
