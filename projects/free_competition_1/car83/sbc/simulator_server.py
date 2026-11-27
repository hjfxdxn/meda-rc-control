"""Virtual UNO + bicycle-motion visualization. Never accesses physical hardware."""
import argparse
import json
import math
from pathlib import Path
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from competition_control import STATES, packet
COURSE=json.loads(Path(__file__).with_name("course_layout.json").read_text(encoding="utf-8"))


class VirtualUno:
    def __init__(self):
        self.state = 0
        self.sequence = None
        self.last_command = float('-inf')
        self.arm_time = 0
        self.sound_until = 0
        self.sound_start = None
        self.steer = self.drive = 0
        self.mode = 'idle'
        self.raw = ''
        self.accepted = self.rejected = 0
        self.x, self.y, self.heading = (COURSE['start'][k] for k in ('x','y','heading'))
        self.trail = []
        self.distance = 0.
        self.cruise = .30
        self.slow = .15
        self.wheelbase = .26
        self.pixels_per_metre = 50.
        self.connected = False
        self.light = 'traffic_red'
        self.pitch = .32
        self.camera_height = .30

    def receive(self, data, now):
        try:
            raw, checksum = data.strip().rsplit(b',', 1)
            if len(checksum) != 2 or (sum(raw) & 255) != int(checksum, 16):
                raise ValueError('checksum')
            version, seq, mode, steer, drive = raw.decode('ascii').split(',')
            seq, steer, drive = int(seq), int(steer), int(drive)
            if version != 'v2' or mode not in ('idle', 'arm', 'run', 'stop', 'reset'):
                raise ValueError('mode')
            if not 0 <= seq <= 65535 or not -25 <= steer <= 25 or drive not in (0, 1, 2):
                raise ValueError('range')
            if mode != 'run' and (steer or drive):
                raise ValueError('interlock')
            if mode != 'reset' and self.sequence is not None and not 0 < (seq-self.sequence) % 65536 < 32768:
                raise ValueError('sequence')
        except (ValueError, UnicodeError):
            self.rejected += 1
            return False
        self.accepted += 1
        self.sequence, self.last_command = seq, now
        self.mode, self.raw = mode, data.decode('ascii').strip()
        if mode == 'reset':
            self.stop(0)
            self.sound_start = None
            self.sound_until = 0
        elif mode == 'stop':
            self.stop(4)
        elif mode == 'idle' and self.state not in (4, 5):
            self.stop(0)
        elif mode == 'arm':
            if self.state == 0:
                self.state, self.arm_time = 1, now
            self.steer = self.drive = 0
        elif mode == 'run' and self.state == 3:
            self.steer, self.drive = steer, drive
        return True

    def stop(self, state=4):
        self.state, self.steer, self.drive = state, 0, 0

    def sound(self, now):
        if self.state != 2:
            return False
        self.sound_start, self.sound_until = now, now + .2
        return True

    def tick(self, now, dt):
        if self.state in (1, 2, 3) and now - self.last_command > .35:
            self.stop(5)
        if self.state == 1 and now - self.arm_time >= 3.15:
            self.state = 2
        if self.state == 2 and self.sound_start is not None and now - self.sound_start >= .1:
            self.state = 3
            self.sound_start = None
        speed = (self.cruise if self.drive == 2 else self.slow if self.drive == 1 else 0) if self.state == 3 else 0
        dt = max(0, min(dt, .05))
        # Screen coordinates: positive heading/steering turns clockwise (right).
        turn = speed / self.wheelbase * math.tan(math.radians(self.steer))
        middle = self.heading + turn * dt / 2
        self.x += speed * math.cos(middle) * dt * self.pixels_per_metre
        self.y += speed * math.sin(middle) * dt * self.pixels_per_metre
        self.heading = (self.heading + turn * dt + math.pi) % (2 * math.pi) - math.pi
        self.distance += speed * dt
        if speed and (not self.trail or math.hypot(self.x-self.trail[-1][0], self.y-self.trail[-1][1]) > .5):
            self.trail.append([self.x, self.y])
            self.trail = self.trail[-4000:]

    def snapshot(self, now):
        active = self.state == 3
        steer = self.steer if active else 0
        endpoint = 1150 if steer < 0 else 1950
        d5 = 1822 + int((endpoint - 1822) * min(abs(steer), 12) / 12)
        d6 = (1580 if self.drive == 2 else 1570 if self.drive == 1 else 1545) if active else 1545
        return dict(state=STATES[self.state], state_id=self.state, connected=self.connected,
                    sequence=self.sequence, mode=self.mode, raw=self.raw, steer=steer,
                    drive=self.drive if active else 0, d5=d5, d6=d6,
                    rms=25 if now < self.sound_until else 5, baseline=5, threshold=13,
                    calibration_remaining=max(0, 3.15-(now-self.arm_time)) if self.state == 1 else 0,
                    age=round(now-self.last_command, 3) if math.isfinite(self.last_command) else None,
                    x=self.x, y=self.y, heading=self.heading, distance=self.distance,
                    trail=self.trail, accepted=self.accepted, rejected=self.rejected,
                    cruise=self.cruise, slow=self.slow, wheelbase=self.wheelbase,
                    pixels_per_metre=self.pixels_per_metre)

    def telemetry(self, now, uptime):
        s = self.snapshot(now)
        return packet(f"car2,{uptime},{self.sequence or 0},{self.state},{s['rms']},5,13,{s['d5']},{s['d6']}")


class SimulatorService:
    def __init__(self):
        self.uno = VirtualUno()
        self.lock = threading.Lock()
        self.shutdown = threading.Event()
        self.token = secrets.token_urlsafe(24)
        self.started = time.monotonic()
        self.camera = None
        self.preview = None

    def camera_frame(self):
        import cv2
        from simulator_camera import MapCamera
        with self.lock:
            pose = dict(x=self.uno.x, y=self.uno.y, heading=self.uno.heading,
                        light=self.uno.light, pitch=self.uno.pitch, camera_height=self.uno.camera_height)
        if self.camera is None:
            self.camera = MapCamera()
        ok, jpeg = cv2.imencode('.jpg', self.camera.render(pose), [cv2.IMWRITE_JPEG_QUALITY, 90])
        if not ok:
            raise RuntimeError('Camera rendering failed')
        return jpeg.tobytes()

    def physics(self):
        previous = time.monotonic()
        while not self.shutdown.wait(.01):
            now = time.monotonic()
            with self.lock:
                self.uno.tick(now, now-previous)
            previous = now

    def tcp(self, listener):
        listener.settimeout(.2)
        while not self.shutdown.is_set():
            try:
                connection, _ = listener.accept()
            except socket.timeout:
                continue
            with self.lock:
                self.uno.connected = True
                self.uno.stop(0)
                self.uno.sequence = None
            # Exactly one command client is served at a time.
            connection.settimeout(.02)
            buffer = b''
            report = 0
            try:
                while not self.shutdown.is_set():
                    try:
                        chunk = connection.recv(4096)
                        if not chunk:
                            break
                        buffer += chunk
                    except socket.timeout:
                        pass
                    now = time.monotonic()
                    with self.lock:
                        while b'\n' in buffer:
                            line, buffer = buffer.split(b'\n', 1)
                            if len(line) <= 80:
                                self.uno.receive(line, now)
                        if len(buffer) > 80:
                            raise ValueError('Oversized command')
                        if now >= report:
                            response = self.uno.telemetry(now, int((now-self.started)*1000) & 0xffffffff)
                        else:
                            response = None
                    if response:
                        connection.sendall(response)
                        report = now + .1
            except (OSError, ValueError):
                pass
            finally:
                connection.close()
                with self.lock:
                    self.uno.connected = False
                    self.uno.stop(self.uno.state if self.uno.state in (0, 4) else 5)


def make_handler(service):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, code, data, content_type='application/json'):
            self.send_response(code)
            self.send_header('Content-Type', content_type)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split('?', 1)[0]
            if path in ('/', '/simulator.html'):
                html = Path(__file__).with_name('uno_simulator.html').read_text(encoding='utf-8')
                self.respond(200, html.replace('__TOKEN__', service.token).encode(), 'text/html; charset=utf-8')
            elif path == '/state':
                with service.lock:
                    result = service.uno.snapshot(time.monotonic())
                self.respond(200, json.dumps(result).encode())
            elif path == '/course':
                self.respond(200,json.dumps(COURSE).encode())
            elif path == '/session':
                self.respond(200, json.dumps({'token': service.token}).encode())
            elif path in ('/camera.jpg', '/preview.jpg'):
                try:
                    data = service.preview if path == '/preview.jpg' else None
                    self.respond(200, data or service.camera_frame(), 'image/jpeg')
                except Exception as exc:
                    self.respond(500, json.dumps({'error': str(exc)}).encode())
            else:
                self.respond(404, b'{}')

        def do_POST(self):
            if self.headers.get('X-Simulator-Token') != service.token:
                self.respond(403, b'{}')
                return
            try:
                size = int(self.headers.get('Content-Length', 0))
                if self.path == '/preview':
                    if not 0 < size <= 512000:
                        raise ValueError('Invalid preview size')
                    service.preview = self.rfile.read(size)
                    self.respond(200, b'{"ok":true}')
                    return
                if not 0 < size <= 1024:
                    raise ValueError('Invalid request size')
                body = json.loads(self.rfile.read(size))
                with service.lock:
                    u = service.uno
                    action = body.get('action')
                    if self.path != '/action':
                        raise ValueError('Invalid endpoint')
                    if action == 'sound':
                        if not u.sound(time.monotonic()):
                            raise ValueError('Wait for WAIT_SOUND')
                    elif action == 'stop':
                        u.stop(4)
                    elif action == 'pose':
                        if u.state == 3:
                            raise ValueError('Stop before repositioning')
                        u.x,u.y,u.heading=(COURSE['start'][k] for k in ('x','y','heading'))
                        u.distance,u.trail=0.,[]
                    elif action == 'parameters':
                        values = [float(body[k]) for k in ('cruise', 'slow', 'wheelbase')]
                        if not all(math.isfinite(v) for v in values) or not .01 <= values[1] <= values[0] <= 2 or not .1 <= values[2] <= .6:
                            raise ValueError('Invalid motion parameters')
                        u.cruise, u.slow, u.wheelbase = values
                    elif action == 'light':
                        if body.get('value') not in ('traffic_red', 'traffic_green'):
                            raise ValueError('Invalid signal')
                        u.light = body['value']
                    else:
                        raise ValueError('Unknown action')
                self.respond(200, b'{"ok":true}')
            except (ValueError, KeyError, TypeError) as exc:
                self.respond(400, json.dumps({'error': str(exc)}).encode())
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1', help='HTTP listen address; 0.0.0.0 permits LAN browsers')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--command-host', default='127.0.0.1')
    parser.add_argument('--command-port', type=int, default=8766)
    args = parser.parse_args()
    service = SimulatorService()
    listener = socket.socket()
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind((args.command_host, args.command_port))
    listener.listen(1)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(service))
    threads = [threading.Thread(target=service.physics, daemon=True),
               threading.Thread(target=service.tcp, args=(listener,), daemon=True)]
    for thread in threads:
        thread.start()
    print(f'Browser: http://{args.host}:{args.port} | Virtual UNO: {args.command_host}:{args.command_port}', flush=True)
    print('No physical serial port or motor is used. Ctrl+C exits.', flush=True)
    try:
        server.serve_forever(poll_interval=.1)
    except KeyboardInterrupt:
        pass
    finally:
        service.shutdown.set()
        server.server_close()
        for thread in threads:
            thread.join(timeout=1)
        listener.close()


if __name__ == '__main__':
    main()
