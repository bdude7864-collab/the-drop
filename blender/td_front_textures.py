"""THE DROP - textures for Low Bank's shopfronts and house fronts, drawn with numpy and Pillow (no Blender needed):

    python3 blender/td_front_textures.py [brick] [grime] [signs] [prints]        (all of them when none is named)

Writes to export/fronts/:
  T_Front_Brick_M   an 1890s wall in Flemish bond, 2.7 x 2.7 m: R tone inside a brick, G mortar, B a number per brick, A height. Painted; since
                    December 22, 2026 the project uses the photographed one of td_scan_brick.py, so "brick" is drawn only when it is named
  T_Front_Brick_N   its normal map (DirectX green)
  T_Front_Grime     tileable dirt masks: R blotches, G vertical runs, B speckle, A flaking
  T_Front_Signs     44 shop signs, 2 columns x 22 rows of 2048 x 186 px cells (SIGNS below lists them)
  T_Front_Prints    posters, notices, projecting signs, tags, plates and figures with alpha (PRINTS below has the cells)
The kit (blender/td_front_kit.py) imports SIGNS and PRINTS from here for its UVs, so the two always agree.
Pillow and the free fonts (Anton, Archivo Black, Bitter, Crimson, Lora, Montserrat, Poppins, TeX Gyre...) are on the Linux
side only; on the PC this file is only imported for its tables.
"""
import math
import os
import random
import sys

BASE = os.environ.get("TD_BASE") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(BASE, "export", "fronts")

# ------------------------------------------------------------------ the sign list: one per cell, row by row, left to right
# (key, trade, main line, small line, layout, ground colour, letter colour, font, wear 0..1)
SIGNS = [
    ("bakery", "bakery", "LOW BANK BAKERY", "BREAD  \u00b7  ROLLS  \u00b7  CAKES", "small_under", (38, 52, 44), (222, 196, 128), "Crimson Text:Bold", 0.35),
    ("hardware", "hardware", "GREAVES IRONMONGERS", "TOOLS \u00b7 PAINT \u00b7 KEYS CUT", "sides", (116, 24, 20), (240, 232, 208), "Archivo Black:Regular", 0.45),
    ("barber", "barber", "SAL\u2019S BARBERS", "", "stripes", (238, 234, 222), (28, 40, 84), "Bitter:Black", 0.3),
    ("keys", "keys", "KEYS CUT", "SHOE REPAIRS  WHILE YOU WAIT", "key", (228, 178, 28), (20, 20, 22), "Anton:Regular", 0.4),
    ("pharmacy", "pharmacy", "PHARMACY", "PELL & DAUGHTER  \u00b7  DISPENSING CHEMISTS", "cross", (236, 240, 236), (14, 104, 66), "Montserrat:Bold", 0.2),
    ("wash", "laundry", "LAUNDERETTE", "WASH  \u00b7  DRY  \u00b7  SERVICE WASHES", "bubbles", (30, 92, 140), (246, 246, 240), "Poppins:Bold", 0.35),
    ("butcher", "butcher", "R. HOLLIS & SONS", "FAMILY BUTCHERS", "small_under", (24, 24, 26), (226, 206, 160), "TeX Gyre Bonum:Bold", 0.3),
    ("flowers", "florist", "The Flower Room", "", "plain", (206, 214, 200), (52, 74, 58), "TeX Gyre Chorus:Medium Italic", 0.25),
    ("books", "books", "SAYER BOOKS", "NEW & SECOND HAND  \u00b7  BOUGHT & SOLD", "small_under", (56, 22, 30), (230, 214, 178), "Gelasio:Bold", 0.4),
    ("cafe", "cafe", "RIVERSIDE CAFE", "", "ends", (236, 226, 200), (150, 36, 28), "TeX Gyre Adventor:Bold", 0.4),
    ("pizza", "takeaway", "MARCHETTI\u2019S", "PIZZA  \u00b7  PASTA  \u00b7  TO TAKE AWAY", "tricolour", (236, 236, 228), (150, 28, 26), "Lora:Bold Italic", 0.3),
    ("chicken", "takeaway", "GOLDEN CHICKEN", "OPEN TILL LATE", "lightbox", (204, 32, 24), (252, 214, 60), "Montserrat:Black Italic", 0.3),
    ("nails", "beauty", "Lux Nails", "HANDS \u00b7 FEET \u00b7 BROWS", "small_right", (236, 214, 216), (92, 44, 62), "DM Sans:Medium", 0.15),
    ("hair", "barber", "CURL UP & DYE", "HAIR FOR EVERYONE", "small_under", (40, 36, 44), (226, 150, 176), "Poppins:SemiBold", 0.25),
    ("phones", "electrical", "FONE FIX", "SCREENS \u00b7 BATTERIES \u00b7 UNLOCKING", "lightbox", (22, 54, 112), (250, 250, 250), "Inter:Black", 0.2),
    ("carpets", "carpets", "KOVACS CARPETS & FLOORS", "", "plain", (232, 208, 60), (150, 20, 24), "Anton:Regular", 0.55),
    ("tailor", "clothes", "M. SOKOL  TAILOR", "ALTERATIONS  \u00b7  REPAIRS  \u00b7  DRY CLEANING", "small_under", (20, 34, 52), (212, 178, 104), "TeX Gyre Pagella:Bold", 0.35),
    ("clocks", "antiques", "LINDQVIST", "WATCHES & CLOCKS", "clock", (34, 30, 28), (214, 190, 132), "TeX Gyre Termes:Bold", 0.4),
    ("pets", "pets", "TULLY\u2019S PET SUPPLIES", "", "paw", (62, 118, 74), (246, 240, 210), "Poppins:Bold", 0.45),
    ("cycles", "cycles", "ODELL CYCLES", "SALES \u00b7 REPAIRS \u00b7 SECOND HAND", "wheel", (226, 226, 220), (30, 34, 40), "Montserrat:ExtraBold Italic", 0.4),
    ("music", "electrical", "DRUMMOND MUSIC", "RECORDS  TAPES  INSTRUMENTS", "small_right", (24, 24, 28), (232, 84, 40), "TeX Gyre Adventor:Bold", 0.45),
    ("deli", "deli", "PETRIDES", "DELICATESSEN  \u00b7  OLIVES  \u00b7  CHEESES", "small_under", (22, 66, 96), (240, 234, 214), "Cardo:Bold", 0.3),
    ("fish", "butcher", "WHITLOCK\u2019S FRESH FISH", "", "waves", (232, 240, 240), (18, 72, 110), "Bitter:ExtraBold", 0.45),
    ("fruit", "greengrocer", "BRANDT FRUIT & VEGETABLES", "", "plain", (24, 72, 40), (246, 226, 120), "Bitter:Bold", 0.5),
    ("news", "news", "LOW BANK NEWS", "NEWSAGENT  \u00b7  TOBACCO  \u00b7  SWEETS  \u00b7  CARDS", "small_under", (146, 26, 28), (248, 244, 232), "Fira Sans:ExtraBold", 0.4),
    ("wines", "bottles", "FENWICK WINES", "OFF LICENCE  \u00b7  BEERS  \u00b7  SPIRITS", "small_under", (44, 16, 24), (220, 190, 130), "Cardo:Bold", 0.3),
    ("pawn", "antiques", "PAWNBROKER", "GOLD BOUGHT  \u00b7  MONEY LENT", "balls", (28, 28, 30), (228, 178, 50), "Archivo Black:Regular", 0.35),
    ("bookie", "office", "J. VARLEY", "BOOKMAKER  \u00b7  RACING  \u00b7  FOOTBALL", "sides", (14, 66, 52), (244, 206, 92), "Archivo Black:Regular", 0.35),
    ("furniture", "furniture", "SECOND HAND FURNITURE", "HOUSES CLEARED", "handmade", (228, 222, 206), (32, 40, 96), "Comic Relief:Bold", 0.6),
    ("antiques", "antiques", "Vance & Mercer", "ANTIQUES", "small_right", (60, 72, 62), (224, 208, 166), "TeX Gyre Chorus:Medium Italic", 0.35),
    ("repairs", "electrical", "TV & RADIO REPAIRS", "", "ghost", (66, 88, 108), (210, 206, 190), "TeX Gyre Heros:Bold", 0.8),
    ("taxi", "office", "BRIDGE CARS", "MINICABS", "checks", (236, 188, 30), (18, 18, 18), "Archivo Black:Regular", 0.4),
    ("optician", "optician", "NOVAK OPTICIANS", "", "glasses", (226, 230, 232), (36, 44, 60), "DM Sans:Bold", 0.2),
    ("funeral", "office", "J. HARGREAVE", "FUNERAL DIRECTORS  \u00b7  MEMORIALS", "small_under", (28, 22, 40), (206, 200, 186), "TeX Gyre Termes:Regular", 0.2),
    ("paint", "hardware", "PAINT & WALLPAPER", "", "swatches", (244, 240, 228), (40, 40, 44), "Anton:Regular", 0.5),
    ("workwear", "clothes", "DUARTE WORKWEAR", "BOOTS \u00b7 OVERALLS \u00b7 UNIFORMS", "sides", (32, 44, 60), (240, 150, 40), "Fira Sans:Black", 0.4),
    ("chippy", "chippy", "LOW BANK FISH BAR", "FISH & CHIPS  \u00b7  PIES  \u00b7  FRYING TONIGHT", "waves2", (24, 74, 116), (250, 246, 232), "Montserrat:Black", 0.35),
    ("tattoo", "beauty", "BLACK HARBOUR", "TATTOO", "small_right", (18, 18, 19), (226, 220, 206), "TeX Gyre Termes:Bold", 0.3),
    ("blank", "empty", "", "", "stripped", (92, 98, 96), (150, 148, 140), "Anton:Regular", 0.95),
    ("ghostname", "empty", "A. TRAN  FABRICS", "", "ghost", (70, 40, 38), (190, 178, 160), "Bitter:Black", 0.9),
    ("pub", "pub", "THE LIGHTERMAN", "", "rules", (22, 44, 40), (222, 186, 98), "TeX Gyre Bonum:Bold", 0.4),
    ("pub2", "pub", "FINE ALES  \u00b7  WINES  \u00b7  GOOD FOOD", "", "rules", (22, 44, 40), (222, 186, 98), "TeX Gyre Bonum:Demi", 0.45),
    ("charity", "clothes", "GRAYBRIDGE HOSPICE SHOP", "CLOTHES  \u00b7  BOOKS  \u00b7  BRIC-A-BRAC", "small_under", (70, 44, 104), (246, 244, 250), "Poppins:SemiBold", 0.25),
    ("bank", "empty", "GRAYBRIDGE & COUNTY BANK", "", "ghost", (94, 90, 80), (196, 188, 168), "TeX Gyre Termes:Bold", 0.6),
]
SIGN_COLS, SIGN_ROWS, SIGN_W, SIGN_H, SIGN_PX = 2, 22, 2048, 186, 4096


def sign_uv(i):
    """(u0, v0, u1, v1) of sign i in the atlas, v from the bottom of the picture as Blender counts it, 3 px inside."""
    c, r = i % SIGN_COLS, i // SIGN_COLS
    x0, y0 = c * SIGN_W, r * SIGN_H
    p = 3.0
    return ((x0 + p) / SIGN_PX, 1.0 - (y0 + SIGN_H - p) / SIGN_PX, (x0 + SIGN_W - p) / SIGN_PX, 1.0 - (y0 + p) / SIGN_PX)


# ------------------------------------------------------------------ the print atlas: name -> (x, y, w, h) in px of 4096
PRINTS = {}


def _cells():
    x = 0
    for i in range(8):                                   # projecting signs, square boards 512 x 512
        PRINTS["blade%d" % i] = (i * 512, 0, 512, 512)
    for i in range(10):                                  # posters 384 x 576
        PRINTS["poster%d" % i] = (i * 384, 512, 384, 576)
    for i in range(10):
        PRINTS["poster%d" % (10 + i)] = (i * 384, 1088, 384, 576)
    for i in range(6):                                   # notices, 640 x 448
        PRINTS["notice%d" % i] = (i * 640, 1664, 640, 448)
    for i in range(4):                                   # tags 1024 x 512
        PRINTS["tag%d" % i] = (i * 1024, 2112, 1024, 512)
    for i in range(4):
        PRINTS["tag%d" % (4 + i)] = (i * 1024, 2624, 1024, 512)
    PRINTS["pubsign"] = (0, 3136, 384, 512)
    for i in range(3):                                   # house agents' boards
        PRINTS["agent%d" % i] = (384 + 288 * i, 3136, 288, 384)
    for i in range(2):                                   # council notices
        PRINTS["council%d" % i] = (1248 + 256 * i, 3136, 256, 362)
    for i in range(2):                                   # the evening paper's bills
        PRINTS["headline%d" % i] = (1760, 3136 + 256 * i, 288, 256)
    for i in range(6):                                   # price stickers
        PRINTS["price%d" % i] = (384 + 128 * i, 3520, 128, 128)
    PRINTS["lucky"] = (1248, 3500, 256, 148)
    PRINTS["telephone"] = (1504, 3500, 256, 148)
    PRINTS["chipboard"] = (3840, 1664, 256, 448)
    PRINTS["ghost_a"] = (2048, 3136, 1024, 512)
    PRINTS["ghost_b"] = (3072, 3136, 1024, 512)
    for i in range(10):                                  # house figures, brass or white on black, 128 x 160
        PRINTS["d%d" % i] = (i * 128, 3648, 128, 160)
    for i in range(10):
        PRINTS["w%d" % i] = (1280 + i * 128, 3648, 128, 160)
    for i, n in enumerate(("alarm0", "alarm1", "cctv", "open", "closed", "push", "nomail", "beware")):
        PRINTS[n] = (2560 + i * 192, 3648, 192, 160)
    for i in range(8):                                   # stickers, cards and small papers 256 x 256
        PRINTS["card%d" % i] = (i * 256, 3808, 256, 256)
    PRINTS["menu"] = (2048, 3808, 192, 288)
    PRINTS["hours"] = (2240, 3808, 192, 288)
    PRINTS["plate0"] = (2432, 3808, 384, 144)
    PRINTS["plate1"] = (2432, 3952, 384, 144)
    PRINTS["bell"] = (2816, 3808, 128, 288)
    PRINTS["bell4"] = (2944, 3808, 192, 288)
    PRINTS["secured"] = (3136, 3808, 432, 288)
    for i, n in enumerate(("run_rust", "run_pale", "run_moss")):      # stains that hang under iron, lead and leaks
        PRINTS[n] = (3840, 512 + 384 * i, 256, 384)
    PRINTS["plate2"] = (3568, 3808, 384, 144)
    PRINTS["plate3"] = (3568, 3952, 384, 144)
    PRINTS["collections"] = (3952, 3808, 144, 156)        # the pillar box's plate


_cells()
PRINT_PX = 4096


def print_uv(name):
    x, y, w, h = PRINTS[name]
    p = 1.5
    return ((x + p) / PRINT_PX, 1.0 - (y + h - p) / PRINT_PX, (x + w - p) / PRINT_PX, 1.0 - (y + p) / PRINT_PX)


# ------------------------------------------------------------------ drawing
def run(which):
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
    import subprocess
    os.makedirs(OUT, exist_ok=True)
    rng = np.random.default_rng(1893)

    def spec(n, beta, ax=1.0, ay=1.0, seed=0, lo=0.0, hi=1e9, m=None):
        """Tileable noise 0..1 (n x m): white noise shaped to 1/f^beta, stretched by ax, ay, between lo and hi cycles."""
        m = m or n
        r = np.random.default_rng(seed)
        fy = np.fft.fftfreq(n)[:, None] * n * ay
        fx = np.fft.rfftfreq(m)[None, :] * m * ax
        f = np.sqrt(fx * fx + fy * fy)
        f[0, 0] = 1.0
        amp = f ** (-beta / 2.0)
        amp[f < lo] = 0.0
        amp[f > hi] = 0.0
        amp[0, 0] = 0.0
        ph = r.random((n, m // 2 + 1)) * 2 * np.pi
        a = np.fft.irfft2(amp * np.exp(1j * ph), s=(n, m))
        a -= a.mean()
        a /= (a.std() + 1e-9)
        return np.clip(0.5 + a / 6.0, 0.0, 1.0)

    def st(a, b, x):
        t = np.clip((x - a) / (b - a), 0.0, 1.0)
        return t * t * (3 - 2 * t)

    def save(a, name):
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
        im.save(os.path.join(OUT, name + ".png"), optimize=False, compress_level=4)
        print("[fronts tex]", name, im.size, im.mode)

    if "brick" in which:
        N, T = 2048, 2.7
        px = N / T
        yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
        wx = (spec(N, 2.2, seed=1) - 0.5) * 9.0 + (spec(N, 1.6, seed=2, lo=40) - 0.5) * 4.0
        wy = (spec(N, 2.2, seed=3) - 0.5) * 9.0 + (spec(N, 1.6, seed=4, lo=40) - 0.5) * 4.0
        x, y = (xx + wx) / px, (yy + wy) / px
        ch, per = 0.075, 0.3375
        row = np.floor(y / ch).astype(int)
        nrow = int(round(T / ch))
        rowm = row % nrow
        fy = y - row * ch
        xs = x + np.where(rowm % 2 == 1, per / 2.0, 0.0) + (np.random.default_rng(5).random(nrow)[rowm] - 0.5) * 0.012
        k = np.floor(xs / per).astype(int)
        nper = int(round(T / per))
        fx = xs - k * per
        head = fx >= 0.225
        w = np.where(head, 0.1125, 0.225)
        fx = np.where(head, fx - 0.225, fx)
        bid = (rowm * 64 + (k % nper) * 2 + head.astype(int))
        R = np.random.default_rng(6)
        rnd = R.random((nrow * 64 + 64, 4))
        r0, r1, r2, r3 = (rnd[bid, i] for i in range(4))
        j = 0.0045 + 0.0018 * r2                       # half the joint, a little different per brick
        dx = np.minimum(fx, w - fx) - j
        dy = np.minimum(fy, ch - fy) - j
        rr = 0.006
        d = np.minimum(dx, dy)
        corner = (dx < rr) & (dy < rr)
        d = np.where(corner, rr - np.sqrt(np.maximum(rr - dx, 0) ** 2 + np.maximum(rr - dy, 0) ** 2), d)
        chip = spec(N, 1.6, seed=7, lo=24)
        d = d - np.where(chip > 0.62, (chip - 0.62) * 0.022, 0.0)   # chipped arrises
        brick = st(-0.0008, 0.0016, d)
        fine = spec(N, 1.0, seed=8, lo=30)
        mid = spec(N, 1.8, seed=9, lo=6)
        pits = st(0.70, 0.78, spec(N, 0.9, seed=10, lo=90))
        spall = st(0.62, 0.72, spec(N, 2.0, seed=11, lo=8)) * (r3 > 0.82)     # faces blown by frost on some bricks
        h_b = 0.86 + 0.10 * (r1 - 0.5) + 0.10 * (fine - 0.5) + 0.12 * (mid - 0.5) - 0.18 * pits - 0.32 * spall
        h_m = 0.42 + 0.30 * (spec(N, 1.4, seed=12, lo=10) - 0.5) + 0.22 * (spec(N, 0.8, seed=13, lo=90) - 0.5)
        edge = st(0.0, 0.007, d)
        H = h_m * (1 - brick) + (h_b - 0.10 * (1 - edge)) * brick
        tone = 0.5 + 0.55 * (fine - 0.5) + 0.75 * (mid - 0.5) - 0.25 * pits + 0.35 * spall
        M = np.stack([np.clip(tone, 0, 1), 1.0 - brick, r0, np.clip(H, 0, 1)], -1)
        save(M, "T_Front_Brick_M")
        depth = 0.0065 * px                                       # height range in px: 6.5 mm
        gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * 0.5 * depth
        gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * 0.5 * depth
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)            # image y runs down: this is the DirectX green
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        save(n * 0.5 + 0.5, "T_Front_Brick_N")

    if "grime" in which:
        N = 1024
        blot = st(0.28, 0.74, spec(N, 2.6, seed=21))
        run_ = spec(N, 1.7, ax=1.0, ay=22.0, seed=22, lo=3) * 0.7 + spec(N, 1.5, ax=1.0, ay=9.0, seed=23, lo=8) * 0.3
        run_ = st(0.36, 0.72, run_)
        speck = st(0.60, 0.74, spec(N, 0.9, seed=24, lo=28)) * st(0.35, 0.62, spec(N, 2.2, seed=25))
        warp = spec(N, 2.4, seed=26)
        flake = spec(N, 1.9, seed=27, lo=4) * 0.75 + spec(N, 0.9, seed=28, lo=50) * 0.25
        flake = (flake * 0.8 + warp * 0.2).ravel()               # spread evenly over 0..1: above 1 - p lies a share p of the wall
        order = np.empty(flake.size, np.float64)
        order[np.argsort(flake)] = np.arange(flake.size) / float(flake.size - 1)
        flake = order.reshape(N, N)
        save(np.stack([blot, run_, speck, flake], -1), "T_Front_Grime")

    # ---------------------------------------------------------------- lettering
    listing = subprocess.run(["fc-list", ":", "file", "family", "style"], capture_output=True, text=True).stdout if ({"signs", "prints"} & set(which)) else ""
    faces = {}
    for line in listing.splitlines():
        try:
            path, rest = line.split(": ", 1)
            fam, sty = rest.split(":style=", 1)
        except ValueError:
            continue
        for f in fam.split(","):
            for s in sty.split(","):
                faces.setdefault((f.strip(), s.strip()), path)
    cache = {}

    def font(spec_, size):
        fam, _, sty = spec_.partition(":")
        key = (spec_, size)
        if key in cache:
            return cache[key]
        path = faces.get((fam, sty)) or faces.get((fam, "Bold")) or faces.get((fam, "Regular"))
        if path is None:
            path = next((p for (f, s), p in faces.items() if f == fam), None)
        if path is None:
            raise RuntimeError("no font " + spec_)
        ft = ImageFont.truetype(path, size)
        if "[" in os.path.basename(path):                      # a variable font: pick the named weight
            try:
                ft.set_variation_by_name(sty)
            except Exception:  # noqa
                pass
        cache[key] = ft
        return ft

    def text_im(s, spec_, h, track=0.0, sx=1.0):
        """The words as a tight mask whose capitals are about h px tall."""
        size = int(h * 1.42)
        ft = font(spec_, size)
        cap = ft.getbbox("H")
        size = max(8, int(size * h / max(1, cap[3] - cap[1])))
        ft = font(spec_, size)
        adv = [ft.getlength(c) + track * h for c in s]
        W = int(sum(adv)) + 2 * h
        im = Image.new("L", (W, int(h * 2.6)), 0)
        d = ImageDraw.Draw(im)
        if track:
            x = float(h)
            for c, a in zip(s, adv):
                d.text((x, h * 0.6), c, fill=255, font=ft)
                x += a
        else:
            d.text((h, h * 0.6), s, fill=255, font=ft)
        bb = im.getbbox() or (0, 0, 1, 1)
        im = im.crop(bb)
        if sx != 1.0:
            im = im.resize((max(1, int(im.size[0] * sx)), im.size[1]), Image.LANCZOS)
        return im

    def fit(s, spec_, h, maxw, track=0.0):
        im = text_im(s, spec_, h, track)
        if im.size[0] > maxw:
            im = im.resize((int(maxw), im.size[1]), Image.LANCZOS) if im.size[0] < maxw * 1.18 else \
                im.resize((int(maxw), max(1, int(im.size[1] * maxw / im.size[0]))), Image.LANCZOS)
        return im

    def put(base, mask, x, y, col):
        base.paste(Image.new("RGB", mask.size, col), (int(x), int(y)), mask)

    def mix(a, b, t):
        return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))

    if "signs" in which:
        W, H = SIGN_W, 200                                  # drawn 200 px tall, then fitted to the cell
        atlas = Image.new("RGB", (SIGN_PX, SIGN_PX), (60, 60, 60))
        n1 = spec(1024, 2.4, seed=31)
        n2 = spec(1024, 1.0, seed=32, lo=40)
        n3 = spec(1024, 1.7, ax=1.0, ay=14.0, seed=33, lo=4)
        n4 = spec(1024, 1.8, seed=34, lo=5) * 0.7 + spec(1024, 0.9, seed=35, lo=60) * 0.3

        def tile(a, i):
            """A W x H window into a noise, at another place per sign."""
            oy, ox = (i * 173) % 1024, (i * 311) % 1024
            b = np.roll(np.roll(a, oy, 0), ox, 1)
            return np.tile(b, (1, 3))[:H, :W]
        for i, (key, trade, main, small, layout, bg, fg, fnt, wear) in enumerate(SIGNS):
            R = random.Random(500 + i)
            im = Image.new("RGB", (W, H), bg)
            d = ImageDraw.Draw(im)
            letters = Image.new("L", (W, H), 0)          # where the lettering is: it wears and fades on its own
            cx = W // 2
            pad = 90
            lit = layout == "lightbox"

            def centre(mask, y, x=None, col=None):
                x = cx - mask.size[0] // 2 if x is None else x
                put(im, mask, x, y, col or fg)
                letters.paste(255, (int(x), int(y)), mask)
            dark = mix(bg, (0, 0, 0), 0.45)
            light = mix(bg, (255, 255, 255), 0.25)
            if layout in ("small_under", "rules", "clock", "balls"):
                if small:
                    m = fit(main, fnt, 78, W - 2 * pad - 200, 0.10)
                    s = fit(small, "TeX Gyre Heros Cn:Bold" if i % 2 else "Montserrat:SemiBold", 26, W - 2 * pad - 400, 0.42)
                    centre(m, 34)
                    centre(s, 142)
                else:
                    m = fit(main, fnt, 92, W - 2 * pad - 160, 0.08)
                    centre(m, 54)
                if layout in ("rules",) or i % 3 == 0:
                    d.rectangle((26, 18, W - 26, H - 18), outline=fg, width=3)
                    d.rectangle((36, 28, W - 36, H - 28), outline=mix(fg, bg, 0.4), width=1)
                if layout == "clock":
                    for x in (200, W - 200):
                        d.ellipse((x - 58, 42, x + 58, 158), outline=fg, width=7)
                        d.line((x, 100, x, 58), fill=fg, width=6)
                        d.line((x, 100, x + 26, 114), fill=fg, width=6)
                if layout == "balls":
                    for x in (230, W - 230):
                        for (ax, ay) in ((0, 62), (-34, 118), (34, 118)):
                            d.ellipse((x + ax - 26, ay - 26, x + ax + 26, ay + 26), fill=fg)
            elif layout in ("sides", "small_right", "key"):
                m = fit(main, fnt, 104, W * 0.60, 0.03)
                x = pad + (150 if layout == "key" else 0)
                centre(m, 48, x)
                if small:
                    words = [w.strip() for w in small.split("\u00b7")] if "\u00b7" in small else [small[:len(small) // 2].rsplit(" ", 1)[0], small[len(small[:len(small) // 2].rsplit(" ", 1)[0]):].strip()] if len(small) > 14 else [small]
                    hh = min(34, int(120 / max(1, len(words))))
                    y = 100 - (len(words) * (hh + 14) - 14) // 2
                    for w in words:
                        s = fit(w, "Montserrat:Bold", hh, W * 0.26, 0.08)
                        centre(s, y, W - pad - s.size[0])
                        y += hh + 14
                    d.line((x + m.size[0] + 60, 40, x + m.size[0] + 60, 160), fill=fg, width=4)
                if layout == "key":
                    d.ellipse((60, 64, 132, 136), outline=fg, width=18)
                    d.rectangle((128, 92, 218, 108), fill=fg)
                    d.rectangle((186, 108, 198, 132), fill=fg)
                    d.rectangle((206, 108, 218, 126), fill=fg)
            elif layout == "stripes":
                for x in range(-60, 420, 60):
                    c = [(186, 32, 34), (240, 238, 230), (34, 52, 120), (240, 238, 230)][(x // 60) % 4]
                    d.polygon(((x, H), (x + 60, H), (x + 150, 0), (x + 90, 0)), fill=c)
                    d.polygon(((W - x, H), (W - x - 60, H), (W - x - 150, 0), (W - x - 90, 0)), fill=c)
                centre(fit(main, fnt, 88, W - 1040, 0.06), 56)
            elif layout == "cross":
                for x in (170, W - 170):
                    d.rectangle((x - 22, 34, x + 22, 166), fill=(20, 140, 80))
                    d.rectangle((x - 66, 78, x + 66, 122), fill=(20, 140, 80))
                centre(fit(main, fnt, 86, W - 760, 0.22), 28)
                centre(fit(small, "Montserrat:Medium", 26, W - 900, 0.3), 142)
            elif layout == "bubbles":
                for _ in range(70):
                    x, y, r = R.uniform(0, 520) if R.random() < 0.5 else W - R.uniform(0, 520), R.uniform(0, H), R.uniform(6, 46)
                    d.ellipse((x - r, y - r, x + r, y + r), outline=light, width=3)
                centre(fit(main, fnt, 92, W - 900, 0.05), 30)
                centre(fit(small, "Poppins:Medium", 26, W - 900, 0.2), 146)
            elif layout == "ends":
                d.rectangle((0, 0, W, 16), fill=fg)
                d.rectangle((0, H - 16, W, H), fill=fg)
                centre(fit(main, fnt, 96, W - 700, 0.2), 52)
                for x in (190, W - 190):                    # a cup
                    d.pieslice((x - 48, 40, x + 48, 150), 0, 180, fill=fg)
                    d.arc((x + 34, 84, x + 74, 124), 270, 90, fill=fg, width=9)
                    d.rectangle((x - 62, 150, x + 62, 158), fill=fg)
            elif layout == "tricolour":
                for x0 in (0, W - 330):
                    for q, c in enumerate(((20, 110, 60), (240, 238, 230), (190, 32, 34))):
                        d.rectangle((x0 + q * 110, 0, x0 + q * 110 + 110, H), fill=c)
                centre(fit(main, fnt, 88, W - 860, 0.04), 30)
                centre(fit(small, "Lora:Medium", 26, W - 860, 0.24), 146)
            elif lit:
                d.rounded_rectangle((8, 8, W - 8, H - 8), 26, outline=mix(bg, (255, 255, 255), 0.5), width=6)
                m = fit(main, fnt, 112, W * 0.62, 0.02)
                put(im, m, 114, 52, dark)
                centre(m, 46, 108)
                s = fit(small, "Montserrat:Bold", 32, W * 0.27, 0.05)
                d.rounded_rectangle((W - s.size[0] - 150, 58, W - 70, 142), 22, fill=fg)
                put(im, s, W - s.size[0] - 110, 84, bg)
            elif layout == "paw":
                centre(fit(main, fnt, 88, W - 640, 0.04), 58)
                for x in (160, W - 160):
                    d.ellipse((x - 38, 92, x + 38, 156), fill=fg)
                    for (ax, ay) in ((-48, 78), (-18, 50), (18, 50), (48, 78)):
                        d.ellipse((x + ax - 15, ay - 19, x + ax + 15, ay + 19), fill=fg)
            elif layout == "wheel":
                centre(fit(main, fnt, 92, W * 0.50, 0.02), 30, 330)
                centre(fit(small, "Montserrat:SemiBold", 25, W * 0.5, 0.18), 146, 334)
                for x in (150, W - 460, W - 210):
                    d.ellipse((x - 82, 18, x + 82, 182), outline=fg, width=8)
                    for q in range(12):
                        a = q * math.pi / 6
                        d.line((x, 100, x + 80 * math.cos(a), 100 + 80 * math.sin(a)), fill=mix(fg, bg, 0.45), width=2)
                d.line((W - 460, 100, W - 335, 100, W - 300, 40, W - 210, 100), fill=(180, 40, 36), width=10)
                d.line((W - 335, 100, W - 390, 40, W - 300, 40), fill=(180, 40, 36), width=10)
            elif layout == "waves":
                for y in range(150, 200, 16):
                    pts = [(x, y + 7 * math.sin(x / 46.0 + y)) for x in range(0, W + 1, 12)]
                    d.line(pts, fill=mix(fg, bg, 0.45), width=5)
                centre(fit(main, fnt, 88, W - 420, 0.05), 40)
            elif layout == "waves2":                        # the chip shop: a fish, and the small print under the name
                centre(fit(main, fnt, 86, W * 0.60, 0.03), 34, W * 0.30)
                centre(fit(small, "Montserrat:SemiBold", 26, W * 0.60, 0.14), 146, W * 0.30)
                d.ellipse((130, 52, 420, 152), fill=fg)
                d.polygon(((400, 102), (520, 46), (520, 158)), fill=fg)
                d.ellipse((176, 84, 198, 106), fill=bg)
                d.arc((180, 60, 260, 146), 290, 70, fill=bg, width=6)
            elif layout == "stripe_sun":
                for q, c in enumerate(((214, 74, 40), (232, 140, 44), (242, 196, 70))):
                    d.rectangle((0, 150 + q * 16, W, 164 + q * 16), fill=c)
                    d.pieslice((W - 420 + q * 26, 26 + q * 26, W - 160 - q * 26, 286 - q * 26), 180, 360, fill=c)
                centre(fit(main, fnt, 94, W * 0.62, 0.02), 34, pad)
            elif layout == "handmade":
                m = fit(main, fnt, 92, W - 700, 0.0).rotate(0.5, expand=True, resample=Image.BICUBIC)
                centre(m, 34, pad)
                centre(fit(small, "Comic Relief:Bold", 40, 420, 0.0).rotate(-3, expand=True, resample=Image.BICUBIC), 82, W - 540, (170, 30, 30))
            elif layout == "checks":
                for x in range(0, W, 40):
                    for y in (0, 20, 160, 180):
                        if ((x // 40) + (y // 20)) % 2 == 0:
                            d.rectangle((x, y, x + 40, y + 20), fill=fg)
                centre(fit(main, fnt, 92, 700, 0.12), 54, 330)
                centre(fit(small, fnt, 70, 620, 0.04), 66, W - 860)
            elif layout == "glasses":
                centre(fit(main, fnt, 78, W * 0.62, 0.14), 60, W * 0.27)
                for x in (190, 330):
                    d.ellipse((x - 58, 46, x + 58, 154), outline=fg, width=13)
                d.arc((236, 76, 284, 116), 200, 340, fill=fg, width=11)
            elif layout == "swatches":
                cols = ((186, 40, 36), (226, 126, 40), (240, 200, 60), (84, 140, 70), (40, 110, 150), (60, 60, 130), (130, 60, 110))
                for q, c in enumerate(cols):
                    d.rectangle((q * W / 7, 150, (q + 1) * W / 7, H), fill=c)
                    d.rectangle((q * W / 7 + 60, 150, q * W / 7 + 78, 150 + R.uniform(4, 40)), fill=c)
                centre(fit(main, fnt, 104, W - 700, 0.08), 26)
            elif layout == "awning":
                for q in range(0, W, 128):
                    d.pieslice((q, -64, q + 128, 56), 0, 180, fill=fg if (q // 128) % 2 else (236, 226, 200), outline=fg)
                centre(fit(main, fnt, 78, W - 500, 0.12), 88)
            elif layout in ("ghost", "stripped"):
                if main:                                    # letters gone: their pale shapes, dirt outlines and fixing holes stay
                    m = fit(main, fnt, 96, W - 360, 0.10)
                    x = cx - m.size[0] // 2
                    halo = m.filter(ImageFilter.GaussianBlur(5))
                    put(im, halo, x, 52, mix(bg, (0, 0, 0), 0.35))
                    put(im, m, x, 52, mix(bg, fg, 0.42))
                    keep = Image.new("L", m.size, 0)        # a few letters still hang on
                    kd = ImageDraw.Draw(keep)
                    for q in range(3):
                        x0 = R.uniform(0.02, 0.86) * m.size[0]
                        kd.rectangle((x0, 0, x0 + m.size[1] * R.uniform(0.7, 1.7), m.size[1]), fill=255)
                    centre(ImageChops.multiply(m, keep), 52, x)
                for _ in range(46):
                    x, y = R.uniform(40, W - 40), R.choice((R.uniform(50, 80), R.uniform(120, 160)))
                    d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(24, 20, 18))
                    d.line((x, y, x + R.uniform(-2, 2), y + R.uniform(14, 60)), fill=mix(bg, (88, 46, 22), 0.55), width=3)
                if not main:                                # the last sign's battens and glue are left
                    for x in (70, W * 0.34, W * 0.66, W - 90):
                        d.rectangle((x, 0, x + 26, H), fill=(120, 100, 74))
            else:                                           # plain
                centre(fit(main, fnt, 104 if fnt.startswith("Anton") else 92, W - 2 * pad - 120, 0.05), 48)
            # shade on painted letters: a thin dropped shadow on every third sign
            if layout in ("small_under", "plain", "rules") and i % 3 == 1:
                sh = ImageChops.offset(letters, 5, 5)
                sh = ImageChops.subtract(sh, letters)
                im.paste(Image.new("RGB", (W, H), mix(bg, (0, 0, 0), 0.6)), (0, 0), sh)
            a = np.asarray(im).astype(np.float32) / 255.0
            L = np.asarray(letters).astype(np.float32) / 255.0
            nn1, nn2, nn3, nn4 = tile(n1, i), tile(n2, i), tile(n3, i), tile(n4, i)
            yy = np.linspace(0, 1, H)[:, None]
            xx = np.linspace(0, 1, W)[None, :]
            # sun fades the colour towards a chalky tone, more on old signs; letters flake first
            grey = a.mean(-1, keepdims=True)
            fade = (0.10 + 0.38 * wear) * (0.6 + 0.8 * nn1)[..., None]
            a = a * (1 - fade) + (grey * 0.55 + 0.45 * np.array([0.62, 0.60, 0.55])) * fade
            under = np.array(bg, np.float32) / 255.0
            under = under * 0.62 + np.array([0.42, 0.38, 0.32]) * 0.38
            patch = nn4 * 0.72 + nn1 * 0.28                    # flakes come in patches, not everywhere
            fl = st(0.76 - 0.20 * wear, 0.79 - 0.20 * wear, patch) * L * (0.0 if lit else 1.0)
            a = a * (1 - fl[..., None]) + under * fl[..., None]
            if not lit:                                     # the ground flakes to primer or bare wood along the bottom edge
                edge = np.exp(-(1 - yy) * 9.0) * 0.10 + np.exp(-yy * 14.0) * 0.05 + np.exp(-xx * 60) * 0.08 + np.exp(-(1 - xx) * 60) * 0.08
                g = st(0.82 - 0.24 * wear, 0.85 - 0.24 * wear, patch + edge)
                wood = np.array([0.36, 0.29, 0.22]) * (0.7 + 0.6 * nn2[..., None])
                a = a * (1 - g[..., None] * 0.9) + wood * g[..., None] * 0.9
            # runs of dirt from the cornice, thicker at the top and along the bottom lip
            runs = st(0.45, 0.80, nn3) * (0.25 + 0.75 * np.exp(-yy * 2.2)) * (0.35 + 0.5 * wear)
            a = a * (1 - runs[..., None] * np.array([0.55, 0.58, 0.62]))
            a = a * (1 - (0.22 * np.exp(-(1 - yy) * 16.0) + 0.30 * np.exp(-yy * 20.0))[..., None])
            a = a * (0.86 + 0.22 * nn1)[..., None] * (0.95 + 0.1 * nn2)[..., None]
            if lit:                                         # dead tubes behind the plastic: one end duller
                a = a * (1.0 - 0.25 * st(0.55, 0.9, xx if i % 2 else 1 - xx))[..., None]
            if not lit:                                     # board joints
                for q in ((1, 3), (2, 3)) if i % 2 else ((1, 2),):
                    x = int(W * q[0] / q[1]) + R.randint(-20, 20)
                    a[:, x:x + 3] *= 0.45
            cell = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
            atlas.paste(cell.resize((SIGN_W, SIGN_H), Image.LANCZOS), ((i % SIGN_COLS) * SIGN_W, (i // SIGN_COLS) * SIGN_H))
        atlas.save(os.path.join(OUT, "T_Front_Signs.png"), compress_level=4)
        print("[fronts tex] T_Front_Signs", atlas.size)

    if "prints" in which:
        draw_prints(np, Image, ImageDraw, ImageFilter, ImageChops, spec, st, text_im, fit, put, mix)


def draw_prints(np, Image, ImageDraw, ImageFilter, ImageChops, spec, st, text_im, fit, put, mix):
    P = PRINT_PX
    atlas = Image.new("RGBA", (P, P), (0, 0, 0, 0))
    n1 = spec(1024, 2.4, seed=41)
    n2 = spec(1024, 1.0, seed=42, lo=40)
    n4 = spec(1024, 1.8, seed=44, lo=5) * 0.7 + spec(1024, 0.9, seed=45, lo=60) * 0.3

    def window(a, w, h, i):
        b = np.roll(np.roll(a, (i * 197) % 1024, 0), (i * 331) % 1024, 1)
        return np.tile(b, (2, 2))[:h, :w]

    def cell(name, im, alpha=None, wear=0.4, tear=0.0, i=0, fade=0.3):
        """Weather a picture and drop it in its cell. tear: how much of the paper is gone from its edges."""
        x, y, w, h = PRINTS[name]
        im = im.convert("RGB").resize((w, h), Image.LANCZOS) if im.size != (w, h) else im.convert("RGB")
        a = np.asarray(im).astype(np.float32) / 255.0
        g = a.mean(-1, keepdims=True)
        m1, m2, m4 = window(n1, w, h, i), window(n2, w, h, i + 3), window(n4, w, h, i + 5)
        f = (fade * (0.5 + m1))[..., None]
        a = a * (1 - f) + (g * 0.6 + 0.4 * np.array([0.66, 0.63, 0.56])) * f
        a = a * (0.84 + 0.26 * m1)[..., None] * (0.94 + 0.12 * m2)[..., None]
        al = np.ones((h, w), np.float32) if alpha is None else np.asarray(alpha.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
        if tear > 0:
            yy, xx = np.mgrid[0:h, 0:w]
            e = np.minimum(np.minimum(xx, w - 1 - xx) / (0.34 * w), np.minimum(yy, h - 1 - yy) / (0.34 * h))
            keep = st(0.0, 0.02, e + (m4 - 0.5) * 1.5 + 0.42 - tear)
            al = al * keep
            rim = np.clip(keep * (1 - st(0.02, 0.10, e + (m4 - 0.5) * 1.5 + 0.42 - tear)), 0, 1)
            a = a * (1 - rim[..., None] * 0.8) + 0.78 * rim[..., None] * 0.8
        out = np.concatenate([np.clip(a, 0, 1), np.clip(al, 0, 1)[..., None]], -1)
        atlas.paste(Image.fromarray((out * 255).astype(np.uint8), "RGBA"), (x, y))

    def board(w, h, bg):
        im = Image.new("RGB", (w, h), bg)
        return im, ImageDraw.Draw(im)
    # ---- projecting signs
    blades = [("BARBER", (240, 238, 230), (30, 44, 100), "pole"), ("BAKERY", (92, 44, 24), (240, 214, 150), "loaf"), ("KEYS", (232, 186, 40), (20, 20, 20), "key"),
              ("CAFE", (28, 62, 50), (240, 230, 200), "cup"), ("PHARMACY", (240, 244, 240), (16, 130, 74), "cross"), ("BOOKS", (74, 26, 34), (232, 214, 170), "book"),
              ("TATTOO", (20, 20, 21), (230, 224, 210), "star"), ("NEWS", (170, 30, 32), (250, 246, 236), "news")]
    for i, (word, bg, fg, pic) in enumerate(blades):
        im, d = board(512, 512, bg)
        d.rectangle((14, 14, 497, 497), outline=fg, width=7)
        m = fit(word, "Archivo Black:Regular" if i % 2 else "Bitter:Black", 74, 420, 0.06)
        put(im, m, 256 - m.size[0] // 2, 390, fg)
        if pic == "pole":
            for y in range(-60, 330, 60):
                d.polygon(((206, 70 + y + 60), (306, 70 + y), (306, 70 + y + 30), (206, 70 + y + 90)), fill=(190, 34, 34))
                d.polygon(((206, 70 + y + 90), (306, 70 + y + 30), (306, 70 + y + 60), (206, 70 + y + 120)), fill=(34, 56, 130))
            d.rectangle((160, 336, 352, 496), fill=bg)
            d.rectangle((160, 0, 352, 48), fill=bg)
            d.rectangle((14, 14, 497, 497), outline=fg, width=7)
            d.rounded_rectangle((192, 40, 320, 74), 10, fill=(150, 152, 156))
            d.rounded_rectangle((192, 330, 320, 364), 10, fill=(150, 152, 156))
            put(im, m, 256 - m.size[0] // 2, 390, fg)
        elif pic == "loaf":
            d.rounded_rectangle((110, 130, 402, 330), 90, fill=fg)
            for x in (180, 246, 312):
                d.line((x, 160, x + 36, 240), fill=bg, width=16)
        elif pic == "key":
            d.ellipse((90, 130, 240, 280), outline=fg, width=36)
            d.rectangle((228, 188, 430, 222), fill=fg)
            d.rectangle((350, 222, 376, 270), fill=fg)
            d.rectangle((402, 222, 430, 256), fill=fg)
        elif pic == "cup":
            d.pieslice((140, 60, 350, 330), 0, 180, fill=fg)
            d.arc((320, 200, 410, 290), 270, 90, fill=fg, width=22)
            d.rectangle((110, 336, 390, 352), fill=fg)
            for x in (200, 250, 300):
                d.arc((x - 16, 80, x + 16, 160), 90, 270, fill=fg, width=9)
        elif pic == "cross":
            d.rectangle((206, 70, 306, 350), fill=fg)
            d.rectangle((116, 160, 396, 260), fill=fg)
        elif pic == "book":
            d.polygon(((96, 120), (250, 160), (250, 340), (96, 300)), fill=fg)
            d.polygon(((416, 120), (262, 160), (262, 340), (416, 300)), fill=fg)
        elif pic == "star":
            pts = []
            for q in range(10):
                r = 140 if q % 2 == 0 else 58
                an = -math.pi / 2 + q * math.pi / 5
                pts.append((256 + r * math.cos(an), 215 + r * math.sin(an)))
            d.polygon(pts, outline=fg, width=14)
        else:
            d.rectangle((130, 90, 382, 340), fill=fg)
            d.rectangle((150, 110, 362, 160), fill=bg)
            for y in range(180, 330, 22):
                d.line((150, y, 246, y), fill=bg, width=7)
                d.line((266, y, 362, y), fill=bg, width=7)
        cell("blade%d" % i, im, i=i, fade=0.32)
    # ---- posters: gigs, markets, lost cat, sale, closing down, moved, work wanted
    looks = [("CLOSING DOWN", "EVERYTHING MUST GO", (240, 220, 40), (190, 20, 24), "big"), ("SALE", "LAST FEW DAYS", (196, 24, 28), (250, 246, 236), "big"),
             ("LOST CAT", "GREY  \u00b7  WHITE FEET  \u00b7  REWARD", (238, 234, 222), (30, 30, 32), "cat"), ("LOW BANK MARKET", "SATURDAYS  8 TILL 2", (38, 90, 74), (244, 232, 190), "tents"),
             ("THE LONG FALL", "LIVE  \u00b7  FRIDAY  \u00b7  DOORS 8", (22, 22, 26), (236, 72, 60), "rays"), ("BOXING", "SATURDAY NIGHT  \u00b7  6 BOUTS", (240, 206, 60), (24, 24, 26), "faces"),
             ("RIVER WALK", "SUNDAY  \u00b7  MEET AT THE BRIDGE", (120, 160, 180), (24, 44, 70), "bridge"), ("PIANO LESSONS", "ALL AGES", (244, 240, 230), (40, 40, 44), "keys"),
             ("SAVE LOW BANK", "PUBLIC MEETING THURSDAY 7.30", (230, 226, 214), (180, 30, 30), "fist"), ("STREET DANCE", "NEW CLASSES", (230, 60, 130), (250, 240, 60), "rays"),
             ("SAVE LOW BANK", "NO MORE DIGGING", (178, 28, 30), (246, 242, 230), "big"), ("ORCHESTRA", "SPRING CONCERT", (30, 40, 74), (226, 200, 140), "bars"),
             ("WANTED", "OLD RADIOS  TOOLS  COINS", (228, 214, 180), (50, 36, 26), "text"), ("CIRCUS", "ONE WEEK ONLY", (214, 50, 36), (250, 220, 90), "rays"),
             ("STAFF WANTED", "ASK INSIDE", (244, 242, 236), (24, 50, 120), "text"), ("ROOM TO LET", "QUIET HOUSE  \u00b7  NO SMOKERS", (242, 238, 210), (30, 30, 34), "text"),
             ("WE HAVE MOVED", "OVER THE BRIDGE", (240, 240, 236), (20, 70, 110), "text"), ("CRACKS?", "TELL US WHEN YOU SEE THEM", (250, 250, 246), (200, 40, 30), "crack"),
             ("FILM CLUB", "THURSDAYS", (20, 26, 30), (120, 200, 190), "bars"), ("BLOOD DONORS", "NEEDED TODAY", (246, 246, 244), (196, 26, 32), "drop")]
    for i, (t1, t2, bg, fg, pic) in enumerate(looks):
        R = random.Random(900 + i)
        im, d = board(384, 576, bg)
        big = pic in ("big", "text")
        words = t1.split(" ") if (big or len(t1) > 11) else [t1]
        y = 40
        hh = (300 // len(words) + 20 if len(words) > 1 else 230) if big else 60
        for w in words:
            m = text_im(w, "Anton:Regular" if big or i % 2 == 0 else "Archivo Black:Regular", hh, 0.02)
            if m.size[0] > 336:                              # tall and narrow, as a printer would set it
                m = m.resize((336, m.size[1]), Image.LANCZOS)
            put(im, m, 192 - m.size[0] // 2, y, fg)
            y += m.size[1] + (26 if big else 18)
        lines, cur = [], ""
        for w in t2.split(" "):
            if len(cur) + len(w) > 15:
                lines.append(cur.strip())
                cur = ""
            cur += " " + w
        lines.append(cur.strip())
        yb = 548 - 38 * len(lines)
        for k, l in enumerate(lines):
            m = fit(l, "Montserrat:Bold", 24, 330, 0.06)
            put(im, m, 192 - m.size[0] // 2, yb + 38 * k, fg)
        box = (36, y + 6, 348, yb - 22)
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        rad = max(20, min(box[2] - box[0], box[3] - box[1]) / 2)
        if box[3] - box[1] > 60:
            if pic == "rays":
                for q in range(0, 36, 2):
                    a0, a1 = q * math.pi / 18, (q + 1) * math.pi / 18
                    d.polygon(((cx, cy), (cx + 190 * math.cos(a0), cy + rad * math.sin(a0)), (cx + 190 * math.cos(a1), cy + rad * math.sin(a1))), fill=mix(bg, fg, 0.55))
                d.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=fg)
            elif pic == "cat":
                d.rectangle(box, fill=(120, 118, 112))
                d.ellipse((cx - 58, cy - 40, cx + 58, cy + 70), fill=(66, 66, 70))
                d.polygon(((cx - 54, cy - 6), (cx - 46, cy - 72), (cx - 8, cy - 34)), fill=(66, 66, 70))
                d.polygon(((cx + 54, cy - 6), (cx + 46, cy - 72), (cx + 8, cy - 34)), fill=(66, 66, 70))
                for s in (-1, 1):
                    d.ellipse((cx + s * 24 - 9, cy + 4, cx + s * 24 + 9, cy + 22), fill=(210, 210, 120))
            elif pic == "tents":
                for q in range(3):
                    x0 = box[0] + q * 104
                    d.polygon(((x0, cy), (x0 + 50, cy - 60), (x0 + 100, cy)), fill=(fg if q % 2 else (220, 90, 60)))
                    d.rectangle((x0 + 8, cy, x0 + 92, cy + 70), outline=fg, width=5)
            elif pic == "faces":
                for s in (-1, 1):
                    d.ellipse((cx + s * 76 - 54, cy - 70, cx + s * 76 + 54, cy + 66), fill=mix(bg, fg, 0.75))
                    d.rectangle((cx + s * 76 - 72, cy + 48, cx + s * 76 + 72, box[3]), fill=mix(bg, fg, 0.75))
            elif pic == "bridge":
                d.rectangle((box[0], cy + 30, box[2], cy + 44), fill=fg)
                for s in (-1, 1):
                    d.rectangle((cx + s * 86 - 8, cy - 70, cx + s * 86 + 8, cy + 92), fill=fg)
                    d.arc((cx - 86, cy - 160, cx + 86, cy + 26), 0, 180, fill=fg, width=6)
            elif pic == "keys":
                for q in range(9):
                    d.rectangle((box[0] + q * 34, box[1] + 10, box[0] + q * 34 + 32, box[3]), fill=(250, 250, 246), outline=(30, 30, 30))
                    if q % 7 not in (2, 6):
                        d.rectangle((box[0] + q * 34 + 22, box[1] + 10, box[0] + q * 34 + 44, cy + 20), fill=(20, 20, 22))
            elif pic == "fist":
                d.rounded_rectangle((cx - 60, cy - 60, cx + 60, cy + 30), 24, fill=fg)
                d.rectangle((cx - 36, cy + 20, cx + 36, box[3]), fill=fg)
                for q in range(1, 4):
                    d.line((cx - 60 + q * 30, cy - 58, cx - 60 + q * 30, cy - 10), fill=bg, width=5)
            elif pic == "bars":
                for q in range(9):
                    hgt = (box[3] - box[1]) * R.uniform(0.2, 1.0)
                    d.rectangle((box[0] + q * 35, box[3] - hgt, box[0] + q * 35 + 24, box[3]), fill=mix(bg, fg, R.uniform(0.4, 1.0)))
            elif pic == "crack":
                x, yy_ = cx - 60, box[1]
                pts = [(x, yy_)]
                while yy_ < box[3]:
                    x += R.uniform(-22, 34)
                    yy_ += R.uniform(10, 26)
                    pts.append((x, yy_))
                d.line(pts, fill=(30, 30, 32), width=8, joint="curve")
            elif pic == "drop":
                d.ellipse((cx - 50, cy - 20, cx + 50, cy + 80), fill=fg)
                d.polygon(((cx, cy - 90), (cx - 46, cy + 10), (cx + 46, cy + 10)), fill=fg)
        cell("poster%d" % i, im, i=20 + i, fade=0.25 + 0.3 * R.random(), tear=[0.0, 0.0, 0.10, 0.22, 0.0, 0.30, 0.12][i % 7])
    # ---- notices
    notes = [(("TO LET",), "SHOP AND STORE   HARKNESS & LOWE   01632 960 142", (244, 242, 234), (22, 60, 120)), (("CLOSED", "UNTIL FURTHER NOTICE"), "", (250, 250, 246), (24, 24, 26)),
             (("CLOSED", "THANK YOU FOR", "THIRTY-ONE YEARS"), "", (246, 240, 224), (60, 30, 30)), (("ALL ENQUIRIES", "NEXT DOOR"), "", (240, 236, 120), (24, 24, 26)),
             (("FOR SALE",), "FORMER BANK   BRIDGE LETTINGS   01632 960 187", (196, 30, 34), (250, 248, 240)), (("NO CASH", "KEPT HERE", "OVERNIGHT"), "", (250, 250, 248), (180, 24, 26))]
    for i, (lines, foot, bg, fg) in enumerate(notes):
        im, d = board(640, 448, bg)
        if i in (0, 4):
            d.rectangle((12, 12, 627, 435), outline=fg, width=8)
        hh = [0, 170, 120, 84][len(lines)] if len(lines) < 4 else 60
        y = 224 - (len(lines) * (hh + 24) - 24 + (40 if foot else 0)) // 2
        for l in lines:
            m = fit(l, "Archivo Black:Regular" if i in (0, 4) else ("Comic Relief:Bold" if i in (1, 3) else "Bitter:Bold"), hh, 560, 0.02)
            put(im, m, 320 - m.size[0] // 2, y + (hh - m.size[1]) // 2, fg)
            y += hh + 24
        if foot:
            m = fit(foot, "Montserrat:SemiBold", 28, 560, 0.08)
            put(im, m, 320 - m.size[0] // 2, 380, fg)
        cell("notice%d" % i, im, i=50 + i, fade=0.25)
    # ---- tags: a wide, quick, wobbling line with drips and overspray; they say nothing
    for i in range(8):
        R = random.Random(1300 + i)
        w, h = 1024, 512
        a = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(a)
        soft = Image.new("L", (w, h), 0)
        ds = ImageDraw.Draw(soft)
        col = [(18, 18, 20), (196, 200, 206), (24, 60, 150), (170, 26, 30), (18, 18, 20), (24, 110, 70), (226, 226, 222), (90, 36, 110)][i]
        x, y = 90.0, 270.0
        pts = []
        k = R.randint(5, 8)
        for q in range(k):                                  # letters as loops and strokes that run into each other
            lw, lh = R.uniform(80, 140), R.uniform(130, 220)
            t0 = R.uniform(0, 6.28)
            kind = R.randint(0, 3)
            for s in range(26):
                t = s / 25.0
                if kind == 0:
                    px, py = x + lw * t + 26 * math.sin(t * 6.28 + t0), y - lh * math.sin(t * math.pi) * (0.8 + 0.2 * math.cos(t * 9))
                elif kind == 1:
                    px, py = x + lw * (t + 0.35 * math.sin(t * 6.28)), y - lh * 0.5 * (1 - math.cos(t * 6.28))
                elif kind == 2:
                    px, py = x + lw * t, y - lh * abs(((t * 2.0) % 1.0) - 0.5) * 2 + lh * 0.3
                else:
                    px, py = x + lw * t * (1 + 0.3 * math.sin(t * 12)), y + lh * 0.25 * math.sin(t * 6.28 * 1.5 + t0)
                pts.append((px, py))
            x += lw * R.uniform(0.75, 1.0)
        sx = (w - 160) / max(1.0, max(p[0] for p in pts) - 90)
        pts = [(90 + (p[0] - 90) * min(1.3, sx), p[1]) for p in pts]
        wd = R.choice((16, 20, 26))
        d.line(pts, fill=255, width=wd, joint="curve")
        for p in pts[::1]:
            d.ellipse((p[0] - wd / 2, p[1] - wd / 2, p[0] + wd / 2, p[1] + wd / 2), fill=255)
        if R.random() < 0.7:                                # underline or halo stroke
            y0 = 330 + R.uniform(0, 50)
            d.line([(100 + q * (w - 260) / 10.0, y0 + 22 * math.sin(q * 0.8 + i)) for q in range(11)], fill=255, width=wd, joint="curve")
        ds.line(pts, fill=120, width=wd + 26, joint="curve")
        soft = soft.filter(ImageFilter.GaussianBlur(16))
        for _ in range(9):
            p = R.choice(pts)
            ln = R.uniform(30, 170)
            d.line((p[0], p[1], p[0] + R.uniform(-2, 2), min(h - 4, p[1] + ln)), fill=235, width=R.choice((4, 5, 7)))
            d.ellipse((p[0] - 5, min(h - 12, p[1] + ln) - 5, p[0] + 5, min(h - 12, p[1] + ln) + 6), fill=235)
        al = ImageChops.lighter(a.filter(ImageFilter.GaussianBlur(1.2)), soft)
        cell("tag%d" % i, Image.new("RGB", (w, h), col), alpha=al, i=70 + i, fade=0.12)
    # ---- British street papers and boards; every firm, number and council is invented (01632 is the exchange kept for drama)
    im, d = board(384, 512, (18, 30, 52))
    d.ellipse((236, 60, 316, 140), fill=(226, 214, 170))
    d.rectangle((0, 300, 384, 420), fill=(30, 58, 74))
    for y in range(312, 416, 16):
        d.line([(x, y + 4 * math.sin(x / 19.0 + y)) for x in range(0, 385, 8)], fill=(86, 118, 128), width=3)
    d.polygon(((44, 288), (330, 288), (296, 344), (76, 344)), fill=(70, 34, 22))
    d.rectangle((60, 274, 316, 290), fill=(120, 66, 34))
    d.line((188, 274, 236, 96), fill=(196, 168, 110), width=9)
    d.ellipse((160, 150, 200, 190), fill=(206, 160, 120))
    d.polygon(((150, 280), (210, 280), (204, 188), (156, 188)), fill=(28, 26, 30))
    d.rectangle((156, 140, 204, 156), fill=(24, 24, 26))
    for q, t in enumerate(("THE", "LIGHTERMAN")):
        m = fit(t, "TeX Gyre Bonum:Bold", 26 if q == 0 else 44, 330, 0.04)
        put(im, m, 192 - m.size[0] // 2, 12 if q == 0 else 440, (226, 190, 104))
    d.rectangle((5, 5, 378, 506), outline=(200, 160, 80), width=7)
    cell("pubsign", im, i=80, fade=0.22)
    for q, (top, mid, firm, tel, bg, fg) in enumerate((("FOR SALE", "", "HARKNESS & LOWE", "01632 960 142", (246, 244, 238), (150, 24, 34)), ("TO LET", "", "BRIDGE LETTINGS", "01632 960 187", (250, 214, 40), (24, 40, 92)),
                                                       ("SOLD", "SUBJECT TO CONTRACT", "HARKNESS & LOWE", "01632 960 142", (150, 24, 34), (246, 244, 238)))):
        im, d = board(288, 384, bg)
        m = text_im(top, "Archivo Black:Regular", 92, 0.0)
        m = m.resize((262, m.size[1]), Image.LANCZOS)
        put(im, m, 13, 40, fg)
        if mid:
            m = fit(mid, "Montserrat:Bold", 16, 250, 0.03)
            put(im, m, 144 - m.size[0] // 2, 160, fg)
        d.rectangle((0, 206, 288, 210), fill=fg)
        for k, w_ in enumerate(firm.split(" & ") if " & " in firm else firm.split(" ")):
            m = fit(("& " if k and " & " in firm else "") + w_, "TeX Gyre Bonum:Bold", 34, 250, 0.02)
            put(im, m, 144 - m.size[0] // 2, 228 + 48 * k, fg)
        m = fit(tel, "Montserrat:Bold", 24, 250, 0.03)
        put(im, m, 144 - m.size[0] // 2, 340, fg)
        cell("agent%d" % q, im, i=81 + q, fade=0.25)
    for q, (head, lines, col) in enumerate((("DANGEROUS STRUCTURE", ("KEEP OUT", "BY ORDER OF THE", "BOROUGH SURVEYOR"), (170, 24, 26)), ("PUBLIC NOTICE", ("ROAD CLOSED TO", "ALL TRAFFIC UNTIL", "FURTHER NOTICE"), (24, 50, 110)))):
        im, d = board(256, 362, (248, 248, 242))
        d.rectangle((0, 0, 256, 48), fill=col)
        m = fit("GRAYBRIDGE BOROUGH COUNCIL", "Montserrat:Bold", 13, 236, 0.02)
        put(im, m, 128 - m.size[0] // 2, 18, (250, 250, 246))
        y = 66
        for w_ in head.split(" "):
            m = fit(w_, "Archivo Black:Regular", 30, 232, 0.0)
            put(im, m, 128 - m.size[0] // 2, y, col)
            y += 40
        for w_ in lines:
            m = fit(w_, "Montserrat:Bold", 19, 226, 0.02)
            put(im, m, 128 - m.size[0] // 2, y + 8, (24, 24, 28))
            y += 29
        for k in range(7):
            d.line((22, y + 24 + k * 12, 234 - (k * 37) % 60, y + 24 + k * 12), fill=(110, 110, 116), width=3)
        cell("council%d" % q, im, i=85 + q, fade=0.15)
    for q, ws in enumerate((("HOLE:", "MORE HOMES", "CLEARED"), ("LOW BANK:", "WHO KNEW?"))):
        im, d = board(288, 256, (244, 240, 226))
        m = fit("GRAYBRIDGE ECHO", "TeX Gyre Bonum:Bold", 20, 262, 0.02)
        put(im, m, 144 - m.size[0] // 2, 12, (150, 24, 26))
        d.line((10, 42, 278, 42), fill=(30, 30, 32), width=3)
        for k, w_ in enumerate(ws):
            m = text_im(w_, "Anton:Regular", 52 if len(ws) == 3 else 74, 0.02)
            m = m.resize((min(262, m.size[0]), m.size[1]), Image.LANCZOS)
            put(im, m, 144 - m.size[0] // 2, 54 + k * (66 if len(ws) == 3 else 96), (22, 22, 24))
        cell("headline%d" % q, im, i=88 + q, fade=0.2)
    for q, (a_, b_, bg, fg) in enumerate((("\u00a31.50", "EACH", (246, 220, 50), (180, 24, 24)), ("2 FOR", "\u00a33", (220, 34, 34), (250, 244, 80)), ("HALF", "PRICE", (250, 250, 246), (190, 26, 30)),
                                          ("75p", "A LB", (246, 220, 50), (24, 24, 26)), ("\u00a35", "ANY ITEM", (250, 150, 40), (24, 24, 26)), ("TEA", "90p", (250, 250, 246), (24, 60, 40)))):
        im, d = board(128, 128, bg)
        for k, w_ in enumerate((a_, b_)):
            m = fit(w_, "Archivo Black:Regular", 40, 112, 0.0)
            put(im, m, 64 - m.size[0] // 2, 14 + 56 * k, fg)
        al = Image.new("L", (128, 128), 0)
        ImageDraw.Draw(al).ellipse((1, 1, 126, 126), fill=255) if q in (1, 4) else ImageDraw.Draw(al).rectangle((0, 0, 128, 128), fill=255)
        cell("price%d" % q, im, alpha=al, i=91 + q, fade=0.15)
    im, d = board(256, 148, (16, 90, 170))
    d.ellipse((8, 34, 88, 114), fill=(250, 210, 50))
    m = fit("6", "Archivo Black:Regular", 48, 60, 0.0)
    put(im, m, 48 - m.size[0] // 2, 50, (16, 60, 130))
    for k, w_ in enumerate(("LUCKY SIX", "PLAY HERE")):
        m = fit(w_, "Montserrat:Black Italic", 30 if k == 0 else 20, 150, 0.0)
        put(im, m, 98, 42 + 46 * k, (250, 250, 246))
    cell("lucky", im, i=98, fade=0.2)
    im, d = board(256, 148, (238, 232, 208))
    m = fit("TELEPHONE", "TeX Gyre Heros:Bold", 44, 236, 0.04)
    put(im, m, 128 - m.size[0] // 2, 52, (24, 24, 26))
    cell("telephone", im, i=99, fade=0.1)
    im, d = board(256, 448, (24, 24, 26))
    m = fit("FRYING TODAY", "Anton:Regular", 34, 226, 0.03)
    put(im, m, 128 - m.size[0] // 2, 18, (250, 210, 60))
    for k, (w_, p_) in enumerate((("COD", "6.80"), ("HADDOCK", "7.10"), ("PLAICE", "7.40"), ("SAVELOY", "2.10"), ("PIE", "2.90"), ("CHIPS", "2.40"), ("MUSHY PEAS", "1.10"), ("CURRY SAUCE", "1.20"), ("SCRAPS", "FREE"))):
        m = fit(w_, "Montserrat:Bold", 18, 138, 0.0)
        put(im, m, 16, 80 + 39 * k, (244, 240, 226))
        m = fit(("\u00a3" if p_ != "FREE" else "") + p_, "Montserrat:Bold", 20, 80, 0.02)
        put(im, m, 240 - m.size[0], 80 + 39 * k, (250, 210, 60))
    cell("chipboard", im, i=100, fade=0.12)
    # ---- two painted wall signs from long ago, nearly gone
    for i, (nm, l1, l2, l3) in enumerate((("ghost_a", "HOLLIS\u2019S", "PURE TEA", "SOLD HERE"), ("ghost_b", "PELL & CO", "COAL  COKE  SALT", "WHARF STREET"))):
        w, h = 1024, 512
        a = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(a)
        d.rectangle((10, 10, w - 11, h - 11), fill=80)
        d.rectangle((24, 24, w - 25, h - 25), outline=235, width=8)
        for l, y, hh, ft in ((l1, 60, 110, "TeX Gyre Termes:Bold"), (l2, 220, 120, "Archivo Black:Regular"), (l3, 396, 56, "TeX Gyre Heros Cn:Bold")):
            m = fit(l, ft, hh, w - 130, 0.08)
            a.paste(255, (w // 2 - m.size[0] // 2, y), m)
        arr = np.asarray(a).astype(np.float32) / 255.0
        m1, m4 = window(n1, w, h, 90 + i), window(n4, w, h, 93 + i)
        arr = arr * (0.20 + 0.75 * st(0.30, 0.75, m1)) * (1 - 0.85 * st(0.50, 0.60, m4))
        cell(nm, Image.new("RGB", (w, h), (206, 196, 172)), alpha=Image.fromarray((np.clip(arr, 0, 1) * 215).astype(np.uint8)), i=90 + i, fade=0.0)
    # ---- figures for the doors: brass and painted white
    for i in range(10):
        for pre, col, ft in (("d", (206, 164, 82), "TeX Gyre Bonum:Demi"), ("w", (240, 238, 230), "Montserrat:Bold")):
            a = Image.new("L", (128, 160), 0)
            m = text_im(str(i), ft, 124)
            m = m.resize((min(108, m.size[0]), min(140, m.size[1])), Image.LANCZOS) if m.size[0] > 108 or m.size[1] > 140 else m
            a.paste(255, (64 - m.size[0] // 2, 80 - m.size[1] // 2), m)
            cell("%s%d" % (pre, i), Image.new("RGB", (128, 160), col), alpha=a, i=100 + i, fade=0.05)
    # ---- small plates
    small = {"alarm0": ("SENTINEL", (24, 60, 140), (250, 250, 250)), "alarm1": ("WARDEN", (244, 210, 40), (20, 20, 20)), "cctv": ("CAMERAS IN USE", (246, 214, 40), (20, 20, 20)),
             "open": ("OPEN", (180, 26, 30), (250, 250, 246)), "closed": ("CLOSED", (40, 60, 120), (250, 250, 246)), "push": ("PUSH", (24, 24, 26), (230, 230, 226)),
             "nomail": ("NO JUNK MAIL", (246, 246, 242), (30, 30, 34)), "beware": ("BEWARE OF THE DOG", (246, 246, 242), (190, 30, 30))}
    for i, (nm, (t, bg, fg)) in enumerate(small.items()):
        im, d = board(192, 160, bg)
        d.rectangle((6, 6, 185, 153), outline=fg, width=4)
        ws = t.split(" ") if len(t) > 8 else [t]
        hh = min(44, 110 // len(ws))
        y = 80 - (len(ws) * (hh + 8) - 8) // 2
        for wd in ws:
            m = fit(wd, "Archivo Black:Regular", hh, 162, 0.0)
            put(im, m, 96 - m.size[0] // 2, y + (hh - m.size[1]) // 2, fg)
            y += hh + 8
        cell(nm, im, i=120 + i, fade=0.2)
    for i in range(8):                                      # cards and small papers for a shop window's corner
        R = random.Random(1700 + i)
        bg = R.choice(((246, 244, 236), (244, 230, 150), (200, 226, 200), (240, 200, 206), (206, 220, 240)))
        im, d = board(256, 256, bg)
        t = ("FOR SALE", "CLEANER", "PIANO", "KITTENS", "BABYSITTER", "COT", "BIKE", "GUITAR")[i]
        m = fit(t, "Comic Relief:Bold", 34, 220, 0.0)
        put(im, m, 128 - m.size[0] // 2, 24, (30, 34, 90))
        for q in range(6):
            y = 90 + q * 25
            pts = [(20 + s * 8, y + 4 * math.sin(s * R.uniform(0.9, 1.6) + q)) for s in range(int(R.uniform(14, 27)))]
            d.line(pts, fill=(50, 50, 80), width=3)
        cell("card%d" % i, im, i=130 + i, fade=0.35)
    im, d = board(192, 288, (244, 238, 220))
    m = fit("MENU", "TeX Gyre Bonum:Demi", 26, 160, 0.1)
    put(im, m, 96 - m.size[0] // 2, 14, (40, 30, 26))
    for q in range(16):
        y = 58 + q * 14
        d.line((18, y, 18 + 60 + (q * 37) % 50, y), fill=(70, 60, 54), width=3)
        d.line((152, y, 172, y), fill=(70, 60, 54), width=3)
    cell("menu", im, i=140, fade=0.3)
    im, d = board(192, 288, (30, 30, 32))
    m = fit("OPEN", "Montserrat:Bold", 24, 160, 0.1)
    put(im, m, 96 - m.size[0] // 2, 16, (240, 238, 230))
    times = {"WED": "9.00 - 1.00", "SAT": "9.00 - 4.00", "SUN": "CLOSED"}            # early closing on Wednesdays
    for q, day in enumerate(("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")):
        m = fit(day, "Montserrat:SemiBold", 15, 70, 0.04)
        put(im, m, 18, 62 + q * 30, (240, 238, 230))
        m = fit(times.get(day, "9.00 - 5.30"), "Montserrat:SemiBold", 15, 100, 0.02)
        put(im, m, 174 - m.size[0], 62 + q * 30, (240, 238, 230))
    cell("hours", im, i=141, fade=0.2)
    im, d = board(432, 468, (244, 243, 236))              # drawn three times as large
    d.rectangle((6, 6, 425, 461), outline=(30, 30, 34), width=6)
    d.rectangle((6, 6, 425, 92), fill=(150, 22, 20))
    m = fit("COLLECTIONS", "Montserrat:Bold", 50, 380, 0.04)
    put(im, m, 216 - m.size[0] // 2, 50 - m.size[1] // 2, (250, 248, 240))
    for q, (a_, b_) in enumerate((("MON \u2013 FRI", "5.30 pm"), ("SATURDAY", "12.00 noon"), ("SUNDAY", "none"))):
        m = fit(a_, "Montserrat:SemiBold", 34, 168, 0.0)
        put(im, m, 26, 130 + 74 * q, (24, 24, 28))
        m = fit(b_, "Montserrat:Bold", 36, 186, 0.0)
        put(im, m, 408 - m.size[0], 128 + 74 * q, (24, 24, 28))
    for q, a_ in enumerate(("LOW BANK  LB 14", "A LATER COLLECTION IS MADE", "AT WHARF STREET, 6.45 pm")):
        m = fit(a_, "Montserrat:SemiBold", 26, 380, 0.0)
        put(im, m, 216 - m.size[0] // 2, 356 + 34 * q, (60, 60, 66))
    cell("collections", im, i=149, fade=0.10)
    im, d = board(432, 288, (244, 242, 236))
    d.rectangle((8, 8, 423, 279), outline=(186, 28, 28), width=10)
    for q, (t, hh, fg) in enumerate((("KEEP OUT", 74, (186, 28, 28)), ("EMPTY HOUSE", 40, (30, 30, 32)), ("NOTHING OF VALUE INSIDE", 22, (30, 30, 32)))):
        m = fit(t, "Archivo Black:Regular", hh, 370, 0.02)
        put(im, m, 216 - m.size[0] // 2, (40, 146, 218)[q], fg)
    cell("secured", im, i=147, fade=0.3)
    for i, (t, bg, fg) in enumerate((("LOW BANK DENTAL PRACTICE", (196, 160, 84), (30, 24, 16)), ("FLATS 1 - 4", (180, 182, 184), (24, 24, 26)),
                                     ("M. LINDQVIST SURVEYOR", (196, 160, 84), (30, 24, 16)), ("MISS GREAVES PIANO & SINGING", (32, 34, 40), (214, 206, 186)))):
        im, d = board(384, 144, bg)
        cut = {24: 8, 21: 12, 28: 12}.get(len(t), 0)
        ws = [t] if not cut else [t[:cut].strip(), t[cut:].strip()]
        hh = 40
        y = 72 - (len(ws) * (hh + 12) - 12) // 2
        for wd in ws:
            m = fit(wd, "TeX Gyre Termes:Bold", hh, 330, 0.06)
            put(im, m, 192 - m.size[0] // 2, y, fg)
            y += hh + 12
        cell("plate%d" % i, im, i=142 + i, fade=0.15)
    for nm, w, n in (("bell", 128, 1), ("bell4", 192, 4)):
        im, d = board(w, 288, (176, 178, 180) if n > 1 else (28, 28, 30))
        for q in range(n):
            y = 144 if n == 1 else 44 + q * 66
            d.ellipse((w - 58, y - 20, w - 18, y + 20), fill=(236, 234, 226) if n == 1 else (60, 60, 64), outline=(20, 20, 20), width=3)
            if n > 1:
                d.rectangle((16, y - 14, w - 72, y + 14), fill=(244, 240, 220))
        cell(nm, im, i=146, fade=0.1)
    for i, (nm, col, seed) in enumerate((("run_rust", (112, 52, 22), 51), ("run_pale", (206, 204, 192), 52), ("run_moss", (44, 58, 26), 53))):
        w, h = 256, 384
        a = spec(512, 1.5, ax=1.0, ay=26.0, seed=seed, lo=3)[:h, :w] * 0.75 + spec(512, 1.6, seed=seed + 10, lo=6)[:h, :w] * 0.25
        yy, xx = np.linspace(0, 1, h)[:, None], np.linspace(-1, 1, w)[None, :]
        keep = st(0.40, 0.72, a + 0.18 * (1 - yy) - 0.10) * np.clip(1.15 - yy * 1.1, 0, 1) ** 1.1 * np.clip(1.0 - np.abs(xx) ** 2.5, 0, 1) * st(0.0, 0.02, yy)
        cell(nm, Image.new("RGB", (w, h), col), alpha=Image.fromarray((np.clip(keep, 0, 1) * 225).astype(np.uint8)), i=150 + i, fade=0.0)
    # bleed the colours out under the transparent parts, so mip maps do not fringe
    arr = np.asarray(atlas).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3:] / 255.0
    pre = Image.fromarray(np.clip(rgb * al, 0, 255).astype(np.uint8))
    am = Image.fromarray((al[..., 0] * 255).astype(np.uint8))
    acc, w = np.asarray(pre).astype(np.float32), np.asarray(am).astype(np.float32)[..., None] / 255.0
    for r in (4, 16, 48):
        bp = np.asarray(pre.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
        bw = np.asarray(am.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)[..., None] / 255.0
        hole = w < 0.02
        acc = np.where(hole, bp, acc)
        w = np.where(hole, bw, w)
    rgb = np.where(al > 0.02, rgb, acc / np.maximum(w, 1e-3))
    out = np.concatenate([np.clip(rgb, 0, 255), arr[..., 3:]], -1).astype(np.uint8)
    out[..., :3] = (out[..., :3] // 3) * 3                        # the last bits are noise that only makes the file big
    Image.fromarray(out, "RGBA").save(os.path.join(OUT, "T_Front_Prints.png"), compress_level=7)
    print("[fronts tex] T_Front_Prints", out.shape)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in ("brick", "grime", "signs", "prints")] or ["grime", "signs", "prints"]
    run(names)
