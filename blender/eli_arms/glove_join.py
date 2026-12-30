import pickle, numpy as np, cv2
g={};p=[]
for v in ("whole","cut"): a=pickle.load(open("half_%s.pkl"%v,"rb")); g.update(a[0]); p.append(a[1:])
for i,k in enumerate(("BC","N","ORM")): cv2.imwrite("tex/T_Eli_Gloves_%s.png"%k,np.vstack([p[0][i],p[1][i]])[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,3])
pickle.dump(g,open("game_gloves.pkl","wb"),protocol=4); print({k:sum(len(q["T"]) for q in x) for k,x in g.items()},p[0][0].shape)
