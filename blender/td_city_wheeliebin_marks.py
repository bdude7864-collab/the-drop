"""THE DROP - what is written on Low Bank's wheelie bins, and their dirt, as one picture of four masks.

    python3 blender/td_city_wheeliebin_marks.py [out.png]           (on the Linux side; needs Pillow, numpy and a bold font)

Writes export/city/T_City_WheelieBin_M.png, 1024 x 1024, linear. Nothing in it is a colour:
  red     sixteen house numbers, four by four, painted on by their owners with a brush, or stuck on (white paint where it is white)
  green   dirt that tiles every metre: runs, splashes, dust
  blue    scratches and scuffs that tile every metre
  alpha   the council's stamp for the front, across the whole picture's width and its upper half
td_city_wheeliebin.py lays them on the bin, td_ue_city_wheeliebins.py's material reads them.
"""
import math
import os
import random
import subprocess
import sys

N = 1024
# strokes of a hand that paints figures with an inch brush, in a box one wide and 1.6 high, y down
FIGURES = {"0": [[(.5, .06), (.14, .35), (.12, 1.1), (.45, 1.52), (.84, 1.2), (.86, .45), (.52, .05)]], "1": [[(.26, .34), (.56, .06), (.54, 1.54)]],
           "2": [[(.14, .38), (.34, .08), (.72, .1), (.82, .46), (.5, .92), (.12, 1.5)], [(.12, 1.5), (.9, 1.46)]],
           "3": [[(.16, .2), (.5, .05), (.82, .3), (.74, .62), (.44, .74), (.82, .92), (.84, 1.3), (.46, 1.54), (.12, 1.34)]],
           "4": [[(.62, .06), (.1, 1.02), (.92, 1.0)], [(.66, .62), (.64, 1.55)]], "5": [[(.8, .08), (.26, .1), (.2, .7), (.6, .62), (.86, .98), (.72, 1.42), (.34, 1.54), (.1, 1.36)]],
           "6": [[(.74, .06), (.3, .5), (.13, 1.1), (.4, 1.53), (.8, 1.32), (.76, .92), (.42, .82), (.16, 1.08)]], "7": [[(.1, .1), (.88, .08), (.5, .8), (.36, 1.54)]],
           "8": [[(.52, .74), (.18, .48), (.34, .1), (.7, .1), (.82, .44), (.5, .74), (.14, 1.1), (.34, 1.52), (.74, 1.5), (.88, 1.12), (.52, .74)]],
           "9": [[(.82, .5), (.5, .76), (.16, .5), (.34, .1), (.72, .1), (.84, .5), (.76, 1.1), (.52, 1.55)]], "A": [[(.06, 1.52), (.48, .3), (.92, 1.5)], [(.24, 1.12), (.78, 1.1)]],
           "B": [[(.2, .34), (.18, 1.52), (.62, 1.48), (.82, 1.2), (.56, .94), (.2, .94)], [(.2, .36), (.6, .38), (.74, .62), (.5, .92)]]}
CELLS = ("14", "27", "3", "108", "52A", "9", "31", "66", "-12", "45", "7", "-23", "88", "19B", "", "-6")       # a dash: bought figures, stuck on


def draw(out):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    rng = random.Random(2407)
    r_ = np.random.default_rng(2407)

    def bold():
        for q in ("Liberation Sans:style=Bold", "DejaVu Sans:style=Bold"):
            p = subprocess.run(["fc-match", "-f", "%{file}", q], capture_output=True, text=True).stdout.strip()
            if p:
                return p
        raise SystemExit("no bold font")

    def spline(ps, n=60):
        ps = [ps[0]] + list(ps) + [ps[-1]]
        res = []
        for i in range(1, len(ps) - 2):
            for k in range(n):
                t, (a, b, c, d) = k / n, ps[i - 1:i + 3]
                res.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
        return res + [ps[-1]]
    S = 2                                                             # drawn at twice the size
    red = Image.new("L", (N * S, N * S), 0)
    d = ImageDraw.Draw(red)
    c = N * S // 4
    for i, text in enumerate(CELLS):
        ox, oy = (i % 4) * c, (i // 4) * c
        if not text:
            continue
        if text[0] == "-":                                            # white figures out of a packet, each stuck on by itself
            text = text[1:]
            f = ImageFont.truetype(bold(), int(c * 0.66))
            w = [f.getlength(t) for t in text]
            x = ox + (c - sum(w) - 0.05 * c * (len(text) - 1)) / 2
            for t, ww in zip(text, w):
                g = Image.new("L", (c, c), 0)
                ImageDraw.Draw(g).text((c * 0.2, c * 0.1), t, fill=235, font=f)
                g = g.rotate(rng.uniform(-7, 7), resample=Image.BICUBIC, center=(c * 0.4, c * 0.45))
                red.paste(255, (int(x - c * 0.2), int(oy + c * 0.05 + rng.uniform(-0.03, 0.03) * c)), g)
                x += ww + 0.05 * c
            continue
        k = min(0.46, 0.80 / (len(text) * 0.96))
        wide = len(text) * k * 1.02
        x0, slant = 0.5 - wide / 2, rng.uniform(-0.10, 0.06)
        for j, t in enumerate(text):
            fx, fy = x0 + j * k * 1.02 + rng.uniform(-0.015, 0.015), 0.5 - 0.8 * k + slant * (j - (len(text) - 1) / 2) * 0.6 + rng.uniform(-0.02, 0.02)
            for stroke in FIGURES[t]:
                ps = spline([(px + rng.uniform(-0.05, 0.05), py + rng.uniform(-0.05, 0.05)) for px, py in stroke])
                base = c * 0.056 * (k / 0.40) * rng.uniform(0.85, 1.15)
                for m, (px, py) in enumerate(ps):
                    fade = 1.0 - 0.28 * m / len(ps)                   # the brush runs dry
                    rr = base * (0.80 + 0.22 * math.sin(m * 0.06 + j)) * fade
                    X, Y = ox + (fx + px * k * 0.86) * c, oy + (fy + py * k) * c
                    d.ellipse((X - rr, Y - rr * 0.86, X + rr, Y + rr * 0.86), fill=255)
                if rng.random() < 0.55:                               # it ran
                    px, py = ps[rng.randrange(len(ps) // 2, len(ps))]
                    X, Y, L = ox + (fx + px * k * 0.86) * c, oy + (fy + py * k) * c, rng.uniform(0.06, 0.18) * c
                    Y1 = min(Y + L, oy + c * 0.985)
                    d.line((X, Y, X, Y1), fill=235, width=int(c * 0.012))
                    d.ellipse((X - c * 0.010, Y1 - c * 0.012, X + c * 0.010, Y1 + c * 0.010), fill=235)
    red = np.asarray(red.resize((N, N), Image.LANCZOS), np.float32) / 255.0

    def noise(cells, oct_=5, sx=1, sy=1, seed=0):
        """Value noise that tiles over the whole picture."""
        g, out_, amp, tot = np.random.default_rng(seed), np.zeros((N, N), np.float32), 1.0, 0.0
        for o in range(oct_):
            nx, ny = max(1, cells * sx * 2 ** o), max(1, cells * sy * 2 ** o)
            if max(nx, ny) > N:
                break
            a = g.random((ny, nx)).astype(np.float32)
            u, v = np.arange(N) * nx / N, np.arange(N) * ny / N
            iu, iv = u.astype(int), v.astype(int)
            fu, fv = (u - iu), (v - iv)
            fu, fv = fu * fu * (3 - 2 * fu), (fv * fv * (3 - 2 * fv))[:, None]
            a00, a10 = a[np.ix_(iv % ny, iu % nx)], a[np.ix_(iv % ny, (iu + 1) % nx)]
            a01, a11 = a[np.ix_((iv + 1) % ny, iu % nx)], a[np.ix_((iv + 1) % ny, (iu + 1) % nx)]
            out_ += amp * ((a00 * (1 - fu) + a10 * fu) * (1 - fv) + (a01 * (1 - fu) + a11 * fu) * fv)
            tot += amp
            amp *= 0.55
        return out_ / tot
    # brush hairs, and the paint's worn places
    hair = noise(6, 5, 1, 8, 5)
    red *= np.clip(1.25 - 0.9 * np.clip((noise(10, 5, 1, 1, 6) - 0.52) * 6, 0, 1) * (0.4 + hair), 0, 1)
    runs = np.clip((noise(1, 6, 26, 2, 1) - 0.50) * 4.5, 0, 1)
    cloud = np.clip((noise(3, 6, 1, 1, 2) - 0.36) * 2.3, 0, 1)
    specks = np.clip((noise(70, 3, 1, 1, 3) - 0.62) * 7, 0, 1)
    green = np.clip(0.55 * cloud + 0.45 * runs * (0.3 + cloud) + 0.35 * specks * cloud, 0, 1)
    sc = Image.new("L", (N * S, N * S), 0)
    d = ImageDraw.Draw(sc)
    for _ in range(420):
        x, y, L = rng.uniform(0, N * S), rng.uniform(0, N * S), rng.uniform(0.02, 0.22) ** 1.2 * N * S
        a = rng.choice((rng.uniform(70, 110), rng.uniform(-12, 12), rng.uniform(0, 180))) * math.pi / 180
        bend, n, v = rng.uniform(-0.25, 0.25), 8, rng.randrange(70, 220)
        ps = [(x + math.cos(a + bend * i / n) * L * i / n, y + math.sin(a + bend * i / n) * L * i / n) for i in range(n + 1)]
        for ax in (-N * S, 0, N * S):
            for ay in (-N * S, 0, N * S):
                d.line([(px + ax, py + ay) for px, py in ps], fill=v, width=rng.choice((1, 1, 2, 2, 3)))
    blue = np.asarray(sc.resize((N, N), Image.LANCZOS), np.float32) / 255.0
    scuff = np.clip((noise(8, 6, 3, 1, 8) - 0.60) * 6, 0, 1) * np.clip((noise(4, 3, 1, 1, 9) - 0.5) * 5, 0, 1)
    blue = np.clip(blue + 0.55 * scuff, 0, 1)
    # the council's stamp: hot foil, half of it gone
    st = Image.new("L", (N * S, N * S), 0)
    d = ImageDraw.Draw(st)
    W, H = N * S, N * S // 2
    cx, cy, R = W * 0.5, H * 0.34, H * 0.27
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=255, width=int(H * 0.022))
    d.rectangle((cx - R * 0.80, cy + R * 0.10, cx + R * 0.80, cy + R * 0.24), fill=255)      # a bridge over two waves
    for k in (-1, 0, 1):
        d.pieslice((cx + k * R * 0.52 - R * 0.21, cy - R * 0.36, cx + k * R * 0.52 + R * 0.21, cy + R * 0.36), 180, 360, outline=255, width=int(H * 0.018))
    for row in (0.40, 0.58):
        ps = [(cx + R * u * 0.66, cy + R * (row + 0.05 * math.sin(u * 14))) for u in [q / 40 * 2 - 1 for q in range(41)]]
        d.line(ps, fill=255, width=int(H * 0.018))
    f1, f2 = ImageFont.truetype(bold(), int(H * 0.115)), ImageFont.truetype(bold(), int(H * 0.066))
    for t, y, f in (("GRAYBRIDGE CITY COUNCIL", H * 0.735, f1), ("NO HOT ASHES   NO RUBBLE   NO LIQUIDS", H * 0.885, f2)):
        d.text(((W - f.getlength(t)) / 2, y - f.size * 0.5), t, fill=255, font=f)
    al = np.asarray(st.resize((N, N), Image.LANCZOS), np.float32) / 255.0
    al *= np.clip(1.15 - 1.0 * np.clip((noise(12, 5, 1, 1, 11) - 0.50) * 5, 0, 1), 0, 1)
    img = np.stack([red, green, blue, al], -1)
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(out)
    print("[bin marks]", out, "means", [round(float(v), 3) for v in img.reshape(-1, 4).mean(0)])


if __name__ == "__main__":
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    draw(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "export", "city", "T_City_WheelieBin_M.png"))
