"""THE DROP - the rock of mission 4.2 "The Sump": 230 m of flooded passage in limestone that a river has worn.

  python3 blender/sump42/td_sump42_rock.py [Rock_00 Rock_05 ...]         writes export/sump42/SM_Sump42_Rock_*.fbx; unreal/Python/td_ue_sump42_rock.py brings them into the engine

The course and the free room come from unreal/Setup/m42_passage.json, never from here. Everything is thought in the passage's own coordinates: s along it, u to the right of the middle, v up from the
middle (metres). There the beds of the limestone lie nearly level, two sets of joints cut through them with a fixed direction in the world, and the water has eaten the soft beds further back than the
hard ones. What stands outside of the free room is written down as four reliefs (left wall, right wall, roof, floor); one field is made of them, the surface is cut out of the field and only then bent
into the world. So no rock can stand in the free room, except the noses for the line and the pillar, which the file asks for.

What a point carries: UV 0 s (within 24 m) and u, UV 1 q, the height in the pile of beds, and a code (0 to 0.9: how much more silt lies here; 1 to 2: a stone from
the river and its tint; 3: wood; below 0: a face that broke today), UV 2 the
direction and the slope of the passage in radians; the colour: hollow or edge, silt, gravel, manganese.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.environ.get("TD_SUMP42_OUT", os.path.join(ROOT, "export", "sump42"))
sys.path.insert(0, os.path.join(HERE, "..", "garage"))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import td_garage_lib as G  # noqa: E402

F = np.float32
rng = np.random.default_rng
TAU = 2 * math.pi
WRAP = 24.0                                                          # every tile of the material goes into this length a whole number of times


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(a):
    a = np.asarray(a, float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def f_(P, cell, seed, octaves=3, gain=0.5):
    """Noise from about -1 to 1."""
    P = np.asarray(P)
    return G.fbm(P.reshape(-1, 3).astype(F), cell, seed, octaves, gain).reshape(P.shape[:-1])


def dish(P, cell, seed):
    """Hollows side by side with soft edges between them, as running water leaves them: 1 in the middle of each, about 0 at the edges."""
    P = np.asarray(P)
    a = G.cells(P.reshape(-1, 3).astype(F), cell, seed)[0].reshape(P.shape[:-1])
    return np.clip(1 - (a / 0.72) ** 2, -0.35, 1)


def hash01(*k):
    x = np.uint32(2166136261)
    with np.errstate(over="ignore"):
        for q in k:
            x = (np.asarray(x, np.uint32) ^ np.asarray(q).astype(np.int64).astype(np.uint32)) * np.uint32(16777619)
            x = x ^ (x >> np.uint32(13))
            x = x * np.uint32(1540483477)
            x = x ^ (x >> np.uint32(15))
    return x.astype(np.float64) / 4294967296.0


# ------------------------------------------------------------------ the passage as the rules have it
with open(os.path.join(ROOT, "unreal", "Setup", "m42_passage.json"), encoding="utf-8") as _f:
    RULES = json.load(_f)
RS = np.array([q["s"] for q in RULES["rings"]], float)
AT, RIGHT, UP = (np.array([q[k] for q in RULES["rings"]], float) for k in ("at", "right", "up"))
WIDE, HIGH = (np.array([q[k] for q in RULES["rings"]], float) for k in ("w", "h"))
END = float(RS[-1])
PILLAR, TIES = RULES["pillars"][0], RULES["ties"]


def along(a, s):
    s = np.asarray(s, float)
    return np.interp(s, RS, a) if a.ndim == 1 else np.stack([np.interp(s, RS, a[:, k]) for k in range(a.shape[1])], -1)


def frame(s):
    """Middle, direction, right, up at s; before the first and behind the last ring it goes straight on."""
    r = unit(along(RIGHT, s))
    p = along(UP, s)
    p = unit(p - r * (p * r).sum(-1, keepdims=True))
    t = np.cross(r, p)
    s = np.asarray(s, float)
    return along(AT, s) + t * (s - np.clip(s, 0.0, END))[..., None], t, r, p


def world(Q):
    a, _, r, p = frame(Q[:, 0])
    return a + r * Q[:, 1:2] + p * Q[:, 2:3]


def outside(s, u, v):
    """Metres outside of the free room (to first order; exactly 0 on its edge)."""
    w, h = along(WIDE, s), along(HIGH, s)
    a, b = np.abs(u) / w, np.abs(v) / h
    g = np.maximum(np.cbrt(a ** 3 + b ** 3), 0.05)
    return (g - 1) * g * g / np.maximum(np.sqrt((a * a / w) ** 2 + (b * b / h) ** 2), 1e-3)


def mud(s):
    """1 where one sees nothing and feels the rock: there it follows the free room closely."""
    return sm(86.0, 95.0, s) * sm(193.0, 185.0, s)


def most(s):
    return 0.62 - 0.39 * mud(s)


# ------------------------------------------------------------------ the pile of beds, and the joints
# from below: how thick (m), how far the water has eaten it back (0 to 1). q 0 is the bedding plane that the passage follows; the soft band under it is why there is a passage at all
def pile():
    up = [(0.36, 0.06), (0.09, 0.66), (0.40, 0.22), (0.12, 0.60), (0.30, 0.04), (0.16, 0.44), (0.09, 0.80), (0.46, 0.14), (0.20, 0.52), (0.11, 0.10), (0.33, 0.34)]
    down = [(0.30, 0.92), (0.16, 0.42), (0.36, 0.08), (0.12, 0.70), (0.42, 0.26), (0.10, 0.05), (0.18, 0.62), (0.50, 0.12), (0.14, 0.72), (0.40, 0.30)]
    g = rng(4201)
    while sum(t for t, _ in up) < 14.0:
        t = float(g.choice([g.uniform(0.09, 0.15), g.uniform(0.18, 0.34), g.uniform(0.36, 0.60)], p=[0.34, 0.40, 0.26]))
        up.append((t, float(np.clip(g.uniform(0.45, 0.9) if t < 0.16 else g.uniform(0.02, 0.5), 0, 1))))
    while sum(t for t, _ in down) < 9.0:
        t = float(g.choice([g.uniform(0.09, 0.15), g.uniform(0.18, 0.34), g.uniform(0.36, 0.60)], p=[0.34, 0.40, 0.26]))
        down.append((t, float(np.clip(g.uniform(0.45, 0.9) if t < 0.16 else g.uniform(0.02, 0.5), 0, 1))))
    q = np.concatenate([-np.cumsum([t for t, _ in down])[::-1], [0.0], np.cumsum([t for t, _ in up])])
    r = np.array([x for _, x in down][::-1] + [x for _, x in up])
    fine = [q[0]]                                                    # where a roof can come loose: at every bed, and inside the thicker ones
    for a, b in zip(q[:-1], q[1:]):
        n = max(1, int(round((b - a) / 0.105)))
        c = np.linspace(a, b, n + 1)[1:]
        c[:-1] += g.uniform(-0.022, 0.022, n - 1)
        fine += list(c)
    return q, r, np.array(fine)


BEDS, EATEN, SHEETS = pile()
# two sets of upright joints: the azimuth of what stands square on them; small ones that only part the beds into blocks, and great ones that the water has opened
AZIMUTH = np.radians([66.0, -27.0])


def planes(seed, near, far):
    g, c = rng(seed), [-120.0]
    while c[-1] < 320.0:
        c.append(c[-1] + g.uniform(near, far))
    return np.array(c)


SMALL = [planes(4211, 0.9, 3.6), planes(4212, 0.7, 2.8)]
GREAT = [planes(4213, 9.0, 21.0), planes(4214, 10.0, 24.0)]


def squares(P):
    """How far a place is along the two directions square to the joints."""
    return [P[..., 0] * math.cos(a) + P[..., 1] * math.sin(a) for a in AZIMUTH]


# ------------------------------------------------------------------ the reliefs
ST, UT, VT = 0.02, 0.02, 0.01                                        # their grids
S = np.arange(0, int(round((END + 1.0) / ST)) + 1) * ST
U = np.arange(-210, 211) * UT
V = np.arange(-290, 291) * VT


def look(img, s, x, x0, dx):
    """An image over (s, x) read between its points."""
    a, b = (np.asarray(s, F) / ST).astype(F), ((np.asarray(x, F) - x0) / dx).astype(F)
    n = a.size
    if not n:
        return np.zeros(a.shape, F)
    k = max(1, int(math.ceil(n / 30000)))                            # cv2.remap takes pictures of less than 32768 points a side
    m = int(math.ceil(n / k))
    aa, bb = np.zeros(k * m, F), np.zeros(k * m, F)
    aa[:n], bb[:n] = a.ravel(), b.ravel()
    return cv2.remap(img, bb.reshape(k, m), aa.reshape(k, m), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).ravel()[:n].reshape(a.shape)


def flat3(a, b, c=0.0):
    a, b = np.broadcast_arrays(a, b)
    return np.stack([a, b, np.full(a.shape, c)], -1)


def notch(P, seed):
    """How deep the great joints cut in at a place: a slot with worn lips that opens and closes along the joint, here and there widened to a pocket."""
    out = np.zeros(P.shape[:-1])
    a, b = squares(P)
    for k, (t, r) in enumerate(((a, b), (b, a))):
        c = GREAT[k]
        i = np.clip(np.searchsorted((c[1:] + c[:-1]) / 2, t), 0, len(c) - 1)
        deep, wide = 0.24 + 0.40 * hash01(i, k, seed), 0.13 + 0.17 * hash01(i, k, seed + 1)
        n = f_(np.stack([r, i * 7.3, np.full(r.shape, 3.0 * k)], -1), 1.3, 4221 + k, 3)
        t = np.abs(t - c[i] + 0.05 * f_(np.stack([r, i * 5.1, np.full(r.shape, 1.0)], -1), 0.9, 4223 + k, 2))
        wide = wide * (1.0 + 0.55 * n)
        out = np.maximum(out, deep * np.clip(0.80 + 0.9 * n, 0.15, 1.25) * np.clip(1 - t / wide, 0, 1) ** 0.85)
    return out


def ledges(P, run, q, seed, dq, dr, gone=0.13, apart=0.34):
    """How far the water has eaten a wall back, bed by bed (0 to about 0.55 m). P: the wall's line in plan (n, 2), run: metres along it (n), q: heights in the pile of beds (n, m); dq, dr: steps of the two.
    gone: how many of the blocks have fallen out, apart: how much one block differs from the next."""
    nb, thick = len(BEDS) - 1, np.diff(BEDS)
    k = np.clip(np.searchsorted(BEDS, q) - 1, 0, nb - 1)
    x = (q - BEDS[k]) / thick[k]
    i1, i2 = (np.searchsorted(SMALL[j], y) for j, y in enumerate(squares(P)))
    kk = np.arange(nb)
    block = hash01(i1[:, None], i2[:, None], kk[None], seed + 5)                              # each block of each bed has its own place, a hand's breadth further out or in
    slow = np.stack([f_(flat3(run, 40.0 * j + 7.0 * seed), 4.6, 4241, 2) for j in kk], 1)
    lost = hash01(i1[:, None], i2[:, None], kk[None], seed + 11) < gone                        # and here and there one has fallen out
    worn = 0.30 + 0.70 * sm(-0.30, 0.30, f_(flat3(run, 90.0 + 5.0 * seed), 9.0, 4245, 2))      # in places the water has smoothed all of it away
    eat = np.clip(0.32 + worn[:, None] * (EATEN[None] - 0.32 + 0.44 * slow + apart * (block - 0.5)) + 0.42 * lost, 0, 1)
    eat = ndi.gaussian_filter1d(eat, 0.032 / dr, axis=0)
    nose = (2 * x - 1) ** 4                                          # worn round: a hard bed swells in its middle, a soft one is a hollow
    room = 0.05 * np.minimum(thick[k] / 0.25, 1.0)
    return 0.035 + 0.50 * np.take_along_axis(eat, k, 1) ** 1.15 + room * nose * np.where(EATEN[k] < 0.42, 1.0, -1.0)


def reliefs():
    """Metres outside of the free room's edge: walls (sideways, over s and v), roof and floor (up and down, over s and u); and how the beds lie, where silt lies, where manganese."""
    w, h, m = along(WIDE, S)[:, None], along(HIGH, S)[:, None], mud(S)[:, None]
    cap = most(S)[:, None]
    amp = 1 - 0.62 * m
    A, T, R, _ = frame(S)
    steep = sm(0.10, 0.24, np.abs(T[:, 2]))[:, None]
    # how the beds lie: they rise and fall slowly against the passage, lean a little across it, and are not quite even
    lift = 0.46 * f_(flat3(S, 0.0), 46.0, 4231, 2) + 0.10 * f_(flat3(S, 5.0), 9.0, 4232, 2)
    lean = 0.075 * f_(flat3(S, 9.0), 31.0, 4233, 2)
    s2, u2 = np.broadcast_arrays(S[:, None], U[None])
    plan = A[:, None, :2] + R[:, None, :2] * u2[..., None]
    LIFT = lift[:, None] + lean[:, None] * u2 + 0.030 * f_(np.concatenate([plan, np.zeros(plan.shape[:2] + (1,))], -1), 2.4, 4234, 3)
    sq = squares(plan)
    pb = [np.searchsorted(SMALL[k], x) for k, x in enumerate(sq)]
    gb = [np.searchsorted(GREAT[k], x) for k, x in enumerate(sq)]
    LIFT = LIFT + 0.30 * (hash01(gb[0], 41) - 0.5) + 0.16 * (hash01(gb[1], 43) - 0.5)      # along the great joints the rock has slipped a hand's breadth
    J = notch(plan, 4240)

    # ---- the walls
    walls = []
    roots = [ways(i)[:4] for i in range(len(TIES))]                      # where a nose stands the rock comes forward to the edge of the free room
    for side in (-1, 1):
        e = side * (w[:, 0] + 0.22)
        PW = A[:, :2] + R[:, :2] * e[:, None]
        lw = np.array([np.interp(x, U, row) for x, row in zip(np.clip(e, U[0], U[-1]), LIFT)])
        q = V[None] + lw[:, None]
        E = ledges(PW, S, q, side, VT, ST)
        b = np.abs(V[None]) / h
        low = np.where(V[None] < 0, 1.0, 1 - 0.45 * sm(0.10, 0.55, V[None] / h))              # the lower side is undercut, the upper less
        big = np.stack(np.broadcast_arrays(S[:, None], V[None] * 1.3, 11.0 * side), -1)
        E = 0.80 * E * low + 0.24 * np.clip(f_(big, 4.4, 4242, 2) + 0.18, -0.25, 1.0) + 0.07 * f_(big, 1.5, 4243, 3)
        jw = notch(PW, 4240)
        E = E + 0.72 * jw[:, None] * (0.6 + 0.4 * sm(-0.6, 0.8, V[None] / h))
        E = E * amp
        if side < 0:                                                 # in the slot beside the pillar the wall stays where the rules have it
            E = E * (1 - 0.88 * sm(1.6, 0.6, np.abs(S[:, None] - PILLAR["s"]) - PILLAR["long"]))
        E = E * sm(1.0, 0.80, b)
        for way, _, _, at in roots:
            if way == "wall" and at[1] * side > 0:
                E = E * (1 - 0.90 * np.exp(-((S[:, None] - at[0]) / 0.60) ** 2 - ((V[None] - at[2]) / 0.34) ** 2))
        E = cap - smax(cap - E, 0.0 * E, 0.08)
        E = ndi.gaussian_filter(E.astype(F), (0.022 / ST, 0.013 / VT))
        walls.append(np.maximum(E, 0.012).astype(F))

    # ---- the roof: it comes loose at the sheets of the limestone, in plates that the joints have cut out
    a = np.abs(U[None]) / w
    vb = h * np.cbrt(np.clip(1 - a ** 3, 0, 1))
    plate = hash01(pb[0], pb[1], 77)
    plate = np.where(plate < 0.46, 0.0, np.where(plate < 0.74, 0.10, 0.24)) * (0.7 + 0.6 * hash01(pb[0], pb[1], 78))
    P3 = flat3(s2, u2)
    up = 0.020 + amp * (0.055 + 0.075 * f_(P3, 2.6, 4251, 3) + plate)
    t = vb + np.maximum(up, 0.015)
    sheet = SHEETS[np.clip(np.searchsorted(SHEETS, t + LIFT), 0, len(SHEETS) - 1)] - LIFT
    roof = 0.88 * sheet + 0.12 * t - vb
    mid = 0.42 * w * f_(flat3(S, 21.0), 11.0, 4252, 2)[:, None]        # a half tube in the roof, where the first water ran
    tube = sm(-0.10, 0.22, f_(flat3(S, 25.0), 16.0, 4253, 2))[:, None] * np.sqrt(np.clip(1 - ((U[None] - mid) / (0.21 + 0.06 * f_(flat3(S, 27.0), 2.0, 4254, 2)[:, None])) ** 2, 0, 1)) * 0.20
    dome = np.zeros(s2.shape)
    g = rng(4255)
    for c in np.arange(3.0, END, 2.9):
        c, r = c + g.uniform(-1.2, 1.2), g.uniform(0.18, 0.46)
        x, y = c, g.uniform(-0.62, 0.62) * float(along(WIDE, c))
        i = slice(max(0, int((x - 0.7) / ST)), max(1, int((x + 0.7) / ST)))
        d = np.hypot((s2[i] - x) * 0.8, u2[i] - y) / r
        dome[i] = np.maximum(dome[i], r * g.uniform(0.45, 0.85) * np.sqrt(np.clip(1 - d ** 2, 0, 1)))
    roof = roof + amp * smax(smax(J * 1.0, tube, 0.05), dome, 0.05)
    roof = roof * sm(0.90, 0.62, a)
    for way, _, _, at in roots:
        if way == "roof":
            roof = roof * (1 - 0.90 * np.exp(-((s2 - at[0]) / 0.50) ** 2 - ((u2 - at[1]) / 0.45) ** 2))
    roof = np.minimum(roof, 0.055 + 0.24 * np.maximum(S[:, None], 0))       # at the beginning no air can stand under it
    roof = cap - smax(cap - roof, 0.0 * roof, 0.08)
    roof = np.maximum(ndi.gaussian_filter(roof.astype(F), (0.024 / ST, 0.024 / UT)), 0.012)

    # ---- the floor: ledges of rock, and silt that fills what lies between them
    n1, n2 = f_(P3, 4.6, 4261, 3), f_(P3, 1.5, 4262, 3)
    t = vb + 0.03 + amp * np.clip(0.17 + 0.24 * n1 + 0.10 * n2 + 0.55 * plate - 0.10 * steep, 0.0, 0.6)
    sheet = -(SHEETS[np.clip(np.searchsorted(SHEETS, -t + LIFT) - 1, 0, len(SHEETS) - 1)] - LIFT)
    ledge = 0.85 * sheet + 0.15 * t
    bank = 0.36 * sm(0.35, 1.0, a) * (0.45 + 1.0 * f_(flat3(s2, np.sign(u2) * 9.0), 6.5, 4263, 2)) * h
    fill = h + amp * (0.075 + 0.17 * f_(P3 * [1, 0.7, 1], 4.2, 4264, 3) + 0.14 * steep) + 0.012 * f_(P3, 0.55, 4265, 3) - bank + 0.05 * m
    depth = smin(ledge, fill, 0.03)
    silt = sm(-0.015, 0.045, ledge - fill)
    floor = (depth - vb) * sm(1.0, 0.93, a)
    for way, _, _, at in roots:
        if way == "floor":
            k = np.exp(-((s2 - at[0]) / 0.45) ** 2 - ((u2 - at[1]) / 0.40) ** 2)
            floor, silt = floor * (1 - 0.85 * k), silt * (1 - k)
    cf = np.minimum(cap * 1.05, 0.62)
    floor = cf - smax(cf - floor, 0.0 * floor, 0.08)
    floor = np.maximum(ndi.gaussian_filter(floor.astype(F), (0.022 / ST, 0.022 / UT)), 0.012)

    black = np.clip(0.55 + 1.5 * f_(P3, 5.0, 4271, 3) + 0.9 * J, 0, 1) * sm(-0.05, 0.25, f_(flat3(S, 61.0), 17.0, 4272, 2))[:, None]
    return dict(left=walls[0], right=walls[1], roof=roof.astype(F), floor=floor.astype(F), lift=LIFT.astype(F), silt=silt.astype(F), black=black.astype(F))


REL = None


def rel():
    global REL
    if REL is None:
        REL = reliefs()
    return REL


# the lid over the bank and the bottom of the pool, metres in the world: x, z
LID = np.array([(-14.0, -8.0, -7.0, -4.5, -2.0, -0.9, -0.2, 0.35, 0.8, 1.7, 2.1, 2.83, 9.0), (4.55, 3.42, 3.22, 2.86, 2.56, 2.44, 2.10, 1.02, 0.50, 0.00, -0.045, -0.095, -0.095)])
POOL = np.array([(-1.0, 0.0, 0.42, 0.90, 1.12, 1.55, 1.75, 1.95, 2.32, 3.0, 9.0), (0.10, 0.0, -0.23, -0.53, -0.98, -1.18, -1.62, -1.98, -2.36, -2.52, -9.0)])


def pool_floor(x, y):
    """Under water in front of the bank: gravel first, then ledges of rock down to the first ring."""
    P = np.stack([x, y, 0 * x], -1)
    n = 0.16 * f_(P, 1.7, 4401, 2) * sm(0.55, 1.1, x)                  # where he puts his face in it lies as deep as the rules want it
    return np.interp(x + n, *POOL) + 0.020 * f_(P, 0.8, 4402, 2) * sm(0.3, 1.2, x)


def height(s, u, v):
    """q: the height in the pile of beds."""
    return v + look(rel()["lift"], s, u, U[0], UT)


def field(s, u, v, small=1.0):
    """Positive in the water, negative in the rock, near its surface about in metres."""
    r = rel()
    s, u, v = (np.asarray(x, float) for x in (s, u, v))
    w, h = along(WIDE, s), along(HIGH, s)
    a, b = np.abs(u) / w, np.abs(v) / h
    d0 = outside(s, u, v)
    ub, vb = w * np.cbrt(np.clip(1 - b ** 3, 0, 1)), h * np.cbrt(np.clip(1 - a ** 3, 0, 1))
    side = np.where(u < 0, look(r["left"], s, v, V[0], VT), look(r["right"], s, v, V[0], VT))
    wall = np.where(b < 0.985, ub + side - np.abs(u), -1.0)
    roof = np.where(a < 0.985, np.minimum(vb + look(r["roof"], s, u, U[0], UT) - v, v + 0.5 * vb), -1.0)
    floor = np.where(a < 0.985, np.minimum(vb + look(r["floor"], s, u, U[0], UT) + v, 0.5 * vb - v), -1.0)
    P = np.stack([s, u, v], -1)
    water = 0.045 * dish(P * [0.62, 1.0, 1.0] + 0.05 * f_(P, 0.5, 4283, 2)[..., None], 0.40, 4281) - 0.018 + 0.010 * f_(P, 0.26, 4282, 3)
    rock = smax(wall, roof, 0.05) + small * water * (1 - 0.35 * mud(s))
    f = smax(rock, floor + small * 0.4 * water * (1 - look(r["silt"], s, u, U[0], UT)), 0.05)
    f = np.maximum(f, 0.008 - d0)
    m = s < 0.8
    if m.any():                                                      # before the first ring: the lid and the floor of the pool, which are given in the world
        W = world(np.stack([s[m], u[m], v[m]], -1))
        g = smin(f[m], np.interp(W[:, 0], *LID) - W[:, 2] + 0.5 * small * water[m] * sm(2.4, 1.2, W[:, 0]), 0.05)
        g = smin(g, W[:, 2] - pool_floor(W[:, 0], W[:, 1]), 0.06)
        f[m] = np.where(s[m] >= 0, np.maximum(g, 0.008 - d0[m]), g)
    return np.maximum(f, -0.4)


# ------------------------------------------------------------------ what stands in the free room: the noses for the line, the pillar
def ray(s, u, v, d, far=2.4):
    """From a place in the water along the direction d (s, u, v): how far to the rock."""
    t = np.arange(0, far, 0.01)
    f = field(s + t * d[0], u + t * d[1], v + t * d[2])
    k = np.argmax(f < 0)
    return float(t[k]) if f[k] < 0 else far


BORDER = 18.48                                                       # a whole number of both steps


def ways(i):
    """Out of which side the nose of a tie grows, how far that is, and of what kind it is."""
    t, g = TIES[i], rng(4301 + i)
    s, u, v = float(t["s"]), float(t["u"]), float(t["v"])
    w, h = float(along(WIDE, s)), float(along(HIGH, s))
    ub, vb = w * np.cbrt(1 - (abs(v) / h) ** 3), h * np.cbrt(1 - (abs(u) / w) ** 3)
    far = {"wall": ub - abs(u), "floor": vb + v}
    way = "wall" if far["wall"] <= 1.45 * far["floor"] else "floor"      # never out of the roof: whatever hangs there reads as a stalactite
    g.random()
    kind = {"wall": ("blade", "eye", "eye", "blade"), "floor": ("blade", "eye", "blade")}[way]
    return way, kind[int(g.integers(len(kind)))], far[way], np.array([s, u, v]), g


class Nose:
    """What the line is tied to. Its axis x runs from the place that the rules name (x 0) into the rock, y lies along the bed or the joint that it is a rest of, z across it."""

    def __init__(self, i):
        self.way, self.kind, _, self.at, g = ways(i)
        d = np.array({"wall": (0.0, -1.0 if self.at[1] < 0 else 1.0, 0.0), "roof": (0.0, 0.0, 1.0), "floor": (0.0, 0.0, -1.0)}[self.way])
        lean = np.array([g.uniform(-0.28, 0.28), 0.0, g.uniform(-0.12, 0.10)]) if self.way == "wall" else np.array([g.uniform(-0.22, 0.22), g.uniform(-0.16, 0.16), 0.0])
        close = abs(self.at[0] - BORDER * round(self.at[0] / BORDER)) < 1.0      # a piece ends near by: nothing of the nose may reach into the next one
        x = unit(d + lean * [0.2 if close else 1.0, 1, 1])
        y = np.array([1.0, 0.0, g.uniform(-0.10, 0.10)]) if self.way == "wall" else np.array([math.cos(a := g.uniform(-0.7, 0.7) * (0.2 if close else 1.0) + (1.55 if close else 0.0)), math.sin(a), 0.0])
        y = unit(y - x * (x @ y))
        self.axes = np.stack([x, y, np.cross(x, y)])
        self.long = min(ray(*self.at, x), 2.0)
        self.bow, self.hook, self.seed = g.uniform(0.04, 0.10) * g.choice([-1, 1]), g.uniform(0.05, 0.12) * g.choice([-1, 1]), 4400 + 10 * i
        self.wide = g.uniform(0.36, 0.50) * min(1.0, 0.45 + 0.6 * self.long)
        wide = max(0.45, 1.25 * self.wide + 0.26)                      # the box has to hold all of it, and the hollow with which it grows out of the wall
        P = np.array([self.at + x * a + y * b * wide * (0.42 if a < 0 else 1.0) + self.axes[2] * c * (0.24 if a < 0 else 0.46) for a in (-0.20, self.long + 0.42) for b in (-1, 1) for c in (-1, 1)])
        self.box = np.stack([P.min(0) - 0.04, P.max(0) + 0.04])

    def __call__(self, s, u, v):
        P = np.stack([s, u, v], -1) - self.at
        x, y, z = P @ self.axes[0], P @ self.axes[1], P @ self.axes[2]
        t = np.clip(x / self.long, 0, 1.25)
        near = sm(0.0, 0.30, t)                                       # at the tie itself it is worn even
        L = np.stack([x, y, z], -1)
        y = y - self.bow * np.sin(math.pi * np.clip(t, 0, 1)) - self.hook * sm(0.0, 0.35, t) + 0.030 * f_(L * [1, 0, 0] + [0, 7, 0], 0.30, self.seed + 5, 2) * near
        z = z - 0.045 * f_(L * [1, 0.4, 0], 0.55, self.seed + 6, 2) * near
        n = (0.022 * f_(L, 0.30, self.seed, 3) + 0.016 * (0.35 - dish(L * [0.7, 1, 1], 0.19, self.seed + 1))) * (0.18 + 0.82 * near) + 0.004 * f_(L, 0.07, self.seed + 2, 2)
        th = 0.031 + 0.030 * t + 0.050 * t ** 3
        g = np.where(y > 0, 1.0, 0.74)                                # one flank steeper than the other, both of them broken in bays
        edge = (0.040 * f_(L * [1, 0, 0] + np.where(y > 0, 3.0, 9.0)[..., None] * [0, 1, 0], 0.26, self.seed + 7, 3) + 0.020 * f_(L * [1, 0.3, 0], 0.09, self.seed + 8, 2)) * sm(0.02, 0.30, t)
        if self.kind == "blade":                                     # a waist where the line goes round, beyond it the broken end
            b = 0.041 + (self.wide - 0.041) * t ** 1.05 * g + 0.032 * sm(0.0, -0.07, x) + edge
            d = smax((np.abs(y) - b) * 0.86, -(x + 0.105 + 0.35 * (y + 0.01)), 0.018)
        else:                                                        # the water has eaten a hole through it: the line goes through and round what is left at x 0
            b = 0.100 + (self.wide - 0.090) * t ** 0.72 * g + edge
            d = smax((np.abs(y) - b) * 0.86, -(x + 0.036 - 1.1 * (y + 0.015) ** 2 / 0.125 + 0.10 * y), 0.040)
            a = np.arctan2(y + 0.012, x - 0.118)
            hole = np.hypot((x - 0.118) / 0.076, (y + 0.012 - 0.22 * (x - 0.118)) / 0.058) * (1 + 0.13 * np.sin(2 * a + self.seed) + 0.08 * np.sin(5 * a))
            d = smax(d, (1 - hole) * 0.062, 0.018)
            if self.long > 0.6:                                       # and is about to eat a second one
                two = np.hypot((x - 0.118 - 0.30 * self.long) / 0.085, (y - 0.10) / 0.048) * (1 + 0.15 * np.sin(3 * a + 1))
                d = smax(d, (1 - two) * 0.050, 0.020)
        return smax(d, np.abs(z) - th, 0.030) + n


def pillar(s, u, v):
    """A slab that the water has left standing, with the same beds in it as the walls."""
    q = height(s, u, v)
    k = np.clip(np.searchsorted(BEDS, q) - 1, 0, len(EATEN) - 1)
    x = (q - BEDS[k]) / np.diff(BEDS)[k]
    P = np.stack([s, u, v], -1)
    soft = EATEN[k] * (1 - (2 * x - 1) ** 4) + 0.30 * (2 * x - 1) ** 4
    back = 0.010 + 0.048 * soft + 0.016 * f_(P * [1, 1, 0.5], 0.75, 4321, 3) + 0.010 * dish(P, 0.17, 4322)
    end = 0.02 + 0.24 * soft + 0.20 * np.abs(f_(P * [0, 1, 1] + [np.sign(s[0] - PILLAR["s"]) * 3, 0, 0], 0.65, 4323, 3)) + 0.10 * np.cos(np.clip(v, -1, 1) * 2.2) ** 2      # its ends are eaten back further, most where the soft beds are
    a, b = np.abs(s - PILLAR["s"]) / np.maximum(PILLAR["long"] - end, 0.5), np.abs(u - PILLAR["u"] - 0.012 * f_(P * [1, 0, 1], 0.9, 4324, 2)) / (PILLAR["wide"] - 0.012 - np.clip(back, 0.0, 0.085))
    g = (np.maximum(a, 0) ** 4 + b ** 4) ** 0.25                      # blunt like the pier of a bridge
    return np.where(b > a, (g - 1) * PILLAR["wide"], (g - 1) * min(PILLAR["long"], 0.6))


NOSES = None


def noses():
    global NOSES
    if NOSES is None:
        NOSES = [Nose(i) for i in range(len(TIES))]
    return NOSES


def standing():
    """(box, distance to the solid, how softly it grows out of the rock)"""
    p = PILLAR
    h = float(along(HIGH, p["s"]))
    out = [(np.array([[p["s"] - p["long"] - 0.30, p["u"] - p["wide"] - 0.24, -h - 0.45], [p["s"] + p["long"] + 0.30, p["u"] + p["wide"] + 0.30, h + 0.45]]), pillar, 0.10)]
    return out + [(n.box, n, 0.11) for n in noses()]


# ------------------------------------------------------------------ from the field to a skin
def grid(ax, fun, far=0.95):
    """The field at the points of a grid; it is asked only near the edge of the free room, the rest is water or rock anyway."""
    g = np.empty([len(a) for a in ax], F)
    m = max(1, 260000 // (len(ax[1]) * len(ax[2])))                    # so many slices at a time: this machine is small
    for i in range(0, len(ax[0]), m):
        s, u, v = (x.ravel() for x in np.meshgrid(ax[0][i:i + m], ax[1], ax[2], indexing="ij"))
        d = outside(s, u, v)
        o = np.where(d < 0, 0.4, -0.4).astype(F)
        q = ((d > -0.10) | (s < 0.8)) & (d < far) if far else np.ones(len(d), bool)      # before the first ring lid and bottom stand inside of it
        o[q] = np.clip(fun(s[q], u[q], v[q]), -0.4, 0.4)
        g[i:i + m] = o.reshape(g[i:i + m].shape)
    return g


THIN = 0.04


def stout(g, step, r=THIN):
    """Without what is thinner than 2 r: a lip or a fin that has no body looks like paper."""
    rock = g < 0
    core = ndi.distance_transform_edt(rock).astype(F) * step > r + 0.5 * step
    far = ndi.gaussian_filter(ndi.distance_transform_edt(~core).astype(F) * step, 0.8) - (r + 1.1 * step)
    return np.where(rock & (far > 0), np.minimum(far, 0.4), g).astype(F)


def cut(g, ax):
    """Where the field is 0; the triangles look into the water by the rule of the right hand. Also the cell that each of them lies in."""
    from skimage import measure
    V, T, _, _ = measure.marching_cubes(g, 0.0, allow_degenerate=False)
    P = V[T]
    cell = np.floor(P.mean(1)).astype(np.int32)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    k = np.linspace(0, len(T) - 1, min(len(T), 5000)).astype(int)
    c = P[k].mean(1) + unit(n[k]) * 0.4
    d = ndi.map_coordinates(g, c.T, order=1) - ndi.map_coordinates(g, (P[k].mean(1) - unit(n[k]) * 0.4).T, order=1)
    if (d > 0).mean() < 0.5:
        T = T[:, ::-1]
    return np.stack([ax[i][0] + V[:, i] * (ax[i][1] - ax[i][0]) for i in range(3)], 1), T, cell


def tidy(V, T, keep=None):
    if keep is not None:
        T = T[keep]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    used, inv = np.unique(T, return_inverse=True)
    return V[used], inv.reshape(-1, 3), used


def one_skin(V, T, least=400):
    """Without the crumbs: what hangs together in fewer triangles than that goes."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n, c = connected_components(coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(len(V), len(V))), directed=False)
    size = np.bincount(c[T[:, 0]], minlength=n)
    return tidy(V, T, size[c[T[:, 0]]] >= least)[:2]


def rim(T):
    """The edges that belong to one triangle only."""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    a = np.sort(e, 1)
    _, i, n = np.unique(a[:, 0].astype(np.int64) << 32 | a[:, 1], return_index=True, return_counts=True)
    return e[i[n == 1]]


def on_line(P, A, B):
    """The nearest place on the pieces of line A-B to each point."""
    out, off = np.empty_like(P), np.empty(len(P))
    d = B - A
    l2 = np.maximum((d ** 2).sum(1), 1e-18)
    for i in range(0, len(P), 400):
        p = P[i:i + 400, None]
        t = np.clip(((p - A[None]) * d[None]).sum(2) / l2[None], 0, 1)
        c = A[None] + t[..., None] * d[None]
        e = ((p - c) ** 2).sum(2)
        k = e.argmin(1)
        out[i:i + 400] = c[np.arange(len(k)), k]
        off[i:i + 400] = np.sqrt(e[np.arange(len(k)), k])
    return out, off


def onto(V, T, at, V2, T2, eps=2e-5):
    """The finer skin (V, T) meets the coarser one (V2, T2) in the plane at = (axis, value): its rim there is laid on the other's, so that there is no gap. Gives back which points were moved."""
    ax, x = at
    r, r2 = rim(T), rim(T2)
    r = r[(np.abs(V[r, ax] - x) < eps).all(1)]
    r2 = r2[(np.abs(V2[r2, ax] - x) < eps).all(1)]
    k = np.unique(r)
    if not len(k) or not len(r2):
        return k, 0.0
    p, off = on_line(V[k], V2[r2[:, 0]], V2[r2[:, 1]])
    V[k] = p
    return k, float(off.max())


def thinner(V, T, fixed, share):
    """Fewer triangles where the rock is even; the fixed points stay where they are."""
    import bpy
    if share >= 1:
        return V, T
    me = bpy.data.meshes.new("t")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(F).ravel())
    me.loops.add(3 * len(T))
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(ob)
    free = np.ones(len(V), bool)
    free[fixed] = False
    ob.vertex_groups.new(name="free").add(np.flatnonzero(free).tolist(), 1.0, "REPLACE")
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio, d.vertex_group, d.use_collapse_triangulate = share, "free", True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    W, L = np.empty(3 * len(m.vertices), F), np.empty(len(m.loops), np.int32)
    m.vertices.foreach_get("co", W)
    m.loops.foreach_get("vertex_index", L)
    e.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return tidy(W.reshape(-1, 3).astype(float), L.reshape(-1, 3))[:2]


class Skin:
    """A piece of rock in the passage's coordinates with what its points need to know, all of it read off the grid that it was cut from."""

    def __init__(self, ax, g):
        self.ax, self.g = ax, g
        self.step = ax[0][1] - ax[0][0]

    def read(self, a, V):
        return ndi.map_coordinates(a, ((V - [x[0] for x in self.ax]) / self.step).T, order=1, mode="nearest")

    def learn(self, V):
        """Normal (in the passage's axes), hollow or edge (0.5 flat), how open (0 to 1)."""
        g, h = self.g, self.step
        soft = ndi.gaussian_filter(g, 0.8)
        n = np.stack([self.read(soft, V + d) - self.read(soft, V - d) for d in np.eye(3) * 0.8 * h], 1)
        n = unit(n)
        c = np.clip(g, -0.16, 0.16)
        c1, c2 = ndi.gaussian_filter(c, 0.05 / h), ndi.gaussian_filter(c, 0.14 / h)
        cav = np.clip(0.5 + 9.0 * self.read(c1 - c, V) + 6.5 * self.read(c2 - c, V), 0, 1)
        far = ndi.distance_transform_edt(g > 0).astype(F) * h
        shut = np.zeros(len(V))
        for d, k in ((0.10, 0.30), (0.25, 0.35), (0.55, 0.35)):
            shut += k * np.clip(1 - self.read(far, V + n * d) / d, 0, 1)
        return n, cav, np.clip(1 - shut, 0, 1)


FINE, COARSE = 0.04, 0.06
START = -0.96                                                        # the first piece begins a little before the first ring, so that its nose stands in one piece


def step_of(i):
    return COARSE if 5 <= i <= 9 else FINE


def span(i):
    return (START if i == 0 else i * BORDER, (i + 1) * BORDER)


def axes(s0, s1, step, pad=5):
    k0, k1 = int(round(s0 / step)), int(round(s1 / step))
    x = np.linspace(max(s0, 0), s1, 200)
    w, h = float(along(WIDE, x).max()) + 0.74, float(along(HIGH, x).max()) + 0.74
    ku, kv = int(math.ceil(w / step / 12)) * 12, int(math.ceil(h / step / 12)) * 12
    return [np.arange(k0 - pad, k1 + pad + 1) * step, np.arange(-ku, ku + 1) * step, np.arange(-kv, kv + 1) * step]


def passage(i, share=(0.40, 0.42)):
    """One piece of about 18 m: the skin in the passage's coordinates, with its normals and what it knows."""
    step, (s0, s1) = step_of(i), span(i)
    ax = axes(s0, s1, step)
    g = stout(grid(ax, field), step)
    V, T, cell = cut(g, ax)
    k0, k1 = 5, len(ax[0]) - 1 - 5
    keep = (cell[:, 0] >= k0) & (cell[:, 0] < k1)
    fine = []
    k = int(round(step / 0.0134)) if step < 0.05 else 4
    for box, solid, soft in standing():
        if box[1, 0] < s0 or box[0, 0] > s1:
            continue
        lo = [int(math.floor((box[0, j] - ax[j][0]) / step)) for j in range(3)]
        hi = [int(math.ceil((box[1, j] - ax[j][0]) / step)) for j in range(3)]
        lo, hi = [max(a, 6 if j == 0 else 1) for j, a in enumerate(lo)], [min(b, len(ax[j]) - 1 - (6 if j == 0 else 1)) for j, b in enumerate(hi)]      # never as far as the plane where the next piece begins
        inside = np.all([(cell[:, j] >= lo[j]) & (cell[:, j] < hi[j]) for j in range(3)], axis=0)
        keep &= ~inside
        fine.append((lo, hi, solid, soft))
    skins = []
    V0, T0, _ = tidy(V, T, keep)
    V0, T0 = one_skin(V0, T0)
    edge = np.unique(rim(T0))
    big = Skin(ax, g)
    gap = 0.0
    for lo, hi, solid, soft in fine:
        bx = [ax[j][0] + np.arange(lo[j] * k - 6, hi[j] * k + 7) * (step / k) for j in range(3)]
        fun = lambda s, u, v, c=solid, e=soft: smin(field(s, u, v), c(s, u, v), e)      # noqa: E731
        gf = grid(bx, fun, None)
        v, t, c = cut(gf, bx)
        ok = np.all([(c[:, j] >= 6) & (c[:, j] < len(bx[j]) - 1 - 6) for j in range(3)], axis=0)
        v, t, _ = tidy(v, t, ok)
        v, t = one_skin(v, t, 300)
        moved = []
        for j in range(3):
            for m in (lo[j], hi[j]):
                a, off = onto(v, t, (j, ax[j][0] + m * step), V0, T0)
                moved.append(a)
                gap = max(gap, off)
        moved = np.unique(np.concatenate(moved))
        v, t = thinner(v, t, np.unique(np.concatenate([moved, np.unique(rim(t))])), share[1])
        skins.append((Skin(bx, gf), v, t))
    V1, T1 = thinner(V0, T0, edge, share[0])
    skins.insert(0, (big, V1, T1))
    if step == FINE and step_of(max(i - 1, 0)) != step or step == FINE and i < 11 and step_of(i + 1) != step:      # the neighbour is coarser: its rim counts
        for x, there in ((s0, i > 0 and step_of(i - 1) != step), (s1, i < 11 and step_of(i + 1) != step)):
            if not there:
                continue
            m = int(round(x / COARSE))
            ax2 = [np.arange(m - 7, m + 8) * COARSE] + axes(*span(i - 1 if x == s0 else i + 1), COARSE)[1:]
            v2, t2, c2 = cut(stout(grid(ax2, field), COARSE), ax2)
            v2, t2, _ = tidy(v2, t2, c2[:, 0] == (6 if x == s0 else 7))
            a, off = onto(V1, T1, (0, x), v2, t2)
            gap = max(gap, off)
    out = []
    for sk, v, t in skins:
        n, cav, open_ = sk.learn(v)
        out.append(dict(V=v, T=t, N=n, cav=cav, open=open_))
    if gap > 0.06:
        print("   ERROR: something stands out of its fine box in piece %d" % i, flush=True)
    print("   piece %d: %d + %s triangles, the rims were at most %.0f mm apart" % (i, len(T1), [len(p["T"]) for p in out[1:]], gap * 1000), flush=True)
    return out


# ------------------------------------------------------------------ slabs that have come off the roof, and other loose stones
def block(L, B, H, seed, sides=(5, 8), worn=0.010, rough=1.0):
    """A field: a slab L x B x H with broken sides, its middle at the origin. Its lower face is a bedding plane, the upper one where it tore."""
    g = rng(seed)
    n = int(g.integers(*sides))
    a = np.sort((np.arange(n) + g.uniform(-0.30, 0.30, n)) / n * TAU + g.uniform(0, TAU))
    d = np.stack([np.cos(a), np.sin(a), g.uniform(-0.28, 0.28, n)], 1)
    far = np.sqrt((L / 2 * np.cos(a)) ** 2 + (B / 2 * np.sin(a)) ** 2) * g.uniform(0.86, 1.02, n)
    N = np.concatenate([unit(d), unit([[g.uniform(-0.05, 0.05), g.uniform(-0.05, 0.05), 1.0], [g.uniform(-0.03, 0.03), g.uniform(-0.03, 0.03), -1.0]])])
    far = np.concatenate([far, [H / 2, H / 2]])

    def f(x, y, z):
        P = np.stack([x, y, z], -1)
        k = P @ N.T - far
        side = k[..., :n].max(-1) + rough * (0.030 * f_(P * [1, 1, 0.5], 0.16, seed + 1, 3) + 0.006 * f_(P, 0.05, seed + 2, 2))
        top = k[..., n] + rough * (0.014 * f_(P * [1, 1, 0], 0.30, seed + 3, 3) + 0.004 * f_(P, 0.06, seed + 4, 2))
        low = k[..., n + 1] + rough * 0.006 * f_(P * [1, 1, 0], 0.40, seed + 5, 2)
        return smax(smax(top, low, worn), side, worn)
    return f


def solid(f, size, step, share):
    """The skin of a loose thing whose field is negative inside; its triangles look out."""
    ax = [np.arange(-int(math.ceil((a / 2 + 0.05) / step)), int(math.ceil((a / 2 + 0.05) / step)) + 1) * step for a in size]
    x, y, z = np.meshgrid(*ax, indexing="ij")
    g = np.clip(f(x, y, z), -0.3, 0.3).astype(F)
    for a in range(3):                                               # closed even where a corner should reach the end of the grid
        e = np.moveaxis(g, a, 0)
        e[0], e[-1] = np.maximum(e[0], step / 4), np.maximum(e[-1], step / 4)
    V, T, _ = cut(g, ax)
    V, T = one_skin(V, T, 60)
    V, T = thinner(V, T, np.zeros(0, int), share)
    n, cav, open_ = Skin(ax, g).learn(V)
    return dict(V=V, T=T, N=n, cav=cav, open=open_)


def fallen(i):
    """Slabs on the floor of a piece: most of them where the free room leaves space, along the sides, half in the silt."""
    s0, s1 = span(i)
    if step_of(i) != FINE:
        return []
    g, out = rng(4500 + i), []
    ties = np.array([t["s"] for t in TIES])
    for k in range(110):
        if len(out) >= 19:
            break
        big = g.random() < 0.30
        L = g.uniform(0.45, 0.95) if big else g.uniform(0.12, 0.38)
        B, H = L * g.uniform(0.55, 0.9), float(np.clip(L * g.uniform(0.10, 0.26), 0.035, 0.15))
        s = g.uniform(max(s0, 0.6) + 0.6, s1 - 0.6)
        w = float(along(WIDE, s))
        u = g.choice([-1, 1]) * g.uniform(0.45, 0.97) * w
        if np.abs(ties - s).min() < 0.7:
            continue
        v = np.arange(0.0, -2.6, -0.01)
        f = field(np.full(v.shape, s), np.full(v.shape, u), v)
        m = np.flatnonzero(f < 0)
        if not len(m):
            continue
        z = float(v[m[0]])                                           # the floor there
        e = 0.12
        du, ds = [(ray(s + a, u + b, z + 0.35, (0, 0, -1))) for a, b in ((0, e), (e, 0))], ray(s, u, z + 0.35, (0, 0, -1))
        up = unit(np.array([(du[1] - ds) / e, (du[0] - ds) / e, 1.0]) + g.normal(0, 0.10, 3) * [1, 1, 0])
        a = g.uniform(0, TAU)
        x = unit(np.cross([math.sin(a), -math.cos(a), 0.0], up))
        M = np.stack([x, np.cross(up, x), up], 1)
        p = solid(block(L, B, H, 4600 + 100 * i + 10 * k), (L * 1.55, B * 1.55, H * 1.6), 0.0125 if L < 0.4 else 0.02, 0.34)
        c = np.array([s, u, z]) + up * H * g.uniform(0.02, 0.42)
        V = p["V"] @ M.T + c
        for _ in range(12):                                          # never into the free room
            into = -outside(V[:, 0], V[:, 1], V[:, 2]).min()
            if into <= -0.006:
                break
            c = c - [0, 0, into + 0.012]
            V = p["V"] @ M.T + c
        air = field(V[:, 0], V[:, 1], V[:, 2])
        if into > -0.006 or (air > 0).mean() < 0.30:
            continue
        keep = (air > -0.03)[p["T"]].any(1)                            # what lies deep in the silt nobody sees
        V2, T2, used = tidy(V, p["T"], keep)
        out.append(dict(V=V2, T=T2, N=(p["N"] @ M.T)[used], cav=p["cav"][used], open=np.clip(p["open"][used] * sm(-0.02, 0.09, field(V2[:, 0], V2[:, 1], V2[:, 2])) ** 0.5, 0.15, 1), loose=1.0))
    return out


PEBBLES = None


def pebbles(n=9):
    """Stones that a river has rolled round: skins of the size 1, coarse enough for hundreds of them."""
    global PEBBLES
    if PEBBLES is None:
        PEBBLES = []
        for k in range(n):
            g = rng(4700 + k)
            r, e = np.array([0.5, g.uniform(0.34, 0.45), g.uniform(0.22, 0.36)]), g.uniform(2.0, 2.7)
            f = lambda x, y, z, r=r, e=e, k=k: ((np.abs(x / r[0]) ** e + np.abs(y / r[1]) ** e + np.abs(z / r[2]) ** e) ** (1 / e) - 1) * r[2] + 0.075 * f_(np.stack([x, y, z], -1), 0.85, 4710 + k, 2)      # noqa: E731
            PEBBLES.append(solid(f, (1.0, 1.0, 0.9), 0.055, 0.085))
    return PEBBLES


def turned(g, up, tilt=0.25):
    """A random turn about the direction up, leaning a little."""
    z = unit(np.asarray(up, float) + g.normal(0, tilt, 3))
    a = g.uniform(0, TAU)
    x = unit(np.cross([math.sin(a), -math.cos(a), 0.05], z))
    return np.stack([x, np.cross(z, x), z], 1)


def lag(i):
    """Small stones that lie where the water has let them fall: under the walls, in the joints."""
    s0, s1 = span(i)
    if step_of(i) != FINE:
        return []
    g, out = rng(4800 + i), []
    P = pebbles()
    heap = [(g.uniform(max(s0, 0) + 0.8, s1 - 0.8), g.choice([-1, 1]) * g.uniform(0.55, 0.96), g.uniform(0.2, 0.7)) for _ in range(9)]
    for c, a, wide in heap:
        for _ in range(int(g.integers(10, 24))):
            s = float(np.clip(c + g.normal(0, wide), max(s0, 0) + 0.2, s1 - 0.2))
            u = (a + g.normal(0, 0.12)) * float(along(WIDE, s))
            d = float(np.clip(g.lognormal(math.log(0.042), 0.5), 0.018, 0.13))
            z = -ray(s, u, 0.0, (0, 0, -1), 2.8)
            p = P[int(g.integers(len(P)))]
            M = turned(g, (0, 0, 1))
            V = p["V"] @ M.T * d + [s, u, z + d * g.uniform(0.02, 0.22)]
            if float(field(s, u, z + 0.03)) < 0 or outside(V[:, 0], V[:, 1], V[:, 2]).min() < 0.004:
                continue
            out.append(dict(V=V, T=p["T"], N=p["N"] @ M.T, cav=p["cav"], open=np.clip(0.45 + 0.8 * (p["V"] @ M.T)[:, 2] + 0.2, 0.2, 1), loose=1.0))
    return out


# ------------------------------------------------------------------ what a point knows, and the file
DIM = 0.10                                                           # less than this in the colour's red means that no light comes there at all: only the ends of the world have it


def facts(p, wrap):
    """World place and normal, the texture's places and the colour of the points of a part that lies in the passage's coordinates."""
    V, n = p["V"], p["N"]
    a, t, r, up = frame(V[:, 0])
    W = a + r * V[:, 1:2] + up * V[:, 2:3]
    N = unit(t * n[:, :1] + r * n[:, 1:2] + up * n[:, 2:3])
    q = height(V[:, 0], V[:, 1], V[:, 2])
    low = V[:, 2] < 0
    silt = np.zeros(len(V)) if "loose" in p else look(rel()["silt"], V[:, 0], V[:, 1], U[0], UT) * low
    black = look(rel()["black"], V[:, 0], V[:, 1], U[0], UT) * (V[:, 2] > 0)
    uv = [np.stack([V[:, 0] - wrap, V[:, 1]], 1), np.stack([q, 0.9 * mud(V[:, 0])], 1), np.stack([np.arctan2(t[:, 1], t[:, 0]), np.arcsin(np.clip(t[:, 2], -1, 1))], 1)]
    return dict(V=W, T=p["T"], N=N, uv=uv, col=np.stack([np.maximum(p["cav"] * (0.25 + 0.75 * p["open"]), DIM), silt, 0 * q, black], 1))


def write(name, parts):
    """parts: V in metres in Unreal's axes (x, y to the right, z up), T that look out by the rule of the right hand, N, uv: three sets as Unreal shall read them, col."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = np.cumsum([0] + [len(p["V"]) for p in parts])
    V, T = np.concatenate([p["V"] for p in parts]) * [1.0, -1.0, 1.0], np.concatenate([p["T"] + k for p, k in zip(parts, o)])[:, ::-1].astype(np.int32)
    N = np.concatenate([p["N"] for p in parts]) * [1.0, -1.0, 1.0]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.round(V, 5).astype(F).ravel())
    me.loops.add(3 * len(T))
    me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.update(calc_edges=True)
    for k in range(3):
        a = np.concatenate([p["uv"][k] for p in parts]).astype(float)
        a = np.round(np.stack([a[:, 0], 1.0 - a[:, 1]], 1), 5)        # the import turns the second number round
        me.uv_layers.new(name="UV%d" % k).data.foreach_set("uv", a[T.ravel()].astype(F).ravel())
    c = np.round(np.clip(np.concatenate([p["col"] for p in parts]), 0, 1) * 255) / 255
    me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER").data.foreach_set("color", c[T.ravel()].astype(F).ravel())
    me.materials.append(bpy.data.materials.new("Rock"))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set_from_vertices((np.round(N * 512) / 512).tolist())
    ob = bpy.data.objects.new("SM_Sump42_" + name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(OUT, exist_ok=True)
    f = os.path.join(OUT, "SM_Sump42_%s.fbx" % name)
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR", path_mode="STRIP")
    lo, hi = V.min(0), V.max(0)
    print("SM_Sump42_%s: %d triangles, x %.2f to %.2f, y %.2f to %.2f, z %.2f to %.2f m, %.1f MB" % (name, len(T), lo[0], hi[0], -hi[1], -lo[1], lo[2], hi[2], os.path.getsize(f) / 1e6), flush=True)
    if os.environ.get("TD_SUMP42_KEEP"):                             # for a look at it without the engine
        o = np.cumsum([0] + [len(p["V"]) for p in parts])
        np.savez(os.path.join(os.environ["TD_SUMP42_KEEP"], name + ".npz"), V=np.concatenate([p["V"] for p in parts]).astype(F), T=np.concatenate([p["T"] + k for p, k in zip(parts, o)]).astype(np.int32),
                 N=np.concatenate([p["N"] for p in parts]).astype(F), C=c.astype(F), uv=np.stack([np.concatenate([p["uv"][k] for p in parts]) for k in range(3)], 1).astype(F))


def rock(i):
    parts = passage(i) + fallen(i) + lag(i)
    s0, s1 = span(i)
    wrap = WRAP * round((s0 + s1) / 2 / WRAP)
    bad = np.concatenate([outside(*p["V"][p["V"][:, 0] >= 0].T) for p in parts[:1] + parts[1 + sum(1 for b, _, _ in standing() if b[1, 0] >= s0 and b[0, 0] <= s1):]])
    far = outside(*parts[0]["V"].T)
    print("   piece %d: nearest to the free room %.0f mm outside of it, half of it nearer than %.2f m, all of it than %.2f m; %d slabs" % (i, bad.min() * 1000, np.median(far), far.max(), len(parts) - len([p for p in parts if "loose" not in p])), flush=True)
    write("Rock_%02d" % i, [facts(p, wrap) for p in parts])


if __name__ == "__main__":
    which = sys.argv[1:] or ["Rock_%02d" % i for i in range(12)]
    for n in which:
        if n.startswith("Rock_"):
            rock(int(n[5:]))
