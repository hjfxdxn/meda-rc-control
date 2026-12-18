**English** · [简体中文](README_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Free competition 2 — Precision stopping

[Current Jetson entry point](precision_stop/precision_run.py) · [Launch commands](../car83_unified/README.md#jetson-desktop-launch)

Official name: チキチキチキンレース.

[Official rules](https://sites.google.com/edu.teu.ac.jp/applied-creative-mech2026/自由競技2).

Status (2026-12-10, summarizing tests on 2026-12-04): car 83's separate
[precision stopping prototype](precision_stop/README.md) now includes real-photo
YOLO fine-tuning, offline OpenCV seam ranging and local replay tools. The original
24-epoch synthetic model received 24 additional real-photo fine-tuning epochs.
See [measured results and limits](precision_stop/RESULTS_20261204.md).
The revised cap2 capture/steering firmware compiles but has not been flashed or
physically validated. Autonomous precision stopping remains unfinished.
Photographs, recordings, annotations, datasets and weights are not included in this update.

## Rules

- The nominal run is 15 m. Declare the running distance before the competition and obtain judge confirmation; do not change it during competition.
- Stop before the line. Measure the gap from the vehicle's front to the line. Any vehicle part touching or crossing the line disqualifies the run.
- The closest valid stop wins; equal stopping positions are ranked by time. Another paragraph mentions time-based points without giving a formula: confirm with organizers.
- Exceeding 15 seconds disqualifies the run.
- Detect two black-and-white checkerboard pillars using onboard monocular camera imagery and AI. Infer the stopping-line position and distance from them. The page specifies a pillar distance of 1.5 m; confirm exact geometry.
- Direct distance-measuring sensors are prohibited. Do not use ultrasonic, LiDAR or other direct-ranging sensors as this event's control input.
- Start on either A or B sound of the Molten RA0020 electronic whistle. Automatic start must occur within one second of the signal.
- Manual-reset fallback is allowed only when an automatic-start system is genuinely equipped. Hold reset until the signal, release it, and wait at least one second before driving. Starting earlier in this fallback mode disqualifies.
- Leaving the course, touching or guiding the vehicle after starting, or unauthorized external remote control is prohibited. Follow the designated hardware requirements.
- Venue: outdoor Creation Lane Circuit between Experiment Building A and the parking area. The general schedule says 14:00 in period 3; the lesson-9 pre-event section says 13:45. Confirm the applicable time.

## Development plan

1. Confirm pillar dimensions, spacing reference, line placement and front-bumper measurement reference.
2. Calibrate the monocular camera and its rigid pose on the car. Record the offset between camera and vehicle front.
3. Collect and label pillar images at measured distances and lighting conditions; develop the AI detector and evaluate its errors.
4. Estimate line distance from calibrated image geometry and recognized markers. Do not equate detection confidence with distance accuracy.
5. Measure actual speed and stopping response with camera-based observations and offline ground truth. ESC neutral alone does not prove the vehicle has stopped.
6. Implement a separate state machine for waiting, sound start, approach, deceleration, stop and fault; define marker-loss behavior before powered tests.
7. Verify first with recorded images and power disconnected, then supervised controlled runs. Log estimated distance, commands, elapsed time and final front-to-line gap.

The camera-to-Jetson-to-USB-to-UNO-to-servo/ESC architecture can be reused conceptually. Competition 1's black-line/arrow decisions and finish detector do not establish compliance with this event.
