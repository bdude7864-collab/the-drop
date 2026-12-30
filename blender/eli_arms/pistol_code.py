"""python3 pistol_code.py path/to/Source/TheDrop/Body/TDPistolGrips.cpp : puts the fitted numbers of grips.json into the game's code (the table Right and the table Left)."""
import sys, re, json, numpy as np
from pistol_fit import table, norm, HERE
D=json.load(open(HERE+"grips.json")); FLIP=np.array([1,-1,1.0])                                    # the fit has +y to the gun's left, Unreal to its right
NOTE=dict(left="round the right hand, the thumb forward along the frame",belt="at the magazine pouch on the belt, out of sight: this one in camera space",clip="a magazine in the hand: the foot in the palm, the index finger along its front",
          push="open, the heel under the magazine's foot",stop="the thumb on the slide stop")
def vec(x): return "FVector(%s)"%", ".join("%.4ff"%q if abs(q)>1e-5 else "0.f" for q in x)
def num(q): return ("%.1f"%q).replace("-0.0","0.0")+"f"
def row(k):
    if k=="belt": f=norm(np.array([0.35,0.05,-0.93])); t=np.array([0.75,0.55,0.35]); w,t,a=np.array([16.0,-17,-50]),norm(t-f*(t@f)),D["clip"]["angles"]
    else: g=D[k]; w,f,t,a=np.array(g["wrist"])*FLIP/10,np.array(g["F"])*FLIP,np.array(g["T"])*FLIP,g["angles"]
    return "\t{%s, %s, %s,\n\t\t{%s}}"%(vec(w),vec(f),vec(t),",\n\t\t\t".join("{"+", ".join("{"+", ".join(num(q) for q in j)+"}" for j in f_)+"}" for f_ in np.array(table(np.array(a)))))
p=sys.argv[1]; s=open(p,encoding="utf-8").read()
s=re.sub(r"const FGrip Right =\n.*?;\n",lambda m: "const FGrip Right =\n"+row("right")+";\n",s,count=1,flags=re.S)
s=re.sub(r"const FGrip Left\[5\] = \{\n.*?\};\n",lambda m: "const FGrip Left[5] = {\n"+",\n".join("\t// "+NOTE[k]+"\n"+row(k) for k in ("left","belt","clip","push","stop"))+"};\n",s,count=1,flags=re.S)
open(p,"w",encoding="utf-8",newline="\n").write(s)
