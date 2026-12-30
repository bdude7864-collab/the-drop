"""THE DROP - a small software renderer to judge Ana's shapes in seconds, without a graphics card: smooth shading, one lamp at the
camera with a shadow, a faint sky light. room() is her place in flat 2A: floor, west wall, heating pipe, the wardrobe over her legs."""
import math
import numpy as np
import struct
import zlib


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def vnormals(V, F):
    n = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(n, F[:, k], fn)
    return unit(n)


def cam(eye, at, up=(0, 0, 1), fov=50, w=800, h=540):
    eye, at = np.array(eye, float), np.array(at, float)
    f = unit(at - eye); r = unit(np.cross(f, up)); u = np.cross(r, f)
    return dict(eye=eye, R=np.stack([r, u, f]), k=(w / 2) / math.tan(math.radians(fov) / 2), w=w, h=h)


def project(c, P):
    q = (P - c["eye"]) @ c["R"].T
    z = np.maximum(q[:, 2], 1e-4)
    return np.stack([q[:, 0] / z * c["k"] + c["w"] / 2, -q[:, 1] / z * c["k"] + c["h"] / 2], 1), q[:, 2]


def raster(c, V, F, near=0.05):
    """face id, barycentrics and depth of every pixel."""
    w, h = c["w"], c["h"]
    xy, z = project(c, V)
    T = xy[F]; Z = z[F]
    ok = (Z.min(1) > near) & (T[:, :, 0].max(1) >= 0) & (T[:, :, 0].min(1) < w) & (T[:, :, 1].max(1) >= 0) & (T[:, :, 1].min(1) < h)
    fid = np.nonzero(ok)[0]
    T, Z = T[fid], Z[fid]
    x0 = np.clip(np.floor(T[:, :, 0].min(1)), 0, w - 1).astype(int); x1 = np.clip(np.ceil(T[:, :, 0].max(1)), 0, w - 1).astype(int)
    y0 = np.clip(np.floor(T[:, :, 1].min(1)), 0, h - 1).astype(int); y1 = np.clip(np.ceil(T[:, :, 1].max(1)), 0, h - 1).astype(int)
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    den = (T[:, 1, 1] - T[:, 2, 1]) * (T[:, 0, 0] - T[:, 2, 0]) + (T[:, 2, 0] - T[:, 1, 0]) * (T[:, 0, 1] - T[:, 2, 1])
    good = np.abs(den) > 1e-9
    fid, T, Z, x0, y0, bw, bh, den = (a[good] for a in (fid, T, Z, x0, y0, bw, bh, den))
    depth = np.full(w * h, np.inf); face = np.full(w * h, -1); bar = np.zeros((w * h, 2))
    n = bw * bh
    order = np.argsort(n)
    lim = 3_000_000
    i = 0
    while i < len(order):
        s = np.cumsum(n[order[i:i + 400000]])
        m = max(1, int(np.searchsorted(s, lim)))
        sel = order[i:i + m]; i += m
        cnt = n[sel]; rep = np.repeat(np.arange(len(sel)), cnt)
        off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        k = sel[rep]
        px = x0[k] + off % bw[k]; py = y0[k] + off // bw[k]
        X, Y = px + 0.5, py + 0.5
        a = ((T[k, 1, 1] - T[k, 2, 1]) * (X - T[k, 2, 0]) + (T[k, 2, 0] - T[k, 1, 0]) * (Y - T[k, 2, 1])) / den[k]
        b = ((T[k, 2, 1] - T[k, 0, 1]) * (X - T[k, 2, 0]) + (T[k, 0, 0] - T[k, 2, 0]) * (Y - T[k, 2, 1])) / den[k]
        g = 1 - a - b
        ins = (a >= -1e-6) & (b >= -1e-6) & (g >= -1e-6)
        k, px, py, a, b, g = k[ins], px[ins], py[ins], a[ins], b[ins], g[ins]
        iz = a / Z[k, 0] + b / Z[k, 1] + g / Z[k, 2]
        d = 1 / iz
        pid = py * w + px
        o = np.lexsort((d, pid)); pid, d, k, a, b = pid[o], d[o], k[o], a[o], b[o]
        first = np.ones(len(pid), bool); first[1:] = pid[1:] != pid[:-1]
        pid, d, k, a, b = pid[first], d[first], k[first], a[first], b[first]
        better = d < depth[pid]
        pid, d, k, a, b = pid[better], d[better], k[better], a[better], b[better]
        depth[pid] = d; face[pid] = fid[k]
        iz0, iz1 = a / Z[k, 0], b / Z[k, 1]
        bar[pid] = np.stack([iz0 * d, iz1 * d], 1)
    return face.reshape(h, w), bar.reshape(h, w, 2), depth.reshape(h, w)


def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    v = np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    f = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
    return v, f


def grid_box(lo, hi, n=24):
    v, f = box(lo, hi)
    for _ in range(3):
        a, b, c = f[:, 0], f[:, 1], f[:, 2]
        m = len(v)
        v = np.concatenate([v, (v[a] + v[b]) / 2, (v[b] + v[c]) / 2, (v[c] + v[a]) / 2])
        k = np.arange(len(f)); ab, bc, ca = m + k, m + len(f) + k, m + 2 * len(f) + k
        f = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
    return v, f


def room(ward=True, pipe=True):
    out = [("floor", *grid_box((-1.6, -1.6, -0.03), (1.6, 0.31, 0.0)), (0.30, 0.24, 0.18), True), ("wall", *grid_box((-1.6, 0.307, 0), (1.6, 0.33, 1.4)), (0.42, 0.44, 0.46), True)]
    if pipe:
        t = np.linspace(0, 2 * math.pi, 17)[:-1]; xs = np.linspace(-1.6, 1.6, 33)
        v = np.array([[x, 0.272 + 0.014 * math.cos(a), 0.2 + 0.014 * math.sin(a)] for x in xs for a in t])
        f = []
        for i in range(32):
            for j in range(16):
                a, b = i * 16 + j, i * 16 + (j + 1) % 16
                f += [(a, a + 16, b), (b, a + 16, b + 16)]
        out.append(("pipe", v, np.array(f), (0.62, 0.6, 0.52), False))
    if ward:
        v, f = grid_box((0.2, -1.58, 0.0), (1.0, 0.30, 0.545))
        v[:, 2] += 0.006 + (1.58 + v[:, 1]) * 0.0752
        out.append(("ward", v, f, (0.38, 0.3, 0.2), True))
    return out


def render(parts, c, lamp_off=(0, 0, 0.13), amb=0.10, power=1.0, fog=0.0, bg=(0.02, 0.02, 0.025), shadow=True, flat=()):
    """parts: (name, V, F, colour or per-vertex colours, flat?)"""
    Vs, Fs, Cs, Ns, base = [], [], [], [], 0
    for p in parts:
        name, V, F, col = p[:4]
        fl = len(p) > 4 and p[4]
        V = np.asarray(V, float); F = np.asarray(F)
        if fl:
            V2 = V[F].reshape(-1, 3); F2 = np.arange(len(V2)).reshape(-1, 3)
            N = np.repeat(unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])), 3, 0)
            C = np.tile(np.array(col, float), (len(V2), 1)) if np.ndim(col) == 1 else np.asarray(col)[F].reshape(-1, 3)
            V, F = V2, F2
        else:
            N = vnormals(V, F)
            C = np.tile(np.array(col, float), (len(V), 1)) if np.ndim(col) == 1 else np.asarray(col, float)
        Vs.append(V); Fs.append(F + base); Cs.append(C); Ns.append(N); base += len(V)
    V, F, C, N = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Cs), np.concatenate(Ns)
    face, bar, depth = raster(c, V, F)
    hit = face >= 0
    f = F[face[hit]]; b = bar[hit]; w = np.stack([b[:, 0], b[:, 1], 1 - b.sum(1)], 1)
    P = np.einsum("nij,ni->nj", V[f], w); Nn = unit(np.einsum("nij,ni->nj", N[f], w)); Cc = np.einsum("nij,ni->nj", C[f], w)
    view = unit(c["eye"] - P)
    flip = np.sum(Nn * view, 1) < 0
    gn = unit(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]))
    back = np.sum(gn * view, 1) < 0
    Nn[back] = -Nn[back]
    L = c["eye"] + np.array(lamp_off)
    d = L - P; dist = np.linalg.norm(d, axis=1); d = d / dist[:, None]
    ndl = np.clip(np.sum(Nn * d, 1), 0, 1)
    sh = np.ones(len(P))
    if shadow:
        lc = dict(c); lc = cam(L, c["eye"] + c["R"][2] * 1.0, fov=100, w=1400, h=1400)
        _, _, sd = raster(lc, V, F)
        xy, z = project(lc, P + Nn * 0.004)
        blur = 0
        for dx, dy in ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)):
            xi = np.clip((xy[:, 0] + dx).astype(int), 0, 1399); yi = np.clip((xy[:, 1] + dy).astype(int), 0, 1399)
            blur = blur + (z - 0.006 < sd[yi, xi])
        sh = blur / 5.0
    half = unit(d + view)
    spec = 0.05 * np.clip(np.sum(Nn * half, 1), 0, 1) ** 24
    cone = np.clip(np.sum(-d * c["R"][2], 1), 0, 1) ** 3
    E = power * ndl * sh * cone / np.maximum(dist, 0.3) ** 2
    A = amb * (0.6 + 0.4 * Nn[:, 2]) * (0.55 + 0.45 * np.clip(np.sum(Nn * view, 1), 0, 1))
    col = Cc * (E + A)[:, None] + (spec * sh * power / np.maximum(dist, 0.3) ** 2)[:, None]
    img = np.zeros((c["h"], c["w"], 3)) + np.array(bg)
    img[hit] = col
    img = 1 - np.exp(-img * 2.2)
    return (np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1]


def save_png(img, path):
    """img: height x width x 3, blue first, as render() gives it."""
    h, w, _ = img.shape
    raw = b"".join(b"\0" + row.tobytes() for row in img[:, :, ::-1])
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def sheet(imgs, cols):
    h, w = max(i.shape[0] for i in imgs), max(i.shape[1] for i in imgs)
    out = np.zeros((h * ((len(imgs) + cols - 1) // cols), w * cols, 3), np.uint8)
    for k, i in enumerate(imgs):
        y, x = k // cols * h, k % cols * w
        out[y:y + i.shape[0], x:x + i.shape[1]] = i
    return out
