"""python3 rope_lena.py [look] : Dr Lena Ward for the rope (4.5): a caver's sit harness over her waxed jacket and her tucked trousers, belt, leg loops, a central maillon, a chest strap, a croll,
a hand ascender with its foot loop, two cow's tails. The straps, the way they pull the cloth in and the gear come from harness.py (Theo's harness): its tools are run here for her body.
Reads out/lena_{waxed,tucked,jumper,boots}.pkl, writes out/lenar_{jacket,workpants,jumper,boots,webbing,mudweb,metal,maillon,g_croll,g_handascender}.pkl and out/lenar_places.pkl."""
import sys, os, pickle, numpy as np
os.chdir("/home/claude/work/cloth"); sys.path.insert(0, "/home/claude/work/cloth")
for a, b in (("waxed", "jacket"), ("tucked", "workpants"), ("jumper", "jumper"), ("boots", "boots")):
    open("out/lenar_%s.pkl" % b, "wb").write(open("out/lena_%s.pkl" % a, "rb").read())
    if b in ("jacket", "workpants") and os.path.exists("out/lenar_%s.free.pkl" % b): os.remove("out/lenar_%s.free.pkl" % b)
src = open("harness.py").read(); cut = "# ------------------------------------------------ the harness\n"; tools = src[:src.index(cut)]
def swap(s, a, b, n=1): assert s.count(a) == n, (s.count(a), a); return s.replace(a, b)
tools = swap(tools, '"rigger":"/home/claude/work/cast/MH_Carrick_Body.fbx"}', '"rigger":"/home/claude/work/cast/MH_Carrick_Body.fbx","lenar":"/home/claude/work/cast/MH_Lena_Body.fbx"}')
tools = swap(tools, 'OWNER="Theo" if cache=="theo2" else "Eli"', 'OWNER="Lena"')
tools = swap(tools, '(0.245 if OWNER=="Eli" else 0.330 if sg<0 else 0.300)', '0.262')
tools = tools.replace('OWNER=="Theo" or cache=="rigger"', 'True')                              # belt and leg loops are stiff rings here too
old = tools[tools.index("def tree(parts):"):tools.index("def ray(B,o,d")]                          # the sleeves hang beside her: no strap may take them for the body
tools = swap(tools, old, """def tree(parts):
    V=np.vstack([p["V"] for p in parts]); n=np.cumsum([0]+[len(p["V"]) for p in parts]); T=np.vstack([np.asarray(p["T"])+k for p,k in zip(parts,n)]); far=np.vstack([p["W"] for p in parts])[:,[i for i,q in enumerate(names) if q.startswith(("upperarm","lowerarm","hand"))]].sum(1)>0.42
    V=V.copy(); V[far]+=[0,0,50.0]; T=T[~far[T].any(1)]; return BVHTree.FromPolygons([tuple(map(float,v)) for v in V],[tuple(map(int,t)) for t in T]),V,T
""")
sys.argv = ["harness.py", "lenar"]; exec(compile(tools, "harness.py", "exec"), globals())
rest = src[src.index(cut):]
exec(compile(rest[rest.index("def hang(name"):rest.index("BRC=[]")], "harness.py", "exec"), globals())
exec(compile(rest[rest.index("def ring_(open_):"):rest.index('if __name__=="__main__" and BARE:')], "harness.py", "exec"), globals())
def at(P, q): return np.linalg.norm(P - np.asarray(q), axis=1).argmin()
def stiff(w, bone): w["W"] = np.repeat(np.eye(len(names))[names.index(bone)][None], len(w["V"]), 0)
def onto(q): h = B.find_nearest(Vector(tuple(map(float, q))), 0.6); return np.array(h[0])
def mix(a, b, t): return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * t
MUD = []                                                                                       # the leg loops lie in every puddle: a sheet of their own
def muddy(n0): MUD.extend(WEB[n0:]); del WEB[n0:]
n = 96; th = np.linspace(0, 2 * np.pi, n, endpoint=False); le = np.cross(belt["ax"], belt["fr"])
R = belt["c"] + (np.cos(th) * rb)[:, None] * belt["fr"] + (np.sin(th) * rb)[:, None] * le
ax_ = (belt["c"], belt["ax"])
strap(np.concatenate([R[18:79]])[::3], 0.078, thick=0.0065, u=(0.505, 0.745), stiff=7, lift=0.0006, axis=ax_)      # the pad behind
bc, bt, bn, _ = strap(R[::4], 0.045, closed=True, stiff=6, lift=0.0042, axis=ax_)
[stiff(w, "pelvis") for w in WEB[:2]]
front = bc[at(bc, bc.mean(0) + [0, -0.3, 0])]; rear = bc[at(bc, bc.mean(0) + [0, 0.3, 0])]; places = dict(front=front, belt=bc, beltn=bn)
for sg in (1, -1):
    o = at(bc, front + [0.072 * sg, 0.02, 0]); buckle(bc[o], bt[o], bn[o])
eye = []                                                                                       # where the straps of the two halves end: the maillon goes through
for l in legs:
    lx = np.cross(l["ax"], l["fr"]); P = l["c"] + (np.cos(th) * l["r"])[:, None] * l["fr"] + (np.sin(th) * l["r"])[:, None] * lx; sg = l["sg"]; bone = "thigh_l" if sg > 0 else "thigh_r"
    n0 = len(WEB); C, t, N, S = strap(P[::4], 0.045, closed=True, stiff=5, reach=0.050, lift=0.0014); stiff(WEB[-1], bone); m0 = len(MET)
    o = at(C, C.mean(0) + [0.25 * sg, -0.16, 0]); buckle(C[o], t[o], N[o]); stiff(MET[-1], bone); stiff(MET[-2], bone)
    a = C[at(C, C.mean(0) + [-0.05 * sg, -0.4, 0.0])]; q = C[at(C, C.mean(0) + [0.02 * sg, 0.4, 0])]
    top = front + [0.016 * sg, -0.012, -0.020]                                                      # in front both go up to the maillon
    strap([a + [0.004 * sg, 0.004, -0.018], a + [0, -0.012, 0.010], mix(a, top, 0.45) + [0.002 * sg, -0.018, 0], mix(a, top, 0.8) + [0, -0.012, 0], top + [0, 0, 0.012]], 0.030, u=(0.505, 0.745), stiff=6, lift=0.0030)
    r_ = bc[at(bc, rear + [0.080 * sg, 0, 0])]
    strap([r_ + [0, 0.010, 0.012], mix(r_, q, 0.4) + [0.004 * sg, 0.030, 0], mix(r_, q, 0.75) + [0.003 * sg, 0.020, 0], q + [0, 0.010, -0.012]], 0.025, u=(0.505, 0.745), stiff=6)
    muddy(n0)
    # gear loops: cord that sags from the belt
    for a0, a1 in ((58, 98), (104, 146)):
        g = [belt["c"] + (np.cos(np.radians(x)) * belt["fr"] + np.sin(np.radians(x)) * sg * le) * (np.interp((x * sg) % 360 / 360 * n, np.arange(n + 1), np.append(rb, rb[0])) + 0.016) for x in np.linspace(a0, a1, 6)]
        sag = np.array([0, 1, 1.45, 1.45, 1, 0]) * 0.032
        tube([p + nrm((p - belt["c"]) * [1, 1, 0]) * 0.35 * s - [0, 0, s + 0.016] for p, s in zip(g, sag)], 0.0040, mat=WEB, u=(0.76, 0.99), W=lambda V: np.repeat(np.eye(len(names))[names.index("pelvis")][None], len(V), 0))
        places["loop_%s_%d" % ("l" if sg > 0 else "r", a0)] = np.mean(g[2:4], 0) + nrm((np.mean(g[2:4], 0) - belt["c"]) * [1, 1, 0]) * 0.016 - [0, 0, 0.062]
# the maillon, the croll on it, and the strap that keeps the croll up
MA = ring_(False); mid = front + np.array([0, -0.0165, -0.0100]); places["maillon"] = mid
zs = b.h("upperarm_l")[2]; belly = lambda z, x=0.0: onto((x, -0.35, z))
cz = mid[2] + 0.052 + 0.055; cr = belly(cz) + [0, -0.030, 0]; cr[1] = min(cr[1], mid[1] + 0.012); cr[0] = 0.0
hang("Croll", np.array([[0, -1.0, 0], [1, 0, 0], [0, 0, 1]]), cr, 7000); places["croll"] = cr
S0 = cr + [0, 0.012, 0.060]; places["S0"] = S0
back = onto((0, 0.35, zs - 0.13)) + [0, 0.004, 0]
for sg in (1, -1):                                                                              # a figure of eight: over one shoulder, across the back, under the other arm and home
    P = [S0 + [0.008 * sg, 0.004, -0.004], onto((0.040 * sg, -0.30, S0[2] + 0.075)) + [0, -0.006, 0], onto((0.078 * sg, -0.28, zs - 0.075)) + [0, -0.008, 0], onto((0.118 * sg, -0.13, zs + 0.05)) + [0, -0.006, 0.006], onto((0.126 * sg, 0.02, zs + 0.13)) + [0, 0, 0.008],
         onto((0.104 * sg, 0.15, zs + 0.03)) + [0, 0.008, 0.004], back + [0.004 * sg, 0.004, 0], onto((-0.105 * sg, 0.24, zs - 0.215)) + [0, 0.008, 0], onto((-0.26 * sg, 0.03, zs - 0.262)) + [-0.006 * sg, 0, 0], onto((-0.15 * sg, -0.22, zs - 0.262)) + [-0.003 * sg, -0.006, 0],
         onto((-0.060 * sg, -0.30, S0[2] + 0.030)) + [0, -0.006, 0], S0 + [-0.008 * sg, 0.004, -0.002]]
    C, t, N, S = strap(P, 0.025, thick=0.0022, u=(0.505, 0.745), stiff=6, lift=0.0016)
    if sg > 0: o = at(C, onto((0.060, -0.29, S0[2] + 0.11))); buckle(C[o], t[o], N[o], 0.018, 0.013, 0.0018)
tube([S0 + [x, y, z] for x, y, z in ((-0.011, -0.002, -0.012), (0.011, -0.002, -0.012), (0.014, 0.0, 0.004), (0.009, 0.002, 0.016), (-0.009, 0.002, 0.016), (-0.014, 0.0, 0.004))], 0.0030, closed=True)      # the small link between the two
# ------------------------------------------------ the things on it
def krab(c, up, out, long=0.108, r=0.0051):
    """A karabiner of dull alloy with a screw gate; c its middle, up along it, out the side its gate is on."""
    up = nrm(np.asarray(up, float)); out = nrm(np.asarray(out, float) - (np.asarray(out, float) @ up) * up); k = long / 0.108; m0 = len(MET)
    q = np.array([[20, 50], [2, 54], [-16, 49], [-25, 34], [-26, 0], [-26, -34], [-17, -49], [2, -54], [21, -48], [29, -33]], float) * k / 1000
    tube([c + out * x + up * z for x, z in q], r, seg=12)
    tube([c + out * x * k / 1000 + up * z * k / 1000 for x, z in ((19.5, 50.5), (23, 42), (25.4, 8), (28, -26), (29.4, -34))], r * 0.82, seg=12)
    tube([c + out * x * k / 1000 + up * z * k / 1000 for x, z in ((24.2, 21), (25.6, 4), (27.2, -14))], r * 1.36, seg=14)
    return m0
def rope(P, r, bone=None, lst=None):
    """bone: rigid with it; else it goes with the cloth under it."""
    lst = WEB if lst is None else lst
    tube(P, r, seg=10, mat=lst, u=(0.76, 0.99), W=(lambda V: weigh(V, False)) if bone is None else (lambda V: np.repeat(np.eye(len(names))[names.index(bone)][None], len(V), 0)))
def knot(c, up, r, long=0.055):
    """A barrel knot: turns that lie close about the rope."""
    up = nrm(np.asarray(up, float)); a = nrm(np.cross(up, [0.3, 0.9, 0.1])); d = np.cross(up, a); s = np.linspace(0, 1, 60)
    tube([c + up * (x - 0.5) * long + (np.cos(x * 5 * 2 * np.pi) * a + np.sin(x * 5 * 2 * np.pi) * d) * r * 1.55 for x in s], r * 0.98, seg=8, mat=WEB, u=(0.76, 0.99))
    tube([c + up * (x - 0.5) * (long + 0.016) for x in (0, 0.5, 1)], r * 1.5, seg=8, mat=WEB, u=(0.76, 0.99))
out_ = lambda p: nrm((p - belt["c"]) * [1, 1, 0])
bot = mid + np.array([0, -0.004, -0.036])                                                       # the lowest point of the maillon
for sg, key, sag in ((1, "loop_l_58", 0.115), (-1, "loop_r_58", 0.165)):                             # two cow's tails, clipped back to the belt while she does not need them
    e = places[key]; o = out_(e); k0 = e + o * 0.012 - [0, 0, 0.040]
    m0 = krab(k0, [0, 0, 1.0], np.cross([0, 0, 1.0], o) * sg); [stiff(MET[i], "pelvis") for i in range(m0, len(MET))]
    lo = k0 - [0, 0, 0.054]; s = np.linspace(0, 1, 12); A_, B_ = bot + [0.007 * sg, -0.006, 0.0], lo
    P = np.array([mix(A_, B_, x) for x in s]); P[:, 2] -= sag * (4 * s * (1 - s)) ** 0.9; mid_ = P.copy()
    for i in range(1, 11):                                                                          # it lies on the thigh, not in it
        h = B.ray_cast(Vector((P[i][0], P[i][1] - 0.30, P[i][2])), Vector((0, 1.0, 0)), 0.6)
        if h[0] is not None: P[i][1] = min(P[i][1], h[0][1] - 0.0075)
        d_ = nrm((P[i] - [P[i][0] * 0.4, belt["c"][1], P[i][2]]) * [1, 1, 0]); g = B.find_nearest(Vector(tuple(P[i])), 0.2)
        if g[0] is not None and np.linalg.norm(np.array(g[0]) - P[i]) < 0.0075: P[i] = np.array(g[0]) + d_ * 0.0085
    rope(P, 0.0049); knot(P[1] * 0.5 + P[0] * 0.5 + [0, -0.001, -0.012], P[1] - P[0], 0.0049, 0.044); knot(mix(P[-1], P[-2], 0.75), P[-1] - P[-2], 0.0049, 0.044)
    tube([lo + np.array(x) for x in ((0, 0, -0.030), (0.008, 0, -0.012), (0.010, 0, 0.006), (0, 0, 0.012), (-0.010, 0, 0.006), (-0.008, 0, -0.012), (0, 0, -0.030))], 0.0049, seg=8, mat=WEB, u=(0.76, 0.99), W=lambda V: np.repeat(np.eye(len(names))[names.index("pelvis")][None], len(V), 0))
side = lambda sg, a, m=0.040: belt["c"] + (np.cos(np.radians(a)) * belt["fr"] + np.sin(np.radians(a)) * sg * le) * (np.interp((a * sg) % 360 / 360 * n, np.arange(n + 1), np.append(rb, rb[0])) + m)
# the hand ascender hangs at her right side, its cord and the foot loop taken up in a hank below it
o = nrm((side(-1, 118) - belt["c"]) * [1, 1, 0]); f_ = np.cross(o, [0, 0, 1.0]); M_ = np.column_stack([o, f_ * (1 if np.dot(np.cross(o, f_), [0, 0, -1.0]) > 0 else -1), [0, 0, -1.0]]); zz = np.linspace(belt["c"][2] - 0.02, belt["c"][2] - 0.30, 15); far_ = max(1.0 - (ray(B, np.array([belt["c"][0], belt["c"][1], z_]) + o * 1.0 + f_ * w_, -o, 1.0)[1] or 1.0) for z_ in zz for w_ in (-0.035, 0.0, 0.035))
at_ = np.array([belt["c"][0], belt["c"][1], belt["c"][2] - 0.202]) + o * (far_ + 0.026); print("ascender %.3f from the axis of the belt" % (far_ + 0.026))
hang("HandAscender", M_, at_, 9000, "pelvis"); places["asc_belt"] = (M_, at_)
nm0, nw0 = len(MET), len(MUD)                                                                   # from here on: what is only there while the ascender hangs at the belt
e = places["loop_r_104"]; m0 = krab(e + out_(e) * 0.008 - [0, 0, 0.034], [0, 0, 1.0], np.cross([0, 0, 1.0], out_(e)), 0.092, 0.0045); [stiff(MET[i], "pelvis") for i in range(m0, len(MET))]
c0 = e + out_(e) * 0.016 - [0, 0, 0.080]; side_ = np.cross([0, 0, 1.0], out_(e))
for i, (dx, lz) in enumerate(((-0.020, 0.30), (0.004, 0.335), (0.022, 0.27))):                          # the cord in three bights
    P = [c0 + [0, 0, 0.004], c0 + side_ * (dx * 0.7 - 0.010) + out_(e) * 0.006 - [0, 0, lz * 0.45], c0 + side_ * (dx - 0.006) - [0, 0, lz * 0.92], c0 + side_ * dx - [0, 0, lz], c0 + side_ * (dx + 0.012) - [0, 0, lz * 0.9], c0 + side_ * (dx * 0.7 + 0.012) + out_(e) * 0.010 - [0, 0, lz * 0.4], c0 + [0, 0, 0.002]]
    P = np.array(P)
    for j in range(len(P)):
        g = B.find_nearest(Vector(tuple(P[j])), 0.3); v = P[j] - np.array(g[0]); 
        if v @ out_(e) < 0.007: P[j] = P[j] + out_(e) * (0.008 - v @ out_(e))
    rope(P, 0.0030, lst=MUD)
rope([c0 + side_ * x * 0.9 + out_(e) * 0.016 - [0, 0, 0.055 + z] for x, z in ((-0.030, 0.0), (0.0, -0.004), (0.030, 0.002))], 0.0034, lst=MUD)
for nm, lst, k in (("Lena_Webbing", WEB, "webbing"), ("Lena_MudWebbing", MUD, "mudweb"), ("Lena_RopeMetal", MET, "metal"), ("Lena_Maillon", MA, "maillon"), ("Lena_MudWebbing", MUD[:nw0], "mudweb0"), ("Lena_RopeMetal", MET[:nm0], "metal0")): write(k, lst, nm)
OUT_ = "lenar"
pickle.dump(J, open("out/lenar_jacket.pkl", "wb"), protocol=4); pickle.dump(Q, open("out/lenar_workpants.pkl", "wb"), protocol=4); pickle.dump(places, open("out/lenar_places.pkl", "wb"))
print({k: (np.round(v, 3).tolist() if isinstance(v, np.ndarray) and v.ndim == 1 else "") for k, v in places.items()})
