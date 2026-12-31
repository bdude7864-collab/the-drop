"""THE DROP - the game's own icon in place of Unreal's: the fish of the home screen, nose down, on a rope that goes out of the picture.

    python tools/td_icon.py             writes TheDrop/Build/Windows/Application.ico (16 to 256 pixels) and review/q/icon.png to look at

The shapes are those of STDHomeScreen::PaintFish, in fish units: X from tail to nose, Y from back to belly. Small sizes are drawn for themselves:
the rope gets thicker and gill and eye go, because at 16 pixels they would only be dirt.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pylib"))
from PIL import Image, ImageDraw

INK, BACK, ROPE, DARK, EDGE = (232, 229, 220), (166, 170, 171), (240, 152, 58), (17, 18, 20), (46, 48, 52)
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
OVER = 8


def icon(size):
    n = size * OVER
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    small = size <= 32
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=n * 0.17, fill=DARK, outline=None if small else EDGE, width=max(1, n // 90))
    s = n * (0.355 if small else 0.31)                      # pixels per fish unit
    cx, cy = n * (0.50 if small else 0.515), n * (0.585 if small else 0.60)

    def at(x, y):                                           # nose down: along the fish is down the picture, its back to the right
        return cx - y * s, cy + (x - 0.12) * s

    def poly(points, colour):
        d.polygon([at(x, y) for x, y in points], fill=colour)

    w = n * (0.085 if small else 0.045)
    d.rectangle([cx - w / 2, 0 if small else n // 90, cx + w / 2, at(-0.9, 0)[1]], fill=ROPE)
    poly([(-0.66, 0.0), (-1.34, -0.50), (-1.18, 0.0), (-1.34, 0.50)], ROPE)                       # the tail
    poly([(-0.10, -0.74), (0.00, -0.74), (0.50, -0.30), (-0.42, -0.30)], ROPE)                    # the fin on its back
    poly([(-0.25, 0.20), (0.30, 0.20), (0.00, 0.62), (-0.05, 0.62)], ROPE)                        # the one under its belly
    ring = [(0.12 + 0.90 * math.cos(a), 0.42 * math.sin(a)) for a in [i * math.pi / 90 for i in range(180)]]
    poly(ring, INK)
    poly([(x, y) for x, y in ring if y <= -0.13], BACK)                                           # darker along the back
    if not small:
        gill = [(0.42 - 0.09 * (1 - (y / 0.24) ** 2), y) for y in [i / 50 - 0.24 for i in range(25)]]
        d.line([at(x, y) for x, y in gill], fill=(176, 173, 165), width=max(1, int(s * 0.045)))
    r = s * (0.085 if small else 0.07)
    if size >= 24:
        ex, ey = at(0.68, -0.10)
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=DARK)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    made = [icon(s) for s in SIZES]
    out = os.path.join(HERE, "..", "TheDrop", "Build", "Windows", "Application.ico")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    made[-1].save(out, format="ICO", sizes=[(s, s) for s in SIZES], append_images=made[:-1])
    sheet = Image.new("RGB", (760, 300), (243, 243, 243))
    x = 16
    for im in reversed(made):
        sheet.paste(im, (x, 22), im)
        x += im.width + 14
    sheet.save(os.path.join(HERE, "..", "review", "q", "icon.png"))
    print(os.path.getsize(out), "bytes,", sorted(Image.open(out).info["sizes"]))
