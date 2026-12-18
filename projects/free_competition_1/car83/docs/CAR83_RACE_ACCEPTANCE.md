**English** · [简体中文](CAR83_RACE_ACCEPTANCE_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Car 83 race candidate

> Historical November 13 development version. The 1 m/s limit, 3 m post-finish stop zone and ten-second lost-line handling belong to the earlier scenario. See the [current rule adaptation record](RULES_UPDATE.md) for the driving-school competition.

This revision supersedes the bench driving instructions for race operation. Extract the whole kit. On Jetson, place camera_preview.py, vision_serial.py, track_vision.py, race_state.py and arrow_weights.npy together. The classifier weights are required. No retraining or additional Jetson package is needed if OpenCV and NumPy already work.

Run from the Jetson graphical desktop:

```sh
cd ~/car83-vision
python3 camera_preview.py --live --camera 0 --output snapshots --serial-port /dev/ttyACM0
```

Start with F on a valid route. Space cancels the speed request. Q exits. Reverse is excluded from race operation. A stop from the finish or ten-second loss state persists until the program is restarted. A fork with no confirmed instruction cancels propulsion and requires a new start. A temporary tracking loss sends zero immediately; tracking must be valid for three frames to recover while a prior run request is active.

The direction classifier was trained on synthetic binary arrow silhouettes. Geometry filters candidates before the learned linear classifier accepts their direction. Three matching reads within five frames, without an opposing read, confirm a sign. The decision stays with the selected fork until four line-only frames indicate exit. Then the next fork needs a new sign. Validate these frame counts under real lighting and approach speed.

## Required setup and physical acceptance

- Proposed finish marking: two wide dark transverse strips, separated by a light gap. The detector samples the lower part of the image. Its first detection requests neutral; two consecutive detections latch the finish. Confirm the actual course marking, camera geometry and trigger position. Check that the nose crosses the timing line before stopping and that the vehicle rests inside the 3 m zone. A different marking needs a different detector. Test for false positives at the start and on the course.
- Proposed referee input: UNO D4 with INPUT_PULLUP and a normally closed dry contact to GND. Open circuit or a pressed switch latches neutral until board reset. An open input at power-up latches immediately. Verify the course wiring and the referee's actual switch/receiver before energizing. A digital input alone is not an independent power disconnect. Verify stopping and continued inhibition while valid forward frames arrive; stop the sender before resetting.
- Set measuredForwardMmS only after a supervised floor measurement at the fixed 1580 us forward setting, using the expected battery and load. Default zero disables propulsion. A request below the measured speed also selects neutral. This is a calibrated single-speed controller, not live speed feedback. If speed exceeds 1 m/s, reduce the forward pulse and remeasure. Document worst-case stopping distance and coasting at neutral.
- The optional contour candidate and track selection do not constitute verified cone avoidance. Test clearance on the official layout; add obstacle sensing if cones can obstruct the line.
- Offline: run python3 check_race.py with the trainning folder, OpenCV, NumPy and arrow_weights.npy present. train_arrow.py regenerates the weights with Pillow and NumPy. Eight replay sequences check decision logic; physical tests still cover approach geometry, marker timing, steering backlash, speed, referee stop and distance to rest.

For an initial wheels-up motor test close the camera preview and run python3 motor_test.py --port /dev/ttyACM0. With the normally closed referee circuit healthy and the UNO reset, type TEST. The UNO permits one forward pulse at 1580 us for up to one second and returns to neutral on timeout or stop. Race propulsion still requires speed calibration. Next fork shows the saved direction. Three agreeing reads in the last five frames with no opposing read confirm a sign, even before the track is visible.
