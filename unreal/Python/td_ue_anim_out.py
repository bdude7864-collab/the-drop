"""Writes animation sequences of the game to review/q as FBX, to work on them in Blender. TD_ANIMS: paths of the assets, with commas between them."""
import os
import traceback

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
try:
    for p in os.environ["TD_ANIMS"].split(","):
        t = unreal.AssetExportTask()
        t.object, t.filename = unreal.EditorAssetLibrary.load_asset(p), os.path.join(ROOT, "review", "q", p.rsplit("/", 1)[-1] + ".fbx")
        t.automated, t.prompt, t.replace_identical, t.exporter = True, False, True, unreal.AnimSequenceExporterFBX()
        o = unreal.FbxExportOption()
        o.set_editor_property("export_preview_mesh", False)
        t.options = o
        unreal.log("[TD move] %s written %s, %.3f s" % (p, unreal.Exporter.run_asset_export_task(t), t.object.get_play_length()))
except Exception:
    unreal.log_error("[TD move] " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
