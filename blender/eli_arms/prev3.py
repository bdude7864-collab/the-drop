import sys, numpy as np
from PIL import Image
from prev import *
import arms as AR
from armlib import u0,f0
parts=AR.load(); D=AR.deltas(95); ims=[]
for side in "LR":
    s=scene(sun=3.2,sky=0.8); mats={}
    def mat(n):
        if n not in mats: mats[n]=material(n,"",(0.50,0.27,0.19)) if n=="Skin" else material(n,"T_Eli_"+n)
        return mats[n]
    for p in parts:
        if p["side"]==side: add(AR.posed(p,D),p["T3"],p["UV"],mat(p["mat"]+("s" if p["mat"]=="Sleeve" else "")))
    R1,t1=D["hand_l"]; f=R1@F_; t=R1@T_; pp=R1@P_; w=R1@H.wrist+t1; c=w-f*0.035
    shoot("c0.png",c-pp*0.36-t*0.05,c,f,lens=62,res=(900,900),samples=24,sun_dir=tuple(-pp*0.8+f*0.3+t*0.4),sun=s); ims.append(Image.open("c0.png").convert("RGB"))
    shoot("c1.png",c+pp*0.34+t*0.12,c-f*0.03,f,lens=52,res=(900,900),samples=24,sun_dir=tuple(pp*0.8+f*0.3+t*0.4),sun=s); ims.append(Image.open("c1.png").convert("RGB"))
o=Image.new("RGB",(3600,900)); [o.paste(x,(i*900,0)) for i,x in enumerate(ims)]; o=o.resize((2400,600)); o.save("close.jpg",quality=90)
