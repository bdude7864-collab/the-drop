# THE DROP - rigging checks at the rope lab. During Play in L_M0_RopeLab:
#   py "C:/THE_DROP/unreal/Python/td_ue_rigging_test.py"            (S2 rebelay)
#   py "C:/THE_DROP/unreal/Python/td_ue_rigging_test.py" deviation  (S3 deviation)
# rebelay:   puts the player on the S2 rope beside the S2 rebelay bolt, 16 m down the east face, facing the wall.
#            Press B for each step (cowstail, knot, maillon, descender, cowstail off), then E to carry on down.
# deviation: puts the player on the S3 rope, pulled over to the S3 deviation bolt, and starts rigging it at once
#            (the hand on the hanger holds you there). Press V for the second step, then watch the swing.
import math
import sys
import unreal

TAG = "[TD rigging]"
MODE = sys.argv[1] if len(sys.argv) > 1 else "rebelay"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
rope = pawn.get_component_by_class(unreal.TDRopeComponent)
rig = pawn.get_component_by_class(unreal.TDRiggingComponent)
pc = unreal.GameplayStatics.get_player_controller(world, 0)

anchors = {}
for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
    tags = [str(t) for t in a.tags]
    if "TD_Anchor" in tags:
        anchors[a.get_actor_label()] = a.get_actor_location()


def find(part):
    return next((v for k, v in anchors.items() if part in k), None)


def hang_beside(top, bolt, offset, yaw):
    spot = unreal.Vector(bolt.x + offset[0], bolt.y + offset[1], bolt.z + offset[2])
    pawn.set_actor_location(spot, False, True)
    dist = math.sqrt((top.x - spot.x) ** 2 + (top.y - spot.y) ** 2 + (top.z - spot.z) ** 2)
    # unstretched length that hangs you right here: a static rope stretches by weight / EA (about 3.3 % for 85 kg)
    stretch = 1.0 + rope.climber_mass_kg * 9.81 / rope.stiffness_ea_newtons
    rope.clip_in(top, dist / stretch)
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    reach = math.sqrt(sum(o * o for o in offset))
    return spot, dist, reach


if rope is None or rig is None:
    unreal.log_warning("%s rope or rigging component missing on the pawn (is the rope test harness in the level?)" % TAG)
elif MODE == "deviation":
    top, bolt = find("S3_Top_B"), find("S3_Deviation")
    if top is None or bolt is None:
        unreal.log_warning("%s S3 bolts not found; anchors: %s" % (TAG, sorted(anchors)))
    else:
        # pulled over to the bolt: 60 cm short of it along the face, 45 cm out from the wall, 20 cm below
        spot, dist, reach = hang_beside(top, bolt, (-60.0, -45.0, -20.0), 90.0)
        ok = rig.begin_deviation(bolt)
        unreal.log("%s at the S3 deviation (%.0f cm from the bolt, %.0f cm to the anchor): begin %s %s"
                   % (TAG, reach, dist, "ok" if ok else "refused", rig.get_last_problem_text()))
else:
    top, bolt = find("S2_Top_A"), find("S2_Rebelay_A")
    if top is None or bolt is None:
        unreal.log_warning("%s S2 bolts not found; anchors: %s" % (TAG, sorted(anchors)))
    else:
        # 45 cm out from the east face and 30 cm below the bolt
        spot, dist, reach = hang_beside(top, bolt, (45.0, 0.0, -30.0), 180.0)
        unreal.log("%s on the S2 rope beside the rebelay: climber z %.0f cm, bolt z %.0f cm, %.0f cm from it, %.0f cm to the anchor"
                   % (TAG, spot.z, bolt.z, reach, dist))
