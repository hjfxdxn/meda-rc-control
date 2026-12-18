**English** · [简体中文](README_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Competition 2: pillar detection and precision-stopping prototype

[Current Jetson entry point](precision_run.py) · [Launch commands](../../car83_unified/README.md#jetson-desktop-launch)

[2026-12-18 unified firmware, revised host limits and calibration guide](../../car83_unified/README.md). Use this guide for the new controller. Earlier deployment notes describe the separate firmware.

Updated 2026-12-11; includes the 2026-12-04 baseline and subsequent supervised tests and training experiments. This project is separate
from competition 1. It is not a completed autonomous competition controller.

## Current state

- [2026-12-11 summary](SESSION_20261211.md): temporary steering trim, automatic photos, training comparisons and remaining limits.
- [Temporary auto-trim](AUTO_TRIM.md): optional `--auto-trim`, low forward output, rollback and no permanent centre overwrite.
- Automatic raw/preview capture defaults to one pair per second during motion requests; private metadata accompanies each pair.
- [Lighting experiment](LOW_LIGHT_TRAINING.md) and [phone experiment](PHONE_TRAINING.md) each completed 12 epochs from the same retained 48-epoch baseline. They are separate branches, not a single 72-epoch deployed model. Neither improved held-out vehicle-camera detection; production weights remain unchanged.


- 2026-12-11: `precision_run.py` integrates sound arming, visual approach, two
  throttle levels and latched stopping with the separate `car83_precision` UNO
  firmware (`ps1/pstop1`). See [sound-start guide](SOUND_START.md). Source and
  host tests are available. Deployed on Jetson and flashed to UNO on 2026-12-11;
  two serial reopen checks returned 121 neutral DISARMED reports. No ARM/RUN was
  sent. Physical sound start, steering calibration and powered validation remain pending.
  Default slow/stop thresholds are 8/6 m for supervised flow testing, not final
  precision stopping. Close-range pillar loss still stops the vehicle early.

- YOLO26n: 24 synthetic bootstrap epochs followed by 24 real-photo fine-tuning epochs.
- [Results](RESULTS_20261204.md): same-day held-out recording session detection comparison.
- [Offline ranging](KNOWN_DISTANCE_REPLAY.md): YOLO boxes plus OpenCV central checker seams.
- [C270 reference](C270_REFERENCE.md): separate 640x480 public calibration profile;
  not validated for this camera's ranging accuracy or transferred to 960x544.
- [Measurements](../MEASUREMENTS_20261204.md): 2.10 m pillar centre spacing and 0.09 m camera-to-front offset.
- [Supervised capture guide](DRIVE_CAPTURE.md): source now uses cap2/ccap2 with
  parked steering trim and bounded visual steering. It is incompatible with cap1.
- cap1 was previously flashed and checked at neutral. The new cap2 source passed
  compilation and host tests, but its deployment and physical operation are pending.
- No verified automatic final stop, measured speed model or completed near-field ranging.

## Observation only

Supply weights obtained from your private training run. Run in the Jetson desktop:

```bash
PYTHONNOUSERSITE=1 /home/mech/miniconda3/envs/car83-yolo26/bin/python camera_preview.py   --camera 0 --config config.c270-reference-640x480.json   --weights runs_real/pillar_real_v1/weights/best.pt
```

This program never opens a serial port. Q exits. Use `--headless` over plain SSH;
`preview/latest.jpg` and `preview/status.json` are private local outputs. The
public reference remains unvalidated and advisory speed is zero. The default
`config.json` still contains uncalibrated camera parameters and is not a verified
driving configuration. The generic checkerboard PnP branch does not support the
actual 2-column grid; the experimental seam method is used by offline replay only.

## Local simulator and training

```bash
python generate_dataset.py --output dataset
python train.py --weights /path/to/yolo26n.pt --epochs 24
python serve_sim.py --port 8873
```

Open http://127.0.0.1:8873 on the same computer. Only index.html and config.json
are served. The simulator uses reference geometry, not closed-loop image control.
`train_real.py` requires private captures, reviewed labels and bootstrap weights;
these are deliberately absent from GitHub. It creates a new dataset and refuses
to overwrite an existing experiment. The shell launch scripts assume the private
Jetson environment and deployment directory; adapt them for another machine.

## Validation and privacy

```bash
python -m unittest discover -s . -p 'test_*.py'
```

OpenCV and NumPy are required for seam tests; without OpenCV they are explicitly
skipped. Host tests do not prove motor behaviour. `precision_run.py` requires
matching ps1/pstop1 firmware (unified or legacy `car83_precision`); the older `capture_drive.py`
uses cap2/ccap2 and is not interchangeable. Confirm the steering centre physically;
the optional image-based compensation does not establish mechanical calibration. Photos, datasets, weights, local trim and device logs are ignored.
No school base environment or JetPack upgrade is required by this project.
