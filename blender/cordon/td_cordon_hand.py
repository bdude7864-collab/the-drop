"""THE DROP - mission 1.8: writing by hand (Linux side). Capitals are drawn stroke by stroke with a felt pen, every letter a little different from the last; the notes and prices are set in the
two free handwriting fonts of tools/fonts and shaken a little."""
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from td_cordon_metal import PUNCH, arc

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = [os.path.join(HERE, "..", "..", "tools", "fonts"), "/tmp/cordon/src"]
S = 0.31
PEN = dict(PUNCH)
PEN.update({
    "F": [[(-0.24, 0), (-0.24, 1), (0.27, 1)], [(-0.24, 0.53), (0.18, 0.53)]],
    "G": [arc(0.02, 0.5, 0.31, 0.5, 48, 300, 13) + [(0.30, 0.42), (0.06, 0.42)]],
    "J": [[(0.20, 1), (0.20, 0.26)] + arc(-0.02, 0.26, 0.22, 0.27, 0, -165, 8)],
    "L": [[(-0.22, 1), (-0.22, 0), (0.26, 0)]],
    "M": [[(-0.36, 0), (-0.32, 1), (0, 0.34), (0.32, 1), (0.36, 0)]],
    "N": [[(-0.28, 0), (-0.28, 1), (0.28, 0), (0.28, 1)]],
    "O": [arc(0, 0.5, 0.33, 0.5, 100, 465, 20)],
    "P": [[(-0.26, 0), (-0.26, 1), (0.02, 1)] + arc(0.02, 0.74, 0.25, 0.26, 90, -90, 9) + [(-0.26, 0.48)]],
    "Q": [arc(0, 0.5, 0.33, 0.5, 100, 465, 20), [(0.08, 0.22), (0.36, -0.08)]],
    "T": [[(-0.32, 1), (0.32, 1)], [(0, 1), (0, 0)]],
    "W": [[(-0.42, 1), (-0.22, 0), (0, 0.66), (0.22, 0), (0.42, 1)]],
    "X": [[(-0.28, 1), (0.28, 0)], [(0.28, 1), (-0.28, 0)]],
    "Y": [[(-0.29, 1), (0, 0.48)], [(0.29, 1), (-0.05, 0)]],
    "Z": [[(-0.27, 1), (0.27, 1), (-0.27, 0), (0.28, 0)]],
    "2": [arc(0, 0.73, 0.26, 0.27, 165, -20, 10) + [(-0.27, 0), (0.28, 0)]],
    "3": [arc(-0.02, 0.76, 0.24, 0.24, 140, -85, 9) + arc(-0.02, 0.27, 0.28, 0.27, 85, -145, 11)],
    "5": [[(0.24, 1), (-0.20, 1), (-0.23, 0.56)] + arc(-0.02, 0.32, 0.27, 0.32, 125, -150, 12)],
    "6": [[(0.18, 1)] + arc(0.05, 0.35, 0.32, 0.62, 118, 190, 7) + arc(0, 0.27, 0.26, 0.27, 190, 535, 16)],
    "9": [arc(0, 0.72, 0.25, 0.27, 20, 385, 16) + [(0.22, 0.4), (0.10, 0)]],
    "'": [[(0, 1), (-0.03, 0.82)]], ":": [[(0, 0.68), (0.02, 0.66)], [(0, 0.22), (0.02, 0.20)]], ",": [[(0.02, 0.05), (-0.06, -0.14)]], "!": [[(0, 1), (0, 0.3)], [(0, 0.03), (0.01, 0.02)]],
    "?": [arc(0, 0.75, 0.24, 0.25, 160, -70, 9) + [(0, 0.28)], [(0, 0.03), (0.01, 0.02)]], "&": [arc(0, 0.78, 0.17, 0.2, -60, 250, 10) + [(0.30, 0)], arc(-0.05, 0.25, 0.24, 0.26, 120, 370, 9)],
    "(": [arc(0.18, 0.5, 0.26, 0.62, 125, 235, 8)], ")": [arc(-0.18, 0.5, 0.26, 0.62, 55, -55, 8)], "+": [[(-0.2, 0.45), (0.2, 0.45)], [(0, 0.66), (0, 0.24)]],
    "=": [[(-0.2, 0.58), (0.2, 0.58)], [(-0.2, 0.32), (0.2, 0.32)]]})
WIDE = {"M": 1.22, "W": 1.36, "I": 0.52, ".": 0.42, "'": 0.4, ":": 0.45, ",": 0.42, "1": 0.72, "-": 0.8, "(": 0.6, ")": 0.6, " ": 0.72, "J": 0.92, "!": 0.5}


def stroke(im, pts, w, a=1.0, closed=False):
    """A line of ink onto a sheet of 0 to 1. Where ink lies on ink it is darker."""
    m = np.zeros(im.shape, np.uint8)
    q = np.round(np.asarray(pts, float) * 16).astype(np.int32)
    cv2.polylines(m, [q], closed, 255, max(1, int(round(w))), cv2.LINE_AA, 4)
    x0, y0 = np.maximum((q.min(0) // 16) - int(w) - 3, 0)
    x1, y1 = (q.max(0) // 16) + int(w) + 4
    s = (slice(y0, y1), slice(x0, x1))
    im[s] = 1 - (1 - im[s]) * (1 - a * m[s].astype(np.float32) / 255)


def smooth(p, n):
    """Round the corners a hand rounds, along the line."""
    p = np.asarray(p, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, d[-1], n)
    q = np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1)
    k = np.array([1, 2, 3, 2, 1], float) / 9
    e = np.pad(q, ((2, 2), (0, 0)), "edge")
    return np.stack([np.convolve(e[:, i], k, "valid") for i in (0, 1)], 1)


def write(im, text, x, y, h, w, seed=0, slant=0.07, loose=1.0, track=0.80, a=0.92, climb=0.0):
    """Capitals with a felt pen. x, y: left end of the foot of the line, in pixels, y downwards; h: height; w: the pen. Gives back where the line ends."""
    r = np.random.default_rng(seed)
    x0 = x
    for ch in text.upper():
        k = WIDE.get(ch, 1.0) * track * h
        if ch in PEN and ch != " ":
            t, sx, sy, sh = r.normal(0, 0.045) * loose, 1 + r.normal(0, 0.07) * loose, 1 + r.normal(0, 0.055) * loose, slant + r.normal(0, 0.05) * loose
            cx, cy = x + k / 2 + r.normal(0, 0.025) * h * loose, y + climb * (x - x0) + r.normal(0, 0.03) * h * loose
            for line in PEN[ch]:
                p = np.array(line, float)
                p = p + r.normal(0, 0.022, p.shape) * loose
                p[-1] += (p[-1] - p[-2]) / max(np.linalg.norm(p[-1] - p[-2]), 1e-3) * abs(r.normal(0, 0.05)) * loose
                q = smooth(p, max(9, len(p) * (7 if len(p) < 7 else 3)))
                u, v = q[:, 0] * sx + q[:, 1] * sh, q[:, 1] * sy
                stroke(im, np.stack([cx + (u * math.cos(t) - v * math.sin(t)) * h, cy - (u * math.sin(t) + v * math.cos(t)) * h], 1), w * r.uniform(0.90, 1.08), a * r.uniform(0.86, 1.0))
        x += k
    return x


def font(name, px):
    for d in FONTS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, int(px))
    raise FileNotFoundError(name)


def script(im, text, x, y, px, name="HomemadeApple-Regular.ttf", seed=0, bold=0, a=0.9, climb=0.0, shake=1.0):
    """A line of joined writing, each word a little off the line. im: a sheet of 0 to 1."""
    r = np.random.default_rng(seed)
    f = font(name, px)
    x0 = x
    for word in text.split(" "):
        w = int(f.getlength(word)) + 8
        t = Image.new("L", (w + int(px), int(px * 3.8)), 0)
        ImageDraw.Draw(t).text((px * 0.3, px * 0.6), word, font=f, fill=255, stroke_width=bold)
        t = t.rotate(r.normal(0, 0.9) * shake, Image.BICUBIC)
        m = np.asarray(t, np.float32) / 255 * a * r.uniform(0.9, 1.0)
        X, Y = int(x - px * 0.3), int(y + climb * (x - x0) - px * 1.6 + r.normal(0, 0.03) * px * shake)
        x0_, y0_ = max(0, -X), max(0, -Y)
        X, Y = max(0, X), max(0, Y)
        s = im[Y:Y + m.shape[0] - y0_, X:X + m.shape[1] - x0_]
        s[:] = np.maximum(s, m[y0_:y0_ + s.shape[0], x0_:x0_ + s.shape[1]])
        x += f.getlength(word) + px * 0.30
    return x


def ink(sheet, layer, col, a=1.0):
    """Lays a sheet of ink over a picture (h, w, 3), in the colours of a paint program from 0 to 1."""
    m = np.clip(layer * a, 0, 1)[..., None]
    sheet[:] = sheet * (1 - m) + np.asarray(col, np.float32) * m


def ramp(a, b, w, h, down=True):
    t = np.linspace(0, 1, h if down else w, dtype=np.float32)
    t = np.repeat(t[:, None], w, 1) if down else np.repeat(t[None], h, 0)
    return np.asarray(a, np.float32) + (np.asarray(b, np.float32) - np.asarray(a, np.float32)) * t[..., None]


def clouds(h, w, cell, seed, octaves=4):
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = r.random((max(2, int(h / cell) + 3), max(2, int(w / cell) + 3)), np.float32)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp, cell = amp * 0.55, max(2.0, cell / 2.1)
    return out / tot
