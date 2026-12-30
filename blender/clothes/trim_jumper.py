"""python3 trim_jumper.py : what is left of Lena's jumper after dress.py: neck and chest in the open jacket. The hem goes (in the trousers it came through them, and no
jacket shows it), the cuffs go too: thin rings they looked like bracelets, and the sign on the inside of her left wrist has to be seen; points no triangle uses are dropped."""
import pickle, numpy as np
f="out/lena_jumper.pkl"; D=pickle.load(open(f,"rb")); out=[]
for p in D["parts"]:
    V,T=p["V"],p["T"]; c=V[T].mean(1); k=~((c[:,2]<0.94)&(np.abs(c[:,0])<0.30))&~(np.abs(c[:,0])>0.38)
    if not k.any(): continue
    T=T[k]; uv=p["UV"][k]; u,i=np.unique(T,return_inverse=True); q=dict(p); q["V"]=V[u]; q["T"]=i.reshape(T.shape); q["UV"]=uv; q["W"]=p["W"][u]
    if "C" in q: q["C"]=p["C"][k]
    out.append(q); print(len(V),"->",len(u),"points,",len(T),"triangles",q["V"].min(0).round(3),q["V"].max(0).round(3))
D["parts"]=out; pickle.dump(D,open(f,"wb"),protocol=4)
