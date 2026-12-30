"""THE DROP - turns round what looks inwards in static meshes that are in the engine already (tools/insideout.py finds it in the .fbx files).

  q.ue("unreal/Python/td_ue_insideout.py", tag="[TD inside out]", who="lead", timeout=1800, last=80, env={"TD_IN": "SM_Cordon_HardHat,SM_Crypt31_Chairs"})

TD_FIX=0 only looks. Every connected part is taken by itself: a closed one that encloses less than nothing, or a nearly closed one of less than 60 cm, is
turned over together with its normals, unless it is the lining of a shell round it; everything else, the materials, UVs, vertex colours and the collision stay as they are. One mesh a tick, so that the
memory is given back in between.
"""
import os
import traceback

import unreal

TAG = "[TD inside out]"
eal = unreal.EditorAssetLibrary
FIX = os.environ.get("TD_FIX", "1") == "1"
LOD = unreal.GeometryScriptLODType.SOURCE_MODEL
state = {"todo": [], "handle": None, "n": 0, "turned": 0, "wait": 0, "busy": False}


def log(m):
    unreal.log("%s %s" % (TAG, m))


def two_sided(m):
    try:
        return m is not None and bool(m.get_base_material().get_editor_property("two_sided"))
    except Exception:  # noqa: a missing material is drawn from its front
        return False


def one(path):
    mesh = eal.load_asset(path)
    d = unreal.DynamicMesh()
    tools = unreal.GeometryScript_AssetUtils
    tools.copy_mesh_from_static_mesh(mesh, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(lod_type=LOD, lod_index=0))
    mats = [s.get_editor_property("material_interface") for s in mesh.get_editor_property("static_materials")]
    before = d.get_triangle_count()
    got = d.split_mesh_by_components(None)
    parts = list(next((x for x in (got if isinstance(got, tuple) else (got,)) if isinstance(x, (list, unreal.Array))), []))
    # look at them all first: the lining of a bag or the inner face of a bulb looks inwards and is right to
    seen, good = [], []
    for part in parts:
        n = part.get_triangle_count()
        b = part.get_mesh_bounding_box()
        lo, hi = (b.min.x, b.min.y, b.min.z), (b.max.x, b.max.y, b.max.z)
        full, rim = 1.0, 1.0
        if n >= 8:
            mid = (b.max + b.min) * 0.5
            part.translate_mesh(mid * -1.0)
            nums = [x for x in part.get_mesh_volume_area() if isinstance(x, float)]
            part.translate_mesh(mid)
            full = nums[1] / max(nums[0] ** 1.5 / 10.635, 1e-9)
            rim = 0.0 if part.get_is_closed_mesh() else part.get_num_open_border_edges() / (1.5 * n)
        bad = full > -1.05 and (rim == 0.0 and full < -0.004 or 0.0 < rim < 0.04 and full < -0.08 and max(q - p for p, q in zip(lo, hi)) < 60.0)
        seen.append((bad, lo, hi))
        if not bad:
            good.append((lo, hi))
    out, turned, linings = unreal.DynamicMesh(), {}, 0
    for part, (bad, lo, hi) in zip(parts, seen):
        if bad:
            near = [0.4 * (q - p) + 0.6 for p, q in zip(lo, hi)]        # cm: how much bigger the shell round a lining may be
            if any(l[0] <= lo[0] + 0.05 and l[1] <= lo[1] + 0.05 and l[2] <= lo[2] + 0.05 and h[0] >= hi[0] - 0.05 and h[1] >= hi[1] - 0.05 and h[2] >= hi[2] - 0.05
                   and all(h[k] - l[k] - (hi[k] - lo[k]) <= near[k] for k in range(3)) for l, h in good):
                linings += 1
            else:
                i = part.get_triangle_material_id(0)
                i = int(i[0] if isinstance(i, tuple) else i)
                m = mats[i] if 0 <= i < len(mats) else None
                if not two_sided(m):
                    part.flip_normals()
                    name = m.get_name() if m else "no material"
                    turned[name] = turned.get(name, 0) + 1
                else:
                    turned["(drawn from both sides)"] = turned.get("(drawn from both sides)", 0)
        out.append_mesh(part, unreal.Transform())
    k = sum(turned.values())
    if k and out.get_triangle_count() != before:
        log("%s: LEFT ALONE, %d triangles have become %d" % (path.split("/")[-1], before, out.get_triangle_count()))
        return
    if k and FIX:
        o = unreal.GeometryScriptCopyMeshToAssetOptions(enable_recompute_normals=False, enable_recompute_tangents=True, replace_materials=False, emit_transaction=False)
        tools.copy_mesh_to_static_mesh(out, mesh, o, unreal.GeometryScriptMeshWriteLOD(write_hi_res_source=False, lod_index=0))
        eal.save_loaded_asset(mesh, False)
    state["turned"] += k
    log("%s: %d of %d parts %s: %s%s" % (path.split("/")[-1], k, len(parts), "turned" if FIX else "to be turned", ", ".join("%s %d" % x for x in turned.items()) or "nothing", "; %d linings left" % linings if linings else ""))


def tick(_):
    if state["busy"]:           # building a mesh shows a progress bar, and that ticks: not one mesh inside another
        return
    if state["wait"] > 0:
        state["wait"] -= 1
        return
    if not state["todo"]:
        log("done: %d meshes, %d parts" % (state["n"], state["turned"]))
        unreal.unregister_slate_post_tick_callback(state["handle"])
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()
        return
    p = state["todo"].pop(0)
    state["busy"] = True
    try:
        one(p)
    except Exception as e:  # noqa: one mesh that cannot be read is no reason to stop
        log("%s FAILED: %s" % (p, str(e).replace("\n", " ")[:300]))
        log(traceback.format_exc().replace("\n", " | ")[-400:])
    state["busy"] = False
    state["n"] += 1
    state["wait"] = 6
    unreal.SystemLibrary.collect_garbage()


want = [n.strip() for n in os.environ.get("TD_IN", "").split(",") if n.strip()]
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_path("/Game/TheDrop", recursive=True):
    if str(a.asset_class_path.asset_name) == "StaticMesh" and str(a.asset_name) in want:
        state["todo"].append(str(a.package_name))
log("%d of %d meshes found; not there: %s" % (len(state["todo"]), len(want), ", ".join(sorted(set(want) - {p.split("/")[-1] for p in state["todo"]})) or "none"))
unreal.EditorPythonScripting.set_keep_python_script_alive(True)        # or the editor closes as soon as this file has been read
state["handle"] = unreal.register_slate_post_tick_callback(tick)
