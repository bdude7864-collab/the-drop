# THE DROP - where the player is against the nearest pane and its reach box (Play in L_HalloranCourt):
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_probe.py"
import unreal

TAG = "[TD glass probe]"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
me = pawn.get_actor_location()
cap = pawn.get_component_by_class(unreal.CapsuleComponent)
panes = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.TDBreakableGlass)


def centre(g):
    return g.get_actor_transform().transform_location(unreal.Vector(g.width_cm * 0.5, g.thickness_cm * 0.5, g.height_cm * 0.5))


g = min(panes, key=lambda p: (centre(p) - me).length())
c = centre(g)
n = g.get_actor_right_vector()
box = g.get_component_by_class(unreal.BoxComponent)
unreal.log("%s pawn %s vel %s capsule r %.0f hh %.0f overlaps:%s" % (
    TAG, me, pawn.get_velocity(), cap.get_unscaled_capsule_radius(), cap.get_unscaled_capsule_half_height(),
    cap.get_editor_property("generate_overlap_events")))
unreal.log("%s pane %s broken %s centre %s normal %s; pawn is %.0f cm from the glass plane, %.0f cm along it, %.0f cm above its centre" % (
    TAG, g.get_actor_label(), g.is_broken(), c, n, (me - c).dot(n), (me - c).dot(g.get_actor_forward_vector()), me.z - c.z))
unreal.log("%s reach at %s extent %s profile %s overlap events %s, overlapping %s" % (
    TAG, box.get_world_location(), box.get_scaled_box_extent(), box.get_collision_profile_name(),
    box.get_editor_property("generate_overlap_events"), [a.get_name() for a in box.get_overlapping_actors()]))
# what is between the pawn and the glass at chest height
hit = unreal.SystemLibrary.line_trace_single(world, me, me - n * ((me - c).dot(n)) * 1.2, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                             False, [pawn], unreal.DrawDebugTrace.NONE, True)
if hit:
    t = hit.to_tuple()
    unreal.log("%s trace toward the glass hits %s/%s at %.0f cm" % (TAG, t[9].get_name() if t[9] else None, t[10].get_name() if t[10] else None, t[3]))
# the player's movement settings (realism check)
mv = pawn.get_component_by_class(unreal.CharacterMovementComponent)
names = ["max_walk_speed", "max_walk_speed_crouched", "max_acceleration", "braking_deceleration_walking", "ground_friction",
         "braking_friction_factor", "jump_z_velocity", "air_control", "braking_deceleration_falling", "falling_lateral_friction",
         "gravity_scale", "mass", "max_step_height", "walkable_floor_angle"]
vals = []
for k in names:
    try:
        vals.append("%s=%s" % (k, round(float(mv.get_editor_property(k)), 3)))
    except Exception as e:
        vals.append("%s=?" % k)
unreal.log("%s class %s (%s) movement: %s" % (TAG, pawn.get_class().get_name(), pawn.get_class().get_path_name(), ", ".join(vals)))
