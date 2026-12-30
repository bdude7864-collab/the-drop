# ==========================================================================
#  THE DROP  -  textures for the broken ground round the hole, painted with numpy (Blender 5.3's Python)
#  blender -b --factory-startup -P blender/td_rim_textures.py   ->  export/rim/T_Rim_*.png
#
#  (T_Rim_Section, what a break in the ground shows, has a script of its own: td_rim_section.py)
#  T_Rim_Soil      2048, a 2.5 m tile: dug and washed soil with stones and bits of brick
#  T_Rim_Stone     1024, a 1.2 m tile: crushed limestone sub-base
#  T_Rim_Flag      2048, a 1.6 m tile: trodden concrete, laid flat (paving, paths, kerbs): the walls' T_HC_Concrete has rain
#                  streaks, which look like boards on the ground
#  T_Rim_Grass     2048, a 2.5 m tile: thin winter grass, half of it straw, moss between
#  each as _BC (sRGB), _N (DirectX green) and _ORM (occlusion, roughness, metallic 0)
# ==========================================================================
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "rim")
F = np.float32
DIV = int(os.environ.get("TD_RIM_TEX_DIV", "1"))                  # 2 or 4: small ones, for a quick look


def png(path, a):
    a = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    h, w, _ = a.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 5)) + chunk(b"IEND", b""))


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(F)
    return (x + 0.5) / w, (y + 0.5) / h


def rnd(i, j, s):
    v = np.sin(i * F(12.9898) + j * F(78.233) + F(s * 37.719)) * F(43758.547)
    return v - np.floor(v)


def vnoise(u, v, nx, ny, s):
    """Tiling value noise with nx by ny cells, 0..1."""
    x, y = u * nx, v * ny
    i, j = np.floor(x), np.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    i0, j0, i1, j1 = i % nx, j % ny, (i + 1) % nx, (j + 1) % ny
    a, b, c, d = rnd(i0, j0, s), rnd(i1, j0, s), rnd(i0, j1, s), rnd(i1, j1, s)
    t = a + (b - a) * fx
    return t + (c + (d - c) * fx - t) * fy


def fbm(u, v, nx, ny, s, o=4, g=0.5):
    t, a, n = 0, 1.0, 0
    for k in range(o):
        t = t + a * vnoise(u, v, nx * 2 ** k, ny * 2 ** k, s + k * 7)
        n += a
        a *= g
    return t / n


def cells(u, v, nx, ny, s, jit=0.9):
    """Tiling Voronoi: distance to the nearest and second nearest point (in cells), a random number per cell, and the
    vector to the nearest point."""
    x, y = u * nx, v * ny
    i, j = np.floor(x), np.floor(y)
    f1 = np.full(x.shape, 9.0, F)
    f2, vx, vy, idn = f1.copy(), f1.copy(), f1.copy(), np.zeros(x.shape, F)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a, b = i + di, j + dj
            am, bm = a % nx, b % ny
            px, py = a + 0.5 + (rnd(am, bm, s) - 0.5) * jit - x, b + 0.5 + (rnd(am, bm, s + 1) - 0.5) * jit - y
            d = np.hypot(px, py)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            idn, vx, vy = np.where(near, rnd(am, bm, s + 2), idn), np.where(near, px, vx), np.where(near, py, vy)
            f1 = np.where(near, d, f1)
    return f1, f2, idn, vx, vy


def pebble(u, v, nx, ny, s, size, keep):
    """Scattered broken stones: angular outlines, no two alike. Returns the mask, the height 0..1 and a random number per stone."""
    f1, f2, r, vx, vy = cells(u, v, nx, ny, s, 0.7)
    a = np.arctan2(vy, vx) + r * 43.0
    k = (r * 9.1) % 1.0
    sx = 0.62 + 0.38 * ((r * 31.7) % 1.0)
    d = np.hypot(f1 * np.cos(a), f1 * np.sin(a) / sx)                    # squashed along a random direction
    n = 5.0 + np.floor(3.0 * ((r * 17.3) % 1.0))
    seg = 2 * np.pi / n
    b = np.abs(((a + 0.9 * np.sin(a * 2 + r * 60)) % seg) - seg / 2)
    d = d * np.cos(b) / np.cos(seg / 2)                                   # a polygon, its sides uneven
    rad = size * (0.45 + 0.55 * k)
    m = step(rad, rad * 0.86, d) * (r > keep)
    return m, m * (0.55 + 0.45 * np.clip(1 - d / rad, 0, 1) ** 0.5), (r * 23.7) % 1.0


def normal(h, px_m):
    """Tangent-space normal (DirectX: green down) of a height map in metres."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * px_m * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * px_m * 0.5
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)                   # rows run down the image: green follows them
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def write(name, col, h, rough, px_m, ao_r=5, ao_k=60.0):
    blur = h
    for ax in (0, 1):
        k = sum(np.roll(blur, d, ax) for d in range(-ao_r, ao_r + 1)) / (2 * ao_r + 1)
        blur = k
    ao = np.clip(1.0 - np.maximum(blur - h, 0) * ao_k, 0.25, 1.0)
    png(os.path.join(OUT, name + "_BC.png"), srgb(col * (0.55 + 0.45 * ao[..., None])))
    png(os.path.join(OUT, name + "_N.png"), normal(h, px_m))
    png(os.path.join(OUT, name + "_ORM.png"), np.stack([ao, np.clip(rough, 0, 1), np.zeros_like(ao)], -1))
    print("[rim tex]", name, col.shape, "mean", [round(float(q), 3) for q in col.mean((0, 1))])


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 and (np.ndim(a) == 3 or np.ndim(b) in (1, 3)) else t
    return np.asarray(a, F) * (1 - t) + np.asarray(b, F) * t


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def stones(u, v, nx, ny, s, lo, hi, dark):
    """Crushed stone packed in its own fines: small stuff first, then larger angular pieces over it. Colour, height, mask."""
    f1, f2, r, _, _ = cells(u + (vnoise(u, v, nx * 3, ny * 3, s + 5) - 0.5) * 0.5 / nx, v + (vnoise(u, v, nx * 3, ny * 3, s + 6) - 0.5) * 0.5 / ny, nx * 2, ny * 2, s)
    m = step(0.04, 0.22, f2 - f1)
    fine = vnoise(u, v, nx * 7, ny * 7, s + 9)
    tone = (lo + (hi - lo) * 0.55 * ((r * 7.13) % 1.0)) * (0.55 + 0.6 * fine)
    c = np.stack([tone * 1.05, tone, tone * 0.90], -1)
    h = 0.30 * m
    c = mix(np.broadcast_to(np.array(dark, F), c.shape), c, m * 0.8)
    for k, (den, size, keep) in enumerate(((1.35, 0.52, 0.30), (0.8, 0.54, 0.42), (0.55, 0.50, 0.55))):
        w = 0.35 / (nx * den)
        mm, hh, t = pebble(u + (fine - 0.5) * w * 0.25, v, max(2, int(nx * den)), max(2, int(ny * den)), s + 11 * (k + 1), size, keep)
        tone = (lo + (hi - lo) * ((t * 5.7) % 1.0)) * (0.80 + 0.40 * vnoise(u, v, nx * 4, ny * 4, s + 3))
        warm = (t * 3.77) % 1.0
        shade = 0.72 + 0.42 * hh
        cs = np.stack([tone * (1 + 0.10 * warm), tone * (1 + 0.02 * warm), tone * (1 - 0.14 * warm)], -1) * shade[..., None]
        c = mix(c, c * 0.45, step(0.0, 0.5, np.roll(mm, 2, 0) - mm) * 0.8)          # the shadow each one drops on what is under it
        c, h, m = mix(c, cs, mm), h * (1 - mm) + (0.35 + 0.55 * hh) * mm, np.maximum(m, mm)
    return c, h, m


def soil(u, v, sx, sy, s, clay=None):
    """Made ground: dark soil in clods, broken stones half buried in it, a little brick. sx, sy: metres the tile spans."""
    n1, n2 = fbm(u, v, int(4 * sx), int(4 * sy), s, 5), fbm(u, v, int(22 * sx), int(22 * sy), s + 1, 4, 0.6)
    n3 = fbm(u, v, int(80 * sx), int(80 * sy), s + 2, 3, 0.7)
    c = mix(np.array((0.040, 0.029, 0.020), F), np.array((0.118, 0.086, 0.057), F), step(0.25, 0.75, 0.4 * n1 + 0.35 * n2 + 0.25 * n3))
    if clay is not None:
        c = mix(c, mix(np.array((0.125, 0.086, 0.047), F), np.array((0.225, 0.165, 0.097), F), step(0.3, 0.7, 0.5 * n2 + 0.5 * n3)), clay)
    h = 0.018 * n1 + 0.013 * n2 + 0.005 * n3
    for k, den in enumerate((8, 17, 34)):                                            # clods
        f1, f2, r, _, _ = cells(u + (n2 - .5) * .35 / (den * sx), v + (n3 - .5) * .35 / (den * sy), int(den * sx), int(den * sy), s + 20 + 3 * k)
        clod = step(0.02, 0.30, f2 - f1) * (0.4 + 0.6 * r) * (r > 0.3)
        h = h + clod * 0.11 / den
        c = c * (0.80 + 0.30 * step(0.0, 0.16, f2 - f1) * (0.6 + 0.6 * r))[..., None]
    for k, (den, size, keep) in enumerate(((7, 0.42, 0.86), (15, 0.40, 0.84), (33, 0.42, 0.80), (70, 0.44, 0.76))):
        m, hh, t = pebble(u + 0.004 * n2, v + 0.004 * n3, int(den * sx), int(den * sy), s + 30 + 7 * k, size, keep)
        brick = t > 0.88
        tone = 0.075 + 0.15 * ((t * 57.3) % 1.0)
        cs = np.where(brick[..., None], np.array((0.165, 0.066, 0.040), F), np.stack([tone * 1.08, tone, tone * 0.84], -1))
        cs = cs * (0.62 + 0.55 * hh * (0.6 + 0.8 * n3))[..., None]
        bury = m * step(0.25, 0.62, n2 + 0.35 * hh)                                   # soil lies over part of each
        c = mix(c, c * 0.55, step(0.0, 0.5, np.roll(m, 2, 0) - m) * 0.7)
        c, h = mix(c, cs, bury * 0.95), h + bury * hh * 0.26 / den
    return c, h


def grass():
    N, M = 2048 // DIV, 2.5
    rng = np.random.default_rng(7)
    u, v = grid(N, N)
    n = fbm(u, v, 60, 60, 300, 4, 0.6)
    c = mix(np.array((0.036, 0.027, 0.018), F), np.array((0.095, 0.070, 0.045), F), n)
    h = 0.012 * fbm(u, v, 12, 12, 301, 4) + 0.004 * n
    moss = step(0.50, 0.68, fbm(u, v, 9, 9, 41, 4))
    c = mix(c, np.array((0.052, 0.070, 0.018), F) * (0.6 + 0.9 * vnoise(u, v, 420, 420, 42)[..., None]), moss * 0.8)
    h = h + 0.004 * moss * vnoise(u, v, 420, 420, 42)
    thick = fbm(u, v, 7, 7, 43, 4)
    px = N / M
    img, hh = c.copy(), h.copy()
    cols = np.array([(0.080, 0.098, 0.034), (0.108, 0.122, 0.044), (0.055, 0.072, 0.026), (0.235, 0.195, 0.105), (0.295, 0.245, 0.140), (0.145, 0.105, 0.060)], F)
    for layer in range(5):
        n = 60000
        x, y = rng.random(n) * N, rng.random(n) * N
        dens = thick[y.astype(int), x.astype(int)]
        ok = rng.random(n) < np.clip((dens - 0.24) * 2.6, 0.12, 1)
        x, y = x[ok], y[ok]
        n = len(x)
        a, L = rng.random(n) * 2 * np.pi, (0.016 + 0.034 * rng.random(n)) * px
        bend = rng.normal(0, 0.7, n)
        kind = rng.choice(6, n, p=(.23, .18, .16, .18, .10, .15))
        tone = 0.65 + 0.6 * rng.random(n)
        t = np.linspace(0, 1, 42)[None, :]
        ang = a[:, None] + bend[:, None] * t
        X, Y = x[:, None] + np.cos(ang) * L[:, None] * t, y[:, None] + np.sin(ang) * L[:, None] * t
        Hz = 0.004 + 0.0022 * layer + (0.011 * rng.random(n))[:, None] * np.sin(np.pi * np.clip(t * 0.9 + 0.1, 0, 1))
        C = cols[kind][:, None, :] * tone[:, None, None] * (0.55 + 0.6 * t[..., None])
        for ox, oy, k in ((0, 0, 1.0), (1, 0, 0.93), (0, 1, 0.84)):
            wide = (t < 0.8) if ox or oy else np.ones_like(t, bool)
            wide = np.broadcast_to(wide, X.shape).ravel()
            xi, yi = (X.ravel()[wide] + ox).astype(int) % N, (Y.ravel()[wide] + oy).astype(int) % N
            z = Hz.ravel()[wide]
            up = z >= hh[yi, xi] - 0.002
            img[yi[up], xi[up]] = C.reshape(-1, 3)[wide][up] * k
            hh[yi[up], xi[up]] = z[up]
    big = 0.80 + 0.4 * fbm(u, v, 4, 4, 44, 3)
    write("T_Rim_Grass", img * big[..., None], hh * 1.0, np.full((N, N), 0.88, F), px, 4, 70.0)


def flag():
    """Concrete that has been walked on for fifty years: the skin gone in places down to the gravel, pits, faint stains."""
    N, M = 2048 // DIV, 1.6
    u, v = grid(N, N)
    q = lambda per_m: int(per_m * M)
    broad, mid = fbm(u, v, 3, 3, 401, 4), fbm(u, v, q(14), q(14), 402, 4, 0.6)
    sand = fbm(u, v, q(420), q(420), 403, 2, 0.7)
    tone = 0.205 * (0.86 + 0.16 * broad + 0.14 * mid) * (0.80 + 0.40 * sand)
    c = np.stack([tone * 1.02, tone * 0.985, tone * 0.915], -1)
    h = 0.0012 * mid + 0.0005 * sand
    worn = step(0.42, 0.66, 0.55 * mid + 0.45 * fbm(u, v, 5, 5, 404, 3))
    for k, (den, size, keep) in enumerate(((58, 0.40, 0.70), (105, 0.42, 0.52), (190, 0.44, 0.45))):
        m, hh, t = pebble(u, v, q(den), q(den), 410 + 7 * k, size, keep)
        g = 0.10 + 0.21 * ((t * 57.3) % 1.0)
        warm = (t * 3.7) % 1.0
        cs = np.stack([g * (1.0 + 0.14 * warm), g, g * (1.0 - 0.16 * warm)], -1)
        show = m * (0.12 + 0.75 * worn)
        c, h = mix(c, cs, show * 0.8), h + show * hh * 0.09 / den
    m, hh, t = pebble(u, v, q(120), q(120), 440, 0.30, 0.955)                     # pits where a stone or an air bubble was
    c, h = mix(c, c * 0.42, m * 0.85), h - 0.0016 * m
    dirt = step(0.50, 0.80, fbm(u, v, 7, 7, 441, 4)) * 0.22
    c = mix(c, np.array((0.085, 0.078, 0.064), F) * (0.8 + 0.4 * sand[..., None]), dirt)
    write("T_Rim_Flag", c, h, 0.92 - 0.06 * sand - 0.05 * (1 - worn), N / M, 3, 220.0)


def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not only or "flag" in only:
        flag()
    if only:
        return
    u, v = grid(2048 // DIV, 2048 // DIV)
    c, h = soil(u, v, 2.5, 2.5, 200)
    write("T_Rim_Soil", c, h, 0.93 - 0.08 * fbm(u, v, 30, 30, 9, 3), 2048 / DIV / 2.5)
    u, v = grid(1024 // DIV, 1024 // DIV)
    c, h, m = stones(u, v, 36, 36, 51, 0.13, 0.32, (0.08, 0.065, 0.049))
    write("T_Rim_Stone", c, 0.024 * h + 0.003 * fbm(u, v, 90, 90, 52, 3), np.full(u.shape, 0.92, F), 1024 / DIV / 1.2)
    grass()
    print("@@JSON@@{}")


if __name__ == "__main__":
    main()
