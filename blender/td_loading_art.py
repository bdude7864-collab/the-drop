"""THE DROP - loading screen key art (16:9 stills) from the Halloran Court set in TD_Kit_HalloranCourt_v004.blend.

Golden-hour daylight from a physical sky (sun disc on, no sun lamps, so sky and shadows always agree), AgX, exposure
metered from a small test render. Two shots:
  street  the leaning building from the street (Halloran Court, the surface)
  drone   the building hanging over the sinkhole rim (used for the deeper levels)

Final renders run in a separate background Blender so the open file is never touched:
  blender -b TD_Kit_HalloranCourt_v004.blend -P td_loading_art.py -- --shot drone --samples 256 --out <png>
A quick look inside the open file (everything restored afterwards):
  import td_loading_art; td_loading_art.preview("drone", r"C:/.../preview.png")
"""
import argparse
import math
import os
import sys

import bpy
import mathutils

SHOTS = {
    # camera, sun lamp whose direction sets the sun azimuth, sun elevation (deg), extra sun azimuth turn (deg)
    "street": ("CAM_Hang_Street", "LGT_Sun", 9.0, 0.0),
    "drone": ("CAM_Hang_Drone", "LGT_Hang_Sun", 11.0, 0.0),
}
HIDE = ("ASM_HalloranCourt", "KIT_HC_Sheet", "REF_HC", "LOOKDEV_TD_WearCalibration")
HIDE_PREFIX = ("CH_", "WGTS_")
TARGET_MEAN = 0.30   # mean display-referred luminance the exposure meter aims for (a bright but not hot frame)


def _sun_from_lamp(lamp):
    """Azimuth of the sun (deg, 0 = +Y, increasing towards -X) as seen from the scene, from a sun lamp's aim."""
    d = lamp.matrix_world.to_3x3() @ mathutils.Vector((0.0, 0.0, -1.0))  # light travel direction
    p = -d                                                                              # towards the sun
    return math.degrees(math.atan2(-p.x, p.y))


def _sky_world(elev_deg, rot_deg):
    world = bpy.data.worlds.new("WLD_TD_Loading")
    nt = world.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    types = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING"):
        if t in types:
            sky.sky_type = t
            break
    for attr, val in (("sun_disc", True), ("sun_elevation", math.radians(elev_deg)), ("sun_rotation", math.radians(rot_deg)),
                      ("altitude", 30.0), ("air_density", 1.0), ("dust_density", 2.5), ("aerosol_density", 2.5),
                      ("ozone_density", 1.0), ("sun_intensity", 1.0), ("sun_size", math.radians(0.545))):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except (TypeError, ValueError):
                pass
    # Below the horizon the sky model is black. Distant ground instead: the sky's own near-horizon colour (so it is in
    # the same physical units) times an earthy albedo, hazing into the horizon and falling to darkness straight down
    # (looking into the hole).
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    absz = nt.nodes.new("ShaderNodeMath")
    absz.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], absz.inputs[0])
    lift = nt.nodes.new("ShaderNodeMath")
    lift.operation = "MULTIPLY_ADD"
    lift.inputs[1].default_value = 0.05
    lift.inputs[2].default_value = 0.005
    nt.links.new(absz.outputs[0], lift.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(lift.outputs[0], comb.inputs["Z"])
    sky_low = nt.nodes.new("ShaderNodeTexSky")
    for attr in ("sky_type", "sun_disc", "sun_elevation", "sun_rotation", "altitude", "air_density", "dust_density",
                 "aerosol_density", "ozone_density", "sun_intensity", "sun_size"):
        if hasattr(sky, attr):
            try:
                setattr(sky_low, attr, getattr(sky, attr))
            except (TypeError, ValueError):
                pass
    if hasattr(sky_low, "sun_disc"):
        sky_low.sun_disc = False
    nt.links.new(comb.outputs[0], sky_low.inputs["Vector"])
    albedo = nt.nodes.new("ShaderNodeMix")
    albedo.data_type = "RGBA"
    albedo.blend_type = "MULTIPLY"
    albedo.inputs["Factor"].default_value = 1.0
    albedo.inputs[7].default_value = (0.32, 0.27, 0.21, 1.0)   # B: earth and scrub seen from far off
    nt.links.new(sky_low.outputs[0], albedo.inputs[6])
    down = nt.nodes.new("ShaderNodeMapRange")                   # 1 at the horizon -> 0.02 looking straight down
    down.clamp = True
    down.inputs["From Min"].default_value = 0.0
    down.inputs["From Max"].default_value = -0.35
    down.inputs["To Min"].default_value = 1.0
    down.inputs["To Max"].default_value = 0.02
    nt.links.new(sep.outputs["Z"], down.inputs["Value"])
    ground = nt.nodes.new("ShaderNodeVectorMath")
    ground.operation = "SCALE"
    nt.links.new(albedo.outputs[2], ground.inputs[0])
    nt.links.new(down.outputs[0], ground.inputs["Scale"])
    below = nt.nodes.new("ShaderNodeMapRange")                  # 0 above the horizon -> 1 just below it
    below.clamp = True
    below.inputs["From Min"].default_value = 0.0
    below.inputs["From Max"].default_value = -0.015
    nt.links.new(sep.outputs["Z"], below.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(below.outputs[0], mix.inputs["Factor"])
    nt.links.new(sky.outputs[0], mix.inputs[6])
    nt.links.new(ground.outputs[0], mix.inputs[7])
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    return world, sky.sky_type


def prep(shot):
    """Sets the scene up for a shot. Returns what to restore (only needed inside the open file)."""
    sc = bpy.context.scene
    cam_name, lamp_name, elev, turn = SHOTS[shot]
    keep = {"camera": sc.camera, "world": sc.world, "exposure": sc.view_settings.exposure,
            "view": sc.view_settings.view_transform, "look": sc.view_settings.look,
            "samples": sc.cycles.samples, "pct": sc.render.resolution_percentage, "fp": sc.render.filepath,
            "lights": {o.name: o.hide_render for o in sc.objects if o.type == "LIGHT"},
            "colls": {c.name: c.hide_render for c in bpy.data.collections}}
    for c in bpy.data.collections:
        if c.name in HIDE or c.name.startswith(HIDE_PREFIX):
            c.hide_render = True
    lamp = bpy.data.objects.get(lamp_name)
    azimuth = (_sun_from_lamp(lamp) if lamp is not None else 135.0) + turn
    for o in sc.objects:
        if o.type == "LIGHT" and o.data.type == "SUN":
            o.hide_render = True   # the sky's own sun lights the scene
    world, sky_type = _sky_world(elev, azimuth)
    sc.world = world
    sc.camera = bpy.data.objects[cam_name]
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.cycles.use_denoising = True
    keep["sky"] = (sky_type, round(azimuth, 1), elev)
    return keep


def restore(keep):
    sc = bpy.context.scene
    tmp_world = sc.world
    sc.camera, sc.world = keep["camera"], keep["world"]
    sc.view_settings.view_transform = keep["view"]
    sc.view_settings.look = keep["look"]
    sc.view_settings.exposure = keep["exposure"]
    sc.cycles.samples, sc.render.resolution_percentage, sc.render.filepath = keep["samples"], keep["pct"], keep["fp"]
    for n, v in keep["lights"].items():
        if n in bpy.data.objects:
            bpy.data.objects[n].hide_render = v
    for n, v in keep["colls"].items():
        if n in bpy.data.collections:
            bpy.data.collections[n].hide_render = v
    if tmp_world is not None and tmp_world.name.startswith("WLD_TD_Loading"):
        bpy.data.worlds.remove(tmp_world)


def _render(path, pct, samples):
    sc = bpy.context.scene
    sc.render.resolution_percentage = pct
    sc.cycles.samples = samples
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def _mean_luma(path):
    img = bpy.data.images.load(path, check_existing=False)
    try:
        n = img.size[0] * img.size[1]
        px = [0.0] * (n * img.channels)
        img.pixels.foreach_get(px)
        c = img.channels
        total = 0.0
        for i in range(0, len(px), c):
            total += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]
        return total / n
    finally:
        bpy.data.images.remove(img)


def meter(tmp_png, passes=3):
    """Sets film exposure so a small test render averages TARGET_MEAN (display-referred). Returns the exposure."""
    sc = bpy.context.scene
    sc.view_settings.exposure = 0.0
    for _ in range(passes):
        _render(tmp_png, 15, 16)
        m = max(_mean_luma(tmp_png), 1e-4)
        # display values are roughly gamma 2.2 of scene values: one stop moves the display mean by 2^(1/2.2)
        sc.view_settings.exposure += 2.2 * math.log2(TARGET_MEAN / m)
        sc.view_settings.exposure = max(-12.0, min(12.0, sc.view_settings.exposure))
        if abs(math.log2(TARGET_MEAN / m)) < 0.05:
            break
    return sc.view_settings.exposure


def preview(shot, out_png, pct=25, samples=32):
    """A quick look inside the open file; everything is put back afterwards."""
    keep = prep(shot)
    try:
        exposure = meter(out_png + ".meter.png")
        _render(out_png, pct, samples)
        return {"shot": shot, "sky": keep["sky"], "exposure": round(exposure, 2), "png": out_png}
    finally:
        for p in (out_png + ".meter.png",):
            if os.path.exists(p):
                os.remove(p)
        restore(keep)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="drone", choices=sorted(SHOTS))
    ap.add_argument("--samples", type=int, default=256)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exposure", type=float, default=None)
    a = ap.parse_args(argv)
    keep = prep(a.shot)
    if a.exposure is None:
        exposure = meter(a.out + ".meter.png")
        os.remove(a.out + ".meter.png")
    else:
        bpy.context.scene.view_settings.exposure = exposure = a.exposure
    _render(a.out, 100, a.samples)
    print("[TD loading art] %s sky %s exposure %.2f -> %s" % (a.shot, keep["sky"], exposure, a.out))


if __name__ == "__main__" and bpy.app.background:
    main()
