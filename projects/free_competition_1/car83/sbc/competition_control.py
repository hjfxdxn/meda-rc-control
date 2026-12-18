"""Traffic policy and checked v2 wire protocol, independent of camera hardware."""
from collections import deque

STATES = ('DISARMED', 'CALIBRATING', 'WAIT_SOUND', 'RUNNING', 'STOPPED', 'FAULT')


def packet(payload):
    raw = payload.encode('ascii')
    return raw + f',{sum(raw) & 255:02x}\n'.encode('ascii')


def encode_command(sequence, mode, steer=0, drive=0, *, unified=False):
    if unified and drive<0:
        raise ValueError('Unified competition firmware is forward only')
    if mode not in ('idle', 'arm', 'run', 'stop', 'reset'):
        raise ValueError('Unknown command mode')
    if not 0 <= sequence <= 65535 or not -25 <= steer <= 25 or drive not in (-2, -1, 0, 1, 2):
        raise ValueError('Invalid command range')
    if mode != 'run' and (steer or drive):
        raise ValueError('Only RUN permits nonzero actuator requests')
    return packet(('v3' if unified else 'v2')+f',{sequence},{mode},{steer},{drive}')


class Telemetry:
    def __init__(self, unified=False):
        self.tag="car3" if unified else "car2"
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
                if len(fields) != 9 or fields[0] != self.tag:
                    continue
                values = [int(v) for v in fields[1:]]
                uptime, seq, state, rms, baseline, threshold, d5, d6 = values
                if not (0 <= uptime <= 0xffffffff and 0 <= seq <= 65535 and 0 <= state < 6
                        and all(0 <= v <= 10000 for v in (rms, baseline, threshold))
                        and 1000 <= d5 <= 2000 and (d6 in (1515,1615,1665,1765) if self.tag=="car3" else 1000 <= d6 <= 2100)):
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


class CompetitionControl:
    """Fixed-map policy. Image-space stop distance and open-loop speeds need calibration."""
    def __init__(self, line_y=.65, hold_seconds=2.0, goal_after_stops=3):
        if not .2 <= line_y <= .9 or hold_seconds < 1 or goal_after_stops < 0:
            raise ValueError('Invalid course parameters')
        self.line_y, self.hold_seconds = line_y, hold_seconds
        self.goal_after_stops = goal_after_stops
        self.history = deque(maxlen=3)
        self.pending = {}
        self.served = set()
        self.absent = {}
        self.stable = set()
        self.detections = []
        self.slow = False
        self.stop_count = 0
        self.hold = None
        self.hold_until = 0
        self.red_used = self.yellow_used = False
        self.red_absent = self.yellow_absent = None
        self.halt = None
        self.blocked = None
        self.blocked_until = 0
        self.direction_conflict = False
        self.now = 0

    def observe_signs(self, detections, now):
        self.now, self.detections = now, detections
        labels = {d.label for d in detections}
        self.history.append(labels)
        self.stable = set.intersection(*self.history) if len(self.history) == 3 else set()
        for label in ('stop', 'traffic_red', 'traffic_green', 'slow', 'no_entry'):
            if label in labels:
                self.absent.pop(label, None)
            else:
                self.absent.setdefault(label, now)
                if now - self.absent[label] >= .7:
                    self.served.discard(label)
            if label in self.stable and label not in self.served:
                self.pending[label] = now + 8
        self.pending = {key: expiry for key, expiry in self.pending.items() if expiry >= now}

    def direction(self, arrow, rows, fork, junction, shape):
        """Associate a no-entry sign with branch geometry; ambiguity requires stopping."""
        self.direction_conflict = False
        if not fork:
            if self.now > self.blocked_until:
                self.blocked = None
            return arrow
        if {'arrow_left', 'arrow_right'} <= set().union(*self.history):
            self.direction_conflict = True
        candidates = []
        h, w = shape[:2]
        for detection in self.detections:
            if detection.label != 'no_entry' or 'no_entry' not in self.stable:
                continue
            x1, y1, x2, y2 = detection.box
            x = (x1 + x2) / 2
            branches = [(y, c) for y, c in rows if len(c) == 2]
            if branches:
                _, centers = min(branches, key=lambda row: abs(row[0] - y2))
            elif junction:
                centers = (junction[2], junction[3])
            else:
                continue
            distances = [abs(x - c) for c in centers]
            # Reject nearly equal matches and signs far from either branch.
            if abs(distances[0] - distances[1]) < w * .08 or min(distances) > w * .25:
                continue
            candidates.append('left' if distances[0] < distances[1] else 'right')
        if candidates and len(set(candidates)) == 1:
            self.blocked = candidates[0]
            self.blocked_until = self.now + 8
        elif candidates:
            self.direction_conflict = True
        if self.now > self.blocked_until:
            self.blocked = None
        if 'no_entry' in self.pending and self.blocked is None:
            self.direction_conflict = True
        if self.blocked:
            if arrow == self.blocked:
                self.direction_conflict = True
            elif arrow == 'unknown':
                arrow = 'right' if self.blocked == 'left' else 'left'
        return arrow

    def step(self, observation, request, now):
        """Return steering degrees, drive level (0/1/2), and a human-readable reason."""
        _, route, steer, _ = request
        if self.halt:
            return 0, 0, self.halt
        marks = observation.get('markings', [])
        red = any(m['color'] == 'red' and m.get('hit_y') is not None and m['hit_y'] >= self.line_y for m in marks)
        yellow = any(m['color'] == 'yellow' and m.get('hit_y') is not None and m['hit_y'] >= self.line_y for m in marks)
        # A marker must leave the visible route for 0.7 s before another event.
        for color in ('red', 'yellow'):
            visible = any(m['color'] == color and m.get('hit_y') is not None for m in marks)
            attr = color + '_absent'
            if visible:
                setattr(self, attr, None)
            elif getattr(self, attr) is None:
                setattr(self, attr, now)
            elif now - getattr(self, attr) >= .7 and self.hold is None:
                setattr(self, color + '_used', False)

        if red and not self.red_used:
            self.red_used = True
            stop = 'stop' in self.pending
            signal = bool({'traffic_red', 'traffic_green'} & self.pending.keys())
            if stop and signal:
                self.halt = 'AMBIGUOUS_RED_LINE: reset after inspection'
            elif signal:
                self.hold = 'SIGNAL'
                self.hold_until = now + self.hold_seconds
            elif stop:
                self.hold = 'STOP_SIGN'
                self.hold_until = now + self.hold_seconds
                self.stop_count += 1
                self.served.add('stop')
                self.pending.pop('stop', None)
            elif self.goal_after_stops and self.stop_count >= self.goal_after_stops:
                self.halt = 'FINISHED: fixed-map final red line'
            else:
                self.halt = 'UNKNOWN_RED_LINE: reset after inspection'
        if self.halt:
            return 0, 0, self.halt
        if self.hold:
            green = 'traffic_green' in self.stable and 'traffic_red' not in set().union(*self.history)
            if now < self.hold_until or (self.hold == 'SIGNAL' and not green):
                return steer, 0, self.hold
            if self.hold == 'SIGNAL':
                for label in ('traffic_red', 'traffic_green'):
                    self.pending.pop(label, None)
                    self.served.add(label)
            self.hold = None
        if yellow and not self.yellow_used:
            self.yellow_used = True
            if 'slow' not in self.pending and not self.slow:
                self.halt = 'UNKNOWN_YELLOW_LINE: reset after inspection'
                return 0, 0, self.halt
            self.slow = not self.slow
            self.pending.pop('slow', None)
            self.served.add('slow')
        if observation.get('fork') and (self.direction_conflict or route == self.blocked):
            return 0, 0, 'NO_ENTRY_OR_DIRECTION_CONFLICT'
        if route not in ('follow', 'left', 'right'):
            return 0, 0, 'PATH_' + route.upper()
        return steer, 1 if self.slow else 2, 'SLOW_ZONE' if self.slow else 'FOLLOW_PATH'
