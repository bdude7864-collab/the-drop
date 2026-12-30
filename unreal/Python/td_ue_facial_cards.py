"""THE DROP - moustaches, beards and eyebrows made of cards get the light that the face under them gets, and eyes do not glow in the mist.

The MetaHumans draw them with a translucent material (M_Facial_Hair). A translucent surface is lit by every lamp without its shadow and without its light function: a floodlight behind a wall, or the lamp on
the player's own helmet, made Theo's moustache glow white in the dark while his beard beside it, which is drawn with the masked material of the hair on the head, stayed as dark as his face. So all of them go
over to that one, through MI_TD_Facial_Cards, which lies outside of MetaHumans/Built and holds what is different about hair that lies flat on the skin.
The clear layer over each eye (M_eye_occlusion_unified) draws the picture behind it once more, a little softer. That picture has its fog already; with a second helping of it Ruiz's eyes were blank and pale
before a floodlight in the mist. So this layer gets none.
MetaHumans/Built is not in git: this has to run again after a person was built anew.

  q.ue("unreal/Python/td_ue_facial_cards.py", tag="[TD facial]", who="lead", level=False)       TD_FACIAL="OpacityNear=1.2 OpacityFar=0.8": other numbers for the parent
"""
import os
import traceback

import unreal

TAG = "[TD facial]"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
BUILT = "/Game/TheDrop/Characters/MetaHumans/Built"
HOME, NAME = "/Game/TheDrop/Characters/Hair", "MI_TD_Facial_Cards"
# The cards lie nearer to the skin than the offset is deep: with it they would sink into the face
# From afar the hairs of a brow are thinner than a pixel: denser there, or fair and grey brows are gone at five metres
NUMBERS = {"PixelDepthOffset": 0.0, "OpacityNear": 1.4, "OpacityFar": 2.2, "OpacityPowNear": 0.7, "OpacityPowFar": 0.5}
# Theo's were darkened to get rid of the glow, which was not their fault
PLAIN = {BUILT + "/Theo/Grooms/" + n: "hairDye" for n in ("MI_WI_Beard_L_Full_Hair_Cards", "MI_WI_Mustache_L_Full_Facial_Hair", "MI_WI_Eyebrows_L_Scraggly_Facial_Hair")}


def log(x):
    unreal.log_warning(TAG + " " + x)


def parent():
    path = HOME + "/" + NAME
    i = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, HOME, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, eal.load_asset(BUILT + "/Common/Materials/MI_Hair_Cards"))
    for k, v in dict(NUMBERS, **{a: float(b) for a, b in (x.split("=") for x in os.environ.get("TD_FACIAL", "").split())}).items():
        mel.set_material_instance_scalar_parameter_value(i, k, v)
    mel.update_material_instance(i)
    log("%s: %s, saved %s" % (NAME, {k: round(mel.get_material_instance_scalar_parameter_value(i, k), 2) for k in NUMBERS}, eal.save_loaded_asset(i, False)))
    return i


def clear_eyes():
    m = eal.load_asset(BUILT + "/Common/Lookdev_UHM/Eye/Materials/M_eye_occlusion_unified")
    if m.get_editor_property("use_translucency_vertex_fog"):
        m.set_editor_property("use_translucency_vertex_fog", False)
        mel.recompile_material(m)
        log("the layer over the eyes: no fog of its own any more, saved %s" % eal.save_loaded_asset(m, False))
    else:
        log("the layer over the eyes has no fog of its own")


def main():
    clear_eyes()
    ours = parent()
    f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "MaterialInstanceConstant")], package_paths=[BUILT], recursive_paths=True)
    moved, there, lost = [], 0, set()
    for a in sorted(str(x.package_name) for x in unreal.AssetRegistryHelpers.get_asset_registry().get_assets(f)):
        if "/Grooms" not in a or not a.endswith("_Facial_Hair"):
            continue
        i = eal.load_asset(a)
        was = i.get_editor_property("parent")
        if was == ours:
            there += 1
            continue
        if was is None or was.get_name() != "MI_Facial_Hair":
            log("%s hangs on %s, left alone" % (a, was.get_name() if was else None))
            continue
        lost |= {str(p.parameter_info.name) for p in i.get_editor_property("scalar_parameter_values")} - {str(n) for n in mel.get_scalar_parameter_names(ours)}
        mel.set_material_instance_parent(i, ours)
        mel.update_material_instance(i)
        moved.append("%s %s%s" % (a.split("/")[6], a.split("/")[-1][6:-12], "" if eal.save_loaded_asset(i, False) else " NOT SAVED"))
    log("%d moved, %d were there already; numbers that the masked material does not know: %s" % (len(moved), there, sorted(lost) or "none"))
    for k in range(0, len(moved), 6):
        log("  " + ", ".join(moved[k:k + 6]))
    for path, what in PLAIN.items():
        i = eal.load_asset(path)
        if i is None:
            log("missing " + path)
            continue
        mel.set_material_instance_vector_parameter_value(i, what, unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        mel.update_material_instance(i)
        log("%s: %s white again, saved %s; melanin %.2f, white %.2f" % (path.split("/")[-1], what, eal.save_loaded_asset(i, False), mel.get_material_instance_scalar_parameter_value(i, "hairMelanin"), mel.get_material_instance_scalar_parameter_value(i, "WhiteAmount")))


try:
    main()
except Exception:  # noqa: the editor must still quit
    log("FAILED " + traceback.format_exc().replace("\n", " | ")[-900:])
log("done")
unreal.SystemLibrary.quit_editor()
