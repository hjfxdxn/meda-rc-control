**English** · [简体中文](FOCUS24_TRAINING_20261120_ZH.md)

# Focused 24-epoch continuation

Task date: 2026-11-20, Asia/Tokyo. This experiment starts from the completed screen-adapted v1 checkpoint, not the original pretrained model.

## Data and optimization

Keep all original synthetic training images. Sample images containing left arrows twice. Sample reviewed camera training images containing left/right arrows or slow signs eight times; sample the other reviewed camera training images four times. These are repeated training samples, not new independent photographs. Validation and test membership remain unchanged. No test image is included in training.

Settings: 24 additional epochs, batch 8, image size 640, AdamW, initial learning rate 0.0002, final learning-rate fraction 0.1, seed 83, one warm-up epoch, warm-up bias learning rate 0.0002, two workers, AMP. Disable early stopping, flips, hue changes and mosaic. Use scale 0.25 and translation 0.05. Select the best checkpoint using mixed validation performance only.

Entry point: `sbc/finetune_focus24.py`. It refuses to overwrite existing experiment directories.

The 21 camera test images have already influenced the choice of classes to emphasize. Treat their results as a reused regression benchmark, not an untouched final test. They share one monitor session and repeated route with training. Camera-domain left arrows and green lights remain untested. Evaluate left-arrow changes on the original synthetic test set separately, including fixed-confidence counts.

## Power-loss recovery

The Jetson lost power during the initial run. Only epoch 1 was durably available in `results.csv`. Both `finetune/weights/last.pt` and `best.pt` passed ZIP CRC checks and loaded successfully. They stored zero-based epoch 0, optimizer state, EMA state, batch 8 and the original 24-epoch target.

`sbc/resume_focus24.py` backs up those checkpoints and the CSV in `pre_resume_epoch_1/`, then uses `YOLO(last.pt).train(resume=True)` to restore training state. It resumes at epoch 2 toward a total of 24 epochs. It does not start 24 new epochs or retrain epoch 1.

The resumed process is detached from SSH. Losing the SSH session will not terminate it; losing device power still will. A process lock prevents two copies of the resume script from training simultaneously. After each completed checkpoint save, an additional copy is synchronized and atomically replaced at `recovery/last_completed.pt`.

Remote working directory: `/home/mech/car83-training-20261120`.

```bash
tail -f ~/car83-training-20261120/logs/focus24_resume.log
tail -n 2 ~/car83-training-20261120/screen_adaptation_v2_focus24/finetune/results.csv
```

`FOCUS24_COMPLETE` means all training and subsequent comparisons have finished. Exiting `tail` does not stop training.

The existing task SSH key was retained and extended to 24 hours from the Jetson's local clock at the user's request. Its restriction remains in place. The device clock differs from operator time and was not changed. The key is retained for the requested validity period rather than removed at training completion.

## Completed regression results

The resumed run completed all 24 target epochs. Epoch 1 was retained and epochs 2-24 continued from the saved optimizer and EMA state. The best checkpoint was selected using validation, not regression-test scores.

| Dataset and metric | Previous v1 | Focused v2 |
|---|---:|---:|
| Camera replay mAP50 | 96.49% | 97.56% |
| Camera replay mAP50-95 | 85.95% | 87.51% |
| Synthetic mAP50 | 90.56% | 96.63% |
| Synthetic mAP50-95 | 88.12% | 96.13% |

### Camera replay at confidence 0.5

Class-correct IoU >= 0.5 matches, 21 images, 20 signs. Identical threshold and matching for both checkpoints.

| Class | Instances | v1 TP / FP / FN | v2 TP / FP / FN |
|---|---:|---|---|
| arrow_left | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| arrow_right | 6 | 3 / 0 / 3 | 6 / 1 / 0 |
| stop | 3 | 3 / 0 / 0 | 3 / 0 / 0 |
| traffic_red | 1 | 1 / 1 / 0 | 1 / 1 / 0 |
| traffic_green | 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| slow | 5 | 2 / 0 / 3 | 5 / 1 / 0 |
| no_entry | 5 | 5 / 0 / 0 | 4 / 1 / 1 |

| Aggregate | v1 | v2 |
|---|---:|---:|
| tp | 14 | 19 |
| fp | 1 | 4 |
| fn | 6 | 1 |
| precision | 93.33% | 82.61% |
| recall | 70.00% | 95.00% |

### Focus classes on synthetic regression images

| Class | Instances | v1 TP / FP / FN | v2 TP / FP / FN |
|---|---:|---|---|
| arrow_left | 15 | 12 / 7 / 3 | 14 / 1 / 1 |
| arrow_right | 29 | 22 / 6 / 7 | 24 / 1 / 5 |
| slow | 82 | 76 / 9 / 6 | 76 / 3 / 6 |

The same test results informed the class-focus request; these are regression comparisons, not an unbiased final evaluation. Improvements cannot be attributed solely to oversampling because this experiment also adds epochs and changes optimization settings. There is no same-epochs unweighted control run. Left-arrow camera performance remains untested.

### Artifacts and preview

At confidence 0.5, all six right-arrow instances and all five slow-sign instances in the small camera regression set are detected. The four false positives are duplicate same-class boxes on existing objects (red light in frame 210, slow sign in frame 215, right arrow in frame 250, and no-entry sign in frame 310). No-entry recall decreases from 5/5 to 4/5. Overall camera precision decreases from 93.33% to 82.61% while recall increases from 70% to 95%. These trade-offs remain unresolved; no post-processing or threshold adjustment was applied to improve the reported test numbers.

The existing `YoloSigns` adapter loaded the new checkpoint and performed inference successfully without opening a serial port. Median adapter-call time was 38.41 ms on seven selected synthetic test images at confidence 0.25 after warm-up. This is not camera-to-actuator latency. Fixed-threshold accuracy comparisons use confidence 0.5.

- Jetson checkpoint: `/home/mech/car83-training-20261120/screen_adaptation_v2_focus24/screen_yolo26n_v2_focus24.pt`.
- Workstation folder: `MEDA/output/car83-training/screen_adaptation_v2_focus24/`.
- SHA-256: `49b780081426705a4a2f1e3128f8bd489495ab6d6155ff92b4678fc4f978ecac`.
- `comparison.json` includes per-image predictions and all evaluation metrics.
- `dataset_manifest.json` records source images, hashes, split membership and sampling repeats.
- Previous v1 and original synthetic-only checkpoints are preserved. No vehicle commands were sent.

From the graphical Jetson desktop with its camera connected:

```bash
cd ~/car83-training-20261120/sbc
PYTHONNOUSERSITE=1 ~/miniconda3/envs/car83-yolo26/bin/python camera_preview.py \
  --live --camera 0 --output snapshots \
  --yolo-model ../screen_adaptation_v2_focus24/screen_yolo26n_v2_focus24.pt \
  --yolo-device 0 --yolo-conf 0.5
```
