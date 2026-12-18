**English** · [简体中文](SCREEN_REPLAY_TRAINING_20261120_ZH.md)

# Screen replay adaptation and comparison

Task date: 2026-11-20, Asia/Tokyo. The Jetson system clock differs; no clock or operating-system changes were made.

## Capture and annotations

The external USB camera was connected directly to the Windows workstation. The three-minute recording contains 2,681 video frames and 336 sampled JPEGs at 640x480. The camera filmed the map simulator on a monitor, including its bezel, desk background, glare and perspective distortion. This is camera-observed screen replay, not footage from a moving vehicle on the real course.

Local raw capture: `MEDA/output/car83-training/pc_screen_20261120_01/`.
Reviewed dataset: `MEDA/output/car83-training/screen_replay_reviewed_v1/`.

Color-region proposals were visually checked by the assistant, assigned classes, and supplemented with boxes for missed distant signs. Neither model's predictions were used as ground-truth labels. Ambiguous images and UI views were excluded. Full camera pixels were retained. Review sheets, exact annotations, hashes, and split membership accompany the dataset.

| Split | Unique frames | Labeled instances | Frame interval |
|---|---:|---:|---|
| Train | 34 | 32 | 3-123 |
| Validation | 8 | 7 | 165-200 |
| Test | 21 | 20 | 210-335 |

Blank road frames remain as negative samples. There are no byte-identical images across splits, but all frames come from the same recording and repeated route. Temporal separation does not establish independent camera, lighting, route, or real-course generalization. The test set covers five classes; left arrows and green lights are absent. It includes only one red-light instance, partially clipped by the simulator.

## Experiment

Runner: `sbc/finetune_screen_replay.py`.
Jetson environment: the existing private `car83-yolo26` clone. Shared `base` and `yolo` environments are unchanged.

- Start from `datasets/models/map_yolo26n_10epoch.pt`, preserving it unchanged.
- Mix the original 448 synthetic training images with four sampling copies of each of the 34 reviewed camera training frames: 584 training entries, 482 unique source images.
- Mix 96 synthetic validation images with eight camera validation images.
- Train for 12 additional epochs, image size 640, batch 4, seed 83, AdamW, initial learning rate 0.0005, one warm-up epoch, two workers, and AMP.
- Disable horizontal/vertical flips and hue shifts to preserve arrow direction and signal color.
- Select the best checkpoint by mixed validation performance only. Neither test set selects the epoch or the confidence threshold.
- Evaluate old and new models on the exact same 21 camera test images and the original 96 synthetic test images.
- Report mAP across confidence thresholds, plus micro-averaged TP/FP/FN at fixed confidence 0.5 and matching IoU 0.5. These are different measures; mAP is not the fraction of signs detected at the application's threshold.

```bash
cd ~/car83-training-20261120
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python -u \
  sbc/finetune_screen_replay.py > logs/screen_finetune_v1.log 2>&1
```

The runner deliberately refuses to overwrite existing experiment directories. Copy the reviewed dataset into `datasets/screen_replay_reviewed_v1/` first. Choose new experiment paths before a rerun.

This updates traffic-sign detection only. It does not train the OpenCV line tracker, implement traffic-rule decisions, change UNO firmware, or issue actuator commands.

## Completed results

Twelve additional epochs completed in 659.0 training seconds (evaluation and transfer excluded).

| Evaluation | Old model | Adapted model |
|---|---:|---:|
| Camera replay mAP50 | 65.80% | 96.49% |
| Camera replay mAP50-95 | 51.59% | 85.95% |
| Original synthetic mAP50 | 85.48% | 90.56% |
| Original synthetic mAP50-95 | 82.56% | 88.12% |

### Fixed application threshold

Confidence 0.5, class-correct matching at IoU >= 0.5. Twenty annotated signs in 21 held-out camera frames. Counts below are micro-averaged; they are not the confidence-optimized macro precision/recall reported by the validator.

| Metric | Old model | Adapted model |
|---|---:|---:|
| tp | 1 | 14 |
| fp | 0 | 1 |
| fn | 19 | 6 |
| precision | 100.00% | 93.33% |
| recall | 5.00% | 70.00% |

| Camera-test class | Instances | Old TP / FP / FN | Adapted TP / FP / FN |
|---|---:|---|---|
| arrow_left | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| arrow_right | 6 | 0 / 0 / 6 | 3 / 0 / 3 |
| stop | 3 | 0 / 0 / 3 | 3 / 0 / 0 |
| traffic_red | 1 | 0 / 0 / 1 | 1 / 1 / 0 |
| traffic_green | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| slow | 5 | 1 / 0 / 4 | 2 / 0 / 3 |
| no_entry | 5 | 0 / 0 / 5 | 5 / 0 / 0 |

### Saved model and use

At confidence 0.5, the adapted detector correctly matches 3/6 right arrows, 3/3 stop signs, 1/1 red lights, 2/5 slow signs, and 5/5 no-entry signs. The single false positive is a duplicate red-light box on the same object in frame 210, not an extra physical red light. Right-arrow and slow-sign misses remain. No claim about camera-domain left arrows or green lights is possible from this recording.

The existing `YoloSigns` application adapter successfully loaded the checkpoint and ran inference without opening a serial port. Median adapter time was 38.69 ms on seven selected synthetic test images after warm-up at confidence 0.25; this is not full camera-to-actuator latency or a live-camera FPS measurement. The fixed-threshold accuracy comparison above uses confidence 0.5.

The previous checkpoint remains unchanged. The adapted checkpoint is a separate experimental model.

- Jetson: `/home/mech/car83-training-20261120/screen_adaptation_v1/screen_yolo26n_v1.pt`.
- Workstation: `MEDA/output/car83-training/screen_adaptation_v1/screen_yolo26n_v1.pt`.
- SHA-256: `66e9c996ac2b5b1546a4933e35c455023779269b68a43d72e9482cb35de37b94`.
- Full comparison: `comparison.json`; per-image predictions: `before_fixed.json` and `after_fixed.json`.

Run from a graphical Jetson desktop with a camera connected to the Jetson:

```bash
cd ~/car83-training-20261120/sbc
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model ../screen_adaptation_v1/screen_yolo26n_v1.pt \
  --yolo-device 0 --yolo-conf 0.5
```

No serial port is specified, so this command does not control the UNO. The camera was on the Windows workstation during capture; reconnect it before using the Jetson preview.

Do not interpret improvement on repeated monitor footage as real-course acceptance. Test different lighting, viewpoints, printed signs, left arrows, green lights, and moving-camera footage in an independently captured session. Red-light performance here is based on a single example. This experiment does not improve OpenCV path extraction directly.
