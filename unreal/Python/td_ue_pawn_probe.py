"""Read-only: the player Blueprint's camera and first-person mesh (asset, anim class, attachment), and where the arm and
finger bones of that mesh sit in its reference pose (component space, cm)."""
import unreal

TAG = "[TD probe]"
BONES = ("root", "pelvis", "spine_05", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
         "index_01_l", "index_02_l", "index_03_l", "middle_01_l", "pinky_01_l", "thumb_01_l", "thumb_02_l",
         "upperarm_r", "lowerarm_r", "hand_r", "middle_01_r", "index_01_r", "pinky_01_r", "thumb_01_r")


def short(v):
    return "(%.1f, %.1f, %.1f)" % (v.x, v.y, v.z)


reg = unreal.AssetRegistryHelpers.get_asset_registry()
bp = None
for a in reg.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "Blueprint")):
    if str(a.asset_name) == "BP_FirstPersonCharacter":
        bp = a.get_asset()
mesh = None
if bp:
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
        o = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(d)
        if isinstance(o, (unreal.CameraComponent, unreal.SkeletalMeshComponent)):
            parent = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(
                unreal.SubobjectDataBlueprintFunctionLibrary.get_parent_handle(d)) if hasattr(unreal.SubobjectDataBlueprintFunctionLibrary, "get_parent_handle") else None
            info = [o.get_name(), "loc=" + short(o.get_editor_property("relative_location")),
                    "rot=%s" % o.get_editor_property("relative_rotation"),
                    "socket=%s" % o.get_editor_property("attach_socket_name") if hasattr(o, "attach_socket_name") else ""]
            if isinstance(o, unreal.SkeletalMeshComponent):
                sm = o.get_editor_property("skeletal_mesh_asset")
                ac = o.get_editor_property("anim_class")
                info += ["mesh=%s" % (sm.get_path_name() if sm else None), "anim=%s" % (ac.get_path_name() if ac else None)]
                if "FirstPerson" in o.get_name():
                    mesh = sm
            unreal.log("%s %s" % (TAG, " | ".join(info)))
if mesh:
    skel = mesh.get_editor_property("skeleton")
    pose = unreal.AnimPoseExtensions.get_reference_pose(skel)
    names = [str(n) for n in unreal.AnimPoseExtensions.get_bone_names(pose)]
    unreal.log("%s bones %d; fingers present: %s" % (TAG, len(names), [n for n in names if n.endswith("_l") and n.startswith(("index", "thumb"))]))
    for b in BONES:
        if b in names:
            t = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD)
            unreal.log("%s %s %s rot %s" % (TAG, b, short(t.translation), t.rotation.rotator()))
