"""Export identical held-out images at a fixed confidence for visual review."""
import json
from pathlib import Path
from ultralytics import YOLO

ROOT=Path(__file__).resolve().parent

def overlap(a,b):
    area=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-area
    return area/union if union>0 else 0

def main():
    images=sorted((ROOT/'real_dataset_v1/images/test').glob('*.jpg'))
    rows=[]
    for path in images:
        gt=[]
        for line in (ROOT/'real_dataset_v1/labels/test'/path.with_suffix('.txt').name).read_text().splitlines():
            _,x,y,w,h=map(float,line.split())
            gt.append([(x-w/2)*960,(y-h/2)*540,(x+w/2)*960,(y+h/2)*540])
        rows.append({'image':path.name,'gt':gt})
    for name,weight in [('before','runs/detect/runs/pillar_bootstrap_24/weights/best.pt'),
                        ('after','runs_real/pillar_real_v1/weights/best.pt')]:
        model=YOLO(str(ROOT/weight))
        for path,row in zip(images,rows):
            result=model.predict(str(path),conf=.5,iou=.7,imgsz=640,device=0,verbose=False)[0]
            boxes=result.boxes.xyxy.cpu().tolist();scores=result.boxes.conf.cpu().tolist()
            pairs=sorted([(overlap(p,g),pi,gi) for pi,p in enumerate(boxes) for gi,g in enumerate(row['gt'])],reverse=True)
            ps=set();gs=set()
            for value,pi,gi in pairs:
                if value>=.5 and pi not in ps and gi not in gs:ps.add(pi);gs.add(gi)
            row[name]={'boxes':boxes,'scores':scores,'tp':len(ps),'fp':len(boxes)-len(ps),'fn':len(row['gt'])-len(gs)}
    totals={name:{key:sum(r[name][key] for r in rows) for key in ('tp','fp','fn')} for name in ('before','after')}
    data={'confidence':.5,'nms_iou':.7,'match_iou':.5,'totals':totals,'images':rows}
    (ROOT/'real_visual_comparison.json').write_text(json.dumps(data,indent=2))
    print(json.dumps(totals))

if __name__=='__main__':main()
