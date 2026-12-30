"""THE DROP - what can be set in the materials of a mesh: TD_PARAMS = asset paths under /Game/TheDrop/, separated by commas (meshes or materials). Says the base, every number and every colour, and the textures."""
import os

import unreal

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def says(m, of):
    base = m.get_base_material() if m else None
    out = ["%s.%s = %.3g" % (of, n, mel.get_material_instance_scalar_parameter_value(m, n) if isinstance(m, unreal.MaterialInstanceConstant) else mel.get_material_default_scalar_parameter_value(m, n)) for n in mel.get_scalar_parameter_names(m)]
    for n in mel.get_vector_parameter_names(m):
        c = mel.get_material_instance_vector_parameter_value(m, n) if isinstance(m, unreal.MaterialInstanceConstant) else mel.get_material_default_vector_parameter_value(m, n)
        out.append("%s.%s = (%.3g, %.3g, %.3g)" % (of, n, c.r, c.g, c.b))
    out += ["%s.%s: texture" % (of, n) for n in mel.get_texture_parameter_names(m)]
    unreal.log("[TD params] %s of %s: %s" % (m.get_path_name().split(".")[0] if m else "-", base.get_name() if base else "-", "; ".join(out) or "nothing to set"))


for want in os.environ.get("TD_PARAMS", "").split(","):
    a = eal.load_asset("/Game/TheDrop/" + want.strip())
    if isinstance(a, unreal.StaticMesh):
        for s in a.get_editor_property("static_materials"):
            says(s.material_interface, str(s.material_slot_name))
    elif a is not None:
        says(a, a.get_name())
    else:
        unreal.log("[TD params] %s: missing" % want)
unreal.SystemLibrary.quit_editor()
