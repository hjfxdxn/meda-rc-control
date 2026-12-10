import unittest
from straight_guidance import Guidance
from capture_drive import packet, telemetry, Drive
from test_capture_drive import FakeSerial
from unittest.mock import patch
from types import SimpleNamespace
import time

def pair(dx=0):
    return [{'class_id':0,'confidence':.9,'xyxy':[x+dx,100,x+dx+40,200]} for x in (350,570)]

class GuidanceTests(unittest.TestCase):
    def test_confirmation_direction_and_loss(self):
        g=Guidance()
        self.assertFalse(g.update(pair(),960,540)['valid'])
        g.update(pair(),960,540)
        self.assertEqual(g.update(pair(),960,540)['offset_us'],0)
        self.assertGreater(g.update(pair(80),960,540)['offset_us'],0)
        self.assertFalse(g.update(pair()[:1],960,540)['valid'])
        self.assertFalse(g.update(pair(),960,540)['valid'])

    def test_clipping_ambiguity_and_duplicates(self):
        for bad in (pair(-351),pair()+[{'class_id':0,'confidence':.8,'xyxy':[700,100,740,200]}]):
            g=Guidance()
            for _ in range(5):self.assertFalse(g.update(bad,960,540)['valid'])
        g=Guidance()
        for _ in range(3):result=g.update(pair()+pair(),960,540)
        self.assertTrue(result['valid'])

    def test_trim_only_when_parked_and_wire_version(self):
        self.assertIn(b'cap2,1,stop,0,1817',packet(1,'stop',0,1817))
        raw=b'ccap1,4000,0,READY,1822,1515'
        self.assertIsNone(telemetry(raw+f',{sum(raw)&255:02x}'.encode()))
        with patch.dict('sys.modules',{'serial':SimpleNamespace(Serial=FakeSerial)}):
            d=Drive('fake')
            try:
                deadline=time.monotonic()+1
                while not d.status()['fresh'] and time.monotonic()<deadline:time.sleep(.01)
                d.trim(1817)
                with self.assertRaises(RuntimeError):d.start() # old centre not acknowledged
                d.trim(1822);d.start()
                with self.assertRaises(RuntimeError):d.trim(1817)
                d.stop();d.trim(1817)
                self.assertEqual(d.center_us,1817)
            finally:d.close()

if __name__=='__main__':unittest.main()
