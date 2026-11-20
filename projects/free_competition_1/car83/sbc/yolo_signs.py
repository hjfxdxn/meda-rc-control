"""Optional course-specific YOLO detector; no dependency or model auto-download."""
from dataclasses import dataclass
from pathlib import Path
import math

CLASSES = ("arrow_left", "arrow_right", "stop", "traffic_red",
           "traffic_green", "slow", "no_entry")


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    box: tuple


def select_arrow(detections):
    """Conflicting directions must not produce an arbitrary route choice."""
    directions = {d.label[6:] for d in detections
                  if d.label in ("arrow_left", "arrow_right")}
    return next(iter(directions)) if len(directions) == 1 else "unknown"


class YoloSigns:
    def __init__(self, weights, confidence=0.5, image_size=640, device=None):
        path = Path(weights)
        if not path.is_file():
            raise ValueError(f"Local trained model not found: {path}")
        if not 0 < confidence <= 1 or image_size < 32 or image_size % 32:
            raise ValueError("Confidence must be in (0, 1]; image size must be a positive multiple of 32")
        from ultralytics import YOLO
        self.model = YOLO(str(path), task="detect")
        names = self.model.names
        self.names = dict(enumerate(names)) if isinstance(names, list) else names
        if set(self.names.values()) != set(CLASSES) or len(self.names) != len(CLASSES):
            raise ValueError("Model must contain exactly the seven course classes; generic COCO weights are not supported")
        self.confidence, self.image_size, self.device = confidence, image_size, device

    def detect(self, frame):
        results = self.model.predict(source=frame, conf=self.confidence,
                                     imgsz=self.image_size, device=self.device,
                                     verbose=False)
        detections = []
        h, w = frame.shape[:2]
        for box in results[0].boxes:
            score = float(box.conf.item())
            coords = box.xyxy[0].tolist()
            if not math.isfinite(score) or score < self.confidence or not all(map(math.isfinite, coords)):
                continue
            x1, y1, x2, y2 = coords
            bounds = (max(0, min(w, int(x1))), max(0, min(h, int(y1))),
                      max(0, min(w, int(x2))), max(0, min(h, int(y2))))
            if bounds[2] > bounds[0] and bounds[3] > bounds[1]:
                detections.append(Detection(self.names[int(box.cls.item())], score, bounds))
        return detections


def draw_detections(frame, detections):
    import cv2
    for d in detections:
        x1, y1, x2, y2 = d.box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 100, 0), 2)
        cv2.putText(frame, f"{d.label} {d.confidence:.2f}", (x1, max(15, y1-5)),
                    cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 100, 0), 2)
