"""THE DROP - Mr Okafor's corner shop: where every label, sign and paper lies in the two printed atlases. Plain data, no imports but math.

T_Shop_Goods_BC  the labels of the goods, 4096 x 4096, about 29 pixels to the centimetre
T_Shop_Signs_BC  the fascia, posters, cards, price tickets, the clock, the book, the telephone's screen, 4096 x 4096, each at its own scale

td_shop_prints.py paints the cells, the mesh scripts ask uv() for them. Sizes are in centimetres.
"""
PX, PAD = 4096, 6

GOODS_SCALE = 29.4
GOODS = {      # name: (wide, high) in cm as it lies flat
    # wrapped round a tin: the picture in the middle, the small print where the ends meet
    "beans": (23.6, 10.0), "soup": (23.6, 10.0), "peaches": (23.6, 10.0), "dogfood": (26.4, 10.4), "custard": (26.4, 13.4), "rice": (23.6, 10.0),
    "cola": (20.7, 11.4), "ginger": (20.7, 11.4), "lemonade": (20.7, 11.4),
    # cartons
    "tea": (15.6, 12.6), "tea_side": (8.4, 12.6), "tea_top": (15.6, 8.4),
    "flakes": (19.0, 29.0), "flakes_side": (6.6, 29.0), "wheat": (19.0, 27.0), "wheat_side": (7.0, 27.0),
    "powder": (19.0, 26.0), "powder_side": (9.0, 26.0), "matches": (11.0, 6.4), "matches_side": (11.0, 2.2), "eggs": (15.6, 10.4), "sardines": (10.6, 7.4),
    "fingers": (19.0, 13.0), "fingers_side": (19.0, 5.0), "icelid": (19.0, 13.0), "iceside": (19.0, 9.0),
    # bags and wraps
    "peas": (21.0, 28.0), "crisps_ready": (18.0, 24.0), "crisps_onion": (18.0, 24.0), "crisps_vinegar": (18.0, 24.0), "digestive": (22.0, 22.0), "custardcream": (20.0, 11.0),
    "loo": (22.0, 21.0), "bread": (29.0, 13.0), "flour": (10.0, 16.0), "flour_side": (7.0, 16.0), "sugar": (10.0, 14.0), "sugar_side": (7.0, 14.0), "pasta": (12.0, 25.0), "dogbiscuit": (28.0, 40.0),
    # labels of bottles, jars and pots
    "squash": (25.0, 11.0), "pop": (21.0, 6.0), "milk": (10.0, 9.0), "washup": (8.0, 13.0), "bleach": (9.0, 14.0), "jam": (14.0, 6.0), "noodle": (30.0, 10.0),
    "bar_a": (16.0, 4.2), "bar_b": (16.0, 4.2), "bar_c": (16.0, 4.2), "lamb": (10.0, 7.0), "canlid": (7.6, 7.6), "poplid": (6.0, 6.0),
    # cartons the goods came in
    "case_crisps": (40.0, 28.0), "case_tins": (40.0, 24.0), "case_loo": (40.0, 30.0),
}

SIGNS = {      # name: (wide, high, pixels to the centimetre)
    "fascia": (560.0, 50.0, 7.25), "case": (100.0, 20.0, 12.0),
    "gazette": (29.0, 38.0, 30.0), "gazette_back": (29.0, 38.0, 13.0), "bill": (42.0, 60.0, 14.0), "poster_play": (42.0, 60.0, 14.0), "poster_lost": (21.0, 30.0, 26.0), "poster_tea": (45.0, 60.0, 13.0),
    "calendar": (30.0, 42.0, 21.0), "clock": (28.0, 28.0, 24.0), "tobacco": (40.0, 30.0, 16.0), "fridge": (76.0, 20.0, 15.0), "hours": (20.0, 26.0, 26.0), "open": (20.0, 12.0, 26.0),
    "ledger_l": (20.0, 30.0, 30.0), "ledger_r": (20.0, 30.0, 30.0), "lost": (46.0, 20.0, 24.0), "phone_off": (7.0, 14.0, 48.0), "phone_on": (7.0, 14.0, 48.0), "dial": (11.0, 11.0, 36.0), "number": (8.0, 3.0, 40.0),
    "strip_a": (95.0, 4.0, 26.0), "strip_b": (95.0, 4.0, 26.0), "strip_c": (95.0, 4.0, 26.0), "strip_d": (95.0, 4.0, 26.0), "keys": (30.0, 14.0, 26.0), "total": (14.0, 5.0, 26.0),
    "freezer": (60.0, 16.0, 13.0), "star": (12.0, 12.0, 20.0), "jar_mint": (9.0, 6.0, 34.0), "jar_cola": (9.0, 6.0, 34.0), "jar_pear": (9.0, 6.0, 34.0), "jar_humbug": (9.0, 6.0, 34.0), "jar_lemon": (9.0, 6.0, 34.0),
    "jar_rhubarb": (9.0, 6.0, 34.0), "charity": (12.0, 16.0, 26.0), "dairy": (30.0, 8.0, 16.0),
    "photo_a": (13.0, 9.0, 34.0), "photo_b": (9.0, 13.0, 34.0), "mat": (30.0, 21.0, 18.0),
    **{"note_%d" % i: (12.7, 7.6, 30.0) for i in range(8)}, **{"card_%d" % i: (12.0, 17.0, 22.0) for i in range(6)},
}


def _pack(cells):
    """Shelves from the top, the tallest first: {name: (x, y, w, h)} in pixels, and how far down it came."""
    out, x, y, row = {}, 0, 0, 0
    for n, (w, h) in sorted(cells.items(), key=lambda c: (-c[1][1], -c[1][0], c[0])):
        if x + w + 2 * PAD > PX:
            x, y, row = 0, y + row, 0
        out[n] = (x + PAD, y + PAD, w, h)
        x += w + 2 * PAD
        row = max(row, h + 2 * PAD)
    return out, y + row


def _best(sizes):
    """The same shelves, with whatever still fits put into the gaps at their ends."""
    todo = sorted(sizes.items(), key=lambda c: (-c[1][1], -c[1][0], c[0]))
    out, y = {}, 0
    while todo:
        x, row = 0, todo[0][1][1] + 2 * PAD
        rest = []
        spots = []                                                   # (x, y, width left, height left) under the smaller ones of this shelf
        for n, (w, h) in todo:
            W, H = w + 2 * PAD, h + 2 * PAD
            for i, (sx, sy, sw, sh) in enumerate(spots):
                if W <= sw and H <= sh:
                    out[n] = (sx + PAD, sy + PAD, w, h)
                    spots[i] = (sx + W, sy, sw - W, sh)
                    spots.append((sx, sy + H, W, sh - H))
                    break
            else:
                if x + W <= PX:
                    out[n] = (x + PAD, y + PAD, w, h)
                    spots.append((x, y + H, W, row - H))
                    x += W
                else:
                    rest.append((n, (w, h)))
        y += row
        todo = rest
    return out, y


GOODS_CELLS, GOODS_DOWN = _best({n: (int(w * GOODS_SCALE), int(h * GOODS_SCALE)) for n, (w, h) in GOODS.items()})
SIGNS_CELLS, SIGNS_DOWN = _best({n: (int(w * k), int(h * k)) for n, (w, h, k) in SIGNS.items()})


def cell(name):
    return (GOODS_CELLS.get(name) or SIGNS_CELLS[name])


def uv(name):
    """(u0, v0, u1, v1) of a cell; v runs up."""
    x, y, w, h = cell(name)
    p = 1.0
    return ((x + p) / PX, 1.0 - (y + h - p) / PX, (x + w - p) / PX, 1.0 - (y + p) / PX)


def size(name):
    """How wide and high the print is, in metres."""
    s = GOODS.get(name) or SIGNS[name]
    return s[0] / 100.0, s[1] / 100.0


if __name__ == "__main__":
    print("goods", GOODS_DOWN, "signs", SIGNS_DOWN, "of", PX)
