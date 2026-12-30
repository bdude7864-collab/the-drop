"""THE DROP - three flash photographs of the numbers sprayed beside the old bolts (mission 1.8), as prints for the wall of the Rim Base in 2.1.

    python tools/make_permit_prints.py [out_dir] [marks_dir] [fonts_dir]      -> export/permit/T_Permit_Proof_BC.png (three prints side by side, a quarter each)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
ARGS = sys.argv[1:] + [None] * 3
OUT = ARGS[0] or os.path.join(ROOT, "export", "permit")
MARKS = ARGS[1] or os.path.join(ROOT, "export", "cordon", "marks")
FONTS = ARGS[2] or os.path.join(ROOT, "tools", "fonts")
W, H = 512, 768


def rock(seed):
    r = np.random.default_rng(seed)
    a = np.zeros((H, W))
    for o in range(7):
        n = 2 ** (o + 2)
        g = r.normal(0, 1, (int(n * 1.5) + 2, n + 2)).astype(np.float32)
        a += np.asarray(Image.fromarray(g).resize((W, H), Image.BICUBIC)) * 0.62 ** o
    gy, gx = np.gradient(a)
    s = np.clip(0.55 + a * 0.09 - gx * 1.3 - gy * 1.1, 0.12, 1.0)
    c = np.dstack([s * 0.62, s * 0.555, s * 0.47])
    k = np.random.default_rng(seed + 50)
    im = Image.fromarray(np.uint8(np.clip(c, 0, 1) * 255))
    for _ in range(5):                                         # cracks
        x, y = k.uniform(0, W), k.uniform(0, H)
        p = [(x, y)]
        for _ in range(40):
            x, y = x + k.normal(3, 7), y + k.normal(9, 6)
            p.append((x, y))
        ImageDraw.Draw(im).line(p, fill=(46, 40, 33), width=int(k.integers(1, 4)))
    return np.asarray(im) / 255.0


def main():
    rng = np.random.default_rng(9)
    out = np.full((H, W * 4, 3), 0.86)
    y, x = np.mgrid[0:H, 0:W]
    for i, (n, turn, (ox, oy), note) in enumerate(((6, 6, (36, 200), "six. nine metres down"), (5, -9, (66, 150), "five"), (4, 3, (44, 216), "four. or lower?"))):
        c = rock(20 + i)
        m = Image.open(os.path.join(MARKS, "T_Cordon_Mark_%02d.png" % n)).convert("L").resize((400, 400), Image.LANCZOS).rotate(turn)
        paint = np.zeros((H, W))
        paint[oy:oy + 400, ox:ox + 400] = np.asarray(m) / 255.0
        paint = paint[..., None] * 0.9
        c = c * (1 - paint) + paint * np.array([0.62, 0.075, 0.05]) * (0.55 + 0.75 * c.mean(2, keepdims=True))
        im = Image.fromarray(np.uint8(np.clip(c, 0, 1) * 255))
        d = ImageDraw.Draw(im)
        bx, by = ox + 200, oy + 118                            # the bolt in its ring
        d.ellipse((bx - 21, by - 22, bx + 21, by + 24), fill=(104, 96, 84))
        d.ellipse((bx - 11, by - 13, bx + 11, by + 9), fill=(140, 134, 122))
        d.ellipse((bx - 17, by + 4, bx + 17, by + 38), outline=(150, 142, 128), width=6)
        d.line((bx - 2, by + 26, bx + 5, by + 88), fill=(74, 40, 22), width=5)
        c = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1))) / 255.0
        r = np.hypot(x - W * 0.52, (y - H * 0.45) * 0.8) / W      # the flash
        c = np.clip(c * np.clip(1.45 - 1.75 * r ** 1.5, 0.06, 1.6)[..., None] * 1.18, 0, 1) ** 0.95
        c = c * np.array([1.0, 0.985, 0.95]) + rng.normal(0, 0.018, (H, W, 1))
        p = np.ones((H, W, 3)) * np.array([0.90, 0.885, 0.84])
        b = 26
        p[b:H - b - 46, b:W - b] = c[b:H - b - 46, b:W - b]
        im = Image.fromarray(np.uint8(np.clip(p, 0, 1) * 255))
        ImageDraw.Draw(im).text((40, H - 68), note, font=ImageFont.truetype(os.path.join(FONTS, "HomemadeApple-Regular.ttf"), 27), fill=(38, 42, 70))
        out[:, i * W:(i + 1) * W] = np.asarray(im) / 255.0
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.uint8(out * 255)).resize((2048, 1024), Image.LANCZOS).save(os.path.join(OUT, "T_Permit_Proof_BC.png"))


main()
