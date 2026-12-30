# THE DROP - lists what each static mesh actor in the open level renders with (diagnostic).
# Console:  py "C:/THE_DROP/unreal/Python/td_ue_material_check.py"
import collections
import unreal

TAG = "[TD matcheck]"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
by_material = collections.Counter()
overrides = 0
samples = []
for a in actors:
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = comp.static_mesh
        if mesh is None:
            continue
        if len(comp.get_editor_property("override_materials")) > 0:
            overrides += 1
        for i in range(comp.get_num_materials()):
            m = comp.get_material(i)
            by_material[m.get_path_name() if m else "None"] += 1
        if len(samples) < 5:
            m0 = comp.get_material(0)
            samples.append("%s / %s / %s" % (a.get_actor_label(), mesh.get_name(), m0.get_name() if m0 else None))
unreal.log("%s components with override materials: %d" % (TAG, overrides))
for path, n in by_material.most_common(15):
    unreal.log("%s %5d x %s" % (TAG, n, path))
for s in samples:
    unreal.log("%s sample: %s" % (TAG, s))
