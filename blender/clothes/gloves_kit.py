"""python3 gloves_kit.py eli2 : the gloves of the first-person arms (blender/eli_arms) made lighter for the whole figure, with their finger bones; the jacket's
cuffs are eased over them. Writes out/<cache>_gloves.pkl and out/<cache>_tips.pkl, and the jacket back."""
import sys, os, pickle, numpy as np
sys.path.insert(0,"/home/claude/work/hands"); here=os.getcwd(); cache=sys.argv[1]
import arms as AR
from arms import load, BN
import glove_tex as gt
from scipy.spatial import cKDTree
os.chdir("/home/claude/work/hands"); parts=load(); os.chdir(here)
J=pickle.load(open("out/%s_jacket.pkl"%cache,"rb")); main=J["names"]; both=[*BN,*[n[:-2]+"_r" for n in BN]]; names=main+[n for n in both if n not in main]; ix={n:i for i,n in enumerate(names)}; out={"gloves":[],"tips":[]}
for p in parts:
    if p["mat"] not in("Gloves","Skin"): continue
    v,t,u=np.asarray(p["V"],float).copy(),np.asarray(p["T3"]).copy(),np.asarray(p["UV"],float).copy(); r=0.36 if len(t)>4000 else 0.6
    if len(t)>300: v,t,u=gt.decimate(v,t,u,r); t=np.asarray(t).copy(); u=np.asarray(u).copy()
    w=np.asarray(p["W"])[cKDTree(p["V"]).query(v)[1]]; R=p["side"]=="R"
    if R: v[:,0]*=-1; t=t[:,::-1]; u=u[:,::-1]
    W=np.zeros((len(v),len(names)))
    for k,n in enumerate(BN): W[:,ix[n[:-2]+"_r" if R else n]]+=w[:,k]
    out["tips" if p["mat"]=="Skin" else "gloves"].append(dict(V=v,T=t,UV=u,W=W))
for k,nm in(("gloves","Eli_Gloves"),("tips","Skin")): pickle.dump(dict(parts=out[k],names=names,name=nm),open("out/%s_%s.pkl"%(cache,k),"wb"),protocol=4); print(k,"tris",sum(len(p["T"]) for p in out[k]),"parts",len(out[k]))
GV=np.vstack([p["V"] for p in out["gloves"]]); from body import vnormals
GT=np.vstack([p["T"]+n for p,n in zip(out["gloves"],np.cumsum([0]+[len(p["V"]) for p in out["gloves"]]))]); GN=vnormals(GV,GT); kd=cKDTree(GV); moved=0
for p in J["parts"]:
    for _ in range(3):
        d,j=kd.query(p["V"],k=6,distance_upper_bound=0.06); ok=np.isfinite(d).all(1)
        if not ok.any(): break
        q=p["V"][ok]; n=GN[j[ok]].mean(1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6); h=((q-GV[j[ok]].mean(1))*n).sum(1); push=np.clip(0.0035-h,0,0.02); moved=max(moved,push.max()); p["V"][ok]=q+n*push[:,None]
pickle.dump(J,open("out/%s_jacket.pkl"%cache,"wb"),protocol=4); print("cuffs eased by up to %.1f mm"%(moved*1000))
