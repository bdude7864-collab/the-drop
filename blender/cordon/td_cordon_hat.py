"""THE DROP - mission 1.8: SM_Cordon_HardHat, spotless, for a man who never gets dirty (Linux side). Origin at the crown on the inside, X to the front (the peak), Z up."""
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

import td_cordon_lib as K
from td_cordon_board import sample
from td_cordon_hoarding import LIME, TEAL, logo
from td_cordon_lib import F, TAU, fbm, sm
from td_cordon_own import webbing
from td_cordon_stall import lib

O = "SM_Cordon_HardHat"
A_, B_, C_ = 121.0, 102.0, 112.0                             # half its length, half its width, its height above the rim (outside)
RIM = -C_ + 3.0                                              # the rim lies this far under the crown's inside


def dome(t, e, off=0.0):
    """A place on the shell: t round the head from the front, e from 0 at the rim to 1 at the crown."""
    f = e * math.pi / 2
    ce = np.clip(np.cos(f), 0, 1) ** 0.80
    x, y, z = A_ * ce * np.cos(t), B_ * ce * np.sin(t), C_ * np.sin(f) ** 0.94
    # three ridges from front to back, that stiffen the shell and end above the brow
    fade = sm(0.16, 0.36, e) * sm(-1.02, -0.86, x / A_) * sm(1.0, 0.84, x / A_)
    rid = 4.6 * (sm(17, 12, np.abs(y)) + 0.72 * sm(9, 5, np.abs(np.abs(y) - 42))) * fade
    n = K.unit(np.stack([x / A_ ** 2, y / B_ ** 2, np.maximum(z, 1) / C_ ** 2], -1))
    return np.stack([x, y, z + RIM], -1) + n * (rid + off)[..., None]


def build():
    m = K.Mesh(900)
    t = np.linspace(-math.pi, math.pi, 121)
    e = np.concatenate([np.linspace(0, 0.10, 4), np.linspace(0.13, 0.94, 30), [0.97, 0.99, 0.999]])
    T, E = np.meshgrid(t, e, indexing="ij")
    P = dome(T, E)
    # laid out like a map seen from above, drawn out towards the rim
    r = (1 - E) * 176
    m.grid("shell", P, np.stack([r * np.sin(T), -r * np.cos(T)], -1), np.stack([P[..., 1], P[..., 2], P[..., 0]], -1), obj=O, smooth=60, keep=True)
    # brim: a gutter round the sides, a peak in front
    peak = 7 + 35 * np.exp(-(t / 0.62) ** 4) + 5 * np.exp(-((np.abs(t) - math.pi) / 0.7) ** 2)
    w = np.linspace(0, 1, 7)
    base = P[:, 0]
    out = K.unit(np.stack([np.cos(t) * B_, np.sin(t) * A_, 0 * t], 1))
    up = np.array([0, 0, 1.0])
    drop = (3 + 9 * np.exp(-(t / 0.62) ** 4))[:, None]
    lift = (2.0 * np.exp(-((w - 0.95) / 0.10) ** 2))[None, :] * (np.abs(t) > 0.8)[:, None]
    G = base[:, None] + out[:, None] * (peak[:, None] * w)[..., None] - up * (drop * w ** 1.7 - lift)[..., None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))])
    o3 = np.ones((1, 3))
    m.grid("brim", G, np.stack([s[:, None] * np.ones((1, 7)), -peak[:, None] * w], -1), flip=True, obj=O, smooth=60, dens=0.7)
    lip = np.stack([G[:, -1], G[:, -1] - up * 2.6 + out * 0.2, G[:, -1] - up * 2.9 - out * 2.0], 1)
    m.grid("brim", lip, np.stack([s[:, None] * o3, -np.array([[0, 2.6, 5]]) * np.ones((121, 1))], -1), flip=True, obj=O, smooth=60, dens=0.7)
    under = np.stack([G[:, -1] - up * 2.9 - out * 2.0, base - up * 2.6 - out * 1.0, base - out * 3.0 + up * 3], 1)
    m.grid("inner", under, np.stack([s[:, None] * o3, np.stack([0 * peak, peak, peak + 6], 1)], -1), flip=True, obj=O, smooth=60, dens=0.4)
    # inside
    T2, E2 = np.meshgrid(t[::3], np.linspace(0.03, 0.985, 15), indexing="ij")
    r = (1 - E2) * 176
    m.grid("inner", dome(T2, E2, -3.0), np.stack([r * np.sin(T2), r * np.cos(T2)], -1), flip=True, obj=O, smooth=70, dens=0.3)
    # the cradle: a band round the head, straps to the crown, a wheel at the back
    a = np.linspace(0, TAU, 49)
    band = np.stack([(A_ - 21) * np.cos(a), (B_ - 17) * np.sin(a), RIM + 5 + 5 * np.cos(a)], 1)
    webbing(m, "band", band, up, 30, 2.2, obj=O, dens=0.6, smooth=60)
    webbing(m, "sweat", band * [0.975, 0.97, 1], up, 33, 2.4, obj=O, dens=0.5, smooth=60)
    for k in range(3):
        c = k * math.pi / 3 + 0.52
        q = np.linspace(-1, 1, 17)
        x = np.stack([(A_ - 23) * math.cos(c) * q, (B_ - 20) * math.sin(c) * q, RIM + 14 + (C_ - 42) * np.sqrt(np.clip(1 - np.abs(q) ** 2.4, 0, 1)) + k * 2.0], 1)
        webbing(m, "strap", x, [-math.sin(c), math.cos(c), 0], 22, 1.4, obj=O, dens=0.5, smooth=60)
    m.lathe("wheel", [(0, 0), (15, 0), (16.5, 1.5), (16.5, 8), (15, 9.5), (0, 9.5)], 24, np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]]), (-A_ + 18, 0, RIM), cuts=[1, 4], obj=O, dens=0.6)
    m.box("band", (-A_ + 21, 0, RIM), (6, 70, 26), 2.5, obj=O, dens=0.6)
    return m


def badge():
    """What stands on the front: 150 x 62 mm, white around it."""
    k = 10
    im = Image.new("RGB", (150 * k, 62 * k), (255, 255, 255))
    d = ImageDraw.Draw(im)
    logo(d, 75 * k, 17 * k, 15 * k, TEAL, (255, 255, 255))
    d.text((75 * k, 47 * k), "CARRICK", font=lib("Fira Sans:Bold", 24 * k), fill=TEAL, anchor="mm")
    d.rectangle((26 * k, 584, 124 * k, 600), fill=LIME)
    return cv2.GaussianBlur(np.asarray(im, F) / 255, (0, 0), 1.6)


def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2 = fbm(p, 60, 1, 3), fbm(p, 9, 2, 3)
    w = q("shell", "brim")
    A.lay(w * 1.0, (0.80, 0.80, 0.785), 0.27, 0.0)
    A.r += w * (0.03 * n1 + 0.02 * n2)
    A.h += w * 0.012 * fbm(p, 1.3, 3, 2)
    A.lay(q("inner") * 1.0, (0.72, 0.72, 0.70), 0.45, 0.0)
    A.lay(q("band", "wheel") * 1.0, (0.035, 0.037, 0.040), 0.55, 0.0)
    A.lay(q("sweat") * 1.0, np.array([0.050, 0.052, 0.056]) * (1 + 0.4 * fbm(p, 1.2, 4, 2))[:, None], 0.95, 0.0)
    we = np.sin(l[:, 0] * TAU / 1.6) * np.sin(l[:, 1] * TAU / 1.6)
    A.lay(q("strap") * 1.0, np.array([0.30, 0.31, 0.32]) * (1 + 0.12 * we)[:, None], 0.85, 0.0)
    A.h += q("strap") * 0.10 * we
    A.h += q("wheel") * 0.5 * np.sin(l[:, 0] * 26) * (l[:, 1] > 15)
    # the badge follows the curve of the brow
    y = np.arcsin(np.clip(p[:, 1] / (B_ * 1.0), -1, 1)) * B_
    i = np.where(q("shell") & (p[:, 0] > 30) & (np.abs(y) < 74) & (p[:, 2] > RIM + 10) & (p[:, 2] < RIM + 71))[0]
    c = sample(badge(), ((y[i] + 75) * 10 - 0.5).astype(F), ((62 - (p[i, 2] - RIM - 10)) * 10 - 0.5).astype(F))
    A.c[i] = np.where(c <= 0.04045, c / 12.92, ((np.clip(c, 0, 1) + 0.055) / 1.055) ** 2.4) * np.array([0.80, 0.80, 0.785])
    A.h[i] += 0.03 * (1 - c.min(1))
    # shade where the ridges begin; nothing else has ever touched it
    A.c *= 1 - (0.10 * sm(0.7, 0.2, A.ao))[:, None].astype(F)


if __name__ == "__main__":
    A = K.Atlas(build(), 2048, name="Hat", rays=32, far=60.0)
    paint(A)
    A.save("Hat")
    A.fbx(O, "M_Cordon_Hat")
    if "look" in sys.argv:
        K.stage(1.0, sun=1.4)
        A.object(O, mat=K.textured("Hat"))
        K.shoot("/tmp/cordon/w/Hat.png", (560, 260, 90), (10, 0, -60), 60, (820, 640), 12)
        K.shoot("/tmp/cordon/w/Hat2.png", (430, -190, -420), (0, 0, -60), 60, (820, 640), 12)
