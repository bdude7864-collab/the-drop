"""THE DROP - mission 4.6, first place: L_M4_Hearing, the cellar of 3.7 (td_ue_story37.py), nine days after they have come up. Mr Lyle has put four numbered sheets on the table.

  q.ue("unreal/Python/td_ue_day_cellar.py", tag="[TD day cellar]", who="lead", level=True, env={"TD_DAY": "level"}, timeout=1200)

TD_DAY: level (the default) makes the level anew; stand: only what stands in it. Places are metres in the frame of 3.1 (unreal/Setup/SPEC_M46_Daylight.md).
"""
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_STORY37_NO_RUN"] = "1"
import td_ue_story37 as N  # noqa: E402

B, F, L, S, C, E, V, R = N.B, N.F, N.L, N.S, N.C, N.E, N.V, N.R
eal, eas, les, mel, tools = N.eal, N.eas, N.les, N.mel, N.tools
TAG = "[TD day cellar]"
LEVEL = "/Game/TheDrop/Maps/L_M4_Hearing"
for M in (F, S, E, S.B, C, L.U, L, B, B.W, N):
    M.TAG = TAG
for M in (F, E, S.B, C, S, L.U, L, B, N):
    M.LEVEL = LEVEL
E.MARK = "TD_M46"
at, spot, piece, PLAY, TOP, P = N.at, N.spot, N.piece, N.PLAY, N.TOP, N.P
DAY, OWN = P + "Day46", P + "Day46/Materials"
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "export", "day46"))
CHARS = "/Game/TheDrop/Characters/"


def log(m):
    unreal.log("%s %s" % (TAG, m))


def there(path):
    return eal.load_asset(path) if eal.does_asset_exist(path) else None


def pictures():
    """The sheets and the print, out of export/day46."""
    done = 0
    for n in ("No1", "No2", "No3", "No4", "Drive"):
        src, name = os.path.join(SRC, "T_Day46_%s.png" % n), "T_Day46_%s" % n
        if not os.path.exists(src):
            continue
        path, st = DAY + "/Textures/" + name, os.stat(src)
        stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
        if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
            continue
        task = unreal.AssetImportTask()
        for k, v in dict(filename=src, destination_path=DAY + "/Textures", destination_name=name, replace_existing=True, automated=True, save=False).items():
            task.set_editor_property(k, v)
        tools.import_asset_tasks([task])
        eal.set_metadata_tag(eal.load_asset(path), "TD_SourceStamp", stamp)
        eal.save_asset(path)
        done += 1
    log("%d pictures are new" % done)


def wears(name, texture):
    path = OWN + "/MI_Day46_" + name
    mi = there(path) or tools.create_asset("MI_Day46_" + name, OWN, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, eal.load_asset("/Game/TheDrop/Papers/M_TD_Paper"))
    t = there(texture)
    if t is not None:
        mel.set_material_instance_texture_parameter_value(mi, "Paper", t)
    else:
        B.MISSING.add(texture.rsplit("/", 1)[-1])
    eal.save_loaded_asset(mi)
    return mi


def paper(label, x, y, yaw, look, lift=0.002, scale=1.0):
    a = C.piece("/Game/TheDrop/Papers/SM_TD_Paper", label, at(x, y, TOP + lift), R(roll=0.0, pitch=0.0, yaw=yaw), B.THINGS, collide=False, loose=True, scale=scale)
    a.static_mesh_component.set_material(0, look)
    return a


def comes(label, who, base, x, y, yaw, name, idle="Idle", helmet=None):
    """Somebody with a face of his own and the clothes of base."""
    human, d = CHARS + "MetaHumans/Built/%s/BP_%s" % (who, who), CHARS + base + "/Kit/"
    if not eal.does_asset_exist(human) or there(d + "SKM_%s_Kit" % base) is None:
        B.MISSING.add(who)
        return None
    E.OUTFIT[label] = dict(kit=d + "SKM_%s_Kit" % base, idle=d + "AS_TD_%s_%s" % (base, idle))
    q = at(x, y, 0.9)
    a = E.put(unreal.TDPerson, label, q, (0.0, 0.0, yaw), "Door/People")
    E.props(a, human=unreal.load_object(None, "%s.BP_%s_C" % (human, who)), kit=there(d + "SKM_%s_Kit" % base), idle=there(d + "AS_TD_%s_%s" % (base, idle)), person_name=name, talk_first="None", faces_player=False)
    if helmet is not None and there(helmet) is not None:
        E.props(a, helmet=there(helmet))
    return a


def stand():
    for a in eas.get_all_level_actors():
        if (E.mine(a) or "TD_M31" in [str(t) for t in a.tags]) and str(a.get_folder_path()).split("/")[0] in ("Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    B.W.MOVED.clear()
    pictures()
    E.put(unreal.PlayerStart, "Start_46", at(2.55, -2.75, 1.0), (0.0, 0.0, -90.0), PLAY)
    N.crypt()
    who = N.people()
    # the two who were not there the last time, and nobody with a camera
    for label in ("Hana", "Moss", "Ruiz", "Lena", "Priya", "Theo"):
        a = who.get(label)
        if a is None:
            continue
        if label == "Hana":
            eas.destroy_actor(a)
            who.pop(label)
            continue
        x, y, yaw = {"Moss": (-0.15, -2.55, -28.0), "Ruiz": (5.05, -2.35, -160.0), "Lena": (1.30, -2.10, -62.0), "Priya": (3.55, -2.05, -102.0), "Theo": (0.45, -1.85, -48.0)}[label]
        q = at(x, y, 0.0)
        a.set_actor_location_and_rotation(V(q[0], q[1], a.get_actor_location().z), R(roll=0.0, pitch=0.0, yaw=yaw), False, False)
        E.props(a, faces_player=False)
    if who.get("Theo") is not None and there(N.CAVE + "AS_TD_Theo_Crutches"):
        N.crutches(who["Theo"])
    lyle = comes("Lyle", "Lyle", "Lyle", 0.72, -3.55, -8.0, "Mr Lyle")
    boss = comes("Carrick", "Carrick", "Carrick", 4.55, -3.35, 176.0, "Owen Carrick")

    places = (1.62, 2.24, 2.86, 3.52)
    page, drive = wears("Page", "/Game/TheDrop/Papers/Textures/T_TD_Paper_P07"), wears("Drive", DAY + "/Textures/T_Day46_Drive")
    for i, x in enumerate(places):
        paper("Sheet_%d" % (i + 1), x, -4.02, (2.0, -1.5, 1.0, -2.5)[i], wears("No%d" % (i + 1), DAY + "/Textures/T_Day46_No%d" % (i + 1)))
    core = N.thing(N.NEW + "Core", "Proof_Ring", (places[1], -3.78, TOP), (0.112, 0.026, 0.026), N.PAPER, yaw=9.0, lift=0.039)
    core.set_actor_scale3d(V(3.0, 3.0, 3.0))                            # the long one, from the far camp; the one in 3.7 was a finger of it
    box_path = P + "Lake43/SM_Lake43_Box_Open"
    box = piece(P + "Lake43/SM_Lake43_", "Box_Open", "Proof_Record", (places[3], -3.80, TOP), yaw=-90.0, collide=False, loose=True, stand_in=(((0.23, 0.16, 0.05), (0.0, 0.0, 0.025), (190, 186, 150)), ((0.105, 0.070, 0.004), (0.0, 0.0, 0.053), (96, 104, 92))))
    if there(box_path) is not None:
        a = box.get_actor_location()
        box.set_actor_location(V(a.x, a.y, a.z + 0.4), False, False)
        # its wheel, its button and its card are pieces of their own; they come and go with it
        frame = box.get_actor_transform()
        for n, x, y, z in (("Wheel", 1.20, 7.55, -0.20), ("Button", -2.70, 6.50, 0.0), ("Card", -4.60, -1.40, -0.50)):
            if there(P + "Lake43/SM_Lake43_" + n) is not None:
                q = unreal.MathLibrary.transform_location(frame, V(x, y, z))
                b = C.piece(P + "Lake43/SM_Lake43_" + n, "Proof_Record_" + n, (q.x, q.y, q.z), box.get_actor_rotation(), B.THINGS, collide=False, loose=True)
                b.attach_to_actor(box, "", unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    proofs = [paper("Proof_Page", places[0] + 0.02, -3.80, -4.0, page, lift=0.006), core, paper("Proof_Plate", places[2] - 0.02, -3.80, 3.0, drive, lift=0.006), box]
    spots = []
    for i, (n, x) in enumerate(zip(("the inspector's page", "the core", "the film from his van", "the lunch box"), places)):
        spots.append(spot("Proof_%d" % (i + 1), n, "Put down", (x, -3.84, TOP + 0.05), 0.35, (24.0, 26.0, 9.0)))
    m = E.put(unreal.TDMissionDaylight, "Mission_46", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, edge=False, next_place="/Game/TheDrop/Maps/L_M4_Daylight", others=[a for k, a in who.items()], proof_spots=spots, proofs=proofs, stairs_at=V(6.0, -1.6, 0.0))
    for k, a in dict(lyle=lyle, carrick=boss, glass_look=there(P + "Lake43/M_Lake43_Glass")).items():
        if a is not None:
            E.props(m, **{k: a})
    log("mission placed: %s, Lyle %s, Carrick %s, box %s; stand-ins for: %s" % (", ".join(sorted(who)), "there" if lyle else "missing", "there" if boss else "missing", "there" if there(box_path) else "a stand-in", ", ".join(sorted(B.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_DAY", "level").split(","):
            F.level()
        elif not les.load_level(LEVEL):
            raise RuntimeError("could not load " + LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_DAY_NO_RUN") != "1":
    main()
