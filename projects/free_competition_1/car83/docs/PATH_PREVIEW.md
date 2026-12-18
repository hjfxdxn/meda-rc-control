**English** · [简体中文](PATH_PREVIEW_ZH.md)

# Longer visible path and short dashed preview

The OpenCV scan now samples 32 cross-sections and reaches within three pixels of the visible connected component's far edge. Previously it used 15 samples and discarded the farthest approximately 10% of the component. Existing connected-track selection, direction memory, unsigned-fork stop and lost-line handling remain in place.

Solid green indicates observed line centers. A lighter green dashed extension estimates a short continuation using the tangent fitted to the farthest eight observed points. It is a screen-space visual aid, not a metric path planner or a map of unseen road. It does not bridge a new fork or prove that a hidden turn exists. Large fitting residuals, very steep tangents and short tracks suppress extrapolation.

The extension defaults to at most 80 vertical image pixels, and is additionally capped at 18% of image height and 40% of observed vertical span. It stays inside the frame. Use `--prediction-px 0` to disable it or `--prediction-px 120` to request a longer preview within these caps. All drawing occurs on the preview copy; extrapolated points never enter steering or speed calculations. Extending the observed sampling range can change the observed far-point steering target and should be checked before driving.

Example from the Jetson project directory, with the latest trained sign detector and no vehicle serial connection:

```bash
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python sbc/camera_preview.py \
  --live --camera 0 --output snapshots --prediction-px 80 \
  --yolo-model screen_adaptation_v2_focus24/screen_yolo26n_v2_focus24.pt \
  --yolo-device 0
```

Validation: `check_race.py` covers all eight three-fork courses, direction consumption, unsigned forks, recovery, DNF and finish behavior. `test_path_preview.py` covers far-visible coverage, command independence from extrapolation, clipping and blank-frame stopping. Camera-on-Jetson acceptance must be recorded separately after deployment.

## Transverse markings and selected turns

Camera-only preview now uses recoverable inspection state: losing the line for more than ten seconds no longer permanently latches `expired`, and the historical two-bar finish pattern does not end an inspection session. Three good frames still qualify recovery. Sessions with a vehicle serial port retain the original terminal latches. Press `R` to clear route memory and reset the session; requested speed returns to zero and a serial-connected session sends a stop frame. Reset does not restart propulsion. Selected branches stop at discontinuities instead of jumping back to the unselected arm when leaving the image.

`road_markings.py` detects thin elongated red, yellow and green bars, excludes recognized sign boxes, and checks whether each bar intersects the selected observed path. Saturated colored pixels are separated from the black track. Narrow color-created gaps are bridged only where black evidence exists above and below; the repair is restricted to the detected bar. A missing road beyond a large gap is not invented.

Orange bar overlays and crossing circles identify markings on the selected path. Red is ambiguous without context: the map uses it for stop positions, signal positions and the goal. A uniquely visible stop/signal context produces a candidate description; conflicting or absent context stays unknown. Yellow indicates a slow-zone boundary, but entry/exit cannot be inferred from the identical artwork. Green is a start-line candidate. These are visual observations and advisory labels, not a complete traffic-rule controller: they do not yet command stopping, waiting, restart or speed transitions over USB.

The selected branch is highlighted in solid green with an arrowhead and `SELECTED LEFT/RIGHT`. Besides the existing Y-fork logic, a near-horizontal T crossbar attached to the observed stem can be selected left/right. No direction at a detected fork remains undecided and requests zero speed. Strongly tilted junctions, difficult lighting and physical track acceptance remain to be tested. For a selected T crossbar the straight-ahead dashed extrapolation is suppressed.

`test_road_markings.py` covers red/yellow/green crossings without truncated paths, no large-gap bridging, round-sign rejection, right-T selection, unsigned-T stopping and unknown yellow entry/exit state.
