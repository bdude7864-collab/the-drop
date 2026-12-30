# THE DROP - radio v1 assets: imports the radio key sound (tools/make_radio_sounds.py, run it first) into
# /Game/TheDrop/Audio/Radio and builds the line table /Game/TheDrop/Radio/DT_TD_Radio (rows FTDRadioLine) from
# unreal/Radio/TD_Radio_Lines.csv, replacing its rows. Run again whenever the CSV changes.
# Full editor (not a commandlet), then it quits:
#   UnrealEditor.exe TheDrop.uproject -ExecutePythonScript="C:/THE_DROP/unreal/Python/td_ue_radio.py"
import os

import unreal

TAG = "[TD radio assets]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
AUDIO = os.path.join(ROOT, "export", "audio")
CSV = os.path.join(ROOT, "unreal", "Radio", "TD_Radio_Lines.csv")
SOUND_DIR = "/Game/TheDrop/Audio/Radio"
TABLE_DIR = "/Game/TheDrop/Radio"
TABLE = TABLE_DIR + "/DT_TD_Radio"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []

for name, loops in (("S_TD_Radio_Key", False), ("S_TD_Radio_Static", True)):
    wav = os.path.join(AUDIO, name + ".wav")
    if not os.path.exists(wav):
        unreal.log_warning("%s %s is missing: run tools/make_radio_sounds.py" % (TAG, wav))
        continue
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", wav)
    task.set_editor_property("destination_path", SOUND_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", False)
    tools.import_asset_tasks([task])
    if eal.does_asset_exist(SOUND_DIR + "/" + name):
        if loops:
            eal.load_asset(SOUND_DIR + "/" + name).set_editor_property("looping", True)
        eal.save_asset(SOUND_DIR + "/" + name)
        done.append(name)

row = unreal.load_object(None, "/Script/TheDrop.TDRadioLine")
if row is None:
    unreal.log_warning("%s the TDRadioLine struct isn't loaded: build the game module first" % TAG)
else:
    table = eal.load_asset(TABLE) if eal.does_asset_exist(TABLE) else None
    if table is None:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", row)
        table = tools.create_asset("DT_TD_Radio", TABLE_DIR, unreal.DataTable, factory)
    if table is not None and unreal.DataTableFunctionLibrary.fill_data_table_from_csv_file(table, CSV):
        eal.save_loaded_asset(table)
        names = unreal.DataTableFunctionLibrary.get_data_table_row_names(table)
        done.append("DT_TD_Radio (%d lines)" % len(names))
    else:
        unreal.log_warning("%s couldn't fill the line table from %s" % (TAG, CSV))

unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
