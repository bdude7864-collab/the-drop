"""THE DROP - the rock and the falling water of mission 2.8 "Lena's Notes": the round pool into which the river of 2.7 falls, the wall over it with a foothold and a last ledge.

  python3 blender/pool28/td_pool28_rock.py [Rock] [Fall] [Boil]      writes export/pool28; unreal/Python/td_ue_pool28_rock.py brings it into the engine

Metres in the mission's own frame (unreal/Setup/SPEC_M28_LenasNotes.md): x downstream along the wall, y towards it, z up from the river before it falls; the pool stands 11 m lower. The rock is one field
(how far a place is from it, positive in the open), cut and written with the tools of mission 2.7 (blender/river27/td_river27_rock.py), whose material it wears.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_POOL28_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "pool28")))
os.environ["TD_RIVER27_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "river27"), os.path.join(HERE, "..", "under26")]

import numpy as np  # noqa: E402

import td_river27_rock as S  # noqa: E402
from td_river27_rock import H, dish, f_, only, sm, smin, surface_part  # noqa: E402

_write = H.write
H.write = lambda name, parts: _write(name.replace("SM_River27_", "SM_Pool28_"), parts)      # its files have this mission's names
S.OUT = OUT

BOLTS = [(0.3 + 1.5 * i, 0.0, 1.4 + 0.6 * (0.3 + 1.5 * i) / 13.0 + 1.32 + 0.09 * math.sin(5.0 * i)) for i in range(9)]
TAGS = [(-12.4, 2.28, 2.9), (-9.0, 2.28, 3.1), (-5.4, 2.28, 2.8), (-1.5, 2.28, 3.1), (14.15, 2.0, 3.6)]
PINS = [(*b, 0.28) for b in BOLTS] + [(*b, 0.38) for b in TAGS] + [(14.6, 1.80, 3.04, 0.45)]
FINE = (-17.8, 17.0, -1.7, 3.3, -1.3, 7.4)
REST = (-41.0, 18.6, -15.0, 3.8, -14.6, 30.5)


def foot(x):
    return 1.4 + 0.6 * np.clip(x / 13.0, 0, 1)


def pinned(P, k=1.0):
    out = np.zeros(P.shape[:-1])
    for x, y, z, r in PINS:
        out = np.maximum(out, np.exp(-(((P - [x, y, z]) ** 2).sum(-1) / (r * k) ** 2) ** 2))
    return out


def rooms(x, y, z):
    """[(how far from walls and roof, how far from what one stands on)] of the river's bed with the ledge, the pool, the last ledge and the crack."""
    near = 2.30 * (1 - sm(-1.75, 0.45, x)) - 2.75 * sm(-16.3, -17.5, x) + 0.35 * sm(3.5, 7.0, z) * sm(0.0, -2.0, x)      # it swings out to the wall
    roof = 9.6 + 1.4 * np.sin(0.23 * x + 0.6) - 0.0042 * np.abs(y + 4.6) ** 3 - z
    river = np.minimum(np.minimum(near - y, y + 11.6 + 1.1 * np.sin(0.31 * x)), np.minimum(np.minimum(roof, 0.75 - x), x + 40.0))
    edge = -0.20 - 1.00 * S.within(x, -2.5, -0.75, 0.75)              # a nose of the ledge over the water: from there one sees along the wall
    bed = z - (-1.55 + 2.95 * sm(edge - 0.42, edge, y))

    ft = foot(x)
    wall = -0.35 * sm(ft + 0.012, ft - 0.045, z) * sm(ft - 1.05, ft - 0.38, z) * sm(-0.6, 0.0, x) * sm(13.9, 13.2, x)      # what his boots stand on
    wall = wall + 0.34 * sm(ft - 0.55, ft - 1.7, z) + 0.75 * sm(-1.5, -7.0, z) - 0.55 * sm(-9.5, -11.5, z)               # washed out below it
    last = sm(12.75, 13.1, x)
    wall = np.where(z < ft - 0.02, wall * (1 - last) + last * (-0.20 + 0.42 * sm(1.4, 0.2, z) + 0.75 * sm(-1.5, -7.0, z)), wall)
    wall = wall + 0.9 * sm(9.0, 15.0, z) - 2.6 * sm(17.0, 28.0, z)
    small = 1.0 - 0.55 * sm(15.0, 29.0, z) + 0.07 * sm(-2.0, -8.0, z)
    q = (np.abs((x - 7.9) / (8.6 * small)) ** 3.2 + np.abs((y + 5.2) / (7.8 * small)) ** 3.2) ** (1 / 3.2)
    pool = np.minimum(np.minimum(wall - y, (1 - q) * 7.4), 29.0 - z)
    deep = z + 13.7

    u, w_ = (x - 14.56) * 0.94 + (y - 1.85) * 0.34, (y - 1.85) * 0.94 - (x - 14.56) * 0.34      # a boulder that lies there, level on top: the book goes on it
    P = np.stack([x, y, z], -1).reshape(-1, 3)
    wide = 1.0 + 0.30 * np.clip(3.04 - z, 0, 1.1) + (0.22 * f_(P, 0.62, 841, 3) + 0.06 * f_(P, 0.21, 842, 2)).reshape(np.shape(x))
    box = np.maximum((((np.abs(u) / 0.47) ** 2.6 + (np.abs(w_) / 0.44) ** 2.6) ** (1 / 2.6) - wide) * 0.45, z - 3.04)
    back = 2.32 * sm(12.35, 13.75, x) * sm(17.2, 15.9, x) - 0.30
    end = np.minimum(np.minimum(back + 0.10 * sm(4.4, 6.0, z) - y, y + 0.9), np.minimum(6.7 - 0.28 * (x - 14.7) ** 2 - z, np.minimum(x - 12.0, 17.2 - x)))
    step = np.minimum(np.where(y > -0.24, z - 2.0, 9.0), box)
    slit = np.minimum(np.minimum(0.165 * (1 + 0.22 * np.sin(2.3 * z)) - np.abs(x - 15.2 - 0.05 * np.sin(1.7 * z)), 2.85 - 0.06 * z - y), np.minimum(np.minimum(y - 1.5, z - 2.66), 8.6 - z))
    return [(river, bed), (pool, deep), (end, step), (slit, np.full(np.shape(x), 9.0))]


def field(x, y, z, fine=None):
    r = rooms(x, y, z)
    v = np.max([np.minimum(a, b) for a, b in r], axis=0)
    if fine is None:
        return v
    q = np.abs(v) < 1.5
    P = np.stack([x[q], y[q], z[q]], -1).astype(float)
    X, Y, Z = P.T
    pin = pinned(P)
    warp = P + 0.32 * np.stack([f_(P, 1.5, 803, 2), f_(P, 1.5, 804, 2), f_(P, 1.5, 805, 2)], -1)
    n = 0.42 * f_(P, 6.5, 801, 3) + 0.15 * f_(P, 2.1, 802, 3) + 0.16 * dish(warp, 1.25, 806, (0.62, 1.0, 1.0)) - 0.05
    high = sm(5.0, 9.0, Z) + sm(0.4, -1.5, Z)                         # flutes where the water comes and came down
    u = (X + 0.7 * Y) / 0.95 + 1.1 * f_(P * [1, 1, 0.12], 2.6, 807, 3)
    n = n + np.clip(high, 0, 1) * 0.26 * (np.abs(np.sin(math.pi * u)) - 0.55) * sm(-0.3, 0.2, f_(P * [1, 1, 0.3], 6.0, 808, 2))
    a = fine[q] if np.ndim(fine) else np.full(len(P), float(fine))
    m = a * (0.075 * dish(warp, 0.46, 809, (0.62, 1.0, 1.0)) - 0.028 + 0.022 * f_(P, 0.38, 810, 3) + 0.008 * f_(P, 0.13, 811, 2))
    ft = foot(X)
    way = S.within(X, -0.3, 13.3, 0.5) * sm(1.0, 0.6, np.abs(Y)) * S.within(Z, ft - 0.45, ft + 2.5, 0.5)      # where his hands and his boots are
    n = n + (np.clip(0.55 * n, -0.06, 0.20) - n) * way
    room = S.within(X, 12.9, 16.5, 0.4) * S.within(Y, -0.4, 2.2, 0.3) * S.within(Z, 1.9, 5.2, 0.6)
    n = n + (np.clip(0.6 * n, -0.08, 0.16) - n) * room
    ledge = sm(-0.1, -0.7, X) * S.within(Y, -0.3, 2.5, 0.3) * S.within(Z, 1.2, 4.6, 0.8)
    n = n + (np.clip(0.75 * n, -0.10, 0.20) - n) * ledge
    n = (n + m) * (1 - pin)
    even = 0.030 * f_(P * [1, 1, 0], 0.9, 813, 3) + 0.012 * f_(P * [1, 1, 0], 0.25, 814, 2)
    k = (1 - pinned(P, 1.8)) * (1 - way) * (1 - room) * (1 - 0.6 * ledge)
    B = P + k[:, None] * np.stack([0.50 * f_(P, 3.4, 821, 3) + 0.14 * f_(P, 1.0, 822, 2), 0.45 * f_(P, 3.1, 823, 3) + 0.13 * f_(P, 1.0, 824, 2), 0.35 * f_(P, 3.4, 825, 3) * sm(2.4, 4.0, np.abs(Z - 1.4))], -1)
    out = None
    for i, (w, f) in enumerate(rooms(*B.T)):
        tread = sm(0.55, 0.15, np.abs(Z - np.where(X > 6, 2.0, 1.4))) * (Y > -0.5) * (i in (0, 2))
        b = np.minimum(w + (np.clip(0.3 * n, -0.02, 0.05) if i == 3 else n), f + 0.55 * n * (1 - tread) + even * tread) if i == 3 else smin(w + n, f + 0.55 * n * (1 - tread) + even * tread, 0.10 if i == 2 else 0.18)
        out = b if out is None else np.maximum(out, b)
    v[q] = out
    return v


def looks(V, T):
    x, y, z = V.T
    up = S.normals(V, T)[:, 2]
    m, k = f_(V, 1.9, 831, 3), f_(V, 0.45, 832, 3)
    level = sm(0.55, 0.88, up)
    clay = level * np.clip(0.55 + 0.7 * m, 0, 1) * sm(3.4, 2.2, z) * sm(-2.5, -0.5, z)
    run = sm(0.12, 0.5, f_(V * [1, 1, 0.10], 0.75, 833, 4)) * sm(0.6, 0.2, up)
    spray = sm(6.5, 0.5, z) * np.exp(-np.clip(x - 0.4, 0, 99) / 5.0) * sm(-1.5, 0.5, x)      # it never dries where the river goes over
    spray = np.maximum(spray, sm(0.6, -2.5, z) * (x > -0.4))
    return dict(kind=np.where(z < -11.6, 1 + 3 * sm(0.3, 0.7, up), 1.0), clay=np.clip(clay + 0.12 * k * clay, 0, 1), wet=np.clip(np.maximum(run, spray), 0, 1), dark=0.30 * np.maximum(spray, 0) ** 2)


def piece_of(d, keep):
    """Some of a part's triangles, with the normals that they had in the whole: no seam where two pieces meet."""
    used, inv = np.unique(d["T"][keep], return_inverse=True)
    return dict(d, V=d["V"][used], T=inv.reshape(-1, 3), N=d["N"][keep], uv=[u[keep] for u in d["uv"]], col=d["col"][used])


def rock():
    fa = S.fade(FINE)
    V, T = S.cut(FINE, 0.08, lambda x, y, z: field(x, y, z, fa(x, y, z)))
    print("fine: %d triangles" % len(T), flush=True)
    c, whole = V[T].mean(1)[:, 0], surface_part(V, T, **looks(V, T))
    for name, keep, walk in (("Ledge", c < -0.15, 14000), ("Wall", (c >= -0.15) & (c < 13.0), 16000), ("LastLedge", c >= 13.0, 14000)):
        S.write(name, [piece_of(whole, keep)], walk)
    V, T = S.cut(REST, 0.24, lambda x, y, z: field(x, y, z, 0.0))
    V, T = S.tucked(V, T, [FINE])
    print("rest: %d triangles" % len(T), flush=True)
    S.write("Pool", [surface_part(V, T, **looks(V, T))], 22000)


def fall():
    """The river as it goes over: three curtains one behind the other. Each strand leaves at its own speed; the farther it has come, the more holes there are."""
    parts = []
    for k, (out, v0, holes) in enumerate(((0.30, 1.35, 0.95), (0.42, 1.75, 0.60), (0.62, 2.25, 0.32))):
        ys, ts = np.linspace(-11.2, -0.75, 150), np.linspace(0.0, 1.0, 110) ** 0.8 * 1.52
        Y, Q = np.meshgrid(ys, ts, indexing="ij")
        P = np.stack([Y.ravel(), Q.ravel() * 0.35, np.full(Y.size, 3.0 * k)], -1)
        v = v0 * (1 + 0.22 * f_(P * [1, 0, 1], 1.3, 841 + k, 3) + 0.10 * f_(P * [1, 0, 1], 0.35, 851 + k, 2)).reshape(Y.shape)
        X = out + v * Q + 0.10 * Q * f_(P, 0.35, 861 + k, 3).reshape(Y.shape)
        Z = 0.03 - 0.02 * k - 4.9 * Q ** 2
        Y2 = Y + 0.16 * Q * f_(P * [1, 1, 1], 0.6, 871 + k, 3).reshape(Y.shape)
        V = np.stack([X, Y2, Z], -1).reshape(-1, 3)
        i = np.arange(149 * 110).reshape(149, 110)[:, :-1].ravel()
        T = np.concatenate([np.stack([i, i + 110, i + 111], 1), np.stack([i, i + 111, i + 1], 1)])
        m = f_(P * [1, 0.25, 1], 0.55, 881 + k, 3).reshape(-1)
        t = Q.ravel() / 1.52
        T = T[(m - (holes - 0.95 * t ** 0.7))[T].mean(1) < 0]
        parts.append(surface_part(*only(V, T, np.ones(len(T), bool)), smooth=180.0, mat="Water"))
    S.write("Fall", parts)


def boil():
    """The pool's face: it heaves where the river comes down and runs out in rings."""
    r, a = np.linspace(0, 9.6, 90), np.linspace(0, 2 * math.pi, 181)[:-1]
    A, B = np.meshgrid(r, a, indexing="ij")
    X, Y = A * np.cos(B), A * np.sin(B)
    P = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], -1)
    away = np.abs(X + 5.4)                                            # from the line where it comes down (x 2.5 in the mission's frame)
    Z = 0.20 * np.exp(-(away / 1.5) ** 2) * (1 + f_(P, 0.8, 891, 3).reshape(X.shape)) + 0.05 * np.sin(2.4 * away) * np.exp(-away / 5.0) + 0.05 * f_(P, 0.7, 892, 3).reshape(X.shape) * np.exp(-away / 6.0)
    V = np.stack([X + 7.9, Y - 5.6, Z], -1).reshape(-1, 3)
    n = 180
    i, j = np.meshgrid(np.arange(89), np.arange(n), indexing="ij")
    a_, b_, c_, d_ = i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n
    T = np.concatenate([np.stack([a_, b_, c_], -1).reshape(-1, 3), np.stack([a_, c_, d_], -1).reshape(-1, 3)])
    S.write("Boil", [surface_part(V, T, smooth=180.0, mat="Water")])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    what = [a for a in sys.argv[1:] if not a.startswith("-")] or ["Rock", "Fall", "Boil"]
    for w in what:
        {"Rock": rock, "Fall": fall, "Boil": boil}[w]()
