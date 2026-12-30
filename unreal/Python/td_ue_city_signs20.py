"""THE DROP - 20 mph repeater signs on Low Bank's street lamps (L_HalloranCourt's city, the street's realism pass):
Low Bank is a 20 mph zone, so about one lamp column in five carries the small round 20 sign, 2.25 m above the pavement
(clear of heads), facing the traffic in the lane beside it (traffic keeps left, so on the near side it faces drivers
coming toward it). Only the near lamps get them (not the layout's "far" batches). The sign comes from
blender/td_city_sign20.py, its origin the column's axis. One TDInstancedSet, TD_Signs20, no collision; re-running
replaces it. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_signs20.py -unattended

A lamp's arm points along its Unreal-local +Y, at the road (yaw + 90); the near lane's traffic then runs toward yaw
+ 0, so the sign faces yaw + 180. The layout's lamps stand at z 0, 15 cm into the pavement.
"""
import json
import math
import os
import random

import unreal

TAG = "[TD signs 20]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
MESH = "SM_City_Sign20"
SEED = 2020
SHARE = 0.2
Z = 255.0          # the sign's centre: 2.4 m above the road, 2.25 m above the pavement
eal = unreal.EditorAssetLibrary


def import_mesh(name):
    task = unreal.AssetImportTask()
    task.filename = os.path.join(CITY, name + ".fbx")
    task.destination_path = MESH_DIR
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = True
    ui = unreal.FbxImportUI()
    for k, v in (("import_mesh", True), ("import_as_skeletal", False), ("import_materials", False), ("import_textures", False),
                 ("import_animations", False), ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("auto_generate_collision", False)):
        d.set_editor_property(k, v)
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return eal.load_asset(MESH_DIR + "/" + name) if eal.does_asset_exist(MESH_DIR + "/" + name) else None


def ensure_instanced(m):
    """Flag a material for instanced meshes and save it. A game run can't add the flag itself, so without it every
    instance draws with the engine's grey default material."""
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes", True)
        unreal.MaterialEditingLibrary.recompile_material(m)
        eal.save_loaded_asset(m)


def spots(layout, rng):
    out = []
    for key, b in sorted(layout["batches"].items()):
        if b["mesh"] != "SM_City_Lamp" or key.endswith("|far"):
            continue
        for (x, y, z, yaw, sz) in b["items"]:
            if rng.random() < SHARE:
                out.append((x, y, z + Z, yaw + 180.0))
    return out


def main():
    with open(os.path.join(CITY, "TD_City_Layout.json")) as f:
        layout = json.load(f)
    mesh = import_mesh(MESH)
    if mesh is None:
        raise RuntimeError("could not import " + MESH)
    for i, sm in enumerate(mesh.get_editor_property("static_materials")):
        slot = str(sm.get_editor_property("material_slot_name"))
        for n in ("M_City_SignWhite", "M_City_SignRed", "M_City_SignBlack", "M_City_Galv"):
            if slot.startswith(n):
                m = eal.load_asset(MAT_DIR + "/" + n)
                if m is None:
                    raise RuntimeError("no " + n)
                ensure_instanced(m)
                mesh.set_material(i, m)
    eal.save_loaded_asset(mesh)
    for n in ("M_City_SignalBody", "M_City_Galv"):     # the aerials' and dishes' other materials
        ensure_instanced(eal.load_asset(MAT_DIR + "/" + n))
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == "TD_Signs20":
            eas.destroy_actor(a)
    pts = spots(layout, random.Random(SEED))
    act = eas.spawn_actor_from_class(unreal.TDInstancedSet, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    act.set_actor_label("TD_Signs20")
    act.set_folder_path("City")
    tb = unreal.TDInstanceBatch()
    tb.set_editor_property("mesh", mesh)
    tb.set_editor_property("collision", False)
    tb.set_editor_property("cull_distance", 8000.0)
    tb.set_editor_property("transforms", [unreal.Transform(location=unreal.Vector(x, y, z), rotation=unreal.Rotator(roll=0.0, pitch=0.0, yaw=yw),
                                                           scale=unreal.Vector(1.0, 1.0, 1.0)) for (x, y, z, yw) in pts])
    act.set_editor_property("batches", [tb])
    act.rebuild()
    near = sorted(pts, key=lambda p: math.hypot(p[0] - 780.0, p[1] - 160.0))[:3]
    unreal.log("%s nearest to the start: %s" % (TAG, ["(%.0f, %.0f, yaw %.0f)" % (p[0], p[1], p[3]) for p in near]))
    ok = les.save_current_level()
    unreal.log("%s %d signs on the lamp columns; saved %s" % (TAG, len(pts), ok))


if not os.environ.get("TD_SIGNS20_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
