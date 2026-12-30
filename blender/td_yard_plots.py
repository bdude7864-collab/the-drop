"""THE DROP - the plots behind Low Bank's terraces: who owns which strip of ground between the backs of the houses.

Plain Python, no Blender needed:  python td_yard_plots.py   ->  export/yards/TD_Yards_Layout.json

td_city_lowbank.py lays each block out as an outer ring of rows and two inner rows along a back street, with one plain
green plane between them. This script divides that plane the way an 1890s terrace is divided: a back lane 2.8 m wide
down the middle of each strip, a yard as wide as its house from every back wall to the lane, small courts behind the
rows that close the block's ends with a passage beside them, and what is left over as open ground.

The file is what the other scripts share. td_yard_layout.py furnishes the yards, td_ue_plants.py (the plants) reads
"lawn", "tree" and "hedge". Everything is in Unreal centimetres (X east, Y south, the ground's top at z 15); rects are
[x0, y0, x1, y1]. Each yard:
  id, house (mesh), at (index of the terrace in the layout batch and of the house in it), rect,
  to_lane    unit vector from the house's back wall to the lane
  door_side  unit vector along the back wall, from the window towards the back door
  depth, width in cm; kind "house" or "shop"; near: metres to the player's start on Halloran Road
  state      tidy, plain, neglected, derelict, workshop: how the people keep it
  ground     lawn, rough, paved, dirt: what lies between the patio and the lane's wall
  lawn       the ground nothing is built on, for grass and weeds, or null
  tree       a spot for one small tree, 0.8 m clear all round, or null
  hedge      a strip along a side wall for a hedge, or null
lanes: the back lanes and passages. open: leftover ground (rough grass, buddleia) that nobody has fenced in: "end" beside
the last house of a row, "corner" where a block has no corner shop.
"""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CITY = os.environ.get("TD_CITY_LAYOUT") or os.path.join(ROOT, "export", "city", "TD_City_Layout.json")
OUT = os.path.join(ROOT, "export", "yards", "TD_Yards_Layout.json")
SEED = 1897
STREET_HALF = 7.0
LANE = 1.4                      # half the back lane's width
COURT = 3.4                     # depth of the courts behind the rows that close a block's ends
SPAWN = (7.8, -1.6)
XS = sorted([-30.0 - 105.0 * k for k in range(7)] + [125.0 + 115.0 * k for k in range(6)])
YS = sorted([-7.0 - 95.0 * k for k in range(7)] + [95.0, 190.0])
# mesh: (width, depth, houses or shop units, height of the eaves or roof)
TERRACES = {"SM_City_Terrace4": (20.0, 9.0, 4, 6.0), "SM_City_Terrace5": (25.0, 9.0, 5, 6.0),
            "SM_City_Terrace6": (30.0, 9.0, 6, 6.0), "SM_City_Terrace3R": (18.0, 10.0, 3, 9.0)}
SHOPS = {"SM_City_ShopRow4": (24.0, 12.0, 4, 10.0), "SM_City_ShopRow3": (18.0, 12.0, 3, 13.0)}
OTHER = {"SM_City_ShopCorner": (12.0, 12.0), "SM_City_Flats5": (30.6, 10.0), "SM_City_Flats6": (18.6, 12.6),
         "SM_City_Tower22": (40.0, 14.0), "SM_City_Warehouse": (40.0, 20.0), "SM_City_WarehouseFlat": (48.0, 24.0),
         "SM_City_Office8": (30.0, 20.0), "SM_City_Modern10": (32.0, 16.0)}


def local(b, lx, ly):
    """A point of a building's own Blender-local plan (metres) in the world's Blender plan."""
    c, s = b["c"], b["s"]
    return b["x"] + lx * c - ly * s, b["y"] + lx * s + ly * c


def rect_of(b, x0, y0, x1, y1):
    p, q = local(b, x0, y0), local(b, x1, y1)
    return (min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]))


def hit(a, b, m=0.0):
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def ue(r):
    """A Blender-plan rect in Unreal cm (Y flipped)."""
    return [round(r[0] * 100), round(-r[3] * 100), round(r[2] * 100), round(-r[1] * 100)]


def buildings(layout):
    out = []
    for key, batch in sorted(layout["batches"].items()):
        mesh = batch["mesh"]
        spec = TERRACES.get(mesh) or SHOPS.get(mesh) or OTHER.get(mesh)
        if spec is None or key.endswith("|far"):
            continue
        for i, (x, y, z, yaw, sz) in enumerate(batch["items"]):
            r = math.radians(-yaw)
            b = {"mesh": mesh, "i": i, "x": x / 100.0, "y": -y / 100.0, "rot": int(round(-yaw)) % 360,
                 "c": round(math.cos(r)), "s": round(math.sin(r)), "spec": spec}
            b["rect"] = rect_of(b, -spec[0] / 2, 0.0, spec[0] / 2, spec[1])
            out.append(b)
    return out


def strips(bs):
    """(x0, x1, centre line y, y of the south row's backs, y of the north row's backs) of every strip between two rows."""
    out = []
    for ya, yb in zip(YS[:-1], YS[1:]):
        for xa, xb in zip(XS[:-1], XS[1:]):
            if (xa, ya) == (-30.0, -7.0) or ya == 95.0:
                continue
            x0, x1, y0, y1 = xa + STREET_HALF, xb - STREET_HALF, ya + STREET_HALF, yb - STREET_HALF
            ym = (y0 + y1) / 2
            inside = [b for b in bs if x0 - 1 < b["x"] < x1 + 1 and y0 - 1 < b["y"] < y1 + 1]
            if any(b["mesh"].startswith("SM_City_Tower") for b in inside) or not inside:
                continue
            shops = any(b["mesh"] in SHOPS and b["rot"] == 180 for b in inside)
            out.append((x0, x1, (y0 + 9.0 + ym - 14.0) / 2, y0 + 9.0, ym - 14.0, ym, -1))
            out.append((x0, x1, (ym + 14.0 + y1 - (12.0 if shops else 9.0)) / 2, ym + 14.0, y1 - (12.0 if shops else 9.0), ym, 1))
    return out


def houses(b):
    """(kind, index, local x0, local x1) of each plot along a building's back."""
    if b["mesh"] in TERRACES or b["mesh"] in SHOPS:
        W, D, n, H = b["spec"]
        w = W / n
        for i in range(n):
            yield ("house" if b["mesh"] in TERRACES else "shop"), i, -W / 2 + i * w, -W / 2 + (i + 1) * w


def build(layout):
    bs = buildings(layout)
    st = strips(bs)
    solid = [b["rect"] for b in bs]
    lanes, yards = [], []
    for (x0, x1, yc, ya, yb, ym, side) in st:
        lanes.append({"rect": (x0 + 9.0 + COURT, yc - LANE, x1 - 9.0 - COURT, yc + LANE), "kind": "lane"})
        lo, hi = sorted((yc, ym + side * 5.0))
        lanes.append({"rect": (x0 + 9.0 + COURT, lo, x0 + 14.4, hi), "kind": "passage"})
        lanes.append({"rect": (x1 - 14.4, lo, x1 - 9.0 - COURT, hi), "kind": "passage"})
    # first the rows along the lanes, then the courts at the block's ends in what is left
    for pas in (0, 1):
        for b in bs:
            along = b["rot"] in (0, 180)
            if along != (pas == 0):
                continue
            for kind, i, lx0, lx1 in houses(b):
                D = b["spec"][1]
                x, y = local(b, (lx0 + lx1) / 2, D)
                dx, dy = local(b, (lx0 + lx1) / 2, D + 1.0)
                dx, dy = dx - x, dy - y
                if along:
                    near = [s for s in st if s[0] - 1 < x < s[1] + 1 and s[3] - 4.0 < y < s[4] + 4.0]
                    if not near:
                        continue
                    depth = abs(near[0][2] - y) - LANE
                else:
                    depth = COURT if D < 9.5 else COURT - 0.6
                depth = round(depth, 3)
                r = rect_of(b, lx0, D, lx1, D + depth)
                clash = [q for q in solid if hit(r, q, -0.02)] + [q["r"] for q in yards if hit(r, q["r"], -0.02)]
                while clash and depth > 1.7:
                    depth -= 0.25
                    r = rect_of(b, lx0, D, lx1, D + depth)
                    clash = [q for q in solid if hit(r, q, -0.02)] + [q["r"] for q in yards if hit(r, q["r"], -0.02)]
                if clash or depth <= 1.7:
                    continue
                yards.append({"r": r, "b": b, "i": i, "kind": kind, "lx": (lx0, lx1), "D": D, "depth": depth,
                              "out": (dx, dy), "along": (b["c"], b["s"]), "mid": (x, y)})
    # open ground: the ends of the rows where no house stands, on both sides of the lanes
    openg = []
    for (x0, x1, yc, ya, yb, ym, side) in st:
        for lo, hi in ((ya - 9.0, yc - LANE), (yc + LANE, yb + 9.0)):
            taken = sorted((q[0], q[2]) for q in [b["rect"] for b in bs] + [q["r"] for q in yards]
                           if q[1] < hi - 0.5 and q[3] > lo + 0.5 and q[2] > x0 and q[0] < x1)
            s = x0
            for a, c in taken + [(x1, x1)]:
                if a - s > 3.0:
                    openg.append({"rect": (s, lo, a, hi), "kind": "end"})
                s = max(s, c)
    # and the corners of the blocks where no corner shop stands
    corner = [b["rect"] for b in bs if b["mesh"] == "SM_City_ShopCorner"]
    for ya, yb in zip(YS[:-1], YS[1:]):
        for xa, xb in zip(XS[:-1], XS[1:]):
            x0, x1, y0, y1 = xa + STREET_HALF, xb - STREET_HALF, ya + STREET_HALF, yb - STREET_HALF
            if not any(s[0] == x0 and y0 < s[2] < y1 for s in st):
                continue
            for cx in (x0, x1 - 12.0):
                for cy in (y0, y1 - 12.0):
                    r = (cx, cy, cx + 12.0, cy + 12.0)
                    if not any(hit(r, q, -0.5) for q in corner):
                        openg.append({"rect": r, "kind": "corner"})
    return bs, st, yards, lanes, openg


def programme(yards):
    """How each yard is kept and where its lawn, tree and hedge may be. Terraces share a character, houses vary."""
    out = []
    for n, q in enumerate(yards):
        b = q["b"]
        rng = random.Random(SEED * 7919 + int(round(q["mid"][0] * 10)) * 131 + int(round(q["mid"][1] * 10)))
        w, L = q["lx"][1] - q["lx"][0], q["depth"]
        if q["kind"] == "shop":
            state = rng.choices(("workshop", "neglected", "derelict"), (0.72, 0.2, 0.08))[0]
            ground = rng.choices(("paved", "dirt"), (0.85, 0.15))[0]
        else:
            state = rng.choices(("tidy", "plain", "neglected", "derelict", "workshop"), (0.24, 0.38, 0.22, 0.07, 0.09))[0]
            pal = {"tidy": ("lawn", "lawn", "lawn", "paved"), "plain": ("lawn", "lawn", "paved", "paved", "rough"),
                   "neglected": ("rough", "rough", "dirt", "paved"), "derelict": ("rough",), "workshop": ("paved", "dirt")}[state]
            ground = rng.choice(pal)
            if L < 4.0:
                ground = rng.choice(("paved", "paved", "paved", "dirt"))
        # what the house has grown at the back: a scullery wing on the side away from the door, set per terrace
        trng = random.Random(SEED * 31 + b["i"] * 977 + len(b["mesh"]) * 13 + int(b["x"] * 10))
        orig = trng.choices(("wing2", "wing1", "none"), (0.5, 0.32, 0.18))[0]
        wing = orig
        if rng.random() < 0.26:
            wing = rng.choice(("wing2", "wing1", "flat", "lean", "none"))
        if q["kind"] == "shop":
            wing = rng.choices(("none", "store", "flat"), (0.42, 0.36, 0.22))[0]
        if L < 5.0:
            wing = "none" if L < 3.0 or rng.random() < 0.6 else "lean"
        wd = {"wing2": 3.6, "wing1": 3.2, "flat": 3.0, "lean": 2.0, "store": 2.8, "none": 0.0}[wing]
        wd = min(wd, L - 1.9)
        gate = rng.choice((0, 1)) if L > 4.0 else 1          # 0: under the window's side, 1: the door's side
        # the lawn: from the patio to the strip along the lane's wall (outhouse, shed, bins), clear of the wing, 0.25 m off
        # the walls, with a path 0.75 m wide to the gate beside it
        v0 = max(wd, 1.6) + 0.35
        v1 = L - (2.2 if L > 7.6 else 1.55 if L > 6.5 else 0.45)
        u0, u1 = 0.25 + (0.75 if gate == 0 else 0.0), w - 0.25 - (0.75 if gate == 1 else 0.0)
        lawn = tree = hedge = None
        if ground in ("lawn", "rough", "dirt") and v1 - v0 > 1.1:
            lawn = rect_of(b, q["lx"][0] + u0, q["D"] + v0, q["lx"][0] + u1, q["D"] + v1)
            if ground != "dirt" and v1 - v0 > 1.7 and rng.random() < (0.16 if state != "derelict" else 0.45):
                tu = rng.uniform(u0 + 0.85, u1 - 0.85)
                tv = rng.uniform(v0 + 0.8, v1 - 0.8)
                t = local(b, q["lx"][0] + tu, q["D"] + tv)
                tree = [round(t[0] * 100), round(-t[1] * 100)]
            if rng.random() < 0.13:
                hx0 = q["lx"][0] + 0.2 if gate == 1 else q["lx"][1] - 0.75      # along the wall away from the path
                hedge = ue(rect_of(b, hx0, q["D"] + v0, hx0 + 0.55, q["D"] + v1))
        out.append({"id": n, "house": b["mesh"], "at": [b["i"], q["i"]], "kind": q["kind"], "rect": ue(q["r"]),
                    "to_lane": [round(q["out"][0]), round(-q["out"][1])], "door_side": [q["along"][0], -q["along"][1]],
                    "depth": round(L * 100), "width": round(w * 100),
                    "near": round(math.hypot(q["mid"][0] - SPAWN[0], q["mid"][1] - SPAWN[1])),
                    "state": state, "wing": wing, "wing_depth": round(wd * 100), "gate": gate, "ground": ground,
                    "lawn": ue(lawn) if lawn else None, "tree": tree, "hedge": hedge})
    return out


def main():
    with open(CITY) as f:
        layout = json.load(f)
    bs, st, yards, lanes, openg = build(layout)
    data = {"note": "Plots behind the terraces, Unreal cm, ground top z 15; made by blender/td_yard_plots.py (read its docstring)",
            "yards": programme(yards), "lanes": [{"rect": ue(q["rect"]), "kind": q["kind"]} for q in lanes],
            "open": [{"rect": ue(q["rect"]), "kind": q["kind"]} for q in openg]}
    out = os.environ.get("TD_YARDS_OUT") or OUT
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(data, f)
    ys = data["yards"]
    print("[yards] %d yards (%d behind shops), %d lanes and passages, %d open plots -> %s"
          % (len(ys), sum(y["kind"] == "shop" for y in ys), len(data["lanes"]), len(data["open"]), out))
    return data


if __name__ == "__main__":
    main()
