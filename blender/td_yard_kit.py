"""THE DROP - what stands behind Low Bank's terraces (blender/td_yard_layout.py places it, unreal/Python/td_ue_yards.py
imports it).

  blender -b --factory-startup -P blender/td_yard_kit.py -- [export] [<name part> ...]   ->  export/yards/SM_Yard_*.fbx

Metres, Z up, built with td_roof_lib.py. Origins: a wing (SM_Yard_Wing*, Flat*, Lean, Store) stands with its left edge on
the house's party line and its back on the house's back wall, +Y out into the yard. A side wall (SM_Yard_Side*) runs from
the origin along +Y on the party line; a back wall (SM_Yard_Back*) along +X, its outer face to the lane at y = 0. All else
stands on the middle of its foot, its working side to -Y.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_roof_kit as roofkit  # noqa: E402
import td_roof_lib as lib  # noqa: E402
from td_roof_lib import Kit  # noqa: E402

OUT = os.path.join(lib.ROOT, "export", "yards")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
WINDOW = "M_City_Window"


# ------------------------------------------------------------------ walls with openings, slated slopes, planks
def glass(k):
    """City window glass (M_City_Window): vertex red is the room's own random number."""
    r = k.rng.random()
    k.cur = (WINDOW, (r, r, r), 0.1, 0.0, 0, 0.0)


def wall(k, o, t, W, H, ops=(), depth=0.10, paint=False, top=None, door_mul=0.9):
    """A brick wall face seen from outside, from o along t; ops: (x0, x1, z0, z1, "win" | "door" | "dark"). top(x): a
    sloping head instead of H."""
    o, t = Vector(o), Vector(t).normalized()
    n = t.cross(Z)
    xs = sorted({0.0, W, *[v for p in ops for v in p[:2]]})
    zs = sorted({0.0, H, *[v for p in ops for v in p[2:4]]})

    def P(x, z, d=0.0):
        return o + t * x + Z * z - n * d
    k.brick(paint)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(p[0] < cx < p[1] and p[2] < cz < p[3] for p in ops):
                continue
            if top is None or zs[j + 1] < H - 1e-6:
                k.mesh([P(xs[i], zs[j]), P(xs[i + 1], zs[j]), P(xs[i + 1], zs[j + 1]), P(xs[i], zs[j + 1])], [(0, 1, 2, 3)])
            else:
                m = max(1, int((xs[i + 1] - xs[i]) / 0.5))
                for q in range(m):
                    a, b = xs[i] + (xs[i + 1] - xs[i]) * q / m, xs[i] + (xs[i + 1] - xs[i]) * (q + 1) / m
                    k.mesh([P(a, zs[j]), P(b, zs[j]), P(b, top(b)), P(a, top(a))], [(0, 1, 2, 3)])
    for (x0, x1, z0, z1, kind) in ops:
        k.brick(paint)
        d = depth
        for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
            k.mesh([P(*a), P(*b), P(*b, d), P(*a, d)], [(0, 1, 2, 3)])
        old = k.M
        k.M = old @ lib.Matrix((t, -n, Z)).transposed().to_4x4()
        k.M.translation = (old @ lib.Matrix.Translation(o)).translation
        if kind == "win":
            glass(k)
            k.mesh([(x0, d, z0), (x1, d, z0), (x1, d, z1), (x0, d, z1)], [(0, 1, 2, 3)])
            k.ink("white", 0.85)
            f = 0.055
            for q in ((x0, x1, z0, z0 + f), (x0, x1, z1 - f, z1), (x0, x0 + f, z0 + f, z1 - f), (x1 - f, x1, z0 + f, z1 - f), ((x0 + x1) / 2 - 0.03, (x0 + x1) / 2 + 0.03, z0 + f, z1 - f)):
                k.box(q[0], q[1], d - 0.05, d - 0.002, q[2], q[3])
            k.ink("stone", 0.95)
            k.box(x0 - 0.06, x1 + 0.06, -0.06, d - 0.045, z0 - 0.075, z0 + 0.012, bev=0.006)       # on the bricks, up to the frame
            k.box(x0 - 0.10, x1 + 0.10, -0.012, 0.0, z1, z1 + 0.15)
        elif kind == "door":
            k.ink("oldwood", 1.1)
            k.box(x0, x0 + 0.05, d - 0.06, d, z0, z1)
            k.box(x1 - 0.05, x1, d - 0.06, d, z0, z1)
            k.box(x0, x1, d - 0.06, d, z1 - 0.05, z1)
            k.ink("door", door_mul)
            k.box(x0 + 0.05, x1 - 0.05, d - 0.035, d, z0 + 0.01, z1 - 0.05)
            w = (x1 - x0 - 0.10) / 6
            sd = k.cur[5]
            for q in range(1, 6):
                k.ink("dark")
                k.box(x0 + 0.05 + q * w - 0.003, x0 + 0.05 + q * w + 0.003, d - 0.0365, d - 0.034, z0 + 0.02, z1 - 0.06)
            k.ink("door", door_mul * 0.92, seed=sd)
            for zz in (z0 + 0.25, z1 - 0.40):
                k.box(x0 + 0.08, x1 - 0.08, d - 0.05, d - 0.035, zz, zz + 0.1)
            k.ink("rust")
            k.box(x1 - 0.17, x1 - 0.10, d - 0.055, d - 0.035, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03)
            k.ink("stone", 0.9)
            k.box(x0 - 0.05, x1 + 0.05, -0.06, d, z0 - 0.06, z0 + 0.012, bev=0.008)
            k.box(x0 - 0.10, x1 + 0.10, -0.012, 0.0, z1, z1 + 0.15)
        else:
            k.ink("dark")
            k.mesh([(x0, d, z0), (x1, d, z0), (x1, d, z1), (x0, d, z1)], [(0, 1, 2, 3)])
        k.M = old


def slated(k, p0, along, up, W, L, ink="slate", gauge=0.22, w=0.27, lost=0.02, skip=None):
    """A slope of real slates, tail by tail from the eaves (p0 is its lower left corner seen from outside)."""
    p0, a, u = Vector(p0), Vector(along).normalized(), Vector(up).normalized()
    n = a.cross(u)
    k.ink("oldwood", 0.35)                                 # the boards under them, seen from below at the eaves
    k.plate([p0 - n * 0.004, p0 + a * W - n * 0.004, p0 + a * W + u * L - n * 0.004, p0 + u * L - n * 0.004], 0.022)
    rows = int(math.ceil(L / gauge))
    r = k.rng
    for j in range(rows):
        s0, s1 = j * gauge, min(L, j * gauge + gauge * 1.35)
        x = -(w / 2 if j % 2 else 0.0)
        while x < W - 0.02:
            x0, x1 = max(0.0, x) + 0.002, min(W, x + w) - 0.002
            x += w
            if x1 - x0 < 0.03 or r.random() < lost or (skip and skip((x0 + x1) / 2, s0)):
                continue
            k.ink(ink, r.uniform(0.72, 1.35))
            dz, sl, tw = r.uniform(0.013, 0.018), 0.0, 0.0
            if r.random() < 0.025:
                sl, tw = r.uniform(0.03, 0.09), r.uniform(-0.05, 0.05)
            q = [(x0 + tw, s0 - sl), (x1 + tw, s0 - sl), (x1, s1 - sl), (x0, s1 - sl)]
            T = [p0 + a * c + u * d + n * (dz if i < 2 else 0.004) for i, (c, d) in enumerate(q)]
            B = [T[0] - n * 0.008, T[1] - n * 0.008]
            fs = [(0, 1, 2, 3), (4, 5, 1, 0), (5, 2, 1), (4, 0, 3)]
            if x0 < 0.02 or x1 > W - 0.02 or j == 0:       # those that stick out show their undersides
                fs.append((4, 3, 2, 5))
            k.mesh(T + B, fs)


def planks(k, x0, x1, y, z0, z1, w=0.12, t=0.018, ink="timber", mul=1.0, gap=0.004, ragged=0.0, lost=0.0, seed=0.4):
    """Upright boards facing -Y between x0 and x1, their backs at y."""
    n = max(1, round((x1 - x0) / w))
    p = (x1 - x0) / n
    for i in range(n):
        if k.rng.random() < lost:
            continue
        k.ink(ink, mul * k.rng.uniform(0.72, 1.15), seed=seed)
        dz = k.rng.uniform(-1, 1) * ragged
        k.box(x0 + i * p + gap / 2, x0 + (i + 1) * p - gap / 2, y - t - k.rng.uniform(0, 0.004), y, z0 + k.rng.uniform(0, 0.02), z1 + dz)


def gutter(k, p0, p1, down=None):
    p0, p1 = Vector(p0), Vector(p1)
    k.ink("black", 1.5)
    prof = [(0.055 * math.cos(math.pi + math.pi * i / 6), 0.055 * math.sin(math.pi + math.pi * i / 6)) for i in range(7)] + [(0.048 * math.cos(-math.pi * i / 6), 0.048 * math.sin(-math.pi * i / 6)) for i in range(7)]
    k.extrude(prof, p0, p1)
    if down is not None:
        d = Vector(down)
        k.tube([d, d - Z * 0.12, Vector((d.x, d.y, 0.25)) + Z * 0.0], 0.034, 7)


def corrugated(k, p0, along, up, W, L, amp=0.022, pitch=0.13, ink="galv", mul=0.8, thick=0.004):
    p0, a, u = Vector(p0), Vector(along).normalized(), Vector(up).normalized()
    n = a.cross(u)
    k.ink(ink, mul)
    m = max(8, int(W / pitch * 5))
    k.grid(lambda s, t: p0 + a * (s * W) + u * (t * L) + n * (amp * math.sin(s * W / pitch * 2 * math.pi) + 0.004), m, 2, thick)


# ------------------------------------------------------------------ what houses have grown at the back
def wing2(name, hw, variant, seed):
    """The original two-storey scullery wing under its own gable; hw: the house's width (5 or 6)."""
    k = Kit(name, seed, ao=0.7)
    W, L, E = hw - 1.58, 3.6, 4.55
    rise = (W / 2) * 0.72
    R = E + rise
    def head(x):
        return E + rise * (1 - abs(x - W / 2) / (W / 2))
    win1 = (W * 0.30, W * 0.30 + 1.0, 3.05, 4.15, "win")
    ops = [(0.45, 1.65, 1.0, 2.1, "win"), win1] if variant == 0 else [(W - 1.35, W - 0.45, 0.02, 2.05, "door"), (0.4, 1.3, 1.05, 2.05, "win"), (W * 0.45, W * 0.45 + 0.8, 3.15, 4.15, "win")]
    wall(k, (W, L, 0), -X, W, E, ops, top=None)
    k.brick()                                              # the gable
    k.mesh([(W, L, E), (0, L, E), (W / 2, L, R)], [(0, 1, 2)])
    side = [(L - 1.3, L - 0.35, 0.02, 2.05, "door"), (0.7, 1.35, 1.25, 2.05, "win"), (1.4, 2.2, 3.15, 4.15, "win")] if variant == 0 else [(0.9, 1.9, 1.05, 2.1, "win"), (1.1, 1.8, 3.2, 4.1, "win")]
    wall(k, (W, 0, 0), Y, L, E, side)
    wall(k, (0, L, 0), -Y, L, E, [])
    sl = math.hypot(W / 2, rise)
    slated(k, (W + 0.10 * W / (2 * sl), -0.02, E - 0.10 * rise / sl), Y, (-W / 2, 0, rise), L + 0.08, sl + 0.10, "slate")
    slated(k, (-0.10 * W / (2 * sl), L + 0.06, E - 0.10 * rise / sl), -Y, (W / 2, 0, rise), L + 0.08, sl + 0.10, "slate")
    for q in range(8):                                     # ridge tiles
        y0 = 0.0 + q * (L + 0.06) / 8
        k.ink("terracotta", k.rng.uniform(0.6, 1.0))
        with k.at(W / 2, 0, R + 0.0, rx=0):
            k.extrude([(0.13, -0.10), (0.125, -0.085), (0.0, 0.035), (-0.125, -0.085), (-0.13, -0.10), (0.0, 0.012)], (0, y0 + 0.004, 0), (0, y0 + (L + 0.06) / 8 - 0.004, 0))
    k.ink("mortar", 0.8)                                   # the verge, bedded in mortar
    for s in (-1, 1):
        a = Vector((W / 2 + s * W / 2, L, E))
        b = Vector((W / 2, L, R))
        d = (b - a).normalized()
        up = Vector((-d.z, 0, d.x)) * (1 if d.x > 0 else -1)
        q = [a + Y * 0.045 - up * 0.05, b + Y * 0.045 - up * 0.05, b + Y * 0.045 + up * 0.012, a + Y * 0.045 + up * 0.012]
        k.plate(q if s > 0 else q[::-1], 0.05)
    if variant == 0:                                       # the copper's flue: a slim stack on the gable
        k.brick()
        k.box(W / 2 - 0.25, W / 2 + 0.25, L - 0.36, L + 0.004, R - 0.35, R + 0.75)
        k.box(W / 2 - 0.29, W / 2 + 0.29, L - 0.40, L + 0.044, R + 0.60, R + 0.68)
        with k.at(W / 2, L - 0.18, R + 0.70):
            roofkit.pot(k, "A" if seed % 2 else "F")
        k.ink("lead", 0.9)
        k.box(W / 2 - 0.27, W / 2 + 0.27, L - 0.38, L + 0.02, R - 0.28, R - 0.05)
    gutter(k, (W + 0.09, 0.0, E - 0.04), (W + 0.09, L + 0.02, E - 0.05), (W + 0.05, 0.12, E - 0.08))
    k.ink("greypvc" if variant else "black", 1.3)          # the soil stack in the corner
    k.tube([(W + 0.07, 0.38, 0.05), (W + 0.07, 0.38, E + 1.5)], 0.05, 8)
    k.tube([(W + 0.07, 0.38, 2.6), (W + 0.07, 1.0, 2.75), (W - 0.02, 1.0, 2.75)], 0.045, 8)
    for z in (0.8, 2.3, 3.9):
        k.cyl((W + 0.07, 0.38, z), (W + 0.07, 0.38, z + 0.1), 0.062, n=8)
    k.ink("cable")
    k.tube([(W + 0.012, 0.6, E - 0.2), (W + 0.012, 2.6, E - 0.24), (W + 0.012, 2.62, 2.5), (W + 0.012, 3.4, 2.4)], 0.006, 4)
    return k


def wing1(name, hw, variant, seed):
    """The single-storey scullery: a lean-to against the party wall, slated, with its copper's little chimney."""
    k = Kit(name, seed, ao=0.6)
    W, L, E, R = hw - 1.58, 3.2, 2.25, 3.35
    def head(x):                                           # seen from the lane the high side is on the right
        return E + (R - E) * x / W
    wall(k, (W, L, 0), -X, W, 2.2, [(0.5, 1.6, 0.95, 1.95, "win")] if variant == 0 else [(0.35, 1.2, 0.02, 2.0, "door"), (1.7, 2.5, 1.0, 1.95, "win")], top=head, paint=variant == 1)
    wall(k, (W, 0, 0), Y, L, E, [(L - 1.2, L - 0.35, 0.02, 2.0, "door"), (0.6, 1.5, 1.05, 1.95, "win")] if variant == 0 else [(1.0, 2.1, 1.0, 1.95, "win")], paint=variant == 1)
    wall(k, (0, L, 0), -Y, L, R, [])
    sl = math.hypot(W, R - E)
    slated(k, (W + 0.10 * W / sl, -0.01, E - 0.10 * (R - E) / sl), Y, (-W, 0, R - E), L + 0.07, sl + 0.08, "slate" if variant == 0 else "slate")
    k.ink("lead")
    k.plate([(W + 0.02, 0.006, E + 0.03), (W + 0.02, 0.006, E + 0.17), (0.0, 0.006, R + 0.17), (0.0, 0.006, R + 0.03)][::-1], 0.012)
    k.ink("stone", 0.8)
    k.box(-0.10, 0.10, -0.02, L + 0.05, R + 0.03, R + 0.09, bev=0.01)
    if variant == 0:
        k.brick()
        k.box(0.0, 0.42, L - 0.45, L + 0.004, R - 0.4, R + 0.95)
        k.box(-0.04, 0.46, L - 0.49, L + 0.044, R + 0.80, R + 0.88)
        with k.at(0.21, L - 0.225, R + 0.88):
            roofkit.pot(k, "F")
    else:                                                  # a small roof window, and a boiler flue with its plume guard
        with k.at(W * 0.5, L * 0.45, E + (R - E) * 0.5 + 0.02, ry=math.degrees(math.atan2(R - E, W)), rz=0):
            k.ink("steel")
            k.box(-0.42, 0.42, -0.33, 0.33, 0.0, 0.07, bev=0.01)
            k.ink("glass")
            k.box(-0.36, 0.36, -0.27, 0.27, 0.07, 0.073)
        k.ink("white")
        k.cyl((W, 2.6, 1.8), (W + 0.16, 2.6, 1.8), 0.055, n=12)
        k.ink("black", 2)
        k.cyl((W + 0.10, 2.6, 1.8), (W + 0.165, 2.6, 1.8), 0.075, n=12)
    gutter(k, (W + 0.10, 0.0, E - 0.05), (W + 0.10, L + 0.03, E - 0.06), (W + 0.06, 0.12, E - 0.09))
    return k


def flat_extension(name, hw, seed):
    """A flat-roofed kitchen from forty years ago: rendered block, a wide window and a half-glazed door, a leaking felt roof."""
    k = Kit(name, seed, ao=0.6)
    W, L, E = hw - 0.05, 3.0, 2.45
    k.ink("render", 1.0)
    k.box(0.05, W, 0.0, L, -0.02, E)
    k.ink("concrete", 0.7)
    k.box(0.03, W + 0.02, 0.0, L + 0.02, -0.02, 0.16)
    a, b = 0.6, W - 1.75
    glass(k)
    k.box(a, b, L, L + 0.004, 0.95, 2.05)
    glass(k)
    k.box(W - 1.35, W - 0.45, L, L + 0.004, 0.10, 2.1)
    k.ink("white", 0.9)
    for (p, q, r, s) in ((a - 0.05, b + 0.05, 0.90, 0.96), (a - 0.05, b + 0.05, 2.04, 2.10), (a - 0.05, a + 0.01, 0.9, 2.1), (b - 0.01, b + 0.05, 0.9, 2.1), ((a + b) / 2 - 0.03, (a + b) / 2 + 0.03, 0.9, 2.1),
                         (W - 1.40, W - 1.30, 0.03, 2.15), (W - 0.50, W - 0.40, 0.03, 2.15), (W - 1.35, W - 0.45, 2.05, 2.15), (W - 1.35, W - 0.45, 0.03, 0.95)):
        k.box(p, q, L, L + 0.045, r, s)
    k.ink("concrete", 0.9)
    k.box(a - 0.1, b + 0.1, L, L + 0.09, 0.84, 0.90, bev=0.008)
    k.box(W - 1.5, W - 0.3, L, L + 0.4, 0.0, 0.10, bev=0.01)
    k.ink("oldwood", 0.9)
    k.box(0.02, W + 0.03, L + 0.02, L + 0.05, E - 0.06, E + 0.13)
    k.box(W, W + 0.03, 0.0, L + 0.05, E - 0.06, E + 0.13)
    k.box(0.0, 0.05, 0.0, L + 0.05, E - 0.06, E + 0.13)
    k.ink("feltgreen")
    with k.at(0, 0, E + 0.02, rx=-1.0):
        for q in range(4):
            k.ink("feltgreen", k.rng.uniform(0.75, 1.2))
            k.box(0.05, W, q * 0.78, min(L + 0.02, q * 0.78 + 0.83), 0.0 + 0.004 * q, 0.10 + 0.004 * q)
    k.ink("lead")
    k.box(0.0, W, 0.0, 0.015, E + 0.1, E + 0.28)
    with k.at(W * 0.45, 1.5, E + 0.10):
        k.ink("felt", 0.8)
        k.box(-0.5, 0.5, -0.5, 0.5, 0.0, 0.15)
        k.ink("glass", 1.4)
        def f(u, v):
            e = (1 - abs(u * 2 - 1) ** 3) * (1 - abs(v * 2 - 1) ** 3)
            return ((u - 0.5) * 0.96, (v - 0.5) * 0.96, 0.15 + 0.16 * max(0.0, e) ** 0.55)
        k.grid(f, 8, 8, back=False)
    gutter(k, (0.0, L + 0.11, E - 0.0), (W + 0.02, L + 0.11, E - 0.02), (W - 0.12, L + 0.09, E - 0.04))
    k.ink("greypvc")
    k.tube([(0.35, L + 0.05, 0.05), (0.35, L + 0.05, 0.75), (0.35, L - 0.02, 0.75)], 0.021, 6)
    return k


def lean(seed=5):
    """A timber and corrugated plastic lean-to over the back door: right half of the back wall, 1.75 wide, 1.9 deep."""
    k = Kit("SM_Yard_Lean", seed, ao=0.5)
    W, L = 1.75, 1.9
    for (x, y) in ((0.03, L - 0.03), (W - 0.03, L - 0.03), (W * 0.45, L - 0.03)):
        k.ink("timber", 0.9, seed=0.1)
        k.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.0, 2.02)
    k.ink("timber", 0.8, seed=0.1)
    k.box(-0.005, W + 0.005, L - 0.065, L + 0.005, 1.98, 2.06)
    k.box(0, W, 0.0, 0.05, 2.5, 2.58)
    k.box(0.03, W * 0.45, L - 0.05, L - 0.01, 0.0, 0.8)
    for x in (0.03, W / 2, W - 0.03):
        k.tube([(x, 0.0, 2.55), (x, L + 0.1, 2.03)], 0.025, 4)
    corrugated(k, (W + 0.08, L + 0.14, 2.05), -X, (0, -1.0, 0.255), W + 0.16, 2.1, 0.012, 0.076, "grp", 0.75)
    k.ink("grp", 0.5)
    k.box(0.02, W * 0.45, L - 0.035, L - 0.03, 0.8, 1.98)
    k.box(0.002, 0.008, 0.02, L - 0.05, 0.0, 2.0)
    k.ink("timber", 0.8, seed=0.1)
    for z in (0.8, 1.4):
        k.box(0, W * 0.45, L - 0.055, L - 0.015, z, z + 0.04)
        k.box(0.008, 0.038, 0.0, L - 0.06, z, z + 0.04)
    k.ink("plastic")
    with k.at(0.35, 1.2, 0):
        k.lathe([(0.13, 0.0), (0.17, 0.32), (0.18, 0.33), (0.16, 0.33), (0.12, 0.03)], 14, caps=(True, False))
    return k


def store(seed=6):
    """A shop's back store: painted block, steel door, a shutter, a corrugated roof held down with bricks."""
    k = Kit("SM_Yard_Store", seed, ao=0.6)
    W, L, E, R = 4.0, 2.8, 2.35, 2.75
    wall(k, (W, L, 0), -X, W, E, [(0.5, 1.45, 0.02, 2.05, "door"), (2.1, 3.3, 1.45, 1.95, "dark")], paint=True)
    wall(k, (W, 0, 0), Y, L, 2.2, [], paint=True, top=lambda x: R + (E - R) * x / L)
    wall(k, (0, L, 0), -Y, L, 2.2, [], paint=True, top=lambda x: E + (R - E) * x / L)
    k.ink("steel")
    for q in range(6):
        k.tube([(W - 2.15 - q * 0.22, L + 0.0, 1.43), (W - 2.15 - q * 0.22, L + 0.0, 1.97)], 0.008, 5)
    corrugated(k, (W + 0.12, L + 0.22, E + 0.02), -X, (0, -1.0, (R - E) / L), W + 0.24, L + 0.25, 0.022, 0.13, "galv", 0.65)
    for (x, y) in ((0.5, 2.6), (1.7, 2.5), (3.1, 2.7), (2.4, 0.9), (0.9, 1.2)):
        k.ink("terracotta", k.rng.uniform(0.5, 0.9))
        with k.at(x, y, R - (R - E) * y / L + 0.05, rz=k.rng.uniform(-40, 40), rx=-8):
            k.box(-0.105, 0.105, -0.05, 0.05, 0.0, 0.065, bev=0.004)
    k.ink("white", 0.8)
    k.box(W - 1.1, W - 0.9, L + 0.0, L + 0.09, 2.12, 2.26, bev=0.02)
    return k


# ------------------------------------------------------------------ walls round the yards
def side_wall(name, L, style, seed):
    """A wall or fence along +Y on the party line, L long."""
    k = Kit(name, seed, ao=0.6)
    r = k.rng
    if style == "fence":
        n = max(1, round(L / 1.83))
        p = L / n
        for i in range(n + 1):
            k.ink("concrete", r.uniform(0.8, 1.05))
            y = min(L - 0.05, max(0.05, i * p))
            with k.at(0, y, 0, rx=r.uniform(-1.2, 1.2), ry=r.uniform(-1.5, 1.5)):
                k.box(-0.05, 0.05, -0.05, 0.05, -0.05, 1.92, bev=0.008)
        for i in range(n):
            y0, y1 = i * p + 0.06, (i + 1) * p - 0.06
            k.ink("concrete", 0.85)
            k.box(-0.022, 0.022, y0, y1, -0.02, 0.24)
            if r.random() < 0.08:
                continue
            tilt = r.uniform(-1.5, 1.5) if r.random() < 0.8 else r.uniform(-6, 6)
            h = 1.55
            with k.at(0, 0, 0.25, ry=tilt):
                m = 13                                     # lapped slats, bellied a little
                s = r.random()
                for q in range(m):
                    k.ink("timber", r.uniform(0.75, 1.15), seed=s)
                    z = q * h / m
                    k.plate([(0.012, y0, z), (0.012, y1, z), (0.004, y1, z + h / m + 0.02), (0.004, y0, z + h / m + 0.02)], 0.008)
                    k.plate([(-0.012, y1, z), (-0.012, y0, z), (-0.004, y0, z + h / m + 0.02), (-0.004, y1, z + h / m + 0.02)], 0.004)
                k.ink("timber", 0.85, seed=s)
                for (a, b) in ((y0 - 0.004, y0 + 0.04), ((y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02), (y1 - 0.04, y1 + 0.004)):
                    k.box(-0.022, 0.026, a, b, 0.0, h)
                k.box(-0.03, 0.03, y0 - 0.006, y1 + 0.006, h, h + 0.025)
        return k
    h = 1.75 if style == "A" else 1.45
    k.brick(True)
    n = max(1, round(L / 1.2))
    for i in range(n):                                     # in short lengths, so that the wall can step and lean
        y0, y1 = L * i / n, L * (i + 1) / n
        hh = h + (0.45 if i == 0 and style == "A" else 0.0)
        k.brick(True)
        k.box(-0.1075, 0.1075, y0, y1, -0.05, hh, skip="-z")
    for y in ([L * 0.36, L * 0.70] if L > 4.5 else [L * 0.5]):
        k.brick(True)
        k.box(-0.16, 0.16, y - 0.16, y + 0.16, -0.05, h + 0.02, skip="-z")
    if style == "A":
        y = 1.0 if n > 1 else 0.0
        a = L / n
        roofkit.coping(k, 0, 0, 0, a, 0.30, h + 0.45, t=0.05, piece=0.6, loose=0.6)
        roofkit.coping(k, 0, a, 0, L, 0.30, h, t=0.05, piece=0.6, loose=0.8)
    else:                                                  # brick on edge, half of it loose, and a trellis somebody put on top
        m = int(L / 0.078)
        for i in range(m):
            if r.random() < 0.05:
                continue
            k.brick(True)
            with k.at(r.uniform(-0.006, 0.006), (i + 0.5) * L / m, h, rz=r.uniform(-3, 3)):
                k.box(-0.1125, 0.1125, -0.033, 0.033, 0.0, 0.105)
        y0, y1, s = L * 0.38, L * 0.98, 0.21
        for y in (y0, (y0 + y1) / 2, y1):
            k.ink("timber", 0.8, seed=s)
            k.box(0.11, 0.15, y - 0.02, y + 0.02, h - 0.5, h + 0.62)
        for q in range(int((y1 - y0) / 0.17)):
            for d in (-1, 1):
                yy = y0 + q * 0.17
                e = yy + d * 0.5
                if y0 - 0.01 <= e <= y1 + 0.01:
                    k.ink("timber", r.uniform(0.7, 1.0), seed=s)
                    k.tube([(0.13 + 0.006 * d, yy, h + 0.12), (0.13 + 0.006 * d, e, h + 0.60)], 0.008, 4)
    return k


def gate(k, x0, x1, h, seed_, lean_=0.0, open_=0.0):
    """A ledged and braced plank gate in an opening of a back wall (its outer face towards +Y, the lane)."""
    s = 0.37
    k.ink("oldwood", 0.9)
    for x in (x0, x1 - 0.07):
        k.box(x, x + 0.07, -0.16, -0.06, 0.0, h + 0.05)
    with k.at(x0 + 0.07, -0.08, 0.05, rz=-open_, ry=lean_):
        w = x1 - x0 - 0.15
        n = round(w / 0.115)
        for i in range(n):
            k.ink("door", k.rng.uniform(0.65, 1.1), seed=s)
            k.box(i * w / n + 0.002, (i + 1) * w / n - 0.002, -0.02, 0.0, k.rng.uniform(0.0, 0.05), h - 0.08 + k.rng.uniform(-0.01, 0.01))
        k.ink("door", 0.7, seed=s)
        for z in (0.25, h * 0.52, h - 0.35):
            k.box(0.01, w - 0.01, -0.045, -0.02, z, z + 0.10)
        k.ink("rust", 0.8)
        for z in (0.28, h - 0.32):
            k.box(0.0, 0.42, 0.0, 0.006, z, z + 0.035)
        k.cyl((w - 0.09, 0.0, h * 0.5), (w - 0.09, 0.02, h * 0.5), 0.03, n=10)
        k.box(w - 0.13, w - 0.05, 0.0, 0.004, h * 0.5 - 0.07, h * 0.5 + 0.07)


def back_wall(name, W, style, side, seed):
    """The wall on the back lane: brick with a plank gate, with wide doors, a close-boarded fence, or half fallen down."""
    k = Kit(name, seed, ao=0.6)
    r = k.rng
    h = 1.95
    gx0 = 0.28 if side == 0 else W - 1.22
    gx1 = gx0 + 0.94
    if style == "gate":
        k.brick(True)
        for (a, b) in ((0.0, gx0 - 0.08), (gx1 + 0.08, W)):              # into the piers, not through them
            if b - a > 0.05:
                m = max(1, round((b - a) / 1.3))
                for q in range(m):
                    k.brick(True)
                    k.box(a + (b - a) * q / m, a + (b - a) * (q + 1) / m, -0.215, 0.0, -0.05, h, skip="-z")
                c0, c1 = max(a, gx1 + 0.16) if a > 0 else a, min(b, gx0 - 0.16) if a == 0 else b
                if c1 - c0 > 0.05:
                    roofkit.coping(k, c0, -0.1075, c1, -0.1075, 0.31, h, t=0.055, piece=0.62, loose=0.7)
        for x in (gx0, gx1):                               # gate piers, a stone cap on each
            k.brick(True)
            k.box(x - 0.17 if x == gx0 else x, x if x == gx0 else x + 0.17, -0.25, 0.035, -0.05, h + 0.12, skip="-z")
            k.ink("stone", 0.9)
            k.box((x - 0.20) if x == gx0 else x - 0.03, (x + 0.03) if x == gx0 else x + 0.20, -0.28, 0.065, h + 0.12, h + 0.19, bev=0.02)
        gate(k, gx0, gx1, h, seed, open_=0.0 if r.random() < 0.7 else 22.0)
        k.ink("stone", 0.8)
        k.box(gx0, gx1, -0.24, 0.05, -0.05, 0.035, bev=0.01)
        k.ink("concrete", 0.8)                             # the old hatch to the coal or the privy, bricked or boarded
        hx = W - 1.35 if side == 0 else 0.75
        k.ink("oldwood")
        k.box(hx, hx + 0.55, 0.0, 0.02, 0.42, 1.0)
        k.ink("stone", 0.85)
        k.box(hx - 0.08, hx + 0.63, 0.0, 0.03, 1.0, 1.11)
        k.box(hx - 0.05, hx + 0.60, 0.0, 0.045, 0.36, 0.42)
    elif style == "doors":
        a, b = W / 2 - 1.3, W / 2 + 1.3
        for (p, q) in ((0.0, a), (b, W)):
            k.brick(True)
            k.box(p, q, -0.215, 0.0, -0.05, 2.25, skip="-z")
            roofkit.coping(k, p, -0.1075, q, -0.1075, 0.31, 2.25, t=0.055, piece=0.6, loose=0.7)
        k.ink("rust", 0.7)                                 # a steel beam over, a pair of boarded doors or a shutter
        k.box(a - 0.15, b + 0.15, -0.18, -0.03, 2.25, 2.43)
        if seed % 2:
            for s_ in (0, 1):
                x0 = a + s_ * 1.3
                planks(k, x0 + 0.02, x0 + 1.28, -0.05, 0.05, 2.2, 0.14, 0.025, "door", 0.9, lost=0.02, seed=0.66)
                k.ink("door", 0.7, seed=0.66)
                for z in (0.3, 1.1, 1.9):
                    k.box(x0 + 0.03, x0 + 1.27, -0.10, -0.075, z, z + 0.12)
                k.ink("rust", 0.8)
                for z in (0.33, 1.93):
                    k.box(x0 + (0.02 if s_ == 0 else 0.68), x0 + (0.62 if s_ == 0 else 1.28), -0.05, -0.044, z, z + 0.045)
        else:
            k.ink("paint", 0.85, seed=0.3)
            for q in range(28):
                z = 0.03 + q * 0.0785
                k.plate([(b - 0.02, -0.07, z), (a + 0.02, -0.07, z), (a + 0.02, -0.055, z + 0.045), (b - 0.02, -0.055, z + 0.045)], 0.004)
                k.plate([(b - 0.02, -0.055, z + 0.045), (a + 0.02, -0.055, z + 0.045), (a + 0.02, -0.07, z + 0.0785), (b - 0.02, -0.07, z + 0.0785)], 0.004)
            k.box(a - 0.05, b + 0.05, -0.02, 0.24, 2.05, 2.42, bev=0.02)
        k.ink("concrete", 0.7)
        k.box(a, b, -0.24, 0.10, -0.05, 0.03)
    elif style == "fence":
        for x in [0.04 + i * (W - 0.08) / round(W / 1.7) for i in range(round(W / 1.7) + 1)]:
            k.ink("oldwood", r.uniform(0.7, 1.0))
            k.box(x - 0.045, x + 0.045, -0.13, -0.04, -0.05, 1.85)
        k.ink("timber", 0.8, seed=0.4)
        for z in (0.35, 1.0, 1.6):
            for (a, b) in ((0.0, gx0), (gx1, W)):
                if b - a > 0.1:
                    k.box(a, b, -0.075, -0.035, z, z + 0.075)
        with k.at(0, 0, 0, rz=0):
            for (a, b) in ((0.0, gx0), (gx1, W)):
                if b - a > 0.1:
                    with k.at(b, -0.035, 0, rz=180):
                        planks(k, 0.0, b - a, 0.0, 0.04, 1.82, 0.10, 0.014, "timber", 1.0, 0.002, 0.012, 0.02)
        gate(k, gx0, gx1, 1.8, seed, lean_=1.2)
    else:                                                  # ruin: the wall has come down in the middle and been stopped up
        def top(x):
            u = (x - W * 0.55) / (W * 0.28)
            return h if abs(u) > 1 else h - 1.35 * (1 - u * u) + 0.10 * math.sin(9 * x)
        m = round(W / 0.225)
        for i in range(m):
            a, b = W * i / m, W * (i + 1) / m
            t = max(0.3, round(top((a + b) / 2) / 0.075) * 0.075)
            k.brick(True)
            k.box(a, b, -0.215, 0.0, -0.05, t, skip="-z")
            if t > h - 0.02:
                k.ink("stone", r.uniform(0.7, 1.1))
                k.box(a + 0.003, b - 0.003, -0.26, 0.045, t, t + 0.05, bev=0.008)
        with k.at(W * 0.55 + 0.9, -0.30, 0.0, rx=6):
            corrugated(k, (0.0, 0.0, 0.02), -X, Z, 1.75, 1.75, 0.02, 0.10, "rust", 1.3)
        k.ink("oldwood")
        k.box(W * 0.55 - 1.1, W * 0.55 + 1.1, -0.36, -0.31, 0.9, 1.0)
        for i in range(34):
            k.brick()
            with k.at(W * 0.55 + r.uniform(-1.1, 1.1), r.uniform(0.05, 0.6), 0.03 + 0.05 * r.random(), rz=r.uniform(0, 360), rx=r.uniform(-25, 25), ry=r.uniform(-15, 15)):
                k.box(-0.105, 0.105, -0.05, 0.05, 0.0, 0.065, bev=0.005)
        k.ink("mortar", 0.7)
        k.blob((W * 0.55, 0.22, 0.02), (1.9, 0.8, 0.22), 14, 5, 0.25, 3, 0.4)
    return k


# ------------------------------------------------------------------ the ground
def ground(name, kind, seed=1):
    """1 x 1 m of patio, laid out in the world by its material; the layout scales it. Its top is 4 cm up."""
    k = Kit(name, seed, ao=0.2)
    k.soil(kind)
    k.box(-0.5, 0.5, -0.5, 0.5, -0.05, 0.04, bev=0.006)
    return k


def lane(seed=2):
    """4 m of back lane, 2.8 m wide along X: setts falling to a channel in the middle, a kerb stone each side."""
    k = Kit("SM_Yard_Lane", seed, ao=0.2)
    k.soil(4)
    ys = [-1.25, -0.9, -0.5, -0.14, 0.14, 0.5, 0.9, 1.25]
    zs = [0.055, 0.045, 0.028, 0.008, 0.008, 0.028, 0.045, 0.055]
    v = [(x, y, z) for x in (-2.0, 2.0) for y, z in zip(ys, zs)]
    n = len(ys)
    k.mesh(v, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], smooth=True)
    for s in (-1, 1):
        for q in range(5):
            k.ink("stone", k.rng.uniform(0.65, 1.0))
            with k.at(-2.0 + (q + 0.5) * 0.8, s * 1.325, 0, rz=k.rng.uniform(-0.5, 0.5)):
                k.box(-0.396, 0.396, -0.075, 0.075, -0.05, 0.075 + k.rng.uniform(-0.006, 0.006), bev=0.012)
    return k


# ------------------------------------------------------------------ outhouses, sheds
def privy(seed=3, coal=True):
    """The brick closet at the end of the yard, a coal hole beside it under the same slates."""
    k = Kit("SM_Yard_Privy", seed, ao=0.6)
    W, D, E, R = 2.1, 1.25, 1.95, 2.35
    wall(k, (-W / 2, -D / 2, 0), X, W, E, [(0.18, 0.90, 0.02, 1.80, "door"), (1.15, 1.85, 0.02, 1.15, "dark")], paint=True)
    wall(k, (W / 2, D / 2, 0), -X, W, R, [], paint=True)
    wall(k, (W / 2, -D / 2, 0), Y, D, 1.9, [], paint=True, top=lambda x: E + (R - E) * x / D)
    wall(k, (-W / 2, D / 2, 0), -Y, D, 1.9, [], paint=True, top=lambda x: R + (E - R) * x / D)
    sl = math.hypot(D, R - E)
    slated(k, (-W / 2 - 0.05, -D / 2 - 0.10 * D / sl, E - 0.10 * (R - E) / sl), X, (0, D, R - E), W + 0.10, sl + 0.12, "slate", lost=0.05)
    k.ink("dark")
    k.blob((0.45, -0.35, 0.08), (0.6, 0.5, 0.3), 9, 5, 0.3, 4, 0.5)
    k.ink("greypvc")
    k.tube([(-W / 2 - 0.05, 0.1, 0.0), (-W / 2 - 0.05, 0.1, 2.9)], 0.045, 8)
    return k


def coal_bunker(seed=4):
    k = Kit("SM_Yard_Bunker", seed, ao=0.5)
    k.ink("concrete", 0.85)
    k.box(-0.65, -0.58, -0.45, 0.45, 0.0, 1.05, bev=0.008)
    k.box(0.58, 0.65, -0.45, 0.45, 0.0, 1.05, bev=0.008)
    k.box(-0.58, 0.58, 0.38, 0.45, 0.0, 1.05)
    k.box(-0.58, 0.58, -0.45, -0.39, 0.32, 0.86)
    k.ink("dark")
    k.box(-0.58, 0.58, -0.38, 0.38, 0.0, 0.25)
    k.ink("concrete", 0.95)
    with k.at(0, 0, 1.05, rx=-9):
        k.box(-0.70, -0.01, -0.50, 0.50, 0.03, 0.075, bev=0.01)
        with k.at(0.02, 0.05, 0.0, rz=4):
            k.box(0.0, 0.69, -0.50, 0.50, 0.035, 0.08, bev=0.01)
    k.ink("terracotta", 0.7)
    with k.at(0.35, 0.1, 1.14):
        k.lathe([(0.08, 0.0), (0.11, 0.16), (0.12, 0.165), (0.12, 0.2), (0.10, 0.2), (0.075, 0.02)], 14, caps=(True, False))
        k.ink("earth")
        k.lathe([(0.10, 0.17), (0.0, 0.18)], 12, smooth=False, caps=(False, False))
    return k


def shed(name, W, D, E, R, kind, seed):
    """Garden sheds: "apex" with a ridge along Y, "pent" with one slope, "metal" ribbed steel."""
    k = Kit(name, seed, ao=0.6)
    r = k.rng
    s = 0.52
    metal = kind == "metal"
    def head(x):
        return E + (R - E) * (1 - abs(x) / (W / 2)) if kind != "pent" else E
    k.ink("concrete", 0.7)
    k.box(-W / 2 - 0.08, W / 2 + 0.08, -D / 2 - 0.08, D / 2 + 0.08, -0.02, 0.05)
    for (ox, oy, rz, L, gable) in ((-W / 2, -D / 2, 0, W, True), (W / 2, -D / 2, 90, D, False), (W / 2, D / 2, 180, W, True), (-W / 2, D / 2, 270, D, False)):
        with k.at(ox, oy, 0.05, rz=rz):
            if metal:
                n = int(L / 0.09)
                for i in range(n):
                    a, b = L * i / n, L * (i + 1) / n
                    t = min(head(a - L / 2), head(b - L / 2)) if gable else E
                    k.ink("paint", r.uniform(0.92, 1.05), seed=s)
                    k.plate([(a, 0.0, 0), (b - 0.02, 0.0, 0), (b - 0.02, 0.0, t), (a, 0.0, t)], 0.004)
                    k.plate([(b - 0.02, 0.0, 0), (b, 0.012, 0), (b, 0.012, t), (b - 0.02, 0.0, t)], 0.004)
            else:                                          # shiplap, board over board
                n = int((R if gable else E) / 0.12) + 1
                for i in range(n):
                    z = i * 0.12
                    if gable and kind == "apex" and z > E:
                        q = (z - E) / (R - E) * W / 2
                        a, b = q, L - q
                    else:
                        a, b = 0.0, L
                    if b - a < 0.05 or (z > E and not (gable and kind == "apex")) and not (kind == "pent" and z < R and rz != 0):
                        continue
                    k.ink("timber", r.uniform(0.72, 1.12), seed=s)
                    k.plate([(a, -0.016, z), (b, -0.016, z), (b, -0.002, z + 0.125), (a, -0.002, z + 0.125)], 0.014)
                k.ink("timber", 0.8, seed=s)
                for (a, b) in ((-0.004, 0.05), (L - 0.05, L + 0.004)):
                    k.box(a, b, -0.025, 0.0, 0.0, E)
    dw = 0.72
    with k.at(-dw / 2 + (0.0 if metal else -0.25), -D / 2 - 0.03, 0.08):
        k.ink("timber" if not metal else "paint", 0.85, seed=s if not metal else 0.9)
        k.box(-0.04, dw + 0.04, 0.0, 0.02, 0.0, 1.78)
        planks(k, 0.0, dw, 0.0, 0.02, 1.74, 0.12, 0.012, "timber" if not metal else "paint", 0.95, seed=s if not metal else 0.9)
        k.ink("rust")
        for z in (0.25, 1.45):
            k.box(0.0, 0.32, -0.022, -0.014, z, z + 0.03)
        k.box(dw - 0.10, dw - 0.03, -0.03, -0.012, 0.9, 0.98)
    if not metal:
        glass(k)
        wx = dw / 2 + 0.02
        k.box(wx, wx + 0.42, -D / 2 - 0.022, -D / 2 - 0.018, 1.05, 1.5)
        k.ink("timber", 0.8, seed=s)
        for (a, b, c, d) in ((wx - 0.03, wx + 0.45, 1.0, 1.05), (wx - 0.03, wx + 0.45, 1.5, 1.55), (wx - 0.03, wx, 1.05, 1.5), (wx + 0.42, wx + 0.45, 1.05, 1.5), (wx + 0.2, wx + 0.22, 1.05, 1.5)):
            k.box(a, b, -D / 2 - 0.035, -D / 2 - 0.015, c, d)
    z0 = 0.05
    if kind == "pent":
        a = math.atan2(R - E, D)
        with k.at(0, -D / 2, E + z0, rx=math.degrees(a)):
            k.ink("felt", 1.1)
            k.box(-W / 2 - 0.08, W / 2 + 0.08, -0.12, D / math.cos(a) + 0.08, 0.0, 0.03)
            k.ink("oldwood")
            k.box(-W / 2 - 0.09, W / 2 + 0.09, -0.135, -0.12, -0.05, 0.035)
    else:
        sl = math.hypot(W / 2, R - E)
        a = math.degrees(math.atan2(R - E, W / 2))
        for sgn in (-1, 1):
            with k.at(0, 0, R + z0, ry=a * sgn):
                x1 = sgn * (sl + 0.10)
                if metal:
                    k.ink("paint", 0.95, seed=s)
                    k.box(0, x1, -D / 2 - 0.05, D / 2 + 0.05, 0.0, 0.012)
                    for q in range(int(D / 0.22) + 1):
                        y = -D / 2 + q * 0.22
                        k.box(0, x1, y - 0.012, y + 0.012, 0.012, 0.03)
                else:
                    k.ink("feltgreen" if seed % 2 else "felt", 1.1)
                    k.box(0, x1, -D / 2 - 0.10, D / 2 + 0.10, 0.0, 0.022)
                    k.ink("felt", 0.7)
                    k.box(0, x1, -0.02, 0.06, 0.022, 0.026)
                    k.ink("oldwood", 1.0)
                    for y in (-D / 2 - 0.115, D / 2 + 0.10):
                        k.box(0, x1, y, y + 0.015, -0.07, 0.025)
    return k


def greenhouse(seed=8):
    """An old aluminium greenhouse, 1.9 x 2.5: green glass, some panes gone, one mended with polythene, staging and pots."""
    k = Kit("SM_Yard_Greenhouse", seed, ao=0.4)
    W, D, E, R = 1.9, 2.5, 1.45, 2.15
    r = k.rng
    k.ink("concrete", 0.8)
    for (a, b, c, d) in ((-W / 2, W / 2, -D / 2, -D / 2 + 0.1), (-W / 2, W / 2, D / 2 - 0.1, D / 2), (-W / 2, -W / 2 + 0.1, -D / 2, D / 2), (W / 2 - 0.1, W / 2, -D / 2, D / 2)):
        k.box(a, b, c, d, -0.03, 0.09)
    k.ink("alu", 0.75)
    ys = [-D / 2 + D * i / 4 for i in range(5)]
    for s in (-1, 1):
        x = s * W / 2
        for y in ys:
            k.tube([(x, y, 0.09), (x, y, E), (0, y, R)], 0.013, 4)
        for z in (0.09, 0.78, E):
            k.tube([(x, -D / 2, z), (x, D / 2, z)], 0.013, 4)
    k.tube([(0, -D / 2 - 0.02, R), (0, D / 2 + 0.02, R)], 0.02, 5)
    for y in (-D / 2, D / 2):
        for x in (-0.33, 0.33):
            k.tube([(x, y, 0.09), (x, y, E + (R - E) * (1 - 0.33 / (W / 2)))], 0.013, 4)
        k.tube([(-W / 2, y, E), (W / 2, y, E)], 0.013, 4)

    def pane(P):
        q = r.random()
        if q < 0.13:
            return
        k.ink("glass", 1.0)
        c = r.uniform(0.7, 1.5)
        k.cur = (k.cur[0], (0.05 * c, 0.065 * c, 0.048 * c) if q < 0.9 else (0.30, 0.31, 0.29), 0.22 if q < 0.9 else 0.6, 0.0, 0, 0.0)
        k.plate(P, 0.004)
    for s in (-1, 1):
        x = s * (W / 2 + 0.004)
        for i in range(4):
            y0, y1 = ys[i] + 0.012, ys[i + 1] - 0.012
            for z0, z1 in ((0.1, 0.77), (0.79, E - 0.01)):
                P = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
                pane(P if s > 0 else P[::-1])
            P = [(x, y0, E + 0.006), (x, y1, E + 0.006), (0.0, y1, R + 0.004), (0.0, y0, R + 0.004)]
            pane(P if s > 0 else P[::-1])
    for y, s in ((-D / 2 - 0.004, -1), (D / 2 + 0.004, 1)):
        for (a, b) in ((-W / 2, -0.34), (0.34, W / 2), (-0.32, 0.32)):
            if s < 0 and a == -0.32:
                continue
            for z0, z1 in ((0.1, 0.77), (0.79, E - 0.01)):
                P = [(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)]
                pane(P if s < 0 else P[::-1])
    k.ink("oldwood")
    k.box(-W / 2 + 0.12, -0.35, -D / 2 + 0.2, D / 2 - 0.15, 0.72, 0.75)
    for y in (-0.9, 0.9):
        k.box(-W / 2 + 0.15, -W / 2 + 0.19, y, y + 0.04, 0.0, 0.72)
        k.box(-0.42, -0.38, y, y + 0.04, 0.0, 0.72)
    for i in range(7):
        k.ink("terracotta", r.uniform(0.6, 1.1))
        with k.at(-0.6 + r.uniform(-0.12, 0.12), -0.9 + i * 0.3, 0.75):
            k.lathe([(0.05, 0.0), (0.075, 0.12), (0.082, 0.125), (0.082, 0.15), (0.065, 0.15), (0.05, 0.02)], 10, caps=(True, False))
            k.ink("earth")
            k.lathe([(0.066, 0.13), (0.0, 0.135)], 8, smooth=False, caps=(False, False))
    return k


def garages(n=3, seed=9):
    """A row of lock-up garages, 2.7 m a door, doors to -Y: block, up-and-over doors, one flat asbestos-cement roof."""
    k = Kit("SM_Yard_Garages", seed, ao=0.7)
    W, D, E = n * 2.7 + 0.2, 5.4, 2.35
    k.ink("render", 0.8)
    k.box(-W / 2, W / 2, D - 0.2, D, -0.05, E)
    for i in range(n + 1):
        x = -W / 2 + 0.1 + i * 2.7
        k.ink("render", k.rng.uniform(0.7, 0.95))
        k.box(x - 0.1, x + 0.1, 0.0, D - 0.2, -0.05, E + 0.12)
    k.ink("concrete", 0.8)
    k.box(-W / 2 - 0.012, W / 2 + 0.012, -0.02, 0.22, 2.12, 2.5)
    k.ink("dark")
    k.box(-W / 2 + 0.2, W / 2 - 0.2, 0.3, 0.32, 0.0, 2.12)
    for i in range(n):
        x0 = -W / 2 + 0.24 + i * 2.7
        w = 2.7 - 0.28
        if i == 1:                                         # one stands half open
            with k.at(x0, 0.05, 1.35, rx=52):
                door_up(k, w, k.rng.random())
        else:
            with k.at(x0, 0.12, 0.02):
                door_up(k, w, k.rng.random())
    corrugated(k, (-W / 2 - 0.1, -0.16, E + 0.30), X, (0, 1.0, -0.035), W + 0.2, D + 0.3, 0.025, 0.146, "concrete", 0.75, 0.006)
    k.ink("moss")
    for q in range(9):
        k.blob((k.rng.uniform(-W / 2 + 0.3, W / 2 - 0.3), k.rng.uniform(0.3, D - 0.2), E + 0.25), (k.rng.uniform(0.2, 0.7), k.rng.uniform(0.2, 0.5), 0.09), 9, 4, 0.3, q)
    k.ink("concrete", 0.75)
    k.box(-W / 2, W / 2, -0.9, 0.0, -0.05, 0.03)
    return k


def door_up(k, w, s):
    k.ink("paint", 0.9, seed=s)
    k.box(0, w, -0.02, 0.0, 0.0, 2.05)
    for q in range(int(w / 0.10)):
        k.box(q * 0.10 + 0.03, q * 0.10 + 0.075, -0.032, -0.02, 0.06, 1.98)
    k.ink("steel", 1.5)
    k.box(w / 2 - 0.05, w / 2 + 0.05, -0.07, -0.032, 0.85, 0.88)


def cloth(k, x, z, w, h, seed_, y=0.0, sway=0.05, sleeves=False, legs=False):
    """One thing on a washing line that runs along X: hangs from z, w wide, h long."""
    r = k.rng
    k.ink("cloth", seed=seed_)
    a, b, c = r.uniform(0, 6), r.uniform(4, 8), r.uniform(0.6, 1.4)

    def f(u, v):
        ww = w * (1.0 - 0.10 * math.sin(math.pi * v))
        return (x + (u - 0.5) * ww, y + sway * v * math.sin(a + u * b) * c + 0.10 * v * v * math.sin(a * 1.7), z - h * v - 0.03 * math.sin(math.pi * u) * (1 - v))
    if legs:
        for s in (-1, 1):
            k.grid(lambda u, v: (x + s * w * 0.25 + (u - 0.5) * w * (0.48 - 0.12 * v), y + sway * v * math.sin(a + s + v * 3), z - h * v), 4, 8, 0.012)
        k.grid(lambda u, v: (x + (u - 0.5) * w, y, z - h * 0.28 * v), 6, 3, 0.02)
        return
    k.grid(f, 9, 8, 0.008)
    if sleeves:
        for s in (-1, 1):
            k.grid(lambda u, v: (x + s * (w / 2 + 0.02 + 0.13 * v + (u - 0.5) * 0.02), y + (u - 0.5) * 0.16 + sway * v, z - 0.04 - h * 0.75 * v), 3, 6, 0.012)
    k.ink("plastic", seed=seed_ * 0.7)
    for s in (-0.4, 0.4):
        k.box(x + s * w - 0.006, x + s * w + 0.006, y - 0.015, y + 0.015, z - 0.05, z + 0.03)


def washing(name, L, things, seed):
    """A washing line along X between two posts, with what was left out on it."""
    k = Kit(name, seed, ao=0.3)
    for x in (-L / 2, L / 2):
        k.ink("galv", 0.8)
        k.tube([(x, 0, -0.03), (x, 0, 1.95)], 0.021, 7)
        k.tube([(x, -0.22, 1.93), (x, 0.22, 1.93)], 0.012, 5)
        k.ink("concrete", 0.7)
        k.cyl((x, 0, -0.03), (x, 0, 0.03), 0.13, n=9)

    def sagz(x):
        return 1.90 - 0.14 * (1 - (2 * x / L) ** 2)
    k.ink("white", 0.8)
    for y in (-0.16, 0.16):
        k.tube([(-L / 2 + L * i / 14, y, sagz(-L / 2 + L * i / 14)) for i in range(15)], 0.003, 4)
    x = -L / 2 + 0.35
    size = {"shirt": (0.50, 0.68), "towel": (0.55, 1.0), "sheet": (1.35, 1.15), "jeans": (0.42, 0.98), "small": (0.24, 0.24), "gap": (0.5, 0)}
    for i, t in enumerate(things):
        w, h = size[t]
        w *= k.rng.uniform(0.9, 1.1)
        if t != "gap":
            cloth(k, x + w / 2, sagz(x + w / 2), w, h, (i * 0.377 + 0.13) % 1.0, 0.16 if i % 3 else -0.16, 0.05, t == "shirt", t == "jeans")
        x += w + k.rng.uniform(0.05, 0.16)
    return k


def washing_high(seed=35):
    """A line on two pulleys, from a bracket on the wing's end wall (at y 0) to a tall pole by the lane 4.2 m away."""
    k = Kit("SM_Yard_WashingHigh", seed, ao=0.3)
    L, z0, z1 = 4.2, 3.35, 3.5
    k.ink("rust")
    k.box(-0.035, 0.035, 0.0, 0.012, z0 - 0.13, z0 + 0.13)
    k.box(-0.008, 0.008, 0.0, 0.17, z0 - 0.012, z0 + 0.012)
    k.cyl((-0.012, 0.17, z0), (0.012, 0.17, z0), 0.055, n=12)
    k.ink("oldwood", 0.9)                                  # the pole, with iron steps, let into the ground
    with k.at(0, L, 0):
        k.lathe([(0.062, -0.06), (0.058, 1.6), (0.046, 4.05)], 9)
    k.ink("rust", 0.9)
    for i in range(6):
        k.tube([(-0.15 if i % 2 else 0.04, L, 1.15 + 0.32 * i), (-0.04 if i % 2 else 0.15, L, 1.15 + 0.32 * i)], 0.008, 5)
    k.box(-0.008, 0.008, L - 0.16, L, z1 - 0.012, z1 + 0.012)
    k.cyl((-0.012, L - 0.17, z1), (0.012, L - 0.17, z1), 0.055, n=12)
    a, b = 0.17, L - 0.17

    def sag(y):
        t = (y - a) / (b - a)
        return z0 - 0.055 + (z1 - z0) * t - 0.17 * 4 * t * (1 - t)
    k.ink("white", 0.75)
    k.tube([(0, a + (b - a) * i / 10, z0 + 0.055 + (z1 - z0) * i / 10 - 0.05 * 4 * (i / 10) * (1 - i / 10)) for i in range(11)], 0.003, 4)
    k.tube([(0, a + (b - a) * i / 14, sag(a + (b - a) * i / 14)) for i in range(15)], 0.003, 4)
    k.tube([(0.02, 0.15, z0 - 0.05), (0.03, 0.02, 2.2), (0.03, 0.02, 1.35)], 0.003, 4)       # the tail, wound on a cleat
    k.ink("steel")
    k.box(0.01, 0.05, 0.0, 0.03, 1.27, 1.42)
    y = 0.45
    size = {"shirt": (0.50, 0.68), "towel": (0.55, 0.95), "jeans": (0.42, 0.98), "small": (0.24, 0.24), "gap": (0.40, 0)}
    with k.at(0, 0, 0, rz=90):
        for i, t in enumerate(("shirt", "small", "small", "towel", "gap", "jeans", "shirt")):
            w, h = size[t]
            if t != "gap":
                cloth(k, y + w / 2, sag(y + w / 2), w, h, (i * 0.411 + 0.07) % 1.0, 0.0, 0.05, t == "shirt", t == "jeans")
            y += w + 0.09
    return k


def rotary(seed=11):
    """A rotary drier, half open, a towel, a tea towel and a shirt on it."""
    k = Kit("SM_Yard_Rotary", seed, ao=0.3)
    k.ink("alu", 0.85)
    k.tube([(0, 0, 0), (0, 0, 1.75)], 0.02, 8)
    T, O = [], Vector((0, 0, 1.18))
    for i in range(4):
        t = math.pi / 2 * i + 0.3
        e = Vector((1.35 * math.cos(t), 1.35 * math.sin(t), 1.86))
        T.append(e)
        k.tube([O, e], 0.011, 5)
        k.tube([(0, 0, 1.72), O.lerp(e, 0.55)], 0.008, 4)
    k.ink("plastic", 0.9, seed=0.7)
    for q in (0.38, 0.55, 0.72, 0.88, 1.0):
        for i in range(4):
            k.cable(O.lerp(T[i], q), O.lerp(T[(i + 1) % 4], q), 0.03, 0.0025, 6, 4)
    for (i, q, u, w, h, s) in ((0, 1.0, 0.35, 0.5, 0.62, True), (1, 0.88, 0.5, 0.42, 0.55, False), (3, 1.0, 0.6, 0.45, 0.7, False)):
        a, b = O.lerp(T[i], q), O.lerp(T[(i + 1) % 4], q)
        p = a.lerp(b, u)
        with k.at(p.x, p.y, 0, rz=math.degrees(math.atan2(b.y - a.y, b.x - a.x))):
            cloth(k, 0, p.z, w, h, 0.2 + 0.23 * i, 0.0, 0.05, s)
    return k


def trampoline(seed=12):
    """An eight-foot trampoline with a net that has come down on one side."""
    k = Kit("SM_Yard_Trampoline", seed, ao=0.5)
    R, n = 1.22, 24
    k.ink("black", 1.2)
    k.lathe([(R - 0.12, 0.60), (0.8, 0.565), (0.0, 0.56)], n, caps=(False, False))
    k.lathe([(0.0, 0.552), (0.8, 0.557), (R - 0.12, 0.592)], n, caps=(False, False))
    k.ink("plastic", 1.0, seed=0.18)
    k.lathe([(R - 0.18, 0.585), (R + 0.03, 0.585), (R + 0.03, 0.62), (R - 0.18, 0.62), (R - 0.18, 0.585)], n, caps=(False, False))
    k.ink("galv")
    k.tube([(R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), 0.575) for i in range(n + 1)], 0.019, 6, caps=False)
    for i in range(3):
        a, b = 2 * math.pi * i / 3 + 0.2, 2 * math.pi * i / 3 + 1.25
        p, q = Vector((R * math.cos(a), R * math.sin(a), 0)), Vector((R * math.cos(b), R * math.sin(b), 0))
        k.tube([p + Z * 0.58, p + Z * 0.02, q + Z * 0.02, q + Z * 0.58], 0.019, 6)
    posts = []
    for i in range(6):
        t = 2 * math.pi * i / 6 + 0.2
        away = 0.0 if i not in (2, 3) else 0.55
        foot = Vector(((R + 0.03) * math.cos(t), (R + 0.03) * math.sin(t), 0.62))
        top = Vector(((R + 0.05 + away) * math.cos(t), (R + 0.05 + away) * math.sin(t), 2.25 - away * 0.7))
        posts.append((foot, top))
        k.ink("foam", 2)
        k.tube([(foot.x, foot.y, 0.1), foot, top], 0.026, 6)
    k.ink("black", 2)
    for i in range(6):
        (a0, a1), (b0, b1) = posts[i], posts[(i + 1) % 6]
        for q in range(1, 9):
            u = q / 9
            k.tube([a0.lerp(b0, u), a1.lerp(b1, u) - Z * 0.10 * math.sin(math.pi * u)], 0.0025, 3, caps=False)
        for v in (0.25, 0.5, 0.75, 0.99):
            k.cable(a0.lerp(a1, v), b0.lerp(b1, v), 0.10 * v, 0.0025, 6, 3)
    return k


def bag(k, x, y, s, seed_, z=0.0):
    k.ink("black", 1.3 if seed_ % 3 else 3.0, rough=0.4)
    k.blob((x, y, z + 0.24 * s), (0.55 * s, 0.50 * s, 0.52 * s), 12, 8, 0.10, seed_, 0.35)
    k.blob((x + 0.02, y, z + 0.52 * s), (0.13 * s, 0.12 * s, 0.14 * s), 7, 5, 0.25, seed_ + 9)


def junk_sofa(seed=13):
    """A sofa left in the rain, a mattress against it, black sacks, a broken lamp."""
    k = Kit("SM_Yard_JunkSofa", seed, ao=0.5)
    k.ink("cloth", 0.7, seed=0.83)
    k.box(-0.95, 0.95, -0.40, 0.42, 0.10, 0.42, bev=0.05)
    k.box(-0.95, 0.95, 0.20, 0.46, 0.35, 0.86, bev=0.07)
    for s in (-1, 1):
        k.box(s * 0.98 - 0.12, s * 0.98 + 0.12, -0.42, 0.45, 0.06, 0.62, bev=0.06)
    k.box(-0.82, -0.02, -0.40, 0.22, 0.40, 0.56, bev=0.05)
    with k.at(0.42, -0.12, 0.40, rz=9, ry=-6):
        k.box(-0.40, 0.40, -0.30, 0.32, 0.0, 0.15, bev=0.05)
    k.ink("oldwood")
    for (x, y) in ((-0.95, -0.35), (0.95, -0.35), (-0.95, 0.38), (0.95, 0.38)):
        k.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.0, 0.10)
    k.ink("cloth", 0.9, seed=0.03)
    with k.at(0.1, 0.62, 0.02, rx=-14, rz=2):
        k.grid(lambda u, v: ((u - 0.5) * 1.9, 0.10 - 0.05 * math.sin(math.pi * u) * v, v * 1.30 - 0.03 * math.sin(math.pi * u)), 8, 6, 0.18)
    for i, (x, y) in enumerate(((-1.45, 0.05), (-1.35, -0.45), (1.55, 0.15), (-1.0, -0.75))):
        bag(k, x, y, k.rng.uniform(0.85, 1.1), i + 3)
    k.ink("steel")
    k.tube([(0.9, -0.75, 0.03), (1.6, -0.55, 0.05)], 0.012, 5)
    k.ink("cloth", seed=0.4)
    with k.at(1.66, -0.52, 0.12, ry=80, rz=14):
        k.lathe([(0.15, -0.1), (0.09, 0.1), (0.085, 0.1), (0.145, -0.1)], 12, caps=(False, False))
    return k


def junk_bath(seed=14):
    """What came out of a bathroom: a bath full of leaves, a WC pan, doors and boards leaning on the wall behind (+Y)."""
    k = Kit("SM_Yard_JunkBath", seed, ao=0.5)
    k.ink("ceramic", 0.85)
    with k.at(0, 0, 0.0, rz=6):
        def inside(u, v):
            t = v * 2 - 1
            e = 1 - (abs(u * 2 - 1)) ** 5
            return ((u - 0.5) * 1.62, t * 0.34, 0.54 - 0.40 * (1 - abs(t) ** 3) * max(0.0, e) ** 0.8)
        k.grid(inside, 14, 10, 0.02)
        for (a, b, c, d) in ((-0.83, 0.83, -0.36, -0.33), (-0.83, 0.83, 0.33, 0.36), (-0.84, -0.80, -0.36, 0.36), (0.80, 0.84, -0.36, 0.36)):
            k.box(a, b, c, d, 0.50, 0.55, bev=0.012)
        k.ink("earth", 1.2)
        k.grid(lambda u, v: ((u - 0.5) * 1.35, (v - 0.5) * 0.46, 0.30 + 0.02 * math.sin(9 * u) * math.cos(7 * v)), 8, 5, 0.01)
        k.ink("steel")
        for (x, y) in ((-0.6, -0.2), (0.6, -0.2), (-0.6, 0.2), (0.6, 0.2)):
            k.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.0, 0.16)
    k.ink("ceramic")
    with k.at(1.25, -0.15, 0, rz=-35):
        k.lathe([(0.11, 0.0), (0.09, 0.08), (0.10, 0.22), (0.18, 0.36), (0.19, 0.40), (0.15, 0.40), (0.09, 0.28), (0.0, 0.26)], 16, caps=(True, False))
        k.box(-0.19, 0.19, 0.20, 0.36, 0.38, 0.74, bev=0.03)
    for i, (x, rx) in enumerate(((-0.35, -13), (0.42, -17))):
        k.ink("door", 0.9, seed=0.21 + 0.3 * i)
        with k.at(x, 0.52 + 0.05 * i, 0.0, rx=rx, rz=2 * i):
            k.box(-0.38, 0.38, 0.0, 0.04, 0.0, 1.95, bev=0.004)
            for (c, d) in ((0.12, 0.85), (1.05, 1.8)):
                for (a, b) in ((-0.29, -0.04), (0.04, 0.29)):
                    k.box(a, b, -0.006, 0.0, c, d)
    k.ink("oldwood")
    for i in range(6):
        with k.at(0.9 + i * 0.09, 0.62, 0.0, rx=-12 - i * 1.6, rz=k.rng.uniform(-5, 5)):
            k.box(-0.05, 0.05, 0.0, 0.025, 0.0, k.rng.uniform(1.5, 2.4))
    return k


def junk_car(seed=15):
    """A yard where cars get mended: tyres, a wheel, an engine on a pallet, a bumper, cans, oil on the ground."""
    k = Kit("SM_Yard_JunkCar", seed, ao=0.5)

    def tyre(z, w=0.19):
        k.ink("rubber", k.rng.uniform(0.9, 1.6))
        R, r_ = 0.31, 0.19
        k.lathe([(r_, z + 0.02), (r_ + 0.03, z), (R - 0.03, z), (R, z + 0.03), (R, z + w - 0.03), (R - 0.03, z + w), (r_ + 0.03, z + w), (r_, z + w - 0.02), (r_ + 0.01, z + w / 2), (r_, z + 0.02)], 22, caps=(False, False))
    for i in range(4):
        with k.at(-0.75 + k.rng.uniform(-0.03, 0.03), 0.2 + k.rng.uniform(-0.03, 0.03), 0):
            tyre(i * 0.192)
    with k.at(-0.32, -0.42, 0.31, rx=74, rz=25):
        tyre(-0.095)
        k.ink("alu", 0.7)
        k.lathe([(0.19, 0.03), (0.17, 0.01), (0.06, 0.03), (0.0, 0.03)], 18, caps=(False, False))
        k.lathe([(0.0, -0.05), (0.19, -0.05)], 18, caps=(False, False))
    with k.at(-1.25, -0.35, 0):
        tyre(0.0)
    with k.at(0.55, 0.15, 0, rz=4):
        k.ink("oldwood")
        for i in range(3):
            k.box(-0.6, 0.6, -0.5 + i * 0.45, -0.4 + i * 0.45, 0.02, 0.11)
        for i in range(7):
            k.ink("oldwood", k.rng.uniform(0.7, 1.2))
            k.box(-0.6 + i * 0.18, -0.48 + i * 0.18, -0.5, 0.5, 0.11, 0.13)
        k.ink("rust", 0.7)                                 # the engine: block, head, sump, pulleys, manifold
        k.box(-0.28, 0.28, -0.17, 0.15, 0.25, 0.55, bev=0.02)
        k.ink("alu", 0.45)
        k.box(-0.30, 0.30, -0.13, 0.13, 0.55, 0.70, bev=0.02)
        k.box(-0.24, 0.24, -0.12, 0.10, 0.13, 0.25, bev=0.03)
        k.ink("black", 2)
        k.cyl((0.28, 0.0, 0.33), (0.34, 0.0, 0.33), 0.09, n=14)
        k.cyl((0.28, 0.08, 0.56), (0.34, 0.08, 0.56), 0.055, n=12)
        k.ink("rust", 1.2)
        for i in range(4):
            k.tube([(-0.21 + i * 0.14, -0.14, 0.62), (-0.21 + i * 0.14, -0.26, 0.58), (0.0, -0.30, 0.42)], 0.02, 6)
    k.ink("paint", seed=0.44)
    with k.at(0.2, 0.75, 0.10, rz=-4, rx=-20):
        k.grid(lambda u, v: ((u - 0.5) * 1.55, -0.16 * (1 - (2 * u - 1) ** 4) + 0.05 * math.sin(3 * v), v * 0.34), 14, 5, 0.012)
    for i, (x, y, rz) in enumerate(((1.35, -0.1, 10), (1.38, 0.24, -20))):
        k.ink("plastic", seed=0.12 + 0.4 * i)
        with k.at(x, y, 0, rz=rz):
            k.box(-0.08, 0.08, -0.14, 0.14, 0.0, 0.33, bev=0.02)
            k.box(-0.02, 0.02, -0.10, 0.04, 0.33, 0.38, bev=0.008)
    k.ink("bitumen", 1.2)
    k.mesh([(0.55 + 0.55 * math.cos(a * 0.4488) * (1 + 0.2 * math.sin(a * 2.3)), -0.35 + 0.35 * math.sin(a * 0.4488) * (1 + 0.25 * math.cos(a * 1.7)), 0.003) for a in range(14)], [tuple(range(14))])
    return k


def pallets(seed=16):
    k = Kit("SM_Yard_Pallets", seed, ao=0.5)
    z = 0.0
    for j in range(5):
        with k.at(k.rng.uniform(-0.04, 0.04), k.rng.uniform(-0.04, 0.04), z, rz=k.rng.uniform(-3, 3) + (0 if j < 4 else 12)):
            for i in range(3):
                k.ink("oldwood", k.rng.uniform(0.7, 1.1))
                k.box(-0.6, 0.6, -0.5 + i * 0.45, -0.4 + i * 0.45, 0.022, 0.12)
            for i in range(7):
                k.ink("oldwood" if k.rng.random() < 0.8 else "newwood", k.rng.uniform(0.7, 1.3))
                if k.rng.random() > 0.05:
                    k.box(-0.6 + i * 0.18, -0.48 + i * 0.18, -0.5, 0.5, 0.12, 0.142)
                if i % 3 == 0:
                    k.box(-0.6 + i * 0.18, -0.48 + i * 0.18, -0.5, 0.5, 0.0, 0.022)
        z += 0.143
    k.ink("oldwood")
    with k.at(0.75, 0.1, 0.0, ry=-14):
        for i in range(7):
            k.box(0.0, 0.022, -0.5 + i * 0.15, -0.39 + i * 0.15, 0.0, 1.2)
        for q in (0.05, 0.55, 1.1):
            k.box(0.022, 0.11, -0.5, 0.51, q, q + 0.09)
    return k


def crates(seed=17):
    """Behind a shop: stacked bread and bottle crates, cardboard gone soft in the rain, two drums."""
    k = Kit("SM_Yard_Crates", seed, ao=0.5)
    for (x, y, n, s) in ((-0.7, 0.1, 6, 0.13), (-0.2, 0.12, 4, 0.13), (-0.45, -0.42, 2, 0.57)):
        for i in range(n):
            k.ink("plastic", 0.85, seed=s)
            with k.at(x + k.rng.uniform(-0.015, 0.015), y, i * 0.17, rz=k.rng.uniform(-3, 3)):
                for (a, b, c, d) in ((-0.22, 0.22, -0.16, -0.145), (-0.22, 0.22, 0.145, 0.16), (-0.22, -0.205, -0.145, 0.145), (0.205, 0.22, -0.145, 0.145)):
                    k.box(a, b, c, d, 0.0, 0.05)
                    k.box(a, b, c, d, 0.10, 0.165)
                for sx in (-0.21, 0.21):
                    for sy in (-0.15, 0.15):
                        k.box(sx - 0.012, sx + 0.012, sy - 0.012, sy + 0.012, 0.0, 0.165)
                k.box(-0.21, 0.21, -0.15, 0.15, 0.01, 0.018)
    for i in range(7):
        k.ink("newwood", k.rng.uniform(0.6, 0.9), rough=0.95)
        with k.at(0.55 + 0.02 * i, 0.25 - 0.045 * i, 0.0, rx=-12 - i, rz=k.rng.uniform(-7, 7)):
            w, h = k.rng.uniform(0.6, 0.95), k.rng.uniform(0.7, 1.05)
            k.box(-w / 2, w / 2, 0.0, 0.012, 0.0, h)
    for (x, y, s) in ((1.35, 0.05, 0.31), (1.62, -0.35, 0.72)):
        k.ink("paint", 0.9, seed=s)
        with k.at(x, y, 0):
            k.lathe([(0.24, 0.0), (0.245, 0.02), (0.235, 0.05), (0.235, 0.28), (0.245, 0.30), (0.235, 0.32), (0.235, 0.56), (0.245, 0.58), (0.235, 0.60), (0.235, 0.84), (0.245, 0.87), (0.23, 0.875), (0.22, 0.855), (0.0, 0.855)], 20)
    return k


def big_bin(seed=18):
    """A four-wheeled bin of 1100 litres, as shops have them, its lid not quite shut on the sacks."""
    k = Kit("SM_Yard_BigBin", seed, ao=0.5)
    k.ink("plastic", 0.75, seed=0.27)
    W, D = 1.36, 1.05
    v = [(-0.58, -0.42, 0.20), (0.58, -0.42, 0.20), (0.58, 0.42, 0.20), (-0.58, 0.42, 0.20), (-W / 2, -D / 2, 1.18), (W / 2, -D / 2, 1.18), (W / 2, D / 2, 1.18), (-W / 2, D / 2, 1.18)]
    k.mesh(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)])
    k.box(-W / 2 - 0.04, W / 2 + 0.04, -D / 2 - 0.05, D / 2 + 0.04, 1.14, 1.20, bev=0.015)
    for x in (-0.45, -0.15, 0.15, 0.45):
        k.box(x - 0.03, x + 0.03, -D / 2 + 0.02, -D / 2 + 0.08, 0.35, 1.14)
    for s in (-1, 1):
        k.box(s * (W / 2 + 0.06) - 0.03, s * (W / 2 + 0.06) + 0.03, -0.10, 0.10, 0.95, 1.08, bev=0.01)
    k.ink("plastic", 0.68, seed=0.27)
    with k.at(0, D / 2, 1.21, rx=-7):
        k.grid(lambda u, v_: ((u - 0.5) * (W + 0.05), -(1.0 - v_) * (D + 0.06), 0.10 * math.sin(math.pi * min(1.0, (1.0 - v_) * 0.9 + 0.1)) ** 0.7), 6, 9, 0.012)
    bag(k, 0.3, -0.18, 0.7, 5, 1.0)
    for x in (-0.5, 0.5):
        for y in (-0.36, 0.36):
            k.ink("rubber")
            k.cyl((x - 0.025, y, 0.10), (x + 0.025, y, 0.10), 0.10, n=14)
            k.ink("steel")
            k.box(x - 0.035, x + 0.035, y - 0.04, y + 0.04, 0.12, 0.21)
    return k


def kegs(seed=19):
    k = Kit("SM_Yard_Kegs", seed, ao=0.5)
    for (x, y, z, lie) in ((0, 0, 0, False), (0.44, 0.05, 0, False), (0.2, 0.42, 0, False), (0.22, 0.14, 0.545, False), (-0.55, -0.1, 0.2, True)):
        k.ink("alu", k.rng.uniform(0.65, 0.9))
        with k.at(x, y, z, rx=90 if lie else 0, rz=35 if lie else 0):
            k.lathe([(0.19, 0.0), (0.198, 0.05), (0.18, 0.055), (0.195, 0.10), (0.205, 0.16), (0.195, 0.22), (0.205, 0.33), (0.195, 0.40), (0.185, 0.47), (0.178, 0.485), (0.195, 0.49), (0.198, 0.54), (0.185, 0.54), (0.18, 0.50), (0.0, 0.49)], 20)
    return k


def gas_cage(seed=20):
    k = Kit("SM_Yard_GasCage", seed, ao=0.4)
    k.ink("galv")
    W, D, H = 1.5, 0.75, 1.75
    for x in (-W / 2, 0, W / 2):
        for y in (-D / 2, D / 2):
            k.box(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.0, H)
    for z in (0.05, 0.9, H):
        for y in (-D / 2, D / 2):
            k.box(-W / 2, W / 2, y - 0.015, y + 0.015, z - 0.015, z + 0.015)
        for x in (-W / 2, W / 2):
            k.box(x - 0.015, x + 0.015, -D / 2, D / 2, z - 0.015, z + 0.015)
    for i in range(1, 15):
        x = -W / 2 + W * i / 15
        for y in (-D / 2, D / 2):
            k.tube([(x, y, 0.05), (x, y, H)], 0.004, 4)
    for i in range(1, 9):
        z = H * i / 9
        k.tube([(-W / 2, -D / 2, z), (W / 2, -D / 2, z)], 0.004, 4)
    for i, x in enumerate((-0.52, -0.17, 0.2, 0.54)):
        k.ink("paint", 0.9, seed=(0.31, 0.31, 0.66, 0.31)[i])
        with k.at(x, 0.05 * (-1) ** i, 0.05):
            k.lathe([(0.13, 0.0), (0.155, 0.04), (0.155, 1.02), (0.12, 1.14), (0.05, 1.18), (0.05, 1.27), (0.0, 1.27)], 16)
    return k


def table_set(seed=21):
    """A white plastic garden table and chairs, one on its back, a parasol folded and forgotten."""
    k = Kit("SM_Yard_TableSet", seed, ao=0.5)
    k.ink("white", 0.85)
    k.lathe([(0.0, 0.69), (0.44, 0.69), (0.455, 0.70), (0.455, 0.72), (0.44, 0.725), (0.0, 0.725)], 22, caps=(False, False))
    for i in range(4):
        t = math.pi / 4 + math.pi / 2 * i
        k.tube([(0.30 * math.cos(t), 0.30 * math.sin(t), 0.69), (0.37 * math.cos(t), 0.37 * math.sin(t), 0.0)], 0.024, 6)
    for (x, y, rz, fell) in ((0.0, 0.78, 8, False), (0.80, -0.1, -100, False), (-0.75, -0.55, 150, True)):
        with k.at(x, y, 0.27 if fell else 0.0, rz=rz, rx=95 if fell else 0):
            k.grid(lambda u, v: ((u - 0.5) * 0.43, (v - 0.5) * 0.42, 0.41 + 0.02 * (2 * u - 1) ** 2), 6, 5, 0.008)
            k.grid(lambda u, v: ((u - 0.5) * 0.42, 0.20 + 0.09 * v, 0.42 + 0.42 * v - 0.05 * (2 * u - 1) ** 2 * v), 6, 6, 0.008)
            for (a, b) in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
                k.tube([(a, b, 0.42), (a * 1.2, b * 1.2, 0.0)], 0.018, 5)
            for s in (-1, 1):
                k.tube([(s * 0.21, 0.27, 0.65), (s * 0.25, -0.12, 0.64), (s * 0.21, -0.2, 0.42)], 0.016, 5)
    k.ink("cloth", seed=0.66)
    k.tube([(0, 0, 0.72), (0, 0, 1.15)], 0.018, 6)
    k.lathe([(0.03, 1.10), (0.075, 1.20), (0.085, 1.60), (0.05, 2.15), (0.015, 2.35)], 10)
    return k


def bbq(seed=22):
    k = Kit("SM_Yard_Barbecue", seed, ao=0.4)
    k.ink("black", 1.3)
    k.lathe([(0.0, 0.58), (0.12, 0.59), (0.23, 0.66), (0.28, 0.78), (0.285, 0.80)], 20, caps=(False, False))
    k.lathe([(0.29, 0.80), (0.27, 0.92), (0.19, 1.01), (0.06, 1.045), (0.0, 1.05)], 20, caps=(True, False))
    k.ink("oldwood")
    k.box(-0.08, 0.08, -0.02, 0.02, 1.07, 1.10)
    k.ink("alu", 0.6)
    for i in range(3):
        t = 2.094 * i + 0.4
        k.tube([(0.16 * math.cos(t), 0.16 * math.sin(t), 0.63), (0.30 * math.cos(t), 0.30 * math.sin(t), 0.02)], 0.011, 5)
    k.lathe([(0.0, 0.31), (0.175, 0.32), (0.175, 0.33), (0.0, 0.32)], 14, caps=(False, False))
    k.ink("rubber")
    k.cyl((-0.33, -0.10, 0.08), (-0.28, -0.10, 0.08), 0.08, n=12)
    return k


def toys(seed=23):
    """A plastic slide, a paddling pool with green water in it, a trike on its side, a ball."""
    k = Kit("SM_Yard_Toys", seed, ao=0.4)
    with k.at(-0.75, 0.1, 0, rz=12):
        k.ink("plastic", seed=0.05)
        k.grid(lambda u, v: ((u - 0.5) * 0.36, -0.75 + 1.15 * v, 0.06 + 0.80 * v ** 1.25 + 0.09 * abs(2 * u - 1) ** 4), 6, 10, 0.012)
        k.ink("plastic", seed=0.52)
        for s in (-1, 1):
            k.tube([(s * 0.19, 0.40, 0.86), (s * 0.24, 0.72, 0.0)], 0.028, 6)
            k.tube([(s * 0.19, 0.40, 0.86), (s * 0.19, 0.44, 1.12), (s * 0.2, 0.60, 0.7)], 0.02, 6)
        for q in range(3):
            y = 0.72 - 0.10 * (q + 1)
            k.box(-0.21, 0.21, y - 0.03, y + 0.05, 0.2 + q * 0.22, 0.24 + q * 0.22)
    with k.at(0.75, 0.0, 0):
        k.ink("plastic", seed=0.31)
        k.lathe([(0.56, 0.0), (0.62, 0.05), (0.60, 0.10), (0.63, 0.15), (0.60, 0.20), (0.62, 0.25), (0.58, 0.28), (0.53, 0.25), (0.52, 0.02)], 26, caps=(True, False))
        k.ink("moss", 0.8, rough=0.12)
        k.lathe([(0.535, 0.12), (0.0, 0.121)], 26, smooth=False, caps=(False, False))
    k.ink("plastic", seed=0.8)
    with k.at(0.1, -0.85, 0.16, rx=78, rz=30):
        k.cyl((0, 0.22, 0), (0, 0.22, 0.05), 0.15, n=16)
        k.tube([(0, 0.22, 0.03), (0, -0.05, 0.03), (0, -0.28, 0.03)], 0.02, 6)
        for s in (-1, 1):
            k.cyl((s * 0.16, -0.28, -0.01), (s * 0.20, -0.28, -0.01), 0.08, n=12)
        k.box(-0.08, 0.08, -0.18, -0.02, 0.05, 0.08, bev=0.015)
        k.tube([(-0.17, 0.12, 0.30), (0, 0.20, 0.05), (0.17, 0.12, 0.30)], 0.012, 5)
    k.ink("plastic", seed=0.93)
    k.blob((-0.15, 0.75, 0.10), (0.20, 0.20, 0.20), 12, 8, 0.0, 1)
    return k


def bikes(seed=24):
    """Two bicycles leaning on whatever is behind them (+Y), the back one without a front wheel."""
    k = Kit("SM_Yard_Bikes", seed, ao=0.3)
    for b, (y, tilt, col) in enumerate(((0.0, 11, 0.24), (0.22, 14, 0.71))):
        with k.at(0.10 * b, y, 0, rx=-tilt):
            R = 0.33
            for x in ((-0.52, 0.52) if b == 0 else (-0.52,)):
                with k.at(x, 0, R, rx=90):
                    k.ink("rubber")
                    k.tube([(R * math.cos(2 * math.pi * i / 20), R * math.sin(2 * math.pi * i / 20), 0) for i in range(21)], 0.017, 5, caps=False)
                    k.ink("alu", 0.7)
                    k.tube([(R * 0.93 * math.cos(2 * math.pi * i / 20), R * 0.93 * math.sin(2 * math.pi * i / 20), 0) for i in range(21)], 0.009, 4, caps=False)
                    for i in range(12):
                        t = 2 * math.pi * i / 12
                        k.tube([(0, 0, 0.02 * (-1) ** i), (R * 0.93 * math.cos(t), R * 0.93 * math.sin(t), 0)], 0.0013, 3, caps=False)
            k.ink("paint", seed=col)
            bb, st, hd, ra, fa = (-0.08, 0, 0.28), (-0.22, 0, 0.78), (0.33, 0, 0.80), (-0.52, 0, R), (0.52, 0, R)
            for p, q in ((bb, st), (bb, hd), (st, hd), (ra, bb), (ra, st), (hd, fa)):
                k.tube([p, q], 0.014, 6)
            k.ink("black", 1.5)
            k.tube([st, (-0.25, 0, 0.92)], 0.012, 5)
            k.box(-0.38, -0.12, -0.06, 0.06, 0.92, 0.97, bev=0.02)
            k.ink("steel", 1.4)
            k.tube([hd, (0.30, 0, 0.98)], 0.012, 5)
            k.tube([(0.24, -0.27, 0.97), (0.32, -0.12, 1.0), (0.32, 0.12, 1.0), (0.24, 0.27, 0.97)], 0.011, 5)
            k.cyl((-0.08, -0.03, 0.28), (-0.08, -0.04, 0.28), 0.09, n=14)
            k.tube([(-0.08, -0.08, 0.28), (-0.02, -0.08, 0.13)], 0.008, 4)
    return k


def pots(seed=25):
    """Pots and tubs along a wall, last summer's plants dead in them, a stack of empties fallen over."""
    k = Kit("SM_Yard_Pots", seed, ao=0.4)
    r = k.rng
    for i, (x, y, s) in enumerate(((-0.85, 0.0, 1.0), (-0.52, 0.08, 0.7), (-0.28, -0.05, 0.85), (0.05, 0.06, 0.6), (0.75, 0.0, 1.15))):
        k.ink("terracotta" if i % 2 == 0 else "plastic", r.uniform(0.7, 1.05), seed=0.6)
        with k.at(x, y, 0):
            k.lathe([(0.10 * s, 0.0), (0.15 * s, 0.24 * s), (0.165 * s, 0.25 * s), (0.165 * s, 0.30 * s), (0.14 * s, 0.30 * s), (0.10 * s, 0.03)], 14, caps=(True, False))
            k.ink("earth")
            k.lathe([(0.142 * s, 0.26 * s), (0.0, 0.265 * s)], 12, smooth=False, caps=(False, False))
            k.ink("oldwood", 0.9)
            for q in range(7):
                t, h = r.uniform(0, 6.28), r.uniform(0.12, 0.42) * s
                k.tube([(0.05 * s * math.cos(t), 0.05 * s * math.sin(t), 0.25 * s), (0.10 * s * math.cos(t), 0.10 * s * math.sin(t), 0.25 * s + h * 0.6), (0.17 * s * math.cos(t + 0.4), 0.17 * s * math.sin(t + 0.4), 0.25 * s + h)], 0.0035, 3)
    k.ink("terracotta", 0.9)
    with k.at(1.15, 0.05, 0.11, ry=84, rz=20):
        for q in range(5):
            with k.at(0, 0, q * 0.055):
                k.lathe([(0.07, 0.0), (0.10, 0.16), (0.11, 0.165), (0.11, 0.2), (0.095, 0.2), (0.065, 0.02)], 12, caps=(True, False))
    return k


def butt(seed=26):
    """A water butt on blocks, fed by a pipe from the wall behind it (+Y)."""
    k = Kit("SM_Yard_WaterButt", seed, ao=0.4)
    k.ink("concrete", 0.8)
    k.box(-0.24, 0.24, -0.24, 0.24, 0.0, 0.22, bev=0.008)
    k.ink("feltgreen", 0.7, rough=0.5)
    with k.at(0, 0, 0.22):
        k.lathe([(0.24, 0.0), (0.28, 0.22), (0.29, 0.45), (0.28, 0.68), (0.25, 0.88), (0.27, 0.89), (0.27, 0.93), (0.0, 0.95)], 20)
    k.ink("black", 2)
    k.tube([(0, -0.27, 0.36), (0, -0.33, 0.36), (0, -0.34, 0.31)], 0.012, 5)
    k.ink("greypvc")
    k.tube([(0.12, 0.10, 1.16), (0.12, 0.14, 1.45), (0.12, 0.30, 1.6), (0.12, 0.32, 2.3)], 0.033, 7)
    return k


def builders(seed=27):
    """Work that stopped: a bulk bag of sand, a mixer, a barrow, a stack of bricks."""
    k = Kit("SM_Yard_Builders", seed, ao=0.5)
    with k.at(-0.75, 0.15, 0):
        c = [(-0.42, -0.42), (-0.42, 0.42), (0.42, 0.42), (0.42, -0.42)]

        def side(u, v):
            t = min(u * 4, 3.9999)
            q, f = int(t), t - int(t)
            a, b = c[q], c[(q + 1) % 4]
            bulge = 1.0 + 0.10 * math.sin(math.pi * v) * math.sin(math.pi * f)
            return ((a[0] + (b[0] - a[0]) * f) * bulge, (a[1] + (b[1] - a[1]) * f) * bulge, v * (0.72 + 0.05 * math.sin(7 * u)))
        k.ink("white", 0.75)
        k.grid(side, 24, 6, 0.006)
        k.ink("newwood", 0.9, rough=0.98)
        k.grid(lambda u, v: ((u - 0.5) * 0.80, (v - 0.5) * 0.80, 0.52 + 0.20 * math.exp(-((u - 0.45) ** 2 + (v - 0.5) ** 2) * 9)), 10, 10, 0.004)
    with k.at(0.35, 0.25, 0, rz=30):                       # the mixer
        k.ink("paint", seed=0.83)
        with k.at(0, 0, 0.78, rx=38):
            k.lathe([(0.10, -0.32), (0.30, -0.18), (0.32, 0.05), (0.21, 0.36), (0.20, 0.36), (0.28, 0.05), (0.0, -0.25)], 18, caps=(True, False))
        k.ink("steel", 0.9)
        for s in (-1, 1):
            k.tube([(s * 0.36, 0, 0.78), (s * 0.36, 0.30, 0.02)], 0.022, 5)
            k.tube([(s * 0.36, 0, 0.78), (s * 0.36, -0.34, 0.02)], 0.022, 5)
        k.tube([(-0.36, 0, 0.78), (0.36, 0, 0.78)], 0.02, 5)
        k.ink("rubber")
        for s in (-1, 1):
            k.cyl((s * 0.38, 0.30, 0.13), (s * 0.43, 0.30, 0.13), 0.13, n=14)
    with k.at(1.35, -0.1, 0.0, rz=-70):                    # the barrow
        k.ink("steel", 0.8)
        k.grid(lambda u, v: ((u - 0.5) * (0.5 + 0.18 * v), (v - 0.5) * 0.85, 0.62 - 0.26 * (1 - (2 * u - 1) ** 4) * (1 - (2 * v - 1) ** 4)), 8, 8, 0.008)
        k.ink("rust")
        for s in (-1, 1):
            k.tube([(s * 0.08, -0.62, 0.20), (s * 0.24, 0.15, 0.42), (s * 0.27, 0.85, 0.55)], 0.016, 5)
            k.tube([(s * 0.24, 0.3, 0.44), (s * 0.24, 0.38, 0.0)], 0.014, 5)
        k.ink("rubber")
        k.cyl((-0.045, -0.62, 0.19), (0.045, -0.62, 0.19), 0.19, n=16)
    for i in range(44):
        k.ink("terracotta", k.rng.uniform(0.6, 1.15))
        with k.at(0.55 + (i % 6) * 0.225, -0.95 + 0.11 * ((i // 6) % 3), 0.068 * (i // 18), rz=k.rng.uniform(-2, 2)):
            k.box(-0.107, 0.107, -0.051, 0.051, 0.0, 0.065, bev=0.004)
    return k


def compost(seed=28):
    k = Kit("SM_Yard_Compost", seed, ao=0.5)
    for (ox, oy, rz) in ((-0.55, -0.55, 0), (0.55, -0.55, 90), (0.55, 0.55, 180), (-0.55, 0.55, 270)):
        with k.at(ox, oy, 0, rz=rz):
            for q in range(6 if rz else 3):
                k.ink("timber", k.rng.uniform(0.6, 1.0), seed=0.9)
                k.box(0.0, 1.10, -0.02, 0.0, 0.03 + q * 0.15, 0.14 + q * 0.15)
            k.box(0.0, 0.06, 0.0, 0.06, 0.0, 0.95)
    k.ink("earth", 1.2)
    k.blob((0, 0.05, 0.32), (1.15, 1.1, 0.95), 14, 8, 0.12, 5, 0.6)
    k.ink("moss", 1.1)
    for q in range(9):
        k.blob((k.rng.uniform(-0.35, 0.35), k.rng.uniform(-0.3, 0.35), 0.74), (0.25, 0.2, 0.09), 8, 4, 0.35, q)
    return k


def hutch(seed=29):
    """A rabbit hutch on legs with a felt roof, its door open, nobody home."""
    k = Kit("SM_Yard_Hutch", seed, ao=0.5)
    W, D = 1.25, 0.55
    k.ink("timber", 0.9, seed=0.35)
    for x in (-W / 2 + 0.03, W / 2 - 0.03):
        for y in (-D / 2 + 0.03, D / 2 - 0.03):
            k.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.0, 1.05)
    k.box(-W / 2, W / 2, D / 2 - 0.015, D / 2, 0.42, 1.0)
    for x in (-W / 2, W / 2 - 0.015):
        k.box(x, x + 0.015, -D / 2, D / 2, 0.42, 1.0)
    k.box(-W / 2, W / 2, -D / 2, D / 2, 0.40, 0.43)
    k.box(-W / 2, -W / 2 + 0.45, -D / 2, -D / 2 + 0.015, 0.43, 0.98)
    k.box(-0.18, -0.12, -D / 2, -D / 2 + 0.03, 0.43, 0.98)
    k.ink("dark")
    k.box(-W / 2 + 0.02, W / 2 - 0.02, D / 2 - 0.03, D / 2 - 0.016, 0.43, 0.98)
    k.ink("newwood", 0.9)
    k.box(-W / 2 + 0.02, W / 2 - 0.02, -D / 2 + 0.02, D / 2 - 0.03, 0.43, 0.46)
    with k.at(W / 2, -D / 2, 0.45, rz=-108):
        k.ink("timber", 0.85, seed=0.35)
        for (a, b, c, d) in ((-0.72, 0, 0, 0.05), (-0.72, 0, 0.47, 0.52), (-0.72, -0.67, 0, 0.52), (-0.05, 0, 0, 0.52)):
            k.box(a, b, -0.02, 0.0, c, d)
        k.ink("galv")
        for q in range(9):
            k.tube([(-0.66 + q * 0.075, -0.01, 0.04), (-0.66 + q * 0.075, -0.01, 0.48)], 0.0015, 3)
        for q in range(6):
            k.tube([(-0.68, -0.01, 0.07 + q * 0.075), (-0.04, -0.01, 0.07 + q * 0.075)], 0.0015, 3)
    k.ink("feltgreen")
    with k.at(0, 0, 1.03, rx=-7):
        k.box(-W / 2 - 0.08, W / 2 + 0.08, -D / 2 - 0.12, D / 2 + 0.08, 0.0, 0.025)
    return k


def loft(seed=34):
    """A pigeon loft: a striped shed on brick piers, barred openings over a landing board, a felt roof falling to the back.
    Its front to -Y; the second colour of the stripes is each copy's own."""
    k = Kit("SM_Yard_Loft", seed, ao=0.5)
    r = k.rng
    W, D, F, HF, HB = 2.5, 1.55, 0.36, 2.28, 1.98          # floor, height at the front and at the back
    for x in (-W / 2 + 0.16, 0.0, W / 2 - 0.16):
        for y in (-D / 2 + 0.14, D / 2 - 0.14):
            k.brick()
            k.box(x - 0.11, x + 0.11, y - 0.11, y + 0.11, 0.0, F - 0.06, skip="-z")
    k.ink("oldwood", 0.8)
    k.box(-W / 2 - 0.02, W / 2 + 0.02, -D / 2 - 0.02, D / 2 + 0.02, F - 0.06, F)
    k.ink("dark")
    k.box(-W / 2 + 0.04, W / 2 - 0.04, -D / 2 + 0.05, D / 2 - 0.04, F, HB - 0.05)

    def boards(L, z0, top, plain=False):
        n = round(L / 0.125)
        for i in range(n):
            if plain:
                k.ink("timber", r.uniform(0.7, 1.0), seed=0.3)
            elif i % 2:
                k.ink("paint", r.uniform(0.9, 1.1), seed=0.62)
            else:
                k.ink("white", r.uniform(0.82, 0.98))
            a, b = L * i / n, L * (i + 1) / n
            k.box(a + 0.002, b - 0.002, -0.018, 0.0, z0, min(top(a / L), top(b / L)))
    with k.at(-W / 2, -D / 2, 0):                          # the front: boards below and above, and the wired openings between
        boards(W, F - 0.03, lambda t: 1.18)
        boards(W, 1.78, lambda t: HF)
        k.ink("white", 0.9)
        for (a, b) in ((0.0, 0.07), (0.80, 0.87), (1.63, 1.70), (W - 0.07, W)):
            k.box(a, b, -0.026, 0.0, 1.18, 1.78)
        k.box(0.0, W, -0.030, 0.0, 1.16, 1.20)
        k.box(0.0, W, -0.030, 0.0, 1.76, 1.80)
        k.ink("galv", 0.9)
        for (a, b) in ((0.07, 0.80), (0.87, 1.63), (1.70, W - 0.07)):
            m = round((b - a) / 0.055)
            for i in range(1, m):
                if r.random() > 0.05:
                    x = a + (b - a) * i / m
                    k.tube([(x, -0.012, 1.20), (x, -0.012, 1.76)], 0.004, 4)
        k.ink("paint", 0.9, seed=0.62)                     # the landing board, on two brackets
        k.box(0.10, W - 0.10, -0.40, -0.018, 1.125, 1.15)
        k.ink("oldwood", 0.8)
        for x in (0.35, W - 0.35):
            k.tube([(x, -0.36, 1.12), (x, -0.02, 0.80)], 0.016, 4)

    def fall(t):
        return HF + (HB - HF) * t
    with k.at(W / 2, -D / 2, 0, rz=90):
        boards(D, F - 0.03, fall)
        k.ink("white", 0.85)                               # the keeper's door in the side
        for (a, b, c, d) in ((0.52, 0.58, F + 0.02, 1.90), (1.14, 1.20, F + 0.02, 1.90), (0.58, 1.14, 1.86, 1.92)):
            k.box(a, b, -0.034, -0.016, c, d)
        k.ink("rust")
        for z in (0.62, 1.55):
            k.box(0.56, 0.86, -0.038, -0.016, z, z + 0.03)
        k.box(1.06, 1.12, -0.045, -0.016, 1.12, 1.18)
    with k.at(-W / 2, D / 2, 0, rz=270):
        boards(D, F - 0.03, lambda t: fall(1 - t))
    with k.at(W / 2, D / 2, 0, rz=180):
        boards(W, F - 0.03, lambda t: HB, True)
    a = math.degrees(math.atan2(HB - HF, D))
    with k.at(0, -D / 2, HF, rx=a):
        k.ink("feltgreen" if seed % 2 else "felt", 1.0)
        k.box(-W / 2 - 0.10, W / 2 + 0.10, -0.22, D + 0.16, 0.0, 0.028)
        k.ink("felt", 0.6)
        for x in (-0.42, 0.44):
            k.box(x - 0.03, x + 0.03, -0.22, D + 0.16, 0.028, 0.032)
        k.ink("white", 0.85)
        k.box(-W / 2 - 0.11, W / 2 + 0.11, -0.238, -0.22, -0.08, 0.036)
        for s_ in (-1, 1):
            k.box(s_ * (W / 2 + 0.10), s_ * (W / 2 + 0.118), -0.22, D + 0.16, -0.07, 0.036)
    k.ink("oldwood", 0.9)                                  # a step up to the door
    k.box(W / 2 + 0.05, W / 2 + 0.36, 0.06, 0.60, 0.0, 0.17)
    return k


def ladder(seed=30):
    k = Kit("SM_Yard_Ladder", seed, ao=0.2)
    k.ink("alu", 0.75)
    for y in (-0.17, 0.17):
        k.box(-1.6, 1.6, y - 0.013, y + 0.013, 0.02, 0.085)
    for i in range(12):
        x = -1.45 + i * 0.263
        k.tube([(x, -0.17, 0.052), (x, 0.17, 0.052)], 0.014, 6)
    k.ink("oldwood")
    k.box(-0.9, 1.4, 0.24, 0.36, 0.0, 0.05)
    k.box(-1.2, 0.9, 0.28, 0.38, 0.05, 0.09)
    return k


def caravan(seed=31):
    """A touring caravan nobody has towed for years: green at the seams, one tyre flat, a gas bottle on the hitch."""
    k = Kit("SM_Yard_Caravan", seed, ao=0.7)
    W = 2.05
    side = [(-2.2, 0.55), (-2.12, 0.42), (2.05, 0.42), (2.2, 0.62), (2.26, 1.45), (2.08, 2.15), (1.8, 2.40), (0.6, 2.50), (-1.2, 2.50), (-1.85, 2.34), (-2.18, 1.85)]
    k.ink("white", 0.88)
    k.extrude(side, (0, -W / 2, 0), (0, W / 2, 0))
    k.ink("paint", 0.8, seed=0.29)
    for s in (-1, 1):
        k.box(-2.17, 2.22, s * (W / 2 + 0.004) - 0.003, s * (W / 2 + 0.004) + 0.003, 1.02, 1.14)
        k.box(-2.12, 2.18, s * (W / 2 + 0.004) - 0.003, s * (W / 2 + 0.004) + 0.003, 0.96, 0.99)
    k.ink("alu", 0.7)
    for s in (-1, 1):
        P = [(a, s * (W / 2), b) for a, b in side]
        k.tube(P + [P[0]], 0.014, 4, caps=False)
    for (a, b, c, d) in ((-1.75, -0.75, 1.25, 1.9), (0.15, 1.15, 1.25, 1.9)):
        for s in (-1, 1):
            if s == -1 and a > 0:
                continue
            y = s * (W / 2 + 0.006)
            glass(k)
            k.box(a, b, min(y, y + s * 0.012), max(y, y + s * 0.012), c, d)
            k.ink("black", 2)
            for (p, q, u, v) in ((a - 0.04, b + 0.04, c - 0.04, c), (a - 0.04, b + 0.04, d, d + 0.04), (a - 0.04, a, c, d), (b, b + 0.04, c, d)):
                k.box(p, q, min(y, y + s * 0.02), max(y, y + s * 0.02), u, v)
    k.ink("white", 0.75)
    k.box(0.35, 0.95, -W / 2 - 0.016, -W / 2, 0.55, 2.2, bev=0.004)
    k.ink("black", 2)
    k.box(0.40, 0.47, -W / 2 - 0.045, -W / 2 - 0.015, 1.25, 1.33)
    glass(k)                                               # the end windows
    with k.at(2.235, 0, 1.42, ry=-14):
        k.box(-0.004, 0.02, -0.75, 0.75, 0.06, 0.60)
    glass(k)
    with k.at(-2.195, 0, 1.30, ry=-1):
        k.box(-0.02, 0.004, -0.75, 0.75, 0.0, 0.5)
    k.ink("white", 0.7)
    k.box(-0.5, 0.0, -0.25, 0.25, 2.49, 2.58, bev=0.02)
    for s in (-1, 1):
        k.ink("dark")
        k.box(-0.32, 0.42, s * (W / 2 - 0.10) - 0.104, s * (W / 2 - 0.10) + 0.104, 0.40, 0.62)
        k.ink("rubber")
        z = 0.27 if s < 0 else 0.29
        k.cyl((0.05, s * (W / 2 - 0.16), z), (0.05, s * (W / 2 + 0.008), z), 0.28, n=18)
        k.ink("steel", 1.5)
        k.cyl((0.05, s * (W / 2 + 0.006), z), (0.05, s * (W / 2 + 0.014), z), 0.16, n=14)
    k.ink("steel", 0.9)
    for s in (-1, 1):
        k.tube([(-2.1, s * 0.75, 0.42), (-3.25, 0.0, 0.42)], 0.035, 5)
    k.tube([(-3.05, 0, 0.42), (-3.4, 0, 0.45)], 0.04, 6)
    k.tube([(-3.0, 0.0, 0.0), (-3.0, 0.0, 0.6)], 0.028, 6)
    for (x, y) in ((-1.9, -0.8), (-1.9, 0.8), (1.9, -0.8), (1.9, 0.8)):
        k.tube([(x, y, 0.42), (x - 0.1, y, 0.02)], 0.02, 5)
    k.ink("paint", seed=0.66)
    with k.at(-2.55, 0, 0.40):
        k.lathe([(0.12, 0.0), (0.15, 0.03), (0.155, 0.08), (0.155, 0.42), (0.13, 0.50), (0.05, 0.53), (0.0, 0.53)], 16)
    k.ink("moss", 0.9)
    for q in range(14):
        k.blob((k.rng.uniform(-1.1, 0.7), k.rng.choice((-1, 1)) * k.rng.uniform(0.7, 0.98), 2.495), (k.rng.uniform(0.15, 0.5), 0.12, 0.05), 8, 4, 0.3, q)
    return k


def boat(seed=32):
    """A small boat on its trailer under a sheet, rope over it."""
    k = Kit("SM_Yard_Boat", seed, ao=0.6)
    L = 4.6

    def hw(t):
        return 0.86 * (1 - max(0.0, (t - 0.55) / 0.45) ** 2.2) if t > 0.55 else 0.86 - 0.10 * (0.55 - t)

    def hull(u, v):
        a = (u - 0.5) * 2
        z0 = 0.52 + 0.38 * max(0.0, (v - 0.55) / 0.45) ** 2
        return ((v - 0.5) * L, a * hw(v), z0 + (1.15 - z0) * abs(a) ** 1.6)
    k.ink("white", 0.8)
    k.grid(hull, 12, 18, 0.012)
    k.ink("tarp", seed=0.21)
    r = k.rng
    ph = [r.uniform(0, 6) for _ in range(3)]

    def sheet(u, v):
        a = (0.5 - u) * 2
        w = hw(min(1.0, max(0.0, v))) + 0.07
        ridge = 1.42 + 0.16 * math.sin(math.pi * v)
        fold = 0.035 * math.sin(11 * v + ph[0] + 2 * a) + 0.025 * math.sin(23 * v + ph[1]) * abs(a)
        if abs(a) < 0.72:
            q = abs(a) / 0.72
            return ((v - 0.5) * (L + 0.24), a / 0.72 * w, ridge - (ridge - 1.20) * q ** 1.4 + fold * (1 - 0.5 * q) - 0.05 * math.sin(math.pi * q) * (0.5 + 0.5 * math.sin(9 * v)))
        q = (abs(a) - 0.72) / 0.28
        return ((v - 0.5) * (L + 0.24), math.copysign(w + 0.03 * math.sin(14 * v + ph[2]) * q, a), 1.20 - 0.38 * q + 0.05 * math.sin(8 * v) * q)
    k.grid(sheet, 22, 40, 0.005)
    k.ink("plastic", 0.8, seed=0.31)
    for x in (-1.4, -0.3, 0.9):
        t = x / L + 0.5
        k.tube([(x, -hw(t) - 0.09, 0.62), (x, -hw(t) - 0.09, 1.20), (x, -hw(t) * 0.5, 1.42), (x, 0, 1.60), (x, hw(t) * 0.5, 1.42), (x, hw(t) + 0.09, 1.20), (x, hw(t) + 0.09, 0.62)], 0.007, 4)
    k.ink("rust", 0.8)
    for s in (-1, 1):
        k.box(-1.9, 1.5, s * 0.42 - 0.03, s * 0.42 + 0.03, 0.36, 0.44)
        k.tube([(1.5, s * 0.42, 0.40), (2.9, 0.0, 0.42)], 0.03, 5)
    for x in (-1.6, 0.2):
        k.box(x - 0.04, x + 0.04, -0.78, 0.78, 0.40, 0.48)
    k.box(-0.65, -0.57, -0.86, 0.86, 0.26, 0.32)
    k.ink("rubber")
    for s in (-1, 1):
        k.cyl((-0.61, s * 0.80, 0.25), (-0.61, s * 0.95, 0.25), 0.25, n=16)
    k.tube([(2.6, 0, 0.0), (2.6, 0, 0.42)], 0.025, 6)
    return k


def skip_(seed=33):
    """A builder's skip, half full: boards, a door, plaster, sacks, a roll of carpet."""
    k = Kit("SM_Yard_Skip", seed, ao=0.7)
    k.ink("paint", 0.85, seed=0.795)
    b = [(-1.0, 0.12), (1.0, 0.12), (1.75, 1.15), (-1.75, 1.15)]
    for s in (-1, 1):
        for t in (0.0, 0.03):                              # an outer and an inner skin
            P = [(a, s * (0.82 - t), z) for a, z in b]
            out = (s < 0) == (t == 0.0)
            k.mesh(P, [(0, 1, 2, 3) if out else (3, 2, 1, 0)])
            Q = [(s * (1.0 - t), -0.82, 0.12), (s * (1.0 - t), 0.82, 0.12), (s * (1.75 - t), 0.82, 1.15), (s * (1.75 - t), -0.82, 1.15)]
            k.mesh(Q, [(0, 1, 2, 3) if (s > 0) == (t == 0.0) else (3, 2, 1, 0)])
        for x in (-0.9, 0.0, 0.9):
            k.box(x - 0.04, x + 0.04, s * 0.82, s * 0.87, 0.15, 1.12)
        k.box(-1.78, 1.78, s * 0.84 - 0.045, s * 0.84 + 0.045, 1.12, 1.19, bev=0.01)
        k.box(s * 1.76 - 0.045, s * 1.76 + 0.045, -0.88, 0.88, 1.12, 1.19, bev=0.01)
        for x in (-0.62, 0.62):
            k.cyl((x, s * 0.82, 0.75), (x, s * 1.0, 0.75), 0.045, n=10)
    k.box(-1.0, 1.0, -0.82, 0.82, 0.08, 0.13)
    k.ink("mortar", 0.8)
    k.blob((-0.1, 0.0, 0.62), (2.7, 1.5, 0.85), 18, 8, 0.12, 7, 0.4)
    r = k.rng
    for i in range(12):
        k.ink("oldwood" if i % 3 else "newwood", r.uniform(0.7, 1.2))
        with k.at(r.uniform(-1.0, 1.0), r.uniform(-0.5, 0.5), r.uniform(0.9, 1.1), rz=r.uniform(0, 180), ry=r.uniform(-28, 10)):
            k.box(-r.uniform(0.4, 0.9), r.uniform(0.4, 1.0), -0.05, 0.05, 0.0, 0.025)
    k.ink("door", seed=0.4)
    with k.at(0.7, 0.1, 0.95, rz=70, ry=-20):
        k.box(-0.9, 0.95, -0.38, 0.38, 0.0, 0.04)
    k.ink("cloth", 0.8, seed=0.55)
    with k.at(-0.7, 0.2, 1.12, rz=28, ry=6):
        k.cyl((-0.9, 0, 0), (0.95, 0, 0), 0.13, n=14)
    for i, (x, y) in enumerate(((-1.1, -0.35), (0.1, -0.4), (0.35, 0.45))):
        bag(k, x, y, 0.75, i + 11, 0.85)
    return k


SIDE = {"A": "A", "B": "B", "F": "fence"}
BACK = {"G": "gate", "D": "doors", "F": "fence", "X": "ruin"}
MESHES = {
    "SM_Yard_Wing2_5A": lambda: wing2("SM_Yard_Wing2_5A", 5.0, 0, 101), "SM_Yard_Wing2_5B": lambda: wing2("SM_Yard_Wing2_5B", 5.0, 1, 102),
    "SM_Yard_Wing2_6A": lambda: wing2("SM_Yard_Wing2_6A", 6.0, 0, 103), "SM_Yard_Wing1_5A": lambda: wing1("SM_Yard_Wing1_5A", 5.0, 0, 104),
    "SM_Yard_Wing1_5B": lambda: wing1("SM_Yard_Wing1_5B", 5.0, 1, 105), "SM_Yard_Wing1_6A": lambda: wing1("SM_Yard_Wing1_6A", 6.0, 0, 106),
    "SM_Yard_Flat_5": lambda: flat_extension("SM_Yard_Flat_5", 5.0, 107), "SM_Yard_Flat_6": lambda: flat_extension("SM_Yard_Flat_6", 6.0, 108),
    "SM_Yard_Lean": lean, "SM_Yard_Store": store,
    **{"SM_Yard_Side%s_%d" % (st, round(L * 100)): (lambda L=L, st=st: side_wall("SM_Yard_Side%s_%d" % (st, round(L * 100)), L, SIDE[st], round(L * 10) + ord(st)))
       for L in (3.40, 5.85, 7.35, 9.10) for st in "ABF"},
    **{"SM_Yard_Back%s%s_%d" % (st, "LR"[sd], W): (lambda W=W, st=st, sd=sd: back_wall("SM_Yard_Back%s%s_%d" % (st, "LR"[sd], W), float(W), BACK[st], sd, 200 + W + sd))
       for W in (5, 6) for st, sd in (("G", 0), ("G", 1), ("D", 0), ("D", 1), ("F", 0), ("F", 1), ("X", 0))},
    "SM_Yard_GroundFlags": lambda: ground("SM_Yard_GroundFlags", 0), "SM_Yard_GroundConcrete": lambda: ground("SM_Yard_GroundConcrete", 1),
    "SM_Yard_GroundBrick": lambda: ground("SM_Yard_GroundBrick", 2), "SM_Yard_GroundEarth": lambda: ground("SM_Yard_GroundEarth", 3),
    "SM_Yard_GroundGravel": lambda: ground("SM_Yard_GroundGravel", 5), "SM_Yard_Lane": lane,
    "SM_Yard_Privy": privy, "SM_Yard_Bunker": coal_bunker,
    "SM_Yard_ShedApex": lambda: shed("SM_Yard_ShedApex", 1.8, 2.3, 1.75, 2.15, "apex", 111), "SM_Yard_ShedSmall": lambda: shed("SM_Yard_ShedSmall", 1.55, 1.15, 1.7, 1.98, "apex", 112),
    "SM_Yard_ShedPent": lambda: shed("SM_Yard_ShedPent", 1.9, 1.15, 1.75, 1.98, "pent", 113), "SM_Yard_ShedMetal": lambda: shed("SM_Yard_ShedMetal", 1.9, 1.25, 1.65, 1.9, "metal", 114),
    "SM_Yard_Greenhouse": greenhouse, "SM_Yard_Garages": garages,
    "SM_Yard_WashingA": lambda: washing("SM_Yard_WashingA", 4.2, ("sheet", "gap", "shirt", "small", "small"), 121),
    "SM_Yard_WashingB": lambda: washing("SM_Yard_WashingB", 4.2, ("jeans", "shirt", "shirt", "gap", "towel", "small"), 122),
    "SM_Yard_WashingC": lambda: washing("SM_Yard_WashingC", 3.6, ("gap", "gap", "small", "gap", "gap", "towel"), 123),
    "SM_Yard_Rotary": rotary, "SM_Yard_Trampoline": trampoline, "SM_Yard_JunkSofa": junk_sofa, "SM_Yard_JunkBath": junk_bath, "SM_Yard_JunkCar": junk_car,
    "SM_Yard_Pallets": pallets, "SM_Yard_Crates": crates, "SM_Yard_BigBin": big_bin, "SM_Yard_Kegs": kegs, "SM_Yard_GasCage": gas_cage,
    "SM_Yard_TableSet": table_set, "SM_Yard_Barbecue": bbq, "SM_Yard_Toys": toys, "SM_Yard_Bikes": bikes, "SM_Yard_Pots": pots, "SM_Yard_WaterButt": butt,
    "SM_Yard_Builders": builders, "SM_Yard_Compost": compost, "SM_Yard_Hutch": hutch, "SM_Yard_Loft": loft, "SM_Yard_WashingHigh": washing_high, "SM_Yard_Ladder": ladder, "SM_Yard_Caravan": caravan, "SM_Yard_Boat": boat,
    "SM_Yard_Skip": skip_,
}


def main(argv):
    opts = ("export", "nobake")
    names = [n for n in MESHES if not [a for a in argv if a not in opts] or any(a in n for a in argv if a not in opts)]
    lib.clear_scene()
    info = {}
    if "export" in argv:
        os.makedirs(OUT, exist_ok=True)
    for n in names:
        k = MESHES[n]()
        ob = k.build(bake="nobake" not in argv)
        info[n] = k.stats()
        if "export" in argv:
            info[n]["bytes"] = lib.export(ob, os.path.join(OUT, n + ".fbx"))
            bpy.data.objects.remove(ob, do_unlink=True)
    if "export" in argv:
        path = os.path.join(OUT, "yard_kit.json")
        old = json.load(open(path)) if os.path.exists(path) else {}
        old.update(info)
        with open(path, "w") as f:
            json.dump(old, f, indent=1)
    print("@@JSON@@" + json.dumps({"meshes": len(info), "tris": {n: v["tris"] for n, v in info.items()}}))
    return info


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
