#pragma once
#include <Arduino.h>
#include <Servo.h>
#include "Config.h"

// Owner: motion team. Only this class may emit drive/steering signals.
class Actuators {
 public:
  void begin() {
    if (!ready()) {
      // Default firmware emits no servo/ESC pulses.
      pinMode(config::kDrivePin, INPUT);
      pinMode(config::kSteeringPin, INPUT);
      return;
    }
    drive_.writeMicroseconds(config::kNeutralUs);
    steering_.writeMicroseconds(config::kSteeringCenterUs);
    drive_.attach(config::kDrivePin, 1000, 2000);
    steering_.attach(config::kSteeringPin, 1000, 2000);
    stop();
  }
  bool ready() const {
    return config::kEnableActuators && config::kCommissioningApproved;
  }
  void apply(bool driveRequested) {
    if (!ready()) return;
    if (!driveRequested) { stop(); return; }
    drive_.writeMicroseconds(config::kTestForwardUs);
    steering_.writeMicroseconds(config::kSteeringCenterUs);
  }
  void stop() {
    if (!ready()) return;
    // TODO MOTION-01: implement a verified nonblocking braking sequence for
    // the ACTUAL ESC. Neutral may coast; this is NOT proof of safe stopping.
    drive_.writeMicroseconds(config::kNeutralUs);
    steering_.writeMicroseconds(config::kSteeringCenterUs);
  }
 private:
  Servo drive_;
  Servo steering_;
};
