"""THE DROP - mission 1.8: SM_Cordon_Spanner, a used 17 mm combination spanner with a loop of cord through its ring (Linux side). Origin where the fist holds it, X along the shaft to the
open end, Z the flat's normal. 190 mm long."""
import math
import sys

import numpy as np

import td_cordon_bolt as B
import td_cordon_lib as K
import td_cordon_metal as X
from td_cordon_lib import F, TAU, fbm, mix, sm, smin, spline

O = "SM_Cordon_Spanner"
RING, OPEN = np.array([-83.0, 0.0]), np.array([81.0, 0.0])


def half(x, y):
    """Half the thickness at a place: drop forged, thickest at the heads, the shaft an I with a hollow in its face."""
    d0, d1 = np.hypot(x - RING[0], y), np.hypot(x - OPEN[0], y)
    h = 2.55 + 1.65 * sm(18, 9, d0) + 0.95 * sm(24, 12, d1)
    shaft = sm(-66, -56, x) * sm(56, 46, x)
    w = 5.6 + 1.0 * np.abs(x) / 60
    hollow = sm(0.62, 0.42, np.abs(y) / w) * shaft
    return h - 0.75 * hollow - 0.5 * sm(0.55, 1.0, np.abs(y) / w) * shaft


def outline():
    a = math.radians(15)

    def f(x, y):
        ring = np.hypot(x - RING[0], y) - 12.6
        head = np.hypot((x - OPEN[0]) / 1.02, y) - 18.4
        w = 5.4 + 0.022 * np.abs(x + 4)
        shaft = np.maximum(np.abs(y) - w, np.abs(x) - 72)
        o = smin(smin(ring, shaft, 7), head, 10)
        # the mouth, 17 mm between its flats, set at 15 degrees
        u, v = (x - OPEN[0] - 2.5) * math.cos(a) + y * math.sin(a), -(x - OPEN[0] - 2.5) * math.sin(a) + y * math.cos(a)
        mouth = np.maximum(np.abs(v) - 8.6, -u - 5.0)
        mouth = smin(mouth, np.hypot(u + 3.4, v) - 7.2, 0.5)
        return -smin(-o, mouth, 2.2)
    return K.contour(f, (-100, -24), (104, 24), 0.12, lambda c: 1.7 - 0.7 * (np.abs(c[:, 0]) > 56))


def bihex():
    t = np.linspace(0, -TAU, 73)[:-1]
    r = 8.62 + 1.05 * np.abs(((np.degrees(t) / 30) % 1) - 0.5) * 2
    return np.stack([RING[0] + r * np.cos(t), r * np.sin(t)], 1)


def build():
    m = K.Mesh(70)

    def place(q, h):
        return np.column_stack([q[:, 0], q[:, 1], h / 5.0 * half(q[:, 0], q[:, 1]) + 0.010 * 0 * h])
    m.slab("steel", outline(), [bihex()], 10.0, 1.9, place, 2.6, dens_back=1.0, obj=O)
    r = 1.45
    c = np.array([RING[0], 0, 0])
    loop = spline([c + p for p in ([7.2, 0, -1.0], [2.5, 1.2, 6.0], [-10, 3, 7.0], [-26, 9, 2.0], [-46, 14, -2.4], [-60, 6, -3.2], [-55, -7, -2.6], [-38, -9, -3.0], [-22, -3.5, -6.4], [-6, -1.5, -7.2], [3.5, -0.8, -5.2])], 60, True)
    m.tube("cord", loop, r, 8, caps=False, obj=O)
    k = c + np.array([-57.5, 0.5, -3.0])
    q = np.linspace(0, TAU * 2.1, 34)
    m.tube("cord", np.stack([k[0] - 2.0 + 0.42 * q, k[1] + 3.1 * np.cos(q), k[2] + 2.7 * np.sin(q)], 1), r, 8, obj=O)
    m.tube("cord", spline([k + [-2, 1, 0], k + [-9, 4, 0.5], k + [-17, 3, -1.5]], 10), r, 8, obj=O)
    m.tube("cord", spline([k + [-2, -1, 0], k + [-8, -5, -0.5], k + [-13, -9, 0.5]], 10), r, 8, obj=O)
    return m


def paint(A):
    p, l, q = A.p, A.l, A.on("steel")
    edge = sm(0.35, 0.80, 1 - A.rays(24, 1.3, inner=True))
    x, y = l[:, 0], l[:, 1]
    # chrome vanadium: satin plate on the shaft, ground bright at the heads, worn grey at the mouth, brown where the plate has gone
    X.steel(A, q, 401, 0.36, 0.33, age=0.55, film=0.12, stain=0.5, pits=1.0, grain=np.stack([y, x, l[:, 2]], 1), tint=(1.0, 0.99, 0.965))
    jaw = q * np.clip(sm(15, 5, np.abs(np.hypot(x - OPEN[0] - 3, y) - 9)) * (x > 72) + sm(12.0, 9.6, np.hypot(x - RING[0], y)), 0, 1)
    A.lay(jaw * (0.45 + 0.8 * fbm(p, 3, 402)), (0.34, 0.33, 0.315), 0.42, 1.0)
    X.rubbed(A, q * 1.0, edge, 0.75, 9)
    X.scratches(A, (q * (0.6 + 0.4 * (np.abs(x) > 58))).astype(F), 411, 2600, (0.8, 12), 0.62, 0.004, 1.0)
    rust = sm(0.24, 0.56, fbm(p, 3.0, 421, 5) + 0.30 * edge * (fbm(p, 14, 424) > 0.0) + 0.40 * (1 - A.ao) + 0.25 * fbm(p, 22, 425)) * q
    A.lay(rust * 0.72, np.array([0.092, 0.047, 0.024]) * (1 + 0.7 * fbm(p, 0.7, 422, 3))[:, None], 0.80, 0.15)
    A.h += rust * 0.03 * fbm(p, 0.5, 423, 3)
    # what it says on the shaft: the size, raised by the die, and nothing else
    t = np.where(q & (l[:, 2] > 3.0) & (np.abs(x) < 50))[0]
    s, own, let = X.struck([("17", -4.5, -3.0, 6.0, 4.4)], 7, 0.0)
    d, _ = K.seg_dist(np.stack([x[t], y[t]], 1), s)
    A.h[t] += 0.32 * sm(0.75, 0.35, d)
    v = np.zeros(A.k, F)
    v[t] = np.exp(-((d - 0.85) / 0.28) ** 2)
    A.lay(v * 0.8, (0.045, 0.037, 0.030), 0.9, 0.0)
    v[t] = sm(0.55, 0.25, d)
    A.lay(v * 0.7, (0.60, 0.59, 0.57), 0.30, 1.0)
    # a hand's grease and mud on the shaft
    hand = q * sm(70, 30, np.abs(x)) * sm(-0.02, 0.34, fbm(p, (18, 7, 7), 431, 4) + 0.4 * (1 - A.ao))
    A.lay(hand * 0.72, np.array([0.105, 0.078, 0.052]) * (1 + 0.5 * fbm(p, 0.9, 432, 3))[:, None], 0.86, 0.0)
    X.dust(A, q * 1.0, 433, 1.0, dirt=(0.040, 0.031, 0.023), lo=0.42, hi=0.80, lying=0.05)
    B.braid(A, A.on("cord"), (0.20, 0.235, 0.075), 440, 1.35, 0.75, (0.05, 0.05, 0.045))


if __name__ == "__main__":
    A = K.Atlas(build(), 2048, 1024, name="Spanner", rays=32, far=8.0)
    paint(A)
    A.save("Spanner")
    A.fbx(O, "M_Cordon_Spanner")
    if "look" in sys.argv:
        K.stage(1.0, floor=False)
        A.object(O, mat=K.textured("Spanner"))
        K.shoot("/tmp/cordon/w/Spanner.png", (-20, -120, 230), (-14, 0, 0), 48, (1100, 560), 10, lamp=0.6)
        K.shoot("/tmp/cordon/w/Spanner2.png", (120, -60, 60), (76, 0, 0), 50, (760, 560), 10, lamp=0.2)
