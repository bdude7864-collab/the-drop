"""python3 carrick_hat.py : Owen Carrick's hard hat, white, with nothing on it but his own name; it has never been dropped. Fitted on his head in the space of his body, as
the crew's helmets are: the game hangs it on the head bone (ATDPerson's Helmet). Outside the shell with three ribs, peak and rain gutter; inside the dark band with its foam
at the brow and the wheel at the nape. Writes out/SM_Carrick_Hat.fbx (one slot, M_Carrick_Hat), tex/T_Carrick_Hat_{BC,N,ORM}.png and carrick_hat.pkl for the previews."""
import sys, os, pickle, numpy as np, bpy
sys.path[:0]=["/home/claude/work/cloth","/home/claude/work/hands"]; os.chdir("/home/claude/work/cloth"); sys.argv=["dress.py","x"]
import cv2, carrick
from charts import *
from body import Body, nrm
from glove_tex import lin
from scipy.spatial import cKDTree
b=Body("/home/claude/work/cast/MH_Carrick_Body.fbx","carrick"); at=Atlas(2048,(0.70,0.70,0.69)); F=b.FV; HD=b.h("head")
top=F[:,2].max(); sk=F[(F[:,2]>top-0.115)&(F[:,2]<top-0.095)]; front,back=sk[:,1].min(),sk[:,1].max(); hi=F[(F[:,2]>top-0.082)&(F[:,2]<top-0.066)]; half=np.abs(hi[:,0]).max(); C=np.array([0.0,(front+back)/2+0.002,0.0])
HAIR=0.008; RIMF,TILT=top-0.066,np.radians(4.5); print("skull: top",round(top,4),"front",round(front,4),"back",round(back,4),"half width",round(half,4),"; rim in front at",round(RIMF,4))
AY,AX=(back-front)/2+HAIR+0.023,half+HAIR+0.026; HH=0.066+HAIR+0.037                                              # half length, half width and height of the shell over its rim
def place(P):
    """From the hat's own space (x to his left, y back, z up, the rim at 0) onto his head: a little lower behind."""
    P=np.asarray(P,float); c,s=np.cos(TILT),np.sin(TILT); y=P[...,1]; z=P[...,2]; q=np.stack([P[...,0],y*c+z*s,z*c-y*s],-1); return q+np.array([0,C[1]+0.004,RIMF-AY*np.sin(TILT)+0.002])
def shell(ph,el):
    """A point of the outside: ph round the head from the front (+ to his left), el 0 at the rim, 1 at the crown."""
    ph,el=np.broadcast_arrays(np.asarray(ph,float),np.asarray(el,float)); a=el*np.pi/2; r=np.cos(a)**0.80; h=np.sin(a)**0.93; x,y=np.sin(ph)*AX*r,-np.cos(ph)*AY*r; n=2.25; sq=(np.abs(np.sin(ph))**n+np.abs(np.cos(ph))**n)**(-1/n); x,y=x*sq,y*sq; z=HH*h; keel=sstep(0.42,0.62,el); fr=sstep(0.30,0.46,el)
    rib=sum(k*np.exp(-np.abs((x-c)/w)**3.0) for c,w,k in((0.0,0.0125,1.0),(0.037,0.0075,0.72),(-0.037,0.0075,0.72))); z=z+0.0052*rib*keel*np.where(y<0,sstep(0.36,0.62,el),1.0); return np.stack([x,y,z],-1)
def brim(ph):
    """How far the rim goes out: a peak in front, elsewhere a gutter for the rain."""
    a=np.abs((ph+np.pi)%(2*np.pi)-np.pi); return 0.0095+0.0300*np.exp(-(a/0.86)**4.0)+0.0035*np.exp(-((a-np.pi)/0.7)**2)
NP,NE=145,38; ph=np.linspace(-np.pi,np.pi,NP); el=np.linspace(0,1,NE)**0.92; PH,EL=np.meshgrid(ph,el,indexing="xy"); S=shell(PH,EL); br=brim(ph); out=S[0]-np.array([0,0,0]); d=out[:,:2]/np.linalg.norm(out[:,:2],axis=1,keepdims=True); pk=np.exp(-(np.abs(ph)/0.86)**4.0); drop=0.0028+0.0085*pk
def lip(o,z): q=out.copy(); q[:,:2]+=d*(o)[:,None]; q[:,2]=z; return q
turn=0.0040*(1-pk); rows=[lip(br*0.985,-drop-0.0034+turn*0.4),lip(br*1.0+0.0004,-drop-0.0020+turn),lip(br*0.985,-drop-0.0002+turn),lip(br*0.94,-drop+0.0001+turn*0.7),lip(br*0.62,-drop*0.66-0.0004*(1-pk)),lip(br*0.26,-drop*0.26+0.0002),lip(br*0.04+0.0006,0.0010+0*br)]
R=np.concatenate([np.array(rows),S[1:]]); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(R[:,NP//2],axis=0),axis=1))])*1000; Ls=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(R[:,NP//4],axis=0),axis=1))])*1000
# the outside is painted on one round chart, seen from above, so that nothing is cut where the name stands
W=430.0; rad=np.concatenate([np.array([188,186,184,181,171,160,152.0]),np.interp(el[1:],[0,1],[150.0,0.0])]); U,Vv=W/2+np.sin(ph)[None]*rad[:,None],W/2+np.cos(ph)[None]*rad[:,None]; EV=np.concatenate([np.linspace(-0.20,0.0,7),el[1:]])
LOGO=np.asarray(carrick.sign(118,52,14,13.4),np.float32)/255; LOGO=np.dstack([LOGO[...,:3]*LOGO[...,3:],LOGO[...,3]])
def white(a,c):
    x,y=a-W/2,c-W/2; r=np.hypot(x,y); ph_=np.arctan2(x,y); e=np.interp(r,rad[::-1],EV[::-1]); f,m,p=specks(a,c,3.0); P=shell(ph_,np.clip(e,0,1))*1000; col=np.float32([0.690,0.692,0.685])*(1+0.006*m+0.006*f)[...,None]; H=0.004*p+0.012*f+0.05*m; ro=0.375+0.012*m+0.012*f; ao=np.ones(a.shape)
    ao=ao*(1-0.30*np.exp(-((e+0.004)/0.030)**2)); slots=np.full(a.shape,99.0)
    for sg in(1,-1):
        for k in(-1,0,1): v=(P[...,1]-14-26*k); u=(P[...,2]-(HH*1000*0.66-abs(k)*3)); slots=np.minimum(slots,np.where(P[...,0]*sg>30,np.hypot(np.maximum(np.abs(u)-7.5,0),v)-2.1,99.0))      # three vents on each side
    k=sstep(0.5,-0.5,slots); col=col*(1-0.90*k)[...,None]; H=H-0.9*k+0.35*np.exp(-((slots-1.4)/0.9)**2); ro=ro*(1-k)+0.8*k; ao=ao*(1-0.7*k)
    s=14.0; X=P[...,0]*1.0; Zz=(e-0.300)*np.pi/2*HH*1000*0.96; px=((X+59)*s).astype(np.float32); py=((26-Zz)*s).astype(np.float32); q=cv2.remap(LOGO,px,py,cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=0); on=((np.abs(ph_)<1.1)&(np.abs(X)<58)&(np.abs(Zz)<25)).astype(np.float32); al=q[...,3]*on; col=col*(1-al[...,None])+lin(q[...,:3]/np.maximum(q[...,3:4],1e-3))*al[...,None]; ro=ro*(1-al)+0.42*al; H=H+0.05*al
    return col,H,ro,ao
CH=at.chart(W,W,3.30,white); CH.w=W; mid=np.array([0,0,0.03]); out_=at.grid(place(R),U,Vv,CH,None,place(np.array([0,0,0.02])))
def inner(a,c): f,m,p=specks(a,c,9.0); return np.float32([0.560,0.560,0.552])*(1+0.02*m)[...,None],0.01*p,np.full(a.shape,0.55)+0.02*f,1-0.55*sstep(4,60,c)
IN=at.chart(200,90,1.6,inner); I0=S*np.array([1,1,1]); I_=np.concatenate([np.array(rows)[:1]+np.array([0,0,-0.0001]),lip(br*0.62,-drop*0.66-0.0034)[None],lip(br*0.10-0.0022,-0.0022+0*br)[None],(S*np.array([0.974,0.977,0.977]))[3::4]]); at.grid(place(I_),(ph/np.pi*98+100)[None],np.linspace(1,88,len(I_))[:,None],IN,None,None); p=at.parts[-1]; n=cross(p["V"],p["T"]); p["T"]=p["T"][:,::-1] if (n*(p["V"][p["T"]].mean(1)-place(mid))).sum()>0 else p["T"]
# the band round the head: foam at the brow, a wheel at the nape; it follows the skull itself, over the hair
def ring(z0,extra):
    q=F[np.abs(F[:,2]-z0)<0.007]; q=q[np.abs(q[:,0])<0.095]; an=np.arctan2(q[:,0],-(q[:,1]-C[1])); r=np.hypot(q[:,0],q[:,1]-C[1]); v=np.array([np.percentile(r[np.abs((an-x+np.pi)%(2*np.pi)-np.pi)<0.16],85) if (np.abs((an-x+np.pi)%(2*np.pi)-np.pi)<0.16).any() else np.nan for x in ph]); v=np.where(np.isnan(v),np.nanmean(v),v); v=np.minimum(v,0.112); k=np.exp(-(np.arange(-7,8)/3.0)**2); k/=k.sum(); v=np.convolve(np.concatenate([v[-8:-1],v,v[1:8]]),k,"valid"); return v+extra
zf=lambda a: RIMF+0.014-0.030*(1-np.cos(a))/2-0.030*np.exp(-((np.abs(a)-np.pi)/0.75)**2)                                                                   # the band's lower edge: on the brow in front, over the ears, down at the nape
rr=ring(RIMF+0.010,HAIR*0.9+0.0005); hgt=0.026-0.004*np.exp(-((np.abs(ph)-np.pi)/0.6)**2); dr=np.column_stack([np.sin(ph),-np.cos(ph)]); B=[]
for o,h in((0.0014,1.0),(0.0,0.96),(0.0,0.5),(0.0,0.05),(0.0012,0.0),(0.0036,0.05),(0.0040,0.5),(0.0036,0.97),(0.0014,1.0)): z=zf(ph)+hgt*h; q=np.column_stack([dr*(rr+o)[:,None],z]); q[:,1]+=C[1]; B.append(q)
def band(a,c):
    f,m,p=specks(a,c,15.0); x=np.abs(a-215); foam=sstep(74,70,x)*(c<33); col=np.float32([0.0250,0.0255,0.0270])*(1+0.08*m+0.05*p)[...,None]; hole=sstep(0.8,0.4,np.hypot((a%6)-3,(c%6)-3)-0.2); col=col*(1-foam[...,None])+np.float32([0.050,0.052,0.056])*(1-0.45*hole+0.05*p)[...,None]*foam[...,None]; slot=np.where((c>34)&(x>150),np.abs(((a+c*0.0)%5)-2.5)-1.5,99.0); s_=sstep(0.3,-0.3,slot)*(np.abs(c-49)<5); H=0.03*p-0.25*hole*foam-0.4*s_; return col*(1-0.5*s_)[...,None],H,np.full(a.shape,0.62)+0.18*foam+0.03*f,1-0.30*sstep(20,4,c)-0.25*hole*foam
BD=at.chart(430,68,2.0,band); at.grid(np.array(B),(ph/np.pi*213+215)[None],np.array([1.0,3.0,17.0,31.0,33.0,35.0,49.0,64.0,66.5])[:,None],BD,None,None); p=at.parts[-1]; n=cross(p["V"],p["T"]); mm=np.column_stack([np.zeros((len(p["V"]),1)),np.full((len(p["V"]),1),C[1]),p["V"][:,2:]]); lay_=p["T"].min(1)//NP; g=(n*(p["V"][p["T"]].mean(1)-mm[p["T"][:,0]]))[(lay_>=5)&(lay_<7)].sum(); p["T"]=p["T"][:,::-1] if g<0 else p["T"]
wz=zf(np.pi)+hgt[0]*0.5; wy=C[1]+rr[0]+0.0036; g=np.linspace(0,2*np.pi,49); prof=[(0.2,11.0),(5.0,11.0),(6.0,10.2),(12.4,10.2),(13.2,9.2),(13.4,3.0),(14.8,2.4),(15.4,0.6),(15.0,-2.0)]
def wheel(a,c): x,y=a-17,c-17; r=np.hypot(x,y); t=np.arctan2(x,y); f,m,p=specks(a,c,19.0); k=0.5+0.5*np.sign(np.sin(t*24)); col=np.float32([0.0230,0.0235,0.0250])*(1+0.07*m)[...,None]; return col*(1-0.25*k*(r>12))[...,None],0.35*k*(r>11.5)+0.02*p,np.full(a.shape,0.55),1-0.4*np.exp(-((r-6)/0.9)**2)
WH=at.chart(34,34,6.0,wheel); Rw=np.array([np.column_stack([np.sin(g)*r/1000,np.full(49,wy+h/1000),wz+np.cos(g)*r/1000]) for r,h in prof]); rw=np.array([r for r,_ in prof]); at.grid(Rw,17+np.sin(g)[None]*rw[:,None]*1.04,17+np.cos(g)[None]*rw[:,None]*1.04,WH,None,np.array([0,wy-0.03,wz]))
used=at.bake("Carrick_Hat"); P=at.out(); Vh=np.vstack([p["V"] for p in P]); clear=cKDTree(P[0]["V"]).query(F[F[:,2]>RIMF+0.01])[0].min(); print("hat: tris",sum(len(p["T"]) for p in P),"atlas to",used,"box",Vh.min(0).round(3),Vh.max(0).round(3),"nearest the skin %.1f mm"%(clear*1000)); pickle.dump(P,open("/home/claude/work/cast/carrick_hat.pkl","wb"),protocol=4)
def export(name,P,mat,path):
    import bmesh
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    n=np.cumsum([0]+[len(p["V"]) for p in P]); V=np.vstack([p["V"] for p in P]); T=np.vstack([p["T"]+k for p,k in zip(P,n)]); U=np.concatenate([p["UV"] for p in P]); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],T.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth",np.ones(len(T),bool)); me.materials.append(bpy.data.materials.new(mat))
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-7); bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active=ob; bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,use_mesh_modifiers=True)
export("SM_Carrick_Hat",P,"M_Carrick_Hat","out/SM_Carrick_Hat.fbx")
