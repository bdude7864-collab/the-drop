"""THE DROP - mission 4.2 "The Sump": L_M4_Sump, the bank where the river goes under, the flooded passage behind it, and the water on the other side.

  q.ue("unreal/Python/td_ue_sump.py", tag="[TD sump]", who="lead", level=True, env={"TD_SUMP": "level"}, timeout=1200)

TD_SUMP: level (the default) makes the level anew; stand: only what stands in it. Places are metres in the mission's own frame (unreal/Setup/SPEC_M42_TheSump.md): the water's edge at Camp 5 is the
origin, x goes in, y to the right, the water stands at 0. The rock is td_ue_sump42_rock.py's, Lena's gear td_ue_sump42_dive.py's, the look of the water td_ue_sump_water.py's; what does not exist
yet is a plain stand-in.
"""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_SUPPLIES_NO_RUN"] = "1"
import td_ue_supplies as U  # noqa: E402

Y, B = U.Y, U.B
F, L, S, C, E, V, R, W = B.F, B.L, B.S, B.C, B.E, B.V, B.R, B.W
eal, eas, les, mel, tools = B.eal, B.eas, B.les, B.mel, B.tools
TAG = "[TD sump]"
LEVEL = "/Game/TheDrop/Maps/L_M4_Sump"
for M in (F, S, E, S.B, C, L.U, L, B, W, Y, U):
    M.TAG = TAG
E.MARK = "TD_M42"
for M in (F, E, S.B, C, S, L.U, L, B, Y, U):
    M.LEVEL = LEVEL
at, spot, log, piece, PLAY = B.at, B.spot, B.log, B.piece, B.PLAY
P = "/Game/TheDrop/Props/"
OWN, NEW, MATS = P + "Sump42/", P + "Sump42/SM_Sump42_", P + "Sump42/Materials/"
LENA = "/Game/TheDrop/Characters/Lena/"
GREY, WHITE, BLACK, STONE, YELLOW = (96, 100, 102), (196, 196, 190), (24, 24, 26), (112, 104, 88), (168, 128, 30)
EXIT = (116.5, 155.7)


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def new(name, label, p, stand_in=(), yaw=0.0, **kw):
    return piece(NEW, name, label, p, yaw=yaw, stand_in=stand_in, **kw)


def rock():
    n = 0
    for i in range(16):
        if there(NEW + "Rock_%02d" % i):
            C.piece(NEW + "Rock_%02d" % i, "Rock_%02d" % i, at(0.0, 0.0, 0.0), R(), "Door/Rock", collide=False)
            n += 1
    new("Bank", "Bank", (0.0, 0.0, 0.0), (((8.2, 7.0, 0.30), (-3.9, 0.9, -0.12), STONE), ((0.3, 7.4, 3.2), (-8.1, 0.9, 1.4), STONE), ((9.8, 0.3, 3.2), (-3.2, -2.75, 1.4), STONE), ((9.8, 0.3, 3.2), (-3.2, 4.4, 1.4), STONE),
                                          ((9.8, 7.4, 0.3), (-3.2, 0.9, 2.95), STONE), ((0.3, 7.4, 3.0), (1.75, 0.9, 1.45), STONE)))
    new("Shore", "Shore", (0.0, 0.0, 0.0), (), collide=False)
    log("%d pieces of the passage, bank %s, shore %s" % (n, "there" if there(NEW + "Bank") else "stand-in", "there" if there(NEW + "Shore") else "missing"))


def water():
    base = there("/Game/TheDrop/Props/Under26/Materials/M_Under26_Flood")
    for name, rough, p, size in (("Pool", 0.16, (1.0, 0.9, 0.0), (9.0, 8.0)), ("Lake", 0.02, (EXIT[0] + 17.4, EXIT[1] + 24.3, 0.0), (80.0, 80.0))):
        path = MATS + "MI_Sump42_" + name
        i = there(path) or tools.create_asset("MI_Sump42_" + name, MATS.rstrip("/"), unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, base)
        mel.set_material_instance_scalar_parameter_value(i, "Rough", rough)
        eal.save_loaded_asset(i, False)
        still = there(P + "Lake43/M_Lake43_Water") if name == "Lake" else None        # the lake of 4.3, once it exists
        a = C.piece("/Engine/BasicShapes/Plane", name, at(*p), R(), "Door/Water", scale=(size[0], size[1], 1.0), mats={0: still or i}, collide=False, loose=True)
        a.static_mesh_component.set_cast_shadow(False)


def camp():
    """Camp 5: three bags, a stove, and a lamp at the water's edge."""
    camp_ = P + "Camp/SM_TD_Camp_"
    for i, (x, y, yaw) in enumerate(((-6.6, -1.7, 24.0), (-6.1, -2.1, -40.0), (-5.6, -1.95, 80.0))):
        if there(camp_ + "KitBag"):
            C.piece(camp_ + "KitBag", "Bag_%d" % i, at(x, y, 0.0), R(yaw=yaw), "Door/Things", collide=True)
    if there(camp_ + "Stove"):
        C.piece(camp_ + "Stove", "Stove", at(-4.9, -1.75, 0.0), R(yaw=30.0), "Door/Things", collide=False)
    lamp = C.piece(camp_ + "Lantern", "Camp_Lamp", at(-0.45, -1.15, 0.14), R(yaw=70.0), "Door/Things", collide=False, loose=True) if there(camp_ + "Lantern") else \
        new("Lamp", "Camp_Lamp", (-0.45, -1.15, 0.14), (((0.12, 0.12, 0.22), (0.0, 0.0, 0.11), YELLOW),), loose=True, collide=False)
    lamp.static_mesh_component.set_cast_shadow(False)
    light = S.lamp("Camp_Light", at(-0.45, -1.15, 0.36), 420.0, 3000.0, 1400.0, size=4.0)
    return lamp, light


def people():
    dive = LENA + "Kit/SKM_Lena_Dive"
    if there(dive):
        E.OUTFIT["Lena"] = dict(kit=dive, idle=LENA + "Kit/AS_TD_Lena_Idle", hide=["Hair"])
    bank = S.person("Lena", "Lena", at(-1.55, 0.95, 0.06), -165.0, "Dr Lena Ward")
    # the same woman with everything on; the mission puts her where she swims
    wet = S.person("Diver", "Lena", at(-1.0, 3.6, -6.0), 0.0, "Dr Lena Ward")
    for a in (bank, wet):
        if a is not None:
            a.set_folder_path("Door/People")
    return bank, wet


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    W.MOVED.clear()
    E.put(unreal.PlayerStart, "Start_42", at(-5.2, -0.4, 1.35), (0.0, 0.0, 0.0), PLAY)
    rock()
    water()
    lamp, light = camp()
    bank, wet = people()
    slate = new("Slate", "Slate", (-6.0, 2.0, -5.0), (((0.004, 0.16, 0.11), (0.0, 0.0, 0.0), WHITE),), loose=True, collide=False)
    motes = C.piece(NEW + "Motes", "Motes", at(-4.0, 2.0, -5.0), R(), "Door/Water", collide=False, loose=True) if there(NEW + "Motes") else None
    if motes is not None:
        motes.static_mesh_component.set_cast_shadow(False)
        motes.static_mesh_component.set_editor_property("bounds_scale", 4.0)
    shrimps = [new("Shrimp", "Shrimp_%d" % i, (0.40 + 0.09 * i, -0.30 + 0.07 * ((i * 2) % 3), -0.27), (((0.011, 0.003, 0.003), (0.0, 0.0, 0.0), WHITE),), yaw=70.0 * i, loose=True, collide=False) for i in range(4)]
    m = E.put(unreal.TDMissionSump, "Mission_42", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, stone_spot=spot("Stone", "the flat stone", "Put the lamp on", (-0.45, -1.15, 0.22), 0.7, (20.0, 20.0, 12.0)), edge_spot=spot("Edge", "the water", "Kneel down at", (0.10, -0.25, 0.06), 0.4, (40.0, 40.0, 14.0)),
            water_spot=spot("Water", "her", "Follow", (0.55, -0.35, 0.04), 0.7, (55.0, 45.0, 16.0)), camp_lamp=lamp, camp_light=light, camp_candela=420.0, start_at=V(-5.2, -0.4, 0.42), edge_at=V(-0.55, -0.25, 0.05), slate=slate,
            shrimps=shrimps, water_look=there(MATS + "M_Sump42_Water"), old_string=there(MATS + "MI_Sump42_String_Old"), new_string=there(MATS + "MI_Sump42_String_New"))
    if motes is not None:
        E.props(m, motes=motes)
    if bank is not None:
        E.props(m, lena=bank)
    if wet is not None:
        E.props(m, diver=wet)
    loops = {k: there(LENA + "Anims/A_Lena_" + n) for k, n in (("fins", "Fins"), ("glides", "FinsStill"), ("trouble", "Trouble"), ("facing", "Facing"), ("floats", "Floats"), ("kneels", "KneelsBank"))}
    E.props(m, **{k: v for k, v in loops.items() if v is not None})
    log("mission placed: Lena %s, in the water %s, loops %s; stand-ins for: %s" % ("there" if bank else "missing", "there" if wet else "missing", ", ".join(k for k, v in loops.items() if v) or "none", ", ".join(sorted(B.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_SUMP", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_SUMP_NO_RUN") != "1":
    main()
