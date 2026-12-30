# THE DROP - mantle test block for the M0 rope lab. Console:  py "<path>\td_ue_mantle_test.py"
#  - In the editor (no Play): places one 1.2 m block on open floor near the PlayerStart
#    (label TD_MantleTest_120cm, Outliner folder MantleTest) and saves the level. Re-running replaces it.
#  - During Play In Editor: turns the player to face the block and logs feet height vs block top,
#    so a mantle can be checked by number as well as by eye.
import math
import unreal

TAG = "[TD mantle]"
LABEL = "TD_MantleTest_120cm"
BLOCK_HEIGHT = 120.0   # cm
BLOCK_DEPTH = 150.0
BLOCK_WIDTH = 200.0
DISTANCE = 300.0       # player start to block face
START_HALF_HEIGHT = 92.0  # PlayerStart capsule: its centre sits this far above the floor


def find_blocks(world):
    found = []
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.StaticMeshActor):
        if a.get_actor_label().startswith("TD_MantleTest"):
            found.append(a)
    return found


def place_in_editor():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in find_blocks(world):
        actors.destroy_actor(a)
    start = unreal.GameplayStatics.get_actor_of_class(world, unreal.PlayerStart)
    if start is None:
        unreal.log_warning(TAG + " no PlayerStart in this level")
        return
    loc = start.get_actor_location()
    floor_z = loc.z - START_HALF_HEIGHT
    start_yaw = start.get_actor_rotation().yaw
    types = [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2]
    span = DISTANCE + BLOCK_DEPTH + 200.0
    for i in range(16):
        yaw = start_yaw + i * 22.5   # straight ahead of the start first
        d = unreal.Vector(math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0.0)
        mid = loc + d * (span * 0.5)
        center = unreal.Vector(mid.x, mid.y, floor_z + 160.0)
        extent = unreal.Vector(span * 0.5, 160.0, 140.0)
        r = unreal.SystemLibrary.box_overlap_actors(world, center, extent, types, None, [start])
        hits = r[1] if isinstance(r, tuple) else r
        if hits:
            continue
        c = loc + d * (DISTANCE + BLOCK_DEPTH * 0.5)
        pos = unreal.Vector(c.x, c.y, floor_z + BLOCK_HEIGHT * 0.5)
        rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
        block = actors.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"), pos, rot)
        block.set_actor_scale3d(unreal.Vector(BLOCK_DEPTH / 100.0, BLOCK_WIDTH / 100.0, BLOCK_HEIGHT / 100.0))
        block.set_actor_label(LABEL)
        block.set_folder_path("MantleTest")
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
        unreal.log(TAG + " placed %s at yaw %.1f (start yaw %.1f), floor z %.1f, top z %.1f; level saved"
                   % (LABEL, yaw, start_yaw, floor_z, floor_z + BLOCK_HEIGHT))
        return
    unreal.log_warning(TAG + " no open floor within 6.5 m of the PlayerStart")


def check_in_play(world):
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    blocks = find_blocks(world)
    if pawn is None or not blocks:
        unreal.log_warning(TAG + " no player or no test block (run this once in the editor, then Play)")
        return
    block = blocks[0]
    p = pawn.get_actor_location()
    b = block.get_actor_location()
    feet = p.z - pawn.capsule_component.get_scaled_capsule_half_height()
    top = b.z + 50.0 * block.get_actor_scale3d().z
    yaw = math.degrees(math.atan2(b.y - p.y, b.x - p.x))
    unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    unreal.log(TAG + " feet z %.1f, block top z %.1f, feet minus top %.1f cm, horizontal distance %.0f cm"
               % (feet, top, feet - top, math.hypot(b.x - p.x, b.y - p.y)))


game_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if game_world is not None:
    check_in_play(game_world)
else:
    place_in_editor()
