# THE DROP - measure how the first-person camera moves while walking (head-motion check), during Play:
#   py "C:/THE_DROP/unreal/Python/td_ue_camera_sample.py" 4 [turn] [jump]
# Walks the player straight ahead by script for a few seconds ("turn" faces the other way first, "jump" jumps at
# 2 s) and logs the camera's offset from the capsule (cm: forward, right, up) and the view's roll/pitch against the
# control rotation: peak-to-peak once the walk is steady, the lowest point, the bob frequency, footsteps, and the up
# offset every 0.05 s.
import sys
import unreal

TAG = "[TD camsample]"
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
SETTLE = 0.8   # seconds to reach walking pace before measuring

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
pc = unreal.GameplayStatics.get_player_controller(world, 0)
cam = pawn.get_component_by_class(unreal.CameraComponent)
head = pawn.get_component_by_class(unreal.TDHeadMotionComponent) if hasattr(unreal, "TDHeadMotionComponent") else None
JUMP = "jump" in sys.argv[2:]
feet = pawn.get_component_by_class(unreal.TDFootstepComponent) if hasattr(unreal, "TDFootstepComponent") else None
played_before = feet.get_steps_played() if feet is not None else 0
if "turn" in sys.argv[2:]:
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=pc.get_control_rotation().yaw + 180.0))

M = unreal.MathLibrary
state = {"t": 0.0, "rows": [], "handle": None, "jumped": False, "steps": []}


def on_foot(left, speed):
    state["steps"].append("%s%.2f" % ("L" if left else "R", state["t"]))


if head is not None:
    head.on_foot_down.add_callable(on_foot)


def sample(dt):
    state["t"] += dt
    fwd = pawn.get_actor_forward_vector()
    pawn.add_movement_input(fwd, 1.0, False)
    if JUMP and not state["jumped"] and state["t"] >= 2.0:
        state["jumped"] = True
        pawn.jump()
    if state["t"] < SETTLE:
        return
    rel =cam.get_world_location() - pawn.get_actor_location()
    right = pawn.get_actor_right_vector()
    cr = pc.player_camera_manager.get_camera_rotation()
    ctrl = pc.get_control_rotation()
    v = pawn.get_velocity()
    state["rows"].append((
        state["t"],
        M.dot_vector_vector(rel, fwd),
        M.dot_vector_vector(rel, right),
        rel.z,
        M.normalize_axis(cr.roll - ctrl.roll),
        M.normalize_axis(cr.pitch - ctrl.pitch),
        (v.x * v.x + v.y * v.y) ** 0.5 / 100.0,
    ))
    if state["t"] > SECONDS:
        unreal.unregister_slate_post_tick_callback(state["handle"])
        report()


def p2p(i):
    vals = [r[i] for r in state["rows"]]
    return max(vals) - min(vals)


def report():
    rows = state["rows"]
    zs = [r[3] for r in rows]
    mean = sum(zs) / len(zs)
    # bob cycles: upward crossings of the mean
    ups = sum(1 for a, b in zip(zs, zs[1:]) if a < mean <= b)
    span = rows[-1][0] - rows[0][0]
    series = []
    nxt = rows[0][0]
    for r in rows:
        if r[0] >= nxt:
            series.append("%.1f" % (r[3] - mean))
            nxt += 0.05
    if head is not None:
        head.on_foot_down.remove_callable(on_foot)
    if feet is not None:
        state["steps"].append("(%d footstep sounds)" % (feet.get_steps_played() - played_before))
    unreal.log("%s %.1f s at %.2f m/s: p2p fwd %.2f right %.2f up %.2f cm (lowest %.2f below the mean), roll %.2f pitch %.2f deg (lowest pitch %.2f), %.2f bobs/s; steps %s; up: %s" % (
        TAG, span, rows[-1][6], p2p(1), p2p(2), p2p(3), mean - min(zs), p2p(4), p2p(5), min(r[5] for r in rows),
        ups / max(span, 0.01), " ".join(state["steps"]), " ".join(series)))


state["handle"] = unreal.register_slate_post_tick_callback(sample)
unreal.log("%s walking %.0f s" % (TAG, SECONDS))
