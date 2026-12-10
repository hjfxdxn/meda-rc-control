"""Offline range experiment. No hardware outputs or production configuration edits."""
import argparse,csv,hashlib,json,math
from pathlib import Path
import cv2
import numpy as np
from pillar_seam import refine_seam

def deduplicate(detections):
    kept=[]
    for d in sorted(detections,key=lambda d:d['confidence'],reverse=True):
        if d['class_id']!=0:continue
        a=d['xyxy'];duplicate=False
        for previous in kept:
            b=previous['xyxy']
            intersection=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
            union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
            if union>0 and intersection/union>.5:duplicate=True
        if not duplicate:kept.append(d)
    return sorted(kept,key=lambda d:d['xyxy'][0])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--predictions',type=Path,required=True)
    parser.add_argument('--session',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    predictions=json.loads(args.predictions.read_text());rows=[]
    # Predeclared scale-fit split; do not choose samples based on observed errors.
    fit_distances=(11.,6.);spacing=2.10;front=.09
    for src in predictions['rows']:
        path=args.session/src['raw_image']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=src['image_sha256']:
            raise RuntimeError('Image differs from inference source')
        frame=cv2.imread(str(path));h,w=frame.shape[:2];dets=deduplicate(src['detections'])
        row={'image':src['raw_image'],'actual_m':src['distance_m'],
             'split':'FIT' if src['distance_m'] in fit_distances else 'CHECK',
             'reason':'NEED_TWO_COMPLETE_PILLARS','box_span_px':None,'seam_span_px':None,'seams':[],
             'box_center_offset_px':None,'seam_center_offset_px':None,'detections':dets}
        valid=len(dets)==2
        if valid:
            boxes=[d['xyxy'] for d in dets];heights=[b[3]-b[1] for b in boxes]
            valid=all(5<b[0]<b[2]<w-5 and 5<b[1]<b[3]<h-5 for b in boxes)
            valid=valid and min(heights)/max(heights)>.65 and boxes[0][2]<boxes[1][0]
        if valid:
            centres=[(b[0]+b[2])/2 for b in boxes]
            row.update(reason='BOX_PAIR_AVAILABLE',box_span_px=centres[1]-centres[0],
                       box_center_offset_px=sum(centres)/2-w/2)
            seams=[refine_seam(frame,b) for b in boxes]
            if all(s is not None for s in seams):
                row.update(reason='BOX_AND_SEAM_AVAILABLE',seams=seams,
                           seam_span_px=seams[1]['x']-seams[0]['x'],
                           seam_center_offset_px=(seams[0]['x']+seams[1]['x'])/2-w/2)
        rows.append(row)
    coefficients={};metrics={}
    for method in ('box','seam'):
        fit=[r for r in rows if r['split']=='FIT' and r[method+'_span_px'] is not None]
        if len(fit)!=2:coefficients[method]=None;continue
        # Effective range coefficient, not a complete intrinsic calibration.
        f=float(np.mean([(r['actual_m']+front)*r[method+'_span_px']/spacing for r in fit]))
        coefficients[method]=f
        for r in rows:
            span=r[method+'_span_px']
            if span is not None:
                r[method+'_estimate_m']=f*spacing/span-front
                r[method+'_error_m']=r[method+'_estimate_m']-r['actual_m']
                # Bearing relative to image centre only: principal point is unmeasured.
                r[method+'_image_bearing_deg']=math.degrees(math.atan(r[method+'_center_offset_px']/f))
        checks=[r for r in rows if r['split']=='CHECK' and method+'_error_m' in r]
        metrics[method]={'fit_count':len(fit),'check_count':len(checks),
            'check_mae_m':float(np.mean([abs(r[method+'_error_m']) for r in checks])) if checks else None,
            'check_max_error_m':max([abs(r[method+'_error_m']) for r in checks],default=None)}
    for r in rows:
        if r['box_span_px'] is not None:r['old_default_estimate_m']=640*spacing/r['box_span_px']-front
    report={'fit_distances_m':fit_distances,'effective_focal_px':coefficients,'metrics':metrics,'rows':rows,
        'public_640x480_reference':'NOT_APPLICABLE: old raw images are 960x544; conversion unverified',
        'limitations':['Detector already trained on these images; only distance-scale fitting has held-out frames.',
            'Same recording session; not independent real-world accuracy validation.',
            'Assumes approximately equal-depth pillars, centre spacing 2.10 m and pillar plane at finish line.',
            'No calibrated principal point, distortion, yaw or pitch. Bearing is not vehicle heading.',
            'Invalid frames produce no distance and must not reuse a stale estimate.',
            'Effective coefficients are experimental and are not deployed to vehicle control.']}
    (args.output/'report.json').write_text(json.dumps(report,indent=2))
    keys=['actual_m','split','reason','old_default_estimate_m','box_estimate_m','box_error_m','seam_estimate_m','seam_error_m','seam_image_bearing_deg']
    with (args.output/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys);writer.writeheader();writer.writerows({k:r.get(k) for k in keys} for r in rows)
    for i,r in enumerate(rows):
        frame=cv2.imread(str(args.session/r['image']));h,w=frame.shape[:2]
        for d in r['detections']:
            x0,y0,x1,y1=map(int,d['xyxy']);cv2.rectangle(frame,(x0,y0),(x1,y1),(0,210,0),2)
        for s in r['seams']:
            cv2.line(frame,tuple(map(round,s['top'])),tuple(map(round,s['bottom'])),(255,255,0),2)
        cv2.line(frame,(w//2,h-100),(w//2,h-20),(180,180,180),1)
        offset=r['seam_center_offset_px'] if r['seam_center_offset_px'] is not None else r['box_center_offset_px']
        if offset is not None:cv2.arrowedLine(frame,(w//2,h-20),(int(w/2+offset),h-100),(0,210,255),2)
        banner=np.full((115,w,3),25,np.uint8)
        estimate=lambda key: f'{r[key]:.2f} m' if key in r else 'INVALID'
        lines=[f"Actual {r['actual_m']:.1f} m | {r['split']} | OFFLINE ONLY",
               f"Box {estimate('box_estimate_m')} | OpenCV seam {estimate('seam_estimate_m')}",
               'Green: YOLO | Cyan: checker seam | Yellow: image-centre direction (not heading)',r['reason']]
        for j,line in enumerate(lines):cv2.putText(banner,line,(12,24+j*27),cv2.FONT_HERSHEY_SIMPLEX,.52,(240,240,240),1)
        cv2.imwrite(str(args.output/f'frame_{i:02}.jpg'),np.vstack([banner,frame]))
    # Data are embedded so the replay works from a local file without a web server.
    page='''<!doctype html><meta charset="utf-8"><title>Known-distance replay</title>
<style>body{background:#141c26;color:#eef;font:17px system-ui;max-width:1100px;margin:20px auto}img{max-width:100%}button,input{margin:8px;padding:8px}table{border-collapse:collapse}td,th{padding:10px;border:1px solid #567}small{color:#abc}</style>
<h1>Known-distance photo replay</h1><p>Offline observations only. No motor connection. Fit: 11 m and 6 m. Other complete-pillar frames check the range scale. Detector has already seen these images.</p>
<button id="play">Play / Pause</button><input id="slider" type="range" min="0" max="10" value="0"><span id="state"></span><br><img id="frame">
<p>Green: YOLO boxes. Cyan: OpenCV centre seams. Yellow: direction toward the gate in the image, not measured vehicle heading. INVALID means no distance is emitted.</p>
<p>The 640x480 public calibration is NOT applied to these 960x544 photos. This is an experimental two-distance fit, not calibrated ranging or a driving simulation.</p><table id="table"></table>
<script>const rows=DATA;const slider=document.getElementById('slider');let timer=null;function show(){let i=+slider.value;document.getElementById('frame').src='frame_'+String(i).padStart(2,'0')+'.jpg';document.getElementById('state').textContent='Actual '+rows[i].actual_m+' m — '+rows[i].split;}slider.oninput=show;document.getElementById('play').onclick=()=>{if(timer){clearInterval(timer);timer=null;}else timer=setInterval(()=>{if(+slider.value>=rows.length-1){clearInterval(timer);timer=null;return;}slider.value=+slider.value+1;show();},1800);};let value=x=>x==null?'INVALID':x.toFixed(2);document.getElementById('table').innerHTML='<tr><th>Actual m</th><th>Split</th><th>Box m</th><th>Seam m</th><th>Seam error m</th></tr>'+rows.map(r=>'<tr><td>'+r.actual_m+'</td><td>'+r.split+'</td><td>'+value(r.box_estimate_m)+'</td><td>'+value(r.seam_estimate_m)+'</td><td>'+value(r.seam_error_m)+'</td></tr>').join('');show();</script>'''.replace('DATA',json.dumps(rows))
    (args.output/'index.html').write_text(page,encoding='utf-8')
    print(json.dumps({'effective_focal_px':coefficients,'metrics':metrics},indent=2))

if __name__=='__main__':main()
