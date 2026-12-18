import unittest
import numpy as np
from competition_vision import analyze_request
from path_continuity import PathContinuity


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.gate = PathContinuity()

    def step(self, t, span=200, reason='FOLLOW_PATH', drive=2, fork=False):
        obs = dict(shape=(480, 640), visible_fork=fork,
                   path=[(320, 450-i*span//10) for i in range(11)])
        return self.gate.filter(obs, ('unknown', 'follow', 2, 0), 2, drive, reason, t)

    def test_recovery_and_partial(self):
        self.assertEqual([self.step(i*.07)[1] for i in range(4)], [0, 1, 1, 2])
        self.assertEqual(self.step(.28, 65)[1:], (1, 'PARTIAL_TRACK'))
        self.assertEqual(self.step(.35, 80)[1], 1)
        self.assertEqual(self.step(.42, 65)[1], 0)
        self.assertEqual(self.step(.49)[1], 0)

    def test_no_blind_drive(self):
        for i in range(4):
            self.step(i*.07)
        self.assertEqual(self.step(.28, 65, fork=True)[1], 0)
        self.assertEqual(self.step(.35, 65)[1], 0)
        self.assertEqual(self.step(.42, 0)[1], 0)

    def test_stop_and_rearm(self):
        for reason in ('PATH_UNDECIDED', 'PATH_LOST', 'NO_ENTRY_ON_SELECTED_PATH',
                       'SIGNAL', 'STOP_SIGN', 'FAULT', 'FINISH_BAR'):
            self.setUp()
            for i in range(4):
                self.step(i*.07)
            self.assertEqual(self.step(.28, reason=reason, drive=0)[1:], (0, reason))
            self.assertEqual(self.step(.35)[1], 0)

    def test_glare_and_background(self):
        frame = np.full((480,640,3), 240, np.uint8)
        frame[:,610:630] = 5
        self.assertEqual(analyze_request(frame, sign_detections=[])[2][1], 'lost')
        frame[170:,295:345] = 40
        frame[300:410,315:325] = 112
        self.assertEqual(analyze_request(frame, sign_detections=[])[2][1], 'follow')
        frame[:]=255
        self.assertEqual(analyze_request(frame, sign_detections=[])[2][1], 'lost')

    def test_adaptive_and_forks(self):
        from competition_vision import fork_geometry
        from race_state import RaceState
        r = RaceState(legacy_finish=False, external_recovery=True)
        self.assertEqual(r.choose('unknown',False,False,False,0),'lost')
        self.assertEqual(r.choose('unknown',False,True,False,.08),'follow')
        self.assertFalse(fork_geometry([(400,[300,318])]*4,640))
        self.assertTrue(fork_geometry([(400,[310,330]),(390,[305,335]),(380,[300,340])],640))
        for white, dark in [(140,45),(225,108)]:
            frame = np.full((480,640,3),white,np.uint8)
            frame[140:,300:340] = dark
            self.assertEqual(analyze_request(frame,sign_detections=[])[2][1],'follow')

    def test_bend_limited(self):
        for i in range(4):
            self.step(i*.07)
        obs=dict(shape=(480,640),visible_fork=False,path=[(320+i*7,450-i*18) for i in range(12)])
        s,d,_=self.gate.filter(obs,('unknown','follow',25,0),25,2,'FOLLOW_PATH',.28)
        self.assertEqual(d,1)
        self.assertLessEqual(abs(s-2),10)

    def test_edge_bend_must_lead_inward(self):
        import cv2
        frame = np.full((480,640,3),225,np.uint8)
        cv2.line(frame,(568,479),(405,90),(20,20,20),42)
        obs = {}
        req = analyze_request(frame,sign_detections=[],observation=obs)[2]
        self.assertEqual(req[1],'follow')
        for i in range(6):
            result = self.gate.filter(obs,req,req[2],2,'FOLLOW_PATH',i*.07)
        self.assertEqual(result[1:],(1,'EDGE_TRACK'))
        frame[:]=225
        frame[:,550:595]=20
        self.assertEqual(analyze_request(frame,sign_detections=[])[2][1],'lost')

    def test_fluctuating_tape_width_and_real_t(self):
        from race_state import RaceState
        from sign_pass_control import SignPassControl
        race = RaceState(legacy_finish=False, external_recovery=True)
        policy = SignPassControl()
        def step(i, half, junction=False):
            frame = np.full((480,640,3),230,np.uint8)
            if half:
                frame[200:,320-half:320+half] = 25
            if junction:
                frame[190:212,105:535] = 25
            t = i*.07
            obs = {}
            policy.observe_signs([],t)
            _,_,req = analyze_request(frame,0,race,[],observation=obs,
                                      direction_policy=policy.direction)
            result = self.gate.filter(obs,req,*policy.step(obs,req,t),t)
            policy.previous_drive = result[1]
            return result[1]
        levels = [step(i,half) for i,half in enumerate([76,85,79,89]*5)]
        self.assertEqual(levels,[0,1,1]+[2]*17)
        self.assertEqual(step(20,76,True),0)
        self.assertEqual(step(21,0),0)
