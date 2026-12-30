"""THE DROP - one tiling grunge texture for the roofs and yards: four kinds of unevenness in its four channels.

  blender -b --factory-startup -P blender/td_roof_textures.py   ->  export/roofs/T_Roof_Grunge.png (1024 x 1024, linear)

R granules (mineral felt, chippings), G soft clouds (stains), B runs down a wall (V is up), A clumps (moss, lichen, flaking
paint). Everything is made in the frequency domain or on a wrapped grid, so it tiles without a seam.
"""
import os
import struct
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("TD_GRUNGE_OUT") or os.path.join(ROOT, "export", "roofs", "T_Roof_Grunge.png")
N = 1024


def spectrum(rng, falloff, lo, hi, ax=1.0, ay=1.0):
    """Tiling noise: random phases, amplitude 1 / f^falloff between lo and hi cycles a tile; ax, ay stretch it."""
    fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")
    f = np.hypot(fx * ax, fy * ay)
    amp = np.where((f >= lo) & (f <= hi), 1.0 / np.maximum(f, 1e-6) ** falloff, 0.0)
    img = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((N, N)))).real
    return img


def even(a, lo=0.0, hi=1.0):
    """Histogram-flattened to lo..hi, so that a threshold in the material covers a known share."""
    r = np.empty(a.size)
    r[np.argsort(a, axis=None)] = np.linspace(lo, hi, a.size)
    return r.reshape(a.shape)


def cells(rng, n):
    """Distance to the nearest of n x n jittered points, wrapped; and which point it is."""
    g = np.arange(N) / N * n
    y, x = np.meshgrid(g, g, indexing="ij")
    jx, jy, jr = rng.random((n, n)), rng.random((n, n)), rng.random((n, n))
    best, own = np.full((N, N), 9.0), np.zeros((N, N))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cy, cx = np.floor(y).astype(int) + dy, np.floor(x).astype(int) + dx
            d = np.hypot(cx + jx[cy % n, cx % n] - x, cy + jy[cy % n, cx % n] - y)
            m = d < best
            best[m], own[m] = d[m], jr[cy % n, cx % n][m]
    return best, own


def png(path, a):
    a = np.ascontiguousarray(np.clip(np.round(a * 255.0), 0, 255).astype(np.uint8))
    raw = b"".join(b"\x00" + a[i].tobytes() for i in range(a.shape[0]))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    rng = np.random.default_rng(1893)
    d, own = cells(rng, 190)
    grain = even(0.55 * own + 0.45 * even(spectrum(rng, 0.3, 90, 500)) - 0.35 * d)
    cloud = even(spectrum(rng, 1.55, 2, 90))
    runs = even(spectrum(rng, 0.85, 6, 420, ax=1.0, ay=14.0))
    d1, o1 = cells(rng, 26)
    d2, o2 = cells(rng, 71)
    clump = np.maximum(np.clip(1.0 - d1 / (0.25 + 0.55 * o1), 0, 1) * 0.9, np.clip(1.0 - d2 / (0.2 + 0.55 * o2), 0, 1) * 0.75)
    clump = even(clump * (0.45 + 0.9 * even(spectrum(rng, 1.4, 3, 40))) + 0.18 * even(spectrum(rng, 0.8, 30, 300)))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    png(OUT, np.dstack([grain, cloud, runs, clump]))
    print("@@JSON@@{\"grunge\": %d}" % os.path.getsize(OUT))


main()
