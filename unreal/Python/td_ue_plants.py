"""THE DROP - what lies and grows on Low Bank's ground (L_HalloranCourt): fallen plane leaves, weeds, moss, buddleia, ivy, brambles,
and the back gardens' winter grass, hedges, fruit trees and conifers.

Run first:  blender/td_plants_leaves.py -- export, and -- mush;  blender/td_plants_weeds.py -- export;
            blender/td_sward_layout.py (the estate's lawns blade by blade, put down on the rim's ground);
            unreal/Python/td_ue_trees.py (the leaves lie where its trees stand; its helpers are used here)
Then:       UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_plants.py -unattended

Materials in /Game/TheDrop/Environment/Plants/Materials: M_Plant_Green (colour from the vertex colour), M_Plant_Mush, M_Plant_MushDecal, and
M_City_Garden in the city's folder (the lawn of td_lawn_surface.py; td_ue_city.py calls garden_material() here too).
Actors: TD_Leaves, TD_Weeds, TD_Gardens and TD_Sward (TDInstancedSet) and the decals LeafMush_000.. ; re-running replaces them.
Leaves: thickest under each plane, plastered on the pavement, banked in the gutter and against the house fronts, in the tree pits, on the
cars parked under a crown. Weeds: at the foot of the house fronts (not across doors), in the gutter, round lamp posts, moss in the paving's
joints on the shaded south side, buddleia and grass in the gutters and stacks of the houses that TD_Yards_Layout.json calls neglected or
derelict. Gardens: from TD_Yards_Layout.json's lawns, tree spots, hedges, lanes and open ground.

TD_PLANTS_ONLY=import   textures, materials and the meshes whose FBX changed; no level is loaded, so it can run beside another job;
TD_PLANTS_ONLY=everything   all of td_ue_trees.py and of this script in one go: what changed is imported, then all is placed;
TD_PLANTS_ONLY=place    placements only (short);  =leaves, weeds or gardens  that actor only;  =sward  the estate's lawns blade by blade;
TD_PLANTS_ONLY=materials  textures and materials only
TD_PLANTS_ONLY=dandelion  the rosette SM_Plant_Dandelion and its material M_Plant_Dandelion, nothing else; no level is loaded
"""
import hashlib
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_was = os.environ.get("TD_TREES_NO_RUN")
os.environ["TD_TREES_NO_RUN"] = "1"
import td_ue_trees as tr  # noqa: E402
if _was is None:
    del os.environ["TD_TREES_NO_RUN"]
try:
    import unreal
    import td_lawn_surface as lawn
except ImportError:
    unreal = None

tr.TAG = TAG = "[TD plants]"
LEAF_MESHES = ("LeavesA", "LeavesB", "LeavesC", "LeavesFew", "LeavesGutterA", "LeavesGutterB", "LeavesWallA", "LeavesWallB", "LeavesPit")
CARS = ("CarCarter", "CarCompact", "CarHatch", "CarMilano", "CarMinivan", "CarSUV", "CarSedan", "CarWagon")
WEED_MESHES = ("GrassFootA", "GrassFootB", "GrassFootC", "GrassKerb", "Dandelion", "MossJointA", "MossJointB", "MossPad", "BuddleiaA", "BuddleiaB",
               "IvyA", "IvyB", "IvyEdge", "Bramble")
GARDEN_MESHES = ("LawnA", "LawnB", "RoughA", "RoughB", "Hedge", "ConiferA", "Apple", "SwardA", "SwardB", "SwardC", "SwardThin", "SwardLong")
CULL = {"LeavesA": 7000.0, "LeavesB": 7000.0, "LeavesC": 6500.0, "LeavesFew": 4500.0, "LeavesGutterA": 8000.0, "LeavesGutterB": 8000.0, "LeavesWallA": 7000.0,
        "LeavesWallB": 7000.0, "LeavesPit": 4500.0, "GrassFootA": 5500.0, "GrassFootB": 5500.0, "GrassFootC": 6000.0, "GrassKerb": 3500.0, "Dandelion": 3000.0,
        "MossJointA": 2600.0, "MossJointB": 2600.0, "MossPad": 3200.0, "BuddleiaA": 14000.0, "BuddleiaB": 14000.0, "IvyA": 0.0, "IvyB": 0.0, "IvyEdge": 14000.0,
        "Bramble": 14000.0, "LawnA": 6500.0, "LawnB": 6500.0, "RoughA": 14000.0, "RoughB": 14000.0, "Hedge": 26000.0, "ConiferA": 0.0, "Apple": 0.0,
        "SwardA": 3800.0, "SwardB": 3800.0, "SwardC": 3800.0, "SwardThin": 3400.0, "SwardLong": 4600.0}
NEAR = 15000.0                                               # weeds and leaves within this of the start (780, 160)
SEED = 5521


# ------------------------------------------------------------------ materials
GREEN_HLSL = r"""
float3 c = VC * VC;                                          // stored as a square root
c *= lerp(0.78, 1.18, frac(Rnd * 6.7));
c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)) * float3(1.35, 1.0, 0.55), frac(Rnd * 11.3) * 0.30);     // some plants further gone than others
float w = saturate(Wet);
Rough = lerp(0.72, 0.56, w);
return c * lerp(1.0, 0.62, w);
"""


SWARD_HLSL = r"""
struct TDSward
{
    float H(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float N(float2 p)
    {
        float2 i = floor(p), f = p - i;
        f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(H(i), H(i + float2(1, 0)), f.x), lerp(H(i + float2(0, 1)), H(i + float2(1, 1)), f.x), f.y);
    }
};
TDSward T;                                                   // the same light and dark, green and yellow as the ground under it (td_lawn_surface.py)
float n1 = T.N(P.xy / 1130.0), n2 = T.N(P.xy / 310.0 + 5.0), n3 = T.N(P.xy / 74.0 + 9.0);
float3 c = VC * VC;                                          // stored as a square root
c *= lerp(0.80, 1.16, n1) * lerp(0.90, 1.08, n3);
c = lerp(c * float3(0.93, 1.04, 0.96), dot(c, float3(0.21, 0.72, 0.07)) * float3(1.30, 1.01, 0.46), saturate(n2 * 0.45));
float w = saturate(Wet);
Rough = lerp(0.84, 0.72, w);
return c * lerp(1.0, 0.66, w);
"""


def sward_material():
    """M_Plant_Sward: the estate's lawns blade by blade. No colour of its own for each square metre, or one would see the squares."""
    b = tr.Mat("M_Plant_Sward", two_sided=True)
    c = b.custom(SWARD_HLSL, {"VC": b.ex("VertexColor"), "P": b.ex("WorldPosition"), "Wet": b.mpc("Wetness")}, (("Rough", "float"),), desc="TD sward")
    keep = b.custom("return float3(0, 0, S);", {"S": b.ex("TwoSidedSign")})
    b.out(base=c, rough=(c, "Rough"), normal=keep, spec=b.ex("Constant", r=0.14))
    return b.done()


def garden_material():
    """M_City_Garden: the ground of every back garden and the leftover ground inside the blocks: a lawn in December (td_lawn_surface.py)."""
    b = tr.Mat("M_City_Garden", folder="/Game/TheDrop/City/Materials")
    c = lawn.lawn_stage(b.m)
    b.out(base=c, rough=(c, "OutRough"), normal=(c, "OutN"), spec=(c, "OutSpec"))
    return b.done()


def mush_decal():
    """Rotted leaves pressed into paving and road: a decal, darker and shiny in the wet."""
    path = tr.MAT_DIR + "/M_Plant_MushDecal"
    if tr.eal.does_asset_exist(path):
        tr.eal.delete_asset(path)
    m = tr.tools.create_asset("M_Plant_MushDecal", tr.MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)      # before the domain (Substrate)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    b = tr.Mat("M_Plant_MushDecal")
    m = b.m
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    tx = b.tex(tr.texture("T_Plant_Mush_BC"))
    w = b.mpc("Wetness")
    c = b.custom("float w = saturate(Wet); Rough = lerp(0.8, 0.32, w); return T * lerp(1.0, 0.6, w);", {"T": tx, "Wet": w}, (("Rough", "float"),), desc="TD mush")
    a = b.custom("return saturate(A * 0.85);", {"A": (tx, "A")}, out="float")
    b.out(base=c, rough=(c, "Rough"), opacity=a)
    return b.done(instanced=False)


def plant_materials():
    for t in ("T_Plant_Mush_BC", "T_Plant_LeafBed_BC", "T_Plant_LeafBed_N", "T_Plant_LeafBed_ORM", "T_Plant_Soil_BC", "T_Plant_Soil_N", "T_Plant_Soil_ORM"):
        tr.texture(t)
    stamp = tr.stamp_of(tr.MATERIAL_CODE, (os.path.abspath(__file__), "materials", "where things are (no editor needed below)"))
    old = tr.stamped(("M_Plant_Green", "M_Plant_Mush", "M_Plant_MushDecal", "M_Plant_Sward"), stamp)
    lawn_is = stamp + lawn.stamp()
    garden = tr.stamped(("M_City_Garden",), lawn_is, "/Game/TheDrop/City/Materials")
    if not garden:
        garden = {"M_City_Garden": garden_material()}
        tr.put_stamp(garden, lawn_is)
        tr.log("materials: M_City_Garden")
    if old:
        tr.log("materials are up to date")
        return {**old, **garden}
    b = tr.Mat("M_Plant_Green", two_sided=True)
    c = b.custom(GREEN_HLSL, {"VC": b.ex("VertexColor"), "Rnd": b.ex("PerInstanceRandom"), "Wet": b.mpc("Wetness")}, (("Rough", "float"),), desc="TD green")
    # blades and leaves carry the normals they should be lit with; a back face must not turn them over
    keep = b.custom("return float3(0, 0, S);", {"S": b.ex("TwoSidedSign")})
    b.out(base=c, rough=(c, "Rough"), normal=keep, spec=b.ex("Constant", r=0.18))
    made = {"M_Plant_Green": b.done(), "M_Plant_Mush": tr.textured("M_Plant_Mush", "T_Plant_LeafBed", (0.95, 0.92, 0.88), wet_rough=0.28),
            "M_Plant_MushDecal": mush_decal(), "M_Plant_Sward": sward_material()}
    tr.put_stamp(made, stamp)
    tr.log("materials: %s" % ", ".join(sorted(made)))
    return {**made, **garden}


# ------------------------------------------------------------------ where things are (no editor needed below)
FRONTS = {"SM_City_Terrace4": 2000.0, "SM_City_Terrace5": 2500.0, "SM_City_Terrace6": 3000.0, "SM_City_Terrace3R": 1800.0, "SM_City_ShopRow4": 2400.0,
          "SM_City_ShopRow3": 1800.0, "SM_City_ShopCorner": 1200.0, "SM_City_Flats5": 3060.0, "SM_City_Flats6": 1860.0}


def near(x, y, r=NEAR):
    return math.hypot(x - 780.0, y - 160.0) < r


def frame(yaw):
    a = math.radians(yaw)
    return (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))        # local +X and +Y in the world


def fronts(layout):
    """[(x, y, yaw, width, [door positions along it], mesh, index)] of the buildings on a street near the start."""
    out = []
    for key, b in sorted(layout["batches"].items()):
        if key.endswith("|far") or b["mesh"] not in FRONTS:
            continue
        w = FRONTS[b["mesh"]]
        d = tr.DOORS.get(b["mesh"])
        doors = [-d[0] * d[1] / 2 + i * d[1] + (d[3] if i % 2 else d[2]) for i in range(d[0])] if d else [k for k in ()]
        if b["mesh"].startswith("SM_City_Flats"):
            bays = 10 if b["mesh"].endswith("5") else 6
            doors = [-w / 2 + 30.0 + 300.0 * q + 150.0 for q in range(bays) if q % 4 == 1]
        for i, (x, y, z, yaw, sz) in enumerate(b["items"]):
            if near(x, y, NEAR + 1500.0):
                out.append((x, y, yaw, w, doors, b["mesh"], i))
    return out


def on_street(x, y, yaw):
    """True if this front is 7 m from the centre of a street with a raised pavement."""
    (cx, sx), (cy, sy) = frame(yaw)
    px, py = x + 700.0 * cy, y + 700.0 * sy
    return any(abs(px - k) < 60.0 for k in tr.XS) or any(abs(py - k) < 60.0 for k in tr.YS)


def wall_at(fr, x, y, yaw):
    """Is there a house front, clear of a door, at (x, y) with this yaw?"""
    (ax, ay), (bx, by) = frame(yaw)
    for (fx, fy, fyaw, w, doors, mesh, i) in fr:
        if abs((fyaw - yaw + 180.0) % 360.0 - 180.0) > 1.0:
            continue
        dx, dy = x - fx, y - fy
        u, v = dx * ax + dy * ay, dx * bx + dy * by
        if abs(v) < 40.0 and abs(u) < w / 2 - 60.0 and all(abs(u - d) > 150.0 for d in doors):
            return True
    return False


def put(items, name, x, y, z, yaw=0.0, s=1.0, pitch=0.0, roll=0.0, sx=None):
    items.setdefault(name, []).append((x, y, z, pitch, roll, yaw, sx if sx is not None else s, s, s))


def green_at(x, y, rim):
    """The top of the estate's grass at (x, y), from td_rim_ground.py's layout; None off the grass and where it sags to the hole."""
    for x0, y0, x1, y1, z in rim.get("grass") or []:
        if x0 + 40.0 < x < x1 - 40.0 and y0 + 40.0 < y < y1 - 40.0 and 4.0 < z < 13.0:
            return z
    return None


def leaf_items(layout, rng):
    """Leaves and the mush decals: ({mesh: transforms}, [(x, y, z, yaw, size)])."""
    items, mush = {}, []
    trees = tr.plan(layout)
    rim = tr.rim_layout()
    fr = fronts(layout)
    gullies = [(q[0], q[1]) for b in layout["batches"].values() if b["mesh"] == "SM_City_Gully" for q in b["items"] if near(q[0], q[1], NEAR + 2000.0)]
    cars = [(c, q) for c in CARS for q in layout["batches"].get("SM_City_" + c, {"items": []})["items"] if near(q[0], q[1], NEAR + 2000.0)]
    drop = {"PlaneA": 1.0, "PlaneB": 0.9, "PlaneC": 1.25, "PlaneD": 0.7, "PlaneE": 1.0, "PlanePollard": 0.55, "PlaneYoung": 0.12}
    under = set()
    for name, qs in trees.items():
        amount = drop.get(name[:6] if len(name) == 7 else name)
        for q in qs:
            x, y, z, yaw = q[0], q[1], q[2], round(q[5] / 90.0) * 90.0
            if not near(x, y, NEAR + 1000.0):
                continue
            if name in ("PlaneEstateA", "PlaneEstateB", "PlaneLean", "Birch", "Cherry"):
                for k in range({"PlaneEstateA": 22, "PlaneEstateB": 18}.get(name, 0)):
                    a, r = rng.uniform(0, 6.283), 620.0 * math.sqrt(rng.random())
                    px, py = x + r * math.cos(a), y + r * math.sin(a)
                    pz = green_at(px, py, rim) if rim else 0.0
                    if pz is not None and tr.from_rim(px, py) > 500.0:
                        put(items, rng.choice(("LeavesA", "LeavesB", "LeavesB", "LeavesC", "LeavesC")), px, py, pz + 0.7, rng.uniform(0, 360))
                continue
            if amount is None:
                continue
            (ax, ay), (bx, by) = frame(yaw)

            def at(u, v):
                return x + u * ax + v * bx, y + u * ay + v * by
            if amount > 0.3:
                put(items, "LeavesPit", x, y, 17.4, rng.uniform(0, 360))
            # the pavement: its middle is 90 cm behind the tree, a patch just fits between the kerb and the wall
            for u, kinds in ((0, ("LeavesA",)), (-245, ("LeavesA", "LeavesB")), (245, ("LeavesB", "LeavesA")), (-490, ("LeavesB", "LeavesC")), (490, ("LeavesC", "LeavesB")),
                             (-735, ("LeavesFew", "LeavesC")), (735, ("LeavesFew", "LeavesC"))):
                if rng.random() < amount * (1.0 if abs(u) < 300 else 0.72):
                    px, py = at(u + rng.uniform(-40, 40), -90.0 + rng.uniform(-6, 6))
                    put(items, rng.choice(kinds), px, py, 15.25, yaw + rng.choice((0.0, 180.0)))
            # hardly any in the lane: wheels and wind have moved them to the kerb and under what stands there
            if rng.random() < 0.35 * amount:
                px, py = at(rng.uniform(-420, 420), 60.0 + rng.uniform(125, 150))
                put(items, "LeavesFew", px, py, 0.3, rng.uniform(0, 360))
            for k in range(-4, 5):
                u = k * 236.0 + rng.uniform(-20, 20)
                if rng.random() < amount * 1.25 * math.exp(-(k / 3.0) ** 2) + 0.08:
                    px, py = at(u, 60.0)
                    if any(math.hypot(px - g[0], py - g[1]) < 110.0 for g in gullies):
                        continue
                    put(items, "LeavesGutterA" if abs(k) < 3 and rng.random() < 0.7 else "LeavesGutterB", px, py, 0.2, yaw, sx=rng.uniform(0.88, 1.06))
            for k in range(-3, 4):
                if rng.random() < 0.80 * amount:
                    px, py = at(k * 215.0 + rng.uniform(-60, 60), -240.0)
                    if wall_at(fr, px, py, yaw):
                        put(items, rng.choice(("LeavesWallA", "LeavesWallB", "LeavesWallB")), px, py, 15.2, yaw, sx=rng.uniform(0.88, 1.06))
            for c, q2 in cars:                               # under a parked car nothing moves them
                if math.hypot(q2[0] - x, q2[1] - y) < 900.0 and (q2[0], q2[1], 0) not in under and rng.random() < 0.85 * amount:
                    under.add((q2[0], q2[1], 0))
                    ca, sa = math.cos(math.radians(q2[3])), math.sin(math.radians(q2[3]))
                    for du in (-95.0, 100.0):
                        items.setdefault(rng.choice(("LeavesA", "LeavesB")), []).append((q2[0] + du * ca, q2[1] + du * sa, 0.3, 0.0, 0.0, q2[3] + rng.choice((0.0, 180.0)), 0.85, 0.72, 1.0))
                if math.hypot(q2[0] - x, q2[1] - y) < 620.0 and (q2[0], q2[1]) not in under and rng.random() < 0.55 + 0.5 * amount:
                    under.add((q2[0], q2[1]))
                    items.setdefault("LeavesOn" + c, []).append((q2[0], q2[1], q2[2] + 0.4, 0.0, 0.0, q2[3], 1.0, 1.0, 1.0))
            if near(x, y, 13000.0) and amount > 0.3:
                px, py = at(rng.uniform(-160, 160), -80.0)
                mush.append((px, py, 15.0, rng.uniform(0, 360), rng.uniform(100, 135)))
                if rng.random() < 0.7:
                    px, py = at(rng.uniform(-260, 260), 175.0)
                    mush.append((px, py, 0.0, rng.uniform(0, 360), rng.uniform(100, 130)))
    # a few have blown on, between the trees
    for (x, y, yaw, w, doors, mesh, i) in fr:
        if not on_street(x, y, yaw):
            continue
        (ax, ay), (bx, by) = frame(yaw)
        for k in range(int(w / 700.0)):
            if rng.random() < 0.5:
                u = rng.uniform(-w / 2 + 140, w / 2 - 140)
                put(items, "LeavesFew", x + u * ax + 150 * bx, y + u * ay + 150 * by, 15.25, rng.choice((0.0, 180.0)) + yaw)
            if rng.random() < 0.16:
                u = rng.uniform(-w / 2 + 140, w / 2 - 140)
                if wall_at(fr, x + u * ax, y + u * ay, yaw):
                    put(items, "LeavesWallB", x + u * ax, y + u * ay, 15.2, yaw)
    return items, mush


def houses_gone_to_seed(yards):
    """{(terrace mesh, index in its batch): {house: state}} for the neglected and derelict ones."""
    out = {}
    for y in yards.get("yards", ()):
        if y["state"] in ("neglected", "derelict") and y["kind"] == "house":
            out.setdefault((y["house"], y["at"][0]), {})[y["at"][1]] = y["state"]
    return out


def weed_items(layout, yards, rng):
    items = {}
    fr = fronts(layout)
    for (x, y, yaw, w, doors, mesh, i) in fr:
        if not on_street(x, y, yaw):
            continue
        (ax, ay), (bx, by) = frame(yaw)
        shaded = by < -0.5                                   # the front faces north: damp all winter
        shop = "Shop" in mesh
        u = -w / 2 + rng.uniform(20, 160)
        while u < w / 2 - 50:
            if all(abs(u - d) > 105.0 for d in doors):
                px, py = x + u * ax + 0.4 * bx, y + u * ay + 0.4 * by
                r = rng.random()
                put(items, "GrassFootC" if r < 0.18 and not shop else "GrassFootA" if r < 0.55 else "GrassFootB", px, py, 15.0, yaw, rng.uniform(0.75, 1.15), sx=rng.uniform(0.8, 1.2))
                if shaded and rng.random() < 0.7:
                    v = u + rng.uniform(40, 120)
                    put(items, "MossPad", x + v * ax + 0.3 * bx, y + v * ay + 0.3 * by, 15.0, yaw, rng.uniform(0.7, 1.4))
            u += rng.uniform(150, 520) * (1.7 if shop else 1.0)
        # moss in the paving's own joints (its slabs lie on a 60 cm grid in world x and y, the joint 1 cm short of each line)
        for _ in range(int(w / (90.0 if shaded else 330.0))):
            u, v = rng.uniform(-w / 2, w / 2), min(abs(rng.gauss(0, 90)) + 25, 270)
            px, py = x + u * ax + v * bx, y + u * ay + v * by
            nm = rng.choice(("MossJointA", "MossJointB", "MossJointB"))
            if rng.random() < 0.6:
                put(items, nm, (math.floor(px / 60.0) + 0.5) * 60.0, round(py / 60.0) * 60.0 - 1.0, 15.0, 0.0, 1.0)
            else:
                put(items, nm, round(px / 60.0) * 60.0 - 1.0, (math.floor(py / 60.0) + 0.5) * 60.0, 15.0, 90.0, 1.0)
        # in the gutter at the kerb's foot
        for _ in range(int(w / 420.0)):
            u = rng.uniform(-w / 2, w / 2)
            put(items, "GrassKerb", x + u * ax + 301.5 * bx, y + u * ay + 301.5 * by, 0.0, yaw, rng.uniform(0.7, 1.3))
    # round the feet of lamp posts, signals and bollards
    for b in layout["batches"].values():
        r = {"SM_City_Lamp": 17.0, "SM_City_Bollard": 14.0}.get(b["mesh"])
        if not r:
            continue
        for (x, y, z, yaw, sz) in b["items"]:
            if near(x, y, 11000.0):
                for _ in range(rng.choice((1, 2, 2, 3))):
                    a = rng.uniform(0, 360)
                    (_, _), (bx, by) = frame(a)
                    put(items, rng.choice(("GrassKerb", "GrassKerb", "Dandelion")), x + r * bx, y + r * by, 15.0, a, rng.uniform(0.6, 1.0))
    # Halloran Court's own front
    for u in (40, 170, 560, 640, 1040, 1230, 1500, 1790):
        put(items, rng.choice(("GrassFootA", "GrassFootB")), u, 4.0, 15.0, 0.0, rng.uniform(0.7, 1.1))
    # gutters and stacks of the houses nobody looks after: terraces are D deep, eaves at H, ridge at H + rise, a stack on every party wall
    dims = {"SM_City_Terrace4": (4, 500.0, 900.0, 600.0, 250.0), "SM_City_Terrace5": (5, 500.0, 900.0, 600.0, 250.0), "SM_City_Terrace6": (6, 500.0, 900.0, 600.0, 250.0),
            "SM_City_Terrace3R": (3, 600.0, 1000.0, 900.0, 290.0)}
    bad = houses_gone_to_seed(yards)
    for mesh, (n, hw, D, H, rise) in dims.items():
        for i, (x, y, z, yaw, sz) in enumerate(layout["batches"].get(mesh, {"items": []})["items"]):
            if not near(x, y, 17000.0):
                continue
            (ax, ay), (bx, by) = frame(yaw)
            for h, state in bad.get((mesh, i), {}).items():
                u0 = -n * hw / 2 + h * hw
                for back in (False, True):
                    v = 7.0 if not back else -D - 7.0
                    for _ in range(rng.randint(1, 4) if state == "derelict" else rng.randint(0, 2)):
                        u = u0 + rng.uniform(30, hw - 30)
                        put(items, "GrassKerb", x + u * ax + v * bx, y + u * ay + v * by, H - 2.0, yaw, rng.uniform(1.0, 1.9))
                    if rng.random() < (0.45 if state == "derelict" else 0.16):
                        u = u0 + rng.uniform(40, hw - 40)
                        put(items, "BuddleiaB", x + u * ax + v * bx, y + u * ay + v * by, H - 3.0, rng.uniform(0, 360), rng.uniform(0.7, 1.25))
                if rng.random() < (0.40 if state == "derelict" else 0.12):
                    u = min(max(u0 + rng.choice((-20.0, 20.0)), -n * hw / 2 + 14.0), n * hw / 2 - 14.0)
                    v = -D / 2 + rng.choice((-62.0, 62.0))
                    put(items, "BuddleiaB", x + u * ax + v * bx, y + u * ay + v * by, H + rise + 119.0, rng.uniform(0, 360), rng.uniform(0.6, 1.0))
    ivy_gable(layout, items, rng)
    # brambles along the building site's hoarding (its west and south sides), where nobody goes
    for k in range(9):
        put(items, "Bramble", 13096.0, -10350.0 - k * 330.0 - rng.uniform(0, 120), 15.0, 90.0, rng.uniform(0.8, 1.25))
    for k in range(9):
        put(items, "Bramble", 13400.0 + k * 420.0 + rng.uniform(0, 160), -10094.0, 15.0, 0.0, rng.uniform(0.8, 1.25))
    return items


def ivy_gable(layout, items, rng, mesh="SM_City_Terrace6", centre=(-8000.0, 0.0)):
    """The east gable of the terrace at (-8000, 0), over the garden beside Halloran Road: ivy from its back corner up to the stack."""
    hit = [q for q in layout["batches"][mesh]["items"] if abs(q[0] - centre[0]) < 50 and abs(q[1] - centre[1]) < 50]
    if not hit:
        return
    x, y, z, yaw, sz = hit[0]
    (ax, ay), (bx, by) = frame(yaw)
    W, D, H, rise = 1500.0, 900.0, 600.0, 250.0
    g = yaw - 90.0                                           # local +Y of a piece points away from the gable, local +X's side
    v = 40.0
    for r in range(8):
        zc = 80.0 + r * 112.0
        for c in range(9):
            q = -D + 60.0 + c * 100.0                        # along the gable from the back corner to the front
            lean = 330.0 + 90.0 * math.sin(r * 1.1) + rng.uniform(-60, 60)
            wide = lean * (1.35 - 0.11 * r)
            roof = H + rise * (1.0 - abs(q + D / 2) / (D / 2)) - 85.0
            if zc > roof or abs(q + D * 0.62) > wide:
                continue
            edge = abs(q + D * 0.62) > wide - 90.0 or r == 7
            px, py = x + W * ax + q * bx, y + W * ay + q * by
            put(items, "IvyEdge" if edge and rng.random() < 0.6 else rng.choice(("IvyA", "IvyB")), px + 1.0 * ax, py + 1.0 * ay, zc + 15.0, g, rng.uniform(0.92, 1.12),
                sx=rng.uniform(0.95, 1.1))


def lawn_numbers(x, y):
    """(bare, trodden), 0..1, at a place on the estate's grass: LAWN_HLSL's own sum for ground whose mesh says nothing about it."""
    f32 = lambda v: math.fmod(v, 1.0) if v >= 0 else v - math.floor(v)                                  # noqa: E731

    def h(a, b):
        q = [f32(a * 0.1031), f32(b * 0.1031), f32(a * 0.1031)]
        d = q[0] * (q[1] + 33.33) + q[1] * (q[2] + 33.33) + q[2] * (q[0] + 33.33)
        q = [v + d for v in q]
        return f32((q[0] + q[1]) * q[2])

    def n(a, b):
        i, j = math.floor(a), math.floor(b)
        u, v = a - i, b - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v
    sat = lambda v: min(1.0, max(0.0, v))                                                               # noqa: E731
    n1, n2, n3, n4 = n(x / 1130.0, y / 1130.0), n(x / 310.0 + 5.0, y / 310.0 + 5.0), n(x / 74.0 + 9.0, y / 74.0 + 9.0), n(x / 19.0 + 3.0, y / 19.0 + 3.0)
    kx, ky = min(tr.XS, key=lambda k: abs(k - x)), min(tr.YS, key=lambda k: abs(k - y))
    ex, ey = abs(x - kx) - 720.0, abs(y - ky) - 720.0
    edge = min(ex, ey)
    turn = h(kx * 0.013 + (3.0 if x > kx else 7.0), ky * 0.013 + (1.0 if y > ky else 5.0))
    cut = 300.0 + 260.0 * f32(turn * 7.3)
    dp = abs(ex + ey - cut + (n2 - 0.5) * 130.0 + (n3 - 0.5) * 36.0) * 0.7071 if max(ex, ey) < 900.0 else 1.0e4
    bare = max(sat((25.0 + 24.0 * n3 - dp) / 32.0), sat((-12.0 + 74.0 * n2 * n2 + 22.0 * n4 - edge) / 24.0), sat((n1 * 0.42 + n2 * 0.58 - 0.72) * 6.0) * 0.80)
    trod = max(sat((120.0 + 50.0 * n2 - dp) / 95.0), sat((70.0 + 90.0 * n2 - edge) / 90.0) * 0.7)
    return bare, trod


# the estate's lawns, blade by blade: (x0, y0, x1, y1, height), right up to the paths and kerbs. They may cross the hole's edge and the hole itself:
# td_sward_layout.py drops each piece on the broken ground and leaves out what finds no grass there
SWARD = ((-2250.0, -3350.0, -1050.0, -100.0, 9.8), (-1050.0, -3335.0, -842.0, -1655.0, 9.8), (-1050.0, -1655.0, -404.0, -60.0, 10.0), (-400.0, -1376.0, -10.0, -60.0, 10.0),
         (1864.0, -1376.0, 2596.0, -60.0, 7.8), (2784.0, -1376.0, 3496.0, -60.0, 8.5), (10.0, -1376.0, 1850.0, -1268.0, 9.0), (3510.0, -1376.0, 5350.0, -1268.0, 9.0),
         (5366.0, -1376.0, 5806.0, -10.0, None), (6394.0, -2600.0, 6994.0, -10.0, None), (-400.0, -1630.0, 1516.0, -1554.0, 9.9), (1524.0, -2418.0, 2596.0, -1554.0, 9.0),
         (2332.0, -3360.0, 2596.0, -2418.0, 9.0), (2784.0, -3360.0, 5816.0, -1554.0, 9.7), (-756.0, -6450.0, 1008.0, -3384.0, 9.5), (1008.0, -6450.0, 1508.0, -5744.0, 9.5),
         (-2286.0, -6450.0, -944.0, -5404.0, 7.9), (2334.0, -6450.0, 10396.0, -5744.0, None), (6214.0, -5744.0, 10396.0, -3370.0, None), (8867.0, -3370.0, 10396.0, -10.0, None),
         (10584.0, -6450.0, 11786.0, -10.0, None), (10814.0, -7216.0, 11786.0, -6450.0, None), (-2286.0, -7216.0, 1796.0, -7014.0, 11.0), (2784.0, -7216.0, 6396.0, -7014.0, 10.1),
         (6584.0, -7216.0, 10814.0, -7014.0, 10.1), (6604.0, -8790.0, 11160.0, -7404.0, 9.3))
# where lawn meets path, and lawn meets kerb (td_rim_ground.py's REGIONS): nobody trims there, and longer grass hangs over the edge
PATHS = ((-400.0, -1550.0, 5700.0, -1380.0), (2600.0, -1380.0, 2780.0, 0.0), (2600.0, -3370.0, 2780.0, -1550.0), (10400.0, -6460.0, 10580.0, 0.0), (-400.0, -7400.0, 11200.0, -7220.0),
         (6400.0, -7220.0, 6580.0, -7000.0), (-940.0, -6460.0, -760.0, -3370.0), (1800.0, -7520.0, 2780.0, -7000.0))
KERBED = ((-260.0, -3370.0, 1520.0, -1640.0), (1520.0, -6460.0, 2320.0, -2430.0), (1020.0, -5730.0, 6200.0, -3370.0), (-2300.0, -7000.0, 10800.0, -6460.0), (5820.0, -2000.0, 6380.0, 0.0),
          (-2300.0, 0.0, 12900.0, 1100.0), (11800.0, -8800.0, 12900.0, 1100.0))
# what stands in the grass and where its feet are, cm along the mesh's own x: the mower goes round them
STANDS = {"SM_Rim_KneeRail_A": (0.0,), "SM_Rim_KneeRail_B": (0.0,), "SM_Rim_DryingPost": (0.0,), "SM_Rim_Sign_BallGames": (-20.5, 20.5), "SM_Rim_Bench": (-68.0, 68.0), "SM_City_Lamp": (0.0,)}
# the blocks' walls that stand in or beside grass: from, to, and the yaw that turns a thing's back to the wall
FEET = ((1862.0, -1255.0, 1862.0, -70.0, -90.0), (3498.0, -1255.0, 3498.0, -70.0, 90.0), (5362.0, -1255.0, 5362.0, -70.0, -90.0), (10.0, -1262.0, 1850.0, -1262.0, 180.0),
        (3510.0, -1262.0, 5350.0, -1262.0, 180.0), (-2.0, -1255.0, -2.0, -70.0, 90.0), (6996.0, -500.0, 6996.0, -20.0, 90.0))


# the car park's sides that td_rim_ground.py left without a kerb: from, to, and the stones' yaw (their face to the asphalt)
BARE_EDGES = ((-828.0, -1652.0, -828.0, -3338.0, -90.0), (-828.0, -1652.0, -262.0, -1652.0, 180.0), (-828.0, -3338.0, -262.0, -3338.0, 0.0))


def stands():
    """Where posts, legs and lamps of td_rim_estate.py stand: [(x, y)]."""
    p = os.path.join(tr.ROOT, "export", "rim", "TD_Rim_Estate.json")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        table = json.load(f)["batches"]
    return [(q[0] + u * math.cos(math.radians(q[4])), q[1] + u * math.sin(math.radians(q[4]))) for name, feet in sorted(STANDS.items()) for q in table.get(name, []) for u in feet]


def sward_items(rng):
    """The lawn's grass itself, its long edges, what the wind left in it, and the weeds along the blocks' feet. blender/td_sward_layout.py calls
    this and puts it all on the broken ground, height by height."""
    items = {}
    for x0, y0, x1, y1, z in SWARD:
        nx, ny = max(1, int(round((x1 - x0) / 100.0))), max(1, int(round((y1 - y0) / 100.0)))
        sx, sy = (x1 - x0) / nx, (y1 - y0) / ny
        lift = z if z is not None else 5.0
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + (i + 0.5) * sx, y0 + (j + 0.5) * sy
                near_n = [lawn_numbers(x + a, y + b) for a, b in ((0, 0), (-28, -28), (28, -28), (-28, 28), (28, 28))]
                bare, trod = sum(q[0] for q in near_n) / 5.0, sum(q[1] for q in near_n) / 5.0
                yaw = 90.0 * rng.randrange(4)
                if bare > 0.62:
                    continue
                if bare > 0.22 or trod > 0.60:
                    put(items, "SwardThin", x, y, lift, yaw, sx=1.0)
                else:
                    put(items, ("SwardA", "SwardB", "SwardC")[rng.randrange(3)], x, y, lift, yaw, sx=1.0)
                if rng.random() < 0.10 and bare < 0.3:                # left alone by the mower, or grown on since
                    put(items, "SwardLong", x + rng.uniform(-40, 40), y + rng.uniform(-40, 40), lift, rng.uniform(0, 360), rng.uniform(0.5, 0.9))
                if rng.random() < 0.085:
                    put(items, "LeavesFew", x, y, lift + 1.4, rng.uniform(0, 360), rng.uniform(0.7, 1.1))
                if rng.random() < 0.05:
                    put(items, "Dandelion", x, y, lift, rng.uniform(0, 360), rng.uniform(0.7, 1.2))
    for rects, off in ((PATHS, 2.0), (KERBED, 10.0)):
        for x0, y0, x1, y1 in rects:
            for ax, ay, bx, by, ox, oy in ((x0, y0, x1, y0, 0, -1), (x0, y1, x1, y1, 0, 1), (x0, y0, x0, y1, -1, 0), (x1, y0, x1, y1, 1, 0)):
                L, u = math.hypot(bx - ax, by - ay), rng.uniform(10, 50)
                while u < L - 10:
                    q = off + rng.uniform(0, 5)
                    x, y = ax + (bx - ax) * u / L + ox * q, ay + (by - ay) * u / L + oy * q
                    r, yaw = rng.random(), (0.0 if oy else 90.0) + rng.choice((0.0, 180.0)) + rng.uniform(-5, 5)
                    if r < 0.50:                                      # a strip: long along the edge, a hand wide
                        items.setdefault("SwardLong", []).append((x, y, 9.0, 0.0, 0.0, yaw, rng.uniform(0.34, 0.74), rng.uniform(0.11, 0.20), rng.uniform(0.60, 1.10)))
                    elif r < 0.80:
                        put(items, "GrassKerb", x, y, 9.0, rng.uniform(0, 360) if rng.random() < 0.3 else yaw, rng.uniform(0.9, 1.6))
                    u += rng.uniform(24.0, 62.0)
    for x, y in stands():
        s = rng.uniform(0.20, 0.30)
        items.setdefault("SwardLong", []).append((x + rng.uniform(-2, 2), y + rng.uniform(-2, 2), 9.0, 0.0, 0.0, rng.uniform(0, 360), s, s, rng.uniform(0.75, 1.35)))
        if rng.random() < 0.4:
            put(items, "GrassKerb", x, y, 9.0, rng.uniform(0, 360), rng.uniform(0.8, 1.2))
    for ax, ay, bx, by, yaw in BARE_EDGES:
        L = math.hypot(bx - ax, by - ay)
        n = int(round(L / 93.7))
        for i in range(n):
            x, y = ax + (bx - ax) * (i + 0.5) / n, ay + (by - ay) * (i + 0.5) / n
            r = rng.random()
            put(items, "RimKerb_" + ("A" if r < 0.52 else "B" if r < 0.82 else "C"), x, y, rng.uniform(-0.6, 0.6), yaw + rng.uniform(-0.5, 0.5), pitch=rng.uniform(-1.2, 1.2), roll=rng.uniform(-1.0, 1.2))
            if rng.random() < 0.7:                                # grass hangs over it from behind
                (cx, sx), (cy, sy) = frame(yaw)
                put(items, "GrassKerb", x - 13.0 * cy + rng.uniform(-30, 30) * cx, y - 13.0 * sy + rng.uniform(-30, 30) * sx, 9.0, yaw, rng.uniform(1.0, 1.7))
    for ax, ay, bx, by, yaw in FEET:
        L, u = math.hypot(bx - ax, by - ay), rng.uniform(20, 60)
        while u < L - 20:
            x, y = ax + (bx - ax) * u / L, ay + (by - ay) * u / L
            r = rng.random()
            if r < 0.74:
                put(items, rng.choice(("GrassFootA", "GrassFootC", "GrassFootC", "GrassFootB")), x, y, 9.0, yaw, rng.uniform(0.9, 1.5), sx=rng.uniform(0.9, 1.2))
            if rng.random() < 0.34:
                put(items, "MossPad", x, y, 9.0, yaw, rng.uniform(0.8, 1.6))
            if rng.random() < 0.40:
                put(items, rng.choice(("LeavesWallA", "LeavesWallB")), x, y, 9.4, yaw, sx=rng.uniform(0.8, 1.05))
            u += rng.uniform(62.0, 105.0)
    return items


def sward_layout():
    """What blender/td_sward_layout.py dropped on the broken ground."""
    p = os.path.join(tr.ROOT, "export", "plants", "TD_Sward_Layout.json")
    if not os.path.exists(p):
        tr.warn("no " + p + ": run blender/td_sward_layout.py")
        return {}
    with open(p) as f:
        return {k: [tuple(q) for q in v] for k, v in json.load(f)["items"].items()}


def lowered(items):
    """Leaves and weeds are laid out on a flat street; round the hole it has sunk, and they go down with it (TD_Sag.json)."""
    p = os.path.join(tr.ROOT, "export", "plants", "TD_Sag.json")
    if not os.path.exists(p):
        tr.warn("no " + p + ": run blender/td_sward_layout.py")
        return items
    with open(p) as f:
        g = json.load(f)
    x0, y0, step, n, road, pave = (g[k] for k in ("x0", "y0", "step", "n", "road", "pave"))

    def at(a, x, y):
        u, v = (x - x0) / step, (y - y0) / step
        i, j = int(u), int(v)
        if not (0 <= u < n - 1 and 0 <= v < n - 1):
            return None
        q = [a[j * n + i], a[j * n + i + 1], a[(j + 1) * n + i], a[(j + 1) * n + i + 1]]
        if any(k is None for k in q):
            q = [k for k in q if k is not None]
            return sum(q) / len(q) if q else None
        u, v = u - i, v - j
        return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[2] * (1 - u) + q[3] * u) * v
    p, lawn = os.path.join(tr.ROOT, "export", "rim", "TD_Rim_Heights.json"), None
    if os.path.exists(p):
        with open(p) as f:
            lawn = json.load(f)
        rim = tr.rim_layout() or {}

    def sunk(x, y):
        """The estate's ground at (x, y), cm; None off it and over the hole."""
        u, v = (x - lawn["x0"]) / lawn["step"], (lawn["y0"] - y) / lawn["step"]
        i, j, w = int(math.floor(u)), int(math.floor(v)), lawn["nx"]
        if not (0 <= i < w - 1 and 0 <= j < lawn["ny"] - 1):
            return None
        q = [lawn["z"][k] for k in (j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1)]
        if any(k is None for k in q):
            return None
        u, v = u - i, v - j
        return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[2] * (1 - u) + q[3] * u) * v
    out, moved = {}, 0
    for name, qs in items.items():
        for q in qs:
            x, y, z = q[:3]
            if lawn and y < 0.0:                                      # leaves on the estate's grass: laid out flat, and it has sagged to the hole
                g = green_at(x, y, rim)
                h = sunk(x, y) if g is not None and abs(z - g) < 4.0 else None
                if h is not None:
                    moved += abs(h - g) > 0.5
                    out.setdefault(name, []).append((x, y, z - g + h) + tuple(q[3:]))
                    continue
            if -1.0 <= z < 6.0:
                h = at(road, x, y)
                z += h if h is not None else 0.0
            elif 12.0 < z < 19.0 and 0.0 < y < 300.0:
                h = at(pave, x, y)
                z += h - 15.0 if h is not None else 0.0
            moved += abs(z - q[2]) > 0.5
            out.setdefault(name, []).append((x, y, z) + tuple(q[3:]))
    tr.log("%d of %d lowered with the street" % (moved, sum(len(v) for v in items.values())))
    return out


def garden_items(yards, rng):
    items = {}

    def scatter(rect, names, each, s0, s1, pad=70.0, z=15.0):
        x0, y0, x1, y1 = rect
        if x1 - x0 < 2 * pad or y1 - y0 < 2 * pad:
            if min(x1 - x0, y1 - y0) < 70.0:
                return
            pad = min(x1 - x0, y1 - y0) / 2 - 1.0
        n = max(1, int((x1 - x0) * (y1 - y0) / each))
        for _ in range(n):
            put(items, rng.choice(names), rng.uniform(x0 + pad, x1 - pad), rng.uniform(y0 + pad, y1 - pad), z, rng.uniform(0, 360), rng.uniform(s0, s1))
    # the estate's own lawns are sward_items()'s, on the ground as it lies now; tufts strewn over them here hung up to 18 cm in the air
    for q in yards.get("yards", ()):
        if q["near"] > 330:
            continue
        if q["lawn"] and q["near"] < 210:
            if q["ground"] == "lawn":
                scatter(q["lawn"], ("LawnA", "LawnB"), 26000.0, 0.8, 1.1)
            elif q["ground"] == "rough" or q["state"] == "derelict":
                scatter(q["lawn"], ("RoughA", "RoughB", "LawnB"), 21000.0, 0.65, 1.0, 85.0)
            elif q["state"] == "neglected":
                scatter(q["lawn"], ("LawnB", "GrassKerb", "Dandelion"), 30000.0, 0.7, 1.0)
        if q["tree"]:
            r = rng.random()
            name = "ConiferA" if r < 0.34 else "Apple"
            put(items, name, q["tree"][0], q["tree"][1], 15.0, rng.uniform(0, 360), rng.uniform(0.75, 1.15))
        if q["hedge"]:
            x0, y0, x1, y1 = q["hedge"]
            along = x1 - x0 > y1 - y0
            L = (x1 - x0) if along else (y1 - y0)
            n = max(1, int(round(L / 100.0)))
            hgt = rng.uniform(0.82, 1.25)
            for k in range(n):
                u = (k + 0.5) * L / n
                px, py = (x0 + u, (y0 + y1) / 2) if along else ((x0 + x1) / 2, y0 + u)
                items.setdefault("Hedge", []).append((px, py, 15.0, 0.0, 0.0, (0.0 if along else 90.0) + rng.choice((0.0, 180.0)), L / n / 100.0, 1.0, hgt * rng.uniform(0.96, 1.04)))
        if q["state"] in ("neglected", "derelict") and q["near"] < 190:
            x0, y0, x1, y1 = q["rect"]
            for _ in range(2 if q["state"] == "neglected" else 5):    # along the walls
                side = rng.randrange(4)
                u = rng.uniform(0.12, 0.88)
                px, py, yw = ((x0 + u * (x1 - x0), y0 + 8, 0.0), (x0 + u * (x1 - x0), y1 - 8, 180.0), (x0 + 8, y0 + u * (y1 - y0), -90.0), (x1 - 8, y0 + u * (y1 - y0), 90.0))[side]
                put(items, rng.choice(("GrassFootA", "GrassFootC")), px, py, 15.0, yw, rng.uniform(0.9, 1.5))
            if q["state"] == "derelict" and rng.random() < 0.6 and q["lawn"]:
                a = q["lawn"]
                put(items, "BuddleiaA", (a[0] + a[2]) / 2, (a[1] + a[3]) / 2, 15.0, rng.uniform(0, 360), rng.uniform(0.7, 1.2))
    for o in yards.get("open", ()):
        x0, y0, x1, y1 = o["rect"]
        if not near((x0 + x1) / 2, (y0 + y1) / 2, 21000.0):
            continue
        scatter(o["rect"], ("RoughA", "RoughB", "RoughB", "LawnB"), 34000.0, 0.8, 1.2, 110.0)
        for _ in range(max(1, int((x1 - x0) * (y1 - y0) / 700000.0))):
            side = rng.randrange(4)
            u = rng.uniform(0.2, 0.8)
            px, py, yw = ((x0 + u * (x1 - x0), y0 + 12, 0.0), (x0 + u * (x1 - x0), y1 - 12, 180.0), (x0 + 12, y0 + u * (y1 - y0), -90.0), (x1 - 12, y0 + u * (y1 - y0), 90.0))[side]
            put(items, "Bramble", px, py, 15.0, yw, rng.uniform(0.7, 1.1))
        if (x1 - x0) * (y1 - y0) > 900000.0:
            put(items, "BuddleiaA", rng.uniform(x0 + 150, x1 - 150), rng.uniform(y0 + 150, y1 - 150), 15.0, rng.uniform(0, 360), rng.uniform(0.8, 1.2))
            put(items, rng.choice(("Birch", "Cherry")), rng.uniform(x0 + 250, x1 - 250), rng.uniform(y0 + 250, y1 - 250), 15.0, rng.uniform(0, 360), rng.uniform(0.7, 0.95))
    for ln in yards.get("lanes", ()):
        x0, y0, x1, y1 = ln["rect"]
        if not near((x0 + x1) / 2, (y0 + y1) / 2, 13000.0):
            continue
        along = x1 - x0 > y1 - y0
        L = (x1 - x0) if along else (y1 - y0)
        for side in (0, 1):
            u = rng.uniform(60, 400)
            while u < L - 60:
                px, py, yw = ((x0 + u, y0 + 6, 0.0) if side == 0 else (x0 + u, y1 - 6, 180.0)) if along else ((x0 + 6, y0 + u, -90.0) if side == 0 else (x1 - 6, y0 + u, 90.0))
                put(items, rng.choice(("GrassFootA", "GrassFootB", "GrassFootC", "MossPad")), px, py, 15.0, yw, rng.uniform(0.8, 1.35))
                u += rng.uniform(180, 700)
    return items


# ------------------------------------------------------------------ the level
def decals(eas, spots, mat):
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith("LeafMush_"):
            eas.destroy_actor(a)
    for i, (x, y, z, yaw, size) in enumerate(spots):
        d = eas.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=yaw))
        d.set_actor_label("LeafMush_%03d" % i)
        d.set_folder_path("Plants/Mush")
        c = d.get_component_by_class(unreal.DecalComponent)
        c.set_editor_property("decal_size", unreal.Vector(6.0, size, size))
        c.set_decal_material(mat)
        c.set_editor_property("fade_screen_size", 0.02)
        c.set_editor_property("sort_order", 2)
    tr.log("%d mush decals" % len(spots))


DANDELION_HLSL = r"""
// the picture of a plane leaf, laid along a leaf of the rosette and tinted by its points; VC.a: how far from the midrib, 1 is 25 mm
float3 c = T * VC * VC;
float rib = 1.0 - smoothstep(0.4, 1.4, A * 25.0);
c = lerp(c, dot(c, float3(0.21, 0.72, 0.07)) * float3(1.75, 1.55, 1.0), rib * 0.7);
c *= lerp(0.80, 1.18, frac(Rnd * 6.7));
float w = saturate(Wet);
Rough = lerp(lerp(0.62, 0.80, ORM.g), 0.44, w * 0.8);
return c * lerp(1.0, 0.66, w);
"""


def dandelion_material():
    """The leaves of the rosette. It stands here and not with the others, so that their stamp stays as it is."""
    stamp = hashlib.md5((DANDELION_HLSL + tr.stamp_of(tr.MATERIAL_CODE)).encode("utf-8")).hexdigest()
    old = tr.stamped(("M_Plant_Dandelion",), stamp)
    if old:
        return old["M_Plant_Dandelion"]
    b = tr.Mat("M_Plant_Dandelion", two_sided=True)
    uv, vc = b.ex("TextureCoordinate"), b.ex("VertexColor")
    c = b.custom(DANDELION_HLSL, {"T": b.tex(tr.texture("T_Plant_PlaneLeaf_BC"), uv), "ORM": b.tex(tr.texture("T_Plant_PlaneLeaf_ORM"), uv), "VC": vc, "A": (vc, "A"),
                                  "Rnd": b.ex("PerInstanceRandom"), "Wet": b.mpc("Wetness")}, (("Rough", "float"),), desc="TD dandelion")
    # the leaves carry the normals they should be lit with; a back face must not turn them over
    keep = b.custom("return N * S;", {"N": b.tex(tr.texture("T_Plant_PlaneLeaf_N"), uv), "S": b.ex("TwoSidedSign")})
    b.out(base=c, rough=(c, "Rough"), normal=keep, spec=b.ex("Constant", r=0.25))
    m = b.done()
    tr.put_stamp({"M_Plant_Dandelion": m}, stamp)
    tr.log("materials: M_Plant_Dandelion")
    return m


def main():
    only = os.environ.get("TD_PLANTS_ONLY", "").lower()
    if only == "dandelion":
        os.environ.pop("TD_TREES_UNTIL", None)
        tr.load_meshes(("Dandelion",), {"M_Plant_Dandelion": dandelion_material()})
        tr.log("done (the dandelion only)")
        return
    os.environ.setdefault("TD_TREES_UNTIL", "20:16:15")
    trees = tr.load_meshes(tr.MESHES, tr.tree_materials()) if only == "everything" else {}
    made = None if only in ("place", "leaves", "weeds", "gardens") else plant_materials()          # "sward" brings its own meshes in
    if made is not None:
        made["M_Plant_Dandelion"] = dandelion_material()
    if only == "materials":
        tr.log("done (materials only)")
        return
    os.environ.pop("TD_TREES_UNTIL", None)                   # the clock only holds back the trees, never the small pieces
    meshes = tr.load_meshes(LEAF_MESHES + tuple("LeavesOn" + c for c in CARS) + WEED_MESHES + GARDEN_MESHES, made)
    meshes.update(tr.load_meshes(("Birch", "Cherry")))
    meshes.update({"RimKerb_" + c: tr.eal.load_asset("/Game/TheDrop/Environment/Rim/Meshes/SM_Rim_Kerb_" + c) for c in "ABC"})
    tr.log("%d meshes" % len([m for m in meshes.values() if m]))
    if only == "import":
        tr.log("done (no level)")
        return
    with open(os.path.join(tr.CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    p = os.path.join(tr.ROOT, "export", "yards", "TD_Yards_Layout.json")
    yards = json.load(open(p)) if os.path.exists(p) else {}
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(tr.LEVEL):
        raise RuntimeError("could not load " + tr.LEVEL)
    flat = {n: False for n in ("LeavesFew", "MossJointA", "MossJointB", "MossPad", "GrassKerb", "Dandelion", "SwardA", "SwardB", "SwardC", "SwardThin", "SwardLong")}      # no shadow worth its cost
    if only == "everything":
        tr.place(trees)
    if only in ("", "place", "everything", "leaves"):
        items, mush = leaf_items(layout, random.Random(SEED))
        tr.fill(eas, "TD_Leaves", lowered(items), meshes, cull={**CULL, **{"LeavesOn" + c: 5500.0 for c in CARS}}, shadow=flat)
        decals(eas, mush, tr.eal.load_asset(tr.MAT_DIR + "/M_Plant_MushDecal"))
    if only in ("", "place", "everything", "weeds"):
        tr.fill(eas, "TD_Weeds", lowered(weed_items(layout, yards, random.Random(SEED + 1))), meshes, cull=CULL, shadow=flat)
    if only in ("", "place", "everything", "gardens"):
        tr.fill(eas, "TD_Gardens", garden_items(yards, random.Random(SEED + 2)), meshes, cull=CULL, shadow=flat, collide=("Hedge",))
    if only in ("", "place", "everything", "sward"):
        tr.fill(eas, "TD_Sward", sward_layout(), meshes, cull=CULL, shadow=flat)
    tr.log("saved %s" % les.save_current_level())


if unreal and not os.environ.get("TD_PLANTS_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
