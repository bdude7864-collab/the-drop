"""THE DROP - the home screen's fish sound.

Run in the editor (-ExecutePythonScript=...td_ue_home.py):
  export/audio/S_TD_Fish.wav -> /Game/TheDrop/Audio/UI/S_TD_Fish   (UTDGameInstance.HomeFishSound plays it)

The WAV in the repo is a synthesized stand-in (tools/synth/td_fish_sound.py). To use another sound, replace the WAV
with your own (16-bit PCM) and run this again.
"""
import os

import unreal

TAG = "[TD home sound]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WAV = os.path.join(ROOT, "export", "audio", "S_TD_Fish.wav")
DEST = "/Game/TheDrop/Audio/UI"
NAME = "S_TD_Fish"


def main():
    if not os.path.exists(WAV):
        unreal.log_warning("%s %s is missing: run tools/synth/td_fish_sound.py export/audio" % (TAG, WAV))
        return
    task = unreal.AssetImportTask()
    task.filename = WAV
    task.destination_path = DEST
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    ok = unreal.EditorAssetLibrary.does_asset_exist(DEST + "/" + NAME)
    unreal.log("%s %s/%s %s (%d bytes of WAV)" % (TAG, DEST, NAME, "imported" if ok else "FAILED", os.path.getsize(WAV)))


try:
    main()
except Exception as e:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED: %s" % (TAG, e))
finally:
    unreal.SystemLibrary.quit_editor()
