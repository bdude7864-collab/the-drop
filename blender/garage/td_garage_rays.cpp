// Rasterises meshes into their UVs and shoots rays, for the texture painter of the cordon props (called from Python through ctypes).
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <thread>
#include <vector>
struct V { float x, y, z; };
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V norm(V a) { float l = std::sqrt(dot(a, a)); return l > 1e-20f ? a * (1.f / l) : V{0, 0, 1}; }
struct Node { V lo, hi; int a, b; };                       // a leaf has b > 0: triangles a to a + b; otherwise the children are at a and a + 1
struct BVH {
  std::vector<Node> n; std::vector<int> id; const V* t;
  void box(Node& k, int a, int b) { k.lo = {1e30f, 1e30f, 1e30f}; k.hi = {-1e30f, -1e30f, -1e30f};
    for (int i = a; i < b; i++) for (int c = 0; c < 3; c++) { V p = t[id[i] * 3 + c]; k.lo = {std::min(k.lo.x, p.x), std::min(k.lo.y, p.y), std::min(k.lo.z, p.z)}; k.hi = {std::max(k.hi.x, p.x), std::max(k.hi.y, p.y), std::max(k.hi.z, p.z)}; } }
  void build(const V* tri, int nt) { t = tri; id.resize(nt); for (int i = 0; i < nt; i++) id[i] = i; n.clear(); n.reserve(nt * 2 + 2); n.push_back({}); split(0, 0, nt); }
  void split(int k, int a, int b) { box(n[k], a, b); if (b - a <= 4) { n[k].a = a; n[k].b = b - a; return; }
    V e = n[k].hi - n[k].lo; int ax = e.x > e.y ? (e.x > e.z ? 0 : 2) : (e.y > e.z ? 1 : 2); int m = (a + b) / 2;
    std::nth_element(id.begin() + a, id.begin() + m, id.begin() + b, [&](int i, int j) { auto c = [&](int q) { const float* p = &t[q * 3].x; return p[ax] + p[ax + 3] + p[ax + 6]; }; return c(i) < c(j); });
    int l = (int)n.size(); n.push_back({}); n.push_back({}); n[k].a = l; n[k].b = 0; split(l, a, m); split(l + 1, m, b); }
  float hit(V o, V d, float tm) const { V inv = {1.f / (std::fabs(d.x) < 1e-12f ? 1e-12f : d.x), 1.f / (std::fabs(d.y) < 1e-12f ? 1e-12f : d.y), 1.f / (std::fabs(d.z) < 1e-12f ? 1e-12f : d.z)}; int st[64], sp = 0; st[sp++] = 0; float best = tm;
    while (sp) { const Node& k = n[st[--sp]]; float x0 = (k.lo.x - o.x) * inv.x, x1 = (k.hi.x - o.x) * inv.x, y0 = (k.lo.y - o.y) * inv.y, y1 = (k.hi.y - o.y) * inv.y, z0 = (k.lo.z - o.z) * inv.z, z1 = (k.hi.z - o.z) * inv.z;
      float a = std::max(std::max(std::min(x0, x1), std::min(y0, y1)), std::max(std::min(z0, z1), 0.f)), b = std::min(std::min(std::max(x0, x1), std::max(y0, y1)), std::min(std::max(z0, z1), best)); if (a > b) continue;
      if (k.b > 0) { for (int i = k.a; i < k.a + k.b; i++) { const V* q = t + id[i] * 3; V e1 = q[1] - q[0], e2 = q[2] - q[0], p = cross(d, e2); float det = dot(e1, p); if (std::fabs(det) < 1e-14f) continue; float iv = 1.f / det; V s = o - q[0]; float u = dot(s, p) * iv; if (u < 0 || u > 1) continue; V r = cross(s, e1); float v = dot(d, r) * iv; if (v < 0 || u + v > 1) continue; float h = dot(e2, r) * iv; if (h > 1e-6f && h < best) best = h; } }
      else { st[sp++] = k.a; st[sp++] = k.a + 1; } }
    return best; }
};
static inline float rnd(uint32_t& s) { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s & 0xffffff) / 16777216.f; }
extern "C" {
// Occlusion of n points: 1 is open, 0 closed. Hits count less the farther away they lie.
void occlusion(const float* tri, int nt, const float* P, const float* N, int n, int rays, float far_, float bias, float* out) {
  BVH b; b.build((const V*)tri, nt); int T = std::max(1u, std::thread::hardware_concurrency()); std::vector<std::thread> th;
  for (int w = 0; w < T; w++) th.emplace_back([&, w] { for (int i = w; i < n; i += T) { V p = ((const V*)P)[i], m = norm(((const V*)N)[i]); V t = norm(std::fabs(m.x) < .7f ? cross(m, V{1, 0, 0}) : cross(m, V{0, 1, 0})), s = cross(m, t); uint32_t sd = 2654435761u * (i + 1) | 1; float occ = 0; V o = p + m * bias;
      for (int k = 0; k < rays; k++) { float u = (k + rnd(sd)) / rays, a = 6.2831853f * rnd(sd), r = std::sqrt(u), z = std::sqrt(1 - u); V d = t * (r * std::cos(a)) + s * (r * std::sin(a)) + m * z; float h = b.hit(o, d, far_); if (h < far_) { float q = 1 - h / far_; occ += q * (2 - q); } }
      out[i] = 1 - occ / rays; } });
  for (auto& x : th) x.join(); }
// uv, P, N: three corners per triangle. Writes the place, the normal, and which triangle covers a texel (minus one: none). Texels just outside an edge count in.
void raster(const float* uv, const float* P, const float* N, int nt, int W, int H, float grow, float* oP, float* oN, int* oT) {
  for (int i = 0; i < W * H; i++) oT[i] = -1; std::vector<float> dep(W * H, -1e9f);
  for (int t = 0; t < nt; t++) { const float* q = uv + t * 6; float x[3], y[3]; for (int c = 0; c < 3; c++) { x[c] = q[c * 2] * W - .5f; y[c] = (1 - q[c * 2 + 1]) * H - .5f; }
    float A = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(A) < 1e-9f) continue; float l[3]; for (int c = 0; c < 3; c++) { int a = (c + 1) % 3, b = (c + 2) % 3; l[c] = std::hypot(x[b] - x[a], y[b] - y[a]) / std::fabs(A); }
    int x0 = std::max(0, (int)std::floor(std::min({x[0], x[1], x[2]}) - grow)), x1 = std::min(W - 1, (int)std::ceil(std::max({x[0], x[1], x[2]}) + grow)), y0 = std::max(0, (int)std::floor(std::min({y[0], y[1], y[2]}) - grow)), y1 = std::min(H - 1, (int)std::ceil(std::max({y[0], y[1], y[2]}) + grow));
    for (int j = y0; j <= y1; j++) for (int i = x0; i <= x1; i++) { float w[3]; float m = 1e9f; for (int c = 0; c < 3; c++) { int a = (c + 1) % 3, b = (c + 2) % 3; w[c] = ((x[b] - x[a]) * (j - y[a]) - (y[b] - y[a]) * (i - x[a])) / A; m = std::min(m, w[c] / l[c]); }
        if (m < -grow || m <= dep[j * W + i]) continue; if (dep[j * W + i] >= 0 && m < 0) continue; dep[j * W + i] = std::min(m, 0.f) + (m >= 0 ? 1.f : 0.f); int k = j * W + i; oT[k] = t; for (int d = 0; d < 3; d++) { oP[k * 3 + d] = 0; oN[k * 3 + d] = 0; for (int c = 0; c < 3; c++) { oP[k * 3 + d] += w[c] * P[t * 9 + c * 3 + d]; oN[k * 3 + d] += w[c] * N[t * 9 + c * 3 + d]; } } } } }
}
// ---- noise, and the distance to a mesh
static inline uint32_t h3(int x, int y, int z, uint32_t s) { uint32_t h = s * 374761393u + (uint32_t)x * 668265263u + (uint32_t)y * 2246822519u + (uint32_t)z * 3266489917u; h = (h ^ (h >> 15)) * 2654435761u; h = (h ^ (h >> 13)) * 3266489917u; return h ^ (h >> 16); }
static const float G3[16][3] = {{1, 1, 0}, {-1, 1, 0}, {1, -1, 0}, {-1, -1, 0}, {1, 0, 1}, {-1, 0, 1}, {1, 0, -1}, {-1, 0, -1}, {0, 1, 1}, {0, -1, 1}, {0, 1, -1}, {0, -1, -1}, {1, 1, 0}, {-1, 1, 0}, {0, -1, 1}, {0, -1, -1}};
static inline float gr(int x, int y, int z, float a, float b, float c, uint32_t s) { const float* g = G3[h3(x, y, z, s) & 15]; return g[0] * a + g[1] * b + g[2] * c; }
static inline float fade(float t) { return t * t * t * (t * (t * 6 - 15) + 10); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static float perlin(float x, float y, float z, uint32_t s) { int X = (int)std::floor(x), Y = (int)std::floor(y), Z = (int)std::floor(z); x -= X; y -= Y; z -= Z; float u = fade(x), v = fade(y), w = fade(z);
  return mixf(mixf(mixf(gr(X, Y, Z, x, y, z, s), gr(X + 1, Y, Z, x - 1, y, z, s), u), mixf(gr(X, Y + 1, Z, x, y - 1, z, s), gr(X + 1, Y + 1, Z, x - 1, y - 1, z, s), u), v),
              mixf(mixf(gr(X, Y, Z + 1, x, y, z - 1, s), gr(X + 1, Y, Z + 1, x - 1, y, z - 1, s), u), mixf(gr(X, Y + 1, Z + 1, x, y - 1, z - 1, s), gr(X + 1, Y + 1, Z + 1, x - 1, y - 1, z - 1, s), u), v), w); }
template <class F> static void par(int n, F f) { int T = std::max(1u, std::thread::hardware_concurrency()); std::vector<std::thread> th; for (int w = 0; w < T; w++) th.emplace_back([=] { int a = (int)((int64_t)n * w / T), b = (int)((int64_t)n * (w + 1) / T); for (int i = a; i < b; i++) f(i); }); for (auto& x : th) x.join(); }
struct CP { float d2; int tri; float side; };
static V closestpt(V p, V a, V b, V c) { V ab = b - a, ac = c - a, ap = p - a; float d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return a; V bp = p - b; float d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) return b; float vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return a + ab * (d1 / (d1 - d3)); V cp = p - c; float d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) return c; float vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return a + ac * (d2 / (d2 - d6)); float va = d3 * d6 - d5 * d4; if (va <= 0 && (d4 - d3) >= 0 && (d5 - d6) >= 0) return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6))); float dn = 1.f / (va + vb + vc); return a + ab * (vb * dn) + ac * (vc * dn); }
extern "C" {
// mode 0: plain, 1: ridges, 2: billows. Three frequencies, one per axis, so that a grain can be drawn out.
void fbm(const float* P, int n, float fx, float fy, float fz, int seed, int oct, float gain, int mode, float* out) {
  par(n, [=](int i) { float a = 1, s = 0, t = 0, x = P[i * 3] * fx + seed * 1.37f, y = P[i * 3 + 1] * fy - seed * 2.11f, z = P[i * 3 + 2] * fz + seed * .73f; for (int o = 0; o < oct; o++) { float v = perlin(x, y, z, seed + o * 17) * 1.35f; if (mode == 1) v = 1 - 2 * std::fabs(v); if (mode == 2) v = 2 * std::fabs(v) - .6f; s += a * v; t += a; a *= gain; float nx = 1.93f * x + .31f * y + 5.2f, ny = 1.93f * y - .31f * x + 1.3f; x = nx; y = ny; z = z * 1.97f + 9.1f; } out[i] = s / t; }); }
void worley(const float* P, int n, float f, int seed, float jit, float* f1, float* f2, float* id) {
  par(n, [=](int i) { float x = P[i * 3] * f, y = P[i * 3 + 1] * f, z = P[i * 3 + 2] * f; int X = (int)std::floor(x), Y = (int)std::floor(y), Z = (int)std::floor(z); float a = 1e9f, b = 1e9f; uint32_t q = 0; for (int dz = -1; dz < 2; dz++) for (int dy = -1; dy < 2; dy++) for (int dx = -1; dx < 2; dx++) { uint32_t h = h3(X + dx, Y + dy, Z + dz, seed); float px = X + dx + .5f + jit * ((h & 1023) / 1023.f - .5f) - x, py = Y + dy + .5f + jit * (((h >> 10) & 1023) / 1023.f - .5f) - y, pz = Z + dz + .5f + jit * (((h >> 20) & 1023) / 1023.f - .5f) - z; float d = px * px + py * py + pz * pz; if (d < a) { b = a; a = d; q = h; } else if (d < b) b = d; } f1[i] = std::sqrt(a); f2[i] = std::sqrt(b); id[i] = ((q * 2654435761u) >> 8 & 0xffff) / 65535.f; }); }
// Signed distance to a mesh (negative inside), no farther than far_; which triangle is the nearest.
void distance_(const float* tri, int nt, const float* P, int n, float far_, float* out, int* ot) {
  BVH b; b.build((const V*)tri, nt); const V* t = (const V*)tri; const BVH* B = &b;
  par(n, [=](int i) { V p = ((const V*)P)[i]; float best = far_ * far_, side = 1, sm = 0; int bt = -1; int st[64], sp = 0; st[sp++] = 0;
    while (sp) { const Node& k = B->n[st[--sp]]; float dx = std::max(std::max(k.lo.x - p.x, p.x - k.hi.x), 0.f), dy = std::max(std::max(k.lo.y - p.y, p.y - k.hi.y), 0.f), dz = std::max(std::max(k.lo.z - p.z, p.z - k.hi.z), 0.f); if (dx * dx + dy * dy + dz * dz > best * 1.0002f + 1e-9f) continue;
      if (k.b > 0) { for (int q = k.a; q < k.a + k.b; q++) { const V* v = t + B->id[q] * 3; V c = closestpt(p, v[0], v[1], v[2]), e = p - c; float d = dot(e, e); if (d > best * 1.0002f + 1e-9f) continue; V m = norm(cross(v[1] - v[0], v[2] - v[0])); float s = dot(e, m) / std::sqrt(d + 1e-20f); if (d < best * .9998f - 1e-9f || std::fabs(s) > sm) { sm = std::fabs(s); side = s < 0 ? -1.f : 1.f; bt = B->id[q]; } best = std::min(best, d); } }
      else { st[sp++] = k.a; st[sp++] = k.a + 1; } }
    out[i] = std::sqrt(best) * side; if (ot) ot[i] = bt; }); }
// The nearest of m line segments (x0 y0 x1 y1) in the plane, for the letters. Writes the distance and the segment.
void segments(const float* Q, int n, const float* S, int m, float* out, int* os) {
  par(n, [=](int i) { float x = Q[i * 2], y = Q[i * 2 + 1], b = 1e9f; int k = -1; for (int j = 0; j < m; j++) { const float* s = S + j * 4; float dx = s[2] - s[0], dy = s[3] - s[1], l = dx * dx + dy * dy; float t = l > 0 ? std::min(1.f, std::max(0.f, ((x - s[0]) * dx + (y - s[1]) * dy) / l)) : 0; float ex = x - s[0] - t * dx, ey = y - s[1] - t * dy, d = ex * ex + ey * ey; if (d < b) { b = d; k = j; } } out[i] = std::sqrt(b); os[i] = k; }); }
}
