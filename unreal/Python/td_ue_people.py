"""THE DROP - dresses the people who stand in the world: uniform, helmet and idle for each MetaHuman, on its own skeleton.

  q.ue("unreal/Python/td_ue_people.py", tag="[TD people]", who="lead", level=False, env={"TD_NAMES": "Ruiz"}, timeout=1200)

From export/Fire/<Name>/ (made by blender/clothes and blender/cast): SKM_Fire_<Name>.fbx, T_Fire_<Name>_{Coat,Trousers,Boots}_{BC,N,ORM}.png,
SM_Fire_Helmet_<Name>.fbx, and export/Fire/AS_TD_<Idle>.fbx. Makes /Game/TheDrop/Characters/Fire/: M_TD_FireKit (heavy cloth and rubber, dull, darker in the
rain with MPC_TD_Weather's Wetness), and per person the textures, instances, the clothes, the helmet and the idle. ATDPerson puts them on.
TD_NAMES=Eli does the same for Eli in his harness, from export/Eli/Kit/ into /Game/TheDrop/Characters/Eli/Kit (the gear on him has the materials of td_ue_gear.py),
TD_NAMES=Moss for Moss in hoodie, vest, beanie and headset, from export/Moss/Kit/ into /Game/TheDrop/Characters/Moss/Kit,
TD_NAMES=Ana for Ana in cardigan, pyjama trousers and socks, from export/Ana/Kit/ into /Game/TheDrop/Characters/Ana/Kit,
TD_NAMES=Looter for the looter in field jacket, rucksack, cap, head torch and dust mask, with his saw and pipe, from export/Looter/Kit/ into
/Game/TheDrop/Characters/Looter/Kit, and the four loops of his own (Work, Hold, Shoot, Limp) into .../Looter/Move, beside those of td_ue_retarget.py.
TD_NAMES=Theo for Theo Mercer in his caving suit, from export/Theo/Kit/ into /Game/TheDrop/Characters/Theo/Kit,
TD_NAMES=TheoCave for the same man in 3.6: faded oversuit, harness, leg brace, wool cap, from export/Theo/Cave/ into the same folder (TD_ONLY=idle: only his four loops),
TD_NAMES=Rigger for the man on the rope of 3.2, from export/Rigger/Kit/ into /Game/TheDrop/Characters/Rigger/Kit,
TD_NAMES=Hana for Hana Lee of the television, from export/Hana/Kit/ into /Game/TheDrop/Characters/Hana/Kit,
TD_NAMES=Okafor for Mr Okafor, his glasses and his torch, from export/Okafor/Kit/ into /Game/TheDrop/Characters/Okafor/Kit; the loop in which he sits lies in .../Okafor/Sit,
TD_NAMES=Carrick for Owen Carrick in suit, vest and hard hat, from export/Carrick/Kit/ into /Game/TheDrop/Characters/Carrick/Kit,
TD_NAMES=Lyle for the man from the council, from export/Lyle/Kit/ into /Game/TheDrop/Characters/Lyle/Kit,
TD_NAMES=Callum,Joyce,Gareth for the three on bus 41, who sit, from export/<Name>/Kit/ into /Game/TheDrop/Characters/<Name>/Kit.
TD_ONLY=fear brings in only the two clips of a frightened person (Scared, Startle).
TD_ONLY=materials leaves the meshes and textures alone; TD_ONLY=clothes brings in the clothes' mesh, TD_ONLY=helmet the helmet and nothing else.
TD_ONLY=meshes brings in clothes, hat and loops and leaves the textures alone (TheoCave, Rigger).
TD_NAMES=TheoCave TD_ONLY=crypt brings in only his suit without the harness (SKM_TheoCrypt_Kit, blender/clothes: TD_BARE=1 python3 harness.py theo2).
TD_TEXTURES=Boots,Coat brings in these textures again whatever TD_ONLY says.
TD_MASTER=1 makes the shared cloth material anew: only while no class of the game loads it at start-up (they do now), or the editor stops.
"""
import os

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(ROOT, "export", "Fire")
DEST = "/Game/TheDrop/Characters/Fire"
BUILT = "/Game/TheDrop/Characters/MetaHumans/Built"
MPC = "/Game/TheDrop/Materials/MPC_TD_Weather"
ONLY = os.environ.get("TD_ONLY", "")
SKEL = BUILT + "/Common/Female/Medium/NormalWeight/Body/metahuman_base_skel"      # men and women share this one
IDLES = {"Ruiz": "Officer_Idle", "Hale": "Crew_Idle", "Osei": "Crew_Idle"}
ELI_SRC, ELI_DEST, GEAR = os.path.join(ROOT, "export", "Eli", "Kit"), "/Game/TheDrop/Characters/Eli/Kit", "/Game/TheDrop/Gear/Materials"
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P, S = unreal.MaterialProperty, unreal.MaterialSamplerType


def log(m):
    unreal.log("[TD people] " + str(m))


def fbx(path, folder, name, ui):
    t = unreal.AssetImportTask()
    for k, v in (("filename", path), ("destination_path", folder), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False), ("options", ui)):
        t.set_editor_property(k, v)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")      # the old importer keeps the bones as they are
    try:
        tools.import_asset_tasks([t])
    finally:
        unreal.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 1")
    x = eal.load_asset(folder + "/" + name)
    if x is None:
        raise RuntimeError("%s was not imported: %s" % (name, list(t.get_editor_property("imported_object_paths"))))
    return x


def options(**kw):
    ui = unreal.FbxImportUI()
    for k, v in dict({"import_materials": False, "import_textures": False, "create_physics_asset": False, "automated_import_should_detect_type": False}, **kw).items():
        ui.set_editor_property(k, v)
    return ui


def texture(folder, path, name):
    kind = name.rsplit("_", 1)[-1]
    if ONLY not in ("materials", "clothes", "meshes", "crypt") or any(g and g in name for g in os.environ.get("TD_TEXTURES", "").split(",")):
        t = unreal.AssetImportTask()
        for k, v in (("filename", path), ("destination_path", folder), ("destination_name", name), ("automated", True), ("replace_existing", True), ("save", False)):
            t.set_editor_property(k, v)
        tools.import_asset_tasks([t])
    x = eal.load_asset(folder + "/" + name)
    x.set_editor_property("srgb", kind == "BC")
    x.set_editor_property("compression_settings", {"N": unreal.TextureCompressionSettings.TC_NORMALMAP, "ORM": unreal.TextureCompressionSettings.TC_MASKS}.get(kind, unreal.TextureCompressionSettings.TC_DEFAULT))
    x.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind == "N" else unreal.TextureGroup.TEXTUREGROUP_CHARACTER)
    eal.save_loaded_asset(x, False)
    return x


def master(first):
    path = DEST + "/M_TD_FireKit"
    if eal.does_asset_exist(path) and os.environ.get("TD_MASTER") != "1":
        return eal.load_asset(path)                               # the game's classes load it at the editor's start: emptying it then stops the editor
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_TD_FireKit", DEST, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(8):                                            # delete_all_material_expressions can crash the editor: one by one
        left = list(mel.get_material_expressions(m))
        if not left:
            break
        for e in left:
            mel.delete_material_expression(m, e)
    m.set_editor_property("used_with_skeletal_mesh", True)

    def ex(cls, x, y, **props):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def custom(x, y, code, out, **inputs):
        c = ex("Custom", x, y, code=code, output_type=out)
        pins = []
        for n in inputs:
            i = unreal.CustomInput()
            i.set_editor_property("input_name", n)
            pins.append(i)
        c.set_editor_property("inputs", pins)
        for n, src in inputs.items():
            node, pin = src if isinstance(src, tuple) else (src, "")
            assert mel.connect_material_expressions(node, pin, c, n), n
        return c

    def put(node, prop, pin=""):
        assert mel.connect_material_property(node, pin, prop), prop
    F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    num = lambda n, v, x, y: ex("ScalarParameter", x, y, parameter_name=n, default_value=v)
    tex = lambda n, k, y, s: ex("TextureSampleParameter2D", -900, y, parameter_name=n, texture=first[k], sampler_type=s)
    bc, orm, n = tex("BC", "BC", 0, S.SAMPLERTYPE_COLOR), tex("ORM", "ORM", 300, S.SAMPLERTYPE_MASKS), tex("Normal", "N", 600, S.SAMPLERTYPE_NORMAL)
    wet = ex("CollectionParameter", -900, 900, collection=eal.load_asset(MPC), parameter_name="Wetness")
    up = ex("VertexNormalWS", -900, 1000)
    # rain lands on the shoulders and the helmet side first and soaks in; cloth in the wet is darker, hardly smoother
    w = custom(-650, 900, "return saturate(W * K * (0.45 + 0.55 * saturate(U.z * 1.4 + 0.35)));", F1, W=wet, U=up, K=num("WetAmount", 1.0, -900, 1100))
    put(custom(-300, 0, "float g = dot(C, float3(0.3, 0.59, 0.11)); return lerp(C, lerp(g.xxx, C, 1.12) * D, W);", F3, C=(bc, "RGB"), W=w, D=num("WetDark", 0.58, -650, 200)), P.MP_BASE_COLOR)
    put(custom(-300, 300, "float r = saturate(A + B * R); return lerp(r, r * D, W);", F1, R=(orm, "G"), W=w, A=num("RoughBase", 0.12, -650, 300), B=num("RoughRange", 0.88, -650, 400), D=num("WetRough", 0.80, -650, 500)), P.MP_ROUGHNESS)
    put(n, P.MP_NORMAL, "RGB")
    put(orm, P.MP_AMBIENT_OCCLUSION, "R")
    put(num("Specular", 0.28, -300, 800), P.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def instance(folder, name, parent, tx, **numbers):
    path = folder + "/" + name
    i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, parent)
    for k, p in (("BC", "BC"), ("ORM", "ORM"), ("N", "Normal")):
        mel.set_material_instance_texture_parameter_value(i, p, tx[k])
    for k, v in numbers.items():
        mel.set_material_instance_scalar_parameter_value(i, k, v)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return i


def wear(mesh, mats, prop, slot, iface):
    slots = mesh.get_editor_property(prop)
    for i in range(len(slots)):
        k = slots[i]                                              # a copy: it has to go back into the array
        n = str(k.get_editor_property(slot))
        for want, mat in mats.items():
            if n.startswith(want):
                k.set_editor_property(iface, mat)
        slots[i] = k
    mesh.set_editor_property(prop, slots)
    log("%s wears %s" % (mesh.get_name(), [(str(k.get_editor_property(slot)), k.get_editor_property(iface).get_name() if k.get_editor_property(iface) else None) for k in mesh.get_editor_property(prop)]))


def hat(folder, src, asset, mats, solid=False):
    st = options(import_mesh=True, import_as_skeletal=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, import_animations=False)
    for k, v in (("combine_meshes", True), ("convert_scene_unit", True), ("auto_generate_collision", solid), ("generate_lightmap_u_vs", False), ("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)):
        st.static_mesh_import_data.set_editor_property(k, v)
    if eal.does_asset_exist(folder + "/" + asset):
        eal.delete_asset(folder + "/" + asset)                    # a second import over the first keeps the first one's size
    x = fbx(os.path.join(src, asset + ".fbx"), folder, asset, st)
    wear(x, mats, "static_materials", "material_slot_name", "material_interface")
    eal.save_loaded_asset(x, False)
    b = x.get_bounding_box()
    log("%s from %s to %s (centimetres; the head bone should be inside, near z 160)" % (asset, b.min, b.max))


def helmet(name, folder, src):
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    hard = [a for a in reg.get_assets_by_path("/Game/TheDrop", recursive=True) if str(a.asset_name) == "M_Fire_KitHard"]
    hat(folder, src, "SM_Fire_Helmet_" + name, {"": hard[0].get_asset()} if hard else {})


def clothes(folder, src, asset, mats):
    ui = options(import_mesh=True, import_as_skeletal=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, import_animations=False, skeleton=eal.load_asset(SKEL))
    data = ui.skeletal_mesh_import_data
    data.set_editor_property("import_morph_targets", False)
    data.set_editor_property("update_skeleton_reference_pose", False)
    data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = fbx(os.path.join(src, asset + ".fbx"), folder, asset, ui)
    wear(mesh, mats, "materials", "material_slot_name", "material_interface")
    try:
        ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        log("LODs: %s, now %d" % (ed.regenerate_lod(mesh, 4, False, False), ed.get_lod_count(mesh)))
    except Exception as e:  # noqa: more detail than needed far away is not worth a failure
        log("no LODs: %s" % e)
    eal.save_loaded_asset(mesh, False)
    b = mesh.get_bounds()
    log("%s on %s, centre %s half %s" % (mesh.get_name(), mesh.get_editor_property("skeleton").get_path_name(), b.origin, b.box_extent))


def stand(folder, path, asset):
    an = options(import_mesh=False, import_as_skeletal=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, import_animations=True, skeleton=eal.load_asset(SKEL))
    an.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
    an.anim_sequence_import_data.set_editor_property("import_custom_attribute", False)
    seq = fbx(path, folder, asset, an)
    # whose bones it was made for: without that the engine stretches it from the shared skeleton's size to the person's once more
    for at in (folder, folder.rsplit("/", 1)[0] + "/Kit"):
        worn = [p for p in (eal.list_assets(at, recursive=False) if eal.does_directory_exist(at) else []) if p.split("/")[-1].startswith("SKM_")]
        if worn:
            seq.set_editor_property("retarget_source_asset", eal.load_asset(worn[0]))
            break
    eal.save_loaded_asset(seq, False)
    log("%s: %.2f s, %d frames" % (seq.get_name(), seq.get_play_length(), unreal.AnimationLibrary.get_num_frames(seq)))


def frights(name):
    """The two clips of somebody who is afraid, made by blender/cast/idle.py: the game looks for them beside his first loop, under its name with another ending."""
    base = IDLES.get(name, name).split("_")[0]
    folder, src, asset = {"Moss": ("/Game/TheDrop/Characters/Moss/Kit", "Moss/Kit", "Moss"), "Looter": ("/Game/TheDrop/Characters/Looter/Move", "Looter/Kit", "Looter")}.get(name) or (DEST + "/" + name, "Fire", name + "_" + base)
    for end in ("Scared", "Startle"):
        path = os.path.join(ROOT, "export", *src.split("/"), "AS_TD_%s_%s.fbx" % (base, end))
        if os.path.exists(path):
            stand(folder, path, "AS_TD_%s_%s" % (asset, end))


def person(name, kit):
    folder, src = DEST + "/" + name, os.path.join(SRC, name)
    if ONLY == "helmet":
        helmet(name, folder, src)
        return kit
    tx = {g: {k: texture(folder, os.path.join(src, "T_Fire_%s_%s_%s.png" % (name, g, k)), "T_Fire_%s_%s_%s" % (name, g, k)) for k in ("BC", "N", "ORM")} for g in ("Coat", "Trousers", "Boots")}
    kit = kit or master(tx["Coat"])
    mats = {"M_Fire_" + g: instance(folder, "MI_Fire_%s_%s" % (name, g), kit, tx[g], **({"RoughBase": 0.30, "RoughRange": 0.62, "Specular": 0.34, "WetRough": 0.62} if g == "Boots" else {})) for g in tx}
    mats["M_Boots"] = mats["M_Fire_Boots"]
    mats["M_Skin"] = eal.load_asset("%s/%s/Body/Materials/MI_Body_Baked_VT" % (BUILT, name))
    if ONLY == "materials":
        return kit
    clothes(folder, src, "SKM_Fire_" + name, mats)
    if ONLY == "clothes":
        return kit
    stand(folder, os.path.join(SRC, "AS_TD_%s.fbx" % IDLES[name]), "AS_TD_%s_%s" % (name, IDLES[name]))
    helmet(name, folder, src)
    return kit


def eli(kit):
    """The rope worker: his own clothes, the harness with its buckles, and the gear of the first-person view hanging on it."""
    tx = {g: {k: texture(ELI_DEST, os.path.join(ELI_SRC, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")}
          for g in ("Eli_Jacket", "Eli_Trousers", "Eli_Boots", "Eli_Webbing", "Eli_Metal", "Gear_Helmet")}
    kit = kit or (eal.load_asset(DEST + "/M_TD_FireKit") if eal.does_asset_exist(DEST + "/M_TD_FireKit") else master(tx["Eli_Jacket"]))
    hard = eal.load_asset(GEAR + "/M_TD_Gear")
    if not hard.get_editor_property("used_with_skeletal_mesh"):
        hard.set_editor_property("used_with_skeletal_mesh", True)
        mel.recompile_material(hard)
        eal.save_loaded_asset(hard, False)
    how = {"Eli_Boots": {"RoughBase": 0.34, "RoughRange": 0.62, "Specular": 0.26}, "Eli_Webbing": {"Specular": 0.22}}
    mats = {"M_" + g: instance(ELI_DEST, "MI_" + g, hard if g in ("Eli_Metal", "Gear_Helmet") else kit, tx[g], **how.get(g, {})) for g in tx}
    for g in ("Croll", "HandAscender", "Descender"):
        mats["M_Gear_" + g] = eal.load_asset(GEAR + "/MI_Gear_" + g)
    mats["M_Eli_Gloves"] = eal.load_asset("/Game/TheDrop/Characters/Eli/Arms/M_Eli_Gloves")
    mats["M_Skin"] = eal.load_asset(BUILT + "/Eli/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY != "helmet":
        clothes(ELI_DEST, ELI_SRC, "SKM_Eli_Kit", mats)
        if ONLY == "clothes":
            return kit
        stand(ELI_DEST, os.path.join(ELI_SRC, "AS_TD_Eli_Idle.fbx"), "AS_TD_Eli_Idle")
    hat(ELI_DEST, ELI_SRC, "SM_Eli_Helmet", mats)
    return kit


def moss(kit):
    """The one at the radio: hoodie under a puffer vest, cargo trousers, high boots; beanie, curls and headset hang on his head."""
    dest, src = "/Game/TheDrop/Characters/Moss/Kit", os.path.join(ROOT, "export", "Moss", "Kit")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")}
          for g in ("Moss_Top", "Moss_Trousers", "Moss_Boots", "Moss_Knit", "Moss_Rib", "Moss_Headset", "Moss_Hair")}
    kit = kit or (eal.load_asset(DEST + "/M_TD_FireKit") if eal.does_asset_exist(DEST + "/M_TD_FireKit") else master(tx["Moss_Top"]))
    how = {"Moss_Top": {"Specular": 0.30}, "Moss_Headset": {"Specular": 0.40, "WetRough": 0.55}, "Moss_Hair": {"Specular": 0.30, "WetDark": 0.70}, "Moss_Boots": {"Specular": 0.26}}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **how.get(g, {})) for g in tx}
    hair = mats["M_Moss_Hair"]                                    # ribbons: seen from both sides
    o = hair.get_editor_property("base_property_overrides")
    o.set_editor_property("override_two_sided", True)
    o.set_editor_property("two_sided", True)
    hair.set_editor_property("base_property_overrides", o)
    mel.update_material_instance(hair)
    eal.save_loaded_asset(hair, False)
    mats["M_Skin"] = eal.load_asset(BUILT + "/Moss/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY != "helmet":
        clothes(dest, src, "SKM_Moss_Kit", mats)
        if ONLY == "clothes":
            return kit
        stand(dest, os.path.join(src, "AS_TD_Moss_Idle.fbx"), "AS_TD_Moss_Idle")
    hat(dest, src, "SM_Moss_Head", mats)
    return kit


def ana(kit):
    """The woman under the wardrobe: a knitted cardigan open over a T-shirt, flannel trousers, thick socks, all pale with plaster. She lies indoors: the rain does not reach her."""
    dest, src = "/Game/TheDrop/Characters/Ana/Kit", os.path.join(ROOT, "export", "Ana", "Kit")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ("Ana_Top", "Ana_Trousers", "Ana_Socks")}
    kit = kit or (eal.load_asset(DEST + "/M_TD_FireKit") if eal.does_asset_exist(DEST + "/M_TD_FireKit") else master(tx["Ana_Top"]))
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], Specular=0.20, WetAmount=0.0) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Ana/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    clothes(dest, src, "SKM_Ana_Kit", mats)
    if ONLY != "clothes":
        stand(dest, os.path.join(src, "AS_TD_Ana_Idle.fbx"), "AS_TD_Ana_Idle")
    return kit


def looter(kit):
    """The man at the copper: a waxed jacket with a rucksack over it, a watch cap with a head torch, a mask with two filters, a hacksaw and a length of pipe."""
    top, src = "/Game/TheDrop/Characters/Looter", os.path.join(ROOT, "export", "Looter", "Kit")
    dest = top + "/Kit"
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")}
          for g in ("Looter_Jacket", "Looter_Pack", "Looter_Trousers", "Looter_Boots", "Looter_Gloves", "Looter_Knit", "Looter_Gear", "Looter_Tools")}
    kit = kit or (eal.load_asset(DEST + "/M_TD_FireKit") if eal.does_asset_exist(DEST + "/M_TD_FireKit") else master(tx["Looter_Jacket"]))
    how = {"Looter_Gear": {"Specular": 0.36, "WetRough": 0.60}, "Looter_Boots": {"Specular": 0.26}, "Looter_Gloves": {"Specular": 0.30}, "Looter_Tools": {"Specular": 0.45, "WetRough": 0.60}}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.35}, **how.get(g, {}))) for g in tx}      # it drips down here, it does not rain
    mats["M_Looter_Lamp"] = eal.load_asset(top + "/Materials/MI_Looter_Lamp")
    mats["M_Skin"] = eal.load_asset(BUILT + "/Looter/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY != "helmet":
        clothes(dest, src, "SKM_Looter_Kit", mats)
        if ONLY == "clothes":
            return kit
        for loop in ("Work", "Hold", "Shoot", "Limp"):
            stand(top + "/Move", os.path.join(src, "AS_TD_Looter_%s.fbx" % loop), "AS_TD_Looter_" + loop)
    hat(dest, src, "SM_Looter_Head", mats)
    hat(dest, src, "SM_Looter_Saw", mats, True)
    hat(dest, src, "SM_Looter_Pipe", mats, True)
    return kit


PASSENGERS = {"Callum": ("Top", "Trousers", "Boots", "Knit"), "Joyce": ("Top", "Trousers", "Boots", "Glove"), "Gareth": ("Top", "Trousers", "Boots")}


def passenger(name, kit):
    """One of the three on bus 41: the clothes of blender/clothes/bus.py (and on Joyce's left hand the glove of joyce_glove.py) and the loop in which they sit (blender/cast/idle.py, <name>_sit). They have a roof over them."""
    dest, src = "/Game/TheDrop/Characters/%s/Kit" % name, os.path.join(ROOT, "export", name, "Kit")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ["%s_%s" % (name, p) for p in PASSENGERS[name]]}
    kit = kit or (eal.load_asset(DEST + "/M_TD_FireKit") if eal.does_asset_exist(DEST + "/M_TD_FireKit") else master(tx[name + "_Top"]))
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], Specular=0.24 if g.endswith("Boots") else 0.20, WetAmount=0.0) for g in tx}
    mats["M_Skin"] = eal.load_asset("%s/%s/Body/Materials/MI_Body_Baked_VT" % (BUILT, name))
    if ONLY == "materials":
        return kit
    if ONLY != "idle":
        clothes(dest, src, "SKM_%s_Kit" % name, mats)
    if ONLY != "clothes":
        stand(dest, os.path.join(src, "AS_TD_%s_Idle.fbx" % name), "AS_TD_%s_Idle" % name)
    return kit


def theo(kit):
    """Theo Mercer: the taped caving suit of blender/clothes/theo.py, wellingtons and an old red helmet. He lies in Ana's loop, on the same skeleton."""
    dest, src = "/Game/TheDrop/Characters/Theo/Kit", os.path.join(ROOT, "export", "Theo", "Kit")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ("Theo_Suit", "Theo_Legs", "Theo_Boots", "Theo_Helmet")}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    how = {"Theo_Suit": {"Specular": 0.30, "WetRough": 0.60}, "Theo_Legs": {"Specular": 0.30, "WetRough": 0.60}, "Theo_Boots": {"Specular": 0.36}, "Theo_Helmet": {"Specular": 0.40, "WetRough": 0.55}}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.35}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Theo/Body/Materials/MI_Body_Baked_VT")
    mats["M_Gear_Helmet"] = mats["M_Theo_Helmet"]
    mats["M_Eli_Webbing"], mats["M_Eli_Metal"] = [eal.load_asset(ELI_DEST + "/MI_Eli_" + n) for n in ("Webbing", "Metal")]
    if ONLY == "materials":
        return kit
    if ONLY != "helmet":
        clothes(dest, src, "SKM_Theo_Kit", mats)
    if ONLY != "clothes":
        hat(dest, src, "SM_Theo_Helmet", mats)
    return kit


def okafor_kit(kit):
    """Mr Okafor: a darned cardigan buttoned over shirt and tie, grey flannels wet to the knee, his slippers in two carrier bags (blender/clothes/okafor.py, okafor_bags.py,
    okafor_linen.py), and five loops. The one in which he sits lies in a folder of its own: the game looks for a frightened loop beside the loop somebody plays, and
    that one is made for a man on his feet."""
    top, src = "/Game/TheDrop/Characters/Okafor", os.path.join(ROOT, "export", "Okafor", "Kit")
    dest = top + "/Kit"
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ("Okafor_Top", "Okafor_Trousers", "Okafor_Bags", "Okafor_Linen")}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    how = {"Okafor_Top": {"Specular": 0.18}, "Okafor_Trousers": {"Specular": 0.30}, "Okafor_Bags": {"Specular": 0.46, "RoughBase": 0.06}, "Okafor_Linen": {"Specular": 0.28}}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.15}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Okafor/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY not in ("idle", "helmet"):
        clothes(dest, src, "SKM_Okafor_Kit", mats)
    if ONLY not in ("clothes", "helmet"):
        for loop in ("Idle", "Walk", "Scared", "Startle"):
            stand(dest, os.path.join(src, "AS_TD_Okafor_%s.fbx" % loop), "AS_TD_Okafor_" + loop)
        stand(top + "/Sit", os.path.join(src, "AS_TD_Okafor_Sit.fbx"), "AS_TD_Okafor_Sit")
    return kit


def okafor(sits=True):
    """What an ATDPerson needs to be Mr Okafor, for the scripts that build a level (import this module there: it does nothing by itself then)."""
    top = "/Game/TheDrop/Characters/Okafor"
    got = {"human": unreal.load_object(None, BUILT + "/Okafor/BP_Okafor.BP_Okafor_C"), "kit": eal.load_asset(top + "/Kit/SKM_Okafor_Kit"),
           "idle": eal.load_asset(top + ("/Sit/AS_TD_Okafor_Sit" if sits else "/Kit/AS_TD_Okafor_Idle")), "hidden_under_helmet": []}
    if eal.does_asset_exist(top + "/Kit/SM_Okafor_Glasses"):
        got["helmet"] = eal.load_asset(top + "/Kit/SM_Okafor_Glasses")
    return got


def carrick_kit(kit):
    """Owen Carrick: a navy suit in a fine herringbone, a white shirt without a tie, a high-visibility vest with the folds of its packet in it, black shoes with one splash of
    mud, a steel watch (blender/clothes/carrick.py, carrick_fine.py), a white hard hat (blender/cast/carrick_hat.py) and two loops. He has no frightened ones: nothing startles him.
    The rain has stopped when he comes, and nothing about him is wet."""
    dest, src = "/Game/TheDrop/Characters/Carrick/Kit", os.path.join(ROOT, "export", "Carrick", "Kit")
    parts = ("Suit", "Vest", "Trousers", "Linen", "Shoes", "Watch", "Hat")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ["Carrick_" + p for p in parts]}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    how = {"Carrick_Suit": {"Specular": 0.22}, "Carrick_Trousers": {"Specular": 0.22}, "Carrick_Vest": {"Specular": 0.28}, "Carrick_Linen": {"Specular": 0.24},
           "Carrick_Shoes": {"Specular": 0.36, "RoughBase": 0.06}, "Carrick_Hat": {"Specular": 0.42, "RoughBase": 0.06}}
    hard = eal.load_asset(GEAR + "/M_TD_Gear")                    # the watch is steel: this one knows metal
    mats = {"M_" + g: instance(dest, "MI_" + g, hard if g.endswith("Watch") else kit, tx[g], **(dict({"WetAmount": 0.0}, **how[g]) if g in how else {})) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Carrick/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY not in ("idle", "helmet"):
        clothes(dest, src, "SKM_Carrick_Kit", mats)
    if ONLY not in ("clothes", "helmet"):
        for loop in ("Idle", "Talk"):
            stand(dest, os.path.join(src, "AS_TD_Carrick_%s.fbx" % loop), "AS_TD_Carrick_" + loop)
    if ONLY not in ("clothes", "idle"):
        hat(dest, src, "SM_Carrick_Hat", mats)
    return kit


def lyle_kit(kit):
    """Peter Lyle from the council: a thin nylon anorak, wet trousers and shoes, the lanyard with his card and a clipboard held to his chest (blender/clothes/lyle.py,
    lyle_fine.py). One loop."""
    dest, src = "/Game/TheDrop/Characters/Lyle/Kit", os.path.join(ROOT, "export", "Lyle", "Kit")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ("Lyle_Anorak", "Lyle_Trousers", "Lyle_Boots", "Lyle_Things")}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    how = {"Lyle_Anorak": {"Specular": 0.30}, "Lyle_Trousers": {"Specular": 0.24}, "Lyle_Boots": {"Specular": 0.40, "RoughBase": 0.06}, "Lyle_Things": {"Specular": 0.34}}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.0}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Lyle/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY != "idle":
        clothes(dest, src, "SKM_Lyle_Kit", mats)
    if ONLY != "clothes":
        stand(dest, os.path.join(src, "AS_TD_Lyle_Idle.fbx"), "AS_TD_Lyle_Idle")
    return kit


def lyle():
    """The same for Peter Lyle."""
    top = "/Game/TheDrop/Characters/Lyle/Kit"
    return {"human": unreal.load_object(None, BUILT + "/Lyle/BP_Lyle.BP_Lyle_C"), "kit": eal.load_asset(top + "/SKM_Lyle_Kit"), "idle": eal.load_asset(top + "/AS_TD_Lyle_Idle"), "hidden_under_helmet": []}


def carrick():
    """What an ATDPerson needs to be Owen Carrick, for the scripts that build a level (import this module there: it does nothing by itself then)."""
    top = "/Game/TheDrop/Characters/Carrick/Kit"
    return {"human": unreal.load_object(None, BUILT + "/Carrick/BP_Carrick.BP_Carrick_C"), "kit": eal.load_asset(top + "/SKM_Carrick_Kit"), "idle": eal.load_asset(top + "/AS_TD_Carrick_Idle"),
            "helmet": eal.load_asset(top + "/SM_Carrick_Hat"), "hidden_under_helmet": []}


def lens(folder, name):
    """Glass for spectacles with a coat against reflections on it: what little it gives back is greenish, a lamp still flashes in it, and it hides no eyes. The colour is
    what the surface reflects when you look straight at it (about one hundredth, as such a coat has it), the rest of what stands behind it comes through."""
    mel, path = unreal.MaterialEditingLibrary, folder + "/" + name
    m = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ALPHA_COMPOSITE)
    m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.set_editor_property("cast_ray_traced_shadows", False)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(0.0065, 0.0120, 0.0110, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for i, (v, to) in enumerate(((1.0, unreal.MaterialProperty.MP_METALLIC), (0.05, unreal.MaterialProperty.MP_ROUGHNESS), (0.02, unreal.MaterialProperty.MP_OPACITY))):
        k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 120 + 90 * i)
        k.set_editor_property("r", v)
        mel.connect_material_property(k, "", to)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def priya_kit(kit):
    """Dr Priya Shah: a teal rain shell with its hood down, a geologist's vest over it, sand-coloured trousers, walking boots and a new rucksack with her white helmet on it
    (blender/clothes/priya.py, priya_hood.py, priya_helmet.py), what she carries (priya_fine.py), her plait (priya_braid.py), glasses and the stud in her nose
    (blender/cast/priya_glasses.py), five loops, and the notebook and the pencil for one of them (blender/cast/priya_notebook.py). One evening's rain is painted on what looks up. Her hair is cut for the plait by td_ue_priya_hair.py."""
    dest, src = "/Game/TheDrop/Characters/Priya/Kit", os.path.join(ROOT, "export", "Priya", "Kit")
    parts = ("Shell", "Vest", "Trousers", "Boots", "Pack", "Hood", "Things", "Braid", "Helmet", "Glasses", "Notebook")
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in ["Priya_" + p for p in parts]}
    kit, hard = kit or eal.load_asset(DEST + "/M_TD_FireKit"), eal.load_asset(GEAR + "/M_TD_Gear")                    # the second one knows metal
    how = {"Priya_Shell": {"Specular": 0.34}, "Priya_Hood": {"Specular": 0.34}, "Priya_Vest": {"Specular": 0.24}, "Priya_Trousers": {"Specular": 0.22}, "Priya_Pack": {"Specular": 0.30},
           "Priya_Boots": {"Specular": 0.28}, "Priya_Braid": {"Specular": 0.16}, "Priya_Helmet": {"Specular": 0.42, "RoughBase": 0.04}}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit if g in how else hard, tx[g], **(dict({"WetAmount": 0.0}, **how[g]) if g in how else {})) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Priya/Body/Materials/MI_Body_Baked_VT")
    mats["M_Priya_Lens"] = lens(dest, "M_Priya_Lens")
    if ONLY == "materials":
        return kit
    if ONLY not in ("idle", "helmet", "hands"):
        clothes(dest, src, "SKM_Priya_Kit", mats)
    if ONLY not in ("clothes", "helmet", "hands"):
        for loop in ("Idle", "Talk", "Walk", "Level", "Sit"):
            if os.path.exists(os.path.join(src, "AS_TD_Priya_%s.fbx" % loop)):
                stand(dest, os.path.join(src, "AS_TD_Priya_%s.fbx" % loop), "AS_TD_Priya_" + loop)
    if ONLY not in ("clothes", "idle", "hands"):
        hat(dest, src, "SM_Priya_Glasses", mats)
    if ONLY not in ("clothes", "idle", "helmet"):
        for held in ("Notebook", "Pencil"):                             # what she holds in the loop Level: UTDHumanComponent::Fix(it, "hand_l" or "hand_r", identity)
            hat(dest, src, "SM_Priya_" + held, mats)
    return kit


def priya():
    """What an ATDPerson needs to be Dr Priya Shah. Her glasses take the place of the helmet; the helmet itself hangs on her rucksack and is part of the kit."""
    top = "/Game/TheDrop/Characters/Priya/Kit"
    return {"human": unreal.load_object(None, BUILT + "/Priya/BP_Priya.BP_Priya_C"), "kit": eal.load_asset(top + "/SKM_Priya_Kit"), "idle": eal.load_asset(top + "/AS_TD_Priya_Idle"),
            "helmet": eal.load_asset(top + "/SM_Priya_Glasses"), "hidden_under_helmet": []}


def whole_neck(folder, who):
    """The skin of the face once more, without the cut that td_ue_face_cut.py makes in it for a high collar: for the piece of neck that a kit brings itself (blender/clothes/neck_skin.py)."""
    name, face = "MI_%s_Neck" % who, eal.load_asset("%s/%s/Face/Materials/MI_Face_Skin_Baked_LOD1_VT" % (BUILT, who))
    i = eal.load_asset(folder + "/" + name) if eal.does_asset_exist(folder + "/" + name) else tools.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(i, face)
    mel.set_material_instance_scalar_parameter_value(i, "TD_CutZ", -1000.0)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    return i


def ruiz_kit(kit):
    """Ruiz suspended, in her own clothes: an old sweatshirt of the fire service, jeans, work boots (blender/clothes/ruiz_own.py). TD_NAMES=RuizOwn; "Ruiz" is her fire kit. Her loop is that of the kit."""
    dest, src = "/Game/TheDrop/Characters/Ruiz/Kit", os.path.join(ROOT, "export", "Ruiz", "Kit")
    how = {"Ruiz_Sweat": {"Specular": 0.18}, "Ruiz_Jeans": {"Specular": 0.22}, "Ruiz_Boots": {"Specular": 0.30, "RoughBase": 0.05}}
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in how}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.0}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Ruiz/Body/Materials/MI_Body_Baked_VT")
    mats["M_Ruiz_Neck"] = whole_neck(dest, "Ruiz")
    if ONLY == "materials":
        return kit
    if ONLY != "idle":
        clothes(dest, src, "SKM_Ruiz_Kit", mats)
    if ONLY != "clothes":
        stand(dest, os.path.join(src, "AS_TD_Ruiz_Idle.fbx"), "AS_TD_Ruiz_Idle")
    return kit


def lena_kit(kit):
    """Dr Lena Ward: a waxed jacket over a thick jumper, canvas trousers in black wellington boots (blender/clothes/lena.py). Two loops: standing with her hands in the
    jacket's pockets, and sitting on something 40 cm high, her forearms on her thighs. Sun spots on her skin and
    the sign on the inside of her left wrist are in the skin's material (td_ue_face_cut.py)."""
    dest, src = "/Game/TheDrop/Characters/Lena/Kit", os.path.join(ROOT, "export", "Lena", "Kit")
    how = {"Lena_Jacket": {"Specular": 0.34}, "Lena_Jumper": {"Specular": 0.16}, "Lena_Trousers": {"Specular": 0.20}, "Lena_Boots": {"Specular": 0.40, "RoughBase": 0.04}}
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in how}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.0}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Lena/Body/Materials/MI_Body_Baked_VT")
    if ONLY == "materials":
        return kit
    if ONLY != "idle":
        clothes(dest, src, "SKM_Lena_Kit", mats)
    if ONLY != "clothes":
        for way in ("Idle", "Sit"):
            stand(dest, os.path.join(src, "AS_TD_Lena_%s.fbx" % way), "AS_TD_Lena_%s" % way)
    return kit


def nothing(dest, name="M_Theo_Nothing"):
    """A material that draws nothing, for the part of a kit that is not to be seen just now."""
    path = dest + "/" + name
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    m = tools.create_asset(name, dest, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("used_with_skeletal_mesh", True)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -200, 0)
    c.set_editor_property("r", 0.0)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def theo_cave_kit(kit):
    """Theo Mercer underground, mission 3.6: the oxblood oversuit in one piece, faded and taped, a harness with old webbing, a brace over its left leg, his reading glasses on a cord
    (blender/clothes/theo_cave.py, harness.py theo2), the red helmet over a wool cap (blender/cast/theo_cave_helmet.py), and four loops of 8 s: SitWall, Hang, Lie, Crutches (blender/cast/idle.py
    theo_wall ...). The steel ring at his belt is there twice: slot M_Theo_RingShut wears MI_Theo_Metal and slot M_Theo_RingOpen wears M_Theo_Nothing; exchange the two and the ring is open."""
    dest, src = "/Game/TheDrop/Characters/Theo/Kit", os.path.join(ROOT, "export", "Theo", "Cave")
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    hard = eal.load_asset(GEAR + "/M_TD_Gear")
    how = {"Theo_CaveTop": {"Specular": 0.26}, "Theo_CaveLegs": {"Specular": 0.26}, "Theo_CaveBoots": {"Specular": 0.36}, "Theo_Webbing": {"Specular": 0.18}, "Theo_Brace": {"Specular": 0.20},
           "Theo_Cap": {"Specular": 0.12}, "Theo_Metal": {}}
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in how}
    mats = {"M_" + g: instance(dest, "MI_" + g, hard if g == "Theo_Metal" else kit, tx[g], **(dict({"WetAmount": 0.10}, **how[g]) if g != "Theo_Metal" else {})) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Theo/Body/Materials/MI_Body_Baked_VT")
    mats["M_Theo_Helmet"] = eal.load_asset(dest + "/MI_Theo_Helmet")
    mats["M_Theo_Glasses"], lens = [eal.load_asset("/Game/TheDrop/Characters/Okafor/Kit/" + n) for n in ("MI_Okafor_Glasses", "M_Okafor_Lens")]
    if lens is not None and not lens.get_editor_property("used_with_skeletal_mesh"):
        lens.set_editor_property("used_with_skeletal_mesh", True)
        mel.recompile_material(lens)
        eal.save_loaded_asset(lens, False)
    mats["M_Theo_Lens"], mats["M_Theo_RingShut"], mats["M_Theo_RingOpen"] = lens, mats["M_Theo_Metal"], nothing(dest)
    for g in ("Croll", "HandAscender", "Descender"):
        mats["M_Gear_" + g] = eal.load_asset(GEAR + "/MI_Gear_" + g)
    if ONLY == "materials":
        return kit
    if ONLY in ("", "meshes", "clothes", "crypt"):                 # the same suit on the next afternoon, mission 3.7: no harness, no gear, only the brace and his glasses
        clothes(dest, src, "SKM_TheoCrypt_Kit", mats)
    if ONLY == "crypt":
        return kit
    if ONLY not in ("helmet", "idle"):
        clothes(dest, src, "SKM_TheoCave_Kit", mats)
    if ONLY not in ("clothes", "idle"):
        hat(dest, src, "SM_TheoCave_Helmet", mats)
    if ONLY not in ("clothes", "helmet"):
        for way in ("SitWall", "Hang", "Lie", "Crutches"):
            stand(dest, os.path.join(src, "AS_TD_Theo_%s.fbx" % way), "AS_TD_Theo_" + way)
    return kit


def priya_mud(kit):
    """The paint of Dr Shah's white helmet after she has smeared clay over it with both hands (3.2, blender/clothes/priya_mud.py): MI_Priya_HelmetMud, to be put where MI_Priya_Helmet is."""
    dest, src = "/Game/TheDrop/Characters/Priya/Kit", os.path.join(ROOT, "export", "Priya", "Kit")
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    tx = {k: texture(dest, os.path.join(src, "T_Priya_HelmetMud_%s.png" % k), "T_Priya_HelmetMud_" + k) for k in ("BC", "N", "ORM")}
    instance(dest, "MI_Priya_HelmetMud", kit, tx, WetAmount=0.0, Specular=0.34, RoughBase=0.02)
    log("MI_Priya_HelmetMud is there")
    return kit


def rigger_kit(kit):
    """The man on the rope in 3.2, night shift of Carrick's firm: high-visibility jacket, navy trousers, black boots, all with the grey slurry of the drill on it (blender/clothes/rigger.py), in the
    harness of Eli's make, and one loop of 12 s in which he hangs on his rope. His body has Owen Carrick's measures."""
    dest, src = "/Game/TheDrop/Characters/Rigger/Kit", os.path.join(ROOT, "export", "Rigger", "Kit")
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    how = {"Rigger_Jacket": {"Specular": 0.24}, "Rigger_Trousers": {"Specular": 0.22}, "Rigger_Boots": {"Specular": 0.34}}
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in how}
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.35}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Rigger/Body/Materials/MI_Body_Baked_VT")
    mats["M_Eli_Webbing"], mats["M_Eli_Metal"] = [eal.load_asset(ELI_DEST + "/MI_Eli_" + n) for n in ("Webbing", "Metal")]
    for g in ("Croll", "HandAscender", "Descender"):
        mats["M_Gear_" + g] = eal.load_asset(GEAR + "/MI_Gear_" + g)
    if ONLY == "materials":
        return kit
    if ONLY != "idle":
        clothes(dest, src, "SKM_Rigger_Kit", mats)
    if ONLY != "clothes":
        stand(dest, os.path.join(src, "AS_TD_Rigger_Hang.fbx"), "AS_TD_Rigger_Hang")
    return kit


def hana_kit(kit):
    """Hana Lee, reporter, mission 3.7: the red rain jacket of her station, open over a fine jumper, jeans, trainers, lanyard and press card (blender/clothes/hana.py, hana_things.py) and the
    ponytail that goes on where the wardrobe's hair ends (hana_tail.py). Three loops: Idle (a paper cup in her right hand), Sit (on a seat 45 cm high, both hands round the cup), Mic.
    What she holds is part of the kit, in slots of its own: M_Hana_Cup wears MI_Hana_Things, M_Hana_Mic and M_Hana_MicSign wear M_Hana_Nothing. For AS_TD_Hana_Mic turn that round: nothing on the cup,
    MI_Hana_Things on M_Hana_Mic, MI_Hana_Sign on M_Hana_MicSign. The station's sign is one small texture, T_Hana_Sign: the whole of it on the jacket, its left square on the microphone;
    another name needs "python3 hana_things.py sign" and TD_NAMES=Hana TD_ONLY=materials TD_TEXTURES=Hana_Sign."""
    dest, src = "/Game/TheDrop/Characters/Hana/Kit", os.path.join(ROOT, "export", "Hana", "Kit")
    how = {"Hana_Jacket": {"Specular": 0.36}, "Hana_Jumper": {"Specular": 0.16}, "Hana_Jeans": {"Specular": 0.20}, "Hana_Trainers": {"Specular": 0.30}, "Hana_Things": {"Specular": 0.40},
           "Hana_Sign": {"Specular": 0.20}, "Hana_Tail": {"Specular": 0.46}}
    tx = {g: {k: texture(dest, os.path.join(src, "T_%s_%s.png" % (g, k)), "T_%s_%s" % (g, k)) for k in ("BC", "N", "ORM")} for g in how}
    kit = kit or eal.load_asset(DEST + "/M_TD_FireKit")
    mats = {"M_" + g: instance(dest, "MI_" + g, kit, tx[g], **dict({"WetAmount": 0.0}, **how[g])) for g in tx}
    mats["M_Skin"] = eal.load_asset(BUILT + "/Hana/Body/Materials/MI_Body_Baked_VT")
    mats["M_Hana_Cup"] = mats["M_Hana_Things"]
    mats["M_Hana_Mic"] = mats["M_Hana_MicSign"] = nothing(dest, "M_Hana_Nothing")
    if ONLY == "materials":
        return kit
    if ONLY != "idle":
        clothes(dest, src, "SKM_Hana_Kit", mats)
    if ONLY != "clothes":
        for way in ("Idle", "Sit", "Mic"):
            stand(dest, os.path.join(src, "AS_TD_Hana_%s.fbx" % way), "AS_TD_Hana_%s" % way)
    return kit


OWN = {"Hana": hana_kit, "PriyaMud": priya_mud, "Rigger": rigger_kit, "TheoCave": theo_cave_kit, "RuizOwn": ruiz_kit, "Lena": lena_kit, "Eli": eli, "Moss": moss, "Ana": ana, "Looter": looter, "Theo": theo, "Okafor": okafor_kit, "Carrick": carrick_kit, "Lyle": lyle_kit, "Priya": priya_kit}
OWN.update({n: (lambda kit, n=n: passenger(n, kit)) for n in PASSENGERS})
if __name__ == "__main__":
    try:
        kit = None
        for who in [n for n in os.environ.get("TD_NAMES", "Ruiz").split(",") if n]:
            if ONLY != "fear":
                kit = OWN[who](kit) if who in OWN else person(who, kit)
            if ONLY in ("", "fear") and who not in ("Okafor", "Carrick", "Lyle", "Priya", "RuizOwn", "Lena", "TheoCave", "Rigger", "PriyaMud", "Hana"):
                frights(who)
        log("done")
    except Exception as e:  # noqa: the editor must still quit
        import traceback
        unreal.log_error("[TD people] FAILED: %s\n%s" % (e, traceback.format_exc()))
    finally:
        unreal.SystemLibrary.quit_editor()
