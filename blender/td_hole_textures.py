"""THE DROP - the ground and rock textures of the sinkhole, made in numpy: seamless 4 m tiles of broken limestone, brown clay,
river gravel and made ground, and a fine 0.8 m grain for all of them at arm's length.

    blender -b --factory-startup -P blender/td_hole_textures.py               all, 2048 px (the limestone 4096), to export/hole/textures
    blender -b --factory-startup -P blender/td_hole_textures.py -- Gravel     one of them
    blender -b --factory-startup -P blender/td_hole_textures.py -- Gravel 1024 <folder>

Every tile starts as a height map in metres built the way the ground is: stones and brick ends laid one by one into soil,
rock broken along flat faces, clay torn, cracked and smeared. Colour, roughness and normals come from the same heights.
  T_Hole_<X>_BCH.png   base colour (sRGB), alpha = height 0..1 (for blending one ground over another)
  T_Hole_<X>_NRA.png   normal x and y (the second one down the picture, Unreal's way), blue = roughness, alpha = cavity
Rows go down the picture; the picture's top is up on a wall.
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
from td_hole_shape import cells, fbm, gnoise, h32, smooth  # noqa: E402

TAU = 2 * math.pi
TILE = 4.0


class Tile:
    def __init__(self, n, size, seed):
        self.n, self.size, self.px = n, size, size / n
        ax = (np.arange(n, dtype=np.float32) + 0.5) / n
        self.u, self.v = np.meshgrid(ax, ax)                # 0..1, v down the picture
        self.h = np.zeros((n, n), dtype=np.float32)
        self.c = np.zeros((n, n, 3), dtype=np.float32)
        self.r = np.full((n, n), 0.85, dtype=np.float32)
        self.rng = np.random.default_rng(seed)

    def noise(self, nx, ny=None, seed=0, octaves=1, warp=0.0):
        ny = ny or nx
        u, v = self.u * nx, self.v * ny
        if octaves == 1:
            return gnoise(u, v, seed, nx, ny)
        return fbm(u, v, seed, octaves, nx=nx, ny=ny)

    def facets(self, nx, ny=None, seed=0, tilt=1.0, dome=1.1, spread=0.5, wu=0.0, wv=0.0):
        """As td_hole_shape.facets, and which face each point is on (a random number per face)."""
        ny = ny or nx
        dx, dy, ids = cells((self.u + wu) * nx, (self.v + wv) * ny, seed, nx, ny)
        best, who = None, None
        for k in range(9):
            cx, cy = ids[k]
            g1, g2 = (h32(cx, cy, seed + 3) - 0.5) * 2 * tilt, (h32(cx, cy, seed + 4) - 0.5) * 2 * tilt
            q = (h32(cx, cy, seed + 5) - 0.5) * spread + g1 * dx[k] + g2 * dy[k] - dome * (dx[k] ** 2 + dy[k] ** 2)
            i = h32(cx, cy, seed + 6)
            if best is None:
                best, who = q, i
            else:
                m = q > best
                best, who = np.where(m, q, best), np.where(m, i, who)
        return best, who

    def edges(self, nx, ny=None, seed=0, wu=0.0, wv=0.0):
        """Distance (in cells) to the border between the two nearest cells, and a random number per border."""
        ny = ny or nx
        dx, dy, ids = cells((self.u + wu) * nx, (self.v + wv) * ny, seed, nx, ny)
        d = np.stack([np.sqrt(a * a + b * b) for a, b in zip(dx, dy)])
        o = np.argsort(d, axis=0)[:2]
        d1, d2 = np.take_along_axis(d, o, 0)
        hh = np.stack([h32(a, b, seed + 9) for a, b in ids])
        p, q = np.take_along_axis(hh, o, 0)
        return d2 - d1, np.mod(p + q, 1.0)

    def window(self, cx, cy, rad):
        """Index arrays of a square round (cx, cy) metres, wrapped, and the offsets from the middle in metres."""
        k = int(rad / self.px) + 2
        ci, cj = cx / self.px, cy / self.px
        i0, j0 = int(ci), int(cj)
        ii, jj = np.arange(i0 - k, i0 + k + 1), np.arange(j0 - k, j0 + k + 1)
        x, y = np.meshgrid((ii + 0.5 - ci) * self.px, (jj + 0.5 - cj) * self.px)
        return np.ix_(jj % self.n, ii % self.n), x.astype(np.float32), y.astype(np.float32)

    def blur(self, a, metres):
        k = max(1, int(metres / self.px / 2))
        for _ in range(2):
            for ax in (0, 1):
                p = np.concatenate([np.take(a, range(-k - 1, 0), ax), a, np.take(a, range(0, k), ax)], ax).astype(np.float64)
                c = np.cumsum(p, ax)
                w = 2 * k + 1
                a = ((np.take(c, range(w, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - w), ax)) / w).astype(np.float32)
        return a

    def finish(self, strength=1.0, dirt=(0.10, 0.075, 0.05), dirt_amount=0.6, ao_m=0.05, ao_h=0.010):
        """Hollows gather dirt and shade; returns the two pictures as float arrays."""
        h = self.h
        cav = np.clip(0.5 + 0.5 * (h - self.blur(h, ao_m)) / ao_h, 0, 1) * 0.6 + np.clip(0.5 + 0.5 * (h - self.blur(h, ao_m * 5)) / (ao_h * 3), 0, 1) * 0.4
        low = smooth(0.52, 0.12, cav)[..., None] * dirt_amount
        col = self.c * (1 - low) + (self.c * 0.45 + np.array(dirt, dtype=np.float32) * 0.35) * low
        col = col * (0.72 + 0.42 * smooth(0.1, 0.8, cav))[..., None]
        du = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * self.px) * strength
        dv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * self.px) * strength
        k = 1.0 / np.sqrt(1 + du * du + dv * dv)
        lo, hi = np.percentile(h[::4, ::4], (0.5, 99.5))
        height = 0.02 + 0.98 * np.clip((h - lo) / (hi - lo), 0, 1)           # it lies in the alpha channel, and where that is nothing at all the colour is thrown away on the way
        rough = np.clip(self.r + 0.08 * low[..., 0], 0.03, 1.0)
        srgb = np.clip(col, 0, 1)
        srgb = np.where(srgb <= 0.0031308, srgb * 12.92, 1.055 * np.power(np.maximum(srgb, 1e-6), 1 / 2.4) - 0.055)
        bch = np.concatenate([srgb, height[..., None]], -1)
        nra = np.stack([-du * k * 0.5 + 0.5, -dv * k * 0.5 + 0.5, rough, 0.25 + 0.75 * cav], -1)
        info = {"albedo": [round(float(x), 3) for x in col.reshape(-1, 3).mean(0)], "rough": round(float(rough.mean()), 3),
                "height_mm": [round(float(lo) * 1000, 1), round(float(hi) * 1000, 1)]}
        return bch, nra, info


def rgb(*c):
    return np.array(c, dtype=np.float32)


# ------------------------------------------------------------------ stones
def stone(t, cx, cy, r, col, rough, up, round_, tone=0.12, bury=0.35, speck=None):
    """One stone: an oval dome (round_ = 1) or one cut by flat faces (0), standing out of what is there where it is higher."""
    rng = t.rng
    sel, x, y = t.window(cx, cy, r * 1.25)
    a = rng.uniform(0, TAU)
    e = rng.uniform(0.62, 1.0)
    p, q = (x * math.cos(a) + y * math.sin(a)) / r, (-x * math.sin(a) + y * math.cos(a)) / (r * e)
    d2 = p * p + q * q
    dome = np.sqrt(np.clip(1 - d2, 0, 1))
    if round_ < 1:
        cut = np.full(x.shape, 9.0, dtype=np.float32)
        for k in range(rng.integers(5, 8)):
            b = a + TAU * k / 6 + rng.uniform(-0.4, 0.4)
            s = rng.uniform(1.0, 2.6)
            cut = np.minimum(cut, s * (rng.uniform(0.62, 0.95) - (np.cos(b) * p + np.sin(b) * q)))
        flat = np.minimum(cut, rng.uniform(0.45, 0.8) + rng.uniform(-0.3, 0.3) * p + rng.uniform(-0.3, 0.3) * q)
        dome = dome * round_ + flat * (1 - round_)
        inside = (flat if round_ < 0.5 else dome) > 0.02
    else:
        inside = d2 < 0.995
    old = t.h[sel]
    h = up + r * 0.8 * (dome - bury)
    m = inside & (h > old)
    if not m.any():
        return
    old[m] = h[m]
    t.h[sel] = old
    k = 1 + tone * (gnoise(x / (r * 0.5) + cx * 31, y / (r * 0.5) + cy * 17, 5)) + rng.uniform(-tone, tone)
    c = t.c[sel]
    c[m] = (np.asarray(col)[None, None, :] * k[..., None])[m]
    if speck is not None:
        s = h32((x / 0.004).astype(np.int64) + 977, (y / 0.004).astype(np.int64) + int(cx * 999), 7) > 0.93
        c[m & s] = speck
    t.c[sel] = c
    q2 = t.r[sel]
    q2[m] = rough
    t.r[sel] = q2


def sizes(rng, n, lo, hi, power):
    """n radii between lo and hi, many small, few large."""
    u = rng.random(n)
    a, b = lo ** (1 - power), hi ** (1 - power)
    return (a + (b - a) * u) ** (1 / (1 - power))


# ------------------------------------------------------------------ cracks and veins
def line(t, out, x0, y0, x1, y1, w0, w1, edge=0.0):
    """A straight piece of a line into the picture `out` (0 to 1), its width in metres at both ends. What is thinner than a texel gets fainter: drawn as a texel or none it falls apart into dashes.
    With an `edge` it leaves instead how far inside the line a place lies, in metres, down to that far outside: for a crack whose edges are broken later."""
    long_ = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / max(long_, 1e-9), (y1 - y0) / max(long_, 1e-9)
    sel, x, y = t.window((x0 + x1) / 2, (y0 + y1) / 2, long_ / 2 + max(w0, w1) / 2 + t.px + edge)
    s = np.clip(x * ux + y * uy, -long_ / 2, long_ / 2)
    d, w = np.hypot(x - s * ux, y - s * uy), w0 + (w1 - w0) * (s / max(long_, 1e-9) + 0.5)
    if edge:
        out[sel] = np.maximum(out[sel], w / 2 - d)
        return
    out[sel] = np.maximum(out[sel], np.clip((np.maximum(w, t.px) / 2 - d) / t.px + 0.5, 0, 1) * np.minimum(1.0, w / t.px))


def crack(t, out, rng, x, y, a, length, wide, bend=1.0, twig=0, edge=0.0, fine=None):
    """A line as stone breaks: short straight pieces that keep to one direction on the whole, narrowing to nothing at both ends; now and then a twig leaves it, or it goes on a finger's breadth to the side.
    `fine`: a second source of chance, for a line that wanders by a millimetre between two bends as well and does not run along a ruler."""
    s, d, w0 = 0.0, 0.0, 0.0
    while s < length:
        step = rng.uniform(0.006, 0.024) * (0.7 + 0.6 * length)
        d = rng.normal(0, 0.50 * bend) if rng.random() < 0.14 else 0.72 * d + rng.normal(0, 0.17 * bend)
        f = min(1.0, (s + step) / length)
        w1 = wide * min(1.0, 5.0 * f * (1.0 - f)) ** 0.8 * rng.uniform(0.55, 1.15)
        x1, y1 = x + step * math.cos(a + d), y + step * math.sin(a + d)
        k = max(1, int(step / 0.005)) if fine is not None else 1
        xa, ya, wa = x, y, w0
        for j in range(1, k + 1):
            off = fine.normal(0, 0.0009) if j < k else 0.0
            xb, yb, wb = x + (x1 - x) * j / k - off * math.sin(a + d), y + (y1 - y) * j / k + off * math.cos(a + d), w0 + (w1 - w0) * j / k
            line(t, out, xa, ya, xb, yb, wa, wb, edge)
            xa, ya, wa = xb, yb, wb
        s, x, y, w0 = s + step, x1, y1, w1
        if bend > 0.5 and twig < 2 and rng.random() < 0.045:
            crack(t, out, rng, x, y, a + d + rng.choice((-1, 1)) * rng.uniform(0.4, 1.2), (length - s) * rng.uniform(0.12, 0.45), w1 * 0.7, bend, twig + 1, edge, fine)
        if rng.random() < 0.025:
            side = rng.choice((-1, 1)) * rng.uniform(0.004, 0.012)
            x, y, w0 = x - side * math.sin(a) - 0.012 * math.cos(a), y + side * math.cos(a) - 0.012 * math.sin(a), w0 * 0.4


def soft(x):
    """Spread over the neighbouring texels, a quarter to each side."""
    for ax in (0, 1):
        x = 0.25 * np.roll(x, 1, ax) + 0.5 * x + 0.25 * np.roll(x, -1, ax)
    return x


# ------------------------------------------------------------------ the tiles
def limestone(n):
    t = Tile(n, TILE, 11)
    wu, wv = 0.030 * t.noise(7, seed=1, octaves=4), 0.030 * t.noise(7, seed=2, octaves=4)       # nothing runs straight
    f1, i1 = t.facets(6, 8, 21, 1.1, 0.95, 0.6, wu=wu, wv=wv)
    f2, i2 = t.facets(15, 22, 31, 1.15, 0.92, 0.6, wu=wu, wv=wv)
    f3, i3 = t.facets(44, 60, 41, 1.15, 0.92, 0.6, wu=0.6 * wu, wv=0.6 * wv)
    f4, i4 = t.facets(150, 180, 51, 1.1, 1.0, wu=0.4 * wu, wv=0.4 * wv)
    broken = smooth(-0.35, 0.35, t.noise(4, seed=3, octaves=2))             # hackly here, weathered smooth there
    t.h = 0.040 * f1 + 0.021 * f2 * (0.40 + 0.60 * broken) + 0.0082 * f3 * (0.18 + 0.82 * broken) + 0.0024 * f4 * (0.12 + 0.88 * broken)
    t.h += 0.006 * t.noise(11, seed=4, octaves=3) + 0.0012 * t.noise(120, seed=5, octaves=3)
    lam = gnoise(t.u * 5, (t.v + 0.35 * wv) * 170, 6, 5, 170) * smooth(0.0, 0.5, t.noise(5, 7, seed=7))  # the finest bedding, etched out by the weather
    t.h += 0.0016 * lam
    # cracks: a few open ones along the beds and down the joints, and hairlines where the stone is broken (they were borders of cells once: honeycombs, loops and dashes)
    rng = np.random.default_rng(1117)
    gap, c2, vein, fine = np.full_like(t.h, -1.0), np.zeros_like(t.h), np.zeros_like(t.h), np.random.default_rng(1118)

    def way():
        k = rng.random()
        return rng.normal(0, 0.13) if k < 0.42 else math.pi / 2 + rng.normal(0, 0.20) if k < 0.76 else rng.uniform(0, math.pi)
    for _ in range(24):
        crack(t, gap, rng, *rng.uniform(0, TILE, 2), way(), rng.uniform(0.35, 1.7), rng.uniform(0.0016, 0.0046), edge=0.012, fine=fine)
    k = 0
    while k < 150:
        x, y = rng.uniform(0, TILE, 2)
        if broken[int(y / t.px) % n, int(x / t.px) % n] > rng.random():
            crack(t, c2, rng, x, y, way(), float(sizes(rng, 1, 0.06, 0.60, 2.0)[0]), rng.uniform(0.0006, 0.0017), fine=fine)
            k += 1
    # A groove a texel wide and a centimetre deep has walls that stand upright: seen from an arm's length its steps across the texels looked like twisted cord. So it is
    # spread over three to five of them and shallow, and what makes it dark is its colour.
    # The open ones gape in one place and close to a hair in the next, and here and there a chip has gone from their edge.
    core = np.clip((gap + 0.0021 * t.noise(170, seed=21, octaves=4)) / t.px + 0.5, 0, 1)
    chip = smooth(0.0, 0.0035, gap + 0.012 * np.clip(1.6 * t.noise(62, seed=22, octaves=4) - 0.35, 0, 1))
    c1, c2 = soft(soft(core)), soft(c2)
    t.h -= 0.0045 * c1 + 0.0020 * c2 + 0.0026 * soft(chip)
    # solution pits in the weathered parts
    dx, dy, ids = cells(t.u * 64, t.v * 64, 81, 64, 64)
    pit = np.zeros_like(t.h)
    for k in range(9):
        s = h32(ids[k][0], ids[k][1], 85)
        rad = 0.12 + 0.38 * h32(ids[k][0], ids[k][1], 86)
        pit = np.maximum(pit, np.where(s > 0.55, np.clip(1 - (dx[k] ** 2 + dy[k] ** 2) / rad ** 2, 0, 1), 0))
    pit *= smooth(-0.05, 0.35, t.noise(5, seed=8, octaves=2)) * (1 - 0.7 * broken)
    t.h -= 0.0055 * pit ** 0.7
    # colour: pale grey-buff, each broken face a little different, bedding stained, veins of white calcite, bits of shell
    tone = 1.0 + 0.10 * (i1 - 0.5) + 0.12 * (i2 - 0.5) + 0.09 * (i3 - 0.5) + 0.07 * (i4 - 0.5)
    tone += 0.20 * t.noise(3, seed=9, octaves=4) + 0.12 * t.noise(90, seed=10, octaves=2) + 0.07 * lam
    base = rgb(0.385, 0.362, 0.318)[None, None] * tone[..., None]
    warm = smooth(-0.05, 0.55, t.noise(4, 6, seed=12, octaves=3))[..., None]
    base = base * (1 - warm) + base * rgb(1.06, 0.93, 0.74) * warm
    grey = smooth(0.1, 0.6, t.noise(6, 5, seed=13, octaves=2))[..., None]
    base = base * (1 - 0.6 * grey) + (base * rgb(0.80, 0.83, 0.87)) * 0.6 * grey
    for _ in range(11):                                     # calcite healed older cracks: nearly straight, often several beside each other
        x, y = rng.uniform(0, TILE, 2)
        a, long_ = rng.choice((0.9, 1.35, 1.9, 2.3)) + rng.normal(0, 0.10), rng.uniform(0.35, 1.5)
        for j in range(rng.integers(1, 5)):
            off, on = 0.0 if j == 0 else rng.uniform(-0.07, 0.07), rng.uniform(-0.2, 0.2) * long_ * (j > 0)
            crack(t, vein, rng, x - off * math.sin(a) + on * math.cos(a), y + off * math.cos(a) + on * math.sin(a), a + rng.normal(0, 0.03), long_ * (1.0 if j == 0 else rng.uniform(0.2, 0.7)),
                  rng.uniform(0.0025, 0.0065) if j == 0 else rng.uniform(0.0008, 0.0022), 0.30)
    vein *= 0.72
    base = base * (1 - vein[..., None]) + rgb(0.54, 0.52, 0.47) * vein[..., None]
    t.h += 0.0012 * vein
    base = base * (1 + 0.07 * chip * (1 - core) - np.clip(0.62 * core + 0.30 * c1 + 0.75 * c2, 0, 0.84))[..., None]
    rust = smooth(0.42, 0.7, t.noise(26, seed=15, octaves=3))[..., None] * 0.55
    base = base * (1 - rust) + base * rgb(0.95, 0.60, 0.33) * rust
    t.c, t.r = base, 0.84 + 0.06 * t.noise(40, seed=16, octaves=2) - 0.22 * vein
    for _ in range(420):                                    # fossils: discs and lengths of sea lilies' stems, and shells cut across; thin rings looked like bubbles
        cx, cy = t.rng.uniform(0, TILE, 2)
        kind, r, a = t.rng.random(), float(t.rng.uniform(0.0035, 0.0085)), t.rng.uniform(0, TAU)
        long_ = r * t.rng.uniform(2.0, 5.0)
        sel, x, y = t.window(cx, cy, r + long_ + 0.004)
        x, y = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        if kind < 0.42:                                     # a disc, its canal in the middle
            d = np.hypot(x, y * t.rng.uniform(1.0, 1.8))
            m = np.clip((r - d) / t.px + 0.5, 0, 1) * (0.42 + 0.30 * smooth(0.55 * r, r, d)) - 0.5 * np.clip((0.22 * r - d) / t.px + 0.5, 0, 1)
        elif kind < 0.68:                                   # a length of stem
            m = np.clip((0.55 * r - np.hypot(np.maximum(np.abs(x) - long_ / 2 + 0.3 * r, 0), y)) / (1.6 * t.px) + 0.5, 0, 1) * t.rng.uniform(0.12, 0.36)
        else:                                               # a shell: a bow that thins out to its ends
            r *= 1.7
            d, turn = np.hypot(x, y * 1.3), np.abs(np.arctan2(y, x)) / t.rng.uniform(0.9, 1.7)
            m = np.clip((0.0011 * np.clip(1.6 * (1 - turn), 0, 1) - np.abs(d - r)) / t.px + 0.5, 0, 1) * np.clip(2.5 * (1 - turn), 0, 1) * 0.8
        t.c[sel] = t.c[sel] * (1 - m[..., None]) + rgb(0.52, 0.50, 0.45) * m[..., None]
        t.h[sel] += 0.0012 * m
    return t, t.finish(1.0, (0.13, 0.095, 0.055), 0.65, 0.05, 0.0075)


def clay(n):
    t = Tile(n, TILE, 12)
    wu, wv = 0.03 * t.noise(7, seed=1, octaves=4), 0.03 * t.noise(7, seed=2, octaves=4)
    f1, i1 = t.facets(11, 9, 21, 0.9, wu=wu, wv=wv)
    f2, i2 = t.facets(34, 30, 31, 1.0, wu=wu, wv=wv)
    f3, i3 = t.facets(95, 90, 41, 1.0)
    torn = smooth(-0.25, 0.35, t.noise(5, seed=3, octaves=2))
    smear = gnoise((t.u + wu) * 60, t.v * 7, 4, 60, 7) * smooth(0.0, 0.5, t.noise(6, 5, seed=5))       # wiped by what slid past
    t.h = 0.030 * f1 + torn * (0.013 * f2 + 0.0042 * f3) + (1 - torn) * 0.0035 * smear
    t.h += 0.012 * t.noise(9, seed=6, octaves=4) + 0.0010 * t.noise(150, seed=7, octaves=2)
    d, w = t.edges(19, 17, 51, wu=1.4 * wu, wv=1.4 * wv)
    dry = smooth(0.0, 0.4, t.noise(4, 5, seed=8, octaves=2))
    crack = np.where(w > 0.3, smooth(0.085, 0.015, d), 0.0) * dry
    t.h -= 0.011 * crack
    lay = gnoise(t.u * 4, (t.v + 0.8 * wv) * 38, 9, 4, 38) * smooth(-0.2, 0.4, t.noise(3, 6, seed=10))        # laid down in thin layers
    t.h += 0.0022 * lay
    tone = 1 + 0.16 * t.noise(4, seed=11, octaves=3) + 0.10 * (i1 - 0.5) + 0.13 * (i2 - 0.5) * torn + 0.07 * lay + 0.05 * t.noise(140, seed=12)
    c = rgb(0.170, 0.106, 0.054)[None, None] * tone[..., None]
    gley = smooth(0.12, 0.55, t.noise(8, 7, seed=13, octaves=3))[..., None]
    c = c * (1 - 0.75 * gley) + rgb(0.165, 0.145, 0.105) * tone[..., None] * 0.75 * gley
    ochre = smooth(0.25, 0.6, t.noise(13, 15, seed=14, octaves=3))[..., None]
    c = c * (1 - 0.7 * ochre) + rgb(0.225, 0.110, 0.035) * tone[..., None] * 0.7 * ochre
    t.c = c
    t.r = 0.80 + 0.10 * torn - 0.10 * (1 - torn) + 0.05 * t.noise(30, seed=15)
    pal = [(0.30, 0.27, 0.22), (0.21, 0.17, 0.12), (0.12, 0.10, 0.085), (0.27, 0.16, 0.10)]
    level = t.blur(t.h, 0.08)
    for r in np.sort(sizes(t.rng, 420, 0.006, 0.055, 2.4))[::-1]:
        cx, cy = t.rng.uniform(0, TILE, 2)
        up = float(level[int(cy / t.px) % n, int(cx / t.px) % n])
        stone(t, cx, cy, float(r), rgb(*pal[t.rng.integers(4)]), 0.72, up, 1.0 if t.rng.random() < 0.7 else 0.3, bury=float(t.rng.uniform(0.35, 0.75)))
    return t, t.finish(1.0, (0.07, 0.045, 0.025), 0.55, 0.06, 0.010)


def gravel(n):
    t = Tile(n, TILE, 13)
    t.h = 0.012 * t.noise(8, seed=1, octaves=4) + 0.0016 * t.noise(150, seed=2, octaves=2)
    tone = 1 + 0.2 * t.noise(6, seed=3, octaves=3) + 0.14 * t.noise(170, seed=4, octaves=2)
    t.c = rgb(0.185, 0.130, 0.078)[None, None] * tone[..., None]
    t.r[:] = 0.92
    pal = [((0.30, 0.275, 0.235), 0.66), ((0.24, 0.215, 0.18), 0.68), ((0.20, 0.150, 0.105), 0.74), ((0.065, 0.060, 0.058), 0.42),
           ((0.215, 0.135, 0.095), 0.70), ((0.35, 0.325, 0.28), 0.62), ((0.16, 0.145, 0.125), 0.66), ((0.25, 0.185, 0.115), 0.72)]
    w = np.array([5, 5, 5, 2, 2, 2, 4, 3], dtype=float)
    n1, n2, n3 = 260, 3000, 15000
    rs = np.concatenate([sizes(t.rng, n1, 0.055, 0.135, 2.2), sizes(t.rng, n2, 0.020, 0.055, 2.2), sizes(t.rng, n3, 0.006, 0.020, 2.0)])
    # small first, so the large ones lie over them; then a last handful of small ones on top
    order = np.argsort(rs + t.rng.normal(0, 0.012, len(rs)))
    for r in rs[order]:
        cx, cy = t.rng.uniform(0, TILE, 2)
        k = t.rng.choice(len(pal), p=w / w.sum())
        c, q = pal[k]
        r = float(r)
        up = float(0.5 * t.h[int(cy / t.px) % n, int(cx / t.px) % n]) + 0.10 * r
        stone(t, cx, cy, r, rgb(*c), q, min(up, 0.03), 1.0 if t.rng.random() < 0.8 else 0.45, tone=0.13, bury=float(t.rng.uniform(0.15, 0.6)))
    film = 0.30 + 0.45 * smooth(-0.3, 0.45, t.noise(7, seed=6, octaves=4))                 # the clay it lay in still clings to it
    low = smooth(0.03, -0.012, t.h - t.blur(t.h, 0.10))
    k = np.clip(film * (0.55 + 0.75 * low), 0, 0.92)[..., None]
    mud = rgb(0.165, 0.112, 0.064)[None, None] * (1 + 0.18 * t.noise(60, seed=7, octaves=3))[..., None]
    t.c = t.c * (1 - k) + mud * k
    t.r = np.clip(t.r * (1 - k[..., 0]) + 0.9 * k[..., 0], 0, 1)
    return t, t.finish(1.0, (0.085, 0.056, 0.031), 0.8, 0.05, 0.013)


def made(n):
    t = Tile(n, TILE, 14)
    wu, wv = 0.02 * t.noise(8, seed=1, octaves=2), 0.02 * t.noise(8, seed=2, octaves=2)
    f1, i1 = t.facets(13, 12, 21, 0.9, wu=wu, wv=wv)
    f2, i2 = t.facets(44, 42, 31, 1.0, wu=wu, wv=wv)
    f3, i3 = t.facets(130, 130, 41, 1.0)
    t.h = 0.026 * f1 + 0.013 * f2 + 0.0055 * f3 + 0.013 * t.noise(8, seed=3, octaves=4) + 0.0014 * t.noise(160, seed=4, octaves=2)
    tone = 1 + 0.25 * t.noise(5, seed=5, octaves=3) + 0.2 * (i2 - 0.5) + 0.22 * (i3 - 0.5) + 0.12 * t.noise(170, seed=6)
    c = rgb(0.060, 0.044, 0.030)[None, None] * tone[..., None]
    ash = smooth(0.34, 0.50, gnoise(t.u * 2, (t.v + 1.2 * wv) * 6, 7, 2, 6) + 0.18 * t.noise(16, 22, seed=8, octaves=3))   # tipped ash, in lenses
    ash = (ash * smooth(-0.6, 0.1, t.noise(40, 34, seed=9, octaves=2)))[..., None] * 0.8
    c = c * (1 - ash) + rgb(0.155, 0.145, 0.135) * tone[..., None] * ash
    rust = smooth(0.35, 0.65, t.noise(11, 12, seed=10, octaves=3))[..., None] * 0.6
    t.c = c * (1 - rust) + rgb(0.115, 0.055, 0.024) * tone[..., None] * rust
    t.r = 0.93 - 0.05 * ash[..., 0]
    rng = t.rng
    level = t.blur(t.h, 0.06)

    def at(cx, cy):
        return float(level[int(cy / t.px) % n, int(cx / t.px) % n])
    for r in np.sort(sizes(rng, 2600, 0.005, 0.05, 2.1))[::-1]:                            # stones, clinker, mortar, coal
        cx, cy = rng.uniform(0, TILE, 2)
        k = rng.random()
        if k < 0.42:
            col, q, rd = rgb(0.21, 0.19, 0.155) * rng.uniform(0.6, 1.4), 0.8, 0.6
        elif k < 0.62:
            col, q, rd = rgb(0.040, 0.036, 0.036), 0.45, 0.35                              # slag from the ironworks
        elif k < 0.80:
            col, q, rd = rgb(0.38, 0.355, 0.30), 0.92, 0.5
        elif k < 0.92:
            col, q, rd = rgb(0.20, 0.070, 0.040) * rng.uniform(0.7, 1.3), 0.88, 0.2
        else:
            col, q, rd = rgb(0.014, 0.014, 0.015), 0.35, 0.1
        stone(t, cx, cy, float(r), col, q, at(cx, cy), rd, bury=float(rng.uniform(0.25, 0.7)))
    for _ in range(150):                                                                    # brick ends and halves
        cx, cy = rng.uniform(0, TILE, 2)
        L, W = rng.choice([0.215, 0.12, 0.10, 0.07]) * 0.5, rng.choice([0.1025, 0.065, 0.065]) * 0.5
        a = rng.normal(0, 0.5) if rng.random() < 0.6 else rng.uniform(0, TAU)
        sel, x, y = t.window(cx, cy, math.hypot(L, W) * 1.2)
        p, q = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        # three sides from the mould, nearly straight and round at the corners; the fourth is where it broke, two faces at an angle and the grain of the clay;
        # then the chips it lost on the way down
        wave = 0.0011 * gnoise(x / 0.045 + cx * 7, y / 0.045, 3) + 0.0005 * gnoise(x / 0.008, y / 0.008 + cy * 5, 4)
        grain = 0.0024 * gnoise(x / 0.017 + cx * 11, y / 0.017, 5) + 0.0012 * gnoise(x / 0.006, y / 0.006 + cx * 3, 11)
        s1, s2, o = rng.uniform(0.1, 0.9), rng.uniform(0.1, 0.9), q - rng.uniform(-0.5, 0.5) * W
        end = L - rng.uniform(0.004, 0.026) + (np.minimum(s1 * o, -s2 * o) if rng.random() < 0.65 else np.maximum(-0.6 * s1 * o, 0.6 * s2 * o) - 0.3 * W) + grain
        rc = 0.0045
        a1, a2 = np.maximum(np.abs(q) - W + rc, 0), np.maximum(-p - L + rc, 0)
        edge = np.minimum(rc - np.hypot(a1, a2) + np.minimum(np.maximum(W - rc - np.abs(q), 0), np.maximum(p + L - rc, 0)) + wave, (end - p) * 0.85)
        for _ in range(int(rng.integers(1, 5))):
            u0, v0 = (rng.uniform(-L, L), rng.choice([-W, W])) if rng.random() < 0.5 else (rng.choice([-L, L * 0.9]), rng.uniform(-W, W))
            edge = np.minimum(edge, np.hypot(p - u0, (q - v0) * rng.uniform(0.8, 1.6)) - rng.uniform(0.004, 0.013) + 2.0 * grain)
        top = at(cx, cy) + rng.uniform(0.002, 0.024) + rng.uniform(-0.20, 0.20) * p + rng.uniform(-0.28, 0.28) * q + 0.0014 * gnoise(x / 0.014, y / 0.014, 6)
        h = top - 0.009 * np.clip(1 - edge / 0.005, 0, 1) ** 2
        old = t.h[sel]
        m = (edge > 0) & (h > old)
        old[m] = h[m]
        t.h[sel] = old
        col = rgb(*[(0.245, 0.080, 0.045), (0.200, 0.064, 0.042), (0.29, 0.125, 0.065), (0.17, 0.075, 0.06)][rng.integers(4)]) * rng.uniform(0.8, 1.15)
        k = 1 + 0.16 * gnoise(x / 0.018 + cx * 3, y / 0.018, 8) + 0.10 * gnoise(x / 0.005, y / 0.005, 9)
        cc = t.c[sel]
        mort = smooth(0.1, 0.5, gnoise(x / 0.05 + cy * 13, y / 0.04, 10))[..., None] * (0.8 if rng.random() < 0.5 else 0.15)
        cc[m] = ((col[None, None] * k[..., None]) * (1 - mort) + rgb(0.34, 0.315, 0.27) * mort)[m]
        t.c[sel] = cc
        rr = t.r[sel]
        rr[m] = 0.88
        t.r[sel] = rr
    for _ in range(26):                                                                     # crockery and glass
        cx, cy = rng.uniform(0, TILE, 2)
        stone(t, cx, cy, float(rng.uniform(0.008, 0.024)), rgb(0.55, 0.56, 0.55) if rng.random() < 0.7 else rgb(0.02, 0.05, 0.03), 0.16,
              at(cx, cy) + 0.004, 0.0, tone=0.04, bury=0.45)
    film = 0.38 + 0.50 * smooth(-0.35, 0.35, t.noise(9, seed=11, octaves=4)) + 0.25 * smooth(0.0, 0.5, t.noise(75, seed=12, octaves=2))
    k = np.clip(film, 0, 0.93)[..., None]                   # everything in it wears the same dirt
    t.c = t.c * (1 - k) + rgb(0.068, 0.050, 0.034)[None, None] * tone[..., None] * k
    t.r = np.clip(t.r * (1 - 0.7 * k[..., 0]) + 0.92 * 0.7 * k[..., 0], 0, 1)
    return t, t.finish(1.0, (0.030, 0.021, 0.013), 0.6, 0.05, 0.010)


def grit(n):
    """The grain of stone and soil at a hand's breadth: 0.8 m tile, neutral. Colour channels hold a tone round 0.5."""
    t = Tile(n, 0.8, 15)
    f1, i1 = t.facets(38, 38, 21, 1.0)
    f2, i2 = t.facets(120, 120, 31, 1.0)
    t.h = 0.0014 * f1 + 0.00055 * f2 + 0.0008 * t.noise(26, seed=1, octaves=4) + 0.00025 * t.noise(240, seed=2)
    dx, dy, ids = cells(t.u * 55, t.v * 55, 81, 55, 55)
    for k in range(9):
        s, rad = h32(ids[k][0], ids[k][1], 85), 0.10 + 0.30 * h32(ids[k][0], ids[k][1], 86)
        t.h -= 0.0013 * np.where(s > 0.7, np.clip(1 - (dx[k] ** 2 + dy[k] ** 2) / rad ** 2, 0, 1), 0)
    tone = 1.0 + 0.30 * (i1 - 0.5) + 0.35 * (i2 - 0.5) + 0.30 * t.noise(60, seed=3, octaves=3) + 0.2 * t.noise(300, seed=4)
    t.c = np.repeat((0.214 * tone)[..., None], 3, -1)       # 0.214 linear is 0.5 in the file
    t.r = 0.5 + 0.25 * t.noise(70, seed=5, octaves=2) + 0.2 * (i2 - 0.5)
    return t, t.finish(1.0, (0.05, 0.05, 0.05), 0.35, 0.012, 0.0011)


MAKE = {"Limestone": limestone, "Clay": clay, "Gravel": gravel, "Made": made, "Grit": grit}


def save(path, a, srgb):
    """An 8-bit RGBA picture with exactly these values; a's first row is the top."""
    try:
        import bpy
    except ImportError:
        bpy = None
    a = np.clip(a, 0, 1).astype(np.float32)
    if bpy is None or os.environ.get("TD_HOLE_PIL"):
        from PIL import Image
        Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(path)
        return
    n = a.shape[0]
    img = bpy.data.images.new("TMP_out", n, n, alpha=True, float_buffer=False)
    img.alpha_mode = "CHANNEL_PACKED"
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    img.pixels.foreach_set(a[::-1].ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [a for a in args[:1] if a in MAKE] or list(MAKE)
    n = int(args[1]) if len(args) > 1 else 2048
    out = args[2] if len(args) > 2 else os.path.join(os.path.dirname(HERE), "export", "hole", "textures")
    os.makedirs(out, exist_ok=True)
    rep = {}
    for name in names:
        t0 = time.time()
        # the limestone is on every wall underground and he crawls and hangs an arm's length from it: a millimetre a texel (five minutes)
        _, (bch, nra, info) = MAKE[name]({"Grit": n // 2, "Limestone": n * 2}.get(name, n))
        save(os.path.join(out, "T_Hole_%s_BCH.png" % name), bch, True)
        save(os.path.join(out, "T_Hole_%s_NRA.png" % name), nra, False)
        info["s"] = round(time.time() - t0, 1)
        rep[name] = info
        print("[hole tex]", name, info, flush=True)
    print("@@JSON@@" + json.dumps(rep), flush=True)


if __name__ == "__main__":
    main()
