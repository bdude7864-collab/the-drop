"""THE DROP - Low Bank's street name plates (L_HalloranCourt's city, the street's realism pass): "HALLORAN ROAD" with
"LOW BANK" in red, on the corner shops at the two junctions either side of the player's start, the way British plates
sit on a corner shop: on the brick between the fascia (top 3.85 m) and the first-floor windows (4.85 m), centred 75 cm
in from the corner. TD_City_Layout.json puts corner shops (SM_City_ShopCorner, 12 m of frontage, origin at the middle
of the front) at the west junction's north-west, south-west and south-east corners and at the east junction's south-east
corner; the other corners have no building at the building line, so they get no plate. The plate comes from
blender/td_city_streetname.py and uses the bus stops' sign materials (td_ue_city_busstops.py makes them). Re-running
replaces them. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_streetnames.py -unattended

Compass: X runs east and Unreal's +Y is south; the plate's face is +Y here, so the south side's plates turn 180.
"""
import os

import unreal

TAG = "[TD street names]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
FOLDER = "City/Dressing"
MESH = "SM_City_StreetName_Halloran"
# (label, x, y, z, yaw): Halloran Road's building lines are y 0 (north) and 1400 (south); the corner shops' corner ends are
# at x -3700 (west junction, west side), -2300 (west junction, east side) and 13200 (east junction, east side)
PLATES = (("StreetName_Halloran_W_NW", -3775.0, 1.0, 430.0, 0.0), ("StreetName_Halloran_W_SW", -3775.0, 1399.0, 430.0, 180.0),
          ("StreetName_Halloran_W_SE", -2225.0, 1399.0, 430.0, 180.0), ("StreetName_Halloran_E_SE", 13275.0, 1399.0, 430.0, 180.0))
OLD = ("StreetName_Halloran_W_N", "StreetName_Halloran_W_S", "StreetName_Halloran_E_N", "StreetName_Halloran_E_S")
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


def main():
    mesh = import_mesh(MESH)
    if mesh is None:
        raise RuntimeError("could not import " + MESH)
    for i, sm in enumerate(mesh.get_editor_property("static_materials")):
        slot = str(sm.get_editor_property("material_slot_name"))
        for n in ("M_City_SignWhite", "M_City_SignBlack", "M_City_SignRed"):
            if slot.startswith(n):
                m = eal.load_asset(MAT_DIR + "/" + n)
                if m is None:
                    raise RuntimeError("no " + n + " (td_ue_city_busstops.py makes it)")
                mesh.set_material(i, m)
    eal.save_loaded_asset(mesh)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    labels = {p[0] for p in PLATES} | set(OLD)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() in labels:
            eas.destroy_actor(a)
    for label, x, y, z, yaw in PLATES:
        a = eas.spawn_actor_from_object(mesh, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        a.set_actor_label(label)
        a.set_folder_path(FOLDER)
        comp = a.get_component_by_class(unreal.StaticMeshComponent)
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        o, e = a.get_actor_bounds(False)
        unreal.log("%s %s y %.0f..%.0f" % (TAG, label, o.y - e.y, o.y + e.y))
    ok = les.save_current_level()
    unreal.log("%s %d plates placed; saved %s" % (TAG, len(PLATES), ok))


if not os.environ.get("TD_STREETNAMES_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
