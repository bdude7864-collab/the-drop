# THE DROP - look at a deeper layer's wear on the level that's open, in the editor viewport:
#   py "C:/THE_DROP/unreal/Python/td_ue_depth_preview.py" 150     (as if 150 m down)
#   py "C:/THE_DROP/unreal/Python/td_ue_depth_preview.py" 0       (back to real depths)
# Sets DepthPreview in MPC_TD_World for the editor world only: nothing is saved, and Play and the game always use
# the real depths (0 m at the street, full wear at the 650 m floor). Depth wear layers: grime from the start, wet
# seeps from about 40 m, biofilm from about 80 m, mineral crust from about 200 m (blender/td_depth_wear.py).
import sys
import unreal

TAG = "[TD preview]"
depth = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
mpc = unreal.load_asset("/Game/TheDrop/Materials/MPC_TD_World")
unreal.MaterialLibrary.set_scalar_parameter_value(world, mpc, "DepthPreview", depth)
now = unreal.MaterialLibrary.get_scalar_parameter_value(world, mpc, "DepthPreview")
unreal.log("%s the editor viewport now shows the wear %.0f m deeper than things really are (DepthPreview %.0f)" % (TAG, depth, now))
