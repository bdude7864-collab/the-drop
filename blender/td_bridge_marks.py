# ==========================================================================
#  THE DROP  -  mission 1.1: the marks people leave on a bridge: stencilled member numbers, the inspectors' chalk, pigeon lime.
#
#      python3 blender/td_bridge_marks.py            (needs Pillow; Anton-Regular.ttf from tools/fonts)
#
#  Writes export/bridge/T_GB_Marks.png (2048 x 1024, RGB colour, A cover) and T_GB_Signs.png (1024 x 1024, RGB: the British road
#  works' signs, the weight limit, the van's number plates). RECTS and SIGNS say where each one is; blender/td_bridge_dress.py imports
#  them for the UVs.
# ==========================================================================
import math
import os
import random

W, H = 2048, 1024
RECTS = {   # x, y, w, h in pixels
    "st_member": (0, 0, 768, 256), "st_panel": (768, 0, 512, 256), "st_load": (1280, 0, 384, 256), "st_year": (1664, 0, 384, 256),
    "ch_ok": (0, 256, 384, 256), "ch_date": (384, 256, 512, 256), "ch_ring": (896, 256, 256, 256), "ch_cross": (1152, 256, 256, 256), "ch_arrow": (1408, 256, 384, 256), "ch_tick": (1792, 256, 256, 256),
    "ch_count": (0, 512, 640, 256), "ch_note": (640, 512, 640, 256), "ch_ring2": (1280, 512, 256, 256), "ch_line": (1536, 512, 512, 128), "ch_repl": (1536, 640, 512, 128),
    "dp_a": (0, 768, 256, 256), "dp_b": (256, 768, 256, 256), "dp_run": (512, 768, 192, 256), "dp_run2": (704, 768, 192, 256), "tag": (896, 768, 320, 256), "dp_c": (1216, 768, 320, 256), "smear": (1536, 768, 512, 256),
}
SIGNS = {"works": (0, 0, 512, 512), "arrow": (512, 0, 512, 512), "weak": (0, 512, 384, 512), "closed": (384, 512, 640, 200), "plate_f": (384, 712, 520, 112), "plate_r": (384, 824, 520, 112)}
SW = SH = 1024
# single-stroke figures in a 4 x 6 box, y up
G = {
    "0": [[(1, 0), (0, 1.5), (0, 4.5), (1, 6), (3, 6), (4, 4.5), (4, 1.5), (3, 0), (1, 0)]], "1": [[(1, 4.8), (2.2, 6), (2.0, 0)]],
    "2": [[(0, 4.6), (1, 6), (3, 6), (4, 4.6), (3.4, 3), (0, 0), (4, 0.1)]], "3": [[(0, 5.4), (2, 6), (4, 4.8), (2, 3.2), (4, 1.5), (2, 0), (0, 0.6)]],
    "4": [[(3, 0), (3.1, 6), (0, 2), (4.2, 2)]], "5": [[(4, 6), (0.4, 6), (0.2, 3.4), (2.6, 3.7), (4, 2), (2.6, 0), (0, 0.5)]],
    "6": [[(3.6, 6), (1, 4), (0, 1.6), (1.4, 0), (3.5, 0.6), (3.6, 2.4), (1.6, 3), (0.2, 1.8)]], "7": [[(0, 6), (4, 6), (1.4, 0)]],
    "8": [[(2, 3.2), (0.3, 4.6), (2, 6), (3.7, 4.6), (2, 3.2), (0, 1.5), (2, 0), (4, 1.5), (2, 3.2)]], "9": [[(3.8, 4.4), (2.4, 3), (0.4, 3.9), (0.8, 5.7), (2.8, 6), (3.8, 4.4), (3.0, 0)]],
    "O": [[(2, 0), (0, 1.8), (0.2, 4.6), (2, 6), (4, 4.4), (3.8, 1.4), (2, 0)]], "K": [[(0.2, 6), (0, 0)], [(3.8, 6), (0.2, 2.8), (4, 0)]], "R": [[(0, 0), (0.2, 6), (3.2, 5.8), (3.6, 4), (0.3, 3), (4, 0)]],
    "E": [[(3.8, 6), (0.2, 5.9), (0, 0), (4, 0.1)], [(0.1, 3.1), (3, 3.2)]], "P": [[(0, 0), (0.2, 6), (3.2, 5.8), (3.8, 4.2), (3, 2.9), (0.2, 2.8)]], "L": [[(0.2, 6), (0, 0), (4, 0.2)]],
    "B": [[(0, 0), (0.2, 6), (3, 5.8), (3.4, 4.3), (0.2, 3.2), (3.8, 2.6), (3.8, 0.6), (0, 0)]], "S": [[(3.8, 5.2), (2, 6), (0.3, 4.7), (3.7, 1.9), (2.2, 0), (0, 0.7)]], "T": [[(0, 6), (4.2, 5.9)], [(2.1, 6), (1.9, 0)]],
    "/": [[(0.2, -0.6), (3.6, 6.4)]], "?": [[(0.2, 4.8), (1.6, 6), (3.6, 5), (3, 3.4), (1.9, 2.6), (1.9, 1.6)], [(1.8, 0.2), (2.0, 0.0)]], "x": [[(0.3, 4), (3.6, 0)], [(3.6, 4), (0.2, 0)]], " ": [], "-": [[(0.4, 3), (3.4, 3.1)]],
    "N": [[(0, 0), (0.2, 6), (3.8, 0.2), (4, 6)]], "I": [[(2, 6), (1.9, 0)]], "D": [[(0, 0), (0.2, 6), (2.6, 5.4), (4, 3), (2.6, 0.5), (0, 0)]], "A": [[(0, 0), (2.2, 6), (4, 0)], [(0.8, 2.2), (3.3, 2.3)]],
}


def main():
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.environ.get("TD_GB_OUT") or os.path.normpath(os.path.join(here, "..", "export", "bridge"))
    font = next(p for p in (os.path.join(here, "..", "tools", "fonts", "Anton-Regular.ttf"), "/home/claude/fonts/Anton-Regular.ttf") if os.path.exists(p))
    r = random.Random(14)
    rgb = Image.new("RGB", (W, H), (150, 148, 138))
    cover = Image.new("L", (W, H), 0)
    noise = Image.effect_noise((W, H), 90).filter(ImageFilter.GaussianBlur(0.8))
    coarse = Image.effect_noise((W // 6, H // 6), 110).resize((W, H), Image.BICUBIC)

    def strokes(name, lines, width, wob=0.02):
        """Chalk: thick, dry, broken by the brush marks under it."""
        x0, y0, w, h = RECTS[name]
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        for line in lines:
            pts = []
            for a, b in zip(line, line[1:]):
                n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) * max(w, h) / 9))
                pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
            pts.append(line[-1])
            px = [((x + r.gauss(0, wob * 0.12)) * w, (1 - y - r.gauss(0, wob * 0.12)) * h) for x, y in pts]
            for (ax, ay), (bx, by) in zip(px, px[1:]):
                k = width * r.uniform(0.8, 1.15)
                d.line((ax, ay, bx, by), fill=255, width=int(k))
                d.ellipse((ax - k / 2, ay - k / 2, ax + k / 2, ay + k / 2), fill=255)
        cover.paste(im, (x0, y0))
        rgb.paste((205, 203, 194), (x0, y0, x0 + w, y0 + h))

    def words(name, text, width, slant=0.10, fill=0.86):
        gap = 5.4
        L = len(text) * gap - 1.2
        w, h = RECTS[name][2:]
        k = min(fill / L, fill * h / (w * 7.2))
        ky = k * w / h
        lines = []
        for i, ch in enumerate(text):
            dy, tilt = r.uniform(-0.35, 0.35), r.uniform(-0.06, 0.06)
            for st in G[ch]:
                lines.append([((1 - L * k) / 2 + (i * gap + x + (slant + tilt) * y) * k, 0.5 + (y - 3 + dy) * ky) for x, y in st])
        strokes(name, lines, width)

    words("ch_ok", "OK", 15)
    words("ch_date", "27/11", 14)
    words("ch_count", "24 - 3", 15)
    words("ch_note", "REPL 4", 14)
    words("ch_repl", "LOOSE?" if "U" in G else "BAD x2", 10)
    ring = [(0.5 + 0.40 * math.cos(a * 0.21 + 0.5) * (1 + 0.03 * math.sin(a)), 0.5 + 0.40 * math.sin(a * 0.21 + 0.5)) for a in range(33)]
    strokes("ch_ring", [ring], 15)
    strokes("ch_ring2", [[(0.5 + 0.42 * math.cos(a * 0.2 + 2.0), 0.5 + 0.36 * math.sin(a * 0.2 + 2.0)) for a in range(35)]], 11)
    strokes("ch_cross", [[(0.12, 0.88), (0.86, 0.10)], [(0.85, 0.90), (0.14, 0.12)]], 16)
    strokes("ch_arrow", [[(0.06, 0.46), (0.92, 0.52)], [(0.70, 0.80), (0.93, 0.52), (0.72, 0.20)]], 14)
    strokes("ch_tick", [[(0.10, 0.50), (0.36, 0.14), (0.92, 0.90)]], 16)
    strokes("ch_line", [[(0.02, 0.5), (0.98, 0.46)]], 10)
    grain = Image.eval(Image.blend(noise, coarse, 0.45), lambda v: max(0, min(255, int((v - 96) * 4.2))))
    from PIL import ImageChops
    chalk = (0, 256, W, 768)
    cover.paste(ImageChops.multiply(cover.crop(chalk), grain.crop(chalk)), chalk[:2])

    def stencil(name, text, colour):
        """Paint through a cut plate: bridges across the letters, thin at the edges, half gone."""
        x0, y0, w, h = RECTS[name]
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        size = 230
        while True:
            f = ImageFont.truetype(font, size)
            bx = d.textbbox((0, 0), text, font=f, spacing=6)
            if bx[2] - bx[0] < w * 0.92 and bx[3] - bx[1] < h * 0.86:
                break
            size -= 6
        x, y = (w - bx[2] - bx[0]) / 2, (h - bx[3] - bx[1]) / 2
        cx = x
        for ch in text:
            d.text((cx, y), ch, font=f, fill=255)
            cw = d.textlength(ch, font=f)
            if ch.strip() and ch not in "-1/":
                d.rectangle((cx + cw * 0.46, y, cx + cw * 0.46 + size * 0.045, y + bx[3] + 9), fill=0)
            cx += cw
        im = im.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: max(0, min(255, int((v - 90) * 3))))
        worn = Image.eval(Image.blend(noise.crop((x0, y0, x0 + w, y0 + h)), coarse.crop((x0, y0, x0 + w, y0 + h)), 0.75), lambda v: max(0, min(255, int((v - 88) * 6))))
        cover.paste(ImageChops.multiply(im, worn), (x0, y0))
        rgb.paste(colour, (x0, y0, x0 + w, y0 + h))
    stencil("st_member", "L7-L8 E", (196, 192, 176))
    stencil("st_panel", "P 14", (196, 192, 176))
    stencil("st_load", "U7", (196, 192, 176))
    stencil("st_year", "11-88", (30, 32, 30))

    # pigeon lime: a splash, then it runs
    d = ImageDraw.Draw(cover)
    for name in ("dp_a", "dp_b", "dp_c", "dp_run", "dp_run2"):
        x0, y0, w, h = RECTS[name]
        im = Image.new("L", (w, h), 0)
        q = ImageDraw.Draw(im)
        run = "run" in name
        for _ in range(26 if not run else 9):
            x, y = r.gauss(0.5, 0.15) * w, (r.gauss(0.45, 0.14) if not run else r.uniform(0.06, 0.2)) * h
            k = r.uniform(3, 20) * (0.7 if run else 1.0)
            q.ellipse((x - k, y - k * r.uniform(0.6, 1.0), x + k, y + k), fill=r.randint(170, 255))
            if run or r.random() < 0.25:
                L = r.uniform(0.2, 0.75) * h if run else r.uniform(0.1, 0.3) * h
                q.polygon(((x - k * 0.55, y), (x + k * 0.55, y), (x + k * 0.16, min(h - 4, y + L)), (x - k * 0.16, min(h - 4, y + L))), fill=r.randint(150, 235))
        im = im.filter(ImageFilter.GaussianBlur(1.5))
        g2 = Image.eval(noise.crop((x0, y0, x0 + w, y0 + h)), lambda v: max(0, min(255, int((v - 60) * 3))))
        cover.paste(ImageChops.multiply(im, g2), (x0, y0))
        rgb.paste((176, 174, 160), (x0, y0, x0 + w, y0 + h))
        for _ in range(12):
            x, y = r.gauss(0.5, 0.16) * w + x0, r.gauss(0.4, 0.16) * h + y0
            ImageDraw.Draw(rgb).ellipse((x - 9, y - 7, x + 9, y + 7), fill=(92, 88, 66))
    # a little enamel plate, riveted on by somebody in an office
    x0, y0, w, h = RECTS["tag"]
    dr = ImageDraw.Draw(rgb)
    dr.rectangle((x0, y0, x0 + w, y0 + h), fill=(172, 168, 150))
    ImageDraw.Draw(cover).rounded_rectangle((x0 + 6, y0 + 6, x0 + w - 6, y0 + h - 6), 18, fill=255)
    dr.rounded_rectangle((x0 + 16, y0 + 16, x0 + w - 16, y0 + h - 16), 12, outline=(26, 30, 34), width=6)
    f1, f2 = ImageFont.truetype(font, 92), ImageFont.truetype(font, 50)
    dr.text((x0 + w / 2, y0 + 88), "GB 0147", font=f1, fill=(24, 28, 32), anchor="mm")
    dr.text((x0 + w / 2, y0 + 182), "NODE L8  EAST", font=f2, fill=(24, 28, 32), anchor="mm")
    for (a, b) in ((30, 30), (w - 30, 30), (30, h - 30), (w - 30, h - 30)):
        dr.ellipse((x0 + a - 8, y0 + b - 8, x0 + a + 8, y0 + b + 8), fill=(96, 58, 36))
    # a hand's width of wiped-off grease and old varnish
    x0, y0, w, h = RECTS["smear"]
    im = Image.new("L", (w, h), 0)
    q = ImageDraw.Draw(im)
    for _ in range(40):
        y = r.gauss(0.5, 0.14) * h
        x = r.uniform(0.05, 0.35) * w
        q.line((x, y, x + r.uniform(0.3, 0.6) * w, y + r.uniform(-20, 20)), fill=r.randint(60, 200), width=r.randint(2, 9))
    cover.paste(im.filter(ImageFilter.GaussianBlur(3)), (x0, y0))
    rgb.paste((38, 34, 26), (x0, y0, x0 + w, y0 + h))
    rgb.putalpha(cover)
    os.makedirs(out, exist_ok=True)
    rgb.save(os.path.join(out, "T_GB_Marks.png"))
    print("@@JSON@@{\"file\": \"T_GB_Marks.png\"}")


def signs():
    """Drawn from the shapes in the traffic signs regulations, by hand: a red-bordered triangle with a man digging, a blue disc with a
    white arrow, a weight limit, a closed road; and a pair of number plates nobody has."""
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.environ.get("TD_GB_OUT") or os.path.normpath(os.path.join(here, "..", "export", "bridge"))
    path = next(p for p in (os.path.join(here, "..", "tools", "fonts", "Carlito-Bold.ttf"), "/home/claude/fonts/Carlito-Bold.ttf") if os.path.exists(p))
    k = 2
    im = Image.new("RGB", (SW * k, SH * k), (120, 120, 118))
    d = ImageDraw.Draw(im)
    RED, WHITE, BLUE, BLACK, YELLOW = (176, 22, 26), (226, 226, 220), (16, 66, 142), (16, 16, 18), (236, 176, 22)

    def text(x, y, s, size, fill, anchor="mm"):
        d.text((x * k, y * k), s, font=ImageFont.truetype(path, int(size * k)), fill=fill, anchor=anchor)

    def poly(pts, fill):
        d.polygon([(x * k, y * k) for x, y in pts], fill=fill)

    def disc(x, y, r, fill):
        d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=fill)

    def limb(pts, w, fill=BLACK):
        d.line([(x * k, y * k) for x, y in pts], fill=fill, width=int(w * k), joint="curve")
        for x, y in pts:
            disc(x, y, w / 2, fill)
    d.rectangle((0, 0, 512 * k, 512 * k), fill=RED)                      # works: point up
    poly([(256, 118), (92, 402), (420, 402)], WHITE)
    disc(236, 214, 21, BLACK)                                            # the man, his spade, his heap
    limb([(232, 250), (206, 312)], 34)
    limb([(206, 312), (232, 344), (222, 388)], 21)
    limb([(204, 312), (180, 348), (156, 388)], 21)
    limb([(238, 252), (268, 288), (296, 300)], 15)
    limb([(226, 262), (238, 304), (266, 322)], 15)
    limb([(246, 336), (326, 286)], 8)
    poly([(228, 336), (252, 322), (262, 340), (240, 356)], BLACK)
    poly([(286, 390), (322, 330), (346, 318), (372, 340), (398, 390)], BLACK)
    d.rectangle((512 * k, 0, 1024 * k, 512 * k), fill=WHITE)             # keep right
    disc(768, 256, 238, BLUE)
    limb([(654, 142), (838, 326)], 58, WHITE)
    poly([(898, 386), (878, 214), (726, 366)], WHITE)
    d.rectangle((0, 512 * k, 384 * k, 1024 * k), fill=WHITE)             # weak bridge
    d.rounded_rectangle((8 * k, 520 * k, 376 * k, 1016 * k), 22 * k, outline=BLACK, width=8 * k)
    text(192, 566, "WEAK", 66, BLACK)
    text(192, 626, "BRIDGE", 66, BLACK)
    disc(192, 822, 160, RED)
    disc(192, 822, 128, WHITE)
    text(192, 806, "18T", 128, BLACK)
    text(192, 884, "m g w", 44, BLACK)
    d.rectangle((384 * k, 512 * k, 1024 * k, 712 * k), fill=RED)         # road closed
    d.rounded_rectangle((394 * k, 522 * k, 1014 * k, 702 * k), 14 * k, outline=WHITE, width=6 * k)
    text(704, 612, "ROAD CLOSED", 92, WHITE)
    for name, c in (("plate_f", WHITE), ("plate_r", YELLOW)):
        x, y, w, h = SIGNS[name]
        d.rectangle((x * k, y * k, (x + w) * k, (y + h) * k), fill=c)
        text(x + w / 2, y + h / 2 + 4, "GR61 ROP", 112, BLACK)
    r = random.Random(3)                                                 # they have stood in a yard and on a verge: scuffs, dirt
    grime = Image.effect_noise((SW, SH), 60).resize((SW * k, SH * k), Image.BICUBIC)
    blots = Image.effect_noise((12, 12), 110).resize((SW * k, SH * k), Image.BICUBIC)
    runs = Image.effect_noise((SW // 5, 7), 120).resize((SW * k, SH * k), Image.BICUBIC)      # rain has washed it down in streaks
    mask = Image.eval(ImageChops.multiply(ImageChops.multiply(grime, blots), ImageChops.lighter(runs, blots)), lambda v: max(0, min(110, int((v - 14) * 1.7))))
    im = Image.composite(Image.new("RGB", im.size, (62, 56, 44)), im, mask)
    d = ImageDraw.Draw(im)
    for _ in range(90):
        x, y, L, a = r.uniform(0, SW), r.uniform(0, SH), r.uniform(6, 60), r.uniform(-0.6, 0.6)
        d.line((x * k, y * k, (x + L * math.cos(a)) * k, (y + L * math.sin(a)) * k), fill=(150, 148, 140), width=r.choice((1, 1, 2)))
    im.resize((SW, SH), Image.LANCZOS).save(os.path.join(out, "T_GB_Signs.png"))


if __name__ == "__main__":
    main()
    signs()
