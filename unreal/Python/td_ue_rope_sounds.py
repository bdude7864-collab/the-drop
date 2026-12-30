# THE DROP - imports the placeholder rope sounds made by tools/make_rope_sounds.py (run it first) into
# /Game/TheDrop/Audio, re-importing only the ones whose WAV changed, and makes the descender sound a seamless loop.
#   py "C:/THE_DROP/unreal/Python/td_ue_rope_sounds.py"
#   or unattended: q.ue("unreal/Python/td_ue_rope_sounds.py", tag="[TD rope sounds]", env={"TD_ROPE_SOUNDS_QUIT": "1"}, level=False)
# The rope component (Rope|Sound on the character's Rope component) finds them by these names.
# The creak has five takes, S_TD_RopeCreak_01 to _05. The master point of mission 1.2 (Mission/TDMasterPoint.cpp) plays
# S_TD_RopeCreak: a sound cue that picks one of them at random and never the same one twice in a row.
import os
import unreal

TAG = "[TD rope sounds]"
SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "audio")
DST = "/Game/TheDrop/Audio"
CREAKS = ["S_TD_RopeCreak_%02d" % i for i in range(1, 6)]
SOUNDS = {"S_TD_Karabiner": False, "S_TD_AscenderClick": False, "S_TD_DescenderLoop": True}   # name: loops
SOUNDS.update({n: False for n in CREAKS})

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def waves():
    done = []
    for name, loops in SOUNDS.items():
        src = os.path.join(SRC, name + ".wav")
        if not os.path.exists(src):
            unreal.log_warning("%s %s.wav is missing: run tools/make_rope_sounds.py" % (TAG, name))
            continue
        st = os.stat(src)
        stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
        path = DST + "/" + name
        if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
            done.append(name + " (up to date)")
            continue
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", src)
        task.set_editor_property("destination_path", DST)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", False)
        tools.import_asset_tasks([task])
        wave = eal.load_asset(path)
        wave.set_editor_property("looping", loops)
        eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
        eal.save_asset(path)
        done.append(name + (" (loops)" if loops else ""))
    unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing imported"))


def creak_cue():
    """S_TD_RopeCreak: a random node over the five takes. The factory builds the graph; Python cannot reach a cue's nodes later, so the
    cue is only made when it is not there (the takes keep their names, a new recording needs no new cue)."""
    path = DST + "/S_TD_RopeCreak"
    takes = [eal.load_asset(DST + "/" + n) for n in CREAKS if eal.does_asset_exist(DST + "/" + n)]
    if eal.does_asset_exist(path):
        unreal.log("%s S_TD_RopeCreak is there: %s" % (TAG, eal.load_asset(path).get_class().get_name()))
        return
    f = unreal.SoundCueFactoryNew()
    f.set_editor_property("initial_sound_waves", takes)
    cue = tools.create_asset("S_TD_RopeCreak", DST, unreal.SoundCue, f)
    unreal.log("%s S_TD_RopeCreak: a cue over %d takes, %.2f s long at most, saved %s" % (TAG, len(takes), cue.get_editor_property("duration") if cue else -1.0, eal.save_asset(path)))


try:
    waves()
    creak_cue()
except Exception as e:  # noqa: an unattended editor must still quit
    unreal.log_error("%s FAILED: %s" % (TAG, e))
finally:
    if os.environ.get("TD_ROPE_SOUNDS_QUIT"):
        unreal.SystemLibrary.quit_editor()
