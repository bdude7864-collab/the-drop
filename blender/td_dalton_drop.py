"""THE DROP - mission 1.7: the piece of Dalton Street that went down in one piece, 88 to 90 m deep in the hole, and the rubble it lies in.

    blender -b --factory-startup -P blender/td_dalton_drop.py -- export     meshes and positions, to export/dalton
    blender -b --factory-startup -P blender/td_dalton_drop.py -- place      positions alone

  SM_Dalton_Street   the road and its footways, 26 m, broken into plates (td_collapse_road.py's pieces and materials; its frame: x 58.2 to 63.8 is
                     the road, y runs down the street from 0)
  SM_Dalton_Foot     the footway before the shop, in the same frame, y 0 at its kerb
  SM_Dalton_Ground   what has jammed in the hole there: rubble from wall to wall (td_hole_shape.py's noise, M_Hole_Ground), in the level's own place
  SM_Dalton_Milk     two pints on a doorstep
  SM_Dalton_Slates   seven slates off the roofs, whole and broken, as they come to lie
  TD_Dalton_Drop.json  the stones ("batches", Unreal cm) and the frame

The street's own frame: s metres down the street (0 at the end below the rope, 26 where it folds), q metres to the right, both level; it falls by PHI.
Behind the fold the shop leans back by THETA (unreal/Python/td_ue_cornershop.py has the same numbers).
"""
import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_hole_shape as S  # noqa: E402

BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "export", "dalton")
P0 = (62.9, -8.7, -88.0)                                     # Unreal metres: the middle of the road at its upper end
AX, AY = math.sin(math.radians(36.0)), -math.cos(math.radians(36.0))      # down the street
RX, RY = -AY, AX                                             # to the right of somebody who walks down it
PHI, THETA, LONG = 4.5, 7.0, 26.0
MIDX, MIDY = 79.30, -31.26                                   # the hole's middle
HALF = 2.8 + 0.125 + 1.8                                     # the block's half width
FALL = math.tan(math.radians(PHI))
FOLD = P0[2] - LONG * FALL
BRICK, BACK = 3.0, LONG + 2.25 + 8.30 * math.cos(math.radians(THETA))        # the outer faces of the house over the shop
WATER = FOLD + 0.98


def smooth(a, b, x):
    return np.asarray(S.smooth(a, b, x), dtype=np.float64)


def to_world(s, q):
    return P0[0] + s * AX + q * RX, P0[1] + s * AY + q * RY


def to_street(x, y):
    dx, dy = np.asarray(x) - P0[0], np.asarray(y) - P0[1]
    return dx * AX + dy * AY, dx * RX + dy * RY


def height(x, y, fine=True):
    """The rubble, Unreal metres."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    s, q = to_street(x, y)
    zs = P0[2] - np.clip(s, -2.0, LONG) * FALL
    rho = np.hypot(x - MIDX, y - MIDY)
    # how far outside of the block, the row of houses and the shop
    block = np.maximum(np.abs(q) - HALF, np.maximum(-s - 0.2, s - LONG - 0.4))
    house = np.maximum(np.maximum(q + HALF, -15.2 - q), np.maximum(1.2 - s, s - 25.6))
    shop = np.maximum(np.abs(q) - BRICK, np.maximum(LONG + 1.4 - s, s - BACK))
    d = np.minimum(np.minimum(block, house), shop)
    bank = 4.5 * (1.0 - np.exp(-np.maximum(d - 0.15, 0.0) / 5.2))
    bank = bank * (1.0 - 0.45 * smooth(2.0, -1.0, s))                        # low at the end where one comes down
    z = zs - 0.24 + bank
    z = np.where(d < 0.0, zs - 0.62, z)
    z = z - 0.38 * smooth(0.25, 0.0, d) * (d >= 0.0)
    z = z + smooth(24.5, 29.5, rho) * 1.9
    free = smooth(0.3, 3.2, d)
    z = z + 0.85 * S.fbm(x / 6.5, y / 6.5, 1711, 3) * free
    lump = 0.0
    if fine:
        lump = 0.34 * S.facets(x / 2.6, y / 2.6, 1721, tilt=0.8) + 0.17 * S.facets(x / 1.0, y / 1.0, 1722, tilt=0.9) + 0.06 * S.fbm(x / 0.45, y / 0.45, 1723, 3)
        z = z + (lump - 0.08) * (0.12 + 0.88 * smooth(0.0, 1.4, d)) * (d > -0.05)
    # rubble leans against the house's sides and back, whose floor rises to the back; before its front lies the street
    floor = FOLD + 0.487 + (s - LONG - 2.25) * math.tan(math.radians(THETA))
    pile = floor + 0.16 + 0.55 * S.fbm(x / 2.3, y / 2.3, 1731, 2) + 0.75 * lump - 0.62 * np.maximum(shop - 0.35, 0.0) - 1.5 * smooth(LONG + 3.4, LONG + 2.2, s)
    z = np.where(s > LONG + 2.2, np.maximum(z, pile), z)
    under = smooth(-0.04, -0.30, shop)
    return z * (1.0 - under) + (FOLD - 4.4) * under                          # inside of the brick: the cellar needs its room


def layers(x, y, z, step):
    k = max(1, int(0.5 / step))
    blur = lambda a: S.blur_r(S.blur_a(a.astype(np.float32), k), k)      # noqa: E731
    cav = np.clip(0.56 + 0.45 * (z - blur(z)) / 0.095, 0, 1)
    shore = np.exp(-((z - WATER - 0.15) / 0.55) ** 2)
    wet = np.clip(0.34 + 0.42 * S.gnoise(x / 3.4, y / 3.4, 1741) + 0.55 * shore + 0.5 * (z < WATER), 0, 1)
    n1 = 0.6 * S.gnoise(x / 3.9, y / 3.9, 1742) + 0.4 * S.gnoise(x / 1.2, y / 1.2, 1743)
    L = 1.0 + 1.0 * smooth(0.28, 0.42, n1)
    L = L - smooth(-0.20, -0.40, n1)             # gravel (0) and broken rock (-1): see M_Hole_Ground
    near = smooth(25.0, 28.5, np.hypot(x - MIDX, y - MIDY))
    b = smooth(0.42, 0.66, near + 0.4 * n1)
    L = L * (1 - b) - 0.35 * b
    iron = 0.35 * smooth(0.25, 0.7, S.gnoise(x / 2.4, y / 2.4, 1745))
    return cav, wet, iron, 0 * z, L


def ground_mesh(step=0.115):
    import td_hole_walls as W
    n = int(round(63.0 / step))
    u = (np.arange(n + 1) / n - 0.5) * 63.0
    Y, X = np.meshgrid(MIDY + u, MIDX + u, indexing="ij")
    Z = height(X, Y)
    P = np.stack([X, -Y, Z], -1).reshape(-1, 3)
    tris, _ = W.grid_faces(P, n + 1, n + 1, False)
    up = np.cross(P[tris[:, 1]] - P[tris[:, 0]], P[tris[:, 2]] - P[tris[:, 0]])[:, 2]
    if np.median(up) < 0:
        tris = tris[:, ::-1]
    far = np.hypot(X - MIDX, Y - MIDY).reshape(-1)
    tris = tris[(far[tris] < 32.0).any(1)]
    used = np.unique(tris)
    new = np.full(len(P), -1, np.int64)
    new[used] = np.arange(len(used))
    cav, wet, iron, black, L = layers(X, Y, Z, step)
    col = np.stack([cav, wet, iron, black], -1).reshape(-1, 4)[used]
    zero = 0 * X
    uvs = [np.stack([X, Y + 60.0], -1).reshape(-1, 2)[used], np.stack([L, 0.37 + zero], -1).reshape(-1, 2)[used], np.stack([zero, zero], -1).reshape(-1, 2)[used]]
    P, tris = P[used], new[tris]
    return W.tile("SM_Dalton_Ground", P, tris, W.corner_normals(P, tris), col, uvs)


# ------------------------------------------------------------------ the road
def slab_rows(C, M, x0, y0, y1, side, rng, gone=lambda x, y: 0.0):
    """A footway of three slabs in a row on its bed, some of them loose, sunk or missing. side: -1 left, 1 right of the road."""
    for r in range(int((y1 - y0) / 0.6)):
        for c in range(3):
            y = y0 + 0.6 * r
            g = gone(x0 + 0.6 * c, y)
            if rng.random() < 0.012 + 0.8 * g:
                continue
            p = C.Piece("Slab", "slab", C.rect(x0 + 0.6 * c + 0.003, x0 + 0.6 * c + 0.597, y + 0.003, y + 0.597), 0.063)
            i0 = len(M.v)
            C.block(M, p, "Root")
            sink = rng.random() < 0.10 + 0.4 * g
            tip(M, i0, p.q, C.UP, (rng.gauss(0, 0.55) + (rng.gauss(0, 2.2) if sink else 0.0), rng.gauss(0, 0.55) + (rng.gauss(0, 2.2) if sink else 0.0)), rng.gauss(0, 0.003) - (rng.uniform(0.0, 0.025) if sink else 0.0))


def tip(M, i0, at, z, deg, dz):
    """Tilts what has been added since i0 about a point, a little."""
    a, b = math.radians(deg[0]), math.radians(deg[1])
    for i in range(i0, len(M.v)):
        x, y, h = M.v[i]
        M.v[i] = (x, y, h + (x - at[0]) * math.tan(b) + (y - at[1]) * math.tan(a) + dz)


def street_mesh():
    """The road in plates, kerbs and footways."""
    import td_collapse_road as C
    rng = random.Random(1707)
    C.rng = random.Random(1708)
    C.MID = np.array([61.0, 27.0])
    M = C.Mesh()
    road = C.rect(C.XL, C.XR, -0.6, LONG + 0.6)
    a, b = C.through(road, [(C.XL, 0.35), (59.4, -0.1), (60.8, 0.5), (62.2, 0.05), (C.XR, 0.6)], 0.09)
    road = a if C.centre(a)[1] > C.centre(b)[1] else b
    a, b = C.through(road, [(C.XL, LONG - 0.5), (59.8, LONG + 0.1), (61.3, LONG - 0.35), (62.6, LONG + 0.15), (C.XR, LONG - 0.2)], 0.09)
    road = a if C.centre(a)[1] < C.centre(b)[1] else b
    parts = [road]
    # the trench of an old gas main, then the breaks of the fall
    for x in (62.05, 62.62):
        parts = [q for Q in parts for q in (C.cut(Q, np.array([x, 13.0]), (0.003, 1.0), 0.004) or [Q])]
    for y, d, k in ((4.4, (1.0, 0.18), 0.06), (9.8, (1.0, -0.22), 0.07), (14.6, (1.0, 0.10), 0.06), (18.2, (1.0, -0.12), 0.08), (21.9, (1.0, 0.25), 0.07), (24.1, (1.0, -0.08), 0.08)):
        parts = [q for Q in parts for q in (C.cut(Q, np.array([61.0, y]), d, k) or [Q])]
    P = [C.Piece("Road_%02d" % i, "road", Q, 0.5) for i, Q in enumerate(parts)]
    C.refine(P)
    lift = {}
    for p in P:
        band = int(sum(p.q[1] > y for y in (4.4, 9.8, 14.6, 18.2, 21.9, 24.1)))
        if band not in lift:
            r = random.Random(40 + band)
            lift[band] = ((r.gauss(0, 0.32), r.gauss(0, 0.40)), r.uniform(-0.018, 0.018), np.array([61.0, 2.2 + 4.0 * band]))
        deg, dz, at = lift[band]
        i0 = len(M.v)
        C.solid(M, p, "Root")
        tip(M, i0, at, 0.0, deg, dz - (0.008 if 62.05 < p.q[0] < 62.62 else 0.0))
    worse = lambda x, y: max(0.0, 1.0 - min(y, LONG - y) / 1.3)      # noqa: E731
    for side, x0 in ((-1, C.XL - C.KW), (1, C.XR)):
        y = 0.2
        while y < LONG - 0.2:
            e = min(y + 0.915, LONG)
            if rng.random() > 0.05 + 0.6 * worse(0, y):
                p = C.Piece("Kerb", "kerb", C.rect(x0, x0 + C.KW, y + 0.004, e - 0.004), 0.27)
                i0 = len(M.v)
                C.block(M, p, "Root")
                bad = rng.random() < 0.14
                tip(M, i0, p.q, C.UP, (rng.gauss(0, 0.5 if not bad else 2.4), rng.gauss(0, 1.0 if not bad else 5.0)), rng.gauss(0, 0.004) - (0.02 if bad else 0.0))
            y = e
        fx = x0 - C.FOOT if side < 0 else x0 + C.KW
        bed = C.rect(fx - (0.10 if side < 0 else 0.0), fx + C.FOOT + (0.10 if side > 0 else 0.0), 0.05, LONG - 0.1)
        for p in [C.Piece("Bed", "bed", Q, 0.6) for Q in C.shatter(bed, lambda c: 9.0, 0.05)]:
            C.refine([p])
            C.solid(M, p, "Root")
        slab_rows(C, M, fx, 0.15, LONG - 0.15, side, rng, worse)
    return to_static(C, M, "SM_Dalton_Street")


def foot_mesh():
    """The footway before the shop: a kerb across the end of the street, three slabs deep, broken off at both ends."""
    import td_collapse_road as C
    rng = random.Random(1777)
    C.rng = random.Random(1778)
    M = C.Mesh()
    wide = 4.2
    x = 61.0 - wide
    while x < 61.0 + wide - 0.1:
        e = min(x + 0.915, 61.0 + wide)
        p = C.Piece("Kerb", "kerb", C.rect(x + 0.004, e - 0.004, 0.0, C.KW), 0.27)
        i0 = len(M.v)
        C.block(M, p, "Root")
        tip(M, i0, p.q, C.UP, (rng.gauss(0, 1.2), rng.gauss(0, 0.5)), rng.gauss(0, 0.005))
        x = e
    bed = C.rect(61.0 - wide, 61.0 + wide, C.KW, C.KW + 1.95)
    for p in [C.Piece("Bed", "bed", Q, 0.6) for Q in C.shatter(bed, lambda c: 7.0, 0.05)]:
        C.refine([p])
        C.solid(M, p, "Root")
    for c in range(14):
        for r in range(3):
            x0 = 61.0 - wide + 0.6 * c
            if (c in (0, 13)) and rng.random() < 0.5:
                continue
            p = C.Piece("Slab", "slab", C.rect(x0 + 0.003, x0 + 0.597, C.KW + 0.6 * r + 0.003, C.KW + 0.6 * r + 0.597), 0.063)
            i0 = len(M.v)
            C.block(M, p, "Root")
            tip(M, i0, p.q, C.UP, (rng.gauss(0, 0.7), rng.gauss(0, 0.7)), rng.gauss(0, 0.004))
    return to_static(C, M, "SM_Dalton_Foot")


class Loose:
    """What to_static wants of a mesh: vertices in metres, faces, the index of each face's material, UVs and normals by vertex."""
    MATS = ("M_Dalton_Milk", "M_Dalton_Glass", "M_Dalton_Foil", "M_Dalton_Slate", "M_Dalton_SlateDust")

    def __init__(self):
        self.v, self.f, self.m, self.uv, self.n = [], [], [], [], []

    def lathe(self, at, profile, seg, turn=0.0):
        """profile: (radius, height, material) in cm; neighbours of another material get an edge of their own."""
        P = [np.array(k[:2], float) for k in profile]
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            d = b - a
            nr, nz = d[1], -d[0]
            k = math.hypot(nr, nz) or 1.0
            i0 = len(self.v)
            for j in range(seg):
                t = turn + 2 * math.pi * j / seg
                c, s_ = math.cos(t), math.sin(t)
                for q in (a, b):
                    self.v.append((at[0] + 0.01 * q[0] * c, at[1] + 0.01 * q[0] * s_, 0.01 * q[1]))
                    self.n.append((nr / k * c, nr / k * s_, nz / k))
                    self.uv.append((j / seg, 0.05 * q[1]))
            for j in range(seg):
                u, w = i0 + 2 * j, i0 + 2 * ((j + 1) % seg)
                self.f.append((u, w, w + 1, u + 1))
                self.m.append(self.MATS.index(profile[i][2]))


def milk_mesh():
    """Two pints of silver top, as a milkman leaves them."""
    M = Loose()
    W, G, F = Loose.MATS[:3]
    body = [(0.0, 0.0, W), (3.5, 0.0, W), (3.85, 0.35, W), (3.95, 1.0, W), (3.95, 11.3, W), (3.82, 12.3, W), (3.45, 13.4, W), (2.75, 14.9, W), (2.25, 16.2, W), (2.0, 17.3, W), (1.95, 18.2, G), (1.95, 20.0, G), (2.2, 20.25, F), (2.25, 20.5, F), (2.2, 21.4, F), (1.9, 21.75, F), (0.0, 21.6, F)]
    M.lathe((0.0, 0.0), body, 28)
    M.lathe((0.085, 0.022), [(r, z - (0.5 if z > 21.5 and r == 0.0 else 0.0), m) for r, z, m in body], 28, 0.7)
    return to_static(Loose, M, "SM_Dalton_Milk")


def slates_mesh():
    """Welsh slates, 50 by 25 cm, 6 mm: some broke when they landed."""
    rng = random.Random(1719)
    M = Loose()
    for k in range(7):
        w, h = 0.125, 0.25
        whole = k < 2
        ring = [(-w, -h), (w, -h), (w, h), (-w, h)]
        if not whole:                                                 # what is left of it: the ring cut by a ragged line
            y = rng.uniform(-0.12, 0.14)
            a, b = y + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.06, 0.06)
            ring = [(-w, -h), (w, -h), (w, a), (0.4 * w, a + rng.uniform(-0.03, 0.04)), (-0.1 * w, (a + b) / 2 + rng.uniform(-0.04, 0.04)), (-0.6 * w, b + rng.uniform(-0.03, 0.03)), (-w, b)]
        ring = [(x + rng.gauss(0, 0.002), y_ + rng.gauss(0, 0.002)) for x, y_ in ring]
        turn, ox, oy = rng.uniform(0, 6.28), 0.62 * math.cos(2.4 * k) * math.sqrt(0.2 + k / 5.0), 0.62 * math.sin(2.4 * k) * math.sqrt(0.2 + k / 5.0)
        tx, ty = rng.gauss(0, 0.10), rng.gauss(0, 0.10)
        c, s_ = math.cos(turn), math.sin(turn)
        lift = 0.012 + abs(tx) * w + abs(ty) * h
        P = [(ox + x * c - y_ * s_, oy + x * s_ + y_ * c, lift + x * ty + y_ * tx) for x, y_ in ring]
        t = 0.0065
        for top in (True, False):
            i0 = len(M.v)
            for (x, y_, z), (u, v) in zip(P, ring):
                M.v.append((x, y_, z + (t if top else 0.0)))
                M.n.append((0.0, 0.0, 1.0 if top else -1.0))
                M.uv.append((u * 2, v * 2))
            f = tuple(range(i0, i0 + len(P)))
            M.f.append(f if top else f[::-1])
            M.m.append(4 if top and k in (1, 3, 4) else 3)
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            n = np.array([b[1] - a[1], a[0] - b[0], 0.0])
            n /= np.linalg.norm(n) or 1.0
            i0 = len(M.v)
            for q in ((a[0], a[1], a[2]), (b[0], b[1], b[2]), (b[0], b[1], b[2] + t), (a[0], a[1], a[2] + t)):
                M.v.append(q)
                M.n.append(tuple(n))
                M.uv.append((0.0, 0.0))
            M.f.append((i0, i0 + 1, i0 + 2, i0 + 3))
            M.m.append(3)
    return to_static(Loose, M, "SM_Dalton_Slates")


def to_static(C, M, name):
    import bpy
    from mathutils import Vector
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(M.v, float) * 100.0).tolist(), [], M.f)
    used = sorted(set(M.m))
    for k in used:
        me.materials.append(bpy.data.materials.get(C.MATS[k]) or bpy.data.materials.new(C.MATS[k]))
    me.polygons.foreach_set("material_index", [used.index(k) for k in M.m])
    me.polygons.foreach_set("use_smooth", [True] * len(M.f))
    loops = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.asarray(M.uv, np.float32)[loops].ravel())
    me.normals_split_custom_set_from_vertices([Vector(k) for k in M.n])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", 0.01
    for o in sc.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_tspace=False,
                             colors_type="LINEAR", bake_anim=False)
    sc.unit_settings.scale_length = 1.0
    r = [len(me.polygons), os.path.getsize(path) // 1024]
    bpy.data.objects.remove(ob, do_unlink=True)
    return r


# ------------------------------------------------------------------ what lies on it
RIM, HOLE, HC, CITY = "/Game/TheDrop/Environment/Rim/Meshes/", "/Game/TheDrop/Environment/Hole/Meshes/", "/Game/TheDrop/Environment/HalloranCourt/Meshes/", "/Game/TheDrop/City/Meshes/"
# by hand: mesh, s, q, yaw (0 = down the street, + to the right), pitch, roll, how far it is sunk (m), scale
SET = [
    (RIM + "SM_Rim_Slab_A", 2.6, 6.6, 70, 24, 4, 0.20, 1.15), (RIM + "SM_Rim_Slab_C", 6.4, 7.6, 100, 31, -8, 0.26, 1.2), (RIM + "SM_Rim_Slab_E", 11.2, 6.9, 60, 20, 10, 0.18, 1.1),
    (RIM + "SM_Rim_Slab_G", 15.6, 7.4, 120, 34, 6, 0.30, 1.25), (RIM + "SM_Rim_Slab_B", 20.4, 7.0, 80, 27, -12, 0.22, 1.2), (RIM + "SM_Rim_Slab_H", 24.6, 6.5, 40, 22, 9, 0.16, 1.1),
    (RIM + "SM_Rim_Slab_D", 29.4, 4.9, 20, 38, 6, 0.24, 1.1), (RIM + "SM_Rim_Slab_F", 28.4, -5.6, -30, 30, -8, 0.20, 1.15), (RIM + "SM_Rim_Slab_A", 31.8, -5.0, 150, 42, 5, 0.30, 1.1),
    (RIM + "SM_Rim_Slab_C", -2.0, -2.6, 200, 16, -4, 0.20, 1.0), (HC + "SM_HC_Rubble_Concrete_A", 9.0, 9.4, 30, 14, 8, 0.12, 1.2), (HC + "SM_HC_Rubble_Concrete_B", 18.0, 9.8, 75, 10, 12, 0.12, 1.2),
    (HC + "SM_HC_Rubble_Concrete_C", 4.0, 9.6, 20, 9, 16, 0.12, 1.15), (HC + "SM_HC_Rubble_Brick_A", 13.4, 8.6, 40, 16, 4, 0.10, 1.25), (HC + "SM_HC_Rubble_Brick_A", 22.6, 8.4, 130, 18, 6, 0.10, 1.2),
    (HC + "SM_HC_Rubble_Brick_A", 27.2, -5.0, 100, 12, 4, 0.08, 1.1), (HC + "SM_HC_Rubble_Concrete_B", 33.6, 5.6, 200, 22, 4, 0.10, 1.2),
    (RIM + "SM_Rim_Floor_Rebar_B", 7.6, 8.2, 20, 12, 10, 0.12, 1.0), (RIM + "SM_Rim_Floor_Pipe", 16.6, 6.1, 65, 14, 8, 0.10, 1.0), (RIM + "SM_Rim_Floor_Splinters_B", 12.2, 5.8, 10, 12, 4, 0.10, 0.9),
    (RIM + "SM_Rim_DrainPipe", 5.2, 5.6, 78, 8, 0, 0.06, 1.0), (RIM + "SM_Rim_KerbWide_A", -0.9, 1.8, 100, 6, 14, 0.07, 1.0), (RIM + "SM_Rim_KerbWide_B", -1.2, -0.4, 60, 4, -14, 0.08, 1.0),
    (RIM + "SM_Rim_Floor_Car_B", 24.2, 9.6, 200, 20, 14, 0.30, 1.0), (CITY + "SM_City_WheelieBin", 26.9, -4.6, 210, 70, 12, 0.10, 1.0), (RIM + "SM_Rim_Floor_Rag_B", 1.4, 5.4, 40, 6, 0, 0.0, 0.8),
]
SIZE = {"SM_Rim_Chunk_A": 0.28, "SM_Rim_Chunk_B": 0.22, "SM_Rim_Chunk_C": 0.27, "SM_Rim_Chunk_D": 0.26, "SM_Rim_Chunk_E": 0.12, "SM_Rim_Chunk_F": 0.18}


def scatter(low):
    import td_hole_rocks as K
    rng = np.random.default_rng(1707)
    items, big = {}, []

    def ground(x, y):
        e = 0.22
        z = height(np.array([x, x + e, x - e, x, x]), np.array([y, y, y, y + e, y - e]))
        v = np.array([-(z[1] - z[2]) / (2 * e), (z[3] - z[4]) / (2 * e), 1.0])                 # Blender's Y
        return float(z[0]), v / np.linalg.norm(v)

    def add(path, x, y, z, R, s):
        r = K.rotator(R)
        s = np.broadcast_to(np.asarray(s, float), 3)
        items.setdefault(path, []).append([round(x * 100, 1), round(y * 100, 1), round(z * 100, 1)] + [round(v, 1) for v in r] + [round(float(v), 3) for v in s])
    yaw0 = math.degrees(math.atan2(AY, AX))
    for path, s, q, yaw, pitch, roll, sunk, k in SET:
        x, y = to_world(s, q)
        z, _ = ground(x, y)
        items.setdefault(path, []).append([round(x * 100, 1), round(y * 100, 1), round((z - sunk - low.get(path.split("/")[-1], 0.0) * k) * 100, 1), roll, pitch, round(yaw0 + yaw, 1), k, k, k])
        big.append((x, y, 1.1))

    def spot(reach=8.0):
        """A place on the rubble, most of them near the street and the shop."""
        while True:
            s, q = rng.uniform(-3.0, 41.0), rng.uniform(-13.0, 15.0)
            d = max(abs(q) - HALF, s - LONG - 0.4, -s) if s < LONG + 1.0 else max(abs(q) - 3.1, 27.8 - s, s - BACK)
            if d < 0.12 or (1.0 < s < 25.8 and q < 0) or rng.random() > math.exp(-d / reach):
                continue
            x, y = to_world(s, q)
            if math.hypot(x - MIDX, y - MIDY) < 28.0:
                return x, y, d

    clear = lambda x, y, r: all(math.hypot(x - b[0], y - b[1]) > 0.72 * b[2] + r for b in big)      # noqa: E731
    rocks = ["BlockA", "BlockB", "BlockC", "SlabA", "SlabB", "ShardA", "ShardB"]
    tall = {"BlockA": 0.62, "BlockB": 0.78, "BlockC": 0.5, "SlabA": 0.24, "SlabB": 0.17, "ShardA": 0.4, "ShardB": 0.55, "CobbleA": 0.55, "CobbleB": 0.7, "CobbleC": 0.45}
    for count, kinds, lo, hi, pw in ((58, rocks, 0.6, 1.7, 2.0), (230, rocks, 0.24, 0.6, 2.2), (760, rocks + ["CobbleA", "CobbleB", "CobbleC"], 0.07, 0.24, 2.0)):
        k = tries = 0
        while k < count and tries < 60000:
            tries += 1
            x, y, d = spot(11.0 if hi > 1 else 6.0)
            s = float((lo ** (1 - pw) + (hi ** (1 - pw) - lo ** (1 - pw)) * rng.random()) ** (1 / (1 - pw)))
            if d < 0.45 * s + 0.1 or not clear(x, y, 0.42 * s):
                continue
            z, nrm = ground(x, y)
            kind = kinds[rng.integers(len(kinds))]
            add(HOLE + "SM_Hole_Rock_" + kind, x, y, z + tall[kind] * s * rng.uniform(-0.10, 0.26), K.lying(rng, nrm, 0.26), s * rng.uniform(0.88, 1.12, 3))
            if s > 0.4:
                big.append((x, y, 0.5 * s))
            k += 1
    k = 0
    while k < 330:
        x, y, d = spot(3.5)
        name = list(SIZE)[rng.integers(len(SIZE))]
        s = rng.uniform(0.5, 1.2)
        if not clear(x, y, SIZE[name] * s * 0.8):
            continue
        z, nrm = ground(x, y)
        add(RIM + name, x, y, z - low.get(name, 0) * s - 0.25 * SIZE[name] * s, K.lying(rng, nrm, 0.24), s * rng.uniform(0.9, 1.1, 3))
        k += 1
    for names, count, sink, lo, hi, base in ((("SM_Rim_Crumbs_A", "SM_Rim_Crumbs_B", "SM_Rim_Crumbs_C"), 150, 0.012, 0.7, 1.3, RIM), (("SM_Hole_Rock_PileA", "SM_Hole_Rock_PileB"), 90, 0.03, 0.5, 1.0, HOLE), (("SM_Hole_Rock_Bricks",), 44, 0.03, 0.5, 1.0, HOLE)):
        for _ in range(count):
            x, y, d = spot(5.0)
            z, nrm = ground(x, y)
            s = rng.uniform(lo, hi)
            add(base + names[rng.integers(len(names))], x, y, z - sink, K.lying(rng, nrm, 0.05), s * rng.uniform(0.9, 1.1, 3))
    k = 0
    while k < 560:
        cx, cy, d = spot(4.0)
        for _ in range(rng.integers(3, 12)):
            x, y = cx + rng.normal(0, 0.55), cy + rng.normal(0, 0.55)
            s, q = to_street(x, y)
            if abs(q) < HALF + 0.1 and -0.2 < s < 37.8:
                continue
            z, nrm = ground(x, y)
            add(HOLE + "SM_Hole_Rock_" + ("BrickA", "BrickA", "BrickB", "BrickC")[rng.integers(4)], x, y, z + 0.022, K.lying(rng, nrm, 0.45), np.full(3, rng.uniform(0.95, 1.05)))
            k += 1
    # and what has come down on the street itself, most of it along the houses and at the foot of the bank
    for _ in range(330):
        side = rng.random()
        q = -rng.uniform(3.1, 4.65) if side < 0.34 else rng.uniform(2.6, 4.72) if side < 0.80 else rng.triangular(-2.7, 2.0, 2.8)
        s = rng.uniform(0.2, 25.8)
        x, y = to_world(s * math.cos(math.radians(PHI)), q)
        z = P0[2] - s * math.sin(math.radians(PHI)) - 0.045 + (0.10 if abs(q) > 2.93 else 0.0)
        nrm = np.array([AX * math.sin(math.radians(PHI)), -AY * math.sin(math.radians(PHI)), math.cos(math.radians(PHI))])
        what = rng.random()
        if what < 0.56:
            add(HOLE + "SM_Hole_Rock_" + ("BrickA", "BrickB", "BrickC", "BrickB")[rng.integers(4)], x, y, z + 0.026, K.lying(rng, nrm, 0.16), np.full(3, rng.uniform(0.95, 1.05)))
        elif what < 0.78:
            add(HOLE + "SM_Hole_Rock_Cobble" + "ABC"[rng.integers(3)], x, y, z + 0.02, K.lying(rng, nrm, 0.3), rng.uniform(0.03, 0.13) * rng.uniform(0.85, 1.15, 3))
        else:
            add(RIM + "SM_Rim_Crumbs_" + "ABC"[rng.integers(3)], x, y, z - 0.012, K.lying(rng, nrm, 0.02), rng.uniform(0.4, 0.95) * rng.uniform(0.9, 1.1, 3))
    for _ in range(34):                                                      # slates slide off a roof when the street drops
        s, q = rng.uniform(1.0, 25.0), (-rng.uniform(3.0, 4.4) if rng.random() < 0.7 else -rng.uniform(0.6, 2.8))
        x, y = to_world(s * math.cos(math.radians(PHI)), q)
        nrm = np.array([AX * math.sin(math.radians(PHI)), -AY * math.sin(math.radians(PHI)), math.cos(math.radians(PHI))])
        add("/Game/TheDrop/Environment/Dalton/SM_Dalton_Slates", x, y, P0[2] - s * math.sin(math.radians(PHI)) - 0.045 + (0.10 if abs(q) > 2.93 else 0.0), K.lying(rng, nrm, 0.01), np.full(3, 1.0))
    small = ("Brick", "Cobble", "Crumbs", "Chunk_E", "Chunk_F", "Slates")
    out = []
    for m, v in sorted(items.items()):
        nm = m.split("/")[-1]
        tiny = any(k in nm for k in small) and "Rubble" not in nm and not nm.endswith("Bricks")
        out.append({"mesh": m, "collision": not (tiny or nm.endswith("Bricks") or any(k in nm for k in ("Rag", "Pile", "Chunk", "Rebar", "Splinters"))), "cull": 5200 if tiny else 0, "lumen": not tiny, "items": v})
    return out


def positions():
    low = {k.split("/")[-1]: v[5] / 100.0 for k, v in json.load(open(os.path.join(BASE, "review", "q", "meshlist.json"))).items()}
    b = scatter(low)
    s, q = np.arange(-3.0, 40.1, 1.0), np.arange(-6.0, 12.1, 1.0)
    SS, QQ = np.meshgrid(s, q)
    X, Y = to_world(SS, QQ)
    frame = {"p0": [v * 100 for v in P0], "along": [AX, AY], "right": [RX, RY], "phi": PHI, "theta": THETA, "long": LONG, "fold": round(FOLD * 100, 1), "water": round(WATER * 100, 1),
             "grid": {"s": [-3.0, 40.0, 1.0], "q": [-6.0, 12.0, 1.0], "z": [[round(float(v), 2) for v in row] for row in height(X, Y, False)]}}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "TD_Dalton_Drop.json"), "w") as f:
        json.dump({"note": "THE DROP, mission 1.7: made by blender/td_dalton_drop.py", "frame": frame, "batches": b}, f)
    return {"things": sum(len(k["items"]) for k in b), "batches": len(b)}


def main():
    import bpy
    import td_hole_walls as W
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["export"]
    t = time.time()
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    r = {}
    if args[0] in ("export", "street"):
        r["street"], r["foot"] = street_mesh(), foot_mesh()
    if args[0] in ("export", "street", "milk"):
        r["milk"], r["slates"] = milk_mesh(), slates_mesh()
    if args[0] in ("export", "ground"):
        W.OUT, W.NEW = OUT, os.path.join(OUT, "_new%d" % os.getpid())
        ob = ground_mesh()
        r["ground"] = [len(ob.data.polygons), W.export(ob)]
        W.hand_over()
        os.rmdir(W.NEW)
    r.update(positions())
    r["seconds"] = round(time.time() - t, 1)
    print("@@JSON@@" + json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
