import unittest
from precision_policy import PrecisionPolicy
from precision_protocol import packet,Telemetry,encode_command
from precision_session import SerialSession

class Transport:
    def __init__(self):self.rx=b'';self.tx=[]
    def read_available(self):data=self.rx;self.rx=b'';return data
    def write(self,data):self.tx.append(data)
    def close(self):pass
    def report(self,seq,state,uptime=5000):self.rx=packet(f'pstop1,{uptime},{seq},{state},2,2,10,1822,1515')

class PrecisionTests(unittest.TestCase):
    def test_start_slow_stop_and_latch(self):
        p=PrecisionPolicy()
        self.assertEqual(p.step(0,'WAIT_SOUND',True,15,20)[1],0)
        self.assertEqual(p.step(1,'RUNNING',True,15,20)[1],2)
        self.assertEqual(p.step(2,'RUNNING',True,8,20)[1],1)
        self.assertEqual(p.step(3,'RUNNING',True,9,20)[1],1)
        self.assertEqual(p.step(4,'RUNNING',True,6,20),(0,0,'STOP_DISTANCE_REACHED'))
        self.assertEqual(p.step(5,'RUNNING',True,15,20)[1],0)
    def test_loss_and_deadline(self):
        p=PrecisionPolicy();p.step(0,'RUNNING',True,15,0)
        self.assertEqual(p.step(15,'RUNNING',True,15,0)[2],'TIME_LIMIT')
        p=PrecisionPolicy();self.assertEqual(p.step(0,'RUNNING',False,None,0)[2],'VISION_LOST')
        self.assertEqual(p.step(1,'RUNNING',True,10,0)[1],0)
    def test_protocol_separation(self):
        t=Telemetry();t.feed(packet('car2,5000,1,0,2,2,10,1822,1515'),0)
        self.assertIsNone(t.last)
        with self.assertRaises(ValueError):encode_command(0,'run',0,-1)
        with self.assertRaises(ValueError):encode_command(0,'run',81,1)
    def test_sound_transition_and_stale_frame_latches(self):
        t=Transport();s=SerialSession(t,auto_arm=False)
        s.tick(0);t.report(0,0);s.tick(.1)
        self.assertEqual(s.phase,'DISARMED')
        s.arm();t.report(1,0);s.tick(.2)
        self.assertEqual(s.phase,'ARMING');self.assertIn(b',arm,0,0,',t.tx[-1])
        t.report(2,1);s.publish(0,0,.3);s.tick(.3)
        self.assertEqual(s.phase,'ARMING')
        t.report(3,2);s.publish(0,0,.4);s.tick(.4)
        self.assertEqual(s.phase,'ARMING')
        t.report(4,3);s.publish(10,2,.5);s.tick(.5)
        self.assertEqual(s.phase,'RUNNING')
        t.report(5,3);s.tick(.9)
        self.assertEqual(s.phase,'FAULT');self.assertIn(b',stop,0,0,',t.tx[-1])
        s.publish(0,2,1);t.report(6,3);s.tick(1)
        self.assertEqual(s.phase,'FAULT')
        s.reset(auto_arm=True);self.assertFalse(s.auto_arm)
    def test_link_loss_and_reboot(self):
        for reboot in (False,True):
            t=Transport();s=SerialSession(t,auto_arm=False)
            s.tick(0);t.report(0,0);s.tick(.1);s.arm();t.report(1,0);s.tick(.2)
            s.publish(0,1,.3);t.report(2,3);s.tick(.3)
            if reboot:t.report(3,0,uptime=1)
            s.publish(0,1,1);s.tick(1)
            self.assertEqual(s.phase,'FAULT')

if __name__=='__main__':unittest.main()
