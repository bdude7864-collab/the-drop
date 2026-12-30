"""THE DROP - how big the loose pieces of the rim are, and whether somebody can stand on them (cm)."""
import unreal

eal = unreal.EditorAssetLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
out = []
for p in sorted(eal.list_assets("/Game/TheDrop/Environment/Rim/Meshes", False)):
    m = eal.load_asset(p)
    if isinstance(m, unreal.StaticMesh) and any(k in p for k in ("Chunk", "Kerb", "Slab")):
        b = m.get_bounding_box()
        d = b.max - b.min
        out.append("%s %.0fx%.0fx%.0f z%.0f" % (p.rsplit(".", 1)[-1].replace("SM_Rim_", ""), d.x, d.y, d.z, b.min.z))
unreal.log("@@MAP@@ " + "; ".join(out))
unreal.SystemLibrary.quit_editor()
