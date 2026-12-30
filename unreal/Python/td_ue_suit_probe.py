"""THE DROP - read-only probe of SKM_SuitArms (bounds, LODs, sections, materials). Closes the editor."""
import unreal

try:
    m = unreal.load_asset("/Game/TheDrop/Gear/SKM_SuitArms")
    b = m.get_bounds()
    lib = unreal.SkeletalMeshEditorSubsystem() if hasattr(unreal, "SkeletalMeshEditorSubsystem") else None
    mats = [(str(s.get_editor_property("material_slot_name")), str(s.get_editor_property("material_interface").get_path_name() if s.get_editor_property("material_interface") else None)) for s in m.get_editor_property("materials")]
    info = {"bounds_origin": str(b.origin), "extent": str(b.box_extent), "radius": b.sphere_radius, "mats": mats,
            "lods": m.get_lod_num() if hasattr(m, "get_lod_num") else None,
            "skeleton": str(m.get_editor_property("skeleton").get_path_name())}
    for name in ("M_Suit_Sleeve", "M_Suit_Glove"):
        mat = unreal.load_asset("/Game/TheDrop/Gear/Materials/" + name)
        info[name] = {"skel": mat.get_editor_property("used_with_skeletal_mesh"), "blend": str(mat.get_editor_property("blend_mode"))}
    unreal.log("[TD probe] " + str(info))
finally:
    unreal.SystemLibrary.quit_editor()
