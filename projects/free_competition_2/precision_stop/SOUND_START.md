**English** · [简体中文](SOUND_START_ZH.md)

> The December 11 notes below describe the separate sketch. The unified firmware uses one RMS window of about 50 ms and 1765 µs for level 2. See the [current test guide](../../car83_unified/WEB.md).

> For the current Car 83 build, use the [unified firmware and launch guide](../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Sound-triggered precision-stop trial

On December 11 the separate car83_precision firmware returned 121 DISARMED reports across two serial opens, D5 1822 µs and D6 1515 µs. No ARM or RUN was sent. The test used precision_run.py, precision_session.py, precision_protocol.py and precision_policy.py with ps1/pstop1. Wire microphone AO to A0, steering to D5 and ESC to D6 with common ground.

## Sequence and safeguards

Open camera and model, send neutral RESET and check centre and stable pillar range. After ARM, calibrate for about 3 s at neutral. Three quiet windows lead to WAIT_SOUND. The original gate used max(bg × 1.5, bg + 8, 10) and two loud 50 ms windows. Other loud sounds can trigger it. The current unified firmware also uses RMS alone.

Slow at 8 m and latch stop at 6 m or loss of range. Keep this margin until near-field calibration. The 15 s deadline, 100 ms host interval, 250 ms vision timeout, 500 ms telemetry timeout and 350 ms board watchdog apply to this record. Measure physical coast. D6 levels are 1515, 1615 and 1665 µs.

Confirm straight wheels, save steering_trim.json and match servoCenterUs in PrecisionConfig.h. Steering correction is limited to ±80 µs. [Temporary trim](AUTO_TRIM.md) is an optional supervised alternative.

## Observe without serial

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python precision_run.py \
  --weights runs_real/pillar_real_v1/weights/best.pt --camera 0
```

Use 960×544, 2.10 m pillar spacing and 0.09 m front offset. Do not transplant the public 640×480 profile.

## Supervised motion

Disconnect motor power before flashing. Confirm neutral, steering, port and low-speed direction first.

```bash
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python precision_run.py \
  --weights runs_real/pillar_real_v1/weights/best.pt --camera 0 \
  --drive --serial /dev/ttyACM0 --experimental-ranging
```

This enables experimental ranging. Use --manual-arm for A key arming. Space stops, R resets and A rearms. Q, Esc, window close or Ctrl+C stop and exit. Restart after serial I/O failure. Use Ctrl+C with --headless. Keep precision_logs private.
