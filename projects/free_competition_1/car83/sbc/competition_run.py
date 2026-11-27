"""Real-car test runner with independent serial service and sign-only traffic rules."""
import argparse
from pathlib import Path
from time import monotonic
import cv2
from competition_vision import analyze_request
from sign_pass_control import SignPassControl
from race_state import RaceState
from vehicle_geometry import configure
from vision_serial import UsbSerial
from serial_session import SerialSession
from yolo_signs import YoloSigns, draw_detections


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera',type=int,default=0)
    parser.add_argument('--yolo-model',type=Path,required=True)
    parser.add_argument('--yolo-device',default='0')
    parser.add_argument('--yolo-conf',type=float,default=.5)
    parser.add_argument('--drive',action='store_true')
    parser.add_argument('--serial-port')
    parser.add_argument('--manual-arm',action='store_true')
    parser.add_argument('--arm',action='store_true',help='Compatibility option; automatic calibration is the default')
    parser.add_argument('--headless',action='store_true')
    parser.add_argument('--stop-hold',type=float,default=2)
    parser.add_argument('--sign-pass-seconds',type=float,default=.6)
    parser.add_argument('--camera-height',type=float,default=.30)
    parser.add_argument('--camera-pitch-deg',type=float,default=18.33465)
    parser.add_argument('--camera-focal',type=float,default=440)
    parser.add_argument('--wheelbase',type=float,default=.26)
    parser.add_argument('--lookahead',type=float,default=.60)
    parser.add_argument('--output',type=Path,default=Path('snapshots/competition'))
    args=parser.parse_args()
    if args.drive != bool(args.serial_port):
        parser.error('--drive and --serial-port must be used together')
    if args.manual_arm and args.arm:
        parser.error('--manual-arm and --arm conflict')
    configure(args.camera_height,args.camera_pitch_deg,args.camera_focal,args.wheelbase,args.lookahead)
    def policy_factory():
        return SignPassControl(hold_seconds=args.stop_hold,pass_seconds=args.sign_pass_seconds)
    policy=policy_factory()
    race=RaceState(legacy_finish=False)
    detector=YoloSigns(args.yolo_model,args.yolo_conf,640,args.yolo_device)
    camera=cv2.VideoCapture(args.camera,cv2.CAP_V4L2)
    camera.set(cv2.CAP_PROP_BUFFERSIZE,1)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH,640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
    session=None
    simulation=False
    halt_reason=None
    last_log=0
    title='Car 83 | Auto sound calibration | Space: stop | R: reset | A: manual arm | Q: quit'
    try:
        ok,frame=camera.read()
        if not ok:
            raise RuntimeError('Camera did not return a frame')
        detector.detect(frame)
        if args.drive:
            session=SerialSession(UsbSerial(args.serial_port),auto_arm=not args.manual_arm,
                                  status_path=args.output/'live_status.json',
                                  transport_factory=lambda: UsbSerial(args.serial_port)).start()
        if not args.headless:
            cv2.namedWindow(title,cv2.WINDOW_NORMAL)
        while True:
            began=monotonic()
            ok,frame=camera.read()
            if not ok:
                raise RuntimeError('Camera stopped returning frames')
            if frame.shape[:2]!=(480,640):
                frame=cv2.resize(frame,(640,480))
            detections=detector.detect(frame)
            now=monotonic()
            state=session.snapshot(now) if session else None
            policy.observe_signs(detections,now)
            policy.preferred=race.active or race.pending
            observation={}
            marked,_,request=analyze_request(frame,0,race,detections,
                observation=observation,direction_policy=policy.direction)
            draw_detections(marked,detections)
            running=simulation or (state and state['phase']=='RUNNING' and state['fresh'])
            steer=drive=0
            reason=halt_reason or (state['phase'] if state else 'CAMERA_ONLY: F simulates start')
            if running and not halt_reason:
                steer,drive,reason=policy.step(observation,request,now)
                if race.halt or policy.halt:
                    halt_reason=race.halt or policy.halt
                    steer=drive=0
                    reason=halt_reason
                    if session:
                        session.stop()
            if monotonic()-began>.25:
                steer=drive=0
                reason='SLOW_FRAME: neutral'
            if halt_reason:
                steer=drive=0
            if session:
                session.publish(steer,drive)
            status=f'{reason} | steer={steer} deg | drive={drive} | stops={policy.stop_count}'
            lines=[(48,status),(102,policy.sign_status)]
            telemetry_text=''
            if state and state['uno']:
                t=state['uno']
                prefix='' if state['fresh'] else 'STALE '
                telemetry_text=(f"{prefix}{state['uno_state']} RMS={t['rms']} bg={t['baseline']} "
                    f"threshold={t['threshold']} D5={t['d5']} D6={t['d6']} age={state['rx_age']:.2f}s")
                lines.append((126,telemetry_text))
            elif state:
                telemetry_text='No UNO telemetry; check USB and firmware'
                lines.append((126,telemetry_text))
            if state and state['error']:
                telemetry_text += ' | Serial error: '+state['error']
            if state and state.get('status_error'):
                telemetry_text += ' | Status file warning: '+state['status_error']
            for y,text in lines:
                cv2.putText(marked,text,(6,y),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,0,0),3)
                cv2.putText(marked,text,(6,y),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,220,255),1)
            if now-last_log>=1:
                print(status+' | '+telemetry_text,flush=True)
                last_log=now
            key=-1
            if not args.headless:
                cv2.imshow(title,marked)
                key=cv2.waitKey(1)&255
                if cv2.getWindowProperty(title,cv2.WND_PROP_VISIBLE)<1:
                    break
            if key in (27,ord('q'),ord('Q')):
                break
            if key==32:
                halt_reason='OPERATOR_STOP'
                simulation=False
                if session:
                    session.stop()
            if key in (ord('r'),ord('R')):
                policy,race=policy_factory(),RaceState(legacy_finish=False)
                halt_reason=None
                simulation=False
                if session:
                    session.reset(auto_arm=not args.manual_arm)
            if key in (ord('a'),ord('A')) and session:
                session.arm()
            if key in (ord('f'),ord('F')) and not session:
                policy,race=policy_factory(),RaceState(legacy_finish=False)
                halt_reason=None
                simulation=True
            if key in (ord('s'),ord('S')):
                args.output.mkdir(parents=True,exist_ok=True)
                cv2.imwrite(str(args.output/'camera.jpg'),frame)
                cv2.imwrite(str(args.output/'competition.jpg'),marked)
    except KeyboardInterrupt:
        print('Operator interrupted; stopping and closing devices.',flush=True)
    finally:
        if session:
            session.close()
        camera.release()
        if not args.headless:
            cv2.destroyAllWindows()


if __name__=='__main__':
    main()
