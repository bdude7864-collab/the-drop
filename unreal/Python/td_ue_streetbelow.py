"""THE DROP - mission 2.2's level, L_M2_StreetBelow: the piece of Dalton Street of 1.7 some days later, in the morning's dark. Its lamp is out, the shop at its lower end
is shut, and at the top of the street there is room for a camp.

  q.ue("unreal/Python/td_ue_streetbelow.py", tag="[TD below]", who="lead", level=True, env={"TD_BELOW": "level"}, timeout=1500)

TD_BELOW: level (the default) makes everything; stand: only the mission's own things. The street, its houses, the water and the shop come from td_ue_cornershop.py, whose
frame D(s, q, up) is used here too: s down the street from the end below the rope, q to the right, up from the road, in metres. What a helper's mesh is not there for yet
has a stand-in out of plain shapes; the log says which.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_CORNER_NO_RUN"] = "1"
import td_ue_cornershop as C  # noqa: E402

E, B, D = C.E, C.B, C.D
TAG = "[TD below]"
E.TAG = B.TAG = C.TAG = TAG
E.MARK = "TD_M22"
E.LEVEL = B.LEVEL = C.LEVEL = LEVEL = "/Game/TheDrop/Maps/L_M2_StreetBelow"
V, R, M, eal, eas, les = unreal.Vector, unreal.Rotator, unreal.MathLibrary, C.eal, C.eas, C.les
PLAY, THINGS, LIGHTS = "Below/Play", "Below/Things", "Below/Lights"
NEW, CAMP = "/Game/TheDrop/Props/Below22/SM_Below22_", "/Game/TheDrop/Props/Camp/SM_TD_Camp_"
CUBE, ROUND, BALL = ("/Engine/BasicShapes/%s" % k for k in ("Cube", "Cylinder", "Sphere"))
MISSING = set()


def log(m):
    unreal.log("%s %s" % (TAG, m))


def ground(s, q, high=1.6):
    """What one stands on there: the road, the footway, a step, or rubble."""
    a, b = V(*D(s, q, high)), V(*D(s, q, -1.2))
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit is not None else None
    p = t[4] if t and t[0] else a + V(0.0, 0.0, -100.0 * high)
    return (p.x, p.y, p.z)


def paint(name, rgb, rough, metal=0.0):
    """C.plain wants light, not the numbers of a paint chart."""
    return C.plain(name, tuple((c / 255.0) ** 2.2 for c in rgb), rough, metal)


def up(p, cm):
    return (p[0], p[1], p[2] + cm)


def thing(path, label, at, turn=0.0, stand_in=None, collide=True, scale=1.0, lies=False):
    """A thing on the street, turned like C.turn: 0 looks down it, 90 to the right. stand_in: [(shape, size in metres, up in metres, colour)]."""
    rot = C.turn(turn) if lies else R(roll=0.0, pitch=0.0, yaw=C.turn(turn).yaw)
    if eal.does_asset_exist(path):
        a = C.piece(path, label, at, rot, THINGS, scale=scale, collide=collide, loose=True)
        return a
    MISSING.add(path.rsplit("/", 1)[-1])
    root = None
    for i, (shape, size, high, colour) in enumerate(stand_in or []):
        a = C.piece(shape, "%s_%d" % (label, i), up(at, 100.0 * high), rot, THINGS, scale=size, mats={0: paint("M_Below_Plain_%02x%02x%02x" % colour, colour, 0.7)}, collide=collide, loose=True)
        if root is None:
            root = a
        else:
            a.attach_to_actor(root, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return root


def lamp(label, at, lumen, kelvin, reach, to=None, size=4.0, cls=None, rot=(0.0, 0.0, 0.0), outer=60.0, red=False):
    a = E.put(cls or unreal.PointLight, label, at, rot, LIGHTS)
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    kw = dict(intensity_units=unreal.LightUnits.LUMENS, intensity=lumen, attenuation_radius=reach, source_radius=size, soft_source_radius=2.0 * size, cast_shadows=not red, volumetric_scattering_intensity=1.0)
    kw.update(dict(light_color=unreal.Color(r=255, g=24, b=12, a=255)) if red else dict(use_temperature=True, temperature=kelvin))
    if cls is unreal.SpotLight:
        kw.update(outer_cone_angle=outer, inner_cone_angle=outer * 0.6)
    for k, v in kw.items():
        c.set_editor_property(k, v)
    if to is not None:
        a.attach_to_actor(to, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return a


def start(label, at, yaw, folder):
    """A player start with room for him. The game passes over one that something stands in, and he begins at the world's origin, or not at all: the nearest free place, and what was in the way."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    kinds = [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2]      # what stands and what moves
    first, at = None, tuple(at)
    for up_cm in (0.0, 12.0, 25.0, 40.0):
        for far in (0.0, 25.0, 50.0, 80.0, 120.0, 170.0):
            for k in range(1 if far == 0.0 else 12):
                a = math.radians(yaw + 30.0 * k)
                q = V(at[0] + far * math.cos(a), at[1] + far * math.sin(a), at[2] + up_cm)
                got = unreal.SystemLibrary.capsule_overlap_actors(world, q, 46.0, 97.0, kinds, None, [])
                there = [x.get_actor_label() for x in (got or []) if not isinstance(x, unreal.PlayerStart)]
                if first is None:
                    first = there
                if not there:
                    if far or up_cm:
                        log("%s stands %.0f cm aside and %.0f up: %s was in its place" % (label, far, up_cm, ", ".join(first[:4])))
                    return E.put(unreal.PlayerStart, label, (q.x, q.y, q.z), (0.0, 0.0, yaw), folder)
    log("%s has NO room: %s" % (label, ", ".join(first[:6])))
    return E.put(unreal.PlayerStart, label, at, (0.0, 0.0, yaw), folder)


def person(label, who, at, yaw, name=""):
    built = "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (who, who)
    human = unreal.load_object(None, "%s.BP_%s_C" % (built, who)) if eal.does_asset_exist(built) else None
    kit = "/Game/TheDrop/Characters/%s/Kit/" % who
    own = E.OUTFIT.get(who, {})
    dress = E.asset(own.get("kit", kit + "SKM_%s_Kit" % who))
    if human is None or dress is None:
        MISSING.add(who)
        return None
    a = E.put(unreal.TDPerson, label, up(at, 90.0), (0.0, 0.0, yaw), "Below/People")
    E.props(a, human=human, kit=dress, idle=E.asset(own.get("idle", kit + "AS_TD_%s_Idle" % who)), helmet=E.asset(own["helmet"]) if "helmet" in own else None,
            hidden_under_helmet=[unreal.Name(n) for n in own.get("hide", [])], person_name=name or who, talk_first="None")
    a.set_actor_location(V(at[0], at[1], at[2] + 90.0), False, False)
    return a


def helmet(a, candela=230.0):
    """Dr Shah's own white helmet with a lamp on it, on her head instead of on her rucksack. It is the model that was made on Eli's head; the game sets it on hers."""
    E.props(a, hat=E.asset("/Game/TheDrop/Characters/Eli/Kit/SM_Eli_Helmet"), hat_of=E.asset("/Game/TheDrop/Characters/MetaHumans/Built/Eli/Face/SKM_MHC_Eli_FaceMesh"), hat_size=0.97, lamp_candela=candela,
            lamp_glass=E.glow_material("M_Edge_HeadLamp", (236, 242, 255), 400.0), hat_paint=E.asset("/Game/TheDrop/Characters/Priya/Kit/MI_Priya_Helmet"), hat_hung=["M_Priya_Helmet"])
    return a


def spot(label, name, verb, at, hold, half, **kw):
    a = E.put(unreal.TDMissionSpot, "Spot_" + label, at, (0.0, 0.0, C.turn().yaw), PLAY)
    E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half), **kw)
    return a


def decal(label, material, at, size, yaw=0.0):
    m = E.asset(material)
    if m is None:
        MISSING.add(material.rsplit("/", 1)[-1])
        return None
    a = E.put(unreal.DecalActor, label, at, (0.0, -90.0, yaw), THINGS)
    a.decal.set_editor_property("decal_material", m)
    a.decal.set_editor_property("decal_size", V(*size))
    return a


# ------------------------------------------------------------------ the street, some days later
def street():
    E.open_level()
    C.night()
    C.street()
    C.houses()
    C.things()
    C.dust()
    zone, plane = C.water()
    C.shore()
    got = C.shop()
    C.td_ue_ring.ring(E, TAG, -9350.0, -7700.0, "Below/Ring", skip=(124.5, 7.5))
    # nobody has paid for this light since: the lamp is out, and so is whatever burned in the shop
    gone = dark = 0
    for k, a in got.items():
        if k.startswith("Light_") and a is not None:
            eas.destroy_actor(a)
            gone += 1
    dead = paint("M_Below_DeadGlass", (34, 33, 31), 0.35)
    mel = unreal.MaterialEditingLibrary
    for a in eas.get_all_level_actors():
        n = a.get_actor_label()
        if not E.mine(a):
            continue
        if n in ("Dalton_Lamp_1_Head", "Dalton_Lamp_1_Light", "Dalton_KitBag"):
            eas.destroy_actor(a)
            gone += 1
        elif str(a.get_folder_path()).startswith("Dalton/"):
            for c in a.get_components_by_class(unreal.StaticMeshComponent):
                for i in range(c.get_num_materials()):
                    m = c.get_material(i)
                    base = m.get_base_material() if m is not None else None
                    if base is not None and "Glow" in [str(x) for x in mel.get_scalar_parameter_names(base)]:
                        c.set_material(i, dead)
                        dark += 1
    log("the street stands; %d lights out, %d things dark that glowed" % (gone, dark))
    return zone, plane, got


# ------------------------------------------------------------------ the mission
# for the script player: to the lamp post, the doorstep, the crack, the bag, the bad place, the good one
WAYS = (((3.6, 0.2), (8.4, 0.55), (8.1, 2.1)), ((9.3, 1.0), (9.7, -0.7), (8.8, -2.2), (6.6, -2.9)), ((8.7, -2.4), (9.8, -0.6), (10.4, 1.2), (11.2, 2.5)), ((10.0, 1.0), (8.4, 0.6), (3.6, 0.2), (1.4, 1.2)),
        ((3.5, 0.1), (6.8, -2.0), (7.8, -2.7)), ((7.0, -2.0), (5.9, -1.3)))


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith("Below/") and "Ring" not in str(a.get_folder_path()):
            eas.destroy_actor(a)
    find = lambda label: next((a for a in eas.get_all_level_actors() if E.mine(a) and a.get_actor_label() == label), None)      # noqa: E731
    along = C.DB["a"]
    yaw = math.degrees(math.atan2(along.y, along.x))
    p = ground(1.0, 0.35)
    E.put(unreal.PlayerStart, "Start_22", up(p, 100.0), (0.0, 0.0, yaw), PLAY)
    night = E.put(unreal.TDNightLevel, "TD_Night", D(1.0, 0.0, 4.0), folder=PLAY)
    had = [str(n) for n in night.get_editor_property("hide_meshes")]
    # it rains on the rim and is dry down here; what fell last night still lies about
    E.props(night, hide_meshes=[unreal.Name(n) for n in had + [k for k in E.NOT_YET if k not in had]], rain=0.0, wetness=0.62, puddles=0.45)
    # the only light is what they bring: the eye opens a stop further than up there between the floodlights
    eye = find("NightEye")
    if eye is not None:
        k = eye.get_editor_property("settings")
        k.set_editor_property("override_auto_exposure_bias", True)
        k.set_editor_property("auto_exposure_bias", float(os.environ.get("TD_BELOW_BIAS", "0.35")))
        eye.set_editor_property("settings", k)
    rope = E.put(unreal.TDRopeTestHarness, "TD_Rope", D(1.0, 0.0, 5.0), folder=PLAY)
    rope.set_editor_property("show_readout", False)

    # her: the instrument on the road, from where she sees all three places. The camp has the road's top end later; by then she has packed it up
    stands, level = ground(7.9, -0.62), ground(8.45, -0.22)
    priya = person("Priya", "Priya", ground(0.6, -0.6), yaw, "Dr Priya Shah")
    if priya is not None:
        helmet(priya)
    level_mesh = thing(NEW + "Level", "Level", level, 36.0, ((ROUND, (0.05, 0.05, 1.3), 0.65, (120, 96, 62)), (CUBE, (0.24, 0.10, 0.10), 1.38, (196, 158, 48))), collide=False)

    # the staff, and three iron plates it stands on: they say where
    places = (("Lamp", ground(7.15, 2.86)), ("Doorstep", ground(5.35, -4.02)), ("Crack", ground(11.9, 3.55)))
    holds = []
    for i, (name, at) in enumerate(places):
        a = C.piece(ROUND, "Plate_" + name, up(at, 0.8), None, THINGS, scale=(0.17, 0.17, 0.018), mats={0: paint("M_Below_PlatePaint", (176, 66, 22), 0.62)}, collide=False)
        C.piece(BALL, "PlateKnob_" + name, up(at, 2.2), None, THINGS, scale=0.035, mats={0: paint("M_Below_PlateSteel", (150, 148, 144), 0.42, 1.0)}, collide=False)
        holds.append(spot("Staff_" + name, ("the staff at the lamp post", "the staff at the doorstep", "the staff at the crack")[i], "Hold", up(at, 120.0), 1.0, (20.0, 20.0, 122.0), holds_on=True))
        if a is None:
            MISSING.add("a plate")
    staff = thing(NEW + "Staff", "Staff", places[0][1], 180.0, ((CUBE, (0.03, 0.09, 3.0), 1.5, (216, 212, 200)),), collide=False)
    dot = C.piece(BALL, "Dot", up(places[0][1], 155.0), None, THINGS, scale=0.011, mats={0: E.glow_material("M_Below_Dot", (255, 22, 10), 60.0)}, collide=False, loose=True)
    lamp("Dot_Light", up(places[0][1], 156.0), 0.35, 0.0, 90.0, to=dot, size=0.4, red=True)
    # where the road has come up along a line, and what is under it breathes
    crack = ground(12.25, 3.35)
    if eal.does_asset_exist(NEW + "Crack"):
        thing(NEW + "Crack", "Crack", crack, 78.0, collide=False, lies=True)
    else:
        MISSING.add("SM_Below22_Crack")

    # what people left: a pair of glasses in the gutter, a key on a ribbon, a school bag, a hearing aid in its box
    lost, things = [], []
    for label, what, s, q, turn, half in (("Lost_Glasses", "the glasses", 6.15, -2.86, 130.0, (12.0, 12.0, 9.0)), ("Lost_Key", "the key", 7.3, -4.35, 20.0, (11.0, 11.0, 9.0)),
                                          ("Lost_Satchel", "the school bag", 10.2, 3.2, -65.0, (22.0, 22.0, 20.0)), ("Lost_HearingAid", "the little box", 3.2, -4.3, 200.0, (10.0, 10.0, 8.0))):
        at = ground(s, q)
        path = NEW + label[5:]
        if not eal.does_asset_exist(path):
            MISSING.add(path.rsplit("/", 1)[-1])
            continue
        things.append(thing(path, label, at, turn, collide=False))
        lost.append(spot(label, what, "Take", up(at, half[2] * 0.7), 0.8, half))

    # the bag at the foot of the rope, and three places for it
    bag_at = ground(0.35, 2.05)
    bag = thing(CAMP + "KitBag", "KitBag", bag_at, 200.0)
    take = spot("TakeBag", "the bag", "Take", up(bag_at, 30.0), 1.0, (30.0, 30.0, 34.0))
    # what hangs over the first of them: a length of gutter, one end still at the eaves, the other out over the footway
    path = "/Game/TheDrop/Environment/Rim/Meshes/SM_Rim_DrainPipe"
    if eal.does_asset_exist(path):
        lo, hi = C.bounds(path)
        size = (hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
        long_ = max(range(3), key=lambda k: size[k])
        a, b = V(*D(7.2, -4.55, 5.0)), V(*D(9.3, -3.55, 3.15))
        way = (b - a) / (b - a).length()
        rot = M.make_rot_from_x(way) if long_ == 0 else M.make_rot_from_y(way) if long_ == 1 else M.make_rot_from_z(way)
        mid = M.greater_greater_vector_rotator((lo + hi) * 0.5, rot)
        at = (a + b) * 0.5 - mid
        C.piece(path, "HangingGutter", (at.x, at.y, at.z), rot, THINGS, collide=False)
        log("the gutter is %.0f x %.0f x %.0f cm" % size)
    else:
        MISSING.add("the gutter")
    camps = []
    for label, s, q, loose, line, ways in (("Fronts", 8.4, -3.75, 0.8, -1.0, 2), ("Car", 13.0, -3.35, 0.0, 9.0, 1), ("Top", 4.25, 0.15, 0.0, -1.0, 2)):
        at = ground(s, q)
        k = unreal.TDCampPlace()
        for name, value in (("spot", spot("Bag_" + label, "the bag here", "Put down", up(at, 28.0), 0.8, (34.0, 34.0, 32.0))), ("at", V(*at)), ("loose", loose), ("line", line), ("ways", ways), ("wind", 0.0)):
            k.set_editor_property(name, value)
        camps.append(k)

    # Camp 1, on the road's top end: rubble behind it, nothing above it, a way out on either side of the parked car
    tarp_at, bags_at, stove_at, relay_at = ground(4.45, -1.45), ground(4.45, -1.45), ground(6.15, -2.35), ground(3.3, 0.95)
    parts = [thing(NEW + "Tarp", "Camp_Tarp", tarp_at, 0.0, ((CUBE, (1.9, 2.4, 0.02), 1.35, (52, 78, 50)), (CUBE, (1.7, 1.3, 0.015), 0.02, (128, 128, 122))), collide=False),
             thing(CAMP + "Stove", "Camp_Stove", stove_at, 150.0),
             thing(NEW + "Bags", "Camp_Bags", bags_at, 0.0, ((CUBE, (1.8, 0.62, 0.09), 0.06, (32, 40, 66)), (CUBE, (1.8, 0.62, 0.09), 0.06, (74, 76, 48))), collide=False),
             thing("/Game/TheDrop/Props/Radio/SM_TD_Radio_Relay", "Camp_Relay", relay_at, 20.0)]
    lantern_at = ground(5.75, -0.55)
    light = thing(CAMP + "Lantern", "Camp_Lantern", lantern_at, 40.0, collide=False)
    if light is not None:
        light.static_mesh_component.set_editor_property("cast_shadow", False)
        light.static_mesh_component.set_editor_property("lighting_channels", unreal.LightingChannels(channel0=False, channel1=True, channel2=False))
        lamp("Camp_Lantern_Light", up(lantern_at, 15.0), 170.0, 3100.0, 1100.0, to=light, size=5.0)
    spots = [spot("Part_Tarpaulin", "the tarpaulin", "Put up", up(ground(5.25, -0.75), 60.0), 3.0, (30.0, 30.0, 60.0)), spot("Part_Stove", "the stove", "Light", up(stove_at, 20.0), 1.8, (22.0, 22.0, 22.0)),
             spot("Part_Bags", "the sleeping bags", "Lay out", up(ground(5.15, -2.0), 26.0), 1.8, (32.0, 32.0, 24.0)), spot("Part_Relay", "the relay", "Switch on", up(relay_at, 22.0), 1.6, (24.0, 24.0, 24.0))]

    # the other side: two lights up on the rubble beyond the shop, where there is no power, and three people in front of them
    away, across = (float(x) for x in os.environ.get("TD_BELOW_FAR", "35.0,10.4").split(","))
    crest = lambda a, b: ground(a, b, 15.0)      # noqa: E731
    at = V(*crest(away, across))
    white = []
    here = V(*D(4.4, -1.3, 1.6))
    look = lambda p: (here - V(*p)).rotator()      # noqa: E731
    for i, (ds, dq) in enumerate(((1.3, -1.7), (0.9, 1.6))):
        q = crest(away + ds, across + dq)
        to = look(up(q, 172.0))
        stand_ = C.piece("/Game/TheDrop/Environment/L2/SM_L2_WorkLight", "Far_Light_%d" % (i + 1), q, R(roll=0.0, pitch=0.0, yaw=to.yaw), THINGS, collide=False, loose=True)
        f = to.get_forward_vector()
        head = C.piece(CUBE, "Far_LightFace_%d" % (i + 1), (q[0] + 9.0 * f.x, q[1] + 9.0 * f.y, q[2] + 172.0), R(roll=0.0, pitch=0.0, yaw=to.yaw), THINGS, scale=(0.02, 0.34, 0.20), mats={0: E.glow_material("M_Below_White", (236, 244, 255), 260.0)}, collide=False, loose=True)
        l = lamp("Far_Shine_%d" % (i + 1), (q[0] + 14.0 * f.x, q[1] + 14.0 * f.y, q[2] + 172.0), 7000.0, 6100.0, 7000.0, cls=unreal.SpotLight, rot=(0.0, to.pitch, to.yaw), outer=58.0, size=11.0, to=head)
        if stand_ is not None:
            head.attach_to_actor(stand_, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
        white += [x for x in (stand_, head, l) if x is not None]
    for i, (ds, dq, turn) in enumerate(((-0.9, -0.9, 20.0), (-0.5, 0.35, -150.0), (-1.2, 2.1, 75.0))):
        q = crest(away + ds, across + dq)
        a = person("Far_%d" % (i + 1), "Looter", q, look(q).yaw + turn)
        if a is not None:
            white.append(a)

    flat = V(along.x, along.y, 0.0) / math.hypot(along.x, along.y)
    m = E.put(unreal.TDMissionBelow, "Below_Mission", D(1.0, 0.0, 3.0), folder=PLAY)
    foot = ground(0.9, 0.25)
    ways = []
    for n, k in enumerate(WAYS):
        ways += ([V(0.0, 0.0, 0.0)] if n else []) + [V(*ground(s, q)) for s, q in k]
    E.props(m, anchor_at=V(foot[0], foot[1], foot[2] + 3300.0), hang_at=V(foot[0], foot[1], foot[2] + 1150.0), street_along=V(flat.x, flat.y, 0.0), priya=priya, her_foot=V(*ground(0.6, -0.6)), her_level=V(*stands),
            her_camp=V(*ground(6.9, -1.2)), instrument=level_mesh, holds=holds, staff=staff, dot=dot, drip_at=V(*ground(8.9, -4.2)), noise_at=V(*D(16.5, 7.0, 1.8)), lost=lost, lost_things=things, take_bag=take, kit_bag=bag,
            places=camps, water=find("Dalton_Wade"), water_planes=[a for a in [find("Dalton_Water")] if a is not None], part_spots=spots, part_things=parts, camp_light=[light] if light is not None else [], white_lights=white,
            lights_at=at + V(0.0, 0.0, 130.0), way=ways)
    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    for prop, name in (("stand_loop", "Idle"), ("level_loop", "Level"), ("sit_loop", "Sit")):
        loop = E.asset(kit + name)
        if loop is not None:
            m.set_editor_property(prop, loop)
        else:
            MISSING.add("AS_TD_Priya_" + name)
    m.set_editor_property("her_seat", V(*ground(5.35, -0.15)))
    notes = [E.asset(kit.replace("AS_TD_", "SM_") + n) for n in ("Notebook", "Pencil")]
    if all(notes):
        m.set_editor_property("her_notes", notes)
    mug = E.asset("/Game/TheDrop/Props/Home/Meshes/SM_Home_Mug_A")
    if mug is not None:
        m.set_editor_property("her_mug", mug)
        b = mug.get_bounding_box()
        log("the mug is %.1f x %.1f x %.1f cm, its foot at %.1f" % (b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z, b.min.z))
    log("mission placed: Priya %s, the staff %s, %d lost things, water %s, %d things over there; stand-ins for: %s" % (priya is not None, staff is not None, len(lost), find("Dalton_Wade") is not None, len(white), ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        what = os.environ.get("TD_BELOW", "level").split(",")
        if "level" in what:
            street()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_BELOW_NO_RUN") != "1":
    main()
