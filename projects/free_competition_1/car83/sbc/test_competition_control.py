"""Behavioral regression checks for the competition policy and serial boundary."""
import unittest
from competition_control import CompetitionControl, Telemetry, packet, encode_command
from yolo_signs import Detection


def sign(label, box=(200, 100, 240, 140)):
    return Detection(label, .95, box)


def seen(control, labels, now=0):
    for offset in (0, .05, .1):
        control.observe_signs([sign(label) for label in labels], now + offset)


def observation(color=None, y=.7, fork=False):
    return {'fork': fork, 'markings': [{'color': color, 'hit_y': y}] if color else []}


FOLLOW = ('unknown', 'follow', -5, 0)


class CompetitionTests(unittest.TestCase):
    def test_signed_drive_and_extended_telemetry(self):
        for drive in (-2, -1, 0, 1, 2):
            self.assertEqual(encode_command(1, 'run', 0, drive), packet(f'v2,1,run,0,{drive}'))
        for drive in (-3, 3):
            with self.assertRaises(ValueError):
                encode_command(1, 'run', 0, drive)
        with self.assertRaises(ValueError):
            encode_command(1, 'arm', 0, -1)
        t = Telemetry()
        t.feed(packet('car2,100,1,3,2,2,10,1822,2015'), 1)
        self.assertTrue(t.fresh(1))
        self.assertEqual(t.last['d6'], 2015)
        t.feed(packet('car2,200,2,3,2,2,10,1822,2101'), 2)
        self.assertEqual(t.last['d6'], 2015)

    def test_stop_then_resume_once(self):
        c = CompetitionControl()
        seen(c, ['stop'])
        self.assertEqual(c.step(observation('red'), FOLLOW, .2)[1], 0)
        self.assertEqual(c.stop_count, 1)
        self.assertEqual(c.step(observation('red'), FOLLOW, 1.5)[1], 0)
        self.assertEqual(c.step(observation('red'), FOLLOW, 2.3)[1], 2)
        self.assertEqual(c.stop_count, 1)

    def test_green_requires_full_stop_and_stability(self):
        c = CompetitionControl()
        seen(c, ['traffic_red'])
        self.assertEqual(c.step(observation('red'), FOLLOW, .2)[1], 0)
        seen(c, ['traffic_green'], .3)
        self.assertEqual(c.step(observation('red'), FOLLOW, .5)[1], 0)
        self.assertEqual(c.step(observation('red'), FOLLOW, 2.3)[1], 2)

    def test_conflicting_light_cannot_release(self):
        c = CompetitionControl()
        seen(c, ['traffic_red'])
        c.step(observation('red'), FOLLOW, .2)
        seen(c, ['traffic_green', 'traffic_red'], 3)
        self.assertEqual(c.step(observation('red'), FOLLOW, 4)[1], 0)

    def test_yellow_enters_once_exits_on_next_boundary(self):
        c = CompetitionControl()
        seen(c, ['slow'])
        self.assertEqual(c.step(observation('yellow'), FOLLOW, .2)[1], 1)
        self.assertEqual(c.step(observation('yellow'), FOLLOW, .5)[1], 1)
        c.step(observation(), FOLLOW, 1)
        c.step(observation(), FOLLOW, 1.8)
        self.assertEqual(c.step(observation('yellow'), FOLLOW, 2)[1], 2)

    def test_unknown_red_latches_and_goal_is_explicit(self):
        c = CompetitionControl()
        self.assertEqual(c.step(observation('red'), FOLLOW, 0)[1], 0)
        self.assertIn('UNKNOWN', c.halt)
        self.assertEqual(c.step(observation(), FOLLOW, 10)[1], 0)
        c = CompetitionControl()
        c.stop_count = 3
        c.step(observation('red'), FOLLOW, 0)
        self.assertIn('FINISHED', c.halt)

    def test_mark_not_on_path_does_not_stop(self):
        c = CompetitionControl()
        self.assertEqual(c.step(observation('red', None), FOLLOW, 0)[1], 2)
        self.assertEqual(c.step(observation('red', .3), FOLLOW, 0)[1], 2)

    def test_missing_path_stops(self):
        c = CompetitionControl()
        for route in ('lost', 'undecided', 'expired'):
            self.assertEqual(c.step(observation(), ('unknown', route, 0, 0), 0)[:2], (0, 0))

    def test_no_entry_branch_selection_and_conflict(self):
        c = CompetitionControl()
        seen(c, ['no_entry'])
        c.detections = [sign('no_entry', (430, 100, 470, 140))]
        rows = [(140, [190, 450]), (150, [190, 450])]
        self.assertEqual(c.direction('unknown', rows, True, None, (480, 640)), 'left')
        c.direction('right', rows, True, None, (480, 640))
        self.assertEqual(c.step(observation(fork=True), ('right', 'right', 10, 0), .2)[1], 0)

    def test_ambiguous_no_entry_does_not_guess(self):
        c = CompetitionControl()
        seen(c, ['no_entry'])
        c.detections = [sign('no_entry', (300, 100, 340, 140))]
        self.assertEqual(c.direction('unknown', [(140, [190, 450])], True, None, (480, 640)), 'unknown')
        self.assertTrue(c.direction_conflict)

    def test_v2_command_interlock(self):
        self.assertTrue(encode_command(1, 'arm').startswith(b'v2,1,arm,0,0,'))
        with self.assertRaises(ValueError):
            encode_command(1, 'arm', 0, 2)
        with self.assertRaises(ValueError):
            encode_command(1, 'run', 40, 2)

    def test_telemetry_fragment_checksum_expiry_reboot(self):
        t = Telemetry()
        frame = packet('car2,5000,2,2,11,5,13,1822,1545')
        t.feed(frame[:10], 0)
        self.assertFalse(t.fresh(0))
        t.feed(frame[10:], .1)
        self.assertEqual(t.last['state'], 2)
        self.assertTrue(t.fresh(.5))
        self.assertFalse(t.fresh(.7))
        t.feed(frame.replace(b'5000', b'6000'), .8)
        self.assertFalse(t.fresh(.8))
        t.feed(packet('car2,100,0,0,0,0,10,1822,1545'), 1)
        self.assertTrue(t.rebooted)


if __name__ == '__main__':
    unittest.main()
