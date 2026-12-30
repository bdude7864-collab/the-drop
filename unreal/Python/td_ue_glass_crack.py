# THE DROP - the material for the cracks in pre-broken window glass (ATDBreakableGlass: fine lines along every broken
# edge). A fracture surface catches the light: pale grey, fairly smooth, both sides. Made once; run again to rebuild.
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_crack.py"
import unreal

TAG = "[TD crack]"
PATH = "/Game/TheDrop/Materials/HC/M_TD_GlassCrack"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
if eal.does_asset_exist(PATH):
    mat = eal.load_asset(PATH)
    mel.delete_all_material_expressions(mat)
else:
    folder, name = PATH.rsplit("/", 1)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("two_sided", True)


def const(value, x, y, prop):
    if isinstance(value, tuple):
        e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, x, y)
        e.set_editor_property("constant", unreal.LinearColor(value[0], value[1], value[2], 1.0))
    else:
        e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
        e.set_editor_property("r", value)
    mel.connect_material_property(e, "", prop)


const((0.62, 0.64, 0.63), -300, -100, unreal.MaterialProperty.MP_BASE_COLOR)
const(0.28, -300, 50, unreal.MaterialProperty.MP_ROUGHNESS)
const(0.6, -300, 150, unreal.MaterialProperty.MP_SPECULAR)
mel.recompile_material(mat)
eal.save_asset(PATH)
unreal.log("%s %s ready" % (TAG, PATH))
