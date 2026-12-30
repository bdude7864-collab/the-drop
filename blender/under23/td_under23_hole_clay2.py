"""THE DROP - the hole of mission 2.3 "Under the Pavement": what is round the opening in Dalton Street, the shaft through the fill, the beams in it, and the void under the road.

  python3 blender/under23/td_under23_hole.py [Rim Shaft Beam Cave]        writes export/under23; unreal/Python/td_ue_under23_hole.py brings it into the engine

Linux side: python3 with bpy, numpy, OpenCV, scikit-image. The workbench is blender/garage/td_garage_lib.py, the ground's heights come from blender/below22/td_below22_crack.py.
Millimetres. The frame of everything but the cave is that of SM_Below22_Crack: x along the crack from the road (-) to the houses (+), the footway's top at 0, y the other way round than in
Unreal. The cave has its own: x along the street, z = 0 where the boardwalk's boards will lie, its origin 18 m under the road straight below the opening.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_UNDER23_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "under23")))
os.environ["TD_BELOW22_OUT"] = OUT
sys.path.insert(0, os.path.join(HERE, "..", "below22"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

import td_below22_crack as C  # noqa: E402
from td_below22_kit import F, G, V3, fbm, rot, sm, unit  # noqa: E402

rng = np.random.default_rng
TAU = 2 * math.pi
OPEN, TOP, LOW, CUT = (950.0, 750.0), (1000.0, 850.0), (1400.0, 1250.0), (1085.0, 935.0)      # half the opening, the shaft's head, its foot, what is cut out of the street
BLACK, CLAY = (0.018, 0.0145, 0.0115), (0.122, 0.090, 0.056)


def wave(a):
    """How far the opening's line lies from the middle, 1 on the average: the same line as outline() in td_ue_under23_hole.py."""
    c, s = np.cos(a), np.sin(a)
    r = (np.abs(c) ** 2.7 + np.abs(s) ** 2.7) ** (-1 / 2.7)
    return r * (1 + 0.030 * np.sin(2 * a + 1.1) + 0.028 * np.sin(3 * a + 0.4) + 0.022 * np.sin(5 * a + 2.0) + 0.016 * np.sin(7 * a + 0.7))


def beyond(x, y, h):
    """Millimetres from that line, outwards along the ray from the middle; h: half its width and half its depth."""
    u, v = np.asarray(x) / h[0], np.asarray(y) / h[1]
    r = np.hypot(u, v) / wave(np.arctan2(v, u))
    return np.hypot(x, y) * (1 - 1 / np.maximum(r, 1e-3))


def png(name, im):
    im = (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, name), im[..., ::-1])


def corner(V, T, smooth=60.0):
    """Normals per corner; what is sharper than `smooth` degrees stays an edge."""
    P = V[T]
    f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    acc = np.zeros_like(V)
    for k in range(3):
        np.add.at(acc, T[:, k], f)
    n, fn = unit(acc)[T], unit(f)[:, None]
    return np.where((n * fn).sum(2, keepdims=True) > math.cos(math.radians(smooth)), n, fn)


def write(name, parts):
    """One mesh from parts: V (n, 3) mm, T (k, 3), N (k, 3, 3), uv: up to three lists of (k, 3, 2), col (n, 4), mat: the name of its slot."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = np.cumsum([0] + [len(p["V"]) for p in parts])
    V, T = np.concatenate([p["V"] for p in parts]) * 0.001, np.concatenate([p["T"] + k for p, k in zip(parts, o)])
    N = np.concatenate([p["N"].reshape(-1, 3) for p in parts])
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], T.tolist())
    for k in range(max(len(p["uv"]) for p in parts)):
        u = np.concatenate([(p["uv"][k] if k < len(p["uv"]) else 0 * p["uv"][0]).reshape(-1, 2) for p in parts])
        me.uv_layers.new(name="UVMap" if k == 0 else "UV%d" % k).data.foreach_set("uv", u.astype(F).ravel())
    if any("col" in p for p in parts):
        c = np.concatenate([p["col"][p["T"]].reshape(-1, 4) if "col" in p else np.tile([1.0, 0, 0, 0], (3 * len(p["T"]), 1)) for p in parts])
        me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER").data.foreach_set("color", c.astype(F).ravel())
    mats = list(dict.fromkeys(p["mat"] for p in parts))
    for m in mats:
        me.materials.append(bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", np.concatenate([np.full(len(p["T"]), mats.index(p["mat"])) for p in parts]).astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set(N.tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                             colors_type="LINEAR", path_mode="STRIP")
    print("%s: %d triangles, %s, from %s to %s mm" % (name, len(T), mats, (V.min(0) * 1000).round(0), (V.max(0) * 1000).round(0)), flush=True)


def lattice(P):
    """The triangles of a grid of points whose first axis runs down the sheet and whose second one runs along it; they look to where (along) x (up) looks."""
    m, n = P.shape[:2]
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
    a, b, c, d = (i * n + j).ravel(), (i * n + j + 1).ravel(), ((i + 1) * n + j + 1).ravel(), ((i + 1) * n + j).ravel()
    return np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)])


def bits(m, name, size, paint, obj):
    """Loose things out of the workbench: bakes them and gives them back as a part for write()."""
    A = G.Atlas(m, size, size, far=60.0, rays=32, name=name)
    paint(A)
    save(A, name)
    V, T = A.P.reshape(-1, 3), np.arange(3 * len(A.P)).reshape(-1, 3)
    return dict(V=V, T=T, N=A.N, uv=[A.uv], mat=name)


def save(A, name):
    A.save(name)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Garage_%s_%s.png" % (name, k)), os.path.join(OUT, "T_Under23_%s_%s.png" % (name, k)))


# ------------------------------------------------------------------ 2. round the opening, and what closes it
def lip(x, y):
    return np.abs(y - C.crest(x)) - C.half(x)


def plate(x, y):
    """Which piece of street this is: a number, and 0 for road, 1 for kerb, 2 for footway."""
    k = x - C.T * y
    j = y + C.T * x
    a = np.arctan2(y, x)
    on = np.where(k < C.KERB, 0, np.where(k < C.BACK, 1, 2))
    col = np.where(k < C.Q1, 0, np.where(k < C.Q2, 1, 2))
    row = np.where(j < -C.J1 - 500, 0, np.where(j < -C.J1, 1, np.where(j < C.J2, 2, 3)))
    w = 90 * fbm(np.stack([x, y, 0 * x], -1).reshape(-1, 3), 420, 3, 3).reshape(np.shape(x))
    road_ = np.where(y + 0.35 * x + w < -560, 0, np.where(y + w < 0, 1, np.where(y - 0.45 * x + w < 760, 2, 3)))
    return np.where(on == 0, road_, np.where(on == 1, 4 + (y > 0), 6 + 4 * col + row)), on


def lie(ids, x, y, seed, tilt=0.012, high=(4.0, 17.0)):
    r = rng(seed)
    a, b, h = r.normal(0, tilt, 24), r.normal(0, tilt, 24), r.uniform(*high, 24)
    return h[ids] + a[ids] * x + b[ids] * y


def crown(x, y, seed=5):
    """The top of everything here: the street's own heights, pushed up along the crack, every piece a little askew."""
    ids, on = plate(x, y)
    g = np.where(on == 0, C.road(x, y), C.foot(x, y))
    far = np.clip(lip(x, y) / 430, 0, 1)
    ridge = np.interp(x, [-1300, -950, -560, -90, 180, 800, 1300], [30, 92, 98, 122, 118, 88, 30]) * (1 - far) ** 1.1
    return g + ridge + lie(ids, x * 0.6, y * 0.6, seed)


def setts(x, y):
    """The old paving under the tarmac: how a break sticks out block by block, and how near a joint is."""
    r = np.floor(y / 112)
    u = x / 168 + 0.5 * (r % 2) + 0.06 * np.sin(r * 5.1)
    k = np.abs(np.sin((np.floor(u) * 12.9898 + r * 78.233)) * 43758.5453) % 1.0
    j = np.minimum((0.5 - np.abs(u % 1.0 - 0.5)) * 168, (0.5 - np.abs(y / 112 % 1.0 - 0.5)) * 112)
    return k, j


def breaks(X, under, seed):
    """How rough a broken side is: the tarmac's crumbs, then the setts, whole ones, then what they lie on."""
    line = 17 * fbm(X * V3(1, 1, 0.2).astype(F), 230, seed + 8, 4, 0.55) + 8 * fbm(X * V3(1, 1, 0.3).astype(F), 58, seed + 9, 3, 0.6)
    n = 5.5 * fbm(X, 74, seed, 4) + 3 * fbm(X, 17, seed + 1, 3)
    k, j = setts(X[:, 0], X[:, 1])
    st = sm(92, 104, under) * sm(222, 208, under)
    return line * (1 - 0.6 * st) + n * (1 - 0.6 * st) + st * ((k - 0.45) * 54 + 13 * sm(10, 2, j)) + 13 * sm(212, 236, under)


THICK = 250.0


def ring(X, s):
    """One half of what lies round the opening: the one up the street (s = -1) or the other; the crack parts them."""
    x, y, z = X[:, 0], X[:, 1], X[:, 2]
    zt = crown(x, y)
    under = zt - z
    q = beyond(x, y, OPEN)
    out_ = beyond(x, y, (CUT[0] + 84, CUT[1] + 84))
    ends = np.minimum(np.hypot((x - 1010) / 285, (y - C.crest(1010)) / 400), np.hypot((x + 1010) / 285, (y - C.crest(-1010)) / 400))
    out_ = np.minimum(out_, (ends - 1) * 300)                        # the two ends of the crack belong to it
    b = breaks(X, under, 40)
    d = G.smin(under - 0.8 * fbm(X, 110, 47, 3), THICK - under + 9 * fbm(X, 90, 48, 3), 2.5)
    d = G.smin(d, q - b, 5.0)
    d = G.smin(d, -out_ - 20 * fbm(X * V3(1, 1, 0.2).astype(F), 170, 49, 4, 0.6) - 4 * fbm(X, 30, 50, 3), 5.0)
    return -np.minimum(G.smin(d, lip(x, y) - 0.5 * b + np.where(np.abs(x) < 860, 900.0, 0.0), 5.0), s * (y - C.crest(x)))


def slab(i):
    s, right = (-1, 1)[i // 2], i % 2

    def f(X):
        x, y, z = X[:, 0], X[:, 1], X[:, 2]
        under = crown(x, y) - z
        b = breaks(X, under, 60 + 9 * i)
        d = G.smin(under - 0.8 * fbm(X, 110, 47, 3), THICK - under + 10 * fbm(X, 90, 58 + i, 3), 2.5)
        d = G.smin(d, -beyond(x, y, OPEN) - 24 - b, 5.0)
        d = G.smin(d, s * (y - C.crest(x)) - C.half(x) - 0.7 * b, 5.0)
        k = (x + 0.35 * y + 120) if s < 0 else (x - 0.30 * y - 20)   # where the two pieces of this side part
        return -G.smin(d, (k if right else -k) - 7 - 0.55 * b, 5.0)
    return f


def rim():
    m = G.Mesh()

    def add(part, f, lo, hi, step, faces, obj, drop=None):
        k = len(m.isl)
        m.soft(part, f, lo, hi, step, faces, angle=62, drop=drop, whole=True, obj=obj)
        for j in m.isl[k:]:
            P = j["P"].reshape(-1, 3)
            j["L"] = np.stack([P[:, 0], P[:, 1], crown(P[:, 0], P[:, 1]) - P[:, 2]], 1).reshape(-1, 3, 3)
            j["smooth"] = 44.0

    def hidden(c, n):
        g = C.ground(c[:, 0], c[:, 1])
        return (beyond(c[:, 0], c[:, 1], CUT) > 22) & (c[:, 2] < g - 14)
    for s in (-1, 1):
        add("rim", lambda X, s=s: ring(X, s), (-1330, -1080 if s < 0 else -60, -440), (1330, 60 if s < 0 else 1080, 150), 7.5, 25000, "SM_Under23_Rim", hidden)
    for i in range(4):
        s = (-1, 1)[i // 2]
        add("slab", slab(i), (-980 if i % 2 == 0 else -420, -800 if s < 0 else -60, -440), (420 if i % 2 == 0 else 980, 60 if s < 0 else 800, 150), 7.0, 16000, "SM_Under23_Slab_%d" % (i + 1))
    # crumbs along the edges
    r = rng(23)
    lib = []
    for i in range(8):
        L = G.Mesh()
        at = V3(3000 + 120 * i, 0, 400)
        R0 = r.uniform(0.75, 1.0, 3) * 15

        def lump(X, at=at, R0=R0, i=i):
            q = X - at
            f = np.linalg.norm(q / R0, axis=1) * 15 - 15.5
            for k in range(11):
                f = np.maximum(f, q @ unit(rng(100 * i + k).normal(size=3)) - R0.mean() * rng(100 * i + k + 50).uniform(0.26, 0.62))
            return f + 1.1 * fbm(X, 7, 300 + i, 3)
        L.soft(("cra", "crm")[i % 2], lump, at - 19, at + 19, 1.2, 140, obj="_lib", dens=1.2, whole=True)
        L.seat = at
        m += L
        lib.append(L)
    for k in range(620):
        a = r.uniform(0, TAU)
        w = wave(np.array(a))
        e = r.choice([-1, 1], p=[0.35, 0.65])
        q = (18 + abs(r.normal(0, 40))) if e < 0 else 212 + r.normal(0, 34)
        x, y = float((OPEN[0] * w + q) * math.cos(a)), float((OPEN[1] * w + q) * math.sin(a))
        if abs(x) > 900 and lip(x, y) < 8:
            continue
        size = float(np.exp(r.normal(math.log(6.2), 0.62)).clip(2.6, 34))
        z = float(max(crown(np.array([x]), np.array([y]))[0] if q < 205 else -1e9, C.ground(x, y)))
        on_road = x - C.T * y < C.BACK
        m.copies(lib[int(r.integers(0, 4)) * 2 + (0 if on_road == (r.random() < 0.8) else 1)], rot(r.normal(size=3), r.uniform(0, 360)) * (size / 9.0), (x, y, z + size * 0.34), obj="SM_Under23_Rim")
    A = G.Atlas(m, 4096, 4096, far=160.0, rays=24, name="Rim")
    street_paint(A)
    save(A, "Rim")
    V, T = A.P.reshape(-1, 3), np.arange(3 * len(A.P)).reshape(-1, 3)
    for o in dict.fromkeys(i["obj"] for i in m.isl):
        if o == "_lib":
            continue
        q = np.isin(A.isl, [k for k, i in enumerate(m.isl) if i["obj"] == o])
        write(o, [dict(V=V[T[q]].reshape(-1, 3), T=np.arange(3 * q.sum()).reshape(-1, 3), N=A.N[q], uv=[A.uv[q]], mat="Rim")])


def street_paint(A):
    p, l = A.p, A.l
    n1, n2, n3 = fbm(p, 300, 1, 4), fbm(p, 48, 2, 5), fbm(p, 7.5, 3, 4)
    crumb = A.on("cra", "crm")
    q = p - 9.0 * A.n                                                # a little into the piece: the kerb's own face stands just on the line between kerb and road
    ids, on = plate(q[:, 0], q[:, 1])
    under = l[:, 2] + 4 * n2
    k1, _, cid = G.cells(p, 7.5, 11, 0.95)
    b1, _, bid = G.cells(p + 3.2 * np.stack([fbm(p, 9, 31, 3), fbm(p, 9, 32, 3), fbm(p, 9, 33, 3)], 1), 17.0, 12)
    grain = 0.55 + 0.9 * (cid % 1.0)
    road_, kerb_, foot_ = (on == 0) & ~crumb, (on == 1) & ~crumb, (on == 2) & ~crumb
    up = sm(5.0, 1.0, under + 1.2 * n3) * sm(0.35, 0.65, A.n[:, 2])   # the worn top
    A.lay(np.ones(A.k), (0.055, 0.047, 0.036), 0.94)                 # what lies under it all: ash and sand
    A.lay(sm(0.5, 0.3, b1) * 0.7, np.array([0.105, 0.090, 0.070], F) * (0.45 + 0.9 * (bid % 1.0))[:, None], 0.9)
    A.h += 1.6 * sm(0.55, 0.2, b1) + 0.7 * n2 + 0.4 * n3
    # setts
    k, j = setts(p[:, 0], p[:, 1])
    st = sm(94, 102, under) * sm(222, 212, under) * ~kerb_
    A.lay(st, np.array([0.125, 0.117, 0.108], F) * ((0.60 + 0.70 * k) * (1 + 0.14 * n2 + 0.16 * n3))[:, None], 0.80)
    A.lay(st * sm(9, 4, j + 1.5 * n2) * 0.95, (0.040, 0.033, 0.025), 0.95)
    A.h += st * (0.5 * n3 - 1.6 * sm(9, 3, j))
    # tarmac: two coats of it, the lower one coarser and browner
    tar = road_ & (under < 98)
    A.lay(tar * 1.0, np.where((under > 52)[:, None], (0.043, 0.038, 0.033), (0.031, 0.0295, 0.0285)) * (1 + 0.22 * n2 + 0.20 * n3)[:, None], 0.86)
    stone = sm(0.45, 0.34, b1) * ((bid % 1.0) > np.where(under > 52, 0.10, 0.35))
    A.lay(tar * (1 - up) * stone, np.array([0.098, 0.088, 0.076], F) * (0.5 + 1.0 * (bid % 1.0))[:, None], 0.62)
    A.lay(tar * (1 - up) * 0.28, (0.105, 0.094, 0.080), 0.9)         # a break is lighter than the worn top: dust, and stone that has been split
    A.h += tar * (1 - up) * 1.5 * sm(0.5, 0.2, b1)
    A.lay(tar * up * sm(0.46, 0.34, k1) * 0.62, np.array([0.080, 0.075, 0.069], F) * grain[:, None], 0.74)
    A.h += tar * up * (0.9 * sm(0.50, 0.28, k1) + 0.35 * n2)
    # the footway: slabs of old concrete, brown grey, on a bed of sand
    fl = (foot_ & (under < 65)) | kerb_
    tone = 1 + 0.16 * np.sin(ids * 2.4 + 1.0)
    A.lay(foot_ & (under >= 65) & (under < 97), np.array([0.135, 0.100, 0.060], F) * (1 + 0.2 * n2 + 0.2 * n3)[:, None], 0.95)
    A.lay(fl * 1.0, np.array([0.128, 0.110, 0.087], F) * (tone * (1 + 0.16 * n1 + 0.12 * n2 + 0.10 * n3))[:, None], 0.86)
    A.lay(fl * up * sm(0.40, 0.30, k1) * 0.42, np.array([0.125, 0.108, 0.086], F) * grain[:, None], 0.78)
    A.h += fl * up * (0.35 * sm(0.46, 0.28, k1) + 0.25 * n2 + 0.12 * n3)
    A.lay(fl * up * sm(0.05, 0.5, fbm(p, 95, 13, 5, 0.6)) * 0.5, (0.055, 0.047, 0.036), 0.9)
    A.lay(fl * up * sm(0.52, 0.58, fbm(p, 30, 15, 5, 0.62)) * 0.4, (0.175, 0.170, 0.125), 0.92)
    A.lay(fl * (1 - up) * 0.9, np.array([0.150, 0.133, 0.108], F) * (1 + 0.12 * n2 + 0.12 * n3)[:, None], 0.9)
    A.lay(fl * (1 - up) * sm(0.42, 0.32, b1) * ((bid % 1.0) > 0.3) * 0.9, np.array([0.135, 0.112, 0.086], F) * (0.55 + 0.85 * (bid % 1.0))[:, None], 0.66)
    A.h += fl * (1 - up) * (0.8 * sm(0.46, 0.22, b1) + 0.45 * n3 + 0.5 * n2)
    # joints between the slabs, seen from above
    kk, jj = p[:, 0] - C.T * p[:, 1], p[:, 1] + C.T * p[:, 0]
    g = np.minimum.reduce([np.abs(kk - C.Q1), np.abs(kk - C.Q2), np.where(foot_, np.minimum(np.abs(jj + C.J1), np.minimum(np.abs(jj - C.J2), np.abs(jj + C.J1 + 500))), 1e3), np.abs(kk - C.BACK), np.abs(kk - C.KERB)])
    ln = sm(5.5, 2.5, g + 1.2 * n2) * up * (foot_ | kerb_)
    A.lay(ln, (0.024, 0.020, 0.015), 0.95)
    A.h -= 3.0 * ln
    # crumbs, hairlines, dirt, the damp that comes up along the edge
    A.lay(A.on("cra") * 1.0, np.array([0.036, 0.034, 0.032], F) * (1 + 0.3 * n3)[:, None], 0.85)
    A.lay(A.on("crm") * 1.0, np.array([0.140, 0.122, 0.096], F) * (1 + 0.16 * n2 + 0.16 * n3)[:, None], 0.92)
    f1, f2, _ = G.cells((p + 26 * np.stack([fbm(p, 60, 17, 3), fbm(p, 60, 18, 3), 0 * n1], 1)) * V3(1, 1, 0).astype(F), 190.0, 19)
    hair = up * sm(0.016, 0.004, f2 - f1) * (n1 > -0.1) * ~crumb
    A.lay(hair * 0.9, (0.016, 0.014, 0.012), 0.95)
    A.h -= hair * 1.2
    A.lay((~crumb) * sm(0.62, 0.20, A.ao + 0.15 * n2) * 0.7, (0.026, 0.022, 0.017), 0.95)
    A.lay(up * np.clip(0.40 + 0.34 * n1 + 0.30 * n2 + 0.25 * n3, 0, 1) * 0.42 * ~crumb, np.array([0.150, 0.130, 0.103], F) * (1 + 0.16 * n3)[:, None], 0.95)
    damp = sm(60, 10, np.abs(beyond(p[:, 0], p[:, 1], OPEN)) + 26 * n1) * 0.6 * ~crumb
    A.c *= (1 - 0.35 * damp)[:, None]
    A.r += (0.5 + 0.1 * n3 - A.r) * damp * 0.6
    A.c *= (1 - ((foot_ | kerb_) & (under < 65)) * (0.16 + 0.24 * up) - 0.25 * A.on("crm"))[:, None]      # beside the real street the paving was too pale; its breaks stay lighter


# ------------------------------------------------------------------ 3. the shaft
ROW, COL = 4096, 4096
WALL, CURL, REST = 4560.0, 220.0, 420.0                             # the profile: down the wall, round the lip, along the underside


def head(x, y):
    return C.ground(x, y) - 92.0


def base(a, t):
    """The shaft's plain surface: a is the angle, t the way down the profile."""
    k = np.clip(t / WALL, 0, 1)
    c, s = np.cos(a), np.sin(a)
    Q = np.stack([c * 900, s * 900, 1.35 * t], -1).reshape(-1, 3)
    w = wave(a) * (1 + 0.052 * fbm(Q, 1500, 5, 3).reshape(a.shape) + 0.016 * fbm(Q, 420, 6, 3).reshape(a.shape))
    x, y = (TOP[0] + (LOW[0] - TOP[0]) * k ** 0.9) * w * c, (TOP[1] + (LOW[1] - TOP[1]) * k ** 0.9) * w * s
    ragged = 130 * fbm(np.stack([c * 1300, s * 1300, 0 * a], -1).reshape(-1, 3), 900, 8, 5, 0.62).reshape(a.shape)
    z0 = head(x, y)
    z1 = -4650.0 + ragged
    z = z0 + (z1 - z0) * k
    e = unit(np.stack([x / LOW[0], y / LOW[1]], -1))
    f = np.clip((t - WALL) / CURL, 0, 1) * math.pi / 2
    r = CURL / (math.pi / 2)
    q = r * (1 - np.cos(f)) + np.clip(t - WALL - CURL, 0, None)
    return np.stack([x + e[..., 0] * q, y + e[..., 1] * q, z - r * np.sin(f)], -1)


def stamp(H, I, W1, ids, items, mmx, mmy, edge=7.0, seed=1):
    """Sets blocks into a wall: (column, row, turn, half length, half height, how far it stands out, slopes, a broken corner). H takes the highest, I its number."""
    h, w = H.shape
    r = rng(seed)
    for k, (cx, cy, th, hu, hv, h0, gx, gy, cut) in enumerate(items):
        sx = mmx[int(np.clip(cy, 0, h - 1))]
        R = math.hypot(hu, hv) + 8
        nx, ny = int(R / sx) + 2, int(R / mmy) + 2
        j = np.arange(max(0, int(cy) - ny), min(h, int(cy) + ny + 1))
        i = np.arange(int(cx) - nx, int(cx) + nx + 1)
        if len(j) < 2:
            continue
        X, Y = np.meshgrid((i - cx) * sx, (j - cy) * mmy)
        c, s = math.cos(th), math.sin(th)
        u, v = c * X + s * Y, -s * X + c * Y
        q = W1[np.ix_(j, i % w)] * 5.0
        d = np.maximum(np.abs(u) - hu, np.abs(v) - hv) + q
        if cut is not None:
            d = np.maximum(d, u * cut[0] + v * cut[1] - cut[2] + 2.2 * q)
        t = h0 + gx * u + gy * v - 0.9 * np.clip(edge + d, 0, None) ** 2 / edge + 0.8 * q
        g = (d < 0) & (t > H[np.ix_(j, i % w)])
        jj, ii = np.nonzero(g)
        H[j[jj], i[ii] % w] = t[g]
        I[j[jj], i[ii] % w] = ids + k


def beds(P, shape):
    """What the wall is made of at these places: noises, lumps, and how much of each bed there is, from the setts down to the black silt."""
    f = lambda q, *k: fbm(q, *k).reshape(shape)      # noqa: E731
    d = f(P, 900, 11, 3) * 70 + f(P, 160, 12, 4) * 22 - P[:, 2].reshape(shape) + (-110 * sm(C.KERB + 90, C.KERB - 90, P[:, 0]) * sm(2600, 700, -P[:, 2])).reshape(shape)      # the road lies lower than the footway
    k = dict(d=d, n1=f(P, 260, 13, 4), n2=f(P, 52, 14, 4), n3=f(P, 9, 15, 3))
    k["on"] = [sm(lo - 14, lo + 14, d) * (1 - sm(hi - 14, hi + 14, d)) for lo, hi in ((-400, E1), (E1, E2), (E2, E3), (E3, E4), (E4, 9000))]
    a, _, k["c1"] = (v.reshape(shape) for v in G.cells(P + 9 * np.stack([fbm(P, 40, 91), fbm(P, 40, 92), fbm(P, 40, 93)], 1), 58.0, 21))
    b, _, k["c2"] = (v.reshape(shape) for v in G.cells(P, 17.0, 22))
    c, _, k["c3"] = (v.reshape(shape) for v in G.cells(P, 7.0, 23))
    k.update(f1=a, g1=b, k1=c, lump=sm(0.62, 0.18, a), small=sm(0.55, 0.15, b), gouge=f(P * V3(1.0, 1.0, 0.14).astype(F), 44, 31, 4), sod=f(P, 420, 32, 3))
    q = P + 34 * np.stack([fbm(P, 120, 94), fbm(P, 120, 95), fbm(P, 120, 96)], 1)
    a, b, i = (v.reshape(shape) for v in G.cells(q * V3(1, 1, 0.8).astype(F), 185.0, 24))
    c = G.cells(q, 60.0, 25)[0].reshape(shape)
    k.update(clod=sm(0.78, 0.12, a) * (0.25 + 1.0 * (i % 1.0)), crumb=sm(0.66, 0.2, c), split=sm(0.055, 0.012, b - a) * sm(-0.1, 0.35, k["sod"]), cid=i % 1.0)      # the clay: clods, and where it has dried apart
    return k


E1, E2, E3, E4 = 430.0, 1330.0, 2700.0, 3930.0                       # how deep they end: setts, ash, brick rubble, clay; then black silt with timber


def shaft():
    r = rng(1891)
    L = WALL + CURL + REST
    t = (np.arange(ROW) + 0.5) / ROW * L
    # places on the plain surface, from a coarse grid
    ga, gt = np.meshgrid(-np.linspace(0, TAU, 257), np.linspace(0, L, 261))
    B = base(ga, gt)
    big = cv2.resize(B[:, :-1].astype(F), (COL, ROW), interpolation=cv2.INTER_LINEAR)
    sx = np.linalg.norm(np.diff(B, axis=1), axis=2).sum(1) / COL                     # mm a texel along the wall, by depth
    mmx = np.interp(t, gt[:, 0], sx).astype(F)
    mmy = L / ROW
    H, W1, d = np.empty((ROW, COL), F), np.empty((ROW, COL), F), np.empty((ROW, COL), F)
    I = np.full((ROW, COL), -1, np.int32)
    strips = [slice(k, k + 512) for k in range(0, ROW, 512)]         # the whole of it at once would not fit into the memory
    for y in strips:
        k = beds(big[y].reshape(-1, 3), (512, COL))
        on, n1, n2, n3, small = k["on"], k["n1"], k["n2"], k["n3"], k["small"]
        H[y] = on[0] * (-16 + 6 * n2 + 2 * n3 + 3 * small)
        H[y] += on[1] * (12 * n1 - 6 + 17 * k["lump"] * (k["c1"] % 1.0 > 0.35) + 6.5 * small + 2.4 * n3 + 2.2 * sm(0.5, 0.2, k["k1"]))
        H[y] += on[2] * (16 * n1 - 14 + 9 * n2 + 6 * small + 2 * n3)
        H[y] += on[3] * (22 * n1 + 19 * k["clod"] + 5.5 * k["crumb"] + 3.4 * k["gouge"] * sm(0.1, -0.3, k["sod"]) + 2.4 * n2 + 0.7 * n3 - 7 * k["split"] - 17)
        H[y] += on[4] * (20 * n1 + 10 * n2 + 2.0 * n3 - 6)
        W1[y], d[y] = n2 * 0.55 + n3 * 0.25, k["d"]
    row = lambda x, depth: np.interp(depth, np.maximum.accumulate(d[::8, int(x) % COL]), t[::8]) / mmy      # noqa: E731   the row at which a bed lies in this column
    # setts: two courses of the street before this one
    it = []
    for depth in (165.0, 338.0):
        x = 0.0
        while x < COL - 20:
            w = r.uniform(66, 92)
            s = mmx[int(300 / mmy)]
            it.append(((x + w / s) % COL, row(x + w / s, depth + r.normal(0, 5)), r.normal(0, 0.035), w - 5, r.uniform(52, 60), r.uniform(-8, 26), r.normal(0, 0.05), r.normal(0, 0.05), None))
            x += 2 * w / s
    stamp(H, I, W1, 0, it, mmx, mmy, 13.0)
    # brick rubble
    it = []
    for _ in range(620):
        x, depth = r.uniform(0, COL), r.uniform(E2 + 30, E3 - 40)
        hu, hv = ((107, 33), (51, 33), (107, 51))[int(r.choice(3, p=[0.45, 0.30, 0.25]))]
        cut = None
        if r.random() < 0.55:
            q = r.uniform(0, TAU)
            cut = (math.cos(q), math.sin(q), r.uniform(8, 60))
        it.append((x, row(x, depth), r.normal(0, 0.55) if r.random() < 0.75 else r.uniform(0, TAU), hu, hv, r.uniform(-14, 40), r.normal(0, 0.20), r.normal(0, 0.24), cut))
    stamp(H, I, W1, 1000, it, mmx, mmy, 6.0)
    # broken ends of boards in the black silt, lying flat
    it = []
    for _ in range(70):
        x, depth = r.uniform(0, COL), r.uniform(E4 + 40, 4900)
        it.append((x, row(x, depth), r.normal(0, 0.16), r.uniform(60, 300), r.uniform(14, 34), r.uniform(4, 40), r.normal(0, 0.03), r.normal(0, 0.10), None))
    stamp(H, I, W1, 2000, it, mmx, mmy, 4.0)
    del W1
    cave = np.clip((cv2.GaussianBlur(H, (0, 0), 16) - H) / 16.0, -1, 1)
    # ------------- colour
    BC, OR = np.empty((ROW, COL, 3), np.uint8), np.empty((ROW, COL, 3), np.uint8)
    ao = np.clip(1 - 0.75 * sm(0.0, 1.0, cave) - 0.25 * sm(0.0, 1.0, (cv2.GaussianBlur(H, (0, 0), 50) - H) / 40.0), 0.15, 1)
    for y in strips:
        P = big[y].reshape(-1, 3)
        k = beds(P, (512, COL))
        on, n1, n2, n3, small, lump, k1, c1, c2, c3, f1, g1 = (k[q] for q in ("on", "n1", "n2", "n3", "small", "lump", "k1", "c1", "c2", "c3", "f1", "g1"))
        dd, cv, ii = k["d"], cave[y], I[y]
        v = lambda c: np.asarray(c, F)      # noqa: E731
        pick = c1 % 1.0
        col = np.ones((512, COL, 1), F) * v((0.115, 0.085, 0.052))
        rough = np.full((512, COL), 0.92, F)

        def lay(m, c, ro=None):
            m = np.clip(m, 0, 1).astype(F)
            col[...] += (np.asarray(c, F) - col) * m[..., None]
            if ro is not None:
                rough[...] += (np.asarray(ro, F) - rough) * m
        tone = (1 + 0.22 * n1 + 0.20 * n2 + 0.12 * n3)[..., None]
        lay(on[0], v((0.120, 0.090, 0.055)) * tone, 0.93)
        lay(on[1], v((0.030, 0.0275, 0.0260)) * tone, 0.90)
        lay(on[1] * lump * (pick > 0.55), v((0.070, 0.043, 0.034)) * tone * (0.6 + 0.9 * (c1 * 7.3 % 1.0))[..., None], 0.78)  # clinker: purple, brown
        lay(on[1] * lump * ((pick > 0.40) & (pick < 0.50)), v((0.150, 0.074, 0.030)) * tone, 0.92)                          # rust
        lay(on[1] * small * (c2 % 1.0 > 0.90), v((0.330, 0.300, 0.255)) * tone, 0.95)                                       # white ash
        lay(on[1] * sm(0.40, 0.30, k1) * (c3 % 1.0 > 0.80), v((0.120, 0.105, 0.090)) * tone, 0.9)
        glass = on[1] * sm(0.30, 0.26, g1) * (c2 % 1.0 < 0.045)
        lay(glass, np.where((c2 * 13.7 % 1.0 > 0.4)[..., None], v((0.030, 0.085, 0.050)), v((0.070, 0.030, 0.009))), 0.10)
        lay(on[1] * sm(0.36, 0.30, f1) * (pick < 0.035), v((0.42, 0.385, 0.32)) * tone, 0.55)                               # oyster shells
        lay(on[2], v((0.135, 0.082, 0.055)) * tone, 0.95)
        lay(on[2] * small * (c2 % 1.0 > 0.62), v((0.255, 0.225, 0.180)) * tone, 0.95)                                       # mortar
        lay(on[2] * small * (c2 % 1.0 < 0.30), v((0.185, 0.062, 0.034)) * tone, 0.93)
        lay(on[3], v(CLAY) * tone * (0.86 + 0.28 * k["cid"])[..., None], 0.62)
        lay(on[3] * sm(0.0, 0.42, fbm(P, 330, 41, 4, 0.6).reshape(n1.shape)) * 0.85, v((0.086, 0.088, 0.076)) * tone, 0.58)      # grey where no air came
        lay(on[3] * sm(0.34, 0.55, fbm(P, 150, 42, 5, 0.65).reshape(n1.shape)) * 0.55, v((0.170, 0.088, 0.034)) * tone, 0.70)     # iron
        lay(on[3] * small * (c2 % 1.0 > 0.93), v((0.200, 0.180, 0.150)) * tone, 0.8)                                       # a pebble
        lay(on[3] * k["split"] * 0.85, v((0.022, 0.017, 0.012)), 0.9)
        lay(on[4], v(BLACK) * tone, 0.62)
        lay(on[4] * sm(0.35, 0.65, n1 + 0.4 * n2) * 0.6, v((0.060, 0.047, 0.030)) * tone, 0.66)
        a_, b_ = (ii * 0.61803 % 1.0).astype(F), (ii * 0.37717 % 1.0).astype(F)
        qs, qb, qw = (ii >= 0) & (ii < 1000), (ii >= 1000) & (ii < 2000), ii >= 2000
        lay(qs, v((0.120, 0.112, 0.103)) * ((0.62 + 0.75 * a_) * (1 + 0.10 * n2 + 0.16 * n3))[..., None], 0.74)
        lay(qs * sm(0.44, 0.34, k1) * (c3 % 1.0 > 0.7) * 0.6, v((0.22, 0.205, 0.19)), 0.7)
        brick = np.stack([0.165 + 0.085 * a_, 0.050 + 0.030 * a_ + 0.018 * b_, 0.028 + 0.016 * b_], -1) * (0.62 + 0.65 * b_)[..., None]
        lay(qb, brick * (1 + 0.12 * n2 + 0.16 * n3)[..., None], 0.90)
        lay(qb * sm(0.05, 0.45, n2 + 0.5 * n1 + 0.4 * (a_ - 0.5)) * 0.55, v((0.250, 0.215, 0.170)) * tone, 0.95)            # old mortar on them
        lay(qb * (a_ > 0.93) * 0.9, v((0.040, 0.030, 0.030)) * tone, 0.55)                                                  # a burnt one
        grain = fbm(P * V3(1, 1, 26).astype(F), 420, 51, 4, 0.6).reshape(n1.shape)
        lay(qw, v((0.030, 0.0215, 0.0150)) * (1 + 0.55 * grain + 0.2 * a_)[..., None], 0.66)
        H[y] += np.where(qw, 1.6 * grain, F(0))
        # dirt in what lies deep, water that runs down it: more and more of it
        lay(sm(0.05, 0.75, cv) * 0.55, v((0.030, 0.024, 0.018)), 0.93)
        run = fbm(P * V3(1, 1, 0.045).astype(F), 210, 61, 5, 0.6).reshape(n1.shape)
        wet = np.clip(sm(0.10, 0.62, run + 0.35 * n1) * sm(300, 1500, dd) + 0.75 * sm(E3 - 200, E3 + 500, dd) + 0.25 * sm(0.0, 0.5, n1), 0, 1) * (1 - 0.5 * glass)
        col *= (1 - 0.42 * wet)[..., None]
        rough += (np.clip(0.47 + 0.12 * n2 + 0.06 * n3, 0.25, 0.7) - rough) * wet * 0.70
        lay((1 - wet) * sm(0.15, 0.8, -cv) * 0.18, v((0.20, 0.175, 0.14)), 0.95)
        BC[y] = (G.to_srgb(np.clip(col, 0.002, 1)) * 255 + 0.5).astype(np.uint8)
        OR[y] = (np.stack([ao[y], np.clip(rough, 0.05, 1), 0 * rough], -1) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, "T_Under23_Shaft_BC.png"), BC[..., ::-1])
    cv2.imwrite(os.path.join(OUT, "T_Under23_Shaft_ORM.png"), OR[..., ::-1])
    del BC, OR, I, big, ao, cave
    # ------------- the mesh: the same heights, without what is finer than its own squares
    NA, NT = 330, 232
    soft = cv2.GaussianBlur(np.concatenate([H[:, -64:], H, H[:, :64]], 1), (0, 0), 5.5)[:, 64:-64]
    ga, gt = np.meshgrid(-np.linspace(0, TAU, NA + 1), np.linspace(0, L, NT + 1))
    B = base(ga, gt)
    du = np.roll(B[:, :-1], -1, 1) - np.roll(B[:, :-1], 1, 1)
    dt = np.gradient(B[:, :-1], axis=0)
    N = unit(np.cross(du, -dt))
    N = np.concatenate([N, N[:, :1]], 1)
    px = lambda im: cv2.remap(im, ((-ga / TAU * COL - 0.5) % COL).astype(F), np.clip(gt / L * ROW - 0.5, 0, ROW - 1).astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)      # noqa: E731
    h = px(soft)
    h[0] = np.minimum(h[0], 0)                                       # its head stays behind the rim
    X = B + N * h[..., None]
    X[:, -1] = X[:, 0]
    hg = cv2.remap(h.astype(F), *np.meshgrid(((np.arange(COL) + 0.5) / COL * NA).astype(F), ((np.arange(ROW) + 0.5) / ROW * NT).astype(F)), cv2.INTER_LINEAR)
    D = H - hg
    dx = (np.roll(D, -1, 1) - np.roll(D, 1, 1)) / (2 * mmx[:, None])
    dy = np.gradient(D, axis=0) / mmy
    nn = np.stack([-dx, dy, np.ones_like(D)], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    png("T_Under23_Shaft_N.png", nn * 0.5 + 0.5)
    del nn, D, dx, dy, hg
    U = np.stack([-ga / TAU, 1 - gt / L], -1).reshape(-1, 2)
    T = lattice(X)
    V = X.reshape(-1, 3)
    parts = [dict(V=V, T=T, N=corner(V, T, 75), uv=[U[T]], mat="Shaft")]
    # the seam of the closed sheet: the same normals on both sides
    n0 = parts[0]["N"].reshape(-1, 3)
    c = T.ravel() % (NA + 1)
    acc = np.zeros((NT + 1, 3))
    for e in (0, NA):
        np.add.at(acc, T.ravel()[c == e] // (NA + 1), n0[c == e])
    for e in (0, NA):
        n0[c == e] = unit(acc)[T.ravel()[c == e] // (NA + 1)]
    parts.append(under(X[-1], N[-1]))
    parts.append(things(X, N, H, d, t, mmy))
    write("SM_Under23_Shaft", parts)


def under(ring, down):
    """Three metres of underside round the lip, in the hole's own ground; its outer edge goes up into the cave's roof."""
    n = len(ring)
    mid = ring.mean(0) * [1, 1, 0]
    e = unit((ring - mid) * [1, 1, 0])
    q = np.concatenate([[0, 60, 140], np.linspace(250, 2750, 22)])
    P = ring[None] + e[None] * q[:, None, None]
    flat = P.reshape(-1, 3).copy()
    k = sm(0, 260, q)[:, None]                                       # the lip's raggedness must not run out into rays
    P[..., 2] = ring[None, :, 2] * (1 - k) + (-4800.0) * k
    b = (150 * fbm(flat, 1100, 71, 4, 0.55) + 46 * fbm(flat, 260, 72, 4)).reshape(P.shape[:2])
    P[..., 2] += b * sm(0, 300, q)[:, None] + 750 * (sm(1700, 2750, q) ** 1.4)[:, None]
    P[:, -1] = P[:, 0]
    T = lattice(P)
    V = P.reshape(-1, 3)
    N = corner(V, T, 80)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))]) / 1000
    uv0 = np.stack([np.tile(s, len(q)), np.repeat(q / 1000, n)], -1)
    kind = np.where(q < 900, 2.0, 2.0 - 0.9 * sm(900, 1500, q))
    uv1 = np.stack([np.repeat(kind, n), np.full(len(V), 0.37)], -1)
    hollow = np.clip(0.75 - 0.004 * b.ravel(), 0.1, 1)
    wet = np.clip(np.repeat(0.62 - 0.32 * sm(300, 1800, q), n) + 0.30 * fbm(flat, 700, 74, 4), 0.05, 0.8)
    col = np.stack([hollow, wet, 0.25 * np.clip(fbm(V, 500, 73, 3) + 0.2, 0, 1), np.repeat(0.55 * sm(700, 0, q), n)], -1)
    return dict(V=V, T=T, N=N, uv=[uv0[T], uv1[T], 0 * uv1[T]], col=col, mat="Ground")


def things(X, N, H, d, t, mmy):
    """What sticks out of the wall: the broken drain, splinters of black timber, roots at the lip, a few bricks that hold on by one end."""
    r = rng(7)
    m = G.Mesh()
    nt, na = X.shape[0] - 1, X.shape[1] - 1
    L = WALL + CURL + REST

    def at(a, z):
        """Where the wall is in this direction and at this height, and where it looks."""
        j = int((-a % TAU) / TAU * na) % na
        i = int(np.argmin(np.abs(X[: int(nt * 0.9), j, 2] - z)))
        return X[i, j], N[i, j]
    # the drain: salt-glazed, nine inches, broken where the shovel or the fall found it
    p, n = at(3.75, -3330)
    n = unit(n * [1, 1, 0.0] + V3(0, 0, -0.10))
    x = unit(np.cross([0, 0, 1.0], n))
    M = np.stack([x, np.cross(n, x), n], 1)
    brk = lambda th: 34 * np.sin(2 * th + 0.5) + 22 * np.sin(3 * th + 1.9) + 9 * np.sin(8 * th) + 6 * np.sin(17 * th + 1)      # noqa: E731
    th = np.linspace(0, TAU, 65)
    for part, ra, rb, flip in (("glaze", 116.0, 116.0, True), ("bore", 94.0, 94.0, False)):
        z = np.linspace(0, 1, 14)
        top = 128 + brk(th)
        ZZ = -170 + (top[:, None] + 170) * z[None]
        Q = np.stack([ra * np.cos(th)[:, None] * np.ones((1, 14)), ra * np.sin(th)[:, None] * np.ones((1, 14)), ZZ], -1)
        m.grid(part, Q @ M.T + p, np.stack([th[:, None] * ra * np.ones((1, 14)), ZZ], -1), Q, flip=not flip, obj="b", smooth=60)
    top = 128 + brk(th)
    Q = np.stack([np.stack([k * np.cos(th), k * np.sin(th), top - 5 * abs(k - 105) / 11], -1) for k in (94.0, 105.0, 116.0)], 1)
    m.grid("shard", Q @ M.T + p, np.stack([np.repeat(th[:, None] * 105, 3, 1), np.tile([0, 11, 22.0], (65, 1))], -1), Q, flip=True, obj="b", smooth=60)
    # splinters: boards and battens that broke along their grain
    for k in range(26):
        a, z = r.uniform(0, TAU), r.uniform(-4560, -3960)
        p, n = at(a, z)
        le, w, h = r.uniform(170, 430), r.uniform(26, 85), r.uniform(12, 30)
        dr = unit(n * [1, 1, 0.2] + r.normal(0, 0.42, 3) + V3(0, 0, -0.22))
        s = unit(np.cross(dr, unit(V3(r.normal(0, 0.4), r.normal(0, 0.4), 1))))
        M = np.stack([dr, s, np.cross(dr, s)], 1)
        teeth = r.uniform(0.35, 1.0, 7)

        def broken(P, le=le, w=w, teeth=teeth, h=h):
            u = np.clip((P[..., 1] / w + 0.5) * 6, 0, 6)
            e = np.interp(u, np.arange(7), teeth)
            q = np.clip(P[..., 0] / le + 0.5, 0, 1)
            P = P.copy()
            P[..., 0] = -le / 2 + le * q * (1 - (1 - e) * sm(0.35, 1.0, q))
            P[..., 2] *= 1 - 0.55 * sm(0.55, 1.0, q)
            return P
        m.box("wood", (0, 0, 0), (le, w, h), 2.0, M, n=(9, 6, 1), deform=broken, at=p + dr * (le / 2 - 95), obj="b", smooth=45)
    # roots
    for k in range(34):
        j = int(r.integers(0, na))
        i = int(nt * r.uniform(0.86, 0.985))
        p = X[i, j] - N[i, j] * 12
        le = r.uniform(180, 760) * (1.5 if r.random() < 0.15 else 1)
        s = np.linspace(0, 1, 14)[:, None]
        way = p + N[i, j] * (60 * np.sin(s * 2.0)) + V3(0, 0, -le) * s ** 1.15 + (r.normal(0, 60, 3) * [1, 1, 0]) * s + 14 * np.stack([np.sin(s[:, 0] * r.uniform(5, 12) + k), np.cos(s[:, 0] * r.uniform(5, 12)), 0 * s[:, 0]], 1)
        m.tube("root", way, np.linspace(r.uniform(3.0, 9.5), 0.9, 14), 6, obj="b", dens=0.6)
    # bricks
    for k in range(16):
        p, n = at(r.uniform(0, TAU), r.uniform(-2560, -1450))
        dr = unit(n + r.normal(0, 0.5, 3))
        s = unit(np.cross(dr, r.normal(size=3)))
        m.box("brick", (0, 0, 0), (215, 102, 65), 5.0, np.stack([dr, s, np.cross(dr, s)], 1), n=(3, 2, 2), at=p + dr * r.uniform(-45, 5), obj="b", smooth=40)

    def paint(A):
        q = A.on
        n1, n2, n3 = fbm(A.p, 90, 1, 4), fbm(A.p, 17, 2, 4), fbm(A.p, 3.2, 3, 3)
        grain = fbm(A.l * V3(0.05, 1, 1).astype(F), 9, 4, 5, 0.6)
        A.lay(np.ones(A.k), (0.05, 0.04, 0.03), 0.8)
        A.lay(q("wood") * 1.0, np.array([0.030, 0.021, 0.0145], F) * (1 + 0.75 * grain + 0.2 * n3)[:, None], 0.60 + 0.12 * n2)
        A.h += q("wood") * (1.1 * grain + 0.2 * n3)
        A.lay(q("root") * 1.0, np.array([0.050, 0.032, 0.019], F) * (1 + 0.4 * n2 + 0.3 * n3)[:, None], 0.72)
        gl = q("glaze", "bore")
        A.lay(gl * 1.0, np.array([0.105, 0.042, 0.016], F) * (1 + 0.35 * n1 + 0.30 * n2 + 0.12 * n3)[:, None], 0.20 + 0.06 * n2)
        A.h += gl * (0.35 * n3 + 0.5 * n2)
        A.lay(q("shard") * 1.0, np.array([0.30, 0.205, 0.120], F) * (1 + 0.15 * n2 + 0.2 * n3)[:, None], 0.92)
        A.lay(q("brick") * 1.0, np.array([0.185, 0.062, 0.033], F) * (1 + 0.25 * n1 + 0.14 * n2 + 0.16 * n3)[:, None], 0.92)
        A.lay(q("brick") * sm(0.0, 0.5, n1 + 0.5 * n2) * 0.7, (0.25, 0.215, 0.17), 0.95)
        A.h += q("brick") * (0.6 * n2 + 0.5 * n3)
        mud = sm(0.05, 0.55, n1 + 0.6 * n2 + 0.5 * (0.6 - A.ao))
        A.lay(mud * 0.8 * ~q("brick"), np.array([0.060, 0.043, 0.025], F) * (1 + 0.3 * n3)[:, None], 0.66)
        A.lay(sm(0.62, 0.22, A.ao) * 0.7, (0.022, 0.017, 0.012), 0.9)
        A.c *= (1 - 0.25 * sm(-0.2, 0.5, n2))[:, None]
    p = bits(m, "Bits", 2048, paint, "b")
    print("   things: %d triangles" % len(p["T"]), flush=True)
    return p


# ------------------------------------------------------------------ 4. the beams
SIDE, LONG = 360.0, 3700.0                                           # across the shaft at -4.1 m, along x; its near face stands at y = 0, the free side is y < 0
BEAM_AT = V3(0.0, 182.0, -4100.0)
FIGURE = 160.0


def figures(px=2.0):
    """1891 cut with a chisel: how deep, in millimetres, two texels a millimetre; x along the beam, y up."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = int(640 * px), int(260 * px)
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Bold.ttf", 100)
    a = font.getbbox("1")
    font = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Bold.ttf", int(100 * FIGURE * px / (a[3] - a[1])))
    x = 46 * px
    for k, ch in enumerate("1891"):
        b = font.getbbox(ch)
        q = Image.new("L", (W, H), 0)
        ImageDraw.Draw(q).text((x - b[0], H * 0.5 + FIGURE * px / 2 - b[3] + (3, -4, 2, -3)[k] * px), ch, fill=255, font=font)
        q = q.rotate((1.6, -2.0, 1.1, -1.4)[k], center=(x + 40 * px, H / 2), resample=Image.BICUBIC)
        im.paste(255, (0, 0), q)
        x += (b[2] - b[0]) + (34, 30, 32, 0)[k] * px
    del dr
    m = np.asarray(im).astype(F) / 255
    y, xx = np.mgrid[0:H, 0:W].astype(F)
    Q = np.stack([xx.ravel(), y.ravel(), 0 * y.ravel()], 1)
    m = cv2.remap(m, xx + 1.6 * fbm(Q, 46, 81, 3).reshape(H, W), y + 1.6 * fbm(Q, 46, 82, 3).reshape(H, W), cv2.INTER_LINEAR)
    d = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / px
    chips = 0.5 * np.abs(np.sin((xx * 0.42 + y * 0.9) / (9 * px)))
    return np.minimum(d * 1.05, 10.5) * (0.92 + 0.10 * chips), px


def timber(m, part, size, M, at, obj, seed, ends=(1, 1), cut=None, soft=0.0):
    """A hewn beam: four sides and its ends, as islands; its own coordinates are along it, across it, up. soft: how far the end at +x has rotted."""
    l, w, h = size
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    n = int(l / 26)
    x = np.linspace(-l / 2, l / 2, n + 1)
    for i in range(4):
        (y0, z0), (y1, z1) = corners[i], corners[(i + 1) % 4]
        k = np.linspace(0, 1, 15)
        Y, Z = y0 + (y1 - y0) * k, z0 + (z1 - z0) * k
        nrm = V3(0, z1 - z0, -(y1 - y0)) / np.hypot(y1 - y0, z1 - z0)
        P = np.stack([np.repeat(x[:, None], 15, 1), np.tile(Y, (n + 1, 1)), np.tile(Z, (n + 1, 1))], -1)
        Q = P.reshape(-1, 3)
        e = np.minimum(k, 1 - k) * np.hypot(y1 - y0, z1 - z0)
        dent = 5.0 * fbm(Q * V3(0.35, 1, 1).astype(F), 150, seed, 3) + 3.2 * np.abs(np.sin(Q[:, 0] / 46 + 2.4 * fbm(Q, 260, seed + 1, 2) + i)) * (i != 9)
        dent = dent.reshape(P.shape[:2]) - 9 * np.clip(1 - e / 17, 0, 1)[None] ** 2 * (1 + 0.8 * fbm(Q, 90, seed + 2, 3).reshape(P.shape[:2]))
        if soft:
            q = sm(l / 2 - soft, l / 2, P[..., 0])
            dent -= q * (16 + 30 * np.abs(fbm(Q * V3(0.25, 1, 1).astype(F), 60, seed + 5, 3)).reshape(P.shape[:2]))
        dent[:, 0], dent[:, -1] = dent[:, 0] * 0.7, dent[:, -1] * 0.7
        inward = unit(np.stack([0 * P[..., 0], P[..., 1] / w, P[..., 2] / h], -1))
        P = P + np.where((e < 1)[None, :, None], inward, nrm) * dent[..., None]
        s = k * np.hypot(y1 - y0, z1 - z0)
        L = np.stack([np.repeat(x[:, None], 15, 1), np.tile(s, (n + 1, 1)), np.full((n + 1, 15), float(i))], -1)
        m.grid(part, P @ np.asarray(M).T + at, np.stack([np.repeat(x[:, None], 15, 1), np.tile(s, (n + 1, 1))], -1), L, flip=True, obj=obj, smooth=50)
    for sg, on in ((-1, ends[0]), (1, ends[1])):
        if on:
            k = np.linspace(-1, 1, 25)
            Y, Z = np.meshgrid(k * w / 2 * 0.955, k * h / 2 * 0.955, indexing="ij")
            Q = np.stack([Y, Z, 0 * Y], -1).reshape(-1, 3)
            deep = (7 * fbm(Q, 60, seed + 7, 4) + (soft * 0.55 * np.abs(fbm(Q, 74, seed + 8, 3)) if sg > 0 else 0)).reshape(Y.shape)
            P = np.stack([sg * (l / 2 - deep - 2), Y, Z], -1)
            m.grid(part + "end", P @ np.asarray(M).T + at, np.stack([Y, Z], -1), np.stack([Y, Z, 0 * Y + sg], -1), flip=sg < 0, obj=obj, smooth=50)


def beam():
    dep, px = figures()
    m = G.Mesh()
    B, E = "SM_Under23_Beam", "SM_Under23_BeamEnd"
    timber(m, "pine", (LONG, SIDE, SIDE), rot((1, 0, 0), 2.0) @ rot((0, 0, 1), 1.2) @ rot((0, 1, 0), -1.5), BEAM_AT, B, 11)
    # the other one: it comes up out of the road's end of the crack, away from the opening
    d = unit(V3(-0.42, 0.16, 0.89))
    s = unit(np.cross([0, 0, 1.0], d))
    M = np.stack([d, s, np.cross(d, s)], 1)
    timber(m, "pine", (1500, 250, 232), M, V3(-1130, 24, -90) + d * 160, E, 31, ends=(0, 1), soft=150.0)
    A = G.Atlas(m, 4096, 2048, far=120.0, rays=24, name="Beam")
    l, q = A.l, A.on("pine")
    en = ~q
    n1, n2, n3 = fbm(A.p, 420, 1, 4), fbm(A.p, 60, 2, 4), fbm(A.p, 7, 3, 4)
    u = np.where(q, l[:, 0], 0)
    grain = fbm(np.stack([u * 0.035, l[:, 1] + 60 * l[:, 2], 0 * u], 1), 7.5, 4, 5, 0.62)
    knots, _, kid = G.cells(np.stack([u * 0.45, l[:, 1] + 400 * l[:, 2], 0 * u], 1), 210.0, 6)
    knot = q * sm(0.13, 0.07, knots + 0.02 * n2) * ((kid % 1.0) > 0.45)
    r_ = np.hypot(l[:, 0] - 30, l[:, 1] + 210)                       # the rings, seen at its end
    rings = np.sin((r_ + 5 * fbm(l, 60, 8, 3)) / 1.15)
    A.lay(np.ones(A.k), np.array([0.0235, 0.0172, 0.0122], F) * (1 + 0.50 * grain + 0.28 * n1 + 0.15 * n3)[:, None], 0.62 + 0.10 * n2)
    A.lay(q * sm(0.25, 0.75, grain + 0.5 * n1) * 0.55, np.array([0.058, 0.037, 0.020], F) * (1 + 0.2 * n3)[:, None], 0.56)
    A.lay(knot * 0.9, (0.010, 0.0075, 0.006), 0.40)
    A.lay(en * 1.0, np.array([0.030, 0.0215, 0.0145], F) * (1 + 0.35 * rings + 0.4 * n2)[:, None], 0.80)
    # checks: long splits that run with the grain
    cr = fbm(np.stack([u * 0.018, l[:, 1] + 90 * l[:, 2] + 9 * n1, 0 * u], 1), 21, 9, 3, 0.5)
    chk = q * sm(0.040, 0.012, np.abs(cr)) * sm(0.0, 0.35, fbm(A.p * V3(0.4, 1, 1).astype(F), 380, 10, 3))
    A.lay(chk * 0.95, (0.004, 0.0032, 0.0026), 0.95)
    rad = np.abs(((np.degrees(np.arctan2(l[:, 1] + 210, l[:, 0] - 30)) + 7 * n2) % 17.0) - 8.5)
    split = en * sm(0.55, 0.15, rad) * sm(-0.1, 0.4, n1 + 0.5 * n2)
    A.lay(split * 0.9, (0.004, 0.0032, 0.0026), 0.95)
    A.h += q * (0.75 * grain + 0.12 * n3 + 0.4 * n2) + en * (0.45 * rings + 1.4 * n2) - 4.5 * chk - 4.0 * split - 0.8 * knot
    ne = A.of(E)
    rot_ = ne * np.where(en, 1.0, sm(420, 760, l[:, 0] + 60 * n2)) * 1.0
    A.lay(rot_ * 0.65, np.array([0.050, 0.029, 0.016], F) * (1 + 0.5 * n2 + 0.3 * n3)[:, None], 0.95)       # brown and soft, broken into little cubes
    c1, c2, _ = G.cells(np.stack([l[:, 0] * 0.8, l[:, 1], l[:, 2] * 50], 1), 26.0, 14)
    cube = rot_ * sm(0.10, 0.02, c2 - c1)
    A.lay(cube * 0.9, (0.006, 0.0045, 0.0035), 0.95)
    A.h -= 3.5 * cube
    # the figures, on the side that looks at the free part (y -, island 0 or 2 is found by where it looks)
    on = A.of(B) & q & (A.n[:, 1] < -0.80)
    x, z = A.p[:, 0], A.p[:, 2] - BEAM_AT[2]
    ix, iy = (x + 320) * px, (130 - z) * px
    g = on & (ix > 1) & (iy > 1) & (ix < dep.shape[1] - 2) & (iy < dep.shape[0] - 2)
    v = np.zeros(A.k, F)
    v[g] = ndimage.map_coordinates(dep, [iy[g], ix[g]], order=1)
    A.h -= v
    A.lay(sm(0.2, 1.6, v) * 0.55, np.array([0.060, 0.041, 0.025], F) * (1 + 0.3 * grain)[:, None], 0.70)    # what the chisel opened stayed a little lighter
    A.lay(sm(6.0, 10.5, v) * 0.75, (0.006, 0.005, 0.004), 0.9)
    A.ao = A.ao * (1 - 0.55 * sm(1.0, 9.0, v))
    mud = sm(0.05, 0.55, n1 + 0.6 * n2 + 0.8 * (0.55 - A.ao)) * (1 - 0.8 * sm(420, 300, np.abs(x)) * on)
    A.lay(mud * 0.75, np.array([0.066, 0.049, 0.031], F) * (1 + 0.25 * n3 + 0.2 * n2)[:, None], 0.88)
    A.lay(sm(0.6, 0.2, A.ao) * 0.6, (0.010, 0.008, 0.006), 0.95)
    wet = sm(-0.1, 0.5, fbm(A.p, 330, 12, 3)) * (1 - 0.7 * mud) * (1 - rot_)
    A.r += (0.34 + 0.1 * n2 - A.r) * wet * 0.6
    # timber that has lain wet since 1891 is nearly black. A lamp beside the eye shows more of its sheen than of its colour: the material takes the
    # reflection from the occlusion, so that comes down as well; what the chisel opened stays a little lighter than the face
    cut = sm(0.2, 1.2, v)
    A.c *= np.array([0.37, 0.41, 0.48], F)
    A.lay(cut * 0.85, np.array([0.042, 0.034, 0.025], F) * (1 + 0.3 * grain)[:, None], 0.74)
    A.lay(sm(6.0, 10.5, v) * 0.4, (0.006, 0.005, 0.004), 0.75)
    A.r = np.clip(0.70 + 0.35 * (A.r - 0.62), 0.56, 0.76)
    A.ao = A.ao * (0.36 + 0.30 * cut)
    save(A, "Beam")
    V = A.P.reshape(-1, 3)
    ob = np.array([m.isl[i]["obj"] == B for i in A.isl])
    for o, q in ((B, ob), (E, ~ob)):
        write(o, [dict(V=A.P[q].reshape(-1, 3), T=np.arange(3 * q.sum()).reshape(-1, 3), N=A.N[q], uv=[A.uv[q]], mat="Beam")])
    mudskin(V, A, ob)


def mudskin(V, A, ob):
    """The dried mud over the figures: a skin that thins out to nothing at its edge, cracked like a pond's floor."""
    from scipy.interpolate import LinearNDInterpolator
    P = A.P[ob].reshape(-1, 3)
    k = (A.N[ob].reshape(-1, 3)[:, 1] < -0.6) & (np.abs(P[:, 0]) < 700)
    face_ = LinearNDInterpolator(P[k][:, [0, 2]], P[k][:, 1])
    m = G.Mesh()
    nx, nz = 150, 62
    X, Z = np.meshgrid(np.linspace(-405, 405, nx), np.linspace(-152, 158, nz), indexing="ij")
    Q = np.stack([X, 0 * X, Z], -1).reshape(-1, 3)
    e = np.maximum(np.abs(X) / 395, np.abs(Z - 3) / 150)
    q = 1 - sm(0.62, 0.98, e + 0.16 * fbm(Q, 150, 21, 4, 0.6).reshape(X.shape))
    Y = face_(np.stack([X, Z + BEAM_AT[2]], -1).reshape(-1, 2)).reshape(X.shape)
    Y = np.where(np.isnan(Y), np.nanmean(Y), Y)
    th = -2.5 + q * (12 + 5 * fbm(Q, 130, 22, 4).reshape(X.shape) + 2 * fbm(Q, 26, 23, 3).reshape(X.shape))
    P = np.stack([X, Y - th, Z + BEAM_AT[2]], -1)
    keep = q > 0.015
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(nz - 1), indexing="ij")
    a, b, c, d = (i * nz + j).ravel(), ((i + 1) * nz + j).ravel(), ((i + 1) * nz + j + 1).ravel(), (i * nz + j + 1).ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    T = T[keep.ravel()[T].any(1)]
    m.add("mud", P.reshape(-1, 3), T, np.stack([X, Z], -1).reshape(-1, 2), np.stack([X, Z, q], -1).reshape(-1, 3), obj="mud", smooth=70)
    M = G.Atlas(m, 2048, 1024, far=30.0, rays=16, name="Mud")
    p, l = M.p, M.l
    n1, n2, n3 = fbm(p, 160, 31, 4), fbm(p, 24, 32, 4), fbm(p, 4, 33, 4)
    w = p + 8 * np.stack([fbm(p, 30, 34, 3), 0 * n1, fbm(p, 30, 35, 3)], 1)
    f1, f2, cid = G.cells(w * V3(1, 0, 1).astype(F), 52.0, 36)
    g1, g2, _ = G.cells(w * V3(1, 0, 1).astype(F), 19.0, 37)
    wide = 0.030 + 0.030 * sm(-0.3, 0.5, n1 + 0.6 * n2)                # a few gape, most have only just opened
    crack = np.maximum(sm(1.0, 0.3, (f2 - f1) / wide) * sm(-0.55, -0.15, fbm(p, 90, 38, 4)), 0.5 * sm(0.045, 0.01, g2 - g1) * sm(-0.1, 0.35, n1))
    M.lay(np.ones(M.k), np.array([0.070, 0.051, 0.033], F) * (1 + 0.34 * n1 + 0.22 * n2 + 0.14 * n3 + 0.16 * ((cid % 1.0) - 0.5))[:, None], 0.93)
    M.lay(sm(0.35, 0.05, l[:, 2]) * 0.6, (0.040, 0.030, 0.020), 0.9)
    M.lay(sm(0.1, 0.6, n1 + 0.4 * n2) * 0.35, (0.105, 0.082, 0.056), 0.96)
    M.lay(sm(0.40, 0.75, fbm(p * V3(1, 1, 0.35).astype(F), 120, 39, 4)) * 0.45, (0.030, 0.023, 0.016), 0.82)      # water has run over it
    M.lay(crack * 0.95, (0.012, 0.009, 0.006), 0.95)
    M.h += 0.8 * n2 + 0.35 * n3 - 3.2 * crack + 1.4 * sm(0.0, 0.25, f2 - f1)
    save(M, "Mud")
    write("SM_Under23_BeamMud", [dict(V=M.P.reshape(-1, 3), T=np.arange(3 * len(M.P)).reshape(-1, 3), N=M.N, uv=[M.uv], mat="Mud")])


# ------------------------------------------------------------------ 5. the void under the road
# How the crack lies in the level (TD_PART=street logs it), and how the cave is turned: from the one frame into the other.
CRACK, STREET_YAW, DROP = (-0.934682, 24.035924, -4.402055), -54.0, 18.0          # pitch, yaw, roll; degrees; metres from the road down to the boardwalk


def from_crack(P):
    """Places in the crack's frame (mm, Blender's y) as places in the cave's (m, Blender's y)."""
    p, y, r = (math.radians(v) for v in CRACK)
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    R = np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]])      # Unreal's axes, one a row
    w = (np.asarray(P, float) * [1, -1, 1] / 1000) @ R
    c, s = math.cos(math.radians(STREET_YAW)), math.sin(math.radians(STREET_YAW))
    return np.stack([w[..., 0] * c + w[..., 1] * s, -(-w[..., 0] * s + w[..., 1] * c), w[..., 2] + DROP], -1)


def cave():
    """Metres here, x along the street, y the other way round than in Unreal: the fronts stand at y = +1.7, the mud goes to y = -7."""
    HOLE = from_crack([0.0, 0.0, -4800.0])
    print("   the shaft's lower end stands at %s in the cave" % HOLE.round(2))
    f = lambda Q, cell, seed, o=4, g=0.5: fbm(Q, cell, seed, o, g)      # noqa: E731

    def mud(x, y):
        """The old street: tracks of carts, where they stood, and where people crossed."""
        Q = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
        q = lambda *k: f(Q, *k).reshape(x.shape)      # noqa: E731
        z = -0.45 + 0.055 * q(2.4, 1) + 0.045 * q(0.6, 2)
        for i, y0 in enumerate((-2.55, -3.95, -4.55, -5.9)):
            w = 0.42 * f(Q * V3(1, 0.1, 0).astype(F), 6.5, 30 + i, 3).reshape(x.shape) + 0.07 * q(0.9, 40 + i)
            d = np.abs(y - y0 - w)
            deep = np.clip(0.55 + 1.3 * f(Q * V3(1, 0.15, 0).astype(F), 2.6, 50 + i, 3).reshape(x.shape), 0.05, 1.4)
            z += deep * (-0.085 * sm(0.19, 0.06, d) + 0.05 * sm(0.40, 0.22, d) * sm(0.12, 0.22, d))
        return np.where(np.abs(y) < 1.35, np.minimum(z, -0.34), z)

    def floor(x, y):
        Q = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
        b = 0.8 * f(Q, 5.0, 4, 3).reshape(x.shape)
        a = np.clip(-7.0 - y + 0.8 * b, 0, None)
        e = np.clip(np.abs(x) - 16.8 + 1.2 * b, 0, None)
        up = np.hypot(a * 1.12, e * 1.02)
        return mud(x, y) + up ** 1.12

    # the shaft's own underside, as it hangs in here: the roof takes over from it
    import bpy
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, "SM_Under23_Shaft.fbx"))
    o = [o for o in bpy.data.objects if o.type == "MESH"][0]
    k = [i for i, m in enumerate(o.data.materials) if m.name.startswith("Ground")][0]
    i = np.unique([v for t in o.data.polygons if t.material_index == k for v in t.vertices])
    M = np.array(o.matrix_world)
    U = from_crack((np.array([v.co for v in o.data.vertices])[i] @ M[:3, :3].T + M[:3, 3]) * 1000)
    g_ = np.stack(np.meshgrid(np.arange(-6, 6.01, 0.1), np.arange(-6, 6.01, 0.1), indexing="ij"), -1).reshape(-1, 2) + HOLE[:2]
    hang = LinearNDInterpolator(U[:, :2], U[:, 2])(g_)
    d, j = cKDTree(U[:, :2]).query(g_)
    hang = np.where((d > 0.25) | np.isnan(hang), U[j, 2], hang).reshape(121, 121)

    def under(x, y):
        return ndimage.map_coordinates(hang, [np.clip((x - HOLE[0] + 6) * 10, 0, 120), np.clip((y - HOLE[1] + 6) * 10, 0, 120)], order=1)

    def inside(Q):
        x, y, z = Q[:, 0], Q[:, 1], Q[:, 2]
        c1, c2, cid = G.cells(Q * V3(1, 1, 1.25).astype(F), 0.95, 8)
        c3, _, _ = G.cells(Q, 0.42, 9)
        block = 0.24 * (sm(0.62, 0.22, c1) - 0.5) * (0.3 + (cid % 1.0)) + 0.09 * (sm(0.6, 0.2, c3) - 0.5)      # lumps that stick out of the fill
        n = 0.46 * f(Q, 3.6, 5) + 0.24 * f(Q, 1.1, 6, 4) + 0.08 * f(Q, 0.36, 7, 3) + block
        fl = floor(x, y)
        lo = z - fl - (0.62 * n + 0.5 * block + 0.22 * f(Q, 1.7, 10, 3)) * sm(0.10, 1.0, fl + 0.45)
        k = np.abs(x)
        roof = np.interp(k, [0, 6, 12, 18, 23.5], [10.4, 9.8, 9.0, 8.2, 7.0]) - 0.012 * (y + 3.0) ** 2 * (y < -3.0) - 0.45 * np.clip(-9.0 - y, 0, None)
        back = 2.95 + 0.42 * n - 0.9 * sm(6.9, 8.4, z) * sm(3.6, 6.5, k)      # behind the fronts; over them the fill comes forward
        hall = np.minimum(np.minimum((roof - z) * 0.9 + n, back - y), 23.2 - k + n)
        # it has come down highest where he comes in: over the fronts the fill leans back, and the roof meets the shaft's underside
        u, v = x - HOLE[0], y - HOLE[1]
        r = np.hypot(u, v)
        w = r + 0.42 * f(Q * V3(1, 1, 0).astype(F), 2.2, 60, 3)
        lid = under(x, y) + np.interp(w, [0, 2.9, 4.1, 4.6, 12], [0.36, 0.30, -0.15, -0.40, -9.6]) + 0.10 * f(Q * V3(1, 1, 0).astype(F), 0.7, 61, 3) * sm(2.6, 3.2, r)
        back2 = 2.95 + 1.45 * sm(7.4, 9.6, z) * sm(6.4, 4.0, np.abs(u)) + 0.42 * n * sm(12.9, 11.5, z)
        dome = np.minimum(np.minimum((lid - z) * 0.8 + n * sm(3.4, 5.0, r), back2 - y), 8.0 - np.abs(u) + n)
        top = -G.smin(-hall, -dome, 0.35)
        return np.minimum(top, lo)
    step = 0.165
    ax = [np.arange(a, b, step) for a, b in ((-24.2, 24.3), (-13.2, 5.9), (-1.3, 15.2))]
    from skimage import measure
    g = np.empty([len(a) for a in ax], F)
    for i in range(0, len(ax[0]), 40):
        X = np.stack(np.meshgrid(ax[0][i:i + 40], ax[1], ax[2], indexing="ij"), -1).astype(F)
        g[i:i + 40] = inside(X.reshape(-1, 3)).reshape(X.shape[:3])
    for a in range(3):
        for e in (0, -1):
            q = [slice(None)] * 3
            q[a] = e
            g[tuple(q)] = np.minimum(g[tuple(q)], -0.01)
    X, Y, Z = np.meshgrid(np.arange(-19, 19.1, 0.5), [1.75, 2.1, 2.35], np.arange(-0.2, 6.5, 0.4), indexing="ij")
    k = inside(np.stack([X, Y, Z], -1).reshape(-1, 3).astype(F))
    print("   room for the fronts: %d of %d places free, the tightest %.2f m; those in the fill at |x| >= %.1f" % ((k > 0).sum(), len(k), k.min(), np.abs(X.ravel()[k <= 0]).min() if (k <= 0).any() else 99))
    V, T, _, _ = measure.marching_cubes(g, 0.0)
    V = V * step + [a[0] for a in ax]
    P = V[T]
    m = P.mean(1)
    nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    e = inside((m + 0.05 * unit(nn)).astype(F)) - inside((m - 0.05 * unit(nn)).astype(F))
    if (e > 0).mean() < 0.5:
        T = T[:, ::-1]                                               # its faces look into the void
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("c")
    me.from_pydata(V.tolist(), [], T.tolist())
    ob = bpy.data.objects.new("c", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, 118000 / len(T))
    bpy.ops.object.modifier_apply(modifier="d")
    me = ob.data
    me.calc_loop_triangles()
    V = np.array([v.co for v in me.vertices])
    T = np.array([t.vertices for t in me.loop_triangles])
    # the opening in its roof: what stands over the shaft's own underside is taken out
    c = V[T].mean(1)
    r = np.hypot(c[:, 0] - HOLE[0], c[:, 1] - HOLE[1])
    T = T[~((r < 4.0) & (c[:, 2] > under(c[:, 0], c[:, 1]) + 0.12))]
    used, inv = np.unique(T, return_inverse=True)
    V, T = V[used], inv.reshape(-1, 3)
    n1, n2 = f(V, 2.6, 21), f(V, 0.7, 22)
    N = corner(V, T, 70)
    up = np.zeros(len(V))
    np.maximum.at(up, T.ravel(), N.reshape(-1, 3)[:, 2])
    x, y, z = V.T
    fl = floor(x, y)
    low = sm(0.30, 0.05, z - fl) * sm(0.9, 0.1, fl + 0.45)           # the mud
    kind = np.clip(1.0 + sm(-0.1, 0.5, n1 + 0.10 * (4.0 - z)) * 0.9, 1, 2)
    kind = kind * (1 - low) + 2.0 * low
    line = sm(1.15, 0.75, z + 0.18 * n1)                             # how high it once stood in here
    wet = np.clip(0.95 * low + (1 - low) * (0.30 + 0.45 * sm(0.0, 0.6, n1 + 0.5 * n2) + 0.3 * line), 0, 1)
    k = g[tuple(np.clip(((V + 0.0 - [a[0] for a in ax]) / step).round().astype(int), 0, np.array(g.shape) - 1).T)]
    col = np.stack([np.clip(0.62 + 0.42 * n2 + 0.25 * n1, 0.05, 1), wet, 0.35 * sm(0.1, 0.7, f(V, 1.8, 24)) * (1 - low), np.clip(0.55 * line * (1 - low) + 0.35 * low * sm(0, 0.6, n2) + 0.25 * sm(0.25, 0.7, f(V, 3.0, 25)), 0, 1)], -1)
    del k
    uv0 = np.stack([x + 0.7 * y, -z], -1)
    uv1 = np.stack([kind, np.full(len(V), 0.37)], -1)
    uv2 = np.stack([0 * x, np.full(len(V), 0.35)], -1)
    # straight down through the opening there is nothing but the floor
    P = V[T] - [HOLE[0], HOLE[1], 0]
    a, b, c_ = P[:, 0, :2], P[:, 1, :2], P[:, 2, :2]
    s_ = lambda p, q: p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]      # noqa: E731
    hit = (np.sign(s_(a, b)) == np.sign(s_(b, c_))) & (np.sign(s_(b, c_)) == np.sign(s_(c_, a)))
    print("   straight down through it: %s m" % np.sort(P[hit][:, :, 2].mean(1)).round(2))
    write("SM_Under23_Cave", [dict(V=V * 1000, T=T, N=N, uv=[uv0[T], uv1[T], uv2[T]], col=col, mat="Ground")])


if __name__ == "__main__":
    import time
    for w in sys.argv[1:] or ["Rim", "Shaft", "Beam", "Cave"]:
        t0 = time.time()
        {"Rim": rim, "Shaft": shaft, "Beam": beam, "Cave": cave}[w]()
        print("%s done in %.0f s" % (w, time.time() - t0), flush=True)
