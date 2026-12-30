"""THE DROP - mission 5.1: Theo's folding chair, the steel stake at the foot of the second rope, and Lena's clipboard with the council's form.

  tools\\td model blender/m51/td_m51_props.py Chair Stake Clipboard          writes export/first51/SM_First51_*.fbx, T_First51_*

Millimetres, right-handed: Unreal turns y round. The chair looks along +x, its origin on the ground under its middle. The stake stands on its plate, its ring points to +x, 1.12 m up. The clipboard
lies on its back: the reader's right is +x, the top of the page +y."""
import math
import os
import sys

os.environ["TD_UP45_SET"] = "First51"
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("up45", "below22", "garage", "under24"):
    sys.path.insert(0, os.path.join(HERE, "..", d))

import numpy as np  # noqa: E402

import td_up45_kit as U  # noqa: E402
from td_up45_kit import F, G, K, PI, V3, bake, edges, fbm, read, rng, rot, sm, spline, unit, words, write  # noqa: E402

FONT = "C:/Windows/Fonts/"
SANS, BOLD, HAND = FONT + "arial.ttf", FONT + "arialbd.ttf", FONT + "Inkfree.ttf"
TAU = 2 * PI


# ------------------------------------------------------------------ the chair
def line(a, b, n=6):
    return np.linspace(np.asarray(a, float), np.asarray(b, float), n)


FRONT, BACK, SIDE = 205.0, -205.0, 262.0
SEAT_F, SEAT_B, ARM, TOP = 428.0, 392.0, 632.0, 872.0


def chair(m):
    k = dict(obj="Chair")
    r = 8.0
    for s in (-1, 1):
        y = s * SIDE
        # the uprights behind lean back, the ones before carry the arms
        m.tube("tube", spline([(BACK + 6, y, 335), (BACK - 8, y, 420), (BACK - 58, y, 640), (BACK - 108, y, TOP)], 8), r, 14, **k)
        m.tube("tube", line((FRONT, y, 360), (FRONT - 6, y, ARM - 6)), r, 14, **k)
        # the crossed pairs at each side
        m.tube("tube", line((FRONT, y - s * 13, 26), (BACK + 4, y - s * 13, 398)), r, 14, **k)
        m.tube("tube", line((BACK, y + s * 4, 26), (FRONT, y + s * 4, 408)), r, 14, **k)
        m.lathe("steel", [(0.01, 0), (6.5, 0), (6.5, 2.0), (4, 3.2), (0.01, 3.6)], 14, rot((1, 0, 0), -90 * s), V3(0, y + s * 12.6, 214), smooth=45, **k)
        # feet and joints of black plastic
        for x in (FRONT, BACK):
            m.lathe("plastic", [(0.01, 0), (21, 0), (23.5, 2.5), (23.5, 9), (17, 17), (15.5, 40), (13.5, 44), (9, 45)], 26, np.eye(3), V3(x, y, 0), smooth=40, **k)
            m.box("plastic", (x, y - s * 8, 26), (26, 40, 24), 5, seg=2, **k)
            m.box("plastic", (x, y, 384 if x == BACK else 392), (27, 25, 52), 5, seg=2, **k)
        m.lathe("plastic", [(8.4, -1), (10.6, 0), (10.8, 10), (8, 13), (0.01, 13.6)], 18, rot((0, 1, 0), -13), V3(BACK - 108, y, TOP - 6), smooth=50, **k)
        m.lathe("plastic", [(8.4, -1), (10.6, 0), (10.8, 8), (8, 11), (0.01, 11.6)], 18, np.eye(3), V3(FRONT - 6, y, ARM - 10), smooth=50, **k)
    for x, d in ((FRONT, 9), (BACK, -9)):                              # and before and behind
        m.tube("tube", line((x + d, -SIDE + 12, 30), (x + d, SIDE - 12, 396)), r, 14, **k)
        m.tube("tube", line((x + d + (17 if d > 0 else -17), SIDE - 12, 30), (x + d + (17 if d > 0 else -17), -SIDE + 12, 396)), r, 14, **k)
        m.lathe("steel", [(0.01, 0), (6.5, 0), (6.5, 2.0), (4, 3.2), (0.01, 3.6)], 14, rot((0, 1, 0), 90 if d > 0 else -90), V3(x + d + (25.6 if d > 0 else -25.6), 0, 213), smooth=45, **k)
    # the cloth: the seat, which has had somebody in it every day, the back, the two arms
    u, v = np.meshgrid(np.linspace(0, 1, 46), np.linspace(-1, 1, 46), indexing="ij")
    n1 = lambda P, c, q: fbm(P.reshape(-1, 3).astype(F), c, q, 4).reshape(P.shape[:2])      # noqa: E731
    x = BACK - 6 + (FRONT + 16 - BACK + 6) * u
    z = SEAT_B + (SEAT_F - SEAT_B) * u - 52 * (1 - np.abs(v) ** 2.2) * (0.35 + 0.65 * np.sin(PI * np.clip(0.18 + 0.72 * u, 0, 1)))
    P = np.stack([x + 6 * (1 - v ** 2) * (u - 0.5), v * (SIDE - 4), z], -1)
    P[..., 2] += 2.6 * n1(P, 120, 3) * (1 - v ** 6) + 1.6 * np.sin(9 * v + 3 * u) * np.exp(-((u - 0.10) / 0.12) ** 2)
    K.sheet(m, "Chair", P, 1.4, ("cloth", "under"), rim="cloth")
    z = 404 + (TOP - 14 - 404) * u
    back_x = np.interp(z, [335, 420, 640, TOP], [BACK + 6, BACK - 8, BACK - 58, BACK - 108])
    P = np.stack([back_x - 34 * (1 - np.abs(v) ** 2.0) * np.sin(PI * np.clip(0.10 + 0.80 * u, 0, 1)), -v * (SIDE + 2), z - 9 * (1 - v ** 2) * u ** 3], -1)
    P[..., 0] += 2.4 * n1(P, 110, 5) * (1 - v ** 6)
    K.sheet(m, "Chair", P, 1.4, ("cloth", "under"), rim="cloth")
    for s in (-1, 1):                                                  # sleeves that go round the uprights, and the arms
        q = np.linspace(0, 1, 22)
        K.strap(m, "Chair", "arm", np.stack([BACK - 58 + (FRONT + 14 - BACK + 58) * q, 0 * q + s * SIDE, ARM + 10 - 24 * np.sin(PI * q) ** 0.8 + 6 * (q - 0.5)], 1), (0, 1, 0), 78 - 10 * np.abs(2 * q - 1) ** 3, 2.6)
        a = np.linspace(0, TAU, 17)
        z = np.linspace(410, TOP - 12, 24)
        bx = np.interp(z, [335, 420, 640, TOP], [BACK + 6, BACK - 8, BACK - 58, BACK - 108])
        A, Z = np.meshgrid(a, z, indexing="ij")
        R = 9.6 + 0.5 * np.cos(3 * A + Z * 0.02)
        Q = np.stack([bx[None] + R * np.cos(A), s * SIDE + R * np.sin(A), Z], -1)
        m.grid("cloth", Q, np.stack([R.mean() * A, Z], -1), np.stack([Z, R.mean() * A, 0 * A], -1), flip=True, obj="Chair", dens=0.7)


def paint_chair(A):
    p, l = A.p, A.l
    n1, n2, n3 = fbm(p, 210, 1), fbm(p, 30, 2), fbm(p, 3.6, 3, 3)
    e = edges(A)
    A.lay(np.ones(A.k, F), (0.05, 0.05, 0.05), 0.7, 0.0)
    # cloth: olive polyester that has stood in the sun, a coarse weave with a shine on its ribs
    c = A.on("cloth", "arm")
    u, v = l[:, 0], l[:, 1]
    weave = 0.5 + 0.5 * np.sin(u * TAU / 1.9) * np.sin(v * TAU / 1.9)
    A.lay(c, np.array([0.062, 0.078, 0.041], F) * (0.90 + 0.22 * weave + 0.10 * n3)[:, None], 0.84)
    up = sm(0.1, 0.9, np.abs(A.n[:, 2]) + 0.5 * A.n[:, 0])
    A.lay(c * np.clip(up * (0.46 + 0.30 * n1 + 0.16 * n2), 0, 0.72), (0.150, 0.152, 0.098), 0.90)               # bleached
    seat = c * sm(300, 420, p[:, 2]) * sm(470, 430, p[:, 2]) * (A.n[:, 2] > 0.4)
    worn = np.exp(-((p[:, 0] - 10) / 130) ** 2 - (np.abs(p[:, 1]) / 175) ** 2.6)
    A.lay(seat * np.clip(worn * (0.44 + 0.35 * n2), 0, 0.6), (0.082, 0.084, 0.060), 0.62)                       # polished by trousers
    for x0, y0, big, q in ((60, -95, 62, 11), (-40, 120, 34, 17)):                                             # tea
        d = np.hypot(p[:, 0] - x0, p[:, 1] - y0) / big + 0.35 * fbm(p, 40, q, 3)
        A.lay(seat * (0.45 * sm(1.0, 0.75, d) + 0.35 * sm(0.13, 0.0, np.abs(d - 0.95))), (0.060, 0.047, 0.026), 0.86)
    A.lay(c * np.clip(0.20 + 0.7 * n1 + 0.6 * n2, 0, 0.42) * sm(0.2, -0.4, A.n[:, 2] - 0.2), (0.090, 0.082, 0.062), 0.92)
    A.h += c * (0.11 * weave + 0.05 * n3)
    un = A.on("under")
    A.lay(un, np.array([0.046, 0.050, 0.040], F) * (1 + 0.2 * n2 + 0.1 * n3)[:, None], 0.72)
    # seams and the black tape that edges the arms
    a = A.on("arm")
    A.lay(a * sm(30.0, 33.0, np.abs(l[:, 1])), (0.016, 0.016, 0.017), 0.88)
    A.h += a * 0.35 * sm(30.0, 32.0, np.abs(l[:, 1]))
    # steel tube, painted black, rubbed bare where it is carried and where it folds; rust in the bare places
    t = A.on("tube")
    A.lay(t, np.array([0.021, 0.022, 0.023], F) * (1 + 0.3 * n2)[:, None], 0.46, 0.0)
    A.h += t * 0.10 * n2
    off = t * sm(0.20, 0.36, fbm(p, 19, 9, 4) + 0.25 * n1 + 0.10 * sm(500, 700, p[:, 2]) + 0.24 * sm(120, 20, p[:, 2]))
    A.lay(off, np.array([0.235, 0.232, 0.225], F) * (1 + 0.2 * n3)[:, None], 0.44, 0.85)
    A.lay(off * sm(-0.10, 0.30, n2 + 0.5 * n3), np.array([0.120, 0.052, 0.022], F) * (1 + 0.4 * n3)[:, None], 0.90, 0.1)
    A.h -= 0.35 * off
    s = A.on("steel")
    A.lay(s, (0.30, 0.30, 0.295), 0.48, 0.85)
    q = A.on("plastic")
    A.lay(q, np.array([0.022, 0.022, 0.024], F) * (1 + 0.25 * n2)[:, None], 0.60, 0.0)
    A.lay(q * sm(0.35, 0.8, e + 0.4 * n2) * 0.6, (0.085, 0.085, 0.085), 0.72)
    # the ground on its feet
    A.lay(sm(130, 5, p[:, 2] + 60 * n1 + 24 * n2) * 0.85 * np.clip(0.6 + 0.8 * n3 + 0.4 * n2, 0, 1), (0.155, 0.125, 0.088), 0.95, 0.0)
    A.lay(sm(0.62, 0.22, A.ao) * 0.62, (0.028, 0.026, 0.022), 0.93, 0.0)
    A.lay(sm(0.55, 0.95, A.n[:, 2]) * np.clip(0.10 + 0.5 * n2 + 0.3 * n3, 0, 0.4), (0.170, 0.155, 0.125), 0.95, 0.0)


# ------------------------------------------------------------------ the stake
def stake(m):
    k = dict(obj="Stake")
    m.box("plate", (0, 0, 6), (210, 210, 12), 2.0, seg=1, n=(6, 6, 1), dens=0.9, **k)
    for x in (-76, 76):
        for y in (-76, 76):
            m.lathe("bolt", [(17, 12), (17, 14.6), (15.5, 15.2)], 28, np.eye(3), V3(x, y, 0), smooth=35, **k)
            m.lathe("bolt", [(0.01, 24.8), (9.8, 24.8), (11.0, 23.6), (11.0, 15.2)][::-1], 6, rot((0, 0, 1), 13 * x / 76 + 7 * y), V3(x, y, 0), smooth=25, **k)
            m.lathe("bolt", [(6, 24), (6, 37), (5, 38.4), (0.01, 38.6)], 16, np.eye(3), V3(x, y, 0), smooth=45, **k)
    for a in range(4):                                                 # gussets, and the seam of the weld round the tube
        M = rot((0, 0, 1), 45 + 90 * a)
        o = np.array([(22, 0), (86, 0), (86, 12), (30, 92), (22, 92)], float)
        m.slab("plate", o[:, ::1], [], 7.0, 0.8, lambda q, h, M=M: (np.stack([q[:, 0], np.broadcast_to(h, q[:, 0].shape) - 3.5, 12 + q[:, 1]], -1)) @ M.T, step=22, dens=0.8, **k)
    th = np.linspace(0, TAU, 97)
    m.tube("weld", np.stack([25.5 * np.cos(th), 25.5 * np.sin(th), 13.5 + 0.9 * np.sin(23 * th)], 1), 4.2 + 0.7 * np.sin(31 * th), 10, caps=False, **k)
    for z0, z1 in ((12, 300), (300, 590), (590, 880), (880, 1180)):
        m.lathe("tube", [(24.15, z0), (24.15, (2 * z0 + z1) / 3), (24.15, (z0 + 2 * z1) / 3), (24.15, z1)], 48, np.eye(3), smooth=60, **k)
    m.lathe("cap", [(24.4, 1172), (26.6, 1173), (27.0, 1180), (26.2, 1187), (20, 1192), (0.01, 1194)], 44, np.eye(3), smooth=50, **k)
    # an eye bolt through it, 1.12 m up: collar, shank, nut behind, and the ring
    X = rot((0, 1, 0), 90)
    m.lathe("eye", [(15.5, 23.0), (17, 24.2), (17, 28), (13, 31), (10, 36), (9, 41)], 28, X, V3(0, 0, 1120), smooth=45, **k)
    m.lathe("eye", [(8, -58), (8, -23)], 18, X, V3(0, 0, 1120), smooth=45, **k)
    m.lathe("eye", [(0.01, -60), (7.4, -60), (8, -58)], 18, X, V3(0, 0, 1120), smooth=45, **k)
    m.lathe("eye", [(0.01, -39), (13.2, -39), (14.4, -37.6), (14.4, -25), (0.01, -25)], 6, X, V3(0, 0, 1120), smooth=25, **k)
    m.tube("eye", np.stack([70 + 29 * np.cos(th), 0 * th, 1120 + 29 * np.sin(th)], 1), 7.5, 22, caps=False, up=(0, 1, 0), dens=1.6, **k)


def paint_stake(A):
    p, n = A.p, A.n
    n1, n2, n3 = fbm(p, 190, 1), fbm(p, 26, 2), fbm(p, 3.0, 3, 3)
    e = edges(A)
    x, y, z = p.T
    from td_garage_lib import cells
    a, _, i = cells(p, 11.0, 5)
    # hot-dip zinc: flowers of it, each a little different, dull after one winter; white bloom low down
    A.lay(np.ones(A.k, F), np.array([0.330, 0.335, 0.335], F) * (0.80 + 0.36 * i + 0.10 * n2)[:, None], 0.40 + 0.18 * i, 0.9)
    A.lay(np.clip(0.30 + 0.55 * n1 + 0.35 * n2, 0, 0.8), (0.265, 0.268, 0.265), 0.62, 0.55)
    A.lay(np.clip(sm(420, 0, z + 160 * n1) * (0.40 + 0.9 * n2 + 0.4 * n3), 0, 0.75), (0.440, 0.440, 0.425), 0.86, 0.05)
    A.h += 0.10 * n2 + 0.05 * n3
    w = A.on("weld")
    A.lay(w * 0.7, (0.210, 0.212, 0.210), 0.56, 0.6)
    # the eye and the nuts are stainless, scratched bright on the inside where steel has hung in it
    q = A.on("eye", "bolt")
    A.lay(q, np.array([0.420, 0.415, 0.400], F) * (1 + 0.12 * n3)[:, None], 0.30 + 0.06 * n2, 1.0)
    ring = A.on("eye") * sm(12, 2, np.abs(np.hypot(x - 70, z - 1120) - 22))
    A.lay(ring * np.clip(0.55 + 0.8 * n3, 0, 1), (0.560, 0.555, 0.540), 0.22, 1.0)
    c = A.on("cap")
    A.lay(c, np.array([0.300, 0.028, 0.018], F) * (1 + 0.12 * n2)[:, None], 0.52, 0.0)
    A.lay(c * np.clip(0.25 + 0.6 * n2, 0, 0.5) * sm(0.2, 0.9, n[:, 2]), (0.330, 0.110, 0.085), 0.80)
    # two bands of red and white tape: somebody will come round a corner here with a red lamp
    for z0, z1, col in ((1010, 1058, (0.340, 0.022, 0.014)), (962, 1010, (0.500, 0.490, 0.455))):
        b = A.on("tube") * sm(z0 - 0.3, z0 + 0.3, z) * sm(z1 + 0.3, z1 - 0.3, z)
        A.lay(b, np.array(col, F) * (1 + 0.06 * n2)[:, None], 0.44, 0.0)
        A.lay(b * sm(0.24, 0.42, fbm(p, 22, 21, 4) + 0.3 * n1) * 0.8, (0.300, 0.300, 0.295), 0.60, 0.5)
        A.h += b * 0.16
    # rock dust and mud at its foot
    A.lay(sm(230, 10, z + 120 * n1 + 40 * n2) * np.clip(0.62 + 0.7 * n2 + 0.5 * n3, 0, 1) * 0.88, (0.185, 0.155, 0.112), 0.95, 0.0)
    A.lay(sm(0.40, 0.95, n[:, 2]) * np.clip(0.35 + 0.6 * n2 + 0.4 * n3, 0, 0.9) * (z < 60), (0.230, 0.205, 0.160), 0.96, 0.0)
    A.lay(sm(0.55, 0.15, A.ao) * 0.6, (0.050, 0.043, 0.034), 0.93, 0.0)
    A.lay(e * (z < 40) * 0.35, (0.150, 0.075, 0.035), 0.85, 0.2)


# ------------------------------------------------------------------ the clipboard
W, H = 230.0, 318.0
PW, PH = 210.0, 297.0
LIFT = lambda x, y: 0.5 + 9.0 * np.clip((-y - 60) / 88, 0, 1) ** 2.2 * np.clip(0.35 + 0.65 * (x + 105) / 210, 0, 1) + 0.5 * np.sin(x / 31 + y / 47)      # noqa: E731  the wind has been at its lower corner


def rounded(w, h, r, n=7):
    return np.concatenate([np.array([(sx * (w / 2 - r) + r * math.cos(t), sy * (h / 2 - r) + r * math.sin(t)) for t in np.linspace(a, a + PI / 2, n)]) for sx, sy, a in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI))])


def clipboard(m):
    k = dict(obj="Clipboard")
    m.slab("board", rounded(W, H, 12), [], 3.0, 0.7, lambda q, h: np.stack([q[:, 0], q[:, 1], np.broadcast_to(h, q[:, 0].shape) - 3.0], -1), step=30, dens=0.55, **k)
    X, Y = np.meshgrid(np.linspace(-PW / 2, PW / 2, 42), np.linspace(-PH / 2 - 6, PH / 2 - 6, 58), indexing="ij")
    P = np.stack([X, Y, 0.35 + LIFT(X, Y)], -1)
    m.grid("paper", P, np.stack([X, Y], -1), np.stack([X, Y, 0 * X], -1), obj="Clipboard", dens=1.7)
    m.grid("back", P - [0, 0, 0.18], np.stack([-X, Y], -1), np.stack([X, Y, 0 * X], -1), flip=True, obj="Clipboard", dens=0.4)
    # the clip: a sprung plate over a roll, its lip on the paper
    s = np.linspace(0, 1, 26)
    prof = spline([(128, 7.5), (139, 9.5), (150, 14), (157, 15.5), (163, 11), (164, 3.5), (160, 0.4)], 8)
    x = np.linspace(-1, 1, 23)
    wide = 57 - 9 * np.clip((prof[:, 0] - 141) / 18, 0, 1)
    P = np.stack([x[:, None] * wide[None], np.broadcast_to(prof[:, 0], (23, len(prof))), np.broadcast_to(prof[:, 1], (23, len(prof))) - 0.8 * np.abs(x[:, None]) ** 5], -1)
    K.sheet(m, "Clipboard", P, 0.9, ("chrome", "chrome"), rim="chrome", dens=1.2)
    m.tube("chrome", line((-54, 157, 6.4), (54, 157, 6.4), 9), 4.6, 16, **k)
    for sx in (-1, 1):
        m.lathe("chrome", [(0.01, 4.4), (3.4, 4.0), (5.2, 2.2), (5.4, 0)][::-1], 18, np.eye(3), V3(sx * 40, 121, 0.0), smooth=60, **k)
    # a biro on a string, under the clip
    b = rot((0, 0, 1), 7) @ rot((0, 1, 0), 90)
    at = V3(-52, 114, 14.6)
    m.lathe("biro", [(0.01, 0), (0.5, 0), (1.4, 5), (3.6, 9), (4.0, 12), (4.0, 118), (3.8, 120)], 6, b, at, smooth=25, dens=1.2, **k)
    m.lathe("cap", [(4.3, 104), (4.9, 104.6), (4.9, 141), (4.2, 143), (0.01, 143.4)], 18, b, at, smooth=45, dens=1.2, **k)
    m.box("cap", tuple(at + b @ np.array([-6.0, 0, 122])), (1.6, 3.4, 38), 0.6, M=b, **k)


def form():
    """What stands on it: the print, the pen, and the grey of the boxes; pixels per millimetre."""
    px = 9.0
    ink, pen, tone = (np.zeros((int(PH * px), int(PW * px)), F) for _ in range(3))
    from td_under24_paper import rule
    words(ink, px, "GRAYBRIDGE BOROUGH COUNCIL", 16, 18, 5.0, BOLD, anchor="ls", gap=0.25)
    words(ink, px, "Public Safety with Graybridge Fire and Rescue", 16, 23.6, 3.4, SANS, anchor="ls")
    words(ink, px, "GPS 7b", 194, 18, 4.0, BOLD, anchor="rs")
    rule(ink, px, 16, 194, 27.5, 0.7)
    words(ink, px, "PERSONS BELOW GROUND", 16, 40, 8.2, BOLD, anchor="ls", gap=0.2)
    words(ink, px, "One form for each descent. It stays at the edge until everybody on it is up.", 16, 46, 3.4, SANS, anchor="ls")

    def box(x0, y0, x1, y1, t=0.32):
        for a, b, c, d in ((x0, x1, y0, 0), (x0, x1, y1, 0)):
            rule(ink, px, a, b, c, t)
        for a in (x0, x1):
            ink[int(y0 * px):int(y1 * px), int((a - t / 2) * px):int((a + t / 2) * px) + 1] = 1.0

    g = rng(51)

    def by_hand(text, x, y, size):
        for w in text.split(" "):
            for c in w:
                f = size * g.uniform(0.95, 1.06)
                words(pen, px, c, x + g.normal(0, 0.12), y + g.normal(0, 0.32), f, HAND, anchor="ls", bold=0.085)
                from PIL import ImageFont
                x += ImageFont.truetype(HAND, 200).getlength(c) / 200 * f + 0.16
            x += size * 0.34
        return x
    y = 52.0
    for label, hand, x0, x1, drop in (("Place", "Gantry Street, main shaft", 16, 128, 0), ("Date", "Sat 17 April", 128, 194, 1), ("Depth, if known", "57 m", 16, 82, 0), ("Way down", "2 ropes, bolts 1 + 2", 82, 194, 1)):
        box(x0, y, x1, y + 15)
        words(ink, px, label, x0 + 2, y + 4.3, 3.1, SANS, anchor="ls")
        by_hand(hand, x0 + 5, y + 12.0, 8.4)
        y += 15 * drop
    y += 7
    words(ink, px, "Names. Whoever leads goes on top.", 16, y, 3.8, BOLD, anchor="ls")
    y += 3
    tone[int(y * px):int((y + 7) * px), int(16 * px):int(194 * px)] = 1
    for x0, x1, t in ((16, 26, ""), (26, 112, "Name"), (112, 140, "Down"), (140, 168, "Up"), (168, 194, "Seen by")):
        box(x0, y, x1, y + 7)
        words(ink, px, t, x0 + 2, y + 4.9, 3.1, BOLD, anchor="ls")
        for i in range(6):
            box(x0, y + 7 + 13 * i, x1, y + 20 + 13 * i, 0.22)
    for i in range(6):
        words(ink, px, str(i + 1), 21, y + 15.4 + 13 * i, 4.0, SANS, anchor="ms")
    for i, (a, b) in enumerate((("Eli", "16.40"), ("Callum R.", "17.55"))):
        by_hand(a, 30, y + 16.6 + 13 * i, 9.6)
        by_hand(b, 116, y + 16.4 + 13 * i, 7.6)
    y += 7 + 13 * 6 + 8
    words(ink, px, "Persons down", 16, y + 6, 3.8, BOLD, anchor="ls")
    box(46, y, 62, y + 10)
    by_hand("2", 51, y + 8.6, 11.0)
    words(ink, px, "Persons up", 78, y + 6, 3.8, BOLD, anchor="ls")
    box(104, y, 120, y + 10)
    words(ink, px, "Signed", 132, y + 6, 3.8, BOLD, anchor="ls")
    rule(ink, px, 146, 194, y + 8.5, 0.25)
    by_hand("L Ward", 150, y + 7.6, 10.5)
    y += 20
    for t in ("If the two numbers are not the same the site stays manned.", "Lamps: white for work, red on the way. Radio channel 4. No one goes down alone.", "Found objects are handed in with this form. Nobody takes a stone home."):
        words(ink, px, t, 16, y, 3.2, SANS, anchor="ls")
        y += 4.6
    words(ink, px, "GBC 7b  04/26", 194, PH - 9, 2.6, SANS, anchor="rs")
    return ink, pen, tone, px


def paint_clipboard(A):
    p, n, l = A.p, A.n, A.l
    n1, n2, n3 = fbm(p, 90, 1), fbm(p, 14, 2), fbm(p, 1.6, 3, 3)
    e = edges(A)
    fibre = fbm(p * np.array([1, 1, 4], F), 2.4, 7, 4)
    A.lay(np.ones(A.k, F), np.array([0.120, 0.072, 0.040], F) * (1 + 0.20 * n1 + 0.34 * fibre)[:, None], 0.52, 0.0)
    A.lay(sm(0.4, 0.9, e + 0.4 * n2) * 0.7, (0.205, 0.140, 0.088), 0.86)
    A.h += 0.05 * fibre
    a = A.on("paper", "back")
    A.lay(a, np.array([0.640, 0.630, 0.590], F) * (1 + 0.035 * n1 + 0.015 * n3)[:, None], 0.88, 0.0)
    ink, pen, tone, px = form()
    q = A.on("paper")
    u, v = l[:, 0] + PW / 2, PH / 2 - 6 - l[:, 1]
    A.lay(q * read(tone, px, u, v), (0.400, 0.400, 0.385), 0.88)
    A.lay(q * read(ink, px, u, v) * 0.94, (0.020, 0.020, 0.022), 0.82)
    A.lay(q * read(pen, px, u, v) * (0.86 + 0.14 * n3), (0.016, 0.026, 0.110), 0.60)
    # somebody has held it with a wet glove, and it has been rained on once
    d = np.hypot((l[:, 0] - 84) / 17, (l[:, 1] + 96) / 13) + 0.25 * n2
    A.lay(q * sm(1.0, 0.7, d) * 0.42, (0.270, 0.215, 0.150), 0.90)
    for x0, y0, r in ((-60, 40, 6.5), (-41, 22, 4.0), (28, -40, 5.0), (52, 88, 3.6), (-20, -84, 4.4), (71, 14, 3.0)):
        d = np.hypot(l[:, 0] - x0, l[:, 1] - y0) / r + 0.12 * n2
        A.lay(q * (0.10 * sm(1.0, 0.9, d) + 0.22 * sm(0.12, 0.0, np.abs(d - 0.98))), (0.400, 0.370, 0.310), 0.90)
        A.h += q * 0.10 * sm(1.0, 0.5, d)
    A.lay(q * np.clip(sm(9, 0, np.minimum(u, np.minimum(PW - u, PH - v))) * (0.35 + 0.8 * n2), 0, 0.5), (0.430, 0.395, 0.320), 0.90)
    c = A.on("chrome")
    A.lay(c, np.array([0.560, 0.560, 0.560], F) * (1 + 0.05 * n2)[:, None], 0.17 + 0.06 * np.abs(n2) + 0.05 * np.abs(n3), 1.0)
    A.lay(c * sm(0.52, 0.74, n2 + 0.5 * n3 + 0.30 * e) * 0.6, (0.200, 0.135, 0.085), 0.80, 0.2)
    b = A.on("biro")
    A.lay(b, (0.480, 0.490, 0.500), 0.20, 0.0)
    A.lay(A.on("cap"), (0.012, 0.030, 0.150), 0.32, 0.0)
    A.lay(sm(0.50, 0.12, A.ao) * 0.4 * ~a, (0.040, 0.034, 0.028), 0.9, 0.0)


THINGS = {"Chair": (chair, paint_chair, 4096, 2048, 80.0, [((0, 0, 205), (460, 570, 400)), ((-262, 0, 630), (60, 570, 480))]),
          "Stake": (stake, paint_stake, 2048, 1024, 60.0, [((0, 0, 10), (210, 210, 20)), ((0, 0, 600), (54, 54, 1190))]),
          "Clipboard": (clipboard, paint_clipboard, 4096, 2048, 30.0, [((0, 0, 4), (W, H, 14))])}

if __name__ == "__main__":
    for name in [a for a in sys.argv[1:] if a in THINGS] or list(THINGS):
        make, paint, wide, high, far, boxes = THINGS[name]
        m = G.Mesh()
        m.cut = 1300.0
        make(m)
        A = bake(name, m, paint, wide, high, rays=32, far=far)
        write(name, [(A, name, name)], boxes)