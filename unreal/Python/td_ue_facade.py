"""THE DROP - Halloran Court's standing half: its brick and concrete, and everything that hangs on its walls.

Headless:  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_facade.py -unattended

First, in Blender: td_facade_tiles.py (the 4 m tiles). TD_FACADE_ONLY names the step; without it the script does nothing:
  tiles   T_HC_Brick_* and T_HC_Concrete_* from export/facade/tiles into /Game/TheDrop/Textures/HC, under the names, packing and
          settings that td_ue_textured_materials.py uses, so no material changes. The whole city wears them at once. Not judged in the
          game yet; blender/td_facade_old_tiles.py puts the committed ones back. Only files that changed are imported.
"tiles" touches no level, so it may run beside another helper's job (q.ue(..., level=False)). Safe to run again.
"""
import json
import os
import re

import unreal

TAG = "[TD facade]"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
TILES = os.path.join(ROOT, "export", "facade", "tiles")
HC = "/Game/TheDrop/Textures/HC"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


# ------------------------------------------------------------------ the tiles
def stamp_of(path):
    st = os.stat(path)
    return "%d:%d" % (st.st_size, int(st.st_mtime))            # as td_ue_textured_materials.py writes it, so that script sees them as done


def tile(name, kind):
    src, path = os.path.join(TILES, name + ".png"), HC + "/" + name
    stamp = stamp_of(src)
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
        return eal.load_asset(path), False
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", HC), ("destination_name", name), ("replace_existing", True), ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    t = eal.load_asset(path)
    comp, group = {"BC": ("TC_DEFAULT", "TEXTUREGROUP_WORLD"), "ORM": ("TC_MASKS", "TEXTUREGROUP_WORLD"), "N": ("TC_NORMALMAP", "TEXTUREGROUP_WORLD_NORMAL_MAP")}[kind]
    t.set_editor_property("srgb", kind == "BC")
    t.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, comp))
    t.set_editor_property("lod_group", getattr(unreal.TextureGroup, group))
    if kind == "N":
        t.set_editor_property("flip_green_channel", False)     # the file is DirectX green already
    eal.set_metadata_tag(t, "TD_SourceStamp", stamp)
    return t, True


def tiles():
    done = []
    for base in ("T_HC_Brick", "T_HC_Concrete"):
        n, fresh_n = tile(base + "_N", "N")
        bc, fresh_bc = tile(base + "_BC", "BC")
        orm, fresh_orm = tile(base + "_ORM", "ORM")
        if fresh_orm or fresh_n:
            # what the smaller mips lose in bumps they gain in roughness, or a wet wall glitters from across the street
            orm.set_editor_property("composite_texture", n)
            orm.set_editor_property("composite_texture_mode", unreal.CompositeTextureMode.CTM_NORMAL_ROUGHNESS_TO_GREEN)
        for t, fresh in ((n, fresh_n), (bc, fresh_bc), (orm, fresh_orm or fresh_n)):
            if fresh:
                eal.save_loaded_asset(t, False)
                done.append("%s %dx%d" % (t.get_name(), t.blueprint_get_size_x(), t.blueprint_get_size_y()))
    log("tiles: %s" % (", ".join(done) or "all as they were"))


def main():
    only = os.environ.get("TD_FACADE_ONLY", "").lower()
    if only == "tiles":
        tiles()
    log("done")


if not os.environ.get("TD_FACADE_NO_RUN"):
    try:
        main()
    except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
        import traceback
        unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
