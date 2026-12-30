"""THE DROP - hair that is drawn as cards, and short hair that is painted on the skin.

The built MetaHumans have cards for their first and their third level of detail only, but the first one was set to strands: so beyond two and a half metres
there was nothing at all to draw, and everybody was bald there. Here the first level becomes the cards that belong to it. What has no cards (stubble, a shaved
head) comes with a picture of itself on the skin in the MetaHuman plugin: that and the skin of everybody who wears it are written to review/q/crops, for
paint_crops.py. Env TD_CROPS=in brings the painted skins back in and makes MI_<Name>_Face_Painted of them.

Cards that follow the skin are bent to it again in every frame, however far away they are: eleven of them at the rim of 1.6 took 3 ms of the render thread.
What grows on the skull moves with the skull alone, and beyond six metres nobody sees a brow move. So these levels sit on the head bone (on_head; the game
names the bone, UTDHumanComponent). TD_CROPS=head does only that.
"""
import os

import unreal

TAG = "[TD hair cards]"
eal, reg = unreal.EditorAssetLibrary, unreal.AssetRegistryHelpers.get_asset_registry()
BUILT = "/Game/TheDrop/Characters/MetaHumans/Built"
OUT = os.path.normpath(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "..", "review", "q", "crops"))
CARDS = unreal.GroomGeometryType.CARDS


def log(x):
    unreal.log_warning(TAG + " " + x)


def write(asset, name):
    t = unreal.AssetExportTask()
    t.set_editor_property("object", asset)
    t.set_editor_property("filename", os.path.join(OUT, name + ".png"))
    t.set_editor_property("automated", True)
    t.set_editor_property("prompt", False)
    t.set_editor_property("replace_identical", True)
    t.set_editor_property("exporter", unreal.TextureExporterPNG())
    return unreal.Exporter.run_asset_export_task(t)


def grooms():
    f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/HairStrandsCore", "GroomAsset")], package_paths=[BUILT], recursive_paths=True)
    return sorted(str(a.package_name) for a in reg.get_assets(f))


def out():
    os.makedirs(OUT, exist_ok=True)
    masks = {}
    f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "Texture2D")], package_paths=["/MetaHumanCharacter/Optional/Grooms/GroomAssets"], recursive_paths=True)
    for a in reg.get_assets(f):
        if str(a.asset_name).endswith("_baked"):
            masks[str(a.asset_name)[:-6]] = str(a.package_name)
    log("%d pictures of short hair in the plugin" % len(masks))
    wears, turned = {}, 0
    for path in grooms():
        who, name = path.split("/")[-3], path.split("/")[-1]
        g = eal.load_asset(path)
        have = {(c.get_editor_property("group_index"), c.get_editor_property("lod_index")) for c in g.get_editor_property("hair_groups_cards") if c.get_editor_property("imported_mesh") is not None}
        lods = g.get_editor_property("hair_groups_lod")
        kinds, change = [], False
        for i in range(len(lods)):
            group = lods[i]
            levels = group.get_editor_property("lo_ds")
            kinds.append("".join(str(l.get_editor_property("geometry_type")).split(".")[1][0] for l in levels))
            if (i, 1) in have and levels[1].get_editor_property("geometry_type") != CARDS:
                one = levels[1]
                one.set_editor_property("geometry_type", CARDS)
                levels[1] = one
                group.set_editor_property("lo_ds", levels)
                lods[i] = group
                change = True
            elif (i, 1) not in have and any(l == 1 for _, l in have) and levels[1].get_editor_property("visible"):
                one = levels[1]                             # the stray hairs of a ponytail: they would bring the strands back in for a handful of hairs
                one.set_editor_property("visible", False)
                levels[1] = one
                group.set_editor_property("lo_ds", levels)
                lods[i] = group
                change = True
        if change:
            g.set_editor_property("hair_groups_lod", lods)
            eal.save_loaded_asset(g, False)
            turned += 1
        log("%s %s: %s, cards for %s%s" % (who, name, " ".join(kinds), sorted(have) or "nothing", ", level 1 is cards now" if change else ""))
        if not have:
            wears.setdefault(who, []).append(name)
    log("%d grooms changed" % turned)
    on_head()
    done = set()
    for who, names in sorted(wears.items()):
        skin = eal.load_asset("%s/%s/Face/Baked/T_Head_LOD1_BC_VT" % (BUILT, who))
        if skin is None:
            log("%s has no such skin" % who)
            continue
        log("%s wears %s; skin %s written: %s" % (who, " ".join(names), skin.get_path_name().split("/")[-1], write(skin, "skin_" + who)))
        for n in names:
            if n in masks and n not in done:
                done.add(n)
                log("  %s written: %s" % (n, write(eal.load_asset(masks[n]), "mask_" + n)))
            elif n not in masks:
                log("  %s has no picture" % n)
        m = eal.load_asset("%s/%s/Face/Materials/MI_Face_Skin_Baked_LOD1_VT" % (BUILT, who))
        mel = unreal.MaterialEditingLibrary
        log("  textures of its material: " + ", ".join("%s=%s" % (p, (mel.get_material_instance_texture_parameter_value(m, p) or skin).get_name()) for p in mel.get_texture_parameter_names(m)))


def on_head():
    rigid, no = unreal.GroomBindingType.RIGID, unreal.GroomOverrideType.DISABLE
    turned = 0
    for path in grooms():
        name, g, n = path.split("/")[-1], eal.load_asset(path), 0
        lods = g.get_editor_property("hair_groups_lod")
        for i in range(len(lods)):
            group = lods[i]
            levels = group.get_editor_property("lo_ds")
            for k in range(1 if name.startswith("Hair") else 3, len(levels)):
                one = levels[k]
                if one.get_editor_property("geometry_type") != CARDS or one.get_editor_property("binding_type") == rigid:
                    continue
                for key, v in dict(binding_type=rigid, simulation=no, global_interpolation=no).items():
                    one.set_editor_property(key, v)
                levels[k] = one
                n += 1
            group.set_editor_property("lo_ds", levels)
            lods[i] = group
        if n:
            g.set_editor_property("hair_groups_lod", lods)
            eal.save_loaded_asset(g, False)
            turned += 1
        log("%s %s: %d levels put on the head bone" % (path.split("/")[-3], name, n))
    log("%d grooms sit on the head bone now" % turned)


def back():
    tools, mel = unreal.AssetToolsHelpers.get_asset_tools(), unreal.MaterialEditingLibrary
    for f in sorted(os.listdir(OUT)):
        if not f.startswith("painted_"):
            continue
        who = f[8:-4]
        folder = "/Game/TheDrop/Characters/%s/Kit" % who
        t = unreal.AssetImportTask()
        for k, v in dict(filename=os.path.join(OUT, f), destination_path=folder, destination_name="T_%s_Face_Painted" % who, automated=True, replace_existing=True, save=False).items():
            t.set_editor_property(k, v)
        tools.import_asset_tasks([t])
        tex = eal.load_asset(folder + "/T_%s_Face_Painted" % who)
        old = eal.load_asset("%s/%s/Face/Baked/T_Head_LOD1_BC_VT" % (BUILT, who))
        for k in ("compression_settings", "srgb", "virtual_texture_streaming", "lod_group", "compression_no_alpha"):
            try:
                tex.set_editor_property(k, old.get_editor_property(k))
            except Exception as e:  # noqa
                log("%s: %s" % (k, str(e)[:120]))
        eal.save_loaded_asset(tex, False)
        parent = eal.load_asset("%s/%s/Face/Materials/MI_Face_Skin_Baked_LOD1_VT" % (BUILT, who))
        path = folder + "/MI_%s_Face_Painted" % who
        mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(path.split("/")[-1], folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, parent)
        n = 0
        for p in mel.get_texture_parameter_names(parent):
            now = mel.get_material_instance_texture_parameter_value(parent, p)
            if now is not None and now.get_name() == old.get_name():
                mel.set_material_instance_texture_parameter_value(mi, p, tex)
                n += 1
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi, False)
        log("%s: painted skin %s in, %d parameter(s) set" % (who, tex.get_name(), n))


try:
    {"in": back, "head": on_head}.get(os.environ.get("TD_CROPS"), out)()
except Exception as e:  # noqa: the editor must still quit
    import traceback
    unreal.log_error("%s FAILED: %s %s" % (TAG, e, traceback.format_exc().replace("\n", " | ")[-700:]))
log("done")
unreal.SystemLibrary.quit_editor()
