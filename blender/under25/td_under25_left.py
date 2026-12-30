"""THE DROP - what people have left in the drift of mission 2.5: the miners' tallow stubs on their lumps of clay; a surveyor's bolts, the line she wrote on the rock, her bag and her box.
td_under25_gear.py runs it. Millimetres; the side one looks at is -y here, Unreal's +y."""
import math
import os

import cv2
import numpy as np

import td_below22_kit as K
from td_below22_kit import FIRA, F, G, V3, fbm, rot, sm, spline, strap, unit
from td_garage_lib import cells, smin
from td_under24_paper import read, words
from td_under25_air import MUD, OCHRE, ROCKDUST

rng = np.random.default_rng
TAU = math.tau


# ------------------------------------------------------------------ a tallow stub
def ell(P, c, r):
    q = (P - np.array(c, F)) / np.array(r, F)
    d = np.sqrt((q * q).sum(1))
    return (d - 1) * min(r)


def capsules(P, path, r):
    """How far from a line of balls, whose radius changes along it."""
    path, r = np.asarray(path, F), np.broadcast_to(np.asarray(r, F), (len(path),))
    o = np.full(len(P), 1e3, F)
    for a, b, ra, rb in zip(path[:-1], path[1:], r[:-1], r[1:]):
        lo, hi = np.minimum(a, b) - 14, np.maximum(a, b) + 14
        k = np.where(((P > lo) & (P < hi)).all(1))[0]
        if len(k):
            d = b - a
            t = np.clip(((P[k] - a) @ d) / max(float(d @ d), 1e-6), 0, 1)
            o[k] = np.minimum(o[k], np.linalg.norm(P[k] - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t))
    return o


THUMBS = [((-30, -74, -8), (15, 14, 19)), ((27, -78, -16), (14, 13, 18)), ((-6, -84, -34), (15, 13, 14)), ((-50, -34, -20), (14, 17, 16)), ((51, -36, -8), (13, 17, 17)), ((2, -30, 25), (13, 13, 14)), ((-34, -40, 22), (13, 15, 13))]


def clay(P):
    P = np.asarray(P, F)
    f = smin(ell(P, (2, -36, -16), (43, 41, 32)), ell(P, (0, 2, -18), (54, 19, 43)), 14)
    f = smin(f, ell(P, (2, -58, 2), (22, 22, 12)), 9)
    for c, r in THUMBS:
        f = -smin(-f, ell(P, c, r), 5)
    return f + 2.6 * fbm(P, 34, 51, 3) + 0.7 * fbm(P, 9, 52, 3)


def slope_of(f, p, e=0.6):
    p = np.asarray(p, float)
    Q = np.concatenate([p + e * np.eye(3), p - e * np.eye(3)])
    v = f(Q)
    n = (v[:3] - v[3:]) / (2 * e)
    return float(f(p[None])[0]), n / max(np.linalg.norm(n), 1e-6), np.linalg.norm(n)


def runs(seed=3):
    """Where the tallow ran: down the stub, then over the clay the steepest way."""
    r, out = rng(seed), []
    for a, long, thick in ((-1.45, 74, 2.5), (-2.25, 46, 2.2), (-0.75, 58, 2.3), (-1.95, 96, 2.9), (0.6, 22, 2.0), (2.6, 24, 2.0), (-0.2, 38, 1.9)):
        P = [np.array([11.4 * math.cos(a), -60 + 11.4 * math.sin(a), 55.0 - r.uniform(0, 3)])]
        while P[-1][2] > 15 and len(P) < 30:
            w = 0.25 * math.sin(P[-1][2] / 7 + a)
            P.append(P[-1] + V3(-0.5 * w * math.sin(a), 0.5 * w * math.cos(a), -2.4))
        for _ in range(int(long / 2.2)):
            p = P[-1]
            f, n, g = slope_of(clay, p)
            d = V3(0, 0, -1) - n * (n @ V3(0, 0, -1)) if f < 6 else V3(0.35 * math.cos(a), 0.35 * math.sin(a), -1)
            d = d / max(np.linalg.norm(d), 1e-3)
            p = p + 2.2 * d
            f, n, g = slope_of(clay, p)
            P.append(p - n * (f / max(g, 0.4)) * (f < 3))
        P = np.array(P)
        k = np.linspace(0, 1, len(P))
        out.append((P, thick * (0.85 + 0.25 * np.sin(k * 9 + a)) * np.where(k > 0.93, 1.45, 1.0) * np.where(k < 0.05, 0.8, 1.0)))
    return out


RUNS = []


def tallow(P):
    P = np.asarray(P, F)
    x, y, z = P[:, 0] + 0.02 * (P[:, 2] - 58), P[:, 1] + 60 - 0.03 * (P[:, 2] - 58), P[:, 2]
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    top = 58.5 - 5.0 * np.exp(-((np.mod(a + 1.75 + math.pi, TAU) - math.pi) / 0.42) ** 2) + 1.0 * np.sin(2 * a + 1)
    f = np.maximum(r - 11.3 - 0.35 * np.sin(3 * a + z / 9) - 1.6 * sm(16, 7, z), np.maximum(z - top, 2 - z))
    f = -smin(-f, ell(P, (0, -60, 62), (9.4, 9.4, 9.5)), 1.5)         # the pool it burned in
    if not RUNS:
        RUNS.extend(runs())
    for q, t in RUNS:
        f = smin(f, capsules(P, q, t), 1.8)
    f = smin(f, ell(P, (0, -60, 8), (17, 16, 5.5)) + 1.2 * fbm(P, 12, 53, 2), 3)
    return f + 0.25 * fbm(P, 6, 54, 3)


def stub(m, o="SM_Under25_Stub"):
    """The wall at y = 0; the wick's tip at (0, -60, 70)."""
    m.soft("clay", clay, (-66, -100, -72), (66, 16, 26), 1.3, 2600, whole=True, obj=o, dens=0.8, drop=lambda c, n: c[:, 1] > 9)
    m.soft("tallow", tallow, (-60, -104, -76), (60, 0, 64), 0.85, 5200, obj=o, dens=1.25, drop=lambda c, n: clay(c) < -2.5)
    w = spline(np.array([[0.6, -59.6, 50], [0.3, -59.8, 57], [-0.9, -60.4, 63], [-0.6, -60.6, 67], [0, -60, 70]]), 12)
    m.tube("wick", w, np.linspace(1.35, 0.95, 12), 8, obj=o, dens=2.0)


def paint_stub(A):
    p, q = A.p, A.on
    n1, n2, n3 = fbm(p, 40, 61, 4), fbm(p, 9, 62, 5), fbm(p, 2.0, 63, 4)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.026, 0.02), 0.7)
    c, t, w = q("clay"), q("tallow"), q("wick")
    A.lay(c * 1.0, np.array([0.155, 0.112, 0.068], F) * (1 + 0.14 * n1 + 0.14 * n2 + 0.08 * n3)[:, None], 0.86)
    A.lay(c * sm(0.05, 0.45, n1 + 0.4 * n2) * 0.5, OCHRE * 1.1, 0.85)
    print_ = np.zeros(A.k, F)                                         # the skin of a thumb, still there
    for k, (a, r) in enumerate(THUMBS):
        d = np.linalg.norm((p - np.array(a, F)) / np.array(r, F), axis=1)
        u = p - np.array(a, F)
        s = np.hypot(u[:, 0] * 1.0 + 2 * np.sin(u[:, 2] / 5 + k), u[:, 2] * 0.8 + 5)
        print_ += sm(1.25, 0.95, d) * np.sin(s * TAU / 0.95)
    A.h += c * (0.10 * print_ + 0.45 * n2 + 0.22 * n3)
    e = cells(p, 13.0, 64)                                            # it has dried and torn
    crack = sm(0.9, 0.2, (e[1] - e[0]) * 13.0 + 0.7 * n3) * sm(-0.10, 0.25, n1)
    A.lay(c * crack * 0.85, (0.030, 0.021, 0.013), 0.9)
    A.h -= c * crack * 0.9
    soot = sm(62, 20, np.hypot(x, (y + 22) * 0.8)) * sm(-22, 6, z + 9 * n2 + 5 * n1)       # the flame has licked it for years
    A.lay(c * np.clip(soot * (0.95 + 0.6 * n2 + 0.3 * n3), 0, 1) * 0.95, (0.0085, 0.0080, 0.0078), 0.92)
    A.lay(c * sm(0.6, 0.25, A.ao) * 0.6, (0.028, 0.020, 0.013), 0.9)
    # tallow: yellow with age, clearer where it is thin, grey dust on whatever faces up
    A.lay(t * 1.0, np.array([0.400, 0.275, 0.120], F) * (1 + 0.09 * n1 + 0.10 * n2)[:, None], 0.44 + 0.08 * n2)
    A.lay(t * sm(24, 62, z) * 0.40, (0.480, 0.340, 0.160), 0.40)
    A.lay(t * sm(0.62, 0.30, A.ao) * 0.6, (0.150, 0.092, 0.040), 0.6)
    A.lay(t * sm(0.10, 0.5, n2 + 0.6 * n1) * 0.35, (0.270, 0.185, 0.090), 0.55)
    A.lay(t * sm(-0.1, 0.8, A.n[:, 2] + 0.25 * n1) * np.clip(0.45 + 0.5 * n2 + 0.4 * n3, 0, 1) * 0.65, ROCKDUST * 0.85, 0.88)
    A.lay(t * sm(0.0, 0.35, n1 + 0.5 * n2) * 0.45, (0.130, 0.090, 0.050), 0.75)
    pool = np.hypot(x, y + 60)
    A.lay(t * sm(8.5, 3, pool) * (z > 45) * 0.85, (0.045, 0.030, 0.016), 0.45)
    A.lay(t * sm(0.05, 0.45, fbm(p, 15, 65, 4)) * (z > 46) * 0.4, (0.030, 0.024, 0.018), 0.6)
    A.h += t * (0.10 * n3 + 0.16 * n2)
    A.lay(w * 1.0, np.array([0.012, 0.011, 0.010], F) * (1 + 0.4 * n3)[:, None], 0.95)
    A.lay(w * sm(66, 58, z) * 0.7, (0.090, 0.070, 0.042), 0.85)
    A.h += w * 0.2 * np.sin(A.l[:, 0] * 3.4 + A.l[:, 1])
    A.lay(c * sm(-30, -62, z + 10 * n1) * 0.5, MUD * 1.4, 0.66)
    A.r = np.clip(A.r, 0.36, 1)


# ------------------------------------------------------------------ her hand
# strokes as a pen makes them, in a box one high, y up; "~" before a stroke: round, without corners. After the bar: how wide the letter is
PEN = {"A": ".02,0 .40,1.0;.38,1.0 .80,-.02;.14,.36 .70,.38|.82", "C": "~.78,.84 .52,1 .16,.84 .02,.45 .2,.06 .52,-.02 .8,.14|.80", "D": ".06,1 .04,0;~.0,.98 .36,.98 .76,.72 .74,.3 .4,.0 .02,.01|.80",
       "E": ".06,1 .04,.0;.02,1.0 .62,1.02;.05,.53 .52,.55;.03,.0 .66,.03|.66", "G": "~.74,.86 .5,1.0 .16,.84 .02,.45 .18,.06 .5,-.02 .76,.16 .78,.42;.80,.42 .46,.42|.84", "H": ".05,1 .04,0;.68,1.02 .70,-.02;.04,.50 .70,.53|.74",
       "J": "~.50,1 .50,.5 .46,.12 .24,-.03 .04,.12;.26,1.0 .76,1.01|.66", "K": ".05,1 .04,0;.62,1.02 .06,.42;.22,.56 .70,-.02|.72", "L": ".06,1 .04,.02 .62,.0|.62", "N": ".04,0 .06,1;.05,1 .66,.0;.66,-.01 .68,1.03|.74",
       "O": "~.42,1.0 .12,.84 .01,.46 .16,.08 .44,-.02 .72,.16 .82,.52 .68,.88 .38,1.01|.84", "R": ".06,1 .04,0;~.0,.98 .36,1.02 .62,.86 .52,.58 .06,.49;.28,.50 .70,-.02|.72", "S": "~.62,.88 .38,1.01 .1,.88 .1,.64 .36,.51 .62,.36 .6,.1 .3,-.02 .02,.1|.66",
       "T": ".0,.99 .74,1.02;.38,1.0 .36,-.01|.74", "U": "~.04,1.02 .02,.5 .1,.1 .36,-.02 .6,.12 .68,.5 .69,1.0|.74", "W": ".0,1 .22,.0;.22,.0 .48,.74;.48,.74 .72,.0;.72,.0 .98,1.03|1.0", ".": ".08,.02 .13,.03|.24", "'": ".12,1.04 .06,.78|.22",
       "0": "~.34,1.0 .08,.8 .02,.45 .14,.06 .38,-.01 .6,.2 .64,.56 .52,.9 .3,1.0|.66", "1": ".02,.76 .24,1.0 .23,.0|.36", "2": "~.04,.8 .2,.99 .48,.96 .58,.72 .36,.36 .02,.01;.02,.01 .66,.03|.68", "3": "~.05,.9 .34,1.01 .56,.8 .28,.55;~.28,.55 .62,.36 .46,.04 .02,.05|.62",
       "4": ".40,1 .02,.32 .66,.34;.46,.62 .44,-.05|.66", "5": ".56,1 .12,.98 .08,.58;~.08,.58 .4,.62 .6,.34 .42,.02 .02,.06|.62", "6": "~.5,1 .16,.62 .02,.26 .24,-.01 .54,.14 .46,.44 .1,.36|.60", "7": ".02,.98 .60,1.0;.60,1.0 .24,-.02;.14,.50 .56,.53|.60",
       "8": "~.32,.54 .06,.78 .3,1.01 .56,.8 .32,.54 .03,.24 .3,-.02 .6,.22 .32,.54|.62", "9": "~.54,.68 .3,.48 .06,.7 .28,1.0 .55,.8 .5,.3 .36,-.02|.60", "/": ".42,1.05 .02,-.08|.44", "-": ".04,.45 .40,.47|.46"}
PEN.update({"B": ".06,1 .04,0;~.0,.99 .40,1.0 .58,.80 .40,.55 .08,.53;~.08,.53 .56,.48 .66,.20 .40,.0 .02,.01|.70", "F": ".06,1 .04,.0;.02,1.0 .62,1.02;.05,.53 .50,.55|.62", "I": ".08,1 .06,0|.18",
            "M": ".04,0 .10,1.0;.10,1.0 .46,.30;.46,.30 .84,1.02;.84,1.02 .90,-.01|.96", "P": ".06,1 .04,0;~.0,.98 .38,1.02 .64,.80 .50,.52 .06,.47|.68", "V": ".0,1 .34,.0;.34,.0 .70,1.02|.72",
            "Y": ".0,1.0 .32,.48;.68,1.02 .32,.46 .30,-.01|.70"})


def pen(im, px, text, x, y, high, wide, seed, gap=0.20, lean=0.03, rise=0.0, shake=1.0, ends=None):
    """Capitals pulled quickly and one by one. x, y: the foot of the first, y down, in millimetres. `ends` collects where strokes stop: that is where paint gathers and runs."""
    r = rng(seed)
    u = x
    for ch in text:
        if ch == " ":
            u += 0.42 * high
            continue
        body, w = PEN[ch].split("|")
        size = high * (1 + 0.045 * shake * r.normal())
        dy, tip = 0.03 * high * shake * r.normal(), lean + 0.025 * shake * r.normal()
        for st in body.split(";"):
            P = np.array([[float(c) for c in q.split(",")] for q in st.strip("~").split(" ")])
            P = P + 0.018 * shake * r.normal(size=P.shape)
            if st[0] == "~":
                P = spline(P, 10 * len(P))
            else:
                Q = []
                for a, b in zip(P[:-1], P[1:]):
                    t = np.linspace(0, 1, 14)[:, None]
                    d = (b - a)[::-1] * [1, -1]
                    Q.append(a + (b - a) * t + d * 0.03 * shake * r.normal() * np.sin(math.pi * t))
                P = np.concatenate(Q)
            X = np.stack([u + (P[:, 0] + tip * P[:, 1]) * size, y - rise * (u - x) + dy - P[:, 1] * size], 1)
            k = np.linspace(0, 1, len(X))
            thick = wide * (1.0 + 0.10 * np.sin(k * 5 + r.uniform(0, 6)) + 0.12 * np.exp(-(k / 0.10) ** 2) - 0.16 * k ** 3)
            for a, b, t in zip(X[:-1], X[1:], thick):
                cv2.line(im, tuple(int(c * px * 16) for c in a), tuple(int(c * px * 16) for c in b), 1.0, max(1, int(round(t * px))), cv2.LINE_AA, 4)
            if ends is not None:
                ends.append((X[-1], thick[-1]))
                ends.append((X[0], thick[0]))
        u += (float(w) + gap * (1 + 0.25 * shake * r.normal())) * size
    return u


# ------------------------------------------------------------------ the line of gas
def gas_line():
    """1100 x 420 mm of dark yellow paint pen: how far the gas stood, and what to do about it. Only colour and cover; the rock keeps its own relief."""
    W, H, px = 1100.0, 420.0, 7.0
    im, ends, r = np.zeros((int(H * px), int(W * px)), F), [], rng(12)
    t = np.linspace(0, 1, 60)                                        # the level: drawn along a spirit level, in two pulls
    for a, b, y0 in ((62, 610, 231.0), (588, 1041, 231.8)):
        X = np.stack([a + (b - a) * t, y0 + 0.5 * np.sin(t * 7 + a) + 0.35 * r.normal(size=60).cumsum() * 0.12], 1)
        for q in (0, 1):                                             # gone over once more
            Y = X + [0, 1.5 * q - 0.5]
            cv2.polylines(im, [np.int32(Y * px * 16)], False, 1.0, int(6.0 * px), cv2.LINE_AA, 4)
        ends += [(X[0], 6.0), (X[-1], 6.0)]
    for u, dx in ((60, 2.0), (1043, -1.0)):
        cv2.line(im, tuple(int(k * px * 16) for k in (u, 262)), tuple(int(k * px * 16) for k in (u + dx, 200)), 1.0, int(6.2 * px), cv2.LINE_AA, 4)
        ends.append((np.array([u, 262.0]), 6.2))
    first = len(ends)
    pen(im, px, "GAS TO HERE 12 JUNE", 128, 88, 38.0, 5.6, 5, rise=0.012, shake=1.25, ends=ends)
    pen(im, px, "DON'T KNEEL", 131, 150, 40.0, 5.8, 9, rise=0.018, shake=1.25, ends=ends)
    pen(im, px, "L.W.", 640, 194, 35.0, 5.4, 4, ends=ends)
    X, Y = np.meshgrid((np.arange(im.shape[1]) + 0.5) / px, (np.arange(im.shape[0]) + 0.5) / px)
    P = np.stack([X.ravel(), Y.ravel(), 0 * X.ravel()], 1).astype(F)
    grit, fine = fbm(P, 7.0, 71, 4, 0.6).reshape(im.shape), fbm(P, 1.6, 72, 3, 0.6).reshape(im.shape)
    warp = (0.9 * fbm(P, 11.0, 73, 3)).reshape(im.shape), (0.9 * fbm(P, 11.0, 74, 3)).reshape(im.shape)
    im = cv2.remap(im, ((X + warp[0]) * px - 0.5).astype(F), ((Y + warp[1]) * px - 0.5).astype(F), cv2.INTER_LINEAR)
    d = cv2.distanceTransform((im < 0.5).astype(np.uint8), cv2.DIST_L2, 5) / px - cv2.distanceTransform((im >= 0.5).astype(np.uint8), cv2.DIST_L2, 5) / px
    a = sm(0.35, -0.35, d + 0.55 * grit + 0.35 * fine)               # it ran a little into the grain
    a *= 1 - 0.85 * sm(0.22, 0.46, grit * 0.8 + 0.4 * fine) * sm(-3.0, -0.4, d) - 0.55 * sm(0.42, 0.6, grit + 0.3 * fine)              # and missed the deep pores
    runs_ = np.zeros_like(im)
    pick = [ends[k] for k in (0, 3, 4)] + [(np.array([u, 233.0]), 6.0) for u in (204.0, 431.0, 447.0, 803.0, 957.0)] + [ends[k] for k in r.choice(np.arange(first, len(ends)), 13, replace=False)]
    for c, w in pick:                                                # where the pen stood still
        long = float(np.clip(r.exponential(17), 5, 52))
        k = np.linspace(0, 1, 24)
        x = c[0] + 0.8 * np.sin(k * 5 + c[0]) * k
        y = c[1] + long * k
        for i in range(23):
            cv2.line(runs_, (int(x[i] * px * 16), int(y[i] * px * 16)), (int(x[i + 1] * px * 16), int(y[i + 1] * px * 16)), 1.0, max(1, int((2.5 - 1.1 * k[i]) * px)), cv2.LINE_AA, 4)
        cv2.circle(runs_, (int(x[-1] * px * 16), int(y[-1] * px * 16)), int(1.45 * px * 16), 1.0, -1, cv2.LINE_AA, 4)
    runs_ *= np.clip(0.85 + 0.6 * fine, 0, 1)
    a = np.maximum(a, 0.92 * runs_)
    thick = np.clip(sm(0, -2.6, d) * 0.6 + 0.6 * runs_, 0, 1)
    big = fbm(P, 90.0, 75, 3).reshape(im.shape)
    c = np.array([0.470, 0.275, 0.018], F) * (1 + 0.10 * big + 0.10 * grit)[..., None] * (0.80 + 0.26 * thick)[..., None]
    dust = np.clip(0.16 + 0.35 * big + 0.30 * grit, 0, 1)[..., None] * 0.55
    c = c * (1 - dust) + np.array([0.165, 0.130, 0.092], F) * dust
    out = np.concatenate([np.clip(G.to_srgb(c), 0, 1), np.clip(a, 0, 1)[..., None]], -1).astype(F)
    out = (cv2.resize(out, (2048, 1024), interpolation=cv2.INTER_AREA) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(K.OUT, "T_%s_GasLine_BC.png" % K.PREFIX), out[..., [2, 1, 0, 3]])
    print("GasLine: painted, %d%% covered" % (100 * a.mean()), flush=True)


# ------------------------------------------------------------------ the bolts
def tag_outline():
    """70 x 40 with round corners, and an ear on top through which the stud goes. The ear's hole is the origin."""
    pts = []
    for cx, cz, a0 in ((31, -72.5, -90), (31, -40.5, 0), (-31, -40.5, 90), (-31, -72.5, 180)):
        q = np.radians(np.linspace(a0, a0 + 90, 7))
        c = np.stack([cx + 4 * np.cos(q), cz + 4 * np.sin(q)], 1)
        pts.append(c)
        if cx > 0 and cz > -50:                                      # up into the ear and round it
            q = np.radians(np.linspace(-20, 200, 22))
            pts.append(np.array([[17, -36.5], [12.0, -33.5], [10.2, -28.0]]))
            pts.append(np.stack([11.0 * np.cos(q), 11.0 * np.sin(q)], 1))
            pts.append(np.array([[-10.2, -28.0], [-12.0, -33.5], [-17, -36.5]]))
    return np.concatenate(pts)


def bolt(m, number, seed):
    o = "SM_Under25_Bolt_%d" % number
    r = rng(seed)
    k = dict(obj=o)
    face = rot((1, 0, 0), 90)                                        # z of a lathe looks out of the wall
    # the stud, its nut, a washer, the disc with its punched centre
    m.lathe("steel", [(5.0, -12), (5.0, 26), (4.2, 27)], 20, face, (0, 0, 0), dens=1.2, **k)
    m.lathe("steel", [(0.01, 6.0), (13.5, 6.0), (14.4, 5.6), (14.4, 4.4), (13.5, 4.0), (5, 4.0)][::-1], 36, face, (0, 0, 0), dens=1.2, smooth=40, **k)
    q = np.radians(np.arange(7) * 60 + r.uniform(0, 60))
    for rr, z0, z1 in ((9.4, 8.6, 16.4),):
        P = np.stack([np.stack([rr * np.cos(q), np.full(7, -z), rr * np.sin(q)], 1) for z in (z0, z1)], 1)
        m.grid("steel", P, np.stack([np.repeat(np.arange(7)[:, None] * rr, 2, 1), np.repeat([[z0, z1]], 7, 0)], -1), None, flip=False, smooth=20, dens=1.2, **k)
        m.lathe("steel", [(4.8, z1), (9.0, z1), (9.4, z1 - 0.4)][::-1], 6, face @ rot((0, 0, 1), math.degrees(q[0])), (0, 0, 0), dens=1.0, smooth=20, **k)
    m.lathe("disc", [(23.6, 18.0), (25.0, 18.8), (25.0, 21.2), (24.2, 22.0), (12.0, 22.9), (6.2, 23.1), (5.6, 22.6), (5.2, 22.6), (4.6, 23.2), (2.0, 23.25), (1.5, 23.1), (0.01, 21.2)], 64, face, (0, 0, 0), dens=2.4, smooth=30, **k)
    m.lathe("disc", [(0.01, 18.0), (23.6, 18.0)], 48, face, (0, 0, 0), dens=0.5, **k)
    # the tag hangs between washer and nut, not quite straight, its lower edge a little off the rock
    M = rot((0, 1, 0), r.normal(0, 2.4) + (1.5 if number == 113 else -1.0))
    b = np.linspace(0, TAU, 21)[:-1]
    hole = np.stack([5.4 * np.cos(-b), 5.4 * np.sin(-b)], 1)

    def bend(p, h):
        z = p[:, 1]
        out = 7.3 + 0.0020 * np.clip(-z - 24, 0, None) ** 2 + 0.5 * np.sin(p[:, 0] / 17 + number) * sm(-30, -60, z)
        return np.column_stack([p[:, 0], -(out + h), z]) @ M.T
    m.slab("tag%d" % number, tag_outline(), [hole], 1.0, 0.25, bend, step=3.4, dens=3.4, **k)
    # what ran out of the hole when it was drilled: a crust of rock flour, long since dirty
    paths = [([(0, 0)], 15.0, 4.6)]
    for x0, long, w in ((-6 + r.uniform(-2, 2), r.uniform(70, 88), 5.4), (3 + r.uniform(-2, 2), r.uniform(98, 124), 6.6), (10 + r.uniform(-2, 2), r.uniform(44, 74), 4.2)):
        t = np.linspace(0, 1, 12)
        paths.append((np.stack([x0 + 2.4 * np.sin(t * 6 + x0) + r.uniform(-9, 9) * t, -8 - (long - 8) * t], 1), w * (1.15 - 0.55 * t), 2.6))

    def crust(P):
        P = np.asarray(P, F)
        x, z = P[:, 0] + 2.2 * fbm(P, 15, seed, 4), P[:, 2] + 2.2 * fbm(P, 15, seed + 1, 4)
        high = np.zeros(len(P), F)
        d_ = np.full(len(P), 40.0, F)
        for q, w, t in paths:
            q = np.asarray(q, F).reshape(-1, 2)
            w = np.broadcast_to(np.asarray(w, F), (len(q),))
            d = np.full(len(P), 1e3, F)
            for i in range(max(1, len(q) - 1)):
                a, c = q[i], q[min(i + 1, len(q) - 1)]
                u = c - a
                k = np.clip(((x - a[0]) * u[0] + (z - a[1]) * u[1]) / max(float(u @ u), 1e-6), 0, 1)
                d = np.minimum(d, np.hypot(x - a[0] - k * u[0], z - a[1] - k * u[1]) - w[i])
            high = np.maximum(high, t * sm(0.5, -4.0, d))
            d_ = np.minimum(d_, d)
        high = high * (1 + 0.35 * fbm(P, 7, seed + 2, 4)) - 0.4
        return np.maximum(-P[:, 1] - high, np.maximum(P[:, 1] - 9, 0.7 * (d_ - 0.6)))
    m.soft("crust", crust, (-36, -8, -134), (36, 11, 20), 1.0, 1100, obj=o, dens=0.55, drop=lambda c, n: c[:, 1] > 3)


def bolts(m):
    for n, s in ((112, 3), (113, 8), (114, 15)):
        bolt(m, n, s)


def paint_bolts(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 40, 81, 4), fbm(p, 9, 82, 5), fbm(p, 1.6, 83, 3)
    A.lay(np.ones(A.k), (0.03, 0.026, 0.02), 0.7)
    s, d = q("steel"), q("disc")
    A.lay((s | d) * 1.0, np.array([0.300, 0.300, 0.292], F) * (1 + 0.05 * n2)[:, None], 0.42, 0.45)
    rr = np.hypot(p[:, 0], p[:, 2])
    turned = np.sin(rr * TAU / 0.42 + 0.8 * n2) * sm(24, 23.5, rr) * (A.n[:, 1] < -0.7)
    A.h += d * 0.012 * turned
    A.lay(d * (0.35 + 0.35 * turned) * (rr < 24), (0.235, 0.234, 0.228), 0.46, 0.45)
    A.lay(d * np.exp(-((rr - 5.4) / 0.5) ** 2) * 0.8, (0.060, 0.056, 0.050), 0.5, 0.6)
    A.lay(d * sm(1.8, 1.0, rr) * 0.9, (0.030, 0.028, 0.026), 0.5, 0.6)
    z = p[:, 1]
    A.h += s * (np.hypot(p[:, 0], p[:, 2]) < 5.3) * 0.35 * np.abs(np.mod(z / 1.5 + np.arctan2(p[:, 2], p[:, 0]) / TAU, 1) - 0.5)
    A.lay((s | d) * sm(0.70, 0.35, A.ao) * 0.6, (0.060, 0.050, 0.038), 0.6, 0.2)
    # aluminium, gone matt; the words engraved and filled, the number struck in with punches, one after the other
    for n in (112, 113, 114):
        t = q("tag%d" % n)
        k = np.where(t & (l[:, 2] > 0.2) & (np.abs(l[:, 0]) < 36) & (l[:, 1] < -34))[0]
        im = np.zeros((int(48 * 22), int(72 * 22)), F)
        words(im, 22, "CARRICK GROUND", 36, 14.6, 7.4, FIRA % "Medium", gap=0.25)
        words(im, 22, "SURVEY MARK  -  DO NOT DISTURB", 36, 41.6, 3.3, FIRA % "Medium", gap=0.12)
        num = np.zeros_like(im)
        r = rng(n)
        for i, c in enumerate(str(n)):
            one = np.zeros_like(im)
            words(one, 22, c, 36 + (i - 1) * 14.5, 35.4, 22, FIRA % "Medium")
            M = cv2.getRotationMatrix2D(((36 + (i - 1) * 14.5) * 22, 27 * 22), r.normal(0, 2.6), 1.0)
            M[:, 2] += r.normal(0, 7, 2)
            num = np.maximum(num, cv2.warpAffine(one, M, (one.shape[1], one.shape[0])))
        A.lay(t * 1.0, np.array([0.290, 0.290, 0.283], F) * (1 + 0.06 * n2 + 0.05 * n1)[:, None], 0.54, 0.35)
        a, b = np.zeros(A.k, F), np.zeros(A.k, F)
        a[k] = read(im, 22, l[k, 0] + 36, -32 - l[k, 1])
        b[k] = read(num, 22, l[k, 0] + 36, -32 - l[k, 1])
        A.h -= 0.10 * a + 0.30 * A.blur(b, 1.0)
        A.lay(np.maximum(a, 0.9 * b) * np.clip(1.0 + 0.4 * n3, 0, 1), (0.014, 0.014, 0.014), 0.6, 0.1)
    t = q("tag112", "tag113", "tag114")
    sc = A.lines(8, 420, (2, 22), 1.0, 0.2)
    A.lay(t * sc * 0.45, (0.380, 0.380, 0.372), 0.46, 0.4)
    A.h -= t * sc * 0.02
    A.lay(t * sm(0.0, 0.5, n1 + 0.5 * n2) * 0.30, (0.180, 0.166, 0.140), 0.7, 0.15)                                                 # breath of the mine
    A.lay(t * np.exp(-((l[:, 1] + 34) / 3.0) ** 2) * 0.35, (0.120, 0.098, 0.070), 0.8, 0.2)
    c = q("crust")
    A.lay(c * 1.0, np.array([0.200, 0.168, 0.130], F) * (1 + 0.16 * n1 + 0.14 * n2 + 0.10 * n3)[:, None], 0.90)
    run = fbm(np.stack([p[:, 0], p[:, 1], p[:, 2] / 8], 1), 9, 84, 4)
    A.lay(c * sm(-0.05, 0.4, run + 0.3 * n1) * 0.75, np.array([0.072, 0.054, 0.036], F) * (1 + 0.3 * n3)[:, None], 0.78)
    A.lay(c * sm(0.10, 0.5, fbm(p, 22, 85, 4)) * 0.6, OCHRE * 0.8, 0.85)
    A.lay(c * sm(0.7, 0.3, A.ao) * 0.7, (0.030, 0.023, 0.015), 0.9)
    A.h += c * (0.35 * n3 + 0.5 * n2)
    A.r = np.clip(A.r, 0.26, 1)


# ------------------------------------------------------------------ the box and the bag in the niche
def rrect(hx, hy, r, n=7):
    """Round the corners of a rectangle, from the middle of its right side on, against the clock."""
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        q = np.radians(np.linspace(a0, a0 + 90, n))
        pts.append(np.stack([sx * (hx - r) + r * np.cos(q), sy * (hy - r) + r * np.sin(q)], 1))
    p = np.concatenate(pts)
    return np.concatenate([p, p[:1]])


def loft(m, part, rows, o, at=(0, 0, 0), flip=False, cap=None, n=7, more=None, **k):
    """Rounded rectangles one above the other: rows of (half width, half depth, corner, z). cap: "first" or "last" is closed with a flat floor."""
    P = np.stack([np.column_stack([rrect(a, b, c, n), np.full(4 * n + 1, z)]) for a, b, c, z in rows], 1)
    if more is not None:
        P = more(P)
    s = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]).max(1)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))])
    UV = np.stack(np.meshgrid(s, t, indexing="ij"), -1)
    e = [0, *(n * j + n // 2 for j in range(4)), 4 * n]              # sides, cut in the corners
    for a, b in zip(e[:-1], e[1:]):
        m.grid(part, P[a:b + 1] + np.asarray(at, float), UV[a:b + 1], P[a:b + 1], flip=flip, obj=o, **k)
    if cap:
        ring = P[:-1, 0 if cap == "first" else -1]
        V = np.concatenate([ring, [ring.mean(0)]])
        q = np.arange(len(ring))
        T = np.stack([q, (q + 1) % len(ring), np.full(len(ring), len(ring))], 1)
        up = (cap == "last") != flip
        m.add(part, V + np.asarray(at, float), T if up else T[:, ::-1], V[:, :2] * ([1, 1] if up else [-1, 1]), V, obj=o, **k)


HINGE = V3(0, 130, 120)                                              # Unreal: y -13, z 12


def box(m, o="SM_Under25_Box"):
    """350 x 270, 120 high without its lid; the front with the handle looks to -y here."""
    loft(m, "case", [(160, 120, 14, 0), (164, 124, 16, 1.5), (166.5, 126.5, 17, 5), (168.5, 128.5, 17, 100), (169, 129, 17, 103), (174, 134, 20, 105), (175, 135, 21, 107), (175, 135, 21, 117.5), (174, 134, 20, 119.3), (168, 128, 17, 119.6)], o,
         cap="first", smooth=40, dens=1.1)
    loft(m, "inside", [(168, 128, 17, 119.6), (165.5, 125.5, 15, 119.2), (164.5, 124.5, 14, 117.5), (161, 121, 13, 10), (155, 115, 9, 5)], o, cap="last", smooth=40, dens=0.8)
    f = 126.5
    for x in (-140, -47, 47, 140):                                   # ribs
        for sy in (-1, 1):
            m.box("case", (x, sy * (f + 1.4), 52), (13, 4.4, 92), 1.6, rot((1, 0, 0), sy * 1.2), at=V3(x, sy * (f + 1.4), 52), obj=o, dens=1.0)
    for y in (-84, 0, 84):
        for sx in (-1, 1):
            m.box("case", (0, 0, 0), (4.4, 13, 92), 1.6, rot((0, 1, 0), -sx * 1.2), at=V3(sx * (166.5 + 1.4), y, 52), obj=o, dens=0.9)
    for x in (-62, 62):                                              # the handle, folded down
        m.box("dark", (x, -134, 84), (12, 13, 18), 2.5, obj=o, seg=2, dens=1.2)
    q = [(-62, 84), (-63, 66), (-57, 54), (-44, 49), (0, 47.5), (44, 49), (57, 54), (63, 66), (62, 84)]
    q = spline(np.array([(x, -141.5, z) for x, z in q], float), 40)
    m.tube("dark", q, 5.6 + 1.7 * np.exp(-(q[:, 0] / 40) ** 6), 12, obj=o, dens=1.3)
    for x in (-95, 95):                                              # what the latches catch
        m.box("dark", (x, -131.5, 92), (32, 5, 9), 1.4, obj=o, dens=1.2)
        m.box("dark", (0, 0, 0), (46, 7, 12), 2.5, at=V3(x, 137, 114), obj=o, dens=0.9)
        m.tube("steel", [(x - 25, 130, 120), (x + 25, 130, 120)], 2.2, 10, obj=o, dens=1.0)
    m.tube("steel", [(-130, 130, 120), (-128, 130, 120)], 1.0, 6, obj=o, dens=0.5)
    things(m, o)


def lid(m, o="SM_Under25_BoxLid"):
    """Its origin is the hinge."""
    k = dict(at=-HINGE)
    loft(m, "case", [(168, 128, 17, 120.6), (174, 134, 20, 120.8), (175, 135, 21, 122.6), (175, 135, 21, 131), (174, 134, 20, 133), (169, 129, 18, 134), (166.5, 126.5, 17, 136), (165, 125, 17, 144), (161, 121, 15, 148.4), (156, 116, 14, 149.6)], o,
         cap="last", smooth=40, dens=1.25, **k)
    loft(m, "inside", [(168, 128, 17, 120.6), (165, 125, 15, 121), (163, 123, 14, 123), (160, 120, 13, 143), (155, 115, 10, 146)], o, flip=True, cap="last", smooth=40, dens=0.6, **k)
    m.tube("dark", np.column_stack([rrect(166.5, 126.5, 16, 7), np.full(29, 120.9)]) - HINGE, 1.9, 6, caps=False, obj=o, dens=0.8)
    for x in (-112, 112):                                            # ribs on top, a flat field between them for the letters
        for dx in (-20, 0, 20):
            m.box("case", V3(x + dx, 0, 149.6) - HINGE, (9, 206, 5.2), 1.8, obj=o, dens=1.1)
    for x in (-95, 95):                                              # the latches: hinged on the lid, they grip under the box's rim
        m.box("dark", V3(x, -137.5, 127) - HINGE, (40, 7, 13), 2.2, obj=o, seg=2, dens=1.4)
        m.box("dark", V3(x, -139.5, 108) - HINGE, (36, 6.5, 38), 2.4, obj=o, seg=2, dens=1.6)
        for h in (99, 103.5, 108):
            m.box("dark", V3(x, -143, h) - HINGE, (28, 2.4, 2.2), 0.8, obj=o, dens=1.4)
        m.tube("steel", [V3(x - 19, -140, 127.5) - HINGE, V3(x + 19, -140, 127.5) - HINGE], 1.6, 8, obj=o, dens=1.0)
        m.box("dark", V3(x, 136.5, 126) - HINGE, (44, 7, 10), 2.4, obj=o, dens=0.9)


CARD = (105.0, 74.0)


def things(m, o):
    """Rope, two battery packs, half a bag of boiled sweets, a folded card."""
    r = rng(21)
    base = 5.5
    # 8 mm rope, laid in bights and wrapped round its middle
    cx, cy = -76.0, 4.0
    k = 0
    for layer in range(3):
        for j in range(5 - layer):
            a = -26 + 13.0 * j + 6.5 * layer
            q = np.linspace(0, TAU, 27)[:-1]
            long, wide = 92 + r.normal(0, 6), 11.5 + r.normal(0, 1.2)
            pinch = 1 - 0.42 * np.exp(-(np.sin(q) * long / 34) ** 2)
            P = np.stack([cx + a * (1 - 0.30 * np.exp(-(np.sin(q) * long / 40) ** 2)) + wide * np.cos(q) * pinch + r.normal(0, 1.0),
                          cy + long * np.sin(q) + r.normal(0, 4), base + 4.4 + layer * 9.2 + 3.0 * np.sin(q * 2 + k) + 3.5 * (np.cos(q) > 0) + 5 * np.exp(-(np.sin(q) * long / 26) ** 2)], 1)
            P = spline(P, 40, closed=True)
            m.tube("rope", P, 4.0, 8, caps=False, obj=o, dens=0.75)
            k += 1
    q = np.linspace(0, 5 * TAU, 100)
    m.tube("rope", np.stack([cx + 33 * np.cos(q), cy - 17 + 34 * q / q[-1], base + 23.5 + 24 * np.sin(q)], 1)[4:], 4.0, 8, obj=o, dens=0.9)
    m.tube("rope", spline(np.array([[cx + 30, cy + 16, base + 38], [cx + 52, cy - 30, base + 22], [cx + 58, cy - 80, base + 6], [cx + 40, cy - 104, base + 4.5], [cx + 4, cy - 108, base + 4.5]]), 24), 4.0, 8, obj=o, dens=0.9)
    # battery packs
    for (x, y, a, z) in ((62, 71, 4, 0), (126, 68, -7, 0)):
        M = rot((0, 0, 1), a)
        c = V3(x, y, base + 13.5 + z)
        m.box("pack", (0, 0, 0), (54, 86, 27), 4.0, M, at=c, seg=2, obj=o, dens=1.7)
        P = [c + M @ V3(*v) for v in ((14, -43, 2), (13, -50, 2), (6, -57, -5), (-6, -58, -9), (-15, -54, -9.5))]
        m.tube("dark", spline(np.array(P), 14), 2.4, 8, obj=o, dens=1.0)
        m.box("dark", (0, 0, 0), (17, 11, 9), 1.6, M @ rot((0, 0, 1), 30), at=c + M @ V3(-20, -51, -9.0), obj=o, dens=1.4)
    # the paper bag, open to the front, half empty and flat at its back
    nu, nv = 40, 17
    u, v = np.linspace(0, TAU, nu + 1), np.linspace(0, 1, nv)
    U, Vv = np.meshgrid(u, v, indexing="ij")
    w, h = 47 - 5 * Vv + 3 * np.sin(2 * U), np.interp(Vv, [0, 0.25, 0.6, 1], [15, 14, 12, 3.2])
    X = np.stack([np.sign(np.cos(U)) * np.abs(np.cos(U)) ** 0.55 * w, -55 + 112 * Vv, h + np.sign(np.sin(U)) * np.abs(np.sin(U)) ** 0.7 * h], -1)
    Q = X.reshape(-1, 3)
    cr = fbm(Q, 26, 91, 4).reshape(U.shape)
    X[..., 2] = np.maximum(X[..., 2] + 5.0 * cr * (np.sin(U) > 0.02), 0.6)
    X[..., 0] += 3.0 * fbm(Q + 50, 30, 92, 3).reshape(U.shape)
    X[..., 1] += np.where(Vv < 0.03, 5 * np.sin(5 * U) + 4 * np.sin(11 * U + 1), 0)
    X[..., 2] += np.where(np.sin(U) > 0.02, 9 * sm(0.30, 0.0, Vv), 0)                                                  # its torn edge
    M = rot((0, 0, 1), -112)
    at = V3(88, -62, base)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X[:, 8], axis=0), axis=1))])
    UV = np.stack([np.repeat(s[:, None], nv, 1), 112 * Vv], -1)
    X2 = X * [0.975, 1, 0.95] + [0, 0.3, 0.6]
    sg = np.sign(np.dot(np.cross(X[12, 8] - X[10, 8], X[10, 10] - X[10, 8]), [0, 0, 1]))
    m.grid("bag", X @ M.T + at, UV, X, flip=sg < 0, obj=o, dens=1.1, smooth=35)
    m.grid("bag", X2 @ M.T + at, UV, X, flip=sg > 0, obj=o, dens=0.7, smooth=35)
    for i in range(15):                                              # sweets
        a, b = r.uniform(-32, 32), r.uniform(-50, 8)
        if i > 9:                                                    # some have rolled out
            a, b = r.uniform(-34, 34), r.uniform(-96, -66)
        c = V3(a, b, 7.2 + (8.5 if i % 4 == 3 and i < 12 else 0))
        T = rot(unit(r.normal(size=3)), r.uniform(0, 180)) if i % 3 else np.eye(3)
        m.lathe("sweet%d" % (i % 4), [(0.01, -6.6), (3.6, -6.0), (6.6, -3.4), (7.8, 0), (6.6, 3.4), (3.6, 6.0), (0.01, 6.6)], 14, T, M @ c + at, obj=o, dens=1.2)
    # the card, folded once and sprung open a little, on the rope
    W, D = CARD
    M = rot((0, 0, 1), 11) @ rot((1, 0, 0), 5) @ rot((0, 1, 0), 3)
    at = V3(-82, -14, base + 55)
    for hinge, part in ((0.0, "card"), (4.0, "cardback")):
        n = 9
        t = np.linspace(0, 1, n)
        X, Y = np.meshgrid(np.linspace(-W / 2, W / 2, 7), t * D - D / 2, indexing="ij")
        Z = hinge * (1 - (Y + D / 2) / D) * 2.2 * -1 + 1.2 * np.sin(X / 40) * (1 if part == "card" else 0.6)
        Pp = np.stack([X, Y, Z], -1)
        for up in (1, -1):
            L = np.stack([X, Y, np.full(X.shape, float(up))], -1)
            m.grid(part, (Pp + [0, 0, 0.14 * up]) @ M.T + at, np.stack([X * up, Y], -1), L, flip=up < 0, obj=o, dens=4.2 if (part == "card" and up > 0) else 0.7)


def dry_bag(m, o="SM_Under25_Bag"):
    """Thirty litres, not quite full: it stands on its round bottom, sags, and is rolled shut on top."""
    n, rows = 64, 44
    a = np.linspace(0, TAU, n + 1)
    t = np.linspace(0, 1, rows)
    A_, T = np.meshgrid(a, t, indexing="ij")
    high = 408.0
    k = sm(0.52, 1.0, T)
    hx, hy = 126 + 8 * np.sin(T * 3.4) + 37 * k, 126 + 9 * np.sin(T * 3.0) - 118 * k ** 1.15
    e = 1 - 0.45 * k
    X = np.sign(np.cos(A_)) * np.abs(np.cos(A_)) ** e * hx
    Y = np.sign(np.sin(A_)) * np.abs(np.sin(A_)) ** e * hy
    Z = high * T
    P = np.stack([X, Y, Z], -1)
    N = unit(np.stack([np.cos(A_) / hx, np.sin(A_) / np.maximum(hy, 14), 0 * A_], -1))
    Q = np.stack([X, Y, Z], -1).reshape(-1, 3)
    # what is in it presses out, the cloth sags between
    sag = 9.0 * fbm(Q, 150, 101, 3).reshape(T.shape) * sm(0.0, 0.12, T) * (1 - 0.7 * k)
    buckle = (1 - np.abs(fbm(Q * np.array([0.45, 0.45, 1.0]), 60, 102, 3))).reshape(T.shape) ** 5 * 8.0 * np.exp(-((T - 0.26) / 0.17) ** 2)
    pleat = 6.0 * np.sin(A_ * 9 + 2.2 * np.sin(3 * A_) + 1.4 * T) * sm(0.46, 0.80, T) * (1 - 0.45 * sm(0.85, 1.0, T))
    toe = -10.0 * sm(0.06, 0.0, T)
    P = P + N * (sag - buckle + pleat * np.minimum(1, hy / 60) + toe)[..., None]
    P[..., 0] += 10 * T ** 2                                         # it leans
    P[..., 1] += 12 * T ** 2
    P[..., 2] = np.maximum(P[..., 2] - 12 * np.exp(-((T - 0.62) / 0.2) ** 2) * (np.sin(A_) < 0), 0.4)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 8], axis=0), axis=1))])
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[5], axis=0), axis=1))])
    UV = np.stack(np.meshgrid(s, v, indexing="ij"), -1)
    L = np.stack([A_, T * high, 0 * T], -1)
    for i in range(4):
        q = slice(i * n // 4, (i + 1) * n // 4 + 1)
        m.grid("cloth", P[q], UV[q], L[q], obj=o, dens=1.0, smooth=70)
    ring = P[:-1, 0]
    m.add("cloth", np.concatenate([ring, [[0, 0, 0.4]]]), np.stack([(np.arange(n) + 1) % n, np.arange(n), np.full(n, n)], 1), np.concatenate([ring[:, :2], [[0, 0]]]) * [-1, 1], None, obj=o, dens=0.3)
    # the roll: three turns of a double strip, its ends bent up to the buckle
    top = V3(10, 12, high - 16)
    x = np.linspace(-164, 164, 34)
    th = np.linspace(0, 3.1 * TAU, 78)
    rad = 9.0 + 14.5 * th / th[-1]
    XX, TH = np.meshgrid(x, th, indexing="ij")
    R_ = np.broadcast_to(rad[None], XX.shape)
    ends = 26 * (np.abs(XX) / 164) ** 3
    S = np.stack([XX, 1.05 * R_ * np.cos(TH + 0.6), 16 + 0.86 * R_ * np.sin(TH + 0.6) + ends + 1.5 * np.sin(XX / 23)], -1)
    S = S + (1.6 * fbm(S.reshape(-1, 3) * [0.4, 1, 1], 44, 103, 3)).reshape(XX.shape)[..., None] * [0, 1, 1] + top
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[10], axis=0), axis=1))])
    UV = np.stack([XX, np.broadcast_to(c[None], XX.shape)], -1)
    L = np.stack([XX, UV[..., 1], 0 * XX + 1], -1)
    out = np.dot(np.cross(S[12, -1] - S[10, -1], S[10, -1] - S[10, -3]), S[10, -1] - S[10].mean(0)) > 0
    cut = 52                                                         # only the last turn is seen from outside; the others at its ends
    m.grid("roll", S[:, cut:], UV[:, cut:], L[:, cut:], flip=not out, obj=o, dens=0.9, smooth=60)
    m.grid("roll", S - unit(S - (S.mean(1, keepdims=True))) * 1.2, UV, L, flip=out, obj=o, dens=0.35, smooth=60)
    # webbing out of the ends, up and together: that is its handle
    for sx in (-1, 1):
        q = np.array([[sx * 118, 0, 28], [sx * 158, 0, 44], [sx * 166, 0, 66], [sx * 142, 0, 90], [sx * 90, 0, 104], [sx * 30, 0, 107]], float)
        strap(m, o, "web", spline(q, 34) + top + [0, 0, 0], V3(0, 1, 0), 25.0, 2.2, 1.1)
    m.box("dark", top + V3(-4, 0, 107), (62, 33, 11), 3.6, seg=2, obj=o, dens=1.5)
    for sx in (-1, 1):
        m.box("dark", top + V3(-4 + sx * 17, 0, 107), (9, 39, 7.4), 2.4, obj=o, dens=1.4)
    # a patch with a ring on its side, and the shoulder strap's rest
    strap(m, o, "web", np.array([[P[0, j, 0] + 3.2, P[0, j, 1], P[0, j, 2]] for j in range(15, 30)]), V3(0, 1, 0), 25.0, 2.2, 1.1)
    q = np.linspace(0, TAU, 25)
    c = P[0, 30]
    m.tube("steel", np.stack([c[0] + 6 + 0 * q, c[1] + 15 * np.cos(q), c[2] - 6 + 10 * np.sin(q)], 1), 1.9, 8, caps=False, obj=o, dens=1.0)
    return P


def paint_left(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 120, 111, 4), fbm(p, 24, 112, 5), fbm(p, 3.6, 113, 4)
    up = A.n[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.028, 0.026), 0.7)
    is_lid, is_box, is_bag = A.of("SM_Under25_BoxLid"), A.of("SM_Under25_Box"), A.of("SM_Under25_Bag")
    # the case: moulded plastic, yellow-brown, its corners scuffed pale
    c = q("case")
    A.lay(c * 1.0, np.array([0.295, 0.180, 0.055], F) * (1 + 0.07 * n1 + 0.05 * n2)[:, None], 0.55)
    A.h += c * 0.06 * fbm(p, 1.1, 114, 2)
    edge = 1 - A.rays(24, 9.0, inner=True)
    sc = np.clip(sm(0.34, 0.60, 0.70 * edge + 0.36 * n2 + 0.30 * n3 + 0.10 * n1), 0, 1)
    A.lay(c * sc * 0.75, np.array([0.430, 0.310, 0.150], F) * (1 + 0.15 * n3)[:, None], 0.74)
    A.h -= c * sc * 0.10
    ln = A.lines(31, 900, (6, 120), 1.0, 0.12)
    A.lay(c * ln * np.clip(0.55 + n1, 0, 1) * 0.60, (0.430, 0.320, 0.170), 0.72)
    A.lay(c * A.lines(32, 260, (10, 90), 1.0, 0.1) * 0.55, (0.060, 0.042, 0.022), 0.7)
    A.lay(q("inside") * 1.0, np.array([0.120, 0.076, 0.028], F) * (1 + 0.08 * n1)[:, None], 0.66)
    A.lay(q("dark") * 1.0, np.array([0.022, 0.022, 0.022], F) * (1 + 0.15 * n2)[:, None], 0.60)
    A.lay(q("dark") * sm(0.45, 0.7, 0.8 * edge + 0.3 * n3) * 0.5, (0.075, 0.073, 0.070), 0.7)
    A.lay(q("steel") * 1.0, np.array([0.330, 0.325, 0.310], F) * (1 + 0.1 * n2)[:, None], 0.40, 0.9)
    A.lay(q("steel") * sm(0.0, 0.4, n2 + 0.3 * n3) * 0.6, (0.110, 0.055, 0.028), 0.75, 0.2)
    # rope: white kernmantle with two red threads, grey from hands and rock
    r_ = q("rope")
    tw, along = l[:, 1], l[:, 0]
    br = np.sin(along * TAU / 3.4 + tw * 4) * np.sin(along * TAU / 3.4 - tw * 4)
    A.lay(r_ * 1.0, np.array([0.360, 0.345, 0.305], F) * (1 + 0.10 * n1 + 0.10 * n2 + 0.16 * br)[:, None], 0.88)
    A.lay(r_ * (np.abs(np.mod(along / 26 + tw / TAU, 1) - 0.5) < 0.055) * (br > -0.4) * 0.9, (0.260, 0.030, 0.022), 0.88)
    A.lay(r_ * np.clip(0.30 + 0.6 * n2 + 0.4 * n1, 0, 1) * 0.6, (0.150, 0.125, 0.092), 0.9)
    A.h += r_ * 0.30 * br
    # battery packs, with a printed label each
    k_ = q("pack")
    A.lay(k_ * 1.0, np.array([0.024, 0.026, 0.030], F) * (1 + 0.1 * n2)[:, None], 0.52)
    im = np.zeros((int(86 * 12), int(54 * 12)), F)
    for t, u, v, s in (("LI-ION", 27, 24, 10), ("7.4 V", 27, 38, 12), ("5200 mAh", 27, 49, 7), ("HEAD LAMP", 27, 65, 6.4)):
        words(im, 12, t, u, v, s, FIRA % "Medium")
    lab = k_ & (up > 0.8) & (np.abs(l[:, 0]) < 22) & (np.abs(l[:, 1]) < 36)
    A.lay(lab * 1.0, (0.330, 0.330, 0.310), 0.50)
    A.lay(lab * read(im, 12, l[:, 0] + 27, 43 - l[:, 1]), (0.020, 0.022, 0.030), 0.55)
    # paper bag, sweets
    b = q("bag")
    A.lay(b * 1.0, np.array([0.330, 0.285, 0.205], F) * (1 + 0.05 * n1 + 0.05 * n2)[:, None], 0.86)
    e = cells(l + 3 * n3[:, None], 21.0, 115)
    cr = (e[1] - e[0]) * 21.0
    A.lay(b * np.exp(-(cr / 0.8) ** 2) * 0.35, (0.270, 0.225, 0.155), 0.88)
    A.h += b * (0.5 * sm(0.0, 3.0, cr) + 0.7 * fbm(l, 19, 121, 3) + 0.05 * n3)
    A.lay(b * sm(0.15, 0.5, fbm(l, 34, 116, 3)) * 0.35, (0.250, 0.200, 0.125), 0.7)
    for i, col in enumerate(((0.330, 0.090, 0.012), (0.260, 0.012, 0.014), (0.090, 0.160, 0.020), (0.360, 0.200, 0.030))):
        w = q("sweet%d" % i)
        A.lay(w * 1.0, np.array(col, F) * (1 + 0.1 * n2)[:, None], 0.30)
        A.lay(w * np.clip(0.42 + 0.6 * n3 + 0.3 * n2, 0, 1) * 0.6, np.array([0.520, 0.470, 0.420], F) * 0.8, 0.85)               # sugar
        A.h += w * 0.12 * n3
    # the card: squares of a survey book, small figures, her crossed sevens
    d, bk = q("card"), q("cardback")
    A.lay((d | bk) * 1.0, np.array([0.500, 0.480, 0.420], F) * (1 + 0.03 * n1)[:, None], 0.80)
    W, D = CARD
    grid = np.maximum(np.exp(-((np.mod(l[:, 0] + W / 2, 5) - 2.5) / 0.16) ** 2), np.exp(-((np.mod(l[:, 1] + D / 2, 5) - 2.5) / 0.16) ** 2))
    f = d & (l[:, 2] > 0.5)
    A.lay(f * grid * 0.35, (0.180, 0.260, 0.330), 0.8)
    im = np.zeros((int(D * 24), int(W * 24)), F)
    for i, row in enumerate(("12/6  0.40", "17/6  0.47", "24/6  0.71", "27/6  0.37")):
        pen(im, 24, row, 9, 17 + 12.5 * i, 5.6, 0.55, 40 + i, gap=0.30, shake=0.8)
    for i, row in enumerate(("W3", "70.4", "- 17", "53.4")):
        pen(im, 24, row, 68, 17 + 12.5 * i, 5.6, 0.55, 60 + i, gap=0.30, shake=0.8)
    cv2.line(im, (int(67 * 24), int(46.5 * 24)), (int(93 * 24), int(46.0 * 24)), 1.0, 13, cv2.LINE_AA)
    k = np.where(f)[0]
    w = np.zeros(A.k, F)
    w[k] = read(im, 24, l[k, 0] + W / 2, D / 2 - l[k, 1])
    A.lay(w * 0.92, (0.022, 0.026, 0.055), 0.7)
    A.lay((d | bk) * sm(0.62, 0.95, np.maximum(np.abs(l[:, 0]) / (W / 2), np.abs(l[:, 1]) / (D / 2)) + 0.1 * n2) * 0.35, (0.290, 0.240, 0.165), 0.85)
    # the bag: coated cloth, faded olive
    cl = q("cloth", "roll")
    A.lay(cl * 1.0, np.array([0.098, 0.098, 0.050], F) * (1 + 0.10 * n1 + 0.06 * n2)[:, None], 0.60)
    A.lay(cl * np.clip(0.40 + 0.6 * n1, 0, 1) * 0.55, (0.138, 0.132, 0.082), 0.64)
    ro = q("roll")
    flat_ = np.where(ro[:, None], np.stack([l[:, 0] * 0.8, l[:, 1] * 2.0, 0 * p[:, 0] + 900], 1), np.stack([p[:, 0], p[:, 1], l[:, 1] * 0.55], 1)).astype(F)
    fold = (1 - np.abs(fbm(flat_, 95, 117, 3))) ** 14                # a few long folds, and where they cross a crease
    fold2 = (1 - np.abs(fbm(flat_, 40, 118, 3))) ** 18 * sm(-0.1, 0.35, n1)
    A.h += cl * (1.5 * fold + 0.5 * fold2 + 0.35 * fbm(p, 30, 120, 3) + 0.03 * n3)
    A.lay(cl * np.maximum(fold, 0.7 * fold2) * np.clip(0.4 + n3, 0, 1) * 0.40, (0.190, 0.180, 0.120), 0.74)
    hz = l[:, 1]
    cw = q("cloth")
    for z0 in (26.0, 372.0):                                         # welded seams
        A.h += cw * 0.7 * sm(9, 7.5, np.abs(hz - z0))
        A.lay(cw * np.exp(-((np.abs(hz - z0) - 8.4) / 0.9) ** 2) * 0.6, (0.030, 0.029, 0.017), 0.8)
    A.lay(q("web") * 1.0, np.array([0.022, 0.022, 0.021], F) * (1 + 0.2 * n3)[:, None], 0.86)
    A.h += q("web") * 0.28 * np.sin(l[:, 0] * TAU / 2.6) * np.sin(l[:, 1] * TAU / 3.2)
    A.lay(q("web") * np.clip(0.35 + 0.6 * n2 + 0.4 * n3, 0, 1) * 0.55, ROCKDUST * 0.7, 0.92)
    # L.W., with a broad black marker
    im = np.zeros((int(120 * 8), int(240 * 8)), F)
    pen(im, 8, "L.W.", 26, 92, 62, 6.4, 6, gap=0.14, shake=0.8)
    big = np.zeros(A.k, F)
    f = is_lid & c & (up > 0.7)
    k = np.where(f)[0]
    big[k] = read(im, 8, (p[k, 0] + 78) * 1.45, 60 - (p[k, 1] + 130) * 1.45)
    f = cw & (p[:, 1] < 0)
    k = np.where(f)[0]
    ang = np.mod(l[k, 0], TAU) - 1.5 * math.pi
    big[k] = np.maximum(big[k], read(im, 8, ang * 132 * 1.25 + 108, 60 - (hz[k] - 236) * 1.25))
    A.lay(big * np.clip(1.0 + 0.5 * n3 - 0.35 * sm(0.1, 0.5, n2), 0, 1) * 0.92, (0.013, 0.013, 0.014), 0.50)
    small = np.zeros((int(20 * 10), int(60 * 10)), F)
    words(small, 10, "30 L", 30, 15, 14, FIRA % "Medium")
    k = np.where(cw & (np.abs(l[:, 1] - 52) < 9))[0]
    ww = np.zeros(A.k, F)
    ww[k] = read(small, 10, (np.mod(l[k, 0], TAU) - 1.5 * math.pi - 0.55) * 130 + 30, 10 - (l[k, 1] - 52))
    A.lay(ww * sm(-0.35, 0.1, n2) * 0.55, (0.300, 0.290, 0.220), 0.7)
    # a year in a niche: rock dust on whatever faces up, thicker by the wall; drips have left their rings in it
    shut = is_box & q("rope", "pack", "bag", "sweet0", "sweet1", "sweet2", "sweet3", "card", "cardback", "inside")
    A.lay(sm(0.72, 0.28, A.ao + 0.12 * n2) * np.where(shut, 0.5, 0.75), (0.030, 0.024, 0.017), 0.88)
    drip = cells(p * np.array([1, 1, 0.0], F), 58.0, 119)
    rd = drip[0] * 58
    size = 3 + 6 * np.mod(drip[2] * 5.17, 1)
    has = np.mod(drip[2] * 11.3, 1) < 0.30
    hole = has * sm(size + 0.8, size - 0.8, rd + 0.8 * n3)
    rim = has * np.exp(-((rd - size - 0.8) / 0.9) ** 2)
    thick = sm(0.45, 0.95, up) * np.clip(0.80 + 0.30 * n2 + 0.28 * n3 + 0.2 * n1, 0, 1) * (~shut) * (1 - 0.8 * hole)
    A.lay(thick * np.where(is_bag, 0.72, 0.80), ROCKDUST * (1.0 + 0.14 * n3 + 0.4 * rim)[:, None], 0.95, 0.0)
    A.h += thick * (0.25 + 0.25 * n3 + 0.5 * rim)
    A.lay((~shut) * sm(0.0, 0.5, up) * sm(0.95, 0.4, up) * np.clip(0.25 + 0.5 * n2 + 0.3 * n3, 0, 1) * 0.5, ROCKDUST * 0.9, 0.92)
    wet = (~shut) * (is_box | is_bag) * sm(26, 4, p[:, 2] + 9 * n2 + 6 * n1)
    A.lay(wet * 0.8, MUD * (1.3 + 0.3 * n3)[:, None], 0.66, 0.0)
    A.r = np.clip(A.r, 0.34, 1)


GROUPS = {"Stub": (stub, paint_stub, 1024, 1024, 30.0, 400), "Bolts": (bolts, paint_bolts, 2048, 1024, 20.0, 400), "Left": (lambda m: (box(m), lid(m), dry_bag(m)), paint_left, 4096, 2048, 60.0, 700)}
