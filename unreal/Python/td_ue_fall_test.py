# THE DROP - drop test for the injury model. During Play (standing on the ground, not on the rope):
#   py "C:/THE_DROP/unreal/Python/td_ue_fall_test.py" 3
# lifts the player the given number of metres straight up and lets go. The landing is judged by the body
# (Body/TDInjury: 1 m winded, 2 m a minor injury, 4 m serious, 7 m critical, 10 m+ usually fatal).
import sys
import unreal

TAG = "[TD fall]"
height_m = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
body = pawn.get_component_by_class(unreal.TDInjuryComponent)
loc = pawn.get_actor_location()
pawn.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + height_m * 100.0), False, True)
move = pawn.get_component_by_class(unreal.CharacterMovementComponent)
move.set_movement_mode(unreal.MovementMode.MOVE_FALLING)
unreal.log("%s dropping %.1f m (expect about %.1f m/s at the ground); body before: %s"
           % (TAG, height_m, (2 * 9.81 * height_m) ** 0.5, body.get_worst_injury() if body else "no injury component"))
