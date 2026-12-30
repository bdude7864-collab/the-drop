"""THE DROP - what the hair of the cast is made of at which distance: the levels of every groom. Writes nothing."""
import unreal

ar = unreal.AssetRegistryHelpers.get_asset_registry()
f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/HairStrandsCore", "GroomAsset")], package_paths=["/Game"], recursive_paths=True)
seen = {}
for d in ar.get_assets(f):
    g = d.get_asset()
    if g is None:
        continue
    out = []
    for grp in g.get_editor_property("hair_groups_lod"):
        out.append(" ".join("%s@%.2f%s" % (str(l.get_editor_property("geometry_type")).split(".")[-1].split(":")[0][:6], l.get_editor_property("screen_size"), "" if l.get_editor_property("visible") else "x") for l in grp.get_editor_property("lo_ds")))
    k = " | ".join(sorted(set(out)))
    seen.setdefault(k, []).append(str(d.asset_name))
for k, v in seen.items():
    unreal.log("[TD groom] %d of %s ...: %s" % (len(v), ", ".join(v[:5]), k))
unreal.SystemLibrary.quit_editor()
