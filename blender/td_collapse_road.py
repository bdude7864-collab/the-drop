# ==========================================================================
#  THE DROP  -  the road that goes, for the cutscene "Low Bank, 2:14 a.m." (Blender 5.3)
#  blender -b --factory-startup -P blender/td_collapse_road.py -- [--out <folder>] [--blend <file>]
#
#  The old service road between the flats and Halloran Court, whole, at the place where it ends at the hole afterwards
#  (world space, metres, x east, y north; Unreal is 100 x, -100 y): 5.6 m of asphalt between two kerbs, a footway of
#  600 mm slabs on the right, lawns on both sides. One skeletal mesh, a bone for every piece, one clip of 8 s:
#    0.0 .. 1.2 s   hairline cracks run through the wet asphalt towards the camera
#    1.2 .. 2.4 s   the middle sinks by 31 cm in lurches, kerb stones tip, the lamp leans
#    2.4 .. 2.8 s   nothing
#    2.8 .. 6.2 s   it goes, from the middle outwards; the car after it, nose first; the lamp last
#  The motion is worked out here, not in Blender's solver: a piece that loses its support on the inner side turns about its
#  outer edge like a trap door (the real equation, with its own length) and then falls free with the speed it has.
#  Writes export/collapse/SK_C_Road.fbx (mesh, skeleton, clip) and TD_Collapse_Road.json (where the car and the lamp stand).
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.geometry import delaunay_2d_cdt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else os.path.join(ROOT, "export", "collapse")
FPS, SECONDS = 30, 8.0
rng = random.Random(214)
G = 9.81

# ------------------------------------------------------------------ the place
XL, XR = 58.2, 63.8                       # the road, between the kerbs' faces
KW, UP = 0.125, 0.10                      # kerb width, upstand
FOOT = 3 * 0.6                            # the footway: three slabs
Y0, Y1 = -3.0, 24.0
MID = np.array([61.15, 14.5])             # where it starts to sink
SAG, SAG_R = 0.31, 6.6
T0 = 2.8
LAMP = (64.30, 12.7)
CAR = (59.22, 11.45)                      # its middle; it faces north, away from the camera
CAR_HALF = 2.05
ASPHALT, SECTION, KERB, FLAG, TURF, SOIL, IRON, CABLE, CRACK, WATER, BRICK, STONE = range(12)
MATS = ["M_C_Asphalt", "M_C_Section", "M_C_Kerb", "M_C_Flag", "M_C_Turf", "M_C_Soil", "M_C_Iron", "M_C_Cable", "M_C_Crack", "M_C_Water", "M_C_Brick", "M_C_Stone"]


# ------------------------------------------------------------------ noise
def _h(*a):
    v = np.sin(sum(np.asarray(q, float) * k for q, k in zip(a, (127.1, 311.7, 74.7, 53.3)))) * 43758.5453
    return v - np.floor(v)


def noise(x, y, z=0.0, seed=0.0):
    """Smooth value noise, -1..1."""
    x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float))
    i, j, k = np.floor(x), np.floor(y), np.floor(z)
    f = [q - np.floor(q) for q in (x, y, z)]
    u, v, w = [q * q * (3 - 2 * q) for q in f]
    t = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                t = t + _h(i + a, j + b, k + c, seed) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return 2 * t - 1


def road_z(x, y):
    """The crown of the road, and what sixty years have done to it."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = 0.5 * (XL + XR)
    return 0.045 * (1 - ((x - m) / (0.5 * (XR - XL))) ** 2) + 0.007 * noise(x / 1.9, y / 1.9, 0, 3) + 0.0035 * noise(x / 0.55, y / 0.55, 0, 5)


def lawn_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    edge = np.clip(np.minimum(np.abs(x - (XL - KW)), np.abs(x - (XR + KW + FOOT))) / 0.5, 0, 1)
    return UP - 0.012 + edge * (0.03 + 0.045 * noise(x / 2.3, y / 2.3, 0, 8) + 0.016 * noise(x / 0.5, y / 0.5, 0, 9))


# ------------------------------------------------------------------ polygons
def area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def centre(P):
    x, y = P[:, 0], P[:, 1]
    k = x * np.roll(y, -1) - np.roll(x, -1) * y
    a = k.sum() / 2
    return np.array([((x + np.roll(x, -1)) * k).sum(), ((y + np.roll(y, -1)) * k).sum()]) / (6 * a)


def inside(P, q):
    x, y = q
    a, b = P, np.roll(P, -1, axis=0)
    c = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return bool(np.count_nonzero(c & s) % 2)


def gap(P, q):
    """Distance of a point from the outline."""
    a, b = P, np.roll(P, -1, axis=0)
    e = b - a
    t = np.clip(((q - a) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
    return float(np.min(np.hypot(*(a + e * t[:, None] - q).T)))


def jagged(a, b, amp, step=0.055):
    """A broken line from a to b: midpoints pushed aside, less and less."""
    pts = [np.asarray(a, float), np.asarray(b, float)]
    k = amp
    while np.hypot(*(pts[1] - pts[0])) > step and len(pts) < 600:
        new = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            e = q - p
            L = float(np.hypot(*e))
            n = np.array([-e[1], e[0]]) / max(L, 1e-9)
            new += [p + e * rng.uniform(0.40, 0.60) + n * rng.gauss(0, 1) * k * L, q]
        pts = new
        k *= 0.88
    return np.array(pts)


def cut(P, p, d, amp=0.075, straight=False):
    """Splits an outline along a broken line through p in direction d. Both halves get the same line."""
    d = np.asarray(d, float) / np.hypot(*d)
    n = np.array([-d[1], d[0]])
    s = (P - p) @ n
    hits = []
    m = len(P)
    for i in range(m):
        a, b = s[i], s[(i + 1) % m]
        if (a > 0) != (b > 0):
            t = a / (a - b)
            q = P[i] + (P[(i + 1) % m] - P[i]) * t
            hits.append((float((q - p) @ d), i, q))
    hits.sort(key=lambda h: h[0])
    best = None
    for u, v in zip(hits[:-1], hits[1:]):
        if inside(P, 0.5 * (u[2] + v[2])) and (best is None or (u[0] <= 0 <= v[0]) or v[0] - u[0] > best[1][0] - best[0][0]):
            best = (u, v)
            if u[0] <= 0 <= v[0]:
                break
    if best is None:
        return None
    (_, ia, A), (_, ib, B) = best
    for tries in range(12):
        line = np.array([A, B]) if straight else jagged(A, B, amp * 0.8 ** tries)
        if straight or all(inside(P, q) and gap(P, q) > 0.03 for q in line[2:-2]):
            break
    else:
        return None
    # outline: ... ia | A ... B | ib+1 ...
    def walk(i, j):
        out, k = [], (i + 1) % m
        while True:
            out.append(P[k])
            if k == j:
                return out
            k = (k + 1) % m
    one = np.array([B] + walk(ib, ia) + [A] + list(line[1:-1]))
    two = np.array([A] + walk(ia, ib) + [B] + list(line[1:-1][::-1]))
    out = []
    for Q in (one, two):
        keep = np.hypot(*(Q - np.roll(Q, 1, axis=0)).T) > 1e-6
        Q = Q[keep]
        out.append(Q if area(Q) > 0 else Q[::-1])
    return out


def shatter(P, want, amp=0.075):
    """Splits until every piece is as small as want(centre) says: across its long way, along rings round the middle or rays from it."""
    done, todo = [], [P]
    while todo:
        Q = todo.pop()
        c = centre(Q)
        A = abs(area(Q))
        if A <= want(c) * rng.choice((0.40, 0.75, 1.15, 1.7, 2.9)):              # a few big plates, many small ones
            done.append(Q)
            continue
        q = Q - Q.mean(0)
        w, v = np.linalg.eigh(q.T @ q)
        long_, ratio = v[:, 1], math.sqrt(w[1] / max(w[0], 1e-9))
        r = c - MID
        r = r / max(np.hypot(*r), 1e-6)
        ring = np.array([-r[1], r[0]])
        across = np.array([-long_[1], long_[0]])
        if ratio > 1.5:
            d = max((r, ring), key=lambda k: abs(k @ across))
            d = d if abs(d @ across) > 0.80 else across
        else:
            d = ring if rng.random() < 0.6 else r
        a = rng.gauss(0, 0.16)
        d = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a)])
        got = None
        for k in range(6):
            got = cut(Q, c + long_ * rng.uniform(-0.16, 0.16) * math.sqrt(A), d, amp)
            if got and min(abs(area(g)) for g in got) > 0.18 * A:
                break
            d = np.array([d[0] * math.cos(0.5) - d[1] * math.sin(0.5), d[0] * math.sin(0.5) + d[1] * math.cos(0.5)])
        if not got:
            done.append(Q)
            continue
        todo += got
    return done


def rect(x0, x1, y0, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)


# ------------------------------------------------------------------ the pieces in plan
class Piece:
    def __init__(self, name, kind, poly, h, stays=False, **k):
        self.name, self.kind, self.poly, self.h, self.stays = name, kind, poly, h, stays
        self.q = centre(poly) if poly is not None else np.zeros(2)
        self.v0 = self.v1 = 0
        self.extra = k


LIP_ROAD = [(XL, 9.75), (59.7, 9.30), (60.9, 8.75), (62.3, 8.15), (XR, 7.70)]        # where the road ends in mission 1.2
LEFT = [(XL - KW, 9.80), (57.3, 10.5), (56.7, 11.9), (56.0, 13.6), (55.6, 16.0), (55.9, 18.6), (55.2, 21.4), (55.5, Y1)]


def through(P, pts, amp=0.05):
    """Cuts an outline along a line with corners; the ends are pushed out of the outline."""
    line = [np.asarray(pts[0], float)]
    for a, b in zip(pts[:-1], pts[1:]):
        line += list(jagged(a, b, amp))[1:]
    line = np.array(line)
    line = np.array([q for i, q in enumerate(line) if i in (0, len(line) - 1) or (inside(P, q) and gap(P, q) > 0.02)])
    # the ends sit on the outline already (that is how they are given)
    m = len(P)

    def edge(q):
        a, b = P, np.roll(P, -1, axis=0)
        e = b - a
        t = np.clip(((q - a) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
        d = np.hypot(*(a + e * t[:, None] - q).T)
        i = int(np.argmin(d))
        return i, float(t[i])
    (ia, ta), (ib, tb) = edge(line[0]), edge(line[-1])

    def walk(i, t, j, u):
        if i == j and u > t:
            return []
        out, k = [], (i + 1) % m
        while True:
            out.append(P[k])
            if k == j:
                return out
            k = (k + 1) % m
    one = np.array([line[-1]] + walk(ib, tb, ia, ta) + [line[0]] + list(line[1:-1]))
    two = np.array([line[0]] + walk(ia, ta, ib, tb) + [line[-1]] + list(line[1:-1][::-1]))
    out = []
    for Q in (one, two):
        Q = Q[np.hypot(*(Q - np.roll(Q, 1, axis=0)).T) > 1e-6]
        out.append(Q if area(Q) > 0 else Q[::-1])
    return out


def plan():
    P = []
    # the road
    road = rect(XL, XR, Y0, Y1)
    a, b = through(road, LIP_ROAD)
    near, far = (a, b) if centre(a)[1] < centre(b)[1] else (b, a)
    # an old trench along the road: it breaks along its straight edges
    tx = (61.86, 62.44)
    parts = [far]
    for x in tx:
        new = []
        for Q in parts:
            got = cut(Q, np.array([x, 15.0]), (0.004, 1.0), 0.004) if Q[:, 0].min() < x - 0.1 and Q[:, 0].max() > x + 0.1 else None
            new += got if got else [Q]
        parts = new
    size = lambda c: 0.55 + 0.20 * max(0.0, float(np.hypot(*((c - MID) * (1.0, 0.8)))) - 0.6) ** 1.15
    n = 0
    for Q in parts:
        for S in shatter(Q, lambda c: size(c) * (0.7 if tx[0] < c[0] < tx[1] else 1.0)):
            n += 1
            P.append(Piece("Road_%02d" % n, "road", S, rng.uniform(0.42, 0.62)))
    # the near part stays, but a few plates at its lip come loose and tip
    lips = []
    for x, w, y in ((59.2, 1.9, 8.55), (60.95, 1.5, 7.75), (62.75, 1.9, 6.85)):
        got = cut(near, np.array([x, y]), (1.0, -0.36), 0.05)
        if got:
            got.sort(key=lambda g: -centre(g)[1])
            near = got[1]
            lips.append(got[0])
            break
    k = 0
    for Q in lips:
        for S in shatter(Q, lambda c: 1.5):
            k += 1
            P.append(Piece("Lip_%02d" % k, "road", S, 0.55, lip=True))
    P.append(Piece("Stay_Road", "road", near, 3.6, True))
    # kerbs: stones of 915 mm
    for side, x0 in ((-1, XL - KW), (1, XR)):
        y = Y0 + 0.31
        i = 0
        while y < Y1:
            i += 1
            e = min(y + 0.915, Y1)
            lim = 9.8 if side < 0 else 7.7
            P.append(Piece("Kerb%s_%02d" % ("L" if side < 0 else "R", i), "kerb", rect(x0, x0 + KW, y + 0.003, e - 0.003), 0.27, e < lim + 0.25, side=side))
            y = e
    # the footway: slabs, and the bed under them
    x0 = XR + KW
    bed = rect(x0, x0 + FOOT, Y0, Y1)
    a, b = through(bed, [(x0, 7.70), (x0 + 0.9, 7.35), (x0 + FOOT, 6.95)])
    near, far = (a, b) if centre(a)[1] < centre(b)[1] else (b, a)
    P.append(Piece("Stay_Foot", "bed", near, 3.6, True))
    for i, S in enumerate(shatter(far, lambda c: 1.5)):
        P.append(Piece("Bed_%02d" % (i + 1), "bed", S, rng.uniform(0.45, 0.7)))
    rows = int((Y1 - Y0) / 0.6)
    lim = {0: 7.6, 1: 7.3, 2: 7.0}
    for r in range(rows):
        skip = False
        for c in range(3):
            if skip:
                skip = False
                continue
            wide = c < 2 and rng.random() < 0.16 and r % 2 == 0
            w = 2 if wide else 1
            skip = wide
            y = Y0 + 0.6 * r
            P.append(Piece("Slab_%02d_%d" % (r + 1, c + 1), "slab", rect(x0 + 0.6 * c + 0.0025, x0 + 0.6 * (c + w) - 0.0025, y + 0.0025, y + 0.5975), 0.063, y + 0.35 < lim[c]))
    # lawns
    left = rect(48.0, XL - KW, Y0, Y1)
    a, b = through(left, LEFT, 0.06)
    stay, go = (a, b) if centre(a)[0] < centre(b)[0] else (b, a)
    P.append(Piece("Stay_LawnL", "turf", stay, 3.6, True))
    for i, S in enumerate(shatter(go, lambda c: 1.9, 0.09)):
        P.append(Piece("Turf_%02d" % (i + 1), "turf", S, rng.uniform(0.5, 0.85)))
    right = rect(x0 + FOOT, 69.0, Y0, Y1)
    a, b = through(right, [(x0 + FOOT, 6.95), (67.2, 6.5), (69.0, 6.3)], 0.06)
    stay, go = (a, b) if centre(a)[1] < centre(b)[1] else (b, a)
    P.append(Piece("Stay_LawnR", "turf", stay, 3.6, True))
    for i, S in enumerate(shatter(go, lambda c: 3.2, 0.09)):
        P.append(Piece("TurfR_%02d" % (i + 1), "turf", S, rng.uniform(0.5, 0.85)))
    return P


def refine(P):
    """Long edges get points every 9 cm, and every outline takes up the points its neighbours have on it, so that nothing shows between them."""
    soft = [p for p in P if p.kind in ("road", "bed", "turf")]
    for p in soft:
        Q, out = p.poly, []
        for a, b in zip(Q, np.roll(Q, -1, axis=0)):
            L = float(np.hypot(*(b - a)))
            n = max(1, int(math.ceil(L / (0.09 if not p.stays else 0.14))))
            t0 = 0.0
            for i in range(n):
                out.append(a + (b - a) * (i / n))
        p.poly = np.array(out)
    pts = np.concatenate([p.poly for p in soft])
    pts = np.unique(np.round(pts, 6), axis=0)
    for p in soft:
        Q = p.poly
        lo, hi = Q.min(0) - 1e-4, Q.max(0) + 1e-4
        near = pts[np.all((pts > lo) & (pts < hi), axis=1)]
        out = []
        for a, b in zip(Q, np.roll(Q, -1, axis=0)):
            e = b - a
            L2 = float(e @ e)
            out.append(a)
            if L2 < 1e-10:
                continue
            t = ((near - a) @ e) / L2
            d = np.abs((near[:, 0] - a[0]) * e[1] - (near[:, 1] - a[1]) * e[0]) / math.sqrt(L2)
            for k in sorted(t[(d < 2e-6) & (t > 1e-4) & (t < 1 - 1e-4)].tolist()):
                out.append(a + e * k)
        p.poly = np.array(out)
        p.q = centre(p.poly)


# ------------------------------------------------------------------ the mesh
class Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.uv, self.n, self.bone, self.c = [], [], [], [], [], [], []

    def add(self, pts, faces, mat, uvs, normals, bone, col=(0.0, 0.0, 0.0)):
        """normals None: worked out from the faces, smooth over these points. col: one colour, or one for each point."""
        i0 = len(self.v)
        pts = [tuple(map(float, p)) for p in pts]
        if normals is None:
            N = np.zeros((len(pts), 3))
            A = np.array(pts)
            for f in faces:
                k = np.cross(A[f[1]] - A[f[0]], A[f[2]] - A[f[0]])
                for j in f:
                    N[j] += k
            normals = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        self.v += pts
        self.n += [tuple(map(float, k)) for k in normals]
        self.uv += [tuple(map(float, k)) for k in uvs]
        self.c += [tuple(k) for k in col] if isinstance(col, list) else [tuple(col)] * len(pts)
        self.bone += [bone] * len(pts)
        self.f += [tuple(i0 + j for j in f) for f in faces]
        self.m += [mat] * len(faces)


# what a broken side looks like: depth below the top, how far it stands back, how rough it is (m)
ROWS = {"road": ((0.0, 0.0, 0.0), (0.012, -0.001, 0.0), (0.038, 0.004, 0.004), (0.045, 0.010, 0.005), (0.098, 0.012, 0.010), (0.112, 0.045, 0.018), (0.18, 0.040, 0.028), (0.27, 0.065, 0.030), (0.36, 0.085, 0.040), (0.47, 0.13, 0.05), (0.60, 0.20, 0.06)),
        "turf": ((0.0, 0.0, 0.0), (0.03, 0.004, 0.006), (0.09, 0.030, 0.022), (0.20, 0.022, 0.030), (0.34, 0.055, 0.040), (0.50, 0.080, 0.045), (0.66, 0.12, 0.05), (0.85, 0.20, 0.06))}
ROWS["bed"] = ROWS["turf"]


def bank_rows():
    """The side of what stays, 3.6 m deep: turf or tarmac on top, then beds of made ground and clay, some of which stand proud of the others."""
    out = [(0.0, 0.0, 0.0), (0.035, 0.004, 0.006), (0.09, 0.028, 0.020)]
    d, back = 0.09, 0.03
    k = random.Random(5)
    while d < 3.6:
        step = k.uniform(0.07, 0.13)
        d = min(d + step, 3.6)
        back = max(0.02, back + k.gauss(0.010, 0.030) + (k.uniform(0.05, 0.11) if k.random() < 0.10 else 0.0) - (k.uniform(0.04, 0.09) if k.random() < 0.10 else 0.0))
        out.append((d, min(back, 0.42), k.uniform(0.035, 0.085)))
    return tuple(out)


BANK = bank_rows()
BAND = {"road": 0, "turf": 1, "bed": 2}


def sec_uv(s, d, kind):
    """Rows of the section texture (four of 1.5 m, 3 m long), written so that Unreal's flipped V reads the image from its top (as td_rim_ground.py)."""
    return (s / 3.0, 1.0 - (BAND[kind] + min(max(d, 0.006), 1.49) / 1.5) / 4.0)


def grad_normal(fn, x, y):
    e = 0.02
    n = np.stack([-(fn(x + e, y) - fn(x - e, y)) / (2 * e), -(fn(x, y + e) - fn(x, y - e)) / (2 * e), np.ones(np.shape(x))], 1)
    return n / np.linalg.norm(n, axis=1)[:, None]


def solid(M, p, bone):
    """A piece of road, bed or lawn: its top, its broken side, its underside."""
    top_z = {"road": road_z, "turf": lawn_z, "bed": lambda x, y: np.full(np.shape(x), UP - 0.066)}[p.kind]
    Q = p.poly
    n = len(Q)
    # points inside, so that the crown and the lawn's lumps are there
    lo, hi = Q.min(0), Q.max(0)
    st = 0.30 if not p.stays else 0.42
    X, Y = np.meshgrid(np.arange(lo[0] + st / 2, hi[0], st), np.arange(lo[1] + st / 2, hi[1], st))
    inner = [np.array(k) for k in zip(X.ravel(), Y.ravel()) if inside(Q, k) and gap(Q, np.array(k)) > 0.10]
    co = [Vector(k) for k in Q] + [Vector(k) for k in inner]
    r = delaunay_2d_cdt(co, [], [list(range(n))], 1, 1e-7)
    V = np.array([tuple(k) for k in r[0]])
    faces = [tuple(f) for f in r[2]]
    z = top_z(V[:, 0], V[:, 1])
    mat = {"road": ASPHALT, "turf": TURF, "bed": SOIL}[p.kind]
    M.add(np.column_stack([V, z]), faces, mat, V, grad_normal(top_z, V[:, 0], V[:, 1]), bone)
    # the side
    a, b = np.roll(Q, 1, axis=0), np.roll(Q, -1, axis=0)
    e1, e2 = Q - a, b - Q
    N = np.stack([-e1[:, 1], e1[:, 0]], 1) / np.maximum(np.hypot(*e1.T), 1e-9)[:, None] + np.stack([-e2[:, 1], e2[:, 0]], 1) / np.maximum(np.hypot(*e2.T), 1e-9)[:, None]
    for _ in range(3):                                            # the inward normal, smoothed along the outline
        N = 0.25 * np.roll(N, 1, axis=0) + 0.5 * N + 0.25 * np.roll(N, -1, axis=0)
    N = N / np.maximum(np.hypot(*N.T), 1e-9)[:, None]
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*e2.T))])
    zt = top_z(Q[:, 0], Q[:, 1])
    rows = [k for k in ROWS[p.kind] if k[0] <= p.h + 1e-6]
    if p.stays:
        rows = list(BANK)
    room = 0.36 * math.sqrt(abs(area(Q)))
    lim = min(1.0, room / 0.35)
    ring = lambda i: np.concatenate([i, i[:1]])
    pts, uvs = [], []
    for k, (d, back, rough) in enumerate(rows):
        nz = noise(Q[:, 0] / 0.19, Q[:, 1] / 0.19, d / 0.15, 11) * 0.65 + noise(Q[:, 0] / 0.08, Q[:, 1] / 0.08, d / 0.06, 12) * 0.25 + 0.8 * noise(Q[:, 0] / 0.8, Q[:, 1] / 0.8, d / 0.45, 14)
        q = Q + N * (np.clip(back + rough * nz, 0.0 if k == 0 else 0.0006, None) * lim)[:, None]
        zz = zt - d - (0.02 * noise(Q[:, 0] / 0.2, Q[:, 1] / 0.2, d, 15) if d > 0.12 else 0.0)
        pts.append(ring(np.column_stack([q, zz])))
        uvs.append([sec_uv(u + 7.3 * (hash(p.name) % 97) / 97.0, d, p.kind) for u in s])
    m = n + 1
    split = next((k for k, w in enumerate(rows) if w[0] > 1.45), len(rows) - 1)
    for k0, k1, mt in ((0, split, SECTION), (split, len(rows) - 1, SOIL)):
        if k1 <= k0:
            continue
        P3 = np.concatenate(pts[k0:k1 + 1])
        U = sum(([(u, 1.0 - rows[k][0]) for u in s] if mt == SOIL else uvs[k] for k in range(k0, k1 + 1)), [])
        F = []
        for k in range(k1 - k0):
            for i in range(n):
                A, B, C, D = k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i
                F += [(A, D, C), (A, C, B)]
        M.add(P3, F, mt, U, None, bone)
    if not p.stays:
        low = pts[-1][:-1]
        c = low.mean(0) - (0, 0, 0.05)
        M.add(np.vstack([low, c]), [(i, n, (i + 1) % n)[::1] for i in range(n)], SOIL, [(k[0], k[1]) for k in np.vstack([low, c])], None, bone)


def block(M, p, bone):
    """A kerb stone or a slab: a box with its edges worn off."""
    x0, y0 = p.poly.min(0)
    x1, y1 = p.poly.max(0)
    kerb = p.kind == "kerb"
    r = 0.012 if kerb else 0.005
    jz = rng.uniform(-0.004, 0.004) if not kerb else rng.uniform(-0.003, 0.003)
    tilt = (rng.gauss(0, 0.004), rng.gauss(0, 0.004))
    z = UP + jz
    b = z - p.h
    mat = KERB if kerb else FLAG
    off = (rng.random() * 7, rng.random() * 7)
    def ringat(i, zz):
        return [(x0 + i, y0 + i, zz), (x1 - i, y0 + i, zz), (x1 - i, y1 - i, zz), (x0 + i, y1 - i, zz)]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    lay = [ringat(0.0, b), ringat(0.0, z - r), ringat(r * 0.35, z - r * 0.35), ringat(r, z)]
    lay = [[(x, y, k + (x - cx) * tilt[0] + (y - cy) * tilt[1]) for x, y, k in q] for q in lay]
    for k in range(3):                                            # four sides, each with its own normals
        for i in range(4):
            j = (i + 1) % 4
            q = [lay[k][i], lay[k][j], lay[k + 1][j], lay[k + 1][i]]
            along = (lambda t: t[1]) if i in (1, 3) else (lambda t: t[0])
            M.add(q, [(0, 1, 2), (0, 2, 3)], mat, [(along(t) + off[0], t[2] + off[1]) for t in q], None, bone)
    q = lay[3]
    M.add(q, [(0, 1, 2), (0, 2, 3)], mat, [(t[0] + off[0], t[1] + off[1]) for t in q], None, bone)
    q = lay[0]
    M.add(q, [(0, 2, 1), (0, 3, 2)], SOIL, [(t[0], t[1]) for t in q], None, bone)


def lump(M, at, size, mat, bone, seed, round_=0.0):
    """A brick, or (round_) a stone: a box, its corners pushed about, turned any way."""
    k = random.Random(seed)
    turn = Quaternion((k.gauss(0, 1), k.gauss(0, 1), k.gauss(0, 1), k.gauss(0, 1))).normalized().to_matrix()
    C = [Vector((sx * size[0] / 2, sy * size[1] / 2, sz * size[2] / 2)) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    C = [c * k.uniform(1 - round_, 1.0) + Vector([k.gauss(0, 0.05 * max(size) * (0.3 + round_)) for _ in range(3)]) for c in C]
    C = [turn @ c + Vector(at) for c in C]
    mid = sum(C, Vector()) / 8
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        P = [C[i] for i in q]
        if round_:                                                # a stone gets a point in the middle of each face
            c = sum(P, Vector()) / 4
            P.append(c + (c - mid) * 0.22)
            F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
            n = [(p - mid).normalized() for p in P]
        else:
            F, n = [(0, 1, 2), (0, 2, 3)], None
        M.add(P, F, mat, [(p.x + p.z, p.y + p.z) for p in P], n, bone)


def rubble(M, p, count, where):
    """What the made ground is made of: bricks and stones that stick out of a bank. where(x, y): which part of the outline shows."""
    Q = p.poly
    e = np.roll(Q, -3, axis=0) - np.roll(Q, 3, axis=0)
    N = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.hypot(*e.T), 1e-9)[:, None]          # into the ground
    ids = [i for i in range(len(Q)) if where(*Q[i])]
    D, B = [k[0] for k in BANK], [k[1] for k in BANK]
    for i in range(count):
        j = rng.choice(ids)
        d = 0.30 + 2.9 * rng.random() ** 1.25
        at = Q[j] + N[j] * (float(np.interp(d, D, B)) + rng.uniform(-0.01, 0.05))
        if rng.random() < 0.55:
            lump(M, (at[0], at[1], UP - d), (0.215 * rng.uniform(0.45, 1.0), 0.1025, 0.065), BRICK, p.name, 1000 + i)
        else:
            s = rng.uniform(0.06, 0.19)
            lump(M, (at[0], at[1], UP - d), (s, s * rng.uniform(0.6, 1.0), s * rng.uniform(0.5, 0.9)), STONE, p.name, 2000 + i, 0.35)


def tube(M, pts, r, mat, bone, seg=10, tile=1.0, cap=True):
    pts = [Vector(p) for p in pts]
    P3, U, F = [], [], []
    s = 0.0
    up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.cross(up)
        a = a.normalized() if a.length > 1e-3 else Vector((1, 0, 0))
        b = a.cross(t)
        if i:
            s += (p - pts[i - 1]).length
        for k in range(seg + 1):
            w = 2 * math.pi * k / seg
            P3.append(p + (a * math.cos(w) + b * math.sin(w)) * (r[i] if isinstance(r, list) else r))
            U.append((k / seg * 2 * math.pi * 0.1 / tile, s / tile))
    m = seg + 1
    for i in range(len(pts) - 1):
        for k in range(seg):
            A, B, C, D = i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k
            F += [(A, B, C), (A, C, D)]
    M.add(P3, F, mat, U, None, bone)
    if cap:
        for i, flip in ((0, True), (len(pts) - 1, False)):
            q = P3[i * m:(i + 1) * m - 1]
            f = [(0, k, k + 1) for k in range(1, seg - 1)]
            M.add(q, [t[::-1] for t in f] if flip else f, mat, [(k.x, k.z) for k in q], None, bone)


# ------------------------------------------------------------------ the cracks
class Crack:
    """A stretch of about 30 cm of a crack: a dark sliver a hair over the road. It lies under the road until its moment."""

    def __init__(self, name, on, pts, wide, t):
        self.name, self.on, self.pts, self.wide, self.t = name, on, pts, wide, t


def sliver(M, c, bone, zfn):
    P = np.asarray(c.pts)
    e = np.gradient(P, axis=0)
    n = np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.hypot(*e.T), 1e-9)[:, None]
    w = np.asarray(c.wide)
    L, R = P + n * (w * (0.5 + 0.35 * noise(P[:, 0] * 31, P[:, 1] * 31, 0, 21)))[:, None], P - n * (w * (0.5 + 0.35 * noise(P[:, 0] * 31, P[:, 1] * 31, 4, 22)))[:, None]
    m = len(P)
    pts = np.vstack([np.column_stack([L, zfn(L[:, 0], L[:, 1]) + 0.0012]), np.column_stack([R, zfn(R[:, 0], R[:, 1]) + 0.0012])])
    F = []
    for i in range(m - 1):
        F += [(i, m + i, m + i + 1), (i, m + i + 1, i + 1)]
    M.add(pts, F, CRACK, pts[:, :2], [(0, 0, 1)] * (2 * m), bone)


def runners(stay):
    """Cracks that run from the lip towards the camera, with branches: they are drawn by hand, for they are what one sees first."""
    out = []
    ways = [([(61.7, 8.6), (61.35, 7.0), (61.75, 5.6), (61.2, 4.3), (61.45, 3.1), (61.1, 2.1), (61.25, 1.2)], 0.0075, 0.18, 1.12),
            ([(61.35, 7.0), (60.5, 6.1), (60.35, 5.0), (59.6, 4.1), (59.45, 3.2)], 0.0055, 0.42, 1.05),
            ([(61.75, 5.6), (62.5, 5.0), (62.6, 4.1), (63.2, 3.5), (63.75, 3.35)], 0.0050, 0.55, 1.08),
            ([(61.2, 4.3), (60.75, 3.7), (60.8, 3.0)], 0.0035, 0.75, 1.0),
            ([(61.45, 3.1), (61.95, 2.6), (62.0, 1.9)], 0.0035, 0.86, 1.1),
            ([(60.0, 9.4), (59.9, 8.0), (59.3, 7.2), (59.2, 6.2), (58.6, 5.6), (58.22, 5.5)], 0.0060, 0.28, 0.95),
            ([(63.0, 8.0), (63.1, 6.9), (62.85, 6.2), (63.3, 5.6)], 0.0050, 0.25, 0.7)]
    k = 0
    for way, w, t0, t1 in ways:
        line = [np.array(way[0])]
        for a, b in zip(way[:-1], way[1:]):
            line += list(jagged(a, b, 0.085, 0.022))[1:]
        line = np.array(line)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        n = max(1, int(round(s[-1] / 0.24)))
        for i in range(n):
            sel = np.nonzero((s >= s[-1] * i / n - 1e-9) & (s <= s[-1] * (i + 1) / n + 1e-9))[0]
            sel = np.arange(max(sel[0] - 1, 0), sel[-1] + 1) if len(sel) else sel
            if len(sel) < 2:
                continue
            f = s[sel] / s[-1]
            wide = w * (1.0 - 0.75 * f ** 1.6) * (0.75 + 0.5 * np.abs(noise(s[sel] * 9.0, k, 0, 31)))
            k += 1
            out.append(Crack("Crack_%03d" % k, None, line[sel], wide, t0 + (t1 - t0) * (i / n) ** 1.15))
    return out


def seams(P):
    """The lines along which the road's pieces will part: they show as cracks before they open."""
    road = [p for p in P if p.kind == "road" and not p.stays]
    key = lambda q: (round(q[0], 5), round(q[1], 5))
    own = {}
    for p in P:
        if p.kind == "road":
            for q in p.poly:
                own.setdefault(key(q), set()).add(p.name)
    out, k = [], 0
    seen = set()
    for p in road:
        n = len(p.poly)
        run, who = [], None
        rows = []
        for i in range(n + 1):
            q = p.poly[i % n]
            o = own[key(q)] - {p.name}
            w = who if who in o else (sorted(o)[0] if o else None)
            if w is None or w != who:
                if len(run) > 3 and who:
                    rows.append((who, run))
                run = run[-1:] if w else []
                who = w
            if w:
                run.append(q)
        if len(run) > 3 and who:
            rows.append((who, run))
        for w, line in rows:
            if (w, p.name) in seen:
                continue
            seen.add((p.name, w))
            line = np.array(line)
            s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
            m = max(1, int(round(s[-1] / 0.45)))
            for i in range(m):
                sel = np.nonzero((s >= s[-1] * i / m - 1e-9) & (s <= s[-1] * (i + 1) / m + 1e-9))[0]
                sel = np.arange(max(sel[0] - 1, 0), sel[-1] + 1) if len(sel) else sel
                if len(sel) < 2:
                    continue
                c = line[sel].mean(0)
                d = float(np.hypot(*(c - MID)))
                if c[1] > 17.6 or rng.random() < 0.18 + 0.03 * d:            # nobody sees the far ones
                    continue
                k += 1
                out.append(Crack("Seam_%03d" % k, p.name, line[sel], np.full(len(sel), 0.0065), min(0.04 + 0.105 * d + rng.uniform(-0.03, 0.05), 1.15)))
    return out


# ------------------------------------------------------------------ the motion
def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def sink(t):
    """How far the middle has sunk, 0..1: three lurches between 1.2 and 2.4 s, then a held breath."""
    return 0.16 * ease((t - 1.20) / 0.16) + 0.27 * ease((t - 1.52) / 0.24) + 0.57 * ease((t - 1.98) / 0.40)


def bowl(p):
    r = np.hypot(p[..., 0] - MID[0], (p[..., 1] - MID[1]) * 0.86) / SAG_R
    return np.clip(1 - r * r, 0, None) ** 1.7


def plane(p):
    """The rigid motion that fits the bowl over a piece: depth at its middle, and its slope (for a full sink)."""
    q = p.poly if p.poly is not None else p.extra["at"]
    c = p.q
    w = -SAG * bowl(q)
    A = np.column_stack([q - c, np.ones(len(q))])
    s, *_ = np.linalg.lstsq(A, w, rcond=None)
    return float(s[2]), np.array([s[0], s[1]])


def rot(axis, a):
    return Matrix.Rotation(a, 4, Vector((axis[0], axis[1], 0.0) if len(axis) == 2 else axis))


def leave(p):
    """When a piece loses its support."""
    d = p.q - MID
    r = math.hypot(d[0], d[1] * (0.72 if d[1] > 0 else 1.0))
    t = T0 + 0.235 * r ** 1.18
    if p.q[0] > XR:                                              # the footway holds longer: the lamp stands in it
        t += 0.95 + 0.10 * max(0.0, 2.2 - abs(p.q[1] - LAMP[1]))
    if p.q[0] < XL:
        t += 0.25
    if p.kind == "slab":
        t += rng.uniform(-0.10, 0.22)
    if p.kind == "kerb":
        t += rng.uniform(-0.05, 0.20)
    return t + rng.uniform(-0.07, 0.07)


def motion(p, N):
    """The piece's way, frame by frame: a 4 x 4 matrix that takes its place at rest to its place then."""
    out = []
    if p.stays:
        # what stays, stays; only its lip gives a little
        return [Matrix.Identity(4)] * N
    dz, slope = plane(p)
    q = Vector((p.q[0], p.q[1], 0.0))
    own = rng.gauss(0, 0.010) if p.kind != "slab" else rng.gauss(0, 0.007)
    wob = (rng.gauss(0, 0.010), rng.gauss(0, 0.010))
    tip = 0.0
    if p.kind == "kerb":
        tip = -p.extra["side"] * rng.uniform(0.03, 0.17) * float(bowl(p.q) ** 0.6)      # towards the road: it leans over the channel
    tr = 1e9 if p.extra.get("lip") else leave(p)
    p.tr = tr
    d = p.q - MID
    r = float(np.hypot(*d))
    u = d / max(r, 1e-6)
    if p.kind == "kerb":                                         # a kerb stone rolls off its bed towards the road
        u = np.array([float(p.extra["side"]), 0.0]) * 0.9 + 0.44 * u
        u /= np.hypot(*u)
    ex = (p.poly - p.q) @ u
    r_out, r_in = float(ex.max()), float(-ex.min())
    axis = Vector((u[1], -u[0], 0.0))                           # u x z: the inner side goes down
    piv0 = Vector((p.q[0] + u[0] * r_out * 0.86, p.q[1] + u[1] * r_out * 0.86, (-0.10 if p.kind != "slab" else 0.06)))
    L = max(0.86 * r_out + r_in, 0.35)
    off = rng.uniform(0.35, 0.80) if r > 1.0 else rng.uniform(0.02, 0.12)
    th, om = 0.0, rng.uniform(0.15, 0.45)
    free = None
    spin = Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), rng.gauss(0, 0.35)))
    sub = 8
    dt = 1.0 / (FPS * sub)
    lip = p.extra.get("lip")
    lipk = rng.uniform(0.05, 0.13)
    for f in range(N):
        t = f / FPS
        k = float(sink(np.float64(t)))
        # a groan in the breath before it goes: a few millimetres
        more = 0.012 * float(ease((t - 2.45) / 0.35)) * float(bowl(p.q))
        a = Matrix.Translation(q + Vector((0, 0, dz * k + own * min(1.0, k * 1.3) * float(min(1.0, bowl(p.q) * 3)) - more)))
        a = a @ rot(Vector((slope[1] * k + wob[0] * k, -(slope[0] * k + wob[1] * k), 0)).normalized() if k > 1e-6 else Vector((1, 0, 0)),
                    math.hypot(slope[1] * k + wob[0] * k, slope[0] * k + wob[1] * k))
        if tip:
            a = a @ Matrix.Rotation(tip * k, 4, 'Y')
        a = a @ Matrix.Translation(-q)
        if lip:                                                   # a plate at the edge: it dips towards the hole when the rest has gone, and stays
            g = float(ease((t - 4.35 - 3.0 * lipk) / 0.45))
            g += 0.10 * math.sin(min(max(t - 4.9 - 3.0 * lipk, 0.0), 1.2) * 11.0) * math.exp(-5.0 * max(t - 4.9 - 3.0 * lipk, 0.0)) if t > 4.9 + 3.0 * lipk else 0.0
            ee = (p.poly - p.q) @ np.array([0.33, 0.94])
            pv = Vector((p.q[0] - 0.33 * float(-ee.min()), p.q[1] - 0.94 * float(-ee.min()), -0.1))
            a = Matrix.Translation(pv + Vector((0, 0, -0.02 * g))) @ rot(Vector((0.94, -0.33, 0)), -lipk * g) @ Matrix.Translation(-pv) @ a
        if t > tr:
            base = held if free is None and th > 0 else a
            if th == 0.0:
                held = a.copy()
            for _ in range(sub):
                if free is None:
                    om += 1.5 * G / L * math.cos(th) * dt
                    th += om * dt
                    if th > off:
                        X = Matrix.Translation(piv0) @ Matrix.Rotation(th, 4, axis) @ Matrix.Translation(-piv0) @ held
                        c = X @ q
                        w = axis * om
                        free = [X, c, w.cross(c - piv0), w + spin, 0.0]
                else:
                    free[4] += dt
            if free is None:
                a = Matrix.Translation(piv0) @ Matrix.Rotation(th, 4, axis) @ Matrix.Translation(-piv0) @ held
            else:
                X, c, v, w, s = free
                pos = c + v * s + Vector((0, 0, -0.5 * G * s * s))
                a = Matrix.Translation(pos) @ Matrix.Rotation(w.length * s, 4, w.normalized()) @ Matrix.Translation(-c) @ X
        out.append(a)
    return out


def car_motion(N):
    """The car's middle at the ground: with the road while it sinks, then over the edge nose first, tail up, a little towards the middle."""
    p = Piece("Car", "car", None, 0)
    p.q = np.array(CAR)
    p.extra["at"] = np.array([(CAR[0] + a * 0.75, CAR[1] + b * 1.3) for a in (-1, 1) for b in (-1, 1)])
    dz, slope = plane(p)
    out = []
    th, om, s, v, gone = 0.0, 0.0, 0.0, 0.0, None
    dt = 1.0 / (FPS * 8)
    q = Vector((CAR[0], CAR[1], 0.0))
    t1 = 3.22                                                    # the ground under the nose goes
    for f in range(N):
        t = f / FPS
        k = float(sink(np.float64(t)))
        shake = 0.004 * math.sin(41 * t) * math.exp(-6 * abs(t - 2.02)) + 0.003 * math.sin(37 * t) * math.exp(-8 * abs(t - 1.55))
        a = Matrix.Translation(q + Vector((0, 0, dz * k + shake))) @ Matrix.Rotation(slope[1] * k, 4, 'X') @ Matrix.Rotation(-slope[0] * k, 4, 'Y') @ Matrix.Translation(-q)
        if t > t1:
            for _ in range(8):
                tt = t - t1
                edge = 1.35 - 2.75 * min(tt / 1.15, 1.0) ** 1.15            # where the road under it ends, along the car from its middle
                arm = -(edge - s)                                           # how far its weight is past that edge
                if gone is None:
                    om += (1.35 * G * max(arm + 0.55, 0.10) * math.cos(th) / 3.3 - 0.9 * om) * dt
                    th = min(th + om * dt, 1.32)
                    v += max(G * math.sin(th + abs(slope[1])) - 0.34 * G * math.cos(th), 0.0) * dt
                    s += v * dt
                    if arm > 1.05 or th > 1.25:
                        gone = 0.0
                else:
                    gone += dt
            R = Matrix.Rotation(-th, 4, 'X')
            E = Vector((CAR[0], CAR[1] + edge if gone is None else CAR[1] + held_edge, dz * k * 0.7))
            if gone is None:
                held_edge = edge
                X = Matrix.Translation(E) @ R @ Matrix.Rotation(0.16 * ease(tt / 1.3), 4, 'Y') @ Matrix.Rotation(-0.10 * ease(tt / 1.3), 4, 'Z') @ Matrix.Translation(Vector((-CAR[0], -(CAR[1] + edge) + s, 0)))
                last = (X.copy(), om, v, th)
            else:
                X0, o0, v0, th0 = last
                c = X0 @ q
                dirn = Vector((0, math.cos(th0), -math.sin(th0)))
                pos = c + dirn * v0 * gone + Vector((0, 0, -0.5 * G * gone * gone))
                X = Matrix.Translation(pos) @ Matrix.Rotation(-o0 * 0.8 * gone, 4, 'X') @ Matrix.Translation(-c) @ X0
            a = X
        out.append(a)
    return out


def lamp_motion(N):
    """The column leans as its foot gives, hangs on for a moment, and goes over into the hole after everything else."""
    base = Vector((LAMP[0], LAMP[1], -0.55))
    way = Vector((-0.93, 0.36, 0.0)).normalized()
    axis = Vector((0, 0, 1)).cross(way)
    keys = [(0.0, 0.0), (1.2, 0.0), (1.38, 0.5), (1.55, 0.45), (1.8, 1.4), (2.0, 1.3), (2.4, 3.1), (2.55, 2.75), (2.8, 2.9), (3.4, 3.4), (3.9, 4.6), (4.15, 4.3), (4.5, 6.2), (4.8, 9.0), (5.1, 14.5), (5.35, 23.0), (5.6, 37.0),
            (5.8, 53.0), (6.0, 73.0), (6.2, 94.0), (6.5, 125.0), (8.0, 230.0)]
    T, A = zip(*keys)
    # a smooth curve through the keys
    A = np.radians(A)
    m = np.gradient(A, T)
    out = []
    for f in range(N):
        t = f / FPS
        i = min(max(int(np.searchsorted(T, t, side="right")) - 1, 0), len(T) - 2)
        h = T[i + 1] - T[i]
        x = min((t - T[i]) / h, 1.0)
        a = (2 * x ** 3 - 3 * x ** 2 + 1) * A[i] + (x ** 3 - 2 * x ** 2 + x) * h * m[i] + (-2 * x ** 3 + 3 * x ** 2) * A[i + 1] + (x ** 3 - x ** 2) * h * m[i + 1]
        s = max(t - 5.18, 0.0)
        drop = Vector((-0.55 * s, 0.25 * s, -0.42 * G * s * s))
        out.append(Matrix.Translation(base + drop) @ Matrix.Rotation(a, 4, axis) @ Matrix.Translation(-base))
    return out


# ------------------------------------------------------------------ all of it
def build():
    P = plan()
    refine(P)
    M = Mesh()
    N = int(SECONDS * FPS) + 1
    bones, ways = [("Root", Vector((0, 0, 0)))], {"Root": [Matrix.Identity(4)] * N}
    for p in P:
        bones.append((p.name, Vector((p.q[0], p.q[1], 0.0))))
        ways[p.name] = motion(p, N)
        (block if p.kind in ("kerb", "slab") else solid)(M, p, p.name)
    under = {p.name: p for p in P}
    hide = Matrix.Translation(Vector((0, 0, -0.12)))
    n = 0
    for c in runners(None) + seams(P):
        on = c.on
        if on is None:                                            # which piece it lies on
            mid = np.asarray(c.pts)[len(c.pts) // 2]
            on = next((p.name for p in P if p.kind == "road" and inside(p.poly, mid)), "Stay_Road")
        bones.append((c.name, Vector((float(c.pts[0][0]), float(c.pts[0][1]), 0.0))))
        end = getattr(under[on], "tr", 1e9)
        ways[c.name] = [ways[on][f] @ (hide if (f / FPS < c.t or f / FPS > min(end, 1e8) + 0.05) else Matrix.Identity(4)) for f in range(N)]
        sliver(M, c, c.name, road_z)
        n += 1
    rubble(M, next(p for p in P if p.name == "Stay_LawnL"), 260, lambda x, y: x > 54.9 and 10.0 < y < 23.0)
    # what runs under the road: a cast-iron main that breaks at the bank, and cables that hang from bank to bank
    pipe = [(54.6, 12.85, -0.92), (56.0, 12.78, -0.93), (57.1, 12.72, -0.96), (58.05, 12.66, -1.0)]
    tube(M, pipe, 0.095, IRON, "Stay_LawnL", 18, 1.0)
    tube(M, [(56.55, 12.755, -0.945), (56.70, 12.745, -0.948)], 0.135, IRON, "Stay_LawnL", 18, 1.0)      # the collar of a joint
    for i, (a, b, sag, r) in enumerate((((55.6, 14.2, -0.62), (61.3, 8.35, -0.60), 1.9, 0.021), ((55.5, 14.6, -0.66), (62.6, 7.75, -0.66), 2.7, 0.027), ((55.4, 15.1, -0.60), (60.4, 8.75, -0.55), 1.3, 0.013),
                                        ((56.0, 13.3, -0.70), (56.9, 12.9, -5.2), 0.0, 0.021), ((55.3, 17.3, -0.60), (56.6, 17.0, -4.4), 0.0, 0.016), ((55.3, 17.6, -0.55), (56.2, 17.9, -3.1), 0.0, 0.013))):
        q = []
        for k in range(29):
            x = k / 28
            if sag:
                z = a[2] + (b[2] - a[2]) * x - sag * 4 * x * (1 - x)
                q.append((a[0] + (b[0] - a[0]) * x + 0.05 * math.sin(9 * x + i), a[1] + (b[1] - a[1]) * x, z))
            else:                                                 # out over the edge and straight down
                q.append((a[0] + (b[0] - a[0]) * (1 - (1 - x) ** 3) + 0.03 * math.sin(7 * x + i), a[1] + (b[1] - a[1]) * x, a[2] + (b[2] - a[2]) * x ** 1.6))
        tube(M, q, r, CABLE, "Stay_LawnL", 8, 1.0)
    for name, at, way in (("Car", CAR, car_motion(N)), ("Lamp", LAMP, lamp_motion(N))):
        bones.append((name, Vector((at[0], at[1], 0.0))))
        ways[name] = way
    return P, M, bones, ways, N, n


def to_blender(M, bones, ways, N, name="SK_C_Road", clip="AS_C_RoadFall", mats=MATS, scaled=False):
    """Mesh, skeleton and clip as Blender objects. scaled: the bones' ways change their size too (td_collapse_dust.py's clouds)."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    # in centimetres, unit scale 0.01: from a file in metres Unreal gives the skeleton's root a scale of 100, but not the clip's root,
    # and the whole mesh shrinks to a hundredth as soon as the clip poses it
    U = 100.0
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1.0 / U
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    sc.frame_start, sc.frame_end = 0, N - 1
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(M.v, float) * U).tolist(), [], M.f)
    for n in mats:
        me.materials.append(bpy.data.materials.new(n))
    me.polygons.foreach_set("material_index", M.m)
    me.polygons.foreach_set("use_smooth", [True] * len(M.f))
    loops = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.asarray(M.uv, np.float32)[loops].ravel())
    ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    c = np.ones((len(loops), 4), np.float32)
    c[:, :3] = np.asarray(M.c, np.float32)[loops]
    ca.data.foreach_set("color", c.ravel())
    me.normals_split_custom_set_from_vertices([Vector(k) for k in M.n])
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    groups = {}
    for i, b in enumerate(M.bone):
        groups.setdefault(b, []).append(i)
    for b, ids in groups.items():
        ob.vertex_groups.new(name=b).add(ids, 1.0, 'REPLACE')
    arm = bpy.data.armatures.new("Armature")
    rig = bpy.data.objects.new("Armature", arm)
    sc.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for b, at in bones:
        e = arm.edit_bones.new(b)
        e.head, e.tail, e.roll = at * U, at * U + Vector((0, 12.0, 0)), 0.0
        if b != "Root":
            e.parent = arm.edit_bones["Root"]
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.parent = rig
    ob.modifiers.new("Armature", 'ARMATURE').object = rig
    act = bpy.data.actions.new(clip)
    slot = act.slots.new(id_type='OBJECT', name="Armature")
    bag = act.layers.new("Layer").strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
    fr = np.arange(N, dtype=np.float32)
    for b, at in bones:
        rig.pose.bones[b].rotation_mode = 'QUATERNION'
        L, Q, S, prev = np.zeros((N, 3)), np.zeros((N, 4)), np.ones((N, 3)), None
        for f, m in enumerate(ways[b]):
            w = m @ Matrix.Translation(at)
            q = w.to_quaternion()
            if prev is not None and prev.dot(q) < 0:
                q.negate()
            prev = q
            L[f], Q[f] = (w.translation - at) * U, q
            if scaled:
                S[f] = w.to_scale()
        for path, A in (("location", L), ("rotation_quaternion", Q)) + ((("scale", S),) if scaled else ()):
            for i in range(A.shape[1]):
                fc = bag.fcurves.new('pose.bones["%s"].%s' % (b, path), index=i)
                fc.keyframe_points.add(N)
                co = np.empty(2 * N, np.float32)
                co[0::2], co[1::2] = fr, A[:, i]
                fc.keyframe_points.foreach_set("co", co)
                fc.keyframe_points.foreach_set("interpolation", [1] * N)
                fc.update()
    rig.animation_data_create()
    rig.animation_data.action = act
    rig.animation_data.action_slot = slot
    return ob, rig


def export(ob, rig, path):
    bpy.context.scene.frame_set(0)
    for o in bpy.context.scene.objects:
        o.select_set(o in (ob, rig))
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH', 'ARMATURE'}, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE',
                             use_tspace=False, colors_type='LINEAR', add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', bake_anim=True, bake_anim_use_all_actions=False,
                             bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0, armature_nodetype='NULL')
    return os.path.getsize(path)


def main():
    P, M, bones, ways, N, cracks = build()
    kinds = {}
    for p in P:
        kinds[p.kind + ("/stays" if p.stays else "")] = kinds.get(p.kind + ("/stays" if p.stays else ""), 0) + 1
    info = {"pieces": kinds, "cracks": cracks, "bones": len(bones), "tris": len(M.f), "verts": len(M.v), "frames": N}
    if "--dry" in ARGS:
        print("@@JSON@@" + json.dumps(info))
        return P, M, bones, ways, N
    os.makedirs(OUT, exist_ok=True)
    ob, rig = to_blender(M, bones, ways, N)
    if "--blend" in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=ARGS[ARGS.index("--blend") + 1])
    info["fbx"] = export(ob, rig, os.path.join(OUT, "SK_C_Road.fbx"))
    first = min(p.tr for p in P if hasattr(p, "tr") and p.tr < 1e8)
    lay = {"note": "The road of the cutscene, Unreal cm: where the car and the lamp stand (their bones are Car and Lamp), written by blender/td_collapse_road.py",
           "car": [100 * CAR[0], -100 * CAR[1], 0.0], "lamp": [100 * LAMP[0], -100 * LAMP[1], 100 * UP], "middle": [100 * MID[0], -100 * MID[1]], "seconds": SECONDS, "goes_at": round(first, 2)}
    with open(os.path.join(OUT, "TD_Collapse_Road.json"), "w") as fh:
        json.dump(lay, fh, indent=1)
    print("@@JSON@@" + json.dumps(info))


if __name__ == "__main__":
    main()
