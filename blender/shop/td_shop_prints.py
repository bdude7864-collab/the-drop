"""THE DROP - the labels of the goods in Mr Okafor's shop (Linux side: python3 blender/shop/td_shop_prints.py [out folder] [name of one label]).

Writes T_Shop_Goods_BC.png, 4096 x 4096; the alpha says how dull each spot is, as the home kit's photographs do. Every maker, product and address
is invented. Where the labels lie is in td_shop_cells.py.
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_shop_cells as C  # noqa: E402
from td_shop_draw import F, K, W, CREAM, aged, barcode, bowl, facts, fit, flash, font, grad, lay, mask, mix, noise, para, pile, shadow, wide, words  # noqa: E402,F401

S = 2                                                                       # drawn at this many times its size
SMALL = ("Ingredients: water, sugar, salt, modified maize starch, flavourings, colour.", "Store in a cool dry place. Once opened keep in a fridge and eat within two days.", "Best before end: see the bottom of the pack.")


def canvas(name, a, b=None, ang=0.0):
    _, _, w, h = C.cell(name)
    return grad(w * S, h * S, a, b or a, ang), w * S, h * S


def back_of_tin(im, w, h, ink, paper, rows, seed, code=True):
    """What stands round the back of every tin, across the seam: small print on the left end, the table and the bar code on the right one."""
    para(im, (w * 0.02, h * 0.16, w * 0.17, h * 0.74), rows, "Liberation Sans", h * 0.040, ink)
    facts(im, w * 0.80, h * 0.12, w * 0.18, h * 0.46, ink, paper)
    if code:
        barcode(im, w * 0.81, h * 0.64, w * 0.15, h * 0.26, seed)


def ribbon(im, cx, cy, w, h, fill, bend=0.0, tail=0.5):
    d = ImageDraw.Draw(im)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    dark = mix(fill, K, 0.35)
    for s, x in ((-1, x0), (1, x1)):
        d.polygon([(x - s * h * 0.25, y0 + h * 0.25), (x + s * h * tail, y0 + h * 0.25), (x + s * h * tail * 0.6, y0 + h * 0.75), (x + s * h * tail, y1 + h * 0.25), (x - s * h * 0.25, y1 + h * 0.25)], fill=dark)
    d.rectangle((x0, y0, x1, y1), fill=fill)


# ------------------------------------------------------------------ tins
def beans(n):
    im, w, h = canvas(n, (8, 92, 96), (4, 66, 74))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h * 0.06), fill=(226, 180, 70))
    d.rectangle((0, h * 0.94, w, h), fill=(226, 180, 70))
    back_of_tin(im, w, h, (238, 244, 240), None, ("Beans (51%), tomatoes (34%), water, sugar, spirit vinegar, salt, spice extracts.", "To heat: empty into a saucepan and stir gently for four minutes. Do not boil, it spoils the flavour.", "Harbottle's, Weir Street, Low Bank"), 1)
    food = pile(int(w * 0.26), int(h * 0.86), 330, h * 0.085, (1.35, 0.86, 0.82), [(206, 92, 26), (226, 118, 40), (196, 78, 18)], 3, 0.42, 0.5, (150, 44, 10), light=(-0.4, -0.65, 0.6))
    bowl(im, w * 0.655, h * 0.60, w * 0.135, h * 0.30, food)
    words(im, (w * 0.40, h * 0.22), "HARBOTTLE'S", "Gelasio:Bold", h * 0.17, (250, 226, 150), w * 0.34)
    words(im, (w * 0.375, h * 0.47), "BAKED", "Archivo Black", h * 0.30, W, w * 0.27, shade=(5, 6, (2, 40, 46)))
    words(im, (w * 0.375, h * 0.72), "BEANS", "Archivo Black", h * 0.30, W, w * 0.27, shade=(5, 6, (2, 40, 46)))
    words(im, (w * 0.375, h * 0.885), "in a rich tomato sauce", "Gelasio:Italic", h * 0.085, (250, 226, 150), w * 0.27)
    flash(im, w * 0.755, h * 0.23, h * 0.15, "415 g", "", (196, 44, 24), W)
    return im


def soup(n):
    im, w, h = canvas(n, (243, 236, 220), (232, 220, 196))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h * 0.42), fill=(150, 22, 24))
    d.rectangle((0, h * 0.42, w, h * 0.45), fill=(214, 172, 86))
    back_of_tin(im, w, h, K, (243, 236, 220), ("", "", "", "", "Tomatoes (84%), water, vegetable oil, sugar, modified cornflour, salt, dried skimmed milk, cream (1%), spice extracts.", "Do not add water."), 2)
    red = np.zeros((300, 500, 3), np.uint8) + np.array((206, 66, 22), np.uint8)
    q = Image.fromarray(red)
    dd = ImageDraw.Draw(q)
    for i in range(130):                                                    # the swirl of cream
        a = i * 0.075
        r = 18 + i * 1.05
        dd.ellipse((250 + r * math.cos(a) * 1.25 - 7, 150 + r * math.sin(a) * 0.72 - 5, 250 + r * math.cos(a) * 1.25 + 7, 150 + r * math.sin(a) * 0.72 + 5), fill=(244, 214, 178))
    q = q.filter(ImageFilter.GaussianBlur(4))
    bowl(im, w * 0.50, h * 0.72, w * 0.115, h * 0.19, q, (236, 232, 222))
    words(im, (w * 0.5, h * 0.17), "Marrow & Dunn", "TeX Gyre Chorus", h * 0.25, (250, 236, 200), w * 0.36)
    words(im, (w * 0.5, h * 0.35), "ESTABLISHED IN LOW BANK 1911", "Fira Sans:Medium", h * 0.045, (250, 236, 200), w * 0.32)
    words(im, (w * 0.30, h * 0.62), "Cream of", "Gelasio:Italic", h * 0.12, (90, 20, 18), w * 0.15)
    words(im, (w * 0.30, h * 0.78), "TOMATO", "Gelasio:Bold", h * 0.17, (150, 22, 24), w * 0.17)
    words(im, (w * 0.70, h * 0.70), "SOUP", "Gelasio:Bold", h * 0.21, (150, 22, 24), w * 0.15)
    words(im, (w * 0.70, h * 0.86), "400 g", "Fira Sans:Bold", h * 0.08, K)
    return im


def peaches(n):
    im, w, h = canvas(n, (252, 196, 48), (240, 138, 24), 0.2)
    d = ImageDraw.Draw(im)
    for i in range(24):                                                     # the sundial's rays
        a = math.pi * i / 12
        d.polygon([(w * 0.5, h * 0.42), (w * 0.5 + w * math.cos(a), h * 0.42 + w * math.sin(a)), (w * 0.5 + w * math.cos(a + 0.13), h * 0.42 + w * math.sin(a + 0.13))], fill=(255, 214, 84))
    d.rectangle((0, 0, w * 0.215, h), fill=(252, 226, 150))
    d.rectangle((w * 0.785, 0, w, h), fill=(252, 226, 150))
    back_of_tin(im, w, h, (92, 40, 8), (252, 238, 190), ("", "Peach slices in light syrup. Peaches, water, sugar, citric acid.", "Drained weight 250 g.", "Serve cold with custard."), 3)
    slices = pile(int(w * 0.42), int(h * 0.42), 46, h * 0.17, (1.45, 0.60, 0.50), [(250, 150, 26), (255, 178, 52), (240, 122, 20)], 5, 0.5, 0.35, (226, 120, 20), bump=0.10, ambient=0.6)
    lay(im, slices, (w * 0.29, h * 0.60), mask(slices.size, lambda q: q.ellipse((0, 0, slices.size[0], slices.size[1] * 1.5), fill=255), 6))
    words(im, (w * 0.5, h * 0.24), "SUNDIAL", "Fira Sans:Black", h * 0.27, (176, 30, 22), w * 0.36, stroke=7, edge=W)
    words(im, (w * 0.5, h * 0.49), "Peach Slices", "TeX Gyre Bonum:Bold", h * 0.18, W, w * 0.36, shade=(4, 4, (150, 60, 10)))
    words(im, (w * 0.5, h * 0.935), "in light syrup    410 g", "Fira Sans:SemiBold", h * 0.075, W, w * 0.30, shade=(3, 3, (150, 60, 10)))
    return im


def rice(n):
    im, w, h = canvas(n, (30, 58, 122), (18, 38, 92))
    d = ImageDraw.Draw(im)
    d.ellipse((w * 0.27, -h * 0.16, w * 0.73, h * 1.16), fill=(246, 240, 222))
    d.ellipse((w * 0.285, -h * 0.10, w * 0.715, h * 1.10), outline=(196, 158, 80), width=5)
    back_of_tin(im, w, h, (230, 234, 246), None, ("Creamed rice pudding. Whole milk, whey, rice (9%), sugar.", "Serve hot or cold. A spoonful of jam does no harm.", "Whitcombe Creameries, Hollin"), 4)
    r = pile(400, 260, 420, 13, (1.6, 0.62, 0.6), [(248, 240, 220), (240, 228, 200)], 8, 0.25, 0.4, (226, 210, 176))
    bowl(im, w * 0.5, h * 0.73, w * 0.12, h * 0.16, r, (70, 100, 160))
    words(im, (w * 0.5, h * 0.19), "Whitcombe's", "TeX Gyre Bonum:Bold Italic", h * 0.17, (30, 58, 122), w * 0.33)
    words(im, (w * 0.5, h * 0.36), "CREAMED RICE", "Fira Sans:ExtraBold", h * 0.13, (150, 30, 30), w * 0.33)
    words(im, (w * 0.5, h * 0.48), "PUDDING", "Fira Sans:ExtraBold", h * 0.10, (150, 30, 30), w * 0.25)
    return im


def dogfood(n):
    im, w, h = canvas(n, (24, 70, 40), (10, 40, 24))
    d = ImageDraw.Draw(im)
    d.rectangle((0, h * 0.80, w, h), fill=(214, 164, 40))
    back_of_tin(im, w, h * 0.80, (230, 240, 226), None, ("Complete food for grown dogs. Meat and animal derivatives (4% beef, 4% liver), minerals, sugars.", "A 20 kg dog needs two and a half tins a day. Fresh water should always stand by."), 5, True)
    x, y, r = w * 0.63, h * 0.44, h * 0.27                                   # a dog's head, square and hopeful
    for dx in (-1, 1):
        d.ellipse((x + dx * r * 0.92 - r * 0.36, y - r * 0.92, x + dx * r * 0.92 + r * 0.36, y + r * 0.46), fill=(92, 52, 24))
    d.ellipse((x - r * 0.86, y - r, x + r * 0.86, y + r * 0.86), fill=(176, 112, 58))
    d.ellipse((x - r * 0.50, y - r * 0.05, x + r * 0.50, y + r * 1.02), fill=(232, 204, 166))
    d.ellipse((x - r * 0.24, y + r * 0.10, x + r * 0.24, y + r * 0.42), fill=(26, 20, 18))
    for dx in (-1, 1):
        d.ellipse((x + dx * r * 0.40 - r * 0.12, y - r * 0.36, x + dx * r * 0.40 + r * 0.12, y - r * 0.10), fill=(26, 18, 14))
        d.ellipse((x + dx * r * 0.40 - r * 0.02, y - r * 0.32, x + dx * r * 0.40 + r * 0.05, y - r * 0.25), fill=W)
    d.arc((x - r * 0.30, y + r * 0.34, x + r * 0.30, y + r * 0.78), 20, 160, fill=(80, 40, 24), width=7)
    words(im, (w * 0.40, h * 0.30), "BOSUN", "Anton", h * 0.40, W, w * 0.28, shade=(7, 8, (4, 24, 14)))
    words(im, (w * 0.40, h * 0.58), "with beef & liver", "Fira Sans:Bold", h * 0.12, (246, 210, 90), w * 0.27)
    words(im, (w * 0.40, h * 0.71), "chunks in jelly", "Fira Sans:Medium", h * 0.09, W, w * 0.22)
    words(im, (w * 0.5, h * 0.90), "COMPLETE DOG FOOD    400 g", "Fira Sans:ExtraBold", h * 0.10, (20, 50, 30), w * 0.46)
    return im


def custard(n):
    im, w, h = canvas(n, (246, 224, 150), (238, 204, 108))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h * 0.10), fill=(84, 36, 22))
    d.rectangle((0, h * 0.90, w, h), fill=(84, 36, 22))
    for y in (0.115, 0.878):
        d.rectangle((0, h * y, w, h * (y + 0.008)), fill=(170, 40, 30))
    back_of_tin(im, w, h, (70, 30, 16), None, ("How to make one pint: mix two tablespoons of powder and one of sugar with a little cold milk. Bring the rest of the pint to the boil, pour it on, stir, and return it to the pan until it thickens.", "Cornflour, salt, colour (annatto), flavouring."), 6)
    ribbon(im, w * 0.5, h * 0.27, w * 0.36, h * 0.15, (150, 28, 26))
    words(im, (w * 0.5, h * 0.268), "BRACEGIRDLE'S", "Gelasio:Bold", h * 0.10, (252, 240, 210), w * 0.33)
    words(im, (w * 0.5, h * 0.44), "CUSTARD", "Archivo Black", h * 0.16, (84, 36, 22), w * 0.36)
    words(im, (w * 0.5, h * 0.565), "POWDER", "Archivo Black", h * 0.09, (84, 36, 22), w * 0.30)
    x, y, r = w * 0.45, h * 0.745, h * 0.105                                 # the jug and what runs out of it
    d.ellipse((x + r * 1.1, y + r * 0.72, x + r * 3.6, y + r * 1.30), fill=(250, 246, 236), outline=(190, 180, 160), width=4)
    d.ellipse((x + r * 1.5, y + r * 0.80, x + r * 3.2, y + r * 1.16), fill=(248, 206, 60))
    d.polygon([(x - r, y - r), (x + r * 0.9, y - r * 1.02), (x + r * 1.75, y - r * 1.15), (x + r * 1.05, y - r * 0.55), (x + r * 0.9, y + r * 0.6), (x - r * 0.8, y + r * 0.6)], fill=(70, 96, 140))
    d.arc((x - r * 1.75, y - r * 0.8, x - r * 0.55, y + r * 0.35), 80, 290, fill=(70, 96, 140), width=int(r * 0.24))
    d.polygon([(x + r * 1.55, y - r * 1.05), (x + r * 1.85, y - r * 1.00), (x + r * 2.35, y + r * 0.95), (x + r * 2.05, y + r * 0.95)], fill=(248, 206, 60))
    words(im, (w * 0.5, h * 0.952), "300 g   MAKES EIGHT PINTS", "Fira Sans:Bold", h * 0.055, (250, 232, 180), w * 0.34)
    return im


def drink(n):
    look = {"cola": ((92, 12, 22), (38, 4, 10), "FIZZICK", "COLA", (246, 236, 214), "Anton"), "ginger": ((226, 200, 148), (190, 148, 84), "OLD NED'S", "GINGER BEER", (92, 44, 18), "TeX Gyre Bonum:Bold"),
            "lemonade": ((246, 240, 150), (170, 204, 90), "PIPKIN", "LEMONADE", (24, 92, 52), "Fira Sans:Black")}[n]
    im, w, h = canvas(n, look[0], look[1], 0.1)
    d = ImageDraw.Draw(im)
    rng = random.Random(len(n))
    if n == "cola":
        for i in range(5):
            y = h * (0.62 + 0.045 * i)
            d.line([(x, y + h * 0.10 * math.sin(x / w * 6.28 * 2 + 0.3 * i)) for x in range(0, w, 12)], fill=mix((196, 40, 40), (246, 236, 214), i / 5.0), width=9)
    elif n == "ginger":
        for i in range(26):
            x = w * i / 26
            d.rectangle((x, 0, x + w * 0.012, h), fill=(236, 214, 168))
        d.rectangle((0, h * 0.70, w, h * 0.86), fill=(92, 44, 18))
    else:
        for i in range(9):
            x, y, r = rng.uniform(0, w), h * rng.uniform(0.66, 0.98), h * rng.uniform(0.09, 0.15)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 214, 40), outline=(252, 244, 190), width=8)
            for k in range(8):
                a = k * math.pi / 4 + i
                d.line((x, y, x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a)), fill=(252, 244, 190), width=6)
    for i in range(70):                                                     # bubbles
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2, 9)
        d.ellipse((x - r, y - r, x + r, y + r), outline=mix(look[0], W, 0.45), width=2)
    for cx in (w * 0.27, w * 0.72):
        words(im, (cx, h * 0.34), look[2], look[5], h * 0.27, look[4], w * 0.36, shade=(5, 5, mix(look[1], K, 0.4)))
        words(im, (cx, h * (0.78 if n == "ginger" else 0.52)), look[3], "Fira Sans:Bold", h * 0.10, (250, 236, 200) if n == "ginger" else look[4], w * 0.30)
        words(im, (cx, h * 0.95), "330 ml", "Fira Sans:Medium", h * 0.05, look[4])
    para(im, (w * 0.455, h * 0.14, w * 0.09, h * 0.5), ("Carbonated water, sugar, flavourings, acid: citric acid, sweeteners.", "Drink it cold.", "Please recycle."), "Liberation Sans", h * 0.026, look[4])
    barcode(im, w * 0.945, h * 0.12, w * 0.05, h * 0.34, 9)
    return im


# ------------------------------------------------------------------ cartons
def tea(n):
    cop, dark = (178, 84, 32), (74, 26, 12)
    im, w, h = canvas(n, cop, mix(cop, dark, 0.5), 0.3)
    d = ImageDraw.Draw(im)
    if n == "tea_side":
        words(im, (w * 0.5, h * 0.16), "Tinker's", "TeX Gyre Bonum:Bold Italic", h * 0.11, (250, 224, 170), w * 0.8)
        para(im, (w * 0.10, h * 0.27, w * 0.8, h * 0.4), ("One bag for each cup and none for the pot. Boiling water, four minutes, milk last.", "Black tea from Kenya, Assam and Malawi."), "Fira Sans", h * 0.040, (250, 232, 200))
        barcode(im, w * 0.18, h * 0.70, w * 0.64, h * 0.22, 11)
        return im
    if n == "tea_top":
        words(im, (w * 0.5, h * 0.36), "Tinker's Kettle", "TeX Gyre Bonum:Bold Italic", h * 0.30, (250, 224, 170), w * 0.86)
        words(im, (w * 0.5, h * 0.70), "80 TEA BAGS", "Fira Sans:ExtraBold", h * 0.18, W, w * 0.7)
        return im
    leaves = pile(w, int(h * 0.30), 900, h * 0.020, (2.6, 0.50, 0.42), [(44, 24, 14), (70, 38, 20), (30, 18, 12)], 6, 0.10, 0.5, (20, 10, 6))
    lay(im, leaves, (0, h * 0.74), mask(leaves.size, lambda q: q.rectangle((0, h * 0.035, w, h), fill=255), 9))
    x, y, r = w * 0.74, h * 0.52, h * 0.20                                   # the kettle
    glow = mask(im.size, lambda q: q.ellipse((x - r * 2.1, y - r * 2.0, x + r * 2.1, y + r * 2.0), fill=150), 50)
    im.paste((250, 190, 100), (0, 0), glow)
    d = ImageDraw.Draw(im)
    d.arc((x - r * 0.95, y - r * 1.75, x + r * 0.95, y + r * 0.4), 190, 350, fill=dark, width=int(r * 0.17))
    d.polygon([(x - r * 1.0, y + r * 0.1), (x - r * 1.9, y - r * 0.72), (x - r * 1.62, y - r * 0.80), (x - r * 0.72, y - r * 0.32)], fill=mix(dark, cop, 0.25))
    d.pieslice((x - r * 1.12, y - r * 0.85, x + r * 1.12, y + r * 1.5), 180, 360, fill=dark)
    d.rounded_rectangle((x - r * 1.12, y + r * 0.25, x + r * 1.12, y + r * 0.86), r * 0.2, fill=dark)
    d.ellipse((x - r * 0.14, y - r * 1.04, x + r * 0.14, y - r * 0.78), fill=dark)
    d.arc((x - r * 0.88, y - r * 0.66, x + r * 0.7, y + r * 1.2), 195, 250, fill=(250, 200, 140), width=8)
    words(im, (w * 0.33, h * 0.20), "Tinker's", "TeX Gyre Bonum:Bold Italic", h * 0.18, (250, 224, 170), w * 0.50)
    words(im, (w * 0.33, h * 0.40), "Kettle", "TeX Gyre Bonum:Bold Italic", h * 0.24, (250, 224, 170), w * 0.50)
    words(im, (w * 0.30, h * 0.58), "a proper everyday tea", "Gelasio:Italic", h * 0.065, W, w * 0.46)
    d.rounded_rectangle((w * 0.07, h * 0.65, w * 0.50, h * 0.76), 14, fill=(236, 198, 120))
    words(im, (w * 0.285, h * 0.705), "80 TEA BAGS  250 g", "Fira Sans:ExtraBold", h * 0.07, dark, w * 0.38)
    return im


def cereal(n):
    kind, side = n.split("_")[0], n.endswith("_side")
    a, b, ink = ((250, 204, 70), (236, 120, 30), (150, 26, 18)) if kind == "flakes" else ((120, 178, 224), (230, 238, 236), (26, 54, 112))
    im, w, h = canvas(n, a, b, 0.0)
    d = ImageDraw.Draw(im)
    name = "Morning Gold" if kind == "flakes" else "Hartledale"
    if side:
        words(im, (w * 0.5, h * 0.05), name, "TeX Gyre Bonum:Bold Italic", h * 0.05, ink, w * 0.88)
        facts(im, w * 0.08, h * 0.10, w * 0.84, h * 0.38, K, (250, 246, 234))
        para(im, (w * 0.08, h * 0.52, w * 0.84, h * 0.28), ("Maize, sugar, salt, malted barley extract, iron, vitamins." if kind == "flakes" else "Whole wheat. Nothing else.", "Packed by weight, not by volume: some settling will happen on the way to you.", "Keep the bag folded down."), "Liberation Sans", h * 0.017, K)
        barcode(im, w * 0.12, h * 0.82, w * 0.76, h * 0.14, 12 + len(n))
        return im
    if kind == "flakes":
        cx, cy = w * 0.5, h * 0.44                                          # the sun comes up behind the bowl
        for i in range(36):
            t = math.pi * i / 18
            d.polygon([(cx, cy), (cx + h * math.cos(t), cy + h * math.sin(t)), (cx + h * math.cos(t + 0.085), cy + h * math.sin(t + 0.085))], fill=(255, 226, 120))
        im.paste((255, 244, 190), (0, 0), mask(im.size, lambda q: q.ellipse((cx - w * 0.42, cy - w * 0.42, cx + w * 0.42, cy + w * 0.42), fill=230), 40))
        food = pile(900, 420, 330, 46, (1.35, 1.05, 0.16), [(232, 160, 50), (246, 190, 84), (214, 128, 34)], 12, 0.22, 0.75, (250, 246, 236), bump=0.16, ambient=0.6)
        china = (246, 244, 240)
    else:
        d.polygon([(0, h * 0.46), (w * 0.35, h * 0.40), (w * 0.7, h * 0.45), (w, h * 0.41), (w, h), (0, h)], fill=(214, 172, 84))
        field = pile(w, int(h * 0.60), 1500, h * 0.012, (0.8, 3.2, 0.7), [(222, 180, 90), (196, 146, 60), (236, 204, 124)], 13, 0.12, 0.25, (150, 104, 40))
        lay(im, field, (0, h * 0.45), mask(field.size, lambda q: q.rectangle((0, h * 0.02, w, h), fill=235), 14))
        food = pile(900, 420, 60, 74, (1.35, 1.0, 0.55), [(206, 150, 82), (222, 172, 104), (184, 124, 62)], 14, 0.12, 0.35, (246, 244, 238), bump=0.36, ambient=0.58)
        china = (60, 92, 150)
    bowl(im, w * 0.5, h * 0.70, w * 0.40, h * 0.105, food, china, deep=1.15)
    words(im, (w * 0.5, h * 0.10), name, "TeX Gyre Bonum:Bold Italic", h * 0.085, ink, w * 0.86, stroke=9, edge=W)
    if kind == "flakes":
        words(im, (w * 0.5, h * 0.205), "CORN FLAKES", "Archivo Black", h * 0.10, ink, w * 0.88, stroke=10, edge=W)
    else:
        words(im, (w * 0.5, h * 0.20), "WHEAT", "Archivo Black", h * 0.10, W, w * 0.8, shade=(6, 7, ink))
        words(im, (w * 0.5, h * 0.29), "PILLOWS", "Archivo Black", h * 0.10, W, w * 0.8, shade=(6, 7, ink))
    words(im, (w * 0.5, h * 0.35), "with five vitamins and iron" if kind == "flakes" else "one hundred per cent whole wheat", "Fira Sans:Bold", h * 0.027, ink if kind == "flakes" else W, w * 0.8)
    flash(im, w * 0.83, h * 0.47, w * 0.13, "£1.89", "ONLY", (196, 30, 30), W, 14)
    words(im, (w * 0.09, h * 0.965), "500 g" if kind == "flakes" else "430 g", "Fira Sans:Bold", h * 0.032, ink if kind == "flakes" else W, anchor="lm")
    words(im, (w * 0.93, h * 0.965), "SERVING SUGGESTION", "Fira Sans:Medium", h * 0.012, K, anchor="rm")
    return im


def powder(n):
    im, w, h = canvas(n, (60, 84, 170), (140, 160, 220), 0.3)
    d = ImageDraw.Draw(im)
    ink = (28, 34, 96)
    if n.endswith("side"):
        words(im, (w * 0.5, h * 0.07), "HAREBELL", "Fira Sans:Black", h * 0.06, W, w * 0.86)
        para(im, (w * 0.08, h * 0.14, w * 0.84, h * 0.5), ("Put the powder in the drawer, the washing in the drum, and nothing in the wrong place.", "Soft water: 85 ml. Hard water: 145 ml. Very dirty: one scoop more.", "Keep away from children. Rinse out of the eyes at once with plenty of water.", "Wash whites at 60, colours at 40."), "Liberation Sans", h * 0.023, W)
        barcode(im, w * 0.15, h * 0.76, w * 0.7, h * 0.18, 21)
        return im
    rng = random.Random(4)
    for i in range(70):                                                     # suds
        x, y, r = rng.uniform(0, w), h * (1.02 - abs(rng.gauss(0, 0.16))), w * rng.uniform(0.02, 0.09)
        im.paste((235, 242, 255), (0, 0), mask(im.size, lambda q: q.ellipse((x - r, y - r, x + r, y + r), fill=70)))
        d.ellipse((x - r, y - r, x + r, y + r), outline=(250, 252, 255), width=3)
        d.arc((x - r * 0.7, y - r * 0.7, x + r * 0.7, y + r * 0.7), 190, 250, fill=W, width=5)
    for i, (x, y, s) in enumerate(((0.26, 0.60, 1.0), (0.72, 0.54, 1.25), (0.50, 0.70, 0.9))):       # three harebells
        x, y, s = x * w, y * h, s * w * 0.10
        d.arc((x - s * 1.8, y - s * 3.2, x + s * 0.1, y - s * 0.6), 280, 90, fill=(60, 120, 70), width=8)
        d.pieslice((x - s, y - s * 1.2, x + s, y + s * 1.4), 180, 360, fill=(104, 90, 206))
        for k in range(5):
            u = x - s + s * 0.4 * k
            d.polygon([(u, y + s * 0.05), (u + s * 0.4, y + s * 0.05), (u + s * 0.2, y + s * 0.62)], fill=(126, 112, 224))
    d.ellipse((w * 0.05, h * 0.05, w * 0.95, h * 0.37), fill=W)
    d.ellipse((w * 0.065, h * 0.062, w * 0.935, h * 0.358), outline=(214, 60, 120), width=10)
    words(im, (w * 0.5, h * 0.18), "HAREBELL", "Fira Sans:Black", h * 0.12, (40, 48, 150), w * 0.74)
    words(im, (w * 0.5, h * 0.275), "AUTOMATIC", "Fira Sans:Bold", h * 0.045, (214, 60, 120), w * 0.5)
    words(im, (w * 0.5, h * 0.415), "Whites that stay white", "Gelasio:Italic", h * 0.05, W, w * 0.86)
    flash(im, w * 0.80, h * 0.87, w * 0.14, "25", "WASHES")
    words(im, (w * 0.08, h * 0.95), "1.7 kg", "Fira Sans:Bold", h * 0.05, ink, anchor="lm")
    return im


def matches(n):
    im, w, h = canvas(n, (226, 186, 60), (206, 150, 34))
    d = ImageDraw.Draw(im)
    if n.endswith("side"):
        d.rectangle((0, 0, w, h), fill=(58, 34, 28))
        a = np.asarray(im).astype(F) + noise(h, w, 5, 3, 2)[..., None] * 16
        for x in range(9):
            a[:, int(w * (0.08 + 0.1 * x)):int(w * (0.08 + 0.1 * x)) + 5] += 26                    # where matches have been struck
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d.rectangle((w * 0.02, h * 0.035, w * 0.98, h * 0.965), outline=(120, 20, 20), width=9)
    x, b = w * 0.21, h * 0.86                                                # a lighthouse on its rock
    d.polygon([(x - w * 0.15, b), (x - w * 0.06, h * 0.68), (x + w * 0.07, h * 0.70), (x + w * 0.16, b)], fill=(60, 40, 34))
    d.polygon([(x - w * 0.045, h * 0.70), (x - w * 0.027, h * 0.30), (x + w * 0.027, h * 0.30), (x + w * 0.045, h * 0.70)], fill=(248, 244, 232))
    for y in (0.40, 0.56):
        d.polygon([(x - w * 0.034, h * (y + 0.07)), (x - w * 0.031, h * y), (x + w * 0.031, h * y), (x + w * 0.034, h * (y + 0.07))], fill=(170, 30, 30))
    d.rectangle((x - w * 0.026, h * 0.20, x + w * 0.026, h * 0.30), fill=(255, 244, 170), outline=(60, 30, 20), width=4)
    d.polygon([(x - w * 0.035, h * 0.20), (x, h * 0.11), (x + w * 0.035, h * 0.20)], fill=(120, 20, 20))
    for s in (-1, 1):
        d.polygon([(x + s * w * 0.03, h * 0.25), (x + s * w * 0.17, h * 0.14), (x + s * w * 0.17, h * 0.34)], fill=(255, 236, 150))
    words(im, (w * 0.67, h * 0.27), "LANTERN ROCK", "Gelasio:Bold", h * 0.19, (120, 20, 20), w * 0.54)
    words(im, (w * 0.67, h * 0.52), "SAFETY MATCHES", "Fira Sans:ExtraBold", h * 0.15, K, w * 0.54)
    words(im, (w * 0.67, h * 0.72), "average contents 240", "Fira Sans:Medium", h * 0.085, K, w * 0.5)
    words(im, (w * 0.67, h * 0.86), "strike softly away from the body", "Gelasio:Italic", h * 0.07, K, w * 0.5)
    return im


def eggs(n):
    im, w, h = canvas(n, (238, 232, 214), (222, 212, 186))
    d = ImageDraw.Draw(im)
    d.polygon([(0, h * 0.72), (w * 0.3, h * 0.60), (w * 0.62, h * 0.70), (w, h * 0.58), (w, h), (0, h)], fill=(120, 150, 70))
    d.polygon([(0, h * 0.84), (w * 0.4, h * 0.74), (w, h * 0.82), (w, h), (0, h)], fill=(92, 124, 56))
    d.polygon([(w * 0.72, h * 0.66), (w * 0.72, h * 0.54), (w * 0.79, h * 0.46), (w * 0.86, h * 0.54), (w * 0.86, h * 0.66)], fill=(150, 60, 44))
    x, y, r = w * 0.26, h * 0.72, h * 0.12                                   # a hen
    d.ellipse((x - r * 1.5, y - r, x + r * 1.1, y + r * 0.9), fill=(166, 88, 40))
    d.polygon([(x - r * 1.2, y - r * 0.4), (x - r * 2.1, y - r * 1.4), (x - r * 0.6, y - r * 0.9)], fill=(120, 60, 28))
    d.ellipse((x + r * 0.55, y - r * 1.6, x + r * 1.45, y - r * 0.6), fill=(166, 88, 40))
    d.polygon([(x + r * 1.4, y - r * 1.2), (x + r * 1.8, y - r * 1.05), (x + r * 1.4, y - r * 0.9)], fill=(230, 170, 40))
    d.pieslice((x + r * 0.65, y - r * 2.0, x + r * 1.3, y - r * 1.3), 180, 360, fill=(190, 30, 30))
    words(im, (w * 0.5, h * 0.17), "Hollow Farm", "TeX Gyre Chorus", h * 0.26, (70, 50, 30), w * 0.8)
    words(im, (w * 0.5, h * 0.40), "SIX FREE RANGE EGGS", "Fira Sans:ExtraBold", h * 0.12, (150, 40, 24), w * 0.84)
    words(im, (w * 0.5, h * 0.52), "mixed weight", "Fira Sans:Medium", h * 0.07, (70, 50, 30))
    return im


def sardines(n):
    im, w, h = canvas(n, (212, 164, 44), (184, 124, 24), 0.4)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((w * 0.05, h * 0.07, w * 0.95, h * 0.93), h * 0.16, fill=(22, 60, 104), outline=(246, 226, 160), width=8)
    for i in range(3):
        y, x, L = h * (0.62 + 0.105 * i), w * (0.50 + 0.03 * (i % 2)), w * 0.33
        d.polygon([(x - L, y), (x - L * 0.6, y - h * 0.045), (x + L * 0.6, y - h * 0.035), (x + L * 0.95, y - h * 0.05), (x + L * 0.88, y), (x + L * 0.95, y + h * 0.05), (x + L * 0.6, y + h * 0.03), (x - L * 0.6, y + h * 0.045)], fill=(186, 200, 210))
        d.line((x - L * 0.7, y - h * 0.012, x + L * 0.7, y - h * 0.008), fill=(90, 110, 130), width=5)
        d.ellipse((x - L * 0.88, y - h * 0.018, x - L * 0.83, y + h * 0.006), fill=K)
    words(im, (w * 0.5, h * 0.23), "PORT ANNE", "Gelasio:Bold", h * 0.19, (246, 226, 160), w * 0.76)
    words(im, (w * 0.5, h * 0.42), "Sardines in oil", "Gelasio:Italic", h * 0.12, W, w * 0.7)
    return im


def fingers(n):
    im, w, h = canvas(n, (20, 92, 150), (8, 44, 92), 0.2)
    d = ImageDraw.Draw(im)
    if n.endswith("side"):
        words(im, (w * 0.32, h * 0.38), "Harbour Lane", "TeX Gyre Bonum:Bold Italic", h * 0.34, W, w * 0.54)
        words(im, (w * 0.32, h * 0.76), "10 COD FISH FINGERS", "Fira Sans:Bold", h * 0.20, (250, 212, 60), w * 0.5)
        para(im, (w * 0.62, h * 0.14, w * 0.14, h * 0.8), ("Keep frozen at -18 C. Grill for 12 to 15 minutes, turning once.",), "Liberation Sans", h * 0.075, W)
        barcode(im, w * 0.79, h * 0.14, w * 0.18, h * 0.72, 31)
        return im
    sheet = Image.new("RGB", (w, h))
    sheet.paste(im)
    rng = np.random.default_rng(3)
    d.ellipse((w * 0.24, h * 0.45, w * 0.98, h * 1.02), fill=(240, 240, 236))
    for i, (x, y, a) in enumerate(((0.44, 0.66, 8), (0.60, 0.60, -4), (0.76, 0.66, 5), (0.53, 0.84, -10), (0.71, 0.86, 9))):
        q = Image.new("RGB", (int(w * 0.145), int(h * 0.30)), (206, 128, 36))
        crumb = pile(q.size[0], q.size[1], 900, w * 0.0052, (1.0, 0.9, 0.8), [(222, 146, 48), (196, 108, 26), (240, 176, 80)], 40 + i, 0.15, 0.5, (170, 88, 20))
        m = mask(q.size, lambda z: z.rounded_rectangle((2, 2, q.size[0] - 3, q.size[1] - 3), 26, fill=255))
        cr, mr = crumb.rotate(a, expand=True, resample=Image.BICUBIC), m.rotate(a, expand=True)
        shadow(im, mr, (w * x - cr.size[0] / 2 + 12, h * y - cr.size[1] / 2 + 16), 12, 0.5)
        im.paste(cr, (int(w * x - cr.size[0] / 2), int(h * y - cr.size[1] / 2)), mr)
    peas_ = pile(int(w * 0.2), int(h * 0.3), 60, h * 0.034, (1, 1, 1), [(80, 150, 40), (110, 176, 60)], 6, 0.35, 0.1, (240, 240, 236))
    lay(im, peas_, (w * 0.28, h * 0.72), mask(peas_.size, lambda z: z.ellipse((0, 0, peas_.size[0], peas_.size[1] * 0.85), fill=255), 3))
    words(im, (w * 0.40, h * 0.14), "Harbour Lane", "TeX Gyre Bonum:Bold Italic", h * 0.17, W, w * 0.70)
    words(im, (w * 0.33, h * 0.32), "10 FISH FINGERS", "Fira Sans:Black", h * 0.13, (250, 212, 60), w * 0.60)
    words(im, (w * 0.14, h * 0.52), "100%", "Fira Sans:Black", h * 0.10, W, w * 0.2)
    words(im, (w * 0.14, h * 0.62), "cod fillet", "Fira Sans:Bold", h * 0.06, W, w * 0.2)
    flash(im, w * 0.88, h * 0.18, h * 0.14, "£2", "PRICE", (250, 212, 40), (20, 50, 110))
    return im


def ice(n):
    im, w, h = canvas(n, (250, 236, 196), (244, 210, 140), 0.4)
    d = ImageDraw.Draw(im)
    if n == "iceside":
        d.rectangle((0, 0, w, h * 0.16), fill=(120, 40, 60))
        words(im, (w * 0.40, h * 0.42), "Ladymead", "TeX Gyre Chorus", h * 0.40, (120, 40, 60), w * 0.6)
        words(im, (w * 0.40, h * 0.74), "SOFT SCOOP VANILLA   2 litres", "Fira Sans:Bold", h * 0.13, (90, 60, 30), w * 0.62)
        facts(im, w * 0.76, h * 0.22, w * 0.21, h * 0.70, K, (252, 246, 226))
        return im
    for i, (x, y, r) in enumerate(((0.64, 0.68, 0.24), (0.83, 0.72, 0.21), (0.73, 0.52, 0.21))):
        R = int(h * r)
        ball = pile(R * 2, R * 2, 1, R * 0.97, (1, 1, 1), [(255, 238, 186)], 50 + i, 0.05, 0, (255, 238, 186), 0, bump=0.42, ambient=0.74, spread=lambda q: (R, R))
        m = mask(ball.size, lambda z: z.ellipse((3, 3, R * 2 - 4, R * 2 - 4), fill=255), 2)
        shadow(im, m, (w * x - R + 10, h * y - R + 14), 16, 0.4)
        im.paste(ball, (int(w * x - R), int(h * y - R)), m)
    d.rectangle((0, 0, w, h * 0.07), fill=(120, 40, 60))
    words(im, (w * 0.36, h * 0.27), "Ladymead", "TeX Gyre Chorus", h * 0.30, (120, 40, 60), w * 0.62)
    words(im, (w * 0.28, h * 0.52), "SOFT SCOOP", "Fira Sans:ExtraBold", h * 0.10, (90, 60, 30), w * 0.44)
    words(im, (w * 0.28, h * 0.65), "Vanilla", "Gelasio:Bold Italic", h * 0.14, (90, 60, 30), w * 0.40)
    words(im, (w * 0.10, h * 0.90), "2 litres", "Fira Sans:Bold", h * 0.07, (90, 60, 30), anchor="lm")
    return im


# ------------------------------------------------------------------ bags and wraps
def peas(n):
    im, w, h = canvas(n, (30, 110, 50), (12, 66, 34), 0.1)
    pic = pile(w, int(h * 0.52), 760, h * 0.024, (1, 1, 1), [(96, 160, 44), (126, 186, 66), (74, 136, 34)], 7, 0.35, 0.1, (24, 60, 16))
    lay(im, pic, (0, h * 0.42), mask(pic.size, lambda q: q.polygon([(0, h * 0.10)] + [(x, h * (0.055 + 0.04 * math.sin(x / w * 5))) for x in range(0, w + 20, 20)] + [(w, h), (0, h)], fill=255), 4))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((w * 0.07, h * 0.07, w * 0.93, h * 0.36), 40, fill=(250, 248, 236))
    words(im, (w * 0.5, h * 0.145), "Tiller's Field", "TeX Gyre Bonum:Bold Italic", h * 0.085, (20, 90, 44), w * 0.78)
    words(im, (w * 0.5, h * 0.255), "GARDEN PEAS", "Fira Sans:Black", h * 0.085, (20, 90, 44), w * 0.78)
    words(im, (w * 0.5, h * 0.325), "frozen within a morning of picking", "Fira Sans:Medium", h * 0.026, (60, 70, 50), w * 0.74)
    flash(im, w * 0.82, h * 0.48, w * 0.12, "900 g", "", (214, 40, 36), W)
    barcode(im, w * 0.07, h * 0.88, w * 0.26, h * 0.09, 41)
    return im


def crisps(n):
    a, b, t1, t2 = {"crisps_ready": ((190, 24, 28), (116, 8, 16), "READY", "SALTED"), "crisps_onion": ((36, 110, 170), (12, 52, 112), "CHEESE &", "ONION"), "crisps_vinegar": ((40, 140, 84), (12, 78, 50), "SALT &", "VINEGAR")}[n]
    im, w, h = canvas(n, a, b, 0.3)
    d = ImageDraw.Draw(im)
    for i in range(18):
        t = math.pi * i / 9 + 0.1
        d.polygon([(w * 0.5, h * 0.60), (w * 0.5 + h * math.cos(t), h * 0.60 + h * math.sin(t)), (w * 0.5 + h * math.cos(t + 0.16), h * 0.60 + h * math.sin(t + 0.16))], fill=mix(a, W, 0.10))
    food, m = pile(int(w * 0.86), int(h * 0.40), 40, h * 0.085, (1.25, 1.0, 0.13), [(246, 196, 84), (255, 216, 118), (236, 172, 58)], 60 + len(n), 0.22, 0.60, a, bump=0.20, ambient=0.62, cut=True,
                   spread=lambda q: (w * 0.43 + q.normal(0, w * 0.15), h * 0.20 + q.normal(0, h * 0.05)))
    shadow(im, m, (w * 0.07 + 10, h * 0.48 + 14), 14, 0.5)
    im.paste(food, (int(w * 0.07), int(h * 0.48)), m)
    d.ellipse((w * 0.05, h * 0.075, w * 0.95, h * 0.33), fill=(250, 246, 232))
    d.ellipse((w * 0.075, h * 0.09, w * 0.925, h * 0.315), outline=a, width=9)
    words(im, (w * 0.5, h * 0.185), "Pickerill's", "TeX Gyre Bonum:Bold Italic", h * 0.12, b, w * 0.76)
    words(im, (w * 0.5, h * 0.27), "POTATO CRISPS", "Fira Sans:Bold", h * 0.035, b, w * 0.5)
    words(im, (w * 0.5, h * 0.385), t1, "Archivo Black", h * 0.075, W, w * 0.84, shade=(5, 6, b))
    words(im, (w * 0.5, h * 0.46), t2, "Archivo Black", h * 0.075, W, w * 0.84, shade=(5, 6, b))
    words(im, (w * 0.5, h * 0.915), "32.5 g     best cooked in Low Bank since 1948", "Fira Sans:Medium", h * 0.024, W, w * 0.8)
    for y in (0.0, 0.955):                                                  # the crimped ends
        for i in range(26):
            d.rectangle((w * i / 26, h * y, w * (i + 0.5) / 26, h * (y + 0.045)), fill=mix(a, W, 0.22))
    return im


def biscuits(n):
    if n == "digestive":
        im, w, h = canvas(n, (176, 34, 30), (140, 18, 22))
        d = ImageDraw.Draw(im)
        d.rectangle((0, h * 0.40, w, h * 0.60), fill=(248, 238, 212))
        words(im, (w * 0.5, h * 0.22), "Hartledale", "TeX Gyre Bonum:Bold Italic", h * 0.15, W, w * 0.62)
        words(im, (w * 0.5, h * 0.50), "DIGESTIVES", "Archivo Black", h * 0.12, (140, 18, 22), w * 0.62)
        for i in range(3):                                                  # three biscuits with their holes
            x, y, r = w * (0.32 + 0.18 * i), h * 0.80, h * 0.115
            q = pile(int(r * 2), int(r * 2), 1, r, (1, 1, 0.22), [(222, 164, 90)], 70 + i, 0.05, 0.05, (222, 164, 90), 0, bump=0.30, ambient=0.62, spread=lambda z: (r, r))
            lay(im, q, (x - r, y - r), mask(q.size, lambda z: z.ellipse((2, 2, r * 2 - 3, r * 2 - 3), fill=255), 1))
            for k in range(14):
                t, s = k * 2.4, r * 0.78 * math.sqrt((k + 0.5) / 14)
                d.ellipse((x + s * math.cos(t) - 5, y + s * math.sin(t) - 5, x + s * math.cos(t) + 5, y + s * math.sin(t) + 5), fill=(120, 74, 34))
        words(im, (w * 0.5, h * 0.95), "400 g", "Fira Sans:Bold", h * 0.045, W)
        para(im, (w * 0.02, h * 0.08, w * 0.13, h * 0.3), ("Wheat flour, vegetable oil, wholemeal flour, sugar, syrup, raising agents, salt.",), "Liberation Sans", h * 0.017, W)
        barcode(im, w * 0.84, h * 0.10, w * 0.14, h * 0.20, 51)
        return im
    im, w, h = canvas(n, (246, 226, 160), (232, 196, 110))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w * 0.5, h), fill=(28, 74, 60))
    words(im, (w * 0.25, h * 0.26), "Hartledale", "TeX Gyre Bonum:Bold Italic", h * 0.17, (250, 232, 170), w * 0.44)
    words(im, (w * 0.25, h * 0.52), "CUSTARD", "Archivo Black", h * 0.17, W, w * 0.42)
    words(im, (w * 0.25, h * 0.71), "CREAMS", "Archivo Black", h * 0.17, W, w * 0.42)
    words(im, (w * 0.25, h * 0.89), "150 g", "Fira Sans:Bold", h * 0.08, (250, 232, 170))
    for i, (x, y) in enumerate(((0.62, 0.34), (0.80, 0.40), (0.70, 0.70), (0.88, 0.76))):
        x, y, a, b = x * w, y * h, w * 0.075, h * 0.155
        d.rounded_rectangle((x - a + 7, y - b + 9, x + a + 7, y + b + 9), 14, fill=(170, 130, 60))
        d.rounded_rectangle((x - a, y - b, x + a, y + b), 14, fill=(226, 172, 84), outline=(180, 124, 48), width=5)
        for k in range(3):
            d.arc((x - a * 0.8 + k * a * 0.5, y - b * 0.6, x - a * 0.2 + k * a * 0.5, y + b * 0.6), 100, 400, fill=(186, 130, 54), width=5)
    return im


def loo(n):
    im, w, h = canvas(n, (214, 230, 246), (150, 190, 230), 0.2)
    d = ImageDraw.Draw(im)
    for i in range(9):                                                      # feathers coming down
        x, y, s, a = w * ((i * 0.37) % 1), h * (0.45 + (i * 0.23) % 0.5), w * 0.10, i * 1.3
        f = Image.new("L", (int(s * 2.4), int(s * 2.4)), 0)
        q = ImageDraw.Draw(f)
        q.ellipse((s * 0.2, s * 0.95, s * 2.2, s * 1.45), fill=200)
        for k in range(12):
            q.line((s * (0.4 + 0.14 * k), s * 1.2, s * (0.62 + 0.14 * k), s * (0.92 if k % 2 else 1.48)), fill=120, width=3)
        im.paste((250, 252, 255), (int(x - s * 1.2), int(y - s * 1.2)), f.rotate(math.degrees(a), resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1)))
    d.rounded_rectangle((w * 0.06, h * 0.09, w * 0.94, h * 0.40), 60, fill=(40, 84, 160))
    words(im, (w * 0.5, h * 0.20), "Featherfold", "TeX Gyre Bonum:Bold Italic", h * 0.13, W, w * 0.78)
    words(im, (w * 0.5, h * 0.33), "TOILET TISSUE", "Fira Sans:ExtraBold", h * 0.065, (250, 214, 90), w * 0.7)
    flash(im, w * 0.78, h * 0.60, w * 0.15, "4", "ROLLS")
    words(im, (w * 0.34, h * 0.52), "soft, white, two-ply", "Gelasio:Italic", h * 0.06, (30, 60, 120), w * 0.56)
    barcode(im, w * 0.07, h * 0.78, w * 0.28, h * 0.15, 61)
    return im


def bread(n):
    im, w, h = canvas(n, (246, 240, 224), (236, 226, 200))
    d = ImageDraw.Draw(im)
    for i in range(20):                                                     # the waxed wrapper's gingham band
        for j in range(5):
            if (i + j) % 2 == 0:
                d.rectangle((w * i / 20, h * (0.70 + 0.06 * j), w * (i + 1) / 20, h * (0.76 + 0.06 * j)), fill=(196, 40, 40) if j % 2 else (220, 110, 100))
    words(im, (w * 0.40, h * 0.22), "Oldfield's", "TeX Gyre Bonum:Bold Italic", h * 0.26, (170, 24, 28), w * 0.60)
    words(im, (w * 0.40, h * 0.50), "THICK SLICED WHITE", "Fira Sans:Black", h * 0.15, (30, 40, 90), w * 0.64)
    words(im, (w * 0.86, h * 0.30), "800 g", "Fira Sans:Bold", h * 0.13, (30, 40, 90))
    words(im, (w * 0.86, h * 0.50), "£1.10", "Fira Sans:Black", h * 0.17, (170, 24, 28), w * 0.2)
    return im


def bag(n):
    kind = n.split("_")[0]
    a, b, ink = ((246, 240, 226), (234, 224, 200), (30, 60, 120)) if kind == "flour" else ((250, 250, 250), (226, 236, 246), (190, 30, 60))
    im, w, h = canvas(n, a, b)
    d = ImageDraw.Draw(im)
    if n.endswith("side"):
        d.rectangle((0, 0, w, h * 0.10), fill=ink)
        para(im, (w * 0.1, h * 0.15, w * 0.8, h * 0.35), ("Plain flour for cakes, pastry and thickening." if kind == "flour" else "Granulated sugar.", "Keep dry."), "Fira Sans:Medium", h * 0.030, ink)
        barcode(im, w * 0.15, h * 0.62, w * 0.7, h * 0.26, 71 + len(n))
        return im
    d.rectangle((0, 0, w, h * 0.10), fill=ink)
    d.rectangle((0, h * 0.90, w, h), fill=ink)
    if kind == "flour":
        x, y, r = w * 0.5, h * 0.66, w * 0.16                                # the mill
        d.polygon([(x - r * 0.8, y + r * 1.25), (x - r * 0.45, y - r * 0.6), (x + r * 0.45, y - r * 0.6), (x + r * 0.8, y + r * 1.25)], fill=ink)
        d.pieslice((x - r * 0.5, y - r * 1.05, x + r * 0.5, y - r * 0.1), 180, 360, fill=ink)
        for k in range(4):
            t = 0.5 + k * math.pi / 2
            ux, uy = math.cos(t), math.sin(t)
            d.polygon([(x, y - r * 0.6), (x + ux * r * 1.9 - uy * r * 0.2, y - r * 0.6 + uy * r * 1.9 + ux * r * 0.2), (x + ux * r * 1.9 + uy * r * 0.2, y - r * 0.6 + uy * r * 1.9 - ux * r * 0.2)], fill=(190, 150, 60))
        words(im, (w * 0.5, h * 0.21), "MILLER", "Gelasio:Bold", h * 0.10, ink, w * 0.84)
        words(im, (w * 0.5, h * 0.31), "& SONS", "Gelasio:Bold", h * 0.07, ink, w * 0.6)
        words(im, (w * 0.5, h * 0.42), "PLAIN FLOUR", "Fira Sans:Black", h * 0.075, (190, 40, 30), w * 0.84)
        words(im, (w * 0.5, h * 0.95), "1.5 kg", "Fira Sans:Bold", h * 0.045, W)
    else:
        words(im, (w * 0.5, h * 0.27), "Hollin", "TeX Gyre Bonum:Bold Italic", h * 0.17, ink, w * 0.84)
        words(im, (w * 0.5, h * 0.44), "GRANULATED", "Fira Sans:Black", h * 0.07, (30, 50, 110), w * 0.86)
        words(im, (w * 0.5, h * 0.54), "SUGAR", "Fira Sans:Black", h * 0.12, (30, 50, 110), w * 0.86)
        d.rounded_rectangle((w * 0.30, h * 0.63, w * 0.70, h * 0.84), 10, fill=(206, 224, 244))
        words(im, (w * 0.5, h * 0.735), "1 kg", "Fira Sans:Black", h * 0.10, ink, w * 0.36)
    return im


def pasta(n):
    im, w, h = canvas(n, (20, 60, 130), (12, 36, 90))
    tubes = pile(int(w * 0.80), int(h * 0.50), 240, h * 0.022, (2.4, 0.55, 0.55), [(236, 190, 90), (246, 210, 120), (220, 168, 66)], 8, 0.18, 0.4, (150, 100, 30))
    lay(im, tubes, (w * 0.10, h * 0.42), mask(tubes.size, lambda q: q.rounded_rectangle((0, 0, tubes.size[0] - 1, tubes.size[1] - 1), 60, fill=255)))
    words(im, (w * 0.5, h * 0.12), "Donatella", "TeX Gyre Bonum:Bold Italic", h * 0.085, W, w * 0.84)
    words(im, (w * 0.5, h * 0.22), "PENNE", "Archivo Black", h * 0.085, (250, 214, 90), w * 0.8)
    words(im, (w * 0.5, h * 0.31), "cooks in eleven minutes", "Fira Sans:Medium", h * 0.028, W, w * 0.8)
    words(im, (w * 0.5, h * 0.96), "500 g", "Fira Sans:Bold", h * 0.032, W)
    return im


def dogbiscuit(n):
    im, w, h = canvas(n, (226, 180, 60), (196, 130, 30))
    d = ImageDraw.Draw(im)
    d.rectangle((0, h * 0.10, w, h * 0.42), fill=(24, 70, 40))
    words(im, (w * 0.5, h * 0.21), "BOSUN", "Anton", h * 0.17, W, w * 0.84)
    words(im, (w * 0.5, h * 0.35), "MIXED BISCUITS FOR DOGS", "Fira Sans:Bold", h * 0.045, (246, 210, 90), w * 0.84)
    food = pile(w, int(h * 0.40), 150, h * 0.040, (1.6, 0.75, 0.40), [(176, 112, 50), (120, 60, 30), (206, 150, 80), (70, 40, 26)], 9, 0.08, 0.4, (90, 50, 20), bump=0.3)
    lay(im, food, (0, h * 0.50), mask(food.size, lambda q: q.ellipse((w * 0.04, 0, w * 0.96, h * 0.40), fill=255), 3))
    words(im, (w * 0.5, h * 0.95), "3 kg", "Fira Sans:Black", h * 0.05, (24, 70, 40))
    return im


# ------------------------------------------------------------------ labels
def label(n):
    if n == "squash":
        im, w, h = canvas(n, (250, 160, 30), (232, 104, 14))
        d = ImageDraw.Draw(im)
        for i, (x, y, r) in enumerate(((0.62, 0.52, 0.34), (0.74, 0.70, 0.24))):
            x, y, r = x * w, y * h, r * h
            d.ellipse((x - r, y - r, x + r, y + r), fill=(246, 138, 20))
            d.ellipse((x - r * 0.93, y - r * 0.93, x + r * 0.93, y + r * 0.93), fill=(255, 236, 200))
            for k in range(10):
                a0, a1 = k * 36 + 3, k * 36 + 33
                d.pieslice((x - r * 0.86, y - r * 0.86, x + r * 0.86, y + r * 0.86), a0, a1, fill=(252, 160, 40))
        words(im, (w * 0.40, h * 0.30), "HOLLIN", "Fira Sans:Black", h * 0.24, W, w * 0.26, shade=(4, 5, (150, 60, 10)))
        words(im, (w * 0.40, h * 0.53), "ORANGE", "Archivo Black", h * 0.19, (120, 40, 8), w * 0.26)
        words(im, (w * 0.40, h * 0.71), "SQUASH", "Archivo Black", h * 0.19, (120, 40, 8), w * 0.26)
        words(im, (w * 0.40, h * 0.88), "no added sugar   1 litre", "Fira Sans:Bold", h * 0.07, W, w * 0.26)
        back_of_tin(im, w, h, (90, 30, 6), (255, 220, 160), ("Dilute to taste: one part squash, four parts water.", "Water, orange juice from concentrate (10%), acid, sweeteners, preservative.", "Shake well."), 81)
        return im
    if n == "pop":
        im, w, h = canvas(n, (210, 232, 246), (90, 160, 210))
        for cx in (0.27, 0.74):
            words(im, (w * cx, h * 0.38), "Hollin Spring", "TeX Gyre Bonum:Bold Italic", h * 0.36, (20, 60, 130), w * 0.36)
            words(im, (w * cx, h * 0.74), "STILL WATER   500 ml", "Fira Sans:Bold", h * 0.18, W, w * 0.34)
        return im
    if n == "milk":
        im, w, h = canvas(n, (246, 250, 252), (226, 236, 244))
        d = ImageDraw.Draw(im)
        d.rectangle((0, h * 0.62, w, h * 0.84), fill=(20, 120, 70))
        words(im, (w * 0.5, h * 0.22), "LOW BANK", "Fira Sans:Black", h * 0.20, (20, 60, 120), w * 0.84)
        words(im, (w * 0.5, h * 0.44), "Dairy", "TeX Gyre Chorus", h * 0.26, (20, 60, 120), w * 0.6)
        words(im, (w * 0.5, h * 0.73), "SEMI-SKIMMED", "Fira Sans:Black", h * 0.13, W, w * 0.88)
        words(im, (w * 0.5, h * 0.92), "2 pints  1.136 litres", "Fira Sans:Medium", h * 0.09, K, w * 0.8)
        return im
    if n == "washup":
        im, w, h = canvas(n, (250, 226, 60), (150, 190, 40), 0.1)
        d = ImageDraw.Draw(im)
        d.ellipse((w * 0.10, h * 0.40, w * 0.90, h * 0.86), fill=(250, 214, 30), outline=(252, 246, 180), width=16)
        words(im, (w * 0.5, h * 0.14), "SQUEAK", "Archivo Black", h * 0.16, (20, 90, 50), w * 0.90)
        words(im, (w * 0.5, h * 0.28), "washing up liquid", "Fira Sans:Bold", h * 0.05, (20, 90, 50), w * 0.84)
        words(im, (w * 0.5, h * 0.63), "LEMON", "Fira Sans:Black", h * 0.12, (20, 90, 50), w * 0.66)
        words(im, (w * 0.5, h * 0.94), "500 ml", "Fira Sans:Bold", h * 0.05, W)
        return im
    if n == "bleach":
        im, w, h = canvas(n, (20, 60, 150), (10, 34, 100))
        d = ImageDraw.Draw(im)
        words(im, (w * 0.5, h * 0.15), "THICK", "Archivo Black", h * 0.13, W, w * 0.86)
        words(im, (w * 0.5, h * 0.29), "BLEACH", "Archivo Black", h * 0.15, (250, 220, 50), w * 0.88)
        words(im, (w * 0.5, h * 0.40), "kills what you cannot see", "Fira Sans:Medium", h * 0.04, W, w * 0.86)
        for i in range(2):                                                  # the two warning diamonds
            x, y, r = w * (0.30 + 0.40 * i), h * 0.60, w * 0.16
            d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=W, outline=(200, 30, 30), width=10)
            words(im, (x, y), "!" if i == 0 else "x", "Archivo Black", r * 1.1, K)
        para(im, (w * 0.08, h * 0.76, w * 0.84, h * 0.2), ("Do not mix with other cleaners: may release dangerous gases (chlorine). Keep locked up.",), "Liberation Sans", h * 0.030, W)
        return im
    if n == "jam":
        im, w, h = canvas(n, (246, 240, 224), (236, 226, 200))
        d = ImageDraw.Draw(im)
        for i in range(40):
            for j in range(4):
                if (i + j) % 2 == 0:
                    d.rectangle((w * i / 40, h * (0.04 * j), w * (i + 1) / 40, h * 0.04 * (j + 1)), fill=(110, 30, 80))
        words(im, (w * 0.5, h * 0.38), "Mrs Pargeter's", "TeX Gyre Chorus", h * 0.26, (70, 20, 50), w * 0.6)
        words(im, (w * 0.5, h * 0.64), "DAMSON JAM", "Gelasio:Bold", h * 0.22, (110, 30, 80), w * 0.56)
        words(im, (w * 0.5, h * 0.86), "454 g", "Gelasio", h * 0.12, (70, 20, 50))
        return im
    im, w, h = canvas(n, (244, 200, 60), (230, 150, 30))                     # the noodle pot
    d = ImageDraw.Draw(im)
    for c0 in (0.0, 0.5):
        d.ellipse((w * (c0 + 0.05), h * 0.06, w * (c0 + 0.45), h * 0.94), fill=(150, 24, 24))
        words(im, (w * (c0 + 0.25), h * 0.34), "NOODLE POT", "Archivo Black", h * 0.22, W, w * 0.34)
        words(im, (w * (c0 + 0.25), h * 0.60), "chicken & mushroom", "Fira Sans:Bold", h * 0.13, (250, 214, 90), w * 0.32)
        words(im, (w * (c0 + 0.25), h * 0.78), "just add boiling water", "Gelasio:Italic", h * 0.09, W, w * 0.26)
    return im


def bar(n):
    a, b, t, s, ink = {"bar_a": ((92, 26, 86), (56, 10, 56), "BRAMBLE", "milk chocolate and blackberry", (250, 220, 160)), "bar_b": ((226, 150, 30), (190, 100, 14), "NUT CRACKLE", "caramel, peanuts, chocolate", (70, 20, 10)),
                       "bar_c": ((20, 110, 90), (8, 66, 60), "MINT WHIRL", "dark chocolate, soft middle", (236, 246, 236))}[n]
    im, w, h = canvas(n, a, b, 0.6)
    d = ImageDraw.Draw(im)
    for x in (0.0, 0.965):
        for i in range(9):
            d.rectangle((w * x, h * i / 9, w * (x + 0.035), h * (i + 0.5) / 9), fill=mix(a, W, 0.25))
    words(im, (w * 0.5, h * 0.42), t, "Archivo Black", h * 0.52, ink, w * 0.80, shade=(4, 5, mix(b, K, 0.4)))
    words(im, (w * 0.5, h * 0.82), s, "Fira Sans:Bold", h * 0.17, ink, w * 0.7)
    return im


def lamb(n):
    im, w, h = canvas(n, (250, 250, 246), (240, 240, 234))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h * 0.24), fill=(150, 24, 28))
    words(im, (w * 0.5, h * 0.12), "J. TASKER & SON, BUTCHERS", "Fira Sans:Bold", h * 0.12, W, w * 0.92)
    words(im, (w * 0.05, h * 0.38), "Shoulder of lamb, bone in", "Fira Sans:Bold", h * 0.11, K, w * 0.9, anchor="lm")
    words(im, (w * 0.05, h * 0.55), "1.840 kg", "Liberation Mono:Bold", h * 0.13, K, anchor="lm")
    words(im, (w * 0.95, h * 0.55), "£11.20", "Liberation Mono:Bold", h * 0.17, K, anchor="rm")
    words(im, (w * 0.05, h * 0.70), "FROZEN 02 NOV   KEEP AT -18 C", "Liberation Mono", h * 0.075, K, anchor="lm")
    barcode(im, w * 0.30, h * 0.77, w * 0.65, h * 0.21, 91)
    return im


def lid(n):
    im, w, h = canvas(n, (178, 180, 180))
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    r = np.hypot(xx - w / 2, yy - h / 2) / (w / 2)
    a = np.arctan2(yy - h / 2, xx - w / 2)
    v = 176 + 16 * np.cos(2 * a + 0.8) + 5 * noise(h, w, 30, 3)
    rings = (0.95, 0.88, 0.74, 0.68, 0.62) if n == "canlid" else (0.95, 0.84)
    for q in rings:
        v += 34 * np.exp(-((r - q) / 0.018) ** 2) - 40 * np.exp(-((r - q + 0.030) / 0.022) ** 2)
    if n == "poplid":                                                       # the ring pull
        m = np.asarray(mask((w, h), lambda d: (d.rounded_rectangle((w * 0.40, h * 0.44, w * 0.60, h * 0.80), 30, fill=255), d.ellipse((w * 0.44, h * 0.60, w * 0.56, h * 0.75), fill=0)), 3)).astype(F) / 255
        v = v * (1 - 0.55 * np.clip(np.roll(m, 8, 0) - m, 0, 1)) + 34 * m
        v -= 46 * np.exp(-((np.hypot((xx - w * 0.5) / w * 2.6, (yy - h * 0.30) / h * 3.4) - 0.40) / 0.035) ** 2)
    v = np.where(r > 1.0, 150, v)
    return Image.fromarray(np.clip(np.dstack([v, v * 1.0, v * 0.985]), 0, 255).astype(np.uint8))


def case(n):
    im, w, h = canvas(n, (176, 132, 84), (164, 120, 74))
    a = np.asarray(im).astype(F)
    a += noise(h, w, 60, len(n))[..., None] * 6 + noise(h, w, 4, 5, 2)[..., None] * 4
    a += (np.sin(np.arange(w) * 6.283 / (0.6 * C.GOODS_SCALE * S)) * 3.0)[None, :, None]                    # the flutes show through
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    ink = {"case_crisps": (150, 30, 28), "case_tins": (24, 74, 78), "case_loo": (40, 60, 120)}[n]
    ink = mix(ink, (176, 132, 84), 0.18)
    top, sub, qty = {"case_crisps": ("Pickerill's", "POTATO CRISPS", "48 x 32.5 g"), "case_tins": ("HARBOTTLE'S", "BAKED BEANS", "24 x 415 g"), "case_loo": ("Featherfold", "TOILET TISSUE", "12 x 4 ROLLS")}[n]
    words(im, (w * 0.46, h * 0.32), top, "TeX Gyre Bonum:Bold Italic" if top[1].islower() else "Gelasio:Bold", h * 0.24, ink, w * 0.76)
    words(im, (w * 0.46, h * 0.56), sub, "Fira Sans:ExtraBold", h * 0.12, ink, w * 0.7)
    words(im, (w * 0.46, h * 0.73), qty, "Fira Sans:Bold", h * 0.085, ink, w * 0.6)
    for i in range(2):                                                      # this way up
        x, y, r = w * (0.87 + 0.065 * i), h * 0.20, h * 0.10
        d.polygon([(x - r * 0.5, y), (x, y - r * 0.8), (x + r * 0.5, y), (x + r * 0.2, y), (x + r * 0.2, y + r * 0.8), (x - r * 0.2, y + r * 0.8), (x - r * 0.2, y)], fill=ink)
    d.line((w * 0.82, h * 0.325, w * 0.985, h * 0.325), fill=ink, width=6)
    barcode(im, w * 0.80, h * 0.72, w * 0.17, h * 0.18, 95)
    words(im, (w * 0.05, h * 0.92), "OKAFOR  LOW BANK  14/11", "Liberation Mono:Bold", h * 0.05, (50, 44, 40), anchor="lm")
    return im


PAINTER = {"beans": beans, "soup": soup, "peaches": peaches, "rice": rice, "dogfood": dogfood, "custard": custard, "cola": drink, "ginger": drink, "lemonade": drink, "tea": tea, "flakes": cereal, "wheat": cereal, "powder": powder, "matches": matches, "eggs": eggs,
           "sardines": sardines, "fingers": fingers, "icelid": ice, "iceside": ice, "peas": peas, "crisps": crisps, "digestive": biscuits, "custardcream": biscuits, "loo": loo, "bread": bread, "flour": bag, "sugar": bag, "pasta": pasta, "dogbiscuit": dogbiscuit,
           "squash": label, "pop": label, "milk": label, "washup": label, "bleach": label, "jam": label, "noodle": label, "bar": bar, "lamb": lamb, "canlid": lid, "poplid": lid, "case": case}
SHINY = ("crisps", "peas", "bread", "loo", "pasta", "cola", "ginger", "lemonade", "bar", "pop", "milk", "washup", "bleach", "digestive", "custardcream", "beans", "soup", "peaches", "rice", "dogfood")


def paint(n):
    p = PAINTER.get(n) or PAINTER[n.split("_")[0]]
    _, _, w, h = C.cell(n)
    im = p(n).resize((w, h), Image.LANCZOS)
    k = n.split("_")[0]
    out = aged(im, sum(ord(c) * (i + 3) for i, c in enumerate(n)), 0.10 if k in ("canlid", "poplid") else 0.26 if k in SHINY else 0.40, 0.0 if "lid" in k else 0.09)
    if k in SHINY:                                                          # film and varnish are smoother than card
        a = np.asarray(out).copy()
        a[..., 3] = np.clip(a[..., 3].astype(int) - 38, 0, 255)
        out = Image.fromarray(a, "RGBA")
    return out


def atlas(cells, painter, out, base=(120, 112, 100)):
    im = np.zeros((C.PX, C.PX, 4), np.uint8) + np.array((*base, 128), np.uint8)
    for n, (x, y, w, h) in cells.items():
        a = np.asarray(painter(n))
        p = C.PAD
        q = np.pad(a, ((p, p), (p, p), (0, 0)), mode="edge")                # the edge runs on, so that the small mips do not bleed
        im[y - p:y + h + p, x - p:x + w + p] = q[:min(C.PX, y + h + p) - y + p, :min(C.PX, x + w + p) - x + p]
    Image.fromarray(im, "RGBA").save(out, compress_level=4)


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "export", "shop", "tex")
    os.makedirs(root, exist_ok=True)
    if len(sys.argv) > 2:
        for q in sys.argv[2:]:
            paint(q).convert("RGB").save(os.path.join(root, "_%s.png" % q))
    else:
        atlas(C.GOODS_CELLS, paint, os.path.join(root, "T_Shop_Goods_BC.png"))
        print("T_Shop_Goods_BC.png")
