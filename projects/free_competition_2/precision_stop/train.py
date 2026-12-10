"""Fine-tune a separate pillar detector; never overwrite competition 1 weights."""
import argparse
from pathlib import Path
from ultralytics import YOLO

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--weights',default='yolo26n.pt'); p.add_argument('--epochs',type=int,default=24)
    p.add_argument('--data',default='dataset/data.yaml'); p.add_argument('--device',default='0'); args=p.parse_args()
    model=YOLO(args.weights)
    result=model.train(data=str(Path(args.data).resolve()),epochs=args.epochs,imgsz=640,batch=4,device=args.device,
        workers=2,project='runs',name='pillar_bootstrap_24',exist_ok=False,seed=404,patience=10,
        cache=False,amp=True,fliplr=.5,flipud=0)
    print('BEST_WEIGHTS',Path(result.save_dir)/'weights/best.pt',flush=True)
