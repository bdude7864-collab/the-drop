"""THE DROP - mission 4.4 "Storm": L_M4_Storm, the passage and the bank of 4.2 (td_ue_sump.py) with the river half a metre higher.

  q.ue("unreal/Python/td_ue_storm.py", tag="[TD storm]", who="lead", level=True, env={"TD_STORM": "level"}, timeout=1200)

TD_STORM: level (the default) makes the level anew; stand: only what stands in it. Places are metres in the mission's own frame, which is the one of 4.2: the old water's edge is the origin, x goes in.
The mission lifts the water. What he can take along lies in a row on the last dry gravel (unreal/Setup/SPEC_M44_Storm.md); what does not exist yet is a plain stand-in.
"""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_SUMP_NO_RUN"] = "1"
import td_ue_sump as D  # noqa: E402

F, L, S, C, E, V, R, W, B, U, Y = D.F, D.L, D.S, D.C, D.E, D.V, D.R, D.W, D.B, D.U, D.Y
TAG = "[TD storm]"
LEVEL = "/Game/TheDrop/Maps/L_M4_Storm"
for M in (F, S, E, S.B, C, L.U, L, B, W, Y, U, D):
    M.TAG = TAG
E.MARK = "TD_M44"
for M in (F, E, S.B, C, S, L.U, L, B, Y, U, D):
    M.LEVEL = LEVEL
at, spot, log, piece, PLAY, there = D.at, D.spot, D.log, D.piece, D.PLAY, D.there
eal, eas, les, mel = D.eal, D.eas, D.les, D.mel
P = "/Game/TheDrop/Props/"
OWN, NEW, S42 = P + "Storm44/", P + "Storm44/SM_Storm44_", P + "Sump42/Materials/"
RED, BLUE, BROWN, WHITE, BLACK, YELLOW = (150, 30, 24), (36, 60, 110), (96, 72, 44), D.WHITE, D.BLACK, D.YELLOW
FLOOD = 0.45


def new(name, label, p, stand_in=(), yaw=0.0, **kw):
    return piece(NEW, name, label, p, yaw=yaw, stand_in=stand_in, **kw)


def ground(x):
    """The gravel rises by 55 cm over eight metres."""
    return 0.55 * max(0.0, min(1.0, -x / 8.0))


def water():
    a = C.piece("/Engine/BasicShapes/Plane", "Flood", at(-1.4, 0.9, 0.0), R(), "Door/Water", scale=(16.0, 9.0, 1.0), mats={0: there(S42 + "MI_Sump42_Pool")}, collide=False, loose=True)
    lake = C.piece("/Engine/BasicShapes/Plane", "Lake", at(D.EXIT[0] + 17.4, D.EXIT[1] + 24.3, 0.0), R(), "Door/Water", scale=(80.0, 80.0, 1.0), mats={0: there(P + "Lake43/M_Lake43_Water") or there(S42 + "MI_Sump42_Lake")}, collide=False, loose=True)
    for x in (a, lake):
        x.static_mesh_component.set_cast_shadow(False)
    return a


# Where they lie, what they are made of so far, and what the hand reads. In the order of the rules.
THINGS = (
    ("Core", "the core with the ring in it", (-7.45, -0.62), 20.0, P + "Story37/SM_Story37_Core", (((0.34, 0.09, 0.09), (0.0, 0.0, 0.045), WHITE),)),
    ("Drill", "the drill, and six bolts", (-7.55, -0.08), 65.0, P + "Crypt31/SM_Crypt31_Drill", (((0.30, 0.10, 0.22), (0.0, 0.0, 0.05), RED),)),
    ("Bag", "the sleeping bag", (-7.50, 0.52), 100.0, NEW + "SleepingBag", (((0.36, 0.20, 0.20), (0.0, 0.0, 0.10), BLUE),)),
    ("Food", "a tin of flapjack", (-7.42, 1.02), -15.0, P + "Supplies41/SM_Supplies41_Tin", (((0.20, 0.14, 0.08), (0.0, 0.0, 0.04), YELLOW),)),
    ("Stove", "the stove", (-7.10, 1.42), 30.0, P + "Camp/SM_TD_Camp_Stove", (((0.18, 0.18, 0.12), (0.0, 0.0, 0.06), BLACK),)),
    ("Aid", "first aid", (-6.92, 0.88), 10.0, NEW + "Aid", (((0.20, 0.14, 0.09), (0.0, 0.0, 0.045), RED),)),
    ("Batteries", "batteries", (-6.95, 0.36), -35.0, NEW + "Batteries", (((0.13, 0.09, 0.05), (0.0, 0.0, 0.025), BLACK),)),
    ("Rope", "sixty metres of wet rope", (-6.90, -0.22), 0.0, P + "Permit/SM_Permit_Coil_60", (((0.44, 0.30, 0.12), (0.0, 0.0, 0.06), BROWN),)),
    ("Slate", "her slate", (-6.88, -0.78), 48.0, P + "Sump42/SM_Sump42_Slate", (((0.16, 0.11, 0.006), (0.0, 0.0, 0.003), WHITE),)),
)


def things():
    spots, meshes = [], []
    for name, said, (x, y), yaw, asset, stand_in in THINGS:
        z = ground(x)
        if there(asset):
            # the core of 3.7 was a finger of this one
            big = 3.0 if name == "Core" else 1.0
            a = C.piece(asset, "Thing_" + name, at(x, y, z + (0.039 if name == "Core" else 0.0)), R(yaw=yaw, pitch=-90.0 if name == "Slate" else 0.0), "Door/Things", collide=False, loose=True, scale=big)
        else:
            a = new(name, "Thing_" + name, (x, y, z), stand_in, yaw=yaw, loose=True, collide=False)
        meshes.append(a)
        spots.append(spot("Take_" + name, said, "Take or leave", (x, y, z + 0.08), 0.0, (17.0, 17.0, 13.0)))
    bag = C.piece(P + "Camp/SM_TD_Camp_KitBag", "Haversack", at(-6.35, 1.75, ground(-6.35)), R(yaw=140.0), "Door/Things", collide=False, loose=True) if there(P + "Camp/SM_TD_Camp_KitBag") else None
    return spots, meshes, bag


def stand():
    for a in eas.get_all_level_actors():
        if E.mine(a) and str(a.get_folder_path()).split("/")[0] in ("Door", "Lake", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    W.MOVED.clear()
    E.put(unreal.PlayerStart, "Start_44", at(D.EXIT[0], D.EXIT[1], 1.2), (0.0, 0.0, 0.0), PLAY)
    D.rock()
    flood = water()
    # the lamp still stands on its stone
    if there(P + "Camp/SM_TD_Camp_Lantern"):
        lamp = C.piece(P + "Camp/SM_TD_Camp_Lantern", "Camp_Lamp", at(-0.45, -1.15, 0.14), R(yaw=70.0), "Door/Things", collide=False)
        lamp.static_mesh_component.set_cast_shadow(False)
    light = S.lamp("Camp_Light", at(-0.45, -1.15, 0.36), 420.0, 3000.0, 1400.0, size=4.0)
    bags = []
    for i, (x, y, yaw) in enumerate(((-2.6, 1.3, 24.0), (-3.7, -1.2, -70.0))):
        if there(P + "Camp/SM_TD_Camp_KitBag"):
            bags.append(C.piece(P + "Camp/SM_TD_Camp_KitBag", "Afloat_%d" % i, at(x, y, FLOOD), R(yaw=yaw), "Door/Things", collide=False, loose=True))
    spots, meshes, bag = things()
    phone = (-7.86, -0.55, 1.28)
    new("Phone", "Phone", phone, (((0.10, 0.20, 0.26), (0.0, 0.0, 0.0), YELLOW),), collide=False)
    bank, wet = D.people()
    motes = C.piece(D.NEW + "Motes", "Motes", at(-4.0, 2.0, -5.0), R(), "Door/Water", collide=False, loose=True) if there(D.NEW + "Motes") else None
    if motes is not None:
        motes.static_mesh_component.set_cast_shadow(False)
        motes.static_mesh_component.set_editor_property("bounds_scale", 4.0)
    m = E.put(unreal.TDMissionStorm, "Mission_44", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, phone_spot=spot("Phone_Spot", "the telephone", "Answer", (phone[0] + 0.08, phone[1], phone[2]), 0.0, (16.0, 18.0, 22.0)),
            way_out=spot("Way_Out", "the way out", "Take", (-7.80, -1.60, 1.05), 0.5, (30.0, 45.0, 60.0)), thing_spots=spots, thing_meshes=meshes, afloat=bags, flood=[flood], camp_light=light, camp_candela=420.0,
            flood_at=FLOOD, flood_to=0.60, lamp_at=V(-0.45, -1.15, 0.30), comes_out_at=V(-5.9, -0.3, ground(-5.9) + 0.02), lena_at=V(-6.2, 1.05, ground(-6.2) + 0.02), lena_yaw=-60.0,
            water_look=there(S42 + "M_Sump42_Water"), old_string=there(S42 + "MI_Sump42_String_Old"), new_string=there(S42 + "MI_Sump42_String_New"), smudge_look=there(OWN + "M_Storm44_Smudge"), glow_look=there(OWN + "M_Storm44_Glow"))
    if bag is not None:
        E.props(m, haversack=bag)
    if motes is not None:
        E.props(m, motes=motes)
    if bank is not None:
        E.props(m, lena=bank)
    if wet is not None:
        E.props(m, diver=wet)
    floats = there(D.LENA + "Anims/A_Lena_Floats")
    if floats is not None:
        E.props(m, floats=floats)
    log("mission placed: Lena %s, in the water %s, %d things, %d bags afloat; stand-ins for: %s" % ("there" if bank else "missing", "there" if wet else "missing", len(meshes), len(bags), ", ".join(sorted(B.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_STORM", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


main()
