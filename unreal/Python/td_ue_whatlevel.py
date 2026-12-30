# What a level itself consists of, without what it streams in: TD_LEVEL. Folders with their labels, short, and every actor that is no plain mesh.
import collections
import os
import unreal
L = "[TD what] "
path = os.environ["TD_LEVEL"]
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(path)
f, odd = collections.defaultdict(list), []
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a.get_outermost().get_name() != path:
        continue
    f[str(a.get_folder_path())].append(a.get_actor_label())
    if not isinstance(a, (unreal.StaticMeshActor, unreal.DecalActor)):
        odd.append("%s|%s" % (a.get_actor_label(), a.get_class().get_name()))
for k, n in sorted(f.items()):
    unreal.log(L + "%s %d: %s" % (k, len(n), ", ".join(sorted(n)[:6])))
unreal.log(L + "odd " + ", ".join(odd))
