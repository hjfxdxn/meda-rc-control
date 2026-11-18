#pragma once
#include <Arduino.h>
#include "Config.h"
#include "Control.h"

// Owner: sensing team. Contract: poll() must return promptly, never wait for an
// echo or sound with an unbounded loop. All data and cue events are local to MCU.
class Sensors {
 public:
  void begin() {
    pinMode(A0, INPUT);
    pinMode(config::kTrigger1, OUTPUT);
    pinMode(config::kTrigger2, OUTPUT);
    digitalWrite(config::kTrigger1, LOW);
    digitalWrite(config::kTrigger2, LOW);
    pinMode(config::kEcho1, INPUT);
    pinMode(config::kEcho2, INPUT);
  }
  meda::Inputs poll(uint32_t now) {
    (void)now;
    meda::Inputs input;
    // TODO SENSOR-01: microphone sampled windows + A/B whistle classifier.
    // A raw amplitude threshold is NOT verified whistle recognition.
    // TODO SENSOR-02: staggered ultrasonic acquisition, timeout/range validity,
    // timestamp and calibrated stop distance. No echo MUST NOT mean clear road.
    // TODO SENSOR-03: speed cue + side-distance/heading feedback.
    // Until implemented, refuse arming rather than inventing sensor readings.
    input.detectorsReady = false;
    input.distanceValid = false;
    input.start = meda::StartSignal::None;
    return input;
  }
};
