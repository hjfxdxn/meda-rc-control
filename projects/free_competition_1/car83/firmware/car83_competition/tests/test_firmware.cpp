// Execute the actual sketch against mock ADC/PWM/serial APIs, without hardware.
#include "../car83_competition.ino"
#include <cassert>

unsigned sequence = 0;
void send(const char *mode, int angle=0, int drive=0, bool valid=true) {
  char raw[80], frame[96];
  snprintf(raw, sizeof(raw), "v2,%u,%s,%d,%d", sequence++ % 65536, mode, angle, drive);
  unsigned checksum = 0;
  for (char *p=raw; *p; ++p) checksum = (checksum + uint8_t(*p)) & 255;
  if (!valid) checksum ^= 255;
  snprintf(frame, sizeof(frame), "%s,%02x\n", raw, checksum);
  Serial.input += frame;
  loop();
}

void advance(unsigned ms, const char *heartbeat=nullptr) {
  for (unsigned i=0; i<ms*2; ++i) {
    testClock += 500;
    if (heartbeat && i%200 == 0) send(heartbeat);
    loop();
  }
}

int main() {
  setup();
  assert(state == DISARMED && esc.pulse == escNeutralUs);
  send("run", 12, 2);
  assert(state == DISARMED && esc.pulse == escNeutralUs);
  send("arm");
  advance(3400, "arm");
  assert(Serial.reports > 0);
  assert(state == WAIT_SOUND && sound.ready && esc.pulse == escNeutralUs);
  testAmplitude = 25;
  advance(120, "arm");
  assert(state == RUNNING && esc.pulse == escNeutralUs);
  send("run", -12, 2);
  assert(steering.pulse == servoLeftUs && esc.pulse == escCruiseUs);
  send("run", 12, 1);
  assert(steering.pulse == servoRightUs && esc.pulse == escSlowUs);
  send("run", 0, 0);
  assert(state == RUNNING && esc.pulse == escNeutralUs);
  send("run", 0, 2);
  advance(200);
  send("run", 0, 2, false);
  advance(151);
  assert(state == FAULT && esc.pulse == escNeutralUs);
  send("run", 0, 2);
  send("arm");
  assert(state == FAULT && esc.pulse == escNeutralUs);
  send("reset");
  assert(state == DISARMED);
  send("arm");
  send("stop");
  send("arm");
  assert(state == STOPPED && esc.pulse == escNeutralUs);
  send("reset");
  send("arm", 0, 2);  // Invalid ARM must not arm or authorize propulsion.
  assert(state == DISARMED);
  puts("PASS: actual sketch startup, audio arm, forward/slow/neutral, checksum watchdog, fault and stop latches");
}
