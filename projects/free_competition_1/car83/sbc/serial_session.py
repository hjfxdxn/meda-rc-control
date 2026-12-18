"""Independent serial service: fresh telemetry and neutral output during vision stalls."""
import json
from pathlib import Path
import threading
from time import monotonic, time

from competition_control import Telemetry, STATES, encode_command


class SerialSession:
    def __init__(self, transport, auto_arm=True, status_path=None, transport_factory=None, unified=False):
        self.unified=unified
        self.transport=transport
        self.transport_factory=transport_factory
        self.transport_failed=False
        self.reconnect_requested=False
        self.status_error=None
        self.handshake_started=None
        self.raw_buffer=b''
        self.auto_arm=auto_arm
        self.status_path=Path(status_path) if status_path else None
        self.telemetry=Telemetry(unified=self.unified)
        self.lock=threading.RLock()
        self.closed=threading.Event()
        self.phase='RESETTING'
        self.error=None
        self.sequence=0
        self.reset_sequence=None
        self.next_send=0.
        self.arm_sent=0.
        self.motion=(0,0)
        self.motion_time=float('-inf')
        self.last_status_write=0.
        self.thread=None

    def start(self):
        self.thread=threading.Thread(target=self._worker,name='car83-serial',daemon=True)
        self.thread.start()
        return self

    def publish(self, steer, drive, now=None):
        if not -25<=steer<=25 or drive not in (-2,-1,0,1,2):
            raise ValueError('Invalid actuator request')
        with self.lock:
            self.motion=(steer,drive)
            self.motion_time=monotonic() if now is None else now

    def reset(self, auto_arm=True):
        with self.lock:
            if self.closed.is_set():
                return
            if self.transport_failed:
                if self.transport_factory:
                    self.reconnect_requested=True
                # Preserve the original I/O error until a new connection succeeds.
                return
            if self.thread and not self.thread.is_alive():
                self.phase='FAULT'
                self.error=self.error or 'Serial worker ended; check USB and restart the program'
                return
            recovering=self.phase=='FAULT'
            self.phase='RESETTING'
            self.error=None
            self.auto_arm=False if recovering else auto_arm
            self.handshake_started=None
            self.telemetry=Telemetry(unified=self.unified)
            self.raw_buffer=b''
            self.reset_sequence=None
            self.motion=(0,0)
            self.motion_time=float('-inf')
            self.next_send=0

    def arm(self):
        with self.lock:
            if self.phase=='DISARMED':
                self.auto_arm=True

    def stop(self):
        with self.lock:
            self.phase='STOPPED'
            self.motion=(0,0)
            self.auto_arm=False
            self.next_send=0

    def snapshot(self, now=None):
        now=monotonic() if now is None else now
        with self.lock:
            t=dict(self.telemetry.last) if self.telemetry.last else None
            return dict(updated_at_unix=time(),phase=self.phase,error=self.error,status_error=self.status_error,uno=t,
                        uno_state=STATES[t['state']] if t else None,
                        fresh=self.telemetry.fresh(now),
                        rx_age=now-self.telemetry.received if t else None,
                        vision_age=now-self.motion_time if self.motion_time!=float('-inf') else None)

    def tick(self, now):
        """Single deterministic service iteration, also used by hardware-free tests."""
        with self.lock:
            data=self.transport.read_available()
            self.raw_buffer+=data
            while b'\n' in self.raw_buffer:
                line,self.raw_buffer=self.raw_buffer.split(b'\n',1)
                if line.startswith(b'NEUTRAL_ONLY '):
                    self.phase='FAULT'
                    self.auto_arm=False
                    self.error='FIRMWARE_MISMATCH: neutral-only diagnostic firmware; install competition firmware'
            self.raw_buffer=self.raw_buffer[-256:]
            self.telemetry.feed(data,now)
            t=self.telemetry.last
            fresh=self.telemetry.fresh(now)
            if self.phase=='RESETTING' and fresh and self.reset_sequence is not None:
                if t['state']==0 and t['seq']==self.reset_sequence:
                    self.phase='DISARMED'
                    self.telemetry.rebooted=False
            if self.phase=='RESETTING':
                if self.handshake_started is None:
                    self.handshake_started=now
                elif now-self.handshake_started>=5:
                    self.phase='FAULT'
                    self.auto_arm=False
                    self.error='HANDSHAKE_TIMEOUT: no matching RESET acknowledgement within 5 seconds'
            if self.phase in ('ARMING','RUNNING'):
                if not fresh or self.telemetry.rebooted or t['state'] in (4,5):
                    self.phase='FAULT'
                    self.error='UNO telemetry lost, rebooted, or stopped; reset required'
                elif t['state']==0 and now-self.arm_sent>.5:
                    self.phase='FAULT'
                    self.error='UNO did not acknowledge ARM; reset required'
                elif t['state']==3:
                    self.phase='RUNNING'
            if self.phase=='DISARMED' and self.auto_arm and fresh and t['state']==0:
                self.phase='ARMING'
                self.arm_sent=now
            if self.phase=='RUNNING' and self.motion_time!=float('-inf') and now-self.motion_time>.25:
                self.phase='FAULT'
                self.auto_arm=False
                self.error='VISION_TIMEOUT: reset and arm required'
                self.next_send=0
            if now<self.next_send:
                return
            steer=drive=0
            if self.phase=='RESETTING':
                mode='reset'
                if self.reset_sequence is None:
                    self.reset_sequence=self.sequence
                seq=self.reset_sequence
            else:
                seq=self.sequence
                mode={'DISARMED':'idle','ARMING':'arm','RUNNING':'run',
                      'STOPPED':'stop','FAULT':'stop'}[self.phase]
                # Continue sending neutral frames while inference is stalled.
                # An old nonzero command is never replayed as a heartbeat.
                if self.phase=='RUNNING' and now-self.motion_time<=.25:
                    steer,drive=self.motion
            self.transport.write(encode_command(seq,mode,steer,drive,unified=self.unified))
            self.sequence=(seq+1)%65536
            self.next_send=now+.1

    def _save_status(self, now):
        if not self.status_path or now-self.last_status_write<.5:
            return
        self.last_status_write=now
        try:
            self.status_path.parent.mkdir(parents=True,exist_ok=True)
            temporary=self.status_path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.snapshot(now),indent=2),encoding='utf-8')
            temporary.replace(self.status_path)
            self.status_error=None
        except OSError as exc:
            self.status_error=str(exc)

    def _service(self, now):
        # Only the worker owns transport close/open; the UI merely requests it.
        with self.lock:
            if self.reconnect_requested:
                self.reconnect_requested=False
                try:
                    try:
                        self.transport.close()
                    except OSError:
                        pass
                    self.transport=self.transport_factory()
                    self.transport_failed=False
                    self.reset(auto_arm=False)
                except Exception as exc:
                    self.phase='FAULT'
                    self.error=f'Reconnect failed: {exc}'
            if not self.transport_failed:
                try:
                    self.tick(now)
                except Exception as exc:
                    self.phase='FAULT'
                    self.error=str(exc)
                    self.auto_arm=False
                    self.motion=(0,0)
                    self.motion_time=float('-inf')
                    self.transport_failed=True
                    try:
                        self.transport.write(encode_command(self.sequence,'stop',unified=self.unified))
                    except Exception:
                        pass
        self._save_status(now)

    def _worker(self):
        try:
            while not self.closed.wait(.01):
                now=monotonic()
                self._service(now)
        except Exception as exc:
            with self.lock:
                self.phase='FAULT'
                self.error=str(exc)
        finally:
            try:
                self.transport.write(encode_command(self.sequence,'stop',unified=self.unified))
            except OSError:
                pass
            if self.status_path:
                try:
                    self.status_path.write_text(json.dumps(self.snapshot(),indent=2),encoding='utf-8')
                except OSError:
                    pass

    def close(self):
        self.stop()
        self.closed.set()
        if self.thread:
            self.thread.join(timeout=1)
        else:
            self.transport.write(encode_command(self.sequence,'stop',unified=self.unified))
        self.transport.close()
