"""Synthetic regressions for bends, partial tape and sign passage."""
import unittest
import cv2
import numpy as np
from competition_vision import analyze_request, terminal_bar
from race_state import RaceState
from path_continuity import PathContinuity
from sign_pass_control import Passage
from yolo_signs import Detection


class CourseTests(unittest.TestCase):
    def test_bend_vs_cap(self):
        mask=np.zeros((480,640),np.uint8)
        cv2.polylines(mask,[np.array([(320,480),(330,400),(360,360),(455,320),(639,300)])],False,255,48)
        self.assertFalse(terminal_bar(mask))
        mask[:]=0
        mask[320:,280:360]=255
        mask[305:325,200:440]=255
        self.assertTrue(terminal_bar(mask))
        mask[180:320,305:335]=255
        self.assertFalse(terminal_bar(mask))

    def test_edge_taper_and_vertical_border(self):
        im=np.full((480,640,3),200,np.uint8)
        cv2.fillConvexPoly(im,np.array([(0,140),(31,140),(150,479),(0,479)]),(22,22,22))
        for img,sign in [(im,-1),(cv2.flip(im,1),1)]:
            req=analyze_request(img,sign_detections=[])[2]
            self.assertEqual(req[1],'follow')
            self.assertGreater(req[2]*sign,0)
        im[:,0:160]=25
        self.assertEqual(analyze_request(im,sign_detections=[])[2][1],'lost')

    def test_turn_and_mirror(self):
        im=np.full((480,640,3),225,np.uint8)
        cv2.line(im,(124,479),(196,120),(20,20,20),52)
        cv2.line(im,(158,330),(590,180),(20,20,20),40)
        for img,direction,sign in [(im,'right',1),(cv2.flip(im,1),'left',-1)]:
            r=RaceState(legacy_finish=False,external_recovery=True)
            r.pending=direction
            req=analyze_request(img,race=r,sign_detections=[])[2]
            self.assertEqual(req[1],direction)
            self.assertGreater(req[2]*sign,0)

    def test_brief_fork_dropout(self):
        r=RaceState(legacy_finish=False,external_recovery=True)
        r.pending='right'
        self.assertEqual(r.choose('unknown',True,True,False,0),'right')
        for i in range(3):
            self.assertEqual(r.choose('unknown',False,True,False,.1*(i+1)),'right')
        self.assertEqual(r.choose('unknown',True,True,False,.4),'right')
        self.assertEqual(r.completed,0)
        for i in range(7):r.choose('unknown',False,True,False,.5+.1*i)
        self.assertEqual(r.completed,1)
        self.assertIsNone(r.active)

    def test_continuous_transition_and_stop(self):
        g=PathContinuity()
        obs=dict(shape=(480,640),path=[(320,460-i*20) for i in range(12)])
        for i in range(5):
            g.filter(obs,('unknown','follow',2,0),2,2,'FOLLOW_PATH',.07*i)
        self.assertEqual(g.filter(obs,('right','right',9,0),9,2,'FOLLOW_PATH',.35)[1],1)
        self.assertEqual(g.filter(obs,('unknown','lost',0,0),0,0,'PATH_LOST',.42)[1],0)

    def test_close_sign_shortens_delay_only_with_motion(self):
        for label,expected in [('stop',True),('slow',False)]:
            p=Passage(.6)
            for n in range(4):
                p.update([Detection(label,.95,(2,160,170,375))],(480,640),n*.1,True)
            for n in range(4,15):
                self.assertFalse(p.update([],(480,640),n*.1,False))
            for n in range(15,23):p.update([],(480,640),n*.1,True)
            self.assertEqual(p.served,expected)
