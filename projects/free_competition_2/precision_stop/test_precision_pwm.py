import unittest
from precision_protocol import Telemetry, packet


class PrecisionPWMTests(unittest.TestCase):
    def test_legacy_and_unified_pulses(self):
        for pulse in (1515, 1615, 1665, 1715, 1765, 1766, 2015):
            decoder = Telemetry()
            decoder.feed(packet(f'pstop1,210,1,3,0,1,10,1822,{pulse}'), 2)
            self.assertEqual(decoder.last is not None, pulse in (1515, 1615, 1665, 1765))
