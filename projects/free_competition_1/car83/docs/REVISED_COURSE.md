**English** · [简体中文](REVISED_COURSE_ZH.md)

# Revised course without coloured crossbars

The November 27 layout has two forks and a lower-right finish. Edit x, y and heading in sbc/course_layout.json to place approximate signs. The browser and virtual camera share geometry. YOLO receives images only.

Confirm a sign approaching and exiting through a side or lower edge. Require consecutive missed detections with motion requested, 0.4 s of travel confirmation and --sign-pass-seconds (default 0.6 s). Stop for at least two seconds after passing the stop sign. Missing exit evidence causes STOP_SIGN_LOST_BEFORE_PASS. This timing approximation requires speed and camera calibration.

Stop before the light and wait for stable green and the required dwell. Two slow-sign passages toggle the zone. Keep direction memory and no-entry logic. The former three-stops-plus-red-line finish is disabled. Map coordinates do not establish completion. See the [deployment record](UPDATE_20261127.md).
