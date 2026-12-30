"""THE DROP - the sky's clouds on one dome: fair-weather cloud over the clear sky, and the low, uneven rain cloud that closes it off. Driven by
the weather collection's Cloud, Gloom, Rain and Night.

    q.blender("blender/td_rain_textures.py", who="rain")                       first: export/weather/T_TD_Clouds.png
    python3 tools/synth/td_fair_clouds.py export/weather                       and T_TD_FairClouds.png, T_TD_Cirrus.png (needs clang++)
    q.ue("unreal/Python/td_ue_sky_overcast.py", tag="[TD sky]", who="rain")

Makes /Game/TheDrop/Weather/M_TD_OvercastSky and one sphere, "Sky_Overcast", 30 km across the level (folder Weather).

The material is an "Is Sky" one, so the real-time sky light capture sees the dome and the light in the street turns soft and
grey with it. The engine stops drawing its own sky as soon as such a dome is in view, so at Gloom 0 the dome draws exactly
that sky (the Sky Atmosphere's luminance and the sun's disc) and does nothing else; at Gloom 1 the cloud has closed it off.

By day the cloud has the brightness of a real overcast sky, three times brighter overhead than at the horizon (the CIE
overcast sky), with dark round bellies in the main deck at 1200 m and torn scud below it at 480 m, both drifting with the
wind. Rain makes it flatter and darker. At Night 1 it is a low black lid that catches the city's lamps from below: a faint
dirty orange, brightest low over the horizon and towards the river side, where the towers are; more than a thousand times
darker overhead than by day.

Fair weather. Cloud says how much of it: 0 a clear sky, 0.5 (the default) cirrus streaks high up and a broken bank of heaped cloud low over
the roofs, from 0.55 on the rain deck closes in over them until at 1 it is overcast (Gloom does that too, and more: it also stands for the
light, which TD_Weather dims). The heaps are a picture of the whole horizon that was marched once through a cloud field; its three colour
channels hold how the cloud looks with the sun in three bearings, so it is lit from where the level's sun really stands, in that sun's colour.
It turns past at a degree a minute; the cirrus drifts over at 20 m/s. No clouds stand before the sun itself, whose light would not dim.
At Night 1 there are none.

DAY is the luminance overhead by day in the level's units (the sun there is 10 lux). The lights that go with it are in
TD_Weather (TDGameInstance.cpp).
"""
import os
import sys

import unreal

os.environ["TD_RAIN_NO_RUN"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import td_ue_rain as tr  # noqa: E402

TAG = "[TD sky]"
LABEL = "Sky_Overcast"
RADIUS_CM = 3000000.0
DAY = 2.2                              # overhead, by day
NIGHT = (0.0016, 0.022)                # by night: overhead, and the glow low over the horizon. The camera's darkest exposure
                                       # (0.5 EV100) makes that a sky you can just tell the roofs from

SKY_HLSL = r"""
float fair = saturate(Cloud) * (1.0 - saturate(Night));
float g = max(saturate(Gloom), smoothstep(0.55, 1.0, fair));
float3 V = -CamVec;
float s = max(V.z, 0.0);
// where the view ray meets a cloud base h metres up; the earth curves away under it, so the horizon is far off, not at infinity
const float R = 6371000.0;
float ta = 2400.0 / (s + sqrt(s * s + 2400.0 / R));
float tb = 960.0 / (s + sqrt(s * s + 960.0 / R));
float2 along = float2(0.98, 0.19);     // the wind the rain is slanted by
float2 a = float2(dot(V.xy, along), dot(V.xy, float2(-along.y, along.x))) * ta;
float2 b = float2(dot(V.xy, along), dot(V.xy, float2(-along.y, along.x))) * tb;
float2 ax = ddx(a), ay = ddy(a), bx = ddx(b), by = ddy(b);
float tc = 16400.0 / (s + sqrt(s * s + 16400.0 / R));                                        // the ice at 8200 m
float2 ci = float2(dot(V.xy, float2(0.829, 0.559)), dot(V.xy, float2(-0.559, 0.829))) * tc;
float2 cx = ddx(ci), cy = ddy(ci);
[branch] if (fair > 0.003 && g < 0.999 && V.z > -0.002)
{
    float mu = dot(V, SunDir);
    // cirrus: thin, so it glows where the sun shines through it
    ci.x -= 20.0 * T;
    float ice = Texture2DSampleGrad(Ice, IceSampler, ci / float2(52000.0, 39000.0) + float2(0.13, 0.40), cx / float2(52000.0, 39000.0), cy / float2(52000.0, 39000.0)).r;
    float where = Texture2DSampleGrad(Ice, IceSampler, ci / float2(171000.0, 143000.0) + float2(0.62, 0.10), cx / 160000.0, cy / 160000.0).r;
    ice = saturate(ice * (0.25 + 1.6 * where)) * exp(-tc / 90000.0) * 0.66 * smoothstep(0.0, 0.30, fair);
    float hg = 0.36 / pow(max(1.64 - 1.6 * mu, 0.02), 1.5);
    float3 iceL = SunE * 0.085 * (1.0 + 0.36 * min(hg, 10.0)) + Amb * 0.9;
    Sky = lerp(Sky, iceL, ice);
    // the heaps: a picture of the horizon, from 0 to 80 degrees up, finer near the ground
    float el = degrees(asin(saturate(V.z))) - 0.115, turn = T * 0.00029;
    float cel = max(sqrt(saturate(1.0 - V.z * V.z)), 0.17);
    float2 uv = float2((atan2(V.y, V.x) + turn) / 6.2831853, 1.0 - pow(saturate(el / 79.6), 1.0 / 1.9));
    float lod = log2(2.0 * 652.0 / (View.ViewToClip[0][0] * View.ViewSizeAndInvSize.x * cel)) + View.MaterialTextureMipBias;
    float4 h = Texture2DSampleLevel(Heaps, HeapsSampler, uv, max(lod, 0.0));
    float3 w = atan2(SunDir.y, SunDir.x) + turn - float3(0.0, 2.0943951, 4.1887902);
    w = max((1.0 + 2.0 * cos(w)) / 3.0, 0.0);
    float sunlit = dot(h.rgb * h.rgb, w) / max(w.x + w.y + w.z, 0.01);
    float k = saturate(fair / 0.45);
    float A = saturate((h.a + k - 1.0) / max(k, 0.05)) * saturate(el * 2.0 + 0.5);
    A *= 1.0 - smoothstep(66.0, 78.0, el);                 // the picture ends at 80 degrees: whoever stands in the hole and looks straight up saw its last row drawn into a wheel
    float away = 1150.0 / max(s, 0.012);
    A *= exp(-away / 46000.0) * (1.0 - smoothstep(0.945, 0.9945, mu));                           // the air before it; none in front of the sun
    float hg2 = 0.4375 / pow(max(1.5625 - 1.5 * mu, 0.02), 1.5);
    float3 heap = SunE * sunlit * 0.265 * (0.70 + 0.11 * min(hg2, 6.0)) + Amb * (0.72 + 0.50 * sunlit) + SunE * 0.012;
    Sky = lerp(Sky, heap, A);
}
[branch] if (g < 0.0005)
    return Sky;
float2 wa = float2(-9.0 * T, 0.0);
float2 wb = float2(-15.0 * T, 0.0);
#define TD_S(p, w, tile, off, dx, dy) Texture2DSampleGrad(Clouds, CloudsSampler, ((p) + (w)) / (tile) + (off), (dx) / (tile), (dy) / (tile))
float big  = TD_S(a, wa, 9000.0, float2(0.13, 0.41), ax, ay).r;
float big2 = TD_S(a, wa * 1.1, 3700.0, float2(0.70, 0.20), ax, ay).r;
float mid  = TD_S(a, wa * 1.2, 2600.0, float2(0.31, 0.77), ax, ay).g;
float fine = TD_S(a, wa * 1.3, 900.0, float2(0.00, 0.50), ax, ay).b;
float d = 0.46 * big + 0.26 * big2 + 0.19 * mid + 0.09 * fine;
float thick = smoothstep(0.20, 0.80, 1.0 - d);
float s1 = TD_S(b, wb, 2100.0, float2(0.20, 0.10), bx, by).g;
float s2 = TD_S(b, wb * 1.1, 640.0, float2(0.90, 0.30), bx, by).b;
float s3 = TD_S(b, wb * 0.9, 5200.0, float2(0.50, 0.60), bx, by).r;
float scud = smoothstep(0.60 - 0.06 * Rain, 0.88, 0.55 * s1 + 0.17 * s2 + 0.28 * s3) * lerp(0.62, 0.72, Rain);
float hz = exp(-s * lerp(11.0, 6.5, Rain));          // the air under it: rain closes the horizon

// by day: the sun soaks through the whole deck, less where it is thick
float soft = lerp(1.0, 0.62, Rain);                  // a raining sky is flatter
float day = (1.0 + 2.0 * s) / 3.0 * lerp(1.0, 1.0 + 0.26 - 0.62 * thick, soft);
day = lerp(day, (0.30 + 0.27 * s) * (0.86 + 0.28 * s2), scud * soft);
day = lerp(day, 0.42, hz) * lerp(1.0, 0.86, Rain);
float dark = saturate(thick * (1.0 - scud) + scud);
float3 dayL = Day * day * (float3(0.94, 0.975, 1.02) - 0.03 * dark * float3(1.0, 0.4, -0.4));

// by night: only the city lights it, from below and from the side; the thick bellies and the low scud catch the most
float2 town = normalize(float2(-0.68, -0.73));
float side = 1.0 + 0.55 * dot(normalize(V.xy + 1e-5), town) * saturate(1.0 - s);
float glow = (0.045 + 0.955 * exp(-s * 3.5)) * side * (0.62 + 0.55 * thick + 0.35 * scud);
glow = lerp(glow, side * 0.95, hz * 0.8);
float3 nightL = NightGlow * glow * float3(1.0, 0.60, 0.33) + NightTop * (0.8 + 0.4 * thick) * float3(0.86, 0.92, 1.05);

float3 cloud = lerp(dayL, nightL, saturate(Night));
// it closes unevenly: the thick parts first
float cover = saturate(g * 1.7 - (1.0 - thick) * 0.7);
return lerp(Sky, cloud, max(cover, step(0.999, g)));
"""


def mel_input(e):
    names = [str(n) for n in unreal.MaterialEditingLibrary.get_material_expression_input_names(e)]
    return names[0] if names else ""


def material(tex, heaps, ice):
    m = tr.new_material("M_TD_OvercastSky", blend_mode=unreal.BlendMode.BLEND_OPAQUE,
                        shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True)
    air = tr.ex(m, "SkyAtmosphereViewLuminance", -1100, -300)
    disc = tr.ex(m, "SkyAtmosphereLightDiskLuminance", -1100, -200)
    aloft = tr.ex(m, "Constant3Vector", -1100, 640, constant=unreal.LinearColor(0.0, 0.0, 150000.0, 1.0))        # the sun as it is up there
    sun = tr.ex(m, "SkyAtmosphereLightIlluminance", -900, 640)
    tr.link(aloft, sun, mel_input(sun))
    sky = tr.ex(m, "Add", -900, -250)
    tr.link(air, sky, "A")
    tr.link(disc, sky, "B")
    c = tr.custom(m, SKY_HLSL, "TD overcast sky", {
        "CamVec": tr.ex(m, "CameraVectorWS", -900, -120), "T": tr.ex(m, "Time", -900, -40), "Sky": sky,
        "Clouds": tr.tex_object(m, tex, -900, 40), "Gloom": tr.weather(m, "Gloom", -900, 160),
        "Rain": tr.weather(m, "Rain", -900, 230), "Night": tr.weather(m, "Night", -900, 300), "Cloud": tr.weather(m, "Cloud", -900, 340),
        "Heaps": tr.tex_object(m, heaps, -1100, 760), "Ice": tr.tex_object(m, ice, -1100, 900), "SunE": sun,
        "SunDir": tr.ex(m, "SkyAtmosphereLightDirection", -900, 720), "Amb": tr.ex(m, "SkyAtmosphereDistantLightScatteredLuminance", -900, 780),
        "Day": tr.ex(m, "ScalarParameter", -900, 380, parameter_name="DayZenith", default_value=DAY),
        "NightTop": tr.ex(m, "ScalarParameter", -900, 460, parameter_name="NightZenith", default_value=NIGHT[0]),
        "NightGlow": tr.ex(m, "ScalarParameter", -900, 540, parameter_name="NightHorizonGlow", default_value=NIGHT[1]),
    }, -500, 0)
    tr.output(m, c, MP_EMISSIVE)
    return tr.finish(m)


MP_EMISSIVE = unreal.MaterialProperty.MP_EMISSIVE_COLOR


def assets():
    bc7 = unreal.TextureCompressionSettings.TC_BC7
    if "Cloud" not in tr.params(tr.eal.load_asset(tr.WEATHER_MPC)):
        raise RuntimeError("no Cloud in the weather collection: run td_ue_rain.py's step param first")
    return material(tr.import_texture("T_TD_Clouds", bc7), tr.import_texture("T_TD_FairClouds", bc7), tr.import_texture("T_TD_Cirrus", bc7))


def place(eas):
    """The dome. tr.place_mesh gives it the collision profile NoCollision: everybody stands inside this sphere, and with the engine
    mesh's own collision the player was thrown 30 km out of the world when the game started."""
    k = RADIUS_CM / 50.0
    return tr.place_mesh(eas, LABEL, tr.eal.load_asset("/Engine/BasicShapes/Sphere"), tr.eal.load_asset(tr.DST + "/M_TD_OvercastSky"),
                         scale=(k, k, k))


def renew():
    """TD_SKY=material: only the material, out of the textures that are there. No level is touched."""
    m = material(*(tr.eal.load_asset(tr.DST + "/" + n) for n in ("T_TD_Clouds", "T_TD_FairClouds", "T_TD_Cirrus")))
    unreal.log("%s the material is new: %s" % (TAG, m.get_path_name() if m is not None else "FAILED"))


def build():
    assets()
    les, eas = tr.open_level()
    a = place(eas)
    ok = les.save_current_level()
    unreal.log("%s %s: %.0f km across, %.2f overhead by day; saved %s" % (TAG, a.get_actor_label(), RADIUS_CM / 5e4, DAY, ok))


if not os.environ.get("TD_SKY_NO_RUN"):
    try:
        if os.environ.get("TD_SKY") == "material":
            renew()
        else:
            tr.run(TAG, (("dome", build),), [])
    finally:
        unreal.SystemLibrary.quit_editor()
