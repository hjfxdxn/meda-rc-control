**English** · [简体中文](STOP_SAFETY_EVIDENCE_ZH.md) · [日本語](STOP_SAFETY_EVIDENCE.ja.md)

# Archived tug safety evidence

Applies only to [f5f065b](https://github.com/hjfxdxn/meda-rc-control/commit/f5f065b). This revision stops on missing echoes or a distance at or below 20 cm. The current sketch permits missing echoes. Do not reuse the old acceptance result.

After neutral, three non-target windows and two matching whistle windows, check the front and start the timer. The ten seconds include the 300 ms ramp. The last 27 ms exclude new sonar requests. Stop remains latched until reset.

```text
Actual stop time = command timer duration
                 + software / PWM update delay
                 + ESC response and mechanical stopping time
```

```text
D_required = v × T_response + D_after_neutral + L_front + M
```

Record each chassis, battery, surface, load, approach speed, response time, coast, sensor offset and margin. For both cars film at least three timer trials and three obstacle trials. Record neutral time, wheel and body stop times, clearance, video link and pass/fail separately. Blank fields in the Japanese form mean evidence is pending.
