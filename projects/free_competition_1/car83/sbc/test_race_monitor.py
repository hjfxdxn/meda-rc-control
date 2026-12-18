import http.client
import json
import time
import unittest
from unittest.mock import Mock
import cv2
import numpy as np
from race_monitor import Monitor

class MonitorTest(unittest.TestCase):
    def test_loopback_stream_and_stop(self):
        m=Monitor('Test',0)
        self.addCleanup(m.close)
        m.session=Mock()
        def req(path,token=m.token):
            c=http.client.HTTPConnection(m.host,timeout=3)
            c.request('POST',path,headers={'Origin':'http://'+m.host,'X-Car83':token})
            r=c.getresponse()
            return r.status,r.read()
        self.assertEqual(m.server.server_address[0],'127.0.0.1')
        self.assertEqual(req('/stop','wrong')[0],403)
        self.assertFalse(m.stop_event.is_set())
        self.assertEqual(req('/state')[0],200)
        self.assertTrue(m.wait())
        im=np.zeros((80,120,3),np.uint8)
        m.update(im,'TEST',dict(uno={'d5':1822,'d6':1515}),0)
        for _ in range(50):
            if m.seq:break
            time.sleep(.02)
        self.assertEqual(cv2.imdecode(np.frombuffer(req('/frame')[1],np.uint8),1).shape,im.shape)
        self.assertEqual(req('/stop')[0],200)
        m.session.stop.assert_called_once()
        self.assertTrue(m.stop_event.is_set())
        self.assertFalse(m.confirmed)
        m.update(im,'STOP',dict(fresh=True,uno_state='STOPPED',uno={'d6':1515}),0)
        self.assertTrue(m.confirmed)
        self.assertEqual(json.loads(req('/state')[1])['metrics']['D6 µs'],1515)

    def test_reset_arm_then_stop_preempts_and_watchdog_repeats(self):
        m=Monitor('Test',0)
        self.addCleanup(m.close)
        m.session=Mock()
        def report(phase,ready=True,d6=1515):
            m.beat=time.monotonic()
            state=dict(phase=phase,uno_state=phase,fresh=True,uno=dict(d6=d6))
            m.session.snapshot.return_value=state
            m.update(np.zeros((24,32,3),np.uint8),phase,state,0,ready)
        def post(action):
            conn=http.client.HTTPConnection(m.host,timeout=3)
            conn.request('POST','/'+action,headers={'Origin':'http://'+m.host,
                'X-Car83':m.token,'X-Epoch':str(m.epoch)})
            response=conn.getresponse()
            response.read()
            return response.status
        report('RUNNING')
        self.assertEqual(post('reset'),409)
        m.stop()
        report('STOPPED',d6=1765)
        self.assertEqual(post('reset'),409)
        report('STOPPED')
        self.assertEqual(post('reset'),200)
        self.assertEqual(post('reset'),409)
        self.assertEqual(m.consume(),'reset')
        m.session.reset.assert_called_once_with(auto_arm=False)
        m.session.arm.assert_not_called()
        report('DISARMED',False)
        self.assertEqual(post('arm'),409)
        report('DISARMED')
        self.assertEqual(post('arm'),200)
        m.stop()
        self.assertIsNone(m.consume())
        m.session.arm.assert_not_called()
        report('STOPPED')
        self.assertEqual(post('reset'),200)
        m.consume()
        report('DISARMED')
        self.assertEqual(post('arm'),200)
        self.assertEqual(m.consume(),'arm')
        self.assertEqual(post('arm'),409)
        m.session.arm.assert_called_once()
        m.beat=time.monotonic()-3
        self.assertTrue(m.stop_event.wait(1))

    def test_disconnect(self):
        m=Monitor('Test',0)
        self.addCleanup(m.close)
        m.session=Mock()
        m.beat=time.monotonic()-3
        self.assertTrue(m.stop_event.wait(1))
        time.sleep(.05)
        m.session.stop.assert_called_once()
