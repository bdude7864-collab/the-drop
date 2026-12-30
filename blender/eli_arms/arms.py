"""Puts Eli's arms together: gloves, fingertips, knit cuffs, sleeves, watch; all on the left arm's bones, the right side mirrored."""
import pickle, os, numpy as np
from armlib import *
import glove3 as g3
from sleeve_make import rot
def load():
    G=pickle.load(open("game_gloves.pkl","rb")); L=pickle.load(open("game_sleeves.pkl","rb")); out=[]
    for side,var in (("L","whole"),("R","cut")):
        for g in G[var]: out.append(dict(side=side,name="glove",mat="Gloves",V=g["V"],T3=np.asarray(g["T"]),UV=np.asarray(g["UV"]),W=keep(H.names,g["W"])))
        for p in L[side]: out.append(dict(p,side=side))
    V,F,UV,W=g3.fingers(1); T=[];C=[]                      # they look outwards already; Blender shows a face from both sides, the engine does not
    for f,q in zip(F,UV):
        for k in range(1,len(f)-1): T.append((f[0],f[k],f[k+1])); C.append((q[0],q[k],q[k+1]))
    out.append(dict(side="R",name="fingertips",mat="Skin",V=V,T3=np.array(T),UV=np.array(C,float),W=keep(H.names,W)))
    if os.path.exists("game_watch.pkl"): out+=[dict(p,side="L") for p in pickle.load(open("game_watch.pkl","rb"))]
    return out
def deltas(flex=95.0,pose=None,roll=0.0):
    """Bone -> (R,t), world, left arm: the elbow bent to `flex`, the hand rolled by `roll` degrees about the forearm, the fingers closed."""
    D={}; R1=rot(AX,flex-REST); Rh=rot(AX,(flex-REST)/2); f=R1@f0
    def about(R,p,q): return (R,q-R@p)                                                                                        # takes p to q
    I=(np.eye(3),np.zeros(3)); w=R1@(W0-E)+E
    for n in BN: D[n]=I
    D["lowerarm_l"]=about(R1,E,E); D["lowerarm_correctiveRoot_l"]=about(Rh,E,E)
    for n,k in (("lowerarm_twist_02_l",0.42),("lowerarm_twist_01_l",0.85)): R=rot(f,roll*k)@R1; p=H.bones[n]["head"]; D[n]=about(R,p,R1@(p-E)+E)
    Rw=rot(f,roll)@R1; hand=about(Rw,W0,w); fd=g3.deltas(pose or g3.POSE); D["hand_l"]=hand
    for n in BN:
        if n in fd and n!="hand_l" and not n.startswith("lowerarm") and not n.startswith("upperarm"): R,t=fd[n]; D[n]=(hand[0]@R,hand[0]@t+hand[1])
    return D
def posed(p,D):
    A=np.zeros((len(p["V"]),3,3)); t=np.zeros((len(p["V"]),3))
    for n,i in IX.items():
        w=p["W"][:,i]
        if w.any(): A+=w[:,None,None]*D[n][0]; t+=w[:,None]*D[n][1]
    return np.einsum("nij,nj->ni",A,p["V"])+t
