"""THE DROP - the inspector's papers: his report book at two places, the pad he wrote on, the plan of the workings. td_under24_props.py runs it. Millimetres.
Book and pad lie the way the desk stands: whoever sits at it sits at Unreal's -y, and from there they can be read. They are drawn for a reader at -y here and turned round at the end.
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import td_below22_kit as K
from td_below22_kit import F, G, V3, fbm, rot, sm, spline, tint, unit

rng = np.random.default_rng
TAU = math.tau
APPLE = "/root/.fonts/HomemadeApple-Regular.ttf"                     # the project's own: TheDrop/Content/Slate/Fonts
OLD = "/root/.fonts/OldStandard-Regular.ttf"
MUD = np.array([0.066, 0.052, 0.036], F)
PAPER = np.array([0.470, 0.400, 0.275], F)
INK = np.array([0.060, 0.030, 0.013], F)


# ------------------------------------------------------------------ a hand
SPACE = 1.55                                                         # the hand leaves more room between its words than the font does


def length(line, em):
    f = ImageFont.truetype(APPLE, 400)
    return (f.getlength(line) + (SPACE * 0.93 - 1) * line.count(" ") * f.getlength(" ")) * em / 400


def wrap(text, wide, em):
    """Breaks a sentence into lines of at most so many millimetres."""
    lines, now = [], ""
    for w in text.split():
        t = (now + " " + w).strip()
        if length(t, em) > wide and now:
            lines.append(now)
            now = w
        else:
            now = t
    return lines + [now]


def script(im, px, lines, x0, y0, em, step, seed, right=None):
    """Writes into a picture (0 to 1), `px` texels a millimetre, y down. Every letter is set on its own: a little larger or smaller, turned, higher or lower than its neighbour."""
    r = rng(seed)
    f = ImageFont.truetype(APPLE, int(round(em * px)))
    s = int(em * px * 3.0)
    ax, ay = int(s * 0.40), int(s * 0.62)
    glyph = {}
    for i, line in enumerate(lines):
        x = x0 + (0 if right is None else right - length(line, em)) + r.normal(0, 1.0)
        base, drift = y0 + i * step + r.normal(0, 0.4), r.normal(-0.004, 0.004)
        for ch in line:
            adv = f.getlength(ch) / px
            if ch != " ":
                if ch not in glyph:
                    g = Image.new("L", (s, s))
                    ImageDraw.Draw(g).text((ax, ay), ch, font=f, fill=255, anchor="ls")
                    glyph[ch] = np.asarray(g, np.uint8)
                a, k = math.radians(r.normal(0, 1.5)), 1 + r.normal(0, 0.035)
                ky, sh = k * (1 + r.normal(0, 0.035)), r.normal(0, 0.035)
                M = np.array([[k * math.cos(a), -ky * math.sin(a) + sh], [k * math.sin(a), ky * math.cos(a)]])
                X, Y = x * px, (base + drift * (x - x0) + r.normal(0, 0.028 * em)) * px
                ix, iy = int(math.floor(X)), int(math.floor(Y))
                T = np.concatenate([M, (np.array([ax + X - ix, ay + Y - iy]) - M @ [ax, ay])[:, None]], 1)
                w = cv2.warpAffine(glyph[ch], T, (s, s), flags=cv2.INTER_AREA).astype(F) / 255
                u0, v0 = ix - ax, iy - ay
                a0, b0, a1, b1 = max(0, -v0), max(0, -u0), min(s, im.shape[0] - v0), min(s, im.shape[1] - u0)
                if a1 > a0 and b1 > b0:
                    q = im[v0 + a0:v0 + a1, u0 + b0:u0 + b1]
                    np.maximum(q, w[a0:a1, b0:b1] * r.uniform(0.86, 1.0), out=q)
            x += adv * (1 + r.normal(0, 0.028)) * (1.0 if ch != " " else SPACE * r.uniform(0.80, 1.05))
    return im


def shaky(im, px, seed, much=0.22, cell=7.0):
    """The whole of it a little out of shape, so that no letter is quite the same twice."""
    h, w = im.shape
    r = rng(seed)
    d = [cv2.resize(cv2.GaussianBlur(r.normal(size=(int(h / px / cell) + 3, int(w / px / cell) + 3)).astype(F), (0, 0), 0.7), (w, h), interpolation=cv2.INTER_CUBIC) * much * px * 1.6 for _ in range(2)]
    X, Y = np.meshgrid(np.arange(w, dtype=F), np.arange(h, dtype=F))
    return cv2.remap(im, X + d[0], Y + d[1], cv2.INTER_LINEAR)


def words(im, px, text, x, y, size, face=OLD, anchor="ms", gap=0.0, bold=0.0):
    """Print: x, y in millimetres, size of an em."""
    f = ImageFont.truetype(face, int(round(size * px)))
    p = Image.fromarray((im * 255).astype(np.uint8))
    d = ImageDraw.Draw(p)
    if gap:
        total = sum(f.getlength(k) + gap * px for k in text) - gap * px
        u = x * px - (total / 2 if anchor[0] == "m" else 0)
        for k in text:
            d.text((u, y * px), k, font=f, fill=255, anchor="l" + anchor[1], stroke_width=int(round(bold * px)))
            u += f.getlength(k) + gap * px
    else:
        d.text((x * px, y * px), text, font=f, fill=255, anchor=anchor, stroke_width=int(round(bold * px)))
    im[:] = np.maximum(im, np.asarray(p, F) / 255)
    return im


def rule(im, px, x0, x1, y, t=0.35, how=1.0, dots=0):
    a, b = int((y - t / 2) * px), int(math.ceil((y + t / 2) * px))
    u = np.arange(int(x0 * px), int(x1 * px))
    k = how * np.ones(len(u), F) if not dots else how * ((u / px % dots) < dots * 0.45)
    im[a:max(b, a + 1), u] = np.maximum(im[a:max(b, a + 1), u], k)


def read(im, px, x, y):
    """The picture at places in millimetres, y down."""
    n, w = len(x), 4096
    u, v = (np.pad(np.asarray(k, F) * px - 0.5, (0, -n % w)).reshape(-1, w) for k in (x, y))
    out = [cv2.remap(im.astype(F), u[i:i + 8192], v[i:i + 8192], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) for i in range(0, len(u), 8192)]
    return np.concatenate(out).ravel()[:n]


# ------------------------------------------------------------------ the pad
PAD = (520.0, 380.0)
PRESSED = ["the lower town. No man should go down, nor any house", "be left standing, until the whole of it is proved.", "I have said this to the Town Clerk to his face.", "J. Harker, 9th April 1894."]


def turned_round(m):
    for i in m.isl:
        i["P"] = i["P"] * [-1, -1, 1]


def blotter(m, o="SM_Under24_Blotter"):
    W, D = PAD
    m.box("board", (0, 0, 3.6), (W, D, 7.2), 1.6, obj=o, dens=0.45)
    X, Y = np.meshgrid(np.linspace(-W / 2 + 9, W / 2 - 9, 30), np.linspace(-D / 2 + 9, D / 2 - 9, 22), indexing="ij")
    P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3)
    Z = 7.9 + 0.35 * fbm(P, 190, 4, 2).reshape(X.shape)
    m.grid("sheet", np.stack([X, Y, Z], -1), np.stack([X, Y], -1), obj=o, dens=1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):                                           # four corners of leather, folded over the board's edge
            a, b = V3(sx * (W / 2 + 1.2), sy * (D / 2 + 1.2), 0), 84.0
            u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing="ij")
            q = np.stack([a[0] - sx * b * u * (1 - 0.0 * v), a[1] - sy * b * v * (1 - u), 9.6 - 0.9 * sm(0.10, 0.0, 1 - np.maximum(u + v * (1 - u), 0)) - 1.4 * (np.minimum(u, v * (1 - u)) < 0.02)], -1)
            m.grid("leather", q, np.stack([u * b, v * (1 - u) * b], -1), flip=sx * sy < 0, obj=o, dens=0.6)
            for k in range(2):                                       # its edges down to the desk
                e = q[:, 0] if k == 0 else q[0, :]
                f = e * [1, 1, 0]
                m.grid("leather", np.stack([f, e], 1), np.stack([np.stack([np.linspace(0, b, 9), 0 * e[:, 0]], 1), np.stack([np.linspace(0, b, 9), 0 * e[:, 0] + 9], 1)], 1), flip=(sx * sy < 0) != (k == 0), obj=o, dens=0.5)
    turned_round(m)


def pressed(px):
    """What the pen pushed through the sheet above: height in millimetres, negative, with no slope steeper than it takes to vanish in a light from the front."""
    im = script(np.zeros((int(PAD[1] * px), int(PAD[0] * px)), F), px, PRESSED[:3], 62, 122, 12.6, 36, 9404)
    script(im, px, PRESSED[3:], 0, 122 + 3 * 36 + 4, 12.6, 36, 9405, right=446)
    im = shaky(im, px, 41)
    im = cv2.dilate(np.clip(im * 1.5, 0, 1), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    im = cv2.GaussianBlur(im, (0, 0), 0.52 * px)
    gy, gx = np.gradient(im * px)
    s = np.hypot(gx, gy)
    return -im * 0.19 / np.percentile(s[s > 0.25 * s.max()], 85)


def paint_blotter(A):
    p, q = A.p * np.array([-1, -1, 1], F), A.on
    n1, n2, n3 = fbm(p, 130, 1, 4), fbm(p, 22, 2, 5), fbm(p, 2.4, 3, 4)
    s = q("sheet")
    A.lay(np.ones(A.k), (0.1, 0.09, 0.07), 0.7)
    A.lay(s * 1.0, PAPER * 0.86 * (1 + 0.07 * n1 + 0.05 * n2 + 0.05 * n3)[:, None], 0.81 + 0.04 * n2)
    x, y = p[:, 0] + PAD[0] / 2, PAD[1] / 2 - p[:, 1]
    # old blots and a ring, well away from what is pressed into it; damp has yellowed its rim
    r = rng(12)
    for bx, by, R0 in ((432, 66, 7.5), (447, 81, 3.2), (424, 84, 1.8), (62, 300, 4.6), (70, 312, 1.6), (180, 336, 2.4), (468, 318, 3.0)):
        d = np.hypot(x - bx, y - by) + 0.28 * R0 * fbm(p, R0 * 1.4, int(bx), 3)
        A.lay(s * sm(R0 * 1.06, R0 * 0.9, d) * 0.80, INK * 1.4, 0.8)
        A.lay(s * sm(R0 * 1.7, R0, d) * 0.22, INK * 4, 0.85)
    for dx in np.arange(0, 44, 7.0):                                 # somebody dried a pen on it
        A.lay(s * np.exp(-((y - 72 - 0.4 * (x - 352) - 2 * np.sin(dx)) / 0.5) ** 2) * sm(0, 2, x - 352 - dx * 0) * sm(24, 20, x - 352) * (dx == 7) * 0.7, INK * 1.6, 0.8)
    e = np.minimum(np.minimum(x, PAD[0] - x), np.minimum(y, PAD[1] - y))
    A.lay(s * sm(62, 8, e + 22 * n1 + 8 * n2) * 0.55, (0.215, 0.160, 0.090), 0.80)
    A.lay(s * np.exp(-((e - 40 + 20 * n1 + 6 * n2) / 1.8) ** 2) * 0.30, (0.150, 0.100, 0.050), 0.85)
    A.lay(s * sm(24, 6, e + 8 * n1 + 7 * n2) * 0.55, MUD * 1.4, 0.8)
    px = 6.0
    im = pressed(px)
    A.h += s * (read(im, px, x, y) + 0.012 * n3 + 0.020 * n2)        # and nothing of it in the colour
    b = q("board")
    A.lay(b * 1.0, np.array([0.055, 0.022, 0.016], F) * (1 + 0.3 * n2)[:, None], 0.75)
    l = q("leather")
    cr = fbm(p, 3.2, 21, 4, 0.6, 1)
    A.lay(l * 1.0, np.array([0.052, 0.020, 0.013], F) * (1 + 0.35 * n2 + 0.3 * cr)[:, None], 0.62)
    A.h += l * (0.10 * cr + 0.05 * n3)
    A.lay(l * sm(0.10, 0.5, n2 + 0.6 * cr) * 0.5, (0.150, 0.088, 0.050), 0.8)
    A.lay((b | l) * sm(0.7, 0.2, A.ao + 0.1 * n2) * 0.6, MUD * 0.7, 0.7)


# ------------------------------------------------------------------ the report book
PW, PH = 222.0, 284.0                                                # a page
HEAD = "METALLIFEROUS MINES REGULATION ACTS, 1872 AND 1875."
ONE = "I went below on the 2nd inst. with the under-manager, Mr. Pell. The shaft and the main road are in fair order. Timber good as far as the second landing."
TWO = ("Beyond that the ground is wet and the timber is talking. In the east heading the men broke through on Thursday last into open ground. I put a lamp through on a rod and could see neither wall "
       "nor floor. A stone took above four seconds.")
THREE = "There are three such openings that I have seen and in my opinion they are one. Taken with the plan it lies under the whole of"


def page(k, px):
    """Page k as three pictures: print, ink, the ruled lines. k 0: an empty page."""
    W, H = int(PW * px), int(PH * px)
    pr, ink, ln = (np.zeros((H, W), F) for _ in range(3))
    top, em, step = 34.0, 10.4, 15.2
    if k == 1:
        words(pr, px, HEAD, PW / 2, 20, 5.55, gap=0.12, bold=0.08)
        rule(pr, px, 78, PW - 78, 25.5, 0.45)
        words(pr, px, "REPORT OF INSPECTION.", PW / 2, 39, 11.5, gap=0.9, bold=0.12)
        rule(pr, px, 18, PW - 18, 46, 0.9)
        rule(pr, px, 18, PW - 18, 47.6, 0.3)
        for i, (a, b) in enumerate((("Mine", "Low Bank."), ("Owner", "The Graybridge Iron Company, Limited."), ("Inspector", "J. Harker."), ("Date", "2nd to 9th April, 1894."))):
            y = 62 + 15.5 * i
            words(pr, px, a + ":", 20, y, 7.8, anchor="ls", bold=0.08)
            rule(pr, px, 52, PW - 18, y + 1.4, 0.3, 0.8, 1.5)
            script(ink, px, [b], 55, y - 0.6, min(em, 148 / length(b, 1.0)), step, 60 + i)
        rule(pr, px, 18, PW - 18, 117, 0.9)
        top = 134.0
    if k:
        words(pr, px, "(%d)" % k, PW / 2, PH - 9, 6.0)
        t = {1: ONE, 2: TWO, 3: THREE}[k]
        script(ink, px, wrap(t, PW - 47, em), 25, top, em, step, 200 + k)
    for i in range(20):
        y = top + 2.6 + i * step
        if y < PH - 20:
            rule(ln, px, 0, PW, y, 0.22, 0.7)
    return pr, shaky(ink, px, 70 + k), ln


def report(which):
    o = "SM_Under24_Report_" + which

    def make(m):
        # the covers lie flat, the leaves arch over from the back and come down to the edges
        for s in (-1, 1):
            m.box("cover", (s * 115.5, 0, 2.0), (229, 290, 4.0), 1.4, obj=o, dens=0.35)
        m.box("cover", (0, 0, 1.6), (16, 290, 3.0), 1.2, obj=o, dens=0.35)
        t = np.linspace(0, 1, 40)
        for s in (-1, 1):
            thick = 20.0 if (which == "A") == (s > 0) else 21.0
            x = PW * t
            z = 5.0 + thick * (0.42 + 0.58 * np.sin(np.clip(t / 0.30, 0, 1) * math.pi / 2) ** 0.8) * (1 - 0.34 * sm(0.22, 1.0, t))
            arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
            arc *= PW / arc[-1]
            v = np.linspace(-PH / 2, PH / 2, 26)
            Y = np.broadcast_to(v, (40, 26))
            c = np.stack([np.repeat(arc[:, None], 26, 1) * s, Y, 0 * Y], -1).reshape(-1, 3)
            Z = z[:, None] + (0.9 * fbm(c, 75, 5, 3) + 0.4 * fbm(c, 26, 6, 3)).reshape(Y.shape) * sm(0.02, 0.25, t)[:, None]       # wet paper does not lie flat
            Z += 5.0 * sm(0.80, 1.0, t)[:, None] * sm(60, 142, Y) * (s > 0)                                                       # a corner stands up
            X = np.broadcast_to(x[:, None], Y.shape)
            L = np.stack([np.repeat(arc[:, None], 26, 1), Y, 0 * Y + s], -1)
            m.grid("page", np.stack([s * X, Y, Z], -1), np.stack([s * L[..., 0], Y], -1), L, flip=s < 0, obj=o, dens=1.0)
            for j in (0, -1):                                        # what one sees of the other leaves: top, foot and fore-edge
                e = np.stack([s * x, 0 * x + v[j], Z[:, j]], 1)
                m.grid("leaves", np.stack([e * [1, 1, 0] + [0, 0, 4.2], e], 1), np.stack([np.stack([x, 0 * x], 1), np.stack([x, 0 * x + 24], 1)], 1), flip=(j == 0) == (s > 0), obj=o, dens=0.5)
            e = np.stack([0 * v + s * PW, v, Z[-1]], 1)
            m.grid("leaves", np.stack([e * [1, 1, 0] + [0, 0, 4.2], e], 1), np.stack([np.stack([v, 0 * v], 1), np.stack([v, 0 * v + 24], 1)], 1), flip=s < 0, obj=o, dens=0.5)
        if which == "B":                                             # the stub: a finger's breadth of a leaf, cut along a blade that was not held straight
            v = np.linspace(-PH / 2 + 0.5, PH / 2 - 0.5, 60)
            r = np.linspace(0, 1, 7)
            w = 13.0 + 1.6 * np.sin(v / 60) + 0.8 * np.sin(v / 17 + 1) - 2.2 * sm(80, 140, v)
            X = 0.6 + w[None] * r[:, None]
            Z = 14.0 + 15.5 * np.sin(r * 1.35)[:, None] + 0.8 * np.sin(v / 31)[None] * r[:, None]
            Y = np.broadcast_to(v, X.shape)
            for off, fl in ((0.0, False), (-0.35, True)):
                m.grid("stub", np.stack([X, Y, Z + off], -1), np.stack([w[None] * r[:, None], Y], -1), np.stack([X, Y, 0 * X + 1], -1), flip=fl, obj=o, dens=1.0)
        turned_round(m)

    def paint(A):
        p, l, q = A.p, A.l, A.on
        n1, n2, n3 = fbm(p, 120, 1, 4), fbm(p, 24, 2, 5), fbm(p, 2.2, 3, 4)
        A.lay(np.ones(A.k), (0.1, 0.08, 0.06), 0.7)
        px = 9.0
        pg, st = q("page"), q("stub")
        left, right = pg & (l[:, 2] < 0), pg & (l[:, 2] > 0)
        sh = pg | st
        A.lay(sh * 1.0, PAPER * (1 + 0.08 * n1 + 0.06 * n2 + 0.05 * n3)[:, None], 0.44)
        A.h += sh * (0.020 * n3 + 0.030 * n2)
        x = np.where(left, PW - l[:, 0], l[:, 0])                    # from the page's left edge
        y = PH / 2 - l[:, 1]
        e = np.minimum(np.where(left, x, PW - x), np.minimum(y, PH - y))
        # foxed, browned towards its edges, water has been up from the foot of it
        A.lay(sh * sm(40, 2, e + 14 * n1 + 6 * n2) * 0.50, (0.225, 0.150, 0.075), 0.40)
        f1, _, i = G.cells(p * V3(1, 1, 0).astype(F), 21.0, 9)
        A.lay(sh * sm(0.10 + 0.05 * (i % 1.0), 0.04, f1 + 0.03 * n2) * ((i % 1.0) > 0.66) * 0.34, (0.200, 0.110, 0.045), 0.5)
        tide = 40 + 16 * n1 + 5 * n2
        A.lay(sh * sm(2, -22, PH - y - 0 * y - tide) * 0.30, (0.200, 0.150, 0.090), 0.36)
        A.lay(sh * np.exp(-((PH - y - tide) / 1.1) ** 2) * 0.42, (0.150, 0.095, 0.045), 0.45)
        for m_, k in ((left, {"A": 1, "B": 3}[which]), (right, {"A": 2, "B": 0}[which])):
            pr, ink, ln = page(k, px)
            w = np.where(m_)[0]
            t = np.zeros(A.k, F)
            t[w] = read(ln, px, x[w], y[w])
            A.lay(t * 0.42, (0.150, 0.190, 0.230))
            A.lay(m_ * np.exp(-((x - 21) / 0.16) ** 2) * 0.45, (0.290, 0.075, 0.055))
            t[w] = read(pr, px, x[w], y[w])
            A.lay(t * np.clip(0.90 + 0.25 * n3 + 0.12 * n2, 0, 1), (0.024, 0.021, 0.018), 0.55)
            A.h -= 0.018 * t
            t[w] = read(cv2.GaussianBlur(ink, (0, 0), 0.5 * px), px, x[w], y[w])                                                    # the damp has let it bleed a little
            A.lay(t * (0.20 + 0.35 * sm(0.0, 0.5, n1)), (0.200, 0.115, 0.050))
            t[w] = read(ink, px, x[w], y[w])
            A.lay(np.clip(t * 1.45, 0, 1) * np.clip(0.93 + 0.22 * n2 + 0.10 * n3, 0, 1), INK * (1 + 0.35 * n2)[:, None], 0.42)
            A.h -= 0.016 * t
        if which == "B":                                             # the blade went on into the next leaf
            cut = right * np.exp(-((x - 17.0 - 1.2 * np.sin(l[:, 1] / 60) - 0.6 * np.sin(l[:, 1] / 17 + 1)) / 0.16) ** 2) * sm(-120, -90, l[:, 1])
            A.lay(cut * 0.75, (0.045, 0.030, 0.020), 0.7)
            A.h -= cut * 0.12
        # mud where a thumb turned it, at the lower outer corners and nowhere on the words
        th = np.hypot((np.where(left, x, PW - x) - 7) / 1.2, PH - y - 12)
        A.lay(sh * sm(26, 9, th + 5 * n2 + 5 * n1) * 0.60, MUD * 1.2, 0.46)
        A.lay(sh * sm(7, 0, e + 4 * n2) * 0.55, MUD * 1.3, 0.5)
        A.r = np.where(sh, np.clip(0.37 + 0.05 * n1 + 0.03 * n2, 0.32, 0.42), A.r)                                                   # it is wet through: a lamp from the front comes straight back
        lv = q("leaves")
        A.lay(lv * 1.0, PAPER * 0.72 * (1 + 0.20 * np.sin(p[:, 2] * 9.0 + 2 * n2) + 0.10 * n2)[:, None], 0.75)
        A.h += lv * 0.10 * np.sin(p[:, 2] * 9.0 + 2 * n2)
        A.lay(lv * np.clip(0.35 + 0.8 * n2, 0, 1) * 0.6, (0.110, 0.078, 0.045), 0.6)
        c = q("cover")
        cl = np.sin(p[:, 0] * 5.2) * np.sin(p[:, 1] * 5.2)
        A.lay(c * 1.0, np.array([0.030, 0.034, 0.030], F) * (1 + 0.25 * cl + 0.3 * n2)[:, None], 0.72)
        A.h += c * 0.06 * cl
        A.lay(c * sm(0.1, 0.5, n2) * 0.5, MUD, 0.6)
    return make, paint


# ------------------------------------------------------------------ the plan
LINEN = (1250.0, 900.0)


def plan(m, o="SM_Under24_Plan"):
    """Linen on a batten; the origin is the middle of the sheet at the wall (y = 0), it hangs a finger's breadth in front of it."""
    W, H = LINEN
    X, Z = np.meshgrid(np.linspace(-W / 2, W / 2, 60), np.linspace(-H / 2, H / 2, 44), indexing="ij")
    P = np.stack([X, 0 * X, Z], -1).reshape(-1, 3)
    down = (H / 2 - Z) / H
    Y = -(9 + 13 * down * (1 + 0.8 * fbm(P * np.array([1, 1, 0.22], F), 420, 3, 3).reshape(X.shape)) + 3.0 * fbm(P, 210, 4, 3).reshape(X.shape) * down + 26 * sm(0.93, 1.0, down) ** 2 * (0.5 + X / W))
    m.grid("linen", np.stack([X, Y, Z], -1), np.stack([X, Z], -1), np.stack([X, 0 * X, Z], -1), obj=o, dens=1.0)
    m.grid("back", np.stack([X, Y + 0.7, Z], -1), np.stack([X, Z], -1), np.stack([X, 0 * X, Z], -1), flip=True, obj=o, dens=0.08)
    for z in (H / 2 + 6,):
        m.box("batten", (0, -8, z), (W + 44, 16, 36), 3, obj=o, dens=0.8, n=(5, 1, 1))
        m.box("batten", (0, -18.5, z), (W + 44, 5, 34), 1.5, obj=o, dens=0.8, n=(5, 1, 1))
    for x in (-430, 0, 430):
        m.lathe("nail", [(0.01, 3), (4.5, 2.4), (5.2, 0)], 10, rot((1, 0, 0), 90), V3(x, -21, H / 2 + 6), obj=o, dens=1.5)


def draughtsman(px):
    """Black for what stands on the ground, red for what was dug under it, and one mark in pencil. Above the plan, below it a section along the same line."""
    W, H = LINEN
    ims = {k: Image.new("L", (int(W * px), int(H * px)), 0) for k in ("black", "red", "wash", "pink", "pencil")}
    D = {k: ImageDraw.Draw(v) for k, v in ims.items()}
    r = rng(93)

    def pen(k, pts, w=1.0, dash=None, how=255):
        P = np.array(pts, float)
        for a, b in zip(P[:-1], P[1:]):
            n = max(2, int(np.hypot(*(b - a)) / 9))
            q = a + (b - a) * np.linspace(0, 1, n)[:, None]
            q[1:-1] += r.normal(0, 0.10, (n - 2, 2))
            if dash:
                L = np.hypot(*(b - a))
                s = 0.0
                while s < L:
                    u, v = a + (b - a) * s / L, a + (b - a) * min(1, (s + dash * 0.55) / L)
                    D[k].line([tuple(u * px), tuple(v * px)], fill=how, width=max(1, int(w * px)))
                    s += dash
            else:
                D[k].line([tuple(c * px) for c in q], fill=how, width=max(1, int(round(w * px))), joint="curve")

    def text(k, s, x, y, size, face=OLD, gap=0.0, bold=0.0, anchor="ms"):
        f = ImageFont.truetype(face, int(size * px))
        tot = sum(f.getlength(c) + gap * px for c in s) - gap * px
        u = x * px - (tot / 2 if anchor[0] == "m" else 0)
        for c in s:
            D[k].text((u, y * px), c, font=f, fill=255, anchor="l" + anchor[1], stroke_width=int(round(bold * px)))
            u += f.getlength(c) + gap * px

    def poly(k, pts, w=0.9, fill=None):
        if fill:
            D[fill].polygon([tuple(np.array(p) * px) for p in pts], fill=110)
        pen(k, list(pts) + [pts[0]], w)
    for e, w in ((22, 1.6), (28, 0.5)):
        pen("black", [(e, e), (W - e, e), (W - e, H - e), (e, H - e), (e, e)], w)
    text("black", "LOW BANK MINE.", W / 2, 84, 46, gap=5.5, bold=0.8)
    text("black", "PLAN OF WORKINGS, 1893.", W / 2, 122, 26, gap=3.2, bold=0.45)
    pen("black", [(W / 2 - 170, 134), (W / 2 + 170, 134)], 0.7)
    # --- the ground from above
    pen("black", [(70, 236), (500, 228), (980, 224), (1190, 216)], 0.8)
    pen("black", [(70, 262), (500, 254), (980, 250), (1190, 242)], 0.8)
    text("black", "TO GRAYBRIDGE", 130, 254, 11, gap=1.4)
    x = 250.0
    for i in range(17):                                              # the Row, seventeen doors
        w = 23.5
        y0 = 266 - 0.018 * (x - 250)
        poly("black", [(x, y0), (x + w, y0 - 0.4), (x + w, y0 + 38), (x, y0 + 38)], 0.7, "wash")
        x += w + 0.6
    text("black", "LOW BANK ROW", 455, 324, 15, gap=2.6, bold=0.2)
    poly("black", [(770, 262), (826, 261), (826, 330), (770, 331)], 1.0, "wash")
    pen("black", [(798, 268), (798, 290)], 1.2)
    pen("black", [(790, 275), (806, 275)], 1.2)
    text("black", "CHAPEL", 800, 350, 15, gap=2.0, bold=0.2)
    poly("black", [(664, 366), (716, 365), (716, 401), (664, 402)], 1.0, "wash")
    text("black", "OFFICE", 690, 361, 13, gap=1.6, bold=0.2)
    poly("black", [(566, 372), (590, 372), (590, 396), (566, 396)], 1.4)
    pen("black", [(566, 372), (590, 396)], 0.8)
    pen("black", [(590, 372), (566, 396)], 0.8)
    text("black", "SHAFT", 578, 367, 13, gap=1.6, bold=0.2)
    edge = [(874, 268), (1186, 256), (1192, 474), (1010, 486), (880, 470)]
    pen("black", edge + [edge[0]], 1.0, dash=9)
    text("black", "LAND FOR BUILDING", 1034, 330, 19, gap=1.8, bold=0.25)
    text("black", "(CORPORATION)", 1034, 354, 14.5, gap=1.6, bold=0.15)
    for i in range(7):                                               # the lots, as somebody has already ruled them
        pen("black", [(895 + 42 * i, 392 - 1.4 * i), (896 + 42 * i, 462 + 1.2 * i)], 0.35)
    pen("black", [(884, 392), (1188, 380)], 0.35)
    # --- what was dug, three levels one over the other
    c = np.array([578.0, 384.0])
    levels = ((0.0, 1.9, [(-430, -36), (-250, -20), (0, 0), (170, 10), (330, 4)], "1st LEVEL  18 fms.", (926, 690)), (34.0, 1.6, [(-360, 30), (-160, 12), (0, 0), (210, 26), (420, 30)], "2nd LEVEL  31 fms.", (1016, 744)),
              (72.0, 1.6, [(-250, 40), (-90, 20), (0, 0), (190, 34), (398, 44), (560, 40)], "3rd LEVEL  44 fms.", (196, 803)))
    for off, w, road, name, at in levels:
        R = np.array(road, float) + c + [0, off]
        for s in (-3.2, 3.2):
            pen("red", R + [0, s], w * 0.85)
        for a, b in zip(R[:-1], R[1:]):
            for u in np.arange(0.12, 1.0, 34.0 / max(34.0, np.hypot(*(b - a)))):
                p0 = a + (b - a) * u
                for s in (-1, 1):
                    if r.random() < 0.74:
                        le = r.uniform(20, 58)
                        q = p0 + [r.normal(0, 3), s * 3.2]
                        g = q + [r.normal(3, 3), s * le]
                        for k in (-2.3, 2.3):
                            pen("red", [q + [k, 0], g + [k, 0]], 0.8)
                        gw = r.uniform(7, 15)
                        poly("red", [g + [-gw, 0], g + [gw, r.normal(0, 2)], g + [gw * 0.9, s * r.uniform(9, 20)], g + [-gw, s * r.uniform(9, 20)]], 0.55, "pink")
        n = "123"[[34.0, 72.0].index(off) + 1 if off else 0]         # in the plan a figure at each level's end, the words stand in the section
        D["red"].ellipse(tuple((R[0] + [-26, -9]) * px) + tuple((R[0] + [-8, 9]) * px), outline=255, width=max(1, int(0.9 * px)))
        text("red", n, R[0][0] - 17, R[0][1] + 5.2, 14, bold=0.2)
        text("red", name, at[0], at[1], 13.5, gap=0.5, bold=0.25, anchor="ls")
    a, b = np.array([1138.0, 496.0]), np.array([1164.0, 499.0])
    text("red", "EAST HEADING", 1072, 532, 14.5, gap=1.0, bold=0.3)
    t = np.linspace(-1.25, 1.25, 60)                                 # where it ends: nobody knew
    for i in range(0, 60, 3):
        q0, q1 = (np.array([1132 + 44 * math.cos(v), 497 + 34 * math.sin(v)]) for v in (t[i], t[min(59, i + 1)]))
        pen("red", [q0, q1], 1.7)
    q = spline(np.array([[1141, 487], [1143, 474], [1155, 469], [1165, 477], [1161, 489], [1152, 497], [1151, 509]], float), 40)
    for k in range(3):                                               # a pencil went over it more than once
        pen("pencil", q + r.normal(0, 0.8, 2), 1.3)
    D["pencil"].ellipse(tuple(np.array([1149, 518]) * px) + tuple(np.array([1153.5, 522.5]) * px), fill=255)
    # --- the section
    y0 = 628.0
    pen("black", [(60, y0), (330, y0 - 4), (700, y0), (900, y0 - 3), (1190, y0 - 6)], 1.2)
    for i in range(17):
        x = 250 + 24.1 * i
        poly("black", [(x, y0 - 3), (x, y0 - 24), (x + 12, y0 - 34), (x + 23.5, y0 - 24), (x + 23.5, y0 - 3)], 0.6)
    poly("black", [(770, y0 - 2), (770, y0 - 34), (798, y0 - 54), (826, y0 - 34), (826, y0 - 3)], 0.9)
    for a, b in (((572, y0 - 2), (580, y0 - 58)), ((586, y0 - 2), (580, y0 - 58)), ((580, y0 - 58), (650, y0 - 3))):
        pen("black", [a, b], 0.9)
    text("black", "SECTION ON THE LINE OF THE ROW.", 200, y0 - 56, 12.5, gap=1.1, anchor="ls")
    for x in (574, 584):
        pen("red", [(x, y0), (x, y0 + 176)], 1.2)
    for y, x0, x1 in ((y0 + 58, 150, 910), (y0 + 112, 222, 1000), (y0 + 170, 330, 1120)):
        for s in (-3.5, 3.5):
            pen("red", [(x0, y + s + 3), (x1, y + s)], 1.2)
        for x in np.arange(x0 + 20, x1 - 20, 46):
            if abs(x - 578) > 16 and r.random() < 0.6:
                h = r.uniform(9, 26)
                poly("red", [(x, y - 3.5), (x + r.uniform(14, 26), y - 3.5), (x + 18, y - h), (x + 2, y - h * 0.9)], 0.55, "pink")
    for i in range(0, 60, 3):
        q0, q1 = (np.array([1122 + 52 * math.cos(v), y0 + 166 + 40 * math.sin(v)]) for v in (t[i], t[min(59, i + 1)]))
        pen("red", [q0, q1], 1.7)
    # --- north, a scale
    pen("black", [(1128, 210), (1128, 146)], 0.9)
    poly("black", [(1128, 140), (1121, 164), (1135, 164)], 0.7, "black")
    text("black", "N", 1128, 136, 15, bold=0.3)
    for i in range(6):
        poly("black", [(90 + 44 * i, 846), (134 + 44 * i, 846), (134 + 44 * i, 853), (90 + 44 * i, 853)], 0.5, "black" if i % 2 else None)
    text("black", "Scale of Two Chains to One Inch.", 222, 840, 13)
    text("black", "Surveyed for the Graybridge Iron Company, Limited.", 1184 - 200, 852, 13)
    return {k: np.asarray(v, F) / 255 for k, v in ims.items()}


def paint_plan(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 330, 1, 4), fbm(p, 46, 2, 5), fbm(p, 3.0, 3, 3)
    A.lay(np.ones(A.k), (0.10, 0.085, 0.06), 0.8)
    s = q("linen")
    x, y = l[:, 0] + LINEN[0] / 2, LINEN[1] / 2 - l[:, 2]
    weave = np.sin(x * 5.0) * np.sin(y * 5.0)
    A.lay(s * 1.0, np.array([0.430, 0.365, 0.245], F) * (1 + 0.09 * n1 + 0.06 * n2 + 0.05 * n3)[:, None], 0.80)
    A.h += s * (0.05 * weave + 0.10 * n2)
    e = np.minimum(np.minimum(x, LINEN[0] - x), np.minimum(y, LINEN[1] - y))
    # folded once in eight, before it was hung; damp has crept in from the edges and run down from the batten
    for at, v in ((LINEN[0] / 4, x), (LINEN[0] / 2, x), (LINEN[0] * 3 / 4, x), (LINEN[1] / 2, y)):
        d = v - at + 1.5 * n2
        A.lay(s * np.exp(-(d / 7.0) ** 2) * 0.26, (0.200, 0.155, 0.090), 0.85)
        A.h += s * 0.8 * np.exp(-(d / 2.2) ** 2)
    A.lay(s * sm(150, 10, e + 60 * n1 + 20 * n2) * 0.45, (0.215, 0.155, 0.085), 0.78)
    run = fbm(np.stack([x, 0 * x, y * 0.05], 1), 34, 7, 4, 0.6)
    A.lay(s * sm(0.10, 0.5, run + 0.35 * n1) * sm(620, 60, y) * 0.36, (0.165, 0.115, 0.060), 0.72)
    ring = np.abs(e - 78 + 46 * n1 + 9 * n2)
    A.lay(s * np.exp(-(ring / 2.0) ** 2) * 0.32, (0.140, 0.092, 0.048), 0.85)
    px = 3.0
    im = draughtsman(px)
    k = np.where(s)[0]
    w = {}
    for name, v in im.items():
        w[name] = np.zeros(A.k, F)
        w[name][k] = read(cv2.GaussianBlur(v, (0, 0), 0.5), px, x[k], y[k])
    fade = np.clip(0.90 + 0.22 * n2 + 0.10 * n3, 0, 1)
    A.lay(w["wash"] * 0.30, (0.115, 0.105, 0.085))
    A.lay(w["pink"] * 0.55, (0.320, 0.085, 0.060))
    A.lay(np.clip(w["red"] * 1.5, 0, 1) * fade, (0.235, 0.018, 0.012), 0.70)
    A.lay(w["black"] * fade, (0.022, 0.020, 0.018), 0.66)
    A.lay(w["pencil"] * 0.80 * np.clip(0.85 + 0.6 * n3, 0, 1), (0.060, 0.060, 0.064), 0.45)
    A.lay(s * sm(0.44, 0.56, fbm(p, 26, 9, 5, 0.65) + 0.45 * n1) * 0.32, (0.060, 0.055, 0.036), 0.9)
    A.lay(q("back") * 1.0, (0.20, 0.165, 0.105), 0.85)
    b = q("batten")
    g = fbm(np.stack([p[:, 0] / 26, p[:, 1], p[:, 2]], 1), 9, 10, 4, 0.6)
    A.lay(b * 1.0, np.array([0.066, 0.045, 0.027], F) * (1 + 0.5 * g)[:, None], 0.62)
    A.h += b * 0.4 * g
    A.lay(q("nail") * 1.0, np.array([0.080, 0.040, 0.020], F) * (1 + 0.4 * n3)[:, None], 0.7, 0.2)


GROUPS = {"Blotter": (blotter, paint_blotter, 4096, 2048, 30.0, 4000), "ReportA": (*report("A"), 4096, 2048, 24.0, 4000), "ReportB": (*report("B"), 4096, 2048, 24.0, 4000), "Plan": (plan, paint_plan, 4096, 2048, 40.0, 4000)}
