"""THE DROP - paving, concrete, render and asphalt for the street, laid out of photographed ones (Poly Haven, CC0).

    python td_scan_ground.py <folder with the scans> <folder for the result> [paving] [concrete] [plaster] [asphalt] [slates] [steelpaint] [turf]

Needs numpy and OpenCV (not in Blender's Python: it ran in the helpers' container). Writes T_HC_<X>_BC / _N / _ORM.png, 4096 px, DirectX green,
occlusion / roughness / metal; td_ue_scans.py imports them.

  paving    T_HC_Paving: 6 x 6 different slabs of 0.6 m, each a window at a random place in one of the nine 0.93 m slabs of large_square_pattern_01,
            its four edges being four real, worn edges of those slabs. The joints are not in it: M_City_Paving draws them (td_road_surface.py).
  concrete  T_HC_Concrete, 4 m: concrete_wall_007 (cast against boards, patched since) quilted; the same at u = 3 m as at u = 0, because Halloran
            Court's bays are 3 m wide and their UVs start again on each. Rain streaks are the materials' business (DEPTH_WEAR_HLSL).
  plaster   T_HC_Plaster, 4 m: painted_plaster_wall quilted.
  asphalt   T_HC_Asphalt, 4 m: asphalt_04 as it is, only darker: a British side street, not a new car park.
  slates    T_HC_SlateFace, 2048 px: 8 x 8 slates of roof_slates_03, for M_City_Slate (td_ue_roofs.py).
  steelpaint  T_HC_SteelPaint, 4 m: green_metal_rust and blue_metal_plate quilted and brought to the dark green-grey the railings had, for railings,
            lamp columns, bins and doors, with a few chips down to the primer.
  turf      T_HC_TurfA, T_HC_TurfB (2 m) and T_HC_Mud (1.3 m), 2048 px, for M_City_Garden (td_ue_plants.py): a British lawn in December. TurfA is
            withered_grass, blade by blade, its straw turned to a dull green with yellow tips; TurfB is leafy_grass with the summer taken out of it
            and the dead leaves rotted; the mud with the boot prints is brown_mud_03. The blue channel of their ORM is a height, 0..1 (no metal here).
"""
import os
import sys

import cv2
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
WHAT = sys.argv[3:] or ["paving", "concrete", "plaster", "asphalt", "slates", "steelpaint", "turf"]
N = 4096
F = np.float32


def load(name):
    """B G R, nz ny nx, metal rough ao: nine channels, 0..1."""
    return [cv2.imread(os.path.join(SRC, "%s_%s_4k.jpg" % (name, k))).astype(F) / 255.0 for k in ("diff", "nor_dx", "arm")]


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def noise(rng, n, sigma):
    """Smooth random field over n x n pixels that wraps round, mean 0, deviation 1."""
    m = 256
    s = max(sigma * m / n, 0.6)
    a = cv2.GaussianBlur(np.tile(rng.standard_normal((m, m)).astype(F), (3, 3)), (0, 0), s)
    a = cv2.resize(a[m:2 * m, m:2 * m], (n, n), interpolation=cv2.INTER_CUBIC)
    a -= a.mean()
    return a / a.std()


def save(name, bc, nrm, ao, rough, height=None):
    n = nrm * 2.0 - 1.0
    n[:, :, 0] = np.maximum(n[:, :, 0], 0.05)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    orm = np.dstack([np.zeros_like(rough) if height is None else np.clip(height, 0.0, 1.0), np.clip(rough, 0.05, 1.0), np.clip(ao, 0.0, 1.0)])
    os.makedirs(OUT, exist_ok=True)
    for kind, im in (("BC", bc), ("N", n * 0.5 + 0.5), ("ORM", orm)):
        cv2.imwrite(os.path.join(OUT, "%s_%s.png" % (name, kind)), np.clip(im * 255 + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 5])
    print(name, "mean sRGB (R G B)", (np.clip(bc, 0, 1).reshape(-1, 3).mean(0, dtype=np.float64)[::-1] * 255).round(0), "deviation", (bc.mean(2).std() * 255).round(1),
          "roughness", float(rough.mean().round(2)))


# ------------------------------------------------------------------ paving
CELLS, SLAB = 6, 0.6                     # slabs along a side of the picture; metres
SCAN = 4096 / 3.0                        # pixels a metre of large_square_pattern_01


def slab_edges(ao):
    """The nine slabs' edges, measured in the occlusion map (the joints lie deep): for every slab four straight lines, (offset, slope)."""
    a = cv2.GaussianBlur(ao, (0, 0), 4)
    rough = [(54, 1322), (1426, 2686), (2793, 4048)]
    rows = [(54, 1326), (1414, 2694), (2791, 4064)]
    out = []
    for y0, y1 in rows:
        for x0, x1 in rough:
            lines = []
            for horizontal, at, sign in ((False, x0, 1), (False, x1, -1), (True, y0, 1), (True, y1, -1)):
                lo, hi = (x0, x1) if horizontal else (y0, y1)
                along = np.linspace(lo + 60, hi - 60, 90).astype(int)
                pos = []
                for p in along:
                    r = np.arange(max(at - 45, 0), min(at + 45, N - 1))
                    prof = a[r, p] if horizontal else a[p, r]
                    k = np.flatnonzero(prof < 0.66)
                    k = (r[k[-1]] + 1 if sign > 0 else r[k[0]] - 1) if len(k) else at
                    pos.append(k)
                pos = np.array(pos, float)
                c = np.polyfit(along, pos, 1)
                keep = np.abs(np.polyval(c, along) - pos) < 6
                if keep.sum() > 20:
                    c = np.polyfit(along[keep], pos[keep], 1)
                lines.append((c[1], c[0]))
            out.append(lines)
    return out


def paving():
    rng = np.random.default_rng(600)
    d, nr, ar = load("large_square_pattern_01")
    lines = slab_edges(ar[:, :, 2])
    size = [(ln[1][0] - ln[0][0], ln[3][0] - ln[2][0]) for ln in lines]
    print("slabs", [(int(w), int(h)) for w, h in size])
    c = N / CELLS
    px = SLAB * SCAN                     # a slab in scan pixels
    s1 = max(px / c / 2.2, 0.35)
    parts = [cv2.GaussianBlur(p, (0, 0), s1) for p in (d, nr, ar)]
    out = [np.zeros((N, N, 3), F) for _ in range(3)]
    wob = [noise(rng, N, 26) for _ in range(2)]

    def at(slab, xs, ys):
        return [cv2.remap(p, xs.astype(F), ys.astype(F), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for p in parts]

    green = cv2.GaussianBlur((d[:, :, 1] - np.maximum(d[:, :, 0], d[:, :, 2]) > 0.035).astype(F), (0, 0), 3)     # a weed would come back every few metres

    def best(tries):
        """Of several (score, choice) the greenless one."""
        return min((t() for t in tries), key=lambda x: x[0])[1]

    faces = []
    for ln in lines:
        x0, x1, y0, y1 = (int(ln[0][0]) + 40, int(ln[1][0]) - 40, int(ln[2][0]) + 40, int(ln[3][0]) - 40)
        faces.append(np.median(d[y0:y1, x0:x1].reshape(-1, 3), 0))
    middle = np.median(np.array(faces), 0)
    print("slab colours (R G B)", [(f[::-1] * 255).round(0).tolist() for f in faces])
    for cy in range(CELLS):
        for cx in range(CELLS):
            y0, y1, x0, x1 = (int(round(v * c)) for v in (cy, cy + 1, cx, cx + 1))
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5 - x0, np.arange(y0, y1) + 0.5 - y0)
            u, v = gx / (x1 - x0) * px, gy / (y1 - y0) * px          # scan pixels from the slab's corner
            k = int(rng.integers(9))
            ln = lines[k]
            w, h = size[k]
            ox, oy = rng.uniform(25, w - px - 25), rng.uniform(25, h - px - 25)
            fx, fy = rng.random() < 0.5, rng.random() < 0.5

            def flip(p):
                if fx:
                    p[1][:, :, 2] = 1.0 - p[1][:, :, 2]
                if fy:
                    p[1][:, :, 1] = 1.0 - p[1][:, :, 1]
                return p

            uu, vv = (px - u if fx else u), (px - v if fy else v)
            body = flip(at(k, ln[0][0] + ox + uu, ln[2][0] + oy + vv))
            # four real edges, each from any slab and any place along it, faded into the body over 3 to 6 cm
            wide = 60.0 + 14.0 * wob[0][y0:y1, x0:x1]
            weight = np.ones(u.shape, F)
            for e in range(4):
                dist = (u, px - u, v, px - v)[e]
                along = v if e < 2 else u

                def edge():
                    q = int(rng.integers(9))
                    side = e if rng.random() < 0.5 else e ^ 1        # a left edge may come from a right one, mirrored
                    b, m = lines[q][side]
                    L = (size[q][1] if e < 2 else size[q][0]) - px - 40
                    start = (lines[q][2][0] if e < 2 else lines[q][0][0]) + 20 + rng.uniform(0, L)
                    r = np.arange(start, start + px, 4)
                    score = 0.0
                    for t in range(4, 70, 5):
                        i = np.clip(b + m * r + (t if side in (0, 2) else -t), 0, N - 1).astype(int)
                        score += float((green[r.astype(int), i] if e < 2 else green[i, r.astype(int)]).sum())
                    return score, (q, side, b, m, start)

                q, side, b, m, start = best([edge] * 24)
                pos = start + along
                line = b + m * pos + (1.5 if side in (0, 2) else -1.5)
                depth = line + dist if side in (0, 2) else line - dist
                p = at(q, depth if e < 2 else pos, pos if e < 2 else depth)
                if side != e:
                    ch = 2 if e < 2 else 1
                    p[1][:, :, ch] = 1.0 - p[1][:, :, ch]
                gain = faces[k] / faces[q]
                p[0] *= gain
                other = np.minimum(v if e < 2 else u, (px - v) if e < 2 else (px - u))       # at a corner the nearer edge wins
                f = (1.0 - step(dist, 12.0, wide)) * step(other - dist, -8.0, 8.0)
                for i in range(3):
                    body[i] = body[i] * (1 - f[:, :, None]) + p[i] * f[:, :, None]
            for i in range(3):
                out[i][y0:y1, x0:x1] = body[i]
            # every slab keeps a little of its own colour; the shader gives the rest
            out[0][y0:y1, x0:x1] *= (middle / faces[k]) ** 0.7 * (1.0 + rng.normal(0, 0.03))
    bc = out[0]
    lum = bc.mean(2, keepdims=True)
    bc = (lum + (bc - lum) * 0.8) * np.array([1.03, 1.0, 1.01], F)
    # the scan's roughness and occlusion are nearly flat on the faces: keep their detail round a sensible mean
    rough = np.clip(0.90 + (out[2][:, :, 1] - np.median(out[2][:, :, 1])) * 0.8, 0.6, 1.0)
    ao = np.clip(1.0 + (out[2][:, :, 2] - np.median(out[2][:, :, 2])) * 1.2, 0.3, 1.0)
    save("T_HC_Paving", bc, out[1], ao, rough)


# ------------------------------------------------------------------ quilting: concrete and render
def ready(name, metres, ppm):
    """A scan that wraps round, brought to ppm pixels a metre."""
    n = int(round(metres * ppm))
    s = max(4096.0 / n / 2.2, 0.35)
    return [cv2.resize(cv2.GaussianBlur(p, (0, 0), s, borderType=cv2.BORDER_REFLECT), (n, n), interpolation=cv2.INTER_AREA) for p in load(name)]


def soft(mask, sigma):
    return cv2.GaussianBlur(mask, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)


class Quilt:
    """Pieces of scans laid over one another on a tile that wraps round. Each is cut along the line where it differs least from what
    lies there (a watershed on the difference), so no piece shows, and none comes back at a regular distance."""
    K = 8                                                    # the cutting is done at an eighth of the size
    again = 0.006                                            # the price of a place that has been used, times how loud it is
    hush = 0.0                                               # the price of any loud place

    def __init__(self, scans, rng):
        self.scans, self.rng = scans, rng
        self.low = [np.dstack([cv2.resize(s[0], None, fx=1 / self.K, fy=1 / self.K, interpolation=cv2.INTER_AREA),
                               0.35 * cv2.resize(s[1], None, fx=1 / self.K, fy=1 / self.K, interpolation=cv2.INTER_AREA)]) for s in scans]
        # what stands out of a scan (a patch, a hole, a scar) must not come twice: count how often every place has been used
        self.loud = []
        for a in self.low:
            lum = a[:, :, :3].mean(2)
            d = np.abs(cv2.GaussianBlur(lum, (0, 0), 2.0) - cv2.GaussianBlur(lum, (0, 0), 24.0))
            d += 0.5 * cv2.GaussianBlur(np.abs(a - a.reshape(-1, 6).mean(0)).mean(2), (0, 0), 4.0)
            self.loud.append(d / d.mean())
        self.used = [np.zeros(a.shape[:2], F) for a in self.low]
        self.out = [np.zeros((N, N, 3), F) for _ in range(3)]
        m = N // self.K
        self.have, self.olow = np.zeros((m, m), bool), np.zeros((m, m, 6), F)

    def lay(self, y, x, h, w, edge, source=None, tries=60, among=None):
        """A piece of h x w pixels at (y, x), its outer `edge` pixels free for the cut."""
        K, m = self.K, N // self.K
        ys, xs = np.arange(y, y + h), np.arange(x, x + w)
        ly, lx = np.arange(y // K, (y + h) // K) % m, np.arange(x // K, (x + w) // K) % m
        have, old = self.have[np.ix_(ly, lx)], self.olow[np.ix_(ly, lx)]
        if source is None:
            best = None
            for _ in range(tries):
                k = int(self.rng.choice(len(self.scans), p=among))
                n = self.low[k].shape[0]
                sy, sx, mirror = int(self.rng.integers(n)), int(self.rng.integers(n)), bool(self.rng.random() < 0.5)
                pick = np.ix_((np.arange(len(ly)) + sy) % n, ((np.arange(len(lx))[::-1] if mirror else np.arange(len(lx))) + sx) % n)
                new = self.low[k][pick]
                if mirror:
                    new = new.copy()
                    new[:, :, 5] = 0.35 - new[:, :, 5]
                e = float((((new - old) ** 2).sum(2) * have).sum()) / max(int(have.sum()), 1)
                e += self.again * float((self.used[k][pick] * self.loud[k][pick] ** 2).mean()) + self.hush * float((self.loud[k][pick] ** 3).mean())
                if best is None or e < best[0]:
                    best = (e, k, sy, sx, new, mirror, pick)
            _, k, sy, sx, new, mirror, pick = best
            self.used[k][pick] += 1.0
            n = self.scans[k][0].shape[0]
            cols = np.arange(w)[::-1] if mirror else np.arange(w)
            parts = [p[np.ix_((np.arange(h) + sy * K) % n, (cols + sx * K) % n)] for p in self.scans[k]]
            if mirror:
                parts[1] = parts[1].copy()
                parts[1][:, :, 2] = 1.0 - parts[1][:, :, 2]
        else:
            parts, new = source
        d = cv2.GaussianBlur(((new - old) ** 2).sum(2), (0, 0), 1.0)
        lift = (255 * (1.0 - np.clip(d / max(float(np.percentile(d[have], 90)) if have.any() else 1.0, 1e-9), 0, 1) ** 0.5)).astype(np.uint8)
        marks = np.zeros(have.shape, np.int32)
        b = max(edge // K, 2)
        marks[b:-b, b:-b] = 1
        rim = np.ones(have.shape, bool)
        rim[2:-2, 2:-2] = False
        marks[rim & have] = 2
        if have.any():
            take = watershed(lift, marks) == 1
        else:
            take = np.ones(have.shape, bool)
        take |= ~have
        mask = cv2.resize(take.astype(F), (w, h), interpolation=cv2.INTER_LINEAR)
        fence = cv2.resize((~(rim & have)).astype(F), (w, h), interpolation=cv2.INTER_LINEAR)
        thin, wide = soft(mask, 5.0)[:, :, None], (soft(mask, 34.0) * np.minimum(soft(fence, 10.0) * 1.0, 1.0))[:, :, None]
        hx = cv2.resize((~have).astype(F), (w, h), interpolation=cv2.INTER_NEAREST)[:, :, None]
        thin, wide = np.maximum(thin, hx), np.maximum(wide, hx)
        at = np.ix_(ys % N, xs % N)
        for i in range(3):
            o = self.out[i][at]
            if i == 0:
                there = (1.0 - hx)[:, :, 0]
                lo, ln = soft(o * there[:, :, None], 26.0) / np.maximum(soft(there, 26.0), 0.02)[:, :, None], soft(parts[0], 26.0)
                o = np.where(hx > 0, parts[0], lo + (ln - lo) * wide + (o - lo) + ((parts[0] - ln) - (o - lo)) * thin)
            else:
                o = o + (parts[i] - o) * thin
            self.out[i][at] = o
        t = take[:, :, None]
        self.olow[np.ix_(ly, lx)] = old * ~t + new * t
        self.have[np.ix_(ly, lx)] = True

    def fill(self, cells, edge, among=None, tries=60):
        """The whole tile, cells x cells pieces."""
        p = N // cells
        for r in range(cells):
            for c in range(cells):
                dy, dx = (int(self.rng.integers(-p // 8, p // 8 + 1)) // self.K * self.K for _ in range(2))
                self.lay(r * p - edge + dy, c * p - edge + dx, p + 2 * edge, p + 2 * edge, edge, among=among, tries=tries)
        return self

    def calm(self, keep, times, size, edge):
        """The loudest places are what the eye would find again: a few stay, over the others comes a quiet piece."""
        m, kept = N // self.K, []
        for _ in range(times + keep):
            lum = self.olow[:, :, :3].mean(2)
            wide = np.tile(lum, (3, 3))
            d = np.abs(cv2.GaussianBlur(wide, (0, 0), 2.0) - cv2.GaussianBlur(wide, (0, 0), 24.0))
            d = cv2.GaussianBlur(d, (0, 0), 9.0)[m:2 * m, m:2 * m]
            for y, x in kept:
                gy, gx = np.ogrid[:m, :m]
                dy, dx = np.abs(gy - y), np.abs(gx - x)
                d = d * (np.minimum(dy, m - dy) ** 2 + np.minimum(dx, m - dx) ** 2 > (size / self.K * 0.7) ** 2)
            y, x = np.unravel_index(int(np.argmax(d)), d.shape)
            if len(kept) < keep:
                kept.append((y, x))
                continue
            was, self.again = self.again, 0.0
            self.hush = 0.05
            self.lay((int(y) - size // self.K // 2) * self.K, (int(x) - size // self.K // 2) * self.K, size, size, edge, tries=160)
            self.again, self.hush = was, 0.0
            kept.append((y, x))
        return self

    def same_at(self, at, half, edge):
        """Makes the strip round x = at the same as the strip round x = 0."""
        ys = np.arange(N)
        xs = np.arange(-half, half) % N
        parts = [o[np.ix_(ys, xs)].copy() for o in self.out]
        m = N // self.K
        new = self.olow[np.ix_(np.arange(m), np.arange(-half // self.K, half // self.K) % m)].copy()
        self.lay(0, at - half, N, 2 * half, edge, source=(parts, new))
        return self


def even_out(bc, sigma, strength):
    """Takes blotches wider than sigma out of a tile: seen from far they are all one sees of the repeat."""
    s = cv2.resize(bc.mean(2), (512, 512), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(np.tile(s, (3, 3)), (0, 0), sigma * 512.0 / N)
    s = cv2.resize(s[256:1280, 256:1280], (2 * N, 2 * N), interpolation=cv2.INTER_CUBIC)[N // 2:N // 2 + N, N // 2:N // 2 + N]
    return bc * (1.0 + (s.mean() / np.maximum(s, 1e-3) - 1.0) * strength)[:, :, None]


def grade(bc, mean, saturation, contrast=1.0):
    """To a mean colour (sRGB, R G B) with the scan's own variation."""
    m = bc.reshape(-1, 3).mean(0, dtype=np.float64).astype(F)       # in single precision sixteen million pixels add up wrong
    lum = (bc / m).mean(2, keepdims=True)
    hue = bc / m / np.maximum(lum, 1e-4)
    return np.array(mean[::-1], F) / 255.0 * (1.0 + (lum - 1.0) * contrast) * (1.0 + (hue - 1.0) * saturation)


def concrete():
    from skimage.segmentation import watershed as ws
    globals()["watershed"] = ws
    rng = np.random.default_rng(1968)
    ppm = N / 4.0
    q = Quilt([ready("concrete_wall_007", 2.2, ppm)], rng)
    q.fill(5, 176, tries=300).calm(5, 34, 640, 200).same_at(3 * N // 4, 320, 256)
    bc, nr, ar = q.out
    bc = grade(even_out(bc, 420.0, 0.6), (139, 136, 129), 0.6, 1.25)
    save("T_HC_Concrete", bc, nr, np.clip(ar[:, :, 2] * 1.03, 0, 1), np.clip(0.86 + (ar[:, :, 1] - ar[:, :, 1].mean()) * 0.8, 0.5, 1.0))


def plaster():
    from skimage.segmentation import watershed as ws
    globals()["watershed"] = ws
    rng = np.random.default_rng(1926)
    q = Quilt([ready("painted_plaster_wall", 2.0, N / 4.0)], rng)
    q.fill(5, 176, tries=200).same_at(3 * N // 4, 320, 256)
    bc, nr, ar = q.out
    bc = grade(even_out(bc, 420.0, 0.6), (188, 182, 170), 0.6, 1.0)
    save("T_HC_Plaster", bc, nr, np.clip(ar[:, :, 2] * 1.04, 0, 1), np.clip(0.88 + (ar[:, :, 1] - ar[:, :, 1].mean()) * 0.8, 0.5, 1.0))


def asphalt():
    d, nr, ar = load("asphalt_04")
    bc = grade(even_out(d, 500.0, 0.5), (92, 91, 90), 0.5, 1.25)
    save("T_HC_Asphalt", bc, nr, np.clip(ar[:, :, 2] * 1.03, 0, 1), np.clip(0.92 + (ar[:, :, 1] - ar[:, :, 1].mean()) * 0.8, 0.78, 1.0))


def steelpaint():
    """Thick old gloss on street iron: the paint's own runs, blisters and scratches from two scans, brought to one dark green-grey (the
    materials that want black or a door's colour tint it); here and there a chip down to grey primer with a little rust at its foot."""
    from skimage.segmentation import watershed as ws
    globals()["watershed"] = ws
    rng = np.random.default_rng(1974)
    ppm, scans = N / 4.0, []
    for name, metres, gain in (("green_metal_rust", 1.0, 1.0), ("blue_metal_plate", 2.5, 0.7)):
        d, nr, ar = ready(name, metres, ppm)
        mid = np.median(d.reshape(-1, 3), 0)
        rel = d / mid
        lum = rel.mean(2, keepdims=True)
        rel = lum + (rel - lum) * 0.30                                       # rust stays a brown hint, not an orange flag
        ro = ar[:, :, 1] - np.median(ar[:, :, 1])
        ao = np.clip(ar[:, :, 2] / np.median(ar[:, :, 2]), 0.0, 1.0)
        n2 = 0.5 + (nr - 0.5) * np.array([1.0, gain, gain], F)
        scans.append([0.25 * (1.0 + (rel - 1.0) * gain), n2, np.dstack([np.zeros_like(ro), 0.5 + ro * gain, ao])])
    q = Quilt(scans, rng)
    q.hush = 0.0012
    q.again = 0.0009
    q.fill(6, 152, among=[0.7, 0.3], tries=160).calm(9, 22, 420, 130)
    bc, nr, ar = q.out
    bc = even_out(bc, 260.0, 0.8) * 4.0
    bc *= (1.0 + 0.055 * noise(rng, N, 240) + 0.03 * noise(rng, N, 60))[:, :, None]            # the sun has bleached it unevenly
    # chips: angular scraps in a few clusters, grey primer, a dark rim, a small brown foot below
    where = step(noise(rng, N, 120), 1.0, 1.9)
    a = cv2.GaussianBlur(np.tile(rng.standard_normal((1024, 1024)).astype(F), (3, 3)), (0, 0), 1.7)[1024:2048, 1024:2048]
    a = cv2.resize(a / a.std(), (N, N), interpolation=cv2.INTER_CUBIC)
    edge = cv2.GaussianBlur(np.tile(rng.standard_normal((N // 2, N // 2)).astype(F), (2, 2)), (0, 0), 1.6, borderType=cv2.BORDER_REFLECT)
    a = a + 0.55 * edge / edge.std()                                       # torn, not round
    chip = step(a + 1.2 * where, 4.05, 4.3)
    rim = np.clip(cv2.GaussianBlur(chip, (0, 0), 3.0) * 2.2, 0, 1) * (1 - chip)
    foot = np.clip(cv2.GaussianBlur(np.roll(chip, 9, 0), (0, 0), sigmaX=3.0, sigmaY=11.0) * 1.6, 0, 1) * (1 - chip)
    paint = grade(np.clip(bc, 0.2, 2.5), (47, 52, 49), 0.9, 1.0)
    paint = paint * (1 - 0.35 * rim[:, :, None])
    paint = paint + (np.array([34, 44, 62], F) / 255.0 * 1.15 - paint) * (0.55 * foot)[:, :, None]          # B G R: dull brown
    primer = np.array([76, 80, 79], F) / 255.0 * (0.9 + 0.04 * a[:, :, None])
    bc = paint + (primer - paint) * chip[:, :, None]
    h = -cv2.GaussianBlur(chip, (0, 0), 1.2)
    nr = nr.copy()
    nr[:, :, 2] += np.clip((np.roll(h, 1, 1) - np.roll(h, -1, 1)) * 0.45, -0.3, 0.3)
    nr[:, :, 1] += np.clip((np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 0.45, -0.3, 0.3)
    rough = np.clip(0.50 + (ar[:, :, 1] - 0.5) * 0.9 + 0.32 * chip + 0.3 * foot, 0.25, 0.95)
    save("T_HC_SteelPaint", bc, nr, np.clip(ar[:, :, 2], 0, 1), rough)
    print("chips", float(chip.mean().round(4)))


def slates():
    """T_HC_SlateFace: 8 x 8 different slates of roof_slates_03, each cut out of its course a finger's breadth inside its edges and pulled to a
    square cell of 256 pixels. M_City_Slate (td_ue_roofs.py) lays them in its own courses and draws the edges, the moss and the soot."""
    d, nr, ar = load("roof_slates_03")
    g = d.mean(2)
    prof = cv2.GaussianBlur((g - cv2.blur(g, (1, 61))).mean(1).reshape(-1, 1), (1, 9), 0).ravel()
    rows, y = [], 260.0                                                    # the dark line under every course's tails, 141 pixels apart
    while y < N - 30:
        a = int(max(0, y - 25))
        rows.append(a + int(np.argmin(prof[a:int(min(N, y + 25))])))
        y = rows[-1] + 141.0
    cells = []
    for r0, r1 in zip(rows, rows[1:]):
        # a joint tips the normal one way and back within a few pixels, all the way down the course
        tip = np.abs(nr[r0 + 26:r1 - 14, :, 2] - 0.5)
        line = cv2.GaussianBlur((tip - cv2.blur(tip, (81, 1))).mean(0).reshape(1, -1), (9, 1), 0).ravel()
        line += 0.8 * cv2.GaussianBlur((cv2.blur(g[r0 + 26:r1 - 14], (61, 1)) - g[r0 + 26:r1 - 14]).mean(0).reshape(1, -1), (7, 1), 0).ravel()
        cuts = [x for x in range(12, N - 12) if line[x] > 0.030 and line[x] == line[max(0, x - 70):x + 71].max()]
        for x0, x1 in zip(cuts, cuts[1:]):
            if 165 < x1 - x0 < 275:                                            # one slate, not two of which the joint was missed
                cells.append((r0 + 12, r1 - 10, x0 + 11, x1 - 11))
    lum = np.array([g[a:b, c:e].mean() for a, b, c, e in cells])
    mid = float(np.median(lum))
    rng = np.random.default_rng(64)
    # the plain dark ones and the bleached or stained ones as the roof has them, but not the few with a bird on them
    ok = [i for i in range(len(cells)) if 0.72 < lum[i] / mid < 1.65 and g[cells[i][0]:cells[i][1], cells[i][2]:cells[i][3]].max() < mid * 4.2]
    pick = rng.permutation(ok)[:64]
    c, n = 256, 2048
    out = [np.zeros((n, n, 3), F) for _ in range(3)]
    for k, i in enumerate(pick):
        a, b, x0, x1 = cells[i]
        for q, src in zip(out, (d, nr, ar)):
            q[(k // 8) * c:(k // 8 + 1) * c, (k % 8) * c:(k % 8 + 1) * c] = cv2.resize(src[a:b, x0:x1], (c, c), interpolation=cv2.INTER_AREA)
    bc = np.clip(out[0] / d.reshape(-1, 3).mean(0) * 0.30, 0, 1)                 # mean 0.30 linear; the material divides it out again
    nn = out[1] - (out[1].reshape(-1, 3).mean(0) - np.array([1.0, 0.5, 0.5], F)) * np.array([0, 1, 1], F)
    print("slates found", len(cells), "used", len(pick), "courses", len(rows))
    save("T_HC_SlateFace", bc, nn, np.clip(out[2][:, :, 2], 0, 1), np.clip(out[2][:, :, 1], 0, 1))


def to_linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(F)


def to_srgb(a):
    a = np.clip(a, 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1.0 / 2.4) - 0.055).astype(F)


def wrap_blur(a, sigma):
    r = int(sigma * 3) + 1
    return cv2.GaussianBlur(cv2.copyMakeBorder(a, r, r, r, r, cv2.BORDER_WRAP), (0, 0), sigma)[r:-r, r:-r]


def ranked(a):
    """The same picture with its values spread evenly over 0..1: how much of it is darker than here."""
    q = np.percentile(a[::4, ::4], np.linspace(0, 100, 65))
    return np.interp(a, q, np.linspace(0, 1, 65)).astype(F)


def relief(nr):
    """The height a tiling normal map (blue green red order, DirectX) was made from, spread over 0..1."""
    nz = np.maximum(nr[:, :, 0] * 2 - 1, 0.15)
    p, q = -(nr[:, :, 2] * 2 - 1) / nz, -(nr[:, :, 1] * 2 - 1) / nz                 # slopes along x and down the picture (green points down in DirectX)
    n = p.shape[0]
    kx, ky = np.fft.rfftfreq(n)[None, :] * 2 * np.pi, np.fft.fftfreq(n)[:, None] * 2 * np.pi
    k2 = kx ** 2 + ky ** 2
    k2[0, 0] = 1.0
    h = np.fft.irfft2((-1j * kx * np.fft.rfft2(p) - 1j * ky * np.fft.rfft2(q)) / k2, s=(n, n)).astype(F)
    return ranked(h)


def ramp(t, stops):
    """Colours (linear R G B at each step) along t, handed back in OpenCV's order."""
    x = [s[0] for s in stops]
    return np.dstack([np.interp(t, x, [s[1][c] for s in stops]) for c in (2, 1, 0)]).astype(F)


def turf():
    rng = np.random.default_rng(71)
    n = 2048
    weight = np.array([0.07, 0.72, 0.21], F)

    def half(name):
        return [cv2.imread(os.path.join(SRC, "%s_%s_4k.jpg" % (name, k)), cv2.IMREAD_REDUCED_COLOR_2).astype(F) / 255.0 for k in ("diff", "nor_dx", "arm")]
    # the matted grass: how light a blade is in the scan says how far up it lies
    d, nr, ar = half("withered_grass")
    c = to_linear(d)
    lum = c @ weight
    low = wrap_blur(lum, 70.0)
    t = ranked(lum / (0.86 * low + 0.14 * lum.mean()))
    red = c[:, :, 2] / (c[:, :, 1] + 1e-3)
    tint = (cv2.GaussianBlur(red, (0, 0), 1.5) - float(np.median(red))) / 0.10
    green = ramp(t, ((0.0, (0.009, 0.010, 0.006)), (0.22, (0.027, 0.030, 0.010)), (0.55, (0.057, 0.066, 0.019)), (0.82, (0.096, 0.100, 0.031)), (1.0, (0.190, 0.165, 0.068))))
    straw = ramp(t, ((0.0, (0.013, 0.011, 0.007)), (0.22, (0.040, 0.035, 0.017)), (0.55, (0.092, 0.081, 0.036)), (0.82, (0.150, 0.129, 0.060)), (1.0, (0.250, 0.212, 0.112))))
    share = np.clip(0.20 + 0.16 * noise(rng, n, 210.0) + 0.10 * noise(rng, n, 45.0) + 0.14 * np.clip(tint, -1.5, 1.5), 0.0, 0.85)[:, :, None]
    bc = green + (straw - green) * share
    bare = step(low, float(np.percentile(low, 7)), float(np.percentile(low, 0.5)))[:, :, None]                  # where the scan shows the ground
    bc = bc + (bc * np.array([0.84, 0.82, 0.97], F) - bc) * bare
    leaf = (step(cv2.GaussianBlur(red, (0, 0), 1.2), 1.62, 1.85) * step(lum, 0.05, 0.10))[:, :, None]
    bc = bc + (c * np.array([0.13, 0.20, 0.215], F) - bc) * leaf
    save("T_HC_TurfA", to_srgb(bc), nr, ar[:, :, 2] ** 0.8, ar[:, :, 1], 0.6 * t + 0.4 * relief(nr))
    # the lawn that is half clover, moss and last autumn's leaves
    d, nr, ar = half("leafy_grass")
    c = to_linear(d)
    lum = c @ weight
    red = cv2.GaussianBlur(c[:, :, 2] / (c[:, :, 1] + 1e-3), (0, 0), 1.0)
    dead = step(red, 1.15, 1.70)[:, :, None]
    lo = lum[:, :, None]
    dull = lo + (c - lo) * 0.72
    grass = dull * np.array([0.175, 0.250, 0.222], F)
    grass = grass + (lo * np.array([0.040, 0.100, 0.115], F) * 2.1 - grass) * step(lum, 0.32, 0.62)[:, :, None] * 0.45                # the tips yellow, not neon
    rotten = dull * np.array([0.150, 0.215, 0.208], F)
    bc = grass + (rotten - grass) * dead
    bc = bc * (np.clip(ar[:, :, 2:3], 0.0, 1.0) * 0.55 + 0.55)
    save("T_HC_TurfB", to_srgb(bc), nr, ar[:, :, 2] ** 0.8, np.clip(ar[:, :, 1] + 0.10, 0, 1), 0.5 * ranked(lum) + 0.5 * relief(nr))
    # the mud where everybody cuts the corner
    d, nr, ar = half("brown_mud_03")
    c = to_linear(d)
    c = c / c.reshape(-1, 3).mean(0) * np.array([0.037, 0.054, 0.069], F)
    save("T_HC_Mud", to_srgb(c), nr, ar[:, :, 2], ar[:, :, 1], relief(nr))


for w in WHAT:
    globals()[w]()
