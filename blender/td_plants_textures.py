# ==========================================================================
#  THE DROP  -  painted textures for the trees, the leaves and the weeds (Blender 5.3's Python: numpy only)
#    blender -b --factory-startup -P blender/td_plants_textures.py -- [name ...]   ->  export/plants/textures/T_Plant_*.png
#  Every set tiles. BC is sRGB; N is a DirectX normal map (Unreal's); ORM is occlusion, roughness, height.
#    PlaneBark   1.13 m round the bole by 2.26 m up: sheets of bark that flake off in lobed plates, each one's age in its
#                colour (cream where it has just gone, yellow-green, olive, grey-olive, grey-brown), a millimetre of step each
#    BarkFoot    the furrowed, scaly bark of an old foot (also the pollard's fists and old limbs)
#    BirchBark, CherryBark   the estate's other two trees
#    PlaneLeaf   four dead plane leaves in a square atlas, veins, blotches, one still half yellow
# ==========================================================================
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("TD_PLANT_TEX", os.path.join(ROOT, "export", "plants", "textures"))
F = np.float32


def noise(h, w, lam, seed, octaves=4, gain=0.5, stretch=(1.0, 1.0)):
    """Tiling noise, mean 0, deviation 1. lam: longest wavelength in pixels; stretch: (vertical, horizontal) factors on it."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * stretch[0]
    fx = np.fft.rfftfreq(w)[None, :] * stretch[1]
    f = np.sqrt(fy * fy + fx * fx) * lam
    amp = np.zeros(f.shape, F)
    for o in range(octaves):
        c = 2.0 ** o
        amp += (gain ** o) / c * np.exp(-((np.log2(np.maximum(f, 1e-6) / c)) ** 2) / 0.5)
    spec = np.fft.rfft2(rng.standard_normal((h, w), dtype=F)) * amp
    n = np.fft.irfft2(spec, (h, w)).astype(F)
    n -= n.mean()
    return n / max(float(n.std()), 1e-9)


def blur(a, s):
    """Tiling Gaussian blur, s pixels."""
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2 * (math.pi * s) ** 2 * (fy * fy + fx * fx))
    return np.fft.irfft2(np.fft.rfft2(a) * g, (h, w)).astype(F)


def cells(h, w, ny, nx, seed, wy=None, wx=None, jitter=0.85):
    """Tiling Worley cells: (id of the nearest point, distance to the cell's border in cell units)."""
    rng = np.random.default_rng(seed)
    py = (np.arange(ny)[:, None] + 0.5 + rng.uniform(-0.5, 0.5, (ny, nx)) * jitter).astype(F)
    px = (np.arange(nx)[None, :] + 0.5 + rng.uniform(-0.5, 0.5, (ny, nx)) * jitter).astype(F)
    y = (np.arange(h, dtype=F)[:, None] + 0.5) * ny / h
    x = (np.arange(w, dtype=F)[None, :] + 0.5) * nx / w
    y = np.broadcast_to(y, (h, w)) + (0 if wy is None else wy)
    x = np.broadcast_to(x, (h, w)) + (0 if wx is None else wx)
    cy, cx = np.floor(y).astype(np.int32), np.floor(x).astype(np.int32)
    d1, d2 = np.full((h, w), 99, F), np.full((h, w), 99, F)
    who = np.zeros((h, w), np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            gy, gx = cy + dy, cx + dx
            iy, ix = gy % ny, gx % nx
            qy, qx = py[iy, ix] + (gy - iy), px[iy, ix] + (gx - ix)
            d = np.sqrt((y - qy) ** 2 + (x - qx) ** 2)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            who = np.where(near, iy * nx + ix, who)
            d1 = np.where(near, d, d1)
    return who, (d2 - d1).astype(F)


def srgb(c):
    return np.array(c, F) / 255.0


def normal_map(height_mm, mm_per_px):
    """DirectX normal map of a tiling height field in millimetres."""
    dx = (np.roll(height_mm, -1, 1) - np.roll(height_mm, 1, 1)) / (2 * mm_per_px)
    dy = (np.roll(height_mm, -1, 0) - np.roll(height_mm, 1, 0)) / (2 * mm_per_px)
    n = np.stack([-dx, -dy, np.ones_like(dx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def save(name, rgb):
    import bpy
    os.makedirs(OUT, exist_ok=True)
    h, w = rgb.shape[:2]
    a = np.ones((h, w, 4), F)
    a[..., :rgb.shape[2]] = np.clip(rgb, 0, 1)
    im = bpy.data.images.new(name, w, h, alpha=rgb.shape[2] == 4)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(a[::-1].ravel())
    im.filepath_raw = os.path.join(OUT, name + ".png")
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    print("[tex]", name, w, h)


def rank(v):
    """Values to their rank, 0..1."""
    o = np.argsort(np.argsort(v))
    return (o + 0.5) / len(v)


def plane_bark(w=2048, h=4096):
    mm = 1130.0 / w
    big = noise(h, w, 130 / mm, 1, 3)
    wy = 0.30 * noise(h, w, 75 / mm, 2, 3, 0.55) + 0.055 * noise(h, w, 14 / mm, 20, 3, 0.6)
    wx = 0.30 * noise(h, w, 75 / mm, 3, 3, 0.55) + 0.055 * noise(h, w, 14 / mm, 21, 3, 0.6)
    ny, nx = 38, 21
    who, edge = cells(h, w, ny, nx, 4, wy, wx)
    rng = np.random.default_rng(5)
    # each plate's age: neighbours tend to have gone together
    lo = big[(np.arange(ny) * h // ny)[:, None], (np.arange(nx) * w // nx)[None, :]].ravel()
    age = rank(0.5 * lo + 0.9 * rng.normal(0, 1, ny * nx))
    layer = np.digitize(age, (0.13, 0.28, 0.48, 0.72)).astype(F)     # 0 cream .. 4 old grey-brown
    # a second, finer crop of flakes takes bites out of the plates
    who2, edge2 = cells(h, w, 84, 46, 6, 1.8 * wy + 0.12 * noise(h, w, 16 / mm, 7, 3), 1.8 * wx + 0.12 * noise(h, w, 16 / mm, 8, 3))
    bite = rng.random(90 * 50)
    L = layer[who]
    step = np.where(bite[who2] < 0.10, -2.0, np.where(bite[who2] < 0.20, -1.0, np.where(bite[who2] > 0.95, 1.0, 0.0))).astype(F)
    L = np.clip(L + step, 0, 4)
    old = np.clip(L - 2.6, 0, 1.4) / 1.4
    fine = noise(h, w, 9 / mm, 9, 5, 0.7)
    grain = noise(h, w, 3.2 / mm, 10, 3, 0.8)
    who3, edge3 = cells(h, w, 210, 120, 11, 0.5 * fine, 0.5 * noise(h, w, 9 / mm, 12, 4))
    crack = np.clip(1.0 - edge3 / 0.13, 0, 1) * old * np.clip(0.6 + 0.6 * noise(h, w, 50 / mm, 13, 3), 0, 1)
    rng2 = np.random.default_rng(14)
    # pores: small raised dots with a dark eye, rows of them
    who4, _ = cells(h, w, 260, 130, 15)
    pore = np.zeros((h, w), F)
    keep = rng2.random(260 * 130) < 0.10
    yy, xx = (np.arange(h, dtype=F)[:, None] + .5) * 260 / h, (np.arange(w, dtype=F)[None, :] + .5) * 130 / w
    fy, fx = yy - np.floor(yy) - .5, xx - np.floor(xx) - .5
    idc = (np.floor(yy).astype(int) * 130 + np.floor(xx).astype(int))
    pore = np.where(keep[idc], np.clip(1.0 - np.sqrt((fy / 0.16) ** 2 + (fx / 0.30) ** 2), 0, 1), 0).astype(F)
    H = 0.95 * L + 0.10 * fine + 0.05 * grain - 0.75 * crack + 0.22 * pore + 0.35 * noise(h, w, 90 / mm, 16, 3)
    soft = blur(H, 0.7 / mm)
    lip = np.clip(soft - blur(H, 5 / mm), -1.2, 1.2)                # an edge that stands proud curls a little
    H2 = soft + 0.22 * np.clip(lip, 0, 1)
    occ = np.clip(1.0 - 0.62 * np.clip(blur(H2, 3.0 / mm) - H2, 0, 1.2) - 0.35 * np.clip(blur(H2, 11 / mm) - H2, 0, 1.5) - 0.4 * crack, 0.25, 1)
    pal = np.stack([srgb((204, 193, 162)), srgb((162, 154, 122)), srgb((128, 122, 98)), srgb((112, 106, 90)), srgb((84, 76, 67))])
    i0 = np.clip(np.floor(L).astype(int), 0, 4)
    col = pal[i0]
    tone = rng.normal(0, 1, ny * nx).astype(F)[who]
    col = col * (1.0 + 0.07 * tone + 0.035 * fine + 0.05 * grain + 0.03 * big)[..., None]
    green = np.clip(0.5 + 0.5 * noise(h, w, 160 / mm, 17, 3), 0, 1)[..., None]
    col = col * (1 - 0.10 * green) + col * srgb((210, 226, 178)) * 0.10 * green * 1.12
    col = col * (1 - 0.32 * pore[..., None])
    grime = np.clip(0.4 + 0.45 * noise(h, w, 120 / mm, 18, 4, stretch=(4.0, 1.0)), 0, 1)
    col = col * (1 - 0.18 * grime[..., None]) * (0.40 + 0.60 * occ[..., None])
    rough = np.clip(0.70 + 0.05 * L - 0.10 * (L < 0.5) + 0.03 * fine, 0.45, 0.95)
    save("T_Plant_PlaneBark_BC", col)
    save("T_Plant_PlaneBark_N", normal_map(H2, mm))
    hh = (H2 - H2.min()) / (H2.max() - H2.min())
    orm = np.stack([occ, rough, hh], -1)
    save("T_Plant_PlaneBark_ORM", orm[::2, ::2])


def bark_foot(w=1024, h=2048):
    mm = 1130.0 / w
    wy = 0.35 * noise(h, w, 70 / mm, 31, 5, 0.6)
    wx = 0.45 * noise(h, w, 70 / mm, 32, 5, 0.6)
    who, edge = cells(h, w, 28, 38, 33, wy, wx, 0.95)
    who2, edge2 = cells(h, w, 64, 80, 34, 1.4 * wy, 1.4 * wx, 0.95)
    rng = np.random.default_rng(35)
    fine = noise(h, w, 10 / mm, 36, 5, 0.75)
    furrow = np.clip(1 - edge / 0.24, 0, 1) ** 1.4
    chap = np.clip(1 - edge2 / 0.16, 0, 1) * 0.55
    lift = rng.uniform(0, 1, 28 * 38).astype(F)[who]
    H = 5.5 * lift - 6.0 * furrow - 2.0 * chap + 1.0 * fine + 1.5 * noise(h, w, 45 / mm, 37, 3)
    H = blur(H, 0.9 / mm)
    occ = np.clip(1.0 - 0.16 * np.clip(blur(H, 4 / mm) - H, 0, 6) - 0.05 * np.clip(blur(H, 14 / mm) - H, 0, 8), 0.12, 1)
    tone = rng.normal(0, 1, 28 * 38).astype(F)[who]
    col = np.broadcast_to(srgb((92, 83, 72)), (h, w, 3)) * (1 + 0.10 * tone + 0.09 * fine)[..., None]
    moss = np.clip(noise(h, w, 170 / mm, 38, 4) * 0.8 - 0.55 + 0.3 * fine, 0, 1)[..., None]
    col = col * (1 - 0.55 * moss) + srgb((84, 88, 54)) * 0.55 * moss
    col = col * (0.32 + 0.68 * occ[..., None])
    save("T_Plant_BarkFoot_BC", col)
    save("T_Plant_BarkFoot_N", normal_map(H, mm))
    hh = (H - H.min()) / (H.max() - H.min())
    save("T_Plant_BarkFoot_ORM", np.stack([occ, np.clip(0.9 + 0.04 * fine, 0.6, 1), hh], -1))


def birch_bark(w=1024, h=1024):
    mm = 560.0 / w
    fine = noise(h, w, 12 / mm, 51, 4, 0.7, stretch=(0.35, 1.4))
    big = noise(h, w, 140 / mm, 52, 4)
    peel = np.clip(noise(h, w, 60 / mm, 53, 5, 0.6, stretch=(0.35, 1.3)) - 0.9, 0, 1)
    # black lenticels, lying across
    dash = np.clip(noise(h, w, 13 / mm, 54, 2, 0.5, stretch=(0.45, 3.2)) - 1.75, 0, 1) * 2.2
    dash = np.clip(dash, 0, 1)
    # black diamonds where branches were
    dia = np.zeros((h, w), F)
    rng = np.random.default_rng(55)
    yy, xx = np.arange(h, dtype=F)[:, None], np.arange(w, dtype=F)[None, :]
    wob = 6 * noise(h, w, 25 / mm, 56, 4)
    for _ in range(7):
        cy, cx, s = rng.uniform(0, h), rng.uniform(0, w), rng.uniform(14, 34) / mm
        dy = (yy - cy + h / 2) % h - h / 2
        dx = (xx - cx + w / 2) % w - w / 2
        dia = np.maximum(dia, np.clip((1.0 - (np.abs(dy) / (0.8 * s) + np.abs(dx) / (1.5 * s)) + 0.03 * wob) * 4, 0, 1))
    dark = np.clip(dash + dia, 0, 1)
    col = np.broadcast_to(srgb((205, 200, 188)), (h, w, 3)) * (1 + 0.035 * fine + 0.05 * big)[..., None]
    col = col * (1 - 0.5 * peel[..., None]) + srgb((176, 140, 108)) * 0.5 * peel[..., None]
    grime = np.clip(0.4 + 0.5 * noise(h, w, 200 / mm, 57, 4, stretch=(3.0, 0.8)), 0, 1)[..., None]
    col = col * (1 - 0.28 * grime) + srgb((120, 124, 96)) * 0.10 * grime
    col = col * (1 - 0.86 * dark[..., None]) + srgb((34, 30, 27)) * 0.86 * dark[..., None]
    H = 0.25 * fine + 0.5 * peel * 2 - 0.8 * dash + 2.5 * dia * (1 + 0.5 * noise(h, w, 10 / mm, 58, 3))
    H = blur(H, 0.8 / mm)
    save("T_Plant_BirchBark_BC", col)
    save("T_Plant_BirchBark_N", normal_map(H, mm))
    save("T_Plant_BirchBark_ORM", np.stack([1 - 0.5 * dark, np.clip(0.62 + 0.25 * dark + 0.05 * fine, 0, 1), (H - H.min()) / (H.max() - H.min())], -1))


def cherry_bark(w=1024, h=1024):
    mm = 700.0 / w
    fine = noise(h, w, 10 / mm, 61, 4, 0.7, stretch=(0.25, 1.4))
    big = noise(h, w, 160 / mm, 62, 4)
    dash = np.clip((noise(h, w, 15 / mm, 63, 2, 0.5, stretch=(0.5, 3.0)) - 1.45) * 2.6, 0, 1)
    split = np.clip((np.abs(noise(h, w, 120 / mm, 64, 4, 0.55, stretch=(1.8, 0.45))) < 0.06).astype(F), 0, 1)
    split = blur(split, 1.2 / mm) * np.clip(big, 0, 1)
    col = np.broadcast_to(srgb((92, 66, 56)), (h, w, 3)) * (1 + 0.10 * fine + 0.10 * big)[..., None]
    sheen = np.clip(0.5 + 0.5 * noise(h, w, 90 / mm, 65, 3), 0, 1)[..., None]
    col = col * (1 - 0.25 * sheen) + srgb((126, 112, 100)) * 0.25 * sheen
    col = col * (1 - 0.6 * dash[..., None]) + srgb((146, 116, 86)) * 0.6 * dash[..., None]
    col = col * (1 - 0.75 * np.clip(split * 2, 0, 1)[..., None])
    H = blur(0.35 * fine + 1.1 * dash * (1 + 0.3 * fine) - 3.5 * np.clip(split * 2, 0, 1), 0.8 / mm)
    save("T_Plant_CherryBark_BC", col)
    save("T_Plant_CherryBark_N", normal_map(H, mm))
    save("T_Plant_CherryBark_ORM", np.stack([np.clip(1 - 0.7 * split * 2, 0.2, 1), np.clip(0.55 + 0.3 * dash + 0.05 * fine, 0, 1),
                                            (H - H.min()) / (H.max() - H.min())], -1))


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((px - a[0]) * dx + (py - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(px - a[0] - t * dx, py - a[1] - t * dy), t


def plane_leaf(s=1024):
    """Atlas of four: tan, dark wet brown, red-brown with pale veins, yellow going brown. In td_tree_lib.leaf()'s plane."""
    out_c, out_n, out_o = np.zeros((2 * s, 2 * s, 3), F), np.zeros((2 * s, 2 * s, 3), F), np.zeros((2 * s, 2 * s, 3), F)
    v, u = np.meshgrid(1 - (np.arange(s, dtype=F) + .5) / s, (np.arange(s, dtype=F) + .5) / s, indexing="ij")
    x, y = (u - 0.5) * 1.3, v * 1.25 - 0.12
    looks = [((138, 108, 72), (166, 138, 98), 0.0), ((78, 57, 41), (106, 82, 58), 0.0), ((108, 77, 54), (150, 116, 82), 0.0), ((134, 112, 66), (170, 154, 96), 0.5)]
    for k, (base, vein, yellow) in enumerate(looks):
        rng = np.random.default_rng(70 + k)
        veins = np.zeros((s, s), F)
        ridge = np.zeros((s, s), F)
        c = np.array((0.0, 0.16))

        def line(a, b, w0, w1):
            nonlocal veins, ridge
            d, t = seg_dist(x + 0.004 * wob, y + 0.004 * wob2, a, b)
            w = w0 + (w1 - w0) * t
            veins = np.maximum(veins, np.clip(1.4 - d / w, 0, 1))
            ridge = np.maximum(ridge, np.exp(-(d / (2.2 * w)) ** 2) * (w / 0.012))
        wob, wob2 = noise(s, s, 120, 80 + k, 3), noise(s, s, 120, 90 + k, 3)
        line((0, -0.12), c, 0.013, 0.012)
        for a, l in ((-118, 0.50), (-52, 0.72), (0, 0.80), (52, 0.72), (118, 0.50)):
            A = math.radians(a + rng.normal(0, 3))
            d = np.array((math.sin(A), math.cos(A)))
            line(c, c + d * l, 0.0105, 0.002)
            nb = 6 if abs(a) < 100 else 4
            for j in range(nb):
                q = c + d * l * (0.22 + 0.72 * j / nb)
                for sg in (-1, 1):
                    B = A + sg * math.radians(rng.uniform(42, 56))
                    e = np.array((math.sin(B), math.cos(B)))
                    ln = l * (0.36 - 0.27 * j / nb) * rng.uniform(0.85, 1.15)
                    line(q, q + e * ln, 0.0046, 0.0012)
        net_id, net = cells(s, s, 46, 46, 100 + k, 0.4 * noise(s, s, 30, 110 + k, 3), 0.4 * noise(s, s, 30, 120 + k, 3))
        netl = np.clip(1 - net / 0.10, 0, 1)
        big, mid = noise(s, s, 420, 130 + k, 4), noise(s, s, 70, 140 + k, 4)
        col = np.broadcast_to(srgb(base), (s, s, 3)) * (1 + 0.13 * big + 0.09 * mid)[..., None]
        dark = np.clip(noise(s, s, 230, 150 + k, 5, 0.6) * 0.6 - 0.35, 0, 1)[..., None]
        col = col * (1 - 0.42 * dark)
        if yellow:
            g = np.clip(0.5 + 0.8 * big, 0, 1)[..., None] * yellow
            col = col * (1 - g) + srgb((138, 124, 68)) * g * (1 + 0.06 * mid)[..., None]
        spots = np.clip((noise(s, s, 14, 160 + k, 2) - 2.5) * 3, 0, 1)[..., None]
        col = col * (1 - 0.6 * spots)
        col = col * (1 - 0.10 * netl[..., None])
        col = col * (1 - 0.75 * veins[..., None]) + srgb(vein) * 0.75 * veins[..., None]
        H = 1.6 * np.clip(ridge, 0, 1.6) + 0.22 * mid + 0.5 * big - 0.25 * netl + 0.35 * np.clip(net, 0, 0.5)
        H = blur(H, 1.0)
        n = normal_map(H, 0.20)
        occ = np.clip(1 - 0.5 * np.clip(blur(H, 8) - H, 0, 1), 0.4, 1)
        r = np.clip(0.62 + 0.05 * mid - 0.05 * veins, 0.3, 0.95)
        j, i = k // 2, k % 2
        out_c[j * s:(j + 1) * s, i * s:(i + 1) * s] = col
        out_n[j * s:(j + 1) * s, i * s:(i + 1) * s] = n
        out_o[j * s:(j + 1) * s, i * s:(i + 1) * s] = np.stack([occ, r, np.clip(H / 3, 0, 1)], -1)
    save("T_Plant_PlaneLeaf_BC", out_c)
    save("T_Plant_PlaneLeaf_N", out_n[::1, ::1])
    save("T_Plant_PlaneLeaf_ORM", out_o[::2, ::2])


def cut_wood(s=1024):
    """A sawn face: rings round a pith off its middle, saw marks, radial cracks, grey and green at the edge."""
    v, u = np.meshgrid((np.arange(s, dtype=F) + .5) / s * 2 - 1, (np.arange(s, dtype=F) + .5) / s * 2 - 1, indexing="ij")
    wob = noise(s, s, 500, 181, 3)
    r = np.hypot(u - 0.08, v + 0.05) * (1 + 0.014 * wob)
    a = np.arctan2(v + 0.05, u - 0.08)
    ring = 0.5 + 0.5 * np.sin(2 * math.pi * (r ** 0.9) * 27 + 0.8 * noise(s, s, 300, 182, 2))
    ring = ring ** 2.2
    saw = 0.5 * np.sin((u * 0.96 + v * 0.28) * 210 + 2.2 * noise(s, s, 260, 183, 2)) + 0.5 * noise(s, s, 22, 184, 3)
    rng = np.random.default_rng(185)
    crack = np.zeros((s, s), F)
    for _ in range(15):
        q, l0, l1 = rng.uniform(-math.pi, math.pi), rng.uniform(0.02, 0.4), rng.uniform(0.6, 1.0)
        d = np.abs(np.angle(np.exp(1j * (a - q + 0.03 * wob)))) * r
        w = 0.0065 * np.clip((r - l0) * 3, 0, 1) * np.clip((l1 - r) * 6, 0, 1)
        crack = np.maximum(crack, np.clip(1.3 - d / np.maximum(w, 1e-4), 0, 1) * (w > 1e-4))
    big = noise(s, s, 350, 186, 4)
    col = np.broadcast_to(srgb((132, 116, 94)), (s, s, 3)) * (1 - 0.22 * ring + 0.05 * saw + 0.09 * big)[..., None]
    grey = np.clip(0.80 + 0.35 * big, 0, 1)[..., None]
    col = col * (1 - 0.7 * grey) + srgb((106, 102, 94)) * (1 - 0.18 * ring + 0.05 * saw)[..., None] * 0.7 * grey
    moss = np.clip((r - 0.86) * 4 + 0.35 * big, 0, 1)[..., None]
    col = col * (1 - 0.6 * moss) + srgb((78, 84, 48)) * 0.6 * moss
    col = col * (1 - 0.8 * crack[..., None])
    H = 0.5 * ring + 0.35 * saw - 4.0 * crack
    save("T_Plant_CutWood_BC", col)
    save("T_Plant_CutWood_N", normal_map(blur(H, 1.0), 0.6))
    save("T_Plant_CutWood_ORM", np.stack([1 - 0.7 * crack, np.clip(0.86 + 0.04 * saw, 0, 1), np.clip(0.5 + 0.1 * H, 0, 1)], -1))


def gravel(s=1024):
    """Resin-bound gravel, 0.6 m square: 4 to 9 mm stones of tan, brown and grey, rubbed flat, the dirt between them."""
    mm = 600.0 / s
    who, edge = cells(s, s, 92, 92, 201, 0.12 * noise(s, s, 12, 202, 2), 0.12 * noise(s, s, 12, 203, 2), 0.95)
    rng = np.random.default_rng(204)
    n = 92 * 92
    pal = np.stack([srgb((158, 132, 98)), srgb((128, 100, 72)), srgb((172, 152, 122)), srgb((112, 104, 96)), srgb((92, 74, 60)), srgb((146, 138, 126))])
    stone = pal[rng.choice(6, n, p=(0.30, 0.22, 0.18, 0.12, 0.10, 0.08))] * rng.uniform(0.8, 1.12, (n, 1)).astype(F)
    dome = np.clip(edge / 0.45, 0, 1) ** 0.6
    high = rng.uniform(0.6, 1.0, n).astype(F)[who]
    col = stone[who] * (0.35 + 0.65 * dome)[..., None]
    grime = np.clip(0.5 + 0.4 * noise(s, s, 400, 205, 4), 0, 1)[..., None]
    col = col * (1 - 0.32 * grime)
    H = 2.4 * dome * high + 0.3 * noise(s, s, 200, 206, 3)
    save("T_Plant_Gravel_BC", col)
    save("T_Plant_Gravel_N", normal_map(H, mm))
    save("T_Plant_Gravel_ORM", np.stack([0.35 + 0.65 * dome, np.clip(0.82 + 0.06 * (1 - dome), 0, 1), H / H.max()], -1))


def soil(s=1024):
    """Trodden town soil, 1.2 m square: crumbs, small stones, rotted leaf and bark in it."""
    mm = 1200.0 / s
    rng = np.random.default_rng(210)
    H = 3.0 * noise(s, s, 260, 211, 6, 0.62)
    col = np.broadcast_to(srgb((70, 56, 44)), (s, s, 3)).copy()
    fl = noise(s, s, 60, 212, 5, 0.75)
    col *= (1 + 0.14 * fl + 0.10 * noise(s, s, 500, 213, 3))[..., None]
    for k, (ny, share, c0, up) in enumerate(((150, 0.35, (84, 68, 54), 1.6), (70, 0.13, (104, 92, 78), 3.2), (40, 0.05, (128, 120, 108), 4.5))):
        who, edge = cells(s, s, ny, ny, 214 + k, 0.2 * noise(s, s, 30, 220 + k, 3), 0.2 * noise(s, s, 30, 230 + k, 3))
        on = rng.random(ny * ny) < share
        tone = rng.uniform(0.7, 1.2, ny * ny).astype(F)
        m = np.clip((edge - 0.16) * 6, 0, 1) * on[who]
        H = np.maximum(H, H * (1 - m) + m * (blur(H, 6) + up * np.clip(edge, 0, 0.6) * 1.6))
        col = col * (1 - 0.8 * m[..., None]) + srgb(c0) * (tone[who] * m * 0.8)[..., None]
    flake = np.clip((noise(s, s, 9, 240, 2, 0.5, (2.4, 0.6)) - 1.9) * 2, 0, 1) + np.clip((noise(s, s, 9, 241, 2, 0.5, (0.6, 2.4)) - 1.9) * 2, 0, 1)
    flake = np.clip(flake, 0, 1)
    col = col * (1 - 0.7 * flake[..., None]) + srgb((112, 82, 54)) * 0.7 * flake[..., None]
    H = H + 0.8 * flake + 0.5 * fl
    occ = np.clip(1 - 0.12 * np.clip(blur(H, 5) - H, 0, 6), 0.3, 1)
    save("T_Plant_Soil_BC", col * (0.4 + 0.6 * occ)[..., None])
    save("T_Plant_Soil_N", normal_map(H, mm))
    save("T_Plant_Soil_ORM", np.stack([occ, np.clip(0.93 + 0.02 * fl, 0, 1), (H - H.min()) / (H.max() - H.min())], -1))


SETS = {"Gravel": gravel, "Soil": soil, "CutWood": cut_wood, "PlaneBark": plane_bark, "BarkFoot": bark_foot, "BirchBark": birch_bark, "CherryBark": cherry_bark, "PlaneLeaf": plane_leaf}


def main():
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in names or list(SETS):
        SETS[n]()
    print('@@JSON@@{"textures": %d}' % len(names or SETS))


if __name__ == "__main__":
    main()
