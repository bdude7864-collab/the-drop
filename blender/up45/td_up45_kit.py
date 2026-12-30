"""THE DROP - mission 4.5 "The Way Back Up": what the scripts for its things have in common. Millimetres, right-handed: Unreal's +y is -y here.

  bake(name, mesh, paint, W, H)   one sheet of textures for everything in the mesh: T_Up45_<name>_BC, _N, _ORM
  coat, flakes, places, scrapes, mud, edges   paint that has worked for years, and what lies on it
  write(name, [(atlas, slot, object)...], boxes)   one FBX out of parts of several sheets, with simple boxes to bump into (UCX)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SET = os.environ.get("TD_UP45_SET", "Up45")                           # another mission's things can be made with it as well: td_day46_board.py says Day46 here
OUT = os.environ.get("TD_UP45_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", SET.lower())))
os.environ["TD_BELOW22_OUT"], os.environ["TD_KIT_PREFIX"] = OUT, SET
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("below22", "under24", "garage")]

import numpy as np  # noqa: E402

import td_below22_kit as K  # noqa: E402
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit  # noqa: E402,F401
from td_garage_lib import cells  # noqa: E402,F401
from td_under24_paper import read, words  # noqa: E402,F401

rng = np.random.default_rng
TAU, PI = math.tau, math.pi


def bake(name, m, paint, W=2048, H=None, rays=32, far=60.0, near=()):
    """near: meshes that lie on other sheets, but stand beside this one and keep the light off it."""
    if near:
        own, rest = m.tri, np.concatenate([o.tri() for o in near])
        m.quiet = False
        m.tri = lambda obj=None, parts=None: own(obj, parts) if m.quiet else np.concatenate([own(obj, parts), rest])
    A = G.Atlas(m, W, H or W, rays=rays, far=far, name=name)
    m.quiet = True
    paint(A)
    K.save(A, name)
    return A


def edges(A):
    """0 on a flat, 1 on an edge: sharp ones and rounded ones up to a radius of about 13 mm; the flat of a thin plate does not count."""
    return np.maximum(sm(0.12, 0.45, 1.0 - A.rays(18, 9.0, inner=True)), sm(0.55, 0.95, 1.0 - A.rays(18, 22.0, inner=True)))


def flakes(p, seed, size, much):
    """Paint comes off in flakes with corners: cells of a net, taken by chance as often as much says (0 to 1, one number or one for every point)."""
    return cells(p, size, seed)[2] < much


def places(p, seed, size, share):
    """Where somebody hit it: soft spots that keep together, about share of everything."""
    t = 0.225 * (1.62 - 2.9 * min(share, 0.4))
    return sm(t, t + 0.30, fbm(p, size, seed, 2))


def scrapes(q, seed, share, long=420.0, thin=4.5):
    """Lines drawn along the first axis of q, broad ones that break off. share: 0 to 1, one number or one for every point."""
    w = np.array([thin / long, 1, 1], F)
    t = 0.60 - 0.42 * share
    return sm(t, t + 0.10, fbm(q * w, thin * 2.2, seed, 3) + 0.30 * fbm(q * w * 3, 60, seed + 1, 2))


def coat(A, mask, colour, seed, edge, hit=0.06, scrape=None, rough=0.60, fade=0.30, rust=0.5, primer=(0.150, 0.146, 0.136), size=13.0, under=((0.190, 0.185, 0.175), 0.52, 0.70)):
    """Paint that has worked outside for years: faded, flaked off along the edges and where something hit it, scraped; primer round a bare place, steel in it, rust in the old ones, and rust that ran down from them. under: what the
    thing is made of: colour, roughness, metal. Gives back where it is bare."""
    k = np.where(mask)[0]
    p, n, e = A.p[k], A.n[k], np.broadcast_to(edge, A.k)[k]
    n1, n2, n3 = fbm(p, 420, seed), fbm(p, 38, seed + 1), fbm(p, 6.0, seed + 2, 3)
    q = p + 0.35 * n3[:, None] * size

    def off(q, e=0.0, bold=1.0):
        d = places(q, seed + 3, 110, hit) * 0.75 + 0.0025
        return np.maximum(flakes(q, seed + 5, size, d + e), flakes(q, seed + 6, size * 0.42, 0.8 * d + 1.1 * e) * bold).astype(F)
    bare = off(q, 0.85 * e * sm(-0.22, 0.22, n2 + 0.4 * n1))
    if scrape is not None:
        bare = np.maximum(bare, np.asarray(scrape)[k])
    run = np.zeros(len(k), F)
    if rust > 0:
        for d in (11, 24, 40, 60):
            run = np.maximum(run, off(q + np.array([0, 0, d], F), 0.0, 0.0) * (1 - d / 76.0))
        run *= rust * (0.6 + 0.9 * n2) * (np.abs(n[:, 2]) < 0.5)

    def lay(m, *c):
        o = np.zeros(A.k, F)
        o[k] = m
        A.lay(o, *c)
    lay(np.ones(len(k), F), colour, rough, 0.0)
    lay(np.clip(fade * (0.7 + 1.6 * n1) + 0.25 * sm(0.3, 0.9, n[:, 2]), 0, 0.8), tuple(0.62 * c + 0.040 for c in colour), 0.80)
    lay(run, (0.120, 0.052, 0.023), 0.82, 0.0)
    old = sm(0.02, 0.30, fbm(p, 90, seed + 9) + 0.5 * n3 + 0.4 * (rust - 0.5))
    lay(sm(0.05, 0.50, bare), primer, 0.80, 0.0)
    lay(sm(0.50, 0.90, bare) * sm(-0.25, 0.10, n2 + n3), *under)
    if rust > 0:
        lay(sm(0.40, 0.90, bare) * old, (0.115, 0.055, 0.027), 0.88, 0.10)
    A.h[k] -= 0.18 * bare
    out = np.zeros(A.k, F)
    out[k] = bare
    return out


def mud(A, seed, top=950.0, much=1.0, floor=0.0, dry=(0.120, 0.100, 0.073)):
    """Road dirt thrown up from below: a film that thins out towards the top, small drops above it."""
    p = A.p
    n1, n2, n3 = fbm(p, 330, seed), fbm(p * np.array([1, 1, 0.22], F), 46, seed + 1), fbm(p, 6.5, seed + 2, 3)
    z = p[:, 2] - floor
    film = np.clip(sm(top, 0.0, z + 0.5 * top * n1) ** 1.3 * (0.95 + 0.9 * n2 + 0.35 * n3), 0, 0.92) * much
    A.lay(film, dry, 0.94, 0.0)
    A.lay(film * np.clip(0.30 + 1.0 * n1, 0, 0.5), tuple(0.62 * c for c in dry), 0.86, 0.0)
    for k, size in enumerate((24.0, 11.0)):
        a, _, i = cells(p, size, seed + 11 + k)
        r = 0.36 * i ** 4 * sm(top * 1.8, top * 0.25, z + 0.5 * top * n1)
        d = sm(0.05, -0.03, a + 0.16 * n3 - r) * (r > 0.03) * much
        A.lay(d * 0.75, dry, 0.94, 0.0)
        A.h += 0.10 * d


def clip(P, L, f):
    """A cloth given as a grid (nu, nv, 3), cut along the line where f (nu, nv) is 0; what is above 0 stays. L: a number of values for each point that go along. Gives points, their values, triangles."""
    nu, nv = f.shape
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a, b, c, d = (i * nv + j).ravel(), ((i + 1) * nv + j).ravel(), ((i + 1) * nv + j + 1).ravel(), (i * nv + j + 1).ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    X, W, g = [tuple(v) for v in P.reshape(-1, 3)], [tuple(v) for v in L.reshape(nu * nv, -1)], f.ravel()
    new, out = {}, []

    def cross(p, q):
        k = (min(p, q), max(p, q))
        if k not in new:
            t = g[k[0]] / (g[k[0]] - g[k[1]])
            new[k] = len(X)
            for Z in (X, W):
                Z.append(tuple(np.asarray(Z[k[0]]) + (np.asarray(Z[k[1]]) - np.asarray(Z[k[0]])) * t))
        return new[k]
    for t in T:
        s = g[t] > 0
        if s.all():
            out.append(tuple(t))
        elif s.any():
            r = [int(v) for v in np.roll(t, -int(np.where(s if s.sum() == 1 else ~s)[0][0]))]
            p, q = cross(r[0], r[1]), cross(r[0], r[2])
            out += [(r[0], p, q)] if s.sum() == 1 else [(p, r[1], r[2]), (p, r[2], q)]
    T = np.array(out, int).reshape(-1, 3)
    u, inv = np.unique(T, return_inverse=True)
    return np.array(X)[u], np.array(W)[u], inv.reshape(-1, 3)


def torn(m, o, P, rest, f, t, parts, hold=None, dens=1.0, extra=None):
    """A cloth of t millimetres that is torn where f is below 0. rest: its flat places (nu, nv, 2). parts: outside (where du x dv looks), inside, torn edge. hold(values): the points it hangs from; what hangs
    from nothing falls off. Its own coordinates: the flat place and extra."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nu, nv = f.shape
    e = np.zeros((nu, nv)) if extra is None else extra
    i, j = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    V, L, T = clip(P, np.concatenate([rest, e[..., None], np.stack([i, j], -1), N], -1), f)
    if hold is not None:
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]])
        _, c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(V), len(V))), directed=False)
        T = T[np.isin(c, np.unique(c[hold(L[:, 3:5])]))[T[:, 0]]]
    n = unit(L[:, 5:8])
    A, B = V + n * t / 2, V - n * t / 2
    m.add(parts[0], A, T, L[:, :2], L[:, :3], dens=dens, obj=o, smooth=70)
    m.add(parts[1], B, T[:, ::-1], L[:, :2] * [-1, 1], L[:, :3], dens=dens * 0.8, obj=o, smooth=70)
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    k = np.sort(E, 1) @ [len(V), 1]
    u, first, many = np.unique(k, return_index=True, return_counts=True)
    E = E[first[many == 1]]
    q = np.arange(4 * len(E)).reshape(-1, 4)
    X = np.stack([A[E[:, 0]], B[E[:, 0]], B[E[:, 1]], A[E[:, 1]]], 1).reshape(-1, 3)
    long = np.linalg.norm(V[E[:, 1]] - V[E[:, 0]], axis=1)
    s = np.cumsum(long) - long
    row = np.floor(s / 400)
    a0 = np.stack([s % 400, row * (t + 1)], 1)
    U = np.stack([a0, a0 + [0, t], a0 + np.stack([long, 0 * long + t], 1), a0 + np.stack([long, 0 * long], 1)], 1).reshape(-1, 2)
    m.add(parts[2], X, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), U, np.repeat(L[E[:, 0], :3], 4, 0), dens=dens * 0.6, obj=o, smooth=20)


def corners(A, obj):
    """Points (one for each corner), normals, places in the picture as Unreal reads them; metres in Unreal's axes."""
    bpy = G.bpy_()
    ob = A.object(obj, obj + "_", None, 1.0)
    me = ob.data
    k = len(me.loops)
    L, co, nn, uv = np.empty(k, np.int32), np.empty(3 * len(me.vertices), F), np.empty(3 * k, F), np.empty(2 * k, F)
    me.loops.foreach_get("vertex_index", L)
    me.vertices.foreach_get("co", co)
    me.corner_normals.foreach_get("vector", nn)
    me.uv_layers[0].data.foreach_get("uv", uv)
    bpy.data.objects.remove(ob)
    return co.reshape(-1, 3)[L].astype(float), nn.reshape(-1, 3).astype(float), uv.reshape(-1, 2).astype(float)


def write(name, parts, boxes=()):
    """parts: (atlas, slot, object). boxes: (middle, size[, turn]) in millimetres of this frame."""
    got = [(corners(A, o), s) for A, s, o in parts]
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    slots = list(dict.fromkeys(s for _, s in got))
    V, N, U = (np.concatenate([g[k] for g, _ in got]) for k in range(3))
    n = len(V) // 3
    key = np.round(V * 100).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    P, T = V[first] * 0.001, inv.reshape(-1, 3)
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    s = np.sort(T, 1)
    one = np.zeros(n, bool)
    one[np.unique(s, axis=0, return_index=True)[1]] = True
    ok &= one
    c = np.repeat(ok, 3)
    T, N, U = T[ok], N[c], U[c]
    mi = np.concatenate([np.full(len(g[0]) // 3, slots.index(q)) for g, q in got]).astype(np.int32)[ok]

    def mesh(label, P_, T_):
        me = bpy.data.meshes.new(label)
        me.vertices.add(len(P_))
        me.vertices.foreach_set("co", np.asarray(P_, F).ravel())
        me.loops.add(3 * len(T_))
        me.loops.foreach_set("vertex_index", np.asarray(T_, np.int32).ravel())
        me.polygons.add(len(T_))
        me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T_), 3, dtype=np.int32))
        me.update(calc_edges=True)
        return me
    me = mesh("SM_%s_%s" % (SET, name), P, T)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(F).ravel())
    for q in slots:
        me.materials.append(bpy.data.materials.new(q))
    me.polygons.foreach_set("material_index", mi)
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set(N.tolist())
    obs = [bpy.data.objects.new("SM_%s_%s" % (SET, name), me)]
    q = np.array([[x, y, z] for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)])
    t = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    for k, b in enumerate(boxes):
        M = np.asarray(b[2]) if len(b) > 2 else np.eye(3)
        obs.append(bpy.data.objects.new("UCX_SM_%s_%s_%02d" % (SET, name, k), mesh("ucx", ((q * np.asarray(b[1], float)) @ M.T + np.asarray(b[0], float)) * 0.001, t)))
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    f = os.path.join(OUT, "SM_%s_%s.fbx" % (SET, name))
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    lo, hi = P.min(0), P.max(0)
    print("SM_%s_%s: %d triangles, %s, %d boxes, x %.3f to %.3f, y %.3f to %.3f, z %.3f to %.3f m, %.1f MB" % (SET, name, len(T), slots, len(boxes), lo[0], hi[0], -hi[1], -lo[1], lo[2], hi[2], os.path.getsize(f) / 1e6), flush=True)
    if os.environ.get("TD_UP45_KEEP"):                               # for a look at it without the engine: points in Unreal's axes, triangles that look out by the rule of the right hand
        W = P[T.ravel()] * [1, -1, 1]
        np.savez(os.path.join(os.environ["TD_UP45_KEEP"], name + ".npz"), V=W.astype(F), T=np.arange(len(W)).reshape(-1, 3)[:, ::-1], N=(N * [1, -1, 1]).astype(F), uv=np.stack([U[:, 0], 1 - U[:, 1]], 1).astype(F), mat=mi, mats=np.array(slots))


# ------------------------------------------------------------------ a karabiner of steel
KRAB = V3(-2, 0, -48.6)                                              # its middle, when what holds it lies in its origin
KRABS = []                                                           # where each one of the mesh in work is: (matrix, place, object)


def krab(m, o, M=np.eye(3), at=(0, 0, 0), dens=2.0):
    """108 by 62, of 10 mm steel, its gate shut and screwed up. It hangs along -z from the origin, its flat side looks along y."""
    k = dict(obj=o, dens=dens)
    M, at = np.asarray(M, float), np.asarray(at, float)
    KRABS.append((M, at, o))
    put = lambda P: (np.asarray(P, float) * [1, -1, -1] + KRAB) @ M.T + at      # noqa: E731
    q = np.array([[20.9, 42], [19.4, 48.5], [13, 52.6], [2, 54], [-16, 49], [-25, 34], [-26, 0], [-26, -34], [-17, -49], [2, -54], [21, -48], [28.2, -35.5]], float)
    c, t = spline(q, 90), np.linspace(0, 1, 90)
    m.tube("krab", put(np.stack([c[:, 0], 0 * t, c[:, 1]], 1)), 5.0 + 0.4 * np.sin(PI * t), 16, smooth=60, **k)
    a, b = V3(20, 0, 50), V3(29, 0, -33)
    g = lambda e: put(np.stack([a + (b - a) * x for x in e]))          # noqa: E731
    m.tube("krab", g([0.03, 0.05, 0.98, 1.06]), [4.2, 4.5, 4.5, 4.5], 16, smooth=50, **k)
    m.tube("thread", g([0.02, 0.60]), 5.1, 14, smooth=50, **k)
    m.tube("sleeve", g([0.045, 0.060, 0.10, 0.105, 0.125, 0.13, 0.42, 0.425, 0.445, 0.45, 0.49, 0.505]), [5.9, 6.7, 6.9, 6.5, 6.5, 7.0, 7.0, 6.5, 6.5, 6.9, 6.7, 5.9], 22, smooth=40, **k)
    h = put(V3(28.4, 0, -30.5))
    for s in (-1, 1):
        m.lathe("krab", [(0.01, 6.2), (1.5, 6.1), (1.9, 5.6), (1.9, 3.0)], 12, M @ rot((1, 0, 0), 90 * s), h, **k)


def paint_krabs(A, letters="40 kN   16   12    No. 23"):
    """Galvanised steel, dull, rubbed bright in both bends, its strength struck into the spine."""
    l, on = A.l, A.on
    q = A.p.copy()
    for M, at, o in KRABS:
        j = on("krab", "thread", "sleeve") & A.of(o)
        near = j & (np.linalg.norm(A.p - (KRAB @ M.T + at).astype(F), axis=1) < 75)
        q[near] = ((A.p[near] - at) @ M).astype(F)
    n1, n2, n3 = fbm(A.p, 60, 41, 4), fbm(A.p, 14, 42, 5), fbm(A.p, 2.2, 43, 4)
    al, r_ = on("krab", "thread"), on("sleeve")
    al = al | r_
    A.lay(al, (0.165, 0.163, 0.158), 0.52, 0.65)
    A.lay(al * np.clip(0.4 + 1.2 * n2, 0, 1) * 0.5, (0.115, 0.112, 0.106), 0.66, 0.5)
    z = q[:, 2] - KRAB[2]
    bow = on("krab") * sm(34, 50, np.abs(z)) * sm(40, 34, np.hypot(q[:, 0] - KRAB[0], z * 0.72))
    A.lay(bow * np.clip(0.6 + n2, 0, 1) * 0.8, (0.300, 0.298, 0.290), 0.36, 0.8)
    sc = A.lines(5, 700, (2, 22), 0.6, 0.3)
    A.lay(al * sc * np.clip(0.55 + n1, 0, 1) * 0.6, (0.290, 0.288, 0.280), 0.42, 0.75)
    A.h += on("thread") * 0.35 * np.sin(l[:, 0] * TAU / 1.25) + r_ * 0.40 * np.abs(np.sin(l[:, 1] * 11))
    A.lay(al * sm(0.10, 0.42, n1 + 0.5 * n3) * 0.55, (0.105, 0.060, 0.034), 0.86, 0.15)
    im = np.zeros((int(12 * 24), int(64 * 24)), F)
    words(im, 24, letters, 32, 7.4, 4.4, FIRA % "Medium", gap=0.25)
    w = np.zeros(A.k, F)
    for s in (-1, 1):
        j = np.where(on("krab") & (q[:, 0] < KRAB[0] - 18) & (np.abs(z) < 32) & (s * q[:, 1] > 1.0))[0]
        w[j] = read(im, 24, 32 - z[j], 5.6 + s * (q[j, 0] - KRAB[0] + 26))
    A.lay(w * 0.85, (0.050, 0.048, 0.045), 0.75, 0.1)
    A.h -= w * 0.22
    A.lay(al * sm(0.62, 0.25, A.ao) * 0.75, (0.045, 0.037, 0.027), 0.86, 0.0)


def webbing(A, on, colour, seed, w, pale=None, rib=2.6):
    """Woven tape: ribs across, a little fur, faded where it bends, dirt in it. on: a mask; w: its width; its own coordinates are along, across, which face."""
    l = A.l
    n1, n2, n3 = fbm(A.p, 90, seed, 4), fbm(A.p, 16, seed + 1, 4), fbm(A.p, 1.6, seed + 2, 3)
    weave = np.sin(l[:, 0] * TAU / rib) * np.where(np.sin(l[:, 1] * TAU / (w / 5)) > 0, 1, -1)
    A.lay(on, np.array(colour, F) * (1 + 0.16 * weave + 0.18 * n3 + 0.10 * n2)[:, None], 0.90, 0.0)
    edge = sm(0.5 * w - 1.9, 0.5 * w - 0.9, np.abs(l[:, 1]))
    if pale is not None:
        A.lay(on * edge * 0.85, np.array(pale, F) * (1 + 0.07 * weave)[:, None], 0.90)
    A.lay(on * np.clip(0.20 + 0.8 * n1 + 0.5 * n2, 0, 0.6), tuple(0.55 * c + 0.075 for c in colour), 0.93)
    A.lay(on * np.clip(0.16 + 0.9 * n1 + 0.7 * n3 + 0.30 * edge, 0, 0.72), (0.070, 0.057, 0.041), 0.94)
    A.h += on * (0.16 * weave + 0.10 * n3)
    return n1, n2, n3
