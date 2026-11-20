"""Validate a generated course dataset and fine-tune a pretrained YOLO detector."""
import argparse
import json
import os
import sys
import shutil
from pathlib import Path

from yolo_signs import CLASSES


def validate(root):
    """Reject empty splits, malformed boxes and inconsistent synthetic manifests."""
    counts = {}
    for split in ("train", "val", "test"):
        images = sorted((root / "images" / split).glob("*.png"))
        if not images:
            raise ValueError(f"No PNG images in {split}")
        seen = set()
        boxes = 0
        for image in images:
            label = root / "labels" / split / (image.stem + ".txt")
            for line in label.read_text().splitlines():
                parts = line.split()
                if len(parts) != 5:
                    raise ValueError(f"Invalid label: {label}")
                category = int(parts[0])
                x, y, w, h = map(float, parts[1:])
                if not (0 <= category < len(CLASSES) and 0 < w <= 1 and 0 < h <= 1
                        and w/2-1e-5 <= x <= 1-w/2+1e-5
                        and h/2-1e-5 <= y <= 1-h/2+1e-5):
                    raise ValueError(f"Out-of-bounds label: {label}")
                seen.add(category)
                boxes += 1
        if seen != set(range(len(CLASSES))):
            raise ValueError(f"Missing classes in {split}: {set(range(len(CLASSES))) - seen}")
        counts[split] = {"images": len(images), "boxes": boxes}
    manifest = root / "manifest.json"
    if manifest.exists():
        records = json.loads(manifest.read_text())
        seeds = [r["seed"] for r in records]
        if len(seeds) != len(set(seeds)):
            raise ValueError("Synthetic split seed leakage")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--model", default="yolo26n.pt")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="0")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--name", default="synthetic_yolo26n")
    parser.add_argument("--amp", action="store_true", help="Enable AMP after checking Jetson support")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    root = args.dataset.resolve()
    print(json.dumps(validate(root), indent=2))
    if args.validate_only:
        return
    if (os.environ.get("CONDA_DEFAULT_ENV") in ("base", "yolo")
            or Path(sys.prefix).name in ("miniconda3", "yolo")):
        parser.error("Activate a private cloned environment, not base or the shared yolo environment")
    if args.epochs < 1 or args.batch < 1 or args.imgsz < 32 or args.imgsz % 32 or args.workers < 0:
        parser.error("Use positive epochs/batch and an image size divisible by 32")
    import torch
    from ultralytics import YOLO
    if args.device != "cpu" and not torch.cuda.is_available():
        parser.error("CUDA is unavailable; check the Jetson-compatible PyTorch build")
    # Generate an absolute-path config; keep the portable downloaded YAML intact.
    config = root / "data-local.yaml"
    config.write_text("path: " + json.dumps(str(root)) + "\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n" +
                      "".join(f"  {i}: {name}\n" for i, name in enumerate(CLASSES)))
    model = YOLO(args.model)
    model.train(data=str(config), epochs=args.epochs, batch=args.batch,
                imgsz=args.imgsz, device=args.device, workers=args.workers, seed=83,
                project=str(root.parent / "runs"), name=args.name, amp=args.amp,
                fliplr=0.0, flipud=0.0, degrees=0.0, mosaic=0.0, hsv_h=0.0)
    # Horizontal flips would silently reverse left/right labels. Keep them off.
    best = Path(model.trainer.best)
    metrics = YOLO(str(best)).val(data=str(config), split="test", device=args.device,
                                 imgsz=args.imgsz, batch=args.batch, workers=args.workers)
    report = {"dataset": str(root), "checkpoint": str(best),
              "classes": list(CLASSES), "synthetic_only": True,
              "torch": torch.__version__, "cuda": torch.version.cuda,
              "test_metrics": metrics.results_dict}
    (best.parent.parent / "training_summary.json").write_text(json.dumps(report, indent=2, default=float))
    target = root.parent / "models" / (best.parent.parent.name + ".pt")
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(best, target)
    print(f"Validated synthetic checkpoint: {target}")
    print("Synthetic warm-up finished. Real-course fine-tuning and validation are still required.")


if __name__ == "__main__":
    main()
