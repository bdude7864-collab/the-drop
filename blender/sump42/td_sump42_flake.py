"""THE DROP - mission 4.2 "The Sump": the slab that comes off the roof, two smaller ones, what is left of it on the floor, and the well shrimp in the pool.

  python3 blender/sump42/td_sump42_flake.py [Flake Flake_B Flake_C Rubble Shrimp]            writes export/sump42/SM_Sump42_<Name>.fbx

Flake 1.15 x 0.75 x 0.11 m, Flake_B 0.35, Flake_C 0.20 m: the origin is the middle. Its lower face is the old roof, worn smooth by the water; the upper one and the sides broke today and are pale (code below 0).
Rubble: the same slab in four pieces with its crumbs in the silt, the origin on the floor. Shrimp: 11 mm, the origin on the ground under its middle, +x is its head; its colour: red the gut that shines
through, green how thin it is there.
"""
import math
import sys

import numpy as np

import td_sump42_rock as X
from td_sump42_rock import TAU, f_, flat3, rng, sm, smax, unit

SLAB = (1.15, 0.75, 0.11, 4601)


def torn(L, B, H, seed, cracks=()):
    """The field of a slab, negative inside. cracks: half spaces (nx, ny, c) that cut a piece out of it."""
    g = rng(seed)
    n = 9
    w = float(np.clip(L / 0.75, 0.03, 1.0))                              # small pieces have small roughness
    c = w ** 0.6
    a = (np.arange(n) + g.uniform(-0.28, 0.28, n)) / n * TAU + g.uniform(0, TAU)
    lean = g.uniform(-0.42, 0.42, n)
    N = unit(np.stack([np.cos(a), np.sin(a), lean], 1))
    far = 1 / np.sqrt((np.cos(a) / (L / 2)) ** 2 + (np.sin(a) / (B / 2)) ** 2) * g.uniform(0.80, 1.0, n)
    # as long and as wide as it is wanted
    t = np.linspace(0, TAU, 721)
    d = np.stack([np.cos(t), np.sin(t)], 1)
    r = (far[None] / np.maximum(d @ N[:, :2].T, 1e-3)).min(1)
    kx, ky = L / np.ptp(r * d[:, 0]), B / np.ptp(r * d[:, 1])
    mx, my = (r * d[:, 0]).max() + (r * d[:, 0]).min(), (r * d[:, 1]).max() + (r * d[:, 1]).min()

    def f(x, y, z):
        P = np.stack([x / kx + mx / 2, y / ky + my / 2, z], -1)
        side = (P @ N.T - far).max(-1)
        side = side + 0.024 * w * f_(P * [1, 1, 0.35], 0.21 * c, seed + 1, 3) + 0.007 * w * f_(P * [1, 1, 2.0], 0.055 * c, seed + 2, 3)
        flat = P * [1, 1, 0]
        h = 0.5 + 0.8 * f_(flat, 0.42 * c, seed + 3, 3)                      # it has torn along its sheets: low steps with ragged edges
        steps = np.floor(h * 4) / 4 + 0.25 * np.clip((h * 4 % 1) * 5, 0, 1) - 0.25
        thin = 0.35 * H * sm(-0.10 * w, 0.0, side) * (0.5 + 0.9 * f_(flat, 0.30 * c, seed + 4, 2))      # towards its edge it runs out
        top = z - H / 2 + 0.20 * H * (1 - np.clip(steps, 0, 1)) + 0.0035 * w * f_(flat, 0.05 * c, seed + 5, 3) + np.maximum(thin, 0)
        low = -z - H / 2 + 0.006 * w * (1 - X.dish(flat, 0.20, seed + 6)) + 0.003 * w * f_(flat, 0.12, seed + 7, 2)
        b = smax(smax(top, side, 0.006 * w), low, 0.008 * w)
        for nx, ny, off in cracks:
            b = smax(b, P[..., 0] * nx + P[..., 1] * ny - off + 0.022 * f_(P * [1, 1, 0.4], 0.16, seed + 8, 3), 0.005)
        return b
    return f


def slab(L, B, H, seed, step, share, cracks=()):
    p = X.solid(torn(L, B, H, seed, cracks), (L * 1.06, B * 1.06, H * 1.3), step, share)
    n = p["N"]
    p["fresh"] = np.clip(sm(-0.62, -0.30, n[:, 2]) * (0.92 + 0.25 * f_(p["V"], 0.11, seed + 9, 3)), 0, 1)
    p["cav"] = np.clip(p["cav"], 0.25, 1)
    return p


def own(p, silt=0.0):
    """uv and colour of a thing whose directions are its own."""
    V = p["V"]
    n = len(V)
    q = V[:, 2] + 1.40                                                # a pure bed: no chert in it
    uv = [np.stack([V[:, 0] + 0.7, V[:, 1] + 0.3], 1), np.stack([q, -p["fresh"] if "fresh" in p else np.zeros(n)], 1), np.zeros((n, 2))]
    return dict(V=V, T=p["T"], N=p["N"], uv=uv, col=np.stack([np.clip(p["cav"] * (0.35 + 0.65 * p.get("open", np.ones(n))), 0.22, 1), np.broadcast_to(silt, n), np.zeros(n), np.zeros(n)], 1))


def flakes(name):
    L, B, H, seed, step, share = {"Flake": (*SLAB, 0.0075, 0.16), "Flake_B": (0.35, 0.25, 0.060, 4621, 0.0045, 0.14), "Flake_C": (0.20, 0.135, 0.042, 4641, 0.0035, 0.12)}[name]
    X.write(name, [own(slab(L, B, H, seed, step, share))])


def rubble():
    g = rng(4651)
    L, B, H, seed = SLAB
    c1, c2 = (0.93, 0.36, 0.04), (-0.30, 0.95, 0.03)
    no = lambda c: tuple(-a for a in c)      # noqa: E731
    parts = []
    for cr, move, turn, tip in (((c1, c2), (-0.10, -0.09, 0.030), 9, (4.0, -5.0)), ((c1, no(c2)), (-0.02, 0.05, 0.085), -21, (-13.0, 9.0)), ((no(c1), c2), (0.17, -0.10, 0.018), 16, (3.0, 7.5)), ((no(c1), no(c2)), (0.26, 0.17, 0.034), -34, (-16.0, 11.0))):
        p = slab(L, B, H, seed, 0.010, 0.20, cr)
        a, tx, ty = math.radians(turn), math.radians(tip[0]), math.radians(tip[1])
        M = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(tx), -math.sin(tx)], [0, math.sin(tx), math.cos(tx)]]) @ np.array([[math.cos(ty), 0, math.sin(ty)], [0, 1, 0], [-math.sin(ty), 0, math.cos(ty)]])
        m = p["V"].mean(0)
        p["V"], p["N"] = (p["V"] - m) @ M.T + m + move, p["N"] @ M.T
        parts.append(p)
    for k in range(38):                                              # crumbs
        d = float(np.clip(g.lognormal(math.log(0.060), 0.5), 0.025, 0.17))
        a, r = g.uniform(0, TAU), g.uniform(0.35, 1.15)
        p = slab(d, d * g.uniform(0.6, 0.9), d * g.uniform(0.25, 0.5), 4700 + 7 * k, max(d / 26, 0.0028), 0.12)
        M = X.turned(g, (0, 0, 1), 0.35)
        p["V"], p["N"] = p["V"] @ M.T + [math.cos(a) * r * 0.62, math.sin(a) * r * 0.44, 0.030 * float(sm(1.3, 0.5, r)) + d * g.uniform(0.02, 0.18)], p["N"] @ M.T
        parts.append(p)
    # the silt that has settled on it and round it
    n = 150
    x, y = np.meshgrid(np.linspace(-1.0, 1.0, n), np.linspace(-0.75, 0.75, n), indexing="ij")
    r = np.hypot(x / 1.0, y / 0.75)
    z = 0.030 * sm(0.98, 0.35, r + 0.16 * f_(flat3(x, y), 0.7, 4661, 3)) + 0.010 * f_(flat3(x, y), 0.33, 4662, 3) * sm(0.98, 0.6, r) - 0.030 * sm(0.80, 1.0, r)
    V = np.stack([x, y, z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
    a = (i * n + j).ravel()
    T = np.concatenate([np.stack([a, a + n, a + n + 1], 1), np.stack([a, a + n + 1, a + 1], 1)])
    T = T[(r.ravel()[T] < 0.99).all(1)]
    N = unit(np.stack([-np.gradient(z, 2.0 / (n - 1), axis=0), -np.gradient(z, 1.5 / (n - 1), axis=1), np.ones_like(z)], -1)).reshape(-1, 3)
    V, T, used = X.tidy(V, T)
    out = [own(p, 0.0) for p in parts] + [own(dict(V=V, T=T, N=N[used], cav=np.full(len(V), 0.62)), 1.0)]
    X.write("Rubble", out)


# ------------------------------------------------------------------ the shrimp, in millimetres
def tube(C, r, sides, up=(0.1, 1.0, 0.2)):
    C, r = np.asarray(C, float), np.asarray(r, float)
    t = unit(np.gradient(C, axis=0))
    a = unit(np.cross(t, up))
    b = np.cross(t, a)
    w = np.arange(sides) / sides * TAU
    ring = a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]
    P = C[:, None] + ring * r[:, None, None]
    T = [(k * sides + o, k * sides + (o + 1) % sides, (k + 1) * sides + (o + 1) % sides, (k + 1) * sides + o) for k in range(len(C) - 1) for o in range(sides)]
    T = np.array([[(q[0], q[1], q[2]), (q[0], q[2], q[3])] for q in T]).reshape(-1, 3)
    return P.reshape(-1, 3), T, ring.reshape(-1, 3)


def shrimp():
    """Niphargus: narrow, bent like a comma, blind. Twelve plates over its back, each a little over the next; two long feelers and two short ones, seven pairs of legs, the tail under it."""
    g = rng(4681)
    parts = []

    def add(P, T, N, gut, thin):
        P, T, N = np.asarray(P, float), np.asarray(T), np.asarray(N, float)
        f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        if (f * N[T].mean(1)).sum() < 0:
            T = T[:, ::-1]
        parts.append(dict(V=P, T=T, N=unit(N), gut=np.broadcast_to(gut, len(P)).astype(float), thin=np.broadcast_to(thin, len(P)).astype(float)))
    n = 13
    t = np.linspace(0, 1, 121)
    bend = np.interp(t, [0, 0.12, 0.55, 0.78, 1.0], [-0.42, -0.10, 0.62, 1.45, 2.75])      # its back turns down behind, the tail is folded under
    ds = 14.2 / 120
    S = np.cumsum(np.stack([-np.cos(bend), -np.sin(bend) + 0.0], 1) * ds, 0)              # x backwards, z down
    S = S - [(S[:, 0].max() + S[:, 0].min()) / 2, 0]
    spine = lambda a: np.stack([np.interp(a, t, S[:, 0]), np.interp(a, t, S[:, 1])], -1)      # noqa: E731
    e = np.linspace(0.075, 0.97, n)
    high = lambda a: np.interp(a, [0, 0.08, 0.25, 0.5, 0.68, 0.85, 1.0], [0.55, 0.88, 1.12, 1.25, 1.02, 0.62, 0.22])      # noqa: E731
    m = 14
    w = np.arange(m) / m * TAU
    for k in range(n - 1):                                           # a plate: its hind edge stands a little over the next one
        a = np.array([e[k] - 0.004, (e[k] + e[k + 1]) / 2, e[k + 1] + 0.010])
        c, d = spine(a), unit(spine(a + 0.01) - spine(a - 0.01))
        up = np.stack([-d[:, 1], d[:, 0]], 1) * np.sign(-d[:, :1])         # the side of the back
        h = high(a) * [0.95, 1.02, 1.06]
        deep = np.where(k < 7, 1.18, 1.0)                              # the plates of its flanks hang down over the legs
        ring = np.stack([up[:, None, 0] * (np.cos(w) * np.where(np.cos(w) < 0, deep, 1.0) * h[:, None]), np.sin(w)[None] * 0.56 * h[:, None], up[:, None, 1] * (np.cos(w) * np.where(np.cos(w) < 0, deep, 1.0) * h[:, None])], -1)
        P = np.stack([c[:, None, 0] + ring[..., 0], ring[..., 1], c[:, None, 1] + ring[..., 2]], -1)
        i, j = np.meshgrid(np.arange(2), np.arange(m), indexing="ij")
        q = np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], -1).reshape(-1, 4)
        T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        N = np.stack([ring[..., 0], ring[..., 1] / 0.30, ring[..., 2]], -1)
        gut = np.exp(-((np.cos(w) - 0.30) / 0.34) ** 2) * (np.abs(np.sin(w)) > 0.5)
        thin = np.clip(0.35 + 0.5 * (np.cos(w) < -0.5) + 0.25 * np.array([0, 0, 1])[:, None], 0, 1)
        add(P.reshape(-1, 3), T, N.reshape(-1, 3), np.tile(gut, 3) * (1 if 0 < k < 10 else 0.4), np.broadcast_to(thin, (3, m)).ravel())
    # head and end: blunt caps
    for a, size, way in ((e[0], 0.82, -1), (e[-1], 0.24, 1)):
        c, d = spine(np.array([a]))[0], unit(spine(np.array([a + 0.01]))[0] - spine(np.array([a - 0.01]))[0]) * way
        u = np.array([-d[1], d[0]])
        rr = np.linspace(0, math.pi / 2, 4)
        P, N = [], []
        for q in rr:
            for o in w:
                v = np.array([d[0] * math.sin(q) + u[0] * math.cos(q) * math.cos(o), math.cos(q) * math.sin(o) * 0.60, d[1] * math.sin(q) + u[1] * math.cos(q) * math.cos(o)])
                P.append([c[0], 0, c[1]] + v * size * [1.0, 1.0, 1.0])
                N.append(v)
        T = np.array([[(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m), (i * m + j, (i + 1) * m + (j + 1) % m, (i + 1) * m + j)] for i in range(2) for j in range(m)] + [[(2 * m + j, 2 * m + (j + 1) % m, 3 * m), (2 * m + j, 3 * m, 2 * m + j)] for j in range(m)]).reshape(-1, 3)
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        add(P, T, N, 0.0, 0.3)
    nose = spine(np.array([0.045]))[0]
    for side in (-1, 1):
        for L, z0, dirz, r in ((5.4, 0.35, 0.30, 0.135), (3.0, -0.25, -0.18, 0.12)):      # feelers: two long, two short
            q = np.linspace(0, 1, 8)
            C = np.stack([nose[0] + 0.3 + L * q * (1 - 0.18 * q), side * (0.24 + L * 0.20 * q + 0.10 * np.sin(3 * q)), nose[1] + z0 + L * (dirz * q - 0.42 * q ** 2) + 0.06 * np.sin(7 * q)], 1)
            P, T, N = tube(C, r * (1 - 0.80 * q), 3)
            add(P, T, N, 0.0, 0.75)
        for k in range(7):                                           # legs: the first two are hands, the last three point backwards
            c = spine(np.array([e[k + 1] - 0.02]))[0]
            back = k >= 4
            L = (1.5, 1.7, 2.3, 2.4, 2.7, 3.2, 3.3)[k]
            s = -1 if back else 1
            y = side * 0.50
            C = np.array([[c[0], y, c[1] - 0.9], [c[0] + s * 0.30 * L, y * 1.8, c[1] - 0.9 - 0.32 * L], [c[0] + s * 0.16 * L, y * 2.0, c[1] - 0.9 - 0.68 * L], [c[0] + s * 0.42 * L, y * 1.7, c[1] - 0.9 - 0.98 * L]]) + g.normal(0, 0.05, (4, 3))
            P, T, N = tube(C, np.array([0.17, 0.12, 0.15 if k < 2 else 0.09, 0.025]) * (1.25 if k < 2 else 1.0), 3)
            add(P, T, N, 0.0, 0.7)
        for k in range(3):                                           # the forked tail
            c = spine(np.array([0.86 + 0.05 * k]))[0]
            d = unit(spine(np.array([0.9 + 0.05 * k]))[0] - spine(np.array([0.84 + 0.05 * k]))[0])
            C = np.array([[c[0], side * 0.15, c[1]], [c[0] + d[0] * 0.8 - 0.35, side * 0.32, c[1] + d[1] * 0.8 - 0.10], [c[0] + d[0] * 1.4 - 0.9, side * 0.42, c[1] + d[1] * 1.4 - 0.05]])
            P, T, N = tube(C, [0.12, 0.08, 0.02], 3)
            add(P, T, N, 0.0, 0.7)
    V = np.concatenate([p["V"] for p in parts])
    a, b = math.radians(58), math.radians(-4)                        # it lies on its side, as they do when there is no water to swim in, its head a little higher
    M = np.array([[math.cos(b), 0, -math.sin(b)], [0, 1, 0], [math.sin(b), 0, math.cos(b)]]) @ np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    body = np.concatenate([p["V"] for p in parts[:n]]) @ M.T
    k = 11.0 / np.ptp(body[:, 0])                                      # eleven millimetres without the feelers
    mid = [(body[:, 0].max() + body[:, 0].min()) / 2, (body[:, 1].max() + body[:, 1].min()) / 2, np.percentile((V @ M.T)[:, 2], 1.5)]
    out = []
    for p in parts:
        W, N = (p["V"] @ M.T - mid) * k * 0.001, p["N"] @ M.T
        W[:, 2] = np.maximum(W[:, 2], 0.00004)
        q = len(W)
        out.append(dict(V=W, T=p["T"], N=N, uv=[W[:, :2] * 100, np.zeros((q, 2)), np.zeros((q, 2))], col=np.stack([p["gut"], p["thin"], np.zeros(q), np.ones(q)], 1)))
    X.write("Shrimp", out)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["Flake", "Flake_B", "Flake_C", "Rubble", "Shrimp"]:
        rubble() if name == "Rubble" else shrimp() if name == "Shrimp" else flakes(name)
