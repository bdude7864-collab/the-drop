"""Read-only: material slots of the player's first-person arms mesh and the parameters of their material instances."""
import unreal

TAG = "[TD probe]"
mesh = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
mats = []
for sm in mesh.get_editor_property("materials"):
    mi = sm.get_editor_property("material_interface")
    unreal.log("%s slot %s -> %s" % (TAG, sm.get_editor_property("material_slot_name"), mi.get_path_name() if mi else None))
    mats.append(mi)
for path in ("/Game/FirstPerson/MI_FirstPersonColorway",):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mats.append(unreal.load_asset(path))
mel = unreal.MaterialEditingLibrary
for mi in mats:
    if not isinstance(mi, unreal.MaterialInstance):
        continue
    parent = mi.get_editor_property("parent")
    unreal.log("%s %s parent %s" % (TAG, mi.get_name(), parent.get_path_name() if parent else None))
    for n in mel.get_vector_parameter_names(mi):
        unreal.log("%s   vec %s = %s" % (TAG, n, mel.get_material_instance_vector_parameter_value(mi, n)))
    for n in mel.get_scalar_parameter_names(mi):
        unreal.log("%s   scalar %s = %.3f" % (TAG, n, mel.get_material_instance_scalar_parameter_value(mi, n)))
    for n in mel.get_texture_parameter_names(mi):
        t = mel.get_material_instance_texture_parameter_value(mi, n)
        unreal.log("%s   tex %s = %s" % (TAG, n, t.get_name() if t else None))
