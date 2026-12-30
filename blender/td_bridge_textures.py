# ==========================================================================
#  THE DROP  -  mission 1.1, the Graybridge bridge: its tiling textures, drawn with numpy (no downloads, no scans).
#
#      blender -b --factory-startup -P blender/td_bridge_textures.py -- [size]        (2048 by default; runs anywhere)
#
#  export/bridge/  (every map tiles; one tile is TILE_M metres on the steel)
#    T_GB_Paint_BC / _N / _ORM    many coats of grey-green bridge paint: chalked, brush-marked, blistered, chipped
#    T_GB_Rust_BC / _N / _ORM     what is under it once it has gone: rust in scales, pits, leftovers of red lead
#    T_GB_Flake                   where the paint lets go: R, G the slope of the field, B the field itself, spread
#                                 evenly from 0 to 1, so "B < amount" takes off exactly that share of the paint
#    T_GB_Masks                   R streaks (run with V), G blotches, B broad patches, for dirt, weeping and damp
#    T_GB_Water_N                 ripples for the river (its own scale)
#  (T_GB_Marks, the chalk and stencil atlas, is drawn by blender/td_bridge_marks.py.)
#  Normal maps have DirectX green (Unreal's). Prints @@JSON@@{...}.
# ==========================================================================
import json
import math
import os
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("TD_GB_OUT") or os.path.normpath(os.path.join(HERE, "..", "export", "bridge"))
TILE_M = 1.2
rng = np.random.default_rng


def png(path, a):
    """a: HxWxC floats 0..1 -> 8-bit PNG."""
    a = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    raw = np.zeros((h, w * c + 1), np.uint8)
    raw[:, 1:] = a.reshape(h, w * c)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw.tobytes(), 4)) + chunk(b"IEND", b""))


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-9), 1 / 2.4) - 0.055)


def fbm(n, lo, hi, beta, seed, ax=1.0, ay=1.0):
    """Tiling noise with frequencies lo..hi cycles a tile, amplitude f^-beta; ax, ay > 1 stretch it along x or y. -> mean 0, std 1"""
    fx = np.fft.fftfreq(n, 1.0 / n)[None, :] * ax
    fy = np.fft.fftfreq(n, 1.0 / n)[:, None] * ay
    f = np.sqrt(fx * fx + fy * fy)
    amp = np.where((f >= lo) & (f <= hi), np.power(np.maximum(f, 1e-6), -beta), 0.0)
    ph = rng(seed).uniform(0, 2 * np.pi, (n, n))
    a = np.fft.ifft2(amp * np.exp(1j * ph)).real
    a -= a.mean()
    return (a / (a.std() + 1e-12)).astype(np.float32)


def waves(n, lo, hi, beta, seed, deg, narrow):
    """Tiling waves that run mostly one way (deg), in a band of frequencies; narrow: how strictly they keep to it."""
    f = np.fft.fftfreq(n, 1.0 / n)
    fx, fy = np.meshgrid(f, f)
    r = np.sqrt(fx * fx + fy * fy)
    along = np.abs(fx * math.cos(math.radians(deg)) + fy * math.sin(math.radians(deg))) / np.maximum(r, 1e-6)
    amp = np.where((r >= lo) & (r <= hi), np.maximum(r, 1e-6) ** -beta * along ** (2 * narrow), 0.0)
    a = np.fft.ifft2(amp * np.exp(1j * rng(seed).uniform(0, 2 * np.pi, (n, n)))).real
    return (a / a.std()).astype(np.float32)


def equal(a):
    """Spreads the values evenly over 0..1 (their rank)."""
    h, e = np.histogram(a, 4096)
    c = np.cumsum(h).astype(np.float64)
    c /= c[-1]
    return np.interp(a, 0.5 * (e[1:] + e[:-1]), c).astype(np.float32)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def cells(n, g, seed, warp=None):
    """Voronoi on a jittered g x g grid, tiling: (distance to the nearest edge in cells, one random value per cell)."""
    r = rng(seed)
    px, py, pv = r.uniform(0.08, 0.92, (g, g)), r.uniform(0.08, 0.92, (g, g)), r.uniform(0, 1, (g, g))
    c = (np.arange(n, dtype=np.float32) + 0.5) / n * g
    x, y = np.meshgrid(c, c)
    if warp is not None:
        x = x + warp[0] * g
        y = y + warp[1] * g
    ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    d1 = np.full((n, n), 1e9, np.float32)
    d2 = np.full((n, n), 1e9, np.float32)
    val = np.zeros((n, n), np.float32)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            jx, jy = (ix + ox) % g, (iy + oy) % g
            dx = ix + ox + px[jy, jx] - x
            dy = iy + oy + py[jy, jx] - y
            d = np.sqrt(dx * dx + dy * dy).astype(np.float32)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            val = np.where(near, pv[jy, jx], val).astype(np.float32)
            d1 = np.where(near, d, d1)
    return (d2 - d1), val, d1


def normal(h_mm, n, strength=1.0, tile_m=TILE_M):
    """Height in millimetres -> a tangent-space normal map, DirectX green."""
    px = tile_m * 1000.0 / n
    dx = (np.roll(h_mm, -1, 1) - np.roll(h_mm, 1, 1)) / (2 * px) * strength
    dy = (np.roll(h_mm, -1, 0) - np.roll(h_mm, 1, 0)) / (2 * px) * strength       # +row is down in the picture: V runs down in Unreal
    nz = 1.0 / np.sqrt(dx * dx + dy * dy + 1.0)
    return np.stack([0.5 - 0.5 * dx * nz, 0.5 - 0.5 * dy * nz, 0.5 + 0.5 * nz], -1)


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def col(c, like):
    return np.broadcast_to(np.array(c, np.float32), like.shape + (3,))


def main(n):
    os.makedirs(OUT, exist_ok=True)
    warp = (0.010 * fbm(n, 3, 40, 1.1, 1), 0.010 * fbm(n, 3, 40, 1.1, 2))
    warp2 = (0.004 * fbm(n, 8, 120, 1.0, 3), 0.004 * fbm(n, 8, 120, 1.0, 4))
    big = fbm(n, 1, 6, 1.6, 11)
    mid = fbm(n, 5, 40, 1.4, 12)
    fine = fbm(n, 30, 400, 1.1, 13)
    e1, v1, _ = cells(n, 26, 21, warp)          # plates of paint a few centimetres across
    e2, v2, d2 = cells(n, 88, 22, warp2)        # and the small stuff at their edges

    # ---- where the paint lets go
    F = equal(1.0 * big + 0.55 * mid + 0.16 * fine + 1.15 * (v1 - 0.5) * 2 + 0.55 * (v2 - 0.5) * 2)
    k = n / 2048.0
    gx = (np.roll(F, -1, 1) - np.roll(F, 1, 1)) * 0.5 * k * 9.0
    gy = (np.roll(F, -1, 0) - np.roll(F, 1, 0)) * 0.5 * k * 9.0
    png(os.path.join(OUT, "T_GB_Flake.png"), np.stack([0.5 + 0.5 * np.clip(gx, -1, 1), 0.5 + 0.5 * np.clip(gy, -1, 1), F], -1))

    # ---- sound paint: linear albedo
    brush = fbm(n, 14, 420, 0.9, 31, ax=9.0, ay=1.0)      # brushed along U, the length of the member
    peel = fbm(n, 120, 700, 0.6, 32)
    chalk = smooth(-0.6, 1.9, 0.75 * fbm(n, 1, 9, 1.2, 33) + 0.35 * mid + 0.18 * brush)
    patch = smooth(0.02, 0.05, equal(fbm(n, 1, 14, 1.7, 34)) - 0.80)            # touched up later, from another tin
    base = col((0.118, 0.150, 0.128), F) * (1.0 + 0.10 * big + 0.05 * mid + 0.03 * brush)[..., None]
    base = mix(base, col((0.088, 0.128, 0.112), F) * (1.0 + 0.05 * mid)[..., None], patch * 0.85)
    base = mix(base, col((0.225, 0.245, 0.225), F), chalk * 0.55)
    # chips down to the older coat, the red lead and the rust; small, in clusters
    cluster = smooth(0.55, 0.95, equal(fbm(n, 2, 18, 1.3, 35)))
    C = equal(0.9 * (v2 - 0.5) + 0.35 * fine * 0.4 + 0.25 * mid * 0.4)
    lim = 1.0 - (0.004 + 0.055 * cluster)
    chip = smooth(0.0, 0.004, C - lim)
    deep = smooth(0.0, 0.004, C - (1.0 - 0.45 * (1.0 - lim)))
    base = mix(base, col((0.245, 0.262, 0.225), F), chip * (1 - deep) * 0.9)
    base = mix(base, mix(col((0.27, 0.078, 0.036), F), col((0.105, 0.046, 0.022), F), smooth(-0.2, 0.6, fine)), deep)
    halo = np.clip(blur(deep, 5 * k) * 3.0, 0, 1) * (1 - deep)
    base = mix(base, col((0.145, 0.082, 0.045), F), halo * 0.55)
    # hairline cracking of the thickest coats, along the plates' edges
    crack = smooth(0.05, 0.0, e1) * smooth(0.0, 0.9, equal(fbm(n, 1, 10, 1.4, 36)) - 0.25)
    base = base * (1.0 - 0.45 * crack)[..., None]
    grime = smooth(0.2, 2.0, 0.8 * fbm(n, 1, 12, 1.0, 37) + 0.5 * fine)
    base = mix(base, col((0.045, 0.043, 0.036), F), grime * 0.42)
    bl = equal(fbm(n, 2, 12, 1.4, 38))
    blister = smooth(0.42, 0.0, d2) * smooth(0.62, 0.9, bl) * (v2 > 0.35)
    h = 0.055 * brush + 0.035 * peel + 0.10 * big + 0.55 * blister - 0.34 * chip - 0.20 * deep - 0.22 * crack + 0.10 * (v1 - 0.5) * patch
    rough = 0.56 + 0.20 * chalk + 0.05 * brush + 0.12 * deep + 0.05 * grime - 0.06 * patch
    png(os.path.join(OUT, "T_GB_Paint_BC.png"), srgb(base))
    png(os.path.join(OUT, "T_GB_Paint_N.png"), normal(h, n, 1.6))
    png(os.path.join(OUT, "T_GB_Paint_ORM.png"), np.stack([1.0 - 0.5 * chip - 0.4 * crack, np.clip(rough, 0.2, 0.97), np.zeros_like(rough)], -1))

    # ---- rust: thin scales lifting, pits, a little fresh orange where water sits, leftovers of red lead
    e3, v3, d3 = cells(n, 34, 41, (warp[0] * 1.6, warp[1] * 1.6))
    e4, v4, d4 = cells(n, 120, 42, warp2)
    r1, r2, r3 = fbm(n, 1, 14, 1.2, 43), fbm(n, 10, 120, 1.0, 44), fbm(n, 80, 800, 0.7, 45)
    t = np.clip(0.5 + 0.22 * r1 + 0.16 * r2 + 0.10 * r3 + 0.22 * (v3 - 0.5), 0, 1)
    rust = mix(col((0.034, 0.021, 0.016), F), col((0.105, 0.047, 0.023), F), smooth(0.15, 0.6, t))
    rust = mix(rust, col((0.225, 0.092, 0.034), F), smooth(0.58, 0.95, t))
    rust = mix(rust, col((0.27, 0.155, 0.07), F), smooth(1.5, 2.6, r2 + 0.5 * r3) * 0.7)
    lead = smooth(0.0, 0.015, equal(0.8 * (v3 - 0.5) + 0.35 * r1 * 0.4 + 0.3 * r2 * 0.4 + 0.12 * r3) - 0.86)
    rust = mix(rust, col((0.255, 0.070, 0.034), F) * (1.0 + 0.10 * r2)[..., None], lead * 0.85)
    pit = smooth(0.30, 0.05, d4) * (v4 > 0.55)
    h = 0.55 * (v3 - 0.5) * smooth(0.0, 0.12, e3) + 0.22 * r2 + 0.10 * r3 - 0.45 * pit + 0.22 * lead + 0.25 * r1
    rust = rust * (1.0 - 0.45 * pit - 0.40 * smooth(0.06, 0.0, e3))[..., None]
    png(os.path.join(OUT, "T_GB_Rust_BC.png"), srgb(rust))
    png(os.path.join(OUT, "T_GB_Rust_N.png"), normal(h, n, 1.8))
    png(os.path.join(OUT, "T_GB_Rust_ORM.png"), np.stack([1.0 - 0.55 * pit - 0.3 * smooth(0.06, 0.0, e3), np.clip(0.88 + 0.05 * r2 - 0.12 * lead, 0.5, 1.0),
                                                      np.zeros_like(t)], -1))

    # ---- masks: streaks that run with V, blotches, broad patches
    st = equal(0.9 * fbm(n, 6, 260, 0.8, 51, ax=1.0, ay=26.0) + 0.6 * fbm(n, 3, 60, 0.9, 52, ax=1.0, ay=14.0))
    png(os.path.join(OUT, "T_GB_Masks.png"), np.stack([st, equal(fbm(n, 3, 90, 1.25, 53)), equal(fbm(n, 1, 12, 1.5, 54))], -1)[:: max(1, n // 1024), :: max(1, n // 1024)])

    # ---- the river: wind waves with crests, crossing the current at a slant, small ripples riding on them
    m = n // 2
    w = waves(m, 3, 20, 1.5, 61, 25.0, 2.0) + 0.16 * waves(m, 18, 90, 1.0, 62, 50.0, 1.0) + 0.45 * waves(m, 2, 9, 1.2, 63, -35.0, 3.0)
    dx, dy = np.roll(w, -1, 1) - np.roll(w, 1, 1), np.roll(w, -1, 0) - np.roll(w, 1, 0)
    k = 0.26 / np.sqrt((dx * dx + dy * dy).mean() / 2)                       # mean slope each way 0.26: the material scales it down
    nz = 1.0 / np.sqrt((dx * k) ** 2 + (dy * k) ** 2 + 1.0)
    png(os.path.join(OUT, "T_GB_Water_N.png"), np.stack([0.5 - 0.5 * dx * k * nz, 0.5 - 0.5 * dy * k * nz, 0.5 + 0.5 * nz], -1))
    return n


def blur(a, r):
    n = a.shape[0]
    f = np.fft.fftfreq(n)
    g = np.exp(-2 * (np.pi * r) ** 2 * (f[None, :] ** 2 + f[:, None] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * g).real.astype(np.float32)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    size = int(argv[0]) if argv else 2048
    main(size)
    print("@@JSON@@" + json.dumps({"size": size, "out": OUT, "files": sorted(f for f in os.listdir(OUT) if f.startswith("T_GB_"))}))
