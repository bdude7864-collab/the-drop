"""THE DROP - mission 4.2 "The Sump": a diver's slate of white plastic, 16 x 11 cm, with a pencil on a cord, and a line marker of yellow plastic with `L.W.` on it.
python3 td_sump42_slate.py        writes export/sump42/SM_Sump42_Slate.fbx, SM_Sump42_Marker.fbx, T_Sump42_Hand_* (both, but for the slate's face), T_Sump42_Slate_* (its face) and the writing on it,
T_Sump42_Slate_Ends (ENDS HERE. / SO DID I.) and T_Sump42_Slate_Ours (OURS NOW.): how much graphite lies where, white on black, 2048 x 1024 over the whole face.

Slate: the origin is its middle, +x out of the written face, z up. Marker: the origin is the middle of the line that runs through it, +x where it points, +z out of its face.
The handwriting is that of blender/pool28/td_pool28_notes.py.
"""
import math
import os
import sys

import bpy  # noqa: F401
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_sump42_dive as D  # noqa: E402
from td_sump42_dive import F, G, K, PI, SILT, TAU, V3, fbm, rot, sm, spline, strap, unit  # noqa: E402

for d in ("under23", "under24", "under25", "under26", "river27", "pool28"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
os.environ["TD_KIT_PREFIX"] = "Sump42"
from td_pool28_notes import pencil  # noqa: E402

rng = np.random.default_rng
W, H = 160.0, 110.0
PX = (2048, 1024)
KX, KY = PX[0] / W, PX[1] / H                                       # the picture of the face has other pixels across than up


def rounded(w, h, r, n=7):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        a = np.radians(np.linspace(a0, a0 + 90, n))
        out.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1))
    return np.concatenate(out)


def fine(P, step=9.0):
    return np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step)))[:-1, None] for a, b in zip(P, np.roll(P, -1, 0))])


def slate(m):
    o = "Slate"
    k = dict(obj=o)
    hole = lambda x, y, r=3.4: np.array([x, y]) + r * np.stack([np.cos(-np.linspace(0, TAU, 21)[:-1]), np.sin(-np.linspace(0, TAU, 21)[:-1])], 1)      # noqa: E731
    bend = lambda p, h: np.column_stack([h + 0.9 * np.sin(p[:, 0] / 62 + 0.4) * np.cos(p[:, 1] / 70), p[:, 0], p[:, 1]])                                 # noqa: E731  years of sun have warped it a little
    n0 = len(m.isl)
    m.slab("plate", fine(rounded(W, H, 9.0)), [hole(-70, 46), hole(70, 46)], 4.0, 1.1, bend, step=11, dens=1.0, dens_back=0.6, **k)
    big = max(m.isl[n0:], key=lambda i: (i["L"][..., 2].min() > 1.0) * len(i["P"]))
    big["part"], big["dens"] = "face", 0.05                                             # it has a picture of its own
    # the pencil, held at the upper edge by two rings of tube, a cord from its end through the hole
    q = np.array([[7.2, -52, 46.5], [7.2, 50, 46.5]], float)
    s = np.linspace(0, 1, 9)[:, None]
    m.tube("wood", q[0] + (q[1] - q[0]) * s, 3.5, 6, dens=1.6, smooth=20, **k)
    t = V3(0, 1, 0)
    tip = np.stack([q[1] + t * d for d in (0.0, 7.0, 13.5, 16.5, 18.0)])
    m.tube("cut", tip[:4], [3.45, 2.3, 1.15, 0.95], 12, dens=1.8, smooth=50, **k)
    m.tube("graphite", tip[3:], [0.95, 0.25], 8, dens=1.4, **k)
    for y in (-30, 26):
        a = np.linspace(0, TAU, 41)
        P = np.stack([4.0 + (6.3 + 1.0) * np.cos(a), y + 0 * a, 46.5 + 9.6 * np.sin(a)], 1)
        P[:, 0] = np.where(np.cos(a) < 0, -2.0 - 0.8 + 0 * a, P[:, 0])
        P[:, 2] = np.where(np.abs(P[:, 2] - 46.5) > 8.6, 46.5 + np.sign(P[:, 2] - 46.5) * 8.6, P[:, 2])
        strap(m, o, "rubber", P, t, 7.0, 1.4, 1.4)
    e = spline(np.array([[7.2, -52, 46.5], [8.0, -60, 45], [9.0, -70, 38], [7.0, -76, 33], [3.4, -75, 40], [2.6, -70.6, 45.4], [-3.0, -70, 46.2], [-6.0, -72, 40], [-6.5, -80, 22], [-4.0, -84, 6], [-2.0, -83.5, -9], [1.5, -82.6, -15]], float), 90)
    m.tube("cord", e, 1.25, 8, dens=1.6, smooth=60, **k)
    m.tube("cord", e[-1] + np.array([[0, 0, 3.0], [0.4, 0.4, 0], [0.2, 0.2, -4.0]]), [1.6, 2.7, 1.5], 9, dens=1.6, smooth=60, **k)                          # a knot


def marker(m):
    o = "Marker"
    edge = lambda x: 23.0 * (36.0 - x) / 66.0                                          # noqa: E731
    P = np.array([(36, 0.0), (8.2, edge(8.2)), (3.6, -1.5), (0.0, -0.5), (4.2, edge(4.2)), (-28.5, 22.5), (-30.5, 20.5), (-25.5, 0.0), (-30.5, -20.5), (-28.5, -22.5), (-18.2, -edge(-18.2)), (-13.4, 1.5), (-9.8, 0.5), (-14.2, -edge(-14.2))], float)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    P = P if area > 0 else P[::-1]
    m.slab("yellow", fine(P, 4.0), [], 3.0, 0.7, lambda p, h: np.column_stack([p, h + 0.5 * np.sin(p[:, 0] / 24)]), step=6, dens=2.4, dens_back=1.6, obj=o)


# ------------------------------------------------------------------ what is written
def hand(lines, seed, high, wide, press, squeeze=1.0, over=2):
    """Capitals of somebody very tired: they climb a little, the last letters are weaker, some strokes have been gone over twice."""
    px = 12
    im = np.zeros((int(H * px), int(W * px / squeeze)), F)
    for i, (text, x, y) in enumerate(lines):
        for again in range(over):
            pencil(im, px, text, x / squeeze + (0.35, 0.0, 0.9)[again], y + (0.0, 0.3, -0.5)[again], high * (1 - 0.02 * i), seed + i, wide * (1.0, 0.7, 0.8)[again], press * (1.0, 0.55, 0.8)[again], gap=0.12, rise=0.022, fours=0.0)
    return cv2.resize(im, PX, interpolation=cv2.INTER_AREA)


def grid():
    x, y = np.meshgrid((np.arange(PX[0]) + 0.5) / KX - W / 2, H / 2 - (np.arange(PX[1]) + 0.5) / KY)
    return x.astype(F), y.astype(F)


def written():
    """Graphite on plastic: grainy, thinner where the hand slid over it."""
    x, y = grid()
    p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    grain, big = fbm(p, 0.55, 5, 3).reshape(x.shape), fbm(p, 26.0, 6, 4).reshape(x.shape)
    for name, lines, seed, high in (("Ends", (("ENDS HERE.", -70, 53), ("SO DID I.", -50, 90)), 71, 24.0), ("Ours", (("OURS NOW.", -70, 71),), 83, 25.5)):
        im = hand([(t, a + W / 2, b) for t, a, b in lines], seed, high, 3.0, 1.0, 0.745, 3)                                        # he reads it from 65 cm in cloudy water
        im = im * np.clip(0.97 + 0.42 * grain + 0.16 * big, 0, 1)
        smear = cv2.GaussianBlur(im, (0, 0), 14, sigmaY=3) * 0.16
        im = np.clip(np.maximum(im, smear), 0, 1)
        cv2.imwrite(os.path.join(K.OUT, "T_Sump42_Slate_%s.png" % name), (im * 255).astype(np.uint8))


def face():
    """The plate's written side without the writing: scratched, yellowed at the edges, old notes that would not quite come off."""
    x, y = grid()
    p = np.stack([x, y, 0 * x], -1).reshape(-1, 3)
    n1, n2, n3 = (fbm(p, c, s, 4).reshape(x.shape) for c, s in ((90.0, 1), (14.0, 2), (1.1, 3)))
    c = np.array([0.560, 0.555, 0.520], F) * (1 + 0.03 * n1 + 0.03 * n2)[..., None]
    lay = lambda c, m, col: c + (np.asarray(col, F) - c) * np.clip(m, 0, 1)[..., None]                                                 # noqa: E731
    e = np.minimum(W / 2 - np.abs(x), H / 2 - np.abs(y))
    c = lay(c, sm(16, 0, e + 5 * n2) * 0.45, (0.400, 0.375, 0.300))
    old = np.zeros(PX[::-1], F)
    for lines, seed, high, a in (((("0-40   -6", -66, -26), ("90  TIE", -64, -10), ("R. WALL", 12, -24)), 11, 8.0, 0.20), ((("-14  4.5", -10, 4), ("140  SLOT", -62, 44), ("20 MIN", 20, 40)), 17, 9.0, 0.15)):
        im = hand([(t, u + W / 2, v + H / 2) for t, u, v in lines], seed, high, 0.8, 0.8)
        rub = cv2.GaussianBlur(im, (0, 0), 9, sigmaY=2.5)
        old = np.maximum(old, a * im * np.clip(0.45 + 0.9 * n2 + 0.5 * n3, 0, 1) + 0.30 * a * rub)
    c = lay(c, old, (0.120, 0.120, 0.125))
    r = rng(4)
    s = np.zeros(PX[::-1], np.uint8)
    for i in range(520):
        le, a = math.exp(r.uniform(1.2, 4.6)), r.normal(0.25, 0.7)
        q = np.array([r.uniform(-85, 85), r.uniform(-60, 60)])
        q = q + np.outer(np.linspace(0, le, 8), [math.cos(a), math.sin(a)]) + r.normal(0, 0.10, (8, 2)).cumsum(0)
        cv2.polylines(s, [np.stack([(q[:, 0] + W / 2) * KX * 16, (H / 2 - q[:, 1]) * KY * 16], 1).astype(np.int32)], False, int(255 * r.uniform(0.15, 0.95)), 1 if r.random() < 0.8 else 2, cv2.LINE_AA, 4)
    s = s.astype(F) / 255
    c = lay(c, s * np.clip(0.55 + 0.6 * n1, 0, 1) * 0.60, (0.235, 0.215, 0.175))
    c = lay(c, sm(0.35, 0.9, n1 + 0.6 * n2) * 0.22, SILT * 1.6)
    ro = np.clip(0.76 + 0.05 * n2 + 0.10 * s + 0.08 * sm(12, 0, e), 0.1, 1)                                                          # dull: it has been sanded so that the pencil takes
    h = -0.05 * s + 0.010 * n3
    dx, dy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 * KX, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 * KY
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    for k, im in (("BC", G.to_srgb(np.clip(c, 0, 1))), ("ORM", np.stack([0.75 + 0.25 * sm(0, 5, e), ro, 0 * ro], -1)), ("N", n * 0.5 + 0.5)):
        cv2.imwrite(os.path.join(K.OUT, "T_Sump42_Slate_%s.png" % k), (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)[..., ::-1])


def paint(A):
    A.ao = A.rays(40, 25.0, bias=0.6)
    p, l, q, nn = A.p, A.l, A.on, A.n
    n1, n2, n3 = fbm(p, 60, 1, 4), fbm(p, 12, 2, 5), fbm(p, 1.0, 3, 4)
    s1 = A.lines(5, 900, (3, 40), 1.0, 0.5, bright=(0.2, 0.9))
    edge = sm(0.05, 0.24, 1 - np.max(np.abs(nn), axis=1))
    one = lambda *c: np.array(c, F)                                                    # noqa: E731
    A.lay(np.ones(A.k), (0.022, 0.022, 0.023), 0.75)
    w = q("plate", "face")
    A.lay(w * 1.0, one(0.540, 0.532, 0.490) * (1 + 0.03 * n1 + 0.03 * n2)[:, None], 0.74)
    A.lay(w * np.clip(s1 * 0.6 + edge * 0.35 + 0.35 * sm(0.0, 0.5, n2), 0, 1) * 0.6, (0.300, 0.275, 0.220), 0.72)
    y = q("yellow")
    A.lay(y * 1.0, one(0.500, 0.330, 0.012) * (1 + 0.05 * n1 + 0.04 * n2)[:, None], 0.50 + 0.04 * n2)
    A.lay(y * np.clip(edge * sm(-0.2, 0.2, n2 + 0.4 * n3) * 0.6 + s1 * 0.7, 0, 1), (0.330, 0.225, 0.060), 0.72)
    A.lay(y * sm(0.10, 0.6, n1 + 0.6 * n2) * 0.30, SILT, 0.85)
    im = np.zeros((40 * 14, 60 * 14), F)
    for i in range(2):
        pencil(im, 14, "L.W.", 3.0 + 0.2 * i, 14.0, 10.5, 5, 1.7, 1.0, gap=0.13, fours=0.0)                                                  # a felt pen, not a pencil
    k = np.where(y & (nn[:, 2] > 0.6))[0]
    v = np.zeros(A.k, F)
    v[k] = cv2.remap(im, ((l[k, 0] + 29.5) * 14).astype(F).reshape(1, -1) if len(k) < 32000 else np.pad((l[k, 0] + 29.5) * 14, (0, -len(k) % 4096)).astype(F).reshape(-1, 4096), ((16.6 - l[k, 1]) * 14).astype(F).reshape(1, -1) if len(k) < 32000 else np.pad((16.6 - l[k, 1]) * 14, (0, -len(k) % 4096)).astype(F).reshape(-1, 4096), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).ravel()[:len(k)]
    A.lay(sm(0.12, 0.5, v) * np.clip(0.92 + 0.3 * n3 + 0.2 * n2, 0, 1), (0.016, 0.016, 0.022), 0.55)
    wd = q("wood")
    A.lay(wd * 1.0, one(0.045, 0.060, 0.030) * (1 + 0.1 * n2)[:, None], 0.48)                                                               # dark green paint, chewed
    A.lay(wd * np.clip(sm(0.10, 0.25, n2 + 0.3 * n3) + 0.8 * s1, 0, 1) * 0.9, (0.260, 0.165, 0.090), 0.85)
    A.lay(q("cut") * 1.0, one(0.300, 0.195, 0.110) * (1 + 0.12 * n3)[:, None], 0.88)
    A.lay(q("graphite") * 1.0, (0.045, 0.045, 0.048), 0.40)
    co = q("cord")
    A.lay(co * 1.0, one(0.250, 0.235, 0.190) * (1 + 0.25 * np.sin(l[:, 0] * TAU / 2.4 + 3 * l[:, 1]))[:, None], 0.92)
    A.h += co * 0.10 * np.sin(l[:, 0] * TAU / 2.4 + 3 * l[:, 1])
    A.lay(sm(0.72, 0.28, A.ao + 0.1 * n2) * 0.60, SILT * 0.5, 0.93, 0.0)
    A.r = np.clip(A.r, 0.10, 1)


def main():
    M = G.Mesh(cut=300)
    slate(M)
    marker(M)
    size = int(os.environ.get("TD_SIZE", "1024"))
    A = G.Atlas(M, size, size, gutter=4, rays=32, far=25.0, name="Hand")
    paint(A)
    K.TILES.clear()
    K.SLOTS.clear()
    K.SLOTS.update(dict(face="Writing"))
    K.PREFIX = "Sump42"
    K.save(A, "Hand")
    face()
    written()
    q = np.array([M.isl[i]["part"] == "face" for i in A.isl])
    A.uv[q] = np.stack([A.L[q][..., 0] / W + 0.5, A.L[q][..., 1] / H + 0.5], -1)
    for o in ("Slate", "Marker"):
        D.export(A, o, "Hand", "SM_Sump42_" + o)


if __name__ == "__main__":
    main()
