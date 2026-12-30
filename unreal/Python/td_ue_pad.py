"""THE DROP - pad buttons for crouch (R3) and jog (L3), and a list of every pad mapping in IMC_Default.

Run headless: UnrealEditor.exe TheDrop.uproject -ExecutePythonScript=.../td_ue_pad.py -unattended
It runs td_ue_setup_character.py (which maps the keys, and is safe to run again), then logs the pad mappings and
quits the editor.
"""
import os
import runpy

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
setup = runpy.run_path(os.path.join(HERE, "td_ue_setup_character.py"))
imc = setup["find_asset"]("IMC_Default", "InputMappingContext")
pads = []
for m in setup["mappings_of"](imc) if imc is not None else []:
    key = str(m.get_editor_property("key").get_editor_property("key_name"))
    if key.startswith("Gamepad"):
        act = m.get_editor_property("action")
        pads.append("%s=%s" % (act.get_name() if act else "?", key))
unreal.log("[TD pad] IMC_Default pad mappings: %s" % ", ".join(sorted(pads)))
unreal.SystemLibrary.quit_editor()
