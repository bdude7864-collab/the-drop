"""THE DROP - the dressing for Low Bank's fronts: real shopfronts, signs, awnings, shutters, upper-floor dressings, and the
doors, pipes, boxes and windows of the terraced houses. Headless:

    blender -b --factory-startup -P blender/td_front_kit.py        (or python3 blender/td_front_kit.py with Blender's module)

Every mesh here has the same origin and frame as the building it dresses (blender/td_city_lowbank.py: front centre of the
footprint, on the ground, front facing -Y, metres), so unreal/Python/td_ue_fronts.py puts it at the building's own
transform. Writes export/fronts/SM_Front_*.fbx and TD_Fronts_Kit.json (what each mesh dresses, for the placing script).

Shops (units 6 m wide): the rows on Halloran Road near the start each have a dressing of their own (HERO), everything else
shares variants (VARIANTS). Houses: some variants for each terrace mesh (td_front_houses.py).

Materials by slot name:
  M_Front_Paint   painted timber and metal; vertex colour = square root of the linear paint colour, alpha = wear
  M_Front_Signs   the sign atlas; vertex red = 1 for a sign that is lit from inside
  M_Front_Prints  posters, tags, figures, plates, projecting signs (masked)
  M_Front_Glass   shop glass with a display behind it: UV = metres from the display's left foot, red = display / 32,
                  green = lit, blue = whitewash and dirt
  M_Front_Wall    brick that continues the building's own wall (the same material as the building, same house number); black
                  vertex colour = the house's own finish, any other = that colour, as render (alpha 1) or painted brick (alpha 0.3)
  M_Front_Stone   steps, copings, stone dressings;  M_City_Window  upstairs glass;  M_City_Galv  bare metal
  M_Front_Covers  the newsagent's papers (td_front_covers.py)
  M_Front_Kiosk   the telephone kiosk's panes: clear and dirty; UV = metres on the side, from its left post and from the ground
"""
import hashlib
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_front_covers as covers  # noqa: E402
import td_front_textures as tex  # noqa: E402

BASE = tex.BASE
OUT = tex.OUT
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
PAINT, SIGNS, PRINTS, GLASS, WALL, STONE, WINDOW, GALV = ("M_Front_Paint", "M_Front_Signs", "M_Front_Prints", "M_Front_Glass", "M_Front_Wall",
                                                          "M_Front_Stone", "M_City_Window", "M_City_Galv")
COVERS, KIOSK = "M_Front_Covers", "M_Front_Kiosk"
PAVE = 0.15                     # the pavement's top above the buildings' ground level
DISPLAYS = ("bakery", "hardware", "barber", "keys", "pharmacy", "laundry", "butcher", "florist", "books", "cafe", "clothes", "antiques", "electrical", "news",
            "greengrocer", "empty")
TRADE_DISPLAY = {"takeaway": "cafe", "beauty": "barber", "carpets": "clothes", "pets": "hardware", "cycles": "hardware", "deli": "butcher", "bottles": "greengrocer",
                 "office": "books", "furniture": "antiques", "optician": "pharmacy", "chippy": "cafe", "pub": "cafe"}


def lin(c):
    return tuple((v / 255.0) ** 2.2 for v in c)


def enc(c, wear=0.4):
    """A linear colour as the vertex colour the paint material squares again."""
    return (math.sqrt(max(0.0, c[0])), math.sqrt(max(0.0, c[1])), math.sqrt(max(0.0, c[2])), wear)


# paint colours by name (sRGB)
P = {k: lin(v) for k, v in {
    "black": (28, 28, 30), "green": (30, 60, 46), "oxblood": (84, 26, 28), "navy": (28, 40, 66), "cream": (214, 204, 176), "white": (222, 220, 212),
    "slate": (84, 94, 100), "red": (150, 34, 30), "teal": (28, 74, 78), "charcoal": (52, 54, 58), "sage": (134, 148, 126), "mustard": (186, 146, 52),
    "blue": (46, 92, 136), "pink": (206, 168, 168), "brown": (72, 48, 34), "grey": (146, 148, 146), "alu": (150, 152, 154), "bronze": (74, 60, 46),
    "ply": (168, 136, 96), "oldply": (126, 112, 92), "osb": (178, 144, 92), "brass": (164, 126, 58), "lead": (104, 108, 112), "iron": (34, 34, 36),
    "stone": (168, 160, 144), "terracotta": (150, 84, 58), "plastic": (226, 228, 228), "tile": (208, 212, 204), "greentile": (26, 78, 58), "browntile": (88, 46, 30),
    "putty": (176, 166, 148), "sky": (120, 158, 182), "burgundy": (92, 24, 44), "orange": (196, 96, 38), "soil": (60, 46, 34), "leaf": (64, 92, 40), "leaf2": (92, 116, 52),
    "rust": (112, 62, 34), "postred": (150, 22, 20), "steel": (120, 124, 126), "canvas": (206, 198, 176)}.items()}
STONE_COL = (0.5, 0.5, 0.5, 0.5)
OWN = (0.0, 0.0, 0.0, 1.0)      # on M_Front_Wall: the house's own brick or paint; any other colour is a coat of its own


class MB:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.m, self.uv, self.c, self.s, self.mats = [], [], [], [], [], [], []
        self.boxes = []                     # collision boxes: (frame, u0, u1, d0, d1, z0, z1)

    def poly(self, pts, mat, col=(1, 1, 1, 0.4), uv=None, smooth=False):
        if mat == WALL and tuple(col) == (1, 1, 1, 0.4):
            col = OWN
        pts = [Vector(p) for p in pts]
        n = Vector((0.0, 0.0, 0.0))
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            n.x += (a.y - b.y) * (a.z + b.z)
            n.y += (a.z - b.z) * (a.x + b.x)
            n.z += (a.x - b.x) * (a.y + b.y)
        if n.length < 1e-10:
            return
        n.normalize()
        if uv is None:
            if abs(n.z) > 0.999:
                uv = [(p.x, p.y) for p in pts]
            else:
                t = Z.cross(n).normalized()
                b = n.cross(t).normalized()
                uv = [(p.dot(t), p.dot(b)) for p in pts]
        if mat not in self.mats:
            self.mats.append(mat)
        i0 = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(i0, i0 + len(pts))))
        self.m.append(self.mats.index(mat))
        self.uv.append(uv)
        self.c.append(tuple(col) if len(col) == 4 else tuple(col) + (0.4,))
        self.s.append(smooth)


class Frame:
    """A wall seen from outside: u runs right along it, d out from it, z up. Everything is built in it."""

    def __init__(self, mb, o, t):
        self.mb, self.o, self.t = mb, Vector(o), Vector(t).normalized()
        self.n = self.t.cross(Z)

    def P(self, u, d, z):
        return self.o + self.t * u + self.n * d + Z * z

    def shift(self, u):
        return Frame(self.mb, self.o + self.t * u, self.t)

    def solid(self, u0, u1, d0, d1, z0, z1):
        self.mb.boxes.append((self, u0, u1, d0, d1, z0, z1))

    def poly(self, pts, mat, col=(1, 1, 1, 0.4), uv=None, smooth=False):
        self.mb.poly([self.P(*p) for p in pts], mat, col, uv, smooth)

    def box(self, u0, u1, d0, d1, z0, z1, mat, col=(1, 1, 1, 0.4), skip="b", ch=0.0):
        """skip: b back, f front, l r sides, t top, u underside. ch: chamfer on the front edges (they catch the light)."""
        if u1 - u0 < 1e-4 or z1 - z0 < 1e-4:
            return
        p = self.poly
        c = min(ch, (u1 - u0) * 0.45, (z1 - z0) * 0.45, max(0.0, d1 - d0) * 0.9)
        e = d1 - c
        if "f" not in skip:
            p(((u0 + c, d1, z0 + c), (u1 - c, d1, z0 + c), (u1 - c, d1, z1 - c), (u0 + c, d1, z1 - c)), mat, col)
        if c > 0:
            p(((u1 - c, d1, z0 + c), (u1, e, z0), (u1, e, z1), (u1 - c, d1, z1 - c)), mat, col)
            p(((u0, e, z0), (u0 + c, d1, z0 + c), (u0 + c, d1, z1 - c), (u0, e, z1)), mat, col)
            p(((u0 + c, d1, z1 - c), (u1 - c, d1, z1 - c), (u1, e, z1), (u0, e, z1)), mat, col)
            p(((u0, e, z0), (u1, e, z0), (u1 - c, d1, z0 + c), (u0 + c, d1, z0 + c)), mat, col)
        if "r" not in skip:
            p(((u1, e, z0), (u1, d0, z0), (u1, d0, z1), (u1, e, z1)), mat, col)
        if "l" not in skip:
            p(((u0, d0, z0), (u0, e, z0), (u0, e, z1), (u0, d0, z1)), mat, col)
        if "t" not in skip:
            p(((u0, e, z1), (u1, e, z1), (u1, d0, z1), (u0, d0, z1)), mat, col)
        if "u" not in skip:
            p(((u0, d0, z0), (u1, d0, z0), (u1, e, z0), (u0, e, z0)), mat, col)
        if "b" not in skip:
            p(((u1, d0, z0), (u0, d0, z0), (u0, d0, z1), (u1, d0, z1)), mat, col)

    def rim(self, u0, u1, z0, z1, d, w, th, mat, col, ch=0.004):
        """Four strips round a panel: a moulding or a frame."""
        self.box(u0, u1, d, d + th, z0, z0 + w, mat, col, ch=ch)
        self.box(u0, u1, d, d + th, z1 - w, z1, mat, col, ch=ch)
        self.box(u0, u0 + w, d, d + th, z0 + w, z1 - w, mat, col, ch=ch, skip="btu")
        self.box(u1 - w, u1, d, d + th, z0 + w, z1 - w, mat, col, ch=ch, skip="btu")

    def prism(self, prof, u0, u1, mat, col, caps=True, smooth=False):
        """A profile of (d, z) points, going up the outside and back in over the top, run along u."""
        for i in range(len(prof) - 1):
            (da, za), (db, zb) = prof[i], prof[i + 1]
            self.poly(((u0, da, za), (u1, da, za), (u1, db, zb), (u0, db, zb)), mat, col, smooth=smooth)
        if caps:
            self.poly([(u0, d, z) for d, z in prof], mat, col)
            self.poly([(u1, d, z) for d, z in reversed(prof)], mat, col)

    def cyl(self, a, b, r, mat, col, n=10, caps=True, r2=None):
        tube(self.mb, [self.P(*a), self.P(*b)], r, mat, col, n, caps, r2)

    def tube(self, pts, r, mat, col, n=6, caps=False):
        tube(self.mb, [self.P(*p) for p in pts], r, mat, col, n, caps)

    def quad(self, u0, u1, z0, z1, d, mat, col=(1, 1, 1, 0.4), uv=None, lean=0.0):
        """A flat rectangle facing out. uv: (u0, v0, u1, v1) of a picture. lean: how far the top comes forward."""
        q = None if uv is None else ((uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3]))
        self.poly(((u0, d, z0), (u1, d, z0), (u1, d + lean, z1), (u0, d + lean, z1)), mat, col, q)

    def print(self, name, u, z, w, h, d, turn=0.0, col=(1, 1, 1, 0.4)):
        """A print (a cell of the atlas) centred on (u, z), turned a few degrees."""
        a = tex.print_uv(name)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        pts = [(u + x * c - y * s, d, z + x * s + y * c) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        self.poly(pts, PRINTS, col, ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])))


def tube(mb, pts, r, mat, col, n=8, caps=True, r2=None):
    pts = [Vector(p) for p in pts]
    rings = []
    up = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if up is None or abs(up.dot(d)) > 0.95:
            up = Z if abs(d.z) < 0.9 else X
        a = d.cross(up).normalized()
        b = d.cross(a).normalized()
        rr = r if r2 is None else r + (r2 - r) * i / max(1, len(pts) - 1)
        rings.append([p + a * (rr * math.cos(2 * math.pi * k / n)) + b * (rr * math.sin(2 * math.pi * k / n)) for k in range(n)])
    for i in range(len(rings) - 1):
        for k in range(n):
            q = (k + 1) % n
            mb.poly((rings[i][k], rings[i][q], rings[i + 1][q], rings[i + 1][k]), mat, col, smooth=True)
    if caps:
        mb.poly(list(reversed(rings[0])), mat, col)
        mb.poly(rings[-1], mat, col)


# ------------------------------------------------------------------ shopfront parts
def console(fr, u0, u1, d, z0, z1, col):
    """The scrolled bracket on top of a shopfront's pilaster."""
    h = z1 - z0
    prof = [(0.0, z0), (d + 0.03, z0), (d + 0.05, z0 + h * 0.08), (d + 0.04, z0 + h * 0.2), (d + 0.055, z0 + h * 0.36), (d + 0.09, z0 + h * 0.52),
            (d + 0.14, z0 + h * 0.66), (d + 0.175, z0 + h * 0.80), (d + 0.17, z0 + h * 0.90), (d + 0.18, z0 + h * 0.92), (d + 0.18, z1), (0.0, z1)]
    fr.prism(prof, u0, u1, PAINT, col)
    w = (u1 - u0) / 5.0
    for i in (1, 3):                    # two raised ribs
        fr.prism([(a + 0.012, b) for a, b in prof[1:9]] + [(d, z1 - 0.05)], u0 + w * i, u0 + w * (i + 1), PAINT, col)


CORNICE = [(0.0, 0.0), (0.05, 0.0), (0.06, 0.03), (0.10, 0.045), (0.105, 0.075), (0.15, 0.10), (0.20, 0.115), (0.205, 0.165)]


def cornice(fr, u0, u1, d, z, mat, col, k=1.0):
    fr.prism([(d + a * k if i else 0.0, z + b * k) for i, (a, b) in enumerate(CORNICE)] + [(0.0, z + 0.235 * k)], u0, u1, mat, col)


def lead_top(fr, a, b, d, wear=0.75):
    """The lead sheet that sheds the rain off a shopfront's cornice, turned down over its lip and up against the wall."""
    fr.prism([(0.0, 4.02), (d + 0.24, 4.02), (d + 0.24, 4.062), (0.0, 4.145)], a - 0.02, b + 0.02, PAINT, enc(P["lead"], wear))
    u = a + 0.9
    while u < b - 0.4:                  # the rolls between the sheets
        fr.tube([(u, 0.0, 4.150), (u, d + 0.235, 4.068)], 0.014, PAINT, enc(P["lead"], wear), 6)
        u += 0.95


def sign_board(fr, u0, u1, z0, z1, d, idx, lean=0.05, lit=False, edge=None):
    """The fascia: the painted sign and its board. It is drawn 5.55 m wide; a narrower board cuts the ends off."""
    uv = tex.sign_uv(idx)
    w = u1 - u0
    if w < 5.0:
        m, half = (uv[0] + uv[2]) / 2, (uv[2] - uv[0]) / 2 * max(0.93, w / 5.3)
        uv = (m - half, uv[1], m + half, uv[3])
    col = edge or enc(P["charcoal"])
    fr.quad(u0, u1, z0, z1, d, SIGNS, (1.0 if lit else 0.0, 0, 0, 1), uv, lean)
    board_sides(fr, u0, u1, z0, z1, d, lean, col)


def board_sides(fr, u0, u1, z0, z1, d, lean, col):
    fr.poly(((u0, 0, z1), (u0, 0, z0), (u0, d, z0), (u0, d + lean, z1)), PAINT, col)
    fr.poly(((u1, 0, z0), (u1, 0, z1), (u1, d + lean, z1), (u1, d, z0)), PAINT, col)
    fr.poly(((u0, d + lean, z1), (u1, d + lean, z1), (u1, 0, z1), (u0, 0, z1)), PAINT, col)
    fr.poly(((u0, 0, z0), (u1, 0, z0), (u1, d, z0), (u0, d, z0)), PAINT, col)


def glass(fr, u0, u1, z0, z1, d, s, u_ref, z_ref, d1=None):
    """A pane. d1: depth at the right edge, for a pane set at an angle."""
    d1 = d if d1 is None else d1
    c = (s["disp"] / 32.0, 1.0 if s.get("lit") else 0.0, s.get("wash", 0.12), 1.0)
    k = math.hypot(u1 - u0, d1 - d) / max(1e-4, u1 - u0)
    uv = ((u0 - u_ref, z0 - z_ref), (u0 - u_ref + (u1 - u0) * k, z0 - z_ref), (u0 - u_ref + (u1 - u0) * k, z1 - z_ref), (u0 - u_ref, z1 - z_ref))
    fr.poly(((u0, d, z0), (u1, d1, z0), (u1, d1, z1), (u0, d, z1)), GLASS, c, uv)


def shop_door(fr, u0, u1, z0, z1, d, s, col, kind, R):
    """A door leaf, its face at depth d."""
    w = u1 - u0
    ref, zr = u0 - 1.6, 0.62
    if kind == "alu":
        fr.box(u0, u1, d - 0.05, d, z0, z1, PAINT, col, skip="b")
        glass(fr, u0 + 0.09, u1 - 0.09, z0 + 0.14, z1 - 0.10, d + 0.002, s, ref, zr)
        fr.box(u0 + 0.09, u1 - 0.09, d, d + 0.03, z0 + 1.0, z0 + 1.12, PAINT, col, ch=0.006)
        fr.cyl((u0 + 0.16, d + 0.055, z0 + 0.85), (u0 + 0.16, d + 0.055, z0 + 1.45), 0.014, PAINT, enc(P["steel"], 0.2), 8)
        for z in (0.88, 1.42):
            fr.cyl((u0 + 0.16, d, z0 + z), (u0 + 0.16, d + 0.055, z0 + z), 0.01, PAINT, enc(P["steel"], 0.2), 6)
    else:
        fr.box(u0, u1, d - 0.05, d, z0, z1, PAINT, col, skip="b")
        glass(fr, u0 + 0.13, u1 - 0.13, z0 + 0.86, z1 - 0.14, d + 0.002, s, ref, zr)
        fr.rim(u0 + 0.11, u1 - 0.11, z0 + 0.84, z1 - 0.12, d, 0.03, 0.018, PAINT, col)
        fr.rim(u0 + 0.13, u1 - 0.13, z0 + 0.24, z0 + 0.70, d, 0.03, 0.014, PAINT, col)
        fr.box(u0 + 0.04, u1 - 0.04, d, d + 0.006, z0 + 0.02, z0 + 0.18, PAINT, enc(P["brass"], 0.7))
        fr.cyl((u1 - 0.07, d + 0.05, z0 + 0.98), (u1 - 0.07, d + 0.05, z0 + 1.26), 0.013, PAINT, enc(P["brass"], 0.4), 8)
        fr.box(u0 + w / 2 - 0.13, u0 + w / 2 + 0.13, d, d + 0.008, z0 + 0.74, z0 + 0.81, PAINT, enc(P["brass"], 0.5), ch=0.003)
    fr.print("closed" if s.get("shut") or R.random() < 0.6 else "open", u0 + w / 2, z0 + 1.62, 0.21, 0.175, d + 0.006, R.uniform(-4, 4))
    fr.print("hours", u0 + w / 2 + R.uniform(-0.1, 0.1), z0 + 1.28, 0.16, 0.24, d + 0.005, R.uniform(-1, 1))


def shutter(fr, u0, u1, z0, z1, d, col, tag=None, R=None, wear=0.55):
    """A roller shutter's curtain: curved slats 77 mm tall in two guides, with the tag sprayed over their real shape."""
    c = (col[0], col[1], col[2], wear)
    fr.box(u0, u1, d - 0.02, d + 0.02, z0, z0 + 0.07, PAINT, c, ch=0.004)
    prof, z = [], z0 + 0.07
    while z < z1 - 0.01:
        prof += [(d, z), (d + 0.013, z + 0.020), (d + 0.016, z + 0.040), (d + 0.011, z + 0.060), (d - 0.002, z + 0.070)]
        z += 0.077
    prof.append((d, z1))
    for i in range(len(prof) - 1):
        (da, za), (db, zb) = prof[i], prof[i + 1]
        if zb > z1:
            break
        fr.poly(((u0, da, za), (u1, da, za), (u1, db, zb), (u0, db, zb)), PAINT, c)
    if tag:
        name, uc, zc, w = tag
        h = w * 0.5
        a = tex.print_uv(name)
        ua, ub = max(u0, uc - w / 2), min(u1, uc + w / 2)
        fu = lambda q: a[0] + (a[2] - a[0]) * (q - (uc - w / 2)) / w                    # noqa: E731
        fv = lambda q: a[1] + (a[3] - a[1]) * (q - (zc - h / 2)) / h                    # noqa: E731
        for i in range(len(prof) - 1):
            (da, za), (db, zb) = prof[i], prof[i + 1]
            if za < max(z0, zc - h / 2) or zb > min(z1, zc + h / 2):
                continue
            fr.poly(((ua, da + 0.0025, za), (ub, da + 0.0025, za), (ub, db + 0.0025, zb), (ua, db + 0.0025, zb)), PRINTS, (1, 1, 1, 1),
                    ((fu(ua), fv(za)), (fu(ub), fv(za)), (fu(ub), fv(zb)), (fu(ua), fv(zb))))
    g = enc(P["steel"], wear)
    fr.box(u0 - 0.07, u0 + 0.02, d - 0.05, d + 0.045, z0, z1, PAINT, g, ch=0.004)
    fr.box(u1 - 0.02, u1 + 0.07, d - 0.05, d + 0.045, z0, z1, PAINT, g, ch=0.004)
    for q in (0.25, 0.75):                                                              # hasps and padlocks at the foot
        uu = u0 + (u1 - u0) * q
        fr.box(uu - 0.05, uu + 0.05, d + 0.015, d + 0.03, z0 + 0.02, z0 + 0.12, PAINT, enc(P["steel"], 0.7), ch=0.004)
        fr.box(uu - 0.025, uu + 0.025, d + 0.03, d + 0.055, z0 + 0.005, z0 + 0.06, PAINT, enc(P["brass"], 0.5), ch=0.006)


def awning(fr, u0, u1, z, d0, out, drop, ca, cb, stripes, R, valance=0.22):
    """A folding-arm awning: striped canvas on a sagging frame, with a scalloped edge."""
    n = max(1, stripes)
    segs = 5
    prof = []
    for i in range(segs + 1):
        t = i / segs
        prof.append((d0 + out * t, z - drop * t - 0.05 * math.sin(t * math.pi)))
    for k in range(n):
        a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        c = ca if k % 2 == 0 else cb
        for i in range(segs):
            (da, za), (db, zb) = prof[i], prof[i + 1]
            fr.poly(((a, db, zb), (b, db, zb), (b, da, za), (a, da, za)), PAINT, c)
            fr.poly(((b, db, zb - 0.004), (a, db, zb - 0.004), (a, da, za - 0.004), (b, da, za - 0.004)), PAINT, c)
        d, zt = prof[-1]
        mid, low, sway = (a + b) / 2, zt - valance, R.uniform(-0.02, 0.02)
        for (p, q, zp, zq) in ((a, mid, low + 0.05, low), (mid, b, low, low + 0.05)):
            fr.poly(((p, d + sway, zp), (q, d + sway, zq), (q, d, zt), (p, d, zt)), PAINT, c)
            fr.poly(((q, d + sway - 0.004, zq), (p, d + sway - 0.004, zp), (p, d - 0.004, zt), (q, d - 0.004, zt)), PAINT, c)
    iron = enc(P["iron"], 0.5)
    d, zt = prof[-1]
    fr.cyl((u0, d, zt), (u1, d, zt), 0.022, PAINT, iron, 8)
    fr.cyl((u0, d0 + 0.02, z + 0.02), (u1, d0 + 0.02, z + 0.02), 0.045, PAINT, iron, 10)
    for q in (u0 + 0.06, u1 - 0.06):
        fr.cyl((q, d0, z - 0.62), (q, d, zt), 0.013, PAINT, iron, 6)
        fr.box(q - 0.03, q + 0.03, d0 - 0.05, d0 + 0.02, z - 0.72, z - 0.55, PAINT, iron)


def blade(fr, u, z, d0, pic, size=0.66, high=None):
    """A projecting sign on an iron bracket, its two faces along the street. pic: a cell of the prints; size wide, high tall."""
    high = high or size
    iron = enc(P["iron"], 0.5)
    fr.cyl((u, d0 - 0.05, z + high / 2 + 0.09), (u, d0 + size + 0.18, z + high / 2 + 0.09), 0.014, PAINT, iron, 6)
    fr.tube([(u, d0 - 0.02, z - 0.10), (u, d0 + 0.06, z + 0.2), (u, d0 + 0.10, z + high / 2 - 0.02), (u, d0 + 0.3, z + high / 2 + 0.085)], 0.009, PAINT, iron, 5)
    fr.box(u - 0.04, u + 0.04, 0.0, d0 - 0.02, z - 0.16, z + high / 2 + 0.16, PAINT, iron, ch=0.004)
    a = tex.print_uv(pic)
    d1, d2, zz, zt, w = d0 + 0.12, d0 + 0.12 + size, z - high / 2, z + high / 2, 0.022
    for dd in (d1 + 0.08, d2 - 0.08):
        fr.cyl((u, dd, zt), (u, dd, zt + 0.09), 0.006, PAINT, iron, 5)
    q = ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3]))
    fr.poly(((u + w, d2, zz), (u + w, d1, zz), (u + w, d1, zt), (u + w, d2, zt)), PRINTS, (1, 1, 1, 1), q)
    fr.poly(((u - w, d1, zz), (u - w, d2, zz), (u - w, d2, zt), (u - w, d1, zt)), PRINTS, (1, 1, 1, 1), q)
    e = enc(P["charcoal"], 0.5)
    fr.poly(((u - w, d2, zz), (u + w, d2, zz), (u + w, d2, zt), (u - w, d2, zt)), PAINT, e)
    fr.poly(((u + w, d1, zz), (u - w, d1, zz), (u - w, d1, zt), (u + w, d1, zt)), PAINT, e)
    fr.poly(((u - w, d2, zt), (u + w, d2, zt), (u + w, d1, zt), (u - w, d1, zt)), PAINT, e)
    fr.poly(((u - w, d1, zz), (u + w, d1, zz), (u + w, d2, zz), (u - w, d2, zz)), PAINT, e)


def stain(fr, kind, u, z, w, h, d=0.0):
    """A run of rust, lead or moss down the wall from (u, z)."""
    fr.print("run_" + kind, u, z - h / 2, w, h, d + 0.005)


def alarm_box(fr, u, z, d, R):
    col = enc(R.choice((P["plastic"], P["blue"], P["mustard"], P["white"])), 0.3)
    fr.box(u - 0.15, u + 0.15, d, d + 0.085, z - 0.13, z + 0.13, PAINT, col, ch=0.025)
    fr.print(R.choice(("alarm0", "alarm1")), u, z, 0.19, 0.15, d + 0.088)
    fr.tube([(u + 0.10, d + 0.03, z + 0.12), (u + 0.13, d + 0.012, z + 0.3), (u + 0.13, d + 0.012, z + 0.55)], 0.005, PAINT, enc(P["white"], 0.5), 4)


def camera(fr, u, z, d, side=1):
    w = enc(P["plastic"], 0.35)
    fr.box(u - 0.05, u + 0.05, d, d + 0.03, z - 0.07, z + 0.07, PAINT, w, ch=0.006)
    fr.cyl((u, d + 0.03, z), (u + 0.06 * side, d + 0.16, z - 0.02), 0.016, PAINT, w, 8)
    fr.cyl((u - 0.02 * side, d + 0.16, z + 0.01), (u + 0.20 * side, d + 0.27, z - 0.055), 0.042, PAINT, w, 10)
    fr.cyl((u + 0.20 * side, d + 0.27, z - 0.055), (u + 0.215 * side, d + 0.2775, z - 0.0595), 0.034, PAINT, enc(P["black"], 0.1), 10)


def aircon(fr, u, z, d, R):
    c = enc(R.choice((P["plastic"], P["putty"], P["grey"])), 0.6)
    fr.box(u - 0.42, u + 0.42, d + 0.10, d + 0.40, z, z + 0.56, PAINT, c, skip="", ch=0.015)
    ring = [(u - 0.10 + 0.21 * math.cos(2 * math.pi * k / 16), z + 0.28 + 0.21 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
    fr.poly([(a, d + 0.402, b) for a, b in ring], PAINT, enc(P["black"], 0.2))
    for r in (0.07, 0.12, 0.17, 0.215):
        for k in range(16):
            a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            fr.poly([(u - 0.10 + q * math.cos(a), d + 0.41, z + 0.28 + q * math.sin(a)) for q, a in ((r - 0.006, a0), (r + 0.006, a0), (r + 0.006, a1), (r - 0.006, a1))], PAINT, c)
    iron = enc(P["steel"], 0.8)
    for uu in (u - 0.34, u + 0.30):
        fr.box(uu, uu + 0.04, d, d + 0.42, z - 0.04, z, PAINT, iron)
        fr.poly(((uu, d, z - 0.30), (uu + 0.04, d, z - 0.30), (uu + 0.04, d + 0.38, z - 0.04), (uu, d + 0.38, z - 0.04)), PAINT, iron)
    k = enc(P["canvas"], 0.6)
    fr.tube([(u + 0.42, d + 0.2, z + 0.12), (u + 0.52, d + 0.14, z + 0.1), (u + 0.55, d + 0.04, z + 0.25), (u + 0.55, d + 0.03, z + 0.7)], 0.02, PAINT, k, 6)


def vent(fr, u, z, d, w=0.30, col=None):
    c = col or enc(P["steel"], 0.6)
    fr.box(u - w / 2, u + w / 2, d, d + 0.02, z - w / 2, z + w / 2, PAINT, c, ch=0.004)
    fr.quad(u - w / 2 + 0.025, u + w / 2 - 0.025, z - w / 2 + 0.02, z + w / 2 - 0.02, d + 0.021, PAINT, enc(P["black"], 0.2))
    for k in range(6):
        zz = z - w / 2 + 0.03 + k * (w - 0.05) / 6.0
        fr.poly(((u - w / 2 + 0.025, d + 0.045, zz), (u + w / 2 - 0.025, d + 0.045, zz), (u + w / 2 - 0.025, d + 0.022, zz + 0.026), (u - w / 2 + 0.025, d + 0.022, zz + 0.026)), PAINT, c)


def pipe(fr, u, z0, z1, d=0.085, r=0.05, col=None, hopper=True, shoe=True):
    """A cast-iron rainwater pipe with its collars, ears, hopper head and shoe."""
    c = col or enc(P["black"], 0.6)
    fr.cyl((u, d, z0 + (0.18 if shoe else 0.0)), (u, d, z1 - (0.30 if hopper else 0.0)), r, PAINT, c, 12, caps=False)
    z = z0 + 0.55
    while z < z1 - 0.5:
        fr.cyl((u, d, z), (u, d, z + 0.09), r + 0.012, PAINT, c, 12)
        fr.box(u - r - 0.055, u + r + 0.055, 0.0, 0.035, z + 0.02, z + 0.07, PAINT, c, ch=0.004)
        z += 1.83
    if hopper:
        prof = [(0.0, z1 - 0.34), (d + 0.02, z1 - 0.34), (d + 0.03, z1 - 0.27), (d + 0.09, z1 - 0.10), (d + 0.10, z1 - 0.09), (d + 0.10, z1), (0.0, z1)]
        fr.prism(prof, u - 0.13, u + 0.13, PAINT, c)
        fr.cyl((u, 0.0, z1 - 0.02), (u, d, z1 - 0.02), 0.045, PAINT, c, 10)
    if shoe:
        fr.tube([(u, d, z0 + 0.20), (u, d + 0.01, z0 + 0.12), (u, d + 0.07, z0 + 0.05), (u, d + 0.13, z0 + 0.03)], r, PAINT, c, 12, caps=True)


def cables(fr, u0, u1, z, d, R, n=3):
    """Old phone and power cables tacked along a wall, sagging between their clips, with a box and a loose end or two."""
    for i in range(n):
        zz = z + i * 0.028 + R.uniform(-0.01, 0.01)
        c = enc(R.choice((P["black"], P["black"], P["grey"], P["white"])), 0.5)
        pts, q = [], u0
        while q < u1:
            step = R.uniform(0.45, 0.9)
            pts.append((q, d + 0.012, zz))
            pts.append((q + step * 0.5, d + 0.016, zz - R.uniform(0.004, 0.035)))
            q += step
        pts.append((u1, d + 0.012, zz))
        fr.tube(pts, 0.006 + 0.002 * (i % 2), PAINT, c, 4)
    q = R.uniform(u0 + 0.5, u1 - 0.5)
    fr.box(q - 0.07, q + 0.07, d, d + 0.05, z - 0.16, z - 0.03, PAINT, enc(P["grey"], 0.6), ch=0.006)
    if R.random() < 0.7:
        fr.tube([(q, d + 0.02, z - 0.14), (q + 0.02, d + 0.03, z - 0.3), (q + 0.09, d + 0.05, z - 0.44), (q + 0.05, d + 0.04, z - 0.52)], 0.006, PAINT, enc(P["black"], 0.5), 4)


def text_mesh(fr, text, font, h, uc, z, d, depth, col, wmax=5.0):
    """Raised letters: the font's outlines, extruded, their backs on the board at d. Capitals h tall, centred on uc."""
    path = next((p for p in (os.path.join(BASE, "tools", "fonts", font), os.path.join("/mnt/user-data/uploads/THE_DROP/tools/fonts", font)) if os.path.exists(p)), None)
    if path is None:
        print("[fronts] no font", font)
        return
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body, cu.font = text, bpy.data.fonts.load(path)
    cu.size, cu.extrude, cu.resolution_u, cu.align_x = 1.0, 0.5, 2, 'CENTER'
    cu.space_character = 1.12
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    zs, xs = [v.co.y for v in me.vertices], [v.co.x for v in me.vertices]
    k = h / max(1e-3, max(zs) - min(zs))
    kx = min(k, wmax / max(1e-3, max(xs) - min(xs)))
    for p in me.polygons:
        if p.normal.z < -0.9:
            continue                                                 # the backs are against the board
        fr.poly([(uc + me.vertices[i].co.x * kx, d + (me.vertices[i].co.z + 0.5) * depth, z + (me.vertices[i].co.y - min(zs)) * k) for i in p.vertices], PAINT, col)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)


def fascia(fr, a, b, z0, z1, d, s, col, lean):
    """The board over the shop: a painted sign from the atlas, or raised letters on a plain board."""
    if s.get("text3d"):
        t, f, h, cname = s["text3d"]
        fr.quad(a, b, z0, z1, d, PAINT, col, None, lean)
        board_sides(fr, a, b, z0, z1, d, lean, col)
        fr.rim(a + 0.05, b - 0.05, z0 + 0.04, z1 - 0.04, d + lean * 0.5, 0.025, 0.02, PAINT, col)
        text_mesh(fr, t, f, h, (a + b) / 2, (z0 + z1) / 2 - h / 2, d + lean * 0.3, 0.05 + lean * 0.4, enc(P[cname], 0.35), (b - a) * 0.86)
    else:
        sign_board(fr, a, b, z0, z1, d, s["sign"], lean, edge=col)


# ------------------------------------------------------------------ whole shopfronts (u0 = the unit's left party wall, 6 m)
def recess_plan(a, b, where, w=0.96, splay=0.26):
    """Where the door's recess is: (outer left, inner left, inner right, outer right)."""
    if where == "L":
        return a, a, a + w, a + w + splay
    if where == "R":
        return b - w - splay, b - w, b, b
    c = (a + b) / 2
    return c - w / 2 - splay, c - w / 2, c + w / 2, c + w / 2 + splay


def front_trad(fr, u0, s, R):
    """A timber shopfront: pilasters and consoles, a panelled stallriser, slim mullions, transom lights, the door set back."""
    a, b, d = u0 + 0.08, u0 + 5.92, s.get("proj", 0.42)
    c, c2 = enc(P[s["paint"]], s.get("wear", 0.45)), enc(P[s.get("trim", s["paint"])], s.get("wear", 0.45))
    pw = 0.32
    top = 3.10
    for x in (a, b - pw):
        fr.box(x, x + pw, 0, d + 0.04, 0.0, top, PAINT, c, ch=0.012, skip="bu")
        fr.box(x - 0.015, x + pw + 0.015, 0, d + 0.07, 0.0, PAVE + 0.34, PAINT, c, ch=0.015, skip="bu")
        fr.rim(x + 0.06, x + pw - 0.06, PAVE + 0.46, top - 0.12, d + 0.04, 0.028, 0.014, PAINT, c2)
        fr.box(x - 0.012, x + pw + 0.012, 0, d + 0.07, top - 0.06, top, PAINT, c2, ch=0.01)
        console(fr, x + 0.02, x + pw - 0.02, d + 0.02, top, 3.93, c2)
    ia, ib = a + pw, b - pw
    o0, i0, i1, o1 = recess_plan(ia, ib, s.get("door", "C"))
    sill = PAVE + s.get("stall", 0.52)
    dw = 0.045                                                       # the door's face, just clear of the old wall
    for (x0, x1) in ((ia, o0), (o1, ib)):                            # the stallrisers and windows either side of the recess
        if x1 - x0 < 0.05:
            continue
        kind = s.get("riser", "panel")
        rc = c if kind == "panel" else enc(P[kind], 0.25)
        fr.box(x0, x1, 0, d - 0.03, 0.0, sill - 0.05, PAINT, rc, skip="bu")
        fr.box(x0, x1, 0, d, 0.0, PAVE + 0.10, PAINT, c if kind == "panel" else enc(P["black"], 0.5), ch=0.01, skip="bu")
        if kind == "panel":
            n = max(1, int(round((x1 - x0) / 0.8)))
            for k in range(n):
                p0, p1 = x0 + (x1 - x0) * k / n + 0.05, x0 + (x1 - x0) * (k + 1) / n - 0.05
                fr.rim(p0, p1, PAVE + 0.15, sill - 0.09, d - 0.03, 0.03, 0.016, PAINT, c2)
        else:                                                        # glazed tiles: real joints, 15 cm squares
            joint = enc(P["charcoal"], 0.9)
            z = PAVE + 0.10
            while z < sill - 0.08:
                fr.quad(x0, x1, z, z + 0.004, d - 0.0285, PAINT, joint)
                z += 0.15
            q = x0 + 0.15
            while q < x1 - 0.02:
                fr.quad(q, q + 0.004, PAVE + 0.1, sill - 0.05, d - 0.0285, PAINT, joint)
                q += 0.15
        fr.prism([(0.0, sill - 0.05), (d + 0.045, sill - 0.05), (d + 0.05, sill - 0.02), (d - 0.02, sill + 0.012), (0.0, sill + 0.012)], x0, x1, PAINT, c2)
        gd = d - 0.045
        n = max(1, int(round((x1 - x0) / s.get("pane", 0.95))))
        glass(fr, x0, x1, sill, top, gd, s, ia, sill)
        fr.box(x0, x1, gd, d, sill, sill + 0.05, PAINT, c2, ch=0.006)
        fr.box(x0, x1, gd, d, top - 0.07, top, PAINT, c2, ch=0.006)
        fr.box(x0, x1, gd, d - 0.005, 2.47, 2.525, PAINT, c2, ch=0.006)
        for k in range(n + 1):
            q = x0 + (x1 - x0) * k / n
            w = 0.022 if 0 < k < n else 0.035
            fr.box(max(x0, q - w), min(x1, q + w), gd, d, sill, top, PAINT, c2, ch=0.008, skip="btu")
        nt = n * 3                                                   # the small top lights
        for k in range(1, nt):
            if k % 3:
                q = x0 + (x1 - x0) * k / nt
                fr.box(q - 0.011, q + 0.011, gd, d - 0.015, 2.525, top - 0.07, PAINT, c2)
    # the recess: splayed glass, a worn step, a boarded ceiling, the door with a fanlight
    zc = top - 0.05
    for (x0, da, x1, db) in ((o0, d - 0.02, i0, dw), (i1, dw, o1, d - 0.02)):
        if x1 - x0 < 0.02:                                           # here the pilaster itself is the recess's side
            continue
        L = math.hypot(x1 - x0, db - da)
        glass(fr, x0, x1, sill, zc, da, s, ia, sill, db)
        fr.poly(((x0, da, 0.0), (x1, db, 0.0), (x1, db, sill), (x0, da, sill)), PAINT, c)
        e = 0.036 / L
        for q in (e, 1.0 - e):
            m0, m1 = x0 + (x1 - x0) * (q - e), x0 + (x1 - x0) * (q + e)
            e0, e1 = da + (db - da) * (q - e), da + (db - da) * (q + e)
            fr.poly(((m0, e0 + 0.012, 0.0), (m1, e1 + 0.012, 0.0), (m1, e1 + 0.012, zc), (m0, e0 + 0.012, zc)), PAINT, c2)
        fr.poly(((x0, da + 0.02, sill - 0.04), (x1, db + 0.02, sill - 0.04), (x1, db + 0.02, sill + 0.03), (x0, da + 0.02, sill + 0.03)), PAINT, c2)
    fr.poly(((o0, d + 0.05, PAVE + 0.035), (o1, d + 0.05, PAVE + 0.035), (i1, dw, PAVE + 0.06), (i0, dw, PAVE + 0.06)), STONE, (0.5, 0.5, 0.5, 0.8))
    fr.box(o0, o1, d - 0.2, d + 0.05, 0.0, PAVE + 0.035, STONE, (0.5, 0.5, 0.5, 0.8), skip="btu")
    fr.poly(((i0, dw, zc), (i1, dw, zc), (o1, d, zc), (o0, d, zc)), PAINT, c2)
    fr.box(o0, o1, d - 0.06, d, zc, top, PAINT, c2, skip="bt")
    shop_door(fr, i0 + 0.05, i1 - 0.05, PAVE + 0.06, 2.34, dw, s, c, "wood", R)
    fr.box(i0, i0 + 0.05, 0.0, dw + 0.02, PAVE, zc, PAINT, c2, ch=0.005)
    fr.box(i1 - 0.05, i1, 0.0, dw + 0.02, PAVE, zc, PAINT, c2, ch=0.005)
    fr.box(i0 + 0.05, i1 - 0.05, 0.0, dw + 0.02, 2.34, 2.42, PAINT, c2, ch=0.005)
    glass(fr, i0 + 0.05, i1 - 0.05, 2.42, zc, dw - 0.01, s, ia, sill)
    # the fascia between the consoles, its cornice, and the lead on top
    fr.box(ia - 0.02, ib + 0.02, 0, d + 0.02, top, top + 0.06, PAINT, c2, ch=0.006, skip="b")
    fascia(fr, ia, ib, top + 0.07, 3.90, d + 0.01, s, c, 0.07)
    cornice(fr, a - 0.03, b + 0.03, d + 0.05, 3.915, PAINT, c2, 0.85)
    lead_top(fr, a, b, d)
    fr.solid(a, o0, 0.0, d, 0.0, 3.9)
    fr.solid(o1, b, 0.0, d, 0.0, 3.9)
    fr.solid(o0, o1, 0.0, dw + 0.03, 0.0, 3.05)
    fr.solid(a, b, 0.0, d + 0.1, 3.05, 4.1)
    return d, (ia, ib, sill, top, (o0, o1))


def front_alu(fr, u0, s, R):
    """A shopfront of the 1970s to 90s: aluminium sections, big panes, a tiled or panelled foot, a plastic box sign."""
    a, b, d = u0 + 0.08, u0 + 5.92, s.get("proj", 0.2)
    c = enc(P[s.get("metal", "alu")], s.get("wear", 0.35))
    pier = enc(P[s["paint"]], 0.5)
    for x in (a, b - 0.24):                                          # rendered or tiled piers
        fr.box(x, x + 0.24, 0, d + 0.03, 0.0, 3.05, PAINT, pier, ch=0.006, skip="bu")
    ia, ib = a + 0.24, b - 0.24
    sill = PAVE + s.get("stall", 0.36)
    top = 3.02
    dw = 1.0
    left = s.get("door", "R") == "L"
    x0, x1 = (ia, ia + dw) if left else (ib - dw, ib)
    w0, w1 = (x1, ib) if left else (ia, x0)
    fr.box(w0, w1, 0, d, 0.0, sill, PAINT, enc(P[s.get("riser", "charcoal")], 0.5), skip="bu", ch=0.004)
    gd = d - 0.05
    glass(fr, w0, w1, sill, top, gd, s, w0, sill)
    k = 0.05
    for z in (sill, 2.32, top - k):
        fr.box(w0, w1, gd, d + 0.005, z, z + k, PAINT, c, ch=0.004)
    n = max(2, int(round((w1 - w0) / s.get("pane", 1.55))))
    for i in range(n + 1):
        q = w0 + (w1 - w0 - k) * i / n
        fr.box(q, q + k, gd, d + 0.005, sill, top, PAINT, c, ch=0.004, skip="btu")
    fr.box(x0, x1, 0.0, 0.03, 0.0, top, PAINT, c, skip="bu")          # the door stands a little back
    shop_door(fr, x0 + 0.05, x1 - 0.05, PAVE + 0.03, 2.30, d - 0.07, s, c, "alu", R)
    glass(fr, x0 + 0.05, x1 - 0.05, 2.36, top - k, d - 0.09, s, w0, sill)
    fr.box(x0, x1, 0.0, d - 0.03, 2.30, 2.36, PAINT, c, ch=0.004)
    fr.box(x0, x1, 0.0, d - 0.03, top - k, top, PAINT, c, ch=0.004)
    fr.box(x0, x0 + 0.05, 0.0, d, 0.0, top, PAINT, c, ch=0.004, skip="btu")
    fr.box(x1 - 0.05, x1, 0.0, d, 0.0, top, PAINT, c, ch=0.004, skip="btu")
    fr.box(x0, x1, 0.0, d + 0.03, 0.0, PAVE + 0.02, STONE, (0.4, 0.4, 0.4, 0.8), skip="b")
    if s.get("boxsign", True):                                       # the box, 20 cm deep, a plastic front in a metal rim
        fr.box(a, b, 0.0, d + 0.20, 3.05, 3.88, PAINT, c, ch=0.02, skip="b")
        fr.quad(a + 0.05, b - 0.05, 3.11, 3.82, d + 0.203, SIGNS, (1.0 if s.get("litsign") else 0.0, 0, 0, 1), tex.sign_uv(s["sign"]))
        fr.prism([(0.0, 3.87), (d + 0.205, 3.87), (d + 0.205, 3.89), (0.0, 3.97)], a, b, PAINT, enc(P["lead"], 0.8))
    else:
        fascia(fr, a, b, 3.05, 3.90, d + 0.06, s, pier, 0.0)
        fr.box(a - 0.01, b + 0.01, 0.0, d + 0.12, 3.90, 3.94, PAINT, enc(P["lead"], 0.7), ch=0.006)
    fr.solid(a, b, 0.0, d, 0.0, 3.05)
    fr.solid(a, b, 0.0, d + 0.18, 3.05, 3.9)
    return d, (w0, w1, sill, top, (x0, x1))


def front_shut(fr, u0, s, R):
    """Closed: roller shutters down over everything, the box above them, the old sign over that."""
    a, b, d = u0 + 0.08, u0 + 5.92, s.get("proj", 0.24)
    c = enc(P[s["paint"]], s.get("wear", 0.6))
    for x in (a, b - 0.26):
        fr.box(x, x + 0.26, 0, d + 0.05, 0.0, 3.14, PAINT, c, ch=0.01, skip="bu")
        fr.box(x - 0.012, x + 0.272, 0, d + 0.075, 0.0, PAVE + 0.24, PAINT, c, ch=0.012, skip="bu")
    ia, ib = a + 0.26, b - 0.26
    split = s.get("split")                                           # two curtains with a post between, or one
    parts = [(ia + 0.08, ib - 0.08)] if not split else [(ia + 0.08, ia + split - 0.07), (ia + split + 0.07, ib - 0.08)]
    sc = enc(P[s.get("curtain", "steel")], 0.6)
    fr.box(ia, ib, 0.0, 0.02, 0.0, 3.14, PAINT, enc(P["black"], 0.3), skip="b")
    for i, (x0, x1) in enumerate(parts):
        up = s.get("open", 0.0) if i == 0 else 0.0                    # how far this one is up
        z0 = PAVE + 0.005 + up
        tag = None
        if s.get("tags") and i < len(s["tags"]) and s["tags"][i] is not None:
            tag = ("tag%d" % s["tags"][i], (x0 + x1) / 2 + R.uniform(-0.2, 0.2), PAVE + 1.35 + R.uniform(-0.15, 0.2), min(3.3, (x1 - x0) * 0.95))
        shutter(fr, x0, x1, z0, 2.82, d - 0.05, sc, tag, R, s.get("wear", 0.6))
        if up > 0:                                                    # what stands behind it
            glass(fr, x0, x1, PAVE + 0.40, z0 + 0.05, d - 0.14, s, x0, PAVE + 0.40)
            fr.box(x0, x1, 0.0, d - 0.12, 0.0, PAVE + 0.40, PAINT, c, skip="b", ch=0.006)
        fr.box(x0 - 0.08, x1 + 0.08, 0.0, d + 0.10, 2.80, 3.12, PAINT, enc(P[s.get("curtain", "steel")], 0.5), ch=0.02)
    if split:
        fr.box(ia + split - 0.07, ia + split + 0.07, 0, d + 0.02, 0.0, 2.82, PAINT, c, ch=0.006, skip="b")
    fascia(fr, a, b, 3.15, 3.88, d + 0.04, s, c, s.get("lean", 0.05))
    cornice(fr, a - 0.02, b + 0.02, d + 0.04, 3.885, PAINT, c, 0.7)
    fr.prism([(0.0, 3.99), (d + 0.19, 3.99), (d + 0.19, 4.02), (0.0, 4.11)], a - 0.01, b + 0.01, PAINT, enc(P["lead"], 0.8))
    fr.solid(a, b, 0.0, d, 0.0, 3.9)
    return d, (ia, ib, PAVE, 2.8, (ia, ia))


def front_board(fr, u0, s, R):
    """Given up: sheets of ply over the shopfront, bills posted on them, an agent's board, the sign's scar above."""
    a, b, d = u0 + 0.08, u0 + 5.92, s.get("proj", 0.3)
    c = enc(P[s["paint"]], 0.9)
    for x in (a, b - 0.32):
        fr.box(x, x + 0.32, 0, d + 0.04, 0.0, 3.12, PAINT, c, ch=0.012, skip="bu")
        fr.box(x - 0.012, x + 0.332, 0, d + 0.07, 0.0, PAVE + 0.32, PAINT, c, ch=0.012, skip="bu")
        console(fr, x + 0.02, x + 0.30, d + 0.02, 3.10, 3.90, c)
    ia, ib = a + 0.32, b - 0.32
    fr.box(ia, ib, 0.0, d - 0.04, 0.0, 3.16, PAINT, c, skip="b")
    q = ia
    while q < ib - 0.05:
        w = min(1.22, ib - q)
        dz = R.uniform(-0.02, 0.02)
        pc = enc(P[R.choice(("ply", "ply", "oldply", "osb"))], R.uniform(0.5, 0.95))
        dd = d + R.uniform(-0.01, 0.012)
        fr.box(q + 0.004, q + w - 0.004, d - 0.04, dd, PAVE + 0.06 + dz, 2.62 + dz, PAINT, pc, ch=0.002, skip="b")
        fr.box(q + 0.004, q + w - 0.004, d - 0.04, dd - 0.006, 2.63 + dz, 3.12, PAINT, enc(P["oldply"], 0.8), ch=0.002, skip="b")
        for zz in (0.35, 1.0, 1.7, 2.35):                            # screws and washers
            for uu in (q + 0.06, q + w - 0.06):
                fr.box(uu - 0.012, uu + 0.012, dd, dd + 0.003, PAVE + zz, PAVE + zz + 0.024, PAINT, enc(P["rust"], 0.9))
        q += w
    fr.box(ia, ib, d, d + 0.028, 1.98, 2.07, PAINT, enc(P["oldply"], 0.9), ch=0.003)                # a batten across
    x = ia + R.uniform(0.25, 0.5)
    for i, n in enumerate(s.get("bills", (3, 4, 9, 10, 13, 18))):
        fr.print("poster%d" % n, x, PAVE + 1.32 + R.uniform(-0.16, 0.16), 0.50, 0.75, d + 0.0165 + 0.0012 * i, R.uniform(-4, 4))
        x += R.uniform(0.38, 0.62)
        if x > ib - 0.3:
            break
    if s.get("notice") is not None:
        x = ib - 1.0 if not s.get("nleft") else ia + 0.9
        fr.box(x - 0.62, x + 0.62, d + 0.03, d + 0.045, 2.12, 2.98, PAINT, enc(P["white"], 0.5), skip="")
        fr.print("notice%d" % s["notice"], x, 2.55, 1.2, 0.82, d + 0.048)
    if s.get("tags"):
        fr.print("tag%d" % s["tags"][0], ia + 1.9, PAVE + 0.75, 2.6, 1.3, d + 0.030, 1.0)
    sign_board(fr, ia, ib, 3.16, 3.90, d + 0.01, s["sign"], 0.05, edge=c)
    cornice(fr, a - 0.03, b + 0.03, d + 0.05, 3.915, PAINT, c, 0.85)
    lead_top(fr, a, b, d, 0.95)
    fr.solid(a, b, 0.0, d, 0.0, 3.9)
    return d, (ia, ib, PAVE, 3.1, (ia, ia))


FRONTS = {"trad": front_trad, "alu": front_alu, "shut": front_shut, "board": front_board}


# ------------------------------------------------------------------ above the shop
def windows_of(gh, sh, st):
    """(u0, u1, z0, z1, storey) of a unit's upstairs windows, as td_city_lowbank.shops() cuts them."""
    return [(a, b, gh + (s - 1) * sh + 0.85, gh + (s - 1) * sh + 2.45, s) for s in range(1, st) for a, b in ((0.9, 2.2), (3.8, 5.1))]


def surround(fr, a, b, z0, z1, style, col, mat=PAINT):
    if style == "hood":                                              # architrave, frieze and a small cornice on brackets
        for x in (a - 0.15, b + 0.01):
            fr.box(x, x + 0.14, 0, 0.055, z0 - 0.02, z1 + 0.02, mat, col, ch=0.012)
        fr.box(a - 0.17, b + 0.17, 0, 0.06, z1 + 0.02, z1 + 0.22, mat, col, ch=0.01)
        cornice(fr, a - 0.24, b + 0.24, 0.03, z1 + 0.20, mat, col, 0.62)
        for x in (a - 0.13, b + 0.02):
            fr.box(x, x + 0.11, 0, 0.12, z1 + 0.05, z1 + 0.21, mat, col, ch=0.015)
        fr.prism([(0.0, z0 - 0.12), (0.10, z0 - 0.12), (0.13, z0 - 0.03), (0.05, z0 + 0.005), (0.0, z0 + 0.005)], a - 0.2, b + 0.2, mat, col)
        for x in (a - 0.10, b - 0.02):
            fr.prism([(0.0, z0 - 0.30), (0.03, z0 - 0.30), (0.09, z0 - 0.12), (0.0, z0 - 0.12)], x, x + 0.12, mat, col)
    elif style == "gable":                                           # a little pediment
        for x in (a - 0.13, b + 0.01):
            fr.box(x, x + 0.12, 0, 0.05, z0, z1 + 0.02, mat, col, ch=0.01)
        fr.box(a - 0.18, b + 0.18, 0, 0.09, z1 + 0.02, z1 + 0.12, mat, col, ch=0.01)
        m = (a + b) / 2
        fr.poly(((a - 0.18, 0.05, z1 + 0.12), (b + 0.18, 0.05, z1 + 0.12), (m, 0.05, z1 + 0.46)), mat, col)
        for (p, q, za, zb) in ((a - 0.2, m, z1 + 0.12, z1 + 0.46), (m, b + 0.2, z1 + 0.46, z1 + 0.12)):
            fr.poly(((p, 0.11, za), (q, 0.11, zb), (q, 0.11, zb + 0.07), (p, 0.11, za + 0.07)), mat, col)
            fr.poly(((p, 0.11, za + 0.07), (q, 0.11, zb + 0.07), (q, 0.0, zb + 0.07), (p, 0.0, za + 0.07)), mat, col)
            fr.poly(((p, 0.0, za), (q, 0.0, zb), (q, 0.11, zb), (p, 0.11, za)), mat, col)
        fr.box(a - 0.16, b + 0.16, 0, 0.11, z0 - 0.10, z0, mat, col, ch=0.012)
    elif style == "arch":                                            # a segmental head of rubbed bricks
        m, half = (a + b) / 2, (b - a) / 2 + 0.10
        rise, n = 0.17, 13
        rad = (half * half + rise * rise) / (2 * rise)
        cz = z1 + rise - rad
        th = math.asin(half / rad)
        for k in range(n):
            t0, t1 = -th + 2 * th * k / n + 0.004, -th + 2 * th * (k + 1) / n - 0.004
            tone = 0.85 + 0.3 * ((k * 37) % 10) / 10.0
            cc = (col[0] * tone, col[1] * tone, col[2] * tone, col[3])
            q = [(m + r * math.sin(t), cz + r * math.cos(t)) for r, t in ((rad, t0), (rad, t1), (rad + 0.225, t1), (rad + 0.225, t0))]
            fr.poly([(x, 0.022, z) for x, z in q], mat, cc)
            for (p, r_) in ((0, 1), (1, 2), (2, 3), (3, 0)):
                fr.poly(((q[r_][0], 0.022, q[r_][1]), (q[p][0], 0.022, q[p][1]), (q[p][0], 0.0, q[p][1]), (q[r_][0], 0.0, q[r_][1])), mat, cc)
        fr.poly([(m + rad * math.sin(-th + 2 * th * k / 12), 0.020, cz + rad * math.cos(-th + 2 * th * k / 12)) for k in range(12, -1, -1)] +
                [(a - 0.1, 0.020, z1 - 0.001), (b + 0.1, 0.020, z1 - 0.001)], STONE, STONE_COL)
        fr.box(m - 0.09, m + 0.09, 0, 0.06, z1 + rise - 0.04, z1 + rise + 0.26, STONE, STONE_COL, ch=0.012)
    elif style == "band":                                            # a flat painted band all round
        fr.rim(a - 0.13, b + 0.13, z0 - 0.13, z1 + 0.13, 0.0, 0.13, 0.03, mat, col, ch=0.006)


def new_window(fr, a, b, z0, z1, kind, R, col=None):
    """A window put in later, in the old hole. It sits in front of the old sash, whose bars come to 9 cm from the wall's face."""
    c = col or enc(P["plastic"], 0.25)
    d = -0.045
    w, h = b - a, z1 - z0
    if kind == "boarded":
        fr.box(a + 0.01, b - 0.01, -0.16, -0.05, z0 + 0.005, z1 - 0.01, PAINT, enc(P[R.choice(("ply", "oldply", "osb"))], 0.8), ch=0.003)
        for q in (0.25, 0.72):
            fr.box(a + 0.02, b - 0.02, -0.05, -0.025, z0 + h * q, z0 + h * q + 0.09, PAINT, enc(P["oldply"], 0.9), ch=0.003)
        return
    if kind == "bricked":
        fr.quad(a, b, z0, z1, -0.05, WALL)
        return
    r = R.random()
    fr.quad(a + 0.02, b - 0.02, z0 + 0.02, z1 - 0.02, d - 0.03, WINDOW, (r, r, r, 1.0))
    fr.rim(a, b, z0, z1, d - 0.04, 0.065, 0.04, PAINT, c, ch=0.008)
    if kind == "toplight":
        zt = z0 + h * 0.70
        fr.box(a + 0.06, b - 0.06, d - 0.04, d, zt, zt + 0.07, PAINT, c, ch=0.008)
        fr.rim(a + 0.065, b - 0.065, zt + 0.07, z1 - 0.065, d - 0.03, 0.045, 0.045, PAINT, c, ch=0.008)
        if w > 1.2:
            m = a + w * 0.5
            fr.box(m - 0.035, m + 0.035, d - 0.04, d, z0 + 0.06, zt, PAINT, c, ch=0.008)
    elif kind == "casement2":
        m = a + w * 0.5
        fr.box(m - 0.035, m + 0.035, d - 0.04, d + 0.004, z0 + 0.06, z1 - 0.06, PAINT, c, ch=0.008)
        fr.rim(a + 0.065, m - 0.035, z0 + 0.065, z1 - 0.065, d - 0.03, 0.045, 0.045, PAINT, c, ch=0.008)
    elif kind == "tilt":
        fr.rim(a + 0.065, b - 0.065, z0 + 0.065, z1 - 0.065, d - 0.03, 0.05, 0.045, PAINT, c, ch=0.008)
    if R.random() < 0.5:                                             # a slimmer plastic sill over the stone one
        fr.box(a - 0.02, b + 0.02, -0.12, 0.085, z0 - 0.002, z0 + 0.022, PAINT, c, ch=0.005)


def leaf(fr, u, d, z, w, h, lean, c):
    a = ((u - w, d, z), (u + w, d, z), (u + w * 0.6 + lean, d + 0.02, z + h), (u - w * 0.6 + lean, d + 0.02, z + h))
    fr.poly(a, PAINT, c)
    fr.poly(tuple(reversed([(q[0], q[1] - 0.002, q[2]) for q in a])), PAINT, c)


def sill_things(fr, a, b, z, R, kind):
    if kind == "box":                                                # a window box, half of it dead
        fr.box(a + 0.1, b - 0.1, -0.08, 0.09, z, z + 0.17, PAINT, enc(P[R.choice(("terracotta", "green", "white", "charcoal"))], 0.6), ch=0.008, skip="")
        fr.box(a + 0.12, b - 0.12, -0.06, 0.07, z + 0.165, z + 0.172, PAINT, enc(P["soil"], 0.9), skip="b")
        for k in range(26):
            q, h, lean = R.uniform(a + 0.15, b - 0.15), R.uniform(0.08, 0.30), R.uniform(-0.10, 0.10)
            leaf(fr, q, R.uniform(-0.05, 0.05), z + 0.16, R.uniform(0.012, 0.03), h, lean, enc(P[R.choice(("leaf", "leaf2", "leaf", "soil"))], 0.5))
            if R.random() < 0.25:
                fr.box(q + lean - 0.02, q + lean + 0.02, 0.01, 0.04, z + 0.13 + h, z + 0.17 + h, PAINT, enc(P[R.choice(("red", "pink", "white"))], 0.2), skip="")
    else:                                                            # pots
        for k in range(R.randint(1, 3)):
            q = R.uniform(a + 0.15, b - 0.15)
            fr.cyl((q, -0.02, z), (q, -0.02, z + 0.13), 0.052, PAINT, enc(P["terracotta"], 0.6), 10, r2=0.07)
            for _ in range(9):
                leaf(fr, q, -0.02 + R.uniform(-0.03, 0.03), z + 0.12, 0.014, R.uniform(0.10, 0.24), R.uniform(-0.12, 0.12), enc(P[R.choice(("leaf", "leaf2"))], 0.4))


def dentils(fr, u0, u1, d, z, col, step=0.30, mat=PAINT, w=0.11, h=0.13, deep=0.14):
    q = u0 + step / 2
    while q < u1 - w:
        fr.box(q, q + w, 0, d + deep, z, z + h, mat, col, ch=0.008)
        q += step


def skin(f, wins, z0, z1, col, d=0.008):
    """A coat of paint or render over one unit's wall, cut round its windows."""
    xs, zs = {0.012, 5.988}, {z0, z1}
    for (a, b, w0, w1, q) in wins:
        xs.update((a, b))
        zs.update((w0, w1))
    xs, zs = sorted(xs), sorted(zs)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not any(a < cx < b and w0 < cz < w1 for (a, b, w0, w1, q) in wins):
                f.quad(xs[i], xs[i + 1], zs[j], zs[j + 1], d, WALL, col)


def gable(f, pts, th, col=STONE_COL, wall=OWN):
    """A wall standing on the parapet: its outline from left to right, in the building's own brick, coped in stone."""
    f.poly([(q, 0.012, z) for q, z in reversed(pts)], WALL, wall)
    f.poly([(q, -th, z) for q, z in pts], WALL, wall)
    for i in range(len(pts) - 1):
        (ua, za), (ub, zb) = pts[i], pts[i + 1]
        if abs(ua - ub) < 1e-3:                                      # an upright step: it faces left going up, right going down
            q = ((ua, -th, min(za, zb)), (ua, 0.012, min(za, zb)), (ua, 0.012, max(za, zb)), (ua, -th, max(za, zb)))
            f.poly(q if zb > za else tuple(reversed(q)), WALL, wall)
            continue
        n = Vector((-(zb - za), ub - ua)).normalized()
        a0, b0 = (ua - 0.05, za), (ub + 0.05, zb)
        a1, b1 = (a0[0] + n[0] * 0.09, a0[1] + n[1] * 0.09), (b0[0] + n[0] * 0.09, b0[1] + n[1] * 0.09)
        e0, e1 = 0.06, -th - 0.05
        f.poly(((a0[0], e0, a0[1]), (b0[0], e0, b0[1]), (b1[0], e0, b1[1]), (a1[0], e0, a1[1])), STONE, col)
        f.poly(((a1[0], e0, a1[1]), (b1[0], e0, b1[1]), (b1[0], e1, b1[1]), (a1[0], e1, a1[1])), STONE, col)
        f.poly(((b0[0], e1, b0[1]), (a0[0], e1, a0[1]), (a1[0], e1, a1[1]), (b1[0], e1, b1[1])), STONE, col)
        f.poly(((a0[0], e1, a0[1]), (b0[0], e1, b0[1]), (b0[0], e0, b0[1]), (a0[0], e0, a0[1])), STONE, col)
        f.poly(((a0[0], e1, a0[1]), (a0[0], e0, a0[1]), (a1[0], e0, a1[1]), (a1[0], e1, a1[1])), STONE, col)
        f.poly(((b0[0], e0, b0[1]), (b0[0], e1, b0[1]), (b1[0], e1, b1[1]), (b1[0], e0, b1[1])), STONE, col)


def bay(f, tc, gh, R):
    """A canted bay across the first floor: panels, three sashes in front and one each side, a lead roof."""
    zb, zt, dd, e = gh + 0.42, gh + 2.75, 0.62, 0.62
    x0, x1 = 0.62, 5.38
    pts = [(x0, 0.0), (x0 + e, dd), (x1 - e, dd), (x1, 0.0)]
    lead = enc(P["lead"], 0.8)
    for i in range(3):
        (ua, da), (ub, db) = pts[i], pts[i + 1]
        L = math.hypot(ub - ua, db - da)
        g = Frame(f.mb, f.P(ua, da, 0.0), f.P(ub, db, 0.0) - f.P(ua, da, 0.0))
        g.box(0, L, -0.02, 0.0, zb, zb + 0.62, PAINT, tc, skip="blr")
        n = 3 if i == 1 else 1
        for k in range(n):
            p0, p1 = L * k / n, L * (k + 1) / n
            g.rim(p0 + 0.07, p1 - 0.07, zb + 0.10, zb + 0.52, 0.0, 0.035, 0.016, PAINT, tc)
            r = R.random()
            g.quad(p0 + 0.05, p1 - 0.05, zb + 0.66, zt - 0.10, -0.045, WINDOW, (r, r, r, 1))
            g.rim(p0, p1, zb + 0.60, zt - 0.05, -0.05, 0.07, 0.055, PAINT, tc, ch=0.008)
            g.box(p0 + 0.07, p1 - 0.07, -0.05, 0.0, zb + 1.62, zb + 1.68, PAINT, tc, ch=0.006)
        g.box(-0.03, L + 0.03, -0.05, 0.05, zb + 0.56, zb + 0.62, PAINT, tc, ch=0.012)
        cornice(g, -0.05, L + 0.05, 0.0, zt - 0.05, PAINT, tc, 0.8)
    l0, l1, r1, r0 = (pts[0][0] - 0.12, 0.0, zt + 0.12), (pts[1][0] - 0.06, dd + 0.14, zt + 0.12), (pts[2][0] + 0.06, dd + 0.14, zt + 0.12), (pts[3][0] + 0.12, 0.0, zt + 0.12)
    tl, tr = (pts[1][0] + 0.25, 0.0, zt + 0.46), (pts[2][0] - 0.25, 0.0, zt + 0.46)
    f.poly((l1, r1, tr, tl), PAINT, lead)
    f.poly((l0, l1, tl), PAINT, lead)
    f.poly((r1, r0, tr), PAINT, lead)
    for k in range(5):                                               # the corbelled underside
        q0, q1 = 1 - k / 5.0, 1 - (k + 1) / 5.0
        za, zc = zb - 0.28 * k / 5.0, zb - 0.28 * (k + 1) / 5.0
        A = [(3.0 + (q - 3.0) * (0.72 + 0.28 * q0), d * q0) for q, d in pts]
        B = [(3.0 + (q - 3.0) * (0.72 + 0.28 * q1), d * q1) for q, d in pts]
        for i in range(3):
            f.poly(((B[i][0], B[i][1], zc), (B[i + 1][0], B[i + 1][1], zc), (A[i + 1][0], A[i + 1][1], za), (A[i][0], A[i][1], za)), PAINT, tc)


def upper(fr, u0, s, gh, sh, st, H, par, R, corner_plate=False):
    """The floors above one shop. fr runs along the building; u0 is the unit's left party wall."""
    f = fr.shift(u0)
    style = s.get("upper", "plain")
    wins = windows_of(gh, sh, st)
    top = H + par
    tc = enc(P[s.get("upcol", "stone")], 0.5)
    coat = OWN
    if s.get("skin"):
        name, fin = s["skin"]
        coat = enc(P[name], 1.0 if fin == "render" else 0.3)
        if style != "panel":
            skin(f, wins, gh - 0.1, top, coat)
    if style == "victorian":
        for (a, b, z0, z1, q) in wins:
            surround(f, a, b, z0, z1, "hood" if q == 1 else "band", tc)
        if not corner_plate:
            f.prism([(0.0, gh + 0.30), (0.04, gh + 0.30), (0.07, gh + 0.36), (0.07, gh + 0.42), (0.0, gh + 0.45)], 0.02, 5.98, PAINT, tc)
        dentils(f, 0.05, 5.95, 0.02, H - 0.20, tc, 0.42, h=0.2, w=0.13, deep=0.20)
        cornice(f, 0.0, 6.0, 0.10, H + 0.0, PAINT, tc, 1.35)
        f.box(0.0, 6.0, 0, 0.03, H - 0.36, H - 0.26, PAINT, tc, ch=0.008)
        f.box(0.0, 6.0, -0.34, 0.06, top, top + 0.09, STONE, STONE_COL, skip="", ch=0.01)
    elif style == "gabled":                                          # a brick gable over the parapet, coped in stone
        for (a, b, z0, z1, q) in wins:
            surround(f, a, b, z0, z1, "arch", enc(lin((108, 54, 42)), 0.5))
        gable(f, [(0.25, top), (0.25, top + 0.35), (1.1, top + 0.35), (1.1, top + 0.9), (2.0, top + 0.9), (3.0, top + 1.75), (4.0, top + 0.9), (4.9, top + 0.9),
                  (4.9, top + 0.35), (5.75, top + 0.35), (5.75, top)], 0.32, wall=coat)
        f.box(2.45, 3.55, 0.0, 0.06, top + 0.30, top + 0.88, STONE, STONE_COL, ch=0.02)
        for i, ch_ in enumerate(str(s.get("year", 1893))):
            f.print("w" + ch_, 2.68 + 0.215 * i, top + 0.59, 0.20, 0.26, 0.064)
        f.box(0.0, 6.0, 0, 0.05, H - 0.10, H + 0.02, STONE, STONE_COL, ch=0.01)
        dentils(f, 0.05, 5.95, 0.0, H - 0.26, coat, 0.26, WALL, 0.115, 0.15, 0.07)
    elif style == "deco":                                            # 1930s: rendered, ribbed, a stepped parapet
        for (a, b, z0, z1, q) in wins:
            surround(f, a, b, z0, z1, "band", tc)
        for (x0, x1, h, dd) in ((0.10, 5.90, 0.25, 0.04), (0.9, 5.1, 0.62, 0.06), (1.9, 4.1, 1.05, 0.08)):
            f.box(x0, x1, -0.30, dd, top - 0.02, top + h, PAINT, tc, skip="", ch=0.01)
        for k in range(5):
            q = 2.42 + 0.26 * k
            f.prism([(0.0, gh + 0.45), (0.11, gh + 0.55), (0.11, top + 1.18), (0.0, top + 1.28)], q, q + 0.12, PAINT, tc)
        for z in (H - 0.55, H - 0.35, H - 0.15):
            f.box(0.05, 2.36, 0, 0.035, z, z + 0.08, PAINT, tc, ch=0.006)
            f.box(3.70, 5.95, 0, 0.035, z, z + 0.08, PAINT, tc, ch=0.006)
    elif style == "panel":                                           # the 1960s: a new skin of windows and coloured panels
        pc, al = tc, enc(P["alu"], 0.5)
        x0, x1, zz0, zz1, d = 0.18, 5.82, gh + 0.42, H - 0.02, 0.14
        f.box(x0, x1, 0, d - 0.03, zz0, zz1, PAINT, pc, skip="b")
        n = 5
        for q in range(1, st):
            z = gh + (q - 1) * sh
            for k in range(n):
                a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                r = R.random()
                f.quad(a, b, z + 0.95, z + 2.45, d - 0.015, WINDOW, (r, r, r, 1))
                if k in (1, 3):
                    f.box(a, b, d - 0.02, d + 0.005, z + 1.98, z + 2.02, PAINT, al)
            for zq in (0.93, 2.43):
                f.box(x0, x1, 0, d + 0.01, z + zq, z + zq + 0.05, PAINT, al, ch=0.004)
        for k in range(n + 1):
            a = x0 + (x1 - x0) * k / n
            f.box(a - 0.025, a + 0.025, 0, d + 0.02, zz0, zz1, PAINT, al, ch=0.004, skip="btu")
        for z in (zz0 - 0.05, zz1):
            f.box(x0 - 0.03, x1 + 0.03, 0, d + 0.06, z, z + 0.06, PAINT, al, ch=0.006)
        f.box(x0, x1, 0, 0.05, H + 0.10, top - 0.06, PAINT, pc, ch=0.006)
    elif style == "bay":
        bay(f, tc, gh, R)
        for (a, b, z0, z1, q) in wins:
            if q > 1:
                surround(f, a, b, z0, z1, "band", tc)
        cornice(f, 0.0, 6.0, 0.02, H - 0.05, PAINT, tc, 1.0)
        f.box(0.0, 6.0, -0.34, 0.06, top, top + 0.09, STONE, STONE_COL, skip="", ch=0.01)
    else:                                                            # plain: brick heads or small pediments
        hd = s.get("heads", "arch")
        for (a, b, z0, z1, q) in wins:
            if hd == "arch":
                surround(f, a, b, z0, z1, "arch", enc(lin((116, 60, 46)), 0.5))
            elif hd == "gable" and q == 1:
                surround(f, a, b, z0, z1, "gable", tc)
        f.box(0.0, 6.0, -0.34, 0.06, top, top + 0.09, STONE, STONE_COL, skip="", ch=0.01)
        f.box(0.0, 6.0, 0, 0.035, H - 0.02, H + 0.06, STONE, STONE_COL, ch=0.008)
    if style != "panel":
        for i, k in enumerate(s.get("wins", ())):                    # changed windows, by position
            if k and i < len(wins) and not (style == "bay" and wins[i][4] == 1):
                a, b, z0, z1, q = wins[i]
                if k in ("box", "pots"):
                    sill_things(f, a, b, z0, R, k)
                else:
                    new_window(f, a, b, z0, z1, k, R)
    ex = s.get("extras", ())
    face = 0.15 if style == "panel" else 0.0
    if "alarm" in ex and style != "bay":
        alarm_box(f, 2.95 + R.uniform(-0.25, 0.25), gh + 1.15 + R.uniform(0, 0.4), face if style != "deco" else 0.12, R)
    if "camera" in ex:
        camera(f, 0.42, gh + 0.62, 0.0, 1)
        stain(f, "rust", 0.42, gh + 0.56, 0.12, 0.45, 0.009)
    if "aircon" in ex:
        aircon(f, 3.0, gh + (3.9 if st > 2 else 1.0), face if style != "deco" else 0.12, R)
        if style not in ("panel", "deco"):
            stain(f, "rust", 2.70, gh + (3.62 if st > 2 else 0.72), 0.25, 0.7, 0.009)
            stain(f, "moss", 3.54, gh + (4.0 if st > 2 else 1.1), 0.30, 1.0, 0.009)
    if style == "bay":
        stain(f, "pale", 1.1, gh + 0.30, 0.6, 0.35, 0.009)
        stain(f, "pale", 4.8, gh + 0.30, 0.6, 0.35, 0.009)
    if "vent" in ex and style != "bay":
        vent(f, 1.6, gh + 0.42, face)
        f.cyl((2.1, 0.0, gh + 0.46), (2.1, 0.24 + face, gh + 0.46), 0.055, PAINT, enc(P["plastic"], 0.6), 10)
    if "ties" in ex and style in ("plain", "gabled"):                # tie plates: an iron cross where a rod holds the wall
        for z in (gh + 2.72, gh + sh + 2.72):
            if z < H - 0.3:
                for an in (45, 135):
                    c_, s_ = math.cos(math.radians(an)), math.sin(math.radians(an))
                    f.poly([(3.0 + x * c_ - y * s_, 0.022 + an * 1e-5, z + x * s_ + y * c_) for x, y in ((-0.24, -0.028), (0.24, -0.028), (0.24, 0.028), (-0.24, 0.028))],
                           PAINT, enc(P["iron"], 0.9))
                f.cyl((3.0, 0.0, z), (3.0, 0.05, z), 0.035, PAINT, enc(P["iron"], 0.9), 8)
                stain(f, "rust", 3.0, z - 0.02, 0.42, 1.0, 0.009)


def posters_on_glass(fr, s, info, d, R):
    w0, w1, sill, top, door = info
    for i, n in enumerate(s.get("posters", ())):
        x = w0 + 0.5
        for _ in range(12):
            x = R.uniform(w0 + 0.35, w1 - 0.35)
            if not (door[0] - 0.3 < x < door[1] + 0.3):
                break
        big = n in (0, 1, 10)
        w = 0.62 if big else 0.36
        fr.print("poster%d" % n, x, sill + (0.95 if big else R.uniform(0.35, 1.2)), w, w * 1.5, d - 0.040 + 0.001 * i, R.uniform(-3, 3))
    for i, n in enumerate(s.get("prices", ())):
        x = w0 + 0.45 + (w1 - w0 - 0.9) * (i + 0.5) / len(s["prices"]) + R.uniform(-0.12, 0.12)
        if not (door[0] - 0.12 < x < door[1] + 0.12):
            fr.print("price%d" % n, x, sill + R.uniform(0.7, 1.35), 0.19, 0.19, d - 0.037 + 0.0006 * i, R.uniform(-9, 9))
    for i, (n, w, h, z) in enumerate((("lucky", 0.62, 0.36, 1.55), ("chipboard", 0.62, 1.08, 1.05))):
        if s.get(n):
            x = (door[1] + 0.55) if door[1] < w1 - 1.2 else (door[0] - 0.55)
            fr.print(n, x, sill + z, w, h, d - 0.036, R.uniform(-0.6, 0.6))
    if s.get("cards"):
        x = w0 + 0.35 if door[0] > w0 + 1.0 else w1 - 0.75
        for k in range(8):
            fr.print("card%d" % k, x + 0.17 * (k % 3), sill + 0.35 + 0.16 * (k // 3) + R.uniform(-0.01, 0.01), 0.14, 0.12, d - 0.041 + 0.0006 * k, R.uniform(-5, 5))
    if s.get("notice") is not None:
        mid = (w0 + door[0]) / 2 if door[0] > w0 + 1 else (door[1] + w1) / 2 if door[1] < w1 - 1 else (w0 + w1) / 2
        fr.print("notice%d" % s["notice"], mid, sill + 1.1, 1.0, 0.70, d - 0.038, R.uniform(-1.5, 1.5))


def a_board(fr, u, d, pic, R):
    """A sandwich board on the pavement, its two pictures facing up and down the street."""
    frame = enc(P[R.choice(("black", "brown", "charcoal"))], 0.5)
    w, h, a = 0.56, 0.92, tex.print_uv(pic)
    for t, o in ((fr.n, d), (-fr.n, d + w)):
        g = Frame(fr.mb, fr.P(u, o, PAVE), t)
        g.poly(((0, 0.24, 0.0), (w, 0.24, 0.0), (w, 0.02, h), (0, 0.02, h)), PAINT, frame)
        g.poly(((w, 0.225, 0.0), (0, 0.225, 0.0), (0, 0.005, h), (w, 0.005, h)), PAINT, frame)
        z0, z1 = 0.16, h - 0.05
        d0, d1 = 0.24 - 0.22 * z0 / h + 0.004, 0.24 - 0.22 * z1 / h + 0.004
        g.poly(((0.05, d0, z0), (w - 0.05, d0, z0), (w - 0.05, d1, z1), (0.05, d1, z1)), PRINTS, (1, 1, 1, 1), ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])))
        for q in (0.0, w):
            g.cyl((q, 0.232, 0.0), (q, 0.012, h), 0.012, PAINT, frame, 6)
    fr.solid(u - 0.24, u + 0.24, d, d + w, 0.0, PAVE + h)


def bin_bag(fr, u, d, r, R):
    """A tied rubbish bag, slumped on the pavement."""
    c = enc(R.choice((lin((26, 26, 30)), lin((26, 26, 30)), lin((24, 34, 30)), lin((60, 62, 66)))), 0.0)
    n, m = 11, 7
    ph = [R.uniform(0, 6.28) for _ in range(4)]
    rings = []
    for i in range(m + 1):
        t = i / m
        rr = r * (math.sin(math.pi * min(0.97, 0.10 + 0.86 * t)) ** 0.75)
        z = r * 1.45 * t
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            q = rr * (1.0 + 0.10 * math.sin(3 * a + ph[0] + 2 * t) + 0.07 * math.sin(5 * a + ph[1]) + 0.05 * math.sin(7 * a + ph[2] - 4 * t))
            ring.append((u + q * math.cos(a) * 1.08, d + q * math.sin(a), PAVE + z * (1.0 - 0.08 * math.sin(2 * a + ph[3]) * t)))
        rings.append(ring)
    for i in range(m):
        for k in range(n):
            q = (k + 1) % n
            fr.poly((rings[i][q], rings[i][k], rings[i + 1][k], rings[i + 1][q]), PAINT, c, smooth=True)
    top = PAVE + r * 1.45
    fr.cyl((u, d, top - 0.02), (u + 0.02, d, top + 0.07), 0.022, PAINT, c, 7, r2=0.055)


def crate(fr, u, d, z, col):
    """A plastic delivery crate: bands and ribs with air between them, hand holes in its ends, bleached by years outside."""
    w, e, h, t = 0.40, 0.30, 0.265, 0.006
    g = sum(P[col]) / 3.0
    c = enc(tuple(0.62 * q + 0.30 * g + 0.012 for q in P[col]), 0.85)
    for z0, z1 in ((0.0, 0.040), (0.118, 0.140), (0.222, h)):
        fr.box(u, u + w, d, d + t, z + z0, z + z1, PAINT, c, skip="")
        fr.box(u, u + w, d + e - t, d + e, z + z0, z + z1, PAINT, c, skip="")
        for q in (u, u + w - t):
            if z0 > 0.2:                                             # the hand hole is under this band's middle
                fr.box(q, q + t, d + t, d + e - t, z + z0 + 0.018, z + z1, PAINT, c, skip="fb")
            else:
                fr.box(q, q + t, d + t, d + e - t, z + z0, z + z1, PAINT, c, skip="fb")
    fr.box(u - 0.003, u + w + 0.003, d + e - 0.002, d + e + 0.006, z + h - 0.012, z + h, PAINT, c, skip="b", ch=0.002)      # the lip one crate stands in the other by
    for i in range(1, 9):
        q = u + w * i / 9.0
        for x in (d, d + e - t):
            fr.box(q - 0.004, q + 0.004, x, x + t, z + 0.040, z + 0.222, PAINT, c, skip="tu")
    for i in range(1, 7):
        q = d + e * i / 7.0
        for x in (u, u + w - t):
            top = 0.150 if i in (3, 4) else 0.240
            fr.box(x, x + t, q - 0.004, q + 0.004, z + 0.040, z + top, PAINT, c, skip="tu")
    for x, sx in ((u, 1), (u + w, -1)):
        for y, sy in ((d, 1), (d + e, -1)):
            fr.box(min(x, x + 0.024 * sx), max(x, x + 0.024 * sx), min(y, y + 0.012 * sy), max(y, y + 0.012 * sy), z, z + h, PAINT, c, skip="")
    for i in range(7):
        q = u + 0.012 + (w - 0.040) * i / 6.0
        fr.box(q, q + 0.016, d + t, d + e - t, z + 0.006, z + 0.012, PAINT, c, skip="fb")


def news_rack(fr, u, d, R):
    """The newsagent's stand: two tiers of papers under the window, and the evening paper's bills in their wire frames."""
    c = enc(P["charcoal"], 0.5)
    for k, (z, dd) in enumerate(((0.12, 0.34), (0.50, 0.18))):
        fr.box(u, u + 1.5, d + 0.01, d + dd, PAVE + z, PAVE + z + 0.03, PAINT, c, skip="b")
        fr.box(u, u + 1.5, d + dd - 0.02, d + dd, PAVE + z, PAVE + z + 0.10, PAINT, c, skip="")
        for q in range(4):                                   # papers in fours, folded: the upper two thirds of the front page show
            a = covers.cover_uv(covers.MAGS + (q + 4 * k + int(8 * u)) % len(covers.N))
            low = a[3] - 0.66 * (a[3] - a[1])
            for deep in range(3):                            # the pile behind the first one
                x0, x1 = u + 0.03 + 0.37 * q + 0.004 * deep, u + 0.35 + 0.37 * q + 0.003 * deep
                b = 0.012 * deep
                fr.poly(((x0, d + dd - 0.03 - b, PAVE + z + 0.055 + b), (x1, d + dd - 0.03 - b, PAVE + z + 0.055 + b), (x1, d + dd - 0.17 - b, PAVE + z + 0.34 + b), (x0, d + dd - 0.17 - b, PAVE + z + 0.34 + b)),
                        COVERS, (1, 1, 1, 1), ((a[0], low), (a[2], low), (a[2], a[3]), (a[0], a[3])))
    for q in (u, u + 1.48):
        fr.box(q, q + 0.02, d, d + 0.34, PAVE, PAVE + 0.16, PAINT, c, skip="b")
        fr.box(q, q + 0.02, d, d + 0.18, PAVE, PAVE + 0.80, PAINT, c, skip="b")
    for k, q in enumerate((u + 1.72, u + 2.32)):
        a = tex.print_uv("headline%d" % k)
        w, h, x = 0.50, 0.62, q
        fr.poly(((x, d + 0.24, PAVE + 0.06), (x + w, d + 0.24, PAVE + 0.06), (x + w, d + 0.05, PAVE + 0.06 + h), (x, d + 0.05, PAVE + 0.06 + h)), PRINTS, (1, 1, 1, 1),
                ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])))
        for (p0, p1) in (((x, 0.245, 0.0), (x, 0.045, 0.70)), ((x + w, 0.245, 0.0), (x + w, 0.045, 0.70)), ((x, 0.05, 0.69), (x + w, 0.05, 0.69)), ((x, 0.235, 0.04), (x + w, 0.235, 0.04))):
            fr.cyl((p0[0], d + p0[1], PAVE + p0[2]), (p1[0], d + p1[1], PAVE + p1[2]), 0.008, PAINT, c, 6)


def pillar_box():
    """A cast-iron letter box on the pavement: black foot, red drum, a slot under its lid, a plate with the times. Own shape, own letters."""
    mb = MB("SM_Front_PillarBox")
    fr = Frame(mb, (0, 0, 0), X)
    red, blk, n = enc(P["postred"], 0.45), enc(P["black"], 0.5), 28

    def lathe(prof, col):
        for i in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            for k in range(n):
                a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                q = [(r0 * math.sin(a0), r0 * math.cos(a0), z0), (r0 * math.sin(a1), r0 * math.cos(a1), z0), (r1 * math.sin(a1), r1 * math.cos(a1), z1), (r1 * math.sin(a0), r1 * math.cos(a0), z1)]
                fr.poly(q, PAINT, col, smooth=True)
    lathe([(0.262, 0.0), (0.262, 0.20), (0.245, 0.215), (0.238, 0.23)], blk)
    lathe([(0.238, 0.23), (0.236, 1.30), (0.252, 1.32), (0.252, 1.35), (0.238, 1.37), (0.238, 1.44)], red)
    lathe([(0.238, 1.44), (0.285, 1.455), (0.290, 1.49), (0.280, 1.515), (0.22, 1.555), (0.12, 1.59), (0.0001, 1.60)], red)
    fr.box(-0.125, 0.125, 0.19, 0.2445, 1.385, 1.425, PAINT, enc(P["black"], 0.1), skip="b")                     # the slot and its lip
    fr.box(-0.14, 0.14, 0.20, 0.262, 1.425, 1.436, PAINT, red, skip="b")
    for (u0, u1) in ((-0.15, 0.15),):                                                                            # the door, let into the drum
        for z0, z1 in ((0.32, 0.335), (1.22, 1.235)):
            fr.box(u0, u1, 0.16, 0.2435, z0, z1, PAINT, enc(P["postred"], 0.8), skip="b")
        for q in (u0, u1 - 0.012):
            fr.box(q, q + 0.012, 0.16, 0.215, 0.32, 1.235, PAINT, enc(P["postred"], 0.8), skip="b")
    fr.box(-0.075, 0.075, 0.20, 0.2475, 1.04, 1.19, PAINT, enc(P["black"], 0.3), skip="b", ch=0.004)            # collection times
    fr.print("collections", 0.0, 1.115, 0.130, 0.140, 0.2485)
    text_mesh(fr, "L B", "Carlito-Bold.ttf", 0.10, 0.0, 0.80, 0.232, 0.014, enc(P["postred"], 0.2), 0.2)
    fr.cyl((0.10, 0.20, 0.95), (0.10, 0.232, 0.95), 0.012, PAINT, enc(P["brass"], 0.5), 8)
    fr.solid(-0.25, 0.25, -0.25, 0.25, 0.0, 1.6)
    return mb


def phone_box():
    """A red iron telephone kiosk: glazing bars on three sides, a panelled back with the telephone, lettered lights under a shallow
    dome. Own proportions and no crown or arms."""
    mb = MB("SM_Front_PhoneBox")
    red, w, H = enc(P["postred"], 0.55), 0.90, 2.12
    for k, (o, t) in enumerate((((-w / 2, -w / 2, 0), X), ((w / 2, -w / 2, 0), Y), ((w / 2, w / 2, 0), -X), ((-w / 2, w / 2, 0), -Y))):
        fr = Frame(mb, o, t)
        fr.box(0.0, w, -0.05, 0.02, 0.0, 0.16, PAINT, red, ch=0.01, skip="b")                                    # plinth
        for q in (0.0, w - 0.09):
            fr.box(q, q + 0.09, -0.06, 0.0, 0.16, H, PAINT, red, ch=0.008, skip="u")
        fr.box(0.09, w - 0.09, -0.05, -0.008, 0.16, 0.46 if k != 2 else 2.0, PAINT, red, skip="")
        if k == 2:                                                                                             # the back: solid, with the telephone inside
            g = Frame(mb, (o[0] + t.x * w, o[1] - 0.05, 0), X)
            g.box(0.28, 0.62, 0.0, 0.16, 1.02, 1.62, PAINT, enc(P["black"], 0.3), ch=0.01)
            g.box(0.20, 0.27, 0.0, 0.09, 1.20, 1.50, PAINT, enc(P["black"], 0.2), ch=0.02)
            g.box(0.12, 0.78, 0.0, 0.24, 0.86, 0.90, PAINT, enc(P["charcoal"], 0.5))
            g.print("card3", 0.45, 1.84, 0.30, 0.16, 0.004)
            for i in range(5):
                g.print("card%d" % i, 0.16 + 0.15 * i, 1.72 - 0.02 * (i % 2), 0.10, 0.09, 0.005, 7 * (i % 3 - 1))
        else:
            fr.box(0.09, w - 0.09, -0.045, -0.012, 1.94, 2.0, PAINT, red, skip="")
            for i in range(1, 8):                                                                              # eight lights high, a broad one in the middle
                z = 0.46 + (1.94 - 0.46) * i / 8
                fr.box(0.09, w - 0.09, -0.035, -0.015, z - 0.009, z + 0.009, PAINT, red, skip="")
            for q in (0.20, w - 0.20):
                fr.box(q - 0.009, q + 0.009, -0.035, -0.015, 0.46, 1.94, PAINT, red, skip="")
            fr.poly(((0.09, -0.025, 0.46), (w - 0.09, -0.025, 0.46), (w - 0.09, -0.025, 1.94), (0.09, -0.025, 1.94)), KIOSK, (k / 8.0, 0, 0, 1), ((0.09, 0.46), (w - 0.09, 0.46), (w - 0.09, 1.94), (0.09, 1.94)))
        fr.box(-0.02, w + 0.02, -0.06, 0.03, 2.0, 2.035, PAINT, red, ch=0.008, skip="b")
        fr.box(0.0, w, -0.06, 0.005, 2.035, 2.24, PAINT, red, skip="b")
        fr.print("telephone", w / 2, 2.137, 0.66, 0.15, 0.008)
        fr.box(-0.03, w + 0.03, -0.06, 0.045, 2.24, 2.285, PAINT, red, ch=0.012, skip="b")
        arc = [(q, 2.285 + 0.13 * (1 - ((q - w / 2) / (w / 2)) ** 2)) for q in [w * i / 10 for i in range(11)]]   # the lifted pediment
        fr.poly([(0.0, 0.03, 2.284), (w, 0.03, 2.284)] + [(q, 0.03, z) for q, z in reversed(arc[1:-1])], PAINT, red)
        for i in range(10):
            (q0, z0), (q1, z1) = arc[i], arc[i + 1]
            fr.poly(((q0, 0.03, z0), (q1, 0.03, z1), (w / 2, -w / 2, 2.52), ), PAINT, red, smooth=True)
    fr = Frame(mb, (-w / 2, -w / 2, 0), X)
    fr.box(0.04, w - 0.04, -w + 0.04, -0.04, 0.10, 0.14, PAINT, enc(P["stone"], 0.9), skip="b")                  # a concrete floor, worn and wet
    for q in range(5):                                                                                          # what people leave behind
        x, y = 0.18 + 0.13 * q, -0.30 - 0.11 * ((q * 3) % 5)
        fr.box(x, x + 0.05 + 0.02 * (q % 3), y, y + 0.04, 0.14, 0.146, PAINT, enc(P[("white", "canvas", "alu", "red", "white")[q]], 0.8), skip="u")
    fr.box(0.06, w - 0.06, -w + 0.06, -0.06, 2.03, 2.05, PAINT, enc(P["cream"], 0.4), skip="")
    fr.box(w - 0.13, w - 0.105, 0.0, 0.05, 1.05, 1.22, PAINT, enc(P["steel"], 0.3), ch=0.004)                   # the door's pull
    fr.solid(0.0, w, -w, 0.0, 0.0, 2.5)
    return mb


def street(fr, u0, s, d, R):
    """What stands before a shop: a board, crates, or rubbish put out and never fetched."""
    what = s.get("street")
    if what == "board":
        a_board(fr, u0 + s.get("at", 4.9), d + 0.85, s.get("pic", "menu"), R)
    elif what == "papers":
        news_rack(fr, u0 + s.get("at", 0.7), d, R)
    elif what == "bags":
        u1 = u0 + s.get("at", R.uniform(0.8, 4.6))
        for k in range(R.randint(3, 6)):
            bin_bag(fr, u1 + R.uniform(-0.55, 0.55), d + R.uniform(0.28, 0.62), R.uniform(0.19, 0.29), R)
    elif what == "crates":
        u1 = u0 + s.get("at", 0.5)
        for k in range(R.randint(2, 3)):
            for j in range(R.randint(1, 4)):
                crate(fr, u1 + 0.43 * k + R.uniform(-0.01, 0.02), d + 0.12 + R.uniform(-0.01, 0.02), PAVE + 0.272 * j, R.choice(("red", "blue", "green", "grey")))


def display_of(s):
    trade = tex.SIGNS[s["sign"]][1]
    trade = TRADE_DISPLAY.get(trade, trade)
    return DISPLAYS.index(trade) if trade in DISPLAYS else 15


def unit(mb, fr, u0, s, geo, R, corner_plate=False):
    s = dict(s)
    s.setdefault("disp", display_of(s))
    d, info = FRONTS[s["front"]](fr, u0, s, R)
    if s["front"] in ("trad", "alu"):
        posters_on_glass(fr, s, info, d, R)
    if s.get("awning"):
        ca, cb, n = s["awning"]
        awning(fr, info[0] + 0.02, info[1] - 0.02, 3.06, d + 0.03, s.get("out", 1.25), 0.62, enc(P[ca], 0.6), enc(P[cb], 0.6), n, R)
    street(fr, u0, s, d, R)
    if s.get("blade") is not None:
        blade(fr, u0 + (5.62 if s.get("bladeside", "R") == "R" else 0.38), 4.66, 0.06, "blade%d" % s["blade"])
    if s.get("pubsign"):
        blade(fr, u0 + 5.55, 5.25, 0.06, "pubsign", 0.86, 1.15)
    if s.get("agent") is not None:                                   # a house agent's board, bolted to the wall over the shop
        blade(fr, u0 + s.get("agent_at", 0.45), 5.35, 0.04, "agent%d" % s["agent"], 0.62, 0.83)
    if s.get("council") is not None:                                 # the council's notice, taped where everybody goes in
        at = u0 + 3.0 if s["front"] in ("shut", "board") else (info[4][0] + info[4][1]) / 2
        dd = {"shut": d - 0.02, "board": d + 0.031, "trad": 0.054, "alu": d - 0.055}[s["front"]]
        fr.print("council%d" % s["council"], at + R.uniform(-0.12, 0.12), PAVE + 1.62, 0.30, 0.42, dd + 0.004, R.uniform(-3, 3))
    gh, sh, st, H, par = geo
    upper(fr, u0, s, gh, sh, st, H, par, R, corner_plate)


def side_front(fr, u0, u1, s, R):
    """A corner shop's other window, round the corner: a simpler front in the same paint, 4.7 m long."""
    s = dict(s)
    s.setdefault("disp", display_of(s))
    c = enc(P[s["paint"]], s.get("wear", 0.5))
    c2 = enc(P[s.get("trim", s["paint"])], s.get("wear", 0.5))
    d, sill, top = 0.14, PAVE + 0.52, 3.08
    if s["front"] in ("shut", "board"):
        fr.box(u0, u1, 0, d - 0.03, 0.0, 3.12, PAINT, c, skip="bu", ch=0.006)
        if s["front"] == "shut":
            sc = enc(P[s.get("curtain", "steel")], 0.6)
            shutter(fr, u0 + 0.2, u1 - 0.2, sill - 0.05, 2.86, d, sc, ("tag%d" % R.randint(0, 7), (u0 + u1) / 2, 1.7, 2.9), R)
            fr.box(u0 + 0.12, u1 - 0.12, 0.0, d + 0.14, 2.84, 3.10, PAINT, sc, ch=0.02)
        else:
            q = u0 + 0.05
            while q < u1 - 0.1:
                w = min(1.22, u1 - 0.05 - q)
                fr.box(q + 0.004, q + w - 0.004, d - 0.04, d + R.uniform(-0.008, 0.01), sill - 0.1, 2.98, PAINT, enc(P[R.choice(("ply", "oldply", "osb"))], 0.8), ch=0.002)
                q += w
            for i in range(4):
                fr.print("poster%d" % R.choice((3, 4, 5, 8, 9, 10, 13)), u0 + 0.7 + 0.75 * i, 1.55 + R.uniform(-0.1, 0.1), 0.5, 0.75, d + 0.014 + 0.001 * i, R.uniform(-3, 3))
    else:
        fr.box(u0, u1, 0, d, 0.0, sill, PAINT, c, skip="bu", ch=0.006)
        glass(fr, u0 + 0.07, u1 - 0.07, sill, top, d - 0.045, s, u0 + 0.2, sill)
        n = 4
        for k in range(n + 1):
            q = u0 + (u1 - u0 - 0.07) * k / n
            fr.box(q, q + 0.07, 0, d, sill, top, PAINT, c2, ch=0.008, skip="btu")
        for z, h in ((sill, 0.06), (2.47, 0.05), (top - 0.07, 0.07)):
            fr.box(u0, u1, 0, d, z, z + h, PAINT, c2, ch=0.006)
        fr.prism([(0.0, sill - 0.05), (d + 0.05, sill - 0.05), (d + 0.05, sill - 0.02), (0.0, sill + 0.012)], u0, u1, PAINT, c2)
    fascia(fr, u0, u1, 3.12, 3.88, 0.17, s, c, 0.03)
    cornice(fr, u0 - 0.02, u1 + 0.02, 0.17, 3.885, PAINT, c2, 0.6)
    fr.solid(u0, u1, 0.0, d, 0.0, 3.9)


# ------------------------------------------------------------------ rows of shops
GEO = {"SM_City_ShopRow4": (4, 3), "SM_City_ShopRow3": (3, 4), "SM_City_ShopCorner": (2, 3)}      # units, storeys


def shop_row(name, base, units, seed):
    R = random.Random(seed)
    n, st = GEO[base]
    mb = MB(name)
    W, gh, sh = n * 6.0, 4.0, 3.0
    H, par = gh + (st - 1) * sh, 0.8
    fr = Frame(mb, (-W / 2, 0, 0), X)
    corner = base == "SM_City_ShopCorner"
    for i, s in enumerate(units):
        unit(mb, fr, i * 6.0, s, (gh, sh, st, H, par), R, corner_plate=corner)
    if corner:
        # the shop windows round both corners: the local x = +-W/2 walls, 0.35 to 4.6 m back
        right = Frame(mb, (W / 2, 0, 0), Y)
        left = Frame(mb, (-W / 2, 12.0, 0), -Y)
        side_front(right, 0.12, 4.86, units[-1], R)
        side_front(left, 12.0 - 4.86, 12.0 - 0.12, units[0], R)
        for g, back in ((right, 1), (left, -1)):
            for zc in (0, 1):
                z = gh + zc * sh
                for c_ in (2.4, 6.0, 9.6):
                    if R.random() < 0.35:
                        new_window(g, c_ - 0.65, c_ + 0.65, z + 0.85, z + 2.45, R.choice(("toplight", "tilt", "boarded", "bricked", "casement2")), R)
            if R.random() < 0.7:                                     # an old painted advertisement between the floors
                g.print(R.choice(("ghost_a", "ghost_b")), 7.8 if back > 0 else 4.2, 7.14, 2.6, 1.3, 0.004)
            pipe(g, 11.6 if back > 0 else 0.4, 0.0, H + 0.1)
            vent(g, 8.6 if back > 0 else 3.4, 2.4, 0.0, 0.4)
            f = g.shift(0.0)
            f.box(0.0, 12.0, -0.34, 0.06, H + par, H + par + 0.09, STONE, STONE_COL, skip="", ch=0.01)
    for i in range(1, n):                                            # rainwater pipes down the party walls
        if i == 2 or n == 2 or R.random() < 0.5:
            stain(fr, "moss", i * 6.0 + 0.10, H - 0.40, 0.55, 1.6, 0.009)
            pipe(fr, i * 6.0, 0.0, H - (0.42 if "victorian" in (units[i].get("upper"), units[i - 1].get("upper")) else 0.05), 0.075, 0.045,
                 enc(P[R.choice(("black", "black", "brown", "green", "grey"))], 0.7))
    cables(fr, 1.8 if corner else 0.3, W - (1.8 if corner else 0.3), 4.62 if corner else 4.24, 0.0, R, 2 if corner else 3)
    return mb


S = {k: i for i, (k, *_r) in enumerate(tex.SIGNS)}


def u(front, sign, paint, **k):
    d = dict(front=front, sign=S[sign], paint=paint)
    d.update(k)
    return d


# the rows near the start, each unit by hand, left to right as you face the shops
HERO = {
    # opposite the start (x -507..1293); four storeys, plastered
    "SM_Front_Shops_A": ("SM_City_ShopRow3", (393.0, 1400.0), [
        u("trad", "bakery", "green", trim="green", door="C", awning=("green", "canvas", 15), blade=1, street="board", pic="blade1", at=5.2, prices=(0, 5), upper="victorian", upcol="cream",
          wins=(None, None, None, "box", "toplight", None), posters=(3, 8), riser="greentile", wear=0.35, extras=("alarm",)),
        u("shut", "keys", "mustard", curtain="steel", tags=(5, 0), split=3.4, street="bags", at=1.2, council=1, skin=("cream", "render"), upper="deco", upcol="sage", wins=("casement2", "casement2", None, "boarded"),
          extras=("camera", "vent")),
        u("trad", "news", "red", trim="red", door="R", blade=7, street="papers", at=0.6, lucky=True, prices=(0, 1, 5), cards=True, skin=("slate", "paint"), upper="plain", heads="gable",
          wins=(None, "pots", "toplight", "toplight"), posters=(7, 14), wear=0.5, extras=("ties",)),
    ], 11),
    # x 1293..3693, the zebra in front of it
    "SM_Front_Shops_B": ("SM_City_ShopRow4", (2493.0, 1400.0), [
        u("trad", "hardware", "oxblood", trim="oxblood", door="L", prices=(4,), upper="gabled", year=1889, wins=(None, None, "toplight", None), posters=(12,), wear=0.55, extras=("alarm",)),
        u("shut", "repairs", "slate", curtain="steel", tags=(1, 0), split=3.6, street="bags", at=4.6, agent=1, upper="plain", heads="arch", wins=("boarded", None, "boarded", "boarded"), wear=0.8,
          extras=("ties", "vent")),
        u("trad", "cafe", "cream", trim="red", door="C", awning=("red", "canvas", 13), blade=3, street="board", pic="menu", at=5.0, prices=(5,), skin=("cream", "render"), upper="victorian", upcol="white",
          wins=(None, "box", None, "tilt"), posters=(3, 6), riser="red", wear=0.45, extras=("aircon",)),
        u("alu", "pharmacy", "white", metal="white", door="L", litsign=True, lit=True, blade=4, bladeside="L", upper="panel", upcol="sky", posters=(19,), riser="greentile", extras=("alarm", "camera")),
    ], 12),
    # x 3693..6093
    "SM_Front_Shops_C": ("SM_City_ShopRow4", (4893.0, 1400.0), [
        u("alu", "wash", "sky", metal="alu", door="R", litsign=True, lit=True, riser="tile", upper="plain", heads="arch", wins=("tilt", "tilt", "toplight", "toplight"), posters=(14,), cards=True, extras=("vent", "alarm")),
        u("board", "ghostname", "brown", notice=0, bills=(4, 9, 3, 10, 8, 13), tags=(4,), street="bags", at=3.6, agent=1, skin=("white", "paint"), upper="bay", upcol="putty", wins=(None, None, "boarded", None), wear=0.9),
        u("trad", "barber", "white", trim="navy", door="C", blade=0, skin=("sage", "render"), upper="deco", upcol="cream", wins=(None, None, "casement2", None), riser="navy", posters=(5,), wear=0.4, extras=("alarm",)),
        u("alu", "carpets", "mustard", metal="bronze", door="L", boxsign=False, text3d=("KOVACS CARPETS", "Anton-Regular.ttf", 0.52, "red"), riser="browntile", street="crates", at=3.4, upper="panel", upcol="orange",
          posters=(0, 1, 0), notice=2, wash=0.95, extras=("camera",)),
    ], 13),
    # x 6093..8493: across the road from the hole's edge, shut and cleared by the council
    "SM_Front_Shops_D": ("SM_City_ShopRow4", (7293.0, 1400.0), [
        u("shut", "pawn", "black", curtain="charcoal", tags=(6,), street="bags", at=2.2, council=0, upper="victorian", upcol="stone", wins=("boarded",), wear=0.6, extras=("camera", "alarm")),
        u("trad", "deli", "blue", trim="cream", door="R", street="crates", at=0.4, council=0, skin=("canvas", "render"), upper="plain", heads="gable", wins=(None, "toplight", None, "pots"), notice=1, posters=(8,),
          wear=0.45, shut=True, extras=("aircon",)),
        u("board", "bank", "stone", notice=4, nleft=True, bills=(10, 17, 8, 10), tags=(3,), council=0, agent=0, skin=("stone", "render"), upper="victorian", upcol="stone", wins=("boarded", "boarded", "bricked", None),
          wear=0.8, extras=("alarm",)),
        u("alu", "bookie", "green", metal="alu", door="L", council=0, litsign=False, riser="greentile", upper="plain", heads="arch", wins=("toplight", None, None, None), posters=(5,), wash=0.4, shut=True, wear=0.5,
          extras=("vent", "ties")),
    ], 14),
    # x 8743..10543
    "SM_Front_Shops_E": ("SM_City_ShopRow3", (9643.0, 1400.0), [
        u("alu", "chippy", "navy", metal="alu", door="L", litsign=True, lit=True, riser="tile", chipboard=True, street="bags", at=4.2, skin=("grey", "paint"), upper="bay", upcol="white",
          wins=(None, None, "toplight", None, None, "tilt"), posters=(6,), wear=0.5, extras=("aircon",)),
        u("trad", "charity", "burgundy", trim="white", door="R", skin=("white", "render"), upper="deco", upcol="pink", wins=("tilt", "tilt", None, "casement2"), prices=(4, 2), posters=(3, 18), extras=("alarm",)),
        u("shut", "furniture", "sage", curtain="green", tags=(None, 7), split=2.2, open=0.95, agent=0, skin=("terracotta", "paint"), upper="plain", heads="gable", wins=(None, "boarded", None, None, "toplight", None),
          wear=0.8, extras=("ties",)),
    ], 15),
    # the pub on the corner at the signals, the other corners there, and the one past the hole
    "SM_Front_Corner_A": ("SM_City_ShopCorner", (-1700.0, 1400.0), [
        u("trad", "pub", "green", trim="green", door="R", proj=0.18, riser="greentile", wash=0.45, lit=True, street="board", pic="menu", at=1.2, pubsign=True, skin=("cream", "render"), upper="victorian", upcol="green",
          wins=(None, "box", None, "box"), posters=(5,), wear=0.4),
        u("trad", "pub2", "green", trim="green", door="L", proj=0.18, riser="greentile", wash=0.45, lit=True, skin=("cream", "render"), upper="victorian", upcol="green", wins=("box", None, None, None), wear=0.4,
          extras=("alarm",)),
    ], 16),
    "SM_Front_Corner_B": ("SM_City_ShopCorner", (-4300.0, 1400.0), [
        u("trad", "wines", "burgundy", trim="burgundy", door="L", proj=0.32, street="crates", at=3.0, prices=(4, 1), upper="gabled", year=1896, wins=(None, None, "toplight", None), posters=(11,), wear=0.4,
          extras=("alarm",)),
        u("shut", "tattoo", "black", curtain="black", tags=(6,), proj=0.24, street="bags", at=1.6, upper="plain", heads="arch", wins=(None, "tilt"), blade=6, bladeside="L", wear=0.4),
    ], 17),
    "SM_Front_Corner_C": ("SM_City_ShopCorner", (-4300.0, -0.0), [
        u("trad", "tailor", "navy", trim="navy", door="R", proj=0.34, skin=("putty", "render"), upper="plain", heads="gable", wins=("pots",), posters=(16,), wear=0.45, extras=("vent",)),
        u("alu", "phones", "white", metal="alu", door="R", litsign=True, lit=True, riser="charcoal", prices=(1, 2), upper="panel", upcol="teal", posters=(1, 9), extras=("camera", "alarm")),
    ], 18),
    "SM_Front_Corner_D": ("SM_City_ShopCorner", (13800.0, 1400.0), [
        u("shut", "taxi", "mustard", curtain="alu", tags=(3,), skin=("cream", "render"), upper="deco", upcol="white", wins=("tilt", "tilt"), extras=("aircon",)),
        u("trad", "pizza", "red", trim="white", door="C", proj=0.34, awning=("red", "white", 12), street="board", pic="menu", at=0.8, upper="victorian", upcol="stone", wins=(None, "toplight"), posters=(3,), wear=0.4,
          extras=("alarm",)),
    ], 19),
}
# things of the street itself: mesh, Unreal (x, y, yaw) on the pavement. The kiosk and the letter box stand by the zebra crossing.
STREET = {"SM_Front_PhoneBox": (phone_box, (2385.0, 1160.0, 0.0)), "SM_Front_PillarBox": (pillar_box, (2305.0, 1138.0, 180.0))}
ONLY_HERO = ("pub", "pub2", "bank")                       # there is one of these in Low Bank
PAINTS = ("black", "green", "oxblood", "navy", "cream", "white", "slate", "red", "teal", "charcoal", "sage", "blue", "burgundy", "brown", "putty")


def random_unit(R, used):
    pool = [k for k in S if k not in used and k not in ONLY_HERO]
    if not pool:                                                     # all used once: start again
        used.clear()
        pool = [k for k in S if k not in ONLY_HERO]
    sign = R.choice(pool)
    used.add(sign)
    bg = lin(tex.SIGNS[S[sign]][5])
    near = min(PAINTS, key=lambda n: sum(abs(P[n][i] - bg[i]) for i in range(3)))
    r = R.random()
    kind = "board" if sign in ("blank", "ghostname") else "shut" if r < 0.36 else "alu" if r < 0.62 else "trad"
    d = dict(front=kind, sign=S[sign], paint=near if R.random() < 0.6 else R.choice(PAINTS), door=R.choice("LCR"), wear=R.uniform(0.3, 0.85),
             upper=R.choice(("plain", "plain", "victorian", "gabled", "deco", "panel", "bay")), upcol=R.choice(("cream", "white", "stone", "putty", "sage", "pink", "sky", "grey")),
             heads=R.choice(("arch", "gable", "arch")), year=R.randint(1884, 1902),
             wins=tuple(R.choice((None, None, "toplight", "tilt", "casement2", "boarded", "pots", "box")) for _ in range(6)),
             posters=tuple(R.randint(0, 19) for _ in range(R.randint(0, 3))), extras=tuple(e for e in ("alarm", "camera", "aircon", "vent", "ties") if R.random() < 0.3))
    d["trim"] = d["paint"] if R.random() < 0.6 else R.choice(("cream", "white", "black"))
    if R.random() < 0.45 or d["upper"] == "deco":
        d["skin"] = (R.choice(("cream", "white", "grey", "canvas", "sage", "putty", "pink", "slate", "terracotta", "sky")), R.choice(("render", "render", "paint")))
    if kind == "shut":
        d.update(curtain=R.choice(("steel", "alu", "charcoal", "white", "green")), tags=(R.choice((None, 0, 1, 2, 3, 4, 5, 6, 7)), R.choice((None, None, 2, 5))), split=R.choice((None, 1.4, 3.6)))
    if kind == "board":
        d.update(notice=R.choice((0, 4)), bills=tuple(R.sample(range(3, 19), 5)), tags=(R.randint(0, 7),))
    if kind == "alu":
        d.update(metal=R.choice(("alu", "white", "bronze", "charcoal")), riser=R.choice(("tile", "charcoal", "browntile", "greentile")), litsign=R.random() < 0.5, boxsign=R.random() < 0.7,
                 door=R.choice("LR"))
        d["lit"] = d["litsign"]
    if kind == "trad" and R.random() < 0.35:
        a = R.choice(("green", "red", "navy", "brown", "mustard"))
        d["awning"] = (a, R.choice(("canvas", a, "white")), 13)
    if kind == "trad" and R.random() < 0.3:
        d["proj"] = 0.3
    if R.random() < (0.5 if kind in ("shut", "board") else 0.3):
        d["street"] = "bags" if kind in ("shut", "board") else R.choice(("board", "crates"))
        d["pic"] = R.choice(("menu", "poster3", "poster14"))
    if R.random() < (0.45 if kind in ("shut", "board") else 0.1):
        d["agent"] = R.choice((0, 1, 1, 2))
    if kind in ("trad", "alu") and R.random() < 0.5:
        d["prices"] = tuple(R.sample(range(5), 2))
    return d


VARIANTS = [("SM_Front_Row4_A", "SM_City_ShopRow4", 31), ("SM_Front_Row4_B", "SM_City_ShopRow4", 32), ("SM_Front_Row3_A", "SM_City_ShopRow3", 33), ("SM_Front_Row3_B", "SM_City_ShopRow3", 34),
            ("SM_Front_Corner_E", "SM_City_ShopCorner", 35), ("SM_Front_Corner_F", "SM_City_ShopCorner", 36), ("SM_Front_Corner_G", "SM_City_ShopCorner", 37), ("SM_Front_Corner_H", "SM_City_ShopCorner", 38)]


# ------------------------------------------------------------------ objects and export
def mesh_object(mb):
    import bmesh
    me = bpy.data.meshes.new(mb.name)
    me.from_pydata([tuple(v) for v in mb.v], [], [list(f) for f in mb.f])
    for name in mb.mats:
        me.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
    me.polygons.foreach_set("material_index", mb.m)
    uvl = me.uv_layers.new(name="UVMap")
    flat = []
    for uv in mb.uv:
        for q in uv:
            flat.extend(q)
    uvl.uv.foreach_set("vector", flat)
    ca = me.color_attributes.new(name="Col", type='FLOAT_COLOR', domain='CORNER')
    cols = []
    for f, c in zip(mb.f, mb.c):
        cols.extend(c * len(f))
    ca.data.foreach_set("color", cols)
    me.polygons.foreach_set("use_smooth", [True] * len(mb.f))
    me.update()
    # weld what is round (pipes and rods shade round), then keep every edge over 40 degrees sharp
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    vs = set()
    for i, s in enumerate(mb.s):
        if s:
            vs.update(bm.faces[i].verts)
    bmesh.ops.remove_doubles(bm, verts=list(vs), dist=0.0002)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(3.2) < 0.7
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(mb.name, me)
    bpy.context.scene.collection.objects.link(ob)
    hulls = []
    for i, (fr, u0, u1, d0, d1, z0, z1) in enumerate(mb.boxes):
        pts = [fr.P(a, c, e) for e in (z0, z1) for (a, c) in ((u0, d0), (u1, d0), (u1, d1), (u0, d1))]
        hm = bpy.data.meshes.new("UCX_%s_%02d" % (mb.name, i + 1))
        hm.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        hm.update()
        h = bpy.data.objects.new(hm.name, hm)
        bpy.context.scene.collection.objects.link(h)
        hulls.append(h)
    return ob, hulls


def export(obs, name):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    path = os.path.join(OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_triangles=True, use_tspace=False,
                             add_leaf_bones=False, bake_anim=False, colors_type='LINEAR', path_mode='AUTO')
    return os.path.getsize(path)


def build_shops(only=None):
    out = []
    for name, (base, at, units, seed) in HERO.items():
        if not only or name in only:
            out.append((shop_row(name, base, units, seed), base, at))
    names = list(S)
    used = {names[q["sign"]] for (_, _, units, _) in HERO.values() for q in units}     # the shared variants take the names the hero rows left
    for name, base, seed in VARIANTS:
        R = random.Random(seed)
        units = [random_unit(R, used) for _ in range(GEO[base][0])]
        if not only or name in only:
            out.append((shop_row(name, base, units, seed), base, None))
    for name, (make, at) in STREET.items():
        if not only or name in only:
            out.append((make(), "street", list(at)))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    args = [a for a in sys.argv[1:] if a.startswith("SM_Front_")] or None
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.context.scene.unit_settings.system, bpy.context.scene.unit_settings.scale_length = 'METRIC', 1.0
    kit_path = os.path.join(OUT, "TD_Fronts_Kit.json")
    kit = {}
    if args and os.path.exists(kit_path):
        with open(kit_path) as f:
            kit = json.load(f)
    todo = build_shops(args)
    if os.path.exists(os.path.join(HERE, "td_front_houses.py")):
        import td_front_houses as houses
        todo += houses.build(args)
    if os.path.exists(os.path.join(HERE, "td_front_blocks.py")):
        import td_front_blocks as blocks
        todo += blocks.build(args)
    if os.path.exists(os.path.join(HERE, "td_front_stop.py")):
        import td_front_stop as stop
        todo += stop.build(args)
    for mb, base, at in todo:
        ob, hulls = mesh_object(mb)
        size = export([ob] + hulls, mb.name)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        xs, ys, zs = zip(*[(v.co.x, v.co.y, v.co.z) for v in ob.data.vertices])
        h = hashlib.md5(repr([[tuple(round(c, 5) for c in v) for v in mb.v], mb.f, mb.m, mb.mats, [[tuple(round(c, 5) for c in q) for q in uv] for uv in mb.uv],
                              [tuple(round(c, 4) for c in q) for q in mb.c], [b[1:] for b in mb.boxes]]).encode()).hexdigest()
        kit[mb.name] = {"base": base, "at": at, "tris": tris, "hash": h, "slots": [m.name for m in ob.data.materials],
                        "min": [round(min(q), 2) for q in (xs, ys, zs)], "max": [round(max(q), 2) for q in (xs, ys, zs)]}
        print("[fronts]", mb.name, base, "tris", tris, "kB", size // 1024, kit[mb.name]["min"], kit[mb.name]["max"])
    with open(kit_path, "w") as f:
        json.dump(kit, f, indent=1, sort_keys=True)
    if os.environ.get("TD_FRONTS_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["TD_FRONTS_BLEND"])
    print("[fronts] done", len(kit))


if __name__ == "__main__" and not os.environ.get("TD_FRONTS_NO_RUN"):
    main()
