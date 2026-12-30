"""THE DROP - places the roof kit on Low Bank (plain Python, no Blender needed).

  python td_roof_layout.py   ->  export/roofs/TD_Roofs_Placed.json, read by unreal/Python/td_ue_roofs.py

Rules, from how such roofs come about. Every shop in a row has its own piece of roof between its party walls and its own
owner: a kitchen has an extract flue up the back wall and condensers by the back parapet, a shop one small condenser, an
empty shop a dead one and a broken rooflight. Services stand at the back, out of sight of the street; rooflights lie over
the stair, half-way back; pipes come up next to the back wall. Terraces were built in one go and patched house by house:
ridge, party walls and flashing go by terrace, the slipped slates, tarpaulins, roof windows and dormers by house, and
mostly on the back slope. Distances are to Halloran Road between its two junctions: small things only where they can be seen.

An item is [x, y, z, yaw, scale] or [x, y, z, qx, qy, qz, qw, sx, sy, sz] in Unreal centimetres and Unreal's axes.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import td_yard_plots as plots  # noqa: E402

OUT = os.path.join(plots.ROOT, "export", "roofs", "TD_Roofs_Placed.json")
SEED = 1931
AERIAL_YAW = 140.0                     # the terraces' aerials all look this way (td_ue_city_aerials.BEARING)
# mesh: (cull distance in m, casts a shadow, is in Lumen's scene). 0 m: never culled
LOOK = {
    "Set_": (750, 1, 1), "SkinCourt": (400, 0, 1), "MotorRoom": (0, 1, 1), "Condenser": (240, 1, 0), "PipeRun": (90, 1, 0), "FlueWall": (450, 1, 1),
    "FlueDuct": (400, 1, 0), "FanCowl": (200, 1, 0), "Roof_Duct": (350, 1, 0), "Rooflight": (300, 1, 0), "Dome": (260, 1, 0), "Hatch": (200, 1, 0),
    "Rail": (220, 1, 0), "Tank": (500, 1, 1), "Mast": (0, 1, 0), "Cradle": (600, 1, 0), "SignFrame": (0, 1, 0), "Spikes": (45, 0, 0), "Hangout": (90, 1, 0),
    "Leftovers": (100, 1, 0), "Balls": (70, 1, 0), "Walkway": (150, 1, 0), "CableSpan": (220, 1, 0), "Aerials": (350, 1, 0), "VentPipe": (130, 1, 0),
    "Gooseneck": (90, 1, 0), "SlopeSlip": (130, 0, 0), "SlopeHole": (200, 0, 0), "SlopeTarp": (350, 1, 0), "SlopeWindow": (260, 0, 0),
    "SlopePipe": (160, 1, 0), "SlopeVents": (80, 0, 0), "Dormer": (650, 1, 1), "StackTop": (500, 1, 0), "StackEnd": (500, 1, 0), "StackFoot": (100, 0, 0),
    "Ridge": (220, 1, 0), "SlopeParty": (400, 1, 0), "SlopeSolar": (450, 1, 0), "SM_City_Aerial": (250, 1, 0), "SM_City_Dish": (120, 1, 0)}


def look(mesh):
    for k, v in LOOK.items():
        if k in mesh:
            return v
    raise KeyError(mesh)


class Placed:
    def __init__(self):
        self.items = {}

    def put(self, mesh, b, lx, ly, lz, rz=0.0, tilt=0.0, s=1.0, world_yaw=None, roll=0.0):
        """A part at a building's local point (Blender metres), turned rz, then tilted up by tilt about its own X.
        world_yaw: an Unreal yaw that ignores how the building stands."""
        x, y = plots.local(b, lx, ly)
        X, Y, Z = round(x * 100, 1), round(-y * 100, 1), round(lz * 100, 1)
        yaw = -(b["rot"] + rz) if world_yaw is None else world_yaw
        if tilt == 0.0 and roll == 0.0 and not isinstance(s, tuple):
            it = [X, Y, Z, round((yaw + 180.0) % 360.0 - 180.0, 1), round(s, 3)]
        else:
            # Blender rotation Rz(a) Rx(t) Ry(r), as a quaternion; mirrored in Y for Unreal
            a, t, r = math.radians(-yaw) / 2, math.radians(tilt) / 2, math.radians(roll) / 2
            q = qmul(qmul((math.cos(a), 0, 0, math.sin(a)), (math.cos(t), math.sin(t), 0, 0)), (math.cos(r), 0, math.sin(r), 0))
            sc = s if isinstance(s, tuple) else (s, s, s)
            it = [X, Y, Z, round(-q[1], 5), round(q[2], 5), round(-q[3], 5), round(q[0], 5), *[round(v, 3) for v in sc]]
        self.items.setdefault(mesh, []).append(it)

    def save(self, path, note):
        data = {"note": note, "batches": {}}
        for mesh, items in sorted(self.items.items()):
            cull, shadow, lumen = look(mesh)
            data["batches"][mesh] = {"cull": cull * 100, "shadow": bool(shadow), "lumen": bool(lumen), "collision": False, "items": items}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(data, f)


def qmul(a, b):
    return (a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
            a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0])


def tier(b):
    """0 within 90 m of Halloran Road between its junctions, 1 within 230 m, 2 beyond."""
    cx, cy = (b["rect"][0] + b["rect"][2]) / 2, (b["rect"][1] + b["rect"][3]) / 2
    d = math.hypot(max(-40.0 - cx, 0.0, cx - 130.0), cy + 7.0)
    return 0 if d < 90 else 1 if d < 230 else 2


class Room:
    """What is already taken on a roof: rects in its own plan."""
    def __init__(self, x0, x1, y0, y1, taken=()):
        self.lim, self.taken = (x0, y0, x1, y1), list(taken)

    def find(self, rng, w, d, xs, ys, tries=14):
        """A free spot for a w x d thing with its centre in xs, ys; None if there is none."""
        for _ in range(tries):
            x, y = rng.uniform(*xs), rng.uniform(*ys)
            r = (x - w / 2, y - d / 2, x + w / 2, y + d / 2)
            if r[0] < self.lim[0] or r[1] < self.lim[1] or r[2] > self.lim[2] or r[3] > self.lim[3]:
                continue
            if not any(plots.hit(r, q, 0.12) for q in self.taken):
                self.taken.append(r)
                return x, y
        return None


def shop_boxes():
    """The plain boxes on the shops' roofs, from the kit (it needs Blender's Vector, so they are kept here as numbers)."""
    path = os.path.join(HERE, "td_roof_boxes.json")
    return json.load(open(path)) if os.path.exists(path) else {}


def shops(P, b, n, H, boxes, rng, t):
    W, D = n * 6.0, 12.0
    kind = b["mesh"][8:]
    P.put("SM_Roof_Set_" + kind, b, 0, 0, H)
    taken = [(q[0] - 0.5, q[2] - 0.5, q[1] + 0.5, q[3] + 0.9) for q in boxes.get(kind, [])]
    for i in range(n + 1):
        cx = -W / 2 + i * 6.0
        taken.append((cx - 0.62, D / 2 - 1.0, cx + 0.62, D / 2 + 1.0))
    lit = 0
    for i in range(n):
        X0, X1 = -W / 2 + i * 6.0, -W / 2 + (i + 1) * 6.0
        room = Room(X0 + 0.45, X1 - 0.45, 0.6, D - 0.45, [q for q in taken])
        use = rng.choices(("food", "shop", "empty"), (0.38, 0.42, 0.20))[0]
        if t == 2:
            if use == "food" and rng.random() < 0.5:
                P.put("SM_Roof_FlueDuct", b, (X0 + X1) / 2, D - 1.6, H)
            elif rng.random() < 0.3:
                P.put("SM_Roof_RooflightA", b, (X0 + X1) / 2, 8.2, H)
            continue
        if use == "food":
            if rng.random() < 0.72:
                P.put("SM_Roof_FlueWall%d" % round(H), b, X0 + 1.22, D, H)
            else:
                s = room.find(rng, 2.9, 1.0, (X0 + 1.9, X1 - 1.9), (D - 1.4, D - 1.0))
                if s:
                    P.put("SM_Roof_FlueDuct", b, s[0], s[1], H, rz=rng.choice((0, 180)))
        nc = {"food": rng.choice((1, 2, 2)), "shop": rng.choice((0, 1, 1)), "empty": 0}[use]
        for c in range(nc):
            m = "SM_Roof_CondenserB" if use == "food" and rng.random() < 0.45 else "SM_Roof_CondenserA"
            s = room.find(rng, 1.7, 1.9, (X0 + 1.2, X1 - 1.4), (D - 1.75, D - 1.55))
            if s:
                P.put(m, b, s[0] - 0.2, s[1] - 0.4, H, rz=rng.uniform(-5, 5))
                if rng.random() < 0.3:
                    q = room.find(rng, 0.6, 3.2, (X0 + 0.9, X1 - 0.9), (D - 5.0, D - 3.6))
                    if q:
                        P.put("SM_Roof_PipeRun", b, q[0], q[1], H, rz=90 + rng.uniform(-4, 4))
        if (use == "empty" and rng.random() < 0.55) or rng.random() < 0.08:
            s = room.find(rng, 1.7, 1.6, (X0 + 1.2, X1 - 1.4), (D - 3.4, D - 1.4))
            if s:
                P.put("SM_Roof_CondenserDead", b, s[0], s[1], H, rz=rng.choice((0, 90, 180, -90)) + rng.uniform(-20, 20))
        r = rng.random()
        if r < 0.72:
            broken = rng.random() < (0.6 if use == "empty" else 0.07)
            m = "SM_Roof_RooflightBroken" if broken else "SM_Roof_RooflightA"
            w, d = 1.8, 2.5
            if r < 0.2 and not broken:
                m, w, d = "SM_Roof_Dome", 1.4, 1.4
            if not broken and use != "empty" and rng.random() < 0.16:
                m = "SM_Roof_DomeLit" if m.endswith("Dome") else "SM_Roof_RooflightLit"
                lit += 1
            s = room.find(rng, w, d, (X0 + 1.4, X1 - 1.4), (7.4, 8.9)) or room.find(rng, w, d, (X0 + 1.4, X1 - 1.4), (2.5, 4.5))
            if s:
                P.put(m, b, s[0], s[1], H, rz=0 if w > d or rng.random() < 0.7 else 90)
        s = room.find(rng, 0.45, 0.45, (X1 - 2.3, X1 - 1.7), (D - 1.4, D - 0.9))
        if s:
            P.put("SM_Roof_VentPipe", b, s[0], s[1], H, rz=rng.uniform(0, 360))
        if rng.random() < 0.34:
            s = room.find(rng, 1.4, 1.3, (X0 + 1.2, X1 - 1.2), (3.0, 9.0))
            if s:
                P.put("SM_Roof_Hatch", b, s[0], s[1], H, rz=rng.choice((0, 90, 180, 270)))
                q = room.find(rng, 2.6, 0.7, (X0 + 1.6, X1 - 1.6), (s[1] + 1.1, s[1] + 1.8))
                if q and rng.random() < 0.6:
                    P.put("SM_Roof_Walkway", b, q[0], q[1], H, rz=rng.uniform(-3, 3))
        if use != "empty" and rng.random() < 0.3:
            s = room.find(rng, 0.9, 0.9, (X0 + 0.9, X1 - 0.9), (6.5, 11.0))
            if s:
                P.put("SM_Roof_FanCowl", b, s[0], s[1], H, rz=rng.uniform(0, 360))
        if rng.random() < 0.3:
            s = room.find(rng, 1.3, 1.3, (X0 + 0.9, X1 - 0.9), (3.4, 9.5))
            if s:
                P.put("SM_Roof_Aerials", b, s[0], s[1], H, world_yaw=rng.uniform(-6, 6))
        elif rng.random() < 0.7:                           # else one on the stack, like the houses'
            sx = X0 if i > 0 else X0 + 0.315
            P.put("SM_City_Aerial", b, sx + rng.uniform(-0.12, 0.12), D / 2 + rng.choice((0.85, 0.85, -0.85)), H + 1.12, world_yaw=AERIAL_YAW + rng.uniform(-5, 5))
        for m, p, w, d in (("SM_Roof_Hangout", 0.10, 1.8, 1.5), ("SM_Roof_Leftovers", 0.13 if use != "empty" else 0.3, 2.4, 2.1)):
            if rng.random() < p:
                s = room.find(rng, w, d, (X0 + 1.4, X1 - 1.4), (1.5, 10.0))
                if s:
                    P.put(m, b, s[0], s[1], H, rz=rng.uniform(0, 360))
        if rng.random() < 0.16:                            # a guard rail where somebody has to work near the edge
            P.put("SM_Roof_Rail", b, (X0 + X1) / 2 + rng.uniform(-0.6, 0.6), D - 0.55, H, rz=180)
        if rng.random() < 0.14:
            P.put("SM_Roof_Balls", b, rng.uniform(X0 + 1.0, X1 - 1.0), rng.choice((0.85, D - 0.85)), H, rz=rng.choice((0, 180)))
        if i + 1 < n and rng.random() < 0.16:
            P.put("SM_Roof_CableSpan", b, X1, rng.uniform(8.0, 9.4), H, rz=rng.uniform(-14, 14), s=(0.8, 1.0, 1.0), tilt=0.001)
        if t == 0 and rng.random() < 0.22:                 # pigeon spikes on the front coping of the tidier shops
            for q in range(5):
                P.put("SM_Roof_Spikes", b, X0 + 0.6 + q * 1.2, 0.08, H + 0.853)


def flats(P, b, H, rng, t, court=False):
    W, D = (30.6, 10.0) if b["mesh"].endswith("Flats5") else (18.6, 12.6)
    if not court:
        P.put("SM_Roof_Set_" + b["mesh"][8:], b, 0, 0, H)
        yb = D * 0.4
        taken = [(-2.9, yb - 1.0, 3.0, yb + 4.2)] + [(-W / 2 + 2.0 + q * (W - 4.0) / 2 - 1.0, D - 2.0, -W / 2 + 2.0 + q * (W - 4.0) / 2 + 1.0, D) for q in range(3)]
    else:
        P.put("SM_Roof_SkinCourt", b, 0, 0, H)
        P.put("SM_Roof_MotorRoom", b, 0, 5.2, H + 0.004)
        taken = [(-2.9, 4.2, 3.0, 9.6)]
    room = Room(-W / 2 + 0.6, W / 2 - 0.6, 0.6, D - 0.6, taken)
    if t == 2 and not court:
        return
    if abs(b["x"] - 44.3) < 0.1 and abs(b["y"]) < 0.1 and not court:     # the block next to Halloran Court carries the phone mast
        P.put("SM_Roof_Mast", b, -6.6, 3.2, H, rz=0)
        room.taken.append((-8.2, 1.4, -2.4, 4.8))
    for q in range(2 if W < 20 else 4):
        s = room.find(rng, 1.4, 1.4, (-W / 2 + 1.5, W / 2 - 1.5), (2.0, D - 2.0))
        if s:
            P.put("SM_Roof_DomeLit" if rng.random() < 0.2 else "SM_Roof_Dome", b, s[0], s[1], H)
    x = -W / 2 + 2.6
    while x < W / 2 - 1.0:
        P.put("SM_Roof_VentPipe", b, x + rng.uniform(-0.2, 0.2), D - 1.3 + rng.uniform(-0.1, 0.1), H, rz=rng.uniform(0, 360))
        if rng.random() < 0.5:
            s = room.find(rng, 1.0, 1.0, (x - 0.5, x + 1.2), (D - 3.2, D - 2.2))
            if s:
                P.put("SM_Roof_FanCowl", b, s[0], s[1], H, rz=rng.uniform(0, 360))
        x += 6.0
    for m, p, w, d, ys in (("SM_Roof_Tank", 0.35, 3.2, 2.4, (2.2, D - 2.0)), ("SM_Roof_Hatch", 0.6, 1.5, 1.4, (2.0, D - 2.0)), ("SM_Roof_Aerials", 0.6, 1.5, 1.5, (2.0, D - 2.0)),
                           ("SM_Roof_Hangout", 0.45, 1.9, 1.6, (1.6, D - 1.6)), ("SM_Roof_Leftovers", 0.35, 2.4, 2.1, (1.6, D - 1.6)),
                           ("SM_Roof_Walkway", 0.8, 2.6, 0.8, (2.0, 3.4)), ("SM_Roof_Gooseneck", 0.8, 0.8, 1.4, (2.0, D - 1.5)), ("SM_Roof_CondenserA", 0.5, 1.7, 1.9, (D - 2.2, D - 1.8))):
        if rng.random() < p or court:
            s = room.find(rng, w, d, (-W / 2 + 1.6, W / 2 - 1.6), ys, 30)
            if s:
                P.put(m, b, s[0], s[1], H, rz=rng.choice((0, 0, 180)) + rng.uniform(-6, 6))
    if rng.random() < 0.5 or court:
        P.put("SM_Roof_Balls", b, rng.uniform(-W / 2 + 1.2, W / 2 - 1.2), 0.8, H, rz=rng.uniform(-20, 20))
    if rng.random() < 0.5:                                 # guard rails along the back, where the pipes need looking after
        x = rng.uniform(-W / 2 + 2.4, W / 2 - 5.4)
        for q in range(2):
            P.put("SM_Roof_Rail", b, x + 3.0 * q, D - 0.55, H, rz=180)


def office(P, b, H, rng, t):
    W, D = 30.0, 20.0
    P.put("SM_Roof_Set_Office8", b, 0, 0, H)
    room = Room(-W / 2 + 1.4, W / 2 - 1.4, 1.4, D - 1.4, [(-8.0, 4.4, 8.0, 15.6)])
    if rng.random() < 0.12:
        s = room.find(rng, 3.0, 3.0, (-12.0, -10.4), (6.0, 14.0))
        if s:
            P.put("SM_Roof_Mast", b, s[0], s[1], H, rz=90)
            room.taken.append((s[0] - 1.6, s[1] - 1.5, s[0] + 1.6, s[1] + 4.2))
    for q in range(3):
        side = rng.choice((-1, 1))
        s = room.find(rng, 1.2, 5.2, (side * 11.0 - 1.4, side * 11.0 + 1.4), (5.0, 15.0))
        if s:
            P.put("SM_Roof_Duct", b, s[0], s[1], H, rz=90 if rng.random() < 0.5 else -90)
    if t == 2:
        return
    s = room.find(rng, 2.6, 3.4, (-12.0, 12.0), (3.0, 17.0), 30)
    if s and rng.random() < 0.6:
        P.put("SM_Roof_Tank", b, s[0], s[1], H, rz=90)
    for m, k, w, d in (("SM_Roof_FanCowl", 4, 1.0, 1.0), ("SM_Roof_Dome", 3, 1.4, 1.4), ("SM_Roof_VentPipe", 5, 0.5, 0.5), ("SM_Roof_Walkway", 4, 2.6, 0.8), ("SM_Roof_CondenserB", 3, 1.8, 1.9), ("SM_Roof_Gooseneck", 2, 0.8, 1.4)):
        for q in range(k):
            if rng.random() < 0.7:
                s = room.find(rng, w, d, (-W / 2 + 2, W / 2 - 2), rng.choice(((2.2, 4.0), (16.0, 17.8), (4.0, 16.0))))
                if s:
                    P.put(m, b, s[0], s[1], H, rz=rng.choice((0, 180)))


def terrace(P, b, rng, t):
    W, D, n, H = b["spec"]
    hw, rise = W / n, 2.5 if D < 9.5 else 2.9
    R, ym = H + rise, D / 2
    a = math.atan2(rise, ym)
    ca, sa, L = math.cos(a), math.sin(a), math.hypot(rise, ym)
    deg = math.degrees(a)
    zs = (rise / ym) / (2.5 / 4.5)
    # the terrace as it was built, and what each house has done since
    ridge_kind = rng.choice(("Round", "Round", "Angle", "Angle", "Crest")) if hw < 5.5 else rng.choice(("Round", "Angle"))
    foot = rng.choice(("Lead", "Lead", "Cement"))
    tops = rng.choice(("A", "A", "B", "B", "C"))
    for i in range(n + 1):
        cx = -W / 2 + i * hw
        if 0 < i < n:
            top = tops if rng.random() < 0.6 else rng.choice("ABCD")
            P.put("SM_Roof_StackTop" + top, b, cx, ym, R + 1.2, rz=rng.choice((0, 180)))
            if t < 2:
                f = foot if rng.random() < 0.8 else rng.choice(("Lead", "Cement"))
                P.put("SM_Roof_StackFoot" + f, b, cx, ym, R, s=(1.0, 1.0, round(zs, 3)), tilt=0.001)
        else:
            P.put("SM_Roof_StackEnd" + rng.choice("AB"), b, cx + (0.18 if i == 0 else -0.18), ym, R + 1.2, rz=0 if i == 0 else 180)
    if rng.random() < 0.3 and t < 2:
        for i in range(n + 1):
            cx = -W / 2 + i * hw + (0.13 if i == 0 else -0.13 if i == n else 0.0)
            for s in (0, 1):
                P.put("SM_Roof_SlopeParty", b, cx, 0.0 if s == 0 else D, H, rz=180 * s, tilt=deg, s=(1.0, round((L - 0.8 / ca) / 4.23, 3), 1.0))
    for i in range(n):
        X0 = -W / 2 + i * hw
        xm = X0 + hw / 2
        if t < 2:
            k = ridge_kind if rng.random() < 0.72 else rng.choice(("Round", "Angle"))
            P.put("SM_Roof_Ridge%d%s" % (round(hw), k if hw < 5.5 or k != "Crest" else "Round"), b, xm, ym, R + 0.004, rz=rng.choice((0, 180)))
        taken = {0: [], 1: []}

        def on_slope(mesh, side, w, h, us, vs, spin=0.0, tries=12):
            for _ in range(tries):
                u, v = rng.uniform(*us), rng.uniform(*vs)
                r = (u - w / 2, v - h / 2, u + w / 2, v + h / 2)
                if r[0] < 0.42 or r[2] > hw - 0.42 or r[1] < 0.1 or r[3] > L - 0.25 or any(plots.hit(r, q, 0.08) for q in taken[side]):
                    continue
                taken[side].append(r)
                P.put(mesh, b, X0 + u, v * ca if side == 0 else D - v * ca, H + v * sa + 0.004, rz=180 * side, tilt=deg)
                return True
            return False

        def back(p=0.72):
            return 1 if rng.random() < p else 0
        if rng.random() < (0.075 if hw < 5.5 else 0.10):
            side = back(0.86)
            m = "A" if hw < 5.5 else "B"
            wd = 2.7 if m == "A" else 3.7
            taken[side].append((hw / 2 - wd / 2 - 0.2, 0.7, hw / 2 + wd / 2 + 0.2, L))
            P.put("SM_Roof_Dormer" + m, b, xm, 0.0 if side == 0 else D, H, rz=180 * side, s=(1.0, 1.0, round(zs, 3)), tilt=0.001)
        r = rng.random()
        if r < 0.045:
            on_slope("SM_Roof_SlopeTarp", back(0.6), 2.9, 3.0, (1.5, hw - 1.5), (1.9, L - 1.5))
        elif r < 0.085 and t < 2:
            on_slope("SM_Roof_SlopeHole", back(0.6), 2.0, 2.8, (1.3, hw - 1.3), (1.8, L - 1.3))
        elif r < 0.11:
            on_slope("SM_Roof_SlopeSolar", back(0.5), 4.3, 3.5, (hw / 2 - 0.05, hw / 2 + 0.05), (L / 2, L / 2 + 0.3))
        if t == 2:
            continue
        for q in range(rng.choice((0, 0, 1, 1, 2))):
            if rng.random() < 0.22:
                on_slope("SM_Roof_SlopeWindowLit" if rng.random() < 0.14 else "SM_Roof_SlopeWindow", back(0.7), 1.2, 1.6, (1.0, hw - 1.0), (2.2, L - 1.2))
        if rng.random() < 0.6:
            v = rng.uniform(0.9, 2.2)
            u = 2.1 + rng.uniform(-0.2, 0.2)
            if not any(plots.hit((u - 0.25, v - 0.3, u + 0.25, v + 0.3), q) for q in taken[1]):
                taken[1].append((u - 0.25, v - 0.3, u + 0.25, v + 0.3))
                P.put("SM_Roof_SlopePipe", b, X0 + hw - u, D - v * ca, H + v * sa, rz=180)
        if rng.random() < 0.4:
            on_slope("SM_Roof_SlopeSlip" + rng.choice("AB"), back(0.6), 1.4, 2.0, (1.1, hw - 1.1), (1.5, L - 0.9))
        if rng.random() < 0.12:
            on_slope("SM_Roof_SlopeVents", back(0.5), 1.5, 0.5, (1.2, hw - 1.2), (1.4, L - 0.8))


def main():
    with open(plots.CITY) as f:
        layout = json.load(f)
    bs = plots.buildings(layout)
    boxes = shop_boxes()
    P = Placed()
    count = {}
    for b in bs:
        rng = random.Random(SEED * 1009 + int(round(b["x"] * 10)) * 733 + int(round(b["y"] * 10)))
        m, t = b["mesh"][8:], tier(b)
        count[(m, t)] = count.get((m, t), 0) + 1
        if m in ("ShopRow4", "ShopRow3", "ShopCorner"):
            n = {"ShopRow4": 4, "ShopRow3": 3, "ShopCorner": 2}[m]
            shops(P, b, n, 13.0 if m == "ShopRow3" else 10.0, boxes, rng, t)
        elif m in ("Flats5", "Flats6"):
            flats(P, b, 15.0 if m == "Flats5" else 18.0, rng, t)
        elif m == "Office8":
            office(P, b, 28.8, rng, t)
        elif m == "WarehouseFlat":
            P.put("SM_Roof_Set_WarehouseFlat", b, 0, 0, 15.0)
            for q in range(6):
                P.put("SM_Roof_FanCowl", b, -20 + q * 7.6 + rng.uniform(-1, 1), rng.choice((2.4, 21.4)), 15.0, rz=rng.uniform(0, 360))
            P.put("SM_Roof_Tank", b, rng.choice((-20.5, 20.0)), 21.0, 15.0)
            P.put("SM_Roof_Leftovers", b, rng.uniform(-18, 18), 2.6, 15.0, rz=rng.uniform(0, 360))
        elif m == "Modern10":
            P.put("SM_Roof_Set_Modern10", b, 0, 0, 31.5)
        elif m == "Tower22":
            P.put("SM_Roof_Mast", b, -9.5, 7.0, 61.6)
            P.put("SM_Roof_Tank", b, 12.0, 7.5, 61.6)
        elif b["mesh"] in plots.TERRACES:
            terrace(P, b, rng, t)
    # a cradle on the two offices nearest to Halloran Road, on the face that looks towards it
    off = sorted((b for b in bs if b["mesh"] == "SM_City_Office8"), key=lambda b: math.hypot(b["x"] - 40.0, b["y"] + 7.0))
    for b in off[:2]:
        faces = [(0.0, 1.35, 0.0), (0.0, 18.65, 180.0), (-13.65, 10.0, -90.0), (13.65, 10.0, 90.0)]
        lx, ly, rz = min(faces, key=lambda f: math.hypot(plots.local(b, f[0], f[1])[0] - 40.0, plots.local(b, f[0], f[1])[1] + 7.0))
        P.put("SM_Roof_Cradle", b, lx, ly, 28.8, rz=rz)
    # Halloran Court itself: the kit's own building, the same plan as Flats6, its roof slab's top at z 18.25
    court = {"mesh": "SM_City_Flats6", "i": 999, "x": 9.3, "y": 0.0, "rot": 0, "c": 1, "s": 0, "spec": (18.6, 12.6)}
    flats(P, court, 18.262, random.Random(SEED), 0, court=True)
    # two bare sign frames on Halloran Road's tall shops, where the street and the home screen see them against the sky
    tall = [b for b in bs if b["mesh"] == "SM_City_ShopRow3" and b["rot"] == 180 and -40 < b["x"] < 130 and b["y"] > -20]
    for b in tall[:2]:
        P.put("SM_Roof_SignFrame", b, 0.6, 1.75, 13.0)
    out = os.environ.get("TD_ROOFS_OUT") or OUT
    P.save(out, "Roof kit on Low Bank, Unreal cm; made by blender/td_roof_layout.py")
    total = sum(len(v) for v in P.items.values())
    print("[roofs] %d instances of %d meshes -> %s" % (total, len(P.items), out))
    for m, v in sorted(P.items.items()):
        print("   %-28s %5d" % (m, len(v)))
    print("tall:", [(round(b["x"]), round(b["y"])) for b in tall], "tiers", count)


if __name__ == "__main__":
    main()
