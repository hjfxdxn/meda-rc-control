#pragma once
#include <math.h>
#include "CompetitionConfig.h"

// Pure window-based logic, independent of ADC acquisition and motor control.
struct SoundGate {
  unsigned count = 0, quiet = 0, hits = 0;
  float baseline = 0, threshold = soundFloor;
  bool calibrated = false, ready = false, triggered = false;
  void reset() { *this = SoundGate(); }
  void window(float rms) {
    if (!calibrated) {
      baseline += (rms - baseline) / float(++count);
      if (count >= backgroundWindows) {
        threshold = fmaxf(soundFloor, fmaxf(baseline * soundRatio, baseline + soundMargin));
        calibrated = true;
      }
      return;
    }
    if (!ready) {
      quiet = rms < threshold ? quiet + 1 : 0;
      ready = quiet >= soundQuietWindows;
      return;
    }
    hits = rms >= threshold ? hits + 1 : 0;
    if (hits >= soundHits) triggered = true;
  }
};
