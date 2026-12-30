"""THE DROP - the ventilation shaft of mission 3.1 "The Back Door": collar, brick lining, rock, refuge, landing, beams, the remains of the ladder way.

  python blender/shaft31/td_shaft31.py Brick Lining Upper Refuge Lower Landing Timber      (any of them; Brick paints the bricks that Lining is laid of)

Metres. Origin: the middle of the shaft's mouth on the crypt floor, x east, y south, z up (Unreal's directions). The axis leans to the east, x = 0.012 * depth.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_SHAFT31_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "shaft31")))
os.environ["TD_RIVER27_OUT"] = OUT                                   # the kits below write where this one does
sys.path[:0] = [os.path.join(HERE, "..", "river27")]

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import td_river27_rock as C  # noqa: E402
from td_river27_rock import cut, hollowness, normals, only, smax, smin, within  # noqa: E402,F401
from td_under26_flood import F, G, H, f_, rot, sm, unit  # noqa: E402,F401

TAU = 2 * math.pi
rng = np.random.default_rng
R0 = 1.15                                                            # the brick lining's radius
FOOT = -14.2                                                         # where it ends
BEAMS = [-20, -26, -32, -38, -44, -50, -56, -80, -86, -92, -98, -104, -110]


def axis(z):
    return -0.012 * np.asarray(z, float)


def write(name, parts):
    H.OUT = OUT
    H.write("SM_Shaft31_" + name, parts)
    if os.environ.get("TD_SHAFT31_KEEP"):                            # for a look at it without the engine
        o = np.cumsum([0] + [len(p["V"]) for p in parts])
        mats = list(dict.fromkeys(p["mat"] for p in parts))
        np.savez(os.path.join(os.environ["TD_SHAFT31_KEEP"], "s31_%s.npz" % name), V=np.concatenate([p["V"] for p in parts]), T=np.concatenate([p["T"] + k for p, k in zip(parts, o)]), N=np.concatenate([p["N"] for p in parts]),
                 C=np.concatenate([p["col"] for p in parts]), U0=np.concatenate([p["uv"][0] for p in parts]), U1=np.concatenate([p["uv"][1] for p in parts]), U2=np.concatenate([p["uv"][2] for p in parts]),
                 M=np.concatenate([np.full(len(p["T"]), mats.index(p["mat"])) for p in parts]), mats=np.array(mats))


def made(V, T, mat, uv0=None, uv1=(1.0, 0.5), uv2=(0.0, 0.0), col=(0.6, 0, 0, 0), smooth=50.0):
    """A part for H.write from points in metres. uv1, uv2 and col: one value for all, or one for every point."""
    B = np.asarray(V, float) * [1000.0, -1000.0, 1000.0]
    T = np.asarray(T)[:, ::-1]                                       # the mirror turns them round
    full = lambda v, n: np.broadcast_to(np.asarray(v, float), (len(B), n))      # noqa: E731
    uv0 = np.stack([V[:, 0] + V[:, 1], -V[:, 2]], -1) if uv0 is None else np.asarray(uv0, float)
    return dict(V=B, T=T, N=H.corner(B, T, smooth), mat=mat, uv=[uv0[T], full(uv1, 2)[T], full(uv2, 2)[T]], col=np.clip(full(col, 4), 0, 1).copy())


def plain(name, blocks):
    """The shape one bumps into."""
    parts = [made(V, T, "Rock", smooth=30.0) for V, T in blocks]
    H.OUT = OUT
    H.write("SM_Shaft31_%s_Walk" % name, parts)


# ------------------------------------------------------------------ the bricks, painted: 8 x 12 long faces, 20 x 6 short ones of bricks on edge; 0.5 mm to a pixel
PIX, SIDE = 0.5, 12.0                                                # mm to a pixel; so much of a brick's flank lies round each face
LONGF, EDGEF = (225.0, 75.0), (75.0, 112.0)
CELL_L, CELL_E = (512, 198), (204, 272)                              # pixels
ATLAS = 4096


def cell_of(kind, i):
    """Corner (px) of the i-th picture, its size (px)."""
    if kind == 0:
        return (i % 8) * CELL_L[0], (i // 8) * CELL_L[1], CELL_L
    return (i % 20) * CELL_E[0], 12 * CELL_L[1] + (i // 20) * CELL_E[1], CELL_E


def paint_bricks():
    n = ATLAS
    X, Y = np.meshgrid(((np.arange(n) + 0.5) * PIX * 0.001).astype(F), ((np.arange(n) + 0.5) * PIX * 0.001).astype(F))
    P = np.stack([X, 0 * X, Y], -1)
    n1, n2, n3, n4 = f_(P, 0.060, 1, 4), f_(P, 0.016, 2, 4), f_(P, 0.0042, 3, 3), f_(P * [1, 1, 6.0], 0.050, 4, 4)
    d, t = np.full((n, n), -30.0, F), np.zeros((n, n, 6), F)
    g = rng(3101)
    items = [(0, i) for i in range(96)] + [(1, i) for i in range(120)]
    h = np.zeros((n, n), F)
    for kind, i in items:
        x0, y0, (w, hh) = cell_of(kind, i)
        fw, fh = LONGF if kind == 0 else EDGEF
        s = (slice(y0, y0 + hh), slice(x0, x0 + w))
        u = (np.arange(w) + 0.5 - w / 2) * PIX
        v = (np.arange(hh) + 0.5 - hh / 2) * PIX
        U, V_ = np.meshgrid(u, v)
        e = np.minimum(fw / 2 - np.abs(U), fh / 2 - np.abs(V_))      # mm inside the edge
        d[s] = e + 1.0 * n2[s]
        r = g.random(6)
        t[s] = r
        q = 0.9 * n1[s] + 0.55 * n2[s] + 0.22 * n3[s]
        q = q + (r[0] - 0.5) * 2.2 * (U / fw) + (r[1] - 0.5) * 1.6 * (V_ / fh)      # not one of them is flat
        for _ in range(int(g.integers(1, 5))):                       # creases from the mould, stones, a corner that went
            a, b, c = g.uniform(-0.5, 0.5, 2) * [fw, fh], g.uniform(0, TAU), g.uniform(12, 70)
            k = (U - a[0]) * math.cos(b) + (V_ - a[1]) * math.sin(b), -(U - a[0]) * math.sin(b) + (V_ - a[1]) * math.cos(b)
            q -= g.uniform(0.5, 1.8) * np.exp(-((k[1] + 2.0 * n2[s] + 3 * n1[s]) / g.uniform(0.8, 2.2)) ** 2) * sm(c, c * 0.6, np.abs(k[0]))
        for _ in range(int(g.integers(0, 4))):
            a = g.uniform(-0.5, 0.5, 2) * [fw, fh]
            q -= g.uniform(1.0, 4.0) * sm(1.0, 0.55, np.hypot(U - a[0], V_ - a[1]) / g.uniform(3, 9) + 0.35 * n2[s])
        if r[2] > 0.62:                                              # its skin has come off in places
            q -= 2.6 * sm(0.18, 0.26, n1[s] + 0.35 * n2[s] + (r[3] - 0.55))
        h[s] = q
    inside = sm(-1.0, 1.5, d)
    lo = -3.5 * sm(7.0, 0.0, d) ** 1.6 * (0.55 + 0.6 * np.clip(n1 + 0.5, 0, 1.2)) + np.where(d < 0, 0.9 * n2 + 0.4 * n3, 0)      # worn edges
    h = h + lo
    skin = sm(0.18, 0.26, n1 + 0.35 * n2 + (t[..., 3] - 0.55)) * (t[..., 2] > 0.62) * inside
    red = np.stack([0.150 + 0.085 * t[..., 0], 0.050 + 0.034 * t[..., 0] + 0.012 * t[..., 1], 0.029 + 0.016 * t[..., 1]], -1)
    red = np.where((t[..., 4] > 0.86)[..., None], np.array([0.050, 0.036, 0.033], F), red)      # overburnt
    red = np.where((t[..., 4] < 0.10)[..., None], np.array([0.235, 0.120, 0.062], F), red)      # hardly burnt
    col = red * np.clip(1 + 0.24 * n1 + 0.20 * n2 + 0.17 * n3 + 0.10 * n4, 0.35, 1.9)[..., None]
    col = col + (np.array([0.215, 0.098, 0.052], F) * np.clip(1 + 0.3 * n2 + 0.2 * n3, 0.4, 1.8)[..., None] - col) * (0.8 * skin)[..., None]      # where the skin came off: raw and brighter
    grain = sm(0.42, 0.62, f_(P, 0.0075, 6, 2))
    col = col + (np.array([0.290, 0.225, 0.165], F) - col) * (0.55 * grain * inside)[..., None]      # grains of quartz and lime
    lime = sm(3.0, -4.0, d + 3.0 * n1 + 1.5 * n2) * sm(-0.35, 0.35, f_(P, 0.10, 7, 3))
    col = col + (np.array([0.200, 0.180, 0.145], F) * (1 + 0.25 * n2)[..., None] - col) * (0.85 * lime)[..., None]      # mortar on its edges
    h = h + 0.9 * lime
    big = cv2.GaussianBlur(h, (0, 0), 24)
    ao = np.clip(1 - 0.5 * sm(0, 1, (cv2.GaussianBlur(h, (0, 0), 6) - h) / 1.6), 0.25, 1) * (0.35 + 0.65 * sm(-12.0, 1.0, d))
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * PIX), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * PIX)
    nn = np.stack([-gx, -gy], -1)
    nn = nn / np.sqrt(1 + (nn ** 2).sum(-1, keepdims=True))
    H.OUT = OUT
    hi = np.clip(0.5 + (h - big) / 5.0, 0, 1)
    bc = np.concatenate([G.to_srgb(np.clip(col, 0, 1)), hi[..., None]], -1)
    rough = np.clip(0.86 + 0.06 * n2 - 0.10 * (t[..., 4] > 0.86) + 0.05 * skin, 0, 1)
    nra = np.stack([nn[..., 0] * 0.5 + 0.5, nn[..., 1] * 0.5 + 0.5, rough, ao], -1)
    for k, im in (("BCH", bc), ("NRA", nra)):
        cv2.imwrite(os.path.join(OUT, "T_Shaft31_Brick_%s.png" % k), (np.clip(im, 0, 1)[..., [2, 1, 0, 3]] * 255 + 0.5).astype(np.uint8))
    print("   bricks: %d painted" % len(items), flush=True)


# ------------------------------------------------------------------ the lining
BULGES = [(100, -5.2, 0.85, 1.05, -0.075), (188, -9.7, 0.75, 0.80, -0.058), (-78, -12.1, 0.90, 0.55, -0.050), (-32, -2.7, 0.60, 0.50, 0.032), (20, -7.6, 0.7, 0.6, 0.028), (150, -13.0, 0.6, 0.5, -0.030)]      # where (degrees from east over south, z), half its size (m), how far outwards


def out_of_round(a, z):
    """How far the lining stands outside its circle there (m)."""
    P = np.stack([np.cos(a), np.sin(a), 0.55 * z], -1)
    d = 0.016 * f_(P, 1.5, 11, 3) + 0.004 * f_(P, 0.35, 12, 2)
    for a0, z0, wa, wz, h in BULGES:
        s = ((np.degrees(a) - a0 + 180) % 360 - 180) / 360 * TAU * R0
        d = d + h * np.exp(-(s / wa) ** 2 - ((z - z0) / wz) ** 2)
    return d * sm(-0.62, -1.3, z) * sm(FOOT + 0.05, FOOT + 0.8, z)


def on_wall(a, z, d=0.0):
    """A point on the lining's face: a from the east over the south (radians), z, d metres behind it."""
    r = R0 + out_of_round(a, z) + d
    return np.stack([axis(z) + r * np.cos(a), r * np.sin(a), np.broadcast_to(z, np.shape(r))], -1)


def frame_on_wall(a, z):
    """Place, along, up, out of the wall into the shaft."""
    e = 0.02
    p = on_wall(a, z)
    t = unit(on_wall(a + e / R0, z) - on_wall(a - e / R0, z))
    u = unit(on_wall(a, z + e) - on_wall(a, z - e))
    n = np.cross(u, t)                                               # x east, y south, z up is a left handed count: checked against the axis below
    c = np.stack([axis(z), 0 * z, z], -1) - p
    n = np.where((n * c).sum(-1, keepdims=True) < 0, -n, n)
    return p, t, u, unit(n)


def courses():
    """Five courses of long faces, one of bricks on edge, and so on: (middle, kind)."""
    out, z = [], -0.625
    k = 0
    while True:
        kind = 1 if k % 6 == 5 else 0
        h = 0.1215 if kind else 0.0845
        if z - h < FOOT + 0.225:
            return out, z
        out.append((z - h / 2, kind))
        z -= h
        k += 1


GONE = {"one": [(9, 4), (22, 17), (31, 26), (47, 9), (56, 21), (66, 29), (78, 3), (97, 24), (109, 12), (131, 6), (140, 19)],
        "some": [(84, 13), (84, 14), (85, 13), (85, 14), (86, 14), (121, 22), (122, 22), (122, 23)]}      # course, brick


def lay():
    """Where each brick lies: course, place in it, angle, z, kind, half its size (m)."""
    rows, foot = courses()
    g = rng(3102)
    out = []
    for c, (z, kind) in enumerate(rows):
        n = 86 if kind else 31
        off = g.uniform(-0.05, 0.05) + (0.5 if c % 2 else 0.0)
        for i in range(n):
            a = (i + off + g.normal(0, 0.012)) / n * TAU
            out.append((c, i, a, z, kind))
    B = np.array(out)
    P = np.stack([np.cos(B[:, 2]), np.sin(B[:, 2]), 0.5 * B[:, 3]], -1)
    B[:, 3] += 0.0085 * f_(P, 1.3, 13, 2) + g.normal(0, 0.0012, len(B))      # no course runs dead level
    return B, foot


def bricks():
    B, foot = lay()
    gone = {k for v in GONE.values() for k in v}
    away = np.array([(int(b[0]), int(b[1])) in gone and b[4] == 0 for b in B])
    print("   %d bricks, %d gone" % (len(B), away.sum()), flush=True)
    parts = []
    for kind, m, face in ((0, 12, LONGF), (1, 8, EDGEF)):
        b = B[(B[:, 4] == kind) & ~away]
        k = len(b)
        g = rng(3110 + kind)
        hx, hz = face[0] / 2000 + g.normal(0, 0.0012, k), face[1] / 2000 + g.normal(0, 0.0009, k)
        p, t, u, n = frame_on_wall(b[:, 2], b[:, 3])
        q = np.radians(g.normal(0, 0.55, k))[:, None]                 # laid a little askew
        t, u = np.cos(q) * t + np.sin(q) * u, np.cos(q) * u - np.sin(q) * t
        ta, tb = np.radians(g.normal(0, 1.0, k))[:, None], np.radians(g.normal(0, 1.3 if kind == 0 else 1.0, k))[:, None]
        deep = np.clip(g.normal(0, 0.0024, k), -0.006, 0.006) + np.where(g.random(k) < 0.03, g.uniform(-0.016, 0.010, k), 0)      # some stand out, some have sunk in
        c = 0.0045                                                   # the outline: twelve points on a long face, eight on a short one
        if m == 12:
            o = np.array([(-1, -1, c, 0), (-0.36, -1, 0, 0), (0.36, -1, 0, 0), (1, -1, -c, 0), (1, -1, 0, c), (1, 0.05, 0, 0), (1, 1, 0, -c), (1, 1, -c, 0), (0.3, 1, 0, 0), (-0.42, 1, 0, 0), (-1, 1, c, 0), (-1, 0, 0, 0)])
        else:
            o = np.array([(-1, -1, c, 0), (1, -1, -c, 0), (1, -1, 0, c), (1, 1, 0, -c), (1, 1, -c, 0), (-1, 1, c, 0), (-1, 1, 0, -c), (-1, -1, 0, c)])
        x, y = o[:, 0] * hx[:, None] + o[:, 2], o[:, 1] * hz[:, None] + o[:, 3]
        x, y = x + g.normal(0, 0.0009, x.shape), y + g.normal(0, 0.0009, y.shape)
        chip = np.where(g.random(x.shape) < 0.055, g.uniform(0.004, 0.015, x.shape), 0.0)
        x, y = x - np.sign(x) * chip * 0.9, y - np.sign(y) * chip * 0.7
        rim = 0.0032 + 0.5 * chip
        X = np.stack([x * 1.004, x, x - np.sign(x) * rim * (np.abs(x) > 0.6 * hx[:, None]), 0 * x], 1)      # rings: behind, edge, face
        Y = np.stack([y * 1.01, y, y - np.sign(y) * rim * (np.abs(y) > 0.6 * hz[:, None]), 0 * y], 1)
        W = np.stack([np.full(x.shape, -0.028), -0.0026 - 0.45 * chip + g.normal(0, 0.0004, x.shape), 0.0 * x + g.normal(0, 0.0004, x.shape), 0 * x + 0.0006], 1)
        W = W + np.tan(ta)[:, None] * X * (W > -0.02) + np.tan(tb)[:, None] * Y * (W > -0.02) + deep[:, None, None]
        P = p[:, None, None] + X[..., None] * t[:, None, None] + Y[..., None] * u[:, None, None] + W[..., None] * n[:, None, None]
        # the pictures: which one, turned over or not; the flanks go on in the margin round the face
        pic = g.integers(0, 96 if kind == 0 else 120, k)
        C0 = np.array([cell_of(kind, i)[:2] for i in range(96 if kind == 0 else 120)], float)[pic] + np.array(CELL_L if kind == 0 else CELL_E) / 2
        s1, s2 = np.where(g.random(k) < 0.5, 1.0, -1.0), np.where(g.random(k) < 0.5, 1.0, -1.0)
        grow = np.stack([np.full(x.shape, 0.0105), np.full(x.shape, 0.0008), 0 * x, 0 * x], 1)
        uu = (C0[:, 0, None, None] + s1[:, None, None] * (X + np.sign(X) * grow * (np.abs(X) > 0.6 * hx[:, None, None])) * 1000 / PIX) / ATLAS
        vv = 1 - (C0[:, 1, None, None] - s2[:, None, None] * (Y + np.sign(Y) * grow * (np.abs(Y) > 0.6 * hz[:, None, None])) * 1000 / PIX) / ATLAS
        idx = np.arange(4 * m).reshape(4, m)
        a, b_, c_, d_ = idx[:-1], np.roll(idx, -1, 1)[:-1], np.roll(idx, -1, 1)[1:], idx[1:]
        T1 = np.concatenate([np.stack([a[0], b_[0], c_[0]], 1), np.stack([a[0], c_[0], d_[0]], 1), np.stack([a[1], b_[1], c_[1]], 1), np.stack([a[1], c_[1], d_[1]], 1), np.stack([a[2], b_[2], c_[2]], 1)])      # the innermost ring is one point
        T = (T1[None] + (np.arange(k) * 4 * m)[:, None, None]).reshape(-1, 3)
        V = P.reshape(-1, 3)
        fn = np.cross(V[T1[-1, 1]] - V[T1[-1, 0]], V[T1[-1, 2]] - V[T1[-1, 0]])      # which way do they look
        if (fn * n[0]).sum() < 0:
            T = T[:, ::-1]
        ring = np.broadcast_to(np.arange(4)[None, :, None], P.shape[:3]).ravel()
        tone = np.repeat(g.random(k), 4 * m)
        cav = np.array([0.12, 0.72, 0.95, 0.85])[ring]
        parts.append(made(V, T, "Brick", uv0=np.stack([uu.ravel(), vv.ravel()], -1), uv1=np.stack([np.full(len(V), 1.0), tone], -1), uv2=np.stack([np.repeat(np.clip((deep - 0.002) / 0.010, 0, 1), 4 * m), 0 * tone], -1),
                          col=np.stack([cav, 0 * cav, 0 * cav, 0 * cav], -1), smooth=38.0))
    return parts, B[away], foot


def patch(a, z, d):
    """A sheet of points over (angle, z), d behind the wall; it looks into the shaft."""
    V = on_wall(a, z, d).reshape(-1, 3)
    T = H.lattice(np.zeros(a.shape + (3,)))
    c = V[T].mean(1)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (fn * (np.stack([axis(c[:, 2]), 0 * c[:, 2], c[:, 2]], -1) - c)).sum(-1).mean() < 0:
        T = T[:, ::-1]
    return V, T


def mortar(gone, foot):
    """What lies in the joints, and the holes where bricks have gone."""
    n = 140
    a, z = np.meshgrid(np.arange(n + 1) / n * TAU, np.linspace(-0.60, FOOT + 0.10, 262), indexing="ij")
    a = a + 0.35 * TAU / n * (np.arange(262) % 2) * (np.arange(n + 1)[:, None] % n > 0)
    P = on_wall(a, z)
    d = 0.0090 + 0.0045 * f_(P, 0.30, 21, 3) + 0.0030 * f_(P, 0.09, 22, 2) - 0.0075 * sm(0.25, 0.6, f_(P, 0.7, 23, 3)) + 0.012 * sm(0.30, 0.65, f_(P, 0.55, 24, 3))      # here pressed out flush, there washed out
    V, T = patch(a, z, d)
    c = on_wall(a, z, 0.0).reshape(-1, 3)[T].mean(1)
    keep = np.ones(len(T), bool)
    blocks = []
    todo = [tuple(g) for g in gone]
    while todo:                                                      # bricks that went together leave one hole
        part, grew = [todo.pop(0)], True
        while grew:
            grew = False
            for q in list(todo):
                if any(abs(q[0] - p[0]) <= 1 and abs(q[2] - p[2]) < 0.24 for p in part):
                    part.append(q)
                    todo.remove(q)
                    grew = True
        p = np.array(part)
        a0, a1, z0, z1 = p[:, 2].min() - 0.165, p[:, 2].max() + 0.165, p[:, 3].min() - 0.105, p[:, 3].max() + 0.105
        A, Z = np.meshgrid(np.arange(a0, a1, 0.0105 / R0), np.arange(z0, z1, 0.0095), indexing="ij")
        Q = on_wall(A, Z)
        w = np.full(A.shape, -1.0)
        for _, _, ab, zb, _ in part:
            w = np.maximum(w, np.minimum(0.1185 - np.abs((A - ab) * R0), 0.0445 - np.abs(Z - zb)))
        w = w + 0.004 * f_(Q, 0.05, 25, 3)
        inn = sm(-0.004, 0.007, w)
        dd = 0.0300 + inn * (0.074 + 0.012 * f_(Q, 0.11, 26, 3) + 0.006 * f_(Q, 0.035, 27, 2))
        v, t = patch(A, Z, dd)
        blocks.append((v, t, inn.ravel()))
        ca, cz = np.arctan2(c[:, 1], c[:, 0] - axis(c[:, 2])), c[:, 2]
        for _, _, ab, zb, _ in part:
            keep &= ~((np.abs((ca - ab + math.pi) % TAU - math.pi) * R0 < 0.140) & (np.abs(cz - zb) < 0.066))
    out = [made(V, T[keep], "Brick", uv1=(2.0, 0.5), col=(0.35, 0, 0, 0), smooth=70)]
    for v, t, inn in blocks:
        out.append(made(v, t, "Brick", uv1=(2.0, 0.5), col=np.stack([0.35 - 0.25 * inn, 0 * inn, 0 * inn, 0 * inn], -1), smooth=60))
    return out


def tube(path, r, m=6):
    """A round thing along a path of points; r: one radius or one for each point."""
    path = np.asarray(path, float)
    r = np.broadcast_to(np.asarray(r, float), (len(path),))
    d = unit(np.gradient(path, axis=0))
    up = np.array([0.31, 0.17, 0.93])
    s = unit(np.cross(d, up))
    w = np.cross(d, s)
    a = np.arange(m) / m * TAU
    V = (path[:, None] + (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * w[:, None]) * r[:, None, None]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(path) - 1), np.arange(m), indexing="ij")
    k = lambda p, q: (p * m + q % m).ravel()      # noqa: E731
    T = np.concatenate([np.stack([k(i, j), k(i, j + 1), k(i + 1, j + 1)], 1), np.stack([k(i, j), k(i + 1, j + 1), k(i + 1, j)], 1)])
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    c = V[T].mean(1) - np.repeat(path[:-1], m, 0).repeat(1, 0)[np.tile(np.arange(len(T) // 2), 2)]
    if (fn * c).sum(-1).mean() < 0:
        T = T[:, ::-1]
    return V, T


def roots():
    """What the lime trees of the churchyard sent down through the joints."""
    g = rng(3131)
    out = []
    for k in range(30):
        a, z = math.radians(g.choice([25, 60, 140, 200, 235, 310]) + g.normal(0, 14)), -g.uniform(0.75, 4.6)
        L, r = g.uniform(0.25, 1.35), g.uniform(0.0010, 0.0034)
        for side in range(1 + int(g.integers(0, 4))):
            m = max(6, int(L / 0.035))
            s = np.linspace(0, 1, m)
            wob = np.cumsum(g.normal(0, 0.014, m)) * (0.3 + s)
            aa = a + (wob + side * 0.06 * s * g.normal(0, 1)) / R0
            zz = z - L * s * (1 - 0.35 * side * 0.4) + 0.012 * np.sin(9 * s + k)
            dd = 0.010 - 0.022 * sm(0, 0.12, s) - 0.012 * np.abs(np.sin(5 * s + 2 * k + side)) * s
            P = on_wall(aa, zz, dd)
            V, T = tube(P, r * (1 - 0.75 * s) * (1.0 if side == 0 else 0.55) + 0.0004, 5)
            out.append(made(V, T, "Brick", uv0=np.stack([np.repeat(s * L, 5), np.tile(np.arange(5) / 5 * 0.02, m)], -1), uv1=(5.0, float(g.random())), col=(0.7, 0, 0, 0), smooth=80))
    return out


def solid(block):
    """A closed block of points (i, j, k, 3) on the outside of a box, as sheets that look outwards."""
    c = block.reshape(-1, 3).mean(0)
    V, T, o = [], [], 0
    for s in (block[0], block[-1], block[:, 0], block[:, -1], block[:, :, 0], block[:, :, -1]):
        v = s.reshape(-1, 3)
        t = H.lattice(np.zeros(s.shape))
        fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        if (fn * (v[t].mean(1) - c)).sum() < 0:
            t = t[:, ::-1]
        V.append(v)
        T.append(t + o)
        o += len(v)
    return np.concatenate(V), np.concatenate(T)


def collar():
    """Two courses of dressed stone, 1.5 m across; under them the ledge from which the brick goes on, wider. The haul ropes have worn grooves into it."""
    out, g = [], rng(3141)
    r0 = 0.75
    for c, (z1, z0) in enumerate(((0.0, -0.298), (-0.302, -0.60))):
        n = 9 if c == 0 else 8
        for i in range(n):
            a0, a1 = (i + 0.5 * c) / n * TAU + 0.0045, (i + 1 + 0.5 * c) / n * TAU - 0.0045
            ii, jj, kk = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 16), np.array([0.0, 0.012, 0.03, 0.12, 0.25, 0.38, 0.49]) / 0.49, indexing="ij")
            a, z, r = a0 + (a1 - a0) * ii, z0 + (z1 - z0) * jj, r0 + 0.49 * kk
            z = z - (0.05 * sm(0.87, 1.0, r) * jj if c == 0 else 0.0)          # behind the kerb it goes under the crypt's flags: its top lay around the kerb like a black and white ring
            e = np.minimum(np.minimum(ii, 1 - ii) * (a1 - a0) * r0, np.minimum(jj, 1 - jj) * (z1 - z0))      # its edges are broken
            P = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
            face = np.exp(-kk * 14)
            r = r + face * (0.009 * sm(0.016, 0.0, e) ** 1.5 + 0.0035 * f_(P, 0.12, 141 + c, 3) + 0.003 * g.normal() + 0.012 * sm(0.45, 0.7, f_(P, 0.16, 143, 3)))
            low = sm(0.06, 0.0, z - z0) * (c == 1)
            for deg, w, deep in ((4, 0.028, 0.030), (171, 0.024, 0.022), (186, 0.018, 0.012)):      # where ropes ran
                s = ((np.degrees(a) - deg + 180) % 360 - 180) / 360 * TAU * r0
                r = r + face * deep * np.exp(-(s / w) ** 2) * (0.4 + 0.6 * low + 0.3 * sm(-0.05, 0.0, z))
            z = z + (jj == 0) * (0.004 * f_(P, 0.2, 145, 3)) + sm(0.02, 0.0, kk * 0.49) * sm(0.02, 0.0, z - z0) * 0.008 * (c == 1)
            P = np.stack([axis(z) + r * np.cos(a), r * np.sin(a), z], -1)
            V, T = solid(P)
            m = V[T].mean(1)
            rr = np.hypot(m[:, 0] - axis(m[:, 2]), m[:, 1])
            T = T[(rr < 1.235)]
            out.append(made(V, T, "Brick", uv1=(3.0, float(g.random())), col=(0.62, 0, 0, 0), smooth=42))
    a, z = np.meshgrid(np.linspace(0, TAU, 97), np.linspace(-0.004, -0.596, 14), indexing="ij")      # mortar between them
    V = np.stack([axis(z) + (r0 + 0.011) * np.cos(a), (r0 + 0.011) * np.sin(a), z], -1).reshape(-1, 3)
    T = H.lattice(np.zeros(a.shape + (3,)))
    fn = np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])
    T = T if (fn * -V[T[0]].mean(0)).sum() > 0 else T[:, ::-1]
    out.append(made(V, T, "Brick", uv1=(2.0, 0.5), col=(0.25, 0, 0, 0), smooth=80))
    return out


def curb():
    """The iron ring that carries the brickwork: six pieces, bolted at their lugs; it stands 0.10 m into the shaft."""
    out = []
    zt, zb, ri, ro = -13.985, -14.200, 1.05, 1.24
    prof = np.array([(ro, zt), (ri + 0.006, zt), (ri + 0.0015, zt - 0.0015), (ri, zt - 0.006), (ri, zt - 0.034), (ri + 0.004, zt - 0.040), (ri + 0.034, zt - 0.050), (ri + 0.040, zt - 0.060), (ri + 0.040, zb + 0.060), (ri + 0.034, zb + 0.050),
                     (ri + 0.004, zb + 0.040), (ri, zb + 0.034), (ri, zb + 0.006), (ri + 0.0015, zb + 0.0015), (ri + 0.006, zb), (ro, zb)])
    a = np.linspace(0, TAU, 145)
    r = prof[None, :, 0] + 0.0016 * f_(np.stack([np.cos(a)[:, None] * prof[None, :, 0], np.sin(a)[:, None] * prof[None, :, 0], np.broadcast_to(prof[None, :, 1], (145, 16))], -1), 0.07, 151, 3)
    V = np.stack([axis(prof[:, 1])[None] + r * np.cos(a)[:, None], r * np.sin(a)[:, None], np.broadcast_to(prof[None, :, 1], r.shape)], -1)
    T = H.lattice(V)
    V = V.reshape(-1, 3)
    c = V[T].mean(1)
    mid = np.stack([axis(c[:, 2]) + 1.16 * np.cos(np.arctan2(c[:, 1], c[:, 0] - axis(c[:, 2]))), 1.16 * np.sin(np.arctan2(c[:, 1], c[:, 0] - axis(c[:, 2]))), np.full(len(c), 0.5 * (zt + zb))], -1)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (fn * (c - mid)).sum() < 0:
        T = T[:, ::-1]
    out.append(made(V, T, "Brick", uv1=(4.0, 0.4), col=(0.6, 0, 0, 0), smooth=40))
    for k in range(6):
        w = math.radians(12 + 60 * k)
        t, n = np.array([-math.sin(w), math.cos(w), 0]), -np.array([math.cos(w), math.sin(w), 0])
        for s in (-1, 1):                                            # the two lugs of a joint
            c = np.array([axis(-14.09) + 1.082 * math.cos(w), 1.082 * math.sin(w), -14.0925]) + t * s * 0.0155
            i, j, l_ = np.meshgrid([-1, -0.86, 0.86, 1], [-1, -0.94, 0.94, 1], [-1, -0.9, 0.9, 1], indexing="ij")
            q = c + (i * 0.0115)[..., None] * t + (j * 0.034)[..., None] * n + (l_ * 0.062)[..., None] * np.array([0, 0, 1.0])
            V, T = solid(q)
            out.append(made(V, T, "Brick", uv1=(4.0, 0.4), col=(0.55, 0, 0, 0), smooth=40))
        for h in (-0.030, 0.030):                                    # a bolt with its nut
            for s, L in ((-1, 0.016), (1, 0.024)):
                c = np.array([axis(-14.09) + 1.066 * math.cos(w), 1.066 * math.sin(w), -14.0925 + h])
                b = np.arange(7) / 6 * TAU + 0.3 * k
                ring = lambda rr, d: c + t * s * d + np.outer(np.cos(b), n) * rr + np.outer(np.sin(b), [0, 0, 1.0]) * rr      # noqa: E731
                V = np.stack([ring(0.0165, 0.026), ring(0.0165, 0.026 + L), ring(0.014, 0.0275 + L), ring(0.0001, 0.0285 + L)])
                T = H.lattice(V)
                V = V.reshape(-1, 3)
                fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
                if (fn * (V[T].mean(1) - c)).sum() < 0:
                    T = T[:, ::-1]
                out.append(made(V, T, "Brick", uv1=(4.0, 0.4), col=(0.7, 0, 0, 0), smooth=30))
    return out


def lining():
    parts, gone, foot = bricks()
    parts += mortar(gone, foot) + roots() + collar() + curb()
    write("Lining", parts)
    a, z = np.meshgrid(np.linspace(0, TAU, 65), np.concatenate([np.linspace(-0.60, -13.985, 90)]), indexing="ij")
    w = [patch(a, z, 0 * a)]
    for prof in (np.array([(0.95, 0.0), (0.75, 0.0), (0.75, -0.60), (1.15, -0.60)]), np.array([(1.15, -13.985), (1.05, -13.985), (1.05, -14.20), (1.24, -14.20)])):
        A = np.linspace(0, TAU, 65)
        V = np.stack([axis(prof[:, 1])[None] + prof[None, :, 0] * np.cos(A)[:, None], prof[None, :, 0] * np.sin(A)[:, None], np.broadcast_to(prof[None, :, 1], (65, 4))], -1)
        T = H.lattice(V)
        V = V.reshape(-1, 3)
        c = V[T].mean(1)
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        b = np.arctan2(c[:, 1], c[:, 0] - axis(c[:, 2]))
        inside = np.stack([axis(c[:, 2]) + 1.25 * np.cos(b), 1.25 * np.sin(b), np.full(len(c), prof[:, 1].mean())], -1)
        if (fn * (c - inside)).sum() < 0:
            T = T[:, ::-1]
        w.append((V, T))
    plain("Lining", w)


# ------------------------------------------------------------------ the rock
# seams of ironstone: how high their middle lies, how thick they are (m); td_ue_shaft31.py knows the same list
SEAMS = [(-16.20, 0.36), (-22.90, 0.22), (-29.40, 0.45), (-36.70, 0.18), (-41.20, 0.30), (-47.70, 0.65), (-53.30, 0.20), (-58.80, 0.35), (-65.10, 0.25), (-70.60, 0.40), (-77.30, 0.20), (-83.40, 0.50), (-90.20, 0.22),
         (-96.80, 0.35), (-103.50, 0.80), (-111.00, 0.30), (-115.60, 0.20)]
# where he sounds the rock, and where something hangs on it: x, y, z, the direction in which its face looks, how far round it is flat (m)
FLATS = [((1.375, -0.55, -16.20), (-1, 0, 0), 0.46), ((1.34, 0.15, -16.90), (-1, 0, 0), 0.40), ((1.32, 0.72, -16.50), (-1, 0, 0), 0.36), ((1.34, 0.42, -17.00), (-1, 0, 0), 0.30),
         ((2.62, -0.45, -71.95), (0, 1, 0), 0.34), ((2.97, 0.06, -71.90), (-1, 0, 0), 0.36)]
JOIN = -114.6                                                        # here the landing's rock begins
NICHE = (2.97, 0.45, -73.0, 1.90)                                    # the refuge: its back wall, half its width, its sill, its height
HOLE = 0.0190                                                        # half a drill hole's width


def _lifts():
    """The shaft was sunk in rounds: drill, charge, fire, muck out. Each one flares a little outwards."""
    g, z = rng(3151), [FOOT]
    while z[-1] > -119.5:
        z.append(z[-1] - g.uniform(1.25, 1.75))
    return np.array(z)


LIFTS = _lifts()
_g = rng(3152)
BEDS = FOOT + 1.0 - np.cumsum(_g.uniform(0.09, 0.40, 460))           # the rock's own beds: their upper edges
WIDE = _g.uniform(0.26, 0.92, 461)
OFF = _g.uniform(0, 50, 461)


def hash_(i, j, k):
    v = np.sin(i * 12.9898 + j * 78.233 + k * 37.719) * 43758.5453
    return v - np.floor(v)


def section(x, y, z):
    """Metres to the shaft's even wall (positive inside it), how far round it (m, from the east over the south)."""
    X = x - axis(z)
    e = np.maximum(1.30, 1.615 + 0.012 * z)                          # where he hangs, from -17.5 down, nothing reaches into x 1.0 to 1.5
    e = 1.15 + (e - 1.15) * sm(-17.14, -17.46, z)                    # over that, under the lining, the wall goes on straight down: there he looks for good rock; then it falls back under a brow
    w = 1.15 + 0.15 * sm(-14.4, -16.4, z)
    b = 1.15 - 0.05 * sm(-14.4, -17.0, z)
    n = 2.0 + 2.8 * sm(-14.3, -15.9, z)
    a = np.where(X > 0, e, w)
    q = (np.abs(X / a) ** n + np.abs(y / b) ** n) ** (1 / n)
    return (1 - q) * np.minimum(a, b), np.arctan2(y / b, X / a) * 1.22


def broken_rock(P, s, fine=1.0, rounds=1.0):
    """How much deeper the wall lies there than the even one (m): rounds, beds and joints, and what broke between them."""
    x, y, z = P.T
    zz = z + 0.10 * f_(P, 1.1, 161, 3)
    k = np.clip(np.searchsorted(-LIFTS, -zz, side="right") - 1, 0, len(LIFTS) - 2)
    u = np.clip((LIFTS[k] - zz) / (LIFTS[k] - LIFTS[k + 1]), 0, 1)
    amp = np.clip(0.80 + 0.75 * f_(np.stack([x, y, k * 9.7], -1), 1.7, 162, 2), 0.15, 1.5)
    n = (0.010 + 0.105 * u) * amp * rounds
    zb = z + 0.05 * f_(P, 0.9, 163, 3)
    i = np.searchsorted(-BEDS, -zb, side="right")
    c = (s + OFF[i] + 0.05 * f_(P, 0.35, 164, 2)) / WIDE[i]
    j = np.floor(c)
    h1, h2, h3 = hash_(i, j, 1.0), hash_(i, j, 2.0), hash_(i, j, 3.0)
    top = np.where(i > 0, BEDS[np.maximum(i - 1, 0)], 0.0)
    t = np.clip((top - zb) / np.maximum(top - BEDS[np.minimum(i, len(BEDS) - 1)], 0.05), 0, 1) - 0.5
    n = n + 0.085 * (h1 - 0.45) + (c - j - 0.5) * WIDE[i] * 0.24 * (h2 - 0.5) + t * 0.11 * (h3 - 0.5)
    seam = np.max([sm(0.03, -0.03, np.abs(z - a + 0.03 * f_(P, 0.8, 165, 2)) - b / 2) for a, b in SEAMS], axis=0)
    n = n + seam * (-0.030 + 0.055 * f_(P, 0.26, 166, 2))              # ironstone is harder and breaks in lumps
    return n + 0.050 * f_(P, 1.9, 167, 3) + fine * (0.020 * f_(P, 0.42, 168, 3) + 0.007 * f_(P, 0.13, 169, 2))


def _drilled():
    """Half drill holes: where each begins and ends. They follow the flare of their round and end in a hole in the ledge under it."""
    g, out = rng(3153), []
    for k in range(len(LIFTS) - 1):
        z1, z0 = LIFTS[k], LIFTS[k + 1]
        m = int(g.integers(13, 17))
        for i in range(m):
            if g.random() > (0.34 if z1 < -15 else 0.15):
                continue
            a = (i + g.uniform(-0.25, 0.25)) / m * TAU
            u0 = max(0.02, g.uniform(-0.35, 0.65))
            u1 = g.uniform(max(u0 + 0.25, 0.7), 1.04)
            if u0 > 0.7:
                continue
            lean = g.normal(0, 0.03)
            p = []
            for u in (u0, u1):
                z = z1 + (z0 - z1) * u
                c, s_ = math.cos(a + lean * u), math.sin(a + lean * u)
                r = np.linspace(0.6, 1.9, 1301)
                d, _ = section(axis(z) + r * c, r * s_, np.full(len(r), z))
                p.append((axis(z) + r[np.argmin(np.abs(d + 0.012 + 0.095 * u))] * c, r[np.argmin(np.abs(d + 0.012 + 0.095 * u))] * s_, z))
            p = np.array(p)
            o = (0.012 + 0.095 * u0, 0.012 + 0.095 * u1)
            if any(np.linalg.norm(p.mean(0) - f[0]) < f[2] + 0.55 for f in FLATS) or (p[:, 0].min() > 1.4 and p[0, 2] < -70.6 and p[1, 2] > -73.8 and abs(p[:, 1]).min() < 0.75):
                continue
            if any(abs(abs(q[1]) - 1.1) < 0.35 and abs(q[2] - zb) < 0.5 and abs(q[0] - axis(q[2]) + 0.10) < 0.35 for q in p for zb in BEAMS):
                continue
            out.append(np.concatenate([p, np.array(o)[:, None]], 1))
    return np.array(out)                                             # (n, 2, 4): both ends, and how far behind the even wall they lie


DRILLED = _drilled()


def to_lines(P, S):
    """Distance of points from the nearest of some drill holes, and how far behind the even wall that lies there."""
    best, at = np.full(len(P), 9.0), np.zeros(len(P))
    for h in S:
        a, b = h[0, :3], h[1, :3]
        q = (P[:, 2] < a[2] + 0.4) & (P[:, 2] > b[2] - 0.4) & (np.abs(P[:, 0] - 0.5 * (a[0] + b[0])) < 0.6) & (np.abs(P[:, 1] - 0.5 * (a[1] + b[1])) < 0.6)
        if q.any():
            e = b - a
            t = np.clip((P[q] - a) @ e / (e @ e), 0, 1)
            d = np.linalg.norm(P[q] - a - t[:, None] * e, axis=1)
            better = d < best[q]
            i = np.nonzero(q)[0][better]
            best[i], at[i] = d[better], (h[0, 3] + (h[1, 3] - h[0, 3]) * t)[better]
    return best, at


def _splits():
    """Cracks through the places that sound wrong (C and R2): thin lines that fork, on the rock's face."""
    g, out = rng(3157), []
    for at, u, v, spread in ((np.array([1.318, 0.72, -16.50]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), 0.34), (np.array([2.972, 0.06, -71.90]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), 0.36)):
        for a0, L in ((72, 1.0), (-100, 0.9), (160, 0.7), (20, 0.55), (-40, 0.45)):
            p, a = np.array([0.02, -0.01]), math.radians(a0 + g.normal(0, 8))
            for _ in range(int(9 * L)):
                q = p + 0.045 * np.array([math.cos(a), math.sin(a)])
                out.append([np.append(at + u * p[0] + v * p[1], 0.0), np.append(at + u * q[0] + v * q[1], 0.0)])
                p, a = q, a + g.normal(0, 0.42)
                if np.hypot(*p) > spread:
                    break
    out = np.array(out)                                              # each from its upper end to its lower one
    turn = out[:, 0, 2] < out[:, 1, 2]
    out[turn] = out[turn][:, ::-1]
    return out


SPLITS = _splits()


def rock(x, y, z, fine=1.0, holes=True):
    """The shaft's rock wall: metres, positive in the open. fine: how much of the small forms; holes: drill holes, sockets, cracks."""
    shape = np.shape(x)
    x, y, z = (np.asarray(v, float).ravel() for v in np.broadcast_arrays(x, y, z))
    v, s = section(x, y, z)
    near = np.abs(v) < 0.75
    P = np.stack([x[near], y[near], z[near]], -1)
    if len(P):
        d = v[near]
        n = np.clip(broken_rock(P, s[near], fine), -0.075, 0.26)
        w = d + n
        for (a, b, c), look, r in FLATS[:4]:
            q = np.sqrt((P[:, 1] - b) ** 2 + (P[:, 2] - c) ** 2)
            k = np.exp(-(q / r) ** 6) * (np.abs(P[:, 0] - a) < 0.5)
            w = w + (a - P[:, 0] + 0.35 * np.clip(n - 0.03, -0.03, 0.03) - w) * k
        for zb in BEAMS:                                             # sockets for the beams, cut with the pick
            if zb < P[:, 2].max() + 0.4 and zb > P[:, 2].min() - 0.4:
                X = P[:, 0] - (axis(zb) - 0.10)
                w = smax(w, np.minimum(np.minimum(0.135 - np.abs(X), 0.120 - np.abs(P[:, 2] - zb)), 1.40 - np.abs(P[:, 1])) + 0.012 * f_(P, 0.10, 171, 2), 0.02)
        if P[:, 2].min() < -70 and P[:, 2].max() > -74.5:            # the refuge
            bx, hw, sill, high = NICHE
            j = 0.020 * f_(P, 0.28, 172, 3) + 0.006 * f_(P, 0.09, 173, 2)
            flat = np.max([np.exp(-(np.linalg.norm(P - np.array(f[0]), axis=1) / f[2]) ** 6) for f in FLATS[4:]], axis=0)
            top = sill + high - 0.22 * (P[:, 1] / hw) ** 2
            floor = sill - 0.035 * np.exp(-(P[:, 1] / 0.26) ** 2) * sm(2.42, 2.18, P[:, 0]) + 0.15 * j      # level, but at its edge worn by those who stood in it
            box = np.minimum(np.minimum(hw + 0.05 * np.clip(2.5 - P[:, 0], 0, 0.5) - np.abs(P[:, 1]), bx - P[:, 0]), top - P[:, 2]) + j * (1 - flat)
            w = smax(w, np.minimum(np.minimum(box, P[:, 2] - floor), P[:, 0] - 1.2), 0.035)
        u, o = to_lines(P, DRILLED)                                  # beside a drill hole the rock broke through the hole's middle
        i = u < 0.32
        if i.any():
            k = 0.94 * np.exp(-(u[i] / 0.080) ** 2)
            w[i] = w[i] + (d[i] + o[i] - w[i]) * k
            if holes:
                w[i] = np.maximum(w[i], HOLE - u[i])
        if holes:
            w = np.maximum(w, 0.0042 - to_lines(P, SPLITS)[0])
        v[near] = w
    return v.reshape(shape)


def finer(V, T, pick, levels=2):
    """Splits the triangles that pick(middles) chooses into four, their neighbours so that no crack opens."""
    for _ in range(levels):
        q = pick(V[T].mean(1))
        if not q.any():
            break
        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        m = len(T)
        marked = np.unique(e[np.concatenate([q, q, q])], axis=0)
        key = lambda a: a[:, 0].astype(np.int64) * (len(V) + 1) + a[:, 1]      # noqa: E731
        ks = key(marked)
        at = np.searchsorted(ks, key(e))
        hit = (at < len(ks)) & (ks[np.minimum(at, len(ks) - 1)] == key(e))
        mid = np.where(hit, at + len(V), -1).reshape(3, m).T          # the new point on each side of each triangle
        V = np.concatenate([V, 0.5 * (V[marked[:, 0]] + V[marked[:, 1]])])
        n = (mid >= 0).sum(1)
        out = [T[n == 0]]
        a, b, c = T[n == 3].T
        x, y, z = mid[n == 3].T
        out += [np.stack(k, 1) for k in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]
        for r in range(3):                                           # turned so that the first side (or the first two) is split
            t, w = np.roll(T, -r, 1), np.roll(mid, -r, 1)
            one = (n == 1) & (w[:, 0] >= 0)
            a, b, c = t[one].T
            x = w[one, 0]
            out += [np.stack((a, x, c), 1), np.stack((x, b, c), 1)]
            two = (n == 2) & (w[:, 0] >= 0) & (w[:, 1] >= 0)
            a, b, c = t[two].T
            x, y = w[two, 0], w[two, 1]
            out += [np.stack((a, x, c), 1), np.stack((x, b, y), 1), np.stack((x, y, c), 1)]
        T = np.concatenate(out)
    return V, T


def settle(V, q, field, turns=4, h=0.004, most=0.03):
    """Moves the points q onto the field's surface."""
    P = V[q].copy()
    P0 = P.copy()
    for _ in range(turns):
        v = field(*P.T)
        g = np.stack([(field(*(P + d).T) - field(*(P - d).T)) / (2 * h) for d in np.eye(3) * h], 1)
        step = v[:, None] * g / np.maximum((g ** 2).sum(1), 0.15)[:, None]
        P = P - step * np.minimum(1, 0.012 / np.maximum(np.linalg.norm(step, axis=1), 1e-9))[:, None]
        far = np.linalg.norm(P - P0, axis=1)
        P = np.where((far > most)[:, None], P0 + (P - P0) * (most / np.maximum(far, 1e-9))[:, None], P)
    V = V.copy()
    V[q] = P
    return V


def sink(V, q, field):
    """The points q go outwards, away from the shaft's middle, until they meet rock: so a drill hole becomes a trough."""
    P = V[q]
    d = np.stack([P[:, 0] - axis(P[:, 2]), P[:, 1], 0 * P[:, 0]], -1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    last, prev = np.zeros(len(P)), field(*P.T)
    open_ = prev > 0.0008
    for t in np.arange(1, 24) * 0.0019:
        v = field(*(P + d * t).T)
        end = open_ & (v <= 0)
        last[end] = t - 0.0019 * v[end] / np.minimum(v[end] - prev[end], -1e-6)
        open_ &= v > 0
        prev = v
    V = V.copy()
    V[q] = P + d * last[:, None]
    return V


def edges_of(P):
    """How near a place lies to something that wants fine triangles (m): drill holes, the sockets' rims, the refuge's rim."""
    d, _ = to_lines(P, DRILLED)
    d = d - HOLE
    for zb in BEAMS:
        if P[:, 2].min() - 1 < zb < P[:, 2].max() + 1:
            q = np.maximum(np.abs(P[:, 0] - axis(zb) + 0.10) - 0.135, np.abs(P[:, 2] - zb) - 0.120)
            d = np.minimum(d, np.where(np.abs(P[:, 1]) > 0.8, np.maximum(np.abs(q), np.abs(np.abs(P[:, 1]) - 1.14) - 0.13), 9.0))
    if P[:, 2].min() < -70.5 and P[:, 2].max() > -73.5:
        q = np.abs(np.maximum(np.abs(P[:, 1]) - NICHE[1], np.abs(P[:, 2] - NICHE[2] - 0.5 * NICHE[3]) - 0.5 * NICHE[3]))
        d = np.minimum(d, np.where((P[:, 0] > 1.8) & (P[:, 0] < 2.42), q, 9.0))
    return d


def shaft_part(z1, z0, step=0.08):
    """The rock between two heights: surface and what the shader wants to know about it."""
    V, T = cut((-1.65, 3.25, -1.6, 1.6, z0 - 0.3, z1 + 0.3), step, lambda x, y, z: rock(x, y, z, 1.0, False))
    inner = lambda c: (c[:, 2] < z1 - 0.12) & (c[:, 2] > z0 + 0.12)      # noqa: E731    at its ends it stays as it is: the next piece begins there
    k = [len(T)]
    V, T = finer(V, T, lambda c: inner(c) & (edges_of(c) < 0.040), 1)
    k.append(len(T))
    V, T = finer(V, T, lambda c: inner(c) & (edges_of(c) < 0.016), 1)
    k.append(len(T))
    V, T = finer(V, T, lambda c: inner(c) & (to_lines(c, DRILLED)[0] < HOLE + 0.004), 1)
    for h in (0.045, 0.024, 0.013, 0.0075, 0.0055):                  # the cracks are as thin as a pencil's lead
        V, T = finer(V, T, lambda c: to_lines(c, SPLITS)[0] < h, 1)
    print("   triangles: %d as cut, %s with fine edges" % (k[0], k[1:] + [len(T)]), flush=True)
    q = np.nonzero((edges_of(V) < 0.07) & inner(V))[0]
    V = settle(V, q, lambda x, y, z: rock(x, y, z, 1.0, False))
    q = np.nonzero((to_lines(V, DRILLED)[0] < HOLE + 0.004) & inner(V))[0]
    V = sink(V, q, lambda x, y, z: rock(x, y, z, 1.0, True))
    q = np.nonzero(to_lines(V, SPLITS)[0] < 0.012)[0]
    if len(q):
        V = settle(V, q, lambda x, y, z: rock(x, y, z, 1.0, False), 2, 0.004, 0.012)
        u = to_lines(V[q], SPLITS)[0]
        d = np.stack([V[q, 0] - axis(V[q, 2]), V[q, 1] * 0, 0 * u], -1)
        V[q] = V[q] + d / np.linalg.norm(d, axis=1, keepdims=True) * (0.016 * sm(0.0050, 0.0012, u))[:, None]
    V, T = only(V, T, (V[T].mean(1)[:, 2] < z1) & (V[T].mean(1)[:, 2] > z0))
    fn = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    T = T[fn > 1e-9]
    n = normals(V, T)
    x, y, z = V.T
    pick = 0.75 * sm(0.15, 0.5, f_(V, 1.3, 181, 3))
    for zb in BEAMS:
        pick = np.maximum(pick, sm(0.40, 0.12, np.hypot(np.abs(x - axis(zb) + 0.10), z - zb)) * sm(0.7, 0.9, np.abs(y)))
    pick = np.maximum(pick, sm(-74.0, -73.2, z) * sm(-70.0, -70.8, z) * sm(axis(-72) + 1.12, axis(-72) + 1.45, x))
    ledge = sm(0.40, 0.75, n[:, 2])
    return V, T, dict(uv1=np.stack([1 + pick, np.full(len(V), 0.5)], -1), uv2=(0.0, 0.0), col=np.stack([hollowness(V, T, n), 0 * x, ledge, 0 * x], -1), smooth=46.0)


def walked(z1, z0, step=0.12):
    """What his feet push against: the same rounds and ledges, but none of the small forms."""
    V, T = cut((-1.65, 3.25, -1.6, 1.6, z0 - 0.3, z1 + 0.3), step, lambda x, y, z: rock(x, y, z, 0.0, False))
    return only(V, T, (V[T].mean(1)[:, 2] < z1) & (V[T].mean(1)[:, 2] > z0))


def slab():
    """Place A: a slab of ironstone that has come away from the rock behind it, a finger's breadth of air between."""
    def field(x, y, z):
        P = np.stack([x, y, z], -1)
        X, Y, Z = x - 1.349 - 0.035 * (z + 16.42), y + 0.55, z + 16.21      # it leans out at the top
        r = np.sqrt((Y / (0.285 + 0.035 * f_(P * [0, 1, 1], 0.33, 191, 3))) ** 2 + (Z / (0.225 + 0.030 * f_(P * [0, 1, 1], 0.27, 192, 3))) ** 2)
        e = np.maximum(np.maximum(np.abs(Y + 0.10 * Z) - 0.262, np.abs(Z - 0.08 * Y) - 0.205), (r - 1.12) * 0.25)
        return smax(e + 0.010 * f_(P, 0.09, 193, 3), np.abs(X) - 0.0245 + 0.006 * f_(P, 0.12, 194, 3) + 0.0025 * f_(P, 0.035, 195, 2), 0.010)
    V, T = cut((1.25, 1.50, -0.95, -0.15, -16.60, -15.80), 0.0095, field)
    return V, T


def upper():
    V, T, k = shaft_part(-14.0, -62.0)
    a, b = slab()
    write("Upper", [made(V, T, "Rock", **k), made(a, b, "Rock", uv1=(1.0, 0.5), col=(0.75, 0, 0, 0), smooth=40.0)])
    plain("Upper", [walked(-14.0, -62.0), (lambda q: W_flat(*q, 700))(slab())])


def hook():
    """A hand hook of round iron beside the refuge: whoever stood in there held on to it while the bucket went by."""
    y = NICHE[1] + 0.085
    x0 = float(axis(-71.8)) + 1.30
    p = np.array([(x0 + 0.16, y, -71.62), (x0 + 0.02, y, -71.62), (x0 - 0.075, y, -71.622), (x0 - 0.098, y, -71.632), (x0 - 0.106, y, -71.655), (x0 - 0.106, y, -71.78), (x0 - 0.106, y, -71.905), (x0 - 0.098, y, -71.928), (x0 - 0.075, y, -71.938),
                  (x0 + 0.02, y, -71.94), (x0 + 0.16, y, -71.94)])
    V, T = tube(p, 0.0115 + 0.0008 * np.sin(np.arange(len(p)) * 1.7), 12)
    return made(V, T, "Brick", uv1=(4.0, 0.5), col=(0.8, 0, 0, 0), smooth=60)


def refuge():
    V, T, k = shaft_part(-62.0, -82.0)
    h = hook()
    write("Refuge", [made(V, T, "Rock", **k), h])
    plain("Refuge", [walked(-62.0, -82.0, 0.10)])


def lower():
    V, T, k = shaft_part(-82.0, JOIN)
    write("Lower", [made(V, T, "Rock", **k)])
    plain("Lower", [walked(-82.0, JOIN)])


# ------------------------------------------------------------------ the landing
ROOM = (0.02, 7.25, 1.95, -118.0, -115.40)                           # from x to x, half its width, floor, roof
SUMP = (0.86, 0.80, -119.7)                                          # under the shaft: half its size, its bottom
BEND = 5.2                                                           # the level's curve to the south: its radius
GOES = 16.5                                                          # so far goes the rock of the level: nobody who can walk 8 m of it sees its end


def track(t):
    """The middle of the level, t metres behind the landing's east wall: 3.2 m straight on, then round to the south."""
    t = np.asarray(t, float)
    a = np.clip(t - 3.2, 0, None) / BEND
    return np.stack([ROOM[1] + np.minimum(t, 3.2) + BEND * np.sin(a), BEND * (1 - np.cos(a))], -1), np.stack([np.cos(a), np.sin(a)], -1)


def on_track(x, y):
    """How far along the level a place lies, how far beside its middle."""
    u, v = x - ROOM[1] - 3.2, y
    a = np.arctan2(u, BEND - v)
    r = np.hypot(u, BEND - v)
    curve = u > 0
    return np.where(curve, 3.2 + a * BEND, x - ROOM[1]), np.where(curve, BEND - r, v)


def landing_field(x, y, z, fine=1.0):
    shape = np.shape(x)
    x, y, z = (np.asarray(v, float).ravel() for v in np.broadcast_arrays(x, y, z))
    x0, x1, half, fl, roof = ROOM
    shaft_ = np.where(z > fl - 0.3, rock(x, y, np.maximum(z, -118.6), fine, False), -9.0)
    arch = roof - 0.30 * np.abs(y / half) ** 2.6 - 0.35 * sm(x1 - 0.5, x1 + 0.1, x)
    room = np.minimum(np.minimum(half - np.abs(y), np.minimum(x - x0, x1 - x)), arch - z)
    t, side = on_track(x, y)
    way = np.minimum(np.minimum(0.97 - 0.06 * np.clip(z - fl, 0, 2) - np.abs(side), fl + 2.12 - 0.32 * np.abs(side / 0.95) ** 3 - z), np.minimum(t + 0.6, GOES + 0.3 - t))
    v = smax(room, way, 0.12)
    near = np.abs(v) < 0.6
    P = np.stack([x[near], y[near], z[near]], -1)
    if len(P):
        along = np.where(np.abs(side[near]) > 0.7, P[:, 0] + 0.6 * P[:, 1], P[:, 1] + 0.3 * P[:, 0])
        v[near] = v[near] + np.clip(broken_rock(P, along, fine, 0.0), -0.07, 0.20) * sm(0.05, 0.35, P[:, 2] - fl + 0.25)
    v = np.maximum(v, np.minimum(shaft_, z - fl + 0.3))
    q = np.abs(z - fl) < 0.5
    even = np.zeros(len(z))
    Q = np.stack([x[q], y[q], 0 * x[q]], -1)
    even[q] = (0.022 * f_(Q, 0.9, 201, 3) + 0.010 * f_(Q, 0.22, 202, 2)) * sm(0.9, 1.5, np.maximum(np.abs(x[q] - 1.416) - 0.2, np.abs(y[q])))      # mud and small stones; round the sump it is boarded and level
    v = np.minimum(v, z - fl + even)
    pit = np.minimum(np.minimum(SUMP[0] - np.abs(x - 1.416), SUMP[1] - np.abs(y)), np.minimum(z - SUMP[2], fl + 0.4 - z))
    return np.maximum(v, pit).reshape(shape)


def broken_stone(g, a, turns=2):
    """One broken block with flat faces, half as thick as wide, its edges worn off: points in units of a, triangles."""
    from scipy.spatial import ConvexHull, HalfspaceIntersection
    n = unit(g.normal(size=(11, 3)))
    n = np.concatenate([n, [[0, 0, 1.0], [0, 0, -1.0], [1.0, 0, 0], [-1.0, 0, 0], [0, 1.0, 0], [0, -1.0, 0]] + g.normal(0, 0.12, (6, 3))])      # it broke along its bed, above and below
    n = unit(n)
    d = np.sqrt(((n * a) ** 2).sum(1)) * g.uniform(0.62, 0.95, len(n))

    def corners(n, d):
        q = HalfspaceIntersection(np.concatenate([n, -d[:, None]], 1), np.zeros(3)).intersections
        q = q[np.isfinite(q).all(1)]
        return q[ConvexHull(q).vertices]
    q = corners(n, d)
    face = np.abs(q @ n.T - d) < 1e-6 * a.max()                       # which corner lies on which face
    more, at = [], []
    for i in range(len(n)):
        for k in range(i + 1, len(n)):
            e = face[:, i] & face[:, k]
            if e.sum() == 2:
                m = unit(n[i] + n[k])
                more.append(m)
                at.append((q[e] @ m).mean() - a.mean() * g.uniform(0.02, 0.09))
    q = corners(np.concatenate([n, more]), np.concatenate([d, at]))
    T = ConvexHull(q).simplices
    c = np.cross(q[T[:, 1]] - q[T[:, 0]], q[T[:, 2]] - q[T[:, 0]])
    T = np.where(((c * q[T].mean(1)).sum(1) > 0)[:, None], T, T[:, ::-1])
    for _ in range(turns):                                           # finer, so that no face is quite flat
        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
        u, k = np.unique(e, axis=0, return_inverse=True)
        k = k.reshape(3, -1).T + len(q)
        q = np.concatenate([q, 0.5 * (q[u[:, 0]] + q[u[:, 1]])])
        T = np.concatenate([np.stack(t, -1) for t in ((T[:, 0], k[:, 0], k[:, 2]), (k[:, 0], T[:, 1], k[:, 1]), (k[:, 2], k[:, 1], T[:, 2]), (k[:, 0], k[:, 1], k[:, 2]))])
    return q, T


def stones(seed, places, steep=25.0, turns=2):
    """Broken rock that lies about: (x, y, z, size); steep: how far a block may tip, degrees."""
    g, out = rng(seed), []
    for k, (x, y, z, r) in enumerate(places):
        a = np.array([g.uniform(0.7, 1.0), g.uniform(0.5, 0.9), g.uniform(0.30, 0.62)]) * r
        P, T = broken_stone(g, a, turns)
        w = f_(P / r + 9.7 * k, 0.55, seed + 1, 3)
        P = P * (1 + 0.075 * w)[:, None]
        P = P @ (rot((0, 0, 1), g.uniform(0, 360)) @ rot((1, 0, 0), g.uniform(-steep, steep)) @ rot((0, 1, 0), g.uniform(-steep, steep))).T
        out.append((P + [x, y, z - P[:, 2].min() - 0.12 * a[2]], T))
    o = np.cumsum([0] + [len(v) for v, _ in out])
    return np.concatenate([v for v, _ in out]), np.concatenate([t + k for (_, t), k in zip(out, o)])


def bar(a, b, w, h, up=(0, 0, 1.0)):
    """A square bar from a to b: w broad, h high."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    x = unit(b - a)
    y = unit(np.cross(np.asarray(up, float), x))
    z = np.cross(x, y)
    i, j, k = np.meshgrid([0, 1.0], [-0.5, -0.42, 0.42, 0.5], [-0.5, -0.44, 0.44, 0.5], indexing="ij")
    q = a + i[..., None] * (b - a) + (j * w)[..., None] * y + (k * h)[..., None] * z
    for u, v in ((0, 0), (0, 3), (3, 0), (3, 3)):                    # its edges are worn
        q[:, u, v] += (np.array([0.06 * (1 if u == 0 else -1) * w])[:, None] * y + np.array([0.05 * (1 if v == 0 else -1) * h])[:, None] * z)
    return solid(q)


def grating():
    """Over the sump: flat bars in a frame, rusted; one is bent, two are gone; at the edge where no one treads."""
    g, out = rng(3161), []
    cx, z = 1.416, -118.0
    for s in (-1, 1):
        out.append(bar((cx - 0.93, s * 0.84, z - 0.028), (cx + 0.93, s * 0.84, z - 0.028), 0.07, 0.056))
        out.append(bar((cx + s * 0.90, -0.80, z - 0.028), (cx + s * 0.90, 0.80, z - 0.028), 0.07, 0.056))
    n = 31
    for i in range(n):
        x = cx - 0.84 + 1.68 * (i + 0.5) / n + g.normal(0, 0.002)
        if i in (1, 28):
            continue
        out.append(bar((x, -0.82, z - 0.026 + g.normal(0, 0.0012)), (x + g.normal(0, 0.003), 0.82, z - 0.026 + g.normal(0, 0.0012)), 0.010, 0.050))
    for y in (-0.42, 0.0, 0.42):
        out.append(tube([(cx - 0.90, y, z - 0.030), (cx, y, z - 0.031), (cx + 0.90, y, z - 0.030)], 0.009, 8))
    return [made(V, T, "Brick", uv1=(4.0, 0.5), col=(0.7, 0, 0, 0), smooth=35) for V, T in out]


def kibble(at, yaw):
    """The iron bucket that went up and down here, on its side: riveted plate, a hoop at its mouth, the bow."""
    prof = np.array([(0.0, 0.0), (0.26, 0.0), (0.285, 0.012), (0.33, 0.16), (0.365, 0.36), (0.36, 0.56), (0.335, 0.70), (0.345, 0.702), (0.350, 0.712), (0.350, 0.752), (0.345, 0.762), (0.325, 0.760), (0.322, 0.70), (0.346, 0.56), (0.351, 0.36), (0.318, 0.16), (0.27, 0.022), (0.0, 0.020)])
    a = np.linspace(0, TAU, 49)
    P = np.stack([prof[None, :, 0] * np.cos(a)[:, None], prof[None, :, 0] * np.sin(a)[:, None], np.broadcast_to(prof[None, :, 1], (49, len(prof)))], -1)
    P = P * (1 + 0.020 * f_(P, 0.35, 211, 3))[..., None]
    T = H.lattice(P)
    V = P.reshape(-1, 3)
    T = T[np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-8]
    c = V[T].mean(1)
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    o = np.arange(len(T)) % (len(prof) - 1) == 3
    if (fn[o] * (c[o] * [1, 1, 0])).sum() < 0:
        T = T[:, ::-1]
    parts = [(V, T)]
    b = np.linspace(0, math.pi, 17)
    parts.append(tube(np.stack([0.352 * np.cos(b), 0.10 * np.sin(b), 0.735 + 0.30 * np.sin(b) ** 0.8], -1), 0.014, 10))
    for s in (-1, 1):
        parts.append(tube([(s * 0.375, 0, 0.735), (s * 0.325, 0, 0.735)], 0.026, 10))
    for k in range(18):
        for h, r in ((0.05, 0.30), (0.66, 0.343)):
            w = k / 18 * TAU
            e = np.array([math.cos(w), math.sin(w), 0])
            parts.append(tube([e * (r - 0.004) + [0, 0, h], e * (r + 0.007) + [0, 0, h], e * (r + 0.0095) + [0, 0, h]], [0.010, 0.0085, 0.002], 7))
    A = rot((0, 0, 1), yaw) @ rot((0, 1, 0), 97.0)
    return [made(V @ A.T + np.array(at), T, "Brick", uv1=(4.0, 0.3), col=(0.6, 0, 0, 0), smooth=48) for V, T in parts]


def landing():
    V, T = cut((-1.7, 17.4, -2.6, 11.4, -120.0, JOIN + 0.3), 0.08, landing_field)
    c = V[T].mean(1)
    V, T = only(V, T, (c[:, 2] < JOIN) & (on_track(c[:, 0], c[:, 1])[0] < GOES))
    n = normals(V, T)
    x, y, z = V.T
    floor_ = sm(0.55, 0.85, n[:, 2]) * sm(0.35, 0.10, z + 118.0)
    pick = np.maximum(0.8 * sm(0.05, 0.4, f_(V, 1.3, 181, 3)), sm(0.6, 0.2, z + 118.0) * (n[:, 2] < 0.5))
    parts = [made(V, T, "Rock", uv1=np.stack([1 + pick, 0 * x + 0.5], -1), col=np.stack([hollowness(V, T, n), 0 * x, np.maximum(sm(0.40, 0.75, n[:, 2]), floor_), 0 * x], -1), smooth=46.0)]
    g = rng(3171)
    put = [(g.uniform(2.9, 6.9), s * g.uniform(1.35, 1.85), -118.0, g.uniform(0.05, 0.17)) for s in (-1, 1) for _ in range(17)] + [(g.uniform(0.15, 0.42), g.uniform(-1.6, 1.6), -118.0, g.uniform(0.05, 0.20)) for _ in range(9)]
    put += [(g.uniform(0.3, 2.6), s * g.uniform(1.10, 1.8), -118.0, g.uniform(0.04, 0.15)) for s in (-1, 1) for _ in range(7)]
    put += [tuple(np.concatenate([(lambda p, e, w: p + w * np.array([-e[1], e[0]]))(*track(t), g.choice([-1, 1]) * g.uniform(0.62, 0.86)), [-118.0, g.uniform(0.04, 0.13)]])) for t in g.uniform(0.6, 15.0, 26)]
    v, t = stones(3172, put)
    parts.append(made(v, t, "Rock", uv1=(1.0, 0.5), col=(0.62, 0, 0.45, 0), smooth=44.0))
    a, b = np.meshgrid(np.linspace(1.416 - 0.95, 1.416 + 0.95, 5), np.linspace(-0.9, 0.9, 5), indexing="ij")      # black water in the sump
    w = np.stack([a, b, 0 * a - 118.62], -1).reshape(-1, 3)
    t = H.lattice(np.zeros(a.shape + (3,)))
    fn = np.cross(w[t[0, 1]] - w[t[0, 0]], w[t[0, 2]] - w[t[0, 0]])
    parts.append(made(w, t if fn[2] > 0 else t[:, ::-1], "Brick", uv1=(6.0, 0.5), col=(1, 0, 0, 0), smooth=60))
    parts += grating() + kibble((3.05, -1.42, -117.66), 24.0)
    for k in ("landing", "rails"):                                   # timber and rails out of the workbench
        f = os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit31_%s.npz" % k)
        if os.path.exists(f):
            with np.load(f) as q:
                parts.append(dict(V=q["V"], T=q["T"], N=q["N"], uv=[q["uv"], 0 * q["uv"], 0 * q["uv"]], col=np.tile([1.0, 0, 0, 0], (len(q["V"]), 1)), mat=str(q["mat"])))
        else:
            print("   no %s yet" % f)
    write("Landing", parts)
    V, T = cut((-1.7, 14.2, -2.6, 6.6, -118.4, JOIN + 0.3), 0.12, lambda x, y, z: landing_field(x, y, z, 0.0))
    c = V[T].mean(1)
    under = (np.abs(c[:, 0] - 1.416) < 1.05) & (np.abs(c[:, 1]) < 0.99) & (c[:, 2] < -117.93)      # no hole where the grating carries him
    V, T = only(V, T, (c[:, 2] < JOIN) & ~under & (on_track(c[:, 0], c[:, 1])[0] < 8.0))
    p, e = track(8.0)                                                # here he can go no further
    w = np.array([-e[1], e[0]])
    stop = np.array([[[p + e * u + w * k for h in (0, 1)] for k in (-1.3, 1.3)] for u in (0.0, 0.2)])
    stop = np.concatenate([stop, np.broadcast_to(np.array([-118.3, -115.4]), (2, 2, 2))[..., None]], -1)
    blocks = [(V, T), solid(stop), solid(np.stack(np.meshgrid([0.30, 2.53], [-1.06, 1.06], [-118.12, -118.0], indexing="ij"), -1))]
    plain("Landing", blocks + legs_walk())


def legs_walk():
    """The posts as plain boxes."""
    out = []
    for x in SETS_AT:
        for s in (-1, 1):
            out.append(solid(np.stack(np.meshgrid([x - 0.12, x + 0.12], [s * 1.70 - 0.12, s * 1.70 + 0.12], [-118.1, -115.7], indexing="ij"), -1)))
    return out


SETS_AT = (2.98, 4.50, 6.02)                                         # the landing's timber sets


# ------------------------------------------------------------------ timber and iron out of the workbench (millimetres, Blender's frame: y the other way round)
W, R, D = C.W, C.W.R, C.W.D


def bake(m, paint, name, w=4096, h=None, far=90.0):
    d = R.loose(m, paint, name, w, h or w, far)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Under24_%s_%s.png" % (name, k)), os.path.join(OUT, "T_Shaft31_%s_%s.png" % (name, k)))
    for q in d.values():
        q["col"] = np.tile([1.0, 0, 0, 0], (len(q["V"]), 1))
    return d


def sooty(A):
    """Pitch pine that hung in a chimney for a hundred years: black, dry, cracked along the grain; where it broke one sees that it was wood."""
    D.pitch_pine(A)
    p, l = A.p, R.grain(A)
    f = lambda q, c, k, o=4: R.fbm(np.asarray(q, F), c, 900 + k, o)      # noqa: E731
    n1, n2, n3 = f(p, 520, 1), f(p, 75, 2), f(p, 9, 3)
    w = A.on("beam", "plank", "leg", "prop", "post", "cap")
    k = np.abs(f(l * np.array([0.012, 1, 1], F), 46.0, 4, 3))
    k = w * sm(0.026, 0.007, k) * sm(-0.15, 0.10, f(l * np.array([1, 0.05, 0.05], F), 390.0, 5, 2))
    A.h -= k * 9.0
    A.lay(k * 0.95, (0.0028, 0.0024, 0.0020), 0.95)
    up = np.clip(A.n[:, 2], 0, 1)
    s_ = w * np.clip(0.80 + 0.45 * n1 + 0.35 * n2 - 0.55 * up, 0, 1)
    A.lay(s_ * 0.90, np.array([0.0120, 0.0106, 0.0094], F) * (1 + 0.35 * n3)[:, None], 0.96)      # soot
    A.lay(w * up * sm(-0.15, 0.35, n1 + 0.5 * n2) * 0.65, np.array([0.066, 0.055, 0.041], F) * (1 + 0.3 * n3)[:, None], 0.95)      # dust lies on what looks up
    A.h += w * up * sm(-0.15, 0.35, n1 + 0.5 * n2) * 1.2
    b = A.on("split")
    A.lay(b * 0.90, np.array([0.150, 0.100, 0.055], F) * (1 + 0.45 * f(l * np.array([0.03, 1, 1], F), 3.5, 6, 3) + 0.2 * n3)[:, None], 0.88)
    A.lay(b * sm(0.1, 0.6, n1 + n2) * 0.45, np.array([0.050, 0.036, 0.022], F), 0.9)


def beams():
    """The beams across the shaft: whole, cracked, sagging, half gone, two with nothing left but their ends; and what is left of the ladder way on the west wall."""
    m = G.Mesh()
    r = rng(3181)
    lib = dict(whole=R.squared("beam", (2660.0, 200.0, 160.0), 301, 34), top=R.squared("beam", (2660.0, 196.0, 84.0), 302, 34), under=R.squared("beam", (2660.0, 202.0, 75.0), 303, 34), sag=R.squared("beam", (2660.0, 198.0, 162.0), 304, 40),
               half=R.squared("beam", (1540.0, 200.0, 160.0), 305, 22), s1=R.squared("beam", (450.0, 198.0, 158.0), 306, 8), s2=R.squared("beam", (300.0, 202.0, 160.0), 307, 6), s3=R.squared("beam", (560.0, 199.0, 161.0), 308, 9),
               stile0=R.squared("beam", (4300.0, 92.0, 58.0), 309, 40), stile1=R.squared("beam", (4300.0, 90.0, 60.0), 310, 40), stile2=R.squared("beam", (2100.0, 92.0, 58.0), 311, 20), rung=R.round_wood("prop", 470.0, 18.0, 312, taper=0.02, n=8, seg=5),
               bit=R.round_wood("prop", 210.0, 18.0, 313, taper=0.02, n=8, seg=3))
    for q in lib.values():
        m += q
    A_, B_ = (0, -1.33, 0), (0, 1.33, 0)

    def put(k, a, b, o, roll=0.0, bend=None):
        a, b = R.low(*a), R.low(*b)
        m.copies(lib[k], R.turned(a, b) @ rot((1, 0, 0), roll), 0.5 * (a + b), obj=o, bend=bend)

    def torn(at, way, seed, o, r0=78.0, k=24, long=(50, 300)):
        """Splinters where a timber broke off; way: along +y or -y of the mission's frame."""
        at = R.low(*at)
        R.splinters(m, at, R.turned(at, at + np.array([0, -way, 0.0])), r0, seed, o, k=k, long=long)

    def bolted(y, o, z=0.082):
        for x in (-0.055, 0.055):
            m.lathe("bolt", [(9, 0), (17, 0), (17.5, 2), (16.5, 13), (12, 16), (0.1, 16.5)], n=6, at=R.low(x, y, z - 0.004), obj=o, smooth=30)
        m.box("strap", R.low(0, y, z), (190, 60, 7), r=1.5, seg=1, n=(6, 2, 1), obj=o, smooth=40)
    o = "Bunton_A"
    put("whole", A_, B_, o)
    bolted(-0.42, o)
    bolted(0.45, o)
    o = "Bunton_B"
    arch = lambda P: 1 - np.clip(np.abs(P[:, 0]) / 1330.0, 0, 1) ** 2.2      # noqa: E731
    put("top", (0, -1.33, 0.040), (0, 1.33, 0.040), o, 0.0, lambda P: P + np.stack([0 * P[:, 0], 2.0 * arch(P), 9.0 * arch(P)], -1))
    put("under", (0, -1.33, -0.0435), (0, 1.33, -0.0435), o, 0.0, lambda P: P + np.stack([0 * P[:, 0], -4.0 * arch(P), -21.0 * arch(P)], -1))
    for k in range(9):                                               # fibres that still hold the two halves together
        y = r.uniform(-0.75, 0.75)
        a, b = R.low(r.uniform(-0.08, 0.08), y, 0.012), R.low(r.uniform(-0.08, 0.08), y + r.choice([-1, 1]) * r.uniform(0.05, 0.16), -0.028)
        m.tube("split", np.stack([a + (b - a) * t for t in (0, 0.3, 0.7, 1.0)]), np.array([5.0, 4.0, 3.5, 4.5]) * r.uniform(0.6, 1.5), n=5, caps=True, obj=o, smooth=30)
    bolted(-0.42, o, 0.090)
    o = "Bunton_C"
    put("sag", A_, B_, o, 3.0, lambda P: P + np.stack([0 * P[:, 0], 6 * arch(P), -96.0 * np.clip(1 - np.abs(P[:, 0]) / 1330.0, 0, 1) ** 1.35 + 0.045 * np.clip(-P[:, 2], 0, 80) * np.exp(-(P[:, 0] / 160.0) ** 2) * np.sin(P[:, 1] / 13.0)], -1))
    for way in (-1, 1):                                              # it has begun to break, from below
        torn((0.0, 0.035 * way, -0.155), way, 320 + way, o, 70.0, 13, (60, 230))
    o = "Bunton_D"
    put("half", (0, -1.33, 0), (0, 0.21, -0.012), o)
    torn((0, 0.18, -0.012), 1, 330, o, 84.0, 30, (60, 380))
    put("s2", (0, 1.33, 0), (0, 1.03, 0.004), o)
    torn((0, 1.06, 0.004), -1, 331, o, 80.0, 18, (30, 160))
    bolted(-0.42, o)
    for o, a, b, sa, sb in (("Bunton_E", "s1", "s2", -0.88, 1.03), ("Bunton_F", "s2", "s3", -1.03, 0.77)):
        put(a, (0, -1.33, 0), (0, sa, -0.006), o)
        torn((0, sa - 0.03, -0.006), 1, 340 + len(a) + ord(o[-1]), o, 82.0, 24, (40, 260))
        put(b, (0, 1.33, 0), (0, sb, 0.003), o, 180.0)
        torn((0, sb + 0.03, 0.003), -1, 350 + ord(o[-1]), o, 80.0, 22, (40, 220))
    # the ladder way: five lengths, none of them whole
    o = "Ladder"
    wall = lambda z: float(axis(z)) - (1.15 + 0.15 * float(sm(-14.4, -16.4, np.array(z))))      # noqa: E731
    for n, (z1, z0, left, right, share, swing) in enumerate(((-14.55, -18.85, "stile0", "stile1", 0.80, 0.0), (-19.35, -23.65, "stile1", None, 0.0, 0.0), (-24.05, -28.35, "stile0", "stile1", 0.45, 0.02), (-29.00, -31.10, None, "stile2", 0.0, 0.0),
                                                            (-35.35, -39.65, "stile1", "stile0", 0.30, 0.16))):
        x1, x0 = wall(z1) + 0.20, wall(z0) + 0.20 + swing
        y1 = -0.10 + r.normal(0, 0.02)
        for k, y in ((left, y1 - 0.215), (right, y1 + 0.215)):
            if k is None:
                continue
            put(k, (x1, y, z1), (x0, y + 0.02 * r.normal(), z0), o, 90.0)
            for t in ((0.06, 0.50, 0.95) if k != "stile2" else (0.1, 0.8)):
                z = z1 + (z0 - z1) * t
                x = x1 + (x0 - x1) * t
                if swing > 0.1 and t > 0.4:
                    continue
                m.box("strap", R.low(0.5 * (x + wall(z)) - 0.05, y + 0.052, z), (1000 * (x - wall(z)) + 130, 7, 44), r=1.5, seg=1, n=(6, 1, 2), obj=o, smooth=40)
                m.lathe("bolt", [(6, 0), (13, 0), (13.5, 2), (12.5, 10), (0.1, 12)], n=6, M=rot((1, 0, 0), 90.0), at=R.low(x + 0.01, y + 0.056, z), obj=o, smooth=30)
        if left and right:
            for i in range(14):
                z = z1 - 0.18 - 0.30 * i
                x = x1 + (x0 - x1) * (z - z1) / (z0 - z1)
                q = r.random()
                if q < share:
                    put("rung", (x, y1 - 0.232, z), (x, y1 + 0.232, z + 0.004 * r.normal()), o)
                elif q < share + 0.12:                               # one end of it is left
                    e = r.choice([-1, 1])
                    put("bit", (x, y1 + e * 0.232, z), (x, y1 + e * 0.03, z - 0.012), o)
                    at = R.low(x, y1 + e * 0.035, z - 0.012)
                    R.splinters(m, at, R.turned(at, at + np.array([0, e, 0.0])), 15.0, 360 + 20 * n + i, o, k=7, long=(10, 60))
    d = bake(m, sooty, "Beam")
    for k in ("Bunton_A", "Bunton_B", "Bunton_C", "Bunton_D", "Bunton_E", "Bunton_F", "Ladder"):
        write(k, [d[k]])


def pit():
    """The landing's timber: three arched sets, boards over them, the sets of the level, boards round the sump, beams that came down long ago."""
    m = G.Mesh()
    r = rng(3191)
    o = "landing"
    posts = [R.squared("beam", (2330.0, 236.0, 232.0), 401 + i, 24) for i in range(3)]
    caps = [R.squared("beam", (3900.0, 250.0, 226.0), 404 + i, 36) for i in range(2)]
    strut = [R.squared("beam", (1240.0, 190.0, 172.0), 406 + i, 14) for i in range(2)]
    lag = [R.squared("plank", (1600.0, 226.0 + 12 * i, 44.0), 408 + i, 12) for i in range(4)]
    legs = [R.round_wood("leg", 2080.0, 80 + 4 * i, 412 + i, taper=0.08) for i in range(3)]
    small = R.squared("beam", (1960.0, 172.0, 150.0), 415, 18)
    kerb = [R.squared("plank", (2200.0, 240.0, 56.0), 416 + i, 16) for i in range(2)]
    fell = [R.squared("beam", (1500.0, 200.0, 160.0), 418, 18), R.squared("beam", (820.0, 198.0, 158.0), 419, 10)]
    wedge = R.squared("beam", (260.0, 96.0, 48.0), 420, 6)
    for q in posts + caps + strut + lag + legs + [small] + kerb + fell + [wedge]:
        m += q
    fl = ROOM[3]
    lay_ = W.lay
    for n, x in enumerate(SETS_AT):
        dx = r.normal(0, 0.02)
        for s_ in (-1, 1):
            lay_(m, posts[(n + (s_ > 0)) % 3], (x + dx, s_ * 1.705, fl - 0.05), (x, s_ * 1.665, fl + 2.275), o, 90 * n + 90 * (s_ > 0))
            lay_(m, strut[(n + (s_ > 0)) % 2], (x + 0.004, s_ * 1.590, fl + 1.40), (x, s_ * 0.700, fl + 2.245), o, 180 * n)
            lay_(m, wedge, (x - 0.05, s_ * 1.40, fl + 2.515), (x + 0.21, s_ * 1.42, fl + 2.522), o)
            for z in (fl + 1.52, fl + 1.60):
                m.lathe("bolt", [(9, 0), (17, 0), (17.5, 2), (16.5, 13), (12, 16), (0.1, 16.5)], n=6, M=rot((0, 1, 0), -90.0), at=R.low(x - 0.086, s_ * 1.52, z), obj=o, smooth=30)
        sag = lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], (-34.0 if n == 1 else -6.0) * np.clip(1 - (P[:, 0] / 1950.0) ** 2, 0, 1)], -1)      # noqa: E731,B023
        a, b = R.low(x, -1.95, fl + 2.385), R.low(x, 1.95, fl + 2.385)
        m.copies(caps[n % 2], R.turned(a, b) @ rot((1, 0, 0), 180.0 * (n % 2)), 0.5 * (a + b), obj=o, bend=sag)
    for n in range(2):                                               # boards over the sets, some have come down
        x0, x1 = SETS_AT[n] - 0.04, SETS_AT[n + 1] + 0.04
        for k, y in enumerate(np.arange(-1.12, 1.2, 0.275)):
            if r.random() < 0.72:
                e = r.normal(0, 0.012, 2)
                lay_(m, lag[(k + n) % 4], (x0, y + e[0], fl + 2.522), (x1, y + e[1], fl + 2.524), o, 180 * (k % 2) + r.normal(0, 1.5))
    lay_(m, lag[1], (4.62, -1.32, fl + 0.05), (6.02, -1.62, fl + 0.20), o, 12)
    lay_(m, lag[2], (5.10, 1.20, fl + 0.03), (6.55, 1.52, fl + 0.05), o, -4)
    for n, t in enumerate((0.16, 2.05, 4.10, 6.10, 8.20, 10.35, 12.60)):      # the level
        p, e = track(t)
        nrm = np.array([-e[1], e[0]])
        for s_ in (-1, 1):
            a = p + nrm * s_ * (0.83 + r.normal(0, 0.008))
            b = p + nrm * s_ * (0.775 + r.normal(0, 0.006))
            lay_(m, legs[(n + (s_ > 0)) % 3], (a[0], a[1], fl - 0.06), (b[0], b[1], fl + 1.935), o, 70 * n + 40 * s_)
        a, b = p - nrm * 0.97, p + nrm * 0.97
        lay_(m, small, (a[0], a[1], fl + 2.005), (b[0], b[1], fl + 2.000), o, 180 * (n % 2))
    for s_ in (-1, 1):                                               # round the sump
        lay_(m, kerb[0], (0.34, s_ * 1.005, fl - 0.024), (2.50, s_ * 1.005, fl - 0.024), o, 180 * (s_ > 0))
        lay_(m, kerb[1], (1.416 + s_ * 1.075, -1.12, fl - 0.022), (1.416 + s_ * 1.075, 1.12, fl - 0.022), o, 180 * (s_ > 0))
    for k, a, b, q in ((0, (0.30, -1.10, fl + 0.10), (0.95, -1.62, fl + 1.10), 20), (1, (2.55, 1.46, fl + 0.09), (3.28, 1.62, fl + 0.12), 35), (1, (0.28, 1.30, fl + 0.10), (0.62, 1.55, fl + 0.72), 60)):
        lay_(m, fell[k], a, b, o, q)
        e = R.low(*b)
        R.splinters(m, e - 25 * unit(e - R.low(*a)), R.turned(R.low(*a), e), 80.0, 430 + q, o, k=20, long=(40, 260))

    def paint(A):
        D.pitch_pine(A)
        p = A.p
        n1, n2 = R.fbm(p, 460, 921, 4), R.fbm(p, 60, 922, 4)
        w = A.on("beam", "plank", "leg")
        A.lay(w * np.clip(0.45 + 0.5 * n1 + 0.4 * n2 + 0.25 * sm(-116.6e3, -115.6e3, p[:, 2]), 0, 0.92), np.array([0.0130, 0.0112, 0.0095], F) * (1 + 0.3 * n2)[:, None], 0.93)
        low_ = sm(180.0, 0.0, p[:, 2] + 118000.0 + 60 * n1)
        A.lay(low_ * 0.7, np.array([0.055, 0.044, 0.031], F) * (1 + 0.25 * n2)[:, None], 0.80)
    d = bake(m, paint, "Pit")[o]
    np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit31_landing.npz"), V=d["V"], T=d["T"], N=d["N"], uv=d["uv"][0], mat="Pit")
    print("   the landing's timber: %d triangles" % len(d["T"]), flush=True)


def rails():
    """The rails of mission 2.6 once more (T_Under26_Rails), laid from the sump into the level and round its bend."""
    with np.load(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit26_rails.npz")) as q:
        V, T, N, uv = q["V"] / 1000.0 * [1, -1, 1], q["T"], q["N"].reshape(-1, 3, 3) * [1, -1, 1], q["uv"].reshape(-1, 3, 2)
    u, v, h = V[:, 0] + 26.12, V[:, 1] - 0.6, V[:, 2] - W.level_floor(V[:, 0])
    x0 = 2.52
    t = x0 + u - ROOM[1]
    p, e = track(np.maximum(t, 0.0))
    p[:, 0] += np.minimum(t, 0.0)
    nrm = np.stack([-e[:, 1], e[:, 0]], -1)
    P = np.stack([p[:, 0] + nrm[:, 0] * v, p[:, 1] + nrm[:, 1] * v, h + ROOM[3] - 0.004], -1)
    keep = t[T].max(1) < GOES - 0.1
    T, N, uv = T[keep], N[keep], uv[keep]
    c, s_ = e[T][..., 0], e[T][..., 1]
    n = np.stack([N[..., 0] * c - N[..., 1] * s_, N[..., 0] * s_ + N[..., 1] * c, N[..., 2]], -1)
    used, inv = np.unique(T, return_inverse=True)
    np.savez(os.path.join(os.environ.get("TD_GARAGE_TMP", "/tmp"), "kit31_rails.npz"), V=P[used] * [1000.0, -1000.0, 1000.0], T=inv.reshape(-1, 3), N=n * [1, -1, 1], uv=uv, mat="Rails")
    print("   rails: %d triangles" % len(T), flush=True)


# ------------------------------------------------------------------ three small things
def lettering(lines, size, px=2.0, font="/usr/share/fonts/truetype/bitter/Bitter[wght].ttf", weight=800):
    """Painted words: (text, middle of the line above the board's middle, height of a capital, breadth), mm; one mask for each line."""
    from PIL import Image, ImageDraw, ImageFont
    import glob
    if not os.path.exists(font):
        font = [f for f in glob.glob("/usr/share/fonts/**/Bitter*", recursive=True) + glob.glob("/root/.fonts/**/Bitter*", recursive=True) if "talic" not in f][0]
    w, h = int(size[0] * px), int(size[1] * px)
    out = []
    for text, z, cap, broad in lines:
        f = ImageFont.truetype(font, 400)
        try:
            f.set_variation_by_axes([weight])
        except Exception:                                              # noqa: BLE001  a font with one weight
            pass
        a = f.getbbox(text)
        t = Image.new("L", (a[2] - a[0] + 8, a[3] - a[1] + 8), 0)
        ImageDraw.Draw(t).text((4 - a[0], 4 - a[1]), text, fill=255, font=f)
        t = t.resize((int(broad * px), int(cap * px)), Image.LANCZOS)
        q = Image.new("L", (w, h), 0)
        q.paste(t, ((w - t.width) // 2, int(h / 2 - z * px - t.height / 2)))
        out.append(np.asarray(q).astype(F) / 255)
    return out


def board():
    """The sign of the landing: four boards on two battens, lettered by hand a hundred years ago; the lowest has lost its half, the third hangs on one nail. Its face looks along +x, one reads it from +y to -y."""
    from scipy import ndimage
    m = G.Mesh()
    rows = [(501, 1082.0, 0.0, 214.0), (502, 936.0, -73.0, 71.5), (503, 1070.0, 4.0, -71.5), (504, 452.0, -314.0, -214.0)]      # seed, length, its middle to the right, its middle above the board's
    lib = {k: R.squared("plank", (L, 140.0, 22.0), k, max(6, int(L / 45))) for k, L, _, _ in rows}
    bat, block = R.squared("plank", (604.0, 72.0, 40.0), 505, 10), R.squared("plank", (130.0, 76.0, 74.0), 506, 3)
    for q in list(lib.values()) + [bat, block]:
        m += q
    for k, L, u, h in rows:
        o = "row%d" % k
        a, b = np.array([0.0, u - L / 2, h]), np.array([0.0, u + L / 2, h])
        m.copies(lib[k], R.turned(a, b) @ rot((1, 0, 0), 90.0), 0.5 * (a + b), obj=o)
        for y in (-360.0, 352.0):
            if abs(y - u) < L / 2 - 20 and not (k == 503 and y > 0):
                for d in (-38.0, 41.0):
                    m.lathe("nail", [(0.1, 4.2), (4.5, 3.4), (6.6, 1.6), (7.0, 0.2), (6.0, -0.4)][::-1], n=8, M=rot((0, 1, 0), 90.0), at=np.array([11.0, y + 0.13 * d, h + d]), obj=o, smooth=50)
        for end, gone in ((1, k in (502, 504)),):
            if gone:
                e = b - np.array([0, 4.0, 0])
                R.splinters(m, e, R.turned(a, b), 9.0, 510 + k, o, k=16, long=(12, 95))
    for y in (-360.0, 352.0):
        a, b = np.array([-31.0, y, -302.0]), np.array([-31.0, y, 302.0])
        m.copies(bat, np.stack([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]], 1), 0.5 * (a + b), obj="back")
        for h in (-215.0, 205.0):
            m.copies(block, np.stack([[-1.0, 0, 0], [0, 1.0, 0], [0, 0, -1.0]], 1), np.array([-112.0, y, h]), obj="back")
    size = (1120.0, 600.0)
    first, second = lettering([("BRENDAN SHAFT", 128.0, 128.0, 985.0), ("NO NAKED LIGHTS", -126.0, 108.0, 985.0)], size)

    def paint(A):
        D.pitch_pine(A)
        l = R.grain(A)
        f = lambda q, c, k, o=4: R.fbm(np.asarray(q, F), c, 940 + k, o)      # noqa: E731
        n1, n2, n3 = f(A.p, 210, 1), f(A.p, 34, 2), f(A.p, 6, 3)
        w = A.on("plank")
        A.lay(w * np.clip(0.62 + 0.4 * n1 + 0.3 * n2, 0, 0.9), np.array([0.034, 0.028, 0.022], F) * (1 + 0.35 * n3)[:, None], 0.93)      # old wood in the damp
        k = np.abs(f(l * np.array([0.02, 1, 1], F), 21.0, 4, 3))
        k = w * sm(0.030, 0.008, k)
        A.h -= k * 2.4
        A.lay(k * 0.9, (0.006, 0.005, 0.004), 0.95)
        seed = np.round((A.p[:, 0] - 20000.0) / 4000.0).astype(int)
        u = v = np.full(len(l), -9999.0, F)
        for s_, L, mid, h in rows:
            i = seed == s_
            u, v = np.where(i, A.p[:, 0] - 20000.0 - 4000.0 * s_ + mid, u), np.where(i, A.p[:, 1] + h, v)
        front = w * (A.n[:, 2] > 0.5) * (u > -900.0)
        rest = 0.19 + 0.44 * f(l * np.array([0.10, 1, 1], F), 17.0, 5, 4) + 0.46 * f(np.stack([u, v, 0 * u], -1), 120.0, 6, 3) + 0.22 * n3 - 0.55 * k - 0.20 * sm(48.0, 66.0, np.abs(A.p[:, 1]))      # paint goes along the grain, at the edges and by the cracks
        white = front * sm(-0.035, 0.030, rest)
        A.lay(white * 0.96, np.array([0.300, 0.272, 0.205], F) * (0.86 + 0.40 * n1 + 0.22 * n2)[:, None], 0.70)
        A.h += white * 0.45
        wob = np.stack([2.6 * f(np.stack([u, v, 0 * u], -1), 60.0, 7, 2), 2.0 * f(np.stack([v, u, 0 * u], -1), 60.0, 8, 2)], -1)      # a hand held the brush
        for mask, c, thin in ((first, (0.0105, 0.0100, 0.0095), 0.02), (second, (0.118, 0.0135, 0.0085), 0.10)):
            q = ndimage.map_coordinates(mask, [(300.0 - v - wob[:, 1]) * 2.0 - 0.5, (560.0 + u + wob[:, 0]) * 2.0 - 0.5], order=1, mode="constant")
            on = front * sm(0.35, 0.65, q) * sm(-0.035 - thin, 0.030 - thin, rest - 0.07 - 0.16 * f(l * np.array([0.12, 1, 1], F), 9.0, 9, 3))
            A.lay(on * 0.94, np.array(c, F) * (1 + 0.45 * n2 + 0.3 * n3)[:, None], 0.62)
            A.h += on * 0.15
        drip = sm(0.02, 0.30, f(np.stack([u, 0.10 * v, 0 * u], -1), 26.0, 10, 3) + 0.3 * n1)
        A.lay(w * drip * 0.50, np.array([0.030, 0.021, 0.013], F), 0.88)      # what ran down it
        A.lay(w * sm(0.05, 0.45, n1 + 0.4 * n2) * 0.55, np.array([0.022, 0.019, 0.016], F), 0.92)
        for s_, L, mid, h in rows:                                   # rust round and under the nails
            for y in (-360.0, 352.0):
                for d in (-38.0, 41.0):
                    e = np.hypot(u - y - 0.13 * d, np.where(v < h + d, 0.22, 1.0) * (v - h - d))
                    A.lay((seed == s_) * front * sm(17.0, 5.0, e + 4 * n2) * 0.85, np.array([0.075, 0.026, 0.009], F), 0.9)
        i = A.on("nail")
        A.lay(i * 1.0, np.array([0.055, 0.024, 0.011], F) * (1 + 0.5 * n3)[:, None], 0.85)
        b = A.on("split")
        A.lay(b * 0.8, np.array([0.130, 0.088, 0.048], F) * (1 + 0.4 * n3)[:, None], 0.9)
    d = R.loose(m, paint, "Board", 4096, 2048, 60.0)
    for k in ("BC", "N", "ORM"):
        os.replace(os.path.join(OUT, "T_Under24_Board_%s.png" % k), os.path.join(OUT, "T_Shaft31_Board_%s.png" % k))
    for q in d.values():
        q["col"] = np.tile([1.0, 0, 0, 0], (len(q["V"]), 1))
    for o, deg, out in (("row503", -3.6, 0.0), ("row504", -3.0, 0.0), ("row502", 0.5, 0.0)):      # it hangs on what nails it has left
        M, c = rot((1, 0, 0), deg), np.array([0.0, -360.0, dict((r_[0], r_[3]) for r_ in rows)[int(o[3:])]])
        d[o]["V"], d[o]["N"] = (d[o]["V"] - c) @ M.T + c + [out, 0, 0], d[o]["N"] @ M.T
    write("Board", [q for o, q in d.items() if o != "_lib"])


def soot():
    """A crust of soot over her tag: scales that have lifted, the edge come off in flakes; from the rock along +x."""
    g = rng(3211)
    nr, na = 34, 110
    rho, a = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing="ij")
    e = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    far = 0.0365 * (1 + 0.20 * f_(e.reshape(-1, 3), 0.9, 3212, 2) + 0.10 * f_(e.reshape(-1, 3), 0.22, 3213, 2)).reshape(a.shape)
    y, z = far * rho * np.cos(a), far * rho * np.sin(a)
    Q = np.stack([y, z, 0 * y], -1).reshape(-1, 3)
    c = g.uniform(-0.05, 0.05, (190, 2))                             # its scales
    d = np.hypot(Q[:, None, 0] - c[None, :, 0], Q[:, None, 1] - c[None, :, 1])
    i = np.argsort(d, 1)[:, :2]
    d1, d2 = d[np.arange(len(Q)), i[:, 0]], d[np.arange(len(Q)), i[:, 1]]
    tilt, lift = g.normal(0, 0.16, (190, 2)), g.uniform(0, 1, 190)
    p = i[:, 0]
    h = 0.0072 * np.clip(1 - rho.ravel() ** 5, 0, 1) ** 0.6 + (Q[:, :2] - c[p]) @ np.zeros(2) + ((Q[:, :2] - c[p]) * tilt[p]).sum(1) + 0.0016 * (lift[p] - 0.4) + 0.0012 * f_(Q / 0.012, 1.0, 3214, 3)
    h = h * sm(1.0, 0.86, rho.ravel()) - 0.0026 * sm(0.0011, 0.0002, d2 - d1) - 0.004 * sm(0.93, 1.0, rho.ravel())
    V = np.stack([h, Q[:, 0], Q[:, 1]], -1)
    k = np.arange(nr * na).reshape(nr, na)
    n = np.roll(k, -1, 1)
    T = np.concatenate([np.stack([k[:-1], k[1:], n[1:]], -1).reshape(-1, 3), np.stack([k[:-1], n[1:], n[:-1]], -1).reshape(-1, 3)])
    parts = [made(V, T, "Brick", uv1=(7.0, 0.5), uv2=(0.0, 0.0), col=(0.7, 0, 0, 0), smooth=36.0)]
    for _ in range(26):                                              # flakes that stand off its edge
        b, r = g.uniform(0, 2 * np.pi), g.uniform(0.0030, 0.0085)
        t = np.linspace(0, 2 * np.pi, 7, endpoint=False) + g.uniform(-0.3, 0.3, 7)
        o = np.concatenate([[[0, 0, 0.0006]], np.stack([np.cos(t) * g.uniform(0.6, 1.1, 7), np.sin(t) * g.uniform(0.6, 1.1, 7), 0 * t], -1), [[0, 0, -0.0004]]]) * [r, r, 1.0]
        o[1:8, 2] += g.normal(0, 0.12, 7) * r
        w = np.concatenate([np.stack([np.zeros(7, int), 1 + np.arange(7), 1 + (np.arange(7) + 1) % 7], -1), np.stack([np.full(7, 8), 1 + (np.arange(7) + 1) % 7, 1 + np.arange(7)], -1)])
        M = rot((0, 0, 1), g.uniform(0, 360)) @ rot((1, 0, 0), g.uniform(8, 48))
        q = (o @ M.T)[:, [2, 0, 1]] + [g.uniform(0.0008, 0.0035), 0.0350 * np.cos(b), 0.0350 * np.sin(b)]
        parts.append(made(q, w, "Brick", uv1=(7.0, 0.5), col=(0.9, 0, 0, 0), smooth=20.0))
    write("Soot", parts)


def stud():
    """The end of a 10 mm bolt with its nut and washer: somebody took the hanger."""
    def turned_(rad, xs, na):
        """rad(x, angle), rows along x."""
        X, A_ = np.meshgrid(xs, np.linspace(0, 2 * np.pi, na, endpoint=False), indexing="ij")
        r = rad(X, A_)
        V = np.stack([X, r * np.cos(A_), r * np.sin(A_)], -1).reshape(-1, 3)
        k = np.arange(X.size).reshape(X.shape)
        n = np.roll(k, -1, 1)
        T = np.concatenate([np.stack([k[:-1], n[:-1], n[1:]], -1).reshape(-1, 3), np.stack([k[:-1], n[1:], k[1:]], -1).reshape(-1, 3)])
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        c = V[T].mean(1) * [0, 1, 1]
        return V, T if (fn * c).sum() > 0 else T[:, ::-1]
    mm = 0.001
    end = 0.044
    saw = lambda x, a: np.abs(((x / (1.5 * mm) - a / (2 * np.pi)) % 1.0) * 2 - 1)      # noqa: E731
    rod = turned_(lambda x, a: np.where(x >= end, 0.0001, np.minimum((4.15 + 0.85 * np.clip(saw(x, a) * 1.25 - 0.12, 0, 1)) * mm, 3.7 * mm + (end - x) * 1.1)), np.append(np.arange(-0.014, end - 1e-9, 0.25 * mm), [end - 1e-6, end]), 30)
    hexa = lambda a: 8.5 * mm / np.cos((a + np.pi / 6) % (np.pi / 3) - np.pi / 6)      # noqa: E731
    x0, x1 = 6.1 * mm, 14.3 * mm
    nut = turned_(lambda x, a: np.where((x < x0) | (x > x1), 4.4 * mm, np.minimum(hexa(a), 8.55 * mm + 1.7 * np.minimum(x - x0, x1 - x))), np.array([x0 - 1e-6, x0, x0 + 0.35 * mm, x0 + 0.8 * mm, x0 + 1.3 * mm, x1 - 1.3 * mm, x1 - 0.8 * mm, x1 - 0.35 * mm, x1, x1 + 1e-6]), 72)
    washer = turned_(lambda x, a: np.where((x < 3.9 * mm) | (x > 5.9 * mm), 5.0 * mm, 10.4 * mm - 0.3 * mm * (np.abs(x - 4.9 * mm) > 0.9 * mm)), np.array([3.9 * mm - 1e-6, 3.9 * mm, 4.1 * mm, 5.7 * mm, 5.9 * mm, 5.9 * mm + 1e-6]), 40)
    sl = rot((0, 0, 1), 3.0) @ rot((0, 1, 0), 4.0)                   # nothing presses the washer to the rock any more: it hangs askew
    washer = ((washer[0] - [4.9 * mm, 0, 0]) @ sl.T + [4.6 * mm, 0, -0.6 * mm], washer[1])
    write("Stud", [made(V, T, "Brick", uv1=(8.0, 0.5), uv2=(p_, 0.0), col=(1.0, 0, 0, 0), smooth=s_) for (V, T), s_, p_ in ((rod, 40.0, 0.2), (nut, 28.0, 0.4), (washer, 30.0, 0.0))])


def W_flat(V, T, faces):
    return C.W.flat(V, T, faces=faces)


if __name__ == "__main__":
    import time
    os.makedirs(OUT, exist_ok=True)
    todo = dict(Brick=paint_bricks, Lining=lining, Upper=upper, Refuge=refuge, Lower=lower, Landing=landing, Beams=beams, Pit=pit, Rails=rails, Board=board, Soot=soot, Stud=stud)
    for what in sys.argv[1:]:
        t0 = time.time()
        todo[what]()
        print(what, "done in %.0f s" % (time.time() - t0), flush=True)
