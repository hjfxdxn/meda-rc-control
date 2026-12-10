import json
import tempfile
import unittest
from capture_session import CaptureSession, parse_distance

class CaptureTests(unittest.TestCase):
    def test_distance_validation(self):
        self.assertEqual(parse_distance('1.25'),1.25)
        for text in ('nan','inf','-1','101',''):
            with self.assertRaises(ValueError): parse_distance(text)
    def test_annotation_is_bound_to_frame(self):
        with tempfile.TemporaryDirectory() as root:
            s=CaptureSession(root)
            s.annotate({'id':'run_001_frame_000003','run':1,'raw_image':'frame.jpg'},'2.5')
            s.new_run()
            row=json.loads((s.path/'distances.jsonl').read_text())
            self.assertEqual(row['frame_id'],'run_001_frame_000003')
            self.assertEqual(row['run'],1)
            self.assertEqual(row['distance_m'],2.5)
            self.assertEqual(s.run,2)
    def test_session_paths_do_not_collide(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertNotEqual(CaptureSession(root).path,CaptureSession(root).path)

if __name__=='__main__': unittest.main()
