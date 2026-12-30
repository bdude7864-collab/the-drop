"""THE DROP - the rain's own map of the street: what the rain hits first, everywhere round Halloran Road and the hole.

    q.ue("unreal/Python/td_ue_height_bake.py", tag="[TD rain map]", who="rain")            1. the picture
    q.blender("blender/td_rain_map.py", who="rain")                                       2. picture -> texture
    q.ue("unreal/Python/td_ue_rain.py", tag="[TD rain]", who="rain", env={"TD_RAIN_STEPS": "map"})   3. into the game

Run the three again whenever buildings, balconies, shelters, trees or slabs near the street change: the falling rain, its
splashes and the dry ground under roofs all read this map.

A mission's level that has roofs of its own (2.1's car park) gets a map of its own: TD_RAIN_LEVEL=/Game/.. and TD_RAIN_NAME=<name> for step 1,
TD_RAIN_OUT=<repo>/export/weather/<name> for step 2, TD_RAIN_NAME and TD_RAIN_STEPS=own for step 3, and rain_map on that level's
ATDNightLevel. The picture and the numbers that say where it lies are the same for all of them.

It is an orthographic depth picture of L_HalloranCourt, not taken straight down but along the rain: the wind slants it, so
the dry strip lies on the lee side of a wall and reaches the right way under a balcony. 2048 x 2048 texels of 11 cm, 225 m
square, centred on the playable street. The level is only read, never saved.

RAIN_DIR, CENTRE and WIDTH_CM are written to export/weather/TD_RainMap.json with the picture; the other scripts take them
from there, so there is one place to change them.
"""
import json
import os
import sys
import time

import unreal

os.environ["TD_RAIN_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_rain as tr  # noqa: E402

TAG = "[TD rain map]"
SLANT = (0.21, 0.04)                   # how far the wind carries a drop east and south while it falls one metre: along
                                       # Halloran Road, or the pavement under its tall north side would stay dry all day
CENTRE = (4400.0, -2200.0, 0.0)        # Halloran Road from the signals to the far junction, and the hole
SIZE = 2048
WIDTH_CM = 22528.0                     # 11 cm a texel
BACK_CM = 14000.0                      # the camera plane starts this far back up the rain, above every roof
FRAMES = 90                            # editor frames with a picture each: Nanite needs a while to load its detail
if os.environ.get("TD_RAIN_NAME"):
    tr.SRC = os.path.join(tr.SRC, os.environ["TD_RAIN_NAME"])
tr.LEVEL = os.environ.get("TD_RAIN_LEVEL") or tr.LEVEL
EXR = os.path.join(tr.SRC, "TD_RainMap.exr")


def vec(v):
    return [round(v.x, 7), round(v.y, 7), round(v.z, 7)]


def out_of_the_way(eas):
    """What ATDNightLevel takes out of the streamed city in the game keeps no rain off here either. The level is not saved."""
    own = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "TDNightLevel"]
    if not own:
        return 0
    here = own[0].get_outermost().get_name()
    names = [str(n) for n in own[0].get_editor_property("hide_meshes")]
    boxes = list(own[0].get_editor_property("clear_boxes"))
    within = lambda p: any(b.min.x < p.x < b.max.x and b.min.y < p.y < b.max.y and b.min.z < p.z < b.max.z for b in boxes)      # noqa: E731
    gone = 0
    for a in eas.get_all_level_actors():
        if a.get_outermost().get_name() == here:
            continue
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            mesh = c.static_mesh if isinstance(c, unreal.StaticMeshComponent) else None
            if isinstance(c, unreal.InstancedStaticMeshComponent) and mesh is not None:
                b = mesh.get_bounding_box()
                drop = [i for i in range(c.get_instance_count()) if within(unreal.MathLibrary.transform_location(c.get_instance_transform(i, True), (b.min + b.max) * 0.5))]
                for i in reversed(drop):
                    c.remove_instance(i)
                gone += len(drop)
            elif (mesh is not None and mesh.get_name() in names) or within(unreal.SystemLibrary.get_component_bounds(c)[0]):
                c.set_visibility(False)
                gone += 1
    return gone


def start():
    les, eas = tr.open_level()
    unreal.log("%s %s: %d things of the city out of the way" % (TAG, tr.LEVEL, out_of_the_way(eas)))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    d = unreal.Vector(SLANT[0], SLANT[1], -1.0)
    d = d / d.length()
    # north up in the picture as near as the slant allows: the camera's up is the part of -Y square to the rain
    rot = unreal.MathLibrary.make_rot_from_xz(d, unreal.Vector(0.0, -1.0, 0.0))
    fwd, right, up = (unreal.MathLibrary.get_forward_vector(rot), unreal.MathLibrary.get_right_vector(rot),
                      unreal.MathLibrary.get_up_vector(rot))
    at = unreal.Vector(*CENTRE) - fwd * BACK_CM
    rt = unreal.RenderingLibrary.create_render_target2d(world, SIZE, SIZE, unreal.TextureRenderTargetFormat.RTF_RGBA32F)
    cam = eas.spawn_actor_from_class(unreal.SceneCapture2D, at, rot)
    cam.set_actor_label("TEMP_RainMap")
    c = cam.capture_component2d
    for k, v in (("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC), ("ortho_width", WIDTH_CM),
                 ("auto_calculate_ortho_planes", False), ("update_ortho_planes", False), ("texture_target", rt),
                 ("capture_source", unreal.SceneCaptureSource.SCS_SCENE_DEPTH), ("capture_every_frame", False),
                 ("capture_on_movement", False), ("always_persist_rendering_state", True), ("lod_distance_factor", 0.1)):
        try:
            c.set_editor_property(k, v)
        except Exception as e:  # noqa
            unreal.log_warning("%s capture %s: %s" % (TAG, k, e))
    hide = [a for a in eas.get_all_level_actors() if str(a.get_folder_path()) == tr.FOLDER]     # our own rain and sky
    for a in hide:
        c.hide_actor_components(a)
    return {"world": world, "rt": rt, "c": c, "cam": cam, "at": at, "fwd": fwd, "right": right, "up": up, "eas": eas, "hidden": len(hide)}


def done(s):
    os.makedirs(tr.SRC, exist_ok=True)
    if os.path.exists(EXR):
        os.remove(EXR)
    unreal.RenderingLibrary.export_render_target(s["world"], s["rt"], tr.SRC, "TD_RainMap.exr")
    meta = {"note": "THE DROP rain map, made by unreal/Python/td_ue_height_bake.py: depth along the rain (cm) from `origin`",
            "size": SIZE, "width_cm": WIDTH_CM, "slant": list(SLANT), "origin": vec(s["at"]), "dir": vec(s["fwd"]),
            "right": vec(s["right"]), "up": vec(s["up"]), "back_cm": BACK_CM, "centre": list(CENTRE)}
    with open(os.path.join(tr.SRC, "TD_RainMap.json"), "w") as f:
        json.dump(meta, f, indent=1)
    # a few probes in the log: the open road (z 0) and the pavement (z 15) must come out at their heights
    lib = unreal.RenderingLibrary
    for name, p in (("road", (4400.0, 700.0, 0.0)), ("road", (-800.0, 800.0, 0.0)), ("road", (10800.0, 650.0, 0.0)), ("hole floor", (7930.0, -3126.0, -15000.0))):
        rel = unreal.Vector(*p) - s["at"]
        u = 0.5 + rel.dot(s["right"]) / WIDTH_CM
        v = 0.5 - rel.dot(s["up"]) / WIDTH_CM
        t = lib.read_render_target_raw_uv(s["world"], s["rt"], u, v, False).r
        hit = s["at"] + s["right"] * ((u - 0.5) * WIDTH_CM) + s["up"] * ((0.5 - v) * WIDTH_CM) + s["fwd"] * t
        unreal.log("%s %s at %s: depth %.1f, so the surface is at %s" % (TAG, name, p, t, vec(hit)))
    unreal.log("%s written %s (%.1f MB), %d of our own actors hidden" % (TAG, EXR, os.path.getsize(EXR) / 1e6, s["hidden"]))


def main():
    state = {"n": 0, "s": None, "handle": None, "t": time.time()}

    def tick(dt):
        try:
            state["n"] += 1
            state["s"]["c"].capture_scene()
            if state["n"] < FRAMES:
                return
            done(state["s"])
            unreal.log("%s done in %.0f s" % (TAG, time.time() - state["t"]))
        except Exception as e:  # noqa: the editor must still quit
            import traceback
            for line in traceback.format_exc().splitlines():
                unreal.log_warning("%s Traceback %s" % (TAG, line))
            unreal.log("%s FAILED: %s" % (TAG, e))
        unreal.unregister_slate_post_tick_callback(state["handle"])
        if state["s"]:
            state["s"]["eas"].destroy_actor(state["s"]["cam"])
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

    unreal.EditorPythonScripting.set_keep_python_script_alive(True)     # or the editor quits when this file has run
    try:
        state["s"] = start()      # not in a tick: a level that streams others in must not be opened there
    except Exception as e:  # noqa: the editor must still quit
        unreal.log("%s FAILED: %s" % (TAG, e))
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()
        return
    state["handle"] = unreal.register_slate_post_tick_callback(tick)


if not os.environ.get("TD_HEIGHT_NO_RUN"):
    main()
