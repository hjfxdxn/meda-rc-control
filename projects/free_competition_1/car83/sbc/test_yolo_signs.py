"""Offline integration tests; no GPU, network or Ultralytics install required."""
import unittest
from pathlib import Path
import cv2
from race_state import RaceState
from track_vision import analyze_request
from yolo_signs import Detection, YoloSigns, select_arrow


class SignIntegrationTests(unittest.TestCase):
    def test_missing_weights(self):
        with self.assertRaises(ValueError):
            YoloSigns(Path(__file__).with_name("missing-course-weights.pt"))

    def test_conflicting_arrows(self):
        boxes = [Detection("arrow_left", .9, (0, 0, 10, 10)),
                 Detection("arrow_right", .95, (20, 0, 30, 10))]
        self.assertEqual(select_arrow(boxes), "unknown")

    def test_yolo_memory_and_no_legacy_fallback(self):
        files = sorted(Path(__file__).with_name("trainning").glob("*.png"))
        images = [cv2.resize(cv2.imread(str(p)), (640, 480)) for p in files]
        race = RaceState()
        # An actual legacy arrow image must not override an empty YOLO result.
        self.assertEqual(analyze_request(images[2], 0, RaceState(), [])[2][1], "undecided")
        for direction in ("left", "right"):
            race = RaceState()
            detections = [Detection("arrow_" + direction, .9, (0, 0, 10, 10))]
            for _ in range(3):
                analyze_request(images[3], 0, race, detections)
            self.assertEqual(race.pending, direction)
            result = analyze_request(images[1], 0, race, [])[2]
            self.assertEqual(result[:2], (direction, direction))
            self.assertEqual(result[3], 0)


if __name__ == "__main__":
    unittest.main()
