"""THE DROP - mission 3.3 "Finding Lena": the slate at the drain and what stands on it in chalk (set Slate), the sheet of chalk digits, and SM_Cabin33_SlateToday, a plane half a millimetre before the eighth row:
it wears the slate's own picture and writes the mean, the depth and the temperature of custom primitive data 0, 1 and 2 on it (M_Cabin33_Today). td_cabin33_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math
import os

import cv2
import numpy as np

from td_below22_kit import F, V3, fbm, rot, sm
from td_pool28_notes import pencil
from td_under24_paper import read

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
N_ = "SM_Cabin33_"
PX = 6.0                                                             # texels to a millimetre while it is drawn
FOOT = [96.0 + 54.0 * i for i in range(8)]                           # the feet of the eight rows, down from the upper edge of the slate (400 x 560)
HIGH = 18.0
DATE, TIMES, MEAN, DEEP, WARM = 11.0, (86.0, 134.0, 182.0), 236.0, 296.0, 332.0        # where the columns begin, from the left edge
ROWS = [("13 Jan", 18.1, 18.4, 18.2, 18.2), ("14 Jan", 18.3, 18.0, 18.2, 18.2), ("15 Jan", 18.2, 18.2, 18.5, 18.3), ("16 Jan", 18.0, 18.3, 18.1, 18.1), ("17 Jan", 18.4, 18.1, 18.2, 18.2), ("18 Jan", 18.2, 18.5, 18.3, 18.3), ("19 Jan", 18.1, 18.2, 18.2, 18.2)]
TODAY = "20 Jan"


def slate(m, o=N_ + "Slate"):
    """A school slate, 0.46 x 0.62 with its frame; it looks along +x, its middle is the origin."""
    k = dict(obj=o)
    y, z = np.meshgrid(np.linspace(-200, 200, 30), np.linspace(-280, 280, 40), indexing="ij")
    m.grid("slate", np.stack([np.full(y.shape, 2.0), y, z], -1), np.stack([y, z], -1), np.stack([y, z, 0 * y], -1), flip=False, dens=2.1, **k)
    m.box("board", (-6, 0, 0), (8, 410, 570), 1.0, dens=0.3, skip=("x",), **k)
    for y, z, s in ((-213, 0, (20, 36, 620)), (213, 0, (20, 36, 620)), (0, 292, (19, 390, 36)), (0, -292, (19, 390, 36))):
        m.box("frame", (0, y, z), s, 3.0, seg=2, n=(1, 1 if s[1] < 100 else 9, 1 if s[2] < 100 else 12), dens=0.95, deform=lambda P: P + 1.2 * fbm(P.reshape(-1, 3), 60, 3, 3).reshape(P.shape[:-1])[..., None] * [1, 0.4, 0.4], **k)
    for y in (-213, 213):
        for z in (-292, 292):
            m.lathe("screw", [(4.2, 0), (4.0, 1.0), (2.0, 1.5), (0.01, 1.5)], 12, rot((0, 1, 0), 90), V3(9.8, y + 3, z + 2), dens=1.2, **k)


def noise(shape, px, cell, seed, oct_=4, gain=0.5):
    y, x = np.mgrid[0:shape[0], 0:shape[1]].astype(F) / px
    return fbm(np.stack([x.ravel(), y.ravel(), np.zeros(x.size, F)], 1), cell, seed, oct_, gain).reshape(shape)


def chalked(im, px, seed, press=1.0):
    """Turns drawn lines into chalk: soft at their edges, broken where the slate is rough, a breath of dust beside them."""
    soft = cv2.GaussianBlur(im, (0, 0), 0.34 * px)
    grit = 0.85 * noise(im.shape, px, 1.3, seed, 3, 0.62) + 0.55 * noise(im.shape, px, 0.45, seed + 1, 2) + 0.45 * noise(im.shape, px, 26, seed + 2, 3)
    core = sm(0.34, 0.80, soft * 1.12 + 0.60 * grit) * sm(0.02, 0.22, soft)
    dust = 0.13 * cv2.GaussianBlur(im, (0, 0), 1.5 * px) * (1 + grit)
    return np.clip(press * np.maximum(core, dust), 0, 1).astype(F)


def ring(im, px, x, y, a, b, seed, wide):
    t = np.linspace(-0.5, TAU + 0.35, 90) - 1.2
    r = rng(seed)
    k = 1 + 0.03 * np.sin(2 * t + r.uniform(0, 6)) + 0.05 * (t - t[0]) / TAU
    q = np.stack([(x + a * k * np.cos(t)) * px, (y + b * k * np.sin(t)) * px], 1)
    cv2.polylines(im, [(q * 16).astype(np.int32)], False, 0.86, max(1, int(round(wide * px))), cv2.LINE_AA, 4)


def written():
    """What stands on the slate now, and what has been wiped off it."""
    size = (int(560 * PX), int(400 * PX))
    now, old = np.zeros(size, F), np.zeros(size, F)
    r = rng(20)

    def say(im, text, x, y, seed, high=HIGH, press=0.92):
        return pencil(im, PX, text, x, y + r.normal(0, 0.7), high, seed, wide=2.3 * high / HIGH, press=press, gap=0.10)
    for t, x in (("s", 100), ("s", 148), ("s", 196), ("mean", 232), ("cm", 292), ("deg", 336)):
        say(now, t, x, 47, 700 + int(x), 11.0, 0.8)
    for i, (d, a, b, c, mean) in enumerate(ROWS):
        say(now, d, DATE, FOOT[i], 10 * i)
        for j, v in enumerate((a, b, c)):
            say(now, "%.1f" % v, TIMES[j], FOOT[i], 10 * i + 1 + j, 15.6)
        say(now, "%.1f" % mean, MEAN, FOOT[i], 10 * i + 5)
        ring(now, PX, MEAN + 18.0, FOOT[i] - 8.4, 27.0, 15.5, 30 + i, 1.8)
        say(now, "10", DEEP, FOOT[i], 10 * i + 6)
        say(now, "10.8", WARM, FOOT[i], 10 * i + 7)
    say(now, TODAY, DATE, FOOT[7], 90)
    for i in range(8):                                               # the week before, and the one before that
        for week in (0, 1):
            y = FOOT[i] + (6.0 if week else -4.0)
            say(old, "%d Jan" % (6 + i) if not week else "%d Dec" % (30 - i % 2 - i), DATE + 3 * week, y, 300 + 20 * i + week)
            for j in range(3):
                say(old, "%.1f" % (18.2 + r.normal(0, 0.15)), TIMES[j] + r.normal(0, 3), y, 310 + 20 * i + j + 5 * week, 15.6)
            say(old, "%.1f" % (18.2 + r.normal(0, 0.06)), MEAN + r.normal(0, 3), y, 340 + 20 * i + week)
            ring(old, PX, MEAN + 18, y - 8.4, 27, 15, 60 + i + 10 * week, 1.8)
            say(old, "10", DEEP + r.normal(0, 3), y, 350 + 20 * i + week)
            say(old, "10.8", WARM + r.normal(0, 3), y, 360 + 20 * i + week)
    n = 61                                                           # a wet cloth has gone over it, slanting down from the left
    k = np.zeros((n, n), F)
    cv2.line(k, (6, 14), (54, 46), 1.0, 5, cv2.LINE_AA)
    smear = cv2.filter2D(old, -1, k / k.sum())
    left = 0.30 * chalked(old, PX, 9) * sm(-0.1, 0.45, noise(size, PX, 70, 15)) + 0.55 * smear
    return chalked(now, PX, 3), np.clip(left, 0, 1)


def paint_slate(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 120, 1, 4), fbm(p, 19, 2, 5), fbm(p, 1.7, 3, 3)
    A.lay(np.ones(A.k), (0.05, 0.05, 0.05), 0.7)
    s = q("slate")
    y, z = l[:, 0], l[:, 1]
    A.lay(s * 1.0, np.array([0.0235, 0.0255, 0.0285], F) * (1 + 0.12 * n1 + 0.10 * n2 + 0.10 * n3)[:, None], 0.70)
    A.h += s * (0.05 * n3 + 0.12 * n2)
    wipe = fbm(np.stack([p[:, 0], y * 0.55 + z * 0.83, 0.13 * (z * 0.55 - y * 0.83)], 1).astype(F)[:, [0, 2, 1]], 30, 7, 4, 0.6)
    A.lay(s * np.clip(0.42 + 0.75 * wipe + 0.35 * n1, 0, 1) * 0.20, (0.175, 0.176, 0.172), 0.88)                                          # the grey that no cloth takes off
    for i in range(10):                                              # ruled long ago with a nail
        A.lay(s * sm(1.0, 0.3, np.abs(z - (238 - 54 * i) - 0.8 * n1)) * 0.5, (0.075, 0.078, 0.080), 0.8)
    A.lay(s * A.lines(3, 240, (10, 120), 1.0, 0.3) * 0.30, (0.095, 0.097, 0.097), 0.8)
    k = np.where(s)[0]
    now, old = written()
    for im, col, depth in ((old, (0.300, 0.300, 0.290), 0.62), (now, (0.560, 0.555, 0.530), 0.96)):
        w = np.zeros(A.k, F)
        w[k] = read(im, PX, y[k] + 200, 280 - z[k])
        A.lay(w * depth, np.asarray(col, F) * (1 + 0.06 * n3)[:, None], 0.95)
        A.h += w * 0.10 * depth
    f = q("frame", "board")
    along = np.where(np.abs(p[:, 1]) > 195, p[:, 2], p[:, 1])
    g = fbm(np.stack([p[:, 0], np.where(np.abs(p[:, 1]) > 195, p[:, 1], p[:, 2]), along * 0.04], 1).astype(F), 7, 8, 4, 0.6)
    A.lay(f * 1.0, np.array([0.176, 0.166, 0.146], F) * (1 + 0.25 * g + 0.08 * n1)[:, None], 0.82)
    A.lay(f * sm(0.20, 0.5, g) * 0.6, (0.066, 0.060, 0.050), 0.85)
    A.lay(f * np.exp(-((p[:, 2] + 160) / 70) ** 2) * sm(180, 215, np.abs(p[:, 1])) * 0.5, (0.075, 0.058, 0.042), 0.55)                      # where hands take it
    A.lay(f * sm(-255, -290, p[:, 2]) * np.clip(0.4 + n2, 0, 1) * 0.35, (0.330, 0.330, 0.315), 0.92)                                       # chalk dust on the lower rail
    A.h += f * 0.5 * g
    A.lay(q("screw") * 1.0, np.array([0.110, 0.060, 0.034], F) * (1 + 0.2 * n2)[:, None], 0.8, 0.1)
    A.lay(sm(0.5, 0.1, A.ao) * 0.45, (0.020, 0.018, 0.015), 0.9, 0.0)
    A.r = np.clip(A.r, 0.3, 1)


def digits(out):
    """1024 x 512, ten texels to a millimetre: the digits in chalk, five in a row, in cells of 20.4 x 25.6; each begins 4 from the left of its cell and stands 21 below its upper edge."""
    im = np.zeros((512 * 2, 1024 * 2), F)
    for i in range(10):
        c = np.zeros((256 * 2, 204 * 2), F)
        pencil(c, 20.0, str(i), 4.0, 21.0, HIGH, 800 + i, wide=2.3, press=0.92, fours=0.10)
        a, b = 408 * (i % 5), 512 * (i // 5)
        im[b:b + 512, a:a + 408] = c
    im = cv2.resize(chalked(im, 20.0, 40), (1024, 512), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out, "T_Cabin33_ChalkDigits.png"), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8))
    print("ChalkDigits written", flush=True)


def today(A):
    """The plane before the eighth row. First UVs: the slate's own picture at that place; second: millimetres from the slate's left edge, and up from the feet of the row."""
    import td_crypt31_build as B
    k = np.isin(A.isl, [i for i, s in enumerate(A.m.isl) if s["part"] == "slate"])
    P, uv = A.P[k].reshape(-1, 3), A.uv[k].reshape(-1, 2)
    fit, *_ = np.linalg.lstsq(np.column_stack([P[:, 1:], np.ones(len(P))]), uv, rcond=None)
    y, z = np.meshgrid(np.linspace(-198, 198, 12), 280 - FOOT[7] + np.linspace(-13, 32, 4), indexing="ij")
    V = np.stack([np.full(y.shape, 2.5), -y, z], -1).reshape(-1, 3) / 1000                                                                 # in the frame of the builder, whose y is Unreal's
    T = B.facing(V, B.lattice(12, 4), ("dir", (1, 0, 0)))
    one = B.part(V, T, np.column_stack([y.ravel(), z.ravel(), np.ones(y.size)]) @ fit, np.ones((len(V), 4)), "Today", 60.0)
    one["sky"] = np.stack([y.ravel() + 200, z.ravel() - (280 - FOOT[7])], 1)
    B.write(N_ + "SlateToday", [one])


GROUPS = {"Slate": (slate, paint_slate, 2048, 2048, 60.0, 900)}
