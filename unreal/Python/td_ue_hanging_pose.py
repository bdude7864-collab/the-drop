"""THE DROP - re-pose the hanging block in L_HalloranCourt from HC_Hanging_layout.json, without re-importing.

The block used to pivot 26 degrees on the rim, which lifted its whole street side out of the ground like a seesaw.
It now leans 10 degrees back into the hole on its street-side footing (td_hc_hanging.py: PIVOT_Y, TILT). This moves
every actor of the block by one rigid motion, from the pose PIV_HC_Hinge has now to the one in the layout
(hinge_blender_m, tilt_about_x_deg): the kit pieces and the debris inside (folders HalloranCourt/Hanging and
HalloranCourt/Debris), their glass panes (Glass_Hanging_*) and the sounds inside the block (Horror_*). Nothing else
about them changes (wear bias, glass settings, the rooms behind the windows). Running it again once the pose matches
moves nothing.

Headless:
  UnrealEditor-Cmd.exe TheDrop.uproject -run=pythonscript -script="C:/THE_DROP/unreal/Python/td_ue_hanging_pose.py" -unattended -nosplash -nop4
"""
import json
import os

import unreal

TAG = "[TD hang]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAYOUT = os.path.join(ROOT, "export", "HalloranCourt", "HC_Hanging_layout.json")
ML = unreal.MathLibrary


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def xf(loc=None, rot=None):
    return unreal.Transform(location=loc or unreal.Vector(0.0, 0.0, 0.0), rotation=rot or unreal.Rotator(0.0, 0.0, 0.0),
                            scale=unreal.Vector(1.0, 1.0, 1.0))


def building_to_world(loc, rot):
    """The block's own frame (as built, upright) -> world, for a pivot at loc turned by rot: p -> H + R (p - H)."""
    return ML.compose_transforms(ML.compose_transforms(xf(loc=unreal.Vector(-loc.x, -loc.y, -loc.z)), xf(rot=rot)),
                                 xf(loc=loc))


def belongs_to_block(a):
    label = a.get_actor_label()
    folder = str(a.get_folder_path())
    if folder.startswith("HalloranCourt") and folder.split("/")[-1] in ("Hanging", "Debris"):
        return True
    return label.startswith("Glass_Hanging_") or label.startswith("Horror_")


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(LEVEL)
    with open(LAYOUT) as fh:
        layout = json.load(fh)
    hx, hy, hz = layout["hinge_blender_m"]
    new_loc = unreal.Vector(100.0 * hx, -100.0 * hy, 100.0 * hz)
    # Blender's turn about X becomes the same roll in Unreal (td_ue_import.hinge_placement, tested)
    new_rot = unreal.Rotator(roll=float(layout["tilt_about_x_deg"]), pitch=0.0, yaw=0.0)
    actors = eas.get_all_level_actors()
    piv = next((a for a in actors if a.get_actor_label() == "PIV_HC_Hinge"), None)
    if piv is None:
        unreal.log_error("%s no PIV_HC_Hinge in %s: run td_ue_import.py first" % (TAG, LEVEL))
        return
    old_loc, old_rot = piv.get_actor_location(), piv.get_actor_rotation()
    log("hinge now at %s %s, layout wants %s %s" % (old_loc, old_rot, new_loc, new_rot))
    moved_by = (new_loc - old_loc).length()
    turned_by = abs(ML.normalized_delta_rotator(new_rot, old_rot).roll) + abs(ML.normalized_delta_rotator(new_rot, old_rot).pitch) \
        + abs(ML.normalized_delta_rotator(new_rot, old_rot).yaw)
    if moved_by < 0.01 and turned_by < 0.001:
        log("already in the layout's pose, nothing to move")
        return
    delta = ML.compose_transforms(ML.invert_transform(building_to_world(old_loc, old_rot)), building_to_world(new_loc, new_rot))
    counts = {}
    lowest_front = None
    for a in actors:
        if not belongs_to_block(a):
            continue
        a.set_actor_transform(ML.compose_transforms(a.get_actor_transform(), delta), False, True)
        key = str(a.get_folder_path()).split("/")[-1] if not a.get_actor_label().startswith("Horror_") else "Audio"
        counts[key] = counts.get(key, 0) + 1
        if a.get_actor_label().startswith("Hanging_Wall_"):
            z = a.get_actor_location().z
            lowest_front = z if lowest_front is None else min(lowest_front, z)
    piv.set_actor_location_and_rotation(new_loc, new_rot, False, True)
    les.save_current_level()
    log("moved %s; lowest wall piece now at z %.1f cm; hinge at %s %s" % (counts, lowest_front or 0.0, new_loc, new_rot))
    log("done")


main()
