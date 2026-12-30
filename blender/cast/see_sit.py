"""python3 see_sit.py out.jpg callum|joyce|gareth [garment...] : somebody in the seat of bus 41, from three sides, with the seat, the rail or the wheel where they are in the bus."""
import sys, pickle, os, numpy as np
A=sys.argv; out,who=A[1:3]; gs=A[3:]; sys.path[:0]=["/home/claude/work/cloth","/home/claude/work/hands"]; N=who.capitalize(); sys.argv=["idle.py","/home/claude/work/cast/MH_%s_Body.fbx"%N,who+"_sit","/tmp/none.fbx"]; import idle; os.chdir("/home/claude/work/cloth")
from body import Body
b=Body("/home/claude/work/cast/MH_%s_Body.fbx"%N,who); sys.argv=["prevg.py","x",who]; src=open("prevg.py").read(); import bpy, prev; from prev import scene, shoot, add; from PIL import Image
exec(src[src.index("def material"):src.index("z0,z1=9,-9")]) if False else None
def skin(V,W,names,G,T):
    o=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i]; j=w>1e-4
        if j.any(): g,t=(G[n],T[n]) if n in G else (np.eye(3),np.zeros(3)); o[j]+=w[j,None]*(V[j]@g.T+t)
    return o/np.maximum(W.sum(1,keepdims=True),1e-6)
Ds=[pickle.load(open("out/%s_%s.pkl"%(who,g),"rb")) for g in gs]; ims=[]
for t in [float(q) for q in os.environ.get("AT","5.2").split(",")]:
    R,G,T,mv=idle.solve(t); s=scene(sun=3.0,sky=0.9); exec(src[src.index("def material"):src.index("z0,z1=9,-9")]); sk=prev.material("skin","",(0.45,0.26,0.19)); grey=prev.material("seat","",(0.10,0.12,0.18)); yel=prev.material("rail","",(0.55,0.33,0.02)); blk=prev.material("blk","",(0.02,0.02,0.02))
    for D in Ds:
        m=material(D["name"],D["name"])
        for p in D["parts"]: add(skin(p["V"],p["W"],D["names"],G,T),p["T"],p["UV"],m)
    bv=skin(b.V,b.W,b.names,G,T); f=b.T[(b.hand if Ds else np.ones(len(b.V),bool))[b.T].all(1)]; add(bv,f,None,sk); g,q=G["head"],T["head"]; gn,qn=G["neck_01"],T["neck_01"]; k=np.clip((b.FV[:,2]-b.h("neck_01")[2]-0.02)/0.10,0,1)[:,None]; fv=(b.FV@g.T+q)*k+(b.FV@gn.T+qn)*(1-k); ft=b.FT[(b.FV[b.FT][:,:,2].min(1)>b.h("neck_01")[2]-(0.03 if Ds else 9))]; add(fv,ft,None,sk)
    def bx(lo,hi,m,tilt=0.0,c=(0,0)):
        P=np.array([[x,y,z] for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])],float); a=np.radians(tilt); y,z=P[:,1]-c[0],P[:,2]-c[1]; P[:,1],P[:,2]=c[0]+y*np.cos(a)-z*np.sin(a)*-1,c[1]+z*np.cos(a)-y*np.sin(a); add(P,np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]),None,m)
    h=idle.SEAT[who+"_sit"]; bx((-0.21,-0.235,h-0.09),(0.21,0.215,h),grey); z0=h-0.03; bx((-0.21,0.150,z0),(0.21,0.250,z0+0.60),grey,9.0,(0.20,z0)); bx((-0.7,-1.1,-0.02),(0.7,0.5,0.0),prev.material("floor","",(0.2,0.2,0.2)))
    if who!="gareth": f_=0.634 if who=="callum" else 0.404; bx((-0.45,-f_-0.0145,1.115),(0.45,-f_+0.0145,1.145),yel); f2=1.01 if who=="callum" else 0.78; bx((-0.42,-f2+0.252,0.36),(0.42,-f2+0.313,1.07),grey,9.0,(-f2+0.20,0.47))
    else:
        a=np.linspace(0,2*np.pi,41); u=np.radians(32); C=np.array([0,-0.385,0.765]); ring=np.array([C+0.232*(np.cos(q)*np.array([0,-np.cos(u),np.sin(u)])+np.sin(q)*np.array([1.0,0,0])) for q in a]); n=np.array([0,np.sin(u),np.cos(u)]); V=[];F=[]
        for i,p in enumerate(ring): e=(p-C)/0.232; V+=[p+0.0155*(np.cos(w)*e+np.sin(w)*n) for w in np.linspace(0,2*np.pi,8,endpoint=False)]
        for i in range(40):
            for j in range(8): x0,x1,x2,x3=i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j; F+=[[x0,x1,x2],[x0,x2,x3]]
        add(np.array(V),np.array(F),None,blk); bx((-0.45,-1.0,0.42),(0.45,-0.55,0.55),grey); bx((-0.45,-1.0,0.18),(0.45,-0.70,0.42),grey)
    for c,e,d in(((0,-0.18,0.70),(0.55,-1,0.25),3.2),((0,-0.18,0.72),(1,-0.05,0.05),3.0),((0,-0.18,0.72),(-1,-0.12,0.15),3.0),((0,-0.12,0.98),(0.25,-1,0.20),1.7)): e=np.array(e,float); c=np.array(c); shoot("/tmp/i.png",c+e/np.linalg.norm(e)*d,c,(0,0,1),lens=62,res=(620,760),samples=int(os.environ.get("SPP","8")),sun_dir=(0.5,-0.7,0.9),sun=s); ims.append(Image.open("/tmp/i.png").convert("RGB"))
o=Image.new("RGB",(2480,760*(len(ims)//4))); [o.paste(x,(620*(i%4),760*(i//4))) for i,x in enumerate(ims)]; o.save(out,quality=86)
