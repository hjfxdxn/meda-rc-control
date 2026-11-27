"""Closed-loop plant, camera and v2 boundary checks without physical hardware."""
import unittest
import json
from pathlib import Path
LEGACY=json.loads(Path(__file__).with_name("legacy_course_layout.json").read_text())
import numpy as np
from competition_control import encode_command
from simulator_server import VirtualUno
from simulator_camera import MapCamera


class SimulatorTests(unittest.TestCase):
    def ready(self):
        u=VirtualUno()
        u.receive(encode_command(0,'reset'),0)
        for i in range(1,34):
            u.receive(encode_command(i,'arm'),i*.1)
            u.tick(i*.1,.1)
        self.assertEqual(u.state,2)
        self.assertTrue(u.sound(3.3))
        u.tick(3.41,.01)
        self.assertEqual(u.state,3)
        return u

    def test_start_moves_camera_and_stop_freezes_pose(self):
        u=self.ready()
        renderer=MapCamera(LEGACY)
        before=renderer.render(u.snapshot(3.41))
        for i in range(34,74):
            u.receive(encode_command(i,'run',12,2),i*.1)
            u.tick(i*.1,.05)
        after=renderer.render(u.snapshot(7.3))
        self.assertGreater(u.x,55)
        self.assertGreater(u.y,70)
        self.assertGreater(u.heading,0)
        self.assertGreater(np.mean(np.abs(after.astype(float)-before)),1)
        position=(u.x,u.y,u.heading)
        u.receive(encode_command(74,'stop'),7.4)
        u.tick(7.5,.05)
        self.assertEqual((u.x,u.y,u.heading),position)

    def test_watchdog_and_invalid_commands(self):
        u=self.ready()
        u.receive(encode_command(40,'run',-12,2),3.5)
        self.assertFalse(u.receive(b'v2,41,run,0,2,00\n',3.7))
        self.assertFalse(u.receive(encode_command(40,'run',-12,2),3.7))
        u.tick(3.86,.05)
        self.assertEqual((u.state,u.drive),(5,0))
        u.receive(encode_command(42,'arm'),3.9)
        self.assertEqual(u.state,5)

    def test_signal_changes_camera(self):
        r=MapCamera(LEGACY)
        pose=dict(x=490,y=340,heading=-2.25,light='traffic_red')
        red=r.render(pose)
        pose['light']='traffic_green'
        green=r.render(pose)
        self.assertGreater(np.count_nonzero(red!=green),100)

    def test_image_based_offset_correction(self):
        from sim_track_vision import analyze_request
        from race_state import RaceState
        r=MapCamera(LEGACY)
        requests=[]
        for y in (65,70,75):
            frame=r.render(dict(x=55,y=y,heading=0))
            requests.append(analyze_request(frame,race=RaceState(legacy_finish=False),sign_detections=[])[2][2])
        self.assertGreater(requests[0],0)
        self.assertEqual(requests[1],0)
        self.assertLess(requests[2],0)

    def test_turn_keeps_short_trunk_and_wide_branch(self):
        from sim_track_vision import analyze_request
        from race_state import RaceState
        from yolo_signs import Detection
        frame=MapCamera(LEGACY).render(dict(x=424.35395,y=71.6119,heading=.25546))
        race=RaceState(legacy_finish=False)
        race.active=race.pending='right'
        request=analyze_request(frame,race=race,sign_detections=[Detection('arrow_right',.97,(283,50,418,189))])[2]
        self.assertEqual(request[1],'right')
        self.assertGreater(request[2],0)


if __name__=='__main__':
    unittest.main()
