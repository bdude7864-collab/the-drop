"""THE DROP - mission 2.8, first place: L_M2_Pool, where the river of 2.7 falls into a round pool and somebody's numbers end. Its rock is the river's (props of 2.7 and Pool28).

  q.ue("unreal/Python/td_ue_pool.py", tag="[TD pool]", who="lead", level=True, env={"TD_POOL": "level"}, timeout=1200)

TD_POOL: level (the default) saves L_M2_River under the new name, takes everything out but what every night level needs, and places the mission; stand: only the mission's own things.
Places are metres in the mission's frame: x downstream along the wall, y towards it, z up, 0 the water before it falls (unreal/Setup/SPEC_M28_LenasNotes.md).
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
TAG = "[TD pool]"
LEVEL = "/Game/TheDrop/Maps/L_M2_Pool"
F.FROM = "/Game/TheDrop/Maps/L_M2_River"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = TAG
E.MARK = "TD_M28"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = LEVEL
F.PLAY = S.PLAY = L.PLAY = PLAY = "Pool/Play"
F.THINGS = S.THINGS = L.THINGS = THINGS = "Pool/Things"
S.LIGHTS = L.LIGHTS = "Pool/Lights"
P27, P28 = "/Game/TheDrop/Props/River27/SM_River27_", "/Game/TheDrop/Props/Pool28/SM_Pool28_"
F.P26 = P28
ZERO, CUBE, MISSING, at, put, spot, log = F.ZERO, F.CUBE, F.MISSING, F.at, F.put, F.spot, F.log
ROCK, CLAY, WET, TIN, YELLOW = W.ROCK, W.CLAY, W.WET, W.TIN, W.YELLOW
MATS = "/Game/TheDrop/Props/Pool28/Materials"
RIVER = (-45.5, -9.8)                  # where the river's own water (from x -34.05 to 46.05, y -1.3 to 9.9) begins to lie here: it ends where it falls


def shared(name, label, p, **kw):
    """A piece of 2.7."""
    F.P26 = P27
    try:
        return put(name, label, p, **kw)
    finally:
        F.P26 = P28


def river():
    """The river's own water, its bed moved to where it lies here: between y -11 and 0."""
    name = "MI_Pool28_River"
    path = MATS + "/" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, W.river_material())
    mel.set_material_instance_vector_parameter_value(mi, "Origin", unreal.LinearColor(ZERO.x * 0.01 + RIVER[0], ZERO.y * 0.01 + RIVER[1], 0.0, 0.0))
    eal.save_loaded_asset(mi, False)
    return mi


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Pool", "River", "Flood"):
            eas.destroy_actor(a)
    E.put(unreal.PlayerStart, "Start_28", at(-13.2, 1.1, 2.5), (0.0, 0.0, 0.0), PLAY)
    priya = S.person("Priya", "Priya", at(-12.0, 1.6, 1.4), 160.0, "Dr Priya Shah")
    if priya is not None:
        S.helmet(priya)
        priya.set_folder_path("Pool/People")

    # the rock
    put("Ledge", "Ledge", (0.0, 0.0, 0.0), stand_in=(((15.0, 2.6, 0.5), (-7.5, 1.1, 1.15), CLAY), ((2.4, 1.0, 0.5), (-1.6, -0.7, 1.15), CLAY), ((15.0, 0.6, 12.0), (-7.5, 2.6, 6.0), ROCK), ((0.5, 3.0, 5.0), (-15.0, 1.0, 3.5), ROCK)))
    put("Wall", "Wall", (0.0, 0.0, 0.0), stand_in=[((13.0, 2.4, 30.0), (6.5, 1.2, 4.0), ROCK)] + [((1.35, 0.36, 0.22), (0.65 + 1.3 * i, -0.17, 1.29 + 0.6 * (0.65 + 1.3 * i) / 13.0), WET) for i in range(10)])
    put("LastLedge", "LastLedge", (0.0, 0.0, 0.0), stand_in=(((3.4, 2.4, 0.5), (14.6, 1.0, 1.75), CLAY), ((2.05, 0.6, 9.0), (14.0, 2.32, 6.5), ROCK), ((1.2, 0.6, 9.0), (15.95, 2.32, 6.5), ROCK), ((0.4, 0.6, 1.1), (15.2, 2.32, 2.55), ROCK),
        ((0.4, 0.6, 7.4), (15.2, 2.32, 7.3), ROCK), ((0.5, 0.25, 0.5), (15.2, 2.75, 3.3), WET), ((0.5, 3.0, 9.0), (16.5, 1.0, 6.5), ROCK), ((0.7, 0.5, 0.12), (14.6, 1.80, 2.98), ROCK)))
    put("Pool", "Pool", (0.0, 0.0, 0.0), stand_in=(((40.0, 0.6, 44.0), (-2.0, -13.6, 8.0), ROCK), ((0.6, 16.0, 44.0), (17.4, -6.0, 8.0), ROCK), ((40.0, 11.4, 0.6), (-20.0, -5.6, -1.2), WET), ((0.8, 11.4, 11.0), (-0.4, -5.6, -6.2), WET),
        ((40.0, 17.0, 0.6), (-2.0, -5.5, 30.0), ROCK), ((18.0, 14.0, 0.6), (8.5, -6.4, -14.0), WET)))

    # the water: the river, the fall, the pool
    face = shared("Water", "River", (RIVER[0], RIVER[1], 0.0), collide=False, loose=True, stand_in=(((40.0, 11.0, 0.01), (26.0, 4.3, -0.005), (30, 52, 50)),))
    face.static_mesh_component.set_cast_shadow(False)
    face.static_mesh_component.set_material(0, river())
    # a sheet that tears into strings, what boils under it, and what it throws up: each wears its own material (td_ue_pool28_fall.py)
    for name, label, z in (("FallWater", "Fall", 0.0), ("PoolWater", "Boil", -11.0), ("Spray", "Spray", 0.0)):
        put(name, label, (0.0, 0.0, z), collide=False, loose=True).static_mesh_component.set_cast_shadow(False)
    wade = E.put(unreal.TDWadeZone, "Wade", at(8.0, -6.0, -11.0), (0.0, 0.0, 0.0), "Pool/Water")
    E.props(wade, trigger_half_extent=V(900.0, 700.0, 300.0), surface_z=ZERO.z - 1100.0, max_depth=300.0)

    # what the fall throws up: the lamp finds that long before it finds the water
    for name, p, size, thick in (("Spray_Foot", (2.8, -5.6, -7.6), 1.35, 0.20), ("Spray_Lip", (1.6, -5.2, -1.0), 0.55, 0.11)):
        fog = E.put(unreal.LocalFogVolume, name, at(*p), folder="Pool/Water")
        fog.set_actor_scale3d(V(size, size, size))
        E.props(fog.get_component_by_class(unreal.LocalFogVolumeComponent), radial_fog_extinction=thick, height_fog_extinction=0.0, fog_phase_g=0.25, fog_albedo=unreal.LinearColor(0.86, 0.88, 0.90, 1.0))
    # her numbers, and what lies beside the last of them
    numbers = []
    for n, p, yaw in ((57, (-12.4, 2.28, 2.9), -90.0), (58, (-9.0, 2.28, 3.1), -90.0), (59, (-5.4, 2.28, 2.8), -90.0), (60, (-1.5, 2.28, 3.1), -90.0), (61, (14.15, 2.0, 3.6), -90.0)):
        a = shared("Tag", "Tag_%02d" % n, p, yaw=yaw, collide=False, loose=True, stand_in=(((0.004, 0.024, 0.024), (0.0, 0.0, 0.0), TIN),))
        a.static_mesh_component.set_cast_shadow(False)
        a.static_mesh_component.set_default_custom_primitive_data_float(0, float(n))
        numbers.append(W.onto(a, p, yaw))
    for i in range(9):
        x = 0.3 + 1.5 * i
        b = (x, -0.01, 1.4 + 0.6 * x / 13.0 + 1.32 + 0.09 * math.sin(5.0 * i))
        W.onto(shared("Bolt", "Bolt_%d" % i, b, yaw=-90.0, collide=False, loose=True, stand_in=(((0.06, 0.04, 0.08), (0.0, 0.0, 0.0), F.IRON),)), b, -90.0, 0.0)
    shared("Staff", "Staff", (-12.6, -0.52, -0.48), loose=True, collide=False, stand_in=(((0.04, 0.02, 2.0), (0.0, 0.0, 1.0), YELLOW),))
    bag = put("DryBag", "DryBag", (15.2, 2.16, 3.3), yaw=0.0, loose=True, collide=False, stand_in=(((0.24, 0.16, 0.06), (0.0, 0.0, 0.0), (190, 150, 30)),))
    pages = [put(n, n, (14.6, 1.75, 3.05), yaw=8.0, pitch=0.0, loose=True, collide=False, stand_in=(((0.15 * k, 0.105, 0.012), (0.0, 0.0, 0.0), c),)) for n, k, c in
             (("Notebook_Shut", 1, (170, 74, 24)), ("Notebook_1", 2, (196, 190, 172)), ("Notebook_2", 2, (190, 186, 172)), ("Notebook_3", 2, (194, 188, 176)))]

    sp = dict(
        staff_spot=spot("Staff", "the staff", "Read", (-12.55, -0.40, 1.45), 0.8, (30.0, 26.0, 50.0)),
        sling_spot=spot("Sling", "one sling", "Move", (0.3, -0.10, 2.7), 0.15, (14.0, 12.0, 10.0)),
        both_spot=spot("Both", "both slings at once", "Move", (0.3, -0.10, 2.4), 0.15, (14.0, 12.0, 9.0)),
        crack_spot=spot("Crack", "as deep as your arm is long", "Reach in", (15.2, 1.98, 3.3), 1.6, (18.0, 14.0, 18.0)),
        page_spot=spot("Page", "the page", "Turn", (14.78, 1.72, 3.08), 0.15, (8.0, 9.0, 5.0)),
        picture_spot=spot("Picture", "a picture of it", "Take", (14.55, 1.75, 3.08), 0.9, (11.0, 9.0, 5.0)))
    kit = "/Game/TheDrop/Characters/Priya/Kit/AS_TD_Priya_"
    rope = "/Game/TheDrop/Materials/M_TD_Rope"
    m = E.put(unreal.TDMissionNotes, "Mission_28", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, place=1, krab=eal.load_asset(P28 + "Krab") if eal.does_asset_exist(P28 + "Krab") else None, next_level="L_M2_Cut", priya=priya, her_stand=E.asset(kit + "Idle"), her_sit=E.asset(kit + "Sit"), numbers=numbers, dry_bag=bag, pages=pages, rope_paint=eal.load_asset(rope) if eal.does_asset_exist(rope) else S.paint("M_Flood_Rope", (150, 140, 120), 0.85), **sp)
    log("%d things laid on the rock, moved %.2f to %.2f m" % (len(W.MOVED), min(W.MOVED or [0.0]) / 100.0, max(W.MOVED or [0.0]) / 100.0))
    log("mission placed: Priya %s, %d numbers; stand-ins for: %s" % (priya is not None, len(numbers), ", ".join(sorted(MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_POOL", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_POOL_NO_RUN") != "1":
    main()
