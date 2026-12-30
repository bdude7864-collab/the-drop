# THE DROP - who lived in the hanging block and what they had: one function a flat, used by td_home_rooms.py (see there
# for the frame and the room names: 0 the front room on the street, 1 and 2 the rooms behind it that are torn open).
# Plain placement data with a little code; change a line, run td_home_rooms.py and td_ue_rooms.py again.
from td_home_lib import T, rotx, roty, rotz

FLATS = {}
TOYS = ("ToyBlocks_A", "Ball_A", "ToyTruck_A", "Teddy_A", "Book_Open", "Shoes_Child")


def flat(k, bay):
    def deco(fn):
        FLATS[(k, bay)] = fn
        return fn
    return deco


def edge(f, x):
    return f.slab_edge(x)


def brink(f, x, w):
    """Far enough out for cloth w wide to clear the broken edge under it."""
    return max(f.slab_edge(x + w * (i / 10.0 - 0.5)) for i in range(11)) + 0.035


def fixed(f, m, M, col=False):
    """Set by hand and left alone by the physics."""
    it = dict(m=m, M=M, loose=False, col=col, child=None, snag=False)
    f.items.append(it)
    return it


def front(f, room, cloth, sofa=None, tv="TV_CRT", extras=(), pics=(), rad=True, lamp="Pendant_Shade"):
    """A front room seen through a doorway or a window: curtains, radiators, a sofa, a television."""
    bay = room[0]
    w = {"A": ((1.5, "window"), (4.5, "balcony" if f.k else "window")), "B": ((1.44, "window"), (4.44, "window")), "C": ((1.0, "window"),)}[bay]
    for u, kind in w:
        f.window(room, "S", u, kind, cloth, blind=(f.k + int(u)) % 3 == 0 and kind == "window")
        if rad and kind == "window":
            f.radiator(room, "S", u)
    if bay == "A":
        f.window(room, "W", 1.5, "window", cloth)
    if bay == "C":
        f.window(room, "E", 1.5, "window", cloth)
    if sofa:
        if bay == "A":
            f.wall(room, "E", 2.0, m=sofa, loose=True, col=True, off=0.05)["heavy"] = True
            f.wall(room, "W", 3.2, m="TVStand_A", loose=True, col=True)
            f.put(tv, 0.32, 3.5, 0.47, 90)
            f.put("CoffeeTable_A", 4.4, 2.0, yaw=90)
        elif bay == "B":
            f.wall(room, "W", 2.2, m=sofa, loose=True, col=True, off=0.05)["heavy"] = True
            f.wall(room, "E", 2.4, m="TVStand_A", loose=True, col=True)
            f.put(tv, 12.22, 2.7, 0.47, -90)
            f.put("CoffeeTable_A", 8.3, 2.5, yaw=90)
    if lamp:
        f.pendant(room, lamp)
    for q in pics:
        f.picture(room, *q)
    for e in extras:
        f.put(*e)


# ================================================================== ground floor
@flat(0, "A")
def _(f):
    """Walter and Jean, fifty years in the flat. The table is laid for breakfast, as every night."""
    f.rooms, f.walls = ["A0", "A1", "A2"], ["crossA", "nsA", "part1"]
    f.kitchen("Cream", wall_open=(1,), low=("Sink", "Open"), fridge=(1.9, True), table=("Table_A", "Chair_B:Red", 2, 4.55, 6.75), splash="MW_TileBeige", pend="Pendant_Shade")
    for s, m in ((-0.22, "Plate_A"), (0.24, "Plate_A"), (-0.05, "Mug_A"), (0.4, "Mug_A"), (0.0, "Kettle_A")):
        f.put(m, 4.45 + 0.2 * s, 6.75 + s, 0.78)
    f.picture("A2", "W", 1.25, 1.95, "Clock_A")
    f.picture("A2", "W", 1.75, 1.6, "Calendar_A")
    f.picture("A2", "E", 2.75, 1.7, "Picture_Wedding")
    f.line("A2", "MW_Fruit", "MF_Lino70", "MC_Nicotine", skirting="MW_SkirtingBrown", grime=0.24, peel=1.0)
    f.bed("Bed_Single", "Mattress_Single", "Duvet_Single:Roses", 1.02, 4.28, 180, pillows=1)
    f.put("Nightstand_A", 1.98, 4.45, yaw=180)
    f.put("AlarmClock_A", 1.92, 4.6, 0.575, 180)
    f.put("Shoes_Adult", 1.85, 5.6, yaw=20)
    f.put("WalkingFrame_A", 2.15, 6.3, yaw=170)
    f.picture("A1", "W", 2.1, 1.65, "Picture_Cows")
    f.picture("A1", "E", 1.7, 1.6, "Picture_Grandad")
    f.radiator("A1", "E", 2.2)
    f.line("A1", "MW_Rosebud", "MF_CarpetPink", "MC_Chip", skirting="MW_SkirtingBrown", grime=0.18, peel=1.0)
    f.pendant("A1", "Pendant_Shade")
    front(f, "A0", "Roses", "Sofa_A:Roses", lamp="Pendant_Chandelier", pics=(("E", 1.0, 1.7, "Picture_Land"), ("N", 1.0, 1.7, "Picture_Couple"), ("N", 4.9, 1.65, "Mirror_A"), ("W", 3.3, 1.75, "Picture_Sea")),
          extras=(("Armchair_A:Roses", 2.9, 1.2, 0, 150), ("SideTable_A", 3.6, 1.0, 0, 180), ("Telephone_A", 3.6, 1.2, 0.53, 180), ("HousePlant_A", 5.6, 0.7, 0, 0)))
    f.line("A0", "MW_Damask", "MF_Axminster", "MC_Nicotine", skirting="MW_SkirtingBrown", grime=0.24)
    f.cross_doors("A")
    for r, h in (("A1", 1), ("A2", 2)):
        f.rubble(r, h, 2, 5, 1)
    f.torn_services("A2", 1, 1)


@flat(0, "B")
def _(f):
    """The way in: letter boxes, a pram, the bicycles, and the laundry behind its door."""
    f.rooms, f.walls = ["L0", "L1"], ["nsL", "part1", "part2"]
    f.wall("L0", "W", 2.3, z=0.95, m="Mailboxes_A", col=True)
    f.wall("L0", "W", 3.9, z=0.8, m="Extinguisher_A")
    f.picture("L0", "E", 3.6, 1.55, "Noticeboard_A")
    f.radiator("L0", "E", 4.9)
    f.picture("L0", "W", 5.0, 1.8, "Picture_Map")
    f.put("Pram_A", 8.55, 6.1, yaw=12)
    f.put("Bicycle_A", 6.75, 5.9, rot=rotz(4) @ roty(-9))
    f.put("Shoes_Child", 7.4, 4.0)
    f.put("Box_A", 8.8, 3.2, yaw=10)
    f.put("Box_B", 8.75, 2.6, yaw=-6)
    f.put("Ball_A", 7.8, 5.0)
    f.pendant("L0", "Pendant_Globe", y=2.2)
    f.pendant("L0", "Pendant_Bulb", y=6.2)
    f.line("L0", "MW_PaintCream", "MF_Quarry", "MC_White", "tiles", skirting="MW_SkirtingBrown", dado=("MW_PaintLobby", 1.3), grime=0.3, peel=0)
    for i in range(3):
        f.wall("L1", "E", 3.1 + 0.64 * i, m="Washer_A", loose=i == 2, col=True)
    f.wall("L1", "E", 0.9, m="Pipes_Riser")
    f.put("LaundryBasket_A", 11.0, 5.6)
    f.put("LaundryBasket_A", 10.2, 6.5, yaw=60)
    f.put("Airer_A", 10.4, 4.4, yaw=4)
    f.put("IroningBoard_A", 9.9, 2.6, yaw=90)
    f.put("Chair_B:Yellow", 9.8, 5.4, yaw=80)
    f.put("Clothes_Pile", 10.8, 6.9)
    f.put("Bucket_A", 9.7, 6.4)
    f.picture("L1", "W", 4.0, 1.6, "Noticeboard_A")
    f.pendant("L1", "Pendant_Bulb", y=5.6)
    f.radiator("L1", "S", 1.5)
    f.line("L1", "MW_PaintCream", "MF_LinoGreen", "MC_White", dado=("MW_TileWhite", 1.35), grime=0.3, peel=0)
    f.rubble("L0", 1, 2, 5, 0)
    f.rubble("L1", 1, 2, 4, 1)
    f.torn_services("L0", 1, 1)


@flat(0, "C")
def _(f):
    """A night nurse: the uniform ironed, the blinds down, two alarm clocks."""
    f.rooms, f.walls = ["C0", "C1", "C2"], ["nsC", "crossC", "part2"]
    f.window("C0", "S", 1.44, "window", "Green", blind=True)
    f.radiator("C0", "S", 1.44)
    f.wall("C0", "W", 4.4, m="Sofa_A:Grey", loose=True, col=True, off=0.04)["heavy"] = True
    f.put("CoffeeTable_A", 13.9, 4.9, yaw=90)
    f.put("Mug_A", 13.85, 4.8, 0.45)
    f.put("Plate_A", 13.85, 5.1, 0.45)
    f.wall("C0", "E", 6.2, m="TVStand_A", loose=True, col=True)
    f.put("TV_Flat", 15.62, 6.5, 0.47, -90)
    f.put("IroningBoard_A", 13.3, 6.9, yaw=8)
    f.put("Armchair_A:Mustard", 13.2, 1.9, yaw=160)
    f.put("FloorLamp_A", 12.65, 3.7)
    f.put("HousePlant_B", 15.2, 0.8)
    f.wall("C0", "E", 1.6, m="Bookcase_A", loose=True, col=True)
    f.put("Shoes_Adult", 15.2, 3.9, yaw=-90)
    f.put("Cushion_A:Mustard", 12.8, 4.2, 0.5)
    f.put("Cushion_A:Geo", 12.8, 5.2, 0.5)
    f.picture("C0", "W", 4.7, 1.7, "Picture_Lake")
    f.picture("C0", "W", 2.6, 1.65, "Picture_Fern")
    f.picture("C0", "E", 6.2, 1.75, "Picture_Steamer")
    f.pendant("C0", "Pendant_Shade", y=5.8)
    f.line("C0", "MW_PaintSage", "MF_CarpetGrey", "MC_White", peel=0, grime=0.14)
    f.bed("Bed_Single:White", "Mattress_Single", "Duvet_Single:Navy", 17.75, 4.28, 180, pillows=1)
    f.wall("C1", "W", 2.6, m="Wardrobe_B_Open", loose=False, col=True)
    f.put("Nightstand_A:White", 17.0, 4.45, yaw=180)
    f.put("AlarmClock_A", 16.95, 4.62, 0.575, 170)
    f.put("AlarmClock_A", 17.08, 4.62, 0.575, 195)
    f.put("Shoes_Adult", 16.7, 5.6)
    f.picture("C1", "E", 2.3, 1.7, "Picture_Line")
    f.pendant("C1", "Pendant_Shade")
    f.line("C1", "MW_PaintNavy", "MF_CarpetGrey", "MC_White", peel=0)
    front(f, "C2", "Navy", extras=(("Bicycle_A", 17.7, 2.0, 0, 5), ("Box_A", 16.3, 3.4, 0, 0), ("Box_B", 16.4, 2.7, 0, 0)))
    f.line("C2", "MW_Magnolia", "MF_CarpetGrey", "MC_White")
    f.door(15.75, 5.50, 86, off=(0.06, 0))
    f.rubble("C0", 1, 2, 6, 1)
    f.rubble("C1", 1, 1, 3, 1)
    f.torn_services("C0", 1, 0)


# ================================================================== first floor
@flat(1, "A")
def _(f):
    """Two small children. Their boots stand in a row by the kitchen door."""
    f.rooms, f.walls = ["A0", "A1", "A2"], ["crossA", "nsA", "part1"]
    f.kitchen("Blue", kids=True, wall_open=(0, 1), low=("Sink", "Drawers"), fridge=(2.2, True), table=("Table_A", "Chair_A", 3, 4.7, 6.5), splash="MW_TileWhite")
    f.put("HighChair_A", 4.0, 7.0, yaw=60)
    f.put("Cereal_A", 4.6, 6.6, 0.78)
    f.put("Plate_A", 4.8, 6.8, 0.78)
    f.put("Mug_A", 4.55, 6.3, 0.78)
    for i, m in enumerate(("Boots_Child", "Shoes_Child", "Shoes_Child")):
        fixed(f, m, T(3.02, 5.55 + 0.27 * i, 0.016) @ rotz(90 + 4 * i))
    f.picture("A2", "W", 1.7, 1.2, "Drawing_House")
    f.picture("A2", "W", 2.1, 1.15, "Drawing_Family")
    f.picture("A2", "W", 1.9, 1.7, "Calendar_A")
    f.line("A2", "MW_Ditsy", "MF_LinoCheck", "MC_White", grime=0.18)
    f.wall("A1", "W", 1.15, m="Bunk_Bed", loose=True, col=True, off=0.02)["heavy"] = True
    x = 1.95
    fixed(f, "Rug_Roads_Over", T(x, brink(f, x, 1.05), 0.018) @ rotz(5))
    f.put("Tricycle_A", 1.95, 6.6, yaw=35)
    for m, xx, y in (("ToyBlocks_A", 1.7, 6.0), ("Teddy_A", 2.2, 5.6), ("Ball_A", 1.9, 5.2), ("ToyTruck_A", 1.6, 7.0), ("Shoes_Child", 2.3, 6.2), ("Book_Open", 1.5, 5.4)):
        f.put(m, xx, y, 0.03, f.rng.uniform(0, 360))
    f.picture("A1", "E", 1.6, 1.35, "Drawing_Family")
    f.picture("A1", "E", 2.0, 1.45, "Drawing_House")
    f.picture("A1", "E", 2.4, 1.3, "Drawing_Family")
    f.pendant("A1", "Pendant_Globe", 1.8, 6.4)
    f.line("A1", "MW_Stars", "MF_CarpetBlue", "MC_Blue", peel=1.0)
    front(f, "A0", "Orange70", "Sofa_A:Brown", pics=(("N", 4.9, 1.7, "Picture_Family"), ("E", 2.0, 1.75, "Picture_Group")),
          extras=(("Teddy_A", 3.0, 2.4, 0, 0), ("ToyBlocks_A", 2.6, 2.0, 0, 0), ("LaundryBasket_A", 1.2, 1.2, 0, 0), ("Airer_A", 2.4, 1.1, 0, 10)))
    f.line("A0", "MW_Magnolia", "MF_CarpetRust", "MC_Chip", feature=("E", "MW_Orange70"))
    f.cross_doors("A")
    f.rubble("A1", 1, 1, 4, 0)
    f.rubble("A2", 1, 3, 5, 1)
    f.torn_services("A1", 1, 0)
    f.torn_services("A2", 1, 1)


@flat(1, "B")
def _(f):
    """A student: a mattress on the floor, a guitar, more bottles than plates."""
    f.rooms, f.walls = ["B0", "B1", "B2"], ["crossB", "nsB", "part1", "part2"]
    f.bathroom("White", "MW_TileWhite", "MW_PaintBlue", "MF_LinoCheck", curtain="Stars", towel="Towel_GableL:Blue")
    f.put("Bottle_A", 7.6, 5.3)
    q = f.put("Mattress_Single", 11.2, 4.5, yaw=172, col=True)
    f.on(q, "Duvet_Single:Orange", 0, 0.1, 0.18)
    f.on(q, "Pillow_A", 0.03, -0.3, 0.17, 12)
    f.wall("B1", "E", 2.6, m="Desk_A", loose=True, col=True)
    f.put("Laptop_A", 11.95, 6.7, 0.75, -80)
    f.put("Mug_A", 11.9, 7.15, 0.75)
    f.put("OfficeChair_A", 11.0, 6.8, yaw=75)
    f.wall("B1", "W", 2.2, m="Bookcase_A:White", loose=True, col=True)
    f.put("Guitar_A", 9.4, 5.6, 0.02, 25)
    f.wall("B1", "S", 0.42, m="Speaker_A", loose=True)
    f.put("Speaker_A", 12.0, 4.5, yaw=180)
    for m, x, y in (("Clothes_Pile", 9.7, 6.5), ("PizzaBox_A", 10.3, 5.9), ("PizzaBox_A", 10.1, 7.1), ("Clothes_Pile", 10.7, 7.2), ("Books_Pile", 9.0, 6.4), ("Shoes_Adult", 10.0, 5.2)):
        f.put(m, x, y, 0.02, f.rng.uniform(0, 360))
    f.litter("B1", 9, ("Bottle_A", "Bottle_A", "Can_A", "Can_A", "Mug_A"), 4.6)
    f.picture("B1", "S", 2.1, 1.75, "Poster_Ferry")
    f.picture("B1", "S", 2.9, 1.7, "Poster_Tide")
    f.picture("B1", "E", 1.4, 1.7, "Poster_Tide")
    f.picture("B1", "W", 2.95, 1.65, "Poster_Ferry")
    f.pendant("B1", "Pendant_Globe", 10.3, 6.3)
    f.line("B1", "MW_ChipLilac", "MF_CarpetGreen", "MC_Chip", grime=0.22)
    front(f, "B0", "Navy", "Sofa_A:Leather", pics=(("N", 1.2, 1.7, "Poster_Ferry"), ("E", 1.0, 1.7, "Poster_Tide")),
          extras=(("Bicycle_A", 11.6, 1.6, 0, 88), ("PizzaBox_A", 8.4, 2.4, 0.45, 20), ("Bottle_A", 8.2, 2.7, 0.45, 0), ("Bottle_A", 8.4, 2.0, 0.45, 0), ("Clothes_Pile", 9.6, 1.4, 0, 0)))
    f.line("B0", "MW_Magnolia", "MF_CarpetGreen", "MC_Nicotine", grime=0.25)
    f.cross_doors("B")
    f.rubble("B1", 1, 3, 5, 1)
    f.rubble("B2", 1, 1, 2, 0)
    f.torn_services("B1", 1, 1)


@flat(1, "C")
def _(f):
    """Moved in on Sunday. Nothing is unpacked; the last tenant's pictures have left their marks on the paper."""
    f.rooms, f.walls = ["C0", "C1", "C2"], ["nsC", "crossC", "part2"]
    for side, u, z, w, h in (("W", 1.3, 1.65, 0.7, 0.5), ("W", 2.4, 1.7, 0.4, 0.5), ("W", 4.0, 1.6, 0.9, 0.65), ("W", 5.1, 1.75, 0.36, 0.3), ("W", 5.6, 1.6, 0.36, 0.3), ("E", 1.4, 1.7, 0.5, 0.7), ("E", 6.1, 0.95, 0.84, 1.86), ("E", 6.75, 1.7, 0.3, 0.4)):
        f.mark("C0", side, "pic", u, z, w, h)
    f.radiator("C0", "W", 6.0)
    for m, x, y, z in (("Box_B", 13.0, 5.2, 0), ("Box_B", 13.0, 5.7, 0), ("Box_A", 13.05, 5.25, 0.44), ("Box_C", 13.9, 6.3, 0), ("Box_B", 14.7, 5.6, 0), ("Box_C", 14.6, 5.65, 0.44), ("Box_Open", 13.6, 5.4, 0), ("Box_B", 15.2, 6.4, 0),
                       ("Box_C", 13.4, 6.9, 0), ("Box_Open", 14.4, 7.0, 0), ("Box_A", 15.2, 6.4, 0.44), ("Box_B", 13.1, 3.9, 0), ("Box_A", 13.1, 3.9, 0.44), ("Box_B", 13.2, 1.5, 0), ("Box_A", 14.9, 1.2, 0)):
        f.put(m, x, y, z, f.rng.uniform(-14, 14))
    f.put("Chair_A:White", 14.6, 3.6, yaw=200)
    f.put("Bottle_A", 13.6, 4.6)
    f.put("Mug_A", 13.8, 4.5)
    f.put("Mattress_Double", 15.0, 1.4, rot=rotz(-90) @ rotx(-78))
    f.put("FloorLamp_A", 12.7, 7.0)
    f.pendant("C0", "Pendant_Bulb", y=5.6)
    f.line("C0", "MW_Trellis", "MF_Boards", "MC_Chip", "boards", grime=0.34, peel=1.0)
    q = f.put("Mattress_Single", 17.3, 4.6, yaw=176, col=True)
    f.on(q, "Duvet_Single:Plaid", 0, 0.05, 0.18)
    f.on(q, "Pillow_A", 0.0, -0.3, 0.17, -8)
    f.put("Suitcase_A", 16.4, 6.2, yaw=-30)
    f.put("TableLamp_A", 16.5, 4.7)
    f.put("Books_Pile", 16.4, 5.2)
    f.put("Book_Open", 16.6, 5.5)
    f.put("Box_Open", 17.6, 7.0)
    f.mark("C1", "E", "pic", 2.0, 1.6, 0.6, 0.45)
    f.mark("C1", "W", "pic", 2.6, 0.95, 0.9, 1.9)
    f.pendant("C1", "Pendant_Bulb")
    f.line("C1", "MW_Birds", "MF_Boards", "MC_Chip", "boards", grime=0.28, peel=1.0)
    front(f, "C2", "Cream", extras=(("Box_B", 16.4, 2.8, 0, 0), ("Box_A", 16.4, 2.8, 0.44, 0), ("Box_B", 17.8, 3.2, 0, 90)), lamp="Pendant_Bulb")
    f.line("C2", "MW_Ticking", "MF_Boards", "MC_Chip", "boards")
    f.door(15.75, 5.50, 84, off=(0.06, 0))
    f.rubble("C0", 1, 3, 6, 1)
    f.rubble("C1", 1, 1, 3, 0)
    f.torn_services("C0", 1, 1)


# ================================================================== second floor
@flat(2, "A")
def _(f):
    """Ana Kowalczyk, structural engineer. She had a gauge on a crack in her own west wall and slept beside it.

    Mission 1.3 happens here, so this flat is laid out by hand: the ground it needs is kept clear (f.keep), and what the
    mission moves or asks about stands in the level as actors of its own (f.actors)."""
    f.rooms, f.walls = ["A0", "A1", "A2"], ["crossA", "nsD", "part1"]
    f.sides = {("A1", "E"): "nsD", ("A2", "W"): "nsD"}
    strip = (3.20, 5.42, 6.50, 8.02)                       # 2.2 x 1.5 m at the edge for the stretcher
    f.keep = [strip, (2.82, 3.88, 4.27, 6.60), (0.30, 2.74, 4.86, 5.96), (0.30, 0.95, 4.75, 6.65), (2.80, 5.00, 2.90, 4.15)]
    f.holes = [(3.72, 6.16, 0.5)]                          # the ceiling is down where the cables come out

    # ------------------------------------------------ the kitchen: new, grey, exact; the cooker has gone for a walk
    f.wall("A2", "S", 2.82, m="Kitchen_Sink:Grey", col=True)
    f.wall("A2", "S", 1.92, m="Kitchen_Drawers:Grey", col=True)
    for i, u in enumerate((3.12, 2.52, 1.92)):
        f.wall("A2", "S", u, z=1.42, m="Kitchen_%s:Grey" % ("Wall_Open" if i == 1 else "Wall"), col=True)
    f.shell.lining((0, 4.25, 0), (1, 0, 0), (0, 1, 0), "MW_TileMetro", 3.92, 6.24, 0.86, 1.43, lift=0.019, grime=0.2)
    f.mark("A2", "S", "soot", 1.33, 1.3, 0.4)
    fixed(f, "Cooker_A", T(4.36, 5.02, 0.016) @ rotz(203), True)
    f.wall("A2", "E", 0.86, m="Pipes_Riser")
    f.wall("A2", "E", 0.55, z=1.36, m="Boiler_A", col=True)
    for u in (1.92, 3.2):
        f.wall("A2", "S", u, z=1.1, off=0.008, m="Socket_Double")
    f.wall("A2", "E", 1.62, m="Fridge_A", col=True, off=0.01)
    fixed(f, "Table_A:White", T(5.84, 6.52, 0.016) @ rotz(91), True)
    fixed(f, "HousePlant_A", T(5.80, 6.75, 0.77))
    fixed(f, "Chair_A:White", T(5.28, 5.72, 0.22) @ rotz(38) @ rotx(-92), True)
    fixed(f, "Chair_A:White", T(5.30, 6.28, 0.016) @ rotz(-70), True)
    for m, x, y, z in (("Kettle_A", 4.75, 4.55, 0.9), ("Toaster_A", 5.98, 4.42, 0.9), ("Mug_A", 4.95, 4.62, 0.9), ("Plate_A", 5.9, 4.6, 0.9), ("Pan_A", 5.0, 5.2, 0.02), ("Bottle_A", 6.05, 4.42, 0.9), ("Microwave_A", 4.72, 4.27, 0.9)):
        f.put(m, x, y, z, 180 if m == "Microwave_A" else f.rng.uniform(0, 360))
    f.radiator("A2", "W", 2.32, 0.8)
    f.picture("A2", "E", 2.75, 1.7, "Picture_Fern")
    f.pendant("A2", "Pendant_Metal", 4.9, 5.75)
    f.line("A2", "MW_PaintWhite", "MF_Laminate", "MC_White", "boards", grime=0.06, peel=0)
    # gas: down the wall beside the door, the cock at 1.30 m, torn off where the cooker stood
    gx = 3.81
    fixed(f, "Gas_Pipe_Torn", T(gx, 4.264, 0.012) @ rotz(180))
    f.actors.append(dict(label="TD_Home_2A_GasCock", tag="TD_AnaGasCock", mesh="Gas_Cock", M=T(gx, 4.264 + 0.047, 1.312) @ rotz(180), move=True))
    # the live cables, on the straight way from the edge to her door
    f.actors.append(dict(label="TD_Home_2A_Cables", tag="TD_AnaCables", mesh="Cables_Live", M=T(3.72, 6.16, 2.74) @ rotx(10), move=True))
    # a concrete upstand at the end of the wall, its steel standing out of it
    fixed(f, "WallStub_RC", T(2.75, 7.50, 0.012), True)

    # ------------------------------------------------ her office and spare bed
    fixed(f, "Desk_Trestle", T(1.74, 4.262, 0.016) @ rotz(180), True)            # in front of the door they never used
    fixed(f, "Monitor_A", T(1.60, 4.30, 0.757) @ rotz(176))
    fixed(f, "Laptop_A", T(2.06, 4.52, 0.757) @ rotz(168))
    fixed(f, "Mug_A", T(1.24, 4.62, 0.757) @ rotz(40))
    fixed(f, "Drawings_Roll", T(2.50, 4.42, 0.016) @ rotz(8), True)
    for x, y, a in ((1.55, 5.02, 14), (2.05, 5.50, -32)):
        fixed(f, "Drawing_Roll_Loose", T(x, y, 0.014) @ rotz(a))
    fixed(f, "SpiritLevel_A", T(1.92, 5.72, 0.016) @ rotz(-9) @ rotx(90))
    f.wall("A1", "E", 0.36, z=1.72, m="Hook_HardHat")
    f.wall("A1", "W", 1.75, z=1.62, m="Shelf_Truss")
    f.wall("A1", "W", 1.02, z=1.30, m="CrackGauge_A")
    f.wall("A1", "W", 0.52, z=1.38, m="Drawing_Log")
    f.wall("A1", "S", 0.42, z=1.66, m="Drawing_Survey")
    f.wall("A1", "S", 2.06, z=2.28, m="Drawing_Truss")
    f.door(2.44, 4.262, 180)                                                      # shut, behind the desk
    f.actors.append(dict(label="TD_Home_2A_Wardrobe", tag="TD_AnaWardrobe", mesh="Wardrobe_C",
                         M=T(2.20, 6.36, 0.018) @ roty(4.3) @ T(0, 0, 0.545) @ rotz(-90) @ rotx(90), move=True))
    f.mark("A1", "E", "pic", 2.11, 0.9, 0.8, 1.8)                                 # where the wardrobe stood
    # the spare bed has run to the edge and lies across the open side; the ceiling hangs in front of it
    b = fixed(f, "Bed_Single:White", T(0.44, 7.90, 0.016) @ rotz(93), True)
    q = f.on(b, "Mattress_Single", 0.10, -0.03, 0.30, rot=rotz(1.5) @ roty(-3))
    f.on(q, "Pillow_A", -0.05, -0.3, 0.18, 21)
    fixed(f, "Duvet_Over:Geo", T(1.62, max(8.50, brink(f, 1.62, 1.5)), 0.47) @ rotz(183))
    fixed(f, "Ceiling_Hanging", T(1.48, 7.02, 2.735) @ rotx(10) @ rotz(180), True)
    f.pendant("A1", "Pendant_Metal", 1.3, 5.3)
    f.line("A1", "MW_GeoGrey", "MF_Laminate", "MC_White", "boards", peel=0.0, grime=0.06)

    # ------------------------------------------------ the front room, and the fuse board just through the door
    front(f, "A0", "Teal", "Sofa_A:Teal", tv="TV_Flat", lamp="Pendant_Metal", pics=(("W", 3.3, 1.7, "Picture_City"),), extras=(("HousePlant_B", 5.7, 0.8, 0, 0), ("Cushion_A:Teal", 5.6, 2.0, 0.5, 0)))
    f.actors.append(dict(label="TD_Home_2A_FuseBoard", tag="TD_AnaFuseBoard", mesh="FuseBoard_A", M=T(4.22, 4.15 - 0.014, 1.56), move=False))
    f.line("A0", "MW_PaintWhite", "MF_Laminate", "MC_White", "boards", feature=("E", "MW_Leaves"), grime=0.05)
    f.door(2.97, 4.27, 84)
    for x, y, a in ((5.6, 7.8, 20), (2.4, 6.75, 70), (4.9, 5.95, 200)):
        f.items.append(dict(m="Debris_Chunks", M=T(x, y, 0.014) @ rotz(a), loose=False, col=False, child=None, snag=False))
    f.rubble("A2", 0, 0, 0, 0)
    f.rubble("A1", 0, 0, 2, 0)
    f.torn_services("A2", 0, 1)

    low = (3.72, 6.16 + 1.66 * 0.1736, 2.74 - 1.66 * 0.9848)
    f.mission = dict(
        ana=dict(at=(0.62, 5.76, 0.012), yaw=(0.0, -1.0), actor_yaw=(0.0, 1.0), note="under her hips; her place on the floor is 1.75 x 0.60 m against the west wall; yaw points from her feet to her head, actor_yaw is for a model whose head points to its local -X; the floor falls 10 degrees towards her feet (roll as PIV_HC_Hinge); the wardrobe lies across her legs, from 0.20 m below the hips to 1.00 m",
                 corners=((0.32, 4.84, 0.012), (0.92, 4.84, 0.012), (0.92, 6.59, 0.012), (0.32, 6.59, 0.012))),
        kneel=dict(at=(1.34, 5.52, 0.012), yaw=(-1.0, 0.0), note="room to kneel beside her, facing her"),
        block=dict(at=(1.12, 5.88, 0.012), note="where the wooden block goes, against the wardrobe's near edge; SM_Home_Timber_Block is 30 x 10 x 10 cm"),
        wardrobe=dict(actor="TD_Home_2A_Wardrobe", tag="TD_AnaWardrobe", at=(1.30, 6.36, 0.35), note="lies on its doors across her legs, from a hand above the knee to a hand above the ankle, its top end to the west, 10 to 14 cm clear of the floor there; its actor origin is the middle of its foot's back edge, so lift it at the west end: a pitch about its foot"),
        gas_break=dict(at=(gx + 0.27, 4.264 + 0.21, 0.342), note="the torn end of the pipe"),
        gas_cock=dict(at=(gx, 4.31, 1.312), actor="TD_Home_2A_GasCock", tag="TD_AnaGasCock", note="lever along the pipe is open; a quarter turn about the actor's own Y shuts it"),
        cables=dict(at=low, actor="TD_Home_2A_Cables", tag="TD_AnaCables", note="lowest bare end"),
        fuse_board=dict(at=(4.22, 4.03, 1.56), actor="TD_Home_2A_FuseBoard", tag="TD_AnaFuseBoard", note="front room, on the wall just to the right of the kitchen door as you face it from inside; the main switch is the red one"),
        clear_strip=dict(at=((strip[0] + strip[1]) / 2, (strip[2] + strip[3]) / 2, 0.012), corners=((strip[0], strip[2], 0.012), (strip[1], strip[2], 0.012), (strip[1], strip[3], 0.012), (strip[0], strip[3], 0.012)), note="nothing stands or lies in it"),
        doors=dict(corners=((2.75, 5.33, 0.012), (3.32, 4.20, 0.012)), note="the middle of the door to her room, then of the door to the front room"),
        anchors=[
            dict(name="column", group="edge", at=(6.30, 7.40, 0.9), good=True, verdict="The frame's own column, 30 by 30, cast with the slabs. The steel in the corner is sound. That holds."),
            dict(name="upstand", group="edge", at=(2.75, 7.50, 0.7), good=True, verdict="A concrete upstand, one piece with the floor, bars as thick as a finger. That holds."),
            dict(name="radiator", group="edge", at=(2.90, 6.57, 0.5), good=False, verdict="Two brackets, four screws, old plaster. It would come with you."),
            dict(name="sink_unit", group="edge", at=(5.62, 4.86, 0.8), good=False, verdict="Chipboard and two screws to the wall. No.")])



@flat(2, "B")
def _(f):
    """The bed is half out of the room; the covers hang down over the floor below."""
    f.rooms, f.walls = ["B0", "B1", "B2"], ["crossB", "nsB", "part1", "part2"]
    f.bathroom("Pink", "MW_TilePink", "MW_PaintPink", "MF_CarpetPink", curtain="White", towel="Towel_GableL:Red", dado=1.5)
    x = 10.55
    e = min(edge(f, x - 0.6), edge(f, x + 0.6), edge(f, x))
    b = fixed(f, "Bed_Double", T(x, e - 1.2, 0.016) @ rotz(174), True)
    q = f.on(b, "Mattress_Double", 0.03, -0.12, 0.28, rot=rotz(-3) @ rotx(1.5))
    f.on(b, "Duvet_Over", 0.05, -2.02, 0.5, 2)
    f.on(q, "Pillow_A", -0.34, -0.3, 0.19, 24)
    f.on(q, "Pillow_A", 0.38, -0.5, 0.19, -31)
    f.mark("B1", "S", "pic", x - 8.36 + 0.1, 0.75, 1.5, 0.52)                        # where the headboard stood
    f.picture("B1", "S", 2.3, 1.75, "Picture_Sea")
    fixed(f, "Wardrobe_A", T(9.15, 5.0, 0.63) @ rotz(172) @ rotx(89.2), True)
    f.chest("B1", "E", 1.2, ":Dark", runs=(0.0, 0.05, 0.02, 0.12))
    f.put("TableLamp_A", 11.9, 5.2, 0.96)
    f.put("Nightstand_A", 11.75, 6.3, yaw=130)
    f.put("Nightstand_A", 9.2, 7.2, yaw=200)
    f.put("Book_Open", 11.4, 6.9)
    f.put("Shoes_Adult", 11.6, 7.3)
    f.put("Clothes_Pile", 9.0, 6.6)
    f.picture("B1", "W", 2.35, 1.65, "Picture_Wedding")
    f.picture("B1", "E", 2.4, 1.7, "Mirror_A")
    f.radiator("B1", "E", 2.6)
    f.pendant("B1", "Pendant_Shade", 10.3, 6.2)
    f.line("B1", "MW_Birds", "MF_CarpetBeige", "MC_White", peel=1.0, fresh=((9.86, 11.26, 4.26, 6.25), (8.5, 9.75, 4.26, 4.85)))
    front(f, "B0", "Red", "Sofa_A:Red", pics=(("N", 1.2, 1.7, "Picture_Autumn"), ("E", 1.0, 1.7, "Picture_Group")), extras=(("Armchair_A:Green", 10.8, 2.4, 0, -120), ("HousePlant_A", 11.6, 0.8, 0, 0)))
    f.line("B0", "MW_Stripe", "MF_CarpetBeige", "MC_White")
    f.cross_doors("B")
    f.rubble("B1", 1, 2, 5, 1)
    f.rubble("B2", 1, 1, 3, 0)
    f.torn_services("B1", 1, 0)
    f.torn_services("B2", 1, 1)


@flat(2, "C")
def _(f):
    """The table was laid the night before the party. She is six in the morning."""
    f.rooms, f.walls = ["C0", "C1", "C2"], ["nsC", "crossC", "part2"]
    f.window("C0", "S", 1.44, "balcony", "Mustard")
    fixed(f, "Banner_Birthday", T(14.02, 7.05, 2.42) @ rotx(10) @ rotz(180))
    for i, (x, y) in enumerate(((12.62, 7.05), (15.46, 7.05), (15.3, 5.6), (12.7, 5.2))):
        fixed(f, "Balloon_A", T(x, y, 2.45 - 0.04 * i) @ rotx(10) @ rotz(70 * i))
    # the party table stays where it was laid: its feet are in the pile of the carpet and its cloth is caught under them
    for y in (4.9, 6.03):
        fixed(f, "Table_A", T(13.75, y, 0.016) @ rotz(90), True)
    fixed(f, "TableCloth_A", T(13.75, 5.46, 0.768))
    fixed(f, "Cake_A", T(13.75, 5.79, 0.775) @ rotz(20))
    for i in range(6):
        y = 4.65 + (i // 2) * 0.72
        s = -1 if i % 2 else 1
        fixed(f, "Plate_A", T(13.75 + s * 0.22, y + 0.05, 0.776))
        fixed(f, "PartyHat_A", T(13.75 + s * 0.22, y + 0.05, 0.782) @ rotz(40 * i) @ (rotx(84) if i in (1, 4) else rotx(0)))
        fixed(f, "Mug_A", T(13.75 + s * (0.12 if i in (2, 3) else 0.1), y + (-0.17 if i in (2, 3) else 0.2), 0.776) @ rotz(60 * i))
        if i < 5:
            f.put("Chair_A", 13.75 + s * 0.66, y, yaw=-90 * s + f.rng.uniform(-9, 9))
    for m, x, y in (("Gift_A", 15.2, 5.0), ("Gift_A", 15.3, 5.4), ("Gift_A", 15.15, 5.8), ("Ball_A", 14.7, 6.9)):
        f.put(m, x, y, 0.0, f.rng.uniform(0, 90))
    f.wall("C0", "E", 6.4, m="Sideboard_A", loose=False, col=True)
    f.wall("C0", "W", 1.5, m="Sofa_A:Cream", loose=True, col=True, off=0.04)["heavy"] = True
    f.put("HousePlant_B", 15.2, 0.8)
    f.wall("C0", "E", 1.4, m="Bookcase_A", loose=True, col=True)
    f.picture("C0", "W", 4.6, 1.65, "Picture_Family")
    f.picture("C0", "W", 5.3, 1.7, "Picture_Wave")
    f.picture("C0", "E", 6.3, 1.7, "Drawing_Family")
    f.picture("C0", "E", 6.7, 1.6, "Drawing_House")
    f.radiator("C0", "W", 3.3)
    f.pendant("C0", "Pendant_Globe", 13.9, 5.4)
    f.line("C0", "MW_PaintYellow", "MF_CarpetBeige", "MC_White", grime=0.12)
    f.bed("Bed_Single:White", "Mattress_Single", "Duvet_Single:Stars", 17.75, 4.28, 180, pillows=1)
    x = 16.75
    fixed(f, "Rug_Roads_Over", T(x, brink(f, x, 1.05), 0.018) @ rotz(-6))
    f.chest("C1", "W", 2.6, ":White", runs=(0.0, 0.02, 0.0, 0.03))
    for m, xx, y in (("Teddy_A", 17.0, 5.0), ("ToyBlocks_A", 16.6, 6.6), ("ToyTruck_A", 17.1, 7.0), ("Ball_A", 16.4, 6.0), ("Book_Open", 16.9, 5.7), ("Shoes_Child", 16.2, 7.2)):
        f.put(m, xx, y, 0.03, f.rng.uniform(0, 360))
    f.picture("C1", "E", 2.4, 1.4, "Drawing_House")
    f.picture("C1", "E", 2.8, 1.5, "Drawing_Family")
    f.picture("C1", "W", 1.7, 1.45, "Drawing_Family")
    f.pendant("C1", "Pendant_Globe")
    f.line("C1", "MW_Balloons", "MF_CarpetPink", "MC_White", peel=1.0)
    front(f, "C2", "Leaves", extras=(("Bed_Double:Pine", 17.0, 1.0, 0, 180),))
    f.line("C2", "MW_Ditsy", "MF_CarpetBeige", "MC_White")
    f.door(15.75, 5.50, 88, off=(0.06, 0))
    f.rubble("C0", 1, 1, 5, 0)
    f.rubble("C1", 1, 1, 3, 0)
    f.torn_services("C0", 1, 0)


# ================================================================== third floor
@flat(3, "A")
def _(f):
    """Empty since spring and being done up: half the old paper is off, the first wall is green."""
    f.rooms, f.walls = ["A0", "A1", "A2"], ["crossA", "nsA", "part1"]
    f.kitchen("Pine", wall_open=(0, 1, 2), low=("Sink", "Open"), hob=False, fridge=None, splash="MW_TileOrange", pend="Pendant_Bulb", bare=True)
    f.put("StepLadder_A", 5.2, 6.3, yaw=30)
    f.put("PastingTable_A", 4.4, 5.9, yaw=94)
    for m, x, y in (("PaintTin_A", 3.4, 6.4), ("PaintTin_A", 3.7, 6.6), ("PaintTin_A", 5.7, 6.9), ("RollerTray_A", 3.6, 7.1), ("Bucket_A", 5.6, 5.6)):
        f.put(m, x, y, 0, f.rng.uniform(0, 360))
    f.mark("A2", "E", "pic", 2.0, 0.83, 0.6, 1.66)
    f.mark("A2", "W", "peel", 1.55, 2.08, 1.2)
    f.mark("A2", "E", "peel", 2.4, 2.93, 0.8)
    f.line("A2", "MW_Orange70", "MF_Lino70", "MC_Nicotine", peel=0, grime=0.34)
    f.put("StepLadder_A", 1.1, 6.0, yaw=80)
    f.put("DustSheet_A", 1.2, 5.0, yaw=8, loose=False)
    for m, x, y in (("PaintTin_A", 2.2, 5.9), ("PaintTin_A", 2.3, 6.2), ("RollerTray_A", 1.9, 6.6)):
        f.put(m, x, y, 0, f.rng.uniform(0, 360))
    f.mark("A1", "W", "peel", 1.6, 2.13, 1.1)
    f.mark("A1", "W", "pic", 0.9, 1.6, 0.6, 0.45)
    f.pendant("A1", "Pendant_Bulb")
    f.line("A1", {"*": "MW_Flower70", "S": "MW_PaintSage", "E": "MW_PaintSage"}, "MF_Boards", "MC_White", "boards", peel=0, grime=0.3)
    front(f, "A0", "Cream", rad=True, lamp="Pendant_Bulb", extras=(("StepLadder_A", 3.2, 2.0, 0, 20), ("PaintTin_A", 2.4, 2.2, 0, 0), ("Bucket_A", 4.4, 1.6, 0, 0)))
    f.mark("A0", "E", "pic", 1.6, 1.6, 0.9, 0.6)
    f.line("A0", "MW_Flower70", "MF_Boards", "MC_White", "boards", grime=0.3)
    f.cross_doors("A")
    f.rubble("A1", 1, 2, 4, 1)
    f.rubble("A2", 1, 3, 5, 1)
    f.torn_services("A1", 1, 0)
    f.torn_services("A2", 1, 1)


@flat(3, "B")
def _(f):
    """A dressmaker. The dummy has walked to the edge and stands there looking out."""
    f.rooms, f.walls = ["B0", "B1", "B2"], ["crossB", "nsB", "part1", "part2"]
    f.bathroom("Avocado", "MW_TileGreen", "MW_PaintCream", "MF_CarpetGreen", curtain="Green", dado=1.45)
    x = 11.05
    fixed(f, "DressForm_A", T(x, edge(f, x) - 0.36, 0.02) @ rotz(172) @ rotx(-3.0), True)
    f.put("Table_A:Dark", 9.6, 6.0, yaw=88, col=True)
    f.put("SewingMachine_A", 9.55, 5.9, 0.78, 95)
    f.put("Chair_A:Dark", 10.4, 6.0, yaw=-80)
    f.wall("B1", "S", 3.0, m="Wardrobe_B_Open", loose=False, col=True)
    f.wall("B1", "E", 1.7, m="Bookcase_A:Dark", loose=True, col=True)
    f.put("Armchair_A:Mustard", 11.6, 6.9, yaw=-60)
    f.put("IroningBoard_A", 9.0, 7.0, yaw=95)
    for m, xx, y in (("Clothes_Pile", 10.3, 7.2), ("Clothes_Pile", 9.8, 6.9), ("Box_Open", 8.9, 5.0), ("Clothes_Pile", 10.9, 5.6), ("LaundryBasket_A", 10.5, 5.2)):
        f.put(m, xx, y, 0.02, f.rng.uniform(0, 360))
    f.picture("B1", "W", 2.6, 1.65, "Mirror_A")
    f.picture("B1", "E", 2.6, 1.7, "Picture_Still")
    f.pendant("B1", "Pendant_Metal", 9.8, 6.1)
    f.line("B1", "MW_Leaves", "MF_Parquet", "MC_White", "tiles", peel=1.0, grime=0.12)
    front(f, "B0", "Ditsy", "Sofa_A:Green", pics=(("N", 1.2, 1.7, "Picture_Poppies"), ("E", 1.0, 1.7, "Picture_Moths")), extras=(("HousePlant_A", 11.6, 0.8, 0, 0),))
    f.line("B0", "MW_Trellis", "MF_CarpetGreen", "MC_White")
    f.cross_doors("B")
    f.rubble("B1", 1, 2, 4, 0)
    f.rubble("B2", 1, 1, 3, 1)
    f.torn_services("B1", 1, 1)


@flat(3, "C")
def _(f):
    """A piano teacher. The piano is on wheels; it stopped with a third of itself in the air."""
    f.rooms, f.walls = ["C0", "C1", "C2"], ["nsC", "crossC", "part2"]
    f.window("C0", "S", 1.44, "balcony", "Red")
    e = edge(f, 12.9)
    fixed(f, "Piano_Upright", T(12.66, e - 0.28, 0.016) @ rotz(83), True)
    f.mark("C0", "W", "pic", 5.0, 0.62, 1.5, 1.24)
    f.put("PianoStool", 13.6, 6.6, yaw=70)
    for i in range(6):
        fixed(f, "Sheet_Music", T(13.3 + 0.28 * i * (0.6 + 0.5 * (i % 2)), 5.6 + 0.37 * (i % 5), 0.02 + 0.001 * i) @ rotz(37 * i))
    x = 14.4
    fixed(f, "Rug_Persian_Over", T(x, brink(f, x, 1.5), 0.018) @ rotz(-4))
    f.wall("C0", "E", 6.0, m="Bookcase_A:Dark", loose=False, col=True)
    f.put("Armchair_A:Plaid", 14.9, 4.7, yaw=-100)
    f.put("FloorLamp_A", 15.2, 3.9)
    f.wall("C0", "W", 1.6, m="Sideboard_A", loose=True, col=True)
    f.put("TableLamp_A", 12.65, 1.6, 0.78)
    f.put("HousePlant_B", 15.1, 0.8)
    f.litter("C0", 5, ("Books_Pile", "Book_Open", "Book_Open"), 4.4)
    f.picture("C0", "W", 4.5, 1.75, "Picture_Grandad")
    f.picture("C0", "W", 5.4, 1.7, "Picture_Snow")
    f.picture("C0", "W", 2.0, 1.7, "Picture_Still")
    f.picture("C0", "E", 4.2, 1.7, "Mirror_A")
    f.radiator("C0", "W", 3.4)
    f.pendant("C0", "Pendant_Chandelier", y=5.6)
    f.line("C0", "MW_DamaskGreen", "MF_Parquet", "MC_Chip", "tiles", skirting="MW_SkirtingBrown", peel=1.0, grime=0.2)
    f.wall("C1", "S", 1.7, m="Bookcase_A:Dark", loose=True, col=True)
    f.wall("C1", "S", 0.8, m="Bookcase_A:Dark", loose=True, col=True)
    f.wall("C1", "E", 2.2, m="Desk_A", loose=True, col=True)
    f.put("TableLamp_A", 18.0, 6.8, 0.76)
    f.put("Chair_A:Dark", 17.2, 6.5, yaw=70)
    f.litter("C1", 8, ("Books_Pile", "Book_Open", "Books_Pile"), 4.8)
    f.picture("C1", "E", 1.2, 1.7, "Picture_Boats")
    f.pendant("C1", "Pendant_Shade")
    f.line("C1", "MW_PaintBlue", "MF_Parquet", "MC_Chip", "tiles", skirting="MW_SkirtingBrown", peel=1.0)
    front(f, "C2", "Red", extras=(("Bed_Single", 17.6, 0.9, 0, 180), ("Nightstand_A", 16.6, 0.9, 0, 180)))
    f.line("C2", "MW_Rosebud", "MF_CarpetRust", "MC_Chip")
    f.door(15.75, 5.50, 82, off=(0.06, 0))
    f.rubble("C0", 1, 2, 5, 1)
    f.rubble("C1", 1, 1, 3, 0)
    f.torn_services("C0", 1, 0)


# ================================================================== fourth floor
@flat(4, "A")
def _(f):
    """A painter: the wall between the two back rooms is gone and everything happens in one."""
    f.rooms, f.walls = ["A0", "A9"], ["crossA", "part1"]
    f.kitchen("Green", wall_open=(1,), low=("Sink", "Base"), fridge=(2.4, True), table=("Table_A", "Chair_A", 2, 4.9, 6.6), splash="MW_TileBlue", pend="Pendant_Metal")
    for m in list(f.marks):
        if m[0] == "A2" and m[1] in "SE":
            f.marks[("A9", m[1])] = [(t, ((q[0] + 2.5 if m[1] == "S" else q[0]),) + tuple(q[1:])) for t, q in f.marks.pop(m)]
    q = f.put("Mattress_Double", 1.35, 4.6, yaw=183, col=True)
    f.on(q, "Duvet_Double:Leaves", 0, 0.0, 0.2)
    f.on(q, "Pillow_A", -0.3, -0.3, 0.19, 9)
    x = 2.6
    fixed(f, "Easel_A", T(x, edge(f, x) - 0.75, 0.016) @ rotz(196), True)
    for i, (n, xx) in enumerate((("Picture_Abstract", 0.7), ("Picture_Wave", 1.2), ("Picture_Line", 1.9), ("Picture_Blocks", 2.3))):
        f.put(n, xx, 7.0 + 0.12 * i, f.PIC[n][1] / 2 + 0.02, rot=rotz(190 - 12 * i) @ rotx(-14))
    for m, xx, y in (("PaintTin_A", 3.1, 6.6), ("PaintTin_A", 3.3, 7.0), ("Bucket_A", 2.0, 6.7), ("RollerTray_A", 3.4, 6.2), ("Stool_A", 3.2, 5.8), ("Bottle_A", 2.4, 5.8), ("Clothes_Pile", 0.8, 6.8)):
        f.put(m, xx, y, 0.02, f.rng.uniform(0, 360))
    f.picture("A9", "W", 1.8, 1.7, "Picture_Abstract")
    f.picture("A9", "W", 2.7, 1.6, "Picture_Blocks")
    f.picture("A9", "E", 3.0, 1.75, "Picture_Line")
    f.pendant("A9", "Pendant_Globe", 1.7, 6.0)
    f.line("A9", "MW_PaintWhite", "MF_Boards", "MC_White", "boards", peel=0, grime=0.16)
    front(f, "A0", "Mustard", "Sofa_A:Green", pics=(("N", 4.9, 1.7, "Picture_Abstract"),), lamp="Pendant_Globe", extras=(("Easel_A", 2.4, 1.6, 0, 200), ("HousePlant_B", 5.7, 0.8, 0, 0)))
    f.line("A0", "MW_PaintWhite", "MF_Boards", "MC_White", "boards")
    f.cross_doors("A")
    f.rubble("A9", 2, 4, 8, 1)
    f.torn_services("A9", 2, 1)


@flat(4, "B")
def _(f):
    """He was up: the set is on its face and the sofa went after it."""
    f.rooms, f.walls = ["B0", "B1", "B2"], ["crossB", "nsB", "part1", "part2"]
    f.bathroom("Blue", "MW_TileBlue", "MW_PaintWhite", "MF_LinoCheck", curtain="White", towel="Towel_GableL:Red")
    x = 10.0
    e = min(edge(f, x - 0.8), edge(f, x + 0.8), edge(f, x))
    fixed(f, "Sofa_A:Grey", T(x, e - 0.62, 0.016) @ rotz(183), True)
    fixed(f, "Cushion_A:Geo", T(x + 0.5, e - 0.22, 0.47) @ rotz(20))
    fixed(f, "Blanket_Over", T(x - 0.35, e + 0.26, 0.475) @ rotz(3))
    f.wall("B1", "S", 2.6, m="TVStand_A", loose=True, col=True)
    f.put("TV_Flat", 10.9, 5.2, 0.05, rot=rotz(180) @ rotx(82))
    f.wall("B1", "E", 2.0, m="Desk_A", loose=True, col=True)
    f.put("Monitor_A", 12.15, 6.0, 0.76, -90)
    f.put("Monitor_A", 12.15, 6.55, 0.76, -76)
    f.put("OfficeChair_A", 11.2, 6.4, yaw=80)
    f.put("Speaker_A", 9.0, 4.5, yaw=180)
    for m, xx, y in (("PizzaBox_A", 9.3, 5.8), ("Clothes_Pile", 8.9, 6.6), ("Shoes_Adult", 9.6, 5.6), ("PizzaBox_A", 11.3, 7.1)):
        f.put(m, xx, y, 0.02, f.rng.uniform(0, 360))
    f.litter("B1", 9, ("Can_A", "Can_A", "Can_A", "Bottle_A", "Mug_A"), 4.6)
    f.picture("B1", "S", 1.6, 1.75, "Poster_Ferry")
    f.picture("B1", "W", 2.5, 1.7, "Poster_Tide")
    f.pendant("B1", "Pendant_Globe", 10.3, 5.8)
    f.line("B1", "MW_PaintNavy", "MF_CarpetGrey", "MC_White", peel=0, grime=0.14)
    front(f, "B0", "Grey", "Sofa_A:Brown", tv="TV_CRT", extras=(("Box_A", 11.4, 1.0, 0, 0),))
    f.line("B0", "MW_Magnolia", "MF_CarpetGrey", "MC_White")
    f.cross_doors("B")
    f.rubble("B1", 1, 2, 5, 1)
    f.rubble("B2", 1, 1, 3, 0)
    f.torn_services("B1", 1, 0)
    f.torn_services("B2", 0, 1)


@flat(4, "C")
def _(f):
    """A widow with her plants and an empty cage; his room is as he left it."""
    f.rooms, f.walls = ["C0", "C1", "C2"], ["nsC", "crossC", "part2"]
    f.window("C0", "S", 1.44, "balcony", "Leaves")
    fixed(f, "Birdcage_A", T(14.9, 6.9, 2.73) @ rotx(10) @ rotz(150))
    f.put("Armchair_A:Roses", 13.2, 6.1, yaw=60)
    f.put("Armchair_A:Green", 13.1, 4.6, yaw=95)
    f.put("SideTable_A", 13.1, 5.4)
    f.put("Telephone_A", 13.1, 5.35, 0.54, 90)
    f.wall("C0", "E", 5.9, m="Sideboard_A", loose=True, col=True)
    f.put("TV_CRT", 15.66, 6.2, 0.77, -90)
    f.put("HousePlant_A", 15.45, 6.75, 0.78)
    for m, x, y in (("HousePlant_B", 15.0, 1.0), ("HousePlant_B", 12.8, 0.9), ("HousePlant_A", 13.6, 0.8), ("HousePlant_A", 14.3, 0.9), ("HousePlant_A", 12.9, 7.1), ("HousePlant_A", 14.0, 6.9), ("HousePlant_B", 14.9, 4.9)):
        f.put(m, x, y, 0, f.rng.uniform(0, 360))
    f.put("CoffeeTable_A", 14.1, 5.2, yaw=90)
    f.put("Mug_A", 14.05, 5.1, 0.45)
    x = 14.0
    fixed(f, "Rug_Persian_Over", T(x, brink(f, x, 1.5), 0.018) @ rotz(3))
    for side, u, z, n in (("W", 4.4, 1.7, "Picture_Wedding"), ("W", 4.9, 1.75, "Picture_Child"), ("W", 5.4, 1.65, "Picture_Land"), ("W", 6.1, 1.75, "Picture_Poppies"), ("E", 6.6, 1.7, "Picture_Autumn"), ("E", 6.0, 1.75, "Picture_Grandad"), ("W", 1.6, 1.7, "Mirror_A")):
        f.picture("C0", side, u, z, n)
    f.radiator("C0", "W", 3.0)
    f.pendant("C0", "Pendant_Chandelier", y=5.4)
    f.line("C0", "MW_Rosebud", "MF_Axminster", "MC_Nicotine", skirting="MW_SkirtingBrown", peel=1.0, grime=0.22)
    f.bed("Bed_Single", "Mattress_Single", "Duvet_Single:Plaid", 17.75, 4.28, 180, pillows=1)
    f.wall("C1", "W", 2.7, m="Wardrobe_A", loose=False, col=True)
    f.put("Nightstand_A", 16.95, 4.45, yaw=180)
    f.put("TableLamp_A", 16.95, 4.62, 0.575)
    f.put("Shoes_Adult", 16.8, 5.4)
    f.picture("C1", "E", 1.9, 1.7, "Picture_Steamer")
    f.picture("C1", "S", 1.6, 1.7, "Picture_Map")
    f.pendant("C1", "Pendant_Shade")
    f.line("C1", "MW_Ticking", "MF_CarpetGreen", "MC_Nicotine", skirting="MW_SkirtingBrown", peel=1.0)
    front(f, "C2", "Roses", extras=(("Bed_Double", 17.0, 1.0, 0, 180), ("HousePlant_A", 16.2, 3.4, 0, 0)))
    f.line("C2", "MW_Damask", "MF_CarpetPink", "MC_Nicotine")
    f.door(15.75, 5.50, 86, off=(0.06, 0))
    f.rubble("C0", 1, 2, 5, 1)
    f.rubble("C1", 1, 1, 3, 1)
    f.torn_services("C0", 1, 1)


# ================================================================== top floor
@flat(5, "A")
def _(f):
    """The baby is five weeks old; the washing never stops."""
    f.rooms, f.walls = ["A0", "A1", "A2"], ["crossA", "nsA", "part1"]
    f.kitchen("Orange", wall_open=(0,), low=("Sink", "Base"), fridge=(1.95, True), table=("Table_A", "Chair_B:Yellow", 3, 4.6, 6.6), splash="MW_TileWhite", washer=True)
    f.put("Airer_A", 3.5, 6.5, yaw=70)
    f.put("LaundryBasket_A", 5.7, 6.7)
    f.picture("A2", "E", 2.7, 1.7, "Picture_Child")
    f.picture("A2", "W", 2.6, 1.7, "Calendar_A")
    f.line("A2", "MW_Flower70", "MF_LinoRed", "MC_White", peel=1.0, grime=0.2, cdamp=((4.0, 5.6, 0.9),))
    fixed(f, "Cot_A", T(0.72, 5.0, 0.016) @ rotz(174), True)
    f.wall("A1", "E", 1.2, m="Chest_A:White", loose=True, col=True)
    f.put("Teddy_A", 1.8, 5.2)
    f.put("Chair_A:White", 1.9, 6.6, yaw=30)
    f.put("Clothes_Pile", 1.6, 6.9)
    f.put("Box_A", 0.8, 7.0)
    f.put("Pram_A", 2.2, 7.2, yaw=60)
    f.picture("A1", "W", 2.3, 1.6, "Picture_Group")
    f.pendant("A1", "Pendant_Globe")
    f.line("A1", {"*": "MW_PaintYellow", "S": "MW_Balloons", "E": "MW_Balloons"}, "MF_CarpetBeige", "MC_White", peel=1.0, cdamp=((1.2, 6.0, 0.7),))
    front(f, "A0", "Green", "Sofa_A:Cream", tv="TV_Flat", pics=(("N", 4.9, 1.7, "Picture_Family"),), extras=(("LaundryBasket_A", 3.0, 2.8, 0, 0), ("Clothes_Pile", 2.6, 1.4, 0, 0)))
    f.line("A0", "MW_Magnolia", "MF_CarpetBeige", "MC_White", cdamp=((3.0, 2.0, 0.9),))
    f.cross_doors("A")
    f.rubble("A1", 1, 2, 4, 1)
    f.rubble("A2", 1, 3, 5, 1)
    f.torn_services("A2", 1, 1)


@flat(5, "B")
def _(f):
    """One of two has just moved out: half the pictures, half the wardrobe, one pillow."""
    f.rooms, f.walls = ["B0", "B1", "B2"], ["crossB", "nsB", "part1", "part2"]
    f.bathroom("Pine", "MW_TileMetro", "MW_PaintSage", "MF_LinoGreen", curtain="Green")
    f.bed("Bed_Double:White", "Mattress_Double", "Duvet_Double:Red", 10.7, 4.7, 184, pillows=1)
    f.wall("B1", "W", 2.55, m="Wardrobe_B_Open", loose=False, col=True)
    f.put("Nightstand_A:White", 11.75, 4.5, yaw=180)
    f.put("AlarmClock_A", 11.75, 4.65, 0.575, 180)
    f.chest("B1", "E", 2.6, ":White", runs=(0.24, 0.3, None, 0.16))
    f.put("Suitcase_A", 9.5, 6.9, yaw=20)
    f.put("Box_Open", 11.2, 7.2)
    f.put("Clothes_Pile", 10.0, 7.1)
    for side, u, z, w, h in (("E", 1.0, 1.7, 0.5, 0.7), ("E", 1.7, 1.75, 0.3, 0.4), ("S", 1.6, 1.75, 0.7, 0.5)):
        f.mark("B1", side, "pic", u, z, w, h)
    f.picture("B1", "S", 2.7, 1.75, "Picture_Moths")
    f.pendant("B1", "Pendant_Shade", 10.3, 6.0)
    f.line("B1", "MW_GeoGrey", "MF_CarpetBlue", "MC_White", feature=("S", "MW_Stripe"), peel=1.0, cdamp=((11.0, 6.2, 0.8),))
    front(f, "B0", "Teal", "Sofa_A:Cream", tv="TV_CRT", extras=(("Box_B", 10.0, 1.2, 0, 0), ("Box_A", 10.0, 1.2, 0.44, 0)))
    f.mark("B0", "E", "pic", 1.6, 1.7, 0.9, 0.6)
    f.line("B0", "MW_GeoGrey", "MF_CarpetBlue", "MC_White")
    f.cross_doors("B")
    f.rubble("B1", 1, 3, 5, 1)
    f.rubble("B2", 1, 1, 3, 0)
    f.torn_services("B1", 1, 0)


@flat(5, "C")
def _(f):
    """The roof has leaked since the autumn: a bucket, two pans, and he moved the chair."""
    f.rooms, f.walls = ["C0", "C1", "C2"], ["nsC", "crossC", "part2"]
    f.window("C0", "S", 1.44, "balcony", "Navy", half=True)
    leaks = ((13.5, 5.6), (14.6, 6.4), (13.2, 3.6), (14.9, 4.6))
    for (x, y), m in zip(leaks, ("Bucket_A", "Pan_A", "Bucket_A", "Pan_A")):
        f.put(m, x, y, 0, f.rng.uniform(0, 360))
    f.put("Armchair_A:Green", 14.9, 5.5, yaw=-70)
    f.put("Table_A:Dark", 13.3, 6.7, yaw=6, col=True)
    f.put("Chair_A:Dark", 13.4, 5.9, yaw=185)
    f.put("Mug_A", 13.2, 6.6, 0.78)
    f.put("Books_Pile", 13.6, 6.8, 0.78)
    f.put("TableLamp_A", 12.95, 6.9, 0.78)
    f.wall("C0", "E", 6.4, m="Bookcase_A", loose=True, col=True)
    f.wall("C0", "W", 1.8, m="Sofa_A:Brown", loose=True, col=True, off=0.04)["heavy"] = True
    f.picture("C0", "W", 4.6, 1.7, "Picture_Map")
    f.picture("C0", "W", 5.7, 1.7, "Picture_Boats")
    f.picture("C0", "E", 4.0, 1.7, "Picture_Steamer")
    f.mark("C0", "W", "damp", 5.2, 2.6, 0.9)
    f.mark("C0", "E", "damp", 6.2, 2.7, 0.8)
    f.radiator("C0", "W", 3.6)
    f.pendant("C0", "Pendant_Bulb", y=5.0)
    f.line("C0", "MW_Grasscloth", "MF_CarpetRust", "MC_Nicotine", skirting="MW_SkirtingBrown", cdamp=tuple((x, y, 0.75) for x, y in leaks), peel=1.0, grime=0.28)
    f.bed("Bed_Single", "Mattress_Single", "Duvet_Single:Ditsy", 17.75, 4.28, 180, pillows=1)
    f.wall("C1", "W", 2.6, z=1.45, m="Shelf_Wall")
    f.wall("C1", "W", 2.6, m="Chest_A:Dark", loose=True, col=True)
    f.put("Suitcase_A", 16.6, 6.9, yaw=100)
    f.put("Shoes_Adult", 16.7, 5.8)
    f.put("Bucket_A", 17.0, 6.2)
    f.picture("C1", "E", 2.2, 1.7, "Picture_Lake")
    f.mark("C1", "E", "damp", 1.6, 2.6, 0.8)
    f.pendant("C1", "Pendant_Bulb")
    f.line("C1", "MW_PaintBlue", "MF_Boards", "MC_Nicotine", "boards", cdamp=((17.0, 6.2, 0.8),), peel=0, grime=0.24)
    front(f, "C2", "Navy", extras=(("Box_B", 16.4, 2.8, 0, 0), ("Suitcase_A", 17.6, 2.2, 0, 0)), lamp="Pendant_Bulb")
    f.line("C2", "MW_PaintBlue", "MF_Boards", "MC_Nicotine", "boards", cdamp=((17.0, 2.0, 0.9),))
    f.door(15.75, 5.50, 84, off=(0.06, 0))
    f.rubble("C0", 1, 2, 5, 1)
    f.rubble("C1", 1, 1, 3, 1)
    f.torn_services("C0", 1, 0)
