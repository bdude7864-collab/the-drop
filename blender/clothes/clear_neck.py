"""python3 clear_neck.py <body.fbx> <cache> <in.pkl[,more.pkl]> <out.pkl[,more.pkl]> <kind:time ...> : in these moments of the animations the skin of neck and chest (the head's own
mesh, with its real weights) comes through the collar. The collar and the cloth next to it are moved out until they lie a little off the skin in all of them. What lies on that cloth (the straps of a rucksack: the further files) goes along with it."""
import sys, os, pickle, numpy as np
A=sys.argv[:]; src,cache,pin,pout=A[1:5]; at=[a.split(":") for a in A[5:]]; GAP=0.0055; BAND=[float(x) for x in os.environ.get("BAND","0.150,0.105,-0.075,-0.030").split(",")]; MOST=float(os.environ.get("MOST","0.022"))   # how far the calm reaches, how far a collar may go out
sys.path.insert(0,"/home/claude/work/cloth"); sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cast")
import bpy, subprocess, json
from scipy.spatial import cKDTree
if len(at)==1 and os.environ.get("ONE"):                                                       # one pose: idle.py reads its kind when it is loaded
    sys.argv=["idle.py",src,at[0][0],"/tmp/none.fbx"]; import idle; R,G,T,mv=idle.solve(float(at[0][1])); pickle.dump((G,T),open(os.environ["ONE"],"wb")); sys.exit()
poses=[]
for i,(k,t) in enumerate(at): p="/tmp/lw/pose%d.pkl"%i; subprocess.run([sys.executable,os.path.abspath(__file__),src,cache,"-","-",k+":"+t],env=dict(os.environ,ONE=p),check=True,stdout=subprocess.DEVNULL); poses.append(pickle.load(open(p,"rb")))
os.chdir("/home/claude/work/cloth"); sys.argv=["dress.py","x"]; import dress; from dress import *
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=src.replace("_Body","_Face"),automatic_bone_orientation=False,ignore_leaf_bones=False); arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); o=max((o for o in bpy.data.objects if o.type=="MESH"),key=lambda o:len(o.data.vertices)); me=o.data
FV=np.array([o.matrix_world@v.co for v in me.vertices]); FT=np.array([[p.vertices[0],p.vertices[i],p.vertices[i+1]] for p in me.polygons if p.material_index==0 for i in range(1,len(p.vertices)-1)]); keep=set(poses[0][0]); up={}
for n in [g.name for g in o.vertex_groups]:
    q=arm.data.bones.get(n)
    while q is not None and q.name not in keep: q=q.parent
    up[n]=q.name if q else "head"
names=sorted(set(up.values())); ix={n:i for i,n in enumerate(names)}; gn={g.index:ix[up[g.name]] for g in o.vertex_groups}; FW=np.zeros((len(FV),len(names)))
for v in me.vertices:
    for g in v.groups: FW[v.index,gn[g.group]]+=g.weight
FW/=np.maximum(FW.sum(1,keepdims=True),1e-9); use=np.unique(FT); r=-np.ones(len(FV),int); r[use]=np.arange(len(use)); FV,FW,FT=FV[use],FW[use],r[FT]; print("skin of the head's mesh",len(FV),"points down to %.3f, bones"%FV[:,2].min(),names)
pickle.dump((FV,FT,FW,names),open("/tmp/lw/%s_fw.pkl"%cache,"wb"))
def carry(V,W,names,G,T):
    M=np.einsum("vn,nij->vij",W,np.array([G.get(n,np.eye(3)) for n in names])); q=W@np.array([T.get(n,np.zeros(3)) for n in names]); return np.einsum("vij,vj->vi",M,V)+q,M
b=Body(src,cache); c,n_,rad=b.neck(); P,*MORE=[pickle.load(open(q,"rb")) for q in pin.split(",")]
low=FV[:,2]<c[2]+0.10; tl=np.array([t for t in FT if low[t].all()]); d0=[]
sam=lambda V: np.vstack([V[tl].mean(1),V[tl[:,0]],0.5*(V[tl[:,0]]+V[tl[:,1]]),0.5*(V[tl[:,1]]+V[tl[:,2]]),0.5*(V[tl[:,2]]+V[tl[:,0]])])
fr=np.array([0,-1.0,0]); fr=fr-(fr@n_)*n_; fr/=np.linalg.norm(fr); le=np.cross(n_,fr); gs=np.arange(-180,180,4.0); amp=np.zeros(len(gs)); st=lambda a,b_,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b_-a),0,1))
def where(V): q=V-c; u=q@n_; r=q-np.outer(u,n_); return u,np.linalg.norm(r,axis=1),np.degrees(np.arctan2(r@le,r@fr)),r/np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-9)
def calm(p,names):
    """The collar goes with neck and back, not with a shoulder that is lifted: what hangs on collar bone and arm there is given to the upper back."""
    u,ring,g,out=where(p["V"]); k=st(BAND[0],BAND[1],ring)*st(BAND[2],BAND[3],u); W=p["W"]/np.maximum(p["W"].sum(1,keepdims=True),1e-9); ix=[i for i,n in enumerate(names) if n.startswith(("clavicle","upperarm"))]; t=names.index("spine_05"); give=W[:,ix].sum(1)*k; W[:,ix]*=(1-k)[:,None]; W[:,t]+=give; p["W"]=W; return k
for D in [P]+MORE:
    for p in D["parts"]: calm(p,list(D["names"]))
def through(shift):
    """How far, at each angle round the neck, the collar still has to go out in the worst of the moments."""
    o=np.zeros(len(gs))
    for p in P["parts"]:
        V=p["V"]; u,ring,g,out=where(V); near=(ring<0.115)&(u>-0.045)
        if near.sum()<20: continue
        i=np.flatnonzero(near); V=V[i]+out[i]*shift(u[i],g[i])[:,None]; W=p["W"][i]
        for G,T in poses:
            S,_=carry(FV,FW,names,G,T); N=vnormals(S,tl); w=np.unique(tl); N=N*np.sign((N[w]*(S[w]-S[w].mean(0))).sum()); SS=sam(S); NN=sam(N); NN/=np.maximum(np.linalg.norm(NN,axis=1,keepdims=True),1e-9); Y,M=carry(V,W,P["names"],G,T); d,j=cKDTree(SS).query(Y,k=3); h=((Y[:,None]-SS[j])*NN[j]).sum(2).mean(1); need=np.where(d[:,0]<0.03,np.clip(GAP-h,0,0.025),0)
            for a_ in range(len(gs)): q=np.abs((g[i]-gs[a_]+180)%360-180)<4; o[a_]=max(o[a_],np.percentile(need[q],92) if q.sum()>3 else 0)
    return o
fall=lambda u: st(-0.060,-0.012,u); K=np.exp(-(((gs[:,None]-gs[None]+180)%360-180)/16.0)**2); K/=K.sum(1,keepdims=True)
shift=lambda u,g: np.interp(g,np.r_[gs-360,gs,gs+360],np.tile(amp,3))*fall(u)
for it in range(7):
    o=through(shift); print("round",it,"collar in the skin: %.1f mm at worst, %.1f on average"%(o.max()*1000,o.mean()*1000)); big=np.array([o[np.abs((gs-g+180)%360-180)<14].max() for g in gs]); amp=np.minimum(amp+K@big*0.8,MOST)
for D in [P]+MORE:
    for p in D["parts"]: u,ring,g,out=where(p["V"]); p["V"]=p["V"]+out*(shift(u,g)*st(0.170,0.110,ring))[:,None]
print("moved out by up to %.1f mm"%(amp.max()*1000))
for D,q in zip([P]+MORE,pout.split(",")): pickle.dump(D,open(q,"wb"))
