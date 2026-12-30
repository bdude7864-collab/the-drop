"""THE DROP - the newsagent's stock: forty magazine covers and eight front pages, drawn with Pillow, numpy and OpenCV.

    python3 blender/td_front_covers.py <folder with our own pictures> [out.png]        (on the Linux side; needs its fonts)

Writes export/fronts/T_Front_Covers.png, 4096 x 4096: 8 columns of 512 px; five rows of magazines (683 px, 210 x 280 mm) and one of newspapers
(681 px, the visible half of a tabloid, 290 x 386 mm). The titles and lines come from review/qwen/magazines.txt, read over and turned into
British spelling; every title is invented. The pictures are drawn here or taken from the game itself (the hole, the street, the engine).
td_front_kit.py and td_front_displays.py import cover_uv() for their quads; that needs none of the libraries.
"""
import math
import os
import random
import subprocess
import sys

PX, W, H, COLS = 4096, 512, 683, 8
MAGS = 40


def cover_uv(i):
    """(u0, v0, u1, v1) of magazine i (0..39) or, from 40 on, of newspaper i - 40; v runs up."""
    c, r = i % COLS, i // COLS
    y0, h = r * H, H if r < 5 else PX - 5 * H
    p = 2.0
    return ((c * W + p) / PX, 1.0 - (y0 + h - p) / PX, ((c + 1) * W - p) / PX, 1.0 - (y0 + p) / PX)


# title, kind, price, strapline, cover lines
M = [
    ("Tension Loops", "knit", "5.99", "THE KNITTER'S MONTHLY", ("Cable stitch without the headache", "Yarn that feels like wool", "Mistake? No, feature", "Cosy socks in three hours")),
    ("Hook & Line", "fish", "4.50", "COARSE ANGLING EVERY MONTH", ("Bream biting on the flat", "Tie a fly with your fingers", "Rain gear that actually works", "Where the perch hide")),
    ("Scale Zero", "rail", "6.25", "BRITISH OUTLINE MODELLING", ("Layout under the eaves", "Signal timing that makes sense", "Paint chips? Ignore them", "Narrow gauge for small rooms")),
    ("Crosswords & Co", "puzzle", "3.49", "148 PUZZLES", ("Sudoku for the slightly tired", "Word search with no theme", "Easy clues for bad days", "Win a kettle")),
    ("Channel Guide", "tv", "2.00", "7 DAYS OF TV", ("What's on this week", "Repeats you forgot you liked", "Weather at seven", "No spoilers, just times")),
    ("Simmer Slow", "pot", "5.75", "SLOW COOKER SPECIAL", ("Chicken that falls apart", "One pot, two hours", "Vegetables that don't turn to mush", "Dinner when you're busy")),
    ("Field & Farm", "tractor", "7.99", "MACHINERY, STOCK, LAND", ("Hydraulics that hold their pressure", "Mud gets under everything", "New model, same price", "Winter jobs for small plots")),
    ("Wheeled Home", "caravan", "6.50", "TOURING CARAVANS TESTED", ("An awning that stays put", "Heating for damp sites", "Levelling without the row", "Camper life, sort of")),
    ("Touchline View", "ball", "4.99", "THE NON-LEAGUE MONTHLY", ("Midfielders who pass the ball", "Tactics board, no chalk", "Substitutions that make sense", "Referees and their whistles")),
    ("Stitch By Stitch", "granny", "4.75", "CROCHET FOR EVERYONE", ("Granny squares that match", "Hook sizes explained", "A rabbit with no face", "Patterns for small hands")),
    ("Route One", "bus", "3.99", "BUSES, COACHES, DEPOTS", ("Timings that are nearly right", "Driver's seat, no view", "Stops with benches", "Late buses, early mornings")),
    ("Plot & Pot", "garden", "5.25", "ALLOTMENT AND BACK YARD", ("Mulch before the frost", "Tomatoes in a greenhouse", "Weeds that come back", "Bulbs for early spring")),
    ("Vow & Veil", "ring", "6.99", "YOUR WEDDING, PLANNED", ("A venue with decent parking", "Cake that isn't dry", "Dance floor size matters", "Budget tips for real life")),
    ("Case File", "crime", "4.99", "TRUE CRIME MONTHLY", ("Cold cases, warm coffee", "Witnesses who changed their minds", "Forensics without the drama", "Who left the gate open?")),
    ("Paw & Bone", "dog", "3.75", "DOGS, CATS AND THE REST", ("Cats that knock things off", "Dogs that need a walk", "Vet bills, sorted", "Treats that don't rot")),
    ("Byte & Cable", "chip", "4.50", "HOME COMPUTING", ("Router settings, finally clear", "Cloud storage for photos", "A keyboard that feels nice", "Updates you can skip")),
    ("Torque & Tyre", "car", "5.99", "USED CARS, HONESTLY", ("Oil changes: the honest interval", "Tyre pressure in winter", "Batteries that start in the cold", "Mileage that adds up")),
    ("Past & Present", "past", "6.25", "LOCAL HISTORY QUARTERLY", ("Local archives, open hours", "Letters from the war", "Maps that changed the city", "Objects from the 1970s")),
    ("Feather & Field", "bird", "4.99", "GARDEN BIRDS", ("Who sings at 4 am?", "Song thrush at dawn", "A feeder squirrels hate", "Birds that ignore you")),
    ("Tide & Salt", "sea", "5.50", "SEA ANGLING", ("Mackerel run off the pier", "Bait that stays on", "Wind from the east", "Catch and release, mostly")),
    ("Path & Pace", "hill", "4.25", "WALKS UNDER TEN MILES", ("Mud on the trails", "Boots for the rain", "Maps that match the land", "Twelve pubs with a fire")),
    ("Vital Signs", "apple", "5.75", "HEALTH, PLAINLY", ("Sleep that sticks", "Your knees, explained", "Doctor's advice, simplified", "Stress that eases off")),
    ("Soap Box", "soap", "3.99", "ALL YOUR SOAPS", ("Who's the new lover?", "Secrets in the attic", "Love triangle, again", "Next week's cliffhanger")),
    ("Comic Corner", "comic", "2.50", "FOR AGES 6 TO 60", ("The dog who saves the day", "Robot friend, no batteries", "Adventure in the park", "Laugh out loud, maybe")),
    ("Spun & Thread", "knit", "5.50", "YARN, NEEDLES, PATIENCE", ("A skein that unravels nicely", "Pattern for beginners", "Stitch markers that stay", "Wear it in public")),
    ("Cast & Catch", "fish", "4.75", "RIVER, LAKE AND CANAL", ("Lures that sink", "Line strength, tested", "Fish that spit the hook", "Quiet hours, loud splashes")),
    ("Rail & Road", "rail", "6.00", "MODELS IN EVERY GAUGE", ("Track cleaning, easy", "Signals: red or green?", "Points that don't stick", "Room for one more siding")),
    ("Word Play", "puzzle", "3.25", "THINK. SIGH. RUB OUT.", ("Anagrams with a twist", "Crosswords for experts", "Logic grids, no maths", "A puzzle for two people")),
    ("Screen Time", "tv", "1.75", "THE WEEK'S BEST VIEWING", ("Comedy at eight", "Drama with a twist", "Penguins, all of Sunday", "No adverts, just shows")),
    ("Pot & Pan", "pot", "5.25", "SUPPERS FOR FOUR", ("Stew that simmers low", "Beans, three ways", "Dinner for four, easy", "Leftovers that taste good")),
    ("Farm & Field", "tractor", "7.50", "FOR THE WORKING FARM", ("Plough depth, set right", "Tractors that pull hard", "Diesel for long days", "Repairs you can do")),
    ("Roam & Rest", "caravan", "6.25", "SITES, VANS, VIEWS", ("Sites with clean showers", "A bed that fits two", "A kitchen that works", "Travel without the stress")),
    ("Goal & Game", "ball", "4.75", "SATURDAY, THREE O'CLOCK", ("An attack that works", "A defence that holds", "The quiet playmaker", "Match day, clean sheets")),
    ("Loop & Knot", "granny", "4.50", "HOOKS AND YARN", ("Magic ring, done right", "Patterns for hats", "Stitches that don't gap", "Colour changes, clean")),
    ("Stop & Go", "bus", "3.75", "THE BUS SPOTTER'S FRIEND", ("Route change, temporary", "Ticket machine, working", "A bus that runs on time", "Stops with a shelter")),
    ("Soil & Stem", "garden", "5.00", "GROW YOUR OWN", ("Prune before winter", "Compost that breaks down", "Plants that survive frost", "A trowel that fits the hand")),
    ("Ring & Rose", "ring", "6.75", "BRIDES AND GUESTS", ("Flowers that last", "Music everyone knows", "Guests who arrive", "A day that goes well")),
    ("Whisker & Tail", "dog", "3.50", "CATS FIRST", ("The cat that purrs", "The dog that obeys", "A calm visit to the vet", "Pets that stay home")),
    ("Gear & Grip", "car", "5.75", "DRIVEN, NOT POLISHED", ("Gearboxes that shift", "Grip that holds", "Cars that just start", "The cheapest estate we found")),
    ("Then & Now", "past", "6.00", "OLD PHOTOGRAPHS, SAME STREETS", ("Then, it was different", "Now, it's familiar", "The street that moved", "Trams: where they went")),
]
# newspapers: title, headline lines, standfirst, picture, second story
N = [
    ("GRAYBRIDGE ECHO", ("HOLE OPENS IN", "HALLORAN ROAD"), "Half a block of flats hangs over a pit 150 metres deep", "a_hole", "Low Bank families spend second night in sports hall", (150, 24, 26)),
    ("GRAYBRIDGE COURIER", ("LOW BANK:", "WHO KNEW?"), "Cracks were measured at Halloran Court in January", "st1_court", "Carrick's: 'Our site is safe'", (20, 46, 92)),
    ("GRAYBRIDGE ECHO", ("CREWS WORK", "THROUGH THE NIGHT"), "Rope teams go down to the hanging flats", "e_engine", "Schools shut from the river to Wharf Street", (150, 24, 26)),
    ("NORTHSIDE POST", ("BRIDGE SHUT", "UNTIL FURTHER NOTICE"), "Tailbacks of three miles as engineers check the cables", "bridge_p2_wide", "Housing association finishes repairs on three blocks", (18, 70, 58)),
    ("GRAYBRIDGE ECHO", ("MORE HOMES", "CLEARED"), "Council tells another 212 people to pack a bag", "base_roofs", "Where to go, what to take: page 4", (150, 24, 26)),
    ("LOW BANK LOCAL", ("SHOPS STAY OPEN,", "JUST ABOUT"), "Bakery hands out rolls to the night shift", "st0_7", "Volunteers needed for the community garden", (92, 30, 88)),
    ("GRAYBRIDGE COURIER", ("'IT JUST WENT'",), "Neighbours describe four seconds that emptied a street", "st0_4", "Bin days change again: see page 11", (20, 46, 92)),
    ("NORTHSIDE POST", ("WHEN CAN WE", "GO HOME?"), "No date for 340 households, says the council", "base_east", "Rain until Friday, says the forecast", (18, 70, 58)),
]


def draw(src, out):
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    F = np.float32
    S = 2                                                   # drawn twice as large
    w, h = W * S, H * S
    cache = {}

    def font(spec, size):
        fam, _, sty = spec.partition(":")
        key = (spec, size)
        if key not in cache:
            path = subprocess.run(["fc-match", "-f", "%{file}", fam + (":style=" + sty if sty else "")], capture_output=True, text=True).stdout
            f = ImageFont.truetype(path, size)
            if "[wght]" in path or "Variable" in path:
                try:
                    f.set_variation_by_name(sty.split(" ")[0] if sty else "Regular")
                except Exception:  # noqa
                    pass
            cache[key] = f
        return cache[key]

    def width(t, f):
        b = f.getbbox(t)
        return b[2] - b[0]

    def fit(t, spec, size, wide):
        while size > 8 and width(t, font(spec, size)) > wide:
            size -= 2
        return font(spec, size)

    def text(im, xy, t, f, fill, anchor="la", shadow=None, stroke=0, stroke_fill=None):
        d = ImageDraw.Draw(im)
        if shadow:
            sh = Image.new("L", im.size, 0)
            ImageDraw.Draw(sh).text((xy[0] + 3, xy[1] + 4), t, font=f, fill=200, anchor=anchor)
            im.paste(shadow, (0, 0), sh.filter(ImageFilter.GaussianBlur(5)))
        d.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)

    def grad(c0, c1, power=1.0, angle=0.0):
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        t = (yy / h) * math.cos(angle) + (xx / w) * math.sin(angle)
        t = np.clip(t, 0, 1)[..., None] ** power
        return Image.fromarray((np.array(c0, F) * (1 - t) + np.array(c1, F) * t).clip(0, 255).astype(np.uint8))

    def noise(rng, sigma, size=None):
        a, b = size or (h, w)
        x = cv2.GaussianBlur(rng.standard_normal((a // 4 + 8, b // 4 + 8)).astype(F), (0, 0), max(sigma / 4.0, 0.5))
        x = cv2.resize(x, (b, a), interpolation=cv2.INTER_CUBIC)
        return (x - x.mean()) / x.std()

    def bokeh(im, rng, cols, n=26, r=(40, 150), a=70):
        for _ in range(n):
            l = Image.new("L", im.size, 0)
            q, x, y = rng.uniform(*r), rng.uniform(0, w), rng.uniform(0, h)
            ImageDraw.Draw(l).ellipse((x - q, y - q, x + q, y + q), fill=int(rng.uniform(0.4, 1.0) * a))
            im.paste(tuple(cols[int(rng.integers(len(cols)))]), (0, 0), l.filter(ImageFilter.GaussianBlur(q * 0.10)))
        return im

    def photo(name, box=(0, 0, 1, 1), sat=1.0, gain=1.0, tint=(1, 1, 1), blur=0.0, gamma=1.0):
        for e in (".png", ".jpg", "_diff_4k.jpg"):
            p = os.path.join(src, name + e)
            if os.path.exists(p):
                break
        im = Image.open(p).convert("RGB")
        x0, y0, x1, y1 = (box[0] * im.size[0], box[1] * im.size[1], box[2] * im.size[0], box[3] * im.size[1])
        # the largest piece of the cover's shape round the middle of the box
        bw, bh = x1 - x0, y1 - y0
        k = min(bw / w, bh / h)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        im = im.crop((int(cx - w * k / 2), int(cy - h * k / 2), int(cx + w * k / 2), int(cy + h * k / 2))).resize((w, h), Image.LANCZOS)
        a = np.asarray(im).astype(F) / 255.0
        g = a.mean(-1, keepdims=True)
        a = np.clip((g + (a - g) * sat) * gain * np.array(tint, F), 0, 1) ** gamma
        im = Image.fromarray((a * 255).astype(np.uint8))
        return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im

    def mask_of(fn):
        m = Image.new("L", (w, h), 0)
        fn(ImageDraw.Draw(m))
        return np.asarray(m).astype(F) / 255.0

    def relief(im, m, col, r=40.0, spec=0.35, light=(-0.5, -0.65, 0.58), amb=0.42, tex=None, shadow=(18, 26, 22, 0.45), rim=0.0):
        """Puts a rounded, lit thing on the picture: m its outline, col its colour (or a picture)."""
        d = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        t = np.clip(d / r, 0, 1)
        z = r * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
        if tex is not None:
            z = (z + tex).astype(F)
        z = cv2.GaussianBlur(z, (0, 0), 1.6)
        nx, ny = -cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8.0, -cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8.0
        q = 1.0 / np.sqrt(nx * nx + ny * ny + 1.0)
        L = np.array(light, F) / np.linalg.norm(light)
        df = np.clip((nx * L[0] + ny * L[1] + L[2]) * q, 0, 1)
        hv = L + np.array([0, 0, 1.0], F)
        hv /= np.linalg.norm(hv)
        sp = np.clip((nx * hv[0] + ny * hv[1] + hv[2]) * q, 0, 1) ** 38
        base = np.asarray(im).astype(F) / 255.0
        c = (np.asarray(col).astype(F) if isinstance(col, Image.Image) else np.array(col, F)[None, None, :]) / 255.0
        out_ = c * (amb + (1.12 - amb) * df[..., None]) + spec * sp[..., None] + rim * (1 - q)[..., None]
        sx, sy, sb, sa = shadow
        if sa > 0:
            sh = cv2.GaussianBlur(np.roll(np.roll(m, sy, 0), sx, 1), (0, 0), sb) * sa
            base = base * (1 - sh[..., None])
        a = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
        return Image.fromarray((np.clip(base * (1 - a) + out_ * a, 0, 1) * 255).astype(np.uint8))

    def ell(cx, cy, rx, ry=None):
        ry = ry or rx
        return lambda d: d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)

    def poly(pts):
        return lambda d: d.polygon([tuple(p) for p in pts], fill=255)

    def curve(pts, wide):
        return lambda d: (d.line([tuple(p) for p in pts], fill=255, width=int(wide), joint="curve"), [d.ellipse((x - wide / 2, y - wide / 2, x + wide / 2, y + wide / 2), fill=255) for x, y in (pts[0], pts[-1])])

    def both(*fs):
        return lambda d: [f(d) for f in fs]

    # ---------------------------------------------------------------- the pictures, one kind each; v is 0 or 1
    def knit(rng, v):
        t = ((0.95, 0.36, 0.46), (0.30, 0.72, 0.74))[v]
        a = np.asarray(photo(("jersey_melange", "bi_stretch")[v], ((0.30, 0.30, 0.52, 0.60), (0.3, 0.3, 0.42, 0.46))[v], 0.0, 1.35)).astype(F) / 255.0
        a = np.clip(a * 1.15, 0, 1) * np.array(t, F)
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        for k, (x, y, r, c) in enumerate((((330, 900, 210), (690, 830, 180), (560, 1080, 200))[q] + (c,) for q, c in enumerate(((246, 236, 214), (236, 170, 60), (60, 92, 128)) if v == 0 else ((230, 92, 70), (244, 240, 228), (240, 196, 60))))):
            yy, xx = np.mgrid[0:h, 0:w].astype(F)
            a0 = 0.6 + k * 0.9
            wind = 7.0 * np.sin(((xx - x) * math.cos(a0) + (yy - y) * math.sin(a0)) / 5.2 + ((xx - x) * math.sin(a0) - (yy - y) * math.cos(a0)) ** 2 / (r * 95.0))
            im = relief(im, mask_of(ell(x, y, r)), c, r * 0.95, 0.05, tex=wind)
        for (x0, y0, x1, y1) in ((180, 640, 640, 1240), (880, 620, 420, 1250)):
            im = relief(im, mask_of(both(curve(((x0, y0), (x1, y1)), 15), ell(x0, y0, 19))), (214, 190, 150) if v == 0 else (190, 60, 90), 8, 0.5, shadow=(10, 14, 8, 0.5))
        return im, "light"

    def fish(rng, v, sea=False):
        im = grad((36, 104, 116), (10, 36, 40), 0.8) if not sea else grad((120, 176, 206), (10, 60, 96), 0.7)
        a = np.asarray(im).astype(F)
        n = noise(rng, 60) * 0.5 + noise(rng, 18) * 0.25
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        rays = np.sin((xx - 0.3 * yy) / 60.0 + n * 1.2) * np.clip(1 - yy / h, 0, 1) * 14
        im = Image.fromarray(np.clip(a + (n * 9 + rays)[..., None], 0, 255).astype(np.uint8))
        ang, cx, cy, L, Hh = ((-0.18, 520, 820, 360, 165), (0.22, 510, 860, 370, 120))[v]
        s = np.linspace(-1, 1, 60)
        top = [(cx + L * q, cy - Hh * (1 - abs(q + 0.12) ** 2.4) * (1.0 if q < 0.5 else 1.0)) for q in s]
        bot = [(cx + L * q, cy + Hh * 0.82 * (1 - abs(q + 0.12) ** 2.6)) for q in s[::-1]]
        rot = lambda p: (cx + (p[0] - cx) * math.cos(ang) - (p[1] - cy) * math.sin(ang), cy + (p[0] - cx) * math.sin(ang) + (p[1] - cy) * math.cos(ang))
        fin = (96, 60, 44) if not sea else (40, 70, 96)
        tail = [(cx + L * 0.78, cy), (cx + L * 1.28, cy - Hh * 0.95), (cx + L * 1.12, cy), (cx + L * 1.28, cy + Hh * 0.95)]
        dors = [(cx - L * 0.15, cy - Hh * 0.9), (cx + L * 0.05, cy - Hh * 1.42), (cx + L * 0.5, cy - Hh * 0.55)]
        vent = [(cx - L * 0.05, cy + Hh * 0.7), (cx + L * 0.12, cy + Hh * 1.25), (cx + L * 0.3, cy + Hh * 0.55)]
        for f in (tail, dors, vent):
            im = relief(im, mask_of(poly([rot(p) for p in f])), fin, 26, 0.2)
        X, Y = (xx - cx) * math.cos(ang) + (yy - cy) * math.sin(ang), -(xx - cx) * math.sin(ang) + (yy - cy) * math.cos(ang)
        row = np.floor(Y / 17.0)
        sc = np.cos((X / 21.0 + 0.5 * (row % 2)) * 2 * np.pi) * 2.4 + np.cos(Y / 17.0 * 2 * np.pi) * 2.0
        body = np.zeros((h, w, 3), F)
        t = np.clip(Y / Hh * 0.5 + 0.5, 0, 1)[..., None]
        c0, c1 = ((96, 82, 40), (232, 214, 150)) if not sea else ((22, 78, 92), (236, 240, 238))
        body[:] = np.array(c0, F) * (1 - t) + np.array(c1, F) * t
        if sea:
            st = (np.sin(X / 15.0 + 2.2 * np.sin(Y / 24.0)) > 0.25) & (Y < -Hh * 0.05)
            body[st] *= 0.35
        im = relief(im, mask_of(poly([rot(p) for p in top + bot])), Image.fromarray(body.clip(0, 255).astype(np.uint8)), Hh * 0.8, 0.45, tex=sc * (np.abs(X) < L * 0.72))
        e = rot((cx - L * 0.72, cy - Hh * 0.12))
        im = relief(im, mask_of(ell(e[0], e[1], 25)), (232, 196, 70), 24, 0.3, shadow=(0, 0, 1, 0))
        im = relief(im, mask_of(ell(e[0], e[1], 14)), (12, 12, 14), 12, 0.9, shadow=(0, 0, 1, 0))
        g = [rot((cx - L * 0.50 + 40 * math.cos(q), cy + Hh * 0.55 * math.sin(q))) for q in np.linspace(-1.2, 1.2, 14)]
        im = relief(im, mask_of(curve(g, 6)), (40, 32, 20), 4, 0.0, shadow=(0, 0, 1, 0))
        return im, "light"

    def rail(rng, v):
        im = photo("base_terrace", (0.0, 0.0, 0.6, 1.0), 0.6, 0.9, (1.0, 0.95, 0.85), 14)
        g = grad((150, 140, 124), (70, 62, 54))
        lo = Image.new("L", (w, h), 0)
        ImageDraw.Draw(lo).rectangle((0, 1000, w, h), fill=255)
        im.paste(g, (0, 0), lo.filter(ImageFilter.GaussianBlur(8)))
        for k in range(9):                                  # sleepers, then two rails running away
            y = 1040 + k * k * 5.2 + k * 8
            q = (y - 960) / 400.0
            im = relief(im, mask_of(poly(((512 - 520 * q, y), (512 + 520 * q, y), (512 + 540 * q, y + 22 * q + 6), (512 - 540 * q, y + 22 * q + 6)))), (74, 56, 42), 8, 0.05, shadow=(0, 6, 5, 0.5))
        for sgn in (-1, 1):
            im = relief(im, mask_of(poly(((512 + sgn * 90, 990), (512 + sgn * 104, 990), (512 + sgn * 380, h), (512 + sgn * 330, h)))), (150, 150, 156), 8, 0.6, shadow=(4, 4, 6, 0.4))
        c = ((24, 82, 52), (150, 26, 30))[v]
        cx = 512
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 262, 560, cx + 262, 1030), 26, fill=255)), c, 30, 0.35, shadow=(14, 26, 30, 0.6))      # cab and tanks
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 300, 985, cx + 300, 1075), 10, fill=255)), (150, 24, 22) if v == 0 else (24, 24, 26), 14, 0.3)
        im = relief(im, mask_of(ell(cx, 780, 206)), (26, 26, 28), 90, 0.5)
        im = relief(im, mask_of(ell(cx, 780, 168)), (44, 44, 48), 30, 0.5, shadow=(4, 6, 6, 0.6))
        for a in range(12):
            im = relief(im, mask_of(ell(cx + 186 * math.cos(a * math.pi / 6), 780 + 186 * math.sin(a * math.pi / 6), 8)), (120, 120, 124), 8, 0.7, shadow=(0, 0, 1, 0))
        im = relief(im, mask_of(lambda d: d.polygon(((cx - 62, 590), (cx + 62, 590), (cx + 78, 430), (cx - 78, 430)), fill=255)), (22, 22, 24), 50, 0.5)
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 88, 412, cx + 88, 446), 12, fill=255)), (176, 130, 60), 14, 0.8)
        for sgn in (-1, 1):
            im = relief(im, mask_of(ell(cx + sgn * 232, 1030, 58)), (60, 60, 64), 20, 0.7)
            im = relief(im, mask_of(ell(cx + sgn * 232, 660, 30)), (250, 236, 180), 26, 0.6)
        text(im, (cx, 1032), "4%d02" % (6 + v), font("TeX Gyre Bonum:Bold", 54), (246, 220, 140), "mm")
        s = np.asarray(im).astype(F)
        st = np.clip(noise(rng, 46) * 0.5 + 0.25, 0, 1) * np.clip(1 - np.abs(np.mgrid[0:h, 0:w][1] - 640 - (430 - np.mgrid[0:h, 0:w][0]) * 0.5) / 260.0, 0, 1) * np.clip((470 - np.mgrid[0:h, 0:w][0]) / 260.0, 0, 1)
        s = s + (236 - s) * (st * 0.85)[..., None]
        return Image.fromarray(s.clip(0, 255).astype(np.uint8)), "light"

    def puzzle(rng, v):
        im = grad(((250, 214, 40), (236, 92, 130))[v], ((244, 170, 24), (196, 40, 96))[v])
        n, c = 11, 74
        g = Image.new("RGB", (n * c + 8, n * c + 8), (20, 20, 22))
        d = ImageDraw.Draw(g)
        R = random.Random(5 + v)
        black = {(R.randrange(n), R.randrange(n)) for _ in range(15)}
        black |= {(n - 1 - a, n - 1 - b) for a, b in black}
        words = "THEDROPLOWBANKTEAKETTLEROPERIVERLAMPSTREETHOUSE"
        num = 1
        for y in range(n):
            for x in range(n):
                if (x, y) in black:
                    continue
                d.rectangle((8 + x * c, 8 + y * c, x * c + c, y * c + c), fill=(252, 252, 248))
                if (x - 1, y) in black or (x, y - 1) in black or x == 0 or y == 0:
                    d.text((12 + x * c, 8 + y * c), str(num), font=font("Montserrat:SemiBold", 17), fill=(30, 30, 34))
                    num += 1
                if R.random() < 0.5:
                    d.text((8 + x * c + c / 2, 12 + y * c + c / 2), words[(x + y * n) % len(words)], font=font("Comic Relief:Bold", 46), fill=(30, 50, 140), anchor="mm")
        g = g.convert("RGBA").rotate((-9, 8)[v], expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        at = (512 - g.size[0] // 2, 720 - g.size[1] // 2)
        sh.paste((0, 0, 0, 120), (at[0] + 16, at[1] + 24), g.split()[3])
        im = Image.alpha_composite(im.convert("RGBA"), sh.filter(ImageFilter.GaussianBlur(16)))
        im.alpha_composite(g, (max(at[0], 0), at[1])) if at[0] >= 0 else im.alpha_composite(g.crop((-at[0], 0, -at[0] + w, g.size[1])), (0, at[1]))
        im = im.convert("RGB")
        im = relief(im, mask_of(poly(((890, 420), (930, 444), (560, 1040), (520, 1016)))), ((40, 110, 170), (40, 150, 90))[v], 20, 0.5)
        im = relief(im, mask_of(poly(((560, 1040), (520, 1016), (506, 1082)))), (236, 200, 150), 16, 0.1)
        return relief(im, mask_of(poly(((520, 1062), (506, 1082), (511, 1056)))), (30, 30, 34), 5, 0.3, shadow=(0, 0, 1, 0)), "dark"

    def tv(rng, v):
        im = Image.new("RGB", (w, h), ((16, 28, 74), (88, 16, 60))[v])
        pics = (("st0_7", (0.2, 0.0, 0.9, 1.0), (1.2, 0.9, 0.8)), ("e_engine", (0.1, 0.1, 0.7, 1.0), (1.3, 1.0, 1.4)), ("base_west", (0.2, 0, 0.9, 1), (0.8, 1.0, 1.2)), ("bridge_p2_wide", (0.3, 0, 1, 1), (0.7, 0.9, 1.3)), ("st0_4", (0.2, 0, 0.9, 1), (1.3, 1.1, 0.8)))
        boxes = ((40, 330, 640, 800), (670, 330, 984, 620), (670, 645, 984, 930), (40, 825, 350, 1120), (375, 825, 640, 1120))
        for k, (x0, y0, x1, y1) in enumerate(boxes):
            nm, bx, tn = pics[(k + 2 * v) % 5]
            p = photo(nm, bx, 1.3, 1.5, tn).resize((w, h))
            q = max((x1 - x0) / w, (y1 - y0) / h)
            p = p.resize((int(w * q) + 1, int(h * q) + 1), Image.LANCZOS)
            p = p.crop((0, (p.size[1] - (y1 - y0)) // 2, x1 - x0, (p.size[1] - (y1 - y0)) // 2 + y1 - y0))
            im.paste(p, (x0, y0))
            d = ImageDraw.Draw(im)
            d.rectangle((x0, y0, x1, y1), outline=(250, 250, 250), width=6)
            d.rectangle((x0, y1 - 54, x1, y1), fill=((220, 30, 50), (20, 130, 190), (240, 160, 20), (30, 150, 90), (130, 50, 170))[k])
            text(im, ((x0 + x1) // 2, y1 - 27), ("SATURDAY 8PM", "SUN 9PM", "MON 7.30", "WED 8PM", "FRI 9PM")[k], fit("SATURDAY 8PM" if k == 0 else "WED 7.30", "Montserrat:Black", 40, x1 - x0 - 20), (255, 255, 255), "mm")
        for k, y in enumerate((956, 1010, 1064)):            # faces: two heads in a studio glow, on the big picture
            pass
        return im, "light"

    def pot(rng, v):
        im = grad(((112, 74, 44), (60, 78, 84))[v], ((78, 48, 28), (36, 48, 54))[v])
        a = np.asarray(im).astype(F)
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        plank = np.floor(xx / 171.0)
        grain = np.sin(xx / 5.0 + 6.0 * noise(rng, 120) + plank * 9.0) * 7 + noise(rng, 6) * 4 + ((plank * 37) % 23 - 11)
        a = a + grain[..., None] - (np.abs(xx % 171.0) < 4)[..., None] * 45
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        cx, cy = 512, 860
        c = ((196, 52, 34), (238, 222, 190))[v]
        for sgn in (-1, 1):
            im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx + sgn * 408 - 62, cy - 70, cx + sgn * 408 + 62, cy + 70), 40, fill=255)), c, 34, 0.5)
        im = relief(im, mask_of(ell(cx, cy, 388)), c, 60, 0.6, shadow=(22, 34, 34, 0.6))
        im = relief(im, mask_of(ell(cx, cy, 340)), (70, 26, 14), 26, 0.1, shadow=(0, 0, 1, 0))
        n = noise(rng, 22) * 5
        gm = mask_of(ell(cx, cy, 326))
        im = relief(im, gm, ((132, 60, 24), (190, 120, 44))[v], 14, 0.5, tex=n, shadow=(0, 0, 1, 0))
        R = random.Random(11 + v)
        for q in range(58):
            r, t = 280 * math.sqrt(R.random()), R.uniform(0, 6.28)
            x, y, s = cx + r * math.cos(t), cy + r * math.sin(t), R.uniform(20, 44)
            col = R.choice(((214, 110, 30), (224, 128, 40), (104, 54, 30), (120, 66, 38), (186, 160, 92), (70, 110, 40)))
            pts = [(x + s * R.uniform(0.75, 1.15) * math.cos(k * 0.9 + t), y + s * R.uniform(0.6, 1.0) * math.sin(k * 0.9 + t)) for k in range(7)]
            im = relief(im, mask_of(poly(pts)), col, 16, 0.5, shadow=(5, 7, 6, 0.55))
        for q in range(26):
            r, t = 270 * math.sqrt(R.random()), R.uniform(0, 6.28)
            im = relief(im, mask_of(ell(cx + r * math.cos(t), cy + r * math.sin(t), R.uniform(7, 14), R.uniform(4, 8))), (64, 128, 44), 7, 0.2, shadow=(2, 3, 2, 0.4))
        return im, "light"

    def tractor(rng, v):
        im = grad((136, 178, 214), (232, 224, 200), 1.2)
        for k, (y, c) in enumerate(((700, (120, 142, 110)), (780, (142, 150, 70)), (880, (110, 82, 52)))):
            pts = [(x, y + 26 * math.sin(x / 170.0 + k * 2) + 10 * math.sin(x / 61.0)) for x in range(0, w + 20, 20)]
            im = relief(im, mask_of(poly(pts + [(w, h), (0, h)])), c, 30, 0.0, amb=0.7, shadow=(0, 0, 1, 0))
        a = np.asarray(im).astype(F)
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        fur = np.sin((xx - 512) / np.maximum((yy - 860) / 16.0, 2.0)) * (yy > 900) * 13 + noise(rng, 4) * 5 * (yy > 700)
        im = Image.fromarray((a + fur[..., None]).clip(0, 255).astype(np.uint8))
        c = ((34, 110, 52), (186, 40, 28))[v]
        tyre, hub = (30, 30, 32), ((236, 190, 40), (220, 216, 206))[v]
        im = relief(im, mask_of(poly(((380, 760), (860, 740), (884, 800), (884, 930), (420, 960)))), c, 40, 0.5)
        im = relief(im, mask_of(poly(((300, 520), (560, 520), (590, 770), (300, 800)))), (196, 214, 220), 14, 0.5)
        for p in (((292, 500), (572, 500), (580, 532), (288, 532)), ((292, 520), (316, 520), (320, 820), (296, 820)), ((548, 520), (570, 520), (604, 790), (580, 790)), ((430, 520), (446, 520), (452, 800), (436, 800))):
            im = relief(im, mask_of(poly(p)), c, 10, 0.4)
        im = relief(im, mask_of(lambda d: d.rectangle((700, 600, 722, 760), fill=255)), (40, 40, 42), 10, 0.5)
        for x, y, r in ((380, 930, 210), (800, 1000, 128)):
            lug = 7.0 * np.sin(np.arctan2(yy - y, xx - x) * (30 if r > 150 else 22)) * (np.hypot(xx - x, yy - y) > r * 0.72)
            im = relief(im, mask_of(ell(x, y, r)), tyre, r * 0.34, 0.15, tex=lug)
            im = relief(im, mask_of(ell(x, y, r * 0.56)), hub, 18, 0.5, shadow=(3, 5, 5, 0.6))
            im = relief(im, mask_of(ell(x, y, r * 0.18)), (70, 70, 70), 14, 0.6)
        return im, "dark"

    def caravan(rng, v):
        im = grad((120, 170, 212), (238, 236, 220), 1.1)
        tr = photo("T_Plant_Turf_BC", (0, 0, 1, 1), 1.35, 1.7, (1.0, 1.1, 0.8))
        lo = Image.new("L", (w, h), 0)
        ImageDraw.Draw(lo).rectangle((0, 960, w, h), fill=255)
        for k in range(3):
            pts = [(x, 800 + 40 * k + 46 * math.sin(x / 230.0 + 1.7 * k + v)) for x in range(0, w + 20, 20)]
            im = relief(im, mask_of(poly(pts + [(w, h), (0, h)])), ((106, 136, 124), (92, 126, 78), (74, 112, 56))[k], 24, 0, amb=0.75, shadow=(0, 0, 1, 0))
        im.paste(tr, (0, 0), lo.filter(ImageFilter.GaussianBlur(6)))
        body = mask_of(lambda d: (d.rounded_rectangle((190, 610, 880, 1010), 70, fill=255), d.polygon(((180, 760), (260, 612), (420, 612), (420, 1010), (200, 1010)), fill=255)))
        im = relief(im, body, (240, 238, 228), 44, 0.4, shadow=(16, 34, 30, 0.6))
        st = ((44, 112, 168), (196, 78, 44))[v]
        im = relief(im, mask_of(lambda d: d.rectangle((200, 868, 876, 902), fill=255)), st, 5, 0.3, shadow=(0, 0, 1, 0))
        for x0, x1 in ((270, 440), (470, 620), (760, 850)):
            im = relief(im, mask_of(lambda d: d.rounded_rectangle((x0, 690, x1, 810), 18, fill=255)), (40, 56, 66), 12, 0.6, shadow=(0, 0, 2, 0.3))
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((646, 670, 740, 990), 12, fill=255)), (226, 224, 214), 8, 0.3, shadow=(0, 0, 3, 0.5))
        im = relief(im, mask_of(ell(560, 1016, 56)), (34, 34, 36), 24, 0.3)
        im = relief(im, mask_of(ell(560, 1016, 30)), (196, 198, 200), 12, 0.6)
        im = relief(im, mask_of(curve(((200, 1006), (90, 1030)), 16)), (90, 92, 94), 8, 0.4)
        if v == 0:
            for k in range(9):
                im = relief(im, mask_of(poly(((610 + 36 * k, 650), (646 + 36 * k, 650), (700 + 44 * k, 780), (656 + 44 * k, 780)))), (240, 240, 232) if k % 2 else (44, 112, 168), 6, 0.1, shadow=(4, 10, 8, 0.25))
        return im, "dark"

    def ball(rng, v):
        im = photo("T_Plant_Turf_BC", (0, 0, 1, 1), 1.5, 1.6, (0.75, 1.15, 0.55))
        a = np.asarray(im).astype(F)
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        a *= (1.0 + 0.16 * np.sign(np.sin(xx / 95.0 + yy / 900.0)))[..., None] * np.clip(0.55 + yy / h * 0.75, 0, 1.2)[..., None]
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        im = relief(im, mask_of(poly(((0, 1130), (w, 1040), (w, 1080), (0, 1178)))), (240, 242, 236), 6, 0.0, amb=0.9, shadow=(0, 0, 1, 0))
        cx, cy, r = (512, 830, 300) if v == 0 else (560, 800, 320)
        m = mask_of(ell(cx, cy, r))
        X, Y = (xx - cx) / r, (yy - cy) / r
        Z = np.sqrt(np.clip(1 - X * X - Y * Y, 0, 1))
        ph = (1 + math.sqrt(5)) / 2
        ico = np.array([(0, s, t * ph) for s in (-1, 1) for t in (-1, 1)] + [(s, t * ph, 0) for s in (-1, 1) for t in (-1, 1)] + [(t * ph, 0, s) for s in (-1, 1) for t in (-1, 1)], F)
        ico /= np.linalg.norm(ico, axis=1, keepdims=True)
        al, be = 0.5 + v, 0.35
        R = np.array([[math.cos(al), 0, math.sin(al)], [0, 1, 0], [-math.sin(al), 0, math.cos(al)]], F) @ np.array([[1, 0, 0], [0, math.cos(be), -math.sin(be)], [0, math.sin(be), math.cos(be)]], F)
        d1 = np.max(np.stack([X * p[0] + Y * p[1] + Z * p[2] for p in ico @ R]), 0)
        pen = np.clip((d1 - 0.918) * 60, 0, 1)[..., None]
        col = np.array((246, 246, 242), F) * (1 - pen) + np.array(((26, 26, 30), (30, 60, 150))[v], F) * pen
        im = relief(im, m, Image.fromarray(col.clip(0, 255).astype(np.uint8)), r * 0.98, 0.35, shadow=(30, 60, 40, 0.65))
        return im, "light"

    def granny(rng, v):
        im = Image.new("RGB", (w, h), ((250, 244, 230), (40, 52, 70))[v])
        pal = (((214, 62, 74), (244, 178, 60), (250, 246, 232), (52, 134, 140), (120, 72, 140), (108, 160, 70)), ((240, 110, 90), (250, 214, 110), (120, 190, 190), (244, 240, 226), (190, 80, 130), (90, 140, 210)))[v]
        R = random.Random(3 + v)
        c = 256
        acc = np.zeros((h, w), F)
        colm = np.zeros((h, w, 3), F)
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        cell = np.floor((xx + 0) / c) + 10 * np.floor((yy + 60) / c)
        x, y = (xx % c) - c / 2, ((yy + 60) % c) - c / 2
        ring = np.maximum(np.abs(x), np.abs(y)) / (c / 2) * 5.0
        k = np.floor(ring).clip(0, 4)
        order = {q: R.sample(range(6), 5) for q in np.unique(cell)}
        for q, o in order.items():
            for j in range(5):
                colm[(cell == q) & (k == j)] = pal[o[j]] if j < 4 else pal[2]
        al = np.where(np.abs(x) > np.abs(y), y, x)
        tufts = np.abs(np.sin(al / 21.0 * np.pi)) ** 0.6 * np.abs(np.sin((ring % 1.0) * np.pi)) ** 0.5 * 15
        tw = np.sin((x + y) / 3.0) * 1.6 + np.sin((x - y) / 3.4) * 1.2
        im = relief(im, np.ones((h, w), F) * (np.maximum(np.abs(x), np.abs(y)) < c / 2 - 1), Image.fromarray(colm.clip(0, 255).astype(np.uint8)), 5, 0.05, tex=tufts + tw, amb=0.35, shadow=(4, 6, 4, 0.5))
        im = relief(im, mask_of(curve(((820, 560), (560, 1240)), 20)), (206, 172, 90), 10, 0.8)
        return im, ("light", "light")[v]

    def bus(rng, v):
        im = photo(("st0_4", "base_west")[v], ((0.25, 0, 1, 1), (0.1, 0, 0.8, 1))[v], 0.8, 1.35, (1.05, 1.0, 0.95), 10)
        c = ((196, 28, 32), (28, 96, 150))[v]
        cx = 500
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 320, 430, cx + 320, 1130), 56, fill=255)), c, 60, 0.45, shadow=(26, 40, 34, 0.65))
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 280, 560, cx + 280, 850), 34, fill=255)), (36, 50, 58), 22, 0.8, shadow=(0, 0, 3, 0.4))
        im = relief(im, mask_of(poly(((cx - 250, 850), (cx - 60, 580), (cx + 20, 580), (cx - 170, 850)))), (110, 130, 138), 4, 0.1, amb=0.9, shadow=(0, 0, 1, 0))
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 230, 458, cx + 230, 540), 14, fill=255)), (16, 16, 18), 6, 0.2, shadow=(0, 0, 2, 0.4))
        text(im, (cx, 500), ("27  LOW BANK", "9  WHARF ST")[v], fit("27  LOW BANK", "Fira Sans:Black", 66, 430), (255, 170, 30), "mm")
        for sgn in (-1, 1):
            im = relief(im, mask_of(ell(cx + sgn * 238, 970, 46)), (250, 246, 226), 40, 0.8)
            im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx + sgn * 372 - 24, 640, cx + sgn * 372 + 24, 760), 14, fill=255)), (24, 24, 26), 14, 0.4)
            im = relief(im, mask_of(lambda d: d.rectangle((cx + sgn * 232 - 52, 1110, cx + sgn * 232 + 52, 1180), fill=255)), (26, 26, 28), 20, 0.2)
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((cx - 336, 1044, cx + 336, 1120), 18, fill=255)), (40, 40, 42), 20, 0.4)
        text(im, (cx, 1080), "LB%d 7DRP" % (12 + v), font("Fira Sans:Black", 50), (246, 206, 40), "mm")
        return im, "light"

    def garden(rng, v):
        im = bokeh(grad((96, 140, 70), (34, 62, 28)), rng, ((190, 214, 110), (120, 170, 70), (240, 236, 170)), 34)
        R = random.Random(9 + v)
        for q in range(26):                                 # leaves
            x, y, L, t = R.uniform(0, w), R.uniform(420, h), R.uniform(120, 230), R.uniform(0, 6.28)
            pts = [(x + L * s * math.cos(t) - sd * L * 0.26 * math.sin(math.pi * s) ** 0.8 * math.sin(t), y + L * s * math.sin(t) + sd * L * 0.26 * math.sin(math.pi * s) ** 0.8 * math.cos(t)) for sd, sq in ((1, np.linspace(0, 1, 12)), (-1, np.linspace(1, 0, 12))) for s in sq]
            im = relief(im, mask_of(poly(pts)), R.choice(((60, 116, 44), (80, 138, 52), (46, 96, 40))), 26, 0.25)
        if v == 0:
            for x, y, r in ((330, 760, 150), (650, 700, 165), (500, 960, 175), (780, 980, 140), (240, 1040, 130)):
                im = relief(im, mask_of(ell(x, y, r, r * 0.92)), (206, 36, 24), r * 0.95, 0.75, tex=None)
                for k in range(5):
                    t = k * 1.257 + 0.3
                    im = relief(im, mask_of(poly(((x + 14 * math.cos(t + 1.3), y - r * 0.55 + 10 * math.sin(t + 1.3)), (x + 74 * math.cos(t), y - r * 0.55 + 44 * math.sin(t)), (x + 14 * math.cos(t - 1.3), y - r * 0.55 + 10 * math.sin(t - 1.3))))), (56, 120, 40), 8, 0.2, shadow=(3, 5, 4, 0.5))
        else:
            for x, y, r, c in ((360, 740, 190, (240, 180, 40)), (720, 860, 210, (232, 96, 130)), (380, 1080, 170, (250, 246, 236))):
                for ringk in range(3):
                    n = 15 - 3 * ringk
                    for k in range(n):
                        t, rr = 2 * math.pi * k / n + 0.4 * ringk, r * (1 - 0.24 * ringk)
                        px, py = x + rr * 0.60 * math.cos(t), y + rr * 0.60 * math.sin(t)
                        pts = [(px + rr * 0.42 * math.cos(s) * math.cos(t) - rr * 0.15 * math.sin(s) * math.sin(t), py + rr * 0.42 * math.cos(s) * math.sin(t) + rr * 0.15 * math.sin(s) * math.cos(t)) for s in np.linspace(0, 6.28, 16)]
                        im = relief(im, mask_of(poly(pts)), tuple(min(255, int(q * (0.9 + 0.08 * ringk))) for q in c), 18, 0.12, shadow=(3, 5, 4, 0.35))
                im = relief(im, mask_of(ell(x, y, r * 0.24)), (120, 74, 24), 30, 0.1, tex=noise(rng, 5) * 3)
        return im, "light"

    def ring(rng, v):
        im = bokeh(grad(((250, 236, 238), (246, 240, 226))[v], ((230, 188, 196), (214, 196, 170))[v]), rng, ((255, 255, 255), (255, 226, 214), (250, 214, 226)), 40, (30, 130), 110)
        R = random.Random(21 + v)
        for x, y, r in ((300, 1060, 230), (720, 1130, 210), (560, 940, 190)):
            c = ((248, 214, 220), (250, 244, 232), (238, 150, 164))[int(R.random() * 3)]
            for k in range(26):
                t = k * 2.4
                rr = r * (1 - k / 30.0)
                px, py = x + rr * 0.45 * math.cos(t), y + rr * 0.45 * math.sin(t)
                im = relief(im, mask_of(ell(px, py, rr * 0.55, rr * 0.5)), tuple(int(q * (1.0 - 0.10 * (k / 26.0))) for q in c), 26, 0.05, amb=0.62, shadow=(3, 5, 6, 0.28))
        for x, y, r in ((420, 690, 170), (610, 720, 165)):
            m = mask_of(ell(x, y, r, r * 0.86)) * (1 - mask_of(ell(x, y, r * 0.82, r * 0.68)))
            im = relief(im, m, (232, 186, 84), 15, 1.0, amb=0.35, shadow=(12, 18, 12, 0.4))
        im = relief(im, mask_of(poly(((585, 520), (635, 520), (660, 552), (610, 604), (560, 552)))), (232, 244, 250), 14, 1.0, amb=0.5, shadow=(3, 5, 4, 0.4))
        return im, "dark"

    def crime(rng, v):
        im = photo(("base_east_damp", "a_backs")[v], (0.1, 0, 1, 1), 0.35, (5.5, 1.2)[v], (0.55, 0.75, 1.2), 2)
        a = np.asarray(im).astype(F)
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        a = a * np.clip(1.15 - np.hypot((xx - 512) / 700, (yy - 760) / 760), 0.1, 1)[..., None]
        x, y = (xx - 540) / 200.0, (yy - 800) / 280.0
        n = noise(rng, 90) * 0.6
        rr = np.hypot(x, y * (1 + 0.15 * x)) + 0.05 * n
        pr = np.sin(rr * 62.0 + 1.6 * np.arctan2(y, x) + n * 3.0)
        on = np.clip(pr * 2.4, 0, 1) * np.clip((1.0 - rr) * 7, 0, 1) * np.clip(0.75 + 0.45 * noise(rng, 14), 0, 1)
        a = a + (np.array((226, 40, 36), F) - a) * (on * 0.85)[..., None]
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        for (p, t) in ((((-20, 1010), (w + 20, 1090), (w + 20, 1160), (-20, 1080)), 4.4),):
            im = relief(im, mask_of(poly(p)), (246, 206, 30), 5, 0.1, amb=0.85, shadow=(4, 12, 10, 0.6))
            tp = Image.new("RGBA", (w + 200, 80), (0, 0, 0, 0))
            ImageDraw.Draw(tp).text((10, 40), "POLICE  LINE    DO NOT CROSS    POLICE  LINE", font=font("Fira Sans:Black", 46), fill=(20, 20, 22, 255), anchor="lm")
            tp = tp.rotate(-t, expand=True, resample=Image.BICUBIC)
            im = im.convert("RGBA")
            im.alpha_composite(tp.crop((0, 0, w, tp.size[1])), (0, 1010))
            im = im.convert("RGB")
        return im, "light"

    def dog(rng, v):
        im = bokeh(grad(((250, 206, 110), (150, 196, 206))[v], ((226, 140, 60), (70, 118, 140))[v]), rng, ((255, 240, 200), (255, 255, 255)), 16, (60, 180), 60)
        cx, cy = 512, 830
        if v == 0:
            c, dk = (176, 112, 60), (112, 66, 34)
            im = relief(im, mask_of(poly(((180, h), (260, 1080), (770, 1080), (850, h)))), c, 90, 0.05, tex=noise(rng, 7) * 4)
            im = relief(im, mask_of(ell(cx, cy - 20, 250, 270)), c, 200, 0.08, tex=noise(rng, 6) * 5)
            for sgn in (-1, 1):
                im = relief(im, mask_of(ell(cx + sgn * 246, cy + 10, 82, 220)), dk, 70, 0.08, tex=noise(rng, 6) * 5)
            im = relief(im, mask_of(ell(cx, cy + 120, 136, 120)), (236, 214, 180), 110, 0.05, tex=noise(rng, 6) * 3, shadow=(0, 8, 14, 0.25))
            im = relief(im, mask_of(poly(((cx - 26, cy - 250), (cx + 26, cy - 250), (cx + 40, cy + 40), (cx - 40, cy + 40)))), (240, 224, 196), 30, 0.0, shadow=(0, 0, 1, 0))
            nose, ey = (cy + 66), cy - 40
        else:
            c, dk = (120, 118, 122), (74, 72, 78)
            im = relief(im, mask_of(poly(((250, h), (320, 1090), (710, 1090), (780, h)))), c, 90, 0.05, tex=noise(rng, 7) * 4)
            for sgn in (-1, 1):
                im = relief(im, mask_of(poly(((cx + sgn * 60, cy - 220), (cx + sgn * 236, cy - 370), (cx + sgn * 262, cy - 60)))), dk, 40, 0.05)
                im = relief(im, mask_of(poly(((cx + sgn * 110, cy - 226), (cx + sgn * 212, cy - 312), (cx + sgn * 226, cy - 130)))), (214, 150, 150), 20, 0.0, shadow=(0, 0, 1, 0))
            im = relief(im, mask_of(ell(cx, cy, 276, 240)), c, 200, 0.08, tex=noise(rng, 6) * 5 + 6 * np.sin(np.mgrid[0:h, 0:w][1] / 17.0) * (np.mgrid[0:h, 0:w][0] < cy - 90))
            im = relief(im, mask_of(ell(cx, cy + 108, 108, 82)), (232, 230, 226), 80, 0.05, shadow=(0, 6, 10, 0.2))
            nose, ey = cy + 66, cy - 30
        for sgn in (-1, 1):
            x = cx + sgn * 108
            im = relief(im, mask_of(ell(x, ey, 46, 44)), ((70, 40, 20), (190, 200, 70))[v], 40, 0.2, shadow=(0, 0, 4, 0.5))
            im = relief(im, mask_of(ell(x, ey, (30, 13)[v], (30, 38)[v])), (10, 10, 12), 24, 1.0, shadow=(0, 0, 1, 0))
            im = relief(im, mask_of(ell(x - 12, ey - 14, 9)), (255, 255, 255), 9, 0.0, amb=1.0, shadow=(0, 0, 1, 0))
        im = relief(im, mask_of(poly(((cx - (58, 30)[v], nose - 22), (cx + (58, 30)[v], nose - 22), (cx, nose + (40, 22)[v])))), ((24, 20, 20), (196, 120, 124))[v], 24, 0.8)
        return im, ("dark", "light")[v]

    def chip(rng, v):
        im = grad((10, 66, 46), (6, 34, 30))
        R = random.Random(31)
        for q in range(70):
            x, y = R.randrange(0, 34) * 32, R.randrange(8, 44) * 32
            pts = [(x, y)]
            for _ in range(R.randint(2, 5)):
                dx, dy = R.choice(((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1)))
                n = R.randint(2, 7) * 32
                pts.append((pts[-1][0] + dx * n, pts[-1][1] + dy * n))
            im = relief(im, mask_of(both(curve(pts, 9), ell(pts[0][0], pts[0][1], 12), ell(pts[-1][0], pts[-1][1], 12))), (196, 160, 80), 5, 0.6, shadow=(2, 3, 2, 0.4))
        for k in range(13):
            for a, b in ((290 + k * 36, 560), (290 + k * 36, 1080)):
                im = relief(im, mask_of(lambda d: d.rectangle((a, b - 26, a + 16, b + 26), fill=255)), (206, 208, 210), 7, 0.8)
            for a, b in ((250, 610 + k * 36), (770, 610 + k * 36)):
                im = relief(im, mask_of(lambda d: d.rectangle((a - 26, b, a + 26, b + 16), fill=255)), (206, 208, 210), 7, 0.8)
        im = relief(im, mask_of(lambda d: d.rounded_rectangle((266, 578, 760, 1066), 16, fill=255)), (34, 36, 40), 14, 0.4)
        text(im, (512, 800), "BC-64", font("Fira Sans:Black", 96), (190, 194, 196), "mm")
        return im, "light"

    def car(rng, v):
        im = photo(("st0_4", "st0_3")[v], ((0.44, 0.40, 0.72, 1.0), (0.02, 0.45, 0.60, 1.0))[v], 1.25, 1.25, (1.05, 1.0, 0.95))
        return im, "light"

    def past(rng, v):
        im = photo(("st0_4", "base_terrace")[v], ((0.0, 0, 0.9, 1), (0.1, 0, 0.9, 1))[v], 0.0, 1.2)
        a = np.asarray(im).astype(F) / 255.0
        a = np.clip(a, 0, 1) ** 0.85 * np.array((1.0, 0.86, 0.66), F) * 0.92 + np.array((0.10, 0.07, 0.03), F)
        n = noise(rng, 90) * 0.05 + noise(rng, 3) * 0.02
        a = a + n[..., None]
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        if v:
            p = photo("st0_7", (0.2, 0, 0.95, 1), 1.0, 1.4)
            m = Image.new("L", (w, h), 0)
            ImageDraw.Draw(m).polygon(((560, 0), (w, 0), (w, h), (380, h)), fill=255)
            im.paste(p, (0, 0), m)
            ImageDraw.Draw(im).line(((560, 0), (380, h)), fill=(250, 246, 236), width=14)
        return im, "light"

    def bird(rng, v):
        im = bokeh(grad(((160, 188, 150), (196, 214, 226))[v], ((78, 104, 60), (120, 140, 150))[v]), rng, ((230, 236, 190), (200, 220, 170)), 30, (50, 160), 70)
        im = relief(im, mask_of(curve(((-20, 1080), (300, 1040), (640, 1060), (w + 20, 980)), 46)), (92, 70, 52), 22, 0.1, tex=noise(rng, 8) * 4)
        x, y = 500, 830
        back = ((104, 82, 58), (60, 110, 150))[v]
        breast = ((214, 92, 34), (244, 206, 70))[v]
        im = relief(im, mask_of(poly(((620, 900), (900, 1010), (880, 1060), (600, 1010)))), back, 16, 0.1)
        im = relief(im, mask_of(both(ell(x, y + 20, 190, 170), ell(x - 96, y - 130, 116, 108))), back, 130, 0.1, tex=noise(rng, 7) * 3)
        im = relief(im, mask_of(both(ell(x - 70, y + 30, 132, 138), ell(x - 116, y - 96, 82, 74))), breast, 110, 0.05, tex=noise(rng, 6) * 3, shadow=(0, 0, 10, 0.2))
        im = relief(im, mask_of(ell(x - 20, y + 130, 120, 60)), (232, 226, 212), 60, 0.0, shadow=(0, 0, 10, 0.1))
        im = relief(im, mask_of(poly(((x + 10, y - 40), (x + 200, y + 60), (x + 260, y + 150), (x + 60, y + 90)))), tuple(int(q * 0.75) for q in back), 34, 0.1, tex=noise(rng, 8) * 2)
        im = relief(im, mask_of(ell(x - 122, y - 142, 17)), (12, 12, 14), 15, 1.0, shadow=(0, 0, 1, 0))
        im = relief(im, mask_of(poly(((x - 204, y - 134), (x - 268, y - 112), (x - 202, y - 104)))), (50, 46, 44), 10, 0.4)
        for sx in (x - 40, x + 30):
            im = relief(im, mask_of(curve(((sx, y + 170), (sx - 8, y + 232)), 11)), (110, 78, 60), 5, 0.2)
        return im, "light"

    def hill(rng, v):
        im = grad((108, 156, 204), (246, 226, 190), 1.3)
        for k in range(6):
            y0 = 520 + 105 * k
            pts = [(x, y0 + (90 - 9 * k) * math.sin(x / (260.0 - 22 * k) + 1.9 * k) + 24 * math.sin(x / 77.0 + k)) for x in range(0, w + 16, 16)]
            t = k / 5.0
            c = tuple(int(a * (1 - t) + b * t) for a, b in zip((150, 170, 190), (62, 96, 46)))
            im = relief(im, mask_of(poly(pts + [(w, h), (0, h)])), c, 60, 0.0, amb=0.72, tex=noise(rng, 10 + 3 * k) * 3 * t, shadow=(0, -8, 14, 0.18))
        p = [(512 + 250 * math.sin(q * 5.0) * (1 - q) ** 1.1 + 60 * q, h - q * 560) for q in np.linspace(0, 1, 40)]
        m = Image.new("L", (w, h), 0)
        for (x, y), q in zip(p, np.linspace(0, 1, 40)):
            r = 70 * (1 - q) ** 1.5 + 5
            ImageDraw.Draw(m).ellipse((x - r, y - r * 0.5, x + r, y + r * 0.5), fill=255)
        im = relief(im, np.asarray(m.filter(ImageFilter.GaussianBlur(3))).astype(F) / 255.0, (206, 184, 146), 16, 0.0, amb=0.8, shadow=(0, 0, 1, 0))
        im = relief(im, mask_of(both(ell(430, 900, 17), lambda d: d.rounded_rectangle((408, 916, 454, 1000), 14, fill=255), curve(((420, 990), (408, 1066)), 16), curve(((442, 990), (456, 1064)), 16), curve(((452, 930), (486, 1060)), 7))), (190, 40, 36), 12, 0.1)
        return im, "dark"

    def apple(rng, v):
        im = grad((236, 244, 240), (170, 206, 200))
        x, y = 512, 850
        im = relief(im, mask_of(both(ell(x - 92, y, 208, 236), ell(x + 92, y, 208, 236))), (122, 176, 40), 200, 0.7, tex=noise(rng, 26) * 1.2, shadow=(20, 60, 34, 0.4))
        im = relief(im, mask_of(curve(((x, y - 210), (x + 26, y - 300)), 20)), (96, 62, 34), 10, 0.2)
        im = relief(im, mask_of(poly([(x + 30 + 150 * s * 0.9 + 0, y - 262 - 70 * math.sin(math.pi * s) * sg - 40 * s) for sg, sq in ((1, np.linspace(0, 1, 12)), (-0.4, np.linspace(1, 0, 12))) for s in sq])), (70, 130, 44), 18, 0.3)
        pts = [(0, 1150), (300, 1150), (340, 1110), (380, 1150), (430, 1150), (456, 1190), (500, 980), (548, 1250), (584, 1150), (650, 1150), (700, 1100), (750, 1150), (w, 1150)]
        return relief(im, mask_of(curve(pts, 12)), (206, 40, 60), 6, 0.2, shadow=(3, 5, 5, 0.3)), "dark"

    def soap(rng, v):
        im = bokeh(grad((226, 40, 110), (96, 16, 90)), rng, ((255, 180, 210), (255, 220, 120)), 24, (40, 140), 80)
        for sgn, skin, hair, top in ((-1, (232, 184, 156), (70, 40, 26), (30, 70, 130)), (1, (176, 122, 88), (24, 20, 20), (236, 196, 60))):
            x, y = 512 + sgn * 190, 820
            im = relief(im, mask_of(poly(((x - 250, h), (x - 190, 1150), (x - 60, 1080), (x + 60, 1080), (x + 190, 1150), (x + 250, h)))), top, 70, 0.1)
            im = relief(im, mask_of(ell(x, y - 24, 164, 196)), hair, 90, 0.2, tex=6 * np.sin(np.mgrid[0:h, 0:w][1] / 6.0))
            im = relief(im, mask_of(lambda d: d.rounded_rectangle((x - 52, y + 90, x + 52, y + 290), 30, fill=255)), tuple(int(q * 0.9) for q in skin), 50, 0.05, shadow=(0, 0, 1, 0))
            im = relief(im, mask_of(ell(x - sgn * 14, y + 26, 122, 158)), skin, 120, 0.12, shadow=(0, 4, 12, 0.4))
            im = relief(im, mask_of(poly([(x + 150 * math.cos(q), y - 60 + 130 * math.sin(q)) for q in np.linspace(math.pi, 2 * math.pi, 18)] + [(x + 118, y - 40), (x - sgn * 30, y - 92), (x - 118, y - 30)])), hair, 40, 0.25, shadow=(0, 4, 5, 0.3))
            for e in (-1, 1):
                ex_ = x - sgn * 22 + e * 48
                im = relief(im, mask_of(ell(ex_, y + 14, 19, 10)), (244, 240, 236), 8, 0.2, shadow=(0, 0, 1, 0))
                im = relief(im, mask_of(ell(ex_ - sgn * 5, y + 14, 9)), (40, 30, 26), 8, 0.9, shadow=(0, 0, 1, 0))
                im = relief(im, mask_of(curve(((ex_ - 26, y - 14), (ex_, y - 24), (ex_ + 26, y - 14)), 8)), hair, 4, 0.0, shadow=(0, 0, 1, 0))
            im = relief(im, mask_of(ell(x - sgn * 22, y + 100, 32, 11)), (176, 50, 60), 9, 0.4, shadow=(0, 0, 1, 0))
            im = relief(im, mask_of(ell(x - sgn * 24, y + 56, 16, 22)), tuple(min(255, int(q * 1.04)) for q in skin), 18, 0.1, shadow=(2, 4, 4, 0.25))
        return im, "light"

    def comic(rng, v):
        im = Image.new("RGB", (w, h), (64, 180, 230))
        d = ImageDraw.Draw(im)
        for y in range(0, h, 26):
            for x in range(0, w, 26):
                r = 11 * (y / h)
                d.ellipse((x + 13 * ((y // 26) % 2) - r, y - r, x + 13 * ((y // 26) % 2) + r, y + r), fill=(28, 120, 200))
        R = random.Random(2)
        star = [(512 + (470 if k % 2 else 300) * R.uniform(0.9, 1.1) * math.cos(k * math.pi / 14), 800 + (430 if k % 2 else 280) * R.uniform(0.9, 1.1) * math.sin(k * math.pi / 14)) for k in range(28)]
        d.polygon(star, fill=(255, 226, 40), outline=(16, 16, 20))
        d.line(star + [star[0]], fill=(16, 16, 20), width=12, joint="curve")

        def ink(fn, col):
            nonlocal im
            m = Image.new("L", (w, h), 0)
            fn(ImageDraw.Draw(m))
            im.paste((16, 16, 20), (0, 0), m.filter(ImageFilter.MaxFilter(15)))
            im.paste(col, (0, 0), m)
        ink(lambda q: q.rounded_rectangle((356, 800, 668, 1090), 40, fill=255), (214, 60, 50))
        ink(lambda q: q.rounded_rectangle((330, 540, 694, 790), 60, fill=255), (214, 60, 50))
        ink(lambda q: q.rounded_rectangle((372, 586, 652, 716), 40, fill=255), (30, 40, 60))
        for x in (442, 582):
            ink(lambda q: q.ellipse((x - 38, 612, x + 38, 688), fill=255), (250, 250, 250))
            ink(lambda q: q.ellipse((x - 12, 634, x + 12, 668), fill=255), (16, 16, 20))
        ink(lambda q: q.rectangle((500, 460, 524, 540), fill=255), (150, 156, 166))
        ink(lambda q: q.ellipse((476, 410, 548, 482), fill=255), (255, 226, 40))
        for sgn in (-1, 1):
            ink(curve(((512 + sgn * 170, 860), (512 + sgn * 280, 760), (512 + sgn * 300, 640)), 54), (150, 156, 166))
            ink(ell(512 + sgn * 300, 630, 46), (214, 60, 50))
            ink(lambda q: q.rounded_rectangle((512 + sgn * 84 - 50, 1086, 512 + sgn * 84 + 50, 1210), 18, fill=255), (150, 156, 166))
        ink(lambda q: q.ellipse((452, 870, 572, 990), fill=255), (255, 226, 40))
        text(im, (512, 930), "R1", font("Archivo Black", 70), (16, 16, 20), "mm")
        return im, "light"

    KIND = {k: f for k, f in locals().items() if callable(f)}
    # ---------------------------------------------------------------- the cover round the picture
    FACE = {"knit": ("Lora:Bold", (255, 255, 255)), "fish": ("Anton", (255, 214, 40)), "rail": ("TeX Gyre Bonum:Bold", (255, 240, 200)), "puzzle": ("Archivo Black", (20, 20, 24)), "tv": ("Montserrat:Black", (255, 226, 40)),
            "pot": ("Lora:Bold Italic", (255, 246, 226)), "tractor": ("Fira Sans:Black", (176, 24, 24)), "caravan": ("Poppins:Bold", (22, 70, 120)), "ball": ("Anton", (255, 255, 255)), "granny": ("Bitter:Black", (255, 255, 255)),
            "bus": ("Archivo Black", (255, 255, 255)), "garden": ("Crimson Text:Bold", (255, 255, 240)), "ring": ("TeX Gyre Chorus", (120, 40, 70)), "crime": ("TeX Gyre Heros Cn:Bold", (240, 40, 36)), "dog": ("Poppins:Bold", (255, 255, 255)),
            "chip": ("Fira Sans:Black", (120, 240, 170)), "car": ("Anton", (240, 40, 30)), "past": ("Crimson Text:Bold", (250, 244, 226)), "bird": ("Gelasio:Bold", (255, 255, 255)), "sea": ("Archivo Black", (255, 255, 255)),
            "hill": ("Montserrat:Black", (180, 40, 30)), "apple": ("Montserrat:Bold", (20, 110, 110)), "soap": ("Fira Sans:Black", (255, 236, 60)), "comic": ("Comic Relief:Bold", (255, 60, 40))}
    BAND = {"tv", "soap", "puzzle", "comic"}

    def barcode(im, x, y, price, R):
        d = ImageDraw.Draw(im)
        d.rectangle((x, y, x + 190, y + 118), fill=(252, 252, 250))
        q = x + 14
        while q < x + 172:
            b = R.choice((2, 2, 3, 5))
            d.rectangle((q, y + 10, q + b, y + 84), fill=(16, 16, 18))
            q += b + R.choice((2, 3, 4))
        d.text((x + 95, y + 101), "\u00a3" + price, font=font("Fira Sans:ExtraBold", 27), fill=(16, 16, 18), anchor="mm")

    def cover(i):
        title, kind, price, strap, lines = M[i]
        v = sum(1 for q in M[:i] if q[1] == kind) % 2
        rng = np.random.default_rng(100 + i)
        R = random.Random(500 + i)
        if kind == "sea":
            im, ink = fish(rng, 1, True)
        else:
            im, ink = KIND[kind](rng, v)
        a = np.asarray(im).astype(F)                       # a little air for the title and the lines
        yy = np.mgrid[0:h, 0:w][0].astype(F)
        k = np.clip(1 - yy / 330.0, 0, 1) * 0.42 + np.clip((yy - 1050) / 330.0, 0, 1) * 0.38
        a = a * (1 - k[..., None]) if ink == "light" else a + (250 - a) * k[..., None]
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        face, col = FACE[kind]
        if ink == "dark" and sum(col) > 600:
            col = (30, 40, 60)
        t = title.upper() if kind in ("fish", "ball", "car", "tv", "crime", "bus", "sea", "tractor", "chip", "puzzle", "soap", "rail", "hill") else title
        if kind in BAND:
            bc = {"tv": (206, 22, 44), "soap": (30, 26, 90), "puzzle": (20, 20, 24), "comic": (255, 230, 40)}[kind]
            ImageDraw.Draw(im).rectangle((0, 0, w, 262), fill=bc)
            if kind == "puzzle":
                col = (255, 226, 50)
        f = fit(t, face, 290, w - 70)
        if width(t, f) > w - 200 and " " in t and f.size < 190:                # two decks when one line gets small
            a_, _, b_ = t.rpartition(" ")
            if a_.endswith(" &") and len(b_) < 4:                             # Crosswords / & Co
                a_, b_ = a_[:-2], "& " + b_
            f1, f2 = fit(a_, face, 190, w - 90), fit(b_, face, 190, w - 90)
            sz = min(f1.size, f2.size, 172)
            f = font(face, sz)
            lay = ((a_, 40 + sz * 0.42), (b_, 40 + sz * (1.40 if face == "Anton" else 1.26))) if kind not in BAND else ((a_, 24 + sz * 0.40), (b_, 24 + sz * 1.10))
            for q, y in lay:
                text(im, (44, int(y)), q, f, col, "lm", shadow=(0, 0, 0) if ink == "light" else None, stroke=6 if kind == "comic" else 0, stroke_fill=(16, 16, 20))
            bot = int(lay[1][1] + sz * 0.5)
        else:
            text(im, (w // 2, 40 + f.size // 2), t, f, col, "mm", shadow=(0, 0, 0) if ink == "light" else None, stroke=6 if kind == "comic" else 0, stroke_fill=(16, 16, 20))
            bot = 40 + f.size
        plain = (255, 255, 255) if ink == "light" else (24, 28, 36)
        y = max(bot + 16, 272 if kind in BAND else 0)
        text(im, (w // 2, y + 14), strap, fit(strap, "Montserrat:Bold", 34, w - 240), plain, "mm")
        text(im, (w - 40, y + 60), "JANUARY", font("Montserrat:SemiBold", 24), plain, "rm")
        # cover lines: one loud, the rest in a column, alternately left and right
        hot = R.choice(((255, 224, 40), (255, 255, 255), (255, 170, 60))) if ink == "light" else R.choice(((190, 26, 34), (20, 70, 140), (120, 30, 100)))
        left = R.random() < 0.5
        sans = R.choice(("Montserrat:Black", "Fira Sans:Black", "TeX Gyre Heros Cn:Bold", "Poppins:Bold"))

        def wrap(t, f, wide):
            out_, cur = [], ""
            for wd in t.split(" "):
                if cur and width(cur + " " + wd, f) > wide:
                    out_.append(cur)
                    cur = wd
                else:
                    cur = (cur + " " + wd).strip()
            return out_ + [cur]
        big = font(sans, 74)
        yl = 1000 if kind not in ("tv", "puzzle") else 1160
        for ln in wrap(lines[0], big, w - 330)[:3]:
            text(im, (44, yl), ln, big, hot, "la", shadow=(0, 0, 0) if ink == "light" else (255, 255, 255))
            yl += 78
        if kind not in ("tv", "puzzle"):
            sm = font(sans, 42)
            for k, ln in enumerate(lines[1:]):
                xs, an = ((44, "la") if (k % 2 == 0) == left else (w - 44, "ra"))
                y = 440 + k * 165
                for q in wrap(ln, sm, 300)[:3]:
                    text(im, (xs, y), q, sm, plain, an, shadow=(0, 0, 0) if ink == "light" else (255, 255, 255))
                    y += 46
        if R.random() < 0.55:                              # a flash
            x, y, r = (w - 170, 960 if kind not in ("tv", "puzzle") else 1130, 112)
            c = R.choice(((220, 26, 40), (250, 206, 30), (20, 130, 190)))
            d = ImageDraw.Draw(im)
            d.polygon([(x + (r if k % 2 else r * 0.86) * math.cos(k * math.pi / 16), y + (r if k % 2 else r * 0.86) * math.sin(k * math.pi / 16)) for k in range(32)], fill=c)
            fg = (255, 255, 255) if c[1] < 190 else (20, 20, 24)
            for k, q in enumerate(R.choice((("FREE", "INSIDE"), ("WIN", "\u00a3500"), ("12 PAGES", "EXTRA"), ("NEW", "LOOK")))):
                text(im, (x, y - 28 + 58 * k), q, fit(q, "Montserrat:Black", 56, 170), fg, "mm")
        barcode(im, w - 234, h - 152, price, R)
        im = im.resize((W, H), Image.LANCZOS)
        g = np.asarray(im).astype(F) + rng.standard_normal((H, W, 1)).astype(F) * 2.0
        return Image.fromarray(g.clip(0, 255).astype(np.uint8))

    def paper(i):
        title, heads, stand, pic, second, col = N[i]
        ph, R = (PX - 5 * H) * S, random.Random(900 + i)
        im = Image.new("RGB", (w, ph), (236, 231, 217))
        d = ImageDraw.Draw(im)
        text(im, (w // 2, 66), title, fit(title, ("TeX Gyre Bonum:Bold", "TeX Gyre Termes:Bold", "Bitter:Black")[(1 if "COURIER" in title else 2 if "NORTH" in title or "LOW" in title else 0)], 110, w - 70), col, "mm")
        d.line((36, 130, w - 36, 130), fill=(30, 30, 32), width=4)
        text(im, (40, 146), "EST. 1887   \u00b7   FOUNDED ON THE RIVER" if "ECHO" in title else "THURSDAY   \u00b7   LOCAL" if "COURIER" in title else "FOR LOW BANK, THE WHARVES AND NORTHSIDE", font("TeX Gyre Termes:Bold", 25), (40, 40, 42))
        text(im, (w - 40, 146), "85p", font("TeX Gyre Termes:Bold", 27), (40, 40, 42), "ra")
        d.line((36, 184, w - 36, 184), fill=(30, 30, 32), width=2)
        y = 204
        for q in heads:
            f = fit(q, "TeX Gyre Heros Cn:Bold", 190 if len(heads) < 2 else 158, w - 76)
            text(im, (38, y), q, f, (18, 18, 20))
            y += int(f.size * 0.98)
        f = font("TeX Gyre Termes:Bold", 42)
        cur, y = "", y + 18
        for wd in stand.split(" ") + [None]:
            if wd is None or width(cur + " " + wd, f) > w - 80:
                text(im, (40, y), cur, f, (40, 40, 42))
                y += 48
                cur = wd or ""
            else:
                cur = (cur + " " + wd).strip()
        y += 14
        try:
            p = photo(pic, (0, 0, 1, 1), 0.75, 1.15)
            for e in (".png",):
                raw = Image.open(os.path.join(src, pic + e)).convert("RGB")
            bw, bh = 640, ph - y - 60
            q = max(bw / raw.size[0], bh / raw.size[1])
            raw = raw.resize((int(raw.size[0] * q) + 1, int(raw.size[1] * q) + 1), Image.LANCZOS)
            raw = raw.crop(((raw.size[0] - bw) // 2, (raw.size[1] - bh) // 2, (raw.size[0] - bw) // 2 + bw, (raw.size[1] - bh) // 2 + bh))
            a = np.asarray(raw).astype(F) / 255.0
            a = np.clip(a * 1.25, 0, 1) ** 0.85 * 0.86 + 0.07
            im.paste(Image.fromarray((a * 255).astype(np.uint8)), (40, y))
        except FileNotFoundError:
            pass
        xs, yy_ = 706, y
        f = font("TeX Gyre Heros Cn:Bold", 44)
        cur = ""
        for wd in second.split(" ") + [None]:
            if wd is None or width(cur + " " + wd, f) > w - xs - 36:
                text(im, (xs, yy_), cur, f, (24, 24, 26))
                yy_ += 48
                cur = wd or ""
            else:
                cur = (cur + " " + wd).strip()
        yy_ += 14
        while yy_ < ph - 24:                               # the columns: grey lines of type
            d.line((xs, yy_, xs + (w - xs - 40) * (1.0 if R.random() < 0.86 else R.uniform(0.3, 0.8)), yy_), fill=(96, 94, 90), width=5)
            yy_ += 15
        yq = ph - 46
        text(im, (40, yq), "Picture: Echo staff" if "ECHO" in title else "Picture: a reader", font("TeX Gyre Termes:Bold", 22), (70, 70, 72))
        im = im.resize((W, PX - 5 * H), Image.LANCZOS)
        g = np.asarray(im).astype(F)
        rng = np.random.default_rng(700 + i)
        n = cv2.resize(cv2.GaussianBlur(rng.standard_normal((64, 48)).astype(F), (0, 0), 6), (W, PX - 5 * H), interpolation=cv2.INTER_CUBIC)
        g = g * (0.985 + 0.10 * n[..., None]) + rng.standard_normal(g.shape[:2] + (1,)).astype(F) * 2.5
        return Image.fromarray(g.clip(0, 255).astype(np.uint8))

    only = [int(a[5:]) for a in sys.argv if a.startswith("only=")]
    sheet = Image.open(out).convert("RGB") if only and os.path.exists(out) else Image.new("RGB", (PX, PX), (40, 40, 42))
    for i in range(MAGS + len(N)):
        if only and i not in only:
            continue
        im = cover(i) if i < MAGS else paper(i - MAGS)
        sheet.paste(im, ((i % COLS) * W, (i // COLS) * H))
        print("[covers]", i, M[i][0] if i < MAGS else N[i - MAGS][0], flush=True)
    sheet.save(out, compress_level=6)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    args = [a for a in sys.argv[1:] if not a.startswith("only=")]
    draw(args[0], args[1] if len(args) > 1 else os.path.join(here, "..", "export", "fronts", "T_Front_Covers.png"))
