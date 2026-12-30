"""python3 creased_sleeves.py lena waxed [0.85] : of what folds.py made only the sleeves are kept, from the armpit to a hand's breadth before the cuff; the trunk keeps the fall that shell.py gave it."""
import sys, numpy as np
c,g=sys.argv[1:3]; much=float(sys.argv[3]) if len(sys.argv)>3 else 0.85; f="out/%s_%s.npz"%(c,g); D=dict(np.load(f,allow_pickle=True)); X0=np.load(f.replace(".npz",".flat.npz"),allow_pickle=True)["X"]; s,arm=D["s"],D["arm"]; end=s[arm].max(); k=np.clip((s-85)/70,0,1)*np.clip((end-22-s)/60,0,1)*arm; k=k*k*(3-2*k)*much
d=D["X"]-X0; l=np.linalg.norm(d,axis=1); d*=np.minimum(1,0.045/np.maximum(l,1e-9))[:,None]
F=D["F"]; e=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,3]],F[:,[3,0]]]),1),axis=0); e=e[e[:,0]!=e[:,1]]; e=np.concatenate([e,e[:,::-1]]); n=np.bincount(e[:,0],minlength=len(k)).clip(1)
for _ in range(12): k=0.5*k+0.5*np.bincount(e[:,0],k[e[:,1]],len(k))/n
D["X"]=X0+d*k[:,None]; np.savez(f,**D); print("sleeves creased: %.1f mm on the average of the arms"%(1000*np.linalg.norm(d*k[:,None],axis=1)[arm].mean()))
