"""THE DROP - the daylight of the street: how bright the shade is, and how the eye takes it in.

  q.ue("unreal/Python/td_ue_daylight.py", tag="[TD day]", who="lead")

The level had the engine's plain sun and sky (10 lux, sky light 1) and the exposure of the head lamp's eye (meant for caves), and every wall that the
sun did not reach came out nearly black: 29 times darker than the sunlit road, where a street like this measures about 8 to 10 times. This sets
the sun and the sky light and keeps one unbound post-process volume, TD_DayEye (priority -50: above the lamp's eye at -100, below the weather's at 50).
The night missions stream this level: ATDNightLevel::PutOutDaylight takes the volume out there, together with the sun and the sky.
TD_DAY="sky=2.0,bias=0.2" tries other numbers; run it once more without to go back to these.
"""
import os

import unreal

TAG = "[TD day]"
LEVEL = "/Game/TheDrop/Maps/L_HalloranCourt"
LABEL = "TD_DayEye"
V = {"sun": 9.0,          # lux
     "sky": 2.2,          # sky light: stands in for the light that bounces about in a real street more often than Lumen follows it
     "warm": 0.45,         # how much of the sky light's blue is taken out: 0 leaves the shade as blue as film shows it, 1 makes it grey. The eye sees it in between
     "bias_depth": 0.65, "bias_slope": 0.75,    # the sun's shadow bias: 0.5 of both drew stripes on slates and kerbs that the sun only grazes
     "low": 20.0, "high": 88.0,       # the eye meters the middle of what it sees, not the brightest tenth
     "bias": 0.25, "min": -1.0, "max": 6.0,      # EV
     "shadow": 0.62, "highlight": 0.75, "detail": 1.0,   # local exposure: the shade keeps its detail next to a sunlit road
     "toe": 0.50, "slope": 0.86}                   # the film curve, a little softer in the dark end than the engine's 0.55 and 0.88
for part in filter(None, os.environ.get("TD_DAY", "").split(",")):
    k, v = part.split("=")
    V[k.strip()] = float(v)


def log(m):
    unreal.log("%s %s" % (TAG, m))


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(LEVEL)
    eye = None
    for a in eas.get_all_level_actors():
        if isinstance(a, unreal.DirectionalLight):
            c = a.get_component_by_class(unreal.DirectionalLightComponent)
            log("%s was %.2f lux" % (a.get_actor_label(), c.get_editor_property("intensity")))
            c.set_editor_property("intensity", V["sun"])
            c.set_editor_property("shadow_bias", V["bias_depth"])
            c.set_editor_property("shadow_slope_bias", V["bias_slope"])
        elif isinstance(a, unreal.SkyLight):
            c = a.get_component_by_class(unreal.SkyLightComponent)
            log("%s was %.2f" % (a.get_actor_label(), c.get_editor_property("intensity")))
            c.set_editor_property("intensity", V["sky"])
            c.set_editor_property("light_color", unreal.Color(r=255, g=int(255 - 22 * V["warm"]), b=int(255 - 78 * V["warm"]), a=255))
        elif isinstance(a, unreal.PostProcessVolume):
            log("volume %s, priority %.0f, unbound %s" % (a.get_actor_label(), a.get_editor_property("priority"), a.get_editor_property("unbound")))
            if a.get_actor_label() == LABEL:
                eye = a
    if eye is None:
        eye = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0.0, 0.0, 300.0))
        eye.set_actor_label(LABEL)
        eye.set_folder_path("Lighting")
    eye.set_editor_property("unbound", True)
    eye.set_editor_property("priority", -50.0)
    s = eye.get_editor_property("settings")
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM), ("auto_exposure_low_percent", V["low"]), ("auto_exposure_high_percent", V["high"]),
                 ("auto_exposure_bias", V["bias"]), ("auto_exposure_min_brightness", V["min"]), ("auto_exposure_max_brightness", V["max"]),
                 ("local_exposure_shadow_contrast_scale", V["shadow"]), ("local_exposure_highlight_contrast_scale", V["highlight"]),
                 ("local_exposure_detail_strength", V["detail"]), ("film_toe", V["toe"]), ("film_slope", V["slope"])):
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, v)
    eye.set_editor_property("settings", s)
    log("set %s" % V)
    log("saved %s" % les.save_current_level())


try:
    main()
finally:
    unreal.SystemLibrary.quit_editor()
