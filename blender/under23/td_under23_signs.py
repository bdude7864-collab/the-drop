"""THE DROP - what is written in Low Bank Row, and the skins of dried mud over it; the gas lamp. td_under23_street.py runs it. Millimetres; a sign's origin is the middle of its back, its face looks to -y
(Unreal's +y). Invented names, all of them."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import td_below22_kit as K
from td_below22_kit import FIRA, F, G, V3, fbm, look_up, rot, sm, spline, tint, unit

K.SLOTS["glass"] = "Glass"
TAU = math.tau
OLD = "/root/.fonts/OldStandard-Regular.ttf"
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MUD = np.array([0.066, 0.052, 0.036], F)
DRY = np.array([0.168, 0.139, 0.102], F)
SIGNS = {"SM_Under23_Sign_Shop": (3600, 500, 38), "SM_Under23_Sign_Row": (950, 200, 16), "SM_Under23_Sign_Notice": (450, 600, 9)}


def front(o, X, Z):
    """How far the face of a sign stands from the wall, without its letters."""
    w, h, t = SIGNS[o]
    e = np.minimum(w / 2 - np.abs(X), h / 2 - np.abs(Z))
    if o.endswith("Shop"):
        return 26 + 12 * sm(37, 33, e) + 3 * sm(8, 0, e) * 0
    if o.endswith("Row"):
        return 9 + 6 * sm(15.5, 12.5, e)
    return 5 + 4 * sm(0, 1, np.clip(e / 60, 0, 1)) - 0.0 * e


def grid(m, part, o, w, h, y, nx, nz, dens, extra=()):
    xs = np.unique(np.concatenate([np.linspace(-w / 2, w / 2, nx)] + [np.array(v) for v in extra[:1]]))
    zs = np.unique(np.concatenate([np.linspace(-h / 2, h / 2, nz)] + [np.array(v) for v in extra[1:]]))
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    m.grid(part, np.stack([X, -y(X, Z), Z], -1), np.stack([X, Z], -1), np.stack([X, 0 * X, Z], -1), obj=o, dens=dens, smooth=48)


def signs(m):
    for o, (w, h, t) in SIGNS.items():
        dens = 1.0 if w > 2000 else 1.7
        part = o.rsplit("_", 1)[1].lower()
        ex = [np.concatenate([s * (w / 2 - np.array(d)) for s in (-1, 1)]) for d in (((33, 37),) * 2 if w > 2000 else ((12.5, 15.5),) * 2)]
        ez = [np.concatenate([s * (h / 2 - np.array(d)) for s in (-1, 1)]) for d in ((33, 37), (12.5, 15.5))[0 if w > 2000 else 1:][:1]]
        grid(m, part, o, w, h, lambda X, Z: front(o, X, Z), 40, 14, dens, (ex[0], ez[0]))
        for s in (-1, 1):                                            # its edges
            Y, Z = np.meshgrid([0, -float(front(o, np.array([w / 2]), np.array([0.0]))[0])], [-h / 2, h / 2], indexing="ij")
            m.grid(part + "e", np.stack([0 * Y + s * w / 2, Y, Z], -1), np.stack([Y, Z], -1), flip=s > 0, obj=o, dens=0.8)
            X, Y = np.meshgrid([-w / 2, w / 2], [0, -float(front(o, np.array([0.0]), np.array([h / 2]))[0])], indexing="ij")
            m.grid(part + "e", np.stack([X, Y, 0 * X + s * h / 2], -1), np.stack([X, Y], -1), flip=s > 0, obj=o, dens=0.8)
        for x, z in [(s * (w / 2 - (90 if w > 2000 else 26)), q * (h / 2 - (18 if w > 2000 else 26))) for s in (-1, 1) for q in ((-1, 1) if h > 300 else (0,))]:
            y = float(front(o, np.array([x]), np.array([z]))[0])
            m.lathe("bolt", [(9, 0), (8.6, 2.2), (5.5, 4.4), (0.01, 5.2)], 14, rot((1, 0, 0), 90), V3(x, -y + 0.4, z), obj=o, dens=2.0)
        # the skin of mud: three millimetres before the face, thicker in the middle, thin and torn at its rim, where it still lies on the frame
        k = o + "_Mud"
        nx, nz = int(w / (16 if w > 2000 else 9)), int(h / (12 if w > 2000 else 9))

        def skin(X, Z, o=o, w=w, h=h):
            P = np.stack([X, 0 * X + w, Z], -1).reshape(-1, 3)
            e = np.minimum(w / 2 - np.abs(X), h / 2 - np.abs(Z))
            a = 2.4 * fbm(P, 150, 3, 4).reshape(X.shape) + 1.3 * fbm(P, 30, 4, 3).reshape(X.shape)
            return front(o, X, Z) + 3.0 + np.maximum(1.4 + a, 0.0) * sm(0, 40, e) - 2.7 * sm(14, 1, e)
        d = 5.0 if w > 2000 else 2.5
        grid(m, "skin", k, w - 2 * d, h - 2 * d, skin, nx, nz, 1.0 if w > 2000 else 1.5)
        W, H = w / 2 - d, h / 2 - d
        for s in (-1, 1):                                            # and its broken rim
            z = np.linspace(-H, H, nz)
            y = skin(0 * z + s * W, z)
            m.grid("skin", np.stack([np.stack([0 * z + s * W, -(y - 3.4), z], 1), np.stack([0 * z + s * W, -y, z], 1)]), np.stack([np.stack([0 * z, z], 1), np.stack([0 * z + 4, z], 1)]), flip=s > 0, obj=k, dens=0.8)
            x = np.linspace(-W, W, nx)
            y = skin(x, 0 * x + s * H)
            m.grid("skin", np.stack([np.stack([x, -(y - 3.4), 0 * x + s * H], 1), np.stack([x, -y, 0 * x + s * H], 1)], 1), np.stack([np.stack([x, 0 * x], 1), np.stack([x, 0 * x + 4], 1)], 1), flip=s > 0, obj=k, dens=0.8)


def picture(o, px):
    """Its lettering, as three masks: letters, their shade, lines."""
    w, h, _ = SIGNS[o]
    im = Image.new("RGB", (int(w * px), int(h * px)), (0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (w * px / 2, h * px / 2)

    def words(t, x, y, size, face, fill, wide=0, gap=0.0):
        f = ImageFont.truetype(face, int(size * px))
        total = sum(d.textlength(k, font=f) + gap * px for k in t) - gap * px
        x = c[0] + x * px - total / 2
        for k in t:
            d.text((x, c[1] + y * px), k, font=f, fill=fill, anchor="ls", stroke_width=int(wide * px), stroke_fill=fill)
            x += d.textlength(k, font=f) + gap * px
    if o.endswith("Shop"):
        for dx, dy, col in ((9, 11, (0, 255, 0)), (0, 0, (255, 0, 0))):
            words("T. WEBB", -958 + dx, 94 + dy, 278, OLD, col, 4.5, 11)
            words("PROVISIONS", 772 + dx, 94 + dy, 278, OLD, col, 4.5, 8)
        d.rounded_rectangle((58 * px, 58 * px, (w - 58) * px, (h - 58) * px), 26 * px, outline=(0, 0, 255), width=int(5 * px))
    elif o.endswith("Row"):
        words("LOW BANK ROW", 0, 37, 104, FIRA % "SemiBold", (255, 0, 0), 0.6, 9)
    else:
        words("NO", 0, -170, 128, ANTON, (255, 0, 0), 0, 5)
        words("NAKED", 0, -45, 128, ANTON, (255, 0, 0), 0, 5)
        words("LIGHTS", 0, 80, 128, ANTON, (255, 0, 0), 0, 5)
        words("BY ORDER", 0, 170, 62, OLD, (0, 255, 0), 1.0, 4)
        words("G. I. Co.", 0, 238, 50, OLD, (0, 255, 0), 0.8, 3)
        d.rectangle((16 * px, 16 * px, (w - 16) * px, (h - 16) * px), outline=(0, 0, 255), width=int(4 * px))
    return np.asarray(im, F) / 255


def paint_signs(A):
    p, l, q = A.p, A.l, A.on
    shift = A._obj.astype(F) * 4111.0
    P = p + np.stack([shift, 0 * shift, 0 * shift], 1)
    n1, n2, n3 = fbm(P, 260, 1, 4), fbm(P, 46, 2, 5), fbm(P, 6.5, 3, 4)
    A.lay(np.ones(A.k), (0.05, 0.045, 0.04), 0.6)
    lin = lambda v: np.where(v <= 0.5, v, v)                          # noqa: E731
    for o, (w, h, _) in SIGNS.items():
        part = o.rsplit("_", 1)[1].lower()
        px = 2.0 if w > 2000 else 3.0
        im = picture(o, px)
        k = np.where(q(part))[0]
        t = look_up(im, (p[k, 0] + w / 2) * px, (h / 2 - p[k, 2]) * px)
        a, b, c = (np.zeros(A.k, F) for _ in range(3))
        a[k], b[k], c[k] = (np.clip(lin(t[:, i]) ** (1 / 2.2), 0, 1) for i in range(3))
        f = q(part, part + "e")
        if part == "shop":                                           # a signwriter's work: black-green ground, ochre letters with a red shade, a line round them; all of it crazed
            g = fbm(P * V3(0.045, 1, 1).astype(F), 8, 5, 4, 0.6)
            A.lay(f * 1.0, np.array([0.013, 0.020, 0.016], F) * (1 + 0.3 * n1 + 0.2 * n2)[:, None], 0.26 + 0.08 * n2)
            A.lay(b * 0.95, np.array([0.150, 0.022, 0.014], F), 0.34)
            A.lay(c * 0.85, np.array([0.34, 0.235, 0.085], F), 0.36)
            A.lay(a * 0.98, np.array([0.50, 0.385, 0.185], F) * (1 + 0.12 * n1 + 0.10 * g)[:, None], 0.36)
            A.h += f * (0.35 * g + 0.5 * a)
            crk = fbm(P * V3(0.25, 1, 1).astype(F), 16, 6, 5, 0.6, 1)
            A.lay(f * sm(0.42, 0.58, crk) * 0.75, (0.010, 0.008, 0.006), 0.6)
            A.h -= f * 0.8 * sm(0.42, 0.58, crk)
            off = f * sm(0.40, 0.44, 0.62 * fbm(P, 120, 7, 6, 0.62) + 0.22 * crk)
            A.lay(off, np.array([0.050, 0.038, 0.027], F) * (1 + 0.5 * g)[:, None], 0.46)
            A.h -= off * 0.9
        elif part == "row":                                          # cast iron: the letters stand proud of it, white once
            A.lay(f * 1.0, np.array([0.020, 0.021, 0.023], F) * (1 + 0.3 * n2)[:, None], 0.36)
            rim = q(part) * (np.minimum(w / 2 - np.abs(p[:, 0]), h / 2 - np.abs(p[:, 2])) < 14)
            A.lay(np.maximum(a, rim) * 0.96, np.array([0.46, 0.44, 0.38], F) * (1 + 0.14 * n1)[:, None], 0.38)
            A.h += 3.4 * A.blur(a, 1.6) + f * 0.35 * n3
            rust = f * sm(0.10, 0.42, n1 + 0.7 * n2)
            A.lay(rust * 0.85, np.array([0.130, 0.052, 0.020], F) * (1 + 0.5 * n3)[:, None], 0.62, 0.1)
            A.h += rust * 0.6 * n3
        else:                                                        # enamel on sheet iron, chipped round its bolts
            A.lay(f * 1.0, np.array([0.50, 0.485, 0.42], F) * (1 + 0.08 * n1)[:, None], 0.18)
            A.lay(a, (0.200, 0.020, 0.016), 0.18)
            A.lay(np.maximum(b, c), (0.016, 0.017, 0.022), 0.18)
            e = np.minimum(w / 2 - np.abs(p[:, 0]), h / 2 - np.abs(p[:, 2]))
            r = np.min([np.hypot(p[:, 0] - x * (w / 2 - 26), p[:, 2] - z * (h / 2 - 26)) for x in (-1, 1) for z in (-1, 1)], 0)
            chip = f * sm(0.0, 1.4, np.maximum(sm(34, 12, r), 0.8 * sm(16, 2, e)) * 2.2 + 1.4 * n2 + 0.5 * n1 - 0.95)
            chip = sm(0.45, 0.55, chip)
            A.lay(chip, np.array([0.060, 0.026, 0.013], F) * (1 + 0.4 * n3)[:, None], 0.6, 0.1)
            A.h -= chip * 0.7
            run = f * np.exp(-((np.abs(p[:, 0]) - (w / 2 - 26) + 3 * n2) / 7) ** 2) * sm(-h * 0.45, h * 0.40, p[:, 2]) * 0.55
            A.lay(run, (0.165, 0.078, 0.032), 0.4)
    # what a wipe with a sleeve leaves: a thin brown film, more of it in the corners
    bo = q("shop", "row", "notice", "shope", "rowe", "noticee")
    wipe = fbm(P * V3(0.10, 1, 1).astype(F) @ rot((0, 1, 0), 12).astype(F), 34, 9, 4, 0.6)
    A.lay(bo * np.clip(0.30 + 0.40 * n1 + 0.45 * wipe, 0, 1) * 0.50, MUD, 0.30)
    A.lay(bo * sm(0.80, 0.35, A.ao + 0.1 * n2) * 0.75, MUD * 0.9, 0.42)
    A.lay(q("bolt") * 1.0, np.array([0.105, 0.045, 0.020], F) * (1 + 0.5 * n3)[:, None], 0.55, 0.3)
    # the skin: dried in plates, their rims lifted, darker where it is still damp, with what dripped
    s = q("skin")
    bend = np.stack([fbm(P, 90, 11, 5, 0.6), 0 * n1, fbm(P, 90, 12, 5, 0.6)], 1)
    f1, f2, i = G.cells(P * V3(1, 0, 1).astype(F) + 34 * bend, 132.0, 13)
    g1, g2, j = G.cells(P * V3(1, 0, 1).astype(F) + 15 * bend, 41.0, 14)
    damp = sm(-0.45, 0.30, n1 + 0.45 * n2 - 0.0004 * p[:, 2])
    open_ = sm(-0.30, 0.30, fbm(P, 210, 16, 3) + 0.25 - 0.45 * damp)                                        # it cracks where it could dry first; elsewhere it is still one piece
    big, small = sm(0.030, 0.006, f2 - f1) * np.clip(0.25 + open_, 0, 1), sm(0.042, 0.010, g2 - g1) * open_ * sm(-0.25, 0.25, n1 + 0.7 * n2)
    skin_ = np.array([0.122, 0.099, 0.070], F)
    A.lay(s * 1.0, (skin_[None] + (MUD * 0.80 - skin_)[None] * damp[:, None]) * (0.92 + 0.24 * n2 + 0.18 * n3 + 0.10 * ((j % 1.0) - 0.5) * open_)[:, None], 0.78 - 0.46 * damp)
    A.h += s * (0.9 * sm(0.22, 0.03, f2 - f1) * open_ * (1 - big) - 2.2 * big - 0.9 * small + 1.5 * n2 + 0.6 * n3 + 1.2 * n1)
    A.lay(s * np.maximum(big, 0.75 * small) * 0.9, (0.018, 0.014, 0.010), 0.6)
    d = fbm(P * V3(1, 0, 0.06).astype(F), 22, 15, 4, 0.6)
    A.lay(s * sm(0.18, 0.5, d) * 0.45, MUD * 0.75, 0.30)


# ------------------------------------------------------------------ 5. the gas lamp
def lamp(m, o="SM_Under23_Lamp"):
    """A wall plate, two bars with a scroll between them, and a lantern of four panes on the end: 700 mm from the wall to its middle... its far edge at 0.7 m."""
    C = 565.0                                                        # the lantern's middle
    y = lambda v: -np.asarray(v, float)                              # noqa: E731   Unreal's +y
    m.box("iron", (0, -7, 0), (92, 14, 380), 4, obj=o, dens=1.2)
    for z in (-150, 150):
        m.lathe("iron", [(15, 0), (14, 5), (8, 9), (0.01, 10)], 12, rot((1, 0, 0), 90), V3(0, -13, z), obj=o, dens=1.4)
    t = np.linspace(0, 1, 26)[:, None]
    m.tube("iron", V3(0, -12, 118) + (V3(0, -C, 118) - V3(0, -12, 118)) * t, 11, 4, obj=o, dens=1.0, twist=0.0)
    m.tube("pipe", spline(np.array([[14, -10, 150], [14, -120, 152], [12, -C + 70, 150], [0, -C, 152], [0, -C, 210]]), 40), 7.5, 10, obj=o, dens=1.0)
    a = np.linspace(0, 1, 60)                                        # the brace, and the scrolls it ends in
    m.tube("iron", np.stack([0 * a, y(16 + 430 * np.sin(a * math.pi / 2) ** 1.15), -142 + 252 * (1 - np.cos(a * math.pi / 2)) ** 0.9], 1), 9, 6, obj=o, dens=1.0)

    def scroll(c, r, turns, start, hand, thick):
        q = np.linspace(0, 1, 64)
        th = start + hand * q * turns * TAU
        rr = r * (1 - 0.82 * q)
        m.tube("iron", np.stack([0 * q, y(c[0] + rr * np.cos(th)), c[1] + rr * np.sin(th)], 1), thick * (1 - 0.35 * q), 7, obj=o, dens=1.0)
    scroll((150, 30), 78, 1.55, -0.6, 1, 7)
    scroll((330, 74), 42, 1.4, 2.6, -1, 6)
    scroll((478, 92), 24, 1.2, 0.2, 1, 5)
    # a boss under the lantern, a tap with two chains to light it by
    m.lathe("iron", [(0.01, 60), (12, 66), (20, 84), (13, 102), (24, 118), (46, 132), (58, 140), (58, 150), (0.01, 152)], 20, at=(0, -C, 0), obj=o, dens=1.0)
    m.tube("brassy", [[-26, -C + 70, 150], [26, -C + 70, 150]], 5, 10, obj=o, dens=1.4)
    m.tube("brassy", [[0, -C + 70, 138], [0, -C + 70, 164]], 9, 12, obj=o, dens=1.4)
    for s in (-1, 1):
        m.tube("chain", [[s * 24, -C + 70, 150], [s * 25, -C + 70, 60], [s * 24, -C + 72, -20 - 24 * s]], 1.6, 6, obj=o, dens=1.0)
    # the lantern: wider above than below
    z0, z1, w0, w1 = 152.0, 452.0, 84.0, 134.0
    for s in (-1, 1):
        for k in (-1, 1):
            m.tube("iron", [[s * w0, -C + k * w0, z0], [s * w1, -C + k * w1, z1]], 6.5, 4, obj=o, dens=1.0)
    for z, w in ((z0, w0), (z1, w1)):
        for s in (-1, 1):
            m.box("iron", (0, -C + s * w, z), (2 * w + 14, 13, 13), 2, obj=o, dens=1.0)
            m.box("iron", (s * w, -C, z), (13, 2 * w + 14, 13), 2, obj=o, dens=1.0)
    u, v = np.meshgrid(np.linspace(-1, 1, 6), np.linspace(0, 1, 6), indexing="ij")
    for k in range(4):
        w = (w0 + (w1 - w0) * v) - 1.0
        P = np.stack([u * (w - 4), -w, z0 + 6 + (z1 - z0 - 12) * v], -1) @ rot((0, 0, 1), 90 * k).T + V3(0, -C, 0)
        m.grid("glass", P, np.stack([u * 120, v * 300], -1), np.stack([u * 120, 0 * u + k, v * 300], -1), obj=o, dens=1.2)
    # its roof: four slopes of sheet, a collar, a chimney with a lid
    top, W = 545.0, 150.0
    for k in range(4):
        w = W + (46 - W) * v
        P = np.stack([u * w, -w, z1 + 6 + (top - z1) * (v ** 0.82)], -1) @ rot((0, 0, 1), 90 * k).T + V3(0, -C, 0)
        m.grid("roof", P, np.stack([u * W, v * 150], -1), obj=o, dens=1.0, smooth=40)
        m.grid("roof", (np.stack([u * w, -w + 1.0, z1 + 5 + (top - z1) * (v ** 0.82)], -1) @ rot((0, 0, 1), 90 * k).T + V3(0, -C, 0)), np.stack([u * W, v * 150], -1), flip=True, obj=o, dens=0.4, smooth=40)
    m.lathe("roof", [(48, top + 2), (50, top + 12), (40, top + 18), (38, top + 58), (56, top + 64), (54, top + 74), (22, top + 92), (12, top + 98), (13, top + 112), (0.01, top + 120)], 22, at=(0, -C, 0), obj=o, dens=1.0)
    # inside: the pipe, a burner like a fish's tail, the tray it stands on
    m.box("iron", (0, -C, z0 + 1), (2 * w0, 2 * w0, 4), 1, obj=o, dens=0.8)
    m.tube("brassy", [[0, -C, z0], [0, -C, z0 + 128]], 6, 10, obj=o, dens=1.2)
    m.box("burner", (0, -C, z0 + 136), (22, 7, 18), 2, obj=o, dens=1.6)


def paint_lamp(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 120, 1, 4), fbm(p, 26, 2, 5), fbm(p, 4, 3, 4)
    A.lay(np.ones(A.k), np.array([0.030, 0.027, 0.025], F) * (1 + 0.3 * n2)[:, None], 0.42, 0.25)
    ir = q("iron", "pipe", "chain", "roof")
    paint_ = ir * sm(0.30, 0.05, n2 + 0.5 * n1)
    A.lay(paint_ * 0.8, (0.018, 0.025, 0.021), 0.30, 0.0)                                                  # black-green paint, as thick as tar
    rust = ir * sm(0.02, 0.36, n2 + 0.45 * n1 + 0.2 * n3)
    A.lay(rust * 0.88, np.array([0.125, 0.050, 0.020], F) * (1 + 0.55 * n3 + 0.2 * n1)[:, None], 0.60, 0.05)
    A.h += rust * (0.7 * n3 + 0.4)
    ro = q("roof")
    A.lay(ro * sm(-0.1, 0.35, n1 + 0.4 * n2) * 0.7, np.array([0.055, 0.105, 0.082], F) * (1 + 0.3 * n3)[:, None], 0.62, 0.05)     # copper, once
    br = q("brassy", "burner")
    A.lay(br * 1.0, np.array([0.20, 0.135, 0.050], F) * (1 + 0.3 * n2)[:, None], 0.40, 0.8)
    A.lay(br * sm(-0.2, 0.4, n2) * 0.7, (0.050, 0.060, 0.042), 0.62, 0.2)
    gl = q("glass")
    down = fbm(np.stack([l[:, 0] + 700 * l[:, 1], 0 * l[:, 0], l[:, 2] * 0.06], 1), 15, 4, 4, 0.6)
    cover = np.clip(0.16 + 0.22 * sm(-0.3, 0.5, n1) + 0.45 * sm(0.10, 0.45, down) + 0.55 * sm(70, 0, l[:, 2] + 30 * n2) + 0.3 * sm(104, 122, np.abs(l[:, 0])), 0, 0.94)
    A.lay(gl * 1.0, (0.030, 0.034, 0.030), 0.08)
    A.lay(gl * np.clip(cover * 1.3 - 0.16, 0, 1), DRY * (0.7 + 0.3 * n2)[:, None], 0.60)
    A.a = np.where(gl, cover, 1.0).astype(F)
    A.lay((~gl) * sm(0.45, 0.95, A.n[:, 2]) * np.clip(0.5 + 0.6 * n2, 0, 1) * 0.85, MUD, 0.38)
    A.lay((~gl) * sm(0.70, 0.25, A.ao + 0.15 * n2) * 0.7, MUD * 0.7, 0.45)
    A.lay((~gl) * np.clip(0.18 + 0.5 * n1 + 0.4 * n2, 0, 1) * 0.5, DRY * 0.5, 0.6)


GROUPS = {"Signs": (signs, paint_signs, 4096, 2048, 40.0, 4000), "Lamp": (lamp, paint_lamp, 2048, 2048, 120.0, 900)}
