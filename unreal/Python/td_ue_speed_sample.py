# THE DROP - record the player's pace for a few seconds during Play (walk/jog/crouch feel check):
#   py "C:/THE_DROP/unreal/Python/td_ue_speed_sample.py" 6 [turn]
# then click into the game and walk, hold Left Shift to jog, hold C to crouch. One log line every 0.25 s.
import sys
import unreal

TAG = "[TD pace]"
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 6.0
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
move = pawn.get_component_by_class(unreal.CharacterMovementComponent)
state = {"t": 0.0, "next": 0.0, "rows": [], "handle": None}
if "turn" in sys.argv[2:]:
    # face the other way (away from the wall you're standing at), level
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=pc.get_control_rotation().yaw + 180.0))


def sample(dt):
    state["t"] += dt
    if state["t"] >= state["next"]:
        state["next"] += 0.25
        v = pawn.get_velocity()
        flat = (v.x * v.x + v.y * v.y) ** 0.5 / 100.0
        mode = "jog" if pawn.is_jogging() else ("crouch" if pawn.is_crouched else "walk")
        state["rows"].append("%.2fs %.2fm/s %s max%.0f" % (state["t"], flat, mode, move.get_max_speed()))
    if state["t"] > SECONDS:
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.log("%s %s" % (TAG, " | ".join(state["rows"])))


state["handle"] = unreal.register_slate_post_tick_callback(sample)
unreal.log("%s recording %.0f s" % (TAG, SECONDS))
