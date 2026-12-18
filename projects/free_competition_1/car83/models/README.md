**English** · [简体中文](README_ZH.md)

# Course sign checkpoint

`screen_yolo26n_v2_focus24.pt` is the latest course-specific YOLO26n checkpoint (about 5.1 MiB). It uses seven classes: arrow_left, arrow_right, stop, traffic_red, traffic_green, slow, no_entry.

Training lineage: 10-epoch synthetic training, 12-epoch screen-camera adaptation, then 24-epoch focused continuation. The last run recovered from power loss after epoch 1 and completed epochs 2-24; validation selected epoch 23. See [the complete report](../docs/FOCUS24_TRAINING_20261120.md).

The model was trained and checked with Ultralytics 8.4.135 in the private `car83-yolo26` Jetson environment. Preserve the existing NVIDIA PyTorch/CUDA installation. See the [project README](../README.md) for a camera-only launch command.

Evaluation at confidence 0.5 on 21 reused monitor-replay images: 19 true positives, four duplicate false positives, one false negative. Right arrows: 6/6; slow signs: 5/5; no-entry signs: 4/5. There are no camera-domain left-arrow or green-light examples in this evaluation. It is not independent real-course validation.

Raw camera videos, desktop screenshots, SSH credentials and temporary keys are not packaged here. Original/intermediate weights and detailed local training artifacts remain in the workspace and Jetson experiment directories. This checkpoint is derived from Ultralytics YOLO; upstream licensing terms continue to apply.

SHA-256: 49b780081426705a4a2f1e3128f8bd489495ab6d6155ff92b4678fc4f978ecac
