// Host-only behavioral test: no Arduino or actuator access.
#include "../SoundGate.h"
#include <cassert>
#include <cstdio>

int main() {
  SoundGate gate;
  for (unsigned i = 0; i < backgroundWindows; ++i) gate.window(20);
  assert(gate.calibrated && !gate.ready && !gate.triggered);
  assert(fabsf(gate.baseline - 20) < .01f && fabsf(gate.threshold - 30) < .01f);
  for (unsigned i = 0; i < soundQuietWindows; ++i) gate.window(20);
  assert(gate.ready);
  gate.window(35);
  gate.window(20);
  gate.window(35);
  assert(!gate.triggered);  // Isolated spikes must not start the car.
  gate.window(35);
  assert(gate.triggered);
  gate.reset();
  for (unsigned i = 0; i < backgroundWindows; ++i) gate.window(1);
  assert(gate.threshold == soundFloor);
  for (unsigned i = 0; i < 10; ++i) gate.window(100);
  assert(!gate.ready && !gate.triggered);  // Must become quiet after calibration.
  for (unsigned i = 0; i < soundQuietWindows; ++i) gate.window(1);
  gate.window(11); gate.window(11);
  assert(gate.triggered);
  gate.reset();
  for (unsigned i = 0; i < backgroundWindows; ++i) gate.window(5);
  assert(gate.threshold == 13);
  for (unsigned i = 0; i < soundQuietWindows; ++i) gate.window(5);
  gate.window(13); gate.window(13);
  assert(gate.triggered);
  gate.reset();
  for (unsigned i = 0; i < backgroundWindows; ++i) gate.window(100);
  assert(gate.threshold == 150);
  for (unsigned i = 0; i < soundQuietWindows; ++i) gate.window(100);
  gate.window(149); gate.window(149);
  assert(!gate.triggered);
  gate.window(151); gate.window(151);
  assert(gate.triggered);
  puts("PASS: baseline, ratio, margin/floor, quiet readiness, consecutive hits, reset");
}
