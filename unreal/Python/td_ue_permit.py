"""THE DROP - mission 2.1's level, L_M2_Permit: a half-collapsed car park beside the hole, six in the evening, rain. The Rim Base.

    q.ue("unreal/Python/td_ue_permit.py", tag="[TD permit]", who="lead", level=True)      TD_PERMIT_LEVEL=level | stand | light

    level (the default) makes everything; stand: only the base's own things, the people and the mission; light: only the evening's light. TD_LOOK="fog=0.1,lux=5" changes DUSK.

The car park itself is td_ue_garage.py's (place), its lost corner over the west side of the hole, its ramp at the estate's own parking places. Whatever of the estate has
its middle on that plot is taken out in the game by ATDNightLevel (clear_boxes). The light is 1.8's morning (td_ue_cordon.morning) turned into an evening.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
LOOK_ENV = os.environ.pop("TD_LOOK", "")
os.environ["TD_CORDON_NO_RUN"] = os.environ["TD_BUS41_NO_RUN"] = "1"
import td_ue_cordon as K  # noqa: E402
import td_ue_garage as GA  # noqa: E402
import td_ue_permit_props as PP  # noqa: E402

E = K.E
TAG = "[TD permit]"
E.TAG = K.TAG = GA.TAG = PP.TAG = TAG
E.MARK = "TD_M21"
E.LEVEL = K.B.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M2_Permit"
K.LIGHT = "Permit/Light"
V, eal, eas, les = unreal.Vector, K.eal, K.eas, K.les
PLAY, THINGS, PEOPLE, BUILDING = "Permit/Play", "Permit/Things", "Permit/People", "Permit/Garage"
PROPS, HOME, SHOP, RESCUE, CAMP = "/Game/TheDrop/Props/Permit/", "/Game/TheDrop/Props/Home/Meshes/", "/Game/TheDrop/Environment/Shop/Meshes/", "/Game/TheDrop/Props/Rescue/", "/Game/TheDrop/Props/Camp/"

# Where the middle of deck C's torn edge is: over the rim of the hole, one storey above the street. X looks out over the hole.
AT, YAW = (5560.0, -3900.0, 296.0), 0.0
PLAYER = ((-330.0, -3560.0), -8.0)
WIND = 205.0                          # deg: where it comes from

DUSK = dict(K.LOOK, sun_at=196.0, sun_up=5.0, lux=0.16, kelvin=4300.0, wide=9.0, shafts=0.7, sky=0.62, sky_colour=(196, 214, 255), sky_mist=0.7, fog=0.075, mist=0.030, glow=0.05, glow_size=5.0,
            bias=-0.35, ev_min=-3.2, ev_max=4.0, shadow=0.70, highlight=0.62, toe=0.55, slope=0.88, rain=0.85, wetness=0.95, puddles=0.85, gloom=1.0, night=0.75, blackout=1.0)
for _part in filter(None, LOOK_ENV.split(",")):
    _k, _v = _part.split("=")
    DUSK[_k.strip()] = float(_v)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def w(x, y, z=0.0):
    """Metres in the car park's own frame, as a place in the level."""
    a = math.radians(YAW)
    return (AT[0] + 100.0 * (x * math.cos(a) - y * math.sin(a)), AT[1] + 100.0 * (x * math.sin(a) + y * math.cos(a)), AT[2] + 100.0 * z)


MISSING = set()


def thing(path, label, x, y, z=0.0, turn=0.0, roll=0.0, pitch=0.0, folder=None, collide=True, movable=False, scale=1.0, tags=()):
    path = path if path.startswith("/") else PROPS + path
    m = E.asset(path)
    if m is None:
        MISSING.add(path.rsplit("/", 1)[-1])
        return None
    a = E.put(unreal.StaticMeshActor, label, w(x, y, z), (roll, pitch, YAW + turn), folder or THINGS, tags)      # asked for now: another level's script gives THINGS a name of its own
    c = a.static_mesh_component
    if movable:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(m)
    if scale != 1.0:
        a.set_actor_scale3d(V(scale, scale, scale))
    if not collide:
        c.set_collision_profile_name("NoCollision")
    return a


def spot(label, x, y, z, verb, what, hold, half, on=False, **kw):
    a = E.put(unreal.TDMissionSpot, "Permit_" + label, w(x, y, z), (0.0, 0.0, YAW), PLAY)
    E.props(a, spot_id=label, verb=verb, spot_name=what, hold_seconds=hold, box_half=V(*half), enabled=False, holds_on=on, **kw)
    return a


def lamp(label, x, y, z, lumen, kelvin, reach, folder=None, to=None, shadows=True, size=3.0):
    a = E.put(unreal.PointLight, label, w(x, y, z), folder=folder or THINGS)
    c = a.point_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    K.setp(c, intensity_units=unreal.LightUnits.LUMENS, intensity=lumen, use_temperature=True, temperature=kelvin, attenuation_radius=reach, source_radius=size, soft_source_radius=size * 2.0, cast_shadows=shadows,
           volumetric_scattering_intensity=0.7)
    if to is not None:
        a.attach_to_actor(to, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return a


def person(label, who, x, y, turn, z=0.0, name="", **kw):
    """Somebody with a face and clothes of their own, or nobody."""
    human = unreal.load_object(None, "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s.BP_%s_C" % (who, who, who)) if eal.does_asset_exist("/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (who, who)) else None
    kit = "/Game/TheDrop/Characters/%s/Kit/" % who
    own = E.OUTFIT.get(who, {})
    dress = E.asset(own.get("kit", kit + "SKM_%s_Kit" % who))
    if human is None or dress is None:
        MISSING.add(who)
        return None
    at = w(x, y, z)
    a = E.put(unreal.TDPerson, label, (at[0], at[1], at[2] + 90.0), (0.0, 0.0, YAW + turn), PEOPLE)
    helmet = E.asset(own["helmet"]) if "helmet" in own else None
    E.props(a, human=human, kit=dress, idle=E.asset(own.get("idle", kit + "AS_TD_%s_Idle" % who)), helmet=helmet, hidden_under_helmet=[unreal.Name(n) for n in own.get("hide", [])], person_name=name or who, talk_first="None", **kw)
    a.set_actor_location(V(at[0], at[1], at[2] + 90.0), False, False)
    return a


def lantern(label, x, y, z, lumen, kelvin=3100.0):
    """A camping light: nearer to a lamp in a room than to a fire. Its own wire handle throws no shadow over half the building."""
    m = thing(CAMP + "SM_TD_Camp_Lantern", "Lantern_" + label, x, y, z, 40.0, collide=False)
    h = m.static_mesh_component.static_mesh.get_bounding_box().max.z / 100.0 if m is not None else 0.25
    if m is not None:
        m.static_mesh_component.set_editor_property("cast_shadow", False)
        # its own light, a finger's breadth away, would make the frame glow like iron in a forge
        m.static_mesh_component.set_editor_property("lighting_channels", unreal.LightingChannels(channel0=False, channel1=True, channel2=False))
    lamp("Lantern_%s_Light" % label, x, y, z + 0.55 * h, lumen, kelvin, 800.0, size=5.0)


# ------------------------------------------------------------------ the base
ROPES = (("20", "the 20 m", 4.0), ("40", "the 40 m", 4.4), ("60", "the 60 m", 2.9), ("100", "the 100 m", 4.8), ("Own", "your own", 4.4))


def base(d):
    out = {}
    # the table: he stands with his back to the ramp and looks over the plan at the hole
    tx, ty = -5.6, 0.0
    out["table_mesh"] = thing("SM_Permit_Table", "Table", tx, ty, 0.0, 90.0)
    t = E.put(unreal.TDPlanTable, "Permit_Table", w(tx, ty, 0.84), (0.0, 0.0, YAW + 90.0), PLAY)
    E.props(t, box_half=V(70.0, 40.0, 16.0), enabled=False)
    out["table"] = t
    out["bulbs"] = thing("SM_Permit_Bulbs", "Bulbs", tx + 0.25, ty, 2.235, 0.0, collide=False)
    if out["bulbs"] is not None:
        for i, (y, z) in enumerate(((-1.314, -0.35), (0.0, -0.46), (1.314, -0.35))):
            lamp("Bulbs_Light_%d" % (i + 1), tx + 0.25, ty + y, 2.235 + z, 300.0, 2950.0, 900.0, to=out["bulbs"], size=2.6)
    # ropes: in coils on a sheet, and the same ones on their pegs
    pegs = d["ropes"] if len(d["ropes"]) >= len(ROPES) else [w(-9.93, -7.10 + 0.50 * i, 1.72) + (YAW + 180.0,) for i in range(len(ROPES))]
    thing(RESCUE + "SM_Rescue_KitSheet", "Ropes_Sheet", -8.75, -5.70, 0.004, 90.0, collide=False)
    out["ropes"], out["coils"], out["on_pegs"] = [], [], []
    for i, (name, what, hold) in enumerate(ROPES):
        x, y = (-9.15 if i % 2 else -8.40), -6.85 + 0.58 * i
        out["coils"].append(thing("SM_Permit_Coil_" + name, "Coil_" + name, x, y, 0.012, 47.0 * i, collide=False, movable=True))
        out["ropes"].append(spot("Rope_" + name, x, y, 0.16, "Run", what + " through your hands", hold, (34.0, 34.0, 18.0)))
        p = pegs[i]
        a = E.put(unreal.StaticMeshActor, "Peg_" + name, (p[0], p[1], p[2]), (0.0, 0.0, p[3] + 180.0), THINGS)
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        a.static_mesh_component.set_static_mesh(E.asset(PROPS + "SM_Permit_Peg_" + name))
        a.static_mesh_component.set_collision_profile_name("NoCollision")
        out["on_pegs"].append(a)
    out["cut"] = spot("Cut", -8.40, -6.85 + 0.58 * 2, 0.16, "Cut", "the bad place out", 1.9, (34.0, 34.0, 18.0))
    # four plugs in the board on the back of the rope wall
    out["plugs"] = [spot("Plug_%d" % (i + 1), -10.46, -6.2 + 0.135 * (i - 1.5), 1.40, "Plug in", "the lights, %s" % n, 0.8, (9.0, 6.2, 14.0)) for i, n in enumerate(("by the ramp", "in the middle", "by the wall", "over the table"))]
    reel = thing(RESCUE + "SM_Rescue_CableReel", "Plugs_Reel", -10.80, -7.35, 0.0, 30.0)
    lantern("Plugs", -10.80, -7.35, reel.static_mesh_component.static_mesh.get_bounding_box().max.z / 100.0 if reel is not None else 0.0, 75.0)      # so that he finds the board
    # the mast, first on the floor beside the parapet, then on top of it
    mx, my, mz = d["mast"][0], d["mast"][1], d["mast"][2]
    lx, ly = (mx - AT[0]) / 100.0, (my - AT[1]) / 100.0
    side = 1.0 if ly > 0 else -1.0
    out["mast_lies"] = thing("SM_Permit_Mast", "Mast_Lies", lx - 0.9, ly - side * 0.75, 0.13, 0.0, 0.0, 90.0, collide=False, movable=True)
    out["mast_stands"] = E.put(unreal.StaticMeshActor, "Mast_Stands", (mx, my, mz), (0.0, 0.0, WIND), THINGS)
    c = out["mast_stands"].static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(E.asset(PROPS + "SM_Permit_Mast"))
    c.set_collision_profile_name("NoCollision")
    z = (mz - AT[2]) / 100.0
    out["take_mast"] = spot("TakeMast", lx - 1.6, ly - side * 0.75, 0.20, "Pick up", "the weather mast", 0.8, (80.0, 26.0, 22.0))
    out["set_mast"] = spot("SetMast", lx, ly, z + 0.05, "Clamp", "the mast to the wall", 1.9, (30.0, 26.0, 26.0))
    out["turn_mast"] = spot("TurnMast", lx, ly, z + 0.35, "Turn", "it into the wind", 1.0, (26.0, 26.0, 46.0), on=True)
    # lost property: two crates for a shelf, and a lamp over it
    sx, sy = -8.3, 7.35
    for i in range(3):
        thing(SHOP + "SM_Shop_Crate", "Shelf_Crate_%d" % (i + 1), sx + (0.0 if i else -0.62), sy, 0.33 * max(0, i - 1) if i else 0.0, 3.0 * i - 2.0)
    top = 0.66
    out["box"] = [a for a in (thing(HOME + "SM_Home_Box_Open", "Lost_Box", sx, sy, top, 82.0, movable=True, collide=False),
                              thing(HOME + "SM_Home_Boots_Child", "Lost_Boots", sx - 0.62, sy - 0.02, 0.33, 24.0, movable=True, collide=False),
                              thing("/Game/TheDrop/Environment/Cut/Meshes/SM_Cut_Paper", "Lost_List", sx - 0.02, sy + 0.60, 1.28, 180.0, 0.0, 90.0, movable=True, collide=False)) if a is not None]
    out["shelf_lamp"] = thing(HOME + "SM_Home_TableLamp_A", "Shelf_Lamp", sx + 0.62, sy + 0.1, 0.0, 0.0)
    thing(SHOP + "SM_Shop_Crate", "Shelf_Crate_4", sx + 0.62, sy + 0.05, 0.0, 91.0)
    if out["shelf_lamp"] is not None:
        out["shelf_lamp"].set_actor_location(V(*w(sx + 0.62, sy + 0.1, 0.33)), False, False)
        b = out["shelf_lamp"].static_mesh_component.static_mesh.get_bounding_box()
        lamp("Shelf_Light", sx + 0.62, sy + 0.1, 0.33 + b.max.z / 100.0 * 0.78, 210.0, 2850.0, 420.0, to=out["shelf_lamp"], size=3.5)
    out["put_box"] = spot("Box", sx, sy - 0.05, top + 0.16, "Put down", "the box of lost property", 0.9, (40.0, 34.0, 34.0))
    # the wall: the tag on a nail, and three prints
    ex, ey, _, eyaw = d["evidence"]
    px, py = (ex - AT[0]) / 100.0, (ey - AT[1]) / 100.0
    face = eyaw + 180.0 - YAW
    out["proof"] = [a for a in (thing("SM_Permit_Proof", "Proof_Prints", px, py, 1.52, face, collide=False, movable=True),
                                thing("/Game/TheDrop/Props/Cordon/SM_Cordon_Bolt_Tag", "Proof_Tag", px, py - 0.36, 1.60, face, collide=False, movable=True)) if a is not None]
    # tea: a stove on a crate, the kettle on it, two chairs and a crate to sit on
    kx, ky = -7.35, 2.75
    thing(SHOP + "SM_Shop_Crate", "Tea_Crate", kx, ky, 0.0, 12.0)
    move = dict(collide=False, movable=True)      # Moss brings all of it up
    stove = thing(CAMP + "SM_TD_Camp_Stove", "Tea_Stove", kx, ky, 0.33, 30.0, **move)
    top = 0.33 + (stove.static_mesh_component.static_mesh.get_bounding_box().max.z / 100.0 if stove is not None else 0.0)
    out["kettle"] = thing(HOME + "SM_Home_Kettle_A", "Tea_Kettle", kx, ky, top, 200.0, **move)
    out["with_moss"] = [a for a in (stove, out["kettle"], thing(SHOP + "SM_Shop_Good_Digestive", "Tea_Biscuits", kx + 0.40, ky + 0.22, 0.0, 40.0, **move),
                                    thing(SHOP + "SM_Shop_Good_Milk", "Tea_Milk", kx + 0.33, ky - 0.24, 0.0, 10.0, **move), thing(SHOP + "SM_Shop_Good_Tea", "Tea_Tea", kx - 0.36, ky + 0.26, 0.0, 70.0, **move),
                                    thing("/Game/TheDrop/Environment/Cut/Meshes/SM_Cut_Mug", "Tea_Mug", kx + 0.17, ky - 0.13, 0.33, 120.0, **move)) if a is not None]
    k = out["kettle"].static_mesh_component.static_mesh.get_bounding_box().max.z / 100.0 if out["kettle"] is not None else 0.2
    steam = thing("/Game/TheDrop/Environment/Cut/Meshes/SM_Cut_Steam", "Tea_Steam", kx, ky, top + 0.86 * k, 123.0, collide=False, movable=True, scale=2.4)      # its front to the seat
    if steam is not None and E.asset(PROPS + "Materials/MI_Permit_Steam") is not None:
        steam.static_mesh_component.set_material(0, E.asset(PROPS + "Materials/MI_Permit_Steam"))
        steam.static_mesh_component.set_cast_shadow(False)
    out["steam"] = [steam] if steam is not None else []
    thing(HOME + "SM_Home_Chair_B", "Chair_1", -8.35, 2.05, 0.0, -35.0)
    thing(HOME + "SM_Home_Chair_B_Red", "Chair_2", -7.65, 3.85, 0.0, -80.0)
    thing(SHOP + "SM_Shop_Flask", "Chair_Flask", -7.95, 1.55, 0.0, 20.0, collide=False)
    out["seat"] = spot("Seat", -8.35, 2.05, 0.55, "Sit down", "", 0.4, (30.0, 30.0, 40.0))
    out["seat_eye"], out["seat_look"] = V(*w(-8.42, 2.05, 1.18)), V(*w(0.0, -0.9, 1.05))
    # what else they brought
    thing("/Game/TheDrop/Props/Radio/SM_TD_Radio_Base", "Radio", -5.6, -3.6, 0.33, 200.0, collide=False)
    thing(SHOP + "SM_Shop_Crate", "Radio_Crate", -5.6, -3.6, 0.0, 6.0)
    for i, (n, x, y, a) in enumerate((("Rescue_RopeBag_Red", -7.35, -6.85, 20.0), ("Rescue_RopeBag_Blue", -7.0, -6.35, 100.0), ("Rescue_TraumaBag", -6.3, -6.95, -12.0))):
        thing(RESCUE + "SM_" + n, "Kit_%d" % (i + 1), x, y, 0.0, a)
    thing(CAMP + "SM_TD_Camp_KitBag", "Kit_Bag", -5.7, -6.7, 0.0, 65.0)
    out["clip"] = spot("ClipIn", (d["clip_in"][0] - AT[0]) / 100.0, (d["clip_in"][1] - AT[1]) / 100.0, 1.0, "Clip in", "at the torn edge", 1.2, (40.0, 60.0, 60.0))
    return out


def stage(d, b):
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    x, y = PLAYER[0]
    E.put(unreal.PlayerStart, "PlayerStart_Permit", (x, y, E.GROUND.z(x, y) + 108.0), (0.0, 0.0, PLAYER[1]), PLAY)
    day = E.put(unreal.TDNightLevel, "TD_Evening", (4600.0, -3000.0, 900.0), folder=PLAY)
    plot = unreal.Box(V(*w(-53.0, -9.6, -4.2)), V(*w(-3.2, 9.6, 13.0)))
    E.props(day, hide_meshes=[unreal.Name(n) for n in E.NOT_YET], clear_boxes=[plot], **{k: DUSK[k] for k in K.WEATHER})
    own = E.asset("/Game/TheDrop/Weather/T_TD_RainMap_Permit")      # the city's rain map does not know this roof (td_ue_height_bake.py)
    if own is not None:
        E.props(day, rain_map=own)
    else:
        MISSING.add("its rain map")
    rope = E.put(unreal.TDRopeTestHarness, "TD_Rope", w(-4.0, 6.0, 1.0), folder=PLAY)
    rope.set_editor_property("show_readout", False)
    local = lambda p: ((p[0] - AT[0]) / 100.0, (p[1] - AT[1]) / 100.0, (p[2] - AT[2]) / 100.0)      # noqa: E731
    foot, head, under = local(d["ramp_foot"]), local(d["ramp_top"]), local(d["priya"])
    priya = person("Priya", "Priya", under[0], under[1], d["priya"][3] - YAW, under[2], "Dr Priya Shah") or person("Priya", "Ana", under[0], under[1], d["priya"][3] - YAW, under[2], "Dr Priya Shah")
    moss = person("Moss", "Moss", -6.35, 2.05, -62.0, name="Moss")
    van = d["van"]
    vx, vy, vz = local(van)
    thing(E.CM + "SM_City_CarMinivan", "Van", vx, vy, vz, van[3] - YAW)
    # the lamps the mission works: the strips with the lights that hang under them, the bulbs over the table, the lamp on the shelf
    lamps, bays, bad = [], [], -1
    lit = {a.get_actor_label().rsplit("_", 1)[-1]: a for g in d["lamps"] for a in g}
    for i, g in enumerate(d["lights"]):
        for a in g:
            key = a.get_actor_label().rsplit("_", 1)[-1]
            if key in lit:
                lit[key].attach_to_actor(a, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
            else:
                bad = len(lamps)
            lamps.append(a)
            bays.append(i)
    for a, i in ((b["bulbs"], 4), (b["shelf_lamp"], 5)):
        if a is not None:
            lamps.append(a)
            bays.append(i)
    go = lambda q: V(*w(*q))      # noqa: E731
    # she waits by a lantern on three milk crates, dry under the ramp's end: it stands in front of her and to one side, so that one sees who it is
    lx, ly = under[0] - 0.80, under[1] - 0.95
    for i in range(3):
        thing(SHOP + "SM_Shop_Crate", "Priya_Crate_%d" % (i + 1), lx, ly, under[2] + 0.33 * i, 90.0 + (4.0, -3.0, 7.0)[i])
    lantern("Priya", lx, ly, under[2] + 0.99, 150.0)
    out_of, beside = foot[0] - 1.3, 3.5
    ways = [[(under[0], beside, foot[2]), (out_of, beside, foot[2]), (out_of, 0.0, foot[2]), (0.5 * (foot[0] + head[0]), 0.0, 0.5 * foot[2]), head, (-19.0, 0.0, 0.0), (-13.5, 0.0, 0.0)],
            [(-8.5, -2.4, 0.0), (-2.0, -2.4, 0.0)],
            [(-8.4, -3.6, 0.0), (-11.5, -3.9, 0.0), (-11.45, -6.2, 0.0)],
            [(-3.6, -2.4, 0.0), (-7.7, -3.2, 0.0)],
            [(-7.2, -4.5, 0.0), (-4.3, -5.3, 0.0)],
            [(-3.4, -5.0, 0.0), (-3.6, -2.4, 0.0), (-8.6, -2.6, 0.0), (-9.35, 0.0, 0.0), (-9.35, 4.6, 0.0), (-8.5, 6.2, 0.0)],
            [(-9.35, 4.6, 0.0), (-9.35, 0.2, 0.0), (-7.4, 0.0, 0.0)],
            [(-7.6, 0.3, 0.0)],
            [(-7.6, 0.3, 0.0), (-8.0, -2.4, 0.0), (-2.3, -2.4, 0.0)],
            [(-57.0, 6.0, foot[2]), (-47.0, 5.2, foot[2]), (-36.0, 3.3, foot[2])]]
    m = E.put(unreal.TDMissionPermit, "Permit_Mission", w(-6.0, 0.0, 2.0), folder=PLAY)
    E.props(m, priya=priya, priya_way=[go(q) for q in ways[0][:3] + [head, (-19.0, 0.0, 0.0), (-7.0, -1.75, 0.0)]], priya_out=[go((-4.2, -1.9, 0.0)), go((-3.0, 0.5, 0.0))], moss=moss, with_moss=b["with_moss"], lamps=lamps, lamp_bay=bays, bad_lamp=bad,
            plugs=b["plugs"], ropes=b["ropes"], coils=b["coils"], on_pegs=b["on_pegs"], bad_rope=2, cut_rope=b["cut"], take_mast=b["take_mast"], set_mast=b["set_mast"], turn_mast=b["turn_mast"], mast_lies=b["mast_lies"],
            mast_stands=b["mast_stands"], wind_yaw=WIND, put_box=b["put_box"], box=b["box"], table=b["table"], proof=b["proof"], seat=b["seat"], seat_eye=b["seat_eye"], seat_look=b["seat_look"], kettle=b["kettle"], steam=b["steam"], clip_in=b["clip"],
            edge_at=V(*w(-0.7, 0.0, 0.0)), edge_out=V(math.cos(math.radians(YAW)), math.sin(math.radians(YAW)), 0.0),
            drips=[V(*w(*q)) for q in ((-14.0, 4.0), (-20.5, -3.2), (-26.0, 5.1), (-6.8, -6.0), (-12.2, 6.8), (-2.6, 3.9))],
            way=[p for n, k in enumerate(ways) for p in ([V(0.0, 0.0, 0.0)] if n else []) + [go(q) for q in k]])
    log("Priya %s, Moss %s, %d lamps in bays %s, the bad one %d; box %d, wall %d; %s" % (priya is not None, moss is not None, len(lamps), sorted(set(bays)), bad, len(b["box"]), len(b["proof"]), len(by)))


def light():
    v = K.morning(DUSK)
    return v


def clear(folders):
    eas.destroy_actors([a for a in eas.get_all_level_actors() if E.mine(a) and str(a.get_folder_path()).startswith(folders)])


def stand():
    """Everything but the light, in the saved level."""
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    clear(("Permit/Play", "Permit/Things", "Permit/People", "Permit/Garage"))
    build()


def build():
    d = GA.place(AT, YAW, put=E.put, folder=BUILDING)
    b = base(d)
    stage(d, b)
    log("placed; saved %s; not there yet: %s" % (les.save_current_level(), ", ".join(sorted(MISSING)) or "nothing"))


def level():
    E.open_level()
    light()
    build()


# For td_ue_look.py with TD_HOOK=td_ue_permit: the evening's light and its weather
def before(view):
    TRIES = {}
    if os.environ.get("TD_TRIES"):
        import ast
        TRIES = ast.literal_eval(os.environ["TD_TRIES"])
    v = K.morning(dict(DUSK, **TRIES.get(view.split("_")[0], {})))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mpc = eal.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather")
    for k in K.WEATHER:
        unreal.MaterialLibrary.set_scalar_parameter_value(world, mpc, k.title(), v[k])


if not os.environ.get("TD_PERMIT_NO_RUN"):
    try:
        what = os.environ.get("TD_PERMIT_LEVEL", "level").split(",")
        PP.assets()
        if "level" in what:
            level()
        elif "stand" in what:
            stand()
        if "light" in what:
            if not les.load_level(LEVEL):
                raise RuntimeError("could not load " + LEVEL)
            light()
            log("the light once more; saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
