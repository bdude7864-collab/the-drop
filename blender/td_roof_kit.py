"""THE DROP - what stands on Low Bank's roofs (blender/td_roof_layout.py places it, unreal/Python/td_ue_roofs.py imports it).

  blender -b --factory-startup -P blender/td_roof_kit.py -- [export] [<name part> ...]   ->  export/roofs/SM_Roof_*.fbx

Two kinds of mesh, in metres, Z up, built with td_roof_lib.py:
  SM_Roof_Set_<building>   everything that belongs to one flat roof of td_city_lowbank.py and never changes: coping stones,
                           felt upstands, lead flashing, party walls, chimney tops, rainwater and soil pipes down the back,
                           and housings round the plain boxes the builder left up there. Origin: the building's own, at roof height.
  SM_Roof_<part>           loose parts: condensers, extract flues, rooflights, hatches, tanks, masts, junk, and for the pitched
                           roofs ridge tiles, chimney tops, flashings, slipped slates, tarpaulins, dormers. Origin: the middle of
                           the foot; the working side (fans, doors, glass) faces -Y. Parts for a slope lie in a level plane with
                           +Y up the slope; the layout tilts them.
"""
import json
import math
import os
import random
import re
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_roof_lib as lib  # noqa: E402
from td_roof_lib import Kit  # noqa: E402

OUT = os.path.join(lib.ROOT, "export", "roofs")
TAN9, TAN10 = 2.5 / 4.5, 2.9 / 5.0          # slope of the two terrace roofs (td_city_lowbank.terrace)


# ------------------------------------------------------------------ shared details
def coping(k, x0, y0, x1, y1, w, z, t=0.06, piece=0.9, ink="stone", loose=0.35):
    """A run of coping stones along a wall's centre line, w wide: joints, small shifts, now and then a chipped or lost one."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, round(L / piece))
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    p = L / n
    with k.at(x0, y0, z, rz=a):
        for i in range(n):
            r = k.rng.random()
            if r < 0.012:
                k.ink("mortar", 0.8)
                k.box(i * p + 0.02, (i + 1) * p - 0.02, -w / 2 + 0.05, w / 2 - 0.05, 0.0, 0.012)
                continue
            k.ink(ink, k.rng.uniform(0.78, 1.12))
            off, turn = k.rng.uniform(-1, 1) * 0.008 * loose * 2, k.rng.uniform(-1, 1) * 0.5 * loose
            with k.at((i + 0.5) * p, off, k.rng.uniform(0, 0.004), rz=turn, rx=k.rng.uniform(-1, 1) * 0.6 * loose):
                h = p / 2 - 0.004
                if r > 0.93:                              # cracked across, one half dropped a little
                    c = k.rng.uniform(-0.2, 0.2)
                    k.extrude([(-w / 2, 0), (w / 2, 0), (w / 2, t - 0.012), (0, t), (-w / 2, t - 0.012)], (-h, 0, 0), (c - 0.004, 0, 0))
                    with k.at(0, 0, -0.006, rx=0.8):
                        k.extrude([(-w / 2, 0), (w / 2, 0), (w / 2, t - 0.012), (0, t), (-w / 2, t - 0.012)], (c + 0.004, 0, 0), (h, 0, 0))
                else:
                    k.extrude([(-w / 2, 0), (w / 2, 0), (w / 2, t - 0.012), (0, t), (-w / 2, t - 0.012)], (-h, 0, 0), (h, 0, 0))


def upstand(k, x0, y0, x1, y1, inner, h=0.2):
    """Felt turned up a wall over an angle fillet, with a lead cover flashing let into the bricks above it. The wall is on
    the left of the run; inner: how far the run's ends are shortened (corners)."""
    d = Vector((x1 - x0, y1 - y0, 0)).normalized()
    p0, p1 = Vector((x0, y0, 0)) + d * inner, Vector((x1, y1, 0)) - d * inner
    k.ink("felt", k.rng.uniform(0.75, 1.1))
    k.extrude([(0.0, -0.01), (0.10, -0.01), (0.10, 0.004), (0.085, 0.006), (0.012, 0.075), (0.012, h + 0.02), (0.0, h + 0.02)], p0, p1)
    L = (p1 - p0).length
    n = max(1, round(L / 1.5))
    for i in range(n):
        a, b = p0 + d * (L * i / n), p0 + d * (L * (i + 1) / n + 0.05)
        k.ink("lead", k.rng.uniform(0.75, 1.25))
        lift = k.rng.uniform(0.0, 0.012) if k.rng.random() < 0.8 else k.rng.uniform(0.03, 0.09)     # a few have come away
        e = 0.0015 * (i % 2)
        k.extrude([(0.0, h - 0.04), (0.018 + lift + e, h - 0.05), (0.024 + lift + e, h - 0.047), (0.016 + e, h + 0.09), (0.0, h + 0.092)], a, b)


def pots(k, w, d, n=3, kinds="ABC", spread=0.45, fixed=False):
    """The top of a chimney stack w x d: oversailing courses, a bed of mortar and the pots, none quite upright. On the
    terraces they sit over the builder's own three small pots (r 0.1, h 0.42 at -0.45, 0, 0.45) and hide them.
    fixed: the pots stand in the order of kinds, else each is picked from them."""
    k.brick()
    k.box(-w / 2 - 0.028, w / 2 + 0.028, -d / 2 - 0.028, d / 2 + 0.028, -0.30, -0.225, skip="")
    k.box(-w / 2 - 0.05, w / 2 + 0.05, -d / 2 - 0.05, d / 2 + 0.05, -0.225, -0.075)
    k.box(-w / 2 - 0.028, w / 2 + 0.028, -d / 2 - 0.028, d / 2 + 0.028, -0.075, 0.012)
    k.ink("mortar", 0.75)
    a, b = w / 2 + 0.015, d / 2 + 0.015
    c = 0.10
    zt = 0.13
    k.mesh([(-a, -b, 0.012), (a, -b, 0.012), (a, b, 0.012), (-a, b, 0.012), (-a + c, -b + c, zt), (a - c, -b + c, zt), (a - c, b - c, zt), (-a + c, b - c, zt)],
           [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
    for i in range(n):
        y = (i - (n - 1) / 2) * spread
        kind = kinds[i % len(kinds)] if fixed else k.rng.choice(kinds)
        with k.at(k.rng.uniform(-0.01, 0.01), y, 0.06, rx=k.rng.uniform(-2, 2), ry=k.rng.uniform(-2, 2)):
            pot(k, kind)


def pot(k, kind):
    """A roll-top, B square-based tapered, C tall 'cannon head', D louvred cowl on a stub, E capped with a slab, F lost: a stub and a wire."""
    rng = k.rng
    k.ink("pot", rng.uniform(0.8, 1.15))
    if kind == "A":
        k.lathe([(0.15, 0.0), (0.142, 0.03), (0.128, 0.05), (0.118, 0.36), (0.135, 0.375), (0.14, 0.40), (0.13, 0.425), (0.10, 0.425), (0.095, 0.30)], 16, caps=(False, False))
    elif kind == "B":
        k.box(-0.155, 0.155, -0.155, 0.155, 0.0, 0.14, bev=0.012)
        k.lathe([(0.145, 0.14), (0.115, 0.55), (0.128, 0.57), (0.128, 0.61), (0.095, 0.61), (0.09, 0.45)], 16, caps=(False, False))
    elif kind == "C":
        k.lathe([(0.14, 0.0), (0.125, 0.08), (0.115, 0.52), (0.145, 0.56), (0.15, 0.72), (0.14, 0.76), (0.105, 0.77), (0.10, 0.55)], 16, caps=(False, False))
    elif kind == "D":
        k.lathe([(0.145, 0.0), (0.125, 0.05), (0.12, 0.44), (0.095, 0.44), (0.09, 0.3)], 16, caps=(False, False))
        k.ink("galv", 0.7, metal=0.4)
        for j in range(4):
            k.lathe([(0.147, 0.457 + j * 0.055), (0.15, 0.46 + j * 0.055), (0.115, 0.50 + j * 0.055), (0.112, 0.497 + j * 0.055), (0.147, 0.457 + j * 0.055)], 14, caps=(False, False))
        k.lathe([(0.16, 0.69), (0.14, 0.73), (0.02, 0.79)], 14)
        for a in range(4):
            t = math.pi / 2 * a + 0.4
            k.box(0.112 * math.cos(t) - 0.006, 0.112 * math.cos(t) + 0.006, 0.112 * math.sin(t) - 0.006, 0.112 * math.sin(t) + 0.006, 0.42, 0.70)
    elif kind == "E":
        k.lathe([(0.145, 0.0), (0.125, 0.05), (0.12, 0.46), (0.095, 0.46), (0.09, 0.4)], 16, caps=(False, False))
        k.ink("concrete", 0.8)
        for s in (-1, 1):
            k.box(-0.11, 0.11, s * 0.08 - 0.025, s * 0.08 + 0.025, 0.46, 0.52)
        with k.at(0, 0, 0.52, rx=2.0, ry=-1.5, rz=6):
            k.box(-0.17, 0.17, -0.17, 0.17, 0.0, 0.045, bev=0.006)
    else:
        k.lathe([(0.145, 0.0), (0.13, 0.05), (0.128, 0.40), (0.10, 0.455), (0.095, 0.3)], 12, caps=(False, False))
    k.ink("dark")
    k.lathe([(0.094, 0.40 if kind not in "BC" else 0.52), (0.0, 0.401 if kind not in "BC" else 0.521)], 12, smooth=False, caps=(False, False))


def fan(k, cx, y, cz, r, blades=5, guard=True, dead=False):
    """A fan in a round opening that faces -Y: dark drum, hub, blades, wire guard."""
    k.ink("dark")
    with k.at(cx, y, cz, rx=90):
        k.lathe([(r, 0.0), (r, -0.07), (0.0, -0.07)], 20, smooth=False, caps=(False, False))     # the drum, seen from the front
        k.ink("black", 1.6)
        k.lathe([(0.055, -0.06), (0.05, -0.015), (0.0, -0.012)], 12, caps=(False, False))
        for b in range(blades):
            with k.at(0, 0, -0.04, rz=360.0 / blades * b + 20):
                k.plate(((0.045, -0.03, 0.012), (r * 0.94, -r * 0.27, 0.02), (r * 0.94, r * 0.22, -0.02), (0.045, 0.03, -0.012)), 0.003)
        if guard:
            k.ink("black" if not dead else "rust", 1.5)
            for q in (0.35, 0.62, 0.88, 1.03):
                m = 20
                pts = [(r * q * math.cos(2 * math.pi * i / m), r * q * math.sin(2 * math.pi * i / m), 0.012) for i in range(m + 1)]
                k.tube(pts, 0.0028, 4, caps=False)
            for i in range(6):
                t = math.pi / 6 + math.pi * 2 * i / 6
                k.tube([(0.03 * math.cos(t), 0.03 * math.sin(t), 0.014), (r * 1.03 * math.cos(t), r * 1.03 * math.sin(t), 0.014)], 0.0028, 4, caps=False)


def feet(k, xs, y0, y1, h=0.1, kind="block"):
    for x in xs:
        if kind == "block":
            k.ink("concrete", k.rng.uniform(0.75, 1.05))
            with k.at(x, (y0 + y1) / 2, 0, rz=k.rng.uniform(-4, 4)):
                k.box(-0.05, 0.05, (y0 - y1) / 2, (y1 - y0) / 2, -0.004, h, bev=0.006)
        else:
            k.ink("rubber")
            k.box(x - 0.045, x + 0.045, y0, y1, -0.004, h, bev=0.01)


def pipe_pair(k, pts, r=0.02, foam=True, cable=True):
    """The two refrigerant pipes in foam and their cable, side by side along the same points."""
    k.ink("foam" if foam else "copper")
    k.tube(pts, r, 7)
    off = Vector((0.0, 0.045, 0.0))
    k.tube([Vector(p) + off for p in pts], r * 0.75, 7)
    if cable:
        k.ink("cable")
        k.tube([Vector(p) + off * 1.9 + Vector((0, 0, -0.008)) for p in pts], 0.008, 5)


def gooseneck(k, x, y, h=0.45, r=0.055, d=0.16):
    k.ink("lead")
    with k.at(x, y, 0):
        k.lathe([(0.16, 0.0), (0.155, 0.008), (r + 0.014, 0.03), (r + 0.008, 0.17), (r, 0.172)], 14, caps=(False, False))
        k.ink("greypvc", 0.8)
        pts = [(0, 0, 0.0), (0, 0, h)]
        for i in range(1, 7):
            t = math.pi * i / 6
            pts.append((0, -d / 2 + d / 2 * math.cos(t), h + d / 2 * math.sin(t)))
        pts.append((0, -d, h - 0.09))
        k.tube(pts, r, 10, caps=False)
        k.ink("dark")
        k.cyl((0, -d, h - 0.086), (0, -d, h - 0.07), r * 0.98, n=10)


# ------------------------------------------------------------------ whole roofs
def plain_boxes(kind):
    """The boxes td_city_lowbank.rooftop() put on this roof (x0, x1, y0, y1, height), from its own code and seed."""
    src = open(os.path.join(HERE, "td_city_lowbank.py"), encoding="utf-8").read()
    ns = {"__file__": os.path.join(HERE, "td_city_lowbank.py"), "__name__": "td_city_lowbank_read"}
    exec(compile(re.sub(r"\nmain\(\)\s*$", "\n", src.replace("\r\n", "\n")), "td_city_lowbank.py", "exec"), ns)
    found = []
    real = ns["rooftop"]

    def spy(mb, W, D, H, rng, n=3):
        i = len(mb.v)
        real(mb, W, D, H, rng, n)
        for b in range(i, len(mb.v), 20):                # five faces of four corners each
            P = mb.v[b:b + 20]
            found.append((min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P), max(p.z for p in P) - H))
    ns["rooftop"] = spy
    {"ShopRow4": lambda: ns["shops"]("a", 4, seed=31), "ShopRow3": lambda: ns["shops"]("a", 3, st=4, wall="M_HC_Plaster", seed=32),
     "ShopCorner": lambda: ns["shops"]("a", 2, D=12.0, corner=True, seed=33), "Modern10": lambda: ns["modern"]("a", seed=81)}[kind]()
    return found


def housing(k, x0, x1, y0, y1, h, style):
    """Encloses one of those boxes: 0 an air handling unit in panels, 1 a boarded tank enclosure, 2 a felted brick bulkhead with a door."""
    g = 0.035
    x0, x1, y0, y1 = x0 - g, x1 + g, y0 - g, y1 + g
    w, d = x1 - x0, y1 - y0
    if style == 0:
        k.ink("steel")
        k.box(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, -0.005, 0.11)
        n = max(2, round(w / 0.75))
        k.ink("unit", seed=0.3)
        for i in range(n):
            a, b = x0 + w * i / n, x0 + w * (i + 1) / n
            k.box(a + 0.004, b - 0.004, y0, y1, 0.11, h + 0.05, bev=0.008)
        k.ink("unit", 0.92, seed=0.3)
        k.box(x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, h + 0.05, h + 0.085, bev=0.008)
        a, b = x0 + 0.08, x0 + w / n - 0.08
        k.ink("dark")
        k.box(a, b, y0 - 0.004, y0, 0.25, h - 0.12)
        k.ink("galv")
        k.louvres(a, b, 0.25, h - 0.12, y0 - 0.045, max(5, int((h - 0.37) / 0.07)), 0.04)
        k.box(a - 0.02, b + 0.02, y0 - 0.05, y0, h - 0.12, h - 0.10)
        k.box(a - 0.02, b + 0.02, y0 - 0.05, y0, 0.23, 0.25)
        for sx in (a - 0.02, b):
            k.box(sx, sx + 0.02, y0 - 0.05, y0, 0.25, h - 0.12)
        k.ink("black")
        for i in range(1, n):
            hx = x0 + w * i / n + 0.06
            for hz in (0.35, h - 0.25):
                k.box(hx, hx + 0.025, y0 - 0.03, y0, hz, hz + 0.09, bev=0.005)
        k.ink("galv")                                      # the duct that leaves it, over the back edge and down through the roof
        zc = h * 0.55
        k.box(x1 - 0.5, x1 - 0.12, y1, y1 + 0.42, zc - 0.17, zc + 0.17, bev=0.006)
        k.box(x1 - 0.5, x1 - 0.12, y1 + 0.10, y1 + 0.42, -0.005, zc - 0.17, bev=0.006)
        k.box(x1 - 0.54, x1 - 0.08, y1 + 0.02, y1 + 0.05, zc - 0.21, zc + 0.21)
        k.ink("lead")
        k.box(x1 - 0.58, x1 - 0.04, y1 + 0.03, y1 + 0.49, -0.005, 0.03)
    elif style == 1:
        n = max(6, round(w / 0.14))
        for (ax, ay, L, rz) in ((x0, y0, w, 0), (x1, y0, d, 90), (x1, y1, w, 180), (x0, y1, d, 270)):
            with k.at(ax, ay, 0, rz=rz):
                m = max(4, round(L / 0.14))
                for i in range(m):
                    if k.rng.random() < 0.02:
                        continue
                    k.ink("timber", k.rng.uniform(0.7, 1.1), seed=0.42)
                    a = L * i / m
                    k.box(a + 0.004, a + L / m - 0.004, -0.022, 0.0, k.rng.uniform(0.02, 0.05), h + k.rng.uniform(0.0, 0.03))
        k.ink("felt")
        with k.at((x0 + x1) / 2, (y0 + y1) / 2, h + 0.03, rx=2.0):
            k.box(-w / 2 - 0.07, w / 2 + 0.07, -d / 2 - 0.07, d / 2 + 0.07, 0.0, 0.03)
            k.ink("oldwood")
            for t in (-0.3, 0.0, 0.3):
                k.box(-w / 2 - 0.08, w / 2 + 0.08, d * t - 0.02, d * t + 0.02, 0.03, 0.05)
    else:
        k.brick()
        k.box(x0, x1, y0, y1, -0.005, h + 0.02, skip="-z")
        k.ink("concrete")
        k.box(x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, h + 0.02, h + 0.11, bev=0.01)
        k.ink("felt")
        k.box(x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, h + 0.11, h + 0.125)
        cx = (x0 + x1) / 2
        k.ink("oldwood")
        k.box(cx - 0.42, cx + 0.42, y0 - 0.03, y0, 0.02, h - 0.12)
        k.ink("door", 0.8)
        k.box(cx - 0.36, cx + 0.36, y0 - 0.045, y0 - 0.03, 0.06, h - 0.17, bev=0.004)
        k.ink("lead")
        k.box(x0 - 0.012, x1 + 0.012, y0 - 0.012, y1 + 0.012, 0.12, 0.27)


def back_pipes(k, W, D, H, n, uw, par, soil=True):
    """Down the back wall, one per unit: a cast-iron soil stack with its branches, and a rainwater pipe from a hopper."""
    for i in range(n):
        X0, X1 = -W / 2 + i * uw, -W / 2 + (i + 1) * uw
        y = D + 0.085
        if soil:
            x = X1 - 2.1
            k.ink("black" if k.rng.random() < 0.6 else "greypvc", 1.3)
            top = par + k.rng.uniform(0.5, 1.0)
            k.tube([(x, y, -H + 0.05), (x, y, top)], 0.055, 10)
            for z in [q * 1.8 - H + 0.9 for q in range(int((H + top) / 1.8))]:
                k.cyl((x, y, z), (x, y, z + 0.09), 0.068, n=10)
                k.box(x - 0.09, x + 0.09, D, y - 0.03, z + 0.02, z + 0.06)
            k.ink("dark")
            k.cyl((x, y, top - 0.02), (x, y, top + 0.004), 0.047, n=8)
            z = -H + 4.0 + 0.55
            while z < -0.6:                                 # the bathroom's waste and WC branch on every floor
                k.ink("black", 1.3)
                k.tube([(x, y, z - 0.25), (x - 0.18, y, z), (x - 0.18, D - 0.02, z + 0.02)], 0.05, 8)
                k.ink("greypvc", 1.2)
                k.tube([(x, y, z + 0.15), (x + 0.3, y - 0.02, z + 0.32), (x + 0.3, D - 0.02, z + 0.33)], 0.021, 6)
                z += 3.0
        x = X0 + 0.32
        k.ink("lead")
        k.box(x - 0.13, x + 0.13, D - 0.32, D + 0.04, -0.012, 0.012)            # the chute through the parapet
        k.ink("dark")
        k.box(x - 0.12, x + 0.12, D - 0.315, D - 0.30, 0.0, 0.10)
        k.box(x - 0.11, x + 0.11, D, D + 0.005, -0.09, 0.05)
        k.ink("black", 1.4)
        k.mesh([(x - 0.15, D, -0.10), (x + 0.15, D, -0.10), (x + 0.15, D + 0.2, -0.10), (x - 0.15, D + 0.2, -0.10),
                (x - 0.07, D + 0.03, -0.36), (x + 0.07, D + 0.03, -0.36), (x + 0.07, D + 0.15, -0.36), (x - 0.07, D + 0.15, -0.36)],
               [(0, 1, 2, 3), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)])
        k.tube([(x, D + 0.09, -0.34), (x, D + 0.09, -H + 0.35), (x, D + 0.2, -H + 0.16)], 0.038, 8)
        for z in [-H + 1.0 + q * 1.8 for q in range(int((H - 1.2) / 1.8))]:
            k.box(x - 0.07, x + 0.07, D, D + 0.13, z, z + 0.045)


def yagi(k, L=1.5, n=9, r=0.007):
    """A television aerial along +X: a boom, its rods across it, the reflector at the back."""
    k.ink("alu", 0.8)
    k.tube([(-L * 0.35, 0, 0), (L * 0.65, 0, 0)], r * 1.5, 5)
    for i in range(n):
        x = -L * 0.25 + L * 0.88 * i / (n - 1)
        h = 0.23 - 0.09 * i / (n - 1)
        k.tube([(x, -h, 0), (x, h, 0)], r * 0.7, 4)
    for z in (-0.14, -0.05, 0.05, 0.14):
        k.tube([(-L * 0.33, -0.28, z), (-L * 0.33, 0.28, z)], r * 0.7, 4)
    k.tube([(-L * 0.33, 0, -0.16), (-L * 0.33, 0, 0.16)], r, 4)
    k.ink("black")
    k.box(-L * 0.25 - 0.03, -L * 0.25 + 0.03, -0.04, 0.04, -0.05, 0.01)


def set_shops(name, n, D, H, seed):
    k = Kit("SM_Roof_Set_" + name, seed, ao=0.6, ground=False)
    uw, W, par, t = 6.0, n * 6.0, 0.8, 0.3
    x0, x1 = -W / 2, W / 2
    coping(k, x0, 0.12, x1, 0.12, 0.40, par - 0.004)
    coping(k, x0, D - 0.12, x1, D - 0.12, 0.40, par - 0.004)
    coping(k, x0 + 0.13, 0.33, x0 + 0.13, D - 0.33, 0.36, par - 0.004)
    coping(k, x1 - 0.13, D - 0.33, x1 - 0.13, 0.33, 0.36, par - 0.004)
    # party walls between the shops, carried up through the roof, the chimney stacks standing on them
    for i in range(n + 1):
        cx = x0 + i * uw
        end = i in (0, n)
        if not end:
            for a, b in ((t, D / 2 - 0.8), (D / 2 + 0.8, D - t)):
                k.brick()
                k.box(cx - 0.115, cx + 0.115, a, b, -0.01, 0.42)
                coping(k, cx, a, cx, b, 0.32, 0.418, t=0.05, piece=0.6, ink="concrete", loose=0.6)
                upstand(k, cx + 0.115, a, cx + 0.115, b, 0.0)
                upstand(k, cx - 0.115, b, cx - 0.115, a, 0.0)
        # the stack: the builder's box is 0.8 x 1.6 x 2.2 (only a sliver at the ends, so build those)
        w, sx = (0.8, cx) if not end else (0.62, cx + (0.315 if i == 0 else -0.315))
        if end:
            k.brick()
            k.box(sx - 0.31, sx + 0.31, D / 2 - 0.815, D / 2 + 0.815, -0.01, par + 1.4, skip="-z")
        with k.at(sx, D / 2, par + 1.4):
            pots(k, w, 1.6 if not end else 1.63, 4, "AABCDEF", spread=0.36)
        k.ink("lead", 0.9)
        hw = w / 2 + 0.012
        fa, fb = max(sx - hw, x0 + 0.004), min(sx + hw, x1 - 0.004)         # never through the outer wall
        k.box(fa, fb, D / 2 - 0.83, D / 2 + 0.83, 0.02, 0.17, skip="-z+z")
        k.box(max(fa - 0.12, x0 + t), min(fb + 0.12, x1 - t), D / 2 - 0.95, D / 2 + 0.95, -0.005, 0.012)
    upstand(k, x1, t, x0, t, t)
    upstand(k, x0, D - t, x1, D - t, t)
    upstand(k, x0 + t, 0, x0 + t, D, t)
    upstand(k, x1 - t, D, x1 - t, 0, t)
    for j, (a, b, c, d, h) in enumerate(plain_boxes(name)):
        housing(k, a, b, c, d, h, (0, 1, 2)[(j + n) % 3] if h > 0.95 else (0, 1)[j % 2])
    back_pipes(k, W, D, H, n, uw, par)
    return k


def motor_room(k, b0):
    """Dresses the lift motor room and stair head, a brick box 4 x 3.5 x 2.6 with its front at y = b0: roof slab, door,
    louvre, lamp, hooped ladder, and the tank room on top."""
    b1 = b0 + 3.5
    k.ink("concrete", 0.95)
    k.box(-2.16, 2.16, b0 - 0.16, b1 + 0.16, 2.6, 2.78, bev=0.015)
    k.ink("felt")
    k.box(-2.12, 2.12, b0 - 0.12, b1 + 0.12, 2.78, 2.80)
    k.ink("lead")
    k.box(-2.022, 2.022, b0 - 0.022, b1 + 0.022, 0.10, 0.26, skip="-z")
    k.ink("felt")
    for (a, b, c, d) in ((-2.0, b0, 2.0, b0), (2.0, b1, -2.0, b1), (-2.0, b1, -2.0, b0), (2.0, b0, 2.0, b1)):
        dd = Vector((c - a, d - b, 0)).normalized() * 0.013                 # the wall is on the left of each run
        k.extrude([(0.0, -0.01), (0.10, -0.01), (0.085, 0.006), (0.013, 0.075), (0.013, 0.2), (0.0, 0.2)], Vector((a, b, 0)) - dd, Vector((c, d, 0)) + dd)
    k.ink("concrete", 0.8)
    k.box(-1.5, -0.44, b0 - 0.30, b0 - 0.012, 0.0, 0.13, bev=0.01)
    k.ink("steel", 0.8)
    k.box(-1.42, -0.52, b0 - 0.035, b0, 0.13, 2.18)
    k.ink("door", 0.7)
    k.box(-1.37, -0.57, b0 - 0.055, b0 - 0.035, 0.15, 2.13, bev=0.004)
    k.ink("black", 2)
    k.box(-0.70, -0.62, b0 - 0.10, b0 - 0.05, 1.05, 1.08)
    k.box(-0.67, -0.65, b0 - 0.10, b0 - 0.08, 1.0, 1.12)
    k.ink("dark")
    k.box(0.35, 1.45, b0 - 0.006, b0, 1.25, 2.15)
    k.ink("galv", 0.8)
    k.louvres(0.35, 1.45, 1.25, 2.15, b0 - 0.05, 11, 0.045)
    for (a, b, c, d) in ((0.30, 0.35, 1.20, 2.20), (1.45, 1.50, 1.20, 2.20)):
        k.box(a, b, b0 - 0.055, b0, c, d)
    k.box(0.30, 1.50, b0 - 0.055, b0, 2.15, 2.20)
    k.box(0.30, 1.50, b0 - 0.055, b0, 1.20, 1.25)
    k.ink("white")                                          # a bulkhead lamp over the door
    k.box(-1.08, -0.86, b0 - 0.10, b0, 2.28, 2.42, bev=0.02)
    # the ladder up the side, with hoops
    k.ink("galv", 0.75)
    for yy in (b0 + 2.3, b0 + 2.7):
        k.tube([(2.18, yy, 0.03), (2.18, yy, 3.65), (2.05, yy, 3.78), (1.7, yy, 3.78), (1.6, yy, 3.68), (1.6, yy, 2.80)], 0.021, 8)
        for z in (0.5, 1.9):
            k.tube([(2.0, yy, z), (2.18, yy, z)], 0.012, 6)
    for i in range(11):
        k.tube([(2.18, b0 + 2.3, 0.3 + i * 0.28), (2.18, b0 + 2.7, 0.3 + i * 0.28)], 0.012, 6)
    # a tank room on top, clad in ribbed sheet, on steel bearers
    k.ink("steel")
    for yy in (b0 + 0.5, b0 + 1.5, b0 + 2.5):
        k.box(-1.75, 1.05, yy - 0.05, yy + 0.05, 2.80, 2.93)
    k.ink("unit", 0.9, seed=0.77)
    k.box(-1.7, 1.0, b0 + 0.35, b0 + 2.65, 2.93, 4.25, bev=0.01)
    for i in range(19):
        xx = -1.7 + 0.15 * i
        k.box(xx - 0.02, xx + 0.02, b0 + 0.335, b0 + 2.665, 2.95, 4.23)
    k.ink("galv", 0.8)
    k.box(-1.76, 1.06, b0 + 0.29, b0 + 2.71, 4.25, 4.31)
    k.ink("greypvc")
    k.tube([(1.0, b0 + 0.6, 3.1), (1.35, b0 + 0.6, 3.1), (1.35, b0 + 0.6, 2.8)], 0.028, 8)
    k.tube([(1.0, b0 + 0.9, 4.1), (2.3, b0 + 0.9, 4.05), (2.3, b0 + 0.9, 3.95)], 0.02, 6)


def motor_room_alone(seed=43):
    """The same room with its own brick walls, for Halloran Court's roof."""
    k = Kit("SM_Roof_MotorRoom", seed, ao=0.8)
    k.brick()
    k.box(-2.0, 2.0, 0.0, 3.5, -0.01, 2.6, skip="-z")
    motor_room(k, 0.0)
    return k


def set_flats(name, bays, D, H, seed):
    k = Kit("SM_Roof_Set_" + name, seed, ao=0.8, ground=False)
    W, par, t = bays * 3.0 + 0.6, 0.6, 0.3
    x0, x1 = -W / 2, W / 2
    coping(k, x0, 0.13, x1, 0.13, 0.42, par - 0.004, piece=1.2, ink="concrete", loose=0.2)
    coping(k, x0, D - 0.13, x1, D - 0.13, 0.42, par - 0.004, piece=1.2, ink="concrete", loose=0.2)
    coping(k, x0 + 0.13, 0.34, x0 + 0.13, D - 0.34, 0.42, par - 0.004, piece=1.2, ink="concrete", loose=0.2)
    coping(k, x1 - 0.13, D - 0.34, x1 - 0.13, 0.34, 0.42, par - 0.004, piece=1.2, ink="concrete", loose=0.2)
    upstand(k, x1, t, x0, t, t)
    upstand(k, x0, D - t, x1, D - t, t)
    upstand(k, x0 + t, 0, x0 + t, D, t)
    upstand(k, x1 - t, D, x1 - t, 0, t)
    b0 = D * 0.4
    motor_room(k, b0)
    # lightning tape round the roof on the copings, with a rod on the motor room
    k.ink("copper", 0.6)
    k.box(x0 + 0.2, x1 - 0.2, 0.16, 0.185, par + 0.055, par + 0.060)
    k.box(x0 + 0.2, x1 - 0.2, D - 0.185, D - 0.16, par + 0.055, par + 0.060)
    k.tube([(1.9, b0 + 0.2, 2.8), (1.9, b0 + 0.2, 4.7)], 0.008, 5)
    # the builder's three aerial poles stand at the back: give each its foot, and rods so that the bar is an aerial
    for q in range(3):
        ax = x0 + 2.0 + q * (W - 4.0) / 2
        k.ink("concrete", 0.8)
        k.box(ax - 0.22, ax + 0.22, D - 1.22, D - 0.78, -0.004, 0.09, bev=0.01)
        k.ink("galv", 0.8)
        for (dx, dy) in ((0.9, 0.55), (-0.9, 0.55), (0.0, -1.0)):
            k.tube([(ax, D - 1.0, 1.9), (ax + dx, D - 1.0 + dy * 0.6, 0.02)], 0.004, 4)
        k.ink("alu", 0.8)
        for i in range(10):
            xx = ax - 0.75 + i * 0.165
            h = 0.30 - i * 0.012
            k.tube([(xx, D - 1.0 - h, 2.915), (xx, D - 1.0 + h, 2.915)], 0.006, 4)
        k.ink("cable")
        k.tube([(ax + 0.03, D - 1.0, 2.85), (ax + 0.035, D - 1.0, 0.1), (ax + 0.3, D - 0.8, 0.02), (ax + 0.6, D - 0.34, 0.02), (ax + 0.6, D - 0.31, 0.3)], 0.006, 4)
    # rainwater and soil down the back
    n = max(2, bays // 4)
    for i in range(n + 1):
        x = x0 + 0.35 + (W - 0.7) * i / n
        k.ink("black", 1.4)
        k.tube([(x, D + 0.08, 0.0), (x, D + 0.08, -H + 0.35), (x, D + 0.19, -H + 0.16)], 0.045, 8)
        for z in [-H + 1.2 + q * 2.0 for q in range(int((H - 1.2) / 2.0) + 1)]:
            k.box(x - 0.075, x + 0.075, D, D + 0.125, z, z + 0.05)
        k.box(x - 0.14, x + 0.14, D, D + 0.2, -0.22, 0.0)
    for b in range(1, bays, 2):
        x = x0 + 0.3 + b * 3.0 + 0.05
        k.ink("greypvc", 1.1)
        top = par + 0.75
        k.tube([(x, D + 0.075, -H + 0.05), (x, D + 0.075, top)], 0.052, 8)
        for s in range(1, int(H / 3) + 1):
            k.cyl((x, D + 0.075, -H + s * 3.0 - 0.5), (x, D + 0.075, -H + s * 3.0 - 0.38), 0.064, n=8)
            k.tube([(x, D + 0.075, -H + s * 3.0 - 2.35), (x + 0.32, D + 0.07, -H + s * 3.0 - 2.15), (x + 0.32, D - 0.02, -H + s * 3.0 - 2.15)], 0.022, 6)
    return k


def set_office(seed=71):
    W, D, H, par, t = 30.0, 20.0, 28.8, 1.2, 0.3
    k = Kit("SM_Roof_Set_Office8", seed, ao=0.9, ground=False)
    x0, x1 = -W / 2, W / 2
    k.ink("galv", 0.9)
    for (a, b, c, d) in ((x0 - 0.05, x1 + 0.05, -0.05, 0.36), (x0 - 0.05, x1 + 0.05, D - 0.36, D + 0.05)):
        k.box(a, b, c, d, par - 0.01, par + 0.05, bev=0.012)
    for (a, b) in ((x0 - 0.05, x0 + 0.36), (x1 - 0.36, x1 + 0.05)):
        k.box(a, b, 0.36, D - 0.36, par - 0.01, par + 0.05, bev=0.012)
    k.ink("galv", 0.7)
    for i in range(1, 12):
        x = x0 + W * i / 12
        for yy in (0.155, D - 0.155):
            k.box(x - 0.05, x + 0.05, yy - 0.215, yy + 0.215, par + 0.05, par + 0.056)
    for (a, b, c, d) in ((x1, t, x0, t), (x0, D - t, x1, D - t), (x0 + t, 0, x0 + t, D), (x1 - t, D, x1 - t, 0)):
        upstand(k, a, b, c, d, t)
    # the plant room (15 x 10 x 3.5): make its plain steel sides a louvred screen with doors, and give it a roof
    a0, a1, b0, b1 = -W / 4, W / 4, D * 0.25, D * 0.75
    for (ox, oy, L, rz) in ((a0, b0, a1 - a0, 0), (a1, b0, b1 - b0, 90), (a1, b1, a1 - a0, 180), (a0, b1, b1 - b0, 270)):
        with k.at(ox, oy, 0, rz=rz):
            m = max(3, round(L / 2.5))
            p = L / m
            for i in range(m):
                k.ink("steel", 1.1)
                k.box(i * p - 0.05, i * p + 0.05, -0.12, 0.0, 0.0, 3.62)
                if i % 3 == 1:
                    k.ink("paint", 0.9, seed=0.2)
                    k.box(i * p + 0.09, i * p + p / 2 - 0.01, -0.05, 0.0, 0.1, 2.2, bev=0.004)
                    k.box(i * p + p / 2 + 0.01, (i + 1) * p - 0.09, -0.05, 0.0, 0.1, 2.2, bev=0.004)
                    k.ink("black", 2)
                    k.box(i * p + p / 2 - 0.10, i * p + p / 2 - 0.05, -0.09, -0.05, 1.0, 1.12)
                    lo = 2.35
                else:
                    lo = 0.12
                k.ink("galv", 0.75)
                k.louvres(i * p + 0.05, (i + 1) * p - 0.05, lo, 3.5, -0.10, int((3.5 - lo) / 0.13), 0.08)
            k.ink("steel", 1.1)
            k.box(-0.05, L + 0.05, -0.14, 0.02, 3.5, 3.66)
    k.ink("felt")
    k.box(a0, a1, b0, b1, 3.5, 3.52)
    with k.at(-3.6, D / 2 + 1.5, 3.52):
        for i in range(3):
            with k.at(i * 2.6, 0, 0):
                k.ink("unit", seed=0.6)
                k.box(-1.0, 1.0, -0.95, 0.95, 0.18, 1.5, bev=0.02)
                k.ink("steel")
                for sx in (-0.9, 0.9):
                    k.box(sx - 0.05, sx + 0.05, -0.95, 0.95, 0.0, 0.18)
                k.ink("unit", 0.9, seed=0.6)
                with k.at(0, 0, 1.5):
                    k.lathe([(0.77, 0.0), (0.77, 0.10), (0.72, 0.10), (0.72, 0.02)], 24, caps=(False, False))
                with k.at(0, 0, 1.585, rx=-90):
                    fan(k, 0, 0, 0, 0.72, 6)
                k.ink("dark")
                for sy in (-1, 1):
                    k.box(-0.9, 0.9, sy * 0.955 - 0.004, sy * 0.955 + 0.004, 0.35, 1.4)
                k.ink("galv")
                for sy in (-1, 1):
                    for j in range(13):
                        k.box(-0.9 + j * 0.15 - 0.004, -0.9 + j * 0.15 + 0.004, sy * 0.965 - 0.01, sy * 0.965 + 0.01, 0.35, 1.4)
    k.ink("galv")                                          # the guard rail behind the parapet, on weighted feet
    for (xa, ya, xb, yb) in ((x0 + 1.0, 1.0, x1 - 1.0, 1.0), (x1 - 1.0, 1.0, x1 - 1.0, D - 1.0), (x1 - 1.0, D - 1.0, x0 + 1.0, D - 1.0), (x0 + 1.0, D - 1.0, x0 + 1.0, 1.0)):
        for z in (0.6, 1.12):
            k.tube([(xa, ya, z), (xb, yb, z)], 0.021, 6)
        m = round(math.hypot(xb - xa, yb - ya) / 2.4)
        for i in range(m):
            p = Vector((xa, ya, 0)).lerp(Vector((xb, yb, 0)), i / m)
            k.ink("galv")
            k.tube([p + Vector((0, 0, 0.03)), p + Vector((0, 0, 1.12))], 0.021, 6)
            k.ink("rubber", 1.5)
            k.box(p.x - 0.2, p.x + 0.2, p.y - 0.2, p.y + 0.2, 0.0, 0.05, bev=0.012)
            k.ink("galv")
    return k


def set_warehouse(seed=62):
    W, D, H = 48.0, 24.0, 15.0
    k = Kit("SM_Roof_Set_WarehouseFlat", seed, ao=0.8, ground=False)
    x0, x1 = -W / 2, W / 2
    k.brick()
    for (a, b, c, d) in ((x0, x1, 0.0, 0.33), (x0, x1, D - 0.33, D), (x0, x0 + 0.33, 0.33, D - 0.33), (x1 - 0.33, x1, 0.33, D - 0.33)):
        k.box(a, b, c, d, -0.01, 0.55, skip="-z")
    coping(k, x0, 0.165, x1, 0.165, 0.43, 0.55, t=0.08, piece=1.1)
    coping(k, x0, D - 0.165, x1, D - 0.165, 0.43, 0.55, t=0.08, piece=1.1)
    coping(k, x0 + 0.165, 0.38, x0 + 0.165, D - 0.38, 0.43, 0.55, t=0.08, piece=1.1)
    coping(k, x1 - 0.165, D - 0.38, x1 - 0.165, 0.38, 0.43, 0.55, t=0.08, piece=1.1)
    for (a, b, c, d) in ((x1, 0.33, x0, 0.33), (x0, D - 0.33, x1, D - 0.33), (x0 + 0.33, 0, x0 + 0.33, D), (x1 - 0.33, D, x1 - 0.33, 0)):
        upstand(k, a, b, c, d, 0.33)
    for i in range(5):                                     # north lights: five saw-tooth rooflights down the middle
        with k.at(x0 + 6.5 + i * 8.6, 0, 0):
            for part in ("brick", "roof", "glass"):
                L0, L1 = 5.0, D - 5.0
                if part == "brick":
                    k.brick()
                    for yy in (L0, L1 - 0.2):
                        k.extrude([(-1.6, 0.0), (1.6, 0.0), (1.6, 0.3), (-0.75, 1.7), (-1.6, 0.3)], (0, yy + 0.2, 0), (0, yy, 0))
                    k.box(-1.6, -1.45, L0 + 0.2, L1 - 0.2, -0.01, 0.3)
                    k.box(1.45, 1.6, L0 + 0.2, L1 - 0.2, -0.01, 0.3)
                elif part == "roof":
                    k.ink("slate", 0.9)
                    k.plate([(1.72, L0 - 0.06, 0.24), (1.72, L1 + 0.06, 0.24), (-0.72, L1 + 0.06, 1.74), (-0.72, L0 - 0.06, 1.74)], 0.04)
                    k.ink("lead")
                    k.cyl((-0.74, L0 - 0.08, 1.74), (-0.74, L1 + 0.08, 1.74), 0.07, n=8)
                else:
                    m = 22
                    for j in range(m):
                        a, b = L0 + 0.1 + (L1 - L0 - 0.2) * j / m, L0 + 0.1 + (L1 - L0 - 0.2) * (j + 1) / m
                        if k.rng.random() < 0.05:
                            k.ink("dark")
                            k.plate([(-1.50, b, 0.32), (-1.50, a, 0.32), (-0.70, a, 1.62), (-0.70, b, 1.62)][::-1], 0.01)
                        elif k.rng.random() < 0.08:
                            k.ink("oldwood")
                            k.plate([(-1.60, a, 0.30), (-1.60, b, 0.30), (-0.77, b, 1.68), (-0.77, a, 1.68)][::-1], 0.02)
                        else:
                            k.ink("glass", k.rng.uniform(0.7, 1.3))
                            k.plate([(-1.58, a, 0.30), (-1.58, b, 0.30), (-0.75, b, 1.68), (-0.75, a, 1.68)][::-1], 0.01)
                        k.ink("white", 0.7)
                        k.tube([(-1.60, a, 0.30), (-0.76, a, 1.70)], 0.016, 4)
                    k.ink("lead")
                    k.box(-1.68, -1.52, L0, L1, 0.27, 0.31)
    return k


def set_modern(seed=81):
    W, D, H, par = 32.0, 16.0, 31.5, 1.1
    k = Kit("SM_Roof_Set_Modern10", seed, ao=0.8, ground=False)
    for j, (a, b, c, d, h) in enumerate(plain_boxes("Modern10")):
        housing(k, a, b, c, d, h, 0)
    x0, x1 = -W / 2, W / 2
    for (a, b, c, d) in ((x1, 0.3, x0, 0.3), (x0, D - 0.3, x1, D - 0.3), (x0 + 0.3, 0, x0 + 0.3, D), (x1 - 0.3, D, x1 - 0.3, 0)):
        upstand(k, a, b, c, d, 0.3)
    return k


# ------------------------------------------------------------------ loose parts for flat roofs
def condenser(name, twin=False, dead=False, seed=5):
    k = Kit(name, seed)
    w, d, h = (0.94, 0.33, 1.34) if twin else (0.80, 0.29, 0.56)
    z0 = 0.10 if not twin else 0.16
    if twin:
        k.ink("galv", 0.8)
        for y in (-d / 2 + 0.02, d / 2 - 0.02):
            k.box(-w / 2 - 0.12, w / 2 + 0.12, y - 0.02, y + 0.02, 0.10, 0.14)
            k.box(-w / 2 - 0.12, w / 2 + 0.12, y - 0.002, y + 0.002, 0.14, 0.16)
        feet(k, (-w / 2 - 0.02, w / 2 + 0.02), -d / 2 - 0.10, d / 2 + 0.10, 0.10, "rubber")
    else:
        feet(k, (-0.27, 0.27), -0.23, 0.23, 0.10)
    with k.at(0, 0, z0, rx=0 if not dead else -5, ry=0 if not dead else 3):
        k.ink("unit" if not dead else "rust", 1.0 if not dead else 1.6, seed=0.35)
        y0, y1 = -d / 2, d / 2
        n = 2 if twin else 1
        r = 0.205 if twin else 0.225
        cx = -0.12 if not twin else -0.10
        hh = h / n
        for i in range(n):                                 # the front panel is a frame round each fan
            zc = hh * (i + 0.5)
            a, b = cx - r - 0.012, cx + r + 0.012
            m = 24
            ring = [(cx + r * math.cos(2 * math.pi * q / m), zc + r * math.sin(2 * math.pi * q / m)) for q in range(m)]
            sq = []
            for q in range(m):
                t = 2 * math.pi * q / m
                c, s = math.cos(t), math.sin(t)
                f = 1.0 / max(abs(c), abs(s))
                sq.append((cx + (r + 0.012) * c * f, zc + (r + 0.012) * s * f))
            v = [(x, y0, z) for x, z in ring] + [(x, y0, z) for x, z in sq]
            k.mesh(v, [(q, m + q, m + (q + 1) % m, (q + 1) % m) for q in range(m)])
            zl, zh = hh * i, hh * (i + 1)
            k.mesh([(-w / 2, y0, zl), (a, y0, zl), (a, y0, zh), (-w / 2, y0, zh)], [(0, 1, 2, 3)])
            k.mesh([(b, y0, zl), (w / 2, y0, zl), (w / 2, y0, zh), (b, y0, zh)], [(0, 1, 2, 3)])
            k.mesh([(a, y0, zl), (b, y0, zl), (b, y0, zc - r - 0.012), (a, y0, zc - r - 0.012)], [(0, 1, 2, 3)])
            k.mesh([(a, y0, zc + r + 0.012), (b, y0, zc + r + 0.012), (b, y0, zh), (a, y0, zh)], [(0, 1, 2, 3)])
        k.box(-w / 2, w / 2, y0, y1, 0, h, skip="-y")
        k.box(-w / 2 - 0.008, w / 2 + 0.008, y0 - 0.008, y1 + 0.008, h, h + 0.018, bev=0.005)
        for i in range(n):
            fan(k, cx, y0, hh * (i + 0.5), r, 3, guard=not dead, dead=dead)
        k.ink("unit" if not dead else "rust", 0.86, seed=0.35)         # valve cover, handles, the finned coil at the back
        k.box(w / 2 - 0.20, w / 2 + 0.012, y0 + 0.05, y1 - 0.03, 0.04, 0.30, bev=0.008)
        k.ink("dark")
        k.box(-w / 2 + 0.02, w / 2 - 0.24, y1, y1 + 0.003, 0.04, h - 0.04)
        k.box(-w / 2 - 0.003, -w / 2, y0 + 0.05, y1, 0.04, h - 0.04)
        k.ink("alu", 0.6)
        for q in range(int((w - 0.28) / 0.035)):
            k.box(-w / 2 + 0.03 + q * 0.035, -w / 2 + 0.034 + q * 0.035, y1, y1 + 0.012, 0.04, h - 0.04)
        k.ink("black", 1.5)
        for zz in ([0.36] if not twin else [0.6, 1.05]):
            k.box(w / 2 - 0.12, w / 2 - 0.02, y0 - 0.004, y0, zz, zz + 0.05)
    x = w / 2 + 0.01
    if not dead:                                          # pipes and cable to a gooseneck down through the roof
        pipe_pair(k, [(x, 0.0, z0 + 0.16), (x + 0.10, 0.02, z0 + 0.14), (x + 0.16, 0.10, 0.05), (x + 0.22, 0.42, 0.035), (x + 0.24, 0.70, 0.04), (x + 0.24, 0.84, 0.22), (x + 0.24, 0.90, 0.42)])
        gooseneck(k, x + 0.24, 1.12, h=0.42)
        k.ink("unit", 0.95)
        k.box(x + 0.02, x + 0.05, -d / 2 + 0.03, -d / 2 + 0.13, 0.42, 0.58, bev=0.006) if twin else None
    else:
        k.ink("foam")
        k.tube([(x, 0.0, 0.24), (x + 0.12, -0.03, 0.12), (x + 0.3, -0.2, 0.02), (x + 0.42, -0.5, 0.02)], 0.018, 6)
        k.ink("copper", 0.7)
        k.tube([(x + 0.42, -0.5, 0.02), (x + 0.44, -0.58, 0.03), (x + 0.41, -0.64, 0.09)], 0.008, 5)
        k.ink("rust", 1.8)
        with k.at(-0.35, -0.75, 0.0, rz=24):
            k.plate([(-0.3, -0.2, 0.012), (0.3, -0.2, 0.012), (0.3, 0.2, 0.03), (-0.3, 0.2, 0.02)], 0.004)
    return k


def pipe_run(seed=6):
    """3 m of insulated pipes and cables on timber blocks, along X."""
    k = Kit("SM_Roof_PipeRun", seed)
    for x in (-1.2, 0.05, 1.25):
        k.ink("oldwood", k.rng.uniform(0.7, 1.1))
        with k.at(x, 0.02, 0, rz=k.rng.uniform(-9, 9)):
            k.box(-0.05, 0.05, -0.17, 0.17, -0.003, 0.07, bev=0.005)
    for j, (r, ink) in enumerate(((0.024, "foam"), (0.018, "foam"), (0.012, "greypvc"), (0.008, "cable"), (0.007, "cable"))):
        y = -0.10 + j * 0.055
        k.ink(ink)
        pts = []
        for i in range(17):
            t = i / 16
            x = -1.5 + 3.0 * t
            sag = 0.018 * math.sin(math.pi * ((x + 1.2) / 1.25)) ** 2 if j < 2 else 0.055 * abs(math.sin(math.pi * (x + 1.2) / 1.25)) ** 0.7
            wob = 0.012 * math.sin(5 * t * (1 + j * 0.3) + j) * (1 if 0 < i < 16 else 0)
            pts.append((x, y + wob, 0.07 + r - sag))
        k.tube(pts, r, 7)
    k.ink("white", 0.8)                                    # tape round the foam where it has split
    for x in (-0.62, 0.71):
        k.cyl((x, -0.10, 0.082), (x + 0.07, -0.10, 0.082), 0.027, n=8)
    return k


def flue_wall(name, H, par, seed=7):
    """A kitchen's extract duct up the back wall. Origin: the wall's outer face at roof level, +Y out of the wall."""
    k = Kit(name, seed, ao=0.7, ground=False)
    r, y = 0.19, 0.33
    z0, z1 = -H + 3.35, par + 1.75
    k.ink("galv", 0.8)
    k.box(-0.36, 0.36, 0.02, 0.70, z0 - 0.38, z0 + 0.36, bev=0.01)           # the fan box, hung off the wall
    k.ink("steel")
    for x in (-0.30, 0.30):
        k.box(x - 0.025, x + 0.025, 0.0, 0.74, z0 - 0.43, z0 - 0.38)
        k.tube([(x, 0.70, z0 - 0.42), (x, 0.02, z0 - 0.95)], 0.018, 6)
    k.ink("black", 2)
    k.box(0.36, 0.41, 0.2, 0.45, z0 - 0.15, z0 + 0.1, bev=0.01)
    k.ink("cable")
    k.tube([(0.39, 0.3, z0 - 0.15), (0.39, 0.3, z0 - 0.3), (0.42, 0.03, z0 - 0.5), (0.42, 0.015, z0 - 1.6)], 0.009, 5)
    z = z0 + 0.36
    j = 0
    while z < z1 - 0.01:                                   # spiral duct in lengths, a collar at each joint, greasy below the joints
        zz = min(z1, z + 1.5)
        k.ink("galv", k.rng.uniform(0.75, 1.1))
        m = max(2, int((zz - z) / 0.11))
        prof = []
        for q in range(m):
            a = z + (zz - z) * q / m
            prof += [(r, a), (r + 0.004, a + 0.008), (r, a + 0.018)]
        with k.at(0, y, 0):
            k.lathe(prof + [(r, zz)], 20, caps=(False, False))
            k.ink("galv", 0.9)
            k.lathe([(r + 0.004, zz - 0.035), (r + 0.016, zz - 0.03), (r + 0.016, zz + 0.03), (r + 0.004, zz + 0.035)], 20, caps=(False, False))
        if j % 2 == 0 and zz < par - 0.3:
            k.ink("steel")
            for x in (-0.17, 0.17):
                k.box(x - 0.02, x + 0.02, 0.0, y - 0.08, zz - 0.24, zz - 0.20)
            with k.at(0, y, zz - 0.24):
                k.lathe([(r + 0.003, 0.0), (r + 0.008, 0.0), (r + 0.008, 0.04), (r + 0.003, 0.04)], 20, caps=(False, False))
        z, j = zz, j + 1
    k.ink("galv", 0.8)                                     # an access door, and the jet cowl on top
    k.box(-0.11, 0.11, y + r * 0.8, y + r + 0.02, z0 + 1.0, z0 + 1.3, bev=0.006)
    with k.at(0, y, z1):
        k.lathe([(r, 0.0), (r + 0.10, 0.12), (r + 0.10, 0.42), (r + 0.085, 0.42), (r + 0.085, 0.13), (r - 0.012, 0.0)], 20, caps=(False, False))
        k.ink("dark")
        k.lathe([(r + 0.08, 0.2), (0.0, 0.2)], 20, smooth=False, caps=(False, False))
        k.ink("galv", 0.7)
        for a in range(3):
            t = 2.1 * a
            k.tube([((r + 0.1) * math.cos(t), (r + 0.1) * math.sin(t), 0.05), ((r + 1.3) * math.cos(t) * (1 if math.sin(t) < 0.3 else 0.3), -y - 0.15 if math.sin(t) < 0.3 else -y - 0.15, -1.15)], 0.004, 4) if a else None
    return k


def flue_roof(seed=8):
    """A square kitchen duct that comes up through the roof, turns, runs to a silencer and discharges upwards."""
    k = Kit("SM_Roof_FlueDuct", seed, ao=0.7)
    s = 0.21
    k.ink("lead")
    k.box(-0.42 - 0.6, -0.6 + 0.42, -0.42, 0.42, -0.004, 0.02)
    k.ink("galv", 0.85)
    k.box(-0.6 - 0.30, -0.6 + 0.30, -0.30, 0.30, 0.0, 0.22, bev=0.01)
    k.box(-0.6 - s, -0.6 + s, -s, s, 0.22, 0.60, bev=0.006)
    k.mesh([(-0.6 - s, -s, 0.60), (-0.6 + s, -s, 0.60), (-0.6 + s, s, 0.60), (-0.6 - s, s, 0.60), (-0.6 - s, -s, 0.85), (-0.45, -s, 1.02), (-0.45, s, 1.02), (-0.6 - s, s, 0.85)],
           [(3, 0, 4, 7), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)])
    k.box(-0.45, 0.10, -s, s, 0.60, 1.02, bev=0.006)
    k.ink("galv", 1.0)
    k.cyl((0.10, 0, 0.81), (1.25, 0, 0.81), 0.31, n=20, bev=0.02)
    k.ink("galv", 0.8)
    for x in (-0.45, 0.10, 1.25):
        k.box(x - 0.018, x + 0.018, -s - 0.03, s + 0.03, 0.57, 1.05)
    k.box(1.25, 1.72, -s, s, 0.60, 1.02, bev=0.006)
    k.box(1.72 - 2 * s, 1.72, -s, s, 1.02, 2.15, bev=0.006)
    for z in (1.06, 1.62):
        k.box(1.72 - 2 * s - 0.03, 1.75, -s - 0.03, s + 0.03, z - 0.018, z + 0.018)
    with k.at(1.72 - s, 0, 2.15):
        k.lathe([(0.21, 0.0), (0.30, 0.16), (0.30, 0.50), (0.285, 0.50), (0.285, 0.17), (0.195, 0.0)], 18, caps=(False, False))
        k.ink("dark")
        k.lathe([(0.28, 0.25), (0.0, 0.25)], 18, smooth=False, caps=(False, False))
    k.ink("steel", 0.9)
    for x in (0.18, 1.15):
        for y in (-0.34, 0.34):
            k.box(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.06, 0.81)
        k.box(x - 0.02, x + 0.02, -0.34, 0.34, 0.44, 0.48)
        k.ink("concrete", 0.8)
        for y in (-0.34, 0.34):
            k.box(x - 0.15, x + 0.15, y - 0.12, y + 0.12, -0.004, 0.06, bev=0.008)
        k.ink("steel", 0.9)
    k.ink("bitumen")                                       # grease and bitumen on the felt under the joint
    k.mesh([(0.55 + 0.42 * math.cos(a * 0.5236) * (1 + 0.2 * math.sin(a * 2.3)), 0.05 + 0.30 * math.sin(a * 0.5236) * (1 + 0.25 * math.cos(a * 1.7)), 0.004) for a in range(12)], [tuple(range(12))])
    return k


def mushroom_fan(seed=9):
    k = Kit("SM_Roof_FanCowl", seed)
    k.ink("lead")
    k.box(-0.40, 0.40, -0.40, 0.40, -0.004, 0.012)
    k.ink("felt")
    k.box(-0.30, 0.30, -0.30, 0.30, 0.0, 0.24, bev=0.015)
    k.ink("grp", 0.9)
    k.box(-0.33, 0.33, -0.33, 0.33, 0.24, 0.28, bev=0.01)
    k.lathe([(0.24, 0.28), (0.22, 0.36), (0.22, 0.46)], 20, caps=(False, False))
    k.ink("dark")
    k.lathe([(0.215, 0.36), (0.215, 0.5)], 16, caps=(False, False))
    k.ink("grp")
    k.lathe([(0.40, 0.38), (0.41, 0.40), (0.38, 0.52), (0.28, 0.60), (0.12, 0.635), (0.0, 0.64)], 22, caps=(True, False))
    k.ink("cable")
    k.tube([(0.23, 0.05, 0.3), (0.34, 0.1, 0.2), (0.42, 0.16, 0.02), (0.7, 0.3, 0.012), (1.1, 0.32, 0.012)], 0.008, 5)
    return k


def duct_run(seed=10):
    """4 m of flat galvanised duct along X on frames, dropping into the roof at one end."""
    k = Kit("SM_Roof_Duct", seed, ao=0.8)
    for i in range(3):
        a = -2.0 + i * 1.33
        k.ink("galv", k.rng.uniform(0.8, 1.1))
        k.box(a, a + 1.33, -0.35, 0.35, 0.42, 0.86, bev=0.006)
        for q in range(1, 4):                              # cross-broken panels: a slight raised rib
            k.box(a + q * 0.33 - 0.006, a + q * 0.33 + 0.006, -0.356, 0.356, 0.415, 0.866)
        k.ink("galv", 0.7)
        k.box(a - 0.02, a + 0.02, -0.39, 0.39, 0.38, 0.90)
    k.ink("galv", 0.95)
    k.box(2.0, 2.62, -0.35, 0.35, 0.0, 0.86, bev=0.006)
    k.box(1.96, 2.66, -0.39, 0.39, 0.10, 0.14)
    k.ink("lead")
    k.box(1.85, 2.77, -0.50, 0.50, -0.004, 0.03)
    k.ink("dark")
    k.box(-2.006, -2.0, -0.30, 0.30, 0.47, 0.81)
    k.ink("galv")
    for z in (0.52, 0.6, 0.68, 0.76):
        k.box(-2.03, -2.0, -0.30, 0.30, z - 0.004, z + 0.004)
    k.ink("steel")
    for x in (-1.5, 0.0, 1.5):
        for y in (-0.40, 0.40):
            k.box(x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.04, 0.42)
            k.ink("rubber")
            k.box(x - 0.09, x + 0.09, y - 0.09, y + 0.09, -0.002, 0.04)
            k.ink("steel")
        k.box(x - 0.02, x + 0.02, -0.42, 0.42, 0.38, 0.42)
    return k


def rooflight(name, lit=False, broken=False, seed=11):
    """A lantern over a stair: timber kerb dressed with lead, patent glazing on four sides."""
    k = Kit(name, seed)
    a, b, h0, h1 = 0.75, 1.1, 0.32, 0.82
    k.ink("felt")
    k.box(-a - 0.04, a + 0.04, -b - 0.04, b + 0.04, -0.005, 0.22)
    k.ink("lead")
    k.box(-a - 0.055, a + 0.055, -b - 0.055, b + 0.055, 0.20, 0.27)
    k.ink("white", 0.75)
    k.box(-a, a, -b, b, 0.27, h0, bev=0.01)
    g = "lit" if lit else "glass"
    rb = b - a * 0.8
    A = [(-a, -b, h0), (a, -b, h0), (a, b, h0), (-a, b, h0), (0, -rb, h1), (0, rb, h1)]
    n = 5
    for side in (0, 1):                                    # the long slopes in panes
        for i in range(n):
            y0, y1 = -b + 2 * b * i / n, -b + 2 * b * (i + 1) / n
            def top(y):
                return max(-rb, min(rb, y))
            sx = 1 if side == 0 else -1
            def pt(y, t):
                yt = top(y)
                return (sx * a * (1 - t), y + (yt - y) * t, h0 + (h1 - h0) * t)
            q = [pt(y0, 0), pt(y1, 0), pt(y1, 1), pt(y0, 1)]
            if broken and (i, side) in ((1, 0), (3, 1)):
                k.ink("dark")
                k.mesh([(p[0] * 0.9, p[1], p[2] - 0.05) for p in q], [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)])
                k.ink("glass")
                m0 = [Vector(p) for p in q]
                shard = [m0[0], m0[0].lerp(m0[1], 0.8), m0[0].lerp(m0[1], 0.45).lerp(m0[3].lerp(m0[2], 0.5), 0.4), m0[0].lerp(m0[3], 0.7)]
                k.mesh(shard, [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)])
                continue
            k.ink(g, k.rng.uniform(0.75, 1.25))
            k.mesh(q, [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)])
        for i in range(n + 1):
            k.ink("white", 0.7)
            y0 = -b + 2 * b * i / n
            k.tube([pt(y0, 0), pt(y0, 1)], 0.016, 4)
    k.ink(g, 0.9)
    k.mesh([A[0], A[1], A[4]], [(0, 1, 2)])
    k.mesh([A[2], A[3], A[5]], [(0, 1, 2)])
    k.ink("lead")
    k.tube([(0, -rb - 0.03, h1 + 0.01), (0, rb + 0.03, h1 + 0.01)], 0.035, 8)
    for q in (A[0], A[1]):
        k.tube([q, A[4]], 0.022, 6)
    for q in (A[2], A[3]):
        k.tube([q, A[5]], 0.022, 6)
    if broken:                                             # a board over one pane, held down with a brick
        k.ink("oldwood")
        with k.at(0.42, 0.55, 0.60, ry=33):
            k.box(-0.36, 0.36, -0.3, 0.3, 0.0, 0.018)
        k.ink("terracotta", 0.8)
        with k.at(0.52, 0.5, 0.57, ry=33, rz=20):
            k.box(-0.105, 0.105, -0.05, 0.05, 0.0, 0.065, bev=0.004)
    return k


def dome(name, lit=False, seed=12):
    """A plastic dome on a felted upstand."""
    k = Kit(name, seed)
    k.ink("felt", 0.9)
    k.box(-0.62, 0.62, -0.62, 0.62, -0.005, 0.17, bev=0.02)
    k.ink("grp", 0.8)
    k.box(-0.58, 0.58, -0.58, 0.58, 0.17, 0.22, bev=0.008)
    k.ink("lit" if lit else "glass", 1.5 if not lit else 1.0)
    def f(u, v):
        x, y = u * 2 - 1, v * 2 - 1
        e = (1 - abs(x) ** 3) * (1 - abs(y) ** 3)
        return (x * 0.55, y * 0.55, 0.22 + 0.24 * max(0.0, e) ** 0.55)
    k.grid(f, 12, 12, back=False)
    k.ink("alu", 0.7)
    for (a, b, c, d) in ((-0.57, 0.57, -0.57, -0.53), (-0.57, 0.57, 0.53, 0.57), (-0.57, -0.53, -0.53, 0.53), (0.53, 0.57, -0.53, 0.53)):
        k.box(a, b, c, d, 0.22, 0.235)
    return k


def hatch(seed=13):
    """A roof hatch standing open a hand's width, with grab rails and the head of its ladder."""
    k = Kit("SM_Roof_Hatch", seed)
    k.ink("felt")
    k.box(-0.52, 0.52, -0.52, 0.52, -0.005, 0.28, skip="+z-z")
    k.ink("lead")
    k.box(-0.54, 0.54, -0.54, 0.54, 0.25, 0.33, skip="+z-z")
    k.ink("dark")
    k.mesh([(-0.46, -0.46, 0.05), (0.46, -0.46, 0.05), (0.46, 0.46, 0.05), (-0.46, 0.46, 0.05)], [(0, 1, 2, 3)])
    k.ink("oldwood")
    for (a, b, c, d) in ((-0.535, 0.535, -0.535, -0.45), (-0.535, 0.535, 0.45, 0.535), (-0.535, -0.45, -0.45, 0.45), (0.45, 0.535, -0.45, 0.45)):
        k.box(a, b, c, d, 0.05, 0.345)
    with k.at(0, 0.56, 0.35, rx=-13):
        k.ink("galv", 0.7)
        k.box(-0.57, 0.57, -1.13, 0.0, 0.0, 0.05, bev=0.008)
        k.box(-0.05, 0.05, -1.17, -1.10, -0.02, 0.03)
    k.ink("galv")
    for x in (-0.36, 0.36):
        k.tube([(x, -0.44, 0.1), (x, -0.44, 0.27)], 0.02, 6)
    for x in (-0.64, 0.64):
        k.tube([(x, -0.50, 0.0), (x, -0.50, 1.05), (x, 0.30, 1.05), (x, 0.30, 0.0)], 0.021, 8)
        k.tube([(x, -0.50, 0.55), (x, 0.30, 0.55)], 0.016, 6)
        for y in (-0.5, 0.30):
            k.box(x - 0.07, x + 0.07, y - 0.07, y + 0.07, 0.0, 0.012)
    return k


def handrail(seed=14):
    """3 m of guard rail along X on weighted feet."""
    k = Kit("SM_Roof_Rail", seed)
    k.ink("galv", 0.9)
    for z in (0.55, 1.10):
        k.tube([(-1.5, 0, z), (1.5, 0, z)], 0.022, 8)
    for x in (-1.45, 0.0, 1.45):
        k.ink("galv", 0.9)
        k.tube([(x, 0, 0.05), (x, 0, 1.10)], 0.022, 8)
        k.tube([(x, 0, 0.05), (x, 0.95, 0.05)], 0.02, 6)
        k.cyl((x, 0, 0.5), (x, 0, 0.6), 0.032, n=8)
        k.cyl((x, 0, 1.06), (x, 0, 1.14), 0.032, n=8)
        k.ink("rubber", 1.4)
        k.box(x - 0.17, x + 0.17, 0.8, 1.14, -0.002, 0.075, bev=0.02)
        k.box(x - 0.08, x + 0.08, -0.08, 0.08, -0.002, 0.03)
    return k


def tank(seed=15):
    """A sectional water tank on steel bearers, its lid, float valve box, overflow and ladder."""
    k = Kit("SM_Roof_Tank", seed, ao=0.9)
    W, D, H = 2.4, 1.6, 1.35
    k.ink("concrete", 0.85)
    for y in (-0.6, 0.6):
        for x in (-1.0, 0.0, 1.0):
            k.box(x - 0.15, x + 0.15, y - 0.12, y + 0.12, -0.004, 0.22, bev=0.01)
    k.ink("rust", 1.2)
    for y in (-0.6, 0.6):
        for z in (0.22, 0.36):
            k.box(-1.3, 1.3, y - 0.05, y + 0.05, z, z + 0.012)
        k.box(-1.3, 1.3, y - 0.006, y + 0.006, 0.22, 0.37)
    z0 = 0.375
    k.ink("grp")
    k.box(-W / 2, W / 2, -D / 2, D / 2, z0, z0 + H, bev=0.01)
    for (nx, L, ox, oy, rz) in ((3, W, -W / 2, -D / 2, 0), (2, D, W / 2, -D / 2, 90), (3, W, W / 2, D / 2, 180), (2, D, -W / 2, D / 2, 270)):
        with k.at(ox, oy, z0, rz=rz):
            p = L / nx
            for i in range(nx):                            # pressed panels: a flange round each, a raised cross on it
                k.ink("grp", k.rng.uniform(0.85, 1.05))
                for zz in (0, 1):
                    zl, zh = H / 2 * zz, H / 2 * (zz + 1)
                    c = ((i + 0.5) * p, (zl + zh) / 2)
                    v = [(i * p + 0.05, 0, zl + 0.05), ((i + 1) * p - 0.05, 0, zl + 0.05), ((i + 1) * p - 0.05, 0, zh - 0.05), (i * p + 0.05, 0, zh - 0.05), (c[0], -0.045, c[1])]
                    k.mesh(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
            k.ink("grp", 0.8)
            for i in range(nx + 1):
                k.box(i * p - 0.025, i * p + 0.025, -0.045, 0.0, -0.02, H + 0.02)
            k.box(0, L, -0.045, 0.0, H / 2 - 0.025, H / 2 + 0.025)
    k.ink("grp", 0.9)
    k.box(-W / 2 - 0.06, W / 2 + 0.06, -D / 2 - 0.06, D / 2 + 0.06, z0 + H, z0 + H + 0.05, bev=0.012)
    k.box(0.5, 1.05, -0.3, 0.25, z0 + H + 0.05, z0 + H + 0.30, bev=0.02)
    k.ink("greypvc")
    k.tube([(-W / 2, 0.3, z0 + H - 0.15), (-W / 2 - 0.22, 0.3, z0 + H - 0.15), (-W / 2 - 0.22, 0.3, 0.25)], 0.03, 8)
    k.ink("foam")
    k.tube([(W / 2, 0.2, z0 + 0.12), (W / 2 + 0.25, 0.2, z0 + 0.12), (W / 2 + 0.25, 0.2, 0.0)], 0.045, 8)
    k.tube([(W / 2 + 0.25, -0.1, 0.0), (W / 2 + 0.25, -0.1, z0 + H + 0.18), (1.05, -0.1, z0 + H + 0.18)], 0.028, 8)
    k.ink("galv")
    for x in (-0.75, -0.35):
        k.tube([(x, -D / 2 - 0.35, 0.0), (x, -D / 2 - 0.08, z0 + H + 0.05), (x, -D / 2 + 0.1, z0 + H + 0.75)], 0.018, 6)
    for i in range(6):
        t = (i + 0.7) / 6.2
        y = -D / 2 - 0.35 + 0.27 * t
        k.tube([(-0.75, y, (z0 + H + 0.05) * t), (-0.35, y, (z0 + H + 0.05) * t)], 0.012, 6)
    k.ink("moss")
    k.blob((-0.9, 0.5, z0 + H + 0.055), (0.4, 0.22, 0.03), 8, 4, 0.3, 3)
    return k


def mast(seed=16):
    """A telephone mast on a roof: a braced pole with three panel aerials, two dishes, cabinets on a grillage, a cable tray."""
    k = Kit("SM_Roof_Mast", seed, ao=0.9)
    k.ink("galv", 0.95)
    for a in range(3):
        t = math.radians(90 + 120 * a)
        x, y = 1.25 * math.cos(t), 1.25 * math.sin(t)
        k.tube([(x, y, 0.1), (0, 0, 3.4)], 0.038, 8)
        k.tube([(x * 0.62, y * 0.62, 1.35), (0, 0, 1.35)], 0.025, 6)
        t2 = math.radians(90 + 120 * (a + 1))
        k.tube([(x, y, 0.15), (1.25 * math.cos(t2), 1.25 * math.sin(t2), 0.15)], 0.03, 6)
        k.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0.06, 0.10)
        k.ink("concrete", 0.85)
        k.box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, -0.004, 0.06, bev=0.01)
        k.ink("galv", 0.95)
    k.tube([(0, 0, 0.1), (0, 0, 6.3)], 0.057, 12)
    k.tube([(0, 0, 6.3), (0, 0, 7.3)], 0.012, 6)
    for a in range(3):
        with k.at(0, 0, 0, rz=30 + 120 * a):
            k.ink("galv", 0.9)
            for z in (4.35, 5.95):
                k.box(0.0, 0.34, -0.025, 0.025, z - 0.03, z + 0.03)
            k.ink("white", 0.9)
            with k.at(0.42, 0, 5.15, ry=3):
                k.box(-0.06, 0.06, -0.14, 0.14, -1.0, 1.0, bev=0.025)
            k.ink("cable")
            for j in (-0.05, 0.0, 0.05):
                k.tube([(0.42, j, 4.14), (0.40, j, 3.95), (0.12, j, 3.7), (0.062, j * 0.6, 3.4), (0.062, j * 0.6, 0.6)], 0.011, 5)
            k.ink("galv", 0.8)
            k.box(0.05, 0.16, -0.11, 0.11, 3.72, 4.06, bev=0.01)
    for (z, rz, r) in ((3.25, 200, 0.30), (2.55, 65, 0.22)):
        with k.at(0, 0, z, rz=rz):
            k.ink("galv")
            k.tube([(0.05, 0, 0), (0.22, 0, 0)], 0.03, 6)
            k.ink("white")
            with k.at(0.22, 0, 0, ry=90):
                k.lathe([(0.03, 0.0), (r * 0.7, 0.05), (r, 0.12), (r, 0.22), (r * 0.98, 0.225), (0.0, 0.25)], 20, caps=(True, False))
    with k.at(2.7, 0.2, 0):                                # the cabinets on their steel grillage, and the tray to the mast
        k.ink("steel", 1.2)
        for y in (-0.45, 0.45):
            k.box(-1.25, 1.25, y - 0.05, y + 0.05, 0.12, 0.26)
        feet(k, (-1.05, 0.0, 1.05), -0.62, 0.62, 0.12)
        for (x0, x1, h, sd) in ((-1.15, -0.35, 1.75, 0.31), (-0.28, 0.42, 1.55, 0.33), (0.55, 1.1, 0.95, 0.74)):
            k.ink("unit", 0.85, seed=sd)
            k.box(x0, x1, -0.4, 0.4, 0.26, 0.26 + h, bev=0.015)
            k.box(x0 - 0.02, x1 + 0.02, -0.43, 0.43, 0.26 + h, 0.30 + h, bev=0.01)
            k.ink("dark")
            k.box(x0 + 0.08, x1 - 0.08, -0.404, -0.4, 0.26 + h * 0.62, 0.26 + h * 0.86)
            k.ink("unit", 0.7, seed=sd)
            k.louvres(x0 + 0.08, x1 - 0.08, 0.26 + h * 0.62, 0.26 + h * 0.86, -0.425, 6, 0.02)
            k.ink("black", 2)
            k.box(x1 - 0.12, x1 - 0.09, -0.43, -0.4, 0.26 + h * 0.4, 0.26 + h * 0.52, bev=0.006)
    k.ink("galv", 0.8)
    k.box(0.08, 1.6, 0.05, 0.25, 0.62, 0.63)
    for y in (0.05, 0.25):
        k.box(0.08, 1.6, y - 0.004, y + 0.004, 0.62, 0.70)
    for x in (0.5, 1.3):
        k.box(x - 0.015, x + 0.015, 0.135, 0.165, 0.0, 0.62)
    k.ink("cable")
    for j in range(6):
        k.tube([(0.08, 0.075 + j * 0.03, 0.645), (1.6, 0.075 + j * 0.03, 0.645)], 0.011, 5)
    return k


def cradle(seed=17):
    """A window cleaner's cradle: two davits on a rail behind the parapet, the platform hanging down the face on wires.
    Origin on the roof, the parapet's outer face at y = -1.35, its top at 1.2 (the office)."""
    k = Kit("SM_Roof_Cradle", seed, ao=0.8, ground=False)
    yo = -1.35
    k.ink("steel", 1.2)
    for y in (0.15, 0.95):
        k.box(-2.6, 2.6, y - 0.04, y + 0.04, 0.0, 0.10)
    for x in (-1.5, 1.5):
        k.ink("paint", 0.9, seed=0.93)
        k.box(x - 0.22, x + 0.22, -0.05, 1.15, 0.14, 0.34, bev=0.015)
        k.box(x - 0.07, x + 0.07, 0.25, 0.42, 0.34, 2.05, bev=0.01)
        k.box(x - 0.06, x + 0.06, yo - 0.62, 0.42, 1.93, 2.08, bev=0.01)
        k.tube([(x, 0.33, 0.9), (x, -0.45, 1.93)], 0.035, 6)
        k.ink("concrete", 0.9)
        for j in range(3):
            k.box(x - 0.2, x + 0.2, 0.58, 1.08, 0.34 + j * 0.10, 0.435 + j * 0.10, bev=0.008)
        k.ink("rubber")
        for y in (0.15, 0.95):
            k.cyl((x - 0.24, y, 0.14), (x + 0.24, y, 0.14), 0.05, n=10)
        k.ink("steel")
        k.cyl((x - 0.05, yo - 0.55, 1.93), (x + 0.05, yo - 0.55, 1.93), 0.09, n=12)
        k.ink("cable")
        for j in (-0.03, 0.03):
            k.tube([(x + j, yo - 0.55, 1.86), (x + j, yo - 0.55, -3.75)], 0.006, 4)
    y0, y1, z = yo - 0.87, yo - 0.27, -4.9                 # the platform
    k.ink("alu", 0.8)
    k.box(-1.95, 1.95, y0, y1, z, z + 0.05)
    k.ink("paint", 1.0, seed=0.93)
    for (yy, h) in ((y0, 1.05), (y1, 0.72)):
        for zz in (0.35, h):
            k.tube([(-1.95, yy, z + zz), (1.95, yy, z + zz)], 0.02, 6)
        for i in range(6):
            x = -1.95 + 3.9 * i / 5
            k.tube([(x, yy, z), (x, yy, z + h)], 0.018, 6)
        k.box(-1.95, 1.95, yy - 0.008, yy + 0.008, z, z + 0.17)
    for x in (-1.95, 1.95):
        for zz in (0.35, 1.05):
            k.tube([(x, y0, z + zz), (x, y1, z + zz)], 0.02, 6)
    k.ink("black", 2)
    for x in (-1.5, 1.5):
        k.box(x - 0.12, x + 0.12, yo - 0.67, yo - 0.43, z + 0.75, z + 1.15, bev=0.02)
    k.ink("plastic")
    k.cyl((0.4, yo - 0.5, z + 0.05), (0.4, yo - 0.5, z + 0.33), 0.12, 0.145, n=14)
    k.ink("cable")
    k.tube([(1.5, yo - 0.4, z + 1.1), (1.62, yo - 0.2, z + 2.4), (1.6, yo - 0.05, -0.2), (1.62, yo - 0.02, 1.24), (1.65, yo + 0.35, 1.24), (1.7, -0.75, 0.05), (1.4, -0.3, 0.02)], 0.011, 5)
    return k


def sign_frame(seed=18):
    """The bare lattice of a rooftop sign, its letters long gone: 9 m along X, 3.4 m high, braced back, a few lamps left."""
    k = Kit("SM_Roof_SignFrame", seed, ao=0.6)
    H, L = 3.4, 9.0
    for i in range(6):
        x = -L / 2 + L * i / 5
        k.ink("rust", k.rng.uniform(0.7, 1.3))
        k.box(x - 0.04, x + 0.04, -0.03, 0.03, 0.0, H)
        k.tube([(x, 0.0, H * 0.82), (x, 1.6, 0.05)], 0.028, 5)
        k.tube([(x, 0.0, H * 0.42), (x, 0.82, 1.42)], 0.018, 4)
        k.box(x - 0.12, x + 0.12, -0.12, 0.12, 0.0, 0.02)
        k.box(x - 0.12, x + 0.12, 1.48, 1.72, 0.0, 0.02)
        k.ink("concrete", 0.8)
        k.box(x - 0.2, x + 0.2, 1.4, 1.8, -0.004, 0.10, bev=0.01) if i % 2 == 0 else None
    k.ink("rust", 0.9)
    for z in (0.55, 1.5, 2.45, H - 0.03):
        k.box(-L / 2 - 0.15, L / 2 + 0.15, -0.06, -0.02, z - 0.03, z + 0.03)
    for i in range(5):
        x0, x1 = -L / 2 + L * i / 5, -L / 2 + L * (i + 1) / 5
        if i != 3:
            k.tube([(x0, 0.02, 0.55), (x1, 0.02, 2.45)], 0.012, 4)
        if i != 1:
            k.tube([(x1, 0.02, 0.55), (x0, 0.02, 2.45)], 0.012, 4)
    k.ink("paint", 0.7, seed=0.13)                         # two panels nobody took down, one hanging by a corner
    k.box(-L / 2 + 0.05, -L / 2 + 1.6, -0.085, -0.06, 0.6, 2.4)
    with k.at(1.9, -0.075, 2.42, ry=11):
        k.box(0.0, 1.45, -0.012, 0.012, -1.75, 0.0)
    for x in (-3.2, -0.6, 2.2, 3.9):
        k.ink("steel")
        k.tube([(x, -0.03, 0.55), (x, -0.75, 0.35), (x, -0.85, 0.42)], 0.015, 5)
        k.ink("black", 2)
        with k.at(x, -0.86, 0.46, rx=35):
            k.lathe([(0.03, -0.12), (0.06, -0.08), (0.11, 0.08), (0.10, 0.08), (0.05, -0.06), (0.0, -0.065)], 10, caps=(True, False))
    k.ink("cable")
    k.cable((-3.2, -0.02, 0.58), (-0.6, -0.02, 0.58), 0.12, 0.007)
    k.cable((-0.6, -0.02, 0.58), (2.2, -0.02, 0.58), 0.2, 0.007)
    return k


def spikes(seed=19):
    """1.2 m of pigeon spikes along X."""
    k = Kit("SM_Roof_Spikes", seed, ao=0.1, ground=False)
    k.ink("greypvc", 1.6)
    for j in range(3):
        k.box(-0.6 + j * 0.4 + 0.01, -0.21 + j * 0.4, -0.022, 0.022, 0.0, 0.006)
    k.ink("alu")
    for i in range(48):
        if k.rng.random() < 0.05:
            continue
        x = -0.58 + 1.16 * i / 47
        a = (-0.055, -0.015, 0.02, 0.06)[i % 4] + k.rng.uniform(-0.008, 0.008)
        k.tube([(x, 0, 0.004), (x + k.rng.uniform(-0.006, 0.006), a, 0.108)], 0.0011, 3, caps=False)
    return k


def hangout(seed=20):
    """Where somebody comes up to smoke: a broken plastic chair, a crate, cans and bottles, a tin of cigarette ends."""
    k = Kit("SM_Roof_Hangout", seed, ao=0.4)
    k.ink("plastic", seed=0.0)
    with k.at(0, 0, 0, rz=18, rx=0):
        def seat(u, v):
            x, y = (u - 0.5) * 0.44, (v - 0.5) * 0.44
            return (x, y, 0.40 + 0.03 * (abs(u - 0.5) * 2) ** 2 + 0.012 * v)
        k.grid(seat, 8, 8, 0.008)
        def back(u, v):
            x = (u - 0.5) * (0.44 - 0.06 * v)
            return (x, 0.21 + 0.10 * v + 0.03 * (1 - (abs(u - 0.5) * 2) ** 2), 0.43 + 0.40 * v - 0.06 * (abs(u - 0.5) * 2) ** 2 * v)
        k.grid(back, 8, 7, 0.008)
        for (x, y, dx, dy, L) in ((-0.2, -0.2, -0.05, -0.05, 0.40), (0.2, -0.2, 0.05, -0.05, 0.40), (-0.19, 0.2, -0.05, 0.08, 0.40), (0.19, 0.2, 0.16, 0.14, 0.33)):
            k.tube([(x, y, 0.41), (x + dx, y + dy, 0.41 - L)], 0.019, 6)
        for s in (-1, 1):
            k.tube([(s * 0.21, 0.28, 0.66), (s * 0.27, 0.12, 0.665), (s * 0.27, -0.16, 0.655), (s * 0.23, -0.2, 0.60), (s * 0.21, -0.2, 0.42)], 0.017, 6)
    k.ink("plastic", 0.7, seed=0.45)                       # an upturned bottle crate for a table
    with k.at(0.62, -0.18, 0, rz=-12):
        for i in range(4):
            k.box(-0.18, 0.18, -0.14, 0.14, i * 0.07, i * 0.07 + 0.025)
        for sx in (-0.17, 0.17):
            for sy in (-0.13, 0.13):
                k.box(sx - 0.015, sx + 0.015, sy - 0.015, sy + 0.015, 0.0, 0.25)
        k.box(-0.18, 0.18, -0.14, 0.14, 0.24, 0.26, bev=0.006)
    k.ink("rust", 1.5)
    k.cyl((0.58, -0.14, 0.26), (0.58, -0.14, 0.36), 0.05, n=12)
    k.ink("black", 1.5)
    k.cyl((0.58, -0.14, 0.355), (0.58, -0.14, 0.362), 0.046, n=12)
    for (x, y, rz, lie, c) in ((0.70, -0.24, 0, False, (0.05, 0.10, 0.04)), (-0.45, -0.35, 40, True, (0.08, 0.045, 0.015)), (0.95, 0.25, 110, True, (0.05, 0.10, 0.04)), (-0.3, 0.5, 200, True, (0.35, 0.38, 0.36))):
        k.ink("glass", seed=0.5)
        k.cur = (k.cur[0], c, 0.12, 0.0, 0, 0.0)
        with k.at(x, y, 0.26 if not lie else 0.036, rz=rz, rx=0 if not lie else 90):
            k.lathe([(0.034, 0.0), (0.036, 0.01), (0.036, 0.15), (0.016, 0.20), (0.014, 0.25), (0.016, 0.255)], 12)
    k.ink("alu")
    for (x, y, rz) in ((0.4, -0.55, 15), (0.52, -0.62, 100), (-0.15, -0.62, 60)):
        with k.at(x, y, 0.033, rz=rz, rx=90):
            k.lathe([(0.026, 0.0), (0.033, 0.008), (0.033, 0.105), (0.027, 0.115)], 12)
    return k


def roof_junk(seed=21):
    """What roofers leave: half a roll of felt, offcuts, a gas bottle, a bucket, a broom, a coil of cable, bricks."""
    k = Kit("SM_Roof_Leftovers", seed, ao=0.4)
    k.ink("feltgreen", 0.8)
    with k.at(0, 0, 0.13, rz=20):
        k.cyl((-0.5, 0, 0), (0.5, 0, 0), 0.13, n=18)
        k.ink("felt")
        k.cyl((-0.503, 0, 0), (0.503, 0, 0), 0.10, n=14)
        k.ink("feltgreen", 0.8)
        k.plate([(-0.5, 0.0, -0.125), (0.5, 0.0, -0.125), (0.5, 0.75, -0.122), (-0.5, 0.62, -0.122)], 0.005)
    k.ink("felt", 1.2)
    for (x, y, rz, w, d) in ((0.9, 0.6, 35, 0.5, 0.3), (-0.8, 0.5, -20, 0.35, 0.6), (0.75, -0.55, 70, 0.7, 0.18)):
        with k.at(x, y, 0.004, rz=rz):
            k.grid(lambda u, v: ((u - 0.5) * w, (v - 0.5) * d, 0.005 + 0.05 * (u ** 4) + 0.02 * v * v), 6, 4, 0.004)
    k.ink("paint", 0.8, seed=0.31)
    with k.at(-0.85, -0.35, 0, rz=0):
        k.lathe([(0.12, 0.0), (0.15, 0.03), (0.155, 0.08), (0.155, 0.42), (0.13, 0.50), (0.05, 0.53)], 18)
        k.ink("steel")
        k.lathe([(0.105, 0.50), (0.105, 0.60), (0.10, 0.60), (0.10, 0.50)], 14, caps=(False, False))
        k.cyl((0, 0, 0.53), (0, 0, 0.58), 0.02, n=8)
    k.ink("black", 2)
    with k.at(0.35, -0.55, 0):
        k.lathe([(0.12, 0.0), (0.15, 0.30), (0.158, 0.31), (0.145, 0.31), (0.115, 0.03)], 16, caps=(True, False))
        k.ink("bitumen")
        k.lathe([(0.13, 0.12), (0.0, 0.125)], 14, smooth=False, caps=(False, False))
    k.ink("oldwood", 1.3)
    k.tube([(-1.1, 0.95, 0.03), (0.4, 1.1, 0.03)], 0.013, 6)
    k.ink("terracotta", 0.8)
    for i in range(7):
        with k.at(1.25 + k.rng.uniform(-0.12, 0.12), -0.1 + i * 0.03, 0.065 * (i // 3), rz=k.rng.uniform(-40, 40)):
            k.box(-0.105, 0.105, -0.05, 0.05, 0.0, 0.064, bev=0.004)
    k.ink("cable")
    for j in range(5):
        r = 0.16 + 0.012 * (j % 3)
        k.tube([(-0.2 + r * math.cos(a * 0.4488), -0.75 + r * math.sin(a * 0.4488), 0.012 + 0.016 * j) for a in range(15)], 0.009, 5, caps=False)
    return k


def balls(seed=22):
    """Footballs and a tennis ball that never came back, a frisbee, wet leaves of paper, in the corner of a parapet."""
    k = Kit("SM_Roof_Balls", seed, ao=0.3)
    for i, (x, y, r) in enumerate(((0.0, 0.0, 0.11), (0.33, 0.07, 0.105), (0.2, -0.28, 0.033), (-0.4, 0.05, 0.033))):
        if r > 0.05:
            k.ink("white" if i == 0 else "plastic", 0.85)
        else:
            k.ink("plastic", 0.9, seed=0.2)
        prof = [(r * math.cos(b), r + r * math.sin(b)) for b in [math.radians(-90 + 15 * q) for q in range(13)]]
        if i == 1:
            prof = [(p[0] * (1.0 if p[1] < r else 1.0 + 0.05), min(p[1], r * 1.35)) for p in prof]      # gone flat
        with k.at(x, y, 0):
            k.lathe([(max(p[0], 0.0005), p[1]) for p in prof], 16, caps=(False, False))
    k.ink("plastic", seed=0.6)
    with k.at(-0.18, -0.35, 0.01, rx=4):
        k.lathe([(0.0, 0.022), (0.122, 0.016), (0.129, 0.0), (0.133, 0.0), (0.128, 0.018), (0.11, 0.027), (0.0, 0.028)], 20, caps=(False, False))
    return k


def walkway(seed=23):
    """Paving slabs laid on the felt as a path to the plant, 2.5 m along X."""
    k = Kit("SM_Roof_Walkway", seed, ao=0.2)
    for i in range(4):
        k.ink("concrete", k.rng.uniform(0.7, 1.05))
        with k.at(-0.93 + i * 0.62, k.rng.uniform(-0.025, 0.025), 0.004, rz=k.rng.uniform(-2.5, 2.5), rx=k.rng.uniform(-0.6, 0.6)):
            k.box(-0.30, 0.30, -0.30, 0.30, 0.0, 0.045, bev=0.006)
    return k


def cable_span(seed=24):
    """Cables strung 6 m along X between two short poles (scaled along X to fit)."""
    k = Kit("SM_Roof_CableSpan", seed, ao=0.1, ground=False)
    k.ink("cable")
    k.cable((-3, 0, 2.2), (3, 0, 2.15), 0.28, 0.008, 14, 5)
    k.cable((-3, 0.02, 2.1), (3, -0.02, 2.17), 0.36, 0.006, 14, 4)
    k.cable((-3, -0.02, 2.24), (3, 0.03, 2.05), 0.20, 0.005, 14, 4)
    for x in (-3, 3):
        k.ink("galv", 0.8)
        k.tube([(x, 0, 0.0), (x, 0, 2.35)], 0.021, 7)
        k.tube([(x, 0, 1.5), (x + (0.5 if x < 0 else -0.5) * -1, 0.3, 0.02)], 0.005, 4)
        k.ink("concrete", 0.8)
        k.box(x - 0.17, x + 0.17, -0.17, 0.17, -0.004, 0.10, bev=0.01)
        k.ink("black", 1.5)
        k.box(x - 0.03, x + 0.03, -0.05, 0.05, 2.02, 2.28)
    return k


def aerials(seed=25):
    """A shared pole: two television aerials on different bearings, a dish, their cables."""
    k = Kit("SM_Roof_Aerials", seed, ao=0.3)
    k.ink("concrete", 0.85)
    k.box(-0.28, 0.28, -0.28, 0.28, -0.004, 0.11, bev=0.012)
    k.ink("galv", 0.85)
    k.tube([(0, 0, 0.05), (0, 0, 3.1)], 0.024, 8)
    for a in (0.5, 2.6, 4.7):
        k.tube([(0, 0, 2.0), (0.85 * math.cos(a), 0.85 * math.sin(a), 0.01)], 0.004, 4)
    for (z, rz, L) in ((2.95, -140, 1.6), (2.4, -128, 1.1)):
        with k.at(0, 0, z, rz=rz):
            yagi(k, L)
    with k.at(0, 0, 1.45, rz=-55):
        k.ink("galv")
        k.tube([(0.02, 0, 0), (0.16, 0, 0)], 0.018, 6)
        k.ink("greypvc", 1.4)
        with k.at(0.18, 0, 0, ry=66):
            k.lathe([(0.02, 0.0), (0.18, 0.03), (0.30, 0.085), (0.298, 0.09), (0.17, 0.04), (0.0, 0.012)], 22, caps=(True, False))
            k.ink("steel")
            k.tube([(-0.28, 0, 0.08), (-0.14, 0, 0.36)], 0.009, 5)
            k.cyl((-0.15, 0, 0.33), (-0.06, 0, 0.30), 0.025, n=10)
    k.ink("cable")
    k.tube([(0.03, 0.0, 2.9), (0.03, 0.01, 0.13), (0.22, 0.2, 0.12), (0.3, 0.32, 0.01), (0.8, 0.9, 0.01), (1.3, 1.1, 0.01)], 0.006, 4)
    k.tube([(-0.03, 0.0, 2.35), (-0.03, 0.015, 0.13), (0.1, 0.27, 0.12), (0.2, 0.36, 0.01), (0.7, 0.98, 0.01), (1.3, 1.16, 0.01)], 0.006, 4)
    return k


def vent_pipe(seed=26):
    k = Kit("SM_Roof_VentPipe", seed, ao=0.3)
    k.ink("lead")
    k.lathe([(0.20, 0.0), (0.195, 0.008), (0.075, 0.03), (0.068, 0.16), (0.055, 0.165)], 16, caps=(False, False))
    k.ink("greypvc", 0.9)
    k.tube([(0, 0, 0.0), (0.0, 0.0, 0.62)], 0.055, 12)
    k.cyl((0, 0, 0.20), (0, 0, 0.27), 0.066, n=12)
    k.ink("black", 2)
    for a in range(6):
        t = a * math.pi / 3
        k.tube([(0.05 * math.cos(t), 0.05 * math.sin(t), 0.60), (0.045 * math.cos(t), 0.045 * math.sin(t), 0.70), (0, 0, 0.74)], 0.003, 4)
    k.ink("dark")
    k.cyl((0, 0, 0.61), (0, 0, 0.623), 0.048, n=10)
    return k


def goose(seed=27):
    k = Kit("SM_Roof_Gooseneck", seed, ao=0.3)
    gooseneck(k, 0, 0, 0.42, 0.06, 0.18)
    k.ink("cable")
    for j in range(3):
        k.tube([(-0.02 + 0.02 * j, -0.18, 0.36), (-0.03 + 0.03 * j, -0.2, 0.18), (-0.04 + 0.05 * j, -0.3, 0.012), (0.1 + 0.05 * j, -0.75, 0.012), (0.5 + 0.03 * j, -1.05 - 0.05 * j, 0.012)], 0.007, 4)
    return k


def skin():
    """A felt surface for Halloran Court's own roof, 18.2 x 12.2 m (the kit's floor slabs lie bare there)."""
    k = Kit("SM_Roof_SkinCourt", 1, ground=False)
    k.ink("felt", mat=lib.FELT)
    k.mesh([(-9.05, 0.25, 0.0), (9.05, 0.25, 0.0), (9.05, 12.35, 0.0), (-9.05, 12.35, 0.0)], [(0, 1, 2, 3)])
    k2 = 9.05
    for (a, b, c, d) in ((k2, 0.25, -k2, 0.25), (-k2, 12.35, k2, 12.35), (-k2, 0.25, -k2, 12.35), (k2, 12.35, k2, 0.25)):
        upstand(k, a, b, c, d, 0.0)
    return k


# ------------------------------------------------------------------ pitched roofs (parts named Slope* lie level, +Y up the slope)
def slate(k, x, y, z=0.006, rz=0.0, w=0.25, h=0.5, rx=0.0, ry=0.0, mul=None):
    k.ink("slate", mul or k.rng.uniform(0.75, 1.5), group="none")      # as the roof they lie on: plain blue-grey
    with k.at(x, y, z, rz=rz, rx=rx, ry=ry):
        a, b, c = w / 2, h / 2, 0.012 * k.rng.random()
        k.plate([(-a, -b + c, 0.006), (-a + 0.012 + c, -b, 0.006), (a, -b, 0.006), (a, b, 0.006), (-a, b, 0.006)], 0.006)


def slip(name, seed):
    """Three or four slates that have slid on broken nails, the dark gaps they left, one lying loose further down."""
    k = Kit(name, seed, ao=0.15)
    for i in range(4):
        x, y = (i - 1.5) * 0.31 + k.rng.uniform(-0.04, 0.04), k.rng.choice((-0.22, 0.0, 0.22))
        k.ink("dark", 1.5)
        k.mesh([(x - 0.125, y - 0.11, 0.004), (x + 0.125, y - 0.11, 0.004), (x + 0.125, y + 0.11, 0.004), (x - 0.125, y + 0.11, 0.004)], [(0, 1, 2, 3)])
        k.ink("oldwood", 0.8)
        k.box(x - 0.125, x + 0.125, y + 0.02, y + 0.05, 0.004, 0.007)
        if i != 2:
            slate(k, x + k.rng.uniform(-0.05, 0.05), y - k.rng.uniform(0.30, 0.42), 0.007, k.rng.uniform(-24, 24), rx=1.0)
    slate(k, k.rng.uniform(-0.5, 0.5), -1.1, 0.008, k.rng.uniform(30, 80), rx=0.5)
    slate(k, k.rng.uniform(-0.5, 0.5), -1.5, 0.008, k.rng.uniform(-60, -20), h=0.31)
    return k


def hole(seed=31):
    """A patch where the slates have gone: torn felt, battens, ragged courses round it, pieces caught lower down."""
    k = Kit("SM_Roof_SlopeHole", seed, ao=0.2)
    r = k.rng
    k.ink("dark", 1.6)
    n = 28
    k.mesh([(0.86 * math.cos(2 * math.pi * i / n), 0.72 * math.sin(2 * math.pi * i / n), 0.003) for i in range(n)], [tuple(range(n))])
    k.ink("bitumen", 1.6, rough=0.8)
    k.grid(lambda u, v: (-0.5 + 0.8 * u, -0.4 + 0.55 * v + 0.05 * math.sin(7 * u), 0.006 + 0.035 * v * v * abs(math.sin(5 * u))), 7, 5, 0.003)
    for j in range(7):
        y = -0.66 + 0.22 * j
        a = 0.88 * math.sqrt(max(0.05, 1 - (y / 0.74) ** 2))
        k.ink("oldwood", r.uniform(0.7, 1.2))
        if j == 3:                                        # one has snapped
            k.box(-a, -0.12, y - 0.014, y + 0.014, 0.003, 0.028)
            with k.at(0.06, y - 0.03, 0.012, rz=-12):
                k.box(0, a - 0.2, -0.014, 0.014, 0.0, 0.025)
        else:
            k.box(-a, a, y - 0.014, y + 0.014, 0.003, 0.028)
    for j in range(9):                                    # courses from the top down, each lying over the one below it
        for i in range(9):
            x, y = (i - 4) * 0.262 + (0.131 if j % 2 else 0.0), 0.88 - j * 0.22
            m = (x / 0.80) ** 2 + (y / 0.66) ** 2 + 0.25 * math.sin(5.1 * x + 2.0) * math.cos(4.3 * y)
            if not 0.80 < m < 1.75 or r.random() < 0.08:
                continue
            hang = m < 1.15 and r.random() < 0.45
            slate(k, x + r.uniform(-0.012, 0.012), y - (r.uniform(0.02, 0.10) if hang else 0.0), 0.012 + 0.0008 * (9 - j), r.uniform(-28, 28) if hang else r.uniform(-1.5, 1.5), rx=-1.4)
    for i in range(6):
        slate(k, r.uniform(-0.8, 0.8), r.uniform(-1.95, -1.25), 0.009, r.uniform(-90, 90), w=r.uniform(0.1, 0.25), h=r.uniform(0.12, 0.4))
    return k


def tarp(name="SM_Roof_SlopeTarp", seed=32, w=2.7, h=2.4):
    """A tarpaulin over a leak: creased, sagging between the battens nailed across it, a corner loose, rope to the eaves."""
    k = Kit(name, seed, ao=0.25)
    r = k.rng
    ph = [r.uniform(0, 6) for _ in range(4)]
    def f(u, v):
        x, y = (u - 0.5) * w, (v - 0.5) * h
        bat = min(abs(v - q) for q in (0.03, 0.36, 0.68, 0.97))
        puff = min(1.0, bat * 9)
        z = 0.012 + puff * (0.030 + 0.022 * math.sin(9 * u + ph[0] + 3 * v) + 0.016 * math.sin(17 * u + ph[1]) * math.sin(5 * v + ph[2]) + 0.012 * math.sin(4 * u + 11 * v))
        if u > 0.8 and v < 0.2:
            c = (u - 0.8) * 5 * (0.2 - v) * 5
            z += 0.28 * c
            y += 0.25 * c
        return (x + 0.03 * math.sin(6 * v + ph[3]), y + 0.02 * math.sin(7 * u), max(0.008, z))
    k.ink("tarp", seed=0.11)
    k.grid(f, 34, 26, 0.004)
    for q in (0.03, 0.36, 0.68, 0.97):
        k.ink("newwood", r.uniform(0.6, 1.0))
        with k.at(0, (q - 0.5) * h, 0.012, rz=r.uniform(-1.2, 1.2)):
            k.box(-w / 2 - r.uniform(0.02, 0.12), w / 2 * (1.0 if q > 0.1 else 0.62), -0.02, 0.02, 0.0, 0.028)
    k.ink("plastic", 0.8, seed=0.31)
    for x in (-w / 2 + 0.05, w / 2 - 0.5):
        k.tube([(x, -h / 2 + 0.04, 0.03), (x + 0.03, -h / 2 - 0.5, 0.012), (x - 0.02, -h / 2 - 1.0, 0.012)], 0.005, 4)
    return k


def skylight(name="SM_Roof_SlopeWindow", lit=False, seed=33):
    """A roof window 0.78 x 1.18 in its flashing."""
    k = Kit(name, seed, ao=0.15)
    k.ink("lead", 0.85)
    k.box(-0.56, 0.56, -0.80, 0.72, -0.004, 0.012)
    k.ink("steel", 0.8)
    for (a, b, c, d) in ((-0.42, 0.42, -0.62, -0.53), (-0.42, 0.42, 0.53, 0.62), (-0.42, -0.34, -0.53, 0.53), (0.34, 0.42, -0.53, 0.53)):
        k.box(a, b, c, d, 0.0, 0.085, bev=0.01)
    k.ink("lit" if lit else "glass")
    k.mesh([(-0.34, -0.53, 0.066), (0.34, -0.53, 0.066), (0.34, 0.53, 0.066), (-0.34, 0.53, 0.066)], [(0, 1, 2, 3)])
    k.ink("steel", 0.6)
    k.box(-0.44, 0.44, 0.60, 0.66, 0.0, 0.10, bev=0.012)
    return k


def slope_pipe(seed=34):
    """A soil vent through the slates, upright, with its lead slate on a 29 degree slope that falls towards -Y."""
    k = Kit("SM_Roof_SlopePipe", seed, ao=0.2, ground=False)
    k.ink("lead")
    k.plate([(-0.24, -0.3, -0.3 * TAN9 + 0.012), (0.24, -0.3, -0.3 * TAN9 + 0.012), (0.24, 0.24, 0.24 * TAN9 + 0.012), (-0.24, 0.24, 0.24 * TAN9 + 0.012)], 0.006)
    k.lathe([(0.10, -0.08), (0.072, 0.06), (0.066, 0.15), (0.055, 0.155)], 14, caps=(False, False))
    k.ink("greypvc", 0.9)
    k.tube([(0, 0, -0.1), (0, 0, 0.62)], 0.055, 12)
    k.ink("dark")
    k.cyl((0, 0, 0.61), (0, 0, 0.624), 0.047, n=10)
    return k


def slope_vent(seed=35):
    """Two slate vents and a boiler's flue terminal, on the slope."""
    k = Kit("SM_Roof_SlopeVents", seed, ao=0.15)
    for x in (-0.55, 0.55):
        k.ink("greypvc", 0.8)
        with k.at(x, 0, 0):
            k.mesh([(-0.13, -0.18, 0.004), (0.13, -0.18, 0.004), (0.13, 0.12, 0.004), (-0.13, 0.12, 0.004), (-0.12, -0.16, 0.075), (0.12, -0.16, 0.075)],
                   [(0, 1, 5, 4), (4, 5, 2, 3), (1, 2, 5), (3, 0, 4)])
            k.ink("dark")
            k.mesh([(-0.11, -0.183, 0.012), (0.11, -0.183, 0.012), (0.105, -0.165, 0.062), (-0.105, -0.165, 0.062)], [(0, 1, 2, 3)])
    return k


def dormer(name="SM_Roof_Dormer", w=2.7, seed=36, lit=False):
    """A box dormer from a loft conversion, for the 9 m terraces. Origin on the eaves line, +Y into the roof, level."""
    k = Kit(name, seed, ao=0.5, ground=False)
    yf, zt = 1.05, 2.12
    zf, yb = yf * TAN9, zt / TAN9
    k.ink("slate", 1.25)                                  # cheeks hung with slates, course by course
    for s in (-1, 1):
        z = zf + 0.02
        i = 0
        while z < zt - 0.02:
            z1 = min(zt, z + 0.2)
            ya, yc = yf, z / TAN9
            for q in range(int((yc - ya) / 0.26) + 1):
                a, b = ya + q * 0.26 + (0.13 if i % 2 else 0) - 0.13, ya + (q + 1) * 0.26 + (0.13 if i % 2 else 0) - 0.135
                a, b = max(ya, a), min(yc + 0.15, b)
                if b - a > 0.02:
                    k.ink("slate", k.rng.uniform(0.8, 1.5))
                    x = s * (w / 2)
                    k.box(x - 0.012 if s > 0 else x - 0.012 - 0.008, x + 0.012 + 0.008 if s > 0 else x + 0.012, a, b, z, z1 + 0.012)
            z, i = z1, i + 1
    k.ink("white", 0.85)                                  # the front: boarding, a wide window, corner boards
    k.box(-w / 2, w / 2, yf, yf + 0.05, zf - 0.02, zt)
    for x in (-w / 2, w / 2 - 0.10):
        k.box(x, x + 0.10, yf - 0.022, yf, zf, zt)
    k.box(-w / 2, w / 2, yf - 0.022, yf, zt - 0.14, zt)
    a, b, c, d = -w / 2 + 0.28, w / 2 - 0.28, zf + 0.42, zt - 0.22
    k.ink("lit" if lit else "glass")
    k.box(a, b, yf - 0.008, yf, c, d)
    k.ink("white")
    for (p, q, r, s) in ((a - 0.06, b + 0.06, c - 0.06, c), (a - 0.06, b + 0.06, d, d + 0.06), (a - 0.06, a, c, d), (b, b + 0.06, c, d), ((a + b) / 2 - 0.035, (a + b) / 2 + 0.035, c, d), (a, b, c + 0.62 * (d - c) - 0.02, c + 0.62 * (d - c) + 0.02)):
        k.box(p, q, yf - 0.045, yf, r, s)
    k.box(a - 0.1, b + 0.1, yf - 0.09, yf, c - 0.10, c - 0.06)
    k.ink("lead")                                         # apron under the window, soakers up the cheeks
    k.plate([(-w / 2 - 0.12, yf - 0.24, zf - 0.24 * TAN9 + 0.014), (w / 2 + 0.12, yf - 0.24, zf - 0.24 * TAN9 + 0.014), (w / 2 + 0.12, yf + 0.01, zf + 0.022), (-w / 2 - 0.12, yf + 0.01, zf + 0.022)], 0.006)
    k.box(-w / 2 - 0.02, w / 2 + 0.02, yf - 0.03, yf, zf, zf + 0.16)
    for s in (-1, 1):
        x = s * w / 2
        k.plate([(x - 0.16, yf - 0.05, zf - 0.05 * TAN9 + 0.014), (x + 0.16, yf - 0.05, zf - 0.05 * TAN9 + 0.014), (x + 0.16, yb, zt + 0.012), (x - 0.16, yb, zt + 0.012)], 0.005)
    k.ink("felt")                                         # its flat roof, with a kerb and a gutter
    with k.at(0, yf, zt, rx=1.2):
        k.box(-w / 2 - 0.10, w / 2 + 0.10, -0.12, yb - yf + 0.05, 0.0, 0.10)
        k.ink("lead")
        k.box(-w / 2 - 0.115, w / 2 + 0.115, -0.135, -0.12, -0.03, 0.105)
        for s in (-1, 1):
            k.box(s * (w / 2 + 0.10) - 0.012, s * (w / 2 + 0.10) + 0.012, -0.12, yb - yf + 0.05, -0.03, 0.115)
        k.ink("feltgreen")
        for i in range(3):
            k.box(-w / 2 - 0.09 + i * (w + 0.18) / 3, -w / 2 - 0.05 + i * (w + 0.18) / 3, -0.11, yb - yf, 0.10, 0.105)
    k.ink("greypvc")
    k.tube([(w / 2 - 0.05, yf - 0.16, zt - 0.02), (w / 2 - 0.05, yf - 0.05, zt - 0.2), (w / 2 - 0.05, yf - 0.06, zf + 0.1)], 0.03, 7)
    k.tube([(-w / 2 - 0.1, yf - 0.17, zt + 0.0), (w / 2 + 0.1, yf - 0.17, zt - 0.02)], 0.05, 8)
    return k


def stack_top(name, w, kinds, seed):
    """The head of a terrace's chimney stack; origin at the middle of the builder's flat stack top."""
    k = Kit(name, seed, ao=0.35, ground=False)
    pots(k, w, 1.6, 3, kinds, 0.45, fixed=True)
    if w < 0.5:                                            # an end stack: its breast stands a brick's joint proud of the gable (-X)
        k.brick()
        k.box(-w / 2 - 0.028, -w / 2 + 0.02, -0.828, 0.828, -1.93, -0.28)
        k.ink("rust", 0.6)                                 # and the wall is held by a tie, its cross on the outside
        for r in (35, 125):
            with k.at(-w / 2 - 0.03, 0.0, -1.35, rx=r):
                k.box(-0.022, 0.0, -0.028, 0.028, -0.27, 0.27, bev=0.006)
        k.cyl((-w / 2 - 0.075, 0.0, -1.35), (-w / 2 - 0.02, 0.0, -1.35), 0.03, n=8)
    return k


def stack_foot(name, w, cement, seed):
    """Where the stack comes through the ridge (origin on the ridge): stepped lead, or cement fillets that have cracked."""
    k = Kit(name, seed, ao=0.25, ground=False)
    a, L, t = w / 2, 0.8, TAN9
    for sy in (-1, 1):
        zb = -L * t
        if cement:
            k.ink("mortar", k.rng.uniform(0.75, 1.05))
            for s in (-1, 1):
                for q in range(4):
                    y0, y1 = 0.02 + q * 0.2, 0.02 + (q + 1) * 0.2 - k.rng.uniform(0.004, 0.02)
                    g = k.rng.uniform(0.07, 0.10)
                    if k.rng.random() < 0.10:
                        continue
                    P = [(s * a, sy * y0, -y0 * t + 0.0), (s * (a + g), sy * y0, -y0 * t + 0.008), (s * a, sy * y0, -y0 * t + g)]
                    Q = [(s * a, sy * y1, -y1 * t + 0.0), (s * (a + g), sy * y1, -y1 * t + 0.008), (s * a, sy * y1, -y1 * t + g)]
                    f = [(1, 4, 5, 2), (0, 2, 1), (3, 4, 5)] if s * sy > 0 else [(2, 5, 4, 1), (1, 2, 0), (5, 4, 3)]
                    k.mesh(P + Q, f)
            g = 0.10
            P = [(-a - 0.06, sy * L, zb + g), (a + 0.06, sy * L, zb + g), (a + 0.08, sy * (L + g), zb - g * t + 0.008), (-a - 0.08, sy * (L + g), zb - g * t + 0.008)]
            k.mesh(P, [(0, 1, 2, 3)] if sy > 0 else [(0, 3, 2, 1)])
        else:
            for s in (-1, 1):
                for q in range(6):                         # one step to each brick course
                    y0, y1 = q * L / 6, (q + 1) * L / 6 + 0.012
                    k.ink("lead", k.rng.uniform(0.8, 1.2))
                    x = s * (a + 0.006 + 0.002 * (q % 2))
                    p = [(x, sy * y0, -y0 * t - 0.03), (x, sy * y1, -y1 * t - 0.03), (x, sy * y1, -y0 * t + 0.115), (x, sy * y0, -y0 * t + 0.115)]
                    k.plate(p if s * sy > 0 else p[::-1], 0.004)
                k.ink("lead", 0.95)
                p = [(s * a, 0.0, 0.012), (s * a, sy * (L + 0.05), -(L + 0.05) * t + 0.014), (s * (a + 0.15), sy * (L + 0.05), -(L + 0.05) * t + 0.012), (s * (a + 0.15), 0.0, 0.010)]
                k.plate(p if s * sy < 0 else p[::-1], 0.004)
            k.ink("lead", 1.05)
            y = sy * (L + 0.006)
            p = [(-a - 0.01, y, zb - 0.02), (a + 0.01, y, zb - 0.02), (a + 0.01, y, zb + 0.15), (-a - 0.01, y, zb + 0.15)]
            k.plate(p if sy < 0 else p[::-1], 0.005)
            p = [(-a - 0.17, sy * L, zb + 0.016), (a + 0.17, sy * L, zb + 0.016), (a + 0.15, sy * (L + 0.17), zb - 0.17 * t + 0.012), (-a - 0.15, sy * (L + 0.17), zb - 0.17 * t + 0.012)]
            k.plate(p if sy > 0 else p[::-1], 0.004)
    return k


def ridge(name, L, kind, seed, sag=0.03):
    """The ridge tiles of one house, between its stacks: bedded in mortar, sagging in the middle, one slipped or lost."""
    k = Kit(name, seed, ao=0.2, ground=False)
    n = round(L / 0.45)
    p = L / n
    t = TAN9
    lost = k.rng.randrange(n) if kind != "crest" else -1
    k.ink("mortar", 0.85)
    k.extrude([(-0.13, -0.13 * t - 0.01), (0.13, -0.13 * t - 0.01), (0.12, -0.12 * t + 0.022), (0.0, 0.025), (-0.12, -0.12 * t + 0.022)], (-L / 2, 0, -sag * 0.4), (L / 2, 0, -sag * 0.4))
    for i in range(n):
        x = -L / 2 + (i + 0.5) * p
        z = -sag * math.sin(math.pi * (x / L + 0.5)) + k.rng.uniform(-0.003, 0.003)
        if i == lost and k.rng.random() < 0.55:
            continue
        k.ink("terracotta" if kind != "angle" else "slate", k.rng.uniform(0.7, 1.15) if kind != "angle" else k.rng.uniform(1.0, 1.6))
        with k.at(x, 0, z, rz=k.rng.uniform(-1.3, 1.3), ry=-math.degrees(sag * math.pi / L * math.cos(math.pi * (x / L + 0.5))) + k.rng.uniform(-0.5, 0.5), rx=k.rng.uniform(-1.5, 1.5)):
            h = p / 2 - 0.005
            if kind == "round":
                out = [(0.135 * math.cos(math.pi * q / 8), 0.135 * math.sin(math.pi * q / 8) - 0.052) for q in range(9)]
                inn = [(0.118 * math.cos(math.pi * q / 8), 0.118 * math.sin(math.pi * q / 8) - 0.052) for q in range(8, -1, -1)]
                k.extrude(out + inn, (-h, 0, 0), (h, 0, 0))
            else:
                w = 0.185
                prof = [(w, -w * t - 0.006), (w - 0.006, -w * t + 0.012), (0.03, 0.022), (0.026, 0.045), (0.0, 0.056), (-0.026, 0.045), (-0.03, 0.022), (-w + 0.006, -w * t + 0.012), (-w, -w * t - 0.006), (0.0, 0.004)]
                k.extrude(prof, (-h, 0, 0), (h, 0, 0))
                if kind == "crest":
                    for q in (-0.12, 0.0, 0.12):
                        with k.at(q, 0, 0.05, rx=90):
                            k.cyl((0, 0.05, -0.011), (0, 0.05, 0.011), 0.05, n=12)
    return k


def party_wall(seed=39):
    """A party wall carried up through the slates, from the eaves to the stack: brick, a kneeler, coping stones, flashing."""
    k = Kit("SM_Roof_SlopeParty", seed, ao=0.3)
    L = 4.23
    k.brick()
    k.box(-0.115, 0.115, -0.04, L, -0.05, 0.24)
    k.ink("lead", 0.9)
    for s in (-1, 1):
        k.box(s * 0.115 - 0.008, s * 0.115 + 0.008, 0.0, L, 0.0, 0.13)
        k.box(min(s * 0.115, s * 0.26), max(s * 0.115, s * 0.26), 0.0, L, -0.004, 0.010)
    coping(k, 0, 0.05, 0, L, 0.33, 0.24, t=0.055, piece=0.62, loose=0.7)
    k.ink("stone", 0.9)
    k.box(-0.175, 0.175, -0.24, 0.06, -0.16, 0.31, bev=0.018)
    return k


def solar(seed=40):
    """Eight panels on rails, two rows of four, on the slope."""
    k = Kit("SM_Roof_SlopeSolar", seed, ao=0.15)
    for y in (-1.35, -0.55, 0.55, 1.35):
        k.ink("alu", 0.8)
        k.box(-2.15, 2.15, y - 0.02, y + 0.02, 0.03, 0.07)
    for i in range(4):
        for j in range(2):
            x, y = (i - 1.5) * 1.03, (j - 0.5) * 1.70
            k.ink("black", 1.2, rough=0.35, metal=0.4)
            k.box(x - 0.50, x + 0.50, y - 0.83, y + 0.83, 0.07, 0.108)
            k.ink("glass", 0.8, seed=0.5)
            k.mesh([(x - 0.485, y - 0.815, 0.112), (x + 0.485, y - 0.815, 0.112), (x + 0.485, y + 0.815, 0.112), (x - 0.485, y + 0.815, 0.112)], [(0, 1, 2, 3)])
    return k


MESHES = {
    "SM_Roof_Set_ShopRow4": lambda: set_shops("ShopRow4", 4, 12.0, 10.0, 31),
    "SM_Roof_Set_ShopRow3": lambda: set_shops("ShopRow3", 3, 12.0, 13.0, 32),
    "SM_Roof_Set_ShopCorner": lambda: set_shops("ShopCorner", 2, 12.0, 10.0, 33),
    "SM_Roof_Set_Flats5": lambda: set_flats("Flats5", 10, 10.0, 15.0, 41),
    "SM_Roof_Set_Flats6": lambda: set_flats("Flats6", 6, 12.6, 18.0, 42),
    "SM_Roof_Set_Office8": set_office, "SM_Roof_Set_WarehouseFlat": set_warehouse, "SM_Roof_Set_Modern10": set_modern,
    "SM_Roof_SkinCourt": skin, "SM_Roof_MotorRoom": motor_room_alone,
    "SM_Roof_CondenserA": lambda: condenser("SM_Roof_CondenserA"),
    "SM_Roof_CondenserB": lambda: condenser("SM_Roof_CondenserB", twin=True),
    "SM_Roof_CondenserDead": lambda: condenser("SM_Roof_CondenserDead", dead=True),
    "SM_Roof_PipeRun": pipe_run, "SM_Roof_FlueWall10": lambda: flue_wall("SM_Roof_FlueWall10", 10.0, 0.8),
    "SM_Roof_FlueWall13": lambda: flue_wall("SM_Roof_FlueWall13", 13.0, 0.8), "SM_Roof_FlueDuct": flue_roof, "SM_Roof_FanCowl": mushroom_fan,
    "SM_Roof_Duct": duct_run, "SM_Roof_RooflightA": lambda: rooflight("SM_Roof_RooflightA"),
    "SM_Roof_RooflightLit": lambda: rooflight("SM_Roof_RooflightLit", lit=True),
    "SM_Roof_RooflightBroken": lambda: rooflight("SM_Roof_RooflightBroken", broken=True),
    "SM_Roof_Dome": lambda: dome("SM_Roof_Dome"), "SM_Roof_DomeLit": lambda: dome("SM_Roof_DomeLit", lit=True),
    "SM_Roof_Hatch": hatch, "SM_Roof_Rail": handrail, "SM_Roof_Tank": tank, "SM_Roof_Mast": mast, "SM_Roof_Cradle": cradle,
    "SM_Roof_SignFrame": sign_frame, "SM_Roof_Spikes": spikes, "SM_Roof_Hangout": hangout, "SM_Roof_Leftovers": roof_junk,
    "SM_Roof_Balls": balls, "SM_Roof_Walkway": walkway, "SM_Roof_CableSpan": cable_span, "SM_Roof_Aerials": aerials,
    "SM_Roof_VentPipe": vent_pipe, "SM_Roof_Gooseneck": goose,
    "SM_Roof_SlopeSlipA": lambda: slip("SM_Roof_SlopeSlipA", 51), "SM_Roof_SlopeSlipB": lambda: slip("SM_Roof_SlopeSlipB", 77),
    "SM_Roof_SlopeHole": hole, "SM_Roof_SlopeTarp": tarp, "SM_Roof_SlopeWindow": skylight,
    "SM_Roof_SlopeWindowLit": lambda: skylight("SM_Roof_SlopeWindowLit", lit=True), "SM_Roof_SlopePipe": slope_pipe, "SM_Roof_SlopeVents": slope_vent,
    "SM_Roof_DormerA": lambda: dormer("SM_Roof_DormerA"), "SM_Roof_DormerB": lambda: dormer("SM_Roof_DormerB", 3.7, 46),
    "SM_Roof_StackTopA": lambda: stack_top("SM_Roof_StackTopA", 0.72, "AAA", 61), "SM_Roof_StackTopB": lambda: stack_top("SM_Roof_StackTopB", 0.72, "BCB", 62),
    "SM_Roof_StackTopC": lambda: stack_top("SM_Roof_StackTopC", 0.72, "DAF", 63), "SM_Roof_StackTopD": lambda: stack_top("SM_Roof_StackTopD", 0.72, "EFE", 64),
    "SM_Roof_StackEndA": lambda: stack_top("SM_Roof_StackEndA", 0.36, "ABA", 65), "SM_Roof_StackEndB": lambda: stack_top("SM_Roof_StackEndB", 0.36, "CFE", 66),
    "SM_Roof_StackFootLead": lambda: stack_foot("SM_Roof_StackFootLead", 0.72, False, 67), "SM_Roof_StackFootCement": lambda: stack_foot("SM_Roof_StackFootCement", 0.72, True, 68),
    "SM_Roof_Ridge5Round": lambda: ridge("SM_Roof_Ridge5Round", 4.28, "round", 71), "SM_Roof_Ridge5Angle": lambda: ridge("SM_Roof_Ridge5Angle", 4.28, "angle", 72, 0.05),
    "SM_Roof_Ridge5Crest": lambda: ridge("SM_Roof_Ridge5Crest", 4.28, "crest", 73, 0.01), "SM_Roof_Ridge6Round": lambda: ridge("SM_Roof_Ridge6Round", 5.28, "round", 74, 0.04),
    "SM_Roof_Ridge6Angle": lambda: ridge("SM_Roof_Ridge6Angle", 5.28, "angle", 75, 0.02),
    "SM_Roof_SlopeParty": party_wall, "SM_Roof_SlopeSolar": solar,
}


def main(argv):
    names = [n for n in MESHES if not [a for a in argv if a != "export"] or any(a in n for a in argv if a != "export")]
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
        path = os.path.join(OUT, "roof_kit.json")
        old = json.load(open(path)) if os.path.exists(path) else {}
        old.update(info)
        with open(path, "w") as f:
            json.dump(old, f, indent=1)
    print("@@JSON@@" + json.dumps({"meshes": len(info), "tris": {n: v["tris"] for n, v in info.items()}}))
    return info


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
