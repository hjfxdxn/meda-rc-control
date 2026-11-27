"""Check visible-track coverage and display-only extrapolation boundaries."""
import unittest
import cv2
import numpy as np
from track_vision import analyze_request, predict_path, scan_track


class PathPreviewTests(unittest.TestCase):
    def test_far_visible_coverage(self):
        mask = np.zeros((480, 640), np.uint8)
        cv2.line(mask, (320, 450), (380, 50), 255, 20)
        rows = scan_track(mask)
        self.assertGreaterEqual(len(rows), 28)
        self.assertLess(rows[-1][0], 60)

    def test_prediction_never_changes_command(self):
        for offset in [-90, 0, 90]:
            frame = np.full((480, 640, 3), 255, np.uint8)
            cv2.line(frame, (320+offset, 450), (370+offset, 120), (0,0,0), 24)
            disabled = analyze_request(frame, 300, prediction_pixels=0)[2]
            enabled = analyze_request(frame, 300, prediction_pixels=160)[2]
            self.assertEqual(disabled, enabled)
            self.assertEqual(enabled[1], 'follow')

    def test_extension_is_bounded(self):
        points = [(320+int((440-y)*.25), y) for y in range(440, 119, -10)]
        predicted = predict_path(points, (480,640), 160)
        self.assertGreater(len(predicted), 5)
        self.assertLessEqual(points[-1][1]-predicted[-1][1], 480*.18)
        self.assertTrue(all(0 <= x < 640 and 0 <= y < 480 for x,y in predicted))
        self.assertEqual(predict_path(points[:3], (480,640)), [])
        self.assertEqual(predict_path(points, (480,640), 0), [])

    def test_blank_remains_stopped(self):
        frame = np.full((480,640,3), 255, np.uint8)
        request = analyze_request(frame, 300)[2]
        self.assertEqual(request[1], 'lost')
        self.assertEqual(request[3], 0)


if __name__ == '__main__':
    unittest.main()
