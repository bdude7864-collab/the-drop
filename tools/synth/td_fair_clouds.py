"""THE DROP - the fair-weather clouds of the day level's sky dome, made here from nothing but noise.

    python3 tools/synth/td_fair_clouds.py export/weather          (needs numpy, pillow and clang++ or g++; three minutes on two cores)

T_TD_FairClouds.png  4096 x 1024, RGBA, linear. Heaped cloud from 1150 m up, marched once for every point of the horizon through a cloud field
                     60 km wide, over a curved earth. u: the bearing from +x, v: the elevation, 80 degrees * (1 - v) ^ 1.9, finer near
                     the ground. RGB: the square root of how much sunlight reaches the eye from there, with the sun 40 degrees up at the
                     bearings 0, 120 and 240 degrees. A: how much of the sky is hidden.
T_TD_Cirrus.png      2048 x 2048, grey, tiles. Threads of falling ice drawn out along a slowly turning wind, 52 km by 39 km to the tile.
unreal/Python/td_ue_sky_overcast.py lays both over the clear sky. SEED and COVER below choose another sky: at 0.425 and seed 23 there is a
broken bank low over the roofs whichever way a street runs.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

SEED, COVER, SUN = 23, 0.425, 40
HEAPS = r"""
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <thread>
#include <algorithm>
#include <cstdint>
typedef float f;
static inline f fr(f x) { return x - floorf(x); }
static inline f cl(f x, f a = 0, f b = 1) { return x < a ? a : (x > b ? b : x); }
static inline f mix(f a, f b, f t) { return a + (b - a) * t; }
static inline f ss(f a, f b, f x) { f t = cl((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static inline f remap(f x, f a, f b, f c, f d) { return c + (x - a) / (b - a) * (d - c); }
static inline uint32_t ih(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static inline f h3(int x, int y, int z, int s) { return ih((uint32_t)x * 73856093u ^ (uint32_t)y * 19349663u ^ (uint32_t)z * 83492791u ^ (uint32_t)s * 2654435761u) * (1.0f / 4294967296.0f); }
static inline int md(int a, int n) { a %= n; return a < 0 ? a + n : a; }
// tiling value and cell noise, baked into volumes
static f vnoise(f x, f y, f z, int n, int s)
{
    int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); f a = x - X, b = y - Y, c = z - Z; a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10); c = c * c * c * (c * (c * 6 - 15) + 10);
    auto H = [&](int i, int j, int k) { return h3(md(X + i, n), md(Y + j, n), md(Z + k, n), s); };
    return mix(mix(mix(H(0,0,0), H(1,0,0), a), mix(H(0,1,0), H(1,1,0), a), b), mix(mix(H(0,0,1), H(1,0,1), a), mix(H(0,1,1), H(1,1,1), a), b), c);
}
static f worley(f x, f y, f z, int n, int s)
{
    int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); f m = 9;
    for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++)
    {
        int a = md(X + i, n), b = md(Y + j, n), c = md(Z + k, n); f dx = X + i + h3(a, b, c, s) - x, dy = Y + j + h3(a, b, c, s + 1) - y, dz = Z + k + h3(a, b, c, s + 2) - z; m = std::min(m, dx * dx + dy * dy + dz * dz);
    }
    return 1 - cl(sqrtf(m));
}
struct Vol { int n; std::vector<f> d; f at(f x, f y, f z) const { x = fr(x) * n; y = fr(y) * n; z = fr(z) * n; int X = (int)x, Y = (int)y, Z = (int)z; f a = x - X, b = y - Y, c = z - Z; int X1 = (X + 1) % n, Y1 = (Y + 1) % n, Z1 = (Z + 1) % n; X %= n; Y %= n; Z %= n;
    auto D = [&](int i, int j, int k) { return d[((size_t)k * n + j) * n + i]; };
    return mix(mix(mix(D(X,Y,Z), D(X1,Y,Z), a), mix(D(X,Y1,Z), D(X1,Y1,Z), a), b), mix(mix(D(X,Y,Z1), D(X1,Y,Z1), a), mix(D(X,Y1,Z1), D(X1,Y1,Z1), a), b), c); } };
static Vol base, det;
template <class F> static void par(int n, F fn) { int T = std::max(1u, std::thread::hardware_concurrency()); std::vector<std::thread> t; for (int k = 0; k < T; k++) t.emplace_back([=] { for (int i = k; i < n; i += T) fn(i); }); for (auto& x : t) x.join(); }
static void volumes()
{
    int n = 128; base.n = n; base.d.resize((size_t)n * n * n);
    par(n, [&](int k) { for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { f x = (f)i / n, y = (f)j / n, z = (f)k / n;
        f p = 0, a = 0.5f, w = 0; int q = 4; for (int o = 0; o < 5; o++) { p += a * vnoise(x * q, y * q, z * q, q, 11 + o); w += a; a *= 0.5f; q *= 2; } p /= w;
        f c = 0.625f * worley(x * 4, y * 4, z * 4, 4, 31) + 0.25f * worley(x * 8, y * 8, z * 8, 8, 41) + 0.125f * worley(x * 16, y * 16, z * 16, 16, 51);
        base.d[((size_t)k * n + j) * n + i] = cl(remap(p, 0, 1, c * 0.55f + 0.0f, 1)); } });
    n = 64; det.n = n; det.d.resize((size_t)n * n * n);
    par(n, [&](int k) { for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { f x = (f)i / n, y = (f)j / n, z = (f)k / n;
        det.d[((size_t)k * n + j) * n + i] = 0.55f * worley(x * 4, y * 4, z * 4, 4, 61) + 0.30f * worley(x * 8, y * 8, z * 8, 8, 71) + 0.15f * worley(x * 16, y * 16, z * 16, 16, 81); } });
}
static f n2(f x, f y, int s) { f v = 0, a = 0.5f, w = 0; for (int o = 0; o < 4; o++) { int X = (int)floorf(x), Y = (int)floorf(y); f p = x - X, q = y - Y; p = p * p * (3 - 2 * p); q = q * q * (3 - 2 * q); v += a * mix(mix(h3(X, Y, o, s), h3(X + 1, Y, o, s), p), mix(h3(X, Y + 1, o, s), h3(X + 1, Y + 1, o, s), p), q); w += a; a *= 0.5f; x = x * 2.03f + 17.1f; y = y * 2.03f + 5.7f; } return v / w; }
static const f B0 = 1150, TOP = 2900; static f COV = 0.455f; static int SEED = 5;
// how much cloud the sky wants over (x, y): fields of heaps with gaps between them, more of them to one side
static f cover(f x, f y)
{
    f big = n2(x / 17000.f + 3.1f, y / 17000.f + 9.2f, SEED), mid = n2(x / 4300.f + 1.7f, y / 4300.f, SEED + 1), cell = n2(x / 1500.f, y / 1500.f + 4.4f, SEED + 2);
    f r = sqrtf(x * x + y * y), near = expf(-(r - 5200.f) * (r - 5200.f) / (2 * 3000.f * 3000.f)); return cl((0.30f * big + 0.40f * mid + 0.30f * cell - COV + 0.035f * near - 0.10f * expf(-r / 1300.f)) * 4.2f);
}
static f dens(f x, f y, f z, f c, bool fine)
{
    if (z < B0 || z > TOP || c <= 0.01f) return 0;
    f tall = 230 + 1350 * c * c, h = (z - B0) / tall; if (h > 1.05f) return 0;
    f g = ss(0.0f, 0.10f, h) * (1 - ss(0.45f, 1.05f, h)) ;                                         // flat below, rounded above
    f b = base.at(x / 4700.f, y / 4700.f, z / 3300.f) * 0.55f + base.at(x / 1900.f + 0.3f, y / 1900.f, z / 1500.f) * 0.45f;
    f d = cl(remap(b * (0.55f + 0.45f * g), 1 - 0.78f * c * (0.35f + 0.65f * g), 1, 0, 1)) * g;
    if (d <= 0) return 0;
    if (fine) { f e = det.at(x / 700.f, y / 700.f, z / 700.f) * 0.55f + det.at(x / 260.f, y / 260.f, z / 260.f) * 0.30f + det.at(x / 95.f, y / 95.f, z / 95.f) * 0.15f; e = mix(1 - e, e, cl(h * 5)); d = cl(remap(d, e * 0.52f * (1 - 0.6f * d), 1, 0, 1)); }
    return cl(d * 1.9f);
}
int main(int argc, char** argv)
{
    int W = atoi(argv[1]), H = atoi(argv[2]); f sunEl = atof(argv[3]) * M_PI / 180; const char* out = argv[4]; int steps = argc > 5 ? atoi(argv[5]) : 90; int SS = argc > 6 ? atoi(argv[6]) : 1; if (argc > 7) COV = atof(argv[7]); if (argc > 8) SEED = atoi(argv[8]);
    volumes(); std::vector<f> im((size_t)W * H * 4, 0.f); const f R = 6371000.f, sig = 0.055f;
    f S[3][3]; for (int i = 0; i < 3; i++) { f a = i * 2.0943951f; S[i][0] = cosf(a) * cosf(sunEl); S[i][1] = sinf(a) * cosf(sunEl); S[i][2] = sinf(sunEl); }
    par(W, [&](int px) { for (int py = 0; py < H; py++) for (int q = 0; q < SS * SS; q++)
    {
        f az = (px + (q % SS + 0.5f) / SS) / W * 6.2831853f, v = 1 - (py + (q / SS + 0.5f) / SS) / H; f el = 80.f * powf(v, 1.9f) * M_PI / 180 + 0.002f; f ce = cosf(el), se = sinf(el), dx = cosf(az) * ce, dy = sinf(az) * ce;
        auto at = [&](f h) { return (-se + sqrtf(se * se + 2 * h / R)) * R; };                      // where the ray, over the curved ground, is h up
        f t0 = at(B0), t1 = at(TOP); if (t0 > 110000) continue; t1 = std::min(t1, t0 + 42000.f); f tr = 1, L[3] = {0, 0, 0}; f seg = (t1 - t0) / steps; f t = t0 + seg * h3(px, py, 3 + q, 9);
        f fineStep = std::min(seg, 70.f + t0 * 0.006f); int guard = 0; bool in = false; (void)in;
        while (t < t1 && tr > 0.012f && guard++ < 900)
        {
            f x = dx * t, y = dy * t, z = se * t + t * t / (2 * R); f c = cover(x, y); f d = dens(x, y, z, c, true);
            if (d <= 0) { t += (c <= 0.01f ? seg : std::max(fineStep, seg * 0.45f)); continue; }
            f st = fineStep, a = 1 - expf(-d * sig * st);
            for (int s = 0; s < 3; s++)
            {
                f od = 0, len = 0; const f ds[6] = {40, 60, 100, 170, 300, 520}; for (int k = 0; k < 6; k++) { len += ds[k] * 0.5f; f X = x + S[s][0] * len, Y = y + S[s][1] * len, Z = z + S[s][2] * len; len += ds[k] * 0.5f; if (Z > TOP) break; od += dens(X, Y, Z, cover(X, Y), k < 3) * ds[k]; }
                od *= sig; f ms = 0.52f * expf(-od) + 0.30f * expf(-od * 0.34f) + 0.18f * expf(-od * 0.10f); f powder = 1 - 0.55f * expf(-d * sig * 90.f); L[s] += tr * a * ms * mix(powder, 1.f, cl(od * 0.4f)); }
            tr *= 1 - a; t += st;
        }
        f A = 1 - tr; f* o = &im[((size_t)py * W + px) * 4]; for (int s = 0; s < 3; s++) o[s] += L[s] / (SS * SS); o[3] += A / (SS * SS);
    } });
    for (size_t i = 0; i < im.size(); i += 4) if (im[i + 3] > 1e-4f) for (int s = 0; s < 3; s++) im[i + s] /= im[i + 3];
    FILE* fo = fopen(out, "wb"); fwrite(im.data(), 4, im.size(), fo); fclose(fo);
}
"""
ICE = r"""
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <thread>
#include <algorithm>
#include <cstdint>
typedef float f;
static inline uint32_t ih(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static inline f h2(int x, int y, int s) { return ih((uint32_t)x * 73856093u ^ (uint32_t)y * 19349663u ^ (uint32_t)s * 2654435761u) * (1.0f / 4294967296.0f); }
static inline int md(int a, int n) { a %= n; return a < 0 ? a + n : a; }
static f vn(f x, f y, int n, int s) { int X = (int)floorf(x), Y = (int)floorf(y); f p = x - X, q = y - Y; p = p * p * (3 - 2 * p); q = q * q * (3 - 2 * q); auto H = [&](int i, int j) { return h2(md(X + i, n), md(Y + j, n), s); }; f a = H(0,0) + (H(1,0) - H(0,0)) * p, b = H(0,1) + (H(1,1) - H(0,1)) * p; return a + (b - a) * q; }
static f fb(f u, f v, int q, int o, int s) { f r = 0, a = 0.5f, w = 0; for (int i = 0; i < o; i++) { r += a * vn(u * q, v * q, q, s + i); w += a; a *= 0.55f; q *= 2; } return r / w; }
template <class F> static void par(int n, F fn) { int T = std::max(1u, std::thread::hardware_concurrency()); std::vector<std::thread> t; for (int k = 0; k < T; k++) t.emplace_back([=] { for (int i = k; i < n; i += T) fn(i); }); for (auto& x : t) x.join(); }
int main(int argc, char** argv)
{
    int N = atoi(argv[1]); std::vector<f> src((size_t)N * N), out((size_t)N * N);
    par(N, [&](int y) { for (int x = 0; x < N; x++) { f u = (x + 0.5f) / N, v = (y + 0.5f) / N; f p = fb(u, v, 4, 5, 3), p2 = fb(u, v, 13, 3, 13); f seed = 0.45f * fb(u, v, 40, 3, 21) + 0.55f * fb(u, v, 170, 3, 27); src[(size_t)y * N + x] = powf(std::max(0.f, seed - 0.40f) * 3.4f, 1.6f) * std::max(0.f, std::min(1.f, (p * 0.72f + p2 * 0.28f - 0.43f) * 4.6f)); } });
    auto S = [&](f x, f y) { x -= floorf(x / N) * N; y -= floorf(y / N) * N; int X = (int)x, Y = (int)y; f a = x - X, b = y - Y; int X1 = (X + 1) % N, Y1 = (Y + 1) % N; X %= N; Y %= N; return (src[(size_t)Y * N + X] * (1 - a) + src[(size_t)Y * N + X1] * a) * (1 - b) + (src[(size_t)Y1 * N + X] * (1 - a) + src[(size_t)Y1 * N + X1] * a) * b; };
    int L = (int)(N * 0.24f);
    par(N, [&](int y) { for (int x = 0; x < N; x++)
    {
        f X = x + 0.5f, Y = y + 0.5f, sum = 0, w = 0; f u0 = X / N, v0 = Y / N; f len = L * (0.35f + 1.1f * fb(u0, v0, 7, 2, 77));
        for (int i = 0; i < L * 1.4f; i++)
        {
            f u = X / N, v = Y / N; f t = i / len; f k = expf(-2.4f * t) ; if (t > 1.6f) break; f a = (fb(u, v, 2, 3, 51) - 0.5f) * 1.7f + 0.55f * t * t * (fb(u0, v0, 4, 2, 91) - 0.25f);                   // the threads fall behind and bend
            sum += S(X, Y) * k; w += k; X -= cosf(a) * 1.0f; Y -= sinf(a) * 1.0f;
        }
        out[(size_t)y * N + x] = sum / std::max(w, 1e-3f);
    } });
    // a thin veil under the threads
    par(N, [&](int y) { for (int x = 0; x < N; x++) { f u = (x + 0.5f) / N, v = (y + 0.5f) / N; f veil = std::max(0.f, fb(u, v, 4, 5, 131) - 0.46f) * 0.55f; f& o = out[(size_t)y * N + x]; o = 1 - expf(-(o * 1.9f + veil * (0.30f + 1.6f * o))); } });
    FILE* fo = fopen(argv[2], "wb"); fwrite(out.data(), 4, out.size(), fo); fclose(fo);
}
"""


def run(src, args, shape):
    with tempfile.TemporaryDirectory() as d:
        cpp, exe, raw = (os.path.join(d, n) for n in ("a.cpp", "a.out", "a.raw"))
        with open(cpp, "w") as f:
            f.write(src)
        for cc in ("clang++", "g++"):
            try:
                subprocess.run([cc, "-O3", "-march=native", "-ffast-math", "-pthread", "-o", exe, cpp], check=True)
                break
            except FileNotFoundError:
                continue
        subprocess.run([exe] + [raw if a is None else str(a) for a in args], check=True)
        return np.fromfile(raw, np.float32).reshape(shape)


def main(out):
    a = run(HEAPS, [4096, 1024, SUN, None, 110, 2, COVER, SEED], (1024, 4096, 4))
    a[..., :3] = np.sqrt(np.clip(a[..., :3], 0, 1))
    # clear sky keeps the colour of the nearest cloud, or a dark rim would show at the edges of the smaller pictures
    for k in range(3):
        c, w = a[..., k] * a[..., 3], a[..., 3].copy()
        for r in (1, 2, 4, 8, 16, 32):
            c, w = (sum(np.roll(np.roll(q, dy, 0), dx, 1) for dy in (-r, 0, r) for dx in (-r, 0, r)) / 9 for q in (c, w))
            a[..., k] = np.where(a[..., 3] > 0.02, a[..., k], np.where(w > 1e-5, c / np.maximum(w, 1e-5), a[..., k]))
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(out, "T_TD_FairClouds.png"))
    c = run(ICE, [1536, None], (1536, 1536))
    c = np.asarray(Image.fromarray(c).resize((2048, 2048), Image.BICUBIC))
    Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, "T_TD_Cirrus.png"))
    print("[fair clouds] done:", out)


if __name__ == "__main__":
    main(sys.argv[1])
