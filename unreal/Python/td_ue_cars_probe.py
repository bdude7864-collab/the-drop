# THE DROP - read-only: every car in L_HalloranCourt that is not one of TD_City's instanced Sketchfab cars.
import unreal
TAG = "[TD cars]"
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/TheDrop/Maps/L_HalloranCourt")
n = 0
for a in eas.get_all_level_actors():
    comps = a.get_components_by_class(unreal.StaticMeshComponent)
    for c in comps:
        m = c.get_editor_property("static_mesh")
        if m is None:
            continue
        nm = m.get_name()
        if "car" in nm.lower() or "van" in nm.lower() or "taxi" in nm.lower():
            if a.get_actor_label() == "TD_City" and nm.startswith("SM_City_Car") and nm != "SM_City_Car":
                continue
            n += 1
            if n <= 25:
                unreal.log("%s %s / %s (%s) at %s" % (TAG, a.get_actor_label(), c.get_name(), nm, a.get_actor_location()))
unreal.log("%s %d other car meshes" % (TAG, n))
