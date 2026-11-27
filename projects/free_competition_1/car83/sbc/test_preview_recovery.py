"""Preview must recover while vehicle sessions retain terminal stop latches."""
import unittest
from race_state import RaceState


class PreviewRecoveryTests(unittest.TestCase):
    def test_preview_recovers_and_selects_right(self):
        state=RaceState(preview=True)
        state.choose('unknown',False,False,False,0)
        state.choose('unknown',False,False,False,15)
        for now in [16,17,18]:
            route=state.choose('right',True,True,False,now)
        self.assertEqual(route,'right')
        self.assertIsNone(state.halt)

    def test_vehicle_stays_expired(self):
        state=RaceState()
        state.choose('unknown',False,False,False,0)
        self.assertEqual(state.choose('right',True,True,False,15),'expired')
        self.assertEqual(state.choose('right',True,True,False,16),'expired')

    def test_preview_ignores_legacy_finish_latch(self):
        state=RaceState(preview=True)
        for now in [0,1,2]:
            self.assertEqual(state.choose('unknown',False,True,True,now),'follow')
        self.assertIsNone(state.halt)


if __name__=='__main__':
    unittest.main()
