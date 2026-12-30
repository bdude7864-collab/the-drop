"""THE DROP - writes what a level and the city's assets hold to review/level_probe.json, so a script can be written against
real names instead of guesses: every actor (label, class, folder, place, size), every light's and fog's settings, every
city and kit mesh (slots, triangles, bounds, Nanite) and every material's parameters. Changes nothing. Run:

  UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=<THE_DROP>/unreal/Python/td_ue_level_probe.py -unattended

TD_PROBE_LEVEL picks the level (default L_HalloranCourt).
"""
import json
import os

import unreal

TAG = "[TD probe]"
LEVEL = os.environ.get("TD_PROBE_LEVEL", "/Game/TheDrop/Maps/L_HalloranCourt")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MESHES = ("/Game/TheDrop/City/Meshes", "/Game/TheDrop/Environment", "/Game/TheDrop/Props", "/Game/TheDrop/Gear")
MATS = ("/Game/TheDrop/Materials", "/Game/TheDrop/City/Materials")
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def v3(v, n=0):
    return [round(v.x, n), round(v.y, n), round(v.z, n)]


def actors():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    out = []
    for a in eas.get_all_level_actors():
        d = {"label": a.get_actor_label(), "class": a.get_class().get_name(), "folder": str(a.get_folder_path()),
             "loc": v3(a.get_actor_location()), "tags": [str(t) for t in a.tags]}
        r = a.get_actor_rotation()
        if abs(r.yaw) + abs(r.pitch) + abs(r.roll) > 0.01:
            d["rot"] = [round(r.pitch, 1), round(r.yaw, 1), round(r.roll, 1)]
        o, e = a.get_actor_bounds(False)
        d["centre"], d["half"] = v3(o), v3(e)
        if isinstance(a, unreal.TDInstancedSet):
            d["batches"] = [[b.get_editor_property("mesh").get_name() if b.get_editor_property("mesh") else None,
                             len(b.get_editor_property("transforms"))] for b in a.get_editor_property("batches")]
        sm = a.get_component_by_class(unreal.StaticMeshComponent)
        if sm and sm.static_mesh:
            d["mesh"] = sm.static_mesh.get_name()
        for L in a.get_components_by_class(unreal.LightComponentBase):
            c = {"type": L.get_class().get_name(), "intensity": round(L.get_editor_property("intensity"), 3)}
            for k in ("light_color", "attenuation_radius", "source_angle", "light_source_angle", "temperature", "use_temperature", "cast_shadows",
                      "volumetric_scattering_intensity", "real_time_capture"):
                try:
                    c[k] = str(L.get_editor_property(k))[:60]
                except Exception:  # noqa: not every light has every setting
                    pass
            d.setdefault("lights", []).append(c)
        if isinstance(a, unreal.ExponentialHeightFog):
            f = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
            d["fog"] = {k: str(f.get_editor_property(k))[:80] for k in ("fog_density", "fog_height_falloff", "start_distance", "enable_volumetric_fog")}
        out.append(d)
    return out


def meshes():
    out = {}
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for root in MESHES:
        for p in eal.list_assets(root, recursive=True):
            a = eal.load_asset(p)
            if not isinstance(a, unreal.StaticMesh):
                continue
            b = a.get_bounding_box()
            out[a.get_path_name().split(".")[0]] = {
                "slots": [[str(s.material_slot_name), s.material_interface.get_name() if s.material_interface else None] for s in a.static_materials],
                "tris": a.get_num_triangles(0), "min": v3(b.min), "max": v3(b.max),
                "nanite": a.get_editor_property("nanite_settings").enabled, "collision": sms.get_simple_collision_count(a)}
    return out


def materials():
    out = {}
    for root in MATS:
        for p in eal.list_assets(root, recursive=True):
            a = eal.load_asset(p)
            if isinstance(a, unreal.MaterialInterface):
                d = {"class": a.get_class().get_name(), "scalars": [str(n) for n in mel.get_scalar_parameter_names(a)],
                     "vectors": [str(n) for n in mel.get_vector_parameter_names(a)], "textures": [str(n) for n in mel.get_texture_parameter_names(a)]}
                if isinstance(a, unreal.MaterialInstanceConstant):
                    d["parent"] = a.get_editor_property("parent").get_name()
                else:
                    d["blend"] = str(a.get_editor_property("blend_mode")).split(".")[-1].split(":")[0]
                    d["ism"] = a.get_editor_property("used_with_instanced_static_meshes")
                    d["exprs"] = mel.get_num_material_expressions(a)
                out[a.get_path_name().split(".")[0]] = d
            elif isinstance(a, unreal.MaterialParameterCollection):
                out[a.get_path_name().split(".")[0]] = {"class": "MPC", "scalars": [str(n) for n in a.get_scalar_parameter_names()]}
    return out


def main():
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL):
        raise RuntimeError("could not load " + LEVEL)
    data = {"level": LEVEL}
    for name, fn in (("actors", actors), ("meshes", meshes), ("materials", materials)):
        try:
            data[name] = fn()
            unreal.log("%s %d %s" % (TAG, len(data[name]), name))
        except Exception as e:  # noqa: one failing part must not lose the others
            data[name] = {}
            unreal.log_error("%s %s: %s" % (TAG, name, e))
    with open(os.path.join(ROOT, "review", "level_probe.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)


try:
    main()
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    import traceback
    unreal.log_error("%s FAILED: %s\n%s" % (TAG, e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
