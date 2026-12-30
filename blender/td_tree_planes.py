# ==========================================================================
#  THE DROP  -  the trees of Low Bank (Blender 5.3)
#    blender -b --factory-startup -P blender/td_tree_planes.py -- export [name ...]   ->  export/plants/SM_Plant_*.fbx
#    blender -b --factory-startup -P blender/td_tree_planes.py -- review <out.png> <name> [az] [dist] [height] [look_z] [lens]
#  Late autumn after a week of rain: bare, a few brown leaves left, the seed balls still on.
#    PlaneA..E     five London planes 8 to 12 m tall as street trees: the crown lifted to about 4.5 m over the road (-Y here,
#                  Unreal local +Y) and 2.9 m over the pavement, cut back from the house fronts 2.3 m behind the bole
#    PlaneAm..Em   the same five the other way round
#    PlanePollard  an old pollard with knuckled fists and two years of straight shoots
#    PlaneYoung    a replacement tied to its stake
#    PlaneStump    where one came down, sprouting
#    PlaneEstateA/B free-grown planes for the grass round the flats; Birch; Cherry
#    PlaneLean     the one at the hole's edge, its root plate torn up on one side (stands upright here; the level leans it)
#  Growth and skin are in td_tree_lib.py. Materials (made by td_ue_trees.py): M_Plant_PlaneBark, M_Plant_BirchBark,
#  M_Plant_CherryBark, M_Plant_Fruit, M_Plant_Leaf, M_Plant_CutWood, M_Plant_Soil, M_Plant_Stake, M_City_Rubber.
# ==========================================================================
import json
import math
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_tree_lib as t  # noqa: E402

OUT = os.environ.get("TD_PLANT_OUT", os.path.join(ROOT, "export", "plants"))
BARK, FRUIT, LEAF, CUT, SOIL, STAKE, RUBBER = range(7)
SLOTS = ["M_Plant_PlaneBark", "M_Plant_Fruit", "M_Plant_Leaf", "M_Plant_CutWood", "M_Plant_Soil", "M_Plant_Stake", "M_City_Rubber"]


def envelope(rng, n, h, z0, rr, rh, rl, seed=0, lump=0.2, road=4.4, pave=2.9, wide=0.4):
    """n markers in a domed crown: rr towards the road (-Y), rh towards the house (+Y), rl along the street, widest at
    wide of its height; the outline swells and dips by lump. road and pave: the heights the crown is lifted to."""
    q = np.random.default_rng(seed + 77)
    K, ph = q.normal(0, 1, (7, 3)) * 2.1, q.uniform(0, 6.28, 7)
    out = []
    while len(out) < n:
        u = rng.uniform(-1.25, 1.25, (n, 3))
        k = (u[:, 2] / 1.25 * 0.5 + 0.5) * 1.12
        d = t.unit(np.stack([u[:, 0], u[:, 1], (k - 0.4) * 2], 1))
        f = 1.0 + lump * np.sin(d @ K.T + ph).sum(1) / 7 * 2.0
        x, y, z = u[:, 0] * rl, np.where(u[:, 1] < 0, u[:, 1] * rr, u[:, 1] * rh), z0 + k * (h - z0)
        kk = np.clip(k / np.clip(f, .7, 1.12), 0, 1)
        w = np.where(kk < wide, 0.70 + 0.30 * np.sin(np.minimum(kk / wide, 1) * math.pi / 2),
                     np.sqrt(np.maximum(0, 1 - (np.maximum(kk - wide, 0) / (1 - wide)) ** 2.2))) * f
        ok = (np.hypot(u[:, 0], u[:, 1]) < w) & (k < np.clip(f, .7, 1.12))
        ok &= ~((y < -0.7) & (z < road + 0.12 * (-y))) & ~((y >= -0.7) & (z < pave))
        out += list(np.stack([x, y, z], 1)[ok])
    return np.array(out[:n])


def bole(sk, rng, zc, lean=(0.0, -0.04), wobble=0.022, l=0.15):
    d = t.unit(np.array((lean[0] + rng.normal(0, .02), lean[1] + rng.normal(0, .02), 1.0)))
    root = sk.add((0, 0, 0), -1, d, 0, 0, t.perp(d, rng), True, "keep")
    top = sk.shoot(root, d, int(zc / l), l, 0, 0, rng, True, wobble=wobble, tag="keep", bend=0.02)
    for i in range(len(sk.pos)):
        sk.alive_l[i] = False
    return top


def last_leaves(M, T, rng, n, size=(0.075, 0.13)):
    """The few brown leaves that never let go, curled and hanging by their stalks."""
    P, R = T["P"], T["R"]
    thin = np.array([i for i in range(len(P)) if R[i] < 0.005 and P[i][2] > 2.5])
    for i in rng.choice(thin, min(n, len(thin)), replace=False):
        v, nn, uv, f = t.leaf(rng, rng.uniform(*size), curl=rng.uniform(0.5, 1.4), fold=rng.uniform(-0.2, 0.5))
        a = rng.uniform(0, 6.28)
        tip = t.unit(np.array((math.cos(a) * 0.45, math.sin(a) * 0.45, -1.0)))
        side = t.perp(tip, rng)
        up = np.cross(tip, side)
        B = np.stack([np.cross(tip, up), tip, up])           # rows: the leaf's x, y, z in the world
        if np.linalg.det(B) < 0:
            B[0] = -B[0]
        w = P[i] + tip * 0.035
        k = int(rng.choice((0, 0, 1, 2, 2)))
        uv2 = uv * 0.5 + np.array(((k % 2) * 0.5, 0.5 - (k // 2) * 0.5))
        M.add(v @ B + w, nn @ B, uv2, np.tile((rng.uniform(0, 1), 0, rng.uniform(0.55, 0.9), 0.4), (len(v), 1)), f, LEAF)
        q = np.array([P[i], w + tip * 0.02 * 0])
        tt, a1, b1 = t.frames(q)
        V, N, UV, C, F, st = t.ring_block(M, q, a1, b1, np.full(2, 0.0011), np.full(2, 3), tt, BARK,
                                          lambda X, r, s, ft: np.tile((1.0, 0, 0.5, 0.3), (len(X), 1)), 0.5, np.zeros(2), 0.0, 2.0)
        M.add(V, N, UV, C, F, BARK)


def street_plane(seed, h=11.0, zc=3.1, rr=4.2, rh=1.5, rl=4.0, dbh=.36, limbs=5, reduced=False, lean=(0.0, -0.04), n1=4500, n2=19000,
                 road=4.4, pave=2.9, fruit=70, leaves=34, occ=(0.42, 0.225), L=(0.17, 0.118), lump=0.2, scars=6, sag=1.0, flare=1.0, years=(9, 6), fine=1.0):
    rng = np.random.default_rng(seed)
    sk = t.Skeleton()
    top = bole(sk, rng, zc, lean)
    base = rng.uniform(0, 6.28)
    for k in range(limbs):                                   # the scaffold limbs, chosen by the first pruning, spread round
        a = base + k * 2.399 + rng.normal(0, .2)
        el = math.radians(rng.uniform(38, 58))
        sk.shoot(top - int(rng.integers(0, 6)) - (k % 3), (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)), 3, 0.16, 1, 0,
                 rng, False, bend=0.03, wobble=.05, tag="keep")
    s1 = 0.72 if reduced else 1.0
    M1 = envelope(rng, n1, zc + (h - zc) * s1, zc - 0.1, rr * s1, min(rh, rr * s1), rl * s1, seed, lump, road, pave)
    c1 = dict(L=L[0], see=5.0, cone=55, occ=occ[0], lam=.56, alpha=2.3, xi=.42, eta=.10, nmax=3, angle=60, wob=.15, shed=.12, budlife=3, twist=.7,
              dieback=.28)
    t.grow(sk, M1, c1, rng, years[0], 1)
    extra_nodes = []
    if reduced:                                              # cut back hard three years ago: knuckles, then long upright shoots
        for i in range(len(sk.pos)):
            if sk.par[i] >= 0 and sk.main[i] < 0 and sk.order[i] <= 3 and sk.pos[i][2] > zc + 0.6:
                extra_nodes.append(i)
                for q in range(int(rng.integers(3, 6))):
                    d = t.unit(sk.dir[i] * 0.5 + np.array((0, 0, 0.9)) + rng.normal(0, 0.45, 3))
                    sk.shoot(i, d, int(rng.integers(5, 12)), 0.115, 5, years[0], rng, False, bend=0.045, wobble=.04)
    M2 = envelope(rng, n2, h + .3, zc - 0.2, rr + .25, rh + .1, rl + .25, seed, lump, road, pave)
    c2 = dict(L=L[1], see=3.4, cone=56, occ=occ[1], lam=.5, alpha=3.0, xi=.36, eta=.12 if reduced else .03, nmax=3, angle=50 if reduced else 62, wob=.13,
              shed=.0, budlife=9, twist=.45, dieback=.25)
    for i in range(len(sk.pos)):
        if sk.pos[i][2] < zc - .2:
            sk.alive_l[i] = False
    t.grow(sk, M2, c2, rng, years[1], years[0] + 1)
    old = {k: i for i, k in enumerate([i for i in range(len(sk.pos)) if sk.par[i] != -2])}
    T = t.compact(sk)
    t.thicken(T, dbh=dbh, extra={old[i]: 5e-4 for i in extra_nodes if i in old})
    t.settle(T, rng, sag=sag)
    M = t.skin(T, rng, BARK, scars=scars, flare=flare, fine=fine)
    for i in extra_nodes:
        if i in old:
            knuckle(M, T["P"][old[i]], T["R"][old[i]] * rng.uniform(1.5, 1.9), rng)
    t.hang_fruit(M, T, rng, fruit, FRUIT, BARK)
    last_leaves(M, T, rng, leaves)
    M.T = T
    return M


def knuckle(M, c, r, rng, nu=18, nv=11, bump=0.28):
    """A burr where a branch has been cut again and again: a lumpy ball in old bark."""
    q = int(rng.integers(1 << 30))
    th, ph = np.meshgrid(np.arange(nu + 1) / nu * 2 * math.pi, np.linspace(0.02, math.pi - 0.02, nv + 1))
    e = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph)], -1)
    d = 1.0 + bump * t.fbm3(e, q, 3, 2.3) + 0.10 * t.fbm3(e, q + 1, 3, 7.0) + 0.045 * np.abs(t.fbm3(e, q + 2, 2, 16.0))
    d[:, nu] = d[:, 0]
    G = np.asarray(c) + e * (r * d)[..., None]
    du = np.zeros_like(G)
    du[:, 1:-1] = G[:, 2:] - G[:, :-2]
    du[:, 0] = du[:, nu] = G[:, 1] - G[:, nu - 1]
    dv = np.gradient(G, axis=0)
    n = t.unit(np.cross(dv, du))
    f = []
    for j in range(nv):
        for i in range(nu):
            a, b = j * (nu + 1) + i, (j + 1) * (nu + 1) + i
            f += [(a, b, b + 1), (a, b + 1, a + 1)]
    uv = np.stack([th / (2 * math.pi), 1 - ph / math.pi * 0.35], -1)
    M.add(G.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), np.concatenate([np.zeros((G.shape[0] * G.shape[1], 1)), np.clip(0.42 + 0.35 * t.fbm3(e.reshape(-1, 3), q + 3, 3, 3.0), 0, 1)[:, None],
                                                                                          np.tile((rng.uniform(0.3, 0.7), 0.35), (G.shape[0] * G.shape[1], 1))], 1), f, BARK)


def pollard(seed=61):
    """An old pollard: a short heavy bole, seven stubby limbs cut at the same knuckles for sixty years, two years' growth."""
    rng = np.random.default_rng(seed)
    sk = t.Skeleton()
    top = bole(sk, rng, 3.55, (0.03, -0.02), 0.03)
    fists, ends = [], []
    base = rng.uniform(0, 6.28)
    for k in range(7):
        a = base + k * 2 * math.pi / 7 + rng.normal(0, .22)
        house = math.sin(a) > 0.35
        el = math.radians(rng.uniform(28, 52) + (14 if house else 0))
        n = int(rng.integers(4, 7)) if house else int(rng.integers(6, 11))
        e = sk.shoot(top - int(rng.integers(0, 5)), (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)), n, 0.17, 1, 0, rng, False,
                     bend=0.045, wobble=.11, tag="keep")
        ends.append(e)
        if n > 6 and rng.random() < 0.7:                     # a second, shorter arm off the same limb
            p = e - int(rng.integers(3, 5))
            b = a + rng.choice((-1, 1)) * rng.uniform(0.7, 1.1)
            ends.append(sk.shoot(p, (math.cos(b) * 0.75, math.sin(b) * 0.75, 0.75), int(rng.integers(3, 5)), 0.16, 1, 0, rng, False, bend=0.03, wobble=.1, tag="keep"))
    ends.append(sk.shoot(top, (0.1, -0.1, 1.0), 4, 0.17, 0, 0, rng, True, wobble=.12, tag="keep"))
    for e in ends:
        fr = rng.uniform(0.12, 0.185)
        fists.append((e, fr))
        for q in range(int(rng.integers(13, 21))):
            d = t.unit(sk.dir[e] * rng.uniform(0.2, 0.9) + np.array((0, 0, rng.uniform(0.25, 1.1))) + rng.normal(0, 0.55, 3))
            if d[2] < -0.1:
                d[2] = abs(d[2])
            ln = int(rng.choice((4, 6, 8, 10, 13, 16, 19)))
            last = sk.shoot(e, d, ln, 0.115, 2, 1, rng, False, bend=0.035, wobble=.045)
            for w in range(int(rng.integers(0, 3)) if ln > 7 else 0):
                i = last - int(rng.integers(1, ln - 2))
                s = t.unit(sk.dir[i] * 0.75 + sk.side[i] * 0.65)
                sk.shoot(i, s, int(rng.integers(2, 6)), 0.10, 3, 2, rng, False, bend=0.03, wobble=.05)
    T = t.compact(sk)
    ex = {e: rng.uniform(0.0042, 0.0075) for e, _ in fists}
    t.thicken(T, tip=0.0024, per_m=2.2e-5, extra=ex)
    k = int(np.argmin(np.abs(T["P"][:, 2] - 1.3) + 10.0 * (np.arange(len(T["P"])) > 26)))
    old = T["R"].copy()
    wood = old > 0.045
    T["R"][wood] = old[wood] * (0.285 / old[k]) ** np.clip((old[wood] - 0.045) / (old[k] - 0.045), 0, 1)
    t.settle(T, rng, sag=0.25, smooth=0.7, zig=0.03)
    M = t.skin(T, rng, BARK, scars=9, flare=0.8, lobes=7, foot_h=1.5, trunk_sides=72)
    for e, fr in fists:
        for q in range(4):
            c = T["P"][e] + rng.normal(0, fr * 0.42, 3)
            knuckle(M, c, fr * rng.uniform(0.62, 0.95), rng, 36, 24)
    for i in range(3):                                       # burrs down the bole
        X = M.trunk["X"]
        z = int(rng.integers(len(X) // 3, len(X) - 8))
        a = rng.uniform(0, 6.28)
        r = M.trunk["r"][z]
        knuckle(M, X[z] + np.array((math.cos(a), math.sin(a), 0)) * r * 0.86, r * rng.uniform(0.30, 0.5), rng, 36, 24)
    last_leaves(M, T, rng, 15)
    M.T = T
    return M


def tube_simple(M, X, r, slot, col=(0, 0, 0.5, 0), n=10, uvk=1.0, caps=True):
    """A plain bar or hose along X (metres)."""
    X, r = np.asarray(X, float), np.asarray(r, float)
    tt, a, b = t.frames(X)
    V, N, UV, C, F, st = t.ring_block(M, X, a, b, r, np.full(len(X), n), tt, slot, lambda Y, q, s, ft: np.tile(col, (len(Y), 1)), 0.5, np.zeros(len(X)),
                                      0.0, 2.0, close=False)
    M.add(V, N, UV, C, F, slot)
    if caps:
        for k, sg in ((0, -1), (-1, 1)):
            e = np.arange(n) / n * 2 * math.pi
            ring = X[k] + (np.cos(e)[:, None] * a[k] + np.sin(e)[:, None] * b[k]) * r[k]
            v = np.concatenate([[X[k]], ring])
            i = np.arange(n)
            f = np.stack([np.zeros(n, int), 1 + (i if sg > 0 else (i + 1) % n), 1 + ((i + 1) % n if sg > 0 else i)], 1)
            uv = np.concatenate([[[0.5, 0.5]], np.stack([0.5 + 0.5 * np.cos(e), 0.5 + 0.5 * np.sin(e)], 1)])
            M.add(v, np.tile(tt[k] * sg, (len(v), 1)), uv, np.tile(col, (len(v), 1)), f, slot)


def young(seed=17):
    """Planted last winter: one leader, a whip of a crown, a round stake to the windward side, a rubber tie with its spacer."""
    rng = np.random.default_rng(seed)
    sk = t.Skeleton()
    top = bole(sk, rng, 3.9, (0.015, 0.0), 0.03, 0.12)
    for i in range(int(2.0 / 0.12), len(sk.pos)):
        sk.alive_l[i] = True
    M1 = envelope(rng, 1500, 5.9, 1.95, 1.0, 1.0, 1.0, seed, 0.25, 1.9, 1.9, 0.25)
    c = dict(L=0.105, see=4.0, cone=55, occ=0.24, lam=.55, alpha=2.6, xi=.35, eta=.22, nmax=3, angle=48, wob=.08, shed=.0, budlife=5, twist=.6, dieback=.1)
    t.grow(sk, M1, c, rng, 6, 1)
    T = t.compact(sk)
    t.thicken(T, tip=0.0034, dbh=0.064)
    t.settle(T, rng, sag=0.7, smooth=0.6)
    M = t.skin(T, rng, BARK, scars=2, flare=0.45, lobes=4, trunk_sides=22, trunk_step=0.05, young=(0.09, 0.03), foot_h=0.12, bole_top=2.0)
    last_leaves(M, T, rng, 4)
    s = np.array((0.17, 0.05, 0.0))                          # the stake, driven at a slight angle
    q = np.array((0.16, 0.05, 1.18))
    tube_simple(M, [s - np.array((0, 0, 0.25)), s, s + (q - s) * 0.5, q], [0.036, 0.036, 0.0365, 0.037], STAKE, (0, 0, 0.5, 0), 12)
    zt = 1.02
    c0 = np.array([np.interp(zt, T["P"][:20, 2], T["P"][:20, k]) for k in range(3)])
    c1 = s + (q - s) * (zt / 1.18)
    ax = t.unit((c1 - c0) * np.array((1, 1, 0)))
    sd = np.array((-ax[1], ax[0], 0.0))
    loop = []
    for k in range(17):                                      # a figure of eight pulled flat: round the stem, round the stake
        a = k / 16 * 2 * math.pi
        w = 0.5 - 0.5 * math.cos(a)
        rad = 0.040 * (1 - w) + 0.045 * w
        loop.append(c0 * (1 - w) + c1 * w + sd * rad * math.sin(a) * 1.25 + ax * rad * -math.cos(a) * 0.9 + np.array((0, 0, 0.004 * math.sin(2 * a))))
    for dz in (-0.014, 0.0, 0.014):
        tube_simple(M, np.array(loop) + np.array((0, 0, dz)), np.full(17, 0.0085), RUBBER, (0, 0, 0.5, 0), 6, caps=False)
    tube_simple(M, [c0 + ax * 0.034, c1 - ax * 0.036], [0.016, 0.016], RUBBER, (0, 0, 0.5, 0), 8)
    M.T = T
    return M


def stump(seed=29, r=0.27, h=0.34):
    """Felled in the summer: the cut face greying, moss at its rim, a fringe of sprouts."""
    rng = np.random.default_rng(seed)
    sk = t.Skeleton()
    d = np.array((0, 0, 1.0))
    root = sk.add((0, 0, 0), -1, d, 0, 0, t.perp(d, rng), True, "keep")
    sk.shoot(root, d, 6, h / 6, 0, 0, rng, True, wobble=0.0, tag="keep")
    T = t.compact(sk)
    T["R"] = np.full(len(T["P"]), r)
    T["main"] = np.array([k[0] if k else -1 for k in T["kids"]])
    T["axes"] = t.axes(T)
    M = t.Mesh()
    X = np.stack([np.zeros(16), np.zeros(16), np.linspace(-0.2, h, 16)], 1)
    n = 72
    th = np.arange(n + 1) / n * 2 * math.pi
    la, lw = np.sort(rng.uniform(0, 6.28, 7)), rng.uniform(0.6, 1.3, 7)
    G = np.zeros((16, n + 1, 3))
    for k in range(16):
        z = max(X[k, 2], -0.04)
        lob = sum(w * np.exp(-(np.angle(np.exp(1j * (th - q))) / 0.28) ** 2) for q, w in zip(la, lw))
        F1 = 0.70 * math.exp(-max(z, 0) / 0.12) + 0.24 * math.exp(-max(z, 0) / 0.5)
        c3 = np.stack([np.cos(th) * 1.3, np.sin(th) * 1.3, np.full(n + 1, z)], 1)
        rr = r * (1 + F1 * (0.35 + 0.95 * lob)) * (1 + 0.05 * t.fbm3(c3, seed, 3, 1.4))
        G[k] = np.stack([np.cos(th) * rr, np.sin(th) * rr, np.full(n + 1, X[k, 2] + 0.02 * np.cos(th - 1.0) * (k / 15.0) ** 2)], 1)
    G[:, n] = G[:, 0]
    dth = np.gradient(G, axis=1)
    dth[:, 0] = dth[:, n] = G[:, 1] - G[:, n - 1]
    nn = t.unit(np.cross(dth, np.gradient(G, axis=0)))
    if float((nn * (G - X[:, None])).sum()) < 0:
        nn = -nn
    f = np.concatenate([t.stitch(k * (n + 1), n, (k + 1) * (n + 1), n) for k in range(15)])
    uv = np.stack([np.broadcast_to(np.arange(n + 1) / n * 2, (16, n + 1)), np.broadcast_to(X[:, 2:3] / 2.26 * 1.3, (16, n + 1))], -1)
    M.add(G.reshape(-1, 3), nn.reshape(-1, 3), uv.reshape(-1, 2), np.tile((0.0, 1.0, 0.45, 0.3), (16 * (n + 1), 1)), f, BARK)
    rim = G[15, :n]                                          # the sawn face, a felling step across it
    c = rim.mean(0)
    rings = [c + (rim - c) * q for q in (1.0, 0.985, 0.8, 0.55, 0.3)]
    vs = []
    for qi, (ring, q) in enumerate(zip(rings, (1.0, 0.985, 0.8, 0.55, 0.3))):
        g = ring.copy()
        g[:, 2] += 0.004 * (qi > 0) + np.where(g[:, 0] > 0.42 * r, 0.018, 0.0) * (qi > 0) + 0.003 * t.fbm3(g * 9, 5, 2, 1.0)
        vs.append(g)
    V = np.concatenate(vs + [[c + np.array((0, 0, 0.004))]])
    f = []
    for a in range(4):
        for i in range(n):
            j = (i + 1) % n
            f += [(a * n + i, a * n + j, (a + 1) * n + j), (a * n + i, (a + 1) * n + j, (a + 1) * n + i)]
    f += [(4 * n + i, 4 * n + (i + 1) % n, 5 * n) for i in range(n)]
    far = np.abs(rim - c)[:, :2].max()
    uvc = 0.5 + (V[:, :2] - c[:2]) / (2 * far) * 0.97
    M.add(V, np.tile((0, 0, 1.0), (len(V), 1)), uvc, np.tile((0, 0, 0.5, 0), (len(V), 1)), f, CUT)
    for k in range(17):                                      # sprouts from just under the cut
        a = rng.uniform(0, 6.28) if k % 3 else rng.normal(2.0, 0.4)
        z = rng.uniform(0.08, h - 0.03)
        p = np.array((math.cos(a) * r * 1.0, math.sin(a) * r * 1.0, z))
        d = t.unit(np.array((math.cos(a) * 0.6, math.sin(a) * 0.6, rng.uniform(0.7, 1.6))))
        pts = [p - d * 0.04]
        for s in range(int(rng.integers(3, 9))):
            pts.append(pts[-1] + d * 0.085)
            d = t.unit(d + np.array((0, 0, 0.10)) + rng.normal(0, 0.09, 3))
        X2 = np.array(pts)
        tt, a1, b1 = t.frames(X2)
        V, N, UV, C, F, st = t.ring_block(M, X2, a1, b1, np.linspace(0.005, 0.0022, len(X2)), np.full(len(X2), 4), tt, BARK,
                                          lambda Y, q, s, ft: np.tile((1.0, 0, 0.7, 0.2), (len(Y), 1)), 0.5, np.zeros(len(X2)), 0.0, 2.0)
        M.add(V, N, UV, C, F, BARK)
    M.T = {"P": np.array([[0, 0, h]]), "R": np.array([r])}
    return M


def birch(seed=41, h=11.5):
    rng = np.random.default_rng(seed)
    sk = t.Skeleton()
    bole(sk, rng, h * 0.80, (0.02, 0.0), 0.02, 0.14)
    for i in range(int(2.3 / 0.14), len(sk.pos)):
        sk.alive_l[i] = True
    M1 = envelope(rng, 3600, h, 2.4, 2.1, 2.1, 2.1, seed, 0.22, 2.2, 2.2, 0.30)
    t.grow(sk, M1, dict(L=0.15, see=4.6, cone=52, occ=0.36, lam=.58, alpha=2.5, xi=.35, eta=.16, nmax=3, angle=44, wob=.06, shed=.08, budlife=6, twist=.7, dieback=.03), rng, 7, 1)
    M2 = envelope(rng, 20000, h + 0.4, 2.0, 2.45, 2.45, 2.45, seed, 0.22, 1.8, 1.8, 0.30)
    t.grow(sk, M2, dict(L=0.105, see=3.4, cone=55, occ=0.185, lam=.52, alpha=3.0, xi=.28, eta=-.10, nmax=4, angle=42, wob=.05, shed=.0, budlife=9, twist=.5, dieback=.05), rng, 6, 8)
    T = t.compact(sk)
    t.thicken(T, tip=0.0015, per_m=0.8e-5, dbh=0.19)
    t.settle(T, rng, sag=2.6, zig=0.02)
    M = t.skin(T, rng, BARK, scars=0, flare=0.6, lobes=5, young=(0.030, 0.012), foot_h=0.8, trunk_sides=36, trunk_step=0.05, bole_top=5.0)
    M.T = T
    return M


def cherry(seed=52, h=5.7, rad=2.7, z0=1.45, n2=15000, occ2=0.175):
    rng = np.random.default_rng(seed)
    sk = t.Skeleton()
    top = bole(sk, rng, z0, (0.05, 0.03), 0.04, 0.12)
    base = rng.uniform(0, 6.28)
    for k in range(6):
        a, el = base + k * 2.399 + rng.normal(0, .2), math.radians(rng.uniform(38, 60))
        sk.shoot(top - int(rng.integers(0, 4)), (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)), 3, 0.14, 1, 0, rng, False, bend=0.02, wobble=.05, tag="keep")
    M1 = envelope(rng, 2600, h, z0, rad, rad, rad, seed, 0.22, z0, z0, 0.55)
    t.grow(sk, M1, dict(L=0.14, see=5.0, cone=52, occ=0.32, lam=.56, alpha=2.3, xi=.4, eta=.10, nmax=3, angle=52, wob=.09, shed=.1, budlife=3, twist=.7, dieback=.12), rng, 8, 1)
    M2 = envelope(rng, n2, h + .2, z0 - .1, rad + .2, rad + .2, rad + .2, seed, 0.22, z0 - .1, z0 - .1, 0.55)
    t.grow(sk, M2, dict(L=0.09, see=3.4, cone=55, occ=occ2, lam=.52, alpha=3.0, xi=.3, eta=.03, nmax=3, angle=55, wob=.08, shed=.0, budlife=9, twist=.5, dieback=.1), rng, 6, 9)
    T = t.compact(sk)
    t.thicken(T, tip=0.0019, dbh=0.21 * (rad / 2.7) ** 0.8)
    t.settle(T, rng, zig=0.03)
    M = t.skin(T, rng, BARK, scars=3, flare=0.8, lobes=5, young=(0.024, 0.009), foot_h=0.4, trunk_sides=40, trunk_step=0.04)
    M.T = T
    return M


def lean(seed=73):
    """The plane at the hole's edge, as it stood: its root plate torn loose. The level turns the whole thing 24 degrees."""
    M = street_plane(seed, h=10.6, zc=3.0, rr=3.7, rh=3.7, rl=3.7, dbh=.37, road=3.0, pave=3.0, fruit=60, leaves=30, scars=5)
    T = M.T
    rng = np.random.default_rng(seed + 1)
    # roots: off the foot in all directions, forking, snapped where they left the ground; the plate keeps clods between them
    for k in range(13):
        a = k / 13 * 2 * math.pi + rng.normal(0, 0.14)
        p = np.array((math.cos(a) * 0.12, math.sin(a) * 0.12, 0.10))
        d = t.unit(np.array((math.cos(a), math.sin(a), -0.20)))
        r0 = rng.uniform(0.045, 0.085)
        root(M, p, d, r0, rng.uniform(1.3, 2.7), rng, 0)
    plate(M, rng)
    return M


def root(M, p, d, r0, ln, rng, lev):
    n = max(4, int(ln / 0.14))
    pts, rs = [p], [r0 * 1.5]
    flat = d.copy()
    for k in range(n):
        flat = t.unit(flat + rng.normal(0, 0.13, 3) * np.array((1, 1, 0.8)) + np.array((0, 0, -0.03 if k < 3 else 0.02)))
        pts.append(pts[-1] + flat * ln / n)
        rs.append(r0 * (1 - 0.72 * ((k + 1) / n) ** 0.8))
        if lev < 2 and k > 1 and rng.random() < 0.34:
            s = t.unit(flat + t.perp(flat, rng) * rng.uniform(0.5, 0.9))
            root(M, pts[-1], s, rs[-1] * rng.uniform(0.35, 0.7), ln * rng.uniform(0.2, 0.5), rng, lev + 1)
    X, r = np.array(pts), np.array(rs)
    if lev == 0:
        X, r = t.curve(X, r, lambda q: 0.09)
    tt, a, b = t.frames(X)
    ns = np.array([t.sides_for(q) for q in r])
    V, N, UV, C, F, st = t.ring_block(M, X, a, b, r, ns, tt, BARK, lambda Y, q, s, ft: np.tile((0.0, 1.0, 0.35, 0.8), (len(Y), 1)), 0.5, np.zeros(len(X)),
                                      rng.uniform(0, 5), 2.0)
    M.add(V, N, UV, C, F, BARK)


def plate(M, rng, R=1.45, nr=14, na=72):
    """The clod of earth the roots hold: a ragged lens, 0.5 m thick at the foot."""
    q = int(rng.integers(1 << 30))
    for top in (True, False):
        G = np.zeros((nr + 1, na + 1, 3))
        for j in range(nr + 1):
            f = j / nr
            a = np.arange(na + 1) / na * 2 * math.pi
            e = np.stack([np.cos(a), np.sin(a), np.zeros(na + 1)], 1)
            edge = R * (1 + 0.22 * t.fbm3(e, q, 4, 1.7))
            rad = edge * f
            p = e * rad[:, None]
            lump = 0.055 * t.fbm3(np.stack([p[:, 0], p[:, 1], np.full(na + 1, 0.0 if top else 3.0)], 1) * 2.6, q + 1, 4, 1.0) * min(1, 3 * f)
            z = (0.05 * (1 - f) - 0.03 + lump * 0.6) if top else (-0.58 * (1 - f ** 1.7) - 0.05 + 2.2 * lump)
            if j == nr:
                z = np.full(na + 1, -0.05)
            p[:, 2] = z
            G[j] = p
        G[:, na] = G[:, 0]
        n = t.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)) + 1e-9)
        if (n[..., 2].mean() < 0) == top:
            n = -n
        f = []
        for j in range(nr):
            for i in range(na):
                a, b = j * (na + 1) + i, (j + 1) * (na + 1) + i
                f += [(a, b, b + 1), (a, b + 1, a + 1)] if top else [(a, b + 1, b), (a, a + 1, b + 1)]
        M.add(G.reshape(-1, 3), n.reshape(-1, 3), G.reshape(-1, 3)[:, :2] / 1.2, np.tile((0, 0, 0.4, 0.6 if not top else 0.2), (G.shape[0] * G.shape[1], 1)), f, SOIL)


TREES = {
    "PlaneA": lambda: street_plane(3, h=11.4, zc=3.1, dbh=.36, limbs=5),
    "PlaneB": lambda: street_plane(8, h=10.6, zc=2.9, dbh=.31, limbs=5, rl=3.7, rr=3.9),
    "PlaneC": lambda: street_plane(21, h=12.9, zc=3.4, dbh=.44, limbs=5, rl=4.4, rr=4.7, n2=25000, fruit=90, scars=8),
    "PlaneD": lambda: street_plane(34, h=9.6, zc=3.0, dbh=.33, limbs=6, rl=3.5, rr=3.6, reduced=True, fruit=30, leaves=40, scars=8),
    "PlaneE": lambda: street_plane(55, h=11.0, zc=3.3, dbh=.33, limbs=4, rl=4.0, rr=4.4, lean=(0.05, -0.11)),
    "PlanePollard": pollard,
    "PlaneYoung": young,
    "PlaneStump": stump,
    "PlaneEstateA": lambda: street_plane(91, h=15.0, zc=2.6, rr=5.6, rh=5.6, rl=5.6, dbh=.56, limbs=6, road=2.5, pave=2.5, n1=6500, n2=30000, fruit=110,
                                         leaves=40, occ=(0.55, 0.31), L=(0.22, 0.145), flare=1.1, years=(15, 7), fine=0.68),
    "PlaneEstateB": lambda: street_plane(104, h=13.2, zc=2.3, rr=5.0, rh=5.0, rl=5.2, dbh=.47, limbs=5, road=2.3, pave=2.3, n1=6000, n2=28000, fruit=90,
                                         leaves=40, occ=(0.53, 0.30), L=(0.21, 0.14), lean=(0.09, 0.03), years=(14, 7), fine=0.72),
    "PlaneLean": lean,
    "Birch": birch,
    "Cherry": cherry,
}
BARKS = {"Birch": "M_Plant_BirchBark", "Cherry": "M_Plant_CherryBark"}


def mirrored(M):
    """The same tree the other way round along the street, as a mesh of its own (a negative scale in the level would turn the
    normals of the two-sided leaves over). The bark's u runs backwards too, so its relief stays relief."""
    k = np.array((-1.0, 1.0, 1.0))
    M.v, M.n = [v * k for v in M.v], [n * k for n in M.n]
    M.uv = [np.stack([1.0 - q[:, 0], q[:, 1]], 1) if (s != LEAF).all() else q for q, s in zip(M.uv, M.m)]
    M.f = [f[:, ::-1] for f in M.f]
    if hasattr(M, "trunk"):
        M.trunk["X"] = M.trunk["X"] * k
    return M


def make(name):
    M = mirrored(TREES[name[:-1]]()) if name.endswith("m") else TREES[name]()
    slots = [BARKS.get(name, SLOTS[0])] + SLOTS[1:]
    # only the slots this tree uses
    used = sorted({int(m) for a in M.m for m in np.unique(a)})
    remap = {u: i for i, u in enumerate(used)}
    M.m = [np.vectorize(remap.get)(a) for a in M.m]
    ob = t.to_object(M, "SM_Plant_" + name, [slots[u] for u in used])
    return ob, M


def collision(ob, M, name):
    """An eight-sided post round the bole; the crown lets everything through."""
    T = M.T
    if name == "PlaneStump":
        X, r, top = [np.array((0, 0, -0.2)), np.array((0, 0, 0.35))], [0.36, 0.29], 0.35
    else:
        g = M.trunk
        k = len(g["X"]) - 1
        z1 = min(3.2, g["X"][k][2])
        j = int(np.argmin(np.abs(g["X"][:, 2] - z1)))
        X, r = [g["X"][0], g["X"][j]], [g["r"][0] * 1.12, g["r"][j] * 1.02]
    v, f = [], []
    for c, q in zip(X, r):
        v += [(c[0] + q * math.cos(a * math.pi / 4), c[1] + q * math.sin(a * math.pi / 4), c[2]) for a in range(8)]
    f = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(7, -1, -1)), tuple(range(8, 16))]
    me = bpy.data.meshes.new("UCX_%s_00" % ob.name)
    me.from_pydata(v, [], f)
    c = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(c)
    return c


def export(ob, extra=()):
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in (ob, *extra):
        o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_triangles=False, use_tspace=False, add_leaf_bones=False,
                             bake_anim=False, colors_type='LINEAR')
    return os.path.getsize(path)


# ------------------------------------------------------------------ review
def tex_node(nt, name, colour, uv, scale=None):
    p = os.path.join(OUT, "textures", name + ".png")
    n = nt.nodes.new("ShaderNodeTexImage")
    if os.path.exists(p):
        n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    if uv is not None:
        nt.links.new(uv, n.inputs["Vector"])
    return n


def review_materials():
    """Close to what td_ue_trees.py builds in Unreal: enough to judge form and bark."""
    for m in bpy.data.materials:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bs.outputs[0], out.inputs[0])
        col = nt.nodes.new("ShaderNodeVertexColor")
        col.layer_name = "Col"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(col.outputs[0], sep.inputs[0])
        bs.inputs["Roughness"].default_value = 0.8
        kind = m.name.split(".")[0].replace("M_Plant_", "")
        if kind in ("PlaneBark", "BirchBark", "CherryBark"):
            uv = nt.nodes.new("ShaderNodeUVMap")
            a = tex_node(nt, "T_Plant_%s_BC" % kind, True, uv.outputs[0])
            b = tex_node(nt, "T_Plant_BarkFoot_BC", True, uv.outputs[0])
            nn = tex_node(nt, "T_Plant_%s_N" % kind, False, uv.outputs[0])

            def mix(f, x, y):
                k = nt.nodes.new("ShaderNodeMix")
                k.data_type = "RGBA"
                nt.links.new(f, k.inputs[0])
                nt.links.new(x, k.inputs[6])
                if isinstance(y, tuple):
                    k.inputs[7].default_value = (*y, 1)
                else:
                    nt.links.new(y, k.inputs[7])
                return k.outputs[2]
            twig = {"PlaneBark": (0.085, 0.072, 0.05), "BirchBark": (0.045, 0.028, 0.022), "CherryBark": (0.06, 0.036, 0.03)}[kind]
            c = mix(sep.outputs[1], a.outputs[0], b.outputs[0])
            c = mix(sep.outputs[0], c, twig)
            nt.links.new(c, bs.inputs["Base Color"])
            inv = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(nn.outputs[0], inv.inputs[0])
            g = nt.nodes.new("ShaderNodeMath")
            g.operation = "SUBTRACT"
            g.inputs[0].default_value = 1.0
            nt.links.new(inv.outputs[1], g.inputs[1])
            cb = nt.nodes.new("ShaderNodeCombineColor")
            nt.links.new(inv.outputs[0], cb.inputs[0])
            nt.links.new(g.outputs[0], cb.inputs[1])
            nt.links.new(inv.outputs[2], cb.inputs[2])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(cb.outputs[0], nm.inputs["Color"])
            st = nt.nodes.new("ShaderNodeMath")
            st.operation = "SUBTRACT"
            st.inputs[0].default_value = 1.0
            nt.links.new(sep.outputs[0], st.inputs[1])
            nt.links.new(st.outputs[0], nm.inputs["Strength"])
            nt.links.new(nm.outputs[0], bs.inputs["Normal"])
        elif kind in ("Leaf", "CutWood"):
            uv = nt.nodes.new("ShaderNodeUVMap")
            a = tex_node(nt, "T_Plant_%s_BC" % ("PlaneLeaf" if kind == "Leaf" else kind), True, uv.outputs[0])
            nt.links.new(a.outputs[0], bs.inputs["Base Color"])
        else:
            bs.inputs["Base Color"].default_value = {"Fruit": (0.11, 0.075, 0.04, 1), "Soil": (0.05, 0.038, 0.028, 1), "Stake": (0.17, 0.14, 0.10, 1),
                                                     "Grille": (0.03, 0.03, 0.032, 1), "Gravel": (0.16, 0.14, 0.12, 1),
                                                     "Kerb": (0.2, 0.2, 0.19, 1)}.get(kind, (0.02, 0.02, 0.02, 1))


def review(path, ob, az=20.0, dist=17.0, height=1.8, look=5.0, lens=28.0, size=(960, 960), samples=48, grey=True):
    review_materials()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.68, 0.76, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 1.6, 0.05
    sun.rotation_euler = (math.radians(52), 0, math.radians(35))
    sc.collection.objects.link(sun)
    me = bpy.data.meshes.new("G")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("G", me)
    gm = bpy.data.materials.new("Ground")
    gm.diffuse_color = (0.2, 0.2, 0.2, 1)
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.16, 0.155, 1)
    me.materials.append(gm)
    sc.collection.objects.link(g)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    a = math.radians(az)
    from mathutils import Vector
    loc = Vector((math.sin(a) * dist, -math.cos(a) * dist, height))
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, look)) - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.clip_start = lens, 0.02
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "OPTIX"
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == "OPTIX"
        sc.cycles.device = "GPU"
    except Exception as e:  # noqa
        print("no OptiX:", e)
    sc.cycles.samples, sc.cycles.use_denoising = samples, False
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["export"]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if argv[0] == "export":
        out = {}
        for name in argv[1:] or list(TREES) + ["Plane%sm" % c for c in "ABCDE"]:
            ob, M = make(name)
            col = collision(ob, M, name)
            size = export(ob, (col,))
            b = np.array([v.co for v in ob.data.vertices])
            out[name] = {"tris": len(ob.data.polygons), "mb": round(size / 1e6, 1), "min": b.min(0).round(2).tolist(), "max": b.max(0).round(2).tolist(),
                         "slots": [m.name for m in ob.data.materials]}
            for o in list(bpy.data.objects):
                bpy.data.objects.remove(o)
            print("[tree]", name, out[name])
        print("@@JSON@@" + json.dumps(out))
    else:
        ob, M = make(argv[2])
        k = [float(q) for q in argv[3:]]
        review(argv[1], ob, *k)
        print("@@JSON@@" + json.dumps({"tris": len(ob.data.polygons)}))


if __name__ == "__main__":
    main()
