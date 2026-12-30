"""THE DROP - mission 2.7: the river's flat grid, the numbered tag of the survey and the digits that are stamped into it, the bolt with its hanger, the staff, and what a flood has left on the wall.
td_river27_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math
import os

import cv2
import numpy as np

import td_below22_kit as K
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, unit
from td_garage_lib import cells
from td_under24_paper import read, words
from td_under25_left import ell

rng = np.random.default_rng
TAU = math.tau
EAST = rot((0, 1, 0), 90)                                            # what is turned about z then looks along x, out of the wall
CLAY = np.array([0.190, 0.162, 0.122], F)                            # grey clay of the last flood
LIME = np.array([0.430, 0.400, 0.330], F)


# ------------------------------------------------------------------ the water
def water():
    """80 m along the river, its middle at x 6.0, y 4.3 m of the gallery's frame, squares of 15 cm; at both banks it runs 30 cm into the rock. Its UVs are the metres of that frame."""
    bpy = G.bpy_()
    nx, ny, s = 534, 75, 0.15
    x, y = 6.0 + (np.arange(nx + 1) - nx / 2) * s, 4.3 + (np.arange(ny + 1) - ny / 2) * s
    X, Y = np.meshgrid(x, y, indexing="ij")
    n = ny + 1
    i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
    me = bpy.data.meshes.new("SM_River27_Water")
    me.from_pydata(np.stack([X, -Y, 0 * X], -1).reshape(-1, 3).tolist(), [], np.stack([a, b, c, d], 1).tolist())
    uv = np.stack([X, 1.0 - Y], -1).reshape(-1, 2)                   # the engine turns v round
    k = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", k)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[k].astype(F).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(bpy.data.materials.new("Water"))
    ob = bpy.data.objects.new("SM_River27_Water", me)
    bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(K.OUT, "SM_River27_Water.fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    print("SM_River27_Water: %d squares, x %.2f to %.2f, y %.2f to %.2f, looks up %.2f" % (len(me.polygons), x[0], x[-1], y[0], y[-1], np.mean([q.normal.z for q in me.polygons])), flush=True)
    bpy.data.objects.remove(ob)


# ------------------------------------------------------------------ the tag
DOT = (-6.2, 4.5)                                                    # the middle of the dot under that of the disc, its radius
SCREW = 8.4


def tag(m, o="SM_River27_Tag"):
    """A disc of aluminium, 24 mm across and 1.2 thick, its back on the wall at x = 0, one pan-head screw over the middle. The number is the material's; the dot is a part with a material of its own."""
    k = dict(obj=o)
    prof = [(0.01, 1.2), (3.0, 1.2), (6.0, 1.2), (9.0, 1.2), (11.5, 1.2), (11.85, 1.08), (12.0, 0.8), (12.0, 0.35), (11.8, 0.1), (11.4, 0.0)][::-1]
    n = len(m.isl)
    m.lathe("disc", prof, 64, EAST, (0, 0, 0), dens=1.0, smooth=50, **k)
    m.lathe("back", [(0.01, 0.0), (11.4, 0.0)], 32, EAST, (0, 0, 0), dens=0.25, **k)
    for i in m.isl[n:]:                                              # hammered on: not quite flat any more
        P = i["P"]
        i["P"] = P + np.stack([0.35 * np.clip(-P[..., 2] / 12, 0, 1) ** 2 + 0.16 * np.sin(P[..., 1] / 5.5) * np.clip(P[..., 2] / 12, 0, 1), 0 * P[..., 0], 0 * P[..., 0]], -1)
    c = V3(1.15, 0, SCREW)
    m.lathe("screw", [(2.75, 0), (2.85, 0.5), (2.65, 1.2), (2.1, 1.75), (1.3, 2.0), (1.15, 1.55), (0.01, 1.5)], 24, EAST, c, dens=1.6, smooth=45, **k)
    m.lathe("screw", [(1.9, -16), (1.9, -1.0)], 10, EAST, c, dens=0.3, **k)
    a = np.linspace(0, TAU, 13)[:-1]                                 # the dot: the material makes it grow with the distance, so its points lie on a circle round its middle
    V = np.concatenate([[[1.62, 0, DOT[0]]], np.stack([np.full(12, 1.62), DOT[1] * np.cos(a), DOT[0] + DOT[1] * np.sin(a)], 1)])
    q = np.arange(12)
    m.add("dot", V, np.stack([0 * q, 1 + q, 1 + (q + 1) % 12], 1), V[:, 1:], None, dens=0.6, **k)

    def lime(P):                                                     # what dripped over its edge since
        P = np.asarray(P, F)
        b = np.arctan2(P[:, 2], P[:, 1])
        r = np.hypot(P[:, 1], P[:, 2])
        d = np.sqrt((r - 11.8) ** 2 + (P[:, 0] - 0.7) ** 2)
        w = 1.35 * sm(0.62, 0.30, np.abs(np.mod(b - 2.55 + math.pi, TAU) - math.pi)) + 0.75 * sm(0.30, 0.12, np.abs(np.mod(b + 0.75 + math.pi, TAU) - math.pi))
        return d - w * (1 + 0.5 * fbm(P, 2.6, 3, 3)) + 0.25
    m.soft("lime", lime, (-0.6, -14.5, -14.5), (3.4, 14.5, 14.5), 0.42, 420, obj=o, dens=0.8, drop=lambda c_, n_: c_[:, 0] < -0.1)


def paint_tag(A):
    p, q = A.p, A.on
    n1, n2, n3 = fbm(p, 9, 11, 4), fbm(p, 2.2, 12, 5), fbm(p, 0.55, 13, 4)
    y, z = p[:, 1], p[:, 2]
    r = np.hypot(y, z)
    A.lay(np.ones(A.k), np.array([0.300, 0.300, 0.295], F) * (1 + 0.06 * n1 + 0.06 * n2)[:, None], 0.56, 0.45)
    d = q("disc")
    sc = A.lines(5, 420, (1.5, 11), 1.0, 0.25)
    sc2 = A.lines(6, 60, (4, 16), 2.0, 0.2)
    A.lay(d * sc * 0.55, (0.400, 0.400, 0.395), 0.44, 0.5)
    A.h -= d * (0.010 * sc + 0.022 * sc2)
    A.lay(d * sc2 * 0.6, (0.200, 0.196, 0.188), 0.6, 0.35)
    A.h += d * 0.05 * fbm(p, 6.0, 14, 3)                             # dents of the hammer
    A.lay(d * sm(-0.05, 0.45, n1 + 0.4 * n2) * 0.50, (0.190, 0.182, 0.165), 0.74, 0.2)                                                  # gone dull
    A.lay(d * sm(0.12, 0.45, n2 + 0.3 * n3) * 0.35, (0.330, 0.326, 0.310), 0.82, 0.05)                                                  # white bloom of the metal
    A.lay(d * sm(1.6, 0.2, np.abs(np.hypot(y, z - SCREW) - 3.1)) * 0.6, (0.100, 0.084, 0.062), 0.85, 0.1)
    s = q("screw")
    A.lay(s * 1.0, np.array([0.260, 0.255, 0.240], F) * (1 + 0.1 * n2)[:, None], 0.50, 0.5)
    a = np.arctan2(z - SCREW, y) + 0.4
    rr = np.hypot(y, z - SCREW)
    slot = s * (rr < 1.45) * sm(0.42, 0.28, np.minimum(np.abs(rr * np.sin(a)), np.abs(rr * np.cos(a))))
    A.lay(slot, (0.030, 0.026, 0.020), 0.8, 0.0)
    A.h -= slot * 0.8
    A.lay(s * sm(0.05, 0.4, n2) * 0.5, (0.110, 0.070, 0.040), 0.8, 0.1)
    # clay in its corners, as an old flood left it, and lime
    A.lay(sm(0.75, 0.35, A.ao + 0.1 * n2) * 0.7, CLAY * 0.45, 0.9, 0.0)
    A.lay(d * sm(0.16, 0.5, fbm(p, 7, 15, 5)) * 0.45, CLAY * 0.9, 0.92, 0.0)
    e = q("lime")
    A.lay(e * 1.0, LIME * (1 + 0.10 * n2 + 0.08 * n3)[:, None], 0.72, 0.0)
    A.h += e * (0.10 * n2 + 0.05 * n3)
    ed = d * sm(9.6, 11.9, r + 0.7 * n2) * sm(0.85, 0.35, np.abs(np.mod(np.arctan2(z, y) - 2.55 + math.pi, TAU) - math.pi))
    A.lay(ed * np.clip(0.6 + 0.8 * n2, 0, 1) * 0.8, LIME * 0.95, 0.78, 0.0)
    A.lay(q("dot") * 1.0, (0.560, 0.560, 0.545), 0.6, 0.0)
    A.r = np.clip(A.r, 0.42, 1)


def digits():
    """An atlas of ten digits, four in a row, in cells of 8 mm: red and green hold how the metal slopes, blue how deep the punch went. Whoever struck them held the four aslant, every time."""
    S = 1024                                                         # worked at twice the size
    cell = S * 2 // 4
    px = cell / 8.0
    im = np.zeros((S * 2, S * 2), F)
    for d in range(10):
        c = np.zeros((cell, cell), F)
        words(c, px, str(d), 4.0, 4.0 + 3.2, 9.1, FIRA % "Medium")   # 6.4 mm high
        if d == 4:
            c = cv2.warpAffine(c, cv2.getRotationMatrix2D((cell / 2, cell / 2), -17, 0.98), (cell, cell))
        im[(d // 4) * cell:(d // 4 + 1) * cell, (d % 4) * cell:(d % 4 + 1) * cell] = c
    m = (im > 0.5).astype(np.uint8)
    din, dout = cv2.distanceTransform(m, cv2.DIST_L2, 5) / px, cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) / px
    h = -0.34 * sm(0.0, 0.34, din) + 0.055 * np.exp(-((dout - 0.16) / 0.16) ** 2)                                                      # mm: the groove, and the lip it threw up
    h = cv2.GaussianBlur(h.astype(F), (0, 0), 2.2)
    dy, dx = np.gradient(h)
    sx, sy = -dx * px, dy * px                                       # to the right, and up
    out = np.stack([sx * 0.35 + 0.5, sy * 0.35 + 0.5, np.clip(-h / 0.34, 0, 1)], -1)
    out = (cv2.resize(out, (S, S), interpolation=cv2.INTER_AREA).clip(0, 1) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(K.OUT, "T_%s_Digits.png" % K.PREFIX), out[..., ::-1])
    print("Digits: slopes up to %.2f" % float(np.hypot(sx, sy).max()), flush=True)


# ------------------------------------------------------------------ the bolt
EYE = (32.0, -17.0)


def bolt(m, o="SM_River27_Bolt"):
    """An 8 mm stud in the rock and a hanger of 3 mm stainless plate, folded: one half lies on the wall, the other stands out of it with the eye for the krab. The stud is the x axis: it can be turned."""
    k = dict(obj=o)
    f = lambda X, Y: np.minimum(np.minimum(np.hypot(X, Y) - 15.5, np.hypot(X - EYE[0], Y - EYE[1]) - 18.5),                          # noqa: E731
                                (lambda t: np.hypot(X - EYE[0] * t, Y - EYE[1] * t) - 14.0)(np.clip((X * EYE[0] + Y * EYE[1]) / (EYE[0] ** 2 + EYE[1] ** 2), 0, 1)))
    out = G.contour(f, (-20, -40), (56, 20), 0.25, 1.6)
    hole = G.contour(lambda X, Y: np.hypot(X, Y) - 4.3, (-6, -6), (6, 6), 0.1, 1.3)[::-1]
    worn = lambda X, Y: np.minimum(np.hypot((X - EYE[0]) / 1.05, Y - EYE[1]) - 10.8, np.hypot(X - EYE[0] - 2.0, Y - EYE[1] + 8.2) - 5.0)  # the krab has filed itself a bed          # noqa: E731
    eye = G.contour(worn, (EYE[0] - 14, EYE[1] - 16), (EYE[0] + 14, EYE[1] + 14), 0.1, 1.3)[::-1]
    u0, R = 13.0, 4.5

    def fold(q, h):
        u, v = q[:, 0], q[:, 1]
        a = np.clip((u - u0) / R, 0, math.pi / 2)
        over = np.clip(u - u0 - R * math.pi / 2, 0, None)
        # h is the height over the plate's middle; the plate lies 1.6 off the rock and turns out of the wall
        y = np.where(u <= u0, u, u0 + (R - h) * np.sin(a))
        x = np.where(u <= u0, h, R - (R - h) * np.cos(a)) + over
        return np.column_stack([x + 1.9, y, v])
    m.slab("plate", out, [hole, eye], 3.0, 0.7, fold, step=2.4, dens=1.0, smooth=40, **k)
    m.lathe("steel", [(4.3, 3.4), (8.3, 3.4), (8.6, 3.7), (8.6, 4.8), (8.3, 5.1), (4.0, 5.1)], 32, EAST, (0, 0, 0), smooth=40, **k)
    m.lathe("steel", [(7.5, 5.1), (7.5, 10.8), (6.6, 11.6), (4.0, 11.6)], 6, EAST @ rot((0, 0, 1), 13), (0, 0, 0), smooth=20, **k)
    m.lathe("thread", [(4.0, -14), (4.0, 17.4), (3.3, 18.3), (0.01, 18.3)], 20, EAST, (0, 0, 0), smooth=45, **k)

    def crumbs(P):                                                   # the edge of the hole, and lime that has grown round it
        P = np.asarray(P, F)
        r = np.hypot(P[:, 1], P[:, 2] + 2)
        return np.maximum(np.maximum(P[:, 0] - 2.6 * sm(24, 8, r + 7 * fbm(P, 11, 21, 4)) - 0.3, -P[:, 0] - 5), r - 23 - 6 * fbm(P, 14, 22, 3))
    m.soft("lime", crumbs, (-6, -32, -34), (4, 32, 30), 1.2, 500, obj=o, dens=0.5, drop=lambda c_, n_: c_[:, 0] < -2)


def paint_bolt(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 24, 31, 4), fbm(p, 5, 32, 5), fbm(p, 1.0, 33, 4)
    A.lay(np.ones(A.k), np.array([0.280, 0.280, 0.272], F) * (1 + 0.06 * n1 + 0.05 * n2)[:, None], 0.46, 0.45)
    pl = q("plate")
    sc, sc2 = A.lines(5, 300, (3, 30), 1.0, 0.25), A.lines(6, 50, (6, 24), 2.0, 0.2)
    A.lay((pl | q("steel")) * sc * 0.5, (0.360, 0.360, 0.352), 0.40, 0.5)
    A.lay(pl * sc2 * 0.6, (0.190, 0.186, 0.176), 0.55, 0.35)
    A.h -= pl * (0.012 * sc + 0.03 * sc2)
    d = np.hypot(l[:, 0] - EYE[0] - 2.0, l[:, 1] - EYE[1] + 8.2)      # where the krab runs: bright once, now only smooth
    w = pl * sm(9.5, 5.2, d)
    A.lay(w * np.clip(0.8 + 0.4 * n2, 0, 1), (0.400, 0.400, 0.392), 0.34, 0.6)
    A.h -= w * 0.25 * sm(9, 5, d)
    im = np.zeros((int(12 * 40), int(30 * 40)), F)
    words(im, 40, "M8  25 kN", 15, 7.6, 4.6, FIRA % "Medium", gap=0.3)
    f = np.where(pl & (l[:, 2] > 1.2) & (np.abs(l[:, 0] - 1) < 13) & (np.abs(l[:, 1] - 9.6) < 4))[0]
    t = np.zeros(A.k, F)
    t[f] = read(im, 40, l[f, 0] - 1 + 15, 6 - (l[f, 1] - 9.6))
    A.h -= 0.16 * t
    A.lay(t * 0.7, (0.060, 0.055, 0.046), 0.7, 0.1)
    th = q("thread") & (p[:, 0] > 5)
    A.h += th * 0.30 * np.abs(np.mod(p[:, 0] / 1.25 + np.arctan2(p[:, 2], p[:, 1]) / TAU, 1) - 0.5) * 2
    A.lay(sm(0.75, 0.35, A.ao + 0.1 * n2) * 0.7, CLAY * 0.35, 0.85, 0.0)
    A.lay((pl | q("steel")) * sm(0.10, 0.5, n1 + 0.5 * n2) * 0.40, CLAY * 0.8, 0.9, 0.0)
    A.lay(q("steel") * sm(0.2, 0.5, n2) * 0.4, (0.120, 0.075, 0.042), 0.78, 0.1)
    e = q("lime")
    A.lay(e * 1.0, LIME * 0.8 * (1 + 0.14 * n1 + 0.12 * n2)[:, None], 0.86, 0.0)
    A.h += e * (0.4 * n2 + 0.2 * n3)
    A.r = np.clip(A.r, 0.36, 1)


# ------------------------------------------------------------------ the staff
WIDE, DEEP = 60.0, 16.0


def staff(m, o="SM_River27_Staff"):
    """2 m, 60 by 16, folds once at 1 m; figures on both broad sides (they look along y); its foot is at 0."""
    k = dict(obj=o)
    for z0, z1 in ((8.0, 997.0), (1003.0, 1992.0)):
        m.box("board", (0, 0, (z0 + z1) / 2), (WIDE, DEEP, z1 - z0), 2.6, n=(2, 1, 8), dens=1.0, **k)
    m.box("cap", (0, 0, 7), (WIDE + 3, DEEP + 3, 14), 1.6, dens=0.8, **k)
    m.box("cap", (0, 0, 1994), (WIDE + 3, DEEP + 3, 12), 1.6, dens=0.8, **k)
    for sx in (-1, 1):                                               # hinge plates on its narrow sides, a pin through them
        for s in (-1, 1):
            m.box("steel", (sx * (WIDE / 2 + 1.0), 0, 1000 + s * 24), (2.2, 12, 42), 0.6, dens=1.2, **k)
            for z in (14, 34):
                m.lathe("steel", [(2.9, 0), (2.6, 0.8), (1.6, 1.4), (0.01, 1.5)], 12, rot((0, 1, 0), 90 * sx), (sx * (WIDE / 2 + 2.0), 0, 1000 + s * z), dens=1.4, **k)
        m.tube("steel", [[sx * (WIDE / 2 + 1.4), -7.5, 1000], [sx * (WIDE / 2 + 1.4), 7.5, 1000]], 3.4, 12, dens=1.2, **k)
    m.box("steel", (21, DEEP / 2 + 1.0, 985), (13, 2, 74), 0.6, dens=1.0, **k)                                                       # a latch keeps it straight
    m.lathe("steel", [(5.5, 0), (5.5, 3.5), (4.6, 4.5), (0.01, 4.8)], 16, rot((1, 0, 0), -90), (21, DEEP / 2 + 2, 962), dens=1.2, **k)


def glyph(im, px, t, x0, x1, y0, y1, colour):
    """One figure, pulled to fill its field from edge to edge: narrow and tall, to be read from far away. Millimetres, y down."""
    a = np.zeros((900, 900), F)
    words(a, 1.0, t, 450, 700, 700, FIRA % "ExtraBold")
    r, c = np.where(a.max(1) > 0.5)[0], np.where(a.max(0) > 0.5)[0]
    a = cv2.resize(a[r[0]:r[-1] + 1, c[0]:c[-1] + 1], (int(round((x1 - x0) * px)), int(round((y1 - y0) * px))), interpolation=cv2.INTER_AREA)[..., None]
    j, i = int(round(y0 * px)), int(round(x0 * px))
    im[j:j + a.shape[0], i:i + a.shape[1]] = im[j:j + a.shape[0], i:i + a.shape[1]] * (1 - a) + np.array(colour, F) * a


def face(px):
    """What stands on it: each decimetre a figure as big as goes, five centimetres of black and five of yellow beside it, a short stroke for every centimetre; the first decimetre over a metre is red."""
    W, H = int(WIDE * px), int(2000 * px)
    ye, bk, rd = (0.440, 0.275, 0.022), (0.012, 0.0115, 0.011), (0.330, 0.022, 0.014)
    im = np.zeros((H, W, 3), F) + np.array(ye, F)

    def rect(x0, x1, z0, z1, c):
        im[int(round((2000 - z1) * px)):int(round((2000 - z0) * px)), int(round(x0 * px)):int(round(x1 * px))] = c
    for d in range(20):
        z = d * 100.0
        red = d == 10
        if red:
            rect(0, 60, z, z + 100, rd)
        rect(0, 16, z, z + 50, bk if not red else (0.44, 0.40, 0.30))
        for c in range(10):
            rect(16, 21 if c % 5 else 24, z + 10 * c - 0.9, z + 10 * c + 0.9, bk if not red else (0.44, 0.40, 0.30))
        n, y = d % 10, 2000 - z
        if d:
            w = 9.0 if red or n == 1 else 0.0
            glyph(im, px, str(max(n, 1)) if red or n else "0", 26 + w, 57 - w, y - 88, y - 10, bk if not red else (0.52, 0.48, 0.38))
        if d > 10:                                                   # over one metre a red one stands before it
            glyph(im, px, "1", 3.5, 13.0, y - 94, y - 56, rd)
    rect(0, 60, 1996, 2000, rd)
    return im


def paint_staff(A):
    p, q = A.p, A.on
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n1, n2, n3 = fbm(p, 210, 41, 4), fbm(p, 34, 42, 5), fbm(p, 5, 43, 4)
    A.lay(np.ones(A.k), np.array([0.250, 0.158, 0.014], F) * (1 + 0.08 * n1 + 0.06 * n2)[:, None], 0.62)
    px = 3.0
    im = face(px)
    b = q("board") & (np.abs(A.n[:, 1]) > 0.75)
    k = np.where(b)[0]
    u = np.where(y[k] < 0, x[k], -x[k]) + WIDE / 2
    A.c[k] = np.stack([read(im[..., j].copy(), px, u, 2000 - z[k]) for j in range(3)], 1) * (1 + 0.05 * n1[k] + 0.05 * n2[k])[:, None]
    A.lay(q("cap") * 1.0, np.array([0.200, 0.198, 0.190], F) * (1 + 0.1 * n2)[:, None], 0.55, 0.4)
    A.lay(q("steel") * 1.0, np.array([0.210, 0.205, 0.195], F) * (1 + 0.1 * n2)[:, None], 0.50, 0.45)
    A.lay(q("steel", "cap") * sm(0.05, 0.4, n2 + 0.4 * n3) * 0.6, (0.105, 0.055, 0.028), 0.8, 0.1)
    # the paint is off along its edges and where it lay on rocks; the figures stay
    edge = 1 - A.rays(24, 8.0, inner=True)
    w = q("board") * sm(0.50, 0.66, 0.62 * edge + 0.40 * n2 + 0.26 * n3 + 0.10 * n1 + 0.10 * sm(300, 40, z))
    A.lay(w * 0.9, np.array([0.180, 0.142, 0.092], F) * (1 + 0.2 * n3)[:, None], 0.82)
    A.h -= w * 0.12
    sc = A.lines(7, 800, (8, 120), 1.0, 0.2)
    A.lay(q("board") * sc * np.clip(0.4 + n1, 0, 1) * 0.45, (0.230, 0.180, 0.110), 0.8)
    A.lay(sm(0.72, 0.35, A.ao) * 0.6, CLAY * 0.25, 0.88, 0.0)
    m = sm(0.10, 0.45, fbm(p * np.array([1, 1, 0.35], F), 70, 44, 5, 0.6) + 0.30 * sm(620, 60, z) - 0.12) * np.clip(0.6 + 0.6 * n3, 0, 1)
    A.lay(m * np.where(z < 640, 0.62, 0.35), CLAY * (0.75 + 0.2 * n2)[:, None], 0.86, 0.0)
    A.r = np.clip(A.r, 0.46, 1)


# ------------------------------------------------------------------ what the flood hung on the wall
def twigs(m, o="SM_River27_Twigs"):
    """The wall is x = 0, the heap stands out of it to +x: 1.1 m along the wall, up to 0.7 m high; its origin is where it rests."""
    r = rng(27)
    lib, root, straw = [], [], []
    for kind, n in ((lib, 6), (root, 4), (straw, 4)):
        for k in range(n):
            L = G.Mesh()
            if kind is lib:
                long, th, wig, part = r.uniform(280, 620), r.uniform(3.2, 7.5), 0.050, "twig"
            elif kind is root:
                long, th, wig, part = r.uniform(420, 760), r.uniform(9, 19), 0.105, "root"
            else:
                long, th, wig, part = r.uniform(180, 340), r.uniform(1.4, 2.3), 0.05, "straw"
            c = np.cumsum(np.concatenate([[[0, 0, 0]], np.stack([np.full(7, long / 7), r.normal(0, long * wig, 7), r.normal(0, long * wig, 7)], 1)]), 0) - [long / 2, 0, 0]
            P = spline(c, 26 if kind is root else 18)
            at = V3(9000, 700 * k, 900 * (1 + (kind is root) + 2 * (kind is straw)))
            taper = np.linspace(1, 0.35, len(P))
            lump = 1 + (0.16 * np.sin(np.linspace(0, 21, len(P)) + k) if kind is root else 0)
            L.tube(part, P + at, th * taper * lump, 9 if kind is root else 7 if kind is lib else 5, obj="_lib", dens=0.8 if kind is root else 1.1)
            for j in range(0 if kind is straw else 4 if kind is lib else 7):
                i = int(r.integers(4, len(P) - 3))
                d = unit(r.normal(size=3) * [0.5, 1, 1] + [0.8, 0, 0])
                e = r.uniform(50, 150) * (1.4 if kind is root else 1)
                w = spline(np.array([P[i], P[i] + d * e * 0.3, P[i] + d * e * 0.65 + r.normal(0, 0.10 * e, 3), P[i] + d * e + r.normal(0, 0.16 * e, 3)]), 9)
                L.tube(part, w + at, np.linspace(th * 0.45, 0.8, 9), 6, obj="_lib", dens=0.9)
            L.seat = at
            m += L
            kind.append(L)

    def lay(kind, n, spread, tilt, y_, z_, x_):
        for _ in range(n):
            M = rot((0, 0, 1), 90 + r.normal(0, spread)) @ rot((0, 1, 0), r.normal(0, tilt)) @ rot((1, 0, 0), r.uniform(0, 360))
            y = float(np.clip(r.normal(0, y_), -430, 430))
            m.copies(kind[int(r.integers(0, len(kind)))], M, (abs(r.normal(0, x_)) + 14, y, float(r.normal(0, 1) * z_ + 62 - 0.0004 * y * y)), obj=o)
    lay(root, 9, 13, 9, 180, 34, 46)
    lay(lib, 64, 17, 12, 200, 48, 66)
    lay(straw, 90, 24, 16, 210, 52, 74)
    for _ in range(9):                                               # some stand against the wall
        M = rot((1, 0, 0), r.normal(0, 20)) @ rot((0, 1, 0), -90 + r.uniform(6, 15)) @ rot((1, 0, 0), r.uniform(0, 360))
        m.copies(lib[int(r.integers(0, 6))], M, (r.uniform(24, 52), r.uniform(-330, 330), r.uniform(180, 330)), obj=o)
    for _ in range(12):                                              # and some hang out over the edge
        M = rot((0, 0, 1), r.normal(0, 34)) @ rot((0, 1, 0), r.uniform(18, 62)) @ rot((1, 0, 0), r.uniform(0, 360))
        m.copies(straw[int(r.integers(0, 4))], M, (r.uniform(110, 170), r.uniform(-330, 330), r.uniform(-30, 40)), obj=o)
    # foam, dried to a crust of bubbles: under and between them, and in rags up the wall
    spots = [((52, -150, 34), (70, 190, 46)), ((60, 190, 30), (74, 150, 40)), ((26, 20, 150), (30, 130, 74)), ((14, -230, 300), (16, 90, 80)), ((13, 150, 390), (15, 76, 66)), ((11, -40, 520), (13, 60, 76))]

    def foam(P):
        P = np.asarray(P, F)
        f = np.full(len(P), 1e3, F)
        for c, q in spots:
            f = np.minimum(f, ell(P, c, q))
        b1, b2 = cells(P, 34.0, 28), cells(P, 15.0, 29)
        return f + 9 * fbm(P, 52, 30, 4) - 5.5 * sm(0.62, 0.0, b1[0]) - 2.4 * sm(0.62, 0.0, b2[0]) + 3.2
    m.soft("foam", foam, (-14, -390, -30), (150, 380, 610), 5.0, 9000, obj=o, dens=0.75, drop=lambda c_, n_: c_[:, 0] < 2)
    c = np.array([[40, -330, 60], [120, -260, 118], [150, -160, 96], [96, -60, 150], [150, 40, 104], [178, 90, 40], [170, 130, -60], [158, 142, -170], [160, 150, -250]], float)
    m.tube("rope", spline(c, 80), 5.2, 9, obj=o, dens=1.0)
    for a in (-0.5, 0.2, 0.9):                                       # its end is frayed
        q = np.array([[160, 150, -250], [160 + 6 * math.cos(a), 150 + 14 * math.sin(a), -276], [160 + 16 * math.cos(a), 150 + 34 * math.sin(a), -304]])
        m.tube("rope", spline(q, 8), np.linspace(2.4, 0.9, 8), 6, obj=o, dens=0.8)


def paint_twigs(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 130, 51, 4), fbm(p, 22, 52, 5), fbm(p, 3.4, 53, 4)
    A.lay(np.ones(A.k), (0.05, 0.04, 0.03), 0.88)
    t, b, s = q("twig"), q("root"), q("straw")
    who = np.mod(np.sin(np.round(p[:, 1] / 700) * 12.9 + np.round(p[:, 2] / 900) * 78.2) * 43758.5, 1).astype(F)
    bark = fbm(np.stack([l[:, 0] / 6, np.cos(l[:, 1]) * 8, np.sin(l[:, 1]) * 8], 1), 4.0, 54, 4)
    A.lay((t | b) * 1.0, np.array([0.110, 0.085, 0.060], F) * ((0.6 + 0.8 * who) * (1 + 0.3 * bark + 0.15 * n3))[:, None], 0.88)
    A.lay((t | b) * sm(0.05, 0.4, n2 + 0.4 * who) * 0.7, np.array([0.235, 0.205, 0.160], F) * (1 + 0.15 * bark)[:, None], 0.90)            # washed bare and bleached
    A.h += (t * 0.4 + b * 1.0) * bark
    A.lay(s * 1.0, np.array([0.270, 0.212, 0.120], F) * (0.7 + 0.6 * who + 0.2 * n2)[:, None], 0.84)
    f = q("foam")
    A.lay(f * 1.0, np.array([0.400, 0.345, 0.245], F) * (1 + 0.10 * n1 + 0.08 * n2)[:, None], 0.90)
    for size, sd, deep in ((15.0, 29, 1.0), (6.5, 55, 0.6)):
        c = cells(p, size, sd)
        pore = sm(0.30, 0.12, c[0]) * (np.mod(c[2] * 5.3, 1) < 0.6)
        A.lay(f * pore * 0.65, (0.150, 0.112, 0.066), 0.95)
        A.h -= f * pore * deep * 1.3
        A.h += f * deep * 0.8 * sm(0.7, 0.2, c[0])
    A.lay(f * sm(0.1, 0.5, n1 + 0.3 * n2) * 0.45, (0.260, 0.205, 0.130), 0.92)
    c = q("rope")
    tw = np.sin(l[:, 0] * TAU / 16 + l[:, 1] * 3)
    A.lay(c * 1.0, np.array([0.040, 0.105, 0.200], F) * (1 + 0.22 * tw + 0.1 * n2)[:, None], 0.78)
    A.h += c * 0.8 * tw
    A.lay(c * sm(-0.05, 0.4, n1 + 0.5 * n2) * 0.55, CLAY * 0.9, 0.88)
    up = A.n[:, 2]
    A.lay(sm(0.3, 0.95, up) * (t | b | s) * np.clip(0.3 + 0.5 * n2, 0, 1) * 0.6, CLAY * 1.05, 0.93)
    A.lay(sm(0.45, 0.15, A.ao) * 0.6, (0.028, 0.022, 0.015), 0.92)
    A.r = np.clip(A.r, 0.6, 1)


OTHER = {"Water": water, "Digits": digits}
SLOTS = {"dot": "Dot"}
GROUPS = {"Tag": (tag, paint_tag, 1024, 1024, 6.0, 200), "Bolt": (bolt, paint_bolt, 1024, 1024, 14.0, 300), "Staff": (staff, paint_staff, 2048, 2048, 20.0, 1010), "Twigs": (twigs, paint_twigs, 2048, 2048, 110.0, 800)}
