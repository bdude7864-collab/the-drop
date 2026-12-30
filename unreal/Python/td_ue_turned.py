"""THE DROP - brings meshes in again over themselves after a correction of their faces (tools/insideout.py, tools/insideout_seen.py), and changes nothing else about them: every slot goes on wearing
what it wore, and size, levels of detail, Nanite and collision stay. Nothing is saved when the new mesh does not fit the old one.

  q.ue("unreal/Python/td_ue_turned.py", tag="[TD turned]", who="lead", env={"TD_TURNED": "Characters/Eli/Kit/SKM_Eli_Kit=Eli/Kit,Gear/SM_Gear_HandAscender=Gear", "TD_SHEETS": "Props/Storm44/Textures/T_Storm44_Set=storm44"})

TD_TURNED: asset under /Game/TheDrop = folder under export/ where the FBX of that name lies. TD_SHEETS: three textures that go with them (_BC, _N with green up, _ORM), the same way.
"""
import os
import sys
import traceback

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_sump42_dive as W  # noqa: E402  the tools

W.TAG = "[TD turned]"
eal = unreal.EditorAssetLibrary
OLD, NEW = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, unreal.FBXImportType


def pairs(name):
    return [p.strip().split("=") for p in os.environ.get(name, "").split(",") if p.strip()]


def look(m, skeletal):
    """What must not change."""
    if skeletal:
        slots, key, b = m.get_editor_property("materials"), "material_slot_name", m.get_bounds()
        ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        o, e = b.origin, b.box_extent
        more = dict(skeleton=m.get_editor_property("skeleton").get_name(), lods=ed.get_lod_count(m), points=ed.get_num_verts(m, 0))
    else:
        slots, key, b = m.get_editor_property("static_materials"), "material_slot_name", m.get_bounding_box()
        o, e = (b.min + b.max) * 0.5, (b.max - b.min) * 0.5
        ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        more = dict(nanite=m.get_editor_property("nanite_settings").get_editor_property("enabled"), solid=ed.get_simple_collision_count(m), tris=m.get_num_triangles(0), lods=m.get_num_lods())
    return dict(more, wears={str(k.get_editor_property(key)): k.get_editor_property("material_interface") for k in slots}, box=[o.x - e.x, o.y - e.y, o.z - e.z, o.x + e.x, o.y + e.y, o.z + e.z])


def again(path, src):
    folder, name = path.rsplit("/", 1)
    m = eal.load_asset(path)
    skeletal = isinstance(m, unreal.SkeletalMesh)
    was = look(m, skeletal)
    ui = unreal.FbxImportUI()
    W.props(ui, automated_import_should_detect_type=False, import_materials=False, import_textures=False, import_mesh=True, import_as_skeletal=skeletal, import_animations=False,
            mesh_type_to_import=NEW.FBXIT_SKELETAL_MESH if skeletal else NEW.FBXIT_STATIC_MESH)
    if skeletal:
        W.props(ui, create_physics_asset=False, skeleton=m.get_editor_property("skeleton"))
        W.props(ui.skeletal_mesh_import_data, import_morph_targets=False, update_skeleton_reference_pose=False, normal_import_method=OLD)
    else:
        W.props(ui.static_mesh_import_data, combine_meshes=True, convert_scene=True, convert_scene_unit=True, generate_lightmap_u_vs=False, auto_generate_collision=False, normal_import_method=OLD)
    mats = {k.split(".")[0]: v for k, v in was["wears"].items()}
    for new_importer in (False, True):                                              # the rope gear came in through the new one: the old one takes its metres for centimetres
        if not new_importer:
            m = W.bring(os.path.join(src, name + ".fbx"), folder, name, ui)
        elif skeletal:
            return
        else:
            t = unreal.AssetImportTask()
            W.props(t, filename=os.path.join(src, name + ".fbx"), destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=False, options=ui)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
            m = eal.load_asset(path)
        W.wear(m, mats, "materials" if skeletal else "static_materials", "material_slot_name", "material_interface")
        if skeletal:
            unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(m, was["lods"], False, False)
        now = look(m, skeletal)
        off = max(abs(a - b) for a, b in zip(was["box"], now["box"]))
        same = {k: was[k] == now[k] for k in was if k not in ("box", "tris", "points")}
        said = {k: (was[k], now[k]) for k in ("tris", "points", "lods", "nanite", "solid", "skeleton") if k in was}
        if off < 0.35 and all(same.values()):
            eal.save_loaded_asset(m, False)
            W.log("%s: %d slots as before, box within %.2f cm, %s%s" % (name, len(now["wears"]), off, said, ", through the new importer" if new_importer else ""))
            return
        (W.warn if skeletal or new_importer else W.log)("%s does not fit, not saved: off by %.2f cm, the same %s, %s" % (name, off, same, said))


def main():
    root = os.path.join(W.ROOT, "export")
    for asset, src in pairs("TD_SHEETS"):
        folder, stem = ("/Game/TheDrop/" + asset).rsplit("/", 1)
        for k in ("BC", "N", "ORM"):
            t = W.texture(folder, os.path.join(root, src), "%s_%s" % (stem, k), up=True)
            W.log("%s: %d by %d" % (t.get_name(), t.blueprint_get_size_x(), t.blueprint_get_size_y()))
    for asset, src in pairs("TD_TURNED"):
        try:
            again("/Game/TheDrop/" + asset, os.path.join(root, src))
        except Exception:  # noqa: one that fails must not stop the others
            W.warn("%s FAILED %s" % (asset, traceback.format_exc()))
    W.log("done")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa
        W.warn("FAILED " + traceback.format_exc())
    finally:
        unreal.SystemLibrary.quit_editor()
