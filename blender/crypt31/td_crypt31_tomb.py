"""THE DROP - mission 3.1: the chest tomb of Sir Edmund, who was brought over from the old church. td_crypt31_gear.py runs it. Millimetres; Unreal's +y is -y here.
It is made round the origin and set down at its place afterwards (SHIFT): the origin of the mesh is the shaft's mouth."""
import math

import numpy as np

from td_below22_kit import F, V3, fbm, sm
from td_crypt31_hand import block
from td_garage_lib import smin
from td_under24_paper import read, words

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
AT = V3(0, 0, 0)
SHIFT = {"SM_Crypt31_Tomb": (-6500.0, 3950.0, 0.0)}
HX, HY, TOP, LID = 1050.0, 475.0, 655.0, 752.0                       # half its length and width; where the lid begins; the lid's upper side
CARDO = "/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Bold.ttf"


def arcade(u, z, half, n):
    """How far the side of the chest stands out: pointed arches side by side, a shield in each, a foot and a cornice."""
    w = 2 * half / n
    c = np.mod(u + half, w) - w / 2
    k = np.floor((u + half) / w)
    a, spring = w / 2 - 34, 300.0
    R = 1.35 * a
    head = np.maximum(np.hypot(np.abs(c) + (R - a), z - spring) - R, spring - 1e6 - z)
    d = np.where(z > spring, head, np.abs(c) - a)
    d = np.maximum(d, 96 - z)
    out = -30.0 * sm(5, -11, d) + 10.0 * np.exp(-((d - 11) / 7.0) ** 2) * (z > 96)
    hw = np.where(z > 262, 66.0, 66.0 * np.sqrt(np.clip(1 - (np.clip(262 - z, 0, None) / 112.0) ** 2, 0, 1)))
    s = np.maximum(np.abs(c) - hw, np.maximum(z - 338, 150 - z))     # a shield in each, and what is left of its arms
    out = out + 20.0 * sm(5, -7, s)
    e = np.where(np.mod(k, 3) == 0, np.abs(c) - 11, np.where(np.mod(k, 3) == 1, np.abs(z - 262 + 0.8 * np.abs(c)) - 13, np.abs(z - 262) - 13))
    out = out + 5.0 * sm(4, -5, e) * sm(-6, -16, s)
    out = out + 34.0 * sm(84, 40, z) + 9.0 * np.exp(-((z - 92) / 7.0) ** 2)
    return out + 30.0 * sm(586, 640, z) + 8.0 * np.exp(-((z - 582) / 8.0) ** 2)


def worn(P, seed, k=1.0):
    return k * (3.0 * fbm(P, 130, seed, 4) + 1.4 * fbm(P, 30, seed + 1, 4) - 9.0 * sm(0.30, 0.62, fbm(P, 75, seed + 2, 4)))


def chest(m, o):
    for axis, half, off, s in ((0, HX, HY, -1), (0, HX, HY, 1), (1, HY, HX, -1), (1, HY, HX, 1)):
        n = 5 if axis == 0 else 2
        u = np.linspace(-half - 34, half + 34, int(half * 2 / 6.0))
        z = np.linspace(-4, TOP + 2, 112)
        U, Z = np.meshgrid(u, z, indexing="ij")
        h = arcade(np.clip(U, -half + 1, half - 1), Z, half - 20, n)
        lim = np.maximum(np.abs(U) - half, 0)                        # round the corner the mouldings meet
        base = np.where(np.abs(U) > half, np.maximum(h, 0), h)
        P = np.stack([U, s * (off + base), Z] if axis == 0 else [s * (off + base), U, Z], -1)
        lip = np.minimum(np.abs(U), half + np.maximum(h, 0.0)) * np.sign(U)
        P[..., axis] = np.where(lim > 0, lip, U)
        Q = P.reshape(-1, 3)
        P[..., 1 - axis] += s * worn(Q, 3 + axis).reshape(U.shape)
        right = -s if axis == 0 else s
        m.grid("side", P + AT, np.stack([U * right, Z], -1), np.stack([U, Z, 0 * U + (axis * 2 + (s > 0))], -1), flip=(s > 0) if axis == 0 else (s < 0), obj=o, dens=1.0, smooth=50)


def lid(m, o):
    hx, hy = HX + 62, HY + 60

    def chipped(P):
        Q = P.reshape(-1, 3)
        e = np.minimum(hx - np.abs(P[..., 0]), hy - np.abs(P[..., 1]))
        n = fbm(Q, 62, 9, 4).reshape(P.shape[:-1])
        P = P + (2.0 * fbm(Q, 150, 8, 3).reshape(P.shape[:-1]))[..., None] * [0.4, 0.4, 1]
        return P - (np.sign(P) * [1, 1, 0.6]) * (15 * sm(0.18, 0.55, n) * sm(26, 0, e))[..., None]
    m.box("lid", tuple(V3(0, 0, (TOP + LID) / 2)), (2 * hx, 2 * hy, LID - TOP), 9.0, seg=2, n=(110, 54, 7), deform=chipped, at=AT + [0, 0, (TOP + LID) / 2], obj=o, dens=1.0)


def seg(P, a, b, ra, rb):
    a, b = np.asarray(a, F), np.asarray(b, F)
    d = b - a
    t = np.clip(((P - a) @ d) / float(d @ d), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def ball(P, c, r):
    r = np.asarray(r, F)
    q = (P - np.asarray(c, F)) / r
    n = np.linalg.norm(q, axis=1)
    return (n - 1) * n / np.maximum(np.linalg.norm(q / r, axis=1), 1e-6)


def knight(P):
    """He lies on his back, his head to the west, a small lion at his feet. Four hundred years of hands and sleeves have been over him."""
    f = ball(P, (-330, 0, 92), (330, 182, 92))
    f = smin(f, ball(P, (-440, 0, 118), (190, 172, 86)), 40)
    f = smin(f, ball(P, (20, 0, 82), (210, 150, 78)), 40)
    f = smin(f, ball(P, (190, 0, 74), (250, 176, 70)), 34)           # the skirt of his coat
    for s in (-1, 1):
        f = smin(f, seg(P, (120, s * 74, 78), (490, s * 70, 84), 70, 54), 24)
        f = smin(f, ball(P, (490, s * 70, 100), (56, 48, 50)), 16)   # knee pieces
        f = smin(f, seg(P, (490, s * 70, 80), (842, s * 60, 66), 52, 38), 18)
        f = smin(f, seg(P, (850, s * 60, 62), (892, s * 74, 158), 38, 26), 16)
        f = smin(f, seg(P, (-560, s * 176, 112), (-300, s * 214, 92), 62, 48), 26)
        f = smin(f, ball(P, (-575, s * 170, 130), (72, 64, 56)), 18)
        f = smin(f, seg(P, (-300, s * 214, 92), (-352, s * 26, 196), 46, 31), 18)
    hands = np.maximum(seg(P, (-350, 0, 188), (-430, 0, 262), 34, 24), (P[:, 2] - 236) + 0.25 * (P[:, 0] + 380))                      # his hands have been broken off at the fingers
    f = smin(f, hands, 14)
    f = smin(f, seg(P, (-660, 0, 104), (-560, 0, 104), 98, 122), 30)
    head = smin(ball(P, (-775, 0, 142), (124, 98, 100)), seg(P, (-800, 0, 150), (-905, 0, 142), 78, 22), 34)
    face = ball(P, (-742, 0, 214), (74, 50, 34))                     # the open helmet, and what is left of a face in it
    head = np.maximum(head, -face)
    head = np.minimum(head, smin(ball(P, (-744, 0, 168), (62, 44, 48)), ball(P, (-738, 0, 212), (22, 9, 12)), 10))
    f = smin(f, head, 16)
    f = np.minimum(f, block(P, (-800, 0, 26), (150, 226, 44), 34) + 5 * np.cos(P[:, 1] / 38) * np.cos(P[:, 0] / 38))
    belt = np.abs(P[:, 0] - 40) - 15
    f = np.minimum(f, np.maximum(ball(P, (20, 0, 82), (222, 163, 90)), belt))
    f = np.minimum(f, seg(P, (-70, -206, 74), (690, -182, 40), 19, 14))                                                              # the sword at his side
    f = np.minimum(f, seg(P, (-62, -262, 82), (-52, -146, 84), 13, 13))
    f = np.minimum(f, smin(seg(P, (-70, -206, 76), (-190, -208, 86), 13, 13), ball(P, (-200, -208, 88), (24, 24, 24)), 6))
    lion = smin(ball(P, (952, -14, 58), (62, 150, 54)), ball(P, (944, 104, 92), (58, 62, 66)), 24)
    lion = smin(lion, ball(P, (918, 124, 120), (44, 46, 46)), 14)
    lion = smin(lion, seg(P, (900, 134, 110), (866, 146, 100), 27, 20), 10)
    for x, y in ((944, 92), (950, 152)):
        lion = smin(lion, ball(P, (x, y, 164), (13, 13, 20)), 8)
    lion = smin(lion, seg(P, (912, 88, 26), (852, 104, 16), 23, 19), 12)
    lion = smin(lion, seg(P, (950, -140, 40), (892, -168, 26), 18, 12), 14)
    lion = smin(lion, seg(P, (892, -168, 26), (862, -110, 22), 12, 11), 8)
    f = np.minimum(f, lion)
    f = f + 5.0 * fbm(P, 110, 31, 3) + 8.0 * sm(0.34, 0.66, fbm(P, 95, 33, 3))
    return np.maximum(f, -(P[:, 2] + 4))


def tomb(m, o="SM_Crypt31_Tomb"):
    chest(m, o)
    lid(m, o)
    seat = AT + [0, 0, LID - 2]
    m.soft("knight", lambda P: knight(P - seat.astype(F)), seat + [-990, -300, -8], seat + [1070, 300, 300], 7.0, 30000, angle=78.0, obj=o, dens=1.1, whole=True, drop=lambda c, n: c[:, 2] < LID + 1.0)


def paint_tomb(A):
    p, q = A.p, A.on
    A.ao = A.rays(32, 220.0, bias=1.2)                               # started close to the stone, the rays of its two ends hit the stone itself
    n1, n2, n3 = fbm(p, 420, 1, 4), fbm(p, 62, 2, 5), fbm(p, 7.0, 3, 4)
    A.lay(np.ones(A.k), np.array([0.210, 0.196, 0.166], F) * (1 + 0.12 * n1 + 0.12 * n2 + 0.08 * n3)[:, None], 0.74)
    vein = sm(0.022, 0.004, np.abs(fbm(p * np.array([0.5, 1, 1], F), 190, 7, 5, 0.6)))
    A.lay(vein * 0.35, (0.120, 0.098, 0.074), 0.72)
    A.h += 0.8 * n2 + 0.45 * n3
    pit = sm(0.30, 0.50, fbm(p, 14, 8, 4, 0.6)) * sm(-0.1, 0.4, n2)
    A.lay(pit * 0.5, (0.090, 0.078, 0.060), 0.88)
    A.h -= pit * 1.4
    side, li, kn = q("side"), q("lid"), q("knight")
    # round the edge of the lid runs what is left of an inscription
    rim = li & (np.abs(A.n[:, 2]) < 0.4)
    for south, text in ((True, "HERE  LIETH  SIR  EDMVND  GRAYE  KNIGHT  THAT  DIED"), (False, "ON  SAINT  LVCYS  DAY  +  GOD  HAVE  MERCY  ON  HIM  AMEN")):
        im = np.zeros((int(97 * 2.4), int(2224 * 2.4)), F)
        words(im, 2.4, text, 1112, 67, 60.0, CARDO, gap=2.0)
        k = np.where(rim & ((A.n[:, 1] < -0.5) if south else (A.n[:, 1] > 0.5)))[0]
        w = np.zeros(A.k, F)
        w[k] = read(im, 2.4, 1112 + p[k, 0] * (1 if south else -1), LID - p[k, 2])
        w *= sm(0.42, 0.10, n2 + 0.4 * n1)
        A.h -= 2.6 * w
        A.lay(w * 0.55, (0.060, 0.050, 0.038), 0.9)
    mail = kn & (np.hypot((p[:, 0] + 610) / 150, p[:, 1] / 190) < 1) & (p[:, 2] < LID + 215)
    A.h += mail * sm(0.35, -0.1, n1 + 0.5 * n2) * 0.9 * np.sin(p[:, 0] * TAU / 9.0 + np.sin(p[:, 1] * TAU / 9.0) * 1.2)                 # the mail at his throat
    hem = kn * np.exp(-((p[:, 0] - 395 - 6 * np.sin(p[:, 1] / 16)) / 5.0) ** 2) * (p[:, 2] < LID + 160)
    A.h += hem * 2.0
    prow = A.rays(14, 26.0, True, bias=1.2)
    up = sm(0.30, 0.90, A.n[:, 2])
    rub = np.clip(sm(0.62, 0.35, prow) * (0.6 + 0.8 * n2) * (kn + 0.6 * li + 0.35 * side), 0, 1)              # what hands have polished
    A.lay(rub * 0.45, (0.265, 0.250, 0.215), 0.50)
    A.lay(up * np.clip(0.60 + 0.7 * n1 + 0.4 * n2 - 0.7 * rub, 0, 1) * 0.55, np.array([0.105, 0.096, 0.080], F) * (1 + 0.2 * n3)[:, None], 0.95)                                  # dust
    A.lay(sm(0.75, 0.30, A.ao) * 0.72, np.array([0.046, 0.039, 0.029], F) * (1 + 0.2 * n3)[:, None], 0.93)
    low = side * sm(360, 30, p[:, 2] + 170 * n1)
    A.lay(low * 0.62, np.array([0.066, 0.058, 0.040], F) * (1 + 0.25 * n2)[:, None], 0.60)
    lime = side * sm(0.32, 0.42, fbm(p, 110, 12, 5) + 0.15 * sm(260, 40, p[:, 2]))                                                    # whoever whitewashed the wall was not careful
    A.lay(lime * 0.75, (0.300, 0.290, 0.255), 0.88)
    A.h += lime * 0.4
    im = np.zeros((int(300 * 3), int(420 * 3)), F)                   # boys have been down here
    words(im, 3, "J.K. 1911", 120, 60, 34.0, CARDO)
    words(im, 3, "T. HALE", 250, 128, 26.0, CARDO)
    words(im, 3, "R + M", 130, 190, 40.0, CARDO)
    k = np.where(li & (A.n[:, 2] > 0.7) & (p[:, 1] < -300))[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 3, p[k, 0] + 560, -300 - p[k, 1])
    A.h -= 0.9 * w
    A.lay(w * 0.45, (0.255, 0.242, 0.210), 0.8)
    wax = li * (A.n[:, 2] > 0.6) * sm(1.0, 0.8, np.hypot((p[:, 0] - 820) / 52, (p[:, 1] + 395) / 38) + 0.35 * n2)                       # a candle stood here
    A.lay(wax * 0.92, (0.330, 0.305, 0.235), 0.42)
    A.h += wax * 3.0
    A.r = np.clip(A.r, 0.40, 1)


GROUPS = {"Tomb": (tomb, paint_tomb, 4096, 4096, 220.0, 2400)}
