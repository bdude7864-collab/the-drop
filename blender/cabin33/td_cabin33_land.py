"""THE DROP - the land of mission 3.3 "Finding Lena": the bank with its path, the river's bed, the other bank, reeds and frozen grass, and where every one of them stands.

  python3 blender/cabin33/td_cabin33_land.py Bank Reeds Plan       writes export/cabin33; unreal/Python/td_ue_cabin33_land.py brings it into the engine

Metres in the mission's own frame (unreal/Setup/SPEC_M33_FindingLena.md): x east, y north, z up, the land at 1.30, the river at 0.35. Where the game puts something (path, cabin, ditch, slate) the
land is level within a few centimetres. The colours say what lies where: red hollow or edge, green wet, blue trodden, alpha how much frost has stayed.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_CABIN33_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "cabin33")))
os.environ["TD_RIVER27_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "river27")]

import numpy as np  # noqa: E402

import td_river27_rock as Q  # noqa: E402
from td_river27_rock import H, W, dish, f_, only, rng, sm  # noqa: E402

os.makedirs(OUT, exist_ok=True)
LAND, WATER, SOLE, MIDDLE = 1.30, 0.35, 1.095, 16.0
PATH = [np.array(p) for p in ([(-46.0, -33.6), (-40.0, -31.0), (-29.0, -24.6), (-17.0, -16.6), (-7.0, -10.7), (-1.4, -9.7), (0.3, -8.6)], [(-1.4, -9.7), (4.0, -11.4), (9.0, -14.0), (12.2, -18.2), (14.6, -18.4), (14.75, -13.0), (14.7, -6.4)],
                              [(3.2, -5.0), (5.0, -2.2), (5.0, 0.0)], [(12.2, -18.2), (8.6, -16.8)])]


def on_path(x, y):
    """How far from the middle of the nearest path (m)."""
    best = np.full(np.shape(x), 99.0)
    for line in PATH:
        for a, b in zip(line[:-1], line[1:]):
            t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) ** 2).sum(), 0, 1)
            best = np.minimum(best, np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]))
    return best


def shore(x):
    """Where the land breaks off into the river."""
    P = np.stack([x, 0 * x, 0 * x], -1)
    return -0.55 + 1.5 * f_(P, 17.0, 501, 3) * sm(3.0, 9.0, np.abs(x - 5.0)) * sm(2.0, 7.0, np.abs(x - MIDDLE)) + 0.35 * f_(P, 2.2, 502, 2)


def built(x, y):
    """1 where something stands on the land or somebody walks: there it is level."""
    k = sm(2.6, 1.3, on_path(x, y))
    for x0, x1, y0, y1, soft in ((-4.2, 4.2, -9.2, -2.0, 1.2), (12.8, 18.6, -21.6, -3.0, 1.5), (-49.0, -42.5, -37.0, -31.5, 2.0), (7.6, 9.6, -17.8, -15.8, 1.0), (-9.6, -3.4, -8.8, -7.2, 0.8)):
        k = np.maximum(k, sm(x0 - soft, x0, x) * sm(x1 + soft, x1, x) * sm(y0 - soft, y0, y) * sm(y1 + soft, y1, y))
    return k


def height(x, y):
    P = np.stack([x, y, 0 * x], -1)
    level = built(x, y)
    d = on_path(x, y)
    hill = 0.42 * f_(P, 26.0, 503, 3) + 0.16 * f_(P, 6.0, 504, 3) + 0.9 * sm(-40.0, -95.0, y) + 1.1 * sm(-30.0, -60.0, x) * sm(-20.0, -40.0, y) * (1 - level)
    tus = 0.13 * np.clip(dish(P, 0.85, 505), 0, 1) ** 1.6 * sm(-0.25, 0.2, f_(P, 7.0, 506, 2)) + 0.05 * f_(P, 1.1, 507, 3)      # tussocks stand side by side with water in between
    z = LAND + (1 - level) * (hill + tus) + 0.020 * f_(P, 1.4, 508, 3) + 0.008 * f_(P, 0.33, 509, 2)
    z = z - 0.055 * np.exp(-(d / 0.42) ** 2) * (0.6 + 0.8 * np.clip(f_(P, 2.6, 510, 2) + 0.3, 0, 1)) * sm(3.0, 5.0, np.abs(x + 1.4) + np.abs(y + 9.7) * 0)      # trodden deeper
    # the outfall's wall holds an embankment back
    z = z + 1.72 * sm(-21.0, -21.5, y) * sm(-34.0, -25.0, y) * np.exp(-((x - MIDDLE) / 4.6) ** 4)
    # the river
    e = y - shore(x)
    P3 = np.stack([x, y, 0 * x], -1)
    edge = e + 0.30 * f_(P3, 0.9, 511, 3) * (1 - 0.7 * level)
    bank = z + (0.30 - z) * sm(-0.32, 0.34, edge) * 0.62 + (-0.35 - 0.30) * sm(0.0, 2.6, e) - 1.1 * sm(2.0, 9.0, e)
    north = 34.6 + 1.8 * f_(P * [1, 0, 0], 19.0, 512, 3)
    far = 1.55 + 0.5 * f_(P, 24.0, 513, 3) + 0.22 * f_(P, 5.0, 514, 3) + 1.4 * sm(45.0, 90.0, y)
    k = sm(-4.5, 1.2, y - north) * 0.55 + 0.45 * sm(-0.4, 0.5, y - north)
    z = np.where(y > 17.0, bank + (far - bank) * k, bank)
    # the ditch in its concrete, and the notch it has washed through the bank
    ditch = (np.abs(x - MIDDLE) < 0.56) & (y > -20.85) & (y < -3.85)
    z = np.where(ditch, SOLE - 0.42, z)
    q = np.exp(-((x - MIDDLE) / (0.50 + 0.10 * np.clip(y + 3.8, 0, 6))) ** 4) * sm(-3.95, -3.70, y) * sm(4.0, 1.0, y)
    run = SOLE - 0.03 + (0.10 - SOLE) * sm(-3.6, 0.6, y) + 0.04 * f_(P, 0.5, 515, 3)
    return z + (np.minimum(run, z) - z) * q


def looks(x, y, z):
    P = np.stack([x, y, 0 * x], -1)
    d = on_path(x, y)
    trod = np.exp(-(d / 0.55) ** 2) * (0.75 + 0.5 * f_(P, 1.3, 520, 2)) + 0.65 * sm(1.0, 0.0, np.hypot((x - 0.0) / 1.6, (y + 8.4) / 1.2)) + 0.75 * sm(1.0, 0.2, np.hypot((x - 14.6) / 1.5, (y + 18.6) / 1.4))
    trod = np.clip(trod, 0, 1)
    wet = sm(0.95, 0.55, z) + 0.8 * np.exp(-(np.abs(x - MIDDLE) - 0.6).clip(0) / 0.35) * sm(-21.0, -20.0, y) * sm(0.0, -3.0, y)
    hollow = np.clip(0.6 + 2.6 * (z - LAND - 0.15 * f_(P, 6.0, 504, 3)), 0, 1)
    frost = np.clip(0.72 + 0.45 * f_(P, 5.0, 521, 3) - 0.55 * trod - 0.9 * wet, 0, 1)
    under = sm(-3.6, -2.4, x) * sm(3.6, 2.4, x) * sm(-7.6, -6.6, y) * sm(-2.4, -3.4, y)      # under the cabin it is dry and dark
    return dict(cav=hollow * (1 - 0.6 * under), wet=np.clip(wet, 0, 1), mud=np.maximum(trod, under), soot=frost * (1 - under))


def sheet(xs, ys, keep=None):
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    x, y = X.ravel(), Y.ravel()
    V = np.stack([x, y, height(x, y)], -1)
    i = np.arange(X.size).reshape(X.shape)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return only(V, T, keep(V[T].mean(1))) if keep is not None else (V, T)


def part(V, T):
    return W.part(V, T, mat="Ground", smooth=70.0, kind=np.ones(len(V)), **looks(*V.T))


def write(name, parts, walk=0):
    H.OUT = OUT
    H.write("SM_Cabin33_" + name, parts)
    if os.environ.get("TD_CABIN33_KEEP"):
        o = np.cumsum([0] + [len(p["V"]) for p in parts])
        np.savez(os.path.join(os.environ["TD_CABIN33_KEEP"], "b33_%s.npz" % name), V=np.concatenate([p["V"] for p in parts]) * [0.001, -0.001, 0.001], T=np.concatenate([p["T"][:, ::-1] + k for p, k in zip(parts, o)]), C=np.concatenate([p["col"] for p in parts]))
    if not walk:
        return
    V, T = Q.skin(np.concatenate([p["V"] for p in parts]) / 1000.0, np.concatenate([p["T"] + k for p, k in zip(parts, np.cumsum([0] + [len(p["V"]) for p in parts]))]))
    v, t = Q.near_enough(V, T, walk)
    z = np.zeros((len(t), 3, 2))
    H.write("SM_Cabin33_%s_Walk" % name, [dict(V=v * 1000.0, T=t, N=H.corner(v * 1000.0, t, 30.0), uv=[z, z + [1.0, 0.0], z], col=np.tile([0.6, 0, 0, 0], (len(v), 1)), mat="Ground")])


NEAR = (-52.0, 36.0, -42.0, 4.0)


def bank():
    lines = lambda a, b, s, more: np.unique(np.round(np.concatenate([np.arange(a, b + 0.5 * s, s), more]), 3))      # noqa: E731
    xs, ys = lines(NEAR[0], NEAR[1], 0.17, [15.43, 15.52, 16.48, 16.57]), lines(NEAR[2], NEAR[3], 0.17, [-20.90, -20.80, -3.90, -3.80])
    xs, ys = xs[np.append(True, np.diff(xs) > 0.03)], ys[np.append(True, np.diff(ys) > 0.03)]
    fine = sheet(xs, ys)
    far = sheet(np.arange(-150.0, 150.1, 1.25), np.arange(-120.0, 110.1, 1.25), lambda c: ~((c[:, 0] > NEAR[0] + 1.3) & (c[:, 0] < NEAR[1] - 1.3) & (c[:, 1] > NEAR[2] + 1.3) & (c[:, 1] < NEAR[3] - 1.3)))
    far[0][:, 2] -= 0.07
    write("Bank", [part(*fine), part(*far)], 5)


# ------------------------------------------------------------------ what grows
def strip(points, widths, side, colour):
    """A blade: points along its middle, half widths, which way it is broad."""
    n = len(points)
    s = np.asarray(side, float)[None] * np.asarray(widths)[:, None]
    V = np.concatenate([points - s, points + s])
    T = np.concatenate([[[i, i + n, i + n + 1], [i, i + n + 1, i + 1]] for i in range(n - 1)])
    return V, T, np.concatenate([colour, colour])


def tube(points, radii, colour, k=3):
    n = len(points)
    d = np.gradient(points, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    a = np.cross(d, [0.31, 0.95, 0.05])
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(d, a)
    V = np.concatenate([points + radii[:, None] * (math.cos(2 * math.pi * j / k) * a + math.sin(2 * math.pi * j / k) * b) for j in range(k)])
    T = np.concatenate([[[i + n * j, i + n * ((j + 1) % k), i + 1 + n * ((j + 1) % k)], [i + n * j, i + 1 + n * ((j + 1) % k), i + 1 + n * j]] for j in range(k) for i in range(n - 1)])
    return V, T, np.tile(colour, (k, 1))


def joined(items):
    o = np.cumsum([0] + [len(v) for v, _, _ in items])
    return np.concatenate([v for v, _, _ in items]), np.concatenate([t + k for (_, t, _), k in zip(items, o)]), np.concatenate([c for _, _, c in items])


def reed(seed, stems=46, wide=0.42, tall=(1.5, 2.35)):
    """Reeds in January: bleached stems, most leaves gone or hanging to one side, the plumes full of hoar frost, some broken over."""
    g = rng(seed)
    out = []
    lee = np.array([math.cos(0.7), math.sin(0.7), 0.0])                # the side the autumn's wind has left them on
    for _ in range(stems):
        p = np.append(g.normal(size=2) * wide * 0.55, -0.06)
        h = g.uniform(*tall) * (1 - 0.25 * min(np.hypot(p[0], p[1]) / wide, 1))
        lean = lee * g.normal(0.10, 0.07) + np.append(g.normal(size=2) * 0.07, 0)
        hue = g.uniform()
        broken = g.uniform() < 0.17
        t = np.linspace(0, 1, 7)
        line = p + np.stack([lean[0] * h * t ** 1.8, lean[1] * h * t ** 1.8, h * t], -1)
        if broken:
            k = g.integers(3, 6)
            a = g.uniform(0, 2 * math.pi)
            far = np.array([math.cos(a), math.sin(a), g.uniform(-0.9, 0.1)])
            for i in range(k, 7):
                line[i] = line[k - 1] + far / np.linalg.norm(far) * h * (t[i] - t[k - 1])
        c = lambda u, kind, fr: np.stack([u, np.full(len(u), hue), np.full(len(u), kind), fr], -1)      # noqa: E731
        out.append(tube(line, np.linspace(0.0030, 0.0014, 7) * g.uniform(0.8, 1.25), c(t, 0.25, 0.25 + 0.5 * t)))
        for _ in range(g.integers(1, 5)):                              # leaves
            i = g.uniform(0.25, 0.9)
            q = np.array([np.interp(i, t, line[:, m]) for m in range(3)])
            a = math.atan2(lee[1], lee[0]) + g.normal(0, 0.7)
            out_ = np.array([math.cos(a), math.sin(a), 0.0])
            L = g.uniform(0.18, 0.42)
            u = np.linspace(0, 1, 6)
            drop = g.uniform(0.5, 1.7)
            pts = q + out_ * (L * (u - 0.25 * drop * u ** 2))[:, None] + np.array([0, 0, 1.0]) * (L * (0.75 * u - drop * u ** 2))[:, None]
            out.append(strip(pts, 0.0072 * np.sin(np.pi * np.clip(0.12 + 0.88 * u, 0, 1)) ** 0.8 * g.uniform(0.6, 1.2) + 0.0004, np.cross(out_, [0, 0, 1.0]) + g.normal(size=3) * 0.35, c(np.full(6, i) + 0.1 * u, 0.55, 0.45 + 0.5 * u)))
        if g.uniform() < 0.72 and not (broken and g.uniform() < 0.5):   # the plume: many short hairs that hang to the lee
            top, d = line[-1], line[-1] - line[-2]
            d /= np.linalg.norm(d)
            L = g.uniform(0.13, 0.24)
            bend = lee * g.uniform(0.25, 0.7)
            for j in range(26):
                u = g.uniform()
                q = top + d * L * u + bend * L * u ** 2 * 0.8
                a = lee * g.uniform(0.2, 1.0) + g.normal(size=3) * 0.42 + d * 0.55
                a /= np.linalg.norm(a)
                l_ = g.uniform(0.022, 0.060) * (1.15 - 0.75 * u)
                w = np.cross(a, g.normal(size=3))
                w /= np.linalg.norm(w)
                s = np.linspace(0, 1, 3)
                out.append(strip(q + a * (l_ * s)[:, None] - np.array([0, 0, 1.0]) * (0.35 * l_ * s ** 2)[:, None], np.array([0.0012, 0.0032, 0.0005]), w, c(np.full(3, 1.0), 1.0, 0.65 + 0.35 * s)))
    return joined(out)


def tuft(seed, blades=130, long_=(0.20, 0.52), wide=0.10):
    """A tussock: last year's grass, bent outward all round, its tips white."""
    g = rng(seed)
    out = []
    for _ in range(blades):
        a, r = g.uniform(0, 2 * math.pi), wide * math.sqrt(g.uniform())
        p = np.array([r * math.cos(a), r * math.sin(a), -0.03])
        b = a + g.normal(0, 0.5)
        o = np.array([math.cos(b), math.sin(b), 0.0])
        L, up, sag = g.uniform(*long_), g.uniform(0.55, 1.0), g.uniform(0.35, 1.25)
        u = np.linspace(0, 1, 5)
        pts = p + o * (L * (0.25 + 0.55 * (1 - up)) * u + L * 0.35 * u ** 2)[:, None] + np.array([0, 0, 1.0]) * (L * (up * u - 0.55 * sag * u ** 2.2))[:, None]
        hue = g.uniform()
        out.append(strip(pts, np.array([0.0019, 0.0021, 0.0018, 0.0012, 0.0002]) * g.uniform(0.8, 1.5), np.cross(o, [0, 0, 1.0]), np.stack([u, np.full(5, hue), np.zeros(5), 0.20 + 0.75 * u], -1)))
    return joined(out)


def sward(seed, blades=330, half=0.36):
    g = rng(seed)
    out = []
    for _ in range(blades):
        p = np.array([*(np.clip(g.normal(size=2) * 0.45, -1, 1) * half), -0.015])
        b = g.uniform(0, 2 * math.pi)
        o = np.array([math.cos(b), math.sin(b), 0.0])
        L = g.uniform(0.05, 0.17)
        u = np.linspace(0, 1, 4)
        pts = p + o * (L * 0.75 * u ** 1.4)[:, None] + np.array([0, 0, 1.0]) * (L * (0.85 * u - 0.5 * g.uniform(0.2, 1.1) * u ** 2))[:, None]
        out.append(strip(pts, np.array([0.0016, 0.0018, 0.0012, 0.0002]) * g.uniform(0.8, 1.4), np.cross(o, [0, 0, 1.0]), np.stack([u, np.full(4, g.uniform()), np.full(4, 0.05), 0.25 + 0.7 * u], -1)))
    return joined(out)


def grown(name, V, T, C):
    B = V * [1000.0, -1000.0, 1000.0]
    T2 = T[:, ::-1]
    n = Q.normals(B, T2)
    # a blade takes the light like the clump it stands in, not like a sheet of paper
    c = V - [0, 0, 0.0]
    dome = np.stack([c[:, 0], -c[:, 1], np.full(len(V), 0.35)], -1)
    dome /= np.linalg.norm(dome, axis=1, keepdims=True)
    n = n * 0.55 * np.sign((n * dome).sum(1, keepdims=True) + 1e-9) + dome * 0.6
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    H.OUT = OUT
    uv = np.stack([C[:, 0], C[:, 1]], -1)[T2]
    H.write("SM_Cabin33_" + name, [dict(V=B, T=T2, N=n[T2], uv=[uv], col=C, mat="Blade")])
    if os.environ.get("TD_CABIN33_KEEP"):
        np.savez(os.path.join(os.environ["TD_CABIN33_KEEP"], "b33_%s.npz" % name), V=V, T=T, C=C)


def reeds():
    for i in range(4):
        grown("Reed_" + "ABCD"[i], *reed(530 + i, stems=(48, 40, 56, 18)[i], wide=(0.42, 0.36, 0.52, 0.30)[i], tall=((1.5, 2.35), (1.3, 2.1), (1.7, 2.5), (0.9, 1.8))[i]))
    for i in range(3):
        grown("Tuft_" + "ABC"[i], *tuft(540 + i, blades=(150, 110, 190)[i], long_=((0.20, 0.50), (0.14, 0.36), (0.28, 0.66))[i], wide=(0.10, 0.07, 0.14)[i]))
    for i in range(2):
        grown("Sward_" + "AB"[i], *sward(550 + i))


def plan():
    """Where everything grows: a list for the level script, places in metres."""
    g = rng(560)
    clear = lambda x, y: (np.abs(x - MIDDLE) < 0.75) & (y > -21.3) | (np.abs(x) < 3.3) & (y > -7.5) & (y < -2.6) | (np.abs(x) < 0.9) & (y > -8.6) & (y < -6.9) | (np.abs(x - 5.0) < 0.85) & (y > -2.5) | (x < -43.0) & (x > -48.6) & (y > -36.8) & (y < -31.6)      # noqa: E731
    seen = lambda x, y: (np.hypot(x - 14.9, y + 13.0) < 1.6)      # noqa: E731
    out = {}

    def lay(names, n, box, chance, scale, deep=0.0):
        x, y = g.uniform(box[0], box[1], n), g.uniform(box[2], box[3], n)
        keep = (g.uniform(size=n) < chance(x, y)) & ~clear(x, y)
        x, y = x[keep], y[keep]
        z = height(x, y) - deep
        k = g.integers(0, len(names), len(x))
        s, a = g.uniform(*scale, len(x)), g.uniform(0, 360, len(x))
        for i, name in enumerate(names):
            out.setdefault(name, []).extend([round(float(v), 3) for v in q] for q in np.stack([x, y, z, a, s], -1)[k == i])
    noise = lambda x, y, cell, seed: f_(np.stack([x, y, 0 * x], -1), cell, seed, 3)      # noqa: E731
    off = lambda x, y, a, b: sm(a, b, on_path(x, y))      # noqa: E731
    e = lambda x, y: y - shore(x)      # noqa: E731
    ditch = lambda x, y: sm(1.0, 2.0, np.abs(x - MIDDLE)) + (y < -21.6)      # noqa: E731
    home = lambda x, y: sm(0.6, 3.2, np.maximum(np.abs(x) - 3.0, np.maximum(-9.4 - y, 0)))      # noqa: E731
    # the belt along the water, thick, with gaps where one sees through; and beds of it inland where it is wet
    belt = lambda x, y: sm(-7.5, -2.2, e(x, y)) * sm(1.5, 0.3, e(x, y)) * sm(-0.30, 0.10, noise(x, y, 9.0, 561)) * off(x, y, 0.8, 1.5) * sm(1.4, 2.6, np.abs(x - 5.0)) * sm(2.0, 4.0, np.abs(x - MIDDLE)) * (1 - 0.92 * sm(-5.2, -4.2, x) * sm(5.6, 4.6, x))      # noqa: E731
    wet = lambda x, y: sm(0.05, 0.28, noise(x, y, 13.0, 562)) * off(x, y, 1.0, 1.9) * home(x, y) * sm(2.4, 5.0, np.abs(x - MIDDLE)) * sm(3.4, 5.4, np.hypot(x - 9.0, (y + 15.5) * 0.8))      # noqa: E731
    lay(("Reed_A", "Reed_B", "Reed_C"), 5200, (-70.0, 60.0, -9.0, 1.5), belt, (0.85, 1.25))
    lay(("Reed_A", "Reed_B", "Reed_C", "Reed_D"), 7600, (-62.0, 46.0, -46.0, -8.0), lambda x, y: 0.62 * wet(x, y), (0.75, 1.15))
    lay(("Reed_D",), 1500, (-52.0, 36.0, -42.0, 0.0), lambda x, y: 0.35 * off(x, y, 0.7, 1.3) * home(x, y) * ditch(x, y), (0.7, 1.1))
    lay(("Reed_A", "Reed_C"), 3600, (-80.0, 80.0, 33.0, 42.0), lambda x, y: sm(-1.5, 0.5, y - 34.5) * sm(7.0, 2.0, y - 34.5) * sm(-0.2, 0.15, noise(x, y, 11.0, 563)), (0.9, 1.4))
    lay(("Tuft_A", "Tuft_B", "Tuft_C"), 15000, (-52.0, 36.0, -42.0, 0.2), lambda x, y: 0.55 * sm(-0.35, 0.15, noise(x, y, 5.0, 564)) * off(x, y, 0.45, 1.0) * sm(0.4, -0.5, e(x, y)) * (0.25 + 0.75 * home(x, y)) * (0.3 + 0.7 * ditch(x, y)), (0.7, 1.35))
    lay(("Sward_A", "Sward_B"), 26000, (-50.0, 34.0, -40.0, 0.0), lambda x, y: 0.75 * off(x, y, 0.25, 0.75) * sm(0.2, -0.6, e(x, y)) * sm(26.0, 12.0, on_path(x, y)), (0.8, 1.4))
    lay(("Tuft_C", "Tuft_A"), 5000, (-90.0, 80.0, -70.0, -30.0), lambda x, y: 0.5 * ((y < -42.0) | (x < -52.0) | (x > 36.0)), (1.0, 1.7))
    n = {k: len(v) for k, v in out.items()}
    with open(os.path.join(OUT, "plan33.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("plan:", n, sum(n.values()), flush=True)


JOBS = {"Bank": bank, "Reeds": reeds, "Plan": plan}

if __name__ == "__main__":
    import time
    for name in sys.argv[1:] or JOBS:
        t0 = time.time()
        JOBS[name]()
        print("%s took %.0f s" % (name, time.time() - t0), flush=True)
