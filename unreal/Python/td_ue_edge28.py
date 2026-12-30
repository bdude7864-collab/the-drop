"""THE DROP - mission 2.8, third place: L_M2_Edge, the torn edge of the car park (2.1's Rim Base) on the evening on which the hole is shut.

  q.ue("unreal/Python/td_ue_edge28.py", tag="[TD edge]", who="lead", level=True, env={"TD_EDGE28": "level"}, timeout=1200)

TD_EDGE28: level (the default) saves L_M2_Permit under the new name, takes 2.1's mission, its spots and its people out, and places this one; stand: only the mission's own things.
Places are metres in the car park's frame of td_ue_permit (x out over the hole, 0 the torn edge of deck C). The mission stands on a slab five metres under that edge.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_PERMIT_NO_RUN"] = "1"
import td_ue_permit as P  # noqa: E402

E, K, V, w = P.E, P.K, P.V, P.w
eal, eas, les = P.eal, P.eas, P.les
TAG = "[TD edge]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_Permit", "/Game/TheDrop/Maps/L_M2_Edge"
P.TAG = E.TAG = K.TAG = TAG
E.MARK = "TD_M28"
P.PLAY, P.THINGS, P.PEOPLE = "Edge/Play", "Edge/Things", "Edge/People"
P28 = "/Game/TheDrop/Props/Pool28/SM_Pool28_"
CUBE = "/Engine/BasicShapes/Cube"
GUARD = "Hale"                         # his face; he wears the firm's suit and vest, without the hat. Nobody has seen Hale without his helmet
E.OUTFIT["Hale"] = dict(kit="/Game/TheDrop/Characters/Carrick/Kit/SKM_Carrick_Kit", idle="/Game/TheDrop/Characters/Carrick/Kit/AS_TD_Carrick_Idle")
# four in the morning: no sun, and the only light over the hole is theirs
NIGHT = dict(P.DUSK, sun_up=28.0, lux=0.012, kelvin=7200.0, shafts=0.1, sky=0.045, sky_colour=(150, 172, 214), sky_mist=0.05, fog=0.030, mist=0.006, glow=0.004, ev_min=-2.6, rain=0.0)
DEPTH = -5.0                           # the top of the slab, under the deck
HOLE = ((7930.0 - P.AT[0]) / 100.0, (-3126.0 - P.AT[1]) / 100.0, 24.9)      # its middle in the car park's frame, and how far from there to the torn edge


def log(m):
    unreal.log("%s %s" % (TAG, m))


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL) or not les.load_level(LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    gone = 0
    for a in eas.get_all_level_actors():
        if a.get_class().get_name() in ("TDMissionPermit", "TDPerson", "TDMissionSpot", "PlayerStart"):
            eas.destroy_actor(a)
            gone += 1
    log("%d things of 2.1 out" % gone)


def free_place():
    """On the way from the torn edge to the hole's middle, 3.85 m out: the first place where a slab and two people have air round them (traced once, before anything of 2.8 stood there)."""
    d = (HOLE[0] / math.hypot(*HOLE[:2]), HOLE[1] / math.hypot(*HOLE[:2]))
    return (3.85 * d[0], 3.85 * d[1]), math.atan2(d[1], d[0])


SLAB, TURN = [0.0, 0.0], [0.0]


def on(x, y):
    """From the slab's own frame (x away from the wall) to the car park's."""
    c, q = math.cos(TURN[0]), math.sin(TURN[0])
    return SLAB[0] + x * c - y * q, SLAB[1] + x * q + y * c


def block(label, x, y, z, size, rgb, turn=0.0):
    a = P.thing(CUBE, label, *on(x, y), DEPTH + z, turn + math.degrees(TURN[0]), movable=True)
    a.set_actor_scale3d(V(*size))
    a.static_mesh_component.set_material(0, S_paint(rgb))
    return a


def S_paint(rgb):
    """A plain colour out of the engine's own material, for stand-ins."""
    name = "M_Edge_Plain_%02x%02x%02x" % rgb
    path = "/Game/TheDrop/Dev/" + name
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mel, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    m = tools.create_asset(name, "/Game/TheDrop/Dev", unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(*[(k / 255.0) ** 2.2 for k in rgb], 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 120)
    r.set_editor_property("r", 0.8)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def prop(name, label, x, y, z, turn, size, rgb):
    """A thing of 2.8's own, or a block of its size."""
    if eal.does_asset_exist(P28 + name):
        return P.thing(P28 + name, label, *on(x, y), DEPTH + z, turn + math.degrees(TURN[0]), collide=False, movable=True)
    P.MISSING.add(name)
    a = block(label, x, y, z + 0.5 * size[2], size, rgb, turn)
    a.static_mesh_component.set_collision_profile_name("NoCollision")
    return a


# until 28 December 2026 its things lay in the folder of 2.1, where nothing ever cleaned them: the plain block of the first run stood in the middle of the modelled slab
OWN = ("Slab", "Sock", "Box_Open", "In_The_Crack", "His_Helmet", "RimLamp_")


def stand():
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()).startswith("Edge/") or (str(a.get_folder_path()) == "Permit/Things" and a.get_actor_label().startswith(OWN)):
            eas.destroy_actor(a)
    (SLAB[0], SLAB[1]), TURN[0] = free_place()
    K.morning(NIGHT)
    deg, slab = math.degrees(TURN[0]), tuple(SLAB)
    E.put(unreal.PlayerStart, "Start_28", w(*on(0.35, 0.25), DEPTH + 1.0), (0.0, 0.0, P.YAW + deg + 180.0), P.PLAY)
    CONCRETE, STONE = (128, 124, 116), (92, 88, 82)
    if eal.does_asset_exist(P28 + "Slab"):
        P.thing(P28 + "Slab", "Slab", *on(0.0, 0.0), DEPTH, deg)
    else:
        for label, x, y, z, size, rgb, turn, own in (("Slab", 0.0, 0.0, -0.16, (2.2, 3.4, 0.32), CONCRETE, 4.0, "Floor"), ("Slab_Root", -2.3, 0.1, -0.45, (3.2, 2.7, 0.55), CONCRETE, 2.0, "Broken"),
                                                     ("Slab_Wall", -1.45, 0.0, 1.7, (0.6, 3.9, 3.9), STONE, -3.0, "Broken")):
            a, m = block(label, x, y, z, size, rgb, turn), E.asset("/Game/TheDrop/Environment/Garage/Materials/M_Garage_" + own)
            if m is not None:
                a.static_mesh_component.set_material(0, m)
    helmet = E.asset("/Game/TheDrop/Characters/Eli/Kit/SM_Eli_Helmet")      # his helmet lies there, while he thinks about its padding
    if helmet is not None:
        h = P.thing("/Game/TheDrop/Characters/Eli/Kit/SM_Eli_Helmet", "His_Helmet", *on(0.55, 0.85), DEPTH, 40.0 + deg, collide=False, movable=True)
        low = helmet.get_bounding_box()                               # it was made on his head: its middle is far over its origin
        mid = unreal.MathLibrary.get_forward_vector(h.get_actor_rotation()) * (0.5 * (low.min.x + low.max.x)) + unreal.MathLibrary.get_right_vector(h.get_actor_rotation()) * (0.5 * (low.min.y + low.max.y))
        h.set_actor_location(h.get_actor_location() - mid - V(0.0, 0.0, low.min.z), False, False)
    prop("Sock", "Sock", -1.10, 0.75, 1.30, 0.0, (0.10, 0.06, 0.30), (70, 74, 70))
    prop("SampleBox_Open", "Box_Open", 0.55, -0.95, 0.0, 200.0, (0.40, 0.30, 0.16), (150, 152, 150))
    crack = prop("Notebook_Shut", "In_The_Crack", -1.12, -0.65, 1.45, 90.0, (0.15, 0.03, 0.105), (170, 74, 24))
    priya = P.person("Priya", "Priya", *on(0.2, -0.75), 150.0 + deg, DEPTH, "Dr Priya Shah")
    # up there: places in the car park's own frame, on deck C
    top = lambda x, y, turn, label, who, name: P.person(label, who, x, y, turn, 0.0, name)      # noqa: E731
    lyle = top(-4.2, 0.25, 0.0, "Lyle", "Lyle", "Mr Lyle") or top(-4.2, 0.25, 0.0, "Lyle", "Gareth", "Mr Lyle")
    boss = top(-5.0, -1.15, 12.0, "Carrick", "Carrick", "Owen Carrick")
    guard = top(-3.7, 1.9, -35.0, "Guard", GUARD, "Guard")
    if boss is not None:
        E.props(boss, helmet=E.asset("/Game/TheDrop/Characters/Carrick/Kit/SM_Carrick_Hat"))
    top(-8.1, 2.6, -14.0, "Moss", "Moss", "Moss")
    # The lamps round the hole: the Fire Service's light towers (blender/td_fire_kit.py, smaller by an eighth, as if their masts were not quite up), four lamps each. The angle goes from the
    # car park round the hole. Every second one stands on the far side, where he sees it from the ramp under the edge of the ceiling when they go out one after another; between them stand the leaning block and the swings.
    lamps = []
    for i, a in enumerate((42.0, 118.0, -46.0, -138.0, 74.0, 140.0, -80.0, -172.0)):
        near = abs(a) < 60.0
        a = math.atan2(-HOLE[1], -HOLE[0]) + math.radians(a)
        x, y = HOLE[0] + (HOLE[2] + 3.4) * math.cos(a), HOLE[1] + (HOLE[2] + 3.4) * math.sin(a)
        foot, to = w(x, y), w(HOLE[0] - 4.0 * math.cos(a), HOLE[1] - 4.0 * math.sin(a), -14.0)
        z, turn = E.GROUND.z(foot[0], foot[1]), math.atan2(to[1] - foot[1], to[0] - foot[0])
        p = (foot[0] + 0.88 * 93.0 * math.cos(turn), foot[1] + 0.88 * 93.0 * math.sin(turn), z + 0.88 * 716.0)
        s = E.put(unreal.SpotLight, "RimLamp_%d" % (i + 1), p, folder=P.THINGS)
        s.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(V(*p), V(*to)), False)
        c = s.spot_light_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        K.setp(c, intensity_units=unreal.LightUnits.LUMENS, intensity=15000.0, use_temperature=True, temperature=4300.0, attenuation_radius=6500.0, inner_cone_angle=20.0, outer_cone_angle=42.0, cast_shadows=near, source_radius=18.0,
               volumetric_scattering_intensity=0.10)
        tower = E.mesh(E.RESCUE + "SM_Rescue_LightTower", "RimLamp_%d_Tower" % (i + 1), (foot[0], foot[1], z), math.degrees(turn), P.THINGS, scale=0.88)
        tower.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        E.lens_on(tower, "Scene")
        tower.attach_to_actor(s, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)      # the mission puts out the lenses of what hangs on a lamp
        log("tower %d at %.0f %.0f, ground %.0f" % (i + 1, foot[0], foot[1], z))
        lamps.append(s)
    spot = lambda label, x, y, z, verb, what, hold, half: P.spot(label, *on(x, y), DEPTH + z, verb, what, hold, half)      # noqa: E731
    hide = [spot("Helmet", 0.55, 0.85, 0.14, "Push it", "under the padding of the helmet", 1.4, (18.0, 18.0, 16.0)), spot("Sock", -1.0, 0.75, 1.15, "Push it", "into the wet sock", 1.4, (12.0, 10.0, 20.0)),
            spot("Case", 0.55, -0.95, 0.14, "Lay it", "in with the jars", 1.4, (24.0, 20.0, 16.0)), spot("Crack", -1.05, -0.65, 1.45, "Push it", "into the crack", 1.6, (14.0, 16.0, 14.0))]
    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    m = E.put(unreal.TDMissionNotes, "Mission_28", w(slab[0], slab[1], DEPTH), (0.0, 0.0, P.YAW), P.PLAY)
    there = lambda x, y: V(x - slab[0], y - slab[1], -DEPTH)      # noqa: E731
    E.props(m, place=3, priya=priya, her_stand=E.asset(kit + "Idle"), her_sit=E.asset(kit + "Sit"), hide_spots=hide, up_spot=spot("Up", -1.0, 0.05, 1.7, "Climb", "the last five metres", 1.0, (12.0, 14.0, 50.0)), the_crack=crack,
            lyle=lyle, carrick=boss, guard=guard, lamps=lamps, on_deck=there(-1.7, 0.1), her_on_deck=there(-2.0, 1.5), outside=there(-17.2, 0.0))
    log("mission placed: Priya %s, Lyle %s, Carrick %s, guard %s, %d lamps; stand-ins for: %s" % (priya is not None, lyle is not None, boss is not None, guard is not None, len(lamps), ", ".join(sorted(P.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_EDGE28", "level").split(","):
            level()
        else:
            les.load_level(LEVEL)
        E.LEVEL = K.B.LEVEL = P.LEVEL = LEVEL
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_EDGE28_NO_RUN") != "1":
    main()
