**English** · [简体中文](STOP_DESIGN_CALCULATION_ZH.md) · [日本語](STOP_DESIGN_CALCULATION.ja.md)

# Tug stop design and calculations

Cars 81 and 82 use A0 for sound, D8/D12 for front sonar, D5 for steering and D6 for the ESC. Hold neutral for at least 3 s, wait for three quiet windows, then require two loud 50 ms windows (RMS 50 / 10). Check the front before pulling. The 300 ms ramp goes from 1240 to 1200 µs on 81 and 1330 to 1100 µs on 82.

## Time and range limits

```cpp
startedAt = micros();

if (phase == Phase::Pulling && uint32_t(micros() - startedAt) >= RUN_US) {
  stopPull("10 second limit");
  return;
}
```

```text
Guard time = 25,000 + 2,000 = 27,000 us
Final ranging cutoff = 10.000 - 0.027 = 9.973 s
```

The ten seconds include acceleration. Unsigned subtraction handles timer rollover. The final 27 ms guard prevents another 25 ms echo wait. A returned echo below 20 cm latches neutral. Missing or out-of-range echoes permit motion. Check for blind spots.

```text
Distance [cm] = echo duration [us] × 0.01715
Echo duration at 20 cm = 20 / 0.01715 ≈ 1,166 us
Echo duration at 400 cm = 400 / 0.01715 ≈ 23,324 us
```

```text
D_required = v × T_response + D_after_neutral + L_front + M
```

Measure approach speed, worst response time, coast after neutral, sensor setback and margin on each car. The nominal 60 ms sampling interval plus 25 ms echo timeout is only a timing estimate. Verify with repeated loaded tests and video. Log neutral and physical standstill separately. Reset only after the area is clear.
