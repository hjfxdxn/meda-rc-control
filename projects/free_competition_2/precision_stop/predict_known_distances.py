"""Run saved labelled images through YOLO; no camera or serial access."""
import argparse,json,hashlib
from pathlib import Path
from ultralytics import YOLO

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--session',type=Path,required=True)
    p.add_argument('--weights',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();model=YOLO(str(args.weights));rows=[]
    for line in (args.session/'distances.jsonl').read_text().splitlines():
        row=json.loads(line);path=args.session/row['raw_image']
        result=model.predict(str(path),conf=.5,imgsz=640,device=0,verbose=False)[0]
        row['image_size']=[result.orig_shape[1],result.orig_shape[0]]
        row['detections']=[{'xyxy':b.xyxy[0].cpu().tolist(),'confidence':float(b.conf.item()),'class_id':int(b.cls.item())} for b in result.boxes]
        row['image_sha256']=hashlib.sha256(path.read_bytes()).hexdigest();rows.append(row)
    args.output.write_text(json.dumps({'weights':str(args.weights),'weights_sha256':hashlib.sha256(args.weights.read_bytes()).hexdigest(),
        'confidence':.5,'rows':rows,'note':'These images were included in detector training. Range-fit holdouts are not detector-independent tests.'},indent=2))
    print('EXPORTED',len(rows),args.output)

if __name__=='__main__':main()
