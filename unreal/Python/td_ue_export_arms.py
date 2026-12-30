"""THE DROP - export the first-person template arms mesh to FBX (UE 5.8), so Blender can build the suit sleeves and
gloves over it on the same skeleton. Skeletal mesh export needs render resources, so not as a commandlet (it asserts on
MeshObject there). Run in the editor, which then closes:
  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="<this file>" -unattended -nosplash -nop4
"""
import os

import unreal

OUT = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "Gear", "SKM_Arms_Source.fbx")


def find_mesh():
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for data in reg.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "SkeletalMesh")):
        name = str(data.asset_name)
        if name in ("SKM_Manny_Simple", "SKM_Manny"):
            return data.get_asset()
    return None


def main():
    mesh = find_mesh()
    if mesh is None:
        unreal.log_error("[TD arms] no SKM_Manny_Simple found")
        return
    opts = unreal.FbxExportOption()
    opts.set_editor_property("ascii", False)
    opts.set_editor_property("collision", False)
    opts.set_editor_property("level_of_detail", False)
    opts.set_editor_property("export_morph_targets", False)
    task = unreal.AssetExportTask()
    task.set_editor_property("object", mesh)
    task.set_editor_property("filename", OUT)
    task.set_editor_property("exporter", unreal.SkeletalMeshExporterFBX())
    task.set_editor_property("options", opts)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_identical", True)
    task.set_editor_property("prompt", False)
    ok = unreal.Exporter.run_asset_export_task(task)
    skel = mesh.get_editor_property("skeleton")
    unreal.log("[TD arms] %s -> %s ok=%s skeleton=%s" % (mesh.get_path_name(), OUT, ok, skel.get_path_name() if skel else None))


try:
    main()
finally:
    if os.environ.get("TD_ARMS_KEEP_OPEN") is None:
        unreal.SystemLibrary.quit_editor()
