"""THE DROP - mission 3.1 "The Back Door": the four surfaces of the crypt, tiles of 2.4 m that fit against themselves: coursed stone, the whitewash that lies on it, worn flags without their joints, trodden dirt.
td_crypt31_gear.py runs it. The third channel of the ORM is no metal here: in Wash and Dirt it says how early a place comes off (what is low goes first). td_crypt31_build.py bends the walls by the same stones."""
import math

import numpy as np

from td_below22_kit import F, fbm, sm

rng = np.random.default_rng
TAU = math.tau
S = 2400.0


def tiled(x, z):
    """Noise that meets itself again after 2.4 m."""
    x, z = np.mod(x, S).astype(F), np.mod(z, S).astype(F)
    wx, wz = sm(0, 1, x / S).astype(F), sm(0, 1, z / S).astype(F)

    def t(cell, seed, oct_=4, gain=0.5):
        o = 0
        for i, w in ((0, 1 - wx), (1, wx)):
            for j, v in ((0, 1 - wz), (1, wz)):
                o = o + w * v * fbm(np.stack([x - i * S, 0 * x, z - j * S], 1), cell, seed, oct_, gain)
        return o * (1 + 0.30 * np.sin(np.pi * wx) * np.sin(np.pi * wz))
    return x, z, t


def _courses():
    r = rng(11)
    h = r.uniform(0.75, 1.25, 8)
    z = np.concatenate([[0], np.cumsum(h * S / h.sum())])
    rows = []
    for _ in range(8):
        n = int(r.integers(4, 7))
        w = r.uniform(0.7, 1.4, n)
        rows.append((np.concatenate([[0], np.cumsum(w * S / w.sum())]), r.uniform(0, S)))
    return z, rows


COURSES = _courses()


def stones(x, z, t):
    """How far a place is from the nearest joint, mm, and three numbers of the stone it lies in."""
    x, z = np.mod(x + 9 * t(190, 61, 3) + 2.5 * t(38, 62, 3), S), np.mod(z + 8 * t(210, 63, 3) + 2.0 * t(34, 64, 3), S)
    zs, rows = COURSES
    k = np.clip(np.searchsorted(zs, z, "right") - 1, 0, 7)
    d, who = np.zeros(len(x), F), np.zeros((len(x), 3), F)
    for j, (xs, off) in enumerate(rows):
        q = np.where(k == j)[0]
        if not len(q):
            continue
        u = np.mod(x[q] - off, S)
        c = np.clip(np.searchsorted(xs, u, "right") - 1, 0, len(xs) - 2)
        dx, dz = np.minimum(u - xs[c], xs[c + 1] - u), np.minimum(z[q] - zs[j], zs[j + 1] - z[q])
        R = 34.0
        d[q] = np.where((dx < R) & (dz < R), R - np.hypot(np.maximum(R - dx, 0), np.maximum(R - dz, 0)), np.minimum(dx, dz))
        ids = rng(100 + j).uniform(0, 1, (len(xs), 3))
        who[q] = ids[c]
    return d - 5.0, who


def stone_height(x, z):
    """How far the stones stand out, mm."""
    x, z, t = tiled(x, z)
    d, who = stones(x, z, t)
    return -13.0 * sm(15, -3, d) + 5.5 * t(230, 65, 3) + 2.2 * t(52, 66, 4) + 4.0 * (who[:, 0] - 0.5)


def paint_stone(A):
    x, z, t = tiled(A.l[:, 0], A.l[:, 1])
    d, who = stones(x, z, t)
    n1, n2, n3 = t(600, 1), t(70, 2, 5), t(6, 3, 4)
    A.h += stone_height(x, z)
    joint = sm(3, -3, d + 1.5 * n2)
    tone = (1 + 0.34 * (who[:, 1] - 0.5) + 0.10 * n1 + 0.16 * n2 + 0.10 * n3)[:, None]
    A.lay(np.ones(A.k), np.array([0.182, 0.158, 0.118], F) * tone, 0.90)
    A.lay((who[:, 2] > 0.76) * 0.55, np.array([0.135, 0.086, 0.052], F) * tone, 0.90)                    # some of it is ironstone
    A.lay(sm(0.20, 0.55, t(34, 7, 5, 0.6)) * 0.5, np.array([0.085, 0.070, 0.050], F), 0.92)
    tool = np.sin((x * 0.86 + z * 0.5) * TAU / 17.0 + 3 * t(120, 8, 3)) * sm(-0.1, 0.4, t(260, 9, 3))   # the mason's chisel
    A.h += (0.9 * tool + 0.7 * n3) * (1 - joint)
    A.lay(joint * 0.9, np.array([0.225, 0.205, 0.165], F) * (1 + 0.2 * n3 + 0.2 * n2)[:, None], 0.95)
    A.h += joint * (0.9 * n3 + 1.6 * n2)
    A.lay(sm(9, 1, d) * (1 - joint) * 0.45, (0.060, 0.050, 0.038), 0.95)
    A.ao = np.clip(1 - 0.50 * sm(12, -2, d) - 0.2 * sm(0.0, -0.5, n2), 0, 1).astype(F)
    A.me[:] = np.clip(0.5 + 0.45 * n2, 0, 1)


def paint_wash(A):
    x, z, t = tiled(A.l[:, 0], A.l[:, 1])
    n1, n2, n3 = t(700, 11), t(95, 12, 5), t(7, 13, 4)
    brush = t((26, 26, 260), 14, 4, 0.6)
    A.lay(np.ones(A.k), np.array([0.300, 0.289, 0.252], F) * (1 + 0.08 * n1 + 0.07 * n2 + 0.07 * brush + 0.03 * n3)[:, None], 0.88)
    A.lay(sm(0.05, 0.5, n1 + 0.5 * n2) * 0.45, np.array([0.236, 0.219, 0.182], F), 0.86)                 # gone grey
    A.lay(sm(0.18, 0.5, t(60, 15, 5, 0.6)) * 0.35, (0.172, 0.161, 0.135), 0.9)
    A.h += 0.55 * brush + 0.35 * n3 + 1.2 * n2
    crack = np.maximum(sm(0.0085, 0.002, np.abs(t(330, 16, 5, 0.46))) * sm(-0.15, 0.2, t(420, 17, 3)), 0.7 * sm(0.011, 0.003, np.abs(t(120, 18, 4, 0.46))) * sm(0.05, 0.3, t(300, 19, 3)))
    blister = sm(0.30, 0.55, t(44, 20, 4))
    A.h += 1.7 * blister - 1.3 * crack
    A.lay(crack * 0.8, (0.070, 0.060, 0.045), 0.95)
    A.lay(sm(0.03, 0.0, np.abs(t(330, 16, 5, 0.46))) * 0.16, (0.12, 0.10, 0.07), 0.9)
    A.me[:] = np.clip(0.52 + 0.42 * t(210, 21, 6, 0.60) + 0.20 * t(26, 22, 4, 0.6) - 0.16 * crack - 0.10 * blister + 0.05 * n3, 0.02, 0.98)
    A.ao = np.clip(1 - 0.5 * crack, 0, 1).astype(F)


def paint_flag(A):
    x, z, t = tiled(A.l[:, 0], A.l[:, 1])
    n1, n2, n3 = t(620, 31), t(80, 32, 5), t(5.5, 33, 4)
    bed = t((420, 420, 36), 34, 4, 0.55)                             # it was split along its bed
    A.lay(np.ones(A.k), np.array([0.142, 0.132, 0.112], F) * (1 + 0.24 * n1 + 0.18 * n2 + 0.10 * n3 + 0.10 * bed)[:, None], 0.80)
    A.lay(sm(0.08, 0.45, n1 + 0.6 * bed) * 0.55, (0.112, 0.084, 0.058), 0.82)
    pit = sm(0.30, 0.46, t(15, 35, 4, 0.6)) * sm(-0.2, 0.3, n2)
    A.lay(pit * 0.75, (0.046, 0.040, 0.032), 0.95)
    A.lay(sm(0.0045, 0.001, np.abs(t(380, 36, 6, 0.57))) * sm(0.05, 0.25, t(500, 37, 2)) * 0.7, (0.040, 0.035, 0.028), 0.95)
    A.h += 1.6 * n2 + 0.9 * bed + 0.45 * n3 - 1.5 * pit
    sc = A.lines(8, 1500, (12, 160), 1.0, 0.2)
    A.lay(sc * 0.22, (0.215, 0.205, 0.180), 0.75)
    A.r = np.clip(A.r - 0.16 * sm(0.0, 0.5, -n2) * (1 - pit), 0.55, 1)                                     # where it stands proud it is rubbed smooth
    A.me[:] = np.clip(0.5 + 0.5 * n2, 0, 1)
    A.ao = np.clip(1 - 0.4 * pit, 0, 1).astype(F)


def paint_dirt(A):
    x, z, t = tiled(A.l[:, 0], A.l[:, 1])
    n1, n2, n3 = t(500, 41), t(60, 42, 5), t(5, 43, 5, 0.6)
    A.lay(np.ones(A.k), np.array([0.066, 0.056, 0.043], F) * (1 + 0.20 * n1 + 0.22 * n2 + 0.40 * n3)[:, None], 0.96)
    grit = sm(0.42, 0.52, t(9, 44, 3))
    A.lay(grit * 0.7, np.array([0.150, 0.138, 0.115], F) * (1 + 0.4 * n3)[:, None], 0.9)
    A.h += 1.4 * n2 + 0.9 * n3 + 1.6 * grit
    A.me[:] = np.clip(0.5 + 0.40 * t(150, 45, 6, 0.62) + 0.22 * t(20, 46, 4, 0.6), 0.02, 0.98)
    A.ao = np.clip(1 + 0.25 * n3, 0, 1).astype(F)


def tile_mesh(m):
    P = np.array([[0, 0], [S, 0], [S, S], [0, S]], float)
    T = np.array([[0, 1, 2], [0, 2, 3]])
    V = np.column_stack([P[:, 0], 0 * P[:, 0], P[:, 1]])
    m.isl.append(dict(part="b", obj="_tile", P=V[T], UV=P[T], L=np.column_stack([P, 0 * P[:, 0]])[T], dens=1.0, keep=True, smooth=50.0))


GROUPS = {"Stone": (tile_mesh, paint_stone, 2048, 2048, 0, S), "Wash": (tile_mesh, paint_wash, 2048, 2048, 0, S), "Flag": (tile_mesh, paint_flag, 2048, 2048, 0, S), "Dirt": (tile_mesh, paint_dirt, 1024, 1024, 0, S)}
