#pragma once
#include <Arduino.h>
#include <stdio.h>
#include <string.h>

// Vision requests are telemetry until the driving controller is commissioned.
struct VisionReceiver {
  char buffer[64] = {};
  size_t used = 0;
  bool collecting = false;
  bool fresh = false;
  bool motorTest = false;
  bool following = false;
  int branch = 0;  // -1 for an agreed left branch, +1 for right.
  uint32_t lastByte = 0, lastValid = 0;
  unsigned sequence = 0;
  int steerDegrees = 0, speedMmS = 0;

  bool consume(char c, uint32_t now) {
    if (collecting && now - lastByte > 100) collecting = false;
    if (!collecting) {
      if (c != 'v') return false;
      used = 0;
      collecting = true;
    }
    lastByte = now;
    if (c == '\n') {
      buffer[used] = 0;
      collecting = false;
      accept(now);
    } else if (used + 1 < sizeof(buffer)) {
      buffer[used++] = c;
    } else {
      // Discard the oversized frame through its newline.
      buffer[0] = 0;
    }
    return true;
  }

  void expire(uint32_t now) {
    if (fresh && now - lastValid >= 350) {
      fresh = false;
      steerDegrees = speedMmS = 0;
      Serial.println("vision,timeout");
    }
  }

  void accept(uint32_t now) {
    char *end = strrchr(buffer, ',');
    if (!end || strlen(end + 1) != 2) return;
    uint8_t sum = 0;
    for (char *p = buffer; p < end; ++p) sum += uint8_t(*p);
    char expected[3];
    snprintf(expected, sizeof(expected), "%02x", sum);
    if (strcmp(end + 1, expected)) return;
    *end = 0;
    char arrow[9], route[10], extra;
    unsigned long seq;
    long steer, speed;
    if (sscanf(buffer, "v1,%lu,%8[a-z],%9[a-z],%ld,%ld%c",
               &seq, arrow, route, &steer, &speed, &extra) != 5) return;
    if (seq > 65535 || steer < -25 || steer > 25 || speed < -1000 || speed > 1000) return;
    if (strcmp(arrow,"unknown") && strcmp(arrow,"left") && strcmp(arrow,"right")) return;
    bool stop = !strcmp(route,"undecided") || !strcmp(route,"lost");
    if (stop && (steer || speed)) return;
    const bool test = !strcmp(route,"test") && !strcmp(arrow,"unknown") && steer == 0 && speed == 0;
    if (!test && !stop && strcmp(route,"follow") &&
        (strcmp(route,arrow) || (strcmp(route,"left") && strcmp(route,"right")))) return;
    uint16_t delta = uint16_t(seq - sequence);
    if (fresh && (delta == 0 || delta >= 32768)) return;
    motorTest = test;
    following = !strcmp(route, "follow");
    branch = !strcmp(route, "left") ? -1 : !strcmp(route, "right") ? 1 : 0;
    sequence = seq;
    steerDegrees = steer;
    speedMmS = speed;
    fresh = true;
    lastValid = now;
    Serial.print("ok,");
    Serial.println(sequence);
  }
};
