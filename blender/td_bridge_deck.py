# ==========================================================================
#  THE DROP  -  mission 1.1: the rest of the Graybridge bridge: the deck, railings, lamps, cables, towers, the gantry and the
#  services under the deck, and the painters' sheeted scaffold (Blender 5.3).
#
#      blender -b --factory-startup -P blender/td_bridge_deck.py -- [export] [only=Name,Name]
#
#  Writes export/bridge/SM_GB_*.fbx like td_bridge_kit.py (steel), whose numbers and helpers it uses. Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["TD_GB_NO_RUN"] = "1"
import td_bridge_core as tk  # noqa: E402
import td_bridge_kit as kit  # noqa: E402
from td_bridge_core import Stack, frame, frames_on  # noqa: E402
from td_bridge_kit import (ASPH, CABLE, CONC, DECK, GALV, GLASS, LIME, LINE, PAINT, PANEL, RIV_S, RUBBER, SHEET, SLAB0, STONE, TOP1, WALK, YELLOW, pitch, rivets, tr)  # noqa: E402

CLEAN = (0.0, 0.0, 0.0, 1.0)
RIV_T = tk.rivet(0.021, 0.016, segs=6, rings=1)          # the towers': nobody gets near them
HALF, KERB, TRUSS_Y = 10.0, 7.2, 9.6
TOWER_X, MID_X, CABLE_TOP, CABLE_LOW = -63.0, 60.0, 78.0, 32.0


def cable_z(x):
    t = (x - MID_X) / (MID_X - TOWER_X)
    return CABLE_LOW + (CABLE_TOP - CABLE_LOW) * t * t


def rng(seed):
    return np.random.default_rng(seed)


def icicles(s, pts, seed, lo=0.008, hi=0.05, r=0.0035):
    """Lime that has dripped out of the concrete: thin cones, a few long ones."""
    g = rng(seed)
    L = lo + (hi - lo) * g.uniform(0, 1, len(pts)) ** 3
    cone = tk.prism(6, 1.0, 0.0, 1.0, (0.1, 0.0, 0.0, 1.0), LIME, smooth=True, r1=0.12, caps=(False, True))
    M = np.zeros((len(pts), 4, 4))
    rr = r * g.uniform(0.7, 1.6, len(pts))
    M[:, 0, 0], M[:, 1, 1], M[:, 2, 2], M[:, 3, 3] = rr, rr, -L, 1.0        # turned downwards; many() turns the faces back out
    M[:, :3, 3] = pts
    s.many(cone, M, seed)


# ------------------------------------------------------------------ the deck, one 6 m bay
def lattice(seed, x, y):
    """Smooth value noise, 0..1, one cell a unit."""
    r = rng(seed).uniform(0, 1, (257, 257))
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b, c, d = r[i % 256, j % 256], r[(i + 1) % 256, j % 256], r[i % 256, (j + 1) % 256], r[(i + 1) % 256, (j + 1) % 256]
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def broken_edge(s, seed):
    """The walkway's outer edge where Eli goes over it: ninety years of frost and salt have taken the cover off the bars in places.
    The arris itself stays within a centimetre where the rope runs (x 1.9 to 2.9 in this bay)."""
    g = rng(seed)
    top = [(HALF - 0.07 + 0.07 * t, WALK) for t in np.linspace(0, 1, 5)]
    face = [(HALF, WALK - 0.012)] + [(HALF, z) for z in np.linspace(WALK - 0.03, SLAB0 + 0.03, 20)] + [(HALF, SLAB0 + 0.012)]
    under = [(HALF - 0.07 * t, SLAB0) for t in np.linspace(0, 1, 5)]
    prof = np.asarray(top + face + under)
    n = np.asarray([(0.0, 1.0)] * 4 + [(0.7, 0.7)] + [(1.0, 0.0)] * len(face) + [(0.7, -0.7)] + [(0.0, -1.0)] * 4)
    xs = np.linspace(0.004, PANEL - 0.004, 260)
    X, K = np.meshgrid(xs, np.arange(len(prof)), indexing="ij")
    P, N = prof[K], n[K]
    along = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))))[K]
    big = lattice(seed, X * 1.35 + 3.0, along * 2.6)
    mid = lattice(seed + 1, X * 9.0, along * 9.0)
    fine = lattice(seed + 2, X * 38.0, along * 38.0)
    low = np.clip((WALK - 0.10 - P[..., 1]) / 0.12, 0, 1)                                # it goes from the bottom, where the water hangs
    spall = np.clip((big + 0.30 * (mid - 0.5) - 0.50 + 0.12 * low) / 0.06, 0, 1) * np.clip(low * 1.5, 0, 1)
    arris = np.exp(-((along - 0.07) / 0.022) ** 2) * np.clip((lattice(seed + 3, X * 5.0, 0 * X) - 0.45) * 3.0, 0, 1)
    rope = np.exp(-((X - 2.4) / 0.55) ** 4)
    depth = spall * (0.034 + 0.018 * mid + 0.012 * fine) + arris * (0.012 + 0.02 * mid) * (1 - 0.75 * rope) + 0.0022 * fine + 0.002 * mid
    edge = np.clip(np.minimum(X, PANEL - X) / 0.08, 0, 1)
    depth = depth * edge * np.clip(np.minimum(along, along.max() - along) / 0.03, 0, 1)
    v = np.stack((X, P[..., 0] - N[..., 0] * depth, P[..., 1] - N[..., 1] * depth), -1)
    c = np.zeros(X.shape + (4,))
    c[..., 0] = 0.18 + 0.35 * (1 - spall) * low * mid
    c[..., 1] = 0.45 * (1 - 0.8 * spall)
    c[..., 2] = np.clip(0.75 * spall * fine + 0.25 * low * (1 - spall) * big, 0, 1)
    c[..., 3] = 1.0 - 0.45 * spall
    i = np.arange(X.size).reshape(X.shape)
    q = np.stack((i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), -1).reshape(-1, 4)
    p = tk.Part()
    A = v.reshape(-1, 3)[q[len(q) // 2]]
    if np.cross(A[1] - A[0], A[3] - A[0])[1] < 0:
        q = q[:, ::-1]
    p.raw(v, np.stack((X, along), -1), c.reshape(-1, 4), q, mat=CONC, smooth=True)
    s.add(p)
    rust = (0.95, 0.1, 0.4, 1.0)
    for z in (SLAB0 + 0.055, SLAB0 + 0.20, WALK - 0.075):
        s.add(tk.tube([(x, HALF - 0.036, z + 0.003 * math.sin(3 * x)) for x in pitch(0.02, PANEL - 0.02, 0.3)], 0.008, 8, rust, PAINT, caps=False))
    for x in pitch(0.12, PANEL - 0.12, 0.21):
        s.add(tk.tube([(x + g.uniform(-0.012, 0.012), HALF - 0.026, SLAB0 + 0.04), (x, HALF - 0.026, WALK - 0.06)], 0.005, 6, rust, PAINT, caps=False))


def slab(seed=21, rig=False):
    s = Stack()
    g = rng(seed)
    d = (0.25, 0.25, 0.12)
    out = HALF - 0.07 if rig else HALF
    s.add(tk.box((0.004, -HALF, SLAB0), (PANEL - 0.004, out, DECK - 0.08), d, 0.0 if rig else 0.006, CLEAN, 0.0, CONC, skip="z+y+" if rig else "z+"))
    if rig:
        broken_edge(s, 5)
    for sy in (-1, 1):
        cut = rig and sy > 0
        y = sorted((sy * (KERB + 0.15), sy * (out if sy > 0 else HALF)))
        for k in range(4):                                                               # the walkway, cast in 1.5 m bays
            s.add(tk.box((1.5 * k + 0.004, y[0], DECK - 0.08), (1.5 * k + 1.496, y[1], WALK), (0.25, 0.25, 0.09), 0.0 if cut else 0.007, CLEAN, 0.0, CONC,
                         uvoff=(g.uniform(0, 4), g.uniform(0, 4)), skip="z-y+" if cut else "z-"))
        yk = sorted((sy * KERB, sy * (KERB + 0.144)))
        for k in range(6):                                                               # kerb stones
            dz = g.uniform(-0.004, 0.003)
            s.add(tk.box((k + 0.004, yk[0], DECK - 0.06), (k + 0.996, yk[1], WALK + dz), (0.25, 0.08, 0.06), 0.012, (0.0, 0.1, 0.0, 1.0), 0.0, STONE, uvoff=(g.uniform(0, 4), k)))
    s.add(tk.box((0.0, -KERB, DECK - 0.08), (PANEL, KERB, DECK), (0.5, 0.5, 0.1), 0.0, CLEAN, 0.0, ASPH, skip="z-x-x+y-y+"))
    # a drain by each kerb: grating, funnel, pipe
    for sy in (-1, 1):
        y = sy * (KERB - 0.17)
        for i in range(9):
            s.add(tk.box((2.76 + i * 0.055, y - 0.13, DECK - 0.012), (2.785 + i * 0.055, y + 0.13, DECK + 0.002), 0.3, 0.001, (0.8, 0.2, 0.0, 1.0), 0.1, PAINT))
        s.add(tk.box((2.72, y - 0.16, DECK - 0.02), (3.28, y - 0.13, DECK + 0.003), 0.3, 0.002, (0.7, 0.2, 0.0, 1.0), 0.1, PAINT))
        s.add(tk.box((2.72, y + 0.13, DECK - 0.02), (3.28, y + 0.16, DECK + 0.003), 0.3, 0.002, (0.7, 0.2, 0.0, 1.0), 0.1, PAINT))
        s.add(tk.prism(16, 0.16, SLAB0 - 0.02, SLAB0 + 0.01, (0.7, 0.2, 0.6, 1.0), PAINT), tr(3.0, y, 0))
        s.add(tk.tube([(3.0, y, SLAB0), (3.0, y, SLAB0 - 0.45), (3.0, y - sy * 0.03, SLAB0 - 0.52), (3.0, y - sy * 0.10, SLAB0 - 0.62), (3.0, y - sy * 0.13, SLAB0 - 0.72),
                       (3.0, y - sy * 0.13, SLAB0 - 1.35)], 0.055, 14, (0.45, 0.1, 0.45, 1.0), PAINT))
        for z in (SLAB0 - 0.10, SLAB0 - 0.80):
            s.add(tk.prism(16, 0.066, z, z + 0.05, (0.6, 0.2, 0.3, 1.0), PAINT), tr(3.0, y - (sy * 0.13 if z < SLAB0 - 0.5 else 0.0), 0))
    # British road markings on four 3.6 m lanes: a double white centre line, a metre of lane line every six, double yellows by the kerbs
    worn = (0.35, 0.3, 0.0, 1.0)
    for y in (-0.125, 0.125):
        s.add(tk.box((0.0, y - 0.05, DECK + 0.001), (PANEL, y + 0.05, DECK + 0.004), 0.5, 0.0, worn, 0.0, LINE, skip="z-x-x+"))
    for y in (-3.6, 3.6):
        s.add(tk.box((2.5, y - 0.05, DECK + 0.001), (3.5, y + 0.05, DECK + 0.004), 0.5, 0.0, worn, 0.0, LINE, skip="z-"))
    for sy in (-1, 1):
        for q, runs in ((0.30, ((0.0, 2.68), (3.32, PANEL))), (0.475, ((0.0, PANEL),))):          # the one by the kerb stops for the grating
            y = sy * (KERB - q)
            for xa, xb in runs:
                s.add(tk.box((xa, y - 0.0375, DECK + 0.001), (xb, y + 0.0375, DECK + 0.004), 0.5, 0.0, worn, 0.0, YELLOW, skip="z-x-x+"))
    # lime under the joint over the floor beam and along the drip edge
    for sy in (-1, 1):
        xs = g.uniform(0.05, PANEL - 0.05, 60)
        icicles(s, np.column_stack((xs, np.full(60, sy * (HALF - 0.012)) - sy * g.uniform(0, 0.02, 60), np.full(60, SLAB0 + 0.004))), seed + sy + 3, hi=0.075)
    ys = g.uniform(-9.0, 9.0, 80)
    icicles(s, np.column_stack((np.where(g.uniform(0, 1, 80) < 0.5, 0.02, PANEL - 0.02), ys, np.full(80, SLAB0 + 0.004))), seed + 9, hi=0.10)
    p = s.join()
    x, y, z = p.v.T
    n = tk.normals(p)
    conc = np.zeros(len(p.v), bool)
    for f, m in ((p.q, p.qm), (p.t, p.tm)):
        conc[np.unique(f[np.isin(m, (CONC,))])] = True
    under = conc & (n[:, 2] < -0.5)
    edge = conc & (np.abs(n[:, 1]) > 0.5) & (np.abs(y) > 9.9)
    if rig:                                                                              # the broken edge has been painted already
        under &= y < out + 1e-6
        edge &= y < 0
    c = p.c
    joint = np.exp(-(np.minimum(x, PANEL - x) / 0.22) ** 2)
    drip = np.exp(-((HALF - np.abs(y)) / 0.20) ** 2)
    drain = np.exp(-(((x - 3.0) / 0.45) ** 2 + ((np.abs(y) - KERB + 0.17) / 0.4) ** 2))
    blot = 0.5 + 0.5 * np.sin(x * 1.7 + y * 0.9 + 2.0 * np.sin(y * 1.3)) * np.sin(y * 2.1 + x * 0.6)
    c[:, 0] = np.where(under, np.clip(0.15 + 0.75 * joint * blot + 0.55 * drip + 0.6 * drain * blot, 0, 1), np.where(edge, 0.25 + 0.4 * blot, c[:, 0]))
    c[:, 1] = np.where(under, 0.25 + 0.35 * drip, np.where(edge, 0.45, np.where(conc, 0.12 + 0.3 * np.exp(-((np.abs(y) - KERB - 0.2) / 0.25) ** 2), c[:, 1])))
    c[:, 2] = np.where(under, np.clip(0.9 * drain + 0.35 * joint * (1 - blot), 0, 1), np.where(edge, 0.2 * blot, c[:, 2]))
    # darker in the corners behind the stringers
    dark = np.min([np.abs(y - q) for q in (-8.35, -6, -2, 2, 6, 8.35)], axis=0)
    c[:, 3] = np.where(under, 0.45 + 0.55 * np.clip(dark / 0.6, 0, 1) * np.clip(np.minimum(x, PANEL - x) / 0.5, 0.2, 1), c[:, 3])
    return p


def exp_joint(seed=23):
    """A finger joint across the carriageway: two steel combs over the gap."""
    s = Stack()
    col = (0.55, 0.35, 0.0, 1.0)
    for sx in (-1, 1):
        x = sorted((sx * 0.16, sx * 0.34))
        s.add(tk.box((x[0], -KERB, DECK - 0.03), (x[1], KERB, DECK + 0.006), (0.2, 0.4, 0.1), 0.003, col, 0.2, PAINT))
        ys = pitch(-KERB + 0.05 + 0.06 * (sx > 0), KERB - 0.08, 0.12)
        tooth = tk.box((-0.02, -0.025, DECK - 0.03), (0.29, 0.025, DECK + 0.006), 0.4, 0.003, col, 0.25, PAINT)
        s.many(tooth, [frame((sx * 0.17, y, 0), (-sx, 0, 0), (0, 0, 1)) for y in ys], seed + sx)
        rivets(s, [(sx * 0.27, y, DECK + 0.004) for y in pitch(-KERB + 0.1, KERB - 0.1, 0.3)], (0, 0, 1), seed + 5 + sx, RIV_S)
    return s.join()


# ------------------------------------------------------------------ railing
RY = HALF - 0.12


def rail_rails(s, xa, xb, seed, y=RY):
    g = rng(seed)
    col = (0.16, 0.05, 0.0, 1.0)
    cap = [[(-0.06, 0.0), (0.06, 0.0)], [(0.06, 0.0), (0.06, 0.042)], [(a, 0.042 + 0.96 * b) for a, b in tk.arc(0.0, 0.0, 0.06, 0, 180, 8)], [(-0.06, 0.042), (-0.06, 0.0)]]
    s.add(tk.extrude(cap, xa, xb, 0.12, col, uvoff=(g.uniform(0, 5), 0)), tr(0, y, DECK + 1.20))
    s.add(tk.extrude(tk.channel(0.06, 0.05, 0.007, 0.008), xa, xb, 0.12, col, uvoff=(g.uniform(0, 5), 0)), tr(0, y - 0.025, DECK + 0.65))
    s.add(tk.extrude(tk.channel(0.06, 0.05, 0.007, 0.008), xa, xb, 0.12, (0.32, 0.15, 0.1, 1.0), uvoff=(g.uniform(0, 5), 0)), tr(0, y - 0.025, DECK + 0.27))
    n = int(round((xb - xa) / 0.12))
    bar = tk.box((-0.008, -0.008, DECK + 0.30), (0.008, 0.008, DECK + 1.21), 0.15, 0.0015, col, 0.05)
    s.many(bar, [tr(xa + (i + 0.5) * (xb - xa) / n, y, 0) for i in range(n)], seed, 0.6)


def rail_post(s, x=0.0, y=RY, seed=1):
    col = (0.20, 0.08, 0.05, 1.0)
    for sx in (-1, 1):                       # two channels back to back with a filler, a base plate and four bolts
        s.add(tk.extrude(tk.channel(0.10, 0.045, 0.007, 0.009), WALK + 0.012, DECK + 1.20, 0.12, col), np.array([[0, sx, 0, x + sx * 0.005], [0, 0, 1, y - 0.05], [1, 0, 0, 0], [0, 0, 0, 1.0]]))
    s.add(tk.box((x - 0.005, y - 0.04, WALK + 0.012), (x + 0.005, y + 0.04, DECK + 1.2), 0.15, 0.0, col, 0.0))
    s.add(tk.box((x - 0.10, y - 0.11, WALK), (x + 0.10, y + 0.11, WALK + 0.014), 0.05, 0.002, (0.45, 0.3, 0.1, 1.0), 0.3))
    s.many(kit.BOLT, frames_on([(x + a, y + b, WALK + 0.014) for a in (-0.075, 0.075) for b in (-0.085, 0.085)], (0, 0, 1), seed), seed, 0.5)


def rail_bay(seed=31):
    s = Stack()
    rail_post(s, 0.0, RY, seed)
    rail_rails(s, 0.03, 2.37, seed)
    return tk.weather(s.join(), seed=seed, rays=6, reach=0.12, ledge=0.06, drips=[(0.0, 0, DECK + 1.15, 0.7, 0.04, 0.4), (1.3, 0, DECK + 0.7, 0.5, 0.03, 0.2)])


def rail_single(seed=33):
    s = Stack()
    rail_post(s, 0.0, RY, seed)
    return tk.weather(s.join(), seed=seed, rays=6, reach=0.12, ledge=0.06, drips=[(0.0, 0, DECK + 1.15, 0.9, 0.04, 0.4)])


# ------------------------------------------------------------------ lamps
def lamp_post(seed=41):
    """Eight metres of tapered steel on a cast base, a bent bracket, and the sodium lantern somebody hung on it forty years later."""
    s = Stack()
    col = (0.18, 0.06, 0.05, 1.0)
    z0 = WALK
    for (r0, r1, a, b) in ((0.20, 0.20, 0.0, 0.05), (0.17, 0.15, 0.05, 0.62), (0.165, 0.165, 0.62, 0.68), (0.125, 0.095, 0.68, 2.6), (0.105, 0.105, 2.6, 2.66), (0.090, 0.060, 2.66, 7.0)):
        s.add(tk.prism(8, r0, z0 + a, z0 + b, col, PAINT, r1=r1, phase=math.pi / 8))
    s.many(kit.BOLT, frames_on([(0.165 * a, 0.165 * b, z0 + 0.05) for a in (-0.7, 0.7) for b in (-0.7, 0.7)], (0, 0, 1), seed), seed, 0.5)
    s.add(tk.box((-0.07, 0.135, z0 + 0.14), (0.07, 0.16, z0 + 0.50), 0.1, 0.004, col, 0.2))
    pts = [(0.0, 0.0, z0 + 6.9)] + [(0.0, 0.55 - 0.55 * math.cos(math.radians(a)), z0 + 6.95 + 0.80 * math.sin(math.radians(a))) for a in range(10, 91, 10)] + [(0.0, 1.45, z0 + 7.78)]
    s.add(tk.tube(pts, 0.034, 10, col, PAINT))
    s.add(tk.tube([(0.0, 0.03, z0 + 5.9), (0.0, 0.35, z0 + 7.05), (0.0, 0.62, z0 + 7.72)], 0.013, 6, col, PAINT))
    # the lantern: a long shallow hood over a glass bowl
    lx = [(-1.0, 0.45), (-0.8, 0.8), (-0.35, 1.0), (0.35, 1.0), (0.8, 0.85), (1.0, 0.5)]
    k = 12
    for mat, w1, h1, zz, c in ((GALV, 1.0, 0.115, 0.004, (0.05, 0.25, 0.0, 1.0)), (GLASS, 0.90, -0.085, 0.0, CLEAN)):
        v, uv = [], []
        for t, w in lx:
            for j in range(k + 1):
                a = math.pi * j / k
                v.append((0.135 * w1 * w * math.cos(a), 1.72 + 0.34 * w1 * t, z0 + 7.72 + zz + h1 * w * math.sin(a)))
                uv.append((0.34 * t, a * 0.13))
        q = [(i * (k + 1) + j, (i + 1) * (k + 1) + j, (i + 1) * (k + 1) + j + 1, i * (k + 1) + j + 1) for i in range(len(lx) - 1) for j in range(k)]
        A = np.asarray(v)
        f0 = A[list(q[k // 2])]
        nr = np.cross(f0[1] - f0[0], f0[3] - f0[0])
        if nr[2] * h1 < 0:
            q = [f[::-1] for f in q]
        part = tk.Part()
        part.raw(v, uv, c, q, mat=mat, smooth=True)
        s.add(part)
    return tk.weather(s.join(), seed=seed, rays=5, reach=0.1, ledge=0.05, drips=[(0.0, 0, z0 + 0.7, 0.8, 0.1, 0.4), (0.0, 0, z0 + 2.7, 0.5, 0.08, 0.5)])


# ------------------------------------------------------------------ hangers, cables
def rope(pts, r, strands, lay, c, mat=CABLE, segs=18, turn=0.0):
    """A wire rope as it looks: the strands' round backs winding along it."""
    p = tk.tube(pts, 1.0, segs, c, mat, caps=False)
    P = np.asarray(pts, float)
    L = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    s1 = segs + 1
    for i in range(len(P)):
        ring = p.v[i * s1:(i + 1) * s1] - P[i]
        th = 2 * math.pi * np.arange(s1) / segs
        k = 0.86 + 0.14 * np.abs(np.cos(0.5 * strands * (th - turn - 2 * math.pi * L[i] / lay)))
        p.v[i * s1:(i + 1) * s1] = P[i] + ring * (r * k)[:, None]
    return p


def hanger_foot(seed=51):
    """The pair of suspender ropes where you can touch them: through a cast collar in the walkway, a spreader at chest height."""
    s = Stack()
    col = (0.25, 0.1, 0.1, 1.0)
    zs = np.arange(TOP1 - 0.05, 32.601, 0.025)
    for sx in (-1, 1):
        s.add(rope([(sx * 0.11, 0, z) for z in zs], 0.029, 6, 0.42, col, CABLE, turn=sx))
    s.add(tk.box((-0.24, -0.14, WALK), (0.24, 0.14, WALK + 0.035), 0.06, 0.006, (0.5, 0.35, 0.2, 1.0), 0.25))
    for sx in (-1, 1):
        s.add(tk.prism(16, 0.060, WALK + 0.03, WALK + 0.12, (0.45, 0.3, 0.2, 1.0), PAINT, bev=0.012), tr(sx * 0.11, 0, 0))
    s.many(kit.BOLT, frames_on([(a, b, WALK + 0.035) for a in (-0.205, 0.0, 0.205) for b in (-0.105, 0.105)], (0, 0, 1), seed), seed, 0.5)
    z = WALK + 1.32
    for sy in (-1, 1):
        s.add(tk.box((-0.17, min(sy * 0.012, sy * 0.045), z), (0.17, max(sy * 0.012, sy * 0.045), z + 0.10), 0.05, 0.008, (0.35, 0.15, 0.1, 1.0), 0.2))
    s.many(kit.BOLT, frames_on([(x, 0.045, z + 0.05) for x in (-0.04, 0.04)], (0, 1, 0), seed), seed, 0.5)
    return tk.weather(s.join(), seed=seed, rays=6, reach=0.12, ledge=0.06, drips=[(sx * 0.11, 0, z, 0.8, 0.05, 0.5) for sx in (-1, 1)])


def hanger_rope(seed=53):
    """One metre of the pair, stretched to length in the layout."""
    s = Stack()
    for sx in (-1, 1):
        s.add(tk.tube([(sx * 0.11, 0, z) for z in (0, 0.25, 0.5, 0.75, 1.0)], 0.0275, 10, (0.2, 0.05, 0.05, 1.0), CABLE, caps=False))
    return s.join()


RING = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])        # a prism's Z turned along X


def cable_band(seed=55):
    """The clamp that carries a pair of hangers on the main cable; X runs along the cable."""
    s = Stack()
    col = (0.25, 0.12, 0.1, 1.0)
    s.add(tk.prism(28, 0.365, -0.42, 0.42, col, PAINT, bev=0.02), RING)
    for x in (-0.36, -0.11, 0.11, 0.36):
        s.add(tk.prism(28, 0.392, x - 0.03, x + 0.03, col, PAINT, bev=0.012), RING)
    for sz in (-1, 1):
        s.add(tk.box((-0.42, -0.05, min(sz * 0.36, sz * 0.47)), (0.42, 0.05, max(sz * 0.36, sz * 0.47)), 0.1, 0.01, col, 0.2))
        for sy in (-1, 1):
            s.many(kit.BOLT, frames_on([(x, sy * 0.05, sz * 0.42) for x in (-0.33, -0.2, -0.07, 0.07, 0.2, 0.33)], (0, sy, 0), seed + sy + sz), seed, 0.5)
    return tk.weather(s.join(), seed=seed, rays=5, reach=0.1)


def main_cable(seed=57):
    """One main cable from the near anchorage over both towers, with its hand ropes and their stanchions. y is 0 here."""
    s = Stack()
    far = 2 * MID_X - TOWER_X
    xs = np.linspace(TOWER_X, far, 165)
    back = [(-168.0, 0, 22.0)] + [(x, 0, 22.0 + (CABLE_TOP - 22.0) * (x + 168.0) / (TOWER_X + 168.0)) for x in np.linspace(-150, TOWER_X - 6, 14)]
    pts = back + [(x, 0, cable_z(x)) for x in xs] + [(2 * MID_X - x, 0, z) for x, _, z in back[::-1]]
    s.add(tk.tube(pts, 0.32, 28, (0.14, 0.12, 0.05, 1.0), CABLE))
    st = [(x, cable_z(x)) for x in np.arange(TOWER_X + 6, far - 5, 6.0)]
    for sy in (-1, 1):
        s.add(tk.tube([(x, sy * 0.42, z + 1.05) for x, z in st], 0.011, 6, (0.3, 0, 0, 1.0), CABLE))
        post = tk.tube([(0, sy * 0.30, 0.1), (0, sy * 0.42, 1.06)], 0.014, 6, (0.3, 0, 0, 1.0), PAINT)
        s.many(post, [tr(x, 0, z) for x, z in st], seed + sy)
    return s.join()


# ------------------------------------------------------------------ towers
def tower(seed=61):
    """The riveted portal, its x 0 on the tower's own line: two built-up legs, struts, crossed bracing over the road."""
    s = Stack()
    g = rng(seed)
    z0, z1 = 20.0, CABLE_TOP + 0.8
    col = (0.16, 0.06, 0.0, 1.0)

    def w(z):
        return 1.40 - 0.28 * (z - z0) / (z1 - z0)
    lifts = pitch(z0, z1, 3.05)
    for side in (-1, 1):
        cy = side * TRUSS_Y
        for za, zb in zip(lifts[:-1], lifts[1:]):
            a, b = w(za), w(zb)
            for (ax, sg) in ((0, -1), (0, 1), (1, -1), (1, 1)):
                # one face plate of one lift, a corner angle's leg each side and a strap over the splice
                n = np.zeros(3)
                n[ax] = sg
                u = np.zeros(3)
                u[1 - ax] = 1.0
                nx, nz = 7, 4
                v, uv = [], []
                for iz in range(nz + 1):
                    z = za + (zb - za) * iz / nz
                    ww = a + (b - a) * iz / nz
                    for ix in range(nx + 1):
                        t = -1 + 2 * ix / nx
                        v.append(np.array((0, cy, z)) + n * ww * 0.985 + u * t * ww * 0.985)
                        uv.append((z, t * ww + sg * 3.0 + ax * 7.0 + side))
                i = np.arange((nz + 1) * (nx + 1)).reshape(nz + 1, nx + 1)
                q = np.stack((i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]), -1).reshape(-1, 4)
                nrm = np.cross(v[1] - v[0], v[nx + 1] - v[0])
                p = tk.Part()
                p.raw(v, uv, col, q if nrm @ n > 0 else q[:, ::-1], mat=PAINT)
                s.add(p)
                for e in (-1, 1):
                    A = np.array((0, cy, za)) + n * a * 0.985 + u * e * (a - 0.10)
                    B = np.array((0, cy, zb)) + n * b * 0.985 + u * e * (b - 0.10)
                    L = np.linalg.norm(B - A)
                    F = frame(A, B - A, n)
                    s.add(tk.box((0, -0.10, 0), (L, 0.10, 0.016), (0.5, 0.2, 0.1), 0.002, col, 0.2), F)
                    rivets(s, [(F @ np.array((x, dy, 0.016, 1)))[:3] for x in pitch(0.08, L - 0.08, 0.20) for dy in (-0.05, 0.05)], n, seed + int(za * 3) + e + ax * 2 + sg, RIV_T)
                F = frame(np.array((0, cy, za)) + n * a * 0.985, u, n)
                s.add(tk.box((-a * 0.985, -0.16, 0), (a * 0.985, 0.16, 0.030), (0.4, 0.2, 0.1), 0.002, (0.3, 0.15, 0.1, 1.0), 0.25), F)
                rivets(s, [(F @ np.array((x, dy, 0.030, 1)))[:3] for x in pitch(-a + 0.12, a - 0.12, 0.20) for dy in (-0.11, 0.11)], n, seed + int(za * 5) + ax + sg, RIV_T)
        s.add(tk.box((-1.5, cy - 0.9, z1), (1.5, cy + 0.9, z1 + 0.25), 0.4, 0.02, col, 0.2))               # the saddle casting
        s.add(tk.box((-1.1, cy - 0.55, z1 + 0.25), (1.1, cy + 0.55, z1 + 1.1), 0.4, 0.08, col, 0.2))
    yi = TRUSS_Y - 1.15

    def strut(za, zb, dep):
        for sx in (-1, 1):
            x = sorted((sx * dep, sx * (dep - 0.014)))
            s.add(tk.box((x[0], -yi, za), (x[1], yi, zb), (0.1, 0.5, 0.4), 0.0, col, 0.0, PAINT, uvoff=(g.uniform(0, 5), 0)))
            for z in (za + 0.08, zb - 0.08):
                s.add(tk.box((min(sx * dep, sx * (dep + 0.014)), -yi, z - 0.08), (max(sx * dep, sx * (dep + 0.014)), yi, z + 0.08), (0.1, 0.5, 0.2), 0.002, col, 0.2))
                rivets(s, [(sx * (dep + 0.014), y, z) for y in pitch(-yi + 0.1, yi - 0.1, 0.20)], (sx, 0, 0), seed + int(z * 9) + sx, RIV_T)
            for y in pitch(-yi + 1.2, yi - 1.2, 1.2):
                s.add(tk.box((min(sx * dep, sx * (dep + 0.10)), y - 0.006, za + 0.16), (max(sx * dep, sx * (dep + 0.10)), y + 0.006, zb - 0.16), 0.4, 0.0, col, 0.0))
        for z in (za, zb):
            s.add(tk.box((-dep - 0.09, -yi, z - 0.008), (dep + 0.09, yi, z + 0.008), (0.3, 0.5, 0.1), 0.0, (0.3, 0.3, 0.1, 1.0), 0.1))
    strut(21.5, 23.5, 1.0)
    strut(42.0, 43.6, 0.8)
    strut(59.0, 60.4, 0.8)
    strut(CABLE_TOP - 2.5, CABLE_TOP, 1.0)
    for za, zb in ((43.6, 59.0), (60.4, CABLE_TOP - 2.5)):                 # crossed bracing, each arm four angles and lacing
        for q in (-1, 1):
            A, B = np.array((0, -q * yi, za + 0.3)), np.array((0, q * yi, zb - 0.3))
            L = np.linalg.norm(B - A)
            F = frame(A, B - A, (1, 0, 0))
            for a in (-1, 1):
                for b in (-1, 1):
                    s.add(tk.extrude(tk.angle(0.13, 0.13, 0.013, -a, -b), 0, L, 1.2, col, uvoff=(g.uniform(0, 5), 0)), F @ tr(0, a * 0.24, b * 0.30))
            n = int(L / 0.55)
            step = L / n
            bar = tk.strap(math.hypot(step, 0.42), 0.075, 0.011, 3)
            for b in (-1, 1):
                s.many(bar, [F @ frame((i * step, (-1 if i % 2 else 1) * -0.21, b * 0.30), (step, (-1 if i % 2 else 1) * 0.42, 0), (0, 0, 1)) for i in range(n)], seed + b, 0.4)
        s.add(tk.box((-0.33, -0.75, (za + zb) / 2 - 0.75), (0.33, 0.75, (za + zb) / 2 + 0.75), 0.4, 0.0, col, 0.1))
    for side in (-1, 1):                                                   # curved knees over the road
        for sx in (-1, 1):
            pl = tk.plate([(0.0, 0.0), (0.0, -3.2), (0.35, -2.1), (0.95, -1.15), (1.9, -0.45), (3.2, 0.0)], 0.014, 0.4, col, PAINT)
            s.add(pl, np.array([[0, 1, 0, sx * 0.55], [-side, 0, 0, side * yi], [0, 0, 1, 42.0], [0, 0, 0, 1.0]]))
    p = s.join()
    p.c[:, 1] = np.clip(p.c[:, 1] + 0.4 * np.clip(tk.normals(p)[:, 2], 0, 1), 0, 1)
    zz = p.v[:, 2]                                                          # rust runs from every splice
    dz = np.min([np.where(l - zz >= -0.02, l - zz, 9.0) for l in lifts], axis=0)
    p.c[:, 2] = np.clip(p.c[:, 2] + 0.55 * np.exp(-dz / 0.6) * (0.4 + 0.6 * np.sin(p.v[:, 0] * 9 + p.v[:, 1] * 7) ** 2), 0, 1)
    return p


def pier(seed=63):
    """The masonry under a tower: coursed rock-faced stone with a batter, coping on top; x 0 on the tower's line."""
    s = Stack()
    g = rng(seed)
    z, k = -5.6, 0
    top = 20.0
    while z < top - 0.75:
        h = 0.64
        bat = 0.055 * (top - z) * 0.35
        X, Y = 4.7 + bat, 13.6 + bat
        for (ax, sg) in ((0, -1), (0, 1), (1, -1), (1, 1)):
            half = Y if ax == 0 else X
            t = -half - (0.5 if k % 2 else 0.0)
            while t < half - 0.05:
                L = g.uniform(1.05, 1.8)
                a, b = max(t, -half), min(t + L, half)
                t += L
                if b - a < 0.12:
                    continue
                out = (X if ax == 0 else Y) + g.uniform(-0.015, 0.035)
                lo, hi = [0, 0, z + 0.008], [0, 0, z + h - 0.008]
                lo[ax], hi[ax] = sorted((sg * (out - 0.5), sg * out))
                lo[1 - ax], hi[1 - ax] = a + 0.008, b - 0.008
                s.add(tk.box(lo, hi, 0.5, 0.028, (g.uniform(0, 0.25), g.uniform(0.0, 0.5), 0.0, 1.0), 0.0, STONE, uvoff=(g.uniform(0, 4), g.uniform(0, 4)),
                             skip="xy"[ax] + ("-" if sg > 0 else "+")))
        z += h
        k += 1
    s.add(tk.box((-4.4, -13.3, -5.6), (4.4, 13.3, top - 0.6), 5.0, 0.0, (0, 0.9, 0, 0.3), 0.0, STONE))          # the mortar behind the joints
    s.add(tk.box((-5.1, -14.1, top - 0.75), (5.1, 14.1, top - 0.35), 0.6, 0.05, (0.2, 0.4, 0.2, 1.0), 0.0, STONE))
    s.add(tk.box((-4.8, -13.8, top - 0.35), (4.8, 13.8, top), 0.6, 0.05, (0.2, 0.4, 0.2, 1.0), 0.0, STONE))
    p = s.join()
    p.c[:, 2] = np.clip(p.c[:, 2] + 0.7 * np.exp(-((np.abs(p.v[:, 1]) - TRUSS_Y) / 1.6) ** 2) * np.clip((p.v[:, 2] - 4.0) / 16.0, 0, 1), 0, 1)
    p.c[:, 1] = np.clip(p.c[:, 1] + 0.5 * np.exp(-(p.v[:, 2] + 5) / 2.5), 0, 1)
    return p


# ------------------------------------------------------------------ under the deck: the gantry and the services
def gantry(seed=71):
    """Six metres of the maintenance walkway hung under the deck, inside Eli's truss."""
    s = Stack()
    g = rng(seed)
    y0, y1, z = 7.25, 8.05, 24.95
    col = (0.22, 0.12, 0.1, 1.0)
    for y, sy in ((y0, 1), (y1, -1)):
        s.add(tk.extrude(tk.channel(0.13, 0.055, 0.007, 0.009), 0.0, PANEL, 0.2, col, uvoff=(g.uniform(0, 5), 0)), np.array([[1, 0, 0, 0], [0, sy, 0, y], [0, 0, 1, z - 0.13], [0, 0, 0, 1.0]]))
        for h in (0.55, 1.05):
            s.add(tk.tube([(0, y, z + h), (PANEL, y, z + h)], 0.017, 8, col))
        for x in (0.0, 1.5, 3.0, 4.5):
            s.add(tk.tube([(x, y, z - 0.05), (x, y, z + 1.05)], 0.017, 8, col))
        s.add(tk.box((0, y - 0.003, z), (PANEL, y + 0.003, z + 0.10), 0.4, 0.0, col, 0.1))
        for x in (0.0, 3.0):
            top = 28.55 if x == 0.0 else SLAB0
            s.add(tk.tube([(x + 0.12, y, z - 0.16), (x + 0.12, y, top)], 0.011, 6, (0.4, 0, 0, 1.0)))
            s.add(tk.box((x + 0.07, y - 0.05, z - 0.165), (x + 0.17, y + 0.05, z - 0.15), 0.1, 0.0, (0.5, 0, 0, 1.0), 0.0))
    for x in (0.12, 1.5, 3.12, 4.5):
        s.add(tk.box((x - 0.03, y0, z - 0.09), (x + 0.03, y1, z - 0.035), 0.3, 0.001, col, 0.15))
    bars = pitch(y0 + 0.07, y1 - 0.07, 0.042)
    bar = tk.box((0.0, -0.0025, z - 0.032), (PANEL - 0.01, 0.0025, z), (0.6, 0.1, 0.1), 0.0, (0.3, 0.2, 0.1, 1.0), 0.0, GALV)
    s.many(bar, [tr(0, y, 0) for y in bars], seed, 0.3)
    s.many(tk.box((-0.003, y0 + 0.07, z - 0.008), (0.003, y1 - 0.07, z + 0.001), 0.4, 0.0, (0.3, 0.2, 0.1, 1.0), 0.0, GALV), [tr(x, 0, 0) for x in pitch(0.05, PANEL - 0.06, 0.10)], seed)
    p = s.join()
    p.c[:, 1] = np.clip(p.c[:, 1] + 0.5 * np.clip(tk.normals(p)[:, 2], 0, 1), 0, 1)
    return p


def services(seed=73):
    """What the city hung on the bridge: a water main, a smaller pipe and a cable tray, on trapezes under the slab."""
    s = Stack()
    g = rng(seed)
    s.add(tk.tube([(x, 7.75, 28.02) for x in pitch(0, PANEL, 0.3)], 0.165, 20, (0.40, 0.2, 0.15, 1.0), PAINT, caps=False))
    s.add(tk.tube([(x, 8.18, 27.95) for x in pitch(0, PANEL, 0.3)], 0.057, 12, (0.2, 0.2, 0.1, 1.0), GALV, caps=False))
    for x in (2.2, 2.26):                                                               # a flanged joint in the main
        s.add(tk.prism(20, 0.255, 0.0, 0.028, (0.65, 0.3, 0.3, 1.0), PAINT, bev=0.004), tr(x, 7.75, 28.02) @ RING)
    s.many(kit.BOLT, frames_on([(2.288, 7.75 + 0.212 * math.cos(a), 28.02 + 0.212 * math.sin(a)) for a in np.arange(8) * math.pi / 4], (1, 0, 0), seed), seed, 0.9)
    s.add(tk.prism(16, 0.075, -0.05, 0.05, (0.2, 0.2, 0.1, 1.0), GALV), tr(4.4, 8.18, 27.95) @ RING)
    y0, y1, z = 8.42, 8.86, 27.86                                                       # the tray
    for y, sg in ((y0, 1), (y1, -1)):
        s.add(tk.box((0, min(y, y + sg * 0.002), z), (PANEL, max(y, y + sg * 0.002), z + 0.075), 0.5, 0.0, (0.2, 0.1, 0.1, 1.0), 0.1, GALV))
    s.many(tk.box((-0.02, y0, z), (0.02, y1, z + 0.004), 0.3, 0.0, (0.2, 0.2, 0.1, 1.0), 0.0, GALV), [tr(x, 0, 0) for x in pitch(0.12, PANEL - 0.12, 0.25)], seed)
    for i in range(9):                                                                  # cables; both ends lie where the next bay's begin
        y, r = y0 + 0.045 + i * 0.043, g.choice((0.011, 0.015, 0.021))
        off = g.uniform(0, 6)
        pts = [(x, y + 0.012 * math.sin(math.pi * x / 3.0 + off) * math.sin(math.pi * x / PANEL), z + 0.004 + r + 0.006 * abs(math.sin(math.pi * x / PANEL * 2))) for x in pitch(0, PANEL, 0.25)]
        s.add(tk.tube(pts, r, 8, (0.05, 0.4, 0.0, 0.9), RUBBER, caps=False))
    for x in (0.9, 3.9):                                                                # trapezes
        s.add(tk.box((x - 0.022, 7.45, 27.80), (x + 0.022, 9.0, 27.845), 0.3, 0.001, (0.45, 0.1, 0.1, 1.0), 0.15))
        for y in (7.48, 8.97):
            s.add(tk.tube([(x, y, 27.76), (x, y, SLAB0)], 0.008, 6, (0.5, 0.0, 0.0, 1.0)))
            s.add(tk.prism(6, 0.014, 27.785, 27.80, (0.5, 0, 0, 1.0)), tr(x, y, 0))
    # a painted conduit along the outer face of the top chord, in saddles: it feeds the lamps under the span
    yc, zc = TRUSS_Y + kit.YW + kit.TW + 0.019, 29.405
    s.add(tk.tube([(x, yc + 0.0015 * math.sin(x * 2.1), zc - 0.006 * abs(math.sin(math.pi * x))) for x in pitch(0, PANEL, 0.25)], 0.0135, 10, (0.30, 0.25, 0.15, 1.0), PAINT, caps=False))
    for x in pitch(0.0, PANEL - 1.0, 1.0):
        s.add(tk.box((x + 0.40, yc - 0.019, zc - 0.036), (x + 0.425, yc - 0.014, zc + 0.036), 0.05, 0.0, (0.55, 0.2, 0.1, 1.0), 0.1, PAINT))
        s.add(tk.tube([(x + 0.4125, yc - 0.015, zc - 0.018), (x + 0.4125, yc + 0.012, zc - 0.016), (x + 0.4125, yc + 0.0155, zc), (x + 0.4125, yc + 0.012, zc + 0.016), (x + 0.4125, yc - 0.015, zc + 0.018)],
                      0.0035, 6, (0.6, 0.1, 0.1, 1.0), PAINT))
    s.add(tk.box((4.55, yc - 0.019, zc - 0.075), (4.67, yc + 0.042, zc + 0.055), 0.05, 0.006, (0.35, 0.2, 0.1, 1.0), 0.25, PAINT))        # a junction box
    p = s.join()
    n = tk.normals(p)
    p.c[:, 1] = np.clip(p.c[:, 1] + 0.55 * np.clip(n[:, 2], 0, 1) ** 2, 0, 1)
    p.c[:, 0] = np.clip(p.c[:, 0] + 0.35 * np.clip(-n[:, 2], 0, 1) * (np.abs(p.v[:, 1] - 7.75) < 0.2), 0, 1)
    return p


def sheeted(seed=81):
    """The painters' containment beyond the near tower: scaffold round the whole section, wrapped in sheeting that has been out all winter."""
    s = Stack()
    x0, x1, Y, z0, z1 = -82.0, -70.0, 11.6, 22.4, 37.2

    def sheet(P0, U, V, lu, lv, seed_):
        a, b = np.meshgrid(np.linspace(0, lu, int(lu / 0.3) + 1), np.linspace(0, lv, int(lv / 0.3) + 1), indexing="ij")
        n = np.cross(U, V)
        bay = 2.0
        bulge = np.abs(np.sin(np.pi * a / bay) * np.sin(np.pi * b / bay)) ** 0.6
        amp = rng(seed_).uniform(-0.22, 0.10, (int(lu / bay) + 2, int(lv / bay) + 2))[(a / bay).astype(int), (b / bay).astype(int)]
        w = amp * bulge + 0.03 * np.sin(a * 5.1 + 2 * np.sin(b * 1.9)) * bulge
        v = np.asarray(P0) + a[..., None] * U + b[..., None] * V + w[..., None] * n
        i = np.arange(v.shape[0] * v.shape[1]).reshape(v.shape[:2])
        q = np.stack((i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), -1).reshape(-1, 4)
        c = np.zeros(v.shape[:2] + (4,))
        c[..., 1] = 0.25 + 0.5 * np.clip(1 - b / 3.0, 0, 1)
        c[..., 2] = 0.25 * bulge
        c[..., 3] = 1.0 - 0.4 * (1 - bulge)
        p = tk.Part()
        p.raw(v, np.stack((a, b), -1), c.reshape(-1, 4), q, mat=SHEET, smooth=True)
        s.add(p)
    X, Yv, Z = np.eye(3)
    sheet((x1, -Y, z0), Yv, Z, 2 * Y, z1 - z0, seed)
    sheet((x0, -Y, z0), X, Z, x1 - x0, z1 - z0, seed + 1)
    sheet((x1, Y, z0), -X, Z, x1 - x0, z1 - z0, seed + 2)
    sheet((x0, -Y, z1), X, Yv, x1 - x0, 2 * Y, seed + 3)
    col = (0.3, 0.3, 0.2, 1.0)
    for y in pitch(-Y, Y, 2.0):
        s.add(tk.tube([(x1 + 0.10, y, z0 - 0.8), (x1 + 0.10, y, z1 + 0.6)], 0.024, 8, col, GALV))
    for z in pitch(z0, z1, 2.0):
        s.add(tk.tube([(x1 + 0.15, -Y - 0.4, z), (x1 + 0.15, Y + 0.4, z)], 0.024, 8, col, GALV))
    for sy in (-1, 1):
        for x in pitch(x0, x1, 2.0):
            s.add(tk.tube([(x, sy * (Y + 0.10), z0 - 0.6), (x, sy * (Y + 0.10), z1 + 0.6)], 0.024, 8, col, GALV))
        for z in pitch(z0, z1, 2.0):
            s.add(tk.tube([(x0, sy * (Y + 0.15), z), (x1 + 0.5, sy * (Y + 0.15), z)], 0.024, 8, col, GALV))
    return s.join()


MODULES = {
    "SM_GB_Slab": slab, "SM_GB_SlabRig": lambda: slab(21, True), "SM_GB_ExpJoint": exp_joint, "SM_GB_Rail": rail_bay, "SM_GB_RailPost": rail_single, "SM_GB_Lamp": lamp_post,
    "SM_GB_HangerFoot": hanger_foot, "SM_GB_HangerRope": hanger_rope, "SM_GB_CableBand": cable_band, "SM_GB_MainCable": main_cable,
    "SM_GB_Tower": tower, "SM_GB_Pier": pier, "SM_GB_Gantry": gantry, "SM_GB_Services": services, "SM_GB_Sheeting": sheeted,
}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    kit.MODULES = MODULES
    rows, _ = kit.main(argv)
    print("@@JSON@@" + json.dumps({"modules": rows}))
