"""Isolated closed-loop simulator: rendered camera, unchanged perception/policy, virtual UNO."""
import argparse
from pathlib import Path
from time import monotonic

import cv2
from competition_control import CompetitionControl, Telemetry, STATES, encode_command
from sign_pass_control import SignPassControl
from race_state import RaceState
from sim_track_vision import analyze_request
from simulator_camera import HttpCamera
from simulator_link import SimulatorLink
from yolo_signs import YoloSigns, draw_detections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', default='http://127.0.0.1:8765')
    parser.add_argument('--max-seconds', type=float, default=0, help='Bound a headless test; zero runs until stopped')
    parser.add_argument('--stall-seconds', type=float, default=0, help='End a test after this long without a drive command')
    parser.add_argument('--yolo-model', type=Path, required=True)
    parser.add_argument('--yolo-device', default='0')
    parser.add_argument('--yolo-conf', type=float, default=.5)
    parser.add_argument('--simulator', default='127.0.0.1:8766')
    parser.add_argument('--manual-arm', action='store_true', help='Wait for A instead of calibrating automatically')
    parser.add_argument('--arm', action='store_true', help='Begin background calibration automatically after setup')
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--stop-line-y', type=float, default=.65, help='Normalized image stop threshold; calibrate on car')
    parser.add_argument('--stop-hold', type=float, default=2.0)
    parser.add_argument('--goal-after-stops', type=int, default=3, help='Fixed map: final red line after N stop signs; 0 disables')
    parser.add_argument('--output', type=Path, default=Path('snapshots/competition'))
    args = parser.parse_args()

    def new_policy():
        return SignPassControl(hold_seconds=args.stop_hold)

    policy = new_policy()
    race = RaceState(legacy_finish=False)
    detector = YoloSigns(args.yolo_model, args.yolo_conf, 640, args.yolo_device)
    camera = HttpCamera(args.server)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    link = None
    telemetry = Telemetry()
    seq = 0
    next_send = 0
    reset_seq = None
    resetting = True
    armed = simulation = stopped = False
    arm_sent = 0
    auto_arm = not args.manual_arm
    last_log = 0
    last_reason = ''
    title = 'Car 83 competition | Auto sound calibration | Space: stop | R: recalibrate | Q: quit'
    try:
        ok, frame = camera.read()
        if not ok:
            raise RuntimeError('Camera did not return a frame')
        detector.detect(frame)  # Warm up before opening the actuator link.
        link = SimulatorLink(args.simulator)
        session_started = monotonic()
        last_preview = 0
        last_motion = session_started
        args.output.mkdir(parents=True, exist_ok=True)
        journal = (args.output / 'simulation.jsonl').open('w', encoding='utf-8')
        if not args.headless:
            cv2.namedWindow(title, cv2.WINDOW_NORMAL)
        while True:
            started = monotonic()
            if args.max_seconds and started-session_started >= args.max_seconds:
                break
            ok, frame = camera.read()
            if not ok:
                raise RuntimeError('Camera stopped returning frames')
            detections = detector.detect(frame)
            now = monotonic()
            if link:
                telemetry.feed(link.read_available(), now)
            if resetting and telemetry.fresh(now) and reset_seq is not None:
                if telemetry.last['state'] == 0 and telemetry.last['seq'] == reset_seq:
                    resetting = False
                    telemetry.rebooted = False
            if armed and (not telemetry.fresh(now) or telemetry.rebooted or telemetry.last['state'] in (4, 5)
                          or (telemetry.last['state'] == 0 and now - arm_sent > .5)):
                stopped = True
                armed = False
                last_reason = 'UNO_DISCONNECTED_REBOOTED_OR_STOPPED: R required'

            policy.observe_signs(detections, now)
            policy.preferred = race.active or race.pending
            observation = {}
            marked, _, request = analyze_request(frame, 0, race, detections,
                observation=observation, direction_policy=policy.direction)
            draw_detections(marked, detections)
            running = simulation or (armed and telemetry.fresh(now) and telemetry.last['state'] == 3)
            steer = drive = 0
            reason = last_reason if stopped else 'WAIT_FOR_ARM'
            if running and not stopped:
                steer, drive, reason = policy.step(observation, request, now)
                if race.halt or policy.halt:
                    stopped = True
                    reason = race.halt or policy.halt
                    last_reason = reason
            elif armed:
                reason = STATES[telemetry.last['state']]
            # Slow inference must not send a newly stale movement command.
            if monotonic() - started > .25:
                steer = drive = 0
                reason = 'SLOW_FRAME: neutral request'
            if stopped:
                steer = drive = 0
            if drive or not running:
                last_motion = now

            if link and now >= next_send:
                mode = 'reset' if resetting else 'stop' if stopped else 'run' if running else 'arm' if armed else 'idle'
                # A repeated reset must use the same sequence until acknowledged.
                # Otherwise a 10 Hz telemetry report can continually trail the reset.
                send_seq = reset_seq if resetting and reset_seq is not None else seq
                link.write(encode_command(send_seq, mode, steer if mode == 'run' else 0,
                                          drive if mode == 'run' else 0))
                if resetting:
                    reset_seq = send_seq
                seq = (send_seq + 1) % 65536
                next_send = now + .1
            status = f'{reason} | steer={steer} deg | drive={drive} | stops={policy.stop_count}'
            cv2.putText(marked, status, (6, 48), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 0, 0), 3)
            cv2.putText(marked, status, (6, 48), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 220, 255), 1)
            if telemetry.last:
                t = telemetry.last
                sound_text = (f"{STATES[t['state']]} RMS={t['rms']} bg={t['baseline']} threshold={t['threshold']} "
                              f"D5={t['d5']} D6={t['d6']}")
                cv2.putText(marked, sound_text, (6, 102), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 0, 0), 3)
                cv2.putText(marked, sound_text, (6, 102), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1)
            else:
                sound_text = 'CAMERA ONLY: F simulates start; no actuator connection' if not link else 'Waiting for v2 firmware telemetry'
            if now - last_log >= 1:
                print(status + ' | ' + sound_text, flush=True)
                last_log = now
            if now-last_preview >= .2:
                import json
                camera.preview(marked)
                journal.write(json.dumps(dict(elapsed=now-session_started, reason=reason, steer=steer, drive=drive, route=request[1], uno=telemetry.last,
                    detections=[dict(label=d.label,box=d.box,confidence=d.confidence) for d in detections],
                    path=[list(map(int,p)) for p in observation.get('path',[])]))+chr(10))
                journal.flush()
                last_preview = now
            if policy.halt or race.halt or (args.stall_seconds and running and now-last_motion > args.stall_seconds):
                print('TEST_END: '+reason, flush=True)
                break
            key = -1
            if not args.headless:
                cv2.imshow(title, marked)
                key = cv2.waitKey(1) & 0xff
                if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                    break
            if key in (27, ord('q'), ord('Q')):
                break
            if key == 32:
                stopped, armed, simulation = True, False, False
                last_reason = 'OPERATOR_STOP: R required'
                next_send = 0
                if link:
                    link.write(encode_command(seq, 'stop'))
                    seq = (seq + 1) % 65536
            if key in (ord('r'), ord('R')):
                stopped = armed = simulation = False
                resetting = link is not None
                reset_seq = None
                policy, race = new_policy(), RaceState(legacy_finish=False)
                next_send = 0
                auto_arm = link is not None and not args.manual_arm
            want_arm = key in (ord('a'), ord('A')) or auto_arm
            if want_arm and link and not stopped and not resetting and telemetry.fresh(now) and telemetry.last['state'] == 0:
                policy, race = new_policy(), RaceState(legacy_finish=False)
                armed, auto_arm = True, False
                arm_sent = now
                # Send ARM before the next frame so telemetry can leave DISARMED.
                link.write(encode_command(seq, 'arm'))
                seq = (seq + 1) % 65536
                next_send = now + .1
            if key in (ord('f'), ord('F')) and not link and not stopped:
                policy, race = new_policy(), RaceState(legacy_finish=False)
                simulation = True
            if key in (ord('s'), ord('S')):
                args.output.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(args.output / 'camera.jpg'), frame)
                cv2.imwrite(str(args.output / 'competition.jpg'), marked)
    finally:
        if link:
            try:
                link.write(encode_command(seq, 'stop'))
            finally:
                link.close()
        if 'marked' in locals():
            cv2.imwrite(str(args.output / 'simulation-last.jpg'), marked)
        if 'journal' in locals():
            journal.close()
        camera.release()
        if not args.headless:
            cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
