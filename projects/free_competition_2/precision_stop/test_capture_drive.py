import threading
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from capture_drive import Drive,packet,telemetry

def report(state='READY',d6=1515):
    raw=f'ccap2,4000,0,{state},1822,{d6}'.encode()
    return raw+f',{sum(raw)&255:02x}\n'.encode()

class FakeSerial:
    def __init__(self,*a,**kw):self.writes=[]
    def read(self,n):return report()
    def write(self,data):self.writes.append(data)
    def close(self):pass

class DriveTests(unittest.TestCase):
    def test_telemetry_identity_and_checksum(self):
        self.assertEqual(telemetry(report())['d6'],1515)
        self.assertIsNone(telemetry(b'NEUTRAL_ONLY D6_us=1515\n'))
        self.assertIsNone(telemetry(report().replace(b'1515',b'1615')))
        self.assertIsNone(telemetry(report('READY',1615)))
    def test_range_rejects_normal_and_reverse(self):
        for offset in (-100,0,99,151,500):
            with self.assertRaises(ValueError):packet(1,'run',offset)
        self.assertIn(b'run,100',packet(1,'run',100))
    def test_no_autostart_and_lease_stop(self):
        with patch.dict('sys.modules',{'serial':SimpleNamespace(Serial=FakeSerial)}):
            d=Drive('fake')
            try:
                deadline=time.monotonic()+1
                while not d.status()['fresh'] and time.monotonic()<deadline:time.sleep(.01)
                self.assertFalse(d.status()['active'])
                self.assertTrue(all(b',stop,0,' in x for x in d.serial.writes))
                d.start();time.sleep(.1)
                self.assertTrue(any(b',run,100,' in x for x in d.serial.writes))
                time.sleep(.3)
                self.assertFalse(d.status()['active'])
                self.assertIn(b',stop,0,',d.serial.writes[-1])
            finally:d.close()
            with self.assertRaises(RuntimeError):d.start()

if __name__=='__main__':unittest.main()
