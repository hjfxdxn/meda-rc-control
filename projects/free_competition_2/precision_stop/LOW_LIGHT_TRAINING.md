**English** · [简体中文](LOW_LIGHT_TRAINING_ZH.md)

# Low-light fine-tuning experiment

The experiment continues from `runs_real/pillar_real_v1/weights/best.pt` for 12 epochs. It does not replace the live driving model automatically.

`train_sunset.py` copies the existing training and synthetic validation sets into `sunset_experiment_v2`. Each unique real training image receives six photometric variants: dim warm light, side shadow, warm brightness, low light, dark noise, and dark blur. Geometry and labels remain unchanged. Existing training sampling repeats are not treated as new independent source images.

The separate real test session is excluded from training. Evaluation compares the previous and new weights at confidence 0.5 and matching IoU 0.5 on original, dim, shadow and low-light versions of the held-out photographs. Test lighting parameters differ from training variants. Synthetic validation is used for checkpoint selection; the held-out real images are evaluated afterwards.

Outputs: `status.txt`, `provenance.json`, `training/results.csv`, `training/weights/best.pt`, and `comparison.json` under the experiment directory. Private experiment data and images are ignored by Git.

Simulated lighting cannot prove real sunset performance. Severe darkness may remove information that augmentation cannot recover. This experiment changes pillar detection only, not geometric range validity, camera exposure control, red-line detection or vehicle stopping policy. Real labels are inherited from the previous reviewed dataset; no new physical measurements are introduced.

## Completed evaluation

All 12 additional epochs completed. Fixed confidence 0.5, matching IoU 0.5; 37 annotated pillar instances per lighting condition.

| Condition | Previous TP / FP / FN | New TP / FP / FN |
|---|---|---|
| Original | 36 / 1 / 1 | 36 / 2 / 1 |
| Dim | 36 / 1 / 1 | 36 / 2 / 1 |
| Shadow | 36 / 1 / 1 | 36 / 2 / 1 |
| Low light | 36 / 2 / 1 | 36 / 2 / 1 |

No low-light detection improvement was demonstrated on this held-out set. Recall remains 36/37 (97.3%); low-light precision remains 36/38 (94.7%). The extra false positive in other conditions argues against replacing the live weights. The original deployed model is retained. Synthetic lighting test variants are correlated views of the same held-out photos, not independent real sunset recordings.
