"""python3 theo_cave_helmet.py [preview.jpg] : the old red helmet (theo_helmet.py) over a cap of dark wool that comes down over his ears and his nape; the chin strap runs over the wool. Writes
SM_TheoCave_Helmet.fbx in the space of his body (the game hangs it on the head bone, ATDPerson), theo_cave_helmet.pkl, and tex/T_Theo_Cap_{BC,N,ORM}.png. His hair has to be hidden under it."""
import sys, pickle, numpy as np, bpy, os
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from body import Body, nrm, vnormals
import glove_tex as gt
b=Body("/home/claude/work/cast/MH_Theo_Body.fbx","theo"); F,T=b.FV,b.FT; F0,T0=F.copy(),T.copy(); top=F[:,2].max(); sk=F[(F[:,2]>top-0.075)&(np.abs(F[:,0])<0.10)]; wid=np.ptp(sk[:,0]); cy=(sk[:,1].min()+sk[:,1].max())/2; C=np.array([0,cy-0.001,top+0.037-0.104]); a=np.radians(-1.0); Rx=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); M=Rx@np.array([[0,1.0,0],[-1.0,0,0],[0,0,1.0]]); print("head top %.3f, %.0f mm wide, %.0f long, helmet at"%(top,wid*1000,np.ptp(sk[:,1])*1000),C.round(3))
put=lambda p: np.asarray(p,float)/1000@M.T+C
D=pickle.load(open("/home/claude/work/gear/out_Helmet.pkl","rb")); full=sum(len(p["T"]) for p in D["parts"]); hv=[]
for p in D["parts"]:
    v,t,c=gt.decimate(p["V"].astype(float)/1000,p["T"],p["UV"][p["T"]].astype(float),min(1.0,30000/full)); hv.append((v@M.T+C,np.asarray(t),np.asarray(c)))
kF=cKDTree(F); nF=vnormals(F,T); nF=nF if (nF*(F-F.mean(0))).sum()>0 else -nF                                   # the cradle rests on him, it does not go into him
for i,(v,t,c) in enumerate(hv):
    for _ in range(3): d,j=kF.query(v,k=5); n=nF[j].mean(1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6); h=((v-F[j].mean(1))*n).sum(1); v=v+n*(np.clip(0.0022-h,0,0.02)*(d[:,0]<0.03))[:,None]
    hv[i]=(v,t,c)
HB=BVHTree.FromPolygons([tuple(map(float,q)) for q in F],[tuple(map(int,q)) for q in T])                         # the head band and its pad go round his own head, not round an ellipse
def round_him(v,gap,thin):
    """gap: between the skin and the band's middle (m); thin: how much of its thickness is left. In front it sits higher, over the brows and half under the rim."""
    v=v.copy(); fr=np.clip((-(v[:,1]-cy)-0.015)/0.055,0,1); v[:,2]+=0.017*fr*fr*(3-2*fr); d=v[:,:2]-np.array([0,cy]); r=np.linalg.norm(d,axis=1); d=d/r[:,None]; g=np.arctan2(d[:,1],d[:,0]); own=1/np.sqrt((np.sin(g)/0.104)**2+(np.cos(g)/0.083)**2)
    def skin_(q,e):
        h=HB.ray_cast(Vector((float(e[0]*0.22),float(cy+e[1]*0.22),float(q))),Vector((float(-e[0]),float(-e[1]),0.0)),0.22); return 0.22-h[3] if h[0] is not None else np.nan
    a=np.linspace(-np.pi,np.pi,181); z=np.linspace(v[:,2].min(),v[:,2].max(),9); S=np.array([[skin_(q,(np.cos(w),np.sin(w))) for w in a] for q in z]); ear=np.abs(np.cos(a))>0.80                                      # over the ears it runs on the skull, not over them
    S[:,ear]=np.minimum(S[:,ear],np.nanpercentile(S[:,ear],35)); k=np.ones(9)/9; S=np.array([np.convolve(np.concatenate([q[-5:-1],q,q[1:5]]),k,"valid") for q in np.nan_to_num(S,nan=0.09)]); S=np.maximum(S,S.max(0)[None]-0.006)
    from scipy.interpolate import RegularGridInterpolator as I; rs=I((z,a),S,bounds_error=False,fill_value=None)(np.column_stack([v[:,2],g])); rn=rs+gap+(r-own)*thin; v[:,:2]=np.array([0,cy])+d*rn[:,None]; return v
for i,p_ in enumerate(D["parts"]):
    if p_["name"]=="band": hv[i]=(round_him(hv[i][0],0.0052,1.0),)+hv[i][1:]
    if p_["name"]=="pad": hv[i]=(round_him(hv[i][0],0.0046,0.55),)+hv[i][1:]
# ------------------------------------------------ the cap: a band of ribbed wool from under the helmet's rim down over the ears
def cap(n=120,m=15):
    g=np.linspace(-np.pi,np.pi,n,endpoint=False); ax=np.array([0,cy+0.004]); z1=top-0.052; brow=top-0.087; ear=top-0.152; nape=top-0.176
    fr=np.clip(np.cos(g),-1,1); af=np.abs(fr); low=np.where(fr>0,brow*af**0.55+ear*(1-af**0.55),ear*(1-af**1.2)+nape*af**1.2); e=np.stack([np.sin(g),-np.cos(g)],1)
    def hit(k,z):
        h=HB.ray_cast(Vector((float(ax[0]+e[k,0]*0.2),float(ax[1]+e[k,1]*0.2),float(z))),Vector((float(-e[k,0]),float(-e[k,1]),0.0)),0.2); return 0.2-h[3] if h[0] is not None else np.nan
    U=np.linspace(0,1,m); Z=z1+(low-z1)[None]*U[:,None]; R=np.array([[hit(k,Z[j,k]) for k in range(n)] for j in range(m)]); R=np.where(np.isfinite(R),R,np.nanmedian(R)); d=np.abs((np.arange(n)[:,None]-np.arange(n)[None]+n/2)%n-n/2)
    R=np.array([np.max([np.roll(q,i) for i in range(-3,4)],0) for q in R]); W=np.exp(-(d/2.6)**2); S=R@W/W.sum(0); S=np.maximum(S,R*0.94+S*0.06); S=S@np.exp(-(d/1.6)**2)/np.exp(-(d/1.6)**2).sum(0); sm=S.copy()
    for _ in range(3): sm[1:-1]=0.25*sm[:-2]+0.5*sm[1:-1]+0.25*sm[2:]
    S=np.maximum(sm,S-0.002)+0.0046; roll=[(0.0020,0.0),(0.0028,-0.0035),(0.0016,-0.0062),(-0.0016,-0.0066),(-0.0036,-0.0040),(-0.0036,0.006),(-0.0036,0.020)]     # a turned edge, and back up on the inside
    rows=[np.column_stack([ax+e*S[j][:,None],Z[j]]) for j in range(m)]+[np.column_stack([ax+e*(S[-1]+o)[:,None],Z[-1]+q]) for o,q in roll]; P=np.array(rows); P=np.concatenate([P,P[:,:1]],1); mm=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P[:,0],axis=0),axis=1))])*1000; ang=np.append(g,np.pi)
    V=P.reshape(-1,3); c=n+1; T_=[]
    for j in range(len(rows)-1):
        for k in range(n): a_=j*c+k; T_+= [(a_,a_+c,a_+1),(a_+1,a_+c,a_+c+1)]
    T_=np.array(T_); fn=np.cross(V[T_[:,1]]-V[T_[:,0]],V[T_[:,2]]-V[T_[:,0]]); q=T_[:2*n*(m-1)]; f2=fn[:2*n*(m-1)]; o_=V[q].mean(1)-np.array([ax[0],ax[1],0]); o_[:,2]=0
    if (f2*o_).sum()<0: T_=T_[:,::-1]
    UV=np.stack([np.repeat((ang/(2*np.pi)*6.0)[None],len(rows),0),np.repeat((mm/100.0)[:,None],c,1)],2).reshape(-1,2); return V,T_,UV[T_],m*c
CV,CT,CUV,CM=cap(); print("cap",len(CT),"tris",CV.min(0).round(3),CV.max(0).round(3))
def captex():
    """Two by two rib, 100 mm by 100 mm, worn: little balls of wool, dust."""
    import cv2; src_=open("webtex.py").read(); G_={}; exec(src_[:src_.index("n=2048;")],G_); field,save,st=G_["field"],G_["save"],G_["st"]; n=1024; big,mid,fin=field(n,200,41),field(n,46,42),field(n,8,43); v,u=np.meshgrid((np.arange(n)+0.5)/n,(np.arange(n)+0.5)/n,indexing="ij"); x=u*100; y=v*100; w=np.sin(x*2*np.pi/6.25); w=np.sign(w)*np.abs(w)**0.6; loop=np.sin((y+1.3*np.abs(((x/1.5625)%2)-1))*2*np.pi/3.125); ball=st(1.5,2.6,fin*0.75+mid*0.55)
    H=0.85*w+0.32*loop*(w>-0.3)+0.5*ball; col=np.float32([0.0235,0.0265,0.0360])*(0.72+0.26*(0.5+0.5*w)+0.12*(0.5+0.5*loop)+0.06*mid)[...,None]; col=col*(1-0.55*ball[...,None])+np.float32([0.085,0.088,0.095])*0.55*ball[...,None]; d=np.clip(0.16+0.10*big+0.10*fin,0,0.5)[...,None]*0.5; col=col*(1-d)+np.float32([0.130,0.112,0.090])*d; save("Theo_Cap",col,np.full((n,n),0.95,np.float32)+0.02*fin,np.zeros((n,n),np.float32),H,0.62+0.38*(0.5+0.5*w),100/n)
captex(); F=np.vstack([F0,CV[:CM]]); k_=(CT<CM).all(1); T=np.vstack([T0,CT[k_]+len(F0)])                    # from here on his head wears the cap
src=open("harness.py").read(); src=src[src.index("def seat("):src.index("# ------------------------------------------------ the harness")]; An=vnormals(F,T); G=dict(np=np,Vector=Vector,nrm=nrm,cKDTree=cKDTree,B=BVHTree.FromPolygons([tuple(map(float,q)) for q in F],[tuple(map(int,q)) for q in T]),An=An if (An*(F-F.mean(0))).sum()>0 else -An,kd=cKDTree(F),AV=F,AW=np.ones((len(F),1)),ray=None)
def ray(B,o,d,far=1.0): h=B.ray_cast(Vector(tuple(map(float,o))),Vector(tuple(map(float,d))),far); return (np.array(h[0]),h[3]) if h[0] is not None else (None,None)
G["ray"]=ray; exec(src,G); strap,buckle,WEB,MET=G["strap"],G["buckle"],G["WEB"],G["MET"]
def onto(q,l=0.002): h=G["B"].find_nearest(Vector(tuple(map(float,q))),0.5); n=G["An"][G["kd"].query(np.array(h[0]))[1]]; return np.array(h[0])+n*l
ch=F[(np.abs(F[:,0])<0.012)&(F[:,1]<cy-0.045)&(F[:,2]<top-0.17)&(F[:,2]>top-0.26)]; cb=ch[ch[:,2].argmin()] if len(ch) else np.array([0,cy-0.07,top-0.225]); print("under the chin",cb.round(3)); web=(0.505,0.745); J=[]
for sg in(1,-1):
    f=put((46,99*sg,0)); r=put((-64,88*sg,-30)); j=onto((0.085*sg,cy-0.030,top-0.158)); J.append(j); W=0.017
    strap([f,f*0.45+j*0.55+np.array([0.008*sg,0,0]),j],W,u=web,stiff=6,reach=0.03,thick=0.0016); strap([r,r*0.5+j*0.5+np.array([0.010*sg,0,0]),j+[0,0.004,0.002]],W,u=web,stiff=6,reach=0.03,thick=0.0016)
lo=cb+[0,0.016,-0.002]; mid=[onto((0.056*sg,cb[1]*0.45+(cy-0.03)*0.55,cb[2]+0.018)) for sg in(1,-1)]; C_,t,N,S=strap([J[0],mid[0],onto(lo),mid[1],J[1]],0.019,u=web,stiff=5,reach=0.03,thick=0.0018)
for sg,j in zip((1,-1),J): i=np.linalg.norm(C_-j,axis=1).argmin(); i=min(max(i,4),len(C_)-5); buckle(C_[i],t[i],N[i],0.0125,0.010,0.0016)
i=np.linalg.norm(C_-mid[0],axis=1).argmin(); buckle(C_[i],t[i],N[i],0.0125,0.0165,0.0019)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def make(name,parts,mats):
    V=np.vstack([p[0] for p in parts]); n=np.cumsum([0]+[len(p[0]) for p in parts]); Tt=np.vstack([p[1]+k for p,k in zip(parts,n)]); U=np.vstack([p[2] for p in parts]); m=np.concatenate([np.full(len(p[1]),p[3]) for p in parts]); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],Tt.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",m.astype(np.int32)); me.polygons.foreach_set("use_smooth",[True]*len(Tt)); [me.materials.append(bpy.data.materials.new(k)) for k in mats]; me.validate(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o,V,Tt
parts=[(CV,CT,CUV,3)]+[(*p,0) for p in hv]+[(p["V"],p["T"],p["UV"],1) for p in WEB]+[(p["V"],p["T"],p["UV"],2) for p in MET]; o,V,Tt=make("SM_TheoCave_Helmet",parts,["M_Theo_Helmet","M_Theo_Webbing","M_Theo_Metal","M_Theo_Cap"]); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath="/home/claude/work/cast/SM_TheoCave_Helmet.fbx",use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,path_mode="STRIP"); print("SM_TheoCave_Helmet tris",len(Tt),V.min(0).round(3),V.max(0).round(3)); pickle.dump(parts,open("/home/claude/work/cast/theo_cave_helmet.pkl","wb"))
if len(sys.argv)>1:
    import prev; from prev import scene, shoot, add; from PIL import Image
    s=scene(sun=3.0,sky=0.9); sys.argv=["x","y","z"]; q=open("prevg.py").read(); exec(q[q.index("def material"):q.index("z0,z1=9,-9")].replace("/home/claude/work/cloth/tex/T_%s_%s.png","%s/T_%s_%s.png").replace('%(tex,k)','%(("/home/claude/work/gear/tex" if tex.startswith("Gear") else "/home/claude/work/cloth/tex"),tex,k)')); ms=[material(n,n) for n in("Theo_Helmet","Theo_Webbing","Theo_Metal","Theo_Cap")]
    for p in parts: add(p[0],p[1],p[2],ms[p[3]])
    add(F0,T0,None,prev.material("skin","",(0.45,0.26,0.19))); ims=[]; c=np.array([0,cy,top-0.10])
    for e in((0.15,-1,0.05),(0.75,-0.8,0.1),(1,0.05,0.0),(-0.6,1,0.15))[:3]: e=np.array(e); shoot("/tmp/h.png",c+e/np.linalg.norm(e)*1.05,c,(0,0,1),lens=70,res=(640,640),samples=14,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/h.png").convert("RGB"))
    im=Image.new("RGB",(2560,640)); [im.paste(x,(640*i,0)) for i,x in enumerate(ims)]; im.save("/home/claude/work/cast/theo_cave_helmet.jpg",quality=90)
