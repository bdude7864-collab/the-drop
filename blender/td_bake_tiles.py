# ==========================================================================
#  THE DROP  -  bake the kit's procedural base materials into seamless,
#  engine-ready tiling texture sets (Blender 5.3, Cycles)
#
#  Why tiles: the kit's UVs are in metres (1 UV unit = 1 m), so one texture set
#  per material, sampled in Unreal at UV / tile size, fits every kit mesh.
#  Depth wear is NOT baked: it is rebuilt in Unreal from world Z, so one set
#  serves every depth (see td_depth_wear.py, "Unreal: MF_TD_DepthWear").
#
#  Per material:
#    - a flat patch facing -Y like the walls, UVs in metres, near the origin,
#      placed at a height that clears the height-driven effects (rising damp
#      below 1.2 m, roof soot above 15 m)
#    - bakes base colour and roughness into float buffers
#    - normals: Cycles' NORMAL bake comes out flat for these materials (their
#      Bump nodes get no ray differentials in a bake), so each Bump node's
#      height input is baked as emission instead and the normal map is built
#      from the summed height (strength x distance per bump) by central
#      differences, which also keeps it seamless
#    - cross-fades the edges against a copy shifted by half a tile; the shift is
#      a whole number of pattern periods so bricks and mortar stay aligned
#    - writes T_<name>_BC.png (sRGB), T_<name>_ORM.png (AO=1, roughness,
#      metallic) and T_<name>_N.png (DirectX green, Unreal's convention)
#  Nothing is saved into the .blend: every temporary object, node and image is
#  removed again, even when a bake fails.
#
#  Run: exec(open(r"<THE_DROP>\blender\td_bake_tiles.py").read()); bake_all()
# ==========================================================================
import os
import time

import bmesh
import bpy
import numpy as np

OUT_DIR = os.path.join(os.path.expanduser("~"), "Documents", "THE_DROP", "export", "textures")
SAMPLES = 16
BLEND_M = 0.5          # cross-fade width at each tile edge, metres
PATCH_Y = -30.0        # in the street in front of the kit, a few metres from the origin

# name: (tile size m, patch base z m, pixels, metallic)
#   brick: 0.2 m bricks, 0.0667 m rows, half-bond every other row -> repeats every 0.2 m x 0.1333 m;
#   4 m = 20 bricks x 30 row pairs, and the half-tile shift (2 m) is 10 x 15 periods.
#   concrete, plaster: world-space noise only, so any size tiles once the edges are cross-faded; 512 px/m
#   resolves their finest features (1-2 cm pits and grain). The patch is vertical, so these are the WALL
#   looks: concrete's "top dirt" on upward faces and its edge chips need a floor variant / curvature later.
#   frame paint, broken core: finer detail on small parts (flakes, aggregate), 2 m at 1024 px/m.
#   steel paint: its rust patches are few and large, so a 2 m tile repeated them visibly along a balcony
#   railing; 4 m at 512 px/m (2 mm per pixel is plenty on thin bars) keeps one balcony free of repeats.
#   rebar: thin bars, 1 m at 1024 px/m; its constant metallic (0.3, rusted steel) goes into ORM.B.
#   soiled foundation: broad soil stains, 4 m at 512 px/m. Object-space noise bakes in the patch's own space,
#   which has the same metre scale, so the pattern size matches the kit.
#   Glass is not baked: it is see-through, and Unreal's window glass is its own material.
TILES = {
    "M_HC_Brick": (4.0, 4.0, 4096, 0.0),
    "M_HC_Concrete": (4.0, 4.0, 2048, 0.0),
    "M_HC_Plaster": (4.0, 4.0, 2048, 0.0),
    "M_HC_FramePaint": (2.0, 4.0, 2048, 0.0),
    "M_HC_SteelPaint": (4.0, 4.0, 2048, 0.0),
    "M_HC_BrokenCore": (2.0, 4.0, 2048, 0.0),
    "M_HC_Rebar": (1.0, 4.0, 1024, 0.3),
    "M_HC_FoundationSoiled": (4.0, 4.0, 2048, 0.0),
    "M_HC_Asphalt": (4.0, 4.0, 2048, 0.0),   # built by td_asphalt.py (run make() first); ~1 cm stones at 2 mm a pixel
}


def _patch(mat, tile, z0):
    me = bpy.data.meshes.new("TMP_TD_BakePatch")
    bm = bmesh.new()
    verts = [bm.verts.new(c) for c in ((0, 0, 0), (tile, 0, 0), (tile, 0, tile), (0, 0, tile))]
    face = bm.faces.new(verts)                       # winding gives a -Y normal, like the kit walls
    uv_m = bm.loops.layers.uv.new("UVMap")          # metres, what the materials read (and their Tangent node)
    uv_b = bm.loops.layers.uv.new("TD_BakeUV")      # 0..1 over the patch: where the bake writes in the image
    for loop in face.loops:
        loop[uv_m].uv = (loop.vert.co.x, loop.vert.co.z)
        loop[uv_b].uv = (loop.vert.co.x / tile, loop.vert.co.z / tile)
    bm.to_mesh(me)
    bm.free()
    # Shading uses the render-active map, the bake writes through the active one. Without the split the
    # metre UVs wrap the 0..1 image many times over and the bake piles 1 m squares on top of each other.
    me.uv_layers["UVMap"].active_render = True
    me.uv_layers.active = me.uv_layers["TD_BakeUV"]
    ob = bpy.data.objects.new("TMP_TD_BakePatch", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (0.0, PATCH_Y, z0)
    me.materials.append(mat)
    return ob


def _bake(ob, mat, kind, res):
    """Bakes one pass into a float buffer and returns it as an (res, res, 3) array, bottom row first."""
    nt = mat.node_tree
    node = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.new("TMP_TD_" + kind, res, res, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    node.image = img
    nt.nodes.active = node
    try:
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type=kind)
        buf = np.empty(res * res * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        return buf.reshape(res, res, 4)[:, :, :3].copy()
    finally:
        nt.nodes.remove(node)
        bpy.data.images.remove(img)


def _bake_heights(ob, mat, res):
    """Bakes each Bump node's height input (as emission) and returns the summed height in metres."""
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    surf_link = out.inputs["Surface"].links[0] if out.inputs["Surface"].is_linked else None
    surf_from = surf_link.from_socket if surf_link else None
    bumps = [n for n in nt.nodes if n.type == "BUMP" and n.inputs["Height"].is_linked]
    emit = nt.nodes.new("ShaderNodeEmission")
    total = None
    try:
        for b in bumps:
            nt.links.new(b.inputs["Height"].links[0].from_socket, emit.inputs["Color"])
            nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
            h = _bake(ob, mat, "EMIT", res)[:, :, 0]
            k = b.inputs["Strength"].default_value * b.inputs["Distance"].default_value
            total = h * k if total is None else total + h * k
    finally:
        nt.nodes.remove(emit)
        if surf_from is not None:
            nt.links.new(surf_from, out.inputs["Surface"])
    return total if total is not None else np.zeros((res, res), dtype=np.float32), len(bumps)


def _normal_from_height(h, metres_per_px):
    """Tangent-space normal (OpenGL green) from a seamless height map, rows bottom-first like Blender."""
    dhdu = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) / (2.0 * metres_per_px)
    dhdv = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) / (2.0 * metres_per_px)
    n = np.stack([-dhdu, -dhdv, np.ones_like(h)], axis=2)
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def _seamless(a, shift_px, band_px):
    """Cross-fades the tile edges against a copy rolled by shift_px (a whole number of pattern periods)."""
    h, w = a.shape[:2]
    rolled = np.roll(a, (shift_px, shift_px), axis=(0, 1))
    rx = np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / band_px, 0.0, 1.0)
    ry = np.clip(np.minimum(np.arange(h), h - 1 - np.arange(h)) / band_px, 0.0, 1.0)
    k = (ry[:, None] * rx[None, :])
    k = (k * k * (3.0 - 2.0 * k))[..., None]
    return rolled + (a - rolled) * k


def _linear_to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1.0 / 2.4) - 0.055)


def _write_png(name, rgb, colorspace):
    """Writes an 8-bit PNG exactly as given (values already in the target encoding)."""
    res = rgb.shape[0]
    img = bpy.data.images.new("TMP_TD_OUT_" + name, res, res, alpha=False, float_buffer=False)
    try:
        img.colorspace_settings.name = colorspace
        rgba = np.ones((res, res, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(rgb, 0.0, 1.0)
        img.pixels.foreach_set(rgba.ravel())
        path = os.path.join(OUT_DIR, name + ".png")
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        return path
    finally:
        bpy.data.images.remove(img)


def bake_material(name):
    tile, z0, res, metallic = TILES[name]
    mat = bpy.data.materials[name]
    scene = bpy.context.scene
    keep = (scene.render.engine, scene.cycles.samples, scene.cycles.device, scene.render.bake.margin,
            scene.render.bake.normal_space, scene.render.bake.use_pass_direct, scene.render.bake.use_pass_indirect,
            scene.render.bake.use_pass_color)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.device = "GPU"
    scene.render.bake.margin = 0
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    ob = _patch(mat, tile, z0)
    t0 = time.time()
    try:
        albedo = _bake(ob, mat, "DIFFUSE", res)        # linear albedo
        rough = _bake(ob, mat, "ROUGHNESS", res)[:, :, 0]
        height, n_bumps = _bake_heights(ob, mat, res)  # metres
    finally:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        (scene.render.engine, scene.cycles.samples, scene.cycles.device, scene.render.bake.margin,
         scene.render.bake.normal_space, scene.render.bake.use_pass_direct, scene.render.bake.use_pass_indirect,
         scene.render.bake.use_pass_color) = keep

    shift = res // 2
    band = int(round(BLEND_M / tile * res))
    albedo = _seamless(albedo, shift, band)
    rough = _seamless(rough[..., None], shift, band)[:, :, 0]
    height = _seamless(height[..., None], shift, band)[:, :, 0]
    n = _normal_from_height(height, tile / res)
    n[:, :, 1] *= -1.0                                  # OpenGL -> DirectX green for Unreal
    orm = np.stack([np.ones_like(rough), rough, np.full_like(rough, metallic)], axis=2)

    os.makedirs(OUT_DIR, exist_ok=True)
    base = "T_" + name[2:] if name.startswith("M_") else "T_" + name
    paths = [_write_png(base + "_BC", _linear_to_srgb(albedo), "sRGB"),
             _write_png(base + "_ORM", orm, "Non-Color"),
             _write_png(base + "_N", n * 0.5 + 0.5, "Non-Color")]
    stats = {"seconds": round(time.time() - t0, 1), "tile_m": tile, "px": res,
             "albedo_mean": [round(float(v), 3) for v in albedo.reshape(-1, 3).mean(0)],
             "rough_mean": round(float(rough.mean()), 3),
             "bumps": n_bumps, "height_range_mm": [round(float(height.min()) * 1000, 2), round(float(height.max()) * 1000, 2)],
             "normal_xy_std": [round(float(v), 4) for v in n[:, :, :2].reshape(-1, 2).std(0)],
             "files": paths}
    print("[TD bake]", name, stats)
    return stats


def bake_all(names=None):
    return {n: bake_material(n) for n in (names or TILES)}
