**English** · [简体中文](README_ZH.md)

[Windows monitor and pending field checks](WEB.md)

# Car 83 competition controller — 2026-12-18

Build car83_unified.ino with both headers for Arduino UNO R4 WiFi. Both Jetson runners and the unified firmware were deployed on 2026-12-18. The previous per-project sketches remain separate. Do not run both hosts at once. Disconnect motor power for flashing. Verify the neutral response, direction, steering endpoints and watchdog with the drive wheels raised before any ground test. No physical emergency switch is fitted.

## Mode selection

A valid neutral RESET selects the profile. A RESET during calibration, sound wait or motion stops the session first. The host retries RESET during handshake. Other-profile commands cannot sustain motion. One serial owner only. Stop and exit before changing hosts.

| Host | Command / reply | D5 | D6 | Deadline |
|---|---|---|---|---|
| Line runner with --unified | v3 / car3 | -25 to +25 steering request, mapped to 1150 / 1822 / 1950 us | 1515 / 1615 us | 600 s |
| Precision runner | ps1 / pstop1 | 1822 us plus at most 80 us | 1515 / 1615 / 1765 us | 15 s |

The steering request is a control scale. Actual wheel angles must be measured. The new firmware rejects reverse requests. The older v2 line runner mode uses only neutral and first gear in this revision. Its former 2015 us second gear is unavailable through the revised runner. The old ps1 board remains compatible with the precision host but lacks the unified firmware’s independent run deadline.

Both profiles use AC RMS only. After 60 background windows, the threshold is `max(10, 1.5 × background, background + 8)`. Three consecutive quiet windows arm the gate. One window at or above threshold triggers RUNNING. Each window contains 500 samples (about 50 ms). Loud voices, impacts or other noise can start the vehicle. Test with motor power disconnected first. A missing valid command for 350 ms requests neutral. A neutral output cannot prove physical standstill.

## Line course

From free_competition_1/car83/sbc with the matching model available locally, start in observation mode. F simulates the start without USB.

~~~bash
python competition_run.py --camera 0 --yolo-model models/screen_yolo26n_v2_focus24.pt
~~~

For a supervised hardware test append --drive --serial-port /dev/ttyACM0 --unified after checking the actual device. The default terminal pattern assumes a single transverse black end cap with white road beyond it after two completed forks. Verify this against the physical course. Adjust --finish-forks if needed. A candidate commands neutral immediately and two consecutive candidates latch the stop. A missed cap is still possible. No coloured lines are required.

Race state starts on RUNNING. A stop sign pass requires command history and a reported forward PWM. This is not odometry. Slow mode begins at a stable near sign and exits at the second confirmed passage. An omitted sign can still change zone timing. After reset use A to arm again. Space stops and Q exits.

## Precision course

In free_competition_2/precision_stop use the retained original model. Start without serial for calibration.

~~~bash
python precision_run.py --camera 0 --weights runs_real/pillar_real_v1/weights/best.pt
~~~

With the C270n rigidly mounted, press S at rest for raw 960x544 images. Keep the lens position, pitch, crop and resolution fixed. Record the measured bumper gap to the near edge of the red line in a CSV with header image,bumper_m. Image paths are relative to the CSV. Use at least four distinct distances spanning the overlap above 6 m and the closest intended stopping point. Use more samples where the mapping is nonlinear. Do not subtract the camera offset again.

~~~bash
python calibrate_finish.py --help
~~~

Pass the CSV and an unused output path plus all measured values. Use the highest measured first-gear speed in m/s, worst-case total delay in seconds including frame capture, processing and watchdog allowance (at least 0.35 s), worst coast after neutral in metres, positive reserve in metres, allowed pillar/line disagreement in metres, and signed distance from the pillar plane to the line (positive farther away). The threshold is coast + maximum speed times latency + reserve. Measure this on the intended surface with the installed battery. Use independent images to validate interpolation, red edge selection and range agreement. The tool writes a disabled draft. Set verified to true only after checking those measurements.

For supervised motion append --drive --serial /dev/ttyACM0 --experimental-ranging. Without a profile the 6 m minimum test threshold remains enforced. The separate --auto-trim test can run at first gear with an unconfirmed centre. For calibrated mode use --finish-profile finish_profile.json and a physically confirmed steering_trim.json instead of --auto-trim. Calibrated mode stays at first gear, requires three agreeing frames and a near-centred approach before switching to red tape. Once switched it uses confirmed straight steering. It stops on missing or inconsistent range, excessive latency or timeout. If the red line cannot be validated before losing the pillars, the vehicle stops early. Do not extrapolate through a blind zone. A 15 s limit may prevent completion at low speed.

## Evidence and limits

The unified sketch compiled with Arduino Renesas UNO core 1.5.3. Local host tests passed (50 line, 35 precision). A 34-frame phone replay produced stripe candidates at 0 s and 25–32 s, including the start stripe. These are uncalibrated detection examples. No physical whistle, braking, full-course completion or guaranteed stop before the line has been verified.

## Automatic paired photos for both events

Deploy drive_photos.py alongside each runner. In hardware mode the first fresh RUNNING report starts capture. Waiting, calibration and simulation do not start it. The default interval is one second during forward requests. Use --photo-interval 0.5 for twice per second (minimum 0.2), or --no-photos to disable. Temporary stops and resumes produce transition frames in the same session. Terminal stop, signal loss, manual stop, reset or exit drains the recorder. Exit or camera failure uses the last available frame. A stop frame documents the command transition, not measured standstill.

Under --output/photos/session_<id>/ each numbered pair has a raw JPEG and a preview JPEG. frames.jsonl describes confirmed pairs. Use only raw images for annotation. Check capture_status.json after stopping for saved, dropped and error counts. Each new start after reset gets a separate directory. Compression and writes run on a background thread with two regular queue positions and a reserved stop position. The recorder drops excess samples and reports PHOTO_WARNING on storage errors or less than 256 MiB free. Avoid cutting power before the summary is written.

## Jetson desktop launch

Run one block at a time in Bash. These commands enable motion after a sound trigger. Check the camera and port before starting. Wait for WAIT_SOUND before using the whistle. Space requests stop, R resets, A arms after reset and Q exits. The neutral checks returned 32 DISARMED reports per profile at D5 1822 us and D6 1515 us. The camera was absent during deployment. No powered run was performed.

### Line following

~~~bash
cd ~/car83-competition-20261127 || exit 1
mkdir -p race_logs
RUN_DIR=$(mktemp -d "$PWD/race_logs/run_XXXXXX") || exit 1
echo "$RUN_DIR"
PYTHONNOUSERSITE=1 OPENCV_FOR_THREADS_NUM=1 OPENBLAS_NUM_THREADS=1 ~/miniconda3/envs/car83-yolo26/bin/python -u sbc/competition_run.py --camera 0 --yolo-model models/screen_yolo26n_v2_focus24.pt --yolo-device 0 --drive --unified --serial-port /dev/ttyACM0 --photo-interval 1 --output "$RUN_DIR" 2>&1 | tee "$RUN_DIR/console.log"
~~~

### Precision stop with temporary trim

This test keeps the 6 m stop threshold until red-line ranging and braking are calibrated.

~~~bash
cd ~/free-competition2-20261204/precision_stop || exit 1
mkdir -p precision_logs
RUN_DIR=$(mktemp -d "$PWD/precision_logs/run_XXXXXX") || exit 1
echo "$RUN_DIR"
PYTHONNOUSERSITE=1 OPENCV_FOR_THREADS_NUM=1 OPENBLAS_NUM_THREADS=1 ~/miniconda3/envs/car83-yolo26/bin/python -u precision_run.py --weights runs_real/pillar_real_v1/weights/best.pt --camera 0 --drive --serial /dev/ttyACM0 --experimental-ranging --auto-trim --backlash-us 8 --photo-interval 1 --output "$RUN_DIR" 2>&1 | tee "$RUN_DIR/console.log"
~~~
