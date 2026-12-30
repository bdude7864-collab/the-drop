"""THE DROP - three sheets that lie on the table of mission 3.7, made here: a pencil rubbing of the nineteen names in the chapel's rail (2.4), and the print-outs of two pictures he has taken: Carrick's gauge (3.2) and Lena's slate (3.3).

    python tools/make_story37_papers.py <out_dir> <Picture_1967.png> <T_Cabin33_Slate_BC.png>
"""
import sys

import cv2
import numpy as np

OUT, PICTURE, SLATE = sys.argv[1:4]
W, H = 1050, 1400
R = np.random.default_rng(1894)
NAMES = ["ARTHUR WEBB 14", "JOS. PELL", "WM. PELL", "GEO. TRANTER", "SAML. OAKES", "JN. DYSON", "ELI MARSH", "HY. COLLIER", "ALB. NASH", "THOS. NASH", "JAS. BIRTLE", "EDW. SLACK", "FRED. SLACK", "CHAS. HOLROYD",
         "WALTER IMPEY", "D. REES", "IDRIS REES", "PATK. DOYLE", "ISAAC TURLEY"]


def soft(w, h, cell, seed=None):
    r = np.random.default_rng(seed) if seed is not None else R
    return cv2.resize(r.random((max(2, h // cell[1] + 2), max(2, w // cell[0] + 2)), dtype=np.float32), (w, h), interpolation=cv2.INTER_CUBIC)


def paper(tone=(214, 224, 230)):
    x = np.ones((H, W, 3), np.float32) * np.array(tone, np.float32)
    x *= (0.965 + 0.045 * soft(W, H, (260, 260)) + 0.018 * (soft(W, H, (3, 3)) - 0.5))[..., None]
    for at, along in ((0.335, True), (0.665, True), (0.5, False)):          # folded twice, and once across
        d = np.abs(np.arange(H if along else W, dtype=np.float32) - at * (H if along else W) - 2.0 * np.sin(np.arange(H if along else W) / 90.0))
        c = (1.0 - 0.10 * np.exp(-(d / 2.2) ** 2) + 0.035 * np.exp(-((d - 5.0) / 3.0) ** 2))
        x *= (c[:, None] if along else c[None, :])[..., None]
    for _ in range(5):                                                      # thumbs
        cx, cy = R.choice([0.03, 0.97]) * W + R.normal() * 20, R.uniform(0.1, 0.95) * H
        g = np.exp(-(((np.arange(W)[None, :] - cx) / (0.035 * W)) ** 2 + ((np.arange(H)[:, None] - cy) / (0.03 * H)) ** 2)).astype(np.float32)
        x *= (1.0 - 0.13 * g * (0.4 + 0.6 * soft(W, H, (7, 4))))[..., None]
    return x


def scratched(text, x, y, size, into, thick=1.0):
    """Capitals as somebody makes them with a nail in oak: every stroke straight, every letter a little off."""
    for ch in text:
        if ch == " ":
            x += 0.42 * size
            continue
        s = size / 30.0 * R.uniform(0.92, 1.07)
        (w, _), _b = cv2.getTextSize(ch, cv2.FONT_HERSHEY_SIMPLEX, s, 1)
        pad = np.zeros((int(2.2 * size), int(w + 1.2 * size)), np.uint8)
        cv2.putText(pad, ch, (int(0.5 * size), int(1.5 * size)), cv2.FONT_HERSHEY_SIMPLEX, s, 255, max(1, int(round(thick * size * R.uniform(0.075, 0.12)))), cv2.LINE_AA)
        m = cv2.getRotationMatrix2D((pad.shape[1] / 2, pad.shape[0] / 2), R.normal() * 3.4, 1.0)
        pad = cv2.warpAffine(pad, m, (pad.shape[1], pad.shape[0]))
        px, py = int(x - 0.5 * size), int(y - 1.5 * size + R.normal() * 0.05 * size)
        h, wd = pad.shape
        x0, y0, x1, y1 = max(px, 0), max(py, 0), min(px + wd, W), min(py + h, H)
        if x1 > x0 and y1 > y0:
            into[y0:y1, x0:x1] = np.maximum(into[y0:y1, x0:x1], pad[y0 - py:y1 - py, x0 - px:x1 - px] / 255.0)
        x += w * 0.94 + 0.06 * size


def rubbing():
    cut = np.zeros((H, W), np.float32)
    scratched("21 APRIL 1894", 0.17 * W, 0.115 * H, 0.050 * W, cut)
    for i, n in enumerate(NAMES):
        col, row = (0, i) if i < 10 else (1, i - 10)
        scratched(n, (0.085 + 0.475 * col) * W + R.normal() * 6, (0.185 + 0.0765 * row) * H + R.normal() * 5, 0.0335 * W, cut)
    grain = soft(W, H, (420, 3), 7) * 0.6 + soft(W, H, (150, 2), 8) * 0.4
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # the side of a soft pencil, to and fro in bands that do not quite meet
    turn = (xx * 0.34 + yy * 0.94) + 9.0 * (soft(W, H, (190, 190), 9) - 0.5)
    stroke = 0.62 + 0.38 * np.sin(turn * 2 * np.pi / 8.6 + 5.0 * soft(W, H, (240, 60), 10))
    bands = np.clip(0.80 + 0.45 * np.sin(yy * 2 * np.pi / (0.083 * H) + 3.0 * soft(W, H, (500, 200), 11)), 0.25, 1.0)
    edge = np.clip((np.minimum(xx, W - xx) - 0.035 * W - 26 * soft(W, H, (60, 24), 12)) / 22.0, 0, 1) * np.clip((np.minimum(yy, H - yy) - 0.04 * H - 26 * soft(W, H, (24, 60), 13)) / 22.0, 0, 1)
    burr = np.clip(cv2.GaussianBlur(cut, (0, 0), 3.2) - 0.75 * cut, 0, 1)      # the wood stands up on both sides of a scratch and takes more of the pencil
    d = edge * bands * (0.30 + 0.70 * stroke) * (0.42 + 0.75 * np.clip((grain - 0.30) * 1.7, 0, 1)) * (1.0 - 0.93 * cv2.GaussianBlur(cut, (0, 0), 0.8)) + 0.55 * burr * edge
    d *= 0.80 + 0.35 * soft(W, H, (2, 2), 14)
    x = paper() * (1.0 - 0.80 * np.clip(d, 0, 1))[..., None] + np.array((60, 56, 54), np.float32) * (0.10 * np.clip(d, 0, 1))[..., None]
    x *= (1.0 - 0.05 * edge * soft(W, H, (90, 40), 15))[..., None]              # where a sleeve went over it
    return x


def slate():
    """Lena's slate of 3.3 as he has photographed it: a little from the side, a little out of the middle, and today's row is on it."""
    t = cv2.imread(SLATE)
    n = t.shape[0]
    t = cv2.rotate(t[int(0.2845 * n):, :], cv2.ROTATE_90_CLOCKWISE).astype(np.float32)
    k = n / 1100.0
    chalk = np.zeros(t.shape[:2], np.float32)
    global W, H
    keep, W, H = (W, H), t.shape[1], t.shape[0]
    for text, x in (("18.3", 166), ("18.1", 262), ("18.2", 358), ("18.2", 462), ("10", 580), ("10.8", 652)):
        scratched(text, x * k, 925 * k, 31 * k, chalk, 1.15)
    cv2.ellipse(chalk, (int(499 * k), int(913 * k)), (int(56 * k), int(31 * k)), 0, 0, 360, 0.9, int(4 * k), cv2.LINE_AA)
    chalk = cv2.GaussianBlur(chalk, (0, 0), 1.1) * (0.62 + 0.55 * soft(W, H, (3, 3), 21))
    t = t * (1 - np.clip(chalk, 0, 1))[..., None] + np.array((206, 212, 214), np.float32) * np.clip(chalk, 0, 1)[..., None]
    W, H = keep
    h, w = t.shape[:2]
    out = (900, 1200)
    m = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32([(58, 46), (858, 24), (880, 1172), (30, 1150)]))
    behind = np.ones((out[1], out[0], 3), np.float32) * np.array((104, 108, 106), np.float32) * (0.6 + 0.7 * soft(out[0], out[1], (9, 200), 22))[..., None]      # reeds, out of focus
    behind = cv2.GaussianBlur(behind, (0, 0), 5)
    cover = cv2.warpPerspective(np.ones((h, w), np.float32), m, out, flags=cv2.INTER_AREA)
    y = cv2.warpPerspective(t * 1.35, m, out, flags=cv2.INTER_AREA) * cover[..., None] + behind * (1 - cover[..., None])
    yy, xx = np.mgrid[0:out[1], 0:out[0]].astype(np.float32)
    y *= (1.12 - 0.30 * np.hypot(xx / out[0] - 0.45, yy / out[1] - 0.4))[..., None]
    y = 255.0 * (y / 255.0) ** 0.92 + R.normal(size=y.shape).astype(np.float32) * 4.0
    return np.clip(y, 0, 255)


def printout(p=None, wide=0.84, says=("1967", "NOT OURS. ON A WIRE.", "IT GOES DOWN TO THE LAKE.")):
    x = paper((226, 230, 232))
    p = cv2.imread(PICTURE).astype(np.float32) if p is None else p
    w = int(wide * W)
    h = int(w * p.shape[0] / p.shape[1])
    p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA if w < p.shape[1] else cv2.INTER_CUBIC)
    # an inkjet that wants a new cartridge: fine bands across, no real black, the paper shows through
    p = 34.0 + p * (0.83 - 0.05 * (np.sin(np.arange(h) * 2 * np.pi / 13.0) > 0.86))[:, None, None]
    p[(np.arange(h) % 97) == 40] += 26.0
    x0, y0 = (W - w) // 2, int(0.075 * H)
    s = x[y0:y0 + h, x0:x0 + w]
    x[y0:y0 + h, x0:x0 + w] = np.minimum(s, s * p / 232.0 * 1.02)
    ink = np.zeros((H, W), np.float32)
    for i, t in enumerate(says):
        scratched(t, x0 + 6, y0 + h + (0.050 + 0.040 * i) * H, 0.026 * W, ink, 0.55)
    return x * (1.0 - 0.78 * ink[..., None]) + np.array((96, 44, 28), np.float32) * (0.78 * ink[..., None])


for name, make in (("Names", rubbing), ("Gauge", printout), ("Slate", lambda: printout(slate(), 0.70, ("1988", "HERS. SEVEN DAYS, THREE TIMES A DAY.")))):
    cv2.imwrite("%s/T_Story37_%s.png" % (OUT, name), np.clip(make(), 0, 255).astype(np.uint8))
