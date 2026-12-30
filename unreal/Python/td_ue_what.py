"""THE DROP - what is this thing in the level: mesh, slots, materials and their textures. Changes nothing.

  q.ue("unreal/Python/td_ue_what.py", tag="[TD what]", who="lead", level=True, env={"TD_LEVEL": "/Game/TheDrop/Maps/L_M2_StreetBelow", "TD_NAMES": "Dalton_Car_1;Dalton_Bin"})

TD_NAMES: beginnings of actor labels, separated by semicolons. TD_NEAR=x,y,z,radius (cm) lists what stands there instead.
"""
import os

import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary


def log(m):
    unreal.log("[TD what] " + str(m))


def tell(a):
    p = a.get_actor_location()
    log("%s (%s) at %.0f %.0f %.0f, scale %s" % (a.get_actor_label(), a.get_class().get_name(), p.x, p.y, p.z, tuple(round(v, 2) for v in a.get_actor_scale3d().to_tuple())))
    for c in a.get_components_by_class(unreal.MeshComponent):
        mesh = c.get_editor_property("static_mesh") if isinstance(c, unreal.StaticMeshComponent) else None
        log("  %s: %s" % (c.get_name(), mesh.get_path_name().split(".")[0] if mesh else "-"))
        for i, m in enumerate(c.get_materials()):
            if not m:
                log("    slot %d: empty" % i)
                continue
            tex = []
            if isinstance(m, unreal.MaterialInstanceConstant):
                for n in mel.get_texture_parameter_names(m):
                    t = mel.get_material_instance_texture_parameter_value(m, n)
                    tex.append("%s=%s" % (n, t.get_path_name().split(".")[0] if t else None))
                for n in mel.get_vector_parameter_names(m):
                    v = mel.get_material_instance_vector_parameter_value(m, n)
                    tex.append("%s=(%.2f %.2f %.2f)" % (n, v.r, v.g, v.b))
            log("    slot %d: %s (%s) %s" % (i, m.get_path_name().split(".")[0], m.get_base_material().get_name(), "; ".join(tex)))


unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(os.environ["TD_LEVEL"])
near = os.environ.get("TD_NEAR", "")
if near:
    x, y, z, r = [float(v) for v in near.split(",")]
    for a in eas.get_all_level_actors():
        o, e = a.get_actor_bounds(False)
        if all(abs(c - q) < h + r for c, q, h in zip((o.x, o.y, o.z), (x, y, z), (e.x, e.y, e.z))) and max(e.x, e.y, e.z) < 3000:
            tell(a)
else:
    want = tuple(n for n in os.environ["TD_NAMES"].split(";") if n)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(want):
            tell(a)
log("done")
