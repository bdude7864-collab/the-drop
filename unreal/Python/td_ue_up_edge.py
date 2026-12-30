"""THE DROP - mission 4.5, third place: L_M4_Rim, the edge of 1.8 (td_ue_cordon.py) in the first light after the storm, with a fire engine, a hook, and everybody who has been waiting.

  q.ue("unreal/Python/td_ue_up_edge.py", tag="[TD up edge]", who="lead", level=True, env={"TD_UP": "level"}, timeout=1200)

TD_UP: level (the default) saves L_M1_Cordon under the new name, takes 1.8's mission out and puts this one in; stand: only this mission's things, again; light: only the light.
Places are metres in the mission's frame: the middle of the lip is the origin, x goes out into the hole, z up. The last bolt is where the wall is, nine metres down (SPEC_M45_TheWayBackUp.md).
"""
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
TAG = "[TD up edge]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M1_Cordon", "/Game/TheDrop/Maps/L_M4_Rim"
C = S.C
for M in (E, K, B, S, C, S.B):
    M.TAG = TAG
    M.LEVEL = LEVEL
E.MARK = "TD_M45"
S.PLAY = PLAY = "Up/Play"
S.THINGS = THINGS = "Up/Things"
S.LIGHTS = LIGHTS = "Up/Lights"
UP, CYLINDER, CUBE = "/Game/TheDrop/Props/Up45/", "/Engine/BasicShapes/Cylinder", "/Engine/BasicShapes/Cube"
CHARS, P = "/Game/TheDrop/Characters/", "/Game/TheDrop/Props/"
MISSING = set()
(ax, ay, az), (bx, by, bz) = E.LIP
_l = math.hypot(bx - ax, by - ay)
SIDE = ((bx - ax) / _l, (by - ay) / _l)                     # along the lip, to the right of whoever looks into the hole
OUT = (SIDE[1], -SIDE[0])                                   # into the hole
YAW = math.degrees(math.atan2(OUT[1], OUT[0]))
O = (0.5 * (ax + bx), 0.5 * (ay + by), 0.5 * (az + bz))
DOWN = 9.0
# After a storm: the rain has gone over, everything drips, and the sun is only just up behind the haze on the other side.
LOOK = dict(sun_at=-33.0, sun_up=5.0, lux=2.6, kelvin=4300.0, wide=6.0, sky=1.7, sky_colour=(206, 222, 255), fog=0.16, mist=0.30, glow=1.5, rain=0.10, wetness=0.95, puddles=0.85, gloom=0.80, ev_min=-1.5)


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def first(*paths):
    """The first of them that exists."""
    return next((eal.load_asset(p) for p in paths if eal.does_asset_exist(p)), None)


def at(x, y, z=0.0):
    return (O[0] + 100.0 * (x * OUT[0] + y * SIDE[0]), O[1] + 100.0 * (x * OUT[1] + y * SIDE[1]), O[2] + 100.0 * z)


def ground(x, y):
    """Metres over the origin: what really lies there, not the ground as it was once drawn. By the edge it has sunk, and by the wall there is a bed of earth."""
    p = at(x, y)
    z = (E.GROUND.z(p[0], p[1]) - O[2]) / 100.0
    p, n = K.hit(at(x, y, z + 1.0), at(x, y, z - 2.6))
    return (p.z - O[2]) / 100.0 if p is not None and n.z > 0.55 else z


def on(x, y):
    return at(x, y, ground(x, y))


def lip_at(y):
    """How far out the ground goes there (m), or None."""
    x = 2.4
    while x > -3.0:
        p, n = K.hit(at(x, y, 3.0), at(x, y, -2.2))
        if p is not None and n.z > 0.55:
            return x
        x -= 0.1
    return None


def settle():
    """Looks for the place where he can hang: a wall nine metres down that stands under the edge and not a room's width behind it, and nothing between there and the arm. The origin moves there."""
    global O
    best, tried = None, []
    for i in range(-22, 23):
        y = 0.5 * i
        lip = lip_at(y)
        if lip is None:
            continue
        for z in (-DOWN, -DOWN + 0.6, -DOWN - 0.6, -DOWN - 1.4):
            p, m = K.hit(at(lip + 7.0, y, z), at(lip - 5.0, y, z))
            if p is None:
                continue
            x = ((p.x - O[0]) * OUT[0] + (p.y - O[1]) * OUT[1]) / 100.0
            clear = all(K.hit(at(lip + 0.45, y + d, 2.6), at(max(x + 0.75, lip + 0.10), y + d, z - 1.6))[0] is None for d in (-0.25, 0.35, 0.9))
            back = lip - x
            score = abs(back + 0.05) + (0.0 if clear else 3.0) + 0.03 * abs(y) + 0.4 * abs(m.z) + 0.1 * abs(z + DOWN)
            tried.append((round(score, 2), y, round(back, 2), clear))
            if best is None or score < best[0]:
                best = (score, y, z, lip, x, p, m, clear)
            break
    if best is None:
        raise RuntimeError("no wall under the edge")
    _, y, z, lip, x, p, m, clear = best
    log("the edge at y %.1f, x %.1f: the wall stands %.2f m behind it at %.1f m, leaning %.2f, the way up is %s; the next best: %s" % (y, lip, lip - x, z, m.z, "free" if clear else "NOT free", sorted(tried)[1:4]))
    O = at(lip, y, 0.0)
    return p, m, z, x - lip


def level():
    if not les.load_level(FROM):
        raise RuntimeError("could not load " + FROM)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError("could not save " + LEVEL)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    keep, gone = ("TD_Morning", "TD_Rope"), 0
    for a in eas.get_all_level_actors():
        if not E.mine(a) or isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            continue
        n, f = a.get_actor_label(), str(a.get_folder_path())
        if n in keep:
            continue
        # 1.8's own: its mission and its places, the anchors in the wall, Carrick and the man from the council, and the master point, which would be the nearest thing to clip in to
        if f.startswith(("Cordon/Play", "Cordon/Party")) or n in ("Lyle", "Carrick", "MasterPoint", "Joyce", "MrOkafor", "Joyce_Chair", "PlayerStart_Cordon") or n.startswith("Okafor_Crate"):
            eas.destroy_actor(a)
            gone += 1
    log("%d actors of 1.8 out" % gone)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def puts(a, x, y, yaw):
    """Somebody who is in the level already goes and stands here."""
    if a is None:
        return None
    a.set_actor_location(V(*at(x, y, 60.0)), False, False)             # not in his own way
    p = on(x, y)
    E.props(a, way=[], faces_player=False, talk_first="None")
    a.set_actor_location_and_rotation(V(p[0], p[1], p[2] + 90.0), R(roll=0.0, pitch=0.0, yaw=YAW + yaw), False, False)
    return a


def comes(label, who, base, x, y, yaw, name, way="Idle", kit=None, idle=None, **kw):
    human = "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (who, who)
    d = CHARS + base + "/Kit/"
    body, loop = there(kit or d + "SKM_%s_Kit" % base), there(idle or d + "AS_TD_%s_%s" % (base, way))
    if not eal.does_asset_exist(human) or body is None:
        MISSING.add(who)
        return None
    p = on(x, y)
    a = E.put(unreal.TDPerson, label, (p[0], p[1], p[2] + 90.0), (0.0, 0.0, YAW + yaw), "Up/People")
    E.props(a, human=unreal.load_object(None, "%s.BP_%s_C" % (human, who)), kit=body, idle=loop, person_name=name, talk_first="None", faces_player=False, **kw)
    return a


def beam(label, a, b, thick, colour):
    """A bar from one place to another, metres in the mission's frame."""
    p, q = V(*at(*a)), V(*at(*b))
    mid, way = (p + q) * 0.5, q - p
    return C.piece(CUBE, label, (mid.x, mid.y, mid.z), unreal.MathLibrary.make_rot_from_x(way), THINGS, scale=(way.length() / 100.0, thick, thick), mats={0: S.paint("M_Low_Plain_%02x%02x%02x" % colour, colour, 0.55)}, collide=False)


def lantern_post(x, y):
    """The stub of scaffold tube the lamp of the first night hangs on; the lamp itself is at (x, y), 62 cm over the ground."""
    z = ground(x, y - 0.085)
    if there(UP + "SM_Up45_Lantern_Post"):
        return C.piece(UP + "SM_Up45_Lantern_Post", "Edge_Lantern_Post", at(x, y - 0.085, z), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False)
    return beam("Edge_Lantern_Post", (x, y - 0.04, z), (x, y - 0.04, z + 0.95), 0.05, (120, 104, 78))


def stand():
    everybody = {a.get_actor_label(): a for a in eas.get_all_level_actors() if E.mine(a)}
    for a in [a for a in eas.get_all_level_actors() if E.mine(a)]:                         # not from the list of names: two of the same name are two
        if str(a.get_folder_path()).startswith("Up/") or a.get_actor_label().startswith("Up_Beacon"):      # the beacon goes into the edge's own folder
            eas.destroy_actor(a)
    folk = {a.get_actor_label(): a for a in eas.get_all_level_actors() if isinstance(a, unreal.TDPerson)}
    # the wall nine metres down, and the bolt in it that still holds
    p, m, z, x_wall = settle()
    flat = V(m.x, m.y, 0.0)
    flat = flat * (1.0 / max(flat.length(), 0.01))
    bolt = C.piece("/Game/TheDrop/Props/River27/SM_River27_Bolt", "Bolt_Last", (p.x, p.y, p.z), unreal.MathLibrary.make_rot_from_x(flat), THINGS, collide=False, loose=True)
    # she hangs beside him, on the other half of it
    p2, m2 = K.hit(at(x_wall + 2.0, 0.95, z), at(x_wall - 2.0, 0.95, z))
    her_bolt, her_x = None, x_wall + 0.14
    if p2 is not None:
        f2 = V(m2.x, m2.y, 0.0)
        her_bolt = C.piece("/Game/TheDrop/Props/River27/SM_River27_Bolt", "Bolt_Hers", (p2.x, p2.y, p2.z), unreal.MathLibrary.make_rot_from_x(f2 * (1.0 / max(f2.length(), 0.01))), THINGS, collide=False, loose=True)
        her_x = ((p2.x - O[0]) * OUT[0] + (p2.y - O[1]) * OUT[1]) / 100.0 + 0.14
    # what is left of the rope over the bolt: an end that has been sawing at an edge all night
    end = C.piece(UP + "SM_Up45_RopeEnd", "Rope_End", at(x_wall + 0.15, 0.03, z - 0.03), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True) if there(UP + "SM_Up45_RopeEnd") else C.piece(CYLINDER, "Rope_End", at(x_wall + 0.16, 0.02, z - 0.35), R(roll=0.0, pitch=4.0, yaw=0.0), THINGS, scale=(0.011, 0.011, 0.62), mats={0: there(P + "River27/Materials/MI_River27G_Rope")} if there(P + "River27/Materials/MI_River27G_Rope") else None, collide=False, loose=True)
    end.static_mesh_component.set_cast_shadow(True)

    # the lamp they left on at the anchor, the first night
    lantern = C.piece(S.CAMP + "Lantern", "Edge_Lantern", at(-0.35, -0.62, ground(-0.35, -0.62) + 0.62), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True)
    lantern_post(-0.35, -0.62)
    lamp = E.put(unreal.PointLight, "Edge_Lantern_Light", at(-0.35, -0.62, ground(-0.35, -0.62) + 0.74), (0.0, 0.0, 0.0), LIGHTS)
    c = lamp.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=60.0, use_temperature=True, temperature=2700.0, attenuation_radius=1400.0, source_radius=3.0, cast_shadows=True, volumetric_scattering_intensity=1.5).items():
        c.set_editor_property(k, v)

    # the arm over the edge, the hook
    boom = C.piece(UP + "SM_Up45_Boom", "Boom", on(-4.6, 0.35), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=True) if there(UP + "SM_Up45_Boom") else None
    if boom is None:
        MISSING.add("SM_Up45_Boom")
        beam("Boom_Arm", (-5.6, 0.35, 1.9), (0.72, 0.35, 3.25), 0.16, (150, 30, 24))
        beam("Boom_Leg", (-4.9, 0.35, ground(-4.9, 0.35)), (-4.9, 0.35, 2.05), 0.22, (150, 30, 24))
        beam("Boom_Pulley", (0.55, 0.30, 3.10), (0.55, 0.40, 3.10), 0.14, (40, 40, 42))
    if there(UP + "SM_Up45_Hook"):
        hook = C.piece(UP + "SM_Up45_Hook", "Hook", at(0.55, 0.35, 2.4), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True)
    else:
        MISSING.add("SM_Up45_Hook")
        hook = C.piece(P + "Rescue/SM_Haul_Pulley", "Hook", at(0.55, 0.35, 2.4), R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True, scale=1.6)

    def spot(label, name, verb, place, hold, half):
        a = E.put(unreal.TDMissionSpot, "Spot_" + label, place, (0.0, 0.0, YAW), PLAY)
        E.props(a, spot_id=label, verb=verb, spot_name=name, hold_seconds=hold, box_half=V(*half))
        return a
    eye = (x_wall + 0.14, 0.0, z)
    hers = spot("Hook_Hers", "her harness", "Hook in", at(her_x + 0.30, 0.90, eye[2] - 0.90) if her_bolt is not None else at(eye[0] + 0.28, 0.72, eye[2] - 0.92), 1.4, (26.0, 30.0, 30.0))
    his = spot("Hook_His", "yourself", "Hook in", at(eye[0] + 0.62, 0.42, eye[2] - 0.62), 1.4, (24.0, 24.0, 28.0))

    # who is there
    ruiz = puts(folk.get("Captain"), -0.55, 1.00, 0.0)
    crew = [a for a in (folk.get("Crew_Pump"), folk.get("Crew_Cordon")) if a is not None]
    stands = there(CHARS + "Fire/Hale/AS_TD_Hale_Crew_Idle")
    for a, own in ((ruiz, "Ruiz/Kit/AS_TD_Ruiz_Leans"), (folk.get("Crew_Pump"), "Fire/Hale/AS_TD_Hale_Crew_Hauls"), (folk.get("Crew_Cordon"), "Fire/Hale/AS_TD_Hale_Crew_Hauls")):
        if a is not None and there(CHARS + own) is not None:
            E.props(a, idle=there(CHARS + own))
    puts(folk.get("Crew_Pump"), -1.55, -1.35, 39.0)                    # both look at the pulley: their lines go to the hook under it
    puts(folk.get("Crew_Cordon"), -2.5, 1.95, -27.7)
    moss = puts(folk.get("Moss"), -5.4, 2.3, -6.0)
    theo_kit = next((k for k in (CHARS + "Theo/Cave/SKM_TheoCrypt_Kit", CHARS + "Theo/Kit/SKM_TheoCrypt_Kit", CHARS + "Theo/Kit/SKM_Theo_Kit") if there(k)), None)
    theo = comes("Theo", "Theo", "Theo", -3.30, 1.72, -14.0, "Theo", kit=theo_kit, idle=(theo_kit.rsplit("/", 1)[0] + "/AS_TD_Theo_Crutches") if theo_kit else None)
    hana = comes("Hana", "Hana", "Hana", -4.2, -0.8, 8.0, "Hana Lee", way="Mic")
    behind = [comes("Joyce", "Joyce", "Joyce", -9.45, -0.62, 2.0, "Joyce", idle=CHARS + "Lena/Kit/AS_TD_Lena_Idle"), comes("Ana", "Ana", "Ana", -9.9, -1.5, 4.0, "Ana"), comes("Lyle", "Lyle", "Lyle", -10.2, 0.2, -3.0, "Mr Lyle"),
              comes("Priya", "Priya", "Priya", -5.0, 3.5, -20.0, "Dr Priya Shah", helmet=there(CHARS + "Priya/Kit/SM_Priya_Glasses"))]
    # the tape that they stand behind
    tape = "/Game/TheDrop/Props/Rescue/SM_Rescue_"
    for i in range(4):
        y = -4.6 + 2.4 * i
        C.piece(tape + "TapePost", "Tape_Post_%d" % i, on(-8.9, y), R(roll=0.0, pitch=0.0, yaw=YAW + 90.0), THINGS, collide=False)
    # on a rope she wears a harness over the same clothes
    E.OUTFIT["Lena"] = dict(kit=CHARS + "Lena/" + "Kit/SKM_Lena_Kit_Rope") if eal.does_asset_exist(CHARS + "Lena/" + "Kit/SKM_Lena_Kit_Rope") else {}
    lena = S.person("Lena", "Lena", at(eye[0] + 0.3, 0.9, eye[2] - 1.9), YAW + 180.0, "Dr Lena Ward")
    if lena is not None:
        S.helmet(lena)
        E.props(lena, hidden_under_helmet=["Hair"], faces_player=False)
        lena.set_folder_path("Up/People")
    held = []
    for n, path in (("Core", P + "Story37/SM_Story37_Core"), ("Slate", P + "Sump42/SM_Sump42_Slate"), ("Card", P + "Lake43/SM_Lake43_Card")):
        if there(path) is None:
            MISSING.add(n)
            path = CUBE
        held.append(C.piece(path, "Held_" + n, at(-2.0, 5.0, -3.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=0.1 if path == CUBE else 3.0 if n == "Core" else 1.0, collide=False, loose=True))
    # blue lights, seen before anything else
    p = on(-11.5, 3.0)
    E.beacon("Up_Beacon", (p[0], p[1], p[2] + 285.0), [(52, 104, 255), (52, 104, 255)], candela=2600.0, reach=5200.0)
    E.put(unreal.TDEmergencyLights, "TD_Beacons", (4700.0, 0.0, 300.0), folder=PLAY)
    m = E.put(unreal.TDMissionUp, "Mission_45", at(0.0, 0.0, 0.0), (0.0, 0.0, YAW), PLAY)
    put_down, she = (-2.3, -0.35), (-2.9, 0.75)
    E.props(m, which=2, last_bolt=bolt, hook=hook, hook_hers=hers, hook_his=his, anchor_lamp=lamp, held=held, cable_from=V(0.55, 0.35, 3.05), stands_at=V(put_down[0], put_down[1], ground(*put_down)), she_stands_at=V(she[0], she[1], ground(*she)))
    if there(CHARS + "Fire/Hale/AS_TD_Hale_Crew_Hauls") is not None:
        E.props(m, crew=crew)
        if stands is not None:
            E.props(m, crew_stands=stands)
        else:
            MISSING.add("AS_TD_Hale_Crew_Idle")
    rope_kit = there(CHARS + "Lena/Kit/SKM_Lena_Kit_Rope")
    for k, a in dict(lena=lena, ruiz=ruiz, hana=hana, her_bolt=her_bolt, kit_climbs=rope_kit, kit_stands=rope_kit).items():
        if a is not None:
            E.props(m, **{k: a})
    hang, kit = CHARS + "Rigger/Kit/AS_TD_Rigger_Hang", CHARS + "Lena/Kit/AS_TD_Lena_"
    for k, a in dict(loop_hangs=first(kit + "Hangs", hang), loop_climbs=first(kit + "Hoists", hang), loop_stands=first(kit + "Idle"), loop_holds=first(kit + "HoldsOut", kit + "Idle")).items():
        if a is not None:
            E.props(m, **{k: a})
    rope = there(P + "River27/Materials/MI_River27G_Rope")
    if rope is not None:
        E.props(m, rope_look=rope)
    # he begins on firm ground and is put at the bolt while it is black
    q = on(-3.0, 0.0)
    E.put(unreal.PlayerStart, "Start_45", (q[0], q[1], q[2] + 100.0), (0.0, 0.0, YAW), PLAY)
    log("mission placed: Lena %s, Ruiz %s, Moss %s, Theo %s, Hana %s, %d behind the tape; stand-ins for: %s" % tuple(["there" if a else "missing" for a in (lena, ruiz, moss, theo, hana)] + [len([a for a in behind if a]), ", ".join(sorted(MISSING)) or "nothing"]))


def main():
    what = os.environ.get("TD_UP", "level").split(",")
    try:
        if "level" in what:
            level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        if "level" in what or "light" in what:
            K.morning(LOOK)
        if "level" in what or "stand" in what:
            stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_UP_NO_RUN") != "1":
    main()
