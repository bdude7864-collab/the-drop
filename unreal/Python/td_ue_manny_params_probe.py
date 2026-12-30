"""THE DROP - read-only: list the parameters of the mannequin arms' materials. Closes the editor."""
import unreal

try:
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    mesh = None
    for data in reg.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "SkeletalMesh")):
        if str(data.asset_name) == "SKM_Manny_Simple":
            mesh = data.get_asset()
    out = []
    for slot in mesh.get_editor_property("materials"):
        mi = slot.get_editor_property("material_interface")
        mel = unreal.MaterialEditingLibrary
        vec = [str(n) for n in mel.get_vector_parameter_names(mi)] if mi else []
        sca = [str(n) for n in mel.get_scalar_parameter_names(mi)] if mi else []
        out.append((str(slot.get_editor_property("material_slot_name")), mi.get_path_name() if mi else None, vec, sca))
    unreal.log("[TD manny] " + str(out))
finally:
    unreal.SystemLibrary.quit_editor()
