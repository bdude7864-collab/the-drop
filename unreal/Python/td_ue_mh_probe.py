"""THE DROP - writes down what Python can do with MetaHuman characters: the editor subsystem's functions, the character's properties, the settings' fields.

  q.ue("unreal/Python/td_ue_mh_probe.py", tag="[TD probe]", who="lead", timeout=400)

Writes review/mh_probe.txt. Changes nothing.
"""
import os
import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
out = []


def cls(c, inst=None, depth=0, seen=set()):
    n = c.__name__
    if n in seen or depth > 3:
        return
    seen.add(n)
    out.append("\n== " + n)
    doc = (c.__doc__ or "").strip().splitlines()
    out.extend("  " + l.rstrip() for l in doc if l.strip())
    if depth == 0 or "Subsystem" in n:
        for f in sorted(dir(c)):
            if f.startswith("_"):
                continue
            m = getattr(c, f)
            d = (getattr(m, "__doc__", "") or "").strip().splitlines()
            if callable(m) and d and f not in ("cast", "get_class", "get_name"):
                out.append("  ." + d[0][:240])


sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
cls(type(sub))
c = unreal.EditorAssetLibrary.load_asset("/MetaHumanCharacter/Optional/Presets/Victor")
cls(type(c))
for n in sorted(dir(unreal)):
    if n.startswith("MetaHuman") and any(k in n for k in ("Skin", "Eye", "Head", "Makeup", "Body", "Face", "Wardrobe", "Collection", "Instance", "Groom", "Palette", "Pipeline", "Build", "Assembly", "Teeth", "Lash", "Accent", "Freckle", "Costume", "Item")):
        o = getattr(unreal, n)
        if isinstance(o, type):
            cls(o, depth=1)
for n in ("skin_settings", "eyes_settings", "head_model_settings", "makeup_settings", "face_evaluation_settings", "wardrobe_individual_assets", "internal_collection", "preview_material_type"):
    try:
        v = c.get_editor_property(n)
        out.append("\n-- Victor.%s = %s" % (n, v.export_text() if hasattr(v, "export_text") else v))
    except Exception as e:
        out.append("\n-- Victor.%s: %r" % (n, e))
open(os.path.join(ROOT, "review", "mh_probe.txt"), "w", encoding="utf8").write("\n".join(out))
unreal.log("[TD probe] %d lines" % len(out))
