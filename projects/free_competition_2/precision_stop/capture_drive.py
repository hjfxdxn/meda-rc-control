"""Dedicated capture firmware link. Explicit start; lease and telemetry watchdogs."""
import threading
import time

def packet(sequence,mode,offset=0,steering_us=1822):
    if mode not in ('run','stop') or (mode=='run' and not 100<=offset<=150) or (mode=='stop' and offset):
        raise ValueError('Invalid capture command')
    if not 1150<=steering_us<=1950: raise ValueError('Steering outside measured limits')
    raw=f'cap2,{sequence%65536},{mode},{offset},{steering_us}'.encode('ascii')
    return raw+f',{sum(raw)&255:02x}\n'.encode('ascii')

def telemetry(line):
    try:
        raw,check=line.strip().rsplit(b',',1)
        if len(check)!=2 or int(check,16)!=sum(raw)&255: return None
        tag,uptime,seq,state,d5,d6=raw.decode().split(',')
        if tag!='ccap2' or state not in ('READY','SETTLING','RUNNING','LOCKED','FAULT'):return None
        data=dict(uptime=int(uptime),seq=int(seq),state=state,d5=int(d5),d6=int(d6))
        if not 1150<=data['d5']<=1950 or not 1515<=data['d6']<=1665:return None
        if state!='RUNNING' and data['d6']!=1515:return None
        return data
    except (ValueError,UnicodeError):return None

class Drive:
    def __init__(self,port,offset=100,center_us=1822):
        import serial
        if not 100<=offset<=150:raise ValueError('Slow offset must be 100..150 us')
        self.serial=serial.Serial(port,115200,timeout=0,write_timeout=.1,exclusive=True)
        if not 1700<=center_us<=1900: raise ValueError('Centre outside trim range')
        self.center_us=center_us;self.steering_us=center_us
        self.offset=offset;self.lock=threading.Lock();self.closed=threading.Event()
        self.active=False;self.latest=None;self.received=0.;self.lease=0.
        self.error='Waiting for ccap2 firmware';self.seq=0;self.buffer=b'';self.previous_uptime=None
        self.worker=threading.Thread(target=self._loop,daemon=True);self.worker.start()

    def start(self):
        with self.lock:
            if self.closed.is_set() or not self.worker.is_alive() or not self.latest or time.monotonic()-self.received>.5 or self.latest['state']!='READY':
                raise RuntimeError('UNO not READY with fresh capture telemetry')
            if self.latest['d5']!=self.center_us: raise RuntimeError('Waiting for steering centre acknowledgement')
            self.active=True;self.lease=time.monotonic();self.error=''

    def trim(self, value):
        with self.lock:
            if self.active: raise RuntimeError('Pause before trimming')
            if not 1700<=value<=1900: raise ValueError('Trim range is 1700..1900 us')
            self.center_us=value;self.steering_us=value

    def guide(self, offset):
        with self.lock:
            self.steering_us=max(1150,min(1950,self.center_us+max(-80,min(80,int(offset)))))

    def refresh(self):
        with self.lock:self.lease=time.monotonic()

    def stop(self):
        with self.lock:self.active=False

    def status(self):
        with self.lock:
            return dict(active=self.active,error=self.error,uno=self.latest,
                        fresh=time.monotonic()-self.received<=.5)

    def _loop(self):
        try:
            while not self.closed.is_set():
                now=time.monotonic()
                self.buffer+=self.serial.read(4096)
                while b'\n' in self.buffer:
                    line,self.buffer=self.buffer.split(b'\n',1); t=telemetry(line)
                    if t:
                        with self.lock:
                            reboot=self.previous_uptime is not None and t['uptime']<self.previous_uptime
                            self.previous_uptime=t['uptime'];self.latest=t;self.received=now
                            if reboot or t['state'] in ('FAULT','LOCKED','SETTLING'):
                                self.active=False;self.error='UNO stopped or rebooted; explicit Start required'
                            elif not self.active:self.error=''
                self.buffer=self.buffer[-4096:]
                with self.lock:
                    if self.active and (now-self.lease>.25 or now-self.received>.5):
                        self.active=False;self.error='Stopped: frame/telemetry timeout'
                    self.seq=(self.seq+1)%65536
                    payload=packet(self.seq,'run' if self.active else 'stop',self.offset if self.active else 0,self.steering_us if self.active else self.center_us)
                self.serial.write(payload)
                self.closed.wait(.05)
        except Exception as exc:
            with self.lock:self.active=False;self.error=str(exc)
        finally:
            try:self.serial.write(packet((self.seq+1)%65536,'stop',0,self.center_us))
            except Exception:pass

    def close(self):
        self.stop();self.closed.set();self.worker.join(timeout=1);self.serial.close()
