"""THE DROP - a small level to look at new things in, with nothing else in it. It is not part of the game; neither this script nor its levels are committed.

  q.ue("unreal/Python/td_ue_garage_dev.py", tag="[TD garage dev]", who="garage", env={"TD_DEV": "Lake43", "TD_DEV_PUT": "Lake43/SM_Lake43_Pipe:0,0,0,0;Lake43/SM_Lake43_Rim_A:0,0,246,40;...",
       "TD_DEV_SET": "Lake43/SM_Lake43_Roof:0:Glow=40", "TD_DEV_FLOOR": "0"})          makes /Game/TheDrop/Dev/L_Dev_Garage_<TD_DEV> anew; centimetres and degrees; meshes under /Game/TheDrop/Props

TD_DEV_SET gives one slot of one mesh a copy of its material in /Game/TheDrop/Dev with other numbers. TD_DEV_FLOOR: a grey floor of 60 m at that height.
"""
import os
import traceback

import unreal

TAG, HOME = "[TD garage dev]", "/Game/TheDrop/Props/"
eal, les, eas = unreal.EditorAssetLibrary, unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
try:
    level = "/Game/TheDrop/Dev/L_Dev_Garage_" + os.environ["TD_DEV"]                    # a name nobody else uses: other helpers have dev levels of their own
    if eal.does_asset_exist(level):
        les.load_level(level)
    else:
        les.new_level(level)
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor):
            eas.destroy_actor(a)
    other = {}
    for s in [s for s in os.environ.get("TD_DEV_SET", "").split(";") if s]:
        mesh, slot, numbers = s.split(":")
        base = eal.load_asset(HOME + mesh).get_material(int(slot))
        name = "MI_Dev_%s_%s" % (mesh.split("/")[-1], slot)
        path = "/Game/TheDrop/Dev/" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, "/Game/TheDrop/Dev", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, base)
        for kv in numbers.split(","):
            k, v = kv.split("=")
            mel.set_material_instance_scalar_parameter_value(i, k, float(v))
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        other[mesh] = (int(slot), i)
    n = 0
    for s in [s for s in os.environ.get("TD_DEV_PUT", "").split(";") if s]:
        mesh, at = s.split(":")
        x, y, z, yaw = (float(v) for v in at.split(","))
        if not eal.does_asset_exist(HOME + mesh):
            unreal.log_error("%s there is no %s" % (TAG, mesh))
            continue
        a = eas.spawn_actor_from_object(eal.load_asset(HOME + mesh), unreal.Vector(x, y, z), unreal.Rotator(0.0, 0.0, yaw))
        if mesh in other:
            a.static_mesh_component.set_material(*other[mesh])
        n += 1
    if os.environ.get("TD_DEV_FLOOR"):
        a = eas.spawn_actor_from_object(eal.load_asset("/Engine/BasicShapes/Cube"), unreal.Vector(0.0, 0.0, float(os.environ["TD_DEV_FLOOR"]) - 5.0), unreal.Rotator(0.0, 0.0, 0.0))
        a.set_actor_scale3d(unreal.Vector(60.0, 60.0, 0.1))
        a.static_mesh_component.set_material(0, eal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    les.save_current_level()
    unreal.log("%s %d things stand in %s" % (TAG, n, level))
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
