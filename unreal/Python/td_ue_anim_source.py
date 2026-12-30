"""THE DROP - whose bones a clip was made for. A clip that does not say so is taken for one of the shared skeleton's own size, and on a taller person
the engine then stretches every bone once more: until Dec 23 everybody's arms were a fifth too long in their idle loops. Every clip under
/Game/TheDrop/Characters that names nobody gets the clothes' mesh beside it (or, for the clips in <Name>/Move, the one in <Name>/Kit) as its source.
    q.ue("unreal/Python/td_ue_anim_source.py", tag="[TD source]", who="...", level=False, env={"TD_FIX": "1"})      without TD_FIX it only measures
"""
import os

import unreal

FIX = os.environ.get("TD_FIX") == "1"
CHECK = (("thigh_r", "calf_r"), ("upperarm_r", "lowerarm_r"), ("spine_03", "spine_05"))
ROOT = "/Game/TheDrop/Characters"
eal = unreal.EditorAssetLibrary


def lengths(clip, mesh):
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property("optional_skeletal_mesh", mesh)
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, 1.0, o)
    out = []
    for a, b in CHECK:
        p, r = (unreal.AnimPoseExtensions.get_bone_pose(pose, n, unreal.AnimPoseSpaces.WORLD).translation for n in (a, b))
        out.append((p - r).length())
    return out


def clothes(folder):
    """The mesh of the one a clip in this folder belongs to."""
    for at in (folder, folder.rsplit("/", 1)[0] + "/Kit"):
        if not eal.does_directory_exist(at):
            continue
        for p in eal.list_assets(at, recursive=False):
            if p.split("/")[-1].startswith("SKM_"):
                m = eal.load_asset(p)
                if isinstance(m, unreal.SkeletalMesh):
                    return m
    return None


reg = unreal.AssetRegistryHelpers.get_asset_registry()
clips = [a for a in reg.get_assets_by_path(ROOT, recursive=True) if str(a.asset_class_path.asset_name) == "AnimSequence" and "/MetaHumans/" not in str(a.package_name) and "/Anims/" not in str(a.package_name)]
fixed, fine, lost = 0, 0, []
for a in sorted(clips, key=lambda a: str(a.package_name)):
    clip = a.get_asset()
    if clip.get_editor_property("retarget_source_asset") is not None:
        fine += 1
        continue
    mesh = clothes(str(a.package_path))
    if mesh is None:
        lost.append(str(a.package_name))
        continue
    before = lengths(clip, mesh)
    text = "%s on %s: thigh %.1f arm %.1f chest %.1f" % (a.asset_name, mesh.get_name(), *before)
    if FIX:
        clip.set_editor_property("retarget_source_asset", mesh)
        eal.save_loaded_asset(clip, False)
        text += " -> %.1f %.1f %.1f" % tuple(lengths(clip, mesh))
        fixed += 1
    unreal.log("[TD source] " + text)
unreal.log("[TD source] %d mended, %d had one, nobody found for: %s" % (fixed, fine, lost))
unreal.SystemLibrary.quit_editor()
