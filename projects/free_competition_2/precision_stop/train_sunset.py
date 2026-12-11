"""Fine-tune on deterministic illumination augmentation; preserve held-out sessions."""
import json, shutil, traceback
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO
from compare_real_predictions import overlap
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'sunset_experiment_v2'

def lighting(image,kind):
    a=image.astype(np.float32)/255
    h,w=a.shape[:2];x=np.linspace(0,1,w)[None,:,None]
    if kind=='dim_warm':a=a**1.25*np.array([.65,.82,.95])
    elif kind=='side_shadow':a=a*np.where(x<.52,.42,.95)*np.array([.85,.94,1.05])
    elif kind=='bright_warm':a=a*.95+(.22*x)*np.array([.65,.85,1.])
    elif kind in ['low_light','dark_noise','dark_blur','test_low_light']:
        power,scale={'low_light':(1.4,.55),'dark_noise':(1.6,.40),'dark_blur':(1.3,.60),'test_low_light':(1.5,.47)}[kind]
        a=a**power*scale
        rng=np.random.default_rng(1211 if kind!='test_low_light' else 912)
        a=a+rng.normal(0,.012 if kind=='dark_noise' else .006,a.shape)
        if kind=='dark_blur':a=cv2.GaussianBlur(a,(3,3),.7)
    elif kind=='test_dim':a=a**1.15*np.array([.72,.86,.98])
    elif kind=='test_shadow':a=a*(.40+.60*x)*np.array([.90,.96,1.])
    return np.clip(a*255,0,255).astype(np.uint8)

def evaluate(weight,folder):
    model=YOLO(str(weight));total=dict(tp=0,fp=0,fn=0);rows=[]
    for image in sorted((folder/'images').glob('*.jpg')):
        im=cv2.imread(str(image));h,w=im.shape[:2];gt=[]
        for line in (folder/'labels'/image.with_suffix('.txt').name).read_text().splitlines():
            _,x,y,bw,bh=map(float,line.split());gt.append([(x-bw/2)*w,(y-bh/2)*h,(x+bw/2)*w,(y+bh/2)*h])
        r=model.predict(im,conf=.5,iou=.7,imgsz=640,device=0,verbose=False)[0]
        boxes=r.boxes.xyxy.cpu().tolist();ps=set();gs=set()
        for iou,pi,gi in sorted([(overlap(p,g),pi,gi) for pi,p in enumerate(boxes) for gi,g in enumerate(gt)],reverse=True):
            if iou>=.5 and pi not in ps and gi not in gs:ps.add(pi);gs.add(gi)
        counts=dict(tp=len(ps),fp=len(boxes)-len(ps),fn=len(gt)-len(gs))
        for k in total:total[k]+=counts[k]
        rows.append(dict(image=image.name,**counts))
    return dict(total=total,images=rows)

def main():
    OUT.mkdir(exist_ok=False)
    (OUT/'status.txt').write_text('PREPARING')
    source=ROOT/'real_dataset_v1';data=OUT/'dataset'
    for split in ['train','val']:
        for category in ['images','labels']:
            shutil.copytree(source/category/split,data/category/split)
    # Only original real training files receive added variants. Repeated sampling copies are excluded.
    originals=sorted((source/'images/train').glob('real_*_0.jpg'))
    for path in originals:
        im=cv2.imread(str(path));label=source/'labels/train'/path.with_suffix('.txt').name
        for kind in ['dim_warm','side_shadow','bright_warm','low_light','dark_noise','dark_blur']:
            name=path.stem+'_'+kind
            cv2.imwrite(str(data/'images/train'/(name+'.jpg')),lighting(im,kind))
            shutil.copyfile(label,data/'labels/train'/(name+'.txt'))
    for kind in ['original','test_dim','test_shadow','test_low_light']:
        folder=OUT/'evaluation'/kind
        (folder/'images').mkdir(parents=True);(folder/'labels').mkdir()
        for path in sorted((source/'images/test').glob('*.jpg')):
            if kind=='original':shutil.copyfile(path,folder/'images'/path.name)
            else:cv2.imwrite(str(folder/'images'/path.name),lighting(cv2.imread(str(path)),kind))
            shutil.copyfile(source/'labels/test'/path.with_suffix('.txt').name,folder/'labels'/path.with_suffix('.txt').name)
    (data/'data.yaml').write_text(f'path: {data}\ntrain: images/train\nval: images/val\nnames:\n  0: pillar\n')
    (OUT/'provenance.json').write_text(json.dumps(dict(original_real_training=len(originals),variants_per_original=6,epochs=12,split='Existing held-out real session excluded from all training; validation remains synthetic.',limitations='Synthetic lighting is not real sunset validation; clipped details cannot be recovered.'),indent=2))
    baseline=ROOT/'runs_real/pillar_real_v1/weights/best.pt'
    (OUT/'status.txt').write_text('TRAINING')
    result=YOLO(str(baseline)).train(data=str(data/'data.yaml'),epochs=12,imgsz=640,batch=4,device=0,workers=2,project=str(OUT),name='training',exist_ok=False,seed=1211,patience=0,lr0=.0003,optimizer='AdamW',cache=False,amp=True,mosaic=.15,close_mosaic=4,fliplr=.5)
    best=Path(result.save_dir)/'weights/best.pt'
    (OUT/'status.txt').write_text('EVALUATING')
    comparisons={}
    for name,weight in [('before',baseline),('after',best)]:
        comparisons[name]={kind:evaluate(weight,OUT/'evaluation'/kind) for kind in ['original','test_dim','test_shadow','test_low_light']}
    (OUT/'comparison.json').write_text(json.dumps(comparisons,indent=2))
    (OUT/'status.txt').write_text('COMPLETE')
    print('COMPARISON',json.dumps({n:{k:v['total'] for k,v in group.items()} for n,group in comparisons.items()}),flush=True)

if __name__=='__main__':
    try:main()
    except Exception:
        if OUT.exists():(OUT/'status.txt').write_text('FAILED')
        traceback.print_exc();raise
