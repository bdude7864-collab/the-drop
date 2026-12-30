"""python3 priya_notebook.py : what Dr Priya Shah holds in AS_TD_Priya_Level: her field book, folded open at what she measures in the street below, and a pencil.
Both are modelled where her hands would hold them in the body's rest pose, as the glasses are for the head. UTDHumanComponent::Fix(part, "hand_l", identity) puts the book into
her left hand, Fix(part, "hand_r", identity) the pencil into her right one. Writes SM_Priya_Notebook.fbx, SM_Priya_Pencil.fbx (slot M_Priya_Notebook) and T_Priya_Notebook_{BC,N,ORM}.png."""
import sys, os, pickle, subprocess, numpy as np, cv2
def export(part):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); me=bpy.data.meshes.new(part["name"]); me.from_pydata(part["V"].tolist(),[],part["F"]); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",np.array([q for u in part["UV"] for q in u],np.float32).ravel()); me.polygons.foreach_set("use_smooth",np.array(part["smooth"],bool)); me.materials.append(bpy.data.materials.new("M_Priya_Notebook")); ob=bpy.data.objects.new(part["name"],me); bpy.context.scene.collection.objects.link(ob); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath="/home/claude/work/cloth/out/"+part["name"]+".fbx",use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,use_mesh_modifiers=True); print(part["name"],len(part["F"]),"faces, box",part["V"].min(0).round(3),part["V"].max(0).round(3))
if sys.argv[1:2]==["export"]: export(pickle.load(open("/home/claude/work/cloth/out/priya_notebook.pkl","rb"))[int(sys.argv[2])]); sys.exit()
OUT="/home/claude/work/cloth/out/"; TEX="/home/claude/work/cloth/tex/"; sys.argv=["idle.py","/home/claude/work/cast/MH_Priya_Body.fbx","priya_level","/tmp/none.fbx"]; sys.path.insert(0,"/home/claude/work/cast"); import idle, bpy
nz=idle.nz; t=6.4; _,G,T,_m=idle.solve(t); c,n,x=idle.book(t,G,T); down=np.cross(n,x); down=down if down[1]>0 else -down; at=lambda u,v,w: c+x*u+down*v+n*w
S=1024; V=[]; F_=[]; UV=[]; SM=[]
def face(p,uv,smooth=False):
    """A polygon given corner by corner; uv in pixels of the sheet, from its upper left."""
    k=len(V); V.extend(p); F_.append(list(range(k,k+len(p)))); UV.append([(a/S,1-b/S) for a,b in uv]); SM.append(smooth)
def slab(w,h,r,z0,z1,top,side,bottom,seg=5):
    """A flat box with round corners: the faces' places on the sheet are boxes (x, y, width, height)."""
    a=np.linspace(0,np.pi/2,seg); o=[]
    for sx,sy,b in((1,1,0),(-1,1,np.pi/2),(-1,-1,np.pi),(1,-1,1.5*np.pi)): o+=[(sx*(w/2-r)+r*np.cos(q+b),sy*(h/2-r)+r*np.sin(q+b)) for q in a]
    m=len(o); put=lambda box: [(box[0]+(p[0]/w+0.5)*box[2],box[1]+(p[1]/h+0.5)*box[3]) for p in o]
    face([at(u,v,z1) for u,v in o],put(top)); face([at(u,v,z0) for u,v in o[::-1]],put(bottom)[::-1]); l=np.concatenate([[0],np.cumsum([np.hypot(o[(i+1)%m][0]-o[i][0],o[(i+1)%m][1]-o[i][1]) for i in range(m)])]); l/=l[-1]
    for i in range(m): p,q=o[i],o[(i+1)%m]; face([at(*p,z0),at(*q,z0),at(*q,z1),at(*p,z1)],[(side[0]+l[i]*side[2],side[1]+side[3]),(side[0]+l[i+1]*side[2],side[1]+side[3]),(side[0]+l[i+1]*side[2],side[1]),(side[0]+l[i]*side[2],side[1])])
PAGE,EDGE,COVER,RIM,WIRE,PEN=(10,10,640,950),(664,10,350,40),(664,64,350,520),(664,600,350,30),(664,640,350,16),(664,680,350,110)
slab(0.128,0.190,0.005,-0.0035,0.0080,PAGE,EDGE,(700,20,300,20)); slab(0.133,0.196,0.007,-0.0058,-0.0035,COVER,RIM,COVER); slab(0.133,0.196,0.007,-0.0082,-0.0061,COVER,RIM,COVER)
for i in range(13):                                                                     # the wire that holds the leaves, along its upper edge
    u=-0.054+0.009*i; g=np.linspace(-0.15*np.pi,1.15*np.pi,11); mid=[(np.cos(q)*0.0072,0.0002+np.sin(q)*0.0098) for q in g]
    for j in range(10):
        for k in range(4):
            def pt(j_,k_): a_=2*np.pi*k_/4; dy,dz=mid[j_]; q=np.array([dy,dz]); q=q/np.linalg.norm(q)*0.0008*np.cos(a_); return at(u+0.0008*np.sin(a_),-0.0935-dy*0.55+q[0],dz-0.0010+q[1])
            face([pt(j,k),pt(j,k+1),pt(j+1,k+1),pt(j+1,k)],[(WIRE[0]+30*j,WIRE[1]+4*k),(WIRE[0]+30*j,WIRE[1]+4*k+4),(WIRE[0]+30*j+30,WIRE[1]+4*k+4),(WIRE[0]+30*j+30,WIRE[1]+4*k)],True)
book=(V,F_,UV,SM); V,F_,UV,SM=[],[],[],[]
R,F2=G["hand_r"],None; at_=lambda b: G[b]@idle.H(b)+T[b]; tip=lambda f: at_(f+"_03_r")+nz(at_(f+"_03_r")-at_(f+"_02_r"))*0.024; M_=(tip("index")+tip("thumb"))/2; web=at_("index_01_r")*0.62+at_("thumb_02_r")*0.38+R@(np.zeros(3)); a=nz(web-M_); a=nz(a+0.35*n); L=((M_-c)@n-0.0082)/(a@n); P0=M_-a*(L+0.0035); print("the pencil touches the page %.1f mm from its middle, %.0f degrees steep"%(1000*np.linalg.norm(P0-c-n*0.0082),np.degrees(np.arcsin(a@n))))
e1=nz(np.cross(a,[0,0,1.0])); e2=np.cross(a,e1); prof=[(0.0,0.0004,0),(0.0045,0.0011,18),(0.0160,0.0035,60),(0.1300,0.0035,290),(0.1302,0.0038,292),(0.1420,0.0038,318),(0.1422,0.0034,320),(0.1500,0.0033,344),(0.1512,0.0024,350)]
for (s0,r0,u0),(s1,r1,u1) in zip(prof[:-1],prof[1:]):
    for k in range(6):
        q0,q1=np.pi*k/3,np.pi*(k+1)/3; p=lambda s,r,q: P0+a*s+(e1*np.cos(q)+e2*np.sin(q))*r; face([p(s0,r0,q0),p(s0,r0,q1),p(s1,r1,q1),p(s1,r1,q0)],[(PEN[0]+u0,PEN[1]+18*k),(PEN[0]+u0,PEN[1]+18*k+18),(PEN[0]+u1,PEN[1]+18*k+18),(PEN[0]+u1,PEN[1]+18*k)])
face([P0+a*0.1512+(e1*np.cos(q)+e2*np.sin(q))*0.0024 for q in np.arange(6)*np.pi/3],[(PEN[0]+347,PEN[1]+50)]*6); pencil=(V,F_,UV,SM)
# --- the sheet
rng=np.random.default_rng(3); lin=lambda *v: np.float32(v); C=np.full((S,S,3),0.30,np.float32); C[:]=lin(0.05,0.04,0.035); O=np.zeros((S,S,3),np.float32); O[...,0]=1; O[...,1]=0.62; hgt=np.zeros((S,S),np.float32)
def noise(s0,seed): r_=np.random.default_rng(seed).normal(size=(S,S)).astype(np.float32); q=cv2.GaussianBlur(r_,(0,0),s0); return q/q.std()
def box(b): return slice(int(b[1]),int(b[1]+b[3])),slice(int(b[0]),int(b[0]+b[2]))
y,x_=box((0,0,656,970)); paper=lin(0.70,0.665,0.565)*(1+0.02*noise(3,1)+0.035*noise(60,2))[...,None]; C[y,x_]=paper[y,x_]; O[y,x_,1]=0.80
ink=np.zeros((S,S),np.uint8); rule=np.zeros((S,S),np.uint8); red=np.zeros((S,S),np.uint8); X0,Y0=PAGE[0],PAGE[1]
for i in range(26): cv2.line(rule,(X0,Y0+78+33*i),(X0+PAGE[2],Y0+78+33*i),255,1,cv2.LINE_AA)
for u in(250,350,450,550): cv2.line(rule,(X0+u,Y0+78),(X0+u,Y0+PAGE[3]),255,1,cv2.LINE_AA)
cv2.line(red,(X0+58,Y0),(X0+58,Y0+PAGE[3]),255,2,cv2.LINE_AA)
def write(text,u,v,h=0.62,w=1):
    """Her hand: small capitals, every letter a little off the line."""
    for ch in text: k=np.zeros((60,60),np.uint8); cv2.putText(k,ch,(14,42),cv2.FONT_HERSHEY_SIMPLEX,h*rng.uniform(0.93,1.07),255,w,cv2.LINE_AA); m=cv2.getRotationMatrix2D((28,34),rng.uniform(-5,3)+4,1.0); m[0,2]+=rng.uniform(-0.5,0.5); m[1,2]+=rng.uniform(-1.2,1.2); k=cv2.warpAffine(k,m,(60,60)); y0,x0=int(Y0+v-42),int(X0+u-14); b=ink[y0:y0+60,x0:x0+60]; ink[y0:y0+60,x0:x0+60]=np.maximum(b,k[:b.shape[0],:b.shape[1]]); u+=cv2.getTextSize(ch,cv2.FONT_HERSHEY_SIMPLEX,h,w)[0][0]*0.94+0.5
write("DALTON STREET, FROM ITS MIDDLE",70,50,0.72,2)
for i,(p_,b_,f_,h_) in enumerate((("point","back","fore","height"),("rope foot","1.482","","-90.00"),("kerb N","","1.391","-89.91"),("kerb S","","1.774","-90.29"),("","","",""),("LAMP POST W","","","2.0 deg"),("again","","","2.0 deg"),("","","",""),("DOORSTEP","","1.892","-90.41"),("+ 10 min","","1.893","-90.411"),("+ 20 min","","1.89",""))):
    v=104+33*i; write(p_,70,v,0.50); write(b_,262,v,0.50); write(f_,362,v,0.50); write(h_,456 if i else 462,v,0.50)
cv2.ellipse(ink,(X0+492,Y0+396),(50,16),-3,10,372,220,2,cv2.LINE_AA); write("still going down?",330,470,0.62,2); cv2.line(ink,(X0+330,Y0+480),(X0+520,Y0+474),200,2,cv2.LINE_AA)
for a_,b_ in(((90,640),(250,628)),((250,628),(262,700)),((262,700),(520,716)),((520,716),(530,650)),((530,650),(620,640))): cv2.line(ink,(X0+a_[0],Y0+a_[1]),(X0+b_[0],Y0+b_[1]),230,2,cv2.LINE_AA)
for i in range(7): cv2.line(ink,(X0+100+20*i,Y0+646),(X0+88+20*i,Y0+668),110,1,cv2.LINE_AA)
write("90 m",400,688,0.5); cv2.arrowedLine(ink,(X0+390,Y0+640),(X0+390,Y0+708),200,1,cv2.LINE_AA,tipLength=0.15)
warp=np.stack(np.meshgrid(np.arange(S),np.arange(S)),-1).astype(np.float32); warp[...,0]+=1.1*noise(9,5); warp[...,1]+=1.1*noise(9,6); ink=cv2.remap(ink,warp[...,0],warp[...,1],cv2.INTER_LINEAR)
for m_,col,s_ in((rule,lin(0.16,0.30,0.44),0.55),(red,lin(0.50,0.09,0.07),0.6),(ink,lin(0.045,0.045,0.050),0.85*np.clip(0.9+0.12*noise(1.2,7),0.5,1))): k=(m_/255.0*s_)[...,None].astype(np.float32); C=C*(1-k)+col*k
damp=np.clip((np.hypot((np.arange(S)[None]-640)/170,(np.arange(S)[:,None]-930)/150)*-1+1.0+0.10*noise(14,8))*4,0,1); m=np.zeros((S,S),bool); m[y,x_]=True; ring=np.exp(-((damp-0.5)/0.22)**2)*m; C=C*(1-0.20*damp*m-0.16*ring)[...,None]                    # one corner has been wet
grub=np.clip(noise(22,9)-1.0,0,1)*m; C=C*(1-0.22*grub[...,None]*lin(0.6,0.9,1.1))
y,x_=box(EDGE); k=np.random.default_rng(2).random((EDGE[3],1))*np.ones((1,EDGE[2])); C[y,x_]=lin(0.62,0.58,0.48)*(0.72+0.30*k)[...,None]; O[y,x_,1]=0.86; hgt[y,x_]+=0.15*k
weave=np.zeros((S,S),np.float32); g=np.arange(S); weave=0.5*(np.sin(g[None]*2*np.pi/3.1)+np.sin(g[:,None]*2*np.pi/3.1))
for b in(COVER,RIM): y,x_=box(b); q=np.clip(noise(7,11)*0.35+noise(40,12)*0.35,-1,1.4); C[y,x_]=(lin(0.30,0.075,0.030)*(1+0.10*weave+0.16*q)[...,None])[y,x_]; O[y,x_,1]=(0.74+0.06*q)[y,x_]; hgt[y,x_]+=0.30*weave[y,x_]
C[box(RIM)]=C[box(RIM)]*0.55+lin(0.26,0.21,0.15)*0.45*np.clip(noise(4,13)+0.3,0,1)[box(RIM)][...,None]; y,x_=box(WIRE); C[y,x_]=lin(0.02,0.02,0.02); O[y,x_,1]=0.42; O[y,x_,2]=1.0
y0,x0=PEN[1],PEN[0]; C[y0:y0+PEN[3],x0:x0+18]=lin(0.030,0.030,0.033); O[y0:y0+PEN[3],x0:x0+18,1]=0.45; C[y0:y0+PEN[3],x0+18:x0+60]=lin(0.55,0.36,0.20)*(1+0.12*noise(2,15))[y0:y0+PEN[3],x0+18:x0+60][...,None]; C[y0:y0+PEN[3],x0+60:x0+290]=lin(0.78,0.44,0.025); O[y0:y0+PEN[3],x0+60:x0+290,1]=0.34; w_=np.clip(noise(3,16)-1.35,0,1)[y0:y0+PEN[3],x0+60:x0+290][...,None]; C[y0:y0+PEN[3],x0+60:x0+290]=C[y0:y0+PEN[3],x0+60:x0+290]*(1-w_)+lin(0.42,0.27,0.15)*w_; C[y0:y0+PEN[3],x0+290:x0+320]=lin(0.55,0.52,0.45); O[y0:y0+PEN[3],x0+290:x0+320,1]=0.32; O[y0:y0+PEN[3],x0+290:x0+320,2]=1.0; C[y0:y0+PEN[3],x0+320:x0+351]=lin(0.52,0.18,0.15); O[y0:y0+PEN[3],x0+320:x0+351,1]=0.85
srgb=lambda v: np.where(v<=0.0031308,12.92*v,1.055*np.power(np.maximum(v,1e-6),1/2.4)-0.055); cv2.imwrite(TEX+"T_Priya_Notebook_BC.png",(srgb(np.clip(C,0,1))*255).round().astype(np.uint8)[...,::-1]); dx=(np.roll(hgt,-1,1)-np.roll(hgt,1,1))*0.5; dy=(np.roll(hgt,-1,0)-np.roll(hgt,1,0))*0.5; N=np.dstack([-dx,-dy,np.ones_like(hgt)]); N/=np.linalg.norm(N,axis=2,keepdims=True); cv2.imwrite(TEX+"T_Priya_Notebook_N.png",(N*127.5+127.5).round().astype(np.uint8)[...,::-1]); cv2.imwrite(TEX+"T_Priya_Notebook_ORM.png",(O*255).round().clip(0,255).astype(np.uint8)[...,::-1])
def outward(part):
    """Every closed piece of a mesh is turned so that its faces look out."""
    V_,F,U,sm=np.array(part[0]),part[1],part[2],part[3]; key={}; ids=[key.setdefault(tuple(np.round(v,6)),len(key)) for v in V_]; up=list(range(len(key)))
    def root(i):
        while up[i]!=i: up[i]=up[up[i]]; i=up[i]
        return i
    for f in F:
        for i in f[1:]: up[root(ids[i])]=root(ids[f[0]])
    vol={}; mid={}
    for f in F: mid.setdefault(root(ids[f[0]]),[]).append(V_[f].mean(0))
    for f in F: r_=root(ids[f[0]]); q=V_[f]; vol[r_]=vol.get(r_,0.0)+(q.mean(0)-np.mean(mid[r_],0))@sum(np.cross(q[i]-q[0],q[i+1]-q[0]) for i in range(1,len(f)-1))
    turn=[vol[root(ids[f[0]])]<0 for f in F]; return V_,[f[::-1] if k else f for f,k in zip(F,turn)],[u[::-1] if k else u for u,k in zip(U,turn)],sm
book,pencil=outward(book),outward(pencil)
pickle.dump([dict(name=n_,V=(np.array(q[0])-T[h_])@G[h_],F=q[1],UV=q[2],smooth=q[3],hand=h_) for n_,q,h_ in(("SM_Priya_Notebook",book,"hand_l"),("SM_Priya_Pencil",pencil,"hand_r"))],open(OUT+"priya_notebook.pkl","wb"),protocol=4)      # from the moment in the loop back into the rest pose of each hand
[subprocess.run([sys.executable,os.path.abspath(__file__),"export",str(i)],check=True) for i in(0,1)]
