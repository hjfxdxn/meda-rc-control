**English** · [简体中文](AUTO_TRIM_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Temporary steering trim and backlash

Enable --auto-trim only for supervised tests. Without --drive the program sends no UNO commands. Without auto-trim, driving requires confirmed steering calibration. The starting reference is D5 in a DISARMED ps1/pstop1 report, typically 1822 µs. It does not establish mechanical centre.

## Estimation

Limit D6 to 1615 µs. Probe only in RUNNING beyond 8 m with fresh telemetry, valid paired pillars and seams, D5 tracking the previous request and D6 reporting forward. Require about 1.2 s of consistent evidence, at least 3 cm of estimated progress and a small stable image error.

Change by 2 µs at intervals of at least 0.5 s. The backlash budget defaults to 8 µs (range 0–20), then one more step precedes evaluation. Cancel unverified changes on sign reversal and wait at least 2 s. Hold inside tolerance. Require at least 20% stable improvement, otherwise roll back and extend cooldown. Discard pending probes on invalid vision, telemetry or steering feedback, stop or approach to 8 m.

Temporary trim is limited to ±30 µs, visual correction to ±50 µs and total offset to ±80 µs. Inspect the linkage if the limit is reached. Camera alignment, initial yaw and lateral displacement can mimic steering error.

## Storage and operation

trim_candidate.json remains unconfirmed. The program neither overwrites steering_trim.json nor loads the candidate on the next launch. R drops unverified changes while retaining accepted compensation for this process.

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python precision_run.py \
  --weights runs_real/pillar_real_v1/weights/best.pt --camera 0 \
  --drive --serial /dev/ttyACM0 --experimental-ranging --auto-trim --backlash-us 8
```

After stable vision and telemetry, let the background calibration finish. Use --manual-arm for A key arming. Space stops, R resets, A rearms and Q exits. The 8/6 m slow/stop thresholds and 15 s limit remain active. The original 25 tests used simulated backlash. Physical play still needs measurement.

## Photos

The first fresh RUNNING report starts a session. Forward requests save a raw and preview pair every second and stopping adds a transition pair. Under the output directory, photos/session_<id>/ contains frames.jsonl and capture_status.json. Predictions are not ground truth. Use --photo-interval 0.5 or --no-photos. The minimum interval is 0.2 s. A bounded writer may drop samples. Storage errors or less than 256 MiB free trigger PHOTO_WARNING. Wait for normal shutdown before removing power.
