# ==========================================================================
#  THE DROP  -  the stretcher of mission 1.3 and what goes with it (Blender 5.3)
#  A woman is found in the hanging block and lowered to the rope team. She is looked at from a metre for a whole minute, so
#  these are hero pieces, with a texture set of their own (Hero):
#
#    SM_Rescue_Stretcher         the basket as it hangs: tube rails, a moulded shell scuffed by years of use, lacing, runners, the
#                                four-leg bridle up to one ring, a rigging plate and two pulleys on the guide line, the tag line's eye;
#                                empty, with its pad and a folded blanket strapped in
#    SM_Rescue_Stretcher_Loaded  the same with her in it: wool blanket, foil blanket over it, five straps pulled down, head blocks,
#                                collar, helmet with its visor down and fogged by her breath, one hand out holding the rail
#    SM_Rescue_Crib, SM_Rescue_CribStack   a worn hardwood cribbing block, 10 x 10 x 45 cm, and six of them stacked
#    SM_Rescue_Ladder            a two-section alloy extension ladder, 7.5 m, standing along Z from its feet, climbed from +X
#    SM_Rescue_ThrowBag          a throw bag with three metres of its line spilled
#
#  The stretchers' origin is the point where the pulleys sit on the guide line; the line runs along X and the basket hangs level
#  below, its head end towards +X. The game's material (M_Fire_Load) lets the chest of the loaded one rise and fall.
#
#      blender -b --factory-startup -P blender/td_fire_stretcher.py -- [--stats]
#      blender -b --factory-startup -P blender/td_fire_bake.py -- hero      bakes and exports them
# ==========================================================================
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
import td_fire_engine as V  # noqa: E402
from td_fire_lib import PI, TAU, Kit, Matrix, Vector, X, Y, Z, bpy, circle, fillet, front, inset, move, np, rear, rrect, side, top, turn  # noqa: E402
from td_sdf import Ellipsoid, Grid, RoundCone  # noqa: E402

RAIL = -1.32                       # the top rail's height below the guide line
HALF = 1.065                       # half the basket's length
STRAPS = (0.46, 0.275, -0.13, -0.43, -0.74)
BAND = [(-0.024, -0.0013), (0.024, -0.0013), (0.024, 0.0013), (-0.024, 0.0013)]
THIN = [(-0.0125, -0.0012), (0.0125, -0.0012), (0.0125, 0.0012), (-0.0125, 0.0012)]


def shape(t):
    """Half the basket's width and its depth, t from the head end (0) to the foot end (1)."""
    w = 0.305 - 0.055 * max(0.0, (t - 0.42) / 0.58)
    e, k = 0.14, 1.0
    if t < e:
        k = math.sqrt(max(0.0, 1 - ((e - t) / e) ** 2.4))
    if t > 1 - e:
        k = math.sqrt(max(0.0, 1 - ((t - 1 + e) / e) ** 2.4))
    return w * (0.42 + 0.58 * k), 0.185 * (0.14 + 0.86 * k ** 0.8)


def tx(t):
    return HALF - 2 * HALF * t


def xt(x):
    return (HALF - x) / (2 * HALF)


def half_w(x):
    return shape(min(1.0, max(0.0, xt(x))))[0]


def wall(t, a, off=0.0):
    """A point of the shell: a runs from the +Y rim (0) under the bottom to the -Y rim (pi)."""
    w, d = shape(t)
    c, s = math.cos(a), math.sin(a)
    rib = 0.0035 * max(0.0, math.cos(TAU * t * 10.0)) ** 6 * abs(s) ** 0.6 if 0.1 < t < 0.9 else 0.0
    o = off + rib
    return Vector((tx(t), (w + o) * math.copysign(abs(c) ** 0.60, c), -(d + o) * abs(s) ** 0.55))


def oriented(ob):
    """Turns a closed mesh right side out."""
    bm = L.bmesh.new()
    bm.from_mesh(ob.data)
    L.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    if bm.calc_volume(signed=True) < 0:
        L.bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


HOLES = (0.155, 0.325, 0.50, 0.675, 0.845)


def shell(K):
    """The moulded shell, 6 mm thick, with its ten hand holes cut right through."""
    m = 22
    ts = [0.0, 0.008, 0.02, 0.04, 0.07, 0.105, 0.14] + [0.14 + 0.72 * i / 54 for i in range(1, 54)] + [0.86, 0.895, 0.93, 0.96, 0.98, 0.992, 1.0]
    A = Kit()
    rings = []
    for t in ts:
        outer = [wall(t, PI * i / m) for i in range(m + 1)]
        inner = [wall(t, PI * i / m, -0.0062) for i in range(m + 1)]
        for p in (inner[0], inner[-1]):
            p.z = 0.0
        rings.append(outer + inner[::-1])
    A.loft("p", rings)
    ob = oriented(L.solid(A))
    cut = []
    for t in HOLES:
        w, _ = shape(t)
        for s in (1, -1):
            q = Kit()
            lp = rrect(tx(t) - 0.078, -0.083, tx(t) + 0.078, -0.043, 0.0199, 6)
            q.loft("p", [[(x, s * y, z) for x, z in lp] for y in (w * 0.55, w * 1.35)])
            cut.append(oriented(L.solid(q)))
    L.carve(ob, cut)
    me = ob.data
    bm = L.bmesh.new()
    bm.from_mesh(me)
    L.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(50)]
    L.bmesh.ops.bevel(bm, geom=ed, offset=0.0016, offset_type='OFFSET', segments=1, affect='EDGES', clamp_overlap=True, profile=0.5)
    bm.to_mesh(me)
    bm.free()
    K.take(ob, lambda p, n: "LitterShell")
    bpy.data.objects.remove(ob)


def basket(K):
    with K.use("Hero", 1.0), K.at(move(0, 0, RAIL)):
        shell(K)
        ts = [0.0, 0.012, 0.03, 0.06, 0.10, 0.14] + [0.14 + 0.72 * i / 22 for i in range(1, 22)] + [0.86, 0.90, 0.94, 0.97, 0.988, 1.0]
        edge = [wall(t, 0.0, 0.002) for t in ts] + [wall(t, PI, 0.002) for t in ts[::-1]]
        K.tube("RailAlu", fillet(edge, 0.05, 2, True), 0.0127, 12, closed=True)
        for s in (0, 1):                                                       # the lower side rails and the runners
            K.tube("RailAlu", [wall(t, 0.62 if s == 0 else PI - 0.62, 0.0115) for t in [0.07 + 0.86 * i / 26 for i in range(27)]], 0.0095, 9)
            y = 0.150 if s == 0 else -0.150
            K.tube("RailAlu", fillet([(0.90, y, -0.140), (0.78, y, -0.2025), (-0.78, y * 0.86, -0.2025), (-0.90, y * 0.86, -0.140)], 0.09, 6), 0.0115, 10)
        for t in (0.085, 0.24, 0.41, 0.59, 0.76, 0.915):                      # hoops under it from rail to rail
            K.tube("RailAlu", [wall(t, PI * i / 20, 0.0095) for i in range(21)], 0.0088, 9)
            for a in (0.0, PI):                                                # welded to the top rail
                p = wall(t, a, 0.006)
                K.lathe("RailAlu", p + Z * -0.004, (0, 0, -1), [(0.0155, 0.0), (0.0145, 0.006), (0.0098, 0.013)], 12)
        for t in [0.06 + 0.88 * i / 9 for i in range(10)]:                     # clips that hold the shell to the rail, riveted
            for a, s in ((0.0, 1), (PI, -1)):
                p = wall(t, a, 0.002)
                if min(abs(t - q) for q in (0.085, 0.24, 0.41, 0.59, 0.76, 0.915)) < 0.018:
                    continue
                K.sweep("Steel", [p + Vector((0, 0.0140 * math.cos(b) * s, 0.0140 * math.sin(b))) for b in [PI * 1.15 - PI * 1.42 * i / 8 for i in range(9)]] + [p + Vector((0, -0.0095 * s, -0.030))],
                        [(-0.009, -0.0008), (0.009, -0.0008), (0.009, 0.0008), (-0.009, 0.0008)], up=(1, 0, 0))
                K.rivet("Steel", p + Vector((0, -0.0105 * s, -0.024)), (0, -s, 0), 0.0042, 0.0022)
        # lacing: a cord wound round the rail, its turns not quite even
        rg = random.Random(3)
        for a, s in ((0.0, 1), (PI, -1)):
            pts, ph = [], 0.6 if s > 0 else 2.2
            n = 9 * 9
            for i in range(n + 1):
                t = 0.10 + 0.80 * i / n
                b = ph + i * TAU / 9.0 + 0.35 * math.sin(i * 0.31)
                p = wall(t, a, 0.002)
                r = 0.0172 if math.sin(b) > -0.2 else 0.0195
                pts.append(p + Vector((0.0, r * math.cos(b) * s, r * math.sin(b))))
            K.tube("RopeWhite", pts, 0.0038, 6)
        # the service's name on both sides, laid on the shell's own curve
        with K.use(td=1.9):
            for sd in (1, -1):
                for t, body, hgt, fit in ((0.4125, "GRAYBRIDGE FRS", 0.027, 0.20), (0.5875, "RESCUE 1", 0.034, 0.17)):
                    q = Kit()
                    q.text("InkFaded", body, hgt, z=0.0, edge=False, res=2, fit=fit)
                    a0 = 0.285
                    ln = (wall(t, a0 + 0.02) - wall(t, a0 - 0.02)).length / 0.04       # metres round the shell per radian
                    vs = []
                    for vx, vy, _ in q.v:
                        a = a0 - vy / ln
                        vs.append(wall(xt(tx(t) - sd * vx), a if sd > 0 else PI - a, 0.0009))
                    K.add(vs, q.f, "InkFaded")
        # the foot end: a D ring on a webbing strop for the tag line
        K.sweep("WebYellow", [(-HALF - 0.016, y, z) for y, z in ((-0.0, -0.034), (-0.0, -0.006), (0.0, 0.0162))] + [(-HALF + 0.014, 0, 0.012), (-HALF + 0.016, 0, -0.012), (-HALF - 0.010, 0, -0.030)], BAND, up=(0, 1, 0))
        c = Vector((-HALF - 0.018, 0, -0.058))
        K.tube("Steel", fillet([c + Vector((0, -0.030, 0.024)), c + Vector((0, 0.030, 0.024)), c + Vector((0, 0.026, -0.020)), c + Vector((0, 0, -0.036)), c + Vector((0, -0.026, -0.020))], 0.014, 5, True), 0.0042, 9, closed=True)


def link(K, M, mat, s=1.0, r=0.0058):
    """An offset-D carabiner in the frame's xy plane, 11 cm long at s = 1, its gate and screwed sleeve on -x."""
    with K.at(M):
        pts = fillet([(0.004, 0.055, 0), (0.030, 0.048, 0), (0.031, -0.030, 0), (0.014, -0.055, 0), (-0.012, -0.055, 0), (-0.024, -0.040, 0), (-0.024, 0.042, 0)], 0.013, 4, True)
        K.tube(mat, [p * s for p in pts], r * s, 9, closed=True, sy=1.25)
        K.lathe("SteelBright", Vector((-0.0240, -0.016, 0)) * s, Y, [(0.0060 * s, -0.004 * s), (0.0092 * s, 0.0), (0.0092 * s, 0.026 * s), (0.0060 * s, 0.030 * s)], 14, mod=lambda i, q, h: 0.0006 * s if i % 2 else 0.0)


def rigging(K):
    """From the guide line down: two pulleys, a rigging plate, the ring, four bridle legs to the rail."""
    with K.use("Hero", 1.5):
        for sx in (1, -1):
            x = sx * 0.088
            for s in (1, -1):                                                 # side plates: a rounded shield, the axle's nut
                with K.at(L.frame((x, s * 0.0165, 0.0), X, Z, -Y)):
                    lp = V.P2([(-0.020, -0.082), (0.020, -0.082), (0.041, 0.020), (0.032, 0.062), (-0.032, 0.062), (-0.041, 0.020)], 0.018, 6)
                    V.slab(K, "AluRed", lp, [circle(0, -0.062, 0.0092, 20), circle(-0.018, -0.022, 0.0065, 14), circle(0.018, -0.022, 0.0065, 14)], 0.0048, 0.0010)
                K.lathe("SteelBright", (x, s * 0.0188, 0.0300), (0, s, 0), [(0.0125, 0.0), (0.0125, 0.0022), (0.0105, 0.0036), (0.0050, 0.0036), (0.0040, 0.0022), (0, 0.0022)], 24)
                with K.use(td=2.4), K.at(side(s, 0.0189, x, 0.052)):
                    K.text("InkWhite", "36 KN" if s > 0 else "RESCUE 1", 0.0062, z=0.0002, edge=False, res=1, fit=0.036)
            K.lathe("SteelBright", (x, -0.0125, 0.0300), Y, [(0, 0), (0.0300, 0.0), (0.0310, 0.0018), (0.0252, 0.0075), (0.0243, 0.0125), (0.0252, 0.0175), (0.0310, 0.0232), (0.0300, 0.0250), (0, 0.0250)], 36)
            link(K, L.frame((x, 0.0, -0.1235), Y, Z, X) @ turn(180, 'Z') @ turn(5 * sx, 'Y'), "SteelBright", 1.15, 0.0054)      # through the pulley's hole and the plate's
        # the rigging plate
        with K.at(L.frame((0, 0, -0.205), X, Z, -Y)):
            lp = V.P2([(-0.118, 0.046), (0.118, 0.046), (0.105, -0.012), (0.030, -0.066), (-0.030, -0.066), (-0.105, -0.012)], 0.022, 6)
            V.slab(K, "AluBlue", lp, [circle(x, 0.022, 0.0105, 20) for x in (-0.088, -0.030, 0.030, 0.088)] + [circle(0, -0.042, 0.0115, 22)] + [circle(x, -0.018, 0.0085, 16) for x in (-0.050, 0.050)], 0.0095, 0.0016)
        with K.use(td=2.4):
            for s in (1, -1):
                with K.at(side(s, 0.0048, 0, -0.2045)):
                    K.text("InkWhite", "MBS 45 KN     GRAYBRIDGE FRS", 0.0068, z=0.0002, edge=False, res=1, fit=0.13)
        link(K, L.frame((0, 0, -0.296), Y, Z, X), "SteelBright", 1.05, 0.0062)
        ring = Vector((0, 0, -0.400))
        K.tube("SteelBright", [ring + X * 0.050 * math.cos(TAU * i / 40) + Z * 0.050 * math.sin(TAU * i / 40) for i in range(40)], 0.0062, 12, closed=True)
    legs = ((0.70, 1, "RopeRed"), (0.70, -1, "RopeRed"), (-0.70, 1, "RopeBlue"), (-0.70, -1, "RopeBlue"))
    with K.use("Hero", 1.2):
        for x, s, m in legs:
            w = half_w(x) + 0.002
            foot = Vector((x, s * w, RAIL))
            a = ring + Vector((math.copysign(0.020, x), s * 0.004, -0.0455))
            clip = foot + (a - foot).normalized() * 0.074
            d = (clip - a).normalized()
            sd = d.cross(Vector((1, 0, 0) if abs(d.x) < 0.8 else (0, 1, 0))).normalized()
            for end, u, e in ((a, d, 1), (clip, -d, -1)):                       # an eye with a thimble at each end, its splice under a sleeve
                eye = [end + u * (0.024 - 0.024 * math.cos(b)) + sd * 0.0145 * math.sin(b) * (1.0 - 0.18 * math.cos(b)) for b in [TAU * i / 16 for i in range(16)]]
                K.tube(m, eye, 0.0056, 8, closed=True)
                K.tube("SteelBright", [end + u * (0.024 - 0.0182 * math.cos(b)) + sd * 0.0092 * math.sin(b) for b in [TAU * i / 14 for i in range(14)]], 0.0028, 6, closed=True)
                K.lathe("PlasticBlack", end + u * 0.048, u, [(0.0062, 0.0), (0.0098, 0.003), (0.0098, 0.082), (0.0062, 0.088)], 14)
            q0, q1 = a + d * 0.046, clip - d * 0.046
            sag = Vector((0, 0, -0.004))
            K.tube(m, [q0.lerp(q1, i / 14) + sag * math.sin(PI * i / 14) for i in range(15)], 0.0056, 9)
            # the leg's adjuster a third of the way up: a cinched prusik and its tail
            p = clip.lerp(a, 0.24)
            for i in range(5):
                c = p - d * 0.0095 * i
                K.tube("RopeWhite", [c + (sd * math.cos(b) + d.cross(sd) * math.sin(b)) * 0.0088 - d * 0.0095 * j / 10 for j, b in enumerate([TAU * j / 10 for j in range(11)])], 0.0030, 6)
            up = (a - foot).normalized()
            link(K, L.frame(foot + up * 0.036, Vector((up.z, 0, -up.x)).normalized() if abs(up.y) < 0.9 else X, up, Vector((up.z, 0, -up.x)).normalized().cross(up)), "SteelBright", 0.92)


def frame_yz(p, up):
    return p


def strap_path(x, top_z, w):
    """A strap across the basket at x, pulled tight: the taut outline over (y, z) points, down round both rails."""
    pts = [(-w - 0.0002, 0.0150)] + [(y, z) for y, z in top_z if abs(y) < w - 0.022] + [(w + 0.0002, 0.0150)]
    hull = []
    for p in sorted(pts):
        while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0]) >= 0:
            hull.pop()
        hull.append(p)
    return hull


def strap(K, x, hull, w, mat="WebYellow", buckle=0.06, lean=0.0):
    P = []
    for s in (-1,):
        P += [(x, -w + 0.004, -0.034), (x, -w - 0.0125, -0.012), (x, -w - 0.0145, 0.004)]
    inner = [(x + lean * y, y, z) for y, z in hull]
    dense = []
    for a, b in zip(inner, inner[1:]):
        a, b = Vector(a), Vector(b)
        k = max(1, int((b - a).length / 0.02))
        dense += [a.lerp(b, i / k) for i in range(k)]
    dense.append(Vector(inner[-1]))
    P += dense + [(x, w + 0.0145, 0.004), (x, w + 0.0125, -0.012), (x, w - 0.004, -0.034)]
    K.sweep(mat, [Vector(p) for p in P], BAND, up=(1, 0, 0))
    # the buckle where it lies highest on the near side, its tail tucked back
    def at(y):
        for (y0, z0), (y1, z1) in zip(hull, hull[1:]):
            if y0 <= y <= y1:
                return z0 + (z1 - z0) * (y - y0) / max(y1 - y0, 1e-6)
        return hull[-1][1]
    y = buckle
    t = Vector((lean * 0.03, 0.03, at(y + 0.015) - at(y - 0.015))).normalized()
    n = X.cross(t).normalized()
    with K.use(td=1.8), K.at(L.frame((x + lean * y, y, at(y) + 0.0022), t, n.cross(t), n)):
        for sx in (-0.026, 0.022):
            K.box("SteelBright", (sx, -0.030, -0.001), (sx + 0.0055, 0.030, 0.0060), 0.0015)
        for sy in (-0.030, 0.0255):
            K.box("SteelBright", (-0.026, sy, -0.001), (0.0275, sy + 0.0045, 0.0060), 0.0015)
        K.box("Steel", (-0.008, -0.0265, 0.003), (0.012, 0.0265, 0.0105), 0.0025)
        K.box(mat, (0.026, -0.024, 0.0022), (0.110, 0.024, 0.0048), 0.0008)
        K.box("PlasticBlack", (0.075, -0.026, 0.0018), (0.082, 0.026, 0.0062), 0.0012)


def empty(K):
    """The empty stretcher's inside: foam pad, five straps laid across and buckled, a folded wool blanket under the first two, a foil packet."""
    with K.use("Hero", 0.8), K.at(move(0, 0, RAIL)):
        K.box("PadBlue", (-0.80, -0.195, -0.1720), (0.84, 0.195, -0.138), 0.012)
        for i in range(3):                                                    # the blanket, folded in three
            z = -0.1375 + i * 0.026
            K.box("Wool", (0.205 + 0.006 * i, -0.170 + 0.004 * i, z), (0.545 - 0.004 * i, 0.172 - 0.005 * i, z + 0.026), 0.011)
        K.cyl("Wool", (0.550, -0.166, -0.0985), (0.550, 0.166, -0.0985), 0.0385, 16, 0.006)
        with K.at(move(-0.12, 0.05, -0.136), turn(17)):                       # a foil blanket still in its wrapper
            K.box("FoilGold", (-0.065, -0.045, 0.0), (0.065, 0.045, 0.018), 0.006)
        for x in STRAPS:
            w = half_w(x) + 0.002
            under = -0.060 if 0.2 < x < 0.56 else -0.136
            tz = [(y, under + 0.004) for y in np.linspace(-0.19, 0.19, 15)] if under > -0.1 else [(y, -0.133) for y in np.linspace(-0.15, 0.15, 13)]
            if under > -0.1:
                hull = strap_path(x, tz, w)
            else:                                                            # loose: it hangs down onto the pad and back up
                hull = [(-w - 0.0002, 0.0150), (-w + 0.030, 0.0100), (-0.205, -0.070), (-0.165, -0.128)] + [(y, z + 0.003 * math.sin(y * 40 + x * 9)) for y, z in tz] + [(0.165, -0.126), (0.205, -0.066), (w - 0.030, 0.0100), (w + 0.0002, 0.0150)]
            strap(K, x, hull, w, buckle=0.05 if x > 0 else -0.04)


# ------------------------------------------------------------------ her
def tri_noise(x, y, scale, seed):
    """Flat facets meeting in creases, as crushed foil has: heights at random on a triangular lattice, plane between them, -1..1."""
    u, v = x / scale, y / scale
    s = (u + v) * 0.3660254
    i, j = np.floor(u + s), np.floor(v + s)
    t = (i + j) * 0.2113249
    a, b = u - (i - t), v - (j - t)
    up = a > b
    i1, j1 = np.where(up, 1, 0), np.where(up, 0, 1)
    def rnd(p, q):
        h = np.sin(p * 127.1 + q * 311.7 + seed * 74.7) * 43758.5453
        return (h - np.floor(h)) * 2 - 1
    # barycentric weights in the skewed frame
    fx, fy = u + s - i, v + s - j
    w2 = np.minimum(fx, fy)
    w1 = np.abs(fx - fy)
    w0 = 1 - np.maximum(fx, fy)
    return w0 * rnd(i, j) + w1 * rnd(i + i1, j + j1) + w2 * rnd(i + 1, j + 1)


def soft_noise(x, y, scale, seed):
    u, v = x / scale + seed * 3.7, y / scale - seed * 1.9
    return 0.5 * np.sin(u * 1.0 + 1.3 * np.sin(v * 0.9 + seed)) * np.cos(v * 1.1 + 0.8 * np.sin(u * 0.7)) + 0.5 * np.sin(u * 2.3 + v * 1.7 + seed)


def crumple(x, y, seed=1.0):
    wx = x + 0.012 * soft_noise(x, y, 0.045, seed) + 0.004 * soft_noise(x, y, 0.016, seed + 2)
    wy = y + 0.012 * soft_noise(x, y, 0.045, seed + 5) + 0.004 * soft_noise(x, y, 0.016, seed + 7)
    return 0.0068 * tri_noise(wx, wy, 0.088, seed) + 0.0036 * tri_noise(wx, wy, 0.041, seed + 1) + 0.0013 * tri_noise(wx, wy, 0.019, seed + 2)


ARM = {"shoulder": (0.50, 0.185, -0.045), "elbow": (0.235, 0.222, -0.050), "wrist": (0.040, 0.250, 0.040)}


def body_top(Xg, Yg):
    """The height of her body under the blankets (rail plane = 0), lying on the pad at -0.136: smooth union of round shapes."""
    top_z = np.full(Xg.shape, -0.16)
    def blob(cx, cy, cz, rx, ry, rz, k=0.02):
        nonlocal top_z
        q = 1 - ((Xg - cx) / rx) ** 2 - ((Yg - cy) / ry) ** 2
        z = np.where(q > 0, cz + rz * np.sqrt(np.maximum(q, 0)), cz - 0.6 * np.sqrt(np.maximum(-q, 0)) * rz - 0.02)
        d = top_z - z
        h = np.clip(0.5 - 0.5 * d / k, 0, 1)
        top_z = top_z * (1 - h) + z * h + k * h * (1 - h)
    def limb(a, b, ra, rb, k=0.018):
        n = 9
        for i in range(n):
            t = i / (n - 1)
            r = ra + (rb - ra) * t
            blob(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, r * 1.25, r, r, k)
    blob(0.365, 0.0, -0.040, 0.195, 0.165, 0.112, 0.03)                    # ribcage
    blob(0.400, 0.070, 0.000, 0.085, 0.072, 0.072, 0.03)                   # breast
    blob(0.400, -0.070, 0.000, 0.085, 0.072, 0.072, 0.03)
    blob(0.130, 0.0, -0.055, 0.170, 0.142, 0.092, 0.04)                    # belly
    blob(-0.045, 0.0, -0.060, 0.150, 0.178, 0.098, 0.04)                   # hips
    limb((-0.08, 0.088, -0.068), (-0.455, 0.092, -0.022), 0.080, 0.056)    # thighs up to knees that are a little bent
    limb((-0.08, -0.088, -0.068), (-0.470, -0.080, -0.034), 0.080, 0.056)
    limb((-0.455, 0.092, -0.022), (-0.855, 0.078, -0.090), 0.054, 0.038)   # shins
    limb((-0.470, -0.080, -0.034), (-0.860, -0.070, -0.092), 0.054, 0.038)
    blob(-0.905, 0.085, -0.070, 0.050, 0.040, 0.118, 0.02)                 # feet, toes up and fallen outwards
    blob(-0.905, -0.088, -0.070, 0.050, 0.042, 0.108, 0.02)
    limb(ARM["shoulder"], ARM["elbow"], 0.050, 0.042)                       # the arm she holds on with, down to the elbow
    limb((0.50, -0.185, -0.045), (0.20, -0.215, -0.070), 0.050, 0.040)      # the other arm, its hand on her belly
    limb((0.20, -0.215, -0.066), (0.135, -0.030, 0.052), 0.036, 0.026)
    blob(0.575, 0.0, -0.068, 0.095, 0.205, 0.088, 0.03)                    # shoulders
    limb((0.600, 0.0, -0.012), (0.760, 0.0, 0.004), 0.066, 0.070, 0.03)       # neck, in its collar
    return top_z


def drape(obst, bound, fixed, sag=0.00022, rounds=700):
    """A sheet laid over obst: held at bound where fixed, elsewhere pulled flat and never below what is under it."""
    h = np.maximum(obst, bound)
    for _ in range(rounds):
        a = np.zeros_like(h)
        a[1:-1, 1:-1] = (h[2:, 1:-1] + h[:-2, 1:-1] + h[1:-1, 2:] + h[1:-1, :-2]) * 0.25
        a[0, :], a[-1, :], a[:, 0], a[:, -1] = h[1, :], h[-2, :], h[:, 1], h[:, -2]
        h = np.maximum(a - sag, obst)
        h = np.where(fixed, bound, h)
    return h


def sheet(K, mat, xs, ys, H, keep=None, lift=0.0):
    """A height field as a mesh, facing up; keep masks its cells; mat may be a function of the cell."""
    nx, ny = len(xs), (ys.shape[1] if ys.ndim == 2 else len(ys))
    vs = [(xs[i], ys[i, j] if ys.ndim == 2 else ys[j], H[i, j] + lift) for i in range(nx) for j in range(ny)]
    fs, ms = [], []
    for i in range(nx - 1):
        for j in range(ny - 1):
            if keep is not None and not keep[i, j]:
                continue
            a, b, c, d = i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1
            up = [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]          # diagonals by turns, so no crease follows the grid
            fs += up
            ms += [mat if isinstance(mat, str) else mat(i, j)] * 2
    K.add(vs, fs, ms)


def nets(F, lo, h):
    """Surface nets: the zero surface of a sampled distance field as quads, vertices at the mean of the crossings round each cell."""
    s = F < 0
    nx, ny, nz = F.shape
    acc = np.zeros((nx - 1, ny - 1, nz - 1, 3), dtype=np.float64)
    cnt = np.zeros((nx - 1, ny - 1, nz - 1), dtype=np.int32)
    for ax in range(3):
        o = [q for q in range(3) if q != ax]
        A = [slice(None)] * 3
        B = [slice(None)] * 3
        A[ax], B[ax] = slice(0, -1), slice(1, None)
        fa, fb = F[tuple(A)], F[tuple(B)]
        cross = (fa < 0) != (fb < 0)
        t = np.where(cross, fa / np.where(cross, fa - fb, 1.0), 0.0)
        for d0 in (0, 1):
            for d1 in (0, 1):
                S = [slice(None)] * 3
                S[o[0]] = slice(d0, F.shape[o[0]] - 1 + d0)
                S[o[1]] = slice(d1, F.shape[o[1]] - 1 + d1)
                c, tt = cross[tuple(S)], t[tuple(S)]
                cnt += c
                acc[..., ax] += np.where(c, tt, 0.0)
                acc[..., o[0]] += np.where(c, float(d0), 0.0)
                acc[..., o[1]] += np.where(c, float(d1), 0.0)
    act = cnt > 0
    idx = -np.ones(act.shape, dtype=np.int64)
    idx[act] = np.arange(act.sum())
    cells = np.argwhere(act)
    v = (cells + acc[act] / cnt[act][:, None]) * h + np.asarray(lo)
    quads = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        A = [slice(1, -1)] * 3
        A[ax] = slice(0, -1)
        B = [slice(1, -1)] * 3
        B[ax] = slice(1, None)
        a, b = s[tuple(A)], s[tuple(B)]
        for flip, m in ((False, a & ~b), (True, ~a & b)):
            e = np.argwhere(m)
            if not len(e):
                continue
            base = e.copy()
            base[:, u] += 1
            base[:, w] += 1
            def cell(du, dw):
                c = base.copy()
                c[:, u] -= du
                c[:, w] -= dw
                return idx[c[:, 0], c[:, 1], c[:, 2]]
            q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
            quads.append(q[:, ::-1] if flip else q)
    return v, np.concatenate(quads)


def smooth_mesh(v, f, rounds=3, k=0.5):
    n = len(v)
    for _ in range(rounds):
        acc, cnt = np.zeros((n, 3)), np.zeros(n)
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            for p, q in ((a, b), (b, a)):
                np.add.at(acc, f[:, p], v[f[:, q]])
                np.add.at(cnt, f[:, p], 1)
        v = v + (acc / np.maximum(cnt, 1)[:, None] - v) * k
    return v


def hand(K):
    """Her right hand on the rail, held as one holds an armrest: the palm on top, the fingers over the outside, the thumb down the inside;
    the wrist, and a knitted cuff that has ridden up her arm."""
    rz, ry = 0.0, half_w(-0.02) + 0.002
    F = Vector((-0.70, 0.70, -0.06)).normalized()                         # from the wrist to the knuckles
    B = (Z - F * Z.dot(F)).normalized()
    S = B.cross(F).normalized()                                          # towards the thumb
    C = Vector((-0.012, ry - 0.030, rz + 0.0335))
    W = C - F * 0.052 + B * 0.006
    E = Vector(ARM["elbow"]) + Vector((0, 0, 0.010))
    g = Grid((-0.125, ry - 0.150, -0.075), (0.135, ry + 0.065, 0.085), 0.0026, far=0.05)
    add = lambda a, b, r1, r2, k: g.add(RoundCone(tuple(a), tuple(b), r1, r2), k)
    fw = (E - W).normalized()
    add(W + fw * 0.070, W + fw * 0.012, 0.0265, 0.0205, 0.0)                # forearm, flattened at the wrist by a second bone beside it
    add(W + fw * 0.070 + S * 0.006, W + S * 0.0095, 0.0225, 0.0165, 0.012)
    add(W + fw * 0.070 - S * 0.006, W - S * 0.0095, 0.0225, 0.0160, 0.012)
    tips = []
    spec = ((0.0265, 0.0385, 0.0092, 1.00), (0.0085, 0.0425, 0.0094, 1.08), (-0.0095, 0.0395, 0.0089, 1.02), (-0.0265, 0.0335, 0.0079, 0.84))
    for i, (o, reach, r, ln) in enumerate(spec):
        kn = C + F * reach + S * o + B * (0.0015 - 0.004 * abs(i - 1.2))
        add(W + S * o * 0.42 + B * 0.001, kn, 0.0118, r + 0.0018, 0.010)      # the bone in the back of the hand
        g.add(Ellipsoid(tuple(kn + B * 0.0022), (r * 1.12, r * 1.05, r * 0.95)), 0.006)  # its knuckle
        Fh = Vector((F.x, F.y, 0)).normalized()
        c = kn + Fh * ((ry - kn.y) / Fh.y)
        c.z = rz
        a, b = 0.0129 / Fh.y + r * 0.96, 0.0129 + r * 0.96                    # round the rail, cut slantwise
        path = [kn]
        for ph in (66, 38, 10, -20, -48, -72, -92):
            t = math.radians(ph)
            path.append(c + Fh * a * math.cos(t) + Z * b * math.sin(t))
        want = 0.0865 * ln
        out, used = [path[0]], 0.0
        for p, q in zip(path, path[1:]):
            d = (q - p).length
            if used + d > want:
                out.append(p.lerp(q, (want - used) / d))
                break
            used += d
            out.append(q)
        tot = sum((q - p).length for p, q in zip(out, out[1:]))
        s = 0.0
        for p, q in zip(out, out[1:]):
            d = (q - p).length
            r1, r2 = r * (1.0 - 0.20 * s / tot), r * (1.0 - 0.20 * (s + d) / tot)
            add(p, q, r1, r2, 0.0035)
            s += d
        for fr in (0.50, 0.78):                                              # the joints stand a little proud
            q, u = 0.0, fr * tot
            for p0, p1 in zip(out, out[1:]):
                d = (p1 - p0).length
                if q + d >= u:
                    m = p0.lerp(p1, (u - q) / d)
                    n = (m - c).normalized()
                    g.add(Ellipsoid(tuple(m + n * r * 0.18), (r * 0.98, r * 0.98, r * 0.98)), 0.004)
                    break
                q += d
        tips.append((out[-2], out[-1], c, r * 0.80))
    for i in range(3):                                                       # webs between the fingers' roots
        o0, o1 = spec[i][0], spec[i + 1][0]
        p = C + F * 0.031 + S * (o0 + o1) / 2 - B * 0.004
        g.add(Ellipsoid(tuple(p), (0.010, 0.010, 0.0065)), 0.008)
    g.add(Ellipsoid(tuple(C - F * 0.012 + S * 0.018 - B * 0.010), (0.022, 0.017, 0.0135)), 0.012)   # the ball of the thumb
    g.add(Ellipsoid(tuple(C - F * 0.014 - S * 0.020 - B * 0.008), (0.021, 0.012, 0.0120)), 0.012)   # the heel of the hand
    T = [C - F * 0.024 + S * 0.021 - B * 0.004, C + F * 0.004 + S * 0.0315 - B * 0.013, Vector((C.x - 0.040, ry - 0.0258, rz + 0.004)), Vector((C.x - 0.064, ry - 0.0235, rz - 0.003))]
    for p, q, r1, r2, k in zip(T, T[1:], (0.0135, 0.0112, 0.0100), (0.0112, 0.0100, 0.0084), (0.012, 0.004, 0.003)):
        add(p, q, r1, r2, k)
    for i, (o, reach, r, ln) in enumerate(spec):                             # tendons, faint
        kn = C + F * reach + S * o
        add(W + S * o * 0.40 + B * 0.0105, kn + B * 0.0072, 0.0022, 0.0028, 0.007)
    v, f = nets(g.F, g.lo, g.h)
    v = smooth_mesh(v, f, 2, 0.45)
    with K.use("Hero", 2.6):
        K.add([tuple(p) for p in v], [tuple(int(k) for k in q) for q in f], "Skin")
        for p, q, c, r in tips:                                              # nails
            d = (q - p).normalized()
            n = (q - c)
            n = (n - d * n.dot(d)).normalized()
            m = q - d * 0.0015 + n * r * 0.80
            K.loft("Nail", [[m + d * (0.0058 * math.cos(a) * s) + d.cross(n) * (0.0044 * math.sin(a) * s) + n * h * 0.0010 for a in [TAU * i / 14 for i in range(14)]] for s, h in ((1.0, 0.0), (0.93, 1.0), (0.45, 1.25))], caps=(False, True))
        d = (T[-1] - T[-2]).normalized()
        n = (Vector((0, -1, 0.35)) - d * Vector((0, -1, 0.35)).dot(d)).normalized()
        m = T[-1] - d * 0.001 + n * 0.0068
        K.loft("Nail", [[m + d * (0.0068 * math.cos(a) * s) + d.cross(n) * (0.0054 * math.sin(a) * s) + n * h * 0.0010 for a in [TAU * i / 14 for i in range(14)]] for s, h in ((1.0, 0.0), (0.93, 1.0), (0.45, 1.25))], caps=(False, True))
    # the sleeve: a ribbed cuff, then wool with folds back to where the blanket covers it
    with K.use("Hero", 1.7):
        n = 44
        ax = (W + fw * 0.040), (E + fw * 0.02)
        u = fw.orthogonal().normalized()
        w = fw.cross(u)
        rings = []
        prof = ((0.000, 0.0255, 0), (0.000, 0.0325, 1), (0.012, 0.0340, 1), (0.030, 0.0350, 1), (0.044, 0.0345, 1), (0.050, 0.0385, 2), (0.064, 0.0425, 2), (0.080, 0.0400, 2), (0.096, 0.0440, 2), (0.114, 0.0415, 2), (0.134, 0.0455, 2), (0.156, 0.0435, 2), (0.180, 0.0455, 2))
        for h, r, kind in prof:
            c = ax[0] + fw * h
            row = []
            for i in range(n):
                a = TAU * i / n
                q = r + (0.0013 * (1 if i % 2 else -1) if kind == 1 else 0.0) + (0.0026 * math.sin(3 * a + h * 90) + 0.0016 * math.sin(5 * a - h * 130) if kind == 2 else 0.0)
                row.append(c + (u * math.cos(a) + w * math.sin(a) * 0.94) * q)
            rings.append(row)
        K.loft("Knit", rings, caps=(True, False))


def head(K):
    """Helmet, visor, head blocks and collar. Her face is behind the visor, fogged where she breathes. Loose hair was tried and looked like
    a brush; if any is wanted, make it one plait lying on the blanket."""
    cx, cz = 0.842, -0.022
    with K.use("Hero", 1.6):
        n, m = 40, 14
        # the helmet's shell: an ellipsoid round the crown (+X), open to the face (+Z) and the neck (-X)
        def dome(ax, ay, az, off=0.0):
            rows = []
            for j in range(m + 1):
                t = -0.42 + (PI / 2 + 0.42) * j / m                               # along +X from behind the ears to the crown
                row = []
                for i in range(n):
                    a = TAU * i / n
                    face = max(0.0, math.sin(a)) ** 3
                    tt = t if j == m else max(t, -0.42 + 0.80 * face * (1 - j / m))
                    rr = math.cos(tt)
                    ridge = 0.0028 * max(0.0, math.cos(6 * a)) ** 8 * math.cos(tt) ** 0.5
                    row.append((cx + 0.008 + (ax + off) * math.sin(tt), (ay + off + ridge) * rr * math.cos(a), cz + 0.012 + (az + off + ridge) * rr * math.sin(a)))
                rows.append(row)
            return rows
        out = dome(0.146, 0.118, 0.122)
        K.loft("HelmetWhite", out, caps=(False, False))
        K.loft("HelmetBlack", dome(0.146, 0.118, 0.122, -0.004), caps=(False, False), flip=True)
        K.tube("HelmetBlack", [Vector(p) for p in out[0]], 0.0044, 8, closed=True)
        for s in (1, -1):                                                        # the lamp's clips, the visor's hinge
            K.lathe("HelmetBlack", (cx + 0.030, s * 0.1165, cz + 0.040), (0, s, 0.12), [(0.017, -0.004), (0.017, 0.006), (0.012, 0.010), (0, 0.010)], 20)
        with K.use(td=2.2), K.at(L.frame((cx + 0.093, 0.0, cz + 0.110), (0, -1, 0), Vector((0.75, 0, -0.66)).normalized(), Vector((0.66, 0, 0.75)).normalized())):
            K.text("ReflRed", "RESCUE", 0.017, z=0.0012, res=2, space=1.1)
        # the visor: a bent panel from the brow down past the chin
        nu, nv = 26, 18
        rows, back = [], []
        for j in range(nv + 1):
            t = j / nv
            x = cx + 0.066 - 0.192 * t
            zc = cz + 0.141 - 0.012 * (2 * t - 0.7) ** 2 - 0.030 * max(0.0, t - 0.62) ** 1.5 * 4
            hw = 0.104 - 0.020 * max(0.0, t - 0.5) ** 2 * 4
            row, r2 = [], []
            for i in range(nu + 1):
                q = -1 + 2 * i / nu
                y = hw * math.sin(q * 1.25) / math.sin(1.25)
                z = zc - 0.086 * (1 - math.cos(q * 1.25)) / (1 - math.cos(1.25))
                row.append((x + 0.012 * q * q, y, z))
                r2.append((x + 0.012 * q * q, y * 0.975, z - 0.003))
            rows.append(row)
            back.append(r2)
        K.loft("Visor", rows, closed=False, caps=(False, False))
        K.loft("Visor", back, closed=False, caps=(False, False), flip=True)
        rim = [Vector(p) for p in rows[0]] + [Vector(r[-1]) for r in rows[1:-1]] + [Vector(p) for p in rows[-1][::-1]] + [Vector(r[0]) for r in rows[1:-1][::-1]]
        K.tube("HelmetBlack", rim, 0.0028, 7, closed=True)
        # what there is behind it: a cheek and jaw in shadow, so the rim shows no hole
        g = Grid((cx - 0.17, -0.10, cz - 0.10), (cx + 0.06, 0.10, cz + 0.13), 0.010, far=0.05)
        g.add(Ellipsoid((cx - 0.030, 0, cz + 0.010), (0.098, 0.076, 0.088)))
        g.add(Ellipsoid((cx - 0.098, 0, cz + 0.030), (0.034, 0.036, 0.040)), 0.03)
        g.add(Ellipsoid((cx - 0.040, 0, cz + 0.098), (0.016, 0.011, 0.018)), 0.015)
        v, f = nets(g.F, g.lo, g.h)
        K.add([tuple(p) for p in smooth_mesh(v, f, 3)], [tuple(int(k) for k in q) for q in f], "SkinDark", td=0.4)
        # the collar round her neck, its front higher under the chin
        n2 = 32
        rg = [[(cx - 0.118 - 0.066 * h + (0.020 * max(0.0, math.sin(a)) if h < 0.5 else 0.0), r * 1.02 * math.cos(a), cz + 0.004 + r * math.sin(a)) for a in [TAU * i / n2 for i in range(n2)]] for h, r in ((0.0, 0.060), (0.0, 0.071), (0.12, 0.0755), (0.5, 0.0735), (0.9, 0.0760), (1.0, 0.0720), (1.0, 0.060))]
        K.loft("CollarFoam", rg[::-1], caps=(False, False))
        K.box("CollarShell", (cx - 0.178, -0.036, cz + 0.0745), (cx - 0.108, 0.036, cz + 0.0835), 0.006)
        # foam blocks each side of the helmet, the band across the brow
        for s in (1, -1):
            K.box("BlockOrange", (cx - 0.100, s * 0.126, -0.128), (cx + 0.105, s * 0.204, cz + 0.092), 0.016)
            K.box("WebBlack", (cx - 0.004, s * 0.1245, cz + 0.0915), (cx + 0.036, s * 0.2055, cz + 0.0945), 0.001)
        K.sweep("WebBlack", [(cx + 0.078, y, z) for y, z in ((-0.200, -0.05), (-0.206, cz + 0.05), (-0.175, cz + 0.0955), (-0.130, cz + 0.1045), (-0.070, cz + 0.1270), (0.0, cz + 0.1365), (0.070, cz + 0.1270), (0.130, cz + 0.1045), (0.175, cz + 0.0955), (0.206, cz + 0.05), (0.200, -0.05))],
                [(-0.019, -0.0012), (0.019, -0.0012), (0.019, 0.0012), (-0.019, 0.0012)], up=(1, 0, 0))


def load(K):
    """Everything of her: pad, body under a wool blanket, foil over that, the straps that press it down, head, hand."""
    with K.at(move(0, 0, RAIL)):
        with K.use("Hero", 0.6):
            K.box("PadBlue", (-0.84, -0.190, -0.1720), (0.86, 0.190, -0.136), 0.012)
        step = 0.0074
        xs = np.arange(-0.985, 0.735, step)
        yn = np.linspace(-1, 1, 77)
        W_ = np.array([half_w(x) - 0.0105 for x in xs])
        Ys = W_[:, None] * yn[None, :]
        Xs = np.repeat(xs[:, None], len(yn), 1)
        body = body_top(Xs, Ys)
        # the wool: heavy, tucked down both sides
        edge = np.abs(yn)[None, :] > 0.985
        tuck = np.full(body.shape, -0.088)
        ends = (Xs < xs[0] + 0.012)
        fixed = np.repeat(edge, len(xs), 0) | ends
        bound = np.where(ends, -0.10, tuck)
        wool = drape(body + 0.0065, bound, fixed, 0.00030)
        folds = 0.0036 * soft_noise(Xs * 0.55, Ys, 0.026, 3.0) + 0.0022 * soft_noise(Xs, Ys * 0.6, 0.017, 6.0)
        wool = wool + folds * np.clip((wool + 0.085) / 0.05, 0, 1)
        # the foil over it, short of the shoulders; on her right it has slipped in where the arm comes out
        slip = np.exp(-((xs - 0.080) / 0.150) ** 4)
        lim = np.where(yn[None, :] > 0, 1.0 - 0.36 * slip[:, None], 1.0)
        foil_yn = yn[None, :] * lim
        Yf = W_[:, None] * foil_yn
        idx = np.clip((foil_yn + 1) / 2 * (len(yn) - 1), 0, len(yn) - 1)
        i0 = np.floor(idx).astype(int).clip(0, len(yn) - 2)
        fr = idx - i0
        wf = np.take_along_axis(wool, i0, 1) * (1 - fr) + np.take_along_axis(wool, i0 + 1, 1) * fr
        free = (yn[None, :] > 0) & (slip[:, None] > 0.25)                   # there the edge is loose and lies on the wool
        fb = np.where(free, wf + 0.004, -0.074)
        foil = drape(wf + 0.0045, fb, np.repeat(edge, len(xs), 0) | ends, 0.00004, 900)
        cr = crumple(Xs, Yf, 2.0)
        cr = cr - cr.min() * 0.35
        rise = np.clip((foil + 0.074) / 0.03, 0.25, 1)
        foil = np.maximum(foil + cr * rise, wf + 0.0022)
        # the straps: each the taut outline over the foil at its place, then the foil goes down under it and gathers beside it
        hulls = {}
        for x in STRAPS:
            i = int(np.argmin(np.abs(xs - x)))
            band = foil[max(0, i - 3):i + 4].max(0) - 0.0085
            hulls[x] = strap_path(x, [(float(y), float(z)) for y, z in zip(Yf[i], band)], half_w(x) + 0.002)
            hy, hz = np.array([p[0] for p in hulls[x]]), np.array([p[1] for p in hulls[x]])
            lid = np.interp(Yf, hy, hz) - 0.0030
            dx = np.abs(Xs - x)
            near = np.clip((0.027 - dx) / 0.004, 0, 1)
            press = np.exp(-((dx - 0.024).clip(0) / 0.030) ** 1.3)
            gather = 0.0052 * np.abs(tri_noise(Yf, Xs * 0.22, 0.021, 9.0 + x)) * np.exp(-((dx - 0.030).clip(0) / 0.050)) * (dx > 0.024)
            sunk = np.minimum(foil, lid + (dx - 0.024).clip(0) * 0.55)
            foil = foil * (1 - press) + sunk * press + gather * rise
            foil = np.where(near > 0, np.minimum(foil, lid), foil)
        nf = int(np.argmin(np.abs(xs - 0.575)))
        hem = 0.575 + 0.010 * np.sin(yn * 7) + 0.007 * tri_noise(yn * 0.3, yn * 0 + 0.3, 0.02, 4.0)
        with K.use("Hero", 1.25):
            keepw = np.ones((len(xs), len(yn)), dtype=bool)
            xe = 0.712 - 0.070 * np.abs(yn) ** 1.8                           # pulled up to her chin
            keepw &= xs[:, None] < xe[None, :]
            hidden = (xs[:, None] < 0.50) & ((yn[None, :] < 0.30) | (slip[:, None] < 0.10))
            sheet(K, "Wool", xs, Ys, wool, keepw & ~hidden)
            pts = []                                                          # its hem, turned over: a soft roll along the edge
            for j in range(0, len(yn), 2):
                i = min(len(xs) - 1, int((xe[j] - xs[0]) / step))
                pts.append(Vector((xe[j] - 0.004, Ys[i, j], wool[i, j] + 0.002)))
            K.tube("Wool", pts, 0.0105, 9, sy=1.25)
            keepf = xs[:, None] < hem[None, :]
            sheet(K, "FoilSilver", xs, Yf, foil, keepf)
            # the foil's top edge folded back on itself: its gold side
            nb = 15
            xb = np.array([hem.min() - 0.118 + 0.0095 * i for i in range(nb)])
            GX = np.zeros((nb, len(yn)))
            GZ = np.zeros((nb, len(yn)))
            GY = np.zeros((nb, len(yn)))
            for j in range(len(yn)):
                back_ = 0.092 + 0.016 * math.sin(yn[j] * 5 + 1.0) + 0.012 * float(tri_noise(np.array(yn[j] * 0.3), np.array(0.7), 0.03, 7.0))
                for i in range(nb):
                    x = hem[j] + 0.002 - back_ * i / (nb - 1)
                    ii = min(len(xs) - 2, max(0, int((x - xs[0]) / step)))
                    GX[i, j], GY[i, j] = x, Yf[ii, j]
                    GZ[i, j] = max(foil[ii, j], foil[min(len(xs) - 1, ii + 1), j]) + 0.0032 + 0.0035 * math.sin(PI * i / (nb - 1)) + 0.55 * float(cr[ii, (j * 7 + 11) % len(yn)])
            vs = [(GX[i, j], GY[i, j], GZ[i, j]) for i in range(nb) for j in range(len(yn))]
            q = len(yn)
            K.add(vs, [(i * q + j, i * q + j + 1, (i + 1) * q + j + 1, (i + 1) * q + j) for i in range(nb - 1) for j in range(q - 1)], "FoilGold")
        with K.use("Hero", 1.1):
            for i, x in enumerate(STRAPS):
                strap(K, x, [(y, z) for y, z in hulls[x]], half_w(x) + 0.002, buckle=(0.075, -0.080, 0.060, -0.050, 0.055)[i])
        hand(K)
        head(K)


# ------------------------------------------------------------------ the rest
def crib(K, M=None, seed=1, loop=True):
    """A hardwood cribbing block, 10 x 10 x 45 cm: corners knocked round, ends split along the grain, a rope loop through one end."""
    r = random.Random(seed)
    with K.use("Hero", 1.3), K.at(M or Matrix.Identity(4)):
        n = 13
        rings = []
        base = rrect(-0.05, -0.05, 0.05, 0.05, 0.006, 2)
        for i in range(n):
            x = -0.225 + 0.45 * i / (n - 1)
            e = min(i, n - 1 - i)
            row = []
            for j, (y, z) in enumerate(base):
                k = 1.0 - (0.022 if e == 0 else 0.0) * (1 + r.random())
                dent = 0.0
                if r.random() < 0.10:
                    dent = r.uniform(0.001, 0.0045)
                l = math.hypot(y, z)
                row.append((x + (r.uniform(-0.0018, 0.0018) if e == 0 else 0.0), y * k * (1 - dent / l), z * k * (1 - dent / l) + 0.05))
            rings.append(row)
        K.loft("CribWood", rings, caps=(False, False))
        # the ends: end grain in rings, two or three splits run in from the edge
        for s, row in ((1, rings[-1]), (-1, rings[0])):
            c = Vector((s * 0.2235, 0.004, 0.047))
            m = len(row)
            in1 = [Vector(row[j]).lerp(c, 0.45) + Vector((s * r.uniform(-0.0008, 0.0008), 0, 0)) for j in range(m)]
            vs = [Vector(p) for p in row] + in1 + [c]
            fs = []
            for j in range(m):
                k = (j + 1) % m
                fs += [(j, k, m + k, m + j), (m + j, m + k, 2 * m)]
            K.add(vs, fs if s > 0 else [f[::-1] for f in fs], "CribEnd")
            for q in range(3):
                a = r.uniform(0, TAU)
                d = Vector((0, math.cos(a), math.sin(a)))
                p0, p1 = c + d * 0.006, c + d * (0.049 / max(abs(d.y), abs(d.z)))
                sd = d.cross(X) * 0.0016
                mid = p0.lerp(p1, 0.55) + d.cross(X) * r.uniform(-0.003, 0.003)
                o = Vector((s * 0.0014, 0, 0))
                K.add([p0 + o, mid - sd * 0.6 + o, p1 - sd + o, p1 + sd + o, mid + sd * 0.6 + o], [(0, 1, 2, 3, 4) if (Vector(mid - sd - p0).cross(p1 - p0)).x * s > 0 else (4, 3, 2, 1, 0)], "Undercoat")
        for x in (-0.12, 0.05, 0.16):                                              # old strap marks, a paint band for its length
            pass
        if loop:
            c = Vector((-0.185, 0, 0.05))
            K.tube("RopeBlue", fillet([c + Y * 0.047, c + Y * 0.062, c + Vector((-0.055, 0.055, -0.010)), c + Vector((-0.115, 0.018, -0.030)), c + Vector((-0.115, -0.018, -0.030)), c + Vector((-0.055, -0.055, -0.010)), c - Y * 0.062, c - Y * 0.047], 0.025, 4), 0.0052, 8)
            for s in (1, -1):
                K.lathe("Undercoat", c + Y * s * 0.0502, (0, s, 0), [(0.0085, 0.0), (0, 0.0003)], 12)
                K.lathe("RopeBlue", c + Y * s * 0.0560, (0, s, 0), [(0.0052, -0.007), (0.0098, -0.002), (0.0098, 0.004), (0.0052, 0.008)], 9)


def crib_stack(K):
    for i in range(6):
        lay, o = i // 2, (-0.115 if i % 2 else 0.115)
        a = 90 if lay % 2 else 0
        crib(K, move(0, 0, 0.1002 * lay) @ turn(a + (2.0, -1.5, 1.0, 2.5, -2.0, 0.5)[i]) @ move((0.006, -0.010, 0.012, 0.0, -0.008, 0.010)[i], o, 0) @ (turn(180) if i in (1, 4) else Matrix.Identity(4)), seed=20 + i, loop=i in (0, 3, 5))


def ladder(K):
    """A two-section alloy extension ladder run out to 7.5 m, standing along Z, climbed from +X: channel stiles, ribbed rungs, rope and pulley,
    rung hooks, rubber feet."""
    def section(z0, z1, x, w, d):
        with K.use("Hero", 0.42):
            for s in (1, -1):
                pr = [(-d / 2, -0.015), (d / 2, -0.015), (d / 2, 0.015), (d / 2 - 0.004, 0.015), (d / 2 - 0.004, -0.011), (-d / 2 + 0.004, -0.011), (-d / 2 + 0.004, 0.015), (-d / 2, 0.015)]
                path = [(x, s * w / 2, z0), (x, s * w / 2, z1)]
                pr = [(a, b * -s) for a, b in pr]
                K.sweep("LadderAlu", path, pr if L.area2(pr) > 0 else pr[::-1], up=(1, 0, 0))
                K.box("PlasticBlack", (x - d / 2 - 0.002, s * w / 2 - 0.018, z1 - 0.03), (x + d / 2 + 0.002, s * w / 2 + 0.018, z1 + 0.006), 0.004)
            n = int((z1 - z0 - 0.24) / 0.3048)
            for i in range(n + 1):
                z = z0 + 0.20 + i * 0.3048
                K.lathe("LadderAlu", (x, -w / 2 + 0.010, z), Y, [(0.0170, 0.0), (0.0170, w - 0.020)], 18, mod=lambda k, r, h: 0.0012 if k % 2 else 0.0)
                for s in (1, -1):
                    K.lathe("LadderAlu", (x, s * (w / 2 - 0.011), z), (0, -s, 0), [(0.0250, 0.0), (0.0235, 0.005), (0.0172, 0.010)], 14)
                    K.lathe("LadderAlu", (x, s * (w / 2 + 0.0152), z), (0, s, 0), [(0.0160, 0.0), (0.0145, 0.003), (0, 0.003)], 12)
    section(0.055, 4.27, 0.0, 0.470, 0.072)
    section(3.23, 7.50, 0.062, 0.405, 0.060)
    with K.use("Hero", 0.9):
        for s in (1, -1):                                                         # feet: hinged shoes with rubber soles
            K.box("LadderAlu", (-0.038, s * 0.235 - 0.022, 0.024), (0.038, s * 0.235 + 0.022, 0.120), 0.004)
            K.cyl("Steel", (0, s * 0.235 - 0.030, 0.060), (0, s * 0.235 + 0.030, 0.060), 0.0065, 10, 0.001)
            K.box("LadderAlu", (-0.060, s * 0.235 - 0.034, 0.012), (0.060, s * 0.235 + 0.034, 0.024), 0.003)
            K.box("Rubber", (-0.063, s * 0.235 - 0.037, 0.0), (0.063, s * 0.235 + 0.037, 0.014), 0.004)
            # guides that keep the sections together, and the hooks over a rung
            for z in (4.20, 3.60):
                K.box("Steel", (-0.040, s * 0.235 - 0.024, z), (0.098, s * 0.235 + 0.022, z + 0.045), 0.003)
            K.box("Steel", (0.018, s * 0.185 - 0.006, 3.215), (0.078, s * 0.185 + 0.006, 3.330), 0.003)
            K.tube("Steel", [(0.020, s * 0.185, 3.300), (-0.024, s * 0.185, 3.302), (-0.030, s * 0.185, 3.262)], 0.0075, 8, bend=0.012)
        K.lathe("Steel", (0.030, -0.012, 4.115), Y, [(0, 0), (0.030, 0.0), (0.024, 0.006), (0.024, 0.018), (0.030, 0.024), (0, 0.024)], 22)
        K.box("Steel", (0.022, -0.017, 4.100), (0.038, 0.017, 4.160), 0.003)
        K.tube("RopeWhite", [(0.060, 0.0, 3.45), (0.057, 0.0, 4.115), (0.050, 0.0, 4.133), (0.030, 0.0, 4.142), (0.010, 0.0, 4.133), (0.003, 0.0, 4.115), (0.001, 0.012, 2.4), (0.002, -0.006, 1.34)], 0.0050, 7)
        for i in range(5):                                                       # its tail made fast round a rung
            K.tube("RopeWhite", [(0.0235 * math.cos(a), 0.018 + 0.011 * i + 0.011 * a / TAU, 1.170 + 0.0235 * math.sin(a)) for a in [TAU * j / 10 for j in range(11)]], 0.0050, 6)
        K.tube("RopeWhite", [(0.002, -0.006, 1.34), (0.018, 0.010, 1.24), (0.0235, 0.018, 1.170)], 0.0050, 6)
        K.tube("RopeWhite", [(0.0235, 0.073, 1.170), (0.030, 0.080, 1.05), (0.028, 0.072, 0.86), (0.034, 0.078, 0.70)], 0.0050, 6)
    with K.use("Hero", 1.0):
        for s in (1, -1):
            with K.at(side(s, 0.2352 + 0.0152, 0.0, 1.62), turn(90)):
                K.text("Ink", "GRAYBRIDGE FRS   RESCUE 1", 0.034, z=0.0004, edge=False, res=2, space=1.15)
            for z in (0.86, 2.60, 5.80):
                w = 0.235 if z < 4 else 0.2025
                x = 0.0 if z < 4 else 0.062
                K.sheet_at = None
                with K.at(side(s, w + 0.0154, x, z)):
                    K.sheet("ReflRed" if z < 4 else "ReflYellow", rrect(-0.030, -0.045, 0.030, 0.045), 0.0004)


def soften(pts, rounds=2):
    """Corner cutting: a run of points becomes a smooth line."""
    for _ in range(rounds):
        q = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        pts = q + [pts[-1]]
    return pts


def throw_bag(K):
    """A throw bag, 32 cm, lying on its side with its mouth open and three metres of floating line pulled out of it."""
    r = random.Random(5)
    with K.use("Hero", 1.3):
        n = 72
        ax = Vector((0.985, 0.17, 0)).normalized()
        sd = Vector((-ax.y, ax.x, 0))
        prof = [(0.00, 0.020), (0.004, 0.066), (0.016, 0.082), (0.06, 0.0875), (0.095, 0.0865), (0.13, 0.0850), (0.165, 0.0872), (0.20, 0.0895), (0.23, 0.0880), (0.255, 0.0860), (0.285, 0.0820), (0.305, 0.0860), (0.309, 0.0830), (0.29, 0.0765), (0.24, 0.0740)]
        c = lambda h: ax * (h - 0.155) + Z * 0.0672
        def skin(h, a, q=None, lift=0.0):
            """A point on the bag h along it and a round it, lift off its cloth."""
            if q is None:
                q = float(np.interp(h, [p[0] for p in prof[:12]], [p[1] for p in prof[:12]]))
            q += 0.0045 * math.sin(3 * a + h * 34) + 0.003 * math.sin(5 * a - h * 61) + 0.0018 * math.sin(11 * a + h * 90) + lift
            return c(h) + sd * (q * math.cos(a)) + Z * max(q * math.sin(a), -0.0665 - lift * 0.4 + 0.0015 * math.sin(9 * a))
        fine = [(h, None) for h in np.arange(0.028, 0.300, 0.012)]                  # close enough together for what is laid on the cloth to stay on it
        K.loft("BagOrange", [[skin(h, TAU * i / n, q) for i in range(n)] for h, q in prof[:3] + fine + prof[11:]], caps=(True, False))
        K.lathe("Undercoat", c(0.243), ax, [(0.073, 0.0), (0, 0.002)], 24)
        for h in (0.062, 0.224):                                                # reflective bands and the webbing's seams
            K.loft("ReflWhite", [[skin(h + dh, TAU * i / 64, None, l) for i in range(64)] for dh, l in ((-0.0125, 0.0002), (-0.0120, 0.0016), (0.0120, 0.0016), (0.0125, 0.0002))], caps=(False, False))
        K.sweep("WebBlack", soften([skin(0.018, 1.30, None, -0.006), skin(0.030, 1.30, None, 0.010), skin(0.075, 1.30, None, 0.032), skin(0.145, 1.30, None, 0.038), skin(0.215, 1.30, None, 0.030), skin(0.262, 1.30, None, 0.009), skin(0.276, 1.30, None, -0.006)], 2), THIN, up=tuple(sd))
        q = Kit()
        q.text("Ink", "RESCUE 1", 0.032, z=0.0, edge=False, res=2, fit=0.125)
        tri = [(q.v[f[0]], q.v[f[k]], q.v[f[k + 1]]) for f in q.f for k in range(1, len(f) - 1)]
        for _ in range(2):                                                      # small triangles, so the letters follow the folds
            tri = [t for a, b, c_ in tri for ab, bc, ca in (((Vector(a) + Vector(b)) / 2, (Vector(b) + Vector(c_)) / 2, (Vector(c_) + Vector(a)) / 2),) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c_), (ab, bc, ca))]
        with K.use(td=2.0):
            K.add([skin(0.143 + p[0], 1.95 - p[1] / 0.087, None, 0.0014) for t in tri for p in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))], "Ink")
        # the line: out of the mouth in soft loops, a knot and a tail
        pts = [c(0.235) + sd * 0.01 - Z * 0.02, c(0.29) + sd * 0.012 - Z * 0.030, c(0.335) + sd * 0.016 - Z * 0.055]
        o = c(0.36)
        cur, a, tot, i = Vector((o.x, o.y, 0.0052)), 0.2, 0.0, 0
        while tot < 2.95:
            i += 1
            a += 0.50 * math.sin(i * 0.23 + 0.6) * 0.75 + r.uniform(-0.08, 0.08) + (0.09 if tot < 2.0 else -0.02)
            st = Vector((math.cos(a), math.sin(a), 0)) * 0.034
            if (cur + st - Vector((o.x + 0.28, o.y, 0))).length > 0.42:
                a += 0.38
                st = Vector((math.cos(a), math.sin(a), 0)) * 0.034
            cur = cur + st
            tot += 0.034
            z = 0.0052
            for p in pts[4:-4]:
                if (Vector((p.x, p.y, 0)) - Vector((cur.x, cur.y, 0))).length < 0.020:
                    z = max(z, min(p.z + 0.0100, 0.030))
            cur.z = z
            pts.append(cur.copy())
        K.tube("RopeYellow", soften(pts, 2), 0.0048, 7)
        e = pts[-1]
        for j in range(3):
            K.lathe("RopeYellow", e + Vector((0.006 * j, 0.002 * j, 0.005)), Vector((1, 0.3, 0.2 * j)), [(0.0048, -0.007), (0.0118, 0.0), (0.0048, 0.007)], 9)
        K.tube("RopeYellow", [e, e + Vector((0.03, -0.01, 0.002)), e + Vector((0.055, 0.004, 0.0))], 0.0046, 7)


BUILD = {"part_basket": lambda K: (basket(K), rigging(K)), "part_empty": empty, "part_load": load, "SM_Rescue_Crib": crib, "SM_Rescue_CribStack": crib_stack, "SM_Rescue_Ladder": ladder, "SM_Rescue_ThrowBag": throw_bag}
MESHES = list(BUILD)
COMBINE = {"SM_Rescue_Stretcher": ("part_basket", "part_empty"), "SM_Rescue_Stretcher_Loaded": ("part_basket", "part_load")}      # both share the basket's textures
FBX = [m for m in MESHES if not m.startswith("part_")] + list(COMBINE)
SIZES = {"Hero": 4096}
LIFT = 1.75                                                              # hung clear of the ground while it is baked and looked at
OFFSET = {"part_basket": (0, 0, LIFT), "part_empty": (0, -4.0, LIFT), "part_load": (0, 4.0, LIFT), "SM_Rescue_Crib": (6.0, 0, 0), "SM_Rescue_CribStack": (9.0, 0, 0), "SM_Rescue_Ladder": (12.0, 0, 0), "SM_Rescue_ThrowBag": (15.0, 0, 0)}
RENAME = {"part_load": {"Hero": "M_Fire_Load"}}                       # her faces get a slot of their own: the material that breathes
DROP = ()
TOGETHER = True
_S = Vector((0, 4.0, RAIL + LIFT))
VIEWS = {"loaded": (tuple(_S + Vector((-0.55, 2.0, 1.05))), tuple(_S + Vector((0.05, 0.0, 0.05))), 35), "head": (tuple(_S + Vector((0.55, 0.85, 0.62))), tuple(_S + Vector((0.72, 0.0, 0.03))), 40),
         "hand": (tuple(_S + Vector((-0.18, 0.80, 0.30))), tuple(_S + Vector((0.0, 0.25, 0.02))), 60), "above": (tuple(_S + Vector((0.25, 1.15, 1.45))), tuple(_S + Vector((0.12, 0.0, 0.0))), 32),
         "empty": ((-0.7, -5.7, LIFT + RAIL + 1.0), (0.05, -4.0, LIFT + RAIL + 0.02), 38), "basket": ((-1.5, -2.6, LIFT - 0.35), (0.0, 0.0, LIFT - 0.95), 35),
         "rig": ((-0.35, -0.75, LIFT - 0.02), (0.0, 0.0, LIFT - 0.20), 45),
         "crib": ((6.55, -0.62, 0.38), (6.0, 0.0, 0.05), 45), "stack": ((9.85, -1.0, 0.75), (9.0, 0.0, 0.14), 45), "ladder": ((14.6, -3.2, 2.0), (12.0, 0.0, 3.3), 28), "ladfoot": ((13.0, -0.9, 0.9), (12.0, 0.0, 0.55), 40),
         "throw": ((15.75, -0.80, 0.62), (15.22, 0.02, 0.03), 40)}


def kits():
    out, counts = [], {}
    for n, fn in BUILD.items():
        K = Kit()
        fn(K)
        K.fs = ["Hero"] * len(K.fs)
        out.append((n, K))
        counts[n] = sum(len(f) - 2 for f in K.f)
    return out, counts


def arrange(obs):
    for o in obs:
        where = dict(OFFSET, SM_Rescue_Stretcher=OFFSET["part_empty"], SM_Rescue_Stretcher_Loaded=OFFSET["part_load"])
        n = max((m for m in where if o.name.startswith(m)), key=len, default=None)
        if n:
            o.location = where[n]


def sockets():
    s = {"Line": (0.0, 0.0, 0.0, 0.0), "Ring": (0.0, 0.0, -0.40, 0.0), "TagLine": (-HALF - 0.018, 0.0, RAIL - 0.094, 180.0), "Head": (0.84, 0.0, RAIL + 0.12, 0.0), "Foot": (-0.95, 0.0, RAIL, 180.0), "Hand": (-0.02, half_w(-0.02), RAIL + 0.03, 90.0)}
    return {"SM_Rescue_Stretcher": dict(s), "SM_Rescue_Stretcher_Loaded": dict(s), "SM_Rescue_Ladder": {"Top": (0.062, 0.0, 7.5, 0.0)}}


def hulls(name):
    if name.startswith("SM_Rescue_Stretcher"):
        h = 0.10 if name.endswith("Loaded") else 0.02
        return [((-1.07, -0.31, RAIL - 0.21), (1.07, 0.31, RAIL + h)), ((-0.13, -0.03, -0.46), (0.13, 0.03, 0.07))]
    return {"SM_Rescue_Crib": [((-0.225, -0.05, 0.0), (0.225, 0.05, 0.10))], "SM_Rescue_CribStack": [((-0.23, -0.17, 0.0), (0.23, 0.17, 0.10)), ((-0.17, -0.23, 0.10), (0.17, 0.23, 0.20)), ((-0.23, -0.17, 0.20), (0.23, 0.17, 0.30))],
            "SM_Rescue_Ladder": [((-0.04, -0.26, 0.0), (0.04, 0.26, 4.28)), ((0.03, -0.22, 3.23), (0.095, 0.22, 7.5))], "SM_Rescue_ThrowBag": [((-0.17, -0.10, 0.0), (0.17, 0.10, 0.15))]}.get(name, [])


def review():
    """Where they stand in the review level (Blender metres and degrees), along the engine's right side."""
    return [dict(mesh="SM_Rescue_Stretcher", at=(-2.2, -5.2, 2.25), yaw=0), dict(mesh="SM_Rescue_Stretcher_Loaded", at=(1.2, -5.2, 2.25), yaw=0), dict(mesh="SM_Rescue_Crib", at=(3.4, -3.4, 0), yaw=25),
            dict(mesh="SM_Rescue_CribStack", at=(4.1, -4.0, 0), yaw=10), dict(mesh="SM_Rescue_Ladder", at=(-5.6, -4.6, 0), yaw=0), dict(mesh="SM_Rescue_ThrowBag", at=(3.2, -4.6, 0), yaw=-15)]


if __name__ == "__main__":
    L.clear()
    ks, counts = kits()
    print("@@JSON@@" + json.dumps({"tris": counts, "total": sum(counts.values()), "surfaces": sorted({f for _, K in ks for f in K.fm})}))
