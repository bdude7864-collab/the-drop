"""THE DROP - mission 3.7 "The Story Breaks", first place: L_M3_StoryBreaks, the crypt of 3.1 on the next afternoon, with everything they have carried up lying on two tables.

  q.ue("unreal/Python/td_ue_story37.py", tag="[TD story37]", who="lead", level=True, env={"TD_STORY37": "level"}, timeout=1200)

TD_STORY37: level (the default) makes the level the way 3.1 does; stand: only what stands in it. Places are metres in the frame of 3.1 (unreal/Setup/SPEC_M37_TheStoryBreaks.md). Models of this
mission come from td_ue_story37_things.py; what does not exist yet is a plain stand-in of the right size.
"""
import math
import os
import sys
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.environ["TD_BACKDOOR_NO_RUN"] = "1"
import td_ue_backdoor as B  # noqa: E402

F, L, S, C, E, V, R = B.F, B.L, B.S, B.C, B.E, B.V, B.R
eal, eas, les, mel, tools = B.eal, B.eas, B.les, B.mel, B.tools
TAG = "[TD story37]"
LEVEL = "/Game/TheDrop/Maps/L_M3_StoryBreaks"
F.TAG = S.TAG = E.TAG = S.B.TAG = C.TAG = L.U.TAG = L.TAG = B.TAG = B.W.TAG = TAG
E.MARK = "TD_M37"
F.LEVEL = E.LEVEL = S.B.LEVEL = C.LEVEL = S.LEVEL = L.U.LEVEL = L.LEVEL = B.LEVEL = LEVEL
at, spot, log, piece, PLAY = B.at, B.spot, B.log, B.piece, B.PLAY
P, P27 = "/Game/TheDrop/Props/", B.P27
NEW, MATS = P + "Story37/SM_Story37_", P + "Story37/Materials"
CAVE, OWN = "/Game/TheDrop/Characters/Theo/Kit/", B.OWN
PAPER, STEEL, RED, YELLOW, DARK = (206, 200, 184), (132, 134, 136), (150, 30, 24), (170, 120, 16), (30, 30, 32)
TOP = 0.762                                       # the top of the tables


def thing(path, label, p, size, colour, yaw=0.0, pitch=0.0, lift=0.0):
    """One of the ten. A stand-in lies on the table as the thing itself will."""
    of, name = path.rsplit("_", 1) if not path.endswith("SlateToday") else (path[:-len("SlateToday") - 1], "SlateToday")
    a = piece(of + "_", name, label, (p[0], p[1], p[2] + lift), yaw=yaw, collide=False, loose=True, stand_in=((size, (0.0, 0.0, 0.5 * size[2]), colour),))
    if pitch and eal.does_asset_exist(path):
        a.set_actor_rotation(R(roll=0.0, pitch=pitch, yaw=a.get_actor_rotation().yaw), False)
    return a


def print_of(name, texture):
    """A sheet of the game's own paper with this on it."""
    path = MATS + "/MI_Story37_" + name
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Story37_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, eal.load_asset("/Game/TheDrop/Papers/M_TD_Paper"))
    t = eal.load_asset(texture) if eal.does_asset_exist(texture) else None
    if t is not None:
        mel.set_material_instance_texture_parameter_value(mi, "Paper", t)
    else:
        B.MISSING.add(texture.rsplit("/", 1)[-1])
    eal.save_loaded_asset(mi)
    return mi


def paper(label, p, yaw, texture):
    mesh = "/Game/TheDrop/Papers/SM_TD_Paper"
    a = C.piece(mesh, label, at(*p), R(roll=0.0, pitch=0.0, yaw=yaw), B.THINGS, collide=False, loose=True)
    a.static_mesh_component.set_material(0, print_of(label, texture))
    a.static_mesh_component.set_cast_shadow(True)
    return a


def crypt():
    B.crypt()
    # the lid has been shut again, nobody is going down today; daylight, what there is of it
    for a in eas.get_all_level_actors():
        n = a.get_actor_label()
        if n.startswith("Slit_"):
            a.get_component_by_class(unreal.LightComponent).set_intensity(620.0)
            a.get_component_by_class(unreal.LightComponent).set_editor_property("temperature", 7200.0)
        elif n in ("Paper", "Crowbar", "Carpet", "TombSling"):
            eas.destroy_actor(a)
    # a second lantern at the other end, so that one can read what lies on the table
    if eal.does_asset_exist(B.CRYPT + "Lamp"):
        again = piece(B.CRYPT, "Lamp", "Lamp_2", (-2.70, -0.19, 0.0), loose=True, collide=False)
        again.static_mesh_component.set_cast_shadow(False)
        again.static_mesh_component.set_default_custom_primitive_data_float(0, 2100.0)
        S.lamp("Table_Lamp", at(1.05, -4.14, 1.10), 780.0, 3700.0, 1300.0, to=again, size=6.0)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "Moss_Lamp":
            a.get_component_by_class(unreal.LightComponent).set_editor_property("temperature", 3500.0)
    piece(B.CRYPT, "Table", "Table_2", (-1.56, 0.03, 0.0) if eal.does_asset_exist(B.CRYPT + "Table") else (1.74, -3.87, 0.0),
          stand_in=(((1.5, 0.7, 0.04), (0.0, 0.0, 0.74), B.OAK), ((0.05, 0.6, 0.72), (-0.65, 0.0, 0.36), B.OAK), ((0.05, 0.6, 0.72), (0.65, 0.0, 0.36), B.OAK)))


def ten():
    """In the order of TD::Story::Thing."""
    z = TOP
    return [
        thing(P + "Pool28/SM_Pool28_Notebook_3", "Thing_Notebook", (2.72, -3.72, z), (0.21, 0.15, 0.015), YELLOW, yaw=90.0),
        paper("Thing_Slate", (2.74, -4.05, z + 0.002), -2.0, MATS.rsplit("/", 1)[0] + "/Textures/T_Story37_Slate"),
        paper("Thing_Gauge", (3.02, -4.03, z + 0.002), 4.0, MATS.rsplit("/", 1)[0] + "/Textures/T_Story37_Gauge"),
        thing(P + "Cordon/SM_Cordon_Bolt_Tag", "Thing_Bolt", (2.96, -3.72, z), (0.09, 0.04, 0.05), STEEL, yaw=70.0, lift=0.03),
        thing(NEW + "Core", "Thing_Core", (3.12, -3.70, z), (0.112, 0.026, 0.026), PAPER, yaw=14.0, lift=0.013),
        thing(NEW + "Letter", "Thing_Paper", (3.52, -3.75, z), (0.297, 0.21, 0.001), PAPER, yaw=-97.0, lift=0.002) if eal.does_asset_exist(NEW + "Letter") else
        paper("Thing_Paper", (3.52, -3.75, z + 0.002), -7.0, "/Game/TheDrop/Papers/Textures/T_TD_Paper_P01"),
        thing(NEW + "RopeEnd" if eal.does_asset_exist(NEW + "RopeEnd") else P + "Pool28/SM_Pool28_CutEnd", "Thing_Rope", (3.30, -3.70, z), (0.30, 0.011, 0.011), PAPER, yaw=22.0, lift=0.0055),
        thing(P + "Cathedral34/SM_Cathedral34_Drone", "Thing_Film", (3.90, -3.66, z), (0.24, 0.20, 0.07), DARK, yaw=205.0, lift=0.035),
        paper("Thing_Report", (3.28, -4.03, z + 0.002), -3.0, "/Game/TheDrop/Papers/Textures/T_TD_Paper_P07"),
        paper("Thing_Names", (3.53, -4.06, z + 0.002), 2.0, MATS.rsplit("/", 1)[0] + "/Textures/T_Story37_Names"),
    ]


def people():
    who = {}
    if eal.does_asset_exist(CAVE + "SKM_TheoCave_Kit"):
        # nobody stands at a table in his harness on the next afternoon
        E.OUTFIT["Theo"] = dict(kit=CAVE + ("SKM_TheoCrypt_Kit" if eal.does_asset_exist(CAVE + "SKM_TheoCrypt_Kit") else "SKM_TheoCave_Kit"), idle=CAVE + "AS_TD_Theo_Crutches")
    hers = "/Game/TheDrop/Characters/Hana/Kit/"
    if eal.does_asset_exist(hers + "SKM_Hana_Kit"):
        E.OUTFIT["Hana"] = dict(kit=hers + "SKM_Hana_Kit", idle=hers + "AS_TD_Hana_Idle")
    cast = [("Hana", "Hana" if eal.does_asset_exist("/Game/TheDrop/Characters/MetaHumans/Built/Hana/BP_Hana") and "Hana" in E.OUTFIT else "Ana", (0.62, -3.30, 0.0), 12.0, "Hana Lee"),
            ("Priya", "Priya", (2.45, -2.05, 0.0), -108.0, "Dr Priya Shah"), ("Ruiz", "Ruiz", (-0.75, -2.55, 0.0), 8.0, "Ruiz"), ("Lena", "Lena", (0.55, -1.75, 0.0), -50.0, "Dr Lena Ward"),
            ("Theo", "Theo", (3.75, -2.25, 0.0), -128.0, "Theo Mercer"), ("Moss", "Moss", (4.55, -3.35, 0.0), 178.0, "Moss")]
    for label, name, p, yaw, says in cast:
        if name != "Ana" and not eal.does_asset_exist("/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s" % (name, name)):
            B.MISSING.add(name)
            continue
        a = S.person(label, name, at(*p), yaw, says)
        if a is not None:
            a.set_folder_path("Door/People")
            who[label] = a
    return who


def crutches(theo):
    """In his fists, as carrick has measured them: tips 26.5 before him and 33.5 to the sides, 8 degrees back towards him and a little inwards."""
    out, yaw = [], theo.get_actor_rotation().yaw
    f, r, foot = unreal.MathLibrary.get_forward_vector(R(yaw=yaw)), unreal.MathLibrary.get_right_vector(R(yaw=yaw)), theo.get_actor_location()
    for name, label, side in (("Crutch", "Crutch_L", -1.0), ("CrutchTaped", "Crutch_R", 1.0)):
        a = piece(P + "Line36/SM_Line36_", name, label, (0.0, 0.0, 0.0), collide=False, loose=True, stand_in=(((0.03, 0.03, 1.1), (0.0, 0.0, 0.55), DARK),))
        a.set_actor_location_and_rotation(V(foot.x + 26.5 * f.x + 33.5 * side * r.x, foot.y + 26.5 * f.y + 33.5 * side * r.y, F.ZERO.z + 0.4), R(roll=-4.7 * side, pitch=8.2, yaw=yaw), False, True)
        out.append(a)
    return out


def stand():
    for a in eas.get_all_level_actors():
        if (E.mine(a) or "TD_M31" in [str(t) for t in a.tags]) and str(a.get_folder_path()).split("/")[0] in ("Door", "Pool", "River", "Flood"):
            eas.destroy_actor(a)
    B.W.MOVED.clear()
    E.put(unreal.PlayerStart, "Start_37", at(1.75, -2.55, 1.0), (0.0, 0.0, -150.0), PLAY)
    crypt()
    who = people()
    if who.get("Theo") is not None and eal.does_asset_exist(CAVE + "AS_TD_Theo_Crutches"):
        crutches(who["Theo"])
    things = ten()
    sheets, places, sheet_spots = [], [], []
    for i, x in enumerate((1.36, 1.81, 2.26)):
        # its writing begins towards +x, and whoever reads it looks at the wall
        sheet = thing(NEW + "Sheet", "Sheet_%d" % i, (x, -4.02, TOP + 0.001), (0.297, 0.42, 0.001), PAPER, yaw=-90.0 + (2.0, -1.5, 3.0)[i])
        wears = MATS + "/MI_Story37_Sheet%d" % (i + 1)
        if eal.does_asset_exist(wears):
            sheet.static_mesh_component.set_material(0, eal.load_asset(wears))
        sheets.append(sheet)
        places += [V(x - 0.105, -3.715, TOP), V(x + 0.105, -3.715, TOP)]
        sheet_spots.append(spot("Sheet_%d" % i, ("somebody is letting the lake run out", "they knew before the street went", "they'd rather nobody looked")[i], "Lay it under", (x, -3.93, TOP + 0.06), 0.2, (20.0, 22.0, 7.0)))
    small = (9.0, 9.0, 6.0)
    names = ("Lena's notebook", "the slate", "the gauge", "Carrick's bolt", "the core", "the withdrawn permit", "the end of the rope", "what the drone has seen", "the inspector's last page", "nineteen names")
    spots = []
    for a, n in zip(things, names):
        q = a.get_actor_location()
        spots.append(spot("Thing_" + a.get_actor_label()[6:], n, "Take", ((q.x - F.ZERO.x) / 100.0, (q.y - F.ZERO.y) / 100.0, TOP + 0.03), 0.15, small))
    # her camera on its legs, and the one small lamp on it: 10 cm before the head, 1.68 up, and it looks 9 degrees down
    cx, cy, turn = 0.66, -2.66, -13.0
    camera = piece(NEW, "Camera", "Camera", (cx, cy, 0.0), yaw=turn, loose=True, stand_in=(((0.04, 0.04, 1.40), (0.0, 0.0, 0.70), DARK), ((0.34, 0.12, 0.16), (0.02, 0.0, 1.45), DARK)))
    camera.static_mesh_component.set_default_custom_primitive_data_float(0, 0.0)
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    lamp = S.lamp("Hana_Lamp", at(cx + 0.13 * c, cy + 0.13 * n, 1.68), 900.0, 4300.0, 900.0, cls=unreal.SpotLight, rot=(0.0, -9.0, turn), outer=34.0, size=3.0)
    faces = []
    for key, label in (("Priya", "Dr Shah"), ("Ruiz", "Ruiz"), ("Lena", "Lena"), ("Theo", "Theo")):
        a = who.get(key)
        q = a.get_actor_location() + unreal.MathLibrary.get_forward_vector(a.get_actor_rotation()) * 30.0 if a is not None else at(0.0, -2.0, 0.9)
        faces.append(spot("Face_" + key, label, "Ask", ((q.x - F.ZERO.x) / 100.0, (q.y - F.ZERO.y) / 100.0, 1.36), 0.5, (22.0, 22.0, 26.0)))
    faces.append(spot("Face_Eli", "it yourself", "Say", (0.80, -2.78, 1.45), 0.5, (14.0, 14.0, 14.0)))
    m = E.put(unreal.TDMissionNews, "Mission_37", at(0.0, 0.0, 0.0), (0.0, 0.0, 0.0), PLAY)
    E.props(m, street=False, hana=who.get("Hana"), people=[a for k, a in who.items() if k != "Hana"], things=things, thing_spots=spots, sheets=sheets, sheet_spots=sheet_spots, places=places,
            back_spot=spot("Back", "back", "Lay it", (3.12, -3.88, TOP + 0.05), 0.15, (52.0, 26.0, 6.0)), table_faces=-90.0, face_spots=faces, lamp=lamp, lamp_candela=240.0)
    by = {a.get_actor_label(): a for a in eas.get_all_level_actors()}
    E.props(m, lanterns=[by[n] for n in ("Moss_Lamp", "Table_Lamp") if n in by], lantern_glass=[by[n] for n in ("Lamp", "Lamp_2") if n in by], lamp_glass=camera, next_place="L_M3_Stall")
    log("mission placed: %s; stand-ins for: %s" % (", ".join(sorted(who)), ", ".join(sorted(B.MISSING)) or "nothing"))


def main():
    try:
        if "level" in os.environ.get("TD_STORY37", "level").split(","):
            F.level()
        else:
            les.load_level(LEVEL)
        stand()
        log("saved %s" % les.save_current_level())
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()


if os.environ.get("TD_STORY37_NO_RUN") != "1":
    main()
