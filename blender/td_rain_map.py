"""THE DROP - the rain map: the depth picture from the editor turned into the texture the rain's materials read.

    q.blender("blender/td_rain_map.py", who="rain")            after unreal/Python/td_ue_height_bake.py

Reads export/weather/TD_RainMap.exr (depth along the rain, cm) and TD_RainMap.json. Checks it against the open road (z 0),
takes a constant error out, and writes
  T_TD_RainMap.png   16 bit grey: depth between depth_min and depth_max, 0.43 cm a step
  TD_RainMap.json    the same file with depth_min, depth_max and the check's result added
A second picture, review/q/rain_map.png, shows the heights as a shaded relief for people to look at.
"""
import json
import os
import struct
import sys
import zlib

import bpy
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.environ.get("TD_RAIN_OUT") or os.path.join(ROOT, "export", "weather")
LOOK = os.environ.get("TD_RAIN_LOOK") or os.path.join(ROOT, "review", "q", "rain_map.png")
DMIN, DMAX = 3000.0, 31000.0
ROAD = [(x, y) for x in (-2000, 0, 1500, 4400, 6200, 10800, 11600) for y in (560, 640, 760, 840)]     # the open carriageway


def png(path, a):
    """a: uint8 (h, w), (h, w, 3) or uint16 (h, w), row 0 at the top."""
    h, w = a.shape[:2]
    c = 1 if a.ndim == 2 else a.shape[2]
    deep = a.dtype == np.uint16
    raw = a.astype(">u2").tobytes() if deep else a.tobytes()
    row = w * c * (2 if deep else 1)
    body = b"".join(b"\x00" + raw[i * row:(i + 1) * row] for i in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16 if deep else 8, {1: 0, 3: 2}[c], 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(body, 6)) + chunk(b"IEND", b""))


def load():
    im = bpy.data.images.load(os.path.join(SRC, "TD_RainMap.exr"))
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    px = np.empty(w * h * im.channels, dtype=np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(h, w, im.channels)[::-1, :, 0].astype(np.float64)       # Blender's rows run upwards


def main():
    with open(os.path.join(SRC, "TD_RainMap.json")) as f:
        meta = json.load(f)
    t = load()
    n, width = meta["size"], meta["width_cm"]
    o, d, r, u = (np.array(meta[k]) for k in ("origin", "dir", "right", "up"))
    miss = ~np.isfinite(t) | (t <= 1.0) | (t > DMAX + 4000.0)

    def at(p):
        rel = np.array(p, dtype=float) - o
        x, y = (0.5 + rel.dot(r) / width) * n - 0.5, (0.5 - rel.dot(u) / width) * n - 0.5
        return int(round(x)), int(round(y)), rel.dot(d)

    err = []
    for (x, y) in ROAD:
        i, j, want = at((x, y, 0.0))
        if 0 <= i < n and 0 <= j < n and not miss[j, i]:
            err.append(t[j, i] - want)
    err = np.array(err)
    off = float(np.median(err))
    good = int((np.abs(err - off) < 4.0).sum())
    t = np.where(miss, DMAX, t - off)
    v = np.clip((t - DMIN) / (DMAX - DMIN), 0.0, 1.0)
    png(os.path.join(SRC, "T_TD_RainMap.png"), np.round(v * 65535.0).astype(np.uint16))
    # heights, for looking at
    jj, ii = np.mgrid[0:n, 0:n]
    a, b = ((ii + 0.5) / n - 0.5) * width, (0.5 - (jj + 0.5) / n) * width
    z = o[2] + a * r[2] + b * u[2] + t * d[2]
    gy, gx = np.gradient(z, width / n)
    shade = np.clip(0.72 - 0.5 * gx / np.sqrt(1 + gx * gx + gy * gy) + 0.3 * gy / np.sqrt(1 + gx * gx + gy * gy), 0.15, 1.2)
    k = np.clip(z / 1800.0, 0.0, 1.0)
    deep = np.clip(-z / 6000.0, 0.0, 1.0)
    col = np.stack([0.42 + 0.5 * k - 0.36 * deep, 0.45 + 0.42 * k - 0.3 * deep, 0.50 + 0.2 * k - 0.1 * deep], 2) * shade[:, :, None]
    os.makedirs(os.path.dirname(LOOK), exist_ok=True)
    png(LOOK, (np.clip(col, 0, 1) * 255).astype(np.uint8))
    meta.update({"depth_min": DMIN, "depth_max": DMAX, "road_error_cm": round(off, 2), "road_points_ok": "%d of %d" % (good, len(err)),
                 "missed_texels": int(miss.sum())})
    with open(os.path.join(SRC, "TD_RainMap.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("@@JSON@@" + json.dumps({k: meta[k] for k in ("road_error_cm", "road_points_ok", "missed_texels")}
                                 | {"z": [float(np.percentile(z, q)) for q in (0, 1, 50, 99, 100)]}))


if __name__ == "__main__":
    sys.exit(main())
