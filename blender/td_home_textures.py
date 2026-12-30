# THE DROP - the textures of the homes in the hanging block: sixteen real domestic wallpapers, wall tiles, floor coverings,
# cloth, wood, a grunge mask and a sheet of pictures, all drawn in code. Needs numpy, scipy and Pillow (any Python; not
# Blender's own):
#   python td_home_textures.py [out folder, default export/home/tex] [name ...]
# Every tile repeats without a seam. A wallpaper tile is one roll wide (0.53 m), its left edge carries the butt joint
# between two drops. _BC files are sRGB colour, _N tangent normals (OpenGL, +Y up; td_ue_rooms.py flips green on import),
# T_Home_Grunge is a linear mask: R broad stains, G runs down the wall, B fine speckle, all about 0.5 on average.
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024          # final size
K = 2             # drawn this many times larger
FONTS = ["C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


# ------------------------------------------------------------------ noise and helpers
def spectral(n, beta, seed, stretch=(1.0, 1.0)):
    """Seamless 1/f^beta noise, 0..1 with mean 0.5."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((n, n)))
    ky = np.fft.fftfreq(n)[:, None] * n * stretch[1]
    kx = np.fft.fftfreq(n)[None, :] * n * stretch[0]
    k = np.sqrt(kx * kx + ky * ky)
    k[0, 0] = 1.0
    a = np.real(np.fft.ifft2(f / k ** beta))
    a = (a - a.mean()) / (a.std() + 1e-9)
    return np.clip(0.5 + a / 6.0, 0, 1)


def normal_from(h, strength):
    """Tangent-space normal (OpenGL) of a seamless height field; strength in pixels of height."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(np.uint8(np.clip(n * 0.5 + 0.5, 0, 1) * 255 + 0.5))


def arr(img):
    return np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0


def img(a):
    return Image.fromarray(np.uint8(np.clip(a, 0, 1) * 255 + 0.5))


def hexc(s, a=255):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + ((c[3],) if len(c) > 3 else (255,))


def bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


class Tile:
    """A seamless sheet: motifs are pasted with wrap-around."""

    def __init__(self, ground, w=S, h=S):
        self.w, self.h = w * K, h * K
        self.im = Image.new("RGBA", (self.w, self.h), hexc(ground))

    def paste(self, m, cx, cy, rot=0.0, sc=1.0):
        """m: RGBA motif; cx, cy: its middle as a share of the tile."""
        if sc != 1.0:
            m = m.resize((max(1, int(m.width * sc)), max(1, int(m.height * sc))), Image.LANCZOS)
        if rot:
            m = m.rotate(rot, expand=True, resample=Image.BICUBIC)
        x, y = int(cx * self.w - m.width / 2), int(cy * self.h - m.height / 2)
        for ox in (-self.w, 0, self.w):
            for oy in (-self.h, 0, self.h):
                px, py = x + ox, y + oy
                if px < self.w and py < self.h and px + m.width > 0 and py + m.height > 0:
                    lay = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
                    lay.paste(m, (px, py))
                    self.im = Image.alpha_composite(self.im, lay)

    def out(self, seam=True, grain=0.035, seed=1, mottle=0.04):
        a = arr(self.im.resize((self.w // K, self.h // K), Image.LANCZOS))
        h, w = a.shape[:2]
        n = max(h, w)
        fine = spectral(n, 0.4, seed)[:h, :w]
        big = spectral(n, 1.6, seed + 1)[:h, :w]
        a = a * (1.0 + (fine - 0.5) * grain * 4)[..., None] * (1.0 + (big - 0.5) * mottle * 4)[..., None]
        if seam:                               # the butt joint: a hair of shadow, its edges a little scuffed
            a[:, 0:2] *= 0.72
            a[:, 2:4] *= 1.05
            a[:, -2:] *= 0.94
        return img(a)


def canvas(px):
    m = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    return m, ImageDraw.Draw(m)


def leaf(d, x, y, ang, ln, wd, col, vein=None):
    """A pointed leaf from its stalk at (x, y)."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for i in range(13):
        t = i / 12
        pts.append((t * ln, wd * 0.5 * math.sin(math.pi * t ** 0.8)))
    for i in range(12, -1, -1):
        t = i / 12
        pts.append((t * ln, -wd * 0.5 * math.sin(math.pi * t ** 0.8)))
    d.polygon([(x + a * ca - b * sa, y + a * sa + b * ca) for a, b in pts], fill=col)
    if vein:
        d.line([(x, y), (x + ln * 0.92 * ca, y + ln * 0.92 * sa)], fill=vein, width=max(2, int(wd * 0.06)))


def rose(px, cols, leafc):
    m, d = canvas(px)
    c, r = px / 2, px * 0.2
    for a, ln in ((0.5, 0.42), (2.5, 0.4), (-1.0, 0.36), (4.0, 0.4)):
        leaf(d, c + math.cos(a) * r * 0.7, c + math.sin(a) * r * 0.7, a, px * ln * 0.62, px * 0.15, leafc, shade(leafc, 0.72))
    for i in range(6):                       # outer petals
        a = i * math.pi / 3 + 0.3
        x, y = c + math.cos(a) * r * 0.55, c + math.sin(a) * r * 0.55
        d.ellipse([x - r * 0.62, y - r * 0.62, x + r * 0.62, y + r * 0.62], fill=cols[i % 2])
    for k, (rr, ci) in enumerate(((0.78, 2), (0.58, 1), (0.4, 3), (0.22, 2))):
        ox, oy = math.cos(k * 2.1) * r * 0.1, math.sin(k * 2.1) * r * 0.1
        d.ellipse([c + ox - r * rr, c + oy - r * rr, c + ox + r * rr, c + oy + r * rr], fill=cols[ci % len(cols)])
    return m


def daisy(px, petal, centre, n=9, wide=0.5):
    m, d = canvas(px)
    c = px / 2
    one, od = canvas(px)
    od.ellipse([c - px * 0.5 * wide / n * 2.2, px * 0.03, c + px * 0.5 * wide / n * 2.2, c * 0.98], fill=petal)
    od.line([(c, px * 0.12), (c, c * 0.9)], fill=shade(petal, 0.86), width=max(2, px // 120))
    for i in range(n):
        m.alpha_composite(one.rotate(360.0 * i / n, resample=Image.BICUBIC))
    d = ImageDraw.Draw(m)
    r = px * 0.12
    d.ellipse([c - r, c - r, c + r, c + r], fill=centre)
    d.ellipse([c - r * 0.55, c - r * 0.55, c + r * 0.55, c + r * 0.55], fill=shade(centre, 0.8))
    return m


def star(px, col, n=5, inner=0.42):
    m, d = canvas(px)
    c = px / 2
    d.polygon([(c + math.sin(i * math.pi / n) * c * 0.95 * (1 if i % 2 == 0 else inner),
                c - math.cos(i * math.pi / n) * c * 0.95 * (1 if i % 2 == 0 else inner)) for i in range(2 * n)], fill=col)
    return m


# ------------------------------------------------------------------ wallpapers
def w_rosebud():
    t = Tile("#eadfc6")
    rng = random.Random(3)
    big = [hexc("#c97f86"), hexc("#d69aa0"), hexc("#b8636e"), hexc("#a34d5a")]
    pale = [hexc("#d8b1a8"), hexc("#e2c3bb"), hexc("#c99990"), hexc("#b98479")]
    n = 4
    for i in range(n):
        for j in range(n):
            x, y = (i + (0.5 if j % 2 else 0.0)) / n + 0.06, (j + 0.5) / n
            hero = (i + j) % 2 == 0
            st, d = canvas(520)                          # the sprig's stalk and leaves under the bloom
            sp = bezier((260, 500), (225, 400), (300, 330), (262, 240), 20)
            d.line(sp, fill=hexc("#8f9c70"), width=9)
            for q in (6, 10, 14):
                for sg in (-1, 1):
                    leaf(d, sp[q][0], sp[q][1], -math.pi / 2 + sg * 1.0, 92, 40, hexc("#8d9b6d"), hexc("#75845a"))
            r = rng.uniform(-24, 24)
            t.paste(st, x, y + 0.045, r, 0.8 if hero else 0.55)
            t.paste(rose(460 if hero else 300, big if hero else pale, hexc("#7d8d62")), x, y, rng.uniform(-30, 30))
    for i in range(60):
        m, d = canvas(60)
        d.ellipse([12, 12, 48, 48], fill=hexc("#cbb58d"))
        t.paste(m, rng.random(), rng.random(), 0, rng.uniform(0.2, 0.42))
    return t.out(seed=11)


def w_orange70():
    t = Tile("#d9c39a")
    for i in range(2):
        for j in range(2):
            m, d = canvas(1010)
            for r, c in ((500, "#5b3418"), (430, "#c8641c"), (330, "#e2a23a"), (230, "#5b3418"), (150, "#d9782a"), (70, "#ecd9ad")):
                d.rounded_rectangle([505 - r, 505 - r, 505 + r, 505 + r], radius=int(r * 0.72), fill=hexc(c))
            t.paste(m, 0.25 + i * 0.5, 0.25 + j * 0.5)
    for i in range(2):
        for j in range(2):
            m, d = canvas(230)
            d.ellipse([5, 5, 225, 225], fill=hexc("#8a4a1c"))
            d.ellipse([60, 60, 170, 170], fill=hexc("#e2a23a"))
            t.paste(m, i * 0.5, j * 0.5)
    return t.out(seed=12)


def w_damask():
    t = Tile("#cdb98d")
    col, lo = hexc("#b39a66"), hexc("#dccda6")
    m, d = canvas(1100)
    def curl(pts, w, c):
        b = bezier(*pts, n=40)
        for i, (x, y) in enumerate(b):
            r = w * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.15 + i / 40.0)))
            for sx in (1, -1):
                d.ellipse([550 + sx * x - r, y - r, 550 + sx * x + r, y + r], fill=c)
    curl(((0, 1010), (330, 960), (400, 640), (210, 560)), 26, col)
    curl(((210, 560), (120, 520), (140, 420), (235, 430)), 20, col)
    curl(((0, 760), (260, 720), (330, 420), (120, 300)), 22, col)
    curl(((120, 300), (60, 250), (100, 170), (170, 210)), 15, col)
    curl(((20, 1040), (180, 1080), (330, 1030), (380, 900)), 16, col)
    for a, ln, w in ((0.0, 300, 150), (0.5, 250, 92), (-0.5, 250, 92), (0.95, 190, 70), (-0.95, 190, 70)):
        leaf(d, 550, 620, -math.pi / 2 + a, ln, w, col, lo)
    d.ellipse([480, 560, 620, 760], fill=col)
    d.ellipse([505, 590, 595, 730], fill=lo)
    for i in range(5):
        for j in range(4):
            d.ellipse([515 + 17 * j, 605 + 24 * i, 525 + 17 * j, 615 + 24 * i], fill=col)
    for a in (0.35, -0.35, 0.0):
        leaf(d, 550, 300, -math.pi / 2 + a, 190, 60, col, lo)
    for x, y in ((0.25, 0.25), (0.75, 0.75)):
        t.paste(m, x, y, 0, 1.18)
    for x, y in ((0.75, 0.25), (0.25, 0.75)):
        t.paste(m, x, y, 0, 0.86)
    return t.out(seed=13)


def w_stripe():
    t = Tile("#dccfae")
    d = ImageDraw.Draw(t.im)
    n = 4
    w = t.w / n
    for i in range(n):
        x = i * w
        d.rectangle([x + w * 0.5, 0, x + w * 0.98, t.h], fill=hexc("#7c2f33"))
        for f, c in ((0.46, "#b08d4a"), (1.0, "#b08d4a"), (0.24, "#c9b98f")):
            d.rectangle([x + w * f, 0, x + w * f + 8, t.h], fill=hexc(c))
    a = arr(t.im.resize((S, S), Image.LANCZOS))
    silk = spectral(S, 0.6, 5, (1.0, 18.0))
    a *= (1.0 + (silk - 0.5) * 0.35)[..., None]
    a[:, 0:2] *= 0.75
    return img(a)


def w_stars():
    t = Tile("#2e4566")
    rng = random.Random(8)
    pts = []
    for i in range(400):
        x, y = rng.random(), rng.random()
        if all(min(abs(x - a), 1 - abs(x - a)) ** 2 + min(abs(y - b), 1 - abs(y - b)) ** 2 > 0.017 for a, b in pts):
            pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        if i % 7 == 0:
            m, d = canvas(300)
            d.ellipse([30, 30, 270, 270], fill=hexc("#e8d48a"))
            e = Image.new("L", (300, 300), 0)
            ImageDraw.Draw(e).ellipse([100, 5, 320, 225], fill=255)
            m.paste((0, 0, 0, 0), (0, 0), e)
            t.paste(m, x, y, rng.uniform(-20, 20))
        else:
            t.paste(star(180, hexc(rng.choice(("#ecd987", "#f0e6c0", "#c9d6e4")))), x, y, rng.uniform(0, 72), rng.uniform(0.35, 1.0))
    return t.out(seed=14)


def w_balloons():
    t = Tile("#e9e2c0")
    rng = random.Random(4)
    cols = ("#c9584b", "#4f82ab", "#e0a83e", "#6d9a62", "#c57ba0")
    for i, (x, y) in enumerate(((0.18, 0.2), (0.52, 0.08), (0.84, 0.28), (0.34, 0.52), (0.7, 0.6), (0.08, 0.72), (0.5, 0.84), (0.9, 0.9))):
        c = hexc(cols[i % 5])
        m, d = canvas(420)
        d.line(bezier((210, 250), (180, 300), (245, 340), (205, 415)), fill=hexc("#8d8468"), width=5)
        d.ellipse([110, 20, 310, 256], fill=c)
        d.polygon([(210, 248), (194, 274), (226, 274)], fill=shade(c, 0.85))
        d.ellipse([146, 54, 190, 118], fill=shade(c, 1.35))
        t.paste(m, x, y, rng.uniform(-12, 12), 0.95)
    for i in range(6):
        m, d = canvas(330)
        for ax, ay, r in ((90, 200, 60), (150, 160, 80), (220, 190, 66), (150, 215, 60)):
            d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=hexc("#f6f3e2"))
        t.paste(m, (0.36, 0.72, 0.02, 0.55, 0.22, 0.86)[i], (0.3, 0.42, 0.46, 0.68, 0.94, 0.12)[i], 0, 0.75)
    return t.out(seed=15)


def w_trellis():
    t = Tile("#e8e6d6")
    d = ImageDraw.Draw(t.im)
    n = 4
    s = t.w / n
    for i in range(-n, 2 * n):
        for (a, b, c) in (((i * s, 0), (i * s + t.h, t.h), "#b9ae8c"), ((i * s, 0), (i * s - t.h, t.h), "#a89c78")):
            d.line([a, b], fill=hexc(c), width=20)
            d.line([(a[0] - 5, a[1]), (b[0] - 5, b[1])], fill=hexc("#d5cba9"), width=5)
    rng = random.Random(6)
    for i in range(130):
        m, dd = canvas(170)
        g = hexc(rng.choice(("#5f7f4f", "#7a9860", "#4c6a45", "#8aa56c")))
        for a in (-0.9, 0.0, 0.9):
            leaf(dd, 85, 120, -math.pi / 2 + a, 78, 46, g, shade(g, 0.75))
        u = rng.randrange(8)
        v = rng.random()
        x, y = (u / 4.0 + v) % 1.0, v
        if u >= 4:
            x = (u / 4.0 - v) % 1.0
        t.paste(m, x, y, rng.uniform(0, 360), rng.uniform(0.6, 1.1))
    return t.out(seed=16)


def w_geogrey():
    t = Tile("#a9abaa")
    d = ImageDraw.Draw(t.im)
    n = 4
    s = t.w / n
    for i in range(-1, n + 1):
        for j in range(-1, 2 * n + 1):
            cx, cy = (i + (0.5 if j % 2 else 0.0)) * s, j * s * 0.5
            for k, c in ((1.0, "#d9d8d2"), (0.86, "#a9abaa"), (0.6, "#8d9090"), (0.5, "#b4b5b2")):
                r, q = s * 0.5 * k, s * 0.5 * k
                d.polygon([(cx - r, cy), (cx, cy - q), (cx + r, cy), (cx, cy + q)], fill=hexc(c))
    return t.out(seed=17)


def w_leaves():
    t = Tile("#1d3a3c")
    rng = random.Random(9)
    for i in range(34):
        px = 620
        m, d = canvas(px)
        c = hexc(rng.choice(("#2f5f54", "#3d7462", "#27504d", "#5b8a6d", "#7b9c74")))
        spine = bezier((px * 0.5, px * 0.98), (px * 0.44, px * 0.7), (px * 0.56, px * 0.35), (px * 0.5, px * 0.04), 26)
        for k in range(3, 26):                            # a palm frond: narrow leaflets off a curved spine
            x, y = spine[k]
            ln = px * 0.36 * math.sin(math.pi * (k + 2) / 30.0) ** 0.7
            for sg in (-1, 1):
                leaf(d, x, y, -math.pi / 2 + sg * (1.15 - 0.022 * k), ln, px * 0.05, c, shade(c, 1.25))
        d.line(spine, fill=shade(c, 1.4), width=7)
        t.paste(m, rng.random(), rng.random(), rng.uniform(0, 360), rng.uniform(0.75, 1.15))
    return t.out(seed=18)


def w_fruit():
    t = Tile("#ece2c4")
    rng = random.Random(10)
    def lemon():
        m, d = canvas(330)
        leaf(d, 160, 70, -0.5, 130, 56, hexc("#6d8b4f"), hexc("#4e6a3a"))
        d.ellipse([60, 80, 270, 250], fill=hexc("#dcb53c"))
        d.ellipse([245, 140, 295, 190], fill=hexc("#dcb53c"))
        d.ellipse([100, 105, 170, 150], fill=hexc("#efd273"))
        return m
    def pear():
        m, d = canvas(330)
        d.line([(165, 70), (178, 20)], fill=hexc("#5b4326"), width=9)
        d.ellipse([110, 55, 220, 190], fill=hexc("#98a64c"))
        d.ellipse([75, 130, 255, 310], fill=hexc("#98a64c"))
        d.ellipse([105, 160, 160, 235], fill=hexc("#b9c46e"))
        leaf(d, 172, 45, 0.2, 100, 42, hexc("#6d8b4f"), hexc("#4e6a3a"))
        return m
    def cherry():
        m, d = canvas(330)
        d.line(bezier((90, 220), (110, 130), (150, 70), (190, 30)), fill=hexc("#6b7c42"), width=7)
        d.line(bezier((220, 240), (225, 150), (205, 80), (190, 30)), fill=hexc("#6b7c42"), width=7)
        for x, y in ((90, 230), (222, 250)):
            d.ellipse([x - 48, y - 48, x + 48, y + 48], fill=hexc("#a8323a"))
            d.ellipse([x - 26, y - 30, x - 6, y - 8], fill=hexc("#d98287"))
        return m
    f = (lemon, pear, cherry)
    for i in range(4):
        for j in range(4):
            t.paste(f[(i + 2 * j) % 3](), (i + (0.5 if j % 2 else 0.0)) / 4 + 0.1, j / 4 + 0.12, rng.uniform(-25, 25), 0.92)
    return t.out(seed=19)


def w_ditsy():
    t = Tile("#d9e0e0")
    rng = random.Random(12)
    pts = []
    for i in range(1500):
        x, y = rng.random(), rng.random()
        if all(min(abs(x - a), 1 - abs(x - a)) ** 2 + min(abs(y - b), 1 - abs(y - b)) ** 2 > 0.0055 for a, b in pts):
            pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        t.paste(daisy(120, hexc(rng.choice(("#5877a0", "#7b95b8", "#40608a"))), hexc("#d9b75a"), 5, 0.9), x, y, rng.uniform(0, 72), rng.uniform(0.6, 1.0))
        m, d = canvas(90)
        leaf(d, 10, 45, 0.0, 60, 18, hexc("#8ba08c"))
        t.paste(m, (x + 0.035) % 1, (y + 0.03) % 1, rng.uniform(0, 360), 0.7)
    return t.out(seed=20)


def w_grasscloth():
    a = np.ones((S, S, 3), np.float32) * np.array([0.66, 0.58, 0.44], np.float32)
    h = spectral(S, 0.7, 31, (18.0, 1.0))
    v = spectral(S, 0.7, 32, (1.0, 22.0))
    a *= (0.72 + 0.42 * h + 0.14 * v)[..., None]
    knots = spectral(S, 0.3, 33, (6.0, 1.0))
    a[knots > 0.86] *= 0.72
    a[:, 0:3] *= 0.7
    return img(a)


def w_ticking():
    t = Tile("#e3dcc8")
    d = ImageDraw.Draw(t.im)
    for i in range(12):
        x = i * t.w / 12
        for o, w in ((0.0, 26), (0.24, 7), (0.33, 7)):
            d.rectangle([x + o * t.w / 12, 0, x + o * t.w / 12 + w, t.h], fill=hexc("#51617c"))
    return t.out(seed=21)


def w_birds():
    t = Tile("#a7bfb9")
    rng = random.Random(14)
    for k, (x, y) in enumerate(((0.27, 0.28), (0.77, 0.78))):
        m, d = canvas(1300)
        br = hexc("#5c4a3a")
        main = bezier((60, 1150), (380, 900), (560, 760), (1180, 260), 60)
        for i, (px, py) in enumerate(main):
            r = 17 - i * 0.2
            d.ellipse([px - r, py - r, px + r, py + r], fill=br)
        for i in range(8, 58, 6):
            px, py = main[i]
            sg = 1 if (i // 6) % 2 else -1
            q = bezier((px, py), (px + sg * 60, py - 60), (px + sg * 130, py - 70), (px + sg * 190, py - 130), 14)
            d.line(q, fill=br, width=8)
            for jx, jy in q[5::4]:
                leaf(d, jx, jy, rng.uniform(-3, 0.2), 74, 30, hexc("#6f8b6a"), hexc("#55704f"))
            fl = daisy(150, hexc("#efe4dc"), hexc("#cf8f86"), 5, 0.95)
            m.alpha_composite(fl, (int(max(0, min(1150, q[-1][0] - 75))), int(max(0, min(1150, q[-1][1] - 75)))))
        # the bird: body, wing, tail, head and beak
        bx, by = main[34]
        by -= 95
        b1, b2 = hexc("#b4583f" if k == 0 else "#3f6d8c"), hexc("#ead9b8")
        d.polygon([(bx - 100, by + 25), (bx - 290, by + 96), (bx - 262, by + 122), (bx - 80, by + 60)], fill=shade(b1, 0.75))
        d.ellipse([bx - 130, by - 40, bx + 90, by + 92], fill=b1)
        d.ellipse([bx - 40, by + 12, bx + 84, by + 90], fill=b2)
        d.ellipse([bx + 30, by - 100, bx + 132, by - 4], fill=b1)
        d.polygon([(bx + 126, by - 66), (bx + 172, by - 48), (bx + 124, by - 38)], fill=hexc("#3b3027"))
        d.ellipse([bx + 88, by - 72, bx + 104, by - 56], fill=hexc("#1f1a16"))
        d.polygon([(bx - 110, by + 4), (bx + 30, by - 22), (bx - 20, by + 58), (bx - 150, by + 62)], fill=shade(b1, 0.62))
        t.paste(m, x, y, 0, 1.0)
    return t.out(seed=22)


def w_flower70():
    t = Tile("#c9b46a")
    for x, y, c1_, c2_, sc in ((0.25, 0.25, "#d9632b", "#5d2f18", 1.0), (0.75, 0.75, "#b9427a", "#e6b23c", 1.0),
                               (0.75, 0.25, "#6e7f35", "#e8d9a8", 0.72), (0.25, 0.75, "#e9dcae", "#c25a25", 0.72),
                               (0.0, 0.0, "#7a3d1c", "#e0a03a", 0.45), (0.5, 0.5, "#7a3d1c", "#e0a03a", 0.45),
                               (0.5, 0.0, "#e0a03a", "#7a3d1c", 0.4), (0.0, 0.5, "#e0a03a", "#7a3d1c", 0.4)):
        t.paste(daisy(980, hexc(c1_), hexc(c2_), 8, 0.98), x, y, 11 if x == y else -8, sc)
    return t.out(seed=23)


# ------------------------------------------------------------------ paint, tiles and floors
def h_woodchip():
    base = np.zeros((S, S), np.float32)
    rng = random.Random(40)
    im = Image.new("L", (S * 2, S * 2), 0)
    d = ImageDraw.Draw(im)
    for i in range(5200):
        x, y, a, ln = rng.random() * S * 2, rng.random() * S * 2, rng.uniform(0, math.pi), rng.uniform(6, 30)
        w = rng.uniform(4, 10)
        c, s = math.cos(a), math.sin(a)
        for ox in (-2 * S, 0, 2 * S):
            for oy in (-2 * S, 0, 2 * S):
                if -40 < x + ox < 2 * S + 40 and -40 < y + oy < 2 * S + 40:
                    d.polygon([(x + ox + c * p * ln - s * q * w, y + oy + s * p * ln + c * q * w)
                               for p, q in ((-.5, -.5), (.5, -.35), (.5, .5), (-.5, .35))], fill=rng.randrange(110, 255))
    a = np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255.0
    return ndi.gaussian_filter(a, 1.3, mode="wrap") + 0.1 * spectral(S, 1.0, 41)


def paint(h, k):
    """Emulsion over a height field: white, a little shadow beside each lump."""
    sh = ndi.gaussian_filter(h, 3, mode="wrap")
    a = 0.86 + (h - sh) * k + (spectral(S, 1.7, 42) - 0.5) * 0.16
    return img(np.repeat(a[..., None], 3, -1) * np.array([1.0, 0.985, 0.955], np.float32))


def tiles(nx, ny, bond, seed, decor=0):
    """Glazed wall tiles: colour in white (tinted in the engine), height for the normal. decor: every nth tile carries a motif."""
    rng = random.Random(seed)
    W = S * K
    im = Image.new("RGB", (W, W), (150, 146, 138))
    hi = Image.new("L", (W, W), 0)
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
    tw, th, g = W / nx, W / ny, 7 * K / 2
    for j in range(ny):
        for i in range(-1, nx + 1):
            off = 0.5 * (j % 2) if bond else 0.0
            x0, y0 = (i + off) * tw + g, j * th + g
            x1, y1 = x0 + tw - 2 * g, y0 + th - 2 * g
            k = random.Random(seed * 1000 + j * 50 + (i % nx)).uniform(0.9, 1.0)
            c = tuple(int(v * k) for v in (244, 242, 236))
            d.rounded_rectangle([x0, y0, x1, y1], radius=4 * K, fill=c)
            dh.rounded_rectangle([x0, y0, x1, y1], radius=6 * K, fill=255)
            if decor and (i + j * 3) % decor == 1 and i >= 0:
                fl = daisy(int(tw * 0.62), hexc("#7f8fa6"), hexc("#c9a24e"), 6, 0.8)
                im.paste(fl, (int(x0 + tw * 0.15), int(y0 + th * 0.12)), fl)
    a = arr(im.resize((S, S), Image.LANCZOS))
    grime = spectral(S, 1.6, seed)
    h = ndi.gaussian_filter(np.asarray(hi.resize((S, S), Image.LANCZOS), np.float32) / 255.0, 1.6, mode="wrap")
    a *= (0.93 + 0.14 * grime)[..., None]
    a = np.where((h < 0.5)[..., None], a * (0.55 + 0.6 * spectral(S, 1.2, seed + 3))[..., None], a)
    return img(a), h


def carpet_twist():
    f = spectral(S, 0.25, 50)
    m = spectral(S, 1.5, 51)
    a = 0.62 + (f - 0.5) * 1.1 + (m - 0.5) * 0.25
    return img(np.repeat(a[..., None], 3, -1)), f


def carpet_axminster():
    t = Tile("#5a2320")
    rng = random.Random(16)
    m, d = canvas(1400)
    def scroll(cx, cy, r0, turns, w, c, sg):
        for i in range(260):
            u = i / 259.0
            a = u * turns * 2 * math.pi
            r = r0 * (1 - u * 0.85)
            x, y, q = cx + sg * math.cos(a) * r, cy + math.sin(a) * r, w * (1 - 0.6 * u)
            d.ellipse([x - q, y - q, x + q, y + q], fill=c)
    for sg in (-1, 1):
        scroll(700 + sg * 260, 420, 200, 1.5, 22, hexc("#b88a45"), sg)
        scroll(700 + sg * 260, 980, 200, 1.5, 22, hexc("#8c6a35"), -sg)
        for k in range(5):
            leaf(d, 700, 700, sg * (0.3 + 0.28 * k) - (math.pi if sg < 0 else 0), 430 - 40 * k, 84, hexc(("#6f7a45", "#8b8f55")[k % 2]), hexc("#3f4a2c"))
    m.alpha_composite(rose(620, [hexc("#c07a4e"), hexc("#d9a066"), hexc("#a4512f"), hexc("#7d3322")], hexc("#6f7a45")), (390, 390))
    t.paste(m, 0.5, 0.5, 0, 1.22)
    t.paste(m, 0.0, 0.0, 0, 1.22)
    t.paste(m, 0.5, 0.0, 90, 0.62)
    t.paste(m, 0.0, 0.5, 90, 0.62)
    for i in range(150):
        x, y = rng.random(), rng.random()
        dd, q = canvas(40)
        q.ellipse([4, 4, 36, 36], fill=hexc(rng.choice(("#c79a55", "#7e3a2d", "#40281e"))))
        t.paste(dd, x, y, 0, rng.uniform(0.4, 1.0))
    a = arr(t.im.resize((S, S), Image.LANCZOS))
    a *= (0.75 + 0.5 * spectral(S, 0.2, 52))[..., None]
    return img(a)


def lino70():
    t = Tile("#a8763c")
    n = 4
    for i in range(n):
        for j in range(n):
            m, d = canvas(int(t.w / n) + 2)
            c = m.width / 2
            d.rectangle([0, 0, m.width, m.width], fill=hexc("#8e5c2b" if (i + j) % 2 else "#b98a4b"))
            for r, col in ((0.47, "#d8bd84"), (0.4, "#6a3d1d"), (0.28, "#c98d3d"), (0.13, "#efdcae")):
                q = m.width * r
                d.polygon([(c + q * math.cos(a), c + q * math.sin(a)) for a in [k * math.pi / 4 + math.pi / 8 for k in range(8)]], fill=hexc(col))
            t.paste(m, (i + 0.5) / n, (j + 0.5) / n)
    a = arr(t.im.resize((S, S), Image.LANCZOS))
    a *= (0.82 + 0.36 * spectral(S, 1.3, 54))[..., None]
    return img(a)


def lino_check():
    """Cream and dark vinyl squares, 0.3 m each on a 1.2 m tile, marbled as vinyl is (tinted in the engine)."""
    n = 4
    yy, xx = np.mgrid[0:S, 0:S] // (S // n)
    ck = ((xx + yy) % 2).astype(np.float32)
    v = spectral(S, 1.3, 55, (0.4, 1.0))
    w = spectral(S, 1.3, 56, (1.0, 0.4))
    vein = np.where(ck > 0, v, w)
    a = np.where(ck > 0, 0.80 + (vein - 0.5) * 0.35, 0.16 + (vein - 0.5) * 0.28)
    g = (np.mgrid[0:S, 0:S] % (S // n))
    edge = (g[0] < 2) | (g[1] < 2)
    a = np.where(edge, a * 0.7, a)
    return img(np.repeat(a[..., None], 3, -1) * np.array([1.0, 0.97, 0.88], np.float32))


def wood_grain(seed, rings=9.0):
    """Flat-sawn board, grain along v: 0 early wood .. 1 late wood and pores."""
    yy, xx = np.mgrid[0:S, 0:S] / S
    warp = (spectral(S, 2.0, seed, (1.0, 5.0)) - 0.5) * 1.5
    band = 0.5 + 0.5 * np.sin(2 * np.pi * (rings * xx + warp * 3.0))
    fibre = spectral(S, 0.6, seed + 1, (1.0, 26.0))
    pores = np.clip((spectral(S, 0.35, seed + 2, (1.0, 22.0)) - 0.62) * 4, 0, 1)
    return np.clip(0.55 * band ** 1.6 + 0.45 * (fibre - 0.5) * 2 + 0.25 + 0.35 * pores - 0.12, 0, 1)


def planks(nx, ny, seed, lo, hi, gap=2):
    """Boards along v, nx across: each with its own piece of grain and shade; end joints staggered."""
    g = wood_grain(seed, 14.0)
    lo, hi = np.array(lo, np.float32), np.array(hi, np.float32)
    out = np.zeros((S, S, 3), np.float32)
    h = np.ones((S, S), np.float32)
    rng = random.Random(seed)
    bw = S // nx
    for i in range(nx):
        x0, x1 = i * bw, (i + 1) * bw if i < nx - 1 else S
        off = int(rng.random() * S)
        for j in range(ny):
            y0 = (off + j * S // ny)
            ys = np.arange(y0, y0 + S // ny) % S
            sx, sy, k = rng.randrange(S), rng.randrange(S), rng.uniform(0.78, 1.12)
            sub = g[np.ix_((np.arange(len(ys)) + sy) % S, (np.arange(x1 - x0) + sx) % S)]
            out[np.ix_(ys, np.arange(x0, x1))] = (lo + (hi - lo) * (1 - sub)[..., None]) * k
            h[ys[:gap], x0:x1] = 0
            out[ys[:gap], x0:x1] *= 0.35
        h[:, x0:x0 + gap] = 0
        out[:, x0:x0 + gap] *= 0.35
    return img(out), ndi.gaussian_filter(h, 0.9, mode="wrap")


def parquet():
    """1960s hardwood blocks, basket weave: five fingers one way, five the other, 0.6 m tile of 4 x 4 squares."""
    g = wood_grain(60, 10.0)
    out = np.zeros((S, S, 3), np.float32)
    n, f = 4, 5
    q = S // n
    rng = random.Random(61)
    lo, hi = np.array([0.20, 0.10, 0.045], np.float32), np.array([0.50, 0.29, 0.14], np.float32)
    for i in range(n):
        for j in range(n):
            for k in range(f):
                a0, a1 = int(k * q / f), int((k + 1) * q / f)
                sx, sy, sh = rng.randrange(S), rng.randrange(S), rng.uniform(0.7, 1.15)
                sub = g[np.ix_((np.arange(q) + sy) % S, (np.arange(a1 - a0) + sx) % S)]
                blk = (lo + (hi - lo) * (1 - sub)[..., None]) * sh
                blk[:2] *= 0.35
                blk[:, :2] *= 0.35
                if (i + j) % 2:
                    out[j * q:(j + 1) * q, i * q + a0:i * q + a1] = blk
                else:
                    out[j * q + a0:j * q + a1, i * q:(i + 1) * q] = blk.transpose(1, 0, 2)
    return img(out)


def weave():
    yy, xx = np.mgrid[0:S, 0:S]
    p = 8.0
    a = np.sin(xx * 2 * np.pi / p) * np.where((yy // (p / 2)) % 2 == 0, 1, -1)
    b = np.sin(yy * 2 * np.pi / p) * np.where((xx // (p / 2)) % 2 == 0, 1, -1)
    h = np.maximum(a, b) * 0.5 + 0.5
    slub = spectral(S, 0.7, 70, (12.0, 1.0)) * 0.5 + spectral(S, 0.7, 71, (1.0, 12.0)) * 0.5
    c = 0.70 + 0.16 * h + (slub - 0.5) * 0.9 + (spectral(S, 1.6, 72) - 0.5) * 0.2
    return img(np.repeat(np.clip(c, 0, 1)[..., None], 3, -1)), h * 0.7 + slub * 0.6


def plaid():
    t = np.ones((S, S, 3), np.float32) * np.array([0.42, 0.10, 0.09], np.float32)
    bands = ((0.06, 0.2, (0.05, 0.08, 0.13)), (0.28, 0.31, (0.75, 0.68, 0.5)), (0.38, 0.52, (0.07, 0.16, 0.10)),
             (0.6, 0.62, (0.75, 0.68, 0.5)), (0.72, 0.88, (0.05, 0.08, 0.13)))
    yy, xx = np.mgrid[0:S, 0:S]
    twill = ((xx + yy) // 3) % 2
    n = 3
    for ax, on in ((xx, twill == 0), (yy, twill == 1)):
        u = (ax * n / S) % 1.0
        for a, b, c in bands:
            m = (u >= a) & (u < b) & on
            t[m] = c
    t *= (0.8 + 0.4 * spectral(S, 0.3, 73))[..., None]
    return img(t)


def rug_persian():
    W, H = 1024 * K, 1536 * K
    im = Image.new("RGB", (W, H), hexc("#6a1f1e")[:3])
    d = ImageDraw.Draw(im)
    for r, c in ((0, "#d5c3a0"), (26, "#1f2c45"), (150, "#c9a86a"), (166, "#7c2822"), (182, "#c9a86a"), (196, "#5e1a1b")):
        d.rectangle([r, r, W - r, H - r], fill=hexc(c)[:3])
    rng = random.Random(77)
    for side in range(2):                                  # border rosettes
        n = 11 if side == 0 else 16
        for i in range(n):
            for e in range(2):
                p = (i + 0.5) / n
                x, y = (p * W, 88 if e == 0 else H - 88) if side == 0 else (88 if e == 0 else W - 88, p * H)
                f = daisy(108, hexc("#c9a86a"), hexc("#7c2822"), 8, 0.95)
                im.paste(f, (int(x - 54), int(y - 54)), f)
    cx, cy = W / 2, H / 2
    for r, c in ((1.0, "#c9a86a"), (0.96, "#1f2c45"), (0.72, "#c9a86a"), (0.69, "#7c2822"), (0.4, "#d5c3a0"), (0.36, "#1f2c45")):
        pts = []
        for k in range(160):
            a = 2 * math.pi * k / 160
            q = 1.0 + 0.07 * math.cos(a * 16)
            pts.append((cx + math.cos(a) * W * 0.31 * r * q, cy + math.sin(a) * H * 0.31 * r * q))
        d.polygon(pts, fill=hexc(c)[:3])
    for i in range(420):
        x, y = rng.uniform(210, W - 210), rng.uniform(210, H - 210)
        f = daisy(rng.choice((44, 56, 72)), hexc(rng.choice(("#c9a86a", "#d5c3a0", "#38517a", "#a4543c"))), hexc("#2a1a16"), rng.choice((5, 6, 8)), 0.95)
        im.paste(f, (int(x), int(y)), f)
        im.paste(f, (int(W - x - f.width), int(y)), f)
    a = arr(im.resize((1024, 1536), Image.LANCZOS))
    n = spectral(1536, 0.2, 78)[:, :1024]
    w = spectral(1536, 1.8, 79)[:, :1024]
    a = a * (0.75 + 0.5 * n)[..., None]
    a = a * (1 - 0.35 * np.clip(w - 0.45, 0, 1) * 2)[..., None] + 0.05
    return img(a)


def rug_roads():
    """The children's play mat with a little town on it."""
    W, H = 1024 * K, 1536 * K
    im = Image.new("RGB", (W, H), hexc("#5f9450")[:3])
    d = ImageDraw.Draw(im)
    rng = random.Random(80)
    for x0, y0, x1, y1, c in ((60, 60, 640, 620, "#79a862"), (1100, 80, 1980, 700, "#86b06a"), (80, 1500, 900, 2300, "#79a862"), (1200, 1900, 1980, 3000, "#6fa15c")):
        d.rounded_rectangle([x0, y0, x1, y1], 90, fill=hexc(c)[:3])
    d.ellipse([240, 2440, 860, 2940], fill=hexc("#5b93b8")[:3])
    roads = [[(840, -20), (840, 3100)], [(-20, 1060), (2070, 1060)], [(840, 1700), (2070, 1700)], [(1500, 1060), (1500, 3100)], [(-20, 2360), (840, 2360)]]
    for w, c in ((214, "#d8d2bd"), (184, "#4a4b4e")):
        for p in roads:
            d.line(p, fill=hexc(c)[:3], width=w)
    for p in roads:
        (xa, ya), (xb, yb) = p
        n = int(math.hypot(xb - xa, yb - ya) / 110)
        for i in range(n):
            if i % 2 == 0:
                u, v = i / n, (i + 0.9) / n
                d.line([(xa + (xb - xa) * u, ya + (yb - ya) * u), (xa + (xb - xa) * v, ya + (yb - ya) * v)], fill=(232, 228, 214), width=12)
    for x, y, w, h, c in ((150, 170, 330, 300, "#b8483c"), (1200, 200, 300, 360, "#c9a24e"), (1610, 180, 280, 300, "#4f77a3"),
                          (1690, 1210, 260, 330, "#b8483c"), (180, 1560, 400, 300, "#c57ba0"), (1660, 2000, 270, 420, "#cfc7ae"), (1040, 1230, 300, 300, "#4f77a3")):
        d.rectangle([x, y, x + w, y + h], fill=hexc(c)[:3])
        d.polygon([(x - 24, y), (x + w / 2, y - 120), (x + w + 24, y)], fill=hexc("#5a3a2c")[:3])
        for i in range(2):
            for j in range(2):
                d.rectangle([x + 40 + i * (w - 140), y + 40 + j * 120, x + 100 + i * (w - 140), y + 110 + j * 120], fill=hexc("#e6dfb8")[:3])
    for i in range(46):
        x, y = rng.uniform(40, W - 40), rng.uniform(40, H - 40)
        if im.getpixel((int(x), int(y)))[1] > 130 and im.getpixel((int(x), int(y)))[0] < 150:
            d.ellipse([x - 44, y - 44, x + 44, y + 44], fill=hexc("#3f6b3a")[:3])
            d.ellipse([x - 28, y - 32, x + 14, y + 10], fill=hexc("#588a4d")[:3])
    a = arr(im.resize((1024, 1536), Image.LANCZOS))
    a *= (0.72 + 0.5 * spectral(1536, 0.2, 81)[:, :1024])[..., None]
    return img(a * 0.92 + 0.02)


def grunge():
    r = spectral(S, 1.9, 90)
    r = np.clip((r - 0.5) * 1.6 + 0.5, 0, 1)
    runs = spectral(S, 1.1, 91, (1.0, 9.0))
    runs = np.clip((runs - 0.5) * 1.7 + 0.5, 0, 1)
    f = spectral(S, 0.5, 92)
    f = np.clip((f - 0.5) * 1.8 + 0.5, 0, 1)
    return img(np.stack([r, runs, f], -1))


def cracked_plaster():
    """Old skimmed plaster: hairline cracks, trowel marks, chips; a grey-white under the paper and the paint."""
    a = 0.70 + (spectral(S, 1.6, 95) - 0.5) * 0.5 + (spectral(S, 0.4, 96) - 0.5) * 0.12
    im = Image.new("L", (S * 2, S * 2), 0)
    d = ImageDraw.Draw(im)
    rng = random.Random(97)
    for i in range(13):
        x, y, ang = rng.random() * 2 * S, rng.random() * 2 * S, rng.uniform(0, 6.28)
        for s in range(rng.randrange(18, 60)):
            nx, ny = x + math.cos(ang) * 26, y + math.sin(ang) * 26
            for ox in (-2 * S, 0, 2 * S):
                for oy in (-2 * S, 0, 2 * S):
                    d.line([(x + ox, y + oy), (nx + ox, ny + oy)], fill=255, width=rng.choice((2, 3, 3, 4)))
            x, y, ang = nx % (2 * S), ny % (2 * S), ang + rng.gauss(0, 0.33)
    cr = np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255
    a = a * (1 - 0.6 * cr)
    col = np.stack([a, a * 0.965, a * 0.90], -1)
    pink = np.clip((spectral(S, 1.9, 98) - 0.55) * 5, 0, 1)[..., None]      # the browning coat shows through in places
    col = col * (1 - pink * 0.55) + col * np.array([0.95, 0.74, 0.62], np.float32) * pink * 0.55
    return img(col), ndi.gaussian_filter(1 - cr * 0.9 + (spectral(S, 0.9, 99) - 0.5) * 0.5, 0.8, mode="wrap")


def fracture():
    """Freshly broken concrete, 0.5 m: gravel of every size in grey mortar, some stones gone and their sockets left."""
    W = S * 2
    im = Image.new("RGB", (W, W), (150, 146, 138))
    hi = Image.new("L", (W, W), 118)
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
    rng = random.Random(130)
    cols = ((168, 160, 148), (128, 118, 106), (176, 156, 126), (110, 106, 102), (152, 128, 104), (188, 182, 170), (96, 88, 82))
    pts = []
    for r0, n in ((46, 150), (30, 420), (18, 1300), (10, 2600), (6, 4200)):
        for _ in range(n):
            x, y, r = rng.random() * W, rng.random() * W, r0 * rng.uniform(0.7, 1.25)
            if r0 > 9:
                if any(min(abs(x - a), W - abs(x - a)) ** 2 + min(abs(y - b), W - abs(y - b)) ** 2 < (r + c) ** 2 * 0.92 for a, b, c in pts):
                    continue
                pts.append((x, y, r))
            socket = rng.random() < 0.22
            k = 9
            a0, sq = rng.uniform(0, 6.28), rng.uniform(0.62, 1.0)
            q = [(r * rng.uniform(0.82, 1.1) * math.cos(2 * math.pi * i / k), r * sq * rng.uniform(0.82, 1.1) * math.sin(2 * math.pi * i / k)) for i in range(k)]
            q = [(px * math.cos(a0) - py * math.sin(a0), px * math.sin(a0) + py * math.cos(a0)) for px, py in q]
            f = rng.uniform(0.82, 1.12)
            c = (104, 100, 94) if socket else tuple(int(v * f) for v in rng.choice(cols))
            for ox in (-W, 0, W):
                for oy in (-W, 0, W):
                    if -60 < x + ox < W + 60 and -60 < y + oy < W + 60:
                        d.polygon([(x + ox + px, y + oy + py) for px, py in q], fill=c)
                        dh.polygon([(x + ox + px, y + oy + py) for px, py in q], fill=40 if socket else rng.randrange(165, 235))
    a = arr(im.resize((S, S), Image.LANCZOS))
    h = ndi.gaussian_filter(np.asarray(hi.resize((S, S), Image.LANCZOS), np.float32) / 255.0, 1.4, mode="wrap")
    h = h + (spectral(S, 1.0, 131) - 0.5) * 0.5
    a *= (0.78 + 0.44 * spectral(S, 0.6, 132))[..., None] * (0.72 + 0.4 * np.clip(h, 0, 1))[..., None]
    return img(a), h


# ------------------------------------------------------------------ pictures: 4 x 4 cells
def pictures():
    N, C = 2048, 512
    sheet = Image.new("RGB", (N, N), (200, 196, 184))
    rng = random.Random(100)

    def cell(i, im):
        sheet.paste(im.resize((C, C), Image.LANCZOS), ((i % 4) * C, (i // 4) * C))

    def land(sky, hill1, hill2, ground, sun=None, water=None):
        im = Image.new("RGB", (1024, 1024), sky[0])
        a = np.linspace(0, 1, 1024)[:, None, None]
        im = img(np.ones((1024, 1024, 3)) * (np.array(sky[0]) / 255 * (1 - a) + np.array(sky[1]) / 255 * a))
        d = ImageDraw.Draw(im)
        if sun:
            d.ellipse([sun[0] - 60, sun[1] - 60, sun[0] + 60, sun[1] + 60], fill=(252, 236, 190))
        for base, amp, c, sd in ((520, 120, hill1, 3), (610, 90, hill2, 5)):
            r = random.Random(sd)
            p = [(0, 1024)] + [(x, base - amp * (0.5 + 0.5 * math.sin(x / 170.0 + sd)) - r.uniform(0, 26)) for x in range(0, 1040, 16)] + [(1024, 1024)]
            d.polygon(p, fill=c)
        d.rectangle([0, 690, 1024, 1024], fill=ground)
        if water:
            d.polygon([(0, 720), (1024, 700), (1024, 860), (0, 900)], fill=water)
            for i in range(40):
                y = rng.uniform(720, 870)
                x = rng.uniform(0, 1000)
                d.line([(x, y), (x + rng.uniform(20, 120), y)], fill=shade(water, 1.2)[:3], width=4)
        return im, d

    im, d = land(((120, 160, 200), (232, 214, 186)), (96, 118, 128), (74, 96, 80), (98, 110, 62), (760, 240), (110, 142, 160))
    for x in (180, 240, 820):
        d.rectangle([x, 560, x + 14, 720], fill=(66, 48, 34))
        d.ellipse([x - 70, 430, x + 84, 610], fill=(52, 78, 48))
    cell(0, im.filter(ImageFilter.GaussianBlur(3)))
    im, d = land(((226, 150, 96), (246, 214, 160)), (120, 84, 92), (84, 62, 74), (62, 50, 52), (512, 420), (190, 128, 104))
    d.polygon([(420, 800), (640, 800), (600, 850), (460, 850)], fill=(48, 34, 32))
    d.polygon([(530, 780), (530, 560), (650, 770)], fill=(236, 222, 200))
    cell(1, im.filter(ImageFilter.GaussianBlur(3)))

    def people(bg, fg, sepia):
        """A framed family photograph: shoulders and heads, no faces to read."""
        im = Image.new("RGB", (1024, 1024), bg)
        d = ImageDraw.Draw(im)
        for x, h, w, c in fg:
            d.ellipse([x - w, h + w * 1.25, x + w, h + w * 5], fill=c)
            d.ellipse([x - w * 0.48, h, x + w * 0.48, h + w * 1.25], fill=(214, 178, 150))
            d.pieslice([x - w * 0.55, h - w * 0.18, x + w * 0.55, h + w * 0.9], 180, 360, fill=shade(c, 0.4)[:3])
        im = im.filter(ImageFilter.GaussianBlur(9))
        if sepia:
            g = np.asarray(im.convert("L"), np.float32)[..., None] / 255
            im = img(g * np.array([0.95, 0.80, 0.60], np.float32) + 0.03)
        b = ImageDraw.Draw(im)
        b.rectangle([0, 0, 1023, 1023], outline=(236, 230, 214), width=70)
        return im
    cell(2, people((150, 160, 150), ((350, 330, 150, (70, 80, 110)), (670, 290, 160, (120, 60, 60))), True))
    cell(3, people((140, 176, 200), ((290, 260, 150, (60, 90, 120)), (610, 230, 150, (170, 70, 70)), (460, 520, 100, (220, 180, 70)), (790, 540, 95, (90, 140, 80))), False))

    # children's drawings, crayon on paper
    def crayon(kind):
        im = Image.new("RGB", (1024, 1024), (240, 236, 222))
        d = ImageDraw.Draw(im)
        def ln(p, c, w=13):
            q = [(x + rng.uniform(-6, 6), y + rng.uniform(-6, 6)) for x, y in p]
            d.line(q, fill=c, width=w, joint="curve")
        if kind == 0:
            ln([(250, 760), (250, 460), (770, 460), (770, 760), (250, 760)], (190, 60, 50))
            ln([(210, 470), (510, 220), (820, 470)], (60, 80, 170))
            ln([(450, 760), (450, 590), (570, 590), (570, 760)], (120, 70, 40))
            for x in (320, 650):
                ln([(x, 540), (x + 70, 540), (x + 70, 610), (x, 610), (x, 540)], (60, 80, 170), 9)
            for i in range(26):
                x = 40 + i * 38
                ln([(x, 850), (x + 14, 770)], (70, 150, 60), 11)
            for a in range(0, 360, 40):
                ln([(860 + 70 * math.cos(math.radians(a)), 170 + 70 * math.sin(math.radians(a))), (860 + 130 * math.cos(math.radians(a)), 170 + 130 * math.sin(math.radians(a)))], (236, 180, 40))
            d.ellipse([800, 110, 920, 230], outline=(236, 180, 40), width=16)
        else:
            for x, h, c in ((220, 380, (60, 90, 170)), (430, 330, (190, 60, 90)), (650, 520, (70, 150, 70)), (810, 580, (220, 140, 40))):
                d.ellipse([x - 55, h - 60, x + 55, h + 50], outline=c, width=13)
                ln([(x, h + 50), (x, h + 250)], c)
                ln([(x - 90, h + 130), (x + 90, h + 120)], c)
                ln([(x, h + 250), (x - 60, h + 370)], c)
                ln([(x, h + 250), (x + 60, h + 370)], c)
                d.ellipse([x - 24, h - 20, x - 12, h - 8], fill=c)
                d.ellipse([x + 12, h - 20, x + 24, h - 8], fill=c)
                d.arc([x - 28, h - 18, x + 28, h + 26], 20, 160, fill=c, width=8)
        return im
    cell(4, crayon(0))
    cell(5, crayon(1))

    # band and film posters, all invented
    im = Image.new("RGB", (1024, 1024), (24, 22, 28))
    d = ImageDraw.Draw(im)
    for r, c in ((430, (190, 56, 40)), (330, (24, 22, 28)), (290, (226, 160, 52)), (190, (24, 22, 28)), (150, (222, 212, 190))):
        d.ellipse([512 - r, 430 - r, 512 + r, 430 + r], fill=c)
    d.text((512, 940), "NIGHT FERRY", font=font(110), fill=(222, 212, 190), anchor="mm")
    cell(6, im)
    im = Image.new("RGB", (1024, 1024), (222, 200, 150))
    d = ImageDraw.Draw(im)
    for i in range(9):
        d.polygon([(512, 620), (i * 150 - 90, -20), (i * 150 - 20, -20)], fill=(206, 96, 60))
    d.rectangle([0, 620, 1024, 1024], fill=(38, 66, 78))
    d.polygon([(330, 640), (512, 250), (694, 640)], fill=(30, 40, 48))
    d.text((512, 800), "SLOW TIDE", font=font(130), fill=(240, 226, 190), anchor="mm")
    d.text((512, 910), "THE RIVER TOUR", font=font(60), fill=(206, 96, 60), anchor="mm")
    cell(7, im)

    # abstract print, botanical print, map, still life
    im = Image.new("RGB", (1024, 1024), (232, 226, 212))
    d = ImageDraw.Draw(im)
    for b, c in (((120, 160, 620, 660), (196, 108, 76)), ((430, 380, 900, 880), (58, 92, 104)), ((300, 90, 560, 350), (222, 178, 96))):
        d.ellipse(b, fill=c)
    d.line([(100, 900), (930, 300)], fill=(40, 38, 40), width=14)
    cell(8, im)
    im = Image.new("RGB", (1024, 1024), (236, 230, 212))
    d = ImageDraw.Draw(im)
    st = bezier((520, 960), (480, 700), (560, 420), (500, 120), 30)
    d.line(st, fill=(80, 100, 60), width=12)
    for i in range(3, 29, 3):
        for sg in (-1, 1):
            leaf(d, st[i][0], st[i][1], -math.pi / 2 + sg * 1.0, 240 - i * 4, 74, (92, 120, 76), (64, 88, 52))
    cell(9, im)
    im = Image.new("RGB", (1024, 1024), (216, 208, 180))
    d = ImageDraw.Draw(im)
    d.polygon(bezier((0, 300), (300, 420), (500, 200), (1024, 360)) + bezier((1024, 520), (560, 380), (320, 620), (0, 470)), fill=(150, 184, 196))
    for i in range(26):
        a, b = (rng.uniform(0, 1024), rng.uniform(0, 1024)), (rng.uniform(0, 1024), rng.uniform(0, 1024))
        d.line([a, b], fill=rng.choice(((190, 110, 80), (236, 226, 190), (170, 160, 130))), width=rng.choice((4, 7, 12)))
    for i in range(1, 6):
        d.line([(i * 170, 0), (i * 170, 1024)], fill=(196, 186, 156), width=3)
        d.line([(0, i * 170), (1024, i * 170)], fill=(196, 186, 156), width=3)
    cell(10, im)
    im = Image.new("RGB", (1024, 1024), (70, 52, 40))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 640, 1024, 1024], fill=(116, 78, 50))
    d.polygon([(300, 660), (420, 660), (450, 420), (400, 330), (320, 330), (270, 420)], fill=(96, 120, 124))
    for i in range(11):
        f = rose(260, [hexc("#d9a0a0"), hexc("#e8c7b8"), hexc("#b86a6a"), hexc("#9a4a50")], hexc("#6f8052"))
        im.paste(f, (int(250 + rng.uniform(-130, 90)), int(110 + rng.uniform(-60, 130))), f)
    for x, c in ((640, (190, 90, 50)), (740, (206, 160, 60)), (700, (150, 60, 50))):
        d.ellipse([x - 66, 580, x + 66, 700], fill=c)
    cell(11, im.filter(ImageFilter.GaussianBlur(2)))

    # calendar, clock face, noticeboard paper, mirror-like dark (a switched-off screen)
    im = Image.new("RGB", (1024, 1024), (238, 236, 228))
    d = ImageDraw.Draw(im)
    p, _ = land(((130, 170, 206), (226, 224, 206)), (110, 128, 140), (86, 112, 88), (110, 124, 70), None, (120, 150, 170))
    im.paste(p.resize((1024, 500)), (0, 0))
    d = ImageDraw.Draw(im)
    for r in range(5):
        for c in range(7):
            n = r * 7 + c + 1
            if n <= 31:
                x, y = 90 + c * 140, 590 + r * 92
                d.text((x, y), str(n), font=font(48), fill=(190, 60, 50) if c > 4 else (60, 60, 62), anchor="mm")
                if n < 14:
                    d.line([(x - 36, y - 30), (x + 36, y + 30)], fill=(70, 90, 160), width=6)
                if n == 14:
                    d.ellipse([x - 48, y - 42, x + 48, y + 42], outline=(200, 40, 40), width=8)
    cell(12, im)
    im = Image.new("RGB", (1024, 1024), (236, 232, 216))
    d = ImageDraw.Draw(im)
    d.ellipse([20, 20, 1004, 1004], fill=(240, 236, 222), outline=(40, 38, 36), width=16)
    for h in range(12):
        a = math.radians(h * 30 - 90)
        d.text((512 + 390 * math.cos(a), 512 + 390 * math.sin(a)), str(12 if h == 0 else h), font=font(96), fill=(30, 30, 32), anchor="mm")
    for i in range(60):
        a = math.radians(i * 6)
        d.line([(512 + 460 * math.cos(a), 512 + 460 * math.sin(a)), (512 + 482 * math.cos(a), 512 + 482 * math.sin(a))], fill=(30, 30, 32), width=6)
    for ang, ln, w in ((2 * 30 + 5 - 90, 240, 30), (10 * 6 - 90, 360, 20)):           # ten past two
        a = math.radians(ang)
        d.line([(512 - 50 * math.cos(a), 512 - 50 * math.sin(a)), (512 + ln * math.cos(a), 512 + ln * math.sin(a))], fill=(24, 24, 26), width=w)
    d.ellipse([486, 486, 538, 538], fill=(24, 24, 26))
    cell(13, im)
    im = Image.new("RGB", (1024, 1024), (150, 112, 74))
    d = ImageDraw.Draw(im)
    for i in range(12):
        x, y, w, h = rng.uniform(40, 740), rng.uniform(40, 700), rng.uniform(170, 300), rng.uniform(190, 330)
        c = rng.choice(((240, 238, 228), (244, 226, 150), (196, 216, 226), (236, 200, 190)))
        d.rectangle([x, y, x + w, y + h], fill=c)
        for k in range(int(h / 26) - 1):
            d.line([(x + 16, y + 22 + k * 26), (x + w * rng.uniform(0.5, 0.92), y + 22 + k * 26)], fill=(110, 110, 114), width=5)
        d.ellipse([x + w / 2 - 9, y + 4, x + w / 2 + 9, y + 22], fill=(190, 50, 46))
    cell(14, im)
    im = Image.new("RGB", (1024, 1024), (236, 233, 224))                              # the back of a book page / letters
    d = ImageDraw.Draw(im)
    for k in range(26):
        d.line([(90, 90 + k * 34), (rng.uniform(600, 930), 90 + k * 34)], fill=(90, 90, 96), width=7)
    cell(15, im)
    a = arr(sheet)
    a *= (0.95 + 0.1 * spectral(N, 1.4, 101))[..., None]
    return img(a)


def pictures2():
    """Sixteen more, so that no two homes hang the same picture side by side."""
    N, C = 2048, 512
    sheet = Image.new("RGB", (N, N), (200, 196, 184))
    rng = random.Random(150)

    def cell(i, im, soft=2):
        sheet.paste(im.filter(ImageFilter.GaussianBlur(soft)).resize((C, C), Image.LANCZOS), ((i % 4) * C, (i // 4) * C))

    def sky(top, low):
        t = np.linspace(0, 1, 1024)[:, None, None]
        im = img(np.ones((1024, 1024, 3)) * (np.array(top) / 255 * (1 - t) + np.array(low) / 255 * t))
        return im, ImageDraw.Draw(im)

    def ridge(d, base, amp, c, sd, step=14, rough=30):
        r = random.Random(sd)
        d.polygon([(0, 1024)] + [(x, base - amp * (0.5 + 0.5 * math.sin(x / (110.0 + 31 * (sd % 5)) + sd)) - r.uniform(0, rough)) for x in range(0, 1040, step)] + [(1024, 1024)], fill=c)

    def tree(d, x, y, h, c, trunk=(60, 44, 34)):
        d.rectangle([x - h * 0.03, y - h * 0.4, x + h * 0.03, y], fill=trunk)
        for k in range(26):
            a, r = rng.uniform(0, 6.28), rng.uniform(0, h * 0.26)
            q = h * rng.uniform(0.07, 0.13)
            cx, cy = x + r * math.cos(a), y - h * 0.62 + r * 0.9 * math.sin(a)
            d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=shade(c, rng.uniform(0.75, 1.25))[:3])
    im, d = sky((86, 128, 172), (214, 222, 220))                              # a mountain lake
    for b, am, c, sd in ((430, 260, (120, 132, 152), 4), (520, 190, (86, 100, 118), 7), (600, 90, (58, 80, 74), 9)):
        ridge(d, b, am, c, sd, 22, 46)
    d.rectangle([0, 640, 1024, 1024], fill=(96, 126, 146))
    for k in range(60):
        y, x = rng.uniform(650, 1010), rng.uniform(-50, 1000)
        d.line([(x, y), (x + rng.uniform(40, 220), y)], fill=rng.choice(((132, 160, 176), (74, 100, 122))), width=5)
    cell(0, im)
    im, d = sky((156, 176, 186), (226, 214, 190))                             # boats at a quay
    d.rectangle([0, 520, 1024, 1024], fill=(82, 112, 120))
    for i in range(7):
        x, h = 60 + i * 150, rng.uniform(130, 230)
        d.rectangle([x, 520 - h, x + 120, 530], fill=rng.choice(((170, 96, 72), (206, 184, 140), (118, 128, 126), (190, 150, 96))))
        d.polygon([(x - 10, 520 - h), (x + 60, 470 - h), (x + 130, 520 - h)], fill=(92, 56, 46))
    for x, c in ((210, (178, 52, 44)), (520, (44, 78, 118)), (800, (222, 206, 160))):
        d.polygon([(x - 120, 690), (x + 130, 690), (x + 90, 760), (x - 90, 760)], fill=c)
        d.line([(x, 690), (x, 480)], fill=(54, 44, 38), width=9)
        d.polygon([(x + 8, 490), (x + 8, 670), (x + 96, 670)], fill=(232, 224, 204))
    cell(1, im)
    im, d = sky((196, 190, 172), (232, 216, 180))                             # autumn lane
    ridge(d, 640, 60, (150, 120, 70), 3)
    d.polygon([(430, 640), (560, 640), (800, 1024), (190, 1024)], fill=(172, 146, 110))
    for x, h in ((120, 520), (280, 380), (380, 280), (640, 290), (760, 420), (930, 560)):
        tree(d, x, 720 + h * 0.18, h, rng.choice(((186, 92, 34), (206, 136, 44), (156, 62, 34))))
    cell(2, im)
    im, d = sky((120, 136, 164), (214, 204, 206))                             # a village in snow
    ridge(d, 560, 110, (188, 196, 210), 6)
    d.rectangle([0, 620, 1024, 1024], fill=(232, 234, 238))
    for i in range(6):
        x, y = 90 + i * 160, 640 + (i % 2) * 70
        d.rectangle([x, y, x + 110, y + 90], fill=rng.choice(((146, 84, 62), (186, 160, 120), (110, 100, 98))))
        d.polygon([(x - 16, y + 4), (x + 55, y - 70), (x + 126, y + 4)], fill=(244, 246, 250))
        d.rectangle([x + 40, y + 34, x + 68, y + 60], fill=(250, 210, 120))
    cell(3, im)

    def people(i, bg, fg, sepia=False, border=60):
        im = Image.new("RGB", (1024, 1024), bg)
        d = ImageDraw.Draw(im)
        for x, h, w, c, hair in fg:
            d.ellipse([x - w, h + w * 1.25, x + w, h + w * 5.4], fill=c)
            d.ellipse([x - w * 0.46, h, x + w * 0.46, h + w * 1.25], fill=(208, 172, 144))
            d.pieslice([x - w * 0.54, h - w * 0.2, x + w * 0.54, h + w * 0.95], 175, 365, fill=hair)
        im = im.filter(ImageFilter.GaussianBlur(9))
        if sepia:
            im = img(np.asarray(im.convert("L"), np.float32)[..., None] / 255 * np.array([0.92, 0.80, 0.62], np.float32) + 0.03)
        ImageDraw.Draw(im).rectangle([0, 0, 1023, 1023], outline=(234, 229, 214), width=border)
        cell(i, im)
    people(4, (112, 138, 104), ((390, 260, 150, (34, 36, 44), (62, 44, 32)), (650, 290, 150, (236, 232, 222), (150, 100, 54))))
    people(5, (96, 120, 150), ((512, 330, 210, (150, 44, 46), (110, 74, 44)),))
    people(6, (164, 184, 196), tuple((150 + i * 145, 300 + 60 * (i % 2), 88, ((74, 96, 130), (186, 86, 66), (226, 200, 120), (88, 130, 96), (120, 80, 120), (210, 210, 200))[i], ((40, 30, 26), (120, 84, 50), (190, 190, 186))[i % 3]) for i in range(6)))
    people(7, (120, 116, 108), ((512, 230, 230, (56, 54, 56), (196, 194, 190)),), True, 80)
    im = Image.new("RGB", (1024, 1024), (228, 222, 206))                        # blocks of colour
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, c in ((80, 80, 460, 520, (58, 78, 96)), (500, 80, 940, 300, (214, 160, 70)), (500, 340, 700, 940, (184, 84, 62)), (740, 340, 940, 640, (232, 206, 180)), (80, 560, 460, 940, (150, 162, 140)), (740, 680, 940, 940, (38, 42, 48))):
        d.rectangle([x0, y0, x1, y1], fill=c)
    cell(8, im, 1)
    im = Image.new("RGB", (1024, 1024), (238, 234, 222))                        # one line that is a woman's back
    d = ImageDraw.Draw(im)
    for p in (((300, 200), (420, 100), (560, 160), (520, 300)), ((520, 300), (480, 400), (700, 420), (720, 620)), ((720, 620), (740, 800), (600, 860), (560, 960)), ((520, 300), (360, 420), (300, 560), (380, 700)), ((380, 700), (430, 800), (330, 860), (300, 960))):
        d.line(bezier(*p, n=40), fill=(36, 34, 36), width=11, joint="curve")
    d.ellipse([610, 150, 760, 300], fill=(206, 112, 78))
    cell(9, im, 1)
    im = Image.new("RGB", (1024, 1024), (226, 224, 206))                        # poppies
    d = ImageDraw.Draw(im)
    for x, y, r in ((330, 330, 150), (640, 250, 120), (560, 520, 170), (260, 600, 100), (780, 560, 110)):
        d.line(bezier((x, y), (x + 20, y + 200), (x - 60, 800), (500, 1010), 20), fill=(84, 104, 60), width=12)
        for a in (0.3, 1.9, 3.4, 5.0):
            d.ellipse([x + r * 0.4 * math.cos(a) - r * 0.7, y + r * 0.35 * math.sin(a) - r * 0.6, x + r * 0.4 * math.cos(a) + r * 0.7, y + r * 0.35 * math.sin(a) + r * 0.6], fill=shade((196, 58, 40), rng.uniform(0.8, 1.15))[:3])
        d.ellipse([x - r * 0.2, y - r * 0.2, x + r * 0.2, y + r * 0.2], fill=(40, 34, 40))
    cell(10, im)
    im, d = sky((18, 22, 44), (96, 60, 84))                                     # a city at night over water
    for i in range(26):
        x, h = i * 42 - 20, rng.uniform(90, 420)
        d.rectangle([x, 640 - h, x + 46, 640], fill=shade((38, 40, 58), rng.uniform(0.6, 1.3))[:3])
        for k in range(int(h / 26)):
            for q in range(3):
                if rng.random() < 0.4:
                    d.rectangle([x + 6 + q * 13, 630 - k * 26 - 12, x + 13 + q * 13, 630 - k * 26 - 2], fill=(246, 208, 128))
    d.rectangle([0, 640, 1024, 1024], fill=(26, 30, 50))
    for k in range(120):
        x, y = rng.uniform(0, 1000), rng.uniform(650, 900)
        d.line([(x, y), (x + rng.uniform(10, 40), y)], fill=rng.choice(((190, 150, 96), (90, 80, 110))), width=4)
    cell(11, im, 1)
    im, d = sky((206, 188, 150), (182, 160, 120))                               # an old steamer
    d.rectangle([0, 640, 1024, 1024], fill=(98, 112, 108))
    d.polygon([(120, 560), (900, 560), (840, 700), (190, 700)], fill=(46, 40, 42))
    d.rectangle([260, 470, 760, 560], fill=(216, 202, 170))
    for x in (380, 520, 650):
        d.polygon([(x, 470), (x + 60, 470), (x + 48, 300), (x - 6, 300)], fill=(160, 60, 44))
        for k in range(9):
            q = 30 + k * 11
            d.ellipse([x - 40 - k * 44 - q, 280 - k * 20 - q * 0.7, x - 40 - k * 44 + q, 280 - k * 20 + q * 0.7], fill=(126 + k * 5, 112 + k * 5, 98 + k * 4))
    cell(12, im)
    im, d = sky((222, 214, 196), (236, 228, 206))                               # a big wave, printed in three blues
    for k, c in enumerate(((168, 192, 200), (84, 124, 150), (34, 66, 100))):
        p = [(0, 1024)] + bezier((0, 560 + k * 110), (280, 200 + k * 150), (520, 250 + k * 140), (700, 560 + k * 110), 30) + bezier((700, 560 + k * 110), (800, 700 + k * 80), (900, 640 + k * 90), (1024, 560 + k * 130), 20) + [(1024, 1024)]
        d.polygon(p, fill=c)
    d.ellipse([690, 130, 860, 300], fill=(196, 74, 50))
    cell(13, im, 1)
    im, d = sky((140, 170, 190), (218, 222, 208))                               # cattle in a water meadow
    ridge(d, 520, 40, (96, 120, 84), 8)
    d.rectangle([0, 560, 1024, 1024], fill=(118, 138, 74))
    for x, y, k in ((260, 700, 1.0), (560, 660, 0.7), (760, 780, 1.3)):
        c = rng.choice(((92, 56, 40), (48, 42, 42), (206, 196, 180)))
        d.ellipse([x - 90 * k, y - 46 * k, x + 90 * k, y + 40 * k], fill=c)
        d.ellipse([x + 70 * k, y - 60 * k, x + 130 * k, y - 10 * k], fill=c)
        for q in (-66, -44, 44, 64):
            d.rectangle([x + q * k, y + 20 * k, x + (q + 13) * k, y + 100 * k], fill=shade(c, 0.8)[:3])
    cell(14, im)
    im = Image.new("RGB", (1024, 1024), (44, 62, 58))                           # moths, pinned
    d = ImageDraw.Draw(im)
    for i in range(9):
        x, y, c = 190 + (i % 3) * 320, 190 + (i // 3) * 320, rng.choice(((206, 176, 120), (166, 104, 70), (222, 214, 196), (120, 128, 110)))
        for sg in (-1, 1):
            d.polygon([(x, y - 30), (x + sg * 120, y - 90), (x + sg * 130, y - 10), (x, y + 20)], fill=c)
            d.polygon([(x, y + 6), (x + sg * 100, y + 14), (x + sg * 74, y + 86), (x, y + 44)], fill=shade(c, 0.8)[:3])
            d.ellipse([x + sg * 76 - 14, y - 60, x + sg * 76 + 14, y - 32], fill=(40, 34, 32))
        d.ellipse([x - 11, y - 50, x + 11, y + 62], fill=(38, 32, 30))
    cell(15, im, 1)
    a = arr(sheet)
    a *= (0.92 + 0.16 * spectral(N, 1.4, 151))[..., None]
    return img(a)


def drawings():
    """An engineer's sheets, 2 x 2: a truss elevation, her crack survey of this very block, a reading log, a board label."""
    N, C = 2048, 1024
    sheet = Image.new("RGB", (N, N), (228, 226, 216))
    rng = random.Random(140)
    ink, red, pale = (44, 56, 82), (178, 44, 38), (150, 158, 172)

    def page(tint):
        im = Image.new("RGB", (1024, 1024), tint)
        d = ImageDraw.Draw(im)
        d.rectangle([28, 28, 996, 996], outline=ink, width=4)
        d.rectangle([640, 880, 996, 996], outline=ink, width=3)
        for y in (910, 940, 968):
            d.line([(640, y), (996, y)], fill=ink, width=2)
        return im, d
    im, d = page((232, 231, 222))
    y0, y1, x0, n = 520, 320, 90, 10                                      # Warren truss with its dimensions
    w = 840 / n
    d.line([(x0, y0), (x0 + 840, y0)], fill=ink, width=9)
    d.line([(x0 + w / 2, y1), (x0 + 840 - w / 2, y1)], fill=ink, width=9)
    for i in range(n):
        a, b, c = (x0 + i * w, y0), (x0 + (i + 0.5) * w, y1), (x0 + (i + 1) * w, y0)
        d.line([a, b, c], fill=ink, width=5)
        d.line([(c[0], y0 + 30), (c[0], y0 + 74)], fill=ink, width=2)
        d.text(((a[0] + c[0]) / 2, y0 + 96), "3.50", font=font(24), fill=ink, anchor="mm")
    d.line([(x0, y0 + 52), (x0 + 840, y0 + 52)], fill=ink, width=2)
    for x in (x0, x0 + 840):
        d.polygon([(x, y0 + 6), (x - 34, y0 + 60), (x + 34, y0 + 60)], outline=ink, width=4)
    for k in range(14):
        d.line([(90, 700 + k * 17), (90 + rng.uniform(260, 480), 700 + k * 17)], fill=pale, width=5)
    d.text((818, 925), "TRUSS 4  ELEVATION", font=font(26), fill=ink, anchor="mm")
    d.text((330, 230), "check node 7!", font=font(44), fill=red, anchor="mm")
    d.ellipse([x0 + 6.5 * w - 46, y1 - 46, x0 + 6.5 * w + 46, y1 + 46], outline=red, width=6)
    sheet.paste(im, (0, 0))
    im, d = page((233, 231, 220))                                          # the block's back, floor by floor, with the cracks in red
    bx, by, bw, bh = 170, 130, 560, 660
    for i in range(4):
        d.line([(bx + bw * i / 3, by), (bx + bw * i / 3, by + bh)], fill=ink, width=7)
    for j in range(7):
        d.line([(bx, by + bh * j / 6), (bx + bw, by + bh * j / 6)], fill=ink, width=7)
    for i in range(3):
        for j in range(6):
            for q in (0.22, 0.62):
                x, y = bx + bw * (i + q) / 3, by + bh * (j + 0.32) / 6
                d.rectangle([x, y, x + 34, y + 46], outline=pale, width=3)
    for sx, sy, ln, a in ((bx + 30, by + bh - 6, 15, -1.2), (bx + 210, by + bh - 4, 22, -1.45), (bx + 372, by + bh * 0.62, 12, -1.7), (bx + 516, by + bh - 6, 9, -1.8)):
        p = [(sx, sy)]
        for k in range(ln):
            a += rng.uniform(-0.45, 0.45) * 0.8
            a = max(-2.3, min(-0.8, a))
            p.append((p[-1][0] + 26 * math.cos(a), p[-1][1] + 26 * math.sin(a)))
        d.line(p, fill=red, width=6, joint="curve")
        d.text((p[-1][0] + 40, p[-1][1]), "%.1f" % rng.uniform(1.2, 6.8), font=font(30), fill=red, anchor="mm")
    for x, y, t in ((bx + 30, by + bh * 0.58, "7"), (bx + bw + 46, by + bh * 0.55, "3")):       # her gauges: 7 is her own wall, 3 the stair
        d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=(233, 231, 220), outline=red, width=5)
        d.text((x, y), t, font=font(34), fill=red, anchor="mm")
    d.text((bx + bw + 76, by + bh * 0.55 + 48), "east stair", font=font(28), fill=red, anchor="mm")
    d.text((818, 912), "HALLORAN COURT", font=font(28), fill=ink, anchor="mm")
    d.text((818, 954), "CRACK WIDTHS, mm", font=font(24), fill=ink, anchor="mm")
    for k in range(6):
        d.text((840, 170 + k * 44), "%d.  %.1f" % (k + 1, 0.8 + k * k * 0.21), font=font(34), fill=red if k > 3 else ink, anchor="lm")
    sheet.paste(im, (C, 0))
    im, d = page((236, 233, 214))                                          # the readings climb
    for i in range(11):
        d.line([(110 + i * 80, 130), (110 + i * 80, 700)], fill=(196, 206, 214), width=3)
        d.line([(110, 130 + i * 57), (910, 130 + i * 57)], fill=(196, 206, 214), width=3)
    d.line([(110, 130), (110, 700), (910, 700)], fill=ink, width=6)
    p = [(110 + i * 80, 690 - 5.2 * i ** 2) for i in range(11)]
    d.line(p, fill=red, width=7)
    for q in p:
        d.ellipse([q[0] - 11, q[1] - 11, q[0] + 11, q[1] + 11], fill=red)
    d.text((500, 78), "GAUGE 7   WEST WALL", font=font(40), fill=ink, anchor="mm")
    d.text((560, 300), "not settling", font=font(58), fill=red, anchor="mm")
    for k in range(7):
        d.line([(110, 760 + k * 24), (110 + rng.uniform(260, 470), 760 + k * 24)], fill=(80, 88, 110), width=6)
    sheet.paste(im, (0, C))
    im = Image.new("RGB", (1024, 1024), (214, 212, 202))                    # the list inside the fuse board's door, and a dial
    d = ImageDraw.Draw(im)
    for k, t in enumerate(("1  COOKER", "2  SOCKETS", "3  SOCKETS", "4  WATER", "5  LIGHTS", "6  LIGHTS", "7", "8")):
        d.text((60, 70 + k * 62), t, font=font(44), fill=(50, 50, 54), anchor="lm")
        d.line([(50, 102 + k * 62), (600, 102 + k * 62)], fill=(150, 148, 140), width=3)
    d.rectangle([660, 60, 980, 260], fill=(30, 32, 34))
    d.text((820, 160), "041872", font=font(70), fill=(226, 222, 200), anchor="mm")
    d.polygon([(820, 380), (690, 610), (950, 610)], fill=(214, 172, 40), outline=(30, 30, 30), width=12)
    d.polygon([(836, 440), (790, 530), (822, 530), (806, 590), (856, 502), (824, 502)], fill=(30, 30, 30))
    sheet.paste(im, (C, C))
    a = arr(sheet)
    a *= (0.93 + 0.14 * spectral(N, 1.5, 141))[..., None]
    return img(a)


def books():
    """Spines side by side: 1.0 m of shelf across, one shelf high; four rows of different books."""
    im = Image.new("RGB", (2048, 1024), (30, 24, 20))
    d = ImageDraw.Draw(im)
    rng = random.Random(110)
    pal = ("#7a2e2a", "#2f4a63", "#c9b88f", "#3f5a44", "#d8d2c2", "#8a5a2e", "#2a2a2e", "#a8763c", "#5c3552", "#b8483c", "#4d6a78", "#e0d6b8", "#6b6f3c")
    for r in range(4):
        x = 0.0
        while x < 2048:
            w, h = rng.uniform(26, 74), rng.uniform(170, 246)
            c = hexc(rng.choice(pal))[:3]
            y1 = (r + 1) * 256 - 2
            d.rectangle([x, y1 - h, min(2047, x + w - 2), y1], fill=c)
            d.line([(x + 2, y1 - h), (x + 2, y1)], fill=shade(c, 1.35)[:3], width=3)
            d.line([(x + w - 4, y1 - h), (x + w - 4, y1)], fill=shade(c, 0.6)[:3], width=3)
            t = shade(c, 1.9)[:3] if sum(c) < 330 else shade(c, 0.35)[:3]
            for f in (0.12, 0.16, 0.84):
                if rng.random() < 0.7:
                    d.line([(x + 4, y1 - h * f), (x + w - 6, y1 - h * f)], fill=t, width=4)
            if w > 34:
                yy = y1 - h * 0.76
                while yy < y1 - h * 0.3:
                    q = rng.uniform(8, 26)
                    d.rectangle([x + w * 0.36, yy, x + w * 0.62, yy + q], fill=t)
                    yy += q + 9
            x += w
    return im.resize((1024, 512), Image.LANCZOS)


def cardboard():
    a = np.ones((S, S, 3), np.float32) * np.array([0.52, 0.375, 0.235], np.float32)
    a *= (0.86 + 0.28 * spectral(S, 1.5, 120))[..., None] * (0.96 + 0.08 * spectral(S, 0.3, 121, (0.05, 1.0)))[..., None]
    im = img(a)
    d = ImageDraw.Draw(im)
    for x, y, s in ((250, 300, "KITCHEN"), (700, 760, "BOOKS"), (720, 250, "BEDROOM"), (270, 800, "FRAGILE")):
        d.text((x, y), s, font=font(92), fill=(46, 38, 34), anchor="mm")
        d.line([(x - 190, y + 66), (x + 180, y + 60)], fill=(46, 38, 34), width=7)
    return im


# ------------------------------------------------------------------ everything
def make():
    T = {}
    T["T_Home_W_Rosebud_BC"] = w_rosebud
    T["T_Home_W_Orange70_BC"] = w_orange70
    T["T_Home_W_Damask_BC"] = w_damask
    T["T_Home_W_Stripe_BC"] = w_stripe
    T["T_Home_W_Stars_BC"] = w_stars
    T["T_Home_W_Balloons_BC"] = w_balloons
    T["T_Home_W_Trellis_BC"] = w_trellis
    T["T_Home_W_GeoGrey_BC"] = w_geogrey
    T["T_Home_W_Leaves_BC"] = w_leaves
    T["T_Home_W_Fruit_BC"] = w_fruit
    T["T_Home_W_Ditsy_BC"] = w_ditsy
    T["T_Home_W_Grasscloth_BC"] = w_grasscloth
    T["T_Home_W_Ticking_BC"] = w_ticking
    T["T_Home_W_Birds_BC"] = w_birds
    T["T_Home_W_Flower70_BC"] = w_flower70
    T["T_Home_Woodchip_BC"] = lambda: paint(h_woodchip(), 0.5)
    T["T_Home_Woodchip_N"] = lambda: normal_from(h_woodchip(), 3.0)
    T["T_Home_Paint_BC"] = lambda: paint(spectral(S, 1.0, 43), 0.5)
    T["T_Home_Tile150_BC"] = lambda: tiles(4, 4, False, 44, 7)[0]
    T["T_Home_Tile150_N"] = lambda: normal_from(tiles(4, 4, False, 44)[1], 5.0)
    T["T_Home_TileMetro_BC"] = lambda: tiles(3, 8, True, 45)[0]
    T["T_Home_TileMetro_N"] = lambda: normal_from(tiles(3, 8, True, 45)[1], 5.0)
    T["T_Home_TilePlain_BC"] = lambda: tiles(5, 5, False, 46)[0]
    T["T_Home_TilePlain_N"] = lambda: normal_from(tiles(5, 5, False, 46)[1], 5.0)
    T["T_Home_CarpetTwist_BC"] = lambda: carpet_twist()[0]
    T["T_Home_Carpet_N"] = lambda: normal_from(ndi.gaussian_filter(carpet_twist()[1], 1.0, mode="wrap"), 9.0)
    T["T_Home_CarpetAxminster_BC"] = carpet_axminster
    T["T_Home_Lino70_BC"] = lino70
    T["T_Home_LinoCheck_BC"] = lino_check
    T["T_Home_Laminate_BC"] = lambda: planks(6, 1, 57, (0.33, 0.20, 0.10), (0.66, 0.47, 0.29))[0]
    T["T_Home_Planks_N"] = lambda: normal_from(planks(6, 1, 57, (0, 0, 0), (1, 1, 1))[1], 2.5)
    T["T_Home_Parquet_BC"] = parquet
    T["T_Home_WoodGrain_BC"] = lambda: img(np.repeat(1 - wood_grain(65, 7.0)[..., None], 3, -1))
    T["T_Home_WoodGrain_N"] = lambda: normal_from(1 - wood_grain(65, 7.0), 1.2)
    T["T_Home_Weave_BC"] = lambda: weave()[0]
    T["T_Home_Weave_N"] = lambda: normal_from(weave()[1], 3.5)
    T["T_Home_Plaid_BC"] = plaid
    T["T_Home_RugPersian_BC"] = rug_persian
    T["T_Home_RugRoads_BC"] = rug_roads
    T["T_Home_Grunge_M"] = grunge
    T["T_Home_Plaster_BC"] = lambda: cracked_plaster()[0]
    T["T_Home_Plaster_N"] = lambda: normal_from(cracked_plaster()[1], 2.2)
    T["T_Home_Fracture_BC"] = lambda: fracture()[0]
    T["T_Home_Fracture_N"] = lambda: normal_from(fracture()[1], 5.0)
    T["T_Home_Pictures_BC"] = pictures
    T["T_Home_Pictures2_BC"] = pictures2
    T["T_Home_Drawings_BC"] = drawings
    T["T_Home_Books_BC"] = books
    T["T_Home_Cardboard_BC"] = cardboard
    return T


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "home", "tex")
    pick = sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    for name, fn in make().items():
        if pick and not any(p in name for p in pick):
            continue
        im = fn()
        im.save(os.path.join(out, name + ".png"))
        print(name, im.size, os.path.getsize(os.path.join(out, name + ".png")) // 1024, "KB", flush=True)


if __name__ == "__main__":
    main()
