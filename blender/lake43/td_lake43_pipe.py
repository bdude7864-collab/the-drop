"""THE DROP - mission 4.3 "DW-3": Carrick's well pipe in the middle of the lake, and the thin one beside it.

  python3 blender/lake43/td_lake43_pipe.py [Near Far Thin Clamp Mesh]            writes export/lake43: SM_Lake43_Pipe, SM_Lake43_Thin and their textures

Frame of the mission, metres: x along the lake, y to the right of it, z up, the water at 0, the middle of the pipe at 0, 0. Pipe: 406 mm outside, z -9 to 34, welded out of lengths of 6 m. What he sees
from half a metre away (z -0.6 to 2.4) has a texture of its own (T_Lake43_Pipe, 2048 x 4096, about 0.7 mm); the rest lies length by length in the eight strips of T_Lake43_PipeFar. In both pictures the
middle column is the side that looks to where they come from (-x, y -0.4), left is left for them, the top is up. Thin: 60 mm, galvanised, its axis at x 0.55, cut off at z 1.62.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.environ.get("TD_LAKE43_OUT", os.path.join(ROOT, "export", "lake43"))
os.environ["TD_BELOW22_OUT"], os.environ["TD_KIT_PREFIX"] = OUT, "Lake43"
sys.path[:0] = [os.path.join(HERE, "..", d) for d in ("garage", "below22", "sump42")]

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import td_below22_kit as K  # noqa: E402  (it tells the workbench where to write, so it comes first)
import td_garage_lib as G  # noqa: E402

F = np.float32
rng = np.random.default_rng
TAU, PI = math.tau, math.pi
R = 203.0                                                            # mm
WELDS = 800.0 + 6000.0 * np.arange(-2, 7)
NEAR = (-600.0, 2400.0)
LOW, HIGH = -9000.0, 34000.0
RIMS = 2460.0 + 2860.0 * np.arange(12)                                # where the lake stood still and lime has grown
FACE = np.array([-1.0, -0.4]) / math.hypot(1.0, 0.4)                   # the side they come from
HAND = np.array([-FACE[1], FACE[0]]) * -1.0                           # what is on their right when they look at it


def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (np.asarray(b, F) - a) * t[..., None]


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - 0.055)


# ------------------------------------------------------------------ what is written on it
PX = 0.5                                                             # mm of a dot of the drawings


def font(size):
    return ImageFont.truetype(K.FIRA % "Bold", size)


def stencil():
    """DW-3 cut out of a sheet, letters 160 mm high, read from the top downwards: a picture over (metres along the pipe downwards, to the right), 1 where paint is."""
    H = int(160 / PX)
    im = Image.new("L", (int(820 / PX), int(300 / PX)), 0)
    d = ImageDraw.Draw(im)
    f = font(100)
    b = f.getbbox("D")
    f = font(int(100 * H / (b[3] - b[1])))
    x, top = int(60 / PX), int(70 / PX)
    for k, c in enumerate("DW-3"):
        b = f.getbbox(c)
        o = f.getbbox("D")
        d.text((x - b[0], top - o[1]), c, 255, font=f)
        w = b[2] - b[0]
        for cut in {"D": ((0.60, None),), "3": ((0.52, None),), "W": ((0.36, None), (0.68, None)), "-": ()}[c]:      # the bridges that hold the sheet together
            u = x + int(cut[0] * w)
            d.rectangle([u - int(4.2 / PX), top - 4, u + int(4.2 / PX), top + H + 4], 0)
        x += w + int(24 / PX)
    a = np.asarray(im, F) / 255.0
    a = a[:, : x + int(30 / PX)]
    soft = ndi.gaussian_filter(a, 1.6 / PX)                          # sprayed: its edge is soft, a little mist goes under the sheet
    mist = 0.10 * ndi.gaussian_filter(a, 9.0 / PX)
    a = np.clip(sm(0.30, 0.62, soft) + mist, 0, 1)
    return a, x                                                       # rows: across the pipe (letters' top is row 0 and looks to the right), columns: down the pipe


STROKES = {"-": [[(0.12, 0.52), (0.72, 0.50)]], "0": [[(0.52, 0.02), (0.20, 0.20), (0.12, 0.60), (0.34, 0.98), (0.68, 0.86), (0.84, 0.44), (0.66, 0.06), (0.46, 0.04)]],
           "1": [[(0.28, 0.24), (0.52, 0.02), (0.50, 0.50), (0.47, 0.99)]], "2": [[(0.16, 0.22), (0.42, 0.02), (0.76, 0.18), (0.62, 0.52), (0.14, 0.96), (0.82, 0.94)]],
           "3": [[(0.16, 0.12), (0.52, 0.02), (0.76, 0.22), (0.42, 0.46), (0.80, 0.70), (0.50, 0.98), (0.12, 0.88)]], "4": [[(0.60, 0.02), (0.14, 0.62), (0.88, 0.60)], [(0.62, 0.36), (0.58, 0.99)]],
           "5": [[(0.78, 0.04), (0.26, 0.05), (0.20, 0.44), (0.56, 0.40), (0.80, 0.64), (0.56, 0.96), (0.14, 0.92)]], "6": [[(0.68, 0.04), (0.28, 0.34), (0.16, 0.74), (0.44, 0.98), (0.78, 0.76), (0.54, 0.52), (0.20, 0.66)]],
           "7": [[(0.12, 0.05), (0.82, 0.04), (0.46, 0.50), (0.34, 0.99)]], "9": [[(0.78, 0.26), (0.46, 0.03), (0.16, 0.26), (0.40, 0.52), (0.76, 0.32), (0.66, 0.70), (0.42, 0.99)]]}


def brushed(text, high, wide, seed):
    """Figures put on with a brush, wide mm broad: a picture with 1 where paint is; two hairs' breadths out of true."""
    g = rng(seed)
    w = 0.64 * high
    im = np.zeros((int((high + 60) / PX), int((len(text) * w + 60) / PX)), F)
    x = 30.0
    for c in text:
        for line in STROKES[c]:
            p = np.array(line, float) + g.normal(0, 0.012, (len(line), 2))
            t = np.linspace(0, len(p) - 1, 60)
            q = np.stack([ndi.gaussian_filter1d(np.interp(t, np.arange(len(p)), p[:, k]), 1.6, mode="nearest") for k in range(2)], 1) * [w * 0.86, high] + [x, 30.0]
            for k in range(len(q) - 1):
                b = wide * (0.52 + 0.10 * math.sin(k * 0.21 + seed) - 0.12 * (k / 60.0) ** 3)
                cv2.line(im, tuple(int(v) for v in np.round(q[k] / PX * 16)), tuple(int(v) for v in np.round(q[k + 1] / PX * 16)), 1.0, max(1, int(round(2 * b / PX))), cv2.LINE_AA, 4)
        x += w * g.uniform(0.96, 1.04) * (0.80 if c in "1-" else 1.0)
    return im


def lay(img, row, col):
    return ndi.map_coordinates(img, [np.ravel(row), np.ravel(col)], order=1, mode="constant", cval=0.0).reshape(np.shape(row)).astype(F)


# ------------------------------------------------------------------ the steel
def steel(a, z, dot):
    """a: how far round (radians, 0 is their side, to their right positive), z: mm over the water; dot: mm of a dot of the picture. Gives height (mm), colour (linear), roughness."""
    P = np.stack([R * np.cos(a), R * np.sin(a), z], -1).reshape(-1, 3).astype(F)
    n = lambda cell, seed, o=3, s=(1, 1, 1): G.fbm(P * np.array(s, F), cell, seed, o).reshape(a.shape)      # noqa: E731
    fine = dot < 1.5
    n1, n2, n3, n4 = n(430, 1), n(95, 2), n(24, 3), n(7.5, 4, 3 if fine else 1)
    n5 = n(2.4, 5, 2) if fine else 0.0 * n4
    y = a * R
    off = z[..., None] - WELDS
    k = np.abs(off).argmin(-1)
    dz = np.take_along_axis(off, k[..., None], -1)[..., 0] + 1.1 * n(60, 6, 2)
    # mill scale: what the mill left on it, blue-grey, smooth, broken off in patches
    keep = 0.75 * n1 + 0.55 * n2 + 0.28 * n3 + 0.10 * n4 - 0.13 - 0.45 * np.exp(-(dz / 45.0) ** 2) - 0.16 * sm(1500, -200, z)
    scale = sm(0.00, 0.035, keep)
    brim = np.exp(-((keep + 0.03) / 0.045) ** 2)
    h = (0.34 * n3 + 0.20 * n4 + 0.10 * n5) * (1 - 0.85 * scale) + 0.30 * scale
    # blisters of rust
    c1, _, i1 = G.cells(P, 27.0, 11)
    c1, i1 = c1.reshape(a.shape), i1.reshape(a.shape)
    more = sm(-0.05, 0.45, n(300, 12) + 0.25 * sm(900, 0, z))
    r1 = 0.20 + 0.36 * ((i1 * 7.13) % 1)
    blister = np.sqrt(np.clip(1 - (c1 / r1) ** 2, 0, 1)) * (i1 < 0.10 + 0.55 * more) * (1 - 0.8 * scale)
    h += blister * (0.9 + 1.5 * ((i1 * 3.7) % 1)) * (0.75 + 0.35 * n4)
    # the seam that winds up it, as faint as it can be
    turn = 640.0
    w = (z - turn * a / TAU) % turn
    w = np.minimum(w, turn - w)
    h += 0.45 * np.exp(-(w / 6.5) ** 2)
    # the welds: laid on by hand, a scale at every stop, spatter round them
    bead = np.sqrt(np.clip(1 - (dz / (6.6 + 0.9 * n(35, 7, 2))) ** 2, 0, 1))
    ripple = 0.5 + 0.5 * np.cos(TAU * (y / 5.6 - 0.35 * (dz / 6.0) ** 2 + 0.35 * n(40, 8, 2)))
    h = np.maximum(h, bead * (2.9 + 0.75 * ripple + 0.5 * n(18, 9, 2))) - 0.35 * np.exp(-((np.abs(dz) - 8.2) / 1.3) ** 2)
    c2, _, i2 = G.cells(P, 15.0, 13)
    c2, i2 = c2.reshape(a.shape), i2.reshape(a.shape)
    drop = np.sqrt(np.clip(1 - (c2 / 0.15) ** 2, 0, 1)) * (i2 < 0.30 * np.exp(-(dz / 48.0) ** 2))
    h += 1.1 * drop
    # colour: black-brown, browner where it is thick, orange where the scale has just come off
    t = sm(-0.45, 0.55, n2 + 0.7 * n3 + 0.35 * n4)
    col = mix(np.broadcast_to(np.array([0.036, 0.025, 0.019], F), a.shape + (3,)).copy(), (0.092, 0.050, 0.029), t)
    col = mix(col, (0.138, 0.066, 0.030), 0.72 * sm(0.18, 0.60, 0.8 * n3 + 0.6 * n4 + 0.35 * n5 + 0.25 * n1))
    col = mix(col, (0.195, 0.090, 0.035), 0.62 * brim * (0.5 + 0.7 * sm(-0.2, 0.4, n4)))
    col = mix(col, (0.150, 0.066, 0.027), 0.8 * blister * (0.6 + 0.6 * n4))
    col = mix(col, np.array([0.040, 0.041, 0.045], F), 0.90 * scale * (0.80 + 0.35 * n4))
    col = mix(col, (0.066, 0.042, 0.030), 0.85 * np.clip(bead * 1.4, 0, 1))
    rough = 0.90 - 0.24 * scale + 0.05 * n4
    # what runs down from the welds
    u = np.stack([R * np.cos(a), R * np.sin(a), 0.035 * z], -1).reshape(-1, 3).astype(F)
    s1, s2 = G.fbm(u, 26.0, 21, 3).reshape(a.shape), G.fbm(u, 9.0, 22, 2).reshape(a.shape)
    below = WELDS - z[..., None]
    below = np.where(below > 0, below, 1e6).min(-1)
    long_ = 160 + 900 * sm(-0.1, 0.7, G.fbm(np.stack([y, 0 * y, 0 * y + 7000.0 * np.floor((z - 800.0) / 6000.0)], -1).reshape(-1, 3).astype(F), 55.0, 23, 2).reshape(a.shape))
    run = sm(0.02, 0.45, 0.75 * s1 + 0.45 * s2 + 0.10) * np.exp(-(below / long_) ** 1.4) * sm(2.0, 14.0, below)
    col = mix(col, (0.270, 0.118, 0.036), 0.80 * run * (0.75 + 0.35 * n4))
    rough = rough + (0.92 - rough) * run
    h += 0.16 * run * (1 + n4)
    # what is written on it
    paint, white = np.zeros_like(a), np.zeros_like(a)
    if z.max() > 1000 and z.min() < 2000:
        img, end = stencil()
        mid, half = 1550.0, end * PX / 2
        c, r = (mid + half - z) / PX, ((70 + 80) - y) / PX               # columns run down the pipe, the letters' tops look to the right
        paint = lay(img, r, c)
        for at, x, L in ((0.20, -58.0, 95.0), (0.66, -71.0, 140.0)):      # two runs of paint
            q = z - (mid + half - at * 2 * half)
            wide = 2.3 + 1.7 * np.exp(-((q + L) / 7.0) ** 2) - 0.6 * sm(-L, 0, q)
            paint = np.maximum(paint, 0.95 * sm(wide + 0.5, wide - 0.5, np.abs(y - x + 1.5 * np.sin(q / 21.0))) * sm(-L - 4.0, -L + 1.0, q) * sm(6.0, -2.0, q))
    for zn, text, high, seed in [(1158.0, "-161", 52.0, 31)] + [(float(w_) + 1500.0, "-%d" % (161 - 6 * (i - 2)), 92.0, 32 + i) for i, w_ in enumerate(WELDS) if i not in (0, 2)]:
        if z.max() < zn - 100 or z.min() > zn + 100:
            continue
        img = brushed(text, high, 0.16 * high, seed)
        tilt = 0.03 * math.sin(seed)
        white = np.maximum(white, lay(img, ((zn + high / 2 + 30) - z - tilt * y) / PX, (y + img.shape[1] * PX / 2) / PX))
    hold = sm(-0.42, -0.05, 0.55 * n3 + 0.45 * n4 + 0.30 * n5 + 0.20 - 0.75 * blister + 0.35 * scale - 0.25 * run)
    for k_, colour, wear in ((paint, (0.500, 0.315, 0.032), 0.86), (white, (0.560, 0.545, 0.490), 0.80)):
        on = k_ * hold * wear
        col = mix(col, np.array(colour, F), on * (0.86 + 0.18 * n3 + 0.10 * n4).clip(0, 1))
        rough = rough + (0.72 - rough) * on
        h += 0.10 * on
    # lime where the water stood for two days
    d = np.abs(z[..., None] - RIMS).min(-1)
    up = (z[..., None] - RIMS)
    lime = np.exp(-((d + 5 * n3) / 15.0) ** 2) + 0.55 * np.exp(np.minimum(np.where(up < 0, up, -1e6).max(-1), 0) / 150.0) * sm(0.10, 0.50, s1 + 0.4 * s2)
    lime = np.clip(lime * (0.55 + 0.7 * n2 + 0.5 * n4), 0, 1) * (z > 1500)
    col = mix(col, (0.375, 0.345, 0.290), 0.80 * lime)
    h += 0.7 * lime * (0.7 + 0.5 * n4)
    # the lake has gone down past it: a breath of grey mud everywhere, wet over the water, a coat of it under it
    wash = np.clip(0.10 + 0.26 * n1 + 0.20 * s1, 0, 0.45)
    col = mix(col, (0.128, 0.118, 0.100), wash * (1 - 0.5 * np.clip(paint + white, 0, 1)))
    damp = sm(260.0, 20.0, z + 60 * n2) * sm(-6, 2, z)
    col *= (1 - 0.42 * damp)[..., None]
    rough = rough + (0.52 - rough) * damp * 0.8
    under = sm(3.0, -14.0, z + 8 * n3)
    coat = under * np.clip(0.74 + 0.30 * n2 + 0.18 * n4, 0, 0.96)
    col = mix(col, (0.105, 0.102, 0.090), coat)
    rough = rough + (0.93 - rough) * coat
    h = h * (1 - 0.45 * coat) + 0.25 * coat
    return h, col, np.clip(rough, 0.4, 1.0)


def picture(name, h, col, rough, mx, my, metal=None, ao_mm=2.2, wrap=True):
    """h in mm, dots of mx by my mm; the normal's green looks up in the picture."""
    m = "wrap" if wrap else "edge"
    q = np.pad(h, ((2, 2), (2, 2)), mode="edge")
    q[2:-2, :2], q[2:-2, -2:] = (h[:, -2:], h[:, :2]) if m == "wrap" else (h[:, :1], h[:, -1:])
    gx, gy = (q[2:-2, 3:-1] - q[2:-2, 1:-3]) / (2 * mx), (q[3:-1, 2:-2] - q[1:-3, 2:-2]) / (2 * my)
    n = np.stack([-gx, gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ao = np.ones_like(h)
    for s, w in ((1.2, 0.45), (5.0, 0.40)):
        b = cv2.GaussianBlur(h.astype(F), (0, 0), max(s / mx, 0.6), sigmaY=max(s / my, 0.6))
        ao -= w * np.clip((b - h) / ao_mm, 0, 1)
    os.makedirs(OUT, exist_ok=True)
    w = lambda k, a: cv2.imwrite(os.path.join(OUT, "T_Lake43_%s_%s.png" % (name, k)), (np.clip(a[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 6])      # noqa: E731
    w("BC", srgb(col))
    w("N", n * 0.5 + 0.5)
    w("ORM", np.stack([np.clip(ao, 0.15, 1), rough, np.zeros_like(rough) if metal is None else metal], -1))
    print("T_Lake43_%s: %d x %d, %.2f by %.2f mm a dot, relief %.1f to %.1f mm" % (name, h.shape[1], h.shape[0], mx, my, h.min(), h.max()), flush=True)


def sheet(z0, z1, W, H):
    a = ((np.arange(W) + 0.5) / W - 0.5) * TAU
    z = z1 - (np.arange(H) + 0.5) / H * (z1 - z0)
    out = [np.empty((H, W), F), np.empty((H, W, 3), F), np.empty((H, W), F)]
    for i in range(0, H, 512):                                       # in bands: this machine is small
        A, Z = np.meshgrid(a, z[i:i + 512])
        for o, v in zip(out, steel(A, Z, TAU * R / W)):
            o[i:i + 512] = v
    return out


def near():
    W, H = 2048, 4096
    picture("Pipe", *sheet(*NEAR, W, H), TAU * R / W, (NEAR[1] - NEAR[0]) / H)


STRIPS = 8


def far():
    W, H = 512, 2048
    parts = [sheet(float(WELDS[0] + 6000.0 * i), float(WELDS[0] + 6000.0 * (i + 1)), W, H) for i in range(STRIPS)]
    mx, my = TAU * R / W, 6000.0 / H
    picture("PipeFar", *[np.concatenate([p[k] for p in parts], 1) for k in range(3)], mx, my, wrap=False)


# ------------------------------------------------------------------ the shapes
def zinc(u, z, seed, end):
    """The thin pipe's skin: dull zinc gone white and grey. end: the piece above its cut, that has hung in the water."""
    P = np.stack([30.0 * np.cos(u), 30.0 * np.sin(u), z], -1).reshape(-1, 3).astype(F)
    n = lambda cell, s, o=3, k=(1, 1, 1): G.fbm(P * np.array(k, F), cell, seed + s, o).reshape(u.shape)      # noqa: E731
    n1, n2, n3, n4 = n(220, 1, 3, (1, 1, 0.6)), n(38, 2), n(9, 3), n(2.6, 4, 2)
    run = n(16, 5, 3, (1, 1, 0.04))
    c, _, i = G.cells(P, 13.0, seed + 6)
    spangle = ((i.reshape(u.shape) * 5.3) % 1 - 0.5)
    col = mix(np.broadcast_to(np.array([0.175, 0.178, 0.176], F), u.shape + (3,)).copy(), (0.235, 0.238, 0.232), np.clip(0.5 + 0.35 * spangle + 0.5 * n2, 0, 1))
    white = sm(0.05, 0.50, 0.6 * n2 + 0.55 * n3 + 0.3 * n1 + 0.10) * 0.55
    col = mix(col, (0.320, 0.316, 0.296), white)
    rust = sm(0.36, 0.62, 0.7 * n1 + 0.5 * n3 + 0.25 * n4)
    col = mix(col, (0.170, 0.080, 0.032), 0.75 * rust)
    col = mix(col, (0.120, 0.110, 0.094), np.clip(0.22 + 0.45 * run + 0.25 * n1, 0, 0.7))
    h = 0.05 * n3 + 0.04 * n4 + 0.12 * white + 0.10 * rust * (1 + n4)
    rough, metal = 0.62 + 0.22 * white + 0.14 * rust + 0.05 * n3, np.clip(0.55 - 0.6 * white - 0.6 * rust - 0.25 * sm(-0.2, 0.4, run), 0, 1)
    if end:
        d = z - 1620.0
        cut = sm(5.0, 1.0, d + 1.2 * n3)                              # sawn: bright once, brown now
        col = mix(col, (0.200, 0.092, 0.034), np.clip(cut + 0.8 * sm(60, 0, d) * sm(-0.1, 0.4, n3 + run), 0, 1))
        crust = np.clip(sm(260, 30, d + 110 * n2) * (0.65 + 0.9 * n3 + 0.4 * n2), 0, 1)
        col = mix(col, (0.285, 0.258, 0.212), 0.82 * crust)
        h += 0.9 * crust * (0.7 + 0.5 * n4)
        rough, metal = rough + (0.90 - rough) * np.maximum(crust, cut), metal * (1 - np.maximum(crust, cut))
    return h, col, np.clip(rough, 0.3, 1), metal


def thin_picture():
    """Left half: the lowest 1.5 m; right half: 1.5 m that are laid again and again, every second time upside down."""
    W, H = 256, 2048
    u = (np.arange(W) + 0.5) / W * TAU
    z = 1620.0 + 1500.0 * (1 - (np.arange(H) + 0.5) / H)
    U, Z = np.meshgrid(u, z)
    A, B = zinc(U, Z, 60, True), zinc(U, Z, 80, False)
    picture("Thin", np.concatenate([A[0], B[0]], 1), np.concatenate([A[1], B[1]], 1), np.concatenate([A[2], B[2]], 1), TAU * 30 / W, 1500.0 / H, metal=np.concatenate([A[3], B[3]], 1), ao_mm=1.0, wrap=False)


CLAMPS = 2300.0 + 6000.0 * np.arange(6)


def clamp(m):
    """What holds the thin pipe: a band round the big one, an arm, a plate, a U-bolt. Its middle at z 0. The workbench's frame: millimetres, Unreal's y is -y."""
    k = dict(obj="Clamp", dens=1.4)
    q = np.linspace(0, TAU, 97)
    m.lathe("band", [(R + 0.6, -25), (R + 5.0, -25), (R + 5.6, -24.2), (R + 5.6, 24.2), (R + 5.0, 25), (R + 0.6, 25)], 96, smooth=40, **k)
    for s in (-1, 1):                                                # its two halves are drawn together with a bolt on either side
        for t in (-1, 1):
            m.box("band", (t * 7.5, s * (R + 24), 0), (5, 42, 50), 1.2, seg=2, **k)
        X_ = G.rot((0, 1, 0), 90)
        m.lathe("bolt", [(0.01, -20), (9.2, -20), (9.8, -19), (9.8, -13.2), (9.2, -12.4), (5.2, -12.2), (5.0, 26), (0.01, 26.5)], 24, X_, np.array([0, s * (R + 28), 0.0]), smooth=30, **k)
        m.lathe("bolt", [(5.2, 10.4), (9.6, 10.4), (9.8, 11), (9.8, 18), (9.2, 18.6), (5.2, 18.6)], 6, X_, np.array([0, s * (R + 28), 0.0]), smooth=20, **k)
    m.box("arm", ((R + 512) / 2 + 2, 0, 0), (512 - R - 2, 6, 50), 1.0, seg=3, **k)
    m.box("arm", (514.5, 0, 0), (5, 96, 56), 1.4, seg=3, **k)
    p = np.concatenate([[(474, -34.6), (500, -34.6), (530, -34.6)], np.stack([550 + 34.6 * np.sin(np.linspace(0, PI, 25)), -34.6 * np.cos(np.linspace(0, PI, 25))], 1), [(530, 34.6), (500, 34.6), (474, 34.6)]])
    m.tube("bolt", np.column_stack([p, 0 * p[:, 0] + 3 * np.sin(np.linspace(0, PI, len(p)))]), 4.0, 12, **k)
    for s in (-1, 1):
        X_ = G.rot((0, 1, 0), 90)
        m.lathe("bolt", [(4.2, -9.5), (7.6, -9.5), (7.8, -9), (7.8, -3), (7.4, -2.5), (4.2, -2.5)], 6, X_, np.array([512, s * 34.6, 0.0]), smooth=20, **k)
        m.lathe("bolt", [(4.2, -2.3), (9.5, -2.3), (9.7, -1.0), (4.2, -0.8)], 20, X_, np.array([512, s * 34.6, 0.0]), smooth=40, **k)
    # weld of arm and band, and of arm and plate
    for x, s in ((R + 7.5, 1), (R + 7.5, -1), (510.5, 1), (510.5, -1)):
        z = np.linspace(-24, 24, 25)
        m.tube("weld", np.stack([x + 0 * z, s * 4.2 + 0.4 * np.sin(z * 1.3), z], 1), 2.6 + 0.35 * np.sin(z * 1.7 + s), 8, **k)


def clamp_all():
    m = G.Mesh()
    clamp(m)
    A = G.Atlas(m, 1024, 1024, rays=40, far=26.0, name="Clamp")
    P = A.p
    f = lambda c, s, o=3: G.fbm(P, c, s, o)      # noqa: E731
    n1, n2, n3 = f(60, 91), f(14, 92), f(3.2, 93, 2)
    zc = sm(-0.55, 0.10, n1 + 0.5 * n2 + 0.10)
    A.lay(np.ones(len(P), F), (0.060, 0.036, 0.024), 0.90, 0.0)
    A.lay(sm(0.0, 0.5, n2 + 0.5 * n3), (0.170, 0.078, 0.031), 0.92)
    A.lay(zc * (1 - 0.9 * A.on("weld")), (0.205, 0.206, 0.200), 0.66, 0.45)
    A.lay(sm(0.10, 0.55, n2 + 0.4 * n3) * zc * 0.6, (0.390, 0.380, 0.350), 0.86, 0.0)
    A.lay(sm(0.55, 0.05, A.ao) * 0.8, (0.140, 0.066, 0.029), 0.93, 0.0)
    A.lay(np.clip(0.30 + 0.4 * n1, 0, 0.6), (0.118, 0.108, 0.092), 0.92, 0.0)
    A.h += 0.10 * n2 + 0.07 * n3
    K.save(A, "Clamp")
    return A


def meshes():
    import td_sump42_rock as X
    E = np.array([[FACE[0], FACE[1], 0], [HAND[0], HAND[1], 0], [0, 0, 1.0]])
    n = 128
    a = (np.arange(n + 1) / n - 0.5) * TAU
    w = np.concatenate([[-14, -11], np.arange(-9, 9.1, 1.5), [11, 14]])

    def rings(z0, z1, step):
        z = np.arange(z0, z1 + 1, step)
        z = np.append(z, z1) if z[-1] < z1 else z
        for k in WELDS:
            if z0 - 20 < k < z1 + 20:
                z = z[np.abs(z - k) > 16]
                z = np.concatenate([z, (k + w)[(k + w >= z0) & (k + w <= z1)]])
        return np.unique(np.round(z, 3))

    def shell(z, uv):
        A, Z = np.meshgrid(a, z, indexing="ij")
        d = np.abs(Z[..., None] - WELDS).min(-1)
        p = np.stack([R * np.cos(A), R * np.sin(A), Z], -1).reshape(-1, 3).astype(F)
        r = R + np.sqrt(np.clip(1 - (d / 7.0) ** 2, 0, 1)) * (2.6 + 0.9 * G.fbm(p, 16.0, 9, 2).reshape(A.shape))
        P = np.stack([r * np.cos(A), r * np.sin(A), Z], -1) * 0.001 @ E
        N = np.stack([np.cos(A), np.sin(A), 0 * A], -1)
        N[..., 2] = -np.gradient(r, z, axis=1)
        N = X.unit(N) @ E
        T = np.concatenate([(lambda i, j, m: np.stack([np.concatenate([i * m + j, i * m + j]), np.concatenate([(i + 1) * m + j, (i + 1) * m + j + 1]), np.concatenate([(i + 1) * m + j + 1, i * m + j + 1])], 1))(*(q.ravel() for q in np.meshgrid(np.arange(n), np.arange(len(z) - 1), indexing="ij")), len(z))])
        f = np.cross(P.reshape(-1, 3)[T[0, 1]] - P.reshape(-1, 3)[T[0, 0]], P.reshape(-1, 3)[T[0, 2]] - P.reshape(-1, 3)[T[0, 0]])
        if f @ N.reshape(-1, 3)[T[0, 0]] < 0:
            T = T[:, ::-1]
        return dict(V=P.reshape(-1, 3), T=T, N=N.reshape(-1, 3), uv=uv(A, Z).reshape(-1, 2))
    parts = [dict(shell(rings(*NEAR, 30.0), lambda A, Z: np.stack([A / TAU + 0.5, (NEAR[1] - Z) / (NEAR[1] - NEAR[0])], -1)), mat="Pipe")]
    for i in range(STRIPS):
        b = float(WELDS[0] + 6000.0 * i)
        for z0, z1 in ((max(b, LOW), min(b + 6000.0, NEAR[0])), (max(b, NEAR[1]), min(b + 6000.0, HIGH))):
            if z1 - z0 > 1:
                e = 0.6 / (STRIPS * 512)
                parts.append(dict(shell(rings(z0, z1, 500.0), lambda A, Z, i=i, b=b: np.stack([(i + np.clip(A / TAU + 0.5, e * STRIPS, 1 - e * STRIPS)) / STRIPS, (b + 6000.0 - Z) / 6000.0], -1)), mat="PipeFar"))
    # closed below
    c = np.concatenate([[[0, 0, LOW]], np.stack([R * np.cos(a[:-1]), R * np.sin(a[:-1]), 0 * a[:-1] + LOW], 1)]) * 0.001 @ E
    T = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
    f = np.cross(c[T[0, 1]] - c[0], c[T[0, 2]] - c[0])
    parts.append(dict(V=c, T=T if f[2] < 0 else T[:, ::-1], N=np.tile([0, 0, -1.0], (n + 1, 1)), uv=np.tile([0.5 / 8, 0.9], (n + 1, 1)), mat="PipeFar"))
    write("Pipe", parts)
    # the thin one
    g, n = rng(5), 48
    u = np.arange(n + 1) / n * TAU
    parts = []
    j = 0.7 * np.interp(u, u, ndi.gaussian_filter1d(np.append(q := g.normal(0, 1, n), q[0]), 1.0, mode="wrap"))
    j[-1] = j[0]
    zs = 1620.0 + 1500.0 * np.arange(0, 23)
    zs = np.append(zs[zs < HIGH], HIGH)

    def skin(rows, inward=False, half=0, uvv=None):
        """rows: (radius, z) where both may change round it"""
        P = np.stack([np.stack([r * np.cos(u), r * np.sin(u), z + 0 * u], -1) for r, z in rows], 1)
        V = P.reshape(-1, 3) * 0.001 + [0.55, 0, 0]
        m = len(rows)
        i, k = (q.ravel() for q in np.meshgrid(np.arange(n), np.arange(m - 1), indexing="ij"))
        T = np.stack([np.concatenate([i * m + k, i * m + k]), np.concatenate([(i + 1) * m + k, (i + 1) * m + k + 1]), np.concatenate([(i + 1) * m + k + 1, i * m + k + 1])], 1)
        N = X.unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))).reshape(-1, 3)
        N = np.where(np.isfinite(N), N, 0)
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        c = V[T].mean(1) - [0.55, 0, 0]
        s = (fn[:, :2] * c[:, :2]).sum() * (-1 if inward else 1)
        if inward == "end":
            s = -fn[:, 2].sum()
        if s < 0:
            T = T[:, ::-1]
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        acc = np.zeros_like(V)
        for q in range(3):
            np.add.at(acc, T[:, q], fn)
        N = X.unit(acc)
        N[:m] = N[-m:] = X.unit(N[:m] + N[-m:])
        uv = np.stack([np.repeat(half * 0.5 + 0.5 * np.clip(u / TAU, 0.004, 0.996), m), np.tile(uvv, n + 1)], 1)
        parts.append(dict(V=V, T=T, N=N, uv=uv, mat="Thin"))
    for i, (z0, z1) in enumerate(zip(zs[:-1], zs[1:])):
        v = np.array([1.0, 1 - (z1 - z0) / 1500.0]) * 0.998 + 0.001
        if i == 0:
            skin([(30.0 + 0.5 + 0.35 * j, 1620.0 + 0.6 * j), (30.0, 1622.5), (30.0, 1700.0), (30.0, 2300.0), (30.0, z1)], half=0, uvv=np.array([1.0, 0.9983, 0.9466, 0.5466, 0.0]) * 0.998 + 0.001)
        else:
            skin([(30.0, z0), (30.0, z1)], half=1, uvv=v if i % 2 else 1 - v)
    skin([(30.5 + 0.35 * j, 1620.0 + 0.6 * j), (27.0 - 0.3 * j, 1620.2 + 0.5 * j)], inward="end", half=0, uvv=np.array([0.9985, 0.9965]))
    skin([(27.0 - 0.3 * j, 1620.2 + 0.5 * j), (26.8, 1624.0), (26.8, 1680.0), (26.8, 2100.0)], inward=True, half=0, uvv=np.array([0.998, 0.995, 0.96, 0.70]))
    A = clamp_all()
    P, N, T, U = A.object_data("Clamp") if hasattr(A, "object_data") else unpacked(A)
    for zc in CLAMPS:
        parts.append(dict(V=P * [0.001, -0.001, 0.001] + [0, 0, zc * 0.001], T=T[:, ::-1], N=N * [1, -1, 1], uv=np.stack([U[:, 0], 1 - U[:, 1]], 1), mat="Clamp"))
    write("Thin", parts)


def unpacked(A):
    """The workbench's islands as points (one for each corner of each triangle)."""
    bpy = G.bpy_()
    ob = A.object("Clamp", "Clamp_", None, 1.0)
    me = ob.data
    k = len(me.loops)
    L, co, nn, uv = np.empty(k, np.int32), np.empty(3 * len(me.vertices), F), np.empty(3 * k, F), np.empty(2 * k, F)
    me.loops.foreach_get("vertex_index", L)
    me.vertices.foreach_get("co", co)
    me.corner_normals.foreach_get("vector", nn)
    me.uv_layers[0].data.foreach_get("uv", uv)
    bpy.data.objects.remove(ob)
    return co.reshape(-1, 3)[L].astype(float), nn.reshape(-1, 3).astype(float), np.arange(k).reshape(-1, 3), uv.reshape(-1, 2).astype(float)


def write(name, parts, fine=True):
    """parts: V in metres in Unreal's axes, T that look out by the rule of the right hand, N, uv as Unreal shall read it, col (optional), mat: the slot. fine=False: rounded to what one can see from
    twenty metres, which makes the file a third smaller."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = np.cumsum([0] + [len(p["V"]) for p in parts])
    V = np.concatenate([p["V"] for p in parts]) * [1.0, -1.0, 1.0]
    T = np.concatenate([p["T"] + k for p, k in zip(parts, o)])[:, ::-1].astype(np.int32)
    N = np.concatenate([p["N"] for p in parts]) * [1.0, -1.0, 1.0]
    if not fine:
        V, N = np.round(V * 1000) / 1000, np.round(N * 100) / 100
    ok = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-12
    mats = list(dict.fromkeys(p["mat"] for p in parts))
    mi = np.concatenate([np.full(len(p["T"]), mats.index(p["mat"])) for p in parts]).astype(np.int32)[ok]
    T = T[ok]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(F).ravel())
    me.loops.add(3 * len(T))
    me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.update(calc_edges=True)
    U = np.concatenate([p["uv"] for p in parts]).astype(float)
    U = U if fine else np.round(U * 2048) / 2048
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([U[:, 0], 1 - U[:, 1]], 1)[T.ravel()].astype(F).ravel())
    if any("col" in p for p in parts):
        c = np.concatenate([p.get("col", np.ones((len(p["V"]), 4))) for p in parts])
        c = c if fine else np.round(np.clip(c, 0, 1) * 32) / 32
        me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER").data.foreach_set("color", np.clip(c, 0, 1)[T.ravel()].astype(F).ravel())
    for m in mats:
        me.materials.append(bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", mi)
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    ob = bpy.data.objects.new("SM_Lake43_" + name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(OUT, exist_ok=True)
    f = os.path.join(OUT, "SM_Lake43_%s.fbx" % name)
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR", path_mode="STRIP")
    lo, hi = V.min(0), V.max(0)
    print("SM_Lake43_%s: %d triangles, %s, x %.3f to %.3f, y %.3f to %.3f, z %.2f to %.2f m, %.1f MB" % (name, len(T), mats, lo[0], hi[0], -hi[1], -lo[1], lo[2], hi[2], os.path.getsize(f) / 1e6), flush=True)
    if os.environ.get("TD_LAKE43_KEEP"):
        np.savez(os.path.join(os.environ["TD_LAKE43_KEEP"], name + ".npz"), V=(V * [1, -1, 1]).astype(F), T=T[:, ::-1], N=(N * [1, -1, 1]).astype(F), uv=U.astype(F), mat=mi, mats=np.array(mats), col=np.concatenate([p.get("col", np.ones((len(p["V"]), 4))) for p in parts]).astype(F))


if __name__ == "__main__":
    which = sys.argv[1:] or ["Near", "Far", "Thin", "Mesh"]
    if "Near" in which:
        near()
    if "Far" in which:
        far()
    if "Thin" in which:
        thin_picture()
    if "Mesh" in which:
        meshes()
