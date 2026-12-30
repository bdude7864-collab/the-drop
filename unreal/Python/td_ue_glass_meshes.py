# THE DROP - which static meshes in the open level have glass sections, how many of each are placed, and their size:
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_meshes.py"
import collections
import unreal

TAG = "[TD glass meshes]"
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
count = collections.Counter()
info = {}
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        mesh = comp.static_mesh
        if mesh is None:
            continue
        name = mesh.get_name()
        if name not in info:
            slots = []
            for s in range(mesh.get_num_sections(0)):
                slot = sms.get_lod_material_slot(mesh, 0, s)
                sm = mesh.static_materials[slot]
                mat = sm.material_interface.get_name() if sm.material_interface else ""
                if "Glass" in str(sm.material_slot_name) or "Glass" in mat:
                    slots.append("%s/%s" % (sm.material_slot_name, mat))
            b = mesh.get_bounding_box()
            info[name] = (slots, [round(b.max.x - b.min.x), round(b.max.y - b.min.y), round(b.max.z - b.min.z)])
        if info[name][0]:
            count[name] += 1
for name, n in sorted(count.items()):
    unreal.log("%s %s x%d glass %s size %s" % (TAG, name, n, info[name][0], info[name][1]))
