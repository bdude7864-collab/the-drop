"""THE DROP - mission 3.2 "Night Work": the gauge, a yellow plastic case with its lid shut, a window with a number in its front, a cable that goes up the wall. It has stood in clay for weeks.
python3 blender/night32/td_night32_gauge.py          writes SM_Night32_Gauge.fbx and T_Night32G_Gauge_*.png into export/night32

This takes the place of gauge() in td_night32_things.py: the same outline, the same window, number and lamp in the same places, the same cable. Millimetres, its face to +x, it stands on z = 0. Unreal turns
y round. The slots Window, Ink, Green are td_ue_night32_things.py's own; all the rest is painted here, in the workbench blender/garage/td_garage_lib.py.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["TD_BELOW22_OUT"] = os.path.normpath(os.path.join(HERE, "..", "..", "export", "night32"))
os.environ["TD_KIT_PREFIX"] = "Night32G"
for d in ("below22", "under23", "under24", "under25", "under26", "river27", "pool28", "crypt31"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline  # noqa: E402
from td_under24_paper import read, words  # noqa: E402

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
O = "SM_Night32_Gauge"
K.SLOTS = {"window": "Window", "ink": "Ink", "green": "Green"}
CLAY, WET = np.array([0.150, 0.121, 0.088], F), np.array([0.072, 0.057, 0.041], F)
SEAM = 181.0
LABEL = (118.0, 68.0)                                                # millimetres; its right end has come off and rolled up
FLAT = 74.0                                                          # so much of it still sticks


# ------------------------------------------------------------------ the shape
def draft(P):
    """Moulded things are a little narrower at the bottom, and no side is quite flat."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    k = 1 - 0.018 * np.clip((SEAM - z) / SEAM, 0, 1)
    b = 1.6 * np.cos(np.clip(y / 200, -1, 1) * PI / 2) * np.sin(np.clip(z / 262, 0, 1) * PI) * sm(100, 130, np.abs(x))
    return np.stack([x * k - np.sign(x) * b, y * k, z], -1)


def body(m):
    k = dict(obj=O)
    n0 = len(m.isl)
    m.box("shell", (0, 0, 92), (274, 394, 170), 17.0, seg=5, n=(6, 8, 4), dens=1.0, **k)
    m.box("shell", (0, 0, 168), (288, 408, 17), 4.5, seg=3, n=(6, 8, 1), dens=1.0, **k)                                                 # the rim under the seam
    for y in (-172, 172):                                            # ribs on the front, beside latches and window
        m.box("shell", (137, y, 88), (12, 13, 132), 4.0, seg=2, n=(1, 1, 5), dens=1.0, **k)
    for s in (-1, 1):
        for x in (-88, 0, 88):                                       # and on the sides
            m.box("shell", (x, s * 197, 88), (15, 12, 132), 4.0, seg=2, n=(1, 1, 5), dens=0.9, **k)
        for y in (-125, 0, 125):
            if s < 0:
                m.box("shell", (-137, y, 88), (12, 15, 132), 4.0, seg=2, n=(1, 1, 5), dens=0.6, **k)
    m.box("gasket", (0, 0, SEAM), (281, 401, 10), 2.0, n=(4, 5, 1), dens=0.6, **k)
    m.box("lid", (0, 0, 192.5), (288, 408, 14), 4.5, seg=3, n=(6, 8, 1), dens=1.05, **k)
    m.box("lid", (0, 0, 220), (276, 396, 66), 18.0, seg=5, n=(6, 8, 2), dens=1.05, **k)
    m.box("lid", (-2, 0, 250), (206, 330, 14), 6.0, seg=3, n=(5, 7, 1), dens=1.25, **k)                                                 # the raised field on top
    for y in (-181, 181):                                            # two ridges across: cases stand on each other
        m.box("lid", (0, y, 250.5), (214, 14, 11), 4.0, seg=2, n=(5, 1, 1), dens=1.0, **k)
    for i in m.isl[n0:]:
        i["P"] = draft(i["P"])
    for x in (-105, 105):
        for y in (-160, 160):
            m.lathe("rubber", [(0.01, 0.2), (13, 0.2), (15, 2.0), (15, 9.0)], 24, at=V3(x, y, 0), dens=0.4, **k)
    for y in (-118, 118):                                            # hinges behind
        m.tube("zinc", [[-149, y - 34, SEAM], [-149, y + 34, SEAM]], 4.4, 12, dens=0.6, **k)
        for q in (-24, 0, 24):
            m.box("black", (-147, y + q, SEAM), (11, 15, 22), 3.0, dens=0.6, **k)


def latch(m, y):
    k = dict(obj=O)
    m.box("black", (143, y, 153), (14, 60, 17), 2.5, seg=2, dens=1.4, **k)
    for s in (-1, 1):
        m.box("black", (147.5, y + s * 28.5, 163), (17, 5.0, 30), 2.0, seg=2, dens=1.4, **k)
    m.tube("zinc", [[150, y - 33, 158], [150, y + 33, 158]], 2.4, 12, dens=1.6, **k)
    m.box("black", (152.0, y, 180), (6.5, 50, 58), 2.6, seg=3, n=(1, 3, 3), dens=1.7, **k)                                              # the lever
    m.box("black", (149.5, y, 203.4), (12, 50, 7.5), 2.4, seg=2, dens=1.6, **k)                                                           # it hooks over the lid's rim
    m.box("black", (155.5, y, 155.5), (10, 50, 8.5), 3.0, seg=3, dens=1.7, **k)                                                         # where the thumb goes under
    for i in range(5):
        m.box("black", (155.4, y, 172 + 7.5 * i), (2.2, 36, 2.8), 0.9, seg=2, dens=1.7, **k)


def handle(m):
    k = dict(obj=O)
    for y in (-66, 66):
        m.box("black", (142, y, 232), (17, 19, 27), 4.0, seg=2, dens=1.4, **k)
        m.tube("zinc", [[150.5, y - 8.5, 235], [150.5, y + 8.5, 235]], 3.4, 12, dens=1.6, **k)
    q = spline(np.array([[152, -66, 236], [155, -65, 224], [157, -58, 215.5], [157.5, -44, 213.5], [157.5, 0, 213], [157.5, 44, 213.5], [157, 58, 215.5], [155, 65, 224], [152, 66, 236]], float), 60)
    m.tube("black", q, 5.4 + 3.4 * np.exp(-(q[:, 1] / 46) ** 8), 16, dens=1.5, **k)


def window(m):
    k = dict(obj=O)
    m.box("black", (140.5, 0, 88), (9.5, 219, 94), 3.0, seg=2, n=(1, 4, 2), dens=1.3, **k)
    for y in (-101, 101):
        for z in (50, 126):
            m.lathe("zinc", [(3.7, 0), (3.7, 1.1), (3.0, 1.9), (0.01, 2.1)], 16, rot((0, 1, 0), 90), V3(145.0, y, z), dens=2.0, **k)
    for z in (60.5, 123.5):                                          # a raised frame round the window
        m.box("black", (145.8, 0, z), (4.4, 182, 5.0), 1.6, seg=2, n=(1, 4, 1), dens=1.5, **k)
    for y in (-88.5, 88.5):
        m.box("black", (145.8, y, 92), (4.4, 5.0, 66), 1.6, seg=2, n=(1, 1, 2), dens=1.5, **k)
    m.box("window", (143.6, 0, 92), (4.2, 170, 58), 1.0, dens=0.1, **k)
    m.lathe("green", [(6.0, 0), (6.0, 3.2), (4.6, 5.2), (0.01, 6.0)], 18, rot((0, 1, 0), 90), V3(144.4, 78, 50.0), dens=0.2, **k)
    m.lathe("black", [(7.0, 0), (9.0, 0.3), (9.0, 2.6), (7.6, 3.4), (6.1, 3.0), (6.1, 0.5)], 24, rot((0, 1, 0), 90), V3(144.6, 78, 50.0), dens=1.4, **k)
    for y, r in ((38, 7.5), (14, 7.5)):                              # two keys under rubber
        m.lathe("rubber", [(r + 2, 0), (r + 2, 1.0), (r, 1.6), (r - 0.8, 3.0), (0.01, 3.5)], 24, rot((0, 1, 0), 90), V3(144.8, -y - 20, 50.0), dens=1.8, **k)
    m.lathe("black", [(0.01, 7.0), (6.0, 7.0), (6.6, 5.0), (10.5, 4.6), (11.0, 3.6), (11.0, -4)], 24, rot((0, 1, 0), 90), V3(137.5, 0, 153), dens=1.5, smooth=30, **k)              # the vent
    bpy = G.bpy_()
    cu = bpy.data.curves.new("n", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude = "-61.04", 50.0, "CENTER", "CENTER", 0.4
    ob = bpy.data.objects.new("n", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    me.calc_loop_triangles()
    V, T = np.array([v.co for v in me.vertices]), np.array([t.vertices for t in me.loop_triangles])
    P = np.stack([146.2 + V[:, 2], V[:, 0], 92 + V[:, 1]], 1)
    front = np.abs(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])[:, 0]) > 1e-3
    T = T[front & (V[T][:, :, 2].mean(1) > 0)]
    m.add("ink", P, T, P[:, 1:], dens=0.05, smooth=10, **k)


def label(m):
    """The sticker on the lid: one end has come off and rolled up on itself."""
    W, H = LABEL
    u, v = np.meshgrid(np.concatenate([np.linspace(0, FLAT, 12), np.linspace(FLAT, W, 40)[1:]]), np.linspace(-H / 2, H / 2, 15), indexing="ij")
    lift = FLAT + 5.0 * np.sin(3.1 * v / H) - 6 * (v / H) ** 2       # it lets go along no straight line
    s = np.clip(u - lift, 0, None)
    R = 15.0 - 0.10 * s
    a = s / R
    x = np.minimum(u, lift) + R * np.sin(a)
    z = R * (1 - np.cos(a))
    turn = math.radians(4.0)
    c = V3(-36, 0, 257.0)
    for sg, part in ((1, "label"), (-1, "back")):                    # lengths along y, so that whoever stands before it can read it
        nx, nz = -np.sin(a) * 0.14 * sg, np.cos(a) * 0.14 * sg
        X, Z = x + nx - W / 2, z + 0.25 + nz
        P = np.stack([c[0] - (math.cos(turn) * v - math.sin(turn) * X), c[1] + math.cos(turn) * X + math.sin(turn) * v, c[2] + Z], -1)
        m.grid(part, P, np.stack([u, v], -1), np.stack([u, v, 0 * u], -1), flip=sg < 0, dens=2.4 if sg > 0 else 1.2, smooth=70, obj=O)


def cable(m):
    k = dict(obj=O)
    M = rot((1, 0, 0), -90)                                          # its axis to +y
    m.lathe("zinc", [(17, -6), (17, 1.5), (15.8, 2.2), (15.8, 3.0)], 32, M, V3(20, 194, 120), dens=1.4, smooth=25, **k)
    m.lathe("zinc", [(14.6, 2.5), (14.6, 13), (13.6, 14)], 6, M, V3(20, 194, 120), dens=1.5, smooth=15, **k)
    m.lathe("zinc", [(13.4, 13.5), (13.4, 24), (11.0, 27), (5.2, 28.4)], 28, M, V3(20, 194, 120), dens=1.4, smooth=30, **k)
    pts = [V3(20, 219, 120)]
    for i in range(1, 34):                                           # a loop on the floor, then up the wall behind it: as it was
        u = i / 33
        pts.append(V3(20 - 140 * u + 50 * math.sin(6.0 * u), 222 + 130 * math.sin(PI * min(1.0, 2.2 * u)) * (1 - 0.3 * u),
                      120 - 112 * math.sin(PI * min(0.5, 1.5 * u)) if u < 0.33 else 10 + 1750 * max(0.0, u - 0.36) ** 1.2))
    P = np.array(pts)
    for _ in range(2):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    P[:, 2] = np.maximum(P[:, 2], 4.8)
    m.tube("cable", spline(P, 150), 4.5, 10, dens=0.55, **k)


# ------------------------------------------------------------------ the paint
def prints():
    """Where fingers have been: place, which way the face looks, turn, how large, how much clay was on them."""
    out = []
    for i, (y, z, a) in enumerate(((-138, 235, 8), (-119, 241, 3), (-99, 240, -4), (-82, 232, -12))):                                       # four on the lid's front edge
        out.append((V3(139, y, z), "x", a, (8.0, 11.5), 0.9 - 0.12 * i))
    out += [(V3(141, 157, 208), "x", 28, (9.5, 13.0), 0.95), (V3(141, 84, 196), "x", -22, (9.5, 13.0), 0.75), (V3(139, 60, 143), "x", 12, (9.0, 12.5), 0.7)]
    for i, (x, y, a) in enumerate(((92, -92, 10), (96, -72, 2), (92, -52, -6), (70, 128, 60), (52, 140, 70))):                              # and on top
        out.append((V3(x, y, 257), "z", a, (8.0, 11.0), (0.8, 0.7, 0.45, 0.85, 0.6)[i]))
    return out


def paint(A):
    A.ao = A.rays(48, 45.0, bias=1.3)                                # from a little way off: the facets of a bent side must not shade each other
    p, l, q, n = A.p, A.l, A.on, A.n
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 130, 11, 4), fbm(p, 26, 12, 5), fbm(p, 3.2, 13, 4)
    case, lid, black, zinc = q("shell", "lid"), q("lid"), q("black"), q("zinc")
    A.lay(np.ones(A.k), (0.028, 0.028, 0.029), 0.62)
    # the plastic: grained, bleached a little where the light of the lamps has stood on it for weeks, never clean
    sun = sm(0.2, 0.95, n[:, 2])
    A.lay(case * 1.0, np.array([0.470, 0.292, 0.028], F) * (1 + 0.06 * n1 + 0.04 * n2)[:, None], 0.56 + 0.05 * n2)
    A.lay(case * sun * 0.5, (0.430, 0.292, 0.050), 0.64)
    A.h += case * (0.050 * n3 + 0.030 * fbm(p, 1.3, 14, 2))
    A.lay(black * 1.0, np.array([0.024, 0.024, 0.025], F) * (1 + 0.15 * n2 + 0.15 * n3)[:, None], 0.60)
    A.h += black * 0.03 * n3
    A.lay(q("rubber", "gasket", "cable") * 1.0, np.array([0.020, 0.020, 0.021], F) * (1 + 0.15 * n2)[:, None], 0.70)
    A.lay(zinc * 1.0, np.array([0.300, 0.300, 0.295], F) * (1 + 0.10 * n2)[:, None], 0.50, 0.9)
    A.lay(zinc * sm(-0.05, 0.4, n2 + 0.4 * n1) * 0.7, (0.170, 0.165, 0.155), 0.72, 0.2)
    # scuffed: corners and edges have lost their skin and show paler plastic, with the dirt of the road in it
    round_ = 1 - np.max(np.abs(n), axis=1)
    edge = sm(0.05, 0.26, round_)
    worn = case * edge * sm(-0.02, 0.22, n2 + 0.55 * n1 + 0.35 * n3 + 0.16 * np.sum(np.abs(p / V3(140, 200, 262)) > 0.86, axis=1) - 0.10)
    A.lay(worn * 0.90, np.array([0.540, 0.440, 0.215], F) * (1 + 0.10 * n3)[:, None], 0.74)
    A.h -= worn * 0.10 * (0.6 + n3)
    A.lay(black * edge * sm(-0.05, 0.3, n2 + 0.4 * n3) * 0.7, (0.075, 0.073, 0.070), 0.70)
    # scratches: long ones on the lid, where it was dragged and things stood on it
    s1, s2, s3 = A.lines(5, 620, (12, 130), 1.0, 0.35, bright=(0.35, 1.0)), A.lines(6, 260, (4, 40), 2.0, 0.6), A.lines(7, 1100, (2, 16), 1.0, 0.8, bright=(0.1, 0.5))
    top = np.clip(lid * (0.35 + 0.65 * sun) + 0.35 * q("shell"), 0, 1)
    A.lay(case * s1 * top * np.clip(0.85 + n1, 0, 1) * 0.90, (0.540, 0.450, 0.225), 0.72)
    A.lay(case * s2 * top * np.clip(0.6 + n2, 0, 1) * 0.65, (0.120, 0.086, 0.036), 0.75)
    A.lay(case * s3 * 0.35, (0.300, 0.205, 0.050), 0.70)
    A.lay(black * np.maximum(s1, s3) * 0.5, (0.080, 0.078, 0.074), 0.66)
    A.h -= (case | black) * (0.05 * s1 * top + 0.09 * s2 * top)
    # the label, and the grey glue that it has left where it came off
    W, H = LABEL
    lb = q("label")
    im = np.zeros((int(H * 10), int(W * 10)), F)
    bar = np.zeros_like(im)
    bar[40:150, 40:1140] = 1
    t = np.where(lb)[0]
    lu, lv = l[t, 0], H / 2 - l[t, 1]
    ink, red = np.zeros(A.k, F), np.zeros(A.k, F)
    red[t] = read(bar, 10, lu, lv)
    ink[t] = read(text_of(W, H), 10, lu, lv)
    A.lay(lb * 1.0, np.array([0.400, 0.385, 0.335], F) * (1 + 0.05 * n2)[:, None], 0.60)
    A.lay(red * (0.75 + 0.4 * n2), (0.235, 0.036, 0.024), 0.60)
    A.lay(ink * np.clip(0.95 + 0.8 * n2, 0, 1), (0.030, 0.030, 0.032), 0.60)
    A.lay(q("back") * 1.0, np.array([0.300, 0.285, 0.240], F) * (1 + 0.12 * n2)[:, None], 0.66)
    A.lay(q("back") * sm(-0.1, 0.4, n2 + 0.5 * n3) * 0.7, (0.110, 0.093, 0.070), 0.85)
    A.lay(lb * sm(0.02, 0.5, n2 + 0.6 * n1) * 0.55, (0.170, 0.145, 0.108), 0.75)
    A.lay(lb * sm(3.5, 0.0, np.minimum(np.minimum(l[:, 0], H / 2 - np.abs(l[:, 1])), W - l[:, 0])) * 0.55, (0.105, 0.086, 0.062), 0.85)
    turn = math.radians(4.0)
    ax, ay = -(x + 36), y
    gv, gu = math.cos(turn) * ax + math.sin(turn) * ay, -math.sin(turn) * ax + math.cos(turn) * ay + W / 2      # millimetres of the sticker on the lid below it
    ghost = lid * (z > 252) * sm(FLAT - 12, FLAT - 6, gu) * sm(W + 0.8, W - 0.8, gu) * sm(H / 2 + 0.8, H / 2 - 0.8, np.abs(gv))
    A.lay(ghost * np.clip(0.55 + 0.9 * n2 + 0.7 * n3, 0.1, 1) * 0.75, (0.205, 0.168, 0.105), 0.70)
    # clay. What the wet left on every side, thicker towards the floor
    hold = case | black | zinc | q("rubber", "gasket")
    low = sm(120, 0, z + 34 * n1 + 14 * n2)
    A.lay(hold * low * np.clip(0.70 + 0.5 * n2 + 0.5 * n3, 0, 1) * 0.88, CLAY * (0.92 + 0.24 * n3 + 0.12 * n2)[:, None], 0.75, 0.0)
    A.h += hold * low * 0.25 * np.clip(0.3 + n2 + 0.5 * n3, 0, 1)
    # what ran down the front and the sides from the seam: strings that part, stop, and leave a drop
    side = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), y, x + 700.0)
    run = np.zeros(A.k, F)
    for cell, seed, longest, much in ((17.0, 21, 190.0, 0.9), (7.0, 23, 120.0, 0.7), (34.0, 25, 230.0, 0.75)):
        w = side + 5.0 * fbm(np.stack([side * 0.4, z * 0 + seed, z * 0.35], 1).astype(F), 40, seed, 3)
        i = np.floor(w / cell)
        h1 = np.mod(np.sin(i * 12.9898 + seed) * 43758.5453, 1.0)
        h2 = np.mod(np.sin(i * 78.233 + seed) * 24634.6345, 1.0)
        c = (i + 0.3 + 0.4 * h2) * cell
        start = np.where(h2 < 0.65, 176.0, 236.0 - 30 * h1)
        end = start - longest * (0.25 + 0.75 * h1)
        half = cell * (0.10 + 0.16 * h2) * (1 + 0.9 * np.exp(-((z - end - 4) / 5.0) ** 2)) * (1 + 0.35 * n2)
        k = (h1 > 0.35) * sm(half, 0.55 * half, np.abs(w - c)) * sm(end - 2, end + 2, z) * sm(start + 1.5, start - 2.5, z)
        run = np.maximum(run, much * k * np.clip(0.8 + 0.5 * n2 + 0.35 * n3, 0, 1))
    up = sm(0.75, 0.35, np.abs(n[:, 2]))
    A.lay((case | black) * run * up * 0.92, CLAY * (0.86 + 0.25 * n3)[:, None], 0.74, 0.0)
    A.h += (case | black) * run * up * 0.30
    # thick in the seam and round the latches, where nobody wipes
    seam = np.exp(-((z - SEAM) / (6.0 + 3.5 * n2)) ** 2) * hold
    corner = sm(0.74, 0.32, A.ao + 0.14 * n2 + 0.06 * n3)
    near = np.exp(-((np.minimum(np.abs(y - 118), np.abs(y + 118)) / 40) ** 4)) * np.exp(-((z - 180) / 38) ** 4) * (x > 100)
    pack = np.clip(np.maximum(0.95 * seam, corner * (0.85 + 0.4 * near)), 0, 1)
    A.lay(hold * pack * 0.95, np.where((pack > 0.75)[:, None], WET, CLAY * 0.80) * (1 + 0.25 * n3)[:, None], 0.75, 0.0)
    A.h += hold * seam * 0.35 * np.clip(0.5 + n2, 0, 1)
    A.lay((case | black) * near * sm(-0.05, 0.4, n2 + 0.4 * n3) * 0.6, CLAY * (0.9 + 0.2 * n3)[:, None], 0.75, 0.0)
    # on the lid it dried in pools and splashes; hands have wiped through it
    lies = lid * sun * sm(0.02, 0.34, n1 + 0.55 * n2 - 0.10 * s1)
    wipe = sm(0.0, 0.35, fbm((p @ rot((0, 0, 1), 32).T * [1, 0.12, 1]).astype(F), 46, 31, 4))
    A.lay(lies * (1 - 0.65 * wipe) * 0.72, CLAY * (0.98 + 0.22 * n3 + 0.10 * n2)[:, None], 0.75)
    A.lay(lid * sun * wipe * 0.30, (0.250, 0.172, 0.060), 0.70)
    r = rng(8)
    spots = np.zeros(A.k, F)
    for _ in range(120):
        c = V3(r.uniform(-138, 142), r.uniform(-198, 198), 0)
        f = r.random() < 0.55
        R = math.exp(r.uniform(math.log(0.6), math.log(4.6)) - 0.25 * r.random())
        d = np.hypot(x - c[0], y - c[1]) if f else np.hypot(y - c[1], (z - r.uniform(20, 235)) * 0.75)
        ok = (n[:, 2] > 0.6) if f else (n[:, 0] > 0.6)
        spots = np.maximum(spots, ok * sm(R, 0.72 * R, d * (1 + 0.45 * n3 + 0.55 * n2)))
    A.lay((case | black | lb) * spots * 0.9, CLAY * (0.85 + 0.2 * n3)[:, None], 0.72, 0.0)
    A.h += (case | black) * spots * 0.18
    # thumbs and fingers: clay with the lines of the skin in it
    for at, way, turn_, (a, b), much in prints():
        ok = (n[:, 0] > 0.55) if way == "x" else (n[:, 2] > 0.55)
        u, v = (y - at[1], z - at[2]) if way == "x" else (y - at[1], -(x - at[0]))
        near_ = ok & (np.abs(u) < 22) & (np.abs(v) < 22) & (case | black) & ((x > 100) if way == "x" else (z > 225))
        k = np.where(near_)[0]
        c, s = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))
        U, V = (c * u[k] + s * v[k]) / a, (-s * u[k] + c * v[k]) / b
        d = np.hypot(U, V)
        ridge = 0.5 + 0.5 * np.sin(TAU * np.hypot(U * a, (V + 0.25) * b * 0.72) / 0.95 + 1.5 * n2[k])
        g = sm(1.05, 0.80, d + 0.10 * n2[k]) * (0.45 + 0.55 * ridge * sm(1.0, 0.5, d) + 0.35 * sm(0.62, 0.95, d)) * np.clip(0.85 + 0.6 * n2[k] + 0.4 * n3[k], 0, 1) * much
        w = np.zeros(A.k, F)
        w[k] = g
        A.lay(w * 0.90, CLAY * 0.78, 0.68, 0.0)
        A.h += w * 0.05
    # the cable has lain in it
    cb = q("cable")
    A.lay(cb * np.clip(sm(260, 10, z + 60 * n1) * np.clip(0.7 + 0.8 * n2 + 0.5 * n3, 0, 1), 0, 1) * 0.9, CLAY * (0.95 + 0.25 * n3)[:, None], 0.75, 0.0)
    A.lay(cb * sm(0.15, 0.5, n2 + 0.4 * n1) * 0.4, (0.070, 0.062, 0.050), 0.75, 0.0)
    A.lay(hold * sm(0.60, 0.22, A.ao) * 0.55, (0.030, 0.024, 0.017), 0.75, 0.0)
    A.r = np.clip(A.r, 0.45, 0.76)


def text_of(W, H):
    im = np.zeros((int(H * 10), int(W * 10)), F)
    for text, y, size, face in (("LEVEL LOGGER No. 07", 25.5, 9.4, "SemiBold"), ("Bore 3.2, metres below the road", 37.5, 6.6, "Regular"), ("It is running. Do not move it,", 48.5, 6.2, "Regular"), ("do not switch it off.", 57.0, 6.2, "Regular")):
        words(im, 10, text, 6.5, y, size, FIRA % face, "ls")
    return im


def main():
    m = G.Mesh(cut=300)
    body(m)
    for y in (-118, 118):
        latch(m, y)
    handle(m)
    window(m)
    label(m)
    cable(m)
    A = G.Atlas(m, 2048, 2048, gutter=5, rays=40, far=45.0, name="Gauge")
    paint(A)
    K.save(A, "Gauge")
    K.export(A, O, "Gauge")


if __name__ == "__main__":
    main()
