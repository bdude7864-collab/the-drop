"""THE DROP - mission 3.2 "Night Work": L_M3_NightWork, the level at the foot of the back door and the shelf in the wall of the hole, 108 m under the rim.

  q.ue("unreal/Python/td_ue_nightwork.py", tag="[TD nightwork]", who="lead", level=True, env={"TD_NIGHT": "level"}, timeout=1200)

TD_NIGHT: level (the default) saves the river's level under the new name, takes everything out but what every night level needs, and places the mission; stand: only the mission's own things.
Places are metres in the mission's frame: where the level comes out into the hole, on the shelf's floor; the hole towards +y, z up. The shelf runs along a circle of 60 m round (0, 60):
on(s, out, up) is a place s metres along it and so far out from the foot of the wall (unreal/Setup/SPEC_M32_NightWork.md).
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_RIVER_NO_RUN"] = "1"
import td_ue_river as W  # noqa: E402

F, L, S, C, E, V, R = W.F, W.L, W.S, W.C, W.E, W.V, W.R
eal, eas, les, mel, tools = W.eal, W.eas, W.les, W.mel, W.tools
TAG = "[TD nightwork]"
LEVEL = "/Game/TheDrop/Maps/L_M3_NightWork"
F.FROM = "/Game/TheDrop/Maps/L_M2_River"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M32"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
F.PLAY = S.PLAY = L.PLAY = PLAY = "Night/Play"
F.THINGS = S.THINGS = L.THINGS = THINGS = "Night/Things"
S.LIGHTS = L.LIGHTS = "Night/Lights"
P27, P32 = "/Game/TheDrop/Props/River27/SM_River27_", "/Game/TheDrop/Props/Night32/SM_Night32_"
ZERO, CUBE, MISSING, at, put, spot, log = F.ZERO, F.CUBE, F.MISSING, F.at, F.put, F.spot, F.log
ROCK, FLAG, OAK, IRON, GREY, TIN = (70, 64, 56), (58, 54, 48), (44, 32, 24), (70, 46, 34), (120, 122, 118), (150, 152, 150)
BENDS, REACH, WIDE = 60.0, 72.0, 1.75
UNDER, ROOF = (0.0, -30.0, 0.0), 2.1
GAP = (34.0, 37.5)
RIM, RIM_R = 108.0, 25.0


def on(s, out=0.0, up=0.0):
    a, r = s / BENDS, BENDS - out
    return (r * math.sin(a), BENDS - r * math.cos(a), up)


def faces(s):
    """Yaw of somebody who looks along the shelf there."""
    return math.degrees(s / BENDS)


def piece(of, name, label, p, **kw):
    F.P26 = of
    return put(name, label, p, **kw)


def along(s0, s1, step, size, out, up, colour):
    """Stand-in boxes along the shelf, for one mesh with its origin in the middle of the frame."""
    boxes, s = [], s0
    while s < s1 - 0.01:
        d = min(step, s1 - s)
        boxes.append(((d + 0.15,) + size, on(s + 0.5 * d, out, up), colour, faces(s + 0.5 * d)))
        s += d
    return boxes


def lay(name, label, boxes, collide=True):
    """One mesh of the helpers', or boxes that are turned along the circle."""
    path = P32 + name
    parts = [path + "_" + k for k in "ABCD" if eal.does_asset_exist(path + "_" + k)]
    if len(parts) == 4:
        for k in parts:
            C.piece(k, label + k[-2:], at(0.0, 0.0, 0.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, collide=collide)
        return None
    if eal.does_asset_exist(path):
        return C.piece(path, label, at(0.0, 0.0, 0.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, collide=collide)
    MISSING.add(name)
    for i, (size, p, colour, yaw) in enumerate(boxes):
        C.piece(CUBE, "%s_%d" % (label, i), at(*p), R(roll=0.0, pitch=0.0, yaw=yaw), THINGS, scale=size, mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % colour, colour, 0.8)}, collide=collide)
    return None


def rock():
    piece(P32, "Level", "Level", (0.0, 0.0, 0.0), stand_in=(((2.2, 62.0, 0.5), (0.0, -30.5, -0.25), FLAG), ((0.5, 61.0, 2.6), (-1.35, -31.0, 1.05), ROCK), ((0.5, 61.0, 2.6), (1.35, -31.0, 1.05), ROCK), ((3.0, 61.0, 0.5), (0.0, -31.0, ROOF + 0.25), ROCK),
        ((3.0, 0.5, 2.6), (0.0, -62.0, 1.05), ROCK), ((0.9, 0.7, 0.45), (0.55, -58.4, 0.22), OAK)))
    floor = along(-2.0, GAP[0], 3.0, (WIDE, 0.6), 0.5 * WIDE, -0.30, FLAG) + along(GAP[1], REACH + 2.0, 3.0, (WIDE, 0.6), 0.5 * WIDE, -0.30, FLAG) + along(GAP[0], GAP[1], 1.75, (0.42, 0.4), 0.16, -0.20, ROCK)
    wall = [b for b in along(-14.0, REACH + 14.0, 3.0, (1.0, 16.0), -0.55, 8.0, ROCK) if not (abs(b[1][0]) < 2.2 and b[1][1] < 0.6) and not on(REACH - 1.6)[0] < b[1][0] < on(REACH + 1.6)[0]]
    wall += along(-14.0, REACH + 14.0, 3.0, (1.0, 14.0), -0.55, -7.8, ROCK) + along(-14.0, REACH + 14.0, 6.0, (1.5, 16.0), -1.2, 24.0, ROCK)
    wall += [((3.6, 1.0, 13.6), on(0.0, -0.55, 9.2), ROCK, 0.0), ((3.6, 1.0, 13.6), on(REACH, -0.55, 9.2), ROCK, faces(REACH))]
    lay("Shelf", "Shelf", floor + wall)
    lay("Rails", "Rails", along(-2.0, REACH + 2.0, 3.0, (0.06, 0.09), 0.62, 0.05, IRON) + along(-2.0, REACH + 2.0, 3.0, (0.06, 0.09), 1.22, 0.05, IRON), collide=False)
    tub = "/Game/TheDrop/Props/Under24/SM_Under24_Tub"                  # the same firm built the tubs of the old street
    if eal.does_asset_exist(tub):
        C.piece(tub, "Tub", at(*on(16.05, 0.92, 0.10)), R(roll=0.0, pitch=0.0, yaw=faces(16.05)), THINGS)
    else:
        lay("Tub", "Tub", [((1.7, 0.80, 0.95), on(16.05, 1.02, 0.62), IRON, faces(16.05))])
    lay("Heading", "Heading", [((2.4, 12.0, 0.5), on(REACH, -6.4, -0.25), FLAG, faces(REACH)), ((0.5, 11.0, 2.6), tuple(a + b for a, b in zip(on(REACH, -6.4, 1.05), (-1.4 * math.cos(REACH / BENDS), -1.4 * math.sin(REACH / BENDS), 0.0))), ROCK, faces(REACH)),
        ((0.5, 11.0, 2.6), tuple(a + b for a, b in zip(on(REACH, -6.4, 1.05), (1.4 * math.cos(REACH / BENDS), 1.4 * math.sin(REACH / BENDS), 0.0))), ROCK, faces(REACH)), ((3.4, 11.0, 0.5), on(REACH, -6.4, 2.45), ROCK, faces(REACH)), ((3.4, 0.5, 2.6), on(REACH, -12.0, 1.05), (6, 6, 6), faces(REACH))])


def rim():
    """What stands on the edge, a hundred and eight metres up: one sees it against its own light."""
    dark = S.paint("M_Night_Rim", (16, 16, 18), 0.9)
    if eal.does_asset_exist(P32 + "Rim"):
        C.piece(P32 + "Rim", "Rim", at(0.0, 0.0, 0.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, collide=False)
    else:
        MISSING.add("Rim")
        for i in range(24):
            a = math.radians(15.0 * i)
            q = C.piece(CUBE, "Rim_%d" % i, at((RIM_R + 6.0) * math.sin(a), BENDS - (RIM_R + 6.0) * math.cos(a), RIM - 1.5), R(roll=0.0, pitch=0.0, yaw=15.0 * i), THINGS, scale=(8.6, 12.0, 3.0), mats={0: dark}, collide=False)
            q.static_mesh_component.set_cast_shadow(False)
    glow = E.glow_material("M_Night_LampFace", (236, 242, 255), 260.0)
    tower, whole = "/Game/TheDrop/Props/Rescue/SM_Rescue_LightTower", eal.does_asset_exist(P32 + "Rim")
    for i, deg in enumerate((168.0, 205.0, 100.0, 262.0)):
        a = math.radians(deg)
        x, y = (RIM_R + 1.5) * math.sin(a), BENDS - (RIM_R + 1.5) * math.cos(a)
        if eal.does_asset_exist(tower):
            C.piece(tower, "Tower_%d" % i, at(x, y, RIM), R(roll=0.0, pitch=0.0, yaw=90.0 + deg), THINGS, collide=False).static_mesh_component.set_cast_shadow(False)
        for name, size, p, paint in (("Mast", (0.16, 0.16, 7.0), (x, y, RIM + 3.5), dark), ("Face", (1.5, 0.20, 0.9), (x, y, RIM + 7.2), glow)):
            q = C.piece(CUBE, "Tower_%d_%s" % (i, name), at(*p), R(roll=0.0, pitch=0.0, yaw=deg), THINGS, scale=size, mats={0: paint}, collide=False)
            q.static_mesh_component.set_cast_shadow(False)
        # what they light is the hole's edge and the rain in it, not the wall down here
        S.lamp("Tower_Light_%d" % i, at(x * 0.96, BENDS + (y - BENDS) * 0.96, RIM + 6.5), 26000.0, 5200.0, 5200.0, cls=unreal.SpotLight, rot=(0.0, -58.0, 90.0 + deg), outer=62.0, size=30.0)
    for i, deg in enumerate(() if whole else (20.0, 335.0)):          # the edge's own mesh has them on it
        a = math.radians(deg)
        C.piece(CUBE, "Rig_%d" % i, at((RIM_R + 3.0) * math.sin(a), BENDS - (RIM_R + 3.0) * math.cos(a), RIM + 5.0), R(roll=0.0, pitch=0.0, yaw=deg), THINGS, scale=(1.6, 2.4, 10.0), mats={0: dark}, collide=False)
    # what all of it leaves over for the bottom: a fifth of a lux out of the rain and the haze over the hole, enough for eyes that have had half a minute
    g = E.put(unreal.DirectionalLight, "Rim_Glow", at(0.0, BENDS, RIM), (0.0, -83.0, -90.0), S.LIGHTS).get_component_by_class(unreal.DirectionalLightComponent)
    g.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=0.24, use_temperature=True, temperature=5600.0, light_source_angle=16.0, cast_shadows=True, atmosphere_sun_light=False, volumetric_scattering_intensity=0.0, dynamic_shadow_distance_movable_light=9000.0).items():
        try:
            g.set_editor_property(k, v)
        except Exception as e:  # noqa: a name that has changed must not stop the level
            unreal.log_warning("%s Rim_Glow.%s: %s" % (TAG, k, e))
    # the one that turns stands on the far side; at 137 m its light is 22 lx in a circle of seven metres
    s = E.put(unreal.SpotLight, "Turning_Lamp", at(0.0, BENDS + RIM_R, RIM + 6.0), (0.0, -52.0, -90.0), S.LIGHTS)
    c = s.spot_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=413000.0, use_temperature=True, temperature=5600.0, attenuation_radius=22000.0, inner_cone_angle=1.1, outer_cone_angle=2.1, source_radius=12.0, cast_shadows=True, volumetric_scattering_intensity=1.0).items():
        c.set_editor_property(k, v)
    return s


def camera():
    """Six arms, a lamp, and an eye that looks along +x."""
    body = piece(P32, "Drone", "Drone", on(40.0, 8.0, 6.0), loose=True, collide=False, stand_in=[((0.34, 0.26, 0.14), (0.0, 0.0, 0.0), (26, 27, 28)), ((0.08, 0.08, 0.08), (0.20, 0.0, -0.10), (10, 10, 12))] +
                 [((0.42, 0.025, 0.02), (0.36 * math.cos(math.radians(60.0 * i + 30.0)), 0.36 * math.sin(math.radians(60.0 * i + 30.0)), 0.03), (30, 30, 32)) for i in range(6)])
    p = body.get_actor_location()
    light = E.put(unreal.SpotLight, "Drone_Lamp", (p.x + 30.0, p.y, p.z - 9.0), (0.0, 0.0, 0.0), S.LIGHTS)
    lens = C.piece("/Engine/BasicShapes/Sphere", "Drone_Lens", (p.x + 26.0, p.y, p.z - 9.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.02, 0.05, 0.05), mats={0: E.glow_material("M_Night_Lens", (232, 240, 255), 2600.0)}, collide=False, loose=True)
    lens.static_mesh_component.set_cast_shadow(False)
    lens.attach_to_actor(body, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    c = light.spot_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=5000.0, use_temperature=True, temperature=6200.0, attenuation_radius=3600.0, inner_cone_angle=14.0, outer_cone_angle=26.0, source_radius=2.0, cast_shadows=True).items():
        c.set_editor_property(k, v)
    light.attach_to_actor(body, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    return body


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Night", "Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    rock()
    lamp = rim()
    eye = camera()
    priya = S.person("Priya", "Priya", at(0.35, -57.2, 0.0), -100.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
        priya.set_folder_path("Night/People")
    kit = "/Game/TheDrop/Characters/Carrick/Kit/"
    who = "Rigger" if eal.does_asset_exist("/Game/TheDrop/Characters/MetaHumans/Built/Rigger/BP_Rigger") else "Hale"
    own = "/Game/TheDrop/Characters/Rigger/Kit/"
    hangs = who == "Rigger" and eal.does_asset_exist(own + "AS_TD_Rigger_Hang")
    if eal.does_asset_exist(own + "SKM_Rigger_Kit"):
        E.OUTFIT["Rigger"] = dict(kit=own + "SKM_Rigger_Kit", idle=own + "AS_TD_Rigger_Hang")
    E.OUTFIT.setdefault(who, dict(kit=kit + "SKM_Carrick_Kit", idle=kit + "AS_TD_Carrick_Idle"))
    man = S.person("Man", who, at(*on(66.0, 3.0, 24.0)), faces(66.0) - 90.0, "Man on the rope")
    if man is not None:
        S.helmet(man, 160.0)
        man.set_folder_path("Night/People")
        sit = E.asset("/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_Sit")
        if hangs:
            E.props(man, idle=E.asset(own + "AS_TD_Rigger_Hang"))
        elif sit is not None:
            E.props(man, idle=sit)
    under = (UNDER[0], UNDER[1], ROOF)
    bit = piece(P32, "Bit", "Bit", under, loose=True, collide=False, stand_in=(((0.14, 0.14, 0.30), (0.0, 0.0, 0.15), (140, 136, 128)), ((0.09, 0.09, 2.4), (0.0, 0.0, 1.45), IRON)))
    slurry = piece(P32, "Slurry", "Slurry", UNDER, loose=True, collide=False, stand_in=(((0.10, 0.10, ROOF), (0.06, 0.05, 0.5 * ROOF), GREY), ((1.6, 1.3, 0.015), (0.0, 0.0, 0.008), GREY)))
    shine = E.put(unreal.SpotLight, "Shine", at(UNDER[0], UNDER[1], ROOF - 0.05), (0.0, -89.0, 0.0), S.LIGHTS)
    c = shine.spot_light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=26.0, use_temperature=True, temperature=5200.0, attenuation_radius=400.0, inner_cone_angle=1.0, outer_cone_angle=5.0, source_radius=5.0, volumetric_scattering_intensity=6.0).items():
        c.set_editor_property(k, v)
    numbers = []
    for n, d in ((9, -3.2), (10, -5.6)):
        p = tuple(a + b for a, b in zip(on(REACH, d, 1.5), (-1.12 * math.cos(REACH / BENDS), -1.12 * math.sin(REACH / BENDS), 0.0)))
        a = piece(P27, "Tag", "Tag_%02d" % n, p, yaw=faces(REACH), collide=False, loose=True, stand_in=(((0.004, 0.024, 0.024), (0.0, 0.0, 0.0), TIN),))
        a.static_mesh_component.set_default_custom_primitive_data_float(0, float(n))
        numbers.append(W.onto(a, p, faces(REACH)))
    g = on(REACH, -7.4, 0.0)
    piece(P32, "Gauge", "Gauge", g, yaw=faces(REACH) + 90.0, collide=False, loose=True, stand_in=(((0.30, 0.42, 0.26), (0.0, 0.0, 0.13), GREY), ((0.02, 0.16, 0.08), (0.16, 0.0, 0.18), (30, 60, 34)), ((0.012, 0.012, 0.9), (-0.10, 0.30, 0.45), (190, 90, 20))))
    box = (0.55, -58.4, 0.62)
    S.start("Start_32", at(-0.45, -58.7, 1.0), 90.0, PLAY)
    m = E.put(unreal.TDMissionNightWork, "Mission_32", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, priya=priya, man=man, man_hangs=hangs, tape_spot=spot("Tape", "round the left sleeve", "Black tape", box, 1.1, (26.0, 22.0, 16.0)), mud_spot=spot("Mud", "on her helmet", "Mud", (0.35, -57.2, 1.72), 1.4, (24.0, 24.0, 18.0)),
            bit=bit, slurry=slurry, shine=shine, under=V(*UNDER), roof=ROOF, bends=BENDS, reaches=REACH, lamp=lamp, eye=eye, numbers=numbers, gauge_spot=spot("Gauge", "a picture of it", "Take", (g[0], g[1], 0.24), 1.0, (26.0, 26.0, 18.0)))
    log("mission placed: Priya %s, man %s; stand-ins for: %s" % (priya is not None, man is not None, ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_NIGHT", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_NIGHT_NO_RUN") != "1":
    main()
