"""THE DROP - the two textures of the parked cars (plain Python with numpy, opencv and pillow; nothing from outside).

    python3 td_car_textures.py <folder>        writes T_City_CarPlates.png and T_City_CarMarks.png (they belong in export/city/cars)

T_City_CarPlates  2048 x 2048, 2 x 9 British number plates of 520 x 111 mm, one registration each, all invented. R: the characters (79 mm
                  high, 14 mm stroke, 11 mm apart, 33 mm between the groups), G: the blue band, B: the bolts' caps and the line at the foot.
                  White or yellow is the material's business (td_ue_city.py).
T_City_CarMarks   1024 x 1024, tiles, 1.5 m a side on the bodywork. R: wipe marks and dried drops in the lacquer (roughness), G: road
                  film with its runs and splashes, B: fine dust, A: beads of rain.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REGS = ["GB26 KTR", "LB19 HWE", "GB14 OJP", "LB67 RNA", "GB71 YCK", "LB22 DVX", "GB08 UMT", "LB58 FWS", "GB23 ELN",
        "LB16 PZO", "GB61 XAK", "LB24 TGH", "GB70 NVE", "LB12 BRD", "GB17 SCW", "LB73 AJL", "R417 TGB", "N532 HLB"]
# strokes of the characters on a 50 x 79 mm field (y down), each a corner list with a radius; what sticks out of the field is cut off
V, TOP, MID, LOW = [(7, -9), (7, 88)], [(7, 7), (59, 7)], [(7, 38), (44, 38)], [(7, 72), (59, 72)]
BOX = [(25, 7), (43, 7), (43, 72), (7, 72), (7, 7), (25, 7)]
G = {
    "A": [([(3.5, 92), (25, -7), (46.5, 92)], 0), ([(12, 55), (38, 55)], 0)],
    "B": [(V, 0), ([(7, 7), (40, 7), (40, 37), (7, 37)], 13), ([(7, 37), (43, 37), (43, 72), (7, 72)], 15)],
    "C": [([(43, 26), (43, 7), (7, 7), (7, 72), (43, 72), (43, 53)], 16)],
    "D": [(V, 0), ([(7, 7), (43, 7), (43, 72), (7, 72)], 18)],
    "E": [(V, 0), (TOP, 0), (MID, 0), (LOW, 0)],
    "F": [(V, 0), (TOP, 0), (MID, 0)],
    "G": [([(43, 25), (43, 7), (7, 7), (7, 72), (43, 72), (43, 45)], 16), ([(26, 45), (50, 45)], 0)],
    "H": [(V, 0), ([(43, -9), (43, 88)], 0), ([(7, 38), (43, 38)], 0)],
    "J": [([(43, -9), (43, 72), (7, 72), (7, 52)], 16)],
    "K": [(V, 0), ([(50, -9), (9, 47)], 0), ([(19, 31), (50, 90)], 0)],
    "L": [(V, 0), (LOW, 0)],
    "M": [(V, 0), ([(43, -9), (43, 88)], 0), ([(5, -6), (25, 46), (45, -6)], 0)],
    "N": [(V, 0), ([(43, -9), (43, 88)], 0), ([(5, -4), (45, 83)], 0)],
    "O": [(BOX, 18)], "0": [(BOX, 18)],
    "P": [(V, 0), ([(7, 7), (43, 7), (43, 44), (7, 44)], 16)],
    "R": [(V, 0), ([(7, 7), (43, 7), (43, 41), (7, 41)], 15), ([(23, 41), (47, 92)], 0)],
    "S": [([(43, 23), (43, 7), (7, 7), (7, 38), (43, 38), (43, 72), (7, 72), (7, 56)], 15)],
    "T": [([(-9, 7), (59, 7)], 0), ([(25, 7), (25, 88)], 0)],
    "U": [([(7, -9), (7, 72), (43, 72), (43, -9)], 18)],
    "V": [([(3.5, -13), (25, 86), (46.5, -13)], 0)],
    "W": [([(3, -13), (13.5, 86), (25, 12), (36.5, 86), (47, -13)], 0)],
    "X": [([(3, -9), (47, 88)], 0), ([(47, -9), (3, 88)], 0)],
    "Y": [([(3, -9), (25, 42), (47, -9)], 0), ([(25, 40), (25, 88)], 0)],
    "Z": [([(-9, 7), (59, 7)], 0), ([(46, 4), (4, 75)], 0), ([(-9, 72), (59, 72)], 0)],
    "1": [([(7, -9), (7, 88)], 0)],
    "2": [([(7, 25), (7, 7), (43, 7), (43, 37), (6, 70)], 16), ([(-9, 72), (59, 72)], 0)],
    "3": [([(7, 24), (7, 7), (42, 7), (42, 37), (20, 37)], 14), ([(20, 37), (43, 37), (43, 72), (7, 72), (7, 55)], 15)],
    "4": [([(35, -9), (35, 88)], 0), ([(38, -8), (5, 57), (59, 57)], 0)],
    "5": [([(48, 7), (9, 7), (7, 39)], 0), ([(6, 36), (43, 31), (43, 72), (7, 72), (7, 56)], 16)],
    "6": [([(43, 23), (43, 7), (7, 7), (7, 72), (43, 72), (43, 35), (7, 35)], 16)],
    "7": [([(-9, 7), (45, 7), (17, 92)], 0)],
    "8": [([(25, 7), (41, 7), (41, 36), (9, 36), (9, 7), (25, 7)], 13), ([(25, 36), (43, 36), (43, 72), (7, 72), (7, 36), (25, 36)], 15)],
    "9": [([(7, 56), (7, 72), (43, 72), (43, 7), (7, 7), (7, 44), (43, 44)], 16)],
}


def rounded(pts, r):
    """The corner list with every inner corner replaced by an arc of radius r."""
    pts = [np.array(p, float) for p in pts]
    if r <= 0:
        return pts
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        k = min(r, lu * 0.5 if a is not pts[0] else lu, lv * 0.5 if c is not pts[-1] else lv)
        p, q = b + u / lu * k, b + v / lv * k
        for t in np.linspace(0, 1, 13):                                            # a quarter circle, as a rational curve
            w = 0.7071
            out.append(((1 - t) ** 2 * p + 2 * t * (1 - t) * w * b + t * t * q) / ((1 - t) ** 2 + 2 * t * (1 - t) * w + t * t))
    out.append(pts[-1])
    return out


def glyph(ch, k):
    """The character as a mask, k pixels to the millimetre."""
    w = 14 if ch == "1" else 50
    im = Image.new("L", (int(w * k), int(79 * k)), 0)
    d = ImageDraw.Draw(im)
    for pts, r in G[ch]:
        q = rounded(pts, r)
        for a, b in zip(q, q[1:]):
            t = (b - a) / max(np.linalg.norm(b - a), 1e-6)
            n = np.array([-t[1], t[0]]) * 7.0
            d.polygon([tuple((p * k)) for p in (a + n, b + n, b - n, a - n)], fill=255)
        for p in q[1:-1]:
            d.ellipse([(p[0] - 7) * k, (p[1] - 7) * k, (p[0] + 7) * k, (p[1] + 7) * k], fill=255)
    return im


def plate(reg, i, k=8):
    W, H = int(520 * k), int(111 * k)
    chars, caps = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    band = Image.new("L", (W, H), 0)
    wide = sum((33 if c == " " else (14 if c == "1" else 50)) for c in reg) + 11 * (len(reg) - 3)
    has_band = i % 3 == 0
    x = (520 - wide) / 2.0 + (14 if has_band else 0)
    for a, b in zip(reg, reg[1:] + " "):
        if a == " ":
            x += 33
            continue
        g = glyph(a, k)
        chars.paste(255, (int(x * k), int(16 * k)), g)
        x += (14 if a == "1" else 50) + (0 if b == " " else 11)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", int(5.2 * k))
    d = ImageDraw.Draw(chars)
    line = ("LOW BANK MOTORS", "GRAYBRIDGE CAR SALES", "HOLT & SONS  GRAYBRIDGE")[i % 3]
    d.text((W / 2, 103.5 * k), line, font=small, fill=190, anchor="mm")
    if has_band:                                                                    # the blue band with UK on it
        db = ImageDraw.Draw(band)
        db.rounded_rectangle([3 * k, 5 * k, 41 * k, 106 * k], radius=5 * k, fill=255)
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", int(25 * k))
        ImageDraw.Draw(caps).text((22 * k, 82 * k), "UK", font=f, fill=255, anchor="mm")
    dc = ImageDraw.Draw(caps)
    for cx in (52, 468) if i % 2 else (168, 352):                                      # caps over the screws
        if not (has_band and cx == 52):
            dc.ellipse([(cx - 6.5) * k, (12 - 6.5) * k, (cx + 6.5) * k, (12 + 6.5) * k], outline=150, width=int(1.1 * k))
    cell = (1024, 228)
    return np.stack([np.asarray(x_.resize(cell, Image.LANCZOS)) for x_ in (chars, band, caps)], -1)


def plates(path):
    im = np.zeros((2052, 2048, 3), np.uint8)
    for i, reg in enumerate(REGS):
        r, c = i // 2, i % 2
        im[r * 228:(r + 1) * 228, c * 1024:(c + 1) * 1024] = plate(reg, i)
    im = cv2.resize(im, (2048, 2048), interpolation=cv2.INTER_AREA)
    Image.fromarray(im).save(path)


def noise(n, lo, hi, seed, stretch=1.0):
    """Tiling noise with waves between lo and hi to the tile, 0..1; stretch > 1 draws it out downwards."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((n, n)))
    y, x = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij")
    r = np.hypot(x, y * stretch)
    a = np.where((r >= lo) & (r <= hi), 1.0 / np.maximum(r, 1.0), 0.0)
    v = np.real(np.fft.ifft2(f * a))
    v = (v - v.mean()) / v.std()
    return np.clip(0.5 + 0.22 * v, 0, 1)


def dots(n, count, r0, r1, seed, power=2.5):
    """Tiling round drops: 1 in the middle, 0 at the edge."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    for _ in range(count):
        r = r0 + (r1 - r0) * rng.random() ** power
        cx, cy = rng.random(2) * n
        m = int(np.ceil(r)) + 1
        xs, ys = np.arange(int(cx) - m, int(cx) + m + 1), np.arange(int(cy) - m, int(cy) + m + 1)
        d = np.hypot(xs[None, :] - cx, (ys[:, None] - cy) * 0.92) / r
        v = np.clip(1 - d * d, 0, 1) ** 0.5
        ix = np.ix_(ys % n, xs % n)
        out[ix] = np.maximum(out[ix], v)
    return out


def marks(path):
    n = 1024
    # wiped with a cloth: long, slightly bent strokes that come and go
    stroke = noise(n, 24, 150, 40, stretch=8.0).T.astype(np.float32)
    bend = [(noise(n, 1, 3, 30 + i) - 0.5).astype(np.float32) * 190.0 for i in range(2)]
    y, x = np.meshgrid(np.arange(n, dtype=np.float32), np.arange(n, dtype=np.float32), indexing="ij")
    stroke = cv2.remap(stroke, (x + bend[0]) % n, (y + bend[1]) % n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    wipe = np.clip((noise(n, 1, 5, 20) - 0.42) * 3, 0, 1) * stroke
    dried = dots(n, 900, 1.5, 7.0, 7)
    ring = np.clip(dried * 4, 0, 1) * np.clip(1.25 - dried, 0, 1)                        # a drop dries with a rim
    r = np.clip(0.18 + 0.55 * wipe / wipe.max() + 0.5 * ring * noise(n, 2, 8, 60) + 0.2 * (noise(n, 3, 24, 61) - 0.5), 0, 1)
    runs = noise(n, 14, 90, 70, stretch=7.0)
    cloud = noise(n, 2, 20, 71)
    splash = np.clip(dots(n, 9000, 0.6, 2.6, 72, 3.0) * 1.4, 0, 1)
    g = np.clip(0.34 * runs + 0.45 * cloud + 0.26 * splash * cloud * 1.5 + 0.14 * noise(n, 60, 300, 73), 0, 1)
    b = np.clip(0.5 * noise(n, 40, 420, 80) + 0.5 * noise(n, 4, 40, 81), 0, 1)
    bead = np.maximum(dots(n, 9000, 1.0, 4.2, 90, 2.0), dots(n, 700, 3.0, 8.0, 91, 2.0))
    im = np.stack([r, g, b, bead], -1)
    Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA").save(path)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    plates(os.path.join(out, "T_City_CarPlates.png"))
    marks(os.path.join(out, "T_City_CarMarks.png"))
    print("[car textures] done:", out)
