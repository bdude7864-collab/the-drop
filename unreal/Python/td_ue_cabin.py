"""THE DROP - mission 3.3 "Finding Lena": L_M3_Cabin, a river bank with a cabin on posts and the mouth of Carrick's drain, on a January morning.

  q.ue("unreal/Python/td_ue_cabin.py", tag="[TD cabin]", who="lead", level=True, env={"TD_CABIN": "level"}, timeout=900)

TD_CABIN: level (the default) begins with an empty level; stand: the mission's own things once more; light: only the morning. TD_LOOK="lux=9,fog=0.02" changes the morning.
Places are metres and at the same time the level's own: x along the river, y towards it (its bank at 0, the land at less), z up; the ground is at 1.30, the cabin's floor at 1.50
(unreal/Setup/SPEC_M33_FindingLena.md). Boxes stand for what has not been built yet.
"""
import json
import math
import os
import random
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_FLOOD_NO_RUN"] = "1"
os.environ["TD_CORDON_NO_RUN"] = "1"
import td_ue_floodpulse as F  # noqa: E402
import td_ue_cordon as K  # noqa: E402

S, C, E, V, R = F.S, F.C, F.E, F.V, F.R
eal, eas, les = F.eal, F.eas, F.les
TAG = "[TD cabin]"
LEVEL = "/Game/TheDrop/Maps/L_M3_Cabin"
F.ZERO = V(0.0, 0.0, 0.0)
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = F.L.U.TAG = F.L.TAG = K.TAG = TAG
E.MARK = K.E.MARK = "TD_M33"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = LEVEL
F.PLAY = S.PLAY = PLAY = "Cabin/Play"
F.THINGS = S.THINGS = THINGS = "Cabin/Things"
S.LIGHTS = "Cabin/Lights"
K.LIGHT = "Cabin/Morning"
P33 = "/Game/TheDrop/Props/Cabin33/SM_Cabin33_"
HOME, PLANT = "/Game/TheDrop/Props/Home/Meshes/SM_Home_", "/Game/TheDrop/Environment/Plants/Meshes/SM_Plant_"
CUBE, MISSING, at, put, spot, log = F.CUBE, F.MISSING, F.at, F.put, F.spot, F.log
GROUND, FLOOR, WATER = 1.30, 1.50, 0.35
EARTH, MUD, TAR, TIN, OAK, CONCRETE, WHITE, RED, CORK, SLATE, PAPER, WOOL = (92, 84, 62), (66, 58, 46), (34, 30, 28), (120, 124, 126), (96, 78, 58), (128, 126, 120), (206, 204, 196), (150, 34, 26), (186, 96, 40), \
    (44, 48, 52), (214, 208, 190), (120, 86, 62)
SOLE = 1.095                                    # of the channel at the first post
MIDDLE, FIRST, SECOND = 16.0, -17.5, -7.5
# a clear winter morning, the sun nine degrees up in the south-east, mist lying on the water
DAY = dict(sun_at=-52.0, sun_up=9.0, lux=9.0, kelvin=4700.0, wide=0.8, shafts=0.8, rayleigh=0.033, mie=0.004, sky=2.3, sky_colour=(226, 236, 255), sky_mist=0.5, fog=0.020, fog_falloff=0.22, fog_z=40.0,
           mist=0.30, glow=0.9, glow_size=10.0, opaque=0.75, reach=9000.0, ev_min=-1.0, ev_max=9.0, bias=0.0, wetness=0.15, puddles=0.0, gloom=0.0, night=0.0, blackout=0.0, rain=0.0)

LENA = "/Game/TheDrop/Characters/Lena/Kit/"
if eal.does_asset_exist(LENA + "SKM_Lena_Kit"):                      # she has clothes of her own; without them somebody of her size stands in
    E.OUTFIT["Lena"] = dict(kit=LENA + "SKM_Lena_Kit", idle=LENA + "AS_TD_Lena_Idle")


def piece(name, label, p, **kw):
    F.P26 = P33
    return put(name, label, p, **kw)


def other(path, label, p, yaw=0.0, collide=True, loose=False, scale=1.0):
    """Something that another place in the game has already."""
    if not eal.does_asset_exist(path):
        MISSING.add(path.rsplit("/", 1)[-1])
        return None
    return C.piece(path, label, at(*p), R(roll=0.0, pitch=0.0, yaw=yaw), THINGS, collide=collide, loose=loose, scale=scale)


def under(x, y, z):
    """How high whatever lies under this place is (metres), None if there is nothing for four metres."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(w, V(*at(x, y, z)), V(*at(x, y, z - 4.0)), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit is not None else None
    return (t[5].z - F.ZERO.z) / 100.0 if t and t[0] else None


def level():
    if eal.does_asset_exist(LEVEL):
        if not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        for a in eas.get_all_level_actors():
            if E.mine(a):
                eas.destroy_actor(a)
    elif not les.new_level(LEVEL):
        raise RuntimeError("could not make " + LEVEL)
    night = E.put(unreal.TDNightLevel, "TD_Night", (0.0, 0.0, 300.0), folder=PLAY)
    E.props(night, hole_centre=V(0.0, 900000.0, 0.0))
    rope = E.put(unreal.TDRopeTestHarness, "TD_Rope", (-6000.0, -6000.0, 400.0), folder=PLAY)
    rope.set_editor_property("show_readout", False)


def paint(rgb, rough=0.85):
    return S.paint("M_Low_Plain_%02x%02x%02x" % rgb, rgb, rough)


def land():
    """The bank, the river's bed, the other bank: boxes until there is a real one."""
    boxes = [((75.4, 48.0, 1.6), (-22.3, -24.0, GROUND - 0.8), EARTH), ((43.4, 48.0, 1.6), (38.3, -24.0, GROUND - 0.8), EARTH), ((1.2, 27.4, 1.6), (MIDDLE, -34.3, GROUND - 0.8), EARTH), ((1.2, 5.2, 1.2), (MIDDLE, -2.6, GROUND - 1.05), MUD),
             ((160.0, 40.0, 0.5), (0.0, 18.0, -1.6), MUD), ((160.0, 30.0, 3.0), (0.0, 49.0, 0.2), EARTH)]
    piece("Bank", "Bank", (0.0, 0.0, 0.0), stand_in=boxes)
    river = "/Game/TheDrop/Environment/Graybridge/Materials/M_GB_Water"
    a = C.piece("/Engine/BasicShapes/Plane", "River", at(0.0, 17.0, WATER), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(160.0, 36.0, 1.0), collide=False)
    if eal.does_asset_exist(river):
        a.static_mesh_component.set_material(0, unreal.load_asset(river))
    # a channel with walls of its own
    piece("Channel", "Channel", (0.0, 0.0, 0.0), stand_in=(((0.15, 17.0, 0.75), (MIDDLE - 0.525, -12.3, 1.05), CONCRETE), ((0.15, 17.0, 0.75), (MIDDLE + 0.525, -12.3, 1.05), CONCRETE), ((0.9, 17.0, 0.4), (MIDDLE, -12.3, SOLE - 0.2), CONCRETE)))
    piece("Wall", "Wall", (0.0, 0.0, 0.0), stand_in=(((5.0, 0.5, 2.4), (MIDDLE, -21.05, 1.9), CONCRETE), ((0.95, 0.06, 0.95), (MIDDLE, -20.78, 1.58), (12, 12, 12))))
    piece("Net", "Net", (MIDDLE, -5.1, SOLE), stand_in=(((0.9, 0.04, 0.5), (0.0, 0.0, 0.25), (70, 74, 60)),), collide=False)
    piece("Jetty", "Jetty", (0.0, 0.0, 0.0), stand_in=(((1.4, 7.5, 0.12), (5.0, 1.6, 0.86), OAK),))
    piece("Punt", "Punt", (6.6, 3.4, WATER), yaw=84.0, stand_in=(((5.0, 1.2, 0.35), (0.0, 0.0, 0.10), TAR),))


def cabin():
    """Six by four metres on posts, tarred boards, a tin roof; the door to the south, a porch over the water."""
    w = lambda x0, x1, y0, y1, z0, z1, c=TAR: ((x1 - x0, y1 - y0, z1 - z0), (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)), c)      # noqa: E731
    boxes = [w(-3.0, 3.0, -7.0, -1.6, FLOOR - 0.12, FLOOR, OAK), w(-3.0, 0.0, -7.1, -7.0, FLOOR, 4.0), w(0.9, 1.5, -7.1, -7.0, FLOOR, 4.0), w(2.5, 3.0, -7.1, -7.0, FLOOR, 4.0), w(1.5, 2.5, -7.1, -7.0, FLOOR, 2.4), w(1.5, 2.5, -7.1, -7.0, 3.2, 4.0),
             w(0.0, 0.9, -7.1, -7.0, 3.5, 4.0), w(-3.1, -3.0, -7.1, -3.0, FLOOR, 4.0), w(3.0, 3.1, -7.1, -3.0, FLOOR, 4.0), w(-3.0, -0.6, -3.0, -2.9, FLOOR, 4.0), w(0.6, 3.0, -3.0, -2.9, FLOOR, 4.0), w(-0.6, 0.6, -3.0, -2.9, FLOOR, 2.3),
             w(-3.4, 3.4, -7.5, -1.4, 4.0, 4.12, TIN), w(-0.5, 1.4, -7.9, -7.1, GROUND, FLOOR - 0.06, OAK)]
    piece("Cabin", "Cabin", (0.0, 0.0, 0.0), stand_in=boxes)
    door = piece("Door", "Door", (0.0, -7.05, FLOOR), loose=True, stand_in=(((0.88, 0.05, 1.98), (0.45, 0.0, 1.0), (52, 66, 60)),))
    own = eal.does_asset_exist(P33 + "Cabin")                         # it has its own bunk, table, stove and shelf
    if own:
        for part in ("Panes", "Room", "Inside"):                      # Lumen sees only a few sides of each mesh: the room is one of its own
            if eal.does_asset_exist(P33 + part):
                piece(part, part, (0.0, 0.0, 0.0), collide=False)
        for part in ("Woodpile", "ChoppingBlock"):
            if eal.does_asset_exist(P33 + part):
                piece(part, part, (0.0, 0.0, 0.0))
    else:
        other(HOME + "Bed_Single", "Bunk", (-2.45, -3.95, FLOOR), 90.0)
        other(HOME + "Table_A", "Table", (-0.9, -5.0, FLOOR), 0.0)
        other("/Game/TheDrop/Props/River27/SM_River27_Stove", "Stove", (2.35, -3.7, FLOOR), 180.0, scale=1.6)
    other(HOME + "Chair_A_Dark", "Chair_0", (-1.9, -6.3, FLOOR), 60.0)
    other(HOME + "Chair_A", "Chair_1", (0.6, -3.7, FLOOR), 200.0)
    piece("Map", "Map", (-0.9, -5.0, FLOOR + 0.765), stand_in=(((1.25, 0.8, 0.004), (0.0, 0.0, 0.0), PAPER),), collide=False)
    piece("Line", "Washing", (-6.5, -8.0, 0.0), stand_in=(((0.06, 0.06, 1.9), (-2.6, 0.0, GROUND + 0.95), OAK), ((0.06, 0.06, 1.9), (2.6, 0.0, GROUND + 0.95), OAK), ((5.2, 0.01, 0.01), (0.0, 0.0, 3.14), TIN)), collide=False)
    piece("Jumper", "Jumper", (-6.2, -7.95, 2.72), stand_in=(((0.52, 0.10, 0.66), (0.0, 0.0, 0.05), WOOL), ((1.3, 0.09, 0.14), (0.0, 0.0, 0.28), WOOL)), collide=False)
    # what comes in by the window over the water, and out of the stove's door
    lamp = S.lamp("Cabin_Window", at(-0.4, -3.3, 3.1), 240.0, 6200.0, 620.0, cls=unreal.SpotLight, rot=(0.0, -38.0, -100.0), outer=62.0, size=45.0)
    glow = S.lamp("Cabin_Stove", at(2.1, -4.2, 1.95), 60.0, 2600.0, 420.0, size=8.0)
    return door, lamp, glow


def things():
    mug = other(HOME + "Mug_A", "Mug", (-0.28, -7.55, FLOOR - 0.06), 30.0, collide=False) or piece("Mug", "Mug", (-0.28, -7.55, FLOOR - 0.06), stand_in=(((0.08, 0.08, 0.09), (0.0, 0.0, 0.05), WHITE),), collide=False)
    jars, label = None, None
    piece("Sill", "Sill", (-1.6, -7.2, 2.33), stand_in=(((2.3, 0.18, 0.04), (0.0, 0.0, 0.0), OAK),), collide=False)
    for i in range(11):
        x = -2.6 + 0.2 * i
        j = piece("Jar", "Jar_%02d" % (i + 9), (x, -7.2, 2.35), stand_in=(((0.075, 0.075, 0.12), (0.0, 0.0, 0.06), (120, 128, 118)),), collide=False, loose=True)
        paper = piece("JarLabel", "JarLabel_%02d" % (i + 9), (x, -7.243, 2.40), yaw=-90.0, stand_in=(((0.003, 0.055, 0.045), (0.0, 0.0, 0.0), PAPER),), collide=False, loose=True)
        paper.static_mesh_component.set_default_custom_primitive_data_float(0, float(i + 9))
        if i + 9 == 14:
            jars, label = j, paper
    sign = piece("Sign", "Sign", (-0.09, -7.115, 2.95), yaw=-90.0, stand_in=(((0.004, 0.05, 0.05), (0.0, 0.0, 0.0), (8, 7, 6)),), collide=False)
    helmet = piece("Helmet", "Helmet", (2.86, -6.25, 3.05), yaw=180.0, stand_in=(((0.18, 0.24, 0.16), (0.09, 0.0, 0.0), (190, 150, 24)),), collide=False, loose=True)
    plate = piece("Plate", "Plate", (MIDDLE - 1.2, -20.78, 2.2), yaw=90.0, stand_in=(((0.01, 0.62, 0.30), (0.0, 0.0, 0.0), (180, 184, 186)),), collide=False)
    q = (14.0, -18.6)
    turn = math.degrees(math.atan2(-0.7, -0.9))
    piece("SlatePost", "SlatePost", (q[0], q[1], GROUND), yaw=turn, stand_in=(((0.09, 0.09, 1.5), (-0.07, 0.0, 0.75), OAK),))
    slate = piece("Slate", "Slate", (q[0], q[1], 2.52), yaw=turn, stand_in=(((0.02, 0.46, 0.62), (0.0, 0.0, 0.0), SLATE),), collide=False)
    today = piece("SlateToday", "SlateToday", (q[0], q[1], 2.52), yaw=turn, collide=False, loose=True) if eal.does_asset_exist(P33 + "SlateToday") else None
    watch = piece("Watch", "Watch", (q[0] - 0.03, q[1] - 0.02, 2.05), yaw=turn, stand_in=(((0.02, 0.055, 0.065), (0.0, 0.0, 0.0), (170, 172, 174)),), collide=False, loose=True)
    b = (14.35, -19.0, GROUND)
    other(HOME + "Bucket_A", "Bucket", b, 20.0) or piece("Bucket", "Bucket", b, stand_in=(((0.28, 0.28, 0.28), (0.0, 0.0, 0.14), TIN),))
    cork = lambda label, p: piece("NetFloat", label, p, stand_in=(((0.09, 0.06, 0.06), (0.0, 0.0, 0.0), CORK),), collide=False, loose=True)      # noqa: E731
    bucket = [cork("InBucket_%d" % i, (b[0] + 0.05 * math.cos(2.1 * i), b[1] + 0.05 * math.sin(2.1 * i), GROUND + 0.24 + 0.02 * i)) for i in range(3)]
    net = [cork("InNet_%d" % i, (MIDDLE - 0.2 + 0.2 * i, -5.22, SOLE + 0.09)) for i in range(3)]
    drift = cork("Drifting", (MIDDLE, FIRST - 1.2, SOLE + 0.1))
    for y in (FIRST, SECOND):
        piece("Post", "Post_%d" % (-y), (MIDDLE - 0.82, y, GROUND - 0.1), stand_in=(((0.07, 0.07, 1.1), (0.0, 0.0, 0.55), WHITE), ((0.075, 0.075, 0.12), (0.0, 0.0, 0.92), RED)), collide=False)
    piece("Staff", "Staff", (MIDDLE + 0.445, -12.5, SOLE - 0.01), yaw=180.0, stand_in=(((0.01, 0.07, 0.42), (0.0, 0.0, 0.21), WHITE),) + tuple(((0.012, 0.035, 0.008), (0.001, 0.0, 0.02 * i), (20, 20, 22)) for i in range(1, 20)), collide=False)
    # the top of the water: nought deep at its origin, which is the first post, and it falls with the channel
    water = "/Game/TheDrop/Environment/Dalton/M_Dalton_Water"
    top = C.piece("/Engine/BasicShapes/Plane", "Water", at(MIDDLE, -12.35, SOLE), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.9, 17.0, 1.0), collide=False, loose=True)
    if eal.does_asset_exist(water):
        top.static_mesh_component.set_material(0, unreal.load_asset(water))
    # Moss's van (2.1), its nose to the river; the label lies on the bonnet, wherever that is on this car
    lx, ly, turn = -44.6, -33.4, 35.0
    van = other("/Game/TheDrop/City/Meshes/SM_City_CarMinivan", "Van", (lx - 1.72 * math.cos(math.radians(turn)), ly - 1.72 * math.sin(math.radians(turn)), GROUND + 0.02), turn)
    on_it = GROUND + 1.05
    if van is not None:
        for more in (0.0, 180.0):
            van.set_actor_rotation(R(roll=0.0, pitch=0.0, yaw=turn + more), False)
            high = under(lx, ly, GROUND + 3.0)
            if high is not None and GROUND + 0.5 < high < GROUND + 1.32:      # a bonnet; higher than that it is the back door
                on_it = high + 0.004
                break
        log("the label lies at %.2f, the van looks along %.0f" % (on_it, van.get_actor_rotation().yaw))
    van_label = other("/Game/TheDrop/Props/Pool28/SM_Pool28_Label", "VanLabel", (lx, ly, on_it), 35.0, collide=False, loose=True) or piece("VanLabel", "VanLabel", (lx, ly, on_it), stand_in=(((0.05, 0.07, 0.002), (0.0, 0.0, 0.0), PAPER),), collide=False, loose=True)
    return dict(mug=mug, jars=jars, label=label, sign=sign, helmet=helmet, plate=plate, slate=slate, today=today, watch=watch, bucket=bucket, net=net, drift=drift, water=top, van_label=van_label)


def grown():
    """Reeds, tussocks and short grass where export/cabin33/plan33.json has them (blender/cabin33/td_cabin33_land.py laid it out on the same land)."""
    with open(os.path.join(HERE, "..", "..", "export", "cabin33", "plan33.json"), encoding="utf-8") as f:
        where = json.load(f)
    act = E.put(unreal.TDInstancedSet, "Grown", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), THINGS)
    act.set_actor_location(V(0.0, 0.0, 0.0), False, False)
    batches, n = [], 0
    for name in sorted(where):
        mesh = unreal.load_asset(P33 + name) if eal.does_asset_exist(P33 + name) else None
        if mesh is None:
            MISSING.add(name)
            continue
        b = unreal.TDInstanceBatch()
        for k, v in (("mesh", mesh), ("collision", False), ("cull_distance", 3200.0 if name.startswith("Sward") else 0.0), ("cast_shadow", not name.startswith("Sward")), ("lumen_scene", False)):
            b.set_editor_property(k, v)
        b.set_editor_property("transforms", [unreal.Transform(V(*at(x, y, z)), R(roll=0.0, pitch=0.0, yaw=a), V(s, s, s)) for x, y, z, a, s in where[name]])
        batches.append(b)
        n += len(where[name])
    act.set_editor_property("batches", batches)
    act.rebuild()
    for c in act.get_components_by_class(unreal.InstancedStaticMeshComponent):
        c.set_editor_property("visible_in_ray_tracing", False)
    log("%d reeds and tufts" % n)


def green():
    """What grows there already in Low Bank; with reeds of its own only the trees, and brambles at the edge."""
    rng = random.Random(33)
    own = eal.does_asset_exist(P33 + "Reed_A")
    if own:
        grown()
    near = lambda x, y: abs(y - (-8.2 - 0.62 * (-3.0 - x))) < 1.4 or (12.0 < x < 18.0 and -21.5 < y < -3.0) or (-3.8 < x < 3.8 and -9.6 < y < -1.0) or (x < -40.0 and y < -27.0)      # noqa: E731
    n = 0
    for i in range(420):
        x, y = rng.uniform(-50.0, 34.0), rng.uniform(-40.0, -0.4)
        if near(x, y) or own and (i % 12 or y > -24.0):
            continue
        name = "Bramble" if own else rng.choice(("RoughA", "RoughB", "SwardLong", "SwardLong", "Bramble") if rng.random() < 0.9 else ("BuddleiaA",))
        n += other(PLANT + name, "Green_%d" % i, (x, y, GROUND), rng.uniform(0.0, 360.0), collide=False, scale=rng.uniform(0.8, 1.35)) is not None
    for i in range(26):
        x, y = (rng.uniform(-60.0, 60.0), rng.uniform(37.0, 46.0)) if i < 18 else (rng.uniform(-46.0, 32.0), rng.uniform(-44.0, -30.0))
        n += other(PLANT + "Birch", "Birch_%d" % i, (x, y, 1.6 if i < 18 else GROUND), rng.uniform(0.0, 360.0), collide=False, scale=rng.uniform(0.8, 1.3)) is not None
    log("%d plants" % n)


def steam():
    """Warm water in cold air: three low volumes of fog on the channel, and one before the pipe."""
    out = []
    for i, (y, wide, high) in enumerate(((-20.0, 0.34, 0.22), (-15.0, 0.42, 0.15), (-9.0, 0.42, 0.12))):
        a = E.put(unreal.LocalFogVolume, "Steam_%d" % i, at(MIDDLE, y, SOLE + 0.2), (0.0, 0.0, 0.0), THINGS)
        a.set_actor_scale3d(V(wide, wide * 1.4, high))
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        K.setp(c, radial_fog_extinction=0.35, height_fog_extinction=0.9, height_fog_falloff=900.0, height_fog_offset=0.0, fog_phase_g=0.45, fog_albedo=unreal.LinearColor(0.95, 0.97, 1.0, 1.0))
        out.append(a)
    # and what comes out of the stovepipe goes straight up first: there is no wind
    for i, (x, y, z, wide, high, thick) in enumerate(((2.35, -3.50, 6.15, 0.22, 0.75, 0.85), (2.48, -3.42, 7.35, 0.42, 1.10, 0.42), (2.80, -3.20, 9.00, 0.85, 1.35, 0.16))):
        a = E.put(unreal.LocalFogVolume, "Smoke_%d" % i, at(x, y, z), (0.0, 0.0, 0.0), THINGS)
        a.set_actor_scale3d(V(wide, wide, high))
        K.setp(a.get_component_by_class(unreal.LocalFogVolumeComponent), radial_fog_extinction=thick, height_fog_extinction=0.0, fog_phase_g=0.35, fog_albedo=unreal.LinearColor(0.80, 0.84, 0.90, 1.0))
    return out


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith("Cabin/") and a.get_actor_label() not in ("TD_Night", "TD_Rope"):
            eas.destroy_actor(a)
    land()
    door, _lamp, _glow = cabin()
    t = things()
    green()
    fogs = steam()
    who = "Lena" if eal.does_asset_exist(LENA + "SKM_Lena_Kit") else "Joyce"      # somebody of her size until she is there herself
    lena = S.person("Lena", who, at(8.6, -16.8, GROUND), 0.0, "Dr Lena Ward")
    moss = S.person("Moss", "Moss", at(-44.9, -31.7, GROUND), -70.0, "Moss")
    for p in (lena, moss):
        if p is not None:
            p.set_folder_path("Cabin/People")
    m = E.put(unreal.TDMissionLena, "Mission_33", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    over = lambda y, up=0.22: (MIDDLE, y, SOLE + up)      # noqa: E731
    E.props(m, moss=moss, lena=lena, door=door, water=t["water"], drifting=t["drift"], bucket_floats=t["bucket"], net_floats=t["net"], watch=t["watch"], label=t["label"], van_label=t["van_label"], helmet=t["helmet"], steam=fogs,
            knock_spot=spot("Knock", "the door", "Knock on", (0.45, -7.10, 2.75), 0.4, (40.0, 14.0, 40.0)), door_spot=spot("Door", "the door", "Push", (0.70, -7.10, 2.55), 0.5, (24.0, 14.0, 34.0)),
            jar_spot=spot("Jar", "back on its jar", "The label", (-1.6, -7.24, 2.42), 0.7, (10.0, 8.0, 10.0)), watch_spot=spot("Watch", "the watch and the floats", "Take", (13.96, -18.66, 2.0), 0.6, (20.0, 20.0, 34.0)),
            throw_spot=spot("Throw", "a float in", "Throw", over(FIRST - 1.2), 0.2, (44.0, 40.0, 16.0)), first_spot=spot("First", "the watch", "Start", over(FIRST), 0.0, (46.0, 34.0, 18.0)),
            second_spot=spot("Second", "the watch", "Stop", over(SECOND), 0.0, (46.0, 34.0, 18.0)), staff_spot=spot("Staff", "the staff", "Read", (MIDDLE + 0.40, -12.5, SOLE + 0.24), 0.8, (10.0, 16.0, 26.0)),
            write_spot=spot("Write", "today's line", "Write", (13.97, -18.63, 2.52), 1.8, (18.0, 26.0, 32.0)), net_spot=spot("Net", "the floats out of the net", "Take", (MIDDLE, -5.2, SOLE + 0.16), 0.5, (46.0, 16.0, 20.0)),
            bucket_spot=spot("Bucket", "back in the bucket", "The floats", (14.35, -19.0, GROUND + 0.24), 0.5, (20.0, 20.0, 20.0)),
            slate_today=t["today"], looks_of=[t["mug"], t["jars"], t["sign"], t["helmet"], t["plate"], t["slate"]], van_at=V(-43.4, -32.4, GROUND), cabin_at=V(0.45, -8.4, GROUND), first_post=V(MIDDLE, FIRST, SOLE), wall_at=V(MIDDLE, -20.6, GROUND),
            her_places=[V(8.6, -16.8, GROUND), V(10.8, -25.6, GROUND), V(9.2, -10.4, GROUND)], her_post=V(14.3, SECOND, GROUND))
    S.start("Start_33", at(-43.4, -32.4, GROUND + 1.0), -160.0, PLAY)
    log("mission placed: Moss %s, Lena %s (%s); stand-ins for: %s" % (moss is not None, lena is not None, who, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        what = os.environ.get("TD_CABIN", "level").split(",")
        if "level" in what:
            level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        if "level" in what or "stand" in what:
            stand()
        v = dict(DAY)
        for part in filter(None, os.environ.get("TD_LOOK", "").split(",")):
            k, x = part.split("=")
            v[k.strip()] = float(x)
        K.morning(v)
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_CABIN_NO_RUN") != "1":
    main()
