"""THE DROP - drawing helpers for the shop's printed matter (Linux side: Pillow, numpy, OpenCV and fontconfig's fonts).

Everything is drawn at twice its size and brought down at the end. pile() heaps up little shaded bodies: that is how the beans, the peas, the flakes
and the sweets on the labels get their pictures without a photograph.
"""
import math
import random
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

F = np.float32
W, K, CREAM = (246, 245, 240), (24, 24, 27), (240, 228, 198)
_FONTS = {}


def font(spec, px):
    """Family:Style through fontconfig, at a height in pixels."""
    px = max(6, int(px))
    if (spec, px) not in _FONTS:
        fam, _, sty = spec.partition(":")
        path = subprocess.run(["fc-match", "-f", "%{file}", fam + (":style=" + sty if sty else "")], capture_output=True, text=True).stdout
        f = ImageFont.truetype(path, px)
        try:
            f.set_variation_by_name(sty or "Regular")
        except Exception:  # noqa: not a variable font
            pass
        _FONTS[(spec, px)] = f
    return _FONTS[(spec, px)]


def wide(t, f):
    b = f.getbbox(t)
    return b[2] - b[0]


def fit(t, spec, px, w):
    """The font at px, or as much smaller as the width asks for."""
    f = font(spec, px)
    k = wide(t, f)
    if k > w:
        f = font(spec, px * w / k * 0.985)
    return f


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def grad(w, h, a, b, ang=0.0, power=1.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    t = np.clip((yy / h) * math.cos(ang) + (xx / w) * math.sin(ang), 0, 1)[..., None] ** power
    return Image.fromarray((np.array(a, F) * (1 - t) + np.array(b, F) * t).astype(np.uint8))


def noise(h, w, cell, seed, octaves=4):
    """Soft noise, mean 0, about -1 to 1."""
    rng = np.random.default_rng(seed)
    out, amp = np.zeros((h, w), F), 1.0
    for o in range(octaves):
        c = max(1.0, cell / 2 ** o)
        g = rng.standard_normal((int(h / c) + 3, int(w / c) + 3)).astype(F)
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        amp *= 0.55
    return out / 1.6


def pile(w, h, n, r, shape, cols, seed=1, gloss=0.35, tilt=0.6, floor=(40, 20, 8), jitter=0.12, light=(-0.45, -0.6, 0.66), bump=0.0, spread=None, ambient=0.40, cut=False):
    """A heap of ellipsoids from above. shape: their three radii in units of r; tilt: how far they lie askew; spread(rng) gives places of one's own."""
    rng = np.random.default_rng(seed)
    z, nx, ny, nz = np.full((h, w), -9.0 * r, F), np.zeros((h, w), F), np.zeros((h, w), F), np.ones((h, w), F)
    rgb = np.zeros((h, w, 3), F) + np.array(floor, F)
    there = np.zeros((h, w), bool)
    L = np.array(light, F)
    L /= np.linalg.norm(L)
    cols = np.array(cols, F)
    for i in range(n):
        cx, cy = (rng.uniform(-0.04, 1.04) * w, rng.uniform(-0.04, 1.04) * h) if spread is None else spread(rng)
        k = r * rng.uniform(1 - jitter, 1 + jitter)
        rad = np.array(shape, F) * k
        a, b, c = rng.uniform(0, 6.283), rng.normal(0, tilt), rng.normal(0, tilt)
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        Ry = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
        R = Rz @ Rx @ Ry
        M = R @ np.diag(1.0 / rad ** 2) @ R.T
        m = int(max(rad)) + 2
        x0, x1, y0, y1 = max(0, int(cx) - m), min(w, int(cx) + m), max(0, int(cy) - m), min(h, int(cy) + m)
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(F)
        dx, dy = xx - cx, yy - cy
        A, B, C = M[2, 2], 2 * (M[0, 2] * dx + M[1, 2] * dy), M[0, 0] * dx * dx + 2 * M[0, 1] * dx * dy + M[1, 1] * dy * dy - 1
        D = B * B - 4 * A * C
        hit = D > 0
        dz = (-B + np.sqrt(np.maximum(D, 0))) / (2 * A)
        zz = dz + rng.uniform(0, 1.6) * r
        hit &= zz > z[y0:y1, x0:x1]
        gx, gy, gz = M[0, 0] * dx + M[0, 1] * dy + M[0, 2] * dz, M[0, 1] * dx + M[1, 1] * dy + M[1, 2] * dz, M[0, 2] * dx + M[1, 2] * dy + M[2, 2] * dz
        q = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
        for buf, v in ((z, zz), (nx, gx / q), (ny, gy / q), (nz, gz / q)):
            buf[y0:y1, x0:x1][hit] = v[hit]
        t = rng.uniform(0, max(0.0, len(cols) - 1.001))
        col = cols[int(t)] * (1 - t % 1) + cols[int(t) + 1] * (t % 1) if len(cols) > 1 else cols[0]
        rgb[y0:y1, x0:x1][hit] = col * rng.uniform(0.92, 1.06)
        there[y0:y1, x0:x1] |= hit
    if bump:
        g = noise(h, w, r * 0.5, seed + 9, 3)
        nx, ny = nx + bump * cv2.Sobel(g, cv2.CV_32F, 1, 0) * 2, ny + bump * cv2.Sobel(g, cv2.CV_32F, 0, 1) * 2
        q = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / q, ny / q, nz / q
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    ao = np.clip(1.0 - (cv2.GaussianBlur(np.maximum(z, -1.5 * r) if cut else z, (0, 0), r * 0.7) - z) / (r * 1.7), 0.22, 1.0)
    hx, hy, hz = L[0], L[1], L[2] + 1.0
    q = math.sqrt(hx * hx + hy * hy + hz * hz)
    spec = np.clip((nx * hx + ny * hy + nz * hz) / q, 0, 1) ** 48
    dark = np.clip((ambient + (1.12 - ambient) * lam) * ao, 0.02, 1.2)[..., None]
    out = rgb * dark ** np.array((0.80, 1.0, 1.25), F) + 255.0 * gloss * spec[..., None]           # shadows on food are warm
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if not cut:
        return im
    return im, Image.fromarray((there * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))


def mask(size, draw, blur=0):
    m = Image.new("L", size, 0)
    draw(ImageDraw.Draw(m))
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m


def lay(im, other, at, m=None):
    im.paste(other, (int(at[0]), int(at[1])), m)


def shadow(im, m, at, blur, dark=0.5):
    """A soft shadow of a mask on the picture."""
    s = Image.new("L", im.size, 0)
    s.paste(m, (int(at[0]), int(at[1])))
    s = s.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * dark))
    im.paste((0, 0, 0), (0, 0), s)


def words(im, xy, t, spec, px, fill, w=None, anchor="mm", stroke=0, edge=None, shade=None):
    """A line of type, made to fit the width w, with an outline and a hard shadow if asked for."""
    f = fit(t, spec, px, w) if w else font(spec, px)
    d = ImageDraw.Draw(im)
    if shade:
        d.text((xy[0] + shade[0], xy[1] + shade[1]), t, font=f, fill=shade[2], anchor=anchor, stroke_width=stroke, stroke_fill=shade[2])
    d.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=edge)
    return f


def para(im, box, rows, spec, px, fill, lead=1.25):
    """Small print: rows broken to the width of the box."""
    d, f = ImageDraw.Draw(im), font(spec, px)
    x, y, w, h = box
    for row in rows:
        cur = ""
        for q in row.split() + [None]:
            if q is None or wide((cur + " " + q).strip(), f) > w:
                if y + px > box[1] + h:
                    return y
                d.text((x, y), cur, font=f, fill=fill)
                y += px * lead
                cur = q or ""
            else:
                cur = (cur + " " + q).strip()
    return y


def barcode(im, x, y, w, h, seed=1):
    rng = random.Random(seed)
    d = ImageDraw.Draw(im)
    d.rectangle((x, y, x + w, y + h), fill=(250, 250, 248))
    q, end, u = x + w * 0.08, x + w * 0.92, max(1.0, w / 105.0)
    while q < end:
        a = rng.choice((1, 1, 2, 3)) * u
        d.rectangle((q, y + h * 0.08, q + a - 0.5, y + h * 0.80), fill=K)
        q += a + rng.choice((1, 1, 2, 2, 3)) * u
    t = "5 0%05d 0%05d" % (rng.randrange(99999), rng.randrange(99999))
    d.text((x + w / 2, y + h * 0.985), t, font=fit(t, "Liberation Sans", h * 0.17, w * 0.9), fill=K, anchor="ms")


def facts(im, x, y, w, h, ink=K, paper=None):
    """The table of what 100 g contain."""
    d = ImageDraw.Draw(im)
    if paper:
        d.rectangle((x, y, x + w, y + h), fill=paper)
    rows = (("Nutrition", "per 100 g"), ("Energy", "344 kJ"), ("Fat", "0.4 g"), ("of which saturates", "0.1 g"), ("Carbohydrate", "13.0 g"), ("of which sugars", "4.7 g"), ("Fibre", "3.8 g"), ("Protein", "4.6 g"), ("Salt", "0.6 g"))
    s = h / (len(rows) + 0.4)
    k = min(1.0, w / (s * 0.72 * 13.5))
    f, b = font("Liberation Sans", s * 0.72 * k), font("Liberation Sans:Bold", s * 0.74 * k)
    for i, (p, q) in enumerate(rows):
        yy = y + s * (i + 0.65)
        d.text((x + w * 0.03, yy), p, font=b if i == 0 else f, fill=ink, anchor="lm")
        d.text((x + w * 0.97, yy), q, font=b if i == 0 else f, fill=ink, anchor="rm")
        d.line((x, y + s * (i + 1.15), x + w, y + s * (i + 1.15)), fill=ink, width=max(1, int(s * 0.05)))
    d.rectangle((x, y, x + w, y + h), outline=ink, width=max(1, int(s * 0.07)))


def flash(im, cx, cy, r, t, sub="", fill=(250, 214, 30), ink=(150, 14, 22), points=0):
    """A price flash: a disc or a star."""
    d = ImageDraw.Draw(im)
    if points:
        d.polygon([(cx + (r if i % 2 else r * 0.84) * math.cos(math.pi * i / points), cy + (r if i % 2 else r * 0.84) * math.sin(math.pi * i / points)) for i in range(points * 2)], fill=fill)
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    words(im, (cx, cy + (r * 0.08 if sub else 0)), t, "Fira Sans:ExtraBold", r * 0.78, ink, r * 1.6)
    if sub:
        words(im, (cx, cy - r * 0.48), sub, "Fira Sans:Bold", r * 0.26, ink, r * 1.3)


def bowl(im, cx, cy, rx, ry, inside, china=(244, 243, 238), rim=0.10, deep=0.9):
    """A bowl from a little above, filled with a picture."""
    s = im.size
    d = ImageDraw.Draw(im)
    shadow(im, mask(s, lambda q: q.ellipse((cx - rx * 1.02, cy + ry * (deep * 0.9), cx + rx * 1.10, cy + ry * (deep + 1.05)), fill=255)), (0, 0), rx * 0.06, 0.55)
    body = mask(s, lambda q: (q.pieslice((cx - rx, cy - ry * (1.0 + deep * 1.2), cx + rx, cy + ry * (1.0 + deep * 1.2)), 0, 180, fill=255)))
    g = grad(s[0], s[1], mix(china, W, 0.6), mix(china, K, 0.42), 1.25)
    im.paste(g, (0, 0), body)
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=mix(china, W, 0.4))
    k = 1.0 - rim
    d.ellipse((cx - rx * (k + 0.02), cy - ry * (k + 0.02) + ry * 0.03, cx + rx * (k + 0.02), cy + ry * (k + 0.02) + ry * 0.03), fill=mix(china, K, 0.28))
    w, h = int(rx * k * 2), int(ry * k * 2)
    pic = inside.resize((w, h), Image.LANCZOS)
    im.paste(pic, (int(cx - w / 2), int(cy - h / 2 + ry * 0.06)), mask((w, h), lambda q: q.ellipse((0, 0, w - 1, h - 1), fill=255), 1))


def aged(im, seed, scuff=0.35, fade=0.10, warm=(250, 238, 206)):
    """Handled print: rubbed pale along random lines, a little faded and yellowed. Returns RGBA, the alpha is how dull each spot is."""
    a = np.asarray(im.convert("RGB")).astype(F)
    h, w = a.shape[:2]
    n1, n2 = noise(h, w, min(h, w) / 3.0, seed), noise(h, w, 14, seed + 1, 3)
    a = a * (1 - fade) + np.array(warm, F) * fade
    a *= (1.0 + 0.035 * n1 + 0.018 * n2)[..., None]
    rub = np.clip(n2 * 0.6 + n1 * 0.7 - 1.05, 0, 1) * scuff
    m = Image.new("L", (w, h), 0)
    d, rng = ImageDraw.Draw(m), random.Random(seed)
    for _ in range(int(7 * scuff / 0.35)):                                  # creases
        x, y, t, q = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.28), rng.uniform(0.05, 0.30) * min(w, h)
        d.line([(x + q * s * math.cos(t) + rng.uniform(-2, 2), y + q * s * math.sin(t) + rng.uniform(-2, 2)) for s in (0, 0.3, 0.7, 1.0)], fill=rng.randrange(60, 190), width=rng.choice((1, 1, 2)))
    line = np.asarray(m.filter(ImageFilter.GaussianBlur(0.6))).astype(F) / 255.0 * scuff * 1.4
    t = np.clip(rub + line * (n2 > -0.5), 0, 0.8)[..., None]
    a = a * (1 - t) + np.array((232, 228, 216), F) * t
    rough = np.clip(0.5 + 0.10 * n1 + 0.06 * n2 + 0.5 * t[..., 0], 0.05, 0.95)
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), rough * 255]).astype(np.uint8), "RGBA")
