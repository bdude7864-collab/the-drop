"""Where the skin of the head's mesh may be cut under the collar (td_ue_face_cut.py): python3 planes.py. Prints z0, slope (cm, y forward) and the neck bone, beside what is in use."""
import pickle, numpy as np, os
from body import Body
USED={"eli2":("Eli",156.84,-0.6207,151.3,-1.1),"moss":("Moss",149.71,-0.6193,144.3,-1.2),"looter":("Looter",155.04,-0.6211,149.5,-1.1),"ana":("Ana",138.80,-1.0,141.8,-2.1),"callum":("Callum",),"joyce":("Joyce",),"gareth":("Gareth",)}
for c,u in USED.items():
    b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%u[0],c); cn,n,r=b.neck(); h=b.h("neck_01")*100; g=[k for k in("jacket","hoodie","fieldjacket","cardigan","driverjacket") if os.path.exists("out/%s_%s.pkl"%(c,k))]
    s=n[1]/n[2]; top=None
    if g:
        D=pickle.load(open("out/%s_%s.pkl"%(c,g[0]),"rb")); hs=[]
        for p in D["parts"]:
            q=(p["V"]-cn); up=q@n; rad=np.linalg.norm(q-np.outer(up,n),axis=1); m=rad<0.10; hs.append(up[m].max() if m.any() else -9)
        top=max(hs)
    z0=(cn[2]+(cn[1]*n[1])/n[2])*100
    print(u, g, "plane through the neck's middle z0 %.2f slope %.4f"%(z0,s), "neck bone z %.1f y %.1f"%(h[2],-h[1]), "collar's top over it %.1f mm"%(1000*top) if top is not None else "", "-> z0 used minus that: %.2f"%(u[1]-z0) if len(u)>1 else "")
