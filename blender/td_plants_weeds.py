# ==========================================================================
#  THE DROP  -  what grows where nobody weeds, and what stands in the back gardens in winter (Blender 5.3)
#    blender -b --factory-startup -P blender/td_plants_weeds.py -- export [name ...]   ->  export/plants/SM_Plant_*.fbx
#    blender -b --factory-startup -P blender/td_plants_weeds.py -- turf   ->  export/plants/textures/T_Plant_Turf_{BC,N}.png (2 m, tiling)
#  Metres, on z = 0. What grows against a wall has the wall at y = 0 and stands out from it to -Y (Unreal local +Y).
#    GrassFootA, B, C   a metre of grass and weeds in the angle of wall and pavement;  GrassKerb  sparse, for kerb joints and post feet
#    Dandelion          one rosette;  MossJointA, B  1.2 m of moss along a paving joint (along X);  MossPad  a cushion for a wall's foot
#    BuddleiaA, B       the shrub of gutters, stacks and waste ground, half its leaves gone, last summer's flowers brown
#    IvyA, B, IvyEdge   1.6 m of ivy on a wall;  Bramble  2.6 m of it, arching out from a fence
#    LawnA, B           1.5 m of tufts that break up a garden's lawn;  RoughA, B  2 m of long dead grass, dock and hogweed stalks
#    SwardA, B, C       one square metre of the estate's lawn blade by blade, edge to edge with its neighbours;  SwardThin  the same where it is
#                       trodden;  SwardLong  where the mower does not reach (material M_Plant_Sward: its colour runs on over the squares)
#    Hedge              one metre of privet, 0.55 m deep;  ConiferA  a garden cypress;  Apple  a fruit tree, bare
#  M_Plant_Green takes its colour from the vertex colour (stored as a square root for its dark end); wood is M_Plant_PlaneBark's young bark.
#  M_Plant_Dandelion is the picture of the plane leaves (T_Plant_PlaneLeaf), laid along a leaf's long vein and tinted by the vertex colour.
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
import td_tree_planes as tp  # noqa: E402

GREEN, BARK, LEAF = 0, 1, 2
MATS = ["M_Plant_Green", "M_Plant_PlaneBark", "M_Plant_Dandelion"]
SWARD = "M_Plant_Sward"
UP = np.array((0, 0, 1.0))
LIVE, DARK, STRAW, DEAD = np.array((0.070, 0.095, 0.024)), np.array((0.026, 0.040, 0.012)), np.array((0.27, 0.205, 0.105)), np.array((0.12, 0.078, 0.042))


def enc(c, a=0.0):
    c = np.sqrt(np.clip(c, 0, 1))
    return np.array((c[0], c[1], c[2], a))


def ribbon(M, p, az, L, w, th0, bend, c0, c1, segs=3, shape=None, up_mix=0.65, roll=0.0):
    """A blade or a strap leaf: from p towards azimuth az, th0 its angle from upright at the foot, bend what it adds to the tip.
    shape: half width at each of the segs + 1 rows (0 at the tip closes it to a point); c0 to c1 its colour from foot to tip."""
    h = np.array((math.cos(az), math.sin(az), 0.0))
    s = np.array((-math.sin(az), math.cos(az), 0.0))
    q = np.asarray(p, float).copy()
    rows, dirs = [q.copy()], []
    for k in range(segs):
        th = th0 + bend * (k + 0.5) / segs
        d = h * math.sin(th) + UP * math.cos(th)
        dirs.append(d)
        q = q + d * L / segs
        rows.append(q.copy())
    dirs.append(dirs[-1])
    if shape is None:
        shape = [w * (1 - (k / segs) ** 2) for k in range(segs + 1)]
    v, n, c, f = [], [], [], []
    for k in range(segs + 1):
        side = s * math.cos(roll) + np.cross(dirs[k], s) * math.sin(roll)
        nn = t.unit(np.cross(side, dirs[k]) * (1 if np.cross(side, dirs[k])[2] >= 0 else -1) * (1 - up_mix) + UP * up_mix)
        col = enc(c0 + (c1 - c0) * (k / segs))
        if shape[k] <= 1e-5:
            v.append(rows[k]); n.append(nn); c.append(col)
        else:
            v += [rows[k] - side * shape[k], rows[k] + side * shape[k]]; n += [nn, nn]; c += [col, col]
    i = 0
    for k in range(segs):
        a = 1 if shape[k] <= 1e-5 else 2
        b = 1 if shape[k + 1] <= 1e-5 else 2
        if a == 2 and b == 2:
            f += [(i, i + 1, i + 3), (i, i + 3, i + 2)]
        elif a == 2:
            f.append((i, i + 1, i + 2))
        elif b == 2:
            f.append((i, i + 2, i + 1))
        i += a
    V, F, N = np.array(v), np.array(f), np.array(n)          # the faces look the way their normals do
    turn = (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F[:, 0]]).sum(1) < 0
    F[turn] = F[turn][:, ::-1]
    M.add(V, N, np.zeros((len(v), 2)), c, F, GREEN)
    return rows[-1]


def grass(M, rng, p, n, hgt, spread=0.03, live=0.55, flop=1.0, segs=3, wide=0.0024, wall=False):
    """A tuft: n blades from a crown spread wide, some green, some straw, all bent over by the rain."""
    for _ in range(n):
        az = rng.uniform(0, 2 * math.pi) if not wall else rng.normal(-math.pi / 2, 0.95)
        L = hgt * rng.uniform(0.45, 1.15)
        tint = rng.uniform(0.75, 1.25)
        c1 = (LIVE if rng.random() < live else STRAW * rng.uniform(0.5, 1.0)) * tint
        c0 = DARK * 0.9 if c1[1] < 0.15 else STRAW * 0.3
        q = np.asarray(p, float) + np.array((rng.normal(0, spread), rng.normal(0, spread * (0.4 if wall else 1.0)) * 1.0, -0.004))
        if wall:
            q[1] = min(q[1], -0.003)
        ribbon(M, q, az, L, wide * rng.uniform(0.7, 1.4), rng.uniform(0.05, 0.55), rng.uniform(0.3, 1.7) * flop, c0, c1, segs)


def dandelion(M, rng, p, r=0.12, wall=False):
    k = int(rng.integers(8, 13))
    for i in range(k):
        az = i / k * 2 * math.pi + rng.normal(0, 0.2)
        if wall and math.sin(az) > 0.25:
            continue
        L = r * rng.uniform(0.6, 1.2)
        w = L * 0.115
        g = np.array((0.050, 0.082, 0.020)) * rng.uniform(0.7, 1.3)
        if rng.random() < 0.2:
            g = np.array((0.14, 0.10, 0.035))
        sh = [w * 0.25, w * 0.55, w * 0.35, w * 0.9, w * 0.55, w * 1.25, w * 0.9, 0.0]      # the teeth point back
        ribbon(M, np.asarray(p, float) + np.array((0, 0, 0.006)), az, L, w, rng.uniform(0.95, 1.35), rng.uniform(0.15, 0.55), g * 0.6 + np.array((0.03, 0.012, 0.01)), g, 7, sh, 0.7)


def broadleaf(M, rng, p, d, n, L, w, col, droop=0.0, lobes=0, cup=0.12):
    """A small leaf from p along d, facing n: lance-shaped, or five-pointed for ivy."""
    d = t.unit(np.asarray(d, float))
    n = t.unit(np.asarray(n, float) - d * np.dot(n, d))
    s = np.cross(d, n)
    if lobes:
        P2 = [(0, 0), (0.30, 0.04), (0.52, 0.30), (0.30, 0.46), (0.34, 0.66), (0, 1.0), (-0.34, 0.66), (-0.30, 0.46), (-0.52, 0.30), (-0.30, 0.04)]
        mid = (0.0, 0.34)
        v = [np.asarray(p) + d * mid[1] * L - n * cup * 0.35 * L] + [np.asarray(p) + s * x * w + d * y * L + n * (-cup * abs(x) * L) for x, y in P2]
        f = [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)]
    else:
        P2 = [(0, 0), (0.5, 0.35), (0.34, 0.72), (0, 1.0), (-0.34, 0.72), (-0.5, 0.35)]
        v = [np.asarray(p) + s * x * w + d * y * L + n * (cup * abs(x) * w * 2) - UP * droop * L * y * y for x, y in P2]
        f = [(0, 1, 5), (1, 2, 4), (1, 4, 5), (2, 3, 4)]
    c = enc(col * rng.uniform(0.75, 1.25))
    nn = t.unit(n * 0.8 + UP * 0.2)
    if np.dot(np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]]), nn) < 0:
        f = [q[::-1] for q in f]
    M.add(v, np.tile(nn, (len(v), 1)), np.zeros((len(v), 2)), np.tile(c, (len(v), 1)), f, GREEN)


def stem(M, X, r0, r1, col=0.5, n=5):
    X = np.asarray(X, float)
    tt, a, b = t.frames(X)
    r = np.linspace(r0, r1, len(X))
    ns = np.array([max(3, min(n, t.sides_for(q))) for q in r])
    V, N, UV, C, F, st = t.ring_block(M, X, a, b, r, ns, tt, BARK, lambda Y, q, s, ft: np.tile((1.0, 0, col, 0.2), (len(Y), 1)), col, np.zeros(len(X)), 0.0, 2.0)
    M.add(V, N, UV, C, F, BARK)


def grow_line(rng, p, d, n, l, up=0.0, wob=0.08):
    X, d = [np.asarray(p, float)], t.unit(np.asarray(d, float))
    for _ in range(n):
        d = t.unit(d + UP * up + rng.normal(0, wob, 3))
        X.append(X[-1] + d * l)
    return np.array(X), d


# ------------------------------------------------------------------ the pieces
def grass_foot(seed, n=17, hgt=0.12, dand=3, length=1.0):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    for _ in range(n):
        x = np.clip(rng.normal(0, 0.33), -0.5, 0.5) * length if rng.random() < 0.5 else rng.uniform(-0.5, 0.5) * length
        grass(M, rng, (x, -0.008, 0), int(rng.integers(9, 26)), hgt * rng.uniform(0.5, 1.6), 0.018, 0.6, wall=True)
    for _ in range(dand):
        dandelion(M, rng, (rng.uniform(-0.45, 0.45) * length, -0.035, 0), rng.uniform(0.07, 0.15), wall=True)
    for _ in range(int(rng.integers(1, 4))):                 # a dead stalk or two of last summer's willowherb
        X, d = grow_line(rng, (rng.uniform(-0.45, 0.45) * length, -0.02, 0), (rng.normal(0, .15), -0.18, 1), int(rng.integers(4, 9)), 0.055, 0, 0.06)
        for k in range(len(X) - 1):
            ribbon(M, X[k], rng.uniform(0, 6.28), 0.058, 0.0016, 0.1, 0, DEAD, DEAD, 1)
        stem(M, X, 0.0019, 0.0009, 0.4, 3)
    return M


def grass_kerb(seed=14):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    for _ in range(7):
        grass(M, rng, (rng.uniform(-0.45, 0.45), rng.normal(0, 0.012), 0), int(rng.integers(6, 15)), 0.055 * rng.uniform(0.6, 1.6), 0.010, 0.65)
    dandelion(M, rng, (rng.uniform(-0.3, 0.3), 0, 0), 0.075)
    return M


# T_Plant_PlaneLeaf holds four leaves. For three of them: where the quarter begins (row, column), the rows of its long vein from the foot to the tip and the
# columns there (pixels of 2048), and how bright that quarter is on the average (linear)
VEINS = {"green": ((1024, 1024), (1015, 907, 799, 691, 583, 475, 367, 259, 150), (509, 510, 510, 520, 521, 526, 521, 525, 530), (0.2221, 0.1596, 0.0519)),
         "brown": ((1024, 0), (1015, 907, 799, 691, 583, 475, 367, 259, 150), (509, 512, 512, 516, 515, 524, 526, 527, 533), (0.1455, 0.0729, 0.0362)),
         "straw": ((0, 0), (1015, 915, 815, 715, 615, 515, 415, 315, 215), (513, 515, 510, 512, 513, 508, 509, 516, 520), (0.2401, 0.1428, 0.0623))}


def toothed_leaf(M, rng, p, az, L, th0, bend, foot, blade, pic="green", broad=1.0):
    """A leaf of the dandelion from the crown p towards azimuth az: lobes that point back to the crown, folded a little along its midrib.
    th0 is its angle from upright at the crown, bend what it adds to the tip; foot and blade are the colours it should have there."""
    (y0, x0), rows, cols, mean = VEINS[pic]
    h, s = np.array((math.cos(az), math.sin(az), 0.0)), np.array((-math.sin(az), math.cos(az), 0.0))
    A = np.linspace(0, 1, 41)
    th = th0 + bend * (A[1:] + A[:-1]) / 2
    Q = np.asarray(p, float) + np.concatenate([np.zeros((1, 3)), np.cumsum((h * np.sin(th)[:, None] + UP * np.cos(th)[:, None]) * L / 40, 0)])
    mirror, fold, sway = rng.choice((-1.0, 1.0)), rng.uniform(0.12, 0.42), rng.normal(0, 0.05) * L
    lobes = int(rng.integers(4, 6))
    foot, blade = np.asarray(foot) / mean, np.asarray(blade) / mean
    for side in (-1.0, 1.0):
        at = np.linspace(0.19, 0.76, lobes + 1) + rng.normal(0, 0.012, lobes + 1)
        line = [(0.0, 0.0, 0.013), (0.12, 0.12, 0.016)]                         # along the midrib, along the leaf at the rim, half its width there
        for i in range(lobes):
            w, d = (0.060 + 0.085 * math.sin(math.pi * (0.22 + 0.62 * i / lobes))) * rng.uniform(0.75, 1.2), at[i + 1] - at[i]
            line += [(at[i], at[i], 0.022), (at[i] + 0.012, at[i] - rng.uniform(0.015, 0.045), w), (at[i] + 0.45 * d, at[i] + 0.42 * d, w * rng.uniform(0.50, 0.66))]
        w = rng.uniform(0.105, 0.140)
        line += [(at[-1], at[-1], 0.024), (at[-1] + 0.012, at[-1] - 0.02, w), (0.86, 0.86, w * 0.74), (0.95, 0.95, w * 0.36), (1.0, 1.0, 0.0)]
        v, uv, c = [], [], []
        for m, a, w in line:
            w *= broad
            for a_, w_ in ((m, 0.0), (a, w)):
                k = a_ * 40
                i = min(int(k), 39)
                q = Q[i] + (Q[i + 1] - Q[i]) * (k - i)
                d = t.unit(Q[i + 1] - Q[i])
                n = np.cross(s, d)
                n = n if n[2] >= 0 else -n
                q = q + s * (side * w_ * L * math.cos(fold) + sway * a_ * a_) + n * (w_ * L * math.sin(fold) + (rng.normal(0, 0.010) * L * min(1.0, w_ / 0.05) if w_ else 0.0))
                q[2] = max(q[2], 0.0035 + 0.02 * w_ * L)
                r = rows[0] + (rows[-1] - rows[0]) * a_
                x = np.interp(-r, [-z for z in rows], cols) + mirror * side * w_ * abs(rows[-1] - rows[0])
                v.append(q)
                uv.append(((x0 + x) / 2048.0, 1.0 - (y0 + r) / 2048.0))
                c.append(enc(foot + (blade - foot) * min(1.0, a_ / 0.34) ** 0.7, min(1.0, w_ * L / 0.025)))
        V, f = np.array(v), []
        for k in range(len(line) - 1):
            a, b, e, g = 2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1                 # rib, rib further on, rim further on, rim
            f += [(a, b, e), (a, e, g)] if k < len(line) - 2 else [(a, b, g)]
        F = np.array(f)
        N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        if N[:, 2].sum() < 0:
            F, N = F[:, ::-1], -N
        nn = np.zeros_like(V)
        for k in range(3):
            np.add.at(nn, F[:, k], N)
        nn = t.unit(t.unit(nn + UP * 1e-9) * 0.68 + UP * 0.32)
        M.add(V, nn, uv, c, F, LEAF)


def dandelion_one(seed=15, r=0.14):
    """The rosette as it stands in January: old leaves flat on the ground, some of them dying, young ones over them round a red crown."""
    M = t.Mesh()
    rng = np.random.default_rng(seed)
    turn = rng.uniform(0, 2 * math.pi)
    for ring, n, l0, l1, a0, a1, b0, b1 in ((0, 8, 0.80, 1.20, 1.36, 1.54, 0.02, 0.22), (1, 5, 0.52, 0.80, 1.05, 1.32, 0.15, 0.50), (2, 4, 0.20, 0.38, 0.50, 0.95, 0.20, 0.60)):
        for i in range(n):
            az = turn + (i + 0.5 * ring) / n * 2 * math.pi + rng.normal(0, 0.16)
            live = np.array((0.037, 0.062, 0.016)) * rng.uniform(0.75, 1.25)
            old = 0.0 if ring else rng.uniform(0, 0.55)
            pic, blade = "green", live * (1 - old) + np.array((0.100, 0.088, 0.026)) * old
            if ring == 0 and i in (2, 5):
                pic, blade = (("brown", np.array((0.085, 0.050, 0.026))), ("straw", np.array((0.160, 0.112, 0.052))))[i == 5]
            toothed_leaf(M, rng, (0.006 * math.cos(az), 0.006 * math.sin(az), 0.004 + 0.004 * ring), az, r * rng.uniform(l0, l1), rng.uniform(a0, a1), rng.uniform(b0, b1),
                         np.array((0.070, 0.036, 0.026)), blade, pic, rng.uniform(0.85, 1.15))
    grass(M, rng, (0.03, 0.02, 0), 9, 0.07, 0.03)
    return M


def moss_strip(seed, L=1.2, w=0.016, h=0.007, joint=True):
    """Moss along a joint: a lumpy bead that swells and dies away."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    nx, ny = int(L / 0.012), 7
    x = np.linspace(-L / 2, L / 2, nx)
    P = np.stack([x, x * 0, x * 0], 1)
    ww = w * np.clip(0.55 + 0.75 * t.fbm3(P, seed, 4, 9.0), 0.0, 1.8) * np.clip((L / 2 - np.abs(x)) / 0.06, 0, 1)
    v = np.linspace(-1, 1, ny)
    X, V = np.meshgrid(x, v)
    Y = V * ww[None, :] + 0.25 * w * t.fbm3(np.stack([X, V, X * 0], -1), seed + 1, 3, 22.0)
    lump = 0.75 + 0.45 * t.fbm3(np.stack([X, Y, X * 0], -1), seed + 2, 3, 55.0)
    Z = h * np.sqrt(np.clip(1 - V ** 2, 0, 1)) * lump * np.clip(ww / w, 0, 1)[None, :] - 0.0012
    grid(M, X, Y, Z, rng, seed)
    return M


def grid(M, X, Y, Z, rng, seed, c0=(0.024, 0.034, 0.010), c1=(0.074, 0.088, 0.024)):
    G = np.stack([X, Y, Z], -1)
    n = t.unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)) + 1e-12)
    if n[..., 2].mean() < 0:
        n = -n
    k = np.clip(0.45 + 0.4 * t.fbm3(G, seed + 5, 3, 30.0) + 0.25 * t.fbm3(G, seed + 6, 2, 4.0), 0, 1)[..., None]
    c = np.sqrt(np.array(c0) * (1 - k) + np.array(c1) * k)
    c = np.concatenate([c, np.zeros_like(c[..., :1])], -1)
    ny, nx = X.shape
    f = []
    fw = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])[2] > 0 if True else True
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            q = [(a, a + 1, a + nx + 1), (a, a + nx + 1, a + nx)]
            f += q if fw else [(p[0], p[2], p[1]) for p in q]
    M.add(G.reshape(-1, 3), n.reshape(-1, 3), G.reshape(-1, 3)[:, :2], c.reshape(-1, 4), f, GREEN)


def moss_pad(seed=23):
    """A cushion 0.5 m along a wall's foot, creeping up it and out over the slab."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    u, v = np.meshgrid(np.linspace(-1, 1, 44), np.linspace(-1, 1, 22))
    P = np.stack([u, v, u * 0], -1)
    m = np.clip(1.0 - np.sqrt(u ** 2 + v ** 2) + 0.38 * t.fbm3(P, seed, 4, 3.0), 0, 1) ** 0.6
    h = 0.014 * m * (0.8 + 0.5 * t.fbm3(P, seed + 1, 3, 16.0)) - 0.004
    h = np.where(m < 0.05, -0.03, h)                         # where there is no moss the sheet is inside the wall and the slab
    s = v * 0.11                                             # below 0 out on the slab, above 0 up the wall
    Y = np.where(s < 0, s, -h)
    Z = np.where(s < 0, h, s)
    grid(M, u * 0.26, Y, Z, rng, seed)
    return M


def buddleia(seed, hgt=1.7, stems=7):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    leafc, old = np.array((0.070, 0.082, 0.046)), np.array((0.125, 0.105, 0.060))

    def branch(p, d, L, r, lev):
        n = max(4, int(L / 0.085))
        X, dd = grow_line(rng, p, d, n, L / n, 0.02 - 0.045 * lev, 0.07)
        X = X + np.outer(np.linspace(0, 1, n + 1) ** 2, -UP * 0.10 * L)          # the tips arch over
        stem(M, X, r, max(r * 0.3, 0.0016), rng.uniform(0.4, 0.9), 6)
        s0 = t.perp(d, rng)
        for k in range(1, n):
            ax = t.unit(X[k + 1] - X[k - 1])
            sd = rot_about(s0, ax, k * math.pi / 2)
            for sg in (-1, 1):
                out = t.unit(ax * 0.55 + sd * sg)
                if lev < 2 and k > n * 0.22 and rng.random() < (0.34 if lev == 0 else 0.22):
                    branch(X[k], out, L * rng.uniform(0.25, 0.5) * (1 - 0.35 * k / n), r * 0.5, lev + 1)
                elif k > n * 0.45 and rng.random() < 0.55:
                    c = leafc if rng.random() < 0.7 else old
                    broadleaf(M, rng, X[k], out + UP * -0.35, UP + out * 0.3, rng.uniform(0.06, 0.13), rng.uniform(0.013, 0.024), c, droop=0.35)
        if rng.random() < 0.75:                              # the spent flower: a brown cone of crumbs
            ax = t.unit(X[-1] - X[-2] + np.array((0, 0, -0.2)))
            Y = np.array([X[-1] + ax * q for q in np.linspace(0, rng.uniform(0.08, 0.16), 5)])
            tt, a, b = t.frames(Y)
            V, N, UV, C, F, st = t.ring_block(M, Y, a, b, np.array((0.004, 0.0115, 0.0085, 0.006, 0.002)) * rng.uniform(0.8, 1.2), np.full(5, 5), tt, GREEN,
                                              lambda Q, q, s, ft: np.tile(enc(DEAD * 0.75), (len(Q), 1)), 0.5, np.zeros(5), 0, 2.0)
            M.add(V + rng.normal(0, 0.0016, V.shape), N, UV, C, F, GREEN)
    for k in range(stems):
        a = k / stems * 2 * math.pi + rng.normal(0, 0.3)
        branch(np.array((math.cos(a), math.sin(a), 0)) * 0.03 - UP * 0.05, (math.cos(a) * rng.uniform(0.2, 0.75), math.sin(a) * rng.uniform(0.2, 0.75), 1.0),
               hgt * rng.uniform(0.55, 1.05), rng.uniform(0.006, 0.013), 0)
    return M


def rot_about(v, ax, a):
    v = v - ax * np.dot(v, ax)
    v = v / max(np.linalg.norm(v), 1e-6)
    return v * math.cos(a) + np.cross(ax, v) * math.sin(a)


def ivy(seed, n=1500, half=0.80, edge=False):
    """On the wall y = 0: old leaves overlapping like slates, stems showing at the thin places."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    for _ in range(9 if edge else 7):                        # the stems climb and fork
        x, z = rng.uniform(-half, half) * 0.8, -half
        X = [np.array((x, -0.006, z))]
        d = np.array((rng.normal(0, 0.3), 1.0))
        for k in range(int(rng.integers(9, 20))):
            d = d + rng.normal(0, 0.22, 2)
            d[1] = max(d[1], 0.35)
            d = d / np.linalg.norm(d)
            X.append(X[-1] + np.array((d[0] * 0.09, 0, d[1] * 0.09)))
        stem(M, X, 0.0055, 0.002, 0.35, 4)
        if edge:
            for p in X[1:]:
                for _ in range(int(rng.integers(1, 5))):
                    q = p + np.array((rng.normal(0, 0.05), -rng.uniform(0.012, 0.045), rng.normal(0, 0.04)))
                    leaf_ivy(M, rng, q)
    if not edge:
        k = 0
        while k < n:
            x, z = rng.uniform(-1.12, 1.12, 2) * half
            e = max(abs(x), abs(z)) / half
            if e + 0.35 * float(t.fbm3(np.array([[x, z, 0.0]]), seed, 3, 2.2)[0]) > 1.02:
                continue
            leaf_ivy(M, rng, np.array((x, -rng.uniform(0.015, 0.11) * (1.15 - 0.5 * e), z)))
            k += 1
    return M


def leaf_ivy(M, rng, p):
    d = np.array((rng.normal(0, 0.45), -rng.uniform(0.1, 0.7), -1.0))
    n = np.array((rng.normal(0, 0.35), -1.0, rng.uniform(0.1, 0.9)))
    L = rng.uniform(0.042, 0.092)
    c = np.array((0.022, 0.040, 0.012)) if rng.random() < 0.8 else np.array((0.050, 0.070, 0.020))
    if rng.random() < 0.05:
        c = np.array((0.16, 0.12, 0.035))
    broadleaf(M, rng, p, d, n, L, L * 1.05, c, lobes=5)


def bramble(seed=33):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    for k in range(36):
        x = rng.uniform(-1.15, 1.15)
        d = np.array((rng.normal(0, 0.45), -rng.uniform(0.15, 0.8), 1.0))
        X, _ = grow_line(rng, (x, -rng.uniform(0.02, 0.3), -0.03), d, int(rng.integers(12, 24)), 0.105, 0.0, 0.05)
        s = np.arange(len(X))[:, None]
        X = X - UP * (s ** 2) * rng.uniform(0.0022, 0.0060)   # over they go, and root where they touch
        X[:, 2] = np.maximum(X[:, 2], 0.01 + 0.01 * rng.random())
        X[:, 1] = np.minimum(X[:, 1], -0.015)
        stem(M, X, 0.0052, 0.002, 0.25, 4)
        for i in range(2, len(X) - 1):
            if rng.random() < 0.14:
                continue
            ax = t.unit(X[i + 1] - X[i - 1])
            sd = rot_about(t.perp(ax, rng), ax, i * 2.4)
            out = t.unit(ax * 0.3 + sd + UP * 0.25)
            q = X[i] + out * 0.045
            u = rng.random()
            c = np.array((0.032, 0.050, 0.015)) if u < 0.62 else np.array((0.062, 0.032, 0.020)) if u < 0.80 else DEAD * 0.9
            for g in (0.0, 1.05, -1.05):
                broadleaf(M, rng, q, rot_about2(out, UP, g), UP + out * 0.2, rng.uniform(0.05, 0.088), rng.uniform(0.034, 0.052), c, droop=0.3)
    for _ in range(12):
        grass(M, rng, (rng.uniform(-1.2, 1.2), -rng.uniform(0.02, 0.5), 0), 16, 0.28, 0.04, 0.35)
    return M


def rot_about2(v, ax, a):
    return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * np.dot(ax, v) * (1 - math.cos(a))


def lawn(seed, half=0.75, n=150, hgt=0.055):
    """Tufts to stand over the turf texture; nothing right at the edge, so patches do not draw squares."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    k = 0
    while k < n:
        x, y = rng.uniform(-half, half, 2)
        if math.hypot(x, y) / half > 0.72 + 0.35 * rng.random():
            continue
        g = float(t.fbm3(np.array([[x, y, 0.0]]), seed, 2, 2.5)[0])
        if g < -0.35:
            k += 0.3
            continue
        grass(M, rng, (x, y, 0), int(rng.integers(7, 13)), hgt * (1 + 0.6 * g) * rng.uniform(0.6, 1.5), 0.022, 0.72, 1.1, 2, 0.0026)
        k += 1
    for _ in range(4):
        x, y = rng.uniform(-half, half, 2) * 0.7
        dandelion(M, rng, (x, y, 0), rng.uniform(0.07, 0.12))
    return M


def sward(seed, n=2500, hgt=0.042, live=0.74, clover=9, flop=1.0):
    """A square metre of winter lawn for the ground's own turf picture to stand under: matted blades, a fifth of them straw, thicker and
    thinner in patches a hand wide. The blades start inside the square and lean out over its neighbours, so no edge shows."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    XY = rng.uniform(-0.5, 0.5, (n * 2, 2))
    g = t.fbm3(np.stack([XY[:, 0], XY[:, 1], XY[:, 0] * 0], -1), seed, 3, 7.0)
    lay = rng.uniform(0, 2 * math.pi)                        # the way the rain and the mower have laid it
    k = 0
    for (x, y), q in zip(XY, g):
        if k >= n:
            break
        if rng.random() > 0.62 + 0.9 * q:
            continue
        k += 1
        L = hgt * (1 + 0.55 * float(q)) * rng.uniform(0.55, 1.45)
        tint = rng.uniform(0.70, 1.32)
        if rng.random() < live:
            c0, c1 = np.array((0.013, 0.018, 0.006)), np.array((0.052, 0.074, 0.021)) * tint
        else:
            c0, c1 = np.array((0.030, 0.026, 0.012)), np.array((0.165, 0.130, 0.060)) * tint
        flat = rng.random() < 0.22
        ribbon(M, (x, y, -0.004), rng.uniform(0, 2 * math.pi) if rng.random() < 0.6 else rng.normal(lay, 0.8), L, 0.0017 * rng.uniform(0.75, 1.5),
               rng.uniform(1.05, 1.35) if flat else rng.uniform(0.15, 0.95), rng.uniform(0.2, 0.5) if flat else rng.uniform(0.3, 1.25) * flop, c0, c1, 2, up_mix=0.75)
    for _ in range(clover):
        x, y = rng.uniform(-0.46, 0.46, 2)
        for _ in range(int(rng.integers(5, 16))):            # clover holds its leaves all winter, close to the ground
            u, v, a = x + rng.normal(0, 0.028), y + rng.normal(0, 0.028), rng.uniform(0, 6.28)
            z = rng.uniform(0.010, 0.026)
            for j in range(3):
                ribbon(M, (u, v, z), a + j * 2.09, 0.009, 0.0042, 1.45, 0.15, np.array((0.030, 0.052, 0.018)), np.array((0.044, 0.072, 0.026)) * rng.uniform(0.8, 1.2), 1,
                       shape=[0.0016, 0.0044], up_mix=0.8)
    return M


def rough(seed, half=1.0, n=120):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    k = 0
    while k < n:
        x, y = rng.uniform(-half, half, 2)
        if math.hypot(x, y) / half > 0.70 + 0.4 * rng.random():
            continue
        grass(M, rng, (x, y, 0), int(rng.integers(11, 20)), 0.26 * rng.uniform(0.45, 1.5), 0.035, 0.36, 1.25, 3, 0.0028)
        k += 1
    for _ in range(5):                                       # dock and hogweed, dead and brown
        x, y = rng.uniform(-half, half, 2) * 0.7
        X, _ = grow_line(rng, (x, y, 0), (rng.normal(0, .15), rng.normal(0, .15), 1), int(rng.integers(6, 12)), 0.085, 0.0, 0.05)
        stem(M, X, 0.0048, 0.0018, 0.6, 5)
        for q in range(len(X) // 2, len(X)):
            for _ in range(7):
                broadleaf(M, rng, X[q] + rng.normal(0, 0.012, 3), rng.normal(0, 1, 3), rng.normal(0, 1, 3), 0.014, 0.012, np.array((0.13, 0.055, 0.025)))
    return M


def hedge(seed=43, L=1.0, dep=0.55, hgt=1.45):
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    q = int(rng.integers(1 << 30))
    # a dark core, so the light does not pass straight through
    for (c, s) in (((0, 0, hgt * 0.47), (L, dep * 0.34, hgt * 0.76)),):
        x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
        P = np.array([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]) + np.array(c)
        for a, b, d, e in ((4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)):
            v = P[[a, b, d, e]]
            n = t.unit(np.cross(v[1] - v[0], v[2] - v[0]))
            M.add(v, np.tile(n, (4, 1)), np.zeros((4, 2)), np.tile(enc(np.array((0.008, 0.011, 0.005))), (4, 1)), [(0, 1, 2), (0, 2, 3)], GREEN)
    k = 0
    while k < 6600:
        face = rng.choice(4, p=(0.32, 0.32, 0.16, 0.20))
        x = rng.uniform(-L / 2, L / 2)
        if face == 3:                                        # its ends, for the first and the last of a row
            sg = rng.choice((-1.0, 1.0))
            x, y, z, n = sg * L / 2, rng.uniform(-dep / 2, dep / 2), rng.uniform(0.04, hgt), np.array((sg, 0.0, 0.25))
        elif face < 2:
            z = rng.uniform(0.04, hgt)
            y, n = (dep / 2) * (-1 if face == 0 else 1), np.array((0, -1.0 if face == 0 else 1.0, 0.25))
        else:
            y, z, n = rng.uniform(-dep / 2, dep / 2), hgt, UP.copy()
        p = np.array((x, y, z))
        wob = float(t.fbm3(np.array([[x * 2 * math.pi / L * 0 + math.cos(2 * math.pi * x / L) * 0.5, y * 3, z * 1.5]]), q, 3, 1.3)[0])
        p = p + t.unit(n) * (0.045 * wob - rng.uniform(0, 0.10))
        thin = 0.35 if z < 0.35 else 1.0
        k += 1
        if rng.random() > thin:
            continue
        c = np.array((0.035, 0.060, 0.016)) if rng.random() < 0.72 else np.array((0.075, 0.088, 0.022))
        if rng.random() < 0.08:
            c = np.array((0.15, 0.12, 0.03))
        broadleaf(M, rng, p, n * 0.6 + rng.normal(0, 0.7, 3), n + UP * 0.6 + rng.normal(0, 0.5, 3), rng.uniform(0.040, 0.066), rng.uniform(0.019, 0.030), c)
    for _ in range(14):
        x = rng.uniform(-L / 2, L / 2)
        X, _ = grow_line(rng, (x, rng.normal(0, 0.08), 0), (rng.normal(0, .3), rng.normal(0, .3), 1), 6, 0.13, 0, 0.12)
        stem(M, X, 0.009, 0.003, 0.4, 5)
    return M


def conifer(seed=51, hgt=5.2, rad=0.78):
    """A garden cypress gone too big: upright sprays, bare and brown at the foot."""
    rng = np.random.default_rng(seed)
    M = t.Mesh()
    X = np.stack([np.zeros(12), np.zeros(12), np.linspace(-0.05, hgt * 0.96, 12)], 1) + np.concatenate([np.zeros((1, 3)), rng.normal(0, 0.02, (11, 3))])
    stem(M, X, 0.075, 0.006, 0.3, 8)
    q = int(rng.integers(1 << 30))
    prof = lambda f: rad * (np.clip(f / 0.13, 0, 1) ** 0.6) * (1 - f) ** 0.62 * 1.15
    nz, na = 16, 14                                          # dark inside
    th, f = np.meshgrid(np.arange(na + 1) / na * 2 * math.pi, np.linspace(0.04, 0.99, nz))
    r = prof(f) * 0.50
    G = np.stack([np.cos(th) * r, np.sin(th) * r, f * hgt], -1)
    nn = np.stack([np.cos(th), np.sin(th), th * 0 + 0.2], -1)
    fc = np.concatenate([t.stitch(k * (na + 1), na, (k + 1) * (na + 1), na) for k in range(nz - 1)])
    M.add(G.reshape(-1, 3), t.unit(nn).reshape(-1, 3), np.zeros((nz * (na + 1), 2)), np.tile(enc(np.array((0.010, 0.014, 0.006))), (nz * (na + 1), 1)), fc, GREEN)
    for _ in range(3700):
        fz = rng.uniform(0, 1) ** 1.25 * 0.97 + 0.02
        a = rng.uniform(0, 2 * math.pi)
        e = np.array((math.cos(a), math.sin(a), 0))
        lump = 1 + 0.20 * float(t.fbm3(np.array([[e[0], e[1], fz * 3.0]]), q, 3, 1.5)[0])
        rr = float(prof(np.array(fz))) * lump * rng.uniform(0.72, 1.0)
        p = e * rr + UP * fz * hgt
        brown = fz < 0.10 or rng.random() < 0.05
        c = (np.array((0.10, 0.055, 0.025)) if brown else np.array((0.034, 0.056, 0.022)) if rng.random() < 0.7 else np.array((0.062, 0.088, 0.032))) * rng.uniform(0.7, 1.35)
        d = t.unit(e * rng.uniform(0.35, 0.8) + UP * rng.uniform(0.5, 1.0) + rng.normal(0, 0.2, 3))
        L = rng.uniform(0.14, 0.27)
        s = t.unit(np.cross(d, e) + rng.normal(0, 0.25, 3))
        v, fs = [p - d * 0.03], []
        for k, (off, ln, wd) in enumerate(((0, 1.0, 0.10), (0.30, 0.78, 0.09), (-0.30, 0.78, 0.09), (0.58, 0.5, 0.08), (-0.58, 0.5, 0.08))):
            g = t.unit(d + s * off)
            m = p + g * L * ln * 0.45
            o = t.unit(np.cross(g, np.cross(d, s)))
            i = len(v)
            v += [m + o * wd * L * 0.5, p + g * L * ln - UP * 0.02, m - o * wd * L * 0.5]
            fs += [(0, i, i + 1), (0, i + 1, i + 2)]
        n2 = t.unit(e * 0.75 + UP * 0.35)
        A = np.array(v)
        fs = [q if np.dot(np.cross(A[q[1]] - A[q[0]], A[q[2]] - A[q[0]]), n2) >= 0 else q[::-1] for q in fs]
        M.add(v, np.tile(n2, (len(v), 1)), np.zeros((len(v), 2)), np.tile(enc(c), (len(v), 1)), fs, GREEN)
    return M


def apple(seed=62):
    return tp.cherry(seed, 3.6, 1.7, 1.0, 9000, 0.17)


BUILD = {"GrassFootA": lambda: grass_foot(11), "GrassFootB": lambda: grass_foot(12, 11, 0.085, 5), "GrassFootC": lambda: grass_foot(13, 24, 0.17, 2), "GrassKerb": grass_kerb,
         "Dandelion": dandelion_one, "MossJointA": lambda: moss_strip(21), "MossJointB": lambda: moss_strip(22, w=0.011, h=0.005), "MossPad": moss_pad,
         "BuddleiaA": lambda: buddleia(31, 1.75, 7), "BuddleiaB": lambda: buddleia(32, 0.95, 4), "IvyA": lambda: ivy(35), "IvyB": lambda: ivy(36, 1150),
         "IvyEdge": lambda: ivy(37, edge=True), "Bramble": bramble, "LawnA": lambda: lawn(41), "LawnB": lambda: lawn(42, n=95, hgt=0.075), "RoughA": lambda: rough(44),
         "RoughB": lambda: rough(45, n=85), "Hedge": hedge, "ConiferA": conifer, "Apple": apple,
         "SwardA": lambda: sward(71), "SwardB": lambda: sward(72, 2300, 0.046, 0.68, 14), "SwardC": lambda: sward(73, 2700, 0.038, 0.80, 4),
         "SwardThin": lambda: sward(74, 850, 0.030, 0.50, 5), "SwardLong": lambda: sward(75, 2100, 0.085, 0.60, 3, 1.35)}


def turf():
    """Winter turf from above, 2 m square, tiling: grass laid this way and that, moss, worms' mud between. Colour, then normals."""
    sc = bpy.context.scene
    rng = np.random.default_rng(91)
    S = 1.0
    M = t.Mesh()
    pts = rng.uniform(-S, S, (5200, 2))
    for x, y in pts:
        ang = np.stack([np.cos(np.array([x, y]) * math.pi), np.sin(np.array([x, y]) * math.pi)]).ravel()          # noise that tiles
        g = float(t.fbm3(np.array([ang[[0, 2, 1]] * 1.0]), 5, 3, 1.2)[0] + 0.6 * t.fbm3(np.array([ang[[3, 0, 2]] * 1.0]), 6, 3, 2.4)[0])
        if g < -0.55 and rng.random() < 0.8:
            continue
        k = int(rng.integers(5, 10))
        A = t.Mesh()
        grass(A, rng, (0, 0, 0), k, 0.055 * (1 + 0.45 * g) * rng.uniform(0.6, 1.4), 0.016, 0.66 + 0.2 * g, 1.6, 3, 0.0021)
        V, N, UV, C, F, MI = A.arrays()
        for ox in (-2 * S, 0, 2 * S):
            for oy in (-2 * S, 0, 2 * S):
                if abs(x + ox) < S + 0.12 and abs(y + oy) < S + 0.12:
                    M.add(V + np.array((x + ox, y + oy, 0)), N, UV, C, F, 0)
    ob = t.to_object(M, "Turf", ["Turf"])
    me = bpy.data.meshes.new("Earth")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    e = bpy.data.objects.new("Earth", me)
    me.uv_layers.new(name="UV0").data.foreach_set("uv", [-2.5, -2.5, 2.5, -2.5, 2.5, 2.5, -2.5, 2.5])
    sc.collection.objects.link(e)
    m2 = bpy.data.materials.new("Earth")
    me.materials.append(m2)
    cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2 * S
    cam.location = (0, 0, 3)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 40, False
    sc.render.resolution_x = sc.render.resolution_y = 2048
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    tex = os.path.join(ROOT, "export", "plants", "textures")
    for what in ("BC", "N"):
        for mat, earth in ((ob.data.materials[0], False), (m2, True)):
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            if what == "BC":
                if earth:
                    im = nt.nodes.new("ShaderNodeTexImage")
                    im.image = bpy.data.images.load(os.path.join(tex, "T_Plant_Soil_BC.png"), check_existing=True)
                    src = im.outputs[0]
                    uv = nt.nodes.new("ShaderNodeUVMap")
                    sc2 = nt.nodes.new("ShaderNodeVectorMath")
                    sc2.operation = "SCALE"
                    sc2.inputs[3].default_value = 1.0 / 2.5 * 2.5
                    nt.links.new(uv.outputs[0], sc2.inputs[0])
                    nt.links.new(sc2.outputs[0], im.inputs[0])
                else:
                    vc = nt.nodes.new("ShaderNodeVertexColor")
                    vc.layer_name = "Col"
                    sq = nt.nodes.new("ShaderNodeMix")
                    sq.data_type, sq.blend_type = "RGBA", "MULTIPLY"
                    sq.inputs[0].default_value = 1.0
                    nt.links.new(vc.outputs[0], sq.inputs[6])
                    nt.links.new(vc.outputs[0], sq.inputs[7])
                    src = sq.outputs[2]
                # diffuse under a white sky: the colour with the shade the blades throw on each other
                df = nt.nodes.new("ShaderNodeBsdfDiffuse")
                nt.links.new(src, df.inputs[0])
                nt.links.new(df.outputs[0], out.inputs[0])
            else:
                geo, mp, em = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeEmission")
                mp.operation = "MULTIPLY_ADD"
                mp.inputs[1].default_value, mp.inputs[2].default_value = (0.5, -0.5, 0.5), (0.5, 0.5, 0.5)      # DirectX green
                nt.links.new(geo.outputs["True Normal"], mp.inputs[0])
                nt.links.new(mp.outputs[0], em.inputs[0])
                nt.links.new(em.outputs[0], out.inputs[0])
        if what == "N":
            sc.view_settings.view_transform = "Raw"
        sc.render.filepath = os.path.join(tex, "T_Plant_Turf_%s.png" % what)
        bpy.ops.render.render(write_still=True)


def review(path, names, cols=5, gap=2.4, cx=4.6, back=5.2, high=3.2, lens=30.0):
    """The pieces side by side under a grey sky, for judging them."""
    from mathutils import Vector
    import td_plants_leaves as pl
    for i, n in enumerate(names):
        M = (BUILD.get(n) or pl.BUILD.get(n))()
        ob = t.to_object(M, n, ["M_Plant_Leaf", "M_Plant_Mush"] if n in pl.BUILD else MATS)
        ob.location = ((i % cols) * gap, (i // cols) * gap, 0.8 if n.startswith("Ivy") else 0.0)
    e = bpy.data.objects.new("E", None)
    tp.review(path, e, samples=4, size=(1600, 1000))
    bpy.context.scene.cycles.samples = 64
    for m in bpy.data.materials:
        nt = m.node_tree
        if m.name in ("M_Plant_Green", "M_Plant_Mush"):
            bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            if m.name == "M_Plant_Mush":
                bs.inputs["Base Color"].default_value = (0.03, 0.02, 0.014, 1)
                continue
            vc = nt.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = "Col"
            sq = nt.nodes.new("ShaderNodeMix")
            sq.data_type, sq.blend_type = "RGBA", "MULTIPLY"
            sq.inputs[0].default_value = 1.0
            nt.links.new(vc.outputs[0], sq.inputs[6])
            nt.links.new(vc.outputs[0], sq.inputs[7])
            nt.links.new(sq.outputs[2], bs.inputs["Base Color"])
    c = bpy.context.scene.camera
    cam, look = (cx, -back, high), (cx, 0.9, 0.35)
    c.location = cam
    c.rotation_euler = (Vector(look) - Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["export"]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    if argv[0] == "review":
        review(argv[1], argv[2].split(","), *[float(q) if i else int(float(q)) for i, q in enumerate(argv[3:9])])
        print('@@JSON@@{"review": 1}')
        return
    if argv[0] == "turf":
        turf()
        print('@@JSON@@{"turf": 1}')
        return
    out = {}
    for name in argv[1:] or list(BUILD):
        M = BUILD[name]()
        mats = MATS if name != "Apple" else ["M_Plant_CherryBark"] + tp.SLOTS[1:]
        if name.startswith("Sward"):
            mats = [SWARD] + MATS[1:]
        used = sorted({int(m) for a in M.m for m in np.unique(a)})
        remap = {u: i for i, u in enumerate(used)}
        M.m = [np.vectorize(remap.get)(a) for a in M.m]
        ob = t.to_object(M, "SM_Plant_" + name, [mats[u] for u in used])
        tp.export(ob)
        z = np.array([v.co for v in ob.data.vertices])
        out[name] = [len(ob.data.polygons), z.min(0).round(2).tolist(), z.max(0).round(2).tolist()]
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
    print("@@JSON@@" + json.dumps(out))


if __name__ == "__main__":
    main()
