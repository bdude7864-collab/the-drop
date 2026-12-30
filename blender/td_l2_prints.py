# ==========================================================================
#  THE DROP  -  wet clay off a man's boots, for the boards the last looter on Dalton Street works on
#    T_L2_ClayPrints_BC.png   1.60 x 0.80 m (1280 x 640 px, 1.25 mm a pixel), alpha: how much clay lies there. He steps on at the left edge: the first
#                             prints are thick and wiped, each one after them has less to give; round the middle he has turned on his heels
#    T_L2_ClayKnee_BC.png     0.80 x 0.80 m: where he has knelt and shifted, one knee and the toe of the other boot
#      python blender/td_l2_prints.py <out folder, default export/L2>             (Python with numpy, scipy and Pillow; not Blender)
# ==========================================================================
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "export", "L2")
MM = 1.0 / 1.25


def field(h, w, size, seed, octaves=4):
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        s = max(1.5, size / 2 ** o)
        g = r.random((int(h / s) + 4, int(w / s) + 4)).astype(np.float32)
        out += amp * ndi.zoom(g, s, order=3)[: h, : w]
        tot += amp
        amp *= 0.55
    out /= tot
    return np.clip((out - out.mean()) / (out.std() * 5.0) + 0.5, 0, 1)


def boot(k, left):
    """The sole of a work boot, 305 mm long, heel to the left: how much each spot presses (1) and its lugs. k pixels a millimetre."""
    w, h = int(330 * k), int(130 * k)
    x, y = np.meshgrid((np.arange(w) / k - 12.0), (np.arange(h) / k - 65.0))
    y = -y if left else y
    c = np.interp(x, [0, 40, 90, 150, 210, 260, 305], [0, 0, 1, 4, 7, 5, 0])               # the sole's middle line bends inwards
    half = np.interp(x, [-1, 0, 8, 30, 60, 95, 130, 170, 215, 255, 285, 300, 305, 306], [0, 14, 27, 35, 35, 30, 32, 41, 48, 46, 37, 22, 0, 0])
    d = half - np.abs(y - c)
    body = np.clip(d / 2.0, 0, 1)
    arch = np.clip((np.abs(x - 112) - 22) / 6.0, 0, 1)                                       # nothing under the instep
    rim = (d < 9) & (d > 0)
    lug = ((np.abs(((x + 0.55 * np.abs(y - c)) % 21.0) - 10.5) < 6.6) & (np.abs(y - c) > 3.0))
    side = ((x % 17.0) > 5.0)
    s = np.where(rim, side, lug) * body * arch
    return ndi.gaussian_filter(s.astype(np.float32), 0.7 * k), body * arch


def stamp(A, k, x, y, turn, left, much, slip, r):
    s, body = boot(k, left)
    t = Image.fromarray((np.clip(s * 0.85 + body * 0.15 * much, 0, 1) * 255).astype(np.uint8)).rotate(-turn, expand=True, resample=Image.BICUBIC)
    m = np.asarray(t, np.float32) / 255.0
    if slip:                                                               # his foot slid a little as it took the weight
        n = int(slip * k)
        a = np.radians(turn)
        acc = np.zeros_like(m)
        for i in range(0, n + 1, 2):
            acc = np.maximum(acc, ndi.shift(m, (-np.sin(a) * i * 0.4, -np.cos(a) * i), order=1) * (1 - 0.6 * i / (n + 1)))
        m = acc
    # the lugs do not press alike: heel and ball, the outer side
    hh, ww = m.shape
    m = m * (0.35 + 0.9 * field(hh, ww, 60 * k, int(r.integers(1 << 30)), 3))
    x0, y0 = int(x * k - ww / 2), int(y * k - hh / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(A.shape[1], x0 + ww), min(A.shape[0], y0 + hh)
    if xb > xa and yb > ya:
        A[ya:yb, xa:xb] = np.maximum(A[ya:yb, xa:xb], m[ya - y0:yb - y0, xa - x0:xb - x0] * much)


def finish(name, A, smear, seed, clods):
    h, w = A.shape
    r = np.random.default_rng(seed)
    grain, broad = field(h, w, 6, seed + 1, 3), field(h, w, 46, seed + 2, 4)
    a = np.clip(A * (0.35 + 1.3 * grain) * 1.35 - 0.10, 0, 1)
    a = np.maximum(a, np.clip(smear * (0.2 + 1.2 * broad) * (0.5 + 0.8 * grain) - 0.05, 0, 0.85))
    lit = np.zeros((h, w), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(clods):                                                 # what fell off the welts, lying as crumbs
        i = r.integers(h * w)
        for _t in range(40):
            i = r.integers(h * w)
            if A.flat[i] + smear.flat[i] > 0.25 * r.random():
                break
        y, x, s = i // w + r.normal(0, 14), i % w + r.normal(0, 14), 0.8 + 5.0 * r.random() ** 4
        x0, x1, y0, y1 = int(max(0, x - 8)), int(min(w, x + 9)), int(max(0, y - 8)), int(min(h, y + 9))
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        dx, dy = xx[y0:y1, x0:x1] - x, (yy[y0:y1, x0:x1] - y) * (0.7 + 0.6 * r.random())
        d = np.clip((s - np.hypot(dx, dy)) * 1.5, 0, 1)
        lit[y0:y1, x0:x1] = np.where(d > 0.3, 0.16 - 0.22 * dy / s, lit[y0:y1, x0:x1])
        a[y0:y1, x0:x1] = np.maximum(a[y0:y1, x0:x1], d)
    g = ndi.gaussian_filter(a, 1.0)
    shade = np.gradient(g)[0] * -0.55 + lit                                # its thickness catches the light a little
    rgb = np.array([0.235, 0.165, 0.105], np.float32) * (0.72 + 0.5 * broad[..., None]) * (1 + np.clip(shade, -0.5, 0.6))[..., None]
    f = np.minimum(1, np.minimum(np.arange(h)[:, None], np.arange(h)[::-1, None]) / 8.0) * np.minimum(1, np.arange(w)[None, ::-1] / 8.0)
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(a * 0.94 * f, 0, 1)])
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + "_BC.png"))
    print(name, w, h, "covered %.2f" % (a > 0.1).mean())


def prints():
    k, r = MM, np.random.default_rng(3)
    w, h = 1280, 640
    A, S = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for x, y, t, left, much, slip in ((90, 250, 6, True, 1.0, 34), (70, 470, -9, False, 1.0, 22), (430, 300, 14, True, 0.80, 0), (640, 520, -4, False, 0.66, 12), (980, 330, 24, True, 0.52, 0), (1120, 560, 38, False, 0.42, 18),
                                      (1180, 300, 92, True, 0.36, 26), (820, 180, 196, False, 0.30, 0), (330, 610, 183, True, 0.24, 0)):
        stamp(A, k, x, y, t, left, much, slip, r)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    S += np.clip(1.0 - xx / (150 * k * (0.5 + field(h, w, 90, 9, 3))), 0, 1) * 0.9                                                    # scraped off on the edge
    S += np.exp(-(((xx - 1090 * k) / (120 * k)) ** 2 + ((yy - 430 * k) / (95 * k)) ** 2) * 1.6) * 0.34 * (0.4 + ndi.gaussian_filter(field(h, w, 7, 12, 2), (0.6, 14)))
    finish("T_L2_ClayPrints", A, S, 21, 420)


def knee():
    k, r = MM, np.random.default_rng(5)
    w = h = 640
    A, S = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    drag = 0.35 + 1.1 * ndi.gaussian_filter(field(h, w, 8, 31, 2), (0.8, 10))
    for x, y, a, b, t, m in ((330, 470, 105, 62, 12, 0.75), (300, 500, 150, 80, 30, 0.35), (420, 455, 90, 50, -18, 0.40)):      # one knee, put down again and again
        c, s = np.cos(np.radians(t)), np.sin(np.radians(t))
        u, v = ((xx / k - x) * c + (yy / k - y) * s) / a, (-(xx / k - x) * s + (yy / k - y) * c) / b
        S = np.maximum(S, np.exp(-(u * u + v * v) ** 1.6) * m * drag)
    stamp(A, k, 520, 200, 4, True, 0.55, 20, r)
    stamp(A, k, 498, 236, 17, True, 0.30, 0, r)
    stamp(A, k, 60, 560, 8, False, 0.50, 46, r)                            # the toe behind him, dug in
    finish("T_L2_ClayKnee", A, S, 41, 260)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    prints()
    knee()
