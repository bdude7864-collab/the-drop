# ==========================================================================
#  THE DROP  -  three small tiling textures for the fire service's materials (Blender 5.3; only numpy is used)
#  The baked sets carry the wear; at 30 cm the eye wants more than they can hold, so the game's material (unreal/Python/
#  td_ue_fire_engine.py) lays these over them on the meshes' second UV channel, which runs in metres:
#    T_Fire_Tread.png    diamond plate, 0.22 m a tile: raised lozenges, turned by turns (B: height, for wear and dirt)
#    T_Fire_Detail.png   0.25 m a tile: hairline scratches and pin pricks (B: smears of roughness, A: the hairlines)
#    T_Fire_Drops.png    0.20 m a tile: rain standing in beads and short runs (B: a drop is here, A: how wet it must be first)
#  Red and green are the normal's x and y (OpenGL, +Y up), so one texture does the work of two.
#
#  And T_Fire_Tape.png (colour, 2048 x 128): one repeat, 1.20 m by 75 mm, of the yellow tape, FIRE SERVICE DO NOT CROSS.
#
#      blender -b --factory-startup -P blender/td_fire_tiles.py       writes export/fire/T_Fire_{Tread,Detail,Drops}.png
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
from td_fire_lib import bpy, np  # noqa: E402

N = 1024
OUT = os.path.join(L.ROOT, "export", "fire")
rng = np.random.default_rng(7)


def slopes(h, metres, k=1.0):
    """The normal's x and y from a tiling height field in metres (rows run upwards)."""
    px = metres / N
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px) * k
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px) * k
    z = 1.0 / np.sqrt(1.0 + gx * gx + gy * gy)
    return -gx * z, -gy * z


def cloud(beta, lo=1):
    """Tiling noise with a 1/f^beta spectrum, 0..1."""
    f = np.fft.fft2(rng.standard_normal((N, N)))
    fx = np.fft.fftfreq(N) * N
    r = np.hypot(fx[None, :], fx[:, None])
    r[0, 0] = 1.0
    f *= np.where(r < lo, 0.0, r ** (-beta))
    a = np.real(np.fft.ifft2(f))
    a = (a - a.mean()) / a.std()
    return np.clip(a * 0.18 + 0.5, 0, 1)


def pack(name, x, y, b, a):
    d = np.stack([x * 0.5 + 0.5, y * 0.5 + 0.5, b, a], -1).astype(np.float32)
    img = bpy.data.images.new(name, N, N, alpha=True, float_buffer=False)
    img.alpha_mode = 'CHANNEL_PACKED'
    img.colorspace_settings.name = 'Non-Color'
    img.filepath_raw = os.path.join(OUT, name + ".png")
    img.file_format = 'PNG'
    img.pixels.foreach_set(np.clip(d, 0, 1).ravel())
    img.save()
    return img.filepath_raw


def tread():
    size, cells = 0.22, 8
    p = size / cells
    c = (np.arange(N) + 0.5) / N * size
    X, Y = np.meshgrid(c, c)
    i, j = np.floor(X / p).astype(int), np.floor(Y / p).astype(int)
    u, v = X - (i + 0.5) * p, Y - (j + 0.5) * p
    s = np.where((i + j) % 2 == 0, 1.0, -1.0) * math.sqrt(0.5)
    along, across = u * math.sqrt(0.5) + v * s, -u * s + v * math.sqrt(0.5)
    half = 0.0040 * np.clip(1.0 - (np.abs(along) / 0.0150) ** 2.2, 0, 1)
    e = np.clip((half - np.abs(across)) / 0.0016, 0, 1)
    h = 0.00135 * (e * e * (3 - 2 * e))
    rough = cloud(1.2, 6)
    x, y = slopes(h + rough * 0.00004, size)
    return pack("T_Fire_Tread", x, y, h / 0.00135, np.ones_like(h))


def detail():
    size = 0.25
    h, mask = np.zeros((N, N)), np.zeros((N, N))
    for _ in range(420):                                         # hairlines, most of them along the wipe of a brush
        a = rng.normal(0.35, 0.5) if rng.random() < 0.7 else rng.uniform(0, math.pi)
        ln = rng.uniform(20, 330) * (0.5 if rng.random() < 0.6 else 1.0)
        x0, y0 = rng.uniform(0, N, 2)
        bend = rng.normal(0, 0.0012)
        t = np.arange(0, ln, 0.6)
        xs = x0 + np.cos(a + bend * t) * t
        ys = y0 + np.sin(a + bend * t) * t
        d = rng.uniform(0.25, 1.0) * np.sin(np.pi * np.clip(t / ln, 0, 1)) ** 0.35
        ix, iy = np.floor(xs).astype(int) % N, np.floor(ys).astype(int) % N
        np.maximum.at(mask, (iy, ix), d)
    for _ in range(1500):
        ix, iy = rng.integers(0, N, 2)
        mask[iy, ix] = max(mask[iy, ix], rng.uniform(0.3, 1.0))
    soft = (mask * 2 + np.roll(mask, 1, 0) + np.roll(mask, -1, 0) + np.roll(mask, 1, 1) + np.roll(mask, -1, 1)) / 3.0
    h = -np.clip(soft, 0, 1) * 0.000045 + cloud(1.0, 24) * 0.000030
    x, y = slopes(h, size)
    sm = cloud(1.9, 2) * 0.6 + cloud(1.2, 8) * 0.4
    return pack("T_Fire_Detail", x, y, np.clip((sm - 0.5) * 1.6 + 0.5, 0, 1), np.clip(soft, 0, 1))


def drops():
    size = 0.20
    mm = N / (size * 1000.0)                                    # pixels per millimetre
    nx, ny, b, a = np.zeros((N, N)), np.zeros((N, N)), np.zeros((N, N)), np.ones((N, N))
    taken = np.zeros((N, N))
    def bead(cx, cy, r, thr, tall=1.0):
        R = int(math.ceil(r * max(tall, 1.0))) + 2
        g = np.arange(-R, R + 1)
        ox, oy = np.meshgrid(g, g)
        wob = 1.0 + 0.10 * np.sin(3 * np.arctan2(oy, ox) + cx) + 0.06 * np.sin(5 * np.arctan2(oy, ox) + cy)
        q = np.where(oy > 0, oy / tall, oy * 1.05)              # drawn out upwards: it has begun to run
        d = np.hypot(ox, q) / (r * wob)
        ix, iy = (int(cx) + ox) % N, (int(cy) + oy) % N
        inside = d < 1.0
        if taken[iy, ix][inside].any():
            return False
        k = np.clip(d, 0, 1) ** 1.35 * 0.72
        dd = np.maximum(np.hypot(ox, q), 1e-3)
        nx[iy, ix] = np.where(inside, ox / dd * k, nx[iy, ix])
        ny[iy, ix] = np.where(inside, q / dd * k / (tall if tall > 1 else 1.0), ny[iy, ix])
        b[iy, ix] = np.where(inside, np.clip((1.0 - d) * r * 0.8, 0, 1), b[iy, ix])
        a[iy, ix] = np.where(inside, thr, a[iy, ix])
        taken[iy, ix] = np.where(d < 1.12, 1.0, taken[iy, ix])
        return True
    for _ in range(26):                                          # runs: a fat drop at the foot and the beads it left behind it
        cx, cy = rng.uniform(0, N, 2)
        thr = rng.uniform(0.35, 0.95)
        bead(cx, cy, rng.uniform(1.7, 2.5) * mm, thr, 1.7)
        y = cy
        for _ in range(rng.integers(3, 9)):
            y += rng.uniform(3.0, 7.0) * mm
            cx += rng.normal(0, 0.35) * mm
            bead(cx, y, rng.uniform(0.45, 1.0) * mm, thr, rng.uniform(1.0, 1.7))
    for lo, hi, n in ((1.3, 2.3, 170), (0.7, 1.3, 900), (0.35, 0.7, 2600)):
        for _ in range(n):
            bead(*rng.uniform(0, N, 2), rng.uniform(lo, hi) * mm, rng.uniform(0.08, 0.95), rng.uniform(1.0, 1.25))
    return pack("T_Fire_Drops", nx, ny, b, a)


def tape():
    """The tape's print, drawn four times over and averaged so its edges are soft: black on yellow, slightly thin in places."""
    w, h, ss = 2048, 128, 4
    K = L.Kit()
    K.text("t", "FIRE SERVICE  DO NOT CROSS", 0.042, edge=False, z=0.0, res=4, space=1.10, fit=1.10)
    cov = np.zeros((h * ss, w * ss), dtype=bool)
    V = np.array([(p[0] / 1.20 + 0.5, p[1] / 0.075 + 0.5) for p in K.v]) * (w * ss, h * ss)
    for f in K.f:
        for k in range(1, len(f) - 1):
            a, b, c = V[f[0]], V[f[k]], V[f[k + 1]]
            x0, x1 = int(max(0, min(a[0], b[0], c[0]))), int(min(w * ss - 1, max(a[0], b[0], c[0]) + 1))
            y0, y1 = int(max(0, min(a[1], b[1], c[1]))), int(min(h * ss - 1, max(a[1], b[1], c[1]) + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            e = lambda p, q: (q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])
            e0, e1, e2 = e(a, b), e(b, c), e(c, a)
            cov[y0:y1 + 1, x0:x1 + 1] |= ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
    ink = cov.reshape(h, ss, w, ss).mean((1, 3))
    nz = np.kron(rng.random((h // 8, w // 8)), np.ones((8, 8)))
    fine = rng.random((h, w))
    ink = ink * np.clip(1.02 - 0.10 * nz - 0.10 * (fine > 0.93), 0, 1)
    yel, blk = np.array([0.93, 0.73, 0.03]), np.array([0.055, 0.052, 0.050])        # as sRGB
    base = yel[None, None, :] * (0.97 + 0.05 * nz[..., None] - 0.02 * fine[..., None])
    d = np.ones((h, w, 4), dtype=np.float32)
    d[..., :3] = np.clip(base * (1 - ink[..., None]) + blk * ink[..., None], 0, 1)
    img = bpy.data.images.new("T_Fire_Tape", w, h, alpha=False, float_buffer=False)
    img.filepath_raw = os.path.join(OUT, "T_Fire_Tape.png")
    img.file_format = 'PNG'
    img.pixels.foreach_set(d.ravel())
    img.save()
    return img.filepath_raw


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("@@JSON@@" + json.dumps({"written": [tread(), detail(), drops(), tape()]}))
