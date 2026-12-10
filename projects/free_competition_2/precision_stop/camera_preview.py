"""Observe YOLO pillars and approximate pair distance. Never opens a serial port."""
import argparse
import json
import time
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO
from geometry import pair_distance, desired_speed
from features import checker_pose

def main():
    p=argparse.ArgumentParser(); p.add_argument('--weights',required=True); p.add_argument('--camera',default='0')
    p.add_argument('--config',default=str(Path(__file__).with_name('config.json'))); p.add_argument('--headless',action='store_true')
    args=p.parse_args(); c=json.loads(Path(args.config).read_text()); model=YOLO(args.weights)
    cap=cv2.VideoCapture(int(args.camera) if args.camera.isdigit() else args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,c['image_width']); cap.set(cv2.CAP_PROP_FRAME_HEIGHT,c['image_height'])
    k=np.array([[c['fx'],0,c['cx']],[0,c['fy'],c['cy']],[0,0,1]],dtype=float)
    Path('preview').mkdir(exist_ok=True); last=0
    try:
        while cap.isOpened():
            ok, frame=cap.read()
            if not ok: break
            h,w=frame.shape[:2]; size_ok=(w,h)==(c['image_width'],c['image_height'])
            if size_ok: frame=cv2.undistort(frame,k,np.array(c['distortion'],dtype=float))
            result=model.predict(frame,conf=.5,verbose=False)[0]; marked=result.plot(); candidates=[]; poses=[]
            for box in result.boxes:
                if int(box.cls.item()) != 0: continue
                x0,y0,x1,y1=box.xyxy[0].cpu().tolist()
                if x0<3 or x1>w-3 or y0<3 or y1>h-3: continue
                candidates.append(((x0+x1)/2,y1-y0))
                if size_ok:
                    pose=checker_pose(frame,(x0,y0,x1,y1),c)
                    if pose is not None:
                        poses.append(pose)
                        cv2.drawChessboardCorners(marked,(c['checker_columns']-1,c['checker_rows']-1),pose['corners'],True)
            status={'mode':'OBSERVE_ONLY','distance_m':None,'advisory_speed_m_s':0,'reason':'NEED_TWO_COMPLETE_PILLARS'}
            if len(candidates)==2 and size_ok:
                candidates.sort(); l,r=candidates
                if min(l[1],r[1])/max(l[1],r[1])>.8:
                    z,gap=pair_distance(l[0],r[0],c)
                    calibrated=c['geometry_confirmed'] and c['camera_calibrated']
                    status.update(distance_m=round(gap,3),advisory_speed_m_s=desired_speed(gap,c,calibrated),
                        reason='APPROXIMATE_BOX_CENTER_RANGE' if calibrated else 'UNVERIFIED_GEOMETRY')
            if not size_ok: status['reason']='CALIBRATION_RESOLUTION_MISMATCH'
            # Report PnP independently: exact bumper-plane conversion needs measured camera extrinsics.
            status['checker_pose']=[{k:p[k] for k in ('depth_m','plane_distance_m','reprojection_px')} for p in poses]
            text=f"OBSERVE ONLY | gap={status['distance_m']} m | {status['reason']}"
            cv2.putText(marked,text,(10,28),cv2.FONT_HERSHEY_SIMPLEX,.55,(0,170,255),2)
            if time.monotonic()-last>1:
                print(json.dumps(status),flush=True); cv2.imwrite('preview/latest.jpg',marked)
                Path('preview/status.json').write_text(json.dumps(status)); last=time.monotonic()
            if not args.headless:
                cv2.imshow('Competition 2 - observation only',marked)
                if cv2.waitKey(1)&255 in (27,ord('q')): break
    finally:
        cap.release(); cv2.destroyAllWindows()

if __name__=='__main__': main()
