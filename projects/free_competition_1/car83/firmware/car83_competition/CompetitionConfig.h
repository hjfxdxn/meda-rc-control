#pragma once

// Car 83 wiring and previously measured pulse values.
constexpr unsigned escPeriodUs = 10000;
// Pending hardware verification: neutral candidate from the car-specific record.
constexpr int escNeutralUs = 1515;
// Provisional forward test: neutral + 100 us; verify direction and speed wheels-up.
constexpr int escCruiseUs = 1615;
// Provisional: verify stable rotation and zone traversal time on the real car.
constexpr int escSlowUs = 1570;
constexpr int servoCenterUs = 1822;
constexpr int servoLeftUs = 1150;
constexpr int servoRightUs = 1950;
constexpr int fullSteeringDegrees = 12;

// The microphone AO output connects to A0; grounds must be common.
// These are 12-bit ADC AC-RMS counts, not sound pressure levels or dB.
constexpr unsigned backgroundWindows = 60;  // Approximately three seconds.
constexpr float soundRatio = 1.5f;
constexpr float soundMargin = 8.0f;
constexpr float soundFloor = 10.0f;
constexpr unsigned soundHits = 2;          // Two successive 50 ms windows.
constexpr unsigned soundQuietWindows = 3;
constexpr unsigned commandTimeoutMs = 350;

// No external stop switch is currently fitted. Enable only after wiring and testing.
// When enabled, a normally closed contact connects D4 to GND; opening it stops.
constexpr bool useStopSwitch = false;
static_assert(escNeutralUs < escSlowUs && escSlowUs <= escCruiseUs && escCruiseUs <= 2000,
              "Check forward ESC pulse calibration");
static_assert(servoLeftUs >= 1000 && servoRightUs <= 2000 &&
              servoLeftUs < servoCenterUs && servoCenterUs < servoRightUs,
              "Check measured steering endpoints");
