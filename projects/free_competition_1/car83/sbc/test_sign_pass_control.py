"""Sign passage must not be inferred from a single missed detection."""
import unittest
from sign_pass_control import SignPassControl
from yolo_signs import Detection

REQUEST=('unknown','follow',0,0)
OBS={'shape':(480,640),'path':[(320,470),(320,280)],'rows':[], 'fork':False,'markings':[]}


class PassageTests(unittest.TestCase):
    def setUp(self):
        self.c=SignPassControl(pass_seconds=.6)
        self.now=0.
    def step(self, labels=(), box=(15,140,150,350), request=REQUEST):
        self.now+=.1
        self.c.observe_signs([Detection(l,.95,box) for l in labels],self.now)
        return self.c.step(OBS,request,self.now)
    def test_pass_stop_hold_and_no_repeat(self):
        for _ in range(4):self.assertEqual(self.step(['stop'])[1],2)
        self.assertEqual(self.c.stop_pass.phase,'EXIT_EDGE')
        for _ in range(2):self.assertEqual(self.step()[1],2)
        self.assertEqual(self.c.stop_count,0)
        for _ in range(12):self.step()
        self.assertEqual(self.c.stop_count,1)
        self.assertEqual(self.step(['stop'])[1],0)
        for _ in range(25):result=self.step(['stop'])
        self.assertEqual(result[1],2)
        self.assertEqual(self.c.stop_count,1)
    def test_far_disappearance_is_not_passage(self):
        for _ in range(4):self.step(['stop'],(250,100,290,140))
        for _ in range(30):self.step()
        self.assertEqual(self.c.stop_count,0)
    def test_lost_path_does_not_count_as_travel(self):
        for _ in range(4):self.step(['stop'])
        for _ in range(25):self.step(request=('unknown','lost',0,0))
        self.assertEqual(self.c.stop_count,0)
    def test_signal_waits_before_passage_and_for_green(self):
        for _ in range(3):result=self.step(['traffic_red'],(250,160,350,300))
        self.assertEqual(result[1:],(0,'SIGNAL'))
        for _ in range(25):self.step(['traffic_red'],(250,160,350,300))
        for _ in range(3):result=self.step(['traffic_green'],(250,160,350,300))
        self.assertEqual(result[1],2)
    def test_old_red_line_finish_is_disabled(self):
        self.c.stop_count=3
        observation=dict(OBS,markings=[{'color':'red','hit_y':.9}])
        self.c.observe_signs([],0)
        self.assertEqual(self.c.step(observation,REQUEST,0)[1],2)
        self.assertIsNone(self.c.halt)


if __name__=='__main__':unittest.main()
