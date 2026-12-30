"""THE DROP - mission 3.7: what the small telly on Mr Okafor's stall shows, 640 x 480, made from pictures taken in the game (Linux side).

  python3 make_story37_telly.py <folder with the pictures> <out>

The folder holds tv_<thing>.png (td_ue_look.py, 1280 x 720, in the crypt), hana.png, carrick.png, eli.png (the studio of td_ue_stall37.py) and priya, ruiz, lena, theo.png (TD_Close in the crypt).
What is not there is left out and reported. Out: T_Story37_Tv_<name>.png; the names are the lines' own, without M37_Tv_.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 640, 480
SANS, BOLD = "DejaVuSansCondensed.ttf", "DejaVuSansCondensed-Bold.ttf"
RED, DARK = (176, 24, 28), (16, 20, 34)


def font(size, bold=True):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + (BOLD if bold else SANS), size)


def crop(im, cx, cy, wide):
    """A 4:3 piece of a picture: its middle and its width as shares of the picture's width and height."""
    h, w = im.shape[:2]
    cw = min(wide * w, w)
    ch = cw * 0.75
    if ch > h:
        ch, cw = h, h / 0.75
    x = float(np.clip(cx * w - cw / 2, 0, w - cw))
    y = float(np.clip(cy * h - ch / 2, 0, h - ch))
    piece = im[int(y):int(y + ch), int(x):int(x + cw)]
    return cv2.resize(piece, (W, H), interpolation=cv2.INTER_AREA if cw > W else cv2.INTER_CUBIC)


def broadcast(im, lift=1.0, cold=0.0, soft=0.7, white=0.0):
    """Exposed for a telly: the light part near white, blacks lifted a little, colours a touch too strong, and as sharp as a small camera sends it. white: how far its white balance takes
    the yellow out of a lantern's light, 0 to 1."""
    f = im.astype(np.float32) / 255.0
    if white > 0.0:
        lin = f ** 2.2
        light = lin[lin.mean(axis=2) > np.percentile(lin.mean(axis=2), 80.0)].mean(axis=0)
        gain = (light.mean() / np.maximum(light, 1e-4)) ** white
        f = np.clip(lin * np.minimum(gain, 6.0), 0, 4) ** (1 / 2.2)
    top = np.percentile(f.max(axis=2), 98.0)
    f = np.clip(f * lift * 0.90 / max(top, 0.08), 0, 1.4)
    f = f / (1.0 + np.maximum(f - 0.8, 0) * 0.8)
    f = np.clip(f, 0, 1) ** 0.86
    grey = f.mean(axis=2, keepdims=True)
    f = grey + (f - grey) * 1.12
    f = f * np.array([1.0 + 0.10 * cold, 1.0, 1.0 - 0.10 * cold], np.float32)      # BGR
    f = 0.035 + 0.955 * f
    f = cv2.GaussianBlur(f, (0, 0), soft)
    rng = np.random.default_rng(7)
    f += rng.normal(0, 0.012, f.shape[:2]).astype(np.float32)[..., None]
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)


def badge(d, x, y, s=1.0):
    d.rounded_rectangle((x, y, x + 46 * s, y + 46 * s), radius=5 * s, fill=RED)
    d.text((x + 23 * s, y + 23 * s), "9", font=font(int(38 * s)), fill=(255, 255, 255), anchor="mm")


def strap(im, big, small="", live=False, clock="18:0", minute=1):
    p = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).convert("RGBA")
    over = Image.new("RGBA", p.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    if big:
        y = 386 if small else 402
        wide = max(font(24).getlength(big), font(17, False).getlength(small)) + 40
        d.rectangle((44, y, 44 + wide, 440), fill=DARK + (226,))
        d.rectangle((44, y, 50, 440), fill=RED + (255,))
        d.text((64, y + 8), big, font=font(24), fill=(255, 255, 255, 255))
        if small:
            d.text((64, y + 33), small, font=font(17, False), fill=(214, 220, 232, 255))
    badge(d, 540, 34)
    d.text((563, 90), "GRAYBRIDGE", font=font(11), fill=(255, 255, 255, 235), anchor="mm")
    if live:
        d.rectangle((44, 36, 104, 62), fill=RED + (255,))
        d.text((74, 49), "LIVE", font=font(18), fill=(255, 255, 255, 255), anchor="mm")
        d.rectangle((104, 36, 244, 62), fill=DARK + (226,))
        d.text((114, 49), "LOW BANK", font=font(16), fill=(255, 255, 255, 255), anchor="lm")
    _ = clock, minute
    return Image.alpha_composite(p, over).convert("RGB")


def before():
    """What stands on the screen until the news begin: the station's clock."""
    v = np.linspace(0, 1, H)[:, None]
    u = np.linspace(-1, 1, W)[None, :]
    k = np.clip(1.0 - 0.55 * v - 0.35 * u * u, 0, 1)
    im = np.dstack([k * 34, k * 46, k * 104]).astype(np.uint8)
    p = Image.fromarray(im)
    d = ImageDraw.Draw(p)
    cx, cy, r = W // 2, 200, 104
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(232, 236, 244), width=5)
    for i in range(60):
        a = np.pi * i / 30
        r0 = r - (20 if i % 5 == 0 else 10)
        d.line((cx + r0 * np.sin(a), cy - r0 * np.cos(a), cx + (r - 7) * np.sin(a), cy - (r - 7) * np.cos(a)), fill=(232, 236, 244), width=4 if i % 5 == 0 else 1)
    for a, l, w in ((np.pi * (5 + 59 / 60) / 6, 58, 8), (np.pi * 59 / 30, 82, 5), (np.pi * 42 / 30, 86, 2)):
        d.line((cx, cy, cx + l * np.sin(a), cy - l * np.cos(a)), fill=(255, 255, 255) if w > 2 else (240, 70, 60), width=w)
    badge(d, 214, 344, 0.9)
    d.text((268, 364), "GRAYBRIDGE NEWS", font=font(24), fill=(255, 255, 255), anchor="lm")
    d.text((W // 2, 414), "AT SIX", font=font(20, False), fill=(200, 210, 232), anchor="mm")
    return p


# name: picture, middle x and y and width of the piece, brightness, coldness, the strap's two lines, live
SHOWS = {
    "Evening": ("hana2", 0.5, 0.52, 0.52, 1.0, 0.1, "HANA LEE", "Low Bank", False),
    "Notebook": ("tv_notebook", 0.74, 0.66, 0.50, 1.0, 0.0, "FIELD NOTES, AUGUST", "", False),
    "Slate": ("tv_slate", 0.49, 0.46, 0.66, 1.0, 0.0, "SEVEN DAYS, THREE A DAY", "", False),
    "Gauge": ("tv_gauge", 0.50, 0.40, 0.72, 1.0, 0.0, "THE CONTRACTOR'S GAUGE", "", False),
    "Bolt": ("tv_bolt", 0.48, 0.52, 0.70, 1.0, 0.0, "60 METRES DOWN", "", False),
    "Core": ("tv_core", 0.49, 0.56, 0.62, 1.0, 0.0, "EVERY 400 HOURS", "", False),
    "Paper": ("tv_paper", 0.62, 0.62, 0.62, 1.0, 0.0, "PERMIT WITHDRAWN", "", False),
    "Rope": ("TD_Shot00754", 0.66, 0.80, 0.27, 1.0, 0.0, "", "", False),
    "Film": ("TD_Shot00641", 0.5, 0.42, 0.42, 1.0, 0.0, "UNDER LOW BANK, THIS WEEK", "", False),
    "Report": ("tv_report", 0.48, 0.42, 0.70, 1.0, 0.0, "INSPECTOR'S REPORT, 1894", "", False),
    "Names": ("tv_names", 0.52, 0.5, 0.74, 1.0, 0.0, "", "", False),
    "FacePriya": ("priya", 0.5, 0.46, 0.60, 1.0, 0.1, "DR PRIYA SHAH", "Hydrogeologist", False),
    "FaceRuiz": ("ruiz", 0.5, 0.46, 0.60, 1.0, 0.1, "DANA RUIZ", "Watch Manager, suspended", False),
    "FaceLena": ("lena", 0.5, 0.46, 0.60, 1.0, 0.1, "DR LENA WARD", "Reported missing in August", False),
    "FaceTheo": ("theo", 0.5, 0.46, 0.60, 1.0, 0.1, "THEO MERCER", "Low Bank", False),
    "FaceEli": ("eli", 0.5, 0.52, 0.52, 1.0, 0.1, "ELI VANCE", "Rope technician", False),
    "Live": ("carrick", 0.56, 0.50, 0.58, 1.0, 0.1, "OWEN CARRICK", "Carrick Development", True),
}
WHITE = {"Notebook": 0.75, "Slate": 0.8, "Gauge": 0.7, "Bolt": 0.75, "Core": 0.75, "Paper": 0.7, "Report": 0.55, "Names": 0.6, "Rope": 0.5}


def main(src, out):
    os.makedirs(out, exist_ok=True)
    before().save(os.path.join(out, "T_Story37_Tv_Before.png"))
    lost = []
    for name, (pic, cx, cy, wide, lift, cold, big, small, live) in SHOWS.items():
        im = cv2.imread(os.path.join(src, pic + ".png"))
        if im is None:
            lost.append(name)
            continue
        piece = crop(im, cx, cy, wide)
        if name == "Notebook":                             # it lies across the table
            piece = crop(cv2.rotate(piece, cv2.ROTATE_90_CLOCKWISE), 0.5, 0.5, 1.0)
        strap(broadcast(piece, lift, cold, white=WHITE.get(name, 0.0)), big, small, live).save(os.path.join(out, "T_Story37_Tv_%s.png" % name))
    print("%d pictures, not there: %s" % (1 + len(SHOWS) - len(lost), ", ".join(lost) or "none"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
