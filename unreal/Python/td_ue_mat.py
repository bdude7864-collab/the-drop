"""THE DROP - looks at materials and textures and sets their numbers without a script of their own.
TD_MAT="/Game/TheDrop/.../MI_A|Tint=0.6 0.6 0.58|Rough=0.7;/Game/.../T_B|adjust_brightness=0.7": every asset with its parent, its parameters and what they are now;
after a "|" what is to be set (three or four numbers: a colour; a name that is no parameter: a property of the asset itself).
"""
import os
import unreal

TAG = "[TD mat]"
mel, eal = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary


def log(x):
    unreal.log_warning(TAG + " " + x)


def numbers(t):
    return [float(x) for x in t.split()]


def one(entry):
    path, *sets = [x.strip() for x in entry.split("|")]
    a = eal.load_asset(path)
    if a is None:
        log("missing " + path)
        return
    mi = isinstance(a, unreal.MaterialInstanceConstant)
    mat = isinstance(a, unreal.MaterialInterface)
    names = {}
    if mat:
        for kind, get in (("s", mel.get_scalar_parameter_names), ("v", mel.get_vector_parameter_names), ("x", mel.get_static_switch_parameter_names)):
            for n in get(a):
                names[str(n)] = kind
    for x in sets:
        k, v = x.split("=", 1)
        k, v = k.strip(), v.strip()
        if mi and names.get(k) == "s":
            mel.set_material_instance_scalar_parameter_value(a, k, float(v))
        elif mi and names.get(k) == "v":
            c = numbers(v) + [1.0]
            mel.set_material_instance_vector_parameter_value(a, k, unreal.LinearColor(*c[:4]))
        elif mi and names.get(k) == "x":
            mel.set_material_instance_static_switch_parameter_value(a, k, v.lower() in ("1", "true"))
        else:
            old = a.get_editor_property(k)
            a.set_editor_property(k, type(old)(float(v)) if not isinstance(old, bool) else v.lower() in ("1", "true"))
    if sets:
        if mi:
            mel.update_material_instance(a)
        eal.save_loaded_asset(a, False)
    out = []
    for n, kind in sorted(names.items()):
        if mi:
            if kind == "s":
                out.append("%s %.3g" % (n, mel.get_material_instance_scalar_parameter_value(a, n)))
            elif kind == "v":
                c = mel.get_material_instance_vector_parameter_value(a, n)
                out.append("%s (%.3g %.3g %.3g %.3g)" % (n, c.r, c.g, c.b, c.a))
            else:
                out.append("%s %s" % (n, mel.get_material_instance_static_switch_parameter_value(a, n)))
        else:
            if kind == "s":
                out.append("%s %.3g" % (n, mel.get_material_default_scalar_parameter_value(a, n)))
            elif kind == "v":
                c = mel.get_material_default_vector_parameter_value(a, n)
                out.append("%s (%.3g %.3g %.3g %.3g)" % (n, c.r, c.g, c.b, c.a))
            else:
                out.append("%s ?" % n)
    more = ""
    if mi:
        more = ", parent " + str(a.get_editor_property("parent").get_name())
    elif isinstance(a, unreal.Texture):
        more = ", brightness %.2f" % a.get_editor_property("adjust_brightness")
    log("%s%s: %s%s" % (path.split("/")[-1], more, ", ".join(out) or "no parameters", "; set and saved" if sets else ""))


for entry in os.environ.get("TD_MAT", "").split(";"):
    if entry.strip():
        try:
            one(entry)
        except Exception as e:
            log("failed at %s: %s" % (entry[:90], e))
log("done")
