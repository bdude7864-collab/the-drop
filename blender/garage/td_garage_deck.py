"""THE DROP - the car park in Keel Street: its concrete and its bars. python3 blender/garage/td_garage_deck.py [names] writes export/garage/SM_Garage_*.fbx.

Decks A to D, the flap of deck D that hangs before the opening, nine columns (06 hangs in the air, 07 to 14 stand), parapets, two bracing walls, the stairs, the ramp.
"""
import math
import sys

import numpy as np

import td_garage_kit as K
from td_garage_kit import F, Part, box, chamfer, deck_solid, edge_x, export, fbm, join, march, plate, sag, sm, smax, smin, soft_normals, tear, thin, tube, turn, unit

rng = np.random.default_rng
SEED = {"C": 11, "D": 23, "B": 37}


def lin(a, b, step):
    return np.linspace(a, b, int(round(abs(b - a) / step)) + 1)


def colour(V, solid=None, wet=None, chip=None):
    """R: how far inside the cast shape a point lies (a break); G: rain; B: worn."""
    c = np.zeros((len(V), 4))
    if solid is not None:
        c[:, 0] = sm(0.004, 0.012, -solid(V.astype(F)))
    if wet is not None:
        c[:, 1] = np.clip(wet(V), 0, 1)
    if chip is not None:
        c[:, 2] = np.clip(chip(V), 0, 1)
    return c


# ------------------------------------------------------------------ the decks
def rain_on(deck):
    """Where the rain gets to: past the edge of what is above, and a hand's breadth in at the open sides."""
    def f(V):
        x, y = V[:, 0], V[:, 1]
        above = {"C": "D", "B": "C", "D": None}[deck]
        out = np.ones(len(V)) if above is None else sm(-1.5, 0.5, x - edge_x(above, y))
        return np.maximum(out, sm(7.2, 8.1, np.abs(y)) * 0.8)
    return f


def deck(d, fine=0.016, faces=(70000, 130000)):
    s = SEED[d]
    reach = max(x for _, x in K.EDGE[d]) + 0.75
    a = -3.0

    def broken(P):
        return np.maximum(deck_solid(P), tear(P, d, s))
    # the whole part: along the ribs nothing changes, so the steps are long there
    y = np.unique(np.concatenate([lin(-8.24, -6.8, 0.03), lin(-6.8, 6.8, 0.40), lin(6.8, 8.24, 0.03)]))
    V1, T1 = march(deck_solid, lin(-31.28, a, 0.025), y, lin(-0.74, 0.04, 0.025))
    V1, T1 = thin(V1, T1, faces[0])
    V2, T2 = march(broken, lin(a, reach, fine), lin(-8.24, 8.24, fine), lin(-0.74, 0.03, fine))
    V2, T2 = thin(V2, T2, faces[1])
    out = []
    for V, T, f in ((V1, T1, None), (V2, T2, deck_solid)):
        if K.outward(V, T) < 0:
            T = T[:, ::-1]
        # how wet it gets stands on the points: the floor needs enough of them
        V, T = K.split_long(V, T, lambda v, t: (v[t][:, :, 2].min(1) > -0.03) & (np.abs(v[t][:, :, 2].mean(1)) < 0.02), 0.45)
        c = colour(V, f, rain_on(d))
        if f is None:                                                # the ribs are 15 m long without a point between: there the damp is painted on the ceiling's sheet
            c[(V[:, 2] < -0.02) & (np.abs(V[:, 1]) < 8.15), 1] = 0.0
        c[:, 3] = sm(-0.24, -0.50, V[:, 2])                          # A: 0 in the hollows, 1 on the ribs' undersides
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        up = unit(n)[:, 2]
        z = V[T][:, :, 2].mean(1)
        br = c[T][:, :, 0].mean(1) > 0.5
        slot = np.where(br, "Broken", np.where((up > 0.8) & (z > -0.03), "Floor", np.where(np.abs(V[T][:, :, 1].mean(1)) > 8.17, "Wall", "Ceiling")))
        p = Part(V, T, slot, c)
        p.V = sag(p.V, d)
        out.append(p)
    return join(out)


# ------------------------------------------------------------------ bars
def bend(p, d, length, down, seed, stiff=0.12, wob=0.05, step=0.035, sagz=0.0):
    """A bar that comes out of the concrete at p along d and is combed downwards by what fell: after `stiff` metres it turns until it points `down` degrees below level."""
    r = rng(seed)
    n = max(4, int(length / step))
    d = unit(np.asarray(d, float))
    side = unit(np.cross(d, [0, 0, 1.0]))
    out, q = [np.asarray(p, float)], np.asarray(p, float)
    a0 = math.degrees(math.asin(-d[2]))
    yaw, ph = r.normal(0, wob * 2), r.uniform(0, 6)
    kink = [(r.uniform(0.3, 1.0) * length, r.normal(0, 16), r.normal(0, 14)) for _ in range(r.integers(1, 3) if length > 0.35 else 0)]
    hd = unit(np.array([d[0], d[1], 0]) + 1e-9)
    for i in range(1, n + 1):
        s = i * length / n
        a = a0 + (down - a0) * sm(0.3 * stiff, stiff + 0.12, s) + sagz * s
        w = yaw * 40 * s + 3 * math.sin(s * 7 + ph) * min(1, s * 3)
        for ks, da, dw in kink:
            t = sm(ks - 0.03, ks + 0.03, s)
            a, w = a + da * t, w + dw * t
        a, w = math.radians(a), math.radians(w)
        v = hd * math.cos(a) * math.cos(w) + side * math.sin(w) * 0.8 + np.array([0, 0, -1.0]) * math.sin(a)
        q = q + unit(v) * length / n
        out.append(q)
    return np.array(out)


_LUMPS = {}


def lump(seed, size, flat=0.7):
    """A piece of what broke: a few flat sides, some of them cast ones, the rest rough. Every seed is made once, at a metre, and scaled."""
    fine = 90 if size < 0.035 else 260 if size < 0.10 else 1100
    k = seed % 14
    if (k, fine) not in _LUMPS:
        r = rng(4000 + k)
        N = unit(r.normal(0, 1, (11, 3)))
        D = r.uniform(0.26, 0.46, 11)
        cast_ = r.random(11) < 0.22

        def planes(P):
            return (P @ N.T.astype(F) - D.astype(F))

        def solid(P):
            q = planes(P)
            rough = 0.030 * K.facets(P, 0.20, k + 60) + 0.020 * fbm(P, 0.30, k + 61, 4) + 0.012 * K.facets(P, 0.07, k + 62)
            return np.maximum((q - np.where(cast_, 0.0, 1.0)[None, :] * rough[:, None]).max(1), box(P, (-.5, -.5, -.5), (.5, .5, .5)))
        V, T = march(solid, lin(-0.55, 0.55, 0.026), lin(-0.55, 0.55, 0.026), lin(-0.55, 0.55, 0.026))
        V, T = thin(V, T, fine)
        m = V[T].mean(1).astype(F)
        i = planes(m).argmax(1)
        _LUMPS[k, fine] = (V, T, np.where(cast_[i], "Wall", "Broken").astype(object))
    V, T, slot = _LUMPS[k, fine]
    r = rng(seed)
    S = np.array([1.0, r.uniform(0.7, 1.0), r.uniform(0.5, 0.9) * flat / 0.7]) * size
    M = turn("z", r.uniform(0, 360)) @ turn("x", r.uniform(-25, 25)) @ turn("y", r.uniform(-25, 25))
    V2 = V * S @ M.T
    c = np.zeros((len(V2), 4))
    c[:, 0], c[:, 1] = 1.0, 0.7
    return Part(V2, T, slot, c, angle=34.0)


def rubble():
    """What came to rest: crumbs and lumps between the rope and the edge of deck C, more on deck B below, dust-sized bits under the chipped columns."""
    out = []
    r = rng(88)

    def lay(x, y, size, deck_, z=0.0):
        p = lump(int(r.integers(1 << 30)), size, r.uniform(0.45, 0.8))
        q = sag(np.array([[x, y, 0.0]]), deck_)[0]
        out.append(p.moved(at=(x, y, q[2] + z - p.V[:, 2].min() - 0.012 * min(1.0, size / 0.2))))
    for _ in range(150):                                             # deck C: small ones, close to the edge
        y = r.uniform(-7.3, 7.4)
        e = float(edge_x("C", y))
        x = e - abs(r.normal(0, 0.42)) - 0.10
        lay(x, y, float(np.clip(r.lognormal(-3.35, 0.65), 0.012, 0.24)), "C")
    for y in (-6.6, -3.1, 1.7, 3.3, 4.9, 6.1):
        lay(float(edge_x("C", y)) - r.uniform(0.25, 0.55), y + r.normal(0, 0.2), r.uniform(0.20, 0.42), "C")
    for _ in range(120):
        y = r.uniform(-7.3, 7.4)
        x = float(edge_x("B", y)) - abs(r.normal(0, 0.9)) - 0.15
        lay(x, y, float(np.clip(r.lognormal(-2.2, 0.75), 0.03, 0.75)), "B", -K.STOREY)
    for cx, cy in ((-6.0, 7.40), (-6.0, -7.40), (-13.5, -7.40), (-21.0, 7.40), (-13.5, 7.40), (-28.5, -7.40)):
        for _ in range(16):
            lay(cx + r.normal(0, 0.22), cy - math.copysign(abs(r.normal(0.03, 0.10)), cy), r.uniform(0.008, 0.032), "C")
    return join(out)


def hanging(a, b, slack, n=26, seed=0):
    """A bar that still holds at both ends."""
    t = np.linspace(0, 1, n)[:, None]
    P = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
    P[:, 2] -= slack * (4 * t * (1 - t))[:, 0] ** 0.8
    P[1:-1] += rng(seed).normal(0, 0.006, (n - 2, 3))
    return P


def bars(d):
    """What the concrete left behind: the mesh of the slab combed downwards, the ribs' long bars sagging along the break, the beams' thick ones."""
    s, r = SEED[d] * 100, rng(SEED[d])
    out = []
    r3 = rng(SEED[d] + 500)

    def put(P, rad, n=7):
        P = sag(P, d)
        out.append(tube(P, rad, n, "Bar"))
        if rad > 0.009 and len(P) > 16 and r3.random() < 0.24:       # a lump that did not let go of its bar
            out.append(lump(int(r3.integers(1 << 30)), r3.uniform(0.09, 0.26)).moved(at=P[int(r3.uniform(0.55, 0.95) * (len(P) - 1))]))
        elif rad < 0.006 and len(P) > 14 and r3.random() < 0.10:
            out.append(lump(int(r3.integers(1 << 30)), r3.uniform(0.05, 0.12)).moved(at=P[-1]))
    # the mesh in the slab: 8 mm every 20 cm; a third of it went with the slab. Cross bars still hold some of them together
    ys = np.arange(-7.3, 7.31, 0.2)
    path = {}
    for i, y in enumerate(ys):
        x = edge_x(d, y)
        if r.random() < 0.22:
            continue
        L = float(np.clip(r.lognormal(-0.75, 0.55), 0.12, 1.25))
        P = bend((x - 0.35, y + r.normal(0, 0.01), -0.05), (1, r.normal(0, 0.06), 0), L + 0.4, r.uniform(35, 98), s + i, stiff=0.40 + r.uniform(0, 0.10))
        path[i] = P
        put(P, 0.0042, 6)
    for i in path:
        if i + 1 in path:
            for at in np.arange(0.45, min(len(path[i]), len(path[i + 1])) * 0.035, 0.2):
                if r.random() < 0.55:
                    k = int(at / 0.035)
                    if k < len(path[i]) and k < len(path[i + 1]):
                        a, b = path[i][k], path[i + 1][k]
                        if np.linalg.norm(a - b) < 0.34:
                            e = (b - a) * 0.12
                            put(np.array([a - e, a * 0.6 + b * 0.4, b + e * r.uniform(0.5, 3.0)]) + [0, 0, 0.008], 0.0036, 6)
    # the ribs: where one breaks off its bars go on along the break, sagging; between two stumps they hang like washing lines
    yy = np.linspace(-7.45, 7.45, 600)
    X = edge_x(d, yy)
    for k in range(-5, 7):
        xk = 0.6 * k - 0.3
        inside = X > xk + 0.05
        if inside.all() or xk > X.max() + 0.65:
            continue
        runs, on = [], None
        for y, i in zip(yy, inside):
            if i and on is None:
                on = y
            if not i and on is not None:
                runs.append((on, y))
                on = None
        if on is not None:
            runs.append((on, 7.45))
        ends = [(a, -1) for a, b in runs if a > -7.4] + [(b, 1) for a, b in runs if b < 7.4]
        if not runs:
            ends = [(-7.5, 1), (7.5, -1)]
        for y, sg in ends:
            near = [q for q, o in ends if o == -sg and 0 < (q - y) * sg < 3.2]
            for j, dy in enumerate((-0.035, 0.035)):
                a = (xk + dy, y - 0.25 * sg, -0.555)
                if near and sg > 0 and r.random() < 0.7:
                    put(hanging(a, (xk + dy, near[0] + 0.25, -0.555), r.uniform(0.15, 0.55) * (near[0] - y) * 0.5 + 0.05, seed=s + k * 7 + j), 0.0115, 9)
                elif r.random() < 0.88:
                    put(bend(a, (0, sg, 0), r.uniform(0.6, 2.5), r.uniform(12, 70), s + 300 + k * 9 + j + (sg > 0) * 40, stiff=0.42, sagz=9), 0.0115, 9)
            if r.random() < 0.6:
                put(bend((xk, y - 0.25 * sg, -0.06), (0, sg, 0), r.uniform(0.5, 1.4), r.uniform(30, 85), s + 500 + k * 3 + (sg > 0), stiff=0.36, sagz=6), 0.006, 6)
    # the beams along the sides: four thick bars below, three above, and links that have slid along them
    for sg in (-1, 1):
        x = edge_x(d, sg * 7.8)
        for j, (y, z, rad) in enumerate([(7.52, -0.65, .0155), (7.71, -0.65, .0155), (7.93, -0.65, .0155), (8.13, -0.65, .0155), (7.54, -0.05, .0125), (7.82, -0.05, .0125), (8.12, -0.05, .0125)]):
            L = r.uniform(0.7, 1.9)
            P = bend((x - 0.55, sg * y, z), (1, 0, 0), L + 0.6, r.uniform(8, 60), s + 700 + j + (sg > 0) * 20, stiff=0.75, sagz=5)
            put(P, rad, 10)
            if j == 1:
                for q in r.uniform(0.3, 0.95, 4):
                    c = P[int(q * (len(P) - 1))] + [0, sg * 0.11, 0.24]
                    w, h, tl = 0.31, 0.30, r.uniform(-25, 25)
                    ring = np.array([[0, -w, -h], [0, w, -h], [0, w, h], [0, -w, h], [0, -w, -h]]) @ turn("y", tl).T @ turn("z", r.uniform(-14, 14)).T
                    ring = np.concatenate([np.linspace(a, b, 5)[:-1] for a, b in zip(ring[:-1], ring[1:])] + [ring[-1:]])
                    put(ring + c, 0.005, 6)
    return join(out)


# ------------------------------------------------------------------ the piece of deck D that is folded down
FLAP = dict(at=(-0.66, 4.02, STOREY_TOP := K.STOREY - 0.17), long=3.05, half=2.42, fall=77.0)


def flap_frame():
    """x runs from the hinge to the free end; the ribs' side looks back at whoever stands on deck C."""
    return turn("z", 4.0) @ turn("x", -4.5) @ turn("y", FLAP["fall"])


def flap():
    L, W, s = FLAP["long"], FLAP["half"], 51

    def solid(P):
        return smax(np.maximum(P[:, 2], K.RIB - P[:, 2]), -K.hollow(P[:, 0] + 0.02, P[:, 2]), 0.010)

    def cut(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        top = sm(-0.13, -0.09, z)
        A, B = np.column_stack([y, z * 0.6, y * 0 + 7]), np.column_stack([x, z * 0.6, x * 0 + 9])
        ex = 0.16 * fbm(A, 1.3, s, 4) + 0.17 * K.facets(A, 0.42, s + 5) + top * 0.10 * K.facets(np.column_stack([y, y * 0, y * 0 + 3]), 0.22, s + 1)
        ey = 0.14 * fbm(B, 1.1, s + 2, 4) + 0.19 * K.facets(B, 0.46, s + 6) + top * 0.10 * K.facets(np.column_stack([x, x * 0, x * 0 + 3]), 0.22, s + 8)
        side = np.where(y > 0, y - W - ey, -y - W - ey * 0.8 + 0.25 * sm(1.0, 3.0, x))
        e = np.maximum(np.maximum(x - L - ex, 0.10 - x + ex * 0.3), side)
        return (e - 0.04 * fbm(P, 0.4, s + 3, 4, 0.5) - 0.045 * K.facets(P, 0.16, s + 4) - 0.018 * K.facets(P, 0.055, s + 7)) / 1.5
    V, T = march(lambda P: np.maximum(solid(P), cut(P)), lin(-0.35, L + 0.6, 0.016), lin(-W - 0.6, W + 0.6, 0.016), lin(-0.63, 0.03, 0.016))
    V, T = thin(V, T, 90000)
    c = colour(V, solid, lambda q: np.ones(len(q)) * 0.9)
    c[:, 3] = sm(-0.24, -0.50, V[:, 2])
    n = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))[:, 2]
    slot = np.where(c[T][:, :, 0].mean(1) > 0.5, "Broken", np.where((n > 0.8) & (V[T][:, :, 2].mean(1) > -0.03), "Floor2", "Ceiling"))
    # it was a piece of the deck above: its marks go on where that deck ends
    u = V + [FLAP["at"][0], FLAP["at"][1], 0]
    p = Part(V, T, slot, c, uv1=K.deck_uv(u, T))
    M = flap_frame()
    out = [p.moved(M, FLAP["at"])]
    r = rng(77)
    # the bars it hangs on: out of deck D's edge, round, and down into the flap
    for i, y in enumerate(np.arange(-2.3, 2.31, 0.2)):
        if r.random() < 0.12:
            continue
        a = np.array([FLAP["at"][0] - 0.30, FLAP["at"][1] + y, K.STOREY - 0.05 - 0.10])
        q = M @ np.array([0.45, y, -0.05]) + FLAP["at"]
        b = M @ np.array([0.02, y, -0.02]) + FLAP["at"] + [0.05, 0, 0.05]
        t = np.linspace(0, 1, 16)[:, None]
        m = a + [0.33, 0, 0.01]
        P = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * m + 3 * (1 - t) * t ** 2 * b + t ** 3 * q
        out.append(tube(P, 0.0065 if i % 3 else 0.010, 7, "Bar"))
    # and what sticks out of it below and beside
    for i in range(17):
        y = r.uniform(-W + 0.1, W - 0.1)
        P = bend((L - 0.35, y, -0.05), (1, r.normal(0, 0.1), 0), r.uniform(0.45, 1.1), r.uniform(-20, 40), 900 + i, stiff=0.4)
        out.append(tube(P @ M.T + FLAP["at"], 0.0042, 6, "Bar"))
    for k in range(6):
        x = 0.6 * k + 0.28
        for sg in (-1, 1):
            for dx in (-0.035, 0.035):
                if r.random() < 0.75 and x < L:
                    P = bend((x + dx, sg * (W - 0.3), -0.555), (0, sg, 0), r.uniform(0.5, 1.5), 0.0, 950 + k * 5 + (sg > 0) * 40 + int(dx > 0), stiff=0.5)
                    P = P @ M.T + FLAP["at"]
                    P[:, 2] -= 0.35 * np.linspace(0, 1, len(P)) ** 2 * len(P) * 0.035
                    out.append(tube(P, 0.0115, 9, "Bar"))
    return join(out)


# ------------------------------------------------------------------ columns
def column(no, seed, bumper=1.0, spall=False, hang=False):
    """45 by 60, its arrises cut off by a fillet; chipped where bumpers and doors have met it. spall: a corner has burst off a bar that lay too shallow."""
    top = 2.18
    hx, hy, c = 0.225, 0.30, 0.028
    r = rng(seed)
    corner = r.integers(0, 4)
    sx, sy = (-1, 1)[corner % 2], (-1, 1)[corner // 2]
    z0 = r.uniform(0.5, 0.8)

    def cast(P):
        return chamfer(P, (-hx, -hy, -0.03), (hx, hy, top), c)

    def solid(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        d = cast(P)
        q = (np.abs(x) - hx + np.abs(y) - hy + c * math.sqrt(2)) / math.sqrt(2)      # how far beyond the flat of the arris: 0 on it
        side = np.sign(x) * 2 + np.sign(y)
        A = np.column_stack([z, side * 5, side * 0 + seed])
        hit = np.exp(-((z - 0.52) / 0.24) ** 2) * 1.0 + 0.30 * np.exp(-((z - 0.95) / 0.25) ** 2) + 0.18
        deep = np.clip(fbm(A, 0.30, seed, 5, 0.6) - 0.06, 0, 1) * hit * bumper * 0.15
        d = np.maximum(d, q + deep + 0.012 * fbm(P, 0.05, seed + 1, 4) * (deep > 0.002))
        if spall:
            e = np.hypot((x * sx - hx) / 1.0, (y * sy - hy) / 1.0)
            w = 0.105 * np.exp(-((z - z0) / 0.46) ** 4) + 0.03 * fbm(P, 0.16, seed + 5, 4) - 0.012
            d = np.maximum(d, (w - e) * 0.8)
        return d
    if hang:
        def solid(P, f=solid):                                       # noqa: F811
            z = P[:, 2]
            e = 0.05 * fbm(P, 0.22, seed + 7, 5, 0.6) + 0.10 * P[:, 0] * 0.8
            return np.maximum(f(P), np.maximum(0.16 + e - z, z - 1.72 - e))
    V, T = march(solid, lin(-hx - 0.02, hx + 0.02, 0.0085), lin(-hy - 0.02, hy + 0.02, 0.0085), lin(-0.04, top + 0.02, 0.0085))
    V, T = thin(V, T, 26000)
    col = colour(V, cast, lambda q: np.ones(len(q)) * (0.9 if hang else 0.0), lambda q: sm(0.02, 0.0, np.abs((np.abs(q[:, 0]) - hx + np.abs(q[:, 1]) - hy + c) / math.sqrt(2))))
    slot = np.where(col[T][:, :, 0].mean(1) > 0.5, "Broken", "Column")
    out = [Part(V, T, slot, col, uv1=column_uv(V, T, no))]
    if spall:
        x, y = sx * (hx - 0.045), sy * (hy - 0.045)
        z = np.linspace(z0 - 0.52, z0 + 0.52, 20)
        out.append(tube(np.stack([x + 0 * z, y + 0 * z, z], 1), 0.0125, 10, "Bar"))
        for q in np.arange(z0 - 0.45, z0 + 0.46, 0.225):
            w = np.array([[x - sx * 0.2, y + sy * 0.016, q], [x, y + sy * 0.018, q], [x + sx * 0.016, y + sy * 0.012, q], [x + sx * 0.018, y - sy * 0.2, q]])
            out.append(tube(G_spline(w, 14), 0.005, 6, "Bar"))
    return join(out)


def G_spline(P, n):
    return K.G.spline(P, n)


def column_uv(V, T, no):
    """The columns' sheet: nine cells side by side, each one unrolled: 2.1 m round and 2.25 m high."""
    p = V[T]
    n = np.abs(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
    m = p.mean(1)
    qx, qy = np.abs(m[:, 0]) / 0.225, np.abs(m[:, 1]) / 0.30
    side = np.where(qx > qy, np.where(m[:, 0] > 0, 0, 2), np.where(m[:, 1] > 0, 1, 3))
    x, y = p[..., 0], p[..., 1]
    s = side[:, None]
    # round the column the way one walks round it: +x (y from -30 to 30), +y, -x, -y
    u = np.select([s == 0, s == 1, s == 2], [y + 0.30, 0.60 + 0.225 - x, 1.05 + 0.30 - y], 1.65 + 0.225 + x)
    del n
    return np.stack([(no + np.clip(u, 0.002, 2.098) / 2.1) / 9.0, 1.0 - np.clip(p[..., 2], 0, 2.25) / 2.25], -1)


# ------------------------------------------------------------------ parapets and walls
def parapet(side, d="C", chips=True):
    """1.1 m high, 15 cm thick, a groove every 3.75 m where the shutters met; broken off where the deck is."""
    s = 61 if side < 0 else 67
    lo, hi = np.array([-31.2, 8.05, -0.03]), np.array([4.5, 8.2, 1.10])

    def cast(P):
        Q = np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])
        q = box(Q, lo, hi, 0.012)
        g = np.abs((P[:, 0] + 2.25 + 1.875) % 3.75 - 1.875)
        gr = np.maximum(g - 0.011, np.minimum(Q[:, 1] - 8.062, 8.188 - Q[:, 1]))
        return np.maximum(q, -gr)

    def solid(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        d0 = cast(P)
        e = np.maximum(np.abs(z - 1.10), np.minimum(np.abs(np.abs(y) - 8.05), np.abs(np.abs(y) - 8.2)))
        deep = np.clip(fbm(np.column_stack([x, (np.abs(y) > 8.125) * 3.0, x * 0]), 0.5, s, 5, 0.6) - 0.24, 0, 1) * 0.11
        d1 = np.maximum(d0, (deep - e) * 0.75 * (deep > 0.002) - 1.0 * (deep <= 0.002))
        X = edge_x(d, y * 0 + side * 8.1) + 0.35 * (0.5 - z) + 0.13 * fbm(P, 0.45, s + 2, 5, 0.55)
        return np.maximum(d1, (x - X) / 1.3)
    x = np.concatenate([lin(-31.24, -3.0, 0.02), lin(-3.0, 2.9, 0.014)[1:]])
    V, T = march(solid, x, lin(8.03, 8.22, 0.0158) * side if side > 0 else lin(-8.22, -8.03, 0.0158), lin(-0.05, 1.12, 0.018))
    V, T = thin(V, T, 42000)
    c = colour(V, cast, lambda q: np.maximum(sm(8.10, 8.17, np.abs(q[:, 1])), sm(1.0, 1.09, q[:, 2])) + sm(-1.0, 0.5, q[:, 0]), None)
    slot = np.where(c[T][:, :, 0].mean(1) > 0.5, "Broken", "Wall")
    V2 = sag(V, "C") if d == "C" else V
    out = [Part(V2, T, slot, c)]
    r = rng(s)
    xe = float(edge_x(d, np.array([side * 8.1]))[0])
    for i, z in enumerate((0.12, 0.34, 0.56, 0.78, 1.0)):
        if r.random() < 0.85:
            P = bend((xe - 0.4, side * 8.125, z), (1, 0, 0), r.uniform(0.7, 1.5), r.uniform(15, 80), s * 10 + i, stiff=0.55)
            out.append(tube(sag(P, "C"), 0.006, 7, "Bar"))
    return join(out)


def wall(name, lo, hi, seed, faces=16000, slot="Wall", chip=1.0):
    """A cast wall with chipped arrises."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)

    def cast(P):
        return box(P, lo, hi, 0.010)

    def solid(P):
        d = cast(P)
        q = np.minimum(np.abs(P - lo), np.abs(P - hi))
        e = np.sort(q, 1)[:, 1]                                       # to the nearest arris
        deep = np.clip(fbm(P, 0.45, seed, 5, 0.6) - 0.20, 0, 1) * 0.10 * chip
        return np.maximum(d, (deep - e) * 0.75 * (deep > 0.002) - 1.0 * (deep <= 0.002))
    st = [min(0.022, (h - l) / 9) for l, h in zip(lo, hi)]
    V, T = march(solid, *[lin(l - 2 * s, h + 2 * s, s) for l, h, s in zip(lo, hi, st)])
    V, T = thin(V, T, faces)
    c = colour(V, cast)
    return Part(V, T, np.where(c[T][:, :, 0].mean(1) > 0.5, "Broken", slot), c)


# ------------------------------------------------------------------ the ramp
def ramp_z(x):
    """How high the ramp is at x: 1 in 6, and half of that over the first and the last 2.5 m."""
    x = np.asarray(x, float)
    s, L = 1 / 6.0, 2.5
    a = K.RAMP_X[1] - x                                              # from the top down
    full = K.RAMP_X[1] - K.RAMP_X[0]
    z = np.where(a < L, a * s / 2, L * s / 2 + (a - L) * s)
    end = full - L
    z = np.where(a > end, L * s / 2 + (end - L) * s + (a - end) * s / 2, z)
    return -np.clip(z, 0, None) * (K.STOREY / (L * s + (full - 2 * L) * s))


def ramp():
    w = K.RAMP_W
    x0, x1 = K.RAMP_X

    def cast(P):
        x, ay, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
        ends = np.maximum(x0 - x, x - x1)
        d = np.maximum(np.maximum(z, -0.26 - z), ay - w - 0.15)
        d = smin(d, np.maximum(np.maximum(z - 0.14, -0.1 - z), np.maximum(w - 0.22 - ay, ay - w - 0.1)), 0.012)      # a kerb on either side
        d = np.minimum(d, np.maximum(np.maximum(z - 1.05, -0.26 - z), np.maximum(w - ay, ay - w - 0.15)))
        return np.maximum(d, ends)

    def solid(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        ay = np.abs(y)
        k = np.minimum(np.hypot(ay - (w - 0.22), z - 0.14), np.minimum(np.hypot(ay - w, z - 1.05), np.hypot(ay - w - 0.15, z - 1.05)))
        deep = np.clip(fbm(np.column_stack([x, np.sign(y) * 3 + (z > 0.6) * 1.0, x * 0]), 0.5, 71, 5, 0.6) - 0.16, 0, 1) * 0.12
        return np.maximum(cast(P), (deep - k) * 0.75 * (deep > 0.002) - 1.0 * (deep <= 0.002))
    V, T = march(solid, lin(x0 - 0.05, x1 + 0.05, 0.035), lin(-w - 0.18, w + 0.18, 0.026), lin(-0.30, 1.08, 0.026))
    V, T = thin(V, T, 90000)
    c = colour(V, cast, lambda q: np.where(q[:, 2] < -0.2, 0.0, 1.0))
    n = unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))[:, 2]
    m = V[T].mean(1)
    slot = np.where(c[T][:, :, 0].mean(1) > 0.5, "Broken", np.where((n > 0.8) & (np.abs(m[:, 1]) < w - 0.2) & (m[:, 2] < 0.03), "Ramp", "Wall"))
    q = V[T]
    p = Part(V, T, slot, c, uv1=np.stack([(q[..., 0] - x0) / (x1 - x0), (q[..., 1] + w) / (2 * w)], -1))
    out = [p.moved(warp=lambda v: v + np.stack([v[:, 0] * 0, v[:, 0] * 0, ramp_z(v[:, 0])], 1))]
    p.N = p.N
    # what it stands on: two pairs of legs with a beam, and side walls where nobody could stand under it any more
    for x in (-35.2, -40.6):
        z = float(ramp_z(x)) - 0.24
        for s in (-1, 1):
            out.append(wall("leg", (x - 0.2, s * 2.0 - 0.2, -K.STOREY - 0.05), (x + 0.2, s * 2.0 + 0.2, z - 0.25), 80 + int(x) + s, 5000))
        out.append(wall("beam", (x - 0.2, -2.5, z - 0.32), (x + 0.2, 2.5, z + 0.03), 90 + int(x), 5000))
    a = -44.8
    for s in (-1, 1):
        xs = np.linspace(x0, a, 16)
        V, T = [], []
        for x in xs:
            for y in (s * 2.52, s * 2.34):
                V += [[x, y, -K.STOREY - 0.05], [x, y, float(ramp_z(x)) - 0.2]]
        for i in range(len(xs) - 1):
            b = i * 4
            for q in ((0, 4, 5, 1), (2, 3, 7, 6)):
                q = [b + k for k in q]
                T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        q = [(len(xs) - 1) * 4 + k for k in (0, 2, 3, 1)]
        T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        T = np.array(T)
        out.append(Part(V, T if s < 0 else T[:, ::-1], "Wall", (0, 0.6, 0, 0)))
    return join(out)


# ------------------------------------------------------------------ the stairs, seen through a pane of wired glass
DOOR = (5.55, 6.55, 2.06)          # y0, y1, height


def stairs():
    x0, x1, y0, y1 = K.CORE
    t, top, low = 0.2, 6.1, -K.STOREY - 0.05
    out = []
    d0, d1, dh = DOOR
    # the front, with the door's opening on deck C
    for i, (lo, hi) in enumerate([((x1 - t, y0, low), (x1, d0, top)), ((x1 - t, d1, low), (x1, y1, top)), ((x1 - t, d0 - 0.02, dh), (x1, d1 + 0.02, top)), ((x1 - t, d0 - 0.02, low), (x1, d1 + 0.02, -0.02)),
                                  ((x0, y0, low), (x1 - t + 0.02, y0 + t, top)), ((x0, y1 - t, low), (x1 - t + 0.02, y1, top)), ((x0, y0 + t - 0.02, low), (x0 + t, y1 - t + 0.02, top))]):
        w = wall("core", lo, hi, 120 + i, 9000, chip=0.6)
        m = w.V[w.T].mean(1)                                         # inside, the council painted it: cream over green
        inner = (m[:, 0] > x0 + t - 0.01) & (m[:, 0] < x1 - t + 0.01) & (m[:, 1] > y0 + t - 0.01) & (m[:, 1] < y1 - t + 0.01) & (w.slot == "Wall")
        w.slot = np.where(inner, "Stair", w.slot).astype(object)
        out.append(w)
    # the landing and the flights: up on the left, down on the right
    ix = x0 + t
    out.append(plate((-28.25, y0 + t, -0.2), (x1 - t, y1 - t, 0.0), "Wall"))
    n = 9
    for k in range(n):
        r, g = K.STOREY / 2 / n, (-28.25 - ix - 0.75) / n
        out.append(plate((-28.25 - (k + 1) * g, y0 + t, (k + 1) * r - 0.22), (-28.25 - k * g + 0.02, 6.1, (k + 1) * r), "Wall", 0.006))
        out.append(plate((-28.25 - (k + 1) * g, 6.3, -(k + 1) * r - 0.2), (-28.25 - k * g + 0.02, y1 - t, -(k + 1) * r), "Wall", 0.006))
    out.append(plate((-29.9, 6.1, -1.6), (-28.25, 6.3, 2.7), "Stair", 0.01))
    out.append(plate((ix, y0 + t, 2.6), (x1 - t, y1 - t, 2.75), "Wall"))
    # a round lamp on the wall opposite the door
    out.append(tube([[-28.255, 6.2, 2.10], [-28.235, 6.2, 2.10]], 0.135, 24, "CastIron"))
    q = tube([[-28.236, 6.2, 2.10], [-28.20, 6.2, 2.10], [-28.185, 6.2, 2.10]], [0.118, 0.105, 0.06], 24, "LampGreen")
    q.uv = np.full_like(q.uv, 0.5)
    out.append(q)
    for z in (0.95,):
        out.append(tube(np.array([[-28.2, 5.98, z], [-28.9, 5.98, z + 0.62], [-30.0, 5.98, z + 1.55]]), 0.021, 10, "Steel"))
        out.append(tube(np.array([[-28.2, 6.42, z], [-28.9, 6.42, z - 0.62], [-30.0, 6.42, z - 1.55]]), 0.021, 10, "Steel"))
    return join(out)


def rear():
    """The low walls at the ramp's end of deck C, and under it the closed end of deck B: a wall and a steel shutter that has not moved for years."""
    out = [wall("rear", (-31.2, -8.06, -0.03), (-31.05, -2.38, 1.10), 140), wall("rear", (-31.2, 2.38, -0.03), (-31.05, 4.25, 1.10), 141, 7000)]
    # the beams that close the ends of the ribs, over the ramp's mouth and under its top, and the parapet of the roof deck
    out += [wall("end", (-31.21, -8.19, K.STOREY + K.BEAM), (-30.92, 8.19, K.STOREY - 0.02), 145, 16000), wall("end", (-31.21, -8.19, K.BEAM), (-30.92, 4.3, -0.02), 146, 12000),
            wall("roof", (-31.2, -8.2, K.STOREY - 0.03), (-31.05, 4.25, K.STOREY + 1.10), 147, 10000)]
    z0, z1 = -K.STOREY - 0.03, -0.68
    out += [wall("b", (-31.15, -8.1, z0), (-30.95, 0.4, z1), 142, 12000), wall("b", (-31.15, 3.0, z0), (-30.95, 4.25, z1), 143, 6000), wall("b", (-31.15, 0.38, -1.05), (-30.95, 3.02, z1), 144, 5000)]
    # the shutter: laths of 75 mm, each a shallow curve
    y = np.array([0.42, 2.98])
    n, L = 0, []
    zz = np.arange(z0, -1.03, 0.0095)
    x = -31.02 - 0.012 * np.abs(np.sin(zz / 0.075 * math.pi)) - 0.05 * np.exp(-((zz + 2.3) / 0.35) ** 2)
    V = np.array([[a, b, c] for a, c in zip(x, zz) for b in y])
    i = np.arange(len(zz) - 1) * 2
    T = np.concatenate([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)])
    if np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])[0] > 0:
        T = T[:, ::-1]
    del n, L
    out.append(Part(V, T, "Shutter", (0, 0.5, 0, 0)))
    return join(out)


def pieces():
    lo, hi = -0.02, 2.78
    P = {
        "SM_Garage_Deck_C": lambda: deck("C"),
        "SM_Garage_Deck_D": lambda: deck("D"),
        "SM_Garage_Deck_B": lambda: deck("B", 0.022, (50000, 70000)),
        "SM_Garage_Bars_C": lambda: bars("C"),
        "SM_Garage_Bars_D": lambda: bars("D"),
        "SM_Garage_Bars_B": lambda: bars("B"),
        "SM_Garage_Flap": flap,
        "SM_Garage_Parapet_L": lambda: parapet(-1),
        "SM_Garage_Parapet_R": lambda: parapet(1),
        "SM_Garage_Wall_Ropes": lambda: wall("w", (K.WALL_X[0], K.WALL_L[0] - 0.02, lo), (K.WALL_X[1], K.WALL_L[1], hi), 151, 22000),
        "SM_Garage_Wall_Evidence": lambda: wall("w", (K.WALL_X[0], K.WALL_R[0], lo), (K.WALL_X[1], K.WALL_R[1] + 0.02, hi), 152, 26000),
        "SM_Garage_Ramp": ramp,
        "SM_Garage_Stairs": stairs,
        "SM_Garage_Rear": rear,
        "SM_Garage_Rubble": rubble,
    }
    how = {6: dict(hang=True), 7: dict(bumper=1.2), 8: dict(spall=True), 9: dict(bumper=0.7), 10: dict(bumper=1.5), 11: dict(spall=True, bumper=1.1), 12: dict(bumper=1.0), 13: dict(bumper=0.6),
           14: dict(bumper=1.3)}
    for n, k in how.items():
        P["SM_Garage_Column_%02d" % n] = lambda n=n, k=k: column(n - 6, 200 + n, **k)
    return P


if __name__ == "__main__":
    want = sys.argv[1:]
    for name, make in pieces().items():
        if not want or any(w in name for w in want):
            export(name, make())
