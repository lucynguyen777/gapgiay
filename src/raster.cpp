// Orthographic CPU renderer. Positions are in millimetres, centred on the view.
// Project into a light-space height map, then shade the visible geometry only.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

using namespace std;
namespace {
struct Vertex {
  float x, y, z, nx, ny, nz, r, g, b, m;
};
struct Pixel {
  float z, nx, ny, nz, r, g, b, m;
};
struct P {
  float x, y;
};
float sat(float x) { return clamp(x, 0.f, 1.f); }
constexpr float lx = .26f, ly = .36f, tilt = .19f;

template <bool light>
void triangles(const Vertex *vs, const int *idx, int nf, int w, int h,
               float scale, float *shadow, Pixel *img) {
  auto proj = [=](Vertex a) {
    return P{w * .5f + scale * (a.x + (light ? lx * a.z : 0.f)),
             h * .5f + scale * (-a.y + (light ? ly * a.z : -tilt * a.z))};
  };
  for (int f = 0; f < nf; ++f) {
    const Vertex &a = vs[idx[3 * f]], &b = vs[idx[3 * f + 1]],
                 &c = vs[idx[3 * f + 2]];
    P p = proj(a), q = proj(b), r = proj(c);
    int x0 = max(0, (int)ceil(min({p.x, q.x, r.x})));
    int x1 = min(w - 1, (int)floor(max({p.x, q.x, r.x})));
    int y0 = max(0, (int)ceil(min({p.y, q.y, r.y})));
    int y1 = min(h - 1, (int)floor(max({p.y, q.y, r.y})));
    if (x0 > x1 || y0 > y1)
      continue;
    float det = (q.x - p.x) * (r.y - p.y) - (r.x - p.x) * (q.y - p.y);
    if (abs(det) < 1e-6f)
      continue;
    float ux = (r.y - p.y) / det, uy = (p.x - r.x) / det;
    float vx = (p.y - q.y) / det, vy = (q.x - p.x) / det;
    for (int y = y0; y <= y1; ++y) {
      for (int x = x0; x <= x1; ++x) {
        float u = ux * (x - p.x) + uy * (y - p.y),
              v = vx * (x - p.x) + vy * (y - p.y), t = 1 - u - v;
        if (min(u, min(v, t)) < -.00001f)
          continue;
        int i = y * w + x;
        float z = t * a.z + u * b.z + v * c.z;
        if constexpr (light)
          shadow[i] = max(shadow[i], z);
        else if (z > img[i].z) {
          img[i] = {z,
                    t * a.nx + u * b.nx + v * c.nx,
                    t * a.ny + u * b.ny + v * c.ny,
                    t * a.nz + u * b.nz + v * c.nz,
                    t * a.r + u * b.r + v * c.r,
                    t * a.g + u * b.g + v * c.g,
                    t * a.b + u * b.b + v * c.b,
                    a.m};
        }
      }
    }
  }
}

// Deterministic disk samples, with soft penumbrae at high occluder heights.
constexpr array<P, 16> disk = {{{.06f, .1f},
                                {-.21f, .22f},
                                {.04f, -.39f},
                                {.28f, .37f},
                                {-.52f, -.09f},
                                {.49f, -.31f},
                                {-.17f, .62f},
                                {-.32f, -.61f},
                                {.68f, .25f},
                                {-.71f, .30f},
                                {.33f, -.75f},
                                {.25f, .81f},
                                {-.78f, -.47f},
                                {.91f, -.18f},
                                {-.56f, .76f},
                                {-.11f, -.96f}}};
} // namespace

extern "C" void render(int w, int h, float s, const Vertex *vs, const int *ids,
                       int n, uint8_t *rgb, const int8_t *grain) {
  // Reuse the two buffers across frames. Each render worker has its own
  // process.
  static thread_local vector<Pixel> pixels;
  static thread_local vector<float> shadows;
  int sw = w / 2 + 144, sh = h / 2 + 144;
  pixels.assign(w * h, {});
  shadows.assign(sw * sh, 0);
  Pixel *img = pixels.data();
  float *map = shadows.data();
  triangles<true>(vs, ids, n, sw, sh, s * .5f, map, nullptr);
  triangles<false>(vs, ids, n, w, h, s, nullptr, img);
  auto depth = [=](int x, int y) {
    return x >= 0 && x < sw && y >= 0 && y < sh ? map[y * sw + x] : 0.f;
  };
  for (int y = 0; y < h; ++y)
    for (int x = 0; x < w; ++x) {
      int i = y * w + x;
      const Pixel &p = img[i];
      float z = p.z;
      float sx = .5f * (x + s * lx * z) + 72.5f,
            sy = .5f * (y + s * (ly + tilt) * z) + 72.5f;
      float dz = depth(sx, sy) - z;
      if (z == 0 && dz <= 0 && depth(sx - 5, sy) <= 0 &&
          depth(sx + 5, sy) <= 0 && depth(sx, sy - 5) <= 0 &&
          depth(sx, sy + 5) <= 0)
        continue;
      float bias = z == 0 ? .15f : p.m == 0 ? .46f : 2.5f;
      float occ = 0;
      // Approximate an area light with a short blocker search, followed by PCF.
      float high = max(max(depth(sx - 4, sy), depth(sx + 4, sy)),
                       max(depth(sx, sy - 4), depth(sx, sy + 4))) -
                   z;
      float radius = .7f + s * clamp(.115f * max(high, dz), .4f, 6.5f);
      if (max(high, dz) > bias || z == 0) {
        for (P d : disk) {
          float delta = depth(sx + d.x * radius, sy + d.y * radius) - z;
          occ += sat((delta - bias) * 1.1f);
        }
      }
      occ *= .0625f;
      float r, g, b, spec = 0, lum = 1;
      if (!z) {
        r = rgb[3 * i];
        g = rgb[3 * i + 1];
        b = rgb[3 * i + 2];
      } else {
        float inv =
            1.f / sqrtf(max(.0001f, p.nx * p.nx + p.ny * p.ny + p.nz * p.nz));
        float nx = p.nx * inv, ny = p.ny * inv, nz = p.nz * inv;
        float key = (-lx * nx + ly * ny + nz) * .914f;
        float facing = sat(nz - .19f * ny);
        r = p.r;
        g = p.g;
        b = p.b;
        if (p.m == 0) { // paper
          lum = .66f + .37f * max(key, 0.f) + .02f * nx;
          float grad = (y - .5f * h) / h;
          lum += .018f - .08f * grad;
        } else {
          lum = .65f + .29f * key + .12f * facing;
          float shine = sat(-.21f * nx + .23f * ny + .950f * nz);
          float q = shine * shine;
          q *= q;
          q *= q;
          q *= q;
          spec = p.m == 2 ? 62 * q * q + 15 * q : 9 * q;
          if (p.m == 1) { // warm reflected light on skin
            r += 21 * (1 - facing);
            b += 6 * (1 - facing);
          }
          if (p.m == 3) {
            // Gold catches narrow warm highlights at either edge of the band.
            float rim = sat(.72f * nx - .42f * ny + .55f * nz);
            lum = .46f + .62f * sat(key) + .19f * facing;
            spec = 160.f * q + 99.f * powf(rim, 16.f);
          }
          if (p.m == 4) {
            // The brilliant's small crown facets reflect alternate bright
            // and cool areas of the studio as the hand turns.
            float glint = .5f + .5f * cosf(13.f * nx + 8.f * ny);
            lum = .54f + .42f * glint + .22f * sat(key);
            spec = 94.f * q + 52.f * glint * glint;
          }
        }
        spec += grain[i] * (p.m == 0 ? .9f : .35f);
      }
      float shadow = occ * (z > 0 ? .24f : .165f);
      float ao = 0;
      if (x > 12 && y > 12 && x < w - 12 && y < h - 12) {
        int step = clamp((int)(s * 2.35f), 2, 11);
        for (int d : {1, -1, w, -w}) {
          float h1 = img[i + d * step].z - z;
          ao += sat((h1 - .3f) * .72f) / (1 + max(h1, 0.f) * .04f);
        }
      }
      lum *= 1 - ao * .045f;
      rgb[i * 3] = clamp(r * lum * (1 - shadow * 1.12f) + spec, 0.f, 255.f);
      rgb[i * 3 + 1] = clamp(g * lum * (1 - shadow) + spec, 0.f, 255.f);
      rgb[i * 3 + 2] = clamp(b * lum * (1 - shadow * .81f) + spec, 0.f, 255.f);
    }
}
