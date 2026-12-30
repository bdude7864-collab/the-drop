"""THE DROP - mission 1.8: the dried mud over the bolt, SM_Cordon_Mud_A, _B, _C (Linux side). Same origin as the bolt; the game takes A away first (the nut comes out), then B (the eye), then C (the tag)."""
import sys

import numpy as np

import td_cordon_bolt as B
import td_cordon_lib as K
from td_cordon_lib import F, cells, fbm, mix, sm, smin

NAMES = ("SM_Cordon_Mud_A", "SM_Cordon_Mud_B", "SM_Cordon_Mud_C")
SEAT = np.array([(24.0, -2.0, 12.0), (24.0, 21.0, -28.0), (16.0, -30.0, -31.0)])          # the middle of each piece


def fields():
    m, _ = B.build("tag")
    metal = m.tri(None, ("plate", "washer", "nut", "stud", "studend", "tag", "crust", "resin"))

    def lump(P):
        d = K.dist_to(metal, P, 16.0)
        r = np.hypot((P[:, 1] + 3) / 53, (P[:, 2] + 11) / 47)
        n = fbm(P, 24, 3, 3)
        thick = 4.6 + 3.4 * n + 1.3 * fbm(P, 9, 4, 3)
        dome = (P[:, 0] - (15.5 * np.sqrt(np.clip(1 - r ** 2, 0, 1)) - 0.5) * (0.9 + 0.7 * n) + 34 * np.clip(r - 0.97, 0, 0.4)) * 0.8
        body = smin(np.abs(d) * np.where(d < 0, -1, 1) - np.maximum(thick, 2.2), dome, 6.0)
        # lumps thrown on and run down a little, and a coarse skin
        body = body - 1.5 * sm(0.0, 0.5, fbm(P * [1, 1, 0.45], 10, 8, 2)) + 0.55 * fbm(P, 3.0, 9, 3)
        f1, f2, _ = cells(P + 1.5 * np.stack([fbm(P, 5, 11), fbm(P, 5, 12), fbm(P, 5, 13)], 1), 15, 5)
        crack = np.clip(1 - (f2 - f1) / 0.055, 0, 1)
        return np.maximum(body + 1.5 * crack * sm(-0.05, 0.25, fbm(P, 30, 6, 2)), 0.45 - d), d

    def piece(i):
        def f(P):
            b, _ = lump(P)
            q = P + 4.2 * np.stack([fbm(P, 16, 21, 3), fbm(P, 16, 22, 3), fbm(P, 16, 23, 3)], 1) + 0.9 * np.stack([fbm(P, 3, 24, 2), fbm(P, 3, 25, 2), fbm(P, 3, 26, 2)], 1)
            g = np.stack([np.linalg.norm((q - c) * w, axis=1) for c, w in zip(SEAT, ((0.55, 1, 1), (0.55, 1, 1), (0.55, 0.92, 1)))], 1)
            o = [j for j in range(3) if j != i]
            return np.maximum(np.maximum(b, -5.5 - P[:, 0]), (g[:, i] - g[:, o].min(1)) * 0.5 + 0.22)
        return f
    return metal, piece


def paint(A):
    p, l = A.p, A.l
    n1, n2, n3 = fbm(p, 20, 41, 4), fbm(p, 4, 42, 4), fbm(p, 0.8, 43, 3)
    col = mix(np.array([0.205, 0.158, 0.112]), np.array([0.132, 0.098, 0.067]), sm(-0.15, 0.35, n1)[:, None])
    A.c[:] = col * (1 + 0.42 * n2 + 0.30 * n3)[:, None]
    A.r[:] = 0.93 + 0.05 * n2
    A.h += 0.20 * n2 + 0.07 * n3 + 0.035 * fbm(p, 0.25, 44, 2)
    # what dried last is paler, and flakes
    A.lay(sm(0.05, 0.40, fbm(p, 11, 45, 4)) * 0.65, np.array([0.30, 0.245, 0.182]) * (1 + 0.35 * n3)[:, None], 0.97)
    # it has cracked as it dried: wide plates, and small ones in them, their rims curled up
    w = p + 1.3 * np.stack([fbm(p, 4, 51), fbm(p, 4, 52), fbm(p, 4, 53)], 1)
    dry = fbm(p, 26, 54, 3)
    for cell, k, deep in ((13.0, sm(-0.10, 0.14, dry), 0.62), (4.2, sm(0.02, 0.30, dry + 0.25 * fbm(p, 6, 56)), 0.24)):
        f1, f2, i = cells(w + 0.16 * cell * np.stack([fbm(p, cell * 0.5, 57), fbm(p, cell * 0.5, 58), fbm(p, cell * 0.5, 59)], 1), cell, 55)
        d = (f2 - f1) * cell
        thin = 0.20 + 0.34 * sm(-0.2, 0.3, fbm(p, 7, 63))
        A.h += k * (-deep * np.clip(1 - d / thin, 0, 1) + 0.12 * np.exp(-((d - 0.9) / 0.6) ** 2) + 0.10 * (i - 0.5))
        A.c *= 1 + (k * (i - 0.5) * 0.22)[:, None]
        A.lay(k * np.clip(1 - d / thin, 0, 1) * 0.88, (0.042, 0.030, 0.021), 0.95)
        A.lay(k * np.exp(-((d - 0.75) / 0.45) ** 2) * 0.22, (0.33, 0.275, 0.205), 0.97)
    # where it did not crack one sees the hand that smeared it on: three or four fingers wide, and long
    ang = 0.6
    v = p[:, 1] * np.cos(ang) + p[:, 2] * np.sin(ang)
    st = fbm(np.stack([v, (p[:, 2] * np.cos(ang) - p[:, 1] * np.sin(ang)) * 0.10, p[:, 0] * 0.3], 1), 6.5, 64, 3) + 0.4 * fbm(np.stack([v, 0.06 * p[:, 2], 0 * v], 1), 1.4, 65, 2)
    sm_ = sm(0.05, -0.12, dry)
    A.h += sm_ * 0.55 * st
    A.c *= 1 + (sm_ * 0.35 * st)[:, None]
    # grit
    g = p + 0.35 * np.stack([fbm(p, 1.6, 66), fbm(p, 1.6, 67), fbm(p, 1.6, 68)], 1)
    for cell, seed, some in ((4.6, 61, 0.86), (2.0, 62, 0.80)):
        f1, _, i = cells(g, cell, seed)
        j = (i * 7919) % 1
        s = sm(0.30, 0.22, f1 / (0.35 + 0.65 * j)) * (i > some)
        A.h += s * 0.11 * cell * np.sqrt(np.clip(1 - (f1 / 0.36) ** 2, 0, 1))
        A.lay(s * 0.75, mix(np.array([0.125, 0.108, 0.088]), np.array([0.30, 0.262, 0.205]), ((i * 997) % 1)[:, None]), 0.86)
    # the broken faces and the inside, still a little damp
    deep = sm(0.55, 0.12, A.ao)
    A.lay(deep * 0.75, np.array([0.080, 0.057, 0.038]) * (1 + 0.4 * n2)[:, None], 0.82)
    A.ao[:] = mix(A.ao, 1.0, 0.25)
    del l


if __name__ == "__main__":
    metal, piece = fields()
    m = K.Mesh()
    for i, o in enumerate(NAMES):
        m.soft("mud", piece(i), (-6.5, -62, -66), (39, 58, 44), 1.05, 5200, obj=o, angle=80, whole=True, smooth=75, drop=lambda c, n: c[:, 0] < -4.6)
    A = K.Atlas(m, 2048, name="Mud", rays=32, far=14.0)
    paint(A)
    A.save("Mud")
    for o in NAMES:
        A.fbx(o, "M_Cordon_Mud")
    if "look" in sys.argv:
        K.stage(0.35, wall=(0.13, 0.105, 0.08))
        mt = K.textured("Mud")
        ob = [A.object(o, mat=mt) for o in NAMES]
        K.shoot("/tmp/cordon/w/Mud_all.png", (260, -40, 40), (8, -4, -12), 70, (760, 680), 10, lamp=1.2)
        ob[0].hide_render = True
        K.shoot("/tmp/cordon/w/Mud_bc.png", (260, -40, 40), (8, -4, -12), 70, (760, 680), 10, lamp=1.2)
