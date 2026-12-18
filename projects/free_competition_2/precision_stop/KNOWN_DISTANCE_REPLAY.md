**English** · [简体中文](KNOWN_DISTANCE_REPLAY_ZH.md)

# Known-distance offline replay, 2026-12-04

## Experiment

Eleven saved raw photos from session `09d8d837b2d1` have human front-to-line
distance labels: 15, 11, 8, 7, 6, 5, 4, 3, 2, 1 and 0 m. They are 960 x 544.
The trained real-photo YOLO model locates pillars at confidence >= 0.5. An
experimental OpenCV function refines the central vertical black/white seam
inside each detected pillar using image gradients and robust line fitting.

The 640 x 480 public reference calibration is NOT applied: the capture-mode
conversion is unverified. This experiment instead fits an effective range
coefficient at the preselected 11 m and 6 m observations. The 15 m, 8 m and
7 m complete-pillar observations are held out from coefficient fitting.

Formula: front gap = effective_fx * 2.10 / pixel_separation - 0.09.
This assumes equal pillar depth and the pillar plane at the finish line.
Each extraction method has its own fitted coefficient: YOLO box centres
1045.05194 pixels; OpenCV seam centres 1064.36587 pixels. These coefficients
are not complete camera intrinsics and were not installed in a control config.

## Results

| Actual front gap | Role | YOLO box-centre estimate | OpenCV seam estimate | Seam signed error |
| --- | --- | --- | --- | --- |
| 15 m | Scale check | 14.359 m | 14.668 m | -0.332 m |
| 11 m | Scale fit | 10.998 m | 11.040 m | +0.040 m |
| 8 m | Scale check | 7.992 m | 8.006 m | +0.006 m |
| 7 m | Scale check | 6.997 m | 6.976 m | -0.024 m |
| 6 m | Scale fit | 6.001 m | 5.978 m | -0.022 m |
| 5, 4, 3, 2 m | Invalid | No output | No output | Clipped pillars |
| 1, 0 m | Invalid | No output | No output | No complete detected pair |

On the three range-fit holdouts, box-centre MAE = 0.2175 m and maximum absolute
error = 0.6409 m. Seam-centre MAE = 0.1209 m and maximum absolute error = 0.3320 m.
The seam method improves aggregate error in this small set, but not every frame.
Invalid samples are excluded from MAE and explicitly counted: only 5/11 frames
provide a range, two of those being fit samples.

## Interpretation and limits

- The detector already trained on these photographs. Only the distance-scale
  fitting uses held-out frames; this is not an independent end-to-end test.
- All measurements are from one recording session. Three scale checks do not
  establish general accuracy, especially under different poses or illumination.
- The complete-box gate conservatively rejects top-clipped pillars starting at
  5 m in these photos. No stale estimate is carried into those frames. Recovering
  partial-pillar geometry is future work, not implemented by this experiment.
- Public distortion parameters are not transferred across unverified modes.
  Actual distortion, optical centre, camera attitude and finish-plane offset
  still require validation.
- The yellow arrow points toward the gate midpoint relative to the image centre.
  It is not measured vehicle yaw, a planned trajectory or a motor command.
- No serial port is opened. No firmware is flashed. No production configuration
  changes or simulated vehicle-motion claims are made by the replay.

## Private artifacts

Under the MEDA workspace: `output/known-distance-replay/index.html` provides
local Play/Pause and a frame slider. It needs no server or network connection.
`results.csv`, `report.json`, and 11 annotated JPEGs are stored alongside it.
Green boxes are YOLO outputs; cyan lines are OpenCV seams. Raw photos are
preserved under `output/competition2-real-all/captures/` and are not published.

## Reproduce

Use the private Jetson YOLO environment for prediction, and a Python environment
with OpenCV and NumPy for replay. Pass paths appropriate to the host:

```bash
python predict_known_distances.py \
  --session captures/session_09d8d837b2d1 \
  --weights runs_real/pillar_real_v1/weights/best.pt \
  --output known_distance_predictions.json

python replay_known_distances.py \
  --predictions known_distance_predictions.json \
  --session captures/session_09d8d837b2d1 \
  --output known_distance_replay
```

The replay checks the image SHA-256 hashes against inference inputs. The feature
tests verify a known checker seam, reject a textureless patch and reject clipping.
