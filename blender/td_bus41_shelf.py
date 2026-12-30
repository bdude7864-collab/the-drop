"""THE DROP - mission 1.4 "Bus 41": the shelf of rubble the night bus came to rest on, 57 to 62 m down, and what lies on it.

    blender -b --factory-startup -P blender/td_bus41_shelf.py -- export         mesh and positions, to export/bus41
    blender -b --factory-startup -P blender/td_bus41_shelf.py -- place          positions alone
    blender -b --factory-startup -P blender/td_bus41_shelf.py -- render <name>  review pictures, to review/q

A shoulder of limestone stands out of the wall; on it lies what came down with Halloran Road: earth, brick, asphalt, kerbs,
cars. Along the wall runs a strip that one can stand on (the rope comes down there); from it the rubble falls 24 degrees to the
lip, and in that slope the bus has cut its bed: its nose hangs over the lip, a slab of road holds its tail.

Everything is worked out in the shelf's own frame: t metres along the wall (to the right when one looks out of it), n metres out
of the wall, z the level's height. FRAME, BUS and SPOTS are what unreal/Python/td_ue_bus41.py needs; they go into
TD_Bus41_Shelf.json together with the stones ("batches" as in TD_Hole_Rocks.json: Unreal cm; roll, pitch, yaw; scale).
The mesh carries what M_Hole_Ground wants (see td_hole_walls.py), so it is the same ground as the wall behind it.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_hole_shape as S  # noqa: E402

BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "export", "bus41")

A = math.radians(126.0)                                                  # where on the wall (Unreal's angle, 0 = +X, 90 = +Y)
WX, WY = 79.30 + 30.40 * math.cos(A), -31.26 + 30.40 * math.sin(A)       # Unreal metres: the wall behind the rope
NX, NY = -math.cos(A), -math.sin(A)                                      # out of the wall
TX, TY = math.cos(A - math.pi / 2), math.sin(A - math.pi / 2)            # along it
TB, NC, ZC = -6.0, 8.30, -59.50                                          # the bus's middle, on the ground under it
PITCH, ROLL = math.radians(24.0), math.radians(2.0)                      # nose down; its nearside a little lower
NB = 2.95                                                                # where the slope begins behind the bus
DEEP = 23.0                                                              # how far the rock under the shelf reaches down
# the wall at 58 m, from tools/td_wall_probe.py: angle, distance from the hole's middle (m)
WALL = ((92, 26.60), (96, 26.71), (100, 26.79), (104, 27.10), (108, 27.44), (112, 27.80), (116, 28.32), (120, 29.07), (124, 30.26), (128, 31.41), (132, 30.95),
        (136, 30.40), (140, 30.36), (144, 29.20), (148, 28.09), (152, 27.30), (156, 26.78), (160, 26.5))
_WT = np.array([r * math.cos(math.radians(a) - A + math.pi / 2) for a, r in WALL])[::-1]
_WN = np.array([30.40 - r * math.cos(math.radians(a) - A) for a, r in WALL])[::-1]
LIP = ((-15.5, 6.2), (-14.0, 7.6), (-12.4, 9.2), (-10.4, 11.0), (-8.4, 12.0), (-6.0, 12.15), (-3.6, 11.5), (-1.6, 10.1), (0.4, 8.6), (2.4, 7.3), (4.4, 6.2), (6.4, 5.3), (8.4, 4.6),
       (10.5, 4.2))


def smooth(a, b, x):
    return np.asarray(S.smooth(a, b, x), dtype=np.float64)


def curve(pts, t):
    """A soft curve through the points (cubic, no overshoot to speak of)."""
    x, y = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    m = np.gradient(y, x)
    t = np.asarray(t, float)
    k = np.clip(np.searchsorted(x, t) - 1, 0, len(x) - 2)
    h = x[k + 1] - x[k]
    u = np.clip((t - x[k]) / h, 0, 1)
    return ((1 + 2 * u) * (1 - u) ** 2 * y[k] + u * (1 - u) ** 2 * h * m[k] + u * u * (3 - 2 * u) * y[k + 1] + u * u * (u - 1) * h * m[k + 1])


def wall_n(t):
    return curve(list(zip(_WT, _WN)), t)


def lip_n(t):
    t = np.asarray(t, float)
    return curve(LIP, t) + 0.30 * S.gnoise(t / 2.3, 0 * t + 0.4, 901) + 0.13 * S.gnoise(t / 0.8, 0 * t + 0.7, 902)


def plane(t, n):
    """The ground the bus stands on."""
    return ZC - (n - NC) * math.tan(PITCH) + (t - TB) * math.tan(ROLL)


def bed(t, n):
    """1 under and beside the bus, 0 away from it."""
    return smooth(2.5, 1.45, np.abs(t - TB)) * smooth(NB - 0.5, NB + 0.4, n)


def way(t, n):
    """1 where one walks and works: the strip along the wall between the rope and the tail."""
    return smooth(-10.2, -8.6, t) * smooth(3.2, 1.6, t) * smooth(NB + 1.0, NB - 0.1, n)


def height(t, n, fine=True):
    t, n = np.asarray(t, float), np.asarray(n, float)
    nb = NB + 1.35 * smooth(-4.0, -1.0, t) + 0.5 * smooth(-7.8, -11.5, t)
    foot = plane(np.clip(t, -9.0, -3.0), 0 * n + NB)
    slope = foot - (n - nb) * math.tan(PITCH) * (1.0 - 0.10 * smooth(-3.5, 1.0, t))
    strip = foot + (nb - n) * 0.075
    k = 0.16
    z = -k * np.logaddexp(-slope / k, -strip / k)
    b, w = bed(t, n), way(t, n)
    free = (1.0 - 0.92 * b) * (1.0 - 0.62 * w)
    wn = wall_n(t)
    # what lies against the wall, and the two heaps at the ends
    z = z + smooth(2.1, 0.0, n - wn) * (0.22 + 0.95 * (1.0 - smooth(-12.2, -8.8, t) * smooth(4.4, 1.8, t)))
    z = z + 1.25 * smooth(2.6, 6.2, t) + 1.10 * smooth(-9.2, -14.0, t)
    z = z + 0.42 * S.fbm(t / 4.2, n / 4.2, 911, 3) * free
    # two berms along the bus: what it pushed aside
    d = np.abs(t - TB) - 1.95
    z = z + 0.30 * np.exp(-(d / 0.42) ** 2) * smooth(NB + 0.6, NB + 1.8, n) * (1.0 + 0.5 * S.gnoise(n / 1.3, t * 0 + 3.0, 912))
    lip = lip_n(t)
    z = z - 0.55 * smooth(1.3, 0.0, lip - n) ** 1.5
    if fine:
        lump = 0.24 * S.facets(t / 2.1, n / 2.1, 921, tilt=0.8) + 0.13 * S.facets(t / 0.85, n / 0.85, 922, tilt=0.9)
        lump = lump + 0.055 * S.fbm(t / 0.42, n / 0.42, 923, 3)
        z = z + (lump - 0.06) * (0.10 + 0.90 * free)
        # the ruts of its wheels, from where it slid
        for s in (-1.0, 1.0):
            g = np.exp(-((np.abs(t - TB - s * 1.02 - 0.05 * S.gnoise(n / 1.7, 0 * t + s, 913)) / 0.17) ** 4))
            z = z - 0.11 * g * smooth(NB - 0.1, NB + 0.5, n) * (0.75 + 0.35 * S.gnoise(n / 0.6, 0 * t + s, 914))
    return z


def to_world(t, n):
    """Unreal metres."""
    return WX + t * TX + n * NX, WY + t * TY + n * NY


def grids(step=0.062):
    """The whole skin as a grid: rows from inside the wall over the top, over the lip and down the rock to the wall again."""
    t = np.arange(-15.4, 10.4 + 1e-6, step)
    lip, wn = lip_n(t), wall_n(t)
    n0 = np.minimum(wn - 2.4, lip - 3.0)
    nt = int(round(float((lip - n0).max()) / step))
    nf = int(round(DEEP / (step * 1.15)))
    u = np.linspace(0, 1, nt + 1)[:, None]
    T = np.broadcast_to(t, (nt + 1, len(t)))
    N = n0 + (lip - n0) * u
    Z = height(T, N)
    top = dict(t=T, n=N, z=Z, d=lip - N, s=0 * N)
    # the front: straight down at first, then back to the wall
    v = (np.arange(1, nf + 1) / nf)[:, None]
    zl = Z[-1]
    back = wn - 1.6
    Tf = np.broadcast_to(t, (nf, len(t)))
    sag = v ** 1.55
    Nf = lip + (back - lip) * sag + 0.55 * np.sin(np.clip(v * 5.0, 0, 1) * math.pi) * smooth(0.5, 3.0, lip - wn)
    Zf = zl - DEEP * v * (0.55 + 0.45 * smooth(0.0, 5.0, lip - wn))
    blend = smooth(0.0, 1.4, zl - Zf)
    rock = 0.62 * S.planes(Tf / 2.7, Zf / 1.9, 931, tilt=0.9) + 0.24 * S.planes(Tf / 1.05, Zf / 0.8, 932, tilt=0.9)
    rock = rock + 0.10 * S.facets(Tf / 0.42, Zf / 0.36, 933) + 0.035 * S.fbm(Tf / 0.2, Zf / 0.2, 934, 2)
    beds = 0.26 * np.sign(S.gnoise(Zf / 1.15, 0.06 * Tf + 0.3, 935)) * np.abs(S.gnoise(Zf / 1.15, 0.06 * Tf + 0.3, 935)) ** 0.4
    Nf = Nf + (rock + beds - 0.05) * blend
    soil = 0.14 * S.facets(Tf / 0.8, Zf / 0.8, 936) * (1 - blend)
    Nf = Nf + soil
    front = dict(t=Tf, n=Nf, z=Zf, d=0 * Nf, s=zl - Zf)
    out = {k: np.concatenate([top[k], front[k]]) for k in top}
    out["nt"], out["blend"], out["rock"] = nt + 1, np.concatenate([0 * N, blend]), np.concatenate([0 * N, rock + beds])
    return out


def layers(g, step=0.062):
    """What the material reads: hollows, water, iron, black; the kind of ground."""
    T, N, Z, nt = g["t"], g["n"], g["z"], g["nt"]
    k = max(1, int(0.42 / step))

    def blur(a):
        return S.blur_r(S.blur_a(a.astype(np.float32), k), k)
    rise = np.concatenate([Z[:nt] - blur(Z[:nt]), 0.55 * (N[nt:] - blur(N[nt:]))])
    cav = np.clip(0.56 + 0.45 * rise / 0.085, 0, 1)
    wet = np.clip(0.30 + 0.45 * S.gnoise(T / 3.4, (N + Z) / 3.4, 941) + 0.35 * smooth(1.6, 0.2, N - wall_n(T)) * (g["s"] == 0) + 0.25 * bed(T, N), 0, 1)
    n1 = 0.6 * S.gnoise(T / 3.6, (N - Z) / 3.6, 942) + 0.4 * S.gnoise(T / 1.1, (N - Z) / 1.1, 943)
    L = 1.0 + 1.0 * smooth(0.30, 0.42, n1)                                                      # made ground, clay in patches
    L = L - smooth(-0.22, -0.40, n1)                                                            # river gravel (0), without clay round it
    near = smooth(1.5, 0.3, N - wall_n(T)) * (g["s"] == 0)
    b = smooth(0.42, 0.66, near + 0.4 * n1)
    L = L * (1 - b) - 0.35 * b                                                                  # and broken rock along the wall
    down = g["s"] - 1.1 - 1.0 * S.fbm(T / 1.6, Z / 1.6, 944, 3)
    f = smooth(-0.95, -0.45, down) * (g["s"] > 0)
    L = L * (1 - f) - smooth(-0.15, 0.15, down) * (g["s"] > 0)                                  # the front: gravel, then the rock itself
    iron = 0.35 * smooth(0.25, 0.7, S.gnoise(T / 2.2, Z / 5.0, 945))
    black = 0.6 * smooth(0.25, 0.75, S.gnoise(T / 1.3, Z / 9.0, 946)) * (g["s"] > 1.0)
    return cav, wet, iron, black, L


def shelf_mesh():
    import td_hole_walls as W
    g = grids()
    nr, nc = g["t"].shape
    X, Y = to_world(g["t"], g["n"])
    P = np.stack([X, -Y, g["z"]], -1).reshape(-1, 3)
    tris, _ = W.grid_faces(P, nr, nc, False)
    # rows go outwards, columns to the right: turned round, the top faces up and the front out of the wall
    a, b, c = P[tris[0]]
    k = tris[(tris[:, 0] // nc) < g["nt"] - 2]
    up = np.cross(P[k[:, 1]] - P[k[:, 0]], P[k[:, 2]] - P[k[:, 0]])[:, 2]
    if np.median(up) < 0:
        tris = tris[:, ::-1]
    cav, wet, iron, black, L = layers(g)
    col = np.stack([cav, wet, iron, black], -1).reshape(-1, 4)
    zero = 0 * g["t"]
    uvs = [np.stack([g["t"] + 40.0, -g["z"]], -1).reshape(-1, 2), np.stack([L, 0.37 + zero], -1).reshape(-1, 2), np.stack([zero, zero], -1).reshape(-1, 2)]
    return W.tile("SM_Bus41_Shelf", P, tris, W.corner_normals(P, tris), col, uvs)


# ------------------------------------------------------------------ what lies on it
RIM, HOLE, HC = "/Game/TheDrop/Environment/Rim/Meshes/", "/Game/TheDrop/Environment/Hole/Meshes/", "/Game/TheDrop/Environment/HalloranCourt/Meshes/"
CITY = "/Game/TheDrop/City/Meshes/"
# by hand: mesh, t, n, yaw (0 = out of the wall, + to the right), pitch (+ its far end up), roll, how far it is sunk (m, from its lowest point), scale
SET = [
    (RIM + "SM_Rim_Slab_C", -6.10, 1.72, 3, 17, -2, -0.02, 0.76),        # the one that holds the tail
    (RIM + "SM_Rim_Slab_A", -9.60, 2.75, 40, 9, 11, 0.24, 1.10),
    (RIM + "SM_Rim_Slab_B", -2.35, 5.10, 24, -30, 12, 0.22, 1.15),
    (RIM + "SM_Rim_Slab_E", 0.95, 5.35, -38, -21, -7, 0.18, 1.20),
    (RIM + "SM_Rim_Slab_G", -10.2, 5.70, 15, -33, -14, 0.30, 1.25),
    (RIM + "SM_Rim_Slab_F", -8.85, 8.10, -20, -26, 4, 0.12, 1.10),
    (RIM + "SM_Rim_Slab_H", -3.05, 8.60, 70, -14, -25, 0.16, 1.15),
    (RIM + "SM_Rim_Slab_D", -4.05, 2.10, 32, 3, 2, 0.05, 1.10),
    (RIM + "SM_Rim_Slab_A", 3.55, 4.70, 80, 48, -6, 0.45, 1.05),
    (RIM + "SM_Rim_Slab_C", -12.0, 7.40, -52, -38, 10, 0.40, 1.00),
    (HC + "SM_HC_Rubble_Concrete_C", 2.45, 3.05, 20, 9, 16, 0.12, 0.95),
    (HC + "SM_HC_Rubble_Concrete_A", -1.05, 3.95, 130, -12, 5, 0.14, 1.0),
    (HC + "SM_HC_Rubble_Concrete_B", -9.2, 4.15, 75, -8, 12, 0.10, 1.1),
    (HC + "SM_HC_Rubble_Brick_A", -3.55, 5.75, 40, -18, 4, 0.10, 1.15),
    (HC + "SM_HC_Rubble_Brick_A", 1.65, 1.50, 100, 5, 4, 0.08, 1.0),
    (RIM + "SM_Rim_Floor_Car_B", 2.05, 6.15, -112, -9, -18, 0.30, 1.0),  # one of the parked cars, on its wheels, nose in the heap
    (RIM + "SM_Rim_Floor_Rebar_B", -10.9, 4.6, 20, -10, 10, 0.12, 0.9),
    (RIM + "SM_Rim_Floor_Pipe", -11.5, 9.1, 65, -16, 8, 0.10, 1.0),
    (RIM + "SM_Rim_Floor_Splinters_B", -2.0, 7.35, 10, -22, 4, 0.10, 0.9),
    (RIM + "SM_Rim_DrainPipe", -7.95, 3.95, 78, 4, 0, 0.06, 1.0),
    (RIM + "SM_Rim_LampFoot", -1.0, 6.45, 200, -62, 25, 0.20, 1.0),
    (CITY + "SM_City_Lamp", -1.35, 6.60, -152, 84, 0, 0.12, 1.0),        # lies down the slope, its head over the lip
    (RIM + "SM_Rim_KerbWide_A", -7.75, 2.75, 100, 6, 14, 0.07, 1.0),
    (RIM + "SM_Rim_KerbWide_B", -4.3, 3.35, 60, -12, -24, 0.08, 1.0),
    (RIM + "SM_Rim_Kerb_A", -2.9, 3.05, 20, -6, 30, 0.06, 1.0),
    (RIM + "SM_Rim_Kerb_B", 0.55, 3.35, -60, -8, 12, 0.07, 1.0),
    (RIM + "SM_Rim_Kerb_C", -8.35, 5.6, 5, -24, 40, 0.07, 1.0),
    (RIM + "SM_Rim_CoverDouble", -4.55, 6.9, 22, -23, 3, -0.02, 1.0),
    (CITY + "SM_City_WheelieBin", -10.6, 3.05, 210, 78, 12, 0.10, 1.0),
    (RIM + "SM_Rim_Floor_Rag_B", 0.9, 2.45, 40, 0, 0, 0.0, 0.8),
]
SIZE = {"SM_Rim_Chunk_A": 0.28, "SM_Rim_Chunk_B": 0.22, "SM_Rim_Chunk_C": 0.27, "SM_Rim_Chunk_D": 0.26, "SM_Rim_Chunk_E": 0.12, "SM_Rim_Chunk_F": 0.18}


def scatter(low):
    """Everything on the shelf. low: the lowest point (m) of each mesh, from review/q/meshlist.json."""
    import td_hole_rocks as K
    rng = np.random.default_rng(41)
    items, big = {}, []
    G = lip_n

    def ground(t, n):
        e = 0.22
        z = height(np.array([t, t + e, t - e, t, t]), np.array([n, n, n, n + e, n - e]))
        nt, nn = -(z[1] - z[2]) / (2 * e), -(z[3] - z[4]) / (2 * e)
        x, y = nt * TX + nn * NX, nt * TY + nn * NY
        v = np.array([x, -y, 1.0])                                       # Blender's Y
        return float(z[0]), v / np.linalg.norm(v)

    def add(path, t, n, z, R, s):
        x, y = to_world(t, n)
        r = K.rotator(R)
        s = np.broadcast_to(np.asarray(s, float), 3)
        items.setdefault(path, []).append([round(x * 100, 1), round(y * 100, 1), round(z * 100, 1)] + [round(v, 1) for v in r] + [round(float(v), 3) for v in s])

    yaw0 = math.degrees(math.atan2(NY, NX))
    for path, t, n, yaw, pitch, roll, sunk, s in SET:
        z, _ = ground(t, n)
        name = path.split("/")[-1]
        x, y = to_world(t, n)
        items.setdefault(path, []).append([round(x * 100, 1), round(y * 100, 1), round((z - sunk - low.get(name, 0.0) * s) * 100, 1), roll, pitch, round(yaw0 + yaw, 1), s, s, s])
        big.append((t, n, 0.75 if "Kerb" in name or "Pipe" in name or "Bin" in name else 1.15))

    def spot():
        while True:
            t, n = rng.uniform(-14.5, 9.5), rng.uniform(-1.5, 13.0)
            if float(wall_n(t)) + 0.10 < n < float(G(t)) - 0.12:
                return t, n

    def clear(t, n, r):
        """Room for a stone of radius r: not in the bus, not in the way, not in something else."""
        if abs(t - TB) < 1.42 + r and n > NB + 0.1 - r:
            return False
        if r > 0.13 and -8.9 < t < 1.3 and float(wall_n(t)) + 0.55 < n < NB + 0.35:
            return False
        if r > 0.10 and math.hypot(t - 0.05, n - 1.7) < 1.25:
            return False
        return all(math.hypot(t - q[0], n - q[1]) > 0.72 * q[2] + r for q in big)
    rocks = ["BlockA", "BlockB", "BlockC", "SlabA", "SlabB", "ShardA", "ShardB"]
    chunks = list(SIZE)
    for count, kinds, lo, hi, pw in ((34, rocks, 0.55, 1.35, 2.0), (120, rocks, 0.22, 0.55, 2.2), (520, rocks + ["CobbleA", "CobbleB", "CobbleC"], 0.07, 0.22, 2.0)):
        k = tries = 0
        while k < count and tries < 60000:
            tries += 1
            t, n = spot()
            edge = float(smooth(2.6, 0.4, n - float(wall_n(t)))) + 0.8 * float(smooth(-9.0, -12.0, t)) + 0.8 * float(smooth(2.0, 5.0, t))
            if hi > 0.3 and rng.random() > 0.22 + 0.78 * min(1.0, edge):
                continue
            s = float((lo ** (1 - pw) + (hi ** (1 - pw) - lo ** (1 - pw)) * rng.random()) ** (1 / (1 - pw)))
            if not clear(t, n, 0.42 * s):
                continue
            z, nrm = ground(t, n)
            kind = kinds[rng.integers(len(kinds))]
            h = {"BlockA": 0.62, "BlockB": 0.78, "BlockC": 0.5, "SlabA": 0.24, "SlabB": 0.17, "ShardA": 0.4, "ShardB": 0.55, "CobbleA": 0.55, "CobbleB": 0.7, "CobbleC": 0.45}[kind] * s
            add(HOLE + "SM_Hole_Rock_" + kind, t, n, z + h * rng.uniform(-0.10, 0.26), K.lying(rng, nrm, 0.26), s * rng.uniform(0.88, 1.12, 3))
            if s > 0.4:
                big.append((t, n, 0.5 * s))
            k += 1
    # asphalt in lumps, more of it round the bus and on its berms
    k = 0
    while k < 330:
        t, n = spot()
        near = float(np.exp(-((abs(t - TB) - 2.2) / 1.6) ** 2))
        if rng.random() > 0.25 + 0.75 * near:
            continue
        name = chunks[rng.integers(len(chunks))]
        s = rng.uniform(0.45, 1.15) if name != "SM_Rim_Chunk_E" else rng.uniform(0.8, 1.5)
        if not clear(t, n, SIZE[name] * s * 0.8):
            continue
        z, nrm = ground(t, n)
        add(RIM + name, t, n, z - low.get(name, 0) * s - 0.25 * SIZE[name] * s, K.lying(rng, nrm, 0.24), s * rng.uniform(0.9, 1.1, 3))
        k += 1
    for names, count, tilt, sink in ((("SM_Rim_Crumbs_A", "SM_Rim_Crumbs_B", "SM_Rim_Crumbs_C"), 130, 0.04, 0.012),):
        k = 0
        while k < count:
            t, n = spot()
            if abs(t - TB) < 1.3 and n > 5.0:
                continue
            z, nrm = ground(t, n)
            s = rng.uniform(0.7, 1.3)
            add(RIM + names[rng.integers(len(names))], t, n, z - sink, K.lying(rng, nrm, tilt), s * rng.uniform(0.9, 1.1, 3))
            k += 1
    for name, count in (("PileA", 46), ("PileB", 46), ("Bricks", 34)):
        k = 0
        while k < count:
            t, n = spot()
            if (abs(t - TB) < 2.0 and n > NB - 0.2) or (name != "Bricks" and -8.5 < t < 1.2 and n < NB and rng.random() < 0.7):
                continue
            z, nrm = ground(t, n)
            s = rng.uniform(0.45, 0.95)
            add(HOLE + "SM_Hole_Rock_" + name, t, n, z - 0.05 * s, K.lying(rng, nrm, 0.06), (s, s, s * rng.uniform(0.7, 1.1)))
            k += 1
    k = 0
    while k < 420:                                                       # loose bricks, thrown about in handfuls
        ct, cn = spot()
        for _ in range(rng.integers(3, 12)):
            t, n = ct + rng.normal(0, 0.55), cn + rng.normal(0, 0.55)
            if not (float(wall_n(t)) + 0.1 < n < float(G(t)) - 0.1) or (abs(t - TB) < 1.4 and n > NB):
                continue
            z, nrm = ground(t, n)
            kind = ("BrickA", "BrickA", "BrickB", "BrickC")[rng.integers(4)]
            s = rng.uniform(0.95, 1.05)
            add(HOLE + "SM_Hole_Rock_" + kind, t, n, z + 0.022, K.lying(rng, nrm, 0.45), np.full(3, s))
            k += 1
    small = ("Brick", "Cobble", "Crumbs", "Chunk_E", "Chunk_F")
    out = []
    for m, v in sorted(items.items()):
        nm = m.split("/")[-1]
        tiny = any(q in nm for q in small) and "Rubble" not in nm and not nm.endswith("Bricks")
        out.append({"mesh": m, "collision": not (tiny or nm.endswith("Bricks") or any(q in nm for q in ("Rag", "Pile", "Chunk", "Rebar", "Splinters"))), "cull": 5200 if tiny else 0, "lumen": not tiny, "items": v})
    return out


def frame():
    """What the level needs to know, Unreal cm and degrees."""
    def w(t, n, z=None, up=0.0):
        x, y = to_world(t, n)
        z = float(height(np.array([t]), np.array([n]), False)[0]) if z is None else z
        return [round(x * 100, 1), round(y * 100, 1), round((z + up) * 100, 1)]
    return {"wall": w(0, 0, -57.0), "n": [round(NX, 5), round(NY, 5)], "t": [round(TX, 5), round(TY, 5)],
            "bus": {"at": w(TB, NC, ZC), "pitch": -math.degrees(PITCH), "yaw": round(math.degrees(math.atan2(NY, NX)), 3), "roll": -math.degrees(ROLL)},
            "rope": w(0.03, 1.6), "lip": w(TB, float(lip_n(np.array([TB]))[0])), "tail": w(TB, NB),
            "spots": {k: w(*v) for k, v in {"anchor": (TB, 0.95), "hands": (TB + 0.55, 1.75), "gear": (-3.6, 1.55), "winch": (-3.4, 1.9), "land": (0.0, 2.1), "wait": (-1.7, 1.2),
                                            "shelfA": (-14.0, -1.0), "shelfB": (8.0, 12.6)}.items()},
            "grid": {"t": [-10, 3, 0.5], "n": [0.0, 12.0, 0.5], "z": [[round(float(v), 3) for v in row] for row in height(*np.meshgrid(np.arange(-10, 3.01, 0.5), np.arange(0, 12.01, 0.5)))]}}


def positions():
    low = {}
    p = os.path.join(BASE, "review", "q", "meshlist.json")
    for k, v in json.load(open(p)).items():
        low[k.split("/")[-1]] = v[5] / 100.0
    b = scatter(low)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "TD_Bus41_Shelf.json"), "w") as f:
        json.dump({"note": "THE DROP, mission 1.4: made by blender/td_bus41_shelf.py", "frame": frame(), "batches": b}, f)
    return {"things": sum(len(q["items"]) for q in b), "batches": len(b)}


def render(name):
    """The shelf with its stones as plain shapes, from the rope, from the side and from below."""
    import bpy
    from mathutils import Vector
    import td_hole_walls as W
    W.OUT = os.path.join(BASE, "export", "hole")
    shelf_mesh()
    W.review_material()

    def e(t, n, z):
        x, y = to_world(t, n)
        return Vector((x, -y, z))
    W.camera_views = lambda: ((e(0.5, 2.5, -48.5), e(-5.0, 7.0, -60.0), 1.0, 0), (e(1.0, 1.8, -55.4), e(-7.0, 3.5, -57.8), 1.0, 60), (e(9.0, 16.0, -54.0), e(-4.0, 6.0, -62.0), 0.6, 0), (e(-3.0, 24.0, -76.0), e(-4.0, 8.0, -66.0), 1.0, 0))
    W.walls = lambda keep=True, only="": []
    W.floor_mesh = lambda: None
    W.review_material = lambda: None
    r = W.render(name, "all")
    return {"files": r, "tris": len(bpy.data.objects["SM_Bus41_Shelf"].data.polygons)}


def main():
    import bpy
    import td_hole_walls as W
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["export"]
    t = time.time()
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    os.makedirs(OUT, exist_ok=True)
    r = {}
    if args[0] == "render":
        r = render(args[1] if len(args) > 1 else "b41shelf")
    else:
        if args[0] == "export":
            W.OUT, W.NEW = OUT, os.path.join(OUT, "_new%d" % os.getpid())
            ob = shelf_mesh()
            r["mesh"] = [len(ob.data.polygons), W.export(ob)]
            W.hand_over()
            os.rmdir(W.NEW)
        r.update(positions())
    r["seconds"] = round(time.time() - t, 1)
    print("@@JSON@@" + json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
