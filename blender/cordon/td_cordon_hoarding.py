"""THE DROP - mission 1.8: Carrick Development's hoarding and its gate, SM_Cordon_Hoarding_A, _B, SM_Cordon_Gate_L, _R (Linux side; the picture itself is rendered by td_cordon_park.py).

Seen from the street, left to right: A, the two leaves of the gate, B, one picture over all of them. The hoardings' origin is on the ground under the middle of the panel, X towards the street;
a leaf's origin is at its hinge, on the ground. L hangs on its left edge and reaches to the viewer's right, R hangs on its right edge. Everything is brand new but for a splash of mud."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import td_cordon_lib as K
import td_cordon_metal as X
from td_cordon_board import sample
from td_cordon_lib import F, TAU, fbm, mix, rot, sm
from td_cordon_stall import lib

PX = 0.8                                                    # texels per millimetre of the picture
WIDE, HIGH = 2440 * 2 + 1800 * 2, 2400
PIECES = {"SM_Cordon_Hoarding_A": (0, 2440), "SM_Cordon_Gate_L": (2440, 1800), "SM_Cordon_Gate_R": (4240, 1800), "SM_Cordon_Hoarding_B": (6040, 2440)}
TEAL, LIME, WHITE = (10, 66, 78), (168, 201, 52), (252, 253, 252)


def text(d, x, y, t, spec, h, fill, track=0.0, anchor="ls"):
    f = lib(spec, h)
    if not track:
        d.text((x, y), t, font=f, fill=fill, anchor=anchor)
        return x + f.getlength(t)
    for ch in t:
        d.text((x, y), ch, font=f, fill=fill, anchor="ls")
        x += f.getlength(ch) + track * h
    return x


def logo(d, cx, cy, r, fill, hole):
    """A C that holds three layers of ground, one on the other."""
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 33, 327, fill=fill)
    q = r * 0.70
    d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=hole)
    for i, (w, y) in enumerate(((0.30, -0.30), (0.47, -0.02), (0.50, 0.26))):
        d.rounded_rectangle((cx - r * w, cy + r * (y - 0.085), cx + r * w, cy + r * (y + 0.085)), r * 0.08, fill=fill)


def picture():
    """The whole print, 8.48 x 2.40 m."""
    s = 2
    k = PX * s
    w, h = int(WIDE * k), int(HIGH * k)
    src = os.path.join(K.OUT, "park.png")
    im = Image.open(src).convert("RGB").resize((w, h), Image.LANCZOS) if os.path.exists(src) else Image.new("RGB", (w, h), (120, 170, 215))
    # a printer's idea of sunshine: a glow from the left
    g = Image.new("L", (w // 8, h // 8), 0)
    ImageDraw.Draw(g).ellipse((-w // 60, -h // 10, w // 40, h // 24), fill=150)
    g = g.filter(ImageFilter.GaussianBlur(w // 110)).resize((w, h))
    im = Image.composite(Image.new("RGB", (w, h), (255, 248, 222)), im, g)
    d = ImageDraw.Draw(im)
    m = lambda v: v * k  # noqa: E731
    by = HIGH - 300
    d.rectangle((0, m(by), w, h), fill=TEAL)
    d.rectangle((0, m(by - 26), w, m(by)), fill=LIME)
    # A: who they are
    sh = Image.new("L", (w, h), 0)
    e = ImageDraw.Draw(sh)
    for dd, c in ((e, 255), (d, None)):
        col = 255 if c else WHITE
        if c:
            e.pieslice((m(380 - 215), m(480 - 215), m(380 + 215), m(480 + 215)), 33, 327, fill=255)
        text(dd, m(690), m(505), "CARRICK", "Fira Sans:Bold", m(330), col)
        text(dd, m(700), m(670), "DEVELOPMENT", "Fira Sans:Light", m(168), col, 0.083)
        text(dd, m(6040 + 190), m(396), "MAKING LOW BANK", "Fira Sans:Light", m(212), col, 0.012)
        text(dd, m(6040 + 178), m(744), "SAFE", "Fira Sans:Bold", m(430), col)
        if c:
            soft = sh.filter(ImageFilter.GaussianBlur(m(16))).point(lambda v: int(v * 0.42))
            im.paste(Image.new("RGB", (w, h), (12, 46, 84)), (int(m(6)), int(m(9))), soft)
            d = ImageDraw.Draw(im)
    hole = im.resize((1, 1), box=(int(m(300)), int(m(400)), int(m(460)), int(m(560)))).getpixel((0, 0))
    base = im.copy()
    logo(d, m(380), m(480), m(215), WHITE, hole)
    # the picture shows through the letter, not a flat colour
    lm = Image.new("L", (w, h), 0)
    ld = ImageDraw.Draw(lm)
    ld.ellipse((m(380 - 215) - 2, m(480 - 215) - 2, m(380 + 215) + 2, m(480 + 215) + 2), fill=255)
    fm = Image.new("L", (w, h), 0)
    logo(ImageDraw.Draw(fm), m(380), m(480), m(215), 255, 0)
    im = Image.composite(Image.composite(Image.new("RGB", (w, h), WHITE), base, fm), im, lm)
    d = ImageDraw.Draw(im)
    # the foot
    for x0 in (170, 6040 + 190):
        logo(d, m(x0 + 62), m(by + 150), m(62), WHITE, TEAL)
        text(d, m(x0 + 165), m(by + 145), "CARRICK DEVELOPMENT", "Fira Sans:Bold", m(72), WHITE)
        text(d, m(x0 + 167), m(by + 214), "Ground engineering   Stabilisation   Homes", "Fira Sans:Medium", m(50), LIME)
    text(d, m(2440 + 150), m(by + 180), "A new park for Low Bank. Opening soon.", "Fira Sans:Medium", m(84), WHITE)
    text(d, m(4240 + 150), m(by + 180), "In partnership with Low Bank Council", "Fira Sans:Medium", m(84), WHITE)
    # what the law wants on a gate
    x0, y0, bw, bh = 4240 + 930, 760, 620, 860
    d.rounded_rectangle((m(x0), m(y0), m(x0 + bw), m(y0 + bh)), m(14), fill=(250, 250, 248), outline=(60, 64, 68), width=int(m(5)))
    d.rectangle((m(x0 + 22), m(y0 + 22), m(x0 + bw - 22), m(y0 + 160)), fill=(188, 24, 30))
    d.text((m(x0 + bw / 2), m(y0 + 91)), "KEEP OUT", font=lib("Fira Sans:Bold", m(112)), fill=WHITE, anchor="mm")
    rows = (("Safety helmets", "must be worn", "helmet"), ("High visibility vests", "must be worn", "vest"), ("Danger", "Deep excavation", "tri"), ("No unauthorised", "persons", "no"))
    for i, (a, b, sym) in enumerate(rows):
        cy = y0 + 250 + i * 163
        cx = x0 + 104
        r = 68
        if sym == "tri":
            d.polygon([(m(cx - 74), m(cy + 60)), (m(cx + 74), m(cy + 60)), (m(cx), m(cy - 68))], fill=(24, 24, 26))
            d.polygon([(m(cx - 56), m(cy + 50)), (m(cx + 56), m(cy + 50)), (m(cx), m(cy - 48))], fill=(248, 200, 24))
            d.text((m(cx), m(cy + 14)), "!", font=lib("Fira Sans:Bold", m(84)), fill=(24, 24, 26), anchor="mm")
        else:
            d.ellipse((m(cx - r), m(cy - r), m(cx + r), m(cy + r)), fill=(196, 26, 34) if sym == "no" else (14, 78, 158))
            if sym == "no":
                d.ellipse((m(cx - r + 13), m(cy - r + 13), m(cx + r - 13), m(cy + r - 13)), fill=(250, 250, 248))
            c = (24, 24, 26) if sym == "no" else WHITE
            if sym == "helmet":
                d.pieslice((m(cx - 40), m(cy - 44), m(cx + 40), m(cy + 32)), 180, 360, fill=c)
                d.rectangle((m(cx - 48), m(cy - 6), m(cx + 48), m(cy + 5)), fill=c)
                d.pieslice((m(cx - 28), m(cy - 28), m(cx + 28), m(cy + 46)), 0, 180, fill=c)
            elif sym == "vest":
                d.polygon([(m(cx - 34), m(cy - 40)), (m(cx - 12), m(cy - 40)), (m(cx), m(cy - 8)), (m(cx + 12), m(cy - 40)), (m(cx + 34), m(cy - 40)), (m(cx + 34), m(cy + 42)), (m(cx - 34), m(cy + 42))], fill=c)
                for yy in (2, 22):
                    d.rectangle((m(cx - 34), m(cy + yy), m(cx + 34), m(cy + yy + 8)), fill=(14, 78, 158))
            else:
                d.ellipse((m(cx - 12), m(cy - 46), m(cx + 12), m(cy - 22)), fill=c)
                d.rounded_rectangle((m(cx - 17), m(cy - 18), m(cx + 17), m(cy + 50)), m(10), fill=c)
                q = r * 0.66
                d.line((m(cx - q), m(cy - q), m(cx + q), m(cy + q)), fill=(196, 26, 34), width=int(m(13)))
        text(d, m(x0 + 206), m(cy - 6), a, "Fira Sans:Bold", m(44), (24, 24, 26))
        text(d, m(x0 + 206), m(cy + 44), b, "Fira Sans:Medium", m(44), (24, 24, 26))
    return np.asarray(im.resize((int(WIDE * PX), int(HIGH * PX)), Image.BOX), F) / 255


# ------------------------------------------------------------------ the boards
def panel(m, o, y0, w, z0, x=0.0):
    """Sheets of ply with the print glued to them, 1.22 m wide or less, a hair apart. L of the face: millimetres of the whole picture, from its left and from its foot."""
    left = PIECES[o][0]
    n = 2
    for i in range(n):
        a, b = y0 + w * i / n, y0 + w * (i + 1) / n
        c = np.array([x, (a + b) / 2, (z0 + HIGH) / 2])
        s = (18.0, b - a - 1.6, HIGH - z0)
        m.box("ply", c, s, 0.8, skip=("x",), obj=o, dens=0.13)
        y, z = np.meshgrid([a + 0.8, b - 0.8], [z0, HIGH], indexing="ij")
        m.grid("print", np.stack([0 * y + x + 9.0, y, z], -1), np.stack([y - y0, z], -1), np.stack([y - y0 + left, z, 0 * z], -1), obj=o, dens=1.0, keep=True)


def hoarding(m, o):
    w = PIECES[o][1]
    panel(m, o, -w / 2, w, 0.0)
    k = dict(obj=o, dens=0.24)
    for y in (-1165, 0, 1165):
        m.box("woodz", (-9 - 50, y, 1150), (100, 72, 2300), 2.5, **k)
    for z in (180, 1180, 2180):
        for y in (-582, 582):
            m.box("woody", (-9 - 23, y, z), (46, 1090, 72), 2.5, **k)
    for y in (-1165, 1165):
        m.box("woodx", (-640, y, 40), (1240, 72, 78), 2.5, **k)
        a, b = np.array([-118, y, 1720.0]), np.array([-1120, y, 80.0])
        d = b - a
        le = np.linalg.norm(d)
        z = d / le
        xx = np.cross([0, 1, 0], z)
        m.box("woodz", (0, 0, 0), (72, 46, le), 2.5, np.stack([xx, np.cross(z, xx), z], 1), at=(a + b) / 2 + [0, 0, 0], **k)
        for q in ((-86, y + 38, 1700), (-1060, y + 38, 96), (-86, y + 38, 70)):
            m.box("zinc", q, (110, 3, 90), 0.8, obj=o, dens=0.35)
    for y in (-1165, 1165):                                      # the counterweights, two blocks to each foot
        for i, (dx, dy, t) in enumerate(((-930, 8, 1.5), (-660, -10, -2.0))):
            m.box("concrete", (dx, y + dy, 80 + 125), (245, 640, 250), 9, rot((0, 0, 1), t), obj=o, dens=0.24)
            for s in (-1, 1):
                a = np.linspace(0, math.pi, 8)
                m.tube("zinc", np.stack([dx + 0 * a, y + dy + s * 190 + 34 * np.cos(a), 326 + 44 * np.sin(a)], 1), 6, 6, caps=False, obj=o, dens=0.35)


def gate(m, o, s):
    """s = 1: hangs on its left edge (as the street sees it) and reaches to the right."""
    w = PIECES[o][1]
    y0 = 8 if s > 0 else -w + 8
    panel(m, o, y0 if s > 0 else -w + 8, w - 16, 62.0)
    k = dict(obj=o, dens=0.30)
    c = lambda y: s * y  # noqa: E731
    for y in (45, w - 45):
        m.box("zinc", (-9 - 25, c(y), 62 + 1165), (50, 50, 2330), 4, **k)
    for z in (90, 1230, 2370):
        m.box("zinc", (-9 - 25, c(w / 2), z), (50, w - 140, 50), 4, **k)
    a, b = np.array([-34, c(90), 130.0]), np.array([-34, c(w - 90), 1190.0])
    d = b - a
    le = np.linalg.norm(d)
    z = d / le
    m.box("zinc", (0, 0, 0), (40, 40, le), 3, np.stack([[1, 0, 0], np.cross(z, [1, 0, 0]), z], 1), at=(a + b) / 2, **k)
    for zz in (260, 1230, 2160):
        m.lathe("zinc", [(0, -62), (15, -62), (16, -60), (16, 60), (15, 62), (0, 62)], 14, at=(-34, 0, zz), cuts=[1, 4], **k)
        m.box("zinc", (-34, c(34), zz), (10, 60, 84), 2, **k)
    m.lathe("zinc", [(0, 0), (9, 0), (9, 560), (0, 560)], 10, at=(-72, c(w - 60), 22), cuts=[1, 2], **k)                      # the drop bolt
    for zz in (180, 470):
        m.box("zinc", (-64, c(w - 60), zz), (26, 44, 40), 2, **k)
    m.box("black", (-66, c(w - 60), 560), (14, 90, 14), 3, **k)
    m.box("zinc", (-66, c(w - 70), 1130), (12, 130, 46), 2, **k)
    for zz in (1040, 1200):
        m.box("black", (26, c(w - 90), zz), (32, 18, 18), 4, **k)
    m.box("black", (44, c(w - 90), 1120), (14, 22, 190), 5, seg=2, **k)
    if s < 0:                                                    # chain and padlock hang on the right leaf
        m.box("brass", (-92, c(w - 24), 1070), (22, 46, 40), 4, seg=2, obj=o, dens=0.8)
        a = np.linspace(0, math.pi, 9)
        m.tube("zinc", np.stack([-92 + 0 * a, c(w - 24) + 15 * np.cos(a), 1088 + 26 * np.sin(a)], 1), 4, 7, caps=False, obj=o, dens=0.8)


def build():
    m = K.Mesh()
    hoarding(m, "SM_Cordon_Hoarding_A")
    hoarding(m, "SM_Cordon_Hoarding_B")
    gate(m, "SM_Cordon_Gate_L", 1)
    gate(m, "SM_Cordon_Gate_R", -1)
    return m


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 400, 1, 3), fbm(p, 60, 2, 4), fbm(p, 7, 3, 3)
    pr = q("print")
    i = np.where(pr)[0]
    im = picture()
    cv2.imwrite("/tmp/cordon/w/park_print.jpg", (cv2.resize(im, None, fx=0.28, fy=0.28, interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)[..., ::-1])
    c = sample(im, (l[i, 0] * PX - 0.5).astype(F), ((HIGH - l[i, 1]) * PX - 0.5).astype(F))
    A.c[i] = np.where(c <= 0.04045, c / 12.92, ((np.clip(c, 0, 1) + 0.055) / 1.055) ** 2.4) * 0.90
    A.r[i] = 0.34 + 0.05 * n2[i]
    A.h += pr * 0.9 * fbm(p * [0, 1, 1], 520, 5, 2)                       # ply is never quite flat
    # the caps of the screws, painted over
    for x0, w in PIECES.values():
        y = l[:, 0] - x0
        for yy in (28, w / 2 - 28, w / 2 + 28, w - 28):
            dz = ((l[:, 1] - 130) % 305) - 152.5
            d = np.hypot(y - yy, dz)
            m = pr & (l[:, 0] >= x0) & (l[:, 0] < x0 + w)
            A.h += m * 1.1 * np.sqrt(np.clip(1 - (d / 8.5) ** 2, 0, 1))
            A.lay(m * np.exp(-((d - 9) / 1.6) ** 2) * 0.35, (0.10, 0.12, 0.13), 0.5)
    # a lorry went through a puddle: mud from below, thick at the foot, single drops higher up
    z = l[:, 1]
    P2 = np.stack([l[:, 0], z * 0.62, 0 * z], 1)
    spl = np.zeros(A.k, F)
    for cell, seed, hi, some in ((44, 11, 300, 0.80), (24, 12, 300, 0.62), (12, 13, 260, 0.45), (6.5, 14, 190, 0.35)):
        f1, _, j = K.cells(P2 + 0.10 * cell * np.stack([fbm(P2, cell * 0.4, 15), fbm(P2, cell * 0.4, 16), 0 * z], 1), cell, seed)
        r = 0.07 + 0.22 * ((j * 7919) % 1) ** 3
        there = j > some + (1 - some) * np.clip(z / (hi * (0.75 + 0.9 * np.clip(fbm(P2 * [1, 0, 1], 900, 17, 2) + 0.35, 0, 1))), 0, 1)
        spl = np.maximum(spl, sm(r + 0.03, r - 0.03, f1) * there)
    foot = sm(95 + 70 * fbm(P2, 210, 18, 4) + 20 * n3, 10, z)
    spl = np.clip(np.maximum(spl, foot), 0, 1) * pr
    A.lay(spl * (0.82 + 0.3 * n3), np.array([0.150, 0.108, 0.068]) * (1 + 0.45 * n2 + 0.35 * n3)[:, None], 0.93)
    A.h += spl * (0.35 + 0.4 * n3)
    # new timber, new steel, new concrete
    wd = q("woodx", "woody", "woodz", "ply")
    # the grain runs along the piece, and every piece is out of another tree
    tree = np.floor(p[:, 1:2] / 290) * 31.7 + np.floor(p[:, 2:3] / 900) * 17.3
    o = l + tree
    grain = np.stack([p[:, 1] * 0.9, p[:, 2] * 0.045, p[:, 0]], 1)
    for n, i, j, k in (("woodx", 0, 1, 2), ("woody", 1, 0, 2), ("woodz", 2, 0, 1)):
        w = q(n)
        grain[w] = np.stack([o[w, j], l[w, i] * 0.045 + tree[w, 0], o[w, k]], 1)
    g1, g2 = fbm(grain, 16, 21, 4, 0.6), fbm(grain, 3.2, 22, 3)
    A.lay(wd * 1.0, np.array([0.50, 0.335, 0.185]) * (1 + 0.42 * g1 + 0.22 * g2 + 0.12 * n1)[:, None], 0.74 + 0.08 * g2, 0.0)
    f1, _, j = K.cells(grain * [1, 2.2, 2.2], 75, 23)
    A.lay(wd * sm(0.16, 0.05, f1) * (j > 0.55) * 0.75, (0.17, 0.085, 0.036), 0.6)
    A.h += wd * 0.10 * g2
    e = q("ply") & (np.abs(A.n[:, 0]) < 0.5)
    A.lay(e * (0.35 + 0.35 * np.sin(p[:, 0] * TAU / 3.0)), (0.22, 0.12, 0.055), 0.85)
    X.steel(A, q("zinc"), 31, 0.50, 0.42, age=0.25, film=0.10, stain=0.0, pits=0.0)
    f1, f2, j = K.cells(p, 16, 32)
    A.lay(q("zinc") * 0.30 * j, (0.62, 0.63, 0.64), 0.34, 1.0)
    X.steel(A, q("brass"), 33, 0.48, 0.30, age=0.2, film=0.0, stain=0.0, pits=0.0, tint=(1.0, 0.74, 0.36))
    A.lay(q("black") * 1.0, (0.020, 0.020, 0.022), 0.42, 0.0)
    cc = q("concrete")
    A.lay(cc * 1.0, np.array([0.40, 0.395, 0.37]) * (1 + 0.20 * n2 + 0.16 * n3)[:, None], 0.88 + 0.06 * n3, 0.0)
    f1, _, j = K.cells(p, 21, 34)
    pit = cc * sm(0.16, 0.10, f1) * (j > 0.6)
    A.h -= pit * 1.6
    A.lay(pit * 0.7, (0.12, 0.115, 0.105), 0.9)
    A.lay((~pr) * sm(0.6, 0.2, A.ao) * 0.35, (0.06, 0.05, 0.04), 0.9, 0.0)
    lo = (~pr) * sm(120, 10, p[:, 2] + 50 * n2) * np.clip(0.4 + 1.5 * n2, 0, 1)
    A.lay(lo * 0.8, np.array([0.165, 0.12, 0.078]) * (1 + 0.5 * n3)[:, None], 0.94, 0.0)


if __name__ == "__main__":
    if "print" in sys.argv:
        im = picture()
        cv2.imwrite("/tmp/cordon/w/park_print.jpg", (cv2.resize(im, None, fx=0.28, fy=0.28, interpolation=cv2.INTER_AREA) * 255).astype(np.uint8)[..., ::-1])
        sys.exit()
    A = K.Atlas(build(), 4096, name="Hoarding", rays=20, far=260.0)
    paint(A)
    A.save("Hoarding")
    for o in PIECES:
        A.fbx(o, "M_Cordon_Hoarding")
    if "look" in sys.argv:
        K.stage(1.0, sun=1.4, floor=True)
        mt = K.textured("Hoarding")
        for o, y in (("SM_Cordon_Hoarding_A", -3020), ("SM_Cordon_Gate_L", -1800), ("SM_Cordon_Gate_R", 1800), ("SM_Cordon_Hoarding_B", 3020)):
            A.object(o, mat=mt).location = (0, y / 1000, 0)
        K.shoot("/tmp/cordon/w/Hoarding.png", (6200, -1200, 1650), (0, 0, 1050), 24, (1300, 560), 10)
        K.shoot("/tmp/cordon/w/Hoarding2.png", (-3400, -5200, 1900), (-200, -1500, 900), 30, (900, 640), 10)
