"""THE DROP - the conversation line table: /Game/TheDrop/Talk/DT_TD_Talk from unreal/Talk/TD_Talk_Lines.csv.

Run in the editor (Python console, or -ExecutePythonScript=...td_ue_talk.py) after building the game module, and
again whenever the CSV changes. One row is one line: who says it, the words, the line after it, or up to three things
Eli can say back and where each leads, an outcome for whoever he's talking to (Talk/TDTalkComponent), and what the
speaker's face shows meanwhile: Mood is one of Calm, Stern, Worried, Pain, Afraid, Tired, Relieved, and Strength goes from
0 to 1 (0.6 is what people let others see, more than 0.8 looks like the theatre). How a mood looks is in Cast/TDMood.
"""
import os

import unreal

TAG = "[TD talk assets]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CSV = os.path.join(ROOT, "unreal", "Talk", "TD_Talk_Lines.csv")
TABLE_DIR = "/Game/TheDrop/Talk"
TABLE = TABLE_DIR + "/DT_TD_Talk"

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
done = []

row = unreal.load_object(None, "/Script/TheDrop.TDTalkLine")
if row is None:
    unreal.log_warning("%s the TDTalkLine struct isn't loaded: build the game module first" % TAG)
elif not os.path.exists(CSV):
    unreal.log_warning("%s %s is missing" % (TAG, CSV))
else:
    table = eal.load_asset(TABLE) if eal.does_asset_exist(TABLE) else None
    if table is None:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", row)
        table = tools.create_asset("DT_TD_Talk", TABLE_DIR, unreal.DataTable, factory)
    if table is not None and unreal.DataTableFunctionLibrary.fill_data_table_from_csv_file(table, CSV):
        eal.save_loaded_asset(table)
        names = unreal.DataTableFunctionLibrary.get_data_table_row_names(table)
        done.append("DT_TD_Talk (%d lines)" % len(names))
        # a mood that is misspelled in the table is dropped without a word, so the log says what has arrived
        moods = [str(m).split("::")[-1] for m in unreal.DataTableFunctionLibrary.get_data_table_column_as_string(table, "Mood")]
        done.append("moods: " + ", ".join("%s %d" % (m, moods.count(m)) for m in sorted(set(moods))))
    else:
        unreal.log_warning("%s couldn't fill the line table from %s" % (TAG, CSV))

unreal.log("%s %s" % (TAG, ", ".join(done) or "nothing"))
unreal.SystemLibrary.quit_editor()
