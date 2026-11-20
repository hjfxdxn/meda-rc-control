# Course sign detection with YOLO

## Model selection and status

Update, 2026-11-20: screen-camera adaptation and the focused 24-epoch continuation have completed. The latest checkpoint is included in [models](../models/README.md); see the [comparison and recovery record](FOCUS24_TRAINING_20261120.md). Camera-replay results are available, but independent real-course accuracy and end-to-end camera/control performance remain unverified. The earlier synthetic-only status below records the first training stage.

As checked on 2026-11-20, the latest Ultralytics family is YOLO26. Start with YOLO26n for this 8 GB Orin Nano, then benchmark the complete camera pipeline on the actual device. An existing compatible course-trained YOLO11 model can also use this adapter. A ten-epoch synthetic run and held-out synthetic evaluation have now completed on the school Jetson; see [the training record](YOLO_TRAINING_20261120.md). Real-camera accuracy and end-to-end frame rate remain unverified.

- [Official model catalog](https://docs.ultralytics.com/models/)
- [Official Jetson deployment guide](https://docs.ultralytics.com/guides/nvidia-jetson/)
- [Detection training](https://docs.ultralytics.com/tasks/detect/)

OpenCV continues to find the black line and calculate steering. YOLO detects seven course-specific sign classes. In YOLO mode, its left/right observations feed the existing multi-frame direction memory; the old arrow classifier is not used as a fallback. Conflicting arrows produce an unknown observation. A previously confirmed direction remains remembered for its next fork.

Other classes currently produce bounding boxes only. Stop-line localization, full-stop verification, red/green waiting, slow-zone state and no-entry route association are NOT implemented by this change. Electronic starting also remains pending. This is not a complete competition controller.

## Environment

Do not upgrade JetPack or modify Conda base or the shared yolo environment. Clone the course environment first (for example `conda create -n car83-yolo26 --clone yolo`). Inspect L4T, Python, torch, torchvision, CUDA and TensorRT before installing a matching Ultralytics release in the clone. Keep the NVIDIA-compatible torch/torchvision builds; do not blindly replace them with generic pip wheels. Record the exact working versions after verification.

Ultralytics 8.4.135 is installed in the cloned car83-yolo26 environment on the Jetson. Existing NVIDIA PyTorch/CUDA dependencies are reused without replacement. Firmware and shared Conda environments were not changed.

## Training data

Generic COCO weights are a transfer-learning starting point, not a course-sign detector. The runtime rejects models without exactly the classes in `sbc/course_signs.yaml`.

Collect real school-sign images from the mounted camera at different distances, angles and lighting. Label bounding boxes, include background-only examples and split by capture session rather than adjacent video frames. Maintain independent train/validation/test images. Use YOLO label files in matching `labels/train`, `labels/val` and `labels/test` directories. The supplied start/end slow-zone signs have identical artwork, so use one slow class and distinguish zone state in the controller. The current experiment includes 63 reviewed screen-camera images from one recording, split into temporal segments; this remains a correlated regression benchmark. Independent real-course data and acceptance testing remain outstanding.

On a verified training environment, set an absolute dataset root in the YAML, then run:

```sh
yolo detect train model=yolo26n.pt data=course_signs.yaml imgsz=640 epochs=100 batch=8 fliplr=0 flipud=0 hsv_h=0 project=runs/course_signs name=yolo26n
yolo detect val model=runs/course_signs/yolo26n/weights/best.pt data=course_signs.yaml split=test
```

These commands download pretrained weights when absent. Adjust batch size to the training GPU. Evaluate per-class precision/recall and false detections on the actual course; training completion alone is not acceptance.

## Preview

Run from the complete `sbc` directory with a locally trained checkpoint:

```sh
python3 camera_preview.py --live --camera 0 --output snapshots --yolo-model models/course-signs.pt --yolo-device 0
```

Without `--yolo-model`, the previous OpenCV/arrow-classifier path remains available. There is no automatic model download at runtime. For a single saved frame, omit `--live`. Add `--serial-port /dev/ttyACM0` only during commissioning with the existing vehicle procedure; model loading is checked before opening serial.

Every processed frame runs inference synchronously; no old cached detection is reused. If detection plus line processing exceeds 250 ms, that iteration sends a zero-speed lost-path request. This is a development freshness bound, not a latency or stopping guarantee. The UNO communication watchdog is still required during inference stalls. Runtime failures and normal exit use the existing final stop request.

After validating the trained checkpoint, export an engine in the matching Jetson TensorRT environment:

```sh
yolo export model=models/course-signs.pt format=engine imgsz=640 half=True device=0
```

Use the resulting local engine with `--yolo-model`. Rebuild for incompatible devices or TensorRT versions; verify class metadata is preserved. Benchmark end-to-end latency before powered use. Do not assume published Orin Nano Super benchmarks apply to this school's current Jetson setup.

## Offline regression

```sh
python3 check_race.py
python3 -m unittest test_yolo_signs.py
```

These checks validate existing replay behavior and injected YOLO observations, not model accuracy or vehicle motion.
