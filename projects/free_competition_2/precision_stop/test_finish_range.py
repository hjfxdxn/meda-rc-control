import unittest
import cv2
import numpy as np
from finish_range import FinishRange, red_edge
from precision_policy import PrecisionPolicy


def profile():
    # Synthetic fixtures only. Never use these as vehicle calibration.
    return dict(verified=True,row_gap_m=[[170,8],[200,6],[350,2],[520,.1]],
                max_speed_m_s=1.,latency_s=.5,coast_m=.3,margin_m=.25,
                agreement_m=.2,line_beyond_pillars_m=0.)


class FinishTests(unittest.TestCase):
    def test_stripe_and_short_mark(self):
        frame=np.full((544,960,3),175,np.uint8)
        cv2.line(frame,(440,420),(530,420),(0,0,240),6)
        self.assertIsNone(red_edge(frame))
        cv2.line(frame,(100,350),(850,290),(142,142,168),4)
        self.assertAlmostEqual(red_edge(frame)[0],320,delta=6)

    def test_no_early_or_blind_switch(self):
        f=FinishRange(profile())
        self.assertEqual(f.update(15,(490,),0,0)[0],15)
        self.assertIsNone(f.update(5.9,None,0,.1)[0])
        self.assertIsNone(f.update(7,(490,),0,.2)[0])
        self.assertFalse(f.locked)

    def test_handover_and_latched_stop(self):
        f=FinishRange(profile())
        policy=PrecisionPolicy(8,f.stop)
        for i in range(3):
            gap,_,_=f.update(7,(185,),0,i*.1)
            self.assertIsNotNone(gap)
        self.assertTrue(f.locked)
        self.assertEqual(f.update(None,(186,),0,.3)[2],'RED_LINE')
        self.assertIsNone(f.update(10,None,0,.4)[0])
        self.assertEqual(policy.step(.4,'RUNNING',False,None,0)[1],0)
        self.assertEqual(policy.step(.5,'RUNNING',True,10,0)[1],0)
        self.assertAlmostEqual(f.stop,1.05)
        self.assertEqual(PrecisionPolicy(8,f.stop).step(1,'RUNNING',True,1.,0)[2],'STOP_DISTANCE_REACHED')

    def test_reject_unverified_and_bad_tables(self):
        for fields in [dict(verified=False),dict(latency_s=.1),dict(margin_m=.01),
                       dict(row_gap_m=[[200,7],[300,4],[350,5],[400,.1]])]:
            with self.assertRaises(ValueError):
                FinishRange({**profile(),**fields})

    def test_calibration_from_raw_images(self):
        import tempfile
        from pathlib import Path
        from calibrate_finish import collect
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            csv=['image,bumper_m']
            for y,d in [(170,8),(200,6),(350,2),(515,.1)]:
                image=np.full((544,960,3),150,np.uint8)
                cv2.line(image,(140,y),(800,y),(0,0,230),4)
                cv2.imwrite(str(root/f'{y}.png'),image)
                csv.append(f'{y}.png,{d}')
            table=root/'measured.csv'
            table.write_text('\n'.join(csv))
            cfg=profile()
            cfg['row_gap_m']=collect(table)
            self.assertAlmostEqual(FinishRange(cfg).stop,1.05)
