# THE DROP - open a level in the editor by name:  py "C:/THE_DROP/unreal/Python/td_ue_open.py" L_HalloranCourt
import sys
import unreal

name = sys.argv[1] if len(sys.argv) > 1 else "L_HalloranCourt"
registry = unreal.AssetRegistryHelpers.get_asset_registry()
worlds = registry.get_assets_by_class(unreal.TopLevelAssetPath("/Script/Engine", "World"))
found = [str(a.package_name) for a in worlds if str(a.asset_name) == name]
if not found:
    unreal.log_warning("[TD open] no level called %s" % name)
else:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(found[0])
    unreal.log("[TD open] %s" % found[0])
