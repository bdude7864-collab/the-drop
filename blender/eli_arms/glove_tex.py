"""Game mesh and textures of a glove. Both gloves share one 4096 square atlas: left (whole) in the upper half, right (cut) in the lower half."""
import gc, os, sys, time, pickle, json, numpy as np, cv2, bpy
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import meshkit as mk
from uvraster2 import raster
PH="/mnt/user-data/uploads/THE_DROP/review/q/"
def sstep(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lin(c): c=np.asarray(c,np.float32); return np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
def srgb(c): c=np.clip(c,0,1); return np.where(c<=0.0031308,c*12.92,1.055*c**(1/2.4)-0.055)
def hexl(h): return lin([int(h[i:i+2],16)/255 for i in (0,2,4)])

def decimate(V,T,C,ratio):
    mk.clear(); me=bpy.data.meshes.new("d"); me.vertices.add(len(V)); me.vertices.foreach_set("co",(V*100).ravel().astype(np.float32))
    n=len(T); me.loops.add(3*n); me.loops.foreach_set("vertex_index",T.ravel().astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start",np.arange(0,3*n,3,dtype=np.int32)); me.update(calc_edges=True)
    l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",C.reshape(-1,2).astype(np.float32).ravel()); ob=bpy.data.objects.new("d",me); bpy.context.scene.collection.objects.link(ob)
    m=ob.modifiers.new("d","DECIMATE"); m.ratio=ratio; m.use_collapse_triangulate=True; e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); q=e.to_mesh()
    v=np.zeros(len(q.vertices)*3,np.float32); q.vertices.foreach_get("co",v); t=np.zeros(len(q.loops),np.int32); q.loops.foreach_get("vertex_index",t); u=np.zeros(len(q.loops)*2,np.float32); q.uv_layers[0].data.foreach_get("uv",u)
    assert len(t)==3*len(q.polygons); e.to_mesh_clear(); return v.reshape(-1,3).astype(float)/100,t.reshape(-1,3),u.reshape(-1,3,2).astype(float)

def chart_ids(C,tag):
    """Connected UV islands over all parts; tag keeps the parts apart."""
    k=np.round(C.reshape(-1,2)*2e5).astype(np.int64); key=(k[:,0]*40000003+k[:,1])*16+np.repeat(tag,3); u,i=np.unique(key,return_inverse=True); i=i.reshape(-1,3)
    g=coo_matrix((np.ones(2*len(i)),(np.concatenate([i[:,0],i[:,1]]),np.concatenate([i[:,1],i[:,2]]))),shape=(len(u),len(u))); return connected_components(g,directed=False)[1][i[:,0]]

def pack(parts,W,H,gap):
    """Every island upright, the same pixels per mm everywhere (the hidden insides of the rims come along), on shelves."""
    tag=np.concatenate([np.full(len(p["T3"]),i) for i,p in enumerate(parts)]); C=np.concatenate([p["C"] for p in parts]); P=np.concatenate([p["V"][p["T3"]] for p in parts]); ch=chart_ids(C,tag); isl=[]
    for c in range(ch.max()+1):
        m=ch==c; q=C[m]; a3=np.linalg.norm(np.cross(P[m][:,1]-P[m][:,0],P[m][:,2]-P[m][:,0]),axis=1).sum(); e=q[:,1]-q[:,0]; g=q[:,2]-q[:,0]; a2=abs(e[:,0]*g[:,1]-e[:,1]*g[:,0]).sum()
        if a2<=0: continue
        k=np.sqrt(a3/a2)*1000 if not parts[tag[np.flatnonzero(m)[0]]].get("mm") else 1000.0; pts=(q.reshape(-1,2)*k); hull=cv2.convexHull(pts.astype(np.float32))[:,0]
        (cx,cy),(w,h),ang=cv2.minAreaRect(hull); t=np.radians(-ang if w>=h else 90-ang); R=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]); Q=pts@R.T; lo=Q.min(0); isl.append((m,k,R,lo,Q.max(0)-lo))
    order=sorted(range(len(isl)),key=lambda i:-isl[i][4][1]); d=W/250.0
    while True:
        x=y=gap; shelf=0; pos={}; ok=True
        for i in order:
            w,h=isl[i][4]*d
            if x+w+gap>W: x=gap; y+=shelf+gap; shelf=0
            if x+w+gap>W or y+h+gap>H: ok=False; break
            pos[i]=(x,y); x+=w+gap; shelf=max(shelf,h)
        if ok: break
        d*=0.99
    f=[]
    for i,(m,k,R,lo,_) in enumerate(isl): f.append((k,R,lo,pos[i]))
    new=np.zeros_like(C)
    for (m,k,R,lo,_),i in zip(isl,range(len(isl))): new[m]=(((C[m].reshape(-1,2)*k)@R.T-lo)*d+np.array(pos[i])).reshape(-1,3,2)
    o=0
    for p in parts: n=len(p["T3"]); p["px"]=new[o:o+n]; o+=n                                                                                 # pixels, y upwards
    return d,ch

def tangents(V,T,C):
    """The engine's own tangent basis (MikkTSpace on smooth normals): per corner tangent, sign, normal."""
    mk.clear(); me=bpy.data.meshes.new("t"); me.from_pydata([tuple(v) for v in V*100],[],[tuple(int(i) for i in t) for t in T]); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",C.reshape(-1,2).astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth",np.ones(len(T),bool)); me.update(); me.calc_tangents(uvmap="UVMap"); n=len(me.loops); a=np.zeros(n*3,np.float32); b=np.zeros(n*3,np.float32); s=np.zeros(n,np.float32)
    me.loops.foreach_get("tangent",a); me.loops.foreach_get("normal",b); me.loops.foreach_get("bitangent_sign",s); return a.reshape(-1,3,3),b.reshape(-1,3,3),s.reshape(-1,3)

def noise2(H,W,cell,rng,oct=1):
    o=np.zeros((H,W),np.float32); a=1.0
    for _ in range(oct):
        g=rng.normal(size=(max(2,int(H/cell)+3),max(2,int(W/cell)+3))).astype(np.float32); o+=a*cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC); a*=0.55; cell=max(cell/2.1,1.01)
    return o/o.std()

class Photo:
    """A photographed fabric laid over the atlas at its real size, mirrored at its borders."""
    def __init__(s,name,size,box=None):
        rd=lambda m: cv2.cvtColor(cv2.imread(PH+"%s_%s_4k.jpg"%(name,m)),cv2.COLOR_BGR2RGB); s.i=[rd("diff"),rd("nor_dx"),rd("arm")]; s.k=s.i[0].shape[1]/(size*1000)
        if box: x0,x1,y0,y1=box; s.i=[a[y0:y1,x0:x1] for a in s.i]
        s.mean=lin(s.i[0][::8,::8].reshape(-1,3)/255.0).mean(0)
    def at(s,mx,my):
        """mx,my in mm. Returns colour relative to the mean, normal xy, ao, roughness."""
        h,w=s.i[0].shape[:2]; px,py=mx*s.k,my*s.k; ix=np.floor(px/w).astype(int); fx=np.where(ix%2==0,1,-1).astype(np.float32); x=px-ix*w; x=np.where(fx>0,x,w-x); iy=np.floor(py/h).astype(int); fy=np.where(iy%2==0,1,-1).astype(np.float32); y=py-iy*h; y=np.where(fy>0,y,h-y)
        r=[cv2.remap(a,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)/255 for a in s.i]
        n=r[1][...,:2]*2-1; n[...,0]*=fx; n[...,1]*=fy; return lin(r[0])/s.mean,n,r[2][...,0],r[2][...,1]

def thread(d,s,pitch=3.0,length=2.25,w=0.33):
    """A row of stitches: thread mask, height (mm), needle holes."""
    u=((s/pitch)%1-0.5)*pitch; q=np.hypot(np.maximum(np.abs(u)-(length/2-w),0),d); t=sstep(w+0.09,w-0.09,q); hh=0.30*np.sqrt(np.clip(1-(q/w)**2,0,1)); e=np.abs(u)-pitch/2; hole=sstep(0.42,0.12,np.hypot(e,d))*0.6
    groove=np.exp(-(d/0.85)**2); return t,hh*t-0.16*groove*(1-t)-0.25*hole*(1-t),hole*(1-t),groove

def poly(px,py,q):
    """Signed distance (inside negative) and length along a polygon."""
    q=np.array(q,float); d=np.full(px.shape,1e9,np.float32); s=np.zeros(px.shape,np.float32); ins=np.zeros(px.shape,bool); L=0
    for a,b in zip(q,np.roll(q,-1,0)):
        a=[float(v) for v in a]; b=[float(v) for v in b]; e=(b[0]-a[0],b[1]-a[1]); l=float(np.hypot(*e)); wx,wy=px-a[0],py-a[1]; t=np.clip((wx*e[0]+wy*e[1])/(l*l),0,1); dd=np.hypot(wx-t*e[0],wy-t*e[1]); m=dd<d; d=np.where(m,dd,d); s=np.where(m,L+t*l,s); L+=l
        ins^=((a[1]>py)!=(b[1]>py))&(px<(b[0]-a[0])*(py-a[1])/(b[1]-a[1]+1e-12)+a[0])
    return np.where(ins,-d,d),s

LET={"V":[[(0,1),(.45,0),(.9,1.03)]],"A":[[(0,0),(.42,1.02),(.86,-.02)],[(.14,.36),(.74,.33)]],"R":[[(.03,0),(0,1),(.55,.98),(.72,.76),(.5,.52),(.02,.48)],[(.3,.5),(.8,-.03)]],"G":[[(.8,.84),(.45,1.02),(.05,.7),(.03,.3),(.4,-.02),(.8,.18),(.8,.48),(.5,.47)]],"E":[[(.7,1),(0,.98),(.02,0),(.72,.02)],[(.03,.52),(.56,.5)]],".":[[(.1,.02),(.14,.0)]]}
def written(text,h=6.0,px=16,seed=3):
    """Marker pen writing, mm per letter height h; returns an image with px pixels per mm."""
    r=np.random.default_rng(seed); x=2.0; st=[]
    for c in text:
        if c==" ": x+=0.5*h; continue
        k=h*r.uniform(0.92,1.08); y0=r.normal(0,0.25); sl=0.12
        for l in LET[c]: st.append([(x+(a+sl*b)*k*0.82,y0+b*k) for a,b in l])
        x+=(0.35 if c=="." else 0.98)*h*0.92
    im=np.zeros((int((h+5)*px),int((x+2)*px)),np.uint8)
    for l in st:
        q=np.array([(a*px,im.shape[0]-(b+2.5)*px) for a,b in l],np.float32); cv2.polylines(im,[(q*16).astype(np.int32)],False,255,int(1.05*px),cv2.LINE_AA,4)
    return cv2.GaussianBlur(im,(0,0),px*0.09).astype(np.float32)/255

def paint(F,mask,d,rng,var,PATCH,POINTS,J,band=256):
    """In bands of rows, because a whole atlas of fields does not fit into the memory; the noise is made once for all of it."""
    Hh,Ww=mask.shape; G=[noise2(Hh,Ww,26*d,rng,2),noise2(Hh,Ww,7*d,rng,3),noise2(Hh,Ww,1.6*d,rng,3),noise2(Hh,Ww,0.45*d,rng,2)]
    S=np.zeros((Hh,Ww),np.uint8); n=int(260*(Ww*Hh)/(d*d)/90000)
    for _ in range(n):
        a=rng.uniform(0,np.pi); l=rng.gamma(2.0,3.0)*d; p=rng.uniform(0,1,2)*(Ww,Hh); b=rng.normal(0,0.25); q=np.array([p+np.array([np.cos(a+b*t),np.sin(a+b*t)])*l*t for t in np.linspace(0,1,7)]); cv2.polylines(S,[(q*16).astype(np.int32)],False,int(rng.uniform(70,230)),max(1,int(round(rng.uniform(0.12,0.4)*d))),cv2.LINE_AA,4)
    out=[]
    for y in range(0,Hh,band): z=slice(y,min(Hh,y+band)); out.append([a.astype(np.float32) for a in rows({k:v[z] for k,v in F.items()},mask[z],d,[g[z] for g in G],S[z],y,var,PATCH,POINTS,J)])
    return [np.concatenate(a) for a in zip(*out)]

def rows(F,mask,d,G,S,y0,var,PATCH,POINTS,J):
    """F: fields per pixel. Returns linear colour, roughness, ao, metal, micro height (mm), extra normal xy."""
    Hh,Ww=mask.shape; on=mask>0; yy,xx=np.meshgrid(np.arange(Hh,dtype=np.float32),np.arange(Ww,dtype=np.float32),indexing='ij'); yy+=y0; mmx,mmy=xx/np.float32(d),yy/np.float32(d)
    f=np.round(F["f"]); part=np.round(F["part"]); phi=np.degrees(np.arctan2(F["sn"],F["c"])); x0,x1,x2=F["x"][...,0],F["x"][...,1],F["x"][...,2]; nz=F["n"][...,2]; hand=f<0; ap=np.abs(phi)
    big,mid,fine,pin=G
    ph,pn,pao,pr=L1.at(mmx+(0 if var=="whole" else 37),mmy); ph2,pn2,_,pr2=L2.at(mmx*1.25,mmy*1.25)
    det=ph**0.85*(0.75+0.25*ph2)
    leather=part==0; val1=np.clip(F["cav"][...,1],0,None); val2=np.clip(F["cav"][...,2],0,None); val0=np.clip(F["cav"][...,0],0,None); rid1=np.clip(-F["cav"][...,1],0,None); rid2=np.clip(-F["cav"][...,2],0,None)
    sd,ss=poly(x0,x1,PATCH); palm=hand&(nz>0.25); patch=palm*sstep(0.25,-0.25,sd)
    tan=hexl("A67C50"); tan2=hexl("8A5F38")
    col=tan*det*(1+0.10*big[...,None]+0.05*mid[...,None]); col=col*(1+0.05*big[...,None]*np.float32([1,0.2,-1.2]))
    col=col*(1-patch[...,None])+patch[...,None]*tan2*det*(1+0.08*mid[...,None])
    rough=0.62+0.30*(pr-0.46)+0.04*mid; H=np.zeros((Hh,Ww),np.float32); ao=np.ones((Hh,Ww),np.float32)
    # where the rope runs and where hands hold things the leather is dark, dense and shiny
    fingers_in=(~hand)&(ap<78); rope=sstep(4.2,0.6,F["dr"])*leather; grip=np.clip(0.95*rope+0.40*patch*sstep(-0.9,0.9,mid+0.4)+0.45*fingers_in*sstep(-1.2,0.8,mid)*sstep(80,45,ap),0,1)
    lanes=0.5+0.5*np.sin(F["ra"]*2.1+1.5*np.sin(F["ra"]*0.7)+F["rl"]*0.05+0.4*mid); grip=np.clip(grip*(0.72+0.38*lanes*rope+0.10*fine),0,1)
    dark=np.float32([0.060,0.034,0.018])*det**0.7; g=(grip*0.80)[...,None]; col=col*(1-g)+dark*g; rough=rough*(1-0.75*grip)+0.75*grip*(0.36+0.05*fine)
    # sweat and rain: a tide line towards the wrist
    tide=x0+3.5*big+1.2*mid; wetd=hand*sstep(4,-6,tide)*0.28; line=hand*np.exp(-((tide-1)/1.1)**2)*0.22; col*=(1-wetd-line)[...,None]
    # dirt lies in the creases, along the seams and round the fingers' roots
    side=(~hand)*np.exp(-((F["r"]*np.radians(ap-90))/2.2)**2); crease=np.clip(0.85*sstep(0.015,0.16,val1+0.02*fine)+0.65*sstep(0.08,0.7,val2)+0.45*sstep(0.004,0.05,val0)+0.35*side,0,1)
    grime=np.float32([0.040,0.031,0.024]); k=(crease*0.66)[...,None]; col=col*(1-k)+grime*(0.7+0.5*det)*k; rough+=0.10*crease; ao*=1-0.55*np.clip(0.6*sstep(0.02,0.25,val1)+0.6*sstep(0.1,0.9,val2),0,1)
    spots=sstep(1.05,1.9,mid+0.45*fine)*leather*(1-grip); col*=(1-0.45*spots)[...,None]; rough-=0.10*spots
    work=(~hand)*(0.16+0.30*sstep(18,62,F["s"]))*sstep(-1.6,0.9,mid+0.3*big)+hand*0.16*sstep(-0.2,1.5,big+0.4*mid)+0.22*hand*sstep(62,86,x0)*sstep(-0.8,0.8,mid); k=(np.clip(work,0,0.6)*leather*(1-0.5*grip))[...,None]; col=col*(1-k)+np.float32([0.085,0.057,0.036])*(0.35+0.65*det)*k; rough-=0.05*work
    # what stands out is rubbed pale and rough; the knuckles most
    kn=np.zeros((Hh,Ww),np.float32)
    for q,nm in enumerate(("index","middle","ring","pinky","thumb")):
        for jj in (1,2): kn=np.maximum(kn,(f==q)*np.exp(-((F["s"]-float(J[nm][jj]))/7)**2)*sstep(105,150,ap))
    kn=np.maximum(kn,hand*(nz<0)*np.exp(-((x0-84)/10)**2)*0.8)
    rub=np.clip(sstep(0.02,0.20,rid1+0.03*fine+0.05*kn)*0.55+sstep(0.25,1.1,rid2)*0.35+kn*sstep(-0.3,1.0,fine+0.5*mid)*0.75,0,1)*(1-0.8*grip)*leather
    pale=np.float32([0.47,0.335,0.205])*(0.62+0.38*det**0.6); k=(rub*0.62)[...,None]; col=col*(1-k)+pale*k; rough+=0.16*rub
    # scratches and nicks
    sc=S.astype(np.float32)/255*leather*(0.35+0.65*sstep(-0.5,0.8,mid)); k=(sc*0.55*(1-0.5*grip))[...,None]; col=col*(1-k)+pale*1.05*k; H-=0.10*sc; rough+=0.08*sc
    # seams that show their thread
    thr=np.zeros((Hh,Ww),np.float32); hole=np.zeros((Hh,Ww),np.float32); gro=np.zeros((Hh,Ww),np.float32)
    def row(dd,s,m,**k):
        nonlocal H,thr,hole,gro
        t,hh,ho,gr=thread(dd,s+0.4*mid,**k); H+=hh*m; thr=np.maximum(thr,t*m); hole=np.maximum(hole,ho*m); gro=np.maximum(gro,gr*m)
    row(sd+2.4+0.06*mid,ss,palm.astype(np.float32)*(ss>-1)); 
    th=np.arctan2(x1,-x2); arc=th*31.0; e=x0+44.0; row(e-2.5,arc,hand*leather); row(e-9.0,arc,hand*leather)
    for a,b,ta,tb in [[float(v) for v in q] for q in POINTS]:
        u=np.clip((x0-a)/(b-a),0,1); dd=x1-(ta+(tb-ta)*u)+0.0; m=(hand&(nz<0.1)&(x0>a-0.5)&(x0<b+0.5)).astype(np.float32); row(np.abs(dd)-1.55,x0,m,pitch=2.6,length=1.9,w=0.26)
    row(F["s"]+17.4+2*np.cos(np.radians(phi)),F["r"]*np.radians(phi),((f==4)&(ap<140)).astype(np.float32),pitch=2.8)
    wear=sstep(0.8,1.6,fine*0.6+mid*0.7); wax=np.float32([0.40,0.345,0.255])*(1+0.12*pin[...,None]); wax=wax*(1-0.72*np.clip(crease*0.45+grip*0.85+0.28*sstep(-1,1,big),0,1))[...,None]; t=(thr*(1-0.5*wear))[...,None]
    col=col*(1-0.45*(gro*(1-thr))[...,None]); col=col*(1-t)+wax*t; col*=(1-0.8*hole)[...,None]; rough=rough*(1-thr)+0.78*thr; ao*=1-0.5*hole
    # the owner's name in marker pen on the cuff
    im=written("E.VARGA",h=5.6); u=(arc+19.0 if var=="whole" else -arc+19.0); v=(e-3.0 if var=="whole" else 12.6-e); pxm=16; sx=(u*pxm).astype(np.float32); sy=(im.shape[0]-v*pxm-1).astype(np.float32); ink=cv2.remap(im,sx,sy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)*(hand&leather&(e>2.9)&(e<13))
    if NAME: ink=ink*(0.80-0.45*sstep(0.1,1.3,mid+0.6*fine)); col=col*(1-ink[...,None])+np.float32([0.012,0.011,0.016])*ink[...,None]
    # raw edges
    raw=((part==1)|(part==2)); y=F["r"]; rc=np.float32([0.40,0.285,0.175])*(0.8+0.10*pin[...,None]+0.08*mid[...,None])*(0.6+0.4*ph2); dirt=sstep(0.6,-0.9,mid+0.6*fine)*0.55+0.35*sstep(1.2,0.2,y); rc=rc*(1-0.6*dirt[...,None]); col=np.where(raw[...,None],rc,col); rough=np.where(raw,0.92,rough); ao=np.where(raw,1-0.75*sstep(2.2,5.5,y),ao)
    H=np.where(raw,0.10*pin+0.06*fine,H)
    # black webbing: the photographed weave, faded, grey fluff at its borders, one box of stitches at the end
    st=part==3; wv,wn,wa,wr=L3.at(F["r"]*0.62,F["s"]*0.62); w=21.0; edge=np.minimum(F["r"]-1.2,w+3.0-F["r"]); fade=np.clip(0.35+0.25*mid+0.55*sstep(3.0,0.6,edge)+0.25*sstep(0.2,1.4,fine),0,1)
    bl=np.float32([0.017,0.0175,0.020])*(0.45+0.55*wv[...,:1]**2.2); bl=bl*(1-fade[...,None]*0.55)+np.float32([0.085,0.080,0.072])*(0.6+0.4*wv[...,:1])*fade[...,None]*0.55; dust=sstep(0.1,1.6,big+0.5*fine)*0.20; bl=bl*(1-dust[...,None])+np.float32([0.24,0.205,0.17])*dust[...,None]
    col=np.where(st[...,None],bl,col); rough=np.where(st,0.86,rough); hs=0.0
    tb=part==4; rb=np.float32([0.020,0.020,0.021])*(1+0.15*fine[...,None]); wb=sstep(0.2,1.5,mid+0.5*fine)[...,None]*0.5; rb=rb*(1-wb)+np.float32([0.10,0.095,0.088])*wb; col=np.where(tb[...,None],rb,col); rough=np.where(tb,0.55+0.1*fine,rough); H=np.where(st|tb,0.0,H)
    # brick and concrete dust over everything, less where it is held
    du=np.clip(0.13*sstep(-0.4,1.7,big+0.35*mid)+0.35*sstep(0.02,0.15,val1)*sstep(0.2,1.3,mid),0,1)*(1-0.85*grip)*leather; dc=np.float32([0.40,0.335,0.28]); col=col*(1-du[...,None])+dc*(0.8+0.2*pin[...,None])*du[...,None]; rough+=0.12*du
    nx=np.where(leather[...,None],0.75*pn+0.30*pn2,0.0)+np.where(st[...,None],1.1*wn[...,::-1],0.0)+np.where(raw[...,None],0.8*pn2,0.0); nx*=(1-0.45*grip)[...,None]
    return np.clip(col,0.004,0.9),np.clip(rough,0.22,0.97),np.clip(ao,0,1),H,nx

def bleed(im,on):
    d,lab=cv2.distanceTransformWithLabels((~on).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.nonzero(on); L=np.zeros(lab.max()+1,np.int64); L[lab[ys,xs]]=ys*im.shape[1]+xs; return im.reshape(-1,im.shape[-1])[L[lab]].reshape(im.shape)

if __name__=="__main__":
    t0=time.time(); W=int(sys.argv[1]) if len(sys.argv)>1 else 2048; HH=W//2; NAME=True; sys.argv=sys.argv[:1]
    import glove3 as g3
    L1=Photo("fabric_leather_02",0.5,(1760,4040,60,4036)); L2=Photo("leather_white",0.3); L3=Photo("bi_stretch",0.3)
    BC=[];NM=[];OR=[]; game={}
    only=os.environ.get("TD_GLOVE")
    for var,sd in (("whole",11),("cut",12)):
        if only and var!=only: continue
        D=pickle.load(open("gl_%s.pkl"%var,"rb")); parts=D["parts"]; d,ch=pack(parts,W,HH,max(4,W//340)); p0=parts[0]
        v,t,c=decimate(p0["V"],p0["T3"],p0["px"]/1000,34000/len(p0["T3"])); i=cKDTree(p0["V"]).query(v)[1]; gp=[dict(V=v,T=t,C=c*1000,W=p0["W"][i],part=0)]
        for p in parts[1:]:
            k=int(p["Q"][0,16]); v,t,c=(decimate(p["V"],p["T3"],p["px"]/1000,0.3) if k in (1,2) else (p["V"],p["T3"],p["px"]/1000)); i=cKDTree(p["V"]).query(v)[1]; gp.append(dict(V=v,T=t,C=c*1000,W=p["W"][i],part=k))
        att=[];uv=[]
        for p in parts:
            N=g3.vnormals(p["V"],p["T3"]); A=np.column_stack([N,p["Q"],p["cav"]]).astype(np.float32); a=A[p["T3"]]; q=a[:,:,3]; a[:,:,3]=np.median(q,axis=1)[:,None]; att.append(a); uv.append(p["px"])
        uv=np.concatenate(uv)/np.array([W,HH]); im,mask=raster(uv,np.concatenate(att),W,HH); del att
        F={k:im[...,(3+v if isinstance(v,int) else slice(3+v.start,3+v.stop))] for k,v in g3.COLS.items() if k not in ("edge","h")}; F["cav"]=im[...,20:23]
        rng=np.random.default_rng(sd); col,rough,ao,H,nx=paint(F,mask,d,rng,var,g3.g2.PATCH,g3.POINTS,D["j"]); geo=im[...,:3].copy(); del F,im; gc.collect()
        a=[];u=[]
        for g in gp: T,N,s=tangents(g["V"],g["T"],g["C"]/np.array([W,HH])); a.append(np.concatenate([T,N,s[...,None]],2)); u.append(g["C"])
        tb,_=raster(np.concatenate(u)/np.array([W,HH]),np.concatenate(a),W,HH); T=tb[...,:3]; N=tb[...,3:6]; N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-6); T=T-N*(T*N).sum(2,keepdims=True); T/=np.maximum(np.linalg.norm(T,axis=2,keepdims=True),1e-6); B=np.cross(N,T)*np.sign(tb[...,6:7])   # bitangent: v upwards
        n=geo; n=n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-6); ts=np.stack([(n*T).sum(2),-(n*B).sum(2),np.maximum((n*N).sum(2),0.2)],2)                      # green downwards, as Unreal wants it
        Hs=cv2.GaussianBlur(H,(0,0),0.6); gx=cv2.Sobel(Hs,cv2.CV_32F,1,0,ksize=3)/8*d; gy=cv2.Sobel(Hs,cv2.CV_32F,0,1,ksize=3)/8*d; ts[...,0]+=-gx+nx[...,0]; ts[...,1]+=-gy+nx[...,1]; ts/=np.linalg.norm(ts,axis=2,keepdims=True)
        on=mask>0; import resource; print("peak MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024); print(var,"game tris",sum(len(g["T"]) for g in gp),"density %.2f px/mm"%d,"cover %.2f"%on.mean(),"mean colour",(srgb(col[on].mean(0))*255).round(),round(time.time()-t0,1))
        BC.append(bleed((srgb(col)*255).round().astype(np.uint8),on)); NM.append(bleed((ts*127.5+127.5).round().clip(0,255).astype(np.uint8),on)); OR.append(bleed((np.stack([ao,rough,np.zeros_like(ao)],2)*255).round().astype(np.uint8),on))
        off=0.5 if var=="whole" else 0.0                                                                                                      # upper half = left glove
        for g in gp: g["UV"]=g["C"]/np.array([W,2*HH])+np.array([0,off])
        game[var]=gp; del tb,T,N,B,ts,geo,col,nx; gc.collect()
    if only: pickle.dump((game,BC[0],NM[0],OR[0]),open("half_%s.pkl"%only,"wb"),protocol=4); sys.exit()
    for k,a in (("BC",BC),("N",NM),("ORM",OR)): cv2.imwrite("tex/T_Eli_Gloves_%s.png"%k,np.vstack(a)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,3])
    pickle.dump(game,open("game_gloves.pkl","wb"),protocol=4); print(round(time.time()-t0,1))
