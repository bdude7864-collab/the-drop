# THE DROP - lip-crossing check. Run during Play while hanging on the rope:  py "<path>\td_ue_lip_test.py"
# Turns the player toward where the rope leaves the wall (so Jump looks at the lip) and logs height and rope state.
import math
import unreal

TAG = "[TD lip]"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
if pawn is None:
    unreal.log_warning(TAG + " start Play first")
else:
    rope = pawn.get_component_by_class(unreal.TDRopeComponent)
    p = pawn.get_actor_location()
    feet = p.z - pawn.capsule_component.get_scaled_capsule_half_height()
    clipped = rope.is_clipped_in() if rope else False
    msg = "feet z %.0f cm, clipped %s" % (feet, clipped)
    if rope and clipped:
        pts = rope.get_rope_points(8)
        pts = pts[1] if isinstance(pts, tuple) else pts
        # the rope point just above the climber that is not straight overhead gives the wall direction
        target = None
        for q in reversed(list(pts)[:-1]):
            if math.hypot(q.x - p.x, q.y - p.y) > 5.0:
                target = q
                break
        if target is not None:
            yaw = math.degrees(math.atan2(target.y - p.y, target.x - p.x))
            unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
            msg += ", facing the lip (yaw %.0f), next rope point %.0f cm above the feet" % (yaw, target.z - feet)
        top = list(pts)[0]
        msg += ", anchor %.0f cm above the feet" % (top.z - feet)
    unreal.log("%s %s" % (TAG, msg))
