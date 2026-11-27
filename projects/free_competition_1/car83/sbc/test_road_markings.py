"""Regression cases for transverse colored lines and selected fork overlays."""
import unittest
import cv2
import numpy as np
from road_markings import detect_markings, separate_markings, draw_markings
from track_vision import analyze_request, scan_track
from yolo_signs import Detection


def road():
    frame=np.full((480,640,3),255,np.uint8)
    cv2.line(frame,(320,450),(320,70),(0,0,0),22)
    return frame


class MarkingTests(unittest.TestCase):
    def test_crossing_colors_preserve_far_path(self):
        for color in [(0,0,240),(0,190,255),(40,170,40)]:
            frame=road()
            cv2.line(frame,(80,270),(560,270),color,12)
            surface=np.full((480,640),255,np.uint8)
            marks=detect_markings(frame,surface)
            self.assertEqual(len(marks),1)
            ink=cv2.inRange(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),0,90)
            repaired=separate_markings(ink,frame,marks)
            rows=scan_track(repaired)
            self.assertLess(rows[-1][0],90)
            marked,status,request=analyze_request(frame,100,sign_detections=[])
            self.assertEqual(request[1],'follow')
            self.assertIn('Marks:',status)
            self.assertTrue(np.any(np.all(marked[90:240,310:330]==(0,210,0),axis=2)))

    def test_no_unbounded_bridge(self):
        frame=np.full((480,640,3),255,np.uint8)
        cv2.line(frame,(320,450),(320,290),(0,0,0),20)
        cv2.line(frame,(320,150),(320,70),(0,0,0),20)
        cv2.line(frame,(80,270),(560,270),(0,0,240),12)
        surface=np.full((480,640),255,np.uint8)
        marks=detect_markings(frame,surface)
        ink=cv2.inRange(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),0,90)
        repaired=separate_markings(ink,frame,marks)
        self.assertEqual(int(repaired[220,320]),0)

    def test_signs_are_not_bars(self):
        frame=road()
        cv2.circle(frame,(180,150),30,(0,0,255),-1)
        self.assertEqual(detect_markings(frame,np.full((480,640),255,np.uint8)),[])

    def test_right_t_branch_is_drawn(self):
        frame=road()
        frame[:140]=255
        cv2.line(frame,(100,150),(540,150),(0,0,0),14)
        detections=[Detection('arrow_right',.95,(0,0,10,10))]
        marked,status,request=analyze_request(frame,100,sign_detections=detections)
        self.assertEqual(request[:2],('right','right'))
        self.assertGreater(request[2],0)
        self.assertTrue(np.any(np.all(marked[140:165,450:520]==(0,210,0),axis=2)))
        self.assertEqual(analyze_request(frame,100,sign_detections=[])[2][1],'undecided')

    def test_context_does_not_invent_zone_state(self):
        frame=road()
        cv2.line(frame,(80,270),(560,270),(0,190,255),12)
        marks=detect_markings(frame,np.full((480,640),255,np.uint8))
        self.assertIn('entry/exit unknown',marks[0]['meaning'])
        self.assertEqual(draw_markings(frame,marks,[(600,450),(600,70)]),[])


if __name__=='__main__':
    unittest.main()
