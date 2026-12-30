"""THE DROP - makes a film out of the pictures that r.DumpingMovie leaves, in a background Blender (which brings its own encoder).

    q.game("TD_Later 5 t.OverrideFPS+30, TD_Later 7.95 r.DumpingMovie+440, TD_Later 8 TD_Cut", shots=[], seconds=200, wait=330, level=...)
    q.blender("tools/td_film.py", args=["review/q/st/film.mp4", 30, "", 1])          name, frames per second, a WAV or "", 1: delete the pictures afterwards
"""
import glob
import json
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "TheDrop", "Saved", "Screenshots", "WindowsEditor")
a = sys.argv[sys.argv.index("--") + 1:]
out, fps, wav, tidy = os.path.join(ROOT, a[0]), int(a[1]), a[2] if len(a) > 2 else "", len(a) > 3 and a[3] == "1"
files = sorted(glob.glob(os.path.join(SHOTS, "MovieFrame*.png")))
first = bpy.data.images.load(files[0])
w, h = first.size
s = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
se = s.sequence_editor_create()
strips = se.strips if hasattr(se, "strips") else se.sequences
st = strips.new_image("film", files[0], 1, 1)
for f in files[1:]:
    st.elements.append(os.path.basename(f))
for name in ("frame_final_duration", "duration"):
    try:
        setattr(st, name, len(files))
        break
    except Exception:  # noqa: the name differs between versions
        pass
if wav:
    strips.new_sound("sound", os.path.join(ROOT, wav) if not os.path.isabs(wav) else wav, 2, 1)
s.frame_start, s.frame_end = 1, len(files)
r = s.render
r.resolution_x, r.resolution_y, r.resolution_percentage = int(w), int(h), 100
r.fps, r.fps_base = fps, 1.0
r.use_sequencer = True
s.display_settings.display_device = "sRGB"
s.view_settings.view_transform = "Standard"
s.view_settings.look = "None"
try:
    s.sequencer_colorspace_settings.name = "sRGB"
except Exception:  # noqa
    pass
if hasattr(r.image_settings, "media_type"):
    r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
r.ffmpeg.gopsize = 15
if wav:
    r.ffmpeg.audio_codec, r.ffmpeg.audio_bitrate = "AAC", 192
os.makedirs(os.path.dirname(out), exist_ok=True)
r.filepath = out
r.use_file_extension = False
bpy.ops.render.render(animation=True)
if tidy and os.path.exists(out) and os.path.getsize(out) > 10000:
    for f in files:
        os.remove(f)
print("@@JSON@@" + json.dumps({"frames": len(files), "size": [int(w), int(h)], "mb": round(os.path.getsize(out) / 1e6, 1), "strip": st.frame_final_duration if hasattr(st, "frame_final_duration") else None}))
