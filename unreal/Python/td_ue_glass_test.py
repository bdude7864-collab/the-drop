# THE DROP - breaking window glass in Halloran Court. During Play in L_HalloranCourt:
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_test.py"         (throw the player into a window)
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_test.py" break   (break the nearest pane from script)
# throw: stands you 1.5 m outside the nearest ground-floor pane at its height, facing it, and launches you at it at
#        3 m/s: the pane breaks on contact (TDBreakableGlass::NotifyHit, about 380 J against a 12 J threshold).
import math
import sys
import unreal

TAG = "[TD glass test]"
MODE = sys.argv[1] if len(sys.argv) > 1 else "throw"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
pc = unreal.GameplayStatics.get_player_controller(world, 0)
me = pawn.get_actor_location()
panes = [g for g in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TDBreakableGlass) if not g.is_broken()]


def centre(g):
    t = g.get_actor_transform()
    return t.transform_location(unreal.Vector(g.width_cm * 0.5, g.thickness_cm * 0.5, g.height_cm * 0.5))


def look_at(target, eye):
    d = target - eye
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


low = [g for g in panes if centre(g).z < me.z + 250.0] or panes
if not low:
    unreal.log_warning("%s no unbroken panes in this level" % TAG)
else:
    g = min(low, key=lambda p: (centre(p) - me).length())
    c = centre(g)
    n = g.get_actor_right_vector()          # through the glass (+Y of the pane)
    # stand on the side of the pane the player is on
    side = -1.0 if (me - c).dot(n) < 0 else 1.0
    if MODE == "break":
        g.break_(c, n * (-side) * 200.0)
        look_at(c, pawn.get_actor_location())
        unreal.log("%s broke %s at its centre" % (TAG, g.get_actor_label()))
    else:
        start = c + n * side * 150.0
        pawn.set_actor_location(start, False, True)
        look_at(c, start)
        pawn.launch_character(n * (-side) * 300.0 + unreal.Vector(0, 0, 50.0), True, True)
        unreal.log("%s launched at %s from 1.5 m at 3 m/s" % (TAG, g.get_actor_label()))

        # Follow the body for 1.5 s: distance from the glass (cm), speed into it (m/s), height against the pane centre.
        track = {"t": 0.0, "rows": [], "handle": None}

        def follow(dt):
            track["t"] += dt
            p = pawn.get_actor_location()
            v = pawn.get_velocity()
            track["rows"].append("%.2fs %4.0fcm %4.1fm/s z%+4.0f%s" % (
                track["t"], (p - c).dot(n) * side, -v.dot(n) * side / 100.0, p.z - c.z, " BROKEN" if g.is_broken() else ""))
            if track["t"] > 1.5:
                unreal.unregister_slate_post_tick_callback(track["handle"])
                unreal.log("%s %s" % (TAG, " | ".join(track["rows"][::3])))

        track["handle"] = unreal.register_slate_post_tick_callback(follow)
