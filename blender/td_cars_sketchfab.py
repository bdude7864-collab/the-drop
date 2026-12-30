# ==========================================================================
#  THE DROP - real parked cars for Low Bank, from Sketchfab (Blender 5.3, headless)
#    blender -b --factory-startup -P td_cars_sketchfab.py
#  Sources (CC Attribution 4.0, credited in CREDITS.md; all generic designs, no real makes or badges):
#    "Generic passenger car pack" by Comrade1280: hatchback, compact, sedan, wagon, minivan, SUV
#    "Milano '95 - Low poly model" and "Carter '98 - Low Poly Model" by Daniel Zhabotinsky
#  The .glb files sit in source/sketchfab/ (downloaded Dec 7, sizes checked against Sketchfab, scanned by Windows
#  Defender). Each car is cut out of its file, turned nose to +X (the city's convention), centred, wheels on z = 0,
#  joined into one mesh and written as export/city/SM_City_Car<Name>.fbx, which td_ue_city.py imports with the rest.
#  Its textures go to export/city/cars/ and cars.json says which material uses which (base colour, glTF metal-rough,
#  normal) and what it is: paint (the colour is picked per parked car in Unreal), glass (dark tinted, opaque so the
#  car stays Nanite) or anything else. The clear covers over the lamps and the cabin behind the glass are dropped.
# ==========================================================================
import bpy, os, json, math, re
from mathutils import Vector, Matrix

ROOT = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP")
SRC = os.path.join(ROOT, "source", "sketchfab")
OUT = os.path.join(ROOT, "export", "city")
TEX = os.path.join(OUT, "cars")

PACK = ("generic_passenger_car_pack.glb", "Pack", "\"Generic passenger car pack\" by Comrade1280 (CC BY 4.0)")
PACK_CARS = {"hatchback": "Hatch", "compact": "Compact", "sedan": "Sedan", "wagon": "Wagon", "minivan": "Minivan", "suv": "SUV"}
SINGLES = [("milano_95.glb", "Milano", "\"Milano '95 - Low poly model\" by Daniel Zhabotinsky (CC BY 4.0)"),
           ("carter_98.glb", "Carter", "\"Carter '98 - Low Poly Model\" by Daniel Zhabotinsky (CC BY 4.0)")]
DROP_PARTS = ("headlights_glass", "interior", "seat", "steering", "dashboard")

MATS = {}      # material name -> info for cars.json
CARS = {}
SAVED = set()


def log(*a):
    print("[cars]", *a)


def find_glb(fn):
    for d in (SRC, os.path.join(SRC, "_incoming")):
        p = os.path.join(d, fn)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(fn)


def load(fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=find_glb(fn))
    bpy.context.view_layer.update()


def world_pts(objs):
    for o in objs:
        if o.type == 'MESH':
            mw = o.matrix_world
            for v in o.data.vertices:
                yield mw @ v.co


def bbox(pts):
    pts = list(pts)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def principled(m):
    if m is None or m.node_tree is None:
        return None
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)


def upstream_image(sock, depth=0):
    if sock is None or not sock.is_linked or depth > 8:
        return None
    n = sock.links[0].from_node
    if n.type == 'TEX_IMAGE':
        return n.image
    for inp in n.inputs:
        if inp.is_linked:
            img = upstream_image(inp, depth + 1)
            if img is not None:
                return img
    return None


def base_image(m):
    b = principled(m)
    return upstream_image(b.inputs["Base Color"]) if b else None


def red_lamps(objs):
    """Where the red lamps (tail lights) are, from the lamp texture under each lamp face; None if there are none."""
    acc, n, cache = Vector(), 0, {}
    for o in objs:
        if o.type != 'MESH' or o.data.uv_layers.active is None:
            continue
        uvl = o.data.uv_layers.active.data
        for p in o.data.polygons:
            if p.material_index >= len(o.material_slots):
                continue
            m = o.material_slots[p.material_index].material
            if m is None or not any(k in m.name.lower() for k in ("optic", "light", "lamp")):
                continue
            img = base_image(m)
            if img is None or img.size[0] == 0:
                continue
            if img.name not in cache:
                cache[img.name] = (img.size[0], img.size[1], img.pixels[:])
            w, h, px = cache[img.name]
            u = sum(uvl[li].uv.x for li in p.loop_indices) / p.loop_total
            v = sum(uvl[li].uv.y for li in p.loop_indices) / p.loop_total
            i = ((int((v % 1.0) * h) % h) * w + (int((u % 1.0) * w) % w)) * 4
            r, g, b = px[i], px[i + 1], px[i + 2]
            if r > 0.2 and r > 1.8 * g and r > 1.8 * b:
                acc += o.matrix_world @ p.center
                n += 1
    return acc / n if n else None


def major_axis(pts):
    xs = [(p.x, p.y) for p in pts]
    mx = sum(x for x, _ in xs) / len(xs)
    my = sum(y for _, y in xs) / len(xs)
    sxx = sum((x - mx) ** 2 for x, _ in xs)
    syy = sum((y - my) ** 2 for _, y in xs)
    sxy = sum((x - mx) * (y - my) for x, y in xs)
    a = 0.5 * math.atan2(2.0 * sxy, sxx - syy)
    return Vector((math.cos(a), math.sin(a), 0.0)), Vector((mx, my, 0.0))


def clean_name(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def save_img(img, fname):
    path = os.path.join(TEX, fname)
    if fname not in SAVED:
        img.file_format = 'PNG'
        img.save(filepath=path)
        SAVED.add(fname)
    return fname


def solid_img(fname, rgba):
    if fname not in SAVED:
        img = bpy.data.images.new(fname[:-4], 4, 4, alpha=True)
        img.pixels[:] = list(rgba) * 16
        img.filepath_raw = os.path.join(TEX, fname)
        img.file_format = 'PNG'
        img.save()
        SAVED.add(fname)
    return fname


def describe(m, tag, credit):
    """Rename the material for its car and write out what Unreal needs to rebuild it."""
    if m.name.startswith("MC_"):           # shared by several parts or cars: done already
        return
    new = "MC_%s_%s" % (tag, clean_name(m.name))
    m.name = new
    b = principled(m)
    low = new.lower()
    blended = getattr(m, "surface_render_method", "") == 'BLENDED' or getattr(m, "blend_method", "") == 'BLEND'
    kind = "glass" if ("transp" in low or (blended and "glass" in low and "light" not in low)) else "pbr"
    info = {"kind": kind, "credit": credit}
    if b is not None:
        bc = upstream_image(b.inputs["Base Color"])
        rough = upstream_image(b.inputs["Roughness"])
        metal = upstream_image(b.inputs["Metallic"])
        nrm = upstream_image(b.inputs["Normal"])
        col = b.inputs["Base Color"].default_value
        rv, mv = float(b.inputs["Roughness"].default_value), float(b.inputs["Metallic"].default_value)
        if bc is None and "body" in low and kind == "pbr":
            info["kind"] = "paint"
        srgb = [max(0.0, min(1.0, c)) ** (1.0 / 2.2) for c in col[:3]]      # the factor is linear, the PNG is sRGB
        info["base"] = save_img(bc, "T_%s_%s.png" % (tag, clean_name(bc.name))) if bc else \
            solid_img("T_%s_Solid_%02x%02x%02x.png" % (tag, int(srgb[0] * 255), int(srgb[1] * 255), int(srgb[2] * 255)), (srgb[0], srgb[1], srgb[2], 1.0))
        mr = rough or metal
        info["mr"] = save_img(mr, "T_%s_%s.png" % (tag, clean_name(mr.name))) if mr else \
            solid_img("T_%s_MR_%02d_%02d.png" % (tag, int(rv * 99), int(mv * 99)), (1.0, rv, mv, 1.0))
        info["normal"] = save_img(nrm, "T_%s_%s.png" % (tag, clean_name(nrm.name))) if nrm else solid_img("T_Flat_N.png", (0.5, 0.5, 1.0, 1.0))
        info["normal_gl"] = nrm is not None
    MATS[new] = info


def finish_car(label, parts, tag, credit, forward=None):
    parts = [o for o in parts if o.type == 'MESH' and not any(k in o.name.lower() for k in DROP_PARTS)]
    keep = []
    for o in parts:
        names = [s.material.name.lower() for s in o.material_slots if s.material]
        if names and all("interior" in n for n in names):
            continue
        keep.append(o)
    parts = keep
    pts = list(world_pts(parts))
    if forward is None:
        axis, centre = major_axis(pts)
        back = red_lamps(parts)
        if back is not None:
            forward = axis if (centre - Vector((back.x, back.y, 0.0))).dot(axis) > 0 else -axis
        else:
            forward = axis
            log(label, "no red lamps found, nose direction is a guess")
    yaw = math.atan2(forward.y, forward.x)
    R = Matrix.Rotation(-yaw, 4, 'Z')
    lo, hi = bbox(R @ p for p in pts)
    M = Matrix.Translation(Vector((-(lo.x + hi.x) / 2.0, -(lo.y + hi.y) / 2.0, -lo.z))) @ R
    for o in parts:
        mw = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        full = M @ mw
        o.data.transform(full)
        if full.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix.Identity(4)
        for s in o.material_slots:
            if s.material is not None:
                describe(s.material, tag, credit)
    name = "SM_City_Car" + label
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts, selected_editable_objects=parts):
        bpy.ops.object.join()
    car = parts[0]
    car.name = name
    car.data.name = name
    me = car.data
    xs = [v.co for v in me.vertices]
    lo, hi = bbox(xs)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    CARS[name] = {"tris": tris, "size_m": [round(v, 2) for v in (hi - lo)], "credit": credit,
                  "materials": [s.material.name for s in car.material_slots if s.material]}
    export_fbx(car)
    log(name, CARS[name])
    return car


def export_fbx(ob):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, use_mesh_modifiers=True,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_triangles=True, use_tspace=False, add_leaf_bones=False,
                             bake_anim=False, colors_type='SRGB', path_mode='AUTO')
    ob.select_set(False)


def pack_cars():
    fn, tag, credit = PACK
    load(fn)
    objs = list(bpy.context.scene.objects)
    bodies = {}
    for o in objs:
        key = o.name.lower().split(".")[0].strip()
        if key.endswith(" body"):
            bodies[key[:-5].strip()] = o
    groups = {k: [c for c in [b] + list(b.children_recursive) if c.type == 'MESH'] for k, b in bodies.items()}
    boxes = {k: bbox(world_pts(v)) for k, v in groups.items() if v}
    for w in [o for o in objs if o.type == 'MESH' and o.name.lower().startswith("wheel")]:
        c = w.matrix_world @ (sum((Vector(b) for b in w.bound_box), Vector()) / 8.0)
        best = min(boxes, key=lambda k: max(0.0, boxes[k][0].x - c.x, c.x - boxes[k][1].x) +
                   max(0.0, boxes[k][0].y - c.y, c.y - boxes[k][1].y) +
                   0.001 * ((boxes[k][0] + boxes[k][1]) / 2.0 - c).length)
        groups[best].append(w)
    log("pack bodies:", {k: len(v) for k, v in groups.items()})
    for key, label in PACK_CARS.items():
        if key in groups:
            finish_car(label, groups[key], tag, credit)
        else:
            log("pack: no", key)


def single_car(fn, label, credit):
    load(fn)
    parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    finish_car(label, parts, label, credit, forward=Vector((1.0, 0.0, 0.0)))   # both are modelled nose to +X


def main():
    os.makedirs(TEX, exist_ok=True)
    pack_cars()
    for fn, label, credit in SINGLES:
        single_car(fn, label, credit)
    with open(os.path.join(TEX, "cars.json"), "w") as fh:
        json.dump({"cars": CARS, "materials": MATS}, fh, indent=1)
    log("done:", len(CARS), "cars,", len(MATS), "materials,", len(SAVED), "textures")


main()
