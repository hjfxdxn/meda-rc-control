import unittest
from precision_policy import PrecisionPolicy

class RecoveryTest(unittest.TestCase):
    def test_neutral_and_recovery(self):
        p=PrecisionPolicy()
        p.step(0,'RUNNING',True,13,0)
        self.assertEqual(p.step(.1,'RUNNING',False,None,0,True),(0,0,'RECHECK_RANGE'))
        self.assertEqual(p.step(.3,'RUNNING',True,12.7,0)[1],1)
        self.assertEqual(p.step(.4,'RUNNING',False,None,0,True)[2],'VISION_LOST')

    def test_near_timeout_and_invalid(self):
        for gap,t,allowed in [(7,.1,True),(13,.5,True),(13,.1,False)]:
            p=PrecisionPolicy()
            p.step(0,'RUNNING',True,gap,0)
            self.assertEqual(p.step(t,'RUNNING',False,None,0,allowed)[2],'VISION_LOST')
            self.assertEqual(p.step(t+.1,'RUNNING',True,13,0)[1],0)
