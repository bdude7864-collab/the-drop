"""THE DROP - how much each mission needs: the files that a level pulls in, all the way down, in MB on disk. For deciding what fits into a small build. Changes nothing.

  tools\\td ue unreal/Python/td_ue_mapsize.py --tag "[TD mapsize]" --no-level [--env TD_MAPS=L_M1_Graybridge,L_M1_TheEdge]"""
import os
import traceback

import unreal

TAG = "[TD mapsize]"
CONTENT = os.path.normpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))
reg = unreal.AssetRegistryHelpers.get_asset_registry()
OPT = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)


def size(p):
    if not p.startswith("/Game/"):
        return 0
    f = os.path.join(CONTENT, p[6:].replace("/", os.sep))
    return sum(os.path.getsize(f + e) for e in (".uasset", ".umap", ".uexp", ".ubulk") if os.path.exists(f + e))


def needs(start):
    seen, todo = set(start), list(start)
    while todo:
        for d in reg.get_dependencies(todo.pop(), OPT) or []:
            d = str(d)
            if d.startswith("/Game/") and d not in seen:
                seen.add(d)
                todo.append(d)
    return seen


try:
    reg.wait_for_completion()
    maps = [m for m in os.environ.get("TD_MAPS", "").split(",") if m] or sorted(f[:-5] for f in os.listdir(os.path.join(CONTENT, "TheDrop", "Maps")) if f.startswith(("L_M1", "L_C_", "L_Halloran", "L_M5", "L_M3")) and f.endswith(".umap"))
    for m in maps:
        s = needs(["/Game/TheDrop/Maps/" + m])
        by = {}
        for p in s:
            k = "/".join(p.split("/")[3:5]) if "/TheDrop/" in p else p.split("/")[2]
            by[k] = by.get(k, 0) + size(p)
        top = sorted(by.items(), key=lambda x: -x[1])[:7]
        unreal.log("%s %-18s %5d files %6.0f MB: %s" % (TAG, m, len(s), sum(by.values()) / 1e6, ", ".join("%s %.0f" % (k, v / 1e6) for k, v in top)))
    folders = [l.split('"')[1] for l in open(os.path.join(CONTENT, "..", "Config", "DefaultGame.ini"), encoding="utf-8") if l.startswith("+DirectoriesToAlwaysCook") and "/Game/" in l]
    for d in folders:
        s = needs([str(a).split(".")[0] for a in unreal.EditorAssetLibrary.list_assets(d, recursive=True)])
        unreal.log("%s always %-62s %5d files %6.0f MB" % (TAG, d, len(s), sum(size(p) for p in s) / 1e6))
except Exception:  # noqa: the editor must still quit
    unreal.log_error("%s FAILED %s" % (TAG, traceback.format_exc()))
finally:
    unreal.SystemLibrary.quit_editor()