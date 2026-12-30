# ==========================================================================
#  THE DROP  -  what a break in the ground round the hole shows (numpy only)
#  tools\td model blender/td_rim_section.py            ->  export/rim/T_Rim_Section_BC|_N|_ORM.png, 2048 x 4096
#
#  Four rows, each 3 m long (it closes on itself) and 1.5 m deep: road, turf, concrete path, bare soil. Under all of them lies the brown made ground
#  of the hole's wall (td_hole_textures.made), so that the side of a crack and the wall under the edge are the same earth. The first version had flat
#  ochre noodles for roots and yellow clay at a metre's depth, where the wall beside it is brown and full of brick.
# ==========================================================================
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_hole_textures as H  # noqa: E402
import td_rim_textures as R  # noqa: E402
from td_hole_shape import gnoise, smooth  # noqa: E402

LONG, DEEP = 3.0, 1.5
F = np.float32
rgb = H.rgb
BRICK = [(0.215, 0.074, 0.044), (0.180, 0.060, 0.040), (0.245, 0.108, 0.060), (0.150, 0.068, 0.054)]
CRUSHED = [(0.245, 0.230, 0.205), (0.200, 0.190, 0.172), (0.150, 0.145, 0.138), (0.105, 0.108, 0.115), (0.285, 0.262, 0.225)]
GRAVEL = [(0.210, 0.175, 0.130), (0.165, 0.125, 0.085), (0.120, 0.112, 0.105), (0.255, 0.235, 0.200), (0.060, 0.056, 0.054), (0.170, 0.095, 0.060)]


def earth(src, u0, v0, n, seed):
    """A tile with three metres by one and a half out of the four metres of the wall's made ground in its upper half, the two ends grown into each other."""
    b = int(0.32 * n / LONG)
    rows, cols = (int(v0 / src.px) + np.arange(n // 2)) % src.n, (int(u0 / src.px) + np.arange(n + b)) % src.n
    h, c, r = (a[np.ix_(rows, cols)].copy() for a in (src.h, src.c, src.r))
    w = ((np.arange(b) + 0.5) / b)[None]
    k = np.clip(0.5 + 3.0 * (w - 0.5) + (h[:, :b] - h[:, n:]) / 0.02 * 2.0 * w * (1 - w), 0, 1).astype(F)      # whatever stands higher shows
    for a in (h, r):
        a[:, :b] = a[:, n:] * (1 - k) + a[:, :b] * k
    c[:, :b] = c[:, n:] * (1 - k[..., None]) + c[:, :b] * k[..., None]
    t = H.Tile(n, LONG, seed)
    t.h[:n // 2], t.c[:n // 2], t.r[:n // 2] = h[:, :n], c[:, :n], r[:, :n]
    t.d = t.v * LONG
    return t


def lay(t, m, h, c, r):
    """A layer over what is there, where m says so."""
    m = np.clip(m, 0, 1).astype(F)
    t.h = t.h * (1 - m) + h * m
    t.c = t.c * (1 - m[..., None]) + np.asarray(c, F) * m[..., None]
    t.r = t.r * (1 - m) + r * m


def strew(t, n, lo, hi, y0, y1, pal, up=0.0, round_=(0.15, 0.4), bury=(0.25, 0.6), rough=0.8, power=2.2, tone=(0.75, 1.2)):
    """Stones between two depths, the large ones last."""
    for r in np.sort(H.sizes(t.rng, n, lo, hi, power)):
        r = float(r)
        if y1 - y0 < 1.6 * r:
            continue
        cx, cy = t.rng.uniform(0, LONG), t.rng.uniform(y0 + 0.8 * r, y1 - 0.8 * r)
        H.stone(t, cx, cy, r, rgb(*pal[t.rng.integers(len(pal))]) * t.rng.uniform(*tone), rough, up, float(t.rng.uniform(*round_)), bury=float(t.rng.uniform(*bury)))


def hair(t, out, x, y, a, length, w, pull=0.10, bend=0.22, twig=0):
    """A thread of root: it wanders, sinks a little, gets thinner and forks."""
    s = 0.0
    while s < length and -0.002 < y < DEEP:
        st = t.rng.uniform(0.004, 0.009)
        a += t.rng.normal(0, bend) + pull * math.cos(a)                       # y runs down the picture: a quarter turn is straight down
        x1, y1 = x + st * math.cos(a), y + st * math.sin(a)
        f = 1.0 - 0.75 * s / length
        H.line(t, out, x, y, x1, y1, w * f, w * f)
        x, y, s = x1, y1, s + st
        if twig < 2 and t.rng.random() < 0.07:
            hair(t, out, x, y, a + t.rng.choice((-1, 1)) * t.rng.uniform(0.4, 1.1), (length - s) * t.rng.uniform(0.25, 0.7), w * f * 0.7, pull, bend, twig + 1)


def limb(t, x, y, a, length, rad, level):
    """A root as thick as a pencil or a finger, half out of the earth, and where it tore off its pale wood."""
    s, n = 0.0, 0
    while s < length and 0.02 < y < DEEP:
        st = 0.006 + 0.5 * rad
        a += t.rng.normal(0, 0.13) + 0.02 * math.cos(a)
        x1, y1 = x + st * math.cos(a), y + st * math.sin(a)
        q = rad * (1.0 - 0.6 * s / length)
        sel, p, v = t.window((x + x1) / 2, (y + y1) / 2, st / 2 + q + 2 * t.px)
        ux, uy = math.cos(a), math.sin(a)
        k = np.clip(p * ux + v * uy, -st / 2, st / 2)
        d = np.hypot(p - k * ux, v - k * uy) / q
        h = level + q * (np.sqrt(np.clip(1 - d * d, 0, 1)) * 1.1 - 0.2)
        old, c = t.h[sel], t.c[sel]
        m = (d < 0.98) & (h > old)
        old[m] = h[m]
        t.h[sel] = old
        grain = 1 + 0.25 * gnoise(p / 0.0035 + 31 * x, v / 0.0035 + 17 * y, 4) + 0.12 * math.sin(n * 2.4)
        c[m] = (np.where((s < 0.006), rgb(0.27, 0.205, 0.125)[None, None], rgb(0.098, 0.068, 0.043)[None, None]) * grain[..., None])[m]
        t.c[sel] = c
        x, y, s, n = x1, y1, s + st, n + 1


def road(t):
    d, no = t.d, t.noise
    ash(t)
    base = 0.36 + 0.022 * no(4, seed=61, octaves=3)
    fines = rgb(0.092, 0.074, 0.054)[None, None] * (1 + 0.22 * no(90, seed=62, octaves=2))[..., None]
    lay(t, smooth(0.010, -0.010, d - base), 0.004 * no(60, seed=63, octaves=3), fines, 0.92)
    strew(t, 4600, 0.003, 0.010, 0.092, 0.375, CRUSHED, bury=(0.2, 0.7))
    strew(t, 900, 0.010, 0.036, 0.095, 0.385, CRUSHED, bury=(0.15, 0.55))
    soak(t, smooth(0.16, 0.42, d) * 0.55 + 0.18)
    for top, bottom, seed, n, lo, hi in ((0.036, 0.101, 71, 1500, 0.004, 0.0135), (-0.01, 0.038, 74, 3600, 0.0018, 0.0058)):
        low = bottom + 0.0035 * no(9, seed=seed, octaves=3)
        face = 0.016 + 0.004 * t.facets(38, 38, seed + 1)[0] + 0.0016 * no(170, seed=seed + 2, octaves=2)      # it breaks straight and stands out over the stone
        lay(t, smooth(0.0025, -0.0025, d - low) * (d > top), face, rgb(0.0165, 0.0160, 0.0158)[None, None] * (1 + 0.25 * no(120, seed=seed + 3))[..., None], 0.74)
        strew(t, n, lo, hi, max(top, 0.0), bottom - 0.002, [(0.036, 0.035, 0.034), (0.030, 0.029, 0.029), (0.115, 0.110, 0.104), (0.165, 0.152, 0.140), (0.085, 0.080, 0.082)],
              up=0.017, bury=(0.45, 0.8), rough=0.72, power=1.6)


def turf(t):
    d, no, rng = t.d, t.noise, t.rng
    ash(t)
    # topsoil: dark, in crumbs, going over into the earth below in tongues
    f1, i1 = t.facets(52, 50, 81)
    f2, i2 = t.facets(170, 170, 82)
    tone = 1 + 0.22 * no(6, seed=83, octaves=3) + 0.28 * (i2 - 0.5) + 0.18 * (i1 - 0.5) + 0.12 * no(420, seed=84)
    k = smooth(0.05, -0.07, d - 0.255 - 0.07 * no(7, seed=85, octaves=3))
    lay(t, k, 0.011 * f1 + 0.0055 * f2 + 0.006 * no(12, seed=86, octaves=3), rgb(0.041, 0.030, 0.0195)[None, None] * tone[..., None], 0.95)
    strew(t, 260, 0.0025, 0.017, 0.05, 0.30, GRAVEL, up=0.004, round_=(0.5, 1.0), bury=(0.3, 0.75))
    level = t.blur(t.h, 0.05)
    at = lambda x, y: float(level[int(y / t.px) % t.n, int(x / t.px) % t.n])       # noqa: E731
    for _ in range(9):
        x, y = rng.uniform(0, LONG), rng.uniform(0.07, 0.26)
        limb(t, x, y, rng.choice((0.0, math.pi)) + rng.normal(0.25, 0.35), rng.uniform(0.18, 0.7), rng.uniform(0.0022, 0.0062), at(x, y))
    soak(t, 0.30 * k, rgb(0.043, 0.031, 0.020))
    # threads of root in three tones, thinning out downwards
    for n, wood, seed in ((520, (0.185, 0.142, 0.090), 1), (620, (0.115, 0.084, 0.052), 2), (420, (0.250, 0.200, 0.135), 3)):
        out = np.zeros_like(t.h)
        for _ in range(n):
            hair(t, out, rng.uniform(0, LONG), rng.uniform(0.012, 0.13) * rng.random() ** 0.5 + 0.012, rng.normal(1.57, 0.55), 0.03 + 0.20 * rng.random() ** 2.6, rng.uniform(0.0005, 0.0013))
        lay(t, 0.80 * out, t.h + 0.0009, np.array(wood, F), 0.9)
    # the mat: roots and dead stalks felted together, green only where the light came to it
    m = smooth(0.006, -0.006, d - 0.030 - 0.010 * no(26, seed=87, octaves=3))
    lay(t, m, 0.006 + 0.006 * no(40, seed=88, octaves=3) + 0.0025 * no(260, seed=89), rgb(0.032, 0.0235, 0.0140)[None, None] * (1 + 0.3 * no(80, seed=90, octaves=2))[..., None], 0.96)
    for n, col, y1, w in ((2600, (0.075, 0.053, 0.031), 0.040, 0.0013), (2300, (0.165, 0.126, 0.070), 0.034, 0.0011), (1100, (0.235, 0.190, 0.108), 0.024, 0.0011), (900, (0.058, 0.066, 0.022), 0.012, 0.0016)):
        out = np.zeros_like(t.h)
        for _ in range(n):
            y = y1 * rng.random() ** 1.2
            hair(t, out, rng.uniform(0, LONG), y, rng.normal(1.57, 0.9) if rng.random() < 0.6 else rng.uniform(0, 2 * math.pi), rng.uniform(0.008, 0.034), w * rng.uniform(0.5, 1.2), pull=0.03, bend=0.30, twig=1)
        lay(t, 0.85 * out * smooth(0.055, 0.030, d), t.h + 0.0018, np.array(col, F) * 1.0, 0.92)


def path(t):
    d, no = t.d, t.noise
    ash(t)
    base = 0.245 + 0.020 * no(5, seed=91, octaves=3)
    lay(t, smooth(0.012, -0.012, d - base), 0.005 * no(60, seed=92, octaves=3), rgb(0.080, 0.060, 0.042)[None, None] * (1 + 0.22 * no(90, seed=93, octaves=2))[..., None], 0.93)
    strew(t, 2200, 0.003, 0.011, 0.090, 0.265, CRUSHED + BRICK[:2], bury=(0.2, 0.7))
    strew(t, 330, 0.012, 0.045, 0.092, 0.275, CRUSHED[:3] + BRICK, round_=(0.05, 0.25), bury=(0.15, 0.5), rough=0.88)
    soak(t, smooth(0.10, 0.30, d) * 0.35 + 0.30)
    # the slab: it broke through its stones, not round them
    f1, i1 = t.facets(30, 30, 94, 0.8)
    f2, i2 = t.facets(120, 120, 95)
    sand = no(520, seed=96)
    low = 0.097 + 0.004 * no(12, seed=97, octaves=3)
    tone = 1 + 0.10 * no(7, seed=98, octaves=3) + 0.10 * (i2 - 0.5) + 0.10 * sand
    lay(t, smooth(0.003, -0.003, d - low), 0.018 + 0.006 * f1 + 0.0022 * f2 + 0.0007 * sand, rgb(0.215, 0.203, 0.182)[None, None] * tone[..., None], 0.90)
    strew(t, 2300, 0.0022, 0.0105, 0.004, 0.094, GRAVEL, up=0.0185, round_=(0.3, 0.8), bury=(0.62, 0.92), rough=0.66, power=1.7)
    damp = smooth(0.045, 0.10, d + 0.02 * no(9, seed=99, octaves=3)) * smooth(0.004, -0.004, d - low)
    t.c *= (1 - 0.38 * damp)[..., None]


def soil(t):
    d, no = t.d, t.noise
    ash(t)
    dry = smooth(0.07, 0.0, d + 0.02 * no(9, seed=101, octaves=3))[..., None]                # weathered at the top
    t.c = t.c * (1 - 0.55 * dry) + rgb(0.125, 0.096, 0.066) * 0.55 * dry * (1 + 0.2 * no(110, seed=102))[..., None]


def ash(t):
    """The ground of the houses that stood here before: a dark line of trodden ash, not everywhere, as thick as a hand or a finger."""
    no, own = t.noise, int(t.rng.integers(10, 900))
    mid, thick = t.rng.uniform(0.52, 0.70) + 0.06 * no(3, seed=own, octaves=4), 0.026 + 0.034 * no(6, seed=own + 9, octaves=3)
    k = smooth(0.012, -0.006, np.abs(t.d - mid) - thick) * smooth(-0.25, 0.15, no(4, 3, seed=own + 17, octaves=2)) * 0.85
    lay(t, k, t.h, rgb(0.023, 0.0215, 0.021)[None, None] * (1 + 0.5 * no(200, seed=54, octaves=2))[..., None], 0.95)


def soak(t, k, mud=rgb(0.070, 0.052, 0.035)):
    """Everything in it wears the earth it lay in, the hollows most."""
    low = smooth(0.006, -0.010, t.h - t.blur(t.h, 0.05))
    k = np.clip(k * (0.55 + 0.75 * low) * (1 + 0.6 * t.noise(24, seed=55, octaves=3)), 0, 0.9)[..., None]
    t.c = t.c * (1 - k) + mud * (1 + 0.2 * t.noise(140, seed=56, octaves=2))[..., None] * k


def finish(t):
    n = t.n
    wash = smooth(0.10, 0.55, gnoise(t.u * 64 + 0.8 * t.noise(9, seed=57, octaves=2), t.v * 14, 58, 64, 14)) * smooth(0.05, 0.30, t.d) * smooth(-0.2, 0.3, t.noise(8, seed=59, octaves=2))
    t.c = t.c * (1 - 0.30 * wash[..., None]) + rgb(0.078, 0.058, 0.039) * 0.30 * wash[..., None]           # rain has washed earth down over it, here and there
    t.c *= (1 + 0.17 * t.noise(640, seed=60) + 0.12 * t.noise(250, seed=64, octaves=2))[..., None]              # the grain of earth, or it looks out of focus at arm's length
    t.h += 0.0007 * t.noise(640, seed=60) + 0.0010 * t.noise(250, seed=64, octaves=2)
    t.h[n // 2:] = t.h[:n // 2][::-1]                                                                      # what is blurred closes over the edge
    h = t.h
    cav = np.clip(0.5 + 0.5 * (h - t.blur(h, 0.05)) / 0.010, 0, 1) * 0.6 + np.clip(0.5 + 0.5 * (h - t.blur(h, 0.25)) / 0.030, 0, 1) * 0.4
    low = smooth(0.52, 0.12, cav)[..., None] * 0.5
    c = (t.c * (1 - low) + (t.c * 0.45 + rgb(0.030, 0.021, 0.013) * 0.35) * low) * (0.74 + 0.40 * smooth(0.1, 0.8, cav))[..., None]
    return c[:n // 2], h[:n // 2], np.clip(t.r + 0.06 * low[..., 0], 0, 1)[:n // 2]


def main():
    words = [a for a in sys.argv[1:] if a.isdigit()]
    n = int(words[-1]) if words else 2048
    os.makedirs(R.OUT, exist_ok=True)
    src, _ = H.made(int(round(H.TILE * n / LONG)))
    rows = []
    for k, (paint, u0, v0) in enumerate(((road, 0.3, 0.1), (turf, 2.1, 2.2), (path, 1.2, 1.1), (soil, 3.0, 3.1))):
        t = earth(src, u0, v0, n, 200 + k)
        paint(t)
        rows.append(finish(t))
        print("[section]", paint.__name__, "mean", [round(float(q), 3) for q in rows[-1][0].mean((0, 1))], flush=True)
    c, h, r = (np.concatenate([row[i] for row in rows]) for i in range(3))
    R.write("T_Rim_Section", c, h, r, n / LONG, ao_r=5, ao_k=45.0)


if __name__ == "__main__":
    main()
