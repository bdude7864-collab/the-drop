"""python3 ink_at.py Lena [mm up from the wrist] : where the small tattoo sits, on the inside of the left wrist, in the rest pose of Unreal's mesh (centimetres, y the other way round):
TD_InkAt (its middle and how strong it is), TD_InkU (its point), TD_InkV (across). Prints one entry for unreal/Python/td_ink.json, which td_ue_face_cut.py reads."""
import sys, json, numpy as np
A=sys.argv[:]; who=A[1]; up=float(A[2]) if len(A)>2 else 24.0; sys.argv=["x"]
from body import *
b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%who,who.lower()); h=b.h; E,H=h("lowerarm_l"),h("hand_l"); f=nrm(H-E); F0=nrm(h("middle_01_l")-H); T0=h("index_01_l")-h("pinky_01_l"); T0=nrm(T0-(T0@F0)*F0); P0=np.cross(F0,T0); P0=P0 if P0@(h("index_03_l")-h("index_01_l"))>0 else -P0
n=nrm(P0-(P0@f)*f); c=H-f*up/1000; q=b.V-c; a=q@f; m=(np.abs(a)<0.006)&(np.linalg.norm(q,axis=1)<0.05); s=q[m]@n; side=np.linalg.norm(q[m]-np.outer(s,n)-np.outer(a[m],f),axis=1); k=side<0.009; top=np.median(np.sort(s[k])[-6:]); p=c+n*top; U=-f; V=np.cross(U,n)
w=lambda v,g=100.0,x=0.0: [round(float(v[0])*g,4),round(-float(v[1])*g,4),round(float(v[2])*g,4),x]
print(json.dumps({who:{"TD_InkAt":w(p,100.0,1.0),"TD_InkU":w(U,1.0),"TD_InkV":w(V,1.0)}}),"thick",round(float(top)*1000,1),"mm from the axis")
