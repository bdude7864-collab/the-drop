# ==========================================================================
#  THE DROP  -  the ground around the hole (Blender 5.3)
#  blender -b --factory-startup -P blender/td_rim_ground.py
#
#  Replaces three things of the city kit round the hole, all in world space (origin 0, metres):
#    SM_Rim_GroundFar     the city's ground plane, river walls and bridge, with a window for the estate
#    SM_Rim_Edge_00..07   the broken band at the rim: plates of asphalt, path and turf that have dropped 5 to 60 cm
#                         and tip towards the hole, the cracks between them with real depth, and what is bound together
#                         in section over the hole (wearing course, binder course, sub-base; turf; slab)
#    SM_Hole_Crust_0..7   the soil under that, hollowed out from below as far as the wall of the hole; export/hole, brought in
#                         by unreal/Python/td_ue_hole.py and drawn with the wall's own material
#    SM_Rim_Estate_00..   the rest of the estate's ground: car park, service roads, grass, concrete paths
#    SM_Rim_Slabs         the city's pavements without the piece in front of the hole
#    SM_Rim_Paving        that piece: single 600 mm slabs, sunk, tipped, rocking, cracked
#    SM_Rim_Paint         bay lines and hatching, laid on the plates and broken with them
#  and writes export/rim/TD_Rim_Layout.json: kerb stones, fences, loose slabs and rubble (Unreal cm), the grass areas,
#  tree spots, and the rope site for mission 1.2.
#
#  blender -b --factory-startup -P blender/td_rim_ground.py -- crust       only the eight edges and the soil under them
#
#  How: one constrained Delaunay triangulation of the estate in plan. Region outlines, crack ribbons and the ragged
#  rim are constraints; what the cracks cut loose is found by flood fill and moved as one rigid plate.
#  Uses rim_points(), ring heights and the pavement plan of td_city_lowbank.py (read from its source, never run).
# ==========================================================================
import bpy
import functools
import hashlib
import heapq
import json
import math
import os
import random
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "rim")
HOLE_OUT = os.path.join(ROOT, "export", "hole")
SEED = 2210


def lowbank():
    path = os.path.join(ROOT, "blender", "td_city_lowbank.py")
    src = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    ns = {"__name__": "td_city_lowbank_lib", "__file__": path}
    exec(compile(src[:src.rindex("\nmain()")], path, "exec"), ns)
    return ns


LB = lowbank()
CX, CY, SQUARE, HINGE_Y = LB["HOLE_CX"], LB["HOLE_CY"], LB["SQUARE"], LB["HINGE_Y"]
X0, X1, Y0, Y1 = -23.0, 129.0, -11.0, 88.0            # the window in the city's ground that this file fills

# ------------------------------------------------------------------ noise
def _hash(i, seed):
    v = np.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return v - np.floor(v)


def noise1(s, lam, seed, period=None):
    """Smooth value noise along a line, -1..1; period closes it into a loop."""
    n = None
    if period:
        n = max(2, int(round(period / lam)))
        lam = period / n
    t = np.asarray(s, float) / lam
    i = np.floor(t)
    f = t - i
    f = f * f * (3 - 2 * f)
    j = i + 1
    if n:
        i, j = np.mod(i, n), np.mod(j, n)
    return 2 * (_hash(i, seed) * (1 - f) + _hash(j, seed) * f) - 1


def noise2(x, y, seed):
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    h = lambda i, j: (lambda v: v - np.floor(v))(np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453)
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    top = a + (b - a) * u
    return 2 * (top + ((c + (d - c) * u) - top) * v) - 1


def fbm2(x, y, seed, octaves=3):
    t, a = 0.0, 1.0
    for o in range(octaves):
        t = t + a * noise2(x * 2 ** o, y * 2 ** o, seed + o)
        a *= 0.5
    return t


# ------------------------------------------------------------------ the rim: u along it, v outward from it
RIM = LB["rim_points"]()
RTH = np.array([t for t, _ in RIM] + [RIM[0][0] + 2 * math.pi])
RX = np.array([p.x for _, p in RIM] + [RIM[0][1].x])
RY = np.array([p.y for _, p in RIM] + [RIM[0][1].y])
RU = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(RX), np.diff(RY)))])
U = float(RU[-1])


def at(u, v):
    """World (x, y) of the point v metres outward from the rim (along its ray) at arc length u."""
    u = np.mod(u, U)
    th = np.interp(u, RU, RTH)
    return np.interp(u, RU, RX) + v * np.cos(th), np.interp(u, RU, RY) + v * np.sin(th)


def uv_of(x, y):
    """The inverse: arc length and outward distance of a point."""
    th = np.arctan2(y - CY, x - CX)
    th = np.where(th < RTH[0], th + 2 * math.pi, th)
    i = np.clip(np.searchsorted(RTH, th, side="right") - 1, 0, len(RTH) - 2)
    ax, ay, bx, by = RX[i] - CX, RY[i] - CY, RX[i + 1] - CX, RY[i + 1] - CY
    c, s = np.cos(th), np.sin(th)
    ex, ey = bx - ax, by - ay
    det = c * -ey + s * ex
    r = (ax * -ey + ay * ex) / np.where(np.abs(det) < 1e-9, 1e-9, det)
    k = np.clip((th - RTH[i]) / np.maximum(RTH[i + 1] - RTH[i], 1e-9), 0, 1)
    return RU[i] + k * (RU[i + 1] - RU[i]), np.hypot(x - CX, y - CY) - r, r


def u_at(px, py):
    return float(uv_of(np.array([px]), np.array([py]))[0][0])


def block_edge(side, y):
    """Where the ground tore between the sunken block and what stayed up: x of the crack on its west (-1) and east (1) side."""
    y = np.asarray(y, float)
    return (68.45 if side < 0 else 90.15) + 0.16 * noise1(y, 1.9, 400 + side) + 0.05 * noise1(y, 0.5, 410 + side) + side * 0.10 * (y / 6.0)


def base_z(x, y):
    """The city's own ground height (ring_grid of td_city_lowbank.py): the street sags up to 22 cm towards the hole."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    _, v, r = uv_of(x, y)
    th = np.arctan2(y - CY, x - CX)
    outer = SQUARE / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th)))
    f = np.clip(v / np.maximum(outer - r, 1e-6), 0.0, 1.0)
    kf = (np.arange(7) / 6.0) ** 1.6
    t = np.clip(kf / 0.35, 0, 1)
    kz = -0.22 * (1 - t * t * (3 - 2 * t))
    kz[0] = -0.18
    z = np.interp(f, kf, kz)
    hang = (x >= block_edge(-1, y)) & (x <= block_edge(1, y)) & (y >= -0.5) & (y <= HINGE_Y + 0.6)
    return np.where(hang, np.minimum(z, -np.maximum(y, 0) * math.tan(math.radians(10.0)) - 0.08), z)


# the hanging block stands on the rim here: no plates under it
UW0, UW1 = u_at(68.1, 6.29), u_at(90.5, 6.6)
# mission 1.2: a level place and a clean lip for the ropes, on the service road west of the block
ROPE_U0, ROPE_U1 = u_at(59.6, 9.9), u_at(65.3, 7.1)


def in_rope(u, pad=0.0):
    return (np.mod(u, U) > ROPE_U0 - pad) & (np.mod(u, U) < ROPE_U1 + pad)


def in_front(u, pad=0.0):
    u = np.mod(u, U)
    return (u > UW0 - pad) & (u < UW1 + pad)


# ------------------------------------------------------------------ the estate in plan
ROAD, GRASS, PATH, SOIL = 0, 1, 2, 3
MATS = {ROAD: "M_Rim_Asphalt", GRASS: "M_Rim_Grass", PATH: "M_Rim_Path", SOIL: "M_Rim_Soil"}
LIFT = {ROAD: 0.0, GRASS: 0.09, PATH: 0.075, SOIL: 0.02}


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# painted in this order, later ones on top
REGIONS = [
    (GRASS, rect(-23.0, 118.0, 0.0, 88.0)),
    (PATH, rect(-4.0, 57.0, 13.8, 15.5)),             # along the backs of the southern blocks
    (PATH, rect(26.0, 27.8, 0.0, 13.8)),              # from the road between the blocks
    (PATH, rect(26.0, 27.8, 15.5, 33.7)),             # to the car park
    (PATH, rect(104.0, 105.8, 0.0, 64.6)),            # the east side: it runs into the hole and out again
    (PATH, rect(-4.0, 112.0, 72.2, 74.0)),            # along the northern blocks
    (PATH, rect(64.0, 65.8, 70.0, 72.2)),
    (PATH, rect(-9.4, -7.6, 33.7, 64.6)),             # the western block
    (PATH, rect(26.0, 27.8, 70.0, 75.4)),             # the bin store
    (PATH, rect(18.0, 26.0, 70.0, 75.2)),
    (ROAD, rect(-2.6, 15.2, 16.4, 33.7)),             # garage court
    (ROAD, rect(15.2, 23.2, 24.3, 64.6)),             # the car park's first aisle, up to the service road
    (ROAD, rect(10.2, 62.0, 33.7, 57.3)),             # the car park: its eastern half is in the hole
    (ROAD, rect(-23.0, 108.0, 64.6, 70.0)),           # service road along the northern blocks
    (ROAD, rect(58.2, 63.8, 0.0, 20.0)),              # service road from Halloran Road between the blocks: gone at the rim
    (ROAD, rect(-8.3, -2.6, 16.6, 33.5)),             # under the lock-up garages (td_rim_estate.py)
    (ROAD, rect(-23.0, 129.0, -11.0, 0.0)),           # Halloran Road and what lies under its pavement
    (ROAD, rect(118.0, 129.0, -11.0, 88.0)),          # the eastern street
]


def inside(poly, x, y):
    hit = np.zeros(np.shape(x), bool)
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        cross = (ay > y) != (by > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            hit ^= cross & (x < (bx - ax) * (y - ay) / (by - ay if by != ay else 1e-12) + ax)
    return hit


def region_at(x, y):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    out = np.full(x.shape, GRASS)
    for kind, poly in REGIONS:
        out[inside(poly, x, y)] = kind
    return out


# trodden lines over the grass where the paths don't go (points, half width)
DESIRE = [([(27.8, 15.6), (31.5, 24.0), (34.2, 33.6)], 0.45), ([(20.0, 0.2), (22.5, 7.0), (26.0, 13.0)], 0.4),
          ([(54.4, 0.3), (55.2, 7.5), (56.4, 14.0)], 0.5), ([(90.2, 0.3), (97.5, 4.6), (104.2, 11.5)], 0.45),
          ([(105.8, 47.0), (111.0, 56.0), (117.6, 60.5)], 0.45), ([(65.0, 64.4), (60.5, 60.6), (56.0, 57.4)], 0.4),
          ([(-9.0, 33.6), (-5.5, 24.0), (-3.5, 15.6)], 0.4), ([(88.5, 70.2), (93.0, 72.2)], 0.4),
          ([(41.0, 15.6), (40.0, 24.0), (43.5, 33.6)], 0.4), ([(105.9, 12.0), (111.5, 9.0), (117.8, 3.0)], 0.4)]
TREE_SPOTS = [(30.6, 8.4, 1.0), (31.4, 27.0, 1.1), (47.5, 24.5, 1.3), (50.6, 18.8, 0.9), (0.8, 60.2, 1.2), (-15.5, 58.5, 1.1), (-15.0, 26.0, 1.2),
              (112.4, 8.2, 1.2), (113.2, 24.8, 1.0), (112.6, 47.6, 1.25), (100.8, 57.8, 1.1), (62.0, 79.1, 1.2), (74.5, 81.2, 1.3),
              (84.6, 77.0, 1.0), (98.6, 8.2, 1.0)]


SWING = (107.6, 35.2)                                     # the play area's swings: their ground went from under them
MUD = [(109.6, 35.6, 2.3), (111.4, 33.4, 1.2)]


def seg_dist(x, y, pts):
    d = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * ex, y - ay - t * ey))
    return d


def mud_at(x, y, v):
    """0..1: how far the grass is trodden to mud: desire lines, tree pits, path edges, the crowd's side of the edge."""
    n = fbm2(x / 0.7, y / 0.7, 31)
    m = np.zeros(np.shape(x))
    for pts, w in DESIRE:
        m = np.maximum(m, np.clip(1.25 - seg_dist(x, y, pts) / (w * (1.25 + 0.35 * n)), 0, 1))
    for tx, ty, r in TREE_SPOTS + MUD:
        m = np.maximum(m, np.clip(1.6 - np.hypot(x - tx, y - ty) / (r * (0.85 + 0.2 * n)), 0, 1))
    m = np.maximum(m, np.clip(0.95 - v / (3.2 + 1.4 * n), 0, 1))
    return np.clip(m + 0.22 * np.clip(fbm2(x / 3.1, y / 3.1, 77) - 0.25, 0, 1), 0, 1)


# ------------------------------------------------------------------ cracks
class Plan:
    def __init__(self):
        self.p, self.w = [], []              # input points and the crack width at each (0: no crack)
        self.faces, self.kind = [], []

    def add(self, pts, widths=None):
        i0 = len(self.p)
        self.p.extend((float(x), float(y)) for x, y in pts)
        self.w.extend([0.0] * len(pts) if widths is None else [float(w) for w in widths])
        return list(range(i0, i0 + len(pts)))

    def face(self, pts, kind, widths=None):
        self.faces.append(self.add(pts, widths))
        self.kind.append(kind)

    def ribbon(self, x, y, w, seed, rough=0.012):
        """A crack along the polyline (x, y), w wide: both lips ragged, a little different from each other."""
        x, y, w = np.asarray(x, float), np.asarray(y, float), np.asarray(w, float)
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        tx, ty = np.gradient(x, s), np.gradient(y, s)
        k = np.maximum(np.hypot(tx, ty), 1e-9)
        nx, ny = -ty / k, tx / k
        a = w / 2 * (1 + 0.45 * noise1(s, 0.31, seed)) + np.minimum(rough, w * 0.3) * noise1(s, 0.09, seed + 1)
        b = w / 2 * (1 + 0.45 * noise1(s, 0.27, seed + 2)) + np.minimum(rough, w * 0.3) * noise1(s, 0.08, seed + 3)
        a, b = np.maximum(a, 0.0015), np.maximum(b, 0.0015)
        left = list(zip(x + nx * a, y + ny * a))
        right = list(zip(x - nx * b, y - ny * b))
        self.face(right + left[::-1], "crack", list(w) + list(w[::-1]))


def ring_v(k, u):
    """Outward distance of the k-th crack ring: they wander, and come close to the edge here and there."""
    small = 0.075 * noise1(u, 0.62, 40 + k, U) + 0.028 * noise1(u, 0.19, 50 + k, U)
    away = np.abs(np.mod(u, U) - (ROPE_U0 + ROPE_U1) / 2)
    if k == 0:                                            # the rim itself: ragged, mostly hanging over
        r = -0.38 + 0.42 * noise1(u, 3.4, 1, U) + 0.17 * noise1(u, 0.95, 2, U) + 0.06 * noise1(u, 0.33, 3, U) + 0.025 * noise1(u, 0.12, 4, U)
        calm = -0.22 + 0.05 * noise1(u, 1.4, 5, U) + 0.02 * noise1(u, 0.25, 6, U)
        r = calm + (r - calm) * np.clip((away - 1.9) / 1.2, 0, 1)
        return np.where(in_front(u, -0.2), -0.02, np.clip(r, -1.15, 0.42))
    if k == 1:
        r = 2.0 + 0.75 * noise1(u, 9.0, 11, U) + 0.3 * noise1(u, 2.4, 12, U)
        return 1.25 + (r - 1.25) * np.clip((away - 3.0) / 2.0, 0, 1) + small
    if k == 2:
        r = 4.5 + 0.9 * noise1(u, 13.0, 13, U) + 0.4 * noise1(u, 3.3, 14, U)
        return 6.1 + (r - 6.1) * np.clip((away - 3.4) / 2.0, 0, 1) + small
    return 7.9 + 1.2 * noise1(u, 17.0, 15, U) + 0.45 * noise1(u, 4.1, 16, U) + small


def ring_w(k, u):
    base = {1: 0.10, 2: 0.055, 3: 0.028}[k]
    w = base * (1.0 + 0.75 * noise1(u, 5.1, 60 + k, U) + 0.35 * noise1(u, 1.6, 63 + k, U))
    if k == 1:
        w = w + 0.17 * np.clip(noise1(u, 7.0, 71, U) - 0.25, 0, 1)
    lo, hi = {1: (0.022, 0.30), 2: (0.012, 0.16), 3: (0.007, 0.07)}[k]
    w = np.clip(w, lo, hi)
    return np.where(in_rope(u, 0.8), np.minimum(w, {1: 0.018, 2: 0.022, 3: 0.02}[k]), w)


def build_plan(rng):
    P = Plan()
    span = np.arange(UW1 + 0.15, UW0 - 0.15 + U, 0.06)             # everything but the hanging block's front
    uu = np.arange(0.0, U, 0.055)
    hx, hy = at(uu, ring_v(0, uu))
    P.face(list(zip(hx, hy)), "hole")
    for i, (kind, poly) in enumerate(REGIONS):
        pts = []
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / 0.9))
            pts += [(ax + (bx - ax) * j / n, ay + (by - ay) * j / n) for j in range(n)]
        P.face(pts, ("region", i))
    # ring cracks 1 to 3, cut into pieces that overlap a little
    for k in (1, 2, 3):
        s = np.arange(span[0], span[-1], 0.06 if k < 3 else 0.085)
        for a in range(0, len(s) - 1, 60):
            q = s[a:a + 62]
            if len(q) >= 3:
                x, y = at(q, ring_v(k, q))
                P.ribbon(x, y, ring_w(k, q), 100 * k + a)
    # cracks across, between the rings: they cut the plates
    joints = {}
    gaps = {0: (2.4, 5.4), 1: (3.2, 8.0), 2: (5.5, 13.0)}
    for k in (0, 1, 2):
        cuts, c = [], span[0] + 0.02
        while c < span[-1] - 1.4:
            cuts.append(c)
            c += rng.uniform(*gaps[k])
        cuts.append(span[-1] - 0.02)
        # leave the rope site whole: one plate to stand on, one lip
        cuts = [c for c in cuts if not (k < 2 and ROPE_U0 + 0.3 < c % U < ROPE_U1 - 0.3)]
        joints[k] = cuts
        for c in cuts:
            lo = float(ring_v(k, np.array([c]))[0]) - (0.0 if k else 0.35)
            hi = float(ring_v(k + 1, np.array([c]))[0])
            n = max(6, int((hi - lo) / 0.06))
            t = np.linspace(-0.015, 1.015, n)
            sd = 17 * len(P.faces)
            du = rng.uniform(-0.55, 0.55) * (hi - lo) * (t - 0.5) + 0.16 * noise1(t * (hi - lo), 0.8, 900 + sd) + 0.05 * noise1(t * (hi - lo), 0.21, 901 + sd)
            if c in (cuts[0], cuts[-1]):
                du = du * 0.15
            x, y = at(c + du, lo + (hi - lo) * t)
            w0 = rng.uniform(*{0: (0.03, 0.12), 1: (0.012, 0.07), 2: (0.007, 0.03)}[k])
            if ROPE_U0 - 1.0 < c % U < ROPE_U1 + 1.0:
                w0 = min(w0, 0.018)
            P.ribbon(x, y, w0 * (1.25 - 0.55 * t), 5000 + len(P.faces))
    # down both sides of the hanging block: it took the ground it stands on with it
    for side in (-1, 1):
        y = np.arange(-0.35, HINGE_Y + 0.75, 0.06)
        P.ribbon(block_edge(side, y), y, 0.012 + 0.085 * np.clip((y + 0.3) / 6.0, 0, 1) ** 0.8, 8000 + side, 0.010)
    # tension cracks further out: arcs that open and close again, nothing has moved yet
    for k in range(17):
        c, L, v0, wmax = rng.uniform(span[0], span[-1]), rng.uniform(5.0, 17.0), rng.uniform(10.0, 14.5), rng.uniform(0.006, 0.026)
        q = np.arange(c - L / 2, c + L / 2, 0.09)
        t = (q - q[0]) / (q[-1] - q[0])
        sd = int(c * 10)
        v = v0 + 0.8 * noise1(q, 6.0, sd) + 0.25 * noise1(q, 1.5, sd + 1) + 0.05 * noise1(q, 0.4, sd + 2)
        x, y = at(q, v)
        P.ribbon(x, y, wmax * np.sin(np.pi * np.clip(t, 0.002, 0.998)) ** 0.6 + 0.002, sd * 3, 0.006)
    # in front of the hanging block, across Halloran Road: long and thin, wheels run over them
    for (xa, xb, y0, wmax, sd) in ((55.0, 99.0, -4.35, 0.03, 1), (63.0, 108.0, -6.3, 0.017, 2), (48.0, 76.0, -8.6, 0.011, 3), (71.0, 92.0, -3.55, 0.022, 4)):
        q = np.arange(xa, xb, 0.09)
        t = (q - xa) / (xb - xa)
        y = y0 - 1.1 * (2 * t - 1) ** 2 * (1 if y0 > -5 else 0.6) + 0.35 * noise1(q, 5.2, 700 + sd) + 0.12 * noise1(q, 1.3, 710 + sd) + 0.03 * noise1(q, 0.35, 720 + sd)
        P.ribbon(q, y, wmax * np.sin(np.pi * np.clip(t, 0.002, 0.998)) ** 0.5 * (1 + 0.5 * noise1(q, 2.2, 730 + sd)) + 0.002, 740 + sd, 0.006)
    # points that carry the sag of the street, and a finer net where the grass is trodden
    gx, gy = np.meshgrid(np.arange(X0 + 1.0, X1, 1.1), np.arange(Y0 + 0.6, Y1, 1.1))
    gx, gy = gx.ravel(), gy.ravel()
    gx, gy = gx + 0.3 * noise2(gx * 3.1, gy * 3.1, 5), gy + 0.3 * noise2(gx * 2.7, gy * 2.7, 6)
    _, v, _ = uv_of(gx, gy)
    ok = (v > 0.3) & ((v < 19.0) | (region_at(gx, gy) == GRASS)) & (gx > X0 + 0.2) & (gx < X1 - 0.2) & (gy > Y0 + 0.2) & (gy < Y1 - 0.2)
    P.add(list(zip(gx[ok], gy[ok])))
    fx, fy = np.meshgrid(np.arange(X0 + 0.5, 118.0, 0.38), np.arange(0.4, Y1 - 0.4, 0.38))
    fx, fy = fx.ravel(), fy.ravel()
    fx, fy = fx + 0.12 * noise2(fx * 3.1, fy * 3.1, 7), fy + 0.12 * noise2(fx * 2.7, fy * 2.7, 8)
    _, v, _ = uv_of(fx, fy)
    m = mud_at(fx, fy, v)
    ok = (region_at(fx, fy) == GRASS) & (v > 0.4) & (m > 0.02) & (m < 0.999)
    P.add(list(zip(fx[ok], fy[ok])))
    return P, joints


# ------------------------------------------------------------------ from the plan to plates
HOLE, CRACK, TOP = 0, 1, 2


class Ground:
    """The triangulated plan: every triangle is hole, crack or top; tops know their region and the plate they belong to."""

    def __init__(self, P):
        vs, _, fs, ov, _, of = delaunay_2d_cdt([Vector(p) for p in P.p], [], P.faces, 0, 1e-5, True)
        self.v = np.array([(p.x, p.y) for p in vs])
        T = np.array([tuple(f) for f in fs if len(f) == 3])
        of = [o for f, o in zip(fs, of) if len(f) == 3]
        a, b, c = self.v[T[:, 0]], self.v[T[:, 1]], self.v[T[:, 2]]
        cross = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        T[cross < 0] = T[cross < 0][:, ::-1]
        self.area = np.abs(cross) / 2
        self.t = T
        self.c = (a + b + c) / 3
        kind = np.full(len(T), TOP)
        reg = np.full(len(T), GRASS)
        way = np.zeros(len(T))                                     # 1: a path that runs east-west (its bays are cut across it)
        for i, o in enumerate(of):
            r = -1
            for f in o:
                k = P.kind[f]
                if k == "hole":
                    kind[i] = HOLE
                elif k == "crack":
                    if kind[i] != HOLE:
                        kind[i] = CRACK
                elif k[1] > r:
                    r = k[1]
            if r >= 0:
                reg[i] = REGIONS[r][0]
                q = REGIONS[r][1]
                way[i] = float(q[2][0] - q[0][0] > q[2][1] - q[0][1])
        self.kind, self.reg, self.way = kind, reg, way
        w = np.array([max([P.w[j] for j in o] or [-1.0]) for o in ov])
        self.w = w
        # neighbours over each edge
        self.edge = {}
        for i, (p, q, r) in enumerate(T.tolist()):
            for e in ((p, q), (q, r), (r, p)):
                self.edge[e] = i
        self.plates()

    def plates(self):
        n = len(self.t)
        parent = list(range(n))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for _ in range(2):
            for (p, q), i in self.edge.items():
                j = self.edge.get((q, p))
                if j is not None and i < j and self.kind[i] == TOP and self.kind[j] == TOP:
                    a, b = find(i), find(j)
                    if a != b:
                        parent[a] = b
            comp = np.array([find(i) if self.kind[i] == TOP else -1 for i in range(n)])
            ids, inv = np.unique(comp, return_inverse=True)
            area = np.bincount(inv, self.area)
            # crumbs between crossing cracks fall in
            small = [k for k, c in enumerate(ids) if c >= 0 and area[k] < 0.03]
            if not small:
                break
            self.kind[np.isin(inv, small)] = CRACK
            parent = list(range(n))
        self.comp = comp
        self.plate = {}
        for k, c in enumerate(ids):
            if c < 0:
                continue
            sel = inv == k
            a = self.area[sel]
            if a.sum() < 0.03:
                continue
            self.plate[c] = {"area": float(a.sum()), "c": tuple((self.c[sel] * a[:, None]).sum(0) / a.sum()), "D": 0.0, "tilt": 0.0, "n": (0.0, 0.0),
                             "roll": 0.0, "ring": 9, "soil": False}
        self.main = max(self.plate, key=lambda c: self.plate[c]["area"])


def move_plates(G, rng):
    """How far each plate has dropped and tipped: the closer to the edge the more, in runs of neighbours that went together."""
    for c, p in sorted(G.plate.items(), key=lambda kv: kv[1]["c"]):
        if c == G.main:
            continue
        x, y = p["c"]
        u, v, _ = (float(q[0]) for q in uv_of(np.array([x]), np.array([y])))
        ua = np.array([u])
        ring = 0 if v < ring_v(1, ua)[0] else 1 if v < ring_v(2, ua)[0] else 2 if v < ring_v(3, ua)[0] else 3
        th = math.atan2(y - CY, x - CX)
        p["ring"], p["u"], p["v"] = ring, u, v
        p["n"] = (-math.cos(th), -math.sin(th))
        half = {0: (ring_v(1, ua) - ring_v(0, ua))[0], 1: (ring_v(2, ua) - ring_v(1, ua))[0], 2: (ring_v(3, ua) - ring_v(2, ua))[0], 3: 1.0}[ring] / 2
        run = 0.5 + 0.5 * float(noise1(ua, 15.0, 91, U)[0])                 # 0..1: stretches where more has gone
        r = rng.random()
        if in_rope(ua, 0.5)[0]:
            p["D"], p["tilt"] = (0.03, 1.3) if ring == 0 else (0.012, 0.4)
        elif ring == 0:
            if r < 0.17 + 0.12 * run:                                        # gone: only the soil shelf is left
                p["soil"], p["D"], p["tilt"] = True, 0.62 + 0.25 * rng.random(), rng.uniform(13, 24)
            elif r < 0.40 + 0.1 * run:                                       # hinged down over the edge
                p["tilt"] = rng.uniform(15, 27)
                p["D"] = math.tan(math.radians(p["tilt"])) * half + rng.uniform(0.05, 0.16)
            else:
                p["tilt"] = rng.uniform(3, 11)
                p["D"] = math.tan(math.radians(p["tilt"])) * half + rng.uniform(0.04, 0.18) + 0.22 * run
        elif ring == 1:
            p["tilt"] = rng.uniform(0.8, 3.0) + 2.6 * run
            p["D"] = math.tan(math.radians(p["tilt"])) * half + rng.uniform(0.01, 0.05) + 0.13 * run
        elif ring == 2:
            p["tilt"] = rng.uniform(0.1, 1.1)
            p["D"] = math.tan(math.radians(p["tilt"])) * half + rng.uniform(0.0, 0.03)
        p["roll"] = rng.uniform(-1.6, 1.6) if ring < 2 and not in_rope(ua, 0.5)[0] else 0.0


def plate_dz(p, x, y):
    """Height change of a point on plate p."""
    if p["D"] == 0.0 and p["tilt"] == 0.0:
        return np.zeros(np.shape(x))
    nx, ny = p["n"]
    dx, dy = x - p["c"][0], y - p["c"][1]
    return -p["D"] - math.tan(math.radians(p["tilt"])) * (dx * nx + dy * ny) + math.tan(math.radians(p["roll"])) * (dy * nx - dx * ny)


# ------------------------------------------------------------------ meshes
class Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.uv, self.col, self.at = [], [], [], [], [], []

    def add(self, pts, mat, uv, col=(0.0, 0.0, 0.0), where=None):
        i = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i, i + len(pts))))
        self.m.append(mat)
        self.uv.append(uv)
        self.col.append(col if isinstance(col, list) else [col] * len(pts))
        self.at.append(where)


# the section by depth: (metres down, how far it stands out of the break, its raggedness). The first row stays at the edge itself, or one sees through
PROFILE = {
    ROAD: ((0.0, 0.0, 0.0), (0.034, 0.005, 0.007), (0.044, -0.006, 0.006), (0.098, 0.012, 0.014), (0.116, -0.04, 0.02), (0.21, -0.02, 0.035),
           (0.34, -0.055, 0.035), (0.39, -0.03, 0.04), (0.58, -0.05, 0.05), (0.82, -0.03, 0.06), (1.06, -0.09, 0.07), (1.32, -0.15, 0.08), (1.6, -0.3, 0.08)),
    PATH: ((0.0, 0.0, 0.0), (0.012, 0.006, 0.003), (0.098, 0.004, 0.006), (0.112, -0.05, 0.02), (0.24, -0.03, 0.035), (0.40, -0.05, 0.04), (0.6, -0.05, 0.05),
           (0.84, -0.03, 0.06), (1.08, -0.09, 0.07), (1.34, -0.15, 0.08), (1.6, -0.3, 0.08)),
    GRASS: ((0.0, 0.0, 0.0), (0.045, 0.0, 0.015), (0.12, -0.035, 0.03), (0.24, -0.02, 0.04), (0.38, -0.05, 0.045), (0.58, -0.04, 0.05), (0.82, -0.05, 0.06),
            (1.06, -0.09, 0.07), (1.32, -0.15, 0.08), (1.6, -0.3, 0.08)),
    SOIL: ((0.0, 0.0, 0.0), (0.1, 0.02, 0.05), (0.22, 0.0, 0.05), (0.38, -0.05, 0.05), (0.58, -0.04, 0.06), (0.82, -0.07, 0.06), (1.06, -0.12, 0.07), (1.4, -0.3, 0.08)),
}
BAND = {ROAD: 0, GRASS: 1, PATH: 2, SOIL: 3}          # rows of the section texture: 1.5 m each, 3 m long
CRUST = 1.6
TURN = 1.45                                            # as deep as the section's picture is good
LIE = 0.8                                              # how steep the loose earth in a crack lies


def sec_uv(s, d, reg):
    """UV in the section atlas (four rows of 1.5 m), written so that Unreal's flipped V reads the image from its top. A side that goes deeper than the
    picture runs back up in it for 0.7 m and down again: held at the last row it was drawn out into streaks, metres high where the ground had sunk."""
    d = max(d, 0.006)
    if d > TURN:
        x = (d - TURN) % 1.4
        d = TURN - min(x, 1.4 - x)
    return (s / 3.0, 1.0 - (BAND[reg] + d / 1.5) / 4.0)


def build_tops(G, mesh):
    v, t = G.v, G.t
    n = len(v)
    bz = base_z(v[:, 0], v[:, 1])
    u, vv, _ = uv_of(v[:, 0], v[:, 1])
    mud = mud_at(v[:, 0], v[:, 1], vv)
    bump = 0.022 * fbm2(v[:, 0] / 1.7, v[:, 1] / 1.7, 12) + 0.012 * noise2(v[:, 0] / 0.45, v[:, 1] / 0.45, 14)
    grit = np.clip(1.05 - vv / 3.4 + 0.45 * fbm2(v[:, 0] / 1.3, v[:, 1] / 1.3, 21), 0, 1) * (vv < 7)
    craze = np.clip(1.10 - vv / 6.5 + 0.42 * fbm2(v[:, 0] / 2.1, v[:, 1] / 2.1, 23), 0, 1) * (vv < 11)
    fade = np.clip(np.minimum.reduce([v[:, 0] - X0, X1 - v[:, 0], v[:, 1] - Y0, Y1 - v[:, 1]]) / 0.5, 0, 1)
    G.u, G.vv = u, vv
    ztop = {}
    # a plate's height at its vertices, per region it carries (grass and paths stand proud of the road)
    for c, p in G.plate.items():
        p["tris"] = []
    for i in np.nonzero(G.kind == TOP)[0].tolist():
        c = G.comp[i]
        if c in G.plate:
            G.plate[c]["tris"].append(i)
    for c, p in G.plate.items():
        ids = np.unique(t[p["tris"]].ravel())
        dz = plate_dz(p, v[ids, 0], v[ids, 1])
        p["dz"] = dict(zip(ids.tolist(), dz.tolist()))
        for i in p["tris"]:
            reg = SOIL if p["soil"] else int(G.reg[i])
            pts, cols, uvs = [], [], []
            for j in t[i].tolist():
                z = (bz[j] * fade[j] + p["dz"][j] + LIFT[reg])
                if reg == GRASS:
                    z += bump[j] * min(1.0, fade[j]) - 0.035 * mud[j]
                elif reg == SOIL:
                    z += 2.2 * bump[j]
                ztop[(c, j, reg)] = z
                pts.append((v[j, 0], v[j, 1], z))
                uvs.append((v[j, 0], v[j, 1]))
                cols.append((float(mud[j]) if reg == GRASS else float(grit[j]) if reg != SOIL else 1.0, float(G.way[i]), float(craze[j]) if reg in (ROAD, PATH) else 0.0))
            mesh.add(pts, MATS[reg], uvs, cols, (G.c[i, 0], G.c[i, 1]))
    G.ztop, G.mud = ztop, mud
    G.bz = bz * fade
    return ztop


# ------------------------------------------------------------------ the crust over the hole
BOUND = {ROAD: (0.375, 0.05), PATH: (0.27, 0.05), GRASS: (0.29, 0.07)}     # how deep the ground holds together, and how unevenly it broke below that
BAND_ROWS = (0.0, 0.05, 0.10, 0.155, 0.215, 0.28, 0.35, 0.42, 0.50, 0.58, 0.66, 0.74, 0.83, 0.92, 1.0)
FACE, ROOF, BACK = 9, 32, 3                                                # rows of the soil: down its face, back under the street, behind the hole's wall
SOIL_MAT = "M_Hole_Ground"


def noise3(p, seed):
    """Smooth value noise in space, -1..1."""
    i = np.floor(p)
    f = p - i
    f = f * f * (3 - 2 * f)
    h = lambda a, b, c: (lambda v: v - np.floor(v))(np.sin((i[..., 0] + a) * 127.1 + (i[..., 1] + b) * 311.7 + (i[..., 2] + c) * 74.7 + seed * 53.3) * 43758.5453)
    x, y, z = f[..., 0], f[..., 1], f[..., 2]
    g = [h(0, b, c) * (1 - x) + h(1, b, c) * x for b, c in ((0, 0), (1, 0), (0, 1), (1, 1))]
    return 2 * ((g[0] * (1 - y) + g[1] * y) * (1 - z) + (g[2] * (1 - y) + g[3] * y) * z) - 1


def clods(p, size, seed):
    """Round lumps with creases between them, -1..1."""
    turned = np.stack([0.80 * p[..., 0] + 0.60 * p[..., 1], -0.60 * p[..., 0] + 0.80 * p[..., 1], p[..., 2]], -1)
    return 2 * np.abs(noise3(turned / size, seed)) ** 0.7 - 1


class Loop:
    """A value along the closed rim, on an even grid of 5 cm."""

    def __init__(self, s, x, total, sigma, how=None):
        n = int(total / 0.05)
        self.total, self.s = total, np.arange(n) * total / n
        o = np.argsort(s, kind="stable")
        y = np.interp(self.s, s[o], x[o], period=total)
        if how is not None:                                                # the least of what lies within so many metres
            k = int(how / 0.05)
            y = np.min([np.roll(y, q) for q in range(-k, k + 1)], 0)
        f = np.fft.rfftfreq(n, total / n)
        self.y = np.fft.irfft(np.fft.rfft(y) * np.exp(-2 * (np.pi * f * sigma) ** 2), n)

    def __call__(self, s):
        return np.interp(s, self.s, self.y, period=self.total)


@functools.lru_cache(maxsize=None)
def wall_top():
    """Where the hole's own wall stands under the street, by the way along the rim: how far behind the rim's line, and how high it goes. From export/hole."""
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import td_fbx
    p = np.concatenate([td_fbx.get(td_fbx.read(os.path.join(HOLE_OUT, "SM_Hole_Wall_A%d.fbx" % k))[2], b"Vertices", 3).astype(float) for k in range(8)])
    p = p[p[:, 2] > -1.8]
    u, v, _ = uv_of(p[:, 0], p[:, 1])
    n = int(U / 0.35)
    k = (u / U * n).astype(int) % n
    s = (np.arange(n) + 0.5) * U / n
    back = np.array([np.percentile(v[(k == i) & (p[:, 2] < -1.3)], 30) for i in range(n)])
    high = np.array([p[k == i, 2].max() for i in range(n)])
    c = td_fbx.get(td_fbx.read(os.path.join(HOLE_OUT, "SM_Hole_Man_Cellars.fbx"))[2], b"Vertices", 3).astype(float)
    c = c[c[:, 2] > -1.62]                                                 # brickwork that reaches up to there is not to be buried
    cu = np.unique((uv_of(c[:, 0], c[:, 1])[0] / U * n).astype(int) % n)
    built = np.zeros(n)
    built[cu] = 1.0
    return Loop(s, back, U, 0.30), Loop(s, high, U, 0.35, 0.35), Loop(s, built, U, 0.25)


def hollow(x):
    """How far the underside has come down, 0..1, at x from the lip (0) to the wall (1): a roof that bends down into the wall."""
    x = np.clip(x, 0, 1)
    return 0.32 * x + 0.68 * (1 - np.sqrt(np.maximum(1 - x * x, 0)))


class Crust:
    """The broken face over the hole, one closed sheet round it. Columns stand on the rim; where one plate ends and a crack or another plate begins
    there are two of them in one place, each with its own height, and the sheet goes on between them."""

    def __init__(self, G, floor, z_low):
        self.G = G
        v, t = G.v, G.t
        on = {}
        for i in np.nonzero(G.kind != HOLE)[0].tolist():
            a = t[i].tolist()
            for p, q in ((a[0], a[1]), (a[1], a[2]), (a[2], a[0])):
                j = G.edge.get((q, p))
                if j is not None and G.kind[j] == HOLE:
                    on[p] = (q, i)
        p0 = p = min(on)
        S, X, Y, Z, REG, OWN, J = [], [], [], [], [], [], []
        s = 0.0
        while True:
            q, i = on[p]
            c = int(G.comp[i]) if G.kind[i] == TOP and int(G.comp[i]) in G.plate else "floor"
            reg = SOIL if c == "floor" or G.plate[c]["soil"] else int(G.reg[i])
            hi = (lambda k: floor[k] if k in floor else z_low[k] - 0.1) if c == "floor" else (lambda k: G.ztop[(c, k, reg)])
            L = math.hypot(*(v[q] - v[p]))
            m = max(1, int(math.ceil(L / 0.09)))
            for k in range(m + 1):
                if k == 0 and OWN and OWN[-1] == (c, reg) and J[-1] == p and abs(Z[-1] - hi(p)) < 1e-6:
                    continue
                f = k / m
                S.append(s + f * L), X.append(v[p, 0] + f * (v[q, 0] - v[p, 0])), Y.append(v[p, 1] + f * (v[q, 1] - v[p, 1]))
                Z.append(hi(p) + f * (hi(q) - hi(p))), REG.append(reg), OWN.append((c, reg)), J.append(p if k == 0 else q if k == m else -1)
            s += L
            p = q
            if p == p0:
                break
        self.S, self.X, self.Y, self.Z, self.REG, self.OWN, self.J, self.long = np.array(S), np.array(X), np.array(Y), np.array(Z), np.array(REG), OWN, J, s
        self.u, self.v, _ = uv_of(self.X, self.Y)
        self.shape()

    def shape(self):
        S, u = self.S, self.u
        back, high, built = wall_top()
        rope = in_rope(u, 0.6)
        bound = self.REG != SOIL
        deep = np.zeros(len(S))
        for reg, (d, r) in BOUND.items():
            m = self.REG == reg
            deep[m] = d + r * noise1(S[m], 0.62, 301) + 0.4 * r * noise1(S[m], 0.17, 302)
        self.bound, self.deep = bound, deep
        lip = Loop(S, self.Z, self.long, 0.55)
        self.z2 = np.minimum(high(u) - 0.09 - 0.05 * (1 - built(u)) * (1 + noise1(S, 1.3, 311)), -1.27)
        thick = np.maximum(0.66 + 0.25 * noise1(S, 2.7, 321) + 0.13 * noise1(S, 0.85, 322), 0.44)
        # a sunk piece of soil or the floor of a crack is a lip too: the face goes on at least so far under each
        low = Loop(S, np.where(bound, self.Z - deep, self.Z), self.long, 0.06, 0.12)
        self.z1 = np.minimum(np.maximum(lip(S) - thick, self.z2 + 0.10), low(S) - 0.11)
        self.z1 = np.minimum(self.z1, np.where(bound, self.Z - deep, self.Z) - 0.07)
        self.z2 = np.minimum(self.z2, self.z1 - 0.06)
        th = np.arctan2(self.Y - CY, self.X - CX)
        self.out = np.stack([np.cos(th), np.sin(th)], -1)                  # away from the hole
        # and square to the edge as it runs just here: into the ground
        x, y = Loop(S, self.X, self.long, 0.11), Loop(S, self.Y, self.long, 0.11)
        dx, dy = x(S + 0.06) - x(S - 0.06), y(S + 0.06) - y(S - 0.06)
        k = np.maximum(np.hypot(dx, dy), 1e-9)
        self.into = np.stack([-dy / k, dx / k], -1)
        self.back = np.maximum(back(u), self.v + 0.55)
        ex, ey = at(u, self.back)
        self.end = np.stack([ex, ey], -1)
        self.start = np.where(bound, self.Z - deep + 0.05, self.Z)
        self.rope = rope

    def under(self, x, y):
        """The height of the hollow's roof over a point in plan: cracks and their floors have to stay above it."""
        u, v, _ = uv_of(np.asarray(x, float), np.asarray(y, float))
        if not hasattr(self, "_under"):
            o = np.argsort(self.u, kind="stable")
            q = [Loop(self.u[o], a[o], U, 0.18) for a in (self.v, self.back)] + [Loop(self.u[o], a[o], U, 0.10, 0.10) for a in (-self.z1, -self.z2)]
            self._under = q
        lip, back, z1, z2 = (f(u) for f in self._under)
        z1, z2 = -z1, -z2
        return z1 - (z1 - z2) * hollow((v - lip) / np.maximum(back - lip, 0.3))

    def soil(self):
        """The sheet itself: points (columns, rows, 3), how far each stands out against its neighbours, metres down, and which way it looks."""
        n = len(self.S)
        rows = FACE + ROOF + BACK
        P, N = np.empty((n, rows, 3)), np.empty((n, rows, 3))
        plan = np.stack([self.X, self.Y], -1)
        h0 = np.where(self.bound, 0.05, 0.0)
        run = np.linalg.norm(self.end - plan, axis=1)
        for r in range(FACE):
            f = r / FACE
            h = h0 + (0.11 - h0) * f ** 0.8
            P[:, r, :2] = plan + self.into * h[:, None]
            P[:, r, 2] = self.start + (self.z1 - self.start) * f
            N[:, r] = np.concatenate([-self.into, np.zeros((n, 1))], -1)
        root = plan + self.into * 0.11
        way = self.end - root
        for r in range(ROOF):
            # closer rows where it bends
            x = math.sin(0.5 * math.pi * r / (ROOF - 1)) ** 0.92 if r else 0.0
            P[:, FACE + r, :2] = root + way * x
            P[:, FACE + r, 2] = self.z1 - (self.z1 - self.z2) * hollow(x)
            e = 1e-3
            dz = -(self.z1 - self.z2) * (hollow(min(x + e, 1.0)) - hollow(max(x - e, 0.0))) / (min(x + e, 1.0) - max(x - e, 0.0))
            dh = np.maximum(run, 0.2)
            k = np.hypot(dz, dh)
            N[:, FACE + r] = np.stack([self.out[:, 0] * dz / k, self.out[:, 1] * dz / k, -dh / k], -1)
        N[:, FACE] = N[:, FACE] * 0.5 + N[:, FACE - 1] * 0.5
        for r, (h, z) in enumerate(((0.22, -0.02), (0.55, 0.0), (0.95, 0.03))):
            P[:, FACE + ROOF + r, :2] = self.end + self.out * h
            P[:, FACE + ROOF + r, 2] = self.z2 + z
            N[:, FACE + ROOF + r] = np.concatenate([-self.out, np.full((n, 1), -0.6)], -1)
        N /= np.linalg.norm(N, axis=-1, keepdims=True)
        big, mid, fine = clods(P, 0.74, 331), clods(P, 0.30, 332), clods(P, 0.115, 333)
        slow = noise3(P / 1.55, 334)
        r = np.arange(rows)
        roof = np.clip((r - FACE + 3) / 6.0, 0, 1)
        amp = (0.055 + 0.06 * roof) * big + (0.036 + 0.012 * roof) * mid + 0.013 * fine + (0.03 + 0.07 * roof) * slow
        # at the lip it stays under what lies on it, and where nothing does it begins at the edge itself
        lift = np.where(self.bound[:, None], np.clip(0.35 + r / 4.0, 0, 1), np.clip(r / 2.5, 0, 1))
        amp = np.where(self.bound[:, None] & (r[None] < 3), np.minimum(amp, 0.012), amp) * lift
        Q = P + N * amp[..., None]
        cav = np.clip(0.56 + (0.42 * mid + 0.30 * fine + 0.30 * big) * lift, 0.04, 1.0)
        cav *= np.where(self.bound[:, None], np.clip(0.30 + r / 5.0, 0, 1), 1.0)          # in the shadow of the bound layers
        d = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
        return Q, N, cav, d

    def bandwork(self, mesh, Q):
        """What is bound together, in section: M_Rim_Section down to where it broke off, and a way back in under it to the soil."""
        n = len(self.S)
        rows = len(BAND_ROWS)
        B = np.empty((n, rows + 2, 3))
        D = np.empty((n, rows + 2))
        chips = lambda a, b: 2 * _hash(np.floor(a) * 1.37 + np.floor(b) * 7.13, 341) - 1
        for reg in BOUND:
            m = self.REG == reg
            if not m.any():
                continue
            prof = np.array(PROFILE[reg])
            for k, f in enumerate(BAND_ROWS):
                d = f * self.deep[m]
                o = np.interp(d, prof[:, 0], prof[:, 1])
                r = np.interp(d, prof[:, 0], prof[:, 2])
                s = self.S[m]
                # broken stone and blacktop leave flat facets of a hand's breadth, not waves
                o = o + 0.62 * r * chips(s / 0.085 + 0.31 * chips(s / 0.21, d / 0.05), d / 0.052) + 0.55 * r * noise1(s, 0.36, 342 + int(reg)) + 0.35 * r * noise2(s / 0.16, d / 0.09, 345)
                o = o * min(1.0, k / 1.0)
                B[m, k, :2] = np.stack([self.X[m], self.Y[m]], -1) - self.into[m] * o[:, None]
                B[m, k, 2] = self.Z[m] - d
                D[m, k] = d
        for k, (h, dz) in enumerate(((0.035, 0.012), (0.16, -0.03))):            # and under it
            B[:, rows + k, :2] = B[:, rows - 1, :2] + self.into * h
            B[:, rows + k, 2] = B[:, rows - 1, 2] - dz * 1.0
            D[:, rows + k] = self.deep
        self.B = B
        for i in range(n):
            j = (i + 1) % n
            if self.OWN[i] != self.OWN[j] or not self.bound[i] or abs((self.S[j] - self.S[i])) > 1.0 and j:
                continue
            reg = int(self.REG[i])
            s0, s1 = float(self.S[i]), float(self.S[j]) if j else self.long
            if s1 - s0 < 1e-6:
                continue
            w = (self.X[i], self.Y[i])
            for k in range(rows + 1):
                a0, a1, b0, b1 = B[i, k], B[i, k + 1], B[j, k], B[j, k + 1]
                mesh.add([tuple(a1), tuple(b1), tuple(b0), tuple(a0)], "M_Rim_Section",
                         [sec_uv(s0, D[i, k + 1], reg), sec_uv(s1, D[j, k + 1], reg), sec_uv(s1, D[j, k], reg), sec_uv(s0, D[i, k], reg)], (0, 0, 0), w)

    def skin(self, Q):
        """For the sides of the cracks: where the broken face stands at each corner of the rim, by plate, from the top down."""
        self.at_corner = {}
        for i, (own, j) in enumerate(zip(self.OWN, self.J)):
            if j < 0 or own[0] == "floor":
                continue
            line = np.concatenate([self.B[i, :len(BAND_ROWS)], Q[i, 1:FACE]]) if self.bound[i] else Q[i, :FACE]
            self.at_corner[(own[0], j)] = line[np.argsort(-line[:, 2], kind="stable")]

    def corner(self, c, j, z):
        line = self.at_corner.get((c, j))
        if line is None:
            return None
        return float(np.interp(-z, -line[:, 2], line[:, 0])), float(np.interp(-z, -line[:, 2], line[:, 1]))


def soil_tiles(C, Q, cav, down):
    """SM_Hole_Crust_0..7, eight sectors like the hole's walls. Nanite thins each of them out by itself, its open edges too, so each goes on for half a
    metre behind its neighbour (td_hole_walls.py)."""
    n, rows = Q.shape[:2]
    a = np.arange(n)
    b = (a + 1) % n
    # normals of the whole sheet, so that the joints do not show
    I = np.arange(n * rows).reshape(n, rows)
    quads = np.stack([I[a][:, 1:], I[b][:, 1:], I[b][:, :-1], I[a][:, :-1]], -1).reshape(-1, 4)
    V = Q.reshape(-1, 3)
    d1, d2 = V[quads[:, 2]] - V[quads[:, 0]], V[quads[:, 3]] - V[quads[:, 1]]
    fn = np.cross(d1, d2)
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, quads[:, k], fn)
    # two columns in one place share it
    same = np.nonzero(np.abs(np.diff(np.r_[C.S, C.long])) < 1e-6)[0]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    wet = np.clip(0.18 + 0.5 * noise3(V / np.array([1.1, 1.1, 2.3]), 351) - 0.25, 0, 0.6)
    kind = 1.0 + 0.45 * np.clip(noise3(V / 1.9, 352) * 2.2 - 1.0, 0, 1)
    col = np.stack([cav.reshape(-1), wet, 0.10 * np.clip(noise3(V / 0.9, 353), 0, 1), np.zeros(len(V))], -1)
    way = np.repeat(C.S[:, None], rows, 1).reshape(-1)
    uv0 = np.stack([way, down.reshape(-1)], -1)
    uv1 = np.stack([kind, np.full(len(V), 0.5)], -1)
    ang = (np.degrees(np.arctan2(C.Y - CY, C.X - CX)) + 180.0) / 45.0
    sector = ang.astype(int) % 8
    # a sector is one run of columns: from the first column whose predecessor belongs to another one
    out = []
    for s in range(8):
        k = np.nonzero(sector == s)[0]
        first = [i for i in k if sector[(i - 1) % n] != s]
        runs = []
        for f in first:
            r = [f]
            while sector[(r[-1] + 1) % n] == s and len(r) < n:
                r.append((r[-1] + 1) % n)
            runs.append(r)
        verts, faces, cols, uvs, nrm = [], [], [], [[], [], []], []
        for r in runs:
            r = [int(q) for q in r]
            if len(r) < 2:
                continue
            ext = 9
            ring = [(r[0] - ext + q) % n for q in range(ext)] + r + [(r[-1] + 1) % n] + [(r[-1] + 2 + q) % n for q in range(ext)]
            sink = [0.16 * (ext - q) / ext for q in range(ext)] + [0.0] * (len(r) + 1) + [0.16 * (q + 1) / ext for q in range(ext)]
            base = len(verts)
            s_run = 0.0
            for e, (c, dip) in enumerate(zip(ring, sink)):
                if e:
                    ds = C.S[c] - C.S[ring[e - 1]]
                    s_run += ds if ds >= -1e-6 else ds + C.long
                ids = I[c]
                verts.extend((V[ids] - N[ids] * dip).tolist())
                cols.extend(col[ids].tolist())
                nrm.extend(N[ids].tolist())
                w0 = uv0[ids].copy()
                w0[:, 0] = s_run
                uvs[0].extend(w0.tolist()), uvs[1].extend(uv1[ids].tolist()), uvs[2].extend([(0.0, 0.0)] * rows)
            for e in range(len(ring) - 1):
                p, q = base + e * rows, base + (e + 1) * rows
                for k2 in range(rows - 1):
                    faces.append((p + k2 + 1, q + k2 + 1, q + k2, p + k2))
        me = bpy.data.meshes.new("SM_Hole_Crust_%d" % s)
        verts = np.array(verts)
        F = np.array(faces)
        # corners that lie in one place make no face
        p = verts[F]
        area = np.linalg.norm(np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]), axis=1)
        F = F[area > 1e-7]
        me.from_pydata(verts.tolist(), [], F.tolist())
        me.materials.append(bpy.data.materials.get(SOIL_MAT) or bpy.data.materials.new(SOIL_MAT))
        loops = F.reshape(-1)
        for k3 in range(3):
            me.uv_layers.new(name="UV%d" % k3).uv.foreach_set("vector", np.array(uvs[k3], np.float32)[loops].ravel())
        me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER").data.foreach_set("color", np.array(cols, np.float32)[loops].ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.update()
        me.set_sharp_from_angle(angle=math.radians(48))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    return out


def export_soil(ob, folder):
    os.makedirs(folder, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(folder, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False, apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False,
                             colors_type="LINEAR", path_mode="AUTO")
    return os.path.getsize(path)



def build_walls(G, mesh, rng):
    """The sides of every plate, down to the crack floors, and the crust in section over the hole."""
    v, t, edge = G.v, G.t, G.edge
    z_low, regs = {}, {}
    for (c, j, reg), z in G.ztop.items():
        z_low[j] = min(z_low.get(j, 9.0), z)
    # crack widths of points made by crossings
    w = G.w.copy()
    crack = np.nonzero(G.kind == CRACK)[0].tolist()
    for _ in range(3):
        for i in crack:
            tri = t[i].tolist()
            known = [w[j] for j in tri if w[j] >= 0]
            for j in tri:
                if w[j] < 0 and known:
                    w[j] = max(known)
    w = np.maximum(w, 0.0)
    # Where three cracks meet there are points without a plate. They kept the height of the street as it was, and out of sunk ground stood a spike of
    # earth: near the hole they go by the lowest plate round them.
    lone = {j for i in crack for j in t[i].tolist() if j not in z_low and G.vv[j] < 14.0}
    for _ in range(12):
        got = {}
        for i in crack:
            tri = t[i].tolist()
            z = [z_low[j] for j in tri if j in z_low]
            for j in tri:
                if j in lone and z:
                    got[j] = min(got.get(j, 9.0), min(z))
        lone -= set(got)
        z_low.update(got)
        if not got or not lone:
            break
    # Beside a plate that stayed up while its neighbour sank the floor hung on the upper one and came down to the lower like a wall, with the picture of
    # soil seen from above running down it in streaks. Loose earth lies: from the lower plate it climbs no steeper than LIE, and the side of the upper
    # plate goes down to it.
    beside = {}
    for i in crack:
        a = t[i].tolist()
        for p, q in ((a[0], a[1]), (a[1], a[2]), (a[2], a[0])):
            L = LIE * math.hypot(*(v[q] - v[p]))
            beside.setdefault(p, []).append((q, L))
            beside.setdefault(q, []).append((p, L))

    def lie(h):
        todo = [(z, j) for j, z in h.items()]
        heapq.heapify(todo)
        while todo:
            z, p = heapq.heappop(todo)
            if z > h[p]:
                continue
            for q, L in beside[p]:
                if z + L < h[q] - 1e-6:
                    h[q] = z + L
                    heapq.heappush(todo, (h[q], q))
        return h
    low = lie({j: z_low.get(j, float(G.bz[j]) - 0.1) for j in beside})
    floor = lie({j: z - min(0.95, max(0.035, 3.6 * w[j] + 0.02)) * (0.82 + 0.18 * math.sin(j * 12.9898)) for j, z in low.items()})
    # Near the edge the ground is hollow from below: a crack ends before it comes out there. Its depth decides about the hollow in its turn, so twice.
    ids = np.array(sorted(floor))
    near = ids[(G.vv[ids] < 3.2)]
    for _ in range(2):
        C = Crust(G, floor, z_low)
        for j, z in zip(near.tolist(), C.under(v[near, 0], v[near, 1]).tolist()):
            floor[j] = min(max(floor[j], z + 0.20), low[j] - 0.035)
    C = Crust(G, floor, z_low)
    soil, _, cav, down = C.soil()
    C.bandwork(mesh, soil)
    C.skin(soil)
    G.crust, G.crust_soil = C, (soil, cav, down)
    # boundary edges by plate: normal at each vertex
    sides = {}
    for i in np.nonzero(G.kind == TOP)[0].tolist():
        c = int(G.comp[i])
        if c not in G.plate:
            continue
        a = t[i].tolist()
        for p, q in ((a[0], a[1]), (a[1], a[2]), (a[2], a[0])):
            j = edge.get((q, p))
            if j is None:
                continue
            if G.kind[j] == TOP and G.comp[j] in G.plate:
                r0, r1 = (SOIL if G.plate[c]["soil"] else int(G.reg[i])), (SOIL if G.plate[c]["soil"] else int(G.reg[j]))
                if r0 != r1 and G.comp[j] == c and LIFT[r0] > LIFT[r1]:       # the step from grass or path down to the road
                    za, zb, zc, zd = G.ztop[(c, p, r0)], G.ztop[(c, q, r0)], G.ztop[(c, q, r1)], G.ztop[(c, p, r1)]
                    A, B = v[p], v[q]
                    s = (G.u[p] + G.vv[p], G.u[q] + G.vv[q])
                    mesh.add([(A[0], A[1], zd - 0.02), (B[0], B[1], zc - 0.02), (B[0], B[1], zb), (A[0], A[1], za)], "M_Rim_Section",
                             [sec_uv(s[0], 0.1, r0), sec_uv(s[1], 0.1, r0), sec_uv(s[1], 0.0, r0), sec_uv(s[0], 0.0, r0)], (0, 0, 0), (A[0], A[1]))
                continue
            reg = SOIL if G.plate[c]["soil"] else int(G.reg[i])
            sides.setdefault(c, []).append((p, q, reg, G.kind[j] == HOLE))
    for i in crack:                                                     # crack floors that end at the hole need a front too
        a = t[i].tolist()
        for p, q in ((a[0], a[1]), (a[1], a[2]), (a[2], a[0])):
            j = edge.get((q, p))
            if j is not None and G.kind[j] == HOLE:
                sides.setdefault("floor", []).append((p, q, SOIL, True))
    G.lip = []
    for c, es in sides.items():
        nrm, isrim = {}, set()
        for p, q, reg, rim in es:
            d = v[q] - v[p]
            L = max(1e-9, math.hypot(*d))
            for j in (p, q):
                k = nrm.setdefault(j, [0.0, 0.0])
                k[0] += d[1] / L
                k[1] -= d[0] / L
                if rim:
                    isrim.add(j)
        for k in nrm.values():
            L = max(0.35, math.hypot(*k))
            k[0], k[1] = k[0] / L, k[1] / L
        cols = {}

        def column(j, reg, rim):
            key = (j, reg, rim)
            if key in cols:
                return cols[key]
            z0 = floor[j] if c == "floor" else G.ztop[(c, j, reg)]
            depth = CRUST if rim else max(0.03, z0 - floor.get(j, z0 - 0.2) + 0.025)
            wide = 9.0 if rim else w[j]
            out = []
            s = float(G.u[j] + G.vv[j])
            nx, ny = nrm[j]
            prof = PROFILE[reg]
            if not rim:                                                  # and on below it, with a row wherever the picture turns
                prof = [x for x in prof if x[0] < TURN - 0.1] + [(TURN + 0.35 * k, -0.13, 0.08) for k in range(16)]
            for k, (d, o, r) in enumerate(prof):
                if d >= depth - 0.012:
                    break
                if k and wide < 0.02 and k not in (3, 5) and d < TURN:
                    continue
                o = o + r * (2 * _hash(j * 1.37 + k * 7.1, 3) - 1)
                if not rim and d > 0.5:
                    o += 0.09 * float(noise2(s / 0.7, d / 0.45, 63))
                if rim and d > 0.1:
                    o += 0.13 * float(noise2(s / 0.55, d / 0.32, 61)) * min(1.0, d / 0.3) + 0.05 * float(noise2(s / 0.17, d / 0.12, 62))
                if not rim:
                    o = min(o, 0.3 * wide)
                out.append((v[j, 0] + nx * o, v[j, 1] + ny * o, z0 - d, d))
            o = (prof[-1][1] - 0.12) if rim else 0.0
            out.append((v[j, 0] + nx * o, v[j, 1] + ny * o, z0 - depth, depth))
            cols[key] = (out, s, nx, ny)
            return cols[key]
        for p, q, reg, rim in es:
            (a, sa, _, _), (b, sb, _, _) = column(p, reg, rim), column(q, reg, rim)
            if rim:                                                      # the crust is there already
                (_, _, nxa, nya) = column(p, reg, rim)
                G.lip.append((v[p, 0], v[p, 1], a[0][2], nxa, nya, reg, sa, c))
                continue
            if c != "floor":                                             # at the hole the side of a crack ends where the broken face stands
                a, b = [[(*(C.corner(c, j, x[2]) if j in isrim and x[3] > 0.005 and C.corner(c, j, x[2]) else x[:2]), x[2], x[3]) for x in col] for j, col in ((p, a), (q, b))]
            if abs(sa - sb) > 3.0:
                sb = sa + math.hypot(*(v[q] - v[p]))
            where = (v[p, 0], v[p, 1])
            k = 0
            m = min(len(a), len(b))
            for k in range(max(len(a), len(b)) - 1):
                a0, a1, b0, b1 = a[min(k, len(a) - 1)], a[min(k + 1, len(a) - 1)], b[min(k, len(b) - 1)], b[min(k + 1, len(b) - 1)]
                pts = [(a1, sa), (b1, sb), (b0, sb), (a0, sa)]
                if a1 is a0:
                    pts = pts[1:]
                elif b1 is b0:
                    pts = [pts[0], pts[2], pts[3]]
                mesh.add([x[:3] for x, _ in pts], "M_Rim_Section", [sec_uv(s, x[3], reg) for x, s in pts], (0, 0, 0), where)
    for i in crack:
        a = t[i].tolist()
        mesh.add([(v[j, 0], v[j, 1], floor[j]) for j in a], "M_Rim_Soil", [(v[j, 0], v[j, 1]) for j in a], (1.0, 0, 0), (G.c[i, 0], G.c[i, 1]))
    G.floor = floor


def to_object(name, mesh, faces):
    """A Blender object of the chosen faces, points shared within a material run so the file stays small."""
    index, verts, fs, mi, uvs, cols = {}, [], [], [], [], []
    mats = []
    for k in faces:
        f = []
        for i in mesh.f[k]:
            p = mesh.v[i]
            key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
            j = index.get(key)
            if j is None:
                j = index[key] = len(verts)
                verts.append(p)
            f.append(j)
        if len(set(f)) < len(f):
            continue
        fs.append(f)
        if mesh.m[k] not in mats:
            mats.append(mesh.m[k])
        mi.append(mats.index(mesh.m[k]))
        uv = mesh.uv[k]
        if mesh.m[k] == "M_Rim_Section":             # UVs are half floats in Unreal: keep them near 0, the texture repeats anyway
            base = math.floor(min(x[0] for x in uv))
            uv = [(x[0] - base, x[1]) for x in uv]
        for x in uv:
            uvs.extend(x)
        for x in mesh.col[k]:
            cols.extend((x[0], x[1], x[2], 1.0))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], fs)
    for m in mats:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", mi)
    me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uvs)
    me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER").data.foreach_set("color", cols)
    if "M_Rim_Section" in mats:                          # broken stone: round where it is round, and edges where it broke
        k = mats.index("M_Rim_Section")
        me.polygons.foreach_set("use_smooth", np.array(mi) == k)
        me.update()
        me.set_sharp_from_angle(angle=math.radians(30))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def stamp(obs, name):
    """Remembers what is in each FBX (export/rim/TD_Rim_Stamps.json), so Unreal imports only what has changed."""
    h = hashlib.md5()
    for o in obs:
        me = o.data
        co, ix, uv = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loops), np.int32), np.empty(len(me.loops) * 2, np.float32)
        mi, col = np.empty(len(me.polygons), np.int32), np.empty(len(me.loops) * 4, np.float32)
        me.vertices.foreach_get("co", co)
        me.loops.foreach_get("vertex_index", ix)
        me.polygons.foreach_get("material_index", mi)
        me.uv_layers[0].uv.foreach_get("vector", uv)
        if me.color_attributes:
            me.color_attributes[0].data.foreach_get("color", col)
        for a in (np.round(co, 4), ix, np.round(uv, 4), mi, np.round(col, 3)):
            h.update(a.tobytes())
        h.update("|".join(m.name for m in me.materials).encode())
    path = os.path.join(OUT, "TD_Rim_Stamps.json")
    all_ = json.load(open(path)) if os.path.exists(path) else {}
    all_[name] = h.hexdigest()
    with open(path, "w") as f:
        json.dump(all_, f, indent=0, sort_keys=True)


def export(obs, name):
    os.makedirs(OUT, exist_ok=True)
    stamp(obs, name)
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    path = os.path.join(OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_triangles=True, use_tspace=False, add_leaf_bones=False,
                             bake_anim=False, colors_type="LINEAR")
    return os.path.getsize(path)


# ------------------------------------------------------------------ the city's meshes without the piece we replace
def ground_far():
    """ground_mesh() of the city with our window cut out; the edges run 40 cm under our mesh, so no seam can open."""
    mb, _ = LB["ground_mesh"]()
    skip = 5 + len(RIM) * LB["RINGS"]
    Gd, (r0, r1) = LB["GROUND"], LB["RIVER_Y"]
    m = Mesh()
    lap, z = 0.4, 0.0
    for (x0, x1, y0, y1) in ((-Gd, Gd, -Gd, Y0), (-Gd, Gd, Y1, r0), (-Gd, X0, Y0, Y1), (X1, Gd, Y0, Y1), (-Gd, Gd, r1, Gd)):
        m.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "M_REF_Asphalt", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    for (x0, x1, y0, y1) in ((X0 - lap, X1 + lap, Y0 - lap, Y0 + lap), (X0 - lap, X1 + lap, Y1 - lap, Y1 + lap),
                             (X0 - lap, X0 + lap, Y0, Y1), (X1 - lap, X1 + lap, Y0, Y1)):
        z = -0.012
        m.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "M_REF_Asphalt", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    for f, mi, uv, c in list(zip(mb.f, mb.m, mb.uv, mb.c))[skip:]:
        m.add([tuple(mb.v[i]) for i in f], mb.mats[mi], [tuple(q) for q in uv], (c, c, c))
    return m


PAVE_X = (52.2, 101.4)                                     # whole 600 mm slabs of the city's paving grid
MOUTH = (64.6, 70.0)                                       # the service road crosses the western pavement here


def city_slabs():
    """The city's pavements as exported, minus the strip in front of the hole, and lowered where the service road crosses."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT, "export", "city", "SM_City_Slabs.fbx"))
    ob = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
    me, M = ob.data, ob.matrix_world.copy()
    m = Mesh()
    uvl = me.uv_layers[0].uv
    def box(x0, x1, y0, y1, z1a, z1b=None, axis=1):
        """A pavement piece from -0.3 up to its top; z1a and z1b are the heights at its low and high y."""
        z1b = z1a if z1b is None else z1b
        mat = "M_City_Paving"
        P = lambda x, y, z: (x, y, z)
        for pts in (([P(x0, y0, z1a), P(x1, y0, z1a), P(x1, y1, z1b), P(x0, y1, z1b)]), ([P(x0, y0, -.3), P(x1, y0, -.3), P(x1, y0, z1a), P(x0, y0, z1a)]),
                    ([P(x1, y1, -.3), P(x0, y1, -.3), P(x0, y1, z1b), P(x1, y1, z1b)]), ([P(x0, y1, -.3), P(x0, y0, -.3), P(x0, y0, z1a), P(x0, y1, z1b)]),
                    ([P(x1, y0, -.3), P(x1, y1, -.3), P(x1, y1, z1b), P(x1, y0, z1a)])):
            m.add(pts, mat, [(q[0] + q[1], q[2] + q[1]) for q in pts])
    gone = 0
    for poly in me.polygons:
        pts = [M @ me.vertices[i].co for i in poly.vertices]
        xs, ys = [p.x for p in pts], [p.y for p in pts]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        south = -26.01 < min(xs) and max(xs) < 121.01 and -3.01 < min(ys) and max(ys) < 0.01
        west = -26.01 < min(xs) and max(xs) < -22.99 and -0.01 < min(ys) and max(ys) < 88.01
        if south or west:
            gone += 1
            continue
        m.add([tuple(p) for p in pts], me.materials[poly.material_index].name.split(".")[0], [tuple(uvl[i].vector) for i in poly.loop_indices])
    box(-26.0, PAVE_X[0], -3.0, 0.0, 0.15)
    box(PAVE_X[1], 121.0, -3.0, 0.0, 0.15)
    a, b = MOUTH
    box(-26.0, -23.0, 0.0, a - 0.9, 0.15)
    box(-26.0, -23.0, a - 0.9, a, 0.15, 0.028)
    box(-26.0, -23.0, a, b, 0.028)
    box(-26.0, -23.0, b, b + 0.9, 0.028, 0.15)
    box(-26.0, -23.0, b + 0.9, 88.0, 0.15)
    bpy.data.objects.remove(ob, do_unlink=True)
    print("[rim] city slabs: %d faces replaced" % gone)
    return m


def pave_top(x, y):
    """Height of the pavement in front of the hole: it follows the sagging street, and is lowered where the service road crosses."""
    k = np.clip(np.minimum(x - PAVE_X[0], PAVE_X[1] - x) / 5.0, 0, 1)
    k = k * k * (3 - 2 * k)
    drop = np.clip(np.minimum(x - 57.2, 64.8 - x) / 1.0, 0, 1)
    block = np.clip(1 - np.abs(x - 79.3) / 13.0, 0, 1) ** 0.5 * np.clip((y + 3.0) / 3.0, 0, 1) * 0.045   # it leans on the kerb of the sinking block
    return k * base_z(x, y) + 0.15 - 0.118 * drop - block


def paving(rng):
    m = Mesh()
    mat = "M_City_Paving"

    def piece(poly, c, dz, ax, ay):
        """One flat stone: poly in plan (counter-clockwise), top at the pavement's height, sunk by dz and tipped."""
        zc = float(pave_top(np.array(c[0]), np.array(c[1]))) + dz
        gx = (float(pave_top(np.array(c[0] + 0.3), np.array(c[1]))) - float(pave_top(np.array(c[0] - 0.3), np.array(c[1])))) / 0.6 + ax
        gy = (float(pave_top(np.array(c[0]), np.array(min(c[1] + 0.3, 0.0)))) - float(pave_top(np.array(c[0]), np.array(c[1] - 0.3)))) / 0.6 + ay
        zf = lambda x, y, d=0.0: zc + gx * (x - c[0]) + gy * (y - c[1]) - d
        n = len(poly)
        cx, cy = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
        inn = []
        for x, y in poly:
            L = max(1e-6, math.hypot(x - cx, y - cy))
            inn.append((x - (x - cx) / L * 0.007, y - (y - cy) / L * 0.007))
        top = [(x, y, zf(x, y)) for x, y in inn]
        m.add(top, mat, [(x, y) for x, y in inn])
        for i in range(n):
            j = (i + 1) % n
            a, b, a2, b2 = inn[i], inn[j], poly[i], poly[j]
            m.add([(a2[0], a2[1], zf(*a2, 0.005)), (b2[0], b2[1], zf(*b2, 0.005)), (b[0], b[1], zf(*b)), (a[0], a[1], zf(*a))], mat, [a2, b2, b, a])
            m.add([(a2[0], a2[1], zf(*a2, 0.065)), (b2[0], b2[1], zf(*b2, 0.065)), (b2[0], b2[1], zf(*b2, 0.005)), (a2[0], a2[1], zf(*a2, 0.005))], mat, [a2, b2, b2, a2])

    def split(poly, p, d):
        """Cut a convex polygon by the line through p along d, 5 mm apart."""
        out = []
        for s in (1, -1):
            nx, ny = -d[1] * s, d[0] * s
            q = []
            for i in range(len(poly)):
                a, b = poly[i], poly[(i + 1) % len(poly)]
                da, db = (a[0] - p[0]) * nx + (a[1] - p[1]) * ny - 0.0025, (b[0] - p[0]) * nx + (b[1] - p[1]) * ny - 0.0025
                if da >= 0:
                    q.append(a)
                if (da >= 0) != (db >= 0):
                    t = da / (da - db)
                    q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if len(q) >= 3:
                out.append(q)
        return out
    i0, i1 = int(round(PAVE_X[0] / 0.6)), int(round(PAVE_X[1] / 0.6))
    for i in range(i0, i1):
        for j in range(-5, 0):
            x0, x1, y0, y1 = 0.6 * i + 0.003, 0.6 * i + 0.597, 0.6 * j + 0.003, 0.6 * j + 0.597
            if j == -5:
                y0 = -2.846                                                 # the kerb stones take the first 15 cm
            c = ((x0 + x1) / 2, (y0 + y1) / 2)
            _, v, _ = (float(q) for q in uv_of(np.array(c[0]), np.array(c[1])))
            near = max(0.0, 1.0 - abs(v - 7.5) / 7.0)
            dz, ax, ay = rng.gauss(0, 0.003), rng.gauss(0, 0.006), rng.gauss(0, 0.006)
            r = rng.random()
            if r < 0.05 + 0.10 * near:
                dz, ax, ay = -rng.uniform(0.01, 0.035), rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05)
            elif r < 0.09 + 0.14 * near:
                dz, ax, ay = rng.uniform(0.0, 0.012), rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
            polys = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
            if rng.random() < 0.10 + 0.24 * near:
                a = rng.uniform(0, math.pi)
                polys = split(polys[0], (c[0] + rng.uniform(-.12, .12), c[1] + rng.uniform(-.12, .12)), (math.cos(a), math.sin(a)))
                if rng.random() < 0.4 and len(polys) > 1:
                    q = polys.pop(0)
                    a += rng.uniform(0.9, 2.2)
                    qx, qy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
                    polys += split(q, (qx, qy), (math.cos(a), math.sin(a)))
            for q in polys:
                k = 1.0 if len(polys) == 1 else 1.0 + rng.uniform(-0.2, 0.9)
                piece(q, c, dz - (rng.uniform(0, 0.012) if len(polys) > 1 else 0.0), ax * k, ay * k)
            zb = [float(pave_top(np.array(x), np.array(y))) - 0.046 for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            m.add([(x0 - .003, y0 - .003, zb[0]), (x1 + .003, y0 - .003, zb[1]), (x1 + .003, y1 + .003, zb[2]), (x0 - .003, y1 + .003, zb[3])], "M_Rim_Soil",
                  [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (1, 0, 0))
    return m


# ------------------------------------------------------------------ what stands on it
class Surface:
    def __init__(self, mesh):
        keep = [f for f, m in zip(mesh.f, mesh.m) if m != "M_Rim_Section"]
        self.tree = BVHTree.FromPolygons([Vector(p) for p in mesh.v], keep, epsilon=0.0)

    def z(self, x, y, top=3.0):
        hit = self.tree.ray_cast(Vector((x, y, top)), Vector((0, 0, -1)), 6.0)
        return None if hit[0] is None else hit[0].z

    def near(self, x, y, r=0.12):
        """The highest ground within r: for things that bridge a crack."""
        zs = [self.z(x + r * c, y + r * s) for c, s in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        zs = [z for z in zs if z is not None]
        return max(zs) if zs else None


def ue_tf(loc, axes, scale=1.0):
    """Blender location and axes (the images of local x, y, z) as Unreal cm and rotator: [x, y, z, pitch, yaw, roll, scale]."""
    S = lambda a: (a[0], -a[1], a[2])
    X, Y, Z = S(axes[0]), [-q for q in S(axes[1])], S(axes[2])
    pitch = math.degrees(math.atan2(X[2], math.hypot(X[0], X[1])))
    yaw = math.atan2(X[1], X[0])
    sy = (-math.sin(yaw), math.cos(yaw), 0.0)
    dot = lambda a, b: sum(p * q for p, q in zip(a, b))
    roll = math.degrees(math.atan2(dot(Z, sy), dot(Y, sy)))
    return [round(loc[0] * 100, 2), round(-loc[1] * 100, 2), round(loc[2] * 100, 2), round(pitch, 2), round(math.degrees(yaw), 2), round(roll, 2), round(scale, 3)]


def frame(fwd, up=(0, 0, 1), roll=0.0):
    """Right-handed axes with x along fwd and z as near to up as it can be."""
    x = Vector(fwd).normalized()
    y = Vector(up).cross(x).normalized()
    z = x.cross(y)
    if roll:
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        y, z = y * c + z * s, z * c - y * s
    return x, y, z


# plates set by hand where the player looks closely: a point on the plate, then what it does
HAND = (((94.0, 7.0), {"D": 0.26, "tilt": 3.6, "roll": -1.0}), ((92.3, 9.0), {"D": 0.45, "tilt": 9.0, "roll": 2.0}),
        ((54.2, 43.6), {"D": 0.22, "tilt": 5.0, "roll": 0.5, "soil": False}), ((51.6, 44.4), {"D": 0.13, "tilt": 2.0}),
        ((59.4, 52.0), {"D": 0.62, "tilt": 22.0, "roll": 1.0, "soil": False}), ((57.4, 14.2), {"D": 0.30, "tilt": 8.0, "roll": -1.5, "soil": False}),
        ((98.9, 10.9), {"D": 0.17, "tilt": 3.2}))
CAR_A, CAR_B = (54.6, 44.0), (59.8, 51.7)
LAMP = (57.05, 11.6)
MANHOLES = ((93.55, 5.35), (50.9, 46.6))
DRAINS = ((60.4, 9.6), (91.6, 8.9), (57.0, 31.0), (96.4, 48.0))
# bays 2.4 m wide: x from, x to, the y of every line
BAYS = ((10.2, 15.2, (33.9, 36.3, 38.7, 41.1, 43.5, 45.9, 48.3, 50.7)), (23.2, 28.2, (34.24, 36.64, 39.04, 41.44, 43.84, 46.24, 48.64, 51.04)),
        (28.2, 33.2, (35.83, 38.23, 40.63, 41.83, 44.23, 46.63, 49.03, 51.43)), (39.6, 44.6, (34.4, 36.8, 39.2, 41.6, 44.0, 46.4, 48.8, 51.2)),
        (44.6, 49.6, (34.4, 36.8, 39.2, 41.6, 44.0, 46.4, 48.8, 51.2)), (55.6, 60.6, (34.4, 36.8, 39.2, 41.6, 44.0, 46.4, 48.8, 51.2, 53.6)))
HATCH = (28.4, 33.1, 40.63, 41.83)
MORE_CARS = (("CarHatch", 12.5, 44.8, 180), ("CarWagon", 12.7, 49.6, 1), ("CarCompact", 25.3, 40.2, 178), ("CarMilano", 25.8, 47.5, 182), ("CarHatch", 30.8, 47.9, -1),
             ("CarCarter", 42.3, 40.3, 181), ("CarCompact", 41.8, 47.7, 2), ("CarSedan", 47.0, 38.0, 179), ("CarMilano", 41.9, 35.5, -2), ("CarWagon", 2.6, 28.6, 183))


def by_hand(G):
    for (x, y), what in HAND:
        d = np.hypot(G.c[:, 0] - x, G.c[:, 1] - y)
        d[(G.kind != TOP)] = 1e9
        c = G.comp[int(np.argmin(d))]
        if c == G.main or c not in G.plate:
            print("[rim] no plate at", (x, y))
            continue
        G.plate[c].update(what)


def lip_near(G, x, y):
    """The point of the edge nearest to (x, y): position, height, direction into the hole, region."""
    q = min(G.lip, key=lambda e: math.hypot(e[0] - x, e[1] - y))
    u, _, _ = uv_of(np.array([q[0]]), np.array([q[1]]))
    a, b = at(u - 1.0, 0.0), at(u + 1.0, 0.0)
    t = Vector((float(b[0][0] - a[0][0]), float(b[1][0] - a[1][0]), 0.0)).normalized()
    n = Vector((-t.y, t.x, 0.0))
    if n.dot(Vector((CX - q[0], CY - q[1], 0))) < 0:
        n = -n
    return Vector(q[:3]), n, t, q[5]


def paint(surf, G):
    m = Mesh()

    def stripe(ax, ay, bx, by, w, mat="M_Rim_Paint"):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / 0.2))
        tx, ty = (bx - ax) / L, (by - ay) / L
        for i in range(n):
            quad = []
            for s, o in ((i, -1), (i + 1, -1), (i + 1, 1), (i, 1)):
                x, y = ax + tx * L * s / n - ty * o * w / 2, ay + ty * L * s / n + tx * o * w / 2
                z = surf.z(x, y)
                if z is None:
                    break
                quad.append((x, y, z + 0.006))
            if len(quad) == 4 and max(q[2] for q in quad) - min(q[2] for q in quad) < 0.16:
                m.add(quad, mat, [(q[0], q[1]) for q in quad])
    for x0, x1, ys in BAYS:
        for y in ys:
            stripe(x0, y, x1, y, 0.10)
    for x, a, b in ((28.2, 34.24, 51.43), (44.6, 34.4, 51.2)):
        stripe(x, a, x, b, 0.10)
    rng = random.Random(77)

    def stain(cx, cy, r, sq, mat):
        n = 16
        pts = []
        a0 = rng.uniform(0, 6)
        for i in range(n):
            a = math.tau * i / n
            q = r * (1 + 0.24 * math.sin(2 * a + a0) + 0.14 * math.sin(3 * a + 2 * a0) + rng.uniform(-.07, .07))
            x, y = cx + q * math.cos(a), cy + q * sq * math.sin(a)
            z = surf.z(x, y)
            if z is None:
                return
            pts.append((x, y, z + 0.004))
        c = (cx, cy, sum(q[2] for q in pts) / n)
        if max(q[2] for q in pts) - min(q[2] for q in pts) > 0.05:
            return
        for i in range(n):
            m.add([c, pts[i], pts[(i + 1) % n]], mat, [(0.5, 0.5), (0.5 + .5 * math.cos(math.tau * i / n), .5 + .5 * math.sin(math.tau * i / n)),
                                                       (0.5 + .5 * math.cos(math.tau * (i + 1) / n), .5 + .5 * math.sin(math.tau * (i + 1) / n))])
    for x0, x1, ys in BAYS:
        for ya, yb in zip(ys[:-1], ys[1:]):
            for _ in range(rng.randint(0, 3)):
                stain(rng.choice((x0 + 1.3, x1 - 1.3)) + rng.gauss(0, .25), (ya + yb) / 2 + rng.gauss(0, .2), rng.uniform(.08, .38), rng.uniform(.6, 1), "M_Rim_Oil")
    for _ in range(26):
        stain(rng.uniform(-1.5, 14), rng.uniform(17, 33), rng.uniform(.1, .45), rng.uniform(.6, 1), "M_Rim_Oil")
    # rubber: the car at the edge braked too late
    L, n, t, _ = lip_near(G, *CAR_A)
    fwd = (n + t * 0.10).normalized()
    lat = Vector((-fwd.y, fwd.x, 0))
    for o in (-0.72, 0.72):
        a, b = L - fwd * 7.6 + lat * (o - 0.22), L - fwd * 2.2 + lat * o
        stripe(a.x, a.y, b.x, b.y, 0.17, "M_Rim_Rubber")
    x0, x1, y0, y1 = HATCH
    for k in range(5):
        x = x0 + 0.35 + 0.9 * k
        stripe(x, y0 + 0.08, min(x + 1.0, x1), y1 - 0.08, 0.10)
    return m


def layout(G, surf, rng):
    B = {}

    def put(name, loc, axes, scale=1.0):
        B.setdefault(name, []).append(ue_tf(loc, axes, scale))

    # kerb stones between road and grass or path
    roads = [p for k, p in REGIONS if k == ROAD][:5]
    n_k = 0
    for poly in roads:
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            L = math.hypot(bx - ax, by - ay)
            tx, ty = (bx - ax) / L, (by - ay) / L
            ox, oy = ty, -tx                                               # outward of a counter-clockwise rectangle
            k = int(L / 0.915)
            for i in range(k):
                s = (i + 0.5) * L / k
                x, y = ax + tx * s, ay + ty * s
                if y < 0.35 or region_at(x + ox * 0.12, y + oy * 0.12)[0] == ROAD:
                    continue
                gate = region_at(x + ox * 0.12, y + oy * 0.12)[0] == PATH
                # the road's height, 25 cm out in it: near() takes the highest ground within 12 cm, and at 10 cm that was the grass
                e0 = surf.near(x - tx * 0.38 - ox * 0.25, y - ty * 0.38 - oy * 0.25)
                e1 = surf.near(x + tx * 0.38 - ox * 0.25, y + ty * 0.38 - oy * 0.25)
                if e0 is None or e1 is None or min(e0, e1) < -1.4:
                    continue
                _, v, _ = (float(q) for q in uv_of(np.array(x), np.array(y)))
                j = 1.0 + 5.0 * max(0.0, 1 - v / 6.0)
                fwd = Vector((tx, ty, 0)) + Vector((0, 0, (e1 - e0) / 0.76)) + Vector((ox, oy, 0)) * rng.gauss(0, 0.006 * j)
                z = (e0 + e1) / 2 + rng.gauss(0, 0.004 * j) - (0.025 if gate else 0.0)        # its top flush with the lawn, or with the path
                axes = frame(fwd, roll=rng.gauss(0, 0.8 * j))
                # local y points to the grass: outward is the left or the right of the walk round the rectangle
                if axes[1].dot(Vector((ox, oy, 0))) < 0:
                    axes = frame(-fwd, roll=rng.gauss(0, 0.8 * j))
                put("SM_Rim_Kerb_" + rng.choices("ABC", (6, 3, 2))[0], (x - ox * 0.02, y - oy * 0.02, z), axes)
                n_k += 1

    # the fence as it stands now, further back than the first one was
    def panels(pts, skip=(), turn=None):
        acc, seg = [0.0], []
        for a, b in zip(pts[:-1], pts[1:]):
            acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        P = lambda s: (float(np.interp(s, acc, [p[0] for p in pts])), float(np.interp(s, acc, [p[1] for p in pts])))
        n = int(acc[-1] / 3.5)
        for i in range(n):
            a, b = P(i * 3.5), P((i + 1) * 3.5)
            if i in skip:
                continue
            za, zb = surf.near(*a, 0.3), surf.near(*b, 0.3)
            if za is None or zb is None:
                continue
            fwd = Vector((b[0] - a[0], b[1] - a[1], zb - za))
            if turn and i in turn:                                          # a panel swung open on its last clip
                ang = math.radians(turn[i])
                f2 = Vector((fwd.x * math.cos(ang) - fwd.y * math.sin(ang), fwd.x * math.sin(ang) + fwd.y * math.cos(ang), 0))
                b2 = (a[0] + f2.x, a[1] + f2.y)
                zb = surf.near(*b2, 0.3) or za
                fwd, b = Vector((f2.x, f2.y, zb - za)), b2
            axes = frame(fwd, roll=rng.gauss(0, 1.3))
            c = Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 - 0.01))
            put("SM_City_Heras", c, axes)
            if i % 3 == 1:                                                  # a sign cable-tied to it, facing whoever comes
                away = Vector((c.x - CX, c.y - CY, 0))
                X, Y, Z = axes if axes[1].dot(away) < 0 else (-axes[0], -axes[1], axes[2])
                tilt = rng.gauss(0, 2.2)
                co, si = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
                X, Z = X * co + Z * si, Z * co - X * si
                put("SM_Rim_Sign_Danger" if i % 9 != 4 else "SM_Rim_Sign_Footpath", c + axes[2] * rng.uniform(1.22, 1.38) + axes[0] * rng.uniform(-.5, .5) - Y * 0.030, (X, Y, Z))
    us = np.arange(u_at(100.8, 6.4), U + u_at(53.9, 13.4), 0.5)
    fx, fy = at(us, 5.5 + 0.55 * noise1(us, 12.0, 301, U))
    panels(list(zip(fx.tolist(), fy.tolist())), skip=(23,))
    panels([(54.1, 0.45), (69.9, 0.45)], turn={2: 78.0})
    panels([(89.1, 0.45), (96.4, 0.45), (100.6, 6.0)])
    # what is left of the first cordon: it stood too close
    for (gx, gy, side) in ((87.6, 56.0, 1), (102.4, 22.4, -1), (57.2, 33.6, 1), (68.2, 55.4, -1)):
        L, n, t, _ = lip_near(G, gx, gy)
        t = t * side
        p = L - n * 0.32
        z = surf.z(p.x, p.y) or L.z
        a = math.radians(rng.uniform(48, 62))
        up = (n * math.cos(a) - Vector((0, 0, 1)) * math.sin(a))
        put("SM_City_Heras", (p.x, p.y, z + 0.05), (t, up.cross(t), up))
        a2 = math.radians(rng.uniform(70, 80))
        tw = math.radians(rng.uniform(16, 26))
        t2 = (t * math.cos(tw) - Vector((0, 0, 1)) * math.sin(tw)).normalized()
        up2 = (n * math.cos(a2) - Vector((0, 0, 1)) * math.sin(a2))
        up2 = (up2 - t2 * up2.dot(t2)).normalized()
        q = L + t * 3.3 + n * 0.15 + Vector((0, 0, -0.55))
        put("SM_City_Heras", q, (t2, up2.cross(t2), up2))
        # the third hangs from the second's clip, straight down
        t3 = Vector((0.0, 0.0, -1.0)) + n * 0.10 + t * 0.12
        t3.normalize()
        up3 = (t * 0.8 + n * 0.5 - t3 * (t * 0.8 + n * 0.5).dot(t3)).normalized()
        q3 = L + t * 5.3 + n * 0.75 + Vector((0, 0, -3.35))
        put("SM_City_Heras", q3, (t3, up3.cross(t3), up3))
    # one flat on its face, one leaning on a kerb
    for (x, y, yaw) in ((66.6, 3.6, 12.0), (109.4, 42.6, 70.0)):
        z = surf.near(x, y, 0.3)
        if z is not None:
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            t, up = Vector((c, s, 0.0)).normalized(), Vector((-s, c, -0.045)).normalized()
            put("SM_City_Heras", (x, y, z + 0.085), (t, up.cross(t), up))

    # broken plates of road that hinge down over the lip, or lie on the shelf below it
    kinds = {ROAD: "ABCD", PATH: "EF", GRASS: "GH", SOIL: "GH"}
    last = -9.0
    lips = sorted((float(uv_of(np.array([e[0]]), np.array([e[1]]))[0][0]), e) for e in G.lip if e[7] != "floor")
    for u, e in lips:
        if u - last < 1.0 or in_front(np.array([u]), 1.2)[0] or in_rope(np.array([u]), -0.6)[0]:
            continue
        if math.hypot(e[0] - CAR_A[0], e[1] - CAR_A[1]) < 2.6 or math.hypot(e[0] - CAR_B[0], e[1] - CAR_B[1]) < 3.0:
            continue
        if rng.random() < (0.74 if e[5] == GRASS else 0.40):
            last = u + (rng.uniform(0.0, 1.6) if e[5] == GRASS else -0.4)
            continue
        L, n, t, reg = lip_near(G, e[0], e[1])
        b = math.radians(rng.choice((rng.uniform(18, 45), rng.uniform(45, 84))))
        fwd = n * math.cos(b) - Vector((0, 0, 1)) * math.sin(b) + t * rng.uniform(-0.25, 0.25)
        side = Vector((0, 0, 1)) * math.cos(b) + n * math.sin(b)
        o = L - n * rng.uniform(0.1, 0.3) + Vector((0, 0, -rng.uniform(0.02, 0.30)))
        if reg == SOIL:
            reg = int(region_at(e[0] - n.x * 1.5, e[1] - n.y * 1.5)[0])
        put("SM_Rim_Slab_" + rng.choice(kinds[reg]), o, frame(fwd, side, rng.uniform(-14, 14)), rng.uniform(0.45, 1.1) if reg == GRASS else rng.uniform(0.7, 1.15))
        last = u + rng.uniform(0.3, 1.5)
    for c, p in G.plate.items():
        if p["soil"]:
            for _ in range(rng.randint(1, 3)):
                x, y = p["c"][0] + rng.uniform(-0.8, 0.8), p["c"][1] + rng.uniform(-0.8, 0.8)
                z = surf.z(x, y)
                if z is None or z < -1.7:
                    continue
                a = rng.uniform(0, math.tau)
                n = Vector((p["n"][0], p["n"][1], 0))
                up = (Vector((0, 0, 1)) + n * math.tan(math.radians(p["tilt"])) + Vector((rng.gauss(0, .16), rng.gauss(0, .16), 0))).normalized()
                put("SM_Rim_Slab_" + rng.choice(kinds[int(region_at(x, y)[0])]), (x, y, z + 0.10), frame((math.cos(a), math.sin(a), rng.gauss(0, .1)), up), rng.uniform(0.55, 0.9))
    # some stand on edge in the widest cracks
    for u in np.arange(UW1 + 2.0, UW0 - 2.0 + U, 1.7):
        if rng.random() < 0.62 or in_rope(np.array([u]), 1.0)[0]:
            continue
        ua = np.array([u])
        x, y = (float(q[0]) for q in at(ua, ring_v(1, ua)))
        z = surf.near(x, y, 0.35)
        if z is None:
            continue
        a, b = at(ua - 0.5, 1.5), at(ua + 0.5, 1.5)
        t = Vector((float(b[0][0] - a[0][0]), float(b[1][0] - a[1][0]), rng.uniform(-.12, .12))).normalized()
        th = math.atan2(y - CY, x - CX)
        out = Vector((math.cos(th), math.sin(th), 0))
        lean = math.radians(rng.uniform(38, 66))
        up = (out * math.sin(lean) + Vector((0, 0, 1)) * math.cos(lean)) * -1.0
        fwd = t * rng.choice((-1, 1))
        put("SM_Rim_Slab_" + rng.choice(kinds[int(region_at(x, y)[0])]), (x - fwd.x * 0.5, y - fwd.y * 0.5, z + 0.12), frame(fwd, -up, rng.uniform(-6, 6)), rng.uniform(0.35, 0.6))
    # rubble: thick along the lips and scarps, thinning out over the plates
    for _ in range(1500):
        u = np.array([rng.uniform(UW1 + 0.4, UW0 - 0.4 + U)])
        if rng.random() < 0.55:
            v = ring_v(1, u) + rng.gauss(0, 0.35)
        else:
            v = np.array([-0.2 + rng.expovariate(1 / 1.7)])
        if in_rope(u, 0.2)[0] and rng.random() < 0.8:
            continue
        if v[0] > 8 or v[0] < ring_v(0, u)[0] + 0.05:
            continue
        x, y = (float(q[0]) for q in at(u, v))
        z = surf.z(x, y)
        if z is None:
            continue
        big = rng.random() < 0.10
        a = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.35)))
        s = rng.uniform(0.75, 1.4) if big else min(0.8, 0.16 + rng.expovariate(1 / 0.17))
        put("SM_Rim_Chunk_" + rng.choice("ABCDEF"), (x, y, z - 0.02 * s), frame(a, (rng.gauss(0, .4), rng.gauss(0, .4), 1)), s)
    for _ in range(520):
        u = np.array([rng.uniform(UW1 + 0.4, UW0 - 0.4 + U)])
        k = rng.random()
        v = (ring_v(1, u) if k < 0.5 else ring_v(2, u) if k < 0.68 else ring_v(0, u) + 0.4) + rng.gauss(0, 0.22)
        x, y = (float(q[0]) for q in at(u, v))
        z = surf.near(x, y, 0.2)
        if z is not None and z > -1.4 and not (in_rope(u, 0.2)[0] and rng.random() < 0.6):
            put("SM_Rim_Crumbs_" + rng.choice("ABC"), (x, y, z - 0.004), frame((rng.gauss(0, 1), rng.gauss(0, 1), 0)), rng.uniform(0.6, 1.3))

    # the two cars at the edge, and the ones still in their bays
    L, n, t, _ = lip_near(G, *CAR_A)
    fwd = (n + t * 0.10).normalized()
    rear = L - fwd * 2.35
    zr, pit = surf.near(rear.x, rear.y, 0.2), math.radians(11.0)
    d = fwd * math.cos(pit) - Vector((0, 0, 1)) * math.sin(pit)
    c = Vector((rear.x, rear.y, zr)) + d * 1.28
    put("SM_City_CarMilano", c, frame(d, roll=-2.0))
    car_a = [round(q, 2) for q in c]
    L, n, t, _ = lip_near(G, *CAR_B)
    fwd = (n - t * 0.22).normalized()
    pit = math.radians(29.0)
    d = fwd * math.cos(pit) - Vector((0, 0, 1)) * math.sin(pit)
    c = L + Vector((0, 0, 0.02)) - d * 0.35 - Vector((0, 0, 1)) * 0.10
    put("SM_City_CarSedan", c, frame(d, roll=5.0))
    for name, x, y, yaw in MORE_CARS:
        z = surf.near(x, y, 0.5)
        a = math.radians(yaw + rng.uniform(-1.5, 1.5))
        e = 1.3
        z0, z1 = surf.near(x - math.cos(a) * e, y - math.sin(a) * e, .2) or z, surf.near(x + math.cos(a) * e, y + math.sin(a) * e, .2) or z
        put("SM_City_" + name, (x, y, (z0 + z1) / 2), frame((math.cos(a) * 2 * e, math.sin(a) * 2 * e, z1 - z0)))

    # the lamp column, torn out with its foot
    u = u_at(*LAMP)
    L, n, t, _ = lip_near(G, *LAMP)
    z = surf.z(*LAMP)
    ln = math.radians(27.0)
    up = (Vector((0, 0, 1)) * math.cos(ln) + (n * 0.95 + t * 0.2).normalized() * math.sin(ln)).normalized()
    ax = up.orthogonal().normalized()
    ax = (t - up * t.dot(up)).normalized()
    lamp = Vector((LAMP[0], LAMP[1], z + 0.06))
    put("SM_City_Lamp", lamp, (ax, up.cross(ax), up))
    put("SM_Rim_LampFoot", lamp, (ax, up.cross(ax), up))
    for x, y in MANHOLES:
        z = float(base_z(np.array(x), np.array(y))) + (0.09 if region_at(x, y)[0] == GRASS else 0.0)
        put("SM_Rim_Manhole", (x, y, z + 0.015), frame((math.cos(x), math.sin(x), 0.02)))
    for x, y in DRAINS:
        L, n, t, _ = lip_near(G, x, y)
        put("SM_Rim_DrainPipe", L - n * 0.75 + Vector((0, 0, -rng.uniform(0.75, 0.95))), frame(n + Vector((0, 0, -0.07)) + t * rng.uniform(-.2, .2)))
    out = {"note": "THE DROP: what stands on the broken ground round the hole; Unreal cm: [x, y, z, pitch, yaw, roll, scale]. Made by blender/td_rim_ground.py",
           "batches": B, "kerbs": n_k, "cars": {"a": car_a}, "lamp": [round(q, 3) for q in lamp] + [round(q, 4) for q in up]}
    return out


def street(rng):
    """Low Bank's streets: kerb stones along every pavement within 330 m, iron covers in road and pavement. Unreal cm as above."""
    B = {}
    XS, YS, YF, CURB = LB["XS"], LB["YS"], LB["YF"], LB["CURB"]

    def put(name, loc, axes, scale=1.0):
        B.setdefault(name, []).append(ue_tf(loc, axes, scale))

    def top(x, y):
        if y < 0.01 and PAVE_X[0] <= x <= PAVE_X[1] and y > -3.01:
            return float(pave_top(np.array(x), np.array(y)))
        if abs(x + 26.0) < 0.3 and MOUTH[0] - 0.9 < y < MOUTH[1] + 0.9:
            return 0.15 - 0.122 * float(np.clip(min(y - MOUTH[0] + 0.9, MOUTH[1] + 0.9 - y) / 0.9, 0, 1))
        return 0.15
    lines = []
    for yy in (YS, YF):
        for ya, yb in zip(yy[:-1], yy[1:]):
            for xa, xb in zip(XS[:-1], XS[1:]):
                x0, x1, y0, y1 = xa + CURB, xb - CURB, ya + CURB, yb - CURB
                lines += [((x0, y0), (x1, y0)), ((x1, y0 + .15), (x1, y1 - .15)), ((x1, y1), (x0, y1)), ((x0, y1 - .15), (x0, y0 + .15))]
    for (ax, ay), (bx, by) in lines:
        L = math.hypot(bx - ax, by - ay)
        tx, ty = (bx - ax) / L, (by - ay) / L
        k = int(L / 0.912)
        for i in range(k):
            s = (i + 0.5) * L / k
            x, y = ax + tx * s, ay + ty * s
            if math.hypot(x - 40.0, y - 0.0) > 330:
                continue
            z = top(x, y)
            slope = (top(x + tx * .4, y + ty * .4) - top(x - tx * .4, y - ty * .4)) / 0.8
            hole = max(0.0, 1.0 - math.hypot(x - 79.0, y + 3.0) / 24.0)
            j = 1.0 + 2.5 * hole
            odd = rng.random() < 0.05 + 0.1 * hole
            dz = rng.gauss(0, 0.0022 * j) - (rng.uniform(0.004, 0.018) if odd else 0.0)
            out = 0.006 + abs(rng.gauss(0, 0.002 * j)) + (rng.uniform(0, 0.012) if odd else 0.0)
            fwd = Vector((tx, ty, slope + rng.gauss(0, 0.0025 * j)))
            put("SM_Rim_KerbWide_" + rng.choices("ABC", (6, 3, 1.4))[0], (x + ty * out, y - tx * out, z - 0.15 + 0.003 + dz), frame(fwd, roll=rng.gauss(0, 0.5 * j)))

    def clear(x, y):
        return not (26.0 < x < 34.0 and -12.0 < y < -2.0) and math.hypot(x - 7.8, y + 1.6) > 2.0
    for kind, cs, cross in (("x", XS, YS + YF), ("y", YS + YF, XS)):
        for c in cs:
            lo, hi = min(cross), max(cross)
            s, n = lo + 13.0, 0
            while s < hi - 8.0:
                n += 1
                d = rng.choice((-1.5, 1.5, -2.0, 2.0, 0.55)) + rng.uniform(-.2, .2)
                x, y = (c + d, s) if kind == "x" else (s, c + d)
                if min(abs(s - q) for q in cross) > 7.0 and math.hypot(x - 40, y) < 330 and clear(x, y) and not (LB["RIVER_Y"][0] - 6 < y < LB["RIVER_Y"][1] + 6):
                    a = rng.uniform(0, math.tau)
                    z = float(base_z(np.array(x), np.array(y))) if X0 < x < X1 and Y0 < y < Y1 else 0.0
                    put("SM_Rim_CoverDouble" if rng.random() < 0.68 else "SM_Rim_CoverRound", (x, y, z), frame((1, 0, 0) if kind == "y" else (0, 1, 0)))
                s += rng.uniform(31.0, 58.0)
            for side in (-1, 1):
                s = lo + 9.0
                while s < hi - 6.0:
                    x, y = (c + side * 4.42, s) if kind == "x" else (s, c + side * 4.42)
                    ok = min(abs(s - q) for q in cross) > 8.0 and math.hypot(x - 40, y) < 330 and clear(x, y) and not (LB["RIVER_Y"][0] - 6 < y < LB["RIVER_Y"][1] + 6)
                    if ok:
                        put("SM_Rim_Stopcock" if rng.random() < 0.7 else "SM_Rim_StopcockGas", (x, y, top(x, y) + 0.0015), frame((1, 0, 0) if kind == "y" else (0, 1, 0)), 1.0)
                        if rng.random() < 0.17:                               # a chamber cover takes the place of one slab
                            d = side * rng.choice((5.1, 5.7, 6.3))
                            x, y = (c + d, s + 2.0) if kind == "x" else (s + 2.0, c + d)
                            x, y = (math.floor(x / 0.6) + 0.5) * 0.6, (math.floor(y / 0.6) + 0.5) * 0.6
                            if not (PAVE_X[0] < x < PAVE_X[1] and -3.0 < y < 0.0) and clear(x, y):
                                put("SM_Rim_CoverSquare", (x, y, 0.15), frame((1, 0, 0)))
                    s += rng.uniform(5.0, 13.0)
    return B


def estate_info(G, surf):
    """Where others may plant or work, in Unreal cm."""
    grass = [r for k, r in REGIONS if k == GRASS][0]
    spots = []
    for x, y, r in TREE_SPOTS:
        z = surf.near(x, y, 0.2)
        if z is not None:
            spots.append([round(x * 100), round(-y * 100), round(z * 100, 1)])
    hard = [[round(p[0][0] * 100), round(-p[2][1] * 100), round(p[2][0] * 100), round(-p[0][1] * 100)] for k, p in REGIONS if k in (ROAD, PATH)]
    lawns = []
    for x0, x1, y0, y1 in ((-22.5, -10.5, 1.0, 33.5), (-9.0, -3.0, 0.6, 13.2), (19.2, 25.6, 0.6, 13.2), (28.4, 34.6, 0.6, 13.2), (-7.0, 25.4, 15.8, 16.2), (28.3, 52.0, 16.0, 33.2),
                           (-7.0, 9.8, 34.2, 64.0), (-22.5, -10.0, 54.0, 64.0), (106.2, 117.6, 0.6, 64.2), (66.2, 111.6, 74.4, 87.6), (-22.5, 17.6, 70.4, 71.9), (28.2, 63.6, 70.4, 71.9)):
        z = surf.near((x0 + x1) / 2, (y0 + y1) / 2, 0.3)
        lawns.append([round(x0 * 100), round(-y1 * 100), round(x1 * 100), round(-y0 * 100), round((z or 0.09) * 100, 1)])
    L, n, t, _ = lip_near(G, 63.0, 7.9)
    zs = [surf.z(x, y) for x in np.arange(59.4, 64.41, 1.0) for y in np.arange(1.6, 5.61, 1.0)]
    rope = {"lip": [round(L.x * 100), round(-L.y * 100), round(L.z * 100, 1)], "into_hole": [round(n.x, 3), round(-n.y, 3)],
            "stand": [5940, -560, 6440, -160], "stand_z": [round(min(zs) * 100, 1), round(max(zs) * 100, 1)]}
    return {"tree_spots": spots, "grass": lawns, "hard": hard, "rope_site": rope}


def finished():
    """The plan, the mesh and a surface to stand things on: always the same ones, also for the other rim scripts."""
    rng = random.Random(SEED)
    P, _ = build_plan(rng)
    G = Ground(P)
    move_plates(G, rng)
    by_hand(G)
    m = Mesh()
    build_tops(G, m)
    build_walls(G, m, rng)
    return G, m, Surface(m)


def heights(G, surf):
    """export/rim/TD_Rim_Heights.json: the finished ground every 50 cm, for whoever plants or places things on it."""
    step = 0.5
    xs, ys = np.arange(X0 + 0.25, 118.0, step), np.arange(0.25, Y1, step)
    gx, gy = np.meshgrid(xs, ys)
    kind = region_at(gx.ravel(), gy.ravel())
    _, v, _ = uv_of(gx.ravel(), gy.ravel())
    mud = mud_at(gx.ravel(), gy.ravel(), v)
    z = []
    for x, y in zip(gx.ravel().tolist(), gy.ravel().tolist()):
        q = surf.z(x, y)
        z.append(None if q is None or q < -1.5 else round(q * 100))
    with open(os.path.join(OUT, "TD_Rim_Heights.json"), "w") as f:
        json.dump({"note": "THE DROP: the estate's ground, Unreal cm. Row after row: x = x0 + i * step, y = y0 - j * step (j counts north). z: height, null over the hole; "
                           "kind: 0 asphalt, 1 grass, 2 concrete path; mud: how bare the grass is, 0 to 9; edge: metres to the hole's edge",
                   "x0": round(xs[0] * 100), "y0": round(-ys[0] * 100), "step": step * 100, "nx": len(xs), "ny": len(ys), "z": z,
                   "kind": "".join(str(int(k)) for k in kind), "mud": "".join(str(int(min(9, m * 10))) for m in mud),
                   "edge": [round(float(q)) for q in np.clip(v, -99, 99)]}, f)


def main():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    only = sys.argv[1:]                                                # "crust": nothing but the broken edge
    G, m, surf = finished()
    if "crust" not in only:
        pav = paving(random.Random(SEED + 1))
    groups = {}
    for k, w in enumerate(m.at):
        _, v, _ = uv_of(np.array(w[0]), np.array(w[1]))
        if v < 15.5:
            a = int((math.degrees(math.atan2(w[1] - CY, w[0] - CX)) + 180.0) / 45.0) % 8
            groups.setdefault("SM_Rim_Edge_%02d" % a, []).append(k)
        else:
            groups.setdefault("SM_Rim_Estate_%02d" % (int((w[0] - X0) / 51.0) + 3 * int((w[1] - Y0) / 50.0)), []).append(k)
    rep = {}
    for ob in soil_tiles(G.crust, *G.crust_soil):
        rep[ob.name] = [len(ob.data.polygons), export_soil(ob, HOLE_OUT)]
    for name, faces in sorted(groups.items()):
        if "crust" in only and "_Edge_" not in name:
            continue
        ob = to_object(name, m, faces)
        rep[name] = [len(ob.data.polygons), export([ob], name)]
    if "crust" in only:
        if "blend" in only:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "_rim_check.blend"))
        print("@@JSON@@" + json.dumps({"meshes": rep}))
        return
    for name, mm in (("SM_Rim_GroundFar", ground_far()), ("SM_Rim_Slabs", city_slabs()), ("SM_Rim_Paving", pav), ("SM_Rim_Paint", paint(surf, G))):
        ob = to_object(name, mm, range(len(mm.f)))
        rep[name] = [len(ob.data.polygons), export([ob], name)]
    data = layout(G, surf, random.Random(SEED + 2))
    data.update(estate_info(G, surf))
    lips = []
    for e in G.lip[::9]:
        L, n, t, reg = lip_near(G, e[0], e[1])
        u = float(uv_of(np.array([e[0]]), np.array([e[1]]))[0][0])
        if not in_front(np.array([u]), 0.8)[0]:
            lips.append([round(q, 3) for q in L] + [round(n.x, 3), round(n.y, 3), int(reg), round(u, 2), int(bool(in_rope(np.array([u]), -0.5)[0]))])
    data["lips_m"] = lips
    data["street"] = street(random.Random(SEED + 3))
    data["world"] = sorted(rep)
    heights(G, surf)
    with open(os.path.join(OUT, "TD_Rim_Layout.json"), "w") as f:
        json.dump(data, f)
    if "blend" in only:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "_rim_check.blend"))
    print("@@JSON@@" + json.dumps({"meshes": rep, "counts": {k: len(v) for k, v in list(data["batches"].items()) + list(data["street"].items())}, "rope": data["rope_site"], "plates": len(G.plate)}))


if __name__ == "__main__":
    main()
