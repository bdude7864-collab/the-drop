# ==========================================================================
#  THE DROP  -  mission 1.1: the steel of the Graybridge bridge, as a kit (Blender 5.3).
#
#  A 1930s riveted stiffening truss the way it was fabricated: chords of two web plates and four angles, laced top and
#  bottom with stay plates by the nodes; posts of four laced angles; diagonals of two built-up channels; gusset plates
#  inside the webs; plate-girder floor beams with stiffeners; rolled stringers; double-angle laterals. Every rivet is a
#  rivet. Panels are 6 m; the placement is in blender/td_bridge_layout.py, the numbers both use are here.
#
#      blender -b --factory-startup -P blender/td_bridge_kit.py -- [export] [only=Name,Name] [preview=out.png]
#
#  Writes export/bridge/SM_GB_*.fbx. Prints @@JSON@@{...}. Blender axes as in td_m1_graybridge.py: X along the span, Z up,
#  metres; a truss module's y is measured from the truss's centre line, its z is the height above the level's zero.
# ==========================================================================
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_bridge_core as tk  # noqa: E402
from td_bridge_core import Stack, frame, frames_on  # noqa: E402

EXPORT = os.environ.get("TD_GB_OUT") or os.path.normpath(os.path.join(HERE, "..", "export", "bridge"))
SLOTS = ["M_GB_Paint", "M_GB_Concrete", "M_GB_Galv", "M_GB_Timber", "M_GB_Twig", "M_GB_Lime", "M_GB_Drop", "M_GB_Asphalt", "M_GB_Stone", "M_GB_Cable",
         "M_GB_Marks", "M_GB_Rubber", "M_GB_Sheet", "M_GB_LampGlass", "M_GB_Orange", "M_GB_Webbing", "M_GB_Line", "M_GB_Collision", "M_GB_LineYellow", "M_GB_Signs"]
PAINT, CONC, GALV, TIMBER, TWIG, LIME, DROP, ASPH, STONE, CABLE, MARKS, RUBBER, SHEET, GLASS, ORANGE, WEB, LINE, COLL, YELLOW, SIGNS = range(len(SLOTS))

PANEL = 6.0
BOT0, BOT1 = 23.95, 24.50            # bottom chord, over its lacing
TOP0, TOP1 = 29.00, 29.55            # top chord
YF = 0.32                            # half width over the flanges: the outer edge the rope runs over (y 9.92)
YW = 0.215                           # inner face of a chord's web; the gussets lie inside it
TW, TA, TG = 0.012, 0.012, 0.016     # web, angle and gusset thickness
YP = YW - TG                         # the outer face of posts and diagonals, against the gussets
SLAB0, DECK, WALK = 29.70, 30.00, 30.18
PITCH = 0.09                         # rivet pitch
MID_B, MID_T = (BOT0 + BOT1) / 2, (TOP0 + TOP1) / 2

RIV = tk.rivet()
RIV_S = tk.rivet(segs=8, rings=2)    # where nobody gets close


def pitch(a, b, p):
    n = max(1, int(round((b - a) / p)))
    return np.linspace(a, b, n + 1)


def rivets(s, pts, normal, seed, tpl=None, jitter=0.7):
    """Heads on these points, some much worse than others; each is remembered, so that the plate round it can rust with it."""
    P = np.asarray(pts, float).reshape(-1, 3)
    if not len(P):
        return
    bad = np.random.default_rng(abs(int(seed)) + 77).uniform(0, 1, len(P)) ** 2.6
    s.many(tpl or RIV, frames_on(P, normal, seed, tilt=0.03, size=0.04), seed, bad=bad * jitter)
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    s.riv.append(np.column_stack((P, np.broadcast_to(n, P.shape), bad)))


def bolt(c=(0.12, 0.05, 0.0, 1.0), mat=GALV, stub=0.012, r=0.0195, h=0.014):
    """A high-strength bolt's nut end: washer, hexagon, thread."""
    s = Stack()
    s.add(tk.prism(20, 0.023, 0.0, 0.004, c, mat, bev=0.0008))
    s.add(tk.prism(6, r, 0.004, 0.004 + h, c, mat, bev=0.0022))
    if stub:
        s.add(tk.prism(10, 0.011, 0.004 + h, 0.004 + h + stub, c, mat, bev=0.0015, smooth=True))
    return s.join()


BOLT = bolt()


# ------------------------------------------------------------------ chords
def chord(top, splice=None, seed=1):
    """6 m of chord from panel point to panel point. top: with a cover plate. splice: x of a field splice."""
    z0, z1 = (TOP0, TOP1) if top else (BOT0, BOT1)
    a0, a1 = z0 + 0.012, z1 - 0.012                     # the backs of the angles; lacing and stay plates lie on them
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    xs = pitch(0.05, PANEL - 0.05, PITCH)
    fine = np.concatenate((xs, (xs[1:] + xs[:-1]) / 2))
    cuts = [0.0, PANEL] if splice is None else [0.0, splice - 0.002, splice + 0.002, PANEL]
    for xa, xb in zip(cuts[::2], cuts[1::2]):
        for sy in (-1, 1):
            y = sorted((sy * YW, sy * (YW + TW)))
            s.add(tk.box((xa, y[0], a0 + 0.004), (xb, y[1], a1 - 0.004), 0.1, uvoff=(r.uniform(0, 5), r.uniform(0, 5)), edge=0.2,
                         at={0: fine, 2: [a0 + q for q in (0.052, 0.092, 0.115, 0.15, 0.20, 0.263, 0.326, 0.376, 0.411, 0.434, 0.474)]}))
            for z, sz in ((a0, 1), (a1, -1)):
                part = tk.extrude(tk.angle(YF - YW - TW, 0.090, TA, sy, sz), xa, xb, 0.12, uvoff=(r.uniform(0, 5), r.uniform(0, 5)), xs=fine)
                s.add(part, tr(0, sy * (YW + TW), z))
    # rivets through the angles into the webs: outside always, inside where the lacing lets you see them
    for sy in (-1, 1):
        for z in (a0 + 0.052, a1 - 0.052):
            rivets(s, [(x, sy * (YW + TW + TA), z) for x in xs], (0, sy, 0), seed + int(z * 10) + sy)
            if not top:
                rivets(s, [(x, sy * YW, z) for x in xs], (0, -sy, 0), seed + 40 + int(z * 10) + sy, RIV_S)
    g = YW + TW + 0.055                                 # the gauge line in the outstanding legs
    faces = [(a0, -1), (a1, 1)]
    ends = [(0.56, 1.16), (4.84, 5.44)]
    if splice is not None:
        ends.append((splice - 0.42, splice + 0.42))
    for z, sz in faces:
        if top and sz > 0:                              # the cover plate
            s.add(tk.box((0.0, -YF, z), (PANEL, YF, z + 0.012), (0.12, 0.10, 0.1), uvoff=(1.3, 2.1)))
            for sy in (-1, 1):
                rivets(s, [(x, sy * g, z + 0.012) for x in pitch(0.06, PANEL - 0.06, 0.12)], (0, 0, 1), seed + 7 + sy, RIV_S)
            continue
        lo, hi = (z, z + 0.012) if sz > 0 else (z - 0.012, z)
        for xa, xb in ends:                             # stay plates
            px = pitch(xa + 0.05, xb - 0.05, PITCH)
            s.add(tk.box((xa, -YF + 0.004, lo), (xb, YF - 0.004, hi), 0.09, uvoff=(r.uniform(0, 5), r.uniform(0, 5)),
                         at={0: np.concatenate((px, (px[1:] + px[:-1]) / 2)), 1: [q * v for q in (-1, 1) for v in (g, g - 0.03, 0.18, 0.10, 0.03)]}))
            for sy in (-1, 1):
                rivets(s, [(x, sy * g, hi if sz > 0 else lo) for x in px], (0, 0, sz), seed + 11 + sy + sz)
        run = sorted(ends)
        for (_, xa), (xb, _) in zip(run, run[1:]):      # single lacing between them
            n = max(2, int(round((xb - xa) / 0.33)))
            step = (xb - xa) / n
            L = math.hypot(step, 2 * g)
            bar = tk.strap(L, 0.060, 0.010)
            Ms = []
            for i in range(n):
                sy = 1 if i % 2 else -1
                p0 = (xa + i * step, -sy * g, z + (0.010 if sz > 0 and i % 2 else 0.0) - (0.010 * (1 + i % 2) if sz < 0 else 0.0))
                Ms.append(frame(p0, (step, 2 * sy * g, 0), (0, 0, 1)))
            s.many(bar, Ms, seed + 21 + sz, 0.5)
            pts = [(xa + i * step, (-1 if i % 2 else 1) * g, z + sz * 0.020) for i in range(n + 1)]
            rivets(s, pts, (0, 0, sz), seed + 23 + sz)
    if splice is not None:                              # a field splice: plates on the webs, and where rivets were lost, bolts
        for sy in (-1, 1):
            y = sorted((sy * (YW + TW), sy * (YW + TW + 0.014)))
            s.add(tk.box((splice - 0.45, y[0], a0 + 0.096), (splice + 0.45, y[1], a1 - 0.096), 0.044, uvoff=(r.uniform(0, 5), r.uniform(0, 5)), edge=0.55))
            pts = [(splice + q * (0.06 + 0.088 * k), sy * (YW + TW + 0.014), a0 + 0.096 + 0.045 + 0.081 * j) for q in (-1, 1) for k in range(5) for j in range(4) if a0 + 0.141 + 0.081 * j < a1 - 0.12]
            new = r.uniform(0, 1, len(pts)) < (0.22 if sy > 0 else 0.1)
            rivets(s, [p for p, b in zip(pts, new) if not b], (0, sy, 0), seed + 31 + sy, jitter=1.0)
            s.many(BOLT, frames_on([p for p, b in zip(pts, new) if b], (0, sy, 0), seed + 33), seed + 33, 0.25)
    p = s.join()
    # rust weeps out of the lacing's rivets, the joints and a bad rivet here and there
    dr = [(x, 0, a1 - 0.052, k, 0.022, 0.16) for x, k in zip(r.uniform(0.2, 5.8, 16), r.uniform(0.3, 1.0, 16))]
    dr += [(x, 0, a0 + 0.10, 0.8, 0.03, 0.10) for x in r.uniform(0.2, 5.8, 6)]
    if splice is not None:
        dr += [(splice + q * 0.45, 0, a1 - 0.10, 0.9, 0.03, 0.25) for q in (-1, 1)] + [(splice, 0, a1 - 0.05, 1.0, 0.02, 0.4)]
    return tk.weather(p, seed=seed, drips=dr)


def tr(x, y, z):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


# ------------------------------------------------------------------ posts and diagonals
def post(seed=3):
    """Four angles laced across: from inside the bottom chord to inside the top chord."""
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    z0, z1 = BOT0 + 0.05, TOP1 - 0.05
    L = z1 - z0
    up = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1.0]])          # the section's X becomes Z
    for sx in (-1, 1):
        for sy in (-1, 1):
            # leg a (y) goes inwards, leg b (local z = bridge -x or +x) lies in the face
            part = tk.extrude(tk.angle(0.075, 0.090, 0.010, -sy, sx), 0.0, L, 0.10, uvoff=(r.uniform(0, 5), r.uniform(0, 5)))
            M = np.array([[0, 0, 1, sx * 0.005], [0, 1, 0, sy * YP], [1, 0, 0, z0], [0, 0, 0, 1.0]])
            s.add(part, M)
    g = YP - 0.045
    zs0, zs1 = BOT1 + 0.62, TOP0 - 0.62
    n = int(round((zs1 - zs0) / 0.20))
    step = (zs1 - zs0) / n
    bar = tk.strap(math.hypot(step, 2 * g), 0.055, 0.010)
    Ms = []
    for i in range(n):
        sy = 1 if i % 2 else -1
        Ms.append(frame((-0.005, -sy * g, zs0 + i * step), (0, 2 * sy * g, step), (1, 0, 0)))
    s.many(bar, Ms, seed, 0.5)
    pts = [(-1 if i % 2 else 1, zs0 + i * step) for i in range(n + 1)]
    for sx in (-1, 1):
        rivets(s, [(sx * 0.015, sy * g, z) for sy, z in pts], (sx, 0, 0), seed + sx)
    for za, zb in ((BOT0 + 0.06, zs0 - 0.03), (zs1 + 0.03, TOP1 - 0.06)):                   # tie plates at the ends
        s.add(tk.box((-0.005, -YP + 0.012, za), (0.005, YP - 0.012, zb), 0.09, bev=0.001))
        for sx in (-1, 1):
            for sy in (-1, 1):
                rivets(s, [(sx * 0.015, sy * g, z) for z in pitch(max(za, BOT1) + 0.05, min(zb, TOP0) - 0.05, 0.09)], (sx, 0, 0), seed + 5 + sx * 2 + sy)
    p = s.join()
    return tk.weather(p, seed=seed, drips=[(0.0, 0, z, 0.7, 0.05, 0.3) for z in (28.2, 26.6)])


DIAG_A = math.atan2(MID_T - MID_B, PANEL)
DIAG_L = math.hypot(PANEL, MID_T - MID_B)


def diagonal(seed=5):
    """Two built-up channels, toes in, laced top and bottom. Along local X from node centre to node centre."""
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    xa, xb = 0.50, DIAG_L - 0.50
    h = 0.15
    xr = pitch(xa + 0.05, xb - 0.05, 0.11)
    fine = np.concatenate((xr, (xr[1:] + xr[:-1]) / 2))
    for sy in (-1, 1):
        y = sorted((sy * YP, sy * (YP - 0.010)))
        s.add(tk.box((xa, y[0], -h), (xb, y[1], h), 0.1, uvoff=(r.uniform(0, 5), r.uniform(0, 5)), at={0: fine, 2: [-h + 0.04, -h + 0.075, -0.03, 0.03, h - 0.075, h - 0.04]}))
        for sz in (-1, 1):
            part = tk.extrude(tk.angle(0.075, 0.065, 0.009, -sy, -sz), xa, xb, 0.12, uvoff=(r.uniform(0, 5), r.uniform(0, 5)))
            s.add(part, tr(0, sy * (YP - 0.010), sz * h))
            rivets(s, [(x, sy * YP, sz * (h - 0.040)) for x in xr], (0, sy, 0), seed + sy + 3 * sz)
    g = YP - 0.010 - 0.045
    for sz in (-1, 1):
        for a, b in ((xa + 0.35, xa + 0.80), (xb - 0.80, xb - 0.35)):
            z = sorted((sz * h, sz * (h + 0.009)))
            s.add(tk.box((a, -YP + 0.004, z[0]), (b, YP - 0.004, z[1]), 0.09))
            for sy in (-1, 1):
                rivets(s, [(x, sy * g, sz * (h + 0.009)) for x in pitch(a + 0.045, b - 0.045, 0.09)], (0, 0, sz), seed + 9 + sy + sz)
        a, b = xa + 0.86, xb - 0.86
        n = int(round((b - a) / 0.20))
        step = (b - a) / n
        bar = tk.strap(math.hypot(step, 2 * g), 0.050, 0.009)
        Ms = []
        for i in range(n):
            sy = 1 if i % 2 else -1
            z = sz * h + (0.009 * (i % 2) if sz > 0 else -0.009 * (1 + i % 2))
            Ms.append(frame((a + i * step, -sy * g, z), (step, 2 * sy * g, 0), (0, 0, 1)))
        s.many(bar, Ms, seed + 13 + sz, 0.5)
        rivets(s, [(a + i * step, (-1 if i % 2 else 1) * g, sz * (h + 0.018)) for i in range(n + 1)], (0, 0, sz), seed + 17 + sz)
    return s.join()


def diagonal_at(down, seed):
    """The diagonal in place in its panel: down from the top node at 0 to the bottom node at 6 m, or up."""
    c, q = math.cos(DIAG_A), math.sin(DIAG_A)
    M = np.array([[c, 0, q, 0], [0, 1, 0, 0], [-q, 0, c, MID_T], [0, 0, 0, 1.0]]) if down else np.array([[c, 0, -q, 0], [0, 1, 0, 0], [q, 0, c, MID_B], [0, 0, 0, 1.0]])
    s = Stack()
    s.add(diagonal(seed), M)
    p = s.join()
    return tk.weather(p, seed=seed, drips=())


# ------------------------------------------------------------------ gussets, with the rivets that hold the node together
def gusset(major, top, seed=7):
    """Both plates of a node and every rivet head on them. Drawn for the bottom chord and turned over for the top one."""
    mid = MID_B
    if major:
        poly = [(-1.05, BOT0 + 0.07), (1.05, BOT0 + 0.07), (1.05, BOT1 + 0.12), (0.74, 25.16), (0.24, 25.38), (-0.24, 25.38), (-0.74, 25.16), (-1.05, BOT1 + 0.12)]
    else:
        poly = [(-0.42, BOT0 + 0.07), (0.42, BOT0 + 0.07), (0.42, BOT1 + 0.06), (0.20, 25.02), (-0.20, 25.02), (-0.42, BOT1 + 0.06)]
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    P = np.asarray(poly)

    def on_plate(x, z, m=0.045):
        return all((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) > m * math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, np.roll(P, -1, 0)))
    wx = P[:, 0].max()
    for sy in (-1, 1):
        s.add(tk.plate(poly, TG, 0.034, uvoff=(r.uniform(0, 5), r.uniform(0, 5)), edge=0.60), tr(0, YW - TG if sy > 0 else -YW, 0))
        web = [(x, z) for x in pitch(-wx + 0.05, wx - 0.05, PITCH) for z in (mid - 0.092, mid, mid + 0.092)]
        rivets(s, [(x, sy * (YW + TW), z) for x, z in web], (0, sy, 0), seed + sy, jitter=0.9)                          # through the chord's web
        face = [(sx * 0.050, z) for sx in (-1, 1) for z in pitch(BOT1 + 0.09, P[:, 1].max() - 0.06, 0.08)]              # the post
        if major:                                                                                                    # the two diagonals
            c, q = math.cos(DIAG_A), math.sin(DIAG_A)
            for sx in (-1, 1):
                for v in (-0.110, -0.038, 0.038, 0.110):
                    for u in np.arange(0.50, 1.40, 0.080):
                        x, z = sx * (u * c) - sx * v * q, mid + u * q + v * c
                        if z > BOT1 + 0.05 and abs(x) > 0.135 and on_plate(x, z):
                            face.append((x, z))
        rivets(s, [(x, sy * YW, z) for x, z in face if on_plate(x, z, 0.03)], (0, sy, 0), seed + 3 + sy, jitter=0.9)
        # packing plates between the member and the far side show as a second edge inside
        s.add(tk.box((-0.10, (YP - 0.008) if sy > 0 else -YP, BOT1 - 0.2), (0.10, YP if sy > 0 else -(YP - 0.008), P[:, 1].max() - 0.05), 0.1))
    p = s.join()
    dr = [(x, 0, BOT1 + 0.5, k, 0.03, 0.35) for x, k in ((-0.05, 0.9), (0.05, 0.5))]
    if major:
        dr += [(-0.72, 0, 25.15, 0.7, 0.05, 0.4), (0.80, 0, 25.0, 0.9, 0.04, 0.4)]
    dr += [(x, 0, mid + 0.092, k, 0.02, 0.12) for x, k in zip(r.uniform(-wx, wx, 7), r.uniform(0.5, 1.0, 7))]
    if top:
        p.v[:, 2] = MID_B + MID_T - p.v[:, 2]
        p.q, p.t = p.q[:, ::-1], p.t[:, ::-1]
        dr = [(-0.05, 0, 28.9, 0.8, 0.03, 0.5), (0.06, 0, 28.9, 0.5, 0.03, 0.3), (0.5, 0, 28.95, 0.7, 0.05, 0.4), (-0.6, 0, 28.95, 0.9, 0.04, 0.5)]
    return tk.weather(p, seed=seed, drips=dr)


# ------------------------------------------------------------------ the floor: beams, stringers, laterals
def floor_beam(seed=9):
    """The plate girder across the deck at each node, y from truss to truss."""
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    Y1 = 9.6 - YP - 0.012
    z0, z1 = 28.55, SLAB0
    M = np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])            # local X along the bridge's Y
    s.add(tk.box((-Y1, -0.006, z0 + 0.016), (Y1, 0.006, z1 - 0.016), (0.16, 0.1, 0.12)), M)
    for z, sz in ((z0 + 0.012, 1), (z1 - 0.012, -1)):
        for sy in (-1, 1):
            s.add(tk.extrude(tk.angle(0.10, 0.10, 0.012, sy, sz), -Y1, Y1, 0.16, uvoff=(r.uniform(0, 5), r.uniform(0, 5))), M @ tr(0, sy * 0.006, z))
            rivets(s, [(-sy * 0.018, y, z + sz * 0.055) for y in pitch(-Y1 + 0.06, Y1 - 0.06, 0.10)], (-sy, 0, 0), seed + sy + 5 * sz, RIV_S)
        a, b = sorted((z, z - sz * 0.012))
        s.add(tk.box((-Y1 + 0.6, -0.11, a), (Y1 - 0.6, 0.11, b), (0.16, 0.07, 0.1)), M)
        if sz > 0:
            for sy in (-1, 1):
                rivets(s, [(sy * 0.066, y, a) for y in pitch(-Y1 + 0.66, Y1 - 0.66, 0.12)], (0, 0, -1), seed + 20 + sy, RIV_S)
    zz = pitch(z0 + 0.16, z1 - 0.16, 0.10)
    for y in np.concatenate((pitch(-Y1 + 0.05, -6.6, 1.0), pitch(-4.0, 4.0, 1.33), pitch(6.6, Y1 - 0.05, 1.0))):
        for sx in (-1, 1):                                                               # stiffener angles
            part = tk.extrude(tk.angle(0.075, 0.075, 0.010, 1, sx), z0 + 0.026, z1 - 0.026, 0.16, uvoff=(r.uniform(0, 5), r.uniform(0, 5)))
            Q = np.array([[0, 0, 1, sx * 0.006], [0, 1, 0, y], [1, 0, 0, 0], [0, 0, 0, 1.0]])
            # the angle's leg b (its local z) stands out from the web along x; leg a lies on the web along y
            s.add(part, Q)
            rivets(s, [(sx * 0.016, y + 0.045, z) for z in zz], (sx, 0, 0), seed + 30 + int(y * 7) + sx, RIV_S)
    for sy in (-1, 1):                                                                   # end plates bolted to the posts, a bracket under them
        s.add(tk.box((-0.10, min(sy * Y1, sy * (Y1 + 0.012)), z0 + 0.03), (0.10, max(sy * Y1, sy * (Y1 + 0.012)), z1 - 0.03), 0.1))
    p = s.join()
    w = tk.weather(p, seed=seed, rays=8)
    # water comes down the web under the slab's joint, worst by the kerbs' drains
    y = w.v[:, 1]
    leak = np.zeros(len(y))
    for yy, k, wd in ((-7.0, 1.0, 0.25), (7.0, 1.0, 0.3), (-3.1, 0.6, 0.2), (0.7, 0.7, 0.15), (4.6, 0.8, 0.2), (8.8, 0.7, 0.15)):
        leak = np.maximum(leak, k * np.exp(-((y - yy) / wd) ** 2))
    w.c[:, 2] = np.clip(np.maximum(w.c[:, 2], leak * (0.5 + 0.5 * (w.v[:, 2] - z0) / (z1 - z0))), 0, 1)
    w.c[:, 0] = np.clip(w.c[:, 0] + 0.45 * leak, 0, 1)
    return w


def stringers(seed=11):
    """The six rolled beams between two floor beams, with their cleats, and the packs that carry the walkway over the top chords."""
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    for y in (-8.35, -6.0, -2.0, 2.0, 6.0, 8.35):
        h, w = (0.45, 0.19) if abs(y) > 7 else (0.58, 0.22)
        s.add(tk.extrude(tk.ibeam(h, w, 0.012, 0.019), 0.024, PANEL - 0.024, 0.15, uvoff=(r.uniform(0, 5), r.uniform(0, 5))), tr(0, y, SLAB0 - h - 0.002))
        for x, sx in ((0.019, 1), (PANEL - 0.019, -1)):
            for sy in (-1, 1):
                part = tk.extrude(tk.angle(0.09, 0.09, 0.011, sy, sx), 0.0, h - 0.12, 0.12)
                s.add(part, np.array([[0, 0, 1, x], [0, 1, 0, y + sy * 0.006], [1, 0, 0, SLAB0 - h + 0.06], [0, 0, 0, 1.0]]))
                zz = pitch(SLAB0 - h + 0.11, SLAB0 - 0.11, 0.085)
                rivets(s, [(x + sx * 0.055, y + sy * 0.017, z) for z in zz], (0, sy, 0), seed + int(y * 10) + sx * 3 + sy, RIV_S)
                rivets(s, [(x + sx * 0.011, y + sy * 0.060, z) for z in zz], (sx, 0, 0), seed + 50 + int(y * 10) + sx * 3 + sy, RIV_S)
    for side in (-1, 1):
        for x in (0.75, 2.25, 3.75, 5.25):                                             # steel packs between the top chord and the walkway slab
            s.add(tk.box((x - 0.13, side * 9.6 - 0.17, TOP1), (x + 0.13, side * 9.6 + 0.17, TOP1 + 0.022), 0.08, edge=0.4))
            s.add(tk.box((x - 0.10, side * 9.6 - 0.12, TOP1 + 0.022), (x + 0.10, side * 9.6 + 0.12, SLAB0 + 0.002), 0.07, c=(0.35, 0.2, 0.2, 1.0), edge=0.3))
    return tk.weather(s.join(), seed=seed, rays=8, reach=0.4)


def laterals(seed=13):
    """The bottom lateral bracing of a panel: two crossed pairs of angles with a plate where they meet and at the chords."""
    s = Stack()
    r = np.random.default_rng(abs(int(seed)))
    z = MID_B - 0.02
    y1 = 9.6 - YW
    for k, sgn in enumerate((1, -1)):
        a, b = np.array((0.45, -sgn * (y1 - 0.05), z + 0.02 * k)), np.array((PANEL - 0.45, sgn * (y1 - 0.05), z + 0.02 * k))
        L = np.linalg.norm(b - a)
        M = frame(a, b - a, (0, 0, 1))
        for sy in (-1, 1):
            s.add(tk.extrude(tk.angle(0.090, 0.125, 0.010, sy, -1), 0, L, 0.25, uvoff=(r.uniform(0, 5), r.uniform(0, 5))), M @ tr(0, sy * 0.005, 0))
        at = pitch(0.4, L - 0.4, 0.9)
        P = [(M @ np.array((x, sy * 0.015, -0.085, 1.0)))[:3] for x in at for sy in (-1, 1)]
        N = M[:3, 1]
        rivets(s, P[0::2], -N, seed + k, RIV_S)
        rivets(s, P[1::2], N, seed + k + 9, RIV_S)
        for e in (a, b):                                                                 # the plate at the chord
            sy = 1 if e[1] > 0 else -1
            x0 = e[0]
            s.add(tk.box((x0 - 0.35, min(sy * y1, sy * (y1 - 0.42)), z - 0.012), (x0 + 0.35, max(sy * y1, sy * (y1 - 0.42)), z), 0.12))
            rivets(s, [(x0 + dx, sy * (y1 - 0.06 - 0.09 * j), z - 0.012) for dx in (-0.25, -0.15, -0.05, 0.05, 0.15, 0.25) for j in range(4)], (0, 0, -1), seed + 31, RIV_S)
    s.add(tk.box((PANEL / 2 - 0.28, -0.40, z - 0.012), (PANEL / 2 + 0.28, 0.40, z), 0.12))
    rivets(s, [(PANEL / 2 + sx * (0.02 + 0.055 * j), sy * (0.05 + 0.085 * j), z - 0.012) for sx in (-1, 1) for sy in (-1, 1) for j in range(4)], (0, 0, -1), seed + 41, RIV_S)
    return tk.weather(s.join(), seed=seed, rays=6, reach=0.4)


MODULES = {
    "SM_GB_ChordBot_A": lambda: chord(False, None, 101), "SM_GB_ChordBot_B": lambda: chord(False, 2.4, 137),
    "SM_GB_ChordTop_A": lambda: chord(True, None, 173), "SM_GB_ChordTop_B": lambda: chord(True, 3.6, 211),
    "SM_GB_Post": lambda: post(3), "SM_GB_DiagDown": lambda: diagonal_at(True, 5), "SM_GB_DiagUp": lambda: diagonal_at(False, 57),
    "SM_GB_GussetMajorBot": lambda: gusset(True, False, 7), "SM_GB_GussetMinorBot": lambda: gusset(False, False, 71),
    "SM_GB_GussetMajorTop": lambda: gusset(True, True, 72), "SM_GB_GussetMinorTop": lambda: gusset(False, True, 73),
    "SM_GB_FloorBeam": lambda: floor_beam(9), "SM_GB_Stringers": lambda: stringers(11), "SM_GB_Laterals": lambda: laterals(13),
}


def main(argv):
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    if not any(a == "keep" for a in argv):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    os.makedirs(EXPORT, exist_ok=True)
    out, made = {}, {}
    for name, fn in MODULES.items():
        if only and not any(name.endswith(o) or o in name for o in only):
            continue
        t = time.time()
        p = fn()
        ob, bad = tk.to_object(p, name, SLOTS)
        made[name] = ob
        lo, hi = p.v.min(0), p.v.max(0)
        row = [p.tris(), len(p.v), [round(float(v), 2) for v in lo], [round(float(v), 2) for v in hi], round(time.time() - t, 1)]
        if bad:
            row.append("MESH HAD ERRORS")
        if "export" in argv:
            row.append(tk.export(ob, os.path.join(EXPORT, name + ".fbx")) // 1024)
        out[name] = row
    return out, made


if __name__ == "__main__" and not os.environ.get("TD_GB_NO_RUN"):
    rows, _ = main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    print("@@JSON@@" + json.dumps({"modules": rows}))
