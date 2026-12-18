"""Traffic policy and checked v2 wire protocol, independent of camera hardware."""
from collections import deque

STATES = ('DISARMED', 'CALIBRATING', 'WAIT_SOUND', 'RUNNING', 'STOPPED', 'FAULT')


def packet(payload):
    raw = payload.encode('ascii')
    return raw + f',{sum(raw) & 255:02x}\n'.encode('ascii')


def encode_command(sequence, mode, steer=0, drive=0):
    if mode not in ('idle', 'arm', 'run', 'stop', 'reset'):
        raise ValueError('Unknown command mode')
    if not 0 <= sequence <= 65535 or not -80 <= steer <= 80 or drive not in (0, 1, 2):
        raise ValueError('Invalid command range')
    if mode != 'run' and (steer or drive):
        raise ValueError('Only RUN permits nonzero actuator requests')
    return packet(f'ps1,{sequence},{mode},{steer},{drive}')


class Telemetry:
    def __init__(self):
        self.buffer = b''
        self.last = None
        self.received = float('-inf')
        self.rebooted = False

    def feed(self, data, now):
        self.buffer += data
        while b'\n' in self.buffer:
            line, self.buffer = self.buffer.split(b'\n', 1)
            try:
                raw, checksum = line.rsplit(b',', 1)
                if len(checksum) != 2 or sum(raw) & 255 != int(checksum, 16):
                    continue
                fields = raw.decode('ascii').split(',')
                if len(fields) != 9 or fields[0] != 'pstop1':
                    continue
                values = [int(v) for v in fields[1:]]
                uptime, seq, state, rms, baseline, threshold, d5, d6 = values
                if not (0 <= uptime <= 0xffffffff and 0 <= seq <= 65535 and 0 <= state < 6
                        and all(0 <= v <= 10000 for v in (rms, baseline, threshold))
                        and 1150 <= d5 <= 1950 and (1515 <= d6 <= 1665 or d6 == 1765)):
                    continue
                if self.last and uptime < self.last['uptime']:
                    self.rebooted = True
                self.last = dict(zip(('uptime', 'seq', 'state', 'rms', 'baseline', 'threshold', 'd5', 'd6'), values))
                self.received = now
            except (ValueError, UnicodeError):
                continue
        if len(self.buffer) > 256:
            self.buffer = b''

    def fresh(self, now):
        return self.last is not None and now - self.received <= .5
