# THE DROP - check the eye height standing and crouched, and how it moves between them, during Play:
#   py "C:/THE_DROP/unreal/Python/td_ue_crouch_probe.py"
# Crouches the player for 1.5 s, then stands up, and logs the eye (camera) height above the soles every 0.05 s.
import unreal

TAG = "[TD crouch]"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
cam = pawn.get_component_by_class(unreal.CameraComponent)
capsule = pawn.get_component_by_class(unreal.CapsuleComponent)
move = pawn.get_component_by_class(unreal.CharacterMovementComponent)
state = {"t": 0.0, "next": 0.0, "rows": [], "handle": None, "phase": 0}


def eye():
    soles = pawn.get_actor_location().z - capsule.get_scaled_capsule_half_height()
    return cam.get_world_location().z - soles


def sample(dt):
    state["t"] += dt
    if state["phase"] == 0:
        state["rows"].append("stand %.1f" % eye())
        pawn.crouch()
        state["phase"] = 1
        state["t"] = 0.0
    if state["t"] >= state["next"]:
        state["next"] += 0.05
        state["rows"].append("%.1f" % eye())
    if state["phase"] == 1 and state["t"] >= 1.5:
        state["rows"].append("crouched %.1f (is_crouched %s, capsule half %.1f), stand up:" % (
            eye(), pawn.is_crouched, capsule.get_unscaled_capsule_half_height()))
        pawn.un_crouch()
        state["phase"] = 2
    if state["phase"] == 2 and state["t"] >= 3.0:
        unreal.unregister_slate_post_tick_callback(state["handle"])
        try:
            crouched_half = move.get_editor_property("crouched_half_height")
        except Exception:
            crouched_half = -1.0
        unreal.log("%s capsule half %.1f crouched half %.1f; eye cm: %s" % (
            TAG, capsule.get_unscaled_capsule_half_height(), crouched_half, " ".join(state["rows"])))


state["handle"] = unreal.register_slate_post_tick_callback(sample)
