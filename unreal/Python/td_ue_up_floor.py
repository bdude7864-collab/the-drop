"""THE DROP - mission 4.5, first place: L_M4_WhiteFloor, the great room of 3.4 (td_ue_cathedral.py) on the day on which water comes over its sill.

  q.ue("unreal/Python/td_ue_up_floor.py", tag="[TD up floor]", who="lead", level=True, env={"TD_UP": "level"}, timeout=1200)

TD_UP: level (the default) makes the level anew; stand: only what stands in it. Places are metres in the frame of 3.4: the middle of the sill is the origin, the room lies towards +x, its floor at -140.
The rope hangs from the bolt in the pillar, where he put it in 3.4; the water comes over the sill on its other side (unreal/Setup/SPEC_M45_TheWayBackUp.md).
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_CATHEDRAL_NO_RUN"] = "1"
import td_ue_cathedral as D  # noqa: E402

F, L, S, C, E, V, R, W = D.F, D.L, D.S, D.C, D.E, D.V, D.R, D.W
TAG = "[TD up floor]"
LEVEL = "/Game/TheDrop/Maps/L_M4_WhiteFloor"
for M in (F, S, E, S.B, C, L.U, L, D, W):
    M.TAG = TAG
for M in (F, E, S.B, C, S, L.U, L, D, W):
    M.LEVEL = LEVEL
E.MARK = "TD_M45"
F.PLAY = S.PLAY = L.PLAY = D.PLAY = PLAY = "Up/Play"
F.THINGS = S.THINGS = L.THINGS = D.THINGS = THINGS = "Up/Things"
S.LIGHTS = L.LIGHTS = "Up/Lights"
at, spot, piece, log = D.at, D.spot, D.piece, D.log
eal, eas, les = D.eal, D.eas, D.les
FLOOR, P27, P34 = D.FLOOR, D.P27, D.P34
UP = "/Game/TheDrop/Props/Up45/"
PLANE = "/Engine/BasicShapes/Plane"
LENA = "/Game/TheDrop/Characters/Lena/"


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def first(*paths):
    """The first of them that exists."""
    return next((eal.load_asset(p) for p in paths if eal.does_asset_exist(p)), None)


def sheet(label, top, bottom, wide, turn, look, folder="Up/Water"):
    """A strip of falling water: from top to bottom (metres), so wide, turned round its own length."""
    a, b = V(*at(*top)), V(*at(*bottom))
    way = b - a
    side = V(math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0.0)
    mid = (a + b) * 0.5
    rot = unreal.MathLibrary.make_rot_from_xy(side, way)
    s = C.piece(PLANE, label, (mid.x, mid.y, mid.z), rot, folder, scale=(wide, way.length() / 100.0, 1.0), mats={0: look} if look is not None else None, collide=False, loose=True)
    s.static_mesh_component.set_cast_shadow(False)
    return s


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Up", "Cathedral", "River", "Flood"):
            eas.destroy_actor(a)
    D.rock()
    bolt = lambda label, p, yaw, tags=(): piece(P27, "Bolt", label, p, yaw=yaw, collide=False, loose=True, stand_in=(((0.05, 0.03, 0.05), (0.02, 0.0, 0.0), D.TIN),))
    bolt("Bolt_Back", (-0.55, -1.49, 1.30), 90.0)
    sill = bolt("Bolt_Sill", (-0.50, 1.49, 1.38), -90.0)
    last = D.on_rock(bolt("Bolt_Pillar", D.LAST, 0.0), D.LAST)
    fresh = D.on_rock(bolt("Bolt_New", (-0.35, 1.32, -13.86), 0.0), (-0.35, 1.32, -13.86))
    out = D.ON_PILLAR + 0.35                                          # what was measured from the first rough pillar
    for a in (sill, last):
        a.set_editor_property("tags", list(a.get_editor_property("tags")) + ["TD_Anchor", "rebelay"] if a is last else list(a.get_editor_property("tags")) + ["TD_Sill"])
    # a loop of tape round the pillar and down to the rope
    tape = S.paint("M_Low_Plain_%02x%02x%02x" % (150, 40, 34), (150, 40, 34), 0.9)
    if there("/Game/TheDrop/Props/Up45/SM_Up45_Sling"):
        sling = C.piece("/Game/TheDrop/Props/Up45/SM_Up45_Sling", "Sling", at(-0.30 + out, 1.1, -13.93), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, collide=False, loose=True)
    else:
        sling = C.piece(D.CUBE, "Sling", at(-0.32 + out, 1.1, -13.72), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.012, 0.95, 0.022), mats={0: tape}, collide=False, loose=True)
        for i, (y, z, roll) in enumerate(((1.02, -13.84, 62.0), (1.18, -13.84, -62.0))):
            leg = C.piece(D.CUBE, "Sling_%d" % i, at(-0.30 + out, y, z), R(roll=roll, pitch=0.0, yaw=0.0), THINGS, scale=(0.010, 0.30, 0.020), mats={0: tape}, collide=False, loose=True)
            D.tied_to(sling, leg)
    spot_bolt = spot("Bolt", "beside the one that turns", "Put a new one in", (-0.20 + out, 1.1, -14.0), 4.5, (16.0, 26.0, 26.0))

    # what comes over the sill on the other side of the rope, and leans out as it falls
    look = there(UP + "MI_Up45_Fall")
    falls = [sheet("Fall_%d" % i, (0.10 + 0.25 * i, -1.05 - 0.45 * i, -0.02), (3.0 + 0.7 * i, -3.9 + 0.7 * i, FLOOR + 0.2), 1.7 * (1.5 + 0.7 * i), turn, there(UP + "MI_Up45_Fall_%d" % i) or look) for i, turn in enumerate((86.0, 24.0, 141.0))]
    spray = []
    P28 = "/Game/TheDrop/Props/Pool28/SM_Pool28_"
    if there(P28 + "Spray"):
        for i, (x, y, yaw, s) in enumerate(((3.2, -3.4, 0.0, 1.5), (3.9, -2.9, 120.0, 1.1))):
            a = C.piece(P28 + "Spray", "Spray_%d" % i, at(x, y, FLOOR), R(roll=0.0, pitch=0.0, yaw=yaw), "Up/Water", scale=s, collide=False, loose=True)
            a.static_mesh_component.set_cast_shadow(False)
            spray.append(a)
    water = C.piece(PLANE, "Water", at(60.0, 0.0, FLOOR), R(roll=0.0, pitch=0.0, yaw=0.0), "Up/Water", scale=(230.0, 200.0, 1.0), mats={0: there(UP + "MI_Up45_Floor")} if there(UP + "MI_Up45_Floor") else None, collide=False, loose=True)
    water.static_mesh_component.set_cast_shadow(False)
    wade = E.put(unreal.TDWadeZone, "Wade", at(40.0, 0.0, FLOOR + 4.0), (0.0, 0.0, 0.0), "Up/Water")
    E.props(wade, trigger_half_extent=V(9000.0, 9000.0, 900.0), surface_z=at(0.0, 0.0, FLOOR)[2] - 1.0e5, max_depth=135.0)

    # what is left of the camp: they have taken what they could carry
    things = "/Game/TheDrop/Props/"
    for name, path, x, y, yaw in (("Sheet_A", P27 + "GroundSheet", 9.9, 5.3, 24.0), ("HaulBag", things + "Pool28/SM_Pool28_HaulBag", 6.9, 6.3, 60.0), ("SampleBox", things + "Pool28/SM_Pool28_SampleBox", 6.3, 5.2, 340.0), ("RopeBag", things + "Rescue/SM_Rescue_RopeBag_Red", 5.0, 5.7, 100.0)):
        D.other(path, name, (x, y, FLOOR + (0.02 if name == "Sheet_A" else 0.0)), yaw)
    star = C.piece("/Engine/BasicShapes/Sphere", "HerLamp", at(0.2, 1.1, FLOOR + 20.0), R(roll=0.0, pitch=0.0, yaw=0.0), THINGS, scale=(0.05, 0.05, 0.05), mats={0: E.glow_material("M_Edge_HeadLamp", (236, 242, 255), 400.0)}, collide=False, loose=True)
    star.static_mesh_component.set_cast_shadow(False)
    # on a rope she wears a harness over the same clothes
    E.OUTFIT["Lena"] = dict(kit=LENA + "Kit/SKM_Lena_Kit_Rope") if eal.does_asset_exist(LENA + "Kit/SKM_Lena_Kit_Rope") else {}
    lena = S.person("Lena", "Lena", at(0.3, 1.1, FLOOR + 0.2), 180.0, "Dr Lena Ward")
    if lena is not None:
        S.helmet(lena)
        E.props(lena, hidden_under_helmet=["Hair"], faces_player=False)
        lena.set_folder_path("Up/People")
    # hers when they are there; until then somebody else's, who hangs on a rope as well
    hang = "/Game/TheDrop/Characters/Rigger/Kit/AS_TD_Rigger_Hang"
    loops = dict(loop_climbs=first(LENA + "Kit/AS_TD_Lena_Climbs", hang), loop_hangs=first(LENA + "Kit/AS_TD_Lena_Hangs", hang), loop_stands=there(LENA + "Kit/AS_TD_Lena_Idle"))
    m = E.put(unreal.TDMissionUp, "Mission_45", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    # the ascender in her hand as long as she climbs, and at her side when she stands at the top
    kits = dict(kit_climbs=there(LENA + "Kit/SKM_Lena_Kit_Rope_Up"), kit_stands=there(LENA + "Kit/SKM_Lena_Kit_Rope"))
    E.props(m, **{k: v for k, v in kits.items() if v is not None})
    E.props(m, which=0, next_place="/Game/TheDrop/Maps/L_M4_OldStreet", star=star, water=water, wade=wade, falls=falls, spray=spray, sill_bolt=sill, bolt=last, new_bolt=fresh, sling=sling, bolt_spot=spot_bolt, floor_at=FLOOR,
            **{k: a for k, a in loops.items() if a is not None})
    if lena is not None:
        E.props(m, lena=lena)
    rope = there("/Game/TheDrop/Props/River27/Materials/MI_River27G_Rope") or there("/Game/TheDrop/Environment/Dalton/M_Flood_Rope")
    if rope is not None:
        E.props(m, rope_look=rope)
    S.start("Start_45", at(2.6, 2.4, FLOOR + 1.0), 200.0, PLAY)
    log("mission placed: Lena %s, %d falls (%s), %d sprays, rope %s; stand-ins for: %s" % ("there" if lena else "missing", len(falls), "with their look" if look else "without a look", len(spray), "there" if rope else "missing", ", ".join(sorted(D.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_UP", "level").split(","):
            F.level()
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
