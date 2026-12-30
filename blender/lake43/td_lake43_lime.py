"""THE DROP - mission 4.3 "DW-3": what has grown on the pipe where the lake stood still for two days: collars of lime, and the pieces of them that fall.

  python3 blender/lake43/td_lake43_lime.py [Rim_A ... Plate_E]            writes export/lake43/SM_Lake43_Rim_A to _D and SM_Lake43_Plate_A to _E

Thin skins of calcite float on still water. Where they drift against the steel they stick, one over the other, until there is a brim round the pipe, nowhere quite closed; under water crystals grow on its
lower side. Rims: the origin is the pipe's axis at the collar's lower side. Plates: the origin is their middle, their inner side is curved like the pipe; at most 1500 triangles.
Colours of the points: red how open a place lies, green how brown the steel has made it, blue where the crystals are.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import td_lake43_pipe as W  # noqa: E402  (the writer, and the steel's radius)
import td_sump42_rock as X  # noqa: E402
from td_sump42_rock import F, TAU, f_, rng, sm, smax, smin, unit  # noqa: E402

R = 0.2035


def brim(g, seed):
    """How wide the collar is round the pipe (m), with the gaps that it has."""
    a = np.arange(720) / 720 * TAU
    c = np.stack([np.cos(a), np.sin(a), 0 * a + seed], -1)
    w = 0.165 + 0.17 * f_(c, 1.1, seed, 2) + 0.055 * f_(c, 0.35, seed + 1, 2)
    w = np.clip(w, 0.075, 0.265)
    for _ in range(int(g.integers(1, 3))):
        at, half = g.uniform(0, TAU), g.uniform(0.10, 0.42)
        d = np.abs((a - at + math.pi) % TAU - math.pi)
        w = w * sm(half * 0.65, half * 1.25, d)
    return w


class Collar:
    def __init__(self, seed):
        g = self.g = rng(seed)
        self.seed, self.w = seed, brim(g, seed)
        self.high = g.uniform(0.036, 0.060)
        self.plates = []
        for layer in range(6):                                       # rafts, lowest first: each a little smaller, all of them askew
            t = layer / 5.0
            for k in range(int(26 - 9 * t)):
                a = g.uniform(0, TAU)
                w = self.width(a) * (1.0 - 0.50 * t) * g.uniform(0.75, 1.08)
                if w < 0.03:
                    continue
                L = float(np.clip(w * g.uniform(0.55, 1.0), 0.05, 0.17))
                rho = R + g.uniform(0.0, 1.0) * max(w - 0.45 * L, 0.0)
                n = int(g.integers(5, 8))
                b = np.sort((np.arange(n) + g.uniform(-0.32, 0.32, n)) / n * TAU + g.uniform(0, TAU))
                far = 0.5 * L * g.uniform(0.62, 1.0, n)
                z = unit(np.array([g.normal(0, 0.10), g.normal(0, 0.10), 1.0]))
                x = unit(np.cross([0.0, 1.0, 0.0], z))
                self.plates.append((np.array([rho * math.cos(a), rho * math.sin(a), 0.006 + self.high * (0.06 + 0.86 * t) + g.uniform(-0.004, 0.004)]), np.stack([x, np.cross(z, x), z]),
                                    np.stack([np.cos(b), np.sin(b)], 1), far, g.uniform(0.0022, 0.0040), L))

    def width(self, a):
        return float(np.interp(a % TAU, np.arange(721) / 720 * TAU, np.append(self.w, self.w[0])))

    def __call__(self, x, y, z):
        """Negative inside the lime."""
        P = np.stack([x, y, z], -1)
        r, a = np.hypot(x, y), np.arctan2(y, x) % TAU
        w = np.interp(a, np.arange(721) / 720 * TAU, np.append(self.w, self.w[0]))
        rag = 0.020 * f_(P * [1, 1, 0.3], 0.06, self.seed + 3, 3) + 0.006 * f_(P, 0.016, self.seed + 4, 2)
        # what has grown together at the steel
        t = np.clip((r - R) / np.maximum(w, 0.02), 0, 1.4)
        top = self.high * np.maximum(1 - t, 0.0) ** 0.8 * (0.80 + 0.5 * f_(P * [1, 1, 0], 0.11, self.seed + 5, 3)) * sm(0.03, 0.07, w)
        d = smax(smax(z - np.maximum(top, 0.0) - 0.003, -(z - 0.004), 0.004), (r - R - 0.90 * w + rag), 0.004)
        for c, M, D, far, th, L in self.plates:
            q = P - c
            k = np.flatnonzero((np.abs(q[:, 0]) < 0.65 * L) & (np.abs(q[:, 1]) < 0.65 * L) & (np.abs(q[:, 2]) < 0.03))
            if not len(k):
                continue
            u = q[k] @ M.T
            e = (u[:, :2] @ D.T - far).max(1) + 0.55 * rag[k]
            d[k] = np.minimum(d[k], smax(np.abs(u[:, 2] + 0.0012 * np.sin(u[:, 0] * 60)) - th * (0.75 + 0.25 * sm(0.0, -0.02, e)), e, 0.0025))
        # crystals under it: blunt teeth a few millimetres long
        c1 = X.G.cells((P * [1, 1, 0.45]).astype(F), 0.0095, self.seed + 6)[0]
        low = sm(0.016, 0.004, z)
        d = d - low * 0.0042 * np.clip(1 - c1 / 0.62, 0, 1) - 0.0007 * f_(P, 0.006, self.seed + 7, 2)
        return smax(d, R - 0.001 - r, 0.002)


def skin(field, lo, hi, step, least=300):
    ax = [np.arange(math.floor(a / step) - 2, math.ceil(b / step) + 3) * step for a, b in zip(lo, hi)]
    g = np.empty([len(a) for a in ax], F)
    m = max(1, 400000 // (len(ax[1]) * len(ax[2])))
    for i in range(0, len(ax[0]), m):
        x, y, z = (q.ravel() for q in np.meshgrid(ax[0][i:i + m], ax[1], ax[2], indexing="ij"))
        g[i:i + m] = np.clip(field(x, y, z), -0.03, 0.03).reshape(g[i:i + m].shape)
    V, T, _ = X.cut(g, ax)
    V, T = X.one_skin(V, T, least)
    return ax, g, V, T


def learn(ax, g, V):
    """Normal, hollow or edge, and how open it lies, as fine as this grid is."""
    h = ax[0][1] - ax[0][0]
    at = lambda a, P: ndi.map_coordinates(a, ((P - [q[0] for q in ax]) / h).T, order=1, mode="nearest")      # noqa: E731
    soft = ndi.gaussian_filter(g, 0.7)
    n = unit(np.stack([at(soft, V + e) - at(soft, V - e) for e in np.eye(3) * 0.8 * h], 1))
    broad = ndi.gaussian_filter(g, 0.012 / h)
    far = ndi.distance_transform_edt(g > 0).astype(F) * h
    shut = sum(k * np.clip(1 - at(far, V + n * d) / d, 0, 1) for d, k in ((0.008, 0.35), (0.022, 0.40)))
    return n, np.clip(0.62 + 28.0 * at(broad - g, V), 0, 1) * np.clip(1.05 - shut, 0.1, 1)


def dressed(V, T, N, deep, z0=0.0):
    r = np.hypot(V[:, 0], V[:, 1])
    rust = sm(0.055, 0.0, r - R + 0.03 * f_(V, 0.05, 771, 3)) * 0.85 + 0.35 * sm(0.25, 0.6, f_(V, 0.09, 772, 3))
    crystal = sm(-0.35, -0.75, N[:, 2]) * sm(0.030, 0.010, V[:, 2] - z0)
    return np.stack([np.clip(deep, 0, 1), np.clip(rust, 0, 1), crystal, np.ones(len(V))], 1)


def rim(k):
    c = Collar(4310 + 17 * k)
    ax, g, V, T = skin(c, (-0.49, -0.49, -0.012), (0.49, 0.49, 0.11), 0.0032, 800)
    V, T = X.thinner(V, T, np.zeros(0, int), 0.16)
    N, deep = learn(ax, g, V)
    r = np.hypot(V[:, 0], V[:, 1])
    low = V[:, 2].min()
    V = V - [0, 0, low]
    print("   collar %s: %.0f to %.0f mm wide, %.0f mm thick, open for %.0f degrees" % ("ABCD"[k], 1000 * np.percentile(c.w[c.w > 0.02], 3), 1000 * (r.max() - R), 1000 * V[:, 2].max(), (c.w < 0.02).mean() * 360), flush=True)
    W.write("Rim_" + "ABCD"[k], [dict(V=V, T=T, N=N, uv=V[:, :2], col=dressed(V, T, N, deep), mat="Lime")])


SIZES = (0.365, 0.31, 0.25, 0.17, 0.105)


def plate(k):
    """A piece of a collar: a sector of it, broken off at the steel."""
    c = Collar(4310 + 17 * (k % 4) + 400 + k)
    L = SIZES[k]
    c.w = np.maximum(c.w, 0.0)
    a0 = int(np.argmax(np.convolve(np.tile(c.w, 2), np.ones(60), "same")[360:1080])) + 360
    a = (a0 % 720) / 720 * TAU
    half = min(0.5 * L / (R + 0.07), 1.2)
    jag = lambda P, s: 0.016 * f_(P, 0.05, 4500 + k + s, 3)      # noqa: E731

    def f(x, y, z):
        P = np.stack([x, y, z], -1)
        d = (np.arctan2(y, x) - a + math.pi) % TAU - math.pi
        r = np.hypot(x, y)
        side = (np.abs(d) - half) * np.maximum(r, 0.05) + jag(P, 1)
        deep = max(0.05, 0.55 * L)
        return smax(smax(c(x, y, z), side, 0.003), smax(r - R - deep + jag(P, 2), -(z - 0.001), 0.002), 0.003)
    b = np.array([[(R - 0.01) * math.cos(a + s * half), (R - 0.01) * math.sin(a + s * half)] for s in np.linspace(-1, 1, 9)] + [[(R + 0.28) * math.cos(a + s * half), (R + 0.28) * math.sin(a + s * half)] for s in np.linspace(-1, 1, 9)])
    step = 0.0032 if L > 0.2 else 0.0022
    ax, gg, V, T = skin(f, (*b.min(0), -0.012), (*b.max(0), 0.11), step, 400)
    n, cc = X.connected(V, T)
    size = np.bincount(cc[T[:, 0]], minlength=n)
    V, T, _ = X.tidy(V, T, cc[T[:, 0]] == size.argmax())
    V, T = X.thinner(V, T, np.zeros(0, int), 1440.0 / len(T))
    N, deep = learn(ax, gg, V)
    col = dressed(V, T, N, deep, V[:, 2].min())
    # turned so that its curved side looks to -x, its middle at the origin
    M = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
    V, N = V @ M.T, N @ M.T
    V = V - (V.min(0) + V.max(0)) / 2
    print("   plate %s: %s mm" % ("ABCDE"[k], (1000 * np.ptp(V, axis=0)).round().tolist()), flush=True)
    W.write("Plate_" + "ABCDE"[k], [dict(V=V, T=T, N=N, uv=V[:, :2], col=col, mat="Lime")])


if __name__ == "__main__":
    which = sys.argv[1:] or ["Rim_" + c for c in "ABCD"] + ["Plate_" + c for c in "ABCDE"]
    for n in which:
        (rim if n.startswith("Rim") else plate)("ABCDE".index(n[-1]))
