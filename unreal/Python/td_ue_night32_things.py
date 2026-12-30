"""THE DROP - brings the things of mission 3.2 into the project: export/night32/SM_Night32_Rails, _Drone, _Bit, _Slurry, _Gauge, _Rim (blender/night32/td_night32_things.py) -> /Game/TheDrop/Props/Night32.
Their material is the small things' of mission 3.4 (td_ue_cathedral34_things.py makes it), in colours of its own.

  q.ue("unreal/Python/td_ue_night32_things.py", tag="[TD things32]", who="lead")
"""
import os
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "td_ue_river27_rock.py"), encoding="utf-8") as f:
    code = f.read()
K = {"__file__": os.path.join(HERE, "td_ue_river27_rock.py"), "__name__": "td_ue_river27_rock"}
exec(compile(code[:code.rindex("\ntry:\n    main()")], "td_ue_river27_rock.py", "exec"), K)      # its helpers, without its main

TAG = K["TAG"] = "[TD things32]"
SRC = os.path.join(K["ROOT"], "export", "night32")
DEST = K["DEST"] = "/Game/TheDrop/Props/Night32"
MATS = DEST + "/Materials"
MASTER = "/Game/TheDrop/Props/Cathedral34/Materials/M_Cathedral34_Small"
eal, mel, tools, props, log = (K[k] for k in ("eal", "mel", "tools", "props", "log"))
LOOKS = {"Black": ((0.012, 0.012, 0.013), dict(Rough=0.44, Dirt=0.25)), "Battery": ((0.055, 0.058, 0.064), dict(Rough=0.40, Dirt=0.20)), "Carbon": ((0.016, 0.016, 0.018), dict(Rough=0.32, Dirt=0.20)),
         "Metal": ((0.40, 0.40, 0.41), dict(Rough=0.36, Dirt=0.30, Metal=1.0)), "Red": ((0.45, 0.015, 0.010), dict(Rough=0.45, Dirt=0.2)), "Glass": ((0.004, 0.004, 0.006), dict(Rough=0.06, Dirt=0.0)),
         "Rust": ((0.105, 0.043, 0.021), dict(Rough=0.86, Dirt=0.55)), "Oak": ((0.043, 0.031, 0.021), dict(Rough=0.90, Dirt=0.60)), "Steel": ((0.30, 0.29, 0.28), dict(Rough=0.42, Dirt=0.65, Metal=0.9)),
         "Mud": ((0.150, 0.145, 0.130), dict(Rough=0.30, Dirt=0.10)), "Slurry": ((0.165, 0.165, 0.155), dict(Rough=0.16, Dirt=0.0)), "Yellow": ((0.52, 0.270, 0.018), dict(Rough=0.46, Dirt=0.60)),
         "Window": ((0.200, 0.245, 0.165), dict(Rough=0.15, Dirt=0.0, Glow=0.9)), "Ink": ((0.010, 0.014, 0.010), dict(Rough=0.30, Dirt=0.0)), "Green": ((0.03, 1.0, 0.12), dict(Rough=0.4, Dirt=0.0, Glow=5.0)),
         "Dark": ((0.022, 0.021, 0.020), dict(Rough=0.92, Dirt=0.4))}

try:
    m, looks = eal.load_asset(MASTER), {}
    for name, (rgb, kw) in LOOKS.items():
        path = MATS + "/MI_Night32T_" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Night32T_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        mel.set_material_instance_vector_parameter_value(i, "Colour", unreal.LinearColor(*rgb, 1.0))
        for k, v in kw.items():
            mel.set_material_instance_scalar_parameter_value(i, k, v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
        looks[name] = i
    for n in ("Rails", "Drone", "Bit", "Rim"):                              # the slurry has a script of its own, td_ue_night32_slurry.py
        name = "SM_Night32_" + n
        f = os.path.join(SRC, name + ".fbx")
        if not os.path.exists(f):
            continue
        K["bring"]([(name, f)])
        s = eal.load_asset(DEST + "/" + name)
        slots = [str(q.material_slot_name) for q in s.get_editor_property("static_materials")]
        for i, k in enumerate(slots):
            if k.split(".")[0] in looks:
                s.set_material(i, looks[k.split(".")[0]])
            else:
                unreal.log_warning("%s %s: nothing for the slot %s" % (TAG, name, k))
        if n in ("Rails", "Rim"):
            ns = s.get_editor_property("nanite_settings")
            props(ns, enabled=True)
            s.set_editor_property("nanite_settings", ns)
        eal.save_loaded_asset(s, False)
        b = s.get_bounding_box()
        log("%s: %s, %d triangles, from (%.1f %.1f %.1f) to (%.1f %.1f %.1f) cm" % (name, slots, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
