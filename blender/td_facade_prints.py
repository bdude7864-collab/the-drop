"""THE DROP - what is printed, written and stained on Halloran Court (textures for td_facade_kit.py):
  T_Facade_Print.png    2048: the entry panel (flats 0D to 5F: the other half of the block has A to C), the council's notice board,
                        NO BALL GAMES, FIRE DOOR KEEP SHUT, the gas meters' label
  T_Facade_Gauge.png    2048 x 512, with alpha: the tell-tale's grid (left) and cross (right), 14 px to a millimetre
  T_Facade_Pencil.png   1024, with alpha: Ana's readings beside it, a year of them, day/month and millimetres
  T_Facade_Stain.png    2048: stain masks in 2 x 2 cells (sill run, drip, soot, rust), four variants of each in R, G, B and A
Plain Python with numpy, Pillow and the Liberation fonts (it was run in the Linux container, not on the PC):
  python3 blender/td_facade_prints.py [output folder]
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.environ.get("TD_FONTS", os.path.join(ROOT, "tools", "fonts", ""))
S = "/usr/share/fonts/truetype/liberation/"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "export", "facade")
rng = random.Random(1968)
nr = np.random.default_rng(1968)
def font(n, s):
    return ImageFont.truetype((S if n.startswith("Lib") else F) + n + ".ttf", s)
BOLD, REG, PEN, APPLE, TYPE = "LiberationSans-Bold", "LiberationSans-Regular", "ReenieBeanie", "HomemadeApple-Regular", "SpecialElite-Regular"
def noise(w, h, lo, hi, slope=1.0, ax=1.0, az=1.0):
    fx, fy = np.fft.rfftfreq(w)[None, :] * ax, np.fft.fftfreq(h)[:, None] * az
    f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1
    g = f ** -slope * np.exp(-(f * lo) ** 2) * (1 - np.exp(-(f * hi) ** 2)); g[0, 0] = 0
    a = np.fft.irfft2(np.fft.rfft2(nr.standard_normal((h, w))) * g, s=(h, w))
    return (a - a.mean()) / a.std()
def st(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)
def text(d, xy, t, f, fill, anchor="mm", wob=0):
    d.text((xy[0] + rng.uniform(-wob, wob), xy[1] + rng.uniform(-wob, wob)), t, font=f, fill=fill, anchor=anchor)
def aged(im, dirt=0.12, fade=0.10, spots=0.4):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    h, w = a.shape[:2]
    a = a + (np.array([0.80, 0.78, 0.72]) - a) * fade
    n = st(noise(w, h, 3, 200), 0.0, 2.4)[..., None]; r = st(noise(w, h, 2, 40, az=9.0), 0.8, 2.6)[..., None]
    a = a * (1 - dirt * n) * (1 - dirt * 1.3 * r) * (1 + 0.02 * noise(w, h, 1, 3)[..., None])
    p = st(noise(w, h, 2, 14), 3.0, 3.6)[..., None] * spots
    a = a * (1 - p) + np.array([0.30, 0.20, 0.12]) * p
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

# ---------------------------------------------------------------- the entry panel, 230 x 400 mm at 2.56 px a mm
P = Image.new("RGB", (589, 1024), (150, 152, 152))
a = np.asarray(P).astype(np.float32) * (1 + 0.05 * noise(589, 1024, 0.6, 5, 0.4, ax=24.0)[..., None])
P = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(P)
text(d, (294, 46), "HALLORAN COURT", font(BOLD, 40), (34, 36, 38)); text(d, (294, 86), "FLATS  0D - 5F", font(REG, 27), (44, 46, 48))
for i in range(9):                                              # the speaker's slots
    y = 122 + i * 11
    d.rounded_rectangle([196, y, 392, y + 5], 2, fill=(16, 17, 18)); d.line([(198, y + 6), (390, y + 6)], fill=(196, 198, 198))
NAMES = {"5D": ("Mrs Dunne", APPLE, 20), "5E": ("T. ACHEBE", PEN, 40), "5F": ("", 0, 0), "4D": ("Pryce", PEN, 42), "4E": ("Ferreira / Cole", PEN, 34), "4F": ("HUSSAIN", TYPE, 24),
         "3D": ("J + M Tully", APPLE, 18), "3E": ("Okonjo", PEN, 42), "3F": ("WHITLOCK", PEN, 38), "2D": ("D. Marsh", TYPE, 23), "2E": ("Sadiq", PEN, 44), "2F": ("Novak", APPLE, 22),
         "1D": ("Bell", PEN, 46), "1E": ("The Rowes", APPLE, 19), "1F": ("", 0, 0), "0D": ("CARETAKER", TYPE, 22), "0E": ("P Garrity", PEN, 40), "0F": ("Lindsay x2", PEN, 38)}
BUTTONS = []
for r in range(6):
    for c in range(3):
        fl = "%d%s" % (5 - r, "DEF"[c]); x0, y0 = 26 + c * 184, 244 + r * 112
        BUTTONS.append((x0 + 84, y0 + 76))
        d.rounded_rectangle([x0, y0, x0 + 168, y0 + 44], 4, fill=(58, 60, 62))
        t = rng.choice(((226, 222, 206), (214, 206, 180), (232, 231, 224), (205, 196, 166)))
        d.rectangle([x0 + 4, y0 + 4, x0 + 164, y0 + 40], fill=t)
        text(d, (x0 + 22, y0 + 23), fl, font(BOLD, 21), (30, 32, 36))
        n, fo, sz = NAMES[fl]
        if n:
            ink = rng.choice(((28, 34, 92), (24, 24, 28), (30, 40, 104), (70, 30, 30)))
            f = font(fo, sz)
            while f.getlength(n) > 112: sz -= 1; f = font(fo, sz)
            q = Image.new("L", (126, 40), 0); ImageDraw.Draw(q).text((63, 21), n, font=f, fill=235, anchor="mm")
            q = q.rotate(rng.uniform(-2.5, 2.5), Image.BICUBIC); P.paste(Image.new("RGB", q.size, ink), (x0 + 40, y0 + 3), q)
        elif fl == "1F":
            d.polygon([(x0 + 60, y0 + 8), (x0 + 150, y0 + 5), (x0 + 152, y0 + 36), (x0 + 58, y0 + 38)], fill=(188, 180, 158))
text(d, (120, 960), "TRADES", font(BOLD, 25), (34, 36, 38)); d.ellipse([196, 938, 240, 982], outline=(60, 62, 64), width=4)
text(d, (430, 950), "PRESS AND SPEAK", font(REG, 20), (44, 46, 48)); text(d, (430, 976), "24 HOURS", font(REG, 17), (60, 62, 64))
P = aged(P, 0.16, 0.0, 0.15)
# ---------------------------------------------------------------- the council's notice board, 800 x 1050 mm at 1.2 px a mm
B = Image.new("RGB", (960, 1260), (72, 92, 78))
a = np.asarray(B).astype(np.float32) * (1 + 0.06 * noise(960, 1260, 0.8, 4, 0.2)[..., None] + 0.05 * noise(960, 1260, 20, 300)[..., None])
B = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(B)
d.rectangle([0, 0, 960, 128], fill=(28, 58, 92)); text(d, (36, 50), "Graybridge City Council", font(BOLD, 54), (236, 236, 228), "lm"); text(d, (36, 100), "Housing", font(REG, 38), (214, 220, 224), "lm")
def paper(w, h, at, tint, draw, turn=None, pins=2):
    q = Image.new("RGB", (w, h), tint); draw(ImageDraw.Draw(q), w, h); q = aged(q, 0.10, 0.06, 0.2)
    m = Image.new("L", (w, h), 255); t = rng.uniform(-2.5, 2.5) if turn is None else turn
    q, m = q.rotate(t, Image.BICUBIC, True), m.rotate(t, Image.BICUBIC, True)
    sh = Image.new("L", B.size, 0); sh.paste(m.point(lambda v: v // 3), (at[0] + 6, at[1] + 8)); B.paste(Image.new("RGB", B.size, (20, 26, 22)), (0, 0), sh.filter(ImageFilter.GaussianBlur(5)))
    B.paste(q, at, m); dd = ImageDraw.Draw(B)
    for k in range(pins):
        x, y = at[0] + int(w * (0.5 if pins == 1 else 0.12 + 0.76 * k)), at[1] + 18
        dd.ellipse([x - 8, y - 8, x + 8, y + 8], fill=rng.choice(((186, 40, 36), (226, 190, 40), (40, 80, 160), (190, 190, 190)))); dd.ellipse([x - 4, y - 5, x, y - 1], fill=(240, 240, 240))
def lines(d, x, y, w, n, dy=17, c=(120, 122, 126), h=5):
    for i in range(n): d.rectangle([x, y + i * dy, x + w * (rng.uniform(0.72, 1.0) if i < n - 1 else 0.4), y + i * dy + h], fill=c)
def survey(d, w, h):
    d.rectangle([0, 0, w, 74], fill=(178, 40, 34)); text(d, (w / 2, 38), "STRUCTURAL SURVEY", font(BOLD, 36), (246, 244, 236))
    for i, t in enumerate(("Our engineers will visit every", "flat between 14/11 and 18/11.", "Please let them see all", "outside walls.")): text(d, (24, 112 + i * 40), t, font(REG, 28), (30, 32, 36), "lm")
    lines(d, 24, 280, w - 48, 4); text(d, (24, h - 46), "Repairs: 01632 960 142", font(BOLD, 27), (30, 32, 36), "lm")
def bins(d, w, h):
    text(d, (w / 2, 40), "BIN DAY", font(BOLD, 48), (24, 80, 50)); text(d, (w / 2, 92), "is TUESDAY", font(BOLD, 34), (30, 32, 36)); lines(d, 24, 130, w - 48, 5)
def meet(d, w, h):
    for i, (t, s) in enumerate((("RESIDENTS' MEETING", 46), ("Thursday 12/12, 7.30 pm", 42), ("in the laundry room", 40), ("", 1), ("Bring your photos of the", 40), ("cracks. ALL of them.", 46))): text(d, (w / 2, 44 + i * 47), t, font(PEN, s), (26, 34, 96), wob=2)
    text(d, (w - 110, h - 34), "Ana, 2A", font(APPLE, 27), (26, 34, 96))
def cat(d, w, h):
    text(d, (w / 2, 34), "LOST", font(BOLD, 46), (30, 30, 30)); d.rectangle([40, 66, w - 40, 206], fill=(96, 92, 86)); d.ellipse([w / 2 - 46, 96, w / 2 + 40, 196], fill=(40, 38, 38)); d.polygon([(w / 2 - 40, 116), (w / 2 - 34, 80), (w / 2 - 8, 104)], fill=(40, 38, 38)); d.polygon([(w / 2 + 34, 116), (w / 2 + 30, 80), (w / 2 + 4, 104)], fill=(40, 38, 38))
    text(d, (w / 2, 236), "\"Biscuit\", flat 4E", font(PEN, 36), (30, 30, 40)); lines(d, 40, 262, w - 80, 2)
def rent(d, w, h):
    text(d, (22, 34), "Paying your rent", font(BOLD, 30), (28, 58, 92), "lm"); lines(d, 22, 64, w - 44, 11, 18)
def fire(d, w, h):
    d.rectangle([0, 0, w, h], outline=(28, 70, 140), width=8); text(d, (w / 2, 44), "FIRE ACTION", font(BOLD, 29), (28, 70, 140)); lines(d, 30, 84, w - 60, 8, 22, (70, 90, 120), 6)
paper(420, 470, (40, 170), (238, 236, 226), survey, 1.2); paper(330, 250, (580, 176), (222, 232, 204), bins, -2.2); paper(430, 340, (500, 470), (244, 238, 190), meet, 2.6)
paper(300, 330, (70, 690), (232, 230, 222), cat, -3.2, 1); paper(300, 290, (420, 860), (236, 236, 238), rent, 1.0); paper(230, 300, (712, 850), (240, 240, 236), fire, 0.4)
d = ImageDraw.Draw(B)
for _ in range(16):                                             # staples and corners of what was torn off
    x, y = rng.randint(30, 920), rng.randint(150, 1230); d.line([(x, y), (x + 14, y + rng.randint(-3, 3))], fill=(176, 178, 178), width=3)
d.polygon([(300, 1180), (372, 1176), (356, 1202), (330, 1196), (304, 1210)], fill=(222, 218, 206))
B = B.resize((780, 1024), Image.LANCZOS)
# ---------------------------------------------------------------- signs
G = Image.new("RGB", (600, 400), (232, 231, 224)); d = ImageDraw.Draw(G)
d.rounded_rectangle([12, 12, 588, 388], 22, outline=(24, 26, 28), width=7)
for i, t in enumerate(("NO", "BALL GAMES")): text(d, (300, 104 + i * 104), t, font(BOLD, 74), (24, 26, 28))
text(d, (300, 318), "Graybridge City Council", font(REG, 34), (24, 26, 28))
G = aged(G, 0.20, 0.16, 0.8)
D = Image.new("RGB", (220, 220), (22, 82, 160)); d = ImageDraw.Draw(D); d.ellipse([6, 6, 214, 214], outline=(236, 238, 240), width=5)
for i, (t, s) in enumerate((("FIRE DOOR", 33), ("KEEP", 40), ("SHUT", 40))): text(d, (110, 70 + i * 44), t, font(BOLD, s), (238, 240, 242))
D = aged(D, 0.12, 0.08, 0.2)
M = Image.new("RGB", (300, 160), (226, 188, 40)); d = ImageDraw.Draw(M); d.rectangle([5, 5, 294, 154], outline=(24, 24, 24), width=5)
text(d, (150, 56), "GAS METERS", font(BOLD, 41), (24, 24, 24)); text(d, (150, 108), "KEEP CLEAR", font(BOLD, 33), (24, 24, 24)); M = aged(M, 0.2, 0.12, 0.5)
A = Image.new("RGB", (2048, 2048), (128, 128, 128))
A.paste(P, (0, 0)); A.paste(B, (600, 0)); A.paste(G, (1400, 0)); A.paste(D, (1400, 420)); A.paste(M, (1640, 420))
A.save(OUT + "/T_Facade_Print.png")
# ---------------------------------------------------------------- the tell-tale: left half the grid, right half the cross; 100 x 50 mm each at 10 px a mm
T = Image.new("RGBA", (2048, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(T); K = (18, 20, 24, 255); R = (196, 24, 24, 255)
cx, cy = 512, 236
for i in range(-25, 26):
    x = cx + i * 14; long = i % 5 == 0
    d.line([(x, cy - 140), (x, cy + 140)], fill=K if long else (18, 20, 24, 150), width=4 if i == 0 else 3 if long else 1)
for i in range(-10, 11):
    y = cy + i * 14; long = i % 5 == 0
    d.line([(cx - 350, y), (cx + 350, y)], fill=K if long else (18, 20, 24, 150), width=4 if i == 0 else 3 if long else 1)
for i in range(-20, 21, 5): d.text((cx + i * 14, cy + 160), "%d" % abs(i), font=font(BOLD, 24), fill=K, anchor="mm")
for i in (-10, -5, 5, 10): d.text((cx - 374, cy + i * 14), "%d" % abs(i), font=font(BOLD, 24), fill=K, anchor="mm")
d.text((cx, cy + 212), "GAUGE 7          mm", font=font(BOLD, 28), fill=K, anchor="mm")
x = 1024 + 512; d.line([(x - 390, cy), (x + 390, cy)], fill=R, width=4); d.line([(x, cy - 160), (x, cy + 160)], fill=R, width=4); d.ellipse([x - 16, cy - 16, x + 16, cy + 16], outline=R, width=3)
T.save(OUT + "/T_Facade_Gauge.png")
# ---------------------------------------------------------------- Ana's pencil, 420 x 420 mm
W = 1024; q = Image.new("L", (W, W), 0); d = ImageDraw.Draw(q)
rows = (("14/12", "0"), ("11/1", "0.5"), ("15/2", "0.5"), ("14/3", "1.0"), ("12/4", "1.0"), ("16/5", "1.5"), ("13/6", "2.0"), ("11/7", "2.5"), ("15/8", "3.5"), ("12/9", "4.5"), ("17/10", "6.0"), ("14/11", "8.5"), ("12/12", "13 !!"))
for i, (a, b) in enumerate(rows):
    y = 90 + i * 66 + rng.uniform(-4, 4); s = 74 if i < 11 else 86
    d.text((70 + rng.uniform(-6, 6), y), a, font=font(PEN, s), fill=rng.randint(190, 235), anchor="lm"); d.text((360 + rng.uniform(-8, 8), y), b, font=font(PEN, s), fill=rng.randint(190, 240), anchor="lm")
d.line([(340, 900), (560, 906)], fill=230, width=5); d.line([(345, 914), (550, 918)], fill=210, width=4)
d.text((610, 500), "not slowing", font=font(PEN, 84), fill=225, anchor="lm"); d.text((610, 580), "down. A.K.", font=font(PEN, 84), fill=225, anchor="lm")
d.line([(600, 470), (585, 880), (560, 870)], fill=200, width=4)
q = np.asarray(q.filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32) / 255
q *= 0.62 + 0.38 * st(noise(W, W, 1.0, 5, 0.3), -1.2, 0.6)       # graphite only takes on what stands proud
Image.fromarray(np.dstack([np.full((W, W, 3), 38, np.uint8), (np.clip(q, 0, 1) * 255).astype(np.uint8)])).save(OUT + "/T_Facade_Pencil.png")
# ---------------------------------------------------------------- stains
C = 1024; yy, xx = np.mgrid[0:C, 0:C].astype(np.float32) / C     # y 0 at the top
def edge(m, w=0.06):
    return m * np.clip(np.minimum(xx, 1 - xx) / w, 0, 1) * np.clip((1 - yy) / 0.12, 0, 1)
def runs(c, width, length, n=9, spread=0.02, k=1.0):
    m = np.zeros((C, C), np.float32)
    for _ in range(n):
        x = c + nr.normal(0, spread); w = width * nr.uniform(0.35, 1.2); L = length * nr.uniform(0.45, 1.05); s = nr.uniform(0.4, 1.0)
        xw = x + 0.004 * np.sin(yy * nr.uniform(8, 20) + nr.uniform(0, 6)); g = np.exp(-((xx - xw) / (w * (0.55 + 0.6 * yy))) ** 2) * np.clip(1 - yy / L, 0, 1) ** 0.8
        m = 1 - (1 - m) * (1 - g * s * k)
    return m
def grain(m, lo=0.45):
    n = st(noise(C, C, 1.5, 16, 0.8, az=2.0), -1.6, 1.4); v = st(noise(C, C, 2, 30, 1.0, az=14.0), -1.4, 1.2)
    return np.clip(m * (lo + (1 - lo) * n) * (0.45 + 0.55 * v), 0, 1)
def sill(i):
    m = runs(0.07 + 0.02 * nr.random(), 0.022, 0.95, 8, 0.012) * 1.0; m = 1 - (1 - m) * (1 - runs(0.93 - 0.02 * nr.random(), 0.022, 0.85, 8, 0.012))
    v = st(noise(C, C, 2, 40, 0.7, az=30.0), 0.2, 2.2) * np.clip(1 - yy / 0.55, 0, 1) * 0.55; top = np.exp(-(yy / 0.03) ** 2) * 0.7
    return edge(grain(np.maximum(1 - (1 - m) * (1 - v), top)), 0.02)
def drip(i): return edge(grain(1 - (1 - runs(0.5, 0.035, 1.0, 8, 0.03)) * (1 - runs(0.5, 0.10, 0.6, 3, 0.02, 0.5))))
def soot(i):
    dx, dy = (xx - 0.5), (0.86 - yy); r = np.sqrt(dx * dx + dy * dy); a = np.abs(np.arctan2(dx, np.maximum(dy, 1e-3)))
    m = np.clip(1 - r / 0.80, 0, 1) ** 1.2 * st(a, 0.75, 0.15) * (dy > 0) + np.exp(-(r / 0.13) ** 2)
    n = st(noise(C, C, 6, 160, 1.1), -1.6, 1.4); return edge(np.clip(m * (0.55 + 0.45 * n), 0, 1)) * np.clip(yy / 0.08, 0, 1)
def rust(i): return edge(grain(1 - (1 - runs(0.5, 0.05, 0.9, 7, 0.06)) * (1 - np.exp(-((xx - 0.5) / 0.16) ** 2 - (yy / 0.05) ** 2))))
sheet = np.zeros((2 * C, 2 * C, 4), np.float32)
for (r, c), fn in (((0, 0), sill), ((0, 1), drip), ((1, 0), soot), ((1, 1), rust)):
    for ch in range(4): sheet[r * C:(r + 1) * C, c * C:(c + 1) * C, ch] = fn(ch)
Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8)).save(OUT + "/T_Facade_Stain.png")
