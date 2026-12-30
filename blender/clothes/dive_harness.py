"""python3 dive_harness.py [lenad] : what a cave diver wears over the dry suit: a harness of one length of 50 mm webbing with D rings, a weight belt with lead on it, a strap between the legs. The belt draws
the suit in. The functions are those of harness.py. Reads out/<cache>_{jacket,workpants}.pkl (as dress.py left them: .free.pkl), writes them back, out/<cache>_{webbing,metal}.pkl and
out/<cache>_places.pkl: where weights, valves and the set on the back belong (blender/sump42/td_sump42_dive.py puts them there)."""
import sys, os, pickle, numpy as np
cache=sys.argv[1] if len(sys.argv)>1 else "lenad"; WHO={"lenad":"Lena","elid":"Eli"}[cache]
src=open("/home/claude/work/cloth/harness.py").read(); cut=src.index("# ------------------------------------------------ the harness\n"); src=src[:cut]
src=src.replace('cache=sys.argv[1]; FBX={','cache="%s"; FBX={"%s":"/home/claude/work/cast/MH_%s_Body.fbx",'%(cache,cache,WHO)).replace('OWNER="Theo" if cache=="theo2" else "Eli"','OWNER="Eli"').replace('BARE or cinch(Q["parts"],l["c"]','True or cinch(Q["parts"],l["c"]').replace("rb=np.minimum(smooth(rb,3)+0.0115,","rb=np.minimum(smooth(rb,3)+0.0150,")
src=src.replace("inside=False,r0=0.42)","inside=False,r0=0.262)")                     # her forearms hang further out than that
exec(compile(src,"harness.py","exec"))
J["parts"]=[p for i,p in enumerate(J["parts"]) if i==0 or cache!="lenad" or p["V"][:,2].mean()<b.h("neck_01")[2]-0.03]          # the hood covers the collar: only one of the two is there
# the sleeves end tight: the cuff of the glove goes over them
from shell import arm_coord
La={sd: 1000*(np.linalg.norm(b.h("lowerarm_"+sd)-b.h("upperarm_"+sd))+np.linalg.norm(b.h("hand_"+sd)-b.h("lowerarm_"+sd))) for sd in "lr"}; AM=b.fore|b.hand; kA=cKDTree(b.V[AM]); VA,NA=b.V[AM],b.N[AM]
for i,p in enumerate(J["parts"]):
    for sd,sg in(("l",1),("r",-1)):
        s_,d_=arm_coord(b,p["V"],sd); m=(p["V"][:,0]*sg>0)&(s_>La[sd]-125)&(d_<120)
        if not m.any(): continue
        k=np.clip((s_[m]-(La[sd]-120))/60,0,1); k=k*k*(3-2*k)
        for _ in range(3): d,j=kA.query(p["V"][m],k=6); nn=NA[j].mean(1); nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-6); h=((p["V"][m]-VA[j].mean(1))*nn).sum(1); goal=0.0052 if i==0 else 0.0030; p["V"][m]=p["V"][m]+nn*((goal-h)*k*0.9)[:,None]
n=96; th=np.linspace(0,2*np.pi,n,endpoint=False); le=np.cross(belt["ax"],belt["fr"]); ring=lambda r,o=0.0: belt["c"]+(np.cos(th)*(r+o))[:,None]*belt["fr"]+(np.sin(th)*(r+o))[:,None]*le; PL={}
def at(P,q): return np.linalg.norm(P-np.asarray(q),axis=1).argmin()
def stiff(w,bone): w["W"]=np.repeat(np.eye(len(names))[names.index(bone)][None],len(w["V"]),0)
def onto(q): h=B.find_nearest(Vector(tuple(map(float,q))),0.6); return np.array(h[0]),np.array(h[1])
def cast(q,d,far=0.6): h=B.ray_cast(Vector(tuple(map(float,q))),Vector(tuple(map(float,nrm(np.asarray(d,float))))),far); return np.array(h[0]) if h[0] is not None else None
R=ring(rb); ax_=(belt["c"],belt["ax"])
wc,wt,wn,_=strap((R+belt["ax"]*0.004)[::4],0.050,closed=True,stiff=5,lift=0.0030,axis=ax_); [stiff(w,"pelvis") for w in WEB[:1]]                       # the belt with the lead
f=at(wc,wc.mean(0)+[0,-0.3,0]); PL["belt"]=(wc,wt,wn); k=at(wc,wc.mean(0)+[0.030,-0.3,0]); buckle(wc[f]+wn[f]*0.002,wt[f],wn[f],0.032,0.030,0.0028)
# the harness: from the plate over the shoulders, past the armpits, back to the plate; a belt of its own a hand higher than the lead
zs=b.h("upperarm_l")[2]; zb2=zb+0.062; ax2=nrm(np.array([0,0.04,1.0])); fr2=nrm(np.array([0,-1.0,0.04])); c2=np.array([0,belt["c"][1],zb2]); r2=smooth(around(B,c2,ax2,fr2,inside=True,r0=0.30)+0.0035,4); le2=np.cross(ax2,fr2); P2=c2+(np.cos(th)*r2)[:,None]*fr2+(np.sin(th)*r2)[:,None]*le2
hc,ht,hn,_=strap(P2[::4],0.050,closed=True,stiff=6,lift=0.0022,axis=(c2,ax2)); f2=at(hc,hc.mean(0)+[0,-0.3,0]); buckle(hc[f2]+hn[f2]*0.002,ht[f2],hn[f2],0.032,0.026,0.0028)
for sg in(1,-1): o=at(hc,hc.mean(0)+[0.30*sg,-0.16,0]); dring(hc[o],np.array([0,0,1.0]),hn[o],0.027,0.030,0.0030)
back=[]
for sg in(1,-1):
    P=[]
    for x,z,d in((0.056,zs-0.125,-1),(0.080,zs-0.045,-1),(0.100,zs+0.022,-1)): h=cast([x*sg,0.45,z],[0,-1,0]); P.append(h+[0,0.006,0])
    h=cast([0.112*sg,b.h("clavicle_l")[1]+0.004,zs+0.30],[0,0,-1]); P.append(h+[0,0,0.006])
    for x,z in((0.110,zs+0.012),(0.108,zs-0.060),(0.112,zs-0.130)): h=cast([x*sg,-0.45,z],[0,1,0]); P.append(h+[0,-0.006,0])
    h=cast([0.40*sg,-0.075,zs-0.205],[-sg,0.10,0]); h=h if h is not None and abs(h[0])<0.20 else onto([0.145*sg,-0.09,zs-0.205])[0]; P.append(h); o=at(hc,hc.mean(0)+[0.24*sg,0.06,0]); P.append(onto([0.150*sg,-0.02,zs-0.265])[0]); P.append(hc[o]+[0,0,0.004])
    C,t,N,S=strap(P,0.050,stiff=7,lift=0.0030); o=at(C,[0.093*sg,-0.2,zs-0.030]); dring(C[o],-t[o] if t[o][2]>0 else t[o],N[o],0.027,0.032,0.0030); PL["chest_ring_"+("l" if sg>0 else "r")]=C[o]; back.append(C[0])
# between the legs: from the belt in front to the belt behind
q0,q1=wc[f],wc[at(wc,wc.mean(0)+[0,0.3,0])]; low=b.h("thigh_l")[2]-0.075; P=[q0+[0,-0.004,-0.020]]+[cast([0.0,-0.5,z],[0,1,0]) for z in np.linspace(q0[2]-0.06,low+0.035,4)]; P=[p for p in P if p is not None]; h=cast([0.0,-0.01,low-0.30],[0,0,1]); P+= [h+[0,0,-0.004]] if h is not None else []; Q_=[cast([0.0,0.5,z],[0,-1,0]) for z in np.linspace(low+0.035,q1[2]-0.06,4)]; P+=[p for p in Q_ if p is not None]+[q1+[0,0.004,-0.020]]; strap(P,0.050,stiff=9,lift=0.0040,reach=0.05); dring(q1+[0,0.012,-0.055],np.array([0,0,1.0]),np.array([0,1.0,0]),0.027,0.030,0.0030)
# places for what is hard: five pieces of lead, the valve on the chest, the valve on the left arm, the back
PL["lead"]=[]; 
for a in(38,62,298,322,120,240): d=np.cos(np.radians(a))*belt["fr"]+np.sin(np.radians(a))*le; o=at(wc,wc.mean(0)+d*0.4); PL["lead"].append((wc[o],wt[o],wn[o]))
h=cast([0.030,-0.45,zs-0.150],[0,1,0]); PL["inflate"]=(h,onto(h)[1]); S_,E_=b.h("upperarm_l"),b.h("lowerarm_l"); q=S_+(E_-S_)*0.40; u=nrm(E_-S_); d=nrm(np.array([0.72,-0.10,0.69])-(np.array([0.72,-0.10,0.69])@u)*u); h=cast(q+d*0.25,-d,0.3); PL["dump"]=(h,d); PL["back"]=dict(plate=np.mean(back,0),wall=[(z,cast([x,0.5,z],[0,-1,0])) for z in np.linspace(zb+0.02,zs+0.02,9) for x in(0.0,0.09,-0.09)]); PL["zs"]=zs; PL["zb"]=zb
def merge(L):                                                                               # one part each, so that the kit stays light
    n=np.cumsum([0]+[len(p["V"]) for p in L]); return [dict(V=np.vstack([p["V"] for p in L]),T=np.vstack([np.asarray(p["T"])+k for p,k in zip(L,n)]),UV=np.concatenate([p["UV"] for p in L]),W=np.vstack([p["W"] for p in L]))]
pickle.dump(J,open("out/%s_jacket.pkl"%cache,"wb"),protocol=4); pickle.dump(Q,open("out/%s_workpants.pkl"%cache,"wb"),protocol=4)
for k,P_,nm in(("webbing",WEB,"Lena_DiveWeb"),("metal",MET,"Eli_Metal")): pickle.dump(dict(parts=merge(P_),names=names,name=nm,density=1),open("out/%s_%s.pkl"%(cache,k),"wb"),protocol=4); print(k,"triangles",sum(len(p["T"]) for p in P_))
pickle.dump(PL,open("out/%s_places.pkl"%cache,"wb")); print("back plate",PL["back"]["plate"].round(3),"rings",PL["chest_ring_l"].round(3))
