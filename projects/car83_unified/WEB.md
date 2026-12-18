**English** · [简体中文](WEB_ZH.md)

# Car 83 web monitor · Field test build

The December 18 build is pending track validation. Use the [shared UNO sketch](README.md) for both events. The [Windows launcher](Start-Car83.ps1) expects the installed Jetson directories and model files listed in that guide. Verify the host key in your OpenSSH known hosts and use an SSH account with local forwarding enabled. Check the UNO port before driving.

From this directory in PowerShell, replace the example account and hostname. Run one command at a time.

```powershell
.\Start-Car83.ps1 -Race 1 -Target user@jetson.local
.\Start-Car83.ps1 -Race 2 -Target user@jetson.local
```

Preview is the default. For a supervised wheels-up test, append `-Drive` and optionally `-Port /dev/ttyACM0`. Keep the power disconnect accessible. After Open appears, visit [the local monitor](http://127.0.0.1:8783/). Opening it in drive mode can start automatic arming. A single loud RMS window of about 50 ms can trigger motion after calibration. For event 2 confirm the steering centre and provide a valid pillar range.

1. Press STOP. Check fresh STOPPED telemetry, D6 at 1515 µs and physical standstill. Missing telemetry leaves the output unknown.
2. Press RESET and wait for DISARMED. Press ARM only when safe. Keep quiet for about three seconds until WAIT_SOUND.
3. Losing the browser heartbeat for over two seconds requests a stop. Use the physical power disconnect if control or feedback is lost. Stop and exit with Ctrl+C before switching events.

## Pending field checks

- Line tracing is capped at 1615 µs on the Jetson. Verify loaded starting torque, turn tracking, fork memory and the difference between bends and finish bars. A close stop sign exiting the image reduces the default accumulated motion delay from 1.0 to 0.7 s. Measure actual stopping position. PWM feedback does not measure travel.
- Precision stopping uses 1765 µs for approach, 1615 µs from 8 m and a 6 m test stop. A brief far-range dropout requests neutral for up to 450 ms. A consistent recovered range permits first gear only. Validate near-field ranging and braking before attempting the stop line.
- Offline tests covered 67 line tests and 44 precision tests. Replayed stills cannot establish vehicle dynamics. Verify repeated web resets, network loss and sound triggering on the bench. Keep photos, logs and calibration files local.
