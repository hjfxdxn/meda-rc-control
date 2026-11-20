// Select this mode only for a supervised wheels-up test.
#pragma once
#define CAR83_VISION_BENCH 1

// Enter measurements for this specific ESC and servo before enabling bench mode.
constexpr unsigned benchEscPeriodUs = 10000;  // Same 100 Hz signal as the bench sketch.
constexpr int benchEscNeutralUs = 1545;
constexpr int benchEscCreepUs = 1580;
constexpr int benchEscReverseUs = 1480;  // Original bench t50: 1530 - 50.
constexpr unsigned benchReverseDelayMs = 1000;
constexpr int benchServoCenterUs = 1822;  // Measured straight ahead, independent of throttle trim.
constexpr int benchServoLeftUs = 1150;
constexpr int benchServoRightUs = 1950;
constexpr int benchFullSteerDeg = 12;  // Request magnitude that reaches the bench endpoint.
// Race commissioning: enter the measured maximum speed at 1580 us on the floor.
// Zero keeps propulsion disabled. Intermediate requests select this one tested
// speed only if the request is at least the measured value.
constexpr int measuredForwardMmS = 0;
constexpr int raceSpeedLimitMmS = 1000;
constexpr int refereeStopPin = D4;  // Normally closed dry contact to GND.

// Build with -DCAR83_WHEELS_UP=1 only for the supervised stand without a referee switch.
#ifndef CAR83_WHEELS_UP
#define CAR83_WHEELS_UP 0
#endif
