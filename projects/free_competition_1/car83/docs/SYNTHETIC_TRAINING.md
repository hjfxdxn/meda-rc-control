**English** · [简体中文](SYNTHETIC_TRAINING_ZH.md)

# Camera simulation and synthetic training

**Superseded for the current task:** use [the confirmed map simulator](MAP_SIMULATOR.md), original school images and the seven-class schema. The generic-route example below and its eight-class archive are historical prototypes; do not use them to train the current detector.

Open `sbc/trainning/drive-camera.html` directly in a browser. It is standalone and needs no network libraries. Start/pause the motion, adjust speed or lateral camera offset, and hide controls with H when filming the display. The output is a pinhole-style perspective illustration at 640 x 480, not a physics simulator or a validated official route.

The practice route includes black curves, Y branches and illustrative signs. Signs move from the distance toward and out of the camera view. Camera offset changes the visible line position. No command is sent to a vehicle.

Export generates a TAR archive with 320 training, 80 validation and 80 test images, normalized YOLO labels, dataset YAML and a reproducible manifest. It includes background-only examples and varies distance, camera height/pitch, lateral position and ground brightness. Labels cover the visible clipped sign rectangles. UI and annotation overlays are excluded from images. Validation and test use independent seeds, but all splits share the same renderer: synthetic accuracy does not establish real-world accuracy.

The sign artwork is illustrative, especially STOP/SLOW text and the slow-zone end marker. Confirm the actual signs, collect mounted-camera images and fine-tune on those before deployment. Synthetic warm-up is transfer learning from pretrained YOLO26n, not training a foundation model from scratch. Never use mirrored augmentation without relabeling directional signs.

## Verified Jetson inventory

User terminal on 2026-11-20 reported Ubuntu 22.04.5 aarch64, L4T R36.4.4, Conda environments `base` and `yolo`, and about 34 GB free. PyTorch/CUDA/Ultralytics versions have not yet been verified.

## Prepare and run

Upload the complete `sbc` directory and the exported archive into a private working directory. Do not overwrite a currently running vehicle program. Extract the archive into `datasets/course_signs`.

```bash
conda create -n car83-yolo26 --clone yolo
conda activate car83-yolo26
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
python -c "import ultralytics; print(ultralytics.__version__)"
python train_course_signs.py --dataset datasets/course_signs --validate-only
python train_course_signs.py --dataset datasets/course_signs --epochs 1 --batch 2
python train_course_signs.py --dataset datasets/course_signs --epochs 30 --batch 4
```

Inspect the installed package versions before any dependency changes; do not modify `base`, shared `yolo`, or JetPack. If YOLO26 is unsupported, install a verified compatible Ultralytics release in the clone without replacing NVIDIA torch/torchvision. The first training run may download pretrained `yolo26n.pt`. The one-epoch command is a smoke test, not model acceptance. Lower the batch size if memory is insufficient.

Training outputs are under `datasets/runs/`; Ultralytics creates a numbered run directory if the name exists. `weights/best.pt` is a synthetic checkpoint only. Test it in preview without serial output, then fine-tune with real course data before considering powered trials.
