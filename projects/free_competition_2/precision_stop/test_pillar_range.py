import unittest
from unittest.mock import patch
import numpy as np
from pillar_range import select_pair, PillarRange


def box(x,y=110):
    return dict(class_id=0, confidence=.8, xyxy=[x,y,x+42,y+125])


class RangingTests(unittest.TestCase):
    def test_pair(self):
        pair=[box(360),box(570)]
        self.assertEqual(select_pair([],960,544)[1],'NO_PILLAR')
        self.assertEqual(select_pair(pair[:1],960,544)[1],'SINGLE_PILLAR')
        self.assertEqual(select_pair(pair+[box(60,340)],960,544)[0],pair)
        self.assertEqual(select_pair(pair+[box(150)],960,544)[1],'AMBIGUOUS_PAIRS')
        self.assertEqual(select_pair([box(1),box(210)],960,544)[1],'CLIPPED_PILLAR')
        self.assertEqual(select_pair(pair+pair,960,544)[0],pair)
        self.assertEqual(select_pair([box(100),box(800)],960,544)[1],'PAIR_GEOMETRY')

    def test_fallback_disabled(self):
        a=PillarRange()
        result=a.measure(np.zeros((544,960,3),np.uint8),[box(360),box(570)],1)
        self.assertEqual(result[:2],(None,'SEAM_MISSING_BOTH'))
        self.assertGreater(result[2], 8)
        with self.assertRaises(ValueError):
            PillarRange({'verified':False})

    def test_only_one_bounded_fallback(self):
        cfg=dict(verified=True,size=[960,544],focal_px=1064,error_bound_m=.3,
                 min_gap_m=8,max_gap_m=15)
        for dt in (.1,.3):
            a=PillarRange(cfg)
            frame=np.zeros((544,960,3),np.uint8)
            pair=[box(360),box(570)]
            with patch('pillar_range.refine_seam',side_effect=[{'x':381},{'x':591},None,None,None,None]):
                self.assertEqual(a.measure(frame,pair,1)[1],'PILLARS')
                self.assertEqual(a.measure(frame,pair,1+dt)[1]=='BOX_CREEP',dt<.2)
                self.assertIsNone(a.measure(frame,pair,1+dt+.05)[0])
