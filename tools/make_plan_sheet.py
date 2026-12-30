"""THE DROP - the sheet on the map table of the Rim Base (mission 2.1): a printed field form with a pencil section of the way down on it.

    python tools/make_plan_sheet.py [out.png] [--live]

What the player fills in is drawn over it by the game (UI/STDPlanTable, the same numbers as in LAYOUT here); --live draws an example of that as well, to look at.
All measures are the screen's at 1080 lines; the picture is SCALE times as large. Needs cairocffi, numpy and Pillow.
"""
import math
import os
import random
import sys

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, SCALE = 1414, 1000, 2
INK = (0.055, 0.075, 0.085)          # the printer's, a cold black
RULE = (0.27, 0.35, 0.37)
LEAD = (0.10, 0.098, 0.10)
TYPE = "Anonymous Pro"
R = random.Random(2121)

LAYOUT = {
    "A": (56, 448), "B": (556, 356), "C": (962, 396),      # the three columns: x and width
    "top": 150,
    "hour": 14.8, "chart": (56, 268, 86),                  # px for an hour; the upper chart's left, its base line, its height
    "below": (56, 324, 86),                                # the lower one: left, base line (it hangs), height
    "windows": 474,
    "things": (190, 38),                                   # first row, row height
    "pitch": (1146, (250, 452, 640)),                      # the live text beside the section
}


def wobble(c, pts, amp=0.7, step=9.0):
    """A line as a hand draws it: it wanders a little and never quite closes."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            out.append((x0 + (x1 - x0) * t + R.gauss(0, amp), y0 + (y1 - y0) * t + R.gauss(0, amp)))
    out.append(pts[-1])
    c.move_to(*out[0])
    for i in range(1, len(out) - 1):
        mx, my = (out[i][0] + out[i + 1][0]) / 2, (out[i][1] + out[i + 1][1]) / 2
        c.curve_to(*out[i], *out[i], mx, my)
    c.line_to(*out[-1])


def pencil(c, pts, width=1.5, alpha=0.75, amp=0.7, twice=True):
    for i in range(2 if twice else 1):
        c.set_source_rgba(*LEAD, alpha * (1.0 if i == 0 else 0.4))
        c.set_line_width(width * R.uniform(0.85, 1.1))
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        wobble(c, [(x + R.gauss(0, 0.5 * i), y + R.gauss(0, 0.5 * i)) for x, y in pts], amp)
        c.stroke()


def words(c, text, x, y, size, face=TYPE, bold=False, colour=INK, alpha=1.0, track=0.0, right=False, italic=False, turn=0.0):
    c.select_font_face(face, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    long_ = sum(c.text_extents(q)[4] + track for q in text) - track
    c.save()
    c.translate(x - (long_ if right else 0.0), y)
    c.rotate(math.radians(turn))
    c.set_source_rgba(*colour, alpha)
    at = 0.0
    for q in text:
        c.move_to(at, 0)
        c.show_text(q)
        at += c.text_extents(q)[4] + track
    c.restore()
    return long_


def hand(c, text, x, y, size=33, alpha=0.86, right=False, turn=0.0):
    """Eli's block capitals."""
    return words(c, text.upper(), x, y, size, "Reenie Beanie", colour=LEAD, alpha=alpha, track=1.0, right=right, turn=turn)


def rule(c, x0, y0, x1, y1, w=1.0, colour=RULE, alpha=1.0, dash=None):
    c.set_source_rgba(*colour, alpha)
    c.set_line_width(w)
    c.set_line_cap(cairo.LINE_CAP_BUTT)
    c.set_dash(dash or [])
    c.move_to(x0, y0)
    c.line_to(x1, y1)
    c.stroke()
    c.set_dash([])


def head(c, n, text, x, w, y):
    c.set_source_rgba(*INK)
    c.rectangle(x, y - 17, 23, 23)
    c.fill()
    words(c, str(n), x + 7, y, 17, bold=True, colour=(0.90, 0.88, 0.80))
    words(c, text, x + 34, y, 17, bold=True, track=3.4)
    rule(c, x, y + 12, x + w, y + 12, 1.6, INK)


def printed(c):
    a, b, d = LAYOUT["A"], LAYOUT["B"], LAYOUT["C"]
    top = LAYOUT["top"]
    words(c, "FIELD PLAN", 54, 98, 58, "Anton", track=1.5)
    words(c, "LOW BANK SINK", 332, 66, 17, bold=True, track=2.6)
    words(c, "from the car park down to the street, 90 m", 332, 91, 17)
    words(c, "to be filled in before anybody goes anywhere", W - 56, 66, 15, right=True, alpha=1.0)
    words(c, "sheet 1", W - 56, 91, 17, bold=True, right=True, track=1.5)
    rule(c, 54, 114, W - 54, 114, 3.0, INK)
    rule(c, 54, 119, W - 54, 119, 1.0, INK)

    # when: two charts on one axis of hours. What falls above hangs down below, further to the right
    head(c, 1, "WHEN", *a, top)
    cx, base, high = LAYOUT["chart"]
    bx, under, deep = LAYOUT["below"]
    hour = LAYOUT["hour"]
    for mm in (1, 2, 3, 4):
        rule(c, cx, base - high * mm / 5.0, cx + 30 * hour, base - high * mm / 5.0, 0.8, alpha=0.40, dash=[2, 4])
        rule(c, bx, under + deep * mm / 5.0, bx + 30 * hour, under + deep * mm / 5.0, 0.8, alpha=0.40, dash=[2, 4])
    words(c, "RAIN UP HERE", cx + 30 * hour, base - high + 2, 13, bold=True, right=True, track=1.6)
    words(c, "mm in the hour", cx + 30 * hour, base - high + 18, 12, right=True)
    words(c, "WHAT COMES DOWN ON US", bx, under + deep + 14, 13, bold=True, track=1.6)
    words(c, "the same rain, six hours later", bx, under + deep + 30, 12)
    for h in range(0, 31):
        x = cx + h * hour
        rule(c, x, base, x, base + (9 if h % 6 == 0 else 4), 1.0, INK, 0.9)
        rule(c, x, under, x, under - (9 if h % 6 == 0 else 4), 1.0, INK, 0.9)
        if h % 6 == 0:
            words(c, "%02d" % ((18 + h) % 24), x - 7, base + 34, 15, bold=True)
    rule(c, cx, base, cx + 30 * hour, base, 1.5, INK)
    rule(c, cx, under, cx + 30 * hour, under, 1.5, INK)
    y = LAYOUT["windows"]
    for f, t in ((4, 12), (12, 20), (20, 28)):
        x0, x1 = cx + f * hour + 3, cx + t * hour - 3
        for p, q in (((x0, y), (x1, y)), ((x0, y), (x0, y - 8)), ((x1, y), (x1, y - 8))):
            rule(c, *p, *q, 1.3, INK)
    words(c, "EIGHT HOURS, IN AND OUT", a[0] + a[1], y - 28, 13, bold=True, track=1.6, right=True)
    rule(c, a[0], y + 62, a[0] + a[1], y + 62, 1.0, alpha=1.0)

    # who
    y = 598
    head(c, 2, "WHO", *a, y)
    for i, (name, what) in enumerate((("Eli", "rope"), ("Priya", "survey"), ("Moss", ""))):
        yy = y + 50 + 40 * i
        words(c, name, a[0], yy, 19, bold=True)
        rule(c, a[0], yy + 11, a[0] + a[1], yy + 11, 0.9, alpha=0.7)
        words(c, what, a[0] + a[1], yy, 15, right=True, alpha=1.0)
    words(c, "Whoever stays up has the radio and the long rope.", a[0], y + 164, 14, alpha=1.0)

    # what goes on the scale
    y = 818
    words(c, "ON THE SCALE", a[0], y, 13, bold=True, track=1.6)
    words(c, "kg", a[0] + a[1], y, 13, right=True)
    for i, (name, most) in enumerate((("Eli", 18), ("Priya", 12), ("Moss", 14))):
        yy = y + 36 + 36 * i
        words(c, name, a[0], yy, 17, bold=True)
        x0, per = a[0] + 78, 13.5
        for k in range(0, 21, 2):
            rule(c, x0 + k * per, yy + 4, x0 + k * per, yy - (4 if k % 10 else 9), 1.0, INK, 0.85)
        rule(c, x0, yy + 4, x0 + 20 * per, yy + 4, 1.3, INK)
        x = x0 + most * per
        c.set_source_rgba(0.62, 0.16, 0.11, 0.9)
        c.move_to(x, yy + 5)
        c.line_to(x - 5, yy + 14)
        c.line_to(x + 5, yy + 14)
        c.fill()
        words(c, "of %d" % most, a[0] + a[1], yy, 15, right=True, alpha=1.0)

    # what
    head(c, 3, "WHAT", *b, top)
    words(c, "who has it", b[0] + b[1], top, 13, right=True)
    names = ["First aid", "Spare lamps", "Water, four litres", "Anchors, hammer, slings", "Survey kit", "Radio relay", "Food for a day", "Stove and tea", "Dry clothes", "Gas meter",
             "Camera", "Tarpaulin and mats", "Two sleeping bags"]
    kg = [1.4, 0.9, 4.0, 3.1, 2.4, 2.2, 1.2, 1.6, 1.8, 0.6, 0.9, 2.6, 3.0]
    y0, step = LAYOUT["things"]
    for i, (n, k) in enumerate(zip(names, kg)):
        y = y0 + step * i
        if i < 5:
            words(c, "\u2022", b[0] - 16, y, 17, bold=True, colour=(0.62, 0.16, 0.11))
        long_ = words(c, n, b[0], y, 17)
        words(c, "%.1f" % k, b[0] + 262, y, 17, right=True)
        rule(c, b[0] + long_ + 8, y - 3, b[0] + 226, y - 3, 1.2, alpha=0.7, dash=[1.5, 5])
        rule(c, b[0], y + 11, b[0] + b[1], y + 11, 0.8, alpha=0.45)
    words(c, "\u2022", b[0] - 16, y0 + step * 13 + 4, 17, bold=True, colour=(0.62, 0.16, 0.11))
    words(c, "Without these nobody goes.", b[0], y0 + step * 13 + 4, 14, alpha=1.0)

    # on which rope
    head(c, 4, "ROPE", *d, top)
    words(c, "two metres over the edge, one and a half for the knot", d[0] + d[1], 186, 12.5, right=True, alpha=1.0)
    x, ys = LAYOUT["pitch"]
    for m, y in zip((33, 24, 33), ys):
        words(c, "%d m" % m, x, y, 22, bold=True)
        words(c, "and %.1f" % 3.5, x + 66, y, 15, alpha=1.0)
        rule(c, x, y + 47, d[0] + d[1], y + 47, 0.9, alpha=0.7)
        rule(c, x, y + 85, d[0] + d[1], y + 85, 0.9, alpha=0.35)

    # and who says so
    rule(c, 962, 906, W - 56, 906, 1.6, INK)
    words(c, "SIGNED", 962, 926, 12, bold=True, track=1.6)
    words(c, "Nobody signs this for anybody else.", 556, 926, 14, alpha=1.0)


def section(c):
    """The way down, drawn by hand: the deck, the ledge, the shelf and the street that dropped whole."""
    left, right = 962.0, 1118.0
    top, ledge, shelf, street = 262.0, 452.0, 590.0, 790.0
    wall = [(left + 60, top), (left + 56, top + 40), (left + 66, top + 96), (left + 58, top + 150), (left + 62, ledge - 4),
            (left + 104, ledge), (left + 108, ledge + 10), (left + 84, ledge + 34), (left + 80, ledge + 84), (left + 88, shelf - 6),
            (left + 126, shelf), (left + 128, shelf + 12), (left + 100, shelf + 40), (left + 94, shelf + 110), (left + 98, street - 10), (left + 92, street)]
    # ground, with strokes that get closer the harder the rock
    for i in range(150):
        y = top + (street - top) * R.random()
        xs = [x0 + (x1 - x0) * (y - y0) / (y1 - y0) for (x0, y0), (x1, y1) in zip(wall, wall[1:]) if y0 <= y <= y1]
        if not xs:
            continue
        x = min(xs) - 3
        ln = R.uniform(10, 26)
        pencil(c, [(x - 1, y), (x - ln, y + ln * 0.7)], 1.0, 0.34, 0.4, False)
    pencil(c, wall, 2.0, 0.88, 0.8)
    # beds in the rock
    for y in (top + 62, top + 118, ledge + 60, shelf + 66, shelf + 140):
        pencil(c, [(left - 2, y + R.uniform(-3, 3)), (left + 44, y + R.uniform(-3, 3))], 1.0, 0.45, 0.8, False)
    # the deck with its rail, bars hanging out of the slab
    pencil(c, [(left - 4, top), (left + 74, top), (left + 70, top + 9), (left - 4, top + 9)], 1.8, 0.88, 0.5)
    pencil(c, [(left - 4, top - 20), (left + 48, top - 20)], 1.2, 0.7, 0.4)
    for x in (left + 4, left + 26, left + 48):
        pencil(c, [(x, top), (x, top - 20)], 1.2, 0.7, 0.3, False)
    for x, ln in ((left + 71, 16), (left + 75, 11), (left + 67, 21)):
        pencil(c, [(x, top + 8), (x + 7, top + 8 + ln * 0.5), (x + 6, top + 8 + ln)], 1.0, 0.7, 0.3, False)
    # somebody on the edge, for the size of it
    x, y = left + 58, top - 2
    pencil(c, [(x, y), (x + 1, y - 7), (x, y - 12)], 1.7, 0.9, 0.15, False)
    c.set_source_rgba(*LEAD, 0.9)
    c.arc(x, y - 14.5, 2.0, 0, 7)
    c.fill()
    # the rope: three lines, and a cross for every anchor
    for (x0, y0), (x1, y1) in (((left + 74, top + 2), (left + 82, ledge - 2)), ((left + 107, ledge + 4), (left + 112, shelf - 2)), ((left + 128, shelf + 6), (left + 128, street + 8))):
        rule(c, x0, y0, x1, y1, 1.5, (0.62, 0.16, 0.11), 0.85)
        pencil(c, [(x0 - 4, y0 - 4), (x0 + 4, y0 + 4)], 1.6, 0.9, 0.2, False)
        pencil(c, [(x0 - 4, y0 + 4), (x0 + 4, y0 - 4)], 1.6, 0.9, 0.2, False)
    # the street below: kerb, lamp, a terrace with one window that is lit
    y = street + 10
    pencil(c, [(left + 40, y + 3), (left + 160, y - 2)], 2.0, 0.88, 0.7)
    h = [(left + 134, y - 1), (left + 134, y - 40), (left + 142, y - 50), (left + 150, y - 40), (left + 158, y - 51), (left + 166, y - 41), (left + 166, y - 2)]
    pencil(c, h, 1.4, 0.8, 0.5)
    for wx, wy in ((left + 138, y - 33), (left + 155, y - 33), (left + 138, y - 17)):
        pencil(c, [(wx, wy), (wx + 6, wy), (wx + 6, wy + 8), (wx, wy + 8), (wx, wy)], 0.9, 0.7, 0.2, False)
    c.set_source_rgba(0.88, 0.62, 0.16, 0.85)
    c.rectangle(left + 155.5, y - 16.5, 6.4, 8.4)
    c.fill()
    pencil(c, [(left + 155, y - 17), (left + 161, y - 17), (left + 161, y - 9), (left + 155, y - 9), (left + 155, y - 17)], 0.9, 0.7, 0.2, False)
    pencil(c, [(left + 62, y + 1), (left + 60, y - 34), (left + 72, y - 39)], 1.3, 0.8, 0.4)
    for i in range(26):
        x = left + 44 + 120 * R.random()
        pencil(c, [(x, y + 5), (x - 9, y + 13)], 0.9, 0.32, 0.3, False)
    # what lies under it nobody has drawn
    pencil(c, [(left + 96, y + 24), (left + 100, y + 44)], 1.0, 0.42, 0.6, False)
    pencil(c, [(left + 150, y + 22), (left + 149, y + 40)], 1.0, 0.42, 0.6, False)
    hand(c, "rim", left + 86, top - 8, 25, 0.78)
    hand(c, "ledge", left - 4, ledge + 8, 24, 0.78, turn=-3)
    hand(c, "shelf", left + 6, shelf + 14, 24, 0.78, turn=-2)
    hand(c, "street", left - 6, street + 34, 26, 0.82, turn=-2)
    hand(c, "?", left + 118, y + 50, 34, 0.78)


def bars(c, rain, at, hangs):
    x0, base, high = at
    hour = LAYOUT["hour"]
    for h, mm in enumerate(rain):
        if mm <= 0.02:
            continue
        ln = high * mm / 5.0
        c.set_source_rgba(0.15, 0.27, 0.36, 0.80)
        c.rectangle(x0 + h * hour + 1.4, base if hangs else base - ln, hour - 2.8, ln)
        c.fill()


def live(c):
    """An example of what the game writes on it."""
    rain = [3.5, 4.0, 3.0, 2.0, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.2, 0.8, 2.5, 4.5, 4.0, 2.0, 1.0, 0.3] + [0.0] * 9
    get = lambda h: rain[h] if 0 <= h < 30 else (3.0 if h < 0 else 0.0)
    below = [0.25 * get(h - 5) + 0.5 * get(h - 6) + 0.25 * get(h - 7) if h >= 5 else 2.4 for h in range(30)]
    bars(c, rain, LAYOUT["chart"], False)
    bars(c, below, LAYOUT["below"], True)
    b, d = LAYOUT["B"], LAYOUT["C"]
    c.set_source_rgba(0.93, 0.73, 0.18, 0.38)
    c.rectangle(b[0] - 8, 190 + 38 * 5 - 25, b[1] + 16, 35)
    c.fill()
    hand(c, "Tomorrow, 06 to 14", 56, 527, 38)
    cx, hour, y = LAYOUT["chart"][0], LAYOUT["hour"], LAYOUT["windows"]
    pencil(c, [(cx + 12 * hour + 2, y - 12), (cx + 16 * hour, y - 17), (cx + 20 * hour, y - 11), (cx + 20 * hour + 5, y + 2), (cx + 16 * hour, y + 9), (cx + 12 * hour, y + 5), (cx + 12 * hour + 1, y - 14)], 2.2, 0.8, 0.7)
    hand(c, "stays up", 170, 728, 36)
    for i, (kg, per) in enumerate(((15.3, 13.5), (9.2, 13.5), (0.0, 13.5))):
        yy = 818 + 36 + 36 * i
        c.set_source_rgba(*LEAD, 0.62)
        c.rectangle(134, yy - 3.5, kg * per, 6)
        c.fill()
    for i, w in enumerate(("Priya", "Priya", "Eli", "Eli", "Priya", "Eli", "Eli", "-", "-", "Priya", "-", "-", "-")):
        hand(c, w, b[0] + b[1], 190 + 38 * i + 3, 35, right=True)
    x, ys = LAYOUT["pitch"]
    for y, rope, who in zip(ys, ("his own, 60 m", "40 m", "39 m, cut"), ("", "Priya has it", "Eli has it")):
        hand(c, rope, x, y + 41, 37)
        hand(c, who, x, y + 79, 31, 0.8)
    hand(c, "Eli", 1080, 948, 46, turn=-4)


def main():
    out = next((a for a in sys.argv[1:] if not a.startswith("--")), os.path.join(HERE, "..", "export", "permit", "T_Plan_Sheet_BC.png"))
    rng = np.random.default_rng(77)
    w, h = W * SCALE, H * SCALE
    layers = []
    for draw in ((printed,), (section,) + ((live,) if "--live" in sys.argv else ())):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.scale(SCALE, SCALE)
        for d in draw:
            d(c)
        s.flush()
        a = np.frombuffer(bytes(s.get_data()), np.uint8).reshape(h, s.get_stride() // 4, 4)[:, :w].astype(np.float32) / 255.0
        layers.append((a[..., 2::-1], a[..., 3:]))
    # paper: cheap, off white, a little warmer at its edges, fibres in it
    grain = rng.normal(0, 1, (h, w)).astype(np.float32)
    fine = np.asarray(Image.fromarray(np.uint8(np.clip(grain * 40 + 128, 0, 255))).filter(ImageFilter.GaussianBlur(0.9)), np.float32) / 128.0 - 1.0
    soft = np.asarray(Image.fromarray(np.uint8(np.clip(rng.normal(0, 1, (h // 40, w // 40)) * 40 + 128, 0, 255))).resize((w, h), Image.BICUBIC), np.float32) / 128.0 - 1.0
    paper = np.array([0.850, 0.822, 0.742], np.float32) * (1.0 + 0.030 * fine + 0.022 * soft)[..., None]
    # the print has gone thin here and there; the pencil skips over the paper's grain
    p, k = layers[0]
    thin = 1.0 - 0.10 * np.clip(soft * 1.6 + 0.4 * fine, 0, 1)[..., None]
    img = paper * (1.0 - k * thin) + p * thin
    p, k = layers[1]
    skip = np.clip(0.86 + 0.55 * fine, 0.35, 1.0)[..., None]
    img = img * (1.0 - k * skip) + p * skip
    # tea, thumbs, and a wet corner that has dried
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) / SCALE
    for cx, cy, r, s in ((1300, 86, 46, 0.10), (1318, 92, 46, 0.05)):
        d = np.hypot(x - cx, (y - cy) * 1.03)
        ring = np.exp(-((d - r) / 1.8) ** 2) * (0.55 + 0.45 * np.sin(np.arctan2(y - cy, x - cx) * 1.0 + 1.0)) + 0.16 * (d < r)
        img *= 1.0 - (s * 2.4 * ring)[..., None] * np.array([0.55, 0.85, 1.25], np.float32)
    d = np.hypot(x + 40, y - 1040)
    edge = np.clip((250 + 26 * soft - d) / 10, 0, 1)
    img *= 1.0 - (0.055 * edge + 0.10 * np.exp(-((d - 250 - 26 * soft) / 4.0) ** 2))[..., None] * np.array([0.7, 0.9, 1.2], np.float32)
    # graphite from the side of a hand
    for cx, cy, rx, ry, k in ((250, 700, 150, 60, 0.05), (1230, 700, 90, 150, 0.045), (760, 800, 170, 50, 0.04)):
        img *= 1.0 - (k * np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)) * np.clip(0.7 + 1.3 * soft, 0, 1))[..., None]
    Image.fromarray(np.uint8(np.clip(img, 0, 1) * 255 + 0.5)).save(out)
    print(out, w, h)


if __name__ == "__main__":
    main()
