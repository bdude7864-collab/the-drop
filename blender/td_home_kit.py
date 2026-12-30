# THE DROP - the homes kit: furniture, fittings and belongings from the 1970s to now, for the hanging block's torn-open
# flats and anywhere else people lived.
#   blender -b --factory-startup -P blender/td_home_kit.py -- export [name ...]    -> export/home/SM_Home_<name>.fbx
# Real sizes in metres. A piece's origin is the middle of its back edge on the floor and its front faces -Y, unless its
# note says otherwise; things that hang have their origin at the hook. Materials are named MH_* and described in
# td_home_data.py. Every piece carries collision boxes (UCX), which the physics in td_home_rooms.py uses too.
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

import td_home_lib as L  # noqa: E402
from td_home_lib import P, T, TAU, rotx, roty, rotz  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "export", "home")
KIT = {}


def piece(name, mass=10.0, friction=0.5):
    def deco(fn):
        def make():
            p = P("SM_Home_" + name, mass=mass, friction=friction)
            fn(p)
            return p
        KIT[name] = make
        return fn
    return deco


def legs(p, w, d, h, r, m, inset=0.05, y0=0.0, splay=0.0, taper=0.6, square=False):
    for sx in (-1, 1):
        for sy in (0, 1):
            x, y = sx * (w / 2 - inset), y0 - inset - sy * (d - 2 * inset)
            sp = splay * (1 if sy == 0 else -1)
            if square:
                p.box((x, y, h / 2), (r * 2, r * 2, h), m, 0.003, taper=1.0)
            else:
                p.cyl((x + sx * splay, y + sp, 0), (x, y, h), r * taper, m, 10, r2=r)


# ------------------------------------------------------------------ living room
@piece("Sofa_A", 55, 0.75)
def _(p, w=1.95, d=0.88):
    F = "MH_FabBrown"
    p.soft((0, -d / 2, 0.21), (w - 0.06, d - 0.06, 0.2), F, 0.03, wrinkle=0.003)
    p.soft((0, -0.13, 0.5), (w - 0.1, 0.22, 0.62), F, 0.08, puff=0.01)
    for sx in (-1, 1):
        p.soft((sx * (w / 2 - 0.1), -d / 2 - 0.01, 0.38), (0.2, d - 0.04, 0.46), F, 0.085, puff=0.012)
    cw = (w - 0.42) / 3
    for i in range(3):
        x = (i - 1) * cw
        p.soft((x, -d / 2 - 0.1, 0.375 - 0.008 * (i % 2)), (cw - 0.012, d - 0.24, 0.16), F, 0.05, puff=0.028, sag=0.018, wrinkle=0.006, mat=rotz(p.rng.uniform(-1.2, 1.2)))
        p.soft((x, -0.29, 0.63), (cw - 0.02, 0.17, 0.42), F, 0.06, puff=0.03, wrinkle=0.008, mat=T(0, -0.29, 0.44) @ rotx(-10 + p.rng.uniform(-3, 2)) @ T(0, 0.29, -0.44))
    legs(p, w, d, 0.12, 0.026, "MH_WoodDark", 0.08)
    p.cube_col((0, -d / 2, 0.22), (w, d, 0.44))
    p.cube_col((0, -0.15, 0.6), (w, 0.3, 0.44))


@piece("Armchair_A", 28, 0.7)
def _(p):
    F = "MH_FabGreen"
    p.soft((0, -0.42, 0.27), (0.6, 0.68, 0.16), F, 0.04)
    p.soft((0, -0.45, 0.41), (0.5, 0.6, 0.15), F, 0.05, puff=0.03, sag=0.02, wrinkle=0.006)
    p.soft((0, -0.12, 0.72), (0.58, 0.17, 0.74), F, 0.07, puff=0.03, mat=T(0, -0.1, 0.35) @ rotx(-9) @ T(0, 0.1, -0.35))
    for s in (-1, 1):
        p.soft((s * 0.335, -0.42, 0.42), (0.13, 0.66, 0.42), F, 0.06, puff=0.01)
        p.soft((s * 0.32, -0.2, 0.86), (0.09, 0.28, 0.44), F, 0.042, puff=0.012, mat=T(s * 0.32, -0.12, 0.7) @ rotx(-9) @ rotz(s * 10) @ T(-s * 0.32, 0.12, -0.7))
    p.sheet(lambda u, v: ((u - 0.5) * 0.4, -0.02 - 0.2 * math.sin(min(1.0, v * 2.2) * math.pi / 2) - max(0, v - 0.45) * 0.06, 1.105 - max(0.0, v - 0.4) * 0.4 + 0.012 * math.sin(v * math.pi)),
            10, 12, "MH_Lace", 0.004, 0.4, 0.4)
    legs(p, 0.62, 0.72, 0.19, 0.024, "MH_WoodDark", 0.06, splay=0.02)
    p.cube_col((0, -0.42, 0.24), (0.8, 0.8, 0.48))
    p.cube_col((0, -0.13, 0.76), (0.72, 0.28, 0.66))


@piece("CoffeeTable_A", 14, 0.45)
def _(p):
    p.box((0, -0.27, 0.41), (1.05, 0.54, 0.03), "MH_WoodDark", 0.006, 2)
    p.box((0, -0.27, 0.15), (0.86, 0.38, 0.018), "MH_WoodDark", 0.003)
    legs(p, 1.0, 0.5, 0.4, 0.02, "MH_WoodDark", 0.05, y0=-0.02, splay=0.03)
    p.cube_col((0, -0.27, 0.36), (1.05, 0.54, 0.13))
    p.cube_col((0, -0.27, 0.14), (0.94, 0.44, 0.28))


@piece("SideTable_A", 6, 0.45)
def _(p):
    p.cyl((0, -0.22, 0.5), (0, -0.22, 0.525), 0.21, "MH_WoodDark", 28, rim=0.006)
    p.lathe([(0, 0.16), (0.02, 0.16), (0.034, 0.2), (0.02, 0.26), (0.018, 0.38), (0.032, 0.44), (0.022, 0.5), (0, 0.5)], "MH_WoodDark", 14, T(0, -0.22, 0))
    for k in range(3):
        a = k * TAU / 3 + 0.4
        p.tube([(0, -0.22, 0.2), (0.1 * math.cos(a), -0.22 + 0.1 * math.sin(a), 0.14), (0.19 * math.cos(a), -0.22 + 0.19 * math.sin(a), 0.015)], 0.013, "MH_WoodDark", 8)
    p.cube_col((0, -0.22, 0.26), (0.36, 0.36, 0.53))


@piece("Sideboard_A", 38, 0.5)
def _(p, w=1.55, d=0.42, h=0.56):
    W = "MH_WoodTeak"
    z0 = 0.2
    p.box((0, -d / 2, z0 + 0.012), (w, d, 0.024), W, 0.003)
    p.box((0, -d / 2, z0 + h - 0.012), (w, d, 0.024), W, 0.004, 2)
    for x in (-w / 2 + 0.012, w / 2 - 0.012, w / 6):
        p.box((x, -d / 2, z0 + h / 2), (0.022, d - 0.004, h - 0.05), W, 0.002)
    p.box((0, -0.008, z0 + h / 2), (w - 0.05, 0.008, h - 0.05), "MH_WoodDark", 0)
    for i in range(2):                                   # sliding doors, one a little open
        x = -w / 2 + 0.03 + 0.31 + i * (0.6 - 0.1)
        p.box((x, -d + 0.03 + 0.02 * i, z0 + h / 2), (0.6, 0.014, h - 0.06), W, 0.002, grain=0)
        p.cyl((x + (0.24 if i else -0.24), -d + 0.022 + 0.02 * i, z0 + h / 2), (x + (0.24 if i else -0.24), -d + 0.026 + 0.02 * i, z0 + h / 2), 0.022, "MH_WoodDark", 14)
    for k in range(3):
        z = z0 + 0.03 + (h - 0.06) * (k + 0.5) / 3
        p.box((w / 3 + 0.006, -d + 0.015, z), (w / 3 - 0.04, 0.018, (h - 0.06) / 3 - 0.008), W, 0.003, grain=0)
        p.box((w / 3 + 0.006, -d + 0.002, z + 0.05), (0.18, 0.012, 0.016), "MH_WoodDark", 0.003)
    legs(p, w, d, z0, 0.022, "MH_WoodDark", 0.07, splay=0.03)
    p.cube_col((0, -d / 2, z0 + h / 2), (w, d, h))
    p.cube_col((0, -d / 2, 0.1), (w - 0.1, d - 0.08, 0.2))


@piece("Bookcase_A", 45, 0.5)
def _(p, w=0.82, d=0.27, h=1.82):
    W = "MH_WoodOak"
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.01), -d / 2, h / 2), (0.02, d, h), W, 0.002)
    p.box((0, -0.004, h / 2), (w - 0.03, 0.006, h - 0.02), "MH_Hardboard", 0)
    zs = [0.07, 0.42, 0.75, 1.07, 1.38, h - 0.01]
    for z in zs:
        p.box((0, -d / 2, z), (w - 0.04, d - 0.01, 0.02), W, 0.002)
    p.box((0, -d + 0.02, 0.03), (w - 0.04, 0.016, 0.06), W, 0)
    r = p.rng
    for i, z in enumerate(zs[:-1]):                       # what is still on the shelves: most of the books, leaning
        x, top = -w / 2 + 0.03, zs[i + 1] - z - 0.05
        end = w / 2 - 0.03 - r.choice((0.0, 0.12, 0.3, 0.42))
        while x < end:
            t, hh, dd = r.uniform(0.014, 0.045), min(top, r.uniform(0.17, 0.27)), r.uniform(0.12, 0.17)
            lean = 0 if r.random() < 0.85 else r.uniform(4, 16)
            if x + t > end:
                break
            _book(p, (x + t / 2, -d + 0.03 + dd / 2, z + 0.01 + hh / 2), (t, dd, hh), T(x, 0, z + 0.01) @ roty(lean) @ T(-x, 0, -z - 0.01))
            x += t + (0.001 if not lean else 0.02)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


BOOKS = ("MH_BookRed", "MH_BookBlue", "MH_BookGreen", "MH_BookCream", "MH_BookBlack")


def _book(p, c, s, mat=None):
    """A closed book: covers round a block of pages; its spine faces -Y."""
    m = BOOKS[p.rng.randrange(5)]
    x, y, z = c
    p.box((x, y + 0.002, z), (max(0.004, s[0] - 0.006), s[1] - 0.008, s[2] - 0.006), "MH_Paper", 0, mat=mat)
    for sg in (-1, 1):
        p.box((x + sg * (s[0] / 2 - 0.0013), y, z), (0.0026, s[1], s[2]), m, 0, mat=mat)
    p.box((x, y - s[1] / 2 + 0.0015, z), (s[0], 0.003, s[2]), m, 0.001, mat=mat)


@piece("Books_Pile", 5, 0.6)
def _(p):
    z = 0.0
    for i in range(7):
        t, a, b = p.rng.uniform(0.018, 0.045), p.rng.uniform(0.13, 0.18), p.rng.uniform(0.19, 0.27)
        _book(p, (0, 0, 0), (t, a, b), T(p.rng.uniform(-0.015, 0.015), -0.1 + p.rng.uniform(-0.015, 0.015), z + t / 2) @ rotz(p.rng.uniform(-14, 14)) @ roty(90))
        z += t + 0.0005
    p.cube_col((0, -0.1, z / 2), (0.24, 0.16, z))


@piece("Book_Open", 0.6, 0.7)
def _(p):
    for s in (-1, 1):
        p.sheet(lambda u, v, s=s: (s * u * 0.15, (v - 0.5) * 0.22, 0.012 + 0.028 * math.sin(u * math.pi * 0.85) * (1 - 0.3 * u)), 8, 3, "MH_Page", 0.012, 0.15, 0.22)
        p.sheet(lambda u, v, s=s: (s * u * 0.156, (v - 0.5) * 0.23, 0.003), 2, 2, "MH_BookBlue", 0.004, 0.15, 0.22)
    p.cube_col((0, 0, 0.02), (0.31, 0.23, 0.04))


@piece("TV_CRT", 22, 0.5)
def _(p):
    B = "MH_PlasticBlack"
    p.box((0, -0.36, 0.25), (0.62, 0.16, 0.5), B, 0.014, 2)
    p.box((0, -0.17, 0.25), (0.5, 0.3, 0.4), B, 0.03, 2, taper=0.86)
    p.soft((0, -0.432, 0.265), (0.52, 0.03, 0.4), "MH_Screen", 0.012, n=[14, 2, 12], puff=0.012, wrinkle=0)
    for s in (-1, 1):
        p.box((s * 0.285, -0.436, 0.265), (0.024, 0.012, 0.4), B, 0.004)
    p.box((0, -0.438, 0.035), (0.6, 0.012, 0.05), B, 0.004)
    for i in range(4):
        p.cyl((0.14 + i * 0.03, -0.443, 0.035), (0.14 + i * 0.03, -0.448, 0.035), 0.007, "MH_Steel", 10)
    p.cube_col((0, -0.23, 0.25), (0.62, 0.44, 0.5))


@piece("TV_Flat", 12, 0.45)
def _(p):
    p.box((0, -0.12, 0.4), (1.06, 0.035, 0.62), "MH_PlasticBlack", 0.006, 2)
    p.box((0, -0.139, 0.405), (1.03, 0.003, 0.585), "MH_Screen", 0.001)
    p.box((0, -0.09, 0.36), (0.6, 0.05, 0.36), "MH_PlasticBlack", 0.012)
    p.box((0, -0.12, 0.05), (0.07, 0.04, 0.09), "MH_PlasticBlack", 0.004)
    p.box((0, -0.13, 0.008), (0.5, 0.24, 0.016), "MH_PlasticBlack", 0.005, 2)
    p.cube_col((0, -0.12, 0.4), (1.06, 0.06, 0.62))
    p.cube_col((0, -0.13, 0.045), (0.5, 0.24, 0.09))


@piece("TVStand_A", 24, 0.5)
def _(p, w=1.2, d=0.42, h=0.46):
    W = "MH_WoodOak"
    p.box((0, -d / 2, h - 0.015), (w, d, 0.03), W, 0.004)
    p.box((0, -d / 2, 0.05), (w - 0.04, d - 0.02, 0.02), W, 0.002)
    p.box((0, -d / 2, 0.25), (w - 0.04, d - 0.05, 0.016), W, 0.002)
    for x in (-w / 2 + 0.012, 0, w / 2 - 0.012):
        p.box((x, -d / 2, h / 2 - 0.01), (0.022, d - 0.01, h - 0.03), W, 0.002)
    p.box((-w / 4, -0.2, 0.285), (0.4, 0.26, 0.05), "MH_PlasticBlack", 0.004)
    p.box((w / 4, -0.2, 0.275), (0.3, 0.2, 0.034), "MH_PlasticBlack", 0.004)
    for i in range(9):
        p.box((-0.52 + i * 0.022, -0.22, 0.155), (0.015, 0.14, 0.19), BOOKS[i % 5], 0.001)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("FloorLamp_A", 5, 0.4)
def _(p):
    p.lathe([(0, 0), (0.14, 0), (0.145, 0.012), (0.03, 0.03), (0.012, 0.045), (0, 0.045)], "MH_Brass", 24, T(0, -0.15, 0))
    p.cyl((0, -0.15, 0.03), (0, -0.15, 1.42), 0.011, "MH_Brass", 10)
    p.lathe([(0.13, 0.0), (0.21, -0.27), (0.206, -0.27), (0.126, -0.003), (0.13, 0.0)][::-1], "MH_Shade", 28, T(0, -0.15, 1.62))
    p.lathe([(0, 0.0), (0.014, 0.0), (0.016, 0.03), (0.03, 0.07), (0.022, 0.1), (0, 0.11)], "MH_Bulb", 12, T(0, -0.15, 1.42))
    p.cube_col((0, -0.15, 0.7), (0.07, 0.07, 1.4))
    p.cube_col((0, -0.15, 0.02), (0.28, 0.28, 0.04))
    p.cube_col((0, -0.15, 1.48), (0.36, 0.36, 0.28))


@piece("TableLamp_A", 1.8, 0.5)
def _(p):
    p.lathe([(0, 0), (0.06, 0), (0.065, 0.01), (0.05, 0.03), (0.082, 0.1), (0.075, 0.16), (0.03, 0.22), (0.014, 0.25), (0, 0.25)], "MH_CeramicTeal", 24)
    p.cyl((0, 0, 0.24), (0, 0, 0.32), 0.007, "MH_Brass", 8)
    p.lathe([(0.075, 0.0), (0.135, -0.19), (0.132, -0.19), (0.072, -0.002), (0.075, 0.0)][::-1], "MH_Shade", 26, T(0.004, 0, 0.45) @ roty(4))
    p.cube_col((0, 0, 0.12), (0.15, 0.15, 0.24))
    p.cube_col((0, 0, 0.35), (0.24, 0.24, 0.2))


@piece("Telephone_A", 1.2, 0.5)
def _(p):
    B = "MH_PlasticCream"
    p.box((0, -0.1, 0.045), (0.2, 0.2, 0.09), B, 0.02, 3, taper=0.72)
    p.cyl((0, -0.135, 0.075), (0, -0.142, 0.092), 0.05, "MH_PlasticBlack", 24, rim=0.003)
    for k in range(10):
        a = math.radians(40 + k * 28)
        p.cyl((0.034 * math.cos(a), -0.139 + 0.032 * math.sin(a) * 0.95, 0.09 + 0.012 * math.sin(a)), (0.034 * math.cos(a), -0.141 + 0.032 * math.sin(a) * 0.95, 0.0945 + 0.012 * math.sin(a)), 0.006, B, 8)
    # the receiver is off its cradle
    p.tube([(-0.12, -0.32, 0.03), (-0.06, -0.35, 0.045), (0.02, -0.36, 0.045), (0.08, -0.34, 0.03)], 0.014, B, 10)
    for x, y in ((-0.13, -0.318), (0.09, -0.336)):
        p.cyl((x, y, 0.0), (x, y, 0.034), 0.027, B, 16, rim=0.006)
    pts = [(-0.13 + 0.004 * i + 0.012 * math.cos(i * 1.6), -0.3 + 0.0042 * i, 0.012 + 0.010 * math.sin(i * 1.6)) for i in range(42)]
    p.tube(pts, 0.0028, "MH_PlasticBlack", 5)
    p.cube_col((0, -0.1, 0.045), (0.2, 0.2, 0.09))


@piece("Piano_Upright", 220, 0.9)
def _(p, w=1.46, h=1.22):
    B = "MH_WoodDark"
    p.box((0, -0.16, h / 2 + 0.05), (w - 0.06, 0.3, h - 0.1), B, 0.006)
    p.box((0, -0.18, h - 0.012), (w, 0.38, 0.026), B, 0.007, 2)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.025), -0.18, h / 2), (0.045, 0.34, h - 0.02), B, 0.005)
        p.box((s * (w / 2 - 0.025), -0.44, 0.67), (0.045, 0.3, 0.1), B, 0.01, 2)
        p.lathe([(0, 0), (0.036, 0), (0.03, 0.04), (0.024, 0.1), (0.036, 0.3), (0.026, 0.52), (0.036, 0.6), (0, 0.6)], B, 14, T(s * (w / 2 - 0.05), -0.55, 0.03))
        p.box((s * (w / 2 - 0.05), -0.36, 0.045), (0.07, 0.5, 0.07), B, 0.008)
    # the bottom board, the kick board and the back rail: the case stands on them, so it never seems to float
    p.box((0, -0.17, 0.055), (w - 0.07, 0.31, 0.11), B, 0.006)
    for x in (-0.58, 0.58):
        p.cyl((x - 0.014, -0.035, 0.026), (x + 0.014, -0.035, 0.026), 0.026, "MH_Brass", 14)
    p.box((0, -0.44, 0.625), (w - 0.09, 0.3, 0.035), B, 0.004)
    p.box((0, -0.42, 0.652), (1.23, 0.15, 0.02), "MH_Ivory", 0.002)
    for i in range(52):
        x = -0.61 + 0.0235 * i
        if i:
            p.box((x, -0.42, 0.6622), (0.0014, 0.15, 0.0012), "MH_PlasticBlack", 0, edge=False)
        if i % 7 not in (2, 6) and i < 51:
            p.box((x + 0.0235, -0.392, 0.67), (0.011, 0.094, 0.013), "MH_PlasticBlack", 0.002)
    p.box((0, -0.325, 0.92), (w - 0.1, 0.02, 0.46), B, 0.004, mat=T(0, -0.33, 0.7) @ rotx(6) @ T(0, 0.33, -0.7))
    p.box((0, -0.36, 0.86), (0.8, 0.05, 0.014), B, 0.003)
    p.card((-0.11, -0.372, 1.0), 0.22, 0.3, "MH_Pictures", 15, rotx(0), curl=0.03, n=4)
    p.card((0.12, -0.372, 1.0), 0.22, 0.3, "MH_Pictures", 15, curl=0.05, n=4)
    for x in (-0.09, 0.09):
        p.tube([(x, -0.3, 0.06), (x, -0.42, 0.055), (x, -0.46, 0.05)], 0.011, "MH_Brass", 8)
    p.cube_col((0, -0.17, h / 2), (w, 0.34, h))
    p.cube_col((0, -0.44, 0.63), (w, 0.32, 0.16))
    p.cube_col((0, -0.4, 0.05), (w, 0.5, 0.1))


@piece("PianoStool", 7, 0.5)
def _(p):
    p.soft((0, -0.16, 0.49), (0.5, 0.31, 0.07), "MH_FabRed", 0.025, puff=0.016)
    p.box((0, -0.16, 0.42), (0.5, 0.31, 0.08), "MH_WoodDark", 0.005)
    legs(p, 0.5, 0.31, 0.4, 0.02, "MH_WoodDark", 0.035, square=True)
    p.cube_col((0, -0.16, 0.26), (0.5, 0.31, 0.53))


@piece("Guitar_A", 2.2, 0.5)
def _(p):
    # lies on its back; neck along +Y
    m, body = "MH_WoodPine", []
    n = 40
    def outline(z, k):
        pts = []
        for i in range(n):
            a = TAU * i / n
            y = -0.24 * math.cos(a)
            w = 0.19 - 0.035 * (y / 0.24) - 0.055 * math.exp(-((y - 0.03) / 0.07) ** 2) - 0.02 * (1 if y > 0.1 else 0)
            pts.append(Vector((w * math.sin(a) * k, y * k, z)))
        return pts
    bm = p.bm
    rings = [[bm.verts.new(q) for q in outline(z, k)] for z, k in ((0.0, 0.96), (0.006, 1.0), (0.092, 1.0), (0.098, 0.97))]
    fs = [bm.faces.new((rings[r][i], rings[r][(i + 1) % n], rings[r + 1][(i + 1) % n], rings[r + 1][i])) for r in range(3) for i in range(n)]
    for f in fs:
        f.normal_update()
    p._finish(fs, "MH_WoodDark", 1)
    t = bm.faces.new(rings[3])
    b = bm.faces.new(rings[0][::-1])
    for f in (t, b):
        f.normal_update()
    import bmesh
    bmesh.ops.recalc_face_normals(bm, faces=fs + [t, b])
    p._finish([t], m, 1, smooth=False)
    p._finish([b], "MH_WoodDark", 1, smooth=False)
    p.cyl((0, 0.06, 0.0982), (0, 0.06, 0.0994), 0.05, "MH_PlasticBlack", 24)
    p.box((0, -0.12, 0.103), (0.16, 0.025, 0.01), "MH_WoodDark", 0.002)
    p.box((0, 0.44, 0.095), (0.05, 0.62, 0.022), "MH_WoodDark", 0.006, 2)
    p.box((0, 0.8, 0.088), (0.068, 0.17, 0.016), "MH_WoodDark", 0.004, mat=T(0, 0.72, 0.09) @ rotx(-12) @ T(0, -0.72, -0.09))
    for i in range(6):
        p.tube([((i - 2.5) * 0.009, -0.11, 0.111), ((i - 2.5) * 0.007, 0.74, 0.111)], 0.0008, "MH_Steel", 4)
        s = -1 if i < 3 else 1
        p.cyl((s * 0.034, 0.75 + (i % 3) * 0.045, 0.078), (s * 0.056, 0.75 + (i % 3) * 0.045, 0.076), 0.006, "MH_Steel", 6)
    p.cube_col((0, 0, 0.05), (0.38, 0.48, 0.1))
    p.cube_col((0, 0.56, 0.09), (0.06, 0.66, 0.04))


@piece("Speaker_A", 9, 0.5)
def _(p):
    p.box((0, -0.14, 0.27), (0.29, 0.28, 0.54), "MH_WoodDark", 0.006)
    p.box((0, -0.283, 0.27), (0.26, 0.012, 0.51), "MH_PlasticBlack", 0.004)
    for z, r in ((0.17, 0.095), (0.39, 0.055)):
        p.lathe([(r, 0.0), (r - 0.012, 0.012), (r - 0.022, 0.006), (r * 0.35, -0.012), (r * 0.3, 0.004), (0, 0.01)], "MH_Rubber", 24, T(0, -0.29, z) @ rotx(90))
    p.cube_col((0, -0.14, 0.27), (0.29, 0.29, 0.54))


@piece("HousePlant_A", 6, 0.6)
def _(p):
    p.lathe([(0, 0), (0.1, 0), (0.125, 0.2), (0.14, 0.2), (0.14, 0.235), (0.122, 0.235), (0.118, 0.19), (0, 0.185)], "MH_Terracotta", 24)
    r = p.rng
    for k in range(17):
        a, ln, rise = r.uniform(0, TAU), r.uniform(0.35, 0.72), r.uniform(0.25, 0.8)
        w = r.uniform(0.022, 0.034)
        ca, sa = math.cos(a), math.sin(a)
        def fn(u, v, ca=ca, sa=sa, ln=ln, rise=rise, w=w):
            s = u * ln
            out = s * (1 - rise * 0.75) + 0.12 * u * u
            z = 0.19 + s * rise * 1.15 - 0.36 * ln * u * u * (1.2 - rise)
            ww = w * math.sin(math.pi * min(1, u * 0.92 + 0.08)) ** 0.6
            q = (v - 0.5) * 2 * ww
            return (ca * out - sa * q, sa * out + ca * q, z + 0.35 * abs(q))
        p.sheet(fn, 9, 2, "MH_Leaf", 0.0012, ln, w * 2)
    p.cube_col((0, 0, 0.12), (0.26, 0.26, 0.24))
    p.cube_col((0, 0, 0.42), (0.3, 0.3, 0.36))


@piece("HousePlant_B", 14, 0.7)
def _(p):
    p.lathe([(0, 0), (0.13, 0), (0.165, 0.27), (0.18, 0.27), (0.18, 0.3), (0.158, 0.3), (0.15, 0.24), (0, 0.235)], "MH_CeramicWhite", 26)
    r = p.rng
    for s in range(3):
        a0 = s * 2.1
        pts = [Vector((0.03 * math.cos(a0) + 0.05 * u * math.cos(a0), 0.03 * math.sin(a0) + 0.05 * u * math.sin(a0) + 0.05 * math.sin(u * 3 + s), 0.22 + u * (1.15 - 0.2 * s))) for u in [i / 10 for i in range(11)]]
        p.tube(pts, 0.011, "MH_Soil", 7)
        for k in range(3, 11):
            for _ in range(2):
                a, ln, w = r.uniform(0, TAU), r.uniform(0.16, 0.25), r.uniform(0.045, 0.062)
                ca, sa, q0 = math.cos(a), math.sin(a), pts[k]
                def fn(u, v, ca=ca, sa=sa, ln=ln, w=w, q0=q0):
                    o = u * ln
                    q = (v - 0.5) * 2 * w * math.sin(math.pi * min(1, u * 0.9 + 0.1)) ** 0.7
                    return (q0.x + ca * o - sa * q, q0.y + sa * o + ca * q, q0.z + 0.05 * math.sin(u * 2.2) - 0.18 * u * u + abs(q) * 0.4)
                p.sheet(fn, 6, 2, "MH_Leaf", 0.0015, ln, w * 2)
    p.cube_col((0, 0, 0.15), (0.34, 0.34, 0.3))
    p.cube_col((0, 0, 0.8), (0.3, 0.3, 1.0))


# ------------------------------------------------------------------ bedroom
@piece("Bed_Double", 45, 0.5)
def _(p, w=1.44, l=2.02):
    W = "MH_WoodDark"
    p.box((0, -0.025, 0.55), (w + 0.06, 0.045, 0.75), W, 0.01, 2)
    for s in (-1, 1):
        p.box((s * (w / 2 + 0.005), -0.025, 0.48), (0.07, 0.06, 0.96), W, 0.008, 2)
        p.lathe([(0, 0), (0.03, 0.0), (0.042, 0.03), (0.024, 0.06), (0, 0.07)], W, 14, T(s * (w / 2 + 0.005), -0.025, 0.96))
        p.box((s * (w / 2 - 0.012), -l / 2, 0.27), (0.028, l - 0.08, 0.15), W, 0.004)
        p.box((s * (w / 2 + 0.0), -l + 0.03, 0.25), (0.07, 0.06, 0.5), W, 0.008, 2)
    p.box((0, -l + 0.03, 0.32), (w, 0.035, 0.24), W, 0.008, 2)
    for i in range(13):
        y = -0.12 - i * 0.148
        p.box((0, y, 0.265), (w - 0.05, 0.07, 0.016), "MH_WoodPine", 0.002)
    p.cube_col((0, -0.03, 0.48), (w + 0.08, 0.06, 0.96))
    p.cube_col((0, -l / 2, 0.24), (w + 0.04, l - 0.04, 0.22))
    p.cube_col((0, -l + 0.03, 0.25), (w + 0.04, 0.06, 0.5))
    p.cube_col((0, -0.05, 0.1), (w, 0.1, 0.2))


def _mattress(p, w, l, h, m="MH_FabTicking"):
    p.soft((0, -l / 2, h / 2), (w, l, h), m, 0.05, n=[int(w / 0.07), int(l / 0.07), 5], puff=0.012, wrinkle=0.006)
    for z in (0.03, h - 0.03):                              # piped edges
        r, pts = 0.05, []
        for cx, cy, a0 in ((w / 2 - r, -r, 0), (-w / 2 + r, -r, 90), (-w / 2 + r, -l + r, 180), (w / 2 - r, -l + r, 270)):
            for k in range(5):
                a = math.radians(a0 + k * 22.5)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        p.tube(pts, 0.007, "MH_FabCream", 6, closed=True)
    p.cube_col((0, -l / 2, h / 2), (w, l, h))


@piece("Mattress_Double", 24, 0.8)
def _(p):
    _mattress(p, 1.37, 1.92, 0.2)


@piece("Mattress_Single", 14, 0.8)
def _(p):
    _mattress(p, 0.9, 1.9, 0.18)


@piece("Pillow_A", 0.9, 0.9)
def _(p):
    p.pillow((0, 0, 0.075), (0.72, 0.46, 0.17), "MH_FabWhite", dent=0.03)
    p.cube_col((0, 0, 0.065), (0.6, 0.36, 0.11))


@piece("Cushion_A", 0.5, 0.9)
def _(p):
    p.pillow((0, 0, 0.07), (0.42, 0.42, 0.16), "MH_FabPrint")
    p.cube_col((0, 0, 0.065), (0.34, 0.34, 0.11))


def _bunched(p, w, l, m, back, seed, thick=0.035, push=0.55, side=0.3):
    """A duvet flung back: the far part still lies flat over the mattress, the near part is gathered into heavy folds.
    Origin: the middle of the bed's head, on top of the mattress."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(6)]
    def fn(u, v):
        u = 1.0 - u                                   # the printed side up
        x = (u - 0.5) * w
        ov = max(0.0, abs(x) - w * (0.5 - side * 0.5)) / (w * side * 0.5 + 1e-6)         # what hangs down the sides
        y = -0.55 - v * l + 0.10 * math.sin(u * 5 + ph[0]) * (1 - v)
        g = math.exp(-((v - 0.16) / 0.17) ** 2)                                           # the gathered part
        z = 0.03 + g * (0.10 + 0.07 * math.sin(u * 9 + ph[1]) + 0.05 * math.sin(u * 17 + v * 23 + ph[2]))
        z += 0.022 * math.sin(v * 13 + u * 4 + ph[3]) + 0.016 * math.sin(u * 14 - v * 6 + ph[4])
        z += 0.02 * noise.noise(Vector((u * 6 + seed, v * 7, 0.3)))
        lim = w * (0.5 - side * 0.5)
        if ov > 0:
            drop = ov * w * side * 0.5
            x = math.copysign(lim + 0.035 * math.sin(min(1.0, ov) * math.pi / 2) + 0.012 * math.sin(v * 26 + ph[5]), x)
            z = z * (1 - ov) - drop + 0.02 * ov
        return (x, y, z)
    p.sheet(fn, 44, 48, m, thick, w, l, back=back)


@piece("Duvet_Double", 2.5, 0.9)
def _(p):
    _bunched(p, 1.95, 1.4, "MH_FabDuvet", "MH_FabWhite", 3)
    p.cube_col((0, -1.2, 0.05), (1.3, 1.3, 0.12))


@piece("Duvet_Single", 1.8, 0.9)
def _(p):
    _bunched(p, 1.4, 1.35, "MH_FabDuvet", "MH_FabWhite", 8)
    p.cube_col((0, -1.2, 0.05), (0.85, 1.2, 0.12))


@piece("Bed_Single", 26, 0.5)
def _(p, w=0.96, l=1.98):
    W = "MH_WoodPine"
    for y, h in ((-0.03, 0.92), (-l + 0.03, 0.6)):
        for s in (-1, 1):
            p.cyl((s * (w / 2 - 0.03), y, 0), (s * (w / 2 - 0.03), y, h), 0.03, W, 14, rim=0.008)
            p.lathe([(0, 0), (0.024, 0), (0.036, 0.025), (0.02, 0.055), (0, 0.06)], W, 12, T(s * (w / 2 - 0.03), y, h))
        for z in (h - 0.08, 0.36):
            p.cyl((-w / 2 + 0.03, y, z), (w / 2 - 0.03, y, z), 0.02, W, 10)
        for i in range(6):
            x = -w / 2 + 0.03 + (w - 0.06) * (i + 1) / 7
            p.cyl((x, y, 0.36), (x, y, h - 0.08), 0.01, W, 8)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.025), -l / 2, 0.29), (0.026, l - 0.08, 0.13), W, 0.004)
    for i in range(12):
        p.box((0, -0.13 - i * 0.155, 0.285), (w - 0.07, 0.07, 0.016), W, 0.002)
    p.cube_col((0, -0.03, 0.46), (w, 0.07, 0.92))
    p.cube_col((0, -l + 0.03, 0.3), (w, 0.07, 0.6))
    p.cube_col((0, -l / 2, 0.27), (w, l - 0.1, 0.18))


@piece("Bunk_Bed", 60, 0.55)
def _(p, w=0.98, l=1.98, h=1.62):
    W = "MH_WoodPine"
    for s in (-1, 1):
        for y in (-0.035, -l + 0.035):
            p.box((s * (w / 2 - 0.035), y, h / 2), (0.065, 0.065, h), W, 0.008, 2)
    for z in (0.32, 1.22):
        for s in (-1, 1):
            p.box((s * (w / 2 - 0.03), -l / 2, z), (0.026, l - 0.13, 0.13), W, 0.004)
        for y in (-0.035, -l + 0.035):
            for dz in (0.0, 0.2, 0.34):
                p.box((0, y, z + dz), (w - 0.13, 0.022, 0.085), W, 0.004)
        for i in range(11):
            p.box((0, -0.16 - i * 0.165, z + 0.02), (w - 0.09, 0.07, 0.016), W, 0.002)
        p.soft((0, -l / 2, z + 0.1), (w - 0.1, l - 0.14, 0.14), "MH_FabTicking", 0.04, n=[12, 24, 4], puff=0.008)
        p.pillow((0.02, -0.3, z + 0.235), (0.6, 0.38, 0.14), "MH_FabWhite", dent=0.02)
        with_seed = 21 if z < 1 else 34
        keep = p.M
        p.M = keep @ T(0, 0, z + 0.175)
        _bunched(p, 1.16, 1.3, "MH_FabStars", "MH_FabWhite", with_seed, side=0.16)
        p.M = keep
    for dz in (0.2, 0.32):
        p.box((-w / 2 + 0.03, -0.72, 1.22 + dz), (0.022, 1.3, 0.08), W, 0.004)
        p.box((w / 2 - 0.03, -l / 2, 1.22 + dz), (0.022, l - 0.13, 0.08), W, 0.004)
    for y in (-1.44, -1.8):                                    # the ladder on the open side
        p.box((-w / 2 - 0.02, y, 0.78), (0.03, 0.055, 1.56), W, 0.005)
    for k in range(5):
        p.cyl((-w / 2 - 0.02, -1.44, 0.28 + k * 0.27), (-w / 2 - 0.02, -1.8, 0.28 + k * 0.27), 0.016, W, 10)
    p.cube_col((0, -l / 2, 0.36), (w, l, 0.34))
    p.cube_col((0, -l / 2, 1.32), (w, l, 0.34))
    for s in (-1, 1):
        for y in (-0.035, -l + 0.035):
            p.cube_col((s * (w / 2 - 0.035), y, h / 2), (0.07, 0.07, h))


@piece("Wardrobe_A", 62, 0.6)
def _(p, w=1.18, d=0.56, h=1.88):
    W = "MH_WoodMahogany"
    p.box((0, -d / 2, h / 2 + 0.03), (w - 0.03, d - 0.02, h - 0.14), W, 0.004)
    p.box((0, -d / 2, 0.05), (w, d, 0.1), W, 0.008, 2)
    p.box((0, -d / 2 - 0.01, h - 0.02), (w + 0.05, d + 0.04, 0.045), W, 0.014, 3)
    p.box((0, -d / 2 - 0.004, h - 0.06), (w + 0.015, d + 0.014, 0.035), W, 0.008)
    for s in (-1, 1):
        x = s * w / 4
        p.box((x, -d + 0.004, h / 2 + 0.03), (w / 2 - 0.03, 0.022, h - 0.2), W, 0.005, 2)
        for a, b, c, e in ((x, 0.2, w / 2 - 0.16, 0.02), (x, h - 0.14, w / 2 - 0.16, 0.02)):
            pass
        if s < 0:
            p.box((x, -d - 0.008, h / 2 + 0.05), (w / 2 - 0.2, 0.004, h - 0.52), "MH_Mirror", 0.002)
            fr = (w / 2 - 0.17, h - 0.49)
        else:
            p.box((x, -d - 0.006, h / 2 + 0.05), (w / 2 - 0.2, 0.004, h - 0.52), W, 0.002, grain=2)
            fr = (w / 2 - 0.17, h - 0.49)
        for q in (-1, 1):
            p.box((x + q * fr[0] / 2, -d - 0.01, h / 2 + 0.05), (0.018, 0.012, fr[1] + 0.018), W, 0.004, 2)
            p.box((x, -d - 0.01, h / 2 + 0.05 + q * fr[1] / 2), (fr[0] + 0.018, 0.012, 0.018), W, 0.004, 2)
        p.cyl((s * 0.035, -d - 0.006, 0.95), (s * 0.035, -d - 0.03, 0.95), 0.013, "MH_Brass", 12, rim=0.004)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("Wardrobe_B_Open", 46, 0.6)
def _(p, w=1.0, d=0.56, h=1.95):
    W = "MH_WoodWhite"
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.009), -d / 2, h / 2), (0.018, d, h), W, 0.0015)
    for z in (0.07, h - 0.009, 1.68):
        p.box((0, -d / 2, z), (w - 0.036, d - 0.005, 0.018), W, 0.0015)
    p.box((0, -0.0035, h / 2), (w - 0.03, 0.005, h - 0.02), "MH_Hardboard", 0)
    p.box((0, -d + 0.03, 0.03), (w - 0.036, 0.016, 0.06), W, 0)
    p.cyl((-w / 2 + 0.02, -d / 2, 1.6), (w / 2 - 0.02, -d / 2, 1.6), 0.0125, "MH_Chrome", 10)
    r = p.rng
    x = -w / 2 + 0.07
    cl = ("MH_FabNavy", "MH_FabGrey", "MH_FabRed", "MH_FabCream", "MH_FabGreen", "MH_FabBrown", "MH_FabBlue")
    while x < w / 2 - 0.1:                                    # clothes on the rail, hanging plumb with the wardrobe
        ln, ww = r.uniform(0.65, 1.05), r.uniform(0.2, 0.24)
        _garment(p, (x, -d / 2, 1.6), ww, ln, r.choice(cl), rotz(90 + r.uniform(-14, 14)), r.random() * 40)
        x += r.uniform(0.045, 0.085)
    p.box((w / 2 - 0.009 + 0.0, -d - 0.24, h / 2 + 0.03), (0.018, 0.48, h - 0.1), W, 0.0015, mat=T(w / 2, -d, 0) @ rotz(22) @ T(-w / 2, d, 0))
    p.cyl((w / 2 - 0.03, -d - 0.41, 1.0), (w / 2 - 0.03, -d - 0.41, 1.14), 0.006, "MH_Steel", 8, mat=T(w / 2, -d, 0) @ rotz(22) @ T(-w / 2, d, 0))
    p.box((-w / 4 + 0.002, -d - 0.01, h / 2 + 0.03), (w / 2 - 0.006, 0.018, h - 0.1), W, 0.0015)
    p.cyl((-0.03, -d - 0.036, 1.0), (-0.03, -d - 0.036, 1.14), 0.006, "MH_Steel", 8)
    for i in range(3):
        p.soft((-0.2 + i * 0.22, -d / 2, 1.76), (0.21, 0.36, 0.13), r.choice(cl), 0.04, puff=0.015, wrinkle=0.01)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))
    p.cube_col((w / 2 + 0.08, -d - 0.22, h / 2), (0.1, 0.44, h - 0.1))


def _garment(p, hook, w, ln, m, mat, seed):
    """A shirt or coat on a hanger, seen as a thin padded shape; mat turns it about the hook."""
    x, y, z = hook
    X = T(x, y, z) @ mat
    p.tube([(0, 0, 0.0), (0.0, 0, -0.035), (w * 0.9, 0, -0.1), (-w * 0.9, 0, -0.1), (0, 0, -0.035)], 0.004, "MH_WoodPine", 5, mat=X)
    for sd in (1, -1):
        def fn(u, v, sd=sd):
            q = (u - 0.5) * 2
            sh = -0.05 - 0.06 * abs(q) ** 1.4 if v < 0.001 else -0.05 - 0.06 * abs(q) ** 1.4 - v * (ln - 0.1)
            ww = w * (1.0 + 0.12 * v)
            b = 0.024 * (1 - q * q) ** 0.5 * (0.6 + 0.4 * v) + 0.008 * math.sin(q * 9 + seed + v * 2) * v
            return (q * ww, sd * max(0.003, b), sh)
        p.sheet(fn if sd < 0 else (lambda u, v: fn(1 - u, v)), 12, 10, m, 0.003, w * 2, ln, mat=X)


@piece("Chest_A", 26, 0.55)
def _(p, w=0.82, d=0.44, h=0.94):
    W = "MH_WoodPine"
    p.box((0, -d / 2, h - 0.014), (w + 0.03, d + 0.02, 0.028), W, 0.007, 2)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.011), -d / 2, h / 2), (0.022, d, h - 0.03), W, 0.002)
    p.box((0, -0.0035, h / 2), (w - 0.04, 0.005, h - 0.05), "MH_Hardboard", 0)
    for k in range(5):
        p.box((0, -d / 2 - 0.005, 0.075 + k * 0.207), (w - 0.044, d - 0.02, 0.016), W, 0.001)
    p.box((0, -d + 0.02, 0.035), (w - 0.044, 0.018, 0.07), W, 0)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


def _drawer(p, w, d, h, m, knobs="MH_Brass"):
    p.box((0, -d + 0.01, h / 2), (w, 0.02, h), m, 0.004, 2, grain=0)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.02), -d / 2 + 0.005, h / 2 - 0.005), (0.012, d - 0.03, h - 0.05), "MH_WoodPine", 0.001)
        p.lathe([(0, 0), (0.007, 0), (0.007, 0.012), (0.017, 0.02), (0.014, 0.03), (0, 0.032)], knobs, 12, T(s * w * 0.28, -d, h / 2) @ rotx(90))
    p.box((0, -0.01, h / 2 - 0.005), (w - 0.05, 0.012, h - 0.05), "MH_WoodPine", 0.001)
    p.box((0, -d / 2, 0.018), (w - 0.05, d - 0.03, 0.006), "MH_WoodPine", 0)


@piece("Drawer_A", 3.5, 0.5)
def _(p):
    # fits Chest_A (four of them, 0.207 m apart from z 0.09), with what is in it
    _drawer(p, 0.77, 0.42, 0.185, "MH_WoodPine", "MH_WoodDark")
    r = p.rng
    for i in range(4):
        p.soft((-0.27 + i * 0.18, -0.21, 0.085), (0.18, 0.34, 0.1), ("MH_FabGrey", "MH_FabWhite", "MH_FabBlue", "MH_FabCream")[i], 0.035, puff=0.02, wrinkle=0.014, mat=T(0, 0, r.uniform(0, 0.02)))
    p.cube_col((0, -0.21, 0.09), (0.77, 0.42, 0.18))


@piece("Nightstand_A", 9, 0.5)
def _(p, w=0.42, d=0.36, h=0.56):
    W = "MH_WoodDark"
    p.box((0, -d / 2, h - 0.011), (w + 0.02, d + 0.02, 0.022), W, 0.006, 2)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.009), -d / 2, h / 2 - 0.01), (0.018, d, h - 0.03), W, 0.002)
    p.box((0, -0.004, h / 2), (w - 0.03, 0.006, h - 0.04), W, 0)
    for z in (0.08, 0.33):
        p.box((0, -d / 2, z), (w - 0.036, d - 0.01, 0.014), W, 0)
    p.box((0, -d - 0.002, 0.435), (w - 0.045, 0.02, 0.17), W, 0.005, 2, grain=0)
    p.lathe([(0, 0), (0.006, 0), (0.006, 0.01), (0.014, 0.018), (0, 0.026)], "MH_Brass", 12, T(0, -d - 0.012, 0.435) @ rotx(90))
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("AlarmClock_A", 0.4, 0.5)
def _(p):
    p.cyl((0, 0.02, 0.06), (0, -0.025, 0.06), 0.052, "MH_PlasticRed", 26, rim=0.006)
    p.cyl((0, -0.0252, 0.06), (0, -0.0262, 0.06), 0.044, "MH_Paper", 26)
    for a, ln in ((25, 0.024), (-30, 0.034)):
        p.box((0, -0.0275, 0.06 + ln / 2), (0.004, 0.001, ln), "MH_PlasticBlack", 0, mat=T(0, 0, 0.06) @ roty(a) @ T(0, 0, -0.06))
    for s in (-1, 1):
        p.lathe([(0, 0.02), (0.016, 0.012), (0.021, 0.0), (0, 0.0)][::-1], "MH_Brass", 14, T(s * 0.03, 0, 0.108) @ roty(s * 28))
        p.cyl((s * 0.03, 0, 0.016), (s * 0.044, 0, 0.0), 0.005, "MH_Brass", 8)
    p.cube_col((0, 0, 0.065), (0.1, 0.05, 0.13))


@piece("Desk_A", 28, 0.5)
def _(p, w=1.2, d=0.6, h=0.74):
    p.box((0, -d / 2, h - 0.012), (w, d, 0.024), "MH_WoodOak", 0.004)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.02), -d / 2, h / 2 - 0.012), (0.022, d - 0.04, h - 0.026), "MH_WoodOak", 0.002)
    p.box((0, -0.05, 0.52), (w - 0.06, 0.016, 0.38), "MH_WoodOak", 0.001, grain=0)
    for k in range(3):
        p.box((w / 2 - 0.22, -d + 0.035, 0.63 - k * 0.18), (0.36, 0.018, 0.17), "MH_WoodOak", 0.003, grain=0)
        p.box((w / 2 - 0.22, -d + 0.02, 0.66 - k * 0.18), (0.1, 0.014, 0.01), "MH_Steel", 0.002)
    p.box((w / 2 - 0.4, -d / 2, 0.46), (0.018, d - 0.08, 0.54), "MH_WoodOak", 0.001)
    p.cube_col((0, -d / 2, h - 0.03), (w, d, 0.06))
    p.cube_col((w / 2 - 0.21, -d / 2, h / 2), (0.4, d, h))
    p.cube_col((-w / 2 + 0.02, -d / 2, h / 2), (0.04, d, h))


@piece("OfficeChair_A", 11, 0.12)
def _(p):
    B = "MH_PlasticBlack"
    p.soft((0, -0.3, 0.48), (0.48, 0.46, 0.08), "MH_FabGrey", 0.035, puff=0.018, sag=0.012)
    p.soft((0, -0.06, 0.83), (0.44, 0.07, 0.5), "MH_FabGrey", 0.034, puff=0.02, mat=T(0, -0.06, 0.6) @ rotx(-10) @ T(0, 0.06, -0.6))
    p.tube([(0, -0.28, 0.44), (0, -0.05, 0.43), (0, -0.015, 0.5), (0, -0.0, 0.72)], 0.016, B, 8)
    p.cyl((0, -0.3, 0.12), (0, -0.3, 0.44), 0.028, B, 12)
    p.cyl((0, -0.3, 0.3), (0, -0.3, 0.46), 0.016, "MH_Chrome", 10)
    for k in range(5):
        a = k * TAU / 5 + 0.3
        e = (0.28 * math.cos(a), -0.3 + 0.28 * math.sin(a))
        p.tube([(0, -0.3, 0.13), (e[0] * 0.5, -0.3 + (e[1] + 0.3) * 0.5, 0.115), (e[0], e[1], 0.075)], 0.019, B, 8, taper=lambda t: 1 - 0.35 * t)
        p.cyl((e[0] - 0.02, e[1], 0.028), (e[0] + 0.02, e[1], 0.028), 0.028, "MH_Rubber", 12, rim=0.006)
    p.cube_col((0, -0.29, 0.46), (0.48, 0.46, 0.14))
    p.cube_col((0, -0.04, 0.82), (0.42, 0.12, 0.5))
    p.cube_col((0, -0.3, 0.05), (0.5, 0.5, 0.1))


@piece("Monitor_A", 5, 0.5)
def _(p):
    B = "MH_PlasticBlack"
    p.box((0, -0.1, 0.32), (0.56, 0.03, 0.34), B, 0.006, 2)
    p.box((0, -0.116, 0.325), (0.54, 0.002, 0.31), "MH_Screen", 0)
    p.box((0, -0.08, 0.13), (0.05, 0.02, 0.24), B, 0.004)
    p.box((0, -0.1, 0.008), (0.24, 0.18, 0.016), B, 0.005, 2)
    p.cube_col((0, -0.1, 0.32), (0.56, 0.05, 0.34))
    p.cube_col((0, -0.1, 0.07), (0.24, 0.18, 0.14))


@piece("Laptop_A", 2, 0.5)
def _(p):
    p.box((0, -0.12, 0.009), (0.35, 0.24, 0.018), "MH_Steel", 0.004, 2)
    p.box((0, -0.105, 0.0182), (0.31, 0.12, 0.0012), "MH_PlasticBlack", 0.0005)
    X = T(0, 0, 0.016) @ rotx(-18) @ T(0, 0, -0.016)
    p.box((0, 0.0, 0.13), (0.35, 0.008, 0.23), "MH_Steel", 0.003, mat=X)
    p.box((0, -0.0045, 0.13), (0.33, 0.001, 0.205), "MH_Screen", 0, mat=X)
    p.cube_col((0, -0.12, 0.01), (0.35, 0.24, 0.02))
    p.cube_col((0, 0.03, 0.12), (0.35, 0.08, 0.22))


@piece("DressForm_A", 9, 0.5)
def _(p):
    # a dressmaker's dummy: from across the hole it is somebody standing at the edge
    F = "MH_FabCream"
    rings = ((0.82, 0.150, 0.105), (0.88, 0.172, 0.122), (0.97, 0.176, 0.125), (1.05, 0.150, 0.108), (1.12, 0.128, 0.094), (1.19, 0.138, 0.102),
             (1.27, 0.160, 0.120), (1.34, 0.168, 0.118), (1.41, 0.174, 0.100), (1.45, 0.150, 0.086), (1.475, 0.090, 0.066), (1.50, 0.056, 0.052), (1.55, 0.050, 0.048))
    bm, n = p.bm, 32
    vs = []
    for z, a, b in rings:
        row = []
        for k in range(n):
            t = TAU * k / n
            y = b * math.sin(t)
            if 1.2 < z < 1.38 and math.sin(t) < 0:            # the bust
                y -= 0.03 * math.exp(-((z - 1.29) / 0.05) ** 2) * (abs(math.cos(t)) ** 0.7) * (1 if abs(math.cos(t)) > 0.2 else 0.6)
            row.append(bm.verts.new((a * math.cos(t), -0.17 + y, z)))
        vs.append(row)
    fs = [bm.faces.new((vs[r][k], vs[r][(k + 1) % n], vs[r + 1][(k + 1) % n], vs[r + 1][k])) for r in range(len(rings) - 1) for k in range(n)]
    fs += [bm.faces.new(vs[0][::-1]), bm.faces.new(vs[-1])]
    for f in fs:
        f.normal_update()
    p._finish(fs, F, 2)
    for x in (0.0,):
        p.tube([(x, -0.17 - b - 0.002 - (0.028 * math.exp(-((z - 1.29) / 0.05) ** 2) * 0.55), z) for z, a, b in rings[1:-2]], 0.0016, "MH_PlasticBlack", 4)
    p.lathe([(0.052, 0), (0.054, 0.012), (0.03, 0.03), (0.02, 0.05), (0.026, 0.07), (0, 0.085)], "MH_WoodDark", 20, T(0, -0.17, 1.55))
    p.cyl((0, -0.17, 0.2), (0, -0.17, 0.84), 0.015, "MH_WoodDark", 12)
    for k in range(3):
        a = k * TAU / 3 + 0.5
        p.tube([(0, -0.17, 0.3), (0.1 * math.cos(a), -0.17 + 0.1 * math.sin(a), 0.2), (0.24 * math.cos(a), -0.17 + 0.24 * math.sin(a), 0.014)], 0.014, "MH_WoodDark", 8)
    # a half-made dress pinned to it: the skirt hangs in folds
    def skirt(u, v):
        a = u * TAU
        z = 1.07 - v * 0.62
        r = 1.03 + 0.62 * v ** 1.2 + 0.05 * v * math.sin(a * 9 + 1.0) + 0.02 * v * math.sin(a * 17)
        i = max(0, min(len(rings) - 2, sum(q[0] <= z for q in rings) - 1))       # the cloth lies on the hips, never inside them
        k = max(0.0, min(1.0, (z - rings[i][0]) / (rings[i + 1][0] - rings[i][0])))
        ha, hb = (rings[i][n] + (rings[i + 1][n] - rings[i][n]) * k + 0.007 for n in (1, 2))
        return (max(0.150 * r, ha) * math.cos(a), -0.17 + max(0.1176 * r, hb) * math.sin(a), z)
    p.sheet(lambda u, v: skirt(1 - u, v), 54, 10, "MH_FabDitsy", 0.003, 1.3, 0.62)
    p.cube_col((0, -0.17, 1.2), (0.36, 0.26, 0.74))
    p.cube_col((0, -0.17, 0.6), (0.3, 0.3, 0.5))
    p.cube_col((0, -0.17, 0.02), (0.46, 0.46, 0.04))


@piece("SewingMachine_A", 11, 0.5)
def _(p):
    B = "MH_EnamelCream"
    p.box((0, -0.09, 0.04), (0.4, 0.18, 0.08), B, 0.014, 2)
    p.box((0.13, -0.09, 0.17), (0.11, 0.12, 0.2), B, 0.022, 3)
    p.box((-0.01, -0.09, 0.275), (0.4, 0.1, 0.085), B, 0.026, 3)
    p.box((-0.17, -0.09, 0.19), (0.05, 0.07, 0.12), B, 0.012, 2)
    p.cyl((-0.17, -0.09, 0.08), (-0.17, -0.09, 0.14), 0.004, "MH_Chrome", 8)
    p.cyl((0.19, -0.09, 0.26), (0.225, -0.09, 0.26), 0.058, "MH_Chrome", 22, rim=0.008)
    p.cyl((0.05, -0.09, 0.31), (0.05, -0.09, 0.36), 0.014, "MH_FabRed", 12)
    p.sheet(lambda u, v: (-0.34 + u * 0.42, -0.22 + v * 0.22 - 0.1 * (1 - u) ** 2, 0.085 - 0.09 * max(0.0, 0.45 - u) * 2.2 + 0.006 * math.sin(u * 14 + v * 5)), 16, 6, "MH_FabPrint", 0.002, 0.42, 0.25)
    p.cube_col((0, -0.09, 0.16), (0.42, 0.18, 0.32))


# ------------------------------------------------------------------ kitchen
def _unit(p, w, m, d=0.56, h=0.87, top=True):
    p.box((0, -d / 2, (h + 0.1) / 2 - 0.02), (w - 0.002, d, h - 0.14), "MH_WoodWhite", 0.001, edge=False)
    p.box((0, -d + 0.06, 0.05), (w, 0.016, 0.1), m, 0)
    if top:
        p.box((0, -d / 2 - 0.01, h - 0.019), (w + 0.0, d + 0.05, 0.038), "MH_Worktop", 0.006, 2)
    p.cube_col((0, -d / 2 - 0.01, h / 2), (w, d + 0.04, h))


def _front(p, x, z, w, h, m, d=0.56, handle="MH_Steel", side=1, panel=True, mat=None, vertical=True):
    p.box((x, -d - 0.01, z), (w - 0.005, 0.019, h - 0.005), m, 0.003, 2, mat=mat)
    if panel and w > 0.25 and h > 0.3:
        for q in (-1, 1):
            p.box((x + q * (w / 2 - 0.045), -d - 0.021, z), (0.07, 0.006, h - 0.03), m, 0.002, mat=mat)
            p.box((x, -d - 0.021, z + q * (h / 2 - 0.045)), (w - 0.16, 0.006, 0.07), m, 0.002, mat=mat)
    if vertical:
        hx = x + side * (w / 2 - 0.045)
        a, b = (hx, -d - 0.05, z + h / 2 - 0.22), (hx, -d - 0.05, z + h / 2 - 0.09)
    else:
        a, b = (x - 0.065, -d - 0.05, z), (x + 0.065, -d - 0.05, z)
    p.tube([(a[0], -d - 0.02, a[2]), a, b, (b[0], -d - 0.02, b[2])], 0.0055, handle, 8, mat=mat)


@piece("Kitchen_Base", 30, 0.8)
def _(p, w=0.6):
    _unit(p, w, "MH_KitchenDoor")
    _front(p, 0, 0.755, w, 0.15, "MH_KitchenDoor", panel=False, vertical=False)
    _front(p, 0, 0.39, w, 0.57, "MH_KitchenDoor")


@piece("Kitchen_Drawers", 34, 0.8)
def _(p, w=0.6):
    _unit(p, w, "MH_KitchenDoor")
    for z, h in ((0.755, 0.15), (0.57, 0.21), (0.355, 0.21), (0.18, 0.14)):
        _front(p, 0, z, w, h, "MH_KitchenDoor", panel=False, vertical=False)


@piece("Kitchen_Open", 24, 0.8)
def _(p, w=0.6, d=0.56, h=0.87):
    # its door hangs open on one hinge and the pans inside have shot forward
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.009), -d / 2, 0.47), (0.018, d, 0.72), "MH_WoodWhite", 0.001)
    p.box((0, -0.006, 0.47), (w, 0.01, 0.72), "MH_WoodWhite", 0)
    for z in (0.12, 0.45):
        p.box((0, -d / 2, z), (w - 0.036, d - 0.01, 0.016), "MH_WoodWhite", 0)
    p.box((0, -d + 0.06, 0.05), (w, 0.016, 0.1), "MH_KitchenDoor", 0)
    p.box((0, -d / 2 - 0.01, h - 0.019), (w, d + 0.05, 0.038), "MH_Worktop", 0.006, 2)
    X = T(-w / 2, -d, 0.12) @ rotx(3) @ rotz(-74) @ roty(5) @ T(w / 2, d, -0.12)
    _front(p, 0, 0.47, w, 0.72, "MH_KitchenDoor", mat=X)
    _pan(p, T(0.05, -d + 0.1, 0.46), 0.11, 0.1)
    _pan(p, T(-0.1, -d + 0.16, 0.13) @ rotx(8), 0.12, 0.13)
    for i in range(6):
        p.lathe([(0, 0), (0.06, 0), (0.115, 0.014), (0.113, 0.018), (0.058, 0.005), (0, 0.005)], "MH_CeramicWhite", 22, T(0.14, -0.3, 0.13 + i * 0.008))
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


def _pan(p, X, r, h, m="MH_Steel"):
    p.lathe([(0, 0), (r * 0.94, 0), (r, 0.01), (r, h), (r + 0.004, h + 0.003), (r - 0.004, h), (r - 0.004, 0.012), (0, 0.006)], m, 24, X)
    p.tube([(r, 0, h * 0.8), (r + 0.06, 0, h * 0.86), (r + 0.17, 0, h * 0.9)], 0.009, "MH_PlasticBlack", 8, mat=X)


@piece("Kitchen_Sink", 34, 0.8)
def _(p, w=1.2, d=0.56, h=0.87):
    p.box((0, -d / 2, 0.42), (w - 0.002, d, 0.66), "MH_WoodWhite", 0.001, edge=False)
    p.box((0, -d + 0.06, 0.05), (w, 0.016, 0.1), "MH_KitchenDoor", 0)
    _front(p, -w / 4, 0.46, w / 2, 0.72, "MH_KitchenDoor", side=1)
    _front(p, w / 4, 0.46, w / 2, 0.72, "MH_KitchenDoor", side=-1)
    S = "MH_Steel"
    z = h - 0.004
    bx0, bx1, by0, by1 = -0.42, 0.04, -d + 0.1, -0.13          # the bowl's opening
    p.box(((-w / 2 + bx0) / 2, -d / 2 - 0.01, z - 0.012), (bx0 + w / 2, d + 0.05, 0.024), S, 0.005, 2)
    p.box(((bx1 + w / 2) / 2, -d / 2 - 0.01, z - 0.012), (w / 2 - bx1, d + 0.05, 0.024), S, 0.005, 2)
    p.box(((bx0 + bx1) / 2, by1 / 2 - 0.0, z - 0.012), (bx1 - bx0 + 0.02, -by1, 0.024), S, 0.004)
    p.box(((bx0 + bx1) / 2, (by0 - d - 0.035) / 2, z - 0.012), (bx1 - bx0 + 0.02, by0 + d + 0.035, 0.024), S, 0.004)
    dp = 0.17
    for c, s in ((((bx0 + bx1) / 2, by1 + 0.002, z - dp / 2), (bx1 - bx0, 0.004, dp)), (((bx0 + bx1) / 2, by0 - 0.002, z - dp / 2), (bx1 - bx0, 0.004, dp)),
                 ((bx0 - 0.002, (by0 + by1) / 2, z - dp / 2), (0.004, by1 - by0, dp)), ((bx1 + 0.002, (by0 + by1) / 2, z - dp / 2), (0.004, by1 - by0, dp)),
                 (((bx0 + bx1) / 2, (by0 + by1) / 2, z - dp), (bx1 - bx0, by1 - by0, 0.006))):
        p.box(c, s, S, 0.001)
    for i in range(7):
        p.box((0.32, -0.12 - i * 0.05, z + 0.003), (0.42, 0.012, 0.006), S, 0.002)
    p.tube([(-0.19, -0.075, z), (-0.19, -0.075, z + 0.16), (-0.19, -0.1, z + 0.21), (-0.19, -0.17, z + 0.225), (-0.19, -0.22, z + 0.19)], 0.011, "MH_Chrome", 10)
    for s in (-1, 1):
        p.cyl((-0.19 + s * 0.07, -0.075, z), (-0.19 + s * 0.07, -0.075, z + 0.05), 0.012, "MH_Chrome", 10)
        p.box((-0.19 + s * 0.07, -0.075, z + 0.058), (0.055, 0.014, 0.014), "MH_Chrome", 0.004, 2, mat=T(-0.19 + s * 0.07, -0.075, 0) @ rotz(s * 30) @ T(0.19 - s * 0.07, 0.075, 0))
    for i in range(5):                                          # washing-up on the drainer
        p.lathe([(0, 0), (0.06, 0), (0.115, 0.014), (0.113, 0.018), (0, 0.005)], "MH_CeramicWhite", 20, T(0.2 + i * 0.035, -0.3, z + 0.115) @ roty(76 + p.rng.uniform(-3, 3)))
    p.cube_col((0, -d / 2 - 0.01, h / 2), (w, d + 0.04, h))


@piece("Kitchen_Wall", 14, 0.8)
def _(p, w=0.6, d=0.3, h=0.7):
    # origin at the bottom of its back edge
    p.box((0, -d / 2, h / 2), (w - 0.002, d, h), "MH_WoodWhite", 0.001, edge=False)
    _front(p, -w / 4, h / 2, w / 2, h, "MH_KitchenDoor", d=d, side=1, panel=False)
    _front(p, w / 4, h / 2, w / 2, h, "MH_KitchenDoor", d=d, side=-1, panel=False)
    p.cube_col((0, -d / 2, h / 2), (w, d + 0.02, h))


@piece("Kitchen_Wall_Open", 12, 0.8)
def _(p, w=0.6, d=0.3, h=0.7):
    # both doors have swung open; half the crockery is still inside
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.009), -d / 2, h / 2), (0.018, d, h), "MH_WoodWhite", 0.001)
    for z in (0.009, 0.34, h - 0.009):
        p.box((0, -d / 2, z), (w - 0.036, d - 0.004, 0.018), "MH_WoodWhite", 0.001)
    p.box((0, -0.004, h / 2), (w - 0.02, 0.006, h - 0.01), "MH_WoodWhite", 0)
    for s, a in ((-1, -104), (1, 78)):
        X = T(s * w / 2, -d, 0) @ rotz(a) @ T(-s * w / 2, d, 0)
        _front(p, s * w / 4, h / 2, w / 2, h, "MH_KitchenDoor", d=d, side=-s, panel=False, mat=X)
    r = p.rng
    for i in range(5):
        p.lathe([(0, 0), (0.06, 0), (0.12, 0.014), (0.118, 0.018), (0, 0.006)], "MH_CeramicWhite", 20, T(-0.14, -d + 0.13 + r.uniform(-0.01, 0.01), 0.018 + i * 0.008))
    for x, y in ((0.08, -0.12), (0.18, -0.2), (0.16, -0.08)):
        _mug(p, T(x, y, 0.018) @ rotz(r.uniform(0, 360)), ("MH_CeramicWhite", "MH_CeramicTeal", "MH_PlasticRed")[r.randrange(3)])
    for i in range(4):
        x, hh = -0.2 + i * 0.12, r.uniform(0.14, 0.24)
        p.box((x, -d + 0.11, 0.349 + hh / 2), (0.075, 0.1, hh), ("MH_PackRed", "MH_PackYellow", "MH_PackBlue", "MH_Cardboard")[i], 0.002)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


def _mug(p, X, m):
    p.lathe([(0, 0), (0.036, 0), (0.04, 0.005), (0.04, 0.095), (0.036, 0.095), (0.036, 0.01), (0, 0.008)], m, 18, X)
    p.tube([(0.04, 0, 0.075), (0.066, 0, 0.07), (0.068, 0, 0.035), (0.04, 0, 0.025)], 0.0055, m, 8, mat=X)


@piece("Mug_A", 0.35, 0.5)
def _(p):
    _mug(p, Matrix.Identity(4), "MH_CeramicTeal")
    p.cube_col((0, 0, 0.048), (0.08, 0.08, 0.095))


@piece("Plate_A", 0.5, 0.5)
def _(p):
    p.lathe([(0, 0), (0.07, 0), (0.13, 0.016), (0.128, 0.02), (0.068, 0.005), (0, 0.005)], "MH_CeramicWhite", 28)
    p.cube_col((0, 0, 0.01), (0.22, 0.22, 0.02))


@piece("Pan_A", 1.6, 0.5)
def _(p):
    _pan(p, Matrix.Identity(4), 0.1, 0.1)
    p.cube_col((0, 0, 0.05), (0.2, 0.2, 0.1))


@piece("Kettle_A", 1.2, 0.5)
def _(p):
    p.lathe([(0, 0), (0.085, 0), (0.088, 0.02), (0.075, 0.16), (0.06, 0.2), (0.045, 0.205), (0, 0.215)], "MH_Steel", 26)
    p.tube([(-0.05, 0, 0.2), (-0.1, 0, 0.21), (-0.128, 0, 0.15), (-0.105, 0, 0.06), (-0.085, 0, 0.045)], 0.011, "MH_PlasticBlack", 8)
    p.tube([(0.07, 0, 0.15), (0.1, 0, 0.19)], 0.02, "MH_Steel", 10, taper=lambda t: 1 - 0.4 * t)
    p.lathe([(0, 0.0), (0.012, 0.0), (0.016, 0.014), (0, 0.02)], "MH_PlasticBlack", 12, T(0, 0, 0.212))
    p.cube_col((0, 0, 0.11), (0.18, 0.18, 0.22))


@piece("Microwave_A", 13, 0.5)
def _(p):
    p.box((0, -0.18, 0.14), (0.48, 0.34, 0.27), "MH_EnamelWhite", 0.006, 2)
    p.box((-0.06, -0.354, 0.14), (0.34, 0.014, 0.25), "MH_Screen", 0.005)
    p.box((0.175, -0.353, 0.14), (0.11, 0.012, 0.25), "MH_EnamelWhite", 0.004)
    for z in (0.18, 0.09):
        p.cyl((0.175, -0.358, z), (0.175, -0.378, z), 0.022, "MH_PlasticBlack", 16, rim=0.003)
    p.cube_col((0, -0.18, 0.14), (0.48, 0.35, 0.28))


@piece("Cooker_A", 48, 0.7)
def _(p, w=0.55, d=0.58, h=0.9):
    E = "MH_EnamelWhite"
    p.box((0, -d / 2, h / 2 + 0.03), (w, d, h - 0.08), E, 0.008, 2)
    p.box((0, -d / 2, 0.035), (w - 0.03, d - 0.05, 0.07), "MH_PlasticBlack", 0)
    p.box((0, -0.015, h + 0.16), (w, 0.03, 0.34), E, 0.008, 2)
    p.box((0, -d - 0.012, 0.42), (w - 0.02, 0.03, 0.5), E, 0.008, 2)
    p.box((0, -d - 0.028, 0.44), (w - 0.15, 0.004, 0.27), "MH_Screen", 0.002)
    p.tube([(-w / 2 + 0.06, -d - 0.02, 0.635), (-w / 2 + 0.06, -d - 0.06, 0.635), (w / 2 - 0.06, -d - 0.06, 0.635), (w / 2 - 0.06, -d - 0.02, 0.635)], 0.009, "MH_Chrome", 8)
    p.box((0, -d - 0.012, 0.125), (w - 0.02, 0.026, 0.08), E, 0.006)
    p.box((0, -d - 0.008, 0.76), (w, 0.034, 0.13), E, 0.008, 2)
    for i in range(5):
        x = -w / 2 + 0.07 + i * (w - 0.14) / 4
        p.cyl((x, -d - 0.02, 0.765), (x, -d - 0.05, 0.765), 0.019, "MH_PlasticBlack", 16, rim=0.004)
    for x, y, r in ((-0.13, -0.16, 0.075), (0.13, -0.16, 0.095), (-0.13, -0.42, 0.095), (0.13, -0.42, 0.075)):
        for q in (1.0, 0.7, 0.4):
            pts = [(x + r * q * math.cos(a), y + r * q * math.sin(a), h - 0.0) for a in [k * TAU / 20 for k in range(20)]]
            p.tube(pts, 0.0075, "MH_CastIron", 6, closed=True)
        p.lathe([(r + 0.018, 0.0), (r + 0.014, 0.004), (r, -0.006), (0, -0.01)], "MH_Chrome", 22, T(x, y, h - 0.008))
    p.cube_col((0, -d / 2, h / 2), (w, d, h))
    p.cube_col((0, -0.015, h + 0.16), (w, 0.03, 0.34))


def _fridge(p, kids, w=0.56, d=0.58, h=1.66):
    E = "MH_EnamelWhite"
    p.box((0, -d / 2 + 0.03, h / 2 + 0.02), (w, d - 0.07, h - 0.05), E, 0.012, 2)
    p.box((0, -d + 0.035, 0.4), (w, 0.055, 0.68), E, 0.018, 3)
    p.box((0, -d + 0.035, 1.205), (w, 0.055, 0.9), E, 0.018, 3)
    for z0, z1 in ((0.44, 0.7), (0.8, 1.1)):
        p.box((-w / 2 + 0.05, -d - 0.008, (z0 + z1) / 2), (0.022, 0.03, z1 - z0), "MH_Steel", 0.006, 2)
    p.box((0, -0.012, 0.5), (w - 0.06, 0.02, 0.9), "MH_PlasticBlack", 0.004)
    for i in range(12):
        p.tube([(-w / 2 + 0.05, 0.0, 0.62 + i * 0.075), (w / 2 - 0.05, 0.0, 0.62 + i * 0.075)], 0.003, "MH_PlasticBlack", 4)
    if kids:
        p.card((0.06, -d + 0.0055, 1.38), 0.2, 0.2, "MH_Pictures", 4, thick=0.0012)
        p.card((-0.07, -d + 0.005, 1.17), 0.18, 0.18, "MH_Pictures", 5, thick=0.0012)
    p.card((0.12, -d + 0.005, 1.14), 0.1, 0.14, "MH_Pictures", 15, thick=0.0012)
    for x, z, m in ((0.06, 1.47, "MH_PlasticRed"), (-0.07, 1.25, "MH_PlasticBlue"), (0.12, 1.2, "MH_PlasticYellow"))[0 if kids else 1:]:
        p.cyl((x, -d + 0.005, z), (x, -d - 0.006, z), 0.012, m, 12, rim=0.003)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("Fridge_A", 62, 0.35)
def _(p):
    _fridge(p, False)


@piece("Fridge_Kids", 62, 0.35)
def _(p):
    _fridge(p, True)


@piece("Washer_A", 68, 0.4)
def _(p, w=0.595, d=0.56, h=0.85):
    E = "MH_EnamelWhite"
    p.box((0, -d / 2, h / 2 + 0.01), (w, d, h - 0.02), E, 0.01, 2)
    p.lathe([(0.0, -0.008), (0.12, -0.004), (0.135, 0.012), (0.15, 0.03), (0.175, 0.03), (0.185, 0.0)][::-1], "MH_Chrome", 32, T(0, -d, 0.42) @ rotx(90))
    p.lathe([(0, 0.022), (0.08, 0.014), (0.132, 0.0)][::-1], "MH_Screen", 28, T(0, -d - 0.006, 0.42) @ rotx(90))
    p.box((0, -d - 0.004, 0.765), (w - 0.02, 0.012, 0.11), E, 0.004)
    p.box((-0.18, -d - 0.012, 0.765), (0.17, 0.012, 0.085), E, 0.004)
    p.cyl((0.12, -d - 0.01, 0.765), (0.12, -d - 0.034, 0.765), 0.03, "MH_Steel", 22, rim=0.004)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("Table_A", 20, 0.5)
def _(p, w=1.12, d=0.72, h=0.75):
    # origin: the middle of its footprint
    W = "MH_WoodPine"
    p.box((0, 0, h - 0.014), (w, d, 0.028), W, 0.006, 2)
    for s in (-1, 1):
        p.box((0, s * (d / 2 - 0.06), h - 0.075), (w - 0.16, 0.02, 0.095), W, 0.002)
        p.box((s * (w / 2 - 0.06), 0, h - 0.075), (0.02, d - 0.16, 0.095), W, 0.002)
        for q in (-1, 1):
            p.lathe([(0, 0), (0.018, 0), (0.026, 0.05), (0.02, 0.08), (0.03, 0.3), (0.022, 0.5), (0.03, 0.56), (0.024, 0.6), (0, 0.6)], W, 14, T(s * (w / 2 - 0.06), q * (d / 2 - 0.06), 0))
            p.box((s * (w / 2 - 0.06), q * (d / 2 - 0.06), 0.66), (0.055, 0.055, 0.13), W, 0.004)
    p.cube_col((0, 0, h - 0.06), (w, d, 0.12))
    for s in (-1, 1):
        for q in (-1, 1):
            p.cube_col((s * (w / 2 - 0.06), q * (d / 2 - 0.06), 0.32), (0.06, 0.06, 0.64))


@piece("Chair_A", 4.5, 0.5)
def _(p):
    # a turned kitchen chair; origin: the middle of its footprint, its back to +Y
    W = "MH_WoodPine"
    p.soft((0, -0.01, 0.445), (0.41, 0.4, 0.034), W, 0.016, n=[14, 14, 3], sag=0.008, wrinkle=0, grain=1)
    for s in (-1, 1):
        p.lathe([(0, 0), (0.012, 0), (0.018, 0.12), (0.013, 0.15), (0.02, 0.3), (0.013, 0.44), (0, 0.44)], W, 12, T(s * 0.185, -0.175, 0) @ roty(-s * 4) @ rotx(-4))
        p.cyl((s * 0.19, 0.2, 0), (s * 0.165, 0.16, 0.44), 0.013, W, 10, r2=0.017)
        p.cyl((s * 0.165, 0.165, 0.44), (s * 0.185, 0.235, 0.9), 0.014, W, 10, r2=0.012)
    p.cyl((-0.18, -0.17, 0.16), (0.18, -0.17, 0.16), 0.009, W, 8)
    for s in (-1, 1):
        p.cyl((s * 0.18, -0.17, 0.2), (s * 0.18, 0.18, 0.2), 0.009, W, 8)
    p.sheet(lambda u, v: ((u - 0.5) * 0.4, 0.21 + 0.03 * v + 0.045 * (1 - ((u - 0.5) * 2) ** 2), 0.83 + v * 0.1 + 0.02 * (1 - ((u - 0.5) * 2) ** 2)), 14, 3, W, 0.02, 0.1, 0.4)
    for i in range(5):
        x = -0.11 + i * 0.055
        p.cyl((x, 0.165, 0.455), (x * 1.1, 0.245, 0.845), 0.0075, W, 8)
    p.cube_col((0, -0.005, 0.23), (0.4, 0.4, 0.46))
    p.cube_col((0, 0.21, 0.68), (0.4, 0.07, 0.48))


@piece("Chair_B", 5, 0.45)
def _(p):
    # bent chromed tube and padded vinyl, 1970s; origin: the middle of its footprint, its back to +Y
    for s in (-1, 1):
        p.tube([(s * 0.19, -0.2, 0.01), (s * 0.19, -0.19, 0.25), (s * 0.185, -0.17, 0.42), (s * 0.185, -0.14, 0.435), (s * 0.185, 0.1, 0.435), (s * 0.185, 0.17, 0.45), (s * 0.185, 0.21, 0.6), (s * 0.18, 0.25, 0.84)], 0.0115, "MH_Chrome", 10)
        p.tube([(s * 0.185, 0.02, 0.42), (s * 0.185, 0.14, 0.3), (s * 0.19, 0.22, 0.01)], 0.0115, "MH_Chrome", 10)
        for y in (-0.2, 0.22):
            p.cyl((s * 0.19, y, 0), (s * 0.19, y, 0.025), 0.015, "MH_Rubber", 10)
    p.soft((0, -0.01, 0.465), (0.4, 0.4, 0.055), "MH_Vinyl", 0.026, puff=0.01)
    p.soft((0, 0.232, 0.74), (0.4, 0.045, 0.24), "MH_Vinyl", 0.021, puff=0.012, mat=T(0, 0.23, 0.74) @ rotx(-9) @ T(0, -0.23, -0.74))
    p.cube_col((0, 0, 0.24), (0.4, 0.42, 0.48))
    p.cube_col((0, 0.23, 0.68), (0.4, 0.06, 0.38))


@piece("HighChair_A", 6, 0.5)
def _(p):
    W = "MH_WoodPine"
    for s in (-1, 1):
        p.cyl((s * 0.23, -0.24, 0), (s * 0.16, -0.12, 0.58), 0.014, W, 10)
        p.cyl((s * 0.23, 0.24, 0), (s * 0.16, 0.12, 0.98), 0.014, W, 10)
        p.box((s * 0.18, -0.02, 0.74), (0.02, 0.28, 0.03), W, 0.005)
        p.cyl((s * 0.21, -0.2, 0.2), (s * 0.21, 0.2, 0.2), 0.009, W, 8)
    p.box((0, 0, 0.58), (0.33, 0.29, 0.024), W, 0.006)
    p.soft((0, 0.115, 0.82), (0.3, 0.035, 0.28), "MH_VinylYellow", 0.016, puff=0.008)
    p.soft((0, -0.01, 0.605), (0.3, 0.26, 0.035), "MH_VinylYellow", 0.016, puff=0.008)
    p.box((0, -0.24, 0.775), (0.42, 0.24, 0.018), "MH_PlasticWhite", 0.008, 3)
    p.cyl((-0.21, -0.2, 0.2), (0.21, -0.2, 0.2), 0.009, W, 8)
    p.cube_col((0, 0, 0.32), (0.46, 0.48, 0.64))
    p.cube_col((0, -0.06, 0.78), (0.42, 0.5, 0.3))


@piece("Stool_A", 3, 0.5)
def _(p):
    p.cyl((0, 0, 0.6), (0, 0, 0.635), 0.16, "MH_WoodPine", 26, rim=0.009)
    for k in range(4):
        a = k * TAU / 4 + 0.785
        p.cyl((0.2 * math.cos(a), 0.2 * math.sin(a), 0), (0.11 * math.cos(a), 0.11 * math.sin(a), 0.6), 0.013, "MH_WoodPine", 10)
    p.tube([(0.168 * math.cos(a), 0.168 * math.sin(a), 0.22) for a in [k * TAU / 24 for k in range(24)]], 0.007, "MH_Steel", 6, closed=True)
    p.cube_col((0, 0, 0.32), (0.32, 0.32, 0.64))


@piece("Bottle_A", 0.6, 0.4)
def _(p):
    p.lathe([(0, 0), (0.036, 0), (0.037, 0.005), (0.037, 0.18), (0.03, 0.21), (0.014, 0.24), (0.013, 0.3), (0.016, 0.3), (0.016, 0.31), (0, 0.312)], "MH_BottleGreen", 18)
    p.cube_col((0, 0, 0.12), (0.074, 0.074, 0.24))


@piece("Can_A", 0.05, 0.4)
def _(p):
    p.lathe([(0, 0), (0.028, 0), (0.033, 0.008), (0.033, 0.108), (0.027, 0.115), (0, 0.113)], "MH_CanPrint", 16)
    p.cube_col((0, 0, 0.057), (0.064, 0.064, 0.115))


@piece("PizzaBox_A", 0.3, 0.6)
def _(p):
    p.box((0, 0, 0.018), (0.34, 0.34, 0.035), "MH_CardboardPlain", 0.002)
    p.sheet(lambda u, v: ((u - 0.5) * 0.34, 0.17 + v * 0.3, 0.036 + v * 0.16), 2, 2, "MH_CardboardPlain", 0.003, 0.34, 0.34)
    p.cube_col((0, 0, 0.018), (0.34, 0.34, 0.036))


@piece("Cereal_A", 0.4, 0.5)
def _(p):
    p.box((0, 0, 0.15), (0.2, 0.065, 0.3), "MH_PackYellow", 0.002)
    p.card((0, -0.034, 0.17), 0.16, 0.16, "MH_Pictures", 11, thick=0.0006)
    p.cube_col((0, 0, 0.15), (0.2, 0.065, 0.3))


@piece("Toaster_A", 1.6, 0.5)
def _(p):
    p.soft((0, 0, 0.1), (0.29, 0.17, 0.18), "MH_Steel", 0.035, n=[12, 8, 8], wrinkle=0)
    p.box((0, 0, 0.012), (0.27, 0.15, 0.022), "MH_PlasticBlack", 0.004)
    for y in (-0.032, 0.032):
        p.box((0, y, 0.1905), (0.2, 0.022, 0.003), "MH_PlasticBlack", 0)
    p.box((0.148, 0.0, 0.13), (0.02, 0.03, 0.012), "MH_PlasticBlack", 0.003)
    p.cyl((0.146, 0.0, 0.06), (0.156, 0.0, 0.06), 0.014, "MH_PlasticBlack", 14, rim=0.002)
    p.cube_col((0, 0, 0.095), (0.29, 0.17, 0.19))


@piece("Boiler_A", 34, 0.8)
def _(p, w=0.42, d=0.3, h=0.72):
    # a wall-hung gas boiler, its pipes going down the wall; origin at the bottom of its back edge
    p.box((0, -d / 2, h / 2), (w, d, h), "MH_EnamelWhite", 0.012, 2)
    p.box((0, -d - 0.004, 0.11), (w - 0.03, 0.01, 0.16), "MH_PlasticWhite", 0.004)
    p.box((-0.07, -d - 0.0105, 0.125), (0.09, 0.003, 0.035), "MH_Screen", 0.001)
    for x in (0.05, 0.12):
        p.cyl((x, -d - 0.008, 0.115), (x, -d - 0.024, 0.115), 0.017, "MH_PlasticBlack", 16, rim=0.003)
    p.lathe([(0.0, 0.0), (0.02, 0.0), (0.02, 0.006), (0, 0.007)], "MH_Steel", 16, T(0.0, -d - 0.008, 0.06) @ rotx(90))
    p.cyl((0, -d / 2, h), (0, -d / 2, h + 0.09), 0.05, "MH_PlasticWhite", 18)
    p.tube([(0, -d / 2, h + 0.09), (0, -d / 2 + 0.02, h + 0.14), (0, -0.05, h + 0.155), (0, 0.0, h + 0.155)], 0.05, "MH_PlasticWhite", 16)
    for i, (x, m, ln) in enumerate(((-0.13, "MH_Copper", 0.5), (-0.07, "MH_Copper", 0.62), (0.0, "MH_Copper", 0.42), (0.07, "MH_Copper", 0.62), (0.13, "MH_PlasticWhite", 0.35))):
        p.tube([(x, -0.09, 0.0), (x, -0.09, -0.08), (x, -0.045, -0.14), (x, -0.035, -0.2), (x, -0.035, -ln)], 0.011 if i < 4 else 0.013, m, 10)
        p.cyl((x, -0.09, -0.035), (x, -0.09, -0.01), 0.016, "MH_Brass", 6)
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("Socket_Double", 0.2, 0.9)
def _(p):
    # a switched double socket, square pins; origin at its middle on the wall
    W = "MH_PlasticWhite"
    p.box((0, -0.0045, 0), (0.146, 0.009, 0.086), W, 0.003, 2)
    for s in (-1, 1):
        x = s * 0.037
        p.box((x + 0.0, -0.0094, 0.012), (0.0085, 0.0008, 0.0065), "MH_PlasticBlack", 0)
        for q in (-1, 1):
            p.box((x + q * 0.011, -0.0094, -0.010), (0.007, 0.0008, 0.0045), "MH_PlasticBlack", 0)
        p.box((s * 0.013, -0.0105, 0.026), (0.011, 0.005, 0.019), W, 0.0015, mat=T(s * 0.013, -0.0095, 0.026) @ rotx(8) @ T(-s * 0.013, 0.0095, -0.026))
        p.box((s * 0.013, -0.0128, 0.0335), (0.008, 0.0006, 0.0025), "MH_PlasticRed", 0)
        p.cyl((s * 0.06, -0.009, 0.0), (s * 0.06, -0.0098, 0.0), 0.003, "MH_Steel", 8)


@piece("Switch_Light", 0.1, 0.9)
def _(p):
    W = "MH_PlasticWhite"
    p.box((0, -0.0045, 0), (0.086, 0.009, 0.086), W, 0.003, 2)
    p.box((0, -0.0105, 0), (0.012, 0.006, 0.024), W, 0.002, mat=T(0, -0.009, 0) @ rotx(-9) @ T(0, 0.009, 0))
    for s in (-1, 1):
        p.cyl((s * 0.03, -0.009, 0), (s * 0.03, -0.0098, 0), 0.003, "MH_Steel", 8)


# ------------------------------------------------------------------ bathroom
@piece("Bath_A", 60, 0.8)
def _(p, l=1.68, w=0.7, h=0.54):
    # long side against the wall: the back edge is one long side
    C, bm = "MH_CeramicBath", p.bm
    n = 40
    def ring(a, b, z, k):
        out = []
        for i in range(n):
            t = TAU * i / n
            c, s = math.cos(t), math.sin(t)
            e = 2.0 / k
            out.append(bm.verts.new((a * math.copysign(abs(c) ** e, c), -w / 2 + b * math.copysign(abs(s) ** e, s), z)))
        return out
    A, B = l / 2, w / 2
    prof = [(A, B, h - 0.03, 14), (A, B, h - 0.006, 14), (A - 0.006, B - 0.006, h, 12), (A - 0.05, B - 0.045, h, 7), (A - 0.062, B - 0.058, h - 0.008, 6),
            (A - 0.09, B - 0.085, h - 0.12, 5), (A - 0.14, B - 0.115, 0.2, 4.4), (A - 0.2, B - 0.15, 0.145, 4), (A - 0.3, B - 0.22, 0.13, 3.4)]
    rings = [ring(*q) for q in prof]
    fs = [bm.faces.new((rings[r][i], rings[r][(i + 1) % n], rings[r + 1][(i + 1) % n], rings[r + 1][i])) for r in range(len(prof) - 1) for i in range(n)]
    fs.append(bm.faces.new(rings[-1]))
    for f in fs:
        f.normal_update()
    p._finish(fs, C, 0)
    p.box((0, -w + 0.012, (h - 0.035) / 2), (l - 0.02, 0.016, h - 0.035), "MH_BathPanel", 0.004)
    p.box((0, -w + 0.012, 0.035), (l - 0.02, 0.022, 0.06), "MH_BathPanel", 0.003)
    for s in (-1, 1):
        p.box((s * (l / 2 - 0.012), -w / 2, (h - 0.035) / 2), (0.016, w - 0.03, h - 0.035), "MH_BathPanel", 0.003)
        p.cyl((-l / 2 + 0.035, -w / 2 + s * 0.09, h), (-l / 2 + 0.035, -w / 2 + s * 0.09, h + 0.055), 0.014, "MH_Chrome", 12)
        p.lathe([(0, 0.0), (0.026, 0.004), (0.028, 0.02), (0.012, 0.028), (0, 0.028)], "MH_Chrome", 12, T(-l / 2 + 0.035, -w / 2 + s * 0.09, h + 0.05))
        p.tube([(-l / 2 + 0.035, -w / 2 + s * 0.09, h + 0.035), (-l / 2 + 0.09, -w / 2 + s * 0.09, h + 0.04), (-l / 2 + 0.115, -w / 2 + s * 0.09, h + 0.015)], 0.011, "MH_Chrome", 10)
    p.cyl((-0.35, -w / 2, 0.132), (-0.35, -w / 2, 0.137), 0.028, "MH_Chrome", 18)
    for s in (-1, 1):
        p.cube_col((0, -w / 2 + s * (w / 2 - 0.05), h / 2), (l, 0.1, h))
        p.cube_col((s * (l / 2 - 0.06), -w / 2, h / 2), (0.12, w, h))
    p.cube_col((0, -w / 2, 0.07), (l, w, 0.14))


@piece("Toilet_A", 30, 0.8)
def _(p):
    C = "MH_CeramicBath"
    p.box((0, -0.09, 0.58), (0.44, 0.17, 0.36), C, 0.02, 3)
    p.box((0, -0.09, 0.775), (0.46, 0.19, 0.03), C, 0.01, 3)
    p.tube([(-0.17, -0.18, 0.7), (-0.17, -0.21, 0.7), (-0.1, -0.215, 0.69)], 0.008, "MH_Chrome", 8)
    bm, n = p.bm, 30
    def ring(a, b0, b1, z):
        return [bm.verts.new((a * math.cos(TAU * i / n), -0.42 + (b0 if math.sin(TAU * i / n) > 0 else b1) * math.sin(TAU * i / n), z)) for i in range(n)]
    prof = [(0.11, 0.16, 0.13, 0.0), (0.115, 0.165, 0.135, 0.03), (0.1, 0.15, 0.12, 0.14), (0.13, 0.17, 0.17, 0.26), (0.175, 0.2, 0.225, 0.36), (0.182, 0.205, 0.235, 0.395),
            (0.14, 0.14, 0.18, 0.4), (0.13, 0.13, 0.17, 0.36), (0.07, 0.07, 0.08, 0.2), (0.03, 0.03, 0.03, 0.18)]
    rs = [ring(*q) for q in prof]
    fs = [bm.faces.new((rs[r][i], rs[r][(i + 1) % n], rs[r + 1][(i + 1) % n], rs[r + 1][i])) for r in range(len(prof) - 1) for i in range(n)]
    fs += [bm.faces.new(rs[0][::-1]), bm.faces.new(rs[-1])]
    for f in fs:
        f.normal_update()
    p._finish(fs, C, 2)
    p.box((0, -0.2, 0.38), (0.24, 0.12, 0.05), C, 0.015, 2)
    seat = [(0.165 * math.cos(a), -0.42 + (0.19 if math.sin(a) > 0 else 0.215) * math.sin(a), 0.412) for a in [TAU * i / 30 for i in range(30)]]
    p.tube(seat, 0.017, "MH_PlasticWhite", 8, closed=True)
    # the lid is up against the cistern
    q = [(0.17 * math.cos(a), 0.20 * math.sin(a)) for a in [TAU * i / 28 for i in range(28)]]
    a = [bm.verts.new((x, -0.205 - 0.03 * (y + 0.2), 0.62 + y)) for x, y in q]
    b = [bm.verts.new((x, -0.190 - 0.03 * (y + 0.2), 0.62 + y)) for x, y in q]
    fs = [bm.faces.new(a), bm.faces.new(b[::-1])] + [bm.faces.new((a[i], b[i], b[(i + 1) % 28], a[(i + 1) % 28])) for i in range(28)]
    import bmesh
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for f in fs:
        f.normal_update()
    p._finish(fs, "MH_PlasticWhite", 2)
    p.cube_col((0, -0.09, 0.58), (0.46, 0.19, 0.42))
    p.cube_col((0, -0.4, 0.2), (0.36, 0.46, 0.4))


@piece("Basin_A", 22, 0.8)
def _(p):
    C, bm, n = "MH_CeramicBath", p.bm, 36
    def ring(a, b, y, z, k=2.0):
        out = []
        for i in range(n):
            t = TAU * i / n
            c, s = math.cos(t), math.sin(t)
            e = 2.0 / k
            out.append(bm.verts.new((a * math.copysign(abs(c) ** e, c), y + b * math.copysign(abs(s) ** e, s), z)))
        return out
    prof = [(0.12, 0.1, -0.17, 0.6), (0.2, 0.17, -0.2, 0.68), (0.268, 0.215, -0.22, 0.76), (0.275, 0.222, -0.222, 0.8), (0.268, 0.215, -0.222, 0.812, 3.2), (0.215, 0.15, -0.25, 0.81, 2.6),
            (0.205, 0.142, -0.25, 0.8, 2.5), (0.17, 0.11, -0.25, 0.71), (0.06, 0.05, -0.25, 0.675)]
    prof = [q if len(q) == 5 else (*q, 3.0) for q in prof]
    rs = [ring(*q) for q in prof]
    fs = [bm.faces.new((rs[r][i], rs[r][(i + 1) % n], rs[r + 1][(i + 1) % n], rs[r + 1][i])) for r in range(len(prof) - 1) for i in range(n)]
    fs += [bm.faces.new(rs[0][::-1]), bm.faces.new(rs[-1])]
    for f in fs:
        f.normal_update()
    p._finish(fs, C, 2)
    p.lathe([(0, 0), (0.1, 0), (0.105, 0.02), (0.075, 0.12), (0.068, 0.4), (0.09, 0.62), (0, 0.62)], C, 22, T(0, -0.14, 0) , squash=(1.0, 0.9))
    for s in (-1, 1):
        p.cyl((s * 0.09, -0.06, 0.81), (s * 0.09, -0.06, 0.86), 0.011, "MH_Chrome", 10)
        p.lathe([(0, 0), (0.022, 0.003), (0.024, 0.016), (0.01, 0.024), (0, 0.024)], "MH_Chrome", 12, T(s * 0.09, -0.06, 0.857))
        p.tube([(s * 0.09, -0.06, 0.842), (s * 0.085, -0.11, 0.846), (s * 0.083, -0.128, 0.83)], 0.009, "MH_Chrome", 8)
    p.cube_col((0, -0.22, 0.72), (0.54, 0.44, 0.2))
    p.cube_col((0, -0.14, 0.31), (0.2, 0.2, 0.62))


@piece("Bathroom_Cabinet", 6, 0.6)
def _(p):
    # origin at the bottom of its back edge; the mirror door hangs open
    W = "MH_WoodWhite"
    w, d, h = 0.5, 0.13, 0.55
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.006), -d / 2, h / 2), (0.012, d, h), W, 0.001)
    for z in (0.006, 0.2, 0.37, h - 0.006):
        p.box((0, -d / 2, z), (w - 0.024, d - 0.004, 0.01), W, 0.001)
    p.box((0, -0.003, h / 2), (w, 0.005, h), W, 0)
    X = T(-w / 2, -d, 0) @ rotz(-62) @ T(w / 2, d, 0)
    p.box((-w / 4, -d - 0.008, h / 2), (w / 2 - 0.003, 0.014, h), W, 0.002, mat=X)
    p.box((-w / 4, -d - 0.0165, h / 2), (w / 2 - 0.012, 0.003, h - 0.012), "MH_Mirror", 0.001, mat=X)
    p.box((w / 4, -d - 0.008, h / 2), (w / 2 - 0.003, 0.014, h), W, 0.002)
    p.box((w / 4, -d - 0.0165, h / 2), (w / 2 - 0.012, 0.003, h - 0.012), "MH_Mirror", 0.001)
    r = p.rng
    for i, z in enumerate((0.011, 0.205, 0.375, 0.011, 0.205)):
        x = (-0.19, -0.12, -0.16, -0.08, -0.2)[i]
        hh = r.uniform(0.07, 0.13)
        p.lathe([(0, 0), (0.019, 0), (0.02, hh * 0.75), (0.009, hh * 0.85), (0.011, hh), (0, hh)], ("MH_PlasticWhite", "MH_PlasticBlue", "MH_BottleBrown", "MH_PlasticRed", "MH_PlasticGreen")[i], 12, T(x, -0.07, z))
    p.cube_col((0, -d / 2, h / 2), (w, d, h))


@piece("TowelRail_A", 3, 0.6)
def _(p):
    # origin at the middle of the bar on the wall
    for s in (-1, 1):
        p.lathe([(0, 0), (0.022, 0), (0.022, 0.006), (0.008, 0.012), (0.008, 0.07), (0, 0.07)], "MH_Chrome", 14, T(s * 0.28, 0, 0) @ rotx(90))
    p.cyl((-0.29, -0.065, 0), (0.29, -0.065, 0), 0.008, "MH_Chrome", 10)


def _towel(p, w, front, back, m, seed, r=0.012, shear=0.0):
    """Hangs over a rail through the origin along X, plumb. shear: how far a metre of drop runs along X."""
    ln = front + back
    def fn(u, v):
        s = v * ln - back
        q = (u - 0.5) * w
        f = 0.012 * math.sin(u * 13 + seed) * min(1.0, abs(s) * 4)
        a = r * math.pi / 2
        if s < -a:
            y, z = r + f * 0.6, s + a
        elif s > a:
            y, z = -r + f, -(s - a)
        else:
            t = s / r
            y, z = -r * math.sin(t), r * math.cos(t) - 0.0
        return (q * (1 - 0.05 * min(1, abs(s) * 2)) - shear * min(0.0, z), y, z)
    p.sheet(lambda u, v: fn(u, v), 18, 30, m, 0.007, w, ln)


@piece("Towel_A", 0.5, 0.9)
def _(p):
    _towel(p, 0.46, 0.62, 0.4, "MH_FabTowel", 1.0)


for _n, _s in (("Towel_GableL", 0.1763), ("Towel_GableR", -0.1763)):
    @piece(_n, 0.5, 0.9)
    def _(p, s=_s):
        # for a rail on a wall that leans along its own length
        _towel(p, 0.46, 0.62, 0.4, "MH_FabTowel", 1.0, shear=s)


@piece("ShowerCurtain_A", 1.0, 0.9)
def _(p):
    # hangs from a rail along X through the origin
    r = p.rng
    def fn(u, v):
        a = u * 1.1
        k = 0.4 + 0.6 * v
        return ((u - 0.5) * 0.92 + 0.008 * math.sin(u * 60), 0.036 * math.sin(u * 62) * k + 0.02 * math.sin(u * 17 + v * 2.2), -0.03 - v * 1.72 - 0.015 * math.sin(u * 9))
    p.sheet(fn, 80, 14, "MH_ShowerPrint", 0.002, 1.6, 1.72)
    for i in range(10):
        x = -0.45 + i * 0.1
        p.tube([(x, 0.017 * math.cos(a), 0.017 * math.sin(a) - 0.004) for a in [k * TAU / 10 for k in range(10)]], 0.0022, "MH_Chrome", 5, closed=True)


@piece("CurtainRail_A", 2, 0.6)
def _(p, w=1.7):
    # origin at the middle of the pole on the wall
    p.cyl((-w / 2, -0.085, 0), (w / 2, -0.085, 0), 0.0125, "MH_WoodDark", 12)
    for s in (-1, 1):
        p.lathe([(0, 0.0), (0.014, 0.0), (0.017, 0.012), (0.03, 0.035), (0.018, 0.062), (0, 0.068)], "MH_WoodDark", 14, T(s * w / 2, -0.085, 0) @ roty(s * 90))
        p.tube([(s * (w / 2 - 0.12), 0.0, -0.01), (s * (w / 2 - 0.12), -0.05, -0.014), (s * (w / 2 - 0.12), -0.085, -0.016)], 0.008, "MH_WoodDark", 8)


def _curtain(p, w, h, m, back, seed, folds=6, shear=0.0, depth=0.05, gap=0.0):
    """One curtain hanging from its pole through the origin, pole along X. shear: how far a metre of drop runs along X."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(5)]
    def fn(u, v):
        u = 1.0 - u                                   # its face to the room, its lining to the window
        x = (u - 0.5) * w * (1.0 - 0.12 * math.sin(v * math.pi * 0.7)) + shear * v * h
        a = u * folds * TAU
        y = depth * (0.45 + 0.55 * v ** 0.6) * math.sin(a + 0.6 * math.sin(v * 3 + ph[0])) + 0.018 * math.sin(a * 0.5 + v * 4 + ph[1]) * v
        z = -0.02 - v * h - 0.012 * math.sin(u * 7 + ph[2]) * v
        return (x, y, z)
    p.sheet(fn, folds * 11, 22, m, 0.003, w * 1.9, h, back=back)
    for i in range(folds * 2):
        x = (i + 0.5) / (folds * 2) - 0.5
        p.tube([(x * w, 0.018 * math.cos(q), 0.018 * math.sin(q) - 0.004) for q in [k * TAU / 10 for k in range(10)]], 0.0025, "MH_Brass", 5, closed=True)


@piece("Curtain_Short", 1.5, 0.9)
def _(p):
    _curtain(p, 0.5, 1.62, "MH_FabCurtain", "MH_FabCream", 3)


@piece("Curtain_Long", 2.4, 0.9)
def _(p):
    _curtain(p, 0.62, 2.26, "MH_FabCurtain", "MH_FabCream", 5, folds=7)


for _n, _s in (("Curtain_GableL", 0.1763), ("Curtain_GableR", -0.1763)):
    @piece(_n, 1.5, 0.9)
    def _(p, s=_s):
        # for a window in a wall that leans along its own length: the pole tilts with the wall, the cloth hangs true
        _curtain(p, 0.5, 1.62, "MH_FabCurtain", "MH_FabCream", 3, shear=s)


@piece("NetCurtain_A", 0.4, 0.9)
def _(p):
    _curtain(p, 1.25, 1.5, "MH_FabNet", "MH_FabNet", 9, folds=13, depth=0.02)


@piece("Blind_A", 2, 0.6)
def _(p, w=1.24, h=0.8):
    # a venetian blind, stuck half way down and crooked; origin at the middle of its top rail
    p.box((0, -0.03, -0.015), (w, 0.04, 0.03), "MH_PlasticCream", 0.004)
    n = 26
    for i in range(n):
        z = -0.045 - i * h / n
        k = (i / n) ** 2 * 0.07
        p.sheet(lambda u, v, z=z, k=k: ((u - 0.5) * w, -0.03 + (v - 0.5) * 0.026, z - k * u + 0.006 * (v - 0.5) * 2 + 0.002 * (1 - (2 * v - 1) ** 2)), 2, 2, "MH_PlasticCream", 0.0008, w, 0.03)
    for x in (-0.45, 0.0, 0.45):
        p.tube([(x, -0.03, 0), (x, -0.03, -h - 0.05 - 0.07 * (x / w + 0.5))], 0.0012, "MH_FabCream", 4)
    p.cyl((-0.56, -0.05, -0.02), (-0.565, -0.055, -0.62), 0.004, "MH_PlasticCream", 6)


@piece("Radiator_A", 26, 0.8)
def _(p, w=1.0, h=0.56):
    # origin on the floor at the wall; hangs 14 cm up, with its valves and tails down into the floor
    E = "MH_EnamelWhite"
    z0 = 0.15
    for y in (-0.05, -0.105):
        n = int(w / 0.034)
        def fn(u, v, y=y, n=n):
            a = u * n * TAU
            e = min(1.0, min(v, 1 - v) * 9) * min(1.0, min(u, 1 - u) * 14)
            return ((u - 0.5) * w, y + 0.005 * math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)) * e, z0 + v * h)
        p.sheet(fn, n * 6, 10, E, 0.006, w, h)
        for z in (z0 + 0.03, z0 + h - 0.03):
            p.cyl((-w / 2, y, z), (w / 2, y, z), 0.014, E, 10)
    p.box((0, -0.078, z0 + h + 0.006), (w - 0.01, 0.085, 0.01), E, 0.003)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.002), -0.078, z0 + h / 2), (0.006, 0.08, h - 0.01), E, 0.002)
        x = s * (w / 2 + 0.045)
        p.cyl((s * (w / 2 - 0.01), -0.078, z0 + 0.03), (x, -0.078, z0 + 0.03), 0.01, "MH_Brass", 10)
        p.lathe([(0, -0.03), (0.016, -0.03), (0.018, 0.01), (0.021, 0.02), (0.021, 0.06), (0.014, 0.068), (0, 0.068)], "MH_PlasticWhite", 14, T(x, -0.078, z0 + 0.03))
        p.cyl((x, -0.078, 0), (x, -0.078, z0 + 0.01), 0.0075, "MH_Copper", 10)
    p.cube_col((0, -0.07, z0 + h / 2), (w, 0.12, h))


@piece("Pipes_Riser", 20, 0.8)
def _(p, h=2.76):
    # one storey: the cast-iron soil stack with its collar and branch, and hot and cold beside it; origin on the floor, 7 cm off the wall
    C = "MH_CastIron"
    p.cyl((0, -0.075, 0), (0, -0.075, h), 0.055, C, 20)
    for z in (0.12, 1.75):
        p.lathe([(0.055, 0.0), (0.068, 0.005), (0.07, 0.09), (0.066, 0.1), (0.055, 0.1)], C, 20, T(0, -0.075, z))
    p.tube([(0, -0.075, 0.62), (0.05, -0.12, 0.52), (0.16, -0.16, 0.42), (0.26, -0.16, 0.38)], 0.05, C, 16)
    for x, m in ((0.14, "MH_Copper"), (0.19, "MH_Copper")):
        p.cyl((x, -0.03, 0), (x, -0.03, h), 0.011, m, 10)
        for z in (0.5, 1.4, 2.3):
            p.box((x, -0.022, z), (0.034, 0.03, 0.018), "MH_Brass", 0.004)
    p.cube_col((0.05, -0.07, h / 2), (0.26, 0.14, h))


# ------------------------------------------------------------------ cloth that hangs over the broken edge
DOWN = Vector((0.0, math.sin(math.radians(10.0)), -math.cos(math.radians(10.0))))      # the world's down in the leaning block


def _over(p, w, flat, hang, m, back, thick, lift=0.0, rip=0.0, fold=0.02, br=0.05, taper=0.0, su=None, sv=None, uv0=(0.0, 0.0)):
    """Cloth lying to the south of the origin (-Y) and hanging over the edge at the origin, plumb with the world."""
    sd = p.rng.random() * 40
    arc = br * math.radians(80)
    tot = flat + arc + hang

    def fn(u, v):
        x = (u - 0.5) * w
        s = v * tot - flat
        r1 = noise.noise(Vector((x * 2.2 + sd, v * 5, 0)))
        r2 = math.sin(x * 11 + sd + v * 3)
        if s < 0:
            rk = lift * math.exp(-((s + 0.28) / 0.13) ** 2) * (0.7 + 0.6 * r1) + 0.6 * lift * math.exp(-((s + 0.62) / 0.1) ** 2) * (0.5 + r1)
            return (x + 0.02 * r1, s, 0.004 + max(0.0, rk) + 0.004 * r1)
        if s < arc:
            t = s / br
            return (x + 0.02 * r1, br * math.sin(t), 0.004 - br * (1 - math.cos(t)))
        q = (s - arc) * (1.0 - rip * abs(math.sin(x * 4 + sd)))
        k = min(1.0, q / 0.35)
        x2 = x * (1.0 - taper * k * min(1.0, q)) + 0.02 * r1
        return (x2, br * 0.985 + DOWN.y * q + fold * r2 * k + 0.03 * r1 * k, 0.004 - br * 0.826 + DOWN.z * q)
    p.sheet(fn, max(10, int(w / 0.045)), max(12, int(tot / 0.045)), m, thick, w if su is None else su, tot if sv is None else sv, back=back, uv0=uv0)


for _n, _t, _w, _f, _h in (("Rug_Roads_Over", "MH_RugRoads", 1.05, 0.95, 0.62), ("Rug_Persian_Over", "MH_RugPersian", 1.5, 1.35, 0.85)):
    @piece(_n, 6, 0.9)
    def _(p, t=_t, w=_w, f=_f, h=_h):
        _over(p, w, f, h, t, "MH_CardboardPlain", 0.009, lift=0.055, fold=0.012, su=1.0, sv=1.0)


@piece("Duvet_Over", 2.5, 0.9)
def _(p):
    # over the foot of a bed: origin at the middle of the footboard's top, the bed to +Y, the drop to -Y
    k = p.M
    p.M = k @ rotz(180)
    _over(p, 1.5, 0.75, 1.55, "MH_FabRoses", "MH_FabWhite", 0.032, lift=0.16, rip=0.22, fold=0.05, br=0.07, taper=0.22)
    p.M = k


@piece("Blanket_Over", 1.5, 0.9)
def _(p):
    _over(p, 0.8, 0.7, 1.2, "MH_FabPlaid", "MH_FabPlaid", 0.008, lift=0.05, rip=0.3, fold=0.045, br=0.05, taper=0.3)


@piece("TableCloth_A", 1, 0.9)
def _(p):
    # over two kitchen tables end to end; long side along Y
    w, l, d = 0.74, 2.28, 0.24

    def fn(u, v):
        x, y = (u - 0.5) * (w + 2 * d), (v - 0.5) * (l + 2 * d)
        ox, oy = max(0.0, abs(x) - w / 2), max(0.0, abs(y) - l / 2)
        q = max(ox, oy)
        wv = 0.02 * math.sin(y * 13 + x * 5) + 0.012 * math.sin(y * 29 + 1)
        X = math.copysign(min(abs(x), w / 2) + (0.012 + (0.5 + wv * 14) * 0.03 * min(1.0, ox / 0.1) if ox > 0 else 0), x)
        Y = math.copysign(min(abs(y), l / 2) + (0.012 + 0.02 * min(1.0, oy / 0.1) if oy > 0 else 0), y)
        return (X, Y + 0.17 * ox, 0.002 - q)
    p.sheet(fn, 40, 70, "MH_FabYellow", 0.002, w + 2 * d, l + 2 * d)


@piece("Sheet_Music", 0.05, 0.9)
def _(p):
    k = 0.004
    p.sheet(lambda u, v: ((u - 0.5) * 0.23, (v - 0.5) * 0.31, 0.002 + 0.016 * (u - 0.5) ** 2 * 4 * v), 5, 5, "MH_Pictures", 0.0008, 0.25 - 2 * k, 0.25 - 2 * k, back="MH_Paper", uv0=(0.75 + k, 0.0 + k))


# ------------------------------------------------------------------ light, pictures, doors
def _cord(p, ln, seed=0.0):
    p.lathe([(0, 0), (0.045, 0), (0.042, -0.012), (0.02, -0.03), (0, -0.032)][::-1], "MH_PlasticWhite", 18)
    p.tube([(0.002 * math.sin(i * 0.9 + seed), 0.002 * math.cos(i * 1.3), -0.02 - (ln - 0.02) * i / 8) for i in range(9)], 0.003, "MH_PlasticWhite", 6)
    p.cyl((0, 0, -ln - 0.045), (0, 0, -ln), 0.017, "MH_PlasticWhite", 12, r2=0.012)


@piece("Pendant_Globe", 0.6, 0.5)
def _(p, ln=0.55, r=0.2):
    # a paper lantern; origin at the ceiling, hangs plumb
    _cord(p, ln)
    prof = []
    n = 44
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * (0.06 + 0.88 * i / n)
        prof.append((r * math.cos(a) * (1.0 + (0.012 if i % 2 else -0.004)), r * math.sin(a)))
    p.lathe(prof, "MH_PaperShade", 30, T(0, 0, -ln - 0.12))
    p.lathe([(q[0] * 0.985, q[1]) for q in prof][::-1], "MH_PaperShade", 30, T(0, 0, -ln - 0.12))


@piece("Pendant_Shade", 0.8, 0.5)
def _(p, ln=0.5):
    _cord(p, ln, 2.0)
    q = [(0.11, 0.0), (0.2, -0.2), (0.196, -0.2), (0.106, -0.003), (0.11, 0.0)]
    p.lathe(q[::-1], "MH_Shade", 30, T(0, 0, -ln + 0.02))
    for k in range(3):
        a = k * TAU / 3
        p.tube([(0, 0, -ln - 0.01), (0.108 * math.cos(a), 0.108 * math.sin(a), -ln + 0.014)], 0.0018, "MH_Steel", 5)
    p.lathe([(0, 0.0), (0.014, 0.0), (0.016, -0.03), (0.03, -0.07), (0.022, -0.1), (0, -0.11)][::-1], "MH_Bulb", 14, T(0, 0, -ln - 0.04))


@piece("Pendant_Bulb", 0.2, 0.5)
def _(p, ln=0.7):
    _cord(p, ln, 4.0)
    p.lathe([(0, 0.0), (0.014, 0.0), (0.016, -0.03), (0.031, -0.075), (0.022, -0.105), (0, -0.113)][::-1], "MH_Bulb", 16, T(0, 0, -ln - 0.04))


@piece("Pendant_Metal", 1.4, 0.5)
def _(p, ln=0.62):
    _cord(p, ln, 1.0)
    p.lathe([(0.03, 0.03), (0.035, 0.0), (0.08, -0.03), (0.17, -0.13), (0.178, -0.135), (0.172, -0.138), (0.08, -0.04), (0.03, -0.006), (0, -0.006)][::-1], "MH_EnamelGreen", 30, T(0, 0, -ln))
    p.lathe([(0, 0.0), (0.014, 0.0), (0.03, -0.07), (0.022, -0.1), (0, -0.108)][::-1], "MH_Bulb", 14, T(0, 0, -ln - 0.02))


@piece("Pendant_Chandelier", 3, 0.5)
def _(p, ln=0.42):
    # the old couple's five-armed brass fitting, two of its glass cups gone
    p.lathe([(0, 0), (0.06, 0), (0.055, -0.015), (0.015, -0.035), (0, -0.036)][::-1], "MH_Brass", 20)
    p.cyl((0, 0, -ln), (0, 0, -0.03), 0.006, "MH_Brass", 8)
    p.lathe([(0, 0.1), (0.012, 0.09), (0.03, 0.05), (0.018, 0.02), (0.035, -0.02), (0.014, -0.06), (0.018, -0.075), (0, -0.09)][::-1], "MH_Brass", 18, T(0, 0, -ln))
    for k in range(5):
        a = k * TAU / 5 + 0.2
        ca, sa = math.cos(a), math.sin(a)
        p.tube([(0.02 * ca, 0.02 * sa, -ln), (0.09 * ca, 0.09 * sa, -ln - 0.055), (0.17 * ca, 0.17 * sa, -ln - 0.04), (0.2 * ca, 0.2 * sa, -ln + 0.02)], 0.006, "MH_Brass", 8)
        X = T(0.2 * ca, 0.2 * sa, -ln + 0.02)
        p.lathe([(0, 0), (0.024, 0.0), (0.026, 0.008), (0.012, 0.014), (0, 0.014)], "MH_Brass", 14, X)
        if k not in (1, 2):
            p.lathe([(0.02, 0.012), (0.045, 0.05), (0.052, 0.1), (0.049, 0.1), (0.042, 0.052), (0.016, 0.016)], "MH_FrostGlass", 18, X)
        p.lathe([(0, 0.014), (0.012, 0.014), (0.02, 0.05), (0.008, 0.08), (0, 0.082)], "MH_Bulb", 10, X)


def _frame(p, w, h, cell, m, t=0.022, mount=True, sheet="MH_Pictures"):
    """A framed picture against the wall; origin at its middle, on the wall."""
    p.box((0, -0.006, 0), (w - 0.01, 0.008, h - 0.01), "MH_CardboardPlain", 0)
    for s in (-1, 1):
        p.box((s * (w / 2 - t / 2), -0.011, 0), (t, 0.022, h), m, 0.004, 2)
        p.box((0, -0.011, s * (h / 2 - t / 2)), (w - 2 * t + 0.002, 0.022, t), m, 0.004, 2)
    k = 0.045 if mount else 0.0
    if mount:
        p.box((0, -0.0105, 0), (w - 2 * t, 0.002, h - 2 * t), "MH_Paper", 0)
    p.card((0, -0.0125, 0), w - 2 * t - 2 * k, h - 2 * t - 2 * k, sheet, cell, thick=0.001)
    p.cube_col((0, -0.012, 0), (w, 0.024, h))


PICS = (("Picture_Land", 0.62, 0.46, 0, "MH_WoodGold", True), ("Picture_Sea", 0.7, 0.5, 1, "MH_WoodDark", True), ("Picture_Couple", 0.24, 0.3, 2, "MH_WoodGold", True),
        ("Picture_Family", 0.3, 0.24, 3, "MH_WoodWhite", True), ("Picture_Abstract", 0.6, 0.6, 8, "MH_WoodBlack", True), ("Picture_Fern", 0.36, 0.48, 9, "MH_WoodOak", True),
        ("Picture_Map", 0.8, 0.6, 10, "MH_WoodBlack", False), ("Picture_Still", 0.5, 0.42, 11, "MH_WoodGold", False))
PICS2 = (("Picture_Lake", 0.64, 0.48, 0, "MH_WoodGold", False), ("Picture_Boats", 0.6, 0.45, 1, "MH_WoodOak", True), ("Picture_Autumn", 0.5, 0.5, 2, "MH_WoodDark", False),
         ("Picture_Snow", 0.46, 0.36, 3, "MH_WoodDark", True), ("Picture_Wedding", 0.26, 0.3, 4, "MH_WoodGold", False), ("Picture_Child", 0.2, 0.24, 5, "MH_WoodBlack", False),
         ("Picture_Group", 0.34, 0.27, 6, "MH_WoodOak", False), ("Picture_Grandad", 0.24, 0.3, 7, "MH_WoodDark", False), ("Picture_Blocks", 0.6, 0.6, 8, "MH_WoodBlack", True),
         ("Picture_Line", 0.42, 0.56, 9, "MH_WoodOak", True), ("Picture_Poppies", 0.44, 0.54, 10, "MH_WoodWhite", True), ("Picture_City", 0.8, 0.5, 11, "MH_WoodBlack", False),
         ("Picture_Steamer", 0.56, 0.44, 12, "MH_WoodDark", True), ("Picture_Wave", 0.6, 0.6, 13, "MH_WoodBlack", True), ("Picture_Cows", 0.56, 0.42, 14, "MH_WoodGold", False),
         ("Picture_Moths", 0.44, 0.44, 15, "MH_WoodBlack", False))
for _n, _w, _h, _c, _m, _k, _s in [(*q, "MH_Pictures") for q in PICS] + [(*q, "MH_Pictures2") for q in PICS2]:
    @piece(_n, 1.5, 0.5)
    def _(p, w=_w, h=_h, c=_c, m=_m, k=_k, s=_s):
        _frame(p, w, h, c, m, mount=k, sheet=s)


for _n, _w, _h, _c in (("Poster_Ferry", 0.6, 0.8, 6), ("Poster_Tide", 0.6, 0.8, 7), ("Drawing_House", 0.3, 0.24, 4), ("Drawing_Family", 0.3, 0.24, 5), ("Calendar_A", 0.3, 0.36, 12)):
    @piece(_n, 0.1, 0.8)
    def _(p, w=_w, h=_h, c=_c):
        # paper taped to the wall, one corner coming away
        cu, cv, k = (c % 4) / 4.0, 1.0 - (c // 4 + 1) / 4.0, 0.004
        def fn(u, v):
            f = max(0.0, (u + (1 - v)) - 1.45)
            return ((u - 0.5) * w - f * 0.05, -0.002 - 0.42 * w * f * f, (v - 0.5) * h + f * 0.1)
        p.sheet(fn, 10, 10, "MH_Pictures", 0.0008, 0.25 - 2 * k, 0.25 - 2 * k, back="MH_Paper", uv0=(cu + k, cv + k))
        for x, z in ((-w / 2 + 0.01, h / 2 - 0.01), (w / 2 - 0.01, h / 2 - 0.01), (-w / 2 + 0.01, -h / 2 + 0.01)):
            p.box((x, -0.0035, z), (0.05, 0.0006, 0.018), "MH_Tape", 0, mat=T(x, 0, z) @ roty(45) @ T(-x, 0, -z))


@piece("Clock_A", 0.8, 0.5)
def _(p):
    # a wall clock that stopped at ten past two; origin at its middle on the wall
    p.lathe([(0.0, 0.0), (0.145, 0.0), (0.15, 0.006), (0.15, 0.03), (0.14, 0.036), (0.13, 0.026)][::-1][::-1], "MH_PlasticRed", 34, rotx(90))
    n, r = 34, 0.131
    bm = p.bm
    vs = [bm.verts.new((r * math.cos(TAU * i / n), -0.026, r * math.sin(TAU * i / n))) for i in range(n)]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
        f.normal_update()
    p._finish([f], "MH_Pictures", 2, uvs=False, smooth=False)
    for l in f.loops:
        l[p.uv].uv = (0.25 + 0.125 + l.vert.co.x / r * 0.123, 0.0 + 0.125 + l.vert.co.z / r * 0.123)


@piece("Mirror_A", 6, 0.5)
def _(p, w=0.5, h=0.7):
    p.box((0, -0.008, 0), (w - 0.02, 0.012, h - 0.02), "MH_WoodDark", 0)
    p.box((0, -0.0155, 0), (w - 0.07, 0.003, h - 0.07), "MH_Mirror", 0.001)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.02), -0.014, 0), (0.04, 0.028, h), "MH_WoodGold", 0.01, 3)
        p.box((0, -0.014, s * (h / 2 - 0.02)), (w - 0.078, 0.028, 0.04), "MH_WoodGold", 0.01, 3)


@piece("Noticeboard_A", 3, 0.5)
def _(p, w=0.9, h=0.6):
    p.card((0, -0.014, 0), w - 0.04, h - 0.04, "MH_Pictures", 14)
    p.box((0, -0.006, 0), (w - 0.02, 0.01, h - 0.02), "MH_CardboardPlain", 0)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.012), -0.012, 0), (0.024, 0.024, h), "MH_WoodOak", 0.004)
        p.box((0, -0.012, s * (h / 2 - 0.012)), (w - 0.046, 0.024, 0.024), "MH_WoodOak", 0.004)


@piece("Door_A", 18, 0.6)
def _(p, w=0.75, h=1.96, t=0.036):
    # a four-panel inside door; origin at its hinge, at the floor; it opens towards -Y; runs along +X
    W = "MH_DoorPaint"
    p.box((w / 2, -t / 2, h / 2 + 0.008), (w, t * 0.55, h), W, 0.001)
    st = 0.105
    for y in (-t * 0.16, -t * 0.84):
        for x in (st / 2, w / 2, w - st / 2):
            p.box((x, y, h / 2 + 0.008), (st if x != w / 2 else st * 0.85, t * 0.32, h), W, 0.004, 2)
        for z, hh in ((0.11, 0.22), (0.98, 0.17), (h - 0.05, 0.11)):
            for x in (w * 0.29, w * 0.71):
                p.box((x, y, z + 0.008), (w * 0.29, t * 0.31, hh), W, 0.004, 2)
    for s, y in ((1, 0.0), (-1, -t)):
        p.box((w - 0.06, y + s * 0.003, 1.02), (0.045, 0.007, 0.16), "MH_Brass", 0.003)
        p.tube([(w - 0.06, y, 1.05), (w - 0.06, y + s * 0.045, 1.05), (w - 0.09, y + s * 0.052, 1.05), (w - 0.16, y + s * 0.05, 1.05)], 0.0085, "MH_Brass", 10)
    p.cube_col((w / 2, -t / 2, h / 2), (w, t, h))


@piece("Shelf_Wall", 6, 0.6)
def _(p, w=0.9):
    # a shelf on two brackets with what has stayed on it; origin at the middle of its back edge
    p.box((0, -0.1, 0), (w, 0.2, 0.022), "MH_WoodPine", 0.003)
    for s in (-1, 1):
        p.tube([(s * 0.3, -0.006, -0.16), (s * 0.3, -0.006, -0.018), (s * 0.3, -0.17, -0.018)], 0.006, "MH_BlackMetal", 6)
        p.tube([(s * 0.3, -0.008, -0.14), (s * 0.3, -0.15, -0.02)], 0.005, "MH_BlackMetal", 6)
    r, x = p.rng, -w / 2 + 0.03
    while x < 0.08:
        t, hh = r.uniform(0.016, 0.04), r.uniform(0.17, 0.25)
        _book(p, (x + t / 2, -0.1, 0.011 + hh / 2), (t, 0.15, hh))
        x += t + 0.001
    p.lathe([(0, 0), (0.05, 0), (0.07, 0.05), (0.055, 0.12), (0.025, 0.16), (0.032, 0.18), (0.028, 0.18), (0.02, 0.16), (0, 0.15)], "MH_CeramicTeal", 20, T(0.28, -0.1, 0.011))
    p.cube_col((0, -0.1, 0.06), (w, 0.2, 0.16))


# ------------------------------------------------------------------ people's things
@piece("Shoes_Adult", 0.9, 0.7)
def _(p):
    for s, a in ((-1, 6), (1, -9)):
        _shoe(p, T(s * 0.06, 0.012 * s, 0) @ rotz(a), 0.28, "MH_Leather")
    p.cube_col((0, 0, 0.045), (0.22, 0.29, 0.09))


@piece("Shoes_Child", 0.3, 0.7)
def _(p):
    for s, a in ((-1, 4), (1, -5)):
        _shoe(p, T(s * 0.042, 0.004 * s, 0) @ rotz(a), 0.165, "MH_ShoeRed")
    p.cube_col((0, 0, 0.032), (0.15, 0.17, 0.064))


def _shoe(p, X, ln, m):
    k = ln / 0.28
    bm, n = p.bm, 20
    def ring(z, a, b, y0):
        out = []
        for i in range(n):
            t = TAU * i / n
            y = b * math.sin(t)
            w = a * (1.0 - 0.18 * max(0, math.sin(t)) - (0.18 if -0.3 < math.sin(t) < 0.35 else 0))
            out.append(bm.verts.new((w * math.cos(t) * k, (y + y0) * k, z * k)))
        return out
    rs = [ring(0.0, 0.045, 0.135, 0), ring(0.018, 0.049, 0.14, 0), ring(0.022, 0.046, 0.137, 0), ring(0.05, 0.043, 0.125, 0.008), ring(0.075, 0.036, 0.075, 0.055), ring(0.092, 0.034, 0.06, 0.068), ring(0.088, 0.028, 0.052, 0.068), ring(0.03, 0.026, 0.05, 0.066)]
    fs = [bm.faces.new((rs[r][i], rs[r][(i + 1) % n], rs[r + 1][(i + 1) % n], rs[r + 1][i])) for r in range(len(rs) - 1) for i in range(n)]
    fs += [bm.faces.new(rs[0][::-1]), bm.faces.new(rs[-1])]
    for f in fs:
        f.normal_update()
    sole = set(fs[:2 * n])
    p._finish([f for f in fs if f in sole], "MH_Rubber", 1, mat=X)
    p._finish([f for f in fs if f not in sole], m, 1, mat=X)


@piece("Boots_Child", 0.5, 0.7)
def _(p):
    # two pairs of small rubber boots would be a coincidence; one is enough
    for s, a in ((-1, 7), (1, -4)):
        X = T(s * 0.055, 0, 0) @ rotz(a)
        p.soft((0, -0.03, 0.03), (0.07, 0.17, 0.06), "MH_BootYellow", 0.028, n=[8, 12, 5], wrinkle=0.001, mat=X)
        p.box((0, -0.03, 0.006), (0.072, 0.172, 0.014), "MH_Rubber", 0.005, mat=X)
        p.lathe([(0.036, 0.03), (0.036, 0.1), (0.043, 0.19), (0.045, 0.2), (0.04, 0.2), (0.038, 0.19), (0.03, 0.08), (0, 0.07)], "MH_BootYellow", 18, X @ T(0, 0.02, 0))
    p.cube_col((0, -0.01, 0.1), (0.19, 0.18, 0.2))


@piece("Teddy_A", 0.4, 0.9)
def _(p):
    # sits on the floor, back to +Y
    m = "MH_FabTeddy"
    def ball(c, r, sq=(1, 1, 1), mm=m, X=None):
        prof = [(r * math.sin(math.pi * i / 9), -r * math.cos(math.pi * i / 9)) for i in range(10)]
        prof[0], prof[-1] = (0, -r), (0, r)
        p.lathe(prof, mm, 16, T(*c) @ (X or Matrix.Identity(4)) @ Matrix.Diagonal((*sq, 1)))
    ball((0, 0, 0.1), 0.085, (1, 0.85, 1.12))
    ball((0, -0.012, 0.235), 0.068)
    ball((0, -0.07, 0.222), 0.03, (1, 0.8, 0.8), "MH_FabCream")
    ball((0, -0.094, 0.23), 0.009, (1.2, 0.8, 0.8), "MH_PlasticBlack")
    for s in (-1, 1):
        ball((s * 0.052, 0.0, 0.292), 0.024, (1, 0.5, 1))
        ball((s * 0.026, -0.068, 0.252), 0.006, (1, 1, 1), "MH_PlasticBlack")
        ball((s * 0.1, -0.03, 0.12), 0.032, (0.9, 0.9, 2.0), X=roty(-s * 35) @ rotx(20))
        ball((s * 0.062, -0.1, 0.036), 0.036, (0.95, 1.9, 0.95), X=rotz(s * 18))
    p.cube_col((0, -0.03, 0.14), (0.2, 0.2, 0.28))


@piece("Ball_A", 0.3, 0.3)
def _(p):
    r = 0.11
    prof = [(r * math.sin(math.pi * i / 16), r - r * math.cos(math.pi * i / 16)) for i in range(17)]
    prof[0], prof[-1] = (0, 0), (0, 2 * r)
    p.lathe(prof, "MH_PlasticRed", 26)
    p.cube_col((0, 0, r), (0.17, 0.17, 0.17))


@piece("ToyBlocks_A", 0.5, 0.6)
def _(p):
    r = p.rng
    for i in range(9):
        x, y = r.uniform(-0.16, 0.16), r.uniform(-0.14, 0.14)
        p.box((x, y, 0.02), (0.04, 0.04, 0.04), ("MH_PlasticRed", "MH_PlasticBlue", "MH_PlasticYellow", "MH_PlasticGreen")[i % 4], 0.003, 2, mat=T(x, y, 0) @ rotz(r.uniform(0, 90)) @ T(-x, -y, 0))
    for k in range(3):
        p.box((0.02, 0.01, 0.06 + 0.04 * k), (0.04, 0.04, 0.04), ("MH_PlasticBlue", "MH_PlasticYellow", "MH_PlasticRed")[k], 0.003, 2, mat=T(0, 0, 0) @ rotz(k * 13))
    p.cube_col((0, 0, 0.02), (0.36, 0.32, 0.04))


@piece("ToyTruck_A", 0.5, 0.15)
def _(p):
    p.box((0, 0.03, 0.07), (0.11, 0.2, 0.025), "MH_PlasticYellow", 0.004)
    p.box((0, -0.09, 0.115), (0.1, 0.075, 0.09), "MH_PlasticRed", 0.012, 2)
    p.box((0, -0.129, 0.13), (0.08, 0.004, 0.04), "MH_Screen", 0.001)
    for c, s in (((0, 0.05, 0.09), (0.11, 0.16, 0.01)), ((-0.052, 0.05, 0.12), (0.008, 0.16, 0.06)), ((0.052, 0.05, 0.12), (0.008, 0.16, 0.06)), ((0, -0.03, 0.12), (0.11, 0.008, 0.06))):
        p.box(c, s, "MH_PlasticYellow", 0.002)
    for y in (-0.085, 0.03, 0.095):
        for s in (-1, 1):
            p.cyl((s * 0.04, y, 0.032), (s * 0.064, y, 0.032), 0.032, "MH_Rubber", 16, rim=0.005)
    p.cube_col((0, 0, 0.08), (0.13, 0.28, 0.16))


@piece("Tricycle_A", 5, 0.12)
def _(p):
    R = "MH_PlasticRed"
    def wheel(c, r, ax=0.025):
        p.lathe([(0, -ax * 0.4), (r - 0.022, -ax * 0.4), (r - 0.022, -ax), (r - 0.006, -ax), (r, -ax * 0.5), (r, ax * 0.5), (r - 0.006, ax), (r - 0.022, ax), (r - 0.022, ax * 0.4), (0, ax * 0.4)], "MH_Rubber", 22, T(*c) @ roty(90))
        p.lathe([(0, -ax * 0.45), (r - 0.024, -ax * 0.45), (r - 0.024, ax * 0.45), (0, ax * 0.45)], "MH_PlasticWhite", 18, T(*c) @ roty(90))
    wheel((0, -0.26, 0.13), 0.13)
    for s in (-1, 1):
        wheel((s * 0.17, 0.2, 0.09), 0.09)
        p.tube([(s * 0.028, -0.26, 0.13), (s * 0.03, -0.24, 0.27), (0, -0.2, 0.34)], 0.009, "MH_Chrome", 8)
        p.tube([(0, -0.17, 0.42), (s * 0.1, -0.16, 0.47), (s * 0.17, -0.1, 0.46)], 0.009, "MH_Chrome", 8)
        p.cyl((s * 0.13, -0.135, 0.465), (s * 0.19, -0.08, 0.458), 0.013, "MH_PlasticBlue", 10)
        p.box((s * 0.06, -0.26, 0.13 + s * 0.05), (0.06, 0.035, 0.014), "MH_PlasticBlue", 0.004)
    p.cyl((0, -0.21, 0.28), (0, -0.165, 0.43), 0.014, R, 10)
    p.tube([(0, -0.19, 0.33), (0, -0.05, 0.2), (0, 0.18, 0.15)], 0.016, R, 10)
    p.cyl((-0.17, 0.2, 0.09), (0.17, 0.2, 0.09), 0.009, "MH_Chrome", 8)
    p.soft((0, 0.08, 0.3), (0.17, 0.2, 0.035), "MH_PlasticBlue", 0.016, wrinkle=0)
    p.cyl((0, 0.08, 0.17), (0, 0.08, 0.29), 0.012, "MH_Chrome", 8)
    p.box((0, 0.24, 0.13), (0.24, 0.1, 0.014), R, 0.004)
    p.cube_col((0, 0, 0.16), (0.38, 0.58, 0.32))
    p.cube_col((0, -0.15, 0.4), (0.36, 0.12, 0.14))


@piece("Bicycle_A", 14, 0.3)
def _(p):
    # stands along Y, front to -Y
    F = "MH_BikeGreen"
    R = 0.335
    ha, fr = Vector((0, 0.52, R)), Vector((0, -0.52, R))
    for c in (ha, fr):
        p.tube([(0, c.y + R * math.cos(a), R + R * math.sin(a)) for a in [k * TAU / 40 for k in range(40)]], 0.017, "MH_Rubber", 8, closed=True)
        p.tube([(0, c.y + (R - 0.022) * math.cos(a), R + (R - 0.022) * math.sin(a)) for a in [k * TAU / 40 for k in range(40)]], 0.009, "MH_Chrome", 6, closed=True)
        p.cyl((-0.045, c.y, R), (0.045, c.y, R), 0.02, "MH_Chrome", 12)
        for k in range(18):
            a = k * TAU / 18
            s = 0.02 if k % 2 else -0.02
            p.tube([(s, c.y + 0.016 * math.cos(a + 0.5), R + 0.016 * math.sin(a + 0.5)), (0, c.y + (R - 0.025) * math.cos(a), R + (R - 0.025) * math.sin(a))], 0.0011, "MH_Steel", 3)
    bb, st, hd0, hd1 = Vector((0, 0.1, 0.28)), Vector((0, 0.24, 0.8)), Vector((0, -0.36, 0.66)), Vector((0, -0.32, 0.82))
    for a, b, r in ((bb, st, 0.015), (bb, hd0, 0.017), (st - Vector((0, 0.012, 0.04)), hd1 - Vector((0, 0, 0.03)), 0.014), (hd0, hd1, 0.019)):
        p.cyl(a, b, r, F, 12)
    for s in (-1, 1):
        e = Vector((s * 0.055, 0, 0))
        p.tube([bb + e * 0.5, ha + e], 0.009, F, 8)
        p.tube([st - Vector((0, 0.01, 0.05)) + e * 0.25, ha + e], 0.007, F, 8)
        p.tube([hd0 + e * 0.4 - Vector((0, 0.0, 0.02)), Vector((s * 0.05, -0.42, 0.5)), fr + e], 0.011, F, 8)
        p.tube([(0, -0.31, 0.93), (s * 0.15, -0.33, 0.96), (s * 0.27, -0.24, 0.95), (s * 0.3, -0.14, 0.94)], 0.011, "MH_Chrome", 8)
        p.cyl((s * 0.29, -0.19, 0.945), (s * 0.302, -0.08, 0.938), 0.016, "MH_Rubber", 10)
        p.cyl((s * 0.05, 0.1, 0.28), (s * 0.075, 0.1 + s * 0.12, 0.28 + s * 0.11), 0.008, "MH_Chrome", 8)
        p.box((s * 0.125, 0.1 + s * 0.12, 0.28 + s * 0.11), (0.09, 0.06, 0.018), "MH_Rubber", 0.004)
    p.cyl(hd1, Vector((0, -0.305, 0.94)), 0.012, "MH_Chrome", 10)
    p.cyl(st, st + Vector((0, 0.03, 0.12)), 0.013, "MH_Chrome", 10)
    p.soft((0, 0.28, 0.945), (0.17, 0.26, 0.06), "MH_Leather", 0.028, n=[8, 12, 4], wrinkle=0, mat=T(0, 0.28, 0.945) @ Matrix.Diagonal((1, 1, 1, 1)) @ T(0, -0.28, -0.945))
    p.lathe([(0.085, -0.004), (0.09, 0.0), (0.085, 0.004), (0.03, 0.004), (0.03, -0.004)], "MH_Steel", 28, T(0.045, 0.1, 0.28) @ roty(90))
    p.tube([(0.045, 0.1, 0.365), (0.045, 0.52, R + 0.04), (0.045, 0.56, R), (0.045, 0.52, R - 0.04), (0.045, 0.1, 0.195)], 0.004, "MH_CastIron", 5)
    p.cube_col((0, 0, 0.34), (0.1, 1.68, 0.66))
    p.cube_col((0, 0.05, 0.82), (0.2, 0.8, 0.3))
    p.cube_col((0, -0.22, 0.94), (0.58, 0.2, 0.08))


WORDS = {"KITCHEN": (0.244, 0.707), "BOOKS": (0.684, 0.258), "BEDROOM": (0.703, 0.756), "FRAGILE": (0.264, 0.219)}      # where they are in the texture


def _box(p, w, d, h, word, open_=False):
    """A moving box; its word is on the front (-Y) and one end, the other sides are bare."""
    m, first = "MH_Cardboard", len(p.bm.faces)
    if not open_:
        p.box((0, 0, h / 2), (w, d, h), m, 0.004)
    else:
        t = 0.005
        p.box((0, 0, t / 2), (w, d, t), m, 0)
        for s in (-1, 1):
            p.box((s * (w / 2 - t / 2), 0, h / 2), (t, d, h), m, 0.0015)
            p.box((0, s * (d / 2 - t / 2), h / 2), (w - 2 * t, t, h), m, 0.0015)
    p.bm.faces.ensure_lookup_table()
    cu, cv = WORDS[word]
    for f in p.bm.faces[first:]:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if n.y < -0.5 or n.x > 0.5:
                l[p.uv].uv = ((c.x if n.y < -0.5 else c.y) + cu, c.z - h * 0.55 + cv)
            elif abs(n.z) > 0.5:
                l[p.uv].uv = (c.x * 0.5 + 0.48, c.y * 0.2 + 0.49)
            else:
                l[p.uv].uv = ((c.x if abs(n.y) > 0.5 else c.y) * 0.5 + 0.48, (c.z - h / 2) * 0.2 + 0.49)
    if not open_:
        p.box((0, 0, h + 0.0006), (w + 0.002, 0.052, 0.0012), "MH_Tape", 0)
        for s in (-1, 1):
            p.box((s * (w / 2 + 0.0006), 0, h - 0.045), (0.0012, 0.052, 0.09), "MH_Tape", 0)
    else:
        m = "MH_CardboardPlain"
        for s in (-1, 1):
            a = p.rng.uniform(25, 70)
            p.box((s * (w / 2 + d * 0.24), 0, h), (d * 0.48, d - 0.01, t), m, 0.0015, mat=T(s * w / 2, 0, h) @ roty(s * a) @ T(-s * w / 2, 0, -h))
            a = p.rng.uniform(20, 80)
            p.box((0, s * (d / 2 + d * 0.24), h), (w - 0.01, d * 0.48, t), m, 0.0015, mat=T(0, s * d / 2, h) @ rotx(-s * a) @ T(0, -s * d / 2, -h))
    p.cube_col((0, 0, h / 2), (w, d, h))


@piece("Box_A", 14, 0.6)
def _(p):
    _box(p, 0.46, 0.36, 0.34, "BOOKS")


@piece("Box_B", 8, 0.6)
def _(p):
    _box(p, 0.6, 0.42, 0.42, "KITCHEN")


@piece("Box_C", 7, 0.6)
def _(p):
    _box(p, 0.52, 0.4, 0.3, "FRAGILE")


@piece("Box_Open", 6, 0.6)
def _(p):
    _box(p, 0.5, 0.38, 0.32, "BEDROOM", open_=True)
    r = p.rng
    for i in range(5):
        p.pillow((r.uniform(-0.12, 0.12), r.uniform(-0.08, 0.08), 0.2 + 0.03 * i), (0.24, 0.2, 0.08), "MH_PaperNews", mat=rotz(r.uniform(-9, 9)), n=8, wrinkle=0.02)


@piece("Suitcase_A", 9, 0.5)
def _(p):
    # lies flat, half open
    B = "MH_SuitBrown"
    p.box((0, 0, 0.06), (0.62, 0.42, 0.12), B, 0.02, 3)
    X = T(0, 0.21, 0.12) @ rotx(62) @ T(0, -0.21, -0.12)
    p.box((0, 0, 0.155), (0.62, 0.42, 0.07), B, 0.02, 3, mat=X)
    for s in (-1, 1):
        for y in (-0.19, 0.19):
            p.box((s * 0.285, y, 0.06), (0.06, 0.05, 0.125), "MH_Leather", 0.02, 2)
        p.box((s * 0.18, -0.213, 0.1), (0.035, 0.008, 0.04), "MH_Brass", 0.003)
        p.soft((s * 0.14, 0.0, 0.135), (0.27, 0.36, 0.1), "MH_FabNavy" if s < 0 else "MH_FabCream", 0.04, puff=0.02, wrinkle=0.014)
    p.tube([(-0.07, -0.21, 0.07), (-0.06, -0.24, 0.07), (0.06, -0.24, 0.07), (0.07, -0.21, 0.07)], 0.01, "MH_Leather", 8)
    p.cube_col((0, 0, 0.09), (0.62, 0.42, 0.18))


@piece("Clothes_Pile", 2.5, 0.95)
def _(p):
    cl = ("MH_FabNavy", "MH_FabGrey", "MH_FabRed", "MH_FabCream", "MH_FabWhite", "MH_FabGreen")
    r = p.rng
    for i in range(6):
        a, rr = r.uniform(0, TAU), 0.2 * math.sqrt(i / 6)
        sd = r.uniform(0, 50)
        w, l = r.uniform(0.34, 0.5), r.uniform(0.34, 0.5)
        z0 = 0.012 + 0.02 * (6 - i) * (1 - rr * 2)
        def fn(u, v, w=w, l=l, sd=sd, z0=z0):
            x, y = (u - 0.5) * w, (v - 0.5) * l
            q = math.hypot(u - 0.5, v - 0.5) * 2
            n1 = noise.noise(Vector((u * 3.4 + sd, v * 3.1, 0.0)))
            n2 = noise.noise(Vector((u * 8 + sd, v * 7.5, 5.0)))
            z = z0 + max(0.0, (0.05 + 0.09 * n1 + 0.045 * abs(n2)) * (1.1 - q))
            return (x * (0.86 + 0.2 * n1) + 0.03 * n2, y * (0.86 + 0.2 * n2) + 0.03 * n1, max(0.005, z))
        p.sheet(fn, 22, 22, cl[i], 0.006, w, l, mat=T(rr * math.cos(a), rr * math.sin(a), 0) @ rotz(r.uniform(0, 360)))
    p.cube_col((0, 0, 0.05), (0.6, 0.6, 0.1))


@piece("LaundryBasket_A", 3, 0.6)
def _(p):
    C = "MH_PlasticBlue"
    def ring(z, k):
        return [(0.27 * k * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)), 0.18 * k * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a)), z) for a in [i * TAU / 32 for i in range(32)]]
    for z, k in ((0.02, 0.84), (0.1, 0.88), (0.2, 0.94), (0.3, 1.0)):
        p.tube(ring(z, k), 0.009, C, 6, closed=True)
    a, b = ring(0.01, 0.84), ring(0.3, 1.0)
    for i in range(0, 32):
        p.tube([a[i], b[i]], 0.006, C, 5)
    p.box((0, 0, 0.012), (0.42, 0.28, 0.008), C, 0.002)
    for i in range(4):
        p.pillow((p.rng.uniform(-0.08, 0.08), p.rng.uniform(-0.04, 0.04), 0.13 + i * 0.06), (0.36, 0.26, 0.14), ("MH_FabWhite", "MH_FabStripe", "MH_FabBlue", "MH_FabWhite")[i], mat=rotz(p.rng.uniform(-10, 10)), wrinkle=0.03, n=14)
    p.cube_col((0, 0, 0.16), (0.52, 0.36, 0.32))


@piece("Airer_A", 5, 0.5)
def _(p):
    # a folding clothes horse with the washing still on it; stands along X
    S = "MH_PlasticWhite"
    w, h = 0.9, 1.05
    for s in (-1, 1):
        for q in (-1, 1):
            p.tube([(q * w / 2, s * 0.28, 0), (q * w / 2, -s * 0.05, h * 0.55), (q * w / 2, -s * 0.28, h)], 0.007, S, 6)
        for t in (0.02, 0.25, 0.5, 0.75, 1.0):
            y = s * 0.28 - s * 0.56 * t
            p.tube([(-w / 2, y, h * t), (w / 2, y, h * t)], 0.005, S, 6)
    cl = [("MH_FabWhite", 0.3, 0.42), ("MH_FabBlue", 0.26, 0.36), ("MH_FabStripe", 0.2, 0.3), ("MH_FabRed", 0.22, 0.4), ("MH_FabGrey", 0.26, 0.46), ("MH_FabWhite", 0.2, 0.32)]
    k = p.M
    for i, (m, ww, ln) in enumerate(cl):
        s = -1 if i % 2 else 1
        p.M = k @ T(-0.3 + (i // 2) * 0.29, -s * 0.28 if i < 4 else s * 0.14, h if i < 4 else h * 0.75)
        _towel(p, ww, ln, ln * 0.7, m, i * 2.1, r=0.009)
    p.M = k
    p.cube_col((0, 0, h / 2), (w, 0.5, h))


@piece("IroningBoard_A", 7, 0.5)
def _(p):
    # stands along X
    p.soft((0, 0, 0.89), (1.18, 0.34, 0.035), "MH_FabPrint", 0.016, n=[24, 8, 3], wrinkle=0.002)
    for s in (-1, 1):
        for y in (-0.1, 0.1):
            p.tube([(s * 0.42, y * 1.5, 0.01), (-s * 0.38, y, 0.86)], 0.009, "MH_BlackMetal", 8)
        p.tube([(s * 0.42, -0.17, 0.01), (s * 0.42, 0.17, 0.01)], 0.011, "MH_Rubber", 8)
    X = T(0.3, 0.0, 0.91) @ rotz(24)
    p.box((0, 0, 0.008), (0.22, 0.11, 0.014), "MH_Chrome", 0.005, mat=X)
    p.soft((0, 0, 0.045), (0.2, 0.09, 0.06), "MH_PlasticBlue", 0.028, wrinkle=0, mat=X)
    p.tube([(-0.08, 0, 0.06), (-0.075, 0, 0.12), (0.05, 0, 0.13), (0.075, 0, 0.07)], 0.013, "MH_PlasticBlack", 8, mat=X)
    p.cube_col((0, 0, 0.86), (1.18, 0.34, 0.1))
    p.cube_col((0, 0, 0.4), (0.9, 0.3, 0.8))


@piece("WalkingFrame_A", 2.5, 0.45)
def _(p):
    A = "MH_Alu"
    for s in (-1, 1):
        p.tube([(s * 0.29, -0.24, 0.02), (s * 0.27, -0.2, 0.5), (s * 0.26, -0.17, 0.78), (s * 0.26, -0.12, 0.84), (s * 0.26, 0.14, 0.84), (s * 0.26, 0.19, 0.78), (s * 0.29, 0.24, 0.02)], 0.0125, A, 10)
        p.tube([(s * 0.27, -0.2, 0.36), (s * 0.275, 0.215, 0.36)], 0.0105, A, 8)
        p.cyl((s * 0.26, -0.06, 0.84), (s * 0.26, 0.09, 0.84), 0.018, "MH_Rubber", 12, rim=0.004)
        for y in (-0.24, 0.24):
            p.cyl((s * 0.29, y, 0), (s * 0.29, y, 0.05), 0.018, "MH_Rubber", 12)
    for z in (0.42, 0.7):
        p.tube([(-0.265, -0.19, z), (0.265, -0.19, z)], 0.0115, A, 10)
    p.cube_col((0, 0, 0.42), (0.6, 0.5, 0.84))


@piece("StepLadder_A", 8, 0.5)
def _(p):
    A = "MH_Alu"
    h = 1.55
    for s in (-1, 1):
        p.box((s * 0.2, 0, h / 2), (0.022, 0.06, h + 0.05), A, 0.003, mat=T(0, -0.36, 0) @ rotx(-13) )
        p.box((s * 0.2, 0, h / 2 - 0.02), (0.02, 0.035, h), A, 0.003, mat=T(0, 0.34, 0) @ rotx(13))
    for k in range(5):
        z = 0.27 + k * 0.29
        p.box((0, -0.36 + z * math.tan(math.radians(13)), z), (0.4, 0.09, 0.022), A, 0.003)
    p.box((0, 0.01, h - 0.01), (0.44, 0.24, 0.03), "MH_PlasticYellow", 0.008, 2)
    p.tube([(-0.2, 0.25, 0.4), (0.2, 0.25, 0.4)], 0.008, A, 8)
    p.cube_col((0, 0, h / 2), (0.44, 0.5, h))


@piece("PaintTin_A", 4, 0.5)
def _(p):
    p.lathe([(0, 0), (0.084, 0), (0.086, 0.004), (0.084, 0.01), (0.084, 0.18), (0.088, 0.184), (0.088, 0.19), (0.078, 0.19), (0.076, 0.18), (0.076, 0.15), (0, 0.15)], "MH_Alu", 26)
    p.lathe([(0.0848, 0.03), (0.0852, 0.03), (0.0852, 0.15), (0.0848, 0.15)], "MH_PackBlue", 26)
    p.lathe([(0, 0.1515), (0.0755, 0.1515)][::-1], "MH_WetPaint", 24)
    p.tube([(-0.088, 0, 0.17), (-0.09, 0.06, 0.12), (0, 0.115, 0.06), (0.09, 0.06, 0.12), (0.088, 0, 0.17)], 0.0018, "MH_Steel", 5)
    for i in range(3):
        a = i * 1.3
        p.sheet(lambda u, v, a=a: ((0.0875) * math.cos(a + (u - 0.5) * 0.24 * (1 - v * 0.6)), 0.0875 * math.sin(a + (u - 0.5) * 0.24 * (1 - v * 0.6)), 0.19 - v * (0.06 + 0.05 * (i % 2))), 4, 5, "MH_WetPaint", 0.002, 0.03, 0.1)
    p.cube_col((0, 0, 0.095), (0.172, 0.172, 0.19))


@piece("RollerTray_A", 1, 0.5)
def _(p):
    B = "MH_PlasticBlack"
    p.sheet(lambda u, v: ((u - 0.5) * 0.28, (v - 0.5) * 0.36, 0.02 + 0.05 * max(0.0, v - 0.35)), 4, 10, B, 0.004, 0.28, 0.36)
    for s in (-1, 1):
        p.box((s * 0.14, 0, 0.032), (0.006, 0.36, 0.062), B, 0.002)
        p.box((0, s * 0.18, 0.032 + 0.0 * s), (0.28, 0.006, 0.062), B, 0.002)
    p.sheet(lambda u, v: ((u - 0.5) * 0.26, -0.17 + v * 0.16, 0.026), 2, 2, "MH_WetPaint", 0.003, 0.26, 0.16)
    p.cyl((-0.115, 0.02, 0.07), (0.115, 0.02, 0.07), 0.024, "MH_WetPaint", 18, rim=0.006)
    p.tube([(0.115, 0.02, 0.07), (0.14, 0.02, 0.07), (0.14, 0.1, 0.09), (0.0, 0.12, 0.095), (0.0, 0.2, 0.11)], 0.004, "MH_Steel", 6)
    p.cyl((0, 0.19, 0.108), (0, 0.32, 0.135), 0.014, "MH_PlasticRed", 12, rim=0.004)
    p.cube_col((0, 0, 0.05), (0.28, 0.36, 0.1))


@piece("Bucket_A", 1.2, 0.5)
def _(p):
    p.lathe([(0, 0), (0.105, 0), (0.108, 0.004), (0.142, 0.27), (0.15, 0.275), (0.148, 0.285), (0.136, 0.278), (0.103, 0.01), (0, 0.008)], "MH_PlasticGreen", 28)
    p.tube([(-0.146, 0, 0.26), (-0.15, 0.07, 0.19), (0, 0.17, 0.1), (0.15, 0.07, 0.19), (0.146, 0, 0.26)], 0.0025, "MH_Steel", 6)
    p.lathe([(0, 0.2), (0.13, 0.2)][::-1], "MH_Water", 24)
    p.cube_col((0, 0, 0.14), (0.26, 0.26, 0.28))


@piece("PastingTable_A", 9, 0.5)
def _(p):
    p.box((0, 0, 0.74), (1.8, 0.56, 0.018), "MH_WoodPine", 0.002)
    for s in (-1, 1):
        for y in (-0.24, 0.24):
            p.box((s * 0.78, y, 0.37), (0.022, 0.034, 0.74), "MH_WoodPine", 0.002, mat=T(s * 0.78, 0, 0.74) @ roty(s * 6) @ T(-s * 0.78, 0, -0.74))
        p.box((s * 0.75, 0, 0.4), (0.02, 0.5, 0.03), "MH_WoodPine", 0.002)
    def fn(u, v):
        x = -0.75 + u * 1.75
        z = 0.751 + 0.003 * math.sin(u * 11)
        if x > 0.9:
            z -= (x - 0.9) ** 0.7 * 0.3
            x = 0.9 + (x - 0.9) * 0.3
        return (x, (v - 0.5) * 0.53, z)
    p.sheet(fn, 40, 4, "MH_PaperRoll", 0.001, 1.75, 0.53, back="MH_Paper")
    p.cyl((-0.8, -0.265, 0.79), (-0.8, 0.265, 0.79), 0.036, "MH_PaperRoll", 22)
    p.cube_col((0, 0, 0.74), (1.8, 0.56, 0.04))
    p.cube_col((0, 0, 0.36), (1.6, 0.5, 0.7))


@piece("DustSheet_A", 2, 0.95)
def _(p):
    # a painter's cotton sheet thrown over an armchair: the cloth fell for real (L.cloth, about a minute), and it hangs plumb in a flat that leans
    import bmesh
    import numpy as np
    bodies = []
    for c, s, r in (((0, -0.03, 0.27), (0.74, 0.78, 0.50), 0.07), ((0, 0.30, 0.56), (0.62, 0.20, 0.86), 0.08), ((-0.36, -0.02, 0.36), (0.15, 0.76, 0.60), 0.065), ((0.36, -0.02, 0.36), (0.15, 0.76, 0.60), 0.065),
                    ((0, 0, -0.02), (4.0, 4.0, 0.04), 0.0)):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
        if r:
            bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=5, profile=0.5, affect='EDGES')
        me = bpy.data.meshes.new("body")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("body", me)
        bpy.context.scene.collection.objects.link(ob)
        bodies.append(ob)
    W, D, n = 2.35, 2.55, 124
    rg = random.Random(12)
    m = int(n * D / W)
    turn = math.radians(9.0)
    V, F = [], []
    for j in range(m + 1):
        for i in range(n + 1):
            x, y = (i / n - 0.5) * W, (j / m - 0.5) * D
            z = 1.16 + 0.05 * noise.noise(Vector((x * 1.7, y * 1.7, 4.0))) + 0.012 * noise.noise(Vector((x * 6, y * 6, 9.0)))      # nobody lays it out flat
            V.append((x * math.cos(turn) - y * math.sin(turn) + 0.03, x * math.sin(turn) + y * math.cos(turn) + 0.05, z))
    for j in range(m):
        for i in range(n):
            a = j * (n + 1) + i
            F.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new("sheet")
    me.from_pydata(V, [], F)
    d = rotz(-8.0) @ Vector((0.0, math.sin(math.radians(10.0)), -math.cos(math.radians(10.0))))
    co = L.cloth(me, bodies, 95, 9.81 * d, stiff=14.0, bend=0.35, mass=0.22, self_col=True, quality=8, dist=0.005)
    for ob in bodies:
        bpy.data.objects.remove(ob)
    co = co.reshape(m + 1, n + 1, 3).astype(float)
    for _i in range(3):                                                    # the smallest crumples are finer than its net: ironed out
        q = co.copy()
        q[1:-1] += 0.5 * (0.5 * (co[:-2] + co[2:]) - co[1:-1])
        co = q.copy()
        q[:, 1:-1] += 0.5 * (0.5 * (co[:, :-2] + co[:, 2:]) - co[:, 1:-1])
        co = q
    gu, gv = np.zeros_like(co), np.zeros_like(co)
    gu[:, 1:-1], gv[1:-1] = co[:, 2:] - co[:, :-2], co[2:] - co[:-2]
    nn = np.cross(gu, gv)
    nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-9)
    iu, iv = np.meshgrid(np.arange(n + 1) / n, np.arange(m + 1) / m)       # it lay folded in a drawer: creases run across it, one up, the next down
    cr = sum(k * 0.0050 * np.exp(-(np.abs(iu - c) * W / 0.016) ** 1.3) for c, k in ((0.25, 1), (0.5, -1), (0.75, 1)))
    cr = cr + sum(k * 0.0045 * np.exp(-(np.abs(iv - c) * D / 0.016) ** 1.3) for c, k in ((0.17, -1), (0.34, 1), (0.5, -1), (0.67, 1), (0.84, -1)))
    co += nn * cr[..., None]
    co[..., 2] = co[..., 2].clip(0.004)
    g = lambda i, j: Vector(co[j, i])
    p.sheet(lambda u, v: g(min(n, round(u * n)), min(m, round(v * m))), n, m, "MH_FabWhite", 0.003, W, D)
    p.cube_col((0, 0, 0.28), (0.86, 0.86, 0.56))
    p.cube_col((0, 0.28, 0.6), (0.7, 0.26, 0.8))


@piece("Banner_Birthday", 0.3, 0.9)
def _(p, w=3.0):
    # the letters hang on a string between two points level with the origin, w apart along X
    txt = "HAPPY BIRTHDAY"
    n = len(txt)
    sag = 0.26
    z = lambda x: -sag * (1 - (2 * x / w) ** 2)
    p.tube([(-w / 2 + w * i / 30, 0, z(-w / 2 + w * i / 30)) for i in range(31)], 0.0022, "MH_FabWhite", 5)
    cols = ("MH_PlasticRed", "MH_PlasticYellow", "MH_PlasticBlue", "MH_PlasticGreen", "MH_PackPink")
    k = 0
    for i, ch in enumerate(txt):
        if ch == " ":
            continue
        x = -w / 2 + 0.17 + (w - 0.34) * i / (n - 1)
        X = T(x, 0, z(x)) @ rotx(p.rng.uniform(-6, 6)) @ rotz(p.rng.uniform(-14, 14))
        p.sheet(lambda u, v: ((u - 0.5) * 0.17, -0.004 * math.sin(v * 3), -v * 0.24 + (0.0 if v < 0.99 else 0.0) - (0.045 * (1 - abs(u - 0.5) * 2) if v > 0.8 else 0)), 4, 6, cols[k % 5], 0.0012, 0.17, 0.24, mat=X)
        _letter(p, ch, 0.15, "MH_PlasticWhite", X @ T(0, -0.006, -0.125))
        k += 1


def _letter(p, ch, size, m, X):
    cu = bpy.data.curves.new("t", 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y = ch, size, 'CENTER', 'CENTER'
    cu.extrude = 0.0008
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    vs = [p.bm.verts.new(v.co) for v in me.vertices]
    fs = []
    for q in me.polygons:
        try:
            f = p.bm.faces.new([vs[i] for i in q.vertices])
            f.normal_update()
            fs.append(f)
        except ValueError:
            pass
    p._finish(fs, m, 1, mat=X @ rotx(90), smooth=False)
    bpy.data.meshes.remove(me)


@piece("Balloon_A", 0.02, 0.4)
def _(p):
    # two days old and sinking; origin where its string is tied, the balloon hangs below
    r = 0.13
    prof = [(r * math.sin(math.pi * i / 16) * (1 + 0.12 * math.cos(math.pi * i / 16)), -r * 1.18 * math.cos(math.pi * i / 16)) for i in range(17)]
    prof[0], prof[-1] = (0, -r * 1.18), (0, r * 1.18)
    p.lathe(prof, "MH_BalloonRed", 24, T(0, 0, -0.42))
    p.lathe([(0, 0), (0.014, -0.004), (0.006, 0.016), (0, 0.018)], "MH_BalloonRed", 10, T(0, 0, -0.42 + r * 1.18 - 0.004))
    p.tube([(0.006 * math.sin(i * 1.1), 0.006 * math.cos(i * 0.9), -0.265 * i / 8) for i in range(9)], 0.0011, "MH_FabWhite", 4)


@piece("Cake_A", 1.4, 0.6)
def _(p):
    p.lathe([(0, 0), (0.09, 0), (0.17, 0.012), (0.168, 0.016), (0, 0.01)], "MH_CeramicWhite", 30)
    p.lathe([(0, 0.012), (0.12, 0.012), (0.124, 0.02), (0.122, 0.095), (0.112, 0.106), (0, 0.108)], "MH_Icing", 34)
    for k in range(18):
        a = k * TAU / 18
        p.lathe([(0, 0), (0.012, 0), (0.011, 0.008), (0, 0.016)], "MH_PackPink", 8, T(0.104 * math.cos(a), 0.104 * math.sin(a), 0.104))
    for k in range(6):
        a = k * TAU / 6
        p.cyl((0.06 * math.cos(a), 0.06 * math.sin(a), 0.105), (0.06 * math.cos(a), 0.06 * math.sin(a), 0.165), 0.0035, ("MH_PlasticBlue", "MH_PlasticYellow", "MH_PlasticRed")[k % 3], 8)
    p.cube_col((0, 0, 0.055), (0.26, 0.26, 0.11))


@piece("Gift_A", 1.5, 0.6)
def _(p):
    p.box((0, 0, 0.11), (0.32, 0.26, 0.22), "MH_WrapStripe", 0.004)
    for c, s in (((0, 0, 0.11), (0.036, 0.264, 0.224)), ((0, 0, 0.11), (0.324, 0.036, 0.224))):
        p.box(c, s, "MH_PlasticRed", 0.001)
    for s in (-1, 1):
        p.tube([(0, 0, 0.224), (s * 0.05, 0.02, 0.27), (s * 0.09, 0.03, 0.25), (s * 0.05, 0.01, 0.225), (0, 0, 0.224)], 0.008, "MH_PlasticRed", 6)
    p.cube_col((0, 0, 0.11), (0.32, 0.26, 0.22))


@piece("PartyHat_A", 0.05, 0.6)
def _(p):
    p.lathe([(0.055, 0), (0.057, 0.002), (0.004, 0.155), (0, 0.157)], "MH_WrapStripe", 20)
    p.lathe([(0, 0.15), (0.013, 0.158), (0.014, 0.17), (0, 0.182)], "MH_PlasticYellow", 10)
    p.cube_col((0, 0, 0.06), (0.09, 0.09, 0.12))


@piece("Pram_A", 14, 0.12)
def _(p):
    B, C = "MH_FabNavy", "MH_Chrome"
    p.lathe([(0, -0.17), (0.12, -0.16), (0.2, -0.1), (0.235, 0.0), (0.24, 0.05), (0.225, 0.05), (0.21, -0.02), (0.16, -0.1), (0, -0.12)], B, 32, T(0, 0, 0.7), squash=(0.85, 1.75))
    def hood(u, v):
        a = math.radians(10 + v * 95)
        t = (u - 0.5) * math.pi
        k = 1 + 0.03 * math.cos(v * 4 * TAU)
        return (0.205 * math.sin(t) * k, 0.4 - 0.36 * (1 - math.cos(a)) * 0.5 - 0.02 - 0.34 * math.sin(a) * 0.0 - v * 0.24, 0.74 + 0.36 * math.cos(t) * math.sin(a) ** 0.8 * k)
    p.sheet(hood, 22, 18, B, 0.006, 0.8, 0.6)
    for s in (-1, 1):
        for y in (-0.3, 0.3):
            c = (s * 0.24, y, 0.17)
            p.tube([(c[0], y + 0.155 * math.cos(a), 0.17 + 0.155 * math.sin(a)) for a in [k * TAU / 28 for k in range(28)]], 0.013, "MH_Rubber", 7, closed=True)
            p.cyl((c[0] - 0.02, y, 0.17), (c[0] + 0.02, y, 0.17), 0.018, C, 10)
            for k in range(10):
                a = k * TAU / 10
                p.tube([(c[0], y, 0.17), (c[0], y + 0.145 * math.cos(a), 0.17 + 0.145 * math.sin(a))], 0.0016, C, 4)
        p.tube([(s * 0.21, -0.3, 0.17), (s * 0.2, 0.0, 0.36), (s * 0.2, 0.3, 0.62)], 0.009, C, 8)
        p.tube([(s * 0.21, 0.3, 0.17), (s * 0.2, 0.0, 0.36), (s * 0.2, -0.3, 0.62), (s * 0.21, -0.62, 0.96)], 0.009, C, 8)
        p.box((0, s * 0.0, 0.3), (0.38, 0.5, 0.012), "MH_BlackMetal", 0.002)
    for y in (-0.3, 0.3):
        p.cyl((-0.24, y, 0.17), (0.24, y, 0.17), 0.007, C, 8)
    p.cyl((-0.23, -0.62, 0.965), (0.23, -0.62, 0.965), 0.014, "MH_Rubber", 12)
    p.cube_col((0, 0, 0.18), (0.52, 0.94, 0.36))
    p.cube_col((0, 0.05, 0.72), (0.42, 0.86, 0.5))


@piece("Cot_A", 18, 0.5)
def _(p, w=0.64, l=1.24, h=0.94):
    W = "MH_WoodWhite"
    for s in (-1, 1):
        for y in (-0.02, -l + 0.02):
            p.box((s * (w / 2 - 0.02), y, h / 2), (0.04, 0.04, h), W, 0.008, 2)
        for z in (0.26, h - 0.03):
            p.box((s * (w / 2 - 0.02), -l / 2, z), (0.026, l - 0.08, 0.045), W, 0.006, 2)
        for i in range(15):
            p.cyl((s * (w / 2 - 0.02), -0.09 - i * 0.0757, 0.27), (s * (w / 2 - 0.02), -0.09 - i * 0.0757, h - 0.04), 0.0065, W, 8)
    for y in (-0.02, -l + 0.02):
        p.box((0, y, 0.6), (w - 0.08, 0.018, 0.64), W, 0.004)
    p.soft((0, -l / 2, 0.36), (w - 0.09, l - 0.09, 0.1), "MH_FabWhite", 0.03, n=[10, 18, 3])
    p.pillow((0, -l + 0.4, 0.43), (0.42, 0.5, 0.06), "MH_FabYellow", wrinkle=0.02)
    p.cube_col((0, -l / 2, 0.34), (w, l, 0.2))
    for s in (-1, 1):
        p.cube_col((s * (w / 2 - 0.02), -l / 2, h / 2), (0.04, l, h))
        p.cube_col((0, -l / 2 + s * (l / 2 - 0.02), h / 2), (w, 0.04, h))


@piece("Easel_A", 7, 0.5)
def _(p):
    W = "MH_WoodPine"
    for s in (-1, 1):
        p.box((0, 0, 0.92), (0.036, 0.02, 1.86), W, 0.003, mat=T(s * 0.3, -0.12, 0) @ roty(-s * 8.6) @ rotx(-7))
    p.box((0, 0, 0.9), (0.03, 0.02, 1.8), W, 0.003, mat=T(0, 0.5, 0) @ rotx(15))
    p.box((0, -0.05, 0.72), (0.6, 0.06, 0.022), W, 0.003)
    X = T(0, -0.045, 0.735) @ rotx(-7)
    p.box((0, 0, 0.42), (0.68, 0.02, 0.84), "MH_Paper", 0.002, mat=X)
    p.card((0, -0.012, 0.42), 0.68, 0.84, "MH_Pictures", 8, mat=X)
    p.cube_col((0, 0.0, 1.1), (0.68, 0.24, 1.0))
    p.cube_col((0, 0.15, 0.3), (0.6, 0.7, 0.6))


@piece("Birdcage_A", 1.5, 0.5)
def _(p):
    # hangs from its hook at the origin; the door is open and it is empty
    B = "MH_Brass"
    z1, z0, r = -0.55, -0.9, 0.17
    p.tube([(0, 0, 0), (0, 0, -0.2)], 0.002, "MH_Steel", 5)
    p.tube([(0.02 * math.cos(a), 0, -0.22 + 0.02 * math.sin(a)) for a in [k * TAU / 12 for k in range(12)]], 0.003, B, 5, closed=True)
    for k in range(26):
        a = k * TAU / 26
        ca, sa = math.cos(a), math.sin(a)
        if k in (18, 19, 20):
            p.tube([(r * math.cos(t) * ca, r * math.cos(t) * sa, z1 + 0.3 * math.sin(t)) for t in [i * math.pi / 2 / 8 for i in range(9)]], 0.0016, B, 4)
            continue
        p.tube([(r * ca, r * sa, z0)] + [(r * math.cos(t) * ca, r * math.cos(t) * sa, z1 + 0.3 * math.sin(t)) for t in [i * math.pi / 2 / 8 for i in range(9)]], 0.0016, B, 4)
    for z in (z0, z0 + 0.2, z1):
        p.tube([(r * math.cos(a), r * math.sin(a), z) for a in [k * TAU / 30 for k in range(30)]], 0.0028, B, 5, closed=True)
    p.lathe([(0, 0), (r + 0.006, 0), (r + 0.012, 0.004), (r + 0.012, 0.04), (r + 0.006, 0.04), (r, 0.006), (0, 0.006)], B, 30, T(0, 0, z0 - 0.02))
    p.cyl((-r, 0, z1 - 0.12), (r, 0, z1 - 0.12), 0.004, "MH_WoodPine", 8)


@piece("Mailboxes_A", 40, 0.8)
def _(p, w=1.5, h=0.9):
    # eighteen letter boxes, one per flat; origin at the bottom of its back edge
    S = "MH_EnamelGreen"
    p.box((0, -0.09, h / 2), (w, 0.18, h), S, 0.004)
    cw, ch = (w - 0.06) / 6, (h - 0.06) / 3
    for i in range(6):
        for j in range(3):
            x, z = -w / 2 + 0.03 + cw * (i + 0.5), 0.03 + ch * (j + 0.5)
            p.box((x, -0.184, z), (cw - 0.014, 0.01, ch - 0.014), S, 0.003, 2)
            p.box((x, -0.19, z + ch * 0.27), (cw - 0.07, 0.004, 0.026), "MH_PlasticBlack", 0.001)
            p.box((x, -0.191, z - 0.01), (0.07, 0.003, 0.024), "MH_Paper", 0)
            p.cyl((x + cw * 0.3, -0.188, z - ch * 0.26), (x + cw * 0.3, -0.195, z - ch * 0.26), 0.009, "MH_Brass", 12)
            if (i * 5 + j * 3) % 7 == 0:
                p.box((x, -0.215, z + ch * 0.27), (cw - 0.09, 0.09, 0.006), "MH_Paper", 0, mat=T(x, -0.19, z + ch * 0.27) @ rotx(14) @ T(-x, 0.19, -z - ch * 0.27))
    p.cube_col((0, -0.09, h / 2), (w, 0.19, h))


@piece("Extinguisher_A", 6, 0.4)
def _(p):
    p.lathe([(0, 0), (0.07, 0), (0.075, 0.01), (0.075, 0.4), (0.06, 0.45), (0.025, 0.475), (0.02, 0.5), (0, 0.5)], "MH_PlasticRed", 24, T(0, -0.09, 0))
    p.box((0, -0.1, 0.53), (0.03, 0.12, 0.02), "MH_BlackMetal", 0.004)
    p.tube([(0, -0.05, 0.5), (0.05, -0.05, 0.5), (0.09, -0.07, 0.4), (0.085, -0.09, 0.15)], 0.009, "MH_Rubber", 8)
    p.box((0, -0.166, 0.25), (0.1, 0.002, 0.14), "MH_Paper", 0)
    p.cube_col((0, -0.09, 0.26), (0.16, 0.16, 0.52))


# ------------------------------------------------------------------ flat 2A: the engineer, and what mission 1.3 works with
def _sheet_of(p, w, h, cell, tape=True, back="MH_Paper"):
    """One of the four engineer's sheets, taped up; faces -Y, origin at its middle."""
    k = 0.004
    u0, v0 = 0.5 * (cell % 2) + k, 0.5 * (1 - cell // 2) + k
    p.sheet(lambda u, v: ((u - 0.5) * w, -0.002 - 0.012 * max(0.0, u + 1 - v - 1.5) ** 2, (v - 0.5) * h), 8, 8, "MH_Drawings", 0.0008, 0.5 - 2 * k, 0.5 - 2 * k, back=back, uv0=(u0, v0))
    if tape:
        for x, z in ((-w / 2, h / 2), (w / 2, h / 2), (-w / 2, -h / 2)):
            p.box((x, -0.0035, z), (0.05, 0.0006, 0.018), "MH_Tape", 0, mat=T(x, 0, z) @ roty(45 if x * z < 0 else -45) @ T(-x, 0, -z))


for _n, _w, _h, _c in (("Drawing_Truss", 0.56, 0.4, 0), ("Drawing_Survey", 0.6, 0.6, 1), ("Drawing_Log", 0.3, 0.3, 2)):
    @piece(_n, 0.1, 0.9)
    def _(p, w=_w, h=_h, c=_c):
        _sheet_of(p, w, h, c)


@piece("Wardrobe_C", 48, 0.6)
def _(p, w=0.8, d=0.52, h=1.8):
    # a narrow flat-pack wardrobe, both doors shut
    W = "MH_WoodOak"
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.009), -d / 2, h / 2), (0.018, d, h), W, 0.002)
        p.box((s * w / 4, -d - 0.01, h / 2 + 0.035), (w / 2 - 0.004, 0.018, h - 0.08), W, 0.002)
        p.cyl((s * 0.03, -d - 0.036, 0.92), (s * 0.03, -d - 0.036, 1.08), 0.006, "MH_Steel", 8)
        for z in (0.93, 1.07):
            p.cyl((s * 0.03, -d - 0.036, z), (s * 0.03, -d - 0.018, z), 0.005, "MH_Steel", 8)
    for z in (0.07, h - 0.009):
        p.box((0, -d / 2, z), (w - 0.036, d - 0.004, 0.018), W, 0.0015)
    p.box((0, -d + 0.03, 0.03), (w - 0.036, 0.016, 0.06), W, 0)
    p.box((0, -0.0035, h / 2), (w - 0.02, 0.005, h - 0.02), "MH_Hardboard", 0)
    for z in (0.6, 1.2):                                       # the back's joints and staples
        p.box((0, -0.0005, z), (w - 0.03, 0.002, 0.03), "MH_WoodPine", 0)
    p.cube_col((0, -d / 2 - 0.01, h / 2), (w, d + 0.03, h))


@piece("Desk_Trestle", 22, 0.5)
def _(p, w=1.22, d=0.55, h=0.74):
    p.box((0, -d / 2, h - 0.014), (w, d, 0.028), "MH_WoodPine", 0.003)
    for s in (-1, 1):
        for y, a in ((-0.08, -8), (-d + 0.08, 8)):
            for q in (-1, 1):
                p.box((s * 0.42 + q * 0.13, y, 0.355), (0.034, 0.034, 0.71), "MH_WoodPine", 0.003, mat=T(0, y, 0.71) @ rotx(a) @ T(0, -y, -0.71))
        for z in (0.69, 0.3):
            p.box((s * 0.42, -d / 2, z), (0.3, 0.04 if z > 0.5 else d - 0.12, 0.034), "MH_WoodPine", 0.003)
    p.cube_col((0, -d / 2, h - 0.03), (w, d, 0.06))
    for s in (-1, 1):
        p.cube_col((s * 0.42, -d / 2, 0.36), (0.32, d - 0.06, 0.7))


@piece("Drawings_Roll", 3, 0.5)
def _(p):
    # a bin of rolled drawings
    p.box((0, 0, 0.16), (0.26, 0.26, 0.32), "MH_CardboardPlain", 0.004)
    p.box((0, 0, 0.318), (0.23, 0.23, 0.006), "MH_PlasticBlack", 0)
    r = p.rng
    for i in range(8):
        x, y = -0.08 + 0.055 * (i % 4), -0.07 + 0.11 * (i // 4) + r.uniform(-0.02, 0.02)
        a, ln, q = r.uniform(-9, 9), r.uniform(0.62, 0.88), r.uniform(0.014, 0.028)
        X = T(x, y, 0.03) @ rotx(a) @ roty(r.uniform(-8, 8))
        p.lathe([(q * 0.7, 0), (q, 0), (q, ln), (q * 0.7, ln), (q * 0.7, 0.0)], "MH_Paper", 14, X)
        if i % 3 == 0:
            p.lathe([(q + 0.0006, ln * 0.6), (q + 0.0012, ln * 0.6), (q + 0.0012, ln * 0.6 + 0.012), (q + 0.0006, ln * 0.6 + 0.012)], "MH_PlasticRed", 14, X)
    p.cube_col((0, 0, 0.3), (0.26, 0.26, 0.6))


@piece("Drawing_Roll_Loose", 0.2, 0.3)
def _(p, ln=0.84, q=0.022):
    p.lathe([(q * 0.7, 0), (q, 0), (q, ln), (q * 0.7, ln), (q * 0.7, 0.0)], "MH_Paper", 16, T(-ln / 2, 0, q) @ roty(90))
    p.cube_col((0, 0, q), (ln, 2 * q, 2 * q))


@piece("Hook_HardHat", 2, 0.8)
def _(p):
    # a hook rail with a hard hat and a hi-vis waistcoat; origin at the rail's middle on the wall
    p.box((0, -0.011, 0), (0.62, 0.022, 0.09), "MH_WoodPine", 0.004)
    for x in (-0.22, 0.0, 0.22):
        p.tube([(x, -0.02, 0.012), (x, -0.06, 0.004), (x, -0.075, 0.02), (x, -0.078, 0.042)], 0.005, "MH_Steel", 8)
        p.tube([(x, -0.02, -0.02), (x, -0.04, -0.034), (x, -0.052, -0.02)], 0.0045, "MH_Steel", 8)
    # the hat hangs by its harness, crown to the room
    X = T(-0.22, -0.065, -0.075) @ rotx(68)
    prof = [(0.0, 0.142), (0.05, 0.138), (0.088, 0.118), (0.108, 0.08), (0.116, 0.03), (0.119, 0.0), (0.116, 0.0), (0.112, 0.03), (0.104, 0.076), (0.084, 0.112), (0.048, 0.131), (0.0, 0.135)][::-1]
    p.lathe(prof, "MH_HardHat", 30, X, squash=(0.94, 1.14))
    p.lathe([(0.117, 0.0), (0.134, -0.006), (0.133, -0.011), (0.115, -0.006)][::-1], "MH_HardHat", 30, X, squash=(0.94, 1.17))
    for s in (-1, 0, 1):
        p.tube([(s * 0.034, -0.125 + 0.25 * t, 0.03 + 0.113 * math.sin(math.pi * (0.1 + 0.8 * t))) for t in [i / 10 for i in range(11)]], 0.006, "MH_HardHat", 6, mat=X)
    _garment(p, (0.16, -0.06, 0.05), 0.23, 0.68, "MH_HiVis", rotz(8), 3.0)
    for z in (0.32, 0.5):
        for sd in (1, -1):
            p.sheet(lambda u, v, sd=sd, z=z: ((u - 0.5) * 2 * 0.25 * (1 + 0.1 * z), -sd * (0.028 * (1 - ((u - 0.5) * 2) ** 2) ** 0.5 * 0.9 + 0.004), -z - v * 0.05), 12, 2, "MH_Steel", 0.001, 0.5, 0.05, mat=T(0.16, -0.06, 0.05) @ rotz(8))


@piece("Shelf_Truss", 5, 0.7)
def _(p, w=0.95):
    # her model bridge on a shelf: a Warren truss in balsa, soldered pins, a card deck; origin at the middle of the shelf's back edge
    p.box((0, -0.095, 0), (w, 0.19, 0.022), "MH_WoodPine", 0.003)
    for s in (-1, 1):
        p.tube([(s * 0.36, -0.006, -0.15), (s * 0.36, -0.006, -0.018), (s * 0.36, -0.16, -0.018)], 0.006, "MH_BlackMetal", 6)
    n, L_, h = 8, 0.76, 0.11
    for y in (-0.055, -0.135):
        z0, z1 = 0.045, 0.045 + h
        for a, b in (((-L_ / 2, z0), (L_ / 2, z0)), ((-L_ / 2 + L_ / n / 2, z1), (L_ / 2 - L_ / n / 2, z1))):
            p.box(((a[0] + b[0]) / 2, y, a[1]), (b[0] - a[0], 0.007, 0.009), "MH_WoodPine", 0.001)
        for i in range(n):
            x0 = -L_ / 2 + i * L_ / n
            for xa, za, xb, zb in ((x0, z0, x0 + L_ / n / 2, z1), (x0 + L_ / n / 2, z1, x0 + L_ / n, z0)):
                p.tube([(xa, y, za), (xb, y, zb)], 0.003, "MH_WoodPine", 5)
                p.cyl((xa, y - 0.006, za), (xa, y + 0.006, za), 0.005, "MH_Brass", 8)
    p.box((0, -0.095, 0.052), (L_, 0.084, 0.003), "MH_Paper", 0)
    for i in range(n):
        x = -L_ / 2 + (i + 0.5) * L_ / n
        p.tube([(x, -0.055, 0.045 + h), (x, -0.135, 0.045 + h)], 0.0025, "MH_WoodPine", 5)
    for s in (-1, 1):
        p.box((s * (L_ / 2 - 0.02), -0.095, 0.027), (0.05, 0.13, 0.032), "MH_WoodDark", 0.003)
    p.cube_col((0, -0.095, 0.07), (w, 0.19, 0.18))


@piece("SpiritLevel_A", 0.9, 0.4)
def _(p):
    p.box((0, 0, 0.03), (0.6, 0.022, 0.056), "MH_PlasticYellow", 0.003, 2)
    for x, r in ((0.0, 0), (-0.22, 90), (0.22, 90)):
        p.box((x, 0, 0.034), (0.07, 0.024, 0.03), "MH_PlasticBlack", 0.003)
        p.cyl((x - 0.024, 0, 0.036), (x + 0.024, 0, 0.036), 0.0075, "MH_VialGreen", 12)
    for s in (-1, 1):
        p.box((s * 0.301, 0, 0.03), (0.008, 0.026, 0.06), "MH_Rubber", 0.002)
    p.cube_col((0, 0, 0.03), (0.61, 0.026, 0.06))


@piece("CrackGauge_A", 0.1, 0.9)
def _(p):
    # a tell-tale screwed across a crack: two plates that slide over each other, and the crack; origin at its middle on the wall
    r = p.rng
    for sg in (-1, 1):                                          # the crack runs up through it
        x, pts = 0.0, []
        for i in range(12):
            x += r.uniform(-0.016, 0.018)
            pts.append((x, -0.0022, sg * i * 0.055))
        p.tube(pts, 0.0032, "MH_PlasticBlack", 4, taper=lambda t: 1.0 - 0.8 * t)
    p.box((0.034, -0.004, 0), (0.12, 0.004, 0.05), "MH_PlasticWhite", 0.001)
    p.box((-0.034, -0.008, 0.003), (0.12, 0.003, 0.05), "MH_FrostGlass", 0.001)
    p.box((-0.01, -0.0098, 0.003), (0.0012, 0.0006, 0.046), "MH_PlasticRed", 0)
    p.box((-0.01, -0.0098, 0.003), (0.05, 0.0006, 0.0012), "MH_PlasticRed", 0)
    for i in range(6):
        p.box((-0.022 + i * 0.008, -0.0064, 0.0), (0.0008, 0.0006, 0.044), "MH_PlasticBlack", 0)
        p.box((0.0, -0.0064, -0.02 + i * 0.008), (0.05, 0.0006, 0.0008), "MH_PlasticBlack", 0)
    for x in (-0.085, 0.085):
        for z in (-0.016, 0.018):
            p.cyl((x, -0.004, z), (x, -0.0115, z), 0.0035, "MH_Steel", 8)
    for i in range(5):                                          # dates in pencil beside it
        p.box((0.17, -0.0012, 0.03 - i * 0.022), (r.uniform(0.05, 0.085), 0.0005, 0.004), "MH_BookBlack", 0)


@piece("Timber_Block", 1.6, 0.7)
def _(p):
    # an offcut of 10 x 10 post, 30 cm long: goes under the wardrobe once it is up
    p.box((0, 0, 0.05), (0.3, 0.1, 0.1), "MH_WoodPine", 0.004, 2)
    p.cube_col((0, 0, 0.05), (0.3, 0.1, 0.1))


@piece("Gas_Pipe_Torn", 4, 0.8)
def _(p):
    # down the wall beside the door, through the cock at 1.30 m, along to where the cooker stood, torn off and bent out.
    # Origin on the floor at the wall under the pipe; the break is at x -0.27, y -0.21, z 0.33 of this piece (front -Y).
    C = "MH_Copper"
    p.tube([(0, -0.035, 2.74), (0, -0.035, 1.36)], 0.011, C, 12)
    p.tube([(0, -0.035, 1.24), (0, -0.035, 0.42), (-0.012, -0.035, 0.375), (-0.05, -0.035, 0.36), (-0.19, -0.035, 0.36), (-0.235, -0.055, 0.358), (-0.26, -0.11, 0.352), (-0.27, -0.21, 0.33)], 0.011, C, 12)
    p.lathe([(0.0112, 0.0), (0.0135, 0.004), (0.0165, 0.016), (0.0155, 0.018), (0.0098, 0.002)], C, 12, T(-0.27, -0.2, 0.332) @ rotx(78))
    for z in (0.7, 1.05, 1.7, 2.3):
        p.box((0, -0.02, z), (0.04, 0.034, 0.02), "MH_Brass", 0.004)
    for z in (1.355, 1.245):
        p.cyl((0, -0.035, z - 0.014), (0, -0.035, z + 0.014), 0.0175, "MH_Brass", 6)


@piece("Gas_Cock", 0.4, 0.8)
def _(p):
    # quarter-turn cock: origin on its spindle, which points out of the wall (-Y); lever upright along the pipe: open. A
    # quarter turn about Y shuts it.
    p.cyl((0, 0.012, -0.05), (0, 0.012, 0.05), 0.0165, "MH_Brass", 14)
    p.cyl((0, 0.02, 0), (0, -0.026, 0), 0.0125, "MH_Brass", 12)
    p.cyl((0, -0.026, 0), (0, -0.031, 0), 0.0105, "MH_Steel", 6)
    p.box((0, -0.024, 0.045), (0.017, 0.005, 0.11), "MH_PlasticYellow", 0.002, 2)
    p.box((0, -0.024, 0.0), (0.026, 0.005, 0.03), "MH_PlasticYellow", 0.002, 2)
    p.cube_col((0, -0.005, 0.02), (0.06, 0.06, 0.16))


@piece("Cables_Live", 2, 0.9)
def _(p, ln=1.62):
    # the flat's own ring come down out of the ceiling, still fed: origin at the ceiling, plumb, bare ends at the bottom
    r = p.rng
    for i in range(9):
        a = i * TAU / 9
        l1 = ln * (1.0 if i < 4 else r.uniform(0.55, 0.92))
        rr = 0.012 + 0.02 * (i % 3)
        pts = []
        for q in range(19):
            t = q / 18
            sp = rr + 0.10 * max(0.0, t - 0.55) * (0.4 + (i % 4) * 0.3)
            pts.append((sp * math.cos(a + t * 5.2) + 0.03 * math.sin(t * 5), sp * math.sin(a + t * 5.2), -t * l1))
        p.tube(pts, (0.0052, 0.004, 0.0062)[i % 3], ("MH_PlasticWhite", "MH_FabGrey", "MH_PlasticBlack")[i % 3], 7)
        e, d = Vector(pts[-1]), (Vector(pts[-1]) - Vector(pts[-2])).normalized()
        for j in range(3):                                      # cores stripped to bright copper
            o = Vector((math.cos(j * 2.1 + i), math.sin(j * 2.1 + i), 0)) * 0.012
            m1 = e + d * 0.03 + o
            p.tube([e, m1], 0.0018, ("MH_PlasticRed", "MH_PlasticBlack", "MH_PlasticGreen")[j], 5)
            p.tube([m1, m1 + d * 0.022 + o * 0.4], 0.0011, "MH_Copper", 4)
    for z in (-0.35, -0.8):
        p.lathe([(0.036, 0), (0.0385, 0.0), (0.0385, 0.012), (0.036, 0.012)], "MH_PlasticBlack", 14, T(0.012, 0, z))
    p.tube([(0.06, 0.0, 0.02), (0.06, 0.02, -0.18), (0.075, 0.06, -0.34)], 0.0105, "MH_Steel", 10)
    p.cube_col((0, 0, -ln / 2), (0.14, 0.14, ln))


@piece("FuseBoard_A", 9, 0.8)
def _(p, w=0.44, h=0.36, d=0.11):
    # the consumer unit in its white box: origin at its middle on the wall; its door hangs open to the right, away from whoever comes from the hall. The
    # main switch is the block on the right; its red lever is a piece of mission 1.3 (SM_Court_FuseOn, _FuseOff in td_court_pieces.py), because it moves
    E = "MH_PlasticWhite"
    p.box((0, -0.004, 0), (w + 0.1, 0.008, h + 0.34), "MH_WoodPine", 0.002, grain=2, mat=T(0, 0, 0.07))
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.004), -d / 2, 0), (0.008, d, h), E, 0.002)
        p.box((0, -d / 2, s * (h / 2 - 0.004)), (w, d, 0.008), E, 0.002)
    p.box((0, -0.06, 0), (w - 0.016, 0.004, h - 0.016), E, 0)
    p.box((0, -0.064, 0.03), (w - 0.06, 0.006, 0.11), "MH_PlasticBlack", 0.001)
    for i in range(8):
        x = -w / 2 + 0.055 + i * 0.036
        p.box((x, -0.074, 0.03), (0.031, 0.024, 0.09), "MH_PlasticWhite", 0.002)
        on = i not in (0, 4)
        p.box((x, -0.092, 0.03 + (0.013 if on else -0.013)), (0.011, 0.016, 0.022), "MH_PlasticBlack", 0.002)
    p.box((w / 2 - 0.062, -0.076, 0.03), (0.05, 0.028, 0.1), "MH_PlasticWhite", 0.002)
    p.box((w / 2 - 0.062, -0.0905, 0.03), (0.022, 0.002, 0.056), "MH_PlasticBlack", 0.0005)          # the slot the lever moves in
    for i in range(9):
        p.box((-w / 2 + 0.055 + i * 0.036, -0.0625, -0.06), (0.026, 0.001, 0.014), "MH_Paper", 0)
    X = T(w / 2, -d, 0) @ rotz(124) @ T(-w / 2, d, 0)               # the door, swung open to the right
    p.box((0, -d - 0.004, 0), (w, 0.007, h), E, 0.002, mat=X)
    k = 0.004
    p.sheet(lambda u, v: ((0.5 - u) * 0.3 - 0.02, -d + 0.0005, (v - 0.5) * 0.24), 2, 2, "MH_Drawings", 0.0006, 0.31, 0.27, mat=X, uv0=(0.5 + k, 0.23))
    for i, x in enumerate((-0.15, -0.09, 0.06, 0.14)):
        p.cyl((x, -0.04, h / 2), (x, -0.04, 1.1), 0.0105, "MH_Steel", 10)
    p.box((0.0, -0.05, -0.27), (0.17, 0.09, 0.12), "MH_PlasticBlack", 0.008, 2)      # the meter under it
    p.sheet(lambda u, v: (-0.055 + 0.11 * u, -0.0965, -0.295 + 0.05 * v), 1, 1, "MH_Drawings", 0.0006, 0.155, 0.097, uv0=(0.823, 0.373))
    p.tube([(0.05, -0.05, -0.21), (0.05, -0.05, -h / 2)], 0.009, "MH_PlasticBlack", 8)
    p.cube_col((0, -d / 2, 0), (w, d, h))


def _bar(p, pts, r, ribs=True, closed=False, cling=0.20):
    # a reinforcing bar out of broken concrete, like the slabs' own (td_hc_rebar.py): slanting ribs, and in G of its colour how much cement paste may still
    # stick to it: all over its root, none further out than cling metres. MH_Rebar turns that into grey patches on dark rust
    q = random.Random("%.3f %.3f %.3f" % tuple(pts[0]))                    # its own dice: the piece's stay as they were
    way, grow = [Vector(c) for c in pts], None
    if ribs:
        fine = []
        for i in range(len(way) - 1):
            a, b, c, d = way[max(i - 1, 0)], way[i], way[i + 1], way[min(i + 2, len(way) - 1)]
            n = max(2, round((c - b).length / 0.011))
            for k in range(n):
                t = k / n
                fine.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t))
        way = fine + [way[-1]]
        last = len(way) - 1
        grow = lambda t: 0.94 if t in (0.0, 1.0) or round(t * last) % 2 else 1.13
    du, dv = q.random(), q.random()                                        # no two bars are rusty in the same places
    for f in p.tube(way, r, "MH_Rebar", 8, closed=closed, taper=grow):
        for lp in f.loops:
            c, s = lp[p.col], lp[p.uv].uv.y
            lp[p.col] = (c[0], 0.0 if len(f.verts) > 4 else max(0.0, min(1.0, 1.3 - s / cling)) if cling else 0.8, c[2], 1)      # its torn end is bare
            lp[p.uv].uv = (lp[p.uv].uv.x + du, s + dv)


@piece("Column_RC", 600, 0.9)
def _(p, h=2.75, a=0.3):
    # the frame's own column: 30 x 30 reinforced concrete, one corner spalled down to the steel; origin at the middle of its foot
    bm, n = p.bm, 60
    r, s = p.rng, 9
    sd = 3.3
    rings = []
    for j in range(n + 1):
        z = h * j / n
        row = []
        for side in range(4):
            for i in range(s):
                t = -0.5 + i / s
                x, y = {0: (t, -0.5), 1: (0.5, t), 2: (-t, 0.5), 3: (-0.5, -t)}[side]
                q = Vector((x * a, y * a, z))
                c = Vector((math.copysign(0.5, x), math.copysign(0.5, y))) if abs(abs(x) - 0.5) < 1e-6 and abs(abs(y) - 0.5) < 1e-6 else None
                bite = 0.0
                for cx, cy, z0, zr, dp in ((0.5, 0.5, 1.0, 0.75, 0.075), (-0.5, 0.5, 2.1, 0.4, 0.05), (0.5, -0.5, 0.35, 0.3, 0.04)):
                    dd = math.hypot(x - cx, y - cy)
                    bite = max(bite, dp * max(0.0, 1 - dd / 0.55) ** 0.7 * max(0.0, 1 - ((z - z0) / zr) ** 2) ** 0.5 * (1.0 + 0.9 * noise.noise(Vector((x * 9, y * 9 + sd, z * 11)))))
                n1 = 0.0015 * noise.noise(Vector((x * 14 + sd, y * 14, z * 9)))
                k = 1.0 - (bite * 2.2 + n1) / a
                row.append(bm.verts.new((x * a * k, y * a * k, z)))
                if c is not None and bite < 0.004:
                    row[-1].co.x *= 0.975
                    row[-1].co.y *= 0.975
        rings.append(row)
    m, m2 = len(rings[0]), []
    fs = []
    for j in range(n):
        for i in range(m):
            f = bm.faces.new((rings[j][i], rings[j][(i + 1) % m], rings[j + 1][(i + 1) % m], rings[j + 1][i]))
            f.normal_update()
            c = f.calc_center_median()
            (m2 if min(a / 2 - abs(c.x), a / 2 - abs(c.y)) > 0.012 or (abs(c.x) + abs(c.y) < a * 0.93 and abs(abs(c.x) - abs(c.y)) < 0.05) else fs).append(f)
    p._finish(fs, "MH_Concrete", 2)
    if m2:
        p._finish(m2, "MH_Fracture", 2)
    for x, y in ((0.108, 0.108), (-0.108, 0.108), (0.108, -0.108), (-0.108, -0.108)):
        _bar(p, [(x + 0.002 * math.sin(z * 5), y, z) for z in [h * i / 12 for i in range(13)]], 0.009, ribs=False, cling=0.0)
    for i in range(14):
        z = 0.12 + i * 0.19
        q = 0.119
        _bar(p, [(q, q, z), (-q, q, z), (-q, -q, z), (q, -q, z)], 0.0045, ribs=False, closed=True, cling=0.0)
    p.cube_col((0, 0, h / 2), (a, a, h))


@piece("WallStub_RC", 260, 0.9)
def _(p, ln=0.62, t=0.16, h=0.86):
    # what is left of a concrete upstand: solid, cast with the slab, its bars standing out of the break. Long side along Y;
    # origin at the middle of its foot
    bm, nx, nz = p.bm, 14, 16
    sd = 8.1
    top = lambda y: h * (0.86 + 0.16 * noise.noise(Vector((y * 5 + sd, 0, 0))) + 0.07 * noise.noise(Vector((y * 17 + sd, 3, 0)))) - 0.22 * max(0.0, y / ln)
    grid = {}
    for sx in (-1, 1):
        for i in range(nx + 1):
            y = -ln / 2 + ln * i / nx
            for j in range(nz + 1):
                z = top(y) * j / nz
                e = 0.012 * noise.noise(Vector((y * 8, z * 8, sx * 3 + sd))) * (j / nz) ** 2
                grid[(sx, i, j)] = bm.verts.new((sx * (t / 2 + e), y, z))
    side, brk = [], []
    for i in range(nx):
        for j in range(nz):
            side.append(bm.faces.new((grid[(1, i, j)], grid[(1, i + 1, j)], grid[(1, i + 1, j + 1)], grid[(1, i, j + 1)])))
            side.append(bm.faces.new((grid[(-1, i + 1, j)], grid[(-1, i, j)], grid[(-1, i, j + 1)], grid[(-1, i + 1, j + 1)])))
        mid = [bm.verts.new((0.02 * noise.noise(Vector((i, 1, sd))), -ln / 2 + ln * q / nx, top(-ln / 2 + ln * q / nx) + 0.022 + 0.02 * noise.noise(Vector((q * 2.0, 5, 1))))) for q in (i, i + 1)] if i == 0 else [mid[1], bm.verts.new((0.02 * noise.noise(Vector((i, 1, sd))), -ln / 2 + ln * (i + 1) / nx, top(-ln / 2 + ln * (i + 1) / nx) + 0.022 + 0.02 * noise.noise(Vector(((i + 1) * 2.0, 5, 1)))))]
        brk.append(bm.faces.new((grid[(1, i, nz)], grid[(1, i + 1, nz)], mid[1], mid[0])))
        brk.append(bm.faces.new((mid[0], mid[1], grid[(-1, i + 1, nz)], grid[(-1, i, nz)])))
    for i, w in ((0, 1), (nx, -1)):
        for j in range(nz):
            q = (grid[(-1, i, j)], grid[(1, i, j)], grid[(1, i, j + 1)], grid[(-1, i, j + 1)])
            brk.append(bm.faces.new(q if w > 0 else q[::-1]))
    for f in side + brk:
        f.normal_update()
    p._finish(side, "MH_Concrete", 2)
    p._finish(brk, "MH_Fracture", 2)
    r = p.rng
    for i in range(4):
        for sx in (-1, 1):
            y = -ln / 2 + 0.07 + i * (ln - 0.14) / 3
            z0, l1, a = top(y) - 0.05, r.uniform(0.22, 0.5), r.uniform(-0.4, 1.0)
            pts = [(sx * 0.045, y, z0)]
            for q in range(1, 8):
                b = a * (q / 7) ** 2
                pts.append((pts[-1][0] + r.uniform(-0.003, 0.003) + 0.006 * sx, pts[-1][1] + l1 / 7 * math.sin(b), pts[-1][2] + l1 / 7 * math.cos(b)))
            _bar(p, pts, 0.007)
    p.cube_col((0, 0, 0.38), (t, ln, 0.76))


@piece("Ceiling_Hanging", 25, 0.9)
def _(p, w=2.2, ln=1.62):
    # a sheet of lath and plaster ceiling still held by its top edge, hanging plumb across the open side; origin at the
    # middle of that edge, at the ceiling; plaster to -Y, laths to +Y
    sd = 4.4
    low = lambda x: ln * (0.88 + 0.16 * noise.noise(Vector((x * 1.4 + sd, 0, 0))) + 0.10 * noise.noise(Vector((x * 5 + sd, 2, 0))) + 0.04 * noise.noise(Vector((x * 14 + sd, 5, 0))))
    def fn(u, v):
        x = (u - 0.5) * w
        z = -v * low(x)
        y = 0.05 * math.sin(v * 2.6) + 0.03 * noise.noise(Vector((x * 2, z * 2, sd))) + 0.09 * (1 - v) ** 6
        return (x + 0.03 * noise.noise(Vector((z * 4, 1, sd))) * (1 if 0.02 < u < 0.98 else 1.6), y, z)
    p.sheet(fn, 44, 30, "MH_WoodWhite", 0.017, w, ln, back="MH_PlasterRaw")
    r = p.rng
    for i in range(22):
        z = -0.03 - i * 0.068
        a, b = -w / 2 + r.uniform(-0.1, 0.12), w / 2 + r.uniform(-0.12, 0.1)
        if -z > ln * 0.8:
            a, b = a + r.uniform(0, 0.8), b - r.uniform(0, 0.9)
        if b - a > 0.2:
            y = 0.05 * math.sin(-z / ln * 2.6) + 0.016 + 0.09 * (1 + z / ln) ** 6
            p.box(((a + b) / 2, y, z), (b - a, 0.007, 0.03), "MH_WoodPine", 0.001, mat=T(0, 0, z) @ roty(r.uniform(-0.8, 0.8)) @ T(0, 0, -z))
    p.cube_col((0, 0.05, -0.72), (w, 0.09, 1.44))


# ------------------------------------------------------------------ what the break left
@piece("Debris_Board", 6, 0.8)
def _(p):
    # a slab of ceiling plaster, laths on its back
    import mathutils
    r = p.rng
    pts = [(0.5 * math.cos(a) * r.uniform(0.7, 1.1), 0.34 * math.sin(a) * r.uniform(0.7, 1.15)) for a in [k * TAU / 15 for k in range(15)]]
    bm = p.bm
    a = [bm.verts.new((x, y, 0.004 + 0.02 * noise.noise(Vector((x * 3, y * 3, 0))))) for x, y in pts]
    b = [bm.verts.new((v.co.x * 0.985, v.co.y * 0.985, v.co.z + 0.019)) for v in a]
    fs = [bm.faces.new(b), bm.faces.new(a[::-1])] + [bm.faces.new((a[i], a[(i + 1) % 15], b[(i + 1) % 15], b[i])) for i in range(15)]
    for f in fs:
        f.normal_update()
    p._finish(fs, "MH_PlasterRaw", 0, smooth=False)
    for i in range(6):
        y = -0.24 + i * 0.095
        p.box((r.uniform(-0.05, 0.05), y, 0.028), (r.uniform(0.6, 0.95), 0.03, 0.007), "MH_WoodPine", 0.001)
    p.cube_col((0, 0, 0.014), (0.9, 0.6, 0.03))


@piece("Debris_Board_B", 3, 0.8)
def _(p):
    # a smaller piece, face up: the paint still on it
    r = p.rng
    n = 11
    pts = [(0.27 * math.cos(a) * r.uniform(0.6, 1.2), 0.2 * math.sin(a) * r.uniform(0.6, 1.2)) for a in [k * TAU / n for k in range(n)]]
    bm = p.bm
    a = [bm.verts.new((x, y, 0.0)) for x, y in pts]
    b = [bm.verts.new((x * 0.96, y * 0.96, 0.017 + 0.004 * r.random())) for x, y in pts]
    top, rest = [bm.faces.new(b)], [bm.faces.new(a[::-1])] + [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    for f in top + rest:
        f.normal_update()
    p._finish(top, "MH_WoodWhite", 0, smooth=False)
    p._finish(rest, "MH_PlasterRaw", 0, smooth=False)
    p.cube_col((0, 0, 0.01), (0.46, 0.34, 0.022))


def _shard(p, m, s, at, lie=9.0):
    # one piece of what came down, with the edges it broke along: a plate of plaster, a lump of block, the corner of a brick. s its length, at where it lies
    import bmesh
    r, bm = p.rng, p.bm
    if m == "MH_PlasterRaw":                                              # plaster comes off in plates
        t, n, a0 = min(0.016, 0.005 + 0.09 * s) * r.uniform(0.8, 1.2), r.randint(5, 8), r.uniform(0, TAU)
        ring = []
        for i in range(n):
            a, q = a0 + TAU * (i + r.uniform(-0.30, 0.30)) / n, 0.5 * s * r.uniform(0.62, 1.05)
            ring.append((1.2 * q * math.cos(a), 0.9 * q * math.sin(a)))
        lo = [bm.verts.new((x, y, -t / 2)) for x, y in ring]
        hi = [bm.verts.new((x * q, y * q, t / 2 + r.uniform(-0.12, 0.12) * t)) for (x, y), q in ((c, r.uniform(0.78, 0.98)) for c in ring)]
        bm.faces.new(lo[::-1])
        c = bm.verts.new((0, 0, t * r.uniform(0.40, 0.62)))
        for i in range(n):
            k = (i + 1) % n
            bm.faces.new((lo[i], lo[k], hi[k], hi[i]))
            bm.faces.new((hi[i], hi[k], c))
        vs = lo + hi + [c]
    else:                                                                  # block and brick in lumps: old faces square to each other, broken ones across them
        d = (s, s * r.uniform(0.55, 0.95), min(0.065, s * r.uniform(0.40, 0.75)))
        vs = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        for v in vs:
            v.co = Vector([v.co[a] * d[a] for a in range(3)])
        for _i in range(r.choice((2, 3, 3, 4))):
            no = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.9))).normalized()
            reach = 0.5 * sum(abs(no[a]) * d[a] for a in range(3))
            geo = L.uniq(vs + [e for v in vs for e in v.link_edges] + [f for v in vs for f in v.link_faces])
            cut = bmesh.ops.bisect_plane(bm, geom=geo, plane_co=no * reach * r.uniform(0.42, 0.74), plane_no=no, clear_outer=True)["geom_cut"]
            rim = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
            if rim:
                bmesh.ops.holes_fill(bm, edges=rim, sides=0)
            vs = L.uniq([v for v in vs if v.is_valid] + [v for v in cut if isinstance(v, bmesh.types.BMVert)])
        lie = r.choice((lie, 40.0))
    fs = list(L.faces_of(vs))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    p._finish(fs, m, 0, smooth=False)
    R = rotz(r.uniform(0, 360)) @ rotx(r.gauss(0, lie)) @ roty(r.gauss(0, lie))
    for v in vs:
        v.co = R @ v.co
    low, high = min(v.co.z for v in vs), max(v.co.z for v in vs)
    for v in vs:
        v.co += Vector(at) - Vector((0, 0, low + 0.06 * (high - low)))


@piece("Debris_Chunks", 4, 0.8)
def _(p):
    # a handful of broken plaster and block, the crumbs that came off them round it
    r = p.rng
    for i in range(46):
        rr = abs(r.gauss(0, 0.2 if i < 26 else 0.27))
        a = r.uniform(0, TAU)
        big = i < 26
        s = max(0.02, r.uniform(0.045, 0.15) * (1.15 - 1.3 * rr)) if big else r.uniform(0.010, 0.030)
        m = r.choice(("MH_PlasterRaw", "MH_PlasterRaw", "MH_PlasterRaw", "MH_Block", "MH_BrickRaw"))
        _shard(p, m, s if m == "MH_PlasterRaw" or not big else s * 0.72, (rr * math.cos(a), rr * math.sin(a), 0.012 * max(0.0, 1.0 - rr / 0.16) * (i % 3) if big else 0.0))
    p.cube_col((0, 0, 0.025), (0.36, 0.36, 0.05))


@piece("Debris_Heap", 30, 0.9)
def _(p):
    # plaster dust and rubble swept into a drift against whatever stopped it; long side along X, high side at +Y
    def fn(u, v):
        x, y = (u - 0.5) * 1.5, (v - 0.5) * 0.8
        e = max(0.0, 1 - (2 * u - 1) ** 2) ** 0.8 * max(0.0, math.sin(math.pi * min(1, v * 0.86 + 0.02))) ** 1.1
        h = 0.17 * e * (0.7 + 0.8 * noise.noise(Vector((u * 5, v * 4, 2)))) + 0.02 * e * noise.noise(Vector((u * 21, v * 13, 4)))
        for q, w in ((19.0, 0.024), (43.0, 0.012)):                       # the small stuff in it lies in lumps, not in waves
            near = noise.voronoi(Vector((x * q, y * q, 3.1)))
            lump = 0.5 + 0.5 * noise.noise(near[1][0] * 7.7)
            h += w * min(1.0, 1.6 * e) * lump * max(0.0, 1.0 - 1.5 * near[0][0]) ** 0.6
        # its foot dips under the floor, so its outline is where the two meet: ragged, never a sheet's edge
        return (x + 0.05 * noise.noise(Vector((v * 6, 1, 1))), y + 0.05 * noise.noise(Vector((u * 9, 3, 1))), max(-0.03, h - 0.02 + 0.022 * noise.noise(Vector((u * 13, v * 9, 8))) + 0.014 * noise.noise(Vector((u * 34, v * 19, 11)))))
    p.sheet(fn, 118, 64, "MH_Rubble", 0.006, 1.5, 0.8)
    r = p.rng
    for i in range(330):
        u, v = r.betavariate(2, 2), r.betavariate(2.4, 2)
        big = i < 110
        if not big:                                                        # crumbs, most of them where the drift runs out
            u, v = r.uniform(0.01, 0.99), r.uniform(0.02, 0.98)
        c = Vector(fn(u, v))
        if not big and c.z > r.choice((0.012, 0.03, 0.2)):
            continue
        s = r.choice((0.018, 0.026, 0.036, 0.055, 0.085, 0.12)) * r.uniform(0.7, 1.2) if big else r.uniform(0.007, 0.026)
        m = r.choice(("MH_PlasterRaw", "MH_PlasterRaw", "MH_Block", "MH_BrickRaw") if big else ("MH_PlasterRaw", "MH_PlasterRaw", "MH_Block"))
        _shard(p, m, s if m == "MH_PlasterRaw" else s * 0.8, Vector((c.x, c.y, max(0.0, c.z) - 0.05 * s)), 16.0 if big else 8.0)
    for i in range(5):
        a = r.uniform(-60, 60)
        p.box((0, 0, 0), (r.uniform(0.25, 0.6), 0.03, 0.007), "MH_WoodPine", 0.001, mat=T(r.uniform(-0.5, 0.5), r.uniform(-0.2, 0.2), 0.12) @ rotz(a) @ roty(r.uniform(-20, 20)))
    p.cube_col((0, 0.02, 0.05), (1.1, 0.5, 0.1))


for _n, _s in (("Debris_Crumbs", 1), ("Debris_Crumbs_B", 2)):
    @piece(_n, 1, 0.9)
    def _(p, s=_s):
        # crumbs of plaster and mortar nobody would trip over, thicker towards one end: no collision, they go anywhere
        r = random.Random(s * 77)
        for i in range(130):
            x, y = r.gauss(0, 0.34), r.gauss(0.05, 0.24)
            q = min(0.016, 0.0035 + abs(r.gauss(0, 0.0065)))
            n = r.choice((4, 5))
            a0 = r.uniform(0, TAU)
            lo = [p.bm.verts.new((x + q * 1.2 * math.cos(a0 + TAU * j / n) * r.uniform(0.6, 1.1), y + q * math.sin(a0 + TAU * j / n) * r.uniform(0.6, 1.1), 0.0)) for j in range(n)]
            hi = [p.bm.verts.new((v.co.x + r.uniform(-0.3, 0.3) * q, v.co.y + r.uniform(-0.3, 0.3) * q, q * r.uniform(0.5, 1.0))) for v in lo]
            for v in hi:
                v.co = Vector((x, y, v.co.z)).lerp(v.co, 0.72)
            fs = [p.bm.faces.new(hi)] + [p.bm.faces.new((lo[j], lo[(j + 1) % n], hi[(j + 1) % n], hi[j])) for j in range(n)]
            for f in fs:
                f.normal_update()
            p._finish(fs, r.choice(("MH_PlasterRaw", "MH_PlasterRaw", "MH_Block", "MH_Rubble")), 0, smooth=False)
        p.cube_col((0, 0, 0.005), (0.6, 0.4, 0.01))


@piece("Insulation_A", 1.5, 0.95)
def _(p):
    # a torn batt of glass wool
    p.soft((0, 0, 0.06), (0.8, 0.46, 0.11), "MH_Insulation", 0.035, n=[22, 14, 5], puff=0.02, wrinkle=0.035)
    p.cube_col((0, 0, 0.05), (0.76, 0.42, 0.1))


def _flex(p, x, ln, r, m, seed, loop=False, y=0.0):
    pts = [(x + 0.06 * math.sin(t * 4.4 + seed) * t, y + 0.04 * math.sin(t * 6 + seed * 2) * t - 0.04 * (1 - t) ** 4, -t * ln) for t in [k / 16 for k in range(17)]]
    if loop:
        e = pts[-1]
        pts += [(e[0] + 0.03, e[1], e[2] - 0.02), (e[0] + 0.05, e[1] + 0.02, e[2] + 0.015), (e[0] + 0.03, e[1] + 0.03, e[2] + 0.05)]
    p.tube(pts, r, m, 6)
    return pts[-1]


@piece("Cables_A", 1, 0.9)
def _(p):
    # flex and conduit tails on their own weight; origin where they leave the slab
    _flex(p, -0.06, 0.72, 0.004, "MH_PlasticBlack", 0.4)
    _flex(p, 0.02, 1.25, 0.0035, "MH_FabGrey", 2.2, True)
    p.tube([(0.1, 0.0, 0.0), (0.1, 0.012, -0.1), (0.105, 0.05, -0.22), (0.13, 0.11, -0.3)], 0.01, "MH_Steel", 10)


@piece("Cables_B", 1, 0.9)
def _(p):
    e = _flex(p, 0.0, 0.95, 0.0045, "MH_FabGrey", 1.1)
    p.box((0, 0, -0.03), (0.08, 0.03, 0.08), "MH_PlasticCream", 0.004, mat=T(*e) @ roty(14))
    _flex(p, 0.09, 0.4, 0.006, "MH_CastIron", 5.1)


@piece("Cables_C", 1, 0.9)
def _(p):
    _flex(p, 0.0, 1.7, 0.005, "MH_PlasticBlack", 3.3, True)
    _flex(p, 0.05, 1.5, 0.0035, "MH_PlasticBlack", 3.9)
    _flex(p, -0.05, 0.55, 0.0035, "MH_PlasticRed", 0.9)


@piece("Cables_D", 1, 0.9)
def _(p):
    # a length of conduit still clipped to a strip of lath
    p.tube([(0, 0, 0), (0.0, 0.03, -0.25), (0.02, 0.10, -0.5), (0.02, 0.13, -0.9)], 0.0105, "MH_Steel", 10)
    p.box((0.03, 0.1, 0.0), (0.03, 0.008, 0.62), "MH_WoodPine", 0.001, mat=T(0, 0, -0.52) @ rotx(-7))
    _flex(p, 0.02, 0.5, 0.004, "MH_FabGrey", 1.7, y=0.13)


@piece("Pipe_Bent", 3, 0.6)
def _(p):
    # water and waste pipes torn off at the slab's edge and bent down; origin in the edge, run out along +Y
    p.tube([(0, -0.15, 0), (0, 0.1, 0.0), (0.01, 0.22, -0.03), (0.02, 0.3, -0.12), (0.03, 0.33, -0.3), (0.03, 0.34, -0.55)], 0.011, "MH_Copper", 10)
    p.tube([(0.07, -0.15, 0), (0.07, 0.06, 0.0), (0.075, 0.14, -0.03), (0.09, 0.18, -0.14), (0.1, 0.185, -0.26)], 0.011, "MH_Copper", 10)
    p.tube([(-0.12, -0.2, 0.0), (-0.12, 0.34, -0.02)], 0.025, "MH_CastIron", 14)
    p.lathe([(0.025, 0), (0.033, 0.004), (0.033, 0.05), (0.025, 0.054)], "MH_CastIron", 14, T(-0.12, 0.2, -0.013) @ rotx(-90))


def build(name, ao=20):
    return KIT[name]().done(ao)


def clean():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def export_all(only=()):
    clean()
    out, new = {}, 0
    for n in KIT:
        if only and not n.startswith(tuple(only)):
            continue
        ob = build(n)
        new += L.export(ob, os.path.join(OUT, "SM_Home_%s.fbx" % n))
        out[n] = L.tris(ob)
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    print("@@JSON@@" + json.dumps({"pieces": len(out), "changed": new, "tris": sum(out.values()), "most": sorted(out.items(), key=lambda t: -t[1])[:8]}))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args and args[0] == "export":
        export_all(args[1:])


if __name__ == "__main__":
    main()
