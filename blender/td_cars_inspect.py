# THE DROP - list what is inside the downloaded Sketchfab car files (headless, read-only):
#   blender -b --factory-startup -P td_cars_inspect.py
# Prints each file's top-level objects, their children, sizes and materials (with the images they use).
import bpy, os, json
from mathutils import Vector

SRC = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "source", "sketchfab", "_incoming")
OUT = os.path.join(SRC, "inspect.json")


def bounds(objs):
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


report = {}
for fn in sorted(os.listdir(SRC)):
    if not fn.endswith(".glb"):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, fn))
    bpy.context.view_layer.update()
    tops = [o for o in bpy.context.scene.objects if o.parent is None]
    # walk down single-child chains (Sketchfab wraps everything in a root + scale node)
    def kids(o):
        return list(o.children)
    level = tops
    for _ in range(6):
        if len(level) == 1 and kids(level[0]):
            level = kids(level[0])
        else:
            break
    groups = []
    for g in level:
        allo = [g] + list(g.children_recursive)
        lo, hi = bounds(allo)
        mats = sorted({s.material.name for o in allo if o.type == 'MESH' for s in o.material_slots if s.material})
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in allo if o.type == 'MESH')
        groups.append({"name": g.name, "type": g.type, "meshes": sum(1 for o in allo if o.type == 'MESH'), "tris": tris,
                       "size": [round(v, 2) for v in (hi - lo)], "min": [round(v, 2) for v in lo], "mats": mats[:12]})
    imgs = {}
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                to = [l.to_socket.name for l in n.outputs[0].links] + [l.to_node.type for l in n.outputs[0].links]
                imgs.setdefault(m.name, []).append([n.image.name, n.image.size[0], to])
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    report[fn] = {"top": [o.name for o in tops], "groups": groups, "materials": {k: v for k, v in list(imgs.items())[:60]},
                  "blend_modes": {m.name: getattr(m, "surface_render_method", "") for m in bpy.data.materials}}
with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1)
print("[cars] wrote", OUT)
