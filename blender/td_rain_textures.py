"""THE DROP - the weather's textures, made from numbers (no photographs): export/weather/T_TD_*.png.

    q.blender("blender/td_rain_textures.py", who="rain")          (or plain Python with numpy)

  T_TD_Clouds      1024 px, tiles. R broad soft billows of a low rain cloud, G ragged mid-size lumps, B fine wisps
  T_TD_RainRipple  512 px, tiles. One disc per drop: R height of the cone (1 in the middle, 0 at the rim), G and B the way out
                   from the middle, A when the drop lands (0..1). The material turns them into rings that spread and die
  T_TD_RainSheet   512 x 1024 px, tiles. Far rain as streaks: R long and sparse, G short and dense, B uneven density
  T_TD_RainFlow    512 px, tiles. R and G the slopes of water running along the first axis, B smooth hollows and rises (how the
                   road has settled), A a rougher noise that breaks up the edges of puddles
  T_TD_RainSplash  1024 x 512 px: 4 different splashes (rows) of 8 frames (columns): the crown rises, breaks into beads, falls
Everything tiles because every feature is drawn wrapped round the edges, and every noise is made in the frequency domain.
"""
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.environ.get("TD_RAIN_OUT") or os.path.join(ROOT, "export", "weather")


def save_png(path, a):
    """a: float 0..1, (h, w) or (h, w, 3 or 4), row 0 at the top. 8 bit."""
    a = np.clip(np.asarray(a, dtype=np.float64), 0.0, 1.0)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    d = (a * 255.0 + 0.5).astype(np.uint8)
    raw = np.concatenate([np.zeros((h, 1), np.uint8), d.reshape(h, w * c)], axis=1).tobytes()

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    head = struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[c], 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def spectral(rng, h, w, slope, lo, hi, ax=1.0, ay=1.0):
    """Tiling noise, 0 mean, unit deviation: amplitude f ** -slope between lo and hi cycles per tile."""
    fy = np.fft.fftfreq(h, 1.0 / h)[:, None] * ay
    fx = np.fft.rfftfreq(w, 1.0 / w)[None, :] * ax
    f = np.sqrt(fx * fx + fy * fy)
    amp = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -slope, 0.0)
    spec = amp * np.exp(2j * np.pi * rng.random((h, w // 2 + 1)))
    x = np.fft.irfft2(spec, s=(h, w))
    return (x - x.mean()) / (x.std() + 1e-12)


def rank(x):
    """The same picture with an even spread of values 0..1."""
    r = np.empty(x.size)
    r[np.argsort(x, axis=None)] = np.linspace(0.0, 1.0, x.size)
    return r.reshape(x.shape)


def warp(x, dx, dy):
    """x read at (column + dx, row + dy) in pixels, wrapped, linear."""
    h, w = x.shape
    gy, gx = np.mgrid[0:h, 0:w]
    px, py = gx + dx, gy + dy
    x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int)
    fx, fy = px - x0, py - y0
    a = x[y0 % h, x0 % w] * (1 - fx) + x[y0 % h, (x0 + 1) % w] * fx
    b = x[(y0 + 1) % h, x0 % w] * (1 - fx) + x[(y0 + 1) % h, (x0 + 1) % w] * fx
    return a * (1 - fy) + b * fy


def clouds():
    n = 1024
    rng = np.random.default_rng(214)
    wx, wy = spectral(rng, n, n, 2.0, 1, 7), spectral(rng, n, n, 2.0, 1, 7)
    # broad billows: soft lumps with round bellies (dark) and soft seams between them, on an uneven sheet
    n1, n2 = spectral(rng, n, n, 1.2, 2, 8), spectral(rng, n, n, 1.4, 6, 22)
    big = 0.55 * -np.sqrt(n1 * n1 + 0.30) + 0.22 * -np.sqrt(n2 * n2 + 0.35) + 0.42 * spectral(rng, n, n, 2.1, 1, 70)
    big = warp(big, wx * 30.0, wy * 30.0)
    # ragged lumps, drawn out along the wind (the first axis is the wind's)
    m1 = spectral(rng, n, n, 1.1, 5, 26, 1.7, 1.0)
    mid = 0.5 * -np.sqrt(m1 * m1 + 0.20) + 0.6 * spectral(rng, n, n, 1.7, 4, 260, 1.6, 1.0)
    mid = warp(mid, wx * 40.0, wy * 40.0)
    fine = spectral(rng, n, n, 1.45, 12, 500, 1.35, 1.0)
    fine = warp(fine, wx * 30.0, wy * 30.0)
    return np.dstack([rank(big), rank(mid), rank(fine)])


def ripple():
    n = 512
    rng = np.random.default_rng(77)
    out = np.zeros((n, n, 4))
    out[:, :, 1:3] = 0.5
    gy, gx = np.mgrid[0:n, 0:n]
    spots = []
    tries = 0
    while len(spots) < 46 and tries < 40000:       # discs that overlap a little at most
        tries += 1
        r = rng.uniform(26.0, 46.0)
        x, y = rng.uniform(0, n, 2)
        ok = True
        for (sx, sy, sr) in spots:
            dx, dy = abs(x - sx), abs(y - sy)
            dx, dy = min(dx, n - dx), min(dy, n - dy)
            if dx * dx + dy * dy < (0.86 * (r + sr)) ** 2:
                ok = False
                break
        if ok:
            spots.append((x, y, r))
    for (x, y, r) in spots:
        dx = (gx - x + n / 2) % n - n / 2
        dy = (gy - y + n / 2) % n - n / 2
        d = np.sqrt(dx * dx + dy * dy)
        cone = np.clip(1.0 - d / r, 0.0, 1.0)
        win = cone > out[:, :, 0]
        out[win, 0] = cone[win]
        out[win, 1] = (0.5 + 0.5 * dx / np.maximum(d, 1.0))[win]
        out[win, 2] = (0.5 + 0.5 * dy / np.maximum(d, 1.0))[win]
        out[win, 3] = rng.random()
    return out, len(spots)


def sheet():
    w, h = 512, 1024
    rng = np.random.default_rng(31)
    gx = np.arange(w)

    def streaks(count, len_lo, len_hi, wid_lo, wid_hi):
        a = np.zeros((h, w))
        for _ in range(count):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            ln, wd = rng.uniform(len_lo, len_hi), rng.uniform(wid_lo, wid_hi)
            k = rng.uniform(0.35, 1.0) ** 1.5
            cx = np.arange(int(np.floor(x - 3 * wd)), int(np.ceil(x + 3 * wd)) + 1)
            cy = np.arange(int(y), int(y + ln) + 1)
            v = (cy - y) / ln
            along = np.clip(np.sin(np.pi * np.clip(v, 0, 1)) ** 0.7 * (0.55 + 0.45 * v), 0, 1)
            across = np.exp(-0.5 * ((cx - x) / wd) ** 2)
            ix = np.ix_(cy % h, cx % w)
            a[ix] = np.maximum(a[ix], k * along[:, None] * across[None, :])
        return a

    r = streaks(420, 70, 190, 0.7, 1.3)
    g = streaks(2600, 26, 80, 0.6, 1.0)
    b = rank(spectral(rng, h, w, 1.8, 1, 9, 1.0, 2.4))
    return np.dstack([r, g, b])


def flow():
    """Water a few millimetres deep running over asphalt: long braided wavelets, steeper across the flow than along it."""
    n = 512
    rng = np.random.default_rng(58)
    w = spectral(rng, n, n, 1.5, 3, 26, 0.42, 1.0)
    h = 0.75 * spectral(rng, n, n, 1.2, 3, 40, 2.6, 1.0) + 0.45 * spectral(rng, n, n, 1.0, 10, 90, 1.5, 1.0)
    h = warp(h, w * 9.0, w * 3.0)
    dx = np.roll(h, -1, 1) - np.roll(h, 1, 1)
    dy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    k = 0.5 / np.percentile(np.abs(np.stack([dx, dy])), 99.0)
    broad = rank(spectral(rng, n, n, 1.5, 2, 15))
    fine = rank(spectral(rng, n, n, 1.25, 5, 240))
    return np.dstack([0.5 + k * dx, 0.5 + k * dy, broad, fine])


def splash():
    """What a drop throws up, seen from the side, the ground 12 % up. All lengths in widths of the picture (2.6 to 6.4 cm in the world).
    Beads of half a millimetre to a millimetre on parabolas, each drawn as far as it flies in a sixtieth of a second and as faint as it is quick:
    solid white crowns looked like scraps of paper on the road. Under them, for the first third, a thin torn wall of water. No ring on the
    ground: seen from the side it was a white dash, and the wet ground draws its own rings."""
    s, frames, kinds, up = 128, 8, 4, 4
    big = s * up
    out = np.zeros((s * kinds, s * frames))
    gy, gx = np.mgrid[0:big, 0:big]
    X = (gx + 0.5) / big - 0.5                     # -0.5..0.5 across
    Y = 1.0 - (gy + 0.5) / big - 0.12              # 0 at the ground, up is positive (to 0.88)
    exposure = (1.0 / 60.0) / 0.25                 # of its life
    for k in range(kinds):
        rng = np.random.default_rng(900 + k)
        n = [13, 9, 16, 11][k]
        th = (np.arange(n) + rng.uniform(-0.4, 0.4, n)) / n * 2 * np.pi
        vx = np.cos(th) * rng.uniform(0.16, 0.50, n)
        vy = rng.uniform(1.1, 2.9, n) * [1.0, 0.75, 0.9, 1.1][k]
        size = 0.0050 + 0.0085 * rng.random(n) ** 2
        shine = rng.uniform(0.55, 1.0, n)          # one bead catches the lamp, the next hardly does
        late = rng.uniform(0.0, 0.05, n)
        for f in range(frames):
            t = (f + 0.6) / frames
            clear = np.ones((big, big))
            for i in range(n):
                at = [np.array((np.cos(th[i]) * 0.045 + vx[i] * q, vy[i] * q - 2.9 * q * q)) for q in (max(0.0, t - late[i] - 0.5 * exposure), t - late[i] + 0.5 * exposure)]
                if max(at[0][1], at[1][1]) < 0.0:
                    continue
                d = at[1] - at[0]
                far = max(1e-6, float(np.hypot(*d)))
                u = np.clip(((X - at[0][0]) * d[0] + (Y - at[0][1]) * d[1]) / far ** 2, 0.0, 1.0)
                off = np.hypot(X - at[0][0] - u * d[0], Y - at[0][1] - u * d[1])
                r = size[i] * (1.0 - 0.3 * t)
                seen = min(1.0, 2.6 * 2.0 * r / (2.0 * r + far)) * shine[i]
                clear *= 1.0 - seen * np.clip(1.6 - off / r, 0.0, 1.0) * (0.35 + 0.65 * np.sin(np.pi * np.clip(0.12 + 0.76 * u, 0, 1))) * (Y > -0.01)
            if t < 0.36:
                g = t / 0.36
                rad, hgt = 0.045 + 0.13 * g, 0.05 + 0.13 * np.sin(np.pi * min(1.0, 0.25 + 0.6 * g))
                lean = X / (1.0 + 0.9 * np.clip(Y, 0.0, 1.0))       # the wall opens upwards
                rim = np.exp(-0.5 * ((np.abs(lean) - rad) / 0.010) ** 2) + 0.30 * (np.abs(lean) < rad)
                torn = 0.62 + 0.38 * np.sin(X * 61.0 + 2.0 * k) * np.sin(X * 97.0 + 1.3 * k)
                clear *= 1.0 - 0.42 * (1.0 - g) * np.clip(rim, 0.0, 1.0) * np.clip((hgt * torn - Y) / 0.035, 0.0, 1.0) * (Y > -0.01)
            a = (1.0 - clear) * min(1.0, (1.0 - t) * 3.0 + 0.12)
            small = a.reshape(s, up, s, up).mean(axis=(1, 3))
            small[0, :] = small[-1, :] = 0.0       # nothing bleeds into the next frame
            small[:, 0] = small[:, -1] = 0.0
            out[k * s:(k + 1) * s, f * s:(f + 1) * s] = small
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    if "splash" in sys.argv[1:]:                   # this one alone
        save_png(os.path.join(OUT, "T_TD_RainSplash.png"), splash())
        return
    save_png(os.path.join(OUT, "T_TD_Clouds.png"), clouds())
    r, n = ripple()
    save_png(os.path.join(OUT, "T_TD_RainRipple.png"), r)
    save_png(os.path.join(OUT, "T_TD_RainSheet.png"), sheet())
    save_png(os.path.join(OUT, "T_TD_RainFlow.png"), flow())
    save_png(os.path.join(OUT, "T_TD_RainSplash.png"), splash())
    print('@@JSON@@{"out": "%s", "drops": %d}' % (OUT.replace("\\", "/"), n))


if __name__ == "__main__":
    sys.exit(main())
