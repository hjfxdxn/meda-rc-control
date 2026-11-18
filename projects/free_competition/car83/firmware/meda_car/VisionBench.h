#pragma once
#include <pwm.h>
#include "VisionReceiver.h"

static_assert(benchEscPeriodUs >= 2500 && benchEscPeriodUs <= 30000, "Set the verified ESC period");
static_assert(benchEscNeutralUs >= 1000 && benchEscNeutralUs <= 2000 &&
              benchEscCreepUs >= 1000 && benchEscCreepUs <= 2000 &&
              benchEscCreepUs != benchEscNeutralUs, "Set measured ESC neutral and creep pulses");
static_assert(benchServoCenterUs >= 1000 && benchServoCenterUs <= 2000 &&
              benchServoLeftUs >= 1000 && benchServoLeftUs <= 2000 &&
              benchServoRightUs >= 1000 && benchServoRightUs <= 2000 &&
              (benchServoLeftUs-benchServoCenterUs)*(benchServoRightUs-benchServoCenterUs)<0,
              "Set measured steering center and small opposing deflections");
static_assert(benchEscReverseUs >= 1000 && benchEscReverseUs < benchEscNeutralUs &&
              benchEscCreepUs > benchEscNeutralUs, "Check directional ESC pulses");
VisionReceiver receiver;
PwmOut benchEsc(D6);
PwmOut benchServo(D5);
bool benchReady = false;
bool refereeStopLatched = false;
static_assert(measuredForwardMmS >= 0 && measuredForwardMmS <= raceSpeedLimitMmS,
              "Forward speed exceeds the course limit");

void setup() {
  pinMode(refereeStopPin, INPUT_PULLUP);
  Serial.begin(115200);
  bool escReady = benchEsc.begin(uint32_t(benchEscPeriodUs), uint32_t(benchEscNeutralUs));
  bool servoReady = benchServo.begin(uint32_t(20000), uint32_t(benchServoCenterUs));
  benchReady = escReady && servoReady;
}

void loop() {
  const uint32_t now = millis();
  if (!CAR83_WHEELS_UP && digitalRead(refereeStopPin) == HIGH) refereeStopLatched = true;
  receiver.expire(now);
  for (int i = 0; i < 64 && Serial.available(); ++i)
    receiver.consume(char(Serial.read()), now);
  static uint32_t lastReport = 0;
  const bool report = now - lastReport >= 1000;
  if (report) lastReport = now;
  if (!benchReady) {
    if (report) Serial.println("bench,pwm-not-ready");
    return;
  }
  // The selected path can lie on either side of the camera, even at a fork.
  const bool valid = !refereeStopLatched && receiver.fresh && (receiver.following || receiver.branch != 0);
  int steering = benchServoCenterUs;
  if (valid) {
    const int endpoint = receiver.steerDegrees < 0 ? benchServoLeftUs : benchServoRightUs;
    const int magnitude = min(int(abs(receiver.steerDegrees)), benchFullSteerDeg);
    steering += (endpoint - steering) * magnitude / benchFullSteerDeg;
  }
  const bool servoOK = benchServo.pulseWidth_us(steering);
  const bool speedAllowed = CAR83_WHEELS_UP ? receiver.speedMmS > 0 :
      (measuredForwardMmS > 0 && receiver.speedMmS >= measuredForwardMmS);
  const bool drive = valid && servoOK && speedAllowed;
  // One bounded pulse per explicit test session; reset only on a fresh stop.
  static bool testUsed = false;
  static uint32_t testStart = 0;
  if (receiver.fresh && !receiver.motorTest && !receiver.following &&
      !receiver.branch && receiver.speedMmS == 0) testUsed = false;
  bool testing = receiver.fresh && receiver.motorTest && !refereeStopLatched && servoOK;
  if (testing && !testUsed) {
    testStart = now;
    testUsed = true;
  }
  testing = testing && now - testStart < 1000;
  const int escPulse = (drive || testing) ? benchEscCreepUs : benchEscNeutralUs;
  const bool escOK = benchEsc.pulseWidth_us(escPulse);
  if (!servoOK || !escOK) {
    benchEsc.pulseWidth_us(benchEscNeutralUs);
    benchServo.pulseWidth_us(benchServoCenterUs);
    benchReady = false;
    Serial.println("bench,pwm-fault");
  } else if (report) {
    Serial.print(CAR83_WHEELS_UP ? "bench,mode=wheels_up_no_switch,d5_us=" : "bench,mode=race,d5_us=");
    Serial.print(steering);
    Serial.print(",d6_us=");
    Serial.print(escPulse);
    Serial.print(",estop=");
    Serial.print(refereeStopLatched);
    Serial.print(",speed_cal=");
    Serial.print(measuredForwardMmS);
    Serial.print(",valid=");
    Serial.println(valid ? 1 : 0);
  }
}
