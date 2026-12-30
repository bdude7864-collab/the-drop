import sys, numpy as np
from prev import *
import arms as AR
from armlib import u0,f0
parts=AR.load(); D=AR.deltas(95,roll=float(sys.argv[2]) if len(sys.argv)>2 else 0.0)
side=sys.argv[1]; s=scene(sun=3.2,sky=0.8); mats={}
def mat(n):
    if n not in mats: mats[n]=material(n,"",(0.50,0.27,0.19)) if n=="Skins" or n=="Skin" else material(n,"T_Eli_"+n)
    return mats[n]
for p in parts:
    if p["side"]==side: add(AR.posed(p,D),p["T3"],p["UV"],mat(p["mat"]+("s" if p["mat"]=="Sleeve" else "")))
R1,t1=D["hand_l"]; f=R1@F_; t=R1@T_; pp=R1@P_; w=R1@H.wrist+t1; a=norm(R1@ROPE_A); g=R1@ROPE_P+t1; V,F=tube(g-a*0.4,g+a*0.4,0.00525); add(V,F,None,material("r","",(0.30,0.28,0.25)))
up=-u0*0.85+f*0.4; c=w-f*0.09
for i,(e,l,up_,ln) in enumerate(((up*0.30-f*0.22-pp*0.12,up*0.8+pp*0.3,up,34),(-pp*0.42+up*0.10-f*0.03,up*0.7-pp*0.4,up,40),(pp*0.40+up*0.16-f*0.05,up*0.7+pp*0.3+f*0.2,up,38))):
    shoot("q%d.png"%i,c+e,c,up_,lens=ln,res=(860,800),samples=20,sun_dir=tuple(l),sun=s)
from PIL import Image
im=[Image.open("q%d.png"%i).convert("RGB") for i in range(3)]; o=Image.new("RGB",(2580,800)); [o.paste(x,(i*860,0)) for i,x in enumerate(im)]; o.save("arm_%s.jpg"%side,quality=88)
