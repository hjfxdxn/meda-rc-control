**English** · [简体中文](MEASUREMENTS_20261204_ZH.md)

# Course and pillar measurements

Source: user-provided physical measurements on 2026-12-04.

| Item | Value | Status |
| --- | --- | --- |
| Start-to-finish-line distance | 15.00 m | User confirmed |
| Black and white square dimensions | 0.25 x 0.25 m | User confirmed |
| Pillar front width | 0.50 m | User confirmed |
| Overall pillar height | 1.26 m | User confirmed |
| Printed grid | 2 columns x 5 rows | Inferred from dimensions and captured face |
| Printed pattern height | 1.25 m | Derived from five 0.25 m squares |
| Extra overall height | 0.01 m | Location relative to pattern not confirmed |
| Clear spacing between inner pillar faces | 1.60 m | User corrected from 1.50 m |
| Pillar center spacing | 2.10 m | 1.60 + 0.25 + 0.25 m |
| Camera-to-front longitudinal offset | 0.09 m | User confirmed; camera behind the vehicle front |
| Camera model | Logitech C270n | User confirmed |
| Camera USB identity | 046d:0825, Logitech Webcam C270 | Read on Jetson |
| Historical raw capture size | 960 x 544 | Verified from raw JPEGs and V4L2; requested 960 x 540 |
| Public reference profile | 640 x 480 | Native capture verified; per-device ranging accuracy not validated |
| Camera intrinsics | Unknown | Calibration pending |

The width and square size imply two columns. The interior checkerboard intersections
then form only one column. The existing generic checkerboard PnP implementation rejects
this degenerate layout: changing the configuration alone does not enable valid PnP.
Future pose extraction needs non-collinear physical references, such as verified face
boundary corners plus checker transitions, or jointly identified points on both pillars.

The renderer now depicts the 0.50 x 1.25 m printed face. It does not assign the unknown
extra centimetre to the top or bottom. Physical measurements are not camera calibration;
geometry_confirmed and camera_calibrated remain false.

The original 24-epoch model was trained using the old 0.20 x 0.80 m, 4 x 8 synthetic
pattern. Updating configuration does not retrain that model or retroactively change
saved dataset provenance and capture-session configuration snapshots.

For equal 0.50 m-wide pillars, center spacing equals clear inner spacing plus 0.50 m.
The user confirmed that the physical course has 1.60 m clear spacing (corrected from 1.50 m). The pair-ranging
configuration now uses 2.10 m center spacing. Using 1.50 m for the same center pixels
would underestimate depth by approximately 28.6 percent, before other calibration and pose errors.
