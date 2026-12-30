"""python3 front.py : what the harness did to Eli's whole suit (dive_harness.py elid) is done to its front, which has been painted by itself (TD_FRONT=1 dress.py elid ...) -> out/elid_front_*.pkl"""
import pickle, numpy as np
from scipy.spatial import cKDTree
for g in("jacket","workpants"):
    a,b=(pickle.load(open("out/elid_%s%s.pkl"%(g,k),"rb")) for k in("_whole.free","_whole")); F=pickle.load(open("out/elid_%s.pkl"%g,"rb")); A=np.vstack([p["V"] for p in a["parts"]]); B=np.vstack([p["V"] for p in b["parts"]]); k=cKDTree(A)
    for p in F["parts"]: d,j=k.query(p["V"],k=5); w=1/(d+1e-4)**2; w/=w.sum(1,keepdims=True); p["V"]=p["V"]+np.einsum("nk,nkj->nj",w,(B-A)[j])
    pickle.dump(F,open("out/elid_front_%s.pkl"%g,"wb"),protocol=4); print(g,sum(len(p["T"]) for p in F["parts"]),"triangles, moved by %.1f mm at most"%(np.linalg.norm(B-A,axis=1).max()*1000))
