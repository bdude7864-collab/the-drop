# ==========================================================================
#  THE DROP  -  loading-screen evidence cards
#
#  Each card is a found document photographed where Eli would look at it:
#  on wet rock, under a head lamp, slightly askew. Paper is generated (tone,
#  fibres, foxing, water stains, folds, torn edges), text is typeset in the
#  document's own hand (typewriter, pencil, ink cursive, newsprint, office
#  memo), then lit and graded so it sits with the key art. The lower-left of
#  every card stays dark: the game writes the place, depth and caption there.
#
#  python3 tools/make_evidence_cards.py [OUT_DIR]   (default: export/ui)
#  Writes T_TD_Loading_Ev_<ID>.png (1920x1080). Fonts: tools/fonts (open licenses).
# ==========================================================================
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "export", "ui")
W, H = 1920, 1080


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def noise(w, h, cell, rng, octaves=4):
    """Smooth value noise in 0..1 (bicubic-upsampled random grids)."""
    acc, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cell / (2 ** o)))
        g = rng.random((h // c + 3, w // c + 3)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((w + 3 * c, h + 3 * c), Image.BICUBIC)
        acc += amp * np.asarray(img, np.float32)[c:c + h, c:c + w] / 255.0
        tot += amp
        amp *= 0.5
    return acc / tot


def paper(w, h, base, rng, age=0.5, fibres=0.04, foxing=0, lines=None, grid=None):
    """Paper as float RGB 0..1: tone drift, fibres, darkened edges, foxing spots, ruling."""
    tone = noise(w, h, 260, rng, 4)
    img = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    img *= (1.0 + (tone[..., None] - 0.5) * 0.16 * (0.5 + age))
    img *= (1.0 + (rng.random((h, w, 1)).astype(np.float32) - 0.5) * fibres)
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)).astype(np.float32)
    rim = np.clip(1.0 - edge / (60 + 80 * age), 0, 1) ** 2 * (0.10 + 0.35 * age) * (0.6 + 0.8 * noise(w, h, 90, rng, 3))
    img *= (1.0 - rim[..., None] * np.array([0.25, 0.45, 0.75], np.float32))
    for _ in range(foxing):
        cx, cy, r = rng.integers(0, w), rng.integers(0, h), rng.uniform(2, 9)
        d = np.hypot(xx - cx, yy - cy)
        img *= (1.0 - np.exp(-(d / r) ** 2)[..., None] * rng.uniform(0.15, 0.4) * np.array([0.3, 0.55, 0.9], np.float32))
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil, "RGBA")
    if lines:
        top, step, col, margin = lines
        y = top
        while y < h - 40:
            dr.line([(0, y), (w, y)], fill=col, width=2)
            y += step
        if margin:
            dr.line([(margin, 0), (margin, h)], fill=(190, 90, 90, 110), width=2)
    if grid:
        step, col = grid
        for x in range(0, w, step):
            dr.line([(x, 0), (x, h)], fill=col, width=1)
        for y in range(0, h, step):
            dr.line([(0, y), (w, y)], fill=col, width=1)
    return pil


def stain(pil, rng, n=2, strength=0.22):
    """Dried water rings and wet blotches."""
    w, h = pil.size
    a = np.asarray(pil, np.float32) / 255.0
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(n):
        cx, cy = rng.uniform(0.1, 0.9) * w, rng.uniform(0.1, 0.9) * h
        rx, ry = rng.uniform(60, 220), rng.uniform(50, 200)
        d = np.hypot((xx - cx) / rx, (yy - cy) / ry)
        wob = noise(w, h, 40, rng, 2) * 0.25
        ring = np.exp(-((d - 1.0 + wob) / 0.035) ** 2) * strength + np.clip(1 - d, 0, 1) * strength * 0.25
        a *= (1.0 - ring[..., None] * np.array([0.25, 0.45, 0.8], np.float32))
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def fold(pil, rng, horizontal=True, at=0.5):
    w, h = pil.size
    a = np.asarray(pil, np.float32) / 255.0
    yy, xx = np.mgrid[0:h, 0:w]
    p = (yy if horizontal else xx) - (h if horizontal else w) * at
    shade = 1.0 - 0.10 * np.exp(-(p / 6.0) ** 2) + 0.05 * np.exp(-((p - 10) / 14.0) ** 2) - 0.03 * np.tanh(p / 40.0)
    a *= shade[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def write(pil, xy, text, fnt, ink, rng, jitter=0.0, rot=0.0, spacing=1.25, width=None, alpha=235):
    """Text block onto paper. Handwriting gets per-line tilt and baseline drift; ink goes on by multiply."""
    w, h = pil.size
    layer = Image.new("L", (w, h), 0)
    x0, y = xy
    lines = []
    for para in text.split("\n"):
        if width is None or not para:
            lines.append(para)
            continue
        cur = ""
        for word in para.split(" "):
            t = (cur + " " + word).strip()
            if fnt.getlength(t) > width and cur:
                lines.append(cur)
                cur = word
            else:
                cur = t
        lines.append(cur)
    lh = int(fnt.size * spacing)
    for ln in lines:
        if ln:
            tile = Image.new("L", (int(fnt.getlength(ln)) + 40, lh + 40), 0)
            ImageDraw.Draw(tile).text((20, 20), ln, font=fnt, fill=alpha)
            a = rot + rng.uniform(-jitter, jitter)
            tile = tile.rotate(a, resample=Image.BICUBIC, expand=False)
            dx = int(rng.uniform(-jitter, jitter) * 6)
            layer.paste(ImageChops.lighter(layer.crop((x0 - 20 + dx, y - 20, x0 - 20 + dx + tile.width, y - 20 + tile.height)), tile),
                        (x0 - 20 + dx, y - 20))
        y += lh
    grain = (noise(w, h, 3, rng, 1) * 0.35 + 0.65)
    m = np.asarray(layer, np.float32) / 255.0 * grain
    a = np.asarray(pil, np.float32) / 255.0
    ink = np.array(ink, np.float32) / 255.0
    a = a * (1 - m[..., None]) + a * ink * m[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), y


def torn_mask(w, h, rng, amp=7):
    m = Image.new("L", (w, h), 0)
    pts = []
    for side in range(4):
        n = 60
        for i in range(n):
            t = i / n
            if side == 0:
                p = (t * w, rng.uniform(0, amp))
            elif side == 1:
                p = (w - rng.uniform(0, amp), t * h)
            elif side == 2:
                p = ((1 - t) * w, h - rng.uniform(0, amp))
            else:
                p = (rng.uniform(0, amp), (1 - t) * h)
            pts.append(p)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.filter(ImageFilter.GaussianBlur(0.6))


# ------------------------------------------------------------------ the documents
def doc_newspaper(rng):
    w, h = 1000, 1300
    p = paper(w, h, (0.80, 0.77, 0.69), rng, age=0.35, fibres=0.07)
    d = ImageDraw.Draw(p)
    d.text((50, 30), "THE GRAYBRIDGE COURIER", font=font("OldStandard-Bold.ttf", 44), fill=(35, 32, 30))
    d.line([(50, 92), (950, 92)], fill=(40, 38, 35), width=3)
    d.text((50, 100), "THURSDAY 14 APRIL        LOCAL        85p", font=font("OldStandard-Regular.ttf", 20), fill=(50, 47, 44))
    d.line([(50, 132), (950, 132)], fill=(40, 38, 35), width=1)
    p, y = write(p, (50, 160), "WORK STARTS AT\nRIVERSIDE YARDS", font("OldStandard-Bold.ttf", 78), (30, 28, 26), rng, spacing=1.02)
    p, y = write(p, (50, y + 10), "Carrick: “A new chapter for Low Bank”", font("OldStandard-Regular.ttf", 34), (40, 37, 34), rng)
    col = font("OldStandard-Regular.ttf", 23)
    left = ("Owen Carrick cut the first turf on Wednesday at the £330 million Riverside Yards development, "
            "two towers of flats and a four-storey underground car park on the old railway yards along Low Bank.\n"
            "Councillors, workmen and a small crowd of residents watched from behind the fence on Weir Street.\n"
            "To keep the deep excavation dry, crews will run a ring of dewatering wells around the site “for the "
            "duration of construction,” a company spokesperson said.")
    right = ("“This ground has carried Graybridge for a hundred and fifty years,” Carrick told the crowd. "
             "“It will carry us for a hundred and fifty more.”\n"
             "Some long-standing residents raised concerns at last month's public meeting about the district's old mine workings. "
             "The company says its surveys found no risk to neighbouring buildings.\n"
             "Construction is expected to take four years.")
    y0 = y + 26
    p, _ = write(p, (50, y0), left, col, (38, 36, 34), rng, spacing=1.32, width=420)
    p, _ = write(p, (520, y0), right, col, (38, 36, 34), rng, spacing=1.32, width=420)
    d = ImageDraw.Draw(p)
    d.line([(495, y0), (495, h - 60)], fill=(80, 76, 70), width=1)
    p = stain(p, rng, 1, 0.16)
    p = fold(p, rng, True, 0.47)
    p.putalpha(torn_mask(w, h, rng, 9))
    return p


def doc_1894(rng):
    w, h = 1050, 1400
    p = paper(w, h, (0.80, 0.72, 0.55), rng, age=1.0, fibres=0.06, foxing=40)
    d = ImageDraw.Draw(p)
    fb = font("OldStandard-Bold.ttf", 34)
    d.text((w // 2 - fb.getlength("GRAYBRIDGE IRON COMPANY") // 2, 60), "GRAYBRIDGE IRON COMPANY", font=fb, fill=(52, 38, 30))
    fs = font("OldStandard-Regular.ttf", 22)
    t = "Office of the Inspector of Mines  ·  Low Bank Works"
    d.text((w // 2 - fs.getlength(t) // 2, 104), t, font=fs, fill=(70, 55, 45))
    d.line([(90, 142), (w - 90, 142)], fill=(90, 70, 55), width=2)
    tw = font("SpecialElite-Regular.ttf", 27)
    body = ("3rd March, 1894.\n\n"
            "REPORT ON THE LOWER WORKINGS, No. 4 LEVEL.\n\n"
            "Sir,\n"
            "In accordance with your instruction I have examined the Lower Workings beneath the village.\n"
            "The drifts on No. 4 Level now approach within thirty feet of a natural cavern of great but unknown "
            "extent, from which a strong draught issues. Water stands in the cavern at a level I could not reach "
            "with the lamp, and it has fallen since the new pumps were set to work.\n"
            "I cannot certify the ground beneath the village as safe for continued working, nor for habitation, "
            "while the pumps are run. I recommend the Level be closed and the village informed.\n\n"
            "I have the honour to be, Sir,\nyour obedient servant,\n\n"
            "J. W. Hollis\nInspector of Mines")
    p, y = write(p, (110, 200), body, tw, (40, 30, 28), rng, jitter=0.15, spacing=1.38, width=830)
    p, _ = write(p, (540, 1020), "Not to be circulated.\n— E. G.", font("HomemadeApple-Regular.ttf", 34), (60, 35, 25), rng,
                 jitter=1.2, rot=4.0, spacing=1.6)
    p = stain(p, rng, 3, 0.26)
    p = fold(p, rng, True, 0.33)
    p = fold(p, rng, True, 0.66)
    p.putalpha(torn_mask(w, h, rng, 4))
    return p


def doc_notebook(rng):
    w, h = 900, 1250
    p = paper(w, h, (0.86, 0.84, 0.62), rng, age=0.45, fibres=0.04, grid=(36, (90, 120, 160, 70)))
    hand = font("ReenieBeanie.ttf", 58)
    graphite = (58, 58, 64)
    p, y = write(p, (70, 60), "STN 14 — lake gauge", hand, graphite, rng, jitter=0.8, rot=-1.0)
    txt = ("Lake down 38 m since\npumping began\n(was 31 m in March)\n\nDW-3 drawing straight\nfrom the cave?\n\n"
           "Roof at Low Bank critical.\n\nCarrick knows.\nReport sent 14/6 — no reply.")
    p, y = write(p, (70, y + 20), txt, hand, graphite, rng, jitter=0.9, rot=-1.5, spacing=1.05)
    d = ImageDraw.Draw(p, "RGBA")
    ox, oy = 470, 905                                   # cross-section sketch: rock, cave, falling lake
    d.line([(ox, oy), (ox + 300, oy - 10)], fill=graphite + (200,), width=3)
    d.arc([ox + 20, oy + 10, ox + 290, oy + 260], 200, 340, fill=graphite + (200,), width=3)
    for k, (yy, lab) in enumerate(((oy + 150, "before"), (oy + 185, "now"))):
        d.line([(ox + 60, yy), (ox + 250, yy)], fill=(40, 70, 140, 200), width=3 if k else 2)
        d.text((ox + 255, yy - 18), lab, font=font("ReenieBeanie.ttf", 34), fill=graphite + (220,))
    d.line([(ox + 150, oy + 150), (ox + 150, oy + 185)], fill=graphite + (200,), width=2)
    d.polygon([(ox + 143, oy + 172), (ox + 157, oy + 172), (ox + 150, oy + 186)], fill=graphite + (200,))
    p, _ = write(p, (120, 1150), "— L.W.", hand, graphite, rng, jitter=0.6, rot=-2)
    p = stain(p, rng, 2, 0.18)
    p.putalpha(torn_mask(w, h, rng, 2))
    return p


def doc_memo(rng):
    w, h = 1000, 1300
    p = paper(w, h, (0.93, 0.92, 0.89), rng, age=0.15, fibres=0.02)
    d = ImageDraw.Draw(p)
    d.text((70, 60), "CARRICK", font=font("Carlito-Bold.ttf", 54), fill=(22, 30, 52))
    d.text((70, 118), "DEVELOPMENT", font=font("Carlito-Regular.ttf", 24), fill=(60, 68, 90))
    d.text((620, 74), "INTERNAL — CONFIDENTIAL", font=font("Carlito-Bold.ttf", 24), fill=(140, 30, 30))
    d.line([(70, 170), (930, 170)], fill=(30, 38, 60), width=2)
    f = font("Carlito-Regular.ttf", 28)
    fb = font("Carlito-Bold.ttf", 28)
    y = 200
    for k, v in (("TO:", "O. Carrick"), ("FROM:", "Legal"), ("RE:", "Ward hydrogeology report (Riverside Yards)")):
        d.text((70, y), k, font=fb, fill=(25, 25, 30))
        d.text((200, y), v, font=f, fill=(25, 25, 30))
        y += 44
    d.line([(70, y + 12), (930, y + 12)], fill=(120, 120, 130), width=1)
    body = ("We recommend that Dr. Ward's report is not entered into the project record and that no copy is sent to the "
            "Council.\n\nDr. Ward's contract is to be terminated under clause 9 (confidentiality). Her site access is "
            "revoked as of today.\n\nDewatering at DW-1 to DW-4 continues at full rate, per schedule.\n\n"
            "\n\n\nDo not forward.")
    p, y2 = write(p, (70, y + 40), body, f, (25, 25, 30), rng, spacing=1.35, width=850)
    d = ImageDraw.Draw(p)
    lh = int(28 * 1.35)
    yr = y + 40 + lh * 8                              # two redacted lines after the dewatering line
    for k, ln in enumerate((842, 548)):
        d.rectangle([68, yr + k * lh + 2, 68 + ln, yr + k * lh + lh - 6], fill=(12, 12, 14))
    stamp = Image.new("L", (520, 140), 0)
    sd = ImageDraw.Draw(stamp)
    sd.rectangle([6, 6, 513, 133], outline=255, width=8)
    sd.text((34, 26), "CONFIDENTIAL", font=font("Carlito-Bold.ttf", 76), fill=255)
    stamp = stamp.rotate(-8, expand=True, resample=Image.BICUBIC)
    sm = np.asarray(stamp, np.float32) / 255.0 * (noise(stamp.width, stamp.height, 6, rng, 2) * 0.7 + 0.3)
    a = np.asarray(p, np.float32) / 255.0
    sx, sy = 420, 980
    reg = a[sy:sy + stamp.height, sx:sx + stamp.width]
    reg[:] = reg * (1 - sm[..., None] * 0.75) + np.array([0.62, 0.10, 0.10]) * sm[..., None] * 0.75
    p = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    p = fold(p, rng, True, 0.33)
    p = fold(p, rng, True, 0.67)
    p.putalpha(Image.new("L", (w, h), 255))
    return p


def doc_diary(rng):
    w, h = 950, 1300
    p = paper(w, h, (0.78, 0.69, 0.52), rng, age=1.0, fibres=0.06, foxing=60, lines=(150, 64, (120, 130, 150, 80), 110))
    hand = font("HomemadeApple-Regular.ttf", 30)
    ink = (45, 32, 28)
    txt = ("12th Nov.\n"
           "Lights again in the deep drift below No. 4. Green, like foxfire, but they move. "
           "Hollis says it is the damp.\n"
           "Brennan went to look & did not come back to the cage.\n"
           "We douse our glims when they come, & keep still, & they pass.")
    p, _ = write(p, (130, 118), txt, hand, ink, rng, jitter=0.7, rot=-0.8, spacing=2.13, width=730)
    d = ImageDraw.Draw(p, "RGBA")
    for _ in range(3):                                   # ink blots
        cx, cy, r = rng.uniform(150, 850), rng.uniform(200, 1100), rng.uniform(4, 10)
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=ink + (190,))
    p = stain(p, rng, 3, 0.28)
    p.putalpha(torn_mask(w, h, rng, 3))
    return p


DOCS = {   # id: (builder, rotation degrees, centre x on the card)
    "Courier": (doc_newspaper, 3.5, 1260),
    "Report1894": (doc_1894, -2.5, 1250),
    "LenaNotes": (doc_notebook, 4.0, 1270),
    "CarrickMemo": (doc_memo, -3.0, 1250),
    "Diary1893": (doc_diary, 2.0, 1260),
}


def background(rng):
    """Wet limestone under the lamp, nearly black at the edges."""
    t = noise(W, H, 300, rng, 6)
    f = noise(W, H, 40, rng, 3)
    base = 0.035 + 0.05 * t + 0.02 * f
    img = np.stack([base * 1.0, base * 0.95, base * 0.88], -1)
    wet = np.clip((noise(W, H, 180, rng, 3) - 0.55) * 6, 0, 1)
    img *= (1 - 0.35 * wet[..., None])
    return img


def card(doc_id, rng):
    build, rot, cx = DOCS[doc_id]
    doc = build(rng)
    scale = 0.86 * H / doc.height
    doc = doc.resize((int(doc.width * scale), int(doc.height * scale)), Image.LANCZOS)
    doc = doc.rotate(rot, resample=Image.BICUBIC, expand=True)
    bg = background(rng)
    canvas = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    x, y = int(cx - doc.width / 2), int(H / 2 - doc.height / 2 + 10)
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", doc.size, (0, 0, 0, 200))
    sh.putalpha(doc.getchannel("A").point(lambda v: int(v * 0.8)))
    shadow.paste(sh, (x + 18, y + 22), sh)
    canvas = Image.alpha_composite(canvas, shadow.filter(ImageFilter.GaussianBlur(14)))
    canvas.alpha_composite(doc, (x, y))
    a = np.asarray(canvas.convert("RGB"), np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W]
    lamp = np.exp(-(((xx - cx - 80) / 820.0) ** 2 + ((yy - H * 0.42) / 620.0) ** 2))      # head lamp pool
    light = 0.12 + 1.05 * lamp
    a = a * light[..., None] * np.array([1.0, 0.97, 0.92], np.float32)
    left = np.clip((xx - 120) / 760.0, 0, 1) ** 1.5                                           # keep the text side dark
    a *= (0.45 + 0.55 * left[..., None])
    a = np.clip(a, 0, 1) ** 1.08
    a += (rng.random((H, W, 1)).astype(np.float32) - 0.5) * 0.018                           # sensor grain
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, doc_id in enumerate(DOCS):
        rng = np.random.default_rng(1894 + i * 7)
        random.seed(1894 + i * 7)
        img = card(doc_id, rng)
        path = os.path.join(OUT, "T_TD_Loading_Ev_%s.png" % doc_id)
        img.save(path, optimize=True)
        print("wrote", path)


if __name__ == "__main__":
    main()
