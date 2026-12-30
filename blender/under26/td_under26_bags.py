"""THE DROP - mission 2.6: the water's flat grid, the iron ladder to the valve loft, and the two tackle bags. td_under26_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math
import os

import numpy as np

import td_below22_kit as K
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells
from td_under24_paper import read
from td_under25_left import pen

rng = np.random.default_rng
TAU = math.tau
MUD = np.array([0.060, 0.044, 0.029], F)                             # what stands in the pump house: brown silt
RUST = np.array([0.075, 0.036, 0.018], F)
LIME = np.array([0.350, 0.330, 0.285], F)


# ------------------------------------------------------------------ the water
def water():
    """x -29 to 13.6 m, y -3.6 to 5.0 m of the mission's frame, squares of 20 cm, its UVs the metres of that frame."""
    bpy = G.bpy_()
    x, y = np.linspace(-29.0, 13.6, 214), np.linspace(-3.6, 5.0, 44)
    X, Y = np.meshgrid(x, y, indexing="ij")
    n = len(y)
    i, j = np.meshgrid(np.arange(len(x) - 1), np.arange(n - 1), indexing="ij")
    i, j = i.ravel(), j.ravel()
    a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
    me = bpy.data.meshes.new("SM_Under26_Water")
    me.from_pydata(np.stack([X, -Y, 0 * X], -1).reshape(-1, 3).tolist(), [], np.stack([a, b, c, d], 1).tolist())
    uv = np.stack([X, 1.0 - Y], -1).reshape(-1, 2)                   # the engine turns v round
    k = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", k)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[k].astype(F).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.materials.append(bpy.data.materials.new("Water"))
    ob = bpy.data.objects.new("SM_Under26_Water", me)
    bpy.context.scene.collection.objects.link(ob)
    up = np.mean([p.normal.z for p in me.polygons])
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(K.OUT, "SM_Under26_Water.fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    print("SM_Under26_Water: %d squares, looks up %.2f" % (len(me.polygons), up), flush=True)
    bpy.data.objects.remove(ob)


# ------------------------------------------------------------------ rust
def rusty(A, m, seed=1, scale=1.0, wet=0.5, old=None):
    """Iron that has stood in wet air for a hundred years: dark scale, blisters, where they broke off the brown under it. old: what is left of its paint, and how much of it."""
    p = A.p
    n1, n2, n3 = fbm(p, 210 * scale, seed, 4), fbm(p, 34 * scale, seed + 1, 5, 0.55), fbm(p, 5.5 * scale, seed + 2, 4, 0.6)
    A.lay(m * 1.0, np.array([0.036, 0.024, 0.017], F) * (1 + 0.25 * n2 + 0.20 * n3)[:, None], 0.74 + 0.06 * n3, 0.0)
    s = sm(-0.05, 0.22, n2 + 0.35 * n3 + 0.25 * n1)
    A.lay(m * s * 0.85, RUST * (1 + 0.35 * n3 + 0.25 * n1)[:, None], 0.86)
    A.lay(m * sm(0.24, 0.50, n2 + 0.40 * n3) * 0.50, np.array([0.125, 0.058, 0.025], F) * (1 + 0.3 * n3)[:, None], 0.90)
    c = cells(p + 2.2 * np.stack([n3, n2, n3], 1), 11.0 * scale, seed + 3)
    b = np.mod(c[2] * 9.13, 1) < 0.34                                # blisters, some of them open
    A.h += m * (0.55 * n3 + 0.9 * s * (0.5 + n3) + 0.9 * b * sm(0.42, 0.10, c[0]))
    open_ = b & (np.mod(c[2] * 5.71, 1) < 0.45)
    A.lay(m * open_ * sm(0.34, 0.26, c[0] + 0.05 * n3) * 0.8, (0.022, 0.014, 0.010), 0.8)
    A.h -= m * open_ * sm(0.34, 0.24, c[0] + 0.05 * n3) * 1.3
    if old is not None:
        col, left = old
        keep = m * sm(0.06, -0.06, n2 + 0.55 * n3 + 0.45 * n1 - left)
        A.lay(keep, np.asarray(col, F) * (1 + 0.10 * n1 + 0.08 * n3)[:, None], 0.62)
        A.h += keep * 0.35
        A.lay(m * np.exp(-((n2 + 0.55 * n3 + 0.45 * n1 - left - 0.02) / 0.035) ** 2) * 0.6, (0.110, 0.055, 0.024), 0.85)
    A.lay(m * sm(0.66, 0.25, A.ao + 0.1 * n2) * 0.7, (0.020, 0.015, 0.011), 0.85)
    A.lay(m * np.clip(0.25 + 0.6 * n1, 0, 1) * wet * 0.5, (0.018, 0.013, 0.010), 0.55)
    return n1, n2, n3


def rivet(m, o, part, at, out, r=9.0, dens=1.0, n=12):
    """A round head; out: the way it looks."""
    z = unit(out)
    x = unit(np.cross([0.31, 0.2, 0.93], z))
    M = np.stack([x, np.cross(z, x), z], 1)
    m.lathe(part, [(r, 0), (r * 0.96, r * 0.22), (r * 0.74, r * 0.52), (r * 0.40, r * 0.70), (0.01, r * 0.76)], n, M, at, obj=o, dens=dens)


# ------------------------------------------------------------------ the ladder
RUNGS = [320.0 + 280.0 * i for i in range(17) if 320.0 + 280.0 * i < 4870]
GONE = 2000.0


def stile(sx, z):
    """Where a stile stands at a height. The right one has been hit: it bows towards the wall and in."""
    z = np.asarray(z, float)
    k = np.exp(-((z - 3080) / 330) ** 2) * (sx > 0)
    s = 3.0 * np.sin(z / 900.0 + sx) + 1.5 * np.sin(z / 310.0 + 2 * sx)
    return np.stack([sx * 204 + s - 21 * k, 2.0 * np.sin(z / 700.0 - sx) - 44 * k, z], -1)


def ladder(m, o="SM_Under26_Ladder"):
    """Its foot is at z 100; the wall behind it is at y = -120 here."""
    r = rng(2)
    for sx in (-1, 1):
        z = np.unique(np.concatenate([np.linspace(100, 4900, 40), np.linspace(2650, 3500, 18)]))
        c = stile(sx, z)
        t = unit(np.gradient(c, axis=0))
        w = unit(np.cross(t, [1.0, 0, 0]))
        u = np.cross(w, t)
        bar, deep = 6.0, 25.0
        ring = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        for q in range(4):
            (a0, b0), (a1, b1) = ring[q], ring[q + 1]
            k = np.linspace(0, 1, 5 if a0 == a1 else 3)
            A_, B_ = (a0 + (a1 - a0) * k) * bar, (b0 + (b1 - b0) * k) * deep
            P = c[:, None] + u[:, None] * A_[None, :, None] + w[:, None] * B_[None, :, None]
            s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(A_), np.diff(B_)))])
            n_ = np.cross(P[5, 0] - P[4, 0], P[4, 1] - P[4, 0])
            fl = np.dot(n_, P[4].mean(0) - c[4]) < 0
            m.grid("bar", P, np.stack([np.repeat(z[:, None], len(k), 1), np.repeat(s[None], len(z), 0)], -1), None, flip=fl, obj=o, dens=1.0, smooth=50)
        for e, sg in ((0, -1), (-1, 1)):
            P = np.array([c[e] + u[e] * a * bar + w[e] * b * deep for a, b in ring[:4]])
            T = np.array([[0, 1, 2], [0, 2, 3]])
            if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), t[e]) * sg < 0:
                T = T[:, ::-1]
            m.add("bar", P, T, np.array([[-bar, -deep], [bar, -deep], [bar, deep], [-bar, deep]]), None, obj=o, dens=0.8)
    for h in RUNGS:
        a, b = stile(-1, h), stile(1, h)
        if abs(h - GONE) < 1:                                        # one is gone: a stub on one side, a hole's burr on the other
            m.tube("rung", [a, a + [12, 0, 0], a + [23, 0.6, -2.0], a + [31, 1.0, -4.5]], [10, 10, 9.0, 4.0], 12, obj=o, dens=1.2)
        else:
            sag = r.uniform(0, 3.5)
            k = np.linspace(0, 1, 13)
            P = a + (b - a) * k[:, None] + np.stack([0 * k, 0 * k, -sag * np.sin(math.pi * k)], 1)
            wear = 1.6 * np.exp(-((k - 0.5) / 0.22) ** 2)
            m.tube("rung", P, 10.0 - wear, 14, caps=False, obj=o, dens=1.25)
            rivet(m, o, "bar", b + [6, 0, 0], (1, 0, 0), 14, 1.0)
        rivet(m, o, "bar", a - [6, 0, 0], (-1, 0, 0), 14, 1.0)
    for z in (640.0, 4210.0):                                        # four pins hold it
        for sx in (-1, 1):
            c = stile(sx, z) + V3(sx * 11.5, 0, 0)
            m.box("bar", (0, 0, 0), (11, 214, 44), 1.6, rot((1, 0, 0), r.normal(0, 1.5)), at=c + V3(0, -78, 0), obj=o, dens=1.0, n=(1, 4, 1))
            for dy in (-1, 1):
                rivet(m, o, "bar", c + V3(sx * 5.5, dy * 11, 0), (sx, 0, 0), 9.5, 1.0)
            y0 = -112 + r.uniform(-4, 4)                              # an eye in the pin's shank, with an iron wedge driven through
            m.box("bar", (0, 0, 0), (30, 13, 74), 2.0, rot((0, 1, 0), r.uniform(-7, 7)), at=c + V3(sx * 4, y0, 8), obj=o, dens=0.9)


def paint_ladder(A):
    p, q = A.p, A.on
    A.lay(np.ones(A.k), (0.03, 0.022, 0.016), 0.8)
    n1, n2, n3 = rusty(A, np.ones(A.k), 3, 0.9)
    z = p[:, 2]
    # hands and boots have kept the middle of the rungs smooth once; there the rust is thin and dark
    g = q("rung")
    mid = g * np.exp(-(p[:, 0] / 95) ** 2)
    A.lay(mid * np.clip(0.75 + 0.6 * n2, 0, 1) * 0.75, np.array([0.050, 0.038, 0.030], F) * (1 + 0.2 * n3)[:, None], 0.56, 0.25)
    A.h *= 1 - 0.6 * mid
    # limewash that was slapped on together with the wall, and what a hundred winters have left on the lowest half metre
    f = sm(0.18, 0.40, fbm(p, 60, 7, 5, 0.6)) * sm(4300, 4000, z)
    A.lay(f * np.clip(0.75 + 0.5 * n3, 0, 1) * 0.65, LIME * (0.9 + 0.12 * n3)[:, None], 0.92)
    A.h += f * 0.4
    for at, how, w in ((455, 0.55, 16.0), (505, 0.45, 9.0), (548, 0.40, 6.0), (1350, 0.30, 8.0)):
        A.lay(np.exp(-((z - at - 14 * n1 - 6 * n2) / w) ** 2) * how, (0.150, 0.105, 0.062), 0.88)
    A.lay(sm(540, 420, z + 20 * n1) * np.clip(0.35 + 0.5 * n2, 0, 1) * 0.7, MUD * 1.3, 0.85)
    A.r = np.clip(A.r, 0.42, 1)


# ------------------------------------------------------------------ the bags
def tackle(m, o, kind, seed):
    """65 cm high and 28 wide, full, slumped. kind 0: the camp, 1: the rope. Its front looks to -y."""
    n = 72
    a = np.linspace(0, TAU, n + 1)
    side, lid_ = np.linspace(0, 1, 46), np.linspace(0, 1, 13)[1:]
    t = np.concatenate([side, 1 + lid_])
    A_, T = np.meshgrid(a, t, indexing="ij")
    up = np.minimum(T, 1)
    over = np.clip(T - 1, 0, 1)
    high = 620.0
    r0 = 137 + 11 * np.exp(-(up / 0.22) ** 2) * sm(0, 0.05, up) - 7 * np.exp(-((up - 0.62) / 0.16) ** 2) - 13 * sm(0.80, 1.0, up)
    r_ = np.where(T <= 1, r0, 124 * (1 - over) ** 0.85 + 15)
    z = high * up + np.where(T > 1, 30 * np.sin(over * math.pi * 0.62) - 6 * over, 0)
    X, Y = r_ * np.cos(A_), r_ * np.sin(A_)
    Q = np.stack([X, Y, z], -1).reshape(-1, 3)
    sh = T.shape
    body = sm(0.0, 0.07, up) * (1 - 0.75 * sm(0.80, 0.93, up))
    if kind == 0:                                                    # a stove, a battery, foil: corners press out
        lump = 13 * fbm(Q, 165, seed, 2).reshape(sh) + 7 * np.abs(fbm(Q, 95, seed + 1, 2)).reshape(sh)
    else:                                                            # sixty metres of rope, stuffed in
        c = cells(Q, 62.0, seed)
        lump = 8 * fbm(Q, 190, seed, 2).reshape(sh) + 7.5 * sm(0.75, 0.0, c[0]).reshape(sh) - 3
    tuck = (1 - np.abs(fbm(Q * np.array([0.5, 0.5, 1.0]), 74, seed + 2, 3))).reshape(sh) ** 6
    sag = -9 * tuck * np.exp(-((up - 0.22) / 0.16) ** 2) - 6 * tuck * np.exp(-((up - 0.60) / 0.12) ** 2)
    pleat = np.sin(A_ * 14 + 1.6 * np.sin(3 * A_ + seed)) * (3.5 * sm(0.88, 1.0, up) + 5.0 * np.sin(np.clip(over, 0, 1) * math.pi) ** 0.7)
    N = np.stack([np.cos(A_), np.sin(A_), 0 * A_], -1)
    P = np.stack([X, Y, z], -1) + N * ((lump * body + sag) * (T <= 1) + pleat * (T <= 1))[..., None]
    P[..., 2] += pleat * (T > 1)
    lean = np.array([0.055, 0.03]) if kind == 0 else np.array([-0.075, 0.02])
    P[..., 0] += lean[0] * P[..., 2] * up + (10 if kind else -8) * np.sin(up * 4)
    P[..., 1] += lean[1] * P[..., 2] * up
    P[..., 2] = np.maximum(P[..., 2] * (1 - 0.03 * np.cos(A_ - seed) * up), 0.4)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 22], axis=0), axis=1))])
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[5], axis=0), axis=1))])
    UV = np.stack(np.meshgrid(s, v, indexing="ij"), -1)
    L = np.stack([A_ * 140, np.where(T <= 1, high * up, high + 125 * over), 0 * T + kind], -1)
    k = len(side)
    for i in range(4):
        q = slice(i * n // 4, (i + 1) * n // 4 + 1)
        m.grid("skin", P[q, :k], UV[q, :k], L[q, :k], obj=o, dens=1.0, smooth=70)
    rad = (r_[0, k - 1:] - 12)
    m.grid("skin", P[:, k - 1:], np.stack([rad[None] * np.cos(A_[:, k - 1:]), rad[None] * np.sin(A_[:, k - 1:])], -1), L[:, k - 1:], obj=o, dens=1.0, smooth=70)
    ring = P[:-1, 0]
    m.add("skin", np.concatenate([ring, [ring.mean(0)]]), np.stack([(np.arange(n) + 1) % n, np.arange(n), np.full(n, n)], 1), np.concatenate([ring[:, :2], [ring[:, :2].mean(0)]]) * [-1, 1], None, obj=o, dens=0.25)
    hole = P[:-1, -1].mean(0)
    m.lathe("dark", [(15, -4), (12, -9), (0.01, -10)][::-1], 16, np.eye(3), hole, obj=o, dens=0.6)
    at = lambda ang, tt: P[int(round((ang % TAU) / TAU * n)) % n, int(np.argmin(np.abs(t - tt)))]                                    # noqa: E731
    r = rng(seed)
    # the cord that draws it shut, a cord lock on it
    q = np.linspace(0, TAU, 40)
    m.tube("cord", np.stack([hole[0] + 21 * np.cos(q), hole[1] + 21 * np.sin(q), hole[2] + 4 + 2.0 * np.sin(5 * q)], 1), 2.4, 7, caps=False, obj=o, dens=1.0)
    e = np.array([[16, -12, 4], [40, -34, 12], [74, -52, 6], [92, -84, -8], [78, -108, -26], [84, -126, -64]], float)
    m.tube("cord", spline(e, 26) + hole, 2.4, 7, obj=o, dens=1.0)
    m.box("dark", hole + V3(40, -34, 13), (17, 13, 24), 3, rot((0, 1, 0), 70), seg=2, at=hole + V3(40, -34, 13), obj=o, dens=1.2)
    # the haul loop: out of the seam at the back, over the top, lying as it fell
    b0, b1 = at(math.pi * 0.5 - 0.35, 0.97), at(math.pi * 0.5 + 0.35, 0.97)
    path = spline(np.array([b0 + [0, 3, -40], b0 + [0, 4, 6], b0 + [-6, -8, 74], (b0 + b1) / 2 + [8, -52, 126], b1 + [10, -8, 78], b1 + [0, 4, 6], b1 + [0, 3, -40]]), 44)
    strap(m, o, "web", path, unit(np.stack([0 * path[:, 0] + 0.25, np.full(len(path), 0.9), 0.35 * np.sin(np.linspace(0, math.pi, len(path)))], 1)), 26.0, 3.0, 1.1)
    # two shoulder straps on its back
    for sx in (-1, 1):
        lo, hi = at(math.pi * 0.5 + sx * 0.50, 0.10), at(math.pi * 0.5 + sx * 0.30, 0.90)
        k = np.linspace(0, 1, 30)
        out = 30 * np.sin(math.pi * k) ** 0.7 + 12 * np.sin(2 * math.pi * k + sx)
        path = lo + (hi - lo) * k[:, None] + np.stack([sx * 14 * np.sin(math.pi * k), out + 5, 0 * k], 1)
        strap(m, o, "web", path, V3(1, 0, 0.0), 44.0, 3.2, 0.9)
        m.box("dark", (0, 0, 0), (52, 7, 30), 2.5, at=path[6] + V3(0, 3, 0), obj=o, dens=1.1)
    for ang in (-1.57, -0.5, 1.0, 2.2, 3.6):                         # eyes in its foot, for the water to run out
        c = at(ang, 0.045)
        d = V3(math.cos(ang), math.sin(ang), 0)
        M = np.stack([unit(np.cross([0, 0, 1.0], d)), V3(0, 0, 1), d], 1)
        m.lathe("eye", [(10.5, 0), (10.2, 1.6), (8.4, 2.6), (6.4, 1.8), (6.0, 0.2)], 20, M, c + d * 0.4, obj=o, dens=1.4)
        m.lathe("dark", [(6.2, 0.4), (0.01, 0.4)], 14, M, c + d * 0.4, obj=o, dens=0.6)
    del r


def paint_bags(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 170, 21, 4), fbm(p, 32, 22, 5), fbm(p, 4.5, 23, 4)
    camp, up, z = A.of("SM_Under26_BagCamp"), A.n[:, 2], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.026, 0.022), 0.8)
    c = q("skin")
    col = np.where(camp[:, None], np.array([0.330, 0.200, 0.018], F), np.array([0.205, 0.020, 0.013], F))
    A.lay(c * 1.0, col * (1 + 0.08 * n1 + 0.06 * n2)[:, None], 0.58)
    A.lay(c * np.clip(0.30 + 0.6 * n1, 0, 1) * 0.5, col * 0.72 + 0.03, 0.62)
    # welded: the foot, the band, a seam up its back
    v, s = l[:, 1], l[:, 0]
    band = c * sm(3, -1, np.abs(v - 526) - 29)
    A.lay(band, np.array([0.390, 0.375, 0.330], F) * (1 + 0.05 * n2)[:, None], 0.60)
    A.h += band * 0.8
    for e in (495.5, 556.5):
        A.lay(c * np.exp(-((v - e) / 1.6) ** 2) * 0.7, (0.050, 0.040, 0.030), 0.8)
    foot = c * sm(1.5, -1.5, v - 62)
    A.lay(foot * 1.0, np.array([0.030, 0.030, 0.029], F) * (1 + 0.15 * n2)[:, None], 0.64)
    A.h += foot * 0.9
    seam = c * (v < 590) * sm(16, 14, np.abs(s - 0.5 * math.pi * 140))
    A.h += seam * 0.8
    A.lay(c * (v < 590) * np.exp(-((np.abs(s - 0.5 * math.pi * 140) - 15) / 1.2) ** 2) * 0.6, (0.040, 0.030, 0.022), 0.8)
    weave = np.sin(s * TAU / 3.0) * np.sin(v * TAU / 3.0)            # the scrim in the plastic shows through
    A.h += c * (0.035 * weave + 0.35 * fbm(p, 26, 24, 3))
    fold = (1 - np.abs(fbm(p * np.array([1, 1, 0.55], F), 80, 25, 3))) ** 13
    A.h += c * 1.3 * fold
    A.lay(c * fold * np.clip(0.4 + n3, 0, 1) * 0.45, col * 1.3 + 0.05, 0.74)
    # what is in it, in block letters on the band
    for k_, text in ((1, "CAMP"), (0, "ROPE 60")):
        im = np.zeros((int(60 * 10), int(260 * 10)), F)
        pen(im, 10, text, 10, 47, 34, 5.0, 70 + k_, gap=0.18, lean=0.02, shake=1.2)
        wide = 150 if k_ else 262
        f = np.where(band.astype(bool) & (camp == bool(k_)) & (p[:, 1] < 0))[0]
        w = np.zeros(A.k, F)
        w[f] = read(im, 10, s[f] - 1.5 * math.pi * 140 + wide / 2 + 6, 556 - v[f])
        A.lay(w * np.clip(1.0 + 0.4 * n3 - 0.5 * sm(0.15, 0.5, n2), 0, 1) * 0.92, (0.016, 0.016, 0.018), 0.6)
    A.lay(q("web") * 1.0, np.array([0.024, 0.024, 0.024], F) * (1 + 0.2 * n3)[:, None], 0.86)
    A.h += q("web") * 0.30 * np.sin(l[:, 0] * TAU / 2.8) * np.sin(l[:, 1] * TAU / 3.4)
    A.lay(q("cord") * 1.0, np.array([0.300, 0.280, 0.235], F) * (1 + 0.2 * np.sin(l[:, 0] * 2.0 + l[:, 1] * 2))[:, None], 0.88)
    A.lay(q("dark") * 1.0, (0.018, 0.018, 0.018), 0.70)
    A.lay(q("eye") * 1.0, np.array([0.270, 0.262, 0.245], F) * (1 + 0.1 * n2)[:, None], 0.48, 0.85)
    A.lay(q("eye") * sm(-0.1, 0.35, n2) * 0.6, (0.100, 0.052, 0.026), 0.8, 0.1)
    # scraped along rock, dragged through a level: threads showing, mud in every fold, a crust from below
    ln = A.lines(41, 700, (8, 110), 1.0, 0.2)
    A.lay(c * ln * np.clip(0.5 + n1, 0, 1) * 0.55, (0.300, 0.270, 0.215), 0.8)
    edge = 1 - A.rays(24, 16.0, inner=True)
    A.lay(c * sm(0.55, 0.85, edge + 0.45 * n3 + 0.25 * n2) * 0.55, (0.255, 0.230, 0.185), 0.84)
    A.lay(sm(0.72, 0.30, A.ao + 0.10 * n2) * 0.75, MUD * 0.7, 0.82)
    smear = fbm(p * np.array([1, 1, 0.4], F), 120, 26, 5, 0.6)
    A.lay(sm(-0.02, 0.30, smear + 0.26 * sm(520, 60, z) - 0.07) * np.clip(0.65 + 0.6 * n3, 0, 1) * 0.80, MUD * (1.15 + 0.3 * n3)[:, None], 0.74)
    line = 128 + 78 * n1 + 40 * n2 + 7 * n3
    m = sm(8, -10, z - line) * np.clip(0.75 + 0.5 * n2 + 0.3 * n3, 0.2, 1)
    A.lay(m * 0.95, MUD * (1.0 + 0.35 * n3 + 0.3 * n2)[:, None], 0.62)
    A.h += m * (0.9 + 1.1 * n2 + 0.6 * n3)
    A.lay(np.exp(-((z - line - 4) / 7.0) ** 2) * 0.45, MUD * 1.9, 0.86)
    for size, sd, reach in ((19.0, 27, 0.30), (8.0, 28, 0.36)):
        d = cells(p + (n3 * size * 0.22)[:, None], size, sd)
        r_ = np.clip(n1 * 0.9 + 0.55 * sm(560, 120, z) - 0.05, 0, 1) * reach * (0.45 + 1.1 * np.mod(d[2] * 7.31, 1.0))
        A.lay(sm(r_, r_ * 0.55, d[0]) * (r_ > 0.05) * 0.85, MUD * (1.15 + 0.3 * n3)[:, None], 0.70)
    A.lay(sm(0.45, 0.95, up) * np.clip(0.35 + 0.5 * n2 + 0.3 * n3, 0, 1) * 0.5, MUD * 1.7, 0.84)
    A.r = np.clip(A.r, 0.42, 1)


OTHER = {"Water": water}
GROUPS = {"Ladder": (ladder, paint_ladder, 2048, 2048, 40.0, 1250),
          "Bags": (lambda m: (tackle(m, "SM_Under26_BagCamp", 0, 5), tackle(m, "SM_Under26_BagRope", 1, 12)), paint_bags, 2048, 2048, 50.0, 700)}
