"""THE DROP - mission 3.1: the iron plate over the shaft in its two halves, and the ring in the west wall. td_crypt31_gear.py runs it. Millimetres; Unreal's +y is -y here."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from td_below22_kit import F, V3, fbm, rot, sm, strap
from td_garage_lib import cells
from td_under24_paper import read

rng = np.random.default_rng
TAU, PI = math.tau, math.pi
SLAB = "/usr/share/fonts/truetype/google-fonts/ofl/bitter/Bitter-%s.ttf"
RUST = np.array([0.062, 0.036, 0.022], F)
SOOT = np.array([0.0125, 0.0115, 0.0100], F)
PX, RIM, GAP = 2.0, 798.0, 2.2


# ------------------------------------------------------------------ the plate
def cast(im, ch, size, x, y, turn):
    """One letter with its middle at a place, turned with the clock."""
    import glob
    face = sorted(glob.glob("/usr/share/fonts/truetype/google-fonts/ofl/bitter/*.ttf"))
    f = ImageFont.truetype(face[0], int(size * PX))
    if hasattr(f, "set_variation_by_axes"):
        try:
            f.set_variation_by_axes([800])
        except OSError:
            pass
    n = int(size * 1.9 * PX)
    g = Image.new("L", (n, n), 0)
    ImageDraw.Draw(g).text((n / 2, n / 2 + 0.33 * size * PX), ch, font=f, fill=255, anchor="ms")
    g = np.asarray(g.rotate(-turn, Image.BICUBIC), F) / 255
    i, j = int(round(y * PX - n / 2)), int(round(x * PX - n / 2))
    im[i:i + n, j:j + n] = np.maximum(im[i:i + n, j:j + n], g)
    return f.getlength(ch) / PX


def relief_images():
    """As one sees it who stands to the west: to the right is Unreal's +y, up is +x. The letters, and all that stands up besides, in millimetres."""
    import cv2
    N = int(1640 * PX)
    let = np.zeros((N, N), F)
    for text, mid, top, gap in (("GRAYBRIDGE", -55.0, True, 1.0), ("IRONSTONE", 54.0, True, 1.6), ("CO.", -34.0, False, 2.0), ("1893", 33.0, False, 2.4)):
        R, size = 664.0, 138.0
        wide = []
        dummy = np.zeros((N, N), F)
        for ch in text:
            wide.append(cast(dummy, ch, size, 820, 820, 0.0))
        step = [math.degrees(w / R) + gap for w in wide]
        a = mid - (sum(step) - gap) / 2 * (1 if top else 1)
        for ch, s in zip(text, step):
            e = math.radians(a + (s - gap) / 2)
            if top:
                cast(let, ch, size, 820 + R * math.sin(e), 820 - R * math.cos(e), math.degrees(e))
            else:
                cast(let, ch, size, 820 + R * math.sin(e), 820 + R * math.cos(e), -math.degrees(e))
            a += s
    y, x = np.mgrid[0:N, 0:N].astype(F) / PX - 820.0
    r = np.hypot(x, y)
    more = 3.2 * sm(757, 762, r) + 2.6 * np.exp(-((r - 556) / 5.0) ** 2)                                                              # a border and a bead
    u, v = (x + y) / 62.0, (x - y) / 62.0                            # a tread of short bars, crosswise
    iu, iv = np.floor(u), np.floor(v)
    a, b = (u - iu - 0.5) * 62.0, (v - iv - 0.5) * 62.0
    odd = np.mod(iu + iv, 2) < 1
    a, b = np.where(odd, a, b), np.where(odd, b, a)
    q = np.hypot(np.maximum(np.abs(a) - 15.0, 0), b) - 5.2
    keep = sm(536, 528, r) * sm(88, 94, np.minimum(np.hypot(x - 390, y - 350), np.hypot(x + 390, y - 350))) * (1 - (np.abs(np.abs(x) - 150) < 42) * (y < -300))
    more = more + 2.8 * sm(1.6, -1.6, q) * keep
    more = more - 5.0 * sm(80, 72, np.minimum(np.hypot(x - 390, y - 350), np.hypot(x + 390, y - 350)))                                # where the lifting rings lie
    return cv2.GaussianBlur(let, (0, 0), 1.3 * PX * 0.5), cv2.GaussianBlur(more, (0, 0), 1.0)


IMAGES = {}


def relief(lx, ly):
    """lx, ly: a place on the plate, from the hinge line, in the script's frame."""
    if not IMAGES:
        IMAGES["let"], IMAGES["more"] = relief_images()
    x, y = np.asarray(lx).ravel(), np.asarray(ly).ravel()
    a, b = -y + 820.0, 820.0 - (x + 800.0)
    return read(IMAGES["let"], PX, a, b).reshape(np.shape(lx)), read((IMAGES["more"] + 8.0) / 16.0, PX, a, b).reshape(np.shape(lx)) * 16.0 - 8.0


def half(m, s, o):
    """One half: s = 1 is the one at Unreal's -y. The origin is the middle of the hinge line at the plate's edge, in the middle of its thickness; it lies to -x, so that a pitch of -104 degrees opens it."""
    k = dict(obj=o)
    r_, a = np.linspace(0, RIM, 126), np.linspace(0, PI, 351)
    R_, A_ = np.meshgrid(r_, a, indexing="ij")
    x, y = -800 + R_ * np.cos(A_), s * np.maximum(R_ * np.sin(A_), GAP)
    let, more = relief(x, y)
    P = np.stack([x, y, 9.0 + 5.2 * let + more + 1.3 * fbm(np.stack([x, y, 0 * x], -1).reshape(-1, 3), 210, 3, 3).reshape(x.shape)], -1)
    lie = np.stack([x, y, 0 * x], -1)
    m.grid("top", P, np.stack([x, s * y], -1) * [1, s], lie, flip=s < 0, dens=1.0, smooth=35, **k)
    Q = np.stack([x, y, -13.0 + 0 * x], -1)[::7, ::7]
    m.grid("under", Q, np.stack([x, y], -1)[::7, ::7] * [-1, 1], lie[::7, ::7], flip=s > 0, dens=0.55, **k)
    e = P[-1]
    rim = np.stack([e, np.column_stack([e[:, :2], e[:, 2] - 2]), np.column_stack([e[:, :2], np.full(len(e), -11.0)]), np.column_stack([-800 + (e[:, :2] + [800, 0])[:, 0] * 0.997, e[:, 1] * 0.997, np.full(len(e), -13.0)])], 0)
    m.grid("rim", rim.transpose(1, 0, 2), np.stack([np.broadcast_to((a * RIM)[:, None], (351, 4)), np.broadcast_to(np.array([0.0, 2, 22, 25])[None], (351, 4))], -1), None, flip=s < 0, dens=0.8, **k)
    c = np.concatenate([P[::-1, 0], P[1:, -1]])                      # the long edge in the middle, from the hinge to the west
    c = c[np.argsort(-c[:, 0])]
    cut = np.stack([c, np.column_stack([c[:, :2], np.full(len(c), -13.0)])], 1)
    m.grid("rim", cut, np.stack([np.broadcast_to(c[:, None, 0], (len(c), 2)), np.broadcast_to(np.array([0.0, 24])[None], (len(c), 2))], -1), None, flip=s > 0, dens=0.8, **k)
    for r0, r1, ang in ((90, 700, 20), (90, 700, 58), (90, 700, 96), (90, 700, 134)):                                                # ribs cast under it
        t = math.radians(ang)
        mid, d = (r0 + r1) / 2, V3(math.cos(t), s * math.sin(t), 0)
        m.box("under", (0, 0, 0), (r1 - r0, 15, 34), 3.0, rot((0, 0, 1), s * ang), at=V3(-800, 0, -29) + d * mid, dens=0.5, skip=("z",), n=(8, 1, 1), **k)
    for r0 in (250, 520):
        q = np.linspace(0.14, PI - 0.14, 40)
        X = np.stack([-800 + r0 * np.cos(q), s * r0 * np.sin(q), np.full(40, -26.0)], 1)
        strap(m, o, "under", X, np.stack([np.cos(q), s * np.sin(q), 0 * q], 1), 14.0, 27.0, 0.5)
    # a strap hinge, and the knuckle on the hinge line
    y0 = s * 150.0
    w = np.linspace(-452, -14, 12)
    wide = np.interp(w, [-452, -410, -60, -14], [30, 46, 62, 62])
    strap(m, o, "strap", np.stack([w, 0 * w + y0, 0 * w + 14.5], 1), (0, 1, 0), wide, 9.0, 1.1)
    m.tube("strap", [[0, y0 - 31, 0], [0, y0 + 31, 0]], 11.5, 24, dens=1.1, **k)
    strap(m, o, "strap", np.array([[-22.0, y0, 14.0], [-12, y0, 13.5], [-4, y0, 10.8], [3, y0, 8.6]]), (0, 1, 0), 62.0, 7.0, 1.0)
    for x_ in (-70, -180, -290, -400):
        m.lathe("bolt", [(13, 18.6), (13.5, 20.5), (11.5, 24.5), (6.5, 27), (0.01, 27.6)], 20, np.eye(3), V3(x_, y0, 0), dens=1.3, **k)
    # the ring one lifts it by, lying in its hollow
    c = V3(-1150, s * 390, 0)
    q = np.linspace(0, TAU, 57)
    m.tube("ring", np.stack([c[0] + 8 + 50 * np.cos(q), c[1] + 50 * np.sin(q), 14.0 + 3.0 * np.cos(q - 0.4)], 1), 8.2, 16, caps=False, dens=1.4, **k)
    q = np.linspace(0, PI, 15)
    m.tube("ring", np.stack([c[0] + 58 + 0 * q, c[1] + 17 * np.cos(q), 3.0 + 25 * np.sin(q)], 1), 7.0, 14, dens=1.3, **k)


def plates(m):
    half(m, 1, "SM_Crypt31_Plate_A")
    half(m, -1, "SM_Crypt31_Plate_B")


def paint_plate(A):
    p, l, q = A.p, A.l, A.on
    side = A.of("SM_Crypt31_Plate_B") * 5000.0
    Q = np.stack([p[:, 0], p[:, 1] + side, p[:, 2]], 1).astype(F)
    n1, n2, n3 = fbm(Q, 260, 1, 4), fbm(Q, 42, 2, 5), fbm(Q, 5.0, 3, 4)
    A.lay(np.ones(A.k), RUST * 0.95 * (1 + 0.22 * n1 + 0.26 * n2 + 0.24 * n3)[:, None], 0.80, 0.08)
    A.h += 0.7 * n2 + 0.45 * n3
    A.lay(sm(0.05, 0.42, n2 + 0.4 * n1) * 0.65, np.array([0.030, 0.021, 0.016], F) * (1 + 0.2 * n3)[:, None], 0.72, 0.12)
    A.lay(sm(0.30, 0.50, fbm(Q, 26, 5, 5, 0.6)) * 0.5, np.array([0.092, 0.049, 0.026], F), 0.9, 0.0)
    pock = cells(Q, 13.0, 7)[0]                                      # rust has eaten small pits
    A.h -= 0.9 * sm(0.30, 0.12, pock) * sm(-0.1, 0.3, n1)
    t = q("top")
    let, more = np.zeros(A.k, F), np.zeros(A.k, F)
    k = np.where(t)[0]
    let[k], more[k] = relief(l[k, 0], l[k, 1])
    A.h += t * (2.4 * let + 1.4 * np.clip(more, -8, 8))              # the mesh carries the rest
    west = -(l[:, 0] + 800)
    feet = np.clip(0.55 * np.exp(-((west - 420) / 330) ** 2 - (np.abs(l[:, 1]) / 460) ** 2) + 0.40 * np.exp(-((np.hypot(l[:, 0] + 800, l[:, 1]) - 720) / 90) ** 2) + 0.35 * n1, 0, 1)      # round its edge, and where one steps on it from the nave
    high = np.clip(np.maximum(let, sm(1.2, 2.6, more)), 0, 1)
    worn = t * high * np.clip(feet * 1.6 + 0.35 * n2 + 0.12, 0, 1)
    A.lay(worn * 0.85, np.array([0.185, 0.178, 0.168], F) * (1 + 0.10 * n2 + 0.10 * n3)[:, None], 0.40, 0.45)
    A.lay(t * (1 - high) * feet * sm(-0.1, 0.4, n2) * 0.45, (0.092, 0.084, 0.075), 0.52, 0.3)
    A.lay(t * sm(0.9, 0.1, high) * np.clip(0.30 + 0.6 * n1 + 0.3 * n2 - 0.5 * feet, 0, 1) * 0.55, np.array([0.062, 0.052, 0.040], F) * (1 + 0.3 * n3)[:, None], 0.94, 0.0)       # dirt between the letters
    ir = q("strap", "bolt", "ring")
    prow = A.rays(14, 6.0, True)
    A.lay(ir * sm(0.60, 0.30, prow) * np.clip(0.5 + 1.2 * n2, 0, 1) * 0.65, (0.160, 0.150, 0.138), 0.45, 0.4)
    A.lay(q("ring") * sm(-0.2, 0.4, n2) * 0.45, (0.175, 0.165, 0.152), 0.42, 0.45)
    u = q("under", "rim")
    A.lay(u * np.clip(0.80 + 0.4 * n1, 0, 1), SOOT * (1 + 0.4 * n3)[:, None], 0.90, 0.0)                    # a hundred years over a chimney
    run = u * sm(0.18, 0.40, fbm(Q, 34, 9, 4)) * sm(0.0, 0.4, n1)
    A.lay(run * 0.5, (0.040, 0.030, 0.022), 0.45, 0.0)
    A.lay(sm(0.55, 0.15, A.ao) * 0.7, (0.020, 0.016, 0.012), 0.92, 0.0)
    A.r = np.clip(A.r, 0.34, 1)


# ------------------------------------------------------------------ the ring in the wall
def wall_ring(m, o="SM_Crypt31_WallRing"):
    """The origin is in the wall, x looks out of it. A plate, a staple, and a ring that has rusted to half its thickness where it hangs."""
    k = dict(obj=o)
    r = rng(4)

    def eaten(P):
        n = fbm(P, 24, 3, 4).reshape(-1, 1) if P.ndim == 2 else fbm(P.reshape(-1, 3), 24, 3, 4).reshape(P.shape[:-1] + (1,))
        return P + np.concatenate([2.2 * n, 4.0 * n * np.sign(P[..., 1:2]), 4.0 * n * np.sign(P[..., 2:3])], -1)
    m.box("plate", (6, 0, 0), (12, 104, 112), 3.0, n=(1, 12, 13), deform=eaten, dens=1.0, skip=("-x",), **k)
    for y, z in ((-36, 38), (36, 38), (-36, -39), (36, -39)):
        m.lathe("plate", [(12.5, 9), (12.0, 14), (9.0, 19), (3.0, 21), (0.01, 21)], 14, rot((0, 1, 0), 90), V3(0, y, z) + r.normal(0, 1.5, 3) * [0, 1, 1], dens=1.2, wob=lambda t: 0.07 * np.sin(5 * t), **k)
    q = np.linspace(0, PI, 26)
    path = np.stack([8 + 50 * np.sin(q) ** 0.8, 0 * q, 21 * np.cos(q)], 1)
    m.tube("eye", path, 9.0 - 2.6 * np.exp(-((q - 2.05) / 0.35) ** 2) + 0.8 * fbm(path, 9, 5, 3), 18, dens=1.3, **k)
    a = np.linspace(0, TAU, 73)
    c = V3(50, 0, -14 - 62)                                          # it hangs, and leans on the plate
    lean = math.radians(17)
    X = np.stack([c[0] - 66 * (1 + np.cos(a)) * 0 - np.sin(lean) * 66 * (1 - np.cos(a)) * 0.5 + 4, 66 * np.sin(a), c[2] + 66 * np.cos(a)], 1)
    thin = 8.4 - 4.0 * np.exp(-((np.mod(a + PI, TAU) - PI) / 0.42) ** 2)
    m.tube("ring", X, thin + 0.9 * fbm(X, 11, 6, 3), 18, caps=False, dens=1.4, **k)


def paint_ring(A):
    p, q = A.p, A.on
    n1, n2, n3 = fbm(p, 60, 1, 4), fbm(p, 13, 2, 5), fbm(p, 2.2, 3, 4)
    A.lay(np.ones(A.k), np.array([0.066, 0.036, 0.021], F) * (1 + 0.20 * n1 + 0.30 * n2 + 0.30 * n3)[:, None], 0.86, 0.05)
    A.lay(sm(0.0, 0.42, n2 + 0.3 * n1) * 0.7, np.array([0.030, 0.019, 0.013], F) * (1 + 0.25 * n3)[:, None], 0.80, 0.08)
    A.lay(sm(0.25, 0.5, fbm(p, 9, 5, 4)) * 0.6, np.array([0.105, 0.052, 0.025], F), 0.93, 0.0)
    flake = cells(p, 9.0, 4)
    A.h += 0.9 * n2 + 0.7 * n3 + 1.1 * sm(0.0, 0.10, flake[1] - flake[0]) * sm(-0.1, 0.3, n1)              # rust comes off in leaves
    A.lay(q("plate") * sm(-20, -56, p[:, 2]) * 0.4, (0.120, 0.108, 0.088), 0.9, 0.0)
    A.lay(sm(0.55, 0.15, A.ao) * 0.5, (0.022, 0.015, 0.011), 0.92, 0.0)
    A.c *= 1.75                                                      # by the light of a lamp on the head it read as black
    A.r = np.clip(A.r, 0.5, 1)


GROUPS = {"Plate": (plates, paint_plate, 4096, 2048, 60.0, 2700), "WallRing": (wall_ring, paint_ring, 1024, 512, 40.0, 300)}
