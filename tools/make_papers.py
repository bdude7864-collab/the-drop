"""THE DROP - the 16 collectible papers as page images (export/papers/T_TD_Paper_P01..P16.png, RGBA, torn edges).

Text comes from unreal/Data/TD_Papers.json, the same rows the game reads, so a page and its transcript never disagree.
Five pages reuse the loading-screen evidence documents (make_evidence_cards.py); the other eleven are laid out here in
the style of who wrote them: a printed company letter, an engineer's pencil log, an 1891 letterpress notice, a child's
letter, a managing director's reply, a water-damaged rescue ledger, a contractor's field sheet, a caver's pencil note,
a field journal with a sketch, a stamped steel well plate and a dying miner's note on the back of a pay slip.

    python tools/make_papers.py [out_dir]
"""
import json, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1] + sys.argv[2:] if len(sys.argv) > 1 else sys.argv   # keep make_evidence_cards' OUT default
OUT_DIR = os.environ.get("TD_PAPERS_OUT", os.path.join(HERE, "..", "export", "papers"))
sys.path.insert(0, HERE)
import make_evidence_cards as E  # noqa: E402

ROWS = {r["Name"]: r for r in json.load(open(os.path.join(HERE, "..", "unreal", "Data", "TD_Papers.json"), encoding="utf-8"))}


def body(pid):
    return ROWS[pid]["Body"]


def finish(p, rng, amp=6, stains=1, strength=0.18, folds=()):
    for horizontal, at in folds:
        p = E.fold(p, rng, horizontal=horizontal, at=at)
    if stains:
        p = E.stain(p, rng, n=stains, strength=strength)
    p = p.convert("RGBA")
    p.putalpha(E.torn_mask(p.width, p.height, rng, amp=amp))
    return p


def doc_notice(rng):                                   # P01: Carrick's printed letter, folded in three
    w, h = 1000, 1300
    p = E.paper(w, h, (0.95, 0.94, 0.91), rng, age=0.15, fibres=0.02)
    d = ImageDraw.Draw(p)
    d.text((70, 60), "CARRICK", font=E.font("Carlito-Bold.ttf", 54), fill=(22, 30, 52))
    d.text((70, 118), "DEVELOPMENT", font=E.font("Carlito-Regular.ttf", 24), fill=(60, 68, 90))
    d.text((640, 80), "Riverside Yards", font=E.font("Carlito-Regular.ttf", 26), fill=(70, 76, 96))
    d.line([(70, 170), (930, 170)], fill=(150, 150, 160), width=2)
    p, _ = E.write(p, (70, 220), body("P01"), E.font("Carlito-Regular.ttf", 30), (28, 28, 34), rng, spacing=1.42, width=860)
    return finish(p, rng, amp=3, stains=1, strength=0.10, folds=((True, 0.33), (True, 0.66)))


def doc_cracklog(rng):                                 # P02: engineer's log on grid paper, pencil
    w, h = 1000, 1300
    p = E.paper(w, h, (0.93, 0.93, 0.89), rng, age=0.25, fibres=0.02, grid=(40, (120, 150, 170, 70)))
    d = ImageDraw.Draw(p)
    d.text((60, 50), "CRACK MONITORING - HALLORAN COURT", font=E.font("Carlito-Bold.ttf", 34), fill=(30, 34, 44))
    d.text((60, 96), "Gauge 3  -  east stair, 2nd floor landing", font=E.font("Carlito-Regular.ttf", 24), fill=(60, 64, 74))
    pencil = (70, 70, 74)
    hand = E.font("ReenieBeanie.ttf", 46)
    rows = (("Jan", "0.4 mm"), ("Mar", "2.1 mm"), ("May", "4.0 mm"), ("Jul", "6.2 mm"))
    y = 170
    for m, v in rows:
        p, _ = E.write(p, (90, y), m, hand, pencil, rng, jitter=0.8)
        p, _ = E.write(p, (300, y), v, hand, pencil, rng, jitter=0.8)
        y += 70
    d = ImageDraw.Draw(p)
    xs = [560, 640, 720, 800]                            # the little rising chart
    ys = [520 - v * 50 for v in (0.4, 2.1, 4.0, 6.2)]
    d.line(list(zip(xs, ys)), fill=pencil, width=4)
    for x, yv in zip(xs, ys):
        d.ellipse([x - 7, yv - 7, x + 7, yv + 7], outline=pencil, width=3)
    txt = ("Rate is INCREASING.\nThis is not settlement.\nSomething under this building is moving.\n\n"
           "Recommend east stair flats emptied until the ground is investigated.\n\n"
           "Sent: managing agent, Building Control, Carrick Dev.\nAgent: \"Old buildings settle. No action needed.\"")
    p, y = E.write(p, (80, 470), txt, E.font("ReenieBeanie.ttf", 40), pencil, rng, jitter=0.9, rot=-0.6, spacing=1.12, width=840)
    p, _ = E.write(p, (600, y + 40), "A. Kowalczyk, CEng", E.font("HomemadeApple-Regular.ttf", 30), (30, 40, 90), rng, jitter=0.5)
    return finish(p, rng, amp=3, stains=1, strength=0.12)


def doc_notice1891(rng):                               # P04: letterpress notice, nailed to a beam
    w, h = 900, 1250
    p = E.paper(w, h, (0.80, 0.71, 0.53), rng, age=1.0, fibres=0.06, foxing=70)
    d = ImageDraw.Draw(p)
    for y in (70, 84):
        d.line([(60, y), (840, y)], fill=(40, 32, 26), width=3)
    bold = E.font("OldStandard-Bold.ttf", 42)
    t = "GRAYBRIDGE IRON COMPANY"
    d.text((w // 2 - bold.getlength(t) // 2, 100), t, font=bold, fill=(38, 30, 24))
    big = E.font("OldStandard-Bold.ttf", 120)
    d.text((w // 2 - big.getlength("NOTICE") // 2, 170), "NOTICE", font=big, fill=(30, 22, 18))
    text = body("P04").split("NOTICE\n\n", 1)[1].rsplit("\n\nE. Gray", 1)[0]
    p, y = E.write(p, (80, 350), text, E.font("OldStandard-Regular.ttf", 34), (36, 28, 24), rng, jitter=0.1, spacing=1.35, width=740)
    d = ImageDraw.Draw(p)
    sig = E.font("OldStandard-Regular.ttf", 30)
    d.text((440, y + 40), "E. GRAY, Managing Director.", font=sig, fill=(36, 28, 24))
    d.text((440, y + 84), "Low Bank Works, October 1891.", font=sig, fill=(36, 28, 24))
    for x, yy in ((40, 40), (w - 40, 40)):                # nail holes and rust bleed
        d.ellipse([x - 9, yy - 9, x + 9, yy + 9], fill=(30, 20, 14))
        d.ellipse([x - 26, yy - 22, x + 26, yy + 40], outline=(110, 60, 30), width=2)
    return finish(p, rng, amp=10, stains=3, strength=0.26)


def doc_ellen(rng):                                    # P06: a child's letter on ruled paper
    w, h = 900, 1200
    p = E.paper(w, h, (0.86, 0.80, 0.66), rng, age=0.9, fibres=0.05, foxing=40, lines=(150, 62, (110, 120, 150, 90), 90))
    p, _ = E.write(p, (120, 92), body("P06"), E.font("ReenieBeanie.ttf", 50), (52, 44, 60), rng, jitter=1.4, rot=-1.2,
                   spacing=1.24, width=700)
    return finish(p, rng, amp=8, stains=2, strength=0.2, folds=((True, 0.5),))


def doc_gray(rng):                                     # P08: the managing director's reply
    w, h = 950, 1200
    p = E.paper(w, h, (0.88, 0.82, 0.68), rng, age=0.8, fibres=0.04, foxing=30)
    d = ImageDraw.Draw(p)
    fb = E.font("OldStandard-Bold.ttf", 38)
    t = "GRAYBRIDGE IRON COMPANY"
    d.text((w // 2 - fb.getlength(t) // 2, 60), t, font=fb, fill=(52, 38, 30))
    fs = E.font("OldStandard-Regular.ttf", 22)
    t = "Office of the Managing Director  ·  Graybridge"
    d.text((w // 2 - fs.getlength(t) // 2, 106), t, font=fs, fill=(70, 55, 45))
    d.line([(90, 146), (860, 146)], fill=(90, 70, 60), width=2)
    p, _ = E.write(p, (110, 200), body("P08"), E.font("HomemadeApple-Regular.ttf", 32), (30, 26, 50), rng, jitter=0.35,
                   rot=-0.3, spacing=1.6, width=730)
    return finish(p, rng, amp=6, stains=1, strength=0.15, folds=((True, 0.5),))


def doc_ledger(rng):                                   # P09: rescue log in a water-damaged ledger
    w, h = 1000, 1300
    p = E.paper(w, h, (0.80, 0.74, 0.60), rng, age=1.0, fibres=0.06, foxing=80, lines=(170, 58, (120, 110, 150, 110), 150))
    d = ImageDraw.Draw(p)
    d.line([(820, 0), (820, h)], fill=(190, 90, 90, 110), width=2)
    d.text((170, 70), "No. 4 Level  -  Accidents & Rescues", font=E.font("OldStandard-Bold.ttf", 34), fill=(50, 40, 36))
    p, _ = E.write(p, (170, 128), body("P09"), E.font("HomemadeApple-Regular.ttf", 29), (40, 30, 30), rng, jitter=0.9,
                   rot=-0.4, spacing=1.9, width=630)
    return finish(p, rng, amp=9, stains=4, strength=0.32)


def doc_fieldsheet(rng):                               # P10: contractor's field sheet, in a zip bag
    w, h = 1000, 1300
    p = E.paper(w, h, (0.94, 0.94, 0.92), rng, age=0.2, fibres=0.02)
    d = ImageDraw.Draw(p)
    d.rectangle([50, 50, 950, 150], outline=(40, 40, 50), width=3)
    d.text((70, 62), "RIVERSIDE YARDS - GEOTECH FIELD SHEET", font=E.font("Carlito-Bold.ttf", 34), fill=(30, 30, 40))
    d.text((70, 108), "Borehole: BH-7       Logged by: S. Petrov       Rig: CD-2", font=E.font("Carlito-Regular.ttf", 24), fill=(50, 50, 60))
    for y in range(190, 1200, 64):
        d.line([(50, y), (950, y)], fill=(170, 170, 180), width=1)
    d.line([(190, 170), (190, 1200)], fill=(170, 170, 180), width=1)
    d.text((70, 160), "Depth", font=E.font("Carlito-Bold.ttf", 22), fill=(60, 60, 70))
    d.text((210, 160), "Notes", font=E.font("Carlito-Bold.ttf", 22), fill=(60, 60, 70))
    pen = (25, 35, 95)
    hand = E.font("HomemadeApple-Regular.ttf", 28)
    p, _ = E.write(p, (75, 196), "62 m", hand, pen, rng, jitter=0.4)
    note = body("P10").split("62 m: ", 1)[1]
    p, _ = E.write(p, (210, 196), note, hand, pen, rng, jitter=0.5, rot=-0.3, spacing=2.05, width=720)
    p = finish(p, rng, amp=3, stains=1, strength=0.14)
    d = ImageDraw.Draw(p, "RGBA")                      # coffee ring
    d.ellipse([640, 980, 860, 1200], outline=(120, 80, 40, 90), width=9)
    return p


def doc_cachenote(rng):                                # P11: torn notebook page, pencil
    w, h = 800, 1000
    p = E.paper(w, h, (0.90, 0.88, 0.80), rng, age=0.5, fibres=0.03, lines=(120, 56, (120, 140, 170, 90), 0))
    p, _ = E.write(p, (70, 70), body("P11"), E.font("ReenieBeanie.ttf", 48), (60, 60, 66), rng, jitter=1.0, rot=-1.0,
                   spacing=1.05, width=660)
    return finish(p, rng, amp=14, stains=1, strength=0.15)


def doc_journal(rng):                                  # P14: Lena's field journal with an eye sketch
    w, h = 1000, 1300
    p = E.paper(w, h, (0.90, 0.88, 0.81), rng, age=0.5, fibres=0.03, lines=(130, 52, (120, 140, 170, 80), 0))
    graphite = (55, 55, 62)
    p, y = E.write(p, (70, 70), body("P14"), E.font("ReenieBeanie.ttf", 40), graphite, rng, jitter=0.9, rot=-0.8,
                   spacing=1.1, width=600)
    d = ImageDraw.Draw(p)
    cx, cy = 820, 380                                  # eye: big pupil, the reflective layer behind it
    d.ellipse([cx - 110, cy - 70, cx + 110, cy + 70], outline=graphite, width=4)
    d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], outline=graphite, width=4)
    d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=graphite)
    for a in range(0, 360, 30):
        r = np.radians(a)
        d.line([(cx + 60 * np.cos(r), cy + 60 * np.sin(r)), (cx + 100 * np.cos(r), cy + 64 * np.sin(r))], fill=graphite, width=2)
    p, _ = E.write(p, (700, 470), "tapetum? eyeshine\ngreen-blue only\nRED = invisible", E.font("ReenieBeanie.ttf", 34),
                   graphite, rng, jitter=0.8)
    return finish(p, rng, amp=4, stains=1, strength=0.15)


def doc_plate(rng):                                    # P15: stamped steel well plate, riveted
    w, h = 1100, 650
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = E.noise(w, h, 120, rng, 4)
    brushed = E.noise(w, 8, 40, rng, 2)[(yy.astype(int) % 8), xx.astype(int)]
    g = 0.42 + 0.10 * (n - 0.5) + 0.04 * (brushed - 0.5)
    img = np.stack([g * 0.97, g, g * 1.03], -1)
    rust = np.clip((E.noise(w, h, 70, rng, 4) - 0.62) * 4, 0, 1)
    img = img * (1 - rust[..., None] * 0.6) + rust[..., None] * np.array([0.32, 0.17, 0.08]) * 0.6
    p = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(p)
    lines = [l for l in body("P15").split("\n") if l.strip()]
    sizes = (34, 64, 44, 44, 38)
    y = 70
    for ln, s in zip(lines, sizes):
        f = E.font("Carlito-Bold.ttf", s)
        x = w // 2 - f.getlength(ln) // 2
        d.text((x + 2, y + 2), ln, font=f, fill=(150, 150, 152))     # stamped: lit lower edge...
        d.text((x - 1, y - 1), ln, font=f, fill=(30, 30, 32))        # ...and the dark recess
        y += int(s * 1.55)
    for x, y0 in ((40, 40), (w - 40, 40), (40, h - 40), (w - 40, h - 40)):
        d.ellipse([x - 16, y0 - 16, x + 16, y0 + 16], fill=(70, 70, 72), outline=(25, 25, 25), width=3)
    p = p.filter(ImageFilter.GaussianBlur(0.5)).convert("RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([2, 2, w - 3, h - 3], radius=28, fill=255)
    p.putalpha(m)
    return p


def doc_lastnote(rng):                                 # P16: pencil on the back of a pay slip
    w, h = 820, 1000
    p = E.paper(w, h, (0.76, 0.68, 0.52), rng, age=1.0, fibres=0.07, foxing=90)
    d = ImageDraw.Draw(p, "RGBA")
    d.text((60, h - 90), "GRAYBRIDGE IRON CO. - WAGES - No. 4 LEVEL", font=E.font("OldStandard-Regular.ttf", 22),
           fill=(80, 60, 50, 90))                        # the printed front showing through
    p, _ = E.write(p, (70, 60), body("P16"), E.font("HomemadeApple-Regular.ttf", 30), (50, 46, 48), rng, jitter=1.6,
                   rot=-1.8, spacing=1.75, width=680, alpha=200)
    return finish(p, rng, amp=12, stains=4, strength=0.34)


DOCS = {
    "P01": doc_notice, "P02": doc_cracklog, "P03": E.doc_newspaper, "P04": doc_notice1891, "P05": E.doc_diary,
    "P06": doc_ellen, "P07": E.doc_1894, "P08": doc_gray, "P09": doc_ledger, "P10": doc_fieldsheet,
    "P11": doc_cachenote, "P12": E.doc_notebook, "P13": E.doc_memo, "P14": doc_journal, "P15": doc_plate,
    "P16": doc_lastnote,
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, (pid, build) in enumerate(DOCS.items()):
        rng = np.random.default_rng(1891 + i * 13)
        random.seed(1891 + i * 13)
        img = build(rng).convert("RGBA")
        if max(img.size) > 1400:                         # keep pages at about 1.3k px: sharp in the reader, light in memory
            s = 1400 / max(img.size)
            img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
        path = os.path.join(OUT_DIR, "T_TD_Paper_%s.png" % pid)
        img.save(path, optimize=True)
        print("wrote", path, img.size)


if __name__ == "__main__":
    main()
