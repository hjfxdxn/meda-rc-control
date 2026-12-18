#include <Arduino.h>
#include <pwm.h>
#include <stdlib.h>
#include <string.h>
#include "PrecisionConfig.h"
#include "SoundGate.h"

// State IDs are part of the ps1 telemetry contract.
enum State { DISARMED, CALIBRATING, WAIT_SOUND, RUNNING, STOPPED, FAULT };
State state = DISARMED;
bool lineProfile = false, selected = false;
uint32_t runStarted = 0;
PwmOut esc(D6), steering(D5);
SoundGate sound;
bool pwmReady = false, haveSequence = false;
uint16_t lastSequence = 0;
uint32_t lastCommand = 0;
int requestedSteer = 0, requestedDrive = 0;
int steeringUs = servoCenterUs, throttleUs = escNeutralUs;
float currentRms = 0;
char input[80];
unsigned inputLength = 0;
bool discardLine = false;
uint32_t lastByte = 0;

void stop(State next) {
  state = next;
  requestedSteer = requestedDrive = 0;
}

bool number(const char *s, long low, long high, long &result) {
  if (!s || !*s || (*s != '-' && (*s < '0' || *s > '9'))) return false;
  char *end;
  result = strtol(s, &end, 10);
  return !*end && result >= low && result <= high;
}

void command(char *line, uint32_t now) {
  char *tail = strrchr(line, ',');
  if (!tail || strlen(tail + 1) != 2) return;
  for (char *p = tail + 1; *p; ++p)
    if (!isxdigit(static_cast<unsigned char>(*p))) return;
  unsigned checksum = 0;
  for (char *p = line; p < tail; ++p) checksum = (checksum + uint8_t(*p)) & 255;
  if (checksum != strtoul(tail + 1, nullptr, 16)) return;
  *tail = 0;
  char *fields[5], *cursor = line;
  for (int i = 0; i < 5; ++i) {
    fields[i] = cursor;
    char *comma = strchr(cursor, ',');
    if ((i < 4 && !comma) || (i == 4 && comma)) return;
    if (comma) { *comma = 0; cursor = comma + 1; }
  }
  long seq, angle, drive;
  const bool lineMode = !strcmp(fields[0], "v3");
  if ((!lineMode && strcmp(fields[0], "ps1")) || !number(fields[1], 0, 65535, seq) ||
      !number(fields[3], lineMode ? -25 : -80, lineMode ? 25 : 80, angle) || !number(fields[4], 0, 2, drive)) return;
  const char *mode = fields[2];
  bool reset = !strcmp(mode, "reset");
  bool run = !strcmp(mode, "run"), arm = !strcmp(mode, "arm");
  bool idle = !strcmp(mode, "idle"), halt = !strcmp(mode, "stop");
  if (!(reset || run || arm || idle || halt)) return;
  if (!run && (angle || drive)) return;
  if (!reset && (!selected || lineMode != lineProfile)) return;
  if (reset) {
    if (state == RUNNING || state == WAIT_SOUND || state == CALIBRATING) {
      stop(STOPPED);
      return;
    }
    selected = true;
    lineProfile = lineMode;
  }
  uint16_t delta = uint16_t(uint16_t(seq) - lastSequence);
  // Reset is a neutral-only explicit session boundary, including host restart.
  if (!reset && haveSequence && (!delta || delta >= 32768)) return;
  haveSequence = true;
  lastSequence = uint16_t(seq);
  lastCommand = now;
  if (reset) { stop(pwmReady ? DISARMED : FAULT); sound.reset(); }
  else if (halt) stop(STOPPED);
  else if (idle) { if (state != FAULT && state != STOPPED) stop(DISARMED); }
  else if (arm) {
    if (state == DISARMED && pwmReady) { sound.reset(); state = CALIBRATING; }
    // Repeated ARM frames never restart calibration or authorize propulsion.
    requestedSteer = requestedDrive = 0;
  } else if (run && state == RUNNING) {
    requestedSteer = int(angle);
    requestedDrive = int(drive);
  }
}

void microphone() {
  // At most one sample per loop: serial watchdog and neutral output stay responsive.
  static uint32_t sampleTime = 0;
  static unsigned samples = 0;
  static double mean = 0, m2 = 0;
  static unsigned crossings = 0, previousCrossings = 0;
  static bool high = false;
  static uint32_t windowStart = 0;
  static State sampleState = DISARMED;
  if (sampleState != state) { samples = crossings = previousCrossings = 0; mean = m2 = 0; sampleState = state; }
  uint32_t now = micros();
  if (uint32_t(now - sampleTime) < 100) return;
  sampleTime = now;
  double value = analogRead(A0);
  if (!samples) windowStart = now;
  double delta = value - mean;
  if (samples > 3 && delta > 5 && !high) { ++crossings; high = true; }
  if (delta < -5) high = false;
  mean += delta / ++samples;
  m2 += delta * (value - mean);
  if (samples < 500) return;
  currentRms = sqrt(m2 / samples);
  samples = 0; mean = m2 = 0;
  if (state == CALIBRATING || state == WAIT_SOUND) {
    // Reject isolated impacts and low-frequency rumble. Approximate rising-edge
    // frequency only, not a calibrated measurement of whistle pitch.
    bool tone = crossings >= 30 && crossings <= 230 && now - windowStart < 75000;
    if (sound.ready && currentRms >= sound.threshold) {
      if (!tone || (previousCrossings && abs(int(crossings)-int(previousCrossings)) > 18))
        sound.hits = 0;
      if (tone) sound.window(currentRms);
      previousCrossings = tone ? crossings : 0;
    } else {
      previousCrossings = 0;
      sound.window(currentRms);
    }
    if (sound.ready) state = WAIT_SOUND;
    if (sound.triggered) { state = RUNNING; runStarted = millis(); }
  }
  crossings = 0;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(A0, INPUT);
  if (useStopSwitch) pinMode(D4, INPUT_PULLUP);
  bool escOK = esc.begin(uint32_t(escPeriodUs), uint32_t(escNeutralUs));
  bool servoOK = steering.begin(uint32_t(20000), uint32_t(servoCenterUs));
  pwmReady = escOK && servoOK;
  if (!pwmReady) state = FAULT;
}

void loop() {
  uint32_t now = millis();
  if ((state == CALIBRATING || state == WAIT_SOUND || state == RUNNING) &&
      uint32_t(now - lastCommand) > commandTimeoutMs) stop(FAULT);
  if (inputLength && uint32_t(now - lastByte) > 100) { inputLength = 0; discardLine = true; }
  for (unsigned n = 0; n < 80 && Serial.available(); ++n) {
    char c = char(Serial.read());
    lastByte = now;
    if (c == '\n') {
      if (!discardLine) { input[inputLength] = 0; command(input, now); }
      inputLength = 0; discardLine = false;
    } else if (c != '\r') {
      if (inputLength < sizeof(input) - 1 && !discardLine) input[inputLength++] = c;
      else discardLine = true;
    }
  }
  if (useStopSwitch && digitalRead(D4) == HIGH) stop(FAULT);
  if (state == RUNNING && uint32_t(now-runStarted) >= (lineProfile ? 600000UL : 15000UL))
    stop(STOPPED);
  microphone();
  steeringUs = servoCenterUs;
  throttleUs = escNeutralUs;
  if (state == RUNNING && pwmReady) {
    const int offset = lineProfile
        ? requestedSteer * (requestedSteer < 0 ? 672 : 128) / 25
        : requestedSteer;
    steeringUs = constrain(servoCenterUs + offset, 1150, 1950);
    throttleUs = drivePulseUs(requestedDrive);
  }
  if (pwmReady) {
    bool servoOK = steering.pulseWidth_us(steeringUs);
    bool escOK = esc.pulseWidth_us(servoOK ? throttleUs : escNeutralUs);
    if (!servoOK || !escOK) {
      esc.pulseWidth_us(escNeutralUs);
      steering.pulseWidth_us(servoCenterUs);
      pwmReady = false; stop(FAULT);
    }
  }
  static uint32_t reported = 0;
  if (uint32_t(now - reported) >= 100) {
    char message[96];
    int length = snprintf(message, sizeof(message), "%s,%lu,%u,%u,%u,%u,%u,%d,%d",
        !selected ? "unbound" : (lineProfile ? "car3" : "pstop1"),
        (unsigned long)now, lastSequence, unsigned(state), unsigned(currentRms),
        unsigned(sound.baseline), unsigned(sound.threshold), steeringUs, throttleUs);
    unsigned checksum = 0;
    for (int i = 0; i < length; ++i) checksum = (checksum + uint8_t(message[i])) & 255;
    length += snprintf(message + length, sizeof(message) - length, ",%02x\n", checksum);
    // UNO R4 WiFi routes Serial through the ESP32 UART bridge (NO_USB).
    // Its core UART inherits Print::availableForWrite() == 0, even when ready.
    // A short 115200-baud UART report takes approximately 5 ms every 100 ms.
#if defined(NO_USB)
    const bool canReport = true;
#else
    const bool canReport = Serial.availableForWrite() >= length;
#endif
    if (canReport) {
      Serial.write(reinterpret_cast<uint8_t *>(message), length);
      reported = now;
    }
  }
}
