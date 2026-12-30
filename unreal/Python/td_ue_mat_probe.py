"""Read-only: list a material's expressions and, for Custom nodes, which inputs are wired (TD_PROBE_MAT, default the
city window). Prints one line per finding with the [TD probe] tag."""
import os
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
TAG = "[TD probe]"

path = os.environ.get("TD_PROBE_MAT", "/Game/TheDrop/City/Materials/M_City_Window")
m = eal.load_asset(path)
unreal.log("%s %s loaded=%s" % (TAG, path, m is not None))
if m is not None:
    exprs = mel.get_material_expressions(m) if hasattr(mel, "get_material_expressions") else []
    unreal.log("%s %d expressions" % (TAG, len(exprs)))
    for e in exprs:
        if isinstance(e, unreal.MaterialExpressionCustom):
            names = [ci.get_editor_property("input_name") for ci in e.get_editor_property("inputs")]
            wired = mel.get_inputs_for_material_expression(m, e)
            unreal.log("%s custom %s names=%s" % (TAG, e.get_editor_property("description"), [str(n) for n in names]))
            unreal.log("%s custom wired=%s" % (TAG, [w.get_class().get_name() if w else None for w in wired]))
    for prop in ("MP_BASE_COLOR", "MP_EMISSIVE_COLOR", "MP_ROUGHNESS", "MP_SPECULAR"):
        node = mel.get_material_property_input_node(m, getattr(unreal.MaterialProperty, prop))
        unreal.log("%s %s <- %s" % (TAG, prop, node.get_class().get_name() if node else None))
