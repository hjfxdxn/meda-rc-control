"""Integrated sound-start supervised prototype. Observation-only unless --drive."""
import argparse,json,signal,time,math
from pathlib import Path
import cv2
from ultralytics import YOLO
from straight_guidance import Guidance
from pillar_seam import refine_seam
from replay_known_distances import deduplicate
from precision_policy import PrecisionPolicy
from precision_session import SerialSession
from adaptive_trim import AdaptiveTrim
from drive_photos import RacePhotos
from finish_range import FinishRange, red_edge

ROOT=Path(__file__).resolve().parent

class UsbTransport:
    def __init__(self,path):
        import serial
        self.port=serial.Serial(path,115200,timeout=0,write_timeout=.1,exclusive=True)
    def read_available(self):return self.port.read(4096)
    def write(self,payload):
        if self.port.write(payload)!=len(payload):raise OSError('Incomplete serial write')
    def close(self):self.port.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',required=True);p.add_argument('--camera',type=int,default=0)
    p.add_argument('--drive',action='store_true');p.add_argument('--serial')
    p.add_argument('--experimental-ranging',action='store_true',help='Acknowledge same-session, uncalibrated range fit for supervised tests')
    p.add_argument('--trim',type=Path,default=ROOT/'steering_trim.json')
    p.add_argument('--auto-trim',action='store_true',help='Supervised temporary centre adaptation; permits an unconfirmed starting centre')
    p.add_argument('--backlash-us',type=int,default=8,choices=range(0,21),metavar='0..20',help='Provisional linkage-play probe budget, not a measured servo dead zone')
    p.add_argument('--manual-arm',action='store_true');p.add_argument('--headless',action='store_true')
    p.add_argument('--slow-distance',type=float,default=8.);p.add_argument('--stop-distance',type=float,default=6.)
    p.add_argument('--output',type=Path,default=ROOT/'precision_logs')
    p.add_argument('--photo-interval',type=float,default=1.,help='Seconds between running photos (minimum 0.2)')
    p.add_argument('--no-photos',action='store_true',help='Disable automatic training-photo capture')
    p.add_argument('--finish-profile',type=Path,help='Verified C270n red-line and braking calibration')
    args=p.parse_args()
    finish=FinishRange(json.loads(args.finish_profile.read_text())) if args.finish_profile else None
    if finish:
        if args.auto_trim or args.slow_distance<=6:
            p.error('Use confirmed steering and slow distance above 6 m for calibrated mode')
        args.stop_distance=finish.stop
    elif args.drive and args.stop_distance<6:
        p.error('Distances below 6 m require a verified finish profile')
    if not math.isfinite(args.photo_interval) or args.photo_interval<.2:p.error('--photo-interval must be at least 0.2 seconds')
    if args.manual_arm and args.headless:p.error('Manual arming requires a window')
    if args.drive!=bool(args.serial):p.error('--drive and --serial must be supplied together')
    if args.drive and not args.experimental_ranging:p.error('Range is experimental: explicit --experimental-ranging required for supervised motion')
    trim={'center_us':1822,'confirmed':False}
    if args.trim.exists():trim=json.loads(args.trim.read_text())
    if not 1700<=trim.get('center_us',0)<=1900:p.error('Steering centre must be 1700..1900 us')
    if args.drive and not args.auto_trim and not trim.get('confirmed'):
        p.error('Physically confirm and save steering centre before --drive')
    policy=PrecisionPolicy(args.slow_distance,args.stop_distance);guidance=Guidance()
    model=YOLO(args.weights)
    cap=cv2.VideoCapture(args.camera,cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,960);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,544)
    if not cap.isOpened():cap.release();raise RuntimeError('Camera unavailable')
    args.output.mkdir(parents=True,exist_ok=True)
    session=None;quit_requested=False;auto_arm=not args.manual_arm;last_log=0.
    firmware_center=None;adapter=None;last_requested=0;trim_status={}
    photos=None;run_number=1
    def stop_signal(*_):
        nonlocal quit_requested
        quit_requested=True
        if session:session.stop()
    signal.signal(signal.SIGINT,stop_signal);signal.signal(signal.SIGTERM,stop_signal)
    try:
        if args.drive and not args.no_photos:
            photos=RacePhotos(args.output/'photos',args.photo_interval)
            print('PHOTO_DIRECTORY',photos.writer.path,flush=True)
        if args.drive:session=SerialSession(UsbTransport(args.serial),auto_arm=False,status_path=args.output/'uno_status.json').start()
        while not quit_requested:
            began=time.monotonic();ok,frame=cap.read()
            if not ok:raise RuntimeError('Camera stopped returning frames')
            captured=time.monotonic()
            result=model.predict(frame,conf=.5,device=0,verbose=False)[0]
            marked=result.plot();h,w=frame.shape[:2]
            dets=[{'class_id':int(b.cls.item()),'confidence':float(b.conf.item()),'xyxy':b.xyxy[0].cpu().tolist()} for b in result.boxes]
            guide=guidance.update(dets,w,h);pair=deduplicate(dets);gap=None
            valid=guide['valid'] and (w,h)==(960,544) and len(pair)==2
            if valid:
                seams=[refine_seam(frame,d['xyxy']) for d in pair]
                if all(s is not None for s in seams):
                    span=seams[1]['x']-seams[0]['x']
                    if span>4:
                        gap=1064.3658678327288*2.10/span-.09
                        for s in seams:cv2.line(marked,tuple(map(round,s['top'])),tuple(map(round,s['bottom'])),(255,255,0),2)
                valid=gap is not None
            diagnostic='PILLARS' if valid else (guide['reason'] if not guide['valid'] else 'CHECKER_SEAM_OR_PAIR_FAILED')
            edge=red_edge(frame)
            if edge:
                y,m,x1,x2=edge
                cv2.line(marked,(x1,round(y+m*(x1-w/2))),(x2,round(y+m*(x2-w/2))),(0,180,255),2)
            now=time.monotonic()
            if (w,h)!=(960,544):
                diagnostic=f'BAD_SIZE_{w}x{h}'
                valid=False
            elif now-began>.25:
                diagnostic='SLOW_FRAME'
                valid=False
            snapshot=session.snapshot(now) if session else {'phase':'OBSERVE_ONLY','uno_state':None,'uno':None,'fresh':False}
            state=snapshot['uno_state']
            correction=guide['offset_us']
            if finish and (w,h)==(960,544) and now-began<=.25:
                if snapshot['phase']=='RUNNING' and state=='RUNNING' and snapshot['fresh']:
                    gap,correction,source=finish.update(gap if valid else None,edge,correction,now)
                    if source!='NO_PILLAR_RANGE':
                        diagnostic=source
                    valid=gap is not None
                elif gap is not None:
                    gap+=finish.shift
                    valid=gap>6
                    if not valid:diagnostic='START_TOO_CLOSE'
            if session and (snapshot['phase']!='RUNNING' or not snapshot['fresh']):
                state=snapshot['phase'] if snapshot['fresh'] else 'NO_FRESH_TELEMETRY'
            if session:
                if snapshot['phase']=='FAULT':auto_arm=False
                if snapshot['phase']=='DISARMED' and snapshot['fresh']:
                    reported_center=snapshot['uno']['d5']
                    if firmware_center is None:
                        if not 1700<=reported_center<=1900:raise RuntimeError('Unexpected firmware steering centre')
                        firmware_center=reported_center
                        initial=trim['center_us']-firmware_center if trim.get('confirmed') else 0
                        if abs(initial)>30:raise RuntimeError('Saved centre exceeds compensation range; update firmware centre')
                        adapter=AdaptiveTrim(initial,args.backlash_us)
                    if reported_center!=firmware_center:
                        session.stop();auto_arm=False
                    elif auto_arm and valid:
                        session.arm();auto_arm=False
                steer,level,reason=policy.step(now,state,valid,gap,correction)
                if adapter:
                    if args.auto_trim:
                        # Only verified forward drive plus changing range counts as motion evidence.
                        feedback=snapshot['uno'] or {}
                        moving=(snapshot['phase']=='RUNNING' and not policy.halt and level>0
                                and snapshot['fresh'] and feedback.get('d6',1515)>1515)
                        tracking=abs(feedback.get('d5',0)-(firmware_center+last_requested))<=6
                        trim_status=adapter.update(now,guidance.error,gap if gap is not None else float('nan'),
                                                   moving=moving,valid=valid,feedback_ok=tracking)
                        if level:level=1 # Adapt only at the lowest configured forward PWM.
                    else:trim_status=adapter.snapshot()
                    if level:steer=adapter.command(steer)
                    last_requested=steer if level else 0
                if finish and level:
                    level=1
                    reason='CREEP_'+diagnostic
                if policy.halt:session.stop()
                else:session.publish(steer,level,captured)
            else:steer=level=0;reason='OBSERVE_ONLY'
            text=f'{snapshot["phase"]} | {reason} | gap={gap:.2f}m' if gap is not None else f'{snapshot["phase"]} | {reason} | RANGE INVALID'
            if finish and valid:text+=' | '+diagnostic
            if edge:text+=f' | red row {edge[0]:.1f}'
            if not valid:text+=' | '+diagnostic
            if snapshot.get('error'):text+=' | '+snapshot['error']
            if adapter:text+=f' | temp_centre={firmware_center+round(adapter.bias)} us | {adapter.phase}'
            uno=snapshot.get('uno') or {}
            cv2.putText(marked,text,(8,24),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,210,255),1)
            cv2.putText(marked,f'RMS={uno.get("rms")} threshold={uno.get("threshold")} | Space stop | R reset | A arm | Q quit',(8,48),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,210,255),1)
            if adapter:
                cv2.putText(marked,f'TEMP CENTRE {firmware_center+round(adapter.bias)} us | {adapter.phase} | play estimate {adapter.backlash} us',
                            (8,72),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,220,80),1)
            running=(snapshot['phase']=='RUNNING' and state=='RUNNING' and snapshot['fresh'])
            if photos:
                photos.update(now,frame,marked,{
                    'range_status':diagnostic,'red_row':edge[0] if edge else None,
                    'run':run_number,'frame_read_started_monotonic_s':began,'analysis_completed_monotonic_s':now,
                    'estimated_gap_m':gap,'range_valid':valid,'requested_steer_offset_us':steer,
                    'requested_drive_level':level,'reason':reason,'serial':snapshot,
                    'adaptive_trim':trim_status,'model':args.weights,'predictions_unverified':dets},
                    running=running,moving=level>0,terminal=bool(policy.halt))
            if now-last_log>=.5:
                record={'time_monotonic':now,'range_status':diagnostic,'red_row':edge[0] if edge else None,'gap_m':gap,'valid':valid,'steer_offset_us':steer,'drive_level':level,'reason':reason,'serial':snapshot,'adaptive_trim':trim_status,'photos':photos.status() if photos else None}
                with (args.output/'events.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
                if args.auto_trim and adapter:
                    candidate=dict(adapter.snapshot(),firmware_center_us=firmware_center,
                                   candidate_center_us=firmware_center+round(adapter.accepted),
                                   confirmed=False,note='Temporary image-based compensation; requires physical verification. Not loaded automatically.')
                    target=args.output/'trim_candidate.json';temp=target.with_suffix('.tmp')
                    temp.write_text(json.dumps(candidate,indent=2));temp.replace(target)
                print(text,flush=True);last_log=now
            if not args.headless:
                cv2.imshow('Competition 2 - supervised sound start',marked)
                key=cv2.waitKey(1)&255
                if key in (27,ord('q'),ord('Q')) or cv2.getWindowProperty('Competition 2 - supervised sound start',cv2.WND_PROP_VISIBLE)<1:break
                if key in (ord('s'),ord('S')) and not session:
                    target=args.output/f'calibration_{time.monotonic_ns()}.jpg'
                    if not cv2.imwrite(str(target),frame):
                        raise OSError('Cannot save calibration image')
                    print('SAVED',target,flush=True)
                if session and key==32:
                    session.stop();auto_arm=False
                    if photos:photos.finish('OPERATOR_STOP')
                if session and key in (ord('r'),ord('R')):
                    session.reset(auto_arm=False);policy=PrecisionPolicy(args.slow_distance,args.stop_distance);guidance=Guidance();auto_arm=False
                    run_number+=1
                    if photos:photos.reset()
                    if adapter:adapter.reset_window()
                    if finish:finish.reset()
                if session and key in (ord('a'),ord('A')):
                    if snapshot['phase']=='DISARMED' and snapshot['fresh'] and valid and firmware_center is not None and uno.get('d5')==firmware_center:session.arm()
    finally:
        # Request neutral before waiting for disk writes to finish.
        try:
            if session:session.close()
        finally:
            if photos:print('PHOTO_CAPTURE_SUMMARY',json.dumps(photos.close()),flush=True)
            cap.release()
            if not args.headless:cv2.destroyAllWindows()

if __name__=='__main__':main()
