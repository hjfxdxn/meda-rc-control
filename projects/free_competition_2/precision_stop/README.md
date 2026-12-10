# Competition 2: pillar detection and precision-stopping prototype

Updated 2026-12-10; experiment evidence is from 2026-12-04. This project is separate
from competition 1. It is not a completed autonomous competition controller.

## Current state

- YOLO26n: 24 synthetic bootstrap epochs followed by 24 real-photo fine-tuning epochs.
- [Results](RESULTS_20261204.md): same-day held-out recording session detection comparison.
- [Offline ranging](KNOWN_DISTANCE_REPLAY.md): YOLO boxes plus OpenCV central checker seams.
- [C270 reference](C270_REFERENCE.md): separate 640x480 public calibration profile;
  not validated for this camera's ranging accuracy or transferred to 960x544.
- [Measurements](../MEASUREMENTS_20261204.md): 2.10 m pillar centre spacing and 0.09 m camera-to-front offset.
- [Supervised capture guide](DRIVE_CAPTURE_ZH.md): source now uses cap2/ccap2 with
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
skipped. Host tests do not prove motor behaviour. Use the matching cap2 firmware
only after appropriate deployment checks, and confirm the steering centre on the
physical vehicle. Photos, datasets, weights, local trim and device logs are ignored.
No school base environment or JetPack upgrade is required by this project.
