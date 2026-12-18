**English** · [简体中文](COMPETITION_PROGRAM_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Car 83 competition program — 2026-11-27

Current hardware status: the UNO last received the **1515 us neutral-only diagnostic**, not the competition sketch. The local competition candidate uses 1515/1570/1615 us and is not deployed. Latest serial recovery changes are also local-only. See [daily record](UPDATE_20261127_ZH.md) and [recovery behavior](SERIAL_RECOVERY.md).

Update: the user requested promotion of simulation candidates to real-car testing.
`competition_run.py` now uses `competition_vision.py`, `competition_policy.py`, and
`vehicle_geometry.py`. Background calibration starts automatically on a connected
run and after an ordinary stop/reset. Fault recovery stays DISARMED until A; use `--manual-arm` to retain A-key preparation. Full-course simulation
is NOT passed (latest trial stopped after approximately 11.74 m before the first merge).
Projection defaults are provisional and must be calibrated to the physical camera.

This is a separate runnable implementation for free competition 1. It combines the
existing OpenCV path extractor and trained YOLO26n detector with a traffic policy,
adaptive microphone start and dedicated UNO firmware. Software checks are not
physical course acceptance. The older camera preview and bench firmware remain available.

## Files and wiring

- Jetson entry: `sbc/competition_run.py`.
- Traffic policy and v2 protocol: `sbc/competition_control.py`.
- Arduino sketch: `firmware/car83_competition/car83_competition.ino`.
- Keep `CompetitionConfig.h` and `SoundGate.h` beside that sketch.
- Microphone analog output AO: A0; steering signal: D5; ESC signal: D6.
- Share signal ground. Power servo and ESC from the established vehicle supply.
  USB connects Jetson to UNO; USB alone is not a servo power supply.
- A hardware stop switch is not currently fitted. `useStopSwitch=false` matches that
  setup. The optional D4 normally closed stop contact is enabled only after installation.

The new program uses protocol **v2** and must be paired with the new sketch. The old
`meda_car` sketch and `camera_preview.py` use v1 and are not interchangeable with it.

## Start sequence

1. Upload the new sketch with Arduino IDE, board **Arduino UNO R4 WiFi**. Close Serial Monitor.
2. Close the previous camera process. Only one program may own the camera/USB port.
3. Start the new Jetson program. It first warms up YOLO and resets the UNO to neutral.
4. Calibration starts automatically. Keep the normal background sound
   present for approximately three seconds; do not play the start sound yet.
5. Wait for **WAIT_SOUND**. Play the electronic start sound. Two successive loud
   windows trigger RUNNING; the vision policy then selects steering and throttle.
6. **Space** latches stop. **R** resets an ordinary stopped session. After a fault, R retries/resets communication and stays DISARMED; press **A** to start fresh calibration.
   **Q**, Escape, closing the window, or Ctrl+C requests stop. Link loss exceeding
   350 ms makes the UNO latch FAULT. Reconnection alone does not restart it.

The detector uses AC RMS, removing the microphone DC bias, in approximately 50 ms
windows. The threshold is:

```text
max(background_RMS * 1.5, background_RMS + 8, 10)
```

All values are **12-bit ADC counts**, not dB. Examples: background 5 gives threshold
13; background 20 gives 30; background 100 gives 150. Three quiet windows after
calibration are required before two successive loud windows can trigger. There is
no frequency filter: a clap or impact can also start the car. Background measurement
is frozen for that armed session. Press R then A if ambient noise changes substantially.

Tune `soundRatio` and `soundMargin` in `CompetitionConfig.h` if needed. Lowering
either makes triggering easier. The window reports current RMS, baseline, threshold,
UNO state, D5 pulse and D6 pulse. The physical microphone and electronic whistle
still require an actual test; the host sound test exercises the decision logic only.

## Jetson commands

From the copied `projects/free_competition_1/car83` project directory, camera-only:

```bash
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/competition_run.py \
  --camera 0 --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0
```

Press **F** in camera-only mode to simulate a start and inspect the policy. It sends
no actuator commands. In connected mode F does nothing; start requires the microphone.

Connected operation after the new firmware is uploaded:

```bash
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/competition_run.py \
  --camera 0 --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 \
  --drive --serial-port /dev/serial/by-id/usb-Arduino_UNO_WiFi_R4_CMSIS-DAP_F412FA705D80-if01
```

Use the actual USB by-id path if the board differs. For SSH without a desktop, add
`--headless --arm`: calibration starts automatically after setup, followed by sound
waiting. Ctrl+C stops the process. Otherwise run in the Jetson remote desktop so the
OpenCV window can open. Do not modify the shared Conda base or yolo environment.

If using the existing `~/car83-training-20261120` directory, the model currently lives
at `screen_adaptation_v2_focus24/screen_yolo26n_v2_focus24.pt`; substitute that path.
Copy all changed SBC modules together, not just the entry script.

## Control rules

| Observation | Action |
|---|---|
| Sound has not triggered | Request neutral and steering center |
| Valid ordinary line | Follow observed path and remember direction for the next fork |
| Fork without valid direction | Request neutral |
| Stop sign | Confirm approach, image-edge exit and commanded travel time; then request neutral for the configured hold |
| Signal | Stop while the signal is visible; wait for stable green and hold completion |
| Slow signs | Two separate sign-passage events toggle entry and exit |
| No-entry sign | Associate with the selected road; ambiguity or a blocked route requests neutral |
| Lost line | Request neutral; ten seconds without completed recovery latches expired |
| Slow frame | Processing over 250 ms requests neutral |
| Goal | Former red-line/count inference disabled; new goal detection not implemented |

Colored transverse lines are no longer required. Sign passage uses image evidence and
commanded movement time, not measured odometry. See [revised course details](REVISED_COURSE_ZH.md).
The selected observed route is solid green; dashed extensions are display-only.

## Parameters requiring physical validation

| Parameter | Candidate value | Status |
|---|---:|---|
| Steering center / left / right | 1822 / 1150 / 1950 us | Reused configuration; verify linkage |
| ESC neutral / slow / cruise | 1515 / 1570 / 1615 us | Local candidate, not deployed or physically accepted |
| ESC / servo periods | 10000 / 20000 us | Existing setup; ESC period still needs confirmation |
| Stop hold | 2 seconds | Software dwell, not proof of standstill |
| Sign passage delay | 0.6 seconds plus internal 0.4-second confirmation | Commanded-time approximation |

The earlier 1545 us neutral was reported to sustain motor drive. Do not treat it as
verified neutral. The recorded 1560 us forward onset and 1470 us reverse onset imply
1515 us only as an arithmetic midpoint, not a calibrated neutral interval. There is
no reverse or active braking command in this controller. The proposed 1415 us reverse
value has not been enabled. Calibrate neutral before running the competition candidate.

Use `--stop-hold` and `--sign-pass-seconds` for the current sign-only policy. Old
`--stop-line-y` and `--goal-after-stops` arguments were removed. Geometry defaults are
camera height 0.30 m, pitch 18.33 degrees, focal length 440 px, wheelbase 0.26 m and
lookahead 0.60 m; these are simulation-derived, not measured installation values.

## Protocol and verification

```text
Jetson -> UNO: v2,sequence,mode,steering_degrees,drive_level,checksum\n
UNO -> Jetson: car2,uptime_ms,sequence,state_id,rms,baseline,threshold,d5_us,d6_us,checksum\n
```

Checksum is the low byte of the ASCII sum before the final comma, as two hexadecimal
digits. Modes: idle, arm, run, stop, reset. Non-run modes require zero steering/drive.
State IDs: 0 DISARMED, 1 CALIBRATING, 2 WAIT_SOUND, 3 RUNNING, 4 STOPPED, 5 FAULT.
Out-of-order, malformed and invalid-checksum commands do not refresh the watchdog.
RESET is an explicit neutral-only sequence resynchronization point.

Validation on 2026-11-27: UNO R4 WiFi compilation (57,376 bytes flash, 7,064 bytes
RAM), 45 Python tests including the headless runner handshake/disconnect tests, and
the existing synthetic path replay checks passed. The actual firmware also ran
against mock ADC/PWM/serial APIs on Jetson, covering sound arming, neutral/slow/cruise,
checksum rejection, watchdog and stop/fault latches. A separate sound-window test
checked ratio, margin, floor, quiet readiness and consecutive-hit behavior. These
tests do not access the camera or UNO and do not verify real microphone acoustics.

An isolated copy exists at `/home/mech/car83-competition-20261127`. Earlier versions
were uploaded and acknowledged in neutral. The final hardware change was the 1515 us
diagnostic firmware: two separate 15-second reads each received 15 valid reports,
including after port close/reopen. Software telemetry does not measure the physical
PWM waveform. Optional flash readback verification failed; uploader success and
runtime telemetry were used instead. The latest recovery fixes are not on Jetson.

UNO R4 WiFi UART compatibility: NO_USB builds must not gate reports on
`Serial.availableForWrite()`, which inherits a constant zero in this core. Reports
are sent as short UART writes every 100 ms; native USB retains its queue check.
