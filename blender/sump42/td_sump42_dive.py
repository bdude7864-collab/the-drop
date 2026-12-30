"""THE DROP - mission 4.2 "The Sump": what is hard about a cave diver. The helmet, the mask, the loop and the old second stage for Dr Lena Ward's head, her fins, the lead, the valves and the hoses of
the set on her back.   python3 td_sump42_dive.py [helmet mask loop reg body fins]        writes export/sump42/ and, for blender/clothes/export_kit.py, the pickles lenad_*.pkl

Everything is modelled in the frame of her body at rest (blender/clothes/body.py: millimetres here, x to her left, -y forward, z up) and laid on what she wears there, so it needs the pickles that
dress.py, lena_hood.py and dive_harness.py have written. What hangs on a bone is written in that bone's own frame: attached to the bone with no offset and no turn it sits right.
The workbench is blender/garage/td_garage_lib.py with blender/below22/td_below22_kit.py.
"""
import math
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "sump42")))
os.environ["TD_KIT_PREFIX"] = "Sump42"
sys.path.insert(0, os.path.join(HERE, "..", "below22"))
CLOTH = os.environ.get("TD_CLOTH", "/home/claude/work/cloth/")
SCRATCH = os.environ.get("TD_SCRATCH", "/home/claude/work/dive/")                    # what other scripts read: all parts in her body's frame, the bones, the ways of the hoses
CAST = os.environ.get("TD_CAST", "/home/claude/work/cast/")

import bpy  # noqa: E402,F401  mathutils comes with it
import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, strap, unit  # noqa: E402

TAU, PI = math.tau, math.pi
FB = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)         # a thing's own frame (x ahead, y to the left, z up) in the body's
AXIS = {"+y": rot((1, 0, 0), -90), "-y": rot((1, 0, 0), 90), "+x": rot((0, 1, 0), 90), "-x": rot((0, 1, 0), -90)}
SILT = np.array([0.150, 0.128, 0.098], F)
rng = np.random.default_rng


# ------------------------------------------------------------------ her, and what she wears
class Lena:
    def __init__(self):
        from mathutils.bvhtree import BVHTree
        sys.path[:0] = [CLOTH, "/home/claude/work/hands"]
        here = os.getcwd()
        os.chdir(CLOTH)
        from body import Body
        b = self.b = Body(CAST + "MH_Lena_Body.fbx", "lena")
        os.chdir(here)
        self.tree = lambda V, T: BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(map(int, t)) for t in T])
        self.skin = self.tree(b.FV * 1000, b.FT)
        self.wear = {g: pickle.load(open(CLOTH + "out/lenad_%s.pkl" % g, "rb")) for g in ("jacket", "workpants", "hood", "webbing", "boots")}
        self.hood = self.of("hood")
        self.suit = self.of("jacket", "workpants", "webbing")
        self.all = self.of("jacket", "workpants", "webbing", "hood")
        self.places = pickle.load(open(CLOTH + "out/lenad_places.pkl", "rb"))
        self.eye = np.load("/home/claude/work/crowd/heads/Lena.npz")["FACIAL_L_Eye"] * 1000

    def of(self, *g):
        P = [p for x in g for p in self.wear[x]["parts"]]
        n = np.cumsum([0] + [len(p["V"]) for p in P])
        return self.tree(np.vstack([p["V"] for p in P]) * 1000, np.vstack([np.asarray(p["T"]) + k for p, k in zip(P, n)]))

    @staticmethod
    def hit(t, q, d, far=700.0):
        from mathutils import Vector
        h = t.ray_cast(Vector(tuple(map(float, q))), Vector(tuple(map(float, unit(np.asarray(d, float))))), far)
        return None if h[0] is None else np.array(h[0])

    def y_skin(self, x, z, lost=-60.0):
        h = self.hit(self.skin, (x, -300, z), (0, 1, 0))
        return lost if h is None else h[1]


# ------------------------------------------------------------------ shapes that come more than once; own frame: x ahead, y to the left, z up
def corrugated(path, r, pitch=6.6, k=3):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    q = np.arange(0, s[-1], pitch / k)
    P = np.stack([np.interp(q, s, path[:, i]) for i in range(3)], 1)
    w = 0.5 + 0.5 * np.cos(q * TAU / pitch)
    return P, r - 3.4 * (1 - w ** 0.6) * sm(6, 16, q) * sm(s[-1] - 6, s[-1] - 16, q)


def clamp(m, o, P, i, r=18.0):
    """A hose clip round the hose at its i-th point."""
    t = unit(P[i + 1] - P[i - 1])
    u = unit(np.cross(t, V3(0.2, 0.1, 1.0)))
    M = np.stack([u, np.cross(t, u), t], 1)
    m.lathe("steel", [(r + 0.4, -4.5), (r + 1.7, -4.5), (r + 1.7, 4.5), (r + 0.4, 4.5)], 26, M, P[i], obj=o, dens=1.5, smooth=30)
    m.box("steel", P[i] + M @ V3(r + 4, 0, 0), (7, 13, 8), 1.5, M=M, obj=o, dens=1.5)


def mouthpiece(m, o, M, at, shut):
    """The mouthpiece of the loop, its middle in the origin, the lips 38 behind it: a barrel of black plastic that a lever opens and shuts."""
    k = dict(obj=o)
    put = lambda P: np.asarray(P, float) @ M.T + at                                     # noqa: E731
    m.lathe("plastic", [(17.5, -48), (20, -46), (20, -31), (22.5, -29), (22.5, 29), (20, 31), (20, 46), (17.5, 48)], 40, M @ AXIS["+y"], at, dens=1.7, smooth=35, **k)
    a = rot((0, 1, 0), 62 if shut else 4)
    m.box("plastic", (0, 0, 24.5), (16, 32, 9), 3.0, M=M @ a, seg=3, dens=1.7, at=at + M @ a @ V3(0, 0, 24.5), **k)
    m.box("lever", (0, 0, 0), (11, 9, 19), 3.0, M=M @ a, seg=2, dens=1.8, at=at + M @ a @ V3(3, 12, 35), **k)
    m.lathe("plastic", [(9, 20), (9, 27), (7, 29), (0.01, 29.4)], 22, M @ AXIS["+x"], at, dens=1.6, **k)
    # what she bites on: an oval pipe that widens before the lips
    th = np.linspace(0, TAU, 33)
    rows = [(-18, 13, 13), (-24, 15, 12.5), (-29, 19, 12), (-33, 24, 13), (-36.5, 25.5, 14.5), (-38.5, 24, 13.6), (-38.7, 17, 8.5), (-34, 14, 6.5)]
    P = np.stack([put(np.stack([np.full(33, x), ry * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** 0.85, rz * np.sin(th)], 1)) for x, ry, rz in rows])
    m.grid("rubber", P, np.stack([np.broadcast_to(th * 18, P.shape[:2]), np.broadcast_to(np.array([0, 6, 12, 18, 22, 25, 33, 40.0])[:, None], P.shape[:2])], -1), None, flip=False, dens=1.6, smooth=60, **k)
    q = put(np.stack([0 * th - 24.0, 15.6 * np.cos(th), 13.2 * np.sin(th)], 1))
    m.tube("tie", q, 1.5, 7, caps=False, dens=1.6, **k)


def second_stage(m, o, M, at):
    """An old second stage, its middle in the origin, the lips 42 behind it."""
    k = dict(obj=o)
    put = lambda P: np.asarray(P, float) @ M.T + at                                     # noqa: E731
    m.lathe("plastic", [(24, -17), (30, -14), (33.5, -6), (34, 0), (34, 8), (32, 10.5), (32, 13), (34.4, 14), (34.4, 19), (32, 21.5), (25, 23), (23.5, 22), (17, 21.2), (15, 23.4), (6, 24.2), (0.01, 24.4)], 44, M @ AXIS["+x"], at, dens=1.7, smooth=32, cuts=(9,), **k)
    for i in range(6):                                                                 # the slots in its cover
        a = i * TAU / 6 + 0.2
        m.box("dark", (0, 0, 0), (2.4, 12.0, 4.2), 1.0, M=M @ rot((1, 0, 0), math.degrees(a)), at=put([22.4, 20.4 * -math.sin(a), 20.4 * math.cos(a)]), dens=1.4, **k)
    m.lathe("steel", [(8.5, 30), (8.5, 38), (10.5, 38.5), (10.5, 47), (7.5, 48), (7.5, 53)], 6, M @ AXIS["-y"], at, dens=1.6, smooth=25, **k)
    m.lathe("steel", [(9, 32), (9, 39), (6.5, 41), (0.01, 41.3)], 14, M @ AXIS["+y"], at, dens=1.6, smooth=30, **k)
    P = put(spline(np.array([[-2, 0, -26], [2, 0, -36], [2, 0, -44], [2, 0, -47]], float), 8))
    for s in (-1, 1):                                                                  # where the air goes: a tee under it
        q = put(np.array([[0, 0, -33], [0, s * 12, -36], [-4, s * 26, -40], [-8, s * 36, -46]], float))
        m.tube("rubber", q, [9, 10.5, 11, 10], 16, dens=1.4, smooth=50, **k)
    m.tube("rubber", P[:2], 12.0, 14, dens=1.2, **k)
    th = np.linspace(0, TAU, 29)
    rows = [(-14, 11, 11), (-22, 13, 11), (-29, 15, 11), (-34, 22, 13), (-39, 24, 14.5), (-42, 23, 13.5), (-42.2, 15, 8), (-36, 12, 6)]
    S = np.stack([put(np.stack([np.full(29, x), ry * np.cos(th), rz * np.sin(th)], 1)) for x, ry, rz in rows])
    m.grid("rubber", S, np.stack([np.broadcast_to(th * 17, S.shape[:2]), np.broadcast_to(np.array([0, 8, 15, 22, 27, 31, 39, 46.0])[:, None], S.shape[:2])], -1), None, flip=False, dens=1.6, smooth=60, **k)
    return put([0, -53, 0]), M @ V3(0, -1, 0)


def loose(m, o, part, V, T, UV, dens=1.0, M=np.eye(3), at=(0, 0, 0), smooth=45, faces=None):
    """A mesh with its own UVs (0 to 1): its islands go into the sheet at their true size."""
    V, T, UV = np.asarray(V, float), np.asarray(T), np.asarray(UV, float)
    P = V[T]
    a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum()
    a2 = np.abs((UV[:, 1, 0] - UV[:, 0, 0]) * (UV[:, 2, 1] - UV[:, 0, 1]) - (UV[:, 2, 0] - UV[:, 0, 0]) * (UV[:, 1, 1] - UV[:, 0, 1])).sum()
    s = math.sqrt(a3 / max(a2, 1e-12))
    for t in G.uv_islands(T, UV * 50):
        m.add(part, V @ np.asarray(M).T + np.asarray(at, float), T[t], UV[t] * s, None, obj=o, dens=dens, smooth=smooth)


# ------------------------------------------------------------------ the helmet
def helmet(m, L):
    o = "Dive_Helmet"
    sys.path[:0] = ["/home/claude/work/hands"]
    import glove_tex as gt
    D = pickle.load(open("/home/claude/work/gear/out_Helmet.pkl", "rb"))
    hv = np.vstack([p["V"] for p in L.wear["hood"]["parts"]]) * 1000
    top, cy = hv[:, 2].max(), (hv[hv[:, 2] > 1640][:, 1].min() + hv[hv[:, 2] > 1640][:, 1].max()) / 2
    M, C = rot((1, 0, 0), -5.0) @ FB, V3(0, cy + 2, top + 24 - 124)
    print("helmet at", C.round(0), "hood's top", top.round(0))
    keep = {"shell": 9000, "shut": 1600, "clips": 1800}
    parts = {}
    for p in D["parts"]:
        if p["name"] in keep:
            v, t, c = gt.decimate(np.asarray(p["V"], float) / 1000, np.asarray(p["T"]), np.asarray(p["UV"])[p["T"]].astype(float), min(1.0, keep[p["name"]] / len(p["T"])))
            parts[p["name"]] = np.asarray(v) * 1000 @ M.T + C, np.asarray(t)
            loose(m, o, "white" if p["name"] == "shell" else "fitting", np.asarray(v) * 1000, t, np.asarray(c), 1.25 if p["name"] == "shell" else 1.1, M, C)
    sh = L.tree(*parts["shell"])
    # two small torches, one a side, held by a ring cut out of an inner tube
    h = C[2] + 27
    lamp = {}
    for s in (-1, 1):
        q = L.hit(sh, (s * 260, cy - 30, h), (-s, 0, 0))
        at = V3(q[0] + s * 12.5, cy - 34, h)
        lamp[s] = at
        A = rot((0, 0, 1), -s * 3.0) @ rot((1, 0, 0), 4.0) @ FB @ AXIS["+x"]
        k = dict(obj=o, dens=1.7)
        m.lathe("alu", [(0.01, -62), (8.5, -62), (11, -59.5), (11, -48), (10, -47), (10, -45.5), (11, -44.5), (11, 8)], 28, A, at, smooth=32, **k)
        m.lathe("alu", [(11, 8), (11, 16), (10, 17), (10, 19), (12, 20.5), (14.6, 28), (14.8, 38), (13.8, 39), (13.8, 41), (15, 42), (15, 54), (14, 55.5), (12.8, 55.5), (12.4, 52.5)], 32, A, at, smooth=32, cuts=(7,), **k)
        m.lathe("lens", [(12.6, 52.6), (7, 52.8), (0.01, 52.8)], 24, A, at, obj=o, dens=1.0)
        m.box("rubber", at + A @ V3(0, 0, -62), (13, 13, 8), 3.0, M=A, seg=2, dens=1.4, obj=o)
    pts = []
    for a in np.linspace(0, TAU, 145)[:-1]:
        q = L.hit(sh, V3(300 * math.cos(a), cy + 300 * math.sin(a), h), (-math.cos(a), -math.sin(a), 0))
        if q is not None:
            pts.append(q[:2])
    for s in (-1, 1):
        a = np.linspace(0, TAU, 25)
        pts += [lamp[s][:2] + V3(11.4 * math.cos(b), 9 + dy)[:2] for b in a for dy in (-14, 14)]
    from scipy.spatial import ConvexHull
    pts = np.array(pts)
    H = pts[ConvexHull(pts).vertices]
    H = np.concatenate([H, H[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
    q = np.linspace(0, s[-1], 181)
    H = np.stack([np.interp(q, s, H[:, i]) for i in range(2)], 1)
    out = unit(H - H.mean(0))
    z = h + 3.0 * np.sin(np.linspace(0, TAU, 181) * 2 + 1)
    P = np.column_stack([H + out * 2.6, z])
    strap(m, o, "tube", P, (0, 0, 1), 34 + 3.0 * np.sin(np.linspace(0, TAU, 181) * 3), 2.6, 1.3)
    # the chin strap: from in front of and behind the ear to one buckle under it, and on under the chin
    for s in (-1, 1):
        J = L.hit(L.hood, (s * 300, -22, 1528), (-s, 0, 0)) + V3(s * 4.0, 0, 0)
        for y0 in (-52, 48):
            a = L.hit(sh, (s * 300, y0, C[2] - 26), (-s, 0, 0))
            a = V3(s * 92, y0, C[2] - 22) if a is None else a - V3(s * 6, 0, 0)
            P = [a + (J - a) * t for t in np.linspace(0, 1, 9)]
            for i in range(1, 9):
                q = L.hit(L.hood, (s * 300, P[i][1], P[i][2]), (-s, 0, 0))
                if q is not None and abs(q[0]) + 2.6 > abs(P[i][0]):
                    P[i] = q + V3(s * 2.6, 0, 0)
            strap(m, o, "web", spline(np.array(P), 26), unit(np.cross(J - a, V3(s, 0, 0))), 15.0, 1.6, 1.3)
        m.box("fitting", J + V3(s * 1.5, 0, 0), (5, 26, 24), 2.2, seg=2, dens=1.6, obj=o)
        P = [J + V3(0, -4, -8)]
        for t in np.linspace(0.25, 1.0, 7):
            x = s * abs(J[0]) * math.cos(t * PI / 2)
            q = L.hit(L.hood, (x * 1.0, -60, 1474), (0, 0, 1), 60) if t > 0.55 else L.hit(L.hood, (s * 300, -30 - 26 * t, J[2] - 4 - 26 * t), (-s, 0, 0))
            if q is not None:
                P.append(q + (V3(0, 0, -2.4) if t > 0.55 else V3(s * 2.6, 0, 0)))
        strap(m, o, "web", spline(np.array(P), 30), V3(0, 1, 0.15), 15.0, 1.6, 1.3)


# ------------------------------------------------------------------ the mask
def mask(m, L, o="Dive_Mask", worn=True):
    e = L.eye
    k = dict(obj=o)
    half = np.array([(0, 21), (18, 29), (42, 36), (66, 34), (80, 22), (84, 3), (76, -17), (58, -31), (38, -33), (24, -22), (15, -5), (0, 2)], float) * [0.90, 0.95]
    seal = np.array([(0, 20), (17, 27), (37, 31), (51, 27), (57, 14), (58, 0), (55, -14), (46, -25), (33, -32), (22, -39), (12, -45), (0, -47)], float)
    both = lambda h: spline(np.concatenate([h, (h * [-1, 1])[::-1][1:]]), 161)[:-1]     # noqa: E731
    rim, face = both(half), both(seal)
    area = lambda P: 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])                                       # noqa: E731
    if area(rim) < 0:
        rim, face = rim[::-1], face[::-1]
    lens = spline(np.array([(9, 17), (22, 22), (43, 28), (62, 26.5), (73, 17), (76, 3), (69, -12), (55, -24), (41, -25.5), (30, -18), (19, 0), (9, 11), (9, 17)], float) * [0.90, 0.95], 56)[:-1]
    lens = lens if area(lens) < 0 else lens[::-1]
    left = (lens * [-1, 1])[::-1]
    z0, y0 = e[2] - 4, -107.5
    curve = lambda u: 8.0 * (np.abs(u) / 76) ** 2                                       # noqa: E731  the frame follows a face
    put = lambda u, v, h: np.stack([np.asarray(u, float), y0 + curve(np.asarray(u, float)) - h, z0 + np.asarray(v, float) + 0 * h], -1)    # noqa: E731
    flip = lambda q: (q * [-1, 1])[::-1]                                                # noqa: E731  the slab looks along +h, which is -y: seen from there her left is on the right
    m.slab("frame", rim, [lens, left], 11.0, 2.4, lambda p, h: put(p[:, 0], p[:, 1], h), step=7, dens=1.9, dens_back=0.6, **k)
    for q in (lens[::-1], left[::-1]):
        c = q.mean(0)
        m.slab("glass", c + (q - c) * 1.04, [], 3.0, 0.4, lambda p, h: put(p[:, 0], p[:, 1], 0.5 + h), step=8, dens=1.4, dens_back=0.05, **k)
    # the skirt: from the frame back to her skin, over the nose, and a lip that lies on the skin
    n = 160
    R = np.concatenate([rim, rim[:1]])
    S = np.concatenate([face, face[:1]])
    rows, t_ = [], np.concatenate([np.linspace(0, 1, 15)])
    ys = np.array([L.y_skin(u, z0 + v + 2) for u, v in S])
    grow = unit(R - R.mean(0))
    for t in t_:
        w = t * t * (3 - 2 * t)
        uv = R * (1 - w) + S * w + grow * (3.0 * math.sin(PI * min(1, t * 1.6)) * (t < 0.625))[None] if t < 0.625 else R * (1 - w) + S * w
        y = (y0 + curve(R[:, 0]) + 5.0) * (1 - t) + (ys - 0.9) * t
        sk = np.array([L.y_skin(u, z0 + v + 2 * w) for u, v in uv])
        y = np.minimum(y, sk - (6.5 * (1 - t ** 6) + 0.9))
        rows.append(np.column_stack([uv[:, 0], y, z0 + uv[:, 1] + 2 * w]))
    c = S.mean(0)
    for f, a in ((0.95, 0.7), (0.86, 0.6)):
        uv = c + (S - c) * f
        rows.append(np.column_stack([uv[:, 0], [L.y_skin(u, z0 + v + 2) - a for u, v in uv], z0 + uv[:, 1] + 2]))
    P = np.stack(rows)
    P[1:-3, :, 1] = np.stack([np.convolve(np.concatenate([q[-4:-1], q, q[1:4]]), np.ones(7) / 7, "valid") for q in P[1:-3, :, 1]])
    for i in range(1, len(P) - 3):                                                     # and nowhere into her
        far = [max((L.y_skin(x, z + d, 900.0) * -1 for d in (-5, 0, 5)), default=-900) for x, _, z in P[i]]
        P[i, :, 1] = np.minimum(P[i, :, 1], -np.array(far) - 2.6 * (1 - (i / 14) ** 6) - 0.9)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))])
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    m.grid("skirt", P, np.stack([np.broadcast_to(s[None], P.shape[:2]), np.broadcast_to(-t[:, None], P.shape[:2])], -1), None, flip=False, dens=1.4, smooth=65, **k)
    for sg in (-1, 1):                                                                 # buckles, and the strap round the hood
        b = put(np.array(77.0 * sg), np.array(3.0), np.array(-6.0))
        m.box("frame", b + V3(1.5 * sg, 6, 0), (8, 26, 15), 3.0, seg=2, dens=1.7, **k)
        m.box("frame", b + V3(5.0 * sg, 15, 0), (6, 9, 27), 2.2, seg=2, dens=1.7, **k)
    if not worn:
        return
    pts = []
    for a in np.linspace(-62, 242, 60):                                                # 0 her left, 90 behind her
        d = V3(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        z = z0 + 2 - 12 * np.clip(math.sin(math.radians(a)), 0, 1)
        q = L.hit(L.hood, V3(0, 8, z) + d * 260, -d)
        if q is not None and q[1] > -62:
            pts.append(q + d * 3.4)
    pts = np.array(pts)
    a, b = put(np.array(83.0), np.array(3.0), np.array(-22.0)), put(np.array(-83.0), np.array(3.0), np.array(-22.0))
    path = spline(np.concatenate([[b if pts[0][0] < 0 else a], pts[1:-1], [a if pts[0][0] < 0 else b]]), 110)
    w = np.linspace(0, 1, 110)
    strap(m, o, "strap", path, V3(0, 0, 1), 21 + 24 * np.exp(-((w - 0.5) / 0.26) ** 4), 3.2, 1.3)


# ------------------------------------------------------------------ the loop: mouthpiece and hoses, in her mouth or on her chest
LIPS = V3(0, -100, 1549)


def shoulder(L, x, y, r=22.5):
    q = L.hit(L.suit, (x, y, 1700), (0, 0, -1))
    return V3(x, y, (q[2] if q is not None else 1390) + r)


def hose_paths(L):
    """The way of the left hose from the mouth, from the chest, and from the shoulder to the set's port behind it: they meet over the collar bone."""
    P = L.places
    meet = [shoulder(L, 104, -30), shoulder(L, 104, -8), shoulder(L, 103, 16)]
    meet[0][2] = max(meet[0][2], meet[1][2] - 3)
    c = SET_AT
    port = c + FB @ V3(22, 98, 640)
    chest = L.hit(L.suit, (0, -500, P["zs"] * 1000 - 118), (0, 1, 0))
    down = V3(0, chest[1] - 27, chest[2])
    mouth = LIPS + V3(0, -38.5, 0)
    up = spline(np.array([mouth + V3(47, 0, 0), mouth + V3(60, 0, 0), mouth + V3(86, 9, -7), mouth + V3(107, 32, -36), mouth + V3(112, 62, -72), meet[0] + V3(4, -20, 6), meet[0], meet[1]], float), 120)
    dn = spline(np.array([down + V3(47, 0, 0), down + V3(60, 0, 3), down + V3(84, 2, 24), down + V3(98, 6, 62), V3(105, L.hit(L.suit, (103, -500, 1345), (0, 1, 0))[1] - 26, 1350), meet[0] + V3(1, -26, -16), meet[0], meet[1]], float), 120)
    back = spline(np.array([meet[1], meet[2], V3(103, 40, max(meet[2][2] - 2, port[2] + 34)), port + V3(2, -12, 46), port + V3(0, 0, 22), port], float), 90)
    return mouth, up, down, dn, back


SET_AT = V3(0, 0, 0)


def loop(m, L):
    mouth, up, down, dn, back = hose_paths(L)
    for o, at, path, shut in (("Dive_LoopIn", mouth, up, False), ("Dive_LoopDown", down, dn, True)):
        M = FB if not shut else rot((1, 0, 0), 12) @ FB
        mouthpiece(m, o, M, at, shut)
        for s in (1, -1):
            P, r = corrugated(path * [s, 1, 1], 17.5)
            m.tube("hose", P, r, 14, dens=1.05, smooth=70, obj=o)
            clamp(m, o, P, 3)


def reg(m, L):
    o = "Dive_Reg"
    at = LIPS + V3(0, -42.5, 1)
    q, d = second_stage(m, o, FB, at)
    neck = lambda a, z, r=15.0: L.hit(L.hood, V3(260 * math.cos(math.radians(a)), 260 * math.sin(math.radians(a)), z), V3(-math.cos(math.radians(a)), -math.sin(math.radians(a)), 0)) + r * V3(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)      # noqa: E731
    path = spline(np.array([q, q + d * 22, V3(-88, -112, 1536), V3(-104, -72, 1508), neck(196, 1482, 20), neck(160, 1470), neck(125, 1466), neck(92, 1464), neck(62, 1462)], float), 90)
    print("hose of the second stage %.0f mm" % np.linalg.norm(np.diff(path, axis=0), axis=1).sum())
    m.tube("lead", path, np.interp(np.linspace(0, 1, 90), [0, 0.06, 0.07, 1], [7.4, 7.0, 5.6, 5.6]), 12, dens=1.3, smooth=60, obj=o)


# ------------------------------------------------------------------ what sits on the suit
def body(m, L):
    P = L.places
    for i, (p, t, n) in enumerate(P["lead"]):                                          # lead on the belt
        o = "lead"
        t, n = unit(t), unit(n - t * (n @ t))
        M = np.stack([t, np.cross(n, t), n], 1)
        c = p * 1000 + n * 13.0
        big = 1.0 if i < 4 else 0.9
        m.box("lead_", (0, 0, 0), (74 * big, 62, 25), 7.0, M=M, seg=3, n=(3, 3, 1), at=c, deform=lambda q, n=n: q + V3(0, 0, 1) * (-0.0021 * q[..., :1] ** 2), dens=1.3, obj=o)
        for s in (-1, 1):                                                              # the belt comes out at its ends
            m.box("dark", (0, 0, 0), (3.0, 50, 7), 1.0, M=M, at=c + M @ V3(s * 36.6 * big, 0, -5), dens=0.8, obj=o)
    # the valve on the chest, with its hose; the valve on the left arm
    q, n = P["inflate"]
    n = unit(np.asarray(n) * (1 if n[1] < 0 else -1))
    u = unit(np.cross(n, V3(0, 0, 1)))
    M = np.stack([u, np.cross(n, u), n], 1)
    o, c = "valve", q * 1000 + n * 1.0
    m.lathe("plastic", [(29, -4), (29, 2), (26, 5), (23, 6), (23, 14), (21, 17), (12, 18), (11, 16.5), (9, 16.5), (8.6, 21), (7, 22), (0.01, 22.2)], 36, M, c, dens=1.6, smooth=32, cuts=(6,), obj=o)
    d = unit(M @ rot((0, 0, 1), -35) @ V3(-1, 0, 0))
    d = d if d[0] > 0 else -d
    m.tube("steel", [c + n * 10 + d * 20, c + n * 10 + d * 34, c + n * 10 + d * 40, c + n * 10 + d * 54], [5.5, 5.5, 7.2, 7.0], 14, dens=1.5, obj=o)
    path = [c + n * 10 + d * 50, c + n * 11 + d * 72]
    for g, z in ((38, -172), (62, -186), (86, -205), (108, -232)):                      # round her left side, towards the bottle under her arm
        e = V3(math.sin(math.radians(g)), -math.cos(math.radians(g)), 0)
        h = L.hit(L.suit, V3(0, -8, P["zs"] * 1000 + z) + e * 205, -e)
        if h is not None:
            path.append(h + e * 10)
    m.tube("lead", spline(np.array(path, float), 60), 4.7, 10, dens=1.2, smooth=60, obj=o)
    q, d = P["dump"]
    u = unit(np.cross(d, V3(0, 0, 1)))
    M = np.stack([u, np.cross(d, u), d], 1)
    m.lathe("plastic", [(27, -5), (27, 3), (25, 5), (25, 15), (22.5, 18), (14, 19.5), (0.01, 19.8)], 32, M, q * 1000, dens=1.5, smooth=32, cuts=(3,), obj="dump")
    # the hoses from the set to the shoulders
    _, _, _, _, back = hose_paths(L)
    for s in (1, -1):
        X, r = corrugated(back * [s, 1, 1], 17.5)
        m.tube("hose", X, r, 14, dens=0.95, smooth=70, obj="hoses")
        clamp(m, "hoses", X, len(X) - 6)
        t = unit(back[3] - back[0]) * V3(s, 1, 1)                                        # the joint over the collar bone: a black sleeve with a clip at each end
        u = unit(np.cross(t, V3(0, 0, 1)))
        M = np.stack([u, np.cross(t, u), t], 1)
        m.lathe("plastic", [(18.5, -21), (20.6, -20), (20.6, -13), (22.4, -11), (22.4, 11), (20.6, 13), (20.6, 20), (18.5, 21)], 30, M, back[0] * [s, 1, 1], dens=1.4, smooth=35, obj="hoses")


def the_set(L):
    """The case of the set of 4.1, without its hoses and straps, on her back; it keeps its own textures."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    sys.path[:0] = ["/home/claude/work/hands"]
    import glove_tex as gt
    D = pickle.load(open(os.environ.get("TD_SUPPLIES", "/home/claude/work/dive/supplies.pkl"), "rb"))["Set"][0]
    V, T, U = D["V"] * 1000, D["T"], D["U"]
    _, v = np.unique(np.round(V * 20).astype(np.int64), axis=0, return_inverse=True)
    t = v.ravel()[T]
    _, lab = connected_components(coo_matrix((np.ones(len(t) * 2), (t[:, [0, 1]].ravel(), t[:, [1, 2]].ravel())), shape=(v.max() + 1,) * 2), directed=False)
    c = lab[t[:, 0]]
    keep = np.zeros(len(T), bool)
    for i in np.unique(c):
        q = V[T[c == i]].reshape(-1, 3)
        keep[c == i] = q[:, 0].max() < 106 and q[:, 2].max() < 650 and not (q[:, 2].max() > 612 and np.ptp(q[:, 0]) < 14)
    T, U = T[keep], U[keep]
    u, i = np.unique(T, return_inverse=True)
    v, t, w = gt.decimate(V[u] / 1000, i.reshape(-1, 3), U.astype(float), min(1.0, 9000 / len(T)))
    v = np.asarray(v) * 1000
    print("the set: %d of %d triangles, now %d" % (keep.sum(), len(keep), len(t)))
    return v, np.asarray(t), np.asarray(w)


def place_set(L):
    global SET_AT
    top = L.places["zs"] * 1000 + 6
    wall = [q[1] * 1000 for z, q in L.places["back"]["wall"] if q is not None and z * 1000 < top - 10]
    SET_AT = V3(0, max(wall) + 85 + 6.5, top - 607)
    print("the set stands at", SET_AT.round(0))


# ------------------------------------------------------------------ the fins
def fins(m, L):
    """Short, heavy, black: a shoe of thick rubber over the boot, a broad blade with rails and slots, a steel spring round the heel."""
    from scipy.spatial import cKDTree
    import dress  # noqa: F401
    from shell import trim, voxels
    b = L.b
    B = np.load(CLOTH + "out/lenad_boots.npz", allow_pickle=True)
    X, Q = B["X"], [tuple(int(i) for i in dict.fromkeys(f)) for f in B["F"]]
    T = np.array([t for f in Q for t in (((f[0], f[1], f[2]), (f[0], f[2], f[3])) if len(f) == 4 else ((f[0], f[1], f[2]),))])
    from body import vnormals
    N = vnormals(X, T)
    for sd, s in (("l", 1), ("r", -1)):
        o = "fin_" + sd
        A, J = b.h("foot_" + sd), b.h("ball_" + sd)
        a = unit((J - A) * [1, 1, 0])
        c = np.array([-a[1], a[0], 0]) * 1.0                                           # to her left
        t = T[(X[T][:, :, 0] * s > 0).all(1)]
        u, i = np.unique(t, return_inverse=True)
        v, n = X[u], N[u]
        n = n if (n * (v - v.mean(0))).sum() > 0 else -n
        V, F_ = b.closed(v + n * 0.0062, i.reshape(-1, 3))
        w, f = voxels([(V, F_)], 0.0062, 8)
        al = lambda p: (np.asarray(p) - A) @ a                                         # noqa: E731
        edge = lambda p: np.minimum(al(p) + 0.012 - 0.42 * np.clip(p[:, 2] - 0.030, 0, 1) - 0.6 * np.clip(0.030 - p[:, 2], 0, 0.03), 0.088 - p[:, 2])      # noqa: E731
        w, f = trim(w, f, edge, np.ones(len(w), bool))
        tr = np.array([t_ for q in f for t_ in (((q[0], q[1], q[2]), (q[0], q[2], q[3])) if len(q) == 4 else ((q[0], q[1], q[2]),))])
        uu, ii = np.unique(tr, return_inverse=True)
        v3, t3, uv = G.unwrap(w[uu] * 1000, ii.reshape(-1, 3), 2600, 60)
        for g in G.uv_islands(t3, uv):
            m.add("fin", v3, t3[g], uv[g], None, dens=1.0, smooth=60, obj=o)
        toe = al(X[u]).max() * 1000
        wide = np.abs((X[u] - A) @ c)[X[u][:, 2] < 0.04].max() * 1000
        base = V3(*(A * 1000 * [1, 1, 0])) + V3(0, 0, -6)
        off = ((X[u][al(X[u]) > (toe / 1000 - 0.08)] - A) @ c).mean() * 1000           # the toes do not lie on the axis
        drop = math.tan(math.radians(9))
        pt = lambda x, y, z: base + a * np.asarray(x)[..., None] + c * (np.asarray(y) + off)[..., None] + V3(0, 0, 1) * (np.asarray(z) - drop * np.clip(np.asarray(x) - toe + 40, 0, None) - 0.00012 * np.clip(np.asarray(x) - toe - 60, 0, None) ** 2)[..., None]      # noqa: E731
        x0, x1 = toe - 74, toe + 262
        half = np.array([(x0, 40), (x0 + 30, wide * 0.86), (toe - 8, wide * 1.00), (toe + 40, 74), (toe + 110, 92), (toe + 190, 104), (toe + 240, 108), (x1 - 6, 104), (x1, 92), (x1 - 4, 50), (x1 - 12, 0)], float)
        out = np.concatenate([half, (half * [1, -1])[::-1][1:]])
        out = spline(out, 121)
        area = 0.5 * np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])
        out = out if area > 0 else out[::-1]
        slots = []
        for y in (-34, 0, 34):                                                         # three slots, as in the fins of old
            q = np.linspace(0, TAU, 29)[:-1]
            e = np.stack([toe + 46 + 30 * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.6, y * 1.05 + 11.0 * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.8], 1)
            slots.append(e[::-1])
        thick = lambda x: np.interp(x, [toe - 40, toe + 60, x1], [1.0, 0.9, 0.55])      # noqa: E731
        m.slab("fin", out, slots, 9.0, 2.4, lambda p, h: pt(p[:, 0], p[:, 1], h * thick(p[:, 0])), step=15, dens=1.0, dens_back=0.9, obj=o)
        for y0, hgt in ((1, 1.0), (-1, 1.0)):                                          # rails, and two lower ribs
            q = half[1:8] * [1, y0 * 0.965]
            q = spline(q, 40)
            h = np.interp(np.linspace(0, 1, 40), [0, 0.18, 0.5, 1], [13, 17, 12, 5.5])
            for i_, up in ((0, 1), (1, -1)):
                P = pt(q[:, 0], q[:, 1], up * h * 0.55)
                m.tube("fin", P, h * 0.62, 9, dens=0.9, smooth=50, obj=o)
        for y in (-17, 17):
            q = np.stack([np.linspace(toe + 6, toe + 214, 26), y * np.linspace(1.0, 1.75, 26)], 1)
            h = np.interp(np.linspace(0, 1, 26), [0, 0.2, 1], [6, 8, 2.5])
            m.tube("fin", pt(q[:, 0], q[:, 1], h * 0.45), h * 0.62, 8, dens=0.9, smooth=50, obj=o)
        # the spring and the eyes it hangs in
        heel = X[u]
        hs = heel[(heel[:, 2] > 0.026) & (heel[:, 2] < 0.080) & (al(heel) < 0.022)]
        ring = []
        for g in np.linspace(-92, 92, 40):
            d = -a * math.cos(math.radians(g)) + c * math.sin(math.radians(g))
            mid = A * [1, 1, 0] + a * 0.0
            r = ((hs - mid) @ d).max()
            ring.append(((mid + d * (r + 0.0085)) * 1000) + V3(0, 0, 54 - 20 * abs(g) / 92))
        ring = spline(np.array(ring), 170)
        s_ = np.arange(170)
        m.tube("spring", ring, 4.4 + 0.5 * np.cos(s_ * TAU / 3.0), 9, dens=1.1, smooth=60, obj=o)
        for e_, k_ in ((ring[0], 1), (ring[-1], -1)):
            M = np.stack([a, c, V3(0, 0, 1)], 1)
            m.box("fin", e_ + a * 13 - c * k_ * 1.5, (34, 12, 17), 4.0, M=M, seg=2, dens=1.1, obj=o)
        print(o, "toe %.0f, half as wide as %.0f" % (toe, wide))


# ------------------------------------------------------------------ paint
def paint(A):
    A.ao = A.rays(40, 40.0, bias=0.9)
    p, l, q, nn = A.p, A.l, A.on, A.n
    n1, n2, n3 = fbm(p, 110, 1, 4), fbm(p, 21, 2, 5), fbm(p, 2.0, 3, 4)
    s1, s2, s3 = A.lines(5, 2600, (5, 80), 1.0, 0.4, bright=(0.2, 0.9)), A.lines(6, 620, (5, 40), 2.0, 0.5), A.lines(7, 1500, (2, 12), 1.0, 0.8)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    one = lambda *c: np.array(c, F)                                                    # noqa: E731
    A.lay(np.ones(A.k), (0.022, 0.022, 0.023), 0.72)
    # the helmet: white once; rock, mud and rucksacks since
    w = q("white")
    A.lay(w * 1.0, one(0.500, 0.495, 0.465) * (1 + 0.05 * n1 + 0.03 * n2)[:, None], 0.52 + 0.05 * n2)
    A.lay(w * sm(-0.1, 0.5, n1 + 0.4 * n2) * 0.45, (0.400, 0.380, 0.325), 0.60)
    up = np.clip(nn[:, 2] * 0.6 + 0.5, 0, 1)
    A.lay(w * s1 * np.clip(0.55 + n1, 0, 1) * 0.55 * up, (0.190, 0.182, 0.162), 0.75)
    A.lay(w * s2 * np.clip(0.55 + 0.9 * n1, 0, 1) * 0.80 * up, (0.105, 0.100, 0.092), 0.82)
    A.h -= w * (0.03 * s1 + 0.16 * s2) * up
    A.lay(w * edge * sm(-0.1, 0.3, n2 + 0.4 * n3) * 0.35, (0.215, 0.205, 0.180), 0.75)
    chip = w * sm(0.50, 0.60, fbm(p, 5.0, 9, 4) + 0.45 * n1 + 0.10 * edge)
    A.lay(chip * 0.45, (0.190, 0.183, 0.168), 0.8)
    s4 = A.lines(8, 420, (12, 90), 2.0, 0.25, bright=(0.5, 1.0))
    A.lay(w * s4 * np.clip(0.45 + n1, 0, 1) * 0.70 * up, (0.125, 0.119, 0.108), 0.82)
    A.h -= w * s4 * 0.12 * up
    f = q("fitting", "frame", "plastic", "lever")
    A.lay(f * 1.0, one(0.024, 0.024, 0.026) * (1 + 0.1 * n2)[:, None], 0.58 + 0.05 * n2)
    A.lay(f * np.maximum(s1 * 0.75, edge * sm(-0.1, 0.3, n2 + 0.4 * n3) * 0.6), (0.098, 0.097, 0.093), 0.72)
    A.lay(q("lever") * 1.0, one(0.088, 0.068, 0.018) * (1 + 0.1 * n2)[:, None], 0.60)
    A.lay(q("lever") * np.maximum(s1, edge * 0.7), (0.105, 0.095, 0.070), 0.75)
    rb = q("rubber", "skirt", "tube", "fin", "lead", "hose", "tie")
    A.lay(rb * 1.0, one(0.0165, 0.0165, 0.0170) * (1 + 0.12 * n2)[:, None], 0.76 + 0.04 * n2)
    A.lay(rb * sm(-0.2, 0.8, n1 + 0.8 * n2 + 0.3 * n3) * 0.30, (0.040, 0.039, 0.0375), 0.86)        # the grey bloom of old rubber
    A.lay(rb * edge * sm(-0.15, 0.3, n2 + 0.4 * n3) * 0.45, (0.080, 0.078, 0.074), 0.88)
    A.lay(q("tube", "fin") * (0.5 * s1 + 0.7 * s2) * 0.7, (0.090, 0.088, 0.083), 0.88)
    A.h += q("fin") * (0.10 * n2 + 0.05 * n3) - q("fin") * 0.10 * s2
    A.h += q("tube") * (0.35 * n2 + 0.10 * np.sin(l[:, 1] * TAU / 5.5))                # the mould marks of an inner tube
    ridge = 0.5 + 0.5 * np.cos(l[:, 0] * TAU / 6.6)
    A.lay(q("hose") * ridge * sm(-0.10, 0.35, n2 + 0.4 * n3) * 0.55, (0.078, 0.076, 0.072), 0.86)
    A.lay(q("hose") * (1 - ridge) * 0.55, (0.055, 0.048, 0.038), 0.92)
    A.lay(q("tie") * 1.0, (0.200, 0.198, 0.190), 0.6)
    st = q("steel", "spring")
    A.lay(st * 1.0, one(0.300, 0.297, 0.288) * (1 + 0.08 * n2)[:, None], 0.44 + 0.08 * n2, 0.90)
    A.lay(st * sm(0.05, 0.42, n2 + 0.5 * n3 + 0.2 * sm(0.7, 0.3, A.ao)) * 0.65, (0.130, 0.100, 0.066), 0.74, 0.25)
    al = q("alu")
    A.lay(al * 1.0, one(0.020, 0.020, 0.022) * (1 + 0.1 * n2)[:, None], 0.54 + 0.05 * n2, 0.3)
    bare = al * np.clip(edge * sm(-0.35, 0.05, n2 + 0.4 * n3) + 0.7 * s2 + 0.5 * s3 + 0.7 * sm(0.34, 0.46, n2 + 0.3 * n3), 0, 1)
    A.lay(bare * 0.9, one(0.330, 0.328, 0.318) * (1 + 0.08 * n2)[:, None], 0.46, 0.88)
    A.lay(q("dark") * 1.0, (0.006, 0.006, 0.006), 0.9)
    r = np.hypot(l[:, 1] * 0, l[:, 1])
    A.lay(q("lens") * 1.0, one(0.30, 0.30, 0.28) * np.ones(A.k, F)[:, None], 0.25)
    A.lay(q("lens") * sm(4.0, 2.0, r), (0.55, 0.52, 0.36), 0.3)
    ld = q("lead_")                                                                    # lead in a coat of plastic, knocked off at the corners
    A.lay(ld * 1.0, one(0.028, 0.029, 0.031) * (1 + 0.1 * n2)[:, None], 0.66)
    b_ = ld * np.clip(edge * sm(-0.30, 0.10, n2 + 0.4 * n3) + sm(0.32, 0.42, n2 + 0.3 * n3) + 0.6 * s2, 0, 1)
    A.lay(b_ * 0.95, one(0.135, 0.137, 0.140) * (1 + 0.12 * n2 + 0.1 * n3)[:, None], 0.70, 0.35)
    A.h += ld * 0.25 * n2 - b_ * 0.35
    wb = q("web")
    A.lay(wb * 1.0, one(0.022, 0.022, 0.024) * (1 + 0.15 * n2)[:, None], 0.93)
    A.h += wb * 0.20 * np.sin(l[:, 0] * TAU / 2.2)
    A.lay(wb * sm(4.5, 7.5, np.abs(l[:, 1])) * np.clip(0.4 + n2 + 0.5 * n3, 0, 1) * 0.55, (0.095, 0.094, 0.090), 0.95)
    sp = q("strap")
    A.lay(sp * 1.0, one(0.0165, 0.0168, 0.0175) * (1 + 0.12 * n3)[:, None], 0.93)
    A.h += sp * (0.06 * np.sin(l[:, 0] * TAU / 1.4) * np.sin(l[:, 1] * TAU / 1.4) + 0.3 * n2)
    A.lay(sp * np.clip(sm(7, 21, np.abs(l[:, 1])) * (0.3 + n2 + 0.5 * n3), 0, 1) * 0.55, (0.075, 0.074, 0.071), 0.95)
    g = q("glass")
    A.lay(g * 1.0, (0.60, 0.62, 0.61), 0.10)
    A.lay(g * np.clip(s1 * 0.8 + s3, 0, 1) * 0.9, (0.80, 0.80, 0.79), 0.55)
    # silt in the corners and what never washes out
    A.lay(~g * sm(0.72, 0.28, A.ao + 0.1 * n2) * 0.55, SILT * 0.45, 0.93, 0.0)
    A.lay(~g * sm(0.0, 0.9, n1 + 0.8 * n2 + 0.3 * n3) * 0.12, SILT * 0.7, 0.92, 0.0)
    A.r = np.clip(A.r, 0.10, 1)


SLOTS = {"glass": "Glass", "lens": "Lamp"}
BONE = {"Dive_Helmet": "head", "Dive_Mask": "head", "Dive_LoopIn": "head", "Dive_Reg": "head", "Dive_LoopDown": "spine_05"}
WORN = {"lead": "pelvis", "valve": "spine_04", "dump": "upperarm_l", "hoses": "spine_03"}                                                # these go into the clothes


def bones():
    """Where each bone is at rest and how it is turned, in the body's frame."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=CAST + "MH_Lena_Body.fbx", automatic_bone_orientation=False, ignore_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    s = float(arm.matrix_world.to_scale()[0])
    o = {b.name: (np.linalg.qr(np.array(b.matrix_local)[:3, :3])[0] * 0 + np.array(b.matrix_local.to_3x3().normalized()), np.array(b.matrix_local)[:3, 3] * s * 1000) for b in arm.data.bones}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return o


def export(A, obj, group, name):
    """The workbench's export(), but the piece is chosen by itself: after bones() the workbench's own loop over the view layer finds nothing to write."""
    ob = A.object(obj, name, bpy.data.materials.get(group) or bpy.data.materials.new(group), 0.001)
    q = np.isin(A.isl, [k for k, i in enumerate(A.m.isl) if i["obj"] == obj])
    _, v = np.unique(A.vid[q].ravel(), return_inverse=True)                            # the triangles that object() kept, in its order
    T = v.reshape(-1, 3)
    keep = np.zeros(len(T), bool)
    keep[np.unique(np.sort(T, 1), axis=0, return_index=True)[1]] = True
    keep &= (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    part = np.array([A.m.isl[i]["part"] for i in A.isl[q]], object)[keep]
    idx = np.zeros(len(part), np.int32)
    for s in dict.fromkeys(K.SLOTS.values()):
        f = np.isin(part, [p for p, x in K.SLOTS.items() if x == s])
        if f.any():
            ob.data.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
            idx[f] = len(ob.data.materials) - 1
    ob.data.polygons.foreach_set("material_index", idx)
    bpy.context.view_layer.update()
    for o in list(bpy.context.view_layer.objects):
        if o is not None:
            o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    f = os.path.join(K.OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    c = np.array([x.co for x in ob.data.vertices]) * 1000
    print("%s: %d triangles, %s, from %s to %s mm, %d KB" % (name, len(ob.data.polygons), [x.name for x in ob.data.materials], c.min(0).round(0), c.max(0).round(0), os.path.getsize(f) // 1024), flush=True)
    assert os.path.getsize(f) > 20000, "nothing was written"
    bpy.data.objects.remove(ob)


def clothes(L, parts):
    """What goes with her body: pickles for blender/clothes/export_kit.py, every point with its bones."""
    names = list(L.wear["jacket"]["names"])
    ix = {n: i for i, n in enumerate(names)}

    def weld(objs, weigh):
        P = np.concatenate([parts[o]["P"] for o in objs]).reshape(-1, 3)
        N = np.concatenate([parts[o]["N"] for o in objs]).reshape(-1, 3)
        U = np.concatenate([parts[o]["UV"] for o in objs])
        who = np.concatenate([np.full(len(parts[o]["P"]) * 3, i) for i, o in enumerate(objs)])
        _, first, inv = np.unique(np.column_stack([np.round(P * 100), np.round(N * 30), who]).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        T = inv.ravel().reshape(-1, 3)
        k = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])
        W = np.zeros((len(first), len(names)))
        for i, o in enumerate(objs):
            q = who[first] == i
            W[q] = weigh(o, P[first][q])
        return dict(V=P[first] / 1000, T=T[k], UV=U[k], W=W)

    def rigid(o, P):
        W = np.zeros((len(P), len(names)))
        W[:, ix[WORN[o]]] = 1
        if o == "hoses":                                                               # from the set to the collar bones, that is from the middle of the back to its top
            from scipy.spatial import cKDTree
            way = hose_paths(L)[4]
            t = cKDTree(way).query(np.abs(P) * [1, 0, 0] + P * [0, 1, 1])[1] / (len(way) - 1.0)
            k = sm(0.80, 0.10, t)
            W[:, ix["spine_03"]], W[:, ix["spine_05"]] = 1 - k, k
        return W
    put = lambda k, d, name: (pickle.dump(dict(parts=[d], names=names, name=name, density=1), open(CLOTH + "out/%s.pkl" % k, "wb"), protocol=4), print(k, len(d["T"]), "triangles"))      # noqa: E731
    put("lenad_hard", weld([o for o in WORN if o in parts], rigid), "Sump42_Dive")
    v, t, w = the_set(L)
    W = np.zeros((len(v), len(names)))
    W[:, ix["spine_03"]] = 1
    put("lenad_set", dict(V=(v @ FB.T + SET_AT) / 1000, T=t, UV=w, W=W), "Supplies41_Set")
    b = L.b

    def fin(o, P):                                                                     # the shoe goes with the boot, the blade bends at the toes
        sd = o[-1]
        A, J = b.h("foot_" + sd) * 1000, b.h("ball_" + sd) * 1000
        a = unit((J - A) * [1, 1, 0])
        k = sm(-25.0, 45.0, (P - J) @ a)
        W = np.zeros((len(P), len(names)))
        W[:, ix["foot_" + sd]], W[:, ix["ball_" + sd]] = 1 - k, k
        return W
    put("lenadf_fins", weld(["fin_l", "fin_r"], fin), "Sump42_Dive")
    mouth, up, down, dn, back = hose_paths(L)

    def bends(o, P):                                                                   # from her head to her collar bones: the hose gives along its whole length
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(up, axis=0), axis=1))]) / 1000
        from scipy.spatial import cKDTree
        t = s[cKDTree(up).query(np.abs(P) * [1, 0, 0] + P * [0, 1, 1])[1]] / s[-1]
        k = sm(0.10, 0.95, t)
        W = np.zeros((len(P), len(names)))
        W[:, ix["head"]], W[:, ix["spine_05"]] = 1 - k, k
        return W

    def hangs(o, P):
        W = np.zeros((len(P), len(names)))
        W[:, ix["spine_05"]] = 1
        return W
    put("lenadin_loop", weld(["Dive_LoopIn"], bends), "Sump42_Dive")
    put("lenaddown_loop", weld(["Dive_LoopDown"], hangs), "Sump42_Dive")


def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["helmet", "mask", "loop", "reg", "body", "fins"]
    B = bones()
    L = Lena()
    place_set(L)
    M = G.Mesh(cut=600)
    for w in want:
        globals()[w](M, L)
    size = int(os.environ.get("TD_SIZE", "4096"))
    A = G.Atlas(M, size, size, gutter=4, rays=32, far=40.0, name="Dive")
    paint(A)
    K.TILES.clear()
    K.SLOTS.clear()
    K.SLOTS.update(SLOTS)
    K.PREFIX = "Sump42"
    K.save(A, "Dive")
    obj = np.array([M.isl[i]["obj"] for i in A.isl], object)
    part = np.array([M.isl[i]["part"] for i in A.isl], object)
    pickle.dump({o: dict(P=A.P[obj == o], N=A.N[obj == o], UV=A.uv[obj == o], part=part[obj == o].astype(str)) for o in dict.fromkeys(obj)}, open(SCRATCH + "dive_parts.pkl", "wb"))
    clothes(L, {o: dict(P=A.P[obj == o], N=A.N[obj == o], UV=A.uv[obj == o]) for o in dict.fromkeys(obj)})
    pickle.dump(dict(bones=B, set_at=SET_AT, paths=hose_paths(L)), open(SCRATCH + "dive_places.pkl", "wb"))
    for o in dict.fromkeys(obj):
        if o in BONE:
            R, h = B[BONE[o]]
            q = obj == o
            keepP, keepN = A.P.copy(), A.N.copy()
            A.P[q], A.N[q] = (A.P[q] - h) @ R, A.N[q] @ R                              # into the bone's own frame
            export(A, o, "Dive", "SM_Sump42_" + o)
            A.P, A.N = keepP, keepN
    for b in ("head", "spine_05"):
        R, h = B[b]
        print("bone", b, "at", (h / 10).round(2), "axes in the body's frame", R.T.round(3).tolist())


if __name__ == "__main__":
    main()
