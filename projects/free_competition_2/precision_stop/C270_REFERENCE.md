**English** · [简体中文](C270_REFERENCE_ZH.md)

# C270 public reference calibration

## Status on 2026-12-04

`config.c270-reference-640x480.json` is an observation-only reference profile.
It does not replace `config.json`. `camera_calibrated` and `geometry_confirmed`
remain false, so the existing preview produces zero advisory driving speed.
No UNO commands are sent by `camera_preview.py`.

The user identifies the camera as Logitech C270n. Jetson reports USB ID
`046d:0825`, Logitech Webcam C270, matching the public calibration entry.
Matching the USB identity does not validate this individual camera's accuracy.
The measured camera-to-front longitudinal offset is 0.09 m.

## Source and values

[FIRST Tech Challenge calibration source](https://github.com/FIRST-Tech-Challenge/FtcRobotController/blob/master/TeamCode/src/main/res/xml/teamwebcamcalibrations.xml)
credits Noah Andrews, 2019-03-13, using 3DF Zephyr. Its commented C270 entry
documents values included in the SDK:

- Resolution: 640 x 480.
- fx = fy = 822.317 pixels.
- cx = 319.495, cy = 242.502 pixels.
- OpenCV distortion order: k1, k2, p1, p2, k3, k4, k5, k6.
- Distortion: [-0.0449369, 1.17277, 0, 0, -3.63244, 0, 0, 0].

[FTC calibration documentation](https://ftc-docs.firstinspires.org/en/latest/programming_resources/vision/camera_calibration/camera-calibration.html)
lists C270 at 640 x 480 and explains resolution-specific calibration.

## Actual capture resolution

The previous program requested 960 x 540, but the device negotiated 960 x 544.
Recovered raw images are 960 x 544; the GUI resized them to 960 x 540 for display.
V4L2 advertises 960 x 544, not 960 x 540. A camera-only probe confirmed native
640 x 480 and 960 x 544 frames. The 640 x 480 reference can therefore be selected
explicitly without guessing a transformation.

A stationary cross-mode feature check found only 13 affine inliers, below the
required 30. A same-mode before/after check found 63 inliers. No conversion between
the capture modes was accepted. Do not stretch old images to 640 x 480 and claim
that their calibration now matches; sensor crop and field of view remain relevant.

## Existing labelled distance audit

Five complete-pillar frames are available at labelled front gaps 15, 11, 8, 7 and
6 m. With 2.10 m centre spacing and a 0.09 m front offset, their reviewed horizontal
box centres imply focal values of 1085.04, 1045.63, 1044.00, 1053.37 and 1041.10
pixels respectively in the old capture mode. These are diagnostics assuming equal
pillar depth and the pillar plane at the finish line, NOT calibrated intrinsics.
They are not installed in either configuration. Frames at 5 m and closer were
excluded from this conservative audit because at least one pillar is clipped or
missing. These samples do not establish close-range stopping accuracy.

Public-reference ranging error could not be validated on the old photos because
the acquisition modes differ. Collect measured 640 x 480 frames before claiming
distance accuracy with this reference. Camera mounting/yaw, exact pillar-face
features and finish-line alignment must also be checked.

Private local evidence: `output/c270-reference-check/` under the MEDA workspace.
It contains `modes.json`, `mode_mapping.json`, `distance_audit.json`,
`distance_audit.csv` and probe photos. Do not publish the photos by default.

## Start observation on the Jetson graphical desktop

```bash
cd /home/mech/free-competition2-20261204/precision_stop
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --camera 0 \
  --config config.c270-reference-640x480.json \
  --weights runs_real/pillar_real_v1/weights/best.pt
```

Press Q to exit. The displayed range is an approximate box-centre estimate,
marked `UNVERIFIED_GEOMETRY`; it is not the unfinished precise OpenCV feature/PnP
solution. This preview does not move the car. If the actual frame size differs,
the existing resolution check suppresses distance output.
