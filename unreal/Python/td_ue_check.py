"""THE DROP - post-import check (run inside the Unreal Editor).

Run from the Cmd box:  py "C:/THE_DROP/unreal/Python/td_ue_check.py"
Logs mesh sizes (a wall piece should be 300 cm wide, a character about 180 cm tall), counts the
actors in the open level, then moves the viewport camera to a few views and saves a screenshot of
each to Saved/Screenshots/WindowsEditor/ (HighresScreenshot*.png). Changes nothing in the project.
"""
import unreal

TAG = "[TD check]"
MESHES = [
    "/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Wall_Solid",
    "/Game/TheDrop/Environment/HalloranCourt/Meshes/SM_HC_Floor",
    "/Game/TheDrop/Environment/RopeLab/SM_TD_M0_RopeLab",
    "/Game/TheDrop/Characters/Eli/SK_Eli",
    "/Game/TheDrop/Characters/Carrick/SK_Carrick",
]
# (label, camera location cm, rotation (roll, pitch, yaw)) for L_HalloranCourt
VIEWS = [
    ("street", (1200.0, 3600.0, 900.0), (0.0, -4.0, -90.0)),
    ("hanging", (12600.0, 2600.0, 2600.0), (0.0, -20.0, -137.0)),
    ("overview", (-3000.0, 6000.0, 6000.0), (0.0, -35.0, -60.0)),
]
WAIT_TICKS = 40


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def report_sizes():
    eas = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    for path in MESHES:
        if not eas.does_asset_exist(path):
            log("%s: MISSING" % path)
            continue
        asset = eas.load_asset(path)
        try:
            b = asset.get_bounds()
            e = b.box_extent
            log("%s: size %.1f x %.1f x %.1f cm (origin %.1f, %.1f, %.1f)" % (
                path.split("/")[-1], 2 * e.x, 2 * e.y, 2 * e.z, b.origin.x, b.origin.y, b.origin.z))
        except Exception as ex:  # noqa
            log("%s: could not read bounds (%s)" % (path, ex))
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    log("level %s: %d actors" % (world.get_name() if world else "?", len(actors)))
    # Where the placed kit really is: overall bounds of the auto-placed actors per group
    groups = {}
    for a in actors:
        tags = [str(t) for t in a.tags]
        for g in ("TD_HC_Building", "TD_HC_Hanging", "TD_HC_Debris"):
            if g in tags:
                o, ext = a.get_actor_bounds(False)
                lo = (o.x - ext.x, o.y - ext.y, o.z - ext.z)
                hi = (o.x + ext.x, o.y + ext.y, o.z + ext.z)
                if g not in groups:
                    groups[g] = [list(lo), list(hi), 0]
                gl, gh, _ = groups[g]
                for i in range(3):
                    gl[i] = min(gl[i], lo[i])
                    gh[i] = max(gh[i], hi[i])
                groups[g][2] += 1
    for g, (lo, hi, n) in sorted(groups.items()):
        log("%s: %d actors, bounds x %.0f..%.0f  y %.0f..%.0f  z %.0f..%.0f cm" % (
            g, n, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))


_state = {"i": 0, "ticks": 0, "phase": "move", "handle": None}


def _tick(_dt):
    s = _state
    s["ticks"] += 1
    if s["ticks"] < WAIT_TICKS:
        return
    s["ticks"] = 0
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if s["i"] >= len(VIEWS):
        unreal.unregister_slate_post_tick_callback(s["handle"])
        log("screenshots done")
        return
    label, loc, rot = VIEWS[s["i"]]
    if s["phase"] == "move":
        ues.set_level_viewport_camera_info(unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
        s["phase"] = "shoot"
    else:
        unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "HighResShot 1600x900")
        log("screenshot %d: %s" % (s["i"] + 1, label))
        s["i"] += 1
        s["phase"] = "move"


report_sizes()
_state["handle"] = unreal.register_slate_post_tick_callback(_tick)
