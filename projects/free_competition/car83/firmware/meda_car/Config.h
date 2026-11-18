#pragma once
#include <stdint.h>

namespace config {
// Default: compile and log only. Do not enable until commissioning is complete.
constexpr bool kEnableActuators = false;
constexpr bool kCommissioningApproved = false;
constexpr uint8_t kSteeringPin = 5;
constexpr uint8_t kDrivePin = 6;
constexpr uint8_t kTrigger1 = 9;
constexpr uint8_t kTrigger2 = 10;
constexpr uint8_t kEcho1 = 11;
constexpr uint8_t kEcho2 = 12;
// A0 microphone is accessed in Sensors.h; reserved pin map: docs/HARDWARE.md.
// PLACEHOLDERS, NOT ESC calibration or a verified braking sequence.
constexpr int kNeutralUs = 1500;
constexpr int kSteeringCenterUs = 1500;
constexpr int kTestForwardUs = 1550;
constexpr uint32_t kTugLimitMs = 10000;
constexpr uint32_t kDistanceMaxAgeMs = 250;
constexpr float kStopDistanceMm = 500.0f; // engineering placeholder, not course rule
}
