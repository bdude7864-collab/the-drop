"""python3 prevb.py out.jpg <cache> <garment> x y z size : close-ups of one garment from three sides."""
import sys, pickle, numpy as np, bpy
sys.path.insert(0,"/home/claude/work/hands")
import prev
from prev import scene, shoot, add
from PIL import Image
A=sys.argv; out,cache,g=A[1:4]; c=np.array(list(map(float,A[4:7]))); sz=float(A[7]); sys.argv=["prevg.py","x",cache]
src=open("prevg.py").read(); a=src.index("def material"); b=src.index("z0,z1=9,-9"); s=scene(sun=3.0,sky=0.9); exec(src[a:b])
for n in g.split("+"):
    D=pickle.load(open("out/%s_%s.pkl"%(cache,n),"rb")); m=material(n,D["name"])
    for p in D["parts"]: add(p["V"],p["T"],p["UV"],m)
ims=[]
for i,(e,l) in enumerate((((0.55,-1,0.30),(0.5,-0.7,0.9)),((-1,-0.25,0.15),(-0.8,-0.5,0.9)),((0.4,1,0.35),(0.6,0.7,0.9)))):
    e=np.array(e); e=e/np.linalg.norm(e)*sz*2.6; shoot("out/b%d.png"%i,c+e,c,(0,0,1),lens=80,res=(860,860),samples=24,sun_dir=l,sun=s); ims.append(Image.open("out/b%d.png"%i).convert("RGB"))
o=Image.new("RGB",(2580,860)); [o.paste(x,(i*860,0)) for i,x in enumerate(ims)]; o.save(out,quality=88)
