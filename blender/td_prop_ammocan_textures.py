"""THE DROP - the paint, the rust and the lettering of the ammunition tin that caches are kept in (ATDLootContainer).

    python3 blender/td_prop_ammocan_textures.py [folder]          (on the Linux side; needs Pillow, numpy and a bold font)

Writes T_TD_AmmoCan_BC, _N (Unreal's green direction) and _ORM, 2048 x 2048, one sheet of 64 x 64 cm: every face of the tin lies on it once, at
its real size, unmirrored (ISLANDS, in cm; td_prop_ammocan.py lays its faces on them with uv()). Olive drab paint, chalky on top, chipped to steel
along the edges and the ribs, rust where the chips are old, earth at the foot and dust on the lid; a yellow stencil on the long sides and, on a
strip of cloth tape, what somebody has used the tin for since.
"""
import math
import os
import random
import subprocess
import sys

PX, CM = 2048, 64.0
# name: left, top, width, height on the sheet, cm (top: the upper edge as one looks at that face)
ISLANDS = {"A": (0.4, 0.4, 30.5, 16.3), "B": (31.6, 0.4, 30.5, 16.3), "top": (0.4, 17.4, 31.1, 16.1), "latch": (32.2, 17.4, 15.5, 16.3), "hinge": (48.2, 17.4, 15.5, 16.3),
           "bottom": (0.4, 34.4, 30.5, 15.5), "lidA": (31.6, 34.4, 31.1, 3.0), "lidB": (31.6, 38.0, 31.1, 3.0), "lidLatch": (31.6, 41.6, 16.1, 3.0), "lidHinge": (47.9, 41.6, 16.1, 3.0),
           "steel": (31.6, 45.4, 15.5, 6.0), "paint": (47.9, 45.4, 15.5, 6.0)}


def uv(name, a, b):
    """The sheet's coordinates (v up) of the point a from the left and b from the lower edge of a face, both 0..1."""
    x, y, w, h = ISLANDS[name]
    return ((x + w * min(max(a, 0.0), 1.0)) / CM, 1.0 - (y + h * (1.0 - min(max(b, 0.0), 1.0))) / CM)


LETTERS = {"S": [[(.86, .26), (.5, .06), (.16, .3), (.5, .72), (.86, 1.1), (.5, 1.52), (.12, 1.28)]], "P": [[(.2, .1), (.18, 1.54)], [(.2, .14), (.72, .12), (.84, .46), (.6, .78), (.2, .8)]],
           "A": [[(.06, 1.52), (.48, .1), (.92, 1.5)], [(.22, 1.0), (.8, .98)]], "R": [[(.2, .1), (.18, 1.54)], [(.2, .14), (.7, .12), (.82, .44), (.58, .76), (.2, .78)], [(.44, .8), (.9, 1.52)]],
           "E": [[(.84, .1), (.2, .12), (.18, 1.5), (.88, 1.46)], [(.2, .78), (.7, .76)]]}


def draw(folder):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    k = PX / CM                                                       # pixels to the centimetre
    rng = random.Random(1944)

    def noise(cells, octs=5, sx=1.0, sy=1.0, seed=0):
        g, out, amp, tot = np.random.default_rng(seed), np.zeros((PX, PX), np.float32), 1.0, 0.0
        for o in range(octs):
            nx, ny = max(1, int(cells * sx * 2 ** o)), max(1, int(cells * sy * 2 ** o))
            if max(nx, ny) > PX:
                break
            a = g.random((ny, nx)).astype(np.float32)
            u, v = np.arange(PX) * nx / PX, np.arange(PX) * ny / PX
            iu, iv = u.astype(int), v.astype(int)
            fu, fv = u - iu, v - iv
            fu, fv = fu * fu * (3 - 2 * fu), (fv * fv * (3 - 2 * fv))[:, None]
            a00, a10 = a[np.ix_(iv % ny, iu % nx)], a[np.ix_(iv % ny, (iu + 1) % nx)]
            a01, a11 = a[np.ix_((iv + 1) % ny, iu % nx)], a[np.ix_((iv + 1) % ny, (iu + 1) % nx)]
            out += amp * ((a00 * (1 - fu) + a10 * fu) * (1 - fv) + (a01 * (1 - fu) + a11 * fu) * fv)
            tot += amp
            amp *= 0.55
        return out / tot
    sat = lambda q: np.clip(q, 0.0, 1.0)                              # noqa: E731
    step = lambda a, b, q: (lambda t: t * t * (3 - 2 * t))(sat((q - a) / (b - a)))        # noqa: E731
    big, mid, fine, grit = noise(5, 5, seed=1), noise(18, 5, seed=2), noise(70, 4, seed=3), noise(260, 3, seed=4)
    runs = noise(1.0, 6, 60, 3, seed=5)
    yy, xx = np.mgrid[0:PX, 0:PX].astype(np.float32) / k              # cm on the sheet
    H = np.zeros((PX, PX), np.float32)                                # height, mm
    edge = np.full((PX, PX), 9.0, np.float32)                         # cm to the nearest edge of the metal
    foot, top, bare, crest = (np.zeros((PX, PX), np.float32) for _ in range(4))
    for name, (x, y, w, h) in ISLANDS.items():
        m = (xx > x - 0.35) & (xx < x + w + 0.35) & (yy > y - 0.35) & (yy < y + h + 0.35)
        a, b = xx - x, yy - y                                         # from the left and from the top
        edge[m] = np.minimum(np.minimum(np.abs(a), np.abs(w - a)), np.minimum(np.abs(b), np.abs(h - b)))[m]
        if name in ("A", "B"):                                        # two pressed ribs, and a frame pressed in between them
            for q in (4.6, 11.4):
                d = np.abs(b - q)
                r = step(0.62, 0.22, d) * step(1.0, 1.7, np.minimum(a, w - a))
                H[m] += (1.7 * r)[m]
                crest[m] = np.maximum(crest, step(0.55, 0.05, np.abs(d - 0.05)) * step(1.2, 1.9, np.minimum(a, w - a)))[m]
        if name == "top":                                             # the raised panel of the lid
            d = np.minimum(np.minimum(a, w - a), np.minimum(b, h - b))
            H[m] += (1.5 * step(1.5, 2.2, d))[m]
            crest[m] = np.maximum(crest, step(0.35, 0.0, np.abs(d - 2.15)))[m]
            top[m] = 1.0
        if name.startswith("lid"):                                    # its rolled lower edge
            H[m] += (0.9 * step(1.9, 2.5, b))[m]
            crest[m] = np.maximum(crest, step(0.35, 0.0, np.abs(b - 2.75)))[m]
        if name in ("A", "B", "latch", "hinge"):
            foot[m] = step(h - 4.2, h, b)[m]
            bare[m] = 0.0
        if name == "bottom":
            foot[m] = 1.0
        if name == "steel":
            bare[m] = 1.0
    # dents: a tin that has been thrown about
    for name, n in (("A", 7), ("B", 7), ("top", 5), ("latch", 3), ("hinge", 3)):
        x, y, w, h = ISLANDS[name]
        for _ in range(n):
            cx, cy, r = x + rng.uniform(1, w - 1), y + rng.uniform(1, h - 1), rng.uniform(0.5, 2.6)
            H -= rng.uniform(0.25, 0.9) * np.exp(-((xx - cx) ** 2 + ((yy - cy) * rng.uniform(0.8, 1.6)) ** 2) / (r * r))
    # scratches, on a picture of their own
    sc = Image.new("L", (PX, PX), 0)
    d = ImageDraw.Draw(sc)
    for name, n in (("A", 46), ("B", 40), ("top", 60), ("latch", 22), ("hinge", 18), ("bottom", 60), ("lidA", 10), ("lidB", 10), ("paint", 8), ("steel", 20)):
        x, y, w, h = [q * k for q in ISLANDS[name]]
        for _ in range(n):
            px, py, ang, L = rng.uniform(x, x + w), rng.uniform(y, y + h), rng.choice((rng.gauss(0, 0.2), rng.uniform(0, math.pi), rng.gauss(0.9, 0.3))), min(w, 9 * k) * rng.uniform(0.05, 1.0) ** 1.8
            v, wd = rng.randrange(60, 255), rng.choice((1, 1, 1, 2, 2, 3))
            pts = [(min(max(px + math.cos(ang + 0.02 * j) * L * j / 6, x), x + w), min(max(py + math.sin(ang + 0.02 * j) * L * j / 6, y), y + h)) for j in range(7)]
            d.line(pts, fill=v, width=wd)
    scratch = np.asarray(sc.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0 * sat(1.5 - 1.6 * np.abs(mid - 0.5) * 2)
    # where the paint has gone: along every edge and rib, and in chips
    chip = step(0.52, 0.60, 0.62 * fine + 0.38 * grit + 0.40 * np.exp(-edge / 0.11) * (0.35 + 1.1 * mid) + 0.13 * np.exp(-edge / 0.6) * (mid * 1.6) + 0.15 * crest * (0.5 + mid) - 0.120)
    chip = np.maximum(chip * sat(1.6 * mid + 0.75 * np.exp(-edge / 0.25) + 0.4 * crest - 0.2), bare)
    metal_ = np.maximum(chip, step(0.35, 0.8, scratch) * 0.85)
    rust = sat(step(0.545, 0.70, 0.6 * mid + 0.4 * fine + 0.10 * foot + 0.03 * np.exp(-edge / 0.5)) * 1.0) * sat(chip * 1.1 + np.asarray(Image.fromarray((chip * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255.0 * 1.3)
    # the paint
    paint = np.stack([0.049 + 0 * big, 0.053 + 0 * big, 0.026 + 0 * big], -1) * (0.74 + 0.52 * (0.55 * big + 0.45 * mid))[..., None]
    chalk = sat(0.35 + 0.65 * top) * sat(big * 1.5 - 0.35)
    paint = paint * (1 - 0.42 * chalk[..., None]) + np.array((0.088, 0.090, 0.068)) * 0.42 * chalk[..., None]
    paint *= (1 - 0.24 * sat((runs - 0.52) * 4))[..., None]

    def bold():
        for q in ("Liberation Sans Narrow:style=Bold", "Liberation Sans:style=Bold", "DejaVu Sans:style=Bold"):
            p = subprocess.run(["fc-match", "-f", "%{file}", q], capture_output=True, text=True).stdout.strip()
            if p:
                return p
        raise SystemExit("no bold font")
    # the stencil: letters with bridges, sprayed a little unevenly
    st = Image.new("L", (PX, PX), 0)
    d = ImageDraw.Draw(st)
    f1, f2 = ImageFont.truetype(bold(), int(2.05 * k)), ImageFont.truetype(bold(), int(1.25 * k))
    for name in ("A", "B"):
        x, y, w, h = ISLANDS[name]
        for t, f, cy in (("200 CARTRIDGES", f1, 7.0), ("7.62 MM  BALL", f1, 9.3), ("LOT 71-018   GROSS 14 LB", f2, 13.4)):
            tw = f.getlength(t)
            d.text(((x + w / 2) * k - tw / 2, (y + cy) * k - f.size * 0.62), t, fill=255, font=f)
            for q in range(int(tw / (0.62 * f.size)) + 1):            # the bridges of the stencil
                bx = (x + w / 2) * k - tw / 2 + (q + 0.42) * 0.62 * f.size
                d.line((bx, (y + cy) * k - f.size * 0.7, bx, (y + cy) * k + f.size * 0.7), fill=0, width=max(2, int(f.size * 0.045)))
    sten = np.asarray(st.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255.0 * sat(1.35 - 1.5 * step(0.50, 0.72, mid)) * (0.75 + 0.4 * fine)
    paint = paint * (1 - 0.80 * sten[..., None]) + np.array((0.29, 0.205, 0.046)) * (0.80 * sten)[..., None]
    # colours together
    steel = np.array((0.235, 0.225, 0.215)) * (0.55 + 0.7 * fine)[..., None]
    rst = np.stack([0.066 + 0.050 * fine, 0.029 + 0.018 * fine, 0.014 + 0.005 * fine], -1) * (0.55 + 0.8 * grit)[..., None]
    c = paint * (1 - metal_[..., None]) + steel * metal_[..., None]
    c = c * (1 - rust[..., None]) + rst * rust[..., None]
    # a strip of cloth tape on the lid, and a word on it
    tape = Image.new("L", (PX, PX), 0)
    ink = Image.new("L", (PX, PX), 0)
    tx, ty, tw, th, tilt = ISLANDS["top"][0] + 8.2, ISLANDS["top"][1] + 10.6, 13.0, 3.6, -0.035
    R = lambda a, b: ((tx + a * math.cos(tilt) - b * math.sin(tilt)) * k, (ty + a * math.sin(tilt) + b * math.cos(tilt)) * k)        # noqa: E731
    jag = [rng.uniform(-0.12, 0.12) for _ in range(20)]
    ImageDraw.Draw(tape).polygon([R(jag[j], th * j / 9) for j in range(10)] + [R(tw + jag[10 + j], th * (1 - j / 9)) for j in range(10)], fill=255)
    d = ImageDraw.Draw(ink)
    for i, ch in enumerate("SPARES"):
        ox, oy, s_ = 1.0 + 1.92 * i + rng.uniform(-0.05, 0.05), 0.55 + rng.uniform(-0.08, 0.08), 1.58
        for stroke in LETTERS[ch]:
            q = [(ox + (u + rng.uniform(-0.03, 0.03)) * s_, oy + (v + rng.uniform(-0.03, 0.03)) * s_) for u, v in stroke]
            for (u0, v0), (u1, v1) in zip(q, q[1:]):
                for j in range(30):
                    X, Y = R(u0 + (u1 - u0) * j / 29, v0 + (v1 - v0) * j / 29)
                    r = 0.115 * k
                    d.ellipse((X - r, Y - r, X + r, Y + r), fill=235)
    tm = np.asarray(tape.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    im = np.asarray(ink.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0 * sat(1.25 - 0.8 * step(0.45, 0.7, fine))
    weave = 0.5 + 0.5 * np.sin(xx * 2 * math.pi / 0.09) * np.sin(yy * 2 * math.pi / 0.09)
    cloth = np.array((0.33, 0.300, 0.23)) * (0.62 + 0.30 * weave + 0.30 * (big - 0.5))[..., None] * (1 - 0.45 * sat(1 - 4.0 * np.abs(np.asarray(tape.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255.0 - 0.0)))[..., None]
    cloth = cloth * (1 - 0.88 * im[..., None]) + 0.018 * im[..., None]
    c = c * (1 - tm[..., None]) + cloth * tm[..., None]
    metal_, rust, H = metal_ * (1 - tm), rust * (1 - tm), H + 0.35 * tm
    # dust on the lid, earth at the foot, grime under the lid's lip
    dust = sat(top * (0.20 + 0.55 * sat(big * 1.7 - 0.5)) + foot * (0.25 + 0.9 * sat(mid * 1.8 - 0.55))) * (0.55 + 0.6 * grit)
    c = c * (1 - 0.72 * dust[..., None]) + np.array((0.104, 0.086, 0.063)) * (0.72 * dust)[..., None]
    lip = np.zeros((PX, PX), np.float32)
    for name in ("A", "B", "latch", "hinge"):
        x, y, w, h = ISLANDS[name]
        m = (xx > x - 0.3) & (xx < x + w + 0.3) & (yy > y - 0.3) & (yy < y + 1.4)
        lip[m] = np.maximum(lip, sat(1 - (yy - y) / 1.3))[m]
    c *= (1 - 0.62 * lip)[..., None]
    rough = 0.60 + 0.14 * chalk + 0.10 * (fine - 0.5)
    rough = rough * (1 - metal_) + (0.46 + 0.25 * fine) * metal_
    rough = rough * (1 - rust) + 0.88 * rust
    rough = rough * (1 - tm) + 0.86 * tm
    rough = sat(rough + 0.26 * dust)
    metal = sat(metal_ * (1 - rust) * (1 - dust * 0.8)) * 0.92
    ao = sat(1 - 0.55 * lip) * sat(0.86 + 0.14 * (1 - crest))
    H += 0.035 * (grit - 0.5) - 0.10 * chip * (1 - bare) + 0.10 * rust * fine - 0.05 * sat(scratch)
    gy, gx = np.gradient(H, 10.0 / k)                                 # mm per mm
    n = np.stack([-gx, -gy, np.ones_like(H)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    srgb = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
    os.makedirs(folder, exist_ok=True)
    for name, a in (("BC", srgb), ("N", n * 0.5 + 0.5), ("ORM", np.stack([ao, rough, metal], -1))):
        Image.fromarray((sat(a) * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(folder, "T_TD_AmmoCan_%s.png" % name))
    print("[ammo can] colour %s, rough %.2f, metal %.2f" % ([round(float(q), 3) for q in c.reshape(-1, 3).mean(0)], rough.mean(), metal.mean()))


if __name__ == "__main__":
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    draw(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "export", "props"))
