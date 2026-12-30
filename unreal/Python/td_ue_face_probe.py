"""Prints the materials of a MetaHuman's face mesh and their parents: blend mode, whether an opacity mask is connected."""
import os
import unreal

L = unreal.MaterialEditingLibrary
ROOT = "/Game/TheDrop/Characters/MetaHumans/Built"


def log(t):
    unreal.log("[TD face] " + t)


for name in os.environ.get("TD_NAMES", "Ruiz").split(","):
    for path in unreal.EditorAssetLibrary.list_assets(ROOT + "/" + name, recursive=True):
        a = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(a, unreal.SkeletalMesh) and "Face" in a.get_name():
            log("%s deformer %s, ray tracing %s" % (a.get_name(), a.get_editor_property("default_mesh_deformer"), a.get_editor_property("support_ray_tracing")))
            for m in a.materials:
                i = m.material_interface
                chain = []
                while isinstance(i, unreal.MaterialInstanceConstant):
                    o = i.get_editor_property("base_property_overrides")
                    chain.append("%s[%s %s clip %s %s]" % (i.get_name(), o.get_editor_property("override_blend_mode"), str(o.get_editor_property("blend_mode")).split(".")[-1], o.get_editor_property("override_opacity_mask_clip_value"), round(o.get_editor_property("opacity_mask_clip_value"), 3)))
                    i = i.get_editor_property("parent")
                chain.append("%s[%s]" % (i.get_name(), i.get_editor_property("blend_mode")) if i else "None")
                log("%s: %s" % (m.material_slot_name, " <- ".join(chain)))
        if isinstance(a, unreal.Blueprint):
            log("blueprint %s" % path)
b = unreal.EditorAssetLibrary.load_asset(ROOT + "/Common/Lookdev_UHM/Skin/Materials/M_skin_unified_baked")
n = L.get_material_property_input_node(b, unreal.MaterialProperty.MP_OPACITY_MASK)
log("mask node %s, material attributes %s" % (n, b.get_editor_property("use_material_attributes")))
log("attributes input %s" % L.get_material_property_input_node(b, unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES))
log("done")
unreal.SystemLibrary.quit_editor()
