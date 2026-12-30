"""THE DROP - NOT IN USE ANY MORE: Halloran Road's stops are blender/td_front_stop.py's now (shelters with posters, timetables and dirty
panes; placed by td_ue_fronts.py, which also takes these four actors out of the level). Kept for its six materials, which other signs use:
this script now makes only them. What it did before:

Low Bank's bus stops (L_HalloranCourt's city, the street's realism pass): a shelter and its flag on each
side of Halloran Road, west of the zebra (none on the zig-zags), each at the back of the pavement facing the road, the
flag at the kerb at the stop's front end (buses keep left: the front is east on the north side, west on the south),
its plate standing out over the pavement. Compass: X runs east and Unreal's +Y is south (the FBX import mirrors Blender's
Y, so the shelter's open side, +Y in Blender, is -Y here: the north shelter is turned 180 to face the road).
The pieces come from blender/td_city_busstop.py (collision from its UCX boxes). The spots are clear of parked cars,
lamps, bins and bollards in TD_City_Layout.json, and of Halloran Court's entrance. Re-running replaces them. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_city_busstops.py -unattended
"""
import os

import unreal

TAG = "[TD bus stops]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CITY = os.path.join(ROOT, "export", "city")
MESH_DIR = "/Game/TheDrop/City/Meshes"
MAT_DIR = "/Game/TheDrop/City/Materials"
PAVE_Z = 15.0      # the pavement's top (the zebra's beacons stand on it at 15 cm)
# (label, mesh, x, y, yaw): Halloran Road runs east-west, its kerbs at y 300 and 1100, building lines at 0 and 1400
STOPS = (("BusShelter_N", "SM_City_BusShelter", 1350.0, 30.0, 180.0), ("BusFlag_N", "SM_City_BusFlag", 1650.0, 270.0, -90.0),
         ("BusShelter_S", "SM_City_BusShelter", -1000.0, 1370.0, 0.0), ("BusFlag_S", "SM_City_BusFlag", -1300.0, 1130.0, 90.0))
# name: (colour, roughness, metallic, opacity or None)
MATS = {
    "M_City_ShelterSteel": ((0.035, 0.038, 0.042), 0.60, 0.0, None),   # anthracite powder coat
    "M_City_ShelterGlass": ((0.02, 0.025, 0.025), 0.04, 0.0, 0.14),    # toughened glass, clear
    "M_City_ShelterFrit": ((0.72, 0.72, 0.70), 0.6, 0.0, None),
    "M_City_SignWhite": ((0.78, 0.78, 0.76), 0.58, 0.0, None),
    "M_City_SignRed": ((0.50, 0.03, 0.03), 0.58, 0.0, None),
    "M_City_SignBlack": ((0.02, 0.02, 0.02), 0.58, 0.0, None),
}
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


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
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("auto_generate_collision", False),
                 ("one_convex_hull_per_ucx", True)):
        d.set_editor_property(k, v)
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return eal.load_asset(MESH_DIR + "/" + name) if eal.does_asset_exist(MESH_DIR + "/" + name) else None


def material(name, colour, rough, metal, opacity):
    path = MAT_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if opacity is not None:   # glass you see through, lit per pixel so it reflects the street
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 300)
        k.set_editor_property("r", opacity)
        mel.connect_material_property(k, "", MP.MP_OPACITY)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 0)
    c.set_editor_property("constant", unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
    dirt = mel.create_material_expression(m, unreal.MaterialExpressionNoise, -600, -200)   # grime, in patches
    for k, v in (("scale", 0.03), ("levels", 3), ("output_min", 0.8), ("output_max", 1.0), ("turbulence", False)):
        dirt.set_editor_property(k, v)
    base = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 0)
    mel.connect_material_expressions(c, "", base, "A")
    mel.connect_material_expressions(dirt, "", base, "B")
    mel.connect_material_property(base, "", MP.MP_BASE_COLOR)
    for prop, v, y in ((MP.MP_ROUGHNESS, rough, 150), (MP.MP_METALLIC, metal, 220)):
        k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y)
        k.set_editor_property("r", v)
        mel.connect_material_property(k, "", prop)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def main():
    mats = {n: material(n, *spec) for n, spec in MATS.items()}
    if not os.environ.get("TD_OLD_BUS_STOPS"):
        unreal.log("%s materials made; the stops themselves are td_front_stop.py's" % TAG)
        return
    meshes = {}
    for name in ("SM_City_BusShelter", "SM_City_BusFlag"):
        mesh = import_mesh(name)
        if mesh is None:
            raise RuntimeError("could not import " + name)
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            slot = str(sm.get_editor_property("material_slot_name"))
            key = next((n for n in mats if slot.startswith(n)), None)
            if key is not None:
                mesh.set_material(i, mats[key])
        eal.save_loaded_asset(mesh)
        meshes[name] = mesh
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    labels = {s[0] for s in STOPS}
    for a in eas.get_all_level_actors():
        if a.get_actor_label() in labels:
            eas.destroy_actor(a)
    for label, mesh, x, y, yaw in STOPS:
        a = eas.spawn_actor_from_object(meshes[mesh], unreal.Vector(x, y, PAVE_Z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        a.set_actor_label(label)
        a.set_folder_path("City/Dressing")
    ok = les.save_current_level()
    unreal.log("%s %d placed on Halloran Road; saved %s" % (TAG, len(STOPS), ok))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
