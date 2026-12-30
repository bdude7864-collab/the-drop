"""THE DROP - what is printed on the goods in Low Bank's shop windows: packs, bottle labels, paint tins, show cards, price tickets, book covers.

    python3 blender/td_front_goods.py [out.png]                     (on the Linux side; needs Pillow, numpy and its fonts)

Writes export/fronts/T_Front_Goods.png, 4096 x 4096. td_front_displays.py puts the cells on its boxes, bottles and tins and imports uv() for them;
that part needs none of the libraries. Every maker and every title is invented; the medicines carry their generic names.
"""
import math
import os
import random
import subprocess
import sys

PX = 4096
W, K, R_, G_, B_, T_, N_, O_ = (246, 246, 244), (26, 27, 30), (190, 26, 34), (0, 112, 84), (22, 70, 150), (0, 138, 160), (24, 34, 70), (236, 116, 30)
# name: (kind, wide cm, high cm, arguments of its painter)
PACKS = {
    "para": ("med", 9.5, 5.8, ("Paracetamol", "500 mg tablets", "16", B_, "block")), "ibu": ("med", 9.5, 5.8, ("Ibuprofen", "200 mg coated", "16", R_, "block")),
    "flu": ("med", 12, 8.5, ("Cold & Flu", "Hot lemon sachets", "10", (228, 150, 10), "sun")), "lozenge": ("med", 9, 7, ("Throat Drops", "Honey and lemon", "24", O_, "wave")),
    "chesty": ("med", 6.5, 14, ("Chesty Cough", "Mixture", "200 ml", (128, 24, 40), "wave")), "dry": ("med", 6.5, 14, ("Dry Cough", "Linctus", "200 ml", G_, "wave")),
    "nasal": ("med", 5, 10.5, ("Nasal Spray", "Clears in minutes", "15 ml", T_, "block")), "antacid": ("med", 11, 6.5, ("Indigestion", "Peppermint tablets", "48", G_, "block")),
    "hay": ("med", 9.5, 5.8, ("Hayfever", "One a day", "30", (92, 150, 40), "sun")), "aspirin": ("med", 8, 5, ("Aspirin", "75 mg", "28", N_, "block")),
    "codliver": ("med", 9, 13, ("Cod Liver Oil", "High strength", "90", (222, 160, 20), "sun")), "vitc": ("med", 7, 12, ("Vitamin C", "1000 mg, orange", "20", O_, "sun")),
    "plasters": ("med", 12, 9, ("Plasters", "Washproof, assorted", "40", (206, 60, 50), "strip")), "bandage": ("med", 9, 9, ("Crepe Bandage", "7.5 cm x 4.5 m", "1", B_, "strip")),
    "thermo": ("med", 6, 18, ("Thermometer", "Digital, 10 seconds", "1", T_, "block")), "firstaid": ("med", 24, 18, ("First Aid Kit", "For home and car", "62 pieces", G_, "cross")),
    "eye": ("med", 5, 11, ("Eye Drops", "Dry eyes", "10 ml", (60, 120, 190), "wave")), "travel": ("med", 9.5, 6, ("Travel Tablets", "Ginger", "24", (160, 110, 40), "block")),
    "paste": ("toil", 19, 5, ("Freshmint", "TOOTHPASTE  100 ml", (240, 246, 250), (0, 104, 170), "wave")), "paste2": ("toil", 19, 5, ("Total White", "TOOTHPASTE  75 ml", (200, 20, 40), (250, 250, 250), "wave")),
    "brush": ("toil", 5, 21, ("Medium", "TOOTHBRUSH", (235, 245, 250), (30, 150, 190), "tall")), "hair1": ("toil", 9, 17, ("5.3 Chestnut", "PERMANENT COLOUR", (92, 40, 22), (190, 120, 74), "hair")),
    "hair2": ("toil", 9, 17, ("9.1 Ash Blonde", "PERMANENT COLOUR", (236, 224, 200), (150, 116, 76), "hair")), "hair3": ("toil", 9, 17, ("1.0 Black", "PERMANENT COLOUR", (16, 15, 20), (86, 84, 104), "hair")),
    "soap": ("toil", 10, 6.5, ("Lavender", "THREE SOAPS", (232, 224, 240), (140, 112, 172), "leaf")), "cream": ("toil", 8, 8, ("Hand Cream", "DRY SKIN  75 ml", (250, 244, 236), (222, 150, 140), "leaf")),
    "nappies": ("toil", 30, 24, ("Little Steps", "NAPPIES  SIZE 3   46", (250, 252, 254), (120, 190, 214), "dots")), "wipes": ("toil", 20, 10, ("Baby Wipes", "FRAGRANCE FREE   64", (238, 248, 244), (120, 196, 170), "dots")),
    "cotton": ("toil", 18, 20, ("Cotton Wool", "PLEATS  200 g", (252, 252, 252), (90, 130, 196), "dots")), "tissues": ("toil", 22, 11, ("Man-Size", "TISSUES  100", (236, 240, 246), (60, 92, 150), "wave")),
    "bath": ("toil", 12, 16, ("Sea Salts", "FOR THE BATH  1 kg", (214, 236, 240), (30, 128, 150), "wave")), "razor": ("toil", 12, 18, ("Smooth Five", "RAZOR + 2 BLADES", (18, 22, 34), (40, 96, 150), "tall")),
    "gift_red": ("gift", 26, 20, ("Winter Berries", "BATH & BODY GIFT SET", (120, 14, 24), (230, 196, 120))), "gift_navy": ("gift", 24, 24, ("For Him", "SHAVE SET, FOUR PIECES", (18, 28, 56), (206, 210, 216))),
    "gift_green": ("gift", 28, 18, ("Pine & Cedar", "CANDLE AND DIFFUSER", (14, 58, 42), (226, 190, 104))), "gift_cream": ("gift", 22, 22, ("Rose Petal", "HAND CARE TRIO", (238, 224, 214), (176, 92, 96))),
    "gift_black": ("gift", 12, 14, ("NOCTURNE", "EAU DE TOILETTE", (14, 14, 18), (214, 176, 96))), "gift_lilac": ("gift", 20, 26, ("Sweet Dreams", "SLEEP GIFT BOX", (92, 72, 128), (238, 224, 240))),
    "gift_white": ("gift", 11, 13, ("Linen", "EAU DE PARFUM", (244, 242, 238), (150, 126, 84))), "gift_pink": ("gift", 24, 18, ("Pamper Night", "TEN PIECE SET", (206, 96, 122), (252, 236, 226))),
    # the ironmonger's boxes
    "bulb": ("med", 7, 11, ("LED Bulb", "Warm white, 60 W", "E27", (236, 150, 20), "sun")), "fuse": ("med", 8, 11, ("Fuses", "3 A  5 A  13 A", "10", R_, "block")),
    "screws": ("med", 9, 6, ("Wood Screws", "4.0 x 40 mm", "200", (60, 66, 74), "block")), "plugs": ("med", 9, 6, ("Wall Plugs", "Brown, 7 mm", "100", (120, 72, 40), "block")),
    "filler": ("med", 12, 19, ("Filler", "Interior, ready in an hour", "1 kg", (30, 96, 168), "block")), "grout": ("med", 13, 19, ("Tile Grout", "Mould resisting", "1.5 kg", (0, 130, 130), "wave")),
    "mouse": ("med", 11, 14, ("Mouse Traps", "Wooden, twin pack", "2", (180, 40, 30), "block")), "tape": ("med", 10, 12, ("Draught Strip", "5 m, self-adhesive", "1", (40, 120, 70), "wave")),
    "battery": ("med", 9, 12, ("Batteries", "AA alkaline", "8", (200, 130, 20), "block")), "torch": ("med", 13, 20, ("Torch", "LED, batteries included", "1", (24, 28, 34), "sun")),
    "alarm": ("med", 14, 17, ("CO Alarm", "Seven year sensor", "1", (200, 40, 40), "block")), "lock": ("med", 12, 16, ("Padlock", "50 mm, brass", "2 keys", (34, 60, 110), "block")),
    "heater": ("med", 26, 32, ("Fan Heater", "2 kW, two settings", "1", (30, 60, 104), "wave")), "kettle": ("med", 24, 26, ("Kettle", "1.7 litres", "1", (170, 34, 40), "wave")),
    "rat": ("med", 12, 18, ("Rat Blocks", "Keep from children", "10", (214, 170, 20), "block")), "glue": ("med", 7, 16, ("Wood Glue", "Weatherproof", "500 ml", (150, 40, 30), "wave")),
}
LABELS = {
    "shampoo": ("label", ("Nettle", "SHAMPOO", (226, 238, 220), (40, 92, 50))), "condition": ("label", ("Almond", "CONDITIONER", (246, 236, 222), (138, 88, 52))), "bodywash": ("label", ("Sea Mist", "BODY WASH", (216, 236, 244), (24, 98, 140))),
    "handwash": ("label", ("Aloe", "HAND WASH", (238, 246, 236), (52, 128, 84))), "mouthwash": ("label", ("Coolmint", "MOUTHWASH", (220, 244, 244), (0, 120, 140))), "vitamins": ("label", ("Multivitamin", "90 TABLETS", (250, 246, 238), (200, 84, 20))),
    "zinc": ("label", ("Zinc", "60 TABLETS", (246, 248, 250), (60, 84, 140))), "iron": ("label", ("Iron", "30 TABLETS", (250, 240, 240), (150, 30, 40))), "talc": ("label", ("Violet", "TALC", (240, 232, 246), (110, 70, 140))),
    "sun": ("label", ("Factor 30", "SUN LOTION", (255, 226, 130), (190, 80, 10))), "disinf": ("label", ("Pine", "DISINFECTANT", (224, 240, 214), (30, 90, 40))), "bleach": ("label", ("Thick Bleach", "750 ml", (240, 246, 250), (20, 70, 150))),
    "white": ("tin", ("Brilliant White", "GLOSS  2.5 L", (240, 240, 236))), "magnolia": ("tin", ("Magnolia", "MATT EMULSION  2.5 L", (236, 222, 196))), "sage": ("tin", ("Old Sage", "EGGSHELL  750 ml", (128, 144, 116))),
    "navyt": ("tin", ("Harbour Blue", "GLOSS  750 ml", (28, 52, 92))), "redt": ("tin", ("Pillar Red", "GLOSS  750 ml", (150, 20, 24))), "greyt": ("tin", ("Pale Slate", "MATT EMULSION  5 L", (150, 156, 160))),
    "blackt": ("tin", ("Black", "METAL PAINT  750 ml", (22, 22, 24))), "oak": ("tin", ("Medium Oak", "WOODSTAIN  750 ml", (134, 84, 40))), "terra": ("tin", ("Terracotta", "MASONRY  5 L", (168, 88, 58))), "greent": ("tin", ("Shed Green", "FENCE CARE  5 L", (44, 84, 56))),
    "undercoat": ("tin", ("Undercoat", "GREY  750 ml", (128, 130, 132))), "varnish": ("tin", ("Yacht Varnish", "CLEAR GLOSS  1 L", (190, 130, 50))),
    "salt": ("sack", ("ROCK SALT", "De-icing, 10 kg", (228, 232, 236), (30, 74, 150))), "cement": ("sack", ("CEMENT", "General purpose, 25 kg", (196, 192, 184), (170, 30, 30))), "compost": ("sack", ("COMPOST", "Peat free, 40 litres", (40, 84, 44), (244, 236, 200))),
    "coal": ("sack", ("SMOKELESS", "Fuel, 10 kg", (24, 24, 26), (236, 120, 30))), "sand": ("sack", ("SHARP SAND", "25 kg", (226, 206, 160), (90, 60, 30))), "seed": ("sack", ("WILD BIRD SEED", "12.75 kg", (236, 214, 150), (60, 100, 50))),
    "flour": ("label", ("Strong White", "BREAD FLOUR", (240, 232, 214), (150, 40, 34))), "jam": ("label", ("Damson", "JAM", (246, 240, 224), (92, 26, 60))), "honey": ("label", ("Heather", "HONEY", (250, 238, 200), (140, 84, 12))), "chutney": ("label", ("Plum", "CHUTNEY", (244, 236, 220), (110, 40, 30))),
}
CARDS = {
    "c_flu": (("FLU", "JABS"), "Walk in today. No appointment.", (0, 104, 92), W), "c_photo": (("PASSPORT", "PHOTOS"), "Four in four minutes", (24, 66, 140), W), "c_script": (("PRESCRIPTIONS",), "Collected from your surgery and delivered to your door, free", W, (0, 104, 92)),
    "c_gift": (("CHRISTMAS", "GIFTS"), "Three for the price of two", (140, 14, 26), (250, 226, 160)), "c_bp": (("BLOOD", "PRESSURE"), "Checked here in five minutes. Ask inside.", (244, 246, 248), (180, 30, 40)),
    "c_pies": (("MINCE", "PIES"), "Six for 2.75, made upstairs", (122, 16, 28), (250, 232, 180)), "c_order": (("ORDER YOUR", "BREAD FOR", "CHRISTMAS"), "Last orders Tuesday noon", (22, 60, 44), (246, 236, 206)),
    "c_barber": (("DRY CUT  10", "SKIN FADE  14", "BEARD  7", "UNDER 12  8", "OVER 65  7.50"), "Walk-ins welcome. Cash only, sorry.", (22, 24, 30), (240, 234, 216)),
    "c_keys": (("KEYS", "CUT"), "While you wait", (232, 178, 24), K), "c_boiler": (("NO HEATING?",), "Fan heaters in stock from 18.99", (200, 34, 30), W), "c_salt": (("ROCK SALT",), "10 kg  6.50   two for 12", (236, 200, 40), K),
    "c_sale": (("SALE",), "Everything must go", (200, 24, 30), W), "c_poster1": (("CAROLS BY", "THE RIVER"), "Low Bank, Thursday, six o'clock. Bring a torch.", (18, 34, 70), (248, 230, 170)), "c_poster2": (("LOST", "CAT"), "Tabby, white bib, answers to Biscuit", (248, 246, 238), K),
    "c_poster3": (("JUMBLE", "SALE"), "St Bride's Hall, Saturday from ten", (246, 222, 90), (120, 20, 60)), "c_open": (("OPEN",), "Come in", (14, 60, 130), W),
}
TICKETS = ["1.80", "2.20", "95p", "6 for 2.50", "1.25", "3.40", "2 for 3.00", "4.99", "85p", "1.10", "12.50", "7.95", "2.75", "3 for 2", "5.50", "9.99", "1.60 each", "65p", "14.00", "2.95", "75p", "4.25", "19.99", "10 for 1.00", "3.20", "1.45", "8.50", "2.40",
           "6.75", "55p", "24.99", "1.95"]
BOOKS = [("The Salt Road", "M. Ferrar"), ("Winter Harbour", "Ada Quill"), ("Nine Bridges", "T. Oduya"), ("A Quiet Tide", "R. Penhale"), ("The Glass Orchard", "Ines Vale"), ("Low Water", "J. Marr"), ("Smoke & Slate", "Conor Reeve"), ("The Lamplighter", "E. Doyle"),
         ("Bread, Simply", "Nora Finch"), ("Birds of the Estuary", "P. Hallam"), ("The Seventh Stair", "L. Crane"), ("Northern Kitchens", "Wen Abbott"), ("Letters to Mara", "S. Iveson"), ("Stone & Mortar", "G. Whitlock"), ("The Long Field", "Bea Sorrell"), ("Midnight Ferry", "D. Okoro"),
         ("Maps of Nowhere", "Theo Lund"), ("The Widow's Clock", "H. Marsh"), ("Allotment Year", "Joan Pike"), ("Blue Hour", "K. Asante"), ("River Songs", "Iris Moor"), ("The Paper Boat", "A. Linden"), ("Under the Eaves", "F. Garrick"), ("Old Railways", "C. Stroud"),
         ("The Tin Soldier's Son", "V. Amery"), ("Tea at Five", "Ruth Calder"), ("Black Ice", "N. Voss"), ("The Beekeeper", "Orla Kean"), ("Short Days", "W. Thorne"), ("Knots & Ropes", "B. Sayer"), ("Saltmarsh", "G. Ellery"), ("The Last Tram", "Milo Hart")]


def _cells():
    c = {}
    for i, k in enumerate(PACKS):                                    # 64 packs of 256 px, top left
        c[k] = (256 * (i % 8), 256 * (i // 8), 256, 256)
    for i, k in enumerate(LABELS):                                   # labels, top right
        c[k] = (2048 + 256 * (i % 8), 256 * (i // 8), 256, 256)
    for i, k in enumerate(CARDS):                                    # 16 cards, 340 x 480, two rows of six and one of four
        c[k] = (341 * (i % 6), 2048 + 480 * (i // 6), 340, 480)
    for i in range(len(TICKETS)):                                    # price tickets
        c["t%d" % i] = (256 * (i % 8), 2048 + 1440 + 128 * (i // 8), 256, 128)
    for i in range(len(BOOKS)):                                      # book covers
        c["b%d" % i] = (2048 + 256 * (i % 8), 2048 + 384 * (i // 8), 256, 384)
    return c


CELLS = _cells()


def uv(name):
    """(u0, v0, u1, v1) of a cell; v runs up."""
    x, y, w, h = CELLS[name]
    p = 1.5
    return ((x + p) / PX, 1.0 - (y + h - p) / PX, (x + w - p) / PX, 1.0 - (y + p) / PX)


def size(name):
    """How wide and high the pack is, in metres."""
    return PACKS[name][1] / 100.0, PACKS[name][2] / 100.0


def colour(name):
    """The colour of a pack's sides, linear."""
    kind, _, _, a = PACKS[name]
    c = a[2] if kind != "med" else ((240, 240, 238) if a[4] in ("block", "wave", "strip") else a[3])
    return tuple((v / 255.0) ** 2.2 for v in c)


def draw(out):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    F = np.float32
    rnd = random.Random(5)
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

    def mix(a, b, t):
        return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

    def lum(c):
        return (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255.0

    def grad(w, h, a, b, ang=0.0, power=1.0):
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        t = np.clip((yy / h) * math.cos(ang) + (xx / w) * math.sin(ang), 0, 1)[..., None] ** power
        return Image.fromarray((np.array(a, F) * (1 - t) + np.array(b, F) * t).astype(np.uint8))

    def glow(im, x, y, r, col, a):
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).ellipse((x - r, y - r, x + r, y + r), fill=int(255 * a))
        im.paste(tuple(col), (0, 0), m.filter(ImageFilter.GaussianBlur(r * 0.35)))

    def wave(im, col, y0, amp, a=255, ph=0.0):
        w, h = im.size
        pts = [(x, y0 + amp * math.sin(ph + x / w * 5.2)) for x in range(0, w + 8, 8)]
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).polygon(pts + [(w + 8, h), (0, h)], fill=a)
        im.paste(tuple(col), (0, 0), m)

    def canvas(wc, hc, long=640):
        k = long / max(wc, hc)
        return max(80, int(wc * k)), max(80, int(hc * k))

    def lines(t, spec, px, w, n=3):
        """Words set in as many lines as they need, as large as they go."""
        words, f, rows = t.split(), None, []
        while px > 8:
            f, rows, cur = font(spec, px), [], ""
            for q in words:
                if cur and wide(cur + " " + q, f) > w:
                    rows.append(cur)
                    cur = q
                else:
                    cur = (cur + " " + q).strip()
            rows.append(cur)
            if len(rows) <= n and max(wide(r, f) for r in rows) <= w:
                return f, rows
            px -= 2
        return f, rows

    def med(wc, hc, name, sub, count, main, style):
        w, h = canvas(wc, hc)
        im = grad(w, h, (252, 252, 250), (234, 236, 236))
        d = ImageDraw.Draw(im)
        tall = h > w * 1.1
        dark = mix(main, (0, 0, 0), 0.25)
        x0, x1 = int(w * 0.07), int(w * 0.93)
        if style == "block":
            if tall:
                y = 0.46 if " " not in name or w / h > 0.95 else 0.62
                d.rectangle((0, 0, w, h * y), fill=main)
                d.rectangle((0, h * y, w, h * (y + 0.025)), fill=mix(main, W, 0.55))
            else:
                d.rectangle((0, 0, w * 0.24, h), fill=main)
                d.rectangle((w * 0.24, 0, w * 0.26, h), fill=mix(main, W, 0.55))
                cx, cy, r = w * 0.12, h * 0.5, h * 0.17                                       # a tablet with its break line
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=W)
                d.line((cx - r * 0.7, cy, cx + r * 0.7, cy), fill=mix(main, W, 0.4), width=max(2, h // 60))
                x0 = int(w * 0.31)
        elif style == "wave":
            wave(im, mix(main, W, 0.55), h * (0.58 if tall else 0.52), h * 0.05, ph=0.6)
            wave(im, main, h * (0.64 if tall else 0.60), h * 0.05)
        elif style == "sun":
            im = grad(w, h, mix(main, W, 0.72), main, 0.5)
            glow(im, w * 0.80, h * (0.70 if tall else 0.42), min(w, h) * 0.42, mix(main, (255, 255, 200), 0.75), 0.9)
            d = ImageDraw.Draw(im)
            r = min(w, h) * 0.17
            cx, cy = w * (0.70 if tall else 0.82), h * (0.72 if tall else 0.46)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mix(main, (255, 240, 120), 0.7), outline=W, width=max(2, int(r * 0.1)))
            for k in range(8 if name in ("Cold & Flu", "Vitamin C") else 0):                  # a slice of lemon
                a = k * math.pi / 4
                d.line((cx, cy, cx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a)), fill=(255, 252, 226), width=max(2, int(r * 0.06)))
        elif style == "strip":
            d.rectangle((0, h * 0.62, w, h), fill=main)
            for k in range(3):                                                                # plasters, laid across
                m = Image.new("L", im.size, 0)
                ImageDraw.Draw(m).rounded_rectangle((w * 0.12, h * (0.70 + 0.09 * k), w * 0.62, h * (0.76 + 0.09 * k)), h * 0.03, fill=255)
                im.paste((226, 184, 150), (0, 0), m)
                d.rectangle((w * 0.31, h * (0.70 + 0.09 * k), w * 0.43, h * (0.76 + 0.09 * k)), fill=(240, 208, 180))
        elif style == "cross":
            im = grad(w, h, main, dark)
            d = ImageDraw.Draw(im)
            c, r = (w * 0.76, h * 0.52), h * 0.24
            d.rectangle((c[0] - r, c[1] - r * 0.33, c[0] + r, c[1] + r * 0.33), fill=W)
            d.rectangle((c[0] - r * 0.33, c[1] - r, c[0] + r * 0.33, c[1] + r), fill=W)
        d = ImageDraw.Draw(im)
        white = style == "cross" or (style == "block" and tall)
        ink = W if white else dark
        f, rows = lines(name, "Fira Sans:ExtraBold", h * (0.20 if tall else 0.30), (x1 - x0) * (0.62 if style == "cross" else 1.0), 1 if style not in ("cross",) and not tall else 2)
        y = h * (0.10 if tall else 0.17)
        d.text((x0, h * 0.045), rnd.choice(("CORVAN", "OSTREL", "PENHALLOW", "LARKFIELD")), font=font("Fira Sans:SemiBold", h * (0.035 if tall else 0.075)), fill=mix(ink, main if white else W, 0.25))
        for r in rows:
            d.text((x0, y), r, font=f, fill=ink)
            y += f.size * 1.04
        fs = fit(sub, "Fira Sans:Medium", h * (0.075 if tall else 0.13), (x1 - x0) * (0.60 if style == "cross" else 1.0))
        d.text((x0, y + h * 0.02), sub, font=fs, fill=mix(ink, main, 0.12) if white else (70, 74, 80))
        low = lum(im.getpixel((int(w * 0.5), int(h * 0.92)))) < 0.6
        d.text((x1, h * 0.94), count, font=font("Fira Sans:Bold", h * (0.065 if tall else 0.15)), fill=W if low else dark, anchor="rs")
        for k in range(3):                                                                    # the small print
            q = h * (0.80 + 0.045 * k) if not tall else h * (0.88 + 0.022 * k)
            d.line((x0, q, x0 + (x1 - x0) * rnd.uniform(0.25, 0.42), q), fill=mix(W if low else (90, 94, 100), main, 0.35), width=max(1, h // 130))
        return im

    def toil(wc, hc, name, sub, a, b, motif):
        w, h = canvas(wc, hc)
        im = grad(w, h, a, b, 0.7 if motif != "tall" else 0.0)
        if motif == "wave":
            wave(im, mix(b, W, 0.5), h * 0.60, h * 0.10, 120)
            wave(im, b, h * 0.74, h * 0.10, 235, 0.8)
        elif motif == "hair":                                                                 # a lock of hair in the shade
            d = ImageDraw.Draw(im)
            for k in range(90):
                t = k / 90.0
                pts = [(w * (0.18 + 0.75 * t) + w * 0.10 * math.sin(y / h * 5.0 + 3.2 * t), y) for y in range(int(h * 0.36), int(h * 0.92), 8)]
                d.line(pts, fill=mix(mix(a, K, 0.3), mix(b, W, 0.25), max(0.0, 0.5 + 0.5 * math.sin(k * 0.7) * rnd.uniform(0.6, 1.0))), width=max(3, w // 60))
        elif motif == "leaf":
            for k in range(9):
                x, y, r, t = rnd.uniform(0.05, 0.95) * w, rnd.uniform(0.62, 1.0) * h, h * rnd.uniform(0.10, 0.20), rnd.uniform(0, 3.1)
                m = Image.new("L", im.size, 0)
                pts = [(x + r * math.cos(t) * math.cos(q) - r * 0.28 * math.sin(t) * math.sin(q), y + r * math.sin(t) * math.cos(q) + r * 0.28 * math.cos(t) * math.sin(q)) for q in [i * 0.35 for i in range(18)]]
                ImageDraw.Draw(m).polygon(pts, fill=190)
                im.paste(mix(b, rnd.choice((G_, W, (120, 60, 130))), 0.35), (0, 0), m)
        elif motif == "dots":
            d = ImageDraw.Draw(im)
            for k in range(16):
                x, y, r = rnd.uniform(0, w), rnd.uniform(0.50, 1.0) * h, min(w, h) * rnd.uniform(0.03, 0.10)
                d.ellipse((x - r, y - r, x + r, y + r), fill=mix(b, W, rnd.uniform(0.0, 0.6)))
        d = ImageDraw.Draw(im)
        tall, flat = h > w * 1.2, h < w * 0.4
        ink = mix(b, K, 0.45) if lum(im.getpixel((int(w * 0.3), int(h * 0.2)))) > 0.55 else W
        f, rows = lines(name, "Fira Sans:ExtraBold" if motif in ("wave", "tall") else "Fira Sans:Bold", h * (0.13 if tall else 0.42 if flat else 0.24), w * 0.88, 2 if tall else 1)
        y = h * (0.07 if tall else 0.10)
        for r in rows:
            d.text((w * 0.06, y), r, font=f, fill=ink)
            y += f.size * 1.02
        d.text((w * 0.06, y + h * 0.02), sub, font=fit(sub, "Fira Sans:SemiBold", h * (0.05 if tall else 0.16 if flat else 0.09), w * 0.86), fill=mix(ink, b if ink == W else W, 0.15))
        if rnd.random() < 0.35:
            r = min(w, h) * 0.17
            cx, cy = w - r * 1.25, h - r * 1.25
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 214, 40))
            d.text((cx, cy), rnd.choice(("NEW", "3 for 2", "2 for 5")), font=fit("3 for 2", "Fira Sans:Bold", r * 0.6, r * 1.6), fill=(150, 20, 30), anchor="mm")
        return im

    def gift(wc, hc, name, sub, base, foil):
        w, h = canvas(wc, hc)
        im = grad(w, h, mix(base, W, 0.10), mix(base, K, 0.22), 0.6)
        d = ImageDraw.Draw(im)
        for k in range(70):                                                                   # a scatter of small stars in the foil
            x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(1.0, 3.6)
            d.line((x - r * 2, y, x + r * 2, y), fill=mix(base, foil, 0.55), width=1)
            d.line((x, y - r * 2, x, y + r * 2), fill=mix(base, foil, 0.55), width=1)
        m = int(min(w, h) * 0.045)
        d.rectangle((m, m, w - m, h - m), outline=foil, width=max(2, m // 5))
        big = wc > 15
        if big:                                                                               # a ribbon down one side, with its bow
            x, rb, y = int(w * 0.80), int(w * 0.045), int(h * 0.30)
            im.paste(grad(rb * 2, h, mix(foil, W, 0.25), mix(foil, K, 0.15), 1.57), (x - rb, 0))
            d = ImageDraw.Draw(im)
            for q in (-1, 1):
                d.polygon([(x, y), (x + q * rb * 3.4, y - rb * 1.9), (x + q * rb * 3.6, y + rb * 1.5)], fill=mix(foil, K, 0.12 if q > 0 else 0.0))
                d.polygon([(x, y), (x + q * rb * 2.2, y + rb * 5.0), (x + q * rb * 1.0, y + rb * 5.6)], fill=mix(foil, K, 0.18))
            d.ellipse((x - rb, y - rb, x + rb, y + rb), fill=mix(foil, K, 0.08))
        cx, room = w * (0.42 if big else 0.5), w * (0.62 if big else 0.80)
        d.text((cx, h * 0.46), name, font=fit(name, "Cardo:Italic", h * 0.20, room), fill=foil, anchor="mm")
        d.line((cx - w * 0.12, h * 0.60, cx + w * 0.12, h * 0.60), fill=foil, width=2)
        d.text((cx, h * 0.68), sub, font=fit(sub, "Fira Sans:Medium", h * 0.055, room), fill=foil, anchor="mm")
        return im

    def label(name, sub, bg, ink):
        w = h = 512
        im = grad(w, h, mix(bg, W, 0.2), bg)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 26), fill=ink)
        d.rectangle((0, h - 60, w, h), fill=ink)
        d.rectangle((0, 36, w, 40), fill=ink)
        f, rows = lines(name, "Cardo:Bold", 120, w * 0.84, 2)
        y = 210 - (len(rows) - 1) * f.size * 0.5
        for r in rows:
            d.text((w / 2, y), r, font=f, fill=ink, anchor="mm")
            y += f.size * 0.98
        d.text((w / 2, 340), sub, font=fit(sub, "Fira Sans:SemiBold", 56, w * 0.8), fill=mix(ink, K, 0.3), anchor="mm")
        for k in range(3):
            d.line((w * 0.25, 392 + 14 * k, w * rnd.uniform(0.6, 0.75), 392 + 14 * k), fill=mix(ink, bg, 0.45), width=3)
        d.text((w / 2, h - 30), rnd.choice(("CORVAN", "LARKFIELD", "PENHALLOW")), font=font("Fira Sans:Bold", 34), fill=bg, anchor="mm")
        return im

    def tin(name, finish, col):
        w = h = 512
        im = Image.new("RGB", (w, h), (238, 236, 230))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 96), fill=(28, 34, 46))
        d.text((w / 2, 50), "HOLLIN PAINTS", font=font("Archivo Black", 46), fill=(240, 236, 224), anchor="mm")
        m = Image.new("L", im.size, 0)                                                         # a broad brush stroke in the tin's colour
        md = ImageDraw.Draw(m)
        for k in range(60):
            y = 130 + k * 3.4
            md.line((20 + rnd.uniform(0, 40), y, w - 20 - rnd.uniform(0, 60), y + rnd.uniform(-3, 3)), fill=255, width=5)
        im.paste(col, (0, 0), m)
        d.text((w / 2, 232), name, font=fit(name, "Fira Sans:ExtraBold", 74, w * 0.80), fill=K if lum(col) > 0.5 else W, anchor="mm")
        d.text((w / 2, 390), finish, font=fit(finish, "Fira Sans:Bold", 48, w * 0.86), fill=(28, 34, 46), anchor="mm")
        d.rectangle((0, 440, w, h), fill=mix(col, K, 0.12))
        return im

    def sack(name, sub, bg, ink):
        w = h = 512
        im = grad(w, h, mix(bg, W, 0.08), mix(bg, K, 0.10))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 70, w, 84), fill=ink)
        d.rectangle((0, 330, w, 344), fill=ink)
        f, rows = lines(name, "Anton", 150, w * 0.88, 2)
        y = 205 - (len(rows) - 1) * f.size * 0.52
        for r in rows:
            d.text((w / 2, y), r, font=f, fill=ink, anchor="mm")
            y += f.size * 1.04
        d.text((w / 2, 400), sub, font=fit(sub, "Fira Sans:Bold", 52, w * 0.86), fill=ink, anchor="mm")
        a = np.asarray(im).astype(F)                                                          # the creases of a full plastic sack
        g = np.asarray(Image.fromarray((np.random.default_rng(len(name)).random((9, 7)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(F) / 255.0
        a *= (0.80 + 0.36 * g)[..., None]
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))

    def card(rows, sub, bg, ink):
        w, h = 680, 960
        im = grad(w, h, mix(bg, W, 0.05), mix(bg, K, 0.06))
        d = ImageDraw.Draw(im)
        many = len(rows) > 3
        spec, big = ("Fira Sans:Bold", 80) if many else ("Anton", 260)
        px = min(fit(r, spec, big, w * 0.84).size for r in rows)
        f, y = font(spec, px), h * 0.10
        if many:
            d.text((w / 2, h * 0.05), "PRICES", font=font("Anton", 70), fill=(200, 40, 40), anchor="ma")
            y = h * 0.17
        for r in rows:
            if many:
                a, b = r.rsplit("  ", 1)
                d.text((w * 0.08, y), a, font=f, fill=ink)
                d.text((w * 0.92, y), b, font=f, fill=ink, anchor="ra")
                y += px * 1.42
            else:
                d.text((w / 2, y), r, font=f, fill=ink, anchor="ma")
                y += px * 1.22
        y = max(y + h * 0.03, h * 0.62 if not many else 0)
        fs, sr = lines(sub, "Fira Sans:Medium", 62, w * 0.84, 4)
        for r in sr:
            d.text((w / 2, y), r, font=fs, fill=ink, anchor="ma")
            y += fs.size * 1.22
        d.rectangle((18, 18, w - 19, h - 19), outline=mix(ink, bg, 0.35), width=5)
        return im

    def ticket(i, t):
        w, h, kind = 512, 256, i % 4
        bg, ink = ((250, 248, 240), (30, 30, 32)) if kind == 0 else ((250, 226, 60), (30, 30, 32)) if kind == 1 else ((28, 30, 32), (244, 240, 226)) if kind == 2 else ((250, 248, 240), (190, 24, 30))
        im = Image.new("RGB", (w, h), bg)
        d = ImageDraw.Draw(im)
        s = t if t[-1] == "p" or " " in t else chr(163) + t
        d.text((w / 2, h * 0.53), s, font=fit(s, "Comic Relief" if kind == 2 else "Fira Sans:ExtraBold", 170, w * 0.86), fill=ink, anchor="mm")
        d.rectangle((6, 6, w - 7, h - 7), outline=mix(ink, bg, 0.5), width=5)
        return im

    def book(i, title, author):
        w, h = 512, 768
        r = random.Random(100 + i)
        a, b = r.choice((((20, 44, 74), (214, 160, 80)), ((112, 28, 30), (238, 220, 190)), ((30, 74, 62), (236, 226, 200)), ((226, 214, 188), (150, 50, 36)), ((52, 44, 60), (206, 178, 196)), ((206, 176, 112), (40, 44, 60)),
                         ((150, 170, 176), (24, 36, 50)), ((18, 20, 26), (200, 60, 50)), ((236, 232, 222), (30, 90, 110)), ((120, 96, 66), (246, 236, 214))))
        im = grad(w, h, mix(a, W, 0.12), mix(a, K, 0.18))
        d = ImageDraw.Draw(im)
        k = i % 5
        if k == 0:                                                                            # hills or waves
            d.ellipse((w * 0.62, h * 0.36, w * 0.80, h * 0.48), fill=mix(b, W, 0.3))
            for q in range(5):
                wave(im, mix(a, b, 0.18 + 0.16 * q), h * (0.52 + 0.09 * q), h * 0.035, 255, q * 1.3)
        elif k == 1:                                                                          # rings
            for q in range(9, 0, -1):
                d.ellipse((w * (0.5 - 0.045 * q), h * 0.62 - w * 0.045 * q, w * (0.5 + 0.045 * q), h * 0.62 + w * 0.045 * q), outline=b, width=5)
        elif k == 2:                                                                          # a house at dusk
            d.polygon([(w * 0.28, h * 0.92), (w * 0.28, h * 0.60), (w * 0.5, h * 0.48), (w * 0.72, h * 0.60), (w * 0.72, h * 0.92)], fill=mix(a, K, 0.55))
            d.rectangle((w * 0.44, h * 0.66, w * 0.54, h * 0.74), fill=mix(b, (255, 220, 120), 0.6))
        elif k == 3:                                                                          # stripes
            for q in range(7):
                d.rectangle((0, h * (0.50 + 0.07 * q), w, h * (0.50 + 0.07 * q) + 10 + 3 * q), fill=mix(a, b, 0.35 + 0.08 * q))
        else:                                                                                 # a sprig
            d.line((w * 0.5, h * 0.95, w * 0.5, h * 0.50), fill=b, width=6)
            for q in range(12):
                y, s = h * (0.92 - 0.035 * q), -1 if q % 2 else 1
                d.ellipse((w * 0.5 + (0 if s > 0 else -w * 0.17), y - 14, w * 0.5 + (w * 0.17 if s > 0 else 0), y + 14), fill=mix(b, a, 0.12 * (q % 4)))
        f, rows = lines(title, r.choice(("Cardo:Bold", "Anton", "Fira Sans:ExtraBold", "Crimson Text:SemiBold")), 110, w * 0.86, 3)
        y = h * 0.07
        for q in rows:
            d.text((w / 2, y), q, font=f, fill=b if abs(lum(b) - lum(a)) > 0.25 else W, anchor="ma")
            y += f.size * 1.12
        d.text((w / 2, h * 0.945), author.upper(), font=fit(author.upper(), "Fira Sans:SemiBold", 40, w * 0.8), fill=mix(b, W, 0.2), anchor="mm")
        return im

    sheet = Image.new("RGB", (PX, PX), (90, 88, 84))
    todo = [(k, dict(med=med, toil=toil, gift=gift)[v[0]](v[1], v[2], *v[3])) for k, v in PACKS.items()]
    todo += [(k, dict(label=label, tin=tin, sack=sack)[v[0]](*v[1])) for k, v in LABELS.items()]
    todo += [(k, card(*v)) for k, v in CARDS.items()]
    todo += [("t%d" % i, ticket(i, t)) for i, t in enumerate(TICKETS)]
    todo += [("b%d" % i, book(i, *t)) for i, t in enumerate(BOOKS)]
    for k, im in todo:
        x, y, w, h = CELLS[k]
        sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y))
    sheet.save(out, compress_level=6)
    print("goods", len(todo), out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    draw(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "export", "fronts", "T_Front_Goods.png"))
