"""THE DROP - mission 4.2 "The Sump": the place where the river goes under. A bank of gravel, a lid of rock that comes down over it through the beds of the limestone, the river along the right wall,
the pool that leads into the passage, and at the back two black openings: the way he came, and the one the river comes out of.

  python3 blender/sump42/td_sump42_bank.py            writes export/sump42/SM_Sump42_Bank.fbx and SM_Sump42_Bank_Walk.fbx (the same without the small stones, for the feet)

The mission's frame, metres: x in, y to the right, z up, the water at 0, the origin at the water's edge. It is cut on the grid of the first ring (td_sump42_rock.py), so that it ends in just the points
in which Rock_00 begins. Codes of the points (UV 1, second number): 1 to 2 a stone from the river and its tint, 3 wood.
"""
import math

import numpy as np
from scipy import ndimage as ndi

import td_sump42_rock as X
from td_sump42_rock import BEDS, F, SHEETS, TAU, dish, f_, flat3, ledges, notch, rng, sm, smax, smin, unit

SEAM, OPEN = X.START, X.START - 1.25                                 # where Rock_00 begins; from there on it is all the bank's own
A0, T0, R0, U0 = (a[0] for a in X.frame(np.array([0.0])))
BACK, LEFT, RIGHT = -8.0, -2.6, 4.2
WAY = (-1.6, 0.60, 0.80)                                             # the way he came: its middle, half its width, half its height
SPRING = (3.32, 0.90, 0.60)                                          # the river's opening likewise
FACE = (0.42, -0.25)                                                 # there he puts his face into the water, and finds the shrimp
SLAB = (-0.45, -1.15, 0.14)                                          # the flat stone for the lamp: where, and how high its top is
# he walks upright from the bags to the stone, and to the place where he kneels down: corners of his way, and how high it has to be free over the gravel (x, metres)
WALK = np.array([(-6.8, -0.1), (-2.8, -0.35), (-1.20, -1.00), (-0.55, -0.25), (-2.8, -0.35)])
HEAD = np.array([(-9.0, -1.0, -0.55, -0.20, 0.10), (2.18, 2.18, 2.05, 1.92, 1.50)])
ASIDE = 0.80                                                         # half the way's width
# On the back wall, over the water, blocks have fallen out: from where to where (u, v). A hard lip over such a hollow throws a line of shadow that the lamp of a man on the bank draws as a saw;
# there the rock runs in by so much for each metre of height, a slope of 53 degrees, so that the lamp shines well on to it from everywhere on the bank
HOLLOW, RUNS_IN = ((1.45, 3.90), (-0.45, 0.36)), 0.62
BS, BU, BV = np.arange(-722, 1) * 0.02, np.arange(-220, 301) * 0.02, np.arange(-310, 401) * 0.01


def world(s, u, v):
    return [A0[k] + s * T0[k] + u * R0[k] + v * U0[k] for k in range(3)]


def look(img, a, b, a0, b0, da, db):
    return ndi.map_coordinates(img, [(np.ravel(a) - a0) / da, (np.ravel(b) - b0) / db], order=1, mode="nearest").reshape(np.shape(a))


def ground(x, y):
    """The bank, the river's bed and the bottom of the pool."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    P = np.stack([x, y, 0 * x], -1)
    n1, n2 = f_(P, 1.9, 4411, 3), f_(P, 0.55, 4412, 3)
    e = x + (0.24 * f_(P * [0.3, 1, 1], 1.5, 4413, 3) + 0.06) * sm(1.3, 0.35, np.abs(x)) * sm(0.35, 0.75, np.hypot(x - FACE[0], y - FACE[1]))      # the edge of the water is not a ruler
    z = np.where(e < 0, 0.55 * np.clip(-e / 8.0, 0, 1) ** 0.86, X.pool_floor(e, y))
    z = z + (0.040 * n1 + 0.014 * n2) * sm(0.35, -0.6, x)
    z = z + 0.13 * sm(0.75, 0.0, y - LEFT) * sm(-0.3, -1.4, x)           # it is heaped up under the left wall
    bed = -0.60 + 0.05 * n1 + 0.012 * n2
    m = sm(1.58, 3.00, y + 0.42 * f_(P * [1, 0.2, 1], 2.6, 4414, 2) + 0.16 * f_(P, 0.75, 4415, 2))
    return z + (np.minimum(z, bed) - z) * m


def lines(x):
    """The two walls: y at x, without their ledges."""
    P = flat3(x, 0.0)
    left = np.interp(x, [-9, -1.2, 1.9, 4.0], [LEFT, LEFT, -2.28, -2.2]) + 0.10 * f_(P, 2.6, 4421, 2) * sm(1.0, -0.5, x)
    right = np.interp(x, [-9, 0.0, 1.0, 2.0, 4.0], [RIGHT, RIGHT, 3.65, 2.45, 2.2]) + 0.12 * f_(P + [0, 9, 0], 2.9, 4422, 2) * sm(1.0, -0.5, x)
    return left, right


def beside(x, y):
    """How far a place is from the line he walks."""
    P, best = np.stack([x, y], -1), 99.0
    for a, b in zip(WALK[:-1], WALK[1:]):
        t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        best = np.minimum(best, np.linalg.norm(P - a - t[..., None] * (b - a), axis=-1))
    return best


def shapes():
    lift = X.rel()["lift"][0]
    big = lambda a, b, k: 0.10 * f_(np.stack(np.broadcast_arrays(a, b, 11.0 * k), -1), 2.6, 4431, 3)      # noqa: E731
    out = {}
    for name, side, y in (("left", -1, LEFT), ("right", 1, RIGHT)):
        P = (A0 + T0 * BS[:, None] + R0 * (y + 0.05 * BS)[:, None])[:, :2]
        q = BV[None] + np.interp(y - 0.05 * BS, X.U, lift)[:, None]
        E = 0.85 * ledges(P, BS, q, side, 0.01, 0.02) + big(BS[:, None], BV[None] * 1.5, side) + 0.55 * notch(P, 4240)[:, None]
        out[name] = ndi.gaussian_filter(np.clip(E, -0.04, 0.62).astype(F), (1.1, 1.3))
    P = np.stack([np.full(BU.shape, BACK), BU - 0.5], 1)
    v0 = -8.4 * 0.2056 / 0.9786                                       # over the back wall the beds stand higher in the frame of the ring
    E = 0.9 * ledges(P, BU, BV[None] + np.interp(BU, X.U, lift)[:, None], 3, 0.01, 0.02) + big(BU[:, None], BV[None] * 1.5 + v0, 3)
    E = ndi.gaussian_filter(np.clip(E, -0.04, 0.60).astype(F), (1.1, 1.3))
    D, ((u0, u1), (v1, v2)) = E.copy(), HOLLOW
    for j in range(D.shape[1] - 2, -1, -1):
        D[:, j] = np.minimum(D[:, j], D[:, j + 1] + RUNS_IN * 0.01)
    out["back"] = E + (D - E) * (sm(u0 - 0.12, u0, BU) * sm(u1 + 0.12, u1, BU))[:, None] * (sm(v1 - 0.12, v1, BV) * sm(v2 + 0.10, v2, BV))[None]
    # the lid: the bedding planes, and where it comes down steeper than they lie, a stair turned upside down
    s, v = np.meshgrid(BS, BV, indexing="ij")
    x, _, z = world(s, 0 * s, v)
    t = BV[np.argmax(z > np.interp(x, *X.LID), axis=1)]
    s, u = np.meshgrid(BS, BU, indexing="ij")
    P3 = np.stack([A0[0] + s * T0[0] + u * R0[0], A0[1] + s * T0[1] + u * R0[1]], -1)
    L = np.interp(BU, X.U, lift)[None] + 0.030 * f_(np.concatenate([P3, 0 * P3[..., :1]], -1), 2.4, 4234, 3)
    pb = [np.searchsorted(X.SMALL[k], a) for k, a in enumerate(X.squares(P3))]
    plate = X.hash01(pb[0], pb[1], 177)
    plate = np.where(plate < 0.50, 0.0, np.where(plate < 0.78, 0.12, 0.30)) - 0.10
    near = sm(-0.2, 0.9, P3[..., 0])
    want = t[:, None] + (0.10 * f_(flat3(s, u), 2.2, 4433, 3) + plate) * (1 - 0.80 * near)
    q = want + L
    mid = (BEDS[1:] + BEDS[:-1]) / 2
    a, b = BEDS[np.searchsorted(mid, q)] - L, SHEETS[np.searchsorted((SHEETS[1:] + SHEETS[:-1]) / 2, q)] - L
    roof = 0.90 * (a + (b - a) * near) + 0.10 * want + 0.75 * notch(P3, 4240) * sm(1.3, 0.3, P3[..., 0])
    out["roof"] = ndi.gaussian_filter(roof.astype(F), (1.2, 1.2))
    return out


SH = None


def bank(s, u, v):
    """Positive in the open."""
    global SH
    if SH is None:
        SH = shapes()
    x, y, z = world(s, u, v)
    yl, yr = lines(x)
    left = y - yl + look(SH["left"], s, v, BS[0], BV[0], 0.02, 0.01)
    right = yr + look(SH["right"], s, v, BS[0], BV[0], 0.02, 0.01) - y
    back = x - BACK + look(SH["back"], u, v, BU[0], BV[0], 0.02, 0.01)
    roof = look(SH["roof"], s, u, BS[0], BU[0], 0.02, 0.02) - v
    f = smin(smin(smin(left, right, 0.20), back, 0.25), roof, 0.10)
    in_ = sm(BACK + 0.35, BACK - 0.5, x)                               # both openings are wider at their mouths and turn away into the dark
    for (m, w, h), z0, turn, deep in ((WAY, 1.33, -0.55, 2.1), (SPRING, -0.10, 0.5, 2.7)):
        c = m + turn * sm(BACK - 0.6, BACK - deep, x)
        r = 1.0 + 0.16 * (1 - in_)
        d = (1 - (np.abs((y - c) / (w * r)) ** 2.6 + np.abs((z - z0) / (h * r)) ** 2.6) ** (1 / 2.6)) * min(w, h)
        d = np.minimum(np.minimum(d, x - (BACK - deep)), BACK + 1.0 - x)
        f = smax(f, d, 0.09)
    n = np.abs(f) < 0.22
    P = np.stack([s[n], u[n], v[n]], -1)
    f[n] += 0.050 * dish(P * [0.62, 1.0, 1.0] + 0.05 * f_(P, 0.5, 4283, 2)[..., None], 0.40, 4281) - 0.020 + 0.011 * f_(P, 0.26, 4282, 3)
    e = 0.04
    g = ground(x, y)
    k = np.flatnonzero((x > -7.6) & (x < 0.45) & (z > g - 0.1) & (z < g + 2.6) & (f < 0.3))
    if len(k):                                                       # nothing hangs into his way
        a, b, c = x[k], y[k], z[k]
        n = f_(np.stack([a, b, c], -1), 0.7, 4451, 3)
        free = smin(ASIDE + 0.13 + 0.07 * n - beside(a, b), np.interp(a, *HEAD) + 0.07 + 0.05 * n - (c - g[k]), 0.16)
        f[k] = smax(f[k], np.minimum(free, 0.3), 0.07)
    slope = np.hypot((ground(x + e, y) - g) / e, (ground(x, y + e) - g) / e)
    return smin(f, (z - g) / np.sqrt(1 + np.minimum(slope, 3.0) ** 2), 0.045)


def field(s, u, v):
    k = sm(SEAM, OPEN, s)
    out = np.empty(np.shape(s))
    a, b = k < 1, k > 0
    out[a] = X.field(s[a], u[a], v[a]) * (1 - k[a])
    out[b & ~a] = 0.0
    out[b] += k[b] * bank(s[b], u[b], v[b])
    return out


# ------------------------------------------------------------------ what lies on it
def many(at, up, d, kinds, g, tint, sink, share=None):
    """Hundreds of stones in one go: places (n, 3) on the ground, the ground's normals, their sizes."""
    P, out = X.pebbles(), []
    k = g.integers(len(P), size=len(at)) if kinds is None else kinds
    for j, p in enumerate(P):
        i = np.flatnonzero(k == j)
        if not len(i):
            continue
        V0, T0_, N0 = p["V"], p["T"], p["N"]
        if share:
            V0, T0_ = X.thinner(V0, T0_, np.zeros(0, int), share)
            N0 = unit(V0 / np.array([0.25, 0.16, 0.08]))
        z = unit(up[i] + g.normal(0, 0.22, (len(i), 3)))
        a = g.uniform(0, TAU, len(i))
        x = unit(np.cross(np.stack([np.sin(a), -np.cos(a), 0 * a + 0.05], 1), z))
        M = np.stack([x, np.cross(z, x), z], 2)
        V = np.einsum("nij,mj->nmi", M, V0) * d[i, None, None] + at[i, None] + up[i, None] * (d[i] * sink[i])[:, None, None]
        N = np.einsum("nij,mj->nmi", M, N0)
        m, nv = len(i), len(V0)
        T = (T0_[None] + (np.arange(m) * nv)[:, None, None]).reshape(-1, 3)
        t = np.repeat(tint[i], nv)
        out.append(dict(V=V.reshape(-1, 3), T=T, N=N.reshape(-1, 3), code=1.0 + t, cav=np.clip(0.60 + 0.25 * N.reshape(-1, 3)[:, 2], 0, 1) * np.clip(0.35 + (N0 @ [0, 0, 1])[None].repeat(m, 0).ravel() * 0.35 + 0.35, 0.25, 1), silt=np.full(m * nv, 0.0)))
    return out


def slope_at(x, y, e=0.03):
    z = ground(x, y)
    return z, unit(np.stack([-(ground(x + e, y) - ground(x - e, y)) / (2 * e), -(ground(x, y + e) - ground(x, y - e)) / (2 * e), np.ones(len(x))], 1))


def stones():
    g = rng(4501)
    out = []
    for n, (lo, mid, hi), share in ((3400, (0.016, 0.027, 0.045), 0.25), (1150, (0.045, 0.062, 0.10), 0.68), (64, (0.10, 0.145, 0.24), None)):
        x, y = g.uniform(-8.6, 1.0, 5 * n), g.uniform(-2.7, 4.2, 5 * n)
        P = np.stack([x, y, 0 * x], 1)
        dense = 0.35 + 0.9 * f_(P, 1.1, 4502, 3) + 0.35 * np.exp(-((x + 0.1) / 0.5) ** 2) + 0.25 * sm(1.9, 2.4, y)      # they lie in drifts, and where the water has washed out the sand
        dense = dense * (np.hypot(x - SLAB[0], y - SLAB[1]) > 0.36) * (np.hypot(x - FACE[0], y - FACE[1]) > (0.42 if mid > 0.05 else 0.30))
        yl, yr = lines(x)
        k = np.flatnonzero((g.random(5 * n) < dense) & (y > yl + 0.06) & (y < yr - 0.06) & ((x > BACK + 0.1) | (np.abs(y - WAY[0]) < 0.5)))[:n]
        x, y = x[k], y[k]
        d = np.clip(np.exp(g.normal(math.log(mid), 0.32, len(k))), lo, hi)
        z, up = slope_at(x, y)
        out += many(np.stack([x, y, z], 1), up, d, None, g, g.random(len(k)), g.uniform(-0.04, 0.20, len(k)) if mid < 0.05 else g.uniform(-0.10, 0.16, len(k)), share)
    n = 420                                                          # where he puts his face into the water: fine gravel, seen from a hand's breadth away
    r, a = 0.40 * g.random(n) ** 0.6, g.uniform(0, TAU, n)
    x, y, d = FACE[0] + r * np.cos(a), FACE[1] + r * np.sin(a), np.clip(np.exp(g.normal(math.log(0.0095), 0.38, n)), 0.004, 0.022)
    z, up = slope_at(x, y)
    return out + many(np.stack([x, y, z], 1), up, d, None, g, g.random(n), g.uniform(-0.05, 0.22, n))


def lamp_stone():
    p = X.solid(X.block(0.50, 0.38, 0.13, 4511, worn=0.020, rough=0.45), (0.76, 0.62, 0.22), 0.0125, 0.30)
    V = p["V"]
    top = V[(np.abs(V[:, 0]) < 0.10) & (np.abs(V[:, 1]) < 0.09) & (V[:, 2] > 0)]
    a = np.linalg.lstsq(np.c_[top[:, :2], np.ones(len(top))], top[:, 2], rcond=None)[0]        # its middle is level
    V = V - np.stack([0 * V[:, 0], 0 * V[:, 0], V[:, :2] @ a[:2] + a[2]], 1)
    return dict(V=V + SLAB, T=p["T"], N=p["N"], code=np.full(len(V), 1.35), cav=p["cav"], silt=np.zeros(len(V)))


def twigs(rock):
    """What the last high water has left: twigs on the ledges and in the cracks up to 1.4 m, and in a line at the back of the bank."""
    from scipy.spatial import cKDTree
    g = rng(4521)
    V, N = rock["V"], rock["N"]
    wall = np.flatnonzero((V[:, 2] > 0.95) & (V[:, 2] < 1.42) & (V[:, 0] < 0.2) & (V[:, 0] > BACK - 0.3) & (N[:, 2] > -0.15))
    shelf = wall[N[wall, 2] > 0.45]
    low = np.flatnonzero((V[:, 2] > 0.40) & (V[:, 2] < 0.75) & (V[:, 0] < -5.5) & (N[:, 2] > 0.8))
    tree = cKDTree(V)
    out = []
    for n, where in ((52, shelf if len(shelf) > 50 else wall), (30, wall), (46, low)):
        for i in g.choice(where, n):
            L, r = float(np.clip(g.lognormal(math.log(0.15), 0.5), 0.05, 0.42)), g.uniform(0.0016, 0.0045)
            m = N[i]
            d = unit(np.cross(m, [0, 0, 1]) + 1e-3) if m[2] < 0.6 else np.array([math.cos(b := g.uniform(0, TAU)), math.sin(b), 0.0])
            d = unit(d + g.normal(0, 0.30, 3))
            c = [V[i] + m * (r + 0.002)]
            for _ in range(6):                                       # it lies on the rock as well as a stiff thing can
                d = unit(d + g.normal(0, 0.16, 3))
                q = c[-1] + d * L / 6
                j = tree.query(q)[1]
                h = (q - V[j]) @ N[j]
                c.append(q + N[j] * max(r + 0.001 - h, -0.25 * max(h - 0.02, 0)))
            c = np.array(c)
            t = unit(np.gradient(c, axis=0))
            a = unit(np.cross(t, [0.3, 0.2, 1.0]))
            b = np.cross(t, a)
            w = np.arange(6) / 6 * TAU
            taper = np.linspace(1.0, 0.45, 7)[:, None, None] * r
            ring = a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]
            P = (c[:, None] + ring * taper).reshape(-1, 3)
            T = []
            for k in range(6):
                for o in range(6):
                    p0, p1 = k * 6 + o, k * 6 + (o + 1) % 6
                    T += [(p0, p1, p1 + 6), (p0, p1 + 6, p0 + 6)]
            T += [(36, 36 + o, 37 + o) for o in range(1, 5)] + [(0, o + 1, o) for o in range(1, 5)]
            T = np.array(T)
            f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            if (f * (P[T].mean(1) - c[np.minimum(T[:, 0] // 6, 6)])).sum() < 0:
                T = T[:, ::-1]
            out.append(dict(V=P, T=T, N=unit(ring).reshape(-1, 3), code=np.full(len(P), 3.0), cav=np.full(len(P), 0.55), silt=np.full(len(P), g.uniform(0, 1))))
    return out


def walks(V):
    """The capsule that he is (0.34 m thick, 1.80 m high, he steps up 0.40 m) pushed along his way, and the way itself with its full width and height: how many points of the rock stand in them."""
    x, y, z = V.T
    d, h = beside(x, y), V[:, 2] - ground(x, y)
    way = (d < ASIDE) & (h > 0.40) & (h < np.interp(x, *HEAD)) & (x < -0.20)
    man = (d < 0.40) & (h > 0.40) & (h < 1.86) & (x < -0.20)
    return int(man.sum()), int(way.sum())


def known(p):
    """uv and colour of a part that is given in the world."""
    V, N = p["V"], p["N"]
    r = V - A0
    s, u, v = r @ T0, r @ R0, r @ U0
    n = len(V)
    q = X.height(s, u, v) if "code" not in p else v
    uv = [np.stack([s, u], 1), np.stack([q, p.get("code", np.zeros(n))], 1), np.tile([math.atan2(T0[1], T0[0]), math.asin(T0[2])], (n, 1))]
    o = np.zeros(n)
    return dict(V=V, T=p["T"], N=N, uv=uv, col=np.stack([p["cav"], p.get("silt", o), p.get("gravel", o), p.get("black", o)], 1))


def build():
    step = X.FINE
    k1 = int(round(SEAM / step))
    ax = [np.arange(int(round(-14.2 / step)), k1 + 6) * step, np.arange(-92, 140) * step, np.arange(-75, 97) * step]
    g = X.stout(X.grid(ax, field, None), step)
    V, T, cell = X.cut(g, ax)
    V, T, _ = X.tidy(V, T, cell[:, 0] < len(ax[0]) - 1 - 5)
    V, T = X.one_skin(V, T, 3000)
    r = X.rim(T)
    stray = (np.abs(V[r, 0] - SEAM) > 1e-4).any(1).sum()
    n0 = len(T)
    V, T = X.thinner(V, T, np.unique(r), 0.36)
    n, cav, open_ = X.Skin(ax, g).learn(V)
    W, N = np.stack(world(*V.T), 1), n @ np.stack([T0, R0, U0])
    x, y, z = W.T
    gr = ground(x, y)
    on = sm(0.10, 0.02, np.abs(z - gr)) * sm(0.45, 0.72, N[:, 2])
    dark = sm(BACK - 0.05, BACK - 1.5, x)                              # no light comes out of the openings
    face = sm(0.62, 0.30, np.hypot(x - FACE[0], y - FACE[1]))
    sand = on * np.maximum(face, 1.0 * sm(0.15, 0.55, f_(np.stack([x, y, 0 * x], 1), 0.9, 4541, 3) + 0.35 * sm(0.9, 1.5, x)))
    rock = dict(V=W, T=T, N=N, cav=np.maximum(cav * (0.25 + 0.75 * open_), X.DIM) * (1 - 0.97 * dark), silt=0.75 * sand, gravel=on * (1 - 0.92 * face), black=np.clip(0.42 + 1.2 * f_(W, 2.6, 4542, 3), 0, 1) * sm(0.2, -0.3, N[:, 2]) * 0.8)
    print("   bank: %d triangles, %d when thinned, %d open edges beside the seam; z at (0.42, -0.25) is %.3f" % (n0, len(T), stray, float(ground(np.array([0.42]), np.array([-0.25]))[0])), flush=True)
    print("   his way: %d points of the rock in the capsule, %d in the corridor" % walks(W), flush=True)
    st = stones()
    tw = twigs(rock)
    lamp = lamp_stone()
    X.write("Bank", [known(p) for p in [rock, lamp] + st + tw])
    w, t = X.thinner(W, T, np.zeros(0, int), 0.10)
    f = np.cross(w[t[:, 1]] - w[t[:, 0]], w[t[:, 2]] - w[t[:, 0]])
    m = unit(np.stack([np.bincount(t.ravel(), np.repeat(f[:, k], 3), len(w)) for k in range(3)], 1))
    X.write("Bank_Walk", [known(dict(V=w, T=t, N=m, cav=np.full(len(w), 0.6)))] + [known(lamp)])


if __name__ == "__main__":
    build()
