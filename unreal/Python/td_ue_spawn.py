"""THE DROP - put the street spawn somewhere no car can be: on the north pavement of Halloran Road, by Halloran
Court's entrance, looking down the road at the hanging block. Logs where every PlayerStart was and how far the nearest
parked car is, before and after. Re-running changes nothing once it is there.

Headless:
  UnrealEditor-Cmd.exe TheDrop.uproject -run=pythonscript -script="C:/THE_DROP/unreal/Python/td_ue_spawn.py" -unattended -nosplash -nop4
"""
import math

import unreal

TAG = "[TD spawn]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
# Blender (7.8, -1.6) on the 15 cm pavement: Unreal cm, capsule centre ~1 m up; facing east down Halloran Road
SPAWN_LOC = unreal.Vector(780.0, 160.0, 115.0)
SPAWN_ROT = unreal.Rotator(roll=0.0, pitch=0.0, yaw=-3.7)


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def car_positions(actors):
    out = []
    for a in actors:
        if a.get_actor_label() != "TD_City":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            mesh = c.get_editor_property("static_mesh")
            if mesh is None or not mesh.get_name().startswith("SM_City_Car"):
                continue
            for i in range(c.get_instance_count()):
                res = c.get_instance_transform(i, True)
                t = res[1] if isinstance(res, tuple) else res
                out.append((mesh.get_name(), t.translation))
    return out


def nearest(cars, loc):
    best = (None, 1e12)
    for name, p in cars:
        d = math.hypot(p.x - loc.x, p.y - loc.y)
        if d < best[1]:
            best = (name, d)
    return best


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(LEVEL)
    actors = eas.get_all_level_actors()
    cars = car_positions(actors)
    starts = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    log("%d parked cars, %d player starts" % (len(cars), len(starts)))
    for s in starts:
        n, d = nearest(cars, s.get_actor_location())
        log("before: %s at %s, nearest car %s %.0f cm away" % (s.get_actor_label(), s.get_actor_location(), n, d))
    target = next((s for s in starts if s.get_actor_label() == "PlayerStart_Street"), starts[0] if len(starts) == 1 else None)
    if target is None:
        unreal.log_error("%s no PlayerStart_Street" % TAG)
        return
    target.set_actor_location_and_rotation(SPAWN_LOC, SPAWN_ROT, False, True)
    n, d = nearest(cars, SPAWN_LOC)
    log("after: %s at %s yaw %.1f, nearest car %s %.0f cm away" % (target.get_actor_label(), SPAWN_LOC, SPAWN_ROT.yaw, n, d))
    les.save_current_level()
    log("done")


main()
