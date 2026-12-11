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
from drive_photos import DrivePhotos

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
    args=p.parse_args()
    if not math.isfinite(args.photo_interval) or args.photo_interval<.2:p.error('--photo-interval must be at least 0.2 seconds')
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
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,960);cap.set(cv2.CAP_PROP_FRAME_HEIGHT,544)
    if not cap.isOpened():cap.release();raise RuntimeError('Camera unavailable')
    args.output.mkdir(parents=True,exist_ok=True)
    session=None;quit_requested=False;auto_arm=not args.manual_arm;last_log=0.
    firmware_center=None;adapter=None;last_requested=0;trim_status={}
    photos=None;last_photo=float('-inf');was_running=False;run_number=1
    def stop_signal(*_):
        nonlocal quit_requested
        quit_requested=True
        if session:session.stop()
    signal.signal(signal.SIGINT,stop_signal);signal.signal(signal.SIGTERM,stop_signal)
    try:
        if not args.no_photos:
            photos=DrivePhotos(args.output/'photos')
            print('PHOTO_DIRECTORY',photos.path,flush=True)
        if args.drive:session=SerialSession(UsbTransport(args.serial),auto_arm=False,status_path=args.output/'uno_status.json').start()
        while not quit_requested:
            if photos and photos.error:raise OSError(photos.error)
            began=time.monotonic();ok,frame=cap.read()
            if not ok:raise RuntimeError('Camera stopped returning frames')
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
            now=time.monotonic();valid=valid and now-began<=.25
            snapshot=session.snapshot(now) if session else {'phase':'OBSERVE_ONLY','uno_state':None,'uno':None,'fresh':False}
            state=snapshot['uno_state']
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
                steer,level,reason=policy.step(now,state,valid,gap,guide['offset_us'])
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
                if policy.halt:session.stop()
                else:session.publish(steer,level,now)
            else:steer=level=0;reason='OBSERVE_ONLY'
            text=f'{snapshot["phase"]} | {reason} | gap={gap:.2f}m' if gap is not None else f'{snapshot["phase"]} | {reason} | RANGE INVALID'
            if adapter:text+=f' | temp_centre={firmware_center+round(adapter.bias)} us | {adapter.phase}'
            uno=snapshot.get('uno') or {}
            cv2.putText(marked,text,(8,24),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,210,255),1)
            cv2.putText(marked,f'RMS={uno.get("rms")} threshold={uno.get("threshold")} | Space stop | R reset | A arm | Q quit',(8,48),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,210,255),1)
            if adapter:
                cv2.putText(marked,f'TEMP CENTRE {firmware_center+round(adapter.bias)} us | {adapter.phase} | play estimate {adapter.backlash} us',
                            (8,72),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,220,80),1)
            running=(snapshot['phase']=='RUNNING' and state=='RUNNING' and level>0 and not policy.halt)
            photo_due=running and (not was_running or now-last_photo>=args.photo_interval)
            stopped=was_running and not running
            if photos and (photo_due or stopped):
                accepted=photos.submit(frame,marked,{
                    'kind':'stop_transition' if stopped else 'running_interval',
                    'run':run_number,'frame_read_started_monotonic_s':began,'analysis_completed_monotonic_s':now,
                    'estimated_gap_m':gap,'range_valid':valid,'requested_steer_offset_us':steer,
                    'requested_drive_level':level,'reason':reason,'serial':snapshot,
                    'adaptive_trim':trim_status,'model':args.weights,'predictions_unverified':dets})
                if accepted:last_photo=now
            was_running=running
            if now-last_log>=.5:
                record={'time_monotonic':now,'gap_m':gap,'valid':valid,'steer_offset_us':steer,'drive_level':level,'reason':reason,'serial':snapshot,'adaptive_trim':trim_status,'photos':photos.status() if photos else None}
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
                if key in (27,ord('q')) or cv2.getWindowProperty('Competition 2 - supervised sound start',cv2.WND_PROP_VISIBLE)<1:break
                if session and key==32:session.stop();auto_arm=False
                if session and key==ord('r'):
                    session.reset(auto_arm=False);policy=PrecisionPolicy(args.slow_distance,args.stop_distance);guidance=Guidance();auto_arm=False
                    run_number+=1;last_photo=float('-inf')
                    if adapter:adapter.reset_window()
                if session and key==ord('a'):
                    if snapshot['phase']=='DISARMED' and valid and firmware_center is not None and uno.get('d5')==firmware_center:session.arm()
    finally:
        # Request neutral before waiting for disk writes to finish.
        try:
            if session:session.close()
        finally:
            cap.release();cv2.destroyAllWindows()
            if photos:print('PHOTO_CAPTURE_SUMMARY',json.dumps(photos.close()),flush=True)

if __name__=='__main__':main()
