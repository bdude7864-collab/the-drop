"""THE DROP - mission 4.3 "DW-3": the roof over the lake, and the shaft that the pipe comes down.

  python3 blender/lake43/td_lake43_roof.py [Roof Shaft]            writes export/lake43/SM_Lake43_Roof.fbx and SM_Lake43_Shaft.fbx

The coarse shape is the map export/lake43/T_Lake43_Height.png (tools/make_lake43_roof.py; x -84 to 56 m from left to right, y -37 to 33 m from top to bottom, 0 = -4 m, 65535 = +28 m), so that the lights
of T_Lake43_Stars hang where the rock has its edges. What a map cannot have is made here: the roof is a pile of beds, 0.95 m each. A bed ends where the map steps up to the next one; there it has broken off
along the joints, block by block, and under the bed above it the water has eaten a slot. The two sets of joints of the map go on as clefts up into the dark. The shaft goes on from the hole round the pipe.
Colours of the points: red hollow or edge (0: no light comes there), alpha manganese; nothing else is used.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import td_lake43_pipe as W  # noqa: E402  (the writer)
import td_sump42_rock as X  # noqa: E402
from td_sump42_rock import F, TAU, dish, f_, hash01, sm, smax, unit  # noqa: E402

X0, X1, Y0, Y1 = -84.0, 56.0, -37.0, 33.0
STEP, BED = 0.12, 0.95
HOLE, CUT, TOP = 1.75, 26.2, 60.0                                     # the hole's radius, where the shaft takes over from the roof, where it ends
TIDE = 2.46 + 2.86 * np.arange(24)
DEEPEST = -3.1
SHARE = 0.215                                                        # so much of the triangles stays: flat undersides need few of them
rng = np.random.default_rng


def chart():
    a = cv2.imread(os.path.join(W.OUT, "T_Lake43_Height.png"), cv2.IMREAD_UNCHANGED)
    return a.astype(F) / 65535.0 * 32.0 - 4.0


def grain(size, seed, w=2048, h=1024):
    """The noise of tools/make_lake43_roof.py: with it the joints here lie exactly on those of the map."""
    g = np.random.default_rng(seed).normal(size=(max(4, int(70 / size) + 3), max(4, int(140 / size) + 3))).astype(F)
    n = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
    return n / (np.abs(n).max() + 1e-6)


# a little more than the map: in the west the lake reaches its edge, and the wall has to go on round it
GX, GY = np.arange(int(round(X0 / STEP)) - 34, int(round(X1 / STEP)) + 35) * STEP, np.arange(int(round(Y0 / STEP)) - 34, int(round(Y1 / STEP)) + 35) * STEP
LOW = -5                                                             # the lowest bed


def at_grid(a):
    """A picture of the map's size read at the grid's points: (x, y)."""
    h, w = a.shape
    x, y = np.meshgrid(GX, GY, indexing="ij")
    return ndi.map_coordinates(a, [(y - Y0) / (Y1 - Y0) * h - 0.5, (x - X0) / (X1 - X0) * w - 0.5], order=1, mode="nearest").astype(F)


def shaft_r(a, z):
    """How wide the shaft is (m from the pipe's axis): fluted by water, narrower further up, a ledge at some of the beds."""
    c = np.stack([np.cos(a), np.sin(a), 0.055 * z], -1)
    r = 1.92 - 0.50 * sm(23.5, 33.0, z) + 0.16 * f_(np.stack([np.cos(a) * 1.3, np.sin(a) * 1.3, 0.16 * z], -1), 1.6, 4701, 3)
    u = a + 0.35 * f_(c * [0, 0, 1], 0.35, 4702, 2) + 0.10 * f_(c, 0.5, 4703, 2)
    flute = np.abs(np.sin(u * 5.5 + 0.7 * np.sin(2 * a))) ** 0.7
    r = r + 0.27 * (flute - 0.55) * (0.55 + 0.6 * f_(np.stack([np.cos(a), np.sin(a), 0.12 * z], -1), 0.8, 4704, 2))
    k = np.floor(z / BED)
    t = z / BED - k
    r = r + (0.030 * sm(0.80, 0.97, t) - 0.018 * sm(0.25, 0.0, t)) * (0.4 + 1.2 * hash01(k.astype(np.int64) + 50, 3))
    r = r + 0.035 * f_(np.stack([r * np.cos(a), r * np.sin(a), z], -1), 0.45, 4705, 3)
    return np.maximum(r, np.where(z < 27.0, HOLE + 0.02, 1.02))


class Roof:
    def __init__(self):
        self.raw = chart()
        H = at_grid(cv2.GaussianBlur(self.raw, (0, 0), 1.4))
        x, y = np.meshgrid(GX, GY, indexing="ij")
        beyond = np.maximum(np.maximum(X0 - x, x - X1), np.maximum(np.maximum(Y0 - y, y - Y1), 0))
        H = np.maximum(H - 30.0 * np.maximum(beyond / 3.2, 0) ** 1.7, -3.5).astype(F)
        self.level = np.floor(H / BED + 0.5).astype(np.int32)           # the bed that one sees from below
        rest = np.clip(H - self.level * BED, -0.16, 0.16)
        self.rest = ndi.gaussian_filter(rest, 3.0)
        x, y = np.meshgrid(GX, GY, indexing="ij")
        P = np.stack([x, y, 0 * x], -1)
        self.rest = self.rest + 0.045 * f_(P, 2.2, 4711, 3) + 0.030 * dish(P + 0.15 * f_(P, 0.8, 4712, 2)[..., None], 0.62, 4713)
        # the joints of the map, and small ones between them that part the beds into blocks
        self.clefts, self.blocks = [], []
        m = np.meshgrid(np.linspace(X0, X1, 2048, endpoint=False) + (X1 - X0) / 4096, np.linspace(Y0, Y1, 1024, endpoint=False) + (Y1 - Y0) / 2048)
        for n, (ang, gap, off, deep) in enumerate(((0.42, 17.0, 3.0, 2.6), (1.93, 23.0, 8.0, 1.9))):
            u = m[0] * math.cos(ang) + m[1] * math.sin(ang) + 2.2 * grain(14, int(ang * 100)) + off
            open_ = np.clip(0.55 + 0.9 * grain(11, int(ang * 100) + 1), 0, 1)
            v, o = at_grid(u.astype(F)), at_grid(open_.astype(F))
            s = (v + gap / 2) % gap - gap / 2
            along = x * -math.sin(ang) + y * math.cos(ang)
            wide = (0.13 + 0.19 * o) * (1 + 0.6 * f_(np.stack([along, 0 * x + 9 * n, 0 * x], -1), 2.4, 4714, 3))
            up = (0.8 + 4.6 * o * o) * (1 + 0.55 * f_(np.stack([along, 0 * x + 5 + 9 * n, 0 * x], -1), 3.1, 4715, 2)) * sm(0.05, 0.35, o)
            self.clefts.append((np.abs(s + 0.10 * f_(P, 0.9, 4716 + n, 2)), np.maximum(wide, 0.02), np.maximum(up, 0.0)))
            c = np.cumsum(rng(4720 + n).uniform(0.7, 2.9, 200)) - 160.0
            self.blocks.append(np.searchsorted(c, v))
        gx, gy = np.gradient(ndi.gaussian_filter(H, 3.0), STEP)
        self.wall = sm(0.9, 2.6, ndi.maximum_filter(ndi.gaussian_filter(np.hypot(gx, gy), 3.0), 9)).astype(F)      # 1 where the map comes down steeply round the lake
        self.high, self.deep = ndi.maximum_filter(H, 31), ndi.minimum_filter(H, 31)
        # one distance for each bed: how far a place lies behind its edge
        self.top = int(self.level.max()) + 2
        self.S = np.empty((self.top - LOW + 1,) + H.shape, F)
        for k in range(LOW, self.top + 1):
            there = self.level <= k
            d = (ndi.distance_transform_edt(there) - ndi.distance_transform_edt(~there)).astype(F) * STEP if there.any() and not there.all() else np.full(H.shape, 9.0 if there.all() else -9.0, F)
            d = np.where(d > 0, d - STEP / 2, d + STEP / 2)
            d = ndi.gaussian_filter(np.clip(d, -3, 3), 0.8)
            off = hash01(self.blocks[0], self.blocks[1], np.full(H.shape, k + 40)) - 0.5
            many = hash01(self.blocks[0] // 2, self.blocks[1] // 3, np.full(H.shape, (k + 40) // 3)) - 0.5      # in the wall three beds hold together
            d = d + (0.80 * off * (1 - self.wall) + 0.55 * many * self.wall) * sm(2.4, 0.9, np.abs(d)) + 0.10 * f_(P + [0, 0, 3.0 * k], 0.55, 4731, 3)
            d = d + self.wall * (0.55 * f_(P * [1, 1, 0] + [0, 0, 0.75 * k], 4.6, 4732, 3) + 0.16 * f_(P + [0, 0, 0.95 * k], 1.5, 4733, 3))
            self.S[k - LOW] = d
        # hollows that go up, bosses that hang down: a few, away from the pipe
        g = rng(4741)
        self.lumps = []
        lake = self.raw > 9.0
        while len(self.lumps) < 52:
            a, b = g.uniform(X0 + 4, X1 - 4), g.uniform(Y0 + 4, Y1 - 4)
            if math.hypot(a, b) < 5.0 or not lake[int((b - Y0) / 70 * 1024), int((a - X0) / 140 * 2048)]:
                continue
            up = len(self.lumps) < 30
            r = g.uniform(0.45, 1.5) if up else g.uniform(0.30, 0.62)
            self.lumps.append((a, b, r, (r * g.uniform(0.5, 1.1)) if up else -r * g.uniform(0.7, 1.5)))

    def under(self, i, j):
        """How high the roof is there, without clefts and lumps."""
        return self.level[i, j] * BED + self.rest[i, j]

    def field(self, i, j, z):
        """Positive in the air. i, j: the grid's columns (n), z: heights (m); gives (n, m)."""
        L, r = self.level[i, j], self.rest[i, j]
        x, y = GX[i], GY[j]
        zz = z[None]
        rock = np.full((len(i), len(z)), -9.0, F)
        for o in (-3, -2, -1, 0, 1, 2):
            k = np.clip(L + o, LOW, self.top)
            under = zz - (k * BED + r)[:, None]
            t = under / BED
            q = hash01(k + 40, 7 + self.blocks[0][i, j] // 2, 3)
            q = np.where(self.wall[i, j] > 0.5, np.where((k + 40) % 3 == 0, 0.55 * q, 0.0) - 0.12, q)
            slot = np.maximum(0.10 + 0.42 * q, 0.0)[:, None] * sm(0.66, 0.90, t) + 0.10 * sm(0.22, 0.0, t) * (q[:, None] - 0.3)      # eaten in under the bed above, and its lower edge broken off
            rock = np.maximum(rock, np.minimum(self.S[k - LOW, i, j][:, None] - slot, under))
        f = -rock
        h = (L * BED + r)[:, None]
        for d, wide, up in self.clefts:
            w, u = wide[i, j][:, None], up[i, j][:, None]
            rise = zz - h
            c = w * np.clip(1 - np.maximum(rise, 0) / np.maximum(u, 0.05), 0, 1) ** 0.6 - d[i, j][:, None]
            f = np.where(u > 0.2, np.maximum(f, np.where(rise < u, c, -9.0)), f)
        for a, b, rad, up in self.lumps:
            n = np.flatnonzero((np.abs(x - a) < 1.8 * rad) & (np.abs(y - b) < 1.8 * rad))
            if not len(n):
                continue
            u, v = x[n] - a, y[n] - b
            c, q0 = math.cos(3.7 * a), math.sin(3.7 * a)
            u, v = u * c + v * q0, (v * c - u * q0) * (1.25 + 0.5 * math.sin(5.1 * b))
            w = np.arctan2(v, u)
            e = np.hypot(u, v) / (0.82 + 0.17 * np.sin(2 * w + a) + 0.13 * np.sin(3 * w + 2 * b) + 0.08 * np.sin(5 * w + a * b))
            e = e + 0.22 * rad * f_(np.stack([x[n], y[n], 0 * u], -1), 0.8, 4742, 2)
            hh = h[n]
            if up > 0:
                e2 = 1 - np.sqrt((e[:, None] / rad) ** 2 + (np.maximum(zz - hh, 0) / up) ** 2)
                f[n] = smax(f[n], np.where(zz > hh - 0.6, e2 * min(rad, up), -9.0), 0.10)
            else:
                t = np.clip((hh - zz) / -up, 0, 1.2)
                boss = np.minimum(rad * np.sqrt(np.clip(1 - t ** 1.6, 0, 1)) * (0.8 + 0.2 * np.cos(3 * np.arctan2(y[n] - b, x[n] - a)))[:, None] - e[:, None], np.where(t < 1.0, 9.0, -0.2))
                f[n] = -smax(-f[n], np.where(zz < hh + 0.5, boss, -9.0), 0.12)
        near = np.flatnonzero(np.hypot(x, y) < 4.0)
        if len(near):                                                # the hole round the pipe
            rr, aa = np.hypot(x[near], y[near]), np.arctan2(y[near], x[near])
            wall = shaft_r(np.repeat(aa[:, None], len(z), 1), np.repeat(zz, len(near), 0))
            f[near] = smax(f[near], (wall - rr[:, None]).astype(F), 0.06)
        return f


def calm(v, V, T, N, times=7):
    """On upright rock how hollow a point is jumps from one line of the grid to the next, and the wall got ribs like knitting from it: there every point takes the mean of itself and its near neighbours.
    What two pieces share stays as it is."""
    e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    e = e[np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) < 0.30]
    many = np.bincount(e.ravel(), minlength=len(V))
    free = (np.abs(N[:, 2]) < 0.60) & (many > 0)
    free[np.unique(X.rim(T))] = False
    v = v.astype(float).copy()
    for _ in range(times):
        s = np.bincount(e[:, 0], v[e[:, 1]], len(V)) + np.bincount(e[:, 1], v[e[:, 0]], len(V))
        v[free] = (0.4 * v + 0.6 * s / np.maximum(many, 1))[free]
    return v


def roof():
    R = Roof()
    nx, ny, side = len(GX), len(GY), 96
    parts, tris = [], 0
    for i0 in range(0, nx - 1, side):
        for j0 in range(0, ny - 1, side):
            i1, j1 = min(i0 + side, nx - 1), min(j0 + side, ny - 1)
            a, b = np.arange(max(i0 - 3, 0), min(i1 + 4, nx)), np.arange(max(j0 - 3, 0), min(j1 + 4, ny))
            i, j = (q.ravel() for q in np.meshgrid(a, b, indexing="ij"))
            lo, hi = float(R.deep[i, j].min()), float(R.high[i, j].max())   # what stands a metre and a half beside it counts too
            if hi < DEEPEST - 0.2:
                continue
            k0, k1 = int(math.floor((max(lo, DEEPEST - 0.4) - 1.5) / STEP)), int(math.ceil((hi + 6.4) / STEP))
            z = np.arange(k0, k1 + 1) * STEP
            g = np.empty((len(i), len(z)), F)
            for c in range(0, len(i), 2500):
                g[c:c + 2500] = np.clip(R.field(i[c:c + 2500], j[c:c + 2500], z), -0.5, 0.5)
            g = g.reshape(len(a), len(b), len(z))
            ax = [GX[a], GY[b], z]
            if g.min() > 0 or g.max() < 0:
                continue
            V, T, cell = X.cut(g, ax)
            m = V[T].mean(1)
            keep = (cell[:, 0] >= i0 - a[0]) & (cell[:, 0] < i1 - a[0]) & (cell[:, 1] >= j0 - b[0]) & (cell[:, 1] < j1 - b[0]) & (m[:, 2] > DEEPEST) & ~((np.hypot(m[:, 0], m[:, 1]) < 3.5) & (m[:, 2] > CUT))
            if keep.sum() < 20:
                continue
            V, T, _ = X.tidy(V, T, keep)
            n, c = X.connected(V, T)                                   # a skin without a rim is a void in the rock that nobody can look into
            open_ = np.zeros(n, bool)
            open_[c[X.rim(T)[:, 0]]] = True
            open_ &= np.bincount(c[T[:, 0]], minlength=n) >= 60
            V, T, _ = X.tidy(V, T, open_[c[T[:, 0]]])
            if len(T) < 20:
                continue
            n0 = len(T)
            V, T = X.thinner(V, T, np.unique(X.rim(T)), SHARE)
            N, cav, open_ = X.Skin(ax, g).learn(V)
            tris += len(T)
            parts.append(dict(V=V, T=T, N=N, cav=cav, open=open_, n0=n0))
        print("   x to %.0f m: %d triangles" % (GX[min(i0 + side, nx - 1)], tris), flush=True)
    out = []
    for p in parts:
        V = p["V"]
        black = np.clip(0.10 + 1.1 * f_(V, 6.5, 4751, 3), 0, 1) * 0.7
        o = np.zeros(len(V))
        out.append(dict(V=V, T=p["T"], N=p["N"], uv=np.stack([(V[:, 0] - X0) / (X1 - X0), (V[:, 1] - Y0) / (Y1 - Y0)], 1), col=np.stack([calm(np.maximum(p["cav"] * (0.25 + 0.75 * p["open"]), X.DIM), V, p["T"], p["N"]), o, o, black], 1), mat="Roof"))
    A = np.concatenate([p["V"] for p in out])
    r = np.hypot(A[:, 0], A[:, 1])
    print("   roof: %d triangles out of %d; the hole is %.2f m wide at its narrowest; lowest point within 12 m of the pipe %.2f m; from %.1f to %.1f m high" % (
        tris, sum(p["n0"] for p in parts), 2 * r.min(), A[r < 12, 2].min(), A[:, 2].min(), A[:, 2].max()), flush=True)
    W.write("Roof", out, fine=False)


def shaft():
    n, dz = 176, 0.08
    a = np.arange(n + 1) / n * TAU
    z = np.append(np.arange(CUT - 0.35, TOP, dz), TOP)
    A, Z = np.meshgrid(a, z, indexing="ij")
    r = shaft_r(A, Z).astype(float)
    r[-1] = r[0]
    r = r + 0.02 * sm(CUT + 0.4, CUT - 0.1, Z)                          # a finger's breadth behind the roof's own wall where both of them stand
    P = np.stack([r * np.cos(A), r * np.sin(A), Z], -1)
    ga = np.roll(P[:-1], -1, 0) - np.roll(P[:-1], 1, 0)
    N = unit(np.cross(np.concatenate([ga, ga[:1]]), np.gradient(P, axis=1)))
    N = N * np.where((N[..., :2] * P[..., :2]).sum(-1, keepdims=True) > 0, -1.0, 1.0)
    m = len(z)
    i, j = (q.ravel() for q in np.meshgrid(np.arange(n), np.arange(m - 1), indexing="ij"))
    k = i * m + j
    T = np.stack([np.concatenate([k, k]), np.concatenate([k + m, k + m + 1]), np.concatenate([k + m + 1, k + 1])], 1)
    V = P.reshape(-1, 3)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (f[:, :2] * V[T].mean(1)[:, :2]).sum() > 0:
        T = T[:, ::-1]
    q = r - ndi.gaussian_filter(np.concatenate([r, r, r])[:, :], (3.0, 3.0))[n + 1:2 * n + 2]
    cav = np.clip(0.52 - 6.0 * q, 0.12, 1) * sm(TOP - 1.0, TOP - 14.0, Z)
    d = np.abs(Z[..., None] - TIDE - 0.05 * f_(np.stack([np.cos(A), np.sin(A), 0.3 * Z], -1), 0.7, 4761, 2)[..., None]).min(-1)
    below = np.where(TIDE > Z[..., None], TIDE - Z[..., None], 9.0).min(-1)
    drip = sm(0.05, 0.5, f_(np.stack([np.cos(A) * 1.5, np.sin(A) * 1.5, 0.05 * Z], -1), 0.16, 4762, 3))
    line = np.clip(np.exp(-(d / 0.085) ** 2) * 1.15 + 0.55 * np.exp(-below / 0.45) * drip, 0, 1)
    o = np.zeros(cav.size)
    W.write("Shaft", [dict(V=V, T=T, N=N.reshape(-1, 3), uv=np.stack([A / TAU * 4, Z / 2.0], -1).reshape(-1, 2), col=np.stack([cav.ravel(), o, o, np.clip(0.15 + 0.95 * line, 0, 1).ravel()], 1), mat="Shaft")])


if __name__ == "__main__":
    which = sys.argv[1:] or ["Roof", "Shaft"]
    if "Roof" in which:
        roof()
    if "Shaft" in which:
        shaft()
