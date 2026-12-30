# ==========================================================================
#  THE DROP  -  what is printed, and what is seen through the window, in the kitchen of the cutscene "Low Bank, 2:14 a.m." (plain Python: numpy, Pillow)
#      python3 blender/td_kitchen_prints.py <folder>        T_Cut_Print_BC, T_Cut_News_BC, T_Cut_Outside_BC, T_Cut_Rain_M, T_Cut_Steam_M, T_Cut_Marks_M (png)
#  All names in it are invented: the box holds a generic painkiller by its substance, the paper is the town's own, the Graybridge Echo.
#  T_Cut_Rain_M: red and green the slope of the water (0.5 none), blue where there is water, for the window pane's material.
# ==========================================================================
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
R = np.random.default_rng(4)


def font(names, size):
    import subprocess
    for n in names:
        q = subprocess.run(["fc-match", "-f", "%{file}", n], capture_output=True, text=True).stdout
        if q and os.path.exists(q):
            return ImageFont.truetype(q, size)
    return ImageFont.load_default()


SANS, SANSB, SERIF, SERIFB = ["Fira Sans", "DejaVu Sans"], ["Fira Sans:bold", "DejaVu Sans:bold"], ["Gelasio", "Liberation Serif"], ["Gelasio:bold", "Liberation Serif:bold"]


def fit(d, xy, w, text, names, size, fill, anchor="la"):
    f = font(names, size)
    while d.textlength(text, font=f) > w and size > 6:
        size -= 2
        f = font(names, size)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)
    return size


def grain(im, k=3.0, blur=0.0):
    a = np.asarray(im, float)
    n = R.normal(0, k, a.shape[:2])[..., None]
    a = np.clip(a + n, 0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def box():
    """The tablet box: cells as td_kitchen_set.py's Medicine reads them (u, v from below, width, height)."""
    N = 1024
    im = Image.new("RGB", (N, N), (238, 238, 232))
    d = ImageDraw.Draw(im)
    top, front, end = (0.02, 0.76, 0.46, 0.23), (0.02, 0.655, 0.46, 0.095), (0.02, 0.55, 0.23, 0.095)
    px = lambda c: (c[0] * N, (1 - c[1] - c[3]) * N, (c[0] + c[2]) * N, (1 - c[1]) * N)
    blue, teal, ink = (33, 74, 128), (74, 150, 160), (28, 34, 44)
    x0, y0, x1, y1 = px(top)
    d.rectangle((x0, y0, x1, y1), fill=(243, 243, 238))
    d.rectangle((x0, y1 - 62, x1, y1), fill=blue)
    d.rectangle((x0, y1 - 70, x1, y1 - 62), fill=teal)
    fit(d, (x0 + 22, y0 + 24), 330, "Paracetamol", SANSB, 62, blue)
    fit(d, (x0 + 24, y0 + 92), 200, "500 mg tablets", SANS, 32, ink)
    fit(d, (x0 + 24, y1 - 52), 260, "16 tablets", SANSB, 34, (240, 240, 236))
    fit(d, (x0 + 230, y1 - 46), 220, "For pain and fever", SANS, 24, (214, 226, 236))
    d.ellipse((x1 - 92, y0 + 74, x1 - 24, y0 + 142), outline=teal, width=7)
    d.line((x1 - 74, y0 + 108, x1 - 42, y0 + 108), fill=teal, width=7)
    x0, y0, x1, y1 = px(front)
    d.rectangle((x0, y0, x1, y1), fill=blue)
    fit(d, (x0 + 20, y0 + 22), 260, "Paracetamol 500 mg", SANSB, 40, (242, 242, 238))
    for i, t in enumerate(("Do not take more than eight tablets in 24 hours.", "Keep out of the sight and reach of children.")):
        fit(d, (x1 - 178, y0 + 24 + i * 24), 166, t, SANS, 13, (222, 230, 236))
    x0, y0, x1, y1 = px(end)
    d.rectangle((x0, y0, x1, y1), fill=(243, 243, 238))
    fit(d, (x0 + 14, y0 + 14), 200, "Paracetamol 500 mg", SANSB, 22, blue)
    for i in range(46):
        d.rectangle((x0 + 16 + i * 4, y0 + 46, x0 + 16 + i * 4 + R.integers(1, 4), y0 + 82), fill=ink)
    return grain(im, 2.0)


WORDS = ("the council of rain in and for a street on was with that her have from river said water they this road were at pump one week night house new some are not will of the to after school year bus before shop open market "
         "Ferry Graybridge morning Tide Lane people works harbour open bridge weather park library evening children town").split()


def column(d, x, y, w, h, f, ink, lead):
    end = y + h
    while y < end:
        line, first = "", True
        while True:
            q = str(R.choice(WORDS))
            if d.textlength(line + " " + q, font=f) > w:
                break
            line = q if first else line + " " + q
            first = False
        ws = line.split(" ")
        if len(ws) > 1:
            gap = (w - sum(d.textlength(q, font=f) for q in ws)) / (len(ws) - 1)
            cx = x
            for q in ws:
                d.text((cx, y), q, font=f, fill=ink)
                cx += d.textlength(q, font=f) + gap
        y += lead


def news():
    """The top half of the front page, as it lies folded: 0.30 x 0.38 m, the fold on the left in the picture's frame (u right, v up)."""
    W, H = 1240, 1580
    im = Image.new("RGB", (W, H), (201, 196, 181))
    d = ImageDraw.Draw(im)
    ink, grey = (38, 36, 36), (96, 92, 88)
    f = font(SERIFB, 128)
    while d.textlength("Graybridge Echo", font=f) > W - 150:
        f = font(SERIFB, f.size - 4)
    d.text((W / 2, 66), "Graybridge Echo", font=f, fill=ink, anchor="ma")
    d.line((60, 232, W - 60, 232), fill=ink, width=3)
    fs = font(SERIF, 26)
    d.text((66, 240), "The paper for the town and the river", font=fs, fill=ink)
    d.text((W - 66, 240), "Monday", font=fs, fill=ink, anchor="ra")
    d.line((60, 280, W - 60, 280), fill=ink, width=3)
    f = font(SERIFB, 112)
    for i, t in enumerate(("Ninth day of rain:", "river still rising")):
        while d.textlength(t, font=f) > W - 140:
            f = font(SERIFB, f.size - 4)
        d.text((64, 300 + i * 116), t, font=f, fill=ink)
    # the picture: the river under a bridge, seen from the quay, in coarse print
    px, py, pw, ph = 64, 566, 736, 500
    u, v = np.meshgrid(np.linspace(0, 1, pw), np.linspace(0, 1, ph))
    g = 0.72 - 0.25 * v + 0.05 * np.sin(u * 5 + v * 3)
    sky = v < 0.45
    from numpy import exp
    town = v > 0.45 - 0.05 * (np.sin(u * 23) > 0.1) - 0.05 * (np.sin(u * 41 + 1) > 0.55) - 0.03
    g = np.where(town & sky, 0.33 + 0.05 * np.sin(u * 160), g)
    arch = np.zeros_like(g, bool)
    for c in (0.2, 0.5, 0.8):
        arch |= ((u - c) / 0.125) ** 2 + ((v - 0.66) / 0.17) ** 2 < 1
    deck = (v > 0.42) & (v < 0.66) & ~arch
    g = np.where(deck, 0.40 + 0.03 * np.sin(v * 260), g)
    water = v >= 0.62
    wav = 0.45 + 0.12 * np.sin(v * v * 190 + 3 * np.sin(u * 9)) + 0.10 * np.sin(u * 40 + v * 90)
    g = np.where(water & ~deck, wav - 0.12 * exp(-((v - 0.64) / 0.03) ** 2), g)
    g = np.clip(g + R.normal(0, 0.05, g.shape), 0, 1)
    dots = 0.5 + 0.25 * (np.sin((u * pw + v * ph) * 1.05) + np.sin((u * pw - v * ph) * 1.05))
    g = np.clip((g - dots) * 2.2 + 0.5, 0, 1)[..., None]
    pic = g * np.array([201, 196, 181]) + (1 - g) * np.array([46, 44, 44])
    im.paste(Image.fromarray(pic.astype(np.uint8)), (px, py))
    fb = font(SERIF, 23)
    d.text((px, py + ph + 8), "The Tamsin at Ferry Bridge yesterday evening.", font=font(SERIF, 25), fill=grey)
    column(d, 836, 572, 336, 960, fb, ink, 27)
    column(d, 64, 1130, 352, 430, fb, ink, 27)
    column(d, 440, 1130, 360, 430, fb, ink, 27)
    d.line((818, 572, 818, H - 40), fill=grey, width=1)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(0.7)), float)
    a = a + R.normal(0, 4, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def outside():
    """What a first-floor window on Low Bank shows at two in the morning: the terrace over the road, two sodium lamps, a lit window, all of it soft."""
    W, H = 1024, 1024
    y, x = np.mgrid[0:H, 0:W].astype(float)
    y, x = y / H, x / W
    a = np.zeros((H, W, 3))
    a += np.array([0.050, 0.034, 0.024]) * (0.6 + 0.7 * np.exp(-((y - 0.50) / 0.25) ** 2))[..., None]          # the town's glow in the rain
    roof = 0.42 + 0.018 * np.sin(x * 3)
    k = 1 / (1 + np.exp(-(y - roof) / 0.006))[..., None]
    wall = np.array([0.028, 0.017, 0.011]) * (0.6 + 1.5 * np.exp(-((x - 0.24) / 0.20) ** 2) + 1.2 * np.exp(-((x - 0.88) / 0.16) ** 2))[..., None]
    a = a * (1 - k) + wall * k
    win = np.zeros((H, W))
    for i in range(7):
        for r0 in (0.485, 0.625):
            cx = 0.075 + i * 0.142
            win = np.maximum(win, ((abs(x - cx) < 0.030) & (abs(y - r0) < 0.040)).astype(float))
            if (i, r0) == (2, 0.485):
                a += ((abs(x - cx) < 0.028) & (abs(y - r0) < 0.038))[..., None] * np.array([0.60, 0.33, 0.12])
            if (i, r0) == (1, 0.625):
                a += ((abs(x - cx) < 0.028) & (abs(y - r0) < 0.038))[..., None] * np.array([0.10, 0.13, 0.20])
    a *= (1 - 0.45 * win * (a.sum(2) < 0.4))[..., None]
    road = 1 / (1 + np.exp(-(y - 0.80) / 0.008))
    wet = np.exp(-((x - 0.24) / 0.05) ** 2) + 0.8 * np.exp(-((x - 0.885) / 0.045) ** 2) + 0.12
    a = a * (1 - road[..., None]) + (road * wet * (0.75 + 0.25 * np.sin(y * 260 + 3 * np.sin(x * 30))))[..., None] * np.array([0.34, 0.17, 0.045])
    img = a
    lamps = np.zeros_like(a)
    for cx, cy, p in ((0.24, 0.335, 1.0), (0.885, 0.36, 0.75)):
        r = np.hypot((x - cx), (y - cy))
        lamps += (np.exp(-(r / 0.013) ** 2) * 16 + np.exp(-(r / 0.05) ** 1.3) * 0.75 + 0.05 / (0.06 + r) * 0.22)[..., None] * p * np.array([1.0, 0.50, 0.13])
        lamps[..., :] += ((abs(x - cx) < 0.0035) & (y > cy) & (y < 0.82))[..., None] * -0.004
    img = np.clip(img + lamps, 0, None)
    # out of focus, as the eye in the room has it
    from numpy.fft import fft2, ifft2
    fy, fx = np.fft.fftfreq(H)[:, None], np.fft.fftfreq(W)[None, :]
    g = np.exp(-2 * (np.pi * 5.0) ** 2 * (fx * fx + fy * fy))
    img = np.stack([np.real(ifft2(fft2(img[..., i]) * g)) for i in range(3)], -1)
    img = np.clip(img, 0, None)
    img = img / (1 + 0.55 * img)                                           # the lamps' cores keep their colour
    s = np.where(img <= 0.0031308, img * 12.92, 1.055 * np.power(np.maximum(img, 1e-9), 1 / 2.4) - 0.055)
    return Image.fromarray((np.clip(s, 0, 1) * 255 + R.uniform(-0.5, 0.5, s.shape)).clip(0, 255).astype(np.uint8))


def rain():
    """Drops and runs on the pane, 0.65 x 0.65 m a tile: height, then its slope."""
    N = 1024
    h = np.zeros((N, N))
    yy, xx = np.mgrid[-24:25, -24:25].astype(float)

    def drop(cx, cy, r, k=1.25):
        d = np.clip(1 - (xx / r) ** 2 - (yy / (r * k)) ** 2, 0, None) ** 0.5 * r
        ys, xs = (np.arange(-24, 25) + int(cy)) % N, (np.arange(-24, 25) + int(cx)) % N
        h[np.ix_(ys, xs)] = np.maximum(h[np.ix_(ys, xs)], d)
    for i in range(5200):
        drop(R.uniform(0, N), R.uniform(0, N), 1.2 + 1.6 * R.random() ** 2)
    for i in range(900):
        drop(R.uniform(0, N), R.uniform(0, N), 2.6 + 4.6 * R.random() ** 2.4)
    for i in range(26):                                                    # runs: a swept path with a fat drop at its foot
        x, y, ln = R.uniform(0, N), R.uniform(0, N), int(R.uniform(160, 760))
        for s in range(0, ln, 1):
            x += 0.55 * np.sin(s * 0.021 + i) + R.normal(0, 0.28)
            ys, xs = (np.arange(-24, 25) + int(y + s)) % N, (np.arange(-24, 25) + int(x)) % N
            h[np.ix_(ys, xs)] *= 1 - np.exp(-(xx ** 2 + yy ** 2) / 34.0)
            if R.random() < 0.055:
                drop(x + R.normal(0, 1.0), y + s, R.uniform(1.4, 3.0))
        drop(x, y + ln, R.uniform(5.5, 8.0), 1.5)
    from numpy.fft import fft2, ifft2
    f = np.fft.fftfreq(N)
    g = np.exp(-2 * (np.pi * 0.8) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    h = np.real(ifft2(fft2(h) * g))
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    m = np.clip(h / 1.6, 0, 1)
    a = np.stack([0.5 + 0.30 * np.clip(gx, -1.6, 1.6), 0.5 + 0.30 * np.clip(gy, -1.6, 1.6), m], -1)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def marks():
    """What years of use left on the table's top (0.68 x 1.08 m, u east, v north): tea rings, wiping, scratches with dirt in them, crumbs by the
    plate. It multiplies the paint: 1 is untouched."""
    W, H = 2048, 3072
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x / W - 0.5) * 0.68, (0.5 - y / H) * 1.08                       # metres from the table's middle
    a = np.ones((H, W, 3), np.float32)

    def noise(scale, seed, stretch=1.0):
        q = np.random.default_rng(seed)
        n = q.random((max(4, int(1.08 / scale)) + 3, max(4, int(0.68 / scale * stretch)) + 3)).astype(np.float32)
        return np.asarray(Image.fromarray(n).resize((W, H), Image.BICUBIC))
    a *= (1 - 0.055 * noise(0.16, 1) - 0.035 * noise(0.03, 2))[..., None]
    ang = 0.35 * np.sin(X * 9 + 1) + 0.25                                   # the cloth goes round in arcs
    st = np.sin((X * np.cos(ang) + Y * np.sin(ang)) * 900 + 9 * noise(0.05, 3)) * noise(0.10, 4)
    a *= (1 - 0.018 * np.clip(st, 0, 1))[..., None]

    def ring(cx, cy, r, dark, seed, frm=0.0, to=6.3):
        n = noise(0.008, seed)
        d = np.hypot(X - cx, Y - cy)
        t = np.mod(np.arctan2(Y - cy, X - cx) - frm, 2 * np.pi)
        part = np.clip(t / 0.35, 0, 1) * np.clip((to - frm - t) / 0.35, 0, 1)
        w = 0.0009 + 0.0011 * n
        line = np.exp(-((d - r) / w) ** 2) * (0.45 + 0.9 * n) + 0.30 * np.exp(-((d - r + 0.0022) / 0.0026) ** 2) * (d < r + 0.001)
        k = np.clip(line * part * dark, 0, 1)[..., None]
        a[...] = a * (1 - k * (1 - np.array([0.72, 0.52, 0.33], np.float32)))
    ring(-0.022, -0.440, 0.0360, 0.85, 11, 0.4, 5.4)                        # by the glass and the mug: she sits here
    ring(0.060, -0.395, 0.0362, 0.42, 12, 2.0, 6.0)
    ring(-0.190, 0.080, 0.0360, 0.40, 13)
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    q = np.random.default_rng(8)
    for i in range(150):                                                    # scratches
        cx, cy, t, ln = q.uniform(0, W), q.uniform(0, H), q.normal(1.2, 0.7), q.uniform(20, 330) * q.random()
        k = q.uniform(-0.0012, 0.0012)
        pts = [(cx + np.cos(t + k * j) * j, cy + np.sin(t + k * j) * j) for j in np.linspace(0, ln, 9)]
        d.line(pts, fill=(120, 100, 78, int(q.uniform(14, 62))), width=int(q.choice([1, 1, 2])))
    for i in range(46):                                                     # a few crumbs that missed the plate
        cx, cy = (0.115 + 0.055 * q.normal()) / 0.68 + 0.5, 0.5 - (-0.285 + 0.050 * q.normal()) / 1.08
        r = 0.8 + 1.9 * q.random() ** 2.5
        pts = [(cx * W + r * q.uniform(0.6, 1.4) * np.cos(t), cy * H + r * q.uniform(0.6, 1.4) * np.sin(t)) for t in np.linspace(0, 5.4, 7)]
        d.polygon([(u + 0.8, v + 1.4) for u, v in pts], fill=(70, 52, 34, 110))
        d.polygon(pts, fill=(170, 122, 70, 225))
    return im.filter(ImageFilter.GaussianBlur(0.6))


def steam():
    """Wisps for the steam over the mug, repeating upwards: red a fine pattern, green a broad slow one, blue a second fine one."""
    N = 512
    y, x = np.mgrid[0:N, 0:N] / N
    f = np.fft.fftfreq(N) * N
    k = np.hypot(f[:, None], f[None, :])

    def field(seed, lo, power):
        q = np.random.default_rng(seed)
        z = np.fft.fft2(q.normal(size=(N, N)))
        a = np.where(k < 1, 0, 1 / np.maximum(k, lo) ** power)
        v = np.real(np.fft.ifft2(z * a))
        return (v - v.mean()) / v.std()

    def warped(seed):
        # threads: where a stretched field passes through zero, bent by a slower one
        w1, w2 = field(seed + 1, 2, 2.4), field(seed + 2, 2, 2.4)
        a = field(seed, 5, 2.1)
        ix = ((x + 0.055 * w1) * N).astype(int) % N
        iy = ((y * 1.0 + 0.10 * w2) * N).astype(int) % N
        t = np.exp(-(a[iy, ix] / 0.34) ** 2)
        g = np.exp(-2 * (np.pi * 2.2) ** 2 * ((f / N)[:, None] ** 2 + (f / N)[None, :] ** 2))
        t = np.real(np.fft.ifft2(np.fft.fft2(t) * g))
        return (t - t.min()) / (t.max() - t.min())
    b = field(77, 1.5, 2.6)
    return Image.fromarray((np.stack([warped(5), np.clip(0.5 + 0.22 * b, 0, 1), warped(31)], -1) * 255).astype(np.uint8))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n, fn in (("T_Cut_Print_BC", box), ("T_Cut_News_BC", news), ("T_Cut_Outside_BC", outside), ("T_Cut_Rain_M", rain), ("T_Cut_Steam_M", steam), ("T_Cut_Marks_M", marks)):
        fn().save(os.path.join(OUT, n + ".png"))
        print(n)
