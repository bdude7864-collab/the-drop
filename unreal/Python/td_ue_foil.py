"""The foil blanket's new roughness into the game: export/fire/T_Fire_Hero_ORM.png (blender/td_fire_foil.py) over /Game/TheDrop/Props/FireEngine/Textures/T_Fire_Hero_ORM,
and M_Fire_Load (blanket and foil, what breathes on the stretcher) gets less wet: rain runs off a foil, it does not polish it.
UnrealEditor-Cmd TheDrop.uproject -run=pythonscript -script=unreal/Python/td_ue_foil.py   Prints [TD foil]."""
import os

import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
TEX = "/Game/TheDrop/Props/FireEngine/Textures"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary

old = eal.load_asset(TEX + "/T_Fire_Hero_ORM")
keep = {k: old.get_editor_property(k) for k in ("srgb", "compression_settings", "lod_group", "flip_green_channel", "max_texture_size", "virtual_texture_streaming")}
task = unreal.AssetImportTask()
for k, v in (("filename", ROOT + "/export/fire/T_Fire_Hero_ORM.png"), ("destination_path", TEX), ("destination_name", "T_Fire_Hero_ORM"), ("automated", True), ("replace_existing", True), ("save", False)):
    task.set_editor_property(k, v)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
tex = eal.load_asset(TEX + "/T_Fire_Hero_ORM")
for k, v in keep.items():
    tex.set_editor_property(k, v)
eal.save_loaded_asset(tex, False)
mi = eal.load_asset("/Game/TheDrop/Props/FireEngine/Materials/M_Fire_Load")
was = mel.get_material_instance_scalar_parameter_value(mi, "WetAmt")
mel.set_material_instance_scalar_parameter_value(mi, "WetAmt", 0.35)
mel.update_material_instance(mi)
eal.save_loaded_asset(mi, False)
unreal.log("[TD foil] %s, WetAmt %.2f -> %.2f" % (keep, was, mel.get_material_instance_scalar_parameter_value(mi, "WetAmt")))
unreal.SystemLibrary.quit_editor()
