**English** · [简体中文](PROJECT_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Free Competition 2: Monocular Vision for Precision Stopping

Current status (updated 2026-12-10; tests on 2026-12-04): the initial 24-epoch synthetic model received 24 more epochs with real photos. On a separate same-day 30-image session, at confidence 0.5 and matching IoU 0.5, correct detections increased from 2/37 to 36/37 and false/duplicate detections fell from 9 to 1. OpenCV seam ranging was checked offline with a separate range-fit split; three check images gave 0.121 m MAE. This is not independent detector validation or proof of precise stopping. See [results](precision_stop/RESULTS_20261204.md). Current cap2/ccap2 source adds parked steering trim and visual steering, but only the earlier cap1 firmware was flashed. cap2 compilation and host tests passed; deployment and physical validation remain pending. Photographs and weights are kept private. Earlier status tables below are historical.

Updated: 2026-12-04

Measurement update: course length 15 m; squares 25 x 25 cm; pillar width 50 cm and overall height 126 cm; clear inner spacing 160 cm, giving 210 cm center spacing. Configuration has been updated. Initial defaults and training status below remain development-history records; see [measurement record](MEASUREMENTS_20261204.md) for the current dimensions. The initial model used older geometry; the subsequent real-photo run included corrected synthetic geometry. A two-column checkerboard has only one column of interior corners, so the existing generic PnP branch cannot directly handle it; feature design and camera calibration remain pending.

Chinese version: [PROJECT_ZH.md](PROJECT_ZH.md)

## 1. Project objective

This project targets Free Competition 2, “チキチキチキンレース.” A Jetson Orin Nano and an onboard monocular camera detect black-and-white checkerboard pillars near the finish, estimate the distance from the front of the vehicle to the stopping line, and ultimately command an Arduino UNO R4 WiFi to control the steering servo and ESC. The intended sequence is electronic-whistle start, autonomous approach, deceleration, and stopping before the line.

The project is maintained separately from Free Competition 1's black-line following, arrow-based branch selection, and traffic-sign control. Detection and ranging prototypes exist; physical closed-loop stopping has not been completed.

## 2. Competition constraints

| Item | Published requirement or unresolved detail |
| --- | --- |
| Travel distance | Nominally 15 m; declare the distance before the event and obtain judge approval. Do not change it after the competition starts. |
| Start | Either specified electronic-whistle sound A or B; automatic motion must begin within one second of the signal. |
| Stopping position | Stop before the line. The gap is measured from the vehicle's front. Any part touching or crossing the line disqualifies the run. |
| Ranking | The closest valid stop wins; equal positions are ranked by time. Another paragraph mentions time-based points but provides no formula. |
| Time limit | The current page disqualifies runs exceeding 15 seconds. |
| Vision input | Use an onboard monocular camera and AI to recognize two checkerboard pillars and infer the stopping-line position and distance. |
| Pillar separation | The page specifies 1.5 m but does not define center-to-center versus clear spacing. Confirm the reference points on site. |
| Sensors | Direct-ranging sensors are prohibited. Conditions for using an IMU or other additional sensors have not been confirmed. |
| External control | External remote control or human assistance during a run is prohibited unless approved beforehand. |

The pre-event report identifies changing sunlight, pillars leaving the camera field of view at close range, emergency stopping, and checks of automatic starting and stopping. Course distance and the time limit remain discussion items; verify the rules again before competing.

## 3. Architecture and responsibilities

```mermaid
flowchart LR
    C[Monocular camera] --> Y[YOLO26n pillar detection]
    Y --> G[OpenCV features and geometric ranging]
    G --> F[Distance and speed based controller]
    F --> U[USB serial to UNO R4 WiFi]
    U --> S[Steering servo]
    U --> E[ESC and motor]
```

- **YOLO26n:** Locates pillars and provides image regions. It does not directly provide reliable metric distance.
- **OpenCV:** Corrects lens distortion, extracts checkerboard corners, and performs geometric ranging and PnP pose diagnostics.
- **Jetson controller — pending:** Uses valid distance, actual speed, latency, and stopping response to determine steering and drive requests.
- **UNO firmware integration — pending:** Handles commands, watchdog behavior, telemetry, and servo/ESC pulse output for this project.

No monocular depth-estimation network is being trained. Pillar detection requires training; geometric ranging requires measured dimensions and camera calibration.

## 4. Implementation status

| Feature | Status |
| --- | --- |
| Separate Competition 2 code directory | Created |
| Jetson SSH connection and upload | Completed |
| Synthetic checkerboard-pillar dataset | Generated: 600 training, 100 validation, and 100 separate test images |
| YOLO26n pillar fine-tuning | Started on the Jetson GPU with a target of 24 epochs. The latest recorded check was epoch 6/24; this is not a completion claim. |
| Training checkpoints | Confirmed that best.pt and last.pt were saved |
| Browser approach simulator | Runs, accepts parameter changes, and exports images and YOLO labels |
| Camera detection and approximate ranging | Implemented; distance accuracy on physical pillars is unverified |
| Checkerboard corners and IPPE PnP | Diagnostic implementation exists; physical corner and pose validation remains pending |
| Mathematical unit tests | Four passed: known projection, invalid pair, stop conditions, and braking envelope |
| Camera and physical-geometry calibration | Pending |
| Closed-loop simulation using YOLO on browser images | Pending |
| Competition 2 sound start, serial actuation, and physical stopping | Pending. The current preview does not open a serial port or drive the vehicle. |

Use the Jetson's `training.status`, `training.log`, and result files for current progress. Its system date was incorrect when checked. The task date in the project directory identifies this work; device file timestamps should not be interpreted as the actual training date.

## 5. Distance estimation

### 5.1 Approximate ranging from pillar separation

When the camera approximately faces the pillars squarely and the corresponding reference points have the same camera-frame depth:

\[
Z=\frac{f_x B}{u_R-u_L}
\]

Here, `fx` is focal length in pixels, `B` is the physical separation between corresponding reference points, `uL/uR` are undistorted horizontal image coordinates, and `Z` is depth along the camera's optical axis.

The current implementation approximates those points using detection-box centers and requires two complete pillars with similar box heights. Box centers are not fixed physical features: yaw, occlusion, and detector jitter can introduce errors. Invalid or incomplete pairs do not reuse a previous distance.

An approximate front-to-line gap additionally subtracts the camera-to-front offset and the distance by which the pillar plane lies beyond the line. This simplified conversion assumes approximate alignment. A full conversion requires camera mounting extrinsics and stopping-line geometry.

### 5.2 Checkerboard corners and PnP

`features.py` searches each detection region for internal checkerboard corners and uses known square dimensions and camera intrinsics for planar IPPE PnP. It reports optical-axis depth, camera-to-checkerboard-plane distance, and reprojection error.

The implementation rejects negative depth and reprojection error above 2 px. A small reprojection error does not establish accurate physical distance. Printed grid dimensions, square sizes, planar pose ambiguity, and corner ordering still require validation. PnP results are reported separately and do not directly command motion.

### 5.3 Field-of-view loss near the finish

At short distances, one or both pillars may leave the image, invalidating pair-based ranging. Further work must establish whether a single pillar's checkerboard remains observable and ensure deceleration before reliable observations are lost. Target disappearance must not be interpreted as reaching the stopping line, and the last valid distance must not be extrapolated indefinitely.

## 6. Parameters requiring measurement and calibration

The following are configuration defaults, not measured results or official competition dimensions.

| Parameter | Current default | Required action |
| --- | --- | --- |
| Image resolution | 960 × 540 | Keep calibration and capture resolution consistent |
| fx / fy | 640 / 640 px | Replace with calibrated values |
| cx / cy | 480 / 220 px | Replace with calibrated values |
| Distortion coefficients | All zero | Calibrate; do not assume a distortion-free lens |
| Pillar center spacing | 1.5 m | Confirm the specified endpoints and measure |
| Pillar face width / height | 0.20 / 0.80 m | Measure the actual pillars |
| Checkerboard columns / rows | 4 / 8 squares | Match the printed pattern; these are square counts, not internal-corner counts |
| Camera height | 0.25 m | Measure and record camera pitch |
| Camera-to-front offset | 0.09 m | User measured on 2026-12-04 |
| Pillar plane beyond stopping line | 0 m | Measure their relative placement |
| Stopping margin | 0.25 m | Adjust using measured error and stopping repeatability |
| Control latency | 0.20 s | Measure image, processing, serial, and actuation delays |
| Deceleration | 0.5 m/s² | Measure on the vehicle; this is not an ESC guarantee |
| Cruise speed | 1.0 m/s | Simulation target only; it does not map directly to a fixed pulse width |

`geometry_confirmed` and `camera_calibrated` both default to `false`, keeping the current advisory speed at zero. Do not set them to `true` merely to obtain nonzero output.

## 7. Training and evaluation plan

The initial run fine-tunes generic YOLO26n weights for one class, `checker_pillar`, separately from Competition 1's seven-class sign model. Synthetic variations include distance, lateral offset, yaw, brightness, blur, and backgrounds, including negative and single-pillar scenes.

The webpage and dataset generator share geometry configuration but do not use the same pixel-level renderer. The checkerboard faces are simplified and do not fully reproduce pillar side faces, outdoor surfaces, or real shadows.

Synthetic validation mAP indicates whether the training pipeline is learning; it does not establish physical stopping capability. The next stages are:

1. Photograph the real pillars at different distances, offsets, lighting conditions, and occlusions.
2. Split training and test data by recording session, avoiding adjacent video frames in both sets.
3. Evaluate pillar recall, false detections, and ranging error separately. Accurate detection does not imply accurate distance.
4. At known distances, record estimates, absolute errors, stability, and the nearest reliably observable distance.
5. Measure stopping response before full driving validation.

## 8. Planned stopping controller

Planned states: `WAIT_FOR_SOUND → APPROACH → DECELERATE → STOPPED`, with abnormalities transitioning to `FAULT`.

An idealized stopping-distance budget can guide controller design:

\[
d_{required}=v\tau+\frac{v^2}{2a}+d_{margin}
\]

Here, `v` is actual speed, `tau` is control latency, and `a` is measured effective deceleration. The current `geometry.py` uses this relationship to calculate advisory speed. It does not include actual speed feedback, a complete state machine, or UNO actuation.

For car 83, the previously selected 1515 µs neutral and 1615 µs forward command remain values requiring physical verification. Pulse width is not speed, and a neutral command does not prove that the vehicle has stopped. Before integrating the ESC into Competition 2, confirm that neutral produces no sustained driving force and measure deceleration and stopping distance.

## 9. Files and operating instructions

Local directory: `meda-upload/projects/free_competition_2/precision_stop/`

Jetson directory: `/home/mech/free-competition2-20261204/precision_stop/`

| File | Purpose |
| --- | --- |
| config.json | Geometry, camera, and reference braking parameters |
| generate_dataset.py | Synthetic images, labels, and provenance |
| train.py / start_training.sh | Fine-tuning entry point and background-task status |
| features.py / geometry.py | Corners, PnP, approximate ranging, and advisory speed |
| camera_preview.py | Camera detection, ranging diagnostics, and status output |
| index.html / serve_sim.py | Browser simulation and loopback-only server |
| test_geometry.py | Mathematical tests |

### Monitor the existing training run

In an authenticated Jetson terminal:

```bash
cd /home/mech/free-competition2-20261204/precision_stop
cat training.status
tail -f training.log
```

Pressing Ctrl+C while running `tail` stops log viewing, not the background training process. Do not restart the training script merely to check progress.

Actual output paths for the initial run:

```text
runs/detect/runs/pillar_bootstrap_24/results.csv
runs/detect/runs/pillar_bootstrap_24/weights/best.pt
runs/detect/runs/pillar_bootstrap_24/weights/last.pt
```

### Run camera preview after training

In a terminal within the Jetson graphical desktop:

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --weights runs/detect/runs/pillar_bootstrap_24/weights/best.pt \
  --camera 0
```

For plain SSH, append `--headless`. Images and status are saved to `preview/latest.jpg` and `preview/status.json`; the webpage does not publish them. Confirm the actual camera index from the connected devices.

### Open the simulator on the computer

From the local `precision_stop` directory:

```bash
python serve_sim.py --port 8873
```

Visit <http://127.0.0.1:8873/>. Use `Start approach`, `Pause`, and `Reset`. Adjust lateral offset, yaw, speed, and lighting, or save an image and its labels.

The webpage uses simulation ground truth to drive its reference braking model. It does not run YOLO or receive Jetson control commands, and does not demonstrate successful vision-based closed-loop control.

## 10. Information security and deployment scope

- The webpage binds only to `127.0.0.1` and serves only `index.html` and `config.json`. It is not exposed to the LAN or Internet.
- Project directories, camera images, datasets, logs, passwords, and SSH private keys are not published by the server.
- The current SSH key disallows forwarding. Its permissions were not expanded, and the unsuccessful tunnel approach is not used.
- Synthetic generation and training run locally and on the Jetson. This work has not been uploaded to GitHub.
- The existing separate Python environment is used; no system upgrade or modification to shared course environments is performed.
- This project has not flashed the UNO or sent vehicle drive commands.

## 11. Next validation milestones

1. Check the actual completion status of the 24-epoch run and evaluate the separate test set.
2. Confirm real pillar appearance, dimensions, separation, and stopping-line placement.
3. Calibrate the camera and validate approximate ranging and PnP at known static distances.
4. Add real photographs and evaluate short-range views, sunlight, and occlusion.
5. Verify ESC neutral, braking, and communication-loss stopping, then implement the dedicated Competition 2 control loop.

The project should only be described as a competition-ready automatic stopping system after physical ranging and driving validation are complete.
