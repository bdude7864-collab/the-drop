"""THE DROP - what lies on Mr Lyle's table in mission 4.6: his four numbered sheets, and a print of the film from Carrick's own survey van with two people and a plate in it.

    python tools/make_day46_papers.py <out_dir> <a picture of the lake, TD_Shot01229.png>
"""
import sys

import cv2
import numpy as np

OUT, LAKE = sys.argv[1:3]
W, H = 1050, 1400
R = np.random.default_rng(46)


def soft(w, h, cell):
    return cv2.resize(R.random((max(2, h // cell[1] + 2), max(2, w // cell[0] + 2)), dtype=np.float32), (w, h), interpolation=cv2.INTER_CUBIC)


def paper(tone=(226, 232, 234)):
    """Out of the council's own printer: flat, a little grey, and it has been in a car."""
    x = np.ones((H, W, 3), np.float32) * np.array(tone, np.float32)
    x *= (0.972 + 0.035 * soft(W, H, (300, 260)) + 0.014 * (soft(W, H, (3, 3)) - 0.5))[..., None]
    d = np.abs(np.arange(H, dtype=np.float32) - 0.5 * H - 1.5 * np.sin(np.arange(H) / 70.0))
    x *= (1.0 - 0.07 * np.exp(-(d / 2.0) ** 2) + 0.025 * np.exp(-((d - 5.0) / 3.0) ** 2))[:, None, None]
    return x


def biro(into, text, x, y, size, thick=1.0, ink=(112, 52, 36), slant=-6.0):
    """A tidy man's capitals and figures, in blue."""
    mask = np.zeros((H, W), np.float32)
    for ch in text:
        if ch == " ":
            x += 0.42 * size
            continue
        s = size / 30.0 * R.uniform(0.96, 1.04)
        (w, _), _b = cv2.getTextSize(ch, cv2.FONT_HERSHEY_SIMPLEX, s, 1)
        pad = np.zeros((int(2.2 * size), int(w + 1.2 * size)), np.uint8)
        cv2.putText(pad, ch, (int(0.5 * size), int(1.5 * size)), cv2.FONT_HERSHEY_SIMPLEX, s, 255, max(1, int(round(thick * size * 0.055))), cv2.LINE_AA)
        m = cv2.getRotationMatrix2D((pad.shape[1] / 2, pad.shape[0] / 2), slant * 0.3 + R.normal() * 1.4, 1.0)
        m[0, 1] += np.tan(np.radians(-slant)) * 0.6
        pad = cv2.warpAffine(pad, m, (pad.shape[1], pad.shape[0]))
        px, py = int(x - 0.5 * size), int(y - 1.5 * size + R.normal() * 0.03 * size)
        h, wd = pad.shape
        x0, y0, x1, y1 = max(px, 0), max(py, 0), min(px + wd, W), min(py + h, H)
        if x1 > x0 and y1 > y0:
            mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], pad[y0 - py:y1 - py, x0 - px:x1 - px] / 255.0)
        x += w * 0.95 + 0.07 * size
    a = (mask * (0.80 + 0.20 * soft(W, H, (9, 9))))[..., None]
    into[:] = into * (1.0 - a) + np.array(ink, np.float32) * a


def letters(into, text, p, font, size, value, thick=1):
    """Text goes on to a mask of its own and from there on to the picture, whatever numbers that is made of."""
    mask = np.zeros(into.shape[:2], np.uint8)
    cv2.putText(mask, text, (int(p[0]), int(p[1])), font, size, 255, thick, cv2.LINE_AA)
    a = mask.astype(np.float32) / 255.0
    into[:] = into * (1.0 - (a[..., None] if into.ndim == 3 else a)) + value * (a[..., None] if into.ndim == 3 else a)


def printed(into, text, x, y, size, grey=40, thick=1):
    letters(into, text, (x, y), cv2.FONT_HERSHEY_DUPLEX, size, grey, thick)


def sheet(n, what, where):
    x = paper()
    printed(x, "GRAYBRIDGE CITY COUNCIL", 90, 110, 1.0)
    printed(x, "Building Control  -  note of a meeting", 90, 152, 0.72, 90)
    cv2.line(x, (90, 176), (W - 90, 176), (120, 120, 120), 1, cv2.LINE_AA)
    biro(x, str(n), 96, 470, 230, 1.0)
    biro(x, what, 330, 370, 62)
    biro(x, where, 330, 470, 40)
    for i in range(9):
        cv2.line(x, (90, 640 + 74 * i), (W - 90, 640 + 74 * i), (178, 178, 178), 1, cv2.LINE_AA)
    cv2.imwrite("%s/T_Day46_No%d.png" % (OUT, n), np.clip(x, 0, 255).astype(np.uint8))


def drive():
    """Through a lens of four millimetres, by twenty-four small lamps: grey, bent, and everything beyond arm's length is gone."""
    src = cv2.imread(LAKE)
    h, w = src.shape[:2]
    g = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY).astype(np.float32)
    fw, fh = 900, 660
    # where she is in the picture: the brightest soft patch, and round it as much as the lens would have
    b = cv2.GaussianBlur(g, (0, 0), 30)
    _, _, _, (cx, cy) = cv2.minMaxLoc(b)
    half = int(0.30 * w)
    # she is left of the pipe, and behind her, further off and turned the other way, is the one who holds on to it with her
    tall = int(half * fh / fw)
    wide = cv2.copyMakeBorder(g, tall, tall, 2 * half, 2 * half, cv2.BORDER_REPLICATE)
    x0, y0 = cx + 2 * half - int(0.60 * half), cy + tall - int(0.95 * tall)
    part = cv2.resize(wide[y0:y0 + 2 * tall, x0:x0 + 2 * half], (fw, fh), interpolation=cv2.INTER_AREA)
    other = cv2.warpAffine(cv2.flip(part, 1), np.float32([[0.72, 0.0, -385.0], [0.0, 0.72, 120.0]]), (fw, fh), borderMode=cv2.BORDER_REPLICATE)
    part = np.maximum(part, 0.66 * other)
    part = 26.0 + 1.5 * (part - part.min()) / max(part.max() - part.min(), 1.0) * 150.0
    # the pipe on the right, close, and the plate on it
    pipe = np.zeros((fh, fw), np.float32)
    px = np.arange(fw, dtype=np.float32)
    across = (px - 640.0) / 210.0
    shade = np.where(np.abs(across) < 1.0, np.sqrt(np.clip(1.0 - across ** 2, 0.0, 1.0)), 0.0)
    pipe[:] = 70.0 + 120.0 * shade[None, :] ** 1.4
    rust = soft(fw, fh, (30, 90)) * 0.5 + soft(fw, fh, (7, 40)) * 0.5
    on = (np.abs(across) < 1.0)[None, :]
    part = np.where(on, pipe * (0.62 + 0.62 * rust), part)
    plate = np.full((230, 330), 205.0, np.float32) * (0.85 + 0.2 * soft(330, 230, (60, 40)))
    for i, (t, s, th) in enumerate((("CARRICK DEVELOPMENTS", 0.66, 1), ("DEWATERING WELL", 0.66, 1), ("DW-3", 2.3, 4), ("406 x 12.7   No. 0117", 0.52, 1))):
        letters(plate, t, (18, (38, 68, 150, 200)[i]), cv2.FONT_HERSHEY_DUPLEX, s, 42.0, th)
    for q in ((12, 12), (318, 12), (12, 218), (318, 218)):
        cv2.circle(plate, q, 6, 90.0, -1, cv2.LINE_AA)
    m = cv2.getPerspectiveTransform(np.float32([[0, 0], [330, 0], [330, 230], [0, 230]]), np.float32([[498, 178], [778, 190], [774, 392], [502, 398]]))
    warped = cv2.warpPerspective(plate, m, (fw, fh))
    mask = cv2.warpPerspective(np.ones_like(plate), m, (fw, fh))
    part = part * (1.0 - mask) + warped * mask
    # a lens in water: bent, dark at the edge, bits floating before it
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    u, v = (xx - fw / 2) / (fw / 2), (yy - fh / 2) / (fw / 2)
    r2 = u * u + v * v
    part = cv2.remap(part, fw / 2 + u * (0.80 + 0.17 * r2) * fw / 2, fh / 2 + v * (0.80 + 0.17 * r2) * fw / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    part = cv2.GaussianBlur(part, (0, 0), 1.3) * np.clip(1.25 - 0.95 * r2, 0.03, 1.0)
    for _ in range(90):
        q = (int(R.uniform(0, fw)), int(R.uniform(0, fh)))
        cv2.circle(part, q, int(R.integers(1, 4)), float(R.uniform(90, 230)), -1, cv2.LINE_AA)
    part += R.normal(0, 7.0, part.shape).astype(np.float32)
    part[::3] *= 0.93
    part = np.clip(part, 0, 255)
    for t, p in (("CARRICK DEV  SURVEY VAN 2", (24, 36)), ("DW-3   CH 1   071.4 M", (24, fh - 48)), ("03:12:07  REC", (24, fh - 18))):
        letters(part, t, p, cv2.FONT_HERSHEY_PLAIN, 1.7, 250.0, 2)
    x = paper()
    sheet_w = W - 150
    pic = cv2.resize(part, (sheet_w, int(sheet_w * fh / fw)), interpolation=cv2.INTER_AREA)
    x[120:120 + pic.shape[0], 75:75 + sheet_w] = pic[..., None] * np.array([0.98, 1.0, 1.0], np.float32) * 0.94 + 8.0
    printed(x, "Printed from drive seized 07:40, van on site. Not altered.", 78, 170 + pic.shape[0], 0.66, 70)
    printed(x, "Frame 14 of 31", 78, 205 + pic.shape[0], 0.66, 70)
    biro(x, "J. RUIZ", 700, 1240, 46, ink=(60, 40, 30))
    cv2.imwrite(OUT + "/T_Day46_Drive.png", np.clip(x, 0, 255).astype(np.uint8))


for n, what, where in ((1, "PAGE", "MINES INSPECTOR 1894"), (2, "CORE", "ONE, WITH A RING"), (3, "FILM", "SURVEY VAN"), (4, "RECORD", "18 MONTHS. LUNCH BOX (?)")):
    sheet(n, what, where)
drive()
