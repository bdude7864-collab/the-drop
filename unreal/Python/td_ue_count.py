"""THE DROP - what a level asks of the drawing thread: how many things to draw it has, of what kind, and which models stand there most often.

  q.ue("unreal/Python/td_ue_count.py", tag="[TD count]", who="lead", env={"TD_COUNT": "L_M4_Rim"}, level=True, last=60)

Every primitive component costs the drawing thread something in every picture, whether it is seen or not; a thousand of the same thing in one instanced
component cost as much as one.
"""
import collections
import os
import traceback

import unreal

TAG = "[TD count]"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def main():
    for level in os.environ["TD_COUNT"].split(","):
        if not les.load_level("/Game/TheDrop/Maps/" + level):
            raise RuntimeError("no level " + level)
        kinds, meshes, levels, sizes, casts, moves, wpo = (collections.Counter() for _ in range(7))
        instances = 0
        for a in eas.get_all_level_actors():
            for c in a.get_components_by_class(unreal.PrimitiveComponent):
                if not c.get_editor_property("visible") or a.get_editor_property("hidden"):
                    kinds["(hidden)"] += 1
                    continue
                k = c.get_class().get_name()
                kinds[k] += 1
                levels[a.get_outer().get_outer().get_name() if a.get_outer() else "?"] += 1
                if isinstance(c, unreal.InstancedStaticMeshComponent):
                    instances += c.get_instance_count()
                elif isinstance(c, unreal.StaticMeshComponent):
                    m = c.get_editor_property("static_mesh")
                    if m is not None:
                        meshes[m.get_name()] += 1
                        o, e, r = unreal.SystemLibrary.get_component_bounds(c)
                        sizes["under 0.3 m" if r < 15 else "under 1 m" if r < 50 else "under 4 m" if r < 200 else "under 16 m" if r < 800 else "bigger"] += 1
                        casts["shadow" if c.get_editor_property("cast_shadow") else "none"] += 1
                        moves[str(c.get_editor_property("mobility")).split(".")[-1].split(":")[0]] += 1
        say = lambda t, c, n=14: unreal.log("%s %s, %s: %s" % (TAG, level, t, ", ".join("%s %d" % x for x in c.most_common(n))))
        say("kinds", kinds)
        say("levels", levels)
        say("single models by size", sizes)
        say("their shadows", casts)
        say("mobility", moves)
        unreal.log("%s %s, %d instances in instanced components; %d different single models, %d of them five times or more, which are %d components" % (TAG, level, instances, len(meshes), len([1 for n in meshes.values() if n >= 5]), sum(n for n in meshes.values() if n >= 5)))
        say("most often", meshes, 70)


try:
    main()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
unreal.SystemLibrary.quit_editor()
