"""THE DROP - mission 1.8: SM_Cordon_Stall, Mr Okafor's folding table (Linux side). 1.20 x 0.60 m, origin on the ground under its middle, X towards the customer. Two sets of textures: Cloth is the
oilcloth, Stall everything that stands on it. The dairy is the one whose milk stands in the shop."""
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import td_cordon_hand as W
import td_cordon_lib as K
import td_cordon_metal as X
from td_cordon_board import sample
from td_cordon_lib import F, TAU, fbm, mix, rot, sm, spline

O = "SM_Cordon_Stall"
TOP, HX, HY, HANG = 742.0, 300.0, 600.0, 235.0
Z = TOP + 1.2


def cloth_at(u, v):
    """Where a place of the cloth lies: u towards the customer, v along the table, millimetres from its middle."""
    du, dv = np.clip(np.abs(u) - HX, 0, None), np.clip(np.abs(v) - HY, 0, None)
    su, sv = np.sign(u), np.sign(v)
    rho = np.hypot(du, dv)
    ph = np.arctan2(dv, np.maximum(du, 1e-9))
    P0 = np.stack([u, v, 0 * u], -1)
    wave = np.where(du >= dv, v, u)
    f = fbm(np.stack([wave, np.where(du >= dv, 0, 700.0) + 0 * u, 0 * u], -1).reshape(-1, 3), 150, 3, 3).reshape(u.shape)
    out = rho * (0.46 * np.sin(2 * ph) ** 1.4 * ((du > 0) & (dv > 0))) + 5 + (0.10 + 0.32 * f) * rho * (1 - np.sin(2 * ph)) * sm(0, 90, rho)
    r = 7.0
    bend = np.clip(rho / r, 0, math.pi / 2)
    x = np.minimum(np.abs(u), HX) + (np.cos(ph) * (r * np.sin(bend) * 0 + np.where(rho > 0, np.minimum(rho, r) * 0.64 + np.maximum(out - 5, 0), 0)))
    y = np.minimum(np.abs(v), HY) + (np.sin(ph) * np.where(rho > 0, np.minimum(rho, r) * 0.64 + np.maximum(out - 5, 0), 0))
    s = np.clip(np.maximum(out - 5, 0) / np.maximum(rho, 1), 0, 0.92)
    z = TOP - np.where(rho < r, r * (1 - np.cos(bend)) * 0.8, r * 0.8 + (rho - r) * np.sqrt(1 - s ** 2))
    flat = (rho == 0)
    # it was folded in a cupboard: creases in a cross, and it does not lie quite flat
    crease = 1.5 * np.exp(-((v - 10) / 7) ** 2) + 1.2 * np.exp(-((u + 14) / 7) ** 2) + 1.2 * np.exp(-((np.abs(v) - 330) / 7) ** 2)
    z = z + flat * (crease + 0.8 * fbm(P0.reshape(-1, 3), 120, 5, 3).reshape(u.shape))
    return np.stack([su * x, sv * y, z], -1)


def put(P, at, turn=0.0):
    return np.asarray(P, float) @ rot((0, 0, 1), turn).T + np.asarray(at, float)


# ------------------------------------------------------------------ the printed and written things, as pictures (h, w, 3), 0 to 1 as in a paint program
def lib(spec, px):
    import subprocess
    fam, _, sty = spec.partition(":")
    return ImageFont.truetype(subprocess.run(["fc-match", "-f", "%{file}", fam + (":style=" + sty if sty else "")], capture_output=True, text=True).stdout, int(px))


def words(d, x, y, t, spec, px, fill, w=None):
    f = lib(spec, px)
    if w and f.getlength(t) > w:
        f = lib(spec, px * w / f.getlength(t))
    d.text((x, y), t, font=f, fill=fill, anchor="mm")


def paper(w, h, col, seed, dirt=0.10):
    im = np.ones((h, w, 3), F) * np.array(col, F)
    im *= (1 - dirt * 0.6 + dirt * 1.2 * W.clouds(h, w, w / 5, seed))[..., None]
    im *= (0.985 + 0.03 * W.clouds(h, w, 3, seed + 1, 2))[..., None]
    return im


def card():
    k = 4
    w, h = 300 * k, 205 * k
    im = paper(w, h, (0.80, 0.73, 0.60), 3, 0.16)                       # the back of a box of crisps
    a, b = np.zeros((h, w), F), np.zeros((h, w), F)
    x = W.write(a, "CLOSED", 22 * k, 73 * k, 47 * k, 6.6 * k, 5, track=0.92, a=0.97)
    del x
    W.script(a, "until further notice.", 26 * k, 112 * k, 21 * k, seed=7, bold=3, a=0.95)
    W.script(b, "Milk", 30 * k, 172 * k, 34 * k, seed=9, bold=5, a=0.97)
    W.write(b, "90p", 178 * k, 176 * k, 45 * k, 7.0 * k, 12, track=0.86, a=0.97)
    W.stroke(b, W.smooth([(176 * k, 187 * k), (225 * k, 184 * k), (288 * k, 188 * k)], 20), 4.4 * k, 0.95)
    W.ink(im, a, (0.055, 0.055, 0.07), 0.95)
    W.ink(im, b, (0.055, 0.10, 0.36), 0.95)
    return im


W.PEN["p"] = W.PEN["P"]


def book():
    """The two pages of a school exercise book: what things cost, and who has had what."""
    k = 5
    w, h = 326 * k, 208 * k
    im = paper(w, h, (0.915, 0.90, 0.835), 11, 0.07)
    for i in range(24):
        y = int((24 + i * 7.7) * k)
        cv2.line(im, (0, y), (w, y), (0.60, 0.70, 0.83), 1, cv2.LINE_AA)
    for x in (24, 163 + 24):
        cv2.line(im, (x * k, 0), (x * k, h), (0.84, 0.52, 0.52), 2, cv2.LINE_AA)
    a, b, r = (np.zeros((h, w), F) for _ in range(3))
    L = [("Milk", "90p"), ("Tea", "nothing"), ("Bread, white", "1.10"), ("Bread, brown", "1.15"), ("Eggs, half doz.", "1.60"), ("Matches", "35p"), ("Mints, quarter", "80p"), ("Batteries", "see me"), ("Candles, box", "2.20"), ("Peas", "1.60"), ("Fish fingers", "all gone"), ("Newspaper", "Friday's, free")]
    Rr = [("Fire brigade", "31 teas"), ("Hale", "sugar x 4"), ("Mrs Pike", "lamb - paid"), ("Joyce", "mints - no charge"), ("Lady from No 9", "milk 90p"), ("Police", "milk 90p"), ("Eli", "peas - owed"), ("Man with camera", "milk 1.50"), ("Fire brigade", "milk 90p"), ("Fire brigade", "milk 90p")]
    W.script(a, "PRICES", 40 * k, 17.5 * k, 8.2 * k, seed=1, bold=1)
    W.script(a, "Tuesday", (163 + 40) * k, 17.5 * k, 7.6 * k, seed=2, bold=1)
    for col, x0, x1 in ((L, 30, 112), (Rr, 193, 258)):
        for i, (n, p) in enumerate(col):
            y = (31.4 + i * 15.4 - 0.6) * k
            W.script(a, n, x0 * k, y, 6.6 * k, seed=20 + i, bold=1, a=0.85)
            W.script(a, p, x1 * k, y, 6.6 * k, seed=60 + i, bold=1, a=0.85)
    for x, i in ((112, 2), (112, 11)):
        y = (31.4 + i * 15.4 - 2.4) * k
        W.stroke(r, W.smooth([(28 * k, y), (80 * k, y - 3), (150 * k, y + 2)], 20), 1.6 * k, 0.8) if i == 2 else None
    W.stroke(b, W.smooth([(258 * k, 146 * k), (285 * k, 150 * k), (312 * k, 145 * k)], 20), 1.1 * k, 0.9)
    W.ink(im, a, (0.09, 0.13, 0.36), 0.92)
    W.ink(im, np.maximum(b, r), (0.60, 0.10, 0.10), 0.85)
    return im


def carton():
    """The four sides and the roof of a pint of milk, side by side: 4 x 70 mm wide, 185 mm high."""
    k = 5
    w, h = 280 * k, 190 * k
    im = Image.new("RGB", (w, h), (238, 241, 240))
    d = ImageDraw.Draw(im)
    for i in range(4):
        x = i * 70 * k
        c = x + 35 * k
        d.rectangle((x, 128 * k, x + 70 * k, 190 * k), fill=(22, 108, 66))
        d.polygon([(x, 128 * k), (x + 18 * k, 120 * k), (x + 40 * k, 126 * k), (x + 70 * k, 117 * k), (x + 70 * k, 136 * k), (x, 136 * k)], fill=(22, 108, 66))
        d.rectangle((x, 0, x + 70 * k, 30 * k), fill=(22, 108, 66))
        if i % 2 == 0:
            words(d, c, 62 * k, "LOW BANK", "Fira Sans:Black", 12 * k, (20, 56, 116), 60 * k)
            words(d, c, 82 * k, "Dairy", "TeX Gyre Chorus", 24 * k, (20, 56, 116))
            words(d, c, 148 * k, "SEMI-SKIMMED", "Fira Sans:Black", 8.2 * k, (246, 248, 246), 60 * k)
            words(d, c, 161 * k, "Fresh pasteurised milk", "Fira Sans:Medium", 5 * k, (226, 240, 230))
            words(d, c, 177 * k, "1 pint   568 ml", "Fira Sans:Bold", 6.4 * k, (246, 248, 246))
            words(d, c, 15 * k, "LOW BANK", "Fira Sans:Black", 8 * k, (240, 244, 240))
        else:
            for j, t in enumerate(("Keep below 5 C. Once opened,", "drink within three days.", "", "Energy per 100 ml  201 kJ", "Fat 1.8 g   Sugars 4.7 g", "Protein 3.5 g   Salt 0.1 g", "", "Low Bank Dairy, Hollin Road")):
                words(d, c, (52 + j * 7) * k, t, "Fira Sans:Medium", 4.1 * k, (30, 50, 80), 62 * k)
            q = np.random.default_rng(3)
            bx = x + 17 * k
            d.rectangle((bx - 2 * k, 146 * k, bx + 38 * k, 170 * k), fill=(246, 247, 245))
            while bx < x + 51 * k:
                g = int(q.integers(1, 5) * k * 0.33)
                d.rectangle((bx, 148 * k, bx + g, 166 * k), fill=(20, 20, 24))
                bx += g + int(q.integers(1, 5) * k * 0.33)
            words(d, c, 14 * k, "USE BY  16", "Fira Sans:Bold", 6 * k, (240, 244, 240))
    return np.asarray(im, F) / 255


PRINTS = {"card": (card, (300, 205)), "page": (book, (326, 208)), "carton": (carton, (280, 190))}


# ------------------------------------------------------------------ things
def build_cloth():
    m = K.Mesh()
    a, b = HX + HANG, HY + HANG

    def line(h, full):
        inner = np.linspace(-h + 6, h - 6, int(2 * h / 46))
        edge = np.array([0, 2, 4.5, 8, 12, 20])
        out = np.linspace(38, full - h, 9)
        r = np.concatenate([h + edge, h + out])
        return np.concatenate([-r[::-1], inner, r])
    u, v = np.meshgrid(line(HX, a), line(HY, b), indexing="ij")
    P = cloth_at(u, v)
    m.grid("cloth", P, np.stack([v, -u], -1), np.stack([u, v, 0 * u], -1), obj=O, keep=True, smooth=80)
    n = np.zeros_like(P)
    n[..., 2] = -0.8
    rho = np.maximum(np.abs(u) - HX, np.abs(v) - HY)
    ed = rho > -40
    i0 = np.where(ed.any(1))[0]
    del i0
    m.grid("clothb", P + n - np.stack([np.sign(u) * (np.abs(u) > HX), np.sign(v) * (np.abs(v) > HY), 0 * u], -1) * 0.8, np.stack([v, -u], -1) , np.stack([u, v, 0 * u], -1), flip=True, obj=O, dens=0.22, smooth=80)
    return m


def build():
    m = K.Mesh(900)
    o = dict(obj=O)
    m.box("ply", (0, 0, TOP - 16), (2 * HX - 6, 2 * HY - 6, 26), 3, dens=0.25, skip=("z",), **o)
    # two folding frames of tube
    for s in (-1, 1):
        y = s * 470
        q = [(-252, y, TOP - 34), (-252, y, 40), (-252, y, 6)], [(252, y, TOP - 34), (252, y, 40), (252, y, 6)]
        for p in q:
            m.tube("tube", np.array(p, float), 12.5, 12, dens=0.45, up=(1, 0, 0.1), **o)
            m.lathe("rubber", [(0, 0), (16, 0), (17, 3), (15.5, 34), (13, 36)], 14, at=(p[0][0], p[0][1], 0), cuts=[1], dens=0.6, **o)
        for z in (TOP - 46, 210):
            m.tube("tube", np.array([(-252, y, z), (0, y, z), (252, y, z)], float), 10.5, 10, dens=0.45, **o)
        m.box("strut", ((0), y - s * 120, TOP - 120), (20, 300, 4), 1, rot((1, 0, 0), -s * 32), dens=0.4, **o)
    cash(m, (-120, -395, Z), -14)
    exercise_book(m, (20, -100, Z), 88)
    for x, y, t in ((-150, 95, 4), (-140, 178, -13), (-62, 140, 20), (-72, 222, 2)):
        milk(m, (x, y, Z), t)
    flask(m, (-150, 330, Z))
    cups(m, (-60, 428, Z))
    sweets(m, (165, 330, Z))
    # the card stands bent in two, and leans a little
    tent(m, (205, 78, Z), -7)
    # coins beside the box, a biro on the book, two clips against the wind
    g = np.random.default_rng(3)
    for i, (x, y, r, c) in enumerate(((20, -350, 11.5, 0), (34, -328, 10, 1), (8, -322, 12.8, 0), (22, -345, 9, 1), (48, -352, 11, 0), (30, -372, 10, 1))):
        m.lathe("coin%d" % c, [(0, 0), (r, 0), (r + 0.1, 0.3), (r + 0.1, 1.5), (r, 1.8), (0, 1.8)], 20, rot((1, 0, 0), g.uniform(-2, 2)), (x, y, Z + (2.2 if i == 3 else 0.2)), cuts=[2, 4], dens=2.0, **o)
    M = rot((0, 0, 1), 62) @ rot((0, 1, 0), 90)
    m.lathe("biro", [(0, -70), (3.4, -70), (3.6, -68), (3.6, 44), (3.2, 46), (1.0, 60), (0.6, 63), (0, 63.4)], 10, M, (62, -40, Z + 12.4), cuts=[2], dens=1.8, **o)
    m.box("birocap", (62 - 26 * math.cos(math.radians(62)) - 6, -40 - 48, Z + 16.4), (3, 34, 1.6), 0.6, rot((0, 0, 1), 62 - 90), dens=1.8, **o)
    for y in (-430, 420):
        m.box("clip", (HX + 9, y, TOP - 4), (3, 26, 52), 1.2, dens=1.0, **o)
        m.box("clip", (HX - 12, y, TOP + 4.6), (44, 26, 2.4), 1.1, dens=1.0, **o)
    return m


def cash(m, at, turn):
    R = rot((0, 0, 1), turn)
    k = dict(obj=O, dens=1.0)
    m.box("tin", (0, 0, 0), (182, 252, 62), 5, R, 2, at=np.array(at) + [0, 0, 32], **k)
    m.box("tin", (0, 0, 0), (186, 256, 26), 5, R, 2, at=np.array(at) + [0, 0, 75], **k)
    m.lathe("chrome", [(9.5, 0), (9.5, 1.6), (8, 2.4), (0, 2.4)], 18, R @ rot((0, 1, 0), 90), np.array(at) + R @ [91.5, 0, 46], cuts=[2], **k)
    h = np.array([(0, -42, 88), (0, -42, 96), (0, -30, 101), (0, 0, 102), (0, 30, 101), (0, 42, 96), (0, 42, 88)], float)
    m.tube("chrome", spline(h, 22) @ R.T + at, 2.6, 8, **k)
    c = np.array(at) + R @ [97, 0, 46]
    m.box("chrome", (0, 0, 0), (12, 2, 6), 0.6, R, at=c, obj=O, dens=1.6)
    m.lathe("chrome", [(4.5, -1), (9, -1), (9, 1), (4.5, 1)], 16, R @ rot((0, 1, 0.3), 90), c + R @ [15, 0, 0], obj=O, dens=1.6)


def exercise_book(m, at, turn):
    """Open in the middle, its leaves standing up a little on both sides of the fold."""
    u = np.concatenate([np.linspace(-163, -8, 14), [-5, -2, 0, 2, 5], np.linspace(8, 163, 14)])
    v = np.linspace(-104, 104, 10)
    U, V = np.meshgrid(u, v, indexing="ij")
    a = np.abs(U)
    h = 9.5 * np.exp(-((a - 34) / 46) ** 2) * sm(0, 20, a) + 3.2 + 2.4 * np.where(U > 0, sm(90, 165, a) * (V + 104) / 208, 0.3)
    P = np.stack([U, V, h], -1)
    R = rot((0, 0, 1), turn)
    m.grid("page", P @ R.T + at, np.stack([U, V], -1), np.stack([U, V, 0 * U], -1), obj=O, dens=2.0, keep=False, smooth=70)
    n = len(u)
    for e, fl in ((0, True), (-1, False)):                      # the cut edges of the leaves
        p = P[:, e]
        G = np.stack([p, np.stack([p[:, 0] * 1.006, p[:, 1], 0 * p[:, 2] + 0.9], 1)], 1)
        m.grid("leaves", G @ R.T + at, np.stack([np.repeat(u[:, None], 2, 1), np.array([[0, 8.0]]).repeat(n, 0)], -1), flip=not fl, obj=O, dens=1.0)
    for e, fl in ((0, False), (-1, True)):
        p = P[e]
        G = np.stack([p, np.stack([p[:, 0] * 1.01, p[:, 1], 0 * p[:, 2] + 0.9], 1)], 1)
        m.grid("leaves", G @ R.T + at, np.stack([np.repeat(v[:, None], 2, 1), np.array([[0, 8.0]]).repeat(len(v), 0)], -1), flip=not fl, obj=O, dens=1.0)
    m.box("cover", (0, 0, 0), (333, 213, 1.2), 0.4, R, at=np.array(at) + [0, 0, 0.7], obj=O, dens=0.6)


def milk(m, at, turn):
    """A pint in a gabled carton, its ridge pinched shut. L: along the four sides, and up."""
    s, h, g = 35.0, 128.0, 36.0
    R = rot((0, 0, 1), turn)
    rings = [(s - 1.5, s - 1.5, 0), (s, s, 1.5), (s, s, h * 0.5), (s, s, h - 1), (s - 0.6, s - 0.3, h + 0.6), (s - 1.0, 14.0, h + g * 0.66), (s - 0.5, 1.6, h + g * 0.98), (s - 0.5, 1.3, h + g + 17), (s - 0.5, 0.0, h + g + 17.2)]
    r = 2.0
    for i in range(4):
        rows, uv = [], []
        up = 0.0
        for j, (a, b, z) in enumerate(rings):
            if j:
                up += math.dist(rings[j - 1], rings[j])
            t = np.array([-1, -0.98, -0.5, 0, 0.5, 0.98, 1.0])
            n = np.array([1, 1, 1, 1, 1, 1, 1.0]) * 0
            e = np.array([r * 0.42, 0, 0, 0, 0, 0, r * 0.42])
            if i in (0, 2):                       # front and back carry the slope of the roof
                x, y = (b - e) * (1 if i == 0 else -1), t * a * (1 if i == 0 else -1)
            else:                                 # the sides fold in under it
                k = sm(h, h + g * 0.6, z)
                x, y = -t * b * (1 if i == 1 else -1), ((a - e) - k * 17 * (1 - np.abs(t)) * (z < h + g + 1)) * (1 if i == 1 else -1)
            rows.append(np.stack([x + n, y + n, z + n], 1))
            uv.append(np.stack([t * 35 + 35 + 70 * i, np.full(7, up)], 1))
        G, U = np.stack(rows, 1), np.stack(uv, 1)
        m.grid("carton", G @ R.T + at, U, np.concatenate([U, 0 * U[..., :1]], -1), obj=O, dens=1.55, smooth=35)


def flask(m, at):
    k = dict(obj=O, dens=1.0)
    m.lathe("alu", [(0, 0), (41, 0), (43, 4), (43, 12)], 32, at=at, cuts=[1], **k)
    m.lathe("tartan", [(43.4, 12), (43.6, 14), (43.6, 198), (43.4, 200)], 32, at=at, **k)
    m.lathe("alu", [(43, 200), (42, 206), (36, 219), (30, 224)], 32, at=at, **k)
    m.lathe("cream", [(29, 223), (30, 226), (30, 244), (27, 249), (0, 250)], 28, at=at, cuts=[3], **k)
    c = np.array(at) + [118, 26, 0]
    m.lathe("red", [(0, 0), (27, 0), (30, 2), (36.5, 56), (38.0, 59), (37.4, 60.5), (35.6, 59)], 30, at=c, cuts=[1], **k)
    m.lathe("redin", [(35.6, 59), (30.6, 8), (28, 5), (0, 5)], 30, at=c, cuts=[2], **k)
    m.lathe("tea", [(33.3, 37), (0, 37)], 28, at=c, **k)
    m.tube("red", spline(np.array([(36, 0, 50), (52, 0, 48), (55, 0, 30), (35, 0, 20)], float), 14) @ rot((0, 0, 1), 60).T + c, 3.8, 8, **k)


def cup(m, at, n=24, M=np.eye(3), full=False, dens=0.8):
    k = dict(obj=O, dens=dens)
    m.lathe("cup", [(0, 3), (27, 3), (27.5, 0), (28, 0), (38.4, 87), (40, 88.5), (40.3, 90), (39.4, 91.5), (38, 90.5)], n, M, at, cuts=[2, 4], **k)
    m.lathe("cupin", [(38, 90.5), (37.7, 87), (27.6, 5), (0, 5)], n, M, at, cuts=[2], **k)
    if full:
        m.lathe("tea", [(36.2, 74), (0, 74)], n, M, at, **k)


def cups(m, at):
    a = np.array(at, float)
    g = np.random.default_rng(6)
    for i in range(9):                                           # a stack stands on its rims, one inside the other
        t = rot((g.normal(), g.normal(), 0), 0.5 + 0.22 * i)
        flip = rot((1, 0, 0), 180)
        m.lathe("cup", [(38.4, 87), (40, 88.5), (40.3, 90), (39.4, 91.5), (38, 90.5)] if i else [(38, 90.5), (39.4, 91.5), (40.3, 90)], 24, flip @ t, a + [i * 0.5, i * 0.3, 91.5 + i * 11.5], obj=O, dens=0.6)
        m.lathe("cup", [(27.5, 0), (28, 0), (38.4, 87) if i == 8 else (29.4, 12), ] if i < 8 else [(27.5, 0), (28, 0), (38.4, 87)], 24, flip @ t, a + [i * 0.5, i * 0.3, 91.5 + i * 11.5], obj=O, dens=0.6)
        if i == 8:
            m.lathe("cup", [(0, 3), (27, 3), (27.5, 0)], 24, flip @ t, a + [i * 0.5, i * 0.3, 91.5 + i * 11.5], obj=O, dens=0.6)
    m.lathe("cup", [(28, 0), (38.4, 87)], 24, rot((1, 0, 0), 180), a + [0, 0, 91.5], obj=O, dens=0.6)
    cup(m, (212, 470, Z), full=True)
    cup(m, (118, 512, Z), full=False)


def sweets(m, at):
    a = np.array(at, float)
    k = dict(obj=O, dens=1.0)
    m.lathe("bowl", [(0, 0), (34, 0), (36, 3), (62, 22), (82, 48), (86, 56), (85, 58), (82, 56)], 40, at=a, cuts=[1], **k)
    m.lathe("bowl", [(82, 56), (79, 48), (59, 24), (34, 6), (0, 5)], 40, at=a, cuts=[3], **k)
    g = np.random.default_rng(8)
    kinds = [("mint", 9.0, 5.4), ("humbug", 8.6, 6.0), ("wrap", 8.0, 6.4)]
    pos = []
    for i in range(1500):
        r, t = 66 * math.sqrt(g.random()), g.uniform(0, TAU)
        x, y = r * math.cos(t), r * math.sin(t)
        z = max(11, (r / 82) ** 2.2 * 48 + 14)
        for q in pos:
            d2 = (q[0] - x) ** 2 + (q[1] - y) ** 2
            if d2 < 15.5 ** 2:
                z = max(z, q[2] + math.sqrt(max(0, 13.0 ** 2 - d2 * 0.70)))
        if z < 66 - 0.0016 * r * r * 2.0 and len(pos) < 150:
            pos.append((x, y, z))
    for i, (x, y, z) in enumerate(pos):
        if z < 19:
            continue                                                # nobody sees the ones below
        n, r, h = kinds[int(g.choice(3, p=(0.5, 0.25, 0.25))) if math.hypot(x, y) < 48 else int(g.choice(2, p=(0.7, 0.3)))]
        M = rot((g.normal(), g.normal(), 0.01), g.uniform(5, 55)) @ rot((0, 0, 1), g.uniform(0, 360))
        c = a + [x, y, z]
        t = np.linspace(-math.pi / 2, math.pi / 2, 7)
        prof = [(max(r * math.cos(q) ** 0.62, 0) if abs(q) < 1.57 else 0, h * math.sin(q)) for q in t]
        m.lathe(n, prof, 11, M, c, dens=1.2, obj=O)
        if n == "wrap":                                             # the twisted ends of the paper
            for s in (-1, 1):
                q = np.linspace(-1, 1, 5)
                G = np.stack([np.stack([s * (np.full(5, 7.0)), q * 2.0, 0 * q], 1), np.stack([s * np.full(5, 11.0), q * 3.0, 1.2 * np.cos(q * 5)], 1), np.stack([s * np.full(5, 18.0), q * 8.0, 2.4 * np.cos(q * 6 + s)], 1)], 0)
                for fl in (False, True):
                    m.grid(n + ("b" if fl else ""), (G + ([0, 0, 0.25] if fl else [0, 0, 0])) @ M.T + c, np.stack([G[..., 0], G[..., 1]], -1), flip=fl ^ (s < 0), dens=1.0, obj=O, smooth=80)


def tent(m, at, turn):
    R = rot((0, 0, 1), turn)
    w, h = 300.0, 205.0
    lean = math.radians(20)
    y, s = np.meshgrid(np.linspace(-w / 2, w / 2, 9), np.linspace(0, h, 8), indexing="ij")
    sag = 5.0 * np.sin(s / h * math.pi) * (0.6 + 0.4 * np.cos(y / 80))
    for f, part in ((1, "card"), (-1, "cardb")):
        x = f * ((h - s) * math.sin(lean) + sag * 0.5 + 1.0)
        G = np.stack([x, y, s * math.cos(lean) + 0.5], -1)
        for d, pp in ((0.0, part), (-1.6 * f, part + "in")):
            m.grid(pp, (G + [d, 0, 0]) @ R.T + at, np.stack([y * f, s], -1), np.stack([y * f, s, 0 * s], -1), flip=(f < 0) ^ (d != 0), obj=O, dens=1.9 if pp == "card" else 0.5, smooth=70)
        for e, fl in ((0, True), (-1, False)):
            p = G[e]
            m.grid("cardin", np.stack([p, p - [1.6 * f, 0, 0]], 1) @ R.T + at, np.stack([np.repeat(s[e][:, None], 2, 1), np.array([[0, 1.6]]).repeat(8, 0)], -1), flip=fl ^ (f > 0), obj=O, dens=0.6)


# ------------------------------------------------------------------ paint
def paint_cloth(A):
    u, v, p = A.l[:, 0], A.l[:, 1], A.p
    n1, n2, n3 = fbm(p, 180, 1, 4), fbm(p, 26, 2, 4), fbm(p, 3, 3, 3)
    s = 24.0
    a, b = ((u + 7) / s) % 2 < 1, ((v + 3) / s) % 2 < 1
    aa = lambda t: np.clip((np.abs(((t / s) % 2) - 1) - 0.5) * s / 1.1 + 0.5, 0, 1)  # noqa: E731
    a, b = aa(u + 7), aa(v + 3)
    red, pale, white = np.array(K.srgb(158, 34, 36)), np.array(K.srgb(203, 128, 120)), np.array(K.srgb(224, 218, 203))
    k = a[:, None] + b[:, None]
    c = np.where(k < 1, mix(white, pale, k), mix(pale, red, np.clip(k - 1, 0, 1)))
    # dots printed in the half tones, as if it were woven
    wv = np.sin(u * TAU / 1.6 + v * TAU / 1.6)
    c = c * (1 + 0.10 * wv * ((k[:, 0] > 0.3) & (k[:, 0] < 1.7)))[:, None]
    A.c[:] = c * (0.94 + 0.10 * n1)[:, None]
    A.r[:] = 0.34 + 0.12 * n2 + 0.06 * n3
    A.h[:] = 0.03 * wv + 0.05 * fbm(p, 1.6, 6, 2)
    top = (np.abs(u) < HX) & (np.abs(v) < HY)
    # worn white along the table's edge and on the creases, cracked there, sticky and dull where cups have stood
    rho = np.maximum(np.abs(u) - HX, np.abs(v) - HY)
    w = np.exp(-((rho - 4) / 7) ** 2) + 0.6 * np.exp(-((v - 10) / 4) ** 2) + 0.6 * np.exp(-((u + 14) / 4) ** 2) + 0.6 * np.exp(-((np.abs(v) - 330) / 4) ** 2)
    cr = fbm(np.stack([u, v, 0 * u], 1), 5, 7, 4, 0.6, 1)
    A.lay(np.clip(w, 0, 1) * sm(0.15, 0.55, cr + 0.4 * n2) * 0.65, (0.55, 0.51, 0.45), 0.6)
    A.h -= 0.12 * np.clip(w, 0, 1) * sm(0.3, 0.7, cr)
    for (x, y, r, k_) in ((212 - 60, 470 - 26, 28, 0.5), (118 + 70, 512 - 8, 28, 0.35), (90, 210, 41, 0.3), (225, -240, 28, 0.45), (-215, -160, 41, 0.2)):
        d = np.hypot(u - x, v - y) + 0.9 * n3
        A.lay(top * np.exp(-((d - r) / 1.2) ** 2) * k_ * np.clip(0.7 + 1.3 * n2, 0, 1), (0.16, 0.085, 0.045), 0.25)
    A.lay(sm(0.12, 0.5, n2 + 0.4 * n1) * 0.14, (0.20, 0.165, 0.125), 0.7)
    A.lay(sm(0.75, 0.25, A.ao) * 0.6 * top, (0.075, 0.05, 0.042), 0.7)
    A.lay(sm(0, -14, -rho + 0) * sm(130, 235, rho + 40 * n2) * 0.35, (0.17, 0.135, 0.10), 0.8)
    b = A.on("clothb")
    A.lay(b * 1.0, np.array([0.42, 0.40, 0.36]) * (1 + 0.15 * n2)[:, None], 0.92)


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 70, 11, 4), fbm(p, 14, 12, 4), fbm(p, 2.0, 13, 3)
    edge = sm(0.30, 0.75, 1 - A.rays(20, 3.0, inner=True, bias=0.1))
    for part, (fn, (w, h)) in PRINTS.items():
        i = np.where(q(part))[0]
        if not len(i):
            continue
        im = fn()
        k = im.shape[1] / w
        x, y = l[i, 0] + (0 if part == "carton" else w / 2), h - l[i, 1] if part == "card" else (h / 2 - l[i, 1] if part == "page" else 190 - l[i, 1] * 1.0)
        small = cv2.GaussianBlur(im, (0, 0), max(0.3, 0.45 * k * A.mmpp[i[0]]))
        c = sample(small, (x * k - 0.5).astype(F), (y * k - 0.5).astype(F))
        A.c[i] = np.where(c <= 0.04045, c / 12.92, ((np.clip(c, 0, 1) + 0.055) / 1.055) ** 2.4) * (0.88 if part != "carton" else 0.84)
        A.r[i] = {"card": 0.86, "page": 0.80, "carton": 0.42}[part] + 0.06 * n2[i]
    pg = q("page")
    A.lay(pg * sm(26, 0, np.abs(l[:, 0])) * 0.45, (0.20, 0.175, 0.14), 0.9)
    A.lay(pg * sm(0.10, 0.45, n2) * 0.16, (0.33, 0.27, 0.19), 0.85)
    A.h += pg * 0.05 * fbm(p, 22, 14, 3)
    cd = q("card", "cardb", "cardin", "cardbin")
    A.lay(q("cardb", "cardin", "cardbin") * 1.0, np.array([0.40, 0.29, 0.175]) * (1 + 0.2 * n2)[:, None], 0.88)
    A.h += cd * 0.05 * np.sin(l[:, 0] * TAU / 7.0)
    A.lay(cd * edge * 0.5, (0.52, 0.42, 0.29), 0.92)
    A.lay(q("carton") * sm(0.72, 0.35, A.ao) * 0.35, (0.16, 0.15, 0.13), 0.7)
    A.lay(q("carton") * edge * 0.4 * sm(-0.1, 0.3, n3), (0.62, 0.60, 0.55), 0.7)
    flat = {"ply": ((0.17, 0.115, 0.065), 0.75, 0.0), "rubber": ((0.022, 0.022, 0.023), 0.8, 0.0), "leaves": ((0.62, 0.59, 0.51), 0.9, 0.0), "cover": ((0.055, 0.12, 0.20), 0.85, 0.0), "tin": ((0.022, 0.085, 0.052), 0.38, 0.0),
            "cream": ((0.60, 0.54, 0.41), 0.45, 0.0), "red": ((0.33, 0.028, 0.022), 0.36, 0.0), "redin": ((0.52, 0.48, 0.40), 0.4, 0.0), "tea": ((0.150, 0.062, 0.022), 0.08, 0.0), "cup": ((0.63, 0.60, 0.54), 0.62, 0.0),
            "cupin": ((0.66, 0.64, 0.59), 0.45, 0.0), "bowl": ((0.17, 0.30, 0.36), 0.20, 0.0), "mint": ((0.74, 0.73, 0.69), 0.45, 0.0), "humbug": ((0.42, 0.26, 0.10), 0.22, 0.0), "wrap": ((0.50, 0.30, 0.03), 0.28, 0.0),
            "wrapb": ((0.50, 0.30, 0.03), 0.28, 0.0), "biro": ((0.025, 0.05, 0.22), 0.28, 0.0), "birocap": ((0.02, 0.04, 0.18), 0.3, 0.0)}
    for k, (c, r, me) in flat.items():
        A.lay(q(k) * 1.0, np.array(c) * (1 + 0.22 * n1 + 0.16 * n2)[:, None], r + 0.12 * n2, me)
    X.steel(A, q("tube", "strut"), 31, 0.36, 0.44, age=0.7, film=0.4, stain=0.6, pits=1.0)
    X.steel(A, q("alu", "chrome", "clip"), 33, 0.60, 0.33, metal=0.88, age=0.3, film=0.15, stain=0.1, pits=0.0)
    X.steel(A, q("coin0"), 35, 0.46, 0.40, metal=0.80, age=0.8, film=0.0, stain=0.1, pits=0.0)
    X.steel(A, q("coin1"), 36, 0.42, 0.42, metal=0.80, age=0.8, film=0.0, stain=0.0, pits=0.0, tint=(1.0, 0.56, 0.36))
    cn = q("coin0", "coin1") & (A.n[:, 2] > 0.8)
    A.h += cn * 0.16 * (sm(0.35, 0.15, np.abs(l[:, 1] - 8.6)) + 0.6 * sm(0.0, 0.3, fbm(np.stack([np.cos(l[:, 0]) * l[:, 1], np.sin(l[:, 0]) * l[:, 1], 0 * p[:, 0]], 1), 3.4, 37, 2)) * (l[:, 1] < 7))
    # the tin: chipped enamel, bright where the lid is lifted
    t = q("tin")
    ch = t * sm(0.42, 0.66, 0.55 * edge + 0.7 * fbm(p, 12, 41, 5) + 0.12 * n3)
    A.lay(ch, (0.30, 0.285, 0.265), 0.45, 0.9)
    A.lay(ch * sm(0.0, 0.3, fbm(p, 6, 42)) * 0.8, (0.14, 0.06, 0.026), 0.85, 0.1)
    X.scratches(A, (t * 0.5).astype(F), 43, 260, (4, 40), 0.6, 0.02)
    # tartan
    tr = q("tartan")
    a, b = l[:, 0] * 43.6 / 34 * 1.007, l[:, 2] / 34
    st = lambda x: np.stack([(np.abs((x % 1) - 0.5) < 0.20), (np.abs((x % 1) - 0.06) < 0.025), (np.abs((x % 1) - 0.94) < 0.025), (np.abs((x % 1) - 0.0) < 0.012)], 1).astype(F)  # noqa: E731
    sa, sb = st(a), st(b)
    base = np.array([0.33, 0.022, 0.020])[None] * np.ones((A.k, 1))
    for s_ in (sa, sb):
        base = base * (1 - s_[:, :1] * 0.45) + s_[:, :1] * 0.45 * np.array([0.012, 0.055, 0.035])
        base = base * (1 - s_[:, 1:2] * 0.6) + s_[:, 1:2] * 0.6 * np.array([0.62, 0.48, 0.10])
        base = base * (1 - s_[:, 2:3] * 0.6) + s_[:, 2:3] * 0.6 * np.array([0.012, 0.025, 0.12])
    tw = 1 + 0.12 * np.sin((l[:, 0] * 43.6 + l[:, 2]) * TAU / 1.7)
    A.lay(tr * 1.0, base * tw[:, None], 0.40 + 0.1 * n2, 0.0)
    X.scratches(A, (tr * 0.35).astype(F), 44, 200, (4, 30), 0.5, 0.01)
    # humbugs are striped, wrappers catch the light, the bowl has a white rim
    hb = q("humbug")
    A.lay(hb * (np.sin(l[:, 0] * 5 + l[:, 2] * 0.5) > 0.25) * 0.92, (0.045, 0.020, 0.012), 0.22)
    wr = q("wrap", "wrapb")
    A.lay(wr * sm(-0.1, 0.1, np.sin(p[:, 0] * 0.9 + p[:, 1] * 0.5)) * 0.8, (0.52, 0.045, 0.040), 0.28)
    A.h += wr * 0.25 * fbm(p, 2.2, 45, 2, 0.5, 1)
    A.lay(q("mint") * sm(0.0, 0.4, n3) * 0.4, (0.62, 0.61, 0.57), 0.9)
    bw = q("bowl")
    A.lay(bw * sm(80, 84, l[:, 1]) * 0.9, (0.70, 0.69, 0.64), 0.25)
    A.lay(q("redin") * sm(0.9, 0.3, A.ao) * 0.5, (0.20, 0.12, 0.06), 0.6)
    A.lay(q("cupin") * (np.abs(l[:, 2] - 74) < 3) * 0.5, (0.30, 0.16, 0.07), 0.6)
    A.lay(q("cup") * (np.abs(l[:, 2] - 45) < 15) * 0.85 * (l[:, 1] < 39), np.array([0.05, 0.12, 0.17]) * (1 + 0.2 * n2)[:, None], 0.6)
    # dirt below, mud on the feet
    dk = sm(0.62, 0.22, A.ao + 0.2 * n2)
    A.lay((~q("tea", "mint", "card", "page", "carton")) * dk * 0.6, (0.055, 0.045, 0.036), 0.88, 0.0)
    ft = q("tube", "rubber", "strut") * sm(180, 10, p[:, 2] + 90 * n2)
    A.lay(ft * np.clip(0.5 + 1.6 * n2, 0, 1), np.array([0.175, 0.128, 0.085]) * (1 + 0.5 * n3)[:, None], 0.94, 0.0)


def both():
    a, b = build_cloth(), build()
    # the things keep the light off the cloth and the cloth keeps it from what is under the table
    return a, b


if __name__ == "__main__":
    if "prints" in sys.argv:
        a, b, c = card(), book(), carton()
        h = 620
        cv2.imwrite("/tmp/cordon/w/prints.jpg", (np.hstack([cv2.resize(x, (int(x.shape[1] * h / x.shape[0]), h), interpolation=cv2.INTER_AREA) for x in (a, b, c)]) * 255).astype(np.uint8)[..., ::-1])
        sys.exit()
    a, b = both()
    everything = np.concatenate([a.tri(), b.tri()])
    keep = K.Mesh.tri
    K.Mesh.tri = lambda self, obj=None, parts=None: everything if parts is None else keep(self, obj, parts)
    A = K.Atlas(a, 2048, 2048, name="Cloth", rays=26, far=90.0)
    paint_cloth(A)
    A.save("Cloth")
    B = K.Atlas(b, 2048, name="Stall", rays=26, far=70.0)
    K.Mesh.tri = keep
    paint(B)
    B.save("Stall")
    bpy = K.bpy_()
    import os
    ob = [A.object(O, "a", bpy.data.materials.new("M_Cordon_Cloth")), B.object(O, "b", bpy.data.materials.new("M_Cordon_Stall"))]
    for x in bpy.context.view_layer.objects:
        x.select_set(x in ob)
    bpy.context.view_layer.objects.active = ob[0]
    bpy.ops.object.join()
    ob[0].name = O
    bpy.ops.export_scene.fbx(filepath=os.path.join(K.OUT, O + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
    print("%s: %d triangles" % (O, len(ob[0].data.polygons)), flush=True)
    if "look" in sys.argv:
        K.stage(1.0, sun=1.2, floor=True)
        A.object(O, "a", K.textured("Cloth"))
        B.object(O, "b", K.textured("Stall"))
        K.shoot("/tmp/cordon/w/Stall.png", (1500, -500, 1550), (0, 0, 640), 40, (1000, 820), 12)
        K.shoot("/tmp/cordon/w/Stall2.png", (560, 60, 1180), (20, 60, 790), 34, (1100, 760), 12)
