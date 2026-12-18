**English** · [简体中文](PHONE_TRAINING_ZH.md)

# Phone-video fine-tuning

`train_phone.py` continues from the retained production checkpoint (`runs_real/pillar_real_v1/weights/best.pt`) for 12 epochs. It adds 9 reviewed phone frames plus three lighting variants per frame (36 samples total) to the previous mixed real/synthetic/lighting-augmented training set. Source identifiers mark these as phone captures. This is detection training, not range calibration.

Every sample from IMG_8462.mov belongs to training. Synthetic validation selects the checkpoint. Afterwards, the script evaluates the new checkpoint on the unchanged independent C270n test session under original, dim, shadow and low-light conditions. It compares against both the production baseline and the completed lighting-only experiment at confidence 0.5 and match IoU 0.5. Test photos do not enter training.

Outputs are private under `phone_experiment_v1/`. The script does not replace production weights. One phone recording is insufficient for an independent phone-domain generalization estimate. Confirm performance using the vehicle-camera held-out results and future real driving images.

## Completed evaluation

All 12 epochs completed. Same held-out vehicle-camera test set, confidence 0.5, IoU match 0.5; 37 annotated instances per condition.

| Condition | Production TP / FP / FN | Lighting-only TP / FP / FN | Phone-added TP / FP / FN |
|---|---|---|---|
| Original | 36 / 1 / 1 | 36 / 2 / 1 | 33 / 0 / 4 |
| Dim | 36 / 1 / 1 | 36 / 2 / 1 | 35 / 1 / 2 |
| Shadow | 36 / 1 / 1 | 36 / 2 / 1 | 34 / 2 / 3 |
| Low light | 36 / 2 / 1 | 36 / 2 / 1 | 34 / 2 / 3 |

Adding the selected phone samples did not improve held-out vehicle-camera recall in this experiment. Keep the original production model; new weights were not deployed for driving. This result does not establish that all phone data is harmful: camera-domain difference, the small single-recording sample and training/checkpoint choices remain possible contributors, not proven causes. Synthetic validation scores do not supersede the real held-out comparison.
