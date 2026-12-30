"""THE DROP - mission 5.1's level, L_M5_FirstLine: the edge of 1.2, the wall of 1.4 and the shelf where bus 41 lay, on a Saturday in April from half past four until it is dark.

  tools\\td ue unreal/Python/td_ue_firstline.py --tag "[TD first]" --env TD_FIRST=measure | level | stand | light

level: saves L_M1_Cordon under the new name, takes 1.8's mission out and puts this one in; stand: only this mission's things, again; light: only the hours of the evening; measure: says where the
wall, the lip and the shelf are, and saves nothing. Places are metres in the mission's frame: the middle of the lip is the origin, x goes out into the hole, y along the edge to the right, z up."""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_CORDON_NO_RUN"] = os.environ["TD_BELOW_NO_RUN"] = "1"
import td_ue_cordon as K  # noqa: E402
import td_ue_streetbelow as S  # noqa: E402

E, B, V, R = K.E, K.B, unreal.Vector, unreal.Rotator
eal, eas, les = K.eal, K.eas, K.les
TAG = "[TD first]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M1_Cordon", "/Game/TheDrop/Maps/L_M5_FirstLine"
C = S.C
FR = B.Frame(B.frame())
OUT, SIDE = FR.n, FR.t
YAW = math.degrees(math.atan2(OUT[1], OUT[0]))
O = (E.ROLLER[0], E.ROLLER[1], -20.0)
PLUMB = 0.12                                                       # m out of the lip that a rope hangs
CHARS, P = "/Game/TheDrop/Characters/", "/Game/TheDrop/Props/"
HIS, OWN = CHARS + "Callum/Rope/", P + "First51/"
PLAY, THINGS, FOLK, LIGHTS = "First/Play", "First/Things", "First/People", "First/Lights"
S.PLAY, S.THINGS, S.LIGHTS = PLAY, THINGS, LIGHTS
MISSING = set()
HIS_Y = -1.25                                                      # Callum's rope, along the edge
# The first of the hours; the mission turns the sun down from here. Dry, after a week without rain, thin haze over the hole.
LOOK = dict(sun_at=78.0, sun_up=33.0, lux=8.5, kelvin=5400.0, wide=1.2, shafts=0.6, sky=2.4, sky_colour=(226, 236, 255), sky_mist=0.3, fog=0.010, fog_falloff=0.08, mist=0.50, glow=0.9, opaque=0.55, rain=0.0, wetness=0.04, puddles=0.0, gloom=0.05,
            bias=0.0, ev_min=-1.5, ev_max=12.0, slope=0.88)
# hour, how high the sun stands, where (yaw), lux, kelvin, sky, mist, glow round the sun, exposure, how much of the lamps, moon, how far the eye opens (EV) without and with his white lamp. In April it goes down behind the town at twenty past eight.
EVENING = [(16.5, 33.0, 78.0, 8.5, 5400.0, 2.40, (0.480, 0.500, 0.530), (0.90, 0.80, 0.66), 0.0, 0.0, 0.0, -5.0, -5.0),
           (17.5, 25.0, 92.0, 8.0, 5000.0, 2.20, (0.430, 0.445, 0.470), (1.00, 0.80, 0.58), 0.0, 0.0, 0.0, -5.0, -5.0),
           (18.5, 16.0, 104.0, 6.6, 4300.0, 1.80, (0.340, 0.340, 0.355), (1.10, 0.74, 0.44), 0.0, 0.0, 0.0, -5.0, -3.6),
           (19.3, 9.0, 114.0, 4.6, 3600.0, 1.35, (0.240, 0.225, 0.240), (1.00, 0.55, 0.28), 0.0, 0.0, 0.0, -4.2, -1.8),
           (19.9, 3.5, 122.0, 2.2, 2900.0, 0.90, (0.130, 0.125, 0.155), (0.60, 0.28, 0.12), 0.0, 0.25, 0.0, -2.6, 0.2),
           (20.3, 0.0, 127.0, 0.45, 2500.0, 0.55, (0.060, 0.064, 0.096), (0.20, 0.10, 0.07), 0.0, 0.8, 0.0, -1.0, 1.4),
           (20.7, -4.0, 131.0, 0.0, 2500.0, 0.28, (0.018, 0.023, 0.040), (0.03, 0.02, 0.02), 0.0, 1.0, 0.04, 0.2, 2.2),
           (21.2, -9.0, 137.0, 0.0, 2500.0, 0.10, (0.005, 0.007, 0.012), (0.00, 0.00, 0.00), 0.0, 1.0, 0.12, 0.5, 2.6)]


def log(m):
    unreal.log("%s %s" % (TAG, m))


def at(x, y, z=0.0):
    return (O[0] + 100.0 * (x * OUT[0] + y * SIDE[0]), O[1] + 100.0 * (x * OUT[1] + y * SIDE[1]), O[2] + 100.0 * z)


def local(p):
    dx, dy = p.x - O[0], p.y - O[1]
    return ((dx * OUT[0] + dy * OUT[1]) / 100.0, (dx * SIDE[0] + dy * SIDE[1]) / 100.0, (p.z - O[2]) / 100.0)


def ray(a, b):
    p, n = K.hit(at(*a), at(*b))
    return (None, None) if p is None else (local(p), n)


def floor(x, y, top=0.8, low=-3.0):
    """How high the ground is there (m), or None."""
    p, n = ray((x, y, top), (x, y, low))
    return p[2] if p is not None and n.z > 0.5 else None


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def first(*paths):
    return next((eal.load_asset(x) for x in paths if eal.does_asset_exist(x)), None)


def on(x, y, top=1.0, low=-1.5):
    z = floor(x, y, top, low)
    return at(x, y, z if z is not None else 0.0)


def spot(label, name, verb, place, hold, half, **kw):
    a = E.put(unreal.TDMissionSpot, "Spot_" + label, place, (0.0, 0.0, YAW), PLAY)
    E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half), **kw)
    return a


def person(label, who, kit, idle, x, y, yaw, name, top=1.0, low=-1.5, **kw):
    human = "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (who, who)
    if not eal.does_asset_exist(human) or kit is None or idle is None:
        MISSING.add(who)
        return None
    q = on(x, y, top, low)
    a = E.put(unreal.TDPerson, label, (q[0], q[1], q[2] + 90.0), (0.0, 0.0, YAW + yaw), FOLK)
    E.props(a, human=unreal.load_object(None, "%s.BP_%s_C" % (human, who)), kit=kit, idle=idle, person_name=name, talk_first="None", **kw)
    a.set_actor_location(V(q[0], q[1], q[2] + 90.0), False, False)
    return a


def light(cls, label, place, rot, **kw):
    a = E.put(cls, label, place, rot, LIGHTS)
    c = a.get_component_by_class(unreal.LightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    K.setp(c, **kw)
    return a


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    gone = 0
    for a in eas.get_all_level_actors():
        if not E.mine(a) or isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            continue
        n, f = a.get_actor_label(), str(a.get_folder_path())
        if n in ("TD_Morning", "TD_Rope", "MasterPoint"):
            continue
        # 1.8's own: its mission and its places, Carrick and the man from the council, and the crew that was at work that week
        if f.startswith(("Cordon/Play", "Cordon/Party")) or n in ("Lyle", "Carrick", "Joyce", "MrOkafor", "Joyce_Chair", "PlayerStart_Cordon", "Captain", "Moss", "Crew_Pump", "Crew_Cordon") or n.startswith("Okafor_Crate"):
            eas.destroy_actor(a)
            gone += 1
    log("%d actors of 1.8 out" % gone)
    K.morning(LOOK)


def stand():
    for a in [a for a in eas.get_all_level_actors() if E.mine(a) and str(a.get_folder_path()).startswith("First/")]:
        eas.destroy_actor(a)
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    yaw = R(roll=0.0, pitch=0.0, yaw=YAW)
    flat = lambda k: V(*k)                                                                     # noqa: E731
    # ---- the two ropes: Eli's is the one of 1.4 over its roller, Callum's has a bolt and a roller of its own
    lip = max(x for x in [0.05 * i for i in range(-40, 20)] if (floor(x, HIS_Y, 0.6, -0.12) or -9.0) > -0.10)
    over = (lip - 0.02, HIS_Y, (floor(lip - 0.06, HIS_Y) or 0.0) + 0.085)
    hang = lip + PLUMB
    foot = (hang, HIS_Y, floor(hang, HIS_Y, -50.0, -64.0))
    mine = (0.15 + PLUMB, 0.0, floor(0.15 + PLUMB, 0.0, -50.0, -64.0))
    bz = floor(-1.62, HIS_Y - 0.12) or 0.0
    tied = (-1.62, HIS_Y - 0.12, bz + 0.05)
    log("Callum's rope: tied at %s, over the lip at %s, foot %s; Eli's foot %s" % tuple(tuple(round(v, 2) for v in q) for q in (tied, over, foot, mine)))
    C.piece(P + "River27/SM_River27_Bolt", "Bolt_Two", at(tied[0], tied[1], bz + 0.01), R(roll=0.0, pitch=90.0, yaw=YAW), THINGS, collide=False, loose=True)
    tag = C.piece(P + "River27/SM_River27_Tag", "Bolt_Two_Tag", at(tied[0] + 0.03, tied[1] + 0.05, bz + 0.012), R(roll=90.0, pitch=0.0, yaw=YAW + 80.0), THINGS, collide=False, loose=True)
    tag.static_mesh_component.set_default_custom_primitive_data_float(0, 2.0)
    roller = C.piece(P + "Rescue/SM_Rescue_EdgeRoller", "Roller_Two", at(over[0] - 0.02, HIS_Y, floor(lip - 0.06, HIS_Y) or 0.0), yaw, THINGS, collide=False, loose=True)
    own_roller = next((a for n, a in by.items() if "Roller" in n), None)
    if own_roller is not None:                                                               # as Eli's lies
        q, w = own_roller.get_actor_location(), own_roller.get_actor_rotation()
        l = local(q)
        roller.set_actor_location_and_rotation(flat(at(over[0] + (l[0] - 0.0) - 0.05, HIS_Y, (floor(lip - 0.06, HIS_Y) or 0.0) + (l[2] - (floor(l[0] - 0.05, 0.0) or 0.0)))), w, False, False)
        log("the roller of Eli's rope lies at %s, turned %s" % (tuple(round(v, 2) for v in l), w))

    # ---- who is there
    lena = person("Lena", "Lena", there(CHARS + "Lena/Kit/SKM_Lena_Kit"), first(CHARS + "Lena/Kit/AS_TD_Lena_Form", CHARS + "Lena/Kit/AS_TD_Lena_Idle"), -3.4, 1.35, 200.0, "Dr Lena Ward")
    suit = first(HIS + "SKM_Callum_Rope", CHARS + "Theo/Kit/SKM_TheoCave_Kit")
    callum = person("Callum", "Callum", suit, first(HIS + "AS_TD_Callum_Stands", CHARS + "Lyle/Kit/AS_TD_Lyle_Idle"), -2.75, -0.75, 180.0, "Callum", helmet=there(HIS + "SM_Callum_Helmet"), hidden_under_helmet=["Hair"], faces_player=False)
    chair = there(OWN + "SM_First51_Chair") or there(P + "Crypt31/SM_Crypt31_Chairs")
    cx, cy, cyaw = -2.05, -2.55, 28.0
    cz_ = floor(cx, cy) or 0.0                                                             # before the chair stands there: a ray from above would meet it
    if there(OWN + "SM_First51_Chair") is None:
        MISSING.add("SM_First51_Chair")
        C.piece("/Game/TheDrop/Environment/L2/SM_L2_Chair", "Theos_Chair", on(cx, cy), R(roll=0.0, pitch=0.0, yaw=YAW + cyaw), THINGS, collide=True, loose=True)
    else:
        C.piece(OWN + "SM_First51_Chair", "Theos_Chair", on(cx, cy), R(roll=0.0, pitch=0.0, yaw=YAW + cyaw), THINGS, collide=True, loose=True)
    sits = there(CHARS + "Theo/Kit/AS_TD_Theo_Chair")
    if sits is not None:
        theo = person("Theo", "Theo", first(CHARS + "Theo/Kit/SKM_TheoCrypt_Kit", CHARS + "Theo/Kit/SKM_Theo_Kit"), sits, cx, cy, cyaw, "Theo", sits=True)
        q = at(cx, cy, cz_)
        theo.set_actor_location(V(q[0], q[1], q[2] + 62.0), False, False)
    else:
        MISSING.add("AS_TD_Theo_Chair")
        theo = person("Theo", "Theo", first(CHARS + "Theo/Kit/SKM_TheoCrypt_Kit", CHARS + "Theo/Kit/SKM_Theo_Kit"), there(CHARS + "Theo/Kit/AS_TD_Theo_Crutches"), cx - 0.6, cy, cyaw, "Theo")
    for i, (dx, dy, t) in enumerate(((-0.10, -0.52, 64.0), (-0.22, -0.60, 71.0))):                                 # his crutches lie beside him
        q = on(cx + dx, cy + dy)
        C.piece(P + "Line36/SM_Line36_Crutch", "Theos_Crutch_%d" % (i + 1), (q[0], q[1], q[2] + 3.0 + 3.0 * i), R(roll=0.0, pitch=90.0, yaw=YAW + t), THINGS, collide=False, loose=True)

    # ---- the lamp of the first night, by which nobody has stood in daylight for long
    lx, ly = -0.75, -2.95
    lz = floor(lx, ly) or 0.0
    C.piece(S.CAMP + "Lantern", "Edge_Lantern", at(lx, ly, lz + 0.62), yaw, THINGS, collide=False, loose=True)
    post = there(P + "Up45/SM_Up45_Lantern_Post")
    if post is not None:
        C.piece(P + "Up45/SM_Up45_Lantern_Post", "Edge_Lantern_Post", at(lx, ly - 0.085, floor(lx, ly - 0.085) or lz), yaw, THINGS, collide=False)
    lamp = light(unreal.PointLight, "Edge_Lantern_Light", at(lx, ly, lz + 0.74), (0.0, 0.0, 0.0), intensity_units=unreal.LightUnits.CANDELAS, intensity=38.0, use_temperature=True, temperature=2700.0, attenuation_radius=1600.0, source_radius=3.0, cast_shadows=True, volumetric_scattering_intensity=1.0)
    his_lamp = light(unreal.SpotLight, "Callums_Lamp", at(0.0, HIS_Y, -20.0), (0.0, 0.0, YAW), intensity_units=unreal.LightUnits.CANDELAS, intensity=900.0, light_color=unreal.Color(r=255, g=247, b=238, a=255), attenuation_radius=4500.0, inner_cone_angle=9.0, outer_cone_angle=31.0, source_radius=1.0,
                     cast_shadows=True, volumetric_scattering_intensity=0.5)
    moon = light(unreal.DirectionalLight, "Moon", at(0.0, 0.0, 30.0), (0.0, -34.0, YAW + 27.0), intensity=0.12, use_temperature=True, temperature=9200.0, atmosphere_sun_light=False, cast_shadows=True, light_source_angle=0.6, volumetric_scattering_intensity=0.3, forward_shading_priority=0)
    K.setp(by["MorningSun"].get_component_by_class(unreal.DirectionalLightComponent), forward_shading_priority=1)      # for an hour both are in the sky, and the mist takes only one of them

    # ---- the foot of his rope: a stake with a ring in it, to hang on while he changes over
    sx, sy = foot[0] - 0.10, HIS_Y - 0.62
    sz = floor(sx, sy, -50.0, -64.0) or foot[2]
    if there(OWN + "SM_First51_Stake") is not None:
        C.piece(OWN + "SM_First51_Stake", "Stake_Two", at(sx, sy, sz - 0.02), R(roll=0.0, pitch=0.0, yaw=YAW + 90.0), THINGS, collide=True, loose=True)
    else:
        MISSING.add("SM_First51_Stake")
        C.piece("/Engine/BasicShapes/Cylinder", "Stake_Two", at(sx, sy, sz + 0.62), yaw, THINGS, scale=(0.05, 0.05, 1.30), mats={0: S.paint("M_Low_Plain_8c9094", (140, 144, 148), 0.45, 0.8)}, collide=True)
    ring = (sx, sy + 0.070, sz + 1.10)
    # ---- where bus 41 was, and where its back seat was
    p = local(V(*FR.on(-4.23, 0.0, 0.36)))
    seat = (p[0] - 0.35, p[1] + 0.55)
    seat = (seat[0], seat[1], floor(seat[0], seat[1], -50.0, -66.0) or -57.6)

    # ---- what one can do
    near = (-2.75, -0.75)
    cz = floor(*near) or 0.0
    see = []
    for label, name, x, y, z, half in (("Legs", "his leg loops", -0.08, 0.07, 0.86, (20.0, 17.0, 9.0)), ("Waist", "his belt", -0.08, 0.12, 1.03, (15.0, 9.0, 8.0)), ("Chest", "his chest strap", -0.08, 0.0, 1.30, (16.0, 17.0, 11.0)), ("Helmet", "his helmet", -0.02, 0.0, 1.72, (17.0, 15.0, 15.0)),
                                       ("Descender", "his descender", -0.17, 0.0, 0.93, (9.0, 9.0, 12.0))):
        see.append(spot(label, name, "Check", at(near[0] + x, near[1] + y, cz + z), 0.9, half))
    rope_spot = spot("HisRope", "of his rope", "Take hold", at(foot[0], foot[1], foot[2] + 1.18), 0.6, (16.0, 16.0, 42.0))
    tight = spot("Tight", "him", "Hold", at(foot[0], foot[1], foot[2] + 3.0), 1.0, (9.0, 9.0, 9.0))
    stop = spot("Stop", "", "Stop", at(foot[0] + 0.30, foot[1], foot[2] + 1.25), 0.0, (34.0, 34.0, 62.0))
    does = spot("DoIt", "for him", "Do it", at(foot[0] + 0.30, foot[1], foot[2] + 1.25), 3.0, (34.0, 34.0, 62.0))
    line = spot("Line", "to your rope", "Clip in", at(mine[0], mine[1], mine[2] + 1.15), 1.2, (24.0, 24.0, 70.0))
    gear = {}
    for k, mesh in (("descender", "/Game/TheDrop/Gear/SM_Gear_Descender"), ("chest_ascender", "/Game/TheDrop/Gear/SM_Gear_Croll"), ("hand_ascender", "/Game/TheDrop/Gear/SM_Gear_HandAscender"), ("tail_hook", "/Game/TheDrop/Props/Cordon/SM_Cordon_Own_Kara")):
        gear[k] = C.piece(mesh, "Gear_" + k, at(foot[0], foot[1], foot[2] + 1.2), yaw, THINGS, collide=False, loose=True) if there(mesh) is not None else None
        if gear[k] is None:
            MISSING.add(mesh.rsplit("/", 1)[-1])
    star = C.piece("/Engine/BasicShapes/Sphere", "The_Light", at(foot[0], foot[1], foot[2]), yaw, THINGS, scale=(0.035, 0.035, 0.035), mats={0: E.glow_material("M_First51_Light", (176, 255, 226), 900.0)}, collide=False, loose=True)
    star.static_mesh_component.set_cast_shadow(False)

    m = E.put(unreal.TDMissionPupil, "Mission_51", at(0.0, 0.0, 0.0), (0.0, 0.0, YAW), PLAY)
    hours = []
    for h, up, sun, lux, kelvin, sky, mist, glow, bias, lamps, night, eye, by_lamp in EVENING:
        q = unreal.TDEvening()
        E.props(q, hour=h, sun_up=up, sun_at=sun, lux=lux, kelvin=kelvin, sky=sky, mist=unreal.LinearColor(*mist, 1.0), glow=unreal.LinearColor(*glow, 1.0), bias=bias, lamps=lamps, moon=night, eye=eye, eye_by_lamp=by_lamp)
        hours.append(q)
    loops = {k: first(HIS + "AS_TD_Callum_" + n, CHARS + "Theo/Kit/AS_TD_Theo_Hang") for k, n in dict(stand_loop="Stands", rope_loop="Down", frozen_loop="Frozen", climb_loop="Climbs", sit_loop="Sits", work_loop="Works").items()}
    E.props(m, callum=callum, theo=theo, lena=lena, gone=[a for a in (lena,) if a is not None], his_lamp=his_lamp, starts_at=V(-5.6, 0.7, floor(-5.6, 0.7) or 0.0), waits_at=V(near[0], near[1], cz), waits_yaw=180.0, tied_at=V(*tied), over_at=V(*over),
            foot=V(*foot), my_foot=V(*mine), seat_at=V(*seat), seat_yaw=20.0, bolt_at=V(*ring), bolt_out=V(0.0, 1.0, 0.0), rests_at=V(-3.35, -1.75, floor(-3.35, -1.75) or 0.0), rests_yaw=25.0, shelf_out=8.6, see_spots=see, rope_spot=rope_spot, tight_spot=tight,
            stop_spot=stop, do_it_spot=does, line_spot=line, evening=hours, sun=by.get("MorningSun"), sky_lamp=by.get("MorningSky"), air=by.get("MorningFog"), eye=by.get("MorningEye"), moon=moon, edge_lamps=[lamp], edge_candela=[38.0], star=star, **loops)
    E.props(m, **{k: a for k, a in gear.items() if a is not None})
    board = there(OWN + "SM_First51_Clipboard")
    if board is not None:
        # on his good knee, when Lena has gone and he reads it
        a = math.radians(cyaw)
        kx, ky = cx + 0.36 * math.cos(a) - 0.20 * math.sin(a) * -1.0, cy + 0.36 * math.sin(a) + 0.20 * math.cos(a) * -1.0
        later = C.piece(OWN + "SM_First51_Clipboard", "Form_On_His_Knee", at(kx, ky, cz_ + 0.66), unreal.MathLibrary.make_rot_from_xz(V(-math.sin(math.radians(YAW + cyaw)), math.cos(math.radians(YAW + cyaw)), 0.0), V(-0.42 * math.cos(math.radians(YAW + cyaw)), -0.42 * math.sin(math.radians(YAW + cyaw)), 0.9)), THINGS, collide=False, loose=True)
        E.props(m, clipboard=board, form_later=later)
    E.props(m, held_ascender=there("/Game/TheDrop/Gear/SM_Gear_HandAscender"))
    q = on(-5.6, 0.7)
    E.put(unreal.PlayerStart, "Start_51", (q[0], q[1], q[2] + 100.0), (0.0, 0.0, YAW + 3.0), PLAY)
    log("placed: Callum %s, Theo %s, Lena %s, the seat at %s, the ring at %s; stand-ins for: %s" % (callum is not None, theo is not None, lena is not None, tuple(round(v, 2) for v in seat), tuple(round(v, 2) for v in ring), ", ".join(sorted(MISSING)) or "nothing"))


def measure():
    if not les.load_level(os.environ.get("TD_IN", FROM)):
        raise RuntimeError("could not load the level")
    log("the origin at %s, yaw %.1f" % (tuple(round(v) for v in O), YAW))
    for i in range(-13, 14):
        y = 0.25 * i
        lip = None
        x = 1.2
        while x > -2.6 and lip is None:
            z = floor(x, y, 1.2, -1.6)
            lip = None if z is None else (round(x, 2), round(z, 2))
            x -= 0.05
        px = (lip[0] if lip else 0.0) + PLUMB
        wall = []
        for z in (-0.6, -1.5, -3.0, -6.0, -12.0, -20.0, -30.0, -40.0, -50.0, -54.0, -55.5):
            p, n = ray((px + 4.0, y, z), (px - 6.0, y, z))
            wall.append("%5.2f" % (p[0] - px) if p is not None else "  -  ")
        s = floor(px, y, -50.0, -64.0)
        log("y %5.2f lip %s, wall behind the plumb line at .6 1.5 3 6 12 20 30 40 50 54 55.5: %s; shelf %s" % (y, lip, " ".join(wall), "%.2f" % s if s is not None else "none"))
    for n in range(-2, 16):
        log("shelf at x %4.1f: %s" % (n, " ".join("%7.2f" % z if z is not None else "   -   " for z in (floor(float(n), 1.0 * k, -50.0, -66.0) for k in range(-9, 8)))))
    seat = FR.on(-4.23, 0.0, 0.36)
    p = local(V(*seat))
    log("the back seat of bus 41 was at x %.2f y %.2f z %.2f; the shelf there %s" % (p[0], p[1], p[2], floor(p[0], p[1], -50.0, -66.0)))
    far = []
    for z in (-4.0, -12.0, -24.0, -40.0, -56.0):
        for y in (-10.0, 0.0, 10.0):
            q, n = ray((6.0, 0.3 * y, z), (120.0, 5.0 * y, z))
            far.append("%.0f" % math.hypot(q[0], q[1]) if q is not None else "-")
    log("the other side is so far away: %s" % " ".join(far))
    for a in eas.get_all_level_actors():
        n = a.get_actor_label()
        if n in ("MasterPoint", "Captain", "Moss", "Crew_Pump", "Crew_Cordon", "Anchor_Lamp", "Anchor_Eye_FR", "TD_Morning", "TD_Rope", "MorningSun") or n.startswith(("Bus41_Ledge", "Cordon_")):
            log("%s (%s) at %s, folder %s" % (n, a.get_class().get_name(), tuple(round(v, 2) for v in local(a.get_actor_location())), a.get_folder_path()))


def main():
    what = os.environ.get("TD_FIRST", "level").split(",")
    for M in (E, K, B, S, C, S.B):
        M.TAG = TAG
        M.LEVEL = FROM if "measure" in what else LEVEL
    E.MARK = "TD_M51"
    try:
        if "measure" in what:
            measure()
            return
        if "level" in what:
            level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        if "light" in what:
            K.morning(LOOK)
        if "level" in what or "stand" in what:
            stand()
        log("saved %s" % les.save_current_level())
        if "sky" in what:                                                                    # the sky's material anew, in the same start of the editor
            os.environ["TD_SKY_NO_RUN"] = "1"
            import td_ue_sky_overcast
            td_ue_sky_overcast.renew()
            log("the sky is new")
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_FIRST_NO_RUN") != "1":
    main()