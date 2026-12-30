"""THE DROP - the shots and cues of the cutscene "Low Bank, 2:14 a.m." round the two in the kitchen (those are in td_ue_cutscene.py, which calls
film() below). What they show is built by td_ue_collapse.py; the tags are explained there. Times are seconds after the beginning of the shot.

  1 Street   a quiet wet street, a minute before      4 Tilt    the kitchen goes over
  2 Glass    the water in a glass begins to tremble   5 Roofs   the lamps go out from the hole outwards, a block sinks
  3 Road     the road goes                            6 Black   only the sirens
"""
import math

HOLE = (7930.0, -3126.0, 0.0)
LAMP_GROUPS = 12


def looking(at, pitch, yaw, far=1000.0):
    p, y = math.radians(pitch), math.radians(yaw)
    return (at[0] + far * math.cos(p) * math.cos(y), at[1] + far * math.cos(p) * math.sin(y), at[2] + far * math.sin(p))


def film(C, kitchen_shots, kitchen_cues):
    """C is td_ue_cutscene, with its shot(), cue() and key()."""
    import unreal
    shot, cue, key, SOUND, AMB = C.shot, C.cue, C.key, C.SOUND, C.AMB

    a, b = (3420.0, 470.0, 50.0), (3352.0, 474.0, 54.0)
    street = shot("Street", 6.6, [key(0.0, a, looking(a, 4.0, 170.0), 60.0), key(6.6, b, looking(b, 3.7, 170.6), 59.0)], hand=0.10, aperture=4.0, focus=1200.0, fade_in=1.4)
    a, b, c = (6272.0, -262.0, 296.0), (6262.0, -286.0, 292.0), (6278.0, -232.0, 298.0)
    road = shot("Road", 7.0, [key(0.0, a, looking(a, -20.6, -101.0), 62.0), key(4.3, b, looking(b, -22.5, -101.6), 62.0), key(7.0, c, looking(c, -23.0, -102.4), 62.0)],
                hand=0.55, aperture=5.6, focus=1100.0)
    a, b = (22000.0, 2600.0, 5200.0), (21560.0, 2420.0, 5140.0)
    roofs = shot("Roofs", 8.2, [key(0.0, a, looking(a, -14.6, 202.0), 49.0), key(8.2, b, looking(b, -15.2, 202.2), 47.5)], hand=0.14, aperture=11.0, focus=15000.0, fade_out=1.3, exposure=-1.0)
    black = shot("Black", 5.0, [key(0.0, b, looking(b, -15.0, 202.0), 47.5)], black=True)

    s, g, r, t, f, k = "Street", "Glass", "Road", "Tilt", "Roofs", "Black"
    cues = [
        cue(s, 0.0, "SHOW", "Cut_RoadAlarm", 0.0), cue(s, 0.0, "SHOW", "Cut_FarSet", 0.0), cue(s, 0.0, "SHOW", "Cut_RoadSet", 1.0),
        cue(s, 0.0, "SOUND", "RainOut", 0.75, 1.5, asset=AMB + "Weather/S_TD_Rain_Open"),
        cue(s, 1.5, "WORDS", seconds=3.9, text="LOW BANK\n2:13 A.M."),
        cue(s, 6.5, "HUSH", "RainOut", seconds=0.12),
        # the road
        cue(r, 0.0, "WEATHER", "Puddles", 0.08), cue(r, 0.0, "WEATHER", "Wetness", 0.60),
        cue(r, 0.0, "ANIMATE", "Cut_Road"), cue(r, 0.0, "ANIMATE", "Cut_Dust3"),
        cue(r, 0.0, "SOUND", "RainRoad", 0.65, 0.05, asset=AMB + "Weather/S_TD_Rain_Open"),
        cue(r, 0.0, "HUSH", "Rain", seconds=0.1), cue(r, 0.0, "HUSH", "Rattle", seconds=0.15),
        cue(r, 0.45, "JOLT", amount=0.35, seconds=1.2), cue(r, 0.40, "SOUND", "Cracks", 1.0, asset=SOUND + "Cracks"),
        cue(r, 1.3, "SHOW", "Cut_RoadAlarm", 1.0), cue(r, 1.3, "SOUND", "Alarm", 0.40, 0.05, asset=SOUND + "Alarm"),
        cue(r, 1.0, "SOUND", "RoarRoad", 0.75, 0.8, asset=SOUND + "Roar"),
        cue(r, 2.75, "SOUND", "Fall", 0.9, asset=AMB + "Ambience/S_TD_Rockfall_02"), cue(r, 2.85, "JOLT", amount=0.45, seconds=1.4),
        cue(r, 3.9, "SOUND", "Fall", 1.0, asset=AMB + "Ambience/S_TD_Rockfall_04"), cue(r, 3.9, "JOLT", amount=0.6, seconds=1.6),
        cue(r, 5.35, "LAMPS_OUT", "Cut_RoadLampLight"), cue(r, 5.3, "SOUND", "Arc", 0.7, asset=AMB + "Court/S_TD_Arc_02"),
        cue(r, 5.7, "HUSH", "Alarm", seconds=0.5), cue(r, 5.6, "JOLT", amount=0.7, seconds=1.4),
        cue(r, 6.9, "HUSH", "RainRoad", seconds=0.12), cue(r, 6.9, "HUSH", "RoarRoad", seconds=0.35),
        # from high up: the ground of the third shot goes, the lid over the hole and all that stands on it comes (td_ue_collapse.py)
        cue(f, 0.0, "SHOW", "Cut_RoadSet", 0.0), cue(f, 0.0, "SHOW", "Cut_RoadAlarm", 0.0), cue(f, 0.0, "SHOW", "Cut_FarSet", 1.0),
        cue(f, 0.0, "WEATHER", "Puddles", 0.25), cue(f, 0.0, "WEATHER", "Wetness", 0.80), cue(f, 0.0, "WEATHER", "Gloom", 2.0),
        cue(f, 0.0, "ANIMATE", "Cut_Far"),
        cue(f, 0.0, "HUSH", "Scrape", seconds=0.2), cue(f, 0.0, "HUSH", "Power", seconds=0.2), cue(f, 0.0, "HUSH", "Roar", seconds=0.6),
        cue(f, 0.0, "SOUND", "RainRoof", 0.60, 0.1, asset=AMB + "Weather/S_TD_Rain_Open"),
        cue(f, 0.0, "SOUND", "RoarRoof", 1.0, 0.2, asset=SOUND + "Roar"),
        cue(f, 1.4, "BLACKOUT", amount=1.0, seconds=3.1), cue(f, 1.3, "SOUND", "PowerRoof", 0.35, asset=SOUND + "Power"),
        cue(f, 1.4, "JOLT", amount=0.16, seconds=4.5),
        # nothing to see any more
        cue(k, 0.2, "SOUND", "Sirens", 0.85, 1.5, asset=SOUND + "Sirens"),
        cue(k, 3.4, "HUSH", "", seconds=1.5),
    ]
    if hasattr(unreal.TDCut, "HAZE"):                                    # the far picture through thinner air, and the level's own for the rest
        cues += [cue(s, 0.0, "HAZE", amount=1.0, seconds=0.0), cue(f, 0.0, "HAZE", amount=0.35, seconds=0.0)]
    cues.append(cue(f, 2.9, "LAMPS_OUT", "Cut_Lamp_Lid", seconds=0.6, where=HOLE))                    # those on the ground that falls go down burning
    for i in range(LAMP_GROUPS):
        cues.append(cue(f, 1.4 + 0.26 * i, "LAMPS_OUT", "Cut_Lamp_%02d" % (i + 1), where=HOLE))
    if not kitchen_shots:
        return [street, road, roofs, black], cues
    glass, tilt = kitchen_shots
    return [street, glass, road, tilt, roofs, black], cues + kitchen_cues


def not_there():
    """The half of Halloran Court that leans over the hole afterwards: in this story it still stood, and no picture shows it."""
    import unreal
    return [unreal.Box(unreal.Vector(6900.0, -1700.0, -100.0), unreal.Vector(8950.0, 60.0, 2300.0))]
