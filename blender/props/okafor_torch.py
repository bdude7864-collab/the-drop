"""python3 okafor_torch.py : Mr Okafor's torch: black ribbed rubber of the eighties, two fat cells, the bloom and the scratches of thirty years behind a counter, a strip of
cloth tape round its tail that says where it belongs. Its beam goes along +X, the switch is up (+Z), the origin is where his fist holds it. Writes out/okafor_torch.pkl (with the place in
his hand at rest) and SM_Okafor_Torch.fbx, tex/T_Okafor_Torch_{BC,N,ORM}.png. Millimetres."""
import sys, os, pickle, numpy as np, bpy
sys.path[:0]=["/home/claude/work/cloth","/home/claude/work/hands","/home/claude/work/cast"]; os.chdir("/home/claude/work/cloth")
from charts import *
from PIL import Image, ImageDraw, ImageFont
at=Atlas(2048,(0.017,0.017,0.018)); RUB=np.float32([0.0165,0.0163,0.0168]); rng=np.random.default_rng(12)
def scratches(a,c,w,h,n,seed,wide=0.10):
    r=np.random.default_rng(seed); o=np.zeros(a.shape,np.float32)
    for _ in range(n):
        x,y=r.uniform(0,w),r.uniform(0,h); t=r.normal(0,0.55)+(np.pi/2 if r.random()<0.35 else 0); l=r.uniform(3,26); k=(a-x)*np.cos(t)+(c-y)*np.sin(t); d=np.abs(-(a-x)*np.sin(t)+(c-y)*np.cos(t)+0.012*k*k*r.normal()); o=np.maximum(o,sstep(wide*1.6,wide*0.4,d)*sstep(l/2,l/2-3,np.abs(k))*r.uniform(0.35,1.0))
    return o
def rubber(a,c,w,h,seed,high=0.0):
    """Old black rubber: dull, with a grey bloom, polished where hands go, dust in what lies deep."""
    f,m,p=specks(a,c,seed); s=scratches(a,c,w,h,46,int(seed)); bloom=np.clip(0.22+0.16*m+0.10*f-0.45*high,0,0.6)[...,None]; col=RUB*(1+0.10*p+0.10*f)[...,None]*(1-bloom)+np.float32([0.058,0.057,0.055])*bloom; col=col*(1-0.65*s[...,None])+np.float32([0.105,0.102,0.098])*0.65*s[...,None]; return col,0.035*p+0.03*f-0.10*s,np.clip(0.74+0.05*m-0.20*high+0.10*bloom[...,0]+0.08*s,0.42,0.95),np.ones(a.shape)
RINGS=[-74+5.6*i for i in range(17)]; prof=[(-88.0,20.2)]
for x in RINGS: prof+=[(x-0.2,20.0),(x+0.6,21.2),(x+3.0,21.2),(x+3.8,20.0)]
prof+=[(24,20.2),(50,20.4)]; prof=[q for q in prof if q[0]<=50]
def body(a,c):
    x=c-88; k=np.zeros(a.shape)
    for r in RINGS: k=np.maximum(k,sstep(2.6,1.2,np.abs(x-r-1.8)))
    col,H,ro,ao=rubber(a,c,130,142,3.0,0.55*k); g=(1-k)*(x>-76)*(x<20); f,m,p=specks(a,c,8.0); d=np.clip(g*(0.40+0.25*f),0,0.7)[...,None]; col=col*(1-d)+np.float32([0.110,0.094,0.074])*d; knurl=0.12*np.sin(a*2*np.pi/1.6)*k; return col,H+knurl,ro+0.10*d[...,0],ao*(1-0.35*g)
BO=at.chart(2*np.pi*21.2,150,5.4,body); lathe(at,prof,BO,36,arc=21.2)
lobes=lambda x,t: 1+0.050*np.clip(np.interp(x,[70,78,100,106],[0,1,1,0]),0,1)*(np.abs(np.cos(t*5))**0.6-0.55)
HP=[(50,20.4),(56,21.2),(64,25.0),(71,30.2),(77,33.0),(84,33.6),(92,33.6),(100,33.4),(106,32.6),(108.6,31.2),(109.2,29.4),(108.6,28.2),(105.6,27.4)]
def head(a,c):
    t=a/33.6; k=np.abs(np.cos(t*5))**0.6*sstep(30,38,c)*sstep(66,60,c); rim=sstep(62,66,c); col,H,ro,ao=rubber(a,c,212,86,21.0,np.clip(0.5*k+0.7*rim,0,1)); f,m,p=specks(a,c,27.0); chip=sstep(1.15,1.5,f+0.5*p)*rim; col=col*(1-chip[...,None]*0.6)+np.float32([0.120,0.116,0.110])*chip[...,None]*0.6; d=(np.clip((1-k)*sstep(30,38,c)*(1-rim)*(0.28+0.2*f),0,0.5))[...,None]; col=col*(1-d)+np.float32([0.105,0.090,0.072])*d
    im=Image.new("L",(1000,120),0); dr=ImageDraw.Draw(im); dr.text((10,8),"WEATHERPROOF   2 x R20",font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",74),fill=255); q=np.asarray(im,np.float32)/255; import cv2; px,py=((a-68)*13.0).astype(np.float32),((c-14.5)*13.0).astype(np.float32); s=cv2.remap(q,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); return col*(1+0.5*s[...,None]),H+0.45*s,ro-0.10*s,ao*(1-0.5*sstep(74,80,c))
HE=at.chart(2*np.pi*33.6,88,5.4,head); lathe(at,HP,HE,60,arc=33.6,shape=lobes)
TP=[(-88,20.2),(-88.6,21.4),(-94,21.6),(-100,20.8),(-104.5,17.6),(-106.5,12.0),(-107.2,5.0),(-107.3,0.2)]
def tail(a,c):
    col,H,ro,ao=rubber(a,c,136,40,41.0,0.35*sstep(14,20,c)); return col,H,ro,ao
TA=at.chart(2*np.pi*21.6,44,5.4,tail); lathe(at,TP,TA,36,arc=21.6)
def tape(a,c):
    """Cloth tape, gone grey, with a word in biro."""
    import cv2
    f,m,p=specks(a,c,61.0); wv=np.sin(a*2*np.pi/0.7)*np.sin(c*2*np.pi/0.7); col=np.float32([0.430,0.385,0.290])*(0.92+0.05*wv+0.05*m+0.03*p)[...,None]; im=Image.new("L",(900,220),0); dr=ImageDraw.Draw(im); fo=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",150); x=20
    for i,ch_ in enumerate("CELLAR"): dr.text((x,20+7*np.sin(i*2.3)),ch_,font=fo,fill=255); x+=int(dr.textlength(ch_,font=fo))+13
    q=cv2.GaussianBlur(np.asarray(im,np.float32)/255,(0,0),2.0); s=cv2.remap(q,((a-44+0.10*(c-7))*18.0).astype(np.float32),((c-1.5)*20.0).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); s=s*(0.75+0.25*np.clip(f+1,0,1)); col=col*(1-0.82*s[...,None])+np.float32([0.020,0.030,0.140])*0.82*s[...,None]; e=np.minimum(c,14-c); g=np.clip(0.75*np.exp(-(np.clip(e,0,None)/1.6)**2)+0.24+0.18*m,0,0.85)[...,None]*0.62; col=col*(1-g)+np.float32([0.075,0.064,0.050])*g; end=np.exp(-((a-131-0.6*f)/0.5)**2); return col*(1-0.5*end[...,None]),0.06*wv+0.25*sstep(131,130,a),np.full(a.shape,0.90),np.ones(a.shape)*(1-0.3*end)
TS=at.chart(2*np.pi*22.0,14.5,6.4,tape); lathe(at,[(-87.6,21.6),(-87.4,22.2),(-80.6,22.15),(-73.8,22.1),(-73.4,21.0)],TS,36,arc=22.0)
# the switch: a boss of rubber with a slider that was red once
def boss(a,c): return rubber(a,c,46,46,71.0,0.3)
SW=at.chart(46,46,5.4,boss)
def button(a,c): f,m,p=specks(a,c,83.0); rid=np.sin(c*2*np.pi/1.7)*(np.abs(c-9)<5.5); w=np.clip(0.35+0.3*rid+0.2*f,0,0.8)[...,None]; return np.float32([0.165,0.018,0.014])*(1-w)+np.float32([0.225,0.070,0.052])*w,0.22*rid,np.full(a.shape,0.62)-0.10*rid,0.8+0.2*np.clip(rid,0,1)
BU=at.chart(20,18,8.0,button)
def pad(cx,cy,z0,lx,ly,h,ch,sc,r=0.35,rows=((1.0,-3.5),(1.0,0.55),(0.93,0.85),(0.80,1.0),(0.45,1.06),(0.0,1.07))):
    g=np.linspace(0,2*np.pi,33); e=lambda v: np.sign(v)*np.abs(v)**r; R=[]
    for k,z in rows: x=cx+lx/2*k*e(np.cos(g)); y=cy+ly/2*k*e(np.sin(g)); base=np.sqrt(np.clip(20.4**2-y**2,0,None)) if z0 is None else np.full(len(g),z0); R.append(np.column_stack([x,y,base+(h*z if z>0 else z)]))
    R=np.array(R); at.grid(R/1000,(R[...,0]-cx)*sc+ch.w/2,(R[...,1]-cy)*sc+ch.h/2,ch,outside=np.array([cx,cy,R[...,2].mean()-6])/1000)
pad(36.0,0,None,31,15,4.6,SW,1.15); pad(39.5,0,24.6,11,8.4,2.6,BU,1.2,0.5,((1.0,-1.0),(1.0,0.6),(0.88,0.95),(0.5,1.02),(0.0,1.03)))
# the ring at its tail
g=np.linspace(0,2*np.pi,29); th=np.linspace(0,2*np.pi,11); c0=np.array([-108.5,0,-9.5]); R=np.array([[c0+(11.0+1.7*np.cos(u))*np.array([np.sin(v)*0.45,np.cos(v)*0.90,np.sin(v)*0.90-0.0])+1.7*np.sin(u)*np.array([0.89,0,-0.45]) for v in g] for u in th]); RI=at.chart(72,12,5.4,lambda a,c: tuple([np.float32([0.115,0.112,0.105])*(1+0.2*specks(a,c,91.0)[0])[...,None],0.02*specks(a,c,92.0)[2],np.full(a.shape,0.55),np.ones(a.shape)])); cen=np.array([[c0+11.0*np.array([np.sin(v)*0.45,np.cos(v)*0.90,np.sin(v)*0.90]) for v in g] for u in th])/1000; at.grid(R/1000,(g/(2*np.pi)*69)[None],(th/(2*np.pi)*10.7)[:,None],RI,outside=cen)
N1=len(at.parts); used=at.bake("Okafor_Torch"); P=[dict(p,mat=0) for p in at.out()]
# the lens: a disc of its own material, u,v round the middle
g=np.linspace(0,2*np.pi,41); rr=np.array([27.6,24,18,12,6,0.01]); R=np.array([[(105.8+1.8*(1-(r/27.6)**2),r*np.sin(t),r*np.cos(t)) for t in g] for r in rr])/1000; m,n=R.shape[:2]; i,j=np.meshgrid(np.arange(m-1),np.arange(n-1),indexing="ij"); q=(i*n+j).ravel(); T=np.concatenate([np.stack([q,q+1,q+n+1],1),np.stack([q,q+n+1,q+n],1)]); V=R.reshape(-1,3); k=np.linalg.norm(cross(V,T),axis=1)>1e-12; T=T[k]; T=T[:,::-1] if cross(V,T)[:,0].sum()<0 else T; uv=0.5+0.5*V[:,1:]/0.0276; P.append(dict(V=V,T=T,UV=uv[T],W=None,mat=1))
# where it is in his hand at rest: across the palm from the ball of the little finger to the root of the index finger
sys.argv=["idle.py","/home/claude/work/cast/MH_Okafor_Body.fbx","okafor","/tmp/none.fbx"]; import idle
W0,F0,P0,T0=[np.array(v) for v in idle.HANDR]; a=np.radians(20); ax=T0*np.cos(a)+F0*np.sin(a); up=-(F0-(F0@ax)*ax); up=up/np.linalg.norm(up); up=np.cos(np.radians(28))*up-np.sin(np.radians(28))*P0; up=up-(up@ax)*ax; up/=np.linalg.norm(up); M=np.eye(4); M[:3,0]=ax; M[:3,2]=up; M[:3,1]=np.cross(up,ax); M[:3,3]=W0+F0*0.080+P0*0.037+ax*0.004
pickle.dump(dict(parts=[p for p in P if p["mat"]==0],lens=P[-1],hold=M.tolist(),name="Okafor_Torch"),open("out/okafor_torch.pkl","wb"),protocol=4)
def export(name,P,mats,path):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    n=np.cumsum([0]+[len(p["V"]) for p in P]); V=np.vstack([p["V"] for p in P]); T=np.vstack([p["T"]+k for p,k in zip(P,n)]); U=np.concatenate([p["UV"] for p in P]); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],T.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("material_index",np.concatenate([np.full(len(p["T"]),p["mat"]) for p in P]).astype(np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(T),bool)); [me.materials.append(bpy.data.materials.new(m)) for m in mats]
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active=ob; bpy.ops.object.shade_smooth_by_angle(angle=np.radians(50)) if hasattr(bpy.ops.object,"shade_smooth_by_angle") else None
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,use_mesh_modifiers=True); print(name,"tris",len(T),"atlas used to",used,"box",V.min(0).round(4),V.max(0).round(4))
export("SM_Okafor_Torch",P,["M_Okafor_Torch","M_Okafor_TorchLens"],"out/SM_Okafor_Torch.fbx"); print("hold",np.round(M,4).tolist())
