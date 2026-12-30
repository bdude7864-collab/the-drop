"""THE DROP - 3.5: the core is a whole one, wet and striped (blender/crypt31/td_crypt31_core.py), and not a white stick. In L_M3_BathtubRing, without building it anew.

  tools\td ue unreal/Python/td_ue_ring35_core.py --tag "[TD core35]"
"""
import unreal

LEVEL, CORE = "/Game/TheDrop/Maps/L_M3_BathtubRing", "/Game/TheDrop/Props/Crypt31/SM_Crypt31_Core"


def log(m):
    unreal.log("[TD core35] %s" % m)


les, eas = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mesh = unreal.EditorAssetLibrary.load_asset(CORE)
if mesh is None or not les.load_level(LEVEL):
    log("FAILED: no %s or no level" % CORE)
else:
    done = 0
    for a in eas.get_all_level_actors():
        if not a.get_actor_label().endswith("CoreRod"):
            continue
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        was, box = c.get_editor_property("static_mesh"), mesh.get_bounding_box()
        c.set_static_mesh(mesh)
        c.set_editor_property("override_materials", [])
        r = a.get_actor_rotation()
        a.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=r.yaw), False)
        done += 1
        log("%s: %s for %s, %.1f x %.1f x %.1f cm, at %s" % (a.get_actor_label(), mesh.get_name(), was.get_name() if was else "-", box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z, a.get_actor_location()))
    if done == 1 and les.save_current_level():
        log("saved")
    else:
        log("FAILED: %d of them" % done)
unreal.SystemLibrary.quit_editor()
