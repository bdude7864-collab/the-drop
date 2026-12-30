# THE DROP - a navmesh for the creatures: puts one NavMeshBoundsVolume over a level's geometry so Glims (and later
# the looters) find their way round walls and crates (ATDGlim::NextWaypoint). The navmesh itself is built at run time
# (DefaultEngine.ini: RecastNavMesh RuntimeGeneration=Dynamic), so only the volume is saved with the level.
#
# Full editor, unattended:
#   UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="<repo>/unreal/Python/td_ue_navmesh.py [/Game/...Level]"
#       -unattended -nosplash -nop4
# Running it again replaces the volume. Default level: L_M0_RopeLab.
import sys

import unreal

TAG = "[TD nav]"
LEVEL = "/Game/TheDrop/Maps/L_M0_RopeLab"
MARGIN_CM = 500.0
MAX_HALF_CM = (20000.0, 20000.0, 15000.0)   # a 400 x 400 x 300 m box at most: past that, split the level up


def main():
    level = next((a for a in sys.argv[1:] if a.startswith("/Game/")), LEVEL)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(level):
        unreal.log_error("%s could not open %s" % (TAG, level))
        return
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    removed = 0
    for a in actors:
        if isinstance(a, unreal.NavMeshBoundsVolume):
            eas.destroy_actor(a)
            removed += 1
    meshes = [a for a in actors if isinstance(a, unreal.StaticMeshActor)]
    if not meshes:
        unreal.log_error("%s %s has no static meshes to cover" % (TAG, level))
        return
    centre, half = unreal.GameplayStatics.get_actor_array_bounds(meshes, True)
    want = [min(h + MARGIN_CM, cap) for h, cap in zip((half.x, half.y, half.z), MAX_HALF_CM)]

    vol = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, centre, unreal.Rotator(0.0, 0.0, 0.0))
    vol.set_actor_label("TD_NavBounds")
    _, brush = vol.get_actor_bounds(False)
    if brush.x < 1.0 or brush.y < 1.0 or brush.z < 1.0:
        unreal.log_error("%s the volume came without a brush (%s); not saving" % (TAG, brush))
        eas.destroy_actor(vol)
        return
    vol.set_actor_scale3d(unreal.Vector(want[0] / brush.x, want[1] / brush.y, want[2] / brush.z))
    les.save_current_level()
    _, got = vol.get_actor_bounds(False)
    unreal.log("%s %s: nav bounds centred %s, half size %.0f x %.0f x %.0f cm over %d meshes (%d old volume(s) replaced)"
               % (TAG, level, centre, got.x, got.y, got.z, len(meshes), removed))


main()
unreal.SystemLibrary.quit_editor()
