"""THE DROP - standing about, as people do: 16 s loops for the MetaHuman's body, 30 frames a second.
python3 idle.py <body.fbx> officer|crew|eli|moss|ana|looter_hold|looter_shoot|looter_limp|looter_work|callum_sit|joyce_sit|gareth_sit out.fbx [preview.jpg]
The three who sit are the people in Bus 41: the origin is the bus's floor under their hips, the bus's nose lies 24 degrees lower than its tail, so they brace themselves.
<officer|crew|moss|looter>_scared: an 8 s loop of somebody who is afraid of something close by; <the same>_startle: 1.4 s, the jolt of a sudden noise, from the
neutral stand and back into it.
carrick, carrick_talk: Owen Carrick, the hands folded low in front, small nods; and the same man with his palms open. He has no frightened loops: he does not start at
anything. lyle: the man from the council, a clipboard held to his chest.
priya, priya_talk, priya_walk: Dr Priya Shah with her thumbs behind the straps of her rucksack, who looks over ceiling and edge; and the same woman drawing layers of rock in the air.
priya_level: at an optical level, her right eye at its eyepiece, 1.42 m up and 45 cm before her; then she writes what she has read. priya_sit: on the ground, her knees up.
rigger_hang: the man on the rope of 3.2, 12 s: he hangs as Theo does, lighter, both legs loose, and looks along the wall and into the dark.
theo_wall, theo_crutches, theo_hang, theo_lie: Theo Mercer underground (3.6), 8 s each, his left leg stiff in its brace: on the floor with his back to a wall; on two elbow crutches; in
his harness on the rope; on his back with his arms out. Wall 29 cm behind the origin; crutches: CRUTCH; the rope goes straight up from RING.
hana, hana_mic, hana_sit: Hana Lee, reporter: standing, one hand in her pocket and a paper cup in the other; with the microphone; on a chair, forward, both hands round the cup.
lena, lena_sit: Dr Lena Ward with her hands in the pockets of her jacket; and sitting on something 40 cm high, a box or a stone, her forearms on her thighs. The origin is the floor.
okafor, okafor_sit, okafor_walk (and okafor_scared, okafor_startle): Mr Okafor, an old man with a torch in his right fist, who stands, sits on two milk crates with
his shop's book on his thighs, and walks with short careful steps. His feet stand 15 mm over the floor: slipper, sole and carrier bag.
dive_fins, dive_finsstill, dive_trouble, dive_facing, dive_floats, dive_kneelsbank: Dr Lena Ward in the sump of 4.2 (A_Lena_Fins ...). In the first five the origin is her chest, the joint of
spine_04, and she lies or stands in the water about it; kneelsbank has the floor as its origin. The balls of her feet bend with the blades of her fins.
Everything is worked out as turns about the joints of the rest pose; feet and the hand on the hip are held by inverse kinematics."""
import sys, os, numpy as np, bpy
from mathutils import Matrix, Quaternion
A=sys.argv; SRC,KIND,OUT=A[1:4]; BASE,FEAR=(KIND.rsplit("_",1) if KIND.endswith(("_scared","_startle")) else (KIND,"")); FPS,LEN=30,{"looter_shoot":4.0,"looter_limp":4.0,"okafor_walk":3.2,"carrick_talk":14.0,"priya_talk":14.0,"priya_walk":1.5,"priya_level":10.0,"priya_sit":10.0,"theo_wall":8.0,"theo_crutches":8.0,"theo_hang":8.0,"rigger_hang":12.0,"theo_lie":8.0,"hana_mic":14.0,"dive_fins":2.8,"dive_finsstill":5.0,"dive_trouble":4.0,"dive_facing":4.0,"dive_floats":4.0,"dive_kneelsbank":6.0}.get(KIND,{"scared":8.0,"startle":1.4}.get(FEAR,16.0)); SIT=KIND.endswith("_sit") and KIND!="priya_sit"; RIGGER=KIND=="rigger_hang"; THEO=KIND.startswith("theo_") or RIGGER; DIVE=KIND.startswith("dive_"); FREE=KIND in("ana","looter_limp","okafor_walk","priya_walk","priya_sit") or SIT or THEO or DIVE; OLD=BASE.startswith("okafor"); PRIYA=KIND in("priya","priya_talk","priya_walk","priya_level","priya_sit"); STRIDES=KIND=="priya_walk"; SUITED=KIND in("carrick","carrick_talk","lyle","lena","hana","hana_mic") or PRIYA; SOLE=0.015 if OLD else 0.022 if SUITED or KIND in("lena_sit","hana_sit") or THEO else 0.0; LOOT=KIND.startswith("looter"); N=int(FPS*LEN)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=SRC,automatic_bone_orientation=False,ignore_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); B=arm.data.bones; M={b.name:np.array(b.matrix_local) for b in B}; PA={b.name:(b.parent.name if b.parent else None) for b in B}; U=float(arm.matrix_world.to_scale()[0]); H=lambda n: M[n][:3,3]*U
order=[]; 
def walk(b): order.append(b.name); [walk(c) for c in b.children]
for b in B:
    if b.parent is None: walk(b)
nz=lambda v: v/np.linalg.norm(v)
def rot(ax,deg): a=nz(np.asarray(ax,float)); t=np.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def basis(x,y): x=nz(x); y=nz(y-(y@x)*x); return np.column_stack([x,y,np.cross(x,y)])
def pair(x0,y0,x1,y1): return basis(x1,y1)@basis(x0,y0).T
def recorded(path):
    """The turn of every bone from its rest, and where the hips are, frame by frame, of a walk that Unreal has put on this very body (td_ue_retarget.py, td_ue_anim_out.py).
    The way it covers is taken out: the game moves the person."""
    old=set(bpy.data.objects); bpy.context.scene.render.fps=FPS; bpy.ops.import_scene.fbx(filepath=path,automatic_bone_orientation=False,ignore_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X"); new=[o for o in bpy.data.objects if o not in old]; a=next(o for o in new if o.type=="ARMATURE"); W=a.matrix_world; f0=int(a.animation_data.action.frame_range[0]); rest={b.name:np.linalg.qr(np.array((W@b.matrix_local).to_3x3()))[0]*0+np.array((W@b.matrix_local).to_3x3().normalized()) for b in a.data.bones}; out=[]
    for f in range(N+1):
        bpy.context.scene.frame_set(f0+f); out.append(({b.name:np.array((W@b.matrix).to_3x3().normalized())@rest[b.name].T for b in a.pose.bones if b.name in rest},np.array((W@a.pose.bones["pelvis"].matrix).translation)))
    way=(out[-1][1]-out[0][1])*[1,1,0]; out=[(g,p-way*f/N) for f,(g,p) in enumerate(out)]; mid=np.mean([p[1] for _,p in out[:-1]]); out=[(g,p-np.array([0,mid,0])) for g,p in out]; [bpy.data.objects.remove(o) for o in new]; return out
X,Y,Z=np.eye(3); FR=-Y                                                                  # her left, back, up; she looks along -y
w=2*np.pi/LEN; r=np.random.default_rng(dict(officer=4,crew=9,eli=14,moss=23,ana=31).get(KIND,47))
def slow(k0,k1,amp,seed):
    """A smooth, irregular, looping movement: whole numbers of waves in the loop."""
    q=np.random.default_rng(seed); k=np.arange(k0,k1+1); a=q.normal(size=len(k))/np.sqrt(k); p=q.random(len(k))*2*np.pi; s=np.sqrt((a**2).sum()/2); return lambda t: amp*(a*np.sin(k*w*t+p)).sum()/s
def looks(seed,places,hold=(1.6,3.4),move=0.42):
    """The head goes from one thing to the next and rests there; the loop ends where it began."""
    q=np.random.default_rng(seed); t=0; k=[]; i=0
    while t<LEN-2.2: k.append((t,places[i%len(places)])); t+=q.uniform(*hold); i+=1
    k=k or [(0,(0,0))]; k.append((LEN,k[0][1])); T_=np.array([a for a,_ in k]); P=np.array([b for _,b in k],float)
    def f(t):
        t=t%LEN; j=np.searchsorted(T_,t,"right")-1; a,b=P[j-1] if j>0 else P[-2],P[j]; u=np.clip((t-T_[j])/move,0,1); u=u*u*u*(10-15*u+6*u*u); return a+(b-a)*u
    return f
breath=lambda t: 0.5-0.5*np.cos(2*np.pi*t/(LEN/(5 if FEAR=="scared" else 1 if FEAR else {"ana":6,"looter_hold":5,"looter_shoot":1,"looter_limp":1,"looter_work":6,"callum_sit":5,"joyce_sit":5,"gareth_sit":8,"okafor_walk":1,"priya_walk":1,"priya_level":3,"priya_sit":3,"theo_wall":2,"theo_crutches":3,"theo_hang":3,"rigger_hang":3,"theo_lie":3,"dive_fins":1,"dive_finsstill":1,"dive_trouble":2,"dive_facing":1,"dive_floats":2,"dive_kneelsbank":2}.get(KIND,4))))                                       # four breaths in the loop
shift=slow(1,2,1.0,21 if KIND=="officer" else 33); sway=slow(2,6,1.0,5); nod=slow(3,9,1.0,6); fid=[slow(2,8,1.0,40+i) for i in range(8)]
gaze=looks(3,dict(officer=[(-6,-24),(14,-10),(-28,-6),(4,-27),(-34,-12),(10,-3)],crew=[(-16,-4),(22,-9),(4,2),(-30,-14),(12,-5)],eli=[(4,5),(-10,1),(6,8),(16,-6),(2,3)],moss=[(6,-16),(-20,3),(26,-6),(-8,-24),(12,4),(-14,-10)],ana=[(-14,-4),(-26,2),(-6,6),(-20,-6),(4,3)],callum_sit=[(-4,-10),(-34,-16),(6,-4),(30,-12),(-10,2),(-38,-6)],joyce_sit=[(-6,-20),(-30,-8),(4,-26),(-12,-14)],gareth_sit=[(6,-12),(26,-26),(-8,4),(14,-20),(34,-6)],okafor=[(0,-6),(-18,-14),(6,-3),(24,-10),(-6,-20)],okafor_sit=[(0,-26),(-4,-24),(10,-4),(28,10),(4,-30),(-16,-12)],okafor_walk=[(0,-9)],carrick=[(0,-2),(3,-3),(-4,-2),(1,-4),(6,-3),(-2,-2)],carrick_talk=[(0,-2),(7,-3),(-6,-3),(2,-2)],lyle=[(4,-14),(-22,-8),(0,-26),(26,-10),(-8,-18)],priya=[(0,3),(-20,19),(-30,24),(14,21),(27,5),(9,-13),(-6,-19),(-14,1)],priya_talk=[(0,3),(-7,-5),(-13,-9),(3,1),(9,-3),(-4,2)],priya_sit=[(2,-3),(-27,5),(-10,-12),(24,3)],lena=[(0,-2),(4,-3),(-22,2),(-31,-5),(1,-2),(15,-13),(-3,-3)],theo_wall=[(0,-13),(-13,-19),(5,-9)],theo_crutches=[(0,-12),(-9,-26),(6,-7)],theo_hang=[(0,14),(12,2),(-10,-20)],theo_lie=[(0,2),(-13,5),(12,-3)],rigger_hang=[(0,-6),(24,-10),(38,2),(6,-22),(-16,-4)],hana=[(0,-3),(7,-5),(-19,-2),(4,-14),(21,1),(-3,-2)],hana_mic=[(0,-1),(3,-2),(-3,-1),(1,-3),(-12,-2)],hana_sit=[(0,-5),(-9,-24),(9,-4),(3,-22),(23,-3),(-6,-6)],lena_sit=[(0,-8),(-15,-22),(6,-6),(25,-2),(3,-27),(-28,-8)]).get(KIND,[(-2,0),(3,1),(-1,-2),(2,2)] if KIND!='looter_limp' else [(0,0)]),hold=(2.4,4.4) if KIND=="eli" else (1.6,3.4),move=0.55 if KIND=="eli" else 0.95 if KIND=="priya_sit" else 0.34 if PRIYA else 0.42)
LOOSE=[(20,30,16),(27,36,20),(33,40,23),(38,40,23),(6,12,14)]; STRAP=[(36,52,28),(40,56,30),(44,58,30),(48,58,30),(4,10,16)]; POCKET=[(10,14,8),(12,16,9),(14,18,10),(16,20,12),(4,8,8)]; HIP=[(24,34,18),(30,38,20),(34,40,20),(38,40,20),(2,8,10)]; FN=["index","middle","ring","pinky","thumb"]
# --- fear: the body makes itself small and gets ready to run, the head jumps from place to place, nothing about it is ever quite still
SEED={"officer":4,"crew":9,"moss":23,"looter":47}.get(BASE,5)
dart=looks(SEED+60,{"officer":[(-6,-4),(-38,2),(8,-8),(-16,6),(34,-2),(-2,4)],"crew":[(10,2),(44,-4),(-12,4),(22,-8),(-36,0),(4,6)],"moss":[(-10,2),(-46,4),(16,-6),(-20,8),(38,2),(6,-4)],"looter":[(4,2),(40,-2),(-14,4),(-48,2),(18,6),(-4,-4)],"okafor":[(4,-2),(30,2),(-12,-6),(-34,2),(12,4)]}.get(BASE,[(0,0),(30,0)]),hold=(0.5,1.35),move=0.17) if FEAR=="scared" else lambda t: np.zeros(2)
trem=[slow(int(5.6*LEN),int(9.4*LEN),1.0,SEED*7+i) for i in range(10)] if FEAR else []       # 6 to 9 shakes a second
fret=[slow(1,5,1.0,SEED*11+i) for i in range(6)]
OFF={"officer":0.0,"crew":2.7,"moss":5.3,"looter":4.1}.get(BASE,0.0)
def acts(t):
    """What a frightened person does in the 8 s, nobody at the same moment as the others: how far the raised hand is up, how far the other one is at his throat,
    which foot has the weight, half a step back (how far, how high the foot), and a look over the shoulder with the whole chest."""
    if FEAR!="scared": return 1.0,0.0,0.0,0.0,0.0,0.0
    h=(t+OFF)%LEN; step=ease(h,3.9,6.95,0.50); lift=sum(np.sin(np.pi*u) for u in((h-3.9)/0.50,(6.95-h)/0.50) if 0<u<1)
    return 1-0.90*ease(h,1.9,3.35,0.50)-0.62*ease(h,6.2,7.5,0.45),ease(h,2.5,4.4,0.60),2*ease(h,0.7,3.7,0.70)-1,step,lift,ease(h,4.75,6.05,0.33)
def jolt(t):
    """How far the jolt has gone (0 to 1): there within a tenth of a second, held for a moment, let go slowly."""
    up=np.clip(t/0.11,0,1); up=up*up*(3-2*up); dn=np.clip((t-0.42)/0.86,0,1); return up*(1-dn*dn*(3-2*dn))
def fear(t):
    """-> the trunk's turns and the pelvis' move. k: how much of the crouch there is, q: the jolt."""
    k=(0.62 if OLD else 1.0) if FEAR=="scared" else 0.0; q=(0.7 if OLD else 1.0)*jolt(t) if FEAR=="startle" else 0.0; b=breath(t) if FEAR=="scared" else 0.0; z=(0.75 if FEAR=="scared" else 0.9*q); away=-1 if BASE in("officer","looter") else 1   # to which side he turns away
    _,_,foot,step,_,chest=acts(t); tr=lambda i,a: a*z*trem[i](t); lean=(0.55*fret[0](t)+1.1*foot)*k; mv=np.array([away*(0.014*k+0.019*lean)+tr(0,0.0008),0.046*k+0.052*q+0.052*step+0.006*fret[1](t)*k,-0.062*k-0.070*q-0.004*b+0.004*fret[2](t)*k+tr(1,0.0008)+SOLE])
    yaw,pit=dart(t); R={}; turn=away*(17*k+15*q+7*step); look=away*30.0*chest; R["pelvis"]=rot(Z,turn)@rot(X,-1.5*k-4*q)@rot(Y,1.6*lean); curl=3.3*k+1.2*q
    R["spine_01"]=rot(X,curl*0.8-2*q)@rot(Y,-0.8*lean); R["spine_02"]=rot(X,curl+0.5*b)@rot(Z,-turn*0.10+yaw*0.03+look*0.20); R["spine_03"]=rot(X,curl-1.4*b-2*q)@rot(Z,-turn*0.12+yaw*0.05+look*0.25); R["spine_04"]=rot(X,curl*0.9-2.0*b-2*q+tr(2,0.22))@rot(Z,-turn*0.14+yaw*0.07+look*0.28); R["spine_05"]=rot(X,curl*0.9+1.2*b+tr(3,0.22))@rot(Z,-turn*0.14+yaw*0.10+look*0.27)
    R["neck_01"]=rot(Z,yaw*0.22-turn*0.10)@rot(X,(2.0 if BASE=="officer" else 5.0)*k+(5 if BASE=="officer" else 8)*q-pit*0.18+tr(4,0.25)); R["neck_02"]=rot(Z,yaw*0.22-turn*0.10)@rot(X,1*k+4*q-pit*0.22); R["head"]=rot(Z,yaw*0.36-turn*0.20)@rot(X,-9*k-4*q-pit*0.60+tr(5,0.35))@rot(Y,away*(2.5*k+5*q)+tr(6,0.30))
    for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*(8.0*k+11*q+2.4*b+tr(7 if sg>0 else 8,0.35)))@rot(Z,sg*(5*k+8*q))
    return R,mv
def shy_arm(sd,t,S,G,T,reach):
    """Hands drawn up in front of the body: one half raised against whatever it is, the other held close; the looter keeps his gun at his chest, the muzzle up."""
    C,at=G["spine_04"],T["spine_04"]; right=sd=="r"; sg=-1 if right else 1; d=lambda v: C@nz(np.array(v,float)); q=jolt(t) if FEAR=="startle" else 0.0; z=1.0 if FEAR=="scared" else q; j=0 if right else 3; sh=np.array([0.0016*trem[j%10](t),0.0016*trem[(j+1)%10](t),0.0022*trem[(j+2)%10](t)])*z; fr=np.array([0.012*fret[3](t),0.014*fret[4](t),0.018*fret[5](t)])*(1 if FEAR=="scared" else 0)
    if OLD and right: P_=([-0.150,-0.330,1.030],[-0.60,0.62,-0.50],[0.06,-0.52,-0.85],[0.97,0.10,0.02],TORCH)
    elif BASE=="looter": P_=([-0.060,-0.250,1.285],[-0.58,0.40,-0.70],[0.16,-0.42,0.89],[0.93,-0.30,-0.18],GRIP) if right else ([0.035,-0.262,1.232],[0.62,0.36,-0.70],[-0.66,-0.52,0.54],[-0.62,0.74,-0.08],HOLD_)
    else:
        guard=(sd=="r")==(BASE!="crew"); P_=([sg*0.165,-0.330,1.400],[sg*0.58,0.34,-0.74],[-sg*0.16,-0.24,0.96],[-sg*0.22,-0.95,-0.22],[(16,24,14),(13,22,13),(17,26,15),(24,32,18),(6,10,8)]) if guard else ([sg*0.060,-0.200,1.262],[sg*0.62,0.30,-0.72],[-sg*0.62,-0.22,0.75],[-sg*0.40,0.90,-0.16],[(48,58,34),(52,62,36),(55,64,36),(56,64,36),(14,24,20)])
    up,throat,_,_,_,_=acts(t); W,el,F,P,fi=P_; W=np.array(W); low=1-up
    if OLD and right: W=W+np.array([0.0,0.05,-0.05])*low
    elif BASE=="looter": W=W+np.array([0,0.0,-0.055])*low+np.array([0.0,0.015,0.030])*throat
    elif (sd=="r")==(BASE!="crew"): W=W+np.array([-sg*0.045,0.100,-0.185])*low; F=np.array(F)+np.array([-sg*0.45,0.0,-0.35])*low; P=np.array(P)+np.array([-sg*0.50,0.55,0.0])*low
    else: W=W+np.array([-sg*0.010,-0.010,0.072])*throat
    f=2.6*z*trem[(j+3)%10](t)
    if q: W=W+np.array([sg*0.004,0.030,0.070])*q                                      # the jolt throws them up towards the face
    return C@(W+sh+fr)+at,np.array(el),rot(C@np.array([0,0,1.0]),f)@d(F),rot(C@np.array([0,0,1.0]),f)@d(P),fi
def pose(t):
    """-> rotation of each bone in its parent's rest frame, and the pelvis' move (m)."""
    R={}; b=breath(t); lean=0.55+0.45*np.tanh(1.4*shift(t)); s_=lean if KIND=="officer" else 1-lean     # weight on one leg, now and then a little on the other
    side=-1 if KIND=="officer" else 1; px=side*(0.010+0.030*s_); mv=np.array([px+0.0025*sway(t),0.004*nod(t)+0.012,-0.016-0.007*s_]); roll=side*(1.0+2.6*s_)
    R["pelvis"]=rot(Y,roll)@rot(Z,side*3.5+0.6*sway(t))@rot(X,1.5); R["spine_01"]=rot(Y,-roll*0.45)@rot(X,0.6); R["spine_02"]=rot(Y,-roll*0.35)@rot(X,1.2+0.3*b); R["spine_03"]=rot(Y,-roll*0.30)@rot(X,-0.8-0.7*b); R["spine_04"]=rot(X,-0.6-1.1*b)@rot(Z,-side*2.0); R["spine_05"]=rot(X,1.6+0.7*b)
    yaw,pit=gaze(t); yaw+=0.7*nod(t); pit+=0.5*sway(t); R["spine_05"]=rot(Z,yaw*0.12)@R["spine_05"]; R["neck_01"]=rot(Z,yaw*0.24)@rot(X,-pit*0.18+1.0); R["neck_02"]=rot(Z,yaw*0.22)@rot(X,-pit*0.22); R["head"]=rot(Z,yaw*0.42)@rot(X,-pit*0.60-0.5*b)
    for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*(1.0*b+(3.0 if KIND=="officer" and sd=="l" else 4.5 if KIND=="moss" else -1.5)))
    return R,mv
def lying(t):
    """Pinned on her back, seen standing: the floor is behind her. Short breaths, a head on a pillow, legs that fall outwards under what lies on them."""
    b=breath(t); R={}; yaw,pit=gaze(t); yaw+=0.8*nod(t); pit+=0.5*sway(t); wince=np.exp(-((t-9.1)/0.55)**2)
    R["pelvis"]=rot(X,-1.0); R["spine_01"]=rot(X,0.8); R["spine_02"]=rot(X,0.6-0.5*b); R["spine_03"]=rot(X,-0.6-1.5*b); R["spine_04"]=rot(X,-0.6-1.6*b); R["spine_05"]=rot(X,3.0+1.6*b+1.5*wince)
    R["neck_01"]=rot(Z,yaw*0.24)@rot(X,-pit*0.18+8.0+2.0*wince); R["neck_02"]=rot(Z,yaw*0.24)@rot(X,-pit*0.22+7.0); R["head"]=rot(Z,yaw*0.46)@rot(X,-pit*0.60+4.0-0.8*b+3.0*wince)
    for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*(3.0+1.6*b+2.0*wince)); R["thigh_"+sd]=rot(Z,sg*(13+0.6*sway(t)))@rot(Y,-sg*3.0)@rot(X,-2.0); R["calf_"+sd]=rot(X,4.0); R["foot_"+sd]=rot(X,24+1.2*nod(t))@rot(Z,sg*6)
    return R,np.zeros(3)
RAIL=[(62,70,38),(64,74,40),(66,76,40),(68,78,40),(0.45,0.72,0.35,24,26)]; WHEEL=[(56,66,36),(60,70,38),(62,72,38),(64,74,38),(0.50,0.70,0.40,20,24)]; REST=[(18,28,16),(22,32,18),(26,36,20),(30,38,20),(6,12,12)]; PRESS=[(24,30,16),(26,32,18),(28,34,18),(30,36,18),(4,8,10)]
SEAT={"lena_sit":0.40,"hana_sit":0.45,"callum_sit":0.40,"joyce_sit":0.50,"gareth_sit":0.505,"okafor_sit":0.66}                                    # the cushion over the floor: the bench at the back, a double seat, the driver's
FEET={"hana_sit":dict(l=(0.098,-0.445,8,0.10),r=(-0.118,-0.375,15,0.17)),"lena_sit":dict(l=(0.120,-0.485,12,0.20),r=(-0.145,-0.405,17,0.26)),"callum_sit":dict(l=(0.135,-0.43,10,0.10),r=(-0.165,-0.52,14,0.22)),"joyce_sit":dict(l=(0.105,-0.40,6,0.05),r=(-0.120,-0.34,10,0.12)),"gareth_sit":dict(l=(0.185,-0.62,12,0.34),r=(-0.125,-0.60,6,0.14)),"okafor_sit":dict(l=(0.158,-0.345,12,0.16),r=(-0.140,-0.300,16,0.20))}      # where the heels stand, toes out, knees out
def leg(sd,sg,hip):
    """Hip and foot given: the thigh, the shin and the foot as turns in the world."""
    x,y,toes,out_=FEET[KIND][sd]; h0,k,f=H("thigh_"+sd),H("calf_"+sd),H("foot_"+sd); tgt=np.array([x,y,f[2]+(SOLE or 0.022)]); d=tgt-hip; l1,l2=np.linalg.norm(k-h0),np.linalg.norm(f-k); D=min(np.linalg.norm(d),l1+l2-0.002); u=nz(d); a=(l1*l1-l2*l2+D*D)/(2*D); q=np.sqrt(max(l1*l1-a*a,0)); fw=nz(FR+0.9*Z+sg*X*out_); fw=nz(fw-(fw@u)*u); knee=hip+u*a+fw*q; hinge=nz(np.cross(fw,u)); hinge=hinge if hinge[0]>0 else -hinge; x0=np.array([1.0,0,0])
    return pair(nz(k-h0),x0,nz(knee-hip),hinge),pair(nz(f-k),x0,nz(tgt-knee),hinge),rot(Z,sg*toes)
def sitting(t):
    """In a seat of a bus that stands on its nose: the back against the slope, the feet pushed against the floor. The origin is the floor under the middle of the seat."""
    b=breath(t); R={}; yaw,pit=gaze(t); yaw+=0.8*nod(t); pit+=0.6*sway(t); who=KIND[:-4]; tr=lambda i,a: a*fid[i](t)
    back,twist,bow,side=dict(callum=(6.0,-7.0,20.0,1.5),joyce=(11.0,9.0,24.0,-7.0),gareth=(4.0,8.0,27.0,6.0),lena=(3.0,-4.0,36.0,2.0),hana=(2.0,4.0,33.0,-2.0))[who]           # how far the hips are rolled back, how the chest comes forward again over them
    shiver=(0.25+0.75*ease(t,2.0,6.5,0.8)+0.6*ease(t,10.0,13.5,0.8))*np.sin(2*np.pi*9*t)*(0.35 if who=="joyce" else 0.0)
    pain=ease(t,4.2,6.4,0.35)+0.8*ease(t,11.6,13.4,0.35) if who=="gareth" else 0.0                # it comes in waves
    R["pelvis"]=rot(Z,twist*0.3)@rot(X,-back)@rot(Y,side*0.4); hips=(H("thigh_l")+H("thigh_r"))/2; want=np.array([0.003*sway(t),dict(callum=-0.030,joyce=0.055,gareth=0.045,lena=0.030,hana=0.020)[who],SEAT[KIND]+0.098]); mv=want-(R["pelvis"]@(hips-H("pelvis"))+H("pelvis"))
    R["spine_01"]=rot(X,back*0.25+bow*0.10); R["spine_02"]=rot(X,back*0.15+bow*0.22+0.4*b)@rot(Y,side*0.3)@rot(Z,twist*0.2); R["spine_03"]=rot(X,bow*0.25-0.9*b)@rot(Y,side*0.3)@rot(Z,twist*0.2); R["spine_04"]=rot(X,bow*0.23-1.3*b-3*pain)@rot(Z,twist*0.2+shiver); R["spine_05"]=rot(X,bow*0.20+0.8*b-3*pain)@rot(Z,yaw*0.10+twist*0.1)
    up=dict(callum=-6.0,joyce=-8.0,gareth=-6.0,lena=-21.0,hana=-19.0)[who]-14*pain
    R["neck_01"]=rot(Z,yaw*0.24)@rot(X,-pit*0.18+up*0.4)@rot(Y,-side*0.3); R["neck_02"]=rot(Z,yaw*0.22)@rot(X,-pit*0.22+up*0.3); R["head"]=rot(Z,yaw*0.42+shiver*1.4)@rot(X,-pit*0.60+up*0.5-0.5*b)@rot(Y,-side*0.5+4*pain)
    for sd,sg in(("l",1),("r",-1)):
        R["clavicle_"+sd]=rot(Y,-sg*(2.0+1.2*b+4*pain+(3 if who=="joyce" else 0)))@rot(Z,sg*(4 if who!="gareth" else 2))
        g1,g2,g3=leg(sd,sg,R["pelvis"]@(H("thigh_"+sd)-H("pelvis"))+H("pelvis")+mv); R["thigh_"+sd]=("G",g1); R["calf_"+sd]=("G",g2); R["foot_"+sd]=("G",g3)
    return R,mv
def sit_arm(sd,sg,t,S,G,T,reach):
    """-> wrist, elbow, fingers, palm, their bends. What they hold stands still while they breathe."""
    who=KIND[:-4]; r_=sd=="r"; d=lambda v: nz(np.array(v,float)); C=G["spine_03"]; at=T["spine_03"]
    if who=="callum":
        if r_: return np.array([-0.235,-0.567,1.168]),d([-0.55,0.35,-0.75]),d([0.06,-0.90,-0.12]),d([0.0,-0.14,-0.99]),RAIL      # the good hand on the rail of the seat in front
        return C@np.array([-0.005,-0.190-0.008*breath(t),1.150])+at,d([0.80,0.30,-0.55]),C@d([-0.93,-0.16,0.33]),C@d([0.10,0.97,-0.20]),SLACK      # the broken one held to his chest
    if who=="joyce":
        if r_: return np.array([-0.205,-0.105+0.004*sway(t),0.735]),d([-0.75,0.55,-0.10]),d([0.10,-0.95,-0.30]),d([0.55,-0.22,-0.80]),PRESS      # on the hip that hurts
        return np.array([0.205,-0.355,1.158]),d([0.62,0.30,-0.72]),d([-0.06,-0.90,-0.12]),d([0.0,-0.14,-0.99]),RAIL
    if who=="lena":                                                              # her elbows on her knees, the right hand loosely round the left one
        if r_: return np.array([-0.052,-0.500+0.002*sway(t),0.560]),d([-0.80,0.42,-0.42]),d([0.72,-0.62,-0.30]),d([0.10,0.40,-0.91]),CLASP
        return np.array([0.058,-0.522+0.002*sway(t),0.532]),d([0.80,0.42,-0.42]),d([-0.62,-0.70,-0.36]),d([-0.35,0.62,0.70]),EASY
    if who=="hana":                                                              # forearms on her thighs, both hands round the cup: the right one holds it, the left one warms itself a little lower
        c=np.array([0.004,-0.468+0.002*sway(t),0.640+0.002*b_(t)]); F,P=(d([0.30,-0.95,0.03]),d([0.95,0.30,-0.02])) if r_ else (d([-0.26,-0.96,0.02]),d([-0.96,0.26,0.0])); return c-F*CUP_AT[0]-P*CUP_AT[1]-np.array([0,0,0.0 if r_ else 0.030]),d([sg*0.74,0.44,-0.52]),F,P,CUPPED if r_ else CUPPED2
    if r_: return np.array([-0.133,-0.479,0.902]),d([-0.80,0.28,-0.52]),d([0.02,-0.995,0.02]),d([0.06,-0.20,-0.98]),WHEEL                       # one hand still hangs over the wheel
    return np.array([0.262,-0.165+0.003*sway(t),0.672]),d([0.70,0.68,0.10]),d([-0.20,-0.93,-0.30]),d([-0.62,0.10,-0.78]),PRESS                  # the other on his leg
b_=breath; CUP_AT=(0.084,0.064); MIC_AT=(0.078,0.031); CUPPED=[(26,42,24),(28,44,25),(30,45,26),(33,45,26),(0.60,0.72,0.30,10,16)]; CUPPED2=[(22,38,22),(24,40,23),(26,42,24),(30,42,24),(0.66,0.66,0.34,8,14)]; MIC=[(56,70,40),(58,72,42),(61,74,42),(64,76,42),(0.42,0.80,0.36,24,26)]                             # how far along the hand and into the palm the middle of a paper cup and of a microphone lie
CLASP=[(34,42,22),(36,46,24),(38,48,24),(40,48,24),(0.70,0.42,0.40,10,12)]; EASY=[(22,30,16),(26,34,18),(30,38,20),(34,40,20),(6,10,10)]; TORCH=[(50,60,34),(53,64,36),(56,67,36),(59,70,36),(0.34,0.86,0.30,22,20)]; COVER=[(10,20,12),(9,20,12),(11,22,13),(15,24,14),(8,8,10)]                                       # round 40 mm of ribbed rubber; flat on a book
BOOK=dict(at=0.60,lift=0.088,size=(0.215,0.300,0.032))                                        # where the shop's book lies: this far from hip to knee, over the bones
STRIDE,STANCE,CONTACT=1.19,0.65,0.330                                                            # m that one cycle takes at 75 cm/s (TDWalk.cpp), share of it a foot is down, how far before the hip it comes down
def okafor(t):
    """An old man's trunk and legs: upright, the upper back a little round. Standing he shifts his weight as if his hips told him to; walking his feet hardly leave the ground."""
    b=breath(t); yaw,pit=gaze(t); yaw+=0.6*nod(t); pit+=0.5*sway(t); R={}; age=lambda: [R.__setitem__(n,rot(X,d)@R.get(n,np.eye(3))) for n,d in(("spine_03",1.5),("spine_04",3.0),("spine_05",3.5),("neck_01",3.0),("neck_02",-1.0),("head",-7.5))]
    if KIND=="okafor":
        R,mv=pose(t); age(); mv=mv+np.array([0.0,0.004,SOLE+0.007]); return R,mv
    if SIT:
        R["pelvis"]=rot(X,-7.0)@rot(Y,0.8*shift(t)); hips=(H("thigh_l")+H("thigh_r"))/2; want=np.array([0.004*shift(t),0.030,SEAT[KIND]+0.092]); mv=want-(R["pelvis"]@(hips-H("pelvis"))+H("pelvis")); look=np.clip(-pit/30,0,1)
        R["spine_01"]=rot(X,4.0)@rot(Y,-0.5*shift(t)); R["spine_02"]=rot(X,3.0+0.4*b+1.0*look); R["spine_03"]=rot(X,1.5-0.8*b+1.0*look); R["spine_04"]=rot(X,2.0-1.2*b+1.0*look)@rot(Z,yaw*0.05); R["spine_05"]=rot(X,3.0+0.8*b)@rot(Z,yaw*0.10); R["neck_01"]=rot(Z,yaw*0.24)@rot(X,-pit*0.20+2.0); R["neck_02"]=rot(Z,yaw*0.22)@rot(X,-pit*0.24-2.0); R["head"]=rot(Z,yaw*0.42)@rot(X,-pit*0.56-5.0-0.5*b)@rot(Y,1.2*sway(t))
        for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*(1.0+1.1*b)); g1,g2,g3=leg(sd,sg,R["pelvis"]@(H("thigh_"+sd)-H("pelvis"))+H("pelvis")+mv); R["thigh_"+sd]=("G",g1); R["calf_"+sd]=("G",g2); R["foot_"+sd]=("G",g3)
        return R,mv
    c=((t/LEN-0.367)*2)%1.0; tau=2*np.pi*c; sl=np.cos(2*np.pi*(c-0.31))                    # the cycle, 0 when the left foot comes down; sl: 1 while the left leg carries him
    mv=np.array([0.019*sl,0.006,SOLE-0.041-0.009*np.cos(2*(tau-2*np.pi*0.06))+0.0015*sway(t)]); R["pelvis"]=rot(Z,-4.0*np.cos(tau))@rot(X,3.0)@rot(Y,1.8*np.cos(2*np.pi*(c-0.22)))
    R["spine_01"]=rot(X,1.0)@rot(Y,-0.8*sl); R["spine_02"]=rot(X,1.5)@rot(Z,1.6*np.cos(tau))@rot(Y,-0.8*sl); R["spine_03"]=rot(X,1.0-0.5*b)@rot(Z,1.8*np.cos(tau)); R["spine_04"]=rot(X,0.5-0.8*b)@rot(Z,1.6*np.cos(tau)); R["spine_05"]=rot(X,0.5+0.5*b)@rot(Z,1.0*np.cos(tau)); lift=1.1*np.cos(2*(tau-0.7))
    R["neck_01"]=rot(X,-pit*0.20+2.0); R["neck_02"]=rot(Z,-1.0*np.cos(tau))@rot(X,-pit*0.24); R["head"]=rot(Z,-1.2*np.cos(tau)+0.5*sway(t))@rot(X,-pit*0.56-1.0+lift)@rot(Y,-0.8*sl); age(); hipat=lambda sd: R["pelvis"]@(H("thigh_"+sd)-H("pelvis"))+H("pelvis")+mv
    for sd,sg in(("l",1),("r",-1)):
        R["clavicle_"+sd]=rot(Y,-sg*(0.5+0.8*b+(2.5 if sd=="l" else 0))); k,f,ball,h0=H("calf_"+sd),H("foot_"+sd),H("ball_"+sd),H("thigh_"+sd); p=c if sd=="l" else (c+0.5)%1.0; e_=lambda x: x*x*(3-2*x); toes=11.0 if sd=="l" else 14.0
        if p<STANCE: y=CONTACT-STRIDE*p; z=0.0; up=24.0*e_(np.clip((p-0.40)/(STANCE-0.40),0,1)); tip=-7.0*(1-e_(np.clip(p/0.075,0,1)))
        else:
            u=(p-STANCE)/(1-STANCE); m_=-STRIDE*(1-STANCE); y0,y1=CONTACT-STRIDE*STANCE,CONTACT; y=(2*u**3-3*u*u+1)*y0+(u**3-2*u*u+u)*m_+(-2*u**3+3*u*u)*y1+(u**3-u*u)*m_; z=0.026*np.sin(np.pi*u)**1.2; up=24.0*(1-e_(np.clip(u/0.55,0,1))); tip=-7.0*e_(np.clip((u-0.45)/0.55,0,1))
        turn=rot(Z,sg*toes); off=turn@(f-ball); Fg=turn@rot(X,up+tip) if False else rot(turn@X,up+tip)@turn; heel=np.array([0,0.05,0.0]); ankle=np.array([sg*0.098,-y,f[2]+SOLE]); bl=ankle-off; an=bl+Fg@(f-ball) if up>0 else ankle+(rot(turn@X,tip)-np.eye(3))@(turn@(f-np.array([f[0],f[1]+0.045,0.0]))); an=an+np.array([0,0,z])
        hip=hipat(sd); d=an-hip; l1,l2=np.linalg.norm(k-h0),np.linalg.norm(f-k); D=min(np.linalg.norm(d),l1+l2-0.0015); uu=nz(d); a_=(l1*l1-l2*l2+D*D)/(2*D); q=np.sqrt(max(l1*l1-a_*a_,0)); fw=nz(FR+sg*X*0.13); fw=nz(fw-(fw@uu)*uu); knee=hip+uu*a_+fw*q; hinge=nz(np.cross(fw,uu)); hinge=hinge if hinge[0]>0 else -hinge; x0=np.array([1.0,0,0]); R["thigh_"+sd]=("G",pair(nz(k-h0),x0,nz(knee-hip),hinge)); R["calf_"+sd]=("G",pair(nz(f-k),x0,nz(an-knee),hinge)); R["foot_"+sd]=("G",Fg); R["ball_"+sd]=rot(X,-(up*0.92 if up>0 else 0)); STEPS[sd]=(an,np.linalg.norm(d)/(l1+l2),y)
    return R,mv
STEPS={}
HANDR=(lambda W,F: (lambda T1: (W,F,(lambda P: P if P@(H("index_03_r")-H("index_01_r"))>0 else -P)(np.cross(F,T1)),T1))(nz((H("index_01_r")-H("pinky_01_r"))-((H("index_01_r")-H("pinky_01_r"))@F)*F)))(H("hand_r"),nz(H("middle_01_r")-H("hand_r")))      # his right hand at rest: wrist, along the fingers, out of the palm, to the index finger
def lap(G,T):
    """The plane of the book on his thighs while he sits: its middle, down along the thighs, up from them."""
    a=(G["thigh_l"]@H("thigh_l")+T["thigh_l"]+G["thigh_r"]@H("thigh_r")+T["thigh_r"])/2; k=(G["calf_l"]@H("calf_l")+T["calf_l"]+G["calf_r"]@H("calf_r")+T["calf_r"])/2 if "calf_l" in G else (G["thigh_l"]@H("calf_l")+T["thigh_l"]+G["thigh_r"]@H("calf_r")+T["thigh_r"])/2; dn=nz(k-a); up=nz(np.cross(X,dn)); up=up if up[2]>0 else -up; return a+(k-a)*BOOK["at"]+up*BOOK["lift"],dn,up
LAP=[]
def old_arm(sd,t,S,G,T,reach,kind):
    """-> wrist, elbow, fingers, palm, their bends. Right: the torch in his fist, the forearm forward. Left: at his side, out for balance when he walks, on the book when he sits."""
    r_=sd=="r"; d=lambda v: nz(np.array(v,float)); C,at=G["spine_03"],T["spine_03"]
    if kind=="okafor_sit":
        if not LAP:                                                                               # it lies still: worked out once, from the legs
            g={}; x,_=okafor(0.0); hp=H("thigh_l"); mid=[]
            for q_ in("l","r"): p0=x["pelvis"]@(H("thigh_"+q_)-H("pelvis"))+H("pelvis")+_; mid.append((p0,p0+x["thigh_"+q_][1]@(H("calf_"+q_)-H("thigh_"+q_))))
            a=(mid[0][0]+mid[1][0])/2; k=(mid[0][1]+mid[1][1])/2; dn=nz(k-a); up=nz(np.cross(X,dn)); up=up if up[2]>0 else -up; LAP.extend([a+(k-a)*BOOK["at"]+up*BOOK["lift"],dn,up])
        c_,dn,up=LAP; top=c_+up*(BOOK["size"][2]); lift=0.0016*breath(t); tap=0.0
        if r_: return top+X*(-0.098+0.002*sway(t))-dn*0.105+up*(0.030+lift),d([-0.80,0.50,-0.20]),nz(dn*0.80+X*0.58-up*0.10),nz(-up*0.985-X*0.10),COVER
        return top+X*(0.108)-dn*0.070+up*(0.030+lift),d([0.80,0.50,-0.20]),nz(dn*0.66-X*0.74-up*0.10),nz(-up*0.985+X*0.10),COVER
    if r_:
        w_=np.array([0.004*fid[0](t),0.006*fid[1](t),0.005*fid[2](t)])*(1.0 if kind=="okafor" else 0.6); a=1.6*fid[3](t); dwn=C@d([0.02,-0.330,-0.944]); p_=C@d([0.985,0.02,-0.03]); base=np.array([-0.208,-0.172,0.908]); bob=np.zeros(3)
        if kind=="okafor_walk": c=((t/LEN-0.367)*2)%1.0; bob=np.array([0,0.010*np.cos(2*np.pi*c),0.005*np.cos(4*np.pi*c)])
        return C@(base+w_+bob)+at,d([-0.42,0.90,0.10]),rot(X,a)@dwn,p_,TORCH
    if kind=="okafor_walk":
        c=((t/LEN-0.367)*2)%1.0; sw=np.cos(2*np.pi*(c-0.02)); return S+np.array([0.205,-0.060+0.055*sw,-0.468+0.006*sw]),d([0.55,0.80,-0.10]),d([0.42,-0.42,-0.80]),d([-0.66,0.30,-0.62]),[(14,22,12),(16,25,14),(20,28,16),(25,30,16),(5,8,8)]
    return S+np.array([0.092+0.003*fid[4](t),-0.040+0.008*fid[5](t),-0.542]),d([0.35,0.94,0.0]),d([-0.03,-0.24,-0.97]),d([-0.88,0.46,0.0]),LOOSE
def ease(t,a,b,d=0.6):
    """1 between a and b, 0 outside, with soft ends."""
    f=lambda x: x*x*(3-2*x); return f(np.clip((t-a)/d,0,1))*f(np.clip((b-t)/d,0,1))
SAW=lambda t: ease(t,0.6,6.2,0.35)+ease(t,8.6,14.4,0.35)                                   # two bouts of sawing in the loop, a look about between them
stroke=lambda t: SAW(t)*np.sin(2*np.pi*t*(18/16.0))
def looter(t):
    """The looter's trunk: on his guard with the gun low; the gun up in the air; dragged off; on one knee with a saw."""
    b=breath(t); R={}; sg_=(("l",1),("r",-1))
    if KIND=="looter_limp":
        sw=np.sin(w*t); R["pelvis"]=rot(Y,2.0*sw)@rot(X,-3); R["spine_01"]=rot(X,-4); R["spine_02"]=rot(X,-4)@rot(Y,1.2*sw); R["spine_03"]=rot(X,-3); R["spine_04"]=rot(X,-3); R["spine_05"]=rot(X,-4)@rot(Y,1.5*sw); R["neck_01"]=rot(X,-12)@rot(Y,6*sw); R["neck_02"]=rot(X,-10); R["head"]=rot(Z,24+4*sw)@rot(X,-10)
        for sd,sg in sg_: R["clavicle_"+sd]=rot(Y,-sg*22); R["thigh_"+sd]=rot(Z,sg*(8 if sd=="r" else 26))@rot(Y,-sg*(2 if sd=="r" else 12))@rot(X,(-3 if sd=="r" else -16)+1.5*sw); R["calf_"+sd]=rot(X,5 if sd=="r" else 34); R["foot_"+sd]=rot(X,26)@rot(Z,sg*10)
        return R,np.zeros(3)
    yaw,pit=gaze(t); yaw+=0.7*nod(t); pit+=0.5*sway(t)
    if KIND=="looter_work":
        q=stroke(t); up=1-SAW(t); R["pelvis"]=rot(Z,-10+1.2*q)@rot(X,16-3*up); R["spine_01"]=rot(X,8-2*up); R["spine_02"]=rot(X,9-3*up+0.4*b)@rot(Z,1.0*q); R["spine_03"]=rot(X,8-3*up-0.6*b)@rot(Z,1.2*q); R["spine_04"]=rot(X,6-3*up-1.0*b)@rot(Z,1.4*q); R["spine_05"]=rot(X,6-3*up+0.6*b)@rot(Z,1.0*q)
        yaw=yaw*(0.3+0.7*up)+up*16*np.sin(2*np.pi*t/8.0); R["neck_01"]=rot(Z,yaw*0.24)@rot(X,-2-8*up); R["neck_02"]=rot(Z,yaw*0.24)@rot(X,-2-10*up); R["head"]=rot(Z,yaw*0.5)@rot(X,6-22*up)
        for sd,sg in sg_: R["clavicle_"+sd]=rot(Y,-sg*(2+0.8*b))@rot(Z,sg*(6+(3*q if sd=="r" else 0)))
        return R,np.zeros(3)
    sh=KIND=="looter_shoot"; px=0.006*np.tanh(1.2*shift(t)); mv=np.array([px+(0.012 if sh else 0),0.020+0.003*nod(t),-0.044-0.004*b]); R["pelvis"]=rot(Z,14+0.8*sway(t))@rot(X,5)@rot(Y,3 if sh else 1.0*shift(t)); R["spine_01"]=rot(X,3)@rot(Z,-2); R["spine_02"]=rot(X,3.5+0.4*b)@rot(Z,-2)@rot(Y,-4 if sh else 0); R["spine_03"]=rot(X,1.5-0.9*b)@rot(Z,-2)@rot(Y,-4 if sh else 0); R["spine_04"]=rot(X,1.0-1.4*b)@rot(Z,-2); R["spine_05"]=rot(X,3.0+0.9*b)
    R["neck_01"]=rot(Z,yaw*0.24-2)@rot(X,-pit*0.18+5+(4 if sh else 0)); R["neck_02"]=rot(Z,yaw*0.22-2)@rot(X,-pit*0.22-3); R["head"]=rot(Z,yaw*0.42-3)@rot(X,-pit*0.60-4-0.6*b)@rot(Y,5 if sh else 0)
    for sd,sg in sg_: R["clavicle_"+sd]=rot(Y,-sg*(5.0+1.2*b+(16 if sh and sd=="r" else 0)))
    return R,mv
GRIP=[(-15,2,1),(50,74,34),(54,78,36),(57,78,36),(0.80,0.56,0.10,6,8)]; OPEN=[(4,8,6),(3,7,5),(5,9,6),(8,12,8),(2,4,4)]; HOLD_=[(46,58,30),(50,62,32),(54,64,32),(56,64,32),(26,30,22)]; SLACK=[(18,26,14),(22,30,16),(26,34,18),(30,36,18),(6,10,10)]
def work():
    """Where pipe and saw are while he kneels: the pipe lies over his left knee, the saw crosses it. The wrists follow from that."""
    cut=np.array([-0.030,-0.600,0.606]); held=np.array([0.225,-0.500,0.590]); pipe=nz(cut-held); along=nz(np.array([0.42,-0.88,-0.17])); up=nz(np.array([0,0,1.0])-along[2]*along); pr=nz(np.cross(up,along)); pr=pr if pr[0]>0 else -pr
    fl=np.array([0.20,-0.72,-0.66]); fl=nz(fl-(fl@pipe)*pipe); pl=nz(np.cross(fl,pipe)); pl=pl if pl[2]<0 else -pl
    return dict(cut=cut,held=held,pipe=pipe,along=along,up=up,pr=pr,fl=fl,pl=pl,grip=cut-along*0.205+up*0.030,wr=cut-along*0.205+up*0.030-along*0.078-pr*0.028,wl=held-fl*0.078-pl*0.028)
def loot_arm(sd,t,S,G,T,reach):
    """-> where the wrist goes, which way the elbow points, where fingers and palm look, how far the fingers are bent (index to little finger, thumb)."""
    C,at=G["spine_04"],T["spine_04"]; own=lambda p: C@np.array(p)+at; d=lambda v: C@nz(np.array(v,float)); right=sd=="r"
    if KIND=="looter_limp": sg=-1 if right else 1; sw=np.sin(w*t+(0.8 if right else 0)); return S+nz(np.array([sg*(0.30 if right else 0.52)+0.05*sw,0.20,0.95]))*reach*(0.97 if right else 0.93),np.array([sg*0.9,0.45,0]),nz(np.array([sg*0.10+0.10*sw,0.30,0.95])),nz(np.array([-sg*0.25,-0.95,0.25])),SLACK
    if KIND=="looter_work":
        w_=work(); q=stroke(t); up=1-SAW(t)
        if right: return w_["wr"]+w_["along"]*0.095*q+np.array([0,0,0.012*up]),np.array([-0.55,0.82,0.05]),w_["along"],w_["pr"],HOLD_
        return w_["wl"],np.array([0.85,0.45,-0.20]),w_["fl"],w_["pl"],HOLD_
    if right:
        if KIND=="looter_shoot": return S+nz(np.array([-0.10,-0.10+0.01*sway(t),0.985]))*reach*0.985,np.array([-0.85,0.40,0.0]),nz(np.array([0.04,-0.10,0.99])),nz(np.array([0.92,-0.38,0.0])),GRIP
        return own([-0.215+0.004*fid[0](t),-0.185+0.006*fid[1](t),0.995+0.005*fid[2](t)]),np.array([-0.55,0.80,-0.10]),d([0.12,-0.60+0.02*fid[3](t),-0.79]),d([0.96,0.06,0.14]),GRIP
    u=0.15 if KIND=="looter_shoot" else ease(t,1.2,6.8,0.7)+0.85*ease(t,10.2,14.0,0.7); lo,hi=own([0.285,-0.060,0.960]),own([0.205+0.006*fid[4](t),-0.425+0.010*fid[5](t),1.320+0.010*fid[6](t)]); F0_,F1_=d([-0.10,-0.35,-0.93]),d([-0.06,-0.30,0.95]); P0_,P1_=d([-0.92,0.30,0.0]),d([-0.10,-0.95,-0.28]); mid=np.sin(np.pi*min(u,1)); fi=[tuple(a*(1-u)+b_*u for a,b_ in zip(x,y)) for x,y in zip(SLACK,OPEN)]
    return lo*(1-u)+hi*u+C@np.array([0.05,-0.05,0])*mid,np.array([0.70,0.55,-0.35]),nz(F0_*(1-u)+F1_*u+d([0.1,-0.9,0])*mid*0.7),nz(P0_*(1-u)+P1_*u),fi
def hang(sd,sg,t,G,r0,r1,hinge0,F0,P0,j):
    """An arm that hangs, a little bent, the palm to the thigh."""
    ab=(16.5 if KIND=="officer" else 15.0)+0.7*fid[j](t)+0.5*breath(t); fwd=(-2.0 if sd=="l" else 4.0)+1.2*fid[2+j](t); dn=nz(np.array([sg*np.sin(np.radians(ab)),-np.sin(np.radians(fwd)),-np.cos(np.radians(ab))])); C=G["spine_05"]; dn=nz(0.5*dn+0.5*(C@dn)); hg=nz(np.cross(dn,nz(FR+np.array([-sg*0.30,0,0])))); fl=25+3.0*fid[4+j](t); fo=rot(hg,fl)@dn; g1=pair(r0,hinge0,dn,hg); g2=pair(r1,hinge0,fo,hg); F1=nz(fo+0.10*FR+np.array([-sg*0.06,0,-0.10])); P1=nz(np.array([-sg*0.86,0.42,0.0])); g3=pair(F0,P0,F1,P1); return g1,g2,g3,LOOSE
NODS=dict(carrick=((2.3,5.5),(2.95,4.0),(8.1,4.5),(12.6,5.5),(13.2,3.5)),carrick_talk=((1.7,4.0),(4.4,3.5),(7.6,5.0),(10.6,3.5))).get(KIND,())
FOLD_R=[(26,34,20),(30,40,22),(34,44,24),(36,46,24),(0.86,0.30,0.42,10,14)]; FOLD_L=[(20,26,14),(24,32,16),(28,38,18),(32,42,20),(0.88,0.16,0.46,8,12)]; PALM=[(3,7,5),(5,10,6),(9,14,8),(13,18,10),(0.62,0.14,0.78,4,6)]; BOARD=[(24,40,24),(28,46,26),(30,48,26),(32,48,26),(0.70,0.10,0.72,6,10)]; PENS=[(34,44,26),(40,52,28),(44,56,30),(46,56,30),(0.74,0.50,0.40,12,16)]
def between(a,b,u):
    """Part of the way from one turn to another."""
    D=a.T@b; w_=np.arccos(np.clip((np.trace(D)-1)/2,-1,1)); return a if w_<1e-6 else a@rot([D[2,1]-D[1,2],D[0,2]-D[2,0],D[1,0]-D[0,1]],np.degrees(w_)*u)
REC=recorded(os.environ.get("WALK","/tmp/priya/walk/AS_TD_Priya_Walk.fbx")) if STRIDES else []
def strides(t):
    """Priya walking: hips and legs as they were recorded, the trunk calmer because of the rucksack on it, the head quiet, the thumbs behind the straps."""
    f=(t*FPS)%N; i=int(np.floor(f+1e-6)); g,p=REC[i]; R={}; rel=lambda n: g[PA[n]].T@g[n] if PA[n] in g else g[n]; R["pelvis"]=between(np.eye(3),g["pelvis"],0.90)
    for n in("spine_01","spine_02","spine_03","spine_04","spine_05"): R[n]=between(np.eye(3),rel(n),0.62)
    for n,d in(("spine_01",1.6),("spine_02",1.8),("spine_03",1.2),("spine_05",-0.5)): R[n]=rot(X,d)@R[n]
    trunk=R["pelvis"]@R["spine_01"]@R["spine_02"]@R["spine_03"]@R["spine_04"]@R["spine_05"]; level=between(trunk.T,np.eye(3),0.12)
    R["neck_01"]=between(np.eye(3),level,0.30); R["neck_02"]=between(np.eye(3),R["neck_01"].T@level,0.35); R["head"]=rot(X,2.5+0.7*np.sin(4*np.pi*t/LEN+0.6))@(R["neck_02"].T@R["neck_01"].T@level)
    for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*2.6)@rot(Z,-sg*2.5+1.5*np.sin(2*np.pi*t/(LEN/2)))
    for sd in "lr":
        for n in("thigh_","calf_","foot_","ball_"): R[n+sd]=("G",g[n+sd])
    return R,p-H("pelvis")+np.array([0,0,SOLE])
def suited(t):
    """Owen Carrick (and the man from the council, who has none of it): upright, open, easy, the weight on his left leg; he looks at whoever is there, his head a little to
    one side, and nods as if he had been waiting to hear just that."""
    R,mv=pose(t); b=breath(t); tired=KIND=="lyle"; on=lambda n,g: R.__setitem__(n,g@R.get(n,np.eye(3)))
    if PRIYA:                                                                              # the rucksack pulls her shoulders back, she leans against it; her head is never tired of looking
        for n,d in(("spine_01",1.0),("spine_02",1.5),("spine_03",1.2),("spine_04",0.8),("spine_05",-0.8),("neck_01",2.0),("neck_02",0.5),("head",-4.0)): on(n,rot(X,d))
        on("head",rot(Y,-2.0+1.1*sway(t))); on("spine_04",rot(Z,0.9*shift(t)))
        for sd,sg in(("l",1),("r",-1)): on("clavicle_"+sd,rot(Y,-sg*(2.0+0.7*b))@rot(Z,-sg*2.5))
        return R,mv+np.array([0.0,0.004,SOLE+0.012])
    if KIND in("hana","hana_mic"):                                                         # on her feet since five: with the microphone she stands straight, for that she is paid; without it the shoulders come down
        up_=KIND=="hana_mic"
        for n,d in(("spine_01",0.5),("spine_02",0.5 if up_ else 1.2),("spine_03",-1.0 if up_ else 1.5),("spine_04",-1.5 if up_ else 1.8),("spine_05",-0.5 if up_ else 1.6),("neck_01",2.0 if up_ else 3.4),("neck_02",0.4),("head",-2.2 if up_ else -5.4)): on(n,rot(X,d))
        on("head",rot(Y,(1.6 if up_ else -2.6)+0.7*sway(t))@rot(X,0.8*nod(t) if up_ else 0.0)); on("neck_02",rot(Y,-0.6)); on("spine_04",rot(Z,1.0*shift(t)))
        for sd,sg in(("l",1),("r",-1)): on("clavicle_"+sd,rot(Y,-sg*((0.8 if up_ else -1.6)+0.6*b))@rot(Z,sg*(0.0 if up_ else 2.0)))
        return R,mv+np.array([0.0,0.0,SOLE+0.013])
    if KIND=="lena":                                                                       # eighteen months of cold and of carrying: the upper back a little round, the shoulders drawn up and forward, the chin out
        for n,d in(("spine_01",0.5),("spine_02",1.0),("spine_03",2.0),("spine_04",3.0),("spine_05",3.0),("neck_01",5.0),("neck_02",1.0),("head",-7.5)): on(n,rot(X,d))
        on("head",rot(Y,-2.4+0.6*sway(t))); on("neck_02",rot(Y,-0.8))
        for sd,sg in(("l",1),("r",-1)): on("clavicle_"+sd,rot(Y,-sg*(3.2+0.6*b))@rot(Z,sg*5.0))
        return R,mv+np.array([0.0,0.0,SOLE+0.013])
    n_=sum(a*np.sin(np.pi*np.clip((t-t0)/0.62,0,1))**2 for t0,a in NODS)
    if tired:
        for n,d in(("spine_02",2.0),("spine_03",3.0),("spine_04",4.0),("spine_05",4.0),("neck_01",6.0),("neck_02",1.0),("head",-9.0)): on(n,rot(X,d))
        for sd,sg in(("l",1),("r",-1)): on("clavicle_"+sd,rot(Y,sg*4.0)@rot(Z,sg*4.0))
    else:
        for n,d in(("spine_03",-1.5),("spine_04",-2.0),("spine_05",-1.0),("neck_01",2.5+0.20*n_),("neck_02",-0.5+0.25*n_),("head",0.5+0.55*n_)): on(n,rot(X,d))
        on("head",rot(Y,3.4+0.5*sway(t))); on("neck_02",rot(Y,1.2)); on("spine_05",rot(X,0.15*n_))
    return R,mv+np.array([0.0,0.0,SOLE+(0.011 if tired else 0.013)])
HOOK=[(26,46,26),(30,52,28),(34,56,30),(38,58,30),(0.80,0.55,0.24,4,10)]; FLAT=[(4,6,4),(5,8,5),(7,10,6),(10,14,8),(0.72,0.10,0.68,4,6)]; STRATA=[(1.0,1.9,(-0.035,-0.335,1.265),(0.12,-0.98,0.02),-4),(1.9,3.3,(-0.270,-0.300,1.262),(-0.16,-0.98,0.02),-4),(3.3,3.9,(-0.262,-0.312,1.205),(-0.12,-0.98,0.0),-2),(3.9,5.2,(-0.030,-0.345,1.212),(0.16,-0.98,0.0),-2),(5.2,5.8,(-0.036,-0.352,1.148),(0.14,-0.98,-0.06),4),(5.8,7.4,(-0.275,-0.310,1.122),(-0.16,-0.97,-0.12),12),(7.4,8.6,(-0.268,-0.318,1.128),(-0.14,-0.97,-0.10),10),(8.6,9.3,(-0.160,-0.360,1.085),(0.0,-0.98,-0.16),4),(9.3,10.6,(-0.160,-0.362,1.090),(0.0,-0.98,-0.14),4)]
def straps(sd,sg,t,C4,a4,d,b):
    """Priya: the thumb behind the strap of her rucksack, the fingers loose in front of it. Talking, her right hand lets go and draws: one layer, the one below it, and
    one that dips and breaks off; the left one comes to show how far down that is."""
    j=0 if sd=="l" else 1; sl=0.0035*fid[2+j](t)+0.0030*b; W=np.array([sg*0.1860,-0.1700,1.1450+sl]); F=np.array([-sg*0.80,-0.20,0.56]); P=np.array([-sg*0.06,0.965,0.26]); q=d([sg*0.60,0.18,-0.78]); fi=HOOK
    if KIND in("priya","priya_walk"): return C4@W+a4,q,C4@d(F),C4@d(P),fi
    if sd=="r":
        u=ease(t,0.55,11.6,0.75); k=[s for s in STRATA if t>=s[0]]; p1,f1,r1=(np.array(STRATA[0][2]),np.array(STRATA[0][3]),STRATA[0][4]) if not k else (np.array(k[-1][2]),np.array(k[-1][3]),k[-1][4])
        if len(k)>1 or k: a_,e_=k[-1][0],k[-1][1]; i=STRATA.index(k[-1]); p0,f0,r0=(np.array(STRATA[i-1][2]),np.array(STRATA[i-1][3]),STRATA[i-1][4]) if i else (p1,f1,r1); v=np.clip((t-a_)/(e_-a_),0,1); v=v*v*v*(10-15*v+6*v*v); p1,f1,r1=p0+(p1-p0)*v,f0+(f1-f0)*v,r0+(r1-r0)*v
        P2=rot(Y,-r1)@np.array([0.10,0.10,-0.99]); wave=0.004*np.sin(2*np.pi*t/0.9); W2=p1+np.array([0,0,wave]); mid=np.sin(np.pi*u); q=nz(q*(1-u)+d([-0.72,0.25,-0.60])*u); f=[tuple(x*(1-u)+y*u for x,y in zip(a,b_)) for a,b_ in zip(fi,FLAT)]
        return C4@(W*(1-u)+W2*u+np.array([-0.03,-0.045,0.0])*mid)+a4,q,C4@d(F*(1-u)+f1*u+np.array([-0.15,-0.5,0.1])*mid*0.5),C4@d(P*(1-u)+P2*u),f
    u=ease(t,5.9,10.9,0.7); W2=np.array([0.120,-0.300,1.040+0.012*np.sin(2*np.pi*(t-6)/2.4)]); F2=np.array([-0.62,-0.77,0.08]); P2=np.array([-0.05,0.12,0.98]); mid=np.sin(np.pi*u); q=nz(q*(1-u)+d([0.74,0.30,-0.58])*u); f=[tuple(x*(1-u)+y*u for x,y in zip(a,b_)) for a,b_ in zip(fi,FLAT)]
    return C4@(W*(1-u)+W2*u+np.array([0.03,-0.05,0.0])*mid)+a4,q,C4@d(F*(1-u)+F2*u+np.array([0.1,-0.5,0.0])*mid*0.5),C4@d(P*(1-u)+P2*u),f
POUCH=((0.181,-0.078,1.006),(-0.40,-0.03,-0.92),(-0.85,0.50,0.0))                                   # her left wrist by the pocket, where the hand points, where its palm looks (spine_01 at rest)
TRUNK=["pelvis","spine_01","spine_02","spine_03","spine_04","spine_05","neck_01","neck_02","head"]
def trunk(R,mv):
    """Where the turns R put the trunk's bones: their turns and moves in the world."""
    G,T={},{}
    for n in TRUNK: p=PA[n]; g=(G[p] if n!="pelvis" else np.eye(3))@R[n]; h=H(n)+mv if n=="pelvis" else G[p]@H(n)+T[p]; G[n]=g; T[n]=h-g@H(n)
    return G,T
def hold_head(R,want):
    """Neck and head so that the head looks as asked for in the world, whatever the trunk does."""
    g=np.eye(3)
    for n in TRUNK[:6]: g=g@R[n]
    D=g.T@want; R["neck_01"]=between(np.eye(3),D,0.30); D=R["neck_01"].T@D; R["neck_02"]=between(np.eye(3),D,0.42); R["head"]=R["neck_02"].T@D
EYEPIECE=np.array([0.0,-0.450,1.420]); EYE_R=np.array([-0.0296,-0.0710,1.5501]); WHEEL_AT=EYEPIECE+np.array([-0.048,-0.095,-0.044]); writes=lambda t: ease(t,4.0,8.6,0.95)                                   # when she has lifted her head and writes
BOOK_AT=(np.array([0.070,-0.262,1.062]),np.array([0.10,0.62,0.78])); BOOK_UP=(np.array([0.036,-0.318,1.118]),np.array([0.02,0.52,0.85])); BENT=[1.0,0.0,0.0]
def book(t,G,T):
    """The notebook: its middle, the way out of its page, the way along its lines. It leans against her, and comes up a little when she writes."""
    u=writes(t); C,at=G["pelvis"],T["pelvis"]; c=C@(BOOK_AT[0]*(1-u)+BOOK_UP[0]*u)+at; n=C@nz(BOOK_AT[1]*(1-u)+BOOK_UP[1]*u); x=nz(-X+(X@n)*n); return c,n,x
def levelling(t):
    """Priya at the level: bent from the hips, her eye still at the eyepiece while she breathes; then half up again, looking down at what she writes."""
    b=breath(t); u=writes(t)
    def at(k,px,py):
        R={}; R["pelvis"]=rot(Z,-3.0)@rot(Y,0.5*sway(t))@rot(X,10.0*k); R["spine_01"]=rot(X,3.0*k); R["spine_02"]=rot(X,5.5*k)@rot(Y,-0.3*sway(t)); R["spine_03"]=rot(X,5.5*k-0.6*b); R["spine_04"]=rot(X,4.0*k-0.8*b)@rot(Z,2.0*u); R["spine_05"]=rot(X,2.0*k+0.6*b)@rot(Z,2.0*u)
        mv=np.array([px,py,SOLE-0.078+0.040*u]); hold_head(R,rot(X,2.0)); return R,mv
    k,px,py=BENT
    for _ in range(14):                                                                   # the bend, and where the hips go, that bring the eye to the glass
        R,mv=at(k,px,py); G,T=trunk(R,mv); e=G["head"]@EYE_R+T["head"]-(EYEPIECE+np.array([0,0.032,0.0])); k+=e[2]*3.2; px-=e[0]; py-=e[1]-e[2]*0.9
        if np.abs(e).max()<2e-4: break
    BENT[:]=[k,px,py]; R,mv=at(k*(1-0.66*u),px*(1-0.6*u),py*(1-0.9*u)-0.012*u); q=np.clip((t-5.0)/3.4,0,1)
    if u>0: hold_head(R,rot(Z,(9.0-5.0*q)*u)@rot(X,2.0*(1-u)+47.0*u))
    for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*(1.5+0.8*b))@rot(Z,sg*(3.0 if sd=="l" else 7.0*(1-u)+4.0*u))
    return R,mv
def rest_hand(sd):
    """A hand at rest: along its fingers, out of its palm, towards its index finger."""
    F0=nz(H("middle_01_"+sd)-H("hand_"+sd)); T0=H("index_01_"+sd)-H("pinky_01_"+sd); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); return F0,(P0 if P0@(H("index_03_"+sd)-H("index_01_"+sd))>0 else -P0),T0
def tips(sd,F,P,fing):
    """From the wrist to the tips of index finger and thumb, for a hand that points and looks like this and has its fingers bent like that."""
    F0,P0,T0=rest_hand(sd); g=pair(F0,P0,F,P); ax=np.cross(F0,P0); out=[]
    for k,b_ in(("index",fing[0]),("thumb",fing[4])):
        rs=[rot(ax,a) for a in b_[:3]]
        if k=="thumb": D0=nz(H("thumb_03_"+sd)-H("thumb_01_"+sd)); D1=nz(F0*b_[0]+P0*b_[1]+T0*b_[2]); a=np.cross(D0,D1); r1=rot(a,np.degrees(np.arctan2(np.linalg.norm(a),D0@D1))); a=np.cross(D1,F0); rs=[r1,rot(r1.T@a,b_[3]),rot(r1.T@a,b_[4])]
        p=g@(H(k+"_01_"+sd)-H("hand_"+sd)); q=g
        for i in range(3): q=q@rs[i]; a_=H("%s_%02d_%s"%(k,i+1,sd)); e_=H("%s_%02d_%s"%(k,i+2,sd)) if i<2 else a_+nz(a_-H("%s_02_%s"%(k,sd)))*0.024; p=p+q@(e_-a_)
        out.append(p)
    return out
TURN=[(30,46,24),(37,52,28),(45,57,32),(51,60,34),(0.86,0.60,0.24,6,8)]; PENCIL=[(40,50,22),(48,56,28),(60,64,34),(66,66,36),(0.72,0.95,0.15,12,16)]; TRAY=[(-5,3,2),(-5,3,2),(-4,4,3),(-2,5,4),(0.42,0.80,0.43,8,16)]
def at_level(sd,t,G,T,d):
    """Right: thumb and finger at the fine screw on the right side of SM_Below22_Level (its focus wheel is on the left one); then the pencil on the page. Left: the notebook on palm and fingers, the thumb over its edge."""
    u=writes(t); c,n,x=book(t,G,T)
    if sd=="l": F=nz(x+0.30*np.cross(n,x)*(-1 if np.cross(n,x)[1]>0 else 1)); return c-F*0.106-n*0.040,d([0.66,0.62,-0.42]),nz(F-0.05*n),n,TRAY
    roll=9.0*np.sin(2*np.pi*3*t/LEN)*ease((t+LEN/2)%LEN,LEN/2-1.2,LEN/2+3.8,0.6); F1=rot(X,-roll)@d([0.62,-0.66,0.42]); P1=rot(X,-roll)@d([0.70,0.62,-0.10]); P1=nz(P1-(P1@F1)*F1); a,b_=tips("r",F1,P1,TURN); W1=WHEEL_AT-(a+b_)/2
    down=np.cross(n,x); down=down if down[1]>0 else -down; q=np.clip((t-5.0)/3.4,0,1); pen=c+x*(-0.030+0.040*q+0.0030*np.sin(2*np.pi*2.6*t)*ease(t,5.0,8.4,0.3))+down*(-0.020+0.0040*np.sin(2*np.pi*3.3*t+1)*ease(t,5.0,8.4,0.3))+n*0.010
    F2=nz(-0.78*down-0.42*x-0.46*n); P2=nz(-0.84*x-0.42*n+0.26*down); P2=nz(P2-(P2@F2)*F2); a,b_=tips("r",F2,P2,PENCIL); W2=pen+n*0.034-(a+b_)/2; m=np.sin(np.pi*u); fi=[tuple(p*(1-u)+q_*u for p,q_ in zip(i,j)) for i,j in zip(TURN,PENCIL)]
    return W1*(1-u)+W2*u+np.array([-0.055,0.030,0.0])*m,nz(d([-0.62,0.30,-0.72])*(1-u)+d([-0.72,0.45,-0.52])*u),nz(F1*(1-u)+F2*u),nz(P1*(1-u)+P2*u),fi
HIPZ=0.072; FEET["priya_sit"]=dict(l=(0.096,-0.432,7,0.05),r=(-0.092,-0.410,9,0.08)); MUG=[(30,42,26),(33,45,27),(36,47,28),(39,49,28),(0.55,0.78,0.30,12,16)]; SHIN=[(22,28,16),(25,31,17),(28,34,18),(32,37,19),(0.74,0.34,0.58,8,10)]
def ground(t):
    """On a mat, the knees up: the hips rolled back, the back round, the arms round the knees; she looks about without hurry."""
    b=breath(t); yaw,pit=gaze(t); yaw+=0.8*nod(t); pit+=0.6*sway(t); R={}; R["pelvis"]=rot(Z,1.5)@rot(X,-21.0)@rot(Y,0.4*sway(t)); hips=(H("thigh_l")+H("thigh_r"))/2; want=np.array([0.002*sway(t),0.020,HIPZ]); mv=want-(R["pelvis"]@(hips-H("pelvis"))+H("pelvis"))
    R["spine_01"]=rot(X,10.0); R["spine_02"]=rot(X,13.0+0.5*b); R["spine_03"]=rot(X,13.0-0.7*b)@rot(Z,yaw*0.03); R["spine_04"]=rot(X,11.0-1.1*b)@rot(Z,yaw*0.05); R["spine_05"]=rot(X,8.0+0.7*b)@rot(Z,yaw*0.07); hold_head(R,rot(Z,yaw)@rot(X,-pit))
    for sd,sg in(("l",1),("r",-1)):
        R["clavicle_"+sd]=rot(Y,-sg*(2.0+0.9*b))@rot(Z,sg*13.0); g1,g2,g3=leg(sd,sg,R["pelvis"]@(H("thigh_"+sd)-H("pelvis"))+H("pelvis")+mv); R["thigh_"+sd]=("G",g1); R["calf_"+sd]=("G",g2); R["foot_"+sd]=("G",g3)
    return R,mv
def round_knees(sd,t,G,T,d,b):
    """Left: round both shins, the hand on the right one. Right: over her right knee, a mug in it, 84 mm across, upright."""
    if sd=="l": return np.array([0.034+0.001*sway(t),-0.398-0.002*b,0.322]),d([0.86,-0.30,0.12]),d([-0.97,0.10,-0.10]),d([0.08,0.98,0.06]),SHIN
    return np.array([-0.178,-0.338-0.002*b,0.476+0.003*fid[1](t)]),d([-0.88,0.10,-0.40]),d([0.60,-0.79,0.03]),d([0.79,0.60,0.0]),MUG
THEO_AT={}                                                                                 # where his left thigh is: the hand on it is worked out before the leg
FEET["theo_wall"]=dict(r=(-0.330,-0.505,34,1.15)); FEET["theo_crutches"]=dict(r=(-0.108,-0.010,9,0.05))
FIST=[(56,68,38),(58,72,40),(60,74,40),(62,76,40),(0.42,0.80,0.36,20,24)]; ROPE=[(66,84,46),(68,86,46),(70,88,46),(72,88,46),(0.56,0.80,0.20,26,34)]; SOFT=[(14,22,12),(17,26,14),(21,31,16),(26,35,18),(0.80,0.20,0.52,8,12)]; OVER=[(24,34,18),(27,38,20),(31,41,22),(36,44,24),(0.86,0.22,0.36,10,14)]
CRUTCH=dict(tip=np.array([0.335,-0.265,0.0]),grip=np.array([0.268,-0.150,0.800]))              # his left one; the right one is its mirror image
def stiff(sd,u,fw,plantar=8.0,bend=3.0):
    """A leg in a brace: u from the hip to the heel, fw where knee and toes look."""
    h0,k,f=H("thigh_"+sd),H("calf_"+sd),H("foot_"+sd); r0,r1=nz(k-h0),nz(f-k); u=nz(np.asarray(u,float)); fw=np.asarray(fw,float); fw=nz(fw-(fw@u)*u); hi=nz(np.cross(fw,u)); hi=hi if np.cross(hi,u)@fw<0 else -hi; x0=np.array([1.0,0,0]); a=rot(hi,-bend/2); b_=rot(hi,bend/2)
    if (nz(a@u)@fw)<0: a,b_=b_,a
    return pair(r0,x0,a@u,hi),pair(r1,x0,b_@u,hi),pair(r1,x0,u,hi)@rot(X,plantar)
def theo(t):
    """An old caver, heavy, five weeks out of hospital."""
    b=breath(t); yaw,pit=gaze(t); yaw+=0.8*nod(t); pit+=0.6*sway(t); R={}; hipm=(H("thigh_l")+H("thigh_r"))/2; way=KIND.split("_",1)[1]; hip=lambda sd,mv: R["pelvis"]@(H("thigh_"+sd)-H("pelvis"))+H("pelvis")+mv
    put=lambda want: np.asarray(want,float)-(R["pelvis"]@(hipm-H("pelvis"))+H("pelvis"))
    if way=="wall":                                                                      # the hips a hand away from the wall, the shoulders at it, the chest sunk
        R["pelvis"]=rot(X,-25.0)@rot(Y,-1.2); mv=put((0.003*sway(t),0.0,0.122)); R["spine_01"]=rot(X,8.0); R["spine_02"]=rot(X,7.0+0.5*b)@rot(Y,0.8); R["spine_03"]=rot(X,4.0-0.8*b)@rot(Z,yaw*0.03); R["spine_04"]=rot(X,3.0-1.4*b)@rot(Z,yaw*0.05); R["spine_05"]=rot(X,2.0+0.9*b)@rot(Z,yaw*0.07); hold_head(R,rot(Z,yaw)@rot(X,-pit)@rot(Y,-2.0+0.6*sway(t)))
        g=stiff("l",(0.095,-0.995,-0.030),(0.30,0.0,1.0),16.0); g2=leg("r",-1,hip("r",mv)); shrug=4.0
    elif way=="crutches":                                                                 # the weight on the right leg and on both hands, the left foot only stands there; he looks where he will put them next
        R["pelvis"]=rot(Z,-1.5)@rot(X,7.0+0.3*sway(t))@rot(Y,-1.6); mv=put((-0.022+0.003*sway(t),0.030,H("thigh_l")[2]+SOLE-0.024-0.003*b)); R["spine_01"]=rot(X,2.5)@rot(Y,0.6); R["spine_02"]=rot(X,3.0+0.4*b)@rot(Y,0.6); R["spine_03"]=rot(X,3.5-0.8*b)@rot(Z,yaw*0.03); R["spine_04"]=rot(X,3.0-1.5*b)@rot(Z,yaw*0.05); R["spine_05"]=rot(X,2.0+0.8*b)@rot(Z,yaw*0.07); hold_head(R,rot(Z,yaw)@rot(X,-pit)@rot(Y,1.5+0.5*sway(t)))
        a=hip("l",mv); L=np.linalg.norm(H("calf_l")-H("thigh_l"))+np.linalg.norm(H("foot_l")-H("calf_l")); dz=a[2]-(H("foot_l")[2]+SOLE+0.004); u=np.array([0.040,-np.sqrt(max((L*0.9993)**2-dz*dz-0.040**2,0)),-dz]); g=stiff("l",u,(0.20,-1.0,0.0),np.degrees(np.arctan2(-u[1],dz))); g2=leg("r",-1,hip("r",mv)); shrug=9.0+2.0*b
    elif way=="hang":                                                                     # the ring holds him in front of the belly: he leans back from it, the legs hang, he turns a little and comes back
        turn=5.0*np.sin(w*t)+1.5*np.sin(2*w*t+0.7); tip=HANG[0]+0.8*np.sin(w*t+1.1); R["pelvis"]=rot(Z,turn)@rot(X,-tip)@rot(Y,-1.5+0.8*np.sin(w*t+2.0)); mv=np.asarray(RING)-(R["pelvis"]@(np.asarray(RING_REST)-H("pelvis"))+H("pelvis")); R["spine_01"]=rot(X,5.0); R["spine_02"]=rot(X,6.0+0.5*b); R["spine_03"]=rot(X,5.0-0.9*b); R["spine_04"]=rot(X,4.0-1.5*b)@rot(Z,-4.0); R["spine_05"]=rot(X,3.0+0.9*b)@rot(Z,-3.0); hold_head(R,rot(Z,turn+yaw)@rot(X,-pit-3.0)@rot(Y,2.0+0.6*sway(t)))
        Q=rot(Z,turn); g=stiff("l",Q@np.array([0.13,-0.66,-0.74]),Q@np.array([0.25,-0.70,0.65]),26.0); k=5.0*np.sin(w*t+0.6); th=nz(Q@rot(X,k*0.35)@np.array([-0.16,-0.72,-0.68])); sh=nz(Q@rot(X,k)@np.array([-0.06,-0.10,-0.99])); h0,kn,f=H("thigh_r"),H("calf_r"),H("foot_r"); hi=nz(np.cross(sh,th)); hi=hi if hi[0]>0 else -hi; x0=np.array([1.0,0,0]); g2=(pair(nz(kn-h0),x0,th,hi),pair(nz(f-kn),x0,sh,hi),pair(nz(f-kn),x0,sh,hi)@rot(X,24.0+3.0*np.sin(w*t+1.4))); shrug=3.0
        if RIGGER: k=6.0*np.sin(w*t+2.3); th=nz(Q@rot(X,k*0.35)@np.array([0.20,-0.80,-0.56])); sh=nz(Q@rot(X,k)@np.array([0.05,0.06,-1.0])); h0,kn,f=H("thigh_l"),H("calf_l"),H("foot_l"); hi=nz(np.cross(sh,th)); hi=hi if hi[0]>0 else -hi; g=(pair(nz(kn-h0),x0,th,hi),pair(nz(f-kn),x0,sh,hi),pair(nz(f-kn),x0,sh,hi)@rot(X,20.0+4.0*np.sin(w*t+0.3)))      # both his legs do what they like
    else:                                                                                 # on his back; helmet, shoulders and heels carry him, the head lies as high as the helmet is thick
        R["pelvis"]=rot(X,-90.0)@rot(X,-2.0)@rot(Y,0.4*sway(t)); mv=put((0.0,0.0,LIE[0])); R["spine_01"]=rot(X,0.5); R["spine_02"]=rot(X,LIE[2]-0.35*b); R["spine_03"]=rot(X,LIE[2]-0.75*b); R["spine_04"]=rot(X,LIE[2]-0.40*b); R["spine_05"]=rot(X,LIE[2]+2.65*b); hold_head(R,rot(X,-90.0+LIE[1]-0.35*pit)@rot(Y,-0.9*yaw))
        g=stiff("l",(0.17,-0.985,-0.090),(0.42,0.0,1.0),24.0); h0,kn,f=H("thigh_r"),H("calf_r"),H("foot_r"); th=nz(np.array([-0.30,-0.93,0.115])); sh=nz(np.array([-0.16,-0.97,-0.225])); fw=np.array([-0.55,0.0,1.0]); hi=nz(np.cross(fw,th)); hi=hi if hi[0]>0 else -hi; x0=np.array([1.0,0,0]); g2=(pair(nz(kn-h0),x0,th,hi),pair(nz(f-kn),x0,sh,nz(hi-(hi@sh)*sh)),pair(nz(f-kn),x0,sh,nz(hi-(hi@sh)*sh))@rot(X,26.0)); shrug=2.0
    THEO_AT["thigh"]=(hip("l",mv),hip("l",mv)+g[0]@(H("calf_l")-H("thigh_l"))); THEO_AT["knee"]=hip("r",mv)+g2[0]@(H("calf_r")-H("thigh_r"))
    for sd,g_ in(("l",g),("r",g2)): R["thigh_"+sd]=("G",g_[0]); R["calf_"+sd]=("G",g_[1]); R["foot_"+sd]=("G",g_[2])
    for sd,sg in(("l",1),("r",-1)): R["clavicle_"+sd]=rot(Y,-sg*(shrug+0.8*b))@rot(Z,sg*(3.0 if way!="lie" else -4.0))
    if way=="hang": R["clavicle_r"]=rot(Y,16.0+1.0*b)@rot(Z,-10.0)
    return R,mv
RING_REST,RING,HANG=((0.0,-0.264,0.980),(0.0,-0.264,1.080),[27.0]) if not RIGGER else ((0.0,-0.196,1.072),(0.0,-0.196,1.190),[21.0]); LIE=[0.168,10.0,0.0]
def theo_arm(sd,t,S,G,T):
    r_=sd=="r"; sg=-1 if r_ else 1; d=lambda v: nz(np.array(v,float)); b=breath(t); way=KIND.split("_",1)[1]; C4,a4=G["spine_04"],T["spine_04"]
    if way=="wall":
        if r_: kn=THEO_AT["knee"]; return kn+np.array([0.045,-0.055+0.002*sway(t),0.098+0.002*b]),d([-0.82,0.38,-0.42]),d([0.30,-0.72,-0.62]),d([0.06,0.62,-0.78]),SOFT      # over the raised knee, which has fallen outwards
        return np.array([0.190,-0.110,0.262+0.002*b]),d([0.86,0.42,-0.20]),d([-0.20,-0.975,-0.10]),d([-0.10,-0.08,-0.99]),OVER                       # on the good part of the bad leg
    if way=="crutches":
        c=CRUTCH["grip"]*[sg,1,1]; F=d([sg*0.72,-0.10,-0.69]); P=d([-sg*0.69,0.04,-0.72]); return c-F*0.074-P*0.031,d([sg*0.34,0.94,0.0]),F,P,FIST
    if way=="hang":
        Q=G["pelvis"]
        if r_: h=np.asarray(RING)+np.array([-0.004,0.0,0.405]); F=d([0.50,-0.80,0.32]); P=d([0.84,0.52,0.02]); P=nz(P-(P@F)*F); return h-F*0.078-P*0.030,d([-0.78,0.10,-0.62]),F,P,ROPE          # round the rope, above the ring
        hp,kn=THEO_AT["thigh"]; u=nz(kn-hp); up=nz(np.array([0,0,1.0])-u[2]*u); return hp+u*0.105+up*0.128+np.array([0.030,0,0.002*b]),d([0.84,0.50,-0.16]),nz(u-0.10*up+np.array([-0.16,0,0])),nz(-up),OVER      # the other one on his thigh
    a=np.radians(68.0 if r_ else 74.0); dr=np.array([sg*np.sin(a),-np.cos(a),0.0]); W=S+dr*0.520; W[2]=0.045; return W,d([sg*0.2,0.6,-0.8]),nz(dr+np.array([0,0.10 if r_ else -0.12,-0.02])),d([sg*0.05,0.10 if r_ else -0.05,1.0]),SOFT                        # palms up
# ---- under water
def tide(*keys):
    """Values round the loop: keys (part of the loop, value); it never swings past them and ends where it began."""
    from scipy.interpolate import PchipInterpolator
    k=np.array([a for a,_ in keys],float); v=np.array([np.atleast_1d(b) for _,b in keys],float); f=PchipInterpolator(np.concatenate([k-1,k,k+1]),np.concatenate([v,v,v]),axis=0); return lambda t: f((t/LEN)%1.0)
WET={}                                                                                     # what the arms have to know: head, chest and knee, before they are reached
def free_leg(sd,hip,ankle,knee_,toe,sole,flap=0.0):
    """Hip given, the ankle from there, where the knee looks, where the toes point and where the sole looks: for a left leg, the right one is its mirror image."""
    m=np.array([1.0 if sd=="l" else -1.0,1,1]); h0,k,f=H("thigh_"+sd),H("calf_"+sd),H("foot_"+sd); d=np.asarray(ankle)*m; l1,l2=np.linalg.norm(k-h0),np.linalg.norm(f-k); D=min(np.linalg.norm(d),l1+l2-0.002); u=nz(d); a=(l1*l1-l2*l2+D*D)/(2*D); q=np.sqrt(max(l1*l1-a*a,0)); fw=np.asarray(knee_,float)*m; fw=nz(fw-(fw@u)*u); kn=u*a+fw*q; hinge=nz(np.cross(fw,u)); hinge=hinge if hinge[0]>0 else -hinge; x0=np.array([1.0,0,0]); t0=nz((H("ball_"+sd)-f)*[1,1,0])
    return pair(nz(k-h0),x0,nz(kn),hinge),pair(nz(f-k),x0,nz(u*D-kn),hinge),pair(t0,np.array([0,0,-1.0]),nz(np.asarray(toe,float)*m),nz(np.asarray(sole,float)*m)),hip+kn
if KIND=="dive_fins":                                                                      # a slow frog kick: heels to the seat, feet turned out, round and together, and a long glide
    KICK=dict(ankle=tide((0.0,(0.055,0.745,0.205)),(0.16,(0.120,0.610,0.300)),(0.27,(0.205,0.500,0.330)),(0.36,(0.300,0.585,0.270)),(0.44,(0.200,0.730,0.215)),(0.52,(0.070,0.790,0.170)),(0.70,(0.052,0.790,0.172))),knee=tide((0.0,(0.16,0.0,-1.0)),(0.27,(0.62,0.0,-0.80)),(0.40,(0.45,0.0,-0.90)),(0.55,(0.16,0.0,-1.0))),toe=tide((0.0,(0.10,0.975,0.16)),(0.16,(0.38,0.90,0.10)),(0.28,(0.90,0.36,0.10)),(0.37,(0.80,0.58,0.12)),(0.45,(0.34,0.93,0.12)),(0.54,(0.08,0.985,0.12))),sole=tide((0.0,(0.0,-0.16,0.98)),(0.16,(-0.15,0.10,0.97)),(0.28,(-0.30,0.90,0.30)),(0.37,(-0.55,0.72,0.42)),(0.45,(-0.55,0.10,0.83)),(0.54,(0.0,-0.12,0.99))),flap=tide((0.0,0.0),(0.20,-9.0),(0.31,4.0),(0.39,17.0),(0.47,8.0),(0.56,-5.0),(0.70,0.0)),push=tide((0.0,0.0),(0.27,-0.010),(0.42,0.016),(0.60,0.010),(0.85,0.0)),tilt=tide((0.0,0.0),(0.27,1.6),(0.45,-1.4),(0.70,0.0)))
JERK=tide((0.0,0.0),(0.10,0.0),(0.125,1.0),(0.16,-0.25),(0.20,0.85),(0.24,0.0),(0.52,0.0),(0.545,0.9),(0.575,0.1),(0.60,1.0),(0.64,-0.2),(0.665,0.7),(0.72,0.0)) if KIND=="dive_trouble" else (lambda t: np.zeros(1))
def dive(t):
    """Dr Lena Ward in the water: calm, spare of movement, trimmed level."""
    b=breath(t); way=KIND[5:]; R={}; s1=lambda k,p=0.0: np.sin(2*np.pi*k*t/LEN+p); hips=lambda sd,mv: R["pelvis"]@(H("thigh_"+sd)-H("pelvis"))+H("pelvis")+mv; j=float(JERK(t)[0]); level=way in("fins","finsstill","trouble")
    if level:
        tilt=float(KICK["tilt"](t)[0]) if way=="fins" else 0.8*s1(1); roll=dict(fins=1.0*s1(1,0.5),finsstill=1.6*s1(1,0.9),trouble=-7.0-2.0*s1(1)-3.5*j)[way]; R["pelvis"]=rot(X,83.0+tilt-(5.0 if way=="trouble" else 0.0))@rot(Z,roll); arch=dict(fins=(-1.2,-1.2,-1.8,-5.0,-6.0),finsstill=(-1.2,-1.2,-1.8,-5.0,-6.0),trouble=(1.0,1.2,1.4,2.0,2.0))[way]                       # the small of the back stays straight under the set
        for i,n in enumerate(("spine_01","spine_02","spine_03","spine_04","spine_05")): R[n]=rot(X,arch[i]-(0.5*b if i>1 else 0))@(rot(Y,-3.6-0.8*j)@rot(Z,1.4+0.5*j) if way=="trouble" else np.eye(3))
        yaw,pit=dict(fins=(3.0*s1(1,1.0),-27.0+2.0*s1(1,0.4)),finsstill=(9.0*s1(1,-0.6)+3.0*s1(2),-25.0+3.0*s1(1,1.9)),trouble=(47.0+4.0*s1(1)+5.0*j,-52.0+3.0*s1(2)))[way]; hold_head(R,rot(Z,yaw)@rot(X,-pit)@rot(Y,-4.0 if way!="trouble" else 12.0))
    elif way=="facing":
        R["pelvis"]=rot(Z,2.0*s1(1))@rot(X,9.0+1.0*s1(1,1.2))@rot(Y,1.2*s1(1,0.4))
        for i,n in enumerate(("spine_01","spine_02","spine_03","spine_04","spine_05")): R[n]=rot(X,1.6-(0.7*b if i>1 else 0))
        hold_head(R,rot(Z,1.5*s1(1,2.0))@rot(X,2.0+2.2*s1(2,0.3))@rot(Y,-3.0+1.2*s1(1)))
    elif way=="floats":
        R["pelvis"]=rot(Z,2.5*s1(1))@rot(X,-14.0+1.4*s1(1,0.8))@rot(Y,1.5*s1(1,2.1))
        for i,n in enumerate(("spine_01","spine_02","spine_03","spine_04","spine_05")): R[n]=rot(X,2.2-(1.9*b if i in(2,3) else 0)+(1.2*b if i==4 else 0))
        hold_head(R,rot(Z,4.0*s1(1,1.2))@rot(X,-7.0-3.5*b)@rot(Y,2.0*s1(1,0.2)))
    else:                                                                                 # on her right knee at the edge, she looks at him who is on her right
        R["pelvis"]=rot(Z,-3.0)@rot(X,13.0+0.4*s1(1))@rot(Y,-1.5)
        for i,n in enumerate(("spine_01","spine_02","spine_03","spine_04","spine_05")): R[n]=rot(X,3.0-(0.6*b if i>1 else 0))@rot(Z,-1.6)
        yaw=float(NOD_[0](t)[0]); pit=float(NOD_[1](t)[0]); hold_head(R,rot(Z,yaw)@rot(X,-pit)@rot(Y,-3.0))
    if way=="kneelsbank":
        k0=np.array([-0.105,0.075,0.068]); l1=np.linalg.norm(H("calf_r")-H("thigh_r")); hr=k0+np.array([0.028,0.010+0.002*s1(1),0]); hr[2]=k0[2]+np.sqrt(l1**2-0.028**2-0.010**2)-0.001; mv=hr-(R["pelvis"]@(H("thigh_r")-H("pelvis"))+H("pelvis"))
    else:
        G,T=trunk(R,np.zeros(3)); c=G["spine_03"]@H("spine_04")+T["spine_03"]; give=dict(fins=(0,-1.0*float(KICK["push"](t)[0]),0.006*s1(1,0.6)) if way=="fins" else 0,finsstill=(0.006*s1(1,2.0),0.008*s1(1),0.010*s1(1,0.7)),trouble=(0.012*j,0.010*j,0.006*s1(1)-0.006*j),facing=(0.006*s1(1),0.008*s1(1,1.0),0.010*s1(1,0.3)),floats=(0.006*s1(1,0.5),0.006*s1(1),0.012*b-0.006))[way]; mv=np.asarray(give,float)-c
    G,T=trunk(R,mv); WET.update(G=G,T=T)
    for sd,sg in(("l",1),("r",-1)):
        h=hips(sd,mv); fl=0.0
        if way=="fins": o=free_leg(sd,h,KICK["ankle"](t),KICK["knee"](t),KICK["toe"](t),KICK["sole"](t)); fl=float(KICK["flap"](t)[0])
        elif way=="finsstill": p=0.0 if sd=="l" else 1.9; o=free_leg(sd,h,(0.075+0.018*s1(1,p),0.610+0.012*s1(1,p+1),0.330+0.010*s1(2,p)),(0.26,0.0,-1.0),(0.16+0.10*s1(1,p+0.8),0.97,0.10+0.05*s1(2,p)),(-0.04,-0.10,0.99)); fl=4.0*s1(1,p+2.0)
        elif way=="trouble": p=0.0 if sd=="l" else 1.4; o=free_leg(sd,h,((0.090,0.420,-0.560) if sd=="l" else (0.130,0.560,-0.440))+np.array([0.012*s1(1,p),0.022*s1(1,p+1)-0.018*j,0.014*s1(1,p)]),(0.22,-0.75,-0.62),(0.14,0.62,-0.77),(0.0,0.78,0.62)); fl=5.0*s1(1,p)+5.0*j
        elif way=="facing": p=0.0 if sd=="l" else 1.6; o=free_leg(sd,h,(0.070+0.010*s1(1,p),0.330+0.015*s1(1,p+0.6),-0.470+0.010*s1(1,p)),(0.20,-1.0,-0.15),(0.16,0.95,-0.22+0.08*s1(1,p)),(0.0,0.22,0.97)); fl=5.0*s1(1,p+1.0)
        elif way=="floats": p=0.0 if sd=="l" else np.pi; o=free_leg(sd,h,(0.105,-0.040+0.120*s1(1,p),-0.800+0.030*s1(2,p)),(0.18,-1.0,0.0),(0.16,-0.55+0.18*s1(1,p),-0.82),(0.0,0.80,-0.56)); fl=8.0*s1(1,p+1.2)
        elif sd=="r": x0=np.array([1.0,0,0]); kn=np.array([-0.105,0.075,0.068]); an=kn+nz(np.array([-0.015,0.985,0.085]))*np.linalg.norm(H("foot_r")-H("calf_r")); o=(pair(nz(H("calf_r")-H("thigh_r")),x0,nz(kn-h),x0),pair(nz(H("foot_r")-H("calf_r")),x0,nz(an-kn),x0),rot(X,57)@rot(Z,-4),kn)
        else: o=free_leg(sd,h,np.array([0.128,-0.335,H("foot_l")[2]+0.022])-h,(0.16,-1.0,0.25),(0.20,-0.98,0),(0,0,-1.0))
        R["thigh_"+sd],R["calf_"+sd],R["foot_"+sd]=("G",o[0]),("G",o[1]),("G",o[2]); WET["knee_"+sd]=o[3]; WET["hip_"+sd]=h; R["ball_"+sd]=rot(X,fl)
        if way=="kneelsbank" and sd=="r": R["ball_"+sd]=rot(X,-50.0)
    up=dict(fins=(-7.0,-14.0),finsstill=(-7.0,-14.0),trouble=(4.0,0.0),facing=(2.0,-6.0),floats=(6.0+5.0*b,2.0),kneelsbank=(1.5+0.6*b,-3.0))[way]                     # shrugged, and drawn forward
    for sd,sg in(("l",1),("r",-1)): f_=up[1] if not(way=="trouble") else (6.0 if sd=="l" else -16.0); u_=up[0] if way!="trouble" else (2.0+3.0*j if sd=="l" else 12.0); R["clavicle_"+sd]=rot(Y,-sg*u_)@rot(Z,sg*f_)
    return R,mv
NOD_=(tide((0.0,-44.0),(0.30,-47.0),(0.46,-41.0),(0.56,-16.0),(0.70,-14.0),(0.84,-42.0)),tide((0.0,3.0),(0.20,-1.0),(0.32,4.0),(0.56,-17.0),(0.70,-19.0),(0.84,2.0))) if KIND=="dive_kneelsbank" else None
LINE=[(48,62,34),(34,46,26),(34,46,26),(32,44,24),(0.60,0.66,0.46,14,20)]; FLATH=[(6,8,5),(5,8,5),(7,10,6),(10,13,8),(0.62,0.05,0.78,4,6)]; HOLDS=[(38,48,26),(40,52,28),(42,54,30),(44,54,30),(0.52,0.66,0.40,14,18)]; SCULL=[(8,10,6),(7,10,6),(9,12,7),(12,14,8),(0.72,0.16,0.60,6,8)]; DROOP=[(18,28,16),(24,34,18),(30,38,20),(34,40,22),(0.80,0.24,0.44,8,12)]
def dive_arm(sd,t,S,G,T):
    """-> wrist, elbow, fingers, palm, their bends"""
    r_=sd=="r"; sg=-1 if r_ else 1; d=lambda v: nz(np.array(v,float)); b=breath(t); way=KIND[5:]; s1=lambda k,p=0.0: np.sin(2*np.pi*k*t/LEN+p); Gh,Th=WET["G"]["head"],WET["T"]["head"]; C,at=G["spine_04"],T["spine_04"]; j=float(JERK(t)[0])
    if way in("fins","finsstill"):                                                        # the reel in the right hand, the line runs through a ring of thumb and forefinger of the left one
        if r_: F,P=d([0.34,-0.93,-0.10]),d([0.60,0.13,-0.79]); return np.array([-0.082+0.004*s1(1,1.0),-0.640+0.005*s1(1),-0.128+0.006*s1(1,0.6)]),d([-0.62,0.20,-0.76]),F,nz(P-(P@F)*F),FIST
        F,P=d([-0.22,-0.95,-0.20]),d([-0.72,0.02,-0.69]); return np.array([0.088+0.003*s1(1,2.0),-0.600+0.005*s1(1,0.3),-0.140+0.005*s1(1,0.9)]),d([0.62,0.20,-0.76]),F,nz(P-(P@F)*F),LINE
    if way=="trouble":
        if r_: F,P=d([0.18,-0.96,0.22]),d([0.05,0.22,0.97]); return np.array([-0.235,-0.430,0.335+0.004*s1(1)-0.006*j]),d([-0.90,0.30,-0.30]),F,nz(P-(P@F)*F),FLATH                              # flat against the roof
        F,P=C@d([-0.30,-0.72,0.62]),C@d([-0.92,0.30,-0.10]); return C@np.array([0.302-0.010*j,-0.030+0.012*j,1.180+0.034*j])+at,C@d([0.72,0.68,-0.10]),F,nz(P-(P@F)*F),HOLDS                         # she tugs at what has caught
    if way=="facing":
        if r_: F,P=d([0.36,-0.92,-0.12]),d([0.02,-0.12,-0.99]); P=nz(P-(P@F)*F); c=np.array([-0.045+0.003*s1(1),-0.380,CHIN_-0.05+0.004*s1(1,0.6)]); return c-F*0.080-P*0.034,d([-0.70,0.30,-0.62]),F,P,HOLDS
        F,P=Gh@d([-0.50,-0.30,0.81]),Gh@d([-0.52,0.85,0.02]); P=nz(P-(P@F)*F); c=Gh@np.array([0.050,-0.1440,1.549])+Th; return c-F*0.076-P*0.036,d([0.72,-0.05,-0.68]),F,P,HOLDS
    if way=="floats":
        p=0.0 if not r_ else 0.5; W=np.array([sg*(0.400+0.045*s1(2,p)),-0.200+0.050*s1(2,p+np.pi/2),-0.035+0.012*s1(4,p)]); F,P=d([sg*0.62,-0.76,-0.05+0.10*s1(2,p)]),d([-sg*0.12*s1(2,p),-0.18,-0.97]); return W,d([sg*0.62,0.40,-0.68]),F,nz(P-(P@F)*F),SCULL
    if r_: return S+nz(np.array([-0.130+0.006*fid[0](t),-0.170+0.006*fid[1](t),-0.970]))*0.535,d([-0.50,0.84,-0.10]),d([0.06,-0.22,-0.97]),d([0.90,0.16,0.0]),LOOSE
    K_=WET["knee_l"]; F,P=d([-0.44,-0.62,-0.65]),d([-0.45,0.52,-0.72]); return K_+np.array([-0.052,-0.118,0.066+0.002*b]),d([0.80,0.55,-0.22]),F,nz(P-(P@F)*F),DROOP                               # the forearm over the knee, the hand hangs
CHIN_=0.300                                                                               # her chin over her chest when she stands in the water
def suited_arm(sd,t,S,G,T,reach):
    """Hands folded low in front, the left one with the watch on top; or both palms open, one after the other let go. -> wrist, elbow, fingers, palm, their bends"""
    r_=sd=="r"; sg=-1 if r_ else 1; C,at=G["spine_01"],T["spine_01"]; C4,a4=G["spine_04"],T["spine_04"]; d=lambda v: nz(np.array(v,float)); b=breath(t)
    if KIND=="lena":                                                                       # deep in the bellows pockets of the jacket, under the flaps
        w0=np.array(POUCH[0])*[sg,1,1]+np.array([0.002*fid[2](t)*sg,0,0.003*b+0.003*fid[4 if r_ else 5](t)]); return C@w0+at,d([sg*(0.50 if r_ else 0.62),0.84,-0.05]),C@d(np.array(POUCH[1])*[sg,1,1]),C@d(np.array(POUCH[2])*[sg,1,1]),POCKET
    if KIND=="hana_mic":
        if r_:                                                                             # its head a hand's breadth before her chin, the elbow at her side
            m=d([0.10,0.38,0.92]); top=C4@np.array([-0.010+0.0015*fid[0](t),-0.212,1.418+0.004*sway(t)])+a4; g=top-m*0.172; F=d([0.80,-0.56,0.0]); F=d(F-(F@m)*m); P=np.cross(m,F); P=P if P[1]>0 else -P; return g-F*MIC_AT[0]-P*MIC_AT[1],d([-0.52,0.40,-0.75]),F,P,MIC
        return S+nz(np.array([0.150+0.006*fid[2](t),-0.050+0.008*fid[3](t),-0.985]))*reach*0.982,d([0.55,0.80,-0.10]),d([-0.04,-0.18,-0.98]),d([-0.90,0.16,0.0]),LOOSE
    if KIND=="hana":
        if r_: c=C@np.array([-0.128+0.002*fid[0](t),-0.300,1.075+0.004*b])+at; F,P=d([0.38,-0.92,0.04]),d([0.92,0.38,-0.02]); return c-F*CUP_AT[0]-P*CUP_AT[1],d([-0.66,0.46,-0.60]),F,P,CUPPED
        w0=np.array([0.170,-0.085,0.952])+np.array([0.002*fid[2](t),0,0.003*b]); return C@w0+at,d([0.62,0.84,-0.05]),C@d([-0.42,-0.20,-0.88]),C@d([-0.88,0.44,0.0]),POCKET
    if KIND=="priya_level": return at_level(sd,t,G,T,d)
    if KIND=="priya_sit": return round_knees(sd,t,G,T,d,b)
    if PRIYA: return straps(sd,sg,t,C4,a4,d,b)
    if KIND=="lyle":
        if r_: return S+nz(np.array([-0.135+0.006*fid[0](t),-0.060+0.008*fid[1](t),-0.985]))*reach*0.985,d([-0.55,0.80,-0.10]),d([0.02,-0.16,-0.98]),d([0.92,0.10,0.0]),PENS                                  # the pen hangs in his hand
        return C4@np.array([0.018,-0.2145,1.202])+a4,d([0.86,0.30,-0.42]),C4@d([-0.975,0.045,0.205]),C4@d([0.0,0.958,-0.287]),BOARD                                          # his forearm holds the board to his chest
    bx=0.0015*fid[0](t); W=C@np.array([-0.066+bx,-0.232-0.003*b,0.968+0.002*fid[1](t)] if r_ else [0.070+bx,-0.267-0.003*b,0.984+0.002*fid[1](t)])+at; q=d([sg*0.86,0.46,-0.10]); F=C@d([0.76,-0.10,-0.64] if r_ else [-0.78,-0.04,-0.62]); P=C@d([-0.02,0.98,-0.17] if r_ else [0.0,0.97,-0.22]); fi=FOLD_R if r_ else FOLD_L
    if KIND=="carrick": return W,q,F,P,fi
    u=ease(t,1.0,6.3,0.85) if not r_ else ease(t,1.0,11.4,0.85); beat=0.018*np.sin(2*np.pi*(t-1.8)/1.9)*u; lean=ease(t,7.0,10.6,0.7) if r_ else 0.0; w0=np.array([sg*0.215-0.020*lean*sg,-0.345-0.040*lean,1.105+beat+0.035*lean]); W2=C4@w0+a4; F2=C4@d([sg*0.14,-0.97,0.14]); P2=C4@d([-sg*(0.40-0.20*lean),0.12,0.90]); mid=np.sin(np.pi*u)*0.030; q=nz(q*(1-u)+d([sg*0.36,0.66,-0.62])*u)
    f=[tuple(x*(1-u)+y*u for x,y in zip(a_,b_)) for a_,b_ in zip(fi,PALM)]; return W*(1-u)+W2*u+C@np.array([sg*0.02,-1.0*mid,0]),q,nz(F*(1-u)+F2*u+C@np.array([0,-0.55*mid/0.030*(u*(1-u))*2,0])),nz(P*(1-u)+P2*u),f
def solve(t):
    global KIND
    R,mv=(theo if THEO else dive if DIVE else fear if FEAR else strides if STRIDES else levelling if KIND=="priya_level" else ground if KIND=="priya_sit" else suited if SUITED else okafor if OLD else lying if KIND=="ana" else sitting if SIT else looter if LOOT else pose)(t); G={}; T={}
    def fk(n,Rn=None,at=None):
        p=PA[n]; Gp,Tp=(G[p],T[p]) if p else (np.eye(3),np.zeros(3)); g=Gp@(R.get(n,np.eye(3)) if Rn is None else Rn); h=Gp@H(n)+Tp if at is None else at; G[n]=g; T[n]=h-g@H(n)
    def glob(n,g): p=PA[n]; return (G[p] if p else np.eye(3)).T@g
    out={}
    for n in order:
        if n=="pelvis" and KIND=="looter_work":                                         # on his right knee: the hip stands over it
            g=R[n]; hp=g@(H("thigh_r")-H(n)); K0=np.array([-0.115,0.030,0.062]); l=np.linalg.norm(H("calf_r")-H("thigh_r")); hx=K0+np.array([0.022,0.045,0]); hx[2]=K0[2]+np.sqrt(l*l-0.022**2-0.045**2); fk(n,at=hx-hp); mv=hx-hp-H(n)
        elif n=="pelvis": fk(n,at=H(n)+mv)
        elif KIND=="looter_work" and n=="thigh_r":
            k,f=H("calf_r"),H("foot_r"); hip=G[PA[n]]@H(n)+T[PA[n]]; K0=np.array([-0.115,0.030,0.062]); A0=K0+nz(np.array([-0.02,0.985,0.10]))*np.linalg.norm(f-k); ax=np.array([1.0,0,0]); fk(n,glob(n,pair(nz(k-H(n)),ax,nz(K0-hip),ax))); R["calf_r"]=("G",pair(nz(f-k),ax,nz(A0-K0),ax)); R["foot_r"]=("G",rot(X,58)@rot(Z,-4))
        elif not FREE and n in("thigh_l","thigh_r"):
            sd=n[-1]; sg=1 if sd=="l" else -1; p=PA[n]; hip=G[p]@H(n)+T[p]; k,f=H("calf_"+sd),H("foot_"+sd); tgt=f+np.array([sg*(0.012 if KIND=="officer" else 0.020),(-0.020 if sg*(-1 if KIND=="officer" else 1)>0 else 0.045),0.0]); back_=FEAR=="scared" and sg==(-1 if BASE in("officer","looter") else 1); go_=np.array([sg*0.020,0.125,0.0])*acts(t)[3]+np.array([0,0,0.045])*acts(t)[4] if back_ else np.zeros(3); l1,l2=np.linalg.norm(k-H(n)),np.linalg.norm(f-k); tgt=tgt if not LOOT else (np.array([0.135,-0.235,f[2]]) if KIND=="looter_work" else f+np.array([sg*0.028,-0.135 if sd=="l" else 0.105,0.0])); tgt=tgt if KIND!="priya_level" else f+np.array([sg*0.045,-0.170 if sd=="l" else 0.150,0.0]); tgt=tgt+go_+np.array([0,0,SOLE]); d=tgt-hip; D=min(np.linalg.norm(d),l1+l2-0.0015); u=nz(d); a=(l1*l1-l2*l2+D*D)/(2*D); h=np.sqrt(max(l1*l1-a*a,0)); fw=nz(FR+sg*X*0.22); fw=nz(fw-(fw@u)*u); knee=hip+u*a+fw*h; r0,r1=nz(k-H(n)),nz(f-k); hinge0=np.array([1.0,0,0]); hinge1=nz(np.cross(u,fw))*-1
            hinge1=hinge1 if hinge1[0]>0 else -hinge1; g1=pair(r0,hinge0,nz(knee-hip),hinge1); g2=pair(r1,hinge0,nz(tgt-knee),hinge1); fk(n,glob(n,g1)); cal="calf_"+sd; R[cal]=("G",g2); R["foot_"+sd]=("G",rot(Z,sg*(9 if sg*(-1 if KIND=="officer" else 1)>0 else 14)))
        elif n in("upperarm_l","upperarm_r"):
            sd=n[-1]; sg=1 if sd=="l" else -1; p=PA[n]; S=G[p]@H(n)+T[p]; e,h_=H("lowerarm_"+sd),H("hand_"+sd); r0,r1=nz(e-H(n)),nz(h_-e); hinge0=nz(np.cross(r0,r1)); l1,l2=np.linalg.norm(e-H(n)),np.linalg.norm(h_-e); j=0 if sd=="l" else 1; F0=nz(H("middle_01_"+sd)-h_); T0=H("index_01_"+sd)-H("pinky_01_"+sd); T0=nz(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(H("index_03_"+sd)-H("index_01_"+sd))>0 else -P0
            if KIND=="officer" and sd=="l" and not FEAR:                                             # hand on the hip
                C=G["pelvis"]; W=C@(np.array([0.205,0.005,1.035]))+T["pelvis"]; u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(np.array([0.95,0.42,-0.12])); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); g1=pair(r0,hinge0,nz(E-S),hg); g2=pair(r1,hinge0,nz(W-E),hg); F1=C@nz(np.array([-0.35,-0.80,-0.48])); P1=C@nz(np.array([-0.93,0.20,0.30])); g3=pair(F0,P0,F1,P1); fing=HIP
            elif KIND=="eli" and sd=="r":                                           # fingers behind the chest strap, where the chest ascender hangs
                C=G["spine_04"]; W=C@(np.array([-0.112,-0.232,1.196+0.004*breath(t)]))+T["spine_04"]; u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(np.array([-0.62,0.10,-0.78])); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); g1=pair(r0,hinge0,nz(E-S),hg); g2=pair(r1,hinge0,nz(W-E),hg); F1=C@nz(np.array([0.86,0.10,0.42])); P1=C@nz(np.array([0.10,0.96,-0.22])); g3=pair(F0,P0,F1,P1); fing=STRAP
            elif LOOT or FEAR or SIT or OLD or SUITED or THEO or DIVE:
                W,q,F1,P1,fing=theo_arm(sd,t,S,G,T) if THEO else dive_arm(sd,t,S,G,T) if DIVE else suited_arm(sd,t,S,G,T,l1+l2) if SUITED else old_arm(sd,t,S,G,T,l1+l2,KIND) if OLD and not FEAR else (sit_arm(sd,sg,t,S,G,T,l1+l2) if SIT else (shy_arm if FEAR else loot_arm)(sd,t,S,G,T,l1+l2)); u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); g1=pair(r0,hinge0,nz(E-S),hg); g2=pair(r1,hinge0,nz(W-E),hg); g3=pair(F0,P0,F1,P1)
                if FEAR=="startle":                                                     # up from where the arms are when nothing is wrong, and back there
                    if OLD: W,q,F1,P1,f0=old_arm(sd,0.0,S,G,T,l1+l2,"okafor"); u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); n1,n2,n3=pair(r0,hinge0,nz(E-S),hg),pair(r1,hinge0,nz(W-E),hg),pair(F0,P0,F1,P1)
                    elif LOOT:
                        KIND="looter_hold"; W,q,F1,P1,f0=loot_arm(sd,0.0,S,G,T,l1+l2); KIND=BASE+"_"+FEAR; u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); n1,n2,n3=pair(r0,hinge0,nz(E-S),hg),pair(r1,hinge0,nz(W-E),hg),pair(F0,P0,F1,P1)
                    else: n1,n2,n3,f0=hang(sd,sg,0.0,G,r0,r1,hinge0,F0,P0,j)
                    q=jolt(t); g1,g2,g3=between(n1,g1,q),between(n2,g2,q),between(n3,g3,q); fing=fing if len(fing[4])==5 else [tuple(x+(y-x)*q for x,y in zip(a_,b_)) for a_,b_ in zip(f0 if len(f0[4])==len(fing[4]) else SLACK,fing)]
            elif KIND=="ana":                                                       # one hand on her belly, the other arm along her side, by the pipe
                C=G["spine_02"]; R_=sd=="r"; W=C@(np.array([-0.075,-0.158-0.010*breath(t),1.030]) if R_ else np.array([0.268,0.052,0.880]))+T["spine_02"]; u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(np.array([-0.70,0.70,-0.10]) if R_ else np.array([0.55,0.80,0.0])); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); g1=pair(r0,hinge0,nz(E-S),hg); g2=pair(r1,hinge0,nz(W-E),hg)
                F1,P1=(C@nz(np.array([0.90,-0.10,-0.20])),C@nz(np.array([0.08,0.98,-0.05]))) if R_ else (C@nz(np.array([0.04,-0.10,-0.99])),C@nz(np.array([-0.62,-0.76,0.0]))); g3=pair(F0,P0,F1,P1); fing=[(14,20,12),(17,23,13),(20,26,14),(23,28,15),(5,9,10)] if R_ else [(26,34,20),(32,40,22),(38,44,24),(42,46,24),(8,14,14)]
            elif KIND=="moss":                                                      # cold: both hands in the pockets of the vest
                C=G["spine_01"]; W=C@(np.array([sg*0.168,-0.096,0.978+0.003*breath(t)+0.004*fid[j](t)]))+T["spine_01"]; u=W-S; D=min(np.linalg.norm(u),l1+l2-0.004); u=nz(u); a=(l1*l1-l2*l2+D*D)/(2*D); q=nz(np.array([sg*0.85,0.48,-0.05])); q=nz(q-(q@u)*u); E=S+u*a+q*np.sqrt(max(l1*l1-a*a,0)); W=S+u*D; hg=nz(np.cross(E-S,W-E)); g1=pair(r0,hinge0,nz(E-S),hg); g2=pair(r1,hinge0,nz(W-E),hg); F1=C@nz(np.array([-sg*0.68,-0.42,-0.60])); P1=C@nz(np.array([-sg*0.62,0.78,0.0])); g3=pair(F0,P0,F1,P1); fing=POCKET
            else: g1,g2,g3,fing=hang(sd,sg,t,G,r0,r1,hinge0,F0,P0,j)
            fk(n,glob(n,g1)); R["lowerarm_"+sd]=("G",g2); R["hand_"+sd]=("G",g3)
            for i,k in enumerate(FN):
                for m in range(3): R["%s_%02d_%s"%(k,m+1,sd)]=rot(np.cross(F0,P0),fing[i][m]*(1+0.06*fid[6+j](t)))
            if len(fing[4])==5:                                                     # a thumb that lies along what the hand holds: where it points (along the hand, to the palm, to the index finger), its two bends
                D0=nz(H("thumb_03_"+sd)-H("thumb_01_"+sd)); D1=nz(F0*fing[4][0]+P0*fing[4][1]+T0*fing[4][2]); ax=np.cross(D0,D1); R["thumb_01_"+sd]=rot(ax,np.degrees(np.arctan2(np.linalg.norm(ax),D0@D1))); ax=np.cross(D1,F0); R["thumb_02_"+sd]=rot(R["thumb_01_"+sd].T@ax,fing[4][3]); R["thumb_03_"+sd]=rot(R["thumb_01_"+sd].T@ax,fing[4][4])
        else:
            v=R.get(n); fk(n,glob(n,v[1]) if isinstance(v,tuple) else None)
        out[n]=(G[PA[n]] if PA[n] else np.eye(3)).T@G[n]
    return out,G,T,mv
if __name__=="__main__":
    act=bpy.data.actions.new("A_Lena_"+dict(fins="Fins",finsstill="FinsStill",trouble="Trouble",facing="Facing",floats="Floats",kneelsbank="KneelsBank")[KIND[5:]] if DIVE else "AS_TD_"+("Rigger_Hang" if RIGGER else "Theo_"+KIND[5:].capitalize() if THEO else BASE.capitalize()+"_"+FEAR.capitalize() if FEAR else KIND.capitalize()+"_Idle")); arm.animation_data_create(); arm.animation_data.action=act; sc=bpy.context.scene; sc.render.fps=FPS; sc.frame_start,sc.frame_end=0,N; pb=arm.pose.bones; last={}
    for f in range(0,N+1):
        o,G,T,mv=solve((f%N)/FPS)
        for n,R_ in o.items():
            if np.abs(R_-np.eye(3)).max()<1e-7 and n!="pelvis" and n not in last: continue
            m=M[n][:3,:3]; q=Matrix((m.T@R_@m).tolist()).to_quaternion(); 
            if n in last and last[n].dot(q)<0: q.negate()
            last[n]=q; p=pb[n]; p.rotation_mode="QUATERNION"; p.rotation_quaternion=q; p.keyframe_insert("rotation_quaternion",frame=f)
            if n=="pelvis": p.location=(m.T@mv/U).tolist(); p.keyframe_insert("location",frame=f)
    for o in bpy.data.objects: o.select_set(o is arm)
    bpy.context.view_layer.objects.active=arm; print("bones moved",len(last),"frames",N+1)
    bpy.ops.export_scene.fbx(filepath=OUT,use_selection=True,object_types={"ARMATURE"},add_leaf_bones=False,primary_bone_axis="Y",secondary_bone_axis="X",armature_nodetype="LIMBNODE",bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.0,bake_anim_simplify_factor=0.0,use_armature_deform_only=False,apply_unit_scale=True); print("written",os.path.getsize(OUT)//1024,"KB")
