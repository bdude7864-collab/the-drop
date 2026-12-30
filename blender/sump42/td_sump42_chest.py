"""THE DROP - mission 4.2 "The Sump": what Eli sees when he looks down at himself, and what lies in his hand: a slate and a line marker.
python3 td_sump42_chest.py [suit loop handset bottle reel hung slate marker]        writes export/sump42/SM_Sump42_Chest_*.fbx, SM_Sump42_Slate.fbx, SM_Sump42_Marker.fbx, T_Sump42_Chest_*, T_Sump42_Slate_*

The pieces on his chest belong together, in one frame: the origin is the point between his eyes, x ahead, y to the right, z up as Unreal has it. They are modelled round his body at rest
(MH_Eli_Body, cache elid of blender/clothes: shell.py drytop and drylegs, dress.py, dive_harness.py) and moved there at the end. at(x, y, z) takes a place in his frame in centimetres.
The shapes that he has in common with Dr Ward come out of td_sump42_dive.py. Slate and marker have frames of their own.
"""
import math
import os
import pickle
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_sump42_dive as D  # noqa: E402
from td_sump42_dive import AXIS, CLOTH, FB, F, G, K, PI, SILT, TAU, V3, clamp, corrugated, fbm, rot, sm, spline, strap, unit  # noqa: E402

rng = np.random.default_rng


class Eli(D.Lena):
    def __init__(self):
        from mathutils.bvhtree import BVHTree
        sys.path[:0] = [CLOTH, "/home/claude/work/hands"]
        here = os.getcwd()
        os.chdir(CLOTH)
        from body import Body
        b = self.b = Body(D.CAST + "MH_Eli_Body.fbx", "elid")
        os.chdir(here)
        self.tree = lambda V, T: BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(map(int, t)) for t in T])
        self.wear = {k: pickle.load(open(CLOTH + "out/elid_%s.pkl" % g, "rb")) for k, g in (("jacket", "jacket_whole"), ("workpants", "workpants_whole"), ("webbing", "webbing"), ("metal", "metal"))}
        self.suit = self.of("jacket", "workpants", "webbing")
        self.front = {g: pickle.load(open(CLOTH + "out/elid_front_%s.pkl" % g, "rb")) for g in ("jacket", "workpants")}
        self.places = pickle.load(open(CLOTH + "out/elid_places.pkl", "rb"))
        self.eye = np.load("/home/claude/work/crowd/heads/Eli.npz")["FACIAL_L_Eye"] * 1000 * [0, 1, 1]

    def at(self, x, y, z):
        """A place in his own frame, cm, in the body's, mm."""
        return self.eye + V3(-y * 10.0, -x * 10.0, z * 10.0)


TURN = np.array([[1, 0, 0], [0, -1, 0], [0, 0, 1]], float)         # Unreal's y to the right is Blender's to the left


# ------------------------------------------------------------------ the loop, let go of
def shoulder(L, x, y, r=21.0):
    q = L.hit(L.suit, (x, y, 1800), (0, 0, -1))
    return V3(x, y, (q[2] if q is not None else L.eye[2] - 210) + r)


def loop(m, L):
    o = "Chest_Loop"
    c = L.at(26, 0, -34)
    M = rot((0, 0, 1), 5) @ rot((1, 0, 0), 24) @ FB
    D.mouthpiece(m, o, M, c, True)
    for s in (1, -1):
        a = c + M @ V3(0, s * 47, 0)
        t = M @ V3(0, s, 0)
        w = s * 128
        P = [a, a + t * 13, L.at(24.6, -s * 8.8, -29.2), L.at(21.6, -s * 13.6, -24.4 + 0.4 * s), L.at(16.8, -s * 16.6, -22.2), V3(w * 1.17, L.eye[1] - 92, L.eye[2] - 226), shoulder(L, w, L.eye[1] + 22, 24), shoulder(L, w * 0.98, L.eye[1] + 74, 21), shoulder(L, w * 0.96, L.eye[1] + 124, 21), shoulder(L, w * 0.96, L.eye[1] + 160, 16)]
        X, r = corrugated(spline(np.array(P, float), 160), 17.5)
        m.tube("hose", X, r, 18, dens=1.15, smooth=70, obj=o)
        clamp(m, o, X, 3)


# ------------------------------------------------------------------ three lamps in a box
def handset(m, L):
    o = "Chest_Handset"
    k = dict(obj=o)
    c = L.at(24, 17, -37)
    n = unit(L.at(2, 2, 0) - c)                                                        # it looks up at him
    u = unit(np.cross(V3(0, 0, 1), n))
    u = u if u[0] > 0 else -u
    u = unit(u * math.cos(0.16) + np.cross(n, u) * math.sin(0.16))
    M = np.stack([u, np.cross(n, u), n], 1)                                             # x along the row of lamps, z out of the lid
    put = lambda P: np.asarray(P, float) @ M.T + c                                     # noqa: E731
    m.box("case", (0, 0, 0), (60, 40, 15), 3.0, M=M, seg=3, at=put([0, 0, -3]), dens=2.4, **k)
    m.box("lid", (0, 0, 0), (59, 39, 5), 1.6, M=M, seg=2, at=put([0, 0, 7.4]), dens=2.6, **k)
    for x in (-25, 25):
        for y in (-15, 15):
            m.lathe("steel", [(3.4, 9.2), (3.4, 10.6), (2.9, 11.2), (1.5, 11.3), (1.5, 10.3), (0.01, 10.3)], 14, M, put([x, y, 0]), dens=2.4, smooth=30, **k)
    for x, part in ((-16, "green"), (0, "amber"), (16, "red")):
        m.lathe("steel", [(5.4, 9.4), (5.4, 11.4), (4.8, 12.0), (3.5, 12.0), (3.5, 10.6)], 26, M, put([x, 3, 0]), dens=2.4, smooth=30, **k)
        a = np.linspace(0, PI / 2, 7)
        m.lathe(part, np.column_stack([3.4 * np.cos(a) + 0.01, 10.8 + 3.0 * np.sin(a)]), 18, M, put([x, 3, 0]), dens=1.6, smooth=60, **k)
    m.box("tape", (0, 0, 0), (44, 7.5, 0.5), 0.2, M=M, at=put([0, -9.5, 10.1]), dens=2.4, **k)                                          # a strip of white tape, scribbled on once
    m.lathe("steel", [(6.5, 0), (6.5, 6), (5.4, 7), (5.4, 13)], 6, M @ AXIS["+y"], put([-8, 19.5, -3]), dens=1.8, smooth=25, **k)
    q = [put([-8, 30, -3]), put([-8, 52, -4]), L.at(22.0, 19.6, -29.5), L.at(16.5, 20.0, -25.0), V3(-172, L.eye[1] - 70, L.eye[2] - 236), shoulder(L, -152, L.eye[1] + 26, 9), shoulder(L, -150, L.eye[1] + 90, 7), shoulder(L, -146, L.eye[1] + 150, 6)]
    m.tube("lead", spline(np.array(q, float), 90), 4.2, 12, dens=1.6, smooth=60, **k)
    # what holds it: a loop of shock cord to the ring on the right strap
    r = L.places["chest_ring_r"] * 1000
    q = [put([20, 19, -2]), put([24, 36, -6]), (put([24, 40, -8]) + r) / 2 + V3(0, -10, -14), r + V3(4, -9, -20), r + V3(-3, -7, -18), (put([12, 40, -8]) + r) / 2 + V3(0, -6, -22), put([14, 36, -6]), put([12, 19, -2])]
    m.tube("cord", spline(np.array(q, float), 90), 2.3, 9, dens=1.8, smooth=60, **k)


# ------------------------------------------------------------------ the bottle under his left arm
def bottle(m, L):
    o = "Chest_Bottle"
    k = dict(obj=o)
    v = L.at(18, -24, -42)                                                              # the valve
    d = unit(FB @ V3(-0.40, 0.16, -0.90))                                               # down, back, a little outwards
    up = unit(L.at(0, 0, 0) - v)
    y = unit(np.cross(-d, up))
    M = np.stack([np.cross(y, -d), y, -d], 1)                                           # x towards his eyes, z along the bottle to the valve
    put = lambda P: np.asarray(P, float) @ M.T + v                                     # noqa: E731
    R = 70.0
    a = np.linspace(0, PI / 2, 9)
    dome = [(18 + (R - 18) * math.sin(x), -48 - 46 * (1 - math.cos(x))) for x in a]
    prof = [(0.01, -604), (30, -604), (52, -600), (64, -592), (R, -576), (R, -400), (R, -250), (R, -140)] + dome[::-1] + [(17, -40), (17, -30)]
    m.lathe("white", prof, 56, M, v, dens=1.5, smooth=40, cuts=(4, 7), **k)
    m.lathe("rubber", [(66, -607), (72.5, -604), (73.5, -590), (73.5, -540), (70.5, -537)], 48, M, v, dens=0.8, smooth=40, **k)
    # valve, knob, first stage
    m.lathe("brass", [(15, -31), (15, -26), (13, -24), (13, 14), (11, 17), (0.01, 17.5)], 24, M, v, dens=1.8, smooth=32, **k)
    N = M @ rot((0, 0, 1), 62)
    q = lambda P: np.asarray(P, float) @ N.T + v                                       # noqa: E731
    m.lathe("brass", [(10, 8), (10, 26), (7, 28), (7, 33)], 20, N @ AXIS["+y"], q([0, 0, -4]), dens=1.8, smooth=32, **k)
    m.lathe("rubber", [(9, 32), (19, 33), (21, 36), (21, 50), (19, 53), (6, 54), (0.01, 54)], 12, N @ AXIS["+y"], q([0, 0, -4]), dens=1.7, smooth=20, **k)
    m.lathe("steel", [(11, 12), (17, 14), (19, 18), (19, 34), (16, 37), (16, 41), (18, 43), (18, 60), (15, 64), (0.01, 64.5)], 30, N @ AXIS["-y"], q([0, 0, -4]), dens=1.8, smooth=32, cuts=(4,), **k)
    # two rings of inner tube round it, a cord with a snap at its neck
    for z, w in ((-168, 30.0), (-352, 34.0)):
        th = np.linspace(0, TAU, 65)
        P = put(np.stack([(R + 2.2) * np.cos(th), (R + 2.2) * np.sin(th), z + 3.0 * np.sin(2 * th + z)], 1))
        strap(m, o, "tube", P, -d, w + 2.0 * np.sin(3 * th), 2.4, 1.4)
    th = np.linspace(0, TAU, 40)
    m.tube("cord", put(np.stack([20 * np.cos(th), 20 * np.sin(th), -36 + 0 * th], 1)), 3.0, 9, caps=False, dens=1.6, **k)
    r = L.places["chest_ring_l"] * 1000
    a_ = put([14, -16, -34])
    b_ = r + V3(4, -14, -28)
    t = unit(b_ - a_)
    z_ = unit(np.cross(t, V3(0, 1, 0.3)))
    S = np.stack([t, np.cross(z_, t), z_], 1)
    m.tube("cord", spline(np.array([a_, a_ * 0.55 + b_ * 0.45 - t * 45 + V3(0, -8, 6), b_ - t * 88]), 24), 3.0, 9, dens=1.6, **k)
    snap(m, o, lambda P: np.asarray(P, float) @ S.T + b_ - t * 84)
    # the second stage under the rings: a mesh of its own
    o2 = "Chest_Reg"
    c = put([R + 27, 6, -206])
    T = np.stack([-d, np.cross(M[:, 0], -d), M[:, 0]], 1) @ rot((0, 0, 1), 14)                                                         # its cover looks at him, its pipe lies along the bottle
    X = T @ np.stack([V3(0, 0, 1), V3(0, 1, 0), V3(-1, 0, 0)], 1)
    end, dr = D.second_stage(m, o2, X, c)
    first = q([0, -40, -4]) + M[:, 0] * 18
    P = spline(np.array([end, end + dr * 26, end + dr * 34 + d * 60 + M[:, 0] * -12, put([R + 6, -30, -330]), put([R + 7, -6, -420]), put([R + 7, 20, -350]), put([R + 7, 30, -250]), put([R - 2, 36, -120]), put([46, 30, -40]), first + M[:, 0] * 14, first]), 150)
    m.tube("lead", P, 5.6, 12, dens=1.4, smooth=60, obj=o2)


def snap(m, o, put):
    """A bolt snap, 96 long: a swivel eye, its body with the bolt, the hook (as in blender/supplies41)."""
    k = dict(obj=o, dens=1.8)
    q = np.linspace(0.12 * PI, 1.88 * PI, 21)
    m.tube("steel", put(np.stack([-2 - 9.5 * np.cos(q), 0 * q, 0 * q + 9.5 * np.sin(q)], 1)), 2.4, 9, **k)
    m.tube("steel", put([[6, 0, 0], [11, 0, 0], [16, 0, 0]]), [5.5, 6.0, 5.0], 14, **k)
    m.tube("steel", put([[16, 0, 0], [20, 0, 0], [46, 0, 0], [50, 0, 0]]), [4.2, 5.4, 5.4, 4.6], 14, **k)
    m.tube("steel", put([[44, 0, 2.6], [72, 0, 2.6]]), 2.4, 9, **k)
    m.tube("steel", put([[34, 0, 5], [34, 0, 11.5]]), [2.6, 3.2], 9, **k)
    m.tube("steel", put(spline(np.array([[44, 0, -3], [58, 0, -9], [74, 0, -11.5], [87, 0, -6], [90, 0, 2], [84, 0, 8], [75, 0, 6.5]], float), 30)), np.interp(np.linspace(0, 1, 30), [0, 0.3, 1], [3.6, 3.3, 2.3]), 10, **k)


# ------------------------------------------------------------------ the small reel
def reel(m, L):
    o = "Chest_Reel"
    k = dict(obj=o)
    c = L.at(14, 24, -62)
    n = unit(L.at(0, 6, 0) - c)
    e = unit(V3(-0.86, -0.50, 0))                                                       # it floats at the end of its snap, away from the ring at his hip
    hip = L.hit(L.suit, V3(0, -10, L.places["zb"] * 1000 + 62) + e * 420, -e)
    z = hip - c
    z = unit(z - n * (z @ n))
    M = np.stack([n, np.cross(z, n), z], 1) @ rot((0, 0, 1), 24) @ rot((0, 1, 0), 8)      # x out of its face, z up
    A = M @ AXIS["+x"]
    put = lambda P: np.asarray(P, float) @ M.T + c                                     # noqa: E731
    circ = lambda r, k_, q=(0, 0), cw=False: np.array(q) + r * np.stack([np.cos(np.linspace(0, TAU, k_ + 1)[:-1] * (-1 if cw else 1)), np.sin(np.linspace(0, TAU, k_ + 1)[:-1] * (-1 if cw else 1))], 1)      # noqa: E731
    holes = [circ(7.0, 18, (27 * math.cos(a), 27 * math.sin(a)), True) for a in np.linspace(0, TAU, 7)[:-1] + 0.2]
    for x in (-15.0, 15.0):
        m.slab("spool", circ(45, 60), holes, 3.0, 0.9, lambda p, h, x=x: put(np.column_stack([x + h, p])), step=8, dens=2.0, dens_back=0.8, **k)
    r = rng(12)
    h = np.linspace(-13.4, 13.4, 23)
    m.lathe("line", np.stack([37 + 1.2 * np.sin(h / 4) + r.normal(0, 0.5, 23), h], 1), 52, A, c, dens=2.2, smooth=70, **k)
    m.lathe("steel", [(4.4, 13), (4.4, 24), (8, 24.5), (8, 27), (6.5, 28.4), (0.01, 28.6)], 16, A, c, dens=1.8, smooth=30, **k)
    for y in (31,):                                                                     # what one winds it with
        m.lathe("spool", [(4.0, 16), (6.2, 17), (7.0, 24), (6.4, 32), (4.6, 34), (0.01, 34.2)], 18, A, put([0, y * 0.75, y * 0.6]), dens=2.0, smooth=45, **k)
    q = spline(np.array([[-22, 0, 0], [-23, 0, 30], [-22, 0, 54], [-14, 0, 64], [0, 0, 66], [14, 0, 64], [22, 0, 54], [23, 0, 30], [22, 0, 6]], float), 70)
    m.tube("steel", put(q), 3.6, 12, dens=1.7, **k)
    m.lathe("rubber", [(6.5, -13), (8.4, -12), (8.6, 0), (8.4, 12), (6.5, 13)], 20, A, put([0, 0, 65.5]), dens=1.7, smooth=40, **k)
    # it hangs by a snap from the ring at his hip
    a_ = put([0, 0, 72])
    t = unit(hip + e * 14 - a_)
    z_ = unit(np.cross(t, V3(0, 1, 0.3)))
    S = np.stack([t, np.cross(z_, t), z_], 1)
    snap(m, o, lambda P: np.asarray(P, float) @ S.T + a_ + t * 10)
    e = spline(np.array([put([8, -30, 22]), put([17, -44, 20]), put([24, -50, 34]), put([18, -30, 58]), a_ + t * 3]), 40)
    m.tube("cord", e, 1.5, 7, dens=2.0, **k)


# ------------------------------------------------------------------ the mask round his neck
def hung(m, L):
    o = "Chest_Mask"
    W = D.Lena()
    lib = G.Mesh(m.cut)
    D.mask(lib, W, o, worn=False)
    mid = V3(0, -100.0, W.eye[2] - 4)
    c = L.at(17, 0, -20)
    M = rot((0, 0, 1), -4) @ rot((1, 0, 0), 38) @ rot((0, 1, 0), 3)                     # its glass looks ahead and down
    m += lib.moved(M, c - M @ mid)
    side = [c + M @ V3(s * 83.0, 12, 0) for s in (1, -1)]
    P = [side[0]]
    for a in np.linspace(20, 160, 9):                                                   # round behind his neck
        e = V3(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        P.append(V3(0, 4, 0) + e * [86, 88, 0] + V3(0, 0, L.eye[2] - 158 + 26 * math.sin(math.radians(a))))
    P.append(side[1])
    P = spline(np.array(P, float), 90)
    w = np.linspace(0, 1, 90)
    strap(m, o, "strap", P, V3(0, 0.15, 1), 21 + 20 * np.exp(-((w - 0.5) / 0.24) ** 4), 3.2, 1.2)


# ------------------------------------------------------------------ what closes the suit at the top
def neck(m, L):
    """What closes his collar: the neoprene seal, rolled over its rim and folded inward, and in the lip of it his neck in its hood. It becomes a part of Chest_Suit.
    The camera of the game stands about 16 cm behind and 3 cm above the point between his eyes when he looks down, so it looks into the collar from above: of the neck there is only a low dome in black
    neoprene with the lip of the seal round it, anything higher would be a stump. Every face looks up at him, the engine does not draw the others."""
    b = L.b
    k = dict(obj="_neck", dens=1.5, smooth=70, flip=True)
    lo, hi = b.h("neck_01") * 1000, b.h("head") * 1000
    axis = lambda z: V3(0, lo[1] + (hi[1] - lo[1]) * np.clip((z - lo[2]) / (hi[2] - lo[2]), -0.6, 1.0), z)                                       # noqa: E731
    n = 96
    th = np.linspace(0, TAU, n + 1)
    e = np.stack([np.cos(th), np.sin(th), 0 * th], 1)
    close = lambda r, w=7: np.convolve(np.concatenate([r[-1 - w:-1], r, r[1:1 + w]]), np.ones(2 * w + 1) / (2 * w + 1), "valid")               # noqa: E731
    # where the collar ends, and how wide it is there
    ztop, rim = np.full(n + 1, np.nan), np.full(n + 1, np.nan)
    for z in np.arange(1610.0, 1440.0, -3.0):
        for i, d in enumerate(e):
            if np.isnan(ztop[i]):
                h = L.hit(L.suit, axis(z), d, 128.0)
                if h is not None:
                    ztop[i], rim[i] = z, np.linalg.norm(h - axis(z))
    g = np.isfinite(ztop)
    print("collar found at %d of %d places, its rim between %.0f and %.0f, %.0f to %.0f wide" % (g.sum(), n + 1, ztop[g].min(), ztop[g].max(), rim[g].min(), rim[g].max()))
    ztop, rim = (np.interp(np.arange(n + 1), np.flatnonzero(g), q[g], period=n) for q in (ztop, rim))
    ztop, rim = close(ztop, 5), close(rim, 4)
    R0 = np.stack([axis(z) for z in ztop]) + e * rim[:, None]                           # the rim itself
    C = np.array([0.0, R0[:-1, 1].mean() - 6.0, ztop.min() - 52.0])                     # the bottom of the hollow
    inward = C[:2] - R0[:, :2]
    far = np.linalg.norm(inward, axis=1)

    def hollow(mm, drop=0.0):
        """The surface mm inside the rim (one number, or one for every direction), steep at first and flat at the bottom."""
        g_ = np.clip(np.broadcast_to(mm, far.shape) / far, 0, 1)
        z = C[2] + (ztop - 2.0 - C[2]) * (1 - g_) ** 1.75 - drop
        return np.column_stack([R0[:, :2] + inward * g_[:, None], z]), g_

    # the folds: crescents that lie in the wall (direction in degrees, his front is -90; how deep, how it winds, how wide, how long, how high in mm), and two that run across the bottom
    crescents = ((-96, 0.13, 0.030, 0.040, 1.15, 5.0), (-48, 0.27, 0.055, 0.052, 0.85, 5.5), (-140, 0.25, -0.050, 0.046, 0.80, 5.0), (-88, 0.40, -0.040, 0.050, 0.90, 4.5), (18, 0.16, -0.035, 0.044, 0.75, 4.5),
                 (92, 0.24, 0.040, 0.055, 1.20, 5.5), (152, 0.36, 0.060, 0.050, 0.80, 4.5), (64, 0.42, -0.050, 0.055, 0.70, 4.0), (-172, 0.12, 0.030, 0.036, 0.60, 4.0))
    across = ((24, -7, 6.5, 4.5), (-41, 11, 8.0, 3.5))

    def folded(P, g_):
        w = 2.4 * fbm(P, 46, 5, 3)
        for at_, g0, winds, wide, long_, high in crescents:
            t_ = (th - math.radians(at_) + PI) % TAU - PI
            x = (g_ - g0 - winds * t_) / wide
            w = w + high * np.exp(-np.where(x < 0, x * 1.5, x * 0.8) ** 2) * np.exp(-(t_ / long_) ** 4)            # steep towards the rim, soft towards the bottom
        q = P[:, :2] - C[:2]
        for turn, off, wide, high in across:
            c_, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            x = (q @ [-s_, c_] - off - 3.0 * np.sin(q @ [c_, s_] / 17.0)) / wide
            w = w + high * np.exp(-np.where(x < 0, x * 1.4, x * 0.8) ** 2) * sm(44, 22, np.hypot(q[:, 0], q[:, 1]))
        w = w * sm(0.0, 0.09, g_)
        w[-1] = w[0]
        slope = np.clip((ztop - C[2]) / far, 0, 2.2)[:, None] * (1 - g_[:, None]) ** 0.75   # out of the wall where it is steep, up where it is flat
        o = np.column_stack([inward / far[:, None], np.zeros(n + 1)]) * slope + V3(0, 0, 1)
        return P + o / np.linalg.norm(o, axis=1, keepdims=True) * w[:, None]

    lip = 41.0 + 2.5 * np.sin(2 * th + 0.8)                                            # how far in the seal lies
    lip[-1] = lip[0]
    rows = [R0 + e * 5.0 + V3(0, 0, -34), R0 + e * 5.0 + V3(0, 0, -12), R0 + e * 3.0 + V3(0, 0, -1), R0 - e * 1.5 + V3(0, 0, 4.0), R0 - e * 6.5 + V3(0, 0, 4.6)]
    for t in np.linspace(0.26, 1.0, 17):
        P, g_ = hollow(lip * t)
        rows.append(folded(P, g_) + V3(0, 0, 1.6))
    rows.append(rows[-1] + V3(0, 0, -2.6) - np.column_stack([inward / far[:, None], 0 * far]) * 0.5)
    S = np.stack(rows)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=2).mean(1))])
    U = np.stack([np.broadcast_to(th * 64, S.shape[:2]), np.broadcast_to(t[:, None], S.shape[:2])], -1)
    m.grid("seal", S, U, np.stack([U[..., 0], U[..., 1], 0 * U[..., 0]], -1), **k)
    rows = []
    for t in np.linspace(0, 0.995, 24):
        P, g_ = hollow((lip - 9.0) * (1 - t) + far * t, 0.8)
        out = np.clip((1 - t) * (far - lip + 9.0) / (far - lip), 0, 1)                  # 1 at the lip, 0 in the middle: his neck in its hood fills the seal, there is something in it
        rows.append(folded(P, g_) + V3(0, 0, 1) * (21.0 * (1 - out ** 2.4))[:, None])
    S = np.stack(rows)
    m.grid("neo", S, S[..., :2] - C[:2], np.concatenate([S[..., :2] - C[:2], 0 * S[..., :1]], -1), **k)


# ------------------------------------------------------------------ paint
def paint(A):
    D.paint(A)
    p, l, q, nn = A.p, A.l, A.on, A.n
    n1, n2, n3 = fbm(p, 110, 1, 4), fbm(p, 21, 2, 5), fbm(p, 2.0, 3, 4)
    s1, s2 = A.lines(15, 2600, (4, 60), 1.0, 0.4, bright=(0.2, 0.9)), A.lines(16, 620, (4, 34), 2.0, 0.5)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    one = lambda *c: np.array(c, F)                                                    # noqa: E731
    b = q("case", "lid")                                                               # black acetal, milled at a kitchen table
    A.lay(b * 1.0, one(0.021, 0.021, 0.022) * (1 + 0.08 * n2)[:, None], 0.56)
    A.h += b * 0.030 * np.sin(l[:, 0] * TAU / 1.1) * (np.abs(nn[:, 2]) > 0.2)
    A.lay(b * np.maximum(s1 * 0.8, edge * sm(-0.2, 0.2, n2 + 0.4 * n3) * 0.75), (0.105, 0.104, 0.100), 0.74)
    t = q("tape")
    A.lay(t * 1.0, one(0.390, 0.380, 0.335) * (1 + 0.06 * n2)[:, None], 0.80)
    A.lay(t * sm(0.0, 0.5, n2 + 0.5 * n3) * 0.55, (0.170, 0.158, 0.130), 0.85)
    br = q("brass")
    A.lay(br * 1.0, one(0.235, 0.215, 0.180) * (1 + 0.08 * n2)[:, None], 0.46 + 0.06 * n2, 0.88)                                        # chrome gone from brass
    A.lay(br * sm(0.0, 0.4, n2 + 0.4 * n3 + 0.5 * edge) * 0.75, (0.190, 0.125, 0.045), 0.52, 0.80)
    sp = q("spool")
    A.lay(sp * 1.0, one(0.024, 0.024, 0.026) * (1 + 0.1 * n2)[:, None], 0.56)
    A.lay(sp * np.maximum(edge * sm(-0.2, 0.2, n2 + 0.4 * n3) * 0.8, s2 * 0.7), (0.115, 0.113, 0.108), 0.72)
    ln = q("line")
    turn = np.sin(l[:, 2] * TAU / 3.0 + 0.9 * np.sin(3 * l[:, 0]) + 1.4 * n2)
    A.lay(ln * 1.0, one(0.430, 0.418, 0.370) * (0.78 + 0.24 * turn + 0.06 * n2)[:, None], 0.88)
    A.h += ln * (0.95 * np.abs(turn) ** 0.8 * np.sign(turn) + 0.10 * np.sin(l[:, 0] * 160))
    A.lay(ln * sm(0.0, 0.45, n1 + 0.5 * n2) * 0.45, (0.235, 0.205, 0.155), 0.9)
    co = q("cord")
    A.lay(co * 1.0, one(0.030, 0.030, 0.031) * (1 + 0.30 * np.sin(l[:, 0] * TAU / 3.0 + 3 * l[:, 1]))[:, None], 0.92)
    A.h += co * 0.16 * np.sin(l[:, 0] * TAU / 3.0 + 3 * l[:, 1])
    for part, c in (("green", (0.030, 0.170, 0.050)), ("amber", (0.330, 0.150, 0.015)), ("red", (0.260, 0.018, 0.012))):
        A.lay(q(part) * 1.0, c, 0.22)
    ne = q("neo", "seal")                                                              # neoprene: matt, gone a little grey where it folds
    A.lay(ne * 1.0, one(0.0118, 0.0124, 0.0134) * (1 + 0.10 * n2 + 0.10 * n3)[:, None], 0.91)
    A.h += ne * (0.05 * np.sin(p[:, 0] * TAU / 1.05) * np.sin(p[:, 2] * TAU / 1.05) + 0.10 * n2)
    A.lay(q("neo") * sm(62, 18, np.hypot(l[:, 0], l[:, 1])) * 0.8, (0.0045, 0.0047, 0.0050), 0.96)                                        # deep in the collar, under his own chin
    A.lay(ne * sm(-0.2, 0.8, n1 + 0.7 * n2 + 0.3 * n3) * 0.22, (0.040, 0.041, 0.042), 0.93)
    se = q("seal")
    if se.any():                                                                       # the last centimetre of the seal is smooth rubber, glued on
        e_ = l[se, 1].max() - l[:, 1]
        A.lay(se * sm(13.5, 12.5, e_) * 0.9, (0.0165, 0.0168, 0.0175), 0.70)
        A.lay(se * np.exp(-((e_ - 13.5) / 0.9) ** 2) * 0.6, (0.055, 0.055, 0.054), 0.88)
        A.h += se * 0.35 * sm(13.5, 12.5, e_)
    al = b | t | br | sp | co
    A.lay(al * sm(0.72, 0.28, A.ao + 0.1 * n2) * 0.55, SILT * 0.45, 0.93, 0.0)
    A.r = np.clip(A.r, 0.10, 1)


SLOTS = dict(D.SLOTS, green="Green", amber="Amber", red="Red")


# ------------------------------------------------------------------ the suit
def clip(P, U, S, d):
    """Triangles (n, 3, 3) with their UVs cut off where d (one number per corner) is below nothing."""
    inside = d > 0
    k = inside.sum(1)
    out = [(P[k == 3], U[k == 3], S[k == 3])]
    for n in (1, 2):
        q = np.flatnonzero(k == n)
        if not len(q):
            continue
        lone = np.argmax(inside[q] if n == 1 else ~inside[q], 1)                        # the corner that is alone on its side
        i = np.stack([lone, (lone + 1) % 3, (lone + 2) % 3], 1)
        a = np.arange(len(q))[:, None]
        p, u, e = P[q][a, i], U[q][a, i], d[q][a, i]
        t1, t2 = (e[:, :1] / (e[:, :1] - e[:, 1:2])), (e[:, :1] / (e[:, :1] - e[:, 2:3]))
        cut = lambda x: (x[:, 0] + (x[:, 1] - x[:, 0]) * t1, x[:, 0] + (x[:, 2] - x[:, 0]) * t2)                                                  # noqa: E731
        (p1, p2), (u1, u2) = cut(p), cut(u)
        if n == 1:
            out.append((np.stack([p[:, 0], p1, p2], 1), np.stack([u[:, 0], u1, u2], 1), S[q]))
        else:
            out.append((np.stack([p1, p[:, 1], p[:, 2]], 1), np.stack([u1, u[:, 1], u[:, 2]], 1), S[q]))
            out.append((np.stack([p1, p[:, 2], p2], 1), np.stack([u1, u[:, 2], u2], 1), S[q]))
    return tuple(np.concatenate([x[j] for x in out]) for j in range(3))


def suit(L, more=None):
    """The front of his dry suit from the collar to half way down the thighs, an open shell in his own frame. more: the neck that closes it at the top, out of the sheet Chest."""
    import bpy
    from shell import arm_coord
    b = L.b
    low = (b.h("thigh_l")[2] * 0.47 + b.h("calf_l")[2] * 0.53)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    V, T, U, S, names, n = [], [], [], [], [], 0
    for g in ("jacket", "workpants", "webbing", "metal"):
        d = L.front.get(g) or L.wear[g]
        names.append("M_" + d["name"])
        for p in d["parts"]:
            v, t, u = np.asarray(p["V"], float), np.asarray(p["T"]), np.asarray(p["UV"], float)
            c = v[t].mean(1)
            s = np.where(c[:, 0] > 0, arm_coord(b, c, "l")[0], arm_coord(b, c, "r")[0])
            k = (c[:, 2] > low - 0.03) & (c[:, 1] < np.where(c[:, 2] > 1.38, 0.075, 0.040)) & ~((s > 140) & (np.abs(c[:, 0]) > 0.20))
            if k.any():
                i, j = np.unique(t[k], return_inverse=True)
                V.append(v[i])
                T.append(j.reshape(-1, 3) + n)
                U.append(u[k])
                S.append(np.full(k.sum(), len(names) - 1))
                n += len(i)
    V, T, U, S = np.vstack(V), np.vstack(T), np.concatenate(U), np.concatenate(S)
    P3 = V[T]
    P3, U, S = clip(P3, U, S, P3[..., 2] - low)                                        # straight cuts: the thighs, the sleeves
    for sd, sg in (("l", 1), ("r", -1)):
        a, e = b.h("upperarm_" + sd), b.h("lowerarm_" + sd)
        far = 0.104 - (P3 - a) @ unit(e - a)
        c = P3.mean(1)
        along, off = arm_coord(b, c, sd)
        P3, U, S = clip(P3, U, S, np.where(((c[:, 0] * sg > 0.17) & (along > 50) & (off < 125) & (c[:, 2] > a[2] - 0.17))[:, None], far, 1.0))
    q = np.column_stack([np.round(P3.reshape(-1, 3) * 1e5), np.repeat(S, 3)]).astype(np.int64)
    _, i, j = np.unique(q, axis=0, return_index=True, return_inverse=True)
    V, T = P3.reshape(-1, 3)[i] * 1000 - L.eye, j.reshape(-1, 3)
    k = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])
    T, U, S = T[k], U[k], S[k]
    P = np.column_stack([-V[:, 1], V[:, 0], V[:, 2]]) / 1000                            # ahead, left, up
    if more is not None:
        q = np.round(more["P"].reshape(-1, 3), 2)
        i, j = np.unique(np.column_stack([q, np.round(more["N"].reshape(-1, 3), 1)]), axis=0, return_inverse=True)
        names.append("Chest")
        T = np.vstack([T, j.reshape(-1, 3) + len(P)])
        U = np.concatenate([U, more["UV"]])
        S = np.concatenate([S, np.full(len(more["P"]), len(names) - 1)])
        P = np.vstack([P, i[:, :3] / 1000])
    me = bpy.data.meshes.new("SM_Sump42_Chest_Suit")
    me.from_pydata(P.tolist(), [], T.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).ravel())
    for x in names:
        me.materials.append(bpy.data.materials.new(x))
    me.polygons.foreach_set("material_index", S.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(K.OUT, me.name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    print("%s: %d triangles %s from %s to %s mm" % (me.name, len(T), names, (P.min(0) * 1000).round(0), (P.max(0) * 1000).round(0)))
    pickle.dump(dict(P=P, T=T, U=U, S=S, names=names), open(D.SCRATCH + "chest_suit.pkl", "wb"))


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["neck", "loop", "handset", "bottle", "reel"]                      # hung: a mask round his neck; the mission does without it
    L = Eli()
    M = G.Mesh(cut=600)
    for w in want:
        globals()[w](M, L)
    size = int(os.environ.get("TD_SIZE", "4096"))
    A = G.Atlas(M, size, size, gutter=4, rays=32, far=40.0, name="Chest")
    paint(A)
    K.TILES.clear()
    K.SLOTS.clear()
    K.SLOTS.update(SLOTS)
    K.PREFIX = "Sump42"
    K.save(A, "Chest")
    R = FB                                                                              # columns: ahead, left, up in the body's frame
    A.P, A.N = (A.P - L.eye) @ R, A.N @ R
    obj = np.array([M.isl[i]["obj"] for i in A.isl], object)
    part = np.array([M.isl[i]["part"] for i in A.isl], object)
    pickle.dump({o: dict(P=A.P[obj == o], N=A.N[obj == o], UV=A.uv[obj == o], part=part[obj == o].astype(str)) for o in dict.fromkeys(obj)}, open(D.SCRATCH + "chest_parts.pkl", "wb"))
    for o in dict.fromkeys(obj):
        if o != "_neck":
            D.export(A, o, "Chest", "SM_Sump42_" + o)
    q = obj == "_neck"
    if q.any():                                                                         # Blender draws back faces, the engine does not: the seal must look up at him
        t = A.P[q].reshape(-1, 3, 3)
        up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]
        assert up[up > 0].sum() > 6 * -up[up < 0].sum(), "the seal in his collar is inside out"
    suit(L, dict(P=A.P[q], N=A.N[q], UV=A.uv[q]) if q.any() else None)


if __name__ == "__main__":
    main()
