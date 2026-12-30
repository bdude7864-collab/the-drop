"""THE DROP - recorded human movement for our own people: Epic's mannequin animations (they came with the project's template) on a MetaHuman's body.

  q.ue("unreal/Python/td_ue_retarget.py", tag="[TD move]", who="lead", level=False, env={"TD_NAME": "Looter"}, timeout=900)

Makes /Game/TheDrop/Characters/Move/: IK_TD_Mannequin and IK_TD_Human (bone chains found by Unreal itself), RTG_TD_Human (the retargeter), and for
the person in TD_NAME the sequences in WANT, in /Game/TheDrop/Characters/<Name>/Move, with the feet where they were recorded and the root held at the origin:
the game moves the person. It logs each loop's own speed over the ground, which the game needs to run it without sliding feet.
For somebody whose clips lie elsewhere: TD_DEST (the folder), TD_STEM (AS_TD_Hale_Crew) and TD_ONLY (Walk).
"""
import os

import unreal

NAME = os.environ.get("TD_NAME", "Looter")
RIGS = "/Game/TheDrop/Characters/Move"
DEST = os.environ.get("TD_DEST", "/Game/TheDrop/Characters/%s/Move" % NAME)
STEM = os.environ.get("TD_STEM", "AS_TD_%s" % NAME)
MAN = "/Game/Characters/Mannequins/"
HUMAN = "/Game/TheDrop/Characters/MetaHumans/Built/%s/Body/SKM_MHC_%s_BodyMesh" % (NAME, NAME)
WANT = {"Anims/Unarmed/MM_Idle": "Idle", "Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd": "Walk", "Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd": "Run", "Anims/Pistol/MF_Pistol_Idle_ADS": "Aim"}
WANT = {k: v for k, v in WANT.items() if v in os.environ.get("TD_ONLY", v).split(",")}
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
SOURCE, TARGET = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET


def log(m):
    unreal.log("[TD move] " + str(m))


def made(name, cls, factory):
    """The one that is there, or a new one: an asset that was just deleted cannot be made again in the same session."""
    a = eal.load_asset(RIGS + "/" + name) if eal.does_asset_exist(RIGS + "/" + name) else tools.create_asset(name, RIGS, cls, factory)
    if a is None:
        raise RuntimeError("could not make " + name)
    return a


def rig(name, mesh):
    r = made(name, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(r)
    c.set_skeletal_mesh(mesh)
    log("%s: chains %s, full body %s" % (name, c.apply_auto_generated_retarget_definition(), c.apply_auto_fbik()))
    log("%s has %s, root %s" % (name, [str(x.get_editor_property("chain_name")) for x in c.get_retarget_chains()], c.get_retarget_root()))
    eal.save_loaded_asset(r, False)
    return r


def retargeter(a, b, man, human):
    r = made("RTG_TD_Human", unreal.IKRetargeter, unreal.IKRetargetFactory())
    c = unreal.IKRetargeterController.get_controller(r)
    log([n for n in dir(c) if not n.startswith("_") and ("op" in n or "chain" in n or "align" in n or "rig" in n or "mesh" in n)])
    c.set_ik_rig(SOURCE, a)
    c.set_ik_rig(TARGET, b)
    c.set_preview_mesh(SOURCE, man)
    c.set_preview_mesh(TARGET, human)
    if hasattr(c, "add_default_ops"):
        c.remove_all_ops() if hasattr(c, "remove_all_ops") else None
        c.add_default_ops()
    for f in ("assign_ik_rig_to_all_ops",):
        if hasattr(c, f):
            getattr(c, f)(SOURCE, a)
            getattr(c, f)(TARGET, b)
    c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    c.auto_align_all_bones(TARGET)
    eal.save_loaded_asset(r, False)
    return r


def speed(seq):
    """Centimetres a second the root travels in the recording."""
    n = unreal.AnimationLibrary.get_num_frames(seq)
    p = [unreal.AnimationLibrary.get_bone_pose_for_frame(seq, "root", f, False).translation for f in (0, n)]
    return (p[1] - p[0]).length() / max(seq.get_play_length(), 0.01), n

def feet(seq):
    """Where the feet are, frame by frame, in centimetres before the hips and above the ground: the game needs the moment the left one comes down."""
    pose, after = unreal.AnimationLibrary.get_bone_pose_for_frame, unreal.MathLibrary.compose_transforms
    rows = []
    for f in range(unreal.AnimationLibrary.get_num_frames(seq) + 1):
        hips, row = pose(seq, "pelvis", f, False), []
        for side in ("_l", "_r"):
            t = pose(seq, "foot" + side, f, False)
            for bone in ("calf", "thigh"):
                t = after(t, pose(seq, bone + side, f, False))
            t = after(t, hips)
            row += [t.translation.y - hips.translation.y, t.translation.z]
        rows.append(row)
    n = len(rows) - 1
    for side, k in (("left", 0), ("right", 2)):
        log("%s foot farthest ahead in frames %s of %d" % (side, [f for f in range(n) if rows[f][k] > 10.0 and rows[f][k] >= rows[f - 1 if f else n - 1][k] and rows[f][k] > rows[f + 1][k]], n))
    for a in range(0, n + 1, 12):
        log("feet, left ahead/up right ahead/up: " + "  ".join("%d: %.0f/%.0f %.0f/%.0f" % ((a + i,) + tuple(r)) for i, r in enumerate(rows[a:a + 12])))


try:
    man, human = eal.load_asset(MAN + "Meshes/SKM_Manny_Simple"), eal.load_asset(HUMAN)
    assert man is not None and human is not None, (man, human)
    r = retargeter(rig("IK_TD_Mannequin", man), rig("IK_TD_Human", human), man, human)
    log(unreal.IKRetargetBatchOperation.duplicate_and_retarget.__doc__)
    for left in [a for a in eal.list_assets(MAN + "Anims", recursive=True) if "/TDTMP_" in a]:      # from a run that broke off
        eal.delete_asset(left)
    for path, short in WANT.items():
        was = eal.load_asset(MAN + path)
        cm, frames = speed(was)
        log("%s: %.2f s, %d frames, %.0f cm/s over the ground, root motion %s" % (path, was.get_play_length(), frames, cm, was.get_editor_property("enable_root_motion")))
        got = unreal.IKRetargetBatchOperation.duplicate_and_retarget([eal.find_asset_data(MAN + path)], man, human, r, search="", replace="", prefix="TDTMP_", suffix="")
        new = [g for g in got if g.asset_class_path.asset_name == "AnimSequence"]
        assert new, "nothing came back for " + path
        to = "%s/%s_%s" % (DEST, STEM, short)
        if eal.does_asset_exist(to):
            eal.delete_asset(to)
        if not eal.rename_asset(str(new[0].package_name), to):
            raise RuntimeError("%s did not become %s" % (new[0].package_name, to))
        for g in got:
            if g.asset_class_path.asset_name != "AnimSequence" and str(g.asset_name).startswith("TDTMP_"):
                eal.delete_asset(str(g.package_name))
        s = eal.load_asset(to)
        s.set_editor_property("enable_root_motion", False)
        s.set_editor_property("force_root_lock", True)
        unreal.AnimationLibrary.remove_all_animation_notify_tracks(s)
        eal.save_loaded_asset(s, False)
        cm, frames = speed(s)
        log("%s: %.2f s, %d frames, %.0f cm/s, skeleton %s" % (to, s.get_play_length(), frames, cm, s.get_editor_property("skeleton").get_name()))
        if short == "Walk":
            feet(s)
    log("done")
except Exception as e:  # noqa: the editor must still quit
    import traceback
    unreal.log_error("[TD move] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
