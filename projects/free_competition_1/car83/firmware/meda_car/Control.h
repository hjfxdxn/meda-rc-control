#pragma once
#include <stdint.h>

namespace meda {
enum class Mode { Tug, Speed, Free };
enum class State { Idle, Armed, Running, Stopped, Fault };
enum class StopReason { None, Emergency, Timeout, Obstacle, SensorInvalid, NotReady };
enum class StartSignal { None, WhistleA, WhistleB, SpeedCue };

struct Settings {
  Mode mode = Mode::Tug;
  uint32_t runLimitMs = 10000;
  uint32_t maxDistanceAgeMs = 250;
  float stopDistanceMm = 500.0f;
};

struct Inputs {
  bool arm = false;
  bool reset = false;
  bool emergency = false;
  bool detectorsReady = false;
  bool motionReady = false;
  bool distanceValid = false;
  float distanceMm = 0;
  uint32_t distanceAtMs = 0;
  StartSignal start = StartSignal::None; // fresh event, not a latched level
};

class Controller {
 public:
  explicit Controller(Settings settings = Settings()) : settings_(settings) {}
  void tick(uint32_t now, const Inputs& in) {
    // Highest priority. STOP is latched until explicit reset and new arm.
    if (in.emergency) { stop(State::Fault, StopReason::Emergency); return; }
    if (state_ == State::Stopped || state_ == State::Fault) {
      if (in.reset) { state_ = State::Idle; reason_ = StopReason::None; }
      return;
    }
    if (state_ == State::Idle) {
      if (in.arm) {
        if (!ready() || !in.detectorsReady || !in.motionReady) {
          stop(State::Fault, StopReason::NotReady);
        } else if (!distanceHealthy(now, in)) {
          stop(State::Fault, StopReason::SensorInvalid);
        } else if (in.distanceMm <= settings_.stopDistanceMm) {
          stop(State::Stopped, StopReason::Obstacle);
        } else { state_ = State::Armed; }
      }
      return; // a cue present at arming must not start the vehicle
    }
    // Independent of the distance-stop condition; wrap-safe millis subtraction.
    if (state_ == State::Running && uint32_t(now - startedAtMs_) >= settings_.runLimitMs) {
      stop(State::Stopped, StopReason::Timeout); return;
    }
    if (!in.detectorsReady || !in.motionReady) {
      stop(State::Fault, StopReason::NotReady); return;
    }
    if (!distanceHealthy(now, in)) {
      stop(State::Fault, StopReason::SensorInvalid); return;
    }
    if (in.distanceMm <= settings_.stopDistanceMm) {
      stop(State::Stopped, StopReason::Obstacle); return;
    }
    if (state_ == State::Armed && accepted(in.start)) {
      startedAtMs_ = now;
      state_ = State::Running;
    }
  }
  State state() const { return state_; }
  StopReason reason() const { return reason_; }
  bool driveRequested() const { return state_ == State::Running; }
 private:
  bool ready() const {
    // Speed/AI strategies are deliberately not commissioned by this skeleton.
    return settings_.mode == Mode::Tug && settings_.runLimitMs > 0 &&
           settings_.runLimitMs <= 10000 && settings_.maxDistanceAgeMs > 0 &&
           settings_.stopDistanceMm > 0;
  }
  bool distanceHealthy(uint32_t now, const Inputs& in) const {
    return in.distanceValid && in.distanceMm > 0 && in.distanceMm <= 4000 &&
           uint32_t(now - in.distanceAtMs) <= settings_.maxDistanceAgeMs;
  }
  bool accepted(StartSignal signal) const {
    return settings_.mode == Mode::Tug &&
           (signal == StartSignal::WhistleA || signal == StartSignal::WhistleB);
  }
  void stop(State state, StopReason reason) { state_ = state; reason_ = reason; }
  Settings settings_;
  State state_ = State::Idle;
  StopReason reason_ = StopReason::None;
  uint32_t startedAtMs_ = 0;
};
}
