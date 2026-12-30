# ==========================================================================
#  THE DROP  -  Ana Kowalczyk's kitchen at 2:13 that night, whole: the set for the cutscene "Low Bank, 2:14 a.m." (Blender 5.3)
#    The home kit's own pieces (blender/td_home_kit.py) stand where flat 2A has them after the fall, tidy again; what the kit lacks is made here: the room's
#    shell, a window with its sill and blind, a cupboard whose two doors are pieces of their own, a cooker hood, the lamp on a long cord, a radio clock, and
#    what stands on the table: a glass, a mug with a spoon, a plate with crumbs, a box of tablets, the paper, a bowl of fruit.
#
#      blender -b --factory-startup -P blender/td_kitchen_set.py -- build            export/cut/SM_Cut_*.fbx, TD_Cut_Kitchen.json, tex/T_Cut_*.png
#
#  Frame: metres, x east, y north, z up, the floor's top at 0, the room's middle at 0,0 (flat 2A's kitchen less (4.52, 5.95)). The window end (+y) sinks.
#  Unreal: x 100, y -100, z 100. unreal/Python/td_ue_kitchen_set.py imports it all and builds /Game/TheDrop/Maps/L_C_Kitchen.
# ==========================================================================
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_home_data as D  # noqa: E402
import td_home_kit as K  # noqa: E402
import td_home_lib as L  # noqa: E402
from td_home_lib import P, T, TAU, rotx, roty, rotz  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "cut")
X0, X1, Y0, Y1, H = -1.72, 1.72, -1.70, 1.70, 2.75
HALL = -3.45                                                               # the dark hall behind the open west side, where the wide camera stands
WIN = (-0.35, 0.95, 0.95, 2.12)                                            # the window's hole: x from, to, z from, to
SILL = WIN[2] + 0.012
TABLE = 0.75
NEW, HULLS = {}, {}


def piece(name, *hulls):
    def deco(fn):
        NEW[name] = fn
        HULLS[name] = list(hulls)
        return fn
    return deco


# ------------------------------------------------------------------ simple shapes for the physics: lists of points, each one a hull
def hbox(lo, hi):
    return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def hcyl(rings, n=14, at=(0.0, 0.0), turn=0.0):
    """rings: (radius, z) from below."""
    return [(at[0] + r * math.cos(TAU * i / n + turn), at[1] + r * math.sin(TAU * i / n + turn), z) for r, z in rings for i in range(n)]


def hball(r, c=(0, 0, 0), n=12):
    out = []
    for j in range(1, 7):
        a = math.pi * j / 7
        out += [(c[0] + r * math.sin(a) * math.cos(TAU * i / n + j * 0.26), c[1] + r * math.sin(a) * math.sin(TAU * i / n + j * 0.26), c[2] - r * math.cos(a)) for i in range(n)]
    return out + [(c[0], c[1], c[2] - r), (c[0], c[1], c[2] + r)]


# ------------------------------------------------------------------ the room
def slab(p, lo, hi, m, faces="xXyYzZ", fresh=0.62):
    """A box of wall, floor or ceiling in one of the flats' linings: UVs in metres, a clean surface (colour: r how fresh, g soot, b damp)."""
    bm = p.bm
    c = {}
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c[(i, j, k)] = bm.verts.new(((lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]))
    quads = {"x": ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)), "X": ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), "y": ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
             "Y": ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)), "z": ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)), "Z": ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))}
    si = p.slot(m)
    for f in faces:
        q = bm.faces.new([c[k] for k in quads[f]])
        q.normal_update()
        q.material_index, q.smooth = si, False
        for lp in q.loops:
            v = lp.vert.co
            lp[p.uv].uv = (v.y, v.z) if f in "xX" else (v.x, v.z) if f in "yY" else (v.x, v.y)
            lp[p.col] = (fresh, 0.03, 0.0, 1.0)


FULL = "xXyYzZ"
_floor = ((HALL - 0.1, Y0 - 0.1, -0.20), (X1 + 0.1, Y1 + 0.3, 0.0))
_ceil = ((HALL - 0.1, Y0 - 0.1, H), (X1 + 0.1, Y1 + 0.3, H + 0.20))
_east = ((X1, Y0 - 0.1, 0.0), (X1 + 0.1, Y1 + 0.3, H))
_south = ((HALL - 0.1, Y0 - 0.1, 0.0), (X1, Y0, H))
_north = [((HALL - 0.1, Y1, 0.0), (WIN[0], Y1 + 0.3, H)), ((WIN[1], Y1, 0.0), (X1, Y1 + 0.3, H)), ((WIN[0], Y1, 0.0), (WIN[1], Y1 + 0.3, WIN[2])), ((WIN[0], Y1, WIN[3]), (WIN[1], Y1 + 0.3, H))]
_west = ((HALL - 0.1, Y0, 0.0), (HALL, Y1, H))
_nibs = [((X0 - 0.1, Y1 - 0.10, 0.0), (X0, Y1, H)), ((X0 - 0.1, Y0, 0.0), (X0, Y0 + 0.24, H)), ((X0 - 0.1, Y0 + 0.24, 2.12), (X0, Y1 - 0.10, H))]


@piece("Floor", hbox(*_floor))
def _(p):
    slab(p, *_floor, "MF_Laminate")


@piece("Ceiling", hbox(*_ceil))
def _(p):
    slab(p, *_ceil, "MC_White")


@piece("Wall_East", hbox(*_east))
def _(p):
    slab(p, *_east, "MW_PaintWhite")


@piece("Wall_South", hbox(*_south))
def _(p):
    slab(p, *_south, "MW_PaintWhite")
    slab(p, (-0.70, Y0, 0.86), (X1, Y0 + 0.012, 1.425), "MW_TileMetro", "xXYzZ")


@piece("Wall_North", *[hbox(*b) for b in _north])
def _(p):
    for b in _north:
        slab(p, *b, "MW_PaintWhite")


@piece("Hall", hbox(*_west), *[hbox(*b) for b in _nibs])
def _(p):
    slab(p, *_west, "MW_PaintWhite")
    for b in _nibs:
        slab(p, *b, "MW_PaintWhite")


@piece("Skirting")
def _(p):
    h, t = 0.092, 0.014
    for lo, hi in (((X1 - t, 0.24, 0), (X1, Y1, h)), ((X0, Y1 - t, 0), (X1, Y1, h)), ((HALL, Y0, 0), (-0.72, Y0 + t, h)), ((HALL, Y1 - t, 0), (X0 - 0.1, Y1, h))):
        slab(p, lo, hi, "MW_Skirting", FULL, 0.8)


@piece("Window", hbox((WIN[0], Y1 + 0.17, WIN[2]), (WIN[1], Y1 + 0.24, WIN[3])), hbox((WIN[0] - 0.05, Y1 - 0.045, WIN[2] - 0.02), (WIN[1] + 0.05, Y1 + 0.19, SILL)))
def _(p):
    W, y = "MH_WoodWhite", Y1 + 0.20
    a, b, c, d = WIN
    f, t = 0.052, 0.058
    for x in (a + f / 2, b - f / 2, (a + b) / 2):
        p.box((x, y, (c + d) / 2), (f if x != (a + b) / 2 else 0.066, t, d - c), W, 0.004, 2)
    for z in (c + f / 2 + 0.012, d - f / 2):
        p.box(((a + b) / 2, y, z), (b - a, t, f), W, 0.004, 2)
    for i, (u, v) in enumerate(((a + f, (a + b) / 2 - 0.033), ((a + b) / 2 + 0.033, b - f))):         # two casements in it
        for x in (u + 0.021, v - 0.021):
            p.box((x, y - 0.012, (c + d) / 2), (0.040, 0.044, d - c - 2 * f - 0.016), W, 0.006, 2)
        for z in (c + f + 0.034, d - f - 0.022):
            p.box(((u + v) / 2, y - 0.012, z), (v - u - 0.004, 0.044, 0.042), W, 0.006, 2)
        hx = (v - 0.021) if i == 0 else (u + 0.021)
        p.box((hx, y - 0.040, 1.45), (0.020, 0.010, 0.060), "MH_Steel", 0.003, 2)
        p.tube([(hx, y - 0.044, 1.45), (hx, y - 0.066, 1.45), (hx, y - 0.070, 1.40), (hx, y - 0.070, 1.35)], 0.006, "MH_Steel", 8)
    p.box(((a + b) / 2, Y1 + 0.0725, SILL - 0.013), (b - a + 0.10, 0.235, 0.026), W, 0.007, 3)


@piece("Pane")
def _(p):
    a, b, c, d = WIN
    p.card(((a + b) / 2, Y1 + 0.196, (c + d) / 2), b - a - 0.06, d - c - 0.06, "M_Cut_Window", None, None, 0.004)


@piece("Blind")
def _(p):
    a, b, c, d = WIN
    drop = 0.30
    p.cyl((a + 0.02, Y1 + 0.075, d - 0.035), (b - 0.02, Y1 + 0.075, d - 0.035), 0.024, "MH_FabCream", 16)
    p.sheet(lambda u, v: (a + 0.035 + (b - a - 0.07) * u, Y1 + 0.052 - 0.004 * math.sin(v * 3.1) + 0.0015 * math.sin(u * 9 + v * 4), d - 0.03 - drop * v), 16, 6, "MH_FabCream", 0.0014, b - a - 0.07, drop)
    p.box(((a + b) / 2, Y1 + 0.052, d - 0.035 - drop), (b - a - 0.07, 0.010, 0.022), "MH_FabCream", 0.003, 2)
    p.tube([(b - 0.05, Y1 + 0.047, d - 0.05), (b - 0.05, Y1 + 0.045, d - 0.50), (b - 0.05, Y1 + 0.045, d - 0.72)], 0.0012, "MH_PlasticWhite", 5)


@piece("Hood", hbox((-0.275, -0.47, 0.0), (0.275, 0.0, 0.065)), hbox((-0.13, -0.26, 0.065), (0.13, 0.0, 1.10)))
def _(p):
    S = "MH_Steel"
    p.box((0, -0.235, 0.036), (0.55, 0.47, 0.058), S, 0.004, 2)
    p.box((0, -0.13, 0.58), (0.26, 0.26, 1.03), S, 0.003, 2)
    p.box((0, -0.25, 0.006), (0.47, 0.36, 0.006), "MH_PlasticBlack", 0.001)
    for i in range(13):
        p.box((0, -0.10 - i * 0.022, 0.002), (0.45, 0.010, 0.004), S, 0.001)
    for i in range(4):
        p.cyl((0.13 + i * 0.030, -0.470, 0.036), (0.13 + i * 0.030, -0.474, 0.036), 0.0075, "MH_PlasticBlack", 12)


@piece("HoodLens")
def _(p):
    p.box((0, 0, 0), (0.17, 0.042, 0.010), "M_Cut_GlowHood", 0.003, 2)


def _carcass(p, w=0.6, d=0.3, h=0.7):
    W = "MH_WoodWhite"
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.009), -d / 2, h / 2), (0.018, d, h), W, 0.001)
    for z in (0.009, 0.34, h - 0.009):
        p.box((0, -d / 2, z), (w - 0.036, d - 0.004, 0.018), W, 0.001)
    p.box((0, -0.004, h / 2), (w - 0.02, 0.006, h - 0.01), W, 0)


@piece("Cupboard", hbox((-0.3, -0.3, 0.0), (-0.282, 0.0, 0.7)), hbox((0.282, -0.3, 0.0), (0.3, 0.0, 0.7)), hbox((-0.282, -0.3, 0.0), (0.282, 0.0, 0.018)), hbox((-0.282, -0.3, 0.331), (0.282, 0.0, 0.349)),
       hbox((-0.282, -0.3, 0.682), (0.282, 0.0, 0.7)), hbox((-0.282, -0.010, 0.018), (0.282, 0.0, 0.682)))
def _(p):
    _carcass(p)


@piece("Door_L", hbox((0.002, -0.020, 0.003), (0.298, 0.0, 0.697)))
def _(p):
    K._front(p, 0.15, 0.35, 0.3, 0.7, "MH_KitchenGrey", d=0.0, side=1, panel=False)


@piece("Door_R", hbox((-0.298, -0.020, 0.003), (-0.002, 0.0, 0.697)))
def _(p):
    K._front(p, -0.15, 0.35, 0.3, 0.7, "MH_KitchenGrey", d=0.0, side=-1, panel=False)


@piece("Lamp")
def _(p, ln=0.985):
    # the green enamel lamp of the kit on a cord that brings it down over the table; its pivot is the hook in the ceiling
    K._cord(p, ln, 1.0)
    prof = [(0.03, 0.03), (0.035, 0.0), (0.055, -0.012), (0.08, -0.03), (0.115, -0.063), (0.145, -0.098), (0.168, -0.128), (0.177, -0.135), (0.180, -0.140)]
    p.lathe(prof[::-1], "MH_EnamelGreen", 56, T(0, 0, -ln))
    p.lathe([(0.180, -0.140), (0.176, -0.1405), (0.166, -0.131), (0.143, -0.101), (0.113, -0.066), (0.078, -0.034), (0.052, -0.016), (0.03, -0.010), (0.0, -0.010)][::-1], "M_Cut_ShadeIn", 56, T(0, 0, -ln))
    p.lathe([(0, 0.0), (0.013, 0.0), (0.0135, -0.020), (0.020, -0.036), (0.0285, -0.056), (0.030, -0.070), (0.027, -0.085), (0.018, -0.096), (0, -0.101)][::-1], "M_Cut_Bulb", 28, T(0, 0, -ln - 0.016))


# ------------------------------------------------------------------ on the table
GLASS = dict(ro=0.0345, ri=0.0322, h=0.108, base=0.0095, fill=0.0735)      # metres; the glass's material works these numbers out itself (td_ue_kitchen_set.py)


def _hull(p, m, grow=0.0, n=96):
    r, h, c = GLASS["ro"] + grow, GLASS["h"] + grow, 0.0016
    pr = [(0, -grow), (r - 0.0030, -grow), (r - 0.0009, 0.0009), (r, 0.0032)] + [(r, 0.0032 + (h - 0.0050) * i / 8) for i in range(1, 9)]
    pr += [(r - c * (1 - math.cos(a)), h - c + c * math.sin(a)) for a in (0.4, 0.9, 1.3, math.pi / 2)] + [(0, h)]
    p.lathe(pr, m, n)


@piece("Glass", hcyl([(0.0325, 0.0), (0.0345, 0.004), (0.0345, 0.108)], 16))
def _(p):
    _hull(p, "M_Cut_Glass")


@piece("GlassWater")
def _(p):
    _hull(p, "M_Cut_GlassWater", 0.00025)


@piece("Caustic")
def _(p):
    # the lamp's light through the glass, on the table: a flat card whose material multiplies what lies under it
    s = 0.18
    f = p.bm.faces.new([p.bm.verts.new((x * s / 2 - 0.020, y * s / 2 - 0.040, 0.0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    f.normal_update()
    f.material_index, f.smooth = p.slot("M_Cut_Caustic"), False
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[p.uv].uv = uv
        lp[p.col] = (1, 0, 0.5, 1)


@piece("Marks")
def _(p):
    # over the table's top: what use has left on it
    f = p.bm.faces.new([p.bm.verts.new((x * 0.34, y * 0.54, 0.0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    f.normal_update()
    f.material_index, f.smooth = p.slot("M_Cut_Marks"), False
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[p.uv].uv = uv
        lp[p.col] = (1, 0, 0.5, 1)


MUG = dict(r=0.0415, h=0.094, wall=0.0042, fill=0.080)


@piece("Mug", hcyl([(0.030, 0.0), (0.0385, 0.006), (0.0415, 0.014), (0.0415, 0.094)], 16), hbox((0.040, -0.007, 0.018), (0.074, 0.007, 0.078)))
def _(p):
    m, r, h, w = "M_Cut_MugGlaze", MUG["r"], MUG["h"], MUG["wall"]
    pr = [(0, 0.0035), (0.0270, 0.0035), (0.0285, 0.0), (0.0312, 0.0), (0.0350, 0.0022), (0.0392, 0.0066), (0.0410, 0.0125), (r, 0.020)] + [(r - 0.0004 * math.sin(math.pi * i / 6), 0.020 + (h - 0.0225) * i / 6) for i in range(1, 7)]
    pr += [(r - w / 2 - w / 2 * math.cos(a), h - 0.0025 + 0.0025 * math.sin(a)) for a in (0.5, 1.0, math.pi / 2, 2.1, 2.7)]
    pr += [(r - w, h - 0.006), (r - w, 0.020), (r - w - 0.002, 0.011), (r - w - 0.008, 0.0072), (0, 0.0066)]
    p.lathe(pr, m, 72)
    way = [(r - 0.0015, 0, 0.074), (r + 0.010, 0, 0.0765), (r + 0.022, 0, 0.0735), (r + 0.0305, 0, 0.0635), (r + 0.0325, 0, 0.0500), (r + 0.0290, 0, 0.0370), (r + 0.0180, 0, 0.0270), (r + 0.006, 0, 0.0225), (r - 0.0015, 0, 0.0215)]
    fine = []
    for i in range(len(way) - 1):
        a, b, c, d = (Vector(way[max(0, min(len(way) - 1, k))]) for k in (i - 1, i, i + 1, i + 2))
        fine += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (0, 0.25, 0.5, 0.75)]
    fine.append(Vector(way[-1]))
    p.tube(fine, 0.0056, m, 16, taper=lambda t: 1.0 + 0.55 * (abs(2 * t - 1) ** 6))
    # the spoon leans in it: handle over the rim, bowl under the tea
    a, b = Vector((-0.017, 0.010, 0.014)), Vector((0.0475, -0.0285, 0.128))
    d = (b - a).normalized()
    s = Vector((0, 0, 1)).cross(d).normalized()
    up = d.cross(s)
    n = 44
    rows = []
    for i in range(n + 1):
        t = i / n
        c = a.lerp(b, t) + up * (0.0030 * math.sin(math.pi * min(1.0, t * 1.6)) - 0.004 * max(0.0, t - 0.8) ** 1.4 * 6)
        hw = 0.0155 * math.sqrt(max(0.0, 1 - ((t - 0.13) / 0.135) ** 2)) if t < 0.23 else 0.0032 + 0.0030 * max(0.0, (t - 0.45) / 0.55) ** 1.5
        hw = max(hw, 0.0030)
        if t > 0.94:                                                       # its end is round
            hw *= math.sqrt(max(0.02, 1 - ((t - 0.94) / 0.062) ** 2))
        rows.append((c, hw, 0.0062 * max(0.0, 1 - ((t - 0.13) / 0.14) ** 2)))
    p.sheet(lambda u, v: rows[round(v * n)][0] + s * (2 * u - 1) * rows[round(v * n)][1] - up * rows[round(v * n)][2] * (1 - (2 * u - 1) ** 2), 10, n, "M_Cut_Steel", 0.0014, 0.03, 0.14)


@piece("Tea")
def _(p):
    r = MUG["r"] - MUG["wall"] + 0.0002
    p.lathe([(0, 0), (r * 0.25, 0), (r * 0.5, 0), (r * 0.75, 0), (r - 0.0022, 0.0), (r - 0.0012, 0.00025), (r - 0.0004, 0.0008), (r, 0.0016)][::-1], "M_Cut_Tea", 72)


@piece("Steam")
def _(p):
    # a card over the mug for what rises from the tea; its front to -Y, V upwards
    f = p.bm.faces.new([p.bm.verts.new((x, 0, z)) for x, z in ((-0.0425, 0), (0.0425, 0), (0.0425, 0.15), (-0.0425, 0.15))])
    f.normal_update()
    f.material_index, f.smooth = p.slot("M_Cut_Steam"), False
    for lp, uv in zip(f.loops, ((0, 0), (0.085, 0), (0.085, 0.15), (0, 0.15))):
        lp[p.uv].uv = uv
        lp[p.col] = (1, 0, 0.5, 1)


def _plate(p, n=64, m="MH_CeramicWhite"):
    p.lathe([(0, 0.0032), (0.062, 0.0032), (0.066, 0.0), (0.0705, 0.0), (0.075, 0.0030), (0.092, 0.0070), (0.112, 0.0135), (0.1265, 0.0190), (0.1290, 0.0208), (0.1285, 0.0222), (0.1255, 0.0222), (0.111, 0.0168), (0.091, 0.0103), (0.077, 0.0066), (0.064, 0.0058), (0, 0.0058)], m, n)


PLATE_HULL = hcyl([(0.070, 0.0), (0.105, 0.0040), (0.125, 0.0098)], 18)
PITCH = 0.0101                                                             # how far apart the plates of a stack are


@piece("Plate", PLATE_HULL)
def _(p):
    _plate(p, 48)


@piece("PlateCrumbs", PLATE_HULL)
def _(p):
    _plate(p)
    r = random.Random(5)
    for i in range(70):                                                    # toast it was
        a, q, s = r.uniform(0, TAU), abs(r.gauss(0, 0.038)), r.choice((0.0007, 0.0009, 0.0012, 0.0016, 0.0024)) * r.uniform(0.7, 1.3)
        x, y = 0.012 + q * math.cos(a), -0.006 + q * math.sin(a)
        if math.hypot(x, y) < 0.062:
            p.box((x, y, 0.0058 + s * 0.35), (s * r.uniform(0.8, 1.7), s, s * 0.8), "M_Cut_Crumb", s * 0.2, 1, mat=T(x, y, 0) @ rotz(r.uniform(0, 360)) @ T(-x, -y, 0))
    # a corner of crust
    p.box((-0.030, 0.022, 0.0132), (0.040, 0.013, 0.0145), "M_Cut_Crust", 0.005, 3, mat=T(-0.03, 0.022, 0) @ rotz(28) @ T(0.03, -0.022, 0))
    p.box((-0.027, 0.0165, 0.0118), (0.034, 0.010, 0.0110), "M_Cut_Crumb", 0.003, 2, mat=T(-0.03, 0.022, 0) @ rotz(28) @ T(0.03, -0.022, 0))
    # the knife across its rim
    k = T(0.030, 0.0, 0.0225) @ rotz(63) @ rotx(-1.4)
    p.sheet(lambda u, v: ((u - 0.5) * (0.017 if v > 0.52 else 0.011) * (1 - 0.75 * max(0.0, v - 0.9) * 10), -0.10 + 0.205 * v, 0.0013), 6, 28, "M_Cut_Steel", 0.0022, 0.02, 0.2, mat=k)


@piece("Medicine", hbox((-0.055, -0.0285, 0.0), (0.055, 0.0285, 0.024)))
def _(p):
    # a box of tablets, one flap open, the strip half out of it
    w, d, h = 0.108, 0.056, 0.0235
    m = "M_Cut_Print"
    cells = {"top": (0.02, 0.76, 0.46, 0.23), "front": (0.02, 0.655, 0.46, 0.095), "end": (0.02, 0.55, 0.23, 0.095)}

    def face(pts, cell):
        f = p.bm.faces.new([p.bm.verts.new(q) for q in pts])
        f.normal_update()
        f.material_index, f.smooth = p.slot(m), False
        u, v, a, b = cell
        for lp, (s, t) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[p.uv].uv = (u + a * s, v + b * t)
            lp[p.col] = (1, 0, 0.5, 1)
    a, b = w / 2, d / 2
    face([(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], cells["top"])
    face([(-a, b, 0), (a, b, 0), (a, -b, 0), (-a, -b, 0)], cells["top"])
    face([(-a, -b, 0), (a, -b, 0), (a, -b, h), (-a, -b, h)], cells["front"])
    face([(a, b, 0), (-a, b, 0), (-a, b, h), (a, b, h)], cells["front"])
    face([(-a, b, 0), (-a, -b, 0), (-a, -b, h), (-a, b, h)], cells["end"])
    p.sheet(lambda u, v: (a + 0.021 * u, -b + d * v, h - 0.0004 + 0.010 * math.sin(u * 1.9) ** 1.3), 6, 1, "M_Cut_Card", 0.0004, 0.02, d)
    p.box((a - 0.001, 0, h / 2), (0.0006, d - 0.001, h - 0.001), "MH_PlasticBlack", 0)                                  # the dark inside


def _strip(p, mat, gone):
    """A strip of tablets, foil side down."""
    p.box((0, 0, 0.0004), (0.092, 0.040, 0.0008), "MH_Alu", 0.0003, 1, mat=mat)
    for i in range(5):
        for j in range(2):
            at = mat @ T(-0.0350 + i * 0.0175, -0.0098 + 0.0196 * j, 0.0008)
            if (i, j) in gone:                                             # pressed out: the blister is dented, a hole in the foil shows dark
                p.lathe([(0.0066, 0.0), (0.0062, 0.0014), (0.0048, 0.0022), (0.0030, 0.0010), (0, 0.0006)], "M_Cut_Blister", 22, at)
                p.lathe([(0.0040, 0.00095), (0, 0.00100)], "MH_PlasticBlack", 14, at)
            else:
                p.lathe([(0.0068, 0.0), (0.0066, 0.0024), (0.0058, 0.0040), (0.0044, 0.0048), (0, 0.0051)], "M_Cut_Tablet", 22, at)


@piece("Strip", hbox((-0.046, -0.020, 0.0), (0.046, 0.020, 0.006)))
def _(p):
    _strip(p, Matrix.Identity(4), ((4, 0), (4, 1), (3, 1)))


@piece("Tablet", hcyl([(0.0062, 0.0), (0.0062, 0.0040)], 12))
def _(p):
    p.lathe([(0, 0.0002), (0.0052, 0.0002), (0.0060, 0.0010), (0.0060, 0.0030), (0.0052, 0.0038), (0.0010, 0.0042), (0, 0.0042)], "M_Cut_Tablet", 28)


@piece("Paper", hbox((-0.150, -0.190, 0.0), (0.150, 0.190, 0.011)))
def _(p):
    # the Graybridge Echo, folded once and read; its edges do not lie on each other
    r = random.Random(3)
    for i in range(5):
        dx, dy, a = r.uniform(-0.004, 0.004), r.uniform(-0.004, 0.004), math.radians(r.uniform(-0.8, 0.8))
        top = i == 4

        def fn(u, v, i=i, dx=dx, dy=dy, a=a):
            x, y = (u - 0.5) * 0.296 + dx, (v - 0.5) * 0.376 + dy
            z = 0.0012 + i * 0.0019 + 0.0010 * math.sin(3.0 * u + i) * u + 0.008 * max(0.0, u - 0.72) ** 1.5 * (0.6 + 0.5 * i) + 0.0016 * noise.noise(Vector((u * 3, v * 4, i * 2.0)))
            z -= 0.0018 * math.exp(-u * 26) * (4 - i) * 0.25
            return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), max(0.0006 + i * 0.0014, z))
        p.sheet(fn, 22, 20, "M_Cut_News" if top else "M_Cut_NewsBack", 0.0005, 1.0, 1.0)


@piece("Bowl", hcyl([(0.040, 0.0), (0.050, 0.0), (0.072, 0.012), (0.040, 0.012)], 12), *[[(q[0] * math.cos(t) - q[1] * math.sin(t), q[0] * math.sin(t) + q[1] * math.cos(t), q[2]) for t in [TAU * k / 10] for q in
                                                                                              ((0.060, -0.0215, 0.006), (0.060, 0.0215, 0.006), (0.070, -0.022, 0.003), (0.070, 0.022, 0.003), (0.118, -0.0395, 0.066), (0.118, 0.0395, 0.066), (0.129, -0.041, 0.066), (0.129, 0.041, 0.066))] for k in range(10)])
def _(p):
    p.lathe([(0, 0.004), (0.044, 0.004), (0.047, 0.0), (0.052, 0.0), (0.056, 0.005), (0.082, 0.016), (0.108, 0.038), (0.1235, 0.064), (0.1245, 0.0665), (0.1225, 0.0680), (0.1200, 0.0665), (0.104, 0.041), (0.079, 0.0205), (0.050, 0.0105), (0, 0.0095)], "MH_CeramicBlue", 64)


def _fruit(p, m, r, seed, flat=0.93, dimple=0.16):
    rows, n = [], 30
    for i in range(19):
        a = math.pi * i / 18
        q = r * math.sin(a)
        z = -r * flat * math.cos(a)
        for s in (-1, 1):                                                  # drawn in at both ends
            z -= s * r * dimple * (1.0 if s > 0 else 0.6) * math.exp(-(q / (0.26 * r)) ** 2) * (1 if (s > 0) == (math.cos(a) < 0) else 0)
        rows.append((q if 0 < i < 18 else 0.0, z))
    fs = p.lathe(rows, m, n)
    for v in L.uniq(v for f in fs for v in f.verts):
        k = 1 + 0.035 * noise.noise(v.co / r * 1.1 + Vector((seed, 0, 0)))
        v.co = Vector((v.co.x * k, v.co.y * k, v.co.z * (1 + 0.02 * math.sin(seed * 3 + 2 * math.atan2(v.co.y, v.co.x)))))
    p.tube([(0, 0, r * (flat - dimple) - 0.002), (0.001, 0, r * flat + 0.004), (0.004, 0.001, r * flat + 0.011)], 0.0013, "MH_WoodDark", 6)


@piece("Apple", hball(0.0375))
def _(p):
    _fruit(p, "M_Cut_Apple", 0.0385, 1.7)


@piece("AppleB", hball(0.0350))
def _(p):
    _fruit(p, "M_Cut_AppleB", 0.0360, 4.1, 0.97)


@piece("Orange", hball(0.0385))
def _(p):
    _fruit(p, "M_Cut_Orange", 0.0390, 7.3, 0.97, 0.05)


SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc"}


@piece("Clock", hbox((-0.098, -0.034, 0.0), (0.098, 0.040, 0.082)))
def _(p):
    # a kitchen radio with a clock in it; no name on it
    p.box((0, 0.003, 0.0425), (0.196, 0.074, 0.079), "MH_WoodDark", 0.007, 3)
    p.box((0, -0.0345, 0.0425), (0.186, 0.004, 0.069), "MH_PlasticBlack", 0.002, 2)
    p.box((-0.034, -0.0370, 0.045), (0.100, 0.002, 0.046), "MH_Screen", 0.0008, 1)
    for i in range(9):
        p.box((0.056, -0.0370, 0.020 + i * 0.0060), (0.050, 0.0016, 0.0024), "MH_PlasticBlack", 0.0006)
    p.cyl((0.060, -0.036, 0.0), (0.060, -0.036, 0.0001), 0.001, "MH_PlasticBlack", 6)
    for x in (-0.062, -0.040, -0.018, 0.004):
        p.box((x, 0.004, 0.0835), (0.015, 0.012, 0.004), "MH_PlasticBlack", 0.0012, 2)
    p.tube([(0.085, 0.034, 0.075), (0.085, 0.036, 0.200)], 0.0016, "MH_Chrome", 8)
    for x in (-0.08, 0.08):
        p.cyl((x, 0, 0.0), (x, 0, 0.004), 0.007, "MH_Rubber", 10)


def _digits(p, text, m="M_Cut_Digits"):
    w, h, t, y = 0.0150, 0.0285, 0.0032, -0.0383
    x = -0.034 - 0.0390
    for ch in text:
        if ch == ":":
            for z in (0.38, 0.62):
                p.box((x + 0.0022, y, 0.045 + (z - 0.5) * h), (0.0032, 0.0004, 0.0032), m, 0)
            x += 0.0090
            continue
        bars = {"a": ((0.5, 1.0), 1), "b": ((1.0, 0.75), 0), "c": ((1.0, 0.25), 0), "d": ((0.5, 0.0), 1), "e": ((0.0, 0.25), 0), "f": ((0.0, 0.75), 0), "g": ((0.5, 0.5), 1)}
        for s in SEG[ch]:
            (u, v), flat = bars[s]
            size = (w - t * 0.9, 0.0004, t) if flat else (t, 0.0004, h / 2 - t * 0.9)
            z = 0.045 + (v - 0.5) * h
            p.box((x + u * w + 0.14 * (z - 0.045), y, z), size, m, 0)
        x += w + 0.0085


@piece("Clock213")
def _(p):
    _digits(p, "2:13")


@piece("Clock214")
def _(p):
    _digits(p, "2:14")


# ------------------------------------------------------------------ the rest of the kitchen's loose things: the kit's shapes with better hulls
@piece("Bin", hcyl([(0.128, 0.0), (0.135, 0.02), (0.140, 0.44)], 16), hcyl([(0.142, 0.44), (0.120, 0.50), (0.04, 0.525)], 16))
def _(p):
    p.lathe([(0, 0.0), (0.128, 0.0), (0.132, 0.004), (0.132, 0.030), (0.1365, 0.034), (0.1400, 0.440), (0.1360, 0.442)], "MH_Steel", 48)
    p.lathe([(0.1300, 0.0), (0.1385, 0.0), (0.1385, 0.028), (0.1340, 0.030)], "MH_PlasticBlack", 48)
    p.lathe([(0.1425, 0.436), (0.1435, 0.452), (0.138, 0.478), (0.112, 0.505), (0.070, 0.520), (0, 0.525)], "MH_PlasticBlack", 48)
    p.box((0, -0.155, 0.018), (0.060, 0.050, 0.010), "MH_PlasticBlack", 0.004, 2)


@piece("Kettle", hcyl([(0.085, 0.0), (0.088, 0.02), (0.075, 0.16), (0.050, 0.205)], 14), hbox((-0.139, -0.011, 0.04), (-0.080, 0.011, 0.225)))
def _(p):
    p.lathe([(0, 0), (0.080, 0), (0.0855, 0.003), (0.088, 0.02), (0.086, 0.06), (0.081, 0.11), (0.075, 0.16), (0.068, 0.186), (0.056, 0.201), (0.045, 0.205), (0.043, 0.209), (0, 0.217)], "MH_Steel", 48)
    p.tube([(-0.05, 0, 0.2), (-0.078, 0, 0.212), (-0.104, 0, 0.210), (-0.122, 0, 0.192), (-0.128, 0, 0.155), (-0.122, 0, 0.105), (-0.108, 0, 0.066), (-0.085, 0, 0.045)], 0.011, "MH_PlasticBlack", 14)
    p.tube([(0.066, 0, 0.145), (0.084, 0, 0.164), (0.103, 0, 0.196)], 0.019, "MH_Steel", 16, taper=lambda t: 1 - 0.42 * t)
    p.lathe([(0, 0.0), (0.012, 0.0), (0.016, 0.012), (0.012, 0.019), (0, 0.021)], "MH_PlasticBlack", 20, T(0, 0, 0.214))


@piece("Pan", hcyl([(0.098, 0.0), (0.104, 0.10)], 14), hbox((0.10, -0.011, 0.060), (0.27, 0.011, 0.085)))
def _(p):
    p.lathe([(0, 0), (0.096, 0), (0.101, 0.004), (0.103, 0.095), (0.1055, 0.099), (0.1045, 0.101), (0.1005, 0.098), (0.0985, 0.008), (0, 0.006)], "MH_Steel", 48)
    p.tube([(0.100, 0, 0.076), (0.125, 0, 0.080), (0.150, 0, 0.079)], 0.006, "MH_Steel", 10)
    p.tube([(0.145, 0, 0.079), (0.20, 0, 0.076), (0.265, 0, 0.073)], 0.0105, "MH_PlasticBlack", 14, taper=lambda t: 0.85 + 0.25 * math.sin(math.pi * t))
    p.lathe([(0.1035, 0.100), (0.1040, 0.103), (0.085, 0.112), (0.040, 0.119), (0, 0.121)], "MH_Steel", 48)
    p.lathe([(0.004, 0.119), (0.006, 0.130), (0.015, 0.138), (0.012, 0.145), (0, 0.146)], "MH_PlasticBlack", 20)


@piece("Bottle", hcyl([(0.030, 0.0), (0.0325, 0.01), (0.0325, 0.145), (0.012, 0.200), (0.010, 0.222)], 14))
def _(p):
    p.lathe([(0, 0.002), (0.028, 0.0), (0.0325, 0.006), (0.0325, 0.140), (0.030, 0.158), (0.019, 0.180), (0.0125, 0.187), (0.0125, 0.194), (0, 0.194)], "M_Cut_Soap", 36)
    p.lathe([(0.0135, 0.186), (0.0135, 0.204), (0.009, 0.207), (0.0065, 0.222), (0, 0.223)], "MH_PlasticWhite", 24)
    p.lathe([(0.03265, 0.030), (0.03275, 0.031), (0.03275, 0.115), (0.03265, 0.116)], "MH_PlasticWhite", 36)


def _pack(p, w, d, h, m):
    p.box((0, 0, h / 2), (w, d, h), m, 0.0015, 1)


for _n, _s, _m in (("PackA", (0.085, 0.055, 0.19), "MH_PackBlue"), ("PackB", (0.105, 0.060, 0.235), "MH_PackYellow")):
    NEW[_n] = lambda p, s=_s, m=_m: _pack(p, *s, m)
    HULLS[_n] = [hbox((-_s[0] / 2, -_s[1] / 2, 0), (_s[0] / 2, _s[1] / 2, _s[2]))]


@piece("CupA", hcyl([(0.036, 0.0), (0.040, 0.095)], 14), hbox((0.038, -0.006, 0.022), (0.072, 0.006, 0.078)))
def _(p):
    K._mug(p, Matrix.Identity(4), "MH_CeramicWhite")


@piece("Towel")
def _(p):
    # folded once and hung over the oven's rail, in the cooker's own frame
    x0, y, z, w = -0.055, -0.640, 0.6455, 0.21

    def fn(u, v):
        s = (v - 0.40) * 0.66
        a = max(-1.0, min(1.0, s / 0.022))
        f = (0.0055 * math.sin(u * 19 + 0.8) + 0.0035 * math.sin(u * 41 + v * 3)) * min(1.0, abs(s) * 9)
        side = math.sin(a * math.pi / 2)
        return (x0 + (u - 0.5) * w * (1 - 0.10 * min(1.0, abs(s) * 4) + 0.04 * abs(s)), y - side * 0.0135 - (f if s > 0 else -0.3 * f) - (0.006 * min(1.0, abs(s) * 6) if s > 0 else -0.002), z + 0.0105 * math.cos(a * math.pi / 2) - max(0.0, abs(s) - 0.022) * (1 - 0.012 * math.sin(u * 7 + 1)))
    p.sheet(fn, 30, 46, "M_Cut_Towel", 0.0030, w, 0.66)


def _of_kit(name, hulls):
    HULLS[name] = hulls
    NEW[name] = None


_leg = lambda x, y, s, h: hbox((x - s, y - s, 0.0), (x + s, y + s, h))
KIT = {     # name here -> (piece of the kit, finish, hulls or None for its own box)
    "Table": ("Table_A", "White", [hbox((-0.36, -0.56, 0.715), (0.36, 0.56, 0.75))] + [_leg(x, y, 0.028, 0.715) for x in (-0.305, 0.305) for y in (-0.505, 0.505)]),
    "Chair": ("Chair_A", "White", None), "Cooker": ("Cooker_A", None, [hbox((-0.275, -0.605, 0.0), (0.275, 0.0, 0.9075)), hbox((-0.275, -0.03, 0.9075), (0.275, 0.0, 1.23))]),
    "Toaster": ("Toaster_A", None, [hbox((-0.135, -0.085, 0.001), (0.150, 0.085, 0.192))]), "Microwave": ("Microwave_A", None, [hbox((-0.24, -0.378, 0.005), (0.24, -0.010, 0.275))]),
    "Cereal": ("Cereal_A", None, [hbox((-0.1, -0.033, 0.0), (0.1, 0.032, 0.3))]), "Can": ("Can_A", None, [hcyl([(0.033, 0.0), (0.033, 0.115)], 14)]),
    "Plant": ("HousePlant_A", None, [hcyl([(0.055, 0.0), (0.085, 0.15)], 12)])}


def _swap(ob, fin):
    for s in ob.material_slots:
        n = s.material.name.split(".")[0]
        if n in fin:
            s.material = bpy.data.materials.get(fin[n]) or bpy.data.materials.new(fin[n])


def chair_hulls():
    """Four legs, the seat, the two posts with their sticks and the top rail of the kit's Chair_A."""
    bar = lambda a, b, r, q: [(x + dx, y + dy, z) for (x, y, z), e in ((a, r), (b, q)) for dx in (-e, e) for dy in (-e, e)]
    out = [bar((s * 0.187, -0.178, 0.0), (s * 0.158, -0.145, 0.43), 0.014, 0.017) for s in (-1, 1)] + [bar((s * 0.19, 0.2, 0.0), (s * 0.165, 0.16, 0.43), 0.013, 0.017) for s in (-1, 1)]
    out.append(hbox((-0.200, -0.205, 0.428), (0.200, 0.185, 0.460)))
    out.append([(x, y, z) for z, y0, w in ((0.460, 0.165, 0.176), (0.835, 0.232, 0.195)) for x in (-w, w) for y in (y0 - 0.012, y0 + 0.012)])
    out.append([(x, y, z) for x, y0, y1 in ((-0.200, 0.198, 0.250), (0.200, 0.198, 0.250), (-0.10, 0.235, 0.288), (0.10, 0.235, 0.288)) for y in (y0, y1) for z in (0.832, 0.945)])
    return out


def _rail(x, z):
    """Where the middle of the chair's backrest is: a curved board that leans back a little."""
    return 0.240 + 0.045 * (1 - min(1.0, abs(x) / 0.2) ** 2) - 0.16 * (0.93 - z)


def _garment():
    """A knitted jacket as the chair wears it, before it is let go: two fronts, a back, two sleeves. Returns points, faces, uvs (metres), pins."""
    V, F, UV, pin = [], [], [], {}

    def grid(fn, nu, nv, wrap=False, pins=()):
        base = len(V)
        for j in range(nv + 1):
            for i in range(nu if wrap else nu + 1):
                p, uv = fn(i / nu, j / nv)
                if j in pins:
                    pin[len(V)] = pins[j]
                V.append(p)
                UV.append(uv)
        m = nu if wrap else nu + 1
        for j in range(nv):
            for i in range(nu):
                F.append((base + j * m + i, base + (j + 1) * m + i, base + (j + 1) * m + (i + 1) % m, base + j * m + (i + 1) % m))
        return base, m
    neck, tip = 0.070, 0.248

    def body(u, v):
        # u: front edge on the left, round by the back, front edge on the right; v: from the shoulders down
        q = u * 4.0
        if q < 1:
            x, side = -(neck + (tip - neck) * q), -1.0
        elif q < 3:
            x, side = -tip + (q - 1) * tip, 1.0
        else:
            x, side = tip - (tip - neck) * (q - 3), -1.0
        z0 = 0.974 - 0.022 * (x / 0.2) ** 2 - 0.9 * max(0.0, abs(x) - 0.205) - (0.012 * (1 - min(1.0, abs(x) / neck) ** 2) if side > 0 else 0.0)
        z = z0 - v * 0.60
        d = (0.034 + 0.020 * v) * math.sqrt(max(0.0, 1 - (abs(x) / tip) ** 14)) * min(1.0, v / 0.05) ** 0.5
        y = _rail(x, z) + side * d + (0.010 * math.sin(x * 48 + 1.0) + 0.006 * math.sin(x * 95 + v * 4)) * v * side
        out = 1.0 + 0.10 * v
        return (x * out + (0.035 * v * (1 if x > 0 else -1) if side < 0 else 0.0), y, z), (u * 1.05, v * 0.60)
    base, m = grid(body, 96, 46, pins={0: 1.0, 1: 0.25})
    # its two shoulder seams: fronts sewn to the back
    sew = {}
    for i in range(0, 25):
        j = round(48 - 24 * (neck + (tip - neck) * i / 24) / tip)
        sew[base + i], sew[base + 96 - i] = base + j, base + 96 - j
    F[:] = [tuple(dict.fromkeys(sew.get(q, q) for q in f)) for f in F]
    for sd in (-1, 1):
        def sleeve(u, v, sd=sd):
            a = TAU * u
            r = 0.058 - 0.018 * v + 0.004 * math.sin(v * 26 + a)
            k = min(1.0, 0.12 + v * 6)
            c = Vector((sd * (tip - 0.030 + 0.080 * min(1.0, v * 5) ** 0.7), _rail(0.2, 0.93) - 0.03 * v, 0.925 - 0.52 * v - 0.012 * k))
            return (c.x + r * 0.72 * k * math.cos(a), c.y + r * (0.45 + 0.55 * k) * math.sin(a), c.z - sd * 0.030 * max(0.0, 1 - v * 6) * math.cos(a)), (u * 0.34, v * 0.53)
        grid(sleeve, 26, 40, True, pins={0: 1.0, 1: 0.6})
    return V, F, UV, pin


@piece("Cardigan")
def _(p):
    """Her work cardigan, which the chair wears: a cloth simulation on the kit's own chair, in the chair's frame (it stays on the chair)."""
    V, F, UV, pin = _garment()
    me = bpy.data.meshes.new("garment")
    me.from_pydata([tuple(v) for v in V], [], [f for f in F if len(f) > 2])
    # what it lies on: a smooth board instead of the rail and the sticks, which cloth catches in
    cm = bmesh.new()
    n = 20
    ring = [cm.verts.new((x, _rail(x, z) + s * 0.017, z)) for z in (0.46, 0.60, 0.75, 0.90, 0.955) for s, rng in ((-1, range(n + 1)), (1, range(n, -1, -1))) for x in [-0.204 + 0.408 * i / n for i in rng]]
    k = 2 * (n + 1)
    for j in range(4):
        for i in range(k):
            cm.faces.new((ring[j * k + i], ring[j * k + (i + 1) % k], ring[(j + 1) * k + (i + 1) % k], ring[(j + 1) * k + i]))
    for j in (0, 4):
        for i in range(n):
            cm.faces.new((ring[j * k + i], ring[j * k + i + 1], ring[j * k + k - 2 - i], ring[j * k + k - 1 - i]))
    bmesh.ops.recalc_face_normals(cm, faces=cm.faces[:])
    bme = bpy.data.meshes.new("board")
    cm.to_mesh(bme)
    board = bpy.data.objects.new("board", bme)
    bpy.context.scene.collection.objects.link(board)
    co = L.cloth(me, [board], 42, (0, 0, -9.81), pin, stiff=12.0, bend=0.9, mass=0.36, self_col=False, quality=6, dist=0.004)
    bpy.data.objects.remove(board)
    # a point that flew off goes back to the middle of its neighbours
    near = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]):
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
    co = [Vector([float(q) for q in c]) for c in co]
    lost = {i for i in near if (co[i] - Vector(V[i])).length > 0.16}
    for _ in range(12):
        for i in sorted(lost):
            ok = [co[j] for j in near[i] if j not in lost]
            if ok:
                co[i] = sum(ok, Vector()) / len(ok)
                lost.discard(i)
    print("cardigan: %d points" % len(near), "still lost:", len(lost))
    bm = p.bm
    vs = [bm.verts.new(c) for c in co]
    si = p.slot("M_Cut_Knit")
    made = []
    for f in F:
        if len(f) > 2:
            q = bm.faces.new([vs[i] for i in f])
            q.material_index, q.smooth = si, True
            for lp, i in zip(q.loops, f):
                lp[p.uv].uv = UV[i]
                lp[p.col] = (1, 0, 0.5, 1)
            made.append(q)
    for v in [v for v in vs if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=made)
    bm.normal_update()
    # its thickness: the same cloth again 4 mm further in, and a rim where it ends
    open_ = [e for e in bm.edges if e.is_boundary]
    inner = {v: bm.verts.new(v.co - v.normal * 0.0042) for v in [v for v in vs if v.is_valid]}

    def face(quad, of):
        if len(set(quad)) == len(quad) > 2 and bm.faces.get(quad) is None:
            q = bm.faces.new(quad)
            q.material_index, q.smooth = si, True
            for lp, src in zip(q.loops, of):
                lp[p.uv].uv = src[p.uv].uv
                lp[p.col] = (1, 0, 0.5, 1)
    for f in made:
        ls = list(f.loops)[::-1]
        face([inner[lp.vert] for lp in ls], ls)
    for e in open_:
        lp = e.link_loops[0]
        a, b = lp.vert, lp.link_loop_next.vert
        face([b, a, inner[a], inner[b]], [lp.link_loop_next, lp, lp, lp.link_loop_next])


@piece("Notes")
def _(p):
    p.card((0.0, 0.0, 0.0), 0.27, 0.20, "MH_Drawings0", None, None, 0.0006, 6, 0.006)


# ------------------------------------------------------------------ shards
def _cut(p, planes, m="M_Cut_ShardEdge"):
    """Cuts a closed piece by planes (point, normal: this side goes) and closes what it opened; its pivot goes to its middle."""
    bm = p.bm
    core = p.slot(m)
    for co, no in planes:
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)["geom_cut"]
        rim = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
        if rim:
            for f in bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]:
                f.material_index, f.smooth = core, False
    if not bm.verts:
        return None
    c = (Vector([min(v.co[i] for v in bm.verts) for i in range(3)]) + Vector([max(v.co[i] for v in bm.verts) for i in range(3)])) / 2
    for v in bm.verts:
        v.co -= c
    return p


def _wedges(name, n, seed, mid, make, rings=()):
    """A thing broken into n pieces round a point; rings: radii at which they break once more. A list of pieces."""
    r = random.Random(seed)
    angs, a = [], r.uniform(0, 1)
    for i in range(n):
        angs.append(a)
        a += TAU / n * r.uniform(0.68, 1.32)
    k = TAU / (a - angs[0])
    angs = [angs[0] + (q - angs[0]) * k for q in angs] + [angs[0] + TAU]
    out, mid = [], Vector(mid)
    for i in range(n):
        for lo, hi in zip((None,) + tuple(rings), tuple(rings) + (None,)):
            p = P("SM_Cut_Shard_%s%d" % (name, len(out) + 1), i)
            make(p)
            cuts = [(mid, Vector((-math.sin(g), math.cos(g), 0.12 * math.sin(g * 5))) * sg) for g, sg in ((angs[i], 1), (angs[i + 1], -1))]
            g = (angs[i] + angs[i + 1]) / 2
            out_ = Vector((math.cos(g), math.sin(g), 0.0))
            cuts += [(mid + out_ * lo, (out_ + Vector((0.12, -0.2, 0.05))).normalized())] if lo else []
            cuts += [(mid + out_ * hi, -(out_ + Vector((0.12, -0.2, 0.05))).normalized())] if hi else []
            if _cut(p, cuts):
                out.append(p)
    return out


def shards():
    """Broken crockery in three sizes and a broken mug: B big pieces of a plate, none for the middle ones, S small ones, M of a mug."""
    white = lambda p: K._mug(p, Matrix.Identity(4), "MH_CeramicWhite")
    return (_wedges("B", 3, 21, (0.022, -0.016, 0), lambda p: _plate(p, 60)) + _wedges("", 8, 11, (0.018, -0.012, 0), lambda p: _plate(p, 60))
            + _wedges("S", 11, 5, (0.0, 0.004, 0), lambda p: _plate(p, 60), (0.078,))[:16] + _wedges("M", 3, 9, (0.004, 0.003, 0), white))


# ------------------------------------------------------------------ what stands where
ROOM, LOOSE, OTHER = [], [], []


def room(label, mesh, x=0.0, y=0.0, z=0.0, yaw=0.0, tags=(), **k):
    ROOM.append(dict(label=label, mesh=mesh, p=(x, y, z), yaw=yaw, tags=["Cut_Room"] + list(tags), **k))


def loose(label, mesh, x, y, z, yaw=0.0, kg=1.0, mu=0.14, tags=(), on=None, **k):
    LOOSE.append(dict(label=label, mesh=mesh, p=(x, y, z), yaw=yaw, tags=["Cut_Loose"] + list(tags), kg=kg, mu=mu, on=on, **k))


def lay():
    for l in (ROOM, LOOSE, OTHER):
        l.clear()
    for n in ("Floor", "Ceiling", "Wall_East", "Wall_South", "Wall_North", "Hall", "Skirting", "Window", "Blind"):
        room(n, "Cut_" + n)
    room("Pane", "Cut_Pane", tags=("Cut_Window",))
    S, HX = Y0 + 0.013, X1 - 0.012                                          # the run along the south wall, as in flat 2A
    room("Sink", "Kitchen_Sink_Grey", 1.10, S, 0, 180)
    room("Drawers", "Kitchen_Drawers_Grey", 0.20, S, 0, 180)
    room("Cupboard_East", "Kitchen_Wall_Grey", 1.40, S, 1.42, 180)
    room("Cupboard_West", "Kitchen_Wall_Grey", 0.20, S, 1.42, 180)
    room("Cupboard", "Cut_Cupboard", 0.80, S, 1.42, 180)
    room("Hood", "Cut_Hood", -0.395, S, 1.52, 180)
    room("HoodLens", "Cut_HoodLens", -0.395, S + 0.40, 1.518, 0, tags=("Cut_Glow",))
    room("Fridge", "Fridge_A", HX, -0.08, 0, -90)
    room("Boiler", "Boiler_A", HX, -1.15, 1.36, -90)
    room("Pipes", "Pipes_Riser", HX, -0.84, 0, -90)
    room("Radiator", "Radiator_A", 0.30, Y1 - 0.004, 0.10, 0)
    for i, (x, z) in enumerate(((0.62, 1.10), (1.46, 1.10))):
        room("Socket_%d" % (i + 1), "Socket_Double", x, S + 0.002, z, 180)
    room("Socket_3", "Socket_Double", HX + 0.012, 0.46, 0.42, -90)
    room("Picture", "Picture_Fern", HX + 0.012, 1.05, 1.66, -90)
    room("Calendar", "Calendar_A", HX + 0.012, 0.60, 1.40, -90)
    room("Drawing", "Drawing_House", HX - 0.606, -0.05, 1.33, -90)
    room("Switch", "Switch_Light", X0 + 0.60, Y1 - 0.001, 1.20, 0)
    # doors, lamp, water, digits: on something else
    OTHER.append(dict(label="Door_L", mesh="Cut_Door_L", p=(1.10, S + 0.302, 1.42), yaw=180, tags=["Cut_Door"], on="root"))
    OTHER.append(dict(label="Door_R", mesh="Cut_Door_R", p=(0.50, S + 0.302, 1.42), yaw=180, tags=["Cut_Door"], on="root"))
    OTHER.append(dict(label="Lamp", mesh="Cut_Lamp", p=(0.20, 0.10, H), yaw=0, tags=["Cut_Lamp", "Cut_Glow"], on="root"))
    # the table, long side north to south, and what is on it
    tx, ty, z = 0.20, 0.10, TABLE
    loose("Table", "Cut_Table", tx, ty, 0, 0, 21.0, 0.21, ("Cut_Table",))
    OTHER.append(dict(label="Table_Marks", mesh="Cut_Marks", p=(tx, ty, z + 0.0002), yaw=0, tags=["Cut_Marks"], on="Table"))
    loose("Glass", "Cut_Glass", 0.075, -0.335, z, 0, 0.24, 0.15, ("Cut_Glow",), on="Table")
    OTHER.append(dict(label="Glass_Water", mesh="Cut_GlassWater", p=(0.075, -0.335, z), yaw=0, tags=["Cut_Water", "Cut_Glow"], on="Glass"))
    OTHER.append(dict(label="Glass_Light", mesh="Cut_Caustic", p=(0.075, -0.335, z + 0.0004), yaw=0, tags=["Cut_Water", "Cut_Glow"], on="Glass"))
    loose("Mug", "Cut_Mug", 0.215, -0.265, z, -38, 0.42, 0.14, on="Table")
    OTHER.append(dict(label="Mug_Tea", mesh="Cut_Tea", p=(0.215, -0.265, z + MUG["fill"]), yaw=0, tags=["Cut_Water"], on="Mug"))
    OTHER.append(dict(label="Mug_Steam", mesh="Cut_Steam", p=(0.215, -0.265, z + MUG["fill"] + 0.002), yaw=9, tags=["Cut_Water", "Cut_Glow"], on="Mug"))
    loose("Clock", "Cut_Clock", 0.150, 0.075, z, -7, 0.65, 0.19, on="Table")
    for t, hid in (("213", False), ("214", True)):
        OTHER.append(dict(label="Clock_" + t, mesh="Cut_Clock" + t, p=(0.150, 0.075, z), yaw=-7, tags=["Cut_Clock" + t, "Cut_Glow"], on="Clock", hidden=hid))
    loose("Medicine", "Cut_Medicine", -0.065, -0.145, z, 24, 0.045, 0.15, on="Table")
    loose("Strip", "Cut_Strip", -0.018, -0.372, z, 31, 0.012, 0.16, on="Table")
    loose("Tablet", "Cut_Tablet", 0.021, -0.408, z, 0, 0.003, 0.18, on="Table")
    loose("Plate_Crumbs", "Cut_PlateCrumbs", 0.420, -0.115, z, 20, 0.52, 0.14, on="Table")
    loose("Paper", "Cut_Paper", -0.010, 0.330, z, 12, 0.16, 0.16, on="Table")
    loose("Bowl", "Cut_Bowl", 0.355, 0.440, z, 0, 0.70, 0.15, on="Table")
    for i, (m, x, y, h) in enumerate((("Cut_Apple", 0.052, 0.0, 0.052), ("Cut_AppleB", -0.030, 0.045, 0.050), ("Cut_Orange", -0.022, -0.046, 0.052), ("Cut_Apple", 0.004, 0.002, 0.112))):
        loose("Fruit_%d" % (i + 1), m, 0.355 + x, 0.440 + y, z + h, 40 * i, 0.17, 0.20, on="Bowl")
    loose("Chair_1", "Cut_Chair", 0.13, 1.075, 0, 16, 4.6, 0.17)
    OTHER.append(dict(label="Cardigan", mesh="Cut_Cardigan", p=(0.13, 1.075, 0), yaw=16, tags=["Cut_Cloth"], on="Chair_1"))
    loose("Chair_2", "Cut_Chair", 0.80, 0.02, 0, -86, 4.6, 0.17)
    # the worktop and the cooker
    loose("Cooker", "Cut_Cooker", -0.395, S + 0.004, 0, 180, 48.0, 0.245, ("Cut_Cooker",))
    OTHER.append(dict(label="Towel", mesh="Cut_Towel", p=(-0.395, S + 0.004, 0), yaw=180, tags=["Cut_Cloth"], on="Cooker"))
    loose("Kettle", "Cut_Kettle", -0.265, -1.267, 0.9075, 150, 1.5, 0.15, on="Cooker")
    loose("Pan", "Cut_Pan", -0.525, -1.527, 0.9075, 62, 1.7, 0.16, on="Cooker")
    loose("Microwave", "Cut_Microwave", 0.190, S + 0.010, 0.866, 180, 12.0, 0.21, on="Drawers")
    loose("Cereal", "Cut_Cereal", 0.615, S + 0.075, 0.870, 172, 0.42, 0.18, on="Sink")
    loose("Bottle", "Cut_Bottle", 1.485, S + 0.095, 0.870, 30, 0.50, 0.15, on="Sink")
    loose("Toaster", "Cut_Toaster", 0.660, S + 0.330, 0.870, 14, 1.4, 0.18, on="Sink")
    loose("Can", "Cut_Can", 0.560, S + 0.210, 0.870, 10, 0.42, 0.15, on="Sink")
    loose("Plant", "Cut_Plant", 0.68, Y1 + 0.075, SILL, 30, 1.9, 0.30, on="Window")
    loose("Bin", "Cut_Bin", -0.92, -1.23, 0, 180, 2.4, 0.16)
    # behind the cupboard's doors
    cz = 1.42 + 0.018
    for i in range(6):
        loose("Plate_%d" % (i + 1), "Cut_Plate", 0.935, S + 0.155, cz + i * PITCH, 37 * i, 0.50, 0.12, on="Cupboard")
    for i, (x, y, a) in enumerate(((0.725, 0.105, 200), (0.625, 0.165, 118), (0.735, 0.215, 160))):
        loose("Cup_%d" % (i + 1), "Cut_CupA", x, S + y, cz, a, 0.32, 0.12, on="Cupboard")
    loose("Pack_1", "Cut_PackA", 0.905, S + 0.13, 1.42 + 0.349, 8, 0.45, 0.13, on="Cupboard")
    loose("Pack_2", "Cut_PackB", 0.690, S + 0.12, 1.42 + 0.349, -6, 0.60, 0.13, on="Cupboard")
    # the cutscene throws them five by five in this order: a big piece, two middle ones, two small ones, or what is left of a mug
    order, nb, nm, ns, nc = [], 0, 0, 0, 0
    for g in "PPMPPMPPM":
        if g == "P":
            order += ["B%d" % (nb % 3 + 1), "%d" % (nm % 8 + 1), "S%d" % (ns % 16 + 1), "%d" % ((nm + 1) % 8 + 1), "S%d" % ((ns + 1) % 16 + 1)]
            nb, nm, ns = nb + 1, nm + 2, ns + 2
        else:
            order += ["M1", "M2", "S%d" % (ns % 16 + 1), "M3", "S%d" % ((ns + 1) % 16 + 1)]
            ns += 2
    for i, q in enumerate(order):
        OTHER.append(dict(label="Shard_%02d" % (i + 1), mesh="Cut_Shard_" + q, p=(-1.2 + 0.25 * (i % 9), 0.25 * (i // 9) - 0.5, -1.0), yaw=0, tags=["Cut_Shard"], on=None,
                          kg={"B": 0.17, "M": 0.11, "S": 0.02}.get(q[0], 0.06), mu=0.14))


CAMS = {"close": dict(p=(0.130, -0.860, 1.015), at=(0.145, -0.300, 0.812), fov=33.0, focus=0.555, tag="Cut_CamClose"),
        "wide": dict(p=(-2.50, -0.40, 1.58), at=(1.20, 0.10, 0.95), fov=74.0, focus=2.9, tag="Cut_CamWide")}
LIGHTS = [dict(label="Lamp_Light", kind="spot", p=(0.20, 0.10, H - 1.120), on="Lamp", tags=["Cut_Light"]), dict(label="Lamp_Spill", kind="point", p=(0.20, 0.10, H - 1.138), on="Lamp", tags=["Cut_Light"]),
          dict(label="Hood_Light", kind="spot", p=(-0.395, -1.285, 1.505), on="root", tags=["Cut_Light"]), dict(label="Hall_Light", kind="hall", p=(-3.10, 0.90, 2.10), on="root", tags=["Cut_Light"]),
          dict(label="Window_Glow", kind="window", p=(0.30, Y1 + 0.17, 1.55), on="root", tags=["Cut_Street"])]


# ------------------------------------------------------------------ export
def hull_object(name, pts):
    bm = bmesh.new()
    vs = [bm.verts.new(q) for q in pts]
    r = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def write(ob, hulls):
    made = [hull_object("UCX_%s_%02d" % (ob.name, i), h) for i, h in enumerate(hulls)]
    for o in bpy.context.scene.objects:
        o.select_set(o in [ob] + made)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, ob.name + ".fbx"), use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False, colors_type='LINEAR')
    for o in made:
        bpy.data.objects.remove(o)


def second_uv(ob):
    """The linings read wear and dust from a second UV set: none of either here."""
    if any(m.name[:3] in ("MW_", "MF_", "MC_") for m in ob.data.materials):
        u = ob.data.uv_layers.new(name="Wear")
        for d in u.data:
            d.uv = (0.0, 0.0)
        ob.data.uv_layers.active_index = 0


def make(name):
    """An object SM_Cut_<name> and its hulls."""
    if name in KIT:
        src, fin, hulls = KIT[name]
        ob = K.build(src, 0 if name == "Plant" else 16)
        ob.name = ob.data.name = "SM_Cut_" + name
        if name == "Table":
            ob.data.transform(rotz(90))
        if fin:
            _swap(ob, D.FINISHES["%s:%s" % (src, fin)])
        if name == "Chair":
            hulls = chair_hulls()
        return ob, hulls
    p = P("SM_Cut_" + name)
    NEW[name](p)
    ob = p.done(0 if name in ("Pane", "Steam", "Caustic", "Marks", "Glass", "GlassWater", "Tea", "Clock213", "Clock214", "Floor", "Ceiling", "Wall_East", "Wall_South", "Wall_North", "Hall", "Skirting") else 14, 0.20, False)
    second_uv(ob)
    if name in ("Glass", "GlassWater", "Tea", "Mug", "Lamp"):
        ob.modifiers.clear()
        for f in ob.data.polygons:
            f.use_smooth = True
    return ob, HULLS[name]


def everything():
    """name -> (object, hulls) for all that is new."""
    out = {}
    for n in list(NEW) + list(KIT):
        if n == "Notes":
            continue
        out[n] = make(n)
    for p in shards():
        ob = p.done(0)
        n = ob.name[7:]
        me = ob.data
        pts = [tuple(v.co) for v in me.vertices]
        out[n] = (ob, [pts])
    return out


def main(argv):
    K.clean()
    lay()
    if argv and argv[0] == "build":
        got, tris = everything(), {}
        for n, (ob, hulls) in got.items():
            write(ob, hulls)
            tris[ob.name] = [L.tris(ob), len(hulls), [m.name for m in ob.data.materials]]
        data = dict(frame="metres, x east, y north, z up, floor 0; yaw against the clock seen from above", room=ROOM, loose=LOOSE, other=OTHER, cams=CAMS, lights=LIGHTS, glass=GLASS, mug=MUG, height=H,
                    root=(-2.50, -0.40, 1.58), meshes=tris)
        with open(os.path.join(OUT, "TD_Cut_Kitchen.json"), "w") as f:
            json.dump(data, f, indent=1)
        print("@@JSON@@" + json.dumps(dict(meshes=len(tris), tris=sum(t[0] for t in tris.values()), room=len(ROOM), loose=len(LOOSE), other=len(OTHER))))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
