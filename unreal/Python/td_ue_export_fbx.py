"""THE DROP - writes skeletal meshes out as FBX, to model on them in Blender.

  q.ue("unreal/Python/td_ue_export_fbx.py", tag="[TD fbx]", who="lead", env={"TD_ASSETS": "/Game/A/SKM_X=Name,..."}, timeout=600)

Each "asset=name" becomes export/Cast/<name>.fbx (only the finest level, no morph targets).
"""
import os

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "export", "Cast")
os.makedirs(OUT, exist_ok=True)
for pair in os.environ["TD_ASSETS"].split(","):
    path, name = pair.split("=")
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    o = unreal.FbxExportOption()
    for k, v in (("ascii", False), ("collision", False), ("level_of_detail", False), ("export_morph_targets", False)):
        o.set_editor_property(k, v)
    t = unreal.AssetExportTask()
    f = os.path.join(OUT, name + ".fbx")
    for k, v in (("object", mesh), ("filename", f), ("exporter", unreal.SkeletalMeshExporterFBX()), ("options", o), ("automated", True), ("replace_identical", True), ("prompt", False)):
        t.set_editor_property(k, v)
    ok = unreal.Exporter.run_asset_export_task(t)
    unreal.log("[TD fbx] %s: %s, %d KB, materials %s" % (name, ok, os.path.getsize(f) // 1024 if os.path.exists(f) else 0, [str(m.get_editor_property("material_slot_name")) for m in mesh.get_editor_property("materials")]))
unreal.SystemLibrary.quit_editor()
