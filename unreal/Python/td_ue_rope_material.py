# THE DROP - creates M_TD_Rope, the material the rope component draws its mesh with.
#     q.ue("unreal/Python/td_ue_rope_material.py", tag="[TD rope material]", who="lead", level=True)
# An 11 mm low-stretch rope: a braided off-white sheath with two orange tracer yarns, worked grey by hands and mud. The mesh is a
# plain cylinder, one instance a piece, so the braid is worked out from the piece itself: the way round it (its own position) and
# how far along its own axis a point lies in the world. That holds for a rope in any direction: hanging, slung or on the ground.
import traceback

import unreal

PATH, NAME = "/Game/TheDrop/Materials", "M_TD_Rope"
FULL = PATH + "/" + NAME
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
CODE = """float a = atan2(L.y, L.x) * 2.5464791;          // sixteen strands round the rope
float z = dot(P, normalize(A));
float v = z * 1.55;
float2 s = float2(a + v, a - v);
float2 c = floor(s);
float2 f = abs(frac(s) - 0.5) * 2.0;              // 0 in the middle of a strand, 1 at its edge
bool over = frac((c.x + c.y) * 0.5) < 0.25;
float edge = over ? f.x : f.y;
float along = over ? f.y : f.x;
float relief = lerp(1.0, 0.30, smoothstep(0.55, 1.0, edge)) * lerp(1.0, 0.72, along * along);
float fine = 0.90 + 0.10 * sin((over ? s.y : s.x) * 37.0);
float near = saturate(1.25 - D / 260.0);          // too fine to draw from further off
float weave = lerp(0.74, relief * fine, near);
float id = over ? c.x : c.y;
float tracer = (abs(frac(id / 16.0 + 0.001) - 0.03) < 0.03) ? 1.0 : 0.0;
float mud = saturate(0.45 + 0.35 * sin(z * 0.047) + 0.30 * sin(z * 0.213 + 1.7 * sin(z * 0.071)));
float3 col = lerp(float3(0.27, 0.25, 0.205), float3(0.42, 0.105, 0.018), tracer * near);
col = lerp(col, float3(0.095, 0.083, 0.064), mud * 0.55);
return col * weave;"""


def node(cls, x, y, **props):
    e = mel.create_material_expression(mat, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


try:
    if eal.does_asset_exist(FULL):
        mat = eal.load_asset(FULL)
    else:
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, PATH, unreal.Material, unreal.MaterialFactoryNew())
    # Its old nodes stay in it, unconnected: the rope's class loads this material as the editor starts, and what is loaded then can't be
    # deleted (delete_all_material_expressions crashes the editor).
    # The rope is drawn with an instanced static mesh; without this flag a packaged game falls back to the default material.
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    pins = []
    for k in "LAPD":
        i = unreal.CustomInput()
        i.set_editor_property("input_name", k)
        pins.append(i)
    braid = node("Custom", -400, -100, description="braided sheath", code=CODE, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, inputs=pins)
    up = node("Constant3Vector", -950, -250, constant=unreal.LinearColor(0.0, 0.0, 1.0, 0.0))
    axis = node("Transform", -700, -250, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    assert mel.connect_material_expressions(up, "", axis, "")
    own = node("LocalPosition", -700, -120)
    own.set_editor_property("local_origin", unreal.LocalPositionOrigin.INSTANCE)
    for e, k in ((own, "L"), (axis, "A"), (node("WorldPosition", -700, 0), "P"), (node("PixelDepth", -700, 150), "D")):
        assert mel.connect_material_expressions(e, "", braid, k), k
    rough = node("Constant", -400, 100, r=0.88)
    assert mel.connect_material_property(braid, "", unreal.MaterialProperty.MP_BASE_COLOR)
    assert mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    unreal.log("[TD rope material] %s saved %s" % (FULL, eal.save_loaded_asset(mat, False)))
except Exception as e:  # noqa: the editor must still quit, or an unattended run hangs
    unreal.log_error("[TD rope material] FAILED: %s\n%s" % (e, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()
