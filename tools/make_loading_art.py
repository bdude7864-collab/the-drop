"""THE DROP - loading screen key art: grade a 16:9 render and bake in the wordmark (the live text is drawn by Slate)."""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
PAPER = (236, 230, 220)
ROPE = (227, 107, 33)


def make(src, dst, preview=None):
    im = Image.open(src).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    w, h = im.size
    # Legibility: a soft dark ramp along the bottom (text) and a light one along the top (wordmark), plus a vignette.
    shade = Image.new("L", (w, h), 0)
    px = shade.load()
    for y in range(h):
        t_bottom = max(0.0, (y - 0.48 * h) / (0.52 * h))
        t_top = max(0.0, (0.22 * h - y) / (0.22 * h))
        a = int(255 * min(0.82, 0.82 * t_bottom ** 1.6 + 0.35 * t_top ** 2))
        for x in range(w):
            px[x, y] = a
    vignette = Image.new("L", (w, h), 0)
    ImageDraw.Draw(vignette).ellipse((-0.15 * w, -0.25 * h, 1.15 * w, 1.25 * h), fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(220))
    v = vignette.load()
    for y in range(0, h):
        for x in range(0, w):
            px[x, y] = min(235, px[x, y] + int((255 - v[x, y]) * 0.45))
    black = Image.new("RGB", (w, h), (6, 6, 7))
    im = Image.composite(black, im, shade)

    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(ANTON, 76)
    x, y = 96, 64
    text = "THE DROP"
    # a little tracking, the way the promo sets it
    cx = x
    for ch in text:
        d.text((cx, y), ch, font=font, fill=PAPER)
        cx += d.textlength(ch, font=font) + (6 if ch != " " else 10)
    top = y + font.getbbox("THE DROP")[3] + 14
    d.rectangle((x, top, x + 64, top + 5), fill=ROPE)
    im.save(dst, optimize=True)
    if preview:
        im.resize((960, 540), Image.LANCZOS).save(preview, quality=85)


if __name__ == "__main__":
    make(*sys.argv[1:])
