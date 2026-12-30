"""THE DROP - mission 1.8: what people have left at the fence, SM_Cordon_Flowers_A, _B, _C, and a panel of steel mesh fence for them, SM_Cordon_Fence (Linux side).

Origin on the ground under the middle of the fence's mesh, X towards the viewer; the bunches lean against x = 0. Every kind of flower is modelled once, petal by petal, and set down many times;
all of them share its texels. The cellophane and the plastic sleeves are a second, clear material (Film). Nobody died here: the notes say thank you, and what people say when they do not know what to say."""
import math
import os
import sys

import cv2
import numpy as np

import td_cordon_hand as W
import td_cordon_lib as K
import td_cordon_metal as X
from td_cordon_board import sample
from td_cordon_lib import F, TAU, fbm, mix, rot, sm, spline, unit
from td_cordon_own import webbing

OA, OB, OC, OF = "SM_Cordon_Flowers_A", "SM_Cordon_Flowers_B", "SM_Cordon_Flowers_C", "SM_Cordon_Fence"
LIB = "_lib"
G = np.random.default_rng(11)


# ------------------------------------------------------------------ one flower of each kind
def petal(m, part, azim, r0, lift0, lift1, length, width, cup, wave=0.0, tip=0.35, nu=4, nv=5, z0=0.0, curl=0.0, seed=0, limp=0.0):
    """A leaf of the crown: starts r0 from the axis, rises at lift0 degrees and ends at lift1. L: across (-1 to 1), along (0 to 1), and which one it is."""
    v = np.linspace(0, 1, nv)
    u = np.linspace(-1, 1, nu)
    a = np.radians(lift0 + (lift1 - lift0) * v)
    ds = length / (nv - 1)
    x = r0 + np.concatenate([[0], np.cumsum(np.cos((a[1:] + a[:-1]) / 2) * ds)])
    z = z0 + np.concatenate([[0], np.cumsum(np.sin((a[1:] + a[:-1]) / 2) * ds)])
    w = width / 2 * (np.sin(np.clip(v * (1 - tip) + tip * 0.28, 0, 1) * math.pi) ** 0.62) * (1 - 0.15 * v)
    w[-1] *= 0.55
    U, V = np.meshgrid(u, np.arange(nv), indexing="ij")
    g = np.random.default_rng(seed)
    P = np.stack([x[V] - cup * (U ** 2) * w[V] * np.sin(a[V]) * -1.0 * -1.0, U * w[V], z[V] + cup * (U ** 2) * w[V] * np.cos(a[V])], -1)
    P[..., 2] += wave * np.sin(U * 5.0 + g.uniform(0, 6)) * (V / (nv - 1)) ** 2 + curl * (V / (nv - 1)) ** 3 * (1 - U ** 2)
    if limp:
        P += limp * np.stack([fbm(P.reshape(-1, 3) + 37 * seed, 14, 5 + k, 3).reshape(U.shape) for k in range(3)], -1) * (V / (nv - 1))[..., None]
    P = P @ rot((0, 0, 1), azim).T
    m.grid(part, P + m.seat, np.stack([U * width / 2, (V / (nv - 1)) * length], -1), np.stack([U, V / (nv - 1), 0 * U + seed], -1), flip=False, obj=LIB, smooth=80, keep=False)


def pattern():
    """The pattern book: flowers, leaves. They stand far apart, so that none keeps the light from another."""
    book = {}

    def new(name, i, dens=1.0):
        m = K.Mesh()
        m.seat = np.array([(i % 6) * 400.0, (i // 6) * 400.0, 5000.0])
        m.d = dens
        book[name] = m
        return m
    for i, (n, limp, open_) in enumerate((("rose", 0.0, 1.0), ("rosebud", 0.0, 0.45), ("rosedead", 13.0, 0.55))):
        m = new(n, i)
        for k in range(20 if n != "rosebud" else 12):
            f = k / 19
            petal(m, n, k * 137.5, 1.5 + 7.5 * f * open_, 88 - 14 * f * open_, 82 - 78 * open_ * f ** 1.4, 21 + 13 * f, 15 + 23 * f, 0.30, 0.6 + 1.6 * f, 0.25, z0=2 - 5 * f, curl=-2.5 * f * open_, seed=k + 30 * i, limp=limp * (0.4 + f))
        for k in range(5):
            petal(m, "sepal", k * 72 + 20, 3, -20, -55 if not limp else -80, 17, 6, 0.1, tip=0.1, nu=3, nv=4, z0=-2, seed=90 + k)
    m = new("carnation", 3)
    for k in range(33):
        f = k / 32
        petal(m, "carnation", k * 137.5, 0.8 + 3.5 * f, 86 - 40 * f, 78 - 84 * f, 17 + 7 * f, 15 + 6 * f, 0.16, 2.6, 0.72, nu=5, nv=3, z0=1 - 3 * f, seed=200 + k)
    for i, (n, limp) in enumerate((("daisy", 0.0), ("gerbera", 0.0), ("daisydead", 9.0))):
        m = new(n, 4 + i)
        big = 1.35 if n == "gerbera" else 1.0
        for ring, (cnt, l0, l1, le) in enumerate(((21, 18, -6, 27), (18, 32, 6, 23), (13, 48, 22, 16))):
            for k in range(cnt):
                petal(m, n, k * 360 / cnt + ring * 9 + G.normal(0, 2.4), 6.5 - ring, l0, l1 - (45 if limp else 0), le * big * G.uniform(0.92, 1.06), 6.6 * big, 0.16, 0.3, 0.45, nu=3, nv=3, z0=ring * 1.1, seed=300 + 60 * i + ring * 21 + k, limp=limp)
        m.lathe(n + "eye", [(8.6 * big, 0.4), (8.2 * big, 3.2), (5.6 * big, 4.9), (0, 5.4)], 14, at=m.seat, obj=LIB)
    m = new("lily", 7)
    for k in range(6):
        petal(m, "lily", k * 60 + (k % 2) * 4, 2.5, 66, -34 - 14 * (k % 2), 74, 25 - 5 * (k % 2), 0.22, 1.8, 0.12, nu=5, nv=9, seed=500 + k, curl=-5)
    for k in range(6):
        a = math.radians(k * 60 + 20)
        d = np.array([math.cos(a), math.sin(a), 0])
        m.tube("stamen", np.array([d * 2, d * 8 + [0, 0, 26], d * 17 + [0, 0, 44]]) + m.seat, 0.7, 4, obj=LIB)
        m.box("pollen", (0, 0, 0), (8.5, 2.2, 2.2), 0.9, rot((0, 0, 1), math.degrees(a) + 80), at=m.seat + d * 17 + [0, 0, 44.6], obj=LIB)
    m = new("tulip", 8)
    for k in range(6):
        petal(m, "tulip", k * 60, 3.5 - (k % 2), 58, 100, 47, 34, 0.40, 0.8, 0.22, nu=6, nv=7, seed=520 + k)
    for i, (n, le, wd) in enumerate((("leafrose", 46, 29), ("leaflong", 120, 26), ("leafdead", 52, 26), ("fern", 1, 1))):
        m = new(n, 9 + i)
        if n == "fern":                                            # a sprig with small white heads, for the filling
            for k in range(15):
                a, h = G.uniform(0, 360), G.uniform(40, 120)
                b = rot((0, 0, 1), a) @ np.array([G.uniform(6, 38), 0, h])
                m.tube("stalk", np.array([[0, 0, h * 0.35], b * [0.5, 0.5, 0.75], b]) + m.seat, 0.45, 3, caps=False, obj=LIB)
                m.lathe("breath", [(2.9, -0.4), (2.4, 1.6), (0, 2.6)], 5, rot((G.normal(), G.normal(), 0.1), 30), b + m.seat, obj=LIB)
            continue
        petal(m, n, 0, 0, 10, -28 if n != "leafdead" else -70, le, wd, 0.24, 1.6, 0.10, nu=3, nv=7, seed=540 + i, limp=8.0 if n == "leafdead" else 0)
    return book


# ------------------------------------------------------------------ bunches
def bunch(m, book, obj, at, lean, turn, kinds, n, seed, wrap="kraft", size=1.0, old=False, high=390.0):
    """A bunch in paper and cellophane. at: where the ends of its stalks stand; lean: degrees from upright, towards the fence; turn: round the upright axis."""
    g = np.random.default_rng(seed)
    M = rot((0, 0, 1), turn) @ rot((1, 0, 0), float(g.uniform(-15, 15))) @ rot((0, 1, 0), -lean)
    at = np.asarray(at, float)
    R_ = 88 * size
    tie = 0.33 * high
    out = lambda P: np.asarray(P, float) @ M.T + at  # noqa: E731
    heads = []
    for i in range(n):
        r = R_ * math.sqrt((i + 0.35) / n)
        a = i * 2.39996 + g.normal(0, 0.25)
        heads.append(np.array([r * math.cos(a), r * math.sin(a), high * (1.07 - 0.17 * (r / R_) ** 2) + g.normal(0, 15)]))
    for i, h in enumerate(heads):
        kind = kinds[i % len(kinds)]
        d = unit(np.array([h[0] * 1.5, h[1] * 1.5, 150.0]) + g.normal(0, 14, 3))
        if old:
            d = unit(d + np.array([g.uniform(0.1, 0.9), g.normal(0, 0.6), -g.uniform(0.2, 1.1)]))
        z = d
        x = unit(np.cross([0.2, 1, 0.1], z))
        T = np.stack([x, np.cross(z, x), z], 1) @ rot((0, 0, 1), g.uniform(0, 360))
        s = size * g.uniform(1.02, 1.32) * (1.0 if kind not in ("fern",) else 1.25)
        foot = np.array([-h[0] * 0.24 + g.normal(0, 5), -h[1] * 0.24 + g.normal(0, 5), g.uniform(0, 16)])
        if kind == "fern":
            m.copies(book[kind], M @ T * s, out([h - d * 88])[0], obj)
        else:
            m.copies(book[kind], M @ T * s, out([h])[0], obj)
            m.tube("stem", out(spline([foot, [h[0] * 0.05, h[1] * 0.05, tie], h * [0.62, 0.62, 0.72], h - d * 3], 9)), 1.9 * size, 5, obj=obj, dens=0.5)
        for _ in range(2 if kind != "fern" else 0):
            q = g.uniform(0.50, 0.86)
            p = np.array([h[0] * q * 0.9, h[1] * q * 0.9, tie + (h[2] - tie) * q])
            a = math.degrees(math.atan2(h[1], h[0])) + g.normal(0, 60)
            leaf = "leafdead" if old else ("leaflong" if kinds[0] in ("tulip", "lily") else "leafrose")
            m.copies(book[leaf], M @ rot((0, 0, 1), a) @ rot((0, 1, 0), -g.uniform(5, 55)) * size * g.uniform(0.8, 1.15), out([p])[0], obj)
    # the paper round it, open in front, folded over once; then the cellophane, longer, creased, its rim in points
    for part, mat, r1, hi, a0, a1, amp in (("wrap_" + wrap, "leaf", R_ + 10, high * g.uniform(0.74, 0.86), 0.85, TAU - 0.85, 5.0), ("film", "film", R_ + 22, high * g.uniform(0.92, 1.02), 0.10, TAU + 0.5, 9.0)):
        nu, nv = 30, 11
        t, v = np.meshgrid(np.linspace(a0, a1, nu), np.linspace(0, 1, nv), indexing="ij")
        r = np.interp(v, [0, 0.16, 0.30, 0.55, 1.0], [40, 24, 17 + 3, r1 * 0.62, r1]) * size ** 0.2
        r = r + amp * np.sin(t * (9 if part == "film" else 7) + 3 * v + seed) * sm(0.25, 0.9, v) + 3.5 * np.sin(t * 23) * (1 - v)
        z = v * hi * (1 + 0.10 * np.sin(t * (6 if part == "film" else 3) + seed)) * 1.0
        P = np.stack([r * np.cos(t), r * np.sin(t), 14 + z], -1)
        P += 5.5 * np.stack([fbm(P.reshape(-1, 3) + 50 * seed, 60, 20 + k, 3).reshape(t.shape) for k in range(3)], -1) * v[..., None]
        P = out(P.reshape(-1, 3)).reshape(P.shape)
        P[..., 2] = np.maximum(P[..., 2], 1.0)                      # it lies on the ground, not in it
        P[..., 0] = np.maximum(P[..., 0], 3.0 + 0.05 * P[..., 2] * 0)      # and against the wire
        m.grid(part, P, np.stack([t * 60, v * hi], -1), np.stack([t, v, 0 * t + seed], -1), flip=True, obj=obj + ("|film" if mat == "film" else ""), dens=0.55, smooth=70)
    # a ribbon round the waist, with two tails
    a = np.linspace(0, TAU, 21)
    col = "ribbon%d" % (seed % 3)
    webbing(m, col, out(np.stack([(23 + 1.4 * np.sin(5 * a)) * np.cos(a), (23 + 1.4 * np.sin(5 * a)) * np.sin(a), 14 + 0.27 * high + 1.5 * np.sin(a)], 1)), M @ [0, 0, 1.0], 13, 1.0, obj=obj, dens=0.6, smooth=70)
    for s in (-1, 1):
        q = out(spline([(23, 3 * s, 14 + 0.27 * high), (33, 9 * s, 0.24 * high), (38, 17 * s, 0.15 * high), (44 + 6 * s, 25 * s, 0.05 * high)], 9))
        q[:, 2] = np.maximum(q[:, 2], 2)
        webbing(m, col, q, M @ [0.2, 1.0, 0.3 * s], 13, 0.8, obj=obj, dens=0.6, smooth=70)


def light(m, obj, at, seed, jar=False, tipped=False):
    """A tea light, burnt out. Some stand in a jam jar with rain in it."""
    g = np.random.default_rng(seed)
    M = rot((0, 0, 1), g.uniform(0, 360)) @ (rot((0, 1, 0), 78) if tipped else np.eye(3))
    a = np.array(at, float) + ([0, 0, 18] if tipped else [0, 0, 4.5 if jar else 0.2])
    low = g.uniform(4.0, 9.5)
    m.lathe("tin", [(0, 0), (18, 0), (18.8, 0.8), (19.2, 15.4), (19.9, 16), (19.2, 16.3), (18.6, 15.4), (18.4, low)], 22, M, a, cuts=[1], obj=obj, dens=1.1)
    m.lathe("wax", [(18.4, low), (12, low - 0.9), (5, low - 1.6), (2, low - 0.6), (0, low - 0.5)], 22, M, a, obj=obj, dens=1.1)
    m.tube("wick", np.array([[0, 0, low - 1], [0.6, 0, low + 3], [2.4, 0.6, low + 6]]) @ M.T + a, 0.7, 5, obj=obj)
    if jar:
        m.lathe("glass", [(0, 0.6), (30, 0.6), (33, 4), (33.5, 72), (29, 82), (29, 92), (30, 93.5)], 26, at=(at[0], at[1], 0), obj=obj + "|film", dens=0.7)
        m.lathe("glass", [(29.2, 92), (27.2, 90), (27.2, 82), (31.4, 71), (31, 6), (28, 3.6), (0, 3.6)], 26, at=(at[0], at[1], 0), obj=obj + "|film", dens=0.7)


# ------------------------------------------------------------------ what is written
def note(i):
    k = 5
    w, h = (210, 148) if i != 3 else (297, 210)
    im = np.ones((h * k, w * k, 3), F) * np.array([(0.93, 0.92, 0.88), (0.90, 0.87, 0.78), (0.93, 0.93, 0.92), (0.94, 0.94, 0.92)][i], F)
    im *= (0.97 + 0.05 * W.clouds(h * k, w * k, 200, 70 + i))[..., None]
    a = np.zeros((h * k, w * k), F)
    T = {0: (("To the one on the rope,", 18, 40, 22), ("you got my mum out.", 18, 70, 22), ("Thank you. Thank you.", 18, 100, 22), ("Ruth, 3B", 122, 130, 20)),
         1: (("Thinking of all of you", 16, 46, 14.5), ("at Halloran Court.", 16, 80, 14.5), ("From everybody at No 14", 16, 122, 12)),
         2: (("There is a room at ours", 14, 44, 14.5), ("for as long as you need.", 14, 78, 14.5), ("Ask for Bridie, Mill Lane.", 14, 120, 12.5))}
    if i < 3:
        for j, (t, x, y, px) in enumerate(T[i]):
            W.script(a, t, x * k, y * k, px * k, "ReenieBeanie.ttf" if i == 0 else "HomemadeApple-Regular.ttf", 90 + 10 * i + j, bold=1 if i else 2, a=0.92)
            if i:
                pass
        run = cv2.GaussianBlur(a, (0, 0), 2.2 * k) * np.clip((W.clouds(h * k, w * k, 160, 80 + i) - 0.52) * 6, 0, 1)
        W.ink(im, run, (0.25, 0.30, 0.55), 0.6)
        W.ink(im, a, ((0.10, 0.12, 0.35), (0.07, 0.07, 0.10), (0.35, 0.07, 0.14))[i], 0.94)
        return im
    # a bus, as somebody of six sees it: number, driver, faces, a sun, and the hole crossed out
    r = np.random.default_rng(4)
    red, blk, yel, blu, grn, skin = (np.zeros((h * k, w * k), F) for _ in range(6))
    line = lambda lay, q, wd, al=0.85: W.stroke(lay, W.smooth(np.array(q, float) * k + r.normal(0, 0.5 * k, (len(q), 2)), 26), wd * k, al)  # noqa: E731
    for y in np.arange(74, 152, 3.0):                                # wax crayon, filled in with a fist
        line(red, [(58 + r.uniform(-3, 3), y + r.uniform(-2, 2)), (140, y + r.uniform(-2, 2)), (236 + r.uniform(-4, 4), y + r.uniform(-3, 3))], 2.6, r.uniform(0.35, 0.8))
    line(blk, [(56, 72), (57, 152), (238, 154), (240, 73), (56, 71)], 1.7)
    for x in (68, 103, 138, 173):
        line(blk, [(x, 84), (x, 110), (x + 26, 111), (x + 27, 83), (x, 84)], 1.4)
        t = np.linspace(0, TAU, 14)
        W.stroke(skin, np.stack([(x + 13 + 6 * np.cos(t)) * k, (99 + 7 * np.sin(t)) * k], 1), 5 * k, 0.9)
        W.stroke(blk, np.stack([(x + 13 + 8 * np.cos(t)) * k, (99 + 9 * np.sin(t)) * k], 1), 1.0 * k, 0.9)
        for e in (-3, 3):
            W.stroke(blk, np.array([(x + 13 + e, 97), (x + 13.4 + e, 97.6)]) * k, 1.8 * k, 0.95)
        line(blk, [(x + 8.5, 102), (x + 13, 105), (x + 17.5, 102)], 1.1)
    line(blk, [(208, 84), (208, 150), (232, 151), (232, 84), (208, 84)], 1.4)
    for x in (92, 198):
        t = np.linspace(0, TAU, 20)
        for q in (13, 9, 5):
            W.stroke(blk, np.stack([(x + q * np.cos(t)) * k, (156 + q * np.sin(t)) * k], 1), 3.2 * k, 0.75)
    W.write(blk, "41", 60 * k, 68 * k, 20 * k, 2.6 * k, 3)
    t = np.linspace(0, TAU, 22)
    for q in (4, 9, 14):
        W.stroke(yel, np.stack([(262 + q * np.cos(t)) * k, (34 + q * np.sin(t)) * k], 1), 5 * k, 0.8)
    for b in np.linspace(0, TAU, 11)[:-1]:
        line(yel, [(262 + 21 * math.cos(b), 34 + 21 * math.sin(b)), (262 + 32 * math.cos(b), 34 + 32 * math.sin(b))], 2.4)
    for x in np.arange(8, 290, 5.5):
        line(grn, [(x, 190), (x + r.uniform(-2, 2), 174 + r.uniform(-4, 4))], 2.0, 0.7)
    W.write(blu, "THANK YOU GARETH", 34 * k, 34 * k, 15 * k, 2.4 * k, 7, loose=1.9, climb=0.03)
    W.write(blu, "FROM NOAH AGE 6", 92 * k, 206 * k, 11 * k, 2.0 * k, 8, loose=1.9)
    grain = np.clip((W.clouds(h * k, w * k, 5, 3, 2) - 0.32) * 4, 0, 1)            # the crayon only touches the tooth of the paper
    for lay, c in ((red, (0.80, 0.10, 0.09)), (yel, (0.96, 0.78, 0.10)), (grn, (0.20, 0.55, 0.18)), (skin, (0.90, 0.66, 0.50)), (blu, (0.10, 0.22, 0.62)), (blk, (0.08, 0.08, 0.10))):
        W.ink(im, lay * (0.35 + 0.65 * grain), c, 0.95)
    return im


NOTES = {"note0": 0, "note1": 1, "note2": 2, "note3": 3}


def sheet(m, obj, i, at, M, fly=0.0):
    """A sheet in a plastic sleeve, held to the wire by two cable ties. at: its upper edge, in the middle."""
    w, h = (210.0, 148.0) if i != 3 else (297.0, 210.0)
    y, s = np.meshgrid(np.linspace(-0.5, 0.5, 9), np.linspace(0, 1, 9), indexing="ij")
    bow = 6 * np.sin(s * math.pi) * (1 - 2 * np.abs(y)) + fly * s ** 2 * (0.4 + y) + 3 * np.sin(y * 7 + i) * s

    def lay(a, b, x, up):
        return np.stack([x + bow, y * a, up - s * b], -1) @ M.T + at
    P = lay(w, h, 6.0, -5)
    L = np.stack([y * w, (0.5 - s) * h, 0 * s], -1)
    m.grid("note%d" % i, P, np.stack([y * w, -s * h], -1), L, flip=True, obj=obj, dens=1.9, smooth=80, keep=False)
    m.grid("noteback", P - (M @ [0.5, 0, 0]), np.stack([y * w, -s * h], -1), L, flip=False, obj=obj, dens=0.25, smooth=80)
    for x in (7.4, 4.0):
        m.grid("sleeve", lay(w + 14, h + 16, x, 3), np.stack([y * w, -s * h], -1), np.stack([y, s, 0 * s + i], -1), flip=True, obj=obj + "|film", dens=0.8, smooth=80)
    for e in (-1, 1):
        a = np.linspace(0, TAU, 13)
        c = np.array([1.0, e * (w / 2 - 8), 2.0])
        m.tube("tie", (np.stack([c[0] + 7.5 * np.cos(a), c[1] + 0.8 * np.sin(a), c[2] + 6.5 * np.sin(a)], 1)) @ M.T + at, 1.1, 5, caps=False, obj=obj)
        m.tube("tie", spline([c + [8, 0, 0], c + [22, e * 4, 6], c + [38, e * 14, -3]], 7) @ M.T + at, 0.9, 5, obj=obj)


def scarf(m, obj, at):
    """Knitted, wound once round the wire and tied, two ends hanging."""
    a = np.array(at, float)
    q = spline([(-16, -4, 30), (-20, 10, 0), (8, 16, -16), (26, 4, -6), (24, -14, 14), (2, -18, 28), (-16, -4, 30)], 26)
    webbing(m, "scarfk", a + q, [0.15, 0.55, 1.0], 66, 17, obj=obj, dens=0.8, smooth=80)
    for s, le in ((-1, 520), (1, 430)):
        t = np.linspace(0, 1, 22)
        P = np.stack([22 + 14 * np.sin(t * 3) - 9 * t, s * (16 + 44 * t ** 0.7) + 7 * np.sin(t * 7 + s), -10 - le * t], 1)
        ac = np.stack([0.55 * np.sin(t * 5 + s), np.ones(22), 0.25 * s * np.cos(t * 4)], 1)
        webbing(m, "scarf", a + P, ac, 118, 9, obj=obj, dens=0.8, smooth=80)
        e = a + P[-1]
        for i in range(13):
            o = np.array([0, (i - 6) * 9.0, 0])
            m.tube("fringe", spline([e + o + [0, 0, 6], e + o + G.normal(0, 2.5, 3) + [0, 0, -24], e + o + G.normal(0, 6, 3) + [0, 0, -58]], 5), 2.3, 5, obj=obj, dens=0.7)


def fallen(m, book, obj, y0, y1, n, seed):
    g = np.random.default_rng(seed)
    for _ in range(n):
        k = str(g.choice(["leafrose", "leafdead", "leafdead"]))
        m.copies(book[k], rot((0, 0, 1), g.uniform(0, 360)) @ rot((1, 0, 0), g.uniform(-12, 12)) * g.uniform(0.35, 0.8), (g.uniform(40, 330), g.uniform(y0, y1), 5 + g.uniform(0, 3)), obj)


def fence():
    """A panel of a site fence, 3.45 x 2.00 m: round tube, thin wire, two feet of rubber concrete, a clip. Not new."""
    m = K.Mesh(1200)
    k = dict(obj=OF, dens=0.6)
    for y in (-1700, 1700):
        m.tube("zinc", np.array([(0, y, 30), (0, y, 700), (0, y, 1400), (0, y, 1990)], float), 19, 14, **k)
        m.box("foot", (0, y, 62), (230, 640, 124), 18, rot((0, 0, 1), 90), seg=2, obj=OF, dens=0.5)
    for z in (172, 1985):
        m.tube("zinc", np.array([(0, -1700, z), (0, 0, z), (0, 1700, z)], float), 15, 12, **k)
    for y in np.arange(-1650, 1651, 50.0):
        m.tube("wire", np.array([(1.8, y, 176), (1.8, y, 1080), (1.8, y, 1980)]), 1.6, 5, caps=False, obj=OF, dens=0.35)
    for z in np.arange(330, 1981, 235.0):
        for dz in (0, 26) if int(z) % 2 == 0 else (0,):
            m.tube("wire", np.array([(-1.4, -1692, z + dz), (-1.4, 0, z + dz), (-1.4, 1692, z + dz)]), 1.6, 5, caps=False, obj=OF, dens=0.35)
    m.box("clip", (0, 1722, 1500), (64, 26, 44), 5, obj=OF, dens=0.9)
    m.lathe("clip", [(0, -44), (9, -44), (9, 44), (0, 44)], 10, rot((0, 1, 0), 90), (0, 1744, 1500), cuts=[1, 2], obj=OF, dens=0.9)
    return m


def build():
    book = pattern()
    m = K.Mesh(900)
    for b in book.values():
        for i in b.isl:
            i["obj"] = LIB
        m += b
    # A: the big heap on the ground
    bunch(m, book, OA, (185, -455, 3), 27, 20, ("rose", "rosebud", "rose"), 11, 21, "kraft", 1.05)
    bunch(m, book, OA, (150, -235, 3), 21, -14, ("daisy", "fern", "carnation", "daisy"), 13, 22, "white", 1.0)
    bunch(m, book, OA, (215, 5, 3), 33, 22, ("rosedead", "daisydead", "rosedead"), 10, 23, "kraft", 1.0, old=True, high=360)
    bunch(m, book, OA, (190, 235, 3), 24, -6, ("lily", "fern", "lily", "rosebud"), 9, 24, "white", 1.05, high=430)
    bunch(m, book, OA, (255, 470, 3), 38, -27, ("gerbera", "carnation", "fern"), 11, 25, "tissue", 1.0)
    bunch(m, book, OA, (330, 90, 14), 62, 26, ("carnation", "carnation", "fern"), 10, 26, "tissue", 0.92, high=330)
    for i, (x, y, j, t) in enumerate(((392, -300, True, False), (440, -210, False, False), (398, -120, False, False), (470, -95, False, True), (452, 290, True, False), (418, 395, False, False), (485, 340, False, False))):
        light(m, OA, (x, y, 0), 40 + i, j, t)
    sheet(m, OA, 1, np.array([5.0, -60, 860.0]), rot((1, 0, 0), 3), 12)
    fallen(m, book, OA, -560, 560, 22, 5)
    # B: tied to the wire: the scarf, the bus, one bunch by its waist
    scarf(m, OB, (3, -330, 1235))
    sheet(m, OB, 3, np.array([5.0, 95, 1420.0]), rot((1, 0, 0), -4), 16)
    sheet(m, OB, 0, np.array([5.0, 330, 1130.0]), rot((1, 0, 0), 5), 20)
    bunch(m, book, OB, (92, -40, 640), 9, 12, ("tulip", "tulip", "fern"), 11, 31, "tissue", 0.95, high=370)
    bunch(m, book, OB, (195, 250, 3), 29, -19, ("rose", "fern", "rosebud", "carnation"), 11, 32, "kraft", 1.0)
    bunch(m, book, OB, (215, -170, 3), 36, 25, ("daisydead", "rosedead"), 9, 33, "white", 0.95, old=True, high=350)
    for i, (x, y, j, t) in enumerate(((360, 60, True, False), (405, 128, False, False), (372, -60, False, False))):
        light(m, OB, (x, y, 0), 60 + i, j, t)
    fallen(m, book, OB, -400, 420, 14, 6)
    # C: the small one, the oldest
    bunch(m, book, OC, (210, -140, 3), 35, 17, ("rosedead", "rosedead", "daisydead"), 9, 41, "kraft", 1.0, old=True, high=370)
    bunch(m, book, OC, (170, 120, 3), 24, -15, ("daisy", "daisy", "fern", "gerbera"), 11, 42, "white", 0.92, high=350)
    sheet(m, OC, 2, np.array([5.0, 30, 1010.0]), rot((1, 0, 0), -2), 10)
    h = np.array([26, -205, 905.0])                                 # one rose, threaded through the wire
    m.copies(book["rose"], rot((0, 1, 0), 38) @ rot((1, 0, 0), 14) * 0.95, h, OC)
    m.tube("stem", spline([h, h + [-20, 3, -50], h + [-31, 10, -160], h + [-14, 26, -300]], 12), 1.9, 6, obj=OC)
    m.copies(book["leafrose"], rot((0, 0, 1), 40), h + [-22, 5, -90], OC)
    m.copies(book["leafrose"], rot((0, 0, 1), -70), h + [-29, 9, -150], OC)
    for i, (x, y, j, t) in enumerate(((345, 10, True, False), (392, 78, True, False), (365, -92, False, False))):
        light(m, OC, (x, y, 0), 80 + i, j, t)
    fallen(m, book, OC, -330, 330, 12, 7)
    m += fence()
    return m


# ------------------------------------------------------------------ paint
def paint(A):
    p, l, q = A.p, A.l, A.on
    n1, n2, n3 = fbm(p, 26, 1, 3), fbm(p, 7, 2, 4), fbm(p, 1.6, 3, 3)
    u, v, k = l[:, 0], l[:, 1], l[:, 2]
    one = (np.sin(k * 12.9898) * 43758.5453) % 1                    # a number for every petal
    veins = np.abs(np.sin(u * 9 + v * 2)) ** 6
    P = {"rose": ((0.30, 0.012, 0.020), (0.46, 0.030, 0.045)), "rosebud": ((0.52, 0.20, 0.20), (0.62, 0.38, 0.33)), "carnation": ((0.60, 0.23, 0.30), (0.70, 0.46, 0.49)), "daisy": ((0.70, 0.69, 0.62), (0.74, 0.73, 0.70)),
         "gerbera": ((0.66, 0.26, 0.015), (0.72, 0.36, 0.03)), "lily": ((0.66, 0.62, 0.50), (0.74, 0.72, 0.67)), "tulip": ((0.62, 0.40, 0.04), (0.72, 0.52, 0.08)), "rosedead": ((0.115, 0.034, 0.018), (0.20, 0.090, 0.040)), "daisydead": ((0.34, 0.25, 0.14), (0.42, 0.33, 0.20))}
    for n, (a, b) in P.items():
        m = q(n)
        c = mix(np.array(a), np.array(b), np.clip(v + 0.35 * n2, 0, 1)[:, None])
        A.lay(m * 1.0, c * (1 + 0.22 * (one - 0.5) + 0.12 * n2 - 0.10 * veins)[:, None], 0.62 + 0.08 * n2, 0.0)
        A.h += m * (0.05 * veins + 0.05 * n3)
        dead = n.endswith("dead")
        # three days: the rims go first
        rim = np.maximum(sm(0.80, 1.0, v), sm(0.72, 1.0, np.abs(u)) * v)
        A.lay(m * sm(0.35, 0.9, rim + 0.55 * n2 + (0.5 if dead else -0.10) + 0.4 * (one - 0.6)) * (0.85 if dead else 0.60), (0.115, 0.062, 0.028), 0.8)
        A.lay(m * sm(0.75, 0.2, A.ao) * 0.35, np.array(a) * 0.30, 0.8)
    A.lay(q("lily") * sm(0.55, 0.1, np.abs(u)) * sm(0.02, 0.35, v) * sm(0.9, 0.5, v) * 0.45, (0.55, 0.30, 0.34), 0.6)
    A.lay(q("lily") * sm(0.35, 0.0, v) * 0.6, (0.40, 0.45, 0.12), 0.6)
    for n, c in (("daisyeye", (0.60, 0.36, 0.02)), ("gerberaeye", (0.10, 0.045, 0.015)), ("daisydeadeye", (0.12, 0.07, 0.03)), ("breath", (0.66, 0.65, 0.60)), ("stalk", (0.13, 0.21, 0.07)), ("stamen", (0.42, 0.46, 0.18)), ("pollen", (0.30, 0.10, 0.012)), ("sepal", (0.07, 0.15, 0.04))):
        A.lay(q(n) * 1.0, np.array(c) * (1 + 0.5 * n3 + 0.2 * n2)[:, None], 0.8, 0.0)
        A.h += q(n) * 0.35 * n3
    for n, c in (("leafrose", (0.036, 0.105, 0.028)), ("leaflong", (0.055, 0.140, 0.040)), ("leafdead", (0.135, 0.105, 0.040))):
        m = q(n)
        side = np.abs(np.sin((v * 11 - np.abs(u) * 3.0) * math.pi)) ** 8 if n != "leaflong" else np.abs(np.sin(u * 14)) ** 8
        mid = np.exp(-(u / 0.055) ** 2)
        A.lay(m * 1.0, np.array(c) * (1 + 0.35 * n2 + 0.55 * mid + 0.25 * side)[:, None], 0.50 + 0.1 * n2, 0.0)
        A.h += m * (-0.18 * side - 0.3 * mid)
        A.lay(m * sm(0.5, 1.0, np.abs(u) + 0.6 * n2) * 0.45, (0.15, 0.105, 0.035), 0.8)
    A.lay(q("stem") * 1.0, np.array([0.042, 0.082, 0.028]) * (1 + 0.4 * n2)[:, None], 0.55, 0.0)
    # papers and ribbons
    for n, c, r in (("wrap_kraft", (0.40, 0.265, 0.145), 0.85), ("wrap_white", (0.66, 0.655, 0.63), 0.80), ("wrap_tissue", (0.52, 0.36, 0.42), 0.88)):
        m = q(n)
        cr = fbm(p, (46, 46, 90), 21, 4, 0.55, 1)
        A.lay(m * 1.0, np.array(c) * (1 + 0.14 * n1 + 0.10 * cr + 0.08 * n3)[:, None], r, 0.0)
        A.h += m * 1.1 * cr
        if n == "wrap_kraft":
            A.c *= 1 - (m * 0.10 * (np.sin(u * 60 / 2.2 * TAU / 2) > 0))[:, None]
        A.lay(m * sm(0.34, 0.04, v + 0.3 * n1) * 0.55, np.array(c) * 0.42, 0.75)                # soaked from below
    for i, c in enumerate(((0.55, 0.50, 0.42), (0.30, 0.035, 0.05), (0.12, 0.17, 0.32))):
        A.lay(q("ribbon%d" % i) * 1.0, np.array(c) * (1 + 0.2 * n2 + 0.10 * np.sin(l[:, 1] * 9))[:, None], 0.42, 0.0)
    # notes
    for n, i in NOTES.items():
        j = np.where(q(n))[0]
        im = note(i)
        w, h = (210, 148) if i != 3 else (297, 210)
        s = im.shape[1] / w
        im = cv2.GaussianBlur(im, (0, 0), max(0.3, 0.42 * s * A.mmpp[j[0]]))
        c = sample(im, ((l[j, 0] + w / 2) * s - 0.5).astype(F), ((h / 2 - l[j, 1]) * s - 0.5).astype(F))
        A.c[j] = np.where(c <= 0.04045, c / 12.92, ((np.clip(c, 0, 1) + 0.055) / 1.055) ** 2.4) * 0.86
        A.r[j] = 0.85
    A.lay(q("noteback") * 1.0, (0.62, 0.61, 0.58), 0.85)
    # knitted: rows of little V, broad stripes of wine and cream, bobbles
    s = q("scarf", "scarfk", "fringe")
    a, b = l[:, 0], l[:, 1]
    st, ro = b / 5.4, a / 4.2
    vv = np.abs((st % 1) - 0.5) * 2
    row = (ro + 0.75 * vv) % 1
    kn = np.sqrt(np.clip(1 - (2 * row - 1) ** 2, 0, 1)) * np.sqrt(np.clip(1 - (2 * ((st * 2) % 1) - 1) ** 2, 0, 1)) ** 0.5
    stripe = ((a / 62).astype(int) % 2 == 0)
    c = np.where(stripe[:, None], [[0.155, 0.020, 0.032]], [[0.52, 0.44, 0.31]])
    c = np.where(q("fringe")[:, None], [[0.155, 0.020, 0.032]], c)
    A.lay(s * 1.0, c * (0.62 + 0.50 * kn + 0.22 * n3 + 0.10 * n1)[:, None], 0.96, 0.0)
    A.h += s * (1.1 * kn + 0.20 * n3)
    A.lay(s * sm(0.05, 0.4, fbm(p, 60, 31, 4)) * 0.30, (0.11, 0.080, 0.055), 0.95)
    # lights
    X.steel(A, q("tin"), 41, 0.66, 0.34, age=0.3, film=0.2, stain=0.1, pits=0.0)
    m = q("wax")
    A.lay(m * 1.0, np.array([0.66, 0.635, 0.56]) * (1 + 0.06 * n2)[:, None], 0.38, 0.0)
    A.lay(m * sm(9, 2, l[:, 1] + 4 * n2) * 0.7, (0.20, 0.17, 0.13), 0.5)
    A.lay(q("wick", "tie") * 1.0, (0.018, 0.017, 0.016), 0.7, 0.0)
    # the fence
    z = q("zinc", "wire", "clip")
    X.steel(A, z, 51, 0.40, 0.50, age=0.6, film=0.35, stain=0.25, pits=0.0)
    f1, _, j = K.cells(p, 17, 52)
    A.lay(z * 0.35 * j, (0.50, 0.51, 0.52), 0.42, 1.0)
    A.lay(z * sm(0.18, 0.42, fbm(p, (40, 40, 90), 53, 4) + 0.2 * sm(300, 20, p[:, 2])) * 0.6, np.array([0.135, 0.062, 0.028]) * (1 + 0.6 * n3)[:, None], 0.85, 0.1)
    t = q("foot")
    A.lay(t * 1.0, np.array([0.042, 0.041, 0.040]) * (1 + 0.5 * n2 + 0.9 * np.clip(n3, 0, 1))[:, None], 0.90, 0.0)
    A.h += t * 0.7 * n3
    A.lay(t * sm(-0.1, 0.4, n1 + 0.4 * np.clip(A.n[:, 2], 0, 1)) * 0.55, (0.19, 0.155, 0.115), 0.95)
    A.ao[:] = np.clip(mix(A.ao, 1.0, 0.15), 0, 1)


def paint_film(A):
    """Cellophane, sleeves, jars. The alpha says how much one sees of it: creases white, the rest nearly nothing."""
    p, l, q = A.p, A.l, A.on
    A.c[:] = (0.78, 0.80, 0.82)
    A.r[:] = 0.14 + 0.08 * fbm(p, 9, 1, 3)
    cr = fbm(p, (38, 38, 70), 2, 5, 0.62, 1)
    fine = fbm(p, (11, 11, 26), 3, 3, 0.6, 1)
    f = q("film")
    line = sm(0.48, 0.86, cr) + 0.5 * sm(0.55, 0.9, fine)
    A.h += f * (2.2 * cr + 0.5 * fine)
    A.a[:] = np.where(f, 0.05 + 0.17 * line + 0.30 * sm(0.97, 0.995, l[:, 1]), A.a)
    A.lay(f * line * 0.35, (0.90, 0.92, 0.94), 0.2)
    # drops of last night's rain on it
    f1, _, i = K.cells(p, 11, 4)
    d = (f | q("sleeve")) * sm(0.20, 0.12, f1 / (0.35 + 0.8 * i)) * (i > 0.62)
    A.h += d * 0.9 * np.sqrt(np.clip(1 - (f1 / 0.2) ** 2, 0, 1))
    s = q("sleeve")
    edge = np.maximum(np.abs(l[:, 0]) * 2, np.abs(l[:, 1] * 2 - 1))
    A.h += s * 0.9 * fbm(p, 55, 5, 3)
    A.a[:] = np.where(s, 0.05 + 0.26 * sm(0.945, 0.985, edge) + 0.09 * sm(0.45, 0.8, fine), A.a)
    g = q("glass")
    A.r += g * (0.06 - A.r)
    A.a[:] = np.where(g, 0.07 + 0.16 * sm(0.0, 0.5, fbm(p, 16, 6, 4)) + 0.18 * (l[:, 2] < 5), A.a)
    A.lay(g * 0.6 * (l[:, 2] < 60) * sm(0.0, 0.4, fbm(p, 12, 7, 3)), (0.20, 0.175, 0.15), 0.35)
    A.a[:] = np.clip(np.maximum(A.a, 0.25 * d), 0.03, 0.85)


if __name__ == "__main__":
    if "notes" in sys.argv:
        ims = [note(i) for i in range(4)]
        hh = 520
        cv2.imwrite("/tmp/cordon/w/notes.jpg", (np.hstack([cv2.resize(x, (int(x.shape[1] * hh / x.shape[0]), hh), interpolation=cv2.INTER_AREA) for x in ims]) * 255).clip(0, 255).astype(np.uint8)[..., ::-1])
        sys.exit()
    m = build()
    a, b = K.Mesh(), K.Mesh()
    for i in m.isl:
        (b if i["obj"].endswith("|film") else a).isl.append(i)
    A = K.Atlas(a, 2048, name="Flowers", rays=24, far=26.0)
    paint(A)
    A.save("Flowers")
    B = K.Atlas(b, 2048, name="Film", rays=1, far=1.0)
    B.ao[:] = 1
    paint_film(B)
    B.save("Film", alpha=True)
    bpy = K.bpy_()
    M1, M2 = bpy.data.materials.new("M_Cordon_Flowers"), bpy.data.materials.new("M_Cordon_Film")
    for o in (OA, OB, OC, OF):
        ob = [A.object(o, o, M1)] + ([B.object(o + "|film", o + "f", M2)] if o != OF else [])
        for x in bpy.context.view_layer.objects:
            x.select_set(x in ob)
        bpy.context.view_layer.objects.active = ob[0]
        if len(ob) > 1:
            bpy.ops.object.join()
        bpy.ops.export_scene.fbx(filepath=os.path.join(K.OUT, o + ".fbx"), use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, path_mode="STRIP")
        print("%s: %d triangles" % (o, len(ob[0].data.polygons)), flush=True)
        bpy.data.objects.remove(ob[0])
    if "look" in sys.argv:
        K.stage(1.0, sun=1.2, floor=True)
        t1, t2 = K.textured("Flowers"), K.textured("Film", True)
        for o, y in ((OA, 0), (OB, 1.25), (OC, -1.05)):
            A.object(o, mat=t1).location = (0, y, 0)
            B.object(o + "|film", o + "f", t2).location = (0, y, 0)
        A.object(OF, mat=t1)
        K.shoot("/tmp/cordon/w/Flowers.png", (3000, 250, 1500), (0, 200, 640), 34, (1300, 800), 12)
        K.shoot("/tmp/cordon/w/Flowers2.png", (1050, -420, 800), (120, -160, 300), 34, (1000, 800), 12)
