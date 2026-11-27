// Neutral-only diagnostic. No command can enable propulsion.
#include <Arduino.h>
#include <pwm.h>

constexpr unsigned escPeriodUs = 10000;  // Existing 100 Hz setting; do not change without checking the ESC.
// Candidate from recorded onset midpoint (1470 + 1560) / 2; not yet verified.
constexpr unsigned escNeutralUs = 1515;
constexpr unsigned steeringCenterUs = 1822;
PwmOut esc(D6), steering(D5);
bool escReady = false, steeringReady = false;

void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
  escReady = esc.begin(uint32_t(escPeriodUs), uint32_t(escNeutralUs));
  steeringReady = steering.begin(uint32_t(20000), uint32_t(steeringCenterUs));
}

void loop() {
  // PWM runs in hardware. No microphone, camera, serial parser, or drive mode.
  static uint32_t last = 0;
  const uint32_t now = millis();
  if (uint32_t(now-last) >= 1000) {
    last = now;
    digitalWrite(LED_BUILTIN, (now/1000) & 1);
    Serial.print("NEUTRAL_ONLY uptime_ms="); Serial.print(now);
    Serial.print(" esc_ok="); Serial.print(escReady);
    Serial.print(" servo_ok="); Serial.print(steeringReady);
    Serial.print(" D6_us="); Serial.print(escNeutralUs);
    Serial.print(" period_us="); Serial.print(escPeriodUs);
    Serial.print(" D5_us="); Serial.println(steeringCenterUs);
  }
  // Discard incoming bytes; never interpret ARM, RUN, throttle, or steering.
  for (unsigned n=0; n<64 && Serial.available(); ++n) Serial.read();
}
