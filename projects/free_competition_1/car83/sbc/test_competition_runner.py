"""Exercise the full headless runner with a simulated UNO and camera."""
import contextlib
import tempfile
import json
from pathlib import Path
import io
import unittest
import time
from unittest.mock import patch
import numpy as np
import competition_run
from competition_control import packet


class Camera:
    def __init__(self):
        self.count = 0
        self.image = np.full((480, 640, 3), 255, np.uint8)
        self.image[20:475, 305:335] = 0

    def set(self, *args):
        pass

    def read(self):
        time.sleep(.06)
        self.count += 1
        return (True, self.image.copy()) if self.count <= 36 else (False, None)

    def release(self):
        pass


class Link:
    def __init__(self, disconnect=False):
        self.frames = []
        self.state = self.seq = self.uptime = 0
        self.disconnect = disconnect
        self.closed = False
        self.last_report = 0

    def write(self, frame):
        self.frames.append(frame)
        parts = frame.decode().strip().split(',')
        self.seq = int(parts[1])
        if parts[2] == 'reset':
            self.state = 0
        elif parts[2] == 'arm':
            self.state = 3  # Simulate completed calibration and an electronic sound.
        elif parts[2] == 'stop':
            self.state = 4

    def read_available(self):
        now=time.monotonic()
        if now-self.last_report<.1:
            return b""
        self.last_report=now
        self.uptime += 100
        if self.disconnect and self.uptime > 700:
            return b''
        return packet(f'car2,{self.uptime},{self.seq},{self.state},20,5,13,1822,1545')

    def close(self):
        self.closed = True


class RunnerTests(unittest.TestCase):
    def run_case(self, disconnect, unified=False):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        link = Link(disconnect)
        if unified:
            original_read=link.read_available
            def report():
                raw=original_read()
                if not raw:
                    return raw
                return packet(f'car3,{link.uptime},{link.seq},{link.state},20,5,13,1822,1515')
            link.read_available=report
        with patch.object(competition_run.cv2, 'VideoCapture', return_value=Camera()), \
             patch.object(competition_run, 'UsbSerial', return_value=link), \
             patch.object(competition_run, 'YoloSigns') as detector, \
             patch('sys.argv', ['competition_run.py', '--headless', '--drive',
                                '--output',tmp.name,'--serial-port', 'FAKE', '--yolo-model', 'FAKE.pt']+(['--unified'] if unified else [])), \
             contextlib.redirect_stdout(io.StringIO()):
            detector.return_value.detect.return_value = []
            with self.assertRaisesRegex(RuntimeError, 'Camera stopped'):
                competition_run.main()
        self.assertTrue(link.closed)
        folder,=list((Path(tmp.name)/'photos').glob('session_*'))
        records=[json.loads(line) for line in (folder/'frames.jsonl').read_text().splitlines()]
        self.assertEqual(records[0]['metadata']['kind'],'sound_start')
        self.assertEqual(records[-1]['metadata']['kind'],'stop_transition')
        self.assertTrue(all((folder/r[key]).exists()
                            for r in records for key in ['raw_image','preview_image']))
        parts = [frame.decode().split(',') for frame in link.frames]
        self.assertEqual(parts[0][2], 'reset')
        self.assertEqual(parts[-1][2], 'stop')
        arm_index = next(i for i, fields in enumerate(parts) if fields[2] == 'arm')
        self.assertTrue(all(fields[4] in ('0','1') for fields in parts))
        self.assertTrue(all(r['metadata'].get('requested_drive_level',0) in (0,1) for r in records))
        moving = [i for i, fields in enumerate(parts) if fields[2] == 'run' and fields[4] == '1']
        self.assertTrue(moving)
        self.assertGreater(min(moving), arm_index)
        return parts

    def test_unified_handshake(self):
        parts=self.run_case(False,True)
        self.assertTrue(all(p[0]=='v3' for p in parts))

    def test_sound_handshake_and_camera_failure_stop(self):
        self.run_case(False)

    def test_telemetry_loss_latches_stop(self):
        parts = self.run_case(True)
        first_stop = next(i for i, fields in enumerate(parts) if fields[2] == 'stop')
        self.assertLess(first_stop, len(parts) - 1)
        self.assertTrue(all(fields[2] == 'stop' for fields in parts[first_stop:]))


if __name__ == '__main__':
    unittest.main()
