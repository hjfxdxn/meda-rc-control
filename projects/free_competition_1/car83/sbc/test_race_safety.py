import unittest
import numpy as np
from competition_vision import terminal_bar
from competition_control import Telemetry, packet, encode_command
from sign_pass_control import SignPassControl
from yolo_signs import Detection


class SafetyTests(unittest.TestCase):
    def test_terminal_and_crossing(self):
        image=np.zeros((480,640),np.uint8)
        image[320:,308:332]=255
        image[310:326,240:400]=255
        self.assertTrue(terminal_bar(image))
        image[:320,308:332]=255
        self.assertFalse(terminal_bar(image))

    def test_unified_rejects_old_telemetry(self):
        t=Telemetry(unified=True)
        t.feed(packet('car2,200,1,0,0,1,10,1822,1515'),1)
        self.assertIsNone(t.last)
        t.feed(packet('car3,210,1,0,0,1,10,1822,1515'),2)
        self.assertTrue(t.fresh(2))
        self.assertTrue(encode_command(1,'run',25,2,unified=True).startswith(b'v3,'))
        with self.assertRaises(ValueError):
            encode_command(2,'run',0,-1,unified=True)

    def test_line_drive_telemetry(self):
        for pulse in (1515, 1615, 1665, 1765, 1766, 2015):
            t = Telemetry(unified=True)
            t.feed(packet(f'car3,210,1,3,0,1,10,1822,{pulse}'), 2)
            self.assertEqual(t.last is not None, pulse in (1515, 1615, 1665, 1765))

    def test_neutral_is_not_forward_progress(self):
        c=SignPassControl()
        for i in range(25):
            c.observe_signs([Detection('stop',.9,(10,100,150,360))] if i<4 else [],i*.1)
            c.step({'motion_confirmed':False},('unknown','follow',0,0),i*.1)
        self.assertEqual(c.stop_count,0)
