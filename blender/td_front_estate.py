"""THE DROP - what clings to the blocks of flats and to the bus stop: dirt runs, soot, lime, damp, plates, notices, timetables, two posters.

    python3 blender/td_front_estate.py [out.png]                     (on the Linux side; needs Pillow, numpy and its fonts)

Writes export/fronts/T_Front_Estate.png, 4096 x 4096 with alpha. td_front_blocks.py and td_city_busstop.py put the cells on their quads and
import uv() for them; that part needs none of the libraries. The stains are drawn, not photographed: rain that runs off a sill's ends, soot over a
flue, lime that the wet brings out of the brickwork. Every name on the signs is invented.
"""
import math
import os
import random
import subprocess
import sys

PX = 4096
CELLS = {"ad0": (0, 0, 1024, 1536), "ad1": (1024, 0, 1024, 1536), "tt0": (2048, 0, 768, 942), "tt1": (2816, 0, 704, 958), "entry": (3520, 0, 384, 704), "notice": (2048, 960, 640, 896),
         "noball": (2816, 960, 640, 448), "cctv": (3456, 960, 320, 448), "riser": (3776, 960, 320, 320), "block0": (2816, 1408, 512, 256), "block1": (3328, 1408, 512, 256),
         "gauge0": (2816, 1664, 512, 192), "gauge1": (3328, 1664, 512, 192)}
CELLS.update({"soot%d" % i: (256 * i, 1856, 256, 768) for i in range(8)})
CELLS.update({"fan%d" % i: (2048 + 384 * i, 1856, 384, 384) for i in range(2)})
CELLS.update({"lime%d" % i: (2816 + 512 * i, 1856, 512, 512) for i in range(2)})
CELLS.update({"rust%d" % i: (2048 + 96 * i, 2240, 96, 384) for i in range(4)})
CELLS.update({"moss%d" % i: (2432 + 192 * i, 2240, 192, 384) for i in range(2)})
CELLS.update({"drip%d" % i: (1024 * i, 2640, 1024, 384) for i in range(4)})
CELLS.update({"band%d" % i: (1024 * i, 3040, 1024, 128) for i in range(4)})
CELLS.update({"damp%d" % i: (1024 * i, 3184, 1024, 384) for i in range(3)})
CELLS.update({"crack%d" % i: (3072 + 512 * i, 3184, 512, 896) for i in range(2)})
CELLS.update({"flag0": (0, 3584, 384, 512), "flag1": (384, 3584, 384, 512), "pane0": (768, 3584, 240, 512), "pane1": (1008, 3584, 240, 512), "scratch0": (1248, 3584, 320, 256),
              "scratch1": (1248, 3840, 320, 256), "fascia0": (1568, 3584, 1504, 64), "fascia1": (1568, 3648, 1504, 64), "frit": (1568, 3712, 1024, 48), "flyer0": (1568, 3776, 192, 272),
              "flyer1": (1760, 3776, 192, 272), "flyer2": (1952, 3776, 192, 272), "bin0": (2144, 3776, 384, 160), "bin1": (2144, 3936, 384, 160)})


def uv(name):
    """(u0, v0, u1, v1) of a cell; v runs up."""
    x, y, w, h = CELLS[name]
    p = 2.0
    return ((x + p) / PX, 1.0 - (y + h - p) / PX, (x + w - p) / PX, 1.0 - (y + p) / PX)


def draw(out):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    F = np.float32
    cache = {}

    def font(spec, px):
        px = max(6, int(px))
        if (spec, px) not in cache:
            fam, _, sty = spec.partition(":")
            path = subprocess.run(["fc-match", "-f", "%{file}", fam + (":style=" + sty if sty else "")], capture_output=True, text=True).stdout
            f = ImageFont.truetype(path, px)
            try:
                f.set_variation_by_name(sty or "Regular")
            except Exception:  # noqa
                pass
            cache[(spec, px)] = f
        return cache[(spec, px)]

    def wide(t, f):
        b = f.getbbox(t)
        return b[2] - b[0]

    def fit(t, spec, px, w):
        while px > 7 and wide(t, font(spec, px)) > w:
            px -= 1
        return font(spec, px)

    def noise(rng, h, w, sy, sx, octaves=1):
        """Smooth noise 0..1, grains sy x sx pixels."""
        a = np.zeros((h, w), F)
        amp = total = 0.0
        amp = 1.0
        for _ in range(octaves):
            gh, gw = max(2, int(h / sy) + 3), max(2, int(w / sx) + 3)
            g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8)).resize((int(gw * sx) + 1, int(gh * sy) + 1), Image.BICUBIC)
            b = np.asarray(g).astype(F)
            oy, ox = int(sy), int(sx)
            b = b[oy:oy + h, ox:ox + w]
            if b.shape != (h, w):
                b = np.asarray(Image.fromarray(b.astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(F)
            a += b / 255.0 * amp
            total += amp
            amp *= 0.5
            sy, sx = max(1.0, sy / 2), max(1.0, sx / 2)
        return a / total

    def ease(v, a, b):
        t = np.clip((v - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    def cell(rgb, a):
        h, w = a.shape
        c = np.ones((h, w, 4), F)
        c[..., :3] = np.array(rgb, F) / 255.0 if np.ndim(rgb) == 1 else rgb
        c[..., 3] = np.clip(a, 0, 1)
        return Image.fromarray((c * 255 + 0.5).astype(np.uint8), "RGBA")

    # ---------------------------------------------------------------- stains
    def brick(h, w, ppm, rng):
        """How much a wall of 74 x 222 mm bricks takes the dirt: each face its own, the joints more."""
        y, x = np.mgrid[0:h, 0:w].astype(F)
        row = np.floor(y / (0.07407 * ppm))
        col = np.floor(x / (0.2222 * ppm) + 0.5 * (row % 2))
        r = np.sin(row * 12.9898 + col * 78.233) * 43758.5453
        r = r - np.floor(r)
        fy, fx = (y / (0.07407 * ppm)) % 1.0, (x / (0.2222 * ppm) + 0.5 * (row % 2)) % 1.0
        joint = np.maximum(ease(np.abs(fy - 0.5), 0.40, 0.46), ease(np.abs(fx - 0.5), 0.462, 0.485))
        return 0.72 + 0.36 * r + 0.22 * joint

    def soot(i):
        """Rain off the end of a sill: black at the drip, splitting into threads, gone after a metre. 0.33 x 1 m."""
        rng = np.random.default_rng(100 + i)
        h, w = 768, 256
        y, x = np.mgrid[0:h, 0:w].astype(F) / F(h)
        cx = w / h * 0.5 + 0.010 * np.sin(y * 9.0 + i)
        body = np.exp(-((x - cx) / (0.030 + 0.052 * y ** 0.7 + 0.014 * (i % 3))) ** 2)
        threads = ease(noise(rng, h, w, 300, 7, 2), 0.36, 0.66)
        length = 0.55 + 0.42 * rng.random()
        fade = np.clip(1.0 - (y / length) ** (0.9 + 0.7 * rng.random()), 0, 1) * ease(y, 0.0, 0.012)
        a = body * (0.35 + 0.65 * threads) * fade ** 0.75 * brick(h, w, 768.0, rng) * (0.92 + 0.30 * rng.random())
        for _ in range(2):                                           # a thread or two that ran on alone
            tx, tl = w / h * 0.5 + rng.uniform(-0.07, 0.07), rng.uniform(0.5, 0.95)
            a = np.maximum(a, 0.60 * np.exp(-((x - tx - 0.006 * np.sin(y * 14)) / 0.0065) ** 2) * np.clip(1 - y / tl, 0, 1) ** 0.8 * ease(y, 0.02, 0.10))
        return cell((26, 24, 21), a)

    def fan(i):
        """The soot over a boiler's flue, blown up the wall. 0.8 x 0.8 m, the flue at the foot."""
        rng = np.random.default_rng(140 + i)
        h = w = 384
        y, x = np.mgrid[0:h, 0:w].astype(F) / F(h)
        up = 1.0 - y
        a = np.exp(-((x - 0.5 - 0.10 * up * (1 if i else -1)) / (0.10 + 0.26 * up)) ** 2) * np.exp(-(np.maximum(up - 0.12, 0) / 0.40) ** 2)
        a *= 0.35 + 0.85 * noise(rng, h, w, 60, 36, 3)
        return cell((24, 22, 20), a * 0.75 * brick(h, w, 480.0, rng) * ease(x, 0.0, 0.06) * ease(1 - x, 0.0, 0.06) * ease(y, 0.0, 0.08))

    def lime(i):
        """Efflorescence: a pale bloom of salts under a wet band, on the faces more than in the joints. 2.4 x 1.2 m."""
        rng = np.random.default_rng(160 + i)
        h = w = 512
        y, x = np.mgrid[0:h, 0:w].astype(F) / F(h)
        spot = np.exp(-(((x - 0.5) / 0.27) ** 4 + ((y - 0.18) / 0.42) ** 2)) * 1.25
        n = noise(rng, h, w, 90, 60, 3)
        a = ease(n * spot, 0.18, 0.86) * (1.45 - 0.75 * brick(h, w, 426.0, rng)) * (0.60 + 0.5 * noise(rng, h, w, 120, 9, 2))
        return cell((200, 192, 178), np.clip(a * ease(x, 0.0, 0.10) * ease(1 - x, 0.0, 0.10) * ease(1 - y, 0.0, 0.10), 0, 1) * 0.42)

    def rust(i):
        rng = np.random.default_rng(180 + i)
        h, w = 384, 96
        y, x = np.mgrid[0:h, 0:w].astype(F) / F(h)
        a = np.exp(-((x - w / h * 0.5 - 0.006 * np.sin(y * 12 + i)) / (0.020 + 0.030 * y)) ** 2) * (0.35 + 0.65 * ease(noise(rng, h, w, 200, 5, 2), 0.35, 0.65))
        return cell((104, 50, 22), a * np.clip(1 - y / (0.6 + 0.35 * rng.random()), 0, 1) ** 0.8 * ease(y, 0, 0.02) * 0.85)

    def moss(i):
        """Green where an overflow drips."""
        rng = np.random.default_rng(190 + i)
        h, w = 384, 192
        y, x = np.mgrid[0:h, 0:w].astype(F) / F(h)
        a = np.exp(-((x - w / h * 0.5) / (0.030 + 0.11 * y ** 0.8)) ** 2) * (0.30 + 0.75 * ease(noise(rng, h, w, 150, 9, 3), 0.33, 0.66)) * np.clip(1.05 - y, 0, 1) ** 0.7 * ease(y, 0, 0.02)
        c = np.array((40, 52, 26), F) / 255 + (np.array((62, 70, 40), F) / 255 - np.array((40, 52, 26), F) / 255) * noise(rng, h, w, 20, 16, 2)[..., None]
        return cell(c, a * 0.9)

    def drip(i):
        """What the concrete band above lets go: a dark edge and many short runs. 3 x 1.12 m."""
        rng = np.random.default_rng(200 + i)
        h, w = 384, 1024
        y, x = np.mgrid[0:h, 0:w].astype(F)
        y /= h
        reach = 0.10 + 0.95 * np.clip(noise(rng, 1, w, 1, 70, 3)[0] - 0.30, 0, 1) ** 1.3 * (0.4 + 1.2 * noise(rng, 1, w, 1, 9, 2)[0])
        a = np.clip(1.0 - y / np.maximum(reach, 0.03), 0, 1) ** 0.9 * (0.40 + 0.60 * ease(noise(rng, h, w, 120, 8, 2), 0.35, 0.65))
        a = np.maximum(a, 0.55 * np.exp(-(y / 0.035) ** 2))
        ends = ease(x, 0, 30) * ease(w - 1 - x, 0, 30)
        return cell((30, 28, 24), a * 0.62 * brick(h, w, 341.0, rng) * (0.4 + 0.6 * ends))

    def band(i):
        """The film on a concrete band: soot in the pores, washed thin where the rain runs. 3 x 0.3 m."""
        rng = np.random.default_rng(220 + i)
        h, w = 128, 1024
        y, x = np.mgrid[0:h, 0:w].astype(F)
        a = 0.20 + 0.60 * ease(noise(rng, h, w, 90, 120, 3), 0.35, 0.70) + 0.35 * ease(noise(rng, h, w, 200, 10, 2), 0.50, 0.72)
        a += 0.35 * (y / h) ** 3
        return cell((44, 41, 35), a * 0.62)

    def damp(i):
        """Rising damp and splash at a wall's foot, green in its lower part. 3 x 1.12 m, the ground at the lower edge."""
        rng = np.random.default_rng(240 + i)
        h, w = 384, 1024
        y, x = np.mgrid[0:h, 0:w].astype(F)
        up = 1.0 - y / h
        top = 0.22 + 0.62 * noise(rng, 1, w, 1, 130, 3)[0]
        a = 1.0 - ease(up, top * 0.45, top)
        a *= 0.55 + 0.45 * noise(rng, h, w, 50, 50, 3)
        g = ease(noise(rng, h, w, 60, 90, 3), 0.42, 0.66) * (1 - ease(up, 0.05, 0.42))
        c = (np.array((36, 33, 28), F) + (np.array((44, 54, 28), F) - np.array((36, 33, 28), F)) * g[..., None]) / 255
        return cell(c, a * 0.66 * brick(h, w, 341.0, rng))

    def crack(i):
        """A crack that climbs the joints, half a brick over and a course up, wider at the top. 1.33 x 2.33 m."""
        rnd = random.Random(260 + i)
        w, h, ppm = 512, 896, 384.0
        S = 3
        im = Image.new("L", (w * S, h * S), 0)
        d = ImageDraw.Draw(im)
        cu, br = 0.07407 * ppm * S, 0.1111 * ppm * S
        x, y, last = (1.5 + 0.5 * i) * br, h * S - 0.4 * cu, 1             # the upright joints lie half a brick over in every course: it must step each time
        while y > 0.3 * cu:
            wd = (0.0060 + 0.0220 * (1 - y / (h * S)) ** 1.2) * ppm * S * rnd.uniform(0.75, 1.2)
            y2, there = y - cu, x / (w * S)
            d.line([(x + rnd.uniform(-2, 2), y), (x + rnd.uniform(-2, 2), y2)], fill=255, width=max(3, int(wd)))
            want = 0.10 + 0.80 * (1 - y / (h * S))                          # where it should be by now, on its way across
            s = 1 if rnd.random() < 0.5 + 2.2 * (want - there) else -1
            d.line([(x, y2), (x + s * br, y2 + rnd.uniform(-1, 1))], fill=255, width=max(3, int(wd * 0.9)))
            x, y, last = x + s * br, y2, s
        m = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(F) / 255.0
        dust = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(F) / 255.0
        c = np.array((150, 140, 124), F) / 255 + (np.array((9, 8, 7), F) - np.array((150, 140, 124), F)) / 255 * ease(m, 0.15, 0.55)[..., None]
        return cell(c, np.maximum(ease(m, 0.12, 0.5), dust * 0.55))

    # ---------------------------------------------------------------- plates
    def plate(w, h, bg, r=18, rust=6, seed=1, edge=None):
        """An enamelled or painted plate, screwed on, old: chips and rust round the holes."""
        rnd = random.Random(seed)
        im = Image.new("RGBA", (w, h), tuple(bg) + (0,))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((2, 2, w - 3, h - 3), r, fill=tuple(bg) + (255,), outline=edge, width=8 if edge else 0)
        for x, y in ((r + 14, r + 14), (w - r - 14, r + 14), (r + 14, h - r - 14), (w - r - 14, h - r - 14)):
            for _ in range(rust):
                q, a = rnd.uniform(3, 11), rnd.uniform(0, 6.28)
                cx, cy = x + math.cos(a) * rnd.uniform(0, 14), y + math.sin(a) * rnd.uniform(0, 14)
                d.ellipse((cx - q, cy - q, cx + q, cy + q), fill=(104, 56, 30, 255))
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(120, 118, 112, 255), outline=(60, 58, 54, 255), width=2)
        return im, d

    def grime(im, seed, k=0.35, sx=None):
        rng = np.random.default_rng(seed)
        a = np.asarray(im).astype(F)
        h, w = a.shape[:2]
        n = 1.0 - k * ease(noise(rng, h, w, h / 2.5, sx or w / 14.0, 3), 0.42, 0.75) * (0.4 + 0.6 * np.linspace(0, 1, h)[:, None])
        a[..., :3] *= n[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

    def noball():
        w, h = 640, 448
        im, d = plate(w, h, (226, 226, 218), seed=3, edge=(24, 40, 90))
        f = font("Fira Sans:Bold", 122)
        for i, t in enumerate(("NO BALL", "GAMES")):
            d.text((w / 2, 128 + i * 128), t, font=f, fill=(24, 40, 90), anchor="mm")
        d.text((w / 2, 366), "Low Bank Housing Association", font=font("Fira Sans:Medium", 32), fill=(24, 40, 90), anchor="mm")
        return grime(im, 31, 0.20)

    def cctv():
        w, h = 320, 448
        im, d = plate(w, h, (236, 200, 40), r=10, seed=5)
        d.rounded_rectangle((70, 60, 250, 150), 12, fill=(24, 24, 24))
        d.polygon([(250, 84), (290, 66), (290, 144), (250, 126)], fill=(24, 24, 24))
        d.rectangle((140, 150, 170, 196), fill=(24, 24, 24))
        for i, (t, s) in enumerate((("CCTV", 104), ("IN OPERATION", 40), ("day and night", 34))):
            d.text((w / 2, (252, 326, 372)[i]), t, font=font("Fira Sans:Bold", s), fill=(24, 24, 24), anchor="mm")
        return grime(im, 32, 0.22)

    def riser():
        w = h = 320
        im, d = plate(w, h, (160, 22, 20), r=8, seed=6, edge=(214, 210, 200))
        for i, t in enumerate(("DRY", "RISER", "INLET")):
            d.text((w / 2, 82 + 78 * i), t, font=font("Fira Sans:Bold", 72), fill=(232, 228, 218), anchor="mm")
        return grime(im, 33)

    def block(i):
        w, h = 512, 256
        im, d = plate(w, h, (30, 36, 44), r=8, seed=8 + i)
        d.text((w / 2, h / 2 + 4), ("1 \u2013 18", "19 \u2013 36")[i], font=font("Fira Sans:SemiBold", 132), fill=(222, 220, 210), anchor="mm")
        return grime(im, 34 + i)

    def entry():
        """The entry panel: brushed steel, eighteen buttons with their names, a grille to speak into."""
        w, h = 384, 704
        rng = np.random.default_rng(9)
        n = noise(rng, h, w, 2, 220, 1) * 20
        a = np.full((h, w, 4), 255, F)
        a[..., :3] = np.array((150, 151, 150), F) + n[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im)
        for y in range(5):
            for x in range(9):
                d.ellipse((130 + x * 15 - 4, 48 + y * 15 - 4, 130 + x * 15 + 4, 48 + y * 15 + 4), fill=(22, 22, 22))
        names = ("1A OKAFOR", "1B", "1C Mrs LENNOX", "2A", "2B HART", "2C SINGH", "3A Pike", "3B NOWAK", "3C", "4A E. DOYLE", "4B", "4C ADEYEMI", "5A Flat 5a", "5B CROFT", "5C", "6A MARR", "6B", "6C VALE")
        for k, t in enumerate(names):
            c, r = k % 2, k // 2
            x, y = 26 + c * 176, 150 + r * 56
            d.rounded_rectangle((x, y, x + 116, y + 34), 4, fill=(228, 224, 206) if k % 5 else (198, 190, 160), outline=(80, 80, 80))
            d.text((x + 6, y + 17), t, font=fit(t, "Comic Relief" if k % 3 == 0 else "Fira Sans:Medium", 20, 106), fill=(30, 34, 60), anchor="lm")
            d.ellipse((x + 124, y + 4, x + 150, y + 30), fill=(70, 70, 70) if k != 8 else (40, 26, 20), outline=(200, 200, 198), width=2)
        d.text((w / 2, 670), "TRADES 7 \u2013 11 am", font=font("Fira Sans:Medium", 26), fill=(40, 40, 40), anchor="mm")
        return grime(im, 36, 0.25)

    def paper(d_im, x, y, w, h, bg, rows, turn, seed):
        """A sheet of paper pinned up."""
        p = Image.new("RGBA", (w, h), tuple(bg) + (255,))
        d = ImageDraw.Draw(p)
        q = 12
        for t, spec, s, c in rows:
            f = fit(t, spec, s, w - 24)
            d.text((w / 2, q), t, font=f, fill=c, anchor="ma")
            q += int(f.size * 1.25)
        while q < h - 26:
            d.line((16, q, w - 16 - random.Random(seed + q).randint(0, w // 3), q), fill=(110, 110, 112), width=2)
            q += 13
        d.ellipse((w / 2 - 6, 3, w / 2 + 6, 15), fill=(180, 30, 30))
        p = p.rotate(turn, expand=True, resample=Image.BICUBIC)
        d_im.alpha_composite(p, (x, y))

    def notice():
        w, h = 640, 896
        im = Image.new("RGBA", (w, h), (38, 58, 44, 255))
        rng = np.random.default_rng(12)
        a = np.asarray(im).astype(F)
        a[..., :3] *= (0.85 + 0.3 * noise(rng, h, w, 3, 3, 2))[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 74), fill=(22, 28, 24, 255))
        d.text((w / 2, 38), "RESIDENTS' NOTICES", font=font("Fira Sans:SemiBold", 44), fill=(224, 220, 206), anchor="mm")
        K, R_, B_ = (26, 26, 28), (170, 20, 26), (20, 50, 110)
        paper(im, 26, 96, 270, 360, (244, 243, 236), (("CRACKS", "Fira Sans:ExtraBold", 62, R_), ("in the stairwell:", "Fira Sans:Medium", 28, K), ("write down the date", "Fira Sans:Medium", 28, K), ("and tell flat 2A", "Fira Sans:Medium", 28, K)), 1.5, 1)
        paper(im, 330, 92, 278, 200, (250, 236, 120), (("LIFT", "Anton", 66, K), ("out of order", "Fira Sans:Bold", 36, K)), -2.0, 2)
        paper(im, 336, 316, 262, 300, (240, 244, 248), (("BIN DAY", "Fira Sans:ExtraBold", 46, B_), ("moves to Thursday", "Fira Sans:Medium", 27, K), ("from 7 December", "Fira Sans:Medium", 27, K)), 1.0, 3)
        paper(im, 34, 486, 268, 176, (246, 214, 220), (("LOST: grey cat", "Comic Relief", 32, K), ("ask at 4C", "Comic Relief", 28, K)), -1.5, 4)
        paper(im, 320, 644, 290, 220, (238, 236, 226), (("RESIDENTS' MEETING", "Fira Sans:Bold", 31, K), ("Thursday 7.30", "Fira Sans:Bold", 31, R_), ("in the laundry room", "Fira Sans:Medium", 25, K)), 2.2, 5)
        paper(im, 40, 690, 250, 170, (232, 238, 226), (("STAIRS: whose week?", "Comic Relief", 26, K),), 0.8, 6)
        return im

    def gauge(i):
        """A tell-tale: two clear plates screwed either side of a crack, a grid in millimetres and a cross; somebody writes the dates beside it."""
        w, h = 512, 192
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((20, 40, 300, 150), 8, fill=(214, 220, 216, 235), outline=(150, 156, 152, 255), width=2)
        d.rounded_rectangle((180, 48, 440, 142), 8, fill=(206, 214, 210, 235), outline=(150, 156, 152, 255), width=2)
        cx, cy = 240, 95
        for k in range(-10, 11):
            lw = 3 if k % 5 == 0 else 1
            d.line((cx + k * 6, cy - 36, cx + k * 6, cy + 36), fill=(60, 66, 70, 255), width=lw)
        for k in range(-6, 7):
            d.line((cx - 62, cy + k * 6, cx + 62, cy + k * 6), fill=(60, 66, 70, 255), width=3 if k % 5 == 0 else 1)
        dx, dy = ((15, -5), (27, -9))[i]
        d.line((cx + dx, cy - 44, cx + dx, cy + 44), fill=(200, 20, 20, 255), width=3)
        d.line((cx - 70, cy + dy, cx + 72, cy + dy), fill=(200, 20, 20, 255), width=3)
        for x in (44, 412):
            d.ellipse((x - 8, 87, x + 8, 103), fill=(120, 122, 122, 255), outline=(50, 50, 50, 255), width=2)
        f = font("Comic Relief", 21)
        for k, t in enumerate((("Jan 0.5", "Mar 1", "Jun 1.5", "Sep 2.5"), ("Jan 1", "Jun 2.5", "Oct 3.5", "Dec 4.5!"))[i]):
            d.text((24 + k * 122, 164), t, font=f, fill=(30, 30, 34, 255), anchor="lm")
        d.text((60, 22), ("2A  gauge 3", "2A  gauge 4")[i], font=f, fill=(30, 30, 34, 255), anchor="lm")
        return im

    # ---------------------------------------------------------------- the bus stop
    def fade_print(im, seed, k=0.16):
        """A poster that has hung a winter behind scratched plastic."""
        rng = np.random.default_rng(seed)
        a = np.asarray(im.convert("RGB")).astype(F) / 255
        h, w = a.shape[:2]
        g = a.mean(-1, keepdims=True)
        a = (g + (a - g) * 0.86) * (1 - k * noise(rng, h, w, h / 3, w / 3, 3)[..., None]) + 0.03
        n = ease(noise(rng, h, w, 26, 900, 2), 0.66, 0.80) * 0.10
        return Image.fromarray((np.clip(a + n[..., None], 0, 1) * 255).astype(np.uint8)).convert("RGBA")

    def ad0():
        """The developer's own promise, opposite the hole. Somebody has answered it."""
        w, h = 1024, 1536
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        t = np.clip(yy / 1080, 0, 1)[..., None]
        sky = np.array((38, 84, 116), F) * (1 - t) + np.array((248, 196, 132), F) * t
        s = np.exp(-(((xx - 720) / 300) ** 2 + ((yy - 860) / 260) ** 2))[..., None]
        sky = sky + (np.array((255, 236, 190), F) - sky) * s * 0.85
        im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(im)
        rnd = random.Random(4)
        for x, top, bw, c in ((60, 520, 190, (58, 74, 92)), (270, 390, 170, (232, 226, 214)), (460, 610, 230, (176, 104, 74)), (708, 470, 180, (222, 214, 200)), (900, 640, 170, (70, 88, 104))):
            d.rectangle((x, top, x + bw, 1120), fill=c)
            for r in range(int((1100 - top) / 44)):
                for q in range(int(bw / 34)):
                    lit = rnd.random() < 0.45
                    d.rectangle((x + 10 + q * 34, top + 16 + r * 44, x + 32 + q * 34, top + 44 + r * 44), fill=(255, 226, 160) if lit else tuple(int(v * 0.62) for v in c))
                if r % 2 == 0:
                    d.rectangle((x - 6, top + 46 + r * 44, x + bw + 6, top + 51 + r * 44), fill=tuple(int(v * 0.8) for v in c))
        for k in range(13):                                          # trees nobody has planted yet
            x, r = 30 + k * 84 + rnd.randint(-16, 16), rnd.randint(44, 70)
            d.rectangle((x - 5, 1050, x + 5, 1130), fill=(70, 56, 44))
            d.ellipse((x - r, 1072 - r * 1.5, x + r, 1072 + r * 0.4), fill=(86 + rnd.randint(-10, 20), 122, 74))
        d.rectangle((0, 1118, w, 1150), fill=(206, 196, 178))
        for k in range(9):                                           # the river
            y = 1150 + k * 16
            d.rectangle((0, y, w, y + 16), fill=(52 + 9 * k, 104 + 6 * k, 126 + 3 * k))
        for k in range(60):
            x, y = rnd.randint(0, w), rnd.randint(1154, 1290)
            d.line((x, y, x + rnd.randint(20, 90), y), fill=(250, 224, 176), width=2)
        d.rectangle((0, 1290, w, h), fill=(20, 44, 58))
        d.text((64, 70), "Riverside Yards", font=fit("Riverside Yards", "Cardo:Bold", 168, 900), fill=(252, 248, 236))
        d.text((68, 262), "PHASE 2 NOW SELLING", font=font("Fira Sans:SemiBold", 62), fill=(252, 232, 190))
        d.text((64, 1318), "Homes on solid ground.", font=fit("Homes on solid ground.", "Cardo:Bold", 100, 880), fill=(252, 248, 236))
        d.text((66, 1436), "One, two and three bedrooms. Show flat open daily.", font=fit("One, two and three bedrooms. Show flat open daily.", "Fira Sans:Medium", 38, 640), fill=(222, 214, 196))
        d.text((960, 1490), "CARRICK", font=font("Archivo Black", 50), fill=(240, 170, 60), anchor="rs")
        im = fade_print(im, 71)
        g = Image.new("L", (w * 2, 560), 0)                                                # sprayed across it in the last days
        gd, gf, gx = ImageDraw.Draw(g), font("Comic Relief:Bold", 268), 110
        for ch in "WHO KNEW?":                                                             # a spray can: fat, even strokes, no letter quite in line
            gd.text((gx, 280 + rnd.randint(-26, 26)), ch, font=gf, fill=255, anchor="lm", stroke_width=12, stroke_fill=255)
            gx += int(gf.getlength(ch) * 0.98) + 8
        g = g.rotate(5, resample=Image.BICUBIC).resize((w, 280), Image.LANCZOS)
        soft = g.filter(ImageFilter.GaussianBlur(9))
        m = Image.new("L", (w, h), 0)
        m.paste(Image.fromarray(np.maximum(np.asarray(g), (np.asarray(soft) * 0.55).astype(np.uint8))), (0, 700))
        md = ImageDraw.Draw(m)
        for _ in range(7):
            x, y = rnd.randint(140, 900), rnd.randint(880, 930)
            md.line((x, y, x + rnd.randint(-2, 2), y + rnd.randint(60, 240)), fill=220, width=rnd.randint(4, 8))
        im.paste((176, 16, 18, 255), (0, 0), m)
        return im

    def ad1():
        """The other stop: late buses in December."""
        w, h = 1024, 1536
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        t = np.clip(yy / h, 0, 1)[..., None]
        a = np.array((14, 20, 44), F) * (1 - t) + np.array((46, 34, 74), F) * t
        im = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
        rnd = random.Random(8)
        for _ in range(46):                                          # wet street lights out of focus
            l = Image.new("L", (w, h), 0)
            r, x, y = rnd.uniform(26, 90), rnd.uniform(0, w), rnd.uniform(420, 1180)
            ImageDraw.Draw(l).ellipse((x - r, y - r, x + r, y + r), fill=int(rnd.uniform(30, 120)))
            im.paste(rnd.choice(((255, 196, 96), (255, 150, 60), (250, 80, 70), (120, 200, 255), (255, 236, 190))) + (255,), (0, 0), l.filter(ImageFilter.GaussianBlur(r * 0.08)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((150, 640, 874, 1120), 40, fill=(150, 22, 26))                      # a bus, from the front
        d.rounded_rectangle((186, 676, 838, 746), 12, fill=(16, 16, 18))
        d.text((512, 711), "41  LOW BANK", font=font("DejaVu Sans Mono", 56), fill=(255, 176, 40), anchor="mm")
        d.rounded_rectangle((186, 766, 838, 966), 18, fill=(250, 226, 170))
        d.line((512, 766, 512, 966), fill=(30, 20, 20), width=10)
        for x in (300, 640, 740):
            d.ellipse((x - 28, 820, x + 28, 884), fill=(70, 46, 40))
            d.rounded_rectangle((x - 46, 884, x + 46, 966), 20, fill=(50, 60, 84))
        for x in (236, 788):
            d.ellipse((x - 40, 1010, x + 40, 1078), fill=(255, 250, 226))
        d.rectangle((196, 1120, 300, 1180), fill=(14, 14, 16))
        d.rectangle((724, 1120, 828, 1180), fill=(14, 14, 16))
        for i, t in enumerate(("Late buses", "home")):
            d.text((70, 76 + i * 168), t, font=font("Fira Sans:ExtraBold", 172), fill=(255, 244, 220))
        d.text((74, 452), "every 20 minutes until three", font=font("Fira Sans:Medium", 58), fill=(255, 214, 140))
        d.text((74, 526), "all through December", font=font("Fira Sans:Medium", 58), fill=(255, 214, 140))
        d.rectangle((0, 1330, w, h), fill=(246, 242, 230))
        d.text((74, 1378), "Graybridge City Buses", font=font("Fira Sans:Bold", 70), fill=(120, 20, 26))
        d.text((74, 1464), "Day ticket 4.20.  Under 16s ride free after seven.", font=font("Fira Sans:Medium", 36), fill=(40, 40, 44))
        return fade_print(im, 72)

    def timetable(w, h, seed, stop, towards):
        rnd = random.Random(seed)
        im = Image.new("RGBA", (w, h), (246, 245, 240, 255))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 92), fill=(150, 22, 26))
        d.text((22, 46), stop, font=font("Fira Sans:Bold", 46), fill=(250, 246, 236), anchor="lm")
        d.text((22, 118), towards, font=font("Fira Sans:Medium", 26), fill=(40, 40, 44), anchor="lm")
        y = 146
        for route, to, every in (("14", "Wharf Street, City, Hospital", 12), ("41", "Low Bank, Gray Bridge, Northside", 15), ("N7", "Night bus: City, Low Bank", 30)):
            d.rounded_rectangle((20, y, 96, y + 40), 6, fill=(24, 40, 90))
            d.text((58, y + 20), route, font=font("Fira Sans:Bold", 30), fill=(250, 250, 246), anchor="mm")
            d.text((110, y + 20), to, font=fit(to, "Fira Sans:SemiBold", 25, w - 130), fill=(24, 40, 90), anchor="lm")
            y += 50
            rows, rh = (19 if route != "N7" else 6), 13                                     # five in the morning to eleven at night; the night bus from there on
            m0 = rnd.randint(1, every - 2)
            for r in range(rows):
                hr = (5 + r) % 24 if route != "N7" else (23 + r) % 24
                if r % 2 == 0:
                    d.rectangle((20, y, w - 20, y + rh - 1), fill=(230, 230, 224))
                d.text((26, y + rh // 2), "%02d" % hr, font=font("Fira Sans:Bold", 13), fill=(20, 20, 24), anchor="lm")
                for k in range(60 // every):
                    d.text((78 + k * (w - 110) / (60 // every), y + rh // 2), "%02d" % ((m0 + k * every + rnd.randint(-1, 1)) % 60), font=font("Fira Sans:Medium", 13), fill=(50, 50, 54), anchor="lm")
                y += rh
            y += 9
        d.text((22, h - 18), "No service on Christmas Day.  Fares and lost property: ask the driver.", font=fit("No service on Christmas Day.  Fares and lost property: ask the driver.", "Fira Sans:Medium", 18, w - 40), fill=(60, 60, 64), anchor="lm")
        return grime(im, seed + 5, 0.07)

    # ---------------------------------------------------------------- the bus stop
    def flag(i):
        """The stop's own plate, 0.45 x 0.60 m: whose stop it is, where the buses go, which ones."""
        w, h = 384, 512
        im = Image.new("RGBA", (w, h), (238, 237, 230, 255))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 150), fill=(158, 24, 26))
        d.rounded_rectangle((34, 34, 128, 112), 12, fill=(240, 238, 230))                  # a bus
        d.rounded_rectangle((44, 46, 118, 78), 5, fill=(158, 24, 26))
        d.rectangle((79, 46, 83, 78), fill=(240, 238, 230))
        for x in (56, 106):
            d.ellipse((x - 12, 100, x + 12, 124), fill=(240, 238, 230), outline=(158, 24, 26), width=4)
        d.text((150, 76), "Bus Stop", font=fit("Bus Stop", "Fira Sans:Bold", 58, 214), fill=(244, 242, 234), anchor="lm")
        d.text((26, 192), "Halloran Road", font=fit("Halloran Road", "Fira Sans:Bold", 50, 330), fill=(24, 24, 28), anchor="lm")
        d.text((26, 240), ("Stop A", "Stop B")[i], font=font("Fira Sans:SemiBold", 34), fill=(158, 24, 26), anchor="lm")
        d.text((26, 282), ("towards the City", "towards Gray Bridge")[i], font=font("Fira Sans:Medium", 28), fill=(60, 60, 66), anchor="lm")
        x = 26
        for t in ("14", "41", "N7"):
            d.rounded_rectangle((x, 316, x + 102, 376), 8, fill=(24, 40, 90) if t != "N7" else (20, 22, 34))
            d.text((x + 51, 347), t, font=font("Fira Sans:Bold", 44), fill=(246, 245, 238) if t != "N7" else (250, 206, 70), anchor="mm")
            x += 114
        d.rectangle((0, 452, w, h), fill=(206, 205, 198))
        d.text((26, 483), "Low Bank Buses", font=font("Fira Sans:SemiBold", 26), fill=(70, 70, 76), anchor="lm")
        im = grime(im, 300 + i, 0.30)
        a = np.asarray(im).astype(F)
        rng = np.random.default_rng(310 + i)
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        g = ease(noise(rng, h, w, 60, 50, 3), 0.55, 0.80) * np.exp(-np.minimum.reduce([xx, w - xx, yy, h - yy]) / 26.0)      # algae creeping in from the edge
        a[..., :3] = a[..., :3] * (1 - 0.7 * g[..., None]) + np.array((70, 84, 48), F) * 0.7 * g[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

    def pane(i):
        """The dirt on a sheet of glass 0.94 x 2.1 m: splash at its foot, a film in the corners, the runs of the last rain."""
        rng = np.random.default_rng(320 + i)
        h, w = 512, 240
        y, x = np.mgrid[0:h, 0:w].astype(F)
        up, side = 1.0 - y / h, np.minimum(x, w - 1 - x) / w
        a = 0.55 * np.exp(-(up / 0.10) ** 1.3) * (0.5 + 0.8 * noise(rng, h, w, 40, 30, 3)) + 0.40 * np.exp(-side / 0.035) + 0.35 * np.exp(-(1 - up) / 0.03)
        a += 0.20 * ease(noise(rng, h, w, 260, 6, 2), 0.55, 0.78) + 0.05 + 0.10 * ease(noise(rng, h, w, 90, 70, 3), 0.45, 0.75)
        return cell((122, 120, 102), a * 0.75)

    def scratch(i):
        """A name somebody cut into the glass with a key."""
        rnd = random.Random(330 + i)
        w, h, S = 320, 256, 3
        im = Image.new("L", (w * S, h * S), 0)
        d = ImageDraw.Draw(im)
        for _ in range(3):
            x, y = rnd.uniform(0.10, 0.25) * w * S, rnd.uniform(0.35, 0.65) * h * S
            pts = [(x, y)]
            for k in range(rnd.randint(9, 15)):
                x += rnd.uniform(0.02, 0.085) * w * S
                y = min(max(y + rnd.choice((-1, 1)) * rnd.uniform(0.08, 0.38) * h * S, 0.10 * h * S), 0.9 * h * S)
                if x > 0.92 * w * S:
                    break
                pts.append((x, y))
            d.line(pts, fill=rnd.randint(150, 255), width=rnd.choice((3, 4, 5)), joint="curve")
        a = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(F) / 255.0
        return cell((206, 210, 206), a * 0.85)

    def fascia(i):
        w, h = 1504, 64
        im = Image.new("RGBA", (w, h), (232, 231, 224, 255))
        d = ImageDraw.Draw(im)
        d.text((30, h / 2 + 1), "Halloran Road", font=font("Fira Sans:Bold", 44), fill=(24, 24, 28), anchor="lm")
        d.rounded_rectangle((w - 190, 7, w - 24, h - 7), 8, fill=(158, 24, 26))
        d.text((w - 107, h / 2 + 1), ("Stop A", "Stop B")[i], font=font("Fira Sans:Bold", 36), fill=(246, 244, 236), anchor="mm")
        return grime(im, 340 + i, 0.30, 26.0)

    def frit(_=0):
        """The band of white dots that keeps people from walking into the glass."""
        w, h, S = 1024, 48, 4
        im = Image.new("L", (w * S, h * S), 0)
        d = ImageDraw.Draw(im)
        for r, (cy, q) in enumerate(((10, 3.4), (24, 5.6), (38, 3.4))):
            for k in range(-1, w // 14 + 1):
                x = (k + (0.5 if r % 2 else 0.0)) * 14 + 7
                d.ellipse(((x - q) * S, (cy - q) * S, (x + q) * S, (cy + q) * S), fill=255)
        return cell((214, 214, 208), np.asarray(im.resize((w, h), Image.LANCZOS)).astype(F) / 255.0)

    def flyer(i):
        """Papers taped to the shelter: a lost cat, a man with a van, the residents again."""
        w, h = 192, 272
        im = Image.new("RGBA", (w, h), ((244, 242, 234), (250, 226, 90), (236, 240, 246))[i] + (255,))
        d = ImageDraw.Draw(im)
        t = ((("LOST", 58), ("grey cat", 34), ("answers to", 24), ("Biscuit", 40)), (("MAN", 58), ("& VAN", 46), ("any time", 28), ("anywhere", 28)), (("WHO", 58), ("MOVED THE", 30), ("ROAD?", 50), ("Thursday 7.30", 26)))[i]
        y = 16
        for k, (s_, px) in enumerate(t):
            d.text((w / 2, y), s_, font=fit(s_, "Comic Relief:Bold" if i != 2 else "Fira Sans:Bold", px, w - 20), fill=(26, 26, 30) if k or i != 2 else (160, 22, 24), anchor="ma")
            y += int(px * 1.15) + 4
        for k in range(7):                                                                 # strips with the number to tear off, some gone
            if (k + i) % 3:
                d.line((k * w / 7, h - 46, k * w / 7, h), fill=(120, 120, 120), width=1)
            else:
                im.paste((0, 0, 0, 0), (int(k * w / 7), h - 46, int((k + 1) * w / 7), h))
        return grime(im, 350 + i, 0.45)

    def binlabel(i):
        w, h = 384, 160
        im = Image.new("RGBA", (w, h), ((226, 226, 218), (236, 200, 40))[i] + (255,))
        d = ImageDraw.Draw(im)
        for k, (t, px) in enumerate((("LOW BANK HOUSING", 34), (("Flats 19 \u2013 36 only", "NO HOT ASHES")[i], 40), (("Close the lid", "Collected Thursdays")[i], 26))):
            d.text((w / 2, (34, 84, 128)[k]), t, font=fit(t, "Fira Sans:Bold", px, w - 30), fill=(26, 26, 30), anchor="mm")
        im = grime(im, 360 + i, 0.5, 16.0)
        a = np.asarray(im).astype(F)
        rng = np.random.default_rng(370 + i)
        a[..., 3] = 255.0 * ease(noise(rng, h, w, 26, 34, 3) + 0.9 * np.minimum.reduce([np.minimum(np.arange(w), np.arange(w)[::-1])[None, :].repeat(h, 0) / 30.0, np.minimum(np.arange(h), np.arange(h)[::-1])[:, None].repeat(w, 1) / 18.0, np.ones((h, w))]), 0.42, 0.50)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

    sheet = np.zeros((PX, PX, 4), np.uint8)
    make = {"frit": frit, "bin0": lambda: binlabel(0), "bin1": lambda: binlabel(1), "ad0": ad0, "ad1": ad1, "tt0": lambda: timetable(768, 942, 91, "Halloran Road  A", "towards the City and Northside"), "tt1": lambda: timetable(704, 958, 92, "Halloran Road", "Buses from this stop"),
            "entry": entry, "notice": notice, "noball": noball, "cctv": cctv, "riser": riser}
    for k, (x, y, w, h) in CELLS.items():
        base, i = k.rstrip("0123456789"), int(k[len(k.rstrip("0123456789")):] or 0)
        fn = make.get(k) or {"soot": soot, "fan": fan, "lime": lime, "rust": rust, "moss": moss, "drip": drip, "band": band, "damp": damp, "crack": crack, "block": block, "gauge": gauge, "flag": flag, "pane": pane, "scratch": scratch,
                             "fascia": fascia, "flyer": flyer}[base]
        im = fn() if k in make else fn(i)
        a = np.asarray(im.convert("RGBA"))
        assert a.shape[:2] == (h, w), (k, a.shape)
        sheet[y:y + h, x:x + w] = a
    Image.fromarray(sheet, "RGBA").save(out, compress_level=6)
    print("estate", len(CELLS), out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    draw(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "export", "fronts", "T_Front_Estate.png"))
