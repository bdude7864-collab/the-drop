"""THE DROP - mission 3.6 "Theo's Line": his two crutches, the rope bag that lies over the sill, and the two halves of a hauling rig of five to one, see unreal/Setup/SPEC_M36_TheosLine.md.
python3 blender/line36/td_line36_gear.py [Crutch Rig Bag]          writes export/line36/SM_Line36_*.fbx and T_Line36_*.png

Runs where bpy, numpy, OpenCV, scipy and scikit-image are. Millimetres. Unreal turns y round: what Unreal calls +y is -y here. The workbench is blender/garage/td_garage_lib.py, the kit
blender/below22/td_below22_kit.py. The slot Rope wears the game's own rope.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("TD_BELOW22_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "line36")))
os.environ["TD_KIT_PREFIX"] = "Line36"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "pool28", "crypt31"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, unit  # noqa: E402
from td_under24_paper import read, words  # noqa: E402

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Line36_"
CLAY = np.array([0.165, 0.135, 0.096], F)


# ------------------------------------------------------------------ the crutches
GRIP, CUFF = 810.0, 1040.0


def one_crutch(m, o):
    """A British elbow crutch, 1.07 m. The origin is the rubber tip, the tube stands straight up along z, 22 thick; the grip, 0.81 up, points to +x, the cuff for the arm is 0.23 above it."""
    k = dict(obj=o)
    top = 1066.0
    for a, b in ((38, 398), (398, 640), (640, 810), (810, top)):     # the tube, in lengths that fit on the sheet
        m.lathe("tube", [(11, a), (11, (2 * a + b) / 3), (11, (a + 2 * b) / 3), (11, b)], 36, np.eye(3), dens=1.0, smooth=60, **k)
    m.lathe("plastic", [(11, top - 1), (10.6, top + 1.4), (7, top + 2.6), (0.01, top + 3)], 28, np.eye(3), dens=1.0, **k)
    m.lathe("rubber", [(0.01, 0), (9, 0), (10, 2.2), (14, 2.2), (15, 0), (19, 0), (21.5, 1.5), (22, 5), (21, 9), (17.5, 15), (15.8, 24), (15.4, 42), (15.0, 50), (14.2, 53), (11.5, 53.6), (11, 52)], 48, np.eye(3), dens=1.2, smooth=40, cuts=(6, 9),
            wob=None, **k)
    m.lathe("plastic", [(11.2, 372), (13.6, 373), (14.4, 376), (14.4, 402), (13.6, 405), (11.2, 406)], 40, np.eye(3), dens=1.2, smooth=40, **k)                                   # the collar where it is made longer
    for z in np.arange(140, 372, 25.4):                              # the holes for its button, one a hand's breadth from the next
        m.lathe("hole", [(3.4, 0), (3.4, -0.5), (0.01, -0.5)][::-1], 16, rot((1, 0, 0), 90), V3(0, -10.72, z), dens=1.0, **k)
    m.lathe("steel", [(3.1, -1), (3.1, 1.2), (2.2, 2.2), (0.01, 2.5)], 14, rot((1, 0, 0), 90), V3(0, -10.4, 389), dens=1.3, **k)
    # the grip: moulded round the tube, a hump for the palm, fingers' waves below
    def hand(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - GRIP
        t = np.clip((x + 8) / 126, 0, 1)
        cz = 5.0 * np.sin(np.clip((x - 10) / 92, 0, 1) * PI) + 4.0 * sm(96, 118, x)
        ry = 14.5 + 2.6 * np.sin(np.clip((x - 12) / 90, 0, 1) * PI) + 3.4 * sm(98, 114, x) + 3.0 * sm(16, 2, x)
        rz = 15.0 + 3.0 * np.sin(np.clip((x - 18) / 80, 0, 1) * PI) + 4.0 * sm(98, 114, x) + 6.0 * sm(18, 2, x)
        wave = 1.3 * np.cos(x / 21.5 * TAU) * (z - cz < 0) * sm(12, 24, x) * sm(108, 96, x)
        r = np.hypot(y / ry, (z - cz) / rz)
        body = (r - 1) * 14 + wave
        end = np.maximum(x - 116 + 0.012 * (y ** 2 + z ** 2), -x - 30)
        sleeve = np.hypot(np.hypot(x, y) - 0, 0) - 16.8
        sleeve = np.maximum(sleeve, np.abs(z) - 27 - 0.0 * t)
        a = np.maximum(body, np.maximum(end, -x - 2))
        h = np.clip(0.5 + 0.5 * (sleeve - a) / 7.0, 0, 1)
        return sleeve + (a - sleeve) * h - 7.0 * h * (1 - h)
    m.soft("grip", lambda P: np.maximum(hand(P), 10.6 - np.hypot(P[:, 0], P[:, 1])), V3(-22, -26, GRIP - 32), V3(122, 26, GRIP + 32), 1.9, 9000, obj=o, dens=1.25, drop=lambda c, n: np.hypot(c[:, 0], c[:, 1]) < 11.2)
    # the cuff: an open band, 95 wide, on a tongue that is riveted to the tube; the arm lies before the tube
    th = np.linspace(math.radians(52), math.radians(308), 74)        # it is open to the front
    z = np.linspace(-1, 1, 19)
    T, Z = np.meshgrid(th, z, indexing="ij")
    cx = 46.0
    flare = 1 + 0.045 * Z ** 2 + 0.05 * np.exp(-((np.abs(T - PI) - 2.0) / 0.5) ** 2) * (T > 0)
    high = 23.0 * (1 - 0.35 * sm(1.35, 2.25, np.abs(T - PI)))
    R0 = np.stack([cx + 49.0 * np.cos(T) * flare, 47.0 * np.sin(T) * flare, CUFF + Z * high + 5.0 * np.cos(T - PI) * 0], -1)
    n = unit(np.stack([np.cos(T), np.sin(T), 0.10 * Z], -1))
    L = np.stack([T * 48, Z * 23, 0 * T], -1)
    uv = np.stack([T * 48, Z * 23], -1)
    for sg in (1, -1):
        m.grid("plastic" if sg > 0 else "cuffin", R0 + n * 1.7 * sg, uv * [1, 1], L, flip=sg < 0, dens=1.2, smooth=60, **k)
    b = np.concatenate([np.stack([R0[:, 0], R0[:, 0]], 0)[0], R0[-1, 1:], R0[::-1, -1][1:], R0[0, ::-1][1:]])
    bn = np.concatenate([n[:, 0], n[-1, 1:], n[::-1, -1][1:], n[0, ::-1][1:]])
    e = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1))])
    d = unit(np.gradient(b, axis=0))
    out = unit(np.cross(d, bn))
    rim = np.stack([b + bn * 1.7, b + bn * 0.8 + out * 0.9, b - bn * 0.8 + out * 0.9, b - bn * 1.7], 1)
    m.grid("plastic", rim, np.stack(np.broadcast_arrays(e[:, None], np.array([0, 1.3, 2.9, 4.2])[None]), -1), None, flip=False, dens=1.0, smooth=70, **k)
    m.box("plastic", (-0.5 - 1.5, 0, CUFF), (8, 26, 58), 3.0, seg=2, n=(1, 3, 5), dens=1.1, **k)
    for zz in (-17, 17):
        m.lathe("steel", [(4.6, 0), (4.2, 1.6), (2.2, 2.5), (0.01, 2.6)], 16, rot((0, 1, 0), 90), V3(1.9 + 0.2, 0, CUFF + zz), dens=1.2, **k)
        m.lathe("steel", [(4.6, 0), (4.2, 1.6), (2.2, 2.5), (0.01, 2.6)], 16, rot((0, 1, 0), -90), V3(-10.8, 0, CUFF + zz), dens=1.2, **k)


def crutches(m):
    one_crutch(m, N_ + "Crutch")
    lib = G.Mesh()
    lib.isl = [i for i in m.isl if i["obj"] == N_ + "Crutch"]
    lib.seat = V3(0, 0, 0)
    m.copies(lib, np.eye(3), V3(0, 0, 0), N_ + "CrutchTaped")        # the same crutch, and grey tape from Theo's suit round it
    a = np.linspace(0, TAU * 5.2, 330)
    v = np.linspace(-1, 1, 13)
    A_, V_ = np.meshgrid(a, v, indexing="ij")
    S3 = np.stack([14 * np.cos(A_), 14 * np.sin(A_), A_ * 8 + V_ * 24], -1).reshape(-1, 3)
    n1, n2 = fbm(S3, 24, 5, 3).reshape(A_.shape), fbm(S3 * [1, 1, 3], 9, 6, 3).reshape(A_.shape)
    r = 11.25 + 0.16 * A_ / TAU + 0.35 * np.clip(n1, 0, 1) + 0.55 * np.clip(n2 - 0.15, 0, 1)
    end = sm(TAU * 5.05, TAU * 5.2, A_)
    r = r + end * 2.6 * np.clip(0.4 + n1, 0, 1)                      # its end has let go a little
    z = 604 + 12.5 * (A_ / TAU - 2.6) + 3.0 * np.sin(A_ * 0.5 + 1) + V_ * 24.0
    P = np.stack([r * np.cos(A_ + 0.8), r * np.sin(A_ + 0.8), z], -1)
    L = np.stack([A_ * 11.6, V_ * 24, 0 * A_], -1)
    m.grid("tape", P, L[..., :2], L, flip=False, obj=N_ + "CrutchTaped", dens=1.0, smooth=65)
    for e in (0, -1):
        E = np.stack([P[:, e], P[:, e] * [0.0, 0.0, 1.0] + (P[:, e] * [1, 1, 0]) * (10.9 / np.hypot(P[:, e, 0], P[:, e, 1]))[:, None]], 1)
        m.grid("tape", E, np.stack(np.broadcast_arrays(a[:, None] * 11.6, np.array([0, 1.0])[None]), -1), np.stack(np.broadcast_arrays(a[:, None] * 11.6, np.array([24.0 if e else -24.0, 0])[None], 0.0), -1), flip=e == 0, obj=N_ + "CrutchTaped", dens=0.7)


def paint_crutch(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 130, 1, 4), fbm(p, 21, 2, 5), fbm(p, 2.6, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    t = q("tube")
    turned = fbm(np.stack([p[:, 0] * 0.1, p[:, 1] * 0.1, p[:, 2] * 9], 1).astype(F), 14, 5, 3)
    A.lay(t * 1.0, np.array([0.420, 0.425, 0.430], F) * (1 + 0.06 * n1 + 0.05 * turned)[:, None], 0.40, 0.45)
    A.lay(t * np.clip(0.35 + 0.7 * n1 + 0.5 * n2, 0, 1) * 0.40, (0.225, 0.222, 0.212), 0.62, 0.30)                                         # dulled by forty hands
    sc = np.maximum(A.lines(31, 900, (3, 60), 1.0, 0.25), 0.8 * A.lines(32, 130, (20, 160), 2.0, 0.15))
    low = sm(560, 60, p[:, 2])
    A.lay(t * sc * (0.40 + 0.5 * low), (0.560, 0.562, 0.560), 0.34, 0.5)
    A.h -= t * sc * 0.20
    dent = t * sm(0.42, 0.55, fbm(p, 26, 7, 3)) * low
    A.lay(dent * 0.55, (0.120, 0.116, 0.108), 0.7, 0.2)
    A.h -= dent * 0.5
    A.lay(t * sm(430, 60, p[:, 2] + 110 * n1) * np.clip(0.55 + 0.9 * n2, 0, 1) * 0.65, CLAY * (1 + 0.2 * n3)[:, None], 0.92, 0.0)          # clay of the last weeks
    im = np.zeros((int(34 * 10), int(150 * 10)), F)                  # a sticker of the hospital that lent them
    words(im, 10, "GRAYBRIDGE ROYAL INFIRMARY", 75, 12, 7.2, FIRA % "Bold")
    words(im, 10, "LOAN 0417   PLEASE RETURN", 75, 24, 6.4, FIRA % "Medium")
    a = np.mod(np.arctan2(p[:, 1], p[:, 0]) - 0.6 + PI, TAU) - PI
    u, v = p[:, 2] - 470.0, a * 11.0
    st = t & (u > 0) & (u < 150) & (np.abs(v) < 16.5)
    A.lay(st * (1 - sm(0.20, 0.42, n2 + 0.4 * sm(12, 16, np.abs(v)))) * 1.0, np.array([0.470, 0.460, 0.415], F) * (1 + 0.06 * n2)[:, None], 0.62, 0.0)
    k = np.where(st)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 10, 150 - u[k], 17 - v[k])
    A.lay(w * 0.85 * (1 - sm(0.05, 0.40, n2)), (0.030, 0.045, 0.090), 0.6, 0.0)
    g = q("plastic", "cuffin", "grip")
    A.lay(g * 1.0, np.array([0.098, 0.102, 0.108], F) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.56)
    grain = fbm(p, 0.9, 9, 2)
    A.h += g * 0.10 * grain
    A.lay(g * A.lines(33, 420, (3, 36), 1.0, 0.5) * 0.45, (0.190, 0.192, 0.194), 0.62)
    hand = q("grip") * sm(20, 38, p[:, 0]) * sm(118, 96, p[:, 0])
    A.lay(hand * np.clip(0.55 + 0.6 * n1, 0, 1) * 0.7, (0.058, 0.057, 0.056), 0.34)                                                        # polished by the palm
    A.lay(q("grip") * sm(0.6, 0.2, A.ao) * 0.6, CLAY * 0.6, 0.9)
    A.lay(q("cuffin") * np.clip(0.4 + 0.8 * n1, 0, 1) * 0.5, (0.055, 0.054, 0.053), 0.42)
    r = q("rubber")
    A.lay(r * 1.0, np.array([0.070, 0.071, 0.072], F) * (1 + 0.10 * n2)[:, None], 0.86)
    ribs = r * (p[:, 2] < 14) * sm(0.35, 0.6, np.abs(np.sin(np.arctan2(p[:, 1], p[:, 0]) * 14)))
    A.h -= ribs * 0.9 * (np.hypot(p[:, 0], p[:, 1]) > 19)
    A.lay(r * sm(14, 0, p[:, 2] + 5 * n2 - 0.25 * p[:, 0]) * 0.75, np.array([0.120, 0.112, 0.098], F) * (1 + 0.2 * n3)[:, None], 0.95)       # ground down on one side
    A.lay(r * np.clip(0.35 + 0.9 * n2 + 0.4 * n1, 0, 1) * 0.65, CLAY * (1 + 0.2 * n3)[:, None], 0.93)
    A.lay(q("hole") * 1.0, (0.012, 0.012, 0.012), 0.9)
    A.lay(q("steel") * 1.0, np.array([0.300, 0.298, 0.290], F) * (1 + 0.1 * n2)[:, None], 0.38, 0.5)
    d = q("tape")
    weave = 0.5 * np.sin(l[:, 0] * TAU / 1.7) * np.sin(l[:, 1] * TAU / 1.7)
    A.lay(d * 1.0, np.array([0.225, 0.228, 0.230], F) * (1 + 0.07 * n1 + 0.06 * n2 + 0.05 * weave)[:, None], 0.44, 0.1)
    A.h += d * (0.10 * weave + 0.25 * n2)
    edge = d * sm(21.5, 24, np.abs(l[:, 1]) + 0.8 * n2)
    A.lay(edge * 0.75, (0.060, 0.056, 0.048), 0.85)                  # dirt sticks to its edge
    A.lay(d * sm(0.08, 0.5, n2 + 0.5 * n1) * 0.5, (0.115, 0.108, 0.094), 0.75)
    A.lay(d * A.lines(34, 160, (6, 40), 1.0, 0.5) * 0.4, (0.340, 0.342, 0.340), 0.4)
    A.lay(sm(0.5, 0.1, A.ao) * 0.5, (0.022, 0.020, 0.016), 0.9, 0.0)
    A.r = np.clip(A.r, 0.26, 1)


# ------------------------------------------------------------------ the rig
ROPE = 5.2                                                           # half the rope
SHEAVE = 19.0                                                        # from the axle to the middle of the rope in the groove


def drop(r0, r1, L, n=30):
    """The outline of a side plate: round about the axle at (0, 0), narrow round the eye at (-L, 0)."""
    s = math.asin((r0 - r1) / L)
    a = np.linspace(-PI / 2 - s, PI / 2 + s, n)
    b = np.linspace(PI / 2 + s, 1.5 * PI - s, n // 2)
    return np.concatenate([np.stack([r0 * np.cos(a), r0 * np.sin(a)], 1), np.stack([-L + r1 * np.cos(b), r1 * np.sin(b)], 1)])


def pulley(m, o, eye, way, tilt, part):
    """A small rescue pulley. eye: where the ring goes through it; way: +1 if it is pulled to +x; tilt: how it is turned about x, degrees. Its axle is 70 from the eye, along z."""
    L = 70.0
    M = rot((1, 0, 0), tilt) @ (np.eye(3) if way > 0 else rot((0, 0, 1), 180))
    at = np.asarray(eye, float) + M @ V3(L, 0, 0)
    k = dict(obj=o)
    ring = lambda x, r, n=26: np.stack([x + r * np.cos(np.linspace(0, TAU, n, endpoint=False)), r * np.sin(np.linspace(0, TAU, n, endpoint=False))], 1)[::-1]      # noqa: E731
    for sg in (-1, 1):
        h = 11.2 * sg
        bend = lambda P, t, h=h: (np.column_stack([P[:, 0], P[:, 1], h * (1 - 0.42 * sm(-30, -58, P[:, 0])) + t])) @ M.T + at                # noqa: E731
        m.slab(part, drop(27.0, 14.5, L), [ring(-L, 7.4), ring(0, 4.2)], 3.0, 1.0, bend, step=5.0, dens=1.2, dens_back=0.8, **k)
        m.lathe("steel", [(8.6, 0), (8.2, 2.6), (6.0, 3.6), (3.4, 3.8), (3.0, 2.6), (0.01, 2.6)], 6 if sg > 0 else 26, M @ (np.eye(3) if sg > 0 else rot((1, 0, 0), 180)), at + M @ V3(0, 0, 12.7 * sg), dens=1.3, smooth=30, **k)
    m.lathe("sheave", [(9, -7.4), (23.4, -7.4), (24.2, -6.6), (23.6, -5.4), (17.2, -3.6), (14.2, -1.2), (13.8, 0), (14.2, 1.2), (17.2, 3.6), (23.6, 5.4), (24.2, 6.6), (23.4, 7.4), (9, 7.4)], 60, M, at, dens=1.2, smooth=45, cuts=(3, 9), **k)
    q = np.linspace(-PI / 2, PI / 2, 34)                             # the rope round its wheel; from there the strands go on, drawn by the game
    c = np.concatenate([[[-46, -SHEAVE]], np.stack([SHEAVE * np.cos(q), SHEAVE * np.sin(q)], 1), [[-46, SHEAVE]]])
    c = c * [-1, 1]
    P = np.column_stack([c, 0 * c[:, 0]]) @ M.T + at
    m.tube("rope", P, ROPE, 14, obj=o, dens=0.5)
    return at


def ring_(m, o, R=32.0, r=5.0):
    a = np.linspace(0, TAU, 73)
    m.tube("ringsteel", np.stack([R * np.cos(a), 0 * a, R * np.sin(a)], 1), r, 20, caps=False, obj=o, dens=1.3)


def block(m, o=N_ + "FiveToOne"):
    """The standing half: a bracket of angle steel on two bolts in the wall behind it (the wall is 38 behind the origin, at Unreal's +y), a steel ring whose middle is the origin, two pulleys on it that look along +x."""
    k = dict(obj=o)
    ring_(m, o)
    # the bracket: one leg on the wall with two bolts, the other stands out from it, the ring goes through its hole
    hole = lambda x, y, r, n=30: np.stack([x + r * np.cos(np.linspace(0, TAU, n, endpoint=False)), y + r * np.sin(np.linspace(0, TAU, n, endpoint=False))], 1)[::-1]      # noqa: E731

    def round_(q, r=9.0):
        out = []
        for i in range(len(q)):
            a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]
            u, v = unit(a - b), unit(c - b)
            t = np.linspace(0, 1, 7)[:, None]
            out.append((1 - t) ** 2 * (b + u * r) + 2 * t * (1 - t) * b + t ** 2 * (b + v * r))
        return np.concatenate(out)
    # leg on the wall: in the plane of x and z, at y -35 (Unreal +35); z from 0 up to 62
    wall_ = round_(np.array([(-168, 2), (8, 2), (8, 52), (-2, 62), (-158, 62), (-168, 52)], float))
    m.slab("plate", wall_, [hole(-132, 34, 6.6), hole(-36, 34, 6.6)], 6.0, 1.2, lambda P, h: np.column_stack([P[:, 0], -35.0 + h, P[:, 1]]) * [1, 1, 1], step=9, dens=1.0, dens_back=0.3, **k)
    out_ = round_(np.array([(-70, -36), (8, -36), (8, 6), (-6, 17), (-50, 17), (-70, 0)], float))
    m.slab("plate", out_, [hole(-32, 0, 9.0)], 6.0, 1.2, lambda P, h: np.column_stack([P[:, 0], P[:, 1], h]), step=8, dens=1.1, dens_back=0.9, **k)
    m.tube("weld", np.stack([np.linspace(-68, 6, 40), np.full(40, -32.2), 3.4 + 0.5 * np.sin(np.arange(40) * 1.7)], 1), 2.6 + 0.35 * np.sin(np.arange(40) * 2.3), 8, dens=1.0, **k)
    m.tube("weld", np.stack([np.linspace(-68, 6, 40), np.full(40, -32.2), -3.0 + 0.5 * np.sin(np.arange(40) * 1.9)], 1), 2.2, 8, dens=1.0, **k)
    for x in (-132, -36):                                            # two anchors: washer, nut, the end of the thread
        M = rot((1, 0, 0), -90)
        at = V3(x, -32, 34)
        m.lathe("steel", [(12.5, 0), (12.5, 1.8), (11.8, 2.4), (6, 2.4)], 36, M, at, dens=1.2, **k)
        m.lathe("steel", [(9.6, 2.4), (9.8, 3.2), (9.8, 9.6), (8.8, 11.2), (5.4, 11.2)], 6, rot((0, 1, 0), 17 if x < -100 else -8) @ M, at, dens=1.3, smooth=20, **k)
        m.lathe("thread", [(5.0, 10), (5.0, 21), (4.2, 22.4), (0.01, 22.6)], 22, M, at, dens=1.4, **k)
    for sg, part in ((-1, "red"), (1, "blue")):
        pulley(m, o, (28.5, 0, sg * 17.0), 1, 3.0 * sg, part)


def runner(m, o=N_ + "Runner"):
    """The running half: the ring is the origin, two pulleys look back along -x, and along +x a clamp with a toothed cam sits on the rope that carries the load."""
    k = dict(obj=o)
    ring_(m, o)
    for sg, part in ((-1, "blue"), (1, "red")):
        pulley(m, o, (-28.5, 0, sg * 17.0), -1, -3.0 * sg, part)
    # an oval link joins the ring to the clamp
    a = np.linspace(0, TAU, 60)
    c = np.stack([32 + 19 + (15 + 0.0 * a) * np.cos(a) + 6 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.5, 9.5 * np.sin(a), 0 * a], 1)
    m.tube("ringsteel", c, 3.6, 14, caps=False, dens=1.3, **k)
    m.lathe("ringsteel", [(3.7, -9), (5.6, -8.6), (5.6, 8.6), (3.7, 9)], 6, rot((0, 1, 0), 90), V3(51, 9.5, 0), dens=1.2, smooth=20, **k)
    # the clamp: a channel of folded aluminium that the rope runs through, a cam with teeth, its catch
    x0, x1 = 58.0, 158.0
    prof = np.array([(-9.5, 15.0), (-9.5, 5.0), (-9.2, -4.5), (-6.2, -8.6), (0, -9.6), (6.2, -8.6), (9.2, -4.5), (9.5, 5.0), (9.5, 15.0)])      # z, y: open to +y (Unreal: to -y, to whoever stands there)
    q = spline(prof, 40)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    x = np.linspace(x0, x1, 40)
    nrm = np.gradient(q, axis=0)
    nrm = unit(np.stack([nrm[:, 1], -nrm[:, 0]], 1))
    cut = lambda X, S: np.where(S < 8, 8 - S, np.where(S > s[-1] - 8, S - s[-1] + 8, 0)) * (sm(x0 + 26, x0 + 4, X) + sm(x1 - 26, x1 - 4, X))                              # noqa: E731
    X, S_ = np.meshgrid(x, s, indexing="ij")
    drop_ = cut(X, S_)
    for sg in (1, -1):
        B = np.stack(np.broadcast_arrays(X, q[None, :, 1] + nrm[None, :, 1] * 1.5 * sg - drop_ * 0.9, q[None, :, 0] + nrm[None, :, 0] * 1.5 * sg), -1)
        m.grid("silver", B, np.stack([X, S_], -1), np.stack([X, S_, 0 * X], -1), flip=sg < 0, dens=1.2, smooth=50, **k)
    for j in (0, -1):                                                # its edges
        E = np.stack([np.stack([x, q[j, 1] + nrm[j, 1] * 1.5 * sg - drop_[:, j] * 0.9, np.full(40, q[j, 0] + nrm[j, 0] * 1.5 * sg)], 1) for sg in (1, -1)], 1)
        m.grid("silver", E, np.stack(np.broadcast_arrays(x[:, None], np.array([0, 3.0])[None]), -1), None, flip=j == 0, dens=1.0, **k)
    for i, sgx in ((0, -1), (-1, 1)):
        E = np.stack([np.stack([np.full(40, x[i]), q[:, 1] + nrm[:, 1] * 1.5 * sg - drop_[i] * 0.9, q[:, 0] + nrm[:, 0] * 1.5 * sg], 1) for sg in (1, -1)], 1)
        m.grid("silver", E, np.stack(np.broadcast_arrays(s[:, None], np.array([0, 3.0])[None]), -1), None, flip=sgx < 0, dens=1.0, **k)
    m.box("silver", (x0 + 1, 3, 0), (15, 5, 20), 2.0, seg=2, dens=1.1, **k)                                                                   # the eye for the link

    def cam(P):
        u, v = P[:, 0] - 100, P[:, 1] - 12
        w_ = np.hypot(u, v * 1.15) - 13.5 - 3.5 * np.clip(-u / 14, 0, 1)
        w_ = np.minimum(w_, np.maximum(np.maximum(np.abs(v - 3 - 0.28 * u) - 3.6, u - 34), -u))
        teeth = 1.1 * np.abs(np.mod(np.arctan2(v, u) * 14 / PI, 1) - 0.5) * (v < -2)
        return np.maximum(w_ + teeth, np.abs(P[:, 2]) - 7.4)
    m.soft("cam", cam, V3(80, -12, -9), V3(140, 36, 9), 1.5, 2600, obj=o, dens=1.2)
    m.lathe("steel", [(5.4, -13.4), (5.0, -12.2), (3.0, -11.6), (3.0, 11.6), (5.0, 12.2), (5.4, 13.4), (0.01, 13.6)], 20, np.eye(3), V3(100, 12, 0), dens=1.2, smooth=30, **k)
    q = np.array([(118, 17, 8.5), (128, 23, 8.5), (140, 24, 6), (146, 24, 0), (140, 24, -6), (128, 23, -8.5), (118, 17, -8.5)], float)
    m.tube("steel", spline(q, 40), 1.5, 8, dens=1.2, **k)
    m.tube("sling", spline(np.array([(146, 24, 0), (158, 30, 1), (166, 27, 2), (163, 20, 1), (150, 22, 0)], float), 30), 1.3, 8, dens=0.8, **k)


def paint_rig(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 70, 1, 4), fbm(p, 12, 2, 5), fbm(p, 1.9, 3, 4)
    edge = 1 - A.rays(24, 7.0, True, 0.4)                            # how near an edge is, from inside
    edge = sm(0.25, 0.85, 1 - np.clip(edge, 0, 1)) if edge.mean() > 0.5 else sm(0.35, 0.9, edge)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    sc = np.maximum(A.lines(41, 1300, (2, 26), 1.0, 0.5), 0.9 * A.lines(42, 160, (6, 50), 2.0, 0.3))
    for part, c in (("red", (0.230, 0.022, 0.018)), ("blue", (0.022, 0.060, 0.175))):
        r = q(part)
        A.lay(r * 1.0, np.array(c, F) * (1 + 0.10 * n1 + 0.08 * n2)[:, None], 0.42, 0.40)                                                    # anodised
        wear = np.clip(0.9 * edge + 0.55 * sc + 0.7 * sm(0.30, 0.55, n2 + 0.3 * n3), 0, 1)
        A.lay(r * wear * 0.8, np.array([0.400, 0.402, 0.405], F), 0.38, 0.5)
        A.h -= r * sc * 0.12
    s = q("silver")
    A.lay(s * 1.0, np.array([0.360, 0.355, 0.335], F) * (1 + 0.08 * n1 + 0.05 * n2)[:, None], 0.44, 0.45)
    A.lay(s * sc * 0.5, (0.520, 0.520, 0.515), 0.35, 0.5)
    A.lay(s * sm(0.05, 0.45, n2 + 0.4 * n1) * 0.45, (0.170, 0.165, 0.150), 0.65, 0.2)
    w = q("sheave")
    A.lay(w * 1.0, np.array([0.300, 0.298, 0.290], F) * (1 + 0.08 * n2)[:, None], 0.40, 0.5)
    A.lay(w * sm(21, 16, np.abs(l[:, 1])) * 0.6, (0.520, 0.520, 0.510), 0.28, 0.5)                                                        # the rope has polished its groove
    e = q("steel", "ringsteel", "thread", "cam")
    A.lay(e * 1.0, np.array([0.260, 0.255, 0.245], F) * (1 + 0.10 * n2 + 0.06 * n3)[:, None], 0.42, 0.45)
    A.lay(e * sm(0.10, 0.5, n2 + 0.3 * n1) * 0.55, np.array([0.105, 0.070, 0.045], F) * (1 + 0.3 * n3)[:, None], 0.75, 0.1)
    A.lay(e * sc * 0.4, (0.470, 0.468, 0.460), 0.34, 0.5)
    A.h += q("thread") * 0.45 * np.sin(p[:, 1] * TAU / 1.5)
    b = q("plate", "weld")
    A.lay(b * 1.0, np.array([0.205, 0.207, 0.208], F) * (1 + 0.10 * n1 + 0.12 * n2)[:, None], 0.52, 0.35)                                # dull zinc
    A.lay(b * sm(0.15, 0.5, n2 + 0.4 * edge) * 0.65, np.array([0.098, 0.050, 0.028], F) * (1 + 0.3 * n3)[:, None], 0.86, 0.0)
    A.lay(q("weld") * 0.6, (0.075, 0.070, 0.066), 0.7, 0.2)
    A.lay(q("sling") * 1.0, (0.120, 0.022, 0.018), 0.9)
    A.lay(q("rope") * 1.0, (0.200, 0.190, 0.165), 0.9)
    im = np.zeros((int(20 * 14), int(40 * 14)), F)                   # what is stamped into the side plates
    words(im, 14, "36 kN", 20, 9, 5.0, FIRA % "Bold")
    words(im, 14, "ROPE MAX 11", 20, 15.5, 3.6, FIRA % "Bold")
    k = np.where(q("red", "blue") & (np.hypot(l[:, 0] + 34, l[:, 1]) < 24))[0]
    t = np.zeros(A.k, F)
    t[k] = read(im, 14, 20 + (l[k, 0] + 34) * np.sign(l[k, 2] + 1e-6), 10 - l[k, 1])
    A.lay(t * 0.75, (0.520, 0.520, 0.515), 0.5, 0.4)
    A.h -= t * 0.25
    A.lay(np.clip(0.25 + 0.8 * n1 + 0.5 * n2, 0, 1) * sm(0.85, 0.35, A.ao) * 0.6 * ~q("rope"), CLAY * 0.75, 0.93, 0.0)                    # clay in every corner
    A.lay(sm(0.45, 0.1, A.ao) * 0.6, (0.018, 0.016, 0.013), 0.92, 0.0)
    A.r = np.clip(A.r, 0.24, 1)


# ------------------------------------------------------------------ the bag over the sill
def sill_line(s):
    """The way of the pad over the edge: s along it, from -330 to 290. Flat as far as x 60, then round and down. Returns x, z and the direction up out of it."""
    s = np.asarray(s, float)
    R = 85.0
    a = np.clip((s - 60) / R, 0, math.radians(68))
    end = 60 + R * math.radians(68)
    x = np.minimum(s, 60) + R * np.sin(a) + np.clip(s - end, 0, None) * math.cos(math.radians(68))
    z = -R * (1 - np.cos(a)) - np.clip(s - end, 0, None) * math.sin(math.radians(68))
    return x, z, np.sin(a), np.cos(a)


def edge_bag(m, o=N_ + "EdgeBag"):
    """A rope bag emptied and folded flat, 0.60 across the sill and 0.35 wide. It lies on the stone as far as x +6 cm, then it hangs over the edge, 17 cm down. The origin is its middle, underneath."""
    k = dict(obj=o)
    ns, nw = 200, 110
    s, w = np.meshgrid(np.linspace(-1, 1, ns), np.linspace(-1, 1, nw), indexing="ij")

    def layer(part, half_s, half_w, mid, z0, thick, seed, sag, dens, lid=True, back=True):
        """One fold of it: a cushion with soft edges."""
        S, W = mid + s * half_s, w * half_w
        S3 = np.stack([S, W, 0 * S + seed * 97.0], -1).reshape(-1, 3).astype(F)
        n1, n2, n3 = (fbm(S3 * np.array(a, F), c, seed + i, 3).reshape(S.shape) for i, (c, a) in enumerate(((150, (1, 1, 1)), (46, (1, 0.6, 1)), (17, (1, 1, 1)))))
        W = W + (7 * n1 + 3 * n2) * np.abs(w) ** 3
        S = S + (8 * n1 + 4 * n2) * np.abs(s) ** 5
        rim = np.clip((1 - np.abs(s) ** 14) * (1 - np.abs(w) ** 9), 0, 1) ** 0.42
        rope = np.zeros_like(S)
        for g, d in ((-26.0, 13.0), (31.0, 9.0)):                    # two grooves where the rope has lain, the first deeper
            c = g + 5 * np.sin(S / 120 + g)
            rope += d * np.exp(-((W - c) / 6.6) ** 2) - 0.34 * d * np.exp(-((np.abs(W - c) - 13) / 6.0) ** 2)
        crease = 5.0 * np.abs(np.sin((W * 0.8 + 0.25 * S) / 21 + 3 * n1)) ** 3 * sm(0.0, 0.5, n1 + 0.2)
        h = z0 + thick * rim * (1 + 0.16 * n1) + 5.0 * n2 * rim + 1.6 * n3 * rim - (rope * sag + crease * 0.8) * rim
        x, z, ux, uz = sill_line(S)
        P = np.stack([x + ux * h, W, z + uz * h], -1)
        L = np.stack([S, W, 0 * S], -1)
        if lid:
            m.grid(part, P, np.stack([S, W], -1), L, flip=False, dens=dens, smooth=70, **k)
        if back:
            h0 = z0 + 0.9 * thick * (1 - rim) * 0.5
            Q = np.stack([x + ux * h0, W, z + uz * h0], -1)
            Q[0], Q[-1], Q[:, 0], Q[:, -1] = P[0], P[-1], P[:, 0], P[:, -1]
            m.grid(part, Q, np.stack([S, W], -1), L + [0, 0, 1], flip=True, dens=dens * 0.35, smooth=70, **k)
        return P
    layer("cloth", 300, 172, -18, 0.0, 17.0, 3, 0.45, 0.7)
    layer("cloth2", 292, 166, -14, 13.0, 21.0, 4, 1.0, 1.25)
    # the black bottom of the bag, folded under at one end, its strap and a buckle
    def on(S, W, h):
        x, z, ux, uz = sill_line(S)
        return np.stack([x + ux * h, W, z + uz * h], -1)
    from td_below22_kit import strap
    q = np.linspace(0, 1, 70)
    for w0, a, b in ((-118.0, -285, 175), (112.0, -292, -40)):
        S = a + (b - a) * q
        W = w0 + 9 * np.sin(S / 60 + w0)
        h = 35.5 + 2.4 * np.sin(S / 34 + w0) * 1.0 - 9 * sm(0.96, 1.0, q) - 14 * sm(0.03, 0.0, q)
        strap(m, o, "web", on(S, W, h), (0.0, 1.0, 0.0), 25.0, 2.0, 1.0)
    c = on(np.array([-40.0]), np.array([112.0 + 9 * math.sin(-40 / 60 + 112)]), np.array([39.0]))[0]
    m.box("buckle", (0, 0, 0), (34, 40, 9), 3.0, at=c, seg=2, dens=1.2, **k)
    m.box("buckle", (0, 0, 0), (12, 30, 13), 3.0, at=c + [16, 0, 0], seg=2, dens=1.2, **k)
    for S0 in (-262.0, -190.0):                                      # eyelets at its mouth
        for W0 in (-60.0, 5.0, 66.0):
            m.lathe("eyelet", [(4.6, 0.2), (4.8, 1.6), (6.4, 2.3), (8.6, 1.4), (9.0, 0.0)], 22, np.eye(3), on(np.array([S0]), np.array([W0]), np.array([33.2]))[0], dens=1.2, **k) if S0 < -200 else None


def paint_bag(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 170, 1, 4), fbm(p, 30, 2, 5), fbm(p, 3.0, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    c = q("cloth", "cloth2")
    S, W = l[:, 0], l[:, 1]
    weave = np.sin(S * TAU / 1.6) * np.sin(W * TAU / 1.6)
    A.lay(c * 1.0, np.array([0.235, 0.024, 0.018], F) * (1 + 0.10 * n1 + 0.07 * n2 + 0.05 * weave)[:, None], 0.66)                         # red tarpaulin
    A.h += c * (0.12 * weave + 0.5 * n2)
    A.lay(c * sm(0.15, 0.55, n1 + 0.4 * n2) * 0.45, (0.150, 0.028, 0.022), 0.75)
    crease = c * sm(0.05, 0.0, np.abs(fbm(np.stack([S, W, 0 * S], 1).astype(F), 60, 8, 5, 0.55)))
    A.lay(crease * 0.45, (0.330, 0.120, 0.095), 0.8)                 # where it has been folded for years it is pale
    for g in (-26.0, 31.0):                                          # the rope has rubbed two paths, dark in the middle, polished
        d = np.abs(W - (g + 5 * np.sin(S / 120 + g)))
        A.lay(q("cloth2") * sm(12, 4, d + 1.5 * n2) * 0.72, np.array([0.062, 0.026, 0.021], F) * (1 + 0.2 * n3)[:, None], 0.40)
        A.lay(q("cloth2") * np.exp(-((d - 12) / 3.0) ** 2) * 0.30, (0.290, 0.085, 0.066), 0.75)
        A.h += q("cloth2") * sm(8, 3, d) * 0.35 * np.sin((S + 0.9 * (W - g)) * TAU / 7.5)
    black = c & (S > 205)                                            # the bottom of the bag is black
    A.lay(black * sm(205, 208, S + 1.5 * n2), np.array([0.024, 0.024, 0.025], F) * (1 + 0.15 * n2 + 0.05 * weave)[:, None], 0.7)
    A.lay(c * np.exp(-((S - 206) / 1.2) ** 2) * 0.6, (0.260, 0.250, 0.230), 0.8)
    for w0 in (-60.0, 5.0, 66.0):
        A.lay(q("cloth2") * sm(16, 13, np.hypot(S + 262, W - w0)) * 0.8, (0.026, 0.026, 0.027), 0.7)
    im = np.zeros((int(60 * 6), int(170 * 6)), F)                    # stencilled by hand
    words(im, 6, "140 M", 85, 44, 46.0, FIRA % "Bold", gap=2.0)
    k = np.where(q("cloth2") & (S > -170) & (S < 0) & (W > 48) & (W < 108))[0]
    t = np.zeros(A.k, F)
    t[k] = read(im, 6, S[k] + 170, 108 - W[k])
    A.lay(t * sm(0.35, 0.05, n2) * 0.7, (0.300, 0.285, 0.240), 0.75)
    w = q("web")
    A.lay(w * 1.0, np.array([0.030, 0.030, 0.031], F) * (1 + 0.18 * np.sin(l[:, 0] * TAU / 2.0))[:, None], 0.85)
    A.h += w * 0.3 * np.sin(l[:, 0] * TAU / 2.0)
    A.lay(q("buckle") * 1.0, (0.026, 0.026, 0.027), 0.45)
    A.lay(q("buckle") * A.lines(5, 260, (3, 20), 1.0, 0.4) * 0.5, (0.120, 0.120, 0.120), 0.6)
    A.lay(q("eyelet") * 1.0, np.array([0.260, 0.215, 0.120], F) * (1 + 0.15 * n2)[:, None], 0.45, 0.45)
    dirt = np.clip(0.30 + 0.75 * n1 + 0.55 * n2, 0, 1)
    A.lay(q("cloth", "cloth2", "web") * dirt * 0.52, CLAY * (1 + 0.25 * n3)[:, None], 0.93)
    A.lay(c * sm(0.7, 0.3, A.ao) * 0.6, CLAY * 0.45, 0.95)
    A.r = np.clip(A.r, 0.3, 1)


GROUPS = {"Crutch": (crutches, paint_crutch, 2048, 2048, 40.0, 620), "Rig": (lambda m: (block(m), runner(m)), paint_rig, 2048, 2048, 26.0, 500), "Bag": (edge_bag, paint_bag, 2048, 2048, 50.0, 900)}
K.SLOTS.clear()
K.SLOTS.update({"rope": "Rope"})
K.TILES.clear()

if __name__ == "__main__":
    for g in sys.argv[1:] or GROUPS:
        make, paint, W, H, far, cut = GROUPS[g]
        M = G.Mesh(cut=cut)
        make(M)
        A = G.Atlas(M, W, H, gutter=4, rays=32, far=far, name=g)
        paint(A)
        A.r = np.clip(A.r, 0.05, 1.0)
        K.save(A, g)
        for o in dict.fromkeys(i["obj"] for i in M.isl):
            K.export(A, o, g)
        del A, M
