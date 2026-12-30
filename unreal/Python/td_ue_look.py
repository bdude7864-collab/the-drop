"""THE DROP - pictures of a level from chosen places, without running the game. Saves nothing in the level.

  q.ue("unreal/Python/td_ue_look.py", tag="[TD look]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_M1_Aftershock",
       "TD_VIEWS": "top:7600,500,2600,-89,0,60;heap:7100,700,170,-8,-40,75", "TD_BIAS": "1.5", "TD_LAMP": "1"}, timeout=600)

A view: name:x,y,z,pitch,yaw,fov[,bias]. TD_LAMP=1 puts a head lamp on the camera (a spot of 900 cd, 34 degrees half cone). TD_LIT=1 adds an even light, to see what stands
where at night. TD_PUT=/Game/...:x,y,z,yaw;... stands meshes there for the pictures.
TD_AS_PLAYED=1 lights the level as ATDNightLevel does in the game. TD_HOOK=module: its before(view) is called before each picture (td_ue_cordon.py). Writes review/q/look_<name>.png, 1280 x 720.
"""
import os
import sys
import time
import traceback

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "review", "q")
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
VIEWS = [v for v in os.environ["TD_VIEWS"].split(";") if v]
BIAS, HOLD = float(os.environ.get("TD_BIAS", "0")), int(os.environ.get("TD_HOLD", "45"))
S = {"i": 0, "n": 0, "cap": None, "rt": None, "t0": time.time(), "lamp": None}


def log(m):
    unreal.log("[TD look] " + str(m))


def as_played(w):
    """The light as the game has it: ATDNightLevel takes the streamed city's own daylight away there and sets the weather. Nothing of this is saved."""
    own = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "TDNightLevel"]
    if not own:
        return
    here = own[0].get_outermost().get_name()
    kinds = (unreal.DirectionalLight, unreal.SkyLight, unreal.SkyAtmosphere, unreal.ExponentialHeightFog, unreal.PostProcessVolume)
    hide = [str(n) for n in own[0].get_editor_property("hide_meshes")]
    out = [a for a in eas.get_all_level_actors() if isinstance(a, kinds) and a.get_outermost().get_name() != here]
    n = len(out)
    for a in eas.get_all_level_actors():
        if a.get_outermost().get_name() != here:
            for c in a.get_components_by_class(unreal.StaticMeshComponent):
                m = c.static_mesh
                if m is not None and m.get_name() in hide:
                    c.set_visibility(False)
    # and nothing of the city stands where the mission has something else (ATDNightLevel::ClearSublevelBoxes)
    boxes = list(own[0].get_editor_property("clear_boxes"))
    within = lambda p: any(b.min.x < p.x < b.max.x and b.min.y < p.y < b.max.y and b.min.z < p.z < b.max.z for b in boxes)      # noqa: E731
    gone = 0
    for a in eas.get_all_level_actors() if boxes else []:
        if a.get_outermost().get_name() == here:
            continue
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            if isinstance(c, unreal.InstancedStaticMeshComponent) and c.static_mesh is not None:
                mid = c.static_mesh.get_bounding_box()
                mid = (mid.min + mid.max) * 0.5
                drop = [i for i in range(c.get_instance_count()) if within(unreal.MathLibrary.transform_location(c.get_instance_transform(i, True), mid))]
                for i in reversed(drop):
                    c.remove_instance(i)
                gone += len(drop)
            elif within(unreal.SystemLibrary.get_component_bounds(c)[0]):
                c.set_visibility(False)
                gone += 1
        for c in a.get_components_by_class(unreal.DecalComponent):
            if within(c.get_world_location()):
                c.set_visibility(False)
                gone += 1
    if boxes:
        log("as played: %d things of the city out of the way" % gone)
    for a in out:
        a.destroy_actor()
    mpc = unreal.EditorAssetLibrary.load_asset("/Game/TheDrop/Materials/MPC_TD_Weather")
    for k in ("rain", "wetness", "puddles", "gloom", "night", "blackout"):
        unreal.MaterialLibrary.set_scalar_parameter_value(w, mpc, k.title(), own[0].get_editor_property(k))
    log("as played: %d daylight actors of the city out" % n)


def begin():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(os.environ["TD_LEVEL"])
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    S["w"] = w
    S["rt"] = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1))
    if os.environ.get("TD_AS_PLAYED") == "1":
        as_played(w)
    for put in [x for x in os.environ.get("TD_PUT", "").split(";") if x]:
        path, n = put.split(":")
        n = [float(x) for x in n.split(",")]
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(n[0], n[1], n[2]), unreal.Rotator(roll=0.0, pitch=0.0, yaw=n[3]))
        a.static_mesh_component.set_static_mesh(unreal.EditorAssetLibrary.load_asset(path))
    if os.environ.get("TD_LIT") == "1":
        for yaw, lux in ((35.0, 2.0), (215.0, 0.9)):
            a = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 9000), unreal.Rotator(roll=0.0, pitch=-55.0, yaw=yaw))
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            c.set_editor_property("intensity", lux)
            c.set_editor_property("cast_shadows", yaw < 100.0)


def aim(v):
    name, nums = v.split(":")
    n = [float(x) for x in nums.split(",")]
    loc, rot = unreal.Vector(n[0], n[1], n[2]), unreal.Rotator(roll=0.0, pitch=n[3], yaw=n[4])
    if S["cap"] is None:
        S["cap"] = eas.spawn_actor_from_class(unreal.SceneCapture2D, loc, rot)
        if os.environ.get("TD_LAMP") == "1":
            S["lamp"] = eas.spawn_actor_from_class(unreal.SpotLight, loc, rot)
            c = S["lamp"].get_component_by_class(unreal.SpotLightComponent)
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            for k, x in (("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", 420.0), ("outer_cone_angle", 38.0), ("inner_cone_angle", 9.0), ("attenuation_radius", 4000.0), ("source_radius", 1.4)):
                c.set_editor_property(k, x)
    for a in (S["cap"], S["lamp"]):
        if a is not None:
            a.set_actor_location_and_rotation(loc, rot, False, False)
    if S["lamp"] is not None:
        S["lamp"].add_actor_world_offset(unreal.Vector(0, 0, 9), False, False)
    k = S["cap"].get_component_by_class(unreal.SceneCaptureComponent2D)
    k.set_editor_property("fov_angle", n[5])
    k.set_editor_property("texture_target", S["rt"])
    k.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    k.set_editor_property("capture_every_frame", True)
    k.set_editor_property("always_persist_rendering_state", True)
    pp = k.get_editor_property("post_process_settings")
    pp.set_editor_property("override_auto_exposure_bias", True)
    pp.set_editor_property("auto_exposure_bias", n[6] if len(n) > 6 else BIAS)
    k.set_editor_property("post_process_settings", pp)
    return name


def step(_):
    try:
        if S["i"] >= len(VIEWS) or time.time() - S["t0"] > 540:
            log("%d pictures" % S["i"])
            end()
            return
        if S["n"] == 0:
            if os.environ.get("TD_HOOK"):      # a module of this folder: before(name of the view) is called first
                os.environ["TD_CORDON_NO_RUN"] = "1"
                __import__(os.environ["TD_HOOK"]).before(VIEWS[S["i"]].split(":")[0])
            S["name"] = aim(VIEWS[S["i"]])
        S["n"] += 1
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
        last = HOLD if S["i"] else HOLD + 60
        if S["n"] == last - 14:
            unreal.AutomationLibrary.finish_loading_before_screenshot()      # textures and shaders, or it is all grey squares
        if S["n"] > last - 14:
            S["cap"].get_component_by_class(unreal.SceneCaptureComponent2D).capture_scene()
        if S["n"] >= last:
            unreal.RenderingLibrary.export_render_target(S["w"], S["rt"], OUT, "look_%s.png" % S["name"])
            S["i"], S["n"] = S["i"] + 1, 0
    except Exception as e:  # noqa: the editor must still quit
        unreal.log_error("[TD look] FAILED: %s\n%s" % (e, traceback.format_exc()))
        end()


def end():
    unreal.unregister_slate_post_tick_callback(S["cb"])
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)      # else the editor closes as soon as this file has run
    begin()
    S["cb"] = unreal.register_slate_post_tick_callback(step)
except Exception as e:  # noqa
    unreal.log_error("[TD look] FAILED: %s\n%s" % (e, traceback.format_exc()))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()
