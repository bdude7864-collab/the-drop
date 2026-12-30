"""The bones that Eli's arms keep, and the weights of what lies on the forearm and the upper arm."""
import numpy as np
from handlib import Hand, FINGERS, norm
H=Hand("l"); S,E,W0=(H.h(n) for n in ("upperarm","lowerarm","hand")); f0=norm(W0-E); u0=norm(E-S); LF=np.linalg.norm(W0-E)*1000; LU=np.linalg.norm(E-S)*1000
AX=norm(np.cross(u0,f0)); REST=np.degrees(np.arccos(u0@f0))
ARM=["clavicle","upperarm","upperarm_twist_01","upperarm_twist_02","lowerarm","lowerarm_correctiveRoot","lowerarm_twist_02","lowerarm_twist_01","hand"]
ARM+=[f+"_metacarpal" for f in FINGERS[:4]]+[f+"_0%d"%i for f in FINGERS for i in (1,2,3)]+[f+"_0%d_half"%i for f in FINGERS for i in (1,2,3) if (f,i)!=("thumb",1)]
BN=[n+"_l" for n in ARM]; IX={n:i for i,n in enumerate(BN)}
def keep(names,W):
    """Weights on all of the MetaHuman's bones -> on the ones we keep: a dropped bone gives its share to its nearest kept parent."""
    out=np.zeros((len(W),len(BN)))
    for i,n in enumerate(names):
        q=n
        while q not in IX: q=H.bones[q]["parent"] or "clavicle_l"
        out[:,IX[q]]+=W[:,i]
    return out
def ramp(x,k,nm,out):
    x=np.clip(x,k[0],k[-1])
    for a in range(len(k)-1): t=(x-k[a])/(k[a+1]-k[a]); m=(t>=0)&(t<=1)&((x<k[a+1])|(a==len(k)-2)); t=t*t*(3-2*t)*0.5+t*0.5; out[np.flatnonzero(m),IX[nm[a]+"_l"]]+=1-t[m]; out[np.flatnonzero(m),IX[nm[a+1]+"_l"]]+=t[m]
def fore(s):
    """s = mm behind the wrist. The roll of the hand reaches the elbow bit by bit."""
    W=np.zeros((len(s),len(BN))); ramp(LF-s,[0.04*LF,0.33*LF,0.67*LF,LF-32,LF-5],["lowerarm","lowerarm_twist_02","lowerarm_twist_01","lowerarm_twist_01","hand"],W); return W/W.sum(1,keepdims=True)
def sleeve(a):
    """a = mm along the arm from the elbow, minus towards the shoulder. The elbow's own bone turns half way."""
    W=np.zeros((len(a),len(BN))); ramp(a,[-0.95*LU,-0.60*LU,-0.30*LU,-34,-8,8,34,0.36*LF,0.67*LF,LF],["upperarm","upperarm_twist_01","upperarm_twist_02","upperarm","lowerarm_correctiveRoot","lowerarm_correctiveRoot","lowerarm","lowerarm_twist_02","lowerarm_twist_01","lowerarm_twist_01"],W); return W/W.sum(1,keepdims=True)
