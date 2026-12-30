"""THE DROP - the furniture of Mr Okafor's shop and everything in it that the mission touches.

Furniture stands on its back edge: origin in the middle of the back, on the floor, front towards -Y. What the mission moves has its origin where the list in
README's words needs it (hinge, grip, middle of the floor under it); each function says so. COLS holds plain boxes for the physics that settles the goods.
"""
import math
import random

from mathutils import Matrix, Vector

import td_shop_cells as C
from td_shop_building import ss, water
from td_shop_lib import S, T, TAU, fbm, n3, rotx, roty, rotz

COLS = {}


# ------------------------------------------------------------------ shelving
def shelf(s, y_back, depth, z, w, strip, m="MS_MetalCream", side=-1, lip=0.010):
    """One steel shelf: tray with a turned-down front and its strip of tickets. side: which way its front looks (-1 is -Y)."""
    y = y_back + side * depth / 2
    s.gbox((0, y, z - 0.012), (w - 0.006, depth, 0.024), m, (6, 2, 1), 0.003, None, lambda p, u: p + Vector((0, 0, -0.0035 * (1 - u[0] ** 2) * (0.6 + 0.4 * u[1] * side))))
    f = y_back + side * (depth + 0.004)
    s.gbox((0, f, z - 0.008), (w - 0.004, 0.008, 0.042), m, (6, 1, 1), 0.002)
    s.print_((0, 0, 0), w - 0.02, 0.038, "MS_Signs", strip, mat=T(0, f + side * 0.0052, z - 0.009) @ (rotz(180) if side > 0 else rotz(0)) @ rotx(-6))
    for x in (-w / 2 + 0.012, w / 2 - 0.012):                                 # the brackets under it
        s.gbox((x, y_back + side * depth * 0.42, z - 0.045), (0.004, depth * 0.80, 0.055), m, (1, 2, 1), 0.001, None, lambda p, u: Vector((p.x, p.y, p.z + (0.020 if side * u[1] > 0.9 and u[2] < 0 else 0))))


def shelfwall(name="SM_Shop_ShelfWall", fallen=None):
    """A wall unit, 0.95 wide, 0.45 deep, 1.95 high. fallen: which of its shelves hangs from one bracket."""
    s = S(name, len(name))
    W, H, m = 0.95, 1.95, "MS_MetalCream"
    for x in (-W / 2 + 0.015, W / 2 - 0.015):
        s.box((x, -0.030, H / 2), (0.028, 0.055, H), m, 0.003, 1, grain=2)
        for i in range(24):                                                   # the slots in the uprights
            s.box((x, -0.0578, 0.18 + i * 0.075), (0.005, 0.0012, 0.026), "MS_Dark", 0.0, edge=False)
        s.box((x, -0.235, 0.050), (0.028, 0.43, 0.085), m, 0.003, 1)
        s.cyl((x, -0.40, 0.0), (x, -0.40, 0.012), 0.018, "MS_PlasticBlack", 10)
    for i in range(4):
        z0, z1 = 0.10 + 0.46 * i, 0.10 + 0.46 * (i + 1)
        s.gbox((0, -0.022, (z0 + z1) / 2), (W - 0.05, 0.010, z1 - z0 - 0.004), m, (5, 1, 3), 0.0015, None, lambda p, u: p + Vector((0, 0.002 * n3(p, 3.0, i), 0)))
    s.gbox((0, -0.448, 0.055), (W - 0.03, 0.006, 0.095), m, (6, 1, 1), 0.002)
    strips = "abcdab"
    cols = [(0, -0.022, H / 2, W, 0.044, H)] + [(q * (W / 2 - 0.007), -0.20, H / 2, 0.012, 0.36, H) for q in (-1, 1)]
    for i, (z, d) in enumerate(((0.125, 0.43), (0.52, 0.34), (0.88, 0.34), (1.23, 0.30), (1.58, 0.30))):
        if fallen == i:
            s.M = T(-W / 2, 0, z) @ roty(13.0) @ rotx(4.0) @ T(W / 2, 0, -z)
        shelf(s, -0.030, d, z, W, "strip_" + strips[(i + len(name)) % 4])
        s.M = Matrix.Identity(4)
        if fallen == i:
            X = T(-W / 2, 0, z) @ roty(13.0) @ rotx(4.0) @ T(W / 2, 0, -z)
            cols += [(0, -0.030 - d / 2, z - 0.012, W, d, 0.024, X), (0, -0.030 - d - 0.004, z - 0.004, W, 0.010, 0.040, X)]
            continue
        cols += [(0, -0.030 - d / 2, z - 0.012, W, d, 0.024), (0, -0.030 - d - 0.004, z - 0.004, W, 0.010, 0.040)]
    COLS[name] = cols
    s.rot = lambda p, n: 0.95 * ss(0.62, 0.02, p.z + 0.16 * n3(p, 3.3)) * (0.45 + 0.55 * ss(-0.35, 0.35, n3(p, 6.0, 3))) + 0.16 * max(0.0, n3(p, 2.2, 8.0))
    return s.done(ao=16, ao_dist=0.20)


def shelfwall_b():
    return shelfwall("SM_Shop_ShelfWall_B", 2)


def shelfisland():
    """The free-standing shelf: two bays, goods on both sides. Origin: the floor under its middle, long side along X. 2.40 x 0.70 x 1.45."""
    s = S("SM_Shop_ShelfIsland")
    L, H, m = 2.40, 1.45, "MS_MetalCream"
    cols = [(0, 0, H / 2, L, 0.030, H)]
    for x in (-L / 2 + 0.015, 0.0, L / 2 - 0.015):
        s.box((x, 0, H / 2), (0.030, 0.060, H), m, 0.003, 1, grain=2)
        s.box((x, 0, 0.050), (0.030, 0.66, 0.085), m, 0.003, 1, grain=1)
        cols += [(x, 0, 0.4, 0.014, 0.62, 0.8)] if x else []
        for y in (-0.29, 0.29):
            s.cyl((x, y, 0.0), (x, y, 0.012), 0.018, "MS_PlasticBlack", 10)
    for q in (-1, 1):
        for i in range(3):
            s.gbox((q * 0.6, 0, 0.32 + 0.44 * i), (1.16, 0.022, 0.436), m, (6, 1, 3), 0.0015, None, lambda p, u: p + Vector((0, 0.003 * n3(p, 2.5, i + q), 0)))
        for side in (-1, 1):
            for i, (z, d) in enumerate(((0.125, 0.30), (0.50, 0.25), (0.84, 0.25), (1.17, 0.22))):
                s.M = T(q * 0.6, 0, 0)
                shelf(s, side * 0.012, d, z, 1.17, "strip_" + "abcd"[(i + (q > 0) + 2 * (side > 0)) % 4], side=side)
                s.M = Matrix.Identity(4)
                cols += [(q * 0.6, side * (0.012 + d / 2), z - 0.012, 1.18, d, 0.024), (q * 0.6, side * (0.016 + d), z - 0.002, 1.18, 0.010, 0.044)]
            s.gbox((q * 0.6, side * 0.318, 0.055), (1.16, 0.006, 0.095), m, (6, 1, 1), 0.002)
    s.box((0, 0, H + 0.012), (L, 0.070, 0.026), m, 0.005, 2)
    s.print_((0, 0, 0), 0.17, 0.17, "MS_Signs", "star", mat=T(-1.217, 0.01, 1.26) @ rotz(-90) @ roty(7), thick=0.001)
    COLS["SM_Shop_ShelfIsland"] = cols
    s.rot = lambda p, n: 0.95 * ss(0.50, 0.02, p.z + 0.16 * n3(p, 3.3)) * (0.4 + 0.6 * ss(-0.35, 0.35, n3(p, 6.0, 3))) + 0.16 * max(0.0, n3(p, 2.2, 8.0))
    return s.done(ao=16, ao_dist=0.20)


# ------------------------------------------------------------------ the counter and what is round it
def counter():
    """Origin: the floor under its middle; the customer stands at -Y. 2.40 x 0.55 x 0.92."""
    s = S("SM_Shop_Counter")
    L, D, H, G = 2.40, 0.55, 0.92, "MS_PaintRed"
    s.box((0, 0.0, H - 0.017), (L + 0.05, D + 0.05, 0.034), "MS_WoodDark", 0.010, 3, grain=0)
    s.box((0, 0.0, H - 0.050), (L, D, 0.032), G, 0.004, grain=0)
    y = -D / 2 + 0.012
    n = 4
    w = L / n
    for i in range(n):                                                        # framed panels
        x = -L / 2 + w * (i + 0.5)
        s.box((x, y + 0.010, 0.50), (w - 0.10, 0.012, 0.62), G, 0.002, grain=2)
        s.box((x, y + 0.002, 0.50), (w - 0.20, 0.014, 0.50), G, 0.008, 2, grain=2)
    for i in range(n + 1):
        x = -L / 2 + w * i + (0.05 if i == 0 else -0.05 if i == n else 0)
        s.box((x, y, 0.47), (0.100, 0.026, 0.80), G, 0.005, 2, grain=2)
    s.box((0, y + 0.0015, 0.825), (L - 0.004, 0.024, 0.110), G, 0.005, 2, grain=0)
    s.box((0, y - 0.004, 0.085), (L + 0.012, 0.034, 0.170), G, 0.007, 2, grain=0)
    for q in (-1, 1):
        s.box((q * (L / 2 - 0.011), 0, 0.45), (0.022, D - 0.02, 0.88), G, 0.004, 1, grain=2)
    s.box((0, 0.06, 0.45), (L - 0.05, D - 0.16, 0.020), "MS_WoodPine", 0.003, grain=0)
    s.box((0, 0.06, 0.06), (L - 0.05, D - 0.12, 0.020), "MS_WoodPine", 0.003, grain=0)
    s.box((0.0, 0.0, 0.25), (0.020, D - 0.10, 0.40), "MS_WoodPine", 0.003, grain=2)
    s.gbox((0.40, -0.10, H + 0.0022), (0.30, 0.21, 0.0040), "MS_Rubber", (3, 2, 1), 0.001, {"+z": "mat"}, slots={"+z": "MS_Signs"}, mat=T(0.40, 0, 0) @ rotz(6) @ T(-0.40, 0, 0))
    for c, x, a in (("photo_a", 0.86, 4), ("photo_b", 1.02, -7), ("jar_mint", -0.92, 3)):      # taped to the panel behind the till, for him to see
        w_, h_ = C.size(c)
        s.print_((0, 0, 0), w_, h_, "MS_Signs", c, mat=T(x, 0.302, 0.80) @ rotz(180) @ roty(a) @ rotx(-2))
    COLS["SM_Shop_Counter"] = [(0, 0, H / 2, L + 0.05, D + 0.05, H)]
    s.rot = lambda p, n: 0.85 * ss(0.34, 0.0, p.z + 0.12 * n3(p, 4)) * ss(-1.3, 1.3, p.x)
    return s.done(ao=16, ao_dist=0.18)


def till():
    """An old cash register. Origin: under its middle; the keys look at him (-Y), the figures look both ways. Its drawer has run out."""
    s = S("SM_Shop_Till")
    M, m2 = "MS_Hammer", "MS_Chrome"
    W = 0.42
    s.gbox((0, 0.02, 0.060), (W, 0.42, 0.115), "MS_WoodDark", (3, 3, 1), 0.005, grain=0)
    s.gbox((0, -0.125, 0.062), (W - 0.05, 0.40, 0.080), "MS_WoodPine", (2, 2, 1), 0.003, skip=("+z",))      # the drawer
    s.gbox((0, -0.330, 0.062), (W - 0.02, 0.018, 0.098), "MS_WoodDark", (2, 1, 1), 0.004, grain=0)
    s.lathe([(0.0, 0.0), (0.012, 0.0), (0.014, 0.010), (0.010, 0.016), (0.0, 0.017)], "MS_Brass", 16, mat=T(0, -0.339, 0.062) @ rotx(90))
    for i in range(5):
        s.box((-0.14 + 0.07 * i, -0.20, 0.050), (0.004, 0.20, 0.050), "MS_WoodPine", 0.0)
    for i in range(9):                                                        # coins that ran forward
        x, y = -0.15 + 0.037 * i, -0.285 + 0.012 * ((i * 7) % 5)
        s.cyl((x, y, 0.030), (x + 0.002, y, 0.0325), 0.0125 if i % 3 else 0.010, "MS_Brass" if i % 2 else "MS_Steel", 14)
    w, si, rv = W - 0.024, s.slot(M), 0.45
    side = [(-0.185, 0.118), (-0.185, 0.150), (-0.174, 0.166), (0.040, 0.286), (0.060, 0.300), (0.092, 0.312), (0.098, 0.322), (0.102, 0.392), (0.112, 0.402), (0.262, 0.402), (0.272, 0.392), (0.274, 0.300), (0.250, 0.170), (0.240, 0.118)]      # its outline from the side: y, z
    cuts = [-w / 2, -w / 2 + 0.006, -w / 2 + 0.020, 0.0, w / 2 - 0.020, w / 2 - 0.006, w / 2]
    inset = [0.009, 0.0025, 0.0, 0.0, 0.0, 0.0025, 0.009]
    cy, cz = 0.05, 0.24
    rows = []
    for x, k in zip(cuts, inset):
        row = []
        for y, z in side:
            d = Vector((0, y - cy, z - cz)).normalized() * k
            row.append(s.bm.verts.new((x, y - d.y, z - d.z)))
        rows.append(row)
    n = len(side)
    for r in range(len(rows) - 1):
        for j in range(n):
            q = (j + 1) % n
            f = s.bm.faces.new((rows[r][j], rows[r + 1][j], rows[r + 1][q], rows[r][q]))
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - Vector((f.calc_center_median().x, cy, cz))) < 0:
                f.normal_flip()
            f.material_index, f.smooth = si, True
            for l in f.loops:
                l[s.uv].uv, l[s.col] = (l.vert.co.x, l.vert.co.y + l.vert.co.z), (1, 1.0 if r in (0, 5) else 0.0, rv, 1)
    for row, sg in ((rows[0], -1), (rows[-1], 1)):
        f = s.bm.faces.new(row)
        f.normal_update()
        if f.normal.x * sg < 0:
            f.normal_flip()
        f.material_index = si
        for l in f.loops:
            l[s.uv].uv, l[s.col] = (l.vert.co.y, l.vert.co.z), (1, 0.0, rv, 1)
    s.box((0, 0.028, 0.121), (w + 0.006, 0.434, 0.008), m2, 0.002)                                                       # a chromed foot, a band under the figures
    s.box((0, 0.186, 0.305), (w + 0.004, 0.176, 0.005), m2, 0.0015)
    for q, y, z in ((-1, 0.0985, 0.357), (1, 0.2745, 0.357)):
        s.gbox((0.03, y, z), (0.215, 0.006, 0.062), m2, (1, 1, 1), 0.0015, mat=T(0, y, z) @ rotx(-3 if q < 0 else 0) @ T(0, -y, -z))
        s.print_((0, 0, 0), 0.190, 0.048, "MS_SignsGloss", "total", mat=T(0.03, y + q * 0.0040, z) @ (rotx(-3) if q < 0 else rotz(180)))
    s.gbox((-0.135, 0.0985, 0.357), (0.090, 0.004, 0.040), "MS_Brass", (1, 1, 1), 0.0012)
    ang = math.degrees(math.atan2(0.286 - 0.166, 0.040 + 0.174))
    X = T(0, -0.067, 0.2275) @ rotx(ang)
    s.gbox((-0.02, 0, 0.000), (0.320, 0.168, 0.008), "MS_PlasticBlack", (1, 1, 1), 0.002, mat=X)
    rows = (("PlasticCream", 6), ("PlasticRed", 1), ("PlasticBlue", 1), ("PlasticGreen", 1))
    for r in range(4):
        c = 0
        for k, nk in rows:
            for _ in range(nk):
                x, y = -0.156 + 0.034 * c, 0.058 - 0.038 * r
                h = 0.011 if (r, c) != (1, 3) else 0.004
                s.cyl((x, y, 0.004), (x, y, 0.004 + h), 0.004, m2, 8, mat=X)
                s.gbox((x, y, 0.0085 + h), (0.026, 0.028, 0.009), "MS_" + k, (1, 1, 1), 0.0030, mat=X, seg=2)
                c += 1
    s.gbox((0.182, 0.0, 0.010), (0.030, 0.160, 0.016), m2, (1, 1, 1), 0.004, mat=X)
    s.tube([(w / 2 - 0.004, 0.06, 0.20), (w / 2 + 0.030, 0.06, 0.20), (w / 2 + 0.046, 0.05, 0.215), (w / 2 + 0.052, 0.00, 0.285), (w / 2 + 0.052, -0.012, 0.315)], 0.007, m2, 8)
    s.lathe([(0.0, -0.022), (0.012, -0.018), (0.015, 0.0), (0.012, 0.018), (0.0, 0.022)], "MS_WoodDark", 12, mat=T(w / 2 + 0.052, -0.016, 0.332))
    s.print_((0, 0, 0), 0.052, 0.120, "MS_Paper", "number", mat=T(-0.135, 0.112, 0.462) @ rotx(-10), n=(2, 6), curl=lambda u, v: 0.06 * (v - 0.2) ** 2 * (v > 0.2))
    s.print_((0, 0, 0), 0.065, 0.050, "MS_Signs", "note_4", mat=T(0.115, -0.1865, 0.135) @ rotx(-2) @ roty(4))
    return s.done(ao=18, ao_dist=0.12)


def tobacco():
    """The shut tobacco cabinet, against the wall over his work top. Origin: the wall under its middle at its foot. 1.10 x 0.26 x 1.02."""
    s = S("SM_Shop_Tobacco")
    m = "MS_MetalGrey"
    s.gbox((0, -0.120, 0.51), (1.10, 0.240, 1.02), m, (2, 1, 2), 0.005)
    for i in range(2):
        s.gbox((-0.272 + 0.544 * i, -0.250, 0.50), (0.532, 0.018, 0.93), m, (4, 1, 6), 0.004, None, lambda p, u: p + Vector((0, 0.003 * n3(p, 2.0, i), 0)))
        x = -0.036 + 0.072 * i
        s.box((x, -0.263, 0.50), (0.016, 0.010, 0.120), "MS_Steel", 0.003, 2)
    s.cyl((0.036, -0.260, 0.60), (0.036, -0.266, 0.60), 0.011, "MS_Brass", 14)
    s.gbox((0, -0.255, 0.985), (1.10, 0.030, 0.055), m, (3, 1, 1), 0.004)
    s.print_((0.272, -0.2605, 0.66), 0.36, 0.27, "MS_Signs", "tobacco", thick=0.001)
    s.box((0, -0.18, -0.28), (1.30, 0.36, 0.030), "MS_WoodPine", 0.005, 2, grain=0)
    for x in (-0.60, 0.60):
        s.box((x, -0.17, -0.62), (0.030, 0.33, 0.66), "MS_PaintCream", 0.003, grain=2)
    s.box((0, -0.17, -0.62), (1.18, 0.32, 0.020), "MS_WoodPine", 0.003, grain=0)
    return s.done(ao=14, ao_dist=0.16, ground=False)


def jarshelf():
    """Two boards with a rail for the sweet jars. Origin: the wall under the middle of the lower board, at its top. 1.20 wide, 0.17 deep, the upper 0.34 higher."""
    s = S("SM_Shop_JarShelf")
    cols = [(0, -0.004, 0.3, 1.2, 0.008, 0.9)]
    for z in (0.0, 0.34):
        s.box((0, -0.088, z - 0.012), (1.20, 0.170, 0.024), "MS_WoodDark", 0.004, 2, grain=0)
        s.cyl((-0.600, -0.166, z + 0.030), (0.600, -0.166, z + 0.030), 0.005, "MS_Brass", 8)
        for x in (-0.585, -0.2, 0.2, 0.585):
            s.cyl((x, -0.166, z), (x, -0.166, z + 0.030), 0.0045, "MS_Brass", 8)
        for x in (-0.45, 0.45):
            s.box((x, -0.008, z - 0.085), (0.028, 0.016, 0.130), "MS_Iron", 0.002)
            s.box((x, -0.075, z - 0.062), (0.020, 0.012, 0.190), "MS_Iron", 0.002, mat=T(x, -0.075, z - 0.062) @ rotx(62) @ T(-x, 0.075, -z + 0.062))
        cols += [(0, -0.088, z - 0.012, 1.20, 0.17, 0.024), (0, -0.168, z + 0.02, 1.2, 0.012, 0.04)]
    COLS["SM_Shop_JarShelf"] = cols
    return s.done(ao=14, ao_dist=0.12, ground=False)


SWEETS = {"Mint": ("mint", ("MS_SweetMint",), (0.0105, 0.0105, 0.0070)), "Cola": ("cola", ("MS_SweetCola",), (0.0095, 0.0095, 0.0095)), "Pear": ("pear", ("MS_SweetPink", "MS_SweetYellow"), (0.0120, 0.0090, 0.0078)),
          "Humbug": ("humbug", ("MS_SweetBlack", "MS_SweetMint"), (0.0125, 0.0100, 0.0090)), "Lemon": ("lemon", ("MS_SweetYellow",), (0.0140, 0.0092, 0.0090)), "Rhubarb": ("rhubarb", ("MS_SweetPink", "MS_SweetYellow"), (0.0100, 0.0100, 0.0100))}
JAR_R, JAR_H = 0.064, 0.232


def jar(kind):
    """What is in a sweet jar, its lid and its label. The glass is SM_Shop_JarGlass, at the same place. Origin: the middle of its foot."""
    def f():
        cell, slots, size = SWEETS[kind]
        s = S("SM_Shop_Jar_" + kind)
        rng = random.Random(len(kind) * 7 + ord(kind[0]))
        full = {"Mint": 0.80, "Cola": 0.52, "Pear": 0.70, "Humbug": 0.34, "Lemon": 0.62, "Rhubarb": 0.45}[kind] * 0.180
        R = JAR_R - 0.005
        s.turned([(0.0, 0.007, slots[0], None), (R * 0.72, 0.007, slots[0], None), (R * 0.80, 0.014, slots[0], None), (R * 0.80, full * 0.9, slots[0], None), (0.0, full * 0.86, slots[0], None)], 14)

        def sweet(p, m):
            X = T(*p) @ rotz(rng.uniform(0, 360)) @ rotx(rng.uniform(-70, 70)) @ roty(rng.uniform(-70, 70)) @ Matrix.Diagonal((*size, 1.0))
            s.turned([(0.0, -1.0, m, None), (0.68, -0.74, m, None), (1.0, 0.0, m, None), (0.68, 0.74, m, None), (0.0, 1.0, m, None)], 8, mat=X)
        r = max(size) * 0.92
        z, k = 0.007 + size[2], 0
        lean = 0.122                                                          # the heap lies level while the shop does not: it is higher at -X
        while z < full + lean * R + 0.01:
            n = int(TAU * (R - r) / (2.05 * r))
            for i in range(n):
                a = TAU * (i + 0.5 * (k % 2)) / n + rng.uniform(-0.05, 0.05)
                x, y = (R - r) * math.cos(a), (R - r) * math.sin(a)
                if z < full - lean * x * 1.6:
                    sweet((x, y, z + rng.uniform(-0.002, 0.002)), slots[(i + k) % len(slots)] if rng.random() < 0.8 else slots[0])
            z += r * 1.62
            k += 1
        for i in range(46):                                                   # the top of the heap
            a, q = i * 2.39996, (R - r) * math.sqrt((i + 0.5) / 46)
            x, y = q * math.cos(a), q * math.sin(a)
            sweet((x, y, full - lean * x * 1.6 + rng.uniform(-0.004, 0.004)), slots[i % len(slots)])
        z = JAR_H - 0.030
        s.turned([(0.0535, z, "MS_PlasticRed", None), (0.0535, z + 0.026, "MS_PlasticRed", None), (0.0505, z + 0.030, "MS_PlasticRed", None), (0.0, z + 0.030, "MS_PlasticRed", None)], 28)
        w, h = 0.090, 0.060
        u0, v0, u1, v1 = C.uv("jar_" + cell)
        R1 = JAR_R + 0.0006

        def lab(u, v):
            a = -math.pi / 2 + (u - 0.5) * w / R1
            return (R1 * math.cos(a), R1 * math.sin(a), 0.085 + (v - 0.5) * h)
        s.sheet(lab, 8, 1, "MS_Signs", 0.0004, u1 - u0, v1 - v0, uv0=(u0, v0))
        return s.done(ao=10, ao_dist=0.03, ground=False)
    return f


def jarglass():
    s = S("SM_Shop_JarGlass")
    R, H = JAR_R, JAR_H
    s.turned([(0.0, 0.003, "M_Shop_JarGlass", None), (R * 0.90, 0.001, "M_Shop_JarGlass", None), (R, 0.010, "M_Shop_JarGlass", None), (R, H - 0.062, "M_Shop_JarGlass", None), (R * 0.93, H - 0.044, "M_Shop_JarGlass", None), (0.051, H - 0.034, "M_Shop_JarGlass", None), (0.050, H - 0.006, "M_Shop_JarGlass", None)], 32)
    return s.done(ao=0)


def fridge():
    """The drinks fridge, still lit. Origin: the wall under its middle, front towards -Y. 0.80 x 0.64 x 1.95. Its door's pane is SM_Shop_FridgeGlass."""
    s = S("SM_Shop_Fridge")
    W, D, H, m = 0.80, 0.64, 1.95, "MS_MetalBlack"
    s.gbox((-W / 2 + 0.022, -D / 2 + 0.030, H / 2), (0.044, D - 0.060, H), m, (1, 4, 10), 0.004)
    s.gbox((W / 2 - 0.022, -D / 2 + 0.030, H / 2), (0.044, D - 0.060, H), m, (1, 4, 10), 0.004)
    s.gbox((0, -0.020, H / 2), (W - 0.08, 0.030, H), m, (4, 1, 8), 0.002)
    s.gbox((0, -D / 2 + 0.030, H - 0.020), (W - 0.08, D - 0.060, 0.040), m, (3, 3, 1), 0.002)
    s.gbox((0, -D / 2 + 0.030, 0.150), (W - 0.08, D - 0.060, 0.300), m, (3, 3, 1), 0.002)
    for i in range(9):                                                        # the grille over the compressor
        s.box((0, -D + 0.056, 0.055 + 0.024 * i), (W - 0.14, 0.008, 0.010), "MS_PlasticBlack", 0.002)
    s.gbox((0, -D + 0.030, H - 0.105), (W, 0.055, 0.210), m, (4, 1, 2), 0.006)
    s.print_((0, -D + 0.0015, H - 0.105), W - 0.05, 0.180, "M_Shop_FridgeSign", "fridge", thick=0.001)
    # the white liner
    z0, z1 = 0.305, H - 0.215
    zc, hh = (z0 + z1) / 2, z1 - z0
    lin = "MS_PlasticWhite"
    s.gbox((0, -0.040, zc), (W - 0.09, 0.006, hh), lin, (2, 1, 4), 0.001)
    for q in (-1, 1):
        s.gbox((q * (W / 2 - 0.048), -D / 2 + 0.010, zc), (0.006, D - 0.10, hh), lin, (1, 3, 6), 0.001)
    for z in (z0 + 0.002, z1 - 0.002):
        s.gbox((0, -D / 2 + 0.010, z), (W - 0.09, D - 0.10, 0.006), lin, (3, 3, 1), 0.001)
    s.cyl((W / 2 - 0.062, -D + 0.085, z0 + 0.06), (W / 2 - 0.062, -D + 0.085, z1 - 0.06), 0.0125, "M_Shop_FridgeTube", 12)
    s.gbox((W / 2 - 0.066, -D + 0.072, zc), (0.030, 0.006, hh - 0.05), lin, (1, 1, 2), 0.001)
    cols = [(0, -D / 2, 0.15, W, D, 0.31), (0, -0.02, H / 2, W, 0.05, H), (-W / 2 + 0.022, -D / 2, H / 2, 0.05, D, H), (W / 2 - 0.022, -D / 2, H / 2, 0.05, D, H), (0, -D + 0.045, H / 2, W, 0.03, H)]
    for i in range(4):                                                        # wire shelves
        z = z0 + 0.290 * (i + 1) - 0.02
        for k in range(23):
            x = -W / 2 + 0.065 + (W - 0.13) * k / 22
            s.cyl((x, -0.055, z), (x, -D + 0.110, z), 0.0018, "MS_PlasticWhite", 5, caps=False)
        for y in (-0.055, -D / 2 - 0.0, -D + 0.110):
            s.cyl((-W / 2 + 0.052, y, z - 0.003), (W / 2 - 0.052, y, z - 0.003), 0.0032, "MS_PlasticWhite", 6)
        s.box((0, -D + 0.106, z + 0.008), (W - 0.11, 0.004, 0.034), "MS_PlasticWhite", 0.001)
        cols += [(0, -D / 2 + 0.02, z - 0.004, W - 0.09, D - 0.14, 0.010), (0, -D + 0.106, z + 0.008, W - 0.1, 0.008, 0.036)]
    # the door
    y = -D + 0.026
    for x in (-W / 2 + 0.030, W / 2 - 0.030):
        s.box((x, y - 0.018, (0.29 + H - 0.215) / 2), (0.060, 0.034, H - 0.215 - 0.29), m, 0.005, 2, grain=2)
    for z in (0.32, H - 0.245):
        s.box((0, y - 0.018, z), (W - 0.12, 0.034, 0.060), m, 0.005, 2, grain=0)
    s.tube([(-W / 2 + 0.030, y - 0.034, 0.92), (-W / 2 + 0.030, y - 0.066, 0.935), (-W / 2 + 0.030, y - 0.070, 0.96), (-W / 2 + 0.030, y - 0.070, 1.24), (-W / 2 + 0.030, y - 0.066, 1.265), (-W / 2 + 0.030, y - 0.034, 1.28)], 0.009, "MS_Alu", 10)
    for q in (-1, 1):
        for yy in (-0.06, -D + 0.09):
            s.cyl((q * (W / 2 - 0.05), yy, -0.004), (q * (W / 2 - 0.05), yy, 0.016), 0.020, "MS_PlasticBlack", 12)
    COLS["SM_Shop_Fridge"] = cols
    s.rot = lambda p, n: 0.55 * ss(0.30, 0.0, p.z + 0.10 * n3(p, 5)) * (n.y < 0.5) + 0.10 * max(0.0, n3(p, 2.4, 8.0))
    return s.done(ao=16, ao_dist=0.18)


def fridgeglass():
    s = S("SM_Shop_FridgeGlass")
    W, D, H = 0.80, 0.64, 1.95
    s.gbox((0, -D + 0.010, (0.35 + H - 0.275) / 2), (W - 0.12, 0.006, H - 0.275 - 0.35), "M_Shop_PaneDirty", (1, 1, 1), 0.0, skip=("-x", "+x", "-z", "+z", "+y"))
    return s.done(ao=0)


# ------------------------------------------------------------------ on the walls
def noticeboard():
    """Cork, a frame, eight cards. Origin: the wall behind its middle, front towards -Y. 0.95 x 0.62."""
    s = S("SM_Shop_Noticeboard")
    W, H = 0.95, 0.62
    s.gbox((0, -0.008, 0), (W - 0.03, 0.012, H - 0.03), "MS_Cork", (4, 1, 3), 0.001)
    for z in (-H / 2 + 0.014, H / 2 - 0.014):
        s.box((0, -0.012, z), (W, 0.022, 0.030), "MS_WoodPine", 0.004, 2, grain=0)
    for x in (-W / 2 + 0.014, W / 2 - 0.014):
        s.box((x, -0.012, 0), (0.030, 0.022, H - 0.055), "MS_WoodPine", 0.004, 2, grain=2)
    rng = random.Random(4)
    at = ((-0.33, 0.17), (-0.10, 0.19), (0.13, 0.16), (0.34, 0.18), (-0.31, -0.02), (-0.06, -0.01), (0.20, -0.05), (-0.17, -0.19))
    for i, (x, z) in enumerate(at):
        a = rng.uniform(-4, 4) + 5.0                                          # one pin each: they hang plumb, and the shop does not
        s.print_((0, 0, -0.036), 0.127, 0.076, "MS_Signs", "note_%d" % i, mat=T(x, -0.0155, z + 0.036) @ roty(a), n=(4, 3), curl=lambda u, v, k=i: 0.002 + 0.016 * (1 - v) ** 2 * (0.4 + 0.6 * abs(u - 0.5 + 0.1 * (k % 3))))
        s.lathe([(0.0, 0.0), (0.0025, 0.0), (0.003, 0.006), (0.0052, 0.008), (0.0052, 0.012), (0.0, 0.013)], ("MS_PlasticRed", "MS_PlasticBlue", "MS_PlasticGreen")[i % 3], 10, mat=T(x, -0.017, z + 0.034) @ rotx(90))
    for c, x, z in (("card_0", 0.36, -0.17),):
        s.print_((0, 0, -0.06), 0.09, 0.127, "MS_Signs", c, mat=T(x, -0.0155, z + 0.06) @ roty(8), n=(3, 3), curl=lambda u, v: 0.002 + 0.010 * (1 - v))
    return s.done(ao=12, ao_dist=0.04, ground=False)


def calendar():
    """Origin: its nail. It hangs plumb: the layout turns it."""
    s = S("SM_Shop_Calendar")
    s.cyl((0, 0.0, 0.0), (0, -0.018, 0.003), 0.0016, "MS_Iron", 6)
    s.print_((0, 0, 0), 0.30, 0.42, "MS_Signs", "calendar", mat=T(0, -0.008, -0.222), n=(6, 10), curl=lambda u, v: 0.004 + 0.018 * (1 - v) ** 3 + 0.010 * (1 - v) * abs(u - 0.4))
    for i in range(5):
        s.print_((0, 0, 0), 0.298, 0.215, "MS_Paper", "number", mat=T(0, -0.0060 + 0.0009 * i, -0.327 - 0.001 * i), n=(4, 6), curl=lambda u, v, k=i: 0.003 + (0.016 - 0.002 * k) * (1 - v) ** 3)
    return s.done(ao=10, ao_dist=0.05, ground=False)


def clock():
    """Stopped at fourteen minutes past two. Origin: the wall behind its middle, face towards -Y."""
    s = S("SM_Shop_Clock")
    X = rotx(90)
    s.lathe([(0.0, 0.0), (0.152, 0.0), (0.158, 0.006), (0.160, 0.020), (0.156, 0.034), (0.146, 0.038), (0.140, 0.032), (0.139, 0.022)], "MS_PlasticBrown", 40, mat=X)
    s.turned([(0.140, 0.0225, "MS_Signs", ("disc", "clock")), (0.0, 0.0225, "MS_Signs", None)], 40, mat=X)
    for a, L, w, z in ((360 * (2 + 14 / 60) / 12, 0.074, 0.0070, 0.0262), (360 * 14 / 60, 0.112, 0.0048, 0.0288), (360 * 37 / 60, 0.118, 0.0016, 0.0308)):
        s.box((0, 0, L / 2 - 0.012), (w, 0.0012, L + 0.024), "MS_PlasticBlack" if w > 0.002 else "MS_PlasticRed", 0.0004, mat=T(0, -z, 0) @ roty(a), taper=0.55)
    s.cyl((0, -0.024, 0), (0, -0.0325, 0), 0.006, "MS_PlasticBlack", 14)
    s.lathe([(0.1405, 0.034), (0.100, 0.0385), (0.050, 0.0405), (0.0, 0.041)], "M_Shop_JarGlass", 32, mat=X)
    return s.done(ao=12, ao_dist=0.04, ground=False)


def backdoor():
    """The door to the stairs, shut, in its frame. Origin: the wall under its middle, front towards -Y. 0.76 x 1.98 without the frame."""
    s = S("SM_Shop_BackDoor")
    G = "MS_PaintBrown"
    W, H = 0.76, 1.98
    for x in (-W / 2 + 0.050, W / 2 - 0.050):
        s.box((x, -0.012, H / 2 + 0.005), (0.100, 0.036, H - 0.01), G, 0.004, 2, grain=2)
    for z, h in ((0.12, 0.23), (0.93, 0.16), (H - 0.06, 0.11)):
        s.box((0, -0.012, z), (W - 0.20, 0.035, h), G, 0.004, 2, grain=0)
    s.box((0, -0.0115, 1.45), (0.090, 0.032, 0.90), G, 0.004, 2, grain=2)
    s.box((0, -0.0115, 0.54), (0.090, 0.032, 0.64), G, 0.004, 2, grain=2)
    for x in (-0.165, 0.165):
        for z, h in ((0.54, 0.64), (1.45, 0.90)):
            s.box((x, -0.004, z), (0.245, 0.016, h), G, 0.002, grain=2)
            s.box((x, -0.010, z), (0.165, 0.020, h - 0.10), G, 0.009, 2, grain=2)
    for x in (-W / 2 - 0.042, W / 2 + 0.042):
        s.box((x, -0.018, 1.02), (0.080, 0.046, 2.06), G, 0.006, 2, grain=2)
    s.box((0, -0.0195, H + 0.054), (W + 0.176, 0.051, 0.088), G, 0.006, 2, grain=0)
    s.cyl((W / 2 - 0.055, -0.030, 0.98), (W / 2 - 0.055, -0.052, 0.98), 0.010, "MS_Brass", 12)
    s.lathe([(0.0, 0.0), (0.012, 0.0), (0.024, 0.010), (0.028, 0.022), (0.024, 0.036), (0.010, 0.043), (0.0, 0.044)], "MS_Brass", 20, mat=T(W / 2 - 0.055, -0.046, 0.98) @ rotx(90))
    s.box((W / 2 - 0.055, -0.0305, 0.945), (0.046, 0.004, 0.17), "MS_Brass", 0.001)
    for x in (-0.20, 0.0, 0.20):                                              # hooks
        s.box((x, -0.032, 1.735), (0.024, 0.006, 0.050), "MS_Iron", 0.002)
        s.tube([(x, -0.034, 1.735), (x, -0.070, 1.725), (x, -0.082, 1.745), (x, -0.080, 1.765)], 0.0042, "MS_Iron", 8)
    s.box((0, -0.0300, 1.735), (0.56, 0.012, 0.075), G, 0.004, 2, grain=0)
    return s.done(ao=16, ao_dist=0.12)


def coats():
    """An overcoat, an anorak and an apron on the three hooks of the back door, hanging plumb. Origin as the door's."""
    s = S("SM_Shop_Coats")

    def coat(x0, m, w, L, seed, sleeves=True, z0=1.70, back=0.085):
        rng = random.Random(seed)
        ph = [rng.uniform(0, 6.28) for _ in range(4)]

        def fn(u, v):
            t = 1 - v                                                         # 0 at the collar, 1 at the hem
            a = (u - 0.5) * 2
            half = (0.060 + (w / 2 - 0.060) * min(1.0, (t / 0.20)) ** 0.6) * (1 + 0.10 * t)
            fold = (0.010 + 0.026 * t) * (math.sin(a * 7.5 + ph[0] + t * 1.2) + 0.55 * math.sin(a * 15 + ph[1] - t * 2.0))
            deep = back * (1 - 0.86 * abs(a) ** 2.4) * (0.55 + 0.45 * min(1, t / 0.15)) * (1 + 0.2 * t)
            z = z0 + 0.045 * (1 - abs(a)) ** 2 * (t < 0.01) - L * t - 0.030 * a * a * (1 - t) + 0.006 * math.sin(a * 9 + ph[2]) * t
            y = -0.045 - deep - fold - 0.123 * L * t
            return (x0 + a * half + 0.012 * math.sin(t * 5 + ph[3]), min(y, -0.040), z)
        s.sheet(fn, 26, 22, m, 0.006, w * 1.5, L)
        s.sheet(lambda u, v: (x0 + (u - 0.5) * 0.17, -0.060 - 0.030 * math.sin(u * math.pi) - 0.028 * v, z0 + 0.050 - 0.075 * v + 0.012 * math.cos((u - 0.5) * 6)), 10, 4, m, 0.007, 0.2, 0.08)
        if sleeves:
            for q in (-1, 1):
                pts = []
                for i in range(9):
                    t = i / 8
                    zz = z0 - 0.11 - 0.62 * t
                    pts.append((x0 + q * (w / 2 * 0.80 + 0.035 * math.sin(t * 2.4) + 0.010), -0.085 - 0.022 * math.sin(t * 3 + q) - 0.123 * (z0 - zz), zz))
                s.tube(pts, 0.052, m, 12, taper=lambda t: 1.0 - 0.22 * t)
    coat(-0.20, "MS_ClothTweed", 0.44, 1.02, 3)
    coat(0.02, "MS_ClothNavy", 0.42, 0.80, 8, back=0.13)
    coat(0.21, "MS_PlasticWhite" if False else "MS_ClothApron", 0.30, 0.86, 12, sleeves=False, back=0.05)
    return s.done(ao=20, ao_dist=0.18, ground=False)


def tube_fitting(s, lit, L=1.24):
    s.gbox((0, 0, -0.022), (L, 0.062, 0.044), "MS_MetalWhite", (6, 1, 1), 0.006, seg=2)
    for q in (-1, 1):
        s.box((q * (L / 2 - 0.018), 0, -0.058), (0.030, 0.040, 0.050), "MS_PlasticWhite", 0.004, 2)
        s.cyl((q * (L / 2 - 0.034), 0, -0.068), (q * (L / 2 - 0.058), 0, -0.068), 0.0132, "MS_Alu", 14)
    s.cyl((-L / 2 + 0.058, 0, -0.068), (L / 2 - 0.058, 0, -0.068), 0.0128, "M_Shop_Tube" if lit else "M_Shop_TubeDead", 14)


def tubelit():
    """The ceiling light that still burns, along X. Origin: the ceiling over its middle."""
    s = S("SM_Shop_TubeLit")
    tube_fitting(s, True)
    s.rot = lambda p, n: 0.25 * max(0.0, n3(p, 5.0)) + 0.10
    return s.done(ao=10, ao_dist=0.05, ground=False)


def tubedead():
    """The other one: a screw at one end still holds, the other end hangs by its wire. Origin: the end that holds, on the ceiling; it falls away towards -X."""
    s = S("SM_Shop_TubeDead")
    s.M = T(0, 0, -0.012) @ roty(-27) @ T(-0.60, 0, 0.0) @ rotx(9)
    tube_fitting(s, False)
    s.M = Matrix.Identity(4)
    a = Vector((-1.115, 0.004, -0.600))
    s.tube([(-0.86, 0.03, 0.0), (-0.90, 0.028, -0.10), (-1.02, 0.020, -0.24), (-1.10, 0.012, -0.40), (-1.13, 0.008, -0.53), tuple(a)], 0.0040, "MS_Cable", 7)
    s.tube([tuple(a), (-1.16, 0.0, -0.66), (-1.17, -0.01, -0.74), (-1.155, -0.012, -0.80)], 0.0015, "MS_Copper", 5)
    s.tube([tuple(a), (-1.14, 0.012, -0.68), (-1.13, 0.020, -0.77)], 0.0015, "MS_Copper", 5)
    return s.done(ao=10, ao_dist=0.05, ground=False)


def rounded(pts, n):
    """A turned outline with n points for each of its own, on a smooth curve through them."""
    q, out = [pts[0]] + list(pts) + [pts[-1]], []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(n):
            t = i / n
            out.append(tuple(max(0.0, x) if k == 0 else x for k, x in enumerate(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1))))
    return out + [tuple(pts[-1])]


def bulb():
    """The cellar's bulb on its flex. Origin: the rose on the joist; it hangs along -Z."""
    s = S("SM_Shop_Bulb")
    s.lathe([(0.0, 0.0), (0.040, 0.0), (0.038, -0.012), (0.018, -0.026), (0.006, -0.030), (0.0, -0.030)], "MS_PlasticBrown", 20)
    s.tube([(0, 0, -0.028), (0.002, 0.001, -0.15), (-0.001, 0.0, -0.32), (0, 0, -0.47)], 0.0036, "MS_CableBrown", 7)
    s.lathe([(0.0, -0.462), (0.012, -0.464), (0.019, -0.474), (0.019, -0.500), (0.0215, -0.503), (0.0215, -0.512), (0.017, -0.516), (0.0, -0.516)], "MS_PlasticBrown", 18)
    s.lathe(rounded([(0.0125, -0.513), (0.0135, -0.530), (0.019, -0.545), (0.0275, -0.565), (0.0300, -0.583), (0.0265, -0.602), (0.015, -0.6145), (0.0, -0.6175)], 4), "M_Shop_Bulb", 32)
    return s.done(ao=0)


# ------------------------------------------------------------------ the freezer
FZ = dict(x=0.70, y=1.30, body=0.820, wall=0.060)


def freezer():
    """The chest freezer without its lid. Origin: the floor under its middle; its long side along Y, the lid's hinges along its +X edge. 0.70 x 1.30, 0.82 high (0.88 with the lid)."""
    s = S("SM_Shop_Freezer")
    X, Y, H, w = FZ["x"], FZ["y"], FZ["body"], FZ["wall"]
    m = "MS_MetalWhite"

    def dentf(p, u):
        q = p.copy()
        for (cy, cz, r, d) in ((-0.30, 0.42, 0.16, 0.012), (0.42, 0.20, 0.10, 0.009)):
            if p.x < -X / 2 + 0.03:
                q.x += d * math.exp(-((p.y - cy) ** 2 + (p.z + H / 2 - cz) ** 2) / r ** 2)
        return q
    z0 = 0.030
    s.gbox((0, 0, (H + z0) / 2), (X, Y, H - z0), m, (6, 12, 8), 0.034, None, dentf, seg=3, skip=("+z",))
    # the rim, the inner walls grown over with ice
    for q in (-1, 1):
        s.box((q * (X / 2 - w / 2 - 0.004), 0, H - 0.006), (w - 0.014, Y - 0.05, 0.016), "MS_PlasticWhite", 0.004, 2, grain=1)
        s.box((0, q * (Y / 2 - w / 2 - 0.004), H - 0.006), (X - 2 * w + 0.02, w - 0.014, 0.016), "MS_PlasticWhite", 0.004, 2, grain=0)

    def ice(p, u):
        q = p.copy()
        g = 0.014 + 0.016 * max(0.0, fbm(p, 7.0, 2.0) + 0.35) + 0.010 * ss(-0.3, 0.5, u[2]) * (0.6 + 0.4 * n3(p, 13.0, 4.0))
        side = max(range(2), key=lambda a: abs(u[a]))
        if u[2] < 0.97 and abs(u[side]) > 0.9:
            q[side] -= math.copysign(g, u[side])
        if u[2] < -0.9:
            q.z += 0.010 + 0.012 * fbm(p, 6.0, 5.0)
        return q
    xi, yi, zi0, zi1 = X - 2 * w, Y - 2 * w, 0.140, H - 0.004
    before = set(s.bm.faces)
    s.gbox((0, 0, (zi0 + zi1) / 2), (xi, yi, zi1 - zi0), "MS_Frost", (12, 24, 14), 0.0, None, ice, skip=("+z",))
    for f in set(s.bm.faces) - before:
        f.normal_flip()
    for q in (-1, 1):                                                         # feet, grille, plate, handles, print
        for yy in (-1, 1):
            s.cyl((q * (X / 2 - 0.05), yy * (Y / 2 - 0.08), 0.0), (q * (X / 2 - 0.05), yy * (Y / 2 - 0.08), 0.034), 0.021, "MS_PlasticBlack", 12)
    for i in range(8):
        s.box((-X / 2 - 0.0005, -Y / 2 + 0.20, 0.085 + 0.021 * i), (0.006, 0.25, 0.010), "MS_PlasticBlack", 0.002)
    s.print_((0, 0, 0), 0.60, 0.16, "MS_Signs", "freezer", mat=T(-X / 2 - 0.0012, 0.10, 0.655) @ rotz(-90) @ roty(-1.2))
    s.print_((0, 0, 0), 0.12, 0.12, "MS_Signs", "star", mat=T(-X / 2 - 0.0012, -0.44, 0.60) @ rotz(-90) @ roty(9))
    s.cyl((-X / 2 - 0.001, 0.52, 0.12), (-X / 2 - 0.012, 0.52, 0.12), 0.016, "MS_PlasticBlack", 14)
    s.cyl((-X / 2 - 0.001, 0.46, 0.12), (-X / 2 - 0.004, 0.46, 0.12), 0.006, "MS_PlasticGreen", 10)
    s.tube([(X / 2 - 0.02, -0.50, 0.10), (X / 2 + 0.03, -0.52, 0.06), (X / 2 + 0.10, -0.60, 0.010), (X / 2 + 0.24, -0.66, 0.006), (X / 2 + 0.34, -0.60, 0.006)], 0.0045, "MS_Cable", 7)
    s.rot = lambda p, n: (0.92 * ss(0.17, 0.0, p.z + 0.07 * n3(p, 6)) + 0.14 * max(0.0, n3(p, 3.0, 8.0)) + 0.5 * ss(0.03, 0.0, abs(p.z - H + 0.05)) * max(0, n3(p, 9))) if abs(p.x) > X / 2 - 0.045 or abs(p.y) > Y / 2 - 0.045 else 0.0
    COLS["SM_Shop_Freezer"] = [(0, 0, 0.44, X, Y, 0.88)]
    return s.done(ao=16, ao_dist=0.14)


def freezerlid():
    """The lid. Origin: the middle of its hinge line (the freezer's +X edge, 0.82 up); closed it lies towards -X. Opening turns it about Y."""
    s = S("SM_Shop_FreezerLid")
    X, Y = FZ["x"], FZ["y"]
    s.gbox((-X / 2, 0, 0.032), (X + 0.012, Y + 0.012, 0.056), "MS_MetalWhite", (6, 10, 1), 0.020, None, lambda p, u: p + Vector((0, 0, 0.004 * (1 - u[0] ** 2) * (1 - u[1] ** 2) * (u[2] > 0) - 0.006 * math.exp(-((p.x + 0.05) ** 2 + (p.y - 0.25) ** 2) / 0.012) * (u[2] > 0))), seg=3)
    s.gbox((-X / 2, 0, 0.000), (X - 0.15, Y - 0.15, 0.020), "MS_PlasticWhite", (3, 5, 1), 0.006, seg=2)
    s.tube([(-0.065, -Y / 2 + 0.065, 0.002), (-X + 0.065, -Y / 2 + 0.065, 0.002), (-X + 0.065, Y / 2 - 0.065, 0.002), (-0.065, Y / 2 - 0.065, 0.002)], 0.007, "MS_Rubber", 6, closed=True)
    s.box((-X - 0.008, 0, 0.030), (0.022, 0.34, 0.026), "MS_PlasticBlack", 0.008, 3, grain=1)
    for y in (-0.42, 0.42):
        s.box((0.006, y, 0.012), (0.020, 0.075, 0.050), "MS_Steel", 0.003, 2)
        s.cyl((0.010, y - 0.040, 0.0), (0.010, y + 0.040, 0.0), 0.007, "MS_Steel", 10)
    for x, y, a in ((-0.42, -0.31, 14), (-0.25, 0.36, -20)):                 # a paper and a mug ring's neighbour
        s.gbox((x, y, 0.0660), (0.127, 0.076, 0.0006), "MS_Signs", (2, 2, 1), 0.0, {"+z": "note_4" if a > 0 else "number"}, mat=T(x, y, 0) @ rotz(a) @ T(-x, -y, 0))
    s.rot = lambda p, n: 0.45 * ss(0.05, 0.0, min(X + 0.006 + p.x, 0.65 - abs(p.y))) * max(0.0, 0.4 + n3(p, 7.0)) + 0.12 * max(0.0, n3(p, 3.0, 8.0))
    return s.done(ao=12, ao_dist=0.05, ground=False)


FZ0 = 0.172                                                                   # the ice on the freezer's floor


def frozen_peas():
    """Fourteen bags of peas. Origin: the freezer's. It is taken out as a whole."""
    s = S("SM_Shop_Frozen_Peas")
    for L in range(7):
        for i, x in enumerate((-0.135, 0.140)):
            if L == 6 and i:
                continue
            k = L * 2 + i
            s.bag(0.262, 0.270, 0.066, "MS_FrozenFilm", "peas", 9, 10, 0.012, 3.0 + k, wrinkle=0.006, slump=0.10 * math.sin(k),
                  mat=T(x + 0.012 * math.sin(k * 2.1), -0.425 + 0.010 * math.sin(k * 1.3), FZ0 + 0.032 + 0.070 * L) @ rotx(4 * math.sin(k * 1.7)) @ roty(3.5 * math.sin(k * 2.9)) @ rotz(90 + 7 * math.sin(k * 3.3)))
    return s.done(ao=16, ao_dist=0.08, ground=False)


def frozen_fish():
    """Fifty-odd boxes of fish fingers. Origin: the freezer's."""
    s = S("SM_Shop_Frozen_Fish")
    rng = random.Random(6)
    for L in range(10):
        for r in range(3):
            for c in range(2):
                if L == 9 and (r, c) in ((0, 0), (2, 1), (1, 0)):
                    continue
                s.gbox((0, 0, 0), (0.183, 0.130, 0.0495), "MS_FrozenPrint", (1, 1, 1), 0.0012, {"+z": "fingers", "-z": "fingers", "-y": "fingers_side", "+y": "fingers_side"}, slots={"-x": "MS_CardWhite", "+x": "MS_CardWhite"},
                       mat=T(-0.189 + 0.189 * r + rng.uniform(-0.003, 0.003), -0.196 + 0.136 * c + rng.uniform(-0.003, 0.003), FZ0 + 0.026 + 0.0505 * L) @ rotz(rng.uniform(-1.4, 1.4) + (rng.uniform(-9, 9) if L == 9 else 0) + (180 if r % 2 else 0)))
    return s.done(ao=16, ao_dist=0.08, ground=False)


def frozen_ice():
    """Thirty-odd tubs of ice cream. Origin: the freezer's."""
    s = S("SM_Shop_Frozen_Ice")
    rng = random.Random(9)
    for L in range(5):
        for r in range(3):
            for c in range(2):
                if L == 4 and (r, c) in ((1, 1), (0, 0)):
                    continue
                X = T(-0.189 + 0.189 * r + rng.uniform(-0.003, 0.003), 0.095 + 0.137 * c + rng.uniform(-0.003, 0.003), FZ0 + 0.0995 * L) @ rotz(rng.uniform(-1.5, 1.5) + (180 if (r + L) % 2 else 0))
                s.gbox((0, 0, 0.042), (0.180, 0.128, 0.084), "MS_FrozenPrint", (1, 1, 1), 0.010, {"-y": "iceside", "+y": "iceside"}, lambda p, u: Vector((p.x * (1 - 0.05 * (1 - u[2]) / 2), p.y * (1 - 0.07 * (1 - u[2]) / 2), p.z)), slots={"-x": "MS_FrozenCream", "+x": "MS_FrozenCream", "-z": "MS_FrozenCream", "+z": "MS_FrozenCream"}, mat=X, seg=2)
                s.gbox((0, 0, 0.0900), (0.187, 0.135, 0.0145), "MS_FrozenCream", (1, 1, 1), 0.004, {"+z": "icelid"}, slots={"+z": "MS_FrozenPrint"}, mat=X, seg=2)
    return s.done(ao=16, ao_dist=0.08, ground=False)


def frozen_lamb():
    """Seven joints of lamb in film, each with the butcher's label. Origin: the freezer's."""
    s = S("SM_Shop_Frozen_Lamb")
    rng = random.Random(4)
    for k in range(7):
        L, i = divmod(k, 2)
        x, y, z = (-0.140 if i == 0 else 0.135) * (1 if L < 3 else 0.3), 0.452 + rng.uniform(-0.01, 0.01), FZ0 + 0.066 + 0.128 * L
        X = T(x, y, z) @ rotz(rng.uniform(-14, 14)) @ rotx(rng.uniform(-6, 6))

        def f(p, u, k=k):
            t = 1 - 0.28 * (0.5 + 0.5 * u[0]) + 0.10 * math.sin(k * 2.2 + u[0] * 3)
            return Vector((p.x, p.y * t, p.z * t)) + Vector((0, 0.010 * n3(p, 13, k), 0.012 * n3(p, 11, k + 3)))
        s.gbox((0, 0, 0), (0.262, 0.215, 0.128), "MS_FrozenMeat", (8, 6, 3), 0.052, None, f, mat=X, seg=3)
        for q in (-1, 1):                                                     # the film gathered at its ends
            s.gbox((q * 0.142, 0, 0.0), (0.050, 0.060, 0.016), "MS_FrostFilm", (3, 5, 1), 0.004, None, lambda p, u: p + Vector((0, 0, 0.010 * math.sin(p.y * 160 + k))), mat=X)
        s.gbox((0.0, 0.0, 0.0655), (0.100, 0.070, 0.0008), "MS_FrozenPrint", (3, 2, 1), 0.0, {"+z": "lamb"}, lambda p, u, k=k: p + Vector((0, 0, 0.012 * n3(p, 11, k + 3) - 0.010 * u[0] ** 2 - 0.012 * u[1] ** 2)), mat=X @ rotz(rng.uniform(-25, 25)))
    return s.done(ao=16, ao_dist=0.08, ground=False)


# ------------------------------------------------------------------ the cellar's things
def crate():
    """A milk crate, 0.36 x 0.36, 0.33 high. Origin: the middle of its foot."""
    s = S("SM_Shop_Crate")
    A, H, m = 0.36, 0.33, "MS_CrateBlue"
    h = A / 2
    for q in range(4):
        s.M = rotz(90 * q)
        y = -h + 0.006
        for z, t in ((0.012, 0.024), (0.105, 0.014), (0.200, 0.014), (H - 0.030, 0.060)):
            s.box((0, y, z), (A - 0.03, 0.012, t), m, 0.0025, 1)
        for i in range(9):
            x = -h + 0.045 + (A - 0.09) * i / 8
            s.box((x, y + 0.001, 0.145), (0.010, 0.008, 0.27), m, 0.0)
        s.box((-h + 0.013, -h + 0.013, H / 2), (0.026, 0.026, H), m, 0.007, 2)
        s.box((0, y - 0.004, H - 0.006), (A + 0.004, 0.020, 0.012), m, 0.004, 1)
        if q in (0, 2):
            s.print_((0, 0, 0), 0.215, 0.050, "MS_Signs", "dairy", mat=T(0, y - 0.0068, H - 0.032))
    s.M = Matrix.Identity(4)
    for i in range(7):
        for a in (0, 90):
            s.box((-h + 0.03 + (A - 0.06) * i / 6, 0, 0.010), (0.009, A - 0.02, 0.012), m, 0.0, mat=rotz(a))
    return s.done(ao=16, ao_dist=0.10)


def handset():
    """The receiver. Origin: where a hand holds it. It lies along X, the ear end at +X, its two cups towards -Z."""
    s = S("SM_Shop_Handset")
    m = "MS_PlasticCream"
    N = 13

    def grip(i):
        t = 2 * i / (N - 1) - 1
        return (0.088 * t, 0, 0.012 * (1 - t * t) - 0.004)
    s.tube([grip(i) for i in range(N)], 0.0148, m, 14, taper=lambda t: 1.0 + 0.16 * abs(2 * t - 1) ** 3)
    for q in (-1, 1):
        X = T(q * 0.092, 0, -0.006) @ roty(-q * 12)
        s.lathe([(0.0, 0.018), (0.014, 0.017), (0.024, 0.010), (0.0285, -0.004), (0.0300, -0.018), (0.0300, -0.024), (0.0285, -0.0275), (0.0240, -0.0265), (0.0, -0.0240)], m, 26, mat=X)
        for r, n in ((0.0, 1), (0.007, 6), (0.014, 12)):
            for i in range(n):
                a = TAU * i / n
                s.cyl((r * math.cos(a), r * math.sin(a), -0.0235), (r * math.cos(a), r * math.sin(a), -0.0262), 0.0015, "MS_Dark", 6, mat=X)
    s.cyl((-0.103, 0, 0.004), (-0.116, 0, 0.000), 0.0052, m, 10)
    return s.done(ao=14, ao_dist=0.04, ground=False)


PHONE_AT = (6.72, -1.90, -1.12)                                               # the wall telephone's back plate, middle (frame)
HANDSET_AT = (6.712, -1.835, -1.905)                                          # where the receiver hangs, its ear end down


def wallphone():
    """The cream telephone on the cellar's wall. Origin: the wall behind its middle, face towards -Y."""
    s = S("SM_Shop_WallPhone")
    m = "MS_PlasticCream"
    s.gbox((0, -0.035, 0), (0.190, 0.070, 0.235), m, (4, 2, 4), 0.020, None, lambda p, u: Vector((p.x * (1 - 0.05 * u[2]), p.y * (1 - 0.10 * u[2]), p.z)), seg=3)
    X = T(0, -0.0665, -0.018) @ rotx(90)
    s.lathe([(0.0, 0.0), (0.060, 0.0), (0.060, 0.006), (0.056, 0.010), (0.0, 0.010)], "MS_PlasticBlack", 32, mat=X)
    s.turned([(0.0550, 0.0105, "MS_SignsGloss", ("disc", "dial")), (0.0, 0.0105, "MS_SignsGloss", None)], 32, mat=X)
    s.tube([(0.050 * math.cos(math.radians(-38)), 0.050 * math.sin(math.radians(-38)), 0.011), (0.044 * math.cos(math.radians(-38)), 0.044 * math.sin(math.radians(-38)), 0.018), (0.034 * math.cos(math.radians(-38)), 0.034 * math.sin(math.radians(-38)), 0.018)], 0.0018, "MS_Chrome", 6, mat=X)
    for x in (-0.055, 0.055):                                                 # the cradle, empty
        s.box((x, -0.085, 0.108), (0.026, 0.046, 0.014), m, 0.005, 2)
        s.box((x, -0.106, 0.118), (0.026, 0.010, 0.030), m, 0.004, 2)
    s.box((0, -0.074, 0.100), (0.050, 0.010, 0.010), "MS_Chrome", 0.002)
    s.print_((0, 0, 0), 0.080, 0.030, "MS_Signs", "number", mat=T(0, -0.0735, -0.094) @ rotx(2))
    s.cyl((-0.060, -0.030, -0.112), (-0.060, -0.030, -0.128), 0.006, "MS_Rubber", 10)
    s.tube([(0.05, -0.010, 0.11), (0.052, -0.012, 0.30), (0.050, -0.012, 0.60), (0.051, -0.012, 0.86)], 0.0036, "MS_Cable", 6)
    return s.done(ao=16, ao_dist=0.06, ground=False)


def phonecord():
    """The curled cord from the telephone down to the receiver where it hangs. Origin: the telephone's; it sags plumb. Hide it when he takes the receiver."""
    s = S("SM_Shop_PhoneCord")
    a = Vector((-0.060, -0.030, -0.128))
    b = Vector((-(HANDSET_AT[0] + 0.014 - PHONE_AT[0]), -(HANDSET_AT[1] - PHONE_AT[1]), HANDSET_AT[2] - PHONE_AT[2] + 0.115))
    n, turns, pts = 520, 46, []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t) + Vector((0.022 * math.sin(t * math.pi), -0.018 * math.sin(t * math.pi), 0))
        r = 0.0072 * min(1.0, t * 14, (1 - t) * 14)
        k = TAU * turns * t
        pts.append(p + Vector((r * math.cos(k), r * math.sin(k), 0)))
    s.tube(pts, 0.0019, "MS_PlasticCream", 5)
    return s.done(ao=0)


def ledger():
    """The shop's book, open. Origin: under the middle of its spine; the lines run along X, their tops towards +Y. 0.43 x 0.31."""
    s = S("SM_Shop_Ledger")
    w, h = 0.205, 0.300

    def leaf(q, lift, k):
        def fn(u, v):
            t = u if q > 0 else 1 - u
            z = lift * (0.30 + 0.70 * math.sin(min(1.0, t * 2.6) * math.pi / 2)) * (1 - 0.35 * t) + 0.004 * t * t * k + 0.0015 * n3((u * 0.4, v * 0.4, k), 6)
            return (q * (0.004 + w * t * (1 - 0.01 * k)), (v - 0.5) * h, 0.006 + z)
        return fn
    for q in (-1, 1):
        for k in range(4):
            top = k == 3
            c = ("ledger_r" if q > 0 else "ledger_l")
            u0, v0, u1, v1 = C.uv(c)
            s.sheet(leaf(q, 0.004 + 0.0052 * k, k), 14, 8, "MS_Signs" if top else "MS_Page", 0.0006 if top else 0.0048, u1 - u0 if top else w, v1 - v0 if top else h, uv0=(u0, v0) if top else (0, 0), back="MS_Page")
        s.gbox((q * 0.110, 0, 0.0022), (0.215, 0.312, 0.0036), "MS_ClothRed", (3, 3, 1), 0.0012)
    s.gbox((0, 0, 0.0018), (0.020, 0.312, 0.0030), "MS_Leather", (1, 3, 1), 0.001)
    s.sheet(lambda u, v: (0.010 + 0.006 * (u - 0.5) + 0.006 * math.sin(v * 5), (0.5 - v) * 0.36 + 0.02, 0.0265 - 0.030 * max(0, v - 0.86) * 6), 1, 16, "MS_ClothNavy", 0.0006, 0.006, 0.36)
    s.cyl((0.075, -0.085, 0.0300), (0.185, -0.045, 0.0285), 0.0038, "MS_PlasticBlue", 10)
    s.cyl((0.075, -0.085, 0.0300), (0.066, -0.0883, 0.0301), 0.0036, "MS_Brass", 10, r2=0.0006)
    return s.done(ao=16, ao_dist=0.05)


def phone():
    """An old smartphone, its screen up (slot M_Shop_PhoneScreen). Origin: under its middle; its top towards +Y. 0.072 x 0.146 x 0.009."""
    s = S("SM_Shop_Phone")
    s.gbox((0, 0, 0.0045), (0.072, 0.146, 0.009), "MS_PlasticBlack", (1, 1, 1), 0.0040, seg=3)
    s.gbox((0, 0, 0.00905), (0.0655, 0.1310, 0.0006), "M_Shop_PhoneScreen", (1, 1, 1), 0.0, {"+z": "phone_off"}, skip=("-z",))
    s.box((0.0362, 0.030, 0.0050), (0.0012, 0.012, 0.0028), "MS_Steel", 0.0004)
    s.box((0, 0.0700, 0.00912), (0.012, 0.0014, 0.0006), "MS_Dark", 0.0)
    return s.done(ao=0)


BOX_TOP = {"glove": (-0.128, -0.066, 0.2580), "phone": (0.088, -0.104, 0.2565)}      # flat places on what lies in the box, in its own frame


def child_shoe(s, X):
    """A child's red bar shoe, 0.15 long, its toe towards +X, standing on Z = 0 of X. The leather runs from the sole's outline over the last to the rim of the opening, and down again inside."""
    N, bm = 44, s.bm
    Z0 = 0.0065

    def outline(a, k=1.0):
        x = 0.075 * math.cos(a)
        t = x / 0.15 + 0.5
        w = 0.0245 + 0.0062 * ss(0.35, 0.78, t) - 0.0030 * math.exp(-((t - 0.40) / 0.15) ** 2)
        return x * k, (w * math.sin(a) * abs(math.sin(a)) ** -0.18 if abs(math.sin(a)) > 1e-3 else 0.0) * k + 0.0030 * ss(0.4, 1.0, t)

    def rim(a, inset=0.0):
        c, q = math.cos(a), math.sin(a)
        return -0.0225 + (0.0430 - inset) * c, (0.0186 - inset) * q, 0.0375 + 0.0095 * ((1 - c) / 2) ** 2 - 0.0050 * q * q

    def skin(r, a, inset=0.0):
        (x0, y0), (x1, y1, z1) = outline(a), rim(a, inset)
        f, g = 1 - math.cos(r * math.pi / 2), math.sin(r * math.pi / 2) ** 0.92
        crease = 0.0009 * math.sin((x0 + (x1 - x0) * f) * 520) * math.exp(-((x0 + (x1 - x0) * f - 0.034) / 0.011) ** 2) * (r > 0.3)      # where the foot bent it
        n = math.hypot(x0, y0) or 1.0
        return Vector((x0 + (x1 - x0) * f - inset * (1 - f) * x0 / n, y0 + (y1 - y0) * f - inset * (1 - f) * y0 / n, Z0 + (z1 - Z0) * g + crease))

    def band(rows, slot, flip=False, wear=()):
        si, rv = s.slot(slot), s.rng.random()
        vs = [[bm.verts.new(X @ p) for p in row] for row in rows]
        for i in range(len(rows) - 1):
            for k in range(N):
                q = (k + 1) % N
                c = [(i, k), (i, q), (i + 1, q), (i + 1, k)]
                c = c[::-1] if flip else c
                f = bm.faces.new([vs[m][n] for m, n in c])
                f.normal_update()
                f.material_index, f.smooth = si, True
                for l, (m, n) in zip(f.loops, c):
                    l[s.uv].uv, l[s.col] = ((n if n or k < N - 1 else N) * 0.40 / N, m * 0.012), (1, 1.0 if m in wear else 0.0, rv, 1)
        return vs
    ring = [TAU * k / N for k in range(N)]
    out = [[skin(r, a) for a in ring] for r in (0.0, 0.10, 0.22, 0.36, 0.50, 0.64, 0.78, 0.90, 1.0)]
    top = [[Vector((*rim(a, 0.0011)[:2], rim(a)[2] + 0.0009)) for a in ring], [Vector(rim(a, 0.0022)) for a in ring]]                       # the rim's piping
    band(out + top, "MS_ShoeRed", wear=(1, 2, 8, 9))
    ins = [[skin(r, a, 0.0024) for a in ring] for r in (0.985, 0.80, 0.55, 0.30, 0.12)]
    v = band(ins, "MS_Leather")
    f = bm.faces.new(v[-1])                                                   # the insole
    f.normal_update()
    if f.normal.dot(X.to_3x3() @ Vector((0, 0, 1))) < 0:
        f.normal_flip()
    f.material_index = s.slot("MS_Leather")
    for l in f.loops:
        l[s.uv].uv, l[s.col] = (l.vert.co.x, l.vert.co.y), (0.5, 0, 0.5, 1)
    band([[Vector((*outline(a, k), z)) for a in ring] for k, z in ((0.02, 0.0), (0.98, 0.0), (1.035, 0.0014), (1.035, 0.0052), (0.99, 0.0067))], "MS_Rubber", wear=(2, 3))

    def bar(u, v):                                                            # the strap from side to side, its loose end past the buckle
        t = 2 * u - 1
        return (0.0035 + 0.0055 * (2 * v - 1) - 0.004 * t, 0.0262 * t, 0.0465 - 0.0165 * abs(t) ** 2.6)
    s.sheet(bar, 14, 2, "MS_ShoeRed", 0.0018, 0.060, 0.011, X)
    for dx in (-0.0062, 0.0062):
        s.cyl((0.0075 + dx, -0.0205, 0.0402), (0.0065 + dx, -0.0135, 0.0445), 0.0008, "MS_Chrome", 6, mat=X)
    for y, z in ((-0.0205, 0.0402), (-0.0135, 0.0445)):
        s.cyl((0.0007, y, z), (0.0137, y, z), 0.0008, "MS_Chrome", 6, mat=X)


def lostbox():
    """An old fruit crate with LOST & FOUND on its front (-Y) and other people's things in it. Origin: the middle of its bottom. 0.50 x 0.36 x 0.28."""
    s = S("SM_Shop_LostBox")
    L, D, H, m = 0.50, 0.36, 0.28, "MS_WoodBox"
    for i in range(4):
        s.box((0, -D / 2 + 0.045 + 0.090 * i, 0.006), (L - 0.02, 0.084, 0.010), m, 0.0015, grain=0)
    for q in (-1, 1):
        for i in range(3):
            z = 0.050 + 0.092 * i
            s.box((0, q * (D / 2 - 0.005), z), (L, 0.010, 0.084), m, 0.0018, 1, grain=0, mat=T(0, 0, z) @ roty(0.5 * n3((i, q, 0), 5)) @ T(0, 0, -z))
        for i in range(2):
            s.box((q * (L / 2 - 0.007), 0, 0.066 + 0.140 * i), (0.014, D - 0.022, 0.130), m, 0.002, 1, grain=1)
            s.box((q * (L / 2 - 0.028), (i - 0.5) * 2 * (D / 2 - 0.024), H / 2), (0.028, 0.028, H - 0.004), m, 0.002, 1, grain=2)
        for z in (0.050, 0.142, 0.234):                                       # nail heads
            for x in (-L / 2 + 0.026, L / 2 - 0.026):
                s.cyl((x, q * D / 2, z), (x, q * (D / 2 + 0.0008), z), 0.0032, "MS_Iron", 8)
        s.box((q * (L / 2 - 0.001), 0, 0.215), (0.006, 0.105, 0.030), "MS_Dark", 0.012)          # hand holes
    s.gbox((0, -D / 2 - 0.0012, 0.141), (0.44, 0.0002, 0.215), "M_Shop_LostWords", (1, 1, 1), 0.0, {"-y": "lost"}, skip=("-x", "+x", "+y", "-z", "+z"))             # the words, a hair in front of the slats
    # what lies at the bottom, and a biscuit tin and a folded scarf on it: the flat places
    s.gbox((0, 0, 0.085), (L - 0.05, D - 0.04, 0.130), "MS_ClothTweed", (8, 6, 3), 0.030, None, lambda p, u: p + Vector((0, 0, 0.022 * n3(p, 9, 2) * (u[2] > 0))))
    s.gbox((-0.128, -0.066, 0.200), (0.215, 0.190, 0.112), "MS_TinBlue", (2, 2, 1), 0.012, seg=3)
    s.gbox((-0.128, -0.066, 0.2455), (0.221, 0.196, 0.024), "MS_TinBlue", (3, 3, 1), 0.010, seg=3)
    for i in range(3):
        s.gbox((0.098, -0.092, 0.190 + 0.0235 * i), (0.232 - 0.012 * i, 0.146 - 0.008 * i, 0.0225), "MS_ClothRed", (6, 4, 1), 0.010, None, lambda p, u, i=i: p + Vector((0.003 * n3(p, 14, i), 0.003 * n3(p, 15, i + 2), 0.0018 * n3(p, 18, i))), seg=2)
    # three umbrellas, handles over the edge
    for k, (a, m2, crook) in enumerate(((13, "MS_ClothBlack", True), (6, "MS_ClothTartan", True), (19, "MS_ClothNavy", False))):
        X = T(-0.225 + 0.030 * k, 0.142 - 0.040 * k, 0.215 + 0.034 * k) @ rotz(-2.5 + 3.5 * k) @ roty(-a) @ roty(90)
        Lu = 0.62
        s.turned([(0.004, 0.0, "MS_Steel", None), (0.004, 0.060, m2, None), (0.018, 0.085, m2, None), (0.026, 0.24, m2, None), (0.024, 0.40, m2, None), (0.017, 0.52, m2, None), (0.010, 0.575, m2, None), (0.0065, 0.580, "MS_Steel", None), (0.0065, Lu, "MS_Steel", None)], 16, mat=X,
                 wobble=lambda p, b, k=k: Vector((p.x, p.y, p.z)) * 1.0 + Vector((math.cos(b), math.sin(b), 0)) * (0.0045 * math.sin(b * 8 + p.z * 16 + k) * (0.07 < p.z < 0.57)))
        s.tube([(0.022 * math.cos(t), 0.022 * math.sin(t), 0.30 + 0.0005 * t) for t in [TAU * i / 14 for i in range(14)]], 0.0022, m2, 5, closed=True, mat=X)
        if crook:
            s.tube([(0, 0, Lu)] + [(0.034 - 0.034 * math.cos(t), 0, Lu + 0.075 + 0.034 * math.sin(t)) for t in [math.pi * i / 10 for i in range(11)]] + [(0.068, 0, Lu + 0.045)], 0.0105, "MS_WoodDark", 10, mat=X)
        else:
            s.cyl((0, 0, Lu), (0, 0, Lu + 0.012), 0.012, "MS_Brass", 12, mat=X)                                          # the one without a handle
    child_shoe(s, T(0.176, 0.028, 0.222) @ rotz(-62) @ rotx(8) @ roty(6))
    # a gentleman's hat, over the far corner
    X = T(-0.128, 0.128, 0.300) @ rotx(-22) @ roty(-9)
    s.lathe([(0.0, 0.092), (0.030, 0.096), (0.060, 0.090), (0.080, 0.070), (0.088, 0.030), (0.092, 0.004), (0.100, -0.002), (0.128, 0.001), (0.142, 0.010), (0.143, 0.013), (0.128, 0.0045), (0.100, 0.002), (0.090, -0.002), (0.0, -0.004)], "MS_ClothTweed", 34, mat=X, squash=(1.0, 0.86))
    s.lathe([(0.0895, 0.006), (0.0885, 0.030), (0.0870, 0.0301)], "MS_Leather", 34, mat=X, squash=(1.0, 0.86))
    # the spectacles case and the keys
    s.gbox((0.060, 0.018, 0.253), (0.158, 0.056, 0.034), "MS_Leather", (4, 2, 2), 0.015, None, None, mat=T(0.06, 0.018, 0) @ rotz(10) @ T(-0.06, -0.018, 0), seg=3)
    s.gbox((0.060, 0.018, 0.2535), (0.160, 0.058, 0.0014), "MS_Brass", (1, 1, 1), 0.0005, mat=T(0.06, 0.018, 0) @ rotz(10) @ T(-0.06, -0.018, 0))
    kx, ky, kz = 0.196, -0.118, 0.2525
    s.tube([(kx + 0.013 * math.cos(t), ky + 0.013 * math.sin(t), kz + 0.002) for t in [TAU * i / 16 for i in range(16)]], 0.0010, "MS_Steel", 6, closed=True)
    for a, m2 in ((200, "MS_Brass"), (236, "MS_Steel"), (265, "MS_Iron")):
        X = T(kx, ky, kz + 0.0012) @ rotz(a)
        s.cyl((0.018, 0, 0), (0.018, 0, 0.0022), 0.0095, m2, 14, mat=X)
        s.box((0.044, 0, 0.0012), (0.036, 0.0055, 0.0020), m2, 0.0004, mat=X)
        for x in (0.052, 0.058):
            s.box((x, 0.0045, 0.0012), (0.0032, 0.0055, 0.0018), m2, 0.0003, mat=X)
    s.gbox((kx + 0.012, ky + 0.028, kz), (0.030, 0.046, 0.0016), "MS_Brass", (1, 1, 1), 0.0005, mat=T(kx, ky, 0) @ rotz(-24) @ T(-kx, -ky, 0))
    s.rot = lambda p, n: 0.55 * ss(0.045, 0.0, p.z + 0.02 * n3(p, 9)) if abs(p.y) > D / 2 - 0.014 or abs(p.x) > L / 2 - 0.016 else 0.0
    return s.done(ao=22, ao_dist=0.12)


def rack():
    """Slotted steel racking. Origin: the wall under its middle, front towards -Y. 1.10 x 0.46 x 1.80."""
    s = S("SM_Shop_Rack")
    W, D, H, m = 1.10, 0.46, 1.80, "MS_Rack"
    cols = []
    for x in (-1, 1):
        for y in (-0.012, -D + 0.012):
            X, sy = x * (W / 2 - 0.002), 1 if y > -0.1 else -1
            s.box((X - x * 0.018, y, H / 2), (0.038, 0.003, H), m, 0.0008, grain=2)
            s.box((X, y - sy * 0.018, H / 2), (0.003, 0.038, H), m, 0.0008, grain=2)
            for i in range(30):
                s.box((X - x * 0.020, y + (0.0018 if y > -0.1 else -0.0018), 0.05 + 0.058 * i), (0.008, 0.0010, 0.022), "MS_Dark", 0.0, edge=False)
            cols.append((X - x * 0.018, y, H / 2, 0.04, 0.03, H))
    for i, z in enumerate((0.16, 0.66, 1.16, 1.62)):
        s.gbox((0, -D / 2, z - 0.014), (W - 0.008, D - 0.010, 0.028), m, (6, 3, 1), 0.002, None, lambda p, u, i=i: p + Vector((0, 0, -0.012 * (1 - u[0] ** 2) * (0.4 + 0.25 * i))))
        cols.append((0, -D / 2, z - 0.014, W, D, 0.028))
    COLS["SM_Shop_Rack"] = cols
    s.rot = lambda p, n: 0.95 * ss(0.95, 0.10, p.z + 0.25 * n3(p, 2.6)) * (0.35 + 0.65 * ss(-0.3, 0.3, n3(p, 7.0, 3))) + 0.22 * max(0.0, n3(p, 2.2, 8.0))
    return s.done(ao=14, ao_dist=0.18)


def charity():
    """The lifeboat's collecting box. Origin: under its middle."""
    s = S("SM_Shop_Charity")
    s.gbox((0, 0, 0.090), (0.120, 0.095, 0.170), "MS_Signs", (2, 2, 2), 0.004, {"-y": "charity", "+y": "charity"}, slots={"-x": "MS_PlasticBlue", "+x": "MS_PlasticBlue", "+z": "MS_PlasticBlue", "-z": "MS_PlasticBlue"})
    s.box((0, 0, 0.176), (0.040, 0.005, 0.0015), "MS_Dark", 0.0)
    s.gbox((0, 0, 0.004), (0.130, 0.105, 0.008), "MS_WoodDark", (1, 1, 1), 0.002)
    s.tube([(0.050, 0.04, 0.01), (0.075, 0.05, 0.004), (0.12, 0.09, 0.003), (0.20, 0.10, 0.003)], 0.0022, "MS_Brass", 5)
    return s.done(ao=12, ao_dist=0.06)


def barbox(kind):
    """A counter box of chocolate bars, half sold. Origin: under its middle, open towards -Y."""
    def f():
        s = S("SM_Shop_BarBox_" + kind.upper())
        s.gbox((0, 0, 0.003), (0.180, 0.150, 0.006), "MS_CardWhite", (1, 1, 1), 0.001)
        for q in (-1, 1):
            s.gbox((q * 0.0885, 0, 0.030), (0.003, 0.150, 0.060), "MS_CardWhite", (1, 2, 1), 0.0008, None, lambda p, u: Vector((p.x, p.y, p.z - (0.030 if u[1] < 0 and u[2] > 0 else 0))))
        s.gbox((0, 0.0735, 0.055), (0.180, 0.003, 0.110), "MS_Goods", (2, 1, 2), 0.0008, {"-y": "bar_" + kind, "+y": "bar_" + kind})
        s.gbox((0, -0.0735, 0.016), (0.180, 0.003, 0.032), "MS_Goods", (2, 1, 1), 0.0008, {"-y": "bar_" + kind})
        rng = random.Random(ord(kind))
        for i in range(7):
            L, r = divmod(i, 3)
            s.gbox((0, 0, 0), (0.158, 0.038, 0.015), "MS_GoodsFilm", (6, 2, 1), 0.004, {"+z": "bar_" + kind, "-z": "bar_" + kind}, lambda p, u: Vector((p.x, p.y, p.z * (1 - 0.86 * u[0] ** 10))), seg=2,
                   mat=T(rng.uniform(-0.004, 0.004), 0.050 - 0.043 * r, 0.015 + 0.0155 * L) @ rotz(rng.uniform(-5, 5)) @ rotx(rng.uniform(-6, 6)))
        return s.done(ao=12, ao_dist=0.05)
    return f


def paperrack():
    """The newspapers' wire rack, two tiers. Origin: the floor under its middle, front towards -Y. 0.62 x 0.34 x 0.72."""
    s = S("SM_Shop_PaperRack")
    m = "MS_PlasticWhite"
    W = 0.62
    for x in (-W / 2, W / 2):
        s.tube([(x, 0.15, 0.0), (x, 0.13, 0.35), (x, 0.11, 0.72)], 0.005, m, 7)
        s.tube([(x, -0.16, 0.0), (x, -0.155, 0.13), (x, 0.13, 0.17)], 0.005, m, 7)
        s.tube([(x, 0.15, 0.004), (x, -0.16, 0.004)], 0.005, m, 7)
        s.tube([(x, -0.09, 0.42), (x, 0.12, 0.46)], 0.005, m, 7)
    for z0, y0, y1 in ((0.13, -0.155, 0.13), (0.42, -0.09, 0.12)):
        for i in range(9):
            x = -W / 2 + W * i / 8
            s.tube([(x, y0, z0 + 0.075), (x, y0, z0), (x, y1, z0 + 0.04), (x, y1 + 0.004, z0 + 0.22)], 0.0022, m, 5)
        for z, y in ((z0 + 0.075, y0), (z0, y0), (z0 + 0.04, y1)):
            s.cyl((-W / 2, y, z), (W / 2, y, z), 0.0038, m, 6)
    for k, (x, y, z, a) in enumerate(((-0.155, 0.0, 0.150, 0), (0.150, 0.0, 0.150, 0), (0.0, 0.02, 0.436, 2))):
        for i in range(4 - k):
            s.gbox((0, 0, 0), (0.285, 0.250, 0.0085), "MS_PrintPaper", (4, 3, 1), 0.002, {"+z": "gazette", "-z": "gazette_back"}, lambda p, u: p + Vector((0, 0, 0.003 * n3(p, 8, k))), slots={q: "MS_Paper" for q in ("-x", "+x", "-y", "+y")}, mat=T(x + 0.004 * i, y, z + 0.0095 * i) @ rotx(8) @ rotz(a + 1.5 * i))
    s.rot = lambda p, n: 0.7 * ss(0.30, 0.0, p.z) * max(0.0, 0.5 + n3(p, 12))
    COLS["SM_Shop_PaperRack"] = [(0, 0, 0.3, W, 0.32, 0.6)]
    return s.done(ao=12, ao_dist=0.10)


def scales():
    """The sweet scales: an iron beam, a brass pan and a plate with weights. Origin: under the middle."""
    s = S("SM_Shop_Scales")
    m = "MS_MetalRedOld"
    s.gbox((0, 0, 0.018), (0.300, 0.120, 0.034), m, (2, 1, 1), 0.010, seg=2)
    s.gbox((0, 0, 0.060), (0.070, 0.060, 0.070), m, (1, 1, 2), 0.012, None, lambda p, u: Vector((p.x * (1 - 0.25 * u[2]), p.y * (1 - 0.2 * u[2]), p.z)), seg=2)
    X = T(0, 0, 0.098) @ roty(4)
    s.box((0, 0, 0), (0.270, 0.016, 0.018), m, 0.004, 2, mat=X)
    for q in (-1, 1):
        s.cyl((q * 0.125, 0, 0.0), (q * 0.125, 0, 0.034), 0.006, "MS_Steel", 10, mat=X)
    s.lathe([(0.0, 0.034), (0.060, 0.036), (0.078, 0.044), (0.092, 0.060), (0.096, 0.062), (0.094, 0.064), (0.077, 0.047), (0.058, 0.0395), (0.0, 0.038)], "MS_Brass", 30, mat=X @ T(-0.125, 0, 0))
    s.lathe([(0.0, 0.034), (0.052, 0.034), (0.054, 0.037), (0.052, 0.040), (0.0, 0.040)], "MS_Iron", 26, mat=X @ T(0.125, 0, 0))
    for r, h, x, y in ((0.020, 0.026, 0.0, 0.012), (0.015, 0.020, 0.026, -0.016), (0.011, 0.015, -0.020, -0.022)):
        s.lathe([(0.0, 0.0), (r, 0.0), (r, h * 0.62), (r * 0.42, h * 0.70), (r * 0.34, h * 0.86), (r * 0.50, h), (0.0, h * 1.04)], "MS_Brass", 18, mat=X @ T(0.125 + x, y, 0.040))
    return s.done(ao=16, ao_dist=0.06)


def cardrack():
    """Greetings cards in a wire rack on the wall. Origin: the wall behind its middle, front towards -Y. 0.62 x 0.86."""
    s = S("SM_Shop_CardRack")
    m, W, H = "MS_PlasticWhite", 0.62, 0.86
    for x in (-W / 2, -W / 6, W / 6, W / 2):
        s.cyl((x, -0.012, -H / 2), (x, -0.012, H / 2), 0.0028, m, 6)
    rng = random.Random(3)
    for r in range(4):
        z = H / 2 - 0.20 * (r + 1) - 0.03
        for y, dz in ((-0.012, 0.0), (-0.048, 0.0), (-0.052, 0.055)):
            s.cyl((-W / 2, y, z + dz), (W / 2, y, z + dz), 0.0026, m, 6)
        for i in range(13):
            x = -W / 2 + W * i / 12
            s.tube([(x, -0.012, z), (x, -0.048, z), (x, -0.052, z + 0.055)], 0.0016, m, 5)
        for c in range(4):
            if rng.random() < 0.22:
                continue
            for k in range(rng.choice((1, 2, 3))):
                s.print_((0, 0, 0), 0.120, 0.170, "MS_Signs", "card_%d" % ((r * 3 + c * 5 + (c > 1)) % 6), mat=T(-W / 2 + 0.085 + 0.150 * c + rng.uniform(-0.012, 0.004), -0.018 - 0.007 * k, z + 0.090) @ rotx(-6 - 2 * k) @ roty(rng.uniform(1, 6)), thick=0.0012)
    return s.done(ao=12, ao_dist=0.06, ground=False)


def fallenboard():
    """A length of the ceiling with its nails, broken at one end. Origin: its middle, painted side down (-Z)."""
    s = S("SM_Shop_FallenBoard")
    s.gbox((0, 0, 0), (1.55, 0.098, 0.016), "MS_PaintCeiling", (10, 2, 1), 0.0025, None, lambda p, u: p + Vector((0.05 * n3((u[1] * 2.5, 0, 1), 1.7) * (u[0] > 0.9), 0, 0.012 * u[0] ** 2 + 0.004 * u[0] * u[1])), grain=0, slots={"+z": "MS_WoodOld"})
    for x in (-0.62, -0.60, -0.22, 0.18, 0.20, 0.58):
        s.cyl((x, 0.02 * math.sin(x * 40), 0.006), (x + 0.006, 0.02 * math.sin(x * 40), 0.044), 0.0013, "MS_Iron", 5)
    s.rot = lambda p, n: 0.55 + 0.45 * n3(p, 4.0)
    return s.done(ao=8, ao_dist=0.05, ground=False)


def crumbs(name, seed, n, spread):
    """Plaster that came down: chips, crumbs and grit. Origin: the floor under its middle."""
    def f():
        s = S(name)
        rng = random.Random(seed)
        for i in range(n):
            q = rng.random()
            r = 0.0035 + 0.030 * q ** 5
            a, d = rng.uniform(0, TAU), spread * rng.random() ** 0.8
            X = T(d * math.cos(a), d * math.sin(a) * 0.72, r * 0.35) @ rotz(rng.uniform(0, 360)) @ rotx(rng.uniform(-16, 16)) @ Matrix.Diagonal((r * rng.uniform(0.8, 1.5), r, r * rng.uniform(0.28, 0.55), 1.0))
            k, m = rng.choice((4, 5, 6)), "MS_PlasterBit" if rng.random() < 0.8 else "MS_PaintCeiling"
            s.turned([(0.0, -1.0, m, None), (0.92, -0.8, m, None), (1.0, 0.7, m, None), (0.0, 1.0, m, None)], k, mat=X, wobble=lambda p, b, i=i: Vector((p.x * (1 + 0.35 * math.sin(b * 2 + i)), p.y * (1 + 0.3 * math.cos(b * 3 + i)), p.z)))
        return s.done(ao=4, ao_dist=0.03)
    return f


def flask():
    """A tartan vacuum flask and its cup. Origin: under the flask."""
    s = S("SM_Shop_Flask")
    s.turned([(0.0, 0.0, "MS_Alu", None), (0.041, 0.0, "MS_Alu", None), (0.043, 0.012, "MS_ClothTartan", None), (0.043, 0.200, "MS_Alu", None), (0.040, 0.214, "MS_Alu", None), (0.026, 0.232, "MS_Alu", None), (0.024, 0.246, "MS_PlasticCream", None), (0.021, 0.258, "MS_PlasticCream", None), (0.0, 0.258, "MS_PlasticCream", None)], 24)
    s.lathe([(0.0, 0.004), (0.026, 0.003), (0.030, 0.0), (0.033, 0.004), (0.037, 0.058), (0.0385, 0.060), (0.0355, 0.058), (0.0315, 0.008), (0.0, 0.007)], "MS_PlasticRed", 24, mat=T(0.105, -0.035, 0.0))
    s.lathe([(0.0, 0.036), (0.0338, 0.036)], "MS_TeaDregs", 20, mat=T(0.105, -0.035, 0.0))
    s.tube([(0.142, -0.035, 0.048), (0.160, -0.035, 0.046), (0.162, -0.035, 0.026), (0.139, -0.035, 0.018)], 0.0038, "MS_PlasticRed", 7)
    return s.done(ao=14, ao_dist=0.05)


def transistor():
    """The small wireless he listens to behind the counter. Origin: under its middle, front towards -Y."""
    s = S("SM_Shop_Wireless")
    s.gbox((0, 0, 0.075), (0.260, 0.075, 0.150), "MS_Leather", (2, 1, 2), 0.010, seg=2)
    s.gbox((-0.045, -0.0385, 0.070), (0.145, 0.004, 0.115), "MS_PlasticCream", (1, 1, 1), 0.002)
    for i in range(11):
        for j in range(8):
            s.box((-0.105 + 0.012 * i, -0.0408, 0.026 + 0.0125 * j), (0.0065, 0.0006, 0.0065), "MS_Dark", 0.0, edge=False)
    for x, z, r in ((0.080, 0.100, 0.026), (0.080, 0.045, 0.014)):
        s.cyl((x, -0.0375, z), (x, -0.050, z), r, "MS_Brass", 22, rim=0.002)
    s.tube([(-0.110, 0, 0.150), (-0.108, 0, 0.176), (-0.080, 0, 0.186), (0.080, 0, 0.186), (0.108, 0, 0.176), (0.110, 0, 0.150)], 0.0055, "MS_Leather", 8)
    s.cyl((0.112, 0.028, 0.15), (0.150, 0.034, 0.46), 0.0020, "MS_Chrome", 6)
    return s.done(ao=14, ao_dist=0.05)


def blanket():
    """A grey wool blanket folded into six for a cushion, sat flat in the middle. Origin: under its middle. 0.40 x 0.32 x 0.05."""
    s = S("SM_Shop_Blanket")
    rng = random.Random(5)
    N, h = 6, 0.0082
    for i in range(N):
        k = i / (N - 1)
        ox, oy, turn, wx, wy = rng.uniform(-0.006, 0.006), rng.uniform(-0.005, 0.005), rng.uniform(-1.3, 1.3), 0.402 - 0.010 * rng.random() - 0.006 * k, 0.320 - 0.012 * rng.random()

        def f(p, u, i=i, k=k):                                                # all six share the hollow and the soft waves; each has a little of its own at its edge
            e = max(abs(u[0]), abs(u[1]))
            z = -0.0165 * k * (1 - u[0] ** 2) * (1 - u[1] ** 2) + 0.0050 * k * n3(p, 9.0, 2.0) + 0.0016 * n3(p, 34.0, 4.0 + i) - 0.0070 * k * e ** 8
            q = 0.0045 * n3((p.x, p.y, i * 0.7), 13.0, 9.0) * (e > 0.93)
            return p + Vector((math.copysign(q, u[0]), math.copysign(q, u[1]), z))
        s.gbox((0, 0, 0), (wx, wy, 0.0098), "MS_ClothGrey", (15, 12, 1) if i == N - 1 else (8, 7, 1), 0.0046, None, f, mat=T(ox, oy, 0.0062 + h * i) @ rotz(turn), seg=2 if i == N - 1 else 1)
        if i % 2 == 0 and i < N - 1:                                          # its fold, where one length turns over into the next
            s.gbox((-wx / 2 + 0.002, 0, 0.0062 + h * (i + 0.5)), (0.018, wy - 0.012, 0.0165), "MS_ClothGrey", (1, 8, 1), 0.0080, None, lambda p, u, k=k: p + Vector((0.003 * n3(p, 16, 6.0 + k), 0, -0.006 * k)), seg=2)
    for y in (-0.105, -0.080):                                                # two woven stripes across the top one
        s.sheet(lambda u, v, y=y: ((u - 0.5) * 0.397, y + 0.012 * v, 0.0062 + h * (N - 1) + 0.0055 - 0.0165 * (1 - (2 * u - 1) ** 2) * (1 - ((y + 0.012 * v) / 0.16) ** 2) + 0.0050 * n3(((u - 0.5) * 0.397, y + 0.012 * v, 0.0049), 9.0, 2.0) - 0.0070 * abs(2 * u - 1) ** 8), 18, 1, "MS_ClothNavy", 0.0006, 0.397, 0.012)
    return s.done(ao=16, ao_dist=0.05)


def mop():
    """A mop, leaning. Origin: its head on the floor; the handle runs up along +Z."""
    s = S("SM_Shop_Mop")
    s.cyl((0, 0, 0.10), (0, 0, 1.28), 0.0115, "MS_WoodPine", 12, rim=0.004)
    s.cyl((0, 0, 0.075), (0, 0, 0.150), 0.022, "MS_Steel", 14)
    rng = random.Random(2)
    for i in range(46):
        a = i * 2.39996
        r = 0.012 + 0.075 * math.sqrt((i + 0.5) / 46)
        s.tube([(0.008 * math.cos(a), 0.008 * math.sin(a), 0.090), (r * 0.55 * math.cos(a), r * 0.55 * math.sin(a), 0.055), (r * math.cos(a + 0.2), r * math.sin(a + 0.2), 0.012), (r * 1.5 * math.cos(a + rng.uniform(-0.3, 0.5)), r * 1.5 * math.sin(a + 0.2), 0.006)], 0.0040, "MS_ClothGrey", 5)
    return s.done(ao=10, ao_dist=0.05)


def papers():
    """What hangs on the walls over the shelves and at the back, in the shop's own frame: offers, a play, and the sign over the place where the freezer used to stand."""
    s = S("SM_Shop_Papers")
    left, back = (lambda x, z, a: T(x, 2.5935, z) @ roty(a)), (lambda y, z, a: T(7.9935, y, z) @ rotz(-90) @ roty(a))

    def loose(k):                                                             # a corner has come away
        return lambda u, v: 0.0015 + 0.05 * max(0.0, (u if k % 2 else 1 - u) - 0.72) * max(0.0, (v if k % 3 else 1 - v) - 0.62) * 6
    for i, (x, z, a, w) in enumerate(((1.28, 2.29, -6, 0.25), (3.05, 2.34, 4, 0.25), (4.86, 2.26, 9, 0.22), (6.30, 1.82, -3, 0.25))):
        s.print_((0, 0, 0), w, w, "MS_Signs", "star", mat=left(x, z, a), n=(5, 5), curl=loose(i))
    s.print_((0, 0, 0), 0.90, 0.24, "MS_Signs", "freezer", mat=back(0.90, 1.62, 1.4), n=(8, 3), curl=loose(1))
    s.print_((0, 0, 0), 0.40, 0.57, "MS_Signs", "poster_play", mat=back(2.12, 1.72, -1.5), n=(5, 6), curl=loose(2))
    s.print_((0, 0, 0), 0.21, 0.30, "MS_Signs", "poster_lost", mat=back(1.72, 1.86, 2.0), n=(4, 5), curl=loose(3))
    s.print_((0, 0, 0), 0.20, 0.26, "MS_Signs", "hours", mat=back(-0.58, 1.55, -1.0), n=(4, 5), curl=loose(4))
    return s.done(ao=8, ao_dist=0.03, ground=False)


def _spill(s, m, n, size, height, keep=-0.0015, uv=1.0):
    """A low heap on the floor: height(x, y) in metres; where it falls below the floor there is none, so its outline is the noise's own."""
    (nx, ny), (sx, sy), bm, si, rv = n, size, s.bm, s.slot(m), s.rng.random()
    g = {(i, j): ((i / nx - 0.5) * sx, (j / ny - 0.5) * sy) for i in range(nx + 1) for j in range(ny + 1)}
    h = {k: height(*p) for k, p in g.items()}
    vs = {}
    for i in range(nx):
        for j in range(ny):
            ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if max(h[k] for k in ks) < keep:
                continue
            for k in ks:
                if k not in vs:
                    vs[k] = bm.verts.new((*g[k], h[k]))
            f = bm.faces.new([vs[k] for k in ks])
            f.normal_update()
            f.material_index, f.smooth = si, True
            for l in f.loops:
                l[s.uv].uv, l[s.col] = (l.vert.co.x * uv, l.vert.co.y * uv), (1, 0, rv, 1)


def spill_flour():
    """A bag of flour that burst: a small heap at its mouth and a thin fan that ran down the tilted floor towards the front. The heap is 0.33 from the origin along +X; the fan runs along -X."""
    s = S("SM_Shop_Spill_Flour")

    def height(x, y):
        x -= 0.33
        far = max(0.0, 0.03 - x)
        wide = y / (0.062 + 0.36 * far)
        lumps = 0.030 * math.exp(-(x * x + 1.3 * y * y) / 0.0042) * (1 + 0.55 * n3((x, y, 0), 38.0, 3.0))
        fan = 0.0062 * (1 - far / 0.58) * (1 - wide * wide) if x < 0.06 else -0.004
        return lumps + max(fan, -0.006) + 0.0046 * n3((x * 5.0, y * 24.0, 0.0), 1.0, 11.0) + 0.0040 * fbm((x, y, 0.0), 13.0, 5.0) + 0.0030 * n3((x, y, 0.0), 62.0, 7.0) - 0.0016
    _spill(s, "MS_Flour", (124, 88), (0.98, 0.70), height)
    rng = random.Random(14)
    for i in range(430):                                                      # specks round it, small far away
        a, r = rng.uniform(0, TAU), 0.10 + 0.34 * rng.random() ** 0.8
        x, y = 0.06 + 1.45 * r * math.cos(a), 0.86 * r * math.sin(a)
        w = rng.uniform(0.0010, 0.0055) * (1.25 - r)
        vs = [s.bm.verts.new((x + w * rng.uniform(0.7, 1.3) * math.cos(b + a), y + w * rng.uniform(0.7, 1.3) * math.sin(b + a), 0.0030)) for b in (0, 1.26, 2.51, 3.77, 5.03)]
        f = s.bm.faces.new(vs)
        f.normal_update()
        f.material_index = s.slot("MS_Flour")
        for l in f.loops:
            l[s.uv].uv, l[s.col] = (l.vert.co.x, l.vert.co.y), (1, 0, 0.5, 1)
    return s.done(ao=0)


def spill_jam():
    """A jar of jam that did not survive: the splash, the shards, the lid. Origin: on the floor where it struck; what ran, ran along -X."""
    s = S("SM_Shop_Spill_Jam")

    def height(x, y):
        a, r = math.atan2(y, x + 0.03), math.hypot(x + 0.03, y)
        star = 0.076 + 0.007 * math.sin(a * 3 + 0.7) + 0.005 * math.sin(a * 11 + 2.0) + 0.030 * n3((math.cos(a) * 2, math.sin(a) * 2, 1.0), 1.9, 4.0)
        run = max(math.exp(-((y - q) / w) ** 2) * ss(-L, -L + 0.05, x) * (x < 0.0) for q, w, L in ((0.018, 0.0070, 0.200), (-0.022, 0.0050, 0.160), (0.044, 0.0040, 0.13)))
        d = max(1.0 - r / star, run * 0.62)
        return 0.0052 * (max(0.0, d) ** 0.45 if d > 0 else 0.0) - 0.0012 + 0.0009 * n3((x, y, 0), 70.0, 2.0) * (d > 0.05) - (0.004 if d <= 0 else 0.0)
    _spill(s, "MS_JamSpill", (92, 62), (0.44, 0.30), height, 0.0)
    rng = random.Random(8)
    for i in range(24):                                                       # shards of the jar
        a, r = rng.uniform(0, TAU), 0.02 + 0.13 * rng.random()
        w = rng.uniform(0.008, 0.030)
        X = T(r * math.cos(a) - 0.01, r * math.sin(a), 0.0050 + 0.2 * w) @ rotz(rng.uniform(0, 360)) @ rotx(rng.uniform(-32, 32)) @ roty(rng.uniform(-25, 25))
        pts = [(w * rng.uniform(0.6, 1.1) * math.cos(b), w * rng.uniform(0.5, 1.0) * math.sin(b), 0.0) for b in sorted(rng.uniform(0, TAU) for _ in range(5))]
        lo, hi = [s.bm.verts.new(X @ Vector((p[0], p[1], -0.0011))) for p in pts], [s.bm.verts.new(X @ Vector((p[0], p[1], 0.0011))) for p in pts]
        for vs in ([*reversed(lo)], hi, *[[lo[k], lo[(k + 1) % 5], hi[(k + 1) % 5], hi[k]] for k in range(5)]):
            try:
                f = s.bm.faces.new(vs)
            except ValueError:
                continue
            f.normal_update()
            f.material_index = s.slot("M_Shop_JarGlass")
            for l in f.loops:
                l[s.uv].uv, l[s.col] = (l.vert.co.x, l.vert.co.y), (1, 0, 0.5, 1)
    s.lathe([(0.0, 0.0125), (0.0290, 0.0125), (0.0325, 0.0105), (0.0330, 0.0), (0.0318, 0.0), (0.0312, 0.0095), (0.0, 0.0108)], "MS_LidGingham", 26, mat=T(-0.115, 0.098, 0.003) @ rotz(20) @ rotx(4))
    return s.done(ao=0)


def spill_penne():
    """A handful of penne out of a torn bag, run together towards the front. Origin: on the floor at the bag's mouth."""
    s = S("SM_Shop_Spill_Penne")
    rng = random.Random(23)
    for i in range(150):
        r = rng.random() ** 0.62
        x, y = -0.34 * r + rng.gauss(0, 0.018), rng.gauss(0, 0.030 + 0.085 * r)
        up = 0.0045 + (0.0085 if r < 0.30 and i % 3 == 0 else 0.0) + (0.0165 if r < 0.17 and i % 5 == 0 else 0.0)
        X = T(x, y, up) @ rotz(rng.uniform(0, 360)) @ roty(rng.uniform(-9, 9) if up > 0.005 else 0.0)
        R0, L, n = 0.0044, rng.uniform(0.036, 0.042), 7
        si, rv = s.slot("MS_Penne"), rng.random()
        ends = [[s.bm.verts.new(X @ Vector((q * L / 2 + 0.0046 * math.sin(TAU * k / n), R0 * math.cos(TAU * k / n), R0 * math.sin(TAU * k / n)))) for k in range(n)] for q in (-1, 1)]       # cut on the slant
        for k in range(n):
            m = (k + 1) % n
            f = s.bm.faces.new((ends[0][k], ends[0][m], ends[1][m], ends[1][k]))
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - X.translation) < 0:
                f.normal_flip()
            f.material_index, f.smooth = si, True
            for l in f.loops:
                l[s.uv].uv, l[s.col] = (l.vert.co.x, l.vert.co.y), (1, 0, rv, 1)
        for row in ends:
            f = s.bm.faces.new(row)
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - X.translation) < 0:
                f.normal_flip()
            f.material_index = s.slot("MS_Dark")
            for l in f.loops:
                l[s.uv].uv, l[s.col] = (0, 0), (1, 0, rv, 1)
    return s.done(ao=0)


ALL = {"SM_Shop_Spill_Flour": spill_flour, "SM_Shop_Spill_Jam": spill_jam, "SM_Shop_Spill_Penne": spill_penne, "SM_Shop_Papers": papers, "SM_Shop_Scales": scales, "SM_Shop_CardRack": cardrack, "SM_Shop_FallenBoard": fallenboard, "SM_Shop_Crumbs_A": crumbs("SM_Shop_Crumbs_A", 1, 150, 0.52), "SM_Shop_Crumbs_B": crumbs("SM_Shop_Crumbs_B", 2, 90, 0.34), "SM_Shop_Flask": flask, "SM_Shop_Wireless": transistor,
       "SM_Shop_Blanket": blanket, "SM_Shop_Mop": mop, "SM_Shop_ShelfWall": shelfwall, "SM_Shop_ShelfWall_B": shelfwall_b, "SM_Shop_ShelfIsland": shelfisland, "SM_Shop_Counter": counter, "SM_Shop_Till": till, "SM_Shop_Tobacco": tobacco, "SM_Shop_JarShelf": jarshelf,
       **{"SM_Shop_Jar_" + k: jar(k) for k in SWEETS}, "SM_Shop_JarGlass": jarglass, "SM_Shop_Fridge": fridge, "SM_Shop_FridgeGlass": fridgeglass, "SM_Shop_Noticeboard": noticeboard, "SM_Shop_Calendar": calendar, "SM_Shop_Clock": clock,
       "SM_Shop_BackDoor": backdoor, "SM_Shop_Coats": coats, "SM_Shop_TubeLit": tubelit, "SM_Shop_TubeDead": tubedead, "SM_Shop_Bulb": bulb, "SM_Shop_Freezer": freezer, "SM_Shop_FreezerLid": freezerlid, "SM_Shop_Frozen_Peas": frozen_peas,
       "SM_Shop_Frozen_Fish": frozen_fish, "SM_Shop_Frozen_Ice": frozen_ice, "SM_Shop_Frozen_Lamb": frozen_lamb, "SM_Shop_Crate": crate, "SM_Shop_Handset": handset, "SM_Shop_WallPhone": wallphone, "SM_Shop_PhoneCord": phonecord,
       "SM_Shop_Ledger": ledger, "SM_Shop_Phone": phone, "SM_Shop_LostBox": lostbox, "SM_Shop_Rack": rack, "SM_Shop_Charity": charity, "SM_Shop_BarBox_A": barbox("a"), "SM_Shop_BarBox_B": barbox("b"),
       "SM_Shop_BarBox_C": barbox("c"), "SM_Shop_PaperRack": paperrack}
