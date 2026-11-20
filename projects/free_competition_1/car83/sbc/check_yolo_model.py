"""Verify a trained model through the application adapter, without serial output."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np

from yolo_signs import YoloSigns, draw_detections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()
    detector = YoloSigns(args.model, confidence=0.25, device=args.device)
    selected, seen = [], set()
    for image in sorted((args.dataset / "images/test").glob("*.png")):
        label = args.dataset / "labels/test" / (image.stem + ".txt")
        classes = {int(row.split()[0]) for row in label.read_text().splitlines() if row.strip()}
        if classes - seen:
            selected.append(image)
            seen.update(classes)
    if len(seen) != 7:
        raise ValueError("Test set does not cover every class")
    # Warm up independently of the recorded timings.
    detector.detect(cv2.imread(str(selected[0])))
    args.output.mkdir(parents=True, exist_ok=True)
    records, tiles = [], []
    for image in selected:
        frame = cv2.imread(str(image))
        start = perf_counter()
        detections = detector.detect(frame)
        elapsed = 1000 * (perf_counter() - start)
        records.append({"image": image.name, "adapter_ms": elapsed,
                        "detections": [{"label": d.label, "confidence": d.confidence,
                                        "box": d.box} for d in detections]})
        draw_detections(frame, detections)
        cv2.imwrite(str(args.output / image.name), frame)
        tile = cv2.resize(frame, (320, 240))
        cv2.putText(tile, image.stem, (5, 230), cv2.FONT_HERSHEY_SIMPLEX, .4, (20, 20, 20), 1)
        tiles.append(tile)
    while len(tiles) % 3:
        tiles.append(np.full((240, 320, 3), 240, np.uint8))
    montage = np.vstack([np.hstack(tiles[i:i+3]) for i in range(0, len(tiles), 3)])
    cv2.imwrite(str(args.output / "predictions.jpg"), montage)
    report = {"model": str(args.model.resolve()), "serial_opened": False,
              "median_adapter_ms": float(np.median([r["adapter_ms"] for r in records])),
              "samples": records}
    (args.output / "adapter_check.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "samples"}, indent=2))


if __name__ == "__main__":
    main()
