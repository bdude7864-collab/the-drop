"""THE DROP - mission 4.3 "DW-3": the water level logger that Dr Ward built into a lunch box eighteen months ago, open in his hands and shut beside the pipe.
python3 td_lake43_box.py        writes export/lake43/SM_Lake43_Box_Open, _Box_Shut, _Cord, _Wheel, _Button, _Card (fbx) and T_Lake43_Box_BC (alpha: how dense the clear plastic is), _N, _ORM, 4096.

Millimetres here. Everything is modelled in the frame of the open box: the origin is the middle of the display's glass, +z out of the glass, +x its upper edge, y to the reader's left (Unreal's y is his right).
Glass: 96 x 60 mm, slot Glass, UV 0 to 1. The clear plastic is the slot Plastic, all the rest the slot Box.
Box_Shut and Cord: the origin is the pipe's axis at the water, the box lies at x -360. Wheel: the origin is on its axis (z), Button: its middle at rest, pressed along -z, Card: its middle, half out, it comes out
along -x. PLACES says where these three sit in the open box.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["TD_BELOW22_OUT"] = os.path.normpath(os.path.join(HERE, "..", "..", "export", "lake43"))
sys.path.insert(0, os.path.join(HERE, "..", "sump42"))
import bpy  # noqa: E402,F401
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import td_sump42_dive as D  # noqa: E402
from td_sump42_dive import AXIS, F, G, K, PI, SILT, TAU, V3, fbm, rot, sm, spline, strap, unit  # noqa: E402

for d in ("under23", "under24", "under25", "under26", "river27", "pool28"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
from td_pool28_notes import pencil  # noqa: E402

K.PREFIX = "Lake43"
rng = np.random.default_rng
XC, HX, HY, R0 = -20.0, 80.0, 115.0, 24.0                         # the box: where its middle lies, half its rim, the radius of its corners
ZR, ZB = 5.0, -55.0                                               # its rim, its bottom
FOAM, FLOOR = -8.0, -34.0
SHUT = V3(-360.0 - XC, 0, 46.0)                                   # from the frame of the open box to that of the pipe: the bottom lies 9 mm under the water
WHEEL, BUTTON, CARD = V3(12, -75.5, -2.0), V3(-27, -65, 0.0), V3(-46, 14, -5.0)
PLACES = {"Wheel": WHEEL, "Button": BUTTON, "Card": CARD}
HINGE = V3(XC + HX + 0.2, 0, ZR + 3.4)
FOLD = 163.0                                                      # degrees that the lid has been folded back
LIME = np.array([0.370, 0.352, 0.305], F)                       # wet, dirty; anything paler burns out in a head lamp at half a metre


# ------------------------------------------------------------------ rings and what is lofted between them
def ring(d):
    """The rim's line, d millimetres further in; every ring has the same number of points, against the clock from the middle of the far side."""
    hx, hy = HX - d, HY - d
    r = max(min(max(R0 - d, 3.0), hx - 0.2, hy - 0.2), 0.05)
    out = []

    def line(a, b, n):
        t = np.arange(n)[:, None] / n
        out.append(np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t)

    def arc(cx, cy, a0, n=8):
        a = np.radians(a0 + 90 * np.arange(n) / n)
        out.append(np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)]))
    line((hx, 0), (hx, hy - r), 9)
    arc(hx - r, hy - r, 0)
    line((hx - r, hy), (-hx + r, hy), 11)
    arc(-hx + r, hy - r, 90)
    line((-hx, hy - r), (-hx, -hy + r), 18)
    arc(-hx + r, -hy + r, 180)
    line((-hx + r, -hy), (hx - r, -hy), 11)
    arc(hx - r, -hy + r, 270)
    line((hx, -hy + r), (hx, 0), 9)
    P = np.concatenate(out)
    return np.concatenate([P, P[:1]]) + [XC, 0]


def loft(m, part, prof, disc=False, warp=0.0, pick=None, **k):
    """prof: (how far in from the rim's line, height). It runs up on the outside, inwards on the top, down on the inside."""
    prof = np.asarray(prof, float)
    P = np.stack([np.column_stack([ring(d), np.full(len(ring(d)), z)]) for d, z in prof], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, len(prof) // 2], axis=0), axis=1))])
    v = np.concatenate([[0], np.cumsum(np.hypot(np.diff(prof[:, 0]), np.diff(prof[:, 1])))])
    if warp:                                                                           # a box that has lain in the sun once
        P[..., 2] += warp * (np.sin(P[..., 1] / 61 + 0.7) * np.cos(P[..., 0] / 52) + 0.4 * np.sin(P[..., 0] / 23 + P[..., 1] / 31))
    if pick is not None:
        P, s = P[pick], s[pick]
    U = P[..., :2].copy() if disc else np.stack(np.broadcast_arrays(s[:, None], v[None]), -1)
    L = np.stack(np.broadcast_arrays(s[:, None], v[None], prof[None, :, 1]), -1)
    m.grid(part, P, U, np.concatenate([P[..., :2], L[..., 2:]], -1) if disc else L, **k)


def offset(prof, t):
    """The line of a profile, t millimetres further out of the material."""
    p = np.asarray(prof, float)
    q = unit(np.gradient(p, axis=0))
    return p + np.column_stack([-q[:, 1], q[:, 0]]) * t


# ------------------------------------------------------------------ the box itself
BODY_WALL = [(22, ZB), (17.5, ZB + 0.7), (14.6, ZB + 3.0), (13.2, ZB + 8), (11.0, ZB + 24), (7.4, ZR - 9.6)]
BODY_RIM = [(7.4, ZR - 9.6), (1.2, ZR - 9.2), (0.2, ZR - 8.6), (0.0, ZR - 7.7), (0.1, ZR - 6.6), (0.6, ZR - 6.0), (5.3, ZR - 5.6), (5.8, ZR - 5.0), (5.8, ZR - 1.1), (6.2, ZR - 0.3), (7.1, ZR), (7.9, ZR - 0.3), (8.3, ZR - 1.1)]
LID_IN = [(19, ZR + 0.6), (15.4, ZR + 0.45), (14.1, ZR - 0.4), (13.3, ZR - 5.5), (12.4, ZR - 6.2), (11.5, ZR - 5.5), (11.0, ZR + 1.7), (10.2, ZR + 2.5), (4.7, ZR + 2.5), (3.9, ZR + 1.8), (2.6, ZR - 3.4), (1.8, ZR - 4.0)]
LID_OUT = [(1.8, ZR - 4.0), (1.0, ZR - 3.6), (0.6, ZR - 2.8), (0.3, ZR + 2.6), (1.1, ZR + 4.2), (2.6, ZR + 4.9), (11.0, ZR + 4.9), (12.5, ZR + 4.4), (13.8, ZR + 2.9), (15.2, ZR + 2.4), (19, ZR + 2.3)]


def body(m):
    k = dict(obj="body", smooth=48)
    loft(m, "pp", [(79.97, ZB + 1.4), (62, ZB + 1.3), (44, ZB + 0.7), (30, ZB), (22, ZB)], disc=True, dens=0.30, **k)
    loft(m, "pp", BODY_WALL, dens=0.45, **k)
    loft(m, "pp", BODY_RIM, dens=1.0, **k)
    loft(m, "pp", [(8.3, ZR - 1.1), (8.6, ZR - 6), (9.0, ZR - 15)], dens=0.8, **k)
    for y in (-70, 70):                                                                # where the cord goes through
        c = V3(XC + HX - 3.1, y, ZR - 5.75)
        m.lathe("dark", [(3.4, 0.25), (0.01, 0.25)], 14, np.eye(3), c, dens=0.8, obj="body")


def lid(m):
    k = dict(obj="lid", smooth=48)
    flat = [(79.97, ZR + 0.9), (60, ZR + 0.85), (42, ZR + 0.75), (28, ZR + 0.65), (19, ZR + 0.6)]
    loft(m, "pp", flat, disc=True, warp=0.55, dens=0.75, **k)
    loft(m, "pp", LID_IN, warp=0.55, dens=1.0, **k)
    loft(m, "pp", LID_OUT, warp=0.55, dens=0.8, **k)
    loft(m, "pp", [(d, z + 1.7) for d, z in flat[::-1]], disc=True, warp=0.55, dens=0.6, **k)
    P = np.column_stack([ring(7.5), np.full(len(ring(7.5)), ZR + 0.9)])
    m.tube("silicone", P, 2.1, 8, caps=False, dens=0.8, smooth=60, obj="lid")
    # one corner has been cracked, three turns of self-amalgamating tape hold it
    prof = offset(LID_IN[2:] + LID_OUT[1:9], 0.85)
    n = len(ring(0)) - 1
    a = 9 + 8 + 11 + 8 + 18 - 4                                                        # from the end of the near side round to the right one
    loft(m, "tape", prof, pick=np.arange(a, a + 16) % n, warp=0.55, dens=1.2, obj="lid", smooth=60)
    # what she wrote
    u, v = np.meshgrid(np.linspace(-61, 61, 25), np.linspace(-9.5, 9.5, 5), indexing="ij")
    t = math.radians(2.2)
    x, y = XC - 12 + v * math.cos(t) - u * math.sin(t), -(u * math.cos(t) + v * math.sin(t))
    z = ZR + 2.95 + 0.55 * (np.sin(y / 61 + 0.7) * np.cos(x / 52) + 0.4 * np.sin(x / 23 + y / 31)) + 1.6 * sm(50, 61, u) * sm(0, 9.5, v)
    P = np.stack([x, y, z], -1)
    m.grid("label", P, np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), dens=1.6, obj="lid")
    m.grid("label_", P - [0, 0, 0.12], np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), flip=True, dens=0.4, obj="lid")


def clip(m, side, w, obj):
    """One of the four flaps, snapped shut. It hangs on the lid by a film of its own plastic."""
    n = {"far": V3(1, 0, 0), "near": V3(-1, 0, 0), "left": V3(0, 1, 0), "right": V3(0, -1, 0)}[side]
    t = np.cross(V3(0, 0, 1), n)
    c = V3(XC, 0, 0) + n * (HX if abs(n[0]) else HY)
    C = np.array([(-1.5, ZR + 4.4), (0.2, ZR + 4.5), (1.8, ZR + 3.7), (2.8, ZR + 1.6), (3.1, ZR - 2), (3.0, ZR - 9), (3.2, ZR - 14), (4.2, ZR - 18.5), (6.4, ZR - 22.5)])
    C = spline(C, 40)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    q = unit(np.gradient(C, axis=0))

    def bend(p, h):
        i = [np.interp(p[:, 1], s, a) for a in (C[:, 0], C[:, 1], -q[:, 1], q[:, 0])]
        h = h * np.where(p[:, 1] < 3.0, 0.45, 1.0)                                       # the film that it turns on
        return c - t * p[:, :1] + n * (i[0] + i[2] * h)[:, None] + V3(0, 0, 1) * (i[1] + i[3] * h)[:, None]
    e = s[-1]
    P = np.array([(w / 2 - 2, 0), (w / 2, 3), (w / 2, e - 7), (w / 2 - 6, e), (-w / 2 + 6, e), (-w / 2, e - 7), (-w / 2, 3), (-w / 2 + 2, 0)], float)
    P = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 5)))[:-1, None] for a, b in zip(P, np.roll(P, -1, 0))])
    win = [np.array([(x - 6, 15.4), (x - 6, 18.6), (x + 6, 18.6), (x + 6, 15.4)], float) for x in (-w / 4, w / 4)]
    m.slab("blue", P, win, 1.8, 0.5, bend, step=5.5, dens=1.0, dens_back=0.8, obj=obj, smooth=40)
    y = np.linspace(-w / 2 + 6, w / 2 - 6, 8)
    m.tube("blue", c + t * y[:, None] + n * 1.2 + V3(0, 0, ZR - 10.6), 1.3, 6, dens=0.7, obj=obj, smooth=50)
    for v in (e - 6.5, e - 3.6):
        P = bend(np.column_stack([np.linspace(-w / 2 + 9, w / 2 - 9, 6), np.full(6, v)]), np.full(6, 0.9))
        m.tube("blue", P, 0.55, 5, dens=0.6, obj=obj)
    m.seat = c + n * 0.2 + V3(0, 0, ZR + 4.4)
    return t


# ------------------------------------------------------------------ what lies in it
def smooth_corners(P, r):
    """A closed line against the clock, its corners rounded by r (one number a corner; 0 leaves it)."""
    out = []
    n = len(P)
    for i in range(n):
        p, a, b, q = P[i], P[i - 1], P[(i + 1) % n], r[i]
        if q <= 0:
            out.append(p[None])
            continue
        u, v = unit(a - p), unit(b - p)
        t = np.linspace(0, 1, 6)[:, None]
        s = q * 1.0
        out.append((1 - t) ** 2 * (p + u * s) + 2 * t * (1 - t) * p + t ** 2 * (p + v * s))
    return np.concatenate(out)


def fine(P, step, wob=0.0, seed=0):
    """Points every `step`; wob: how unsteady the knife was."""
    P = np.asarray(P, float)
    q = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step) + 1))[:-1, None] for a, b in zip(P, np.roll(P, -1, 0))])
    if wob:
        p3 = np.column_stack([q, np.full(len(q), 7.0 * seed)])
        q = q + wob * np.column_stack([fbm(p3, 17, 3 + seed, 3), fbm(p3, 17, 4 + seed, 3)])
    return q


def outline(shrink=0.0):
    """The instrument's case from above, with the bite for the wheel."""
    x0, x1, y0, y1 = -46.0 + shrink, 42.0 - shrink, -80.0 + shrink, 58.0 - shrink
    r = 14.4 + shrink
    dy = y0 - WHEEL[1]
    dx = math.sqrt(r * r - dy * dy)
    a0 = math.atan2(dy, -dx)
    a = np.linspace(a0 + TAU if a0 < 0 else a0, math.atan2(dy, dx), 19)
    bite = np.column_stack([WHEEL[0] + r * np.cos(a), WHEEL[1] + r * np.sin(a)])
    P = np.concatenate([[(x1, y0), (x1, y1), (x0, y1), (x0, y0)], bite])
    return smooth_corners(P, [5, 5, 5, 5] + [0] * len(bite))


def cw(P):
    P = np.asarray(P, float)
    return P if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0 else P[::-1]


def circle(c, r, n=24):
    a = -np.linspace(0, TAU, n + 1)[:-1]
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def foam(m):
    k = dict(obj="inside")
    flat = lambda P: ring(P)[:-1]                                                      # noqa: E731
    p1 = [(43.4, -82.0), (43.4, 59.6), (-47.8, 59.6), (-47.8, 29.0), (-65.0, 28.0), (-66.5, 1.0), (-47.6, 0.0), (-47.6, -81.4), (-6.0, -81.6), (-5.0, -91.5), (22.5, -92.0), (23.5, -106.0), (36.5, -106.0), (37.0, -82.2)]
    p2 = [(48.2, 66.5), (47.6, 101.4), (-55.0, 100.6), (-55.6, 66.0)]

    def bend(p, h):
        q = np.column_stack([p, 0 * p[:, 0]])
        up = h > 0
        z = np.where(up, FOAM + 1.1 * fbm(q, 55, 21, 3) + 0.35 * fbm(q, 9, 22, 3), h - 22.0 + FOAM)
        f = np.where(up, 1.0, 0.925)[:, None]                                          # the box is narrower at its bottom
        return np.column_stack([(p - [XC, 0]) * f + [XC, 0], z])
    m.slab("foam", flat(9.6), [cw(fine(p1, 5, 0.9, 1)), cw(fine(p2, 5, 0.9, 2))], 44.0, 0.7, bend, step=6.0, dens=1.0, dens_back=0.05, smooth=40, **k)
    lo = np.array([(x, y, FLOOR + 0.3) for x, y in flat(9.8)])
    m.add("floor", np.vstack([lo, [[XC, 0, FLOOR + 0.3]]]), np.array([(i, (i + 1) % len(lo), len(lo)) for i in range(len(lo))]), np.vstack([lo[:, :2], [[XC, 0]]]), None, dens=0.25, obj="inside")


def instrument(m):
    k = dict(obj="inside")
    win = lambda e=0.0: np.array([(30 + e, 48 + e), (30 + e, -48 - e), (-30 - e, -48 - e), (-30 - e, 48 + e)], float)                       # noqa: E731
    out = fine(outline(), 9)
    m.slab("case", out, [cw(fine(win(), 9)), cw(circle(BUTTON, 7.7))], 3.0, 0.7, lambda p, h: np.column_stack([p, h - 0.1]), step=8, dens=1.7, dens_back=0.05, smooth=40, **k)
    m.slab("case", fine(outline(0.35), 9), [], 21.0, 1.0, lambda p, h: np.column_stack([p, h - 12.6]), step=14, dens=0.7, dens_back=0.05, smooth=40, **k)
    g = np.array([[(30.0, 48.0, 0), (30, -48, 0)], [(-30, 48, 0), (-30, -48, 0)]], float)
    m.grid("glass", g, np.stack([g[..., 1] * 0.2, g[..., 0] * 0.2], -1), g, dens=0.2, keep=True, **k)
    m.lathe("dark", [(8.4, 0.0), (0.01, 0.0)], 20, np.eye(3), BUTTON + V3(0, 0, -2.6), dens=0.5, **k)
    m.lathe("steel", [(7.75, 0.6), (7.75, 2.2), (8.3, 2.7), (9.6, 2.7), (10.3, 2.2), (10.4, 1.4)][::-1], 30, np.eye(3), BUTTON, dens=2.0, smooth=40, **k)
    for x, y in ((37.0, 53.0), (-41.0, 53.0), (-41.0, -75.0), (37.0, -75.0)):
        m.lathe("screw", [(3.1, 1.35), (3.0, 1.9), (2.4, 2.35), (0.01, 2.5)], 16, rot((0, 0, 1), 13 * x + 7 * y), V3(x, y, 0), dens=2.4, smooth=60, **k)
    u, v = np.meshgrid(np.linspace(-33, 33, 9), np.linspace(-4.5, 4.5, 3), indexing="ij")
    P = np.stack([36.2 + v - 0.012 * u, 6 - u - 0.012 * v, 1.62 + 0.5 * sm(30, 33, u) + 0 * u], -1)
    m.grid("dymo", P, np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), dens=2.4, **k)
    K.bx(m, "inside", "dark", (-46.1, 0.6, -7.2), (-45.0, 27.4, -2.9), 0.1, dens=0.5)
    # the wheel's own hollow is dark, its pin shows
    m.lathe("dark", [(14.8, 0), (0.01, 0)], 24, np.eye(3), V3(WHEEL[0], WHEEL[1] + 2, -11.5), dens=0.4, **k)
    # the lead: out of the case, through a gland in the wall, and down to what feels the water
    q = np.array([(30, -80, -10), (30, -84, -9.6), (31.5, -90, -7.4), (31, -97, -8.2), (30, -103, -10), (30, -112, -10), (30, -124, -10.5), (29, -139, -18), (27, -147, -42), (25, -148, -80), (25, -147, -122)], float)
    m.tube("lead", spline(q, 70), 2.7, 9, dens=0.9, smooth=60, **k)
    M = AXIS["-y"]
    m.lathe("nylon", [(6.4, 0), (6.4, 3.5), (4.6, 4.6), (4.0, 6.6), (2.8, 7.0)], 18, M, V3(30, -80, -10), dens=1.2, smooth=40, **k)
    m.lathe("nylon", [(2.8, 0), (9.3, 0.2), (9.3, 5.6), (6.5, 6.6), (6.5, 7)], 6, M, V3(30, -99.3, -10), dens=1.1, smooth=25, **k)
    m.lathe("nylon", [(8.9, 0), (8.9, 3.4), (7.6, 3.8), (7.6, 5.6)], 6, M, V3(30, -107.4, -10), dens=1.0, smooth=25, **k)
    m.lathe("nylon", [(8.2, 5.4), (8.4, 6.4), (8.2, 12.5), (6.6, 14.6), (4.4, 15.6), (2.7, 15.8)], 20, M, V3(30, -107.4, -10), dens=1.0, smooth=50, **k)
    m.lathe("probe", [(0.01, -78), (6.0, -77.4), (7.4, -75.5), (7.8, -73), (7.8, -20), (7.4, -18.5), (7.4, -16.5), (7.8, -15), (7.8, -3), (6.6, -1), (4.2, 0), (3.6, 5), (2.8, 9)], 20, np.eye(3), V3(25, -147, -126), dens=0.5, smooth=40, **k)


def cells(m):
    """Four cells, two by two, in heat shrink."""
    k = dict(obj="inside")
    x = np.array([-53, -52.6, -51.6, -49, -30, -10, -4.6, -2.9, -1.2, 8, 25, 43, 45.4, 46.4, 46.8])
    f = np.array([0.60, 0.80, 0.94, 1.0, 1.0, 1.0, 0.99, 0.955, 0.99, 1.0, 1.0, 1.0, 0.94, 0.80, 0.58])
    a = np.linspace(0, TAU, 41)
    y, z = 7.35 * np.sign(np.cos(a)) * np.minimum(1, np.abs(np.cos(a)) * 6) + 7.45 * np.cos(a), 7.5 * np.sin(a) * (1 - 0.13 * np.exp(-(np.cos(a) / 0.22) ** 2))
    P = np.stack([np.column_stack([np.full(41, X) + 0.5 * np.sin(3 * a) * (abs(X + 3) > 47), 83.6 + y * g, -16.4 + z * g]) for X, g in zip(x, f)])
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))])
    U = np.stack(np.broadcast_arrays(x[:, None], s[None]), -1)
    m.grid("shrink", P, U, np.stack(np.broadcast_arrays(x[:, None], y[None], z[None]), -1), flip=True, dens=1.4, smooth=60, **k)
    for X, sg in ((x[0], -1), (x[-1], 1)):
        for yy in (-7.35, 7.35):
            m.lathe("cell", [(6.8, 0.0), (2.9, 0.1), (2.8, 0.9), (0.01, 1.0)], 16, AXIS["+x"] if sg > 0 else AXIS["-x"], V3(X - sg * 0.5, 83.6 + yy, -16.4), dens=0.7, **k)
    for part, a, h in (("red", 0.0, 0.0), ("black", 3.4, 0.7)):
        q = np.array([(46.6, 78 + 1.4 * a, -13), (49.6, 76 + 1.4 * a, -8.0 + h), (49.0, 70 + a, -5.0 + h), (45.4, 64.6 + a, -5.0 + h), (40.6 - a, 60.5, -6.0), (37 - a, 57.4, -9.5)], float)
        m.tube(part, spline(q, 34), 1.15, 7, dens=1.6, smooth=60, **k)
    K.bx(m, "inside", "plug", (45.6, 65.2, -7.2), (50.6, 73.4, -2.9), 0.7, dens=1.6)


def sachet(m, c, turn, w, h, seed):
    n, o = 25, 17
    u, v = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, o), indexing="ij")
    e = np.minimum(w / 2 - np.abs(u), h / 2 - np.abs(v))
    p = np.stack([u, v, 0 * u + seed * 40], -1).reshape(-1, 3)
    fat = sm(3.5, 13, e) ** 0.8 * (4.4 + 1.5 * fbm(p, 24, seed, 3).reshape(u.shape)) + sm(4, 9, e) * 0.7 * fbm(p, 4.2, seed + 1, 2).reshape(u.shape)
    M = rot((0, 0, 1), turn) @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)     # its own x to the reader's right, its own y up
    lift = 1.3 * np.sin(u / 13 + seed) * sm(5, 0, e)
    top, bot = (np.stack([u, v, z], -1) for z in (0.25 + fat + lift, -0.15 - 0.30 * fat + lift))
    L = np.stack([u, v, np.full(u.shape, float(seed))], -1)
    m.grid("sachet", top @ M.T + c, np.stack([u, v], -1), L, dens=1.6, smooth=60, obj="inside")
    m.grid("sachet_", bot @ M.T + c, np.stack([u, v], -1), L, flip=True, dens=0.15, smooth=60, obj="inside")


def page(m):
    """Squared paper, folded twice; she tore it out of a field book."""
    c = V3(-70.5, 62.5, -6.6)
    M = rot((0, 0, 1), -4.0) @ np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)
    for i, (w, h, dz, up) in enumerate(((70, 41, 0.0, 0.7), (71.0, 41.6, 0.8, 1.6), (70.4, 41.2, 1.7, 5.2))):
        u, v = np.meshgrid(np.linspace(-w / 2, w / 2, 22), np.linspace(-h / 2, h / 2, 13), indexing="ij")
        z = dz + up * (sm(0.1, 1.0, u / w + 0.5) ** 2 * sm(0.2, 1.0, 0.5 - v / h) ** 1.2) + 0.7 * i * sm(-0.1, 0.5, 0.5 - v / h) + 0.35 * np.sin(u / 9 + i) * np.cos(v / 8)
        P = np.stack([u + 0.5 * i, v - 0.4 * i, z], -1)
        L = np.stack([u, v, np.full(u.shape, float(i))], -1)
        m.grid("paper", P @ M.T + c, np.stack([u, v], -1), L, dens=2.4 if i == 2 else 0.6, smooth=60, obj="inside")
        m.grid("paper_", (P - [0, 0, 0.18]) @ M.T + c, np.stack([u, v], -1), L, flip=True, dens=0.2, smooth=60, obj="inside")


def loose(m):
    """What moves: the wheel, the button, the card, each round its own origin."""
    a = np.linspace(0, TAU, 40 * 4 + 1)
    r = 13.0 - 0.75 * (np.arange(161) % 4 >= 2)
    rows = [(-3.4, 0.93), (-3.0, 1.0), (2.5, 1.0), (3.1, 0.955)]
    P = np.stack([np.column_stack([r * f * np.cos(a), r * f * np.sin(a), np.full(161, z)]) for z, f in rows], 1)
    m.grid("knob", P, np.stack(np.broadcast_arrays((a * 13)[:, None], np.array([0, 1, 6.5, 7.5])[None]), -1), np.stack([P[..., 0], P[..., 1], P[..., 2]], -1), flip=False, dens=2.0, smooth=30, obj="Wheel")
    m.lathe("knob", [(12.2, 3.1), (11.4, 3.6), (9.6, 3.6), (8.8, 3.0), (3.6, 2.8), (3.4, 3.4), (2.9, 3.7), (0.01, 3.7)], 48, dens=2.4, smooth=40, obj="Wheel")
    m.lathe("knob", [(0.01, -3.4), (12.0, -3.4)], 40, dens=0.3, obj="Wheel")
    m.lathe("button", [(7.3, -2.4), (7.3, 1.6), (7.0, 2.8), (6.1, 3.7), (4.2, 4.3), (2.0, 4.1), (0.01, 4.0)], 30, dens=2.6, smooth=60, obj="Button")
    P = np.array([(-16, -12), (-16, 12), (16, 12), (16, -12)], float)
    P = np.array([(16, -12), (16, 12), (-12.5, 12), (-16, 8.5), (-16, -12)], float)[::1]
    P = P if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0 else P[::-1]
    m.slab("card", fine(P, 6), [], 2.1, 0.3, lambda p, h: np.column_stack([p, h]), step=6, dens=2.6, dens_back=1.0, smooth=30, obj="Card")


# ------------------------------------------------------------------ what carries it on the water
def floats(m):
    k = dict(obj="under")
    for i, y in enumerate((-47, 47)):
        a = np.linspace(-PI / 2, PI / 2, 25)
        r = 43.0 * (1 + 0.012 * np.exp(-(a / 0.05) ** 2))                                # the seam of the mould
        M = rot((0, 0, 1), 20 + 130 * i) @ rot((1, 0, 0), 62 - 34 * i)
        m.lathe("float", np.column_stack([np.maximum(r * np.cos(a), 4.0 - 3.9 * (np.abs(a) > 1.5)), r * np.sin(a) * 0.97]), 36, M, V3(XC + 3 * i, y, ZB - 44.5), dens=0.4, smooth=60, **k)
    # a net bag round both
    env = lambda y: np.where(np.abs(y) <= 47, 44.6 - 3.2 * np.cos(y / 47 * PI / 2) ** 2, np.sqrt(np.clip(44.6 ** 2 - (np.abs(y) - 47) ** 2, 2.0, None)))       # noqa: E731
    t = np.linspace(-1, 1, 46)
    y = 91.4 * np.sin(t * PI / 2) ** 1 if False else 91.4 * t
    g = env(y)
    for sg in (-1, 1):
        for i in range(12):
            a = TAU * i / 12 + sg * (y / 91.4) * 2.4 + 0.05 * np.sin(y / 9 + i)
            P = np.column_stack([XC + 1.5 + (g + 1.1) * np.cos(a), y, ZB - 44.5 + (g + 1.1) * np.sin(a) * 0.985])
            m.tube("net", P, 0.95, 4, caps=False, dens=0.35, smooth=80, **k)
    for sg in (-1, 1):
        q = np.array([(XC + 1.5, sg * 89, ZB - 44.5), (XC + 2, sg * 95, ZB - 44), (XC + 4, sg * 100, ZB - 47), (XC + 5, sg * 103, ZB - 56), (XC + 3, sg * 102, ZB - 68)], float)
        m.tube("cord", spline(q, 14), [3.6] * 4 + [2.6] * 2 + [1.7] * 8, 7, dens=0.6, smooth=60, **k)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = np.array([(XC + sx * 32, sy * 58, ZB - 12), (XC + sx * 62, sy * 66, ZB - 3), (XC + sx * 72, sy * 69, ZB + 14), (XC + sx * 74.5, sy * 70, ZR - 16), (XC + sx * 76.6, sy * 70, ZR - 9.6)], float)
            m.tube("cord", spline(q, 22), 1.7, 7, dens=0.6, smooth=60, **k)
            m.lathe("cord", [(0.01, 0), (3.2, 0.6), (3.6, 2.6), (2.0, 4.4), (0.01, 4.6)], 10, np.eye(3), V3(XC + sx * 76.8, sy * 70, ZR - 6.1), dens=0.6, smooth=70, **k)


def cord(m):
    """The loop round the pipe, in the pipe's frame: 6 mm, and three pieces of conduit on it to roll."""
    k = dict(obj="Cord")
    x0, z0 = XC + HX - 3.1 + SHUT[0], ZR - 5.0 + SHUT[2]
    at = {0.0: 216.2, 74.0: 217.5, -74.0: 217.5}
    a = np.radians(np.linspace(-142, 142, 60))
    d = np.degrees(a)
    r = 221 + 16 * sm(80, 142, np.abs(d)) + 2.5 * np.sin(3.1 * a + 1)
    for q, x in at.items():
        w = np.exp(-((d - q) / 15.0) ** 4)
        r = r * (1 - w) + x * w
    z = 1.5 + 1.3 * np.sin(2.3 * a + 0.4) + 13 * sm(100, 142, np.abs(d))
    P = np.column_stack([r * np.cos(a), r * np.sin(a), z])
    A = np.array([(x0 + 1, -70, z0 - 3.2), (x0 + 1.5, -70.5, z0 + 2.6), (x0 + 9, -73, z0 + 3.4), (x0 + 38, -96, z0 - 9)], float)
    B = A[::-1] * [1, -1, 1]
    P = spline(np.concatenate([A, P[::3], B]), 260)
    m.tube("cord", P, 3.0, 9, dens=0.7, smooth=60, **k)
    for sg in (-1, 1):                                                                  # a knot under the rim each
        m.lathe("cord", [(0.01, 0), (4.8, 0.9), (6.0, 4.4), (4.6, 8.2), (0.01, 9.0)], 12, np.eye(3), V3(x0 + 1, sg * 70, z0 - 12.6), dens=0.7, smooth=70, **k)
    for q, x in at.items():
        t = math.radians(q)
        M = np.column_stack([V3(math.cos(t), math.sin(t), 0), V3(0, 0, 1), np.cross(V3(math.cos(t), math.sin(t), 0), V3(0, 0, 1))])
        L = 27.0 + 2.0 * math.sin(5 * t)
        cut = lambda e: 0.9 * e                                                          # noqa: E731
        m.lathe("pvc", [(9.6, L - 0.4), (12.0, L), (12.6, L - 0.6), (12.6, -L + 0.6), (12.0, -L), (9.6, -L + 0.4)][::-1], 28, M, V3(x * math.cos(t), x * math.sin(t), 1.5 + 1.3 * math.sin(2.3 * t + 0.4)), dens=0.8, smooth=35, **k)
        m.lathe("pvc", [(9.6, -L + 0.4), (9.4, -L + 14)], 24, M @ np.diag([1, 1, 1.0]), V3(x * math.cos(t), x * math.sin(t), 1.5 + 1.3 * math.sin(2.3 * t + 0.4)), dens=0.4, **k)


# ------------------------------------------------------------------ put together
def turned(P, at, axis, deg):
    return (P - at) @ rot(axis, deg).T + at


def looks_up(m, *parts):
    for i in m.isl:
        if i["part"] in parts:
            z = np.cross(i["P"][:, 1] - i["P"][:, 0], i["P"][:, 2] - i["P"][:, 0])[:, 2]
            assert z.sum() > 0.8 * np.abs(z).sum(), "%s is upside down: the engine would not draw it" % i["part"]


def build():
    base = {}
    for n, f in (("body", body), ("lid", lid), ("inside", lambda m: (foam(m), instrument(m), cells(m), sachet(m, V3(-71, -36, -6.8), 7, 55, 38, 1), sachet(m, V3(-72.5, -80.5, -4.6), -13, 50, 37, 2), page(m))), ("under", floats)):
        base[n] = G.Mesh(cut=420)
        f(base[n])
        looks_up(base[n], "glass", "dymo", "label", "paper", "sachet", "floor")
    clips = {}
    for side, w, a in (("far", 66, 0), ("near", 66, 74), ("left", 52, 96), ("right", 52, 58)):
        clips[side] = (G.Mesh(cut=420), a)
        clips[side] += (clip(clips[side][0], side, w, "lid"),)
    M = G.Mesh(cut=420)

    def put(piece, move, obj, refs=None):
        new = []
        for j, i in enumerate(piece.isl):
            q = dict(i, P=move(i["P"].reshape(-1, 3)).reshape(-1, 3, 3), obj=obj)
            if refs is not None:
                q["ref"] = refs[j]
            M.isl.append(q)
            new.append(q)
        return new
    fold = lambda P: turned(P, HINGE, V3(0, 1, 0), FOLD)                                # noqa: E731
    same = lambda P: P                                                                  # noqa: E731
    own = {n: put(base[n], fold if n == "lid" else same, "Box_Open") for n in ("body", "lid", "inside")}
    for side, (c, a, t) in clips.items():
        own[side] = put(c, same if side == "far" else (lambda P, c=c, a=a, t=t: fold(turned(P, c.seat, t, -a))), "Box_Open")
    shut = lambda P: P + SHUT                                                           # noqa: E731
    for n in ("body", "lid", "inside"):
        put(base[n], shut, "Box_Shut", own[n])
    for side, (c, a, t) in clips.items():
        put(c, shut, "Box_Shut", own[side])
    put(base["under"], shut, "Box_Shut")
    loose(M)
    cord(M)
    return M


# ------------------------------------------------------------------ paint
def words(px, w, h, draw):
    """A picture w x h mm of what is written, 0 to 1."""
    im = Image.new("L", (int(w * px), int(h * px)), 0)
    draw(ImageDraw.Draw(im), px)
    return np.asarray(im, F) / 255


def look(im, x, y):
    """im at pixels x, y (any number of them), nothing outside."""
    x, y = np.asarray(x, F), np.asarray(y, F)
    n = -len(x) % 8192
    a = cv2.remap(im.astype(F), np.pad(x, (0, n), constant_values=-9).reshape(-1, 8192), np.pad(y, (0, n), constant_values=-9).reshape(-1, 8192), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return a.reshape(-1)[:len(x)]


def font(name, size):
    return ImageFont.truetype(name, size)


def paint(A):
    p, l, q, nn = A.p, A.l, A.on, A.n
    n1, n2, n3 = fbm(p, 90, 1, 4), fbm(p, 15, 2, 5), fbm(p, 1.3, 3, 4)
    s1, s2, s3 = A.lines(5, 5200, (4, 70), 1.0, 0.35, bright=(0.15, 0.9)), A.lines(6, 700, (5, 40), 2.0, 0.5), A.lines(7, 5000, (1.5, 9), 1.0, 0.8)
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    one = lambda *c: np.array(c, F)                                                    # noqa: E731
    full = np.ones(A.k, F)
    A.lay(full, (0.020, 0.020, 0.021), 0.7)

    # ---------------- the clear plastic: how dense it is stands in the alpha
    w = q("pp")
    A.a = np.where(w, 0.34 + 0.05 * n1 + 0.03 * n2, 1.0).astype(F)
    A.lay(w * full, one(0.258, 0.212, 0.118) * (1 + 0.06 * n1 + 0.04 * n2)[:, None], 0.40 + 0.05 * n2)
    dull = w * np.clip(0.55 * s1 + 0.8 * s2 + 0.45 * s3 * np.clip(0.4 + n1, 0, 1), 0, 1)
    A.lay(dull * 0.9, (0.335, 0.306, 0.232), 0.62)
    A.a += dull * 0.38
    A.h -= dull * 0.05
    worn = w * edge * sm(-0.2, 0.25, n2 + 0.4 * n3)
    A.lay(worn * 0.7, (0.305, 0.272, 0.192), 0.60)
    A.a += worn * 0.22
    # where the water stood: lime below, a brown line of iron over it, runs from the lid
    z = l[:, 2]
    wall = w & (z < ZR - 8.8) & (z > ZB - 1)
    line = ZB + 15 + 3.0 * n1 + 2.2 * n2
    lime = wall * np.clip(sm(line + 2.5, line - 1.5, z) * (0.80 + 0.35 * n2 + 0.3 * n3) + 0.55 * sm(line + 13, line, z) * sm(0.10, 0.40, n2 + 0.5 * n3), 0, 1)
    A.lay(lime, LIME * (1 + 0.10 * n2 + 0.10 * n3)[:, None], 0.93)
    A.a += lime * 0.75
    A.h += lime * (0.22 + 0.16 * n3)
    rust = wall * np.exp(-((z - line - 4.2) / 2.2) ** 2) * np.clip(0.5 + n2, 0, 1)
    A.lay(rust * 0.7, (0.260, 0.130, 0.045), 0.85)
    A.a += rust * 0.35
    spots = w * sm(0.40, 0.55, fbm(p, 4.5, 31, 3) + 0.35 * n1)                          # drops that dried on it
    A.lay(spots * 0.5, LIME * 0.9, 0.85)
    A.a += spots * 0.25
    grey = w * sm(0.10, 0.75, n1 + 0.7 * n2) * 0.35
    A.lay(grey, (0.182, 0.148, 0.088), 0.70)
    A.a += grey * 0.30
    A.lay(w * sm(0.80, 0.35, A.ao + 0.1 * n2) * 0.45, (0.105, 0.080, 0.045), 0.85)
    A.a += w * sm(0.80, 0.35, A.ao + 0.1 * n2) * 0.25
    # the crack that the tape holds
    A.a = np.clip(A.a, 0.12, 1).astype(F)

    # ---------------- clips
    b = q("blue")
    A.lay(b * full, one(0.020, 0.074, 0.235) * (1 + 0.08 * n1 + 0.05 * n2)[:, None], 0.50 + 0.05 * n2)
    A.lay(b * np.clip(0.6 * s1 + 0.7 * s2 + 0.6 * edge * sm(-0.1, 0.3, n2 + 0.4 * n3), 0, 1) * 0.7, (0.150, 0.215, 0.340), 0.66)
    flap = b & (np.abs(l[:, 2]) < 1.2) & (l[:, 1] < 60)
    A.lay(flap * np.exp(-((l[:, 1] - 2.0) / 1.1) ** 2) * np.clip(0.75 + 0.5 * n2, 0, 1) * 0.85, (0.330, 0.400, 0.500), 0.65)                          # white where it has bent a hundred times
    A.lay(b * sm(0.15, 0.7, n1 + 0.6 * n2 + 0.3 * n3) * 0.35, LIME * 0.8, 0.88)

    # ---------------- gasket, tape, label
    si = q("silicone")
    A.lay(si * full, one(0.225, 0.212, 0.170) * (1 + 0.06 * n2)[:, None], 0.60)
    A.lay(si * sm(0.18, 0.42, n2 + 0.7 * n3) * 0.80, (0.030, 0.028, 0.022), 0.85)                                                                    # black mould
    t = q("tape")
    A.lay(t * full, one(0.0140, 0.0140, 0.0150) * (1 + 0.1 * n2)[:, None], 0.66 + 0.05 * n2)
    turns = (l[:, 1] * 0.9 + l[:, 0] * 0.55) / 11.0
    f_ = turns - np.floor(turns)
    A.h += t * (0.55 * sm(0.0, 0.10, f_) + 0.10 * np.sin(l[:, 0] * 1.9 + 2 * n2) * (f_ > 0.1))
    A.lay(t * sm(0.10, 0.0, f_) * 0.5, (0.055, 0.053, 0.048), 0.85)
    A.lay(t * sm(0.10, 0.6, n1 + 0.7 * n2) * 0.30, LIME * 0.5, 0.92)
    lb = q("label")
    A.lay(q("label", "label_") * full, one(0.400, 0.385, 0.325) * (1 + 0.05 * n2)[:, None], 0.74)
    e = np.minimum(61 - np.abs(l[:, 0]), 9.5 - np.abs(l[:, 1]))
    A.lay(lb * np.clip(sm(3.0, 0, e + 1.4 * n2) * 0.7 + 0.35 * sm(0.0, 0.6, n1 + 0.7 * n2), 0, 1) * 0.6, (0.260, 0.215, 0.140), 0.85)
    px = 24
    im = np.zeros((19 * px, 122 * px), F)
    for i in range(2):
        pencil(im, px, "L. WARD", 5 + 0.15 * i, 12.6, 7.0, 31, 0.42, 1.0, gap=0.16, rise=0.012, fours=0.0)
        pencil(im, px, "PLEASE LEAVE", 47 + 0.12 * i, 12.4, 6.6, 37, 0.42, 1.0, gap=0.16, rise=0.010, fours=0.0)
    v = np.where(lb, look(im, (l[:, 0] + 61) * px, (9.5 - l[:, 1]) * px), 0)
    A.lay(sm(0.10, 0.55, v) * np.clip(0.86 + 0.35 * n2 + 0.3 * n3, 0, 1), (0.018, 0.024, 0.090), 0.60)

    # ---------------- foam, cut with a kitchen knife
    fo = q("foam", "floor")
    cell = fbm(p, 1.15, 41, 2)
    A.lay(fo * full, one(0.128, 0.129, 0.134) * (1 + 0.07 * n1 + 0.06 * n2 + 0.20 * cell)[:, None], 0.96)
    A.h += q("foam") * (0.16 * cell + 0.10 * n3)
    side = q("foam") & (np.abs(nn[:, 2]) < 0.6)
    along = np.where(np.abs(nn[:, 0]) > np.abs(nn[:, 1]), p[:, 1], p[:, 0])
    knife = np.sin((along + 0.55 * p[:, 2] + 9.0 * n2 + 5.0 * n1) * TAU / 5.5) * np.clip(0.3 + 1.2 * n2 + 0.8 * n1, 0, 1)
    A.h += side * 0.22 * knife
    A.lay(side * sm(0.3, 1.0, knife) * 0.18, (0.200, 0.200, 0.205), 0.95)
    top = q("foam") & (nn[:, 2] > 0.6)
    for x, y, a, le in ((43.4, 59.6, 42, 6), (-47.8, 59.6, 138, 5), (-47.6, -81.4, 222, 7), (43.4, -82.0, -44, 4), (48.2, 66.5, -30, 5), (47.6, 101.4, 60, 3), (-55.0, 100.6, 150, 4), (-55.6, 66.0, 200, 6), (-65, 28, 170, 5), (-66.5, 1, 185, 6)):
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))                      # where the knife went past the corner
        u, v_ = (p[:, 0] - x) * c_ + (p[:, 1] - y) * s_, -(p[:, 0] - x) * s_ + (p[:, 1] - y) * c_
        cut = top * np.exp(-(v_ / 0.32) ** 2) * sm(le, le - 1.5, u) * sm(-1.5, 0, u)
        A.lay(cut * 0.9, (0.016, 0.016, 0.017), 0.98)
        A.h -= cut * 0.8
    A.lay(q("foam") * sm(0.10, 0.8, n1 + 0.7 * n2) * 0.45, (0.150, 0.128, 0.092), 0.96)                                                                # damp has been in it
    A.lay(q("floor") * full * 0.7, (0.020, 0.020, 0.021), 0.96)

    # ---------------- the instrument
    ca = q("case")
    A.lay(ca * full, one(0.255, 0.260, 0.250) * (1 + 0.03 * n1 + 0.03 * n2)[:, None], 0.62 + 0.03 * n2)
    A.h += ca * 0.035 * n3
    A.lay(ca * np.clip(0.45 * s1 + 0.6 * s2, 0, 1) * 0.45, (0.330, 0.330, 0.315), 0.55)
    A.lay(ca * edge * sm(-0.1, 0.3, n2 + 0.4 * n3) * 0.40, (0.180, 0.178, 0.168), 0.70)
    near = np.minimum(np.hypot(p[:, 0] - WHEEL[0], p[:, 1] - WHEEL[1]) - 14.4, np.hypot(p[:, 0] - BUTTON[0], p[:, 1] - BUTTON[1]) - 10.4)
    face = ca & (nn[:, 2] > 0.7)
    A.lay(face * sm(15, 0, near + 4 * n2) * 0.42, (0.150, 0.138, 0.112), 0.55)                                                                           # her thumb
    wd = np.maximum(np.abs(p[:, 0]) - 30, np.abs(p[:, 1]) - 48)
    A.lay(face * sm(2.2, 0.0, wd + 0.7 * n2) * 0.55, (0.120, 0.110, 0.090), 0.75)
    for off in (1.6, 2.1):                                                               # the pencil lines she sawed along
        A.lay(face * np.exp(-((np.maximum(np.abs(p[:, 0]) - 30, 0) * (np.abs(p[:, 1]) < 54) + np.maximum(np.abs(p[:, 1]) - 48, 0) * (np.abs(p[:, 0]) < 36) - off) / 0.10) ** 2) * (np.minimum(np.abs(np.abs(p[:, 0]) - 30 - off), np.abs(np.abs(p[:, 1]) - 48 - off)) < 0.2) * 0.55, (0.090, 0.090, 0.095), 0.6)
    A.lay(ca * sm(0.60, 0.25, A.ao + 0.1 * n2) * 0.6, (0.060, 0.055, 0.045), 0.88)
    im = np.zeros((14 * px, 30 * px), F)                                                 # an arrow with two heads beside the wheel, in felt pen
    for a, b_ in (((7, 7), (23, 7.4)), ((7, 7), (9.6, 5.0)), ((7, 7), (9.8, 9.2)), ((23, 7.4), (20.4, 5.2)), ((23, 7.4), (20.2, 9.4))):
        cv2.line(im, tuple(int(c * px * 16) for c in a), tuple(int(c * px * 16) for c in b_), 1.0, int(0.55 * px), cv2.LINE_AA, 4)
    v = np.where(face, look(im, (p[:, 0] - WHEEL[0] + 15) * px, (p[:, 1] + 55 + 7) * px), 0)
    A.lay(sm(0.1, 0.6, v) * np.clip(0.8 + 0.4 * n2, 0, 1), (0.020, 0.020, 0.028), 0.6)
    dy = q("dymo")
    im = words(20, 66, 9, lambda d_, s: d_.text((33 * s, 4.6 * s), "DW-3  LEVEL", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", int(5.6 * s)), fill=255, anchor="mm"))
    im = cv2.GaussianBlur(im, (0, 0), 2.2)
    v = np.where(dy, look(im, (l[:, 0] + 33) * 20, (4.5 - l[:, 1]) * 20), 0)
    A.lay(dy * full, one(0.018, 0.018, 0.020) * (1 + 0.1 * n2)[:, None], 0.46)
    A.lay(sm(0.35, 0.65, v + 0.10 * n3) * 0.95, (0.470, 0.465, 0.440), 0.62)
    A.h += dy * 0.35 * sm(0.1, 0.7, v)
    A.lay(dy * (0.6 * s1 + 0.4 * sm(0.1, 0.6, n1 + 0.6 * n2)) * 0.4, (0.130, 0.125, 0.112), 0.70)
    sc = q("screw")
    x, y = l[:, 1] * np.cos(l[:, 0]), l[:, 1] * np.sin(l[:, 0])
    st = q("steel", "screw", "probe")
    A.lay(st * full, one(0.360, 0.355, 0.340) * (1 + 0.08 * n2)[:, None], 0.40 + 0.06 * n2, 0.95)
    A.lay(st * np.clip(0.5 * s1 + 0.6 * s3, 0, 1) * 0.6, (0.500, 0.495, 0.480), 0.55)
    cr = sc * np.maximum(sm(0.62, 0.42, np.abs(x)), sm(0.62, 0.42, np.abs(y))) * (l[:, 1] < 2.1)
    A.lay(cr * 0.95, (0.016, 0.015, 0.014), 0.9, 0.0)
    A.h -= cr * 0.6
    A.lay(sc * sm(0.05, 0.4, n2 + 0.5 * n3) * 0.45, (0.150, 0.085, 0.040), 0.85, 0.1)
    pr = q("probe")
    A.lay(pr * sm(0.0, 0.5, n1 + 0.8 * n2 + 0.3 * n3) * 0.75, LIME * 0.9, 0.92, 0.0)
    hole = pr & (l[:, 2] < -58) & (l[:, 2] > -72)
    A.lay(hole * sm(1.9, 1.5, np.hypot((l[:, 0] * 7.8) % 8.17 - 4.08, l[:, 2] + 65)), (0.010, 0.010, 0.010), 0.95, 0.0)
    A.lay(q("dark") * full, (0.0060, 0.0060, 0.0062), 0.95)
    A.lay(q("glass") * full, (0.160, 0.185, 0.130), 0.35)

    # ---------------- cells, wires, silica gel, paper
    sh = q("shrink")
    A.lay(sh * full, one(0.012, 0.060, 0.056) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.44 + 0.05 * n2)
    A.h += sh * 0.05 * np.sin(l[:, 0] * TAU / 2.6 + 2.2 * n2) * sm(9, 0, np.minimum(np.abs(l[:, 0] + 3), np.minimum(np.abs(l[:, 0] + 53), np.abs(l[:, 0] - 47))))
    im = words(16, 100, 14, lambda d_, s: (d_.text((22 * s, 7 * s), "+ 3.6 V", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(5.4 * s)), fill=255, anchor="mm"),
                                           d_.text((72 * s, 7 * s), "LITHIUM  DO NOT CHARGE", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(3.0 * s)), fill=230, anchor="mm")))
    row = sh & (l[:, 2] > 2) & (l[:, 1] > 0)
    v = np.where(row, look(im, (47 - l[:, 0]) * 16, (l[:, 1]) * 16), 0)
    A.lay(sm(0.3, 0.7, v) * np.clip(0.75 + 0.5 * n2, 0, 1) * 0.85, (0.420, 0.430, 0.400), 0.55)
    A.lay(sh * (0.5 * s1 + 0.5 * s2) * 0.6, (0.080, 0.135, 0.125), 0.6)
    A.lay(q("cell") * full, (0.360, 0.345, 0.300), 0.5, 0.6)
    A.lay(q("red") * full, one(0.260, 0.020, 0.014) * (1 + 0.1 * n2)[:, None], 0.5)
    A.lay(q("black") * full, (0.017, 0.017, 0.018), 0.5)
    A.lay(q("plug") * full, one(0.420, 0.410, 0.360) * (1 + 0.05 * n2)[:, None], 0.55)
    sa = q("sachet", "sachet_")
    A.lay(sa * full, one(0.400, 0.394, 0.355) * (1 + 0.03 * n1 + 0.05 * n2)[:, None], 0.88)
    A.h += sa * (0.10 * np.sin(l[:, 0] * TAU / 1.7) * np.sin(l[:, 1] * TAU / 1.7) + 0.05 * n3)
    e = np.minimum(27.5 - np.abs(l[:, 0]), 19 - np.abs(l[:, 1]))
    A.h += q("sachet") * sm(4.6, 3.6, e) * 0.16 * np.sin(np.where(27.5 - np.abs(l[:, 0]) < 19 - np.abs(l[:, 1]), l[:, 1], l[:, 0]) * TAU / 1.5)       # the crimped seam

    def gel(d_, s):
        d_.text((27 * s, 12.5 * s), "SILICA GEL", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", int(5.6 * s)), fill=255, anchor="mm")
        d_.text((27 * s, 19.5 * s), "DO NOT EAT", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", int(4.4 * s)), fill=255, anchor="mm")
        d_.text((27 * s, 26 * s), "THROW AWAY", font=font("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf", int(3.4 * s)), fill=230, anchor="mm")
        d_.rectangle((9 * s, 8 * s, 45 * s, 29.6 * s), outline=210, width=max(1, int(0.4 * s)))
    im = words(18, 54, 38, gel)
    top_ = q("sachet")
    v = np.where(top_, look(im, (l[:, 0] + 27) * 18, (19 - l[:, 1]) * 18), 0)
    A.lay(sm(0.35, 0.65, v) * np.clip(0.75 + 0.5 * n2 + 0.3 * n3, 0, 1) * 0.85, (0.035, 0.085, 0.260), 0.8)
    A.lay(top_ * (l[:, 2] > 1.5) * sm(0.0, 0.35, fbm(p, 34, 51, 3) + 0.1) * 0.45, (0.300, 0.205, 0.095), 0.88)
    A.lay(sa * sm(0.0, 0.8, n1 + 0.7 * n2) * 0.20, (0.250, 0.215, 0.150), 0.9)
    pa = q("paper", "paper_")
    A.lay(pa * full, one(0.430, 0.415, 0.350) * (1 + 0.03 * n1 + 0.02 * n2)[:, None], 0.90)
    g = np.maximum(sm(0.16, 0.06, np.abs((l[:, 0] + 1.2) % 5.0 - 2.5)), sm(0.16, 0.06, np.abs((l[:, 1] + 0.6) % 5.0 - 2.5)))
    A.lay(q("paper") * g * 0.45, (0.270, 0.360, 0.460), 0.9)
    im = np.zeros((41 * px, 70 * px), F)
    r = rng(12)
    cols = (("0.0", "4.12", "-"), ("0.5", "4.31", "19"), ("1.0", "4.49", "18"), ("2.0", "4.83", "34"), ("3.0", "5.20", "37"), ("4.0", "5.52", "32"), ("6.0", "6.24", "72"))
    for i, row_ in enumerate(cols):
        for j, s_ in enumerate(row_):
            pencil(im, px, s_, (4.0, 17.5, 33.0)[j] + r.normal(0, 0.4), 7.2 + 4.9 * i + r.normal(0, 0.2), 2.9, 100 + 7 * i + j, 0.30, 0.95, gap=0.14, rise=0.01, fours=0.0)
    pencil(im, px, "H", 5.0, 3.2, 2.2, 5, 0.26, 0.9, gap=0.14, fours=0.0)
    pencil(im, px, "M", 19.5, 3.2, 2.2, 6, 0.26, 0.9, gap=0.14, fours=0.0)
    pencil(im, px, "CM", 33.0, 3.2, 2.2, 7, 0.26, 0.9, gap=0.14, fours=0.0)
    q_ = np.array([(45, 6), (47, 11), (50, 15.5), (54, 19.5), (59, 23.5), (66, 27.5)], float)                                                           # and what they look like
    for a, b_ in (((44.5, 4), (44.5, 32)), ((44.5, 32), (67.5, 31.6))):
        cv2.line(im, tuple(int(c * px * 16) for c in a), tuple(int(c * px * 16) for c in b_), 0.9, int(0.3 * px), cv2.LINE_AA, 4)
    c_ = spline(q_, 40)
    cv2.polylines(im, [(c_ * px * 16).astype(np.int32)], False, 0.9, int(0.34 * px), cv2.LINE_AA, 4)
    for a in q_:
        for s_ in (1, -1):
            cv2.line(im, (int((a[0] - 0.7) * px * 16), int((a[1] - 0.7 * s_) * px * 16)), (int((a[0] + 0.7) * px * 16), int((a[1] + 0.7 * s_) * px * 16)), 1.0, int(0.28 * px), cv2.LINE_AA, 4)
    first = q("paper") & (l[:, 2] > 1.9)
    v = np.where(first, look(im, (l[:, 0] + 35) * px, (20.5 - l[:, 1]) * px), 0)
    A.lay(sm(0.10, 0.55, v) * np.clip(0.85 + 0.3 * n2 + 0.2 * n3, 0, 1), (0.022, 0.028, 0.105), 0.75)
    e = np.minimum(35.2 - np.abs(l[:, 0]), 20.6 - np.abs(l[:, 1]))
    A.lay(q("paper") * sm(5, 0, e + 3 * n2) * 0.45, (0.330, 0.265, 0.165), 0.92)
    A.lay(q("paper") * np.exp(-((sm(0.0, 1, n1 * 0.5 + 0.5 + 0.2 * n2) - 0.60) / 0.03) ** 2) * 0.45, (0.270, 0.200, 0.110), 0.92)                       # the edge of a dried puddle

    # ---------------- wheel, button, card
    kn = q("knob")
    A.lay(kn * full, one(0.024, 0.024, 0.026) * (1 + 0.1 * n2)[:, None], 0.60)
    A.lay(kn * np.maximum(edge * 0.6, 0.6 * s1) * sm(-0.2, 0.3, n2 + 0.4 * n3) * 0.8, (0.095, 0.092, 0.085), 0.70)
    disc = kn & (nn[:, 2] > 0.5)
    r_ = np.hypot(p[:, 0], p[:, 1])
    A.lay(disc * (r_ < 3.5) * 1.0, (0.330, 0.290, 0.190), 0.42, 0.9)
    A.lay(disc * (r_ < 2.8) * sm(0.5, 0.35, np.abs(p[:, 0] * 0.8 + p[:, 1] * 0.6)) * 0.9, (0.020, 0.018, 0.014), 0.9, 0.0)
    A.lay(disc * sm(1.35, 1.10, np.hypot(p[:, 0] - 6.4, p[:, 1])) * np.clip(0.9 + 0.3 * n3, 0, 1), (0.500, 0.490, 0.440), 0.62)
    A.lay(kn * sm(0.55, 0.25, A.ao + 0.1 * n2) * 0.6, (0.085, 0.075, 0.055), 0.92)
    bu = q("button")
    A.lay(bu * full, one(0.026, 0.026, 0.027) * (1 + 0.1 * n2)[:, None], 0.80)
    A.lay(bu * sm(5.5, 0.5, l[:, 1]) * np.clip(0.5 + 0.6 * n2, 0, 1) * 0.6, (0.062, 0.060, 0.055), 0.58)
    A.lay(bu * (0.5 * s3 + 0.4 * sm(0.0, 0.6, n2 + 0.4 * n3)) * 0.5, (0.085, 0.080, 0.070), 0.9)
    cd = q("card")
    A.lay(cd * full, one(0.017, 0.018, 0.022) * (1 + 0.06 * n2)[:, None], 0.52)
    lab = cd & (l[:, 2] > 0.8) & (np.abs(l[:, 1]) < 9.6) & (l[:, 0] > -12.5) & (l[:, 0] < 9.0)
    A.lay(lab * full, one(0.500, 0.490, 0.430) * (1 + 0.05 * n2)[:, None], 0.8)
    im = np.zeros((20 * px, 22 * px), F)
    pencil(im, px, "LW 2", 3.2, 17.4, 5.0, 77, 0.4, 1.0, gap=0.16, fours=0.0)
    v = np.where(lab, look(im, (9.6 - l[:, 1]) * px, (9.0 - l[:, 0]) * px), 0)
    A.lay(sm(0.1, 0.55, v), (0.018, 0.022, 0.085), 0.65)
    A.lay(cd * (0.7 * s1 + 0.6 * edge) * 0.4, (0.090, 0.090, 0.092), 0.65)
    ny = q("nylon", "lead")
    A.lay(ny * full, one(0.0185, 0.0185, 0.0195) * (1 + 0.1 * n2)[:, None], 0.62)
    A.lay(ny * np.clip(0.6 * s1 + 0.5 * edge, 0, 1) * 0.6, (0.075, 0.073, 0.068), 0.74)
    A.lay(q("lead") * (p[:, 2] < -48) * np.clip(0.55 + 0.6 * n2 + 0.4 * n3, 0, 1) * 0.8, LIME * 0.85, 0.93)

    # ---------------- floats, net, cord, conduit
    fl = q("float")
    A.lay(fl * full, one(0.500, 0.118, 0.014) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.60)
    A.lay(fl * np.clip(0.7 * s2 + 0.5 * s1 + 0.4 * sm(0.1, 0.6, n1 + 0.5 * n2), 0, 1) * 0.6, (0.520, 0.250, 0.110), 0.78)
    A.lay(fl * np.clip(sm(-0.15, 0.55, n1 + 0.8 * n2 + 0.3 * n3) * (0.45 + 0.4 * np.clip(nn[:, 2], 0, 1)), 0, 1), LIME * (1 + 0.1 * n3)[:, None], 0.94)
    ne = q("net")
    A.lay(ne * full, one(0.042, 0.075, 0.072) * (1 + 0.15 * n2)[:, None], 0.85)
    A.h += ne * 0.10 * np.sin(l[:, 0] * TAU / 1.8 + 2 * l[:, 1])
    A.lay(ne * sm(-0.1, 0.5, n2 + 0.5 * n3) * 0.6, LIME * 0.8, 0.95)
    co = q("cord")
    A.lay(co * full, one(0.235, 0.225, 0.180) * (1 + 0.10 * n2)[:, None], 0.92)
    tw = np.sin(l[:, 0] * TAU / 5.2 + 2 * l[:, 1]) * np.sin(l[:, 0] * TAU / 5.2 - 2 * l[:, 1])
    A.h += co * 0.16 * tw
    A.lay(co * sm(0.2, 0.9, np.sin(l[:, 0] * TAU / 10.4 + l[:, 1])) * 0.7, (0.040, 0.075, 0.170), 0.92)                                               # a blue fleck in the braid
    A.lay(co * sm(-0.35, 0.45, n1 + 0.8 * n2 + 0.4 * n3) * 0.80, LIME * (0.85 + 0.12 * n3)[:, None], 0.95)
    pv = q("pvc")
    A.lay(pv * full, one(0.270, 0.275, 0.270) * (1 + 0.04 * n1 + 0.04 * n2)[:, None], 0.66)
    A.lay(pv * np.clip(0.8 * s2 + 0.6 * s1, 0, 1) * 0.6, (0.155, 0.140, 0.120), 0.80)
    A.lay(pv * sm(-0.1, 0.5, n1 + 0.8 * n2 + 0.3 * n3) * 0.75, LIME * (1 + 0.1 * n3)[:, None], 0.93)
    solid = ~w & ~q("label", "paper", "sachet", "glass")
    A.lay(solid * sm(0.68, 0.25, A.ao + 0.1 * n2) * 0.45, SILT * 0.40, 0.93, 0.0)
    A.r = np.clip(A.r, 0.14, 1)


SLOTS = dict(pp="Plastic", glass="Glass")
THINGS = ("Box_Open", "Box_Shut", "Cord", "Wheel", "Button", "Card")


def main():
    M = build()
    size = int(os.environ.get("TD_SIZE", "4096"))
    A = G.Atlas(M, size, size, gutter=4, rays=40, far=26.0, name="Box")
    paint(A)
    K.TILES.clear()
    K.SLOTS.clear()
    K.SLOTS.update(SLOTS)
    K.save(A, "Box", alpha=True)
    q = np.array([M.isl[i]["part"] == "glass" for i in A.isl])
    g = A.L[q]
    A.uv[q] = np.stack([0.5 - g[..., 1] / 96.0, 0.5 + g[..., 0] / 60.0], -1)
    for o in THINGS:
        D.export(A, o, "Box", "SM_Lake43_" + o)
    for n, p in PLACES.items():
        print("%s sits at (%.2f %.2f %.2f) cm in the open box, as Unreal has it" % (n, p[0] / 10, -p[1] / 10, p[2] / 10))


if __name__ == "__main__":
    main()
