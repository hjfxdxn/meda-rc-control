"""Serial service remains alive while camera processing is paused."""
import unittest
from pathlib import Path
from unittest.mock import patch
from competition_control import packet
from serial_session import SerialSession


class Transport:
    def __init__(self):
        self.seq=0
        self.state=0
        self.uptime=0
        self.frames=[]
        self.drop=False
    def read_available(self):
        if self.drop:
            return b''
        self.uptime+=100
        return packet(f'car2,{self.uptime},{self.seq},{self.state},2,1,10,1822,1545')
    def write(self,frame):
        p=frame.decode().strip().split(',')
        self.frames.append(p)
        self.seq=int(p[1])
        if p[2]=='reset':self.state=0
        if p[2]=='arm':self.state=3
        if p[2]=='stop':self.state=4
    def close(self):pass


class SerialTests(unittest.TestCase):
    def test_split_diagnostic_report_is_identified_and_never_arms(self):
        wire=Transport()
        chunks=iter([b'NEUTRAL_',b'ONLY uptime_ms=1000 D6_us=1515\n',b''])
        wire.read_available=lambda: next(chunks,b'')
        s=SerialSession(wire)
        for now in (0,.11,.22):s.tick(now)
        self.assertEqual(s.phase,'FAULT')
        self.assertIn('FIRMWARE_MISMATCH',s.error)
        self.assertFalse(any(f[2]=='arm' for f in wire.frames))

    def test_missing_handshake_times_out_and_latches(self):
        wire=Transport();wire.drop=True;s=SerialSession(wire)
        for now in (0,4.9,5,6):s.tick(now)
        self.assertEqual(s.phase,'FAULT')
        self.assertIn('HANDSHAKE_TIMEOUT',s.error)
        self.assertEqual(wire.frames[-1][2],'stop')

    def test_status_write_failure_does_not_stop_communication(self):
        wire=Transport();s=SerialSession(wire,status_path='unused/status.json')
        with patch.object(Path,'mkdir',side_effect=PermissionError('read only')):
            for now in (1,1.11,1.22):s._service(now)
        self.assertEqual(s.phase,'RUNNING')
        self.assertFalse(s.transport_failed)
        self.assertIn('read only',s.status_error)

    def test_io_failure_preserves_cause_and_explicit_reconnect_is_disarmed(self):
        wire=Transport();new=Transport()
        def fail():raise OSError('USB disconnected')
        wire.read_available=fail
        s=SerialSession(wire,transport_factory=lambda:new)
        s._service(0)
        self.assertEqual(s.error,'USB disconnected')
        s.reset()
        self.assertEqual(s.error,'USB disconnected')
        s._service(.1);s._service(.21);s._service(.32)
        self.assertEqual(s.phase,'DISARMED')
        self.assertFalse(s.auto_arm)
        self.assertTrue(all(f[2] in ('reset','idle') for f in new.frames))
        s.arm();s._service(.43)
        self.assertEqual(new.frames[-1][2],'arm')

    def test_reconnect_failure_can_be_retried_without_driving(self):
        wire=Transport()
        def fail():raise OSError('missing device')
        wire.read_available=fail
        s=SerialSession(wire,transport_factory=fail)
        s._service(0);s.reset();s._service(.1)
        self.assertTrue(s.transport_failed)
        self.assertIn('Reconnect failed',s.error)
        new=Transport();s.transport_factory=lambda:new
        s.reset();s._service(.2);s._service(.31)
        self.assertEqual(s.phase,'DISARMED')
        self.assertFalse(any(f[2]=='arm' for f in new.frames))

    def test_stalled_vision_sends_neutral_not_old_throttle(self):
        wire=Transport();s=SerialSession(wire)
        for now in (0,.11,.22):s.tick(now)
        self.assertEqual(s.phase,'RUNNING')
        s.publish(12,2,now=.23);s.tick(.34)
        self.assertEqual(wire.frames[-1][2:5],['run','12','2'])
        s.tick(.61)
        self.assertEqual(wire.frames[-1][2:5],['stop','0','0'])
        self.assertTrue(s.snapshot(.61)['fresh'])
        wire.drop=True;s.tick(1.2)
        self.assertEqual(s.phase,'FAULT')
        self.assertEqual(wire.frames[-1][2],'stop')
        s.arm();s.tick(1.4)
        self.assertEqual(s.phase,'FAULT')

    def test_manual_arm_and_reset_are_neutral(self):
        wire=Transport();s=SerialSession(wire,auto_arm=False)
        s.tick(0);s.tick(.11)
        self.assertEqual(s.phase,'DISARMED')
        s.arm();s.tick(.22);s.tick(.33)
        self.assertEqual(s.phase,'RUNNING')
        self.assertEqual(wire.frames[-1][4],'0')
        s.stop();s.tick(.44)
        self.assertEqual(wire.frames[-1][2],'stop')
        s.reset(auto_arm=False);s.tick(.55);s.tick(.66)
        self.assertEqual(s.phase,'DISARMED')


if __name__=='__main__':unittest.main()
