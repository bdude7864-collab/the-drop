"""THE DROP - mission 4.5: puts the three strips of falling water on, which turn towards the eye. After td_ue_up_look.py; td_ue_up_floor.py does the same when the place is built anew."""
import unreal

TAG = "[TD up falls]"
UP = "/Game/TheDrop/Props/Up45/"
eal = unreal.EditorAssetLibrary
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/TheDrop/Maps/L_M4_WhiteFloor")
n = 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    name = a.get_actor_label()
    if name.startswith("Fall_") and name[5:].isdigit() and isinstance(a, unreal.StaticMeshActor):
        m = eal.load_asset(UP + "MI_Up45_Fall_" + name[5:])
        c = a.static_mesh_component
        old = c.get_material(0)
        if m is not None:
            c.set_material(0, m)
            c.set_editor_property("bounds_scale", 1.1)
            s = a.get_actor_scale3d()
            a.set_actor_scale3d(unreal.Vector(1.7 * (1.5 + 0.7 * int(name[5:])), s.y, s.z))          # as wide as the material's Span, for the drops at its sides
            n += 1
        unreal.log_warning("%s %s: %s -> %s at %s, scale %s, foot %.0f" % (TAG, name, old.get_name() if old else None, m.get_name() if m else "MISSING", a.get_actor_location(), a.get_actor_scale3d(), a.get_actor_bounds(False)[0].z - a.get_actor_bounds(False)[1].z))
les.save_current_level()
unreal.log_warning("%s done: %d" % (TAG, n))
