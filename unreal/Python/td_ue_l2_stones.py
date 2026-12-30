"""THE DROP - import the stones a debris slide brings down (blender/td_l2_stones.py -> export/L2/SM_L2_Stone_01..06.fbx)
into /Game/TheDrop/Environment/L2, each with one convex hull for collision (the stones are convex, so it fits them) and
the debris material.
World/TDSlideZone finds them by name at Play (it falls back to the engine cube with none). Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_l2_stones.py -unattended
"""
import os

import unreal

TAG = "[TD l2 stones]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "L2")
DIR = "/Game/TheDrop/Environment/L2"
MAT = DIR + "/Materials/M_L2_Debris"
NAMES = ["SM_L2_Stone_%02d" % i for i in range(1, 7)]
eal = unreal.EditorAssetLibrary


def task_for(name):
    ui = unreal.FbxImportUI()
    for k, v in (("automated_import_should_detect_type", False), ("import_mesh", True), ("import_as_skeletal", False),
                 ("import_materials", False), ("import_textures", False), ("import_animations", False),
                 ("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)):
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in (("combine_meshes", True), ("convert_scene", True), ("force_front_x_axis", False), ("convert_scene_unit", True),
                 ("auto_generate_collision", False), ("generate_lightmap_u_vs", False),
                 ("build_nanite", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        d.set_editor_property(k, v)
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = DIR
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    t.options = ui
    return t


def main():
    missing = [n for n in NAMES if not os.path.exists(os.path.join(SRC, n + ".fbx"))]
    if missing:
        raise RuntimeError("run blender/td_l2_stones.py first (missing %s)" % ", ".join(missing))
    for n in NAMES:
        if eal.does_asset_exist(DIR + "/" + n):
            eal.delete_asset(DIR + "/" + n)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task_for(n) for n in NAMES])
    mat = eal.load_asset(MAT)
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    rows = []
    for n in NAMES:
        m = eal.load_asset(DIR + "/" + n)
        if m is None:
            rows.append("%s FAILED" % n)
            continue
        if mat is not None:
            m.set_material(0, mat)
        sms.set_convex_decomposition_collisions(m, 1, 32, 100000)
        hulls = sms.get_convex_collision_count(m)
        eal.save_loaded_asset(m)
        b = m.get_bounding_box()
        try:
            tris = m.get_num_triangles(0)
        except Exception:  # noqa
            tris = -1
        rows.append("%s %.0f cm, %d tris, %d hull(s)" % (n, max(b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z), tris, hulls))
    unreal.log("%s %s" % (TAG, "; ".join(rows)))


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
