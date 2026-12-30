"""THE DROP - for pictures of the car park: td_ue_look.py calls before() ahead of each one (TD_HOOK=td_ue_garage_look). A view whose name begins with "on" has the strips lit,
"on2" the first two bays only; all others have them dead. Saves nothing."""
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
S = {"mid": {}}


def before(view):
    if not S["mid"]:                                                 # a capture asks for no textures of its own: load them all
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        unreal.SystemLibrary.execute_console_command(w, "r.TextureStreaming 0")
    bays = 0 if not view.startswith("on") else int(view[2]) if view[2:3].isdigit() else 4
    for a in eas.get_all_level_actors():
        tags = [str(t) for t in a.tags]
        bay = next((int(t[-1]) for t in tags if t.startswith("GarageBay")), 0)
        if "GarageLamp" in tags:
            a.point_light_component.set_visibility(bay <= bays)
        if "GarageStrip" in tags:
            c = a.static_mesh_component
            if a not in S["mid"]:
                S["mid"][a] = c.create_dynamic_material_instance(1, c.get_material(1))
            dead = a.get_actor_label().endswith("_3L")
            S["mid"][a].set_scalar_parameter_value("Glow", 1.0 if bay <= bays and not dead else 0.0)
