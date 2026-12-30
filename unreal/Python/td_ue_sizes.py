"""THE DROP - how big models are and where their origin is: TD_SIZES = asset paths under /Game/TheDrop/, separated by commas; * at the end of a name takes all that begin so."""
import os

import unreal

eal = unreal.EditorAssetLibrary
for want in os.environ.get("TD_SIZES", "").split(","):
    path = "/Game/TheDrop/" + want.strip()
    names = [path]
    if path.endswith("*"):
        folder, head = path[:-1].rsplit("/", 1)
        names = sorted(p.split(".")[0] for p in eal.list_assets(folder, recursive=False) if p.rsplit("/", 1)[-1].startswith(head))
    for p in names:
        m = eal.load_asset(p) if eal.does_asset_exist(p) else None
        if isinstance(m, unreal.StaticMesh):
            b = m.get_bounding_box()
            unreal.log("[TD sizes] %s: x %.1f to %.1f, y %.1f to %.1f, z %.1f to %.1f" % (p.rsplit("/", 1)[-1], b.min.x, b.max.x, b.min.y, b.max.y, b.min.z, b.max.z))
        else:
            unreal.log("[TD sizes] %s: %s" % (p, "missing" if m is None else type(m).__name__))
unreal.SystemLibrary.quit_editor()
