import sys, os, numpy as np, bpy
sys.path.insert(0,"/home/claude/work/hands"); sys.path.insert(0,"/home/claude/work/cloth"); os.chdir("/home/claude/work/cloth"); import prev; from prev import scene, shoot, add; from body import Body; from PIL import Image
n,c=sys.argv[1:3]; b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%n,c); s=scene(sun=3,sky=0.9); d=np.load("/tmp/helm.npz"); add(d["V"],d["T"],None,prev.material("w","",(0.6,0.6,0.58))); add(b.FV,b.FT,None,prev.material("skin","",(0.45,0.26,0.19))); ims=[]; z=b.h("head")[2]+0.07
for e in ((0.0,-1,0.05),(1,0,0.05),(0.5,-1,0.0),(0.3,1,0.05)): e=np.array(e); q=np.array([0,-0.02,z]); shoot("/tmp/h.png",q+e/np.linalg.norm(e)*1.1,q,(0,0,1),lens=80,res=(600,600),samples=12,sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/h.png").convert("RGB"))
o=Image.new("RGB",(2400,600)); [o.paste(x,(600*i,0)) for i,x in enumerate(ims)]; o.save("/home/claude/work/cast/helm.jpg",quality=88)
