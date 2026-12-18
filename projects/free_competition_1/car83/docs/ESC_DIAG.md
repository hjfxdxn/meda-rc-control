**English** · [简体中文](ESC_DIAG_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Car 83 ESC alarm isolation

The TBLE-04S record gives 1560 / 1470 µs onset. The wheels kept turning under power at 1545 µs. The diagnostic was changed to 1515 µs, pending physical verification. Historical forward candidates were 1570 and 1615 µs. Never use 1415 µs as a brake. [Manual](https://d7z22c0gz59ng.cloudfront.net/cms/japan/download/rcmanual/45069.pdf).

Disconnect motor power before flashing. The neutral-only sketch ignores incoming commands and toggles the LED every second. Check 115200 baud output. The following is an **old** example.

```text
NEUTRAL_ONLY uptime_ms=5000 esc_ok=1 servo_ok=1 D6_us=1545 period_us=10000 D5_us=1822
```

An advancing uptime and esc_ok=1 confirm software initialization only. With power isolated check D6 and common ground. Measure D6 and the ESC plug against ground, expecting the configured pulse every 10 ms. Check mode, period and calibration before changing throttle. If only the competition sketch beeps, inspect initialization and serial handling. Keep the wheels raised. Reflash matching race firmware before driving.

```bash
cat ~/car83-competition-20261127/snapshots/competition/live_status.json
```
