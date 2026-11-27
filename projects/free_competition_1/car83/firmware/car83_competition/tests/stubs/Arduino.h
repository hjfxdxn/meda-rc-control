#pragma once
// Host-test API only; never included by the Arduino build.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cctype>
#include <string>
using std::min;
constexpr int D4=4, D5=5, D6=6, A0=14, INPUT=0, INPUT_PULLUP=2, HIGH=1;
inline uint32_t testClock = 0;
inline int testAmplitude = 5;
inline unsigned testSample = 0;
inline uint32_t millis() { return testClock / 1000; }
inline uint32_t micros() { return testClock; }
inline int analogRead(int) { return 2000 + ((++testSample % 2) ? testAmplitude : -testAmplitude); }
inline void analogReadResolution(int) {}
inline void pinMode(int, int) {}
inline int digitalRead(int) { return 0; }
struct TestSerial {
  std::string input;
  unsigned reports = 0;
  void begin(int) {}
  unsigned available() { return input.size(); }
  int read() { int c = input[0]; input.erase(0, 1); return c; }
  int availableForWrite() {
#if defined(NO_USB)
    return 0;  // Match the UNO R4 WiFi core UART implementation.
#else
    return 64;
#endif
  }
  void write(uint8_t *, unsigned) { ++reports; }
};
inline TestSerial Serial;
