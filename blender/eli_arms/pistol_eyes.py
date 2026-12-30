"""python3 pistol_eyes.py out.jpg back|kept|draw|kick cols t t t ... [fov=70] [hold=47,6.5,-12]: what Eli sees, drawn from the same numbers as the game (arms, gloves and gun with their textures).
The moves themselves come from Gear/TDPistolMoves.cpp through pistol_pic.cpp:  g++ -std=c++20 -O2 -I<Source/TheDrop> pistol_pic.cpp <Source/TheDrop>/Gear/TDPistolMoves.cpp -o fp/pic"""
import sys, subprocess, pickle, json, time, numpy as np
sys.path[:0]=["/home/claude/work/gun"]
from pistol_grips import *
import arms as AR, armlib as AL
from scipy.spatial.transform import Slerp
import bpy
from mathutils import Vector, Matrix
D0=json.load(open(OUT)); B_=H.bones; EYE=B_["head"]["head"]+np.array([0,-0.09,0.07])
opt=dict(a.split("=") for a in sys.argv[1:] if "=" in a); pos=[a for a in sys.argv[1:] if "=" not in a]
FOV=float(opt.get("fov",70)); HOLD=np.array([float(v) for v in opt.get("hold","47,6.5,-12").split(",")]); TILT=[float(v) for v in opt.get("tilt","0,0,0").split(",")]
c2w=lambda v: np.stack([-v[...,1],-v[...,0],v[...,2]],-1)/100                                        # camera (Unreal: ahead, right, up; cm) -> the world here (m), from the eye
def rot_ue(p,y,r):
    (sp,cp),(sy,cy),(sr,cr)=[(np.sin(np.radians(a)),np.cos(np.radians(a))) for a in (p,y,r)]
    return np.array([[cp*cy,cp*sy,sp],[sr*sp*cy-cr*sy,sr*sp*sy+cr*cy,-sr*cp],[-(cr*sp*cy+sr*sy),cy*sr-cr*sp*sy,cr*cp]]).T
flip=np.array([1,-1,1.0]); RAKE=0.24933
def in_gun(k,moved=(0,0,0)):
    """A fitted hand in the gun's Unreal space (cm): wrist, F, T."""
    g=D0[k]; return np.array(g["wrist"])*flip/10+np.array(moved), np.array(g["F"])*flip, np.array(g["T"])*flip
def angles(k): return np.array(table(np.array(D0[k]["angles"])))
LOOSE=np.array([[[24,3,0],[34,0,0],[18,0,0]],[[30,0,0],[40,0,0],[22,0,0]],[[35,1,0],[44,0,0],[24,0,0]],[[40,4,0],[44,0,0],[24,0,0]],[[8,-4,-16],[12,0,0],[14,0,0]]],float)
BELT=(np.array([16.0,-17,-50]),np.array([0.35,0.05,-0.93]),np.array([0.75,0.55,0.35]))
NAMES={0:"left",2:"clip",3:"push",4:"stop"}
def place(which,G,Gp,down,back):
    """-> wrist, F, T in camera space, finger angles"""
    if which==1: w,f,t=BELT; return w,norm(f),norm(t-norm(f)*(t@norm(f))),angles("clip")
    m=(-RAKE*down,0,-down) if which in(2,3) else (0,0,0); m=np.array(m)-(back*norm(np.array([RAKE,0,1.0])) if which in (2,3) else 0); w,f,t=in_gun(NAMES[which],m); return G@w+Gp,G@f,G@t,angles(NAMES[which])
def quat(f,t): return Ro.from_matrix(np.stack([f,t,np.cross(f,t)],1))
def pose(row):
    t,gx,gy,gz,gp,gyw,gr,a,b,way,out,dn,back,mg,down,btn,sl=row; G=rot_ue(gp+TILT[0],gyw+TILT[1],gr+TILT[2]); Gp=HOLD+np.array([gx,gy,gz])
    wa,fa,ta,xa=place(int(a),G,Gp,down,back); wb,fb,tb,xb=place(int(b),G,Gp,down,back); w=wa+(wb-wa)*way+np.array([0,-out,-dn]); q=Slerp([0,1],Ro.concatenate([quat(fa,ta),quat(fb,tb)]))(way).as_matrix(); L=(w,q[:,0],q[:,1],xa+(xb-xa)*way)
    w,f,tt=in_gun("right"); xr=angles("right").copy(); xr[4]+=btn*np.array([[8,-14,0],[16,0,0],[18,0,0]]); Rr=(G@w+Gp,G@f,G@tt,xr); L[3][4][0]+=sl*np.array([6,-6,0])
    # the magazine
    Mg=None
    if int(mg)==0: Mg=(G,G@np.array([-RAKE*down,0,-down])+Gp)
    if int(mg)==2:
        cw,cf,ct=in_gun("clip"); C=np.stack([cf,ct,np.cross(cf,ct)],1); Q=np.stack([L[1],L[2],np.cross(L[1],L[2])],1); R=Q@C.T; Mg=(R,L[0]-R@cw)
    return G,Gp,L,Rr,Mg
# ---- the arms, as Body/TDHandsComponent.cpp solves them (all as a left arm)
def pair(x0,y0,x1,y1): m=lambda x,y: np.stack([x,y,np.cross(x,y)],1); return m(x1,y1)@m(x0,y0).T
S_,E_,W_=(H.h(n) for n in ("upperarm","lowerarm","hand")); LU,LL=np.linalg.norm(E_-S_),np.linalg.norm(W_-E_); DU,DL=norm(E_-S_),norm(W_-E_); HG=norm(np.cross(DU,DL)); F0,T0=B[:,0],B[:,1]
def twist(R,ax): q=Ro.from_matrix(R).as_quat(); a=np.degrees(2*np.arctan2(q[:3]@ax,q[3])); return (a+180)%360-180
def solve(w,f,t,ang):
    """w,f,t in the world (m) as a left arm; -> bone deltas (R,t)"""
    HD=pair(F0,T0,f,t); d=w-S_; n=np.linalg.norm(d); Dn=np.clip(n,abs(LU-LL)+0.01,LU+LL-0.005); dr=d/n; al=(LU*LU-LL*LL+Dn*Dn)/(2*Dn); ou=np.sqrt(max(LU*LU-al*al,0)); WA=S_+dr*Dn; pole=np.array([0.55,0.2,-1.0]); hang=norm(pole-dr*(pole@dr)); best=None
    for s in np.arange(-70,71,5.0):
        b=Ro.from_rotvec(dr*np.radians(-s)).as_matrix()@hang; el=S_+dr*al+b*ou; u,l=norm(el-S_),norm(WA-el); hi=norm(np.cross(dr,b))*1.0
        if hi@HG<0 and False: hi=-hi
        hi=norm(np.cross(u,l)); Lo=pair(DL,HG,l,hi); roll=twist(HD@Lo.T,l); bend=np.degrees(np.arccos(np.clip((HD@DL)@l,-1,1))); c=(roll/70)**2+0.8*(bend/45)**2+0.7*(s/55)**2
        if best is None or c<best[0]: best=(c,el,u,l,hi,Lo,roll,bend,s)
    c,el,u,l,hi,Lo,roll,bend,s=best; Up=pair(DU,HG,u,hi); out={}; about=lambda R,p,q:(R,q-R@p); I=(np.eye(3),np.zeros(3))
    for nme in AL.BN: out[nme]=I
    for nme in ("upperarm_l","upperarm_twist_01_l","upperarm_twist_02_l"): out[nme]=about(Up,S_,S_)
    out["lowerarm_l"]=about(Lo,E_,el); out["lowerarm_correctiveRoot_l"]=about(slerp_(Up,Lo),E_,el)
    for nme,k in (("lowerarm_twist_02_l",0.42),("lowerarm_twist_01_l",0.85)): R=Ro.from_rotvec(l*np.radians(roll*k)).as_matrix()@Lo; p=B_[nme]["head"]; out[nme]=about(R,p,Lo@(p-E_)+el)
    hand=about(HD,W_,WA); out["hand_l"]=hand; fd=g3.deltas({k:[tuple(j) for j in ang[i]] for i,k in enumerate(FINGERS)})
    for nme in AL.BN:
        if nme in fd and nme!="hand_l" and not nme.startswith(("lowerarm","upperarm","clavicle")): R,tt=fd[nme]; out[nme]=(HD@R,HD@tt+hand[1])
    return out,(roll,bend,s,100*(n-Dn))
def slerp_(A,B_): return Slerp([0,1],Ro.from_matrix(np.stack([A,B_])))(0.5).as_matrix()
MIR=np.array([-1,1,1.0])
# ---- pictures
def material(name,base,tint=None):
    m=bpy.data.materials.new(name); nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    if base is None: b.inputs["Base Color"].default_value=(*tint,1); b.inputs["Roughness"].default_value=0.5; return m
    def img(k,data): n=nt.nodes.new("ShaderNodeTexImage"); n.image=bpy.data.images.load("%s_%s.png"%(base,k)); n.image.colorspace_settings.name="Non-Color" if data else "sRGB"; return n
    c=img("BC",0); nt.links.new(c.outputs[0],b.inputs["Base Color"]); o=img("ORM",1); s=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],b.inputs["Roughness"]); nt.links.new(s.outputs[2],b.inputs["Metallic"])
    n=img("N",1); s2=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(n.outputs[0],s2.inputs[0]); inv=nt.nodes.new("ShaderNodeMath"); inv.operation="SUBTRACT"; inv.inputs[0].default_value=1; nt.links.new(s2.outputs[1],inv.inputs[1]); cb=nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(s2.outputs[0],cb.inputs[0]); nt.links.new(inv.outputs[0],cb.inputs[1]); nt.links.new(s2.outputs[2],cb.inputs[2]); nm=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(cb.outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs["Normal"]); return m
def main():
    out,kind,cols=pos[0],pos[1],int(pos[2]); ts=pos[3:]; r=subprocess.run(["/home/claude/work/gun/fp/pic",kind]+ts,capture_output=True,text=True); print(r.stderr.strip()); rows=[[float(v) for v in l.split()] for l in r.stdout.splitlines()]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    c=bpy.context.scene; parts=AR.load(); mats={}; T="/home/claude/work/hands/tex/T_Eli_"; import os
    def mat(n):
        if n not in mats: mats[n]=material(n,None,(0.50,0.27,0.19)) if n=="Skin" or not os.path.exists(T+n+"_BC.png") else material(n,T+n)
        return mats[n]
    obs=[]
    def mesh(V,F,UV,m,name):
        me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(V,float).tolist(),[],np.asarray(F).tolist())
        if UV is not None: l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",np.asarray(UV).reshape(-1,2).astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth",np.ones(len(F),bool)); me.materials.append(m); ob=bpy.data.objects.new(name,me); c.collection.objects.link(ob); return ob
    for p in parts: right=p["side"]=="R"; F=p["T3"][:,::-1] if right else p["T3"]; uv=np.asarray(p["UV"]); uv=uv[:,::-1] if right else uv; p["ob"]=mesh(p["V"],F,uv,mat(p["mat"]+("s" if p["mat"]=="Sleeve" else "")),p["name"])
    gm=material("gun","/home/claude/work/gear/tex/T_Gear_Pistol"); GD=pickle.load(open("/home/claude/work/gear/out_Pistol.pkl","rb")); import pistol as ps; gobs={}
    for g,names in ps.GROUP.items():
        gobs[g]=[]
        for q in GD["parts"]:
            if q["name"] in names: o=mesh(q["V"]/1000,q["T"],q["UV"][q["T"]],gm,q["name"]); o.data.normals_split_custom_set_from_vertices(q["N"].tolist()); gobs[g].append(o)
    w=bpy.data.worlds.get("w") or bpy.data.worlds.new("w"); c.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(0.50,0.56,0.64,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.75
    l=bpy.data.lights.new("s","SUN"); l.energy=2.6; l.angle=0.06; lo=bpy.data.objects.new("s",l); c.collection.objects.link(lo); lo.rotation_euler=Vector((0.55,0.75,1.0)).to_track_quat("Z","Y").to_euler()
    cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); c.collection.objects.link(co); c.camera=co; cam.clip_start=0.01; cam.sensor_fit="HORIZONTAL"; cam.angle=np.radians(FOV); co.location=(0,0,0); co.matrix_world=Matrix((Vector((-1,0,0)),Vector((0,0,1)),Vector((0,1,0)))).transposed().to_4x4()
    c.render.engine="CYCLES"; c.cycles.samples=int(opt.get("spp",8)); c.cycles.use_denoising=True; W_h=[int(v) for v in opt.get("res","640x360").split("x")]; c.render.resolution_x,c.render.resolution_y=W_h; c.render.use_persistent_data=True
    if "side" in opt: co.location=(1.1,-0.35,-0.05); co.matrix_world=Matrix.LocRotScale(Vector((1.1,-0.42,0.02)),(Vector((1.1,-0.42,0.02))-Vector((0,-0.38,-0.12))).to_track_quat("Z","Y"),None); cam.angle=np.radians(45)
    from PIL import Image, ImageDraw
    ims=[]; g2w=lambda R,p: (np.array([[0,-1,0],[-1,0,0],[0,0,1.0]])@R@np.diag(flip), c2w(p))                      # gun mesh (right-handed, m) -> the world
    for row in rows:
        G,Gp,L,Rr,Mg=pose(row); note=[]
        for side,(wr,f,t,ang) in (("L",L),("R",Rr)):
            m=np.ones(3) if side=="L" else MIR; ww=(c2w(wr)+EYE)*m; ff=c2w(f)*100*m; tt=c2w(t)*100*m; D,info=solve(ww,norm(ff),norm(tt),ang); note.append("%s roll %.0f bend %.0f short %.1f"%(side,info[0],info[1],info[3]))
            for p in parts:
                if p["side"]==side: V=(AR.posed(p,D)*m-EYE).astype(np.float32); p["ob"].data.vertices.foreach_set("co",V.ravel()); p["ob"].data.update()
        R,pp=g2w(G,Gp); sl=0.038 if kind=="back" and row[0]<2.46 else 0
        for g,os_ in gobs.items():
            RR,qq=(R,pp) if g not in ("SM_TD_Pistol_Mag","SM_TD_Pistol_Round") else (g2w(*Mg) if Mg is not None else (R,pp+np.array([0,0,-9])));  qq=qq+(RR@np.array([-sl,0,0]) if g=="SM_TD_Pistol_Slide" else 0)
            for o in os_: o.matrix_world=Matrix([[*RR[i],qq[i]] for i in range(3)]+[[0,0,0,1]])
        c.render.filepath="/tmp/fp.png"; bpy.ops.render.render(write_still=True); i=Image.open("/tmp/fp.png").convert("RGB"); ImageDraw.Draw(i).text((6,4),"%.2f  %s"%(row[0],"; ".join(note)),fill=(255,230,0)); ims.append(i)
    n=len(ims); o=Image.new("RGB",(W_h[0]*cols,W_h[1]*((n+cols-1)//cols))); [o.paste(i,((k%cols)*W_h[0],(k//cols)*W_h[1])) for k,i in enumerate(ims)]; o.save(out,quality=88); print(o.size)
if __name__=="__main__": main()
