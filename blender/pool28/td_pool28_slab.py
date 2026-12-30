"""THE DROP - mission 2.8, its last scene: a piece of the car park's deck C that came down five metres and stayed, what holds it, and the broken wall behind it.
python3 blender/pool28/td_pool28_slab.py          writes SM_Pool28_Slab.fbx, its _Walk shape and the texture sets SlabTop and SlabWall into export/pool28

The scene's frame, metres in the file: the origin is the middle of the slab's top, x looks away from the wall, out over the hole, y along the wall, z up. Here millimetres; what is made for the workbench has y
turned round, as Unreal turns it back."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "export", "pool28"))
os.environ["TD_BELOW22_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("crypt31", "below22", "under23")]

import numpy as np  # noqa: E402

import td_crypt31_build as B  # noqa: E402  the crypt's builder knows how to write several materials into one mesh
import td_below22_kit as K  # noqa: E402
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, unit  # noqa: E402
from td_garage_lib import cells  # noqa: E402

K.PREFIX, K.OUT, B.OUT = "Pool28G", OUT, OUT
rng = np.random.default_rng
TAU, PI = math.tau, math.pi
FLIP = np.array([1.0, -1.0, 1.0])
HOLE = (-650.0, 1450.0)                                              # the crack for the notebook: y, z
HOOK = (750.0, 1620.0)                                               # the bar on which the sock hangs
LINE = np.array([(2790, 1262), (2500, 1240), (2100, 1275), (1700, 1248), (1200, 1290), (700, 1262), (220, 1280)], float)             # the lime: z, y


def facets(P, cell, seed):
    """Concrete breaks in lumps with flat sides, each standing out or back by its own amount. About -1 to 1."""
    P = np.asarray(P, F)
    near, _, me = cells(P, cell, seed, 0.95)
    q = fbm(np.floor(me[:, None] * 9973.0) * F(137.0) + P * F(0.02), 1000.0, seed + 5, 1)
    return (me - 0.5) * 1.5 + 0.5 * q + (0.45 - near) * 0.5


# ------------------------------------------------------------------ the wall
def streaks():
    """Where bars come out of the wall: y, z, how thick, how long, how far they are bent down (degrees), how they leave it."""
    r = rng(7)
    out = [(y, 2420 + r.normal(0, 6), 13.0, L, dn, 0.0) for y, L, dn in ((85, 95, 4), (190, 300, 62), (305, 60, 0), (405, 210, 35))]                                  # the beam's
    out += [(120, 2890, 10.0, 150, 25, 0.0), (390, 2895, 10.0, 70, -20, 0.0)]
    for y in np.arange(-1850, 1900, 205):                            # the mesh of the deck above
        if r.random() < 0.72:
            out.append((y + r.normal(0, 9), 3270 + r.normal(0, 8), 4.2, r.uniform(60, 420), r.uniform(20, 96), r.normal(0, 0.3)))
    for y in (-1720, -1330, -1010):                                  # and of the parapet
        out.append((y, 1128, 5.5, r.uniform(50, 160), r.uniform(-70, 30), r.normal(0, 0.4)))
    out += [(1560, 1980, 7.0, 260, 74, 0.2), (1610, 940, 7.0, 130, 40, -0.3), (-1500, 2620, 7.0, 180, 66, 0.2), (560, 520, 7.0, 90, 20, 0.5)]
    return out


BARS = streaks()


def relief(y, z):
    """How far the wall stands out from x = -1150, and how much of a place still has its skin."""
    y, z = np.asarray(y, float).ravel(), np.asarray(z, float).ravel()
    Q = np.stack([0 * y, y, z], 1).astype(F)
    n = fbm(Q, 26, 5, 4)
    h = 25 * facets(Q, 320, 11) + 21 * facets(Q, 135, 12) + 10 * facets(Q, 54, 13) + 4.0 * n
    skin = sm(0.13, 0.19, fbm(Q, 150, 14, 3) - 0.10 * np.abs(n))     # small places where the mould still shows
    h = h * (1 - skin) + skin * (24 + 5 * fbm(Q, 400, 15, 2))
    # the end of a beam, 46 x 60 cm: its rim still square, its core torn out
    by, bz = np.abs(y - 250) - 230, np.abs(z - 2650) - 300
    d = np.maximum(by, bz)
    rim = sm(6, 0, d) * sm(-70, -38, d + 26 * fbm(Q, 90, 16, 3)) * sm(-0.35, -0.05, fbm(Q, 300, 17, 2))
    h = np.where(d < 4, h * 0.8 + 8, h) - 34 * np.exp(-((d - 14) / 13.0) ** 2)
    h, skin = h * (1 - rim) + rim * 47, np.maximum(skin, rim)
    # what is left of the parapet: a face with the marks of its boards, a ledge on top of it
    e = np.maximum(np.maximum(y + 780 + 90 * facets(Q, 210, 18), -2300 - y), np.maximum(z - 1118 - 7 * n, 610 - z + 60 * facets(Q, 190, 19)))
    inn = sm(5, -5, e)
    board = sm(-0.02, 0.10, fbm(Q, 170, 20, 3)) * sm(-10, -26, e)
    h = h * (1 - inn) + inn * (0.35 * h + 26)
    h, skin = h * (1 - board * inn) + board * inn * 50, np.maximum(skin, board * inn * 0.9)
    h = h - 40 * sm(1112, 1140, z) * sm(1420, 1240, z) * sm(-740, -860, y)
    s = np.abs(z - 3190) - 145                                       # the broken edge of the deck above
    h = h + 24 * sm(14, -14, s + 12 * n) - 22 * np.exp(-((s - 22) / 15.0) ** 2)
    # the torn duct lies in a groove
    c = np.interp(y, [-2100, -420], [2166, 1985])
    g = np.abs(z - c) * sm(-300, -420, y) + 400 * sm(-420, -300, y)
    h, skin = h - (h + 52) * sm(74, 40, g), skin * sm(40, 74, g)
    # round the crack for the book the face is even, and the crack goes on to both sides as a thin line
    a, b = np.abs(y - HOLE[0]), np.abs(z - HOLE[1])
    k = sm(190, 120, a) * sm(120, 62, b)
    h = h * (1 - k) + k * (30 + 0.22 * h)
    way = HOLE[1] + 26 * np.sin((y - HOLE[0]) / 170.0) * sm(90, 260, a) - 0.06 * (y - HOLE[0]) * sm(90, 300, a)
    h = h - 26 * np.exp(-((z - way) / 7.5) ** 2) * sm(470, 330, a) * sm(60, 95, a)
    # under the hook there is room for a sock
    room = sm(150, 90, np.abs(y - HOOK[0])) * sm(1700, 1650, z) * sm(1230, 1310, z)
    h = h * (1 - room) + room * np.minimum(h, 12)
    ly = np.interp(z, LINE[::-1, 0], LINE[::-1, 1])
    lime = sm(1.0, 0.55, np.abs(y - ly) / (30 + 26 * np.clip(fbm(np.stack([0 * y, 0 * y, z], 1).astype(F), 260, 21, 3) + 0.4, 0, 1.2) + 12 * n)) * sm(200, 300, z) * sm(2830, 2780, z)
    h = h + 7.0 * lime * (1 + 0.5 * np.sin(z / 21.0 + 2 * n))
    h = np.clip(h, -62, 62)
    out = np.maximum(np.maximum(np.abs(y) - 1955 - 60 * facets(Q, 260, 22), z - 3610 - 85 * facets(Q, 300, 23) - 40 * facets(Q, 90, 24)), -1e9)                         # where the wall ends
    h = h - 330 * sm(-10, 110, out)
    return h, skin, lime, out


def wall(m, o="_wall"):
    g = 10.5
    y, z = np.meshgrid(np.arange(-2160, 2161, g), np.arange(-46, 3830, g), indexing="ij")
    near = (np.abs(y - HOLE[0]) < 85) & (np.abs(z - HOLE[1]) < 20)
    ys, zs = y[:, 0], z[0]
    for v, axis in ((HOLE[0] - 85, 0), (HOLE[0] + 85, 0), (HOLE[1] - 20, 1), (HOLE[1] + 20, 1)):                                       # the grid meets the mouth of the crack
        a = ys if axis == 0 else zs
        a[np.argmin(np.abs(a - v))] = v
    y, z = np.meshgrid(ys, zs, indexing="ij")
    h, _, _, out = [v.reshape(y.shape) for v in relief(y, z)]
    from scipy.ndimage import gaussian_filter
    h = gaussian_filter(h, 0.95)                                     # what is sharper than the grid would come out as stairs: that is left to the picture
    P = np.stack([-1150 + h, -y, z], -1)
    my, mz = (y[1:, 1:] + y[:-1, :-1]) / 2, (z[1:, 1:] + z[:-1, :-1]) / 2
    near = (np.abs(my - HOLE[0]) < 85) & (np.abs(mz - HOLE[1]) < 20)
    keep = (np.minimum(np.minimum(out[1:, 1:], out[:-1, 1:]), np.minimum(out[1:, :-1], out[:-1, :-1])) < 112) & ~near
    T = B.lattice(*y.shape, keep)
    m.add("wall", P.reshape(-1, 3), T[:, ::-1], np.stack([-y, z], -1).reshape(-1, 2), np.stack([y, z, h], -1).reshape(-1, 3), obj=o, dens=1.0, smooth=52)
    # the crack: 17 x 4 cm, 15 deep, its floor level
    i0, i1, j0, j1 = [int(np.argmin(np.abs(a - v))) for a, v in ((ys, HOLE[0] - 85), (ys, HOLE[0] + 85), (zs, HOLE[1] - 20), (zs, HOLE[1] + 20))]
    ring = np.concatenate([P[i0:i1, j0], P[i1, j0:j1], P[i1:i0:-1, j1], P[i0, j1:j0:-1], P[i0:i0 + 1, j0]])
    t = np.linspace(0, 1, 13)
    deep = np.stack([ring * [1, 1, 1] + np.stack([(-1272 - ring[:, 0]) * q, 0 * ring[:, 0], 0 * ring[:, 0]], 1) for q in t], 1)
    n = fbm(deep.reshape(-1, 3), 34, 31, 3).reshape(deep.shape[:2])
    c = np.array([0, -HOLE[0], HOLE[1]])
    away = np.sign(deep - c) * [0, 1, 1]
    deep = deep + away * (np.clip(2.0 + 5 * n, 0, 7) * np.sin(PI * t * 0.96)[None])[..., None] * [0, 1, 1]
    deep[..., 2] = np.where(np.abs(deep[..., 2] - (HOLE[1] - 20)) < 9, HOLE[1] - 20, deep[..., 2])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=1))])
    m.grid("crack", deep, np.stack([np.broadcast_to(s[:, None], n.shape), np.broadcast_to(150 * t[None], n.shape)], -1), None, flip=False, obj=o, dens=1.0)
    V = np.concatenate([deep[:-1, -1], [deep[:-1, -1].mean(0)]])
    q = np.arange(len(V) - 1)
    m.add("crack", V, np.stack([q, (q + 1) % len(q), np.full(len(q), len(q))], 1), V[:, 1:], obj=o, dens=0.8)


def bent(p, d, L, droop, seed, n=None):
    """A bar that leaves the concrete at p along d and has been bent down on its way."""
    r = rng(seed)
    n = n or max(8, int(L / 14))
    s = np.linspace(-60, L, n)
    a = np.radians(droop) * sm(0.15 * L, 0.80 * L, s) + 0.10 * np.sin(s / 90 + seed)
    w = 0.10 * np.sin(s / 70 + 2 * seed) + r.normal(0, 0.12) * sm(0, L, s)
    v = np.stack([np.cos(a) * np.cos(w + d), -np.cos(a) * np.sin(w + d), -np.sin(a)], 1)
    P = np.cumsum(v * (s[1] - s[0]), 0)
    return P - P[int(np.argmin(np.abs(s)))] + p


def iron(m, o="_wall"):
    for i, (y, z, rad, L, dn, yaw) in enumerate(BARS):
        h = float(relief(np.array([y]), np.array([z]))[0][0])
        P = bent(V3(-1150 + h - 12, -y, z), yaw, L, dn, 40 + i)
        m.tube("bar", P, rad, 14 if rad > 9 else 9, obj=o, dens=1.0)
    y, z = HOOK                                                      # the end of a bar, bent up: a sock hangs on it
    P = spline(np.array([[-1235, -y - 6, z - 34], [-1170, -y - 3, z - 26], [-1130, -y, z - 20], [-1108, -y, z - 6], [-1100, -y, z + 16], [-1101, -y + 1, z + 44]], float), 30)
    m.tube("bar", P, 5.2, 12, obj=o, dens=1.4)
    # the duct: spiral tin round seven strands, torn open
    t = np.linspace(0, 1, 420)
    yy = -2060 + 1310 * t
    c = np.interp(yy, [-2100, -420], [2166, 1985])
    th = np.linspace(0, TAU, 25)
    R = 34 + 2.6 * np.sign(np.sin(yy[:, None] * TAU / 38.0 + th[None]))
    n = fbm(np.stack([yy, 0 * yy, 0 * yy], 1), 160, 9, 3)
    squash = 1 - 0.30 * np.clip(n[:, None] + 0.3 * t[:, None] ** 3, 0, 1)
    X = np.stack([-1158 + R * np.cos(th)[None] * squash, np.broadcast_to(-yy[:, None], R.shape), c[:, None] + R * np.sin(th)[None]], -1)
    open_ = (np.cos(th[None] - 0.4) > 0.55 - 1.1 * sm(0.72, 1.0, t)[:, None] + 0.9 * fbm(X.reshape(-1, 3), 60, 10, 3).reshape(R.shape)) & (t[:, None] > 0.62)
    keep = ~(open_[1:, 1:] | open_[:-1, :-1])
    T = B.lattice(*R.shape, keep)
    uv = np.stack([np.broadcast_to(yy[:, None], R.shape), th[None] * 34 * np.ones_like(R)], -1).reshape(-1, 2)
    m.add("tin", X.reshape(-1, 3), T, uv, np.stack([np.broadcast_to(yy[:, None], R.shape), np.broadcast_to(th[None], R.shape), 0 * R], -1).reshape(-1, 3), obj=o, dens=0.9, smooth=30)
    m.add("tin", (X * [1, 1, 1] - np.stack([np.cos(th)[None] * np.ones_like(R), 0 * R, np.sin(th)[None] * np.ones_like(R)], -1) * 1.0).reshape(-1, 3), T[:, ::-1], uv * [-1, 1], None, obj=o, dens=0.4, smooth=30)
    r = rng(17)
    for i in range(7):                                               # what was in it
        a = i * TAU / 6
        off = V3(0 if i == 6 else 13 * math.cos(a), 0, 0 if i == 6 else 13 * math.sin(a))
        L = r.uniform(150, 620)
        s = np.linspace(0, 1, 60)
        y1 = -1250 + (520 + L) * s
        f = np.clip((y1 + 760) / 520, 0, 1.4)
        P = np.stack([-1158 + off[0] + (20 + 60 * r.random()) * f ** 1.4, -y1, np.interp(y1, [-2100, -420], [2166, 1985]) + off[2] - r.uniform(40, 330) * f ** 1.8 + 12 * np.sin(y1 / 90 + i) * f], 1)
        m.tube("strand", P, 6.4, 9, obj=o, dens=0.9, twist=0.02)


# ------------------------------------------------------------------ the slab and what holds it
def torn(U, z0, z1, edge, seed, rough=1.0):
    """How far a place is outside of a piece that broke off along `edge` (a function of x and y: outside is more than nothing)."""
    x, y, z = U[:, 0], U[:, 1], U[:, 2]
    A = np.stack([x, y, 0.45 * z], 1).astype(F)
    q = edge(x, y) - rough * (70 * facets(A, 300, seed) + 44 * facets(A, 150, seed + 1)) + 46 * sm(z0 + 0.30 * (z1 - z0), z0, z) * (0.4 + facets(A, 210, seed + 2))
    q = q - rough * (17 * facets(U, 58, seed + 3) + 7 * fbm(U.astype(F), 30, seed + 4, 3))
    return np.maximum(q / 1.6, np.maximum(z - z1, z0 - z - 22 * facets(A, 170, seed + 5)))


def lumps(m, part, field, lo, hi, step, faces, drop=None, **k):
    """A torn body out of a field. Its skin is cut where it turns from one side of a box to the next, not at every facet, and each piece is laid out flat as seen from that side."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from skimage import measure
    ax = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]
    X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).astype(F)
    f = np.asarray(field(X.reshape(-1, 3))).reshape(X.shape[:3]).copy()
    for a in range(3):
        for e in (0, -1):
            c = [slice(None)] * 3
            c[a] = e
            f[tuple(c)] = np.maximum(f[tuple(c)], 0.01)
    V, T, _, _ = measure.marching_cubes(f, 0.0)
    _, lab = connected_components(coo_matrix((np.ones(len(T) * 2), (T[:, [0, 1]].ravel(), T[:, [1, 2]].ravel())), shape=(len(V), len(V))), directed=False)
    T = T[lab[T[:, 0]] == np.bincount(lab[T[:, 0]]).argmax()]
    V, T, _ = G.unwrap(V * step + np.asarray(lo, float), T, faces, 80.0, drop)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    who = np.tile(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    same = (e[o][1:] == e[o][:-1]).all(1)
    a, b = who[o][:-1][same], who[o][1:][same]
    for _ in range(7):                                               # what a place looks to, taken together with its neighbours
        q = n.copy()
        np.add.at(q, a, 0.7 * n[b])
        np.add.at(q, b, 0.7 * n[a])
        n = q
    side = np.argmax(np.abs(unit(n)), 1)
    side = side * 2 + (n[np.arange(len(n)), side] > 0)
    for small in (150, 60, 0):
        w = side[a] == side[b]
        _, isl = connected_components(coo_matrix((np.ones(w.sum()), (a[w], b[w])), shape=(len(T), len(T))), directed=False)
        size = np.bincount(isl)
        tiny = size[isl] < small
        if not small or not tiny.any():
            break
        for _ in range(12):                                          # crumbs go with whatever lies beside them
            take = tiny[a] & ~tiny[b]
            side[a[take]] = side[b[take]]
            tiny[a[take]] = False
            take = tiny[b] & ~tiny[a]
            side[b[take]] = side[a[take]]
            tiny[b[take]] = False
    for i in range(isl.max() + 1):
        t = np.where(isl == i)[0]
        s, plus = divmod(int(side[t[0]]), 2)
        u, v = (s + 1) % 3, (s + 2) % 3
        m.add(part, V, T[t], np.stack([V[:, u] * (1 if plus else -1), V[:, v]], 1), None, **k)


def slab_field(P):
    U = P * FLIP.astype(F)
    f = torn(U, -320, 0, lambda x, y: np.maximum(np.maximum(x - 1128, -1108 - x), np.abs(y) - 1665), 51)
    dish = 6 * np.clip(fbm(U.astype(F) * np.array([1, 1, 0], F), 700, 61, 3), -1, 1) - 3
    top = U[:, 2] - np.minimum(dish, 0)
    chip = 9 * sm(0.30, 0.50, fbm(U.astype(F) * np.array([1, 1, 0.3], F), 170, 62, 4)) * sm(700, 1050, np.maximum(np.abs(U[:, 0]), 0.68 * np.abs(U[:, 1])))                         # its skin has come off towards the edges
    return np.maximum(f, top + chip)


def stump_field(P):
    U = P * FLIP.astype(F)
    f = torn(U, -1500, -180, lambda x, y: np.maximum(np.maximum(x + 760, -3860 - x), np.maximum(-1290 - y, y - 1490)), 71)
    A = U.astype(F) * np.array([1, 1, 0.3], F)
    return np.maximum(f, U[:, 2] + 190 - 30 * facets(A, 240, 81) - 14 * facets(A, 80, 82))


def deck(m, o="_top"):
    lumps(m, "deck", slab_field, V3(-1330, -1900, -400), V3(1330, 1900, 30), 14.0, 46000, obj=o, dens=1.0, smooth=46)
    lumps(m, "stump", stump_field, V3(-4060, -1720, -1560), V3(-560, 1520, -120), 30.0, 9000, obj=o, dens=0.42, smooth=46, drop=lambda c, n: (c[:, 2] < -1440) | ((c[:, 0] < -1560) & (n[:, 2] > 0.5)))
    r = rng(23)
    k = 0
    for y in np.arange(-1500, 1501, 200):                            # its mesh, 8 mm every 20 cm, bent down where it tore
        for side, x0 in ((1, 1020),):
            if r.random() < 0.8:
                L = r.uniform(110, 520)
                m.tube("bar", bent(V3(x0 + r.uniform(20, 90), -y + r.normal(0, 8), -62 + r.normal(0, 6)), r.normal(0, 0.16), L, r.uniform(18, 88), 90 + k), 4.3, 9, obj=o, dens=0.9)
                k += 1
    for x in np.arange(-900, 1000, 200):
        for s in (-1, 1):
            if r.random() < 0.72:
                L = r.uniform(90, 460)
                P = bent(V3(0, 0, 0), r.normal(0, 0.16), L, r.uniform(15, 88), 130 + k)
                M = rot((0, 0, 1), 90 * s)
                m.tube("bar", P @ M.T + V3(x + r.normal(0, 8), s * (1590 + r.uniform(0, 70)), -72 + r.normal(0, 6)), 4.3, 9, obj=o, dens=0.9)
                k += 1
    for y, z in ((-1180, -262), (-240, -258), (620, -266), (1290, -255)):                                                              # and four thick ones
        m.tube("bar", bent(V3(1040, -y, z), r.normal(0, 0.1), r.uniform(260, 620), r.uniform(20, 60), 170 + k), 10.0, 14, obj=o, dens=0.9)
        k += 1
    for i in range(150):                                             # grit: along the foot of the wall, in the corners, a little everywhere at the edge
        if i < 95:
            x, y = -1090 + abs(r.normal(0, 85)), r.uniform(-1560, 1560)
        else:
            a = r.uniform(0, TAU)
            x, y = 1010 * np.clip(1.25 * math.cos(a), -1, 1) + r.normal(0, 30), 1560 * np.clip(1.25 * math.sin(a), -1, 1) + r.normal(0, 30)
        if x > -960 and abs(y) < 1480 and x < 960:
            continue
        s = float(np.exp(r.normal(2.55, 0.45)))
        d = np.array([1.0, r.uniform(0.6, 1.0), r.uniform(0.4, 0.8)]) * s * 1.6
        M = rot(unit(r.normal(0, 1, 3)), r.uniform(0, 360))
        m.box("grit", (0, 0, 0), d, 0.22 * d.min(), M, at=V3(x, -y, 0.42 * d[2] - 4), obj=o, dens=0.9, deform=lambda P, s=s, i=i: P * (1 + 0.28 * fbm(P.reshape(-1, 3) + i * 97, s * 0.8, 5, 2).reshape(P.shape[:-1]))[..., None])


# ------------------------------------------------------------------ paint
def concrete(A, broken, skin, U, wet=0.0):
    """broken: 0 to 1, where it is torn; skin: where the mould still shows. The stones in it, the holes of the air, the marks of the boards."""
    n1, n2, n3 = fbm(U, 420, 1, 4), fbm(U, 55, 2, 5), fbm(U, 5.0, 3, 4)
    A.lay(np.ones(A.k), np.array([0.172, 0.167, 0.154], F) * (1 + 0.12 * n1 + 0.10 * n2 + 0.05 * n3)[:, None], 0.86)
    hole = skin * sm(0.17, 0.10, cells(U, 21.0, 4)[0]) * sm(-0.2, 0.3, n2)
    A.lay(hole * 0.8, (0.045, 0.042, 0.036), 0.95)
    A.h -= hole * 2.6
    A.h += skin * (0.35 * n3 + 0.8 * n2)
    st = cells(U + 3.0 * np.stack([n2, n3, n2], 1), 25.0, 6)
    gap, who = st[1] - st[0], st[2]
    stone = broken * sm(0.05, 0.16, gap) * sm(0.62, 0.50, st[0]) * (np.mod(who * 13.7, 1) > 0.32)
    small = cells(U, 9.0, 8)
    A.lay(broken * 1.0, np.array([0.168, 0.158, 0.138], F) * (1 + 0.16 * n1 + 0.20 * n2 + 0.16 * n3)[:, None], 0.94)
    a, b = np.mod(who * 7.3, 1), np.mod(who * 31.7, 1)              # grey, a few brown, a few nearly white
    tone = (0.62 + 0.62 * a + 0.35 * (b > 0.9))[:, None] * np.stack([1 + 0.10 * (b < 0.25), np.ones(A.k, F), 1 - 0.14 * (b < 0.25)], 1)
    A.lay(stone * 0.9, np.array([0.142, 0.130, 0.112], F) * tone * (1 + 0.1 * n3)[:, None], 0.72)
    A.h += broken * (3.0 * n2 + 1.8 * n3) + stone * 3.6 * sm(0.62, 0.15, st[0]) + broken * (1 - stone) * 1.4 * sm(0.5, 0.1, small[0])
    comb = broken * sm(0.16, 0.36, fbm(U, 230, 9, 4))                # honeycomb: the mortar never got between the stones
    A.lay(comb * sm(0.17, 0.02, gap) * (0.35 + 0.65 * (np.mod(who * 5.9, 1) > 0.35)) * 0.75, (0.034, 0.030, 0.025), 0.95)
    A.h -= comb * 8.0 * sm(0.20, 0.0, gap)
    A.lay(broken * sm(0.1, 0.5, n1 + 0.6 * n2) * 0.35, (0.110, 0.092, 0.066), 0.94)
    return n1, n2, n3


def rusty(A, m, n2, n3):
    A.lay(m * 1.0, np.array([0.072, 0.038, 0.021], F) * (1 + 0.25 * n2 + 0.35 * n3)[:, None], 0.84, 0.05)
    A.lay(m * sm(0.0, 0.4, n2) * 0.6, (0.034, 0.021, 0.014), 0.8, 0.08)
    A.h += m * 0.5 * n3


def paint_wall(A):
    U = (A.p * FLIP.astype(F)).astype(F)
    y, z = U[:, 1], U[:, 2]
    w = A.on("wall")
    h, skin, lime = np.zeros(A.k, F), np.zeros(A.k, F), np.zeros(A.k, F)
    k = np.where(w)[0]
    for a in range(0, len(k), 2000000):
        q = k[a:a + 2000000]
        h[q], skin[q], lime[q], _ = relief(y[q], z[q])
    n1, n2, n3 = concrete(A, (w | A.on("crack")) * (1 - skin), skin, U)
    A.h += w * np.clip(h - A.l[:, 2], -8, 8) * 0.65                  # the sharp edges that the mesh does not have
    seam = skin * np.exp(-((np.mod(z + 49, 98) - 49) / 1.4) ** 2) * (y < -760) * (z < 1130) * (z > 600)                               # the boards of the mould
    A.h += 1.5 * seam
    A.lay(seam * 0.35, (0.080, 0.075, 0.064), 0.9)
    dust = w * sm(0.45, 0.85, A.n[:, 2])
    A.lay(dust * np.clip(0.7 + 0.5 * n2, 0, 1) * 0.6, (0.205, 0.194, 0.170), 0.96)
    run = fbm(U * np.array([1, 1, 0.09], F), 60, 41, 5, 0.6)         # what rain has washed down it
    A.lay(w * sm(0.10, 0.46, run + 0.25 * n1) * 0.55, (0.058, 0.053, 0.043), 0.88)
    for y0, z0, rad, L, _, _ in BARS + [(HOOK[0], HOOK[1] - 22, 5.0, 0, 0, 0)]:                                                       # every bar has bled
        d = z0 - z
        x = np.abs(y - y0 - 7 * np.sin(z / 71.0 + y0) * sm(0, 200, d))
        s = w * sm(-12, 4, d) * np.exp(-np.clip(d, 0, None) / (140 + 14 * rad)) * sm(7 + rad * 1.6 + 0.02 * np.clip(d, 0, 400), 1.0, x + 9 * n2)
        A.lay(s * 0.85, np.array([0.098, 0.050, 0.025], F) * (1 + 0.2 * n3)[:, None], 0.86)
        A.lay(w * np.exp(-((x / (rad * 2.4)) ** 2 + (d / (rad * 2.4)) ** 2)) * 0.7, (0.060, 0.032, 0.019), 0.9)
    A.lay(lime * np.clip(0.80 + 0.5 * n2, 0, 1), np.array([0.330, 0.322, 0.292], F) * (1 + 0.10 * n3 + 0.12 * np.sin(z / 21.0 + 2 * n2))[:, None], 0.55)
    A.h += lime * (1.6 * n3 + 1.6 * np.sin(z / 9.0 + 5 * n2))
    halo = w * np.exp(-((lime - 0.25) / 0.20) ** 2) * 0.35
    A.lay(halo, (0.060, 0.056, 0.046), 0.7)
    A.lay(A.on("crack") * sm(-1120, -1230, U[:, 0]) * 0.55, (0.030, 0.027, 0.022), 0.95)
    A.lay(A.on("crack") * sm(0.4, 0.9, A.n[:, 2]) * 0.5, (0.180, 0.165, 0.135), 0.95)
    rusty(A, A.on("bar"), n2, n3)
    t = A.on("tin")
    A.lay(t * 1.0, np.array([0.115, 0.117, 0.115], F) * (1 + 0.14 * n2)[:, None], 0.55, 0.35)
    A.lay(t * sm(0.0, 0.35, n2 + 0.4 * n1) * 0.8, np.array([0.085, 0.045, 0.024], F) * (1 + 0.3 * n3)[:, None], 0.85, 0.0)
    s = A.on("strand")
    A.lay(s * 1.0, np.array([0.105, 0.088, 0.070], F) * (1 + 0.2 * n2)[:, None], 0.62, 0.25)
    lay_ = np.sin(A.l[:, 1] * 6 + A.l[:, 0] * TAU / 70.0)
    A.h += s * 1.3 * np.abs(lay_)
    A.lay(s * sm(0.30, 0.0, np.abs(lay_)) * 0.7, (0.030, 0.020, 0.014), 0.8, 0.0)
    A.lay(w * sm(330, 20, z + 150 * n1) * 0.45, (0.055, 0.049, 0.038), 0.82)
    A.lay(sm(0.55, 0.12, A.ao) * 0.7, (0.022, 0.019, 0.015), 0.93, 0.0)
    A.r = np.clip(A.r, 0.42, 1)


def paint_top(A):
    U = (A.p * FLIP.astype(F)).astype(F)
    x, y, z = U[:, 0], U[:, 1], U[:, 2]
    d, s = A.on("deck"), A.on("stump")
    top = d & (z > -15) & (A.n[:, 2] > 0.80)
    n0 = fbm(U, 60, 12, 4)
    chip = top * sm(-3.5, -7.5, z + 1.2 * n0)                        # where the skin came off
    under = d & (A.n[:, 2] < -0.85) & (z < -312)
    skin = np.clip(top * (1 - chip) + 0.8 * under, 0, 1)
    n1, n2, n3 = concrete(A, (d | s | A.on("grit")) * (1 - skin), skin, U)
    # the deck's floor: worn down to its stones, tyres, oil, half a line
    sk = top * (1 - chip)
    peb = cells(U, 15.0, 31)
    A.lay(sk * sm(0.42, 0.30, peb[0]) * sm(-0.1, 0.35, n1 + 0.5 * n2) * 0.7, np.array([0.150, 0.140, 0.122], F) * (0.7 + 0.8 * np.mod(peb[2] * 9.1, 1))[:, None], 0.70)
    A.lay(sk * sm(0.05, 0.5, n1) * 0.25, (0.120, 0.115, 0.104), 0.80)
    for x0, y0, R in ((310, -420, 150), (-260, 830, 105)):           # oil
        r0 = np.hypot(x - x0, (y - y0) * 0.8) + 60 * n1 + 30 * n2
        A.lay(sk * sm(R, R * 0.55, r0) * 0.75, (0.026, 0.024, 0.021), 0.48)
    for y0 in (420, 1010):                                           # two tyres have stopped here often
        A.lay(sk * sm(105, 70, np.abs(y - y0 + 14 * n1)) * np.clip(0.3 + 0.9 * n2 + 0.5 * n1, 0, 1) * 0.5, (0.050, 0.048, 0.044), 0.72)
    ln = sk * sm(2.5, -2.5, np.abs(y + 640 + 0.035 * x) - 50) * sm(430, 330, x + 130 * n1 + 60 * n2)                                   # the line of a bay: half of it
    keep = sm(0.30, 0.10, 0.6 * n2 + 0.45 * n3 + 0.35 * n1 + 0.25 * sm(0, 420, x))
    A.lay(ln * keep * 0.94, np.array([0.330, 0.322, 0.290], F) * (1 + 0.06 * n2)[:, None], 0.66)
    A.h += ln * keep * 0.9
    ck = np.zeros(A.k, F)
    for seed, a, b in ((3, (-1100, 380), (500, 1700)), (4, (200, -1700), (1130, -760)), (5, (-1100, -900), (-300, -1690))):            # cracks where it bent
        a, b = np.array(a, F), np.array(b, F)
        t = np.clip(((np.stack([x, y], 1) - a) @ (b - a)) / float((b - a) @ (b - a)), 0, 1)
        off = np.stack([x, y], 1) - a - t[:, None] * (b - a)
        e = (off @ np.array([-(b - a)[1], (b - a)[0]], F)) / float(np.linalg.norm(b - a))
        ck = np.maximum(ck, sm(3.4, 0.8, np.abs(e - 46 * fbm(np.stack([t * 900, 0 * t, 0 * t + seed * 99], 1).astype(F), 210, seed, 5, 0.6))) * (t > 0) * (t < 1))
    A.lay(sk * ck * 0.9, (0.024, 0.021, 0.017), 0.95)
    A.h -= sk * ck * 4.0
    wallfoot = sm(-820, -1080, x + 60 * n1 + 40 * n2)
    edge = sm(170, 20, np.minimum(1100 - np.abs(x), 1660 - np.abs(y)) + 60 * n1 + 35 * n2)
    A.lay(top * np.clip(np.maximum(wallfoot, 0.75 * edge) + 0.20 + 0.35 * n1, 0, 1) * 0.72, np.array([0.170, 0.160, 0.138], F) * (1 + 0.25 * n3 + 0.12 * n2)[:, None], 0.96)      # dust
    A.h += top * wallfoot * 1.6 * n3
    A.lay(s * sm(0.4, 0.9, A.n[:, 2]) * 0.5, (0.165, 0.155, 0.134), 0.96)
    rusty(A, A.on("bar"), n2, n3)
    A.lay(sm(0.55, 0.12, A.ao) * 0.7 * ~top, (0.022, 0.019, 0.015), 0.93, 0.0)
    A.r = np.clip(A.r, 0.42, 1)


def part_of(make, paint, name, size, far):
    """python3 td_pool28_slab.py SlabWall paints only that sheet; the other one keeps the pictures it has."""
    m = G.Mesh(cut=4200)
    make(m)
    if len(sys.argv) < 2 or name in sys.argv:
        A = G.Atlas(m, size, size, gutter=4, rays=1, far=far, name=name)
        A.ao = A.rays(20, far, bias=1.2)                             # with less the rays hit the face they start from
        paint(A)
        A.r = np.clip(A.r, 0.05, 1)
        K.save(A, name)
        P, N, uv, vid = A.P, A.N, A.uv, A.vid
        del A
    else:                                                            # only the shape: it lies on its sheet as before
        G.pack(m.isl, size, size, 4)
        N, vid = G.corner_normals(m.isl)
        P, uv = (np.concatenate([i[k] for i in m.isl]) for k in ("P", "tex"))
    V = np.zeros((vid.max() + 1, 3))
    V[vid.ravel()] = P.reshape(-1, 3)
    ok = (vid[:, 0] != vid[:, 1]) & (vid[:, 1] != vid[:, 2]) & (vid[:, 0] != vid[:, 2])                # Blender falls over a triangle with the same corner twice
    return dict(V=V, T=vid[ok], N=N[ok], uv=uv[ok], col=np.ones((len(V), 4)), mat=name)


def main():
    parts = [part_of(deck, paint_top, "SlabTop", 4096, 160.0), part_of(lambda m: (wall(m), iron(m)), paint_wall, "SlabWall", 4096, 130.0)]
    was = B.write
    was("SM_Pool28_Slab", parts)
    box = B.block_at
    pieces = [box(-1.15, 1.08, -1.66, 1.66, -0.32, 0.0), box(-1.55, -1.14, -1.96, 1.96, -0.05, 3.60), box(-3.86, -0.76, -1.29, 1.49, -1.5, -0.19)]
    o = np.cumsum([0] + [len(v) for v, _ in pieces])
    V, T = np.concatenate([v for v, _ in pieces]), np.concatenate([t + k for (_, t), k in zip(pieces, o)])
    was("SM_Pool28_Slab_Walk", [B.part(V, T, V[:, :2], np.ones((len(V), 4)), "SlabTop", 20.0)])


if __name__ == "__main__":
    main()
