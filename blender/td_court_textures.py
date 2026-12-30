# ==========================================================================
#  THE DROP  -  cracks and damp for mission 1.3's flat, as decals: colour with the shape in its alpha, and a normal map (OpenGL, +Y)
#    T_Court_CrackWall   1.2 x 2.4 m, foot down: a wall that is tearing from the ceiling to the skirting, plaster gone along it
#    T_Court_CrackCeil   3.2 x 0.8 m: one long crack with its hair cracks, for a ceiling
#    T_Court_CrackStar   0.9 x 0.9 m: where something fell or a corner was pressed
#    T_Court_Damp        1.6 x 1.6 m: water that came through and dried in rings, twice
#    T_Court_Runs        0.8 x 1.6 m: dirty water that ran down
#    T_Court_Hands       1.9 x 0.8 m: where hands and a sleeve slid over a dusty board: the dark wood shows through, the dust lies in ridges beside it, and
#                        crumbs of plaster have fallen since
#    T_Court_Felt        2.2 x 2.2 m, tiling: the roof's old mineral felt, photographed (source/polyhaven/tarred_gravel, CC0), its roughness in the alpha
#  The plaster in the broken places is photographed (source/polyhaven/white_plaster_02, CC0).
#
#      python blender/td_court_textures.py [<source/polyhaven> <export/court>]        needs numpy, scipy and Pillow
# ==========================================================================
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SRC = sys.argv[1] if len(sys.argv) > 2 else os.path.join(ROOT, "source", "polyhaven")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "export", "court")
PLASTER = np.asarray(Image.open(glob.glob(os.path.join(SRC, "white_plaster_02", "*_diff_*.jpg"))[0]).convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float32) / 255.0


def field(h, w, size, seed, octaves=4):
    """Smooth noise 0..1 of an average grain of `size` pixels."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        s = max(1.5, size / 2 ** o)
        g = r.random((int(h / s) + 4, int(w / s) + 4)).astype(np.float32)
        z = ndi.zoom(g, s, order=3)[: h, : w]
        out += amp * z
        tot += amp
        amp *= 0.55
    out /= tot
    return np.clip((out - out.mean()) / (out.std() * 5.0) + 0.5, 0, 1)


def walk(r, p, a, n, step, wander, pull=None):
    """A crack's way: mostly straight on, a jolt now and then, drawn back to its heading."""
    a0, P = a, [p]
    for i in range(n):
        a += r.normal() * wander
        if r.random() < 0.09:
            a += r.normal() * 0.8
        a += (a0 - a) * 0.16
        p = (p[0] + np.cos(a) * step, p[1] + np.sin(a) * step)
        P.append(p)
    return P


def draw(h, w, lines, k=2):
    """lines: (points, width at the start, width at the end) -> 0..1"""
    im = Image.new("L", (w * k, h * k), 0)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(len(lines))
    for P, w0, w1 in lines:
        n = len(P) - 1
        q = ndi.gaussian_filter1d(r.random(n + 1), 2.2, mode="nearest")
        q = np.clip(0.5 + (q - q.mean()) / (q.std() + 1e-6) * 0.27, 0.05, 1.3)      # it opens and closes along its way
        for i in range(n):
            t = i / max(1, n - 1)
            ww = (w0 + (w1 - w0) * t) * k * (0.30 + 1.35 * q[i])
            a, b = [(q[0] * k, q[1] * k) for q in (P[i], P[i + 1])]
            if ww < 1.0:
                d.line([a, b], fill=int(255 * max(0.25, ww)), width=1)
            else:
                d.line([a, b], fill=255, width=int(round(ww)))
                r_ = ww / 2
                d.ellipse([b[0] - r_, b[1] - r_, b[0] + r_, b[1] + r_], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255.0


def normal(height, strength):
    gy, gx = np.gradient(ndi.gaussian_filter(height, 0.8))
    x, y = -gx * strength, gy * strength                              # rows run down the picture, +Y is up
    z = np.ones_like(x)
    l = np.sqrt(x * x + y * y + 1)
    return np.stack([x / l, y / l, z / l], -1) * 0.5 + 0.5


def save(name, rgb, alpha, n=None):
    h, w = alpha.shape
    fade = np.minimum(1, np.minimum(np.minimum(np.arange(h)[:, None], np.arange(h)[::-1, None]) / 10.0, np.minimum(np.arange(w)[None], np.arange(w)[None, ::-1]) / 10.0))
    a = np.dstack([np.clip(rgb, 0, 1), np.clip(alpha * fade, 0, 1)])
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "T_Court_%s_BC.png" % name))
    if n is not None:
        Image.fromarray((np.clip(n, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "T_Court_%s_N.png" % name))
    print(name, w, h, "covered %.2f" % (alpha > 0.1).mean(), flush=True)


def crack(name, w, h, lines, seed, chip=46.0, limit=0.60, dirt=0.30):
    """Turns the lines into broken plaster: the open gap, the plaster burst off beside it, dirt that has settled along it."""
    gap = draw(h, w, lines)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    gap = np.maximum(gap * 0.35, ndi.map_coordinates(gap, [yy + (field(h, w, 7, seed + 7, 2) - 0.5) * 9.0, xx + (field(h, w, 7, seed + 8, 2) - 0.5) * 9.0], order=1, mode="nearest"))      # ragged edges
    wide = draw(h, w, [q for q in lines if q[1] > 2.0])
    dist = ndi.distance_transform_edt(wide < 0.4) if wide.max() > 0.4 else np.full((h, w), 1e3)
    n1, n2, n3 = field(h, w, 120, seed), field(h, w, 26, seed + 1, 3), field(h, w, 6, seed + 2, 2)
    reach = np.maximum(0.0, (n1 - limit) * chip * 7.0) + (n2 - 0.5) * 16.0 * (n1 > limit - 0.04) + (n3 - 0.5) * 5.0
    burst = ndi.gaussian_filter((dist < reach).astype(np.float32), 0.7)
    lip = np.clip(ndi.gaussian_filter(burst, 2.2) - burst, 0, 1) * 3.0
    tile = np.tile(PLASTER, (h // 1024 + 1, w // 1024 + 1, 1))[:h, :w]
    raw = tile * np.array([1.16, 1.09, 1.00]) * (0.86 + 0.32 * n2)[..., None]
    grime = np.clip(1.0 - ndi.distance_transform_edt(gap < 0.3) / (10.0 + 26.0 * n2), 0, 1) ** 1.6 * dirt
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = (0.14, 0.12, 0.10)
    rgb = rgb * (1 - burst[..., None]) + raw * burst[..., None]
    rgb = rgb * (1 - np.clip(lip, 0, 1)[..., None]) + np.array([0.74, 0.71, 0.64]) * np.clip(lip, 0, 1)[..., None]
    g = np.clip(gap * 1.25, 0, 1)[..., None]
    rgb = rgb * (1 - g) + np.array([0.030, 0.026, 0.022]) * g
    alpha = np.maximum.reduce([gap * 0.98, burst, np.clip(lip, 0, 1) * 0.9, grime])
    height = -1.0 * ndi.gaussian_filter(gap, 0.8) - 0.55 * burst - 0.10 * burst * n3
    save(name, rgb, alpha, normal(height, 4.0))


def branches(r, P, n, wide, step, spread=0.9):
    out = []
    for _ in range(n):
        i = int(r.integers(2, len(P) - 2))
        a = np.arctan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]) + r.choice((-1, 1)) * (0.45 + spread * r.random())
        k = int(r.integers(8, 46))
        Q = walk(r, P[i], a, k, step, 0.20)
        w0 = wide * (0.15 + 0.35 * r.random())
        out.append((Q, w0, 0.35))
        if k > 24:
            j = int(k * 0.5)
            out.append((walk(r, Q[j], a + r.choice((-1, 1)) * 0.7, int(k * 0.5), step, 0.22), w0 * 0.5, 0.3))
    return out


def wall():
    w, h, r = 1024, 2048, np.random.default_rng(11)
    P = walk(r, (430, -20), np.pi / 2 + 0.05, 235, 9, 0.16)
    lines = [(P[:120], 11.0, 7.0), (P[119:], 7.0, 2.6)] + branches(r, P, 15, 9.0, 8)
    crack("CrackWall", w, h, lines, 3)


def ceil():
    w, h, r = 2048, 512, np.random.default_rng(23)
    P = walk(r, (-20, 250), 0.02, 235, 9, 0.13)
    lines = [(P[:130], 4.5, 8.5), (P[129:], 8.5, 3.0)] + branches(r, P, 16, 6.0, 7)
    crack("CrackCeil", w, h, lines, 41, chip=40.0, limit=0.57)


def star():
    w = h = 1024
    r = np.random.default_rng(5)
    lines = []
    for i in range(9):
        a = 2 * np.pi * i / 9 + r.normal() * 0.2
        k = int(r.integers(22, 62))
        P = walk(r, (512 + 14 * np.cos(a), 512 + 14 * np.sin(a)), a, k, 8, 0.16)
        lines.append((P, 5.0 * (0.5 + r.random()), 0.6))
        if k > 40:
            lines += branches(r, P, 2, 4.0, 7)
    crack("CrackStar", w, h, lines, 77, chip=60.0, limit=0.52, dirt=0.36)


def damp():
    w = h = 1024
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    f = field(h, w, 330, 9, 5)
    fine = field(h, w, 9, 10, 2)
    d = np.sqrt(((x - 500) / 500) ** 2 + ((y - 520) / 470) ** 2)
    v = 1.0 - d + (f - 0.5) * 1.05
    rim = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    v = v - 0.9 * np.clip(1.0 - rim / 150.0, 0, 1) ** 2
    a, rgb = np.zeros((h, w), np.float32), np.empty((h, w, 3), np.float32)
    rgb[:] = (0.44, 0.33, 0.18)
    for t, s in ((0.16, 1.0), (0.34, 0.7), (0.52, 0.5)):                 # each time it dried it left its line at the edge
        inside = np.clip((v - t) * 26.0, 0, 1)
        ring = np.exp(-((v - t - 0.012) / 0.013) ** 2) + 0.45 * np.exp(-((v - t - 0.05) / 0.045) ** 2)
        a = np.maximum(a, inside * 0.20 * s + ring * 0.62 * s)
    a *= 0.72 + 0.56 * (fine - 0.5) + 0.35 * (f - 0.5)
    rgb = rgb * (1.12 - 0.62 * np.clip(a * 1.3, 0, 1))[..., None]
    mould = np.clip((field(h, w, 14, 31, 3) - 0.68) * 9.0, 0, 1) * np.clip((v - 0.34) * 4.0, 0, 1) * (field(h, w, 120, 32) > 0.5)
    rgb = rgb * (1 - mould[..., None]) + np.array([0.045, 0.050, 0.042]) * mould[..., None]
    save("Damp", rgb, np.maximum(a, mould * 0.75))


def runs():
    w, h, r = 512, 1024, np.random.default_rng(14)
    a = np.zeros((h, w), np.float32)
    y = np.arange(h, dtype=np.float32)[:, None] / h
    for _ in range(46):
        c, l, s, k = r.random() * w, 0.25 + 0.75 * r.random() ** 1.5, 2.0 + 13.0 * r.random() ** 2, 0.18 + 0.5 * r.random()
        path = c + 5.0 * np.sin(np.arange(h) / (60 + 80 * r.random()) + r.random() * 6)[:, None]
        dx = np.arange(w)[None] - path
        t = np.clip(1.0 - y / l, 0, 1)
        a += k * np.exp(-(dx / s) ** 2) * t ** 0.6 * (0.6 + 0.4 * np.exp(-((np.abs(dx) - s) / 1.6) ** 2))
    a *= 0.55 + 0.9 * field(h, w, 22, 4, 3)
    a *= np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / 40.0, 0, 1)[None]
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = (0.17, 0.125, 0.075)
    save("Runs", rgb, np.clip(a, 0, 0.72))


def hands():
    """The foot of the picture is the side the hands came from."""
    w, h, k = 1536, 640, 2                                               # 1.24 mm a pixel
    r = np.random.default_rng(8)
    wipe, ridge = np.zeros((h * k, w * k), np.uint8), np.zeros((h * k, w * k), np.uint8)
    mm = k / 1.24

    def stroke(P, r0, r1, a0, a1):
        n = len(P)
        iw, ir = Image.new("L", (w * k, h * k), 0), Image.new("L", (w * k, h * k), 0)
        dw, dr = ImageDraw.Draw(iw), ImageDraw.Draw(ir)
        for i, (x, y) in enumerate(P):
            t = i / max(1, n - 1)
            rr, a = (r0 + (r1 - r0) * t) * mm * (0.92 + 0.16 * r.random()), a0 + (a1 - a0) * t
            dr.ellipse([x - rr - 2.2 * mm, y - rr - 1.0 * mm, x + rr + 2.2 * mm, y + rr + 1.0 * mm], fill=int(120 * a))
        for i, (x, y) in enumerate(P):
            t = i / max(1, n - 1)
            rr, a = (r0 + (r1 - r0) * t) * mm * (0.92 + 0.16 * r.random()), a0 + (a1 - a0) * t
            dw.ellipse([x - rr, y - rr, x + rr, y + rr], fill=int(255 * a))
        np.maximum(wipe, np.asarray(iw), out=wipe)
        np.maximum(ridge, np.asarray(ir), out=ridge)

    def hand(x, y, turn, slide, left):
        """A print whose palm is at x, y (mm), its fingers towards turn (degrees, 0 is up the picture), dragged back by slide mm along a slight curve."""
        a = np.radians(turn)
        u, v = np.array([np.sin(a), -np.cos(a)]), np.array([np.cos(a), np.sin(a)]) * (-1 if left else 1)
        o = np.array([x, y], float)
        at = lambda p, s: ((o + v * p[0] + u * p[1] - u * s + v * 0.00045 * s * s) * mm)
        for fx, ln, rad, sp in ((-34, 66, 9.4, 0.20), (-11, 78, 10.2, 0.04), (13, 73, 9.8, -0.10), (35, 56, 8.2, -0.26)):
            f = (fx - sp * ln * 0.5, 46 + ln)
            m = slide * (0.80 + 0.45 * r.random())
            stroke([at((fx + (f[0] - fx) * t, 46 + ln * t), 0) for t in np.linspace(0, 1, 26)], rad, rad * 0.9, 0.55, 0.75)
            stroke([at(f, s) for s in np.linspace(0, m, 140)], rad * 0.9, rad * 0.7, 0.80, 0.16)
        for px, py, rad in ((-20, 8, 20), (18, 6, 18), (24, 30, 14), (-26, 32, 13)):
            stroke([at((px, py), s) for s in np.linspace(0, slide * 0.5, 60)], rad, rad * 0.6, 0.34, 0.04)
    hand(640, 470, -14, 330, True)
    hand(890, 440, 12, 390, False)
    hand(1310, 560, 24, 170, False)
    stroke([(x * mm, (250 + 0.00052 * (x - 900) ** 2) * mm) for x in np.linspace(1010, 1560, 200)], 26, 17, 0.42, 0.05)      # a sleeve
    A = ndi.gaussian_filter(np.asarray(Image.fromarray(wipe).resize((w, h), Image.LANCZOS), np.float32) / 255.0, 1.6)
    R = ndi.gaussian_filter(np.asarray(Image.fromarray(ridge).resize((w, h), Image.LANCZOS), np.float32) / 255.0, 1.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    jx, jy = (field(h, w, 14, 51, 3) - 0.5) * 5.0, (field(h, w, 14, 52, 3) - 0.5) * 5.0
    A = ndi.map_coordinates(A, [yy + jy, xx + jx], order=1, mode="nearest")
    R = np.clip(ndi.map_coordinates(R, [yy + jy, xx + jx], order=1, mode="nearest") * 2.0 - A * 1.6, 0, 1)
    grain = field(h, w, 5, 53, 2)
    streaky = ndi.gaussian_filter(field(h, w, 5, 54, 2), (26, 0.6))                    # a finger does not take all of it
    streaky = np.clip(0.5 + (streaky - streaky.mean()) / (streaky.std() + 1e-6) * 0.22, 0, 1)
    A = np.clip(A * (0.35 + 0.5 * grain + 0.75 * streaky), 0, 1)
    R = np.clip(R * (0.25 + 0.9 * grain), 0, 0.6)
    crumb, lit = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for _ in range(420):
        x, y, s = r.random() * w, r.random() * h, 0.9 + 3.6 * r.random() ** 4
        x0, x1, y0, y1 = int(max(0, x - 7)), int(min(w, x + 8)), int(max(0, y - 7)), int(min(h, y + 8))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        dx, dy = xx[y0:y1, x0:x1] - x, (yy[y0:y1, x0:x1] - y) * (0.7 + 0.6 * r.random())
        d = np.clip((s - np.hypot(dx, dy)) * 1.6, 0, 1)
        lit[y0:y1, x0:x1] = np.where(d > crumb[y0:y1, x0:x1], 0.72 - 0.10 * dy / s, lit[y0:y1, x0:x1])
        crumb[y0:y1, x0:x1] = np.maximum(crumb[y0:y1, x0:x1], d)
    g = (R / np.maximum(A + R, 1e-4))[..., None]
    rgb = np.array([0.215, 0.140, 0.095], np.float32) * (1 - g) + np.array([0.66, 0.63, 0.57], np.float32) * g
    rgb = rgb * (1 - crumb[..., None]) + lit[..., None] * np.array([1.0, 0.965, 0.90], np.float32) * crumb[..., None]
    save("Hands", rgb, np.clip(np.maximum.reduce([A * 0.72, R * 0.6, crumb * 0.95]), 0, 1))


def felt():
    get = lambda k: np.asarray(Image.open(glob.glob(os.path.join(SRC, "tarred_gravel", "*_%s_*.jpg" % k))[0]).convert("RGB"), np.float32) / 255.0
    bc, arm, n = get("diff"), get("arm"), get("nor_dx")
    Image.fromarray((np.dstack([bc, arm[..., 1]]) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "T_Court_Felt_BC.png"))
    n[..., 1] = 1.0 - n[..., 1]                                          # to OpenGL like the others
    Image.fromarray((n * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "T_Court_Felt_N.png"))
    print("Felt", bc.shape)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (wall, ceil, star, damp, runs, hands, felt):
        fn()
