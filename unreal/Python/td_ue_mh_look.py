"""THE DROP - what an assembled MetaHuman blueprint is made of: components, meshes, animation classes, leader poses.

  q.ue("unreal/Python/td_ue_mh_look.py", tag="[TD look]", who="lead", env={"TD_NAMES": "Ruiz"}, timeout=600)
"""
import os

import unreal

BASE = "/Game/TheDrop/Characters/MetaHumans/Built/%s/BP_%s"


def log(m):
    unreal.log("[TD look] " + m)


try:
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for n in os.environ.get("TD_NAMES", "Ruiz").split(","):
        cls = unreal.EditorAssetLibrary.load_blueprint_class(BASE % (n, n))
        a = eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0))
        log("%s: class %s, parent %s" % (n, cls.get_name(), type(a).__mro__[1].__name__))
        for c in a.get_components_by_class(unreal.ActorComponent):
            t = "%s (%s)" % (c.get_name(), type(c).__name__)
            if isinstance(c, unreal.SceneComponent):
                p = c.get_attach_parent()
                t += " on %s, at %s %s, seen %s" % (p.get_name() if p else None, c.get_editor_property("relative_location"), c.get_editor_property("relative_rotation"), c.is_visible())
            if isinstance(c, unreal.SkeletalMeshComponent):
                mesh = c.get_skinned_asset()
                lead = c.get_editor_property("leader_pose_component") if hasattr(c, "leader_pose_component") else "?"
                t += " | mesh %s skeleton %s | anim %s %s | leader %s | slots %s | lods %s" % (mesh.get_path_name() if mesh else None, mesh.get_editor_property("skeleton").get_path_name() if mesh else None, c.get_editor_property("animation_mode"), c.get_editor_property("anim_class"), lead, [str(s) for s in c.get_material_slot_names()], mesh.get_editor_property("lod_info").__len__() if mesh and hasattr(mesh, "lod_info") else "?")
            elif isinstance(c, unreal.GroomComponent):
                g = c.get_editor_property("groom_asset")
                t += " | groom %s binding %s" % (g.get_name() if g else None, c.get_editor_property("binding_asset").get_name() if c.get_editor_property("binding_asset") else None)
            log("  " + t)
        eas.destroy_actor(a)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for k in ("AnimSequence", "PoseAsset", "AnimBlueprint", "IKRigDefinition", "IKRetargeter"):
        f = unreal.ARFilter(class_names=[k], package_paths=["/Game", "/MetaHumanCharacter"], recursive_paths=True)
        r = [str(x.package_name) for x in ar.get_assets(f)]
        log("%s: %d %s" % (k, len(r), r[:60]))
except Exception:
    import traceback
    unreal.log_error("[TD look] FAILED: " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
