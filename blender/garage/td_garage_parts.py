"""THE DROP - the car park in Keel Street: steel and small things that carry tiling materials. python3 blender/garage/td_garage_parts.py [names]

Crash rails with their dents (one end goes over the edge with the deck), strip lights, trunking, conduit, rain pipes, the rope along the cones.
"""
import math
import sys

import numpy as np

import td_garage_kit as K
from td_garage_deck import bend, hanging
from td_garage_kit import Part, edge_x, export, fbm, join, plate, sag, tube, turn, unit

rng = np.random.default_rng
ROWS, STRIPS, STRIP_Z = (-3.4, 3.4), [-28.9 + 3.75 * i for i in range(8)], 2.20
CONES = [(-1.0, -7.95), (-1.0, -6.3), (-1.05, -4.6), (-1.0, -2.9), (-1.15, -1.2), (-1.2, 0.5), (-1.45, 2.1), (-2.5, 3.7), (-2.8, 5.3), (-2.7, 6.8), (-2.3, 7.95)]


def sweep(prof, path, side, up, slot, thick=0.003, col=None):
    """A strip of sheet steel with the section prof (along up, along side) drawn along a path; side and up one a point."""
    prof, P = np.asarray(prof, float), np.asarray(path, float)
    m, n = len(P), len(prof)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    d = np.gradient(prof, axis=0)
    nn = unit(np.stack([-d[:, 1], d[:, 0]], 1))                      # square to the sheet, in the section's plane
    out = []
    for k, sg in ((0.0, 1), (thick, -1)):
        q = prof - nn * k
        V = P[:, None] + up[:, None] * q[None, :, :1] + side[:, None] * q[None, :, 1:]
        i, j = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
        a = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1], -1).reshape(-1, 4)
        T = np.concatenate([a[:, [0, 1, 2]], a[:, [0, 2, 3]]])
        uv = np.stack([np.repeat(s, n), np.tile(w, m)], -1)
        V = V.reshape(-1, 3)
        want = np.repeat(np.repeat(unit(side[:, None] * nn[None, :, 1:] + up[:, None] * nn[None, :, :1]).reshape(-1, 3)[T].mean(1)[:, None], 1, 1), 1, 1)[:, 0] * sg
        g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        f = np.einsum("ij,ij->i", g, want) < 0
        T[f] = T[f][:, ::-1]
        out.append(Part(V, T, slot, col, uv=uv[T], angle=42.0))
    return join(out)


W = np.array([(-.155, .004), (-.150, .0), (-.126, .0), (-.120, .010), (-.106, .070), (-.098, .079), (-.066, .079), (-.058, .070), (-.026, .008), (-.018, .0), (.018, .0), (.026, .008), (.058, .070), (.066, .079),
              (.098, .079), (.106, .070), (.120, .010), (.126, .0), (.150, .0), (.155, .004)])


def rail(x0, x1, sg, seed, over=False):
    """One length of rail on its posts. sg: which side of the deck; the waves look into the lane. over: its end hangs over the hole, bent and turned."""
    r = rng(seed)
    n = int(abs(x1 - x0) / 0.05) + 1
    x = np.linspace(x0, x1, n)
    y, z, roll = np.full(n, 7.80), np.full(n, 0.50), np.zeros(n)
    squash = np.zeros(n)
    for _ in range(r.integers(1, 4)):                                # somebody parked by ear
        c, a, w = r.uniform(x0 + 0.4, x1 - 0.4), r.uniform(0.02, 0.09), r.uniform(0.18, 0.5)
        g = np.exp(-((x - c) / w) ** 2)
        y += a * g
        roll += r.normal(0, 6) * g
        squash = np.maximum(squash, g * a * 8)
    z += 0.004 * np.sin(x * 2.1 + seed)
    P = np.stack([x, y * sg, z], 1)
    if over:
        t = np.clip((x - 1.0) / 3.0, 0, 1)                           # past the end of the beam, forward, down and round
        a = np.radians(62.0) * K.sm(0.05, 0.6, t) + np.radians(14) * t
        h = np.radians(-9.0) * t
        st = np.linalg.norm(np.diff(P, axis=0), axis=1)
        for i in range(1, n):
            if t[i] > 0:
                P[i] = P[i - 1] + st[i - 1] * np.array([math.cos(a[i]) * math.cos(h[i]), math.sin(h[i]) * sg, -math.sin(a[i])])
        roll += 55 * t ** 1.4 * sg
    d = unit(np.gradient(P, axis=0))
    side = np.cross(d, [0, 0, 1.0])
    side = unit(side) * np.sign(np.einsum("ij,j->i", side, np.array([0, -sg, 0.0])))[:, None]
    up = np.cross(side, d)
    up *= np.sign(up[:, 2:3] + 1e-9)
    c, s = np.cos(np.radians(roll))[:, None], np.sin(np.radians(roll))[:, None]
    side, up = side * c + up * s, up * c - side * s
    pr = W.copy()
    out = [sweep(pr, P - side * 0.0, side, up, "Rail")]
    del squash
    # posts: a folded channel on a foot plate with four bolts; bent back where the rail is
    k = max(2, int(round(abs(min(x1, -2.35) - x0) / 2.3)) + 1)
    for px in np.linspace(x0 + 0.35, min(x1 - 0.35, -2.35), k):
        i = np.abs(x - px).argmin()
        lean = (abs(P[i, 1]) - 7.80) / 0.5
        q = join([plate((-0.05, 0.0, 0.012), (0.05, 0.006, 0.68), "Rail", 0.002), plate((-0.05, 0.0, 0.012), (-0.044, 0.10, 0.68), "Rail", 0.002), plate((0.044, 0.0, 0.012), (0.05, 0.10, 0.68), "Rail", 0.002),
                  plate((-0.10, -0.05, 0.0), (0.10, 0.15, 0.012), "Rail", 0.002)]
                 + [tube([[a, b, 0.010], [a, b, 0.040]], 0.0095, 6, "Rail") for a in (-0.075, 0.075) for b in (-0.025, 0.125)])
        M = turn("x", -math.degrees(math.atan(lean)) * 1.0)
        q = q.moved(M, (px, 7.805, 0.0))
        if sg < 0:
            q = q.moved(np.diag([-1.0, -1.0, 1.0]), (2 * px, 0, 0))
        out.append(q)
    return join(out)


def rails():
    out = [rail(-28.2, -21.3, -1, 1), rail(-20.7, -13.8, -1, 2), rail(-13.2, -10.25, -1, 3), rail(-9.9, -6.3, -1, 4), rail(-5.7, 4.1, -1, 5, over=True),
           rail(-25.9, -21.3, 1, 6), rail(-20.7, -13.8, 1, 7), rail(-13.2, -10.25, 1, 8), rail(-9.9, -6.3, 1, 9), rail(-5.7, -2.95, 1, 10)]
    return join(out)


# ------------------------------------------------------------------ strip lights
def batten(L=1.52):
    """A five-foot batten: its long side along X, its back at z = 0. The tube's U runs from one end to the other, so that the ends can be grey."""
    x = np.array([-L / 2, L / 2])
    prof = np.array([(-0.034, 0.0), (-0.034, -0.018), (-0.026, -0.052), (0.026, -0.052), (0.034, -0.018), (0.034, 0.0)])
    V = np.array([[a, y, z] for a in x for y, z in prof])
    T = []
    for j in range(5):
        a, b, c, d = j, j + 6, j + 7, j + 1
        T += [[a, b, c], [a, c, d]]
    for e, sg in ((0, -1), (6, 1)):
        for j in range(1, 5):
            T.append([e, e + j, e + j + 1] if sg < 0 else [e, e + j + 1, e + j])
    T = np.array(T)
    P = V[T]
    g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    c = P.mean(1) - np.array([0, 0, -0.026])
    f = np.einsum("ij,ij->i", g, c * [0.02, 1, 1]) < 0
    T[f] = T[f][:, ::-1]
    out = [Part(V, T, "Batten", angle=20)]
    for s in (-1, 1):
        out.append(plate((s * (L / 2 - 0.030) - 0.013, -0.019, -0.112), (s * (L / 2 - 0.030) + 0.013, 0.019, -0.048), "Batten", 0.004))
    t = tube([[-L / 2 + 0.040, 0, -0.087], [L / 2 - 0.040, 0, -0.087]], 0.019, 14, "Tube")
    t.uv = t.uv.copy()
    t.uv[..., 0] /= L - 0.08
    out.append(t)
    for s in (-1, 1):
        out.append(tube([[s * (L / 2 - 0.062), 0, -0.087], [s * (L / 2 - 0.040), 0, -0.087]], 0.0196, 14, "Rail"))
    return join(out)


def hung():
    """The same, on one screw: the other end has come down on its lead."""
    b = batten()
    p = np.array([-0.70, 0.0, 0.0])
    M = turn("x", 9) @ turn("y", 27.0)
    q = b.moved(np.eye(3), -p).moved(M, p)
    far = M @ (np.array([0.45, 0.0, -0.01]) - p) + p
    lead = hanging([0.62, 0.02, 0.02], far, 0.10, 18, 4)
    return join([q, tube(lead, 0.0035, 6, "Cable")])


# ------------------------------------------------------------------ pipes
def pipes():
    out = []
    for y in ROWS:                                                   # trunking over the strip lights, in lengths of 3 m, one lid hanging open
        x = -30.6
        i = 0
        while x < -1.6:
            e = min(x + 3.0, -1.55)
            out.append(plate((x + 0.002, y - 0.025, 2.20), (e - 0.002, y + 0.025, 2.252), "Trunking", 0.0015))
            out.append(plate((e - 0.05, y - 0.0275, 2.198), (e + 0.05, y + 0.0275, 2.254), "Trunking", 0.0015))
            x, i = e, i + 1
        # where the run was torn off: its leads hang out of it, limp, their ends curled
        r = rng(int(y * 10) + 70)
        for k, (L, rad) in enumerate(((0.78, 0.0045), (0.52, 0.0032), (0.60, 0.0032), (0.30, 0.0045))):
            c = r.uniform(0.03, 0.07)
            s = np.linspace(0, 1, 7)
            Q = np.stack([-1.60 + 0.09 * np.minimum(1, s * 5) + c * np.sin(s * 5.0 + k), y - 0.015 + 0.01 * k + c * np.cos(s * 4.0 + 2 * k) * s, 2.225 - L * np.maximum(0, s - 0.08) ** 1.05], 1)
            Q[0] = [-1.62, y - 0.012 + 0.008 * k, 2.225]
            Q[-1] += [r.normal(0, 0.05), r.normal(0, 0.05), 0.07]
            out.append(tube(K.G.spline(Q, 30), rad, 6, "Cable"))

    def conduit(pts, r=0.0125, slot="Trunking"):
        pts = np.asarray(pts, float)
        P = []
        for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
            u, v = unit(a - b), unit(c - b)
            t = np.linspace(0, 1, 7)[:, None]
            P.append((1 - t) ** 2 * (b + u * 0.09) + 2 * (1 - t) * t * b + t ** 2 * (b + v * 0.09))
        P = np.concatenate([pts[:1]] + P + [pts[-1:]])
        q = [tube(P, r, 10, slot)]
        for a, b in zip(pts[:-1], pts[1:]):                         # saddles
            L = np.linalg.norm(b - a)
            for s in np.arange(0.35, L - 0.2, 1.2):
                c = a + unit(b - a) * s
                q.append(tube([c - unit(b - a) * 0.009, c + unit(b - a) * 0.009], r + 0.003, 10, slot))
        return join(q)
    # from the trunking across to the columns, down them to a switch and a socket
    for x, sg, low in ((-13.5, -1, 1.35), (-21.0, -1, 1.35), (-6.0, -1, 1.30), (-21.0, 1, 1.35), (-13.5, 1, 1.35)):
        cx = x + 0.10
        out.append(conduit([(cx, sg * 3.4, 2.238), (cx, sg * 7.43, 2.238), (cx, sg * 7.43, low)]))
        out.append(plate((cx - 0.045, sg * 7.44 - (0.045 if sg > 0 else 0.0), low - 0.09), (cx + 0.045, sg * 7.44 + (0.0 if sg > 0 else 0.045), low), "Trunking", 0.004))
    # the board where the four circuits begin, on the back of the wall with the pegs
    out.append(plate((-10.36, -6.55, 1.12), (-10.20, -5.85, 1.78), "Board", 0.006))
    out.append(plate((-10.372, -6.53, 1.14), (-10.36, -5.87, 1.76), "Board", 0.004))
    for i in range(4):
        y = -6.44 + 0.16 * i + 0.02
        out.append(tube([[-10.28, y, 1.13], [-10.28, y, 1.06]], 0.032, 14, "Socket"))
        out.append(tube([[-10.28, y, 1.07], [-10.30, y, 1.035]], 0.038, 14, "Socket"))
    out.append(conduit([(-10.28, -6.0, 1.76), (-10.28, -6.0, 2.238), (-10.28, -3.4, 2.238)], 0.0165))
    # rain pipes: cast iron, from the gullies of deck D to a column and down it, with a shoe over a gully of ours
    for gx, gy, cx, sg in ((-17.1, -6.1, -13.5, -1), (-24.9, 6.0, -21.0, 1), (-9.3, 6.3, -6.0, 1), (-27.0, -6.2, -28.5, -1)):
        e = 1 if gx < cx else -1
        x1 = cx - e * 0.30
        out.append(conduit([(gx, gy, 2.75), (gx, gy, 2.16), (x1, gy, 2.10), (x1, sg * 7.36, 2.08), (x1, sg * 7.36, 0.16), (x1 - e * 0.02, sg * 7.20, 0.06)], 0.055, "CastIron"))
        for z in (1.95, 1.05, 0.30):
            out.append(tube([[x1, sg * 7.36, z], [x1, sg * 7.36, z + 0.09]], 0.066, 14, "CastIron"))
            out.append(plate((x1 - 0.095, sg * 7.36 - 0.012, z + 0.02), (x1 + 0.095, sg * 7.36 + 0.012, z + 0.07), "CastIron", 0.004))
        out.append(tube([[gx, gy, 2.60], [gx, gy, 2.75]], 0.085, 16, "CastIron"))
    return join(out)


def edge_rope(h=0.70):
    """From cone to cone, a turn round the top of each."""
    P = []
    r = rng(3)
    c = [np.array([x, y, h - (0.0 if 0 < i < len(CONES) - 1 else -0.05)]) for i, (x, y) in enumerate(CONES)]
    c[0][1], c[-1][1] = -8.04, 8.04
    for a, b in zip(c[:-1], c[1:]):
        P.append(hanging(a, b, r.uniform(0.10, 0.24), 22, int(r.integers(99)))[:-1])
    P = np.concatenate(P + [c[-1][None]])
    out = [tube(P, 0.0055, 8, "Rope")]
    for q in c[1:-1]:
        t = np.linspace(0, 4 * math.pi, 40)
        out.append(tube(q + np.stack([0.030 * np.cos(t), 0.030 * np.sin(t), -0.012 + 0.0018 * t], 1), 0.0055, 7, "Rope"))
    return join(out)


# ------------------------------------------------------------------ the pegs for the ropes
def pegs():
    """A flat bar bolted to the wall, five hooks on it, 50 cm apart. What hangs there has its origin on the hook, at the wall."""
    x = -9.95
    out = [plate((x, -7.32, 1.69), (x + 0.006, -4.96, 1.75), "Rail", 0.0015)]
    for y in (-7.24, -6.35, -5.60, -5.02):
        out.append(tube([[x + 0.005, y, 1.72], [x + 0.014, y, 1.72]], 0.010, 6, "Rail"))
    for i in range(5):
        y = -7.10 + 0.50 * i
        P = K.G.spline(np.array([[x + 0.002, y, 1.716], [x + 0.10, y, 1.716], [x + 0.155, y, 1.724], [x + 0.180, y, 1.752], [x + 0.183, y, 1.785]]), 18)
        out.append(tube(P, 0.0075, 10, "Rail"))
        out.append(tube([[x + 0.006, y, 1.716], [x + 0.011, y, 1.716]], 0.017, 12, "Rail"))
    return join(out)


# ------------------------------------------------------------------ the column of the lost corner, on its bars
def column_bars():
    out = []
    r = rng(9)
    for i, (dx, dy) in enumerate([(-.17, -.24), (0, -.25), (.17, -.24), (.18, 0), (.17, .24), (0, .25), (-.17, .24), (-.18, 0)]):
        a = np.array([1.52 + dx, -7.84 + dy * 0.95, 2.32])
        b = np.array([1.60 + dx, -7.93 + dy * 0.95, 1.18])
        t = np.linspace(0, 1, 16)[:, None]
        k = r.uniform(0.05, 0.13)
        m1, m2 = a + [r.normal(0, 0.02), r.normal(0, 0.02), -0.42], b + [k, r.normal(0, 0.03), 0.40]
        out.append(tube((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * m1 + 3 * (1 - t) * t ** 2 * m2 + t ** 3 * b, 0.0125, 10, "Bar"))
        # and below, where it stood
        c = np.array([1.62 + dx * 0.95, -7.90 + dy * 0.95, 0.10])
        out.append(tube(bend(c, (0.15, 0.1 * (dy > 0) - 0.05, -1), r.uniform(0.45, 1.0), r.uniform(60, 120), 40 + i, stiff=0.3), 0.0125, 10, "Bar"))
    for z, tilt in ((1.86, 9), (1.70, -13), (1.62, 6)):              # links that came loose from it
        w = np.array([[-.20, -.27, 0], [.20, -.27, 0], [.20, .27, 0], [-.20, .27, 0], [-.20, -.27, 0]], float)
        w = np.concatenate([np.linspace(p, q, 6)[:-1] for p, q in zip(w[:-1], w[1:])] + [w[-1:]]) @ turn("y", tilt).T @ turn("x", tilt * 0.6).T
        out.append(tube(w + [1.58, -7.88, z], 0.005, 6, "Bar"))
    return join(out)


# ------------------------------------------------------------------ over the stairs' door
def stair_lamp():
    out = [plate((-26.602, 5.925, 2.105), (-26.575, 6.175, 2.225), "CastIron", 0.006)]
    u, v = np.meshgrid(np.linspace(0, math.pi, 17), np.linspace(0, math.pi, 9), indexing="ij")
    X = np.stack([-26.575 + 0.062 * np.sin(u) * np.sin(v), 6.05 + 0.112 * np.cos(u), 2.165 + 0.050 * np.cos(v)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(16), np.arange(8), indexing="ij")
    q = np.stack([i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1], -1).reshape(-1, 4)
    T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    g = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
    f = np.einsum("ij,ij->i", g, X[T].mean(1) - [-26.60, 6.05, 2.165]) < 0
    T[f] = T[f][:, ::-1]
    p = Part(X, T, "LampGreen")
    p.uv = np.full_like(p.uv, 0.5)
    out.append(p)
    t = np.linspace(0, math.pi, 14)
    for y in (-0.055, 0.0, 0.055):
        k = math.sqrt(1 - (y / 0.115) ** 2)
        out.append(tube(np.stack([-26.578 + 0.072 * k * np.sin(t), 6.05 + y + 0 * t, 2.165 + 0.058 * k * np.cos(t)], 1), 0.0032, 7, "CastIron"))
    out.append(tube(np.stack([-26.578 + 0.074 * np.sin(t), 6.05 + 0.120 * np.cos(t), 2.165 + 0 * t], 1), 0.0032, 7, "CastIron"))
    return join(out)


def stair_glass():
    """The pane of the door, in the leaf as it stands open (td_garage_props.py, door())."""
    a = math.radians(13.0)
    M = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    V = np.array([[-22, 498, 778], [-22, 762, 778], [-22, 762, 1782], [-22, 498, 1782]], float)
    W = (V @ M.T + [-20.0, -444, 0]) / 1000.0
    W = W * [1, -1, 1] + [-26.6, 6.05, 0]
    uv = V[:, 1:] / 1000.0
    T = np.array([[0, 1, 2], [0, 2, 3]])
    return Part(W, T, "Glass", uv=uv[T])


# ------------------------------------------------------------------ lime
def ceiling_z(x, y):
    """How high the underside of deck D is over a place on deck C."""
    z = np.linspace(-0.05, -0.72, 135)
    P = np.stack([np.repeat(x, len(z)), np.repeat(y, len(z)), np.tile(z, len(x))], 1).astype(K.F)
    f = K.deck_solid(P).reshape(len(x), -1) > 0
    h = z[np.argmax(f, 1)]
    return sag(np.stack([x, y, h], 1), "D")[:, 2] + K.STOREY


def lime():
    """Straws under the cracks that weep, as td_garage_maps.py knows them, and the crusts below them."""
    from td_garage_maps import WEEP, drips
    out = []
    for k, (x0, y0, x1, y1, n) in enumerate(WEEP):
        q, _ = drips(x0, y0, x1, y1, n, 300 + k)
        r = rng(600 + k)
        # more hang there than drip: close together where most comes through
        more = np.repeat(q, 3, 0) + r.normal(0, 1, (len(q) * 3, 2)) * [0.012, 0.035]
        q2 = np.concatenate([q, more])
        z = ceiling_z(q2[:, 0], q2[:, 1])
        for i, ((x, y), h) in enumerate(zip(q2, z)):
            L = float(np.clip(r.lognormal(-2.85 if i < len(q) else -3.6, 0.62), 0.008, 0.27))
            rad = r.uniform(0.0020, 0.0032)
            fat = r.random() < 0.12
            s = np.array([0, 0.10, 0.35, 0.7, 0.97, 1.0])
            R = np.array([3.0, 1.35, 1.0, 0.98, 0.92, 0.45]) * rad if not fat else np.array([3.4, 2.7, 2.0, 1.35, 0.9, 0.5]) * rad * 1.3
            lean = r.normal(0, 0.012, 2)
            P = np.stack([x + lean[0] * s * L * 4, y + lean[1] * s * L * 4, h + 0.004 - s * L], 1)
            out.append(tube(P, R, 6, "Lime", caps=False))
        for (x, y) in q:                                             # a crust where the drop lands: rings that grew one on the other
            if r.random() < 0.6:
                R0, H = r.uniform(0.008, 0.030), r.uniform(0.003, 0.012)
                th = np.linspace(0, math.tau, 19)[:-1]
                rr = np.array([0.0, 0.35, 0.62, 0.85, 1.0])
                hh = H * np.array([0.85, 1.0, 0.72, 0.35, -0.15])
                wob = 1 + 0.55 * fbm(np.stack([np.cos(th), np.sin(th), th * 0 + x * 9 + y], 1), 1.1, 5, 3)
                V = np.concatenate([[[x, y, hh[0]]]] + [np.stack([x + R0 * a * wob * np.cos(th), y + R0 * a * wob * np.sin(th), hb + 0 * th], 1) for a, hb in zip(rr[1:], hh[1:])])
                T = [[0, 1 + (j + 1) % 18, 1 + j] for j in range(18)]
                for b in range(3):
                    a0, a1 = 1 + 18 * b, 1 + 18 * (b + 1)
                    for j in range(18):
                        j2 = (j + 1) % 18
                        T += [[a0 + j, a0 + j2, a1 + j2], [a0 + j, a1 + j2, a1 + j]]
                T = np.array(T)
                g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 2] < 0
                T[g] = T[g][:, ::-1]
                out.append(Part(sag(V, "C"), T, "Lime", angle=70))
    return join(out)


# ------------------------------------------------------------------ what lies about
def joint():
    """The sealant of the expansion joint: a black bead that has come out in places and curls."""
    out = []
    r = rng(14)
    x = -17.25
    for y0, y1 in ((-7.95, -5.6), (-5.1, -1.35), (-0.2, 2.05), (2.12, 4.1), (4.75, 7.95)):
        y = np.arange(y0, y1, 0.05)
        P = np.stack([x + 0.003 * np.sin(y * 9) + r.normal(0, 0.0012, len(y)), y, 0.001 + 0.0018 * np.sin(y * 5.3 + 1)], 1)
        if y0 == -5.1:                                               # its end has come up and curls over the lane
            t = np.clip((y - (y1 - 0.75)) / 0.75, 0, 1)
            P[:, 2] += 0.115 * t ** 1.5
            P[:, 0] += 0.14 * t ** 2.2
            P[:, 1] -= 0.16 * t ** 3
        if y0 == 2.12:
            t = np.clip((y0 + 0.5 - y) / 0.5, 0, 1)
            P[:, 2] += 0.05 * t ** 2
            P[:, 0] -= 0.06 * t ** 2
        out.append(tube(P, 0.0125, 8, "Rubber", flat=0.42, up=(1, 0, 0)))
    P = K.G.spline(np.array([[-17.05, -0.9, 0.006], [-16.9, -0.7, 0.02], [-16.82, -0.45, 0.006], [-16.95, -0.25, 0.012], [-17.1, -0.3, 0.05], [-17.08, -0.42, 0.075]]), 26)
    out.append(tube(P, 0.0125, 8, "Rubber", flat=0.42))
    return join(out)


def gully():
    out = [plate((-0.165, -0.165, -0.03), (0.165, -0.140, 0.004), "CastIron", 0.002), plate((-0.165, 0.140, -0.03), (0.165, 0.165, 0.004), "CastIron", 0.002),
           plate((-0.165, -0.142, -0.03), (-0.140, 0.142, 0.004), "CastIron", 0.002), plate((0.140, -0.142, -0.03), (0.165, 0.142, 0.004), "CastIron", 0.002)]
    for y in np.linspace(-0.112, 0.112, 8):
        out.append(plate((-0.142, y - 0.009, -0.02), (0.142, y + 0.009, 0.003), "CastIron", 0.0025))
    out.append(plate((-0.009, -0.142, -0.02), (0.009, 0.142, 0.0025), "CastIron", 0.0025))
    out.append(Part([[-0.15, -0.15, 0.0008], [0.15, -0.15, 0.0008], [0.15, 0.15, 0.0008], [-0.15, 0.15, 0.0008]], [[0, 1, 2], [0, 2, 3]], "Hole"))
    return join(out)


def trolley():
    """A shopping trolley a long way from its shop. X the way it is pushed, wheels on z = 0; one is gone."""
    out = []

    def wire(a, b, r=0.0021, n=6, slot="Rail"):
        out.append(tube(np.array([a, (np.asarray(a, float) + b) / 2, b]), r, n, slot))
    # the basket: corners below and above, rear and front
    lo = [np.array(v) for v in ((-0.36, -0.235, 0.50), (0.42, -0.165, 0.60), (0.42, 0.165, 0.60), (-0.36, 0.235, 0.50))]
    hi = [np.array(v) for v in ((-0.44, -0.265, 0.96), (0.52, -0.195, 0.92), (0.52, 0.195, 0.92), (-0.44, 0.265, 0.96))]
    for i in range(4):
        a, b, c, d = lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]
        n = 21 if i in (0, 2) else 11
        for t in np.linspace(0, 1, n):
            wire(a * (1 - t) + b * t, d * (1 - t) + c * t)
        for t in (0.0, 0.18, 0.36, 0.54, 0.72, 0.88, 1.0):
            wire(a * (1 - t) + d * t, b * (1 - t) + c * t, 0.0045 if t in (0.0, 1.0) else 0.0025, 7)
    for t in np.linspace(0, 1, 13):
        wire(lo[0] * (1 - t) + lo[3] * t, lo[1] * (1 - t) + lo[2] * t)
    for t in np.linspace(0, 1, 9):
        wire(lo[0] * (1 - t) + lo[1] * t, lo[3] * (1 - t) + lo[2] * t, 0.0025)
    for s in (-1, 1):                                                # the chassis
        P = np.array([[-0.54, s * 0.265, 1.00], [-0.47, s * 0.265, 0.90], [-0.43, s * 0.262, 0.62], [-0.44, s * 0.262, 0.24], [-0.40, s * 0.258, 0.165], [0.10, s * 0.225, 0.20], [0.52, s * 0.175, 0.175]])
        out.append(tube(K.G.spline(P, 40), 0.0125, 12, "Rail"))
        wire([0.05, s * 0.225, 0.20], [0.10, s * 0.205, 0.545], 0.010, 10)
    wire([-0.41, -0.26, 0.19], [-0.41, 0.26, 0.19], 0.009, 10)
    wire([0.50, -0.18, 0.18], [0.50, 0.18, 0.18], 0.009, 10)
    out.append(tube([[-0.54, -0.275, 1.00], [-0.54, 0.0, 1.00], [-0.54, 0.275, 1.00]], 0.0155, 14, "RedPlastic"))
    for x, y in ((-0.43, -0.262), (-0.43, 0.262), (0.50, -0.175)):   # wheels in their forks
        turn_ = turn("z", 25 * (x + y) * 7)
        th = np.linspace(0, math.tau, 25)
        w = [tube([[0.022, -0.011, 0.055], [0.022, 0.011, 0.055]], 0.055, 20, "Rubber"), tube([[0.022, -0.013, 0.055], [0.022, 0.013, 0.055]], 0.018, 12, "Rail"), plate((0.004, -0.0165, 0.05), (0.040, -0.0145, 0.128), "Rail", 0.0008),
             plate((0.004, 0.0145, 0.05), (0.040, 0.0165, 0.128), "Rail", 0.0008), plate((0.002, -0.0165, 0.124), (0.042, 0.0165, 0.130), "Rail", 0.001), tube([[0.018, 0, 0.128], [0.012, 0, 0.180]], 0.011, 10, "Rail")]
        del th
        out.append(join(w).moved(turn_, (x, y, 0.0)))
    return join(out)


def spikes():
    """Wires against pigeons along the parapet, in lengths of a third of a metre; the birds have won in two places."""
    out = []
    r = rng(23)
    for i in range(24):
        x0 = -21.6 + 0.335 * i
        if i in (4, 5, 13):
            continue
        yaw, y0 = r.normal(0, 1.5) + (14 if i == 12 else 0), -8.125 + r.normal(0, 0.004)
        M = turn("z", yaw)
        q = [plate((-0.16, -0.011, 0.0), (0.16, 0.011, 0.003), "Rail", 0.0006)]
        for k in range(9):
            x = -0.145 + 0.036 * k
            for a in ((-42, 0, 42) if k % 2 else (-62, -20, 24)):
                if r.random() < 0.06:
                    continue
                b = math.radians(a + r.normal(0, 4))
                fold = r.random() < (0.5 if i in (3, 6, 14) else 0.04)
                e = np.array([x + r.normal(0, 0.004), 0.112 * math.sin(b), 0.112 * math.cos(b)])
                if fold:
                    e = np.array([x + r.normal(0, 0.05), 0.07 * np.sign(b + 0.01), 0.02])
                q.append(tube(np.array([[x, 0, 0.002], [(x + e[0]) / 2, e[1] * 0.5, e[2] * (0.5 if not fold else 1.4)], e]), 0.0008, 3, "Rail"))
        out.append(join(q).moved(M, (x0, y0, 1.10)))
    return join(out)


def car_bars():
    """What holds the car: four bars of the deck that came up behind its back axle as it went over."""
    out = []
    r = rng(31)
    for i, (y, up) in enumerate(((-5.92, 0.60), (-5.55, 0.74), (-5.12, 0.56), (-4.86, 0.68))):
        P = np.array([[0.45, y, -0.06], [0.95, y + 0.01, -0.06], [1.16, y + r.normal(0, 0.02), 0.02], [1.27, y + r.normal(0, 0.03), 0.22], [1.22, y + r.normal(0, 0.04), 0.43], [1.02, y + r.normal(0, 0.05), up * 0.86],
                      [0.80, y + r.normal(0, 0.08), up], [0.62, y + r.normal(0, 0.10), up * 0.88]])
        out.append(tube(sag(K.G.spline(P, 34), "C") + [0, 0, 0.03], 0.0085, 9, "Bar"))
    return join(out)


def chalk():
    from td_garage_maps import CHALK
    out = []
    for i, (x, y, lx, ly) in enumerate(CHALK.values()):
        V = np.array([[x - 0.2, y - 0.2, 0.0022], [x + lx + 0.2, y - 0.2, 0.0022], [x + lx + 0.2, y + ly + 0.2, 0.0022], [x - 0.2, y + ly + 0.2, 0.0022]])
        uv = np.array([[0, i / 2], [1, i / 2], [1, (i + 1) / 2], [0, (i + 1) / 2]])
        T = np.array([[0, 1, 2], [0, 2, 3]])
        out.append(Part(V, T, "Chalk", uv=uv[T]))
    return join(out)


def tags():
    """Sheets a hair off the walls: name, the wall's x or y, which axis it looks along and where, the middle along the wall and its height."""
    from td_garage_maps import TAGS
    out = []
    for name, axis, at, sg, mid, z, tilt in (("KEZ", "y", 4.20, -1, -30.05, 0.95, 4), ("TASH", "x", -10.20, -1, 4.62, 0.48, -2), ("PRICE", "x", -26.60, 1, 4.86, 1.93, 1), ("WOZ", "x", -10.20, -1, -6.62, 0.74, -3),
                                             ("CRACK1", "y", 7.45, -1, -6.02, 1.09, 0), ("CRACK2", "y", 7.45, -1, -5.98, 0.92, 2), ("CRACK3", "y", 7.45, -1, -6.00, 0.75, -2)):
        x0, y0, x1, y1, w = TAGS[name]
        h = w * (y1 - y0) / (x1 - x0)
        a = math.radians(tilt)
        c = np.array([[-w / 2, h / 2], [w / 2, h / 2], [w / 2, -h / 2], [-w / 2, -h / 2]]) @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        # u runs to the reader's right: for somebody who looks along +y that is -x, along -x it is +y
        right = {("y", -1): (-1, 0), ("y", 1): (1, 0), ("x", 1): (0, -1), ("x", -1): (0, 1)}[axis, sg]
        off = at + sg * 0.0025
        V = np.array([[(off if axis == "x" else mid) + right[0] * p, (off if axis == "y" else mid) + right[1] * p, z + q] for p, q in c])
        uv = np.array([[x0 + 3, y0 + 3], [x1 - 3, y0 + 3], [x1 - 3, y1 - 3], [x0 + 3, y1 - 3]]) / [2048, 1024]
        T = np.array([[0, 1, 2], [0, 2, 3]])
        n = np.cross(V[1] - V[0], V[2] - V[0])
        if n @ (np.array([sg, 0, 0]) if axis == "x" else np.array([0, sg, 0])) < 0:
            T = T[:, ::-1]
        out.append(Part(V, T, "Tags", uv=uv[T]))
    return join(out)


def cap(at, look, R, deep, slot, n=36, m=9, rim=0.0):
    """A shallow dome of glass or plastic whose middle looks along `look`."""
    z = unit(np.asarray(look, float))
    x = unit(np.cross([0, 0, 1.0], z))
    y = np.cross(z, x)
    a, s = np.linspace(0, math.tau, n + 1)[:-1], np.linspace(0, 1, m)
    V = [np.asarray(at, float) + z * deep]
    for q in s[1:]:
        V += list(np.asarray(at, float) + z * deep * (1 - q * q) + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * R * q)
    T = [[0, 1 + j, 1 + (j + 1) % n] for j in range(n)]
    for k in range(m - 2):
        b, c = 1 + n * k, 1 + n * (k + 1)
        for j in range(n):
            j2 = (j + 1) % n
            T += [[b + j, c + j, c + j2], [b + j, c + j2, b + j2]]
    V, T = np.array(V), np.array(T)
    g = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) @ z < 0
    T[g] = T[g][:, ::-1]
    return Part(V, T, slot, angle=60.0)


def watchers():
    """At the ramp's top a round mirror for whoever comes the other way, and a camera that has not seen anything since the tube below it was new."""
    out = []
    c, look = np.array([-30.62, -3.12, 1.82]), unit(np.array([0.80, 0.55, -0.16]))
    out.append(cap(c + look * 0.012, look, 0.292, 0.062, "Mirror"))
    out.append(cap(c, -look, 0.300, 0.085, "Batten"))
    x = unit(np.cross([0, 0, 1.0], look))
    y = np.cross(look, x)
    a = np.linspace(0, math.tau, 49)
    out.append(tube(c + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * 0.300 + look * 0.008, 0.011, 8, "RedPlastic", caps=False))
    out.append(tube(K.G.spline(np.array([c - look * 0.07, c - look * 0.17, c - look * 0.20 + [0, 0, 0.10], [-30.80, -3.23, 2.16]]), 18), 0.017, 10, "Rail"))
    out.append(plate((-30.88, -3.31, 2.145), (-30.72, -3.15, 2.152), "Rail", 0.0015))
    # the camera, under a rib over the lane, its cable hanging out of the back
    p, d = np.array([-24.3, 2.45, 2.02]), unit(np.array([-0.86, 0.42, -0.30]))
    s = unit(np.cross([0, 0, 1.0], d))
    u = np.cross(d, s)
    M = np.stack([d, s, u], 1)
    out.append(plate((-0.15, -0.045, -0.040), (0.13, 0.045, 0.040), "Batten", 0.006).moved(M, p))
    out.append(plate((-0.17, -0.052, 0.040), (0.19, 0.052, 0.047), "Batten", 0.003).moved(M, p))
    out.append(tube(p + np.array([[0.13, 0, 0], [0.175, 0, 0]]) @ M.T, 0.026, 16, "Cable"))
    out.append(cap(p + M @ [0.175, 0, 0], d, 0.021, 0.006, "Mirror", 18, 5))
    out.append(tube(K.G.spline(np.array([p + [0, 0, 0.03], p + [0.01, 0, 0.12], [-24.29, 2.45, 2.262]]), 10), 0.011, 10, "Rail"))
    out.append(tube([[-24.29, 2.45, 2.246], [-24.29, 2.45, 2.256]], 0.045, 16, "Rail"))
    out.append(tube(hanging(p + M @ [-0.15, 0, -0.01], [-24.05, 3.38, 2.215], 0.16, 22, 6), 0.0042, 6, "Cable"))
    return join(out)


def letters():
    """The name over the ramp's mouth, steel letters 62 cm high on pins, put up in 1971. One A has gone and left its pins, the R beside it hangs by one."""
    bpy = K.G.bpy_()
    font = bpy.data.fonts.load("/usr/share/fonts/truetype/adf/GilliusADF-Bold.otf")
    r = rng(61)
    h, deep, face = 0.62, 0.055, -31.2 - 0.045                       # their backs stand 4.5 cm off the wall
    text = "KEEL STREET CAR PARK"
    adv, glyph, out = {}, {}, []
    for ch in sorted(set(text) - {" "}):
        cu = bpy.data.curves.new("t", "FONT")
        cu.font, cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.resolution_u = font, ch, 1.0, 0.030, 0.004, 5
        ob = bpy.data.objects.new("t", cu)
        bpy.context.scene.collection.objects.link(ob)
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        me.calc_loop_triangles()
        V = np.array([v.co for v in me.vertices])
        T = np.array([t.vertices for t in me.loop_triangles])
        glyph[ch] = (V, T)
        adv[ch] = V[:, 0].max()
        bpy.data.objects.remove(ob)
    s = h / (glyph["E"][0][:, 1].max() - glyph["E"][0][:, 1].min())
    width = sum(adv[c] * s + 0.085 if c != " " else 0.34 for c in text)
    x = -2.0 - width / 2
    seen = 0
    for i, ch in enumerate(text):
        if ch == " ":
            x += 0.34
            continue
        V, T = glyph[ch]
        w = adv[ch] * s
        P = np.stack([-V[:, 2] / 0.034 * deep / 2 - deep / 2, V[:, 0] * s, V[:, 1] * s], 1)      # up and to the right for whoever looks along +x
        q = P[T]
        if np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() < 0:
            T = T[:, ::-1]
        gone = ch == "A" and seen == 0
        seen += ch == "A"
        p = Part(P, T, "Letters", angle=32.0)
        at = np.array([face, x, 3.07])
        if not gone:
            if i == text.index("R", 12):                             # the R of CAR: it turned round its upper left pin
                pin = np.array([0, 0.05, h * 0.92])
                p = p.moved(np.eye(3), -pin).moved(turn("x", 21.0), pin + [-0.01, 0, -0.02])
            out.append(p.moved(at=at + [r.normal(0, 0.002), 0, r.normal(0, 0.003)]))
        for a, b in ((0.05, h * 0.92), (w - 0.05, h * 0.92), (0.05, 0.05), (w - 0.05, 0.05)):
            out.append(tube([[face - (0.03 if gone else -0.002), x + a, 3.07 + b], [-31.195, x + a, 3.07 + b]], 0.006, 6, "Rail"))
        x += w + 0.085
    print("letters from y %.2f to %.2f" % (-2.0 - width / 2, x))
    return join(out)


def pieces():
    return {"SM_Garage_Rails": rails, "SM_Garage_Strip": batten, "SM_Garage_Strip_Hung": hung, "SM_Garage_Pipes": pipes, "SM_Garage_EdgeRope": edge_rope, "SM_Garage_Pegs": pegs,
            "SM_Garage_ColumnBars": column_bars, "SM_Garage_StairLamp": stair_lamp, "SM_Garage_StairGlass": stair_glass, "SM_Garage_Lime": lime, "SM_Garage_Joint": joint, "SM_Garage_Gully": gully,
            "SM_Garage_Trolley": trolley, "SM_Garage_Chalk": chalk, "SM_Garage_Spikes": spikes, "SM_Garage_CarBars": car_bars, "SM_Garage_Tags": tags, "SM_Garage_Watchers": watchers, "SM_Garage_Letters": letters}


# ------------------------------------------------------------------ drops
def drops():
    """Where water lets go: along deck D's broken edge, the flap's lower end, deck C's edge, and at the straws. Made for the street's M_TD_RainDrips (blender/td_rain_drips.py):
    two quads a place, all four corners at the start; UV0 the corner, UV1 (fall in cm / 4000, random), UV2 (0 the drop or 1 its hit, random)."""
    import os
    from td_garage_maps import WEEP, drips
    r = rng(90)
    P, H = [], []

    def add(x, y, z):
        c, b = float(edge_x("C", y)), float(edge_x("B", y))
        fall = z if x < c - 0.12 and z > 0.3 else z + K.STOREY if x < b - 0.10 else 36.0
        P.append((x, y, z))
        H.append(max(0.4, fall))

    def along(n, f):
        spots = r.uniform(-7.4, 7.4, max(3, n // 5))                  # it gathers at a few low places
        for i in range(n):
            f(float(np.clip(spots[r.integers(len(spots))] + r.normal(0, 0.05) if r.random() < 0.6 else r.uniform(-7.4, 7.4), -7.4, 7.4)))
    along(120, lambda y: add(edge_x("D", y) + r.uniform(-0.02, 0.10), y, float(sag(np.array([[edge_x("D", y), y, -0.62]]), "D")[0, 2]) + K.STOREY))
    along(70, lambda y: add(edge_x("C", y) + r.uniform(0.0, 0.10), y, -0.70))
    for _ in range(34):
        add(0.10 + r.uniform(-0.05, 0.05), r.uniform(1.9, 6.4), -0.42)
    for k, (x0, y0, x1, y1, n) in enumerate(WEEP):
        q, _ = drips(x0, y0, x1, y1, n, 300 + k)
        for x, y in q[r.random(len(q)) < 0.30]:
            z = float(ceiling_z(np.array([x]), np.array([y]))[0]) - 0.06
            P.append((x, y, z))
            H.append(z)
    p, h = np.array(P), np.array(H) * 100.0
    m = len(p)
    rnd = r.random((m, 2))
    corner = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    V, U = [], [[], [], []]
    for kind in (0, 1):
        s = np.ones(m, bool) if kind == 0 else h < 1500.0
        n = int(s.sum())
        off = np.stack([(corner[:, 0] - 0.5) * 0.02, np.zeros(4), (corner[:, 1] - 0.5) * 0.02], 1)
        V.append(((p[s] * [1, -1, 1])[:, None] + off[None]).reshape(-1, 3))
        U[0].append(np.tile(np.stack([corner[:, 0], 1.0 - corner[:, 1]], 1), (n, 1)))
        U[1].append(np.stack([h[s] / 4000.0, 1.0 - rnd[s, 0]], 1).repeat(4, axis=0))
        U[2].append(np.stack([np.full(n, float(kind)), 1.0 - rnd[s, 1]], 1).repeat(4, axis=0))
    V = np.concatenate(V)
    bpy = K.G.bpy_()
    me = bpy.data.meshes.new("SM_Garage_Drops")
    me.from_pydata(V.tolist(), [], np.arange(len(V)).reshape(-1, 4).tolist())
    for i in range(3):
        me.uv_layers.new(name="UV%d" % i).data.foreach_set("uv", np.concatenate(U[i]).astype(np.float32).ravel())
    ob = bpy.data.objects.new("SM_Garage_Drops", me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.get("Drops") or bpy.data.materials.new("Drops"))
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(K.G.OUT, "SM_Garage_Drops.fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE",
                             use_triangles=True, use_tspace=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
    print("SM_Garage_Drops: %d places, %d triangles, falls %.1f to %.1f m" % (m, len(V) // 2, h.min() / 100, h.max() / 100))


if __name__ == "__main__":
    want = sys.argv[1:]
    for name, make in pieces().items():
        if not want or any(w in name for w in want):
            export(name, make())
    if not want or "Drops" in want:
        drops()
