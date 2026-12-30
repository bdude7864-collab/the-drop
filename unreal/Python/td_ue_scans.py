"""THE DROP - the photographed surfaces of the street: puts the tiles made of Poly Haven scans (CC0) into the project.

Headless:  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_scans.py -unattended

The tiles are laid by blender/td_scan_brick.py and blender/td_scan_ground.py out of source/polyhaven, brick by brick and slab by slab, and lie in
export/scans as T_HC_<X>_BC (sRGB), _N (DirectX green) and _ORM (occlusion, roughness, metal). They go over the textures of the same name in
/Game/TheDrop/Textures/HC, with the settings td_ue_textured_materials.py gives them, so every material that uses them changes and none has to
be rebuilt. A tile without an ORM or a normal map gets only what is there. Only files that changed are imported. Safe to run again.

TD_SCANS_ONLY=T_HC_Brick,T_HC_Concrete does only those. The textures are open in every editor that has the city loaded, so this is not a
job to run beside another one (no level=False).
"""
import glob
import os

import unreal

TAG = "[TD scans]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SCANS = os.path.join(ROOT, "export", "scans")
HC = "/Game/TheDrop/Textures/HC"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
KIND = {"BC": ("TC_DEFAULT", "TEXTUREGROUP_WORLD"), "ORM": ("TC_MASKS", "TEXTUREGROUP_WORLD"), "N": ("TC_NORMALMAP", "TEXTUREGROUP_WORLD_NORMAL_MAP")}


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def tile(name, kind, folder=HC):
    """One picture: (texture, was it imported now). The stamp is the one td_ue_textured_materials.py and td_ue_facade.py write."""
    src, path = os.path.join(SCANS, "%s_%s.png" % (name, kind)), "%s/%s_%s" % (folder, name, kind)
    if not os.path.exists(src):
        return (eal.load_asset(path) if eal.does_asset_exist(path) else None), False
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
        return eal.load_asset(path), False
    task = unreal.AssetImportTask()
    for k, v in (("filename", src), ("destination_path", folder), ("destination_name", "%s_%s" % (name, kind)), ("replace_existing", True),
                 ("automated", True), ("save", False)):
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    t = eal.load_asset(path)
    comp, group = KIND[kind]
    t.set_editor_property("srgb", kind == "BC")
    t.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, comp))
    t.set_editor_property("lod_group", getattr(unreal.TextureGroup, group))
    if kind == "N":
        t.set_editor_property("flip_green_channel", False)
    eal.set_metadata_tag(t, "TD_SourceStamp", stamp)
    return t, True


def surface(name, folder=HC):
    """The three pictures of one surface; returns the names of those that are new."""
    n, new_n = tile(name, "N", folder)
    bc, new_bc = tile(name, "BC", folder)
    orm, new_orm = tile(name, "ORM", folder)
    if orm is not None and n is not None and (new_orm or new_n):
        # what the smaller mips lose in bumps they gain in roughness, or a wet wall glitters from across the street
        orm.set_editor_property("composite_texture", n)
        orm.set_editor_property("composite_texture_mode", unreal.CompositeTextureMode.CTM_NORMAL_ROUGHNESS_TO_GREEN)
    out = []
    for t, new in ((n, new_n), (bc, new_bc), (orm, new_orm or (new_n and orm is not None))):
        if new and t is not None:
            eal.save_loaded_asset(t, False)
            out.append("%s %dx%d" % (t.get_name(), t.blueprint_get_size_x(), t.blueprint_get_size_y()))
    return out


def main():
    only = [n for n in os.environ.get("TD_SCANS_ONLY", "").split(",") if n]
    names = sorted({os.path.basename(p).rsplit("_", 1)[0] for p in glob.glob(os.path.join(SCANS, "*_BC.png"))})
    done = []
    for name in names:
        if not only or name in only:
            done += surface(name)
    log("surfaces %s; imported: %s" % (", ".join(names), ", ".join(done) or "nothing new"))


if not os.environ.get("TD_SCANS_NO_RUN"):
    try:
        main()
    finally:
        unreal.SystemLibrary.quit_editor()
