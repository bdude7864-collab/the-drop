"""THE DROP - review renders of MetaHuman Characters in a headless editor.

Loads the MetaHuman Character assets named in review/mh_review_job.json, spawns each one's live editor actor in a fresh
dark level with a three-light studio setup, and saves turnaround and headshot captures (SceneCapture2D, manual
exposure) to review/mh_<name>_<view>_<t>.png at a few times while the shaders compile. Optional per-character edits
from the job (face coefficient offsets, body, skin, eyes, eyelashes and teeth) are applied first and saved; a value
"enum:<EnumClass>.<MEMBER>" is that enum member ("<EnumClass>.*" its first member that isn't NONE). Run with:

  UnrealEditor.exe TheDrop.uproject -ExecCmds="py <THE_DROP>/unreal/Python/td_ue_mh_review.py" -unattended -nosplash

The job file: {"characters": [{"path": "/Game/...", "edits": {...}}], "times": [30, 90], "size": 768, "views": [...]}.
Writes review/mh_review_status.json as it goes; quits the editor when done.
"""
import json
import math
import os
import time

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REVIEW = os.path.join(ROOT, "review")
JOB = json.load(open(os.path.join(REVIEW, "mh_review_job.json")))
STATUS = os.path.join(REVIEW, "mh_review_status.json")
sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
st = {"t0": time.time(), "phase": "start", "shots": [], "notes": []}


def dump():
    open(STATUS, "w").write(json.dumps(st, indent=1, default=str))


def body(c, b):
    cons = sub.get_body_constraints(character=c, scale_measurement_ranges_with_height=False)
    by = {str(x.name): x for x in cons}
    for name, v in b.items():
        x = by.get(name)
        if x is None:
            st["notes"].append("no body constraint " + name)
            continue
        x.is_active = True
        if name in ("Fat", "Masculine/Feminine", "Muscularity"):   # 0..1 across the constraint's range
            x.target_measurement = x.min_measurement + (x.max_measurement - x.min_measurement) * max(0.0, min(1.0, v))
        else:                                                         # a measurement in cm
            x.target_measurement = max(x.min_measurement, min(x.max_measurement, v))
    sub.set_body_constraints(character=c, body_constraints=list(by.values()))
    sub.commit_body_state(character=c)


def enum_value(v):
    """A job value "enum:<EnumClass>.<MEMBER>" is that enum member; "<EnumClass>.*" picks its first member that isn't NONE."""
    if not (isinstance(v, str) and v.startswith("enum:")):
        return v
    cls, mem = v[5:].split(".", 1)
    e = getattr(unreal, cls)
    names = [n for n in dir(e) if n.isupper()]
    st.setdefault("enums", {})[cls] = names
    if mem == "*":
        mem = next(n for n in names if n != "NONE")
    return getattr(e, mem)


def skin(c, s):
    ss = c.skin_settings
    for k, v in s.items():
        if k.startswith("freckles_"):
            setattr(ss.freckles, k[9:], enum_value(v))
        else:
            setattr(ss.skin, k, enum_value(v))
    sub.commit_skin_settings(character=c, skin_settings=ss)


def head(c, h):
    """Eyelashes and teeth: keys "eyelashes_<property>" and "teeth_<property>"."""
    hs = c.head_model_settings
    for k, v in h.items():
        part, prop = k.split("_", 1)
        setattr(getattr(hs, part), prop, enum_value(v))
    sub.commit_head_model_settings(character=c, head_model_settings=hs)


def eyes(c, e):
    es = c.eyes_settings
    for eye in (es.eye_left, es.eye_right):
        for k, v in e.items():
            setattr(eye.iris, k, v)
    sub.commit_eyes_settings(character=c, eyes_settings=es)


def regions(co):
    """The face state as the face model lays it out: a count, then per region [scale, qx, qy, qz, qw, tx, ty, tz, n] and
    n model weights (all 0 on the template face). Region centres are in cm, y up, z forward, x to the character's left."""
    out, i = [], 1
    for _ in range(int(co[0])):
        n = int(co[i + 8])
        out.append((i, n))
        i += 9 + n
    return out


def face(c, f):
    """Reshape the face: seeded gaussian weights on every region's model (scale = how far from the template), and/or
    per-region scale / move / turn (degrees about x, y, z) for the deliberate features."""
    co = list(sub.get_face_model_coefficients(c))
    if f.get("dump"):
        st.setdefault("coef_default", {})[c.get_name()] = co
    regs = regions(co)
    rnd = f.get("random")
    if rnd:
        import random
        g = random.Random(int(rnd.get("seed", 1)))
        sc = float(rnd.get("scale", 0.5))
        per = rnd.get("per_region") or {}
        for r, (i, n) in enumerate(regs):
            k = float(per.get(str(r), 1.0))
            for j in range(n):
                co[i + 9 + j] += g.gauss(0.0, sc * k)
    for key, e in (f.get("regions") or {}).items():
        i, n = regs[int(key)]
        if "scale" in e:
            co[i] *= float(e["scale"])
        if "move" in e:
            for k in range(3):
                co[i + 5 + k] += float(e["move"][k])
        if "turn" in e:
            q = unreal.Quat()
            rx, ry, rz = [float(v) for v in e["turn"]]
            q = unreal.Rotator(roll=rx, pitch=ry, yaw=rz).quaternion()
            co[i + 1], co[i + 2], co[i + 3], co[i + 4] = q.x, q.y, q.z, q.w
    sub.set_face_model_coefficients(c, co)
    sub.commit_face_state(c)


def studio(world, at, height):
    """Key, fill and rim on a dark floor; the characters face the -X direction found by the views."""
    def light(cls, loc, rot, inten, color=(1.0, 1.0, 1.0), **kw):
        a = eas.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=rot[0], yaw=rot[1]))
        comp = a.get_component_by_class(unreal.LightComponent)
        comp.set_editor_property("intensity", inten)
        comp.set_editor_property("light_color", unreal.Color(int(color[0] * 255), int(color[1] * 255), int(color[2] * 255), 255))
        for k, v in kw.items():
            comp.set_editor_property(k, v)
        return a
    x, y = at
    h = height
    # directional key from the front-left above, fill from the right, a cool rim from behind
    k = float(JOB.get("key_yaw", 140.0))
    light(unreal.DirectionalLight, (x, y, h + 200), (-35.0, k), 6.0)
    light(unreal.DirectionalLight, (x, y, h + 200), (-10.0, k + 90.0), 1.6, (0.92, 0.96, 1.0))
    light(unreal.DirectionalLight, (x, y, h + 200), (-25.0, k + 200.0), 3.0, (0.85, 0.9, 1.0))


def capture(world, rt, loc, look_at, fov, path, bias):
    cap = eas.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*loc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    d = unreal.Vector(look_at[0] - loc[0], look_at[1] - loc[1], look_at[2] - loc[2])
    rot = unreal.MathLibrary.make_rot_from_x(d)
    cap.set_actor_rotation(rot, False)
    comp = cap.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("fov_angle", fov)
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("capture_every_frame", False)
    pp = comp.get_editor_property("post_process_settings")
    pp.set_editor_property("override_auto_exposure_method", True)
    pp.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    pp.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
    pp.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
    pp.set_editor_property("override_auto_exposure_bias", True)
    pp.set_editor_property("auto_exposure_bias", bias)
    comp.set_editor_property("post_process_settings", pp)
    comp.set_editor_property("post_process_blend_weight", 1.0)
    comp.capture_scene()
    folder, fn = os.path.split(path)
    unreal.RenderingLibrary.export_render_target(world, rt, folder, fn)
    eas.destroy_actor(cap)
    st["shots"].append(fn)


def main():
    lvl = "/Game/TheDrop/Dev/L_MH_Review"
    if eal.does_asset_exist(lvl):
        les.load_level(lvl)
    else:
        les.new_level(lvl)
    for a in eas.get_all_level_actors():   # a bare black room every time (the level is never saved with these)
        eas.destroy_actor(a)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    size = int(JOB.get("size", 768))
    rt = unreal.RenderingLibrary.create_render_target2d(world, size, size, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1))
    chars = []
    for i, job in enumerate(JOB["characters"]):
        if job.get("recreate") and eal.does_asset_exist(job["path"]):
            eal.delete_asset(job["path"])
        c = unreal.load_asset(job["path"]) if eal.does_asset_exist(job["path"]) else None
        if c is None and job.get("create"):
            pkg, name = job["path"].rsplit("/", 1)
            c = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, pkg, unreal.MetaHumanCharacter, unreal.MetaHumanCharacterFactoryNew())
            eal.save_loaded_asset(c)
        if c is None:
            st["notes"].append("missing " + job["path"])
            continue
        if not sub.try_add_object_to_edit(character=c):
            st["notes"].append("could not edit " + job["path"])
            continue
        e = job.get("edits") or {}
        if "body" in e:
            body(c, e["body"])
            try:   # the head and neck follow the new body
                ok = sub.fit_face_state_from_body_with_eyes_teeth_template(c, None, None, None, False)
                st["notes"].append("%s face fitted to body: %s" % (c.get_name(), ok))
            except Exception as ex:
                st["notes"].append("fit face: %s" % ex)
        if "face" in e:
            face(c, e["face"])
        if "skin" in e:
            skin(c, e["skin"])
        if "eyes" in e:
            eyes(c, e["eyes"])
        if "head" in e:
            try:
                head(c, e["head"])
            except Exception as ex:
                st["notes"].append("head: %s" % ex)
        if job.get("preview"):
            try:
                c.set_editor_property("preview_material_type", getattr(unreal.MetaHumanCharacterSkinPreviewMaterial, job["preview"]))
            except Exception as ex:
                st["notes"].append("preview: %s" % ex)
        st.setdefault("preview_types", [n for n in dir(unreal.MetaHumanCharacterSkinPreviewMaterial) if n.isupper()])
        st.setdefault("preview_now", {})[c.get_name()] = str(c.get_editor_property("preview_material_type"))
        if e:
            eal.save_loaded_asset(c)
        a = sub.spawn_meta_human_actor(c, True)
        x = i * 400.0
        if a is not None:
            a.set_actor_location(unreal.Vector(x, 0, 0), False, False)
        chars.append((c, job, x))
    studio(world, (0, 0), 160)
    st["phase"] = "spawned"
    dump()
    times = list(JOB.get("times", [40, 120]))
    views = JOB.get("views", ["front", "left", "back", "right", "head"])
    bias = float(JOB.get("bias", 0.0))
    t_spawn = time.time()

    def shoot(tag):
        for c, job, x in chars:
            n = job.get("name") or c.get_name()
            hh = float(job.get("head_z", 160.0))
            for v in views:
                if v in ("head", "head34"):
                    yaw = math.radians(float(job.get("front_yaw", 0.0)) + (35.0 if v == "head34" else 0.0))
                    loc = (x + 75 * math.cos(yaw), 75 * math.sin(yaw), hh + 2)
                    capture(world, rt, loc, (x, 0, hh), 30.0, os.path.join(REVIEW, "mh_%s_%s_%s.png" % (n, v, tag)), bias)
                else:
                    yaw = math.radians({"front": 0, "left": 90, "back": 180, "right": 270}[v] + float(job.get("front_yaw", 0.0)))
                    loc = (x + 380 * math.cos(yaw), 380 * math.sin(yaw), 100)
                    capture(world, rt, loc, (x, 0, 95), 32.0, os.path.join(REVIEW, "mh_%s_%s_%s.png" % (n, v, tag)), bias)
        dump()

    last = [0.0]

    def tick(dt):
        now = time.time()
        if now - last[0] < 1.0:
            return
        last[0] = now
        el = now - t_spawn
        while times and el >= times[0]:
            shoot("%03d" % int(times.pop(0)))
        st["elapsed"] = round(el)
        if not times:
            st["phase"] = "done"
            dump()
            for c, job, x in chars:
                try:
                    sub.remove_object_to_edit(c)
                except Exception:
                    pass
            unreal.unregister_slate_post_tick_callback(handle[0])
            unreal.SystemLibrary.quit_editor()

    handle = [unreal.register_slate_post_tick_callback(tick)]


try:
    main()
except Exception:
    import traceback
    st["phase"] = "error"
    st["error"] = traceback.format_exc()
    dump()
    unreal.SystemLibrary.quit_editor()
