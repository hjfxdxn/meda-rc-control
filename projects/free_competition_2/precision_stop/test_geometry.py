import unittest
from geometry import pair_distance, desired_speed

class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.c=dict(fx=640,pillar_center_spacing_m=1.5,camera_to_front_m=.25,pillar_plane_beyond_line_m=.1,
            stop_margin_m=.25,deceleration_m_s2=.5,command_latency_s=.2,cruise_speed_m_s=1)
    def test_known_projection(self):
        z,g=pair_distance(432,528,self.c)
        self.assertAlmostEqual(z,10); self.assertAlmostEqual(g,9.65)
    def test_bad_pair(self):
        with self.assertRaises(ValueError):pair_distance(500,500,self.c)
    def test_stop_and_fault(self):
        self.assertEqual(desired_speed(.2,self.c),0)
        self.assertEqual(desired_speed(10,self.c,False),0)
    def test_braking_envelope(self):
        for gap in [.3,.5,1,3]:
            v=desired_speed(gap,self.c)
            self.assertLessEqual(v*.2+v*v/(2*.5),gap-.25+1e-8)

if __name__=='__main__':unittest.main()
