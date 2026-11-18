#pragma once
#include "race_control.h"

// Car 83: Tamiya TBLE-04S (45069). See ESC_CALIBRATION.md and STEERING_CALIBRATION.md.
constexpr bool ENABLE_MOTOR_OUTPUT = true;
constexpr bool ENABLE_WIFI = true;
constexpr int REVERSE_TEST_PULSE_US = 1470;
constexpr int FORWARD_ONSET_US = 1560;
inline race::Config makeRaceConfig() {
  race::Config c;
  c.car = 83;
  c.neutralUs = 1515; // Provisional until checked on this ESC.
  c.forwardUs = 1700;
  c.centerUs = 1700; c.leftUs = 1150; c.rightUs = 1950;
  c.roles[0] = race::Role::Left;  // User confirmed J4: TRIG D9 / ECHO D11.
  c.roles[1] = race::Role::Front; // User confirmed J7: TRIG D8 / ECHO D12.
  c.matchWindows = 2; // Existing sound-test behavior; course timing still pending.
  // Development defaults, not measured stopping-distance or race certification.
  c.stopCm = 80;
  c.sideTargetCm = 60; c.sideGainUsPerCm = 1; c.maxCorrectionUs = 50;
  c.maxRunMs = 180000; // Watchdog only; no distance measurement.
  c.rangeMaxAgeMs = 1000; // Includes stationary audio/network processing gaps.
  c.allowNoEcho = true; // Open road: no echo is unknown, not a proven clear path.
  c.confirmed = true; // User-authorized standalone sound-start trial.
  return c;
}
