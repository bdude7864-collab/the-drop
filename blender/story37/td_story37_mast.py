"""THE DROP - mission 3.7: a lamp mast on its trailer, 9 m, four floodlights: Carrick puts them round the rim. td_story37_gear.py runs it. Millimetres; Unreal's +y is -y here.

Seen over a hoarding from 40 to 120 m: few triangles. The origin lies on the ground under the mast, the lamps look along +x and 12 degrees down; their glasses are the slot Lamp, the middles of the four lie
at (240, -330 and 330, 8420 and 8840)."""
import math

import numpy as np

from td_below22_kit import FIRA, F, V3, fbm, rot, sm
from td_under24_paper import read, words

TAU, PI = math.tau, math.pi
O = "SM_Story37_Mast"
SLOTS = {"lampglass": "Lamp"}


def mast(m):
    k = dict(obj=O)
    b = lambda part, c, s, r=6.0, **kw: m.box(part, c, s, r, **{**dict(seg=1, dens=1.0), **k, **kw})                                    # noqa: E731
    t = lambda part, a, c, r, n=8: m.tube(part, [a, c], r, n, dens=0.8, **k)                                                            # noqa: E731
    # the trailer: a box with the generator, a frame, two wheels, the shaft, four feet
    b("yellow", (-560, 0, 900), (1300, 1050, 860), 30.0)
    b("dark", (-560, 0, 430), (1700, 1080, 90), 8.0)
    b("dark", (-1215, 0, 960), (16, 760, 520), 4.0)                  # its cooler
    for s in (-1, 1):
        m.lathe("tyre", [(0.01, -85), (190, -85), (300, -80), (320, -50), (320, 50), (300, 80), (190, 85), (0.01, 85)], 18, rot((1, 0, 0), 90), V3(-520, s * 640, 320), dens=0.6, smooth=40, **k)
        b("dark", (-520, s * 640, 690), (800, 200, 16), 4.0)
        for x in (220, -1330):
            t("steel", V3(x, s * 480, 430), V3(x, s * 980, 430), 34)
            t("steel", V3(x, s * 980, 480), V3(x, s * 980, 40), 28)
            b("steel", (x, s * 980, 14), (220, 220, 28), 5.0)
        t("dark", V3(280, s * 300, 430), V3(1250, 0, 470), 32)
    t("steel", V3(1200, 0, 470), V3(1450, 0, 470), 30)
    t("steel", V3(1180, 0, 470), V3(1180, 0, 60), 26)
    # the mast: five lengths one in the other
    z = 420.0
    for w, top in ((150, 2500), (124, 4150), (100, 5800), (78, 7300), (58, 8780)):
        b("steel", (60, 0, (z + top) / 2), (w, w, top - z), 5.0, n=(1, 1, 4))
        b("dark", (60, 0, top - 25), (w + 24, w + 24, 60), 4.0)
        z = top - 260
    for s in (-1, 1):
        t("wire", V3(60 + s * 20, s * 85, 2480), V3(-900, s * 480, 1330), 5, 5)
    q = np.array([[-20, 60, 8300], [-60, 100, 6500], [-30, 120, 4300], [-70, 140, 2600], [-160, 200, 1340]], float)
    m.tube("wire", q, 16, 6, dens=0.6, **k)
    # the head: a cross bar with two lamps above and two below
    M = rot((0, 1, 0), 12)
    for zz in (8420, 8840):
        b("steel", (95, 0, zz), (60, 920, 60), 5.0)
        for y in (-330, 330):
            c = V3(205, y, zz)
            m.box("housing", c, (110, 470, 330), 22.0, M=M, seg=1, dens=1.4, **k)
            for i in range(6):
                m.box("housing", c + V3(-72, -175 + 70 * i, 0) @ M.T, (40, 10, 270), 2.0, M=M, dens=0.5, **k)
            m.box("rim", c + V3(56, 0, 0) @ M.T, (16, 470, 330), 6.0, M=M, dens=1.2, **k)
            g, h = np.meshgrid(np.linspace(-1, 1, 3), np.linspace(-1, 1, 3), indexing="ij")
            P = np.stack([66 + 4 * (1 - np.maximum(np.abs(g), np.abs(h))), g * 212, h * 142], -1)
            m.grid("lampglass", P @ M.T + c, np.stack([g * 212, h * 142], -1), None, flip=False, dens=0.1, **k)


def paint(A):
    p, q, n = A.p, A.on, A.n
    n1, n2, n3 = fbm(p, 500, 1, 4), fbm(p, 90, 2, 4), fbm(p, 14, 3, 3)
    z = p[:, 2]
    A.lay(np.ones(A.k), (0.03, 0.03, 0.031), 0.6)
    A.lay(q("yellow") * 1.0, np.array([0.420, 0.250, 0.022], F) * (1 + 0.08 * n1 + 0.05 * n2)[:, None], 0.52)
    im = np.zeros((420, 1000), F)
    words(im, 1, "CARRICK", 500, 190, 190, FIRA % "Bold", "ms", gap=6)
    words(im, 1, "GROUND WORKS", 500, 320, 100, FIRA % "SemiBold", "ms", gap=6)
    for s in (-1, 1):
        k = np.where(q("yellow") & (n[:, 1] * s > 0.8))[0]
        w = np.zeros(A.k, F)
        w[k] = read(im, 1, 500 - s * (p[k, 0] + 560), 1110 - z[k])
        A.lay(w * 0.95, (0.020, 0.020, 0.022), 0.5)
    A.lay(q("steel") * 1.0, np.array([0.260, 0.262, 0.262], F) * (1 + 0.12 * n1 + 0.08 * n2)[:, None], 0.55, 0.6)
    A.lay(q("housing", "rim") * 1.0, np.array([0.055, 0.055, 0.057], F) * (1 + 0.1 * n2)[:, None], 0.55, 0.2)
    A.lay(q("tyre") * 1.0, (0.018, 0.018, 0.018), 0.85)
    b = q("yellow", "steel", "dark", "tyre")
    A.lay(b * sm(0.15, 0.45, n2 + 0.4 * n3 + 0.2 * sm(0.6, 0.3, A.ao)) * 0.6, (0.095, 0.045, 0.022), 0.85, 0.0)
    A.lay(b * sm(900, 60, z + 260 * n1 + 90 * n2) * np.clip(0.6 + n2, 0, 1) * 0.85, np.array([0.115, 0.092, 0.066], F) * (1 + 0.2 * n3)[:, None], 0.9, 0.0)
    A.lay(sm(0.6, 0.25, A.ao) * 0.5, (0.025, 0.021, 0.017), 0.88, 0.0)
    A.r = np.clip(A.r, 0.2, 1)


GROUPS = {"Mast": (mast, paint, 1024, 1024, 300.0, 1e9)}
