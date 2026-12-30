"""THE DROP - pictures of a built MetaHuman's head, as td_ue_mh_cast.py takes them of an unbuilt one, to see hair and brows as the game has them.
  q.ue("unreal/Python/td_ue_built_look.py", tag="[TD cast]", who="lead", env={"TD_CAST": "/Game/TheDrop/Characters/MetaHumans/Built/Priya/BP_Priya"}, level=False)
TD_VIEWS, TD_HOLD, TD_SIZE as there, and "eyes", "face", "wrist" from close by. TD_SOFT=1: an overcast sky and a weak sun from the front, which is how she is seen by day, in
place of the three hard lights. TD_EYES=1 logs what the eyes' materials are set to. Writes review/cast/BP_<name>_<view>.png. Nothing is saved."""
import math
import os
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))                   # the name is gone once this file has run, so keep it
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "review", "cast")
PRESETS = "/MetaHumanCharacter/Optional/Presets"
VIEWS = os.environ.get("TD_VIEWS", "head").split(",")
HOLD = float(os.environ.get("TD_HOLD", "9"))
SIZE = int(os.environ.get("TD_SIZE", "640"))
BIAS = float(os.environ.get("TD_BIAS", "0"))
LUX = float(os.environ.get("TD_LUX", "3.2"))
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
S = {"t0": time.time(), "last": 0.0, "todo": None, "now": None, "world": None, "rt": None}
BUSY = []


def log(m):
    unreal.log("[TD cast] " + str(m))


def light(loc, rot, lux, colour):
    a = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=rot[0], yaw=rot[1]))
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_editor_property("intensity", lux)
    c.set_editor_property("light_color", unreal.Color(int(colour[0] * 255), int(colour[1] * 255), int(colour[2] * 255), 255))
    c.set_editor_property("light_source_angle", 8.0)


def begin():
    os.makedirs(OUT, exist_ok=True)
    les.new_level("/Temp/TD_CastStudio_%d" % int(time.time()))
    for a in eas.get_all_level_actors():
        eas.destroy_actor(a)
    S["world"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    S["rt"] = unreal.RenderingLibrary.create_render_target2d(S["world"], SIZE, SIZE, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1))
    if os.environ.get("TD_SOFT") == "1":
        sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 300)).get_component_by_class(unreal.SkyLightComponent)
        sky.set_mobility(unreal.ComponentMobility.MOVABLE)
        sky.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        sky.set_editor_property("cubemap", eal.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap"))
        sky.set_editor_property("intensity", 1.0 * LUX)
        light((0, 0, 400), (-28.0, 245.0), 2.2 * LUX, (1.0, 0.98, 0.95))
    else:
        light((0, 0, 400), (-35.0, 215.0), 5.5 * LUX, (1.0, 0.97, 0.93))     # the key, from the front left above (they face +Y or +X: see front below)
        light((0, 0, 400), (-10.0, 300.0), 2.6 * LUX, (0.90, 0.95, 1.0))
        light((0, 0, 400), (-25.0, 60.0), 3.0 * LUX, (0.85, 0.90, 1.0))
    names = os.environ.get("TD_CAST", "all")
    if names == "all":
        names = ",".join(sorted(str(p).rsplit("/", 1)[-1].split(".")[0] for p in eal.list_assets(PRESETS, recursive=False)))
    if os.environ.get("TD_SHAPE"):                                   # names from td_mh_recipes.json: they are made or changed first
        import sys
        sys.path.insert(0, HERE)
        import td_mh_shape
        S["mh"] = td_mh_shape
        r = td_mh_shape.recipes()
        names = ",".join(r) if names == ",".join(sorted(r)) or os.environ["TD_SHAPE"] == "all" else os.environ["TD_SHAPE"]
        td_mh_shape.presets_table()
        done = []
        for n in names.split(","):
            try:
                done.append(td_mh_shape.shape(n, r[n]))
            except Exception:
                unreal.log_error("[TD cast] %s: %s" % (n, traceback.format_exc()))
        names = ",".join(done)
    S["todo"] = [n if n.startswith("/") else PRESETS + "/" + n for n in names.split(",") if n]
    log("%d characters" % len(S["todo"]))


def show(path):
    """Somebody who is built already, as the game has them: their blueprint."""
    a = eas.spawn_actor_from_class(unreal.load_object(None, path + "_C" if "." in path else "%s.%s_C" % (path, path.rsplit("/", 1)[-1])), unreal.Vector(0, 0, 0), unreal.Rotator())
    return {"c": None, "a": a, "path": path, "name": path.rsplit("/", 1)[-1].split(".")[0], "t": time.time()}


def capture(look, dist, yaw, fov, path):
    loc = unreal.Vector(look[0] + dist * math.cos(yaw), look[1] + dist * math.sin(yaw), look[2])
    cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, loc, unreal.Rotator())
    cap.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(*look)), False)
    k = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    k.set_editor_property("fov_angle", fov)
    k.set_editor_property("texture_target", S["rt"])
    k.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    k.set_editor_property("capture_every_frame", False)
    pp = k.get_editor_property("post_process_settings")
    for n, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_apply_physical_camera_exposure", False), ("auto_exposure_bias", BIAS)):
        pp.set_editor_property("override_" + n, True)
        pp.set_editor_property(n, v)
    k.set_editor_property("post_process_settings", pp)
    k.capture_scene()
    folder, fn = os.path.split(path)
    unreal.RenderingLibrary.export_render_target(S["world"], S["rt"], folder, fn)
    eas.destroy_actor(cap)


def shoot(n):
    a = n["a"]
    face = next((k for k in a.get_components_by_class(unreal.SkeletalMeshComponent) if "face" in k.get_name().lower()), None)
    head, ahead = None, None
    if face is not None:
        h = face.get_socket_location("head")
        le, re_ = face.get_socket_location("FACIAL_L_Eye"), face.get_socket_location("FACIAL_R_Eye")
        eyes = unreal.Vector((le.x + re_.x) / 2, (le.y + re_.y) / 2, (le.z + re_.z) / 2)
        head = (h.x, h.y, eyes.z)
        ahead = math.atan2(eyes.y - h.y, eyes.x - h.x)
    if head is None or abs(head[2]) < 20.0:
        head, ahead = (0.0, 0.0, 165.0), math.pi / 2
    for v in VIEWS:
        p = os.path.join(OUT, "%s_%s.png" % (n["name"], v))
        if v in ("eyes", "face"):
            capture((head[0], head[1], head[2] - (0.0 if v == "eyes" else 4.0)), 62.0, ahead + 0.12, 13.0 if v == "eyes" else 26.0, p)
        elif v == "body":
            capture((head[0], head[1], head[2] * 0.53), 420.0, ahead + 0.35, 28.0, p)
        else:
            capture((head[0], head[1], head[2] - 2.0), 95.0, ahead + {"head34": 0.62, "side": 1.57, "nape": 2.5}.get(v, 0.0), 24.0, p)
    if os.environ.get("TD_EYES") == "1" and face is not None:
        mel = unreal.MaterialEditingLibrary
        for i in range(face.get_num_materials()):
            m = face.get_material(i)
            if m is None or "eye" not in m.get_name().lower():
                continue
            log("%d %s of %s" % (i, m.get_path_name(), m.get_base_material().get_name()))
            if isinstance(m, unreal.MaterialInstanceConstant) and "eyelash" not in m.get_name().lower():
                log("  scalars " + ", ".join("%s %.3g" % (k, mel.get_material_instance_scalar_parameter_value(m, k)) for k in mel.get_scalar_parameter_names(m)))
                vec = [(k, mel.get_material_instance_vector_parameter_value(m, k)) for k in mel.get_vector_parameter_names(m)]
                log("  vectors " + ", ".join("%s %.2g/%.2g/%.2g" % (k, c.r, c.g, c.b) for k, c in vec))
                tex = [(k, mel.get_material_instance_texture_parameter_value(m, k)) for k in mel.get_texture_parameter_names(m)]
                log("  textures " + ", ".join("%s %s" % (k, t.get_name() if t else None) for k, t in tex))
    log("%s: head at %s, facing %.0f degrees, %d components" % (n["name"], [round(x) for x in head], math.degrees(ahead), len(a.get_components_by_class(unreal.PrimitiveComponent))))


def step():
    now = time.time()
    if now - S["last"] < 0.5:
        return
    S["last"] = now
    if S["todo"] is None:
        if now - S["t0"] > 4.0:
            begin()
        return
    n = S["now"]
    if n is not None:
        if time.time() - n["t"] < HOLD:
            if True:                                                    # hair only arrives for a view that looks at it: keep looking
                capture((0.0, 0.0, 165.0), 95.0, math.pi / 2, 24.0, os.path.join(OUT, "warm.png"))
            return
        try:
            shoot(n)
        finally:
            if n["a"] is not None:
                eas.destroy_actor(n["a"])
            S["now"] = None
        return
    if S["todo"]:
        S["now"] = show(S["todo"].pop(0))
        return
    end("done")


def end(why):
    log(why)
    unreal.unregister_slate_post_tick_callback(handle)
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    """A slow load draws its progress bar, and that calls this again from inside itself: not twice at once."""
    if BUSY:
        return
    BUSY.append(1)
    try:
        step()
    except Exception:
        unreal.log_error("[TD cast] " + traceback.format_exc())
        if S["todo"] is None:
            end("could not begin")
    finally:
        BUSY.clear()


unreal.EditorPythonScripting.set_keep_python_script_alive(True)      # else the editor closes as soon as this file has run
handle = unreal.register_slate_post_tick_callback(tick)
