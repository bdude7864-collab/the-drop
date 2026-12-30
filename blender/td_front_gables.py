"""THE DROP - what time has written on Low Bank's bare gable ends, as one picture.

    python3 blender/td_front_gables.py [out.png]                     (on the Linux side; needs Pillow, numpy and its fonts)

Writes export/fronts/T_Front_Gables.png, 4096 x 2048: two walls of 12.0 x 13.8 m side by side. It is a glaze: white leaves the wall as it is, anything
darker or coloured multiplies it (M_Front_Gable), so the wall's own render, light and shadow stay. td_front_blocks.py lays it on the walls and
imports uv() for that, which needs none of the libraries. Every name on the walls is invented.

  gable 0   the house next door has gone: its roof's tar line, its two storeys of papered rooms, the sooted hearths, the pockets of its floor;
            above it, older than the house, "GREAVES & SON  ROPES"
  gable 1   "BARGEMAN TEA", painted for the river trade
"""
import math
import os
import random
import subprocess
import sys

PX, WIDE, HIGH = 2048, 12.0, 13.8


def uv(i, u0=0.0, u1=WIDE, z0=0.0, z1=HIGH):
    """The part of wall i from u0 to u1 metres along it and z0 to z1 up it: (u0, v0, u1, v1)."""
    a = 0.5 / PX
    return (0.5 * (i + max(a, u0 / WIDE)), max(a, z0 / HIGH), 0.5 * (i + min(1 - a, u1 / WIDE)), min(1 - a, z1 / HIGH))


def draw(out):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    F = np.float32
    sx, sy = PX / WIDE, PX / HIGH

    def font(spec, px):
        fam, _, sty = spec.partition(":")
        path = subprocess.run(["fc-match", "-f", "%{file}", fam + (":style=" + sty if sty else "")], capture_output=True, text=True).stdout
        f = ImageFont.truetype(path, max(8, int(px)))
        try:
            f.set_variation_by_name(sty or "Regular")
        except Exception:  # noqa
            pass
        return f

    def noise(rng, gy, gx, octaves=3):
        a, amp, tot = np.zeros((PX, PX), F), 1.0, 0.0
        for _ in range(octaves):
            g = Image.fromarray((rng.random((int(PX / gy) + 3, int(PX / gx) + 3)) * 255).astype(np.uint8)).resize((PX + int(3 * gx), PX + int(3 * gy)), Image.BICUBIC)
            a += np.asarray(g).astype(F)[int(gy):int(gy) + PX, int(gx):int(gx) + PX] / 255.0 * amp
            tot, amp, gy, gx = tot + amp, amp * 0.5, max(2.0, gy / 2), max(2.0, gx / 2)
        return a / tot

    def ease(v, a, b):
        t = np.clip((v - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    Y, X = np.mgrid[0:PX, 0:PX].astype(F)
    U, Z = X / sx, HIGH - Y / sy                                                       # metres along the wall and up it

    def mask(paint):
        """A mask drawn in metres: paint(d, P) gets a drawing and the function from (u, z) to its pixels."""
        im = Image.new("L", (PX, PX), 0)
        paint(ImageDraw.Draw(im), lambda u, z: (u * sx, (HIGH - z) * sy))
        return np.asarray(im).astype(F) / 255.0

    def words(items):
        """Lettering: (text, font, cap height in m, centre u, base z, widest). Letters keep their shape though the picture's pixels are not square."""
        im = Image.new("L", (PX, PX), 0)
        for text, spec, cap, uc, z, wide in items:
            f = font(spec, 300)
            box = f.getbbox(text)
            t = Image.new("L", (box[2] - box[0] + 8, box[3] - box[1] + 8), 0)
            ImageDraw.Draw(t).text((4 - box[0], 4 - box[1]), text, font=f, fill=255)
            k = cap / (t.height / 1.0)
            w = min(wide, t.width * k)
            t = t.resize((int(w * sx), int(cap * sy)), Image.LANCZOS)
            im.paste(255, (int(uc * sx - t.width / 2), int((HIGH - z) * sy - t.height)), t)
        return np.asarray(im).astype(F) / 255.0

    def lay(c, m, col, k=1.0):
        """Multiplies the glaze by a colour where the mask says so."""
        m = np.clip(m * k, 0, 1)[..., None]
        return c * (1.0 - m + m * np.array(col, F))

    def weather(c, rng, foot=1.0):
        """Rain off the coping, soot in the lee, damp at the foot, and the render's own patches."""
        c = c * (0.86 + 0.16 * noise(rng, 340, 420))[..., None] * (0.92 + 0.10 * noise(rng, 60, 60))[..., None]
        reach = 0.6 + 5.2 * np.clip(noise(rng, 4000, 60, 3)[0] - 0.42, 0, 1) * 1.6 * (0.4 + 1.2 * noise(rng, 4000, 9, 2)[0])
        runs = np.clip(1.0 - (HIGH - Z) / np.maximum(reach, 0.2), 0, 1) ** 0.8 * (0.45 + 0.55 * ease(noise(rng, 700, 9, 2), 0.35, 0.65))
        c = lay(c, runs, (0.50, 0.48, 0.44), 0.62)
        c = lay(c, np.exp(-((HIGH - Z) / 0.35) ** 2), (0.40, 0.38, 0.34), 0.8)
        up = 0.5 + 1.5 * noise(rng, 4000, 160, 3)[0]
        damp = (1.0 - ease(Z, 0.35 * up, up)) * (0.6 + 0.4 * noise(rng, 90, 90))
        c = lay(c, damp, (0.44, 0.46, 0.34), 0.9 * foot)
        for _ in range(5):                                                             # made good in another decade
            u, z, w, h = rng.uniform(0.5, 10), rng.uniform(1.5, 11.5), rng.uniform(0.5, 1.8), rng.uniform(0.4, 1.4)
            e = np.maximum(np.abs(U - u) / w, np.abs(Z - z) / h) + 0.10 * (noise(rng, 70, 70, 2) - 0.5)
            c = lay(c, 1.0 - ease(e, 0.47, 0.50), (1.0, 0.985, 0.95) if rng.random() < 0.4 else (0.84, 0.83, 0.80), 0.8)
            c = lay(c, np.exp(-((e - 0.49) / 0.012) ** 2), (0.62, 0.60, 0.56), 0.5)
        return c

    def brickwork(rng):
        """Bare bricks where the render has come away: 0 joint .. 1 face, each brick its own tone."""
        row = np.floor(Z / 0.075)
        col = np.floor(U / 0.225 + 0.5 * (row % 2))
        r = np.sin(row * 12.9898 + col * 78.233) * 43758.5453
        r = r - np.floor(r)
        fz, fu = (Z / 0.075) % 1.0, (U / 0.225 + 0.5 * (row % 2)) % 1.0
        joint = np.maximum(ease(np.abs(fz - 0.5), 0.40, 0.47), ease(np.abs(fu - 0.5), 0.46, 0.49))[..., None]
        face = np.stack([0.62 + 0.16 * r, 0.36 + 0.12 * r, 0.28 + 0.10 * r], -1)
        return face * (1 - joint) + np.array((0.70, 0.66, 0.60), F) * joint

    def worn(m, rng, keep=0.62, fine=26):
        """Paint after ninety years: thin everywhere, gone where the render flaked, longest under the coping's shelter."""
        n = 0.55 * noise(rng, 260, 200) + 0.45 * noise(rng, fine, fine, 3)
        return m * (0.30 + 0.70 * ease(n, 0.36, 0.60)) * keep

    # ---------------------------------------------------------------- 0: the house that has gone
    rng, rnd = np.random.default_rng(11), random.Random(11)
    c = np.ones((PX, PX, 3), F)
    c = weather(c, rng, 0.6)
    b0, b1, bz = 1.0, 11.0, (9.55, 13.0)                                                # the old sign over its roof
    panel = mask(lambda d, P: d.rectangle(P(b0, bz[1]) + P(b1, bz[0]), fill=255))
    text = words([("GREAVES & SON", "Archivo Black", 0.52, 6.0, 12.22, 7.6), ("ROPES", "Archivo Black", 1.42, 6.0, 10.50, 8.6), ("TWINE  .  TACKLE  .  CHANDLERY", "Archivo Black", 0.34, 6.0, 9.86, 8.6)])
    rule = mask(lambda d, P: [d.rectangle(P(b0 + 0.18, z + 0.05) + P(b1 - 0.18, z), fill=255) for z in (bz[0] + 0.14, bz[1] - 0.19)])
    c = lay(c, worn(panel * (1 - np.maximum(text, rule)), rng, 0.86), (0.30, 0.37, 0.50))
    ul, ur, um, ez, rz = 2.3, 11.9, 7.1, 5.9, 8.9                                      # the neighbour: its walls, its ridge, its eaves
    house = mask(lambda d, P: d.polygon([P(ul, 0), P(ul, ez), P(um, rz), P(ur, ez), P(ur, 0)], fill=255))
    c = c * (1.0 + house[..., None] * (1.10 - 1.0)).clip(0, 1.1)                         # sheltered for a century, so cleaner than the rest
    tar = mask(lambda d, P: d.line([P(ul - 0.25, ez - 0.2), P(um, rz), P(ur + 0.1, ez - 0.1)], fill=255, width=int(0.20 * sx), joint="curve"))
    c = lay(c, worn(tar, rng, 1.0, 18), (0.13, 0.12, 0.12))
    rooms = [((ul + 0.12, 5.72, 3.15, 5.7), (0.72, 0.82, 0.70), 0), ((8.42, ur - 0.12, 3.15, 5.7), (0.90, 0.72, 0.70), 1), ((ul + 0.12, 5.72, 0.55, 2.85), (0.92, 0.85, 0.62), 2), ((8.42, ur - 0.12, 0.55, 2.85), (0.66, 0.76, 0.80), 3)]
    for (a, b, z0, z1), col, kind in rooms:
        m = mask(lambda d, P: d.rectangle(P(a, z1) + P(b, z0), fill=255))
        left = worn(m, rng, 1.0, 40)
        torn = ease(noise(rng, 210, 150) + 0.12 * (noise(rng, 24, 24) - 0.5), 0.40, 0.44)
        c = lay(c, left * torn, col)
        if kind == 0:                                                                  # stripes
            c = lay(c, left * torn * (np.sin(U * 2 * math.pi / 0.20) > 0.55), (0.72, 0.84, 0.72), 0.9)
        elif kind == 1:                                                                # little sprigs
            c = lay(c, left * torn * (((U / 0.24) % 1 - 0.5) ** 2 + ((Z / 0.24 + 0.5 * (np.floor(U / 0.24) % 2)) % 1 - 0.5) ** 2 < 0.030), (0.70, 0.42, 0.44), 0.9)
        elif kind == 2:                                                                # a dado in brown gloss
            c = lay(c, left * (Z < 1.55), (0.58, 0.40, 0.28))
        c = lay(c, m * (np.abs(Z - z1 + 0.32) < 0.022), (0.50, 0.38, 0.30), 0.8)          # the picture rail
    for z in (3.0, 5.85):                                                               # floor and ceiling: the joists' pockets, a line of soot between storeys
        c = lay(c, house * (np.abs(Z - z) < 0.11), (0.52, 0.48, 0.42), 0.75)
        for k in range(24):
            q = ul + 0.35 + 0.40 * k
            if q < ur - 0.2 and not 5.9 < q < 8.3:
                c = lay(c, mask(lambda d, P: d.rectangle(P(q, z + 0.085) + P(q + 0.09, z - 0.09), fill=255)), (0.10, 0.09, 0.08), 0.92)
    breast = mask(lambda d, P: d.rectangle(P(5.80, ez + 1.6) + P(8.34, 0.3), fill=255))
    c = lay(c, breast * ease(noise(rng, 180, 90) + 0.15 * noise(rng, 20, 20), 0.34, 0.60), (0.62, 0.57, 0.50))
    flue = np.exp(-(((U - 7.07 - 0.22 * np.sin(Z * 0.8)) / 0.30) ** 2)) * (Z < rz) * ease(Z, 1.0, 2.2)
    c = lay(c, flue * (0.5 + 0.5 * noise(rng, 120, 30)), (0.20, 0.18, 0.16), 0.85)
    for z in (0.42, 3.15):                                                              # the hearths
        c = lay(c, mask(lambda d, P: d.rectangle(P(6.52, z + 1.05) + P(7.62, z), fill=255)), (0.10, 0.09, 0.08), 0.94)
        c = lay(c, np.exp(-(((U - 7.07) / 0.62) ** 2 + ((Z - z - 1.25) / 0.75) ** 2)), (0.22, 0.20, 0.18), 0.75)
        c = lay(c, mask(lambda d, P: d.rectangle(P(6.18, z + 1.32) + P(7.96, z + 1.17), fill=255)), (0.60, 0.55, 0.48), 0.6)
    steps = [(2.55 + 0.23 * k, 0.62 + 0.19 * k) for k in range(13)]                      # where the stairs climbed the wall
    c = lay(c, mask(lambda d, P: d.line([p for q, z in steps for p in (P(q, z), P(q, z + 0.19))], fill=255, width=10)), (0.40, 0.33, 0.27), 0.9)
    gone = ease(noise(rng, 230, 230) + 0.20 * (noise(rng, 22, 22) - 0.5), 0.685, 0.70)     # the render has come off
    c = c * (1 - gone[..., None]) + brickwork(rng) * (0.9 + 0.1 * noise(rng, 50, 50))[..., None] * gone[..., None]
    a0 = c

    # ---------------------------------------------------------------- 1: tea for the river
    rng = np.random.default_rng(23)
    c = weather(np.ones((PX, PX, 3), F), rng, 1.0)
    b0, b1, bz = 0.75, 9.25, (3.05, 8.45)
    frame = mask(lambda d, P: (d.rectangle(P(b0, bz[1]) + P(b1, bz[0]), fill=255), d.rectangle(P(b0 + 0.16, bz[1] - 0.16) + P(b1 - 0.16, bz[0] + 0.16), fill=0)))
    c = lay(c, worn(frame, rng, 0.8), (0.22, 0.28, 0.42))
    big = words([("BARGEMAN", "Archivo Black", 1.10, 5.0, 6.92, 7.6)])
    tea = words([("TEA", "Archivo Black", 1.95, 3.35, 4.42, 4.4)])
    small = words([("A GOOD STRONG CUP", "Archivo Black", 0.42, 5.0, 3.52, 7.6)])
    s = int(0.075 * sx)
    for m in (big, tea):                                                                # a drop shadow, as signwriters did
        c = lay(c, worn(np.clip(np.roll(m, (s, s), (0, 1)) - m, 0, 1), rng, 0.75), (0.22, 0.28, 0.42))
        c = lay(c, worn(m, rng, 0.92), (0.62, 0.16, 0.12))
    c = lay(c, worn(small, rng, 0.85), (0.22, 0.28, 0.42))

    def cup(d, P):
        d.polygon([P(6.05, 6.05), P(8.35, 6.05), P(7.95, 4.75), P(6.45, 4.75)], fill=255)
        d.ellipse(P(5.85, 4.82) + P(8.55, 4.44), fill=255)
        d.arc(P(7.95, 5.95) + P(8.85, 5.05), -110, 120, fill=255, width=int(0.14 * sx))
    c = lay(c, worn(mask(cup), rng, 0.9), (0.22, 0.28, 0.42))
    steam = sum(np.exp(-((U - q - 0.10 * np.sin(Z * 6.0 + q)) / 0.045) ** 2) * ease(Z, 6.10, 6.2) * (1 - ease(Z, 6.55, 6.78)) for q in (6.7, 7.2, 7.7))
    c = lay(c, worn(steam, rng, 0.8), (0.30, 0.34, 0.44))
    gone = ease(noise(rng, 260, 260) + 0.20 * (noise(rng, 22, 22) - 0.5), 0.715, 0.73)
    c = c * (1 - gone[..., None]) + brickwork(rng) * gone[..., None]
    for k in range(3):                                                                  # rust from the wall ties
        q, z = (2.6, 6.0, 9.6)[k], 9.35
        c = lay(c, np.exp(-((U - q) / 0.05) ** 2) * np.clip(1 - (z - Z) / 1.3, 0, 1) * (Z < z) * noise(rng, 90, 9), (0.55, 0.30, 0.18), 1.4)

    sheet = np.concatenate([a0, c], 1)
    sheet = np.where(sheet <= 0.0031308, sheet * 12.92, 1.055 * np.clip(sheet, 1e-6, 1) ** (1 / 2.4) - 0.055)      # the numbers above are light, the picture is sRGB
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(out, compress_level=6)
    print("gables", out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    draw(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "export", "fronts", "T_Front_Gables.png"))
