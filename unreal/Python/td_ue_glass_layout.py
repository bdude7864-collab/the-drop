# THE DROP - the glass layout of one mesh (sections, their boxes and the gaps between them), to see how
# td_ue_glass_place.py should split it into panes:
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_layout.py" SM_HC_Door_Entrance
import sys
import unreal

TAG = "[TD glass layout]"
NAME = sys.argv[1] if len(sys.argv) > 1 else "SM_HC_Door_Entrance"
reg = unreal.AssetRegistryHelpers.get_asset_registry()
mesh = next((a.get_asset() for a in reg.get_assets_by_path("/Game", recursive=True)
             if str(a.asset_name) == NAME and str(a.asset_class_path.asset_name) == "StaticMesh"), None)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for s in range(mesh.get_num_sections(0)):
    slot = sms.get_lod_material_slot(mesh, 0, s)
    sm = mesh.static_materials[slot]
    if "Glass" not in str(sm.material_slot_name):
        continue
    sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, s)
    verts, tris = list(sec[0]), list(sec[1])
    # connected pieces: union triangles that share a vertex position
    parent = list(range(len(verts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    key = {}
    for i, v in enumerate(verts):
        k = (round(v.x, 1), round(v.y, 1), round(v.z, 1))
        if k in key:
            parent[find(i)] = find(key[k])
        else:
            key[k] = i
    for t in range(0, len(tris), 3):
        a, b, c = find(tris[t]), find(tris[t + 1]), find(tris[t + 2])
        parent[b] = a
        parent[c] = a
    groups = {}
    for i, v in enumerate(verts):
        groups.setdefault(find(i), []).append(v)
    boxes = []
    for g in groups.values():
        boxes.append([round(min(v.x for v in g), 1), round(min(v.y for v in g), 1), round(min(v.z for v in g), 1),
                      round(max(v.x for v in g), 1), round(max(v.y for v in g), 1), round(max(v.z for v in g), 1)])
    unreal.log("%s %s section %d: %d verts, %d pieces: %s" % (TAG, NAME, s, len(verts), len(boxes), sorted(boxes)))
