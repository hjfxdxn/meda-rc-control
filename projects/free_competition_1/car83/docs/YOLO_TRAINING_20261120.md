**English** · [简体中文](YOLO_TRAINING_20261120_ZH.md)

# Jetson YOLO26n synthetic training record

Task date: 2026-11-20 (operator time). The Jetson clock reported 2026-10-09; its clock and operating system were not changed.

## Environment and installation

- Host: `mech-jetson-01`, Jetson Orin Nano 8 GB, Ubuntu 22.04.5, L4T R36.4.4.
- Private Conda environment: `/home/mech/miniconda3/envs/car83-yolo26`, cloned from `yolo`.
- Python 3.10.21; Ultralytics 8.4.135 installed in the clone from the official PyPI wheel.
- Existing NVIDIA PyTorch `2.5.0a0+872d972e41.nv24.08`, torchvision `0.20.0a0+afc54f7`, CUDA 12.6. CUDA availability was confirmed.
- The clone reuses the existing NVIDIA dependencies through a `.pth` path to `/home/mech/.local/lib/python3.10/site-packages`; shared packages were not upgraded or replaced. Use `PYTHONNOUSERSITE=1` so the clone's own Ultralytics takes precedence.
- Jetson external DNS failed. Installation used a wheel transferred from the workstation, and the existing 80-class `~/prog/ML2026_II/rsp/yolo26n.pt` was copied into the private directory as the transfer-learning checkpoint.
- No JetPack/system update, firmware upload, camera driving loop or UNO serial command was performed.

## Training

Working directory: `/home/mech/car83-training-20261120`.

The map-based renderer used the user's confirmed route and the seven supplied school sign images. Dataset: 448 training, 96 validation and 96 test images. There are no byte-identical images across splits. Independent seeds still share the renderer and artwork, so these are synthetic tests only.

A one-epoch FP32 smoke run completed first. The main run then started from the original pretrained checkpoint for 10 epochs, batch 4, image size 640, two data-loader workers and AMP. Horizontal/vertical flips and hue augmentation were disabled. The automatic AMP check initially skipped because its cache was unavailable offline; a separate check using a local cached pretrained checkpoint subsequently passed.

The final training CSV reports about 437 seconds for ten epochs. Reported training GPU memory was approximately 0.77 GB, excluding other system/process allocations.

```bash
cd ~/car83-training-20261120
PYTHONNOUSERSITE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 \
  ~/miniconda3/envs/car83-yolo26/bin/python sbc/train_course_signs.py \
  --dataset datasets/course_signs --model yolo26n.pt \
  --epochs 10 --batch 4 --workers 2 --amp --name map_yolo26n_10epoch
```

## Independent synthetic test results

| Metric | Value |
|---|---:|
| Precision | 0.7401 |
| Recall | 0.7586 |
| mAP50 | 0.8548 |
| mAP50-95 | 0.8256 |

The test set has 96 images and 215 labeled instances. Class-level mAP50 from the validation log: left arrow 0.674, right arrow 0.809, stop 0.807, red light 0.928, green light 0.939, slow 0.961, no entry 0.865. Left-arrow recall was only 0.467 (15 labeled instances); add diverse real arrow examples and evaluate thresholds before using route decisions on a vehicle.

The validation log reported about 19.4 ms/model inference per test image. This is not measured camera-to-actuator latency or a guaranteed camera frame rate.

## Saved artifacts

- Best checkpoint: `datasets/runs/map_yolo26n_10epoch/weights/best.pt`.
- Application copy: `datasets/models/map_yolo26n_10epoch.pt`.
- Training log: `logs/train.log`; exit status: `logs/train.exit`.
- Metrics/curve: `datasets/runs/map_yolo26n_10epoch/{training_summary.json,results.csv,results.png}`.
- Workstation copies: `MEDA/output/car83-training/trained/`.
- Checkpoint SHA-256: `b70fc6b89590b7291983ad34c7ace8ea9976d89f6e7bfe47c367d415a893465c`.

Application-adapter verification uses `sbc/check_yolo_model.py`; it generates `verification/adapter_check.json` and `verification/predictions.jpg` without opening a serial port.

The adapter check completed with the exact seven-class checkpoint. Its median detection-call time was 39.22 ms across seven selected test images after warm-up, with confidence 0.25. This excludes camera acquisition, track extraction and communication. The inspection montage still shows duplicate/conflicting arrow detections and missed signs; successful loading is not accuracy acceptance. The existing conflict handling returns an unknown arrow observation when both directions are detected.

## Preview without vehicle commands

From a graphical Jetson desktop session:

```bash
cd ~/car83-training-20261120/sbc
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model ../datasets/models/map_yolo26n_10epoch.pt --yolo-device 0
```

In a pure SSH session, omit `--live` to capture and save a single frame. No `--serial-port` is supplied in either case. The seven-class checkpoint is for synthetic warm-up: real-camera fine-tuning, actual-course evaluation and complete traffic-rule control remain outstanding.
