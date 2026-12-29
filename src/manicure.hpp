#pragma once
#include <algorithm>
#include <cmath>

namespace manicure {
// Coordinates are attached to the nail shell. A width of two spans the bed.
// A tiny soft edge keeps the white detail coherent when the camera pulls back.
struct Paint {
  float white = 0, gold = 0, glint = 0;
  float aa;
  explicit Paint(float filter) : aa(filter) {}
  float fill(float distance) const {
    return std::clamp(.5f - .5f * distance / aa, 0.f, 1.f);
  }
  void ivory(float distance) { white = std::max(white, fill(distance)); }
  void pearl(float x, float y, float radius) {
    ivory(std::sqrt(x * x + y * y) - radius);
  }
  void stud(float x, float y, float radius) {
    gold = std::max(gold, fill(std::sqrt(x * x + y * y) - radius));
    x += radius * .22f;
    y -= radius * .35f;
    glint = std::max(glint, fill(std::sqrt(x * x + y * y) - .37f * radius));
  }
  // A tapered brush stroke between the stem and a leaf tip.
  void leaf(float x, float y, float dx, float dy, float width) {
    float len = std::sqrt(dx * dx + dy * dy);
    float t = (x * dx + y * dy) / (len * len);
    float cross = std::abs((x * dy - y * dx) / len);
    ivory(std::max(len * (std::abs(t - .5f) - .5f),
                   cross - width * 4 * t * (1.f - t)));
  }
  void blossom(float x, float y, float radius) {
    if (std::abs(x) > radius + aa || std::abs(y) > radius + aa)
      return;
    // Five tapered petals. Rotate the sample by 72 degrees after each stroke.
    for (int i = 0; i < 5; i++) {
      if (y > 0) {
        float a = (y / radius - .54f) / .46f;
        float b = x / radius / (.18f + .16f * y / radius);
        ivory((std::sqrt(a * a + b * b) - 1.f) * radius * .28f);
      }
      float next = .309017f * x - .951057f * y;
      y = .951057f * x + .309017f * y;
      x = next;
    }
    stud(x, y, radius * .205f);
  }
};

struct Finish {
  float red, green, blue, reflection;
};

inline Finish rose(float u, float v, float depth, int digit, float scale,
                   float nx, float ny, float facing, float shine) {
  using std::abs;
  using std::clamp;
  float edge = std::min(1.f, u * u + v * v);
  float y = v * (digit == 4 ? 1.88f : 2.19f);
  Paint art(clamp(.80f / (4.f * scale * std::max(.3f, facing)), .021f, .17f));
  // A shallow white French smile, with a different accent on each nail.
  float smile = 2.f * (.735f - .53f * u * u - v);
  art.ivory(smile);
  if (digit == 0) { // index
    art.blossom(u - .18f, y + .14f, .52f);
    art.pearl(u + .25f, y - .56f, .088f);
    art.pearl(u + .46f, y - .77f, .058f);
    art.leaf(u - .05f, y + .64f, -.39f, -.47f, .10f);
  } else if (digit == 1) { // middle
    float stem = .41f * std::sin(1.8f * y + .2f);
    art.ivory(std::max(abs(y - .06f) - 1.15f, abs(u - stem) - .046f));
    art.leaf(u - .10f, y - .01f, .05f, .77f, .145f);
    art.leaf(u + .27f, y + .52f, .61f, .17f, .117f);
    art.leaf(u - .39f, y - .75f, -.49f, .33f, .092f);
    art.stud(u + .37f, y + 1.12f, .107f);
    art.pearl(u + .38f, y - .58f, .095f);
  } else if (digit == 2) { // ring
    art.blossom(u + .025f, y - .26f, .69f);
    art.blossom(u - .31f, y + .76f, .35f);
    art.leaf(u + .14f, y + .37f, -.43f, -.5f, .108f);
    art.pearl(u + .52f, y - 1.f, .085f);
    art.pearl(u + .29f, y - 1.2f, .052f);
  } else if (digit == 3) { // little finger
    art.ivory(abs(smile - .225f) - .042f);
    art.stud(u, y + 1.07f, .136f);
    art.pearl(u, y + .72f, .078f);
    art.pearl(u, y + .45f, .049f);
  } else { // thumb
    art.blossom(u - .12f, y - .15f, .67f);
    art.leaf(u - .06f, y + .38f, -.55f, -.46f, .14f);
    art.leaf(u - .12f, y + .48f, .21f, -.68f, .122f);
    art.pearl(u + .42f, y - .79f, .098f);
    art.pearl(u + .22f, y - 1.f, .064f);
  }
  float gel = clamp(1.f - 2.f * depth, 0.f, 1.f);
  float blush = .5f + .5f * v;
  float r = 252 - 16 * edge - 34 * depth;
  float g = 160 + 38 * blush - 29 * edge - 26 * depth;
  float b = 190 + 25 * blush - 24 * edge - 36 * depth;
  auto mix = [&](float base, float porcelain, float jewel) {
    float pigment = base + gel * art.white * (porcelain - base);
    return pigment + gel * art.gold * (jewel - pigment);
  };
  // A narrow reflection on the clear coat, beside the painted centre.
  float d = u + .57f + .17f * nx - .12f * ny - .20f * v * v;
  float strip = std::exp(-110 * d * d - 7 * v * v * v * v);
  float bead = std::exp(-90 * d * d - 78 * (v - .25f) * (v - .25f));
  float rim = std::max(0.f, 1 - 10 * abs(u - .74f + .24f * v * v)) *
              std::max(0.f, 1 - 1.6f * abs(v));
  float spec =
      gel * facing *
      (12 * shine + 87 * strip + 62 * bead + 48 * rim + 104 * art.glint);
  return {mix(r, 255, 221), mix(g, 253, 155), mix(b, 250, 62), spec};
}
} // namespace manicure
