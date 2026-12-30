"""THE DROP - the two patterns for Ana's clothes, as tiling images in numpy: the cardigan's knit (a height map, plain or ribbed) and
the pyjama print (paper boats, small flags, waves and dots, as three masks: cream, navy, coral). Tried as pictures, not on the clothes
yet. boats_tile() draws with OpenCV, which Blender's own Python hasn't got: run it with a Python that has, and keep the picture.
"""
import math

import numpy as np


def knit_tile(px_w=24, px_h=18, nx=16, ny=16, seed=3, ribs=0):
    """Height (0..1) of a stockinette knit: nx wales, ny courses, px_w x px_h pixels a stitch, tiling.
    ribs = n: every second group of n wales is purl (the back of the stitch, set lower)."""
    rng = np.random.default_rng(seed)
    H, W = ny * px_h, nx * px_w
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    h = np.zeros((H, W), np.float32)
    ids = np.zeros((H, W), np.int32)
    amp = rng.uniform(0.9, 1.08, (ny, nx))
    dx = rng.normal(0, 0.035, (ny, nx)); dy = rng.normal(0, 0.05, (ny, nx)); da = rng.normal(0, 0.05, (ny, nx, 2))
    for j in range(-1, ny + 1):
        for i in range(-1, nx + 1):
            jj, ii = j % ny, i % nx
            purl = ribs and (ii // ribs) % 2 == 1
            cx, cy = (i + 0.5 + dx[jj, ii]) * px_w, (j + 0.5 + dy[jj, ii]) * px_h
            x0, x1 = int(cx - px_w), int(cx + px_w) + 1
            y0, y1 = int(cy - 1.4 * px_h), int(cy + 1.4 * px_h) + 1
            X = np.arange(x0, x1); Y = np.arange(y0, y1)
            u = (X[None, :] - cx) / px_w; v = (Y[:, None] - cy) / px_h
            if purl:
                # two bumps: the head loops seen from behind, a wave along the course
                a = u / 0.62; b = (v + 0.16 * np.cos(u * math.pi * 2)) / 0.42
                r = a * a + b * b
                z = np.sqrt(np.maximum(1 - r, 0)) * 0.55 * amp[jj, ii]
                ply = 0.03 * np.sin(2 * math.pi * (u * 3.2 + v * 1.0))
                zs = [z * (1 + ply)]
            else:
                zs = []
                for s in (-1, 1):
                    ang = s * (0.42 + da[jj, ii, 0 if s < 0 else 1])
                    # leg of the V: centre left/right of the wale's middle, leaning outwards at the top (v grows downwards)
                    uu = (u - s * 0.235) * px_w / px_h; vv = v
                    a = uu * math.cos(ang) + vv * math.sin(ang)      # across the strand
                    b = -uu * math.sin(ang) + vv * math.cos(ang)     # along it
                    r = (a / 0.36) ** 2 + (b / 0.86) ** 2
                    z = np.sqrt(np.maximum(1 - r, 0)) * amp[jj, ii]
                    z = z * (0.86 + 0.14 * np.clip(-b, -1, 1))       # the top of a leg comes forward over the next stitch
                    ply = 0.07 * np.sin(2 * math.pi * (b * 2.1 + s * a * 1.9))
                    zs.append(z * (1 + ply))
            yi = (Y % H)[:, None]; xi = (X % W)[None, :]
            for z in zs:
                cur = h[yi, xi]
                h[yi, xi] = np.maximum(cur, z)
    return h


def boats_tile(px=960, metres=0.24, seed=11):
    """A tiling pyjama print: paper boats with a small flag, little waves and dots. Returns colour index masks (0..1): cream, navy, coral."""
    import cv2
    S = 3                                   # supersampling
    n = px * S
    k = n / metres
    layers = np.zeros((3, n, n), np.uint8)
    rng = np.random.default_rng(seed)
    def poly(layer, pts, val=255):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                q = (np.array(pts) + (ox, oy)).round().astype(np.int32)
                if q[:, 0].max() < 0 or q[:, 0].min() > n or q[:, 1].max() < 0 or q[:, 1].min() > n:
                    continue
                cv2.fillPoly(layers[layer], [q], int(val), cv2.LINE_AA)
    def line(layer, pts, w, val=255):
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                q = (np.array(pts) + (ox, oy)).round().astype(np.int32)
                if q[:, 0].max() < -50 or q[:, 0].min() > n + 50 or q[:, 1].max() < -50 or q[:, 1].min() > n + 50:
                    continue
                cv2.polylines(layers[layer], [q], False, int(val), max(1, int(w * k)), cv2.LINE_AA)
    def place(p, c, a, s, flip):
        p = np.array(p, float) * (flip, 1) * s
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        return (p @ R.T + c) * k
    # half-drop repeat: 3 columns, 4 rows, every second column half a step down
    cols, rows = 4, 4
    w, h = metres / cols, metres / rows
    for i in range(cols):
        for j in range(rows):
            c = np.array([(i + 0.5) * w + rng.normal(0, 0.0012), (j + 0.5 + 0.5 * (i % 2)) * h + rng.normal(0, 0.0012)])
            a = rng.uniform(-0.2, 0.2); s = rng.uniform(0.92, 1.06); f = rng.choice([-1, 1])
            mm = 0.001
            hull = [(-15, 0), (15, 0), (9, 7.5), (-9, 7.5)]
            sail = [(-7.4, 0), (0, -11), (7.4, 0)]
            P = lambda q: place(np.array(q, float) * mm, c, a, s, f)
            poly(0, P(hull)); poly(0, P(sail))
            line(1, P(hull + [hull[0]]), 0.0007); line(1, P([(-7.4, 0), (0, -11), (7.4, 0)]), 0.0007)
            line(1, P([(0, -11), (0, 0)]), 0.0006); line(1, P([(-15, 0), (0, 7.4), (15, 0)]), 0.0006)
            if (i + 2 * j) % 3 == 0:
                poly(2, P([(0, -11), (5.6, -13.2), (0, -15.4)])); line(1, P([(0, -11), (0, -15.6)]), 0.0006)
            for r, (y0, x0) in enumerate(((10.6, 0), (13.2, 5))):
                xs = np.linspace(-12 + r * 4, 12 - r * 2, 40)
                line(1, P(np.stack([xs + x0 * 0.4, y0 + 0.9 * np.sin(xs * 0.9)], 1)), 0.0006)
            # a dot between
            d = c + (0.5 * w, 0.0)
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    cv2.circle(layers[0], (int(d[0] * k + ox), int(d[1] * k + oy)), int(0.0011 * k), 255, -1, cv2.LINE_AA)
    out = [cv2.resize(l, (px, px), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for l in layers]
    return out
