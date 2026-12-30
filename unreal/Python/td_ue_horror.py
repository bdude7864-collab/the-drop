# THE DROP - the hanging block isn't empty and isn't finished falling. Imports the sounds made by
# tools/make_horror_sounds.py (run it first) into /Game/TheDrop/Audio/Horror and places three ATDRandomSoundEmitters
# in and around the hanging block (folder Audio). Run with L_HalloranCourt open; re-running updates them in place.
#   py "C:/THE_DROP/unreal/Python/td_ue_horror.py"
#   Horror_Knocks  someone inside tapping on a pipe in threes, low in the block; heard within about 40 m
#   Horror_Phone   a landline ringing in a flat higher up; nobody answers
#   Horror_Groans  the whole block settling under its own weight; heard across the street
import os
import unreal

TAG = "[TD horror]"
SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "audio")
DST = "/Game/TheDrop/Audio/Horror"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".wav") and f.split("_")[2] in ("Knock", "PhoneRing", "Groan"))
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

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
block = [a.get_actor_location() for a in sub.get_all_level_actors()
         if isinstance(a, unreal.StaticMeshActor) and str(a.get_folder_path()).split("/")[-1] == "Hanging"]
lo = unreal.Vector(min(v.x for v in block), min(v.y for v in block), min(v.z for v in block))
hi = unreal.Vector(max(v.x for v in block), max(v.y for v in block), max(v.z for v in block))
mid = unreal.Vector((lo.x + hi.x) / 2.0, (lo.y + hi.y) / 2.0, (lo.z + hi.z) / 2.0)
span = unreal.Vector(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)

SETUPS = (
    # label, sound, where, box half-size, interval s, volume, pitch, inner cm, falloff cm
    ("Horror_Knocks", "S_TD_Knock", unreal.Vector(mid.x, mid.y, lo.z + 0.3 * span.z), unreal.Vector(300.0, 300.0, 150.0),
     (45.0, 120.0), (0.6, 0.9), (0.97, 1.03), 300.0, 4000.0),
    ("Horror_Phone", "S_TD_PhoneRing", unreal.Vector(mid.x + 0.25 * span.x, mid.y, lo.z + 0.55 * span.z), unreal.Vector(200.0, 200.0, 100.0),
     (120.0, 300.0), (0.5, 0.7), (0.98, 1.02), 300.0, 3500.0),
    ("Horror_Groans", "S_TD_Groan", mid, unreal.Vector(span.x / 2.0 + 300.0, span.y / 2.0 + 300.0, span.z / 2.0 + 300.0),
     (25.0, 70.0), (0.7, 1.0), (0.8, 1.1), 1000.0, 15000.0),
)
placed = []
for label, sound, where, extent, interval, volume, pitch, inner, falloff in SETUPS:
    emitter = next((a for a in sub.get_all_level_actors() if a.get_actor_label() == label), None)
    if emitter is None:
        emitter = sub.spawn_actor_from_class(unreal.TDRandomSoundEmitter, where)
        emitter.set_actor_label(label)
        emitter.set_folder_path("Audio")
    emitter.set_actor_location(where, False, False)
    emitter.get_editor_property("area").set_box_extent(extent)
    for key, value in (("sound_path", DST + "/" + sound), ("min_interval", interval[0]), ("max_interval", interval[1]),
                       ("min_volume", volume[0]), ("max_volume", volume[1]), ("min_pitch", pitch[0]), ("max_pitch", pitch[1]),
                       ("inner_radius", inner), ("falloff_distance", falloff)):
        emitter.set_editor_property(key, value)
    placed.append("%s at (%.0f, %.0f, %.0f)" % (label, where.x, where.y, where.z))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("%s %d sounds (%d imported now); %s" % (TAG, len(names), fresh, "; ".join(placed)))
