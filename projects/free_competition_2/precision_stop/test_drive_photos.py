import json
import tempfile
import threading
import unittest
from pathlib import Path
import cv2
import numpy as np
from drive_photos import DrivePhotos

class PhotoTests(unittest.TestCase):
    def test_raw_preview_metadata_and_unique_sessions(self):
        with tempfile.TemporaryDirectory() as root:
            recorder=DrivePhotos(root)
            raw=np.zeros((544,960,3),dtype=np.uint8)
            preview=np.full_like(raw,255)
            meta={'estimated_gap_m':8.0}
            self.assertTrue(recorder.submit(raw,preview,meta))
            raw[:]=255;meta['estimated_gap_m']=99
            status=recorder.close()
            self.assertEqual(status['saved'],1)
            row=json.loads((recorder.path/'frames.jsonl').read_text())
            self.assertIsNone(row['distance_m'])
            self.assertEqual(row['metadata']['estimated_gap_m'],8.)
            self.assertEqual(row['height'],544)
            self.assertEqual(cv2.imread(str(recorder.path/row['raw_image'])).max(),0)
            self.assertEqual(cv2.imread(str(recorder.path/row['preview_image'])).min(),255)
            other=DrivePhotos(root);other.close()
            self.assertNotEqual(other.path,recorder.path)

    def test_bounded_queue_and_drain(self):
        entered=threading.Event();release=threading.Event()
        class Slow(DrivePhotos):
            def _write(self,job):
                entered.set();release.wait(3);super()._write(job)
        with tempfile.TemporaryDirectory() as root:
            recorder=Slow(root);frame=np.zeros((10,10,3),dtype=np.uint8)
            try:
                recorder.submit(frame,frame,{})
                self.assertTrue(entered.wait(2))
                self.assertTrue(recorder.submit(frame,frame,{}))
                self.assertTrue(recorder.submit(frame,frame,{}))
                self.assertFalse(recorder.submit(frame,frame,{}))
            finally:release.set();status=recorder.close()
            self.assertEqual(status['saved'],3)
            self.assertEqual(status['dropped'],1)

    def test_write_error_reported(self):
        class Broken(DrivePhotos):
            def _write(self,job):raise OSError('Disk unavailable')
        with tempfile.TemporaryDirectory() as root:
            recorder=Broken(root);frame=np.zeros((10,10,3),dtype=np.uint8)
            recorder.submit(frame,frame,{})
            status=recorder.close()
            self.assertIn('Disk unavailable',status['error'])

if __name__=='__main__':unittest.main()
