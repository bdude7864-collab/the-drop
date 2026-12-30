# THE DROP - first in-engine cinematic, a camera-only establishing shot of Halloran Court: "The Rim" (30 s, 24 fps).
# Fades up on the intact street at golden hour, turns toward the hole as a piece of the rim lets go, rises over the
# edge to the hanging block while it groans, drifts in on its broken windows as someone inside starts knocking, and
# tilts down into the dark before fading out. A draft to grow from: camera path, lens, focus and sound are all keys.
#   py "C:/THE_DROP/unreal/Python/td_ue_cinematic_rim.py"
# Makes /Game/TheDrop/Cinematics/LS_TD_TheRim and a CineCameraActor Cam_TheRim (folder Cinematics) in the open level;
# re-running rebuilds both. Open the sequence and press play, or lock the viewport to its camera cuts.
import math
import unreal

TAG = "[TD cinematic]"
PATH = "/Game/TheDrop/Cinematics/LS_TD_TheRim"
FPS = 24
SECONDS = 30
END = FPS * SECONDS

# time (s), location (cm), (pitch, yaw), focal length (mm), focus distance (cm)
# time (s), camera location (cm), what it looks at (cm), focal length (mm). Rotation and focus are worked out from the
# target, so moving a key keeps the shot aimed.
SHOTS = (
    (0.0, (1350.0, 1000.0, 165.0), (930.0, 210.0, 190.0), 35.0),        # the street, still standing
    (7.0, (2600.0, 1700.0, 260.0), (7930.0, -810.0, 300.0), 28.0),      # turning toward the hole as the rim gives
    (15.0, (5200.0, 1900.0, 600.0), (7930.0, -810.0, 500.0), 35.0),     # closing on the hanging block as it groans
    (23.0, (7000.0, 1700.0, 650.0), (7400.0, -150.0, 450.0), 50.0),     # in on the broken windows; knocking
    (30.0, (7300.0, 1300.0, 700.0), (7300.0, 200.0, -600.0), 35.0),     # down into the dark
)


def aim(cam, target):
    dx, dy, dz = (target[i] - cam[i] for i in range(3))
    flat = math.hypot(dx, dy)
    return math.degrees(math.atan2(dz, flat)), math.degrees(math.atan2(dy, dx)), math.sqrt(flat * flat + dz * dz)


SOUNDS = (   # sound, start (s), row
    ("/Game/TheDrop/Audio/Ambience/S_TD_Amb_HalloranCourt", 0.0, 0),
    ("/Game/TheDrop/Audio/Ambience/S_TD_Rockfall_02", 6.0, 1),
    ("/Game/TheDrop/Audio/Horror/S_TD_Groan_01", 13.5, 2),
    ("/Game/TheDrop/Audio/Horror/S_TD_Knock_02", 20.5, 3),
)

eal = unreal.EditorAssetLibrary
notes = []

if eal.does_asset_exist(PATH):
    # Rebuilt in place (deleting it fails while Sequencer or the editor still holds it).
    seq = eal.load_asset(PATH)
    for binding in list(seq.get_bindings()):
        binding.remove()
    for track in list(seq.get_tracks()):
        seq.remove_track(track)
else:
    folder, name = PATH.rsplit("/", 1)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(FPS, 1))
seq.set_playback_start(0)
seq.set_playback_end(END)

# The camera: a real cine camera in the level, possessed by the sequence.
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for old in [a for a in sub.get_all_level_actors() if a.get_actor_label() == "Cam_TheRim"]:
    sub.destroy_actor(old)
loc0 = SHOTS[0][1]
cam = sub.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*loc0))
cam.set_actor_label("Cam_TheRim")
cam.set_folder_path("Cinematics")
comp = cam.get_cine_camera_component()
comp.set_editor_property("current_aperture", 2.8)
focus = comp.get_editor_property("focus_settings")
focus.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
comp.set_editor_property("focus_settings", focus)

cam_binding = seq.add_possessable(cam)
comp_binding = seq.add_possessable(comp)
comp_binding.set_parent(cam_binding)


def key_all(channel, values):
    for t, v in values:
        channel.add_key(unreal.FrameNumber(int(round(t * FPS))), v)


# Path: location and rotation keys, smooth (auto) tangents by default.
transform = cam_binding.add_track(unreal.MovieScene3DTransformTrack)
section = transform.add_section()
section.set_range(0, END)
ch = section.get_all_channels()   # location x, y, z, rotation roll, pitch, yaw, scale x, y, z
for i in range(3):
    key_all(ch[i], [(s[0], s[1][i]) for s in SHOTS])
key_all(ch[4], [(s[0], aim(s[1], s[2])[0]) for s in SHOTS])
key_all(ch[5], [(s[0], aim(s[1], s[2])[1]) for s in SHOTS])

# Lens and focus.
for prop, path, value in (("Current Focal Length", "CurrentFocalLength", lambda s: s[3]),
                          ("Manual Focus Distance (Focus Settings)", "FocusSettings.ManualFocusDistance", lambda s: aim(s[1], s[2])[2])):
    track = comp_binding.add_track(unreal.MovieSceneFloatTrack)
    track.set_property_name_and_path(prop, path)
    sec = track.add_section()
    sec.set_range(0, END)
    key_all(sec.get_all_channels()[0], [(s[0], value(s)) for s in SHOTS])

# Camera cut to it.
cut_track = seq.add_track(unreal.MovieSceneCameraCutTrack)
cut = cut_track.add_section()
cut.set_range(0, END)
try:
    cut.set_camera_binding_id(seq.get_binding_id(cam_binding))
except Exception as e:   # older/newer API spellings
    cut.set_camera_binding_id(unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, cam_binding))
    notes.append("camera cut via portable binding id (%s)" % e)

# Fade up from black and back down.
fade = seq.add_track(unreal.MovieSceneFadeTrack).add_section()
fade.set_range(0, END)
key_all(fade.get_all_channels()[0], [(0.0, 1.0), (2.5, 0.0), (27.0, 0.0), (30.0, 1.0)])

# Sound.
audio = seq.add_track(unreal.MovieSceneAudioTrack)
for path, start, row in SOUNDS:
    sound = eal.load_asset(path)
    if sound is None:
        notes.append("missing %s" % path)
        continue
    s = audio.add_section()
    s.set_sound(sound)
    first = int(round(start * FPS))
    length = int(round(sound.get_editor_property("duration") * FPS))
    s.set_range(first, min(END, first + max(length, 1)))
    s.set_row_index(row)

eal.save_asset(PATH)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("%s %s: %d s at %d fps, %d camera keys, %d sounds%s" % (
    TAG, PATH, SECONDS, FPS, len(SHOTS), len(SOUNDS), ("; " + "; ".join(notes)) if notes else ""))
