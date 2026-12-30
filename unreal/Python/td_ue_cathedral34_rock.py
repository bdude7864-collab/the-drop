"""THE DROP - brings the rock of mission 3.4 "The Cathedral" into the project: export/cathedral34 (blender/cathedral34/td_cathedral34_rock.py) -> /Game/TheDrop/Props/Cathedral34.

  q.ue("unreal/Python/td_ue_cathedral34_rock.py", tag="[TD rock34]", who="lead", env={"TD_ONLY": "Master,Window"})

TD_ONLY picks by the beginning of the name: Master (M_Cathedral34_Rock and its three instances), Window, Pillar, Wall, Room, Floor, Blocks, Rib35 and Flake35 (mission 3.5). The material is the river cave's limestone
(td_ue_river27_rock.py) with what this room has more: the ring that a lake left on the wall, brown rock under it, and gypsum, white as snow, on all that is level under it. Heights are the
mission's own: RingZ, SnowZ in centimetres of the mesh (its origin is the window's sill).
"""
import os
import re
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "td_ue_river27_rock.py"), encoding="utf-8") as f:
    code = f.read()
K = {"__file__": os.path.join(HERE, "td_ue_river27_rock.py"), "__name__": "td_ue_river27_rock"}
exec(compile(code[:code.rindex("\ntry:\n    main()")], "td_ue_river27_rock.py", "exec"), K)      # its helpers, without its main

TAG = K["TAG"] = "[TD rock34]"
SRC = K["SRC"] = os.path.join(K["ROOT"], "export", "cathedral34")
DEST = K["DEST"] = "/Game/TheDrop/Props/Cathedral34"
MATS = DEST + "/Materials"
TEX = "/Game/TheDrop/Props/River27/Textures"
PIECES = ("Window", "Pillar", "Wall", "Room", "Floor", "Blocks", "Rib35", "Flake35")
LOOK = {"Window": "Near", "Pillar": "Near", "Wall": "Far", "Room": "Far", "Floor": "Floor", "Blocks": "Blocks", "Rib35": "Rib", "Flake35": "Rib"}
eal, mel, tools, props, log, wanted, link = (K[k] for k in ("eal", "mel", "tools", "props", "log", "wanted", "link"))

# a wall of two hundred metres has marks of its own size. From across the room the small ones come round again dozens of times and the rock looked woven: rust every 1.7 m, grey every 10 m, cracks every 4 m
VAST = """
float m2n = m2, n7n = n7, strkn = strk, vast = Vast * smoothstep(2500.0, 8000.0, Dist);
[branch] if (vast > 0.01)
{
    float2x2 turn = float2x2(0.94, 0.34, -0.34, 0.94);
    float2 f2 = mul(turn, far), fx2 = mul(turn, fx), fy2 = mul(turn, fy), d2 = float2(1.0 / 2300.0, -1.0 / 17000.0);
    m1 = lerp(m1, L.Two(TMud, f2 / 17300.0 + 0.13, fx2 / 17300.0, fy2 / 17300.0, P.xy / 17300.0 + 0.13, PX.xy / 17300.0, PY.xy / 17300.0, level_), vast);
    m2 = lerp(m2, L.Two(TMud, f2 / 7100.0 + 0.41, fx2 / 7100.0, fy2 / 7100.0, P.xy / 7100.0 + 0.41, PX.xy / 7100.0, PY.xy / 7100.0, level_), vast);
    n7 = lerp(n7, L.Two(TMud, far / 5300.0 + 0.67, fx / 5300.0, fy / 5300.0, P.xy / 5300.0 + 0.67, PX.xy / 5300.0, PY.xy / 5300.0, level_), vast);
    strk = lerp(strk, lerp(L.Two(TMud, P.xz * d2, PX.xz * d2, PY.xz * d2, P.yz * d2, PX.yz * d2, PY.yz * d2, along), m2, level_), vast);
}
"""
# the same stone, once more as large as houses: its faces, its cracks and its veins
VAST2 = """
[branch] if (vast > 0.01)
{
    H.Shift = float2(0.27, 0.66);
    H.Ground(TLimC, TLimN, 6100.0, c, q, g);
    H.Shift = 0;
    lum = lerp(lum, pow(clamp(dot(c.rgb, float3(0.30, 0.55, 0.15)) / LimeMean, 0.4, 1.7), 1.5), vast);
    h = lerp(h, saturate(0.5 + 0.8 * (c.a - 0.5)), vast);
    G = lerp(G, g * 0.9, 0.85 * vast);
    g *= 1.0 - vast;
}
"""

MORE = """
float m2v = m2, n7v = n7, strkv = strk;
m2 = m2n; n7 = n7n; strk = strkn;
// the lake stood here once, as high as the ring: under it the rock is brown and dull, on the line itself a crust of white, over it nothing has ever been wet
float zl = PL.z, waver = 60.0 * (n7 - 0.62) + 45.0 * (m2 - 0.62) + 25.0 * (strk - 0.62);
float under = smoothstep(RingZ + 40.0, RingZ - 40.0, zl + waver);
float lum2 = dot(col, float3(0.30, 0.55, 0.15));
col = lerp(col, lerp(col, lum2 * float3(1.35, 0.98, 0.66), 0.7) * 0.62, under * Under);
// a bath's ring: sharp above, and below it what ran down and dried while the water sank. Across the room it must not be a line of chalk: it is thick here and gone there
float rd = zl - RingZ + 0.6 * waver;
float crust = smoothstep(78.0, 52.0, abs(rd)) * saturate(0.55 + 1.3 * (m2 - 0.45) + 0.6 * h - vast * saturate(3.2 * (0.66 - m2v)));
float ran = smoothstep(52.0, -30.0, rd) * exp(min(0.0, rd) / lerp(110.0, 520.0, saturate(2.6 * (strkv - 0.50)))) * saturate(0.10 + 2.4 * (strkv - 0.50));
float ring = max(crust, 0.60 * ran);
col = lerp(col, float3(0.60, 0.565, 0.485) * (0.80 + 0.30 * grit), ring * Ring);
rough = lerp(rough, 0.86, ring * Ring);
// and below it, since somebody has let the water down a little and stopped, and again: lines no thicker than a finger, one every LineStep
[branch] if (Lines > 0.0)
{
	float foot = abs(PX.z) + abs(PY.z), lt = (zl + 5.0 * (n7 - 0.62) - LineZ) / LineStep, li = round(lt), ld = (lt - li) * LineStep;
	float thick = 0.75 + 0.7 * saturate(2.0 * (m2 - 0.35)), soft = max(0.22, 0.6 * foot);
	float on = Lines * step(-0.5, li) * step(li, 5.5) * saturate(0.30 + 1.9 * (m1 - 0.30) + 0.5 * h);
	float ln = smoothstep(thick + soft, thick - soft, abs(ld)) * on * saturate(1.5 * thick / max(foot, thick));
	col = lerp(col, float3(0.62, 0.59, 0.52) * (0.78 + 0.34 * grit), ln);
	rough = lerp(rough, 0.84, ln);
	G.z += sign(ld) * smoothstep(thick + 0.55, thick + 0.05, abs(ld)) * smoothstep(thick - 0.75, thick - 0.1, abs(ld)) * 0.8 * on * saturate(0.8 / max(foot, 0.1));
}
// big forms as seen from far away: beds a little lighter and darker, stains as long as houses
float bed = TMud.SampleGrad(H.S, float2(0.13, zl / 1900.0), float2(0, PX.z / 1900.0), float2(0, PY.z / 1900.0)).a;
col *= lerp(1.0, 0.62 + 0.62 * smoothstep(0.40, 0.80, 0.6 * bed + 0.4 * m1), Beds);
// and no weave of small dents from across the room
G *= lerp(1.0, 0.30, smoothstep(3000.0, 9000.0, Dist) * (1.0 - vast));
// gypsum
// (the scallops belong to the walls: on the floor their tile made the silt thinner in spots, every two and a half metres the same ones)
float lies = smoothstep(SnowLo, SnowLo + 0.30, H.N.z + 0.16 * (h - 0.5) * (1.0 - Floor) + 0.22 * (n7 - 0.62)) * smoothstep(SnowZ + 60.0, SnowZ - 60.0, zl + 2.0 * waver);
float dust = 0.35 * smoothstep(SnowLo - 0.45, SnowLo + 0.1, H.N.z) * smoothstep(SnowZ + 60.0, SnowZ - 60.0, zl + 2.0 * waver);
float snow = saturate(max(lies, dust)) * Snow;
// The floor is a hundred metres wide and all of it was one even grey. Where it is damp the white has gone thin, water has found its ways, and under every drip stands a pool with a rim
float pool = 0, chan = 0, speck = 0, tone = lerp(n7, n7v, vast); float3 swell = 0;
[branch] if (Floor * lies > 0.01)
{
	struct TDVal
	{
		float h(int2 i) { uint n = uint(i.x) * 1597334677u ^ uint(i.y) * 3812015801u; n = (n ^ (n >> 16)) * 0x7feb352du; n ^= n >> 15; return float(n & 0xffffffu) / 16777215.0; }
		float v(float2 p) { float2 i = floor(p), f = p - i; f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0); int2 a = int2(i); return lerp(lerp(h(a), h(a + int2(1, 0)), f.x), lerp(h(a + int2(0, 1)), h(a + int2(1, 1)), f.x), f.y); }
		float up(float2 p) { return 0.30 * v(p / 5.3 + 2.0) + 0.075 * v(float2(0.8 * p.x + 0.6 * p.y, 0.8 * p.y - 0.6 * p.x) / 1.9 + 8.0) + 0.030 * v(float2(0.28 * p.x + 0.96 * p.y, 0.28 * p.y - 0.96 * p.x) / 0.83 + 4.0); }
	} V;
	float2 m = PL.xy * 0.01, w = float2(V.v(m / 8.3), V.v(m / 8.3 + 31.7)) - 0.5;
	// a noise on one grid shows the grid as rows of dots when a whole floor of it is seen from the rope: two grids, turned against each other and of different size
	float small = V.v(float2(0.6 * m.x + 0.8 * m.y, 0.6 * m.y - 0.8 * m.x) / 1.9 + 7.7) - 0.5;
	float tiny = 0.62 * V.v(float2(0.8 * m.x + 0.6 * m.y, 0.8 * m.y - 0.6 * m.x) / 0.63 + 3.3) + 0.38 * V.v(float2(0.28 * m.x + 0.96 * m.y, 0.28 * m.y - 0.96 * m.x) / 0.26 + 8.1) - 0.5;
	speck = 0.45 * small + 0.25 * tiny;
	float thin = smoothstep(0.50, 0.61, 0.54 * V.v((m + 7.0 * w) / 27.0) + 0.30 * V.v((m + 3.0 * w) / 9.7 + 5.3) + 0.16 * V.v(float2(0.96 * m.x - 0.28 * m.y, 0.96 * m.y + 0.28 * m.x) / 2.9 + 9.1) + 0.05 * tiny);
	float way = abs(V.v((m + 6.0 * w) / 33.0 + 3.1) - 0.5) * 34.0 + 0.7 * small + 0.25 * tiny;
	chan = smoothstep(1.05, 0.20, way) * smoothstep(0.20, 0.45, V.v(m / 23.0 + 13.0));
	// where the roof drips: hollows of a hand to a stride, thick in one place and none in the next, damp to their edges, with a crooked crust round some of them
	float drips = smoothstep(0.44, 0.60, V.v(m / 31.0 + 17.0)) * smoothstep(0.965, 0.990, H.N.z), crust = 0.0;
	for (int k = 0; k < 2; k++)
	{
		float c = k == 0 ? 11.0 : 4.3, s = k == 0 ? 1.0 : 0.45;
		float2 b = floor(m / c);
		int2 ci = int2(b) + 100 * k;
		float2 mid = (b + 0.5 + 0.4 * (float2(V.h(ci + 7), V.h(ci + 19)) - 0.5)) * c;
		float big = V.h(ci + 41), dd = length(m - mid + (0.9 * w + 0.55 * small + 0.20 * tiny) * s) - (k == 0 ? 0.12 + 1.1 * big * big * big : 0.06 + 0.32 * big * big), on = step(V.h(ci + 3), 0.40 + 0.35 * k) * drips;
		pool = max(pool, on * smoothstep(0.16 * s, -0.22 * s, dd));
		crust = max(crust, on * smoothstep(0.20 * s, 0.03 * s, abs(dd - 0.15 * s)));
	}
	snow *= (1.0 - 0.55 * thin) * (1.0 - 0.75 * chan) * (1.0 - 0.55 * pool);
	snow = max(snow, 0.90 * crust * smoothstep(0.40, 0.62, V.v(m / 0.8 + 5.1)) * (1.0 - pool));
	tone = 0.40 + 0.75 * V.v((m + 4.0 * w) / 15.0 + 21.0);
	float e = 0.3, u0 = V.up(m);
	swell = float3(u0 - V.up(m + float2(e, 0)), u0 - V.up(m + float2(0, e)), 0) / e * lerp(1.0, 0.35, smoothstep(2500.0, 8000.0, Dist));
}
float2 Qs = 0.5; float3 Gs = 0;
[branch] if (snow > 0.01) L.Lay(TMud, 190.0, float2(0.11, 0.53), -1.0, Qs, Gs);
// from the rope the same two metres of it would be seen a hundred times over, from the window a thousand times: on the floor a noise that never comes again takes over from the tile
float away = smoothstep(500.0, 1700.0, Dist);
Qs = lerp(Qs, 0.5 + speck, away); Gs *= 1.0 - smoothstep(1200.0, 4000.0, Dist);
// the walls take stains from the clay's tile: on the floor its lumps, a stride apart and every ten metres the same ones, were rows of dots across the whole room
float3 white = float3(0.655, 0.640, 0.600) * (0.72 + 0.22 * Qs.x + 0.20 * grit) * lerp(1.0, 0.86, smoothstep(0.55, 0.80, m2) * (1.0 - Floor)) * lerp(1.0, 0.80 + 0.30 * tone, max(away, 0.7 * Floor));
col = lerp(col, white, snow);
G = lerp(G, Gs * 0.55 + gg * close * 0.8, snow * 0.92);
rough = lerp(rough, 0.74, snow);
wet *= 1.0 - snow;
G += swell;
wet = max(wet, max(0.80 * pool, 0.55 * chan * (1.0 - snow)));
G *= 1.0 - 0.9 * smoothstep(0.55, 0.85, pool);
rough = lerp(rough, 0.12, smoothstep(0.55, 0.85, pool));
"""


def master():
    path = MATS + "/M_Cathedral34_Rock"
    with open(os.path.join(HERE, "td_ue_hole.py"), encoding="utf-8") as f:
        sides = re.search(r'SIDES_HLSL = r"""(.*?)"""', f.read(), re.S).group(1)
    m = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("M_Cathedral34_Rock", MATS, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    props(m, tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True)

    def ex(cls, x, y, **kw):
        e = mel.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        props(e, **kw)
        return e
    vs, vd, st, mp, ct = unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform, unreal.MaterialSamplerType, unreal.MaterialProperty, unreal.CustomMaterialOutputType
    ins = {}
    wp = ex("WorldPosition", -1500, -600)
    lp = ex("TransformPosition", -1300, -600, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD, transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
    link(wp, "", lp, "")
    ins["PL"] = (lp, "")
    for cls, pin, y in (("DDX", "PX", -520), ("DDY", "PY", -440)):
        d, t = ex(cls, -900, y), ex("Transform", -650, y, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
        link(wp, "", d, "")
        link(d, "", t, "")
        ins[pin] = (t, "")
    nl = ex("Transform", -650, -360, transform_source_type=vs.TRANSFORMSOURCE_WORLD, transform_type=vd.TRANSFORM_LOCAL)
    link(ex("VertexNormalWS", -900, -360), "", nl, "")
    ins["N"] = (nl, "")
    dist = ex("Distance", -650, -280)
    link(wp, "", dist, "A")
    link(ex("CameraPositionWS", -900, -280), "", dist, "B")
    ins["Dist"] = (dist, "")
    # heights: no clay and no river here, so WetZ, ClayZ and Water lie far below; the wet that runs down a wall comes from the mesh
    mine = [("Tone", 0.70), ("WetZ", -90000.0), ("ClayZ", -90000.0), ("Water", -90000.0), ("LimeMean", K["LIME_MEAN"]), ("GritMean", K["GRIT_MEAN"]), ("RingZ", -12100.0), ("Under", 1.0), ("Ring", 1.0),
            ("Beds", 0.6), ("Snow", 1.0), ("SnowLo", 0.55), ("SnowZ", -12300.0), ("Lines", 0.0), ("LineZ", -13876.0), ("LineStep", 286.0), ("Vast", 1.0), ("Floor", 0.0)]
    # what the cave's own rock has been given since then, as it stands there by default (Crest, Vein)
    theirs = re.search(r'for i, \(k, v\) in enumerate\(\(\("Tone".*', code).group(0)
    mine += [(k, float(v)) for k, v in re.findall(r'\("(\w+)", (-?[\d.]+)\)', theirs) if k not in dict(mine)]
    for i, (k, v) in enumerate(mine):
        ins[k] = (ex("ScalarParameter", -650, 100 + 40 * i, parameter_name=k, default_value=v), "")
    vc = ex("VertexColor", -650, -200)
    ins["VC"], ins["VA"] = (vc, ""), (vc, "A")
    for i in (1, 2):
        ins["UV%d" % i] = (ex("TextureCoordinate", -650, -120 + 60 * i, coordinate_index=i), "")
    hole = K["HOLE"]
    for i, (pin, at, colour) in enumerate((("TShl", TEX + "/T_River27_Shell", False), ("TMud", TEX + "/T_River27_Mud", False), ("TLimC", hole + "Limestone_BCH", True), ("TLimN", hole + "Limestone_NRA", False),
                                           ("TGriC", hole + "Grit_BCH", True), ("TGriN", hole + "Grit_NRA", False))):
        ins[pin] = (ex("TextureObject", -650, 700 + 70 * i, texture=eal.load_asset(at), sampler_type=st.SAMPLERTYPE_COLOR if colour else st.SAMPLERTYPE_LINEAR_COLOR), "")
    rock, at = K["ROCK"], "// a face that broke today"
    for here, what in ((at, MORE), ("float2 Qa, Qb, Qc; float3 Ga, Gb, Gc;", VAST), ("// from a few steps away stone is still stone", VAST2)):
        assert rock.count(here) == 1, here
        rock = rock.replace(here, what + here)
    c = ex("Custom", 0, 0, code="float3 P = PL;\n" + sides + rock, description="TD limestone of the great room", output_type=ct.CMOT_FLOAT3)
    a, b = [], []
    for n in ins:
        i = unreal.CustomInput()
        i.set_editor_property("input_name", n)
        a.append(i)
    for n, t in (("OutRough", ct.CMOT_FLOAT1), ("OutAO", ct.CMOT_FLOAT1), ("OutSpec", ct.CMOT_FLOAT1), ("OutNormal", ct.CMOT_FLOAT3)):
        o = unreal.CustomOutput()
        props(o, output_name=n, output_type=t)
        b.append(o)
    props(c, inputs=a, additional_outputs=b)
    for n, (e, pin) in ins.items():
        link(e, pin, c, n)
    out = ex("Transform", 300, 300, transform_source_type=vs.TRANSFORMSOURCE_LOCAL, transform_type=vd.TRANSFORM_WORLD)
    link(c, "OutNormal", out, "")
    for e, o, k in ((c, "", mp.MP_BASE_COLOR), (c, "OutRough", mp.MP_ROUGHNESS), (c, "OutSpec", mp.MP_SPECULAR), (c, "OutAO", mp.MP_AMBIENT_OCCLUSION), (out, "", mp.MP_NORMAL)):
        if not mel.connect_material_property(e, o, k):
            unreal.log_error("%s cannot wire %s" % (TAG, k))
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    for name, kw in (("Near", dict(Beds=0.25, Under=0.0, Ring=0.0, Snow=0.0, Grain=0.8)), ("Far", dict(Beds=0.75, Lines=1.0)), ("Floor", dict(Beds=0.0, Ring=0.0, Grain=0.5, SnowLo=0.42, SnowZ=-11000.0, Floor=1.0)),
                     # what fell from the roof fell later than the white: it lies on them, but thinly
                     ("Blocks", dict(Beds=0.0, Ring=0.0, Grain=0.8, SnowLo=0.62, SnowZ=-11000.0, Snow=0.55)),
                     ("Rib", dict(Beds=0.15, Grain=1.0, RingZ=1900.0, SnowLo=0.62, SnowZ=1700.0, Lines=1.0, LineZ=126.0))):
        path = MATS + "/MI_Cathedral34_" + name
        i = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset("MI_Cathedral34_" + name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(i, m)
        for k, v in kw.items():
            mel.set_material_instance_scalar_parameter_value(i, k, v)
        mel.update_material_instance(i)
        eal.save_loaded_asset(i, False)
    s = mel.get_statistics(m)
    log("M_Cathedral34_Rock: %d pixel instructions, %d samplers" % (s.num_pixel_shader_instructions, s.num_samplers))
    if s.num_pixel_shader_instructions < 50:
        unreal.log_error("%s FAILED: the rock does not compile, everything here would wear the engine's chequers" % TAG)


def finish(n, look, solid=None, nanite=True, blocks=True):
    s = eal.load_asset(DEST + "/" + n)
    if s is None:
        unreal.log_error(TAG + " FAILED: mesh " + n)
        return
    rock = eal.load_asset(MATS + "/MI_Cathedral34_" + look)
    for i in range(len(s.get_editor_property("static_materials"))):
        s.set_material(i, rock)
    props(s, complex_collision_mesh=solid)
    props(s.get_editor_property("body_setup"), collision_trace_flag=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = s.get_editor_property("nanite_settings")
    props(ns, enabled=nanite)
    s.set_editor_property("nanite_settings", ns)
    eal.save_loaded_asset(s, False)
    b = s.get_bounding_box()
    log("%s: %d triangles, from (%.0f %.0f %.0f) to (%.0f %.0f %.0f) cm, Nanite %s, walks on %s" % (n, s.get_num_triangles(0), b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, nanite, solid.get_name() if solid else "itself"))


def main():
    if wanted("Master"):
        master()
    names = []
    for k in PIECES:
        for n in (k + "_Walk", k):
            f = os.path.join(SRC, "SM_Cathedral34_%s.fbx" % n)
            if wanted(k) and os.path.exists(f):
                names.append(("SM_Cathedral34_" + n, f))
    K["bring"](names)
    for n, _ in names:
        plain = n.endswith("_Walk")
        walk = "%s/%s_Walk" % (DEST, n)
        finish(n, LOOK[n.split("_")[2]], None if plain or not eal.does_asset_exist(walk) else eal.load_asset(walk), not plain)


try:
    main()
    log("done")
except Exception:
    unreal.log_error(TAG + " FAILED " + traceback.format_exc())
finally:
    unreal.SystemLibrary.quit_editor()
