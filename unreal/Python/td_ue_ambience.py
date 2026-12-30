# THE DROP - the outdoor ambience bed for Halloran Court: imports the placeholder loop made by
# tools/make_ambience_sounds.py (run it first) and puts it in the open level as one looping, non-positional
# AmbientSound (Audio/Ambience_HalloranCourt). Run with L_HalloranCourt open; re-running updates it in place.
#   py "C:/THE_DROP/unreal/Python/td_ue_ambience.py" [volume]
import os
import sys
import unreal

TAG = "[TD ambience]"
NAME = "S_TD_Amb_HalloranCourt"
SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "audio", NAME + ".wav")
DST = "/Game/TheDrop/Audio/Ambience"
LABEL = "Ambience_HalloranCourt"
VOLUME = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5

eal = unreal.EditorAssetLibrary
path = DST + "/" + NAME
st = os.stat(SRC)
stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
if not (eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", SRC)
    task.set_editor_property("destination_path", DST)
    task.set_editor_property("destination_name", NAME)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = eal.load_asset(path)
    imported.set_editor_property("looping", True)
    eal.set_metadata_tag(imported, "TD_SourceStamp", stamp)
    eal.save_asset(path)
sound = eal.load_asset(path)

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
amb = next((a for a in actors.get_all_level_actors() if a.get_actor_label() == LABEL), None)
if amb is None:
    amb = actors.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(0.0, 0.0, 300.0))
    amb.set_actor_label(LABEL)
    amb.set_folder_path("Audio")
comp = amb.get_editor_property("audio_component")
comp.set_editor_property("sound", sound)
comp.set_editor_property("volume_multiplier", VOLUME)
comp.set_editor_property("allow_spatialization", False)   # the air all around you, not a point in the street
comp.set_editor_property("auto_activate", True)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("%s %s plays %s (looping %s, %d ch) at volume %.2f" % (
    TAG, LABEL, NAME, sound.get_editor_property("looping"), sound.get_editor_property("num_channels"), VOLUME))
