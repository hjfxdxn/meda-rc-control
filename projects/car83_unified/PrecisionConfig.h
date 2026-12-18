#pragma once
// Supervised precision-stop integration. PWM offsets are not measured speed.
constexpr unsigned escPeriodUs = 10000;
constexpr int escNeutralUs = 1515;
constexpr int servoCenterUs = 1822; // Replace after physical centre calibration.
constexpr int drivePulseUs(int level) {
  return level == 2 ? 1665 : level == 1 ? 1615 : escNeutralUs;
}
constexpr unsigned backgroundWindows = 60;
constexpr float soundRatio = 1.5f, soundMargin = 8.0f, soundFloor = 10.0f;
constexpr unsigned soundHits = 2, soundQuietWindows = 3;
constexpr unsigned commandTimeoutMs = 350;
constexpr bool useStopSwitch = false; // No external switch is currently fitted.
static_assert(servoCenterUs >= 1700 && servoCenterUs <= 1900, "Verify centre calibration");
