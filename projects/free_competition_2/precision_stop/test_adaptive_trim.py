import math
import unittest
from adaptive_trim import AdaptiveTrim

class AdaptiveTrimTests(unittest.TestCase):
    def test_backlash_probe_requires_improvement(self):
        for direction in (-1,1):
            a=AdaptiveTrim(backlash_us=8);history=[]
            # Synthetic linkage: no image response through 8 us of take-up.
            # This is a policy test, not a physical vehicle model or calibration.
            for i in range(60):
                error=direction*(.04 if abs(a.bias)>=10 else .06)
                a.update(i*.1,error,15-i*.01,moving=True,valid=True)
                history.append(a.bias)
            self.assertEqual(a.accepted,10*direction)
            self.assertEqual(a.accepted_probes,1)
            self.assertTrue(all(abs(b-c)<=2 for b,c in zip(history,history[1:])))

    def test_no_improvement_rolls_back(self):
        a=AdaptiveTrim()
        for i in range(80):a.update(i*.1,.06,15-i*.01,moving=True,valid=True)
        self.assertEqual(a.accepted,0)
        self.assertEqual(a.bias,0)
        self.assertIn('rolled back',a.reason)

    def test_stationary_large_error_and_visual_deadband(self):
        for error,progress in ((.06,0),(.2,.01),(.005,.01)):
            a=AdaptiveTrim()
            for i in range(120):a.update(i*.1,error,15-i*progress,moving=True,valid=True)
            self.assertEqual(a.bias,0)

    def test_interruption_reversal_and_bad_feedback(self):
        for mode in ('lost','reverse','telemetry','stopped','near','nan'):
            a=AdaptiveTrim()
            for i in range(25):a.update(i*.1,.06,15-i*.01,moving=True,valid=True)
            self.assertGreater(a.bias,0)
            a.update(2.5,-.06 if mode=='reverse' else .06,
                     float('nan') if mode=='nan' else 7 if mode=='near' else 14.75,
                     moving=mode!='stopped',valid=mode!='lost',feedback_ok=mode!='telemetry')
            self.assertEqual(a.bias,0)
            self.assertEqual(a.phase,'FROZEN')

    def test_bound_and_reset_no_unverified_persistence(self):
        a=AdaptiveTrim(initial_us=30)
        for i in range(20):a.update(i*.1,.06,15-i*.01,moving=True,valid=True)
        self.assertEqual(a.phase,'LIMIT')
        self.assertLessEqual(a.command(80),80)
        self.assertGreaterEqual(a.command(-80),-80)
        a=AdaptiveTrim()
        for i in range(25):a.update(i*.1,.06,15-i*.01,moving=True,valid=True)
        a.reset_window();self.assertEqual(a.bias,0)
        self.assertFalse(a.snapshot()['physical_centre_confirmed'])
        with self.assertRaises(ValueError):AdaptiveTrim(backlash_us=21)

if __name__=='__main__':unittest.main()
