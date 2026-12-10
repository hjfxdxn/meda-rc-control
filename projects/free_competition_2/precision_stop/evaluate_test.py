"""Evaluate held-out synthetic scenes and export successes and failures."""
import json
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'test_review'

def iou(a,b):
    x0,y0=np.maximum(a[:2],b[:2]); x1,y1=np.minimum(a[2:],b[2:])
    intersection=max(0,x1-x0)*max(0,y1-y0)
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection
    return intersection/union if union>0 else 0

def main():
    OUT.mkdir(exist_ok=True)
    model=YOLO(str(ROOT/'runs/detect/runs/pillar_bootstrap_24/weights/best.pt'))
    metrics=model.val(data=str(ROOT/'dataset/data.yaml'),split='test',imgsz=640,batch=4,device=0,
        workers=2,project=str(OUT),name='validation',exist_ok=True,plots=True)
    rows=[]
    for path in sorted((ROOT/'dataset/images/test').glob('*.jpg')):
        frame=cv2.imread(str(path)); h,w=frame.shape[:2]; gt=[]
        for line in (ROOT/'dataset/labels/test'/path.with_suffix('.txt').name).read_text().splitlines():
            _,x,y,bw,bh=map(float,line.split()); gt.append(np.array([(x-bw/2)*w,(y-bh/2)*h,(x+bw/2)*w,(y+bh/2)*h]))
        result=model.predict(frame,conf=.5,device=0,verbose=False)[0]
        pred=result.boxes.xyxy.cpu().numpy(); scores=result.boxes.conf.cpu().numpy()
        candidates=sorted([(iou(p,g),pi,gi) for pi,p in enumerate(pred) for gi,g in enumerate(gt)],reverse=True)
        usedp=set(); usedg=set()
        for overlap,pi,gi in candidates:
            if overlap>=.5 and pi not in usedp and gi not in usedg: usedp.add(pi); usedg.add(gi)
        row={'image':path.name,'gt':len(gt),'pred':len(pred),'tp':len(usedp),'fp':len(pred)-len(usedp),'fn':len(gt)-len(usedg)}
        rows.append(row)
        for g in gt:
            x0,y0,x1,y1=map(int,g); cv2.rectangle(frame,(x0,y0),(x1,y1),(255,200,0),1)
        for p,score in zip(pred,scores):
            x0,y0,x1,y1=map(int,p); cv2.rectangle(frame,(x0,y0),(x1,y1),(0,220,0),2)
            cv2.putText(frame,f'pillar {score:.2f}',(x0,max(18,y0-6)),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,200,0),2)
        banner=np.full((65,w,3),24,dtype=np.uint8)
        cv2.putText(banner,f"SYNTHETIC TEST | {path.name} | TP {row['tp']} FP {row['fp']} FN {row['fn']}",(12,24),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),1)
        cv2.putText(banner,'Green: prediction (confidence >= 0.50) | Cyan: ground truth | Match IoU >= 0.50',(12,49),cv2.FONT_HERSHEY_SIMPLEX,.48,(220,220,220),1)
        cv2.imwrite(str(OUT/path.name),np.vstack([banner,frame]))
    totals={key:sum(r[key] for r in rows) for key in ('gt','pred','tp','fp','fn')}
    totals.update(precision=totals['tp']/max(1,totals['pred']),recall=totals['tp']/max(1,totals['gt']))
    failures=sorted([r for r in rows if r['fp']+r['fn']],key=lambda r:r['fp']+r['fn'],reverse=True)
    successes=[r for r in rows if r['gt']>=2 and not r['fp']+r['fn']]
    negatives=[r for r in rows if r['gt']==0]
    selected=(failures[:3]+successes[:2]+negatives[:1])
    summary={'dataset':'100 held-out synthetic images, seed 403','confidence':.5,'match_iou':.5,
             'standard_metrics':{k:float(v) for k,v in metrics.results_dict.items()},'fixed_threshold':totals,
             'selected':selected,'images':rows}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
    tiles=[cv2.resize(cv2.imread(str(OUT/r['image'])),(640,403)) for r in selected]
    while len(tiles)<6: tiles.append(np.zeros((403,640,3),np.uint8))
    cv2.imwrite(str(OUT/'contact_sheet.jpg'),np.vstack([np.hstack(tiles[:3]),np.hstack(tiles[3:6])]))
    print('TEST_SUMMARY',json.dumps({k:v for k,v in summary.items() if k!='images'}),flush=True)

if __name__=='__main__':main()
