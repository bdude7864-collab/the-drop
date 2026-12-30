"""THE DROP - what is lettered, written, pinned and printed in Mr Okafor's shop and is not a label (Linux side: python3 blender/shop/td_shop_signs.py [out folder] [one name]).

Writes T_Shop_Signs_BC.png, 4096 x 4096: the hand-lettered fascia, posters, cards, the calendar, the stopped clock, price tickets, two pages of the shop's
book, the words on the wooden box, the telephone's dial and the screen of the phone in the box. The alpha says how dull each spot is.
"""
import math
import os
import random
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_shop_cells as C  # noqa: E402
from td_shop_draw import F, K, W, aged, barcode, fit, flash, font, grad, mask, mix, noise, para, wide, words  # noqa: E402
from td_shop_prints import atlas  # noqa: E402

S = 2
HAND, NEAT = "Reenie Beanie", "Homemade Apple"
FONTDIR = os.environ.get("TD_FONTS", "")


def hand(px, neat=False):
    """A handwriting: the project's own two hands if they are there, or an italic."""
    from PIL import ImageFont
    for d in (FONTDIR, os.path.join(HERE, "..", "..", "tools", "fonts"), "/tmp/shop/fonts"):
        p = os.path.join(d, "HomemadeApple-Regular.ttf" if neat else "ReenieBeanie.ttf")
        if d and os.path.exists(p):
            return ImageFont.truetype(p, max(8, int(px)))
    return font("TeX Gyre Chorus", px)


def canvas(n, a, b=None, ang=0.0):
    _, _, w, h = C.cell(n)
    return grad(w * S, h * S, a, b or a, ang), w * S, h * S


def write(im, xy, t, px, ink, neat=False, anchor="ls", turn=0.0, w=None):
    """A line in somebody's hand, a little uphill."""
    f = hand(px, neat)
    if w and wide(t, f) > w:
        f = hand(px * w / wide(t, f), neat)
    if not turn:
        ImageDraw.Draw(im).text(xy, t, font=f, fill=ink, anchor=anchor)
        return
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).text(xy, t, font=f, fill=255, anchor=anchor)
    im.paste(ink, (0, 0), m.rotate(turn, center=xy, resample=Image.BICUBIC))


def signwriter(im, cx, cy, t, spec, px, ink, shade, w, seed=1, gap=0.02):
    """Letters set one by one with a brush: none stands quite like its neighbour, each has its painted shadow."""
    f = fit(t, spec, px, w / (1 + gap * 2))
    rng = random.Random(seed)
    adv = [f.getlength(c) + f.size * gap for c in t]
    x = cx - sum(adv) / 2
    big = Image.new("L", im.size, 0)
    for c, a in zip(t, adv):
        if c != " ":
            m = Image.new("L", (int(a + f.size), int(f.size * 1.8)), 0)
            ImageDraw.Draw(m).text((m.size[0] / 2, m.size[1] / 2), c, font=f, fill=255, anchor="mm")
            m = m.rotate(rng.uniform(-0.7, 0.7), resample=Image.BICUBIC)
            k = rng.uniform(0.985, 1.015)
            m = m.resize((int(m.size[0] * k), int(m.size[1] * k)), Image.BICUBIC)
            q = Image.new("L", im.size, 0)
            q.paste(m, (int(x + a / 2 - m.size[0] / 2), int(cy - m.size[1] / 2 + rng.uniform(-0.012, 0.012) * f.size)))
            big = Image.fromarray(np.maximum(np.asarray(big), np.asarray(q)))
        x += a
    d = max(3, int(f.size * 0.075))
    sh = np.zeros_like(np.asarray(big))
    a = np.asarray(big)
    for i in range(1, d + 1):                                               # the shadow falls to the left and down
        sh = np.maximum(sh, np.roll(np.roll(a, -i, 1), i, 0))
    im.paste(shade, (0, 0), Image.fromarray(sh))
    im.paste(ink, (0, 0), big)
    return f


def peeling(im, seed, under=(150, 140, 122), wood=(104, 90, 74), amount=0.5, streak=(1.0, 1.0)):
    """Old sign paint: thin along the brush strokes, flaked to the undercoat and here and there to the grey wood. Returns RGBA."""
    a = np.asarray(im.convert("RGB")).astype(F)
    h, w = a.shape[:2]
    n = noise(h, w, 170, seed, 5)
    g = cv2.resize(noise(max(4, h // 2), max(4, w // 26), 5, seed + 2, 3), (w, h), interpolation=cv2.INTER_CUBIC)      # along the boards
    fine = noise(h, w, 9, seed + 3, 3)
    a = a * (1.0 + 0.05 * n + 0.028 * g)[..., None]
    a = a * 0.86 + np.array((190, 184, 168), F) * 0.14                       # sun-bleached
    k = n * 0.75 + g * 0.55 + fine * 0.42
    lim = 1.55 - amount
    t1, t2 = np.clip((k - lim) * 7, 0, 1), np.clip((k - lim - 0.34) * 8, 0, 1)
    rim = np.clip(1 - np.abs(k - lim) * 16, 0, 1) * 0.35
    a = a * (1 - rim[..., None])
    a = a * (1 - t1[..., None]) + np.array(under, F) * (1 + 0.06 * fine)[..., None] * t1[..., None]
    a = a * (1 - t2[..., None]) + np.array(wood, F) * (1 + 0.12 * g)[..., None] * t2[..., None]
    runs = cv2.GaussianBlur(np.repeat(cv2.resize(np.random.default_rng(seed + 4).standard_normal((1, max(4, w // 90))).astype(F), (w, 1), interpolation=cv2.INTER_CUBIC), h, 0), (0, 0), 9)
    ramp = np.linspace(0.15, 1.0, h, dtype=F)[:, None]
    a *= (1.0 - 0.09 * np.clip(runs - 0.2, 0, 1) * ramp)[..., None]
    rough = np.clip(0.52 + 0.10 * n + 0.30 * t1, 0.05, 0.95)
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), rough * 255]).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ outside
def fascia(n):
    im, w, h = canvas(n, (30, 62, 46), (24, 52, 40))
    d = ImageDraw.Draw(im)
    for i, (k, c) in enumerate(((0.045, (206, 172, 96)), (0.075, (206, 172, 96)))):
        d.rounded_rectangle((h * k, h * k, w - h * k, h * (1 - k)), h * 0.05, outline=c, width=5 if i else 9)
    signwriter(im, w * 0.5, h * 0.42, "OKAFOR & DAUGHTER", "TeX Gyre Bonum:Bold", h * 0.62, (240, 228, 190), (128, 34, 26), w * 0.74, 3, 0.035)
    signwriter(im, w * 0.5, h * 0.815, "groceries,  papers,  off licence", "TeX Gyre Bonum:Bold Italic", h * 0.19, (222, 196, 124), (16, 34, 26), w * 0.60, 5, 0.03)
    for s in (0.075, 0.925):                                                # a flourish at each end
        x, y, r = w * s, h * 0.45, h * 0.13
        for q in (0, 1):
            d.arc((x - r * (1.6 - q), y - r + q * r * 0.6, x + r * (0.4 + q), y + r + q * r * 0.6), 200 + 180 * q, 80 + 180 * q, fill=(206, 172, 96), width=9)
        d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=(206, 172, 96))
    return peeling(im, 21, (158, 150, 130), (112, 98, 82), 0.66)


def tobacco(n):
    im, w, h = canvas(n, (248, 247, 242))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h * 0.20), fill=(24, 24, 28))
    words(im, (w * 0.5, h * 0.10), "TOBACCO", "Fira Sans:Black", h * 0.13, W)
    for i, t in enumerate(("It is illegal to sell", "tobacco products to anyone", "under the age of 18")):
        words(im, (w * 0.5, h * (0.36 + 0.16 * i)), t, "Fira Sans:Bold", h * 0.125, K, w * 0.90)
    words(im, (w * 0.5, h * 0.87), "Prices on request. Proof of age will be asked for.", "Fira Sans:Medium", h * 0.055, K, w * 0.88)
    return aged(im, 5, 0.3, 0.14)


def fridge(n):
    im, w, h = canvas(n, (14, 60, 130), (30, 130, 196), 1.57)
    d = ImageDraw.Draw(im)
    rng = random.Random(2)
    for i in range(160):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(4, 20)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(150, 206, 240), width=3)
    words(im, (w * 0.5, h * 0.50), "ICE COLD DRINKS", "Fira Sans:Black", h * 0.56, W, w * 0.90, shade=(6, 7, (8, 34, 80)))
    return aged(im, 6, 0.15, 0.06)


def hours(n):
    im, w, h = canvas(n, (246, 240, 220))
    words(im, (w * 0.5, h * 0.11), "OPENING HOURS", "Gelasio:Bold", h * 0.075, (120, 26, 24), w * 0.86)
    rows = (("Monday", "6.00 to 9.00"), ("Tuesday", "6.00 to 9.00"), ("Wednesday", "6.00 to 9.00"), ("Thursday", "6.00 to 9.00"), ("Friday", "6.00 to 10.00"), ("Saturday", "7.00 to 10.00"), ("Sunday", "after church"))
    for i, (a, b) in enumerate(rows):
        words(im, (w * 0.08, h * (0.23 + 0.085 * i)), a, "Gelasio", h * 0.052, K, anchor="lm")
        write(im, (w * 0.52, h * (0.245 + 0.085 * i)), b, h * 0.085, (30, 40, 110), w=w * 0.42)
    write(im, (w * 0.07, h * 0.90), "If shut, ring. We live upstairs.", h * 0.095, (30, 40, 110), turn=1.5, w=w * 0.86)
    return aged(im, 7, 0.35, 0.16)


def opened(n):
    im, w, h = canvas(n, (176, 30, 28))
    d = ImageDraw.Draw(im)
    d.rectangle((w * 0.03, h * 0.05, w * 0.97, h * 0.95), outline=W, width=8)
    words(im, (w * 0.5, h * 0.45), "CLOSED", "Archivo Black", h * 0.44, W, w * 0.86)
    words(im, (w * 0.5, h * 0.80), "sorry", "Gelasio:Italic", h * 0.20, W)
    return aged(im, 8, 0.4, 0.10)


# ------------------------------------------------------------------ papers
def column(d, x, y, w, h, px, rng, ink=(70, 68, 64)):
    """Newsprint too small to read."""
    f, yy = font("Liberation Serif", px), y
    some = "the of and to in a was that for it council street road said on had they water from by not would be at were with there drain crack house survey no one asked before last week pavement noise under morning residents letter".split()
    while yy + px < y + h:
        row = ""
        while wide(row, f) < w * (0.55 if rng.random() < 0.10 else 0.93):
            row = (row + " " + rng.choice(some)).strip()
        d.text((x, yy), row, font=f, fill=ink)
        yy += px * 1.16


def gazette(n):
    im, w, h = canvas(n, (226, 221, 206))
    d, rng = ImageDraw.Draw(im), random.Random(4 + len(n))
    if n.endswith("back"):
        for c in range(4):
            column(d, w * (0.04 + 0.235 * c), h * 0.05, w * 0.215, h * 0.90, h * 0.011, rng)
        words(im, (w * 0.5, h * 0.03), "SMALL ADS   SITUATIONS VACANT   LOST AND FOUND", "Gelasio:Bold", h * 0.018, K)
        return aged(im, 9, 0.35, 0.20)
    words(im, (w * 0.5, h * 0.058), "The Low Bank Gazette", "Cardo:Bold", h * 0.088, K, w * 0.92)
    for y in (0.106, 0.128):
        d.line((w * 0.04, h * y, w * 0.96, h * y), fill=K, width=4)
    for x, t, a in ((0.04, "Thursday", "lm"), (0.5, "Serving the parish since 1887", "mm"), (0.96, "70p", "rm")):
        words(im, (w * x, h * 0.117), t, "Gelasio", h * 0.013, K, anchor=a)
    words(im, (w * 0.5, h * 0.185), "COUNCIL: DALTON STREET", "Gelasio:Bold", h * 0.072, K, w * 0.92)
    words(im, (w * 0.5, h * 0.262), "\u2018PERFECTLY SAFE\u2019", "Gelasio:Bold", h * 0.085, K, w * 0.92)
    x0, y0, x1, y1 = int(w * 0.04), int(h * 0.325), int(w * 0.62), int(h * 0.63)                      # the picture: a street, a barrier, and a crack nobody was to mind
    q = grad(x1 - x0, y1 - y0, (196, 196, 194), (110, 110, 108))
    e, a, b = ImageDraw.Draw(q), x1 - x0, y1 - y0
    for i in range(7):
        s = a * (0.02 + 0.145 * i)
        t = b * (0.10 + 0.05 * abs(3 - i))
        e.rectangle((s, t, s + a * 0.135, b * 0.66), fill=(90 + 12 * (i % 3),) * 3)
        for k in range(4):
            e.rectangle((s + a * (0.02 + 0.06 * (k % 2)), t + b * (0.08 + 0.17 * (k // 2)), s + a * (0.055 + 0.06 * (k % 2)), t + b * (0.19 + 0.17 * (k // 2))), fill=(44,) * 3)
    e.polygon([(0, b * 0.66), (a, b * 0.66), (a, b), (0, b)], fill=(128,) * 3)
    e.line([(a * (0.18 + 0.075 * i), b * (0.98 - 0.032 * i + 0.03 * math.sin(i * 2.1))) for i in range(10)], fill=(20,) * 3, width=9)
    for i in range(3):
        e.rectangle((a * (0.30 + 0.17 * i), b * 0.70, a * (0.45 + 0.17 * i), b * 0.76), fill=(226,) * 3)
        e.rectangle((a * (0.33 + 0.17 * i), b * 0.70, a * (0.36 + 0.17 * i), b * 0.76), fill=(60,) * 3)
        e.line((a * (0.32 + 0.17 * i), b * 0.70, a * (0.32 + 0.17 * i), b * 0.88), fill=(50,) * 3, width=6)
    arr = np.asarray(q.filter(ImageFilter.GaussianBlur(3))).astype(F)
    yy, xx = np.mgrid[0:b, 0:a]
    dots = 26 * (np.sin(xx * 0.9) * np.sin(yy * 0.9))
    im.paste(Image.fromarray(np.clip(arr * 0.92 + dots[..., None] + 14, 0, 255).astype(np.uint8)), (x0, y0))
    words(im, (w * 0.04, h * 0.642), "Dalton Street on Tuesday. The barrier is \u2018routine\u2019.", "Gelasio:Italic", h * 0.013, K, anchor="lm")
    column(d, w * 0.65, h * 0.325, w * 0.31, h * 0.31, h * 0.0125, rng)
    words(im, (w * 0.04, h * 0.685), "Late bus drivers to be paid \u2018in due course\u2019", "Gelasio:Bold", h * 0.027, K, w * 0.58, anchor="lm")
    for c in range(3):
        column(d, w * (0.04 + 0.195 * c), h * 0.71, w * 0.18, h * 0.26, h * 0.0122, rng)
    d.rectangle((w * 0.65, h * 0.665, w * 0.96, h * 0.965), outline=K, width=4)
    words(im, (w * 0.805, h * 0.72), "CHRISTMAS CLUB", "Fira Sans:Black", h * 0.030, K, w * 0.28)
    words(im, (w * 0.805, h * 0.765), "at Okafor & Daughter", "Gelasio:Italic", h * 0.021, K, w * 0.28)
    para(im, (w * 0.67, h * 0.80, w * 0.27, h * 0.15), ("Put by a little each week. Hampers from ten pounds. Ask at the counter, corner of Dalton Street.",), "Gelasio", h * 0.017, K)
    return aged(im, 10, 0.35, 0.18)


def bill(n):
    im, w, h = canvas(n, (238, 232, 212))
    d = ImageDraw.Draw(im)
    words(im, (w * 0.5, h * 0.075), "THE LOW BANK GAZETTE", "Gelasio:Bold", h * 0.05, K, w * 0.88)
    d.line((w * 0.05, h * 0.115, w * 0.95, h * 0.115), fill=K, width=7)
    for i, t in enumerate(("CRACK:", "COUNCIL", "SAYS", "SLEEP", "SOUNDLY")):
        words(im, (w * 0.5, h * (0.21 + 0.165 * i)), t, "Anton", h * 0.165, K if i else (160, 20, 20), w * 0.88)
    return aged(im, 11, 0.5, 0.16)


def poster(n):
    if n == "poster_play":
        im, w, h = canvas(n, (60, 20, 70), (190, 70, 40), 0.1)
        d = ImageDraw.Draw(im)
        for i in range(60):
            x, y, r = random.Random(i).uniform(0, w), random.Random(i + 99).uniform(0, h * 0.5), 2 + i % 4
            d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 226, 150))
        d.polygon([(w * 0.10, h), (w * 0.10, h * 0.74), (w * 0.22, h * 0.66), (w * 0.34, h * 0.74), (w * 0.34, h * 0.70), (w * 0.44, h * 0.56), (w * 0.54, h * 0.70), (w * 0.54, h * 0.78), (w * 0.90, h * 0.78), (w * 0.90, h)], fill=(30, 12, 34))
        words(im, (w * 0.5, h * 0.10), "St Bride's Hall", "Gelasio:Italic", h * 0.06, (250, 226, 150), w * 0.8)
        words(im, (w * 0.5, h * 0.24), "DICK", "Anton", h * 0.17, (250, 226, 150), w * 0.8)
        words(im, (w * 0.5, h * 0.42), "WHITTINGTON", "Anton", h * 0.13, W, w * 0.88)
        words(im, (w * 0.5, h * 0.88), "Low Bank Players", "Fira Sans:Bold", h * 0.045, W, w * 0.8)
        words(im, (w * 0.5, h * 0.94), "19 to 27 December    tickets from Okafor's, £4", "Fira Sans:Medium", h * 0.028, W, w * 0.86)
        return aged(im, 12, 0.35, 0.10)
    if n == "poster_lost":
        im, w, h = canvas(n, (244, 240, 226))
        words(im, (w * 0.5, h * 0.12), "LOST CAT", "Fira Sans:Black", h * 0.13, K, w * 0.86)
        d = ImageDraw.Draw(im)
        d.rectangle((w * 0.14, h * 0.22, w * 0.86, h * 0.62), fill=(150, 146, 138))
        x, y, r = w * 0.5, h * 0.46, w * 0.17
        d.ellipse((x - r * 1.5, y + r * 0.2, x + r * 1.5, h * 0.66), fill=(44, 42, 42))
        d.ellipse((x - r, y - r, x + r, y + r * 0.9), fill=(44, 42, 42))
        for s in (-1, 1):
            d.polygon([(x + s * r * 0.95, y - r * 0.2), (x + s * r * 0.82, y - r * 1.35), (x + s * r * 0.15, y - r * 0.85)], fill=(44, 42, 42))
            d.ellipse((x + s * r * 0.42 - r * 0.17, y - r * 0.25, x + s * r * 0.42 + r * 0.17, y + r * 0.05), fill=(206, 200, 120))
        d.rectangle((w * 0.13, h * 0.62, w * 0.87, h * 0.67), fill=(244, 240, 226))
        write(im, (w * 0.08, h * 0.75), "Biscuit. Black, one white foot.", h * 0.085, (24, 30, 90), w=w * 0.86)
        write(im, (w * 0.08, h * 0.83), "Went down the area steps in Dalton St", h * 0.075, (24, 30, 90), w=w * 0.86)
        write(im, (w * 0.08, h * 0.90), "and did not come up. Please look in", h * 0.075, (24, 30, 90), w=w * 0.86)
        write(im, (w * 0.08, h * 0.97), "your cellars.   Mrs Pargeter, No 14", h * 0.075, (24, 30, 90), w=w * 0.86)
        return aged(im, 13, 0.45, 0.16)
    im, w, h = canvas(n, (196, 146, 52), (170, 116, 34))                    # an enamel plate for a tea nobody sells any more
    d = ImageDraw.Draw(im)
    d.rectangle((w * 0.03, h * 0.022, w * 0.97, h * 0.978), outline=(40, 24, 20), width=16)
    words(im, (w * 0.5, h * 0.16), "Tinker's", "TeX Gyre Bonum:Bold Italic", h * 0.15, (110, 22, 20), w * 0.84)
    words(im, (w * 0.5, h * 0.30), "KETTLE", "Archivo Black", h * 0.13, (40, 24, 20), w * 0.84)
    x, y, r = w * 0.52, h * 0.58, h * 0.13
    d.arc((x - r * 0.95, y - r * 1.75, x + r * 0.95, y + r * 0.4), 190, 350, fill=(40, 24, 20), width=int(r * 0.17))
    d.polygon([(x - r * 1.0, y + r * 0.1), (x - r * 1.9, y - r * 0.72), (x - r * 1.62, y - r * 0.80), (x - r * 0.72, y - r * 0.32)], fill=(40, 24, 20))
    d.pieslice((x - r * 1.12, y - r * 0.85, x + r * 1.12, y + r * 1.5), 180, 360, fill=(40, 24, 20))
    d.rounded_rectangle((x - r * 1.12, y + r * 0.25, x + r * 1.12, y + r * 0.86), r * 0.2, fill=(40, 24, 20))
    words(im, (w * 0.5, h * 0.82), "THE TEA THAT", "Fira Sans:ExtraBold", h * 0.07, (110, 22, 20), w * 0.8)
    words(im, (w * 0.5, h * 0.90), "TAKES ITS TIME", "Fira Sans:ExtraBold", h * 0.07, (110, 22, 20), w * 0.8)
    return peeling(im, 31, (96, 52, 30), (62, 36, 24), 0.42)


def calendar(n):
    im, w, h = canvas(n, (244, 240, 230))
    d = ImageDraw.Draw(im)
    pic = grad(w, int(h * 0.46), (170, 196, 214), (226, 206, 170))
    e = ImageDraw.Draw(pic)
    e.polygon([(0, h * 0.28), (w * 0.25, h * 0.18), (w * 0.5, h * 0.27), (w * 0.8, h * 0.15), (w, h * 0.25), (w, h * 0.46), (0, h * 0.46)], fill=(98, 116, 96))
    e.polygon([(0, h * 0.36), (w * 0.4, h * 0.30), (w, h * 0.38), (w, h * 0.46), (0, h * 0.46)], fill=(74, 98, 120))
    e.polygon([(w * 0.30, h * 0.37), (w * 0.52, h * 0.37), (w * 0.49, h * 0.40), (w * 0.33, h * 0.40)], fill=(150, 40, 30))
    e.polygon([(w * 0.41, h * 0.36), (w * 0.41, h * 0.22), (w * 0.51, h * 0.355)], fill=(240, 236, 224))
    im.paste(pic.filter(ImageFilter.GaussianBlur(2)), (0, 0))
    words(im, (w * 0.5, h * 0.515), "NOVEMBER", "Gelasio:Bold", h * 0.055, (150, 26, 24), w * 0.7)
    words(im, (w * 0.5, h * 0.965), "with the compliments of J. Tasker & Son, Butchers, Low Bank", "Gelasio:Italic", h * 0.020, K, w * 0.9)
    rng = random.Random(5)
    for r in range(5):
        for c in range(7):
            x, y = w * (0.035 + 0.133 * c), h * (0.575 + 0.074 * r)
            d.rectangle((x, y, x + w * 0.133, y + h * 0.074), outline=(120, 114, 104), width=2)
            day = r * 7 + c - 0
            if 1 <= day <= 30:
                words(im, (x + w * 0.024, y + h * 0.018), str(day), "Gelasio:Bold", h * 0.024, (150, 26, 24) if c == 6 else K)
            if 1 <= day <= 19:                                               # crossed off, day by day
                d.line((x + w * 0.03, y + h * 0.066 + rng.uniform(-3, 3), x + w * 0.115, y + h * 0.016 + rng.uniform(-3, 3)), fill=(30, 40, 120), width=4)
            t = {6: "crisps", 11: "dentist", 14: "delivery", 18: "Mrs P 4.20", 21: "Ngozi!", 23: "SHUT"}.get(day)
            if t:
                write(im, (x + w * 0.02, y + h * 0.066), t, h * 0.036, (170, 30, 40) if day in (21, 23) else (30, 40, 120), w=w * 0.115)
    return aged(im, 14, 0.25, 0.14)


def clock(n):
    """Fourteen minutes past two."""
    im, w, h = canvas(n, (238, 231, 208), (228, 219, 192))
    d = ImageDraw.Draw(im)
    c, r = w / 2, w / 2
    for i in range(60):
        a, q = math.radians(6 * i), 0.90 if i % 5 else 0.86
        d.line((c + r * 0.94 * math.sin(a), c - r * 0.94 * math.cos(a), c + r * q * math.sin(a), c - r * q * math.cos(a)), fill=K, width=4 if i % 5 else 9)
    for i in range(1, 13):
        a = math.radians(30 * i)
        words(im, (c + r * 0.72 * math.sin(a), c - r * 0.72 * math.cos(a)), str(i), "Gelasio:Bold", r * 0.21, K)
    words(im, (c, c - r * 0.34), "HOLLIN & CO", "Gelasio", r * 0.075, K)
    words(im, (c, c + r * 0.38), "QUARTZ", "Gelasio", r * 0.055, K)
    return aged(im, 15, 0.12, 0.16)


def note(n):
    i = int(n[-1])
    paper = ((250, 244, 224), (232, 214, 226), (214, 230, 220), (246, 230, 170), (244, 244, 240), (220, 228, 242), (250, 244, 224), (240, 214, 190))[i]
    im, w, h = canvas(n, paper)
    d = ImageDraw.Draw(im)
    if i in (0, 4, 6):
        for k in range(8):
            d.line((0, h * (0.20 + 0.10 * k), w, h * (0.20 + 0.10 * k)), fill=mix(paper, (120, 150, 190), 0.5), width=2)
    ink = ((24, 34, 110), (30, 30, 34), (120, 24, 30), (24, 34, 110), (30, 30, 34), (24, 34, 110), (20, 80, 50), (30, 30, 34))[i]
    rows = (("PIANO LESSONS", "All ages. No shouting.", "Miss Quill, 31 Weir St"), ("Pram for sale", "Navy, hardly used. 25 pounds", "or swop for a bicycle"), ("WINDOW CLEANER", "Regular rounds, own ladder", "Leave word at the shop"), ("Room to let", "Quiet house. Quiet person.", "No 9, ask for Edna"),
            ("Has anybody else", "got water in the cellar?", "Knock at 22 please"), ("Dog walking", "Big dogs welcome", "Theo, after school, 07700 900461"), ("Allotment", "society meets Tues.", "Bring your own cup"), ("FOUND: one glove", "left hand, green wool", "Ask at the counter"))[i]
    for k, t in enumerate(rows):
        write(im, (w * 0.06, h * (0.33 + 0.27 * k)), t, h * (0.34 if k == 0 else 0.28), ink, neat=False, turn=0.8 * ((i % 3) - 1), w=w * 0.88)
    x, y = w * 0.5, h * 0.06
    d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=((190, 30, 30), (30, 80, 170), (230, 190, 40), (30, 120, 60))[i % 4])
    return aged(im, 40 + i, 0.3, 0.14)


def card(n):
    i = int(n[-1])
    a, b, t, s = (((150, 24, 34), (90, 10, 20), "Season's Greetings", "holly"), ((30, 60, 110), (150, 190, 220), "Peace on Earth", "snow"), ((240, 214, 220), (214, 150, 170), "Happy Birthday", "cake"), ((246, 240, 220), (200, 220, 190), "Get Well Soon", "flower"),
                  ((20, 60, 44), (10, 40, 30), "Merry Christmas", "tree"), ((250, 236, 190), (236, 190, 110), "Thank You", "sun"))[i]
    im, w, h = canvas(n, a, b, 0.2)
    d = ImageDraw.Draw(im)
    gold = (226, 190, 110)
    d.rectangle((w * 0.05, h * 0.035, w * 0.95, h * 0.965), outline=gold, width=5)
    x, y, r = w * 0.5, h * 0.52, w * 0.26
    if s == "holly":
        for q in (-1, 1):
            d.polygon([(x, y), (x + q * r * 0.5, y - r * 0.5), (x + q * r * 1.3, y - r * 0.4), (x + q * r * 0.9, y), (x + q * r * 1.3, y + r * 0.4), (x + q * r * 0.5, y + r * 0.35)], fill=(40, 110, 60))
        for q in range(3):
            d.ellipse((x + (q - 1) * r * 0.24 - r * 0.15, y - r * 0.1 + (q % 2) * r * 0.2, x + (q - 1) * r * 0.24 + r * 0.15, y + r * 0.2 + (q % 2) * r * 0.2), fill=(220, 40, 40))
    elif s == "snow":
        d.polygon([(0, h * 0.75), (w * 0.4, h * 0.66), (w, h * 0.76), (w, h), (0, h)], fill=(240, 244, 250))
        d.polygon([(x - r * 0.7, h * 0.74), (x - r * 0.7, y), (x, y - r * 0.6), (x + r * 0.7, y), (x + r * 0.7, h * 0.74)], fill=(70, 50, 44))
        d.rectangle((x - r * 0.2, y + r * 0.2, x + r * 0.2, y + r * 0.6), fill=(250, 210, 110))
    elif s == "cake":
        d.rounded_rectangle((x - r, y, x + r, y + r * 0.9), 20, fill=(250, 244, 236))
        d.rectangle((x - r, y + r * 0.35, x + r, y + r * 0.5), fill=(200, 60, 90))
        for q in range(5):
            d.rectangle((x - r * 0.8 + q * r * 0.4 - 6, y - r * 0.4, x - r * 0.8 + q * r * 0.4 + 6, y), fill=(60, 120, 190))
            d.ellipse((x - r * 0.8 + q * r * 0.4 - 10, y - r * 0.62, x - r * 0.8 + q * r * 0.4 + 10, y - r * 0.38), fill=(250, 200, 60))
    elif s == "tree":
        for q in range(3):
            d.polygon([(x, y - r * (1.3 - 0.5 * q)), (x - r * (0.5 + 0.2 * q), y - r * (0.5 - 0.55 * q)), (x + r * (0.5 + 0.2 * q), y - r * (0.5 - 0.55 * q))], fill=(50, 130, 80))
        d.rectangle((x - r * 0.1, y + r * 0.6, x + r * 0.1, y + r * 0.9), fill=(110, 70, 40))
    else:
        for q in range(9 if s == "flower" else 16):
            t0 = q * 6.283 / (9 if s == "flower" else 16)
            d.ellipse((x + r * 0.62 * math.cos(t0) - r * 0.3, y + r * 0.62 * math.sin(t0) - r * 0.3, x + r * 0.62 * math.cos(t0) + r * 0.3, y + r * 0.62 * math.sin(t0) + r * 0.3), fill=(214, 90, 120) if s == "flower" else (246, 206, 80))
        d.ellipse((x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42), fill=(250, 214, 80) if s == "flower" else (240, 160, 40))
    words(im, (w * 0.5, h * 0.17), t, "TeX Gyre Chorus", h * 0.095, gold if i in (0, 4) else (60, 40, 50) if i in (2, 3, 5) else W, w * 0.82)
    return aged(im, 60 + i, 0.2, 0.05)


def strip(n):
    """The price tickets along the front of a shelf."""
    im, w, h = canvas(n, (236, 232, 214))
    d, rng = ImageDraw.Draw(im), random.Random(ord(n[-1]))
    d.rectangle((0, 0, w, h * 0.06), fill=(150, 146, 134))
    x = w * 0.01
    goods = ["Baked beans", "Cream of tomato", "Peach slices", "Custard powder", "Rice pudding", "Dog food", "Corn flakes", "Wheat pillows", "Tea bags 80", "Plain flour", "Sugar 1 kg", "Digestives", "Custard creams", "Washing powder", "Toilet tissue x4", "Bleach", "Washing up liq.", "Squash 1 l", "Penne 500 g", "Sardines", "Damson jam", "Matches", "Noodle pot", "Crisps", "Eggs x6", "Bread, thick"]
    while x < w * 0.97:
        q = w * rng.uniform(0.060, 0.074)
        if x + q > w * 0.995:
            break
        if rng.random() < 0.86:
            c = rng.choice(((252, 250, 240), (252, 250, 240), (250, 226, 60), (250, 140, 120)))
            dy = rng.uniform(-0.03, 0.05) * h
            d.rectangle((x, h * 0.12 + dy, x + q, h * 0.90 + dy), fill=c, outline=(170, 164, 150), width=2)
            p = rng.choice(("65p", "85p", "£1.10", "£1.25", "£1.89", "£2.40", "£3.15", "95p", "2 for £3", "£1.45", "£2.05"))
            words(im, (x + q * 0.5, h * 0.32 + dy), rng.choice(goods), "Fira Sans:Medium", h * 0.17, K, q * 0.92)
            if rng.random() < 0.3:
                write(im, (x + q * 0.14, h * 0.82 + dy), p, h * 0.62, (30, 40, 120), w=q * 0.8)
            else:
                words(im, (x + q * 0.5, h * 0.66 + dy), p, "Fira Sans:Black", h * 0.42, (170, 20, 26) if c[1] < 230 else K, q * 0.9)
        x += q * rng.choice((1.12, 1.5, 1.9))
    return aged(im, ord(n[-1]), 0.45, 0.20)


# ------------------------------------------------------------------ the book, the box, the telephones
def ledger(n):
    im, w, h = canvas(n, (238, 230, 206), (232, 222, 194))
    d, rng = ImageDraw.Draw(im), random.Random(ord(n[-1]))
    for i in range(30):
        y = h * (0.10 + 0.0295 * i)
        d.line((0, y, w, y), fill=(150, 176, 200), width=2)
    for x in (0.13, 0.76, 0.88):
        d.line((w * x, h * 0.05, w * x, h), fill=(206, 110, 110), width=3)
    ink = (28, 34, 92)
    right = n.endswith("r")
    write(im, (w * 0.16, h * 0.075), "On the slate, November" if not right else "Left behind, please keep", h * 0.040, ink, neat=True, w=w * 0.72)
    rows = ([("1", "Mrs Pargeter, milk, bread", "2 40"), ("1", "Theo, crisps (3)", "1 95"), ("2", "Edna at 9, tea, matches", "3 10"), ("4", "J. Tasker, paper all week", "4 20"), ("5", "Joyce, mint imperials", "1 50"), ("5", "Mrs Pargeter paid", "- 2 40"), ("8", "Council man, one pie", "1 80"),
             ("8", "same, said road is fine", ""), ("9", "Miss Quill, candles", "2 00"), ("11", "Theo, crisps, his mother pays", "1 30"), ("12", "Edna, coal, two bags", "11 00"), ("15", "Callum, squash, plasters", "3 45"), ("16", "Gareth, bus, tea to go", "90"), ("18", "Mrs P again", "4 20"),
             ("19", "Joyce, mints, forgot purse", "1 50"), ("19", "No 22, buckets (4)", "9 96"), ("20", "No 22, two more", "4 98"), ("20", "candles all gone", "")] if not right else
            [("3", "umbrella, black, bus stop", "1"), ("4", "umbrella, tartan", "1"), ("6", "child's shoe, red, left", "1"), ("9", "gentleman's hat", "1"), ("12", "keys, brass tag", "1"), ("15", "spectacles in case", "1"), ("17", "umbrella, no handle", "1"), ("18", "glove, green, Joyce's?", "1"), ("19", "telephone, rang twice", "1"),
             ("20", "nobody came for any", ""), ("20", "keep the box dry", "")])
    for i, (a, b, c) in enumerate(rows):
        y = h * (0.10 + 0.0295 * (i * (1.55 if not right else 2.0) + 1.6))
        write(im, (w * 0.035, y), a, h * 0.040, ink)
        write(im, (w * 0.155, y), b, h * 0.044, ink if rng.random() < 0.8 else (120, 30, 36), w=w * 0.58, turn=rng.uniform(-0.4, 0.5))
        write(im, (w * 0.775, y), c, h * 0.040, ink)
    x, y, r = w * 0.62, h * (0.80 if right else 0.93), w * 0.13                # where a cup has stood
    m = np.zeros((h, w), F)
    yy, xx = np.mgrid[0:h, 0:w]
    q = np.hypot(xx - x, yy - y) / r
    m = np.exp(-((q - 1.0) / 0.045) ** 2) * 0.5 + (q < 1) * 0.10
    a = np.asarray(im).astype(F)
    a = a * (1 - m[..., None]) + np.array((150, 106, 60), F) * m[..., None]
    return aged(Image.fromarray(a.astype(np.uint8)), 70 + right, 0.2, 0.12)


def lost(n):
    """The words on the box, painted with a kitchen brush straight on to the slats. The alpha is where the paint is, not how dull it is."""
    _, _, w, h = C.cell(n)
    im = Image.new("L", (w * S, h * S), 0)
    W2, H2 = w * S, h * S
    rng = random.Random(12)
    for t, y, px in (("LOST &", 0.29, 0.46), ("FOUND", 0.74, 0.50)):
        f = font("Fira Sans:Bold", H2 * px)
        adv = [f.getlength(c) + H2 * 0.03 for c in t]
        x = W2 * 0.5 - sum(adv) / 2 + rng.uniform(-0.02, 0.02) * W2
        for c, a in zip(t, adv):
            m = Image.new("L", (int(a * 2 + 80), int(H2 * 0.9)), 0)
            ImageDraw.Draw(m).text((m.size[0] / 2, m.size[1] / 2), c, font=f, fill=255, anchor="mm")
            m = m.rotate(rng.uniform(-5, 5), resample=Image.BICUBIC).resize((int(m.size[0] * rng.uniform(0.92, 1.06)), int(m.size[1] * rng.uniform(0.94, 1.06))))
            q = Image.new("L", im.size, 0)
            q.paste(m, (int(x + a / 2 - m.size[0] / 2), int(H2 * y - m.size[1] / 2 + rng.uniform(-0.02, 0.02) * H2)))
            im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(q)))
            x += a
    a = np.asarray(im).astype(F) / 255
    dx, dy = noise(H2, W2, 150, 3, 2) * 9, noise(H2, W2, 150, 4, 2) * 9        # the brush wanders
    yy, xx = np.mgrid[0:H2, 0:W2].astype(F)
    a = cv2.remap(a, xx + dx, yy + dy, cv2.INTER_LINEAR)
    for k in range(5):                                                      # and it drips
        x = int(W2 * rng.uniform(0.15, 0.85))
        col = np.nonzero(a[:, x] > 0.5)[0]
        if len(col):
            y0 = col[-1]
            cv2.line(a, (x, int(y0) - 6), (x + 1, int(min(H2 - 4, y0 + H2 * rng.uniform(0.05, 0.16)))), 1.0, 7)
    dry = cv2.resize(noise(H2 // 2, max(4, W2 // 40), 3, 8, 3), (W2, H2), interpolation=cv2.INTER_CUBIC) + 0.7 * noise(H2, W2, 6, 9, 3)
    a = np.clip(a * 1.05 - np.clip(dry - 0.75, 0, 1) * 1.5, 0, 1)
    rgb = np.zeros((H2, W2, 3), F) + np.array((228, 222, 204), F) * (1 + 0.05 * noise(H2, W2, 12, 11, 3))[..., None]
    out = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8), "RGBA")
    return out.resize((w, h), Image.LANCZOS)


def phone(n):
    im, w, h = canvas(n, (7, 8, 10))
    if n == "phone_on":
        im = grad(w, h, (20, 60, 84), (8, 18, 34))
        d = ImageDraw.Draw(im)
        words(im, (w * 0.5, h * 0.035), "2:14          Low Bank Mobile          9%", "Fira Sans:Medium", h * 0.022, (220, 230, 236), w * 0.9)
        words(im, (w * 0.5, h * 0.19), "SHOP", "Fira Sans:Medium", h * 0.095, W, w * 0.8)
        words(im, (w * 0.5, h * 0.265), "incoming call", "Fira Sans:Light", h * 0.036, (190, 214, 226), w * 0.8)
        d.ellipse((w * 0.32, h * 0.36, w * 0.68, h * 0.54), fill=(60, 110, 134))
        words(im, (w * 0.5, h * 0.45), "S", "Fira Sans:Medium", h * 0.09, W)
        for x, c, t, a in ((0.24, (206, 40, 40), "Decline", 135), (0.76, (50, 170, 80), "Answer", 0)):
            r = w * 0.13
            cx, cy = w * x, h * 0.78
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
            q = Image.new("L", (int(r * 2), int(r * 2)), 0)                    # the receiver
            e = ImageDraw.Draw(q)
            e.arc((r * 0.50, r * 0.62, r * 1.50, r * 1.75), 195, 345, fill=255, width=int(r * 0.22))
            e.rounded_rectangle((r * 0.46, r * 0.90, r * 0.80, r * 1.25), 8, fill=255)
            e.rounded_rectangle((r * 1.20, r * 0.90, r * 1.54, r * 1.25), 8, fill=255)
            im.paste(W, (int(cx - r), int(cy - r)), q.rotate(a if a else 0))
            words(im, (cx, cy + r * 1.45), t, "Fira Sans", h * 0.028, (220, 230, 236))
    d = ImageDraw.Draw(im)
    a = np.asarray(im).astype(F)
    rng = random.Random(3)
    m = Image.new("L", (w, h), 0)
    e = ImageDraw.Draw(m)
    cx, cy = w * 0.86, h * 0.10                                              # cracked in the corner where it fell
    for i in range(13):
        t = math.radians(95 + 14 * i + rng.uniform(-6, 6))
        x, y, pts = cx, cy, [(cx, cy)]
        for k in range(rng.randrange(3, 9)):
            t += rng.uniform(-0.25, 0.25)
            x, y = x + w * 0.10 * math.cos(t), y + w * 0.10 * math.sin(t)
            pts.append((x, y))
        e.line(pts, fill=200, width=2)
    for r in (0.07, 0.15):
        e.line([(cx + w * r * math.cos(q / 10) * (1 + 0.15 * math.sin(q)), cy + w * r * math.sin(q / 10) * (1 + 0.15 * math.sin(q))) for q in range(64)], fill=150, width=2)
    c = np.asarray(m.filter(ImageFilter.GaussianBlur(0.7))).astype(F) / 255
    a = a * (1 - 0.6 * c[..., None]) + np.array((150, 160, 166), F) * 0.6 * c[..., None]
    smear = np.clip(noise(h, w, 60, 7) * 0.5, 0, 1) * 6
    return Image.fromarray(np.dstack([np.clip(a + smear[..., None], 0, 255), np.clip(90 + smear * 10 + c * 80, 0, 255)]).astype(np.uint8), "RGBA").resize((w // S, h // S), Image.LANCZOS)


def dial(n):
    im, w, h = canvas(n, (214, 200, 164))
    d = ImageDraw.Draw(im)
    c, r = w / 2, w / 2
    d.ellipse((2, 2, w - 3, h - 3), fill=(206, 192, 156), outline=(150, 138, 108), width=6)
    for i in range(10):                                                     # the holes, 1 at the top right and 0 at the bottom
        a = math.radians(60 - 30 * i)
        x, y, q = c + r * 0.68 * math.cos(a), c - r * 0.68 * math.sin(a), r * 0.155
        d.ellipse((x - q, y - q, x + q, y + q), fill=(236, 230, 212), outline=(120, 108, 82), width=6)
        d.pieslice((x - q, y - q, x + q, y + q), 200, 330, fill=(196, 184, 152))
        d.ellipse((x - q * 0.86, y - q * 0.74, x + q * 0.92, y + q * 0.94), fill=(238, 233, 218))
        words(im, (x, y + 2), str((i + 1) % 10), "Fira Sans:Bold", q * 1.15, (150, 26, 26))
    d.ellipse((c - r * 0.36, c - r * 0.36, c + r * 0.36, c + r * 0.36), fill=(244, 240, 228), outline=(150, 138, 108), width=5)
    words(im, (c, c - r * 0.10), "LOW BANK", "Fira Sans:Bold", r * 0.12, K)
    words(im, (c, c + r * 0.09), "2214", "Fira Sans:Bold", r * 0.17, K)
    return aged(im, 80, 0.18, 0.12)


def number(n):
    im, w, h = canvas(n, (244, 240, 226))
    write(im, (w * 0.05, h * 0.75), "SHOP  2214", h * 0.95, (24, 34, 110), w=w * 0.9)
    return aged(im, 81, 0.3, 0.15)


def keys(n):
    """The till's keys from above."""
    im, w, h = canvas(n, (62, 56, 50))
    d = ImageDraw.Draw(im)
    rows = ("£ 10", "£ 5", "£ 1", "50", "10", "5", "1")
    for r in range(4):
        for c in range(9):
            x, y = w * (0.02 + 0.107 * c), h * (0.04 + 0.24 * r)
            col = (226, 216, 190) if c < 6 else ((150, 40, 34) if c == 6 else (60, 86, 110) if c == 7 else (200, 170, 70))
            d.rounded_rectangle((x + 5, y + 7, x + w * 0.092 + 5, y + h * 0.20 + 7), 12, fill=(24, 22, 20))
            d.rounded_rectangle((x, y, x + w * 0.092, y + h * 0.20), 12, fill=mix(col, K, 0.18))
            d.rounded_rectangle((x + 7, y + 5, x + w * 0.092 - 7, y + h * 0.20 - 12), 10, fill=col)
            t = str((r * 9 + c) % 10) if c < 6 else (("CR", "NS", "PO", "RA")[r] if c == 6 else ("GRO", "PAP", "TOB", "OFF")[r] if c == 7 else ("X", "+", "-", "=")[r])
            words(im, (x + w * 0.046, y + h * 0.09), t, "Fira Sans:Bold", h * 0.10, K if c < 6 or c == 8 else W, w * 0.07)
    return aged(im, 82, 0.4, 0.10)


def total(n):
    im, w, h = canvas(n, (16, 22, 18))
    words(im, (w * 0.95, h * 0.53), "0.00", "Liberation Mono:Bold", h * 0.86, (90, 230, 150), anchor="rm")
    return aged(im, 83, 0.05, 0.0)


def freezer(n):
    im, w, h = canvas(n, (236, 240, 244))
    d = ImageDraw.Draw(im)
    words(im, (w * 0.5, h * 0.40), "FROZEN FOODS", "Fira Sans:Black", h * 0.52, (30, 90, 170), w * 0.92)
    words(im, (w * 0.5, h * 0.82), "please close the lid", "Gelasio:Italic", h * 0.20, (30, 90, 170), w * 0.6)
    d.rectangle((0, 0, w, h * 0.05), fill=(30, 90, 170))
    return aged(im, 84, 0.6, 0.10)


def star(n):
    im, w, h = canvas(n, (250, 214, 40))
    flash(im, w / 2, h / 2, w * 0.49, "£1", "ONLY", (206, 24, 28), W, 16)
    return aged(im, 85, 0.3, 0.05)


def jar(n):
    t, ink = {"mint": ("Mint Imperials", (20, 90, 60)), "cola": ("Cola Cubes", (130, 30, 24)), "pear": ("Pear Drops", (170, 60, 90)), "humbug": ("Humbugs", (50, 34, 28)), "lemon": ("Sherbet Lemons", (150, 120, 10)), "rhubarb": ("Rhubarb & Custard", (170, 40, 60))}[n.split("_")[1]]
    im, w, h = canvas(n, (246, 240, 222))
    d = ImageDraw.Draw(im)
    d.rectangle((w * 0.03, h * 0.05, w * 0.97, h * 0.95), outline=ink, width=6)
    words(im, (w * 0.5, h * 0.40), t, "TeX Gyre Bonum:Bold Italic", h * 0.30, ink, w * 0.88)
    write(im, (w * 0.5, h * 0.86), "95p a quarter", h * 0.30, (24, 34, 110), anchor="ms", w=w * 0.8)
    return aged(im, 86 + len(n), 0.3, 0.14)


def charity(n):
    im, w, h = canvas(n, (30, 80, 150), (16, 50, 110))
    words(im, (w * 0.5, h * 0.14), "LIFEBOAT", "Fira Sans:Black", h * 0.13, W, w * 0.86)
    d = ImageDraw.Draw(im)
    d.polygon([(w * 0.12, h * 0.52), (w * 0.88, h * 0.52), (w * 0.74, h * 0.68), (w * 0.24, h * 0.68)], fill=(230, 110, 30))
    d.rectangle((w * 0.34, h * 0.38, w * 0.62, h * 0.52), fill=W)
    d.line([(x, h * 0.72 + 9 * math.sin(x / 22.0)) for x in range(0, w, 6)], fill=W, width=8)
    words(im, (w * 0.5, h * 0.86), "Every penny floats", "Gelasio:Italic", h * 0.08, W, w * 0.84)
    return aged(im, 87, 0.3, 0.06)


def dairy(n):
    im, w, h = canvas(n, (26, 66, 130))
    words(im, (w * 0.5, h * 0.52), "LOW BANK DAIRY", "Fira Sans:Black", h * 0.70, (206, 216, 230), w * 0.94)
    return aged(im, 88, 0.6, 0.10)


def photo(n):
    """Two photographs by the till: a girl in a school blazer, and the shop on the day it opened."""
    im, w, h = canvas(n, (196, 176, 150), (140, 120, 100))
    d = ImageDraw.Draw(im)
    if n == "photo_b":
        x, y, r = w * 0.5, h * 0.40, w * 0.17
        d.polygon([(x - r * 2.2, h), (x - r * 1.9, y + r * 1.9), (x - r * 0.5, y + r * 1.3), (x + r * 0.5, y + r * 1.3), (x + r * 1.9, y + r * 1.9), (x + r * 2.2, h)], fill=(26, 40, 74))
        d.polygon([(x - r * 0.5, y + r * 1.3), (x + r * 0.5, y + r * 1.3), (x, y + r * 2.6)], fill=(236, 232, 222))
        d.polygon([(x - r * 0.10, y + r * 1.6), (x + r * 0.10, y + r * 1.6), (x + r * 0.16, y + r * 2.6), (x - r * 0.16, y + r * 2.6)], fill=(150, 30, 30))
        d.ellipse((x - r * 1.35, y - r * 1.5, x + r * 1.35, y + r * 0.9), fill=(24, 18, 16))
        d.ellipse((x - r * 0.86, y - r * 0.95, x + r * 0.86, y + r * 1.15), fill=(112, 70, 44))
        d.arc((x - r * 0.42, y + r * 0.10, x + r * 0.42, y + r * 0.70), 15, 165, fill=(240, 230, 220), width=9)
        for s in (-1, 1):
            d.ellipse((x + s * r * 0.36 - 7, y - r * 0.16 - 7, x + s * r * 0.36 + 7, y - r * 0.16 + 7), fill=(20, 14, 12))
    else:
        d.rectangle((0, h * 0.80, w, h), fill=(120, 112, 104))
        d.rectangle((w * 0.14, h * 0.10, w * 0.86, h * 0.82), fill=(140, 84, 60))
        d.rectangle((w * 0.14, h * 0.30, w * 0.86, h * 0.42), fill=(30, 62, 46))
        words(im, (w * 0.5, h * 0.36), "OKAFOR & DAUGHTER", "Gelasio:Bold", h * 0.075, (240, 228, 190), w * 0.6)
        d.rectangle((w * 0.36, h * 0.46, w * 0.82, h * 0.72), fill=(60, 70, 76))
        d.rectangle((w * 0.18, h * 0.46, w * 0.31, h * 0.82), fill=(40, 46, 44))
        for x, s, c in ((0.50, 1.0, (40, 44, 60)), (0.58, 0.55, (170, 40, 50))):
            d.ellipse((w * x - h * 0.035 * s, h * (0.84 - 0.36 * s), w * x + h * 0.035 * s, h * (0.84 - 0.27 * s)), fill=(90, 56, 38))
            d.rectangle((w * x - h * 0.05 * s, h * (0.84 - 0.27 * s), w * x + h * 0.05 * s, h * 0.90), fill=c)
    im = im.filter(ImageFilter.GaussianBlur(2.0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h), outline=(240, 236, 224), width=int(w * 0.035))
    return aged(im, 89 + len(n), 0.2, 0.22, (240, 196, 140))


def mat(n):
    im, w, h = canvas(n, (40, 42, 44))
    words(im, (w * 0.5, h * 0.38), "THANK YOU", "Fira Sans:Black", h * 0.20, (150, 150, 146), w * 0.8)
    words(im, (w * 0.5, h * 0.62), "for shopping round the corner", "Gelasio:Italic", h * 0.09, (150, 150, 146), w * 0.8)
    return aged(im, 93, 0.8, 0.08)


PAINTER = {"fascia": fascia, "case": lambda n: aged(canvas(n, (120, 26, 28))[0], 1, 0.4), "gazette": gazette, "bill": bill, "poster": poster, "calendar": calendar, "clock": clock, "tobacco": tobacco, "fridge": fridge, "hours": hours, "open": opened, "ledger": ledger, "lost": lost,
           "phone": phone, "dial": dial, "number": number, "strip": strip, "keys": keys, "total": total, "freezer": freezer, "star": star, "jar": jar, "charity": charity, "dairy": dairy, "photo": photo, "mat": mat, "note": note, "card": card}


def paint(n):
    im = PAINTER[n.split("_")[0]](n)
    _, _, w, h = C.cell(n)
    return im if im.size == (w, h) else im.resize((w, h), Image.LANCZOS)


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "export", "shop", "tex")
    os.makedirs(root, exist_ok=True)
    if len(sys.argv) > 2:
        for q in sys.argv[2:]:
            paint(q).save(os.path.join(root, "_%s.png" % q))
    else:
        atlas(C.SIGNS_CELLS, paint, os.path.join(root, "T_Shop_Signs_BC.png"))
        print("T_Shop_Signs_BC.png")
