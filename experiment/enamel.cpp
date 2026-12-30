// Sample the original V4 five nail designs, leaving gloss to the PBR coat.
#include "manicure.hpp"
#include <cstdint>
#include <cstdio>
int main() {
  for (int digit = 0; digit != 5; ++digit) {
    for (int j = 0; j < 512; ++j) {
      for (int i = 0; i < 256; ++i) {
        float u = (i + .5f) / 128 - 1, v = (j + .5f) / 256 - 1;
        auto paint = manicure::rose(u, v, 0, digit, 12.f, 0, 0, 1, 0);
        for (float c : {paint.red, paint.green, paint.blue, 255.f})
          std::putchar(static_cast<uint8_t>(std::clamp(c, 0.f, 255.f)));
      }
    }
  }
}
