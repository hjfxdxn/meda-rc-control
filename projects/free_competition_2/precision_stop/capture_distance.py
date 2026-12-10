"""Camera capture GUI; optional supervised slow drive requires dedicated firmware."""
import argparse
import json
import time
import signal
from pathlib import Path
import cv2
import numpy as np
from capture_session import CaptureSession

ROOT=Path(__file__).resolve().parent
WINDOW='Competition 2 - distance capture'

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--camera',default='0')
    parser.add_argument('--interval',type=float,default=1.0)
    parser.add_argument('--output',default=str(ROOT/'captures'))
    parser.add_argument('--weights',help='Optional YOLO weights; raw images remain unchanged')
    parser.add_argument('--config',default=str(ROOT/'config.json'))
    parser.add_argument('--serial',help='Opt in to dedicated ccap2 capture firmware; never auto-starts')
    parser.add_argument('--slow-offset',type=int,default=100,choices=range(100,151),metavar='100..150')
    parser.add_argument('--calibrate-steering',action='store_true',help='Parked trim only; motor Start disabled')
    args=parser.parse_args()
    if args.serial and not args.calibrate_steering and not args.weights:
        parser.error('Visual drive requires --weights; use --calibrate-steering for parked trim')
    if args.interval<.2: parser.error('Interval must be at least 0.2 seconds')
    config=json.loads(Path(args.config).read_text())
    trim_path=ROOT/'steering_trim.json'
    trim=json.loads(trim_path.read_text()) if trim_path.exists() else {'center_us':1822,'confirmed':False}
    from straight_guidance import Guidance
    guidance=Guidance(); decision={'valid':False,'reason':'Waiting for pillars','offset_us':0}
    model=None
    if args.weights:
        from ultralytics import YOLO
        model=YOLO(args.weights)
    cap=cv2.VideoCapture(int(args.camera) if args.camera.isdigit() else args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,config['image_width'])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT,config['image_height'])
    if not cap.isOpened(): raise RuntimeError('Camera unavailable; close other camera programs')
    drive=None
    if args.serial:
        from capture_drive import Drive
        drive=Drive(args.serial,args.slow_offset,trim['center_us'])
    session=CaptureSession(args.output)
    (session.path/'config_snapshot.json').write_text(json.dumps(config,indent=2))
    state='READY'; pending=None; frozen=None; distance=''; saved=False
    last_save=float('-inf'); message='Manually position the vehicle, then press Start.'
    actions=[]; buttons=[('Start / Resume','start'),('Pause','pause'),('Retake','retake'),('Save distance','save'),('New run','restart'),('Quit','quit')]
    def request_exit(signum,frame):
        if drive:drive.stop()
        actions.append('quit')
    signal.signal(signal.SIGINT,request_exit)
    signal.signal(signal.SIGTERM,request_exit)
    def mouse(event,x,y,flags,param):
        if event==cv2.EVENT_LBUTTONDOWN and 0<=y<45 and 0<=x<960:
            action=buttons[min(5,x//160)][1]
            if drive and action in ('pause','restart','quit'):drive.stop()
            actions.append(action)
    cv2.namedWindow(WINDOW,cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WINDOW,mouse)
    print('CAPTURE_DIRECTORY',session.path,flush=True)
    try:
        while True:
            ok,raw=cap.read()
            if not ok: raise RuntimeError('Camera disconnected; capture stopped')
            now=time.monotonic(); marked=raw.copy(); meta={'detections':[],'model':args.weights}
            if drive:
                drive.refresh(); ds=drive.status(); meta['drive']=ds
                if state=='RUNNING' and not ds['active']:
                    actions.append('pause')
                    message=ds['error'] or 'Drive stopped; save distance before another start.'
            # Keep the live stream fresh while the selected annotation frame stays frozen.
            if model is not None and (state!='PAUSED' or drive):
                result=model.predict(raw,conf=.5,verbose=False)[0]; marked=result.plot()
                meta['detections']=[{'class_id':int(b.cls.item()),'confidence':float(b.conf.item()),
                    'xyxy':b.xyxy[0].cpu().tolist()} for b in result.boxes]
            if drive and not args.calibrate_steering:
                decision=guidance.update(meta['detections'],raw.shape[1],raw.shape[0])
                meta['guidance']=decision
                if decision['valid']:drive.guide(decision['offset_us'])
                elif state=='RUNNING':
                    drive.stop();actions.append('pause');message=decision['reason']
            if drive:
                cv2.putText(marked,f"Centre {trim['center_us']} us | J/L: -/+5 | K: confirm | D6 neutral during trim",
                            (8,25),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,200,255),1)
            if state=='RUNNING' and now-last_save>=args.interval:
                session.save_frame(raw,marked,'interval',meta); last_save=now
            display=frozen if state=='PAUSED' and frozen is not None else marked
            panel=np.full((690,960,3),25,dtype=np.uint8)
            for i,(label,_) in enumerate(buttons):
                cv2.rectangle(panel,(i*160+3,3),(i*160+157,42),(70,65,45),-1)
                cv2.putText(panel,label,(i*160+10,28),cv2.FONT_HERSHEY_SIMPLEX,.48,(255,255,255),1)
            panel[45:585]=cv2.resize(display,(960,540))
            mode=f'SLOW DRIVE {1515+args.slow_offset} us' if drive else 'NO MOTOR CONTROL'
            cv2.putText(panel,f'{state} | Run {session.run} | Saved frames {session.index} | {mode}',(10,610),cv2.FONT_HERSHEY_SIMPLEX,.58,(0,220,255),1)
            cv2.putText(panel,'Actual front-to-line distance (m): '+distance+(' [SAVED]' if saved else ''),(10,637),cv2.FONT_HERSHEY_SIMPLEX,.57,(240,240,240),1)
            cv2.putText(panel,message[:115],(10,662),cv2.FONT_HERSHEY_SIMPLEX,.45,(190,220,190),1)
            cv2.putText(panel,'Space: start/pause | T: retake | type metres + Enter: save | R: new run | Q: quit',(10,682),cv2.FONT_HERSHEY_SIMPLEX,.42,(180,180,180),1)
            cv2.imshow(WINDOW,panel)
            key=cv2.waitKey(1)&255
            if cv2.getWindowProperty(WINDOW,cv2.WND_PROP_VISIBLE)<1:
                if drive:drive.stop()
                actions.append('quit')
            if key in (ord('q'),27):
                if drive:drive.stop()
                actions.append('quit')
            elif drive and key in (ord('j'),ord('l'),ord('k')):
                if state=='RUNNING':message='Pause before changing steering centre.'
                elif key==ord('k'):
                    ds=drive.status()
                    if ds['fresh'] and ds['uno'] and ds['uno']['state']=='READY' and ds['uno']['d5']==trim['center_us']:
                        trim['confirmed']=True
                        temp=trim_path.with_suffix('.tmp');temp.write_text(json.dumps(trim,indent=2));temp.replace(trim_path)
                        message='Straight-ahead centre confirmed and saved by operator.'
                    else:message='Wait for READY and centre acknowledgement before confirming.'
                else:
                    value=trim['center_us']+(-5 if key==ord('j') else 5)
                    try:
                        drive.trim(value);trim.update(center_us=value,confirmed=False)
                        # Invalidate an older saved calibration immediately.
                        temp=trim_path.with_suffix('.tmp');temp.write_text(json.dumps(trim,indent=2));temp.replace(trim_path)
                        message=f'Trim {value} us. Observe wheels; K confirms straight ahead.'
                    except (ValueError,RuntimeError) as exc:message=str(exc)
            elif key==32:
                if drive and state=='RUNNING':drive.stop()
                actions.append('pause' if state=='RUNNING' else 'start')
            elif key in (ord('r'),ord('R')): actions.append('restart')
            elif key in (ord('t'),ord('T')): actions.append('retake')
            elif key in (10,13): actions.append('save')
            elif state=='PAUSED' and not saved:
                if key in (8,127): distance=distance[:-1]
                elif key in b'0123456789.' and len(distance)<10: distance+=chr(key)
            while actions:
                action=actions.pop(0)
                if action=='quit':
                    if drive:drive.stop()
                    if pending and not saved:
                        session.append('events.jsonl',{'event':'exit_with_unlabelled_frame','frame_id':pending['id']})
                    return
                if action=='save':
                    if not pending or state!='PAUSED': message='Pause first to select a frame.'
                    elif saved: message='Already saved. Retake for a new measurement.'
                    else:
                        try:
                            value=session.annotate(pending,distance); saved=True
                            message=f'Saved {value:.3f} m for {pending["id"]} only.'
                        except ValueError: message='Enter a valid distance between 0 and 100 metres.'
                elif action in ('pause','retake'):
                    if drive:drive.stop()
                    if action=='retake' and state!='PAUSED':
                        message='Pause before retaking.'; continue
                    if action=='pause' and state=='PAUSED': continue
                    if pending and not saved:
                        session.append('events.jsonl',{'event':'frame_replaced_without_label','frame_id':pending['id']})
                    if model is not None:
                        result=model.predict(raw,conf=.5,verbose=False)[0]; marked=result.plot()
                        meta['detections']=[{'class_id':int(b.cls.item()),'confidence':float(b.conf.item()),'xyxy':b.xyxy[0].cpu().tolist()} for b in result.boxes]
                    pending=session.save_frame(raw,marked,'pause' if action=='pause' else 'retake',meta)
                    frozen=marked.copy(); state='PAUSED'; saved=False; distance=''
                    message='Neutral requested. Confirm standstill; T retakes. Enter measured metres.' if drive else 'Hold the vehicle still. Type measured metres and press Enter. T retakes.'
                elif action in ('start','restart'):
                    if pending and not saved:
                        message='Save the paused distance before resuming or starting a new run.'; continue
                    if action=='restart':
                        if drive:drive.stop()
                        session.new_run(); state='READY'; message='New run ready. Return vehicle to start, then press Start.'
                    else:
                        if drive:
                            if args.calibrate_steering:
                                message='Calibration only: motor Start is disabled.';continue
                            if not trim['confirmed']:
                                message='Park and trim with J/L, then K to confirm straight ahead.';continue
                            if not decision['valid']:
                                message=decision['reason'];continue
                            try:drive.start()
                            except RuntimeError as exc:
                                message=str(exc); continue
                        state='RUNNING'; last_save=float('-inf'); message='Recording. Move the vehicle manually; pause when stationary.'
                        if drive:message='Visual gate guidance; Pause/Q, lost pillars or watchdog request neutral.'
                    pending=None; frozen=None; saved=False; distance=''
    finally:
        if drive:drive.close()
        cap.release(); cv2.destroyAllWindows()
        print('SAVED_LOCALLY',session.path,flush=True)

if __name__=='__main__': main()
