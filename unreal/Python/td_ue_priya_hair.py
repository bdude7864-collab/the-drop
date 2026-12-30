"""THE DROP - Priya's brows, one and a half times as thick as the wardrobe has them (TD_BROW). Run it after every td_ue_mh_build.py for her:
  q.ue("unreal/Python/td_ue_priya_hair.py", tag="[TD hair]", who="lead", level=False)
TD_NAMES=Hana: Hana Lee, brows and hair (HAIR). TD_NAMES=Lena: the same for Dr Lena Ward, whose brows nobody has plucked for eighteen months (1.45 times, THICK). TD_NAMES=Rigger: the brows of the man on the rope as grey as
his beard (GREY).
Her hair stays as it was built: strands near by, cards far away. The loose tail of the wardrobe's low ponytail cannot be taken out of the strands (one group with the rest;
drawn as cards near by, she had no hair at all in the game), so it falls into the open hood of her rain shell (blender/clothes/priya_hood.py), and her plait
(priya_braid.py) begins at the same band. All of this lies in Built/Priya, which only her own build writes."""
import os
import traceback

import unreal

HOME = "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s"
THICK = {"Priya": 1.5, "Lena": 1.45, "Hana": 1.12}
HAIR = {"Hana": 1.35}                                                 # sleek hair lies close: the skin of her head must not shine through beside the parting
GREY = {"Rigger": {"Whiteness": 0.66, "Melanin": 0.46}}               # brows as grey as the beard; the recipe says the same for the next build
eal = unreal.EditorAssetLibrary


def log(m):
    unreal.log("[TD hair] " + str(m))


def grey(who, how):
    """The colour of the brows in the materials of somebody who is built already."""
    mel = unreal.MaterialEditingLibrary
    for path in eal.list_assets(HOME.rsplit("/", 1)[0] % who + "/Grooms", recursive=False):
        m = eal.load_asset(path) if "MI_" in path and "Eyebrows" in path else None
        if m is None:
            continue
        names = [str(n) for n in mel.get_scalar_parameter_names(m)]
        for word, v in how.items():
            for n in names:
                if n.lower().replace("hair", "") in (word.lower(), "whiteamount" if word == "Whiteness" else ""):
                    log("%s %s: %.3g to %.3g" % (m.get_name(), n, mel.get_material_instance_scalar_parameter_value(m, n), v))
                    mel.set_material_instance_scalar_parameter_value(m, n, v)
        if not any(w.lower() in n.lower() for w in how for n in names):
            log("%s has only %s" % (m.get_name(), names))
        mel.update_material_instance(m)
        eal.save_loaded_asset(m, False)


def brows(bp, thick, hair=1.0):
    sub, lib = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem), unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_object(lib.get_data(h))
        if not isinstance(o, unreal.GroomComponent):
            continue
        name, ds = o.get_name(), o.get_editor_property("groom_groups_desc")
        if name.startswith("Hair"):
            o.set_editor_property("use_cards", False)
        if name.startswith("Eyebrows") or name.startswith("Hair") and hair != 1.0:
            much = thick if name.startswith("Eyebrows") else hair
            made = o.get_editor_property("groom_asset").get_editor_property("hair_groups_rendering")
            for i in range(min(len(ds), len(made))):
                d, w = ds[i], made[i].get_editor_property("geometry_settings").get_editor_property("hair_width")
                d.set_editor_property("hair_width", w * much)
                d.set_editor_property("hair_width_override", True)
                ds[i] = d                                                      # the list hands out copies
            o.set_editor_property("groom_groups_desc", ds)
            log("%s: width %s" % (name, [(round(d.get_editor_property("hair_width"), 4), d.get_editor_property("hair_width_override")) for d in o.get_editor_property("groom_groups_desc")]))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    log("saved %s" % eal.save_loaded_asset(bp, False))


try:
    for who in os.environ.get("TD_NAMES", "Priya").split(","):
        if who in THICK:
            brows(eal.load_asset(HOME % (who, who)), float(os.environ.get("TD_BROW", THICK[who])), HAIR.get(who, 1.0))
        if who in GREY:
            grey(who, GREY[who])
except Exception:
    unreal.log_error("[TD hair] " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
