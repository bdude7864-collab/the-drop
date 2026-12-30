"""THE DROP - mission 4.5, second place: L_M4_OldStreet, the street under the street of 2.4 (td_ue_oldlowbank.py), which has become a river.

  q.ue("unreal/Python/td_ue_up_street.py", tag="[TD up street]", who="lead", level=True, env={"TD_UP": "level"}, timeout=1200)

TD_UP: level (the default) saves L_M2_OldLowBank under the new name, takes 2.4's mission out and puts this one in; stand: only this mission's things, again. Places are metres in the old street's
frame: along the houses, away from them, up; the rope comes down at the origin, the ginnel leaves the street at 26.15 and 24 steps go down from it to the yard at -4.6 (SPEC_M45_TheWayBackUp.md).
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_LOWBANK_NO_RUN"] = "1"
import td_ue_oldlowbank as K  # noqa: E402

S, C, E, V, R, U = K.S, K.C, K.E, K.V, K.R, K.U
eal, eas, les = K.eal, K.eas, K.les
TAG = "[TD up street]"
FROM, LEVEL = "/Game/TheDrop/Maps/L_M2_OldLowBank", "/Game/TheDrop/Maps/L_M4_OldStreet"
for M in (S, E, S.B, C, U, K):
    M.TAG = TAG
for M in (E, S.B, C, S, U, K):
    M.LEVEL = LEVEL
E.MARK = "TD_M45"
K.PLAY = S.PLAY = PLAY = "Up/Play"
K.THINGS = S.THINGS = THINGS = "Up/Things"
K.LIGHTS = S.LIGHTS = "Up/Lights"
low, log, YAW, DOWN, MOUTH, MISSING = K.low, K.log, K.YAW, K.DOWN, K.MOUTH, K.MISSING
UP, WATER, PLANE, CYLINDER = "/Game/TheDrop/Props/Up45/", "Up/Water", "/Engine/BasicShapes/Plane", "/Engine/BasicShapes/Cylinder"
LENA = "/Game/TheDrop/Characters/Lena/"
KEEP = unreal.AttachmentRule.KEEP_WORLD
STEPS, TOP, FOOT = 24, -8.4, -15.4


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def first(*paths):
    """The first of them that exists."""
    return next((eal.load_asset(p) for p in paths if eal.does_asset_exist(p)), None)


def tied(root, *more):
    for a in more:
        if root is not None and a is not None:
            a.attach_to_actor(root, "", KEEP, KEEP, KEEP, False)
    return root


def sheet(name):
    """One with corners enough for waves (td_ue_up_look.py makes them), or a plain one."""
    return UP + "SM_Up45_Sheet_" + name if there(UP + "SM_Up45_Sheet_" + name) else PLANE


def flat(label, s, q, u, long_, wide, look, pitch_to=None, on=PLANE):
    """A sheet of water, so long along the houses and so wide away from them. pitch_to: how high it lies at its end towards the yard."""
    rot = R(roll=0.0, pitch=0.0, yaw=YAW)
    if pitch_to is not None:
        rot = unreal.MathLibrary.make_rot_from_xy(K.ALONG, V(*low(0.0, wide, u - pitch_to)) - V(*low(0.0, 0.0, 0.0)))
        u = 0.5 * (u + pitch_to)
    a = C.piece(on, label, low(s, q, u), rot, WATER, scale=(long_, wide, 1.0), mats={0: look} if look is not None else None, collide=False, loose=True)
    a.static_mesh_component.set_cast_shadow(False)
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
        n, f = a.get_actor_label(), str(a.get_folder_path())
        if isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            continue
        # what was 2.4's to do: its mission, its places to press, the people, the planks over the ginnel, the lantern he carried
        if f.startswith(("LowBank/Play", "LowBank/People", "LowBank/Lights")) or n.startswith(("Nailed_", "Lantern", "Report_", "Boards_Floor", "Mouth_Shut", "Camp_Stove")):
            eas.destroy_actor(a)
            gone += 1
    log("%d actors of 2.4 out" % gone)


def floors():
    """What he stands on in the street: the boards by the houses hold, and those further out have gone down at their outer end."""
    out = []
    for label, q, u, wide, roll in (("Floor_In", -0.55, -0.10, 1.50, 0.0), ("Floor_Out", 0.86, -0.10 - 0.33, 1.52, 0.0)):
        a = C.piece(K.CUBE, label, low(15.8, q, u), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(42.0, wide, 0.2), collide=True)
        if label == "Floor_Out":
            # tilted about its inner edge, 0.6 m lower at the outer one
            a.set_actor_rotation(unreal.MathLibrary.make_rot_from_xy(K.ALONG, V(*low(0.0, 1.0, -0.42)) - V(*low(0.0, 0.0, 0.0))), False)
        out.append(a)
    # and nobody gets further than where the river has the street to itself
    out.append(C.piece(K.CUBE, "Wall_Out", low(15.8, 1.75, 1.0), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(42.0, 0.2, 3.0), collide=True))
    out.append(C.piece(K.CUBE, "Wall_Up", low(-0.9, 0.0, 1.0), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(0.2, 4.0, 3.0), collide=True))
    out.append(C.piece(K.CUBE, "Wall_Down", low(29.2, 0.0, 1.0), R(roll=0.0, pitch=0.0, yaw=YAW), PLAY, scale=(0.2, 4.0, 3.0), collide=True))
    for a in out:
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)


def cascade():
    """Down the steps and through the ginnel. Everything hangs on the first of them, which the mission lifts when a gulp comes."""
    tread, riser = there(UP + "MI_Up45_Steps"), there(UP + "MI_Up45_Riser")
    deep, high = (TOP - FOOT) / STEPS, -DOWN / STEPS
    root = flat("Steps_Water", MOUTH, 0.5 * (TOP - 1.4), 0.30, 1.32, TOP * -1.0 - 1.4, tread, pitch_to=0.10)
    for i in range(STEPS):
        q, u = TOP - deep * (i + 0.5), -high * (i + 1)
        tied(root, flat("Steps_Tread_%02d" % i, MOUTH, q, u + 0.075, 1.32, deep + 0.05, tread, pitch_to=u + 0.045))
        a = C.piece(PLANE, "Steps_Riser_%02d" % i, low(MOUTH, TOP - deep * i - 0.035, u + 0.5 * high + 0.06), unreal.MathLibrary.make_rot_from_xy(K.ALONG, V(*low(0.0, -0.22, -1.0)) - V(*low(0.0, 0.0, 0.0))), WATER, scale=(1.32, high + 0.06, 1.0),
                    mats={0: riser} if riser is not None else None, collide=False, loose=True)
        a.static_mesh_component.set_cast_shadow(False)
        tied(root, a)
    return root


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).startswith("Up/"):
            eas.destroy_actor(a)
    K.eye()
    floors()
    steps = cascade()
    # the gulp: it lies along the whole flight, under the steps until it comes
    a, b = V(*low(MOUTH, TOP + 0.9, 0.59)), V(*low(MOUTH, FOOT - 0.9, DOWN - 0.59))
    mid = (a + b) * 0.5
    gulp = C.piece(sheet("Gulp"), "Steps_Gulp", (mid.x, mid.y, mid.z), unreal.MathLibrary.make_rot_from_xy(K.ALONG, a - b), WATER, scale=(1.34, (b - a).length() / 100.0, 1.0), mats={0: there(UP + "MI_Up45_Gulp")} if there(UP + "MI_Up45_Gulp") else None, collide=False, loose=True)
    gulp.static_mesh_component.set_cast_shadow(False)
    street = flat("Water", 16.0, 3.2, 0.42, 52.0, 9.4, there(UP + "MI_Up45_Street"), on=sheet("Street"))
    yard = flat("YardWater", 26.0, -30.0, DOWN + 0.02, 26.0, 29.4, there(UP + "MI_Up45_Yard"), on=sheet("Yard"))
    zones = []
    for label, s, q, u, half in (("Wade", 14.0, 1.6, 0.6, (2400.0, 330.0, 260.0)), ("YardWade", 26.0, -30.0, DOWN + 0.6, (1300.0, 1460.0, 180.0))):
        z = E.put(unreal.TDWadeZone, label, low(s, q, u), (0.0, 0.0, YAW), WATER)
        E.props(z, trigger_half_extent=V(*half), surface_z=low(0.0, 0.0, u)[2] - 1.0e5, max_depth=150.0)
        zones.append(z)

    # what the street has been keeping
    P23, P24, P26 = "/Game/TheDrop/Props/Under23/SM_Under23_", "/Game/TheDrop/Props/Under24/SM_Under24_", "/Game/TheDrop/Props/Under26/SM_Under26_"
    afloat = []
    # how each of them lies in water: over its face so much, turned over so far. A chair floats on its side, a barrel lies, a pram goes down to its springs before the lining is wet through
    for i, (path, s, q, up, pitch, roll) in enumerate(((UP + "SM_Up45_Pram", 5.0, 0.30, -0.08, -9.0, 5.0), (P23 + "Plank_A", 11.0, 0.75, 0.015, 0.0, 0.0), (P24 + "Chair", 1.0, 0.55, -0.14, 6.0, 97.0), (P23 + "Plank_C", 18.0, -0.10, 0.012, 0.0, 0.0),
                                                      (P26 + "Barrel", -4.0, 0.85, 0.11, 90.0, 0.0), (P23 + "Plank_E", 8.0, 1.0, 0.02, 0.0, 0.0), (UP + "SM_Up45_Sign", 14.0, 0.10, 0.01, 0.0, 0.0))):
        if not there(path):
            MISSING.add(path.rsplit("/", 1)[-1])
            continue
        afloat.append(C.piece(path, "Afloat_%d" % i, low(s, q, 0.42 + up), unreal.MathLibrary.compose_rotators(R(roll=roll, pitch=pitch, yaw=0.0), R(roll=0.0, pitch=0.0, yaw=YAW + 40.0 * i)), THINGS, collide=False, loose=True))

    # Camp 2, as they left it, and what he puts the kettle on
    hook = low(MOUTH, -38.0, DOWN + 2.22)
    lantern = C.piece(S.CAMP + "Lantern", "Lantern", hook, R(roll=0.0, pitch=0.0, yaw=YAW), THINGS, collide=False, loose=True)
    lantern.static_mesh_component.set_cast_shadow(False)
    S.lamp("Lantern_Light", low(MOUTH, -38.0, DOWN + 2.35), 640.0, 3000.0, 1900.0, to=lantern, size=4.0)
    C.piece(S.CAMP + "Stove", "Camp_Stove", low(25.3, -41.85, DOWN + 0.18), R(roll=0.0, pitch=0.0, yaw=YAW + 40.0), THINGS, collide=False, loose=True)

    # whoever follows him needs a walk beside her idle: her own, or until then Dr Shah's
    hers = there(LENA + "Kit/AS_TD_Lena_Walk") is not None
    stands = there(LENA + "Kit/AS_TD_Lena_Idle") if hers else there("/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_Idle")
    # on a rope she wears a harness over the same clothes
    E.OUTFIT["Lena"] = dict(kit=LENA + "Kit/SKM_Lena_Kit_Rope") if eal.does_asset_exist(LENA + "Kit/SKM_Lena_Kit_Rope") else {}
    lena = S.person("Lena", "Lena", low(MOUTH - 1.75, -37.95, DOWN), YAW - 80.0, "Dr Lena Ward")
    if lena is not None:
        S.helmet(lena)
        E.props(lena, hidden_under_helmet=["Hair"], faces_player=False)
        if stands is not None:
            E.props(lena, idle=stands)
        lena.set_folder_path("Up/People")
    m = E.put(unreal.TDMissionUp, "Mission_45", low(0.0, 0.0), (0.0, 0.0, YAW), PLAY)
    E.props(m, which=1, next_place="/Game/TheDrop/Maps/L_M4_Rim", water=street, wade=zones[0], yard_water=yard, yard_wade=zones[1], falls=[steps], gulp=gulp, afloat=afloat, yard_at=DOWN, mouth_at=MOUTH, harmonium_at=V(28.95, -39.3, DOWN + 0.8))
    for k, a in (("loop_stands", stands), ("loop_sits", there(LENA + "Kit/AS_TD_Lena_Sit"))):
        if a is not None:
            E.props(m, **{k: a})
    if lena is not None:
        E.props(m, lena=lena)
    if there(LENA + "Kit/SKM_Lena_Kit_Rope") is not None:
        E.props(m, kit_stands=there(LENA + "Kit/SKM_Lena_Kit_Rope"))
    rope = there("/Game/TheDrop/Props/River27/Materials/MI_River27G_Rope") or there("/Game/TheDrop/Environment/Dalton/M_Flood_Rope")
    if rope is not None:
        E.props(m, rope_look=rope)
    S.start("Start_45", low(MOUTH + 0.35, -39.6, DOWN + 1.0), YAW + 150.0, PLAY)
    log("mission placed: Lena %s, %d things afloat, water %s; stand-ins for: %s" % ("there" if lena else "missing", len(afloat), "with its look" if there(UP + "MI_Up45_Street") else "without a look", ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_UP", "level").split(","):
            level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_UP_NO_RUN") != "1":
    main()
