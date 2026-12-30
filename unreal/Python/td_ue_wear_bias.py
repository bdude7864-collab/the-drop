# THE DROP - extra depth wear for a story reason, per outliner folder: Custom Primitive Data 0 on every static mesh in
# it, which the kit materials add to the wear their depth gives (MF wear = sqrt(depth / 650 m) + bias, clamped 0..1).
#   py "C:/THE_DROP/unreal/Python/td_ue_wear_bias.py"                  (the hanging block: 0.1)
#   py "C:/THE_DROP/unreal/Python/td_ue_wear_bias.py" Hanging 0.1
# Matches blender/td_depth_wear.py, which gives the collapsed block (ASM_HC_Hanging) td_wear_bias 0.1: torn out of the
# ground, it has had the grime of the hole on it. Saves the level.
import sys
import unreal

TAG = "[TD bias]"
folder = sys.argv[1] if len(sys.argv) > 1 else "Hanging"
bias = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1

actors = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
          if isinstance(a, unreal.StaticMeshActor) and str(a.get_folder_path()).split("/")[-1] == folder]
count = 0
for actor in actors:
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        data = unreal.CustomPrimitiveData()
        data.set_editor_property("data", [bias])
        comp.set_editor_property("custom_primitive_data", data)
        count += 1
if actors:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("%s wear bias %.2f on %d meshes in %d actors of folder %s" % (TAG, bias, count, len(actors), folder))
