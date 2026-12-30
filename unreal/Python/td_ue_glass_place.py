# THE DROP - breakable glass in every Halloran Court window. Run in the editor (not during Play):
#   py "C:/THE_DROP/unreal/Python/td_ue_glass_place.py"
# 1. imports the placeholder glass-break sound (export/audio/S_TD_GlassBreak.wav, made by tools/make_glass_sound.py)
# 2. makes M_TD_WindowGlass (real window glass: thin translucent with its true reflections, a film of dirt that
#    thickens with depth), M_TD_WindowRoom (the room behind each window, see make_window_room) and M_TD_Invisible
# 3. opens L_HalloranCourt, hides the glass section of every double-hung window (SM_HC_Window_DH), balcony door
#    (SM_HC_Door_Sliding) and entrance door (SM_HC_Door_Entrance) and puts one TDBreakableGlass on each piece of glass
#    (a sash or a door leaf), sized and placed from that piece's own vertices; all panes of a window or door look into the same room (same RoomSeed, opening and
#    heights measured from that room's floor). Re-running replaces the panes it placed.
# 4. saves the level and the new assets
# Add " materials" to only rebuild the three materials in place (the placed panes keep them).
import os
import sys
import unreal

TAG = "[TD glass]"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
# glass to make breakable, and where the room's floor is: a window's is ROOM_FLOOR_BELOW_SILL below its lower sash,
# a door's is its threshold (the bottom of the mesh)
WINDOW_MESHES = {"SM_HC_Window_DH": "window", "SM_HC_Door_Sliding": "door", "SM_HC_Door_Entrance": "door"}
FLOOR_CM = 65000.0
GLASS_TAG = "TD_Glass"
ROOM_BRIGHTNESS = 0.2       # a room lit only by its window, next to the sunlit street: curtains about a third as bright as the wall outside, the back of the room a tenth (tuned by eye)
ROOM_FLOOR_BELOW_SILL = 90.0  # cm from a room's floor to the bottom of its window's lower sash

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
MP = unreal.MaterialProperty


def import_sound():
    path = "/Game/TheDrop/Audio/S_TD_GlassBreak"
    src = os.path.join(ROOT, "export", "audio", "S_TD_GlassBreak.wav")
    if eal.does_asset_exist(path) or not os.path.exists(src):
        return eal.load_asset(path) if eal.does_asset_exist(path) else None
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_path = "/Game/TheDrop/Audio"
    task.destination_name = "S_TD_GlassBreak"
    task.automated = True
    task.replace_existing = True
    task.save = True
    tools.import_asset_tasks([task])
    return eal.load_asset(path)


def new_material(path):
    """An empty material at path: an existing one is cleared and rebuilt in place, so whatever uses it keeps it."""
    if eal.does_asset_exist(path):
        mat = eal.load_asset(path)
        for _ in range(8):                      # delete_all_material_expressions leaves some nodes behind, with their links
            left = list(mel.get_material_expressions(mat))
            if not left:
                break
            for e in left:
                mel.delete_material_expression(mat, e)
        return mat
    folder, name = path.rsplit("/", 1)
    return tools.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())


def world_depth(mat, x, y):
    """0 at the street, 1 at the -650 m floor, from world Z (as in every kit material)."""
    wpos = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, x - 600, y)
    mask = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, x - 400, y)
    for ch, on in (("r", False), ("g", False), ("b", True), ("a", False)):
        mask.set_editor_property(ch, on)
    scale = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, x - 200, y)
    scale.set_editor_property("const_b", -1.0 / FLOOR_CM)
    depth = mel.create_material_expression(mat, unreal.MaterialExpressionSaturate, x, y)
    mel.connect_material_expressions(wpos, "", mask, "")
    mel.connect_material_expressions(mask, "", scale, "A")
    mel.connect_material_expressions(scale, "", depth, "")
    return depth


def const1(mat, v, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def const3(mat, rgb, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return e


def lerp(mat, a, b, alpha, x, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, x, y)
    mel.connect_material_expressions(a, "", e, "A")
    mel.connect_material_expressions(b, "", e, "B")
    mel.connect_material_expressions(alpha, "", e, "Alpha")
    return e


def make_invisible():
    path = "/Game/TheDrop/Materials/M_TD_Invisible"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mat = new_material(path)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mel.connect_material_property(const1(mat, 0.0, -300, 0), "", MP.MP_OPACITY_MASK)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def make_window_glass():
    """Old float glass as Unreal's thin-translucent model draws it: reflections that grow to a mirror at grazing
    angles over whatever is behind, which shows through with a faint green tint. On top, a film of city dirt: at
    the street 1.4 % and nearly black (a pale film lights up in the sun, and the frame's shadow lies on it with a saw-toothed
    edge, because translucent surfaces read the coarse shadow pages), 45 % and rougher at the bottom of the hole."""
    path = "/Game/TheDrop/Materials/HC/M_TD_WindowGlass"
    mat = new_material(path)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("two_sided", True)
    # "Surface ForwardShading" in the editor is TLM_SurfacePerPixelLighting in code; thin translucency needs it.
    for mode in ("TLM_SURFACE_PER_PIXEL_LIGHTING", "TLM_SURFACE_FORWARD_SHADING"):
        if hasattr(unreal.TranslucencyLightingMode, mode):
            mat.set_editor_property("translucency_lighting_mode", getattr(unreal.TranslucencyLightingMode, mode))
            break
    thin = True
    try:
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
    except Exception:
        thin = False
    depth = world_depth(mat, -600, 300)
    dirt = lerp(mat, const3(mat, (0.03, 0.029, 0.026), -400, -200), const3(mat, (0.05, 0.045, 0.035), -400, -100), depth, -150, -150)
    cover = lerp(mat, const1(mat, 0.014, -400, 0), const1(mat, 0.45, -400, 80), depth, -150, 20)
    rough = lerp(mat, const1(mat, 0.03, -400, 160), const1(mat, 0.45, -400, 240), depth, -150, 180)
    mel.connect_material_property(dirt, "", MP.MP_BASE_COLOR)
    mel.connect_material_property(cover, "", MP.MP_OPACITY)
    mel.connect_material_property(rough, "", MP.MP_ROUGHNESS)
    # A real pane mirrors about 8 % head-on (Specular 1.0), but what Unreal gives translucent glass to mirror is the
    # sky capture, far brighter than the street across that a real window shows: at 1.0 every window washed out
    # pale and hid its room. 0.3 (F0 0.024) reads like street photos: rooms and curtains visible, a light sheen.
    mel.connect_material_property(const1(mat, 0.3, -150, 340), "", MP.MP_SPECULAR)
    if thin:
        # A material may have only one of these output nodes, and delete_all_material_expressions does not always
        # remove it: reuse a live one if it is still there; deleted ones linger until garbage collection, so skip those.
        out = None
        for i in range(16):
            node = unreal.find_object(mat, "MaterialExpressionThinTranslucentMaterialOutput_%d" % i)
            if node is not None and unreal.SystemLibrary.is_valid(node):
                out = node
                break
        if out is None:
            out = mel.create_material_expression(mat, unreal.MaterialExpressionThinTranslucentMaterialOutput, 100, 420)
        tint = const3(mat, (0.90, 0.95, 0.92), -150, 420)   # float glass: a little green, seen through 4 mm
        if not mel.connect_material_expressions(tint, "", out, "Transmittance Color"):
            mel.connect_material_expressions(tint, "", out, "")
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


ROOM_HLSL = r"""
// THE DROP - the room behind a window (interior mapping). Metres. Room space: x across from the left wall,
// y up from the floor, z into the room from the window. Both sashes of a window share the room (UV1-3).
float sill = R1.x; float seed = R1.y;
float RW = R2.x; float off = R2.y;
float RD = R3.x; float wtop = R3.y;
float wb = WB;   // the window's bottom above the floor: 0.9 for a window, about 0.1 for a door
float RH = 2.7;
float winL = off; float winR = RW - off;
float3 p = float3(off + UV.x, sill + UV.y, 0.0);
float3 d = normalize(float3(-V.x, -V.z, max(V.y, 0.02)));
float tx = abs(d.x) > 1e-5 ? ((d.x > 0 ? RW : 0.0) - p.x) / d.x : 1e6;
float ty = abs(d.y) > 1e-5 ? ((d.y > 0 ? RH : 0.0) - p.y) / d.y : 1e6;
float tz = (RD - p.z) / d.z;
float t = min(tx, min(ty, tz));
float3 h = p + d * t;
float r1 = frac(sin(seed * 12.9898 + 1.31) * 43758.5453);
float r2 = frac(sin(seed * 78.2330 + 2.17) * 43758.5453);
float r3 = frac(sin(seed * 39.3460 + 3.71) * 43758.5453);
float r4 = frac(sin(seed * 11.1350 + 4.29) * 43758.5453);
float r5 = frac(sin(seed * 63.7260 + 5.53) * 43758.5453);
float r6 = frac(sin(seed * 27.4190 + 6.83) * 43758.5453);
float3 wall = r1 < 0.25 ? float3(0.56, 0.53, 0.47) : (r1 < 0.5 ? float3(0.42, 0.47, 0.40) : (r1 < 0.75 ? float3(0.57, 0.50, 0.35) : float3(0.44, 0.45, 0.48)));
float plank = floor(h.x / 0.11);
float3 wood = float3(0.24, 0.15, 0.08) * (0.8 + 0.4 * frac(sin(plank * 91.7 + seed) * 43758.5453));
float3 floorC = r2 < 0.6 ? wood : float3(0.28, 0.24, 0.21);
float3 ceilC = float3(0.62, 0.60, 0.57);
float3 alb = wall;
float edge = 1.0;
float light = 1.0 / (1.0 + 0.9 * h.z * h.z);   // daylight from the window is all the light there is
if (t == tz)
{
    edge = min(min(h.x, RW - h.x), min(h.y, RH - h.y));
    float doorX = 0.3 + r3 * max(RW - 1.25, 0.0);
    float fx = doorX > RW * 0.5 ? 0.25 : RW - 1.25;
    if (h.x > doorX && h.x < doorX + 0.85 && h.y < 2.05)
        alb = r4 < 0.5 ? float3(0.05, 0.045, 0.04) : float3(0.25, 0.17, 0.10);   // open onto a dark hall, or shut
    else if (r5 > 0.35 && h.x > fx && h.x < fx + 1.0 && h.y < 1.85)
        alb = float3(0.20, 0.14, 0.09);                                          // a wardrobe
}
else if (t == tx)
{
    edge = min(min(h.z, RD - h.z), min(h.y, RH - h.y));
    if (h.y > 1.3 && h.y < 1.8 && abs(h.z - RD * 0.5) < 0.32 && (d.x > 0) == (r6 > 0.5))
        alb = float3(0.30, 0.25, 0.19);                                          // a picture
}
else if (d.y < 0)
{
    alb = floorC;
    edge = min(min(h.x, RW - h.x), min(h.z, RD - h.z));
}
else
{
    alb = ceilC;
    edge = min(min(h.x, RW - h.x), min(h.z, RD - h.z));
    light *= 0.55;                                                               // only light bounced off the floor
}
if (t != ty && h.y < 0.09) alb *= 0.6;                                          // skirting board
float3 col = alb * light * (0.45 + 0.55 * saturate(edge / 0.45));
// what hangs behind the glass, 12 cm in: net curtains, heavy curtains drawn part way, or a venetian blind
float tc = 0.12 / d.z;
float2 c = p.xy + d.xy * tc;
if (t > tc)
{
    if (r4 < 0.35)
    {
        float cover = (c.x > winL - 0.1 && c.x < winR + 0.1 && c.y > wb - 0.1 && c.y < wtop + 0.1) ? 0.55 : 0.0;
        col = lerp(col, float3(0.62, 0.61, 0.57) * (0.8 + 0.2 * sin((c.x - winL) * 70.0 + seed)), cover);
    }
    else if (r4 < 0.75)
    {
        float w = winR - winL;
        float a = w * (0.08 + 0.45 * r5);
        float b = w * (0.08 + 0.45 * r6);
        float side = ((c.x > winL - 0.2 && c.x < winL + a) || (c.x > winR - b && c.x < winR + 0.2)) ? 1.0 : 0.0;
        float cover = side * ((c.y > max(wb - 0.15, 0.0) && c.y < wtop + 0.15) ? 1.0 : 0.0);
        float3 fabric = r2 < 0.3 ? float3(0.36, 0.12, 0.10) : (r2 < 0.6 ? float3(0.40, 0.35, 0.24) : float3(0.22, 0.27, 0.32));
        col = lerp(col, fabric * 0.85 * (0.65 + 0.35 * sin(c.x * 55.0 + seed * 3.0)), cover);
    }
    else
    {
        float yb = wtop - (0.15 + 0.85 * r5) * max(wtop - wb, 0.1);
        float f = frac(c.y / 0.025);
        float cover = (c.x > winL - 0.02 && c.x < winR + 0.02 && c.y > yb && c.y < wtop) ? step(f, 0.82) : 0.0;
        col = lerp(col, float3(0.58, 0.56, 0.50) * (0.7 + 0.3 * f), cover);
    }
}
return col * Brightness * lerp(1.0, 0.3, Depth);
"""


def make_window_room():
    """The room behind a window, drawn by the shader on a flat card just inside the glass (interior mapping): walls,
    floor and ceiling in perspective, lit only by the window and darker in the corners, with a door or a wardrobe,
    sometimes a picture, and net curtains, curtains or a blind. The card's UVs carry the room (TDBreakableGlass)."""
    path = "/Game/TheDrop/Materials/HC/M_TD_WindowRoom"
    mat = new_material(path)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    custom = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -300, 0)
    custom.set_editor_property("code", ROOM_HLSL)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "TD window room")
    names = ("UV", "R1", "R2", "R3", "V", "Brightness", "Depth", "WB")
    inputs = []
    for n in names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        inputs.append(ci)
    custom.set_editor_property("inputs", inputs)
    ok = True
    for i, n in enumerate(("UV", "R1", "R2", "R3")):
        tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -700, -300 + 90 * i)
        tc.set_editor_property("coordinate_index", i)
        ok = mel.connect_material_expressions(tc, "", custom, n) and ok
    cam = mel.create_material_expression(mat, unreal.MaterialExpressionCameraVectorWS, -900, 80)
    xf = mel.create_material_expression(mat, unreal.MaterialExpressionTransform, -700, 80)
    xf.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    xf.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    ok = mel.connect_material_expressions(cam, "", xf, "") and ok
    ok = mel.connect_material_expressions(xf, "", custom, "V") and ok
    bright = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 180)
    bright.set_editor_property("parameter_name", "InteriorBrightness")
    bright.set_editor_property("default_value", ROOM_BRIGHTNESS)
    ok = mel.connect_material_expressions(bright, "", custom, "Brightness") and ok
    ok = mel.connect_material_expressions(world_depth(mat, -700, 280), "", custom, "Depth") and ok
    vc = mel.create_material_expression(mat, unreal.MaterialExpressionVertexColor, -900, 400)
    wb = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -700, 400)
    wb.set_editor_property("const_b", 2.55)   # red is the window's bottom in cm / 255: back to metres
    ok = mel.connect_material_expressions(vc, "R", wb, "A") and ok
    ok = mel.connect_material_expressions(wb, "", custom, "WB") and ok
    mel.connect_material_property(custom, "", MP.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    if not ok:
        unreal.log_warning("%s M_TD_WindowRoom: some inputs did not connect" % TAG)
    return mat


def glass_pieces(mesh):
    """The mesh's glass as separate pieces (one per sash, door leaf or light), each a list of mesh-local vertices,
    plus the material slots the glass uses. Pieces are the connected parts of the glass sections, so two leaves of a
    door at the same depth come apart, as do two sashes at different depths."""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    pieces, slots = [], set()
    for s in range(mesh.get_num_sections(0)):
        slot = sms.get_lod_material_slot(mesh, 0, s)
        sm = mesh.static_materials[slot]
        names = (str(sm.material_slot_name), sm.material_interface.get_name() if sm.material_interface else "")
        if not any("Glass" in n for n in names):
            continue
        slots.add(slot)
        section = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, s)
        verts, tris = list(section[0]), list(section[1])
        parent = list(range(len(verts)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        seen = {}
        for i, v in enumerate(verts):   # split normals/UVs duplicate vertices: join those at the same spot
            k = (round(v.x, 1), round(v.y, 1), round(v.z, 1))
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
        for t in range(0, len(tris) - 2, 3):
            a = find(tris[t])
            parent[find(tris[t + 1])] = a
            parent[find(tris[t + 2])] = a
        groups = {}
        for i, v in enumerate(verts):
            groups.setdefault(find(i), []).append(v)
        pieces += [g for g in groups.values() if len(g) >= 3]
    return pieces, sorted(slots)


def panes_from(pieces):
    """One pane per piece of glass: its box in mesh space and its thinnest horizontal axis (through the glass)."""
    axes = ("x", "y", "z")
    out = []
    for g in pieces:
        lo = {a: min(getattr(v, a) for v in g) for a in axes}
        hi = {a: max(getattr(v, a) for v in g) for a in axes}
        if hi["z"] - lo["z"] < 5.0 or max(hi["x"] - lo["x"], hi["y"] - lo["y"]) < 5.0:
            continue   # a sliver, not a pane
        thin = min(("x", "y"), key=lambda a: hi[a] - lo[a])
        out.append((lo, hi, thin))
    return sorted(out, key=lambda b: (b[0]["z"], b[0]["x"], b[0]["y"]))


def main():
    sound = import_sound()
    invisible = make_invisible()
    glass_mat = make_window_glass()
    room_mat = make_window_room()
    if "materials" in sys.argv[1:]:
        unreal.log("%s rebuilt M_TD_WindowGlass and M_TD_WindowRoom" % TAG)
        return

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(LEVEL)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    removed = 0
    for a in actors:
        if a.actor_has_tag(GLASS_TAG):
            eas.destroy_actor(a)
            removed += 1

    cache = {}
    windows = panes = 0
    for a in eas.get_all_level_actors():
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            mesh = comp.static_mesh
            if mesh is None or mesh.get_name() not in WINDOW_MESHES or isinstance(comp, unreal.InstancedStaticMeshComponent):
                continue
            if mesh.get_name() not in cache:
                pieces, slots = glass_pieces(mesh)
                cache[mesh.get_name()] = (panes_from(pieces) if pieces else [], slots)
            boxes, slots = cache[mesh.get_name()]
            if not boxes:
                continue
            comp.modify()
            for slot in slots:
                comp.set_material(slot, invisible)
            xf = comp.get_world_transform()
            scale = xf.scale3d
            windows += 1
            sill_z = min(lo["z"] for lo, _, _ in boxes)
            top_z = max(hi["z"] for _, hi, _ in boxes)
            # the whole opening across: panes side by side (a sliding door's leaves) look into one room
            across = "x" if boxes[0][2] == "y" else "y"
            open_lo = min(lo[across] for lo, _, _ in boxes)
            open_hi = max(hi[across] for _, hi, _ in boxes)
            if WINDOW_MESHES[mesh.get_name()] == "door":
                floor_below = (sill_z - mesh.get_bounding_box().min.z) * abs(scale.z)
            else:
                floor_below = ROOM_FLOOR_BELOW_SILL
            for lo, hi, thin in boxes:
                wide = "x" if thin == "y" else "y"
                # pane frame in mesh space: X along the width, Y through the glass, Z up
                x_axis = unreal.Vector(1, 0, 0) if wide == "x" else unreal.Vector(0, 1, 0)
                y_axis = unreal.Vector(0, 1, 0) if thin == "y" else unreal.Vector(1, 0, 0)
                corners = [unreal.Vector(cx, cy, cz) for cx in (lo["x"], hi["x"]) for cy in (lo["y"], hi["y"]) for cz in (lo["z"], hi["z"])]
                # the corner that is lowest along all three pane axes is the pane's origin
                origin = min(corners, key=lambda c: (c.dot(x_axis), c.dot(y_axis), c.z))
                wx = xf.transform_direction(x_axis)
                wz = xf.transform_direction(unreal.Vector(0, 0, 1))
                rot = unreal.MathLibrary.make_rot_from_xz(wx, wz)
                world_origin = xf.transform_location(origin)
                g = eas.spawn_actor_from_class(unreal.TDBreakableGlass, world_origin, rot)
                g.set_actor_label("Glass_%s_%d" % (a.get_actor_label(), panes))
                g.tags = [GLASS_TAG]
                g.set_folder_path("Glass")
                g.set_editor_property("width_cm", (hi[wide] - lo[wide]) * abs(getattr(scale, wide)))
                g.set_editor_property("height_cm", (hi["z"] - lo["z"]) * abs(scale.z))
                g.set_editor_property("thickness_cm", max(0.3, min(1.0, (hi[thin] - lo[thin]) * abs(getattr(scale, thin)))))
                g.set_editor_property("glass_material", glass_mat)
                # the room behind: one per window or door, the same for all its panes
                g.set_editor_property("room_material", room_mat)
                g.set_editor_property("room_seed", windows)
                g.set_editor_property("sill_above_floor_cm", floor_below + (lo["z"] - sill_z) * abs(scale.z))
                g.set_editor_property("window_top_above_floor_cm", floor_below + (top_z - sill_z) * abs(scale.z))
                g.set_editor_property("window_bottom_above_floor_cm", max(floor_below, 1.0))
                g.set_editor_property("opening_left_cm", (lo[wide] - open_lo) * abs(getattr(scale, wide)))
                g.set_editor_property("opening_width_cm", (open_hi - open_lo) * abs(getattr(scale, wide)))
                if sound is not None:
                    g.set_editor_property("break_sound", sound)
                panes += 1   # (setting properties in the editor reruns the actor's construction, sizing the pane)
    les.save_current_level()
    first = list(cache.values())[0][0] if cache else []
    unreal.log("%s %d windows, %d panes placed (%d old ones removed); pane boxes (mesh cm): %s"
               % (TAG, windows, panes, removed,
                  [[round(lo[k], 1) for k in "xyz"] + [round(hi[k], 1) for k in "xyz"] for lo, hi, _ in first]))


if not os.environ.get("TD_GLASS_NO_RUN"):   # set by a script that only wants make_window_glass
    main()
