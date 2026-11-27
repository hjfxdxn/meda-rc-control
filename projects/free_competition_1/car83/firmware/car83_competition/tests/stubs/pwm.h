#pragma once
#include <cstdint>
struct PwmOut {
  int pulse = 0;
  explicit PwmOut(int) {}
  bool begin(uint32_t, uint32_t width) { pulse = int(width); return true; }
  bool pulseWidth_us(int width) { pulse = width; return true; }
};
