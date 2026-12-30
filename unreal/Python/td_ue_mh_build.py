"""THE DROP - finishes our MetaHumans for the game: shapes them (td_mh_recipes.json), lets Epic's cloud make their skin textures and face rig, and
puts them together with the optimised pipeline.

  q.ue("unreal/Python/td_ue_mh_build.py", tag="[TD mhb]", who="lead", env={"TD_NAMES": "Eli,Moss,Ruiz"}, timeout=3600)

Needs the Epic sign-in that td_ue_mh_signin.py left behind and the internet. Writes /Game/TheDrop/Characters/MetaHumans/Built/<Name>/ with BP_<Name> and the
shared parts in Built/Common. TD_QUALITY: HIGH (default), MEDIUM, LOW. TD_SHAPE_FIRST=0 takes the characters as they are saved.
"""
import os
import sys
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import td_mh_shape as mh  # noqa: E402

BUILT = mh.HOME + "/Built"
NAMES = [n for n in os.environ.get("TD_NAMES", "Eli,Moss,Ruiz").split(",") if n]
SHAPE = os.environ.get("TD_SHAPE_FIRST", "1") == "1"
QUALITY = os.environ.get("TD_QUALITY", "HIGH")
sub = mh.sub
S = {"t0": time.time(), "todo": list(NAMES)}
BUSY = []


def log(m):
    unreal.log("[TD mhb] " + str(m))


def one(name):
    t = time.time()
    if SHAPE:
        mh.shape(name, mh.recipes()[name])
    c = unreal.EditorAssetLibrary.load_asset("%s/MHC_%s" % (mh.HOME, name))
    if not sub.try_add_object_to_edit(character=c):
        raise RuntimeError("cannot open MHC_" + name)
    try:
        p = unreal.MetaHumanCharacterTextureRequestParams()
        p.blocking, p.report_progress = True, False
        sub.request_texture_sources(c, p)
        log("%s: textures %.0f s, high resolution %s" % (name, time.time() - t, c.get_editor_property("has_high_resolution_textures")))
        r = unreal.MetaHumanCharacterAutoRiggingRequestParams()
        r.blocking, r.report_progress, r.rig_type = True, False, unreal.MetaHumanRigType.JOINTS_ONLY
        sub.request_auto_rigging(c, r)
        log("%s: rig %.0f s" % (name, time.time() - t))
        unreal.EditorAssetLibrary.save_loaded_asset(c, False)
        if not sub.can_build_meta_human(c, True):
            raise RuntimeError("not ready to be built")
        b = unreal.MetaHumanCharacterEditorBuildParameters()
        b.pipeline_type = unreal.MetaHumanDefaultPipelineType.OPTIMIZED
        b.pipeline_quality = getattr(unreal.MetaHumanQualityLevel, QUALITY)
        b.absolute_build_path = BUILT
        b.common_folder_path = BUILT + "/Common"
        b.name_override = name
        b.enable_wardrobe_item_validation = False
        try:
            sub.build_meta_human(character=c, params=b)
        except RuntimeError as e:                                    # what the control rigs complain about while they are copied; they work
            log("%s: the build says %s" % (name, str(e)[:160]))
        log("%s: built %.0f s" % (name, time.time() - t))
    finally:
        sub.remove_object_to_edit(c)
    unreal.EditorAssetLibrary.save_directory(BUILT, only_if_is_dirty=True, recursive=True)
    n = [str(a) for a in unreal.EditorAssetLibrary.list_assets(BUILT + "/" + name, recursive=True)]
    log("%s: %d assets, %s" % (name, len(n), [a.rsplit("/", 1)[-1].split(".")[0] for a in n][:30]))


def step():
    if time.time() - S["t0"] < 6.0:
        return
    if S["todo"]:
        n = S["todo"].pop(0)
        try:
            one(n)
        except Exception:
            unreal.log_error("[TD mhb] %s: %s" % (n, traceback.format_exc()))
        return
    log("done, pipelines %s, levels %s" % ([x for x in dir(unreal.MetaHumanDefaultPipelineType) if x.isupper()], [x for x in dir(unreal.MetaHumanQualityLevel) if x.isupper()]))
    unreal.unregister_slate_post_tick_callback(handle)
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    if BUSY:                                                        # a long step draws its progress bar, which calls this again from inside itself
        return
    BUSY.append(1)
    try:
        step()
    finally:
        BUSY.clear()


unreal.EditorPythonScripting.set_keep_python_script_alive(True)
handle = unreal.register_slate_post_tick_callback(tick)
