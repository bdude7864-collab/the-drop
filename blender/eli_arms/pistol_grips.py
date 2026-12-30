"""python3 pistol_grips.py right left clip push stop   -> grips.json, skins.pkl
Fits every way a hand holds the pistol or its magazine (in this order: each needs the ones before it). pistol_code.py then writes Body/TDPistolGrips.cpp from it,
pistol_see.py draws the hands on the gun from four sides, pistol_eyes.py what Eli sees, moment by moment."""
from pistol_fit import *
import fit as fit_
fit_.TB[:,1]/=np.linalg.norm(fit_.TB[:,1])
OUT=HERE+"grips.json"
def save(k,v): d=json.load(open(OUT)) if os.path.exists(OUT) else {}; d[k]=v; json.dump(d,open(OUT,"w"),indent=1)
A=norm(np.array([np.tan(np.radians(14)),0,1.0]))          # up the grip
def right():
    nat=[4,3,8,5, 52,0,74,42, 55,8,76,44, 57,14,78,44, 4,8,-30,6,6]
    f=Fit(True,gun,nat,(0.985,-0.05,-0.15),(0.15,0.01,0.99),(-100,-35,-6)); f.stiff=0.5; f.stay=0.12
    f.zone("palm",2.4,3.0); f.zone("middle_03",1.6); f.zone("ring_03",1.6); f.zone("pinky_03",1.4); f.zone("middle_02",1.2); f.zone("ring_02",1.2); f.zone("pinky_02",1.0); f.zone("index_03",1.2); f.zone("index_02",0.8); f.zone("thumb_03",1.0); f.zone("thumb_02",0.6)
    f.mark(np.array([64,35,12.0]),(-42,-1,26),(0.5,0.5,0.45)); f.mark("middle_02",(20,-6,-20.5),(0,0,0.35)); f.mark("ring_02",(10,-8,-41),(0,0,0.25)); f.mark("pinky_02",(4,-8,-61),(0,0,0.25)); f.mark("tip:index",(80,-21,33),(0,0.2,0.4)); f.mark("index_02",(35,-23,31),(0,0.15,0.3)); f.mark("tip:thumb",(34,22,33),(0.10,0.2,0.4)); f.mark("thumb_03",(8,22,33),(0.05,0.2,0.3))
    x=f.run(nfev=45); save("right",dict(f.result(),x=x.tolist())); return f
def with_right(D,extra=None):
    """The gun and what is already on it, as one field."""
    lo,hi=np.array([-75,-60,-100.0]),np.array([110,45,60.0]); r=Fit(True,gun,[0]*21,D["right"]["F"],D["right"]["T"],D["right"]["wrist"]); x=np.array(D["right"]["x"]); g_=r.G; r2=RIGHT(D); X=r2.skin(); T=g_.T[:,::-1]; N=vnormals(X,T); s=solid(X,N,r2.lines(),lo,hi)
    return (lambda P: np.minimum(gun(P),s(P))),s
def RIGHT(D):
    f=Fit(True,gun,[0]*21,(0.985,-0.05,-0.15),(0.15,0.01,0.99),(-100,-35,-6)); f.x=np.array(D["right"]["x"]); return f
def left(D):
    both,hand=with_right(D); nat=[46,2,52,28, 50,2,54,30, 53,6,56,32, 56,10,58,32, 2,-4,-20,4,4]
    f=Fit(False,both,nat,(0.86,-0.10,-0.50),(0.50,0.0,0.86),(-62,78,14)); f.stiff=0.35; f.stay=0.04; f.open=(30,25,12); f.settle=True
    f.zone("palm",2.2,4.0); f.zone("thumb_01",1.4,3.0)
    for k in ("index","middle","ring","pinky"):
        for j,w in (("_01",0.6),("_02",1.3),("_03",1.4)): f.zone(k+j,w,2.5)
    f.zone("thumb_03",1.2); f.zone("thumb_02",0.8)
    f.mark("tip:thumb",(62,22,31),(0.12,0.2,0.45)); f.mark("thumb_03",(38,23,30),(0.08,0.2,0.35)); f.mark("index_02",(36,-8,-21),(0.12,0.05,0.35)); f.mark("middle_02",(30,-10,-42),(0,0,0.15))
    x=f.run(nfev=45); save("left",dict(f.result(),x=x.tolist())); return f
f_=np.array([np.cos(np.radians(14)),0,-np.sin(np.radians(14))]); Y=np.array([0,1.0,0])          # ahead, square to the grip; the gun's left
def clip(D):
    """The magazine in the left hand: its foot in the palm, the index finger along its front, the thumb and the middle finger on its sides. Gun space, the magazine as it sits in the gun."""
    nat=[34,-2,16,8, 48,0,40,24, 56,4,60,34, 60,8,66,38, 14,4,-26,10,14]
    F=0.80*A+0.55*f_-0.22*Y; f=Fit(False,mag,nat,F,Y+0.15*A,(0,0,0)); f.at=np.array([-24,0,-72.0])-f.R0@np.array([60,9,13.0]); f.stiff=0.3; f.stay=0.05; f.open=(18,14,8); f.settle=True
    f.zone("palm",2.0,3.0); f.zone("index_03",1.6); f.zone("index_02",1.4); f.zone("thumb_03",1.6); f.zone("middle_03",1.6); f.zone("middle_02",1.2); f.zone("ring_03",0.9); f.zone("ring_02",0.7)
    f.mark("tip:index",(12,1,8),(0,0.3,0.06)); f.mark("index_02",(4,1,-28),(0,0.25,0)); f.mark("tip:thumb",(-22,16,-30),(0.06,0,0.06)); f.mark("tip:middle",(-16,-16,-14),(0.05,0,0.03))
    x=f.run(nfev=45); save("clip",dict(f.result(),x=x.tolist())); return f
def push(D):
    """The heel of the open hand under the magazine's foot."""
    both,hand=with_right(D); nat=[14,5,16,10, 12,1,14,9, 16,-2,18,10, 20,-6,22,12, 6,2,-20,12,16]
    F=0.93*f_-0.34*Y+0.10*A; f=Fit(False,both,nat,F,Y+0.36*f_,(0,0,0)); f.at=np.array([-32,0,-72.0])-f.R0@np.array([34,4,17.0]); f.stiff=0.6; f.stay=0.15; f.open=(14,14,8)
    f.zone("palm",2.4,3.0)
    x=f.run(nfev=30); x[22:27]=(6,2,-20,12,16); f.x=x                      # the thumb just hangs open
    save("push",dict(f.result(),x=x.tolist())); return f
def stop(D):
    """On its way back to the grip the left hand's thumb pushes the slide stop down."""
    both,hand=with_right(D); nat=[46,2,40,22, 50,2,42,24, 52,4,46,26, 55,8,50,28, -2,2,-10,8,16]
    f=Fit(False,both,nat,(0.86,-0.10,-0.50),(0.50,0.0,0.86),(-62,78,14)); f.stiff=0.12; f.stay=0.02; x0=np.array(D["left"]["x"]); x0[3:6]+=(-24,9,10); x0[16+6]+=0
    f.zone("thumb_03",1.6,2.0)
    for k in ("index","middle","ring","pinky"): f.zone(k+"_03",0.5,4.0)
    f.zone("palm",0.8,5.0); f.mark("tip:thumb",(31,19,50),(0.5,0.35,0.6)); f.mark("thumb_03",(12,27,50),(0.1,0.1,0.2))
    x=f.run(x0=x0,nfev=45); save("stop",dict(f.result(),x=x.tolist())); return f
if __name__=="__main__":
    S=pickle.load(open(HERE+"skins.pkl","rb")) if os.path.exists(HERE+"skins.pkl") else {}
    for n in sys.argv[1:]:
        f=right() if n=="right" else globals()[n](json.load(open(OUT))); S[n]=f.skin(); pickle.dump(S,open(HERE+"skins.pkl","wb"))
