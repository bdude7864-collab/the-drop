# THE DROP - window glass that starts broken the deeper it is (ATDBreakableGlass::StartAs = FromDepth).
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_wear.py"          (editor: the hanging block's
#        panes get WearBias 0.3 and save the level. Its walls only carry 0.1, but a block that dropped into the hole and
#        racked over 26 degrees has twisted most of its frames, and twisted frames break the glass in them)
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_wear.py" count    (during Play: how each pane
#        started, street vs hanging block)
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_wear.py" look     (during Play: fly the player out
#        in front of the hanging block to see it)
import sys
import unreal

TAG = "[TD glass wear]"
HANGING_BIAS = 0.3
MODE = sys.argv[1] if len(sys.argv) > 1 else "bias"

if MODE == "bias":
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    panes = [a for a in sub.get_all_level_actors() if isinstance(a, unreal.TDBreakableGlass)]
    hanging = [a for a in panes if "Hanging" in a.get_actor_label()]
    for a in hanging:
        a.set_editor_property("wear_bias", HANGING_BIAS)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.log("%s %d panes; WearBias %.2f on the %d in the hanging block" % (TAG, len(panes), HANGING_BIAS, len(hanging)))
else:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if MODE == "count":
        groups = {}
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TDBreakableGlass):
            group = "hanging" if "Hanging" in a.get_actor_label() else "street"
            state = str(a.get_start_state()).split(".")[-1].split(":")[0]
            groups.setdefault(group, {}).setdefault(state, 0)
            groups[group][state] += 1
        unreal.log("%s %s" % (TAG, "; ".join("%s: %s" % (g, ", ".join("%s %d" % kv for kv in sorted(c.items()))) for g, c in sorted(groups.items()))))
    elif MODE == "look":
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        pawn.get_component_by_class(unreal.CharacterMovementComponent).set_movement_mode(unreal.MovementMode.MOVE_FLYING)
        pawn.set_actor_location(unreal.Vector(7300.0, 1300.0, 600.0), False, True)
        unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=-95.0))
        unreal.log("%s flying in front of the hanging block" % TAG)
