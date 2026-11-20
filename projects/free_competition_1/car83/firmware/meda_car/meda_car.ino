#include "VisionBenchConfig.h"
#if CAR83_VISION_BENCH
#include "VisionBench.h"
#else
#include "Config.h"
#include "Control.h"
#include "Sensors.h"
#include "VisionReceiver.h"
#include "Actuators.h"

meda::Settings makeSettings() {
  meda::Settings s;
  s.runLimitMs = config::kTugLimitMs;
  s.maxDistanceAgeMs = config::kDistanceMaxAgeMs;
  s.stopDistanceMm = config::kStopDistanceMm;
  return s;
}
meda::Controller controller(makeSettings());
Sensors sensors;
VisionReceiver vision;
Actuators actuators;
uint32_t lastLogMs = 0;

void setup() {
  actuators.begin();
  sensors.begin();
  Serial.begin(115200); // never block waiting for a computer to connect
}

void loop() {
  const uint32_t now = millis();
  meda::Inputs input = sensors.poll(now);
  input.motionReady = actuators.ready();
  // Bounded command processing. This serial stop is a BENCH aid, not a
  // hardware emergency switch or the engine-car RC takeover required by class.
  vision.expire(now);
  for (uint8_t i = 0; i < 16 && Serial.available(); ++i) {
    const char c = static_cast<char>(Serial.read());
    if (vision.consume(c, now)) continue;
    if (c == 'A') input.arm = true;
    if (c == 'R') input.reset = true;
    if (c == 'X') input.emergency = true;
  }
  controller.tick(now, input);
  actuators.apply(controller.driveRequested());
  // Small bounded log record, skipped if USB transmit buffer is full.
  if (uint32_t(now - lastLogMs) >= 100 && Serial.availableForWrite() >= 48) {
    lastLogMs = now;
    Serial.print(now);
    Serial.print(','); Serial.print(static_cast<int>(controller.state()));
    Serial.print(','); Serial.print(static_cast<int>(controller.reason()));
    Serial.print(','); Serial.println(input.distanceValid ? input.distanceMm : -1);
  }
}

#endif
