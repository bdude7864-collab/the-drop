"""THE DROP - the rock of mission 3.4 "The Cathedral": the window at the end of the passage, the pillar with the last bolt, the wall that runs away under it, the room with its columns, the white floor.

  python3 blender/cathedral34/td_cathedral34_rock.py Window Pillar Wall Room Floor       writes export/cathedral34; unreal/Python/td_ue_cathedral34_rock.py brings it into the engine

Metres in the mission's own frame (unreal/Setup/SPEC_M34_TheCathedral.md): x out into the room, y along its wall, z up; the origin is the middle of the window's sill, the floor lies at -140. All of
it is one field (how far a place is from the rock, positive in the open). The helpers come from blender/river27/td_river27_rock.py.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_CATHEDRAL34_OUT", os.path.normpath(os.path.join(HERE, "..", "..", "export", "cathedral34")))
os.environ["TD_RIVER27_OUT"] = OUT
sys.path[:0] = [os.path.join(HERE, "..", "river27")]

import numpy as np  # noqa: E402

import td_river27_rock as Q  # noqa: E402
from td_river27_rock import F, H, W, cut, dish, f_, inside, normals, only, rng, sm, smax, smin, tucked, unit  # noqa: E402

os.makedirs(OUT, exist_ok=True)
FLOOR, TOP = -140.0, 96.0
# places on the rock where something sits: nothing uneven there. x, y, z, how far round it
PINS = [(-0.55, -1.49, 1.30, 0.30), (-0.50, 1.49, 1.38, 0.30), (-1.60, 1.47, 1.45, 0.22), (-0.35, 1.10, -14.0, 0.40)]
COLUMNS = ((118.0, 34.0, 13.0), (78.0, -52.0, 10.0), (168.0, -22.0, 17.0), (205.0, 58.0, 12.0), (52.0, 74.0, 9.0), (240.0, -66.0, 15.0))
CAMP = (8.0, 4.0)


def pinned(P, k=1.0):
    out = np.zeros(len(P))
    for x, y, z, r in PINS:
        out = np.maximum(out, np.exp(-(((P - [x, y, z]) ** 2).sum(-1) / (r * k) ** 2) ** 2))
    return out


def beds(P, thick=3.4, seed=341):
    """Limestone lies in beds: each a little further out or in than the next, with a soft seam between them. -0.5 to 0.5."""
    z = P[:, 2] + 1.3 * f_(P * [1, 1, 0], 60.0, seed, 2) + 0.05 * P[:, 1] + 0.35 * f_(P, 9.0, seed + 1, 2)
    k = np.floor(z / thick)
    t = z / thick - k
    g = np.modf(np.abs(np.sin(k * 127.1 + seed) * 43758.55))[0]
    seam = np.exp(-(np.minimum(t, 1 - t) / 0.07) ** 2)
    return (g - 0.5) * 0.9 - 0.35 * seam


def back(z):
    """How far behind the sill the wall stands at this height."""
    return np.interp(z, [-141, -120, -90, -60, -36, -24, -17.6, -16.2, -14.6, -13.0, -11.4, -8.0, -5.0, -3.2, -2.0, -0.6, 2.4, 6.0, 20.0, 60.0, 100.0],
                     [-31.0, -26.5, -19.0, -11.0, -6.4, -4.6, -3.1, -1.5, -0.62, -0.62, -1.15, -2.6, -2.5, -2.05, -0.75, -0.06, 0.00, 0.35, 0.6, 3.0, 16.0])


def near_wall(x, y, z):
    """The wall round the window; the pillar is a nose of it that is left standing at y 1.1."""
    b = back(z)
    nose = np.exp(-(np.abs(y - 1.1) / 1.5) ** 3) * sm(-20.5, -16.0, z) * sm(-7.0, -11.5, z)
    b = b - 2.4 * sm(-22.0, -17.0, z) * sm(-6.0, -11.0, z) * (1 - nose)
    return x - b


def room(x, y, z):
    """The room without its near wall: an uneven oval, widest a third of the way up."""
    k = 1 - 0.10 * ((z + 60.0) / 100.0) ** 2 - 0.35 * sm(40.0, 104.0, z) ** 2
    a = np.arctan2(y, x - 130.0)
    r = 1 + (0.060 * np.sin(3 * a + 0.7) + 0.045 * np.sin(5 * a + 2.1) + 0.03 * np.sin(8 * a)) * sm(math.pi, 2.3, np.abs(a)) + 0.22 * sm(2.5, 3.0, np.abs(a))      # behind the window's wall it is not wanted
    e = np.sqrt(((x - 130.0) / 166.0) ** 2 + (y / 108.0) ** 2) / (k * r)
    return (1 - e) * 108.0


def passage(x, y, z):
    """The last of Lena's passage: three metres wide, as high as a man with his arm up, its floor trodden by nobody."""
    mid = 0.30 * np.sin(0.55 * (x + 0.6)) * sm(-1.6, -4.0, x)
    half = 1.50 + 0.22 * np.sin(1.3 * x + 0.4) * sm(-1.4, -2.6, x) - 0.35 * sm(-6.4, -8.4, x)
    high = 2.35 + 0.30 * np.sin(0.9 * x + 1.0) * sm(-1.0, -2.4, x) - 0.5 * sm(-6.0, -8.6, x)
    side = half - np.abs(y - mid) - 0.42 * sm(1.3, 2.6, z) ** 2
    roof = high - z - 0.16 * (y - mid) ** 2
    return np.minimum(np.minimum(smin(side, roof, 0.55), 8.6 + x), 3.0 - x)


def tread(x, y):
    """The passage's floor and its sill, which a lot of water has worn round."""
    return 0.02 * np.sin(2.1 * x + y) - 0.30 * sm(-0.35, 0.30, x) ** 2 + 0.10 * sm(1.05, 1.6, np.abs(y))


def field(x, y, z, fine=0.0, coarse=1.0):
    wall, oval, hole = near_wall(x, y, z), room(x, y, z), passage(x, y, z)
    v = np.maximum(smin(wall, oval, 6.0), hole)
    q = np.abs(v) < 9.0
    P = np.stack([x[q], y[q], z[q]], -1).astype(float)
    X, Y, Z = P.T
    calm = np.maximum(1 - np.clip(np.sqrt((X * 0.7) ** 2 + (Y - 0.4) ** 2 + ((Z + 6.0) * 0.55) ** 2) / 26.0, 0, 1), 0) ** 0.7      # near the rope the big forms are small
    big = (1 - calm) * (5.0 * f_(P, 46.0, 351, 3) + 2.0 * f_(P, 15.0, 352, 3) + 2.4 * dish(P, 24.0, 353, (1, 1, 0.55)) - 1.0)
    mid = (0.45 + 0.55 * (1 - calm)) * (1.1 * beds(P) + 0.55 * f_(P, 5.2, 354, 3))
    warp = P + 0.35 * np.stack([f_(P, 1.6, 355, 2), f_(P, 1.6, 356, 2), f_(P, 1.6, 357, 2)], -1)
    small = 0.16 * f_(P, 2.2, 358, 3) + 0.15 * dish(warp, 1.35, 359, (0.8, 1.0, 1.0)) - 0.05
    fq = fine[q] if np.ndim(fine) else fine
    if np.any(fq):
        small = small + fq * (0.075 * dish(warp, 0.50, 360) - 0.03 + 0.022 * f_(P, 0.40, 361, 3) + 0.008 * f_(P, 0.13, 362, 2))
    pins = pinned(P)
    # under the sill he pushes off from it: nothing sticks out further than a hand there
    rope = sm(3.4, 1.8, np.abs(Y - 0.9)) * sm(-24.0, -20.0, Z) * sm(2.6, 1.6, Z)
    n = big + mid + small
    n = n + (np.clip(0.55 * n, -0.12, 0.40) - n) * rope
    n = n * (1 - pins)
    gw = smin(near_wall(X, Y, Z), room(X, Y, Z), 6.0) + n * coarse
    inner = np.clip(0.55 * mid + 1.3 * small, -0.16, 0.34) * (1 - pins)
    floor = Z - tread(X, Y) + 0.030 * f_(P * [1, 1, 0], 0.9, 363, 3) + 0.012 * f_(P * [1, 1, 0], 0.22, 364, 2)
    hq = smin(passage(X, Y, Z) + inner, floor, 0.12)
    v[q] = smax(gw, hq, 0.30)
    return v


def flats(P):
    """How white: gypsum lies on what is level, like snow, thickest on the floor."""
    return np.zeros(len(P))


def looks(V, T, fresh=0.0):
    z = V[:, 2]
    up = normals(V, T)[:, 2]
    run = sm(0.18, 0.55, f_(V * [1, 1, 0.08], 2.6, 371, 4)) * sm(0.6, 0.2, up)
    return dict(kind=np.ones(len(V)), clay=np.zeros(len(V)), wet=run * sm(-138.0, -120.0, z))


def write(name, parts, walk=0):
    H.OUT = OUT
    H.write("SM_Cathedral34_" + name, parts)
    n = sum(len(p["T"]) for p in parts)
    print("%s: %d triangles" % (name, n), flush=True)
    if os.environ.get("TD_CATHEDRAL34_KEEP"):
        o = np.cumsum([0] + [len(p["V"]) for p in parts])
        np.savez(os.path.join(os.environ["TD_CATHEDRAL34_KEEP"], "c34_%s.npz" % name), V=np.concatenate([p["V"] for p in parts]) * [0.001, -0.001, 0.001], T=np.concatenate([p["T"][:, ::-1] + k for p, k in zip(parts, o)]))
    if not walk:
        return
    V, T = Q.skin(np.concatenate([p["V"] for p in parts]) / 1000.0, np.concatenate([p["T"] + k for p, k in zip(parts, np.cumsum([0] + [len(p["V"]) for p in parts]))]))
    v, t = (V, T) if walk <= 1 else Q.near_enough(V, T, walk)
    z = np.zeros((len(t), 3, 2))
    H.write("SM_Cathedral34_%s_Walk" % name, [dict(V=v * 1000.0, T=t, N=H.corner(v * 1000.0, t, 30.0), uv=[z, z + [1.0, 0.0], z], col=np.tile([0.6, 0, 0, 0], (len(v), 1)), mat="Rock")])


WINDOW = (-8.9, 2.0, -4.6, 5.4, -3.4, 6.2)
PILLAR = (-6.6, 2.0, -4.6, 6.4, -23.0, -3.4)
WALL = (-46.0, 14.0, -62.0, 64.0, -141.5, 70.0)
ROOM = (-46.0, 312.0, -124.0, 124.0, -141.5, 102.0)


def fade(box):
    return lambda x, y, z: sm(0.05, 0.75, inside(np.stack([x, y, z], -1), box))


def window():
    b = fade(WINDOW)
    V, T = cut(WINDOW, 0.070, lambda x, y, z: field(x, y, z, b(x, y, z)))
    c = V[T].mean(1)
    V, T = only(V, T, c[:, 0] < 1.9)
    write("Window", [Q.surface_part(V, T, **looks(V, T))], 5)


def pillar():
    b = fade(PILLAR)
    V, T = cut(PILLAR, 0.095, lambda x, y, z: field(x, y, z, b(x, y, z)))
    write("Pillar", [Q.surface_part(V, T, **looks(V, T))], 5)


def wall():
    V, T = cut(WALL, 0.75, lambda x, y, z: field(x, y, z))
    c = V[T].mean(1)
    # what of the passage it holds belongs to the window
    V, T = only(V, T, ~((c[:, 0] < -0.9) & (np.abs(c[:, 1]) < 2.6) & (c[:, 2] > -0.8) & (c[:, 2] < 3.6)))
    V, T = tucked(V, T, [WINDOW, PILLAR], 0.30, 0.9)
    write("Wall", [Q.surface_part(V, T, **looks(V, T))])


def column(k):
    cx, cy, wide = COLUMNS[k]
    s = 380 + 10 * k

    def f(x, y, z):
        P = np.stack([x.ravel(), y.ravel(), z.ravel()], -1).astype(float)
        t = (P[:, 2] - FLOOR) / (TOP - FLOOR)
        lean = np.stack([6.0 * f_(P * [0, 0, 1], 90.0, s, 2), 6.0 * f_(P * [0, 0, 1], 90.0, s + 1, 2)], -1)
        r = 0.5 * wide * (0.62 + 1.1 * np.abs(t - 0.42) ** 1.7 * 2.0 + 0.9 * np.exp(-t / 0.035) + 0.9 * np.exp(-(1 - t) / 0.06))
        d = np.hypot(P[:, 0] - cx - lean[:, 0], P[:, 1] - cy - lean[:, 1])
        a = np.arctan2(P[:, 1] - cy, P[:, 0] - cx)
        flute = 0.10 * wide * (np.abs(np.sin(4.5 * a + 1.8 * f_(P * [1, 1, 0.12], 14.0, s + 2, 2))) - 0.5)
        n = flute + 0.9 * beds(P, 4.2, s + 3) + 0.16 * wide * f_(P, 11.0, s + 4, 3) + 0.7 * f_(P, 3.5, s + 5, 3) + 0.9 * dish(P, 6.5, s + 6, (1, 1, 0.5)) - 0.4
        return (d - r + n).reshape(x.shape)
    h = 1.7 * wide + 8
    return cut((cx - h, cx + h, cy - h, cy + h, FLOOR - 2, TOP + 4), 0.85, f)


def the_room():
    V, T = cut(ROOM, 1.7, lambda x, y, z: field(x, y, z))
    c = V[T].mean(1)
    V, T = only(V, T, ~((c[:, 0] < 9.0) & (c[:, 1] > -58.0) & (c[:, 1] < 60.0) & (c[:, 2] < 66.0)))
    parts = [Q.surface_part(V, T, **looks(V, T))]
    for k in range(len(COLUMNS)):
        v, t = column(k)
        parts.append(Q.surface_part(v, t, **looks(v, t)))
    write("Room", parts)


def ground(x, y):
    """How high the floor lies: heaps at the foot of the walls, long low waves of gypsum, a hard crust in plates where he walks."""
    P = np.stack([x, y, np.zeros(len(x))], -1)
    d = np.minimum(near_wall(x, y, np.full(len(x), FLOOR + 1.0)), room(x, y, np.full(len(x), FLOOR + 1.0)))
    heap = np.clip(1 - d / 26.0, 0, 1) ** 1.6 * (9.0 + 9.0 * f_(P, 24.0, 401, 3))
    calm = np.exp(-(((x - CAMP[0]) / 15.0) ** 2 + ((y - CAMP[1]) / 13.0) ** 2) ** 2)
    wave = 0.9 * f_(P, 30.0, 402, 3) + 0.30 * f_(P, 7.0, 403, 3)
    low = 0.05 * f_(P, 2.6, 404, 3) + 0.035 * np.abs(f_(P, 0.9, 405, 3))
    plates = 0.028 * (dish(P, 0.62, 406) - 0.4) * sm(-0.1, 0.25, f_(P, 4.0, 407, 2))
    trod = np.exp(-(((x - CAMP[0] - 0.6) / 4.6) ** 2 + ((y - CAMP[1] - 0.6) / 4.2) ** 2) ** 3)          # where the camp stands they have trodden it flat
    return FLOOR + (1 - calm) * (wave + heap) + low * (1 - 0.85 * trod) + plates * (1 - 0.7 * trod)


def sheet(xs, ys, keep=None):
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    V = np.stack([X.ravel(), Y.ravel(), ground(X.ravel(), Y.ravel())], -1)
    i = np.arange(X.size).reshape(X.shape)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return only(V, T, keep(V[T].mean(1))) if keep is not None else (V, T)


def in_the_way(x, y, r):
    """Between the camp and the rib of mission 3.5 people walk, and at its foot they stand and pull."""
    a = math.radians(57.86)
    dx, dy = x - 47.21, y - 66.38
    u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    return -66.0 < u < 3.0 and abs(v) < r + 1.4 or math.hypot(u + 2.0, v) < r + 6.0


def blocks():
    """What fell from a ceiling that nobody has seen: slabs that broke along their beds, half sunk in white."""
    g = rng(410)
    out = []
    for k in range(420):
        side = g.uniform() < 0.55
        if side:
            a = g.uniform(0, 2 * math.pi)
            x, y = 130.0 + 150.0 * math.cos(a) * g.uniform(0.80, 1.02), 96.0 * math.sin(a) * g.uniform(0.80, 1.02)
        else:
            x, y = g.uniform(-20, 280), g.uniform(-90, 90)
        s = 0.5 + 6.5 * g.uniform() ** 3.2 + (1.2 if side else 0.0)
        far = math.hypot(x - CAMP[0], y - CAMP[1])
        if far < 13 + 1.5 * s or min(near_wall(np.array([x]), np.array([y]), np.array([FLOOR + 1.0]))[0], room(np.array([x]), np.array([y]), np.array([FLOOR + 1.0]))[0]) < 1.0:
            continue
        r = np.array([s * g.uniform(0.7, 1.3), s * g.uniform(0.5, 0.9), s * g.uniform(0.25, 0.5)])
        A = Q.rot((0, 0, 1), g.uniform(0, 360)) @ Q.rot((1, 0, 0), g.uniform(-16, 16)) @ Q.rot((0, 1, 0), g.uniform(-16, 16))
        c = np.array([x, y, ground(np.array([x]), np.array([y]))[0] + r[2] * g.uniform(0.05, 0.6)])
        cuts = [(unit(g.normal(size=3)), g.uniform(0.70, 0.92)) for _ in range(5)]
        if in_the_way(x, y, float(max(r[0], r[1]))):
            continue
        near = far < 60

        def f(X, Y, Z):
            P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1).astype(float)
            q = P * r
            v = ((np.abs(P) ** 9).sum(-1) ** (1 / 9) - 1) * r.min()
            for m, h in cuts:
                v = smax(v, (q @ m) - h * float(np.sqrt((r ** 2 * m ** 2).sum())), 0.04 * s)
            w = q + [37.0 * k, 0, 0]
            return (v + 0.10 * s * f_(w, 0.9 * s, 411, 3) + 0.03 * s * f_(w, 0.25 * s, 412, 2)).reshape(X.shape)
        st = 0.12 if near else 0.28
        V, T = cut((-1.35, 1.35, -1.35, 1.35, -1.35, 1.35), st, f)
        out.append(((V * r) @ A.T + c, T))
    o = np.cumsum([0] + [len(v) for v, _ in out])
    print("   %d blocks" % len(out), flush=True)
    return np.concatenate([v for v, _ in out]), np.concatenate([t + k for (_, t), k in zip(out, o)])


def floor():
    x0, x1, y0, y1 = CAMP[0] - 26.0, CAMP[0] + 30.0, CAMP[1] - 24.0, CAMP[1] + 24.0
    fine = sheet(np.arange(x0, x1 + 0.01, 0.13), np.arange(y0, y1 + 0.01, 0.13))
    far = sheet(np.arange(-48.0, 314.0, 1.5), np.arange(-126.0, 126.1, 1.5), lambda c: ~((c[:, 0] > x0 + 1.5) & (c[:, 0] < x1 - 1.5) & (c[:, 1] > y0 + 1.5) & (c[:, 1] < y1 - 1.5)))
    far[0][:, 2] -= 0.10
    write("Floor", [Q.surface_part(*fine, **looks(*fine)), Q.surface_part(*far, **looks(*far))], 6)
    b = blocks()
    write("Blocks", [Q.surface_part(*b, **looks(*b))])


JOBS = {"Window": window, "Pillar": pillar, "Wall": wall, "Room": the_room, "Floor": floor}

if __name__ == "__main__":
    import time
    for name in sys.argv[1:] or JOBS:
        t0 = time.time()
        JOBS[name]()
        print("%s took %.0f s" % (name, time.time() - t0), flush=True)
