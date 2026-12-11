"""Phone-domain fine-tuning with an unchanged held-out vehicle-camera evaluation."""
import json,shutil,traceback
from pathlib import Path
import cv2
from ultralytics import YOLO
from train_sunset import lighting,evaluate
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'phone_experiment_v1'

def main():
    OUT.mkdir(exist_ok=False);(OUT/'status.txt').write_text('PREPARING')
    data=OUT/'dataset';source=ROOT/'sunset_experiment_v2/dataset'
    for category in ['images','labels']:
        for split in ['train','val']:shutil.copytree(source/category/split,data/category/split)
    phone=ROOT/'phone_8462'
    records=json.loads((phone/'reviewed_phone_labels.json').read_text())
    for row in records:
        path=phone/'images'/row['file'];im=cv2.imread(str(path));label=phone/'labels'/path.with_suffix('.txt').name
        for kind in ['original','low_light','dark_noise','dim_warm']:
            name=path.stem+'_'+kind
            if kind=='original':shutil.copyfile(path,data/'images/train'/(name+'.jpg'))
            else:cv2.imwrite(str(data/'images/train'/(name+'.jpg')),lighting(im,kind))
            shutil.copyfile(label,data/'labels/train'/(name+'.txt'))
    (data/'data.yaml').write_text(f'path: {data}\ntrain: images/train\nval: images/val\nnames:\n  0: pillar\n')
    (OUT/'provenance.json').write_text(json.dumps(dict(phone_source='IMG_8462.mov',source_device='phone',phone_originals=len(records),phone_training_images=len(records)*4,phone_annotation_boxes=sum(len(r['boxes_xyxy']) for r in records),all_phone_split='train',evaluation='Unchanged separate vehicle-camera test session; no phone test frames. Lighting variants are correlated, not independent samples.',baseline='runs_real/pillar_real_v1/weights/best.pt',epochs=12),indent=2))
    baseline=ROOT/'runs_real/pillar_real_v1/weights/best.pt'
    (OUT/'status.txt').write_text('TRAINING')
    result=YOLO(str(baseline)).train(data=str(data/'data.yaml'),epochs=12,imgsz=640,batch=4,device=0,workers=2,project=str(OUT),name='training',exist_ok=False,seed=1211,patience=0,lr0=.0003,optimizer='AdamW',cache=False,amp=True,mosaic=.15,close_mosaic=4,fliplr=.5)
    best=Path(result.save_dir)/'weights/best.pt';(OUT/'status.txt').write_text('EVALUATING')
    old=json.loads((ROOT/'sunset_experiment_v2/comparison.json').read_text())
    comparisons={'before':old['before'],'lighting_only':old['after'],'phone_after':{}}
    for kind in ['original','test_dim','test_shadow','test_low_light']:
        comparisons['phone_after'][kind]=evaluate(best,ROOT/'sunset_experiment_v2/evaluation'/kind)
    (OUT/'comparison.json').write_text(json.dumps(comparisons,indent=2))
    (OUT/'status.txt').write_text('COMPLETE')
    print('COMPARISON',json.dumps({n:{k:v['total'] for k,v in g.items()} for n,g in comparisons.items()}),flush=True)

if __name__=='__main__':
    try:main()
    except Exception:
        if OUT.exists():(OUT/'status.txt').write_text('FAILED')
        traceback.print_exc();raise
