"""THE DROP - gives our MetaHumans their faces, builds, skin, eyes and hair, from td_mh_recipes.json. Used by td_ue_mh_cast.py (pictures) and td_ue_mh_build.py.

A recipe: "body" (constraints: Height in cm, the shares 0..1 for Masculine/Feminine where low is male, Muscularity, Fat), "face" (shares of Epic's presets,
they are mixed), "move" (landmark number: [x, y, z] in cm), "nose" (sideways bend of the bridge in cm), "skin_from"/"eyes_from" (a preset) with "skin", "eyes",
"lashes", "teeth", "makeup" on top, "wear" (slot: wardrobe item), "colour" (slot: parameters of the item). "trial": true keeps it out of the project.
"""
import json
import math
import os

import unreal

eal = unreal.EditorAssetLibrary
sub = unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PRESETS = "/MetaHumanCharacter/Optional/Presets"
GROOMS = "/MetaHumanCharacter/Optional/Grooms/Bindings"
HOME = "/Game/TheDrop/Characters/MetaHumans"
FACES = {}


def log(m):
    unreal.log("[TD cast] " + str(m))


def recipes():
    return json.load(open(os.path.join(HERE, "td_mh_recipes.json"), encoding="utf8"))


def value(v):
    if isinstance(v, str) and "." in v and hasattr(unreal, v.split(".")[0]):
        return getattr(getattr(unreal, v.split(".")[0]), v.split(".")[1])
    if isinstance(v, list) and len(v) in (3, 4):
        return unreal.LinearColor(*(v + [1.0])[:4])
    return v


def put(struct, d):
    for k, v in d.items():
        if isinstance(v, dict):
            inner = struct.get_editor_property(k)
            put(inner, v)
            struct.set_editor_property(k, inner)
        else:
            struct.set_editor_property(k, value(v))
    return struct


def face_of(name):
    if name not in FACES:
        c = eal.load_asset(PRESETS + "/" + name)
        if not sub.try_add_object_to_edit(character=c):
            raise RuntimeError("cannot open " + name)
        FACES[name] = list(sub.get_face_model_coefficients(character=c))
        sub.remove_object_to_edit(c)
        log("face of %s: %d numbers, %.2f to %.2f" % (name, len(FACES[name]), min(FACES[name] or [0]), max(FACES[name] or [0])))
    return FACES[name]


def body(c, want):
    by = {str(x.name): x for x in sub.get_body_constraints(character=c, scale_measurement_ranges_with_height=False)}
    for x in by.values():
        x.is_active = False
    for n, v in want.items():
        x = by[n]
        x.is_active = True
        lo, hi = x.min_measurement, x.max_measurement
        x.target_measurement = lo + (hi - lo) * max(0.0, min(1.0, v)) if n in ("Fat", "Masculine/Feminine", "Muscularity") else max(lo, min(hi, v))
    sub.set_body_constraints(character=c, body_constraints=list(by.values()))
    sub.commit_body_state(character=c)


def face(c, r, name):
    mix = r.get("face")
    if mix:
        total = float(sum(mix.values()))
        parts = [(face_of(n), w / total) for n, w in mix.items()]
        own = list(sub.get_face_model_coefficients(character=c))
        if len({len(p) for p, _ in parts} | {len(own)}) != 1:
            raise RuntimeError("%s: faces of different sizes %s, own %d" % (name, [len(p) for p, _ in parts], len(own)))
        push = float(r.get("push", 1.0))                                            # a mix is always plainer than its parts: push it away from the plain face
        k = []                                                                      # sizes of the parts stand between the numbers: what all faces share stays exactly as it is
        for i, o in enumerate(own):
            v = [p[i] for p, _ in parts]
            k.append(o if all(abs(x - o) < 1e-6 for x in v) else o + push * (sum(x * w for x, (_, w) in zip(v, parts)) - o))
        log("%s: %d of %d numbers differ from the plain face" % (name, sum(1 for a, b in zip(k, own) if a != b), len(own)))
        sub.set_face_model_coefficients(character=c, coefficients=k)
    lm = [(v.x, v.y, v.z) for v in sub.get_face_landmarks(character=c)]
    json.dump(lm, open(os.path.join(ROOT, "review", "mh_landmarks_%s.json" % name), "w"))
    d = {int(i): list(v) for i, v in r.get("move", {}).items()}
    if r.get("nose") and lm:
        tip = max((p for p in lm if abs(p[0]) < 0.6), key=lambda p: p[1])
        eyes = [p for p in lm if 2.0 < abs(p[0]) < 5.0 and p[2] > tip[2] + 1.5]
        top = sum(p[2] for p in eyes) / max(1, len(eyes))
        for i, p in enumerate(lm):
            if abs(p[0]) < 1.6 and tip[2] - 0.8 < p[2] < top + 0.6:
                t = (p[2] - tip[2]) / max(0.5, top - tip[2])
                s = r["nose"] * (math.exp(-((t - 0.55) / 0.28) ** 2) - 0.45 * math.exp(-(t / 0.25) ** 2))
                a = d.setdefault(i, [0.0, 0.0, 0.0])
                a[0] += s
    if d:
        sub.translate_face_landmarks(character=c, landmark_indices=list(d), deltas=[unreal.Vector(*v) for v in d.values()])
    sub.commit_face_state(character=c)
    log("%s: %d coefficients, %d landmarks, %d moved" % (name, len(sub.get_face_model_coefficients(character=c)), len(lm), len(d)))


def wear(c, r):
    col = sub.get_preview_collection(c) or c.get_editor_property("internal_collection")      # the preview's copy is the one that gets built
    keys = {}
    for slot, item in r.get("wear", {}).items():
        a = eal.load_asset(item if item.startswith("/") else GROOMS + "/" + item)
        k = col.try_add_item_from_wardrobe_item(slot, a) if a else None
        if k is None:
            log("nothing for %s: %s" % (slot, item))
            continue
        ok = col.default_instance.try_add_slot_selection(unreal.MetaHumanPipelineSlotSelection(slot_name=slot, selected_item=k))
        keys[slot] = k
        log("%s wears %s: %s" % (slot, item, ok))
    return keys


def colour(c, r, keys, name):
    """After the character has been put together once: the items' own parameters."""
    col = sub.get_preview_collection(c)
    for slot, k in keys.items():
        want = dict(r.get("colour", {}).get("all", {}), **r.get("colour", {}).get(slot, {}))
        ps = col.default_instance.get_instance_parameters(item_path=unreal.MetaHumanPaletteItemPath(item_key=k))
        seen = []
        for p in ps:
            n = str(p.name)
            T = unreal.MetaHumanCharacterInstanceParameterType
            try:
                if n in want:
                    if p.type == T.FLOAT:
                        p.set_float(value=float(want[n]))
                    elif p.type == T.BOOL:
                        p.set_bool(value=bool(want[n]))
                    elif p.type == T.COLOR:
                        p.set_color(value=value(want[n]))
                seen.append("%s=%s" % (n, round(p.get_float(), 3) if p.type == T.FLOAT else p.get_bool() if p.type == T.BOOL else p.type))
            except Exception as e:
                seen.append("%s:%r" % (n, e))
        log("%s %s: %s" % (name, slot, ", ".join(seen)[:900]))


def shape(name, r):
    """Makes or changes the character, returns its path. It is closed again afterwards."""
    for n in r.get("face", {}):
        face_of(n)                                                  # before ours is open
    folder = HOME + ("/Trial" if r.get("trial") else "")
    path = "%s/MHC_%s" % (folder, name)
    c = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset("MHC_" + name, folder, unreal.MetaHumanCharacter, unreal.MetaHumanCharacterFactoryNew())
    if not sub.try_add_object_to_edit(character=c):
        raise RuntimeError("cannot edit " + path)
    try:
        if r.get("body"):
            body(c, r["body"])
        face(c, r, name)
        for key, prop, commit in (("skin", "skin_settings", sub.commit_skin_settings), ("eyes", "eyes_settings", sub.commit_eyes_settings)):
            src = eal.load_asset(PRESETS + "/" + r[key + "_from"]) if r.get(key + "_from") else c
            s = put(src.get_editor_property(prop).copy(), r.get(key, {}))
            commit(c, s)
        if r.get("makeup"):                                             # "foundation", "eyes", "blush", "lips": see MetaHumanCharacterMakeup.h
            sub.commit_makeup_settings(c, put(c.get_editor_property("makeup_settings").copy(), r["makeup"]))
        if r.get("head"):
            sub.commit_head_model_settings(c, put(c.get_editor_property("head_model_settings").copy(), r["head"]))
        keys = wear(c, r)
        if keys:
            sub.on_edit_preview_collection(c)                       # back into the asset
            if r.get("colour"):
                sub.assemble_for_preview(c)
                colour(c, r, keys, name)
                sub.on_edit_preview_collection(c)
        try:
            c.set_editor_property("preview_material_type", unreal.MetaHumanCharacterSkinPreviewMaterial.EDITABLE)
        except Exception as e:
            log(repr(e))
    finally:
        sub.remove_object_to_edit(c)
    if not r.get("trial"):
        log("%s saved %s" % (path, eal.save_loaded_asset(c, False)))
    return path


def presets_table():
    """Every preset's skin and eyes, once, to choose from: review/mh_presets.json."""
    out = {}
    for p in eal.list_assets(PRESETS, recursive=False):
        n = str(p).rsplit("/", 1)[-1].split(".")[0]
        c = eal.load_asset(PRESETS + "/" + n)
        s, e = c.get_editor_property("skin_settings").get_editor_property("skin"), c.get_editor_property("eyes_settings").get_editor_property("eye_left").get_editor_property("iris")
        out[n] = {"u": round(s.u, 3), "v": round(s.v, 3), "face": s.face_texture_index, "body": s.body_texture_index, "iris": [round(x, 3) for x in (e.primary_color_u, e.primary_color_v, e.secondary_color_u, e.secondary_color_v, e.color_blend, e.global_saturation)], "pattern": str(e.pattern).split(".")[-1].split(":")[0]}
    json.dump(out, open(os.path.join(ROOT, "review", "mh_presets.json"), "w"), indent=0)
