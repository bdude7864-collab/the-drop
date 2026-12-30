# ==========================================================================
#  THE DROP  -  tiling textures for what is laid across the rescue site of mission 1.2 (Blender 5.3; only numpy and the fonts)
#    T_Fire_TapePolice.png            2048 x 128, one repeat of the police's blue and white tape, 1.20 m by 75 mm
#    T_Fire_HoseYellow_{BC,ORM,N}.png 2048 x 512, 1.20 m of rubber-covered hose, once round (220 mm at 70 mm bore): fine ribs along
#                                     it, scuffed on top, mud where it lies (v = 0 and 1 is the underside), its print once a repeat
#    T_Fire_Lead_{BC,ORM,N}.png       512 x 128, 0.30 m of orange rubber lead once round
#    T_Fire_EdgeLine.png              2048 x 512, RGBA: the line sprayed on the ground two metres from the lip, 5.6 x 1.4 m
#  The meshes that wear them come from blender/td_fire_site_lay.py, the materials from unreal/Python/td_ue_edge_site.py.
#
#      blender -b --factory-startup -P blender/td_fire_site_tiles.py        writes export/fire/
# ==========================================================================
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_fire_lib as L  # noqa: E402
from td_fire_lib import bpy, move, np, turn  # noqa: E402

OUT = os.environ.get("TD_FIRE_OUT") or os.path.join(L.ROOT, "export", "fire")
rng = np.random.default_rng(29)


def cloud(h, w, beta, lo=1, aspect=1.0):
    """Tiling noise, 0..1, with a 1/f^beta spectrum; aspect > 1 draws it out along the rows."""
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy, fx = np.fft.fftfreq(h) * h, np.fft.fftfreq(w) * w
    r = np.hypot(fx[None, :] * aspect * h / w, fy[:, None])
    r[0, 0] = 1.0
    f *= np.where(r < lo, 0.0, r ** (-beta))
    a = np.real(np.fft.ifft2(f))
    a = (a - a.mean()) / a.std()
    return np.clip(a * 0.18 + 0.5, 0, 1)


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def ink(K, w, h, mx, my, ss=4):
    """How much of each pixel the Kit's flat faces cover; the picture is mx by my metres with the origin in its middle, rows upwards."""
    cov = np.zeros((h * ss, w * ss), dtype=bool)
    P = np.array([(p[0] / mx + 0.5, p[1] / my + 0.5) for p in K.v]) * (w * ss, h * ss)
    for f in K.f:
        for k in range(1, len(f) - 1):
            a, b, c = P[f[0]], P[f[k]], P[f[k + 1]]
            x0, x1 = int(max(0, min(a[0], b[0], c[0]))), int(min(w * ss - 1, max(a[0], b[0], c[0]) + 1))
            y0, y1 = int(max(0, min(a[1], b[1], c[1]))), int(min(h * ss - 1, max(a[1], b[1], c[1]) + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            e = lambda p, q: (q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])
            e0, e1, e2 = e(a, b), e(b, c), e(c, a)
            cov[y0:y1 + 1, x0:x1 + 1] |= ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
    return cov.reshape(h, ss, w, ss).mean((1, 3))


def srgb(d):
    d = np.clip(d, 0, 1)
    return np.where(d <= 0.0031308, d * 12.92, 1.055 * np.power(d, 1 / 2.4) - 0.055)


def save(name, rgb, alpha=None, color=False):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None, float_buffer=False)
    if not color:
        img.colorspace_settings.name = 'Non-Color'
    if alpha is not None:
        img.alpha_mode = 'CHANNEL_PACKED'
    d = np.ones((h, w, 4), dtype=np.float32)
    d[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        d[..., 3] = np.clip(alpha, 0, 1)
    img.filepath_raw = os.path.join(OUT, name + ".png")
    img.file_format = 'PNG'
    img.pixels.foreach_set(d.ravel())
    img.save()
    return name


def normal(hgt, mx, my, k=1.0):
    """OpenGL normal from a height field in metres (rows run upwards)."""
    h, w = hgt.shape
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) / (2 * mx / w) * k
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) / (2 * my / h) * k
    z = 1.0 / np.sqrt(1.0 + gx * gx + gy * gy)
    return np.stack([-gx * z * 0.5 + 0.5, -gy * z * 0.5 + 0.5, z * 0.5 + 0.5], -1)


def tape_police():
    w, h = 2048, 128
    K = L.Kit()
    for s, x, fit in (("POLICE LINE", -0.30, 0.52), ("DO NOT CROSS", 0.30, 0.52)):
        with K.at(move(x, 0, 0)):
            K.text("t", s, 0.041, edge=False, z=0.0, res=4, space=1.06, fit=fit)
    t = ink(K, w, h, 1.20, 0.075)
    nz = cloud(h, w, 1.0, 6)
    fine = rng.random((h, w))
    left = (np.arange(w) < w // 2)[None, :].repeat(h, 0)
    blue, white = np.array([0.045, 0.135, 0.46]), np.array([0.86, 0.87, 0.87])                 # as sRGB
    edge = np.abs((np.arange(h) + 0.5) / h - 0.5) > 0.455
    a = np.where(left[..., None], blue, white)
    b = np.where(left[..., None], white, blue)
    a = np.where(edge[:, None, None], blue, a)
    t = t * np.clip(1.02 - 0.10 * nz - 0.12 * (fine > 0.93), 0, 1)
    d = a * (1 - t[..., None]) + b * t[..., None]
    d = d * (0.965 + 0.05 * nz[..., None] - 0.02 * fine[..., None])
    return save("T_Fire_TapePolice", d, color=True)


def hose():
    w, h, mx, my = 2048, 512, 1.20, 0.22
    x = (np.arange(w) + 0.5) / w * mx
    y = (np.arange(h) + 0.5) / h * my
    X, Y = np.meshgrid(x, y)
    v = Y / my                                                              # 0 and 1 underneath, 0.5 on top
    top = 0.5 - 0.5 * np.cos(2 * np.pi * v)
    ribs = 58
    ph = 2 * np.pi * ribs * v
    rib = np.clip(0.5 + 0.5 * np.cos(ph), 0, 1) ** 0.6
    weave = 0.5 + 0.5 * np.sin(2 * np.pi * X / 0.0040 + (np.floor(ribs * v) % 2) * np.pi)      # the jacket's weft shows through the rubber
    big, mid, small = cloud(h, w, 1.7, 1), cloud(h, w, 1.2, 5), cloud(h, w, 0.7, 30)
    long = cloud(h, w, 1.1, 3, 14.0)
    hgt = rib * 0.00055 + weave * 0.00010 + small * 0.00012
    # wear: the rib tops rubbed grey and shiny where it is dragged, nicks through to the white jacket
    rub = step(long, 0.50, 0.68) * step(rib, 0.45, 0.95) * (0.35 + 0.65 * top)
    nick = step(mid, 0.70, 0.76) * step(small, 0.50, 0.70) * rib
    mud = np.clip(step(1 - top, 0.35, 0.95) * (0.55 + 0.9 * (big - 0.35)) + 0.75 * step(mid, 0.55, 0.74) * step(big, 0.42, 0.62), 0, 1)
    groove = 1 - rib
    yellow = np.array([0.560, 0.360, 0.022])
    c = yellow[None, None] * (0.80 + 0.34 * big + 0.10 * (mid - 0.5))[..., None]
    c = c * (1 - 0.42 * groove[..., None] * (0.45 + 0.55 * mid[..., None]))
    c = c * (1 - 0.55 * rub[..., None]) + np.array([0.20, 0.165, 0.090]) * (0.55 * rub[..., None])
    c = c * (1 - 0.8 * nick[..., None]) + np.array([0.46, 0.43, 0.36]) * (0.8 * nick[..., None])
    K = L.Kit()
    with K.at(move(-0.12, 0.020, 0)):
        K.text("t", "GRAYBRIDGE FRS   70 MM   25 M", 0.0165, edge=False, z=0.0, res=3, space=1.12, fit=0.74, font="Carlito-Bold.ttf")
    with K.at(move(0.47, 0.020, 0)):
        K.text("t", "R1-06", 0.0200, edge=False, z=0.0, res=3, space=1.10, font="Carlito-Bold.ttf")
    t = ink(K, w, h, mx, my, 3) * step(rib, 0.02, 0.30) * np.clip(1.15 - 0.9 * rub - 0.8 * step(mid, 0.55, 0.70), 0.05, 1)
    c = c * (1 - 0.88 * t[..., None]) + np.array([0.020, 0.020, 0.020]) * (0.88 * t[..., None])
    c = c * (1 - 0.82 * mud[..., None]) + np.array([0.085, 0.066, 0.044]) * (0.82 * mud[..., None])
    rough = np.clip(0.52 + 0.18 * (mid - 0.5) - 0.14 * rub + 0.30 * mud + 0.08 * groove, 0.2, 0.95)
    ao = np.clip(1 - 0.45 * groove * 0.8 - 0.25 * step(1 - top, 0.80, 1.0), 0, 1)
    save("T_Fire_HoseYellow_BC", srgb(c), color=True)
    save("T_Fire_HoseYellow_ORM", np.stack([ao, rough, np.zeros_like(ao)], -1))
    save("T_Fire_HoseYellow_N", normal(hgt * (1 - 0.5 * mud), mx, my))
    return "T_Fire_HoseYellow"


def lead():
    w, h, mx, my = 512, 128, 0.30, 0.042
    v = ((np.arange(h) + 0.5) / h)[:, None].repeat(w, 1)
    top = 0.5 - 0.5 * np.cos(2 * np.pi * v)
    big, mid, small = cloud(h, w, 1.5, 1), cloud(h, w, 1.0, 4), cloud(h, w, 0.6, 16)
    mud = np.clip(step(1 - top, 0.45, 1.0) * 0.8 + 0.8 * step(mid, 0.55, 0.72), 0, 1)
    c = np.array([0.50, 0.110, 0.012])[None, None] * (0.82 + 0.35 * big)[..., None]
    c = c * (1 - 0.78 * mud[..., None]) + np.array([0.075, 0.060, 0.042]) * (0.78 * mud[..., None])
    save("T_Fire_Lead_BC", srgb(c), color=True)
    save("T_Fire_Lead_ORM", np.stack([1 - 0.3 * step(1 - top, 0.8, 1.0), np.clip(0.46 + 0.3 * mud + 0.1 * (mid - 0.5), 0, 1), np.zeros_like(top)], -1))
    save("T_Fire_Lead_N", normal(small * 0.00010 + mid * 0.00012, mx, my))
    return "T_Fire_Lead"


def edge_line():
    """What one can of marker paint does in the rain, held upside down by somebody walking: a line that starts and stops, spits, runs in
    the cracks; the words at its end."""
    w, h, mx, my = 2048, 512, 5.6, 1.4
    x = (np.arange(w) + 0.5) / w * mx
    y = (np.arange(h) + 0.5) / h * my
    X, Y = np.meshgrid(x, y)
    wob = 0.022 * np.sin(x * 2.1 + 0.4) + 0.012 * np.sin(x * 5.3 + 1.9) + 0.006 * np.sin(x * 13.0)
    a = np.zeros((h, w))
    big, mid, small = cloud(h, w, 1.6, 2), cloud(h, w, 1.1, 8), cloud(h, w, 0.4, 40)
    def stroke(d, half, soft, strength):
        return strength * np.exp(-np.clip(np.abs(d) - half, 0, None) ** 2 / (2 * soft * soft))
    base = 0.42
    d = Y - (base + wob[None, :])
    speed = 0.82 + 0.35 * (cloud(h, w, 1.2, 2)[h // 3] - 0.5)
    a = np.maximum(a, stroke(d, 0.016, 0.013, 1.0) * speed[None, :])
    for x0, x1 in ((1.62, 1.71), (3.38, 3.44)):                                # the can skips
        a *= 1 - np.exp(-((X - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 4)
    def line(pts, half=0.013):
        nonlocal a
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            l = math.hypot(x1 - x0, y1 - y0)
            u, v_ = (x1 - x0) / l, (y1 - y0) / l
            t = np.clip((X - x0) * u + (Y - y0) * v_, 0, l)
            dd = np.hypot(X - x0 - t * u, Y - y0 - t * v_)
            a = np.maximum(a, np.exp(-np.clip(dd - half, 0, None) ** 2 / (2 * 0.0105 ** 2)) * 0.93)
    a *= step(X + 0.02 * np.sin(Y * 60), 0.10, 0.15) * (1 - step(X + 0.015 * np.sin(Y * 45 + 1), 5.42, 5.47))
    for tx in np.arange(0.35, 5.4, 0.72):                                      # ticks towards the drop, so that nobody asks which side
        x0 = tx + 0.10 * np.sin(tx * 9)
        ln = 0.20 + 0.05 * np.sin(tx * 7)
        line([(x0, base + 0.01), (x0 + 0.16 * ln, base + ln)], 0.011)
    # "2 M" and "STOP" by hand, read from the safe side
    s = lambda ox, oy, k, P: [(ox + k * px, oy - 0.30 + k * py) for px, py in P]
    oy = 0.36
    for ox, k, strokes in ((0.60, 0.20, [[(0.0, 0.82), (0.12, 1.0), (0.42, 1.0), (0.55, 0.80), (0.48, 0.55), (0.0, 0.0), (0.60, 0.02)]]),
                           (0.80, 0.20, [[(0.0, 0.0), (0.04, 1.0), (0.33, 0.45), (0.62, 1.0), (0.66, 0.0)]]),
                           (3.95, 0.20, [[(0.55, 0.86), (0.35, 1.0), (0.10, 0.92), (0.06, 0.66), (0.52, 0.42), (0.52, 0.12), (0.28, 0.0), (0.0, 0.10)]]),
                           (4.12, 0.20, [[(0.0, 1.0), (0.66, 0.98)], [(0.33, 1.0), (0.30, 0.0)]]),
                           (4.31, 0.20, [[(0.30, 1.0), (0.05, 0.75), (0.04, 0.25), (0.30, 0.0), (0.56, 0.22), (0.58, 0.74), (0.30, 1.0)]]),
                           (4.48, 0.20, [[(0.02, 0.0), (0.05, 1.0), (0.42, 0.98), (0.55, 0.74), (0.40, 0.50), (0.05, 0.48)]])):
        for P in strokes:
            line(s(ox, oy, k, P))
    # spit, drips, and the ground's grain eating into it
    spit = np.zeros((h, w))
    for _ in range(520):
        px = rng.uniform(0.1, mx - 0.1)
        py = base + wob[int(px / mx * w)] + rng.normal(0, 0.055)
        r = abs(rng.normal(0, 0.0035)) + 0.0014
        i0, j0, R = int(px / mx * w), int(py / my * h), 6
        ys, xs = slice(max(0, j0 - R), min(h, j0 + R)), slice(max(0, i0 - R), min(w, i0 + R))
        spit[ys, xs] = np.maximum(spit[ys, xs], np.clip(1.3 - np.hypot(X[ys, xs] - px, Y[ys, xs] - py) / r, 0, 1))
    a = np.maximum(a, spit * 0.75)
    a = np.clip(a * 1.25 - 0.55 * step(small, 0.42, 0.62) * (1.05 - a) - 0.45 * step(mid, 0.58, 0.72), 0, 1)
    a[:3] = a[-3:] = 0
    a[:, :3] = a[:, -3:] = 0
    col = np.array([1.0, 0.33, 0.06])[None, None] * (0.86 + 0.22 * big)[..., None]
    return save("T_Fire_EdgeLine", col, a, color=True)


def police_word():
    """The word on the police cars, 92 by 23 cm, black on white: how much of each pixel it covers (td_ue_edge_site.py's M_Edge_PolicePaint colours it)."""
    w, h = 1024, 256
    K = L.Kit()
    K.text("t", "POLICE", 0.158, edge=False, z=0.0, res=5, space=1.10, fit=0.86, font="Carlito-Bold.ttf")
    t = ink(K, w, h, 0.92, 0.23)
    t[:2] = t[-2:] = 0
    t[:, :2] = t[:, -2:] = 0
    return save("T_Edge_PoliceWord", np.repeat(t[..., None], 3, -1))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    jobs = {"tape": tape_police, "hose": hose, "lead": lead, "line": edge_line, "word": police_word}
    want = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if a in jobs] or list(jobs)       # -- word: only that one
    print("@@JSON@@" + json.dumps({"written": [jobs[j]() for j in want]}))
