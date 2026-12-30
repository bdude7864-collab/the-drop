"""Clear things in the light of the head lamp.

A translucent surface gets every lamp without its shadow and without its light function. The head lamp's light function
(td_ue_lamp_near.py) is what keeps near things from burning out, so glass, foil and plastic close to Eli shone many times
brighter than the solid thing beside them. share() of that script gives a material the same limit.

Without anything set: lists every translucent material that is lit, who uses it and whether it knows the limit.
TD_CLEAR=near       gives the limit (colour and shine are multiplied by it) to all that he comes close to with the lamp on: the list NEAR. To be
                    run again after a script has made one of these materials anew.
TD_CLEAR="M_A M_B"  gives it to these.
What is lit through the volume (rain, mist, dust) needs no limit: there the lamp keeps its light function.

  tools\\td ue unreal/Python/td_ue_clear.py --tag "[TD clear]" --no-level
"""
import os
import sys
import traceback

import unreal

os.environ["TD_LAMP_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_lamp_near as LN      # noqa: E402

TAG = "[TD clear]"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()
KNOWS = "what the lamp's light function does for solid things"
LIT = (unreal.MaterialShadingModel.MSM_DEFAULT_LIT, unreal.MaterialShadingModel.MSM_SUBSURFACE, unreal.MaterialShadingModel.MSM_CLEAR_COAT, unreal.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
P = unreal.MaterialProperty
NEAR = ("M_Below22_Lens M_Priya_Lens M_Okafor_Lens M_Sump42_Glass M_Story37_Jar M_Shop_JarGlass M_Shop_PaneDirty M_Shop_Glass M_Fire_Glass M_Cordon_Film M_Cabin33_Glass "
        "M_Garage_Glass M_City_ShelterGlass M_Front_Pane M_Front_Kiosk M_Front_Kiosk_Dust M_TD_WindowGlass M_Hole_Trickle").split()


def log(x):
    unreal.log_warning(TAG + " " + x)


def users(path, deep=2):
    """Meshes that wear this material or one of its instances."""
    out, seen, now = set(), {path}, [path]
    for _ in range(deep + 1):
        nxt = []
        for q in now:
            for r in ar.get_referencers(q, unreal.AssetRegistryDependencyOptions(include_soft_package_references=False)) or []:
                r = str(r)
                if r in seen:
                    continue
                seen.add(r)
                name = r.rsplit("/", 1)[-1]
                if name.startswith(("SM_", "SK_", "SKM_")) or "/Maps/" in r:
                    out.add(name)
                elif name.startswith(("MI_", "M_")):
                    nxt.append(r)
        now = nxt
    return sorted(out)


def knows(m):
    n = unreal.find_objects_by_outer(m) if hasattr(unreal, "find_objects_by_outer") else []
    if n:
        return any(isinstance(x, unreal.MaterialExpressionCustom) and x.get_editor_property("description") == KNOWS for x in n)
    a = mel.get_material_property_input_node(m, P.MP_BASE_COLOR)
    return bool(a is not None and a.get_editor_property("desc") == "lamp")


def teach(m):
    """Colour and shine times the lamp's share."""
    if m.get_editor_property("use_material_attributes"):
        return "NOT done: it hands its values over in one bundle"
    near = LN.share(m)
    done = []
    for prop, plain in ((P.MP_BASE_COLOR, None), (P.MP_SPECULAR, 0.5)):
        a = mel.get_material_property_input_node(m, prop)
        if a is None and plain is None:
            continue
        x = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -240, 1000 + 160 * len(done))
        x.set_editor_property("desc", "lamp")
        if a is None:
            x.set_editor_property("const_a", plain)
        else:
            assert mel.connect_material_expressions(a, mel.get_material_property_input_node_output_name(m, prop) or "", x, "A"), "%s: old input" % m.get_name()
        assert mel.connect_material_expressions(near, "", x, "B")
        assert mel.connect_material_property(x, "", prop)
        done.append(str(prop).rsplit(".", 1)[-1].split(":")[0])
    mel.recompile_material(m)
    return "%s, %d instructions, saved %s" % (" and ".join(done), mel.get_statistics(m).num_pixel_shader_instructions, eal.save_loaded_asset(m, False))


def main():
    want = os.environ.get("TD_CLEAR", "").split()
    want = want + NEAR if "near" in want else want
    f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "Material")], package_paths=["/Game/TheDrop"], recursive_paths=True)
    n = 0
    for d in ar.get_assets(f):
        path = str(d.package_name)
        if "/Dev/" in path or "/Lab/" in path:
            continue
        m = d.get_asset()
        if m is None or m.get_editor_property("blend_mode") not in (unreal.BlendMode.BLEND_TRANSLUCENT, unreal.BlendMode.BLEND_ALPHA_COMPOSITE):
            continue
        if m.get_editor_property("material_domain") != unreal.MaterialDomain.MD_SURFACE or m.get_editor_property("shading_model") not in LIT:
            continue
        n += 1
        k, who = knows(m), users(path)
        mode = str(m.get_editor_property("translucency_lighting_mode")).rsplit("TLM_", 1)[-1].split(":")[0]
        log("%s %s (%s%s): %d users %s" % ("ok  " if k else "BARE", path.replace("/Game/TheDrop/", ""), mode, ", %d instructions" % mel.get_statistics(m).num_pixel_shader_instructions if k else "", len(who), ", ".join(who[:4])))
        if not k and m.get_name() in want:
            log("   now knows the limit: " + teach(m))
    log("%d translucent materials that are lit" % n)


try:
    main()
except Exception as e:      # noqa: BLE001  the editor must still quit
    unreal.log_error(TAG + " FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
