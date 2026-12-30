"""Looks into the hair of a built MetaHuman: what its groom shows at which distance, and which settings its component has. TD_NAMES: Priya"""
import os
import traceback

import unreal

NAME = os.environ.get("TD_NAMES", "Priya")
HOME = "/Game/TheDrop/Characters/MetaHumans/Built/%s/" % NAME


def log(m):
    unreal.log("[TD hair] " + str(m))


def text(v):
    try:
        return v.export_text()
    except Exception as e:
        return "%r %s" % (e, v)


try:
    bp = unreal.EditorAssetLibrary.load_asset(HOME + "BP_" + NAME)
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_object(lib.get_data(h))
        if isinstance(o, unreal.GroomComponent):
            g = o.get_editor_property("groom_asset")
            log("%s in %s: %s" % (o.get_name(), o.get_outer().get_name(), g.get_path_name() if g else None))
            for d in o.get_editor_property("groom_groups_desc"):
                log("  desc " + text(d)[:900])
            if g:
                for l in g.get_editor_property("hair_groups_lod"):
                    log("  lod " + text(l)[:1500])
                for l in g.get_editor_property("hair_groups_info"):
                    log("  info " + text(l)[:400])
                log("  cards " + " | ".join(text(l)[:200] for l in g.get_editor_property("hair_groups_cards")))
        elif o is not None:
            log("%s %s" % (type(o).__name__, o.get_name()))
    log("strands on: %s" % unreal.SystemLibrary.get_console_variable_int_value("r.HairStrands.Strands"))
except Exception:
    unreal.log_error("[TD hair] " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
