"""THE DROP - furnishes the back yards of Low Bank (plain Python, no Blender needed).

  python td_yard_layout.py   ->  export/yards/TD_Yards_Placed.json, read by unreal/Python/td_ue_yards.py

Reads the plots td_yard_plots.py drew (export/yards/TD_Yards_Layout.json: never touch those rects, the plants use them) and
sets the yard kit on them: walls on the party lines, a wall with its gate on the lane, the wing the house has grown, paving,
an outhouse or a shed by the lane, then what people leave about, by how they keep the place. Shops have service yards.
What nobody has fenced in gets a fence along the street, a row of lock-ups, a caravan, a skip.
u runs along a house's back wall away from the wing side towards the door, v from the wall to the lane; both in metres.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_roof_layout as rl  # noqa: E402
import td_yard_plots as plots  # noqa: E402

OUT = os.path.join(plots.ROOT, "export", "yards", "TD_Yards_Placed.json")
Z = 0.15                                # top of the block's ground
SEED = 1902
NEAR, MID, FAR = 190, 330, 470          # metres to the start: everything, what shows from a roof, walls and sheds; wings everywhere
# cull distance in m, shadow, in Lumen's scene, solid to the player (near ones only)
rl.LOOK.update({
    "Yard_Wing": (700, 1, 1, 1), "Yard_Flat": (600, 1, 1, 1), "Yard_Lean": (300, 1, 0, 1), "Yard_Store": (450, 1, 1, 1), "Yard_Side": (420, 1, 1, 1),
    "Yard_Back": (420, 1, 1, 1), "Yard_Ground": (420, 0, 1, 1), "Yard_Lane": (420, 0, 1, 1), "Yard_Privy": (420, 1, 1, 1), "Yard_Bunker": (180, 1, 0, 1),
    "Yard_Shed": (380, 1, 1, 1), "Yard_Greenhouse": (350, 1, 0, 1), "Yard_Garages": (500, 1, 1, 1), "Yard_Washing": (260, 1, 0, 0), "Yard_Rotary": (220, 1, 0, 0),
    "Yard_Trampoline": (300, 1, 0, 1), "Yard_Junk": (240, 1, 0, 1), "Yard_Pallets": (200, 1, 0, 1), "Yard_Crates": (180, 1, 0, 1), "Yard_BigBin": (260, 1, 0, 1),
    "Yard_Kegs": (140, 1, 0, 1), "Yard_GasCage": (180, 1, 0, 1), "Yard_TableSet": (220, 1, 0, 0), "Yard_Barbecue": (130, 1, 0, 0), "Yard_Toys": (220, 1, 0, 0),
    "Yard_Bikes": (130, 1, 0, 0), "Yard_Pots": (130, 1, 0, 0), "Yard_WaterButt": (150, 1, 0, 1), "Yard_Builders": (220, 1, 0, 1), "Yard_Compost": (200, 1, 0, 1),
    "Yard_Hutch": (150, 1, 0, 1), "Yard_Loft": (380, 1, 1, 1), "Yard_Ladder": (130, 1, 0, 0), "Yard_Caravan": (450, 1, 1, 1), "Yard_Boat": (450, 1, 1, 1), "Yard_Skip": (380, 1, 0, 1),
    "SM_City_WheelieBin": (160, 1, 0, 1)})
SIDES = (3.40, 5.85, 7.35, 9.10)


class Yards(rl.Placed):
    near = 0.0

    def put(self, mesh, *a, **k):
        super().put(mesh + ("|near" if self.near < NEAR else ""), *a, **k)

    def save(self, path, note):
        data = {"note": note, "batches": {}}
        for key, items in sorted(self.items.items()):
            cull, shadow, lumen, solid = (tuple(rl.look(key)) + (0,))[:4]
            data["batches"][key] = {"cull": cull * 100, "shadow": bool(shadow), "lumen": bool(lumen), "collision": bool(solid) and key.endswith("|near"), "items": items}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(data, f)


class World:
    """A pretend building at the world's origin, to place things by the world's Blender plan."""
    b = {"x": 0.0, "y": 0.0, "rot": 0, "c": 1, "s": 0}


SLAB = 0.035                             # how high the paving lies on the soil


def pave(P, b, kind, u0, v0, u1, v1, X0, D, slabs):
    if u1 - u0 > 0.15 and v1 - v0 > 0.15:
        P.put("SM_Yard_Ground" + kind, b, X0 + (u0 + u1) / 2, D + (v0 + v1) / 2, Z, s=(round(u1 - u0, 3), round(v1 - v0, 3), 1.0), tilt=0.0001)
        slabs.append((u0, v0, u1, v1))


def side(P, b, lx, D, L, style):
    L -= 0.10                                              # it ends inside the lane's wall, not flush with its face
    M = min(SIDES, key=lambda m: abs(m - L))
    P.put("SM_Yard_Side%s_%d" % (style, round(M * 100)), b, lx, D, Z, s=(1.0, round(L / M, 3), 1.0), tilt=0.0001)


def furnish(P, y, b, rng, trng, lines, ends):
    D = b["spec"][1]
    w, L = y["width"] / 100.0, y["depth"] / 100.0
    n = b["spec"][2]
    i = y["at"][1]
    X0 = -b["spec"][0] / 2 + i * b["spec"][0] / n
    X1 = X0 + w
    near, st, shop = y["near"], y["state"], y["kind"] == "shop"
    P.near = near
    big = "6" if w > 5.5 else "5"
    wing, wd, gate = y["wing"], y["wing_depth"] / 100.0, y["gate"]
    if wing == "wing2":
        P.put("SM_Yard_Wing2_" + (big + "A" if big == "6" else "5" + ("A" if trng["wing"] < 0.5 else "B")), b, X0, D, Z)
    elif wing == "wing1":
        P.put("SM_Yard_Wing1_" + (big + "A" if big == "6" else "5" + ("A" if trng["wing"] < 0.55 else "B")), b, X0, D, Z)
    elif wing == "flat":
        P.put("SM_Yard_Flat_" + big, b, X0, D, Z, s=(1.0, min(1.0, round(wd / 3.0, 3)), 1.0), tilt=0.0001)
    elif wing == "lean":
        P.put("SM_Yard_Lean", b, X1 - 1.85, D, Z)
    elif wing == "store":
        P.put("SM_Yard_Store", b, X0 + 0.12, D, Z)
    if near > FAR:
        return
    # the party walls: each line once, whoever comes first
    for lx in (X0, X1):
        p = plots.local(b, lx, D + 0.5)
        key = (round(p[0] * 2), round(p[1] * 2))
        if key in lines:
            continue
        lines.add(key)
        s = trng["side"] if rng.random() < 0.7 else rng.choice("ABF")
        side(P, b, lx, D, L, s)
    if shop:
        style = rng.choice("DDDGGX" if st != "derelict" else "XD")
    elif L < 4.0:
        style = rng.choice("GGGF")
    else:
        style = {"tidy": "GGGGFD", "plain": "GGGGGF", "neglected": "GGGFXD", "derelict": "XXG", "workshop": "DDDG"}[st]
        style = trng["back"] if trng["back"] in style and rng.random() < 0.5 else rng.choice(style)
    P.put("SM_Yard_Back%s%s_%s" % (style, "L" if style == "X" else "LR"[gate], big), b, X0, D + L, Z, s=(1.0, 1.0, round(rng.uniform(0.94, 1.03), 3)), tilt=0.0001)
    # paving: a patio against the house, a path to the gate, a strip along the lane's wall; what is left is the plants'
    v0 = max(wd, 1.6) + 0.35
    v1 = L - (2.2 if L > 7.6 else 1.55 if L > 6.5 else 0.45)
    hard = rng.choice({"tidy": ("Flags", "Flags", "Brick", "Gravel"), "plain": ("Flags", "Concrete", "Concrete", "Brick"), "neglected": ("Concrete", "Flags", "Concrete"),
                       "derelict": ("Concrete", "Earth"), "workshop": ("Concrete", "Concrete", "Earth")}[st]) if not shop else rng.choice(("Concrete", "Concrete", "Flags"))
    slabs = []
    if y["lawn"] is None:
        if y["ground"] == "paved" or L < 4.0:
            pave(P, b, hard, 0.0, 0.0, w, L - 0.02, X0, D, slabs)
        else:
            pave(P, b, hard, 0.0, 0.0, w, v0, X0, D, slabs)
            pave(P, b, "Earth", 0.0, v0, w, L - 0.02, X0, D, slabs)
    else:
        pave(P, b, hard, 0.0, 0.0, w, v0, X0, D, slabs)
        path = hard if rng.random() < 0.7 else rng.choice(("Gravel", "Earth", "Concrete"))
        u0, u1 = (0.0, 1.0) if gate == 0 else (w - 1.0, w)
        pave(P, b, path, u0, v0, u1, L - 0.02, X0, D, slabs)
        if L - v1 > 0.6:
            pave(P, b, "Earth" if rng.random() < 0.4 else path, 0.0 if gate else 1.0, v1, w - 1.0 if gate else w, L - 0.02, X0, D, slabs)

    def ground(u, v):
        """What stands beside the paving stands on the soil. Until Dec 22 it all stood at the paving's height, and bins hung in the air over the grass."""
        return Z + (SLAB if any(q[0] <= u <= q[2] and q[1] <= v <= q[3] for q in slabs) else 0.0)
    room = rl.Room(0.16, w - 0.16, 0.05, L - 0.26, [])
    if wing in ("wing2", "wing1"):
        room.taken.append((-0.2, 0.0, w - 1.45, wd))
    elif wing in ("flat", "store"):
        room.taken.append((-0.2, 0.0, w if wing == "flat" else 4.3, wd))
    elif wing == "lean":
        room.taken.append((w - 1.9, 0.0, w, wd))
    room.taken.append((w - 1.45, 0.0, w - 0.65, max(wd, 0.0) + 0.9))                 # the back door
    room.taken.append((0.1, v0, 0.95, L) if gate == 0 else (w - 0.95, v0, w - 0.1, L))        # the way to the gate
    if y["tree"]:
        c, s = b["c"], b["s"]
        tx, ty = y["tree"][0] / 100.0 - b["x"], -y["tree"][1] / 100.0 - b["y"]
        tu, tv = tx * c + ty * s - X0, -tx * s + ty * c - D
        room.taken.append((tu - 0.8, tv - 0.8, tu + 0.8, tv + 0.8))
    if y["hedge"]:
        room.taken.append((0.1, v0, 0.8, v1) if gate == 1 else (w - 0.8, v0, w - 0.1, v1))

    def put(mesh, u, v, rz=0.0, s=1.0):
        P.put(mesh, b, X0 + u, D + v, ground(u, v), rz=rz, s=s)

    def spot(mesh, ww, dd, us, vs, rz=0.0, tries=10, s=1.0):
        p = room.find(rng, ww, dd, us, vs, tries)
        if p:
            put(mesh, p[0], p[1], rz, s)
        return p
    away = (1.25, w - 2.4) if gate == 1 else (2.4, w - 1.25)
    # by the lane: what the terrace was built with, or what has replaced it
    if not shop and L > 6.5:
        r = rng.random()
        if trng["privy"] and r < 0.62:
            u = 1.25 if gate == 1 else w - 1.25
            room.taken.append((u - 1.1, L - 1.65, u + 1.1, L))
            put("SM_Yard_Privy", u, L - 0.28 - 0.66)
        elif r < 0.86 and st != "derelict":
            deep = L > 7.6
            m = rng.choice(("ShedPent", "ShedSmall", "ShedMetal") if not deep else ("ShedApex", "ShedApex", "ShedPent", "ShedMetal", "Greenhouse"))
            if st in ("plain", "neglected") and rng.random() < 0.11 and w > 4.5:
                m = "Loft"                                 # somebody races pigeons
            dims = {"Loft": (2.75, 2.0), "ShedPent": (2.1, 1.35), "ShedSmall": (1.8, 1.4), "ShedMetal": (2.1, 1.4), "ShedApex": (2.55, 2.05), "Greenhouse": (2.6, 2.0)}[m]
            u = 0.2 + dims[0] / 2 if gate == 1 else w - 0.2 - dims[0] / 2
            v = L - 0.3 - dims[1] / 2
            room.taken.append((u - dims[0] / 2, v - dims[1] / 2, u + dims[0] / 2, L))
            put("SM_Yard_" + m, u, v, rz=0 if m not in ("ShedApex", "Greenhouse") else (90 if gate == 1 else -90))
    bins = 1 if rng.random() < 0.62 else 2 if rng.random() < 0.3 else 0
    if near < MID and not shop:
        for q in range(bins):                              # wheeled bins by the gate or the back door
            p = room.find(rng, 0.62, 0.8, (0.5, w - 0.5), (max(0.6, wd + 0.5), L - 0.7), 16)
            if p:
                P.put("SM_City_WheelieBin", b, X0 + p[0], D + p[1], ground(p[0], p[1]), rz=rng.choice((0, 180, 90, -90)) + rng.uniform(-14, 14))
    if near > MID:
        return
    open_v = (max(wd, 0.2) + 0.7, L - 1.0)
    lawn_v = (v0 + 0.3, max(v0 + 0.4, v1 - 0.2))
    if shop:
        if rng.random() < 0.85:
            spot("SM_Yard_BigBin", 1.6, 1.2, (1.0, w - 1.0), (L - 1.6, L - 0.95), rz=rng.choice((0, 180)) + rng.uniform(-8, 8), tries=16)
        for m, p, ww, dd in (("Crates", 0.55, 2.9, 1.2), ("Pallets", 0.5, 1.6, 1.3), ("Kegs", 0.16, 1.4, 1.3), ("GasCage", 0.14, 1.7, 1.0), ("JunkSofa", 0.10, 3.6, 2.4), ("JunkBath", 0.08, 2.6, 2.0),
                             ("Builders", 0.08, 3.5, 2.0), ("Ladder", 0.12, 3.3, 0.7), ("Bikes", 0.15, 1.9, 0.9)):
            if rng.random() < p:
                spot("SM_Yard_" + m, ww, dd, (1.0, w - 1.0), open_v, rz=rng.uniform(-7, 7), tries=14)
        if rng.random() < 0.5:
            spot("SM_Roof_CondenserB" if rng.random() < 0.5 else "SM_Roof_CondenserA", 1.5, 1.0, (0.9, w - 1.8), (0.6, 0.9))
        return
    grass = y["lawn"] is not None and y["ground"] != "dirt"
    # over the grass or the paving: a line, a rotary drier, a trampoline
    r = rng.random()
    if wing == "wing2" and L > 6.5 and not y["tree"] and st != "derelict" and rng.random() < 0.24:
        # a line on pulleys high over the path, from the wing's end wall to a pole by the lane
        P.put("SM_Yard_WashingHigh", b, X0 + w - 2.05, D + wd, ground(w - 2.05, L - 0.5), s=(1.0, round((L - 0.5 - wd) / 4.2, 3), 1.0), tilt=0.0001)
    elif r < 0.34 and L > 4.5:                             # a line hangs over the path: only the wing and the outhouse are in its way
        m = rng.choice("ABC" if st != "derelict" else "C")
        half = 1.93 if m == "C" else 2.23
        if w >= 2 * half + 0.35:
            lo, hi = max(wd, 0.9) + 0.6, L - (2.0 if L > 6.5 else 0.9)
            if hi > lo:
                put("SM_Yard_Washing" + m, w / 2 + rng.uniform(-0.05, 0.05), rng.uniform(lo, hi), rz=rng.choice((0, 180)) + rng.uniform(-2, 2))
    elif r < 0.42 and st in ("tidy", "plain", "neglected"):
        spot("SM_Yard_Rotary", 2.3, 2.3, (1.2, w - 1.2), open_v, rz=rng.uniform(0, 90))
    elif r < 0.50 and st != "derelict" and L > 7.0:
        spot("SM_Yard_Trampoline", 2.7, 2.7, (1.4, w - 1.4), lawn_v if grass else open_v, rz=rng.uniform(0, 360), tries=16)
    chance = {"tidy": (("TableSet", 0.30), ("Pots", 0.60), ("Barbecue", 0.25), ("Compost", 0.18), ("WaterButt", 0.25), ("Bikes", 0.10), ("Hutch", 0.08), ("Toys", 0.10)),
              "plain": (("TableSet", 0.16), ("Pots", 0.35), ("Barbecue", 0.12), ("Bikes", 0.18), ("Toys", 0.22), ("Hutch", 0.08), ("WaterButt", 0.12), ("Ladder", 0.10), ("Bunker", 0.18), ("Builders", 0.04)),
              "neglected": (("JunkSofa", 0.22), ("JunkBath", 0.22), ("Pallets", 0.15), ("Bikes", 0.15), ("Bunker", 0.28), ("Pots", 0.15), ("Toys", 0.12), ("Ladder", 0.10), ("Builders", 0.08)),
              "derelict": (("JunkSofa", 0.45), ("JunkBath", 0.40), ("Pallets", 0.20), ("Bunker", 0.35)),
              "workshop": (("JunkCar", 0.75), ("Pallets", 0.45), ("Builders", 0.30), ("Ladder", 0.30), ("Bikes", 0.12), ("Crates", 0.12), ("JunkBath", 0.12))}[st]
    size = {"TableSet": (2.1, 1.9), "Pots": (2.5, 0.5), "Barbecue": (0.7, 0.7), "Compost": (1.25, 1.25), "WaterButt": (0.6, 0.6), "Bikes": (1.9, 0.85), "Hutch": (1.5, 0.8), "Toys": (2.6, 2.1),
            "Ladder": (3.3, 0.6), "Bunker": (1.45, 1.0), "Builders": (3.5, 1.9), "JunkSofa": (3.4, 2.1), "JunkBath": (2.5, 1.8), "Pallets": (1.5, 1.25), "JunkCar": (3.1, 1.8), "Crates": (2.8, 1.2)}
    small = ("Pots", "Barbecue", "Bikes", "Hutch", "Ladder", "WaterButt", "Bunker")
    for m, p in chance:
        if rng.random() >= p or (near > NEAR and m in small):
            continue
        ww, dd = size[m]
        if m == "WaterButt":                               # in the corner by the wing or the wall, under the gutter
            if wing not in ("flat", "lean", "store"):
                spot("SM_Yard_WaterButt", 0.6, 0.6, (w - 0.45, w - 0.40), (0.4, 0.45), rz=180)
            continue
        if m in ("Pots", "Bikes", "Ladder", "JunkBath", "Bunker", "Hutch", "Compost"):       # these stand with their backs to a wall
            e = rng.choice((0, 1))
            done = False
            for side_ in (e, 1 - e):
                u = 0.22 + dd / 2 if side_ == 0 else w - 0.22 - dd / 2
                p2 = room.find(rng, dd, ww, (u - 0.01, u + 0.01), (max(wd, 0.0) + ww / 2 + 0.1, max(wd + ww / 2 + 0.2, L - ww / 2 - 0.4)), 8)
                if p2:
                    put("SM_Yard_" + m, p2[0], p2[1], rz=(90 if side_ == 0 else -90) + rng.uniform(-2, 2))
                    done = True
                    break
            if not done and wing != "none":                # or against the end of the wing
                v = wd + dd / 2 + 0.10
                p2 = room.find(rng, ww, dd, (ww / 2 + 0.2, max(ww / 2 + 0.25, w - 1.6 - ww / 2)), (v - 0.01, v + 0.01), 8)
                if p2:
                    put("SM_Yard_" + m, p2[0], p2[1], rz=180 + rng.uniform(-2, 2))
            continue
        if ww > w - 0.4:
            continue
        spot("SM_Yard_" + m, ww, dd, (ww / 2 + 0.2, w - ww / 2 - 0.2), open_v, rz=rng.choice((0, 180)) + rng.uniform(-10, 10), tries=14)


def front_lines(o, st):
    """An open plot's rect in the Blender plan, stretched to the building line, and which of its edges lie on a street."""
    x0, y0, x1, y1 = o["rect"][0] / 100.0, -o["rect"][3] / 100.0, o["rect"][2] / 100.0, -o["rect"][1] / 100.0
    ys = sorted([v + s * 7.0 for v in plots.YS for s in (-1, 1)] + [(p + q) / 2 + s * 5.0 for p, q in zip(plots.YS[:-1], plots.YS[1:]) for s in (-1, 1)])
    xs = [v + s * 7.0 for v in plots.XS for s in (-1, 1)]
    for v in ys:
        if 0 < abs(v - y0) < 3.6 and v < y0:
            y0 = v
        if 0 < abs(v - y1) < 3.6 and v > y1:
            y1 = v
    e = {"S": any(abs(y0 - v) < 0.06 for v in ys), "N": any(abs(y1 - v) < 0.06 for v in ys), "W": any(abs(x0 - v) < 0.06 for v in xs), "E": any(abs(x1 - v) < 0.06 for v in xs)}
    return x0, y0, x1, y1, e


def fence_run(P, x0, y0, x1, y1, out, rng, styles):
    """Back-wall pieces along a line, their outer faces towards out (degrees of the outward normal: 0 = +Y)."""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, round(L / 5.4))
    p = L / n
    big = 6 if p > 5.5 else 5
    a = math.radians(out)
    ax, ay = math.cos(a), math.sin(a)                      # the pieces' own +X
    sx, sy = (x0, y0) if (x1 - x0) * ax + (y1 - y0) * ay > 0 else (x1, y1)
    for i in range(n):
        s = rng.choice(styles)
        P.put("SM_Yard_Back%s%s_%d" % (s, "L" if s == "X" else rng.choice("LR"), big), World.b, sx + ax * p * i, sy + ay * p * i, Z, rz=out, s=(round(p / big, 3), 1.0, 1.0), tilt=0.0001)


def open_plot(P, o, st, rng):
    x0, y0, x1, y1, e = front_lines(o, st)
    w, d = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    P.near = math.hypot(cx - plots.SPAWN[0], cy - plots.SPAWN[1])
    if P.near > FAR:
        return
    for k, (a, b_, c, f, out) in {"S": (x0, y0, x1, y0, 180), "N": (x0, y1, x1, y1, 0), "W": (x0, y0, x0, y1, 90), "E": (x1, y0, x1, y1, -90)}.items():
        if e[k]:
            fence_run(P, a, b_, c, f, out, rng, "FFXGD" if o["kind"] == "end" else "FFXXD")
    if o["kind"] == "end" and w < 12.0:                    # and along the lane, in line with the yards' walls
        if not e["S"]:
            fence_run(P, x0, y0, x1, y0, 180, rng, "GDXF")
        if not e["N"]:
            fence_run(P, x0, y1, x1, y1, 0, rng, "GDXF")
    room = rl.Room(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, [])
    used = 0.0

    def spot(mesh, ww, dd, rz=0.0, tries=20, edge=None):
        nonlocal used
        if used + ww * dd > 0.36 * w * d:
            return
        xs, ys = (x0 + ww / 2 + 0.5, x1 - ww / 2 - 0.5), (y0 + dd / 2 + 0.5, y1 - dd / 2 - 0.5)
        if xs[0] > xs[1] or ys[0] > ys[1]:
            return
        if edge == "N":
            ys = (ys[1], ys[1])
        elif edge == "S":
            ys = (ys[0], ys[0])
        p = room.find(rng, ww, dd, xs, ys, tries)
        if p:
            used += ww * dd
            P.put(mesh, World.b, p[0], p[1], Z, rz=rz)
        return p
    if w > 9.4 and d > 8.0 and rng.random() < 0.72:        # lock-ups along the side away from the street, doors inwards
        back = "N" if e["S"] and not e["N"] else "S" if e["N"] and not e["S"] else rng.choice("NS")
        yy = y1 - 0.4 if back == "N" else y0 + 0.4
        xx = rng.uniform(x0 + 4.6, x1 - 4.6)
        room.taken.append((xx - 4.3, yy - 6.8, xx + 4.3, yy) if back == "N" else (xx - 4.3, yy, xx + 4.3, yy + 6.8))
        used += 46.0
        P.put("SM_Yard_Garages", World.b, xx, yy - 5.45 if back == "N" else yy + 5.45, Z, rz=0 if back == "N" else 180)
        P.put("SM_Yard_GroundConcrete", World.b, xx, yy - 7.4 if back == "N" else yy + 7.4, Z - 0.01, s=(8.4, 2.2, 1.0), tilt=0.0001)
    vert = w < 5.2
    for m, p, ww, dd in (("Caravan", 0.22, 5.8, 2.3), ("Boat", 0.12, 5.6, 2.2), ("Skip", 0.20, 3.8, 2.1), ("JunkCar", 0.18, 3.1, 1.9), ("JunkSofa", 0.35, 3.4, 2.1), ("Pallets", 0.3, 1.6, 1.3), ("Builders", 0.12, 3.5, 2.0)):
        if rng.random() < p:
            t = vert or rng.random() < 0.4
            spot("SM_Yard_" + m, dd if t else ww, ww if t else dd, rz=(90 if t else 0) + rng.choice((0, 180)) + rng.uniform(-4, 4))


def lanes(P, data):
    for q in data["lanes"]:
        r = q["rect"]
        x0, y0, x1, y1 = r[0] / 100.0, -r[3] / 100.0, r[2] / 100.0, -r[1] / 100.0
        P.near = min(math.hypot(cx - plots.SPAWN[0], (y0 + y1) / 2 - plots.SPAWN[1]) for cx in (x0, (x0 + x1) / 2, x1))
        if P.near > FAR:
            continue
        if q["kind"] == "lane":
            n = max(1, round((x1 - x0) / 4.0))
            for i in range(n):
                P.near = math.hypot(x0 + (x1 - x0) * (i + 0.5) / n - plots.SPAWN[0], (y0 + y1) / 2 - plots.SPAWN[1])
                P.put("SM_Yard_Lane", World.b, x0 + (x1 - x0) * (i + 0.5) / n, (y0 + y1) / 2, Z, rz=rnd180(i, x0), s=(round((x1 - x0) / n / 4.0, 4), 1.0, 1.0), tilt=0.0001)
        else:
            mid = [l for l in data["lanes"] if l["kind"] == "lane" and l["rect"][0] - 10 <= r[0] and r[2] <= l["rect"][2] + 10 and l["rect"][1] < r[3] + 10 and r[1] < l["rect"][3] + 10]
            if mid:                                        # stop at the lane's edge
                ly0, ly1 = -mid[0]["rect"][3] / 100.0, -mid[0]["rect"][1] / 100.0
                if abs((ly0 + ly1) / 2 - y0) < 0.2:
                    y0 = ly1
                else:
                    y1 = ly0
            n = max(1, round((y1 - y0) / 4.0))
            for i in range(n):
                P.put("SM_Yard_Lane", World.b, (x0 + x1) / 2, y0 + (y1 - y0) * (i + 0.5) / n, Z, rz=90 + rnd180(i, y0), s=(round((y1 - y0) / n / 4.0, 4), round((x1 - x0) / 2.8, 4), 1.0), tilt=0.0001)


def rnd180(i, x):
    return 180 if (i * 7 + int(x)) % 3 == 0 else 0


def gaps(P, bs):
    """The slits between two houses of a row are ways through to the lane: concrete underfoot."""
    rows = {}
    for b in bs:
        if b["mesh"] in plots.TERRACES or b["mesh"] in plots.SHOPS:
            f = b["y"] if b["rot"] in (0, 180) else b["x"]
            rows.setdefault((b["rot"], round(f)), []).append(b)
    for (rot, f), lst in rows.items():
        ax = 0 if rot in (0, 180) else 1
        lst.sort(key=lambda b: b["rect"][ax])
        for a, c in zip(lst[:-1], lst[1:]):
            g0, g1 = a["rect"][ax + 2], c["rect"][ax]
            if not 0.6 < g1 - g0 < 3.2:
                continue
            m = (a["rect"][1 - ax] + a["rect"][3 - ax]) / 2
            cx, cy = ((g0 + g1) / 2, m) if ax == 0 else (m, (g0 + g1) / 2)
            P.near = math.hypot(cx - plots.SPAWN[0], cy - plots.SPAWN[1])
            if P.near > FAR:
                continue
            dep = a["rect"][3 - ax] - a["rect"][1 - ax]
            P.put("SM_Yard_GroundConcrete", World.b, cx, cy, Z - 0.012, s=((round(g1 - g0, 3), round(dep, 3), 1.0) if ax == 0 else (round(dep, 3), round(g1 - g0, 3), 1.0)), tilt=0.0001)


def main():
    with open(plots.CITY) as f:
        city = json.load(f)
    with open(os.environ.get("TD_YARDS_OUT") or plots.OUT) as f:
        data = json.load(f)
    bs = plots.buildings(city)
    by = {(b["mesh"], b["i"]): b for b in bs}
    st = plots.strips(bs)
    P = Yards()
    lines, trs = set(), {}
    for y in data["yards"]:
        b = by[(y["house"], y["at"][0])]
        key = (b["mesh"], b["i"])
        if key not in trs:
            t = random.Random(SEED * 3 + b["i"] * 7919 + int(b["x"] * 10) + int(b["y"] * 7))
            trs[key] = {"wing": t.random(), "side": t.choice("AAAABBF"), "back": t.choice("GGGGFD"), "privy": t.random() < 0.7}
        rng = random.Random(SEED + y["id"] * 104729)
        furnish(P, y, b, rng, trs[key], lines, None)
    lanes(P, data)
    gaps(P, bs)
    for j, o in enumerate(data["open"]):
        open_plot(P, o, st, random.Random(SEED * 17 + j))
    out = os.environ.get("TD_YARDS_PLACED") or OUT
    P.save(out, "Yard kit on Low Bank, Unreal cm; made by blender/td_yard_layout.py")
    c = {}
    for k, v in P.items.items():
        c[k.split("|")[0]] = c.get(k.split("|")[0], 0) + len(v)
    print("[yards] %d instances in %d batches, %d of them near -> %s" % (sum(c.values()), len(P.items), sum(len(v) for k, v in P.items.items() if k.endswith("|near")), out))
    if "-v" in sys.argv:
        for k, v in sorted(c.items()):
            print("   %-28s %5d" % (k, v))


if __name__ == "__main__":
    main()
