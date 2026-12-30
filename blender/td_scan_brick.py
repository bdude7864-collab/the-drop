"""THE DROP - T_HC_Brick from photographed brick (Poly Haven red_brick and red_brick_03, CC0): every brick of the 4 m tile is one brick of a
scan, picked at random, so nothing repeats inside the tile. 54 courses of 74 mm and 18 stretchers of 222 mm, British metric brick, with the
joints where the painted tile (td_facade_tiles.py) had them, so window heads and corners still meet the courses.

    python td_scan_brick.py <folder with the scans> <folder for the result> [court] [fronts]

Needs numpy and OpenCV (not in Blender's Python: it ran in the helpers' container). Writes T_HC_Brick_BC / _N / _ORM.png (DirectX green),
the names and packing of td_ue_textured_materials.py; td_ue_scans.py imports them. A quarter of the bricks come from the darker, coarser scan.
The two walls were laid with different mortar, so the joints of both are brought to one mortar first: otherwise every dark brick wears a pale frame.

"fronts" lays the 1890s terraces' wall for td_ue_fronts.py out of the same bricks: Flemish bond, 2.7 m, 36 courses of 75 mm, headers cut from
stretchers. Its material colours every house itself, so this tile holds no colour: T_Front_Brick_M has R the tone inside a brick (0.5 = its mean),
G the mortar, B a number per brick, A the height; T_Front_Brick_N is the normal map. They replace the painted ones of td_front_textures.py.
"""
import os
import sys

import cv2
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
WHAT = sys.argv[3:] or ["court", "fronts"]
N, COURSES, BRICKS = 4096, 54, 18
rng = np.random.default_rng(1974)


def load(name):
    d = cv2.imread(os.path.join(SRC, name + "_diff_4k.jpg")).astype(np.float32) / 255.0
    n = cv2.imread(os.path.join(SRC, name + "_nor_dx_4k.jpg")).astype(np.float32) / 255.0
    a = cv2.imread(os.path.join(SRC, name + "_arm_4k.jpg")).astype(np.float32) / 255.0
    return np.dstack([d, n, a])                                            # B G R, nz ny nx, metal rough ao


def minima(profile, count, spread):
    """The joints: one lowest point near each of `count` evenly spaced places (the best common offset is found first)."""
    n = len(profile)
    p = np.concatenate([profile, profile, profile])
    step = n / count
    offs = np.arange(0, step, 2.0)
    base = np.arange(count) * step
    score = [profile[((base + o).astype(int)) % n].sum() for o in offs]
    o = offs[int(np.argmin(score))]
    out = []
    for b in base:
        c, w = int(b + o) + n, int(step * spread)
        out.append(c - w + int(np.argmin(p[c - w:c + w + 1])) - n)
    return np.array(out, dtype=np.float64)


def cells(img, courses, bricks, label):
    """Every brick of a scan as (y0, y1, x0, x1) between joint centres, with the course's half-brick offset (0 or 1)."""
    h, w = img.shape[:2]
    red = cv2.GaussianBlur(img[:, :, 2] - img[:, :, 0], (0, 0), 5)         # mortar is grey: no red in it
    ao = cv2.GaussianBlur(img[:, :, 8], (0, 0), 5)
    m = red / max(red.std(), 1e-6) + ao / max(ao.std(), 1e-6)
    beds = minima(cv2.GaussianBlur(m.mean(1).reshape(-1, 1), (1, 31), 0).ravel(), courses, 0.25)
    out = []
    for i in range(courses):
        y0, y1 = beds[i], beds[(i + 1) % courses] + (h if i == courses - 1 else 0)
        ys = (np.linspace(y0 + 0.3 * (y1 - y0), y0 + 0.7 * (y1 - y0), 40).astype(int)) % h
        prof = cv2.GaussianBlur(m[ys].mean(0).reshape(1, -1), (0, 0), 6).ravel()
        x = minima(prof, bricks, 0.22)
        for k in range(bricks):
            x0, x1 = x[k], x[(k + 1) % bricks] + (w if k == bricks - 1 else 0)
            size = (x1 - x0) / (w / bricks)
            inside = prof[np.linspace(x0 + 0.1 * (x1 - x0), x1 - 0.1 * (x1 - x0), 200).astype(int) % w]
            joint = 0.5 * (prof[int(x0) % w] + prof[int(x1) % w])
            whole = inside.min() > joint + 0.5 * (np.median(inside) - joint)      # else a joint was missed: two half bricks in one cell
            if 0.88 < size < 1.12 and whole:
                out.append((y0, y1, x0, x1))
    print(label, "bricks found:", len(out), "of", courses * bricks)
    return out


def sample(parts, mapx, mapy):
    h, w = parts[0].shape[:2]
    mx, my = np.mod(mapx, w).astype(np.float32), np.mod(mapy, h).astype(np.float32)
    return np.dstack([cv2.remap(p, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) for p in parts])


def split(img, sigma):
    """Three pictures of three channels, blurred a little: OpenCV copies whole slices of a nine-channel one at every call."""
    return [cv2.GaussianBlur(np.ascontiguousarray(img[:, :, c:c + 3]), (0, 0), sigma) for c in range(0, 9, 3)]


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def redness(bgr):
    return (bgr[:, :, 2] - bgr[:, :, 1]) / (bgr[:, :, 2] + bgr[:, :, 1] + 1e-3)


def level_of(bgr, lst):
    """The mean brightness of every brick in lst (its middle only)."""
    small = cv2.resize(bgr.mean(2), (1024, 1024), interpolation=cv2.INTER_AREA)
    k = 1024.0 / bgr.shape[0]
    out = []
    for y0, y1, x0, x1 in lst:
        ys = (np.linspace(y0 + 0.25 * (y1 - y0), y0 + 0.75 * (y1 - y0), 12) * k).astype(int) % 1024
        xs = (np.linspace(x0 + 0.12 * (x1 - x0), x0 + 0.88 * (x1 - x0), 40) * k).astype(int) % 1024
        out.append(float(small[np.ix_(ys, xs)].mean()))
    return np.array(out)


def mortar_of(bgr):
    """The mean colour of a scan's joints: what is neither red nor in deep shade."""
    s = cv2.resize(bgr, (1024, 1024), interpolation=cv2.INTER_AREA)
    k = (redness(s) < 0.05) & (s.mean(2) > 0.30)
    return s[k].mean(0)


def matt_of(bgr, arm):
    """Mean AO and roughness of a scan's faces and of its joints: (ao, rough) each."""
    s, t = (cv2.resize(i, (1024, 1024), interpolation=cv2.INTER_AREA) for i in (bgr, arm))
    k = redness(s) < 0.05
    return t[~k].mean(0)[2:0:-1], t[k].mean(0)[2:0:-1]


FACE, JOINT = (0.97, 0.84), (0.84, 0.92)                                    # (AO, roughness) both scans are brought to
MORTAR = np.array([103, 114, 121], np.float32) / 255.0                      # B G R: lime and cement gone grey, before the grade below
DARK = 0.24                                                                 # share of the second scan's bricks


def dark_ones():
    """Which places get a brick of the second scan: spread out like shot, not in clumps, or the clumps would give the 4 m repeat away."""
    want = int(round(DARK * COURSES * BRICKS))
    y, x = np.meshgrid(np.arange(COURSES), np.arange(BRICKS), indexing="ij")
    px, py = (x + 0.5 * (y % 2)) * 3.0, y.astype(np.float64)                # in courses: a brick is three of them long
    near = np.zeros((COURSES, BRICKS))
    got = np.zeros((COURSES, BRICKS), bool)
    for _ in range(want):
        free = np.argwhere(~got)
        few = free[rng.choice(len(free), min(len(free), 7), replace=False)]
        r, c = few[int(np.argmin([near[i, j] for i, j in few]))]
        got[r, c] = True
        dx = np.abs(px - px[r, c])
        dy = np.abs(py - py[r, c])
        dx, dy = np.minimum(dx, BRICKS * 3.0 - dx), np.minimum(dy, COURSES - dy)
        near += np.exp(-(dx * dx + dy * dy) / (2 * 3.2 ** 2))
    return got


def even_out(bc, sigma, strength):
    """Takes the blotches that are wider than a few bricks out of the tile: from across the street they are all one sees of the repeat."""
    s = cv2.resize(bc.mean(2), (512, 512), interpolation=cv2.INTER_AREA)
    s = np.tile(s, (3, 3))
    s = cv2.GaussianBlur(s, (0, 0), sigma * 512.0 / N)[512:1024, 512:1024]
    s = cv2.resize(np.tile(s, (3, 3)), (3 * N // 4, 3 * N // 4), interpolation=cv2.INTER_CUBIC)[N // 4:N // 2, N // 4:N // 2]
    s = cv2.resize(s, (N, N), interpolation=cv2.INTER_CUBIC)
    return bc * (1.0 + (s.mean() / np.maximum(s, 1e-3) - 1.0) * strength)[:, :, None]


def main():
    a, b = load("red_brick"), load("red_brick_03")
    # the scans hold 2900 and 4100 pixels a metre and the tile 1024: a blur first, or the grain would alias
    ca, cb = cells(a, 20, 6, "red_brick"), cells(b, 14, 5, "red_brick_03")
    a, b = split(a, 1.1), split(b, 1.6)
    ma, mb = mortar_of(a[0]), mortar_of(b[0])
    ra, rb = matt_of(a[0], a[2]), matt_of(b[0], b[2])
    print("AO, roughness of faces and joints", [x.round(2) for x in ra + rb])
    la, lb = level_of(a[0], ca), level_of(b[0], cb)
    la, lb = np.median(la) / la, np.median(lb) / lb                         # the one glaring brick is what the eye finds again every 4 m
    print("mortar (R G B)", (ma[::-1] * 255).round(0), (mb[::-1] * 255).round(0))
    out = np.zeros((N, N, 9), np.float32)
    weight = np.zeros((N, N, 1), np.float32)
    ch, cw = N / COURSES, N / BRICKS
    last = None
    darks = dark_ones()
    for r in range(COURSES):
        joints = np.array([(c + 0.5 * (r % 2)) * cw + rng.normal(0, 1.6) for c in range(BRICKS)])
        row_dy = rng.normal(0, 0.5)
        for c in range(BRICKS):
            x0, x1 = joints[c], joints[(c + 1) % BRICKS] + (N if c == BRICKS - 1 else 0)
            y0, y1 = r * ch + row_dy, (r + 1) * ch + row_dy
            dark = bool(darks[r, c])
            img, lst = (b, cb) if dark else (a, ca)
            while True:
                pick = int(rng.integers(len(lst)))
                if (dark, pick) != last:
                    break
            last = (dark, pick)
            sy0, sy1, sx0, sx1 = lst[pick]
            f = 4                                                          # pixels of overlap in the joint
            xs = np.arange(int(np.floor(x0)) - f, int(np.ceil(x1)) + f + 1)
            ys = np.arange(int(np.floor(y0)) - f, int(np.ceil(y1)) + f + 1)
            gx, gy = np.meshgrid(xs, ys)
            u = (gx - x0) / (x1 - x0)
            v = (gy - y0) / (y1 - y0)
            flip = rng.random() < 0.5                                      # a brick laid the other way round is another brick
            uu = 1.0 - u if flip else u
            p = sample(img, sx0 + uu * (sx1 - sx0), sy0 + v * (sy1 - sy0))
            if flip:
                p[:, :, 5] = 1.0 - p[:, :, 5]                              # and its slopes point the other way
            # what is brick: red, or in the middle of the cell (a few bricks are as grey as mortar)
            core = step(0.5 - np.abs(u - 0.5), 0.05, 0.10) * step(0.5 - np.abs(v - 0.5), 0.17, 0.26)
            is_brick = np.maximum(step(cv2.GaussianBlur(redness(p[:, :, 0:3]), (0, 0), 1.2), 0.045, 0.09), core)[:, :, None].astype(np.float32)
            joint = MORTAR * np.clip(p[:, :, 0:3] / (mb if dark else ma), 0.35, 1.22 if dark else 1.3)
            tone = ((1.26 if dark else 1.0) + rng.normal(0, 0.055)) * (lb if dark else la)[pick] ** 0.45
            warm = rng.normal(0, 0.018)
            face = p[:, :, 0:3] * np.array([tone * (1 - warm), tone, tone * (1 + warm)], np.float32)
            p[:, :, 0:3] = joint + (face - joint) * is_brick
            k = is_brick[:, :, 0]
            fr, jr = rb if dark else ra
            for m, i, gain in ((8, 0, 1.0), (7, 1, 0.9)):                  # AO in red, roughness in green
                p[:, :, m] = (JOINT[i] + (p[:, :, m] - jr[i]) * gain) * (1 - k) + (FACE[i] + (p[:, :, m] - fr[i]) * gain) * k
            wx = np.clip(np.minimum(gx - x0, x1 - gx) / f + 0.5, 0, 1)
            wy = np.clip(np.minimum(gy - y0, y1 - gy) / f + 0.5, 0, 1)
            w = (wx * wy + 1e-4).astype(np.float32)[:, :, None]
            at = np.ix_(np.mod(ys, N), np.mod(xs, N))                       # a cell is smaller than the tile: no index twice
            out[at] += p * w
            weight[at] += w
    out /= weight
    bc, nrm, arm = out[:, :, 0:3], out[:, :, 3:6], out[:, :, 6:9]
    # the block is brown-red Midlands brick from 1974 with fifty years of soot, not the scan's fresh orange
    lum = (bc @ np.array([0.114, 0.587, 0.299], np.float32))[:, :, None]
    bc = lum + (bc - lum) * 0.76
    red = np.clip((bc[:, :, 2:3] - bc[:, :, 0:1]) * 6.0 - 0.25, 0, 1)      # the bricks; the mortar between them stays a warm grey
    bc *= np.array([0.84, 0.88, 0.89], np.float32) * (1 - red) + np.array([0.84, 0.81, 0.89], np.float32) * red
    bc = np.clip(even_out(bc, 170.0, 0.85), 0, 1) ** 1.04
    n = nrm * 2 - 1
    n[:, :, 0] = np.maximum(n[:, :, 0], 0.05)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    rough = np.clip(arm[:, :, 1], 0.6, 0.98)
    orm = np.dstack([np.zeros_like(rough), rough, np.clip(arm[:, :, 2], 0.2, 1)])   # B metal, G rough, R AO
    os.makedirs(OUT, exist_ok=True)
    for name, im in (("BC", bc), ("N", n * 0.5 + 0.5), ("ORM", orm)):
        cv2.imwrite(os.path.join(OUT, "T_HC_Brick_%s.png" % name), np.clip(im * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 4])
    print("mean sRGB (R G B)", (bc.reshape(-1, 3).mean(0, dtype=np.float64)[::-1] * 255).round(0), "rough", float(rough.mean(dtype=np.float64).round(2)))


def height_of(n, sigma=60.0):
    """A height field from a normal map that wraps round (Frankot and Chellappa), without what is wider than sigma pixels."""
    h = n.shape[0]
    p, q = -n[:, :, 2] / np.maximum(n[:, :, 0], 0.1), -n[:, :, 1] / np.maximum(n[:, :, 0], 0.1)      # slopes along x and y (DirectX green runs down)
    fx, fy = np.fft.fftfreq(h)[None, :] * 2 * np.pi, np.fft.fftfreq(h)[:, None] * 2 * np.pi
    d = fx * fx + fy * fy
    d[0, 0] = 1.0
    z = (-1j * fx * np.fft.fft2(p) - 1j * fy * np.fft.fft2(q)) / d
    z *= 1.0 - np.exp(-d * sigma * sigma / 2.0)
    return np.real(np.fft.ifft2(z)).astype(np.float32)


def fronts():
    size, tile, courses, per = 4096, 2.7, 36, 8
    ppm = size / tile
    rg = np.random.default_rng(1893)
    a, b = load("red_brick"), load("red_brick_03")
    ca, cb = cells(a, 20, 6, "red_brick"), cells(b, 14, 5, "red_brick_03")
    a, b = split(a, 0.75), split(b, 1.15)
    ma, mb = mortar_of(a[0]), mortar_of(b[0])
    la, lb = level_of(a[0], ca), level_of(b[0], cb)
    out = np.zeros((size, size, 5), np.float32)                              # tone, mortar, nz, ny, nx
    num = np.zeros((size, size), np.float32)
    weight = np.zeros((size, size, 1), np.float32)
    ch, unit = size / courses, size / per                                    # a stretcher and a header: 0.3375 m
    for r in range(courses):
        shift = (0.5 * unit if r % 2 else 0.0) + rg.normal(0, 0.006) * ppm
        for k in range(per * 2):
            header = k % 2 == 1
            x0 = shift + (k // 2) * unit + (unit * 2 / 3 if header else 0.0) + rg.normal(0, 1.5)
            x1 = x0 + (unit / 3 if header else unit * 2 / 3) + rg.normal(0, 1.5)
            y0, y1 = r * ch, (r + 1) * ch
            old = rg.random() < 0.62                                         # an old wall: most of it is the coarse scan
            img, lst, lev, mo = (b, cb, lb, mb) if old else (a, ca, la, ma)
            i = int(rg.integers(len(lst)))
            sy0, sy1, sx0, sx1 = lst[i]
            f = 5
            xs = np.arange(int(np.floor(x0)) - f, int(np.ceil(x1)) + f + 1)
            ys = np.arange(int(np.floor(y0)) - f, int(np.ceil(y1)) + f + 1)
            gx, gy = np.meshgrid(xs, ys)
            u, v = (gx - x0) / (x1 - x0), (gy - y0) / (y1 - y0)
            flip = rg.random() < 0.5
            uu = 1.0 - u if flip else u
            wide = sx1 - sx0
            if header:                                                       # the two ends of a stretcher, closed up in the middle
                left = sx0 + uu * wide * 0.5
                right = sx1 - (1.0 - uu) * wide * 0.5
                p, p2 = (sample(img, sx, sy0 + v * (sy1 - sy0)) for sx in (left, right))
                k2 = step(uu, 0.40, 0.60)[:, :, None].astype(np.float32)
                p = p * (1 - k2) + p2 * k2
            else:
                p = sample(img, sx0 + uu * wide, sy0 + v * (sy1 - sy0))
            if flip:
                p[:, :, 5] = 1.0 - p[:, :, 5]
            ex = 0.10 if header else 0.05
            core = step(0.5 - np.abs(u - 0.5), ex, ex * 2) * step(0.5 - np.abs(v - 0.5), 0.17, 0.26)
            brick = np.maximum(step(cv2.GaussianBlur(redness(p[:, :, 0:3]), (0, 0), 1.6), 0.045, 0.09), core).astype(np.float32)
            lum = p[:, :, 0:3].mean(2)
            face = 0.5 * lum / lev[i]                                        # a brick's own light and dark, its mean 0.5
            joint = 0.5 * lum / float(mo.mean())
            q = np.dstack([np.where(brick > 0.5, face, np.clip(joint, 0.2, 0.75)), 1.0 - brick, p[:, :, 3], p[:, :, 4], p[:, :, 5]])
            wx = np.clip(np.minimum(gx - x0, x1 - gx) / f + 0.5, 0, 1)
            wy = np.clip(np.minimum(gy - y0, y1 - gy) / f + 0.5, 0, 1)
            w = (wx * wy + 1e-4).astype(np.float32)[:, :, None]
            at = np.ix_(np.mod(ys, size), np.mod(xs, size))
            out[at] += q * w
            weight[at] += w
            inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
            sub = num[at]
            sub[inside] = rg.random()
            num[at] = sub
    out /= weight
    n = out[:, :, 2:5] * 2 - 1
    n[:, :, 0] = np.maximum(n[:, :, 0], 0.05)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    h = height_of(n, 45.0)
    h = 0.62 + 0.13 * (h - h.mean()) / h.std() - 0.22 * out[:, :, 1]
    os.makedirs(OUT, exist_ok=True)
    m = np.dstack([num, out[:, :, 1], np.clip(out[:, :, 0], 0, 1), np.clip(h, 0, 1)])            # B G R A
    for name, im in (("T_Front_Brick_M", m), ("T_Front_Brick_N", n * 0.5 + 0.5)):
        cv2.imwrite(os.path.join(OUT, name + ".png"), np.clip(im * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 5])
    print("fronts: mortar", float(out[:, :, 1].mean(dtype=np.float64).round(3)), "tone", float(out[:, :, 0].mean(dtype=np.float64).round(3)), "deviation", float(out[:, :, 0].std().round(3)))


if "court" in WHAT:
    main()
if "fronts" in WHAT:
    fronts()
