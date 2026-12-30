# THE DROP - lip-crossing check on the 1.2 m mantle test block. During Play, standing at the block's face:
#   py "<path>\td_ue_lip_block_test.py"
# Clips the player to an anchor on top of the block (as if the rope came over its edge) and turns them to face it.
# Press Space next: the player should unclip and haul up onto the block.
import math
import unreal

TAG = "[TD lipblock]"
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
block = None
for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
    if a.get_actor_label().startswith("TD_MantleTest"):
        block = a
rope = pawn.get_component_by_class(unreal.TDRopeComponent)
if block is None or rope is None:
    unreal.log_warning(TAG + " need the mantle test block and the rope component")
else:
    b = block.get_actor_location()
    top = b.z + 50.0 * block.get_actor_scale3d().z
    anchor = unreal.Vector(b.x, b.y, top + 10.0)
    p = pawn.get_actor_location()
    dist = math.sqrt((anchor.x - p.x) ** 2 + (anchor.y - p.y) ** 2 + (anchor.z - p.z) ** 2)
    rope.clip_in(anchor, dist)
    yaw = math.degrees(math.atan2(b.y - p.y, b.x - p.x))
    unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    feet = p.z - pawn.capsule_component.get_scaled_capsule_half_height()
    unreal.log("%s clipped to the block top: %s; feet z %.0f, block top z %.0f, %.0f cm to the anchor"
               % (TAG, rope.is_clipped_in(), feet, top, dist))
