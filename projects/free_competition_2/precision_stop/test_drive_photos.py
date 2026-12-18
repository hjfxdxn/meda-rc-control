import json
import tempfile
import threading
import unittest
from pathlib import Path
import cv2
import numpy as np
from drive_photos import DrivePhotos, RacePhotos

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
                self.assertTrue(recorder.submit(frame,frame,{'kind':'stop_transition'}))
            finally:release.set();status=recorder.close()
            self.assertEqual(status['saved'],4)
            self.assertEqual(status['dropped'],1)

    def test_write_error_reported(self):
        class Broken(DrivePhotos):
            def _write(self,job):raise OSError('Disk unavailable')
        with tempfile.TemporaryDirectory() as root:
            recorder=Broken(root);frame=np.zeros((10,10,3),dtype=np.uint8)
            recorder.submit(frame,frame,{})
            status=recorder.close()
            self.assertIn('Disk unavailable',status['error'])

    def test_sound_start_pause_resume_and_retirement(self):
        with tempfile.TemporaryDirectory() as root:
            photos=RacePhotos(root,1)
            raw=np.zeros((30,40,3),np.uint8)
            def feed(now,running,moving,terminal=False):
                photos.update(now,raw,255-raw,{'reason':'test'},running=running,
                              moving=moving,terminal=terminal)
                photos.writer.pending.join()
            feed(0,False,False)
            self.assertFalse(photos.writer.path.exists())
            feed(1,True,True)
            feed(1.2,True,True)
            feed(2,True,True)
            feed(2.1,True,False)
            feed(5,True,False)
            feed(6,True,True)
            feed(6.1,True,False,True)
            photos.writer.worker.join(2)
            path=photos.writer.path
            self.assertEqual(json.loads((path/'capture_status.json').read_text())['saved'],5)
            rows=[json.loads(line) for line in (path/'frames.jsonl').read_text().splitlines()]
            self.assertEqual([r['metadata']['kind'] for r in rows],
                             ['sound_start','running_interval','pause','resume','stop_transition'])
            self.assertEqual(len(list(path.glob('*.jpg'))),10)
            photos.reset()
            feed(9,True,True)
            feed(10,False,False)
            self.assertNotEqual(path,photos.writer.path)
            self.assertEqual(photos.close()['saved'],2)

    def test_failure_does_not_abort_control(self):
        with tempfile.TemporaryDirectory() as root:
            bad=Path(root)/'file'
            bad.touch()
            photos=RacePhotos(bad,1)
            frame=np.zeros((20,20,3),np.uint8)
            photos.update(0,frame,frame,{'reason':'start'},running=True,moving=True)
            photos.writer.worker.join(2)
            self.assertTrue(photos.writer.error)
            photos.update(1,frame,frame,{'reason':'continue'},running=True,moving=True)
            self.assertEqual(photos.close()['saved'],0)

if __name__=='__main__':unittest.main()
