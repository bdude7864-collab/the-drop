"""THE DROP - one-time player setup (run inside the Unreal Editor, after the C++ module is built).

Run from the Cmd box:  py "C:/THE_DROP/unreal/Python/td_ue_setup_character.py"
1. Creates /Game/TheDrop/Input/IA_Crouch and maps it to C and Left Ctrl in the template's IMC_Default.
2. Re-parents BP_FirstPersonCharacter to the C++ class ATDCharacter (crouch + rope component); its camera,
   arms and input graph stay as they are.
3. Sets the Blueprint's Crouch Action, compiles it and saves everything.
4. Creates IA_Jog (Left Shift) and, once the C++ with jogging is built, sets the Blueprint's Jog Action and copies
   ATDCharacter's real-body movement (walk 1.5 m/s, no steering or braking in mid-air, ...) over the template's
   values the Blueprint still carries. Run it again after changing those numbers in TDCharacter.cpp.
Safe to run again: it skips whatever is already done.
"""
import unreal

TAG = "[TD setup]"
IA_DIR = "/Game/TheDrop/Input"
CROUCH_KEYS = ("C", "LeftControl", "Gamepad_RightThumbstick")   # pad: hold R3
JOG_KEYS = ("LeftShift", "Gamepad_LeftThumbstick")               # pad: hold L3
# CharacterMovement values ATDCharacter sets in C++ that the template Blueprint overrides.
MOVE_KEYS = ("max_walk_speed", "max_walk_speed_crouched", "max_acceleration", "braking_deceleration_walking",
             "jump_z_velocity", "air_control", "braking_deceleration_falling", "falling_lateral_friction", "mass",
             "crouched_half_height")
# Character values ATDCharacter sets in C++ that the Blueprint may override.
CHARACTER_KEYS = ("crouched_eye_height",)


def log(msg):
    unreal.log("%s %s" % (TAG, msg))


def find_asset(name, class_name):
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for data in reg.get_assets_by_path("/Game", recursive=True):
        if str(data.asset_name) == name and str(data.asset_class_path.asset_name) == class_name:
            return data.get_asset()
    return None


def input_action(eas, name):
    path = IA_DIR + "/" + name
    if eas.does_asset_exist(path):
        return eas.load_asset(path)
    eas.make_directory(IA_DIR)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    ia = tools.create_asset(name, IA_DIR, unreal.InputAction, unreal.InputAction_Factory())
    eas.save_loaded_asset(ia, False)
    log("created %s" % path)
    return ia


def make_key(name):
    key = unreal.Key()            # FKey takes no constructor arguments in UE 5.8
    try:
        key.set_editor_property("key_name", name)
    except Exception:  # noqa
        key.import_text(name)
    return key


def mappings_of(imc):
    """The context's key mappings. UE 5.8 keeps them in default_key_mappings; older versions in mappings."""
    for path in (("default_key_mappings", "mappings"), ("mappings",)):
        try:
            value = imc
            for name in path:
                value = value.get_editor_property(name)
            if len(value) > 0 or path == ("mappings",):
                return list(value)
        except Exception:  # noqa - property not in this engine version
            continue
    return []


def count_mapping(imc, ia, key_name):
    n = 0
    for m in mappings_of(imc):
        if m.get_editor_property("action") == ia and str(m.get_editor_property("key").get_editor_property("key_name")) == key_name:
            n += 1
    return n


def map_keys(imc, ia, keys):
    """Leaves exactly one mapping of each key to ia (an earlier version of this script could add duplicates)."""
    for key_name in keys:
        n = count_mapping(imc, ia, key_name)
        if n == 1:
            continue
        removed = 0
        while n > 0 and removed < 10:
            imc.unmap_key(ia, make_key(key_name))
            removed += 1
            n = count_mapping(imc, ia, key_name)
        imc.map_key(ia, make_key(key_name))
        log("%s %s to %s in %s (%d mappings now)" % ("re-mapped" if removed else "mapped", key_name, ia.get_name(),
                                                     imc.get_name(), count_mapping(imc, ia, key_name)))


def main():
    eas = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    ia = input_action(eas, "IA_Crouch")
    ia_jog = input_action(eas, "IA_Jog")

    imc = find_asset("IMC_Default", "InputMappingContext")
    if imc is None:
        unreal.log_warning("%s IMC_Default not found: map IA_Crouch to C and IA_Jog to Left Shift by hand" % TAG)
    else:
        map_keys(imc, ia, CROUCH_KEYS)
        map_keys(imc, ia_jog, JOG_KEYS)
        eas.save_loaded_asset(imc, False)

    bp = find_asset("BP_FirstPersonCharacter", "Blueprint")
    if bp is None:
        unreal.log_warning("%s BP_FirstPersonCharacter not found" % TAG)
        return
    target = unreal.TDCharacter.static_class()
    parent = unreal.BlueprintEditorLibrary.get_blueprint_parent_class(bp) if hasattr(
        unreal.BlueprintEditorLibrary, "get_blueprint_parent_class") else None
    if parent != target:
        unreal.BlueprintEditorLibrary.reparent_blueprint(bp, target)
        log("re-parented BP_FirstPersonCharacter to TDCharacter")
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)

    cdo = unreal.get_default_object(bp.generated_class())
    cdo.set_editor_property("crouch_action", ia)
    native = unreal.get_default_object(target)
    if hasattr(native, "walk_speed"):
        cdo.set_editor_property("jog_action", ia_jog)
        src = native.get_editor_property("character_movement")
        dst = cdo.get_editor_property("character_movement")
        changed = []
        for key in MOVE_KEYS:
            value = src.get_editor_property(key)
            if abs(float(dst.get_editor_property(key)) - float(value)) > 1e-4:
                changed.append("%s %s -> %s" % (key, round(float(dst.get_editor_property(key)), 3), round(float(value), 3)))
                dst.set_editor_property(key, value)
        for key in CHARACTER_KEYS:
            value = native.get_editor_property(key)
            if abs(float(cdo.get_editor_property(key)) - float(value)) > 1e-4:
                changed.append("%s %s -> %s" % (key, round(float(cdo.get_editor_property(key)), 3), round(float(value), 3)))
                cdo.set_editor_property(key, value)
        log("movement from ATDCharacter: %s" % ("; ".join(changed) if changed else "already the same"))
    else:
        unreal.log_warning("%s ATDCharacter has no jogging yet: build the C++ and run this again" % TAG)
    eas.save_loaded_asset(bp, False)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("done: hold C or Left Ctrl to crouch, Left Shift to jog; the player carries the rope component")


main()
