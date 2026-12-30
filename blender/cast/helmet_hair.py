"""python3 helmet_hair.py Lena [Priya Hana] : the hair that shows below a helmet's rim, cut from the cards that her MetaHuman has (review/q/helmet_hair, brought out by unreal/Python/td_ue_helmet_hair.py),
in the space of her body, like the helmets: the game puts it on the head bone. What lies under the shell and the band is thrown away, the ends go a little way in under the band, and what grows
near band and straps is pressed as flat as they leave room. Writes export/HelmetHair/SM_<Name>_HelmetHair_LOD<n>.fbx; no more than 3000 triangles."""
import sys, os, glob, pickle, numpy as np, bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
CAST="/home/claude/work/cast/"; FROM="/mnt/user-data/uploads/THE_DROP/export/HelmetHair/"; OUT="/home/claude/work/hhair/pc/export/HelmetHair/"; KEEP="/home/claude/work/hhair/cache/"; os.makedirs(KEEP,exist_ok=True)     # MH_<Name>_Face.fbx and eli_helmet.pkl; the cards; what this writes
sys.path[:0]=[p for p in ("/home/claude/work/tools",os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","tools")) if os.path.exists(os.path.join(p,"insideout.py"))]
from insideout import weld, parts
unit=lambda n: n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-15)
STEP=3; IN=0.007; LEVELS=((2,2950),(3,1500),(4,700))                                         # each level of the piece: which level of her cards it is cut from, and how many triangles it may have
TIE={"Priya":0.022,"Hana":0.022}                                                              # the wardrobe's tail stands further off her neck than that: it is left out, her kit has a plait (Priya) or a tail (Hana) of its own
LIFT={"Priya":0.008,"Hana":0.008}                                                             # the ring that holds her plait stands 8 mm into the shell's rim behind: her piece fits the helmet as it sits and so much higher (ATDPerson::HatShift)
def face(name):
    """All meshes of the face file: V, T, UV per corner, slot names and slot of every triangle; and the rest place of the head bone."""
    f=KEEP+name+"_face.pkl"
    if os.path.exists(f): return pickle.load(open(f,"rb"))
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=CAST+"MH_%s_Face.fbx"%name,automatic_bone_orientation=False); arm=next(o for o in bpy.data.objects if o.type=="ARMATURE"); h=np.array((arm.matrix_world@arm.data.bones["head"].head_local)[:]); out=[]
    for o in [o for o in bpy.data.objects if o.type=="MESH"]:
        me=o.data; me.calc_loop_triangles(); V=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",V); M=np.array(o.matrix_world); V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3]; n=len(me.loop_triangles); T=np.zeros(n*3,int); me.loop_triangles.foreach_get("vertices",T); L=np.zeros(n*3,int); me.loop_triangles.foreach_get("loops",L); u=np.zeros(len(me.loops)*2); me.uv_layers[0].data.foreach_get("uv",u); s=np.zeros(n,int); me.loop_triangles.foreach_get("material_index",s); out.append(dict(name=o.name,V=V,T=T.reshape(-1,3),UV=u.reshape(-1,2)[L].reshape(-1,3,2),slots=[m.name if m else "" for m in me.materials],s=s))
    d=dict(head=h,meshes=out); pickle.dump(d,open(f,"wb"),protocol=4); return d
def helmet(name,which="eli_helmet",size=0.97):
    """The rope helmet as the game sets it on somebody else's head: parts (V,T,UV,slot)."""
    me,his=face(name)["head"],face("Eli")["head"]; return [(p[0]*size+me-his*size,np.asarray(p[1]),p[2],p[3]) for p in pickle.load(open(CAST+which+".pkl","rb"))]
def cards(name,lod):
    """The hair cards of her MetaHuman: points (metres, her body's space), triangles, all UV sets per corner."""
    f=KEEP+"%s_cards%d.pkl"%(name,lod)
    if os.path.exists(f): return pickle.load(open(f,"rb"))
    p=glob.glob(FROM+"%s_Hair_*_CardsMesh_Group0_LOD%d.fbx"%(name,lod))[0]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=p); o=[o for o in bpy.data.objects if o.type=="MESH"][0]; me=o.data; me.calc_loop_triangles(); M=np.array(o.matrix_world); V=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",V); V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3]; n=len(me.loop_triangles); T=np.zeros(n*3,int); me.loop_triangles.foreach_get("vertices",T); L=np.zeros(n*3,int); me.loop_triangles.foreach_get("loops",L); U={}
    for l in me.uv_layers: u=np.zeros(len(me.loops)*2); l.data.foreach_get("uv",u); U[l.name]=u.reshape(-1,2)[L].reshape(-1,3,2)
    T=T.reshape(-1,3); T=T[:,::-1] if np.linalg.det(M[:3,:3])<0 else T; U={k:(v[:,::-1] if np.linalg.det(M[:3,:3])<0 else v) for k,v in U.items()}; N=np.zeros(len(me.loops)*3); me.corner_normals.foreach_get("vector",N); d=dict(V=V,T=T,U=U,N=N.reshape(-1,3)[L].reshape(-1,3,3)@np.linalg.inv(M[:3,:3]),colours=[a.name for a in me.color_attributes]); pickle.dump(d,open(f,"wb"),protocol=4); return d
def tree(V,T): return BVHTree.FromPolygons([tuple(v) for v in V.tolist()],[tuple(t) for t in T.tolist()])
class Head:
    def __init__(s,name):
        F=face(name)["meshes"][0]; s.V,s.T=F["V"],F["T"]; keep=s.V[s.T][:,:,2].min(1)>0; s.T=s.T[keep]; s.B=tree(s.V,s.T); P=s.V[s.T]; n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); s.N=np.zeros_like(s.V); [np.add.at(s.N,s.T[:,k],n) for k in range(3)]; w=np.unique(np.round(s.V*1e5).astype(np.int64),axis=0,return_inverse=True)[1].ravel(); a=np.zeros((w.max()+1,3)); np.add.at(a,w,s.N); s.N=unit(a[w])
        H=helmet(name); s.hat=H; up=LIFT.get(name,0.0); H=H+[(p[0]+[0,0,up],*p[1:]) for p in H] if up else H; n0=len(s.hat); at=np.cumsum([0]+[len(p[0]) for p in H]); s.HV=np.vstack([p[0] for p in H]); s.HT=np.vstack([p[1]+k for p,k in zip(H,at)]); s.HB=tree(s.HV,s.HT); B=[H[i+k] for i in (0,2,3,4,5) for k in range(0,len(H),n0)]; at=np.cumsum([0]+[len(p[0]) for p in B]); s.BB=tree(np.vstack([p[0] for p in B]),np.vstack([p[1]+k for p,k in zip(B,at)])); s.c=np.array([0.0,(H[0][0][:,1].min()+H[0][0][:,1].max())/2])
        # how low the band reaches (what lies on the head: band, pad, knob), for every direction; smoothed, it is the line under which hair is seen
        V=np.vstack([H[len(H)-n0+i][0] for i in (3,4,5)]); a=s.az(V); n=360//STEP; r=np.full(n,np.nan)
        for j in range(n): m=np.abs((a-j*STEP+180)%360-180)<STEP; r[j]=V[m][:,2].min() if m.any() else np.nan
        k=np.isfinite(r); r=np.interp(np.arange(n),np.flatnonzero(k),r[k],period=n); s.low=np.convolve(np.r_[r[-4:],r,r[:4]],np.ones(9)/9,"valid")
    def az(s,V): return np.degrees(np.arctan2(V[:,0]-s.c[0],-(V[:,1]-s.c[1])))%360
    def rim(s,V): return np.interp(s.az(V)/STEP,np.arange(len(s.low)+1),np.r_[s.low,s.low[0]])
    def skin(s,V):
        p=np.zeros_like(V); n=np.zeros_like(V)
        for i,v in enumerate(V):
            h=s.B.find_nearest(Vector(v)); f=s.T[h[2]]; p[i]=h[0]; A,E,G=s.V[f]; q=np.array(h[0]); w=np.array([np.linalg.norm(np.cross(E-q,G-q)),np.linalg.norm(np.cross(G-q,A-q)),np.linalg.norm(np.cross(A-q,E-q))]); n[i]=w@s.N[f]
        return p,unit(n)
    def room(s,p,n,reach=0.03):
        """How far the hair at a place on the skin may stand off it: up to what the helmet has there, and near a strap or the band in a slope that rises from it."""
        a=unit(np.cross(n,np.where(np.abs(n[:,2:])<0.9,[[0,0,1.0]],[[1.0,0,0]]))); b=np.cross(n,a); r=np.full(len(p),reach)
        for d in (0.0,0.004,0.008):
            for t in ([0.0] if d==0 else np.arange(8)*np.pi/4):
                q=p+(a*np.cos(t)+b*np.sin(t))*d
                for i in range(len(p)):
                    h=s.HB.ray_cast(Vector(q[i]-n[i]*0.0005),Vector(n[i]),reach)
                    if h[0] is not None: r[i]=min(r[i],max(h[3]-0.0005,0)+d*0.9)
        return r
def cut(V,T,U,own,keep):
    """The triangles where keep (one number per point) is above nothing; those on the line are cut there, with their pictures."""
    nv=[];nu=[]; k=keep[T]; whole=(k>=0).all(1); nv.append(V[T[whole]]); nu.append(U[whole]); no=list(own[whole])
    for j in np.flatnonzero(~whole&(k>0).any(1)):
        P,Q,s=V[T[j]],U[j],k[j]; o=[]
        for a in range(3):
            b=(a+1)%3
            if s[a]>=0: o.append((P[a],Q[a]))
            if (s[a]>=0)!=(s[b]>=0): t=s[a]/(s[a]-s[b]); o.append((P[a]+(P[b]-P[a])*t,Q[a]+(Q[b]-Q[a])*t))
        for a in range(1,len(o)-1): nv.append(np.array([[o[0][0],o[a][0],o[a+1][0]]])); nu.append(np.array([[o[0][1],o[a][1],o[a+1][1]]])); no.append(own[j])
    return np.concatenate(nv),np.concatenate(nu),np.array(no)
def straighter(V,T,U,own,off):
    """A card is a ribbon, row after row of two points. Rows that lie on the way from the row before to the row after, but for off metres, are left out."""
    nt,nu,no=[],[],[]
    for o in np.unique(own):
        m=np.flatnonzero(own==o); t,u=T[m],U[m]; q={}
        for a,b in zip(t.ravel(),u.reshape(-1,2)): q.setdefault(int(a),b)
        ids=np.array(list(q)); uv=np.array([q[i] for i in ids]); rows={}
        for i,b in zip(ids,uv): rows.setdefault(round(float(b[1]),3),[]).append((float(b[0]),i))
        rows=[sorted(rows[k]) for k in sorted(rows)]
        if len(m)<4 or len(rows)*2!=len(ids) or any(len(r)!=2 for r in rows) or len(m)!=2*(len(rows)-1): nt.append(t); nu.append(u); no.append(np.full(len(t),o)); continue
        R=np.array([[r[0][1],r[1][1]] for r in rows]); X=V[R]; keep=[0,len(R)-1]; todo=[(0,len(R)-1)]
        while todo:
            a,b=todo.pop()
            if b-a<2: continue
            L=np.linalg.norm(np.diff(X[a:b+1].mean(1),axis=0),axis=1); w=np.r_[0,np.cumsum(L)]/max(L.sum(),1e-9); d=np.linalg.norm(X[a:b+1]-(X[a][None]*(1-w)[:,None,None]+X[b][None]*w[:,None,None]),axis=2).max(1); k=int(d.argmax())
            if d[k]>off: keep.append(a+k); todo+=[(a,a+k),(a+k,b)]
        k=sorted(keep); f0=np.cross(V[t[:,1]]-V[t[:,0]],V[t[:,2]]-V[t[:,0]]).sum(0); tt=[]
        for a,b in zip(k[:-1],k[1:]): tt+=[(R[a][0],R[a][1],R[b][1]),(R[a][0],R[b][1],R[b][0])]
        tt=np.array(tt); tt=tt if (np.cross(V[tt[:,1]]-V[tt[:,0]],V[tt[:,2]]-V[tt[:,0]]).sum(0)@f0)>0 else tt[:,::-1]; nt.append(tt); nu.append(np.array([[q[int(i)] for i in x] for x in tt])); no.append(np.full(len(tt),o))
    return np.concatenate(nt),np.concatenate(nu),np.concatenate(no)
def worth(P,own,head,sky=26):
    """How much of every card is seen from outside: rays from its faces to the world, fainter behind every other card they pass, none through the helmet."""
    i=np.arange(sky)+0.5; a,b=np.arccos(1-2*i/sky),np.pi*(1+5**0.5)*i; D=np.stack([np.cos(b)*np.sin(a),np.sin(b)*np.sin(a),np.cos(a)],1); c=P.mean(1); n=unit(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])); B=tree(P.reshape(-1,3),np.arange(len(P)*3).reshape(-1,3)); s=np.zeros(len(P))
    for j in range(len(P)):
        for d in D[(D@n[j]>0.15)&(D[:,2]<0.75)]:
            if head.HB.ray_cast(Vector(c[j]+n[j]*1e-4),Vector(d),0.4)[0] is not None: continue
            o=Vector(c[j]+n[j]*2e-5); k=0
            while k<6:
                h=B.ray_cast(o,Vector(d),0.2)
                if h[0] is None: break
                k+=1; o=h[0]+Vector(d)*2e-5
            s[j]+=0.55**k
    ar=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1); m=own.max()+1; return np.bincount(own,s*ar,m)/np.maximum(np.bincount(own,minlength=m),1)
def join(P,U,N):
    """Corners that agree in place, picture and normal become one point again."""
    k=np.c_[np.round(P.reshape(-1,3)*1e6),np.round(U.reshape(-1,2)*1e5)].astype(np.int64); at,i=np.unique(k,axis=0,return_index=True,return_inverse=True)[1:]; return P.reshape(-1,3)[at],i.ravel().reshape(-1,3),U,N.reshape(-1,3)[at]
def piece(name,lod,head,most=2950):
    c=cards(name,lod); V,T,U=c["V"],c["T"],c["U"]["UVmap_0"]; W,k=weld(V,T,1e-5); own=parts(W,k)
    low=np.full(own.max()+1,9.0); np.minimum.at(low,own,V[T][:,:,2].min(1)); T,U,own=(x[low[own]<head.low.max()+IN] for x in (T,U,own))              # cards that lie under the shell as a whole
    use=np.unique(T); m=-np.ones(len(V),int); m[use]=np.arange(len(use)); V,T=V[use],m[T]; p,n=head.skin(V); h=((V-p)*n).sum(1); side=V-p-n*h[:,None]
    if name in TIE:                                                                            # the wardrobe's tail: every card that hangs behind the place where it is bound
        far=np.zeros(own.max()+1); np.maximum.at(far,own,h[T].max(1)); k_=far[own]<TIE[name]; T,U,own=T[k_],U[k_],own[k_]
    r=head.room(p,n); below=head.rim(V)-V[:,2]; f=np.clip(below/0.020,0,1); f=f*f*(3-2*f); h=np.where(h>0,h*(0.35+0.65*f),h); h=np.minimum(h,r); X=p+n*h[:,None]+side*np.where(h>0,1,1)[:,None]
    for _ in range(3):                                                                         # nothing of it stands outside of the band or of a strap: it is drawn in to where there is room
        for i in range(len(X)):
            d=p[i]-X[i]; l=np.linalg.norm(d)
            if l>4e-4: g=head.HB.ray_cast(Vector(X[i]),Vector(d/l),l); X[i]=np.array(g[0])+d/l*7e-4 if g[0] is not None else X[i]
            d=np.array([head.c[0]-X[i][0],head.c[1]-X[i][1],0.0]); l=np.linalg.norm(d); g=head.HB.ray_cast(Vector(X[i]),Vector(d/l),0.035); X[i]=np.array(g[0])+d/l*7e-4 if g[0] is not None else X[i]          # above an ear the nearest skin is the ear's
    for off in (0.0004,0.0008,0.0012,0.0018):
        t,u,o=straighter(X,T,U,own,off); P,Q,O=cut(X,t,u,o,below+IN); a=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1); P,Q,O=P[a>1e-9],Q[a>1e-9],O[a>1e-9]
        if len(P)<most*1.12: break
    e=P.mean(1); d=unit(np.c_[head.c[None]-e[:,:2],np.zeros(len(e))]); out=np.array([head.BB.ray_cast(Vector(e[i]),Vector(d[i]),0.045)[0] is not None for i in range(len(e))]); P,Q,O=P[~out],Q[~out],O[~out]          # what is still outside the band
    full=len(P); U=Q
    if len(P)>most: w=worth(P,O,head); at=np.argsort(-w); n_=np.bincount(O,minlength=len(w)); ok=np.zeros(len(w),bool); ok[at[np.cumsum(n_[at])<=most]]=True; P,U=P[ok[O]],U[ok[O]]
    q,nq=head.skin(P.mean(1)); fn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); back=(fn*nq).sum(1)<0; P[back]=P[back][:,::-1]; U[back]=U[back][:,::-1]      # every card shows its front to the outside
    _,nc=head.skin(P.reshape(-1,3)); fn=unit(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])); N=unit(nc.reshape(-1,3,3)*0.75+fn[:,None]*0.25)
    print(name,"level",lod,"cards' triangles",len(c["T"]),"-> below the band",full,"(rows left out to %.1f mm)"%(off*1000),"kept",len(P),"stands off the skin by up to %.1f mm"%(h.max()*1000),"from z %.3f to %.3f"%(P[...,2].min(),P[...,2].max()),flush=True); return join(P,U,N)
def write(name,i,q):
    """SM_<Name>_HelmetHair_LOD<i>.fbx, in metres in the space of her body, with normals that lean towards those of the skin."""
    V,T,U,N=q; bpy.ops.wm.read_factory_settings(use_empty=True); nm="SM_%s_HelmetHair"%name; me=bpy.data.meshes.new(nm); me.from_pydata(V.tolist(),[],T.tolist()); l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",U.reshape(-1,2).astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth",[True]*len(T)); me.materials.append(bpy.data.materials.new("MI_Hair_Cards")); me.normals_split_custom_set_from_vertices(N.tolist())
    o=bpy.data.objects.new(nm,me); bpy.context.scene.collection.objects.link(o); o.select_set(True); bpy.context.view_layer.objects.active=o; os.makedirs(OUT,exist_ok=True); f=OUT+"%s_LOD%d.fbx"%(nm,i); bpy.ops.export_scene.fbx(filepath=f,use_selection=True,object_types={"MESH"},apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="FACE",add_leaf_bones=False,path_mode="STRIP"); return f
if __name__=="__main__":
    for name in sys.argv[1:]:
        H=Head(name)
        for i,(l,most) in enumerate(LEVELS):
            q=piece(name,l,H,most)
            write(name,i,q); pickle.dump(q,open(KEEP+"%s_piece%d.pkl"%(name,i),"wb"),protocol=4)
