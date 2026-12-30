# THE DROP - the rim keeps crumbling: imports the placeholder rock falls made by tools/make_rockfall_sounds.py (run it
# first) and puts one ATDRandomSoundEmitter (Audio/Rockfalls_Rim) in the hole under the hanging block, so every 30-90 s
# a piece of the edge lets go somewhere below the street. Run with L_HalloranCourt open; re-running updates it.
#   py "C:/THE_DROP/unreal/Python/td_ue_rockfalls.py"
import os
import unreal

TAG = "[TD rockfalls]"
SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "audio")
DST = "/Game/TheDrop/Audio/Ambience"
LABEL = "Rockfalls_Rim"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
names = sorted(f[:-4] for f in os.listdir(SRC) if f.startswith("S_TD_Rockfall_") and f.endswith(".wav"))
fresh = 0
for name in names:
    src = os.path.join(SRC, name + ".wav")
    st = os.stat(src)
    stamp = "%d:%d" % (st.st_size, int(st.st_mtime))
    path = DST + "/" + name
    if eal.does_asset_exist(path) and eal.get_metadata_tag(eal.load_asset(path), "TD_SourceStamp") == stamp:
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
    eal.set_metadata_tag(wave, "TD_SourceStamp", stamp)
    eal.save_asset(path)
    fresh += 1

# Under the hanging block: the box spans its footprint and hangs 5-25 m below the street, where the rim gives way.
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
hanging = [a for a in sub.get_all_level_actors()
           if isinstance(a, unreal.StaticMeshActor) and str(a.get_folder_path()).split("/")[-1] == "Hanging"]
if hanging:
    xs = [a.get_actor_location().x for a in hanging]
    ys = [a.get_actor_location().y for a in hanging]
    center = unreal.Vector((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0, -1500.0)
    extent = unreal.Vector((max(xs) - min(xs)) / 2.0 + 1000.0, (max(ys) - min(ys)) / 2.0 + 1000.0, 1000.0)
else:
    center, extent = unreal.Vector(7000.0, 0.0, -1500.0), unreal.Vector(3000.0, 3000.0, 1000.0)
    unreal.log_warning("%s no Hanging folder: placed at a guess" % TAG)

emitter = next((a for a in sub.get_all_level_actors() if a.get_actor_label() == LABEL), None)
if emitter is None:
    emitter = sub.spawn_actor_from_class(unreal.TDRandomSoundEmitter, center)
    emitter.set_actor_label(LABEL)
    emitter.set_folder_path("Audio")
emitter.set_actor_location(center, False, False)
emitter.get_editor_property("area").set_box_extent(extent)
emitter.set_editor_property("min_interval", 30.0)
emitter.set_editor_property("max_interval", 90.0)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("%s %d sounds (%d imported now); %s at %s, box half-size %s" % (TAG, len(names), fresh, LABEL, center, extent))
