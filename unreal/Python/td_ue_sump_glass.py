"""THE DROP - mission 4.2: the glass of Lena's mask fades with the mud.

  q.ue("unreal/Python/td_ue_sump_glass.py", tag="[TD glass]", who="lead")

The mud is a picture filter over everything solid; glass is drawn after it, so the mask shone through mud that hides the face behind it. M_Sump42_Glass
gets a scalar Reach, in centimetres: how far one sees (100000: as far as one likes, which is what every other user of the glass keeps). TDMissionSump sets it.
Run it again if td_ue_sump42_dive.py has made its materials afresh (TD_MASTER=1).
"""
import unreal

TAG = "[TD glass]"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
P = unreal.MaterialProperty


def main():
    m = eal.load_asset("/Game/TheDrop/Props/Sump42/Materials/M_Sump42_Glass")
    if "Reach" in [str(n) for n in mel.get_scalar_parameter_names(m)]:
        unreal.log("%s has it already" % TAG)
        return
    a, out = mel.get_material_property_input_node(m, P.MP_OPACITY), mel.get_material_property_input_node_output_name(m, P.MP_OPACITY)
    r = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -250, 760)
    r.set_editor_property("parameter_name", "Reach")
    r.set_editor_property("default_value", 100000.0)
    d = mel.create_material_expression(m, unreal.MaterialExpressionPixelDepth, -250, 840)
    c = mel.create_material_expression(m, unreal.MaterialExpressionCustom, 0, 700)
    c.set_editor_property("code", "return A * exp(-2.3 * D / max(R, 1.0));")
    c.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ins = []
    for k in ("A", "D", "R"):
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        ins.append(i)
    c.set_editor_property("inputs", ins)
    ok = [mel.connect_material_expressions(a, out, c, "A"), mel.connect_material_expressions(d, "", c, "D"), mel.connect_material_expressions(r, "", c, "R"), mel.connect_material_property(c, "", P.MP_OPACITY)]
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    unreal.log("%s Reach is in, links %s, %d pixel instructions" % (TAG, ok, mel.get_statistics(m).num_pixel_shader_instructions))


try:
    main()
finally:
    unreal.SystemLibrary.quit_editor()
